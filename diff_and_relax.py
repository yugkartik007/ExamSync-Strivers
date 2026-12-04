from __future__ import annotations
from pathlib import Path
import re
import pandas as pd
from solver import rebuild_window_and_availability

ROLE_CLEAN = {
    "Faculty_Regular": "Regular Invigilator",
    "Faculty_Sick_Room": "Sick-Room Invigilator",
    "Faculty_Reserve": "Reserve Invigilator",
    "TA": "Teaching Assistant",
}


def capture_schedule_snapshot(out_dir: Path) -> dict | None:
    """Captures the current timetable, seating plan, and duty roster before a disruption or re-solve."""
    tt_p = out_dir / "daywise_course_timetable.csv"
    sp_p = out_dir / "seating_plan.csv"
    dr_p = out_dir / "duty_roster.csv"
    if not (tt_p.exists() and sp_p.exists() and dr_p.exists()):
        return None
    return {
        "timetable": pd.read_csv(tt_p),
        "seating": pd.read_csv(sp_p),
        "roster": pd.read_csv(dr_p),
    }


def compute_schedule_diff(before: dict | None, out_dir: Path, trigger_reason: str) -> dict | None:
    """Compares a pre-disruption snapshot against the newly generated outputs in out_dir."""
    if before is None:
        return None
    after = capture_schedule_snapshot(out_dir)
    if after is None:
        return None

    # --- 1. TIMETABLE DIFF ---
    tt_old = before["timetable"].copy()
    tt_new = after["timetable"].copy()
    tt_m = tt_old.merge(tt_new, on="exam_id", how="outer", suffixes=("_old", "_new"))

    tt_rows = []
    changed_exams = {}
    for r in tt_m.itertuples():
        old_d = "" if pd.isna(r.date_old) else str(r.date_old)
        new_d = "" if pd.isna(r.date_new) else str(r.date_new)
        old_s = "" if pd.isna(r.slot_id_old) else str(r.slot_id_old)
        new_s = "" if pd.isna(r.slot_id_new) else str(r.slot_id_new)
        old_t = "" if pd.isna(r.start_time_old) else f"{r.start_time_old}–{r.end_time_old}"
        new_t = "" if pd.isna(r.start_time_new) else f"{r.start_time_new}–{r.end_time_new}"

        if (old_d, old_s, old_t) != (new_d, new_s, new_t):
            subj = r.subject_name_new if not pd.isna(r.subject_name_new) else r.subject_name_old
            dept = r.department_new if not pd.isna(r.department_new) else r.department_old
            tt_rows.append({
                "Course Code": str(r.exam_id),
                "Course Title": str(subj),
                "Department": str(dept),
                "Previous Schedule": f"{old_d} • {old_s} ({old_t})" if old_s else "Not Scheduled",
                "New Schedule": f"{new_d} • {new_s} ({new_t})" if new_s else "Removed",
                "Change": "Rescheduled" if (old_s and new_s) else ("Added" if new_s else "Removed"),
            })
            if new_s:
                changed_exams[str(r.exam_id)] = f"was {old_d} • {old_s}"

    tt_diff_df = pd.DataFrame(tt_rows)

    # --- 2. SEATING PLAN DIFF ---
    sp_old = before["seating"].copy()
    sp_new = after["seating"].copy()
    sp_m = sp_old.merge(sp_new, on=["student_id", "exam_id"], how="outer", suffixes=("_old", "_new"))

    seat_rows = []
    changed_seats = {}
    for r in sp_m.itertuples():
        old_sl = "" if pd.isna(r.slot_id_old) else str(r.slot_id_old)
        new_sl = "" if pd.isna(r.slot_id_new) else str(r.slot_id_new)
        old_rm = "" if pd.isna(r.room_id_old) else str(r.room_id_old)
        new_rm = "" if pd.isna(r.room_id_new) else str(r.room_id_new)
        old_st = "" if pd.isna(r.seat_id_old) else str(r.seat_id_old)
        new_st = "" if pd.isna(r.seat_id_new) else str(r.seat_id_new)

        if (old_sl, old_rm, old_st) != (new_sl, new_rm, new_st):
            dept = r.department_new if not pd.isna(r.department_new) else r.department_old
            if old_sl != new_sl:
                ctype = "Slot & Room Moved"
            elif old_rm != new_rm:
                ctype = "Room Changed"
            else:
                ctype = "Seat Reassigned"

            seat_rows.append({
                "Student ID": str(r.student_id),
                "Branch": str(dept),
                "Course Code": str(r.exam_id),
                "Previous Allocation": f"{old_sl} • {old_rm} ({old_st})" if old_rm else "Unassigned",
                "New Allocation": f"{new_sl} • {new_rm} ({new_st})" if new_rm else "Removed",
                "Change Type": ctype,
            })
            if new_sl and new_rm and new_st:
                changed_seats[(new_sl, new_rm, new_st)] = f"was {old_rm}/{old_st}" + (
                    f" ({old_sl})" if old_sl != new_sl else ""
                )

    seat_diff_df = pd.DataFrame(seat_rows)

    # --- 3. DUTY ROSTER DIFF ---
    dr_old = before["roster"].copy()
    dr_new = after["roster"].copy()

    def _row_key(df: pd.DataFrame) -> dict:
        out = {}
        for r in df.itertuples():
            k = (str(r.slot_id), str(r.room_id), str(r.person_id), str(r.role))
            out[k] = {
                "date": str(r.date),
                "time": f"{r.start_time}–{r.end_time}",
                "designation": str(r.designation),
                "department": str(r.department),
            }
        return out

    old_map = _row_key(dr_old)
    new_map = _row_key(dr_new)
    removed_keys = sorted(set(old_map.keys()) - set(new_map.keys()))
    added_keys = sorted(set(new_map.keys()) - set(old_map.keys()))

    removed_by_person_slot = {(sl, pid): (rm, role) for (sl, rm, pid, role) in removed_keys}
    added_by_person_slot = {(sl, pid): (rm, role) for (sl, rm, pid, role) in added_keys}

    duty_rows = []
    changed_duties = {}

    for sl, rm, pid, role in added_keys:
        meta = new_map[(sl, rm, pid, role)]
        prev = removed_by_person_slot.get((sl, pid))
        if prev:
            prev_txt = f"{prev[0]} ({ROLE_CLEAN.get(prev[1], prev[1])})"
            status_lbl = "Reassigned"
        else:
            prev_txt = "Not on duty in this slot"
            status_lbl = "Replacement / New Duty"

        duty_rows.append({
            "Date & Slot": f"{meta['date']} • {sl}",
            "Personnel ID": pid,
            "Designation": meta["designation"],
            "Department": meta["department"],
            "Previous Assignment": prev_txt,
            "New Assignment": f"{rm} ({ROLE_CLEAN.get(role, role)})",
            "Change Type": status_lbl,
        })
        changed_duties[(sl, pid, rm)] = status_lbl

    for sl, rm, pid, role in removed_keys:
        if (sl, pid) in added_by_person_slot:
            continue
        meta = old_map[(sl, rm, pid, role)]
        duty_rows.append({
            "Date & Slot": f"{meta['date']} • {sl}",
            "Personnel ID": pid,
            "Designation": meta["designation"],
            "Department": meta["department"],
            "Previous Assignment": f"{rm} ({ROLE_CLEAN.get(role, role)})",
            "New Assignment": "Relieved / Unavailable",
            "Change Type": "Removed",
        })

    duty_diff_df = pd.DataFrame(duty_rows)

    return {
        "trigger": trigger_reason,
        "timetable_df": tt_diff_df,
        "seating_df": seat_diff_df,
        "duty_df": duty_diff_df,
        "changed_exams": changed_exams,
        "changed_seats": changed_seats,
        "changed_duties": changed_duties,
        "counts": {
            "exams": len(tt_diff_df),
            "seats": len(seat_diff_df),
            "duties": len(duty_diff_df),
        },
    }


def _read_policy_dict(data_dir: Path) -> dict[str, str]:
    pol_df = pd.read_csv(data_dir / "policy.csv")
    return dict(zip(pol_df["parameter"].astype(str), pol_df["value"].astype(str)))


def diagnose_shortage_options(last_result: dict, data_dir: Path) -> list[dict]:
    """Builds context-aware constraint relaxation choices when the solver reports INFEASIBLE."""
    pol = _read_policy_dict(data_dir)
    stage_txt = str(last_result.get("stage", "")).lower()
    err_txt = " ".join(str(e) for e in last_result.get("errors", [])).lower()
    diag = f"{stage_txt} {err_txt}"

    curr_days = int(float(pol.get("exam_calendar_days", 10)))
    curr_slots = int(float(pol.get("slots_per_day", 2)))
    curr_min_depts = int(float(pol.get("min_departments_per_regular_room", 2)))
    curr_ta_ratio = int(float(pol.get("ta_students_per_assistant", 30)))
    curr_ta_spread = int(float(pol.get("ta_max_workload_difference", 1)))
    curr_min_res = int(float(pol.get("min_reserve_faculty_per_active_slot", 1)))

    days_df = pd.read_csv(data_dir / "exam_days.csv")
    has_closed_day = (days_df["is_exam_day"] == 0).any() if "is_exam_day" in days_df.columns else False

    is_seating = any(k in diag for k in ["seat", "room", "cap", "pwd", "floor", "department", "seating"])
    is_timetable = any(k in diag for k in ["timetable", "slot", "clash", "window", "day", "stage 1"])
    is_faculty = any(k in diag for k in ["faculty", "invigilator", "reserve", "quota", "roster", "stage 3"])
    is_ta = any(k in diag for k in ["ta", "assistant", "spread", "workload", "roster", "stage 3"])

    options = [
        {
            "key": "add_overflow_room",
            "title": "Add Emergency Overflow Classroom (Ground Floor, Accessible)",
            "detail": "Adds a new ground-floor accessible classroom (e.g., 36 seats) to rooms & seats so overflow students and PwD candidates fit.",
            "recommended": is_seating or not (is_timetable or is_faculty or is_ta),
        },
        {
            "key": "expand_room_rows",
            "title": "Expand Existing Classroom Capacity (+1 Row per Regular Room)",
            "detail": "Adds 1 extra bench row to every regular classroom and generates the corresponding seat coordinates.",
            "recommended": is_seating,
        },
        {
            "key": "relax_min_depts",
            "title": f"Relax Min Departments per Room ({curr_min_depts} → 1)",
            "detail": "Allows single-branch rooms when checkerboard department mixing cannot pack all remaining students.",
            "recommended": is_seating and curr_min_depts > 1,
        },
        {
            "key": "extend_calendar_days",
            "title": f"Extend Exam Calendar Window ({curr_days} → +2 or custom days)",
            "detail": "Extends exam_calendar_days in policy.csv to open extra dates and relieve slot/seating bottlenecks.",
            "recommended": is_timetable or is_seating,
        },
        {
            "key": "add_slot_per_day",
            "title": f"Increase Daily Exam Sessions ({curr_slots} → {curr_slots + 1} slots/day)",
            "detail": "Adds an extra session slot each exam day to fit all courses without extending end dates.",
            "recommended": is_timetable,
        },
        {
            "key": "relax_faculty_rules",
            "title": f"Relax Faculty Staffing (Min Reserve {curr_min_res} → 0 & +1 Regular Quota)",
            "detail": "Drops mandatory reserve faculty floor to 0 and allows +1 regular duty per faculty member to cover absences.",
            "recommended": is_faculty,
        },
        {
            "key": "relax_ta_rules",
            "title": f"Relax TA Staffing (Seat Ratio {curr_ta_ratio} → {curr_ta_ratio + 10}, Max Spread {curr_ta_spread} → {curr_ta_spread + 2})",
            "detail": "Reduces TAs needed per room and loosens the strict TA duty fairness cap to resolve TA shortages.",
            "recommended": is_ta,
        },
    ]

    if has_closed_day:
        options.insert(
            3,
            {
                "key": "open_holiday_day",
                "title": "Convert Next Holiday / Suspended Day into Working Exam Day",
                "detail": "Flips the earliest non-exam day (is_exam_day = 0) in exam_days.csv back to 1.",
                "recommended": is_timetable,
            },
        )

    options.sort(key=lambda x: (not x["recommended"], x["title"]))
    return options


def _format_seat_id(existing_seats: pd.DataFrame, room_id: str, r: int, c: int) -> str:
    if not existing_seats.empty:
        sample = str(existing_seats["seat_id"].iloc[0])
        if re.match(r"^.+[-_]R\d+C\d+$", sample):
            sep = "-" if "-" in sample else "_"
            return f"{room_id}{sep}R{r}C{c}"
        if re.match(r"^R\d+C\d+$", sample):
            return f"R{r}C{c}"
        if re.match(r"^S\d+$", sample):
            return f"S{(r - 1) * 10 + c:02d}"
    return f"R{r}C{c}"


def _build_seat_row(template_row: dict, room_id: str, r: int, c: int, seat_id: str) -> dict:
    row = dict(template_row)
    row["room_id"] = room_id
    row["seat_id"] = seat_id
    row["row"] = r
    row["column"] = c
    if "accessible" in row:
        row["accessible"] = 1
    if "floor" in row:
        row["floor"] = 0
    return row


def apply_constraint_relaxations(
    data_dir: Path,
    selected_keys: list[str],
    extra_days: int = 2,
    overflow_rows: int = 6,
    overflow_cols: int = 6,
) -> list[str]:
    """Applies selected constraint extensions, rebuilds slots & availability, and preserves active emergency closures."""
    applied_notes = []

    ra_file = data_dir / "room_availability.csv"
    pa_file = data_dir / "personnel_availability.csv"
    zeroed_rooms = set()
    zeroed_pers = set()
    if ra_file.exists():
        ra_old = pd.read_csv(ra_file)
        z_r = ra_old[ra_old["available"] == 0]
        zeroed_rooms = set(zip(z_r["room_id"].astype(str), z_r["slot_id"].astype(str)))
    if pa_file.exists():
        pa_old = pd.read_csv(pa_file)
        z_p = pa_old[pa_old["available"] == 0]
        zeroed_pers = set(zip(z_p["person_id"].astype(str), z_p["slot_id"].astype(str)))

    pol_file = data_dir / "policy.csv"
    pol_df = pd.read_csv(pol_file)

    def _set_pol(param: str, val: str):
        mask = pol_df["parameter"].astype(str) == param
        if mask.any():
            pol_df.loc[mask, "value"] = str(val)
        else:
            pol_df.loc[len(pol_df)] = {"parameter": param, "value": str(val)}

    def _get_pol_int(param: str, default: int) -> int:
        mask = pol_df["parameter"].astype(str) == param
        if mask.any():
            return int(float(pol_df.loc[mask, "value"].iloc[0]))
        return default

    if "extend_calendar_days" in selected_keys:
        new_days = _get_pol_int("exam_calendar_days", 10) + int(extra_days)
        _set_pol("exam_calendar_days", str(new_days))
        applied_notes.append(f"Extended exam calendar to {new_days} days (+{extra_days})")

    if "add_slot_per_day" in selected_keys:
        new_slots = _get_pol_int("slots_per_day", 2) + 1
        _set_pol("slots_per_day", str(new_slots))
        applied_notes.append(f"Increased daily sessions to {new_slots} slots/day")

    if "relax_min_depts" in selected_keys:
        _set_pol("min_departments_per_regular_room", "1")
        applied_notes.append("Relaxed min departments per room to 1")

    if "relax_ta_rules" in selected_keys:
        new_ratio = _get_pol_int("ta_students_per_assistant", 30) + 10
        new_spread = _get_pol_int("ta_max_workload_difference", 1) + 2
        _set_pol("ta_students_per_assistant", str(new_ratio))
        _set_pol("ta_max_workload_difference", str(new_spread))
        applied_notes.append(f"Relaxed TA ratio to {new_ratio} seats/TA & max spread to {new_spread}")

    if "relax_faculty_rules" in selected_keys:
        _set_pol("min_reserve_faculty_per_active_slot", "0")
        pers_file = data_dir / "personnel.csv"
        pers_df = pd.read_csv(pers_file)
        fac_mask = pers_df["designation"].astype(str) != "Teaching Assistant"
        if "regular_quota" in pers_df.columns:
            pers_df.loc[fac_mask, "regular_quota"] = (
                pd.to_numeric(pers_df.loc[fac_mask, "regular_quota"], errors="coerce").fillna(0).astype(int) + 1
            )
            pers_df.to_csv(pers_file, index=False)
        applied_notes.append("Set min reserve faculty to 0 & raised faculty regular quota by +1")

    pol_df.to_csv(pol_file, index=False)

    if "open_holiday_day" in selected_keys:
        days_file = data_dir / "exam_days.csv"
        days_df = pd.read_csv(days_file)
        closed_idx = days_df.index[days_df["is_exam_day"] == 0].tolist()
        if closed_idx:
            opened_date = str(days_df.loc[closed_idx[0], "date"])
            days_df.loc[closed_idx[0], "is_exam_day"] = 1
            days_df.to_csv(days_file, index=False)
            applied_notes.append(f"Opened {opened_date} as a working exam day")

    if "expand_room_rows" in selected_keys:
        rooms_file = data_dir / "rooms.csv"
        seats_file = data_dir / "seats.csv"
        rooms_df = pd.read_csv(rooms_file)
        seats_df = pd.read_csv(seats_file)
        template = seats_df.iloc[0].to_dict() if not seats_df.empty else {"room_id": "", "seat_id": "", "row": 1, "column": 1}

        new_seat_rows = []
        for idx, r in rooms_df.iterrows():
            if str(r["room_type"]).strip().lower() != "regular":
                continue
            new_r = int(r["rows"]) + 1
            n_cols = int(r["columns"])
            rooms_df.at[idx, "rows"] = new_r
            rooms_df.at[idx, "exam_capacity"] = int(r["exam_capacity"]) + n_cols
            rid = str(r["room_id"])
            for c in range(1, n_cols + 1):
                sid = _format_seat_id(seats_df, rid, new_r, c)
                srow = _build_seat_row(template, rid, new_r, c, sid)
                if "floor" in srow:
                    srow["floor"] = r["floor"]
                if "accessible" in srow:
                    srow["accessible"] = r["accessible"]
                new_seat_rows.append(srow)

        rooms_df.to_csv(rooms_file, index=False)
        if new_seat_rows:
            seats_df = pd.concat([seats_df, pd.DataFrame(new_seat_rows)], ignore_index=True)
            seats_df.to_csv(seats_file, index=False)
        applied_notes.append("Added +1 row to every regular classroom")

    if "add_overflow_room" in selected_keys:
        rooms_file = data_dir / "rooms.csv"
        seats_file = data_dir / "seats.csv"
        rooms_df = pd.read_csv(rooms_file)
        seats_df = pd.read_csv(seats_file)

        existing_ids = set(rooms_df["room_id"].astype(str))
        ov_idx = 1
        while f"OVF-{ov_idx:02d}" in existing_ids:
            ov_idx += 1
        new_rid = f"OVF-{ov_idx:02d}"
        cap = int(overflow_rows) * int(overflow_cols)

        reg_sample = rooms_df[rooms_df["room_type"] == "regular"].iloc[0].to_dict()
        new_room = dict(reg_sample)
        new_room.update({
            "room_id": new_rid,
            "building": "Overflow Wing",
            "floor": 0,
            "exam_capacity": cap,
            "rows": int(overflow_rows),
            "columns": int(overflow_cols),
            "accessible": 1,
            "room_type": "regular",
            "required_tas": max(1, cap // 30),
        })
        rooms_df = pd.concat([rooms_df, pd.DataFrame([new_room])], ignore_index=True)
        rooms_df.to_csv(rooms_file, index=False)

        template = seats_df.iloc[0].to_dict() if not seats_df.empty else {"room_id": "", "seat_id": "", "row": 1, "column": 1}
        new_seats = [
            _build_seat_row(template, new_rid, r, c, _format_seat_id(seats_df, new_rid, r, c))
            for r in range(1, int(overflow_rows) + 1)
            for c in range(1, int(overflow_cols) + 1)
        ]
        seats_df = pd.concat([seats_df, pd.DataFrame(new_seats)], ignore_index=True)
        seats_df.to_csv(seats_file, index=False)
        applied_notes.append(f"Added ground-floor accessible room {new_rid} ({cap} seats)")

    rebuild_window_and_availability(str(data_dir))

    if zeroed_rooms and ra_file.exists():
        ra_new = pd.read_csv(ra_file)
        for rid, sid in zeroed_rooms:
            ra_new.loc[(ra_new["room_id"].astype(str) == rid) & (ra_new["slot_id"].astype(str) == sid), "available"] = 0
        ra_new.to_csv(ra_file, index=False)

    if zeroed_pers and pa_file.exists():
        pa_new = pd.read_csv(pa_file)
        for pid, sid in zeroed_pers:
            pa_new.loc[(pa_new["person_id"].astype(str) == pid) & (pa_new["slot_id"].astype(str) == sid), "available"] = 0
        pa_new.to_csv(pa_file, index=False)

    return applied_notes
