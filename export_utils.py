import io
import json
from pathlib import Path
import pandas as pd
import qrcode
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Image, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

BASE_DIR = Path(__file__).resolve().parent

ROLE_CLEAN = {
    "Faculty_Regular": "Regular Invigilator",
    "Faculty_Sick_Room": "Sick-Room Invigilator",
    "Faculty_Reserve": "Reserve Invigilator",
    "TA": "Teaching Assistant",
}

DEPT_PDF_COLORS = {
    "CSE": colors.HexColor("#DBEAFE"),
    "IT":  colors.HexColor("#E0E7FF"),
    "ECE": colors.HexColor("#D1FAE5"),
    "EE":  colors.HexColor("#FEF3C7"),
    "ME":  colors.HexColor("#FFE4E6"),
    "CE":  colors.HexColor("#F3E8FF"),
    "CH":  colors.HexColor("#CFFAFE"),
    "BT":  colors.HexColor("#ECFCCB"),
}


def _get_institute_logo_path() -> Path | None:
    """Returns the active institute logo path, prioritizing user-uploaded institute_logo.png."""
    candidates = [
        BASE_DIR / "institute_logo.png",
        Path("institute_logo.png"),
        BASE_DIR / "mnnit_logo.png",
        Path("mnnit_logo.png"),
        BASE_DIR / "mnnit_logo.jpg",
        Path("mnnit_logo.jpg"),
    ]
    for p in candidates:
        if p.exists():
            return p
    return None


def _get_mnnit_pdf_logo(width_mm: float = 14, height_mm: float = 14):
    """Loads the active institute logo proportionally as a ReportLab Image flowable."""
    p = _get_institute_logo_path()
    if p is not None:
        img = Image(str(p), width=width_mm * mm, height=height_mm * mm, kind="proportional")
        img.hAlign = "CENTER"
        return img
    return None


def generate_qr_png_bytes(payload: str) -> bytes:
    """Generates a crisp PNG QR code from a URL or verification string."""
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=8,
        border=2,
    )
    qr.add_data(payload)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#09090B", back_color="#FFFFFF")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return buf.getvalue()


def build_student_admit_card_pdf(
    data_dir: str,
    out_dir: str,
    student_id: str,
    qr_payload: str = "",
) -> bytes:
    """Generates a printable individual Student Admit Card PDF with institute logo and embedded QR code."""
    d_path, o_path = Path(data_dir), Path(out_dir)
    tt_df = pd.read_csv(o_path / "daywise_course_timetable.csv")
    sp_df = pd.read_csv(o_path / "seating_plan.csv")
    rooms_df = pd.read_csv(d_path / "rooms.csv")
    room_lookup = rooms_df.set_index("room_id").to_dict(orient="index")

    stu_exams = (
        sp_df[sp_df["student_id"].astype(str) == str(student_id)]
        .merge(tt_df[["exam_id", "subject_name", "date", "start_time", "end_time"]], on="exam_id")
        .sort_values(["date", "start_time", "exam_id"])
        .reset_index(drop=True)
    )

    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=14 * mm,
        rightMargin=14 * mm,
        topMargin=14 * mm,
        bottomMargin=14 * mm,
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "AdmitTitle",
        parent=styles["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=14,
        leading=17,
        textColor=colors.HexColor("#0F172A"),
        spaceAfter=2,
    )
    sub_style = ParagraphStyle(
        "AdmitSub",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9,
        leading=12,
        textColor=colors.HexColor("#475569"),
    )
    meta_style = ParagraphStyle(
        "AdmitMeta",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9.2,
        leading=13,
        textColor=colors.HexColor("#0F172A"),
    )
    note_style = ParagraphStyle(
        "AdmitNote",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8.2,
        leading=11.5,
        textColor=colors.HexColor("#334155"),
    )

    story = []

    if stu_exams.empty:
        story.append(Paragraph(f"No scheduled examinations found for Student ID: {student_id}", title_style))
        doc.build(story)
        buf.seek(0)
        return buf.getvalue()

    r0 = stu_exams.iloc[0]
    dept = str(r0["department"])
    sem = str(r0["semester"])
    pwd_txt = "Ground Floor Priority (PwD)" if int(r0["requires_ground_floor"]) == 1 else "Standard Access"

    qr_content = qr_payload.strip() or (
        f"ExamSync Admit Card | RegNo: {student_id} | Branch: {dept} | Sem: {sem} | Exams: {len(stu_exams)}"
    )
    qr_png = generate_qr_png_bytes(qr_content)
    qr_img = Image(io.BytesIO(qr_png), width=24 * mm, height=24 * mm)
    qr_img.hAlign = "RIGHT"

    logo_img = _get_mnnit_pdf_logo(18, 18)
    title_block = [
        Paragraph("EXAMINATION ADMIT CARD", title_style),
        Paragraph("Official Hall Ticket & Verified Seating Pass • ExamSync Studio", sub_style),
    ]

    if logo_img is not None:
        hdr_tbl = Table([[logo_img, title_block, qr_img]], colWidths=[22 * mm, 132 * mm, 28 * mm])
    else:
        hdr_tbl = Table([[title_block, qr_img]], colWidths=[154 * mm, 28 * mm])

    hdr_tbl.setStyle(
        TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("BOX", (0, 0), (-1, -1), 0.9, colors.HexColor("#0F172A")),
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F8FAFC")),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ])
    )
    story.append(hdr_tbl)
    story.append(Spacer(1, 5 * mm))

    info_data = [
        [
            Paragraph(f"<b>Registration No.:</b> {student_id}", meta_style),
            Paragraph(f"<b>Department / Branch:</b> {dept}", meta_style),
        ],
        [
            Paragraph(f"<b>Semester:</b> {sem}", meta_style),
            Paragraph(f"<b>Accessibility Status:</b> {pwd_txt}", meta_style),
        ],
        [
            Paragraph(f"<b>Total Registered Exams:</b> {len(stu_exams)}", meta_style),
            Paragraph(f"<b>Schedule Window:</b> {stu_exams['date'].min()} to {stu_exams['date'].max()}", meta_style),
        ],
    ]
    info_tbl = Table(info_data, colWidths=[91 * mm, 91 * mm])
    info_tbl.setStyle(
        TableStyle([
            ("BOX", (0, 0), (-1, -1), 0.7, colors.HexColor("#334155")),
            ("INNERGRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
            ("BACKGROUND", (0, 0), (-1, -1), colors.white),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ("LEFTPADDING", (0, 0), (-1, -1), 7),
            ("RIGHTPADDING", (0, 0), (-1, -1), 7),
        ])
    )
    story.append(info_tbl)
    story.append(Spacer(1, 6 * mm))

    table_rows = [["S.No.", "Date", "Slot & Time", "Course Code", "Course Title", "Room / Floor", "Seat"]]
    for idx, row in stu_exams.iterrows():
        rm_info = room_lookup.get(row["room_id"], {})
        flr = rm_info.get("floor", "—")
        table_rows.append([
            str(idx + 1),
            str(row["date"]),
            f"{row['slot_id']}\n{row['start_time']}–{row['end_time']}",
            str(row["exam_id"]),
            Paragraph(str(row["subject_name"]), note_style),
            f"{row['room_id']} (Flr {flr})",
            str(row["seat_id"]),
        ])

    exam_tbl = Table(
        table_rows,
        colWidths=[11 * mm, 22 * mm, 28 * mm, 22 * mm, 57 * mm, 26 * mm, 16 * mm],
        repeatRows=1,
    )
    exam_tbl.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F172A")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, 0), 8),
            ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
            ("FONTSIZE", (0, 1), (-1, -1), 8),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
            ("GRID", (0, 0), (-1, -1), 0.45, colors.HexColor("#CBD5E1")),
            ("ALIGN", (0, 0), (0, -1), "CENTER"),
            ("ALIGN", (6, 0), (6, -1), "CENTER"),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 4.5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4.5),
            ("LEFTPADDING", (0, 0), (-1, -1), 4),
            ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ])
    )
    story.append(exam_tbl)
    story.append(Spacer(1, 8 * mm))

    story.append(Paragraph("<b>Candidate Instructions:</b>", meta_style))
    story.append(Spacer(1, 1.5 * mm))
    instructions = [
        "1. Carry this Admit Card along with your valid Institute Identity Card to every examination session.",
        "2. Report to your allotted examination room at least 20 minutes prior to the scheduled start time.",
        "3. Occupy only the exact Seat ID printed above. Electronic gadgets and smartwatches are strictly prohibited.",
        "4. Scan the QR code at the top right to re-download or verify your digital Admit Card.",
    ]
    for line in instructions:
        story.append(Paragraph(line, note_style))

    story.append(Spacer(1, 14 * mm))
    sig_tbl = Table(
        [[
            Paragraph("____________________________<br/><b>Signature of Student</b>", note_style),
            Paragraph("____________________________<br/><b>Controller of Examinations</b>", note_style),
        ]],
        colWidths=[91 * mm, 91 * mm],
    )
    sig_tbl.setStyle(TableStyle([("ALIGN", (0, 0), (-1, -1), "CENTER")]))
    story.append(sig_tbl)

    doc.build(story)
    buf.seek(0)
    return buf.getvalue()


def build_room_attendance_sheet_pdf(
    data_dir: str,
    out_dir: str,
    slot_filter: str = "ALL",
    room_filter: str = "ALL",
) -> bytes:
    """
    Generates a printable Room-Wise Student Attendance Sheet PDF divided branch-wise,
    listing Registration Numbers, Seat IDs, Course Codes, Answer Booklet No., and Signature boxes,
    with the active institute logo permanently embedded.
    """
    d_path, o_path = Path(data_dir), Path(out_dir)
    slots_df = pd.read_csv(d_path / "slots.csv")
    rooms_df = pd.read_csv(d_path / "rooms.csv")
    seating_df = pd.read_csv(o_path / "seating_plan.csv")
    roster_df = pd.read_csv(o_path / "duty_roster.csv")

    if slot_filter != "ALL":
        seating_df = seating_df[seating_df["slot_id"].astype(str) == str(slot_filter)]
    if room_filter != "ALL":
        seating_df = seating_df[seating_df["room_id"].astype(str) == str(room_filter)]

    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=12 * mm,
        rightMargin=12 * mm,
        topMargin=11 * mm,
        bottomMargin=11 * mm,
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "AttTitle",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=12.5,
        leading=15,
        textColor=colors.HexColor("#0F172A"),
        spaceAfter=2,
    )
    meta_style = ParagraphStyle(
        "AttMeta",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8.3,
        leading=11,
        textColor=colors.HexColor("#1E293B"),
    )
    branch_hdr_style = ParagraphStyle(
        "AttBranchHdr",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=9,
        leading=11,
        textColor=colors.HexColor("#0F172A"),
    )
    foot_style = ParagraphStyle(
        "AttFoot",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8.5,
        leading=12,
        textColor=colors.HexColor("#0F172A"),
    )

    story = []
    if seating_df.empty:
        story.append(Paragraph("No students scheduled for the selected slot/room filter.", title_style))
        doc.build(story)
        buf.seek(0)
        return buf.getvalue()

    slot_lookup = slots_df.set_index("slot_id").to_dict(orient="index")
    room_lookup = rooms_df.set_index("room_id").to_dict(orient="index")

    active_pairs = (
        seating_df[["slot_id", "room_id"]]
        .drop_duplicates()
        .sort_values(["slot_id", "room_id"])
        .itertuples(index=False)
    )

    for page_idx, (sid, rid) in enumerate(active_pairs):
        if page_idx > 0:
            story.append(PageBreak())

        s_info = slot_lookup.get(sid, {"date": "—", "start_time": "—", "end_time": "—"})
        r_info = room_lookup.get(rid, {"floor": "—", "building": "—", "exam_capacity": "—"})
        sub_sp = seating_df[(seating_df["slot_id"] == sid) & (seating_df["room_id"] == rid)].copy()
        sub_ros = roster_df[(roster_df["slot_id"] == sid) & (roster_df["room_id"] == rid)]

        fac_names = ", ".join(sub_ros[sub_ros["role"] == "Faculty_Regular"]["person_id"].tolist()) or "Assigned"
        ta_names = ", ".join(sub_ros[sub_ros["role"] == "TA"]["person_id"].tolist()) or "Assigned"

        logo_img = _get_mnnit_pdf_logo(15, 15)
        banner_stack = [
            Paragraph(f"ROOM-WISE EXAMINATION ATTENDANCE SHEET — ROOM {rid}", title_style),
            Paragraph(
                f"<b>Date:</b> {s_info['date']}  |  <b>Slot:</b> {sid} ({s_info['start_time']} – {s_info['end_time']}) "
                f" |  <b>Location:</b> {r_info['building']} (Floor {r_info['floor']})<br/>"
                f"<b>Invigilator(s):</b> {fac_names}  |  <b>TA(s):</b> {ta_names}  |  "
                f"<b>Total Allotted:</b> {len(sub_sp)} Students",
                meta_style,
            ),
        ]

        if logo_img is not None:
            hdr_tbl = Table([[logo_img, banner_stack]], colWidths=[20 * mm, 166 * mm])
        else:
            hdr_tbl = Table([[banner_stack]], colWidths=[186 * mm])

        hdr_tbl.setStyle(
            TableStyle([
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("BOX", (0, 0), (-1, -1), 0.9, colors.HexColor("#0F172A")),
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F1F5F9")),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ])
        )
        story.append(hdr_tbl)
        story.append(Spacer(1, 3.5 * mm))

        for dept, dept_grp in sub_sp.groupby("department", sort=True):
            dept_grp = dept_grp.sort_values(["student_id", "seat_id"])
            courses_str = ", ".join(sorted(dept_grp["exam_id"].astype(str).unique()))
            sems_str = ", ".join(sorted(dept_grp["semester"].astype(str).unique()))
            branch_bg = DEPT_PDF_COLORS.get(dept, colors.HexColor("#E2E8F0"))

            branch_banner = Table(
                [[Paragraph(
                    f"BRANCH: {dept}  |  Sem: {sems_str}  |  Course(s): {courses_str}  |  Count: {len(dept_grp)}",
                    branch_hdr_style,
                )]],
                colWidths=[186 * mm],
            )
            branch_banner.setStyle(
                TableStyle([
                    ("BACKGROUND", (0, 0), (-1, -1), branch_bg),
                    ("BOX", (0, 0), (-1, -1), 0.7, colors.HexColor("#334155")),
                    ("TOPPADDING", (0, 0), (-1, -1), 3.5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
                    ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ])
            )
            story.append(branch_banner)

            rows_data = [["S.No.", "Registration No.", "Seat ID", "Course", "Answer Booklet No.", "Student Signature"]]
            for s_idx, r in enumerate(dept_grp.itertuples(), start=1):
                pwd_note = " [PwD]" if int(r.requires_ground_floor) == 1 else ""
                rows_data.append([
                    str(s_idx),
                    f"{r.student_id}{pwd_note}",
                    str(r.seat_id),
                    str(r.exam_id),
                    "",
                    "",
                ])

            att_tbl = Table(
                rows_data,
                colWidths=[13 * mm, 38 * mm, 20 * mm, 26 * mm, 41 * mm, 48 * mm],
                repeatRows=1,
            )
            att_tbl.setStyle(
                TableStyle([
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F172A")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, 0), 7.8),
                    ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
                    ("FONTSIZE", (0, 1), (-1, -1), 8),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                    ("GRID", (0, 0), (-1, -1), 0.45, colors.HexColor("#94A3B8")),
                    ("ALIGN", (0, 0), (0, -1), "CENTER"),
                    ("ALIGN", (2, 0), (3, -1), "CENTER"),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("TOPPADDING", (0, 0), (-1, 0), 3.5),
                    ("BOTTOMPADDING", (0, 0), (-1, 0), 3.5),
                    ("TOPPADDING", (0, 1), (-1, -1), 5.5),
                    ("BOTTOMPADDING", (0, 1), (-1, -1), 5.5),
                    ("LEFTPADDING", (0, 0), (-1, -1), 4),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                ])
            )
            story.append(att_tbl)
            story.append(Spacer(1, 3 * mm))

        story.append(Spacer(1, 3 * mm))
        summary_tbl = Table(
            [
                [
                    Paragraph(
                        f"<b>Total Seated:</b> {len(sub_sp)}     "
                        "<b>Total Present:</b> __________     "
                        "<b>Total Absent:</b> __________",
                        foot_style,
                    )
                ],
                [
                    Paragraph(
                        f"<b>Absentee Reg. Nos.:</b> __________________________________________________________________________",
                        foot_style,
                    )
                ],
                [
                    Paragraph(
                        f"<b>Invigilator Name & Signature:</b> _______________________________     "
                        f"<b>Date:</b> {s_info['date']}",
                        foot_style,
                    )
                ],
            ],
            colWidths=[186 * mm],
        )
        summary_tbl.setStyle(
            TableStyle([
                ("BOX", (0, 0), (-1, -1), 0.7, colors.HexColor("#334155")),
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F8FAFC")),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ])
        )
        story.append(summary_tbl)

    doc.build(story)
    buf.seek(0)
    return buf.getvalue()


def build_individual_invigilator_pdf(
    data_dir: str,
    out_dir: str,
    person_id: str,
) -> bytes:
    """Generates a printable Individual Invigilator / TA Duty Chart PDF with institute logo."""
    d_path, o_path = Path(data_dir), Path(out_dir)
    roster_df = pd.read_csv(o_path / "duty_roster.csv")
    pers_df = pd.read_csv(d_path / "personnel.csv")
    rooms_df = pd.read_csv(d_path / "rooms.csv")
    room_floor_map = {str(r.room_id): f"Floor {r.floor}" for r in rooms_df.itertuples()}

    p_meta_df = pers_df[pers_df["person_id"].astype(str) == str(person_id)]
    p_duties = roster_df[roster_df["person_id"].astype(str) == str(person_id)].copy()
    p_duties = p_duties.sort_values(["date", "start_time", "slot_id", "room_id"]).reset_index(drop=True)

    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=14 * mm,
        rightMargin=14 * mm,
        topMargin=14 * mm,
        bottomMargin=14 * mm,
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "IndivTitle",
        parent=styles["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=13.5,
        leading=16.5,
        textColor=colors.HexColor("#0F172A"),
        spaceAfter=2,
    )
    sub_style = ParagraphStyle(
        "IndivSub",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8.8,
        leading=12,
        textColor=colors.HexColor("#475569"),
    )
    meta_style = ParagraphStyle(
        "IndivMeta",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9,
        leading=13,
        textColor=colors.HexColor("#0F172A"),
    )
    note_style = ParagraphStyle(
        "IndivNote",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8.2,
        leading=11.5,
        textColor=colors.HexColor("#334155"),
    )

    story = []
    logo_img = _get_mnnit_pdf_logo(17, 17)
    banner_stack = [
        Paragraph("INDIVIDUAL INVIGILATION DUTY ORDER", title_style),
        Paragraph("Official Examination Duty Chart • Generated by ExamSync Studio", sub_style),
    ]
    if logo_img is not None:
        hdr_tbl = Table([[logo_img, banner_stack]], colWidths=[22 * mm, 160 * mm])
    else:
        hdr_tbl = Table([[banner_stack]], colWidths=[182 * mm])

    hdr_tbl.setStyle(
        TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("BOX", (0, 0), (-1, -1), 0.9, colors.HexColor("#0F172A")),
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F8FAFC")),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ("LEFTPADDING", (0, 0), (-1, -1), 7),
            ("RIGHTPADDING", (0, 0), (-1, -1), 7),
        ])
    )
    story.append(hdr_tbl)
    story.append(Spacer(1, 5 * mm))

    if not p_meta_df.empty:
        pm = p_meta_df.iloc[0]
        desig = str(pm["designation"])
        dept = str(pm["department"])
        acc = "Ground Floor Only" if int(pm.get("requires_ground_floor", 0)) == 1 else "All Floors (Standard)"
    elif not p_duties.empty:
        pm = p_duties.iloc[0]
        desig = str(pm["designation"])
        dept = str(pm["department"])
        acc = "Ground Floor Only" if int(pm.get("requires_ground_floor", 0)) == 1 else "All Floors (Standard)"
    else:
        desig, dept, acc = "—", "—", "—"

    role_counts = p_duties["role"].map(ROLE_CLEAN).fillna(p_duties["role"]).value_counts().to_dict() if not p_duties.empty else {}
    breakdown_str = ", ".join(f"{k}: {v}" for k, v in role_counts.items()) or "No duties assigned"

    info_tbl = Table(
        [
            [
                Paragraph(f"<b>Personnel ID:</b> {person_id}", meta_style),
                Paragraph(f"<b>Designation:</b> {desig}", meta_style),
            ],
            [
                Paragraph(f"<b>Department:</b> {dept}", meta_style),
                Paragraph(f"<b>Floor Assignment Scope:</b> {acc}", meta_style),
            ],
            [
                Paragraph(f"<b>Total Assigned Duties:</b> {len(p_duties)}", meta_style),
                Paragraph(f"<b>Duty Breakdown:</b> {breakdown_str}", meta_style),
            ],
        ],
        colWidths=[91 * mm, 91 * mm],
    )
    info_tbl.setStyle(
        TableStyle([
            ("BOX", (0, 0), (-1, -1), 0.7, colors.HexColor("#334155")),
            ("INNERGRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
            ("BACKGROUND", (0, 0), (-1, -1), colors.white),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ("LEFTPADDING", (0, 0), (-1, -1), 7),
            ("RIGHTPADDING", (0, 0), (-1, -1), 7),
        ])
    )
    story.append(info_tbl)
    story.append(Spacer(1, 6 * mm))

    if p_duties.empty:
        story.append(Paragraph(f"No invigilation duties are currently assigned to {person_id}.", meta_style))
    else:
        rows_data = [["S.No.", "Exam Date", "Slot", "Time Window", "Room / Base", "Floor", "Assigned Duty Role"]]
        for idx, r in enumerate(p_duties.itertuples(), start=1):
            role_lbl = ROLE_CLEAN.get(str(r.role), str(r.role))
            flr = room_floor_map.get(str(r.room_id), "Control / Base")
            rows_data.append([
                str(idx),
                str(r.date),
                str(r.slot_id),
                f"{r.start_time} – {r.end_time}",
                str(r.room_id),
                flr,
                role_lbl,
            ])

        duty_tbl = Table(
            rows_data,
            colWidths=[12 * mm, 24 * mm, 16 * mm, 32 * mm, 28 * mm, 24 * mm, 46 * mm],
            repeatRows=1,
        )
        duty_tbl.setStyle(
            TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F172A")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, 0), 8),
                ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
                ("FONTSIZE", (0, 1), (-1, -1), 8.2),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                ("GRID", (0, 0), (-1, -1), 0.45, colors.HexColor("#CBD5E1")),
                ("ALIGN", (0, 0), (0, -1), "CENTER"),
                ("ALIGN", (2, 0), (2, -1), "CENTER"),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 4.5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4.5),
                ("LEFTPADDING", (0, 0), (-1, -1), 4),
                ("RIGHTPADDING", (0, 0), (-1, -1), 4),
            ])
        )
        story.append(duty_tbl)

    story.append(Spacer(1, 8 * mm))
    story.append(Paragraph("<b>Invigilation Instructions:</b>", meta_style))
    story.append(Spacer(1, 1.5 * mm))
    for note in [
        "1. Please report to the Examination Control Room at least 25 minutes before the session start time to collect question packets and attendance sheets.",
        "2. Verify student identity cards against the room-wise attendance sheet and ensure strict adherence to allotted seat numbers.",
        "3. In case of unavoidable unavailability, inform the Examination Cell in advance for immediate automated reserve replacement.",
    ]:
        story.append(Paragraph(note, note_style))

    story.append(Spacer(1, 16 * mm))
    sig_tbl = Table(
        [[
            Paragraph("____________________________<br/><b>Acknowledgement Signature</b>", note_style),
            Paragraph("____________________________<br/><b>Controller of Examinations</b>", note_style),
        ]],
        colWidths=[91 * mm, 91 * mm],
    )
    sig_tbl.setStyle(TableStyle([("ALIGN", (0, 0), (-1, -1), "CENTER")]))
    story.append(sig_tbl)

    doc.build(story)
    buf.seek(0)
    return buf.getvalue()


def build_seating_plan_pdf(
    data_dir: str,
    out_dir: str,
    slot_filter: str = "ALL",
) -> bytes:
    """Generates a printable notice-board Seating Plan PDF (1 page per active room-session) with permanent institute logo."""
    d_path, o_path = Path(data_dir), Path(out_dir)
    slots_df = pd.read_csv(d_path / "slots.csv")
    rooms_df = pd.read_csv(d_path / "rooms.csv")
    seating_df = pd.read_csv(o_path / "seating_plan.csv")
    roster_df = pd.read_csv(o_path / "duty_roster.csv")

    if slot_filter != "ALL":
        seating_df = seating_df[seating_df["slot_id"] == slot_filter]

    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=landscape(A4),
        leftMargin=10 * mm,
        rightMargin=10 * mm,
        topMargin=9 * mm,
        bottomMargin=9 * mm,
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "NoticeTitle",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=12,
        leading=14,
        alignment=1,
        textColor=colors.HexColor("#0F172A"),
        spaceAfter=3,
    )
    meta_style = ParagraphStyle(
        "NoticeMeta",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8.5,
        leading=11,
        textColor=colors.HexColor("#1E293B"),
    )
    cell_style = ParagraphStyle(
        "SeatCell",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=7.2,
        leading=8.8,
        alignment=1,
    )

    story = []
    slot_lookup = slots_df.set_index("slot_id").to_dict(orient="index")
    room_lookup = rooms_df.set_index("room_id").to_dict(orient="index")

    active_pairs = (
        seating_df[["slot_id", "room_id"]]
        .drop_duplicates()
        .sort_values(["slot_id", "room_id"])
        .itertuples(index=False)
    )

    for page_idx, (sid, rid) in enumerate(active_pairs):
        if page_idx > 0:
            story.append(PageBreak())

        s_info = slot_lookup[sid]
        r_info = room_lookup[rid]
        sub_sp = seating_df[(seating_df["slot_id"] == sid) & (seating_df["room_id"] == rid)]
        sub_ros = roster_df[(roster_df["slot_id"] == sid) & (roster_df["room_id"] == rid)]

        fac_names = ", ".join(sub_ros[sub_ros["role"] == "Faculty_Regular"]["person_id"].tolist()) or "Assigned"
        ta_names = ", ".join(sub_ros[sub_ros["role"] == "TA"]["person_id"].tolist()) or "Assigned"

        banner_text = (
            f"End Semester Examination Seating Plan — Session {sid} ({s_info['date']}) "
            f" |  Time: {s_info['start_time']} to {s_info['end_time']}"
        )
        logo_img = _get_mnnit_pdf_logo(13, 13)
        if logo_img is not None:
            banner_tbl = Table(
                [[logo_img, Paragraph(banner_text, title_style)]],
                colWidths=[16 * mm, 261 * mm],
            )
            banner_tbl.setStyle(
                TableStyle([
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 0),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                    ("TOPPADDING", (0, 0), (-1, -1), 0),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
                ])
            )
            story.append(banner_tbl)
        else:
            story.append(Paragraph(banner_text, title_style))

        cohort_summaries = []
        for (dept, sem), grp in sub_sp.groupby(["department", "semester"]):
            stus = sorted(grp["student_id"].tolist())
            rng = f"{stus[0]} – {stus[-1]}" if len(stus) > 1 else stus[0]
            cohort_summaries.append(f"<b>{dept} (Sem {sem}):</b> {rng} = <b>{len(stus)}</b>")

        header_table_data = [
            [
                Paragraph(f"<b>Room No.:</b> {rid} (Floor {r_info['floor']}, {r_info['building']})", meta_style),
                Paragraph(f"<b>Occupied:</b> {len(sub_sp)} / {r_info['exam_capacity']} Seats", meta_style),
                Paragraph(f"<b>Invigilator:</b> {fac_names}  |  <b>TAs:</b> {ta_names}", meta_style),
            ],
            [
                Paragraph("  •  ".join(cohort_summaries), meta_style),
                "",
                "",
            ],
        ]
        hdr_tbl = Table(header_table_data, colWidths=[95 * mm, 65 * mm, 117 * mm])
        hdr_tbl.setStyle(
            TableStyle([
                ("SPAN", (0, 1), (2, 1)),
                ("BOX", (0, 0), (-1, -1), 0.8, colors.HexColor("#334155")),
                ("INNERGRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#F1F5F9")),
                ("BACKGROUND", (0, 1), (-1, 1), colors.HexColor("#FFFFFF")),
                ("PADDING", (0, 0), (-1, -1), 4),
            ])
        )
        story.append(hdr_tbl)
        story.append(Spacer(1, 4 * mm))

        n_rows = int(r_info["rows"])
        n_cols = int(r_info["columns"])
        seat_by_rc = {(int(r.row), int(r.column)): r for r in sub_sp.itertuples()}

        grid_data = [[Paragraph(f"<b>ROW-{c}</b>", cell_style) for c in range(1, n_cols + 1)]]
        cell_bgs = []

        for r_idx in range(1, n_rows + 1):
            row_cells = []
            for c_idx in range(1, n_cols + 1):
                occ = seat_by_rc.get((r_idx, c_idx))
                if occ is not None:
                    pwd_mark = " [PwD]" if int(occ.requires_ground_floor) == 1 else ""
                    txt = (
                        f"<b>{occ.department} • S{occ.semester}</b>{pwd_mark}<br/>"
                        f"<b>{occ.student_id}</b><br/>"
                        f"<font color='#334155'>{occ.exam_id} ({occ.seat_id})</font>"
                    )
                    row_cells.append(Paragraph(txt, cell_style))
                    bg = DEPT_PDF_COLORS.get(occ.department, colors.HexColor("#F8FAFC"))
                    cell_bgs.append(("BACKGROUND", (c_idx - 1, r_idx), (c_idx - 1, r_idx), bg))
                else:
                    row_cells.append(Paragraph("<font color='#94A3B8'>****<br/>VACANT</font>", cell_style))
                    cell_bgs.append(("BACKGROUND", (c_idx - 1, r_idx), (c_idx - 1, r_idx), colors.HexColor("#F8FAFC")))
            grid_data.append(row_cells)

        col_w = (277 * mm) / max(1, n_cols)
        seat_tbl = Table(grid_data, colWidths=[col_w] * n_cols, repeatRows=1)
        base_style = [
            ("BOX", (0, 0), (-1, -1), 0.9, colors.HexColor("#0F172A")),
            ("INNERGRID", (0, 0), (-1, -1), 0.45, colors.HexColor("#94A3B8")),
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F172A")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 3),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ("LEFTPADDING", (0, 0), (-1, -1), 2),
            ("RIGHTPADDING", (0, 0), (-1, -1), 2),
        ] + cell_bgs
        seat_tbl.setStyle(TableStyle(base_style))
        story.append(seat_tbl)

    doc.build(story)
    buf.seek(0)
    return buf.getvalue()


def _classify_duty_column(row) -> str:
    """Classifies a duty roster row into one of three columns: TA, PROF, or ASST_PROF."""
    role_val = str(getattr(row, "role", "")).strip().upper()
    desig_val = str(getattr(row, "designation", "")).strip().lower()

    if role_val == "TA" or "teaching assistant" in desig_val or desig_val == "ta":
        return "TA"
    if "assistant" in desig_val or "asst" in desig_val:
        return "ASST_PROF"
    if "prof" in desig_val or "faculty" in role_val:
        return "PROF"
    return "ASST_PROF"


def build_duty_roster_pdf(
    data_dir: str,
    out_dir: str,
    slot_filter: str = "ALL",
) -> bytes:
    """Generates a printable Duty Roster PDF: 1 slot per page, 3 sorted columns (TA, PROF, ASST PROF), permanent logo."""
    d_path, o_path = Path(data_dir), Path(out_dir)
    roster_df = pd.read_csv(o_path / "duty_roster.csv")
    if slot_filter != "ALL":
        roster_df = roster_df[roster_df["slot_id"].astype(str) == str(slot_filter)]

    roster_df = roster_df.copy()
    roster_df["_col_group"] = [_classify_duty_column(r) for r in roster_df.itertuples()]

    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=landscape(A4),
        leftMargin=10 * mm,
        rightMargin=10 * mm,
        topMargin=10 * mm,
        bottomMargin=10 * mm,
    )

    styles = getSampleStyleSheet()
    page_title_style = ParagraphStyle(
        "SlotRosterTitle",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=12.5,
        leading=15,
        textColor=colors.HexColor("#0F172A"),
        spaceAfter=2,
    )
    page_sub_style = ParagraphStyle(
        "SlotRosterSub",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8.5,
        leading=11,
        textColor=colors.HexColor("#475569"),
        spaceAfter=6,
    )
    col_hdr_style = ParagraphStyle(
        "DutyColHdr",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=9,
        leading=11,
        alignment=1,
        textColor=colors.white,
    )
    entry_style = ParagraphStyle(
        "DutyEntryCell",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=7.4,
        leading=9.2,
        textColor=colors.HexColor("#0F172A"),
    )

    story = []
    slots_sorted = (
        roster_df[["slot_id", "date", "start_time", "end_time"]]
        .drop_duplicates()
        .sort_values(["date", "start_time", "slot_id"])
        .itertuples(index=False)
    )

    col_specs = [
        ("TA", "TA (TEACHING ASSISTANTS)", colors.HexColor("#1E293B")),
        ("PROF", "PROF (PROFESSORS)", colors.HexColor("#0F172A")),
        ("ASST_PROF", "ASST PROF (ASSISTANT PROFESSORS)", colors.HexColor("#1E3A8A")),
    ]

    for page_idx, (sid, s_date, s_start, s_end) in enumerate(slots_sorted):
        if page_idx > 0:
            story.append(PageBreak())

        sub_slot = roster_df[roster_df["slot_id"].astype(str) == str(sid)].copy()
        header_text = Paragraph(
            f"FACULTY & INVIGILATOR DUTY CHART — SLOT {sid} ({s_date} | {s_start} – {s_end})",
            page_title_style,
        )
        counts_by_group = sub_slot["_col_group"].value_counts().to_dict()
        sub_text = Paragraph(
            f"Total Assigned: <b>{len(sub_slot)}</b>  |  "
            f"TA: <b>{counts_by_group.get('TA', 0)}</b>  |  "
            f"PROF: <b>{counts_by_group.get('PROF', 0)}</b>  |  "
            f"ASST PROF: <b>{counts_by_group.get('ASST_PROF', 0)}</b>",
            page_sub_style,
        )

        logo_img = _get_mnnit_pdf_logo(13, 13)
        title_stack = Table([[header_text], [sub_text]], colWidths=[258 * mm])
        title_stack.setStyle(
            TableStyle([
                ("LEFTPADDING", (0, 0), (-1, -1), 2),
                ("RIGHTPADDING", (0, 0), (-1, -1), 2),
                ("TOPPADDING", (0, 0), (-1, -1), 0),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
            ])
        )

        if logo_img is not None:
            top_banner = Table([[logo_img, title_stack]], colWidths=[16 * mm, 261 * mm])
            top_banner.setStyle(
                TableStyle([
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 0),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                    ("TOPPADDING", (0, 0), (-1, -1), 0),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ])
            )
            story.append(top_banner)
        else:
            story.append(title_stack)

        column_item_lists = []
        max_rows = 0
        for group_key, _, _ in col_specs:
            grp_df = sub_slot[sub_slot["_col_group"] == group_key].sort_values(
                ["room_id", "person_id", "department"]
            )
            items = []
            for r in grp_df.itertuples():
                role_label = ROLE_CLEAN.get(str(r.role), str(r.role))
                pwd_tag = " • [Ground Floor]" if int(getattr(r, "requires_ground_floor", 0)) == 1 else ""
                line_html = (
                    f"<b>Room {r.room_id}</b> — <b>{r.person_id}</b> ({r.department})<br/>"
                    f"<font color='#475569'>{r.designation} • {role_label}{pwd_tag}</font>"
                )
                items.append(Paragraph(line_html, entry_style))
            column_item_lists.append(items)
            if len(items) > max_rows:
                max_rows = len(items)

        three_col_rows = [[Paragraph(col_title, col_hdr_style) for _, col_title, _ in col_specs]]
        for r_i in range(max_rows):
            row_cells = []
            for c_i in range(3):
                if r_i < len(column_item_lists[c_i]):
                    row_cells.append(column_item_lists[c_i][r_i])
                else:
                    row_cells.append(Paragraph("<font color='#CBD5E1'>—</font>", entry_style))
            three_col_rows.append(row_cells)

        col_w = 277 * mm / 3.0
        roster_tbl = Table(three_col_rows, colWidths=[col_w, col_w, col_w], repeatRows=1)

        style_cmds = [
            ("BOX", (0, 0), (-1, -1), 0.9, colors.HexColor("#0F172A")),
            ("INNERGRID", (0, 0), (-1, -1), 0.45, colors.HexColor("#CBD5E1")),
            ("BACKGROUND", (0, 0), (0, 0), col_specs[0][2]),
            ("BACKGROUND", (1, 0), (1, 0), col_specs[1][2]),
            ("BACKGROUND", (2, 0), (2, 0), col_specs[2][2]),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("TOPPADDING", (0, 0), (-1, 0), 5),
            ("BOTTOMPADDING", (0, 0), (-1, 0), 5),
            ("TOPPADDING", (0, 1), (-1, -1), 3.5),
            ("BOTTOMPADDING", (0, 1), (-1, -1), 3.5),
            ("LEFTPADDING", (0, 0), (-1, -1), 5),
            ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ]
        for r_idx in range(1, len(three_col_rows)):
            bg_c = colors.white if r_idx % 2 == 1 else colors.HexColor("#F8FAFC")
            style_cmds.append(("BACKGROUND", (0, r_idx), (-1, r_idx), bg_c))

        roster_tbl.setStyle(TableStyle(style_cmds))
        story.append(roster_tbl)

    doc.build(story)
    buf.seek(0)
    return buf.getvalue()


def build_department_yearwise_schedule_pdf(
    data_dir: str,
    out_dir: str,
    dept_filter: str = "ALL",
) -> bytes:
    """Generates a Department-Wise Exam Schedule PDF grouped Year-Wise, 1 department per page, permanent logo."""
    d_path, o_path = Path(data_dir), Path(out_dir)
    tt_df = pd.read_csv(o_path / "daywise_course_timetable.csv")

    if dept_filter != "ALL":
        tt_df = tt_df[tt_df["department"] == dept_filter]

    tt_df = tt_df.copy()
    tt_df["semester_num"] = pd.to_numeric(tt_df["semester"], errors="coerce").fillna(1).astype(int)
    tt_df["academic_year"] = ((tt_df["semester_num"] + 1) // 2).map(
        lambda y: f"Year {y} (Semesters {2 * y - 1} & {2 * y})"
    )

    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=landscape(A4),
        leftMargin=12 * mm,
        rightMargin=12 * mm,
        topMargin=12 * mm,
        bottomMargin=12 * mm,
    )

    styles = getSampleStyleSheet()
    dept_banner_style = ParagraphStyle(
        "DeptBanner",
        parent=styles["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=15,
        leading=18,
        textColor=colors.HexColor("#0F172A"),
        spaceAfter=2,
    )
    dept_meta_style = ParagraphStyle(
        "DeptMeta",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9,
        leading=12,
        textColor=colors.HexColor("#475569"),
        spaceAfter=8,
    )
    year_hdr_style = ParagraphStyle(
        "YearHeader",
        parent=styles["Heading3"],
        fontName="Helvetica-Bold",
        fontSize=10.5,
        leading=13,
        textColor=colors.HexColor("#0F172A"),
        spaceBefore=6,
        spaceAfter=4,
    )

    story = []
    departments = sorted(tt_df["department"].dropna().unique())

    for idx, dept in enumerate(departments):
        if idx > 0:
            story.append(PageBreak())

        d_sub = tt_df[tt_df["department"] == dept].sort_values(
            ["academic_year", "date", "start_time", "exam_id"]
        )
        date_min = d_sub["date"].min()
        date_max = d_sub["date"].max()
        total_courses = len(d_sub)
        total_stu = int(pd.to_numeric(d_sub["registered_students"], errors="coerce").fillna(0).sum())

        meta_para = Paragraph(
            f"<b>Total Courses:</b> {total_courses}  |  "
            f"<b>Total Enrollments:</b> {total_stu:,}<br/>"
            f"<b>Schedule Window:</b> {date_min} to {date_max}",
            dept_meta_style,
        )
        logo_img = _get_mnnit_pdf_logo(13, 13)
        if logo_img is not None:
            info_tbl = Table(
                [[
                    logo_img,
                    Paragraph(f"DEPARTMENT EXAMINATION SCHEDULE — {dept}", dept_banner_style),
                    meta_para,
                ]],
                colWidths=[16 * mm, 141 * mm, 116 * mm],
            )
        else:
            info_tbl = Table(
                [[
                    Paragraph(f"DEPARTMENT EXAMINATION SCHEDULE — {dept}", dept_banner_style),
                    meta_para,
                ]],
                colWidths=[155 * mm, 118 * mm],
            )

        info_tbl.setStyle(
            TableStyle([
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F1F5F9")),
                ("BOX", (0, 0), (-1, -1), 0.8, colors.HexColor("#0F172A")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ])
        )
        story.append(info_tbl)
        story.append(Spacer(1, 3 * mm))

        for yr_label, yr_grp in d_sub.groupby("academic_year", sort=True):
            yr_stu = int(pd.to_numeric(yr_grp["registered_students"], errors="coerce").fillna(0).sum())
            story.append(
                Paragraph(
                    f"{yr_label}  —  {len(yr_grp)} Courses ({yr_stu:,} Student Enrollments)",
                    year_hdr_style,
                )
            )

            rows_data = [
                ["Date", "Slot", "Time Window", "Sem", "Course Code", "Course Title", "Duration", "Students"]
            ]
            for r in yr_grp.itertuples():
                rows_data.append([
                    str(r.date),
                    str(r.slot_id),
                    f"{r.start_time} - {r.end_time}",
                    f"Sem {r.semester}",
                    str(r.exam_id),
                    str(r.subject_name),
                    f"{r.duration_minutes} min",
                    str(r.registered_students),
                ])

            col_widths = [26 * mm, 16 * mm, 34 * mm, 18 * mm, 28 * mm, 117 * mm, 20 * mm, 20 * mm]
            yr_tbl = Table(rows_data, colWidths=col_widths, repeatRows=1)
            yr_tbl.setStyle(
                TableStyle([
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F172A")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, 0), 8),
                    ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
                    ("FONTSIZE", (0, 1), (-1, -1), 7.8),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                    ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
                    ("ALIGN", (1, 0), (1, -1), "CENTER"),
                    ("ALIGN", (3, 0), (3, -1), "CENTER"),
                    ("ALIGN", (6, 0), (7, -1), "RIGHT"),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("TOPPADDING", (0, 0), (-1, -1), 3.5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
                    ("LEFTPADDING", (0, 0), (-1, -1), 4),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                ])
            )
            story.append(yr_tbl)
            story.append(Spacer(1, 2.5 * mm))

    doc.build(story)
    buf.seek(0)
    return buf.getvalue()


def build_clean_excel_workbook(data_dir: str, out_dir: str) -> bytes:
    """Exports a clean, formatted Excel workbook with human-readable headers and auto-fitted columns."""
    d_path, o_path = Path(data_dir), Path(out_dir)

    timetable = pd.read_csv(o_path / "daywise_course_timetable.csv")
    seating = pd.read_csv(o_path / "seating_plan.csv")
    roster = pd.read_csv(o_path / "duty_roster.csv")
    report = json.loads((o_path / "validation_report.json").read_text())

    tt_clean = timetable[[
        "date", "slot_id", "start_time", "end_time", "exam_id",
        "subject_name", "department", "semester", "duration_minutes", "registered_students"
    ]].rename(columns={
        "date": "Exam Date",
        "slot_id": "Session Slot",
        "start_time": "Start Time",
        "end_time": "End Time",
        "exam_id": "Course Code",
        "subject_name": "Course Title",
        "department": "Department",
        "semester": "Semester",
        "duration_minutes": "Duration (Minutes)",
        "registered_students": "Enrolled Students",
    })

    seat_clean = seating[[
        "slot_id", "room_id", "seat_id", "row", "column",
        "student_id", "department", "semester", "exam_id", "requires_ground_floor"
    ]].copy()
    seat_clean["requires_ground_floor"] = seat_clean["requires_ground_floor"].map({1: "Yes (Ground Floor)", 0: "No"})
    seat_clean = seat_clean.rename(columns={
        "slot_id": "Session Slot",
        "room_id": "Room Number",
        "seat_id": "Seat Position",
        "row": "Row Number",
        "column": "Column Number",
        "student_id": "Student ID",
        "department": "Department",
        "semester": "Semester",
        "exam_id": "Course Code",
        "requires_ground_floor": "PwD Ground Floor Required",
    })

    roster_clean = roster[[
        "date", "start_time", "end_time", "slot_id", "room_id",
        "person_id", "designation", "department", "role", "requires_ground_floor"
    ]].copy()
    roster_clean["role"] = roster_clean["role"].map(ROLE_CLEAN).fillna(roster_clean["role"])
    roster_clean["requires_ground_floor"] = roster_clean["requires_ground_floor"].map({1: "Yes (Ground Floor)", 0: "No"})
    roster_clean = roster_clean.rename(columns={
        "date": "Exam Date",
        "start_time": "Start Time",
        "end_time": "End Time",
        "slot_id": "Session Slot",
        "room_id": "Room Number",
        "person_id": "Personnel ID",
        "designation": "Academic Designation",
        "department": "Department",
        "role": "Assigned Duty Role",
        "requires_ground_floor": "PwD Ground Floor Required",
    })

    rooms_df = pd.read_csv(d_path / "rooms.csv")
    occ_summary = (
        seating.groupby(["slot_id", "room_id"])
        .agg(
            Seated_Students=("student_id", "count"),
            Departments_Present=("department", lambda x: ", ".join(sorted(x.unique()))),
            Department_Count=("department", "nunique"),
        )
        .reset_index()
        .merge(rooms_df[["room_id", "floor", "exam_capacity"]], on="room_id")
    )
    occ_summary["Utilization (%)"] = (100.0 * occ_summary["Seated_Students"] / occ_summary["exam_capacity"]).round(1)
    occ_clean = occ_summary[[
        "slot_id", "room_id", "floor", "Seated_Students", "exam_capacity",
        "Utilization (%)", "Department_Count", "Departments_Present"
    ]].rename(columns={
        "slot_id": "Session Slot",
        "room_id": "Room Number",
        "floor": "Floor Level",
        "Seated_Students": "Occupied Seats",
        "exam_capacity": "Total Room Capacity",
        "Department_Count": "Number of Departments",
        "Departments_Present": "Departments Seated",
    })

    audit_rows = [
        {"Audit Metric": "Validation Status", "Result": report["status"]},
        {"Audit Metric": "Constraint Violations Count", "Result": report["constraint_violations_count"]},
        {"Audit Metric": "Total Courses Scheduled", "Result": report["total_exams_scheduled"]},
        {"Audit Metric": "Total Student Registrations Seated", "Result": report["total_registrations_seated"]},
        {"Audit Metric": "Active Regular Room-Sessions", "Result": report["active_regular_room_sessions"]},
        {"Audit Metric": "Average Room Utilization (%)", "Result": report["average_room_utilization_pct"]},
        {"Audit Metric": "Minimum TA Duties Assigned", "Result": report["ta_min_duties"]},
        {"Audit Metric": "Maximum TA Duties Assigned", "Result": report["ta_max_duties"]},
        {"Audit Metric": "TA Duty Workload Spread", "Result": report["ta_workload_spread"]},
        {"Audit Metric": "PwD Ground-Floor Compliance (%)", "Result": report["pwd_compliance_pct"]},
    ]
    audit_clean = pd.DataFrame(audit_rows)

    sheets = {
        "Course Timetable": tt_clean,
        "Room Occupancy": occ_clean,
        "Student Seating Plan": seat_clean,
        "Faculty & TA Roster": roster_clean,
        "Validation Summary": audit_clean,
    }

    buf = io.BytesIO()
    header_fill = PatternFill(start_color="0F172A", end_color="0F172A", fill_type="solid")
    header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    body_font = Font(name="Calibri", size=10.5, color="0F172A")

    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        for sheet_name, df in sheets.items():
            df.to_excel(writer, sheet_name=sheet_name, index=False)
            ws = writer.sheets[sheet_name]
            ws.freeze_panes = "A2"

            for col_idx, col_name in enumerate(df.columns, start=1):
                cell = ws.cell(row=1, column=col_idx)
                cell.fill = header_fill
                cell.font = header_font
                cell.alignment = Alignment(horizontal="left", vertical="center")

                max_len = max(
                    len(str(col_name)),
                    df[col_name].astype(str).map(len).max() if len(df) > 0 else 0,
                )
                ws.column_dimensions[get_column_letter(col_idx)].width = min(max_len + 5, 42)

            for row_cells in ws.iter_rows(min_row=2, max_row=ws.max_row):
                for c in row_cells:
                    c.font = body_font
                    c.alignment = Alignment(horizontal="left", vertical="center")

    buf.seek(0)
    return buf.getvalue()