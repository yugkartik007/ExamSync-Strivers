import base64
import hashlib
import io
import json
import shutil
import socket
import zipfile
from pathlib import Path
from urllib.parse import quote
import pandas as pd
import streamlit as st
from PIL import Image as PILImage
from export_utils import (
    build_clean_excel_workbook,
    build_department_yearwise_schedule_pdf,
    build_duty_roster_pdf,
    build_individual_invigilator_pdf,
    build_room_attendance_sheet_pdf,
    build_seating_plan_pdf,
    build_student_admit_card_pdf,
    generate_qr_png_bytes,
)
from solver import rebuild_window_and_availability, solve_examsync
from diff_and_relax import (
    apply_constraint_relaxations,
    capture_schedule_snapshot,
    compute_schedule_diff,
    diagnose_shortage_options,
)
from classroom_3d import render_3d_classroom
from landing_3d import render_spatial_front_page
from liquid_glass import inject_liquid_glass_theme
from contributors import render_contributors_section
from heavy_fx import (
    inject_heavy_ambient_engine,
    render_3d_command_telemetry,
    render_duty_balance_visualizer,
    render_emergency_seismic_console,
    render_interactive_gantt_timeline,
    render_login_security_header,
    render_student_holographic_pass,
)

DATA_DIR = Path("data")
BACKUP_DIR = Path("data_backup")
OUT_DIR = Path("outputs")
CUSTOM_LOGO_PATH = Path("institute_logo.png")

ADMIN_CREDENTIALS = {
    "admin": "strivers2026",
    "controller": "mnnit2026",
}
STUDENT_DEMO_PASSWORDS = {"mnnit123", "student123"}

if DATA_DIR.exists() and not BACKUP_DIR.exists():
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    for csv_file in DATA_DIR.glob("*.csv"):
        shutil.copy2(csv_file, BACKUP_DIR / csv_file.name)

st.set_page_config(
    page_title="EXAMSYNC // Team Strivers — MNNIT Allahabad",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ==============================================================================
# HELPERS
# ==============================================================================
def get_default_portal_base_url(port: int = 8501) -> str:
    """Returns this Mac's local Wi-Fi/hotspot URL for instant same-network QR downloads."""
    for target in [("10.255.255.255", 1), ("8.8.8.8", 80)]:
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sock.settimeout(0.3)
            sock.connect(target)
            local_ip = sock.getsockname()[0]
            sock.close()
            if local_ip and not local_ip.startswith("127."):
                return f"http://{local_ip}:{port}"
        except Exception:
            continue
    try:
        local_ip = socket.gethostbyname(socket.gethostname())
        if local_ip and not local_ip.startswith("127."):
            return f"http://{local_ip}:{port}"
    except Exception:
        pass
    return f"http://localhost:{port}"


def get_mnnit_logo_html(size_px: int = 150) -> str:
    """Loads uploaded institute_logo.png first, then mnnit_logo.*, or renders a fallback vector crest."""
    for ext in ["institute_logo.png", "mnnit_logo.png", "mnnit_logo.jpg", "mnnit_logo.svg"]:
        p = Path(ext)
        if p.exists():
            mime = "image/svg+xml" if ext.endswith(".svg") else "image/png"
            b64 = base64.b64encode(p.read_bytes()).decode("utf-8")
            return (
                f"<img src='data:{mime};base64,{b64}' "
                f"style='width:{size_px}px; height:{size_px}px; object-fit:contain; border-radius:20px; "
                f"filter:drop-shadow(0 0 28px rgba(210,255,0,0.42));' />"
            )
    return f"""
    <svg width="{size_px}" height="{size_px}" viewBox="0 0 120 120" fill="none" xmlns="http://www.w3.org/2000/svg" style="filter: drop-shadow(0 0 26px rgba(210, 255, 0, 0.35));">
        <path d="M60 8L104 26V58C104 86.5 85.2 106.8 60 114C34.8 106.8 16 86.5 16 58V26L60 8Z" fill="#121316" stroke="#D2FF00" stroke-width="3.5"/>
        <path d="M60 16L96 31V57C96 81.2 80.4 98.5 60 105C39.6 98.5 24 81.2 24 57V31L60 16Z" stroke="rgba(210,255,0,0.35)" stroke-width="1.5"/>
        <circle cx="60" cy="48" r="16" stroke="#D2FF00" stroke-width="2.5" stroke-dasharray="5 3"/>
        <path d="M40 74C46 70 54 70 60 74C66 70 74 70 80 74V85C74 81 66 81 60 85C54 81 46 81 40 85V74Z" fill="#D2FF00"/>
        <text x="60" y="52" text-anchor="middle" fill="#FFFFFF" font-family="monospace" font-weight="800" font-size="11" letter-spacing="1">MNNIT</text>
    </svg>
    """


def get_registered_student_map() -> dict[str, str]:
    """Returns a lowercase -> canonical student_id lookup from seating_plan.csv or data/students.csv."""
    for candidate in [OUT_DIR / "seating_plan.csv", DATA_DIR / "students.csv"]:
        if candidate.exists():
            try:
                df = pd.read_csv(candidate, usecols=["student_id"])
                ids = sorted(df["student_id"].dropna().astype(str).str.strip().unique())
                return {sid.lower(): sid for sid in ids}
            except Exception:
                continue
    return {}


POLICY_LABELS = {
    "exam_start_date": "Exam Start Date",
    "exam_calendar_days": "Calendar Window (Days)",
    "allowed_weekdays": "Allowed Weekdays",
    "slots_per_day": "Sessions per Day",
    "faculty_per_regular_room": "Faculty per Regular Room",
    "ta_students_per_assistant": "Seat Ratio per TA",
    "min_departments_per_regular_room": "Minimum Departments per Room",
    "adjacency": "Seat Separation Rule",
    "ta_max_workload_difference": "Max TA Duty Spread",
    "min_reserve_faculty_per_active_slot": "Minimum Reserve Faculty per Slot",
    "max_reserve_faculty_per_active_slot": "Maximum Reserve Faculty per Slot",
    "faculty_per_sick_room": "Faculty per Sick Room",
    "ta_per_sick_room": "TAs per Sick Room",
    "sick_room_duty_counts_as_regular": "Sick Room Counts as Regular Duty",
    "reserve_base": "Reserve Base Location",
    "ground_floor_number": "Accessible Ground Floor Number",
}
REVERSE_POLICY_LABELS = {v: k for k, v in POLICY_LABELS.items()}

ROLE_LABELS = {
    "Faculty_Regular": "Regular Invigilator",
    "Faculty_Sick_Room": "Sick-Room Invigilator",
    "Faculty_Reserve": "Reserve Invigilator",
    "TA": "Teaching Assistant",
}

DEPT_PALETTE = {
    "CSE": ("#172554", "#93C5FD", "#3B82F6"),
    "IT":  ("#1E1B4B", "#C7D2FE", "#6366F1"),
    "ECE": ("#064E3B", "#6EE7B7", "#10B981"),
    "EE":  ("#451A03", "#FDE68A", "#F59E0B"),
    "ME":  ("#4C0519", "#FECDD3", "#F43F5E"),
    "CE":  ("#3B0764", "#E9D5FF", "#A855F7"),
    "CH":  ("#083344", "#A5F3FC", "#06B6D4"),
    "BT":  ("#1A2E05", "#D9F99D", "#84CC16"),
}


def get_dept_colors(dept_code) -> tuple[str, str, str]:
    key = str(dept_code).strip().upper()
    return DEPT_PALETTE.get(key, ("#1E293B", "#F8FAFC", "#475569"))




def build_student_admit_card_pdf(
    reg_no_or_data_dir: str,
    student_row_or_out_dir=None,
    seat_df=None,
    *,
    student_id: str | None = None,
    qr_payload: str | None = None,
) -> bytes:
    """Generates a print-ready PDF Admit Card supporting both (data_dir, out_dir, student_id=..., qr_payload=...) and (reg_no, student_row, seat_df)."""
    import io as _io
    from pathlib import Path as _Path
    import pandas as _pd
    from reportlab.lib.pagesizes import A4
    from reportlab.lib import colors
    from reportlab.pdfgen import canvas as _canvas
    from reportlab.lib.utils import ImageReader
    import qrcode as _qrcode

    student_row: dict | None = None
    reg_no = str(reg_no_or_data_dir or "").strip()

    if student_id is not None:
        reg_no = str(student_id).strip()
        data_dir = _Path(str(reg_no_or_data_dir)) if reg_no_or_data_dir else None
        out_dir = _Path(str(student_row_or_out_dir)) if student_row_or_out_dir else None

        # Load student row from CSVs in data_dir or out_dir if available
        for folder in [data_dir, out_dir]:
            if folder and folder.exists():
                for fname in ("students.csv", "student_master.csv", "registrations.csv"):
                    f = folder / fname
                    if f.exists():
                        try:
                            sdf = _pd.read_csv(f)
                            rcol = next((c for c in ("Reg_No", "Registration_No", "Student_ID", "Roll_No", "reg_no") if c in sdf.columns), None)
                            if rcol:
                                m = sdf[sdf[rcol].astype(str).str.strip() == reg_no]
                                if not m.empty:
                                    student_row = m.iloc[0].to_dict()
                                    break
                        except Exception:
                            pass
            if student_row:
                break

        # Load seating/exam schedule dataframe from out_dir if seat_df wasn't passed
        if seat_df is None and out_dir and out_dir.exists():
            for fname in ("seating_plan.csv", "allocated_seats.csv", "exam_seating.csv", "timetable.csv", "schedule.csv"):
                f = out_dir / fname
                if f.exists():
                    try:
                        seat_df = _pd.read_csv(f)
                        break
                    except Exception:
                        pass
    else:
        if isinstance(student_row_or_out_dir, dict):
            student_row = student_row_or_out_dir

    buf = _io.BytesIO()
    c = _canvas.Canvas(buf, pagesize=A4)
    width, height = A4

    # Header band
    c.setFillColor(colors.HexColor("#0B0D12"))
    c.rect(0, height - 108, width, 108, fill=1, stroke=0)

    c.setFillColor(colors.HexColor("#D2FF00"))
    c.setFont("Helvetica-Bold", 9)
    c.drawString(36, height - 34, "TEAM STRIVERS  •  EXAMSYNC OFFICIAL ADMIT CARD")

    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 18)
    c.drawString(36, height - 58, "MOTILAL NEHRU NATIONAL INSTITUTE OF TECHNOLOGY")

    c.setFillColor(colors.HexColor("#A1A1AA"))
    c.setFont("Helvetica", 10.5)
    c.drawString(36, height - 78, "Examination Hall Ticket & Spatial Seat Allocation Pass")

    # Optional active institute logo
    try:
        logo_bytes = get_active_logo_bytes() if "get_active_logo_bytes" in globals() else None
        if logo_bytes:
            c.drawImage(ImageReader(_io.BytesIO(logo_bytes)), width - 96, height - 92, width=56, height=56, mask="auto")
    except Exception:
        pass

    # Student metadata card
    stu_name = ""
    stu_branch = ""
    stu_pwd = ""
    if student_row:
        stu_name = str(student_row.get("Name") or student_row.get("Student_Name") or student_row.get("name") or "")
        stu_branch = str(student_row.get("Branch") or student_row.get("Department") or student_row.get("branch") or "")
        pwd_val = student_row.get("PwD") or student_row.get("Is_PwD") or student_row.get("pwd") or ""
        if str(pwd_val).strip().lower() in ("1", "true", "yes", "y", "pwd"):
            stu_pwd = "Yes (Ground Floor Priority)"

    y = height - 142
    c.setFillColor(colors.HexColor("#F8FAFC"))
    c.setStrokeColor(colors.HexColor("#CBD5E1"))
    c.roundRect(36, y - 78, width - 215, 84, 8, fill=1, stroke=1)

    c.setFillColor(colors.HexColor("#0F172A"))
    c.setFont("Helvetica-Bold", 13)
    c.drawString(48, y - 20, f"Registration No.: {reg_no}")

    c.setFont("Helvetica", 11)
    if stu_name and stu_name.lower() != "nan":
        c.drawString(48, y - 40, f"Student Name: {stu_name}")
    if stu_branch and stu_branch.lower() != "nan":
        c.drawString(48, y - 58, f"Branch / Dept: {stu_branch}")
    if stu_pwd:
        c.setFillColor(colors.HexColor("#15803D"))
        c.setFont("Helvetica-Bold", 10)
        c.drawString(48, y - 73, f"Accessibility: {stu_pwd}")

    # QR Code on top-right of body
    try:
        payload = qr_payload or f"EXAMSYNC|REG:{reg_no}"
        qr_img = _qrcode.make(payload)
        qr_buf = _io.BytesIO()
        qr_img.save(qr_buf, format="PNG")
        qr_buf.seek(0)
        c.setStrokeColor(colors.HexColor("#CBD5E1"))
        c.roundRect(width - 164, y - 78, 128, 84, 8, fill=0, stroke=1)
        c.drawImage(ImageReader(qr_buf), width - 134, y - 66, width=68, height=68, mask="auto")
    except Exception:
        pass

    # Exam & Seat Table
    ty = y - 112
    c.setFillColor(colors.HexColor("#0F172A"))
    c.setFont("Helvetica-Bold", 12)
    c.drawString(36, ty, "Allocated Examination & Seating Schedule")
    ty -= 18

    c.setFillColor(colors.HexColor("#1E293B"))
    c.rect(36, ty - 4, width - 72, 22, fill=1, stroke=0)
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 9.5)
    c.drawString(44, ty + 3, "Course")
    c.drawString(165, ty + 3, "Date & Session")
    c.drawString(335, ty + 3, "Room")
    c.drawString(425, ty + 3, "Seat / Bench")
    ty -= 20

    rows_drawn = 0
    if seat_df is not None and hasattr(seat_df, "empty") and not seat_df.empty:
        reg_col = next((col for col in ("Reg_No", "Registration_No", "Student_ID", "Roll_No", "reg_no") if col in seat_df.columns), None)
        sub_df = seat_df[seat_df[reg_col].astype(str).str.strip() == reg_no] if reg_col else seat_df.head(0)

        for _, r in sub_df.iterrows():
            if ty < 90:
                c.showPage()
                ty = height - 60
            course = str(r.get("Course_Code") or r.get("Course") or r.get("Subject") or "-")
            dt = str(r.get("Date") or r.get("Exam_Date") or "")
            slot = str(r.get("Slot") or r.get("Session") or "")
            when = f"{dt} ({slot})".strip(" ()") or "-"
            room = str(r.get("Room") or r.get("Room_ID") or r.get("Hall") or "-")
            seat = str(r.get("Seat") or r.get("Seat_No") or r.get("Bench") or "-")

            if rows_drawn % 2 == 0:
                c.setFillColor(colors.HexColor("#F1F5F9"))
                c.rect(36, ty - 4, width - 72, 18, fill=1, stroke=0)

            c.setFillColor(colors.HexColor("#0F172A"))
            c.setFont("Helvetica", 9.5)
            c.drawString(44, ty + 2, course[:22])
            c.drawString(165, ty + 2, when[:32])
            c.drawString(335, ty + 2, room[:16])
            c.setFont("Helvetica-Bold", 9.5)
            c.drawString(425, ty + 2, seat[:22])
            ty -= 18
            rows_drawn += 1

    if rows_drawn == 0:
        c.setFillColor(colors.HexColor("#475569"))
        c.setFont("Helvetica-Oblique", 10)
        c.drawString(44, ty, "No seat assignments found yet for this registration number. Generate or select an active schedule.")

    # Footer
    c.setStrokeColor(colors.HexColor("#CBD5E1"))
    c.line(36, 56, width - 36, 56)
    c.setFillColor(colors.HexColor("#64748B"))
    c.setFont("Helvetica", 8.5)
    c.drawString(36, 40, "Carry a valid institute ID card alongside this Admit Card. Scan QR for instant verification.")
    c.drawRightString(width - 36, 40, "Generated by ExamSync • Team Strivers")

    c.showPage()
    c.save()
    buf.seek(0)
    return buf.getvalue()


def render_dept_key_bar() -> None:
    """Renders a compact, interactive Liquid Glass branch dock with hover tooltips."""
    full_names = {
        "CSE": "Computer Science & Engg",
        "IT": "Information Technology",
        "ECE": "Electronics & Comm.",
        "EE": "Electrical Engg",
        "ME": "Mechanical Engg",
        "CE": "Civil Engg",
        "CH": "Chemical Engg",
        "BT": "Biotechnology",
    }
    pills = "".join(
        f"<span class='dept-pill' title='{full_names.get(d, d)}' "
        f"style='--dp-bg:{bg}; --dp-fg:{fg}; --dp-bd:{bd};'>"
        f"<span class='dept-dot'></span>{d}</span>"
        for d, (bg, fg, bd) in DEPT_PALETTE.items()
    )
    st.markdown(
        f"<div class='dept-dock'>"
        f"<span class='dept-dock-label'>BRANCHES</span>"
        f"<div class='dept-dock-pills'>{pills}</div>"
        f"</div>",
        unsafe_allow_html=True,
    )


def nav_go(role_key: str, target_page: str) -> None:
    st.session_state[role_key] = target_page
    st.rerun()


# ==============================================================================
# LUXURY DARK UI & MOTION DESIGN SYSTEM
# ==============================================================================
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Syncopate:wght@700&family=Space+Grotesk:wght@600;700&family=Instrument+Serif:ital@0;1&family=Syne:wght@800&family=Plus+Jakarta+Sans:wght@400;500;600;700&family=JetBrains+Mono:wght@500;600;700&display=swap');

    :root {
        --bg-void: #07080A;
        --bg-surface: rgba(16, 18, 23, 0.78);
        --bg-elevated: rgba(22, 25, 34, 0.88);
        --border-subtle: rgba(255, 255, 255, 0.08);
        --border-hover: rgba(255, 255, 255, 0.19);
        --accent: #D2FF00;
        --accent-soft: rgba(210, 255, 0, 0.12);
        --text-main: #FAFAFA;
        --text-muted: #A1A1AA;
    }

    html, body, [class*="css"] {
        font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
        color: var(--text-main);
    }

    /* Hide default Streamlit chrome for a native web-app feel */
    #MainMenu, footer { visibility: hidden; }
    header[data-testid="stHeader"] {
        background: transparent !important;
        backdrop-filter: none !important;
    }

    /* Ambient breathing aurora + micro-grid background */
    [data-testid="stAppViewContainer"] {
        background-color: var(--bg-void);
        background-image:
            radial-gradient(ellipse 68% 42% at 18% -6%, rgba(210, 255, 0, 0.085), transparent 62%),
            radial-gradient(ellipse 52% 40% at 88% 8%, rgba(56, 189, 248, 0.065), transparent 60%),
            radial-gradient(ellipse 60% 45% at 50% 108%, rgba(139, 92, 246, 0.05), transparent 65%),
            radial-gradient(rgba(255, 255, 255, 0.045) 1px, transparent 1px);
        background-size: 100% 100%, 100% 100%, 100% 100%, 28px 28px;
        animation: pageReveal 0.55s cubic-bezier(0.16, 1, 0.3, 1) both;
    }

    /* Minimal, glassmorphic left rail */
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, rgba(10, 11, 15, 0.96) 0%, rgba(7, 8, 10, 0.98) 100%) !important;
        border-right: 1px solid rgba(255, 255, 255, 0.07) !important;
    }
    [data-testid="stSidebar"] .block-container {
        padding: 1.5rem 1.2rem 2rem 1.2rem !important;
    }

    .block-container {
        padding-top: 2rem !important;
        padding-bottom: 4.5rem !important;
        padding-left: 3rem !important;
        padding-right: 3rem !important;
        max-width: 1440px;
    }

    /* Keyframes */
    @keyframes pageReveal {
        0% { opacity: 0; transform: translateY(10px); }
        100% { opacity: 1; transform: translateY(0); }
    }
    @keyframes staggerUp {
        0% { opacity: 0; transform: translateY(18px) scale(0.985); }
        100% { opacity: 1; transform: translateY(0) scale(1); }
    }
    @keyframes crestEntrance {
        0% { opacity: 0; transform: scale(0.75); }
        100% { opacity: 1; transform: scale(1); }
    }
    @keyframes crestFloat {
        0%, 100% { transform: translateY(0px); }
        50% { transform: translateY(-7px); }
    }
    @keyframes orbitSpin {
        0% { transform: translate(-50%, -50%) rotate(0deg); }
        100% { transform: translate(-50%, -50%) rotate(360deg); }
    }
    @keyframes striversSlam {
        0% { opacity: 0; letter-spacing: 0.28em; transform: translateY(18px); }
        100% { opacity: 1; letter-spacing: 0.06em; transform: translateY(0); }
    }
    @keyframes membersRise {
        0% { opacity: 0; transform: translateY(14px); }
        100% { opacity: 1; transform: translateY(0); }
    }
    @keyframes pulseBeacon {
        0%, 100% { opacity: 1; transform: scale(1); box-shadow: 0 0 10px #D2FF00; }
        50% { opacity: 0.5; transform: scale(0.84); box-shadow: 0 0 4px #D2FF00; }
    }
    @keyframes shimmerSweep {
        0% { background-position: -220% 0; }
        100% { background-position: 220% 0; }
    }
    @keyframes marqueeScroll {
        0% { transform: translateX(0%); }
        100% { transform: translateX(-50%); }
    }
    @keyframes trainShuttle {
        0% { transform: translateX(-160px); }
        48% { transform: translateX(160px); }
        50% { transform: translateX(160px); }
        98% { transform: translateX(-160px); }
        100% { transform: translateX(-160px); }
    }

    /* ================= INTRO LANDING STAGE ================= */
    .landing-stage {
        position: relative;
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        text-align: center;
        padding: 34px 20px 18px 20px;
    }
    @keyframes titleSheen {
        0% { background-position: 0% 50%; }
        50% { background-position: 100% 50%; }
        100% { background-position: 0% 50%; }
    }
    .event-masthead {
        position: relative;
        z-index: 3;
        display: inline-flex;
        flex-direction: column;
        align-items: center;
        gap: 10px;
        padding: 15px 34px 14px 34px;
        margin-bottom: 26px;
        border-radius: 18px;
        background:
            radial-gradient(ellipse 85% 65% at 50% 0%, rgba(210, 255, 0, 0.14), transparent 72%),
            linear-gradient(160deg, rgba(20, 23, 33, 0.9) 0%, rgba(10, 12, 17, 0.95) 100%);
        backdrop-filter: blur(18px);
        -webkit-backdrop-filter: blur(18px);
        border: 1px solid rgba(255, 255, 255, 0.1);
        border-top: 1px solid rgba(210, 255, 0, 0.45);
        box-shadow:
            0 18px 44px -18px rgba(0, 0, 0, 0.9),
            0 0 32px -12px rgba(210, 255, 0, 0.24),
            inset 0 1px 0 rgba(255, 255, 255, 0.08);
        animation: membersRise 0.65s cubic-bezier(0.16, 1, 0.3, 1) 0.08s both;
        transition: transform 0.25s cubic-bezier(0.16, 1, 0.3, 1), border-color 0.25s ease, box-shadow 0.25s ease;
    }
    .event-masthead:hover {
        transform: translateY(-3px);
        border-color: rgba(210, 255, 0, 0.55);
        box-shadow:
            0 22px 50px -16px rgba(0, 0, 0, 0.95),
            0 0 42px -10px rgba(210, 255, 0, 0.35);
    }
    .event-masthead::before,
    .event-masthead::after {
        content: "";
        position: absolute;
        width: 10px;
        height: 10px;
        border-color: rgba(210, 255, 0, 0.65);
        border-style: solid;
        pointer-events: none;
    }
    .event-masthead::before {
        top: 6px; left: 6px;
        border-width: 1.5px 0 0 1.5px;
        border-radius: 3px 0 0 0;
    }
    .event-masthead::after {
        bottom: 6px; right: 6px;
        border-width: 0 1.5px 1.5px 0;
        border-radius: 0 0 3px 0;
    }
    .event-title-row {
        display: flex;
        align-items: center;
        justify-content: center;
        gap: 14px;
    }
    .event-hairline {
        width: 34px;
        height: 1px;
        background: linear-gradient(90deg, transparent, rgba(210, 255, 0, 0.75));
    }
    .event-hairline.right {
        background: linear-gradient(90deg, rgba(210, 255, 0, 0.75), transparent);
    }
    .event-live-dot {
        width: 7px;
        height: 7px;
        border-radius: 50%;
        background: #D2FF00;
        box-shadow: 0 0 10px #D2FF00;
        animation: pulseBeacon 2s infinite;
        flex-shrink: 0;
    }
    .event-main-heading {
        font-family: 'Syncopate', sans-serif;
        font-size: clamp(13px, 1.55vw, 18px);
        font-weight: 700;
        letter-spacing: 0.22em;
        text-transform: uppercase;
        background: linear-gradient(110deg, #FFFFFF 0%, #D2FF00 38%, #F4FFAE 55%, #FFFFFF 100%);
        background-size: 220% auto;
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        animation: titleSheen 5.5s ease-in-out infinite;
        line-height: 1.1;
    }
    .event-hosts-row {
        display: flex;
        align-items: center;
        justify-content: center;
        flex-wrap: wrap;
        gap: 10px;
        padding-top: 8px;
        border-top: 1px solid rgba(255, 255, 255, 0.08);
        width: 100%;
    }
    .event-club-pill {
        font-family: 'Space Grotesk', sans-serif;
        font-size: 12px;
        font-weight: 700;
        letter-spacing: 0.1em;
        text-transform: uppercase;
        color: #D2FF00;
        background: rgba(210, 255, 0, 0.1);
        border: 1px solid rgba(210, 255, 0, 0.32);
        padding: 3px 12px;
        border-radius: 999px;
    }
    .event-x {
        font-family: 'Instrument Serif', Georgia, serif;
        font-style: italic;
        font-size: 18px;
        color: #38BDF8;
        line-height: 1;
        text-shadow: 0 0 12px rgba(56, 189, 248, 0.55);
    }
    .event-dept-txt {
        font-family: 'Space Grotesk', sans-serif;
        font-size: 12.5px;
        font-weight: 600;
        letter-spacing: 0.12em;
        text-transform: uppercase;
        color: #E4E4E7;
    }

    .splash-crest-stage {
        position: relative;
        width: 196px;
        height: 196px;
        display: flex;
        align-items: center;
        justify-content: center;
        margin-bottom: 18px;
        animation: crestEntrance 0.75s cubic-bezier(0.16, 1, 0.3, 1) 0.2s both;
    }
    .splash-orbit-ring {
        position: absolute;
        top: 50%;
        left: 50%;
        width: 188px;
        height: 188px;
        border-radius: 50%;
        border: 1px dashed rgba(210, 255, 0, 0.28);
        animation: orbitSpin 26s linear infinite;
    }
    .splash-crest {
        animation: crestFloat 4.2s ease-in-out infinite;
        z-index: 2;
    }
    .splash-institute {
        font-family: 'JetBrains Mono', monospace;
        font-size: 13px;
        font-weight: 600;
        letter-spacing: 0.18em;
        color: #A1A1AA;
        text-transform: uppercase;
        line-height: 1.5;
        max-width: 780px;
        margin-bottom: 22px;
        animation: membersRise 0.6s ease 0.35s both;
    }
    .splash-team-kicker {
        font-family: 'JetBrains Mono', monospace;
        font-size: 11px;
        letter-spacing: 0.3em;
        color: #71717A;
        text-transform: uppercase;
        margin-bottom: 6px;
        animation: membersRise 0.6s ease 0.45s both;
    }
    .splash-team-name {
        font-family: 'Syne', sans-serif;
        font-size: clamp(50px, 7.5vw, 86px);
        font-weight: 800;
        color: #FAFAFA;
        text-transform: uppercase;
        line-height: 0.98;
        margin: 0 0 24px 0;
        animation: striversSlam 0.75s cubic-bezier(0.16, 1, 0.3, 1) 0.5s both;
    }
    .splash-team-name span { color: #D2FF00; }
    .train-line-stage {
        width: min(460px, 86vw);
        margin: 4px auto 24px auto;
        position: relative;
        height: 22px;
        display: flex;
        align-items: center;
        justify-content: center;
        animation: membersRise 0.65s ease 0.58s both;
    }
    .train-rail {
        position: absolute;
        left: 0;
        right: 0;
        height: 2px;
        background: linear-gradient(90deg, rgba(255,255,255,0.04), rgba(210,255,0,0.48) 50%, rgba(255,255,255,0.04));
    }
    .train-car {
        position: relative;
        z-index: 2;
        display: inline-flex;
        align-items: center;
        gap: 6px;
        padding: 4px 10px;
        border-radius: 999px;
        background: #121316;
        border: 1px solid rgba(210, 255, 0, 0.55);
        box-shadow: 0 0 18px rgba(210, 255, 0, 0.22);
        animation: trainShuttle 4.2s cubic-bezier(0.45, 0.05, 0.55, 0.95) infinite;
    }
    .train-coach { width: 14px; height: 6px; border-radius: 3px; background: rgba(255,255,255,0.35); }
    .train-loco { width: 22px; height: 7px; border-radius: 4px; background: #D2FF00; box-shadow: 0 0 10px rgba(210,255,0,0.75); }
    .splash-builders {
        display: flex !important;
        flex-direction: row !important;
        align-items: center;
        justify-content: center;
        gap: 14px;
        flex-wrap: wrap;
        margin-bottom: 28px;
        animation: membersRise 0.65s ease 0.65s both;
    }
    .builder-chip {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        background: rgba(18, 20, 26, 0.85);
        backdrop-filter: blur(10px);
        border: 1px solid rgba(255, 255, 255, 0.11);
        color: #E4E4E7;
        padding: 9px 24px;
        border-radius: 999px;
        font-size: 14px;
        font-weight: 600;
        letter-spacing: 0.03em;
    }

    /* ================= LOGIN PORTAL ================= */
    .auth-header {
        text-align: center;
        padding: 18px 10px 8px 10px;
        animation: staggerUp 0.55s cubic-bezier(0.16, 1, 0.3, 1) both;
    }
    .auth-kicker {
        font-family: 'JetBrains Mono', monospace;
        font-size: 11px;
        font-weight: 700;
        letter-spacing: 0.22em;
        color: #D2FF00;
        text-transform: uppercase;
        margin-top: 14px;
    }
    .auth-title {
        font-family: 'Space Grotesk', sans-serif;
        font-size: 38px;
        font-weight: 800;
        color: #FAFAFA;
        margin: 6px 0 6px 0;
    }
    .auth-title span { color: #D2FF00; }
    .auth-sub {
        font-size: 14px;
        color: #A1A1AA;
        margin-bottom: 22px;
    }
    .auth-hint-box {
        background: rgba(255, 255, 255, 0.025);
        border: 1px dashed rgba(255, 255, 255, 0.14);
        border-radius: 14px;
        padding: 13px 16px;
        margin-top: 14px;
        font-family: 'JetBrains Mono', monospace;
        font-size: 11.5px;
        color: #A1A1AA;
        line-height: 1.6;
    }
    .auth-hint-box b { color: #D2FF00; }

    /* ================= SIDEBAR RAIL ================= */
    .rail-brand {
        padding: 4px 4px 16px 4px;
        border-bottom: 1px solid rgba(255, 255, 255, 0.07);
        margin-bottom: 18px;
    }
    .rail-title {
        font-family: 'Space Grotesk', sans-serif;
        font-size: 22px;
        font-weight: 800;
        color: #FFFFFF;
        letter-spacing: -0.02em;
        line-height: 1.1;
    }
    .rail-title span { color: #D2FF00; }
    .rail-sub {
        font-family: 'JetBrains Mono', monospace;
        font-size: 10px;
        color: #71717A;
        letter-spacing: 0.12em;
        text-transform: uppercase;
        margin-top: 4px;
    }
    .role-pill {
        display: inline-flex;
        align-items: center;
        gap: 8px;
        background: rgba(210, 255, 0, 0.1);
        border: 1px solid rgba(210, 255, 0, 0.32);
        color: #D2FF00;
        font-family: 'JetBrains Mono', monospace;
        font-size: 10.5px;
        font-weight: 700;
        padding: 5px 12px;
        border-radius: 999px;
        margin-top: 10px;
        letter-spacing: 0.05em;
    }
    .rail-section-label {
        font-family: 'JetBrains Mono', monospace;
        font-size: 10px;
        font-weight: 700;
        color: #52525B;
        letter-spacing: 0.16em;
        text-transform: uppercase;
        margin: 14px 0 8px 4px;
    }

    /* ================= ART-DIRECTED OVERVIEW HERO ================= */
    @keyframes auroraFloatA {
        0%, 100% { transform: translate(0px, 0px) scale(1); }
        50% { transform: translate(-24px, 16px) scale(1.08); }
    }
    @keyframes auroraFloatB {
        0%, 100% { transform: translate(0px, 0px) scale(1); }
        50% { transform: translate(22px, -18px) scale(1.1); }
    }
    @keyframes orbSpinCW {
        0% { transform: rotate(0deg); }
        100% { transform: rotate(360deg); }
    }
    @keyframes orbSpinCCW {
        0% { transform: rotate(360deg); }
        100% { transform: rotate(0deg); }
    }
    .artist-hero {
        position: relative;
        overflow: hidden;
        background: linear-gradient(135deg, rgba(18, 20, 29, 0.92) 0%, rgba(8, 9, 13, 0.97) 58%, rgba(14, 18, 26, 0.94) 100%);
        backdrop-filter: blur(22px);
        -webkit-backdrop-filter: blur(22px);
        border: 1px solid rgba(255, 255, 255, 0.1);
        border-top: 1px solid rgba(255, 255, 255, 0.22);
        border-radius: 26px;
        padding: 36px 40px 26px 40px;
        margin-bottom: 28px;
        box-shadow: 0 28px 70px -28px rgba(0, 0, 0, 0.95), inset 0 1px 0 rgba(255, 255, 255, 0.08);
        animation: staggerUp 0.6s cubic-bezier(0.16, 1, 0.3, 1) both;
    }
    .artist-orb-glow-1 {
        position: absolute;
        top: -90px;
        right: 6%;
        width: 320px;
        height: 320px;
        border-radius: 50%;
        background: radial-gradient(circle, rgba(210, 255, 0, 0.17) 0%, transparent 68%);
        filter: blur(22px);
        pointer-events: none;
        animation: auroraFloatA 9s ease-in-out infinite;
    }
    .artist-orb-glow-2 {
        position: absolute;
        bottom: -110px;
        left: 18%;
        width: 340px;
        height: 340px;
        border-radius: 50%;
        background: radial-gradient(circle, rgba(56, 189, 248, 0.13) 0%, transparent 70%);
        filter: blur(26px);
        pointer-events: none;
        animation: auroraFloatB 11s ease-in-out infinite;
    }
    .artist-reticle {
        position: absolute;
        font-family: 'JetBrains Mono', monospace;
        font-size: 12px;
        color: rgba(255, 255, 255, 0.22);
        pointer-events: none;
        line-height: 1;
    }
    .artist-reticle.tl { top: 14px; left: 16px; }
    .artist-reticle.tr { top: 14px; right: 16px; }
    .artist-reticle.bl { bottom: 14px; left: 16px; }
    .artist-reticle.br { bottom: 14px; right: 16px; }
    .artist-grid {
        position: relative;
        z-index: 2;
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 32px;
        flex-wrap: wrap;
    }
    .artist-copy {
        flex: 1 1 480px;
    }
    .artist-eyebrow {
        display: inline-flex;
        align-items: center;
        gap: 9px;
        background: rgba(255, 255, 255, 0.04);
        border: 1px solid rgba(255, 255, 255, 0.1);
        border-radius: 999px;
        padding: 5px 14px;
        font-family: 'JetBrains Mono', monospace;
        font-size: 10.5px;
        font-weight: 700;
        letter-spacing: 0.16em;
        color: #D4D4D8;
        text-transform: uppercase;
        margin-bottom: 18px;
    }
    .artist-eyebrow b { color: #D2FF00; }
    .artist-display {
        font-family: 'Space Grotesk', sans-serif;
        font-size: clamp(36px, 4.4vw, 54px);
        font-weight: 700;
        letter-spacing: -0.04em;
        line-height: 1.02;
        color: #FAFAFA;
        margin: 0;
    }
    .artist-display .lime-grad {
        background: linear-gradient(120deg, #D2FF00 0%, #F2FF9E 52%, #B8E600 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }
    .artist-display .serif-italic {
        font-family: 'Instrument Serif', Georgia, serif;
        font-style: italic;
        font-weight: 400;
        font-size: clamp(42px, 5vw, 62px);
        letter-spacing: -0.01em;
        color: #D2FF00;
        text-shadow: 0 0 34px rgba(210, 255, 0, 0.28);
        margin-left: 6px;
    }
    .artist-lead {
        font-size: 15px;
        line-height: 1.6;
        color: #A1A1AA;
        margin-top: 14px;
        max-width: 560px;
    }
    .artist-sculpture {
        position: relative;
        width: 186px;
        height: 186px;
        flex-shrink: 0;
        display: flex;
        align-items: center;
        justify-content: center;
    }
    .artist-ring-outer {
        position: absolute;
        inset: 0;
        border-radius: 50%;
        border: 1px dashed rgba(210, 255, 0, 0.36);
        animation: orbSpinCW 30s linear infinite;
    }
    .artist-ring-inner {
        position: absolute;
        inset: 16px;
        border-radius: 50%;
        border: 1.5px solid transparent;
        border-top-color: #D2FF00;
        border-right-color: rgba(56, 189, 248, 0.65);
        animation: orbSpinCCW 14s linear infinite;
    }
    .artist-core {
        position: relative;
        z-index: 2;
        width: 126px;
        height: 126px;
        border-radius: 50%;
        background: radial-gradient(circle at 30% 25%, rgba(210, 255, 0, 0.14), rgba(12, 14, 20, 0.95) 72%);
        border: 1px solid rgba(255, 255, 255, 0.14);
        box-shadow: 0 12px 30px rgba(0, 0, 0, 0.7), inset 0 0 22px rgba(210, 255, 0, 0.08);
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        text-align: center;
        padding: 10px;
    }
    .artist-core-label {
        font-family: 'JetBrains Mono', monospace;
        font-size: 9.5px;
        font-weight: 700;
        letter-spacing: 0.14em;
        color: #D2FF00;
        margin-top: 7px;
        line-height: 1.25;
    }
    .artist-core-sub {
        font-family: 'JetBrains Mono', monospace;
        font-size: 8.5px;
        color: #71717A;
        margin-top: 3px;
        letter-spacing: 0.08em;
    }
    .artist-footer-strip {
        position: relative;
        z-index: 2;
        margin-top: 24px;
        padding-top: 14px;
        border-top: 1px solid rgba(255, 255, 255, 0.07);
        display: flex;
        align-items: center;
        justify-content: space-between;
        flex-wrap: wrap;
        gap: 12px;
        font-family: 'JetBrains Mono', monospace;
        font-size: 10.5px;
        color: #71717A;
        letter-spacing: 0.1em;
    }
    .artist-footer-strip b { color: #E4E4E7; font-weight: 700; }
    .artist-footer-strip .ok { color: #D2FF00; font-weight: 700; }

    /* ================= PAGE HERO & BENTO ================= */
    .page-hero {
        background: linear-gradient(135deg, rgba(22, 25, 34, 0.82) 0%, rgba(12, 14, 18, 0.92) 100%);
        backdrop-filter: blur(18px);
        -webkit-backdrop-filter: blur(18px);
        border: 1px solid rgba(255, 255, 255, 0.09);
        border-radius: 22px;
        padding: 28px 34px;
        margin-bottom: 22px;
        display: flex;
        justify-content: space-between;
        align-items: center;
        flex-wrap: wrap;
        gap: 18px;
        animation: staggerUp 0.5s cubic-bezier(0.16, 1, 0.3, 1) both;
        box-shadow: 0 20px 50px -24px rgba(0, 0, 0, 0.85);
    }
    .hero-kicker {
        font-family: 'JetBrains Mono', monospace;
        font-size: 11px;
        letter-spacing: 0.15em;
        color: #A1A1AA;
        text-transform: uppercase;
        margin-bottom: 6px;
    }
    .hero-kicker b { color: #D2FF00; }
    .hero-title {
        font-family: 'Space Grotesk', sans-serif;
        font-size: clamp(26px, 3vw, 36px);
        font-weight: 800;
        letter-spacing: -0.025em;
        color: #FAFAFA;
        margin: 0;
        line-height: 1.08;
    }
    .hero-title span { color: #D2FF00; }
    .hero-sub {
        font-size: 14px;
        color: #A1A1AA;
        margin-top: 7px;
        max-width: 680px;
    }
    .status-chip {
        background: rgba(255, 255, 255, 0.035);
        border: 1px solid rgba(255, 255, 255, 0.1);
        color: #E4E4E7;
        font-family: 'JetBrains Mono', monospace;
        font-size: 11px;
        font-weight: 700;
        padding: 10px 18px;
        border-radius: 999px;
        display: inline-flex;
        align-items: center;
        gap: 10px;
        letter-spacing: 0.06em;
    }
    .beacon-dot {
        width: 8px;
        height: 8px;
        border-radius: 50%;
        background-color: #D2FF00;
        animation: pulseBeacon 2.2s infinite;
    }

    .marquee-wrap {
        overflow: hidden;
        background: rgba(14, 16, 21, 0.78);
        border: 1px solid rgba(255, 255, 255, 0.07);
        border-radius: 999px;
        padding: 9px 0;
        margin-bottom: 26px;
        white-space: nowrap;
    }
    .marquee-track {
        display: inline-flex;
        align-items: center;
        animation: marqueeScroll 34s linear infinite;
        font-family: 'JetBrains Mono', monospace;
        font-size: 11px;
        font-weight: 600;
        letter-spacing: 0.08em;
        color: #D4D4D8;
    }
    .marquee-wrap:hover .marquee-track { animation-play-state: paused; }
    .marquee-sep {
        display: inline-block;
        width: 5px;
        height: 5px;
        background: #D2FF00;
        transform: rotate(45deg);
        margin: 0 18px;
        box-shadow: 0 0 8px rgba(210, 255, 0, 0.65);
    }

    .bento-grid {
        display: grid;
        grid-template-columns: repeat(3, minmax(0, 1fr));
        gap: 18px;
        margin-bottom: 30px;
    }
    @media (max-width: 860px) { .bento-grid { grid-template-columns: 1fr; } }
    .bento-card {
        background: var(--bg-surface);
        backdrop-filter: blur(14px);
        border: 1px solid var(--border-subtle);
        border-radius: 18px;
        padding: 22px 24px;
        transition: transform 0.28s cubic-bezier(0.16, 1, 0.3, 1), border-color 0.28s ease, box-shadow 0.28s ease;
        animation: staggerUp 0.55s cubic-bezier(0.16, 1, 0.3, 1) both;
    }
    .bento-card:nth-child(2) { animation-delay: 0.06s; }
    .bento-card:nth-child(3) { animation-delay: 0.12s; }
    .bento-card:hover {
        transform: translateY(-5px);
        border-color: var(--border-hover);
        box-shadow: 0 18px 40px -18px rgba(0, 0, 0, 0.85);
    }
    .bento-card.featured {
        border-color: rgba(210, 255, 0, 0.3);
        background: linear-gradient(145deg, rgba(210, 255, 0, 0.065) 0%, rgba(16, 18, 23, 0.88) 70%);
    }
    .bento-kicker {
        font-family: 'JetBrains Mono', monospace;
        font-size: 10.5px;
        text-transform: uppercase;
        letter-spacing: 0.1em;
        color: #71717A;
        margin-bottom: 12px;
        display: flex;
        justify-content: space-between;
    }
    .bento-val {
        font-family: 'JetBrains Mono', monospace;
        font-size: 30px;
        font-weight: 700;
        color: #FAFAFA;
        line-height: 1.08;
    }
    .bento-card.featured .bento-val { color: #D2FF00; }
    .bento-foot {
        font-size: 12.5px;
        color: #A1A1AA;
        margin-top: 9px;
    }

    /* ================= WORKSPACE REDIRECT CARDS (HUB) ================= */
    .sec-head {
        display: flex;
        align-items: flex-end;
        justify-content: space-between;
        flex-wrap: wrap;
        gap: 10px;
        margin: 8px 0 18px 0;
        padding-bottom: 12px;
        border-bottom: 1px solid rgba(255, 255, 255, 0.07);
    }
    .sec-kicker {
        font-family: 'JetBrains Mono', monospace;
        font-size: 10.5px;
        font-weight: 700;
        letter-spacing: 0.18em;
        color: #D2FF00;
        text-transform: uppercase;
    }
    .sec-title {
        font-family: 'Space Grotesk', sans-serif;
        font-size: 24px;
        font-weight: 700;
        letter-spacing: -0.025em;
        color: #FAFAFA;
        margin: 3px 0 0 0;
        line-height: 1.15;
    }
    .sec-sub {
        font-size: 13px;
        color: #A1A1AA;
    }
    .hub-card {
        position: relative;
        overflow: hidden;
        background: linear-gradient(155deg, rgba(22, 25, 35, 0.88) 0%, rgba(11, 13, 18, 0.96) 100%);
        backdrop-filter: blur(16px);
        -webkit-backdrop-filter: blur(16px);
        border: 1px solid rgba(255, 255, 255, 0.085);
        border-top: 1px solid rgba(255, 255, 255, 0.16);
        border-radius: 20px;
        padding: 22px 24px 20px 24px;
        margin-bottom: 10px;
        min-height: 172px;
        display: flex;
        flex-direction: column;
        justify-content: space-between;
        transition: transform 0.28s cubic-bezier(0.16, 1, 0.3, 1), border-color 0.28s ease, box-shadow 0.28s ease;
        animation: staggerUp 0.55s cubic-bezier(0.16, 1, 0.3, 1) both;
    }
    .hub-card::before {
        content: "";
        position: absolute;
        top: -48px;
        right: -48px;
        width: 165px;
        height: 165px;
        border-radius: 50%;
        background: radial-gradient(circle, var(--hub-glow, rgba(210, 255, 0, 0.14)) 0%, transparent 70%);
        pointer-events: none;
    }
    .hub-card:hover {
        transform: translateY(-5px);
        border-color: var(--hub-accent, #D2FF00);
        box-shadow: 0 22px 46px -22px var(--hub-glow, rgba(210, 255, 0, 0.28));
    }
    .hub-top {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 10px;
        margin-bottom: 16px;
        position: relative;
        z-index: 2;
    }
    .hub-icon {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        width: 42px;
        height: 42px;
        border-radius: 12px;
        background: rgba(255, 255, 255, 0.04);
        border: 1px solid var(--hub-accent, rgba(210, 255, 0, 0.35));
        color: var(--hub-accent, #D2FF00);
        flex-shrink: 0;
    }
    .hub-tag {
        font-family: 'JetBrains Mono', monospace;
        font-size: 10px;
        font-weight: 700;
        letter-spacing: 0.12em;
        text-transform: uppercase;
        color: var(--hub-accent, #D2FF00);
        background: rgba(255, 255, 255, 0.04);
        border: 1px solid rgba(255, 255, 255, 0.09);
        padding: 4px 10px;
        border-radius: 999px;
    }
    .hub-title {
        font-family: 'Space Grotesk', sans-serif;
        font-size: 19px;
        font-weight: 700;
        letter-spacing: -0.025em;
        color: #FFFFFF;
        margin-bottom: 7px;
        line-height: 1.2;
        position: relative;
        z-index: 2;
    }
    .hub-desc {
        font-size: 13.5px;
        color: #A1A1AA;
        line-height: 1.55;
        min-height: 42px;
        position: relative;
        z-index: 2;
    }

    /* ================= SECTION PANELS & TILES ================= */
    .glass-panel {
        background: var(--bg-surface);
        backdrop-filter: blur(14px);
        border: 1px solid var(--border-subtle);
        border-radius: 18px;
        padding: 24px 26px;
        margin-bottom: 22px;
        transition: border-color 0.22s ease;
    }
    .glass-panel:hover { border-color: rgba(255, 255, 255, 0.16); }

    .dept-bar {
        display: flex;
        align-items: center;
        justify-content: space-between;
        flex-wrap: wrap;
        gap: 12px;
        background: rgba(16, 18, 23, 0.72);
        border: 1px solid rgba(255, 255, 255, 0.07);
        border-radius: 14px;
        padding: 11px 16px;
        margin-bottom: 22px;
    }
    .dept-bar-label {
        font-family: 'JetBrains Mono', monospace;
        font-size: 10.5px;
        font-weight: 700;
        letter-spacing: 0.14em;
        color: #71717A;
    }

    .session-header-card {
        background: rgba(16, 18, 23, 0.86);
        border: 1px solid rgba(255, 255, 255, 0.09);
        border-radius: 16px;
        padding: 18px 22px;
        margin-bottom: 16px;
        display: flex;
        justify-content: space-between;
        align-items: center;
        flex-wrap: wrap;
        gap: 12px;
    }
    .course-tile {
        border-radius: 14px;
        padding: 15px 18px;
        margin-bottom: 11px;
        display: flex;
        justify-content: space-between;
        align-items: center;
        transition: transform 0.22s cubic-bezier(0.16, 1, 0.3, 1), box-shadow 0.22s ease;
    }
    .course-tile:hover {
        transform: translateX(6px);
        box-shadow: 0 10px 26px -12px rgba(0, 0, 0, 0.7);
    }

    .seat-tile {
        border-radius: 13px;
        padding: 13px;
        transition: transform 0.22s cubic-bezier(0.16, 1, 0.3, 1), box-shadow 0.22s ease, opacity 0.22s ease;
    }
    .seat-tile:hover {
        transform: translateY(-4px) scale(1.025);
        box-shadow: 0 0 0 1.5px #D2FF00, 0 14px 26px rgba(0, 0, 0, 0.55) !important;
        z-index: 10;
    }
    .stage-banner {
        background: rgba(16, 18, 23, 0.9);
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-bottom: 2px solid #D2FF00;
        color: #A1A1AA;
        text-align: center;
        padding: 11px;
        border-radius: 12px;
        font-family: 'JetBrains Mono', monospace;
        font-size: 11px;
        font-weight: 700;
        letter-spacing: 0.16em;
        margin: 18px 0 22px 0;
    }
    .qr-card {
        background: linear-gradient(160deg, rgba(22, 25, 34, 0.9), rgba(12, 14, 18, 0.96));
        border: 1px solid rgba(210, 255, 0, 0.32);
        border-radius: 18px;
        padding: 20px;
        text-align: center;
        box-shadow: 0 16px 36px -18px rgba(210, 255, 0, 0.25);
    }
    .diff-banner {
        background: linear-gradient(135deg, rgba(210, 255, 0, 0.12) 0%, rgba(16, 18, 23, 0.95) 70%);
        border: 1px solid rgba(210, 255, 0, 0.45);
        border-radius: 16px;
        padding: 18px 22px;
        margin-bottom: 20px;
    }
    .moved-badge {
        display: inline-block;
        background: rgba(7, 8, 10, 0.78);
        border: 1px solid #D2FF00;
        color: #D2FF00;
        font-family: 'JetBrains Mono', monospace;
        font-size: 10px;
        font-weight: 700;
        padding: 2px 8px;
        border-radius: 999px;
        letter-spacing: 0.05em;
        margin-left: 8px;
    }
    .relax-box {
        background: linear-gradient(135deg, rgba(239, 68, 68, 0.14) 0%, rgba(16, 18, 23, 0.95) 68%);
        border: 1px solid rgba(239, 68, 68, 0.48);
        border-radius: 18px;
        padding: 22px 26px;
        margin-bottom: 22px;
    }

    /* ================= BUTTONS, INPUTS & TABS ================= */
    .stButton > button[kind="primary"], [data-testid="stFormSubmitButton"] > button[kind="primary"] {
        background: linear-gradient(110deg, #D2FF00 0%, #E6FF5C 50%, #D2FF00 100%) !important;
        background-size: 200% 100% !important;
        color: #07080A !important;
        font-weight: 800 !important;
        border-radius: 12px !important;
        border: none !important;
        padding: 0.68rem 1.25rem !important;
        letter-spacing: 0.015em;
        transition: transform 0.2s cubic-bezier(0.16, 1, 0.3, 1), box-shadow 0.2s ease, background-position 0.45s ease !important;
    }
    .stButton > button[kind="primary"]:hover, [data-testid="stFormSubmitButton"] > button[kind="primary"]:hover {
        background-position: 100% 0 !important;
        transform: translateY(-2px);
        box-shadow: 0 12px 28px -8px rgba(210, 255, 0, 0.5) !important;
    }
    .stButton > button[kind="secondary"], .stDownloadButton > button {
        border-radius: 12px !important;
        border: 1px solid rgba(255, 255, 255, 0.1) !important;
        background: rgba(18, 20, 26, 0.85) !important;
        color: #E4E4E7 !important;
        font-weight: 600 !important;
        padding: 0.62rem 1.15rem !important;
        transition: all 0.2s ease !important;
    }
    .stButton > button[kind="secondary"]:hover, .stDownloadButton > button:hover {
        border-color: rgba(210, 255, 0, 0.42) !important;
        background: rgba(26, 30, 40, 0.96) !important;
        color: #FFFFFF !important;
        transform: translateY(-1px);
    }

    /* Segmented Radio & Tabs */
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
        background: rgba(16, 18, 23, 0.85);
        border: 1px solid rgba(255, 255, 255, 0.08);
        border-radius: 14px;
        padding: 6px;
        margin-bottom: 24px;
    }
    .stTabs [data-baseweb="tab"] {
        background: transparent;
        border: none;
        border-radius: 10px;
        padding: 10px 20px;
        color: #A1A1AA;
        font-weight: 700 !important;
        font-size: 13.5px !important;
        transition: all 0.18s ease;
    }
    .stTabs [data-baseweb="tab"]:hover { color: #FAFAFA; background: rgba(255,255,255,0.04); }
    .stTabs [aria-selected="true"] {
        background: #1F2330 !important;
        color: #D2FF00 !important;
        box-shadow: 0 4px 14px rgba(0, 0, 0, 0.45);
    }
    .stTabs [aria-selected="true"] p { color: #D2FF00 !important; }
    .stTabs [data-baseweb="tab-highlight"] { display: none !important; }

    div[role="radiogroup"] {
        background: rgba(16, 18, 23, 0.85);
        border: 1px solid rgba(255, 255, 255, 0.08);
        padding: 5px;
        border-radius: 12px;
        display: inline-flex;
        gap: 6px;
    }
    div[role="radiogroup"] label {
        background: transparent !important;
        padding: 6px 16px !important;
        border-radius: 8px !important;
        transition: background 0.18s ease;
    }
    div[role="radiogroup"] label:has(input:checked) { background: #1F2330 !important; }

    .spacer-sm { height: 12px; }
    .spacer-md { height: 22px; }
    .spacer-lg { height: 34px; }
</style>
""", unsafe_allow_html=True)

inject_liquid_glass_theme()
has_outputs = (OUT_DIR / "validation_report.json").exists()


# ==============================================================================
# 0. DIRECT QR ADMIT CARD PORTAL (SCANNED FROM ANY PHONE ON SAME NETWORK)
# ==============================================================================
qr_student_param = st.query_params.get("admit_student")
if isinstance(qr_student_param, list):
    qr_student_param = qr_student_param[0] if qr_student_param else None

if qr_student_param and has_outputs:
    st.markdown("<style>[data-testid='stSidebar']{display:none!important;}</style>", unsafe_allow_html=True)
    tt = pd.read_csv(OUT_DIR / "daywise_course_timetable.csv")
    sp = pd.read_csv(OUT_DIR / "seating_plan.csv")
    stu_exams = (
        sp[sp["student_id"].astype(str) == str(qr_student_param)]
        .merge(tt[["exam_id", "subject_name", "date", "start_time", "end_time"]], on="exam_id")
        .sort_values(["date", "start_time"])
        .reset_index(drop=True)
    )
    st.markdown(f"<div style='text-align:center; margin-bottom:18px;'>{get_mnnit_logo_html(88)}</div>", unsafe_allow_html=True)
    if stu_exams.empty:
        st.error(f"No Admit Card found for Registration No.: {qr_student_param}")
    else:
        r0 = stu_exams.iloc[0]
        acc_badge = "♿ Ground Floor Required (Floor 0)" if int(r0["requires_ground_floor"]) == 1 else "Standard Access"
        st.markdown(
            f"<div class='session-header-card'>"
            f"<div><span style='color:#D2FF00; font-family:JetBrains Mono,monospace; font-size:12px;'>OFFICIAL STUDENT ADMIT CARD</span><br>"
            f"<span style='font-size:22px; font-weight:800;'>{qr_student_param} • {r0['department']} (Semester {r0['semester']})</span></div>"
            f"<div style='color:#D2FF00; font-weight:700;'>{acc_badge}</div></div>",
            unsafe_allow_html=True,
        )
        portal_url = f"{get_default_portal_base_url()}/?admit_student={quote(str(qr_student_param))}"
        admit_pdf_bytes = build_student_admit_card_pdf(
            str(DATA_DIR), str(OUT_DIR), student_id=str(qr_student_param), qr_payload=portal_url
        )
        st.download_button(
            f"Download Admit Card PDF ({qr_student_param})",
            data=admit_pdf_bytes,
            file_name=f"ExamSync_Admit_Card_{qr_student_param}.pdf",
            mime="application/pdf",
            type="primary",
            use_container_width=True,
        )
        st.markdown("<div class='spacer-md'></div>", unsafe_allow_html=True)
        for _, row in stu_exams.iterrows():
            st.markdown(
                f"<div class='glass-panel'>"
                f"<div style='font-family:JetBrains Mono,monospace; font-size:11.5px; color:#D2FF00; margin-bottom:6px;'>"
                f"{row['date']} • {row['slot_id']} ({row['start_time']}–{row['end_time']})</div>"
                f"<div style='font-size:18px; font-weight:800; color:#FFFFFF;'>{row['exam_id']} — {row['subject_name']}</div>"
                f"<div style='margin-top:10px; font-family:JetBrains Mono,monospace; font-size:13px;'>"
                f"ROOM: <b>{row['room_id']}</b>  |  SEAT: <b style='color:#D2FF00;'>{row['seat_id']}</b></div></div>",
                unsafe_allow_html=True,
            )
    if st.button("Open ExamSync Login Portal", use_container_width=True):
        st.query_params.clear()
        st.session_state["entered_dashboard"] = True
        st.rerun()
    st.stop()


# ==============================================================================
# 1. FULL-SCREEN ANIMATED LANDING STAGE (INTRO)
# ==============================================================================
if not st.session_state.get("entered_dashboard", False):
    if render_spatial_front_page(get_mnnit_logo_html(64)):
        st.session_state["entered_dashboard"] = True
        st.rerun()
    st.stop()


# ==============================================================================
# 2. ROLE-BASED SIGN IN PORTAL (ADMIN / STUDENT)
# ==============================================================================
if not st.session_state.get("auth_role"):
    st.markdown("<style>[data-testid='stSidebar'],[data-testid='stHeader']{display:none!important;}</style>", unsafe_allow_html=True)
    _, mid_col, _ = st.columns([1.15, 1.5, 1.15])
    with mid_col:
        st.markdown(
            f"<div class='auth-header'>"
            f"{get_mnnit_logo_html(88)}"
            f"<div class='auth-kicker'>MNNIT ALLAHABAD • UNIFIED ACCESS</div>"
            f"<div class='auth-title'>Exam<span>Sync</span> Sign In</div>"
            f"<div class='auth-sub'>Clean, role-tailored workspaces for Examination Controllers and Students.</div>"
            f"</div>",
            unsafe_allow_html=True,
        )

        render_login_security_header()
        auth_tab_admin, auth_tab_student = st.tabs(["Administrator Login", "Student Login"])

        with auth_tab_admin:
            with st.form("admin_login_form", clear_on_submit=False):
                admin_user = st.text_input("Admin Username", placeholder="admin")
                admin_pass = st.text_input("Password", type="password", placeholder="••••••••")
                submit_admin = st.form_submit_button("Sign In as Administrator  →", type="primary", use_container_width=True)
                if submit_admin:
                    u_clean = admin_user.strip().lower()
                    if u_clean in ADMIN_CREDENTIALS and admin_pass == ADMIN_CREDENTIALS[u_clean]:
                        st.session_state["auth_role"] = "admin"
                        st.session_state["auth_user"] = u_clean
                        st.session_state["admin_page"] = "Overview"
                        st.toast("Welcome back, Administrator", icon="⚡")
                        st.rerun()
                    else:
                        st.error("Invalid administrator username or password.")
            st.markdown(
                "<div class='auth-hint-box'>"
                "<b>Demo Credentials:</b> Username <code>admin</code>  |  Password <code>strivers2026</code>"
                "</div>",
                unsafe_allow_html=True,
            )

        with auth_tab_student:
            stu_map = get_registered_student_map()
            sample_ids = list(stu_map.values())[:4]
            sample_str = ", ".join(sample_ids) if sample_ids else "Generate schedule via Admin first"
            with st.form("student_login_form", clear_on_submit=False):
                stu_reg = st.text_input("Student Registration No.", placeholder=sample_ids[0] if sample_ids else "S001")
                stu_pass = st.text_input("Password", type="password", placeholder="Same as Reg. No. or mnnit123")
                submit_stu = st.form_submit_button("Sign In as Student  →", type="primary", use_container_width=True)
                if submit_stu:
                    reg_clean = stu_reg.strip().lower()
                    if not stu_map:
                        st.warning("No published exam schedule yet. Ask the Administrator to run the optimizer.")
                    elif reg_clean in stu_map and (
                        stu_pass.strip().lower() == reg_clean
                        or stu_pass.strip().lower() in STUDENT_DEMO_PASSWORDS
                    ):
                        canonical_id = stu_map[reg_clean]
                        st.session_state["auth_role"] = "student"
                        st.session_state["auth_user"] = canonical_id
                        st.session_state["student_page"] = "Admit Card"
                        st.toast(f"Welcome, {canonical_id}", icon="🎓")
                        st.rerun()
                    else:
                        st.error("Invalid Student Registration No. or password.")
            st.markdown(
                f"<div class='auth-hint-box'>"
                f"<b>Sample Reg. Nos.:</b> <code>{sample_str}</code><br/>"
                f"<b>Password:</b> Same as Reg. No. or <code>mnnit123</code>"
                f"</div>",
                unsafe_allow_html=True,
            )

        st.markdown("<div class='spacer-sm'></div>", unsafe_allow_html=True)
        if st.button("← Back to Intro Screen", use_container_width=True):
            st.session_state["entered_dashboard"] = False
            st.rerun()
    st.stop()


# ==============================================================================
# 3A. STUDENT WORKSPACE (CLEAN 3-PAGE REDIRECT ARCHITECTURE)
# ==============================================================================
if st.session_state.get("auth_role") == "student":
    student_id = st.session_state.get("auth_user", "")
    stu_page = st.session_state.get("student_page", "Admit Card")
    inject_heavy_ambient_engine()

    if not has_outputs:
        with st.sidebar:
            st.markdown(
                f"<div class='rail-brand'><div class='rail-title'>Exam<span>Sync</span></div>"
                f"<div class='rail-sub'>Student Portal</div>"
                f"<div class='role-pill'>🎓 {student_id}</div></div>",
                unsafe_allow_html=True,
            )
            if st.button("Sign Out", use_container_width=True):
                st.session_state.pop("auth_role", None)
                st.session_state.pop("auth_user", None)
                st.rerun()
        st.info("The Examination Controller has not published the exam schedule yet.")
        st.stop()

    tt = pd.read_csv(OUT_DIR / "daywise_course_timetable.csv")
    sp = pd.read_csv(OUT_DIR / "seating_plan.csv")
    roster = pd.read_csv(OUT_DIR / "duty_roster.csv")
    slots_df = pd.read_csv(DATA_DIR / "slots.csv")
    rooms_df = pd.read_csv(DATA_DIR / "rooms.csv")
    seats_df = pd.read_csv(DATA_DIR / "seats.csv")

    stu_exams = (
        sp[sp["student_id"].astype(str) == str(student_id)]
        .merge(tt[["exam_id", "subject_name", "date", "start_time", "end_time", "duration_minutes"]], on="exam_id")
        .sort_values(["date", "start_time"])
        .reset_index(drop=True)
    )
    if stu_exams.empty:
        st.warning(f"No exams found for Registration No. **{student_id}**.")
        if st.button("Sign Out"):
            st.session_state.pop("auth_role", None)
            st.rerun()
        st.stop()

    r0 = stu_exams.iloc[0]
    stu_dept = str(r0["department"]).strip()
    stu_sem = str(r0["semester"])
    is_pwd_stu = int(r0["requires_ground_floor"]) == 1
    acc_label = "♿ Ground Floor Priority" if is_pwd_stu else "Standard Access"

    qr_portal_base = st.session_state.get("stu_qr_base_url", get_default_portal_base_url()).rstrip("/")
    qr_target_url = f"{qr_portal_base}/?admit_student={quote(str(student_id))}"
    admit_pdf_bytes = build_student_admit_card_pdf(
        str(DATA_DIR), str(OUT_DIR), student_id=str(student_id), qr_payload=qr_target_url
    )

    sched_diff = st.session_state.get("schedule_diff")
    my_seat_changes = pd.DataFrame()
    my_exam_changes = {}
    if sched_diff:
        if not sched_diff["seating_df"].empty:
            my_seat_changes = sched_diff["seating_df"][
                sched_diff["seating_df"]["Student ID"].astype(str) == str(student_id)
            ]
        my_exam_ids = set(stu_exams["exam_id"].astype(str))
        my_exam_changes = {k: v for k, v in sched_diff.get("changed_exams", {}).items() if k in my_exam_ids}

    # --- CLEAN STUDENT SIDEBAR ---
    with st.sidebar:
        st.markdown(
            f"<div class='rail-brand'>"
            f"<div class='rail-title'>Exam<span>Sync</span></div>"
            f"<div class='rail-sub'>MNNIT Student Portal</div>"
            f"<div class='role-pill'>🎓 {student_id} • {stu_dept}</div>"
            f"</div>",
            unsafe_allow_html=True,
        )
        st.markdown("<div class='rail-section-label'>WORKSPACE</div>", unsafe_allow_html=True)
        for key_name, label_txt in [
            ("Admit Card", "🎫  Admit Card & QR"),
            ("Timetable", "🗓️  My Timetable"),
            ("3D Locator", "🏛️  3D Seat Locator"),
        ]:
            if st.button(
                label_txt,
                type="primary" if stu_page == key_name else "secondary",
                use_container_width=True,
                key=f"snav_{key_name}",
            ):
                nav_go("student_page", key_name)

        st.markdown("<div class='rail-section-label'>QUICK DOWNLOAD</div>", unsafe_allow_html=True)
        st.download_button(
            "Download Admit Card PDF",
            data=admit_pdf_bytes,
            file_name=f"ExamSync_Admit_Card_{student_id}.pdf",
            mime="application/pdf",
            use_container_width=True,
            key="sb_stu_admit",
        )

        st.markdown("<div class='spacer-md'></div>", unsafe_allow_html=True)
        if st.button("Sign Out / Switch Role", use_container_width=True, key="stu_signout"):
            st.session_state.pop("auth_role", None)
            st.session_state.pop("auth_user", None)
            st.rerun()

    # --- STUDENT PAGE 1: ADMIT CARD & QR ---
    if stu_page == "Admit Card":
        st.markdown(f"""
        <div class="page-hero">
            <div>
                <div class="hero-kicker"><b>STUDENT PORTAL</b> • {stu_dept} (SEMESTER {stu_sem})</div>
                <div class="hero-title">Welcome, <span>{student_id}</span></div>
                <div class="hero-sub">Download your verified hall ticket, scan to save on mobile, or inspect your seat assignments.</div>
            </div>
            <div class="status-chip"><span class="beacon-dot"></span> {acc_label.upper()}</div>
        </div>
        """, unsafe_allow_html=True)

        if not my_seat_changes.empty or my_exam_changes:
            st.markdown(
                f"<div class='diff-banner'>"
                f"<div style='color:#D2FF00; font-family:JetBrains Mono,monospace; font-size:11.5px; font-weight:700;'>"
                f"⚡ SCHEDULE UPDATE NOTICE FOR {student_id}</div>"
                f"<div style='font-size:14px; color:#FAFAFA; margin-top:4px;'>"
                f"A recent schedule revision updated <b>{len(my_seat_changes)}</b> of your exam allocation(s). Please re-download your Admit Card.</div></div>",
                unsafe_allow_html=True,
            )
            if not my_seat_changes.empty:
                with st.expander("View Your Updated Seat / Exam Details", expanded=True):
                    st.dataframe(my_seat_changes, use_container_width=True, hide_index=True)

        st.markdown(f"""
        <div class="bento-grid">
            <div class="bento-card featured">
                <div class="bento-kicker"><span>REGISTERED EXAMS</span><span>01</span></div>
                <div class="bento-val">{len(stu_exams)}</div>
                <div class="bento-foot">Zero clashes verified</div>
            </div>
            <div class="bento-card">
                <div class="bento-kicker"><span>FIRST EXAM</span><span>02</span></div>
                <div class="bento-val" style="font-size:22px;">{stu_exams['date'].min()}</div>
                <div class="bento-foot">Window ends {stu_exams['date'].max()}</div>
            </div>
            <div class="bento-card">
                <div class="bento-kicker"><span>BRANCH & ACCESS</span><span>03</span></div>
                <div class="bento-val" style="font-size:24px;">{stu_dept} • S{stu_sem}</div>
                <div class="bento-foot">{acc_label}</div>
            </div>
        </div>
        """, unsafe_allow_html=True)

        render_student_holographic_pass(
            student_id, stu_dept, stu_sem, acc_label, len(stu_exams),
            str(stu_exams["date"].min()), str(stu_exams["date"].max())
        )
        st.markdown("<div class='spacer-sm'></div>", unsafe_allow_html=True)
        left_info, right_qr = st.columns([2.1, 1], gap="large")
        with left_info:
            with st.container(border=True):
                st.markdown(f"#### Official Admit Pass — `{student_id}`")
                st.caption("Carry this PDF alongside your Institute ID card. Every seat and room is solver-verified.")
                st.download_button(
                    f"Download Admit Card PDF ({student_id})",
                    data=admit_pdf_bytes,
                    file_name=f"ExamSync_Admit_Card_{student_id}.pdf",
                    mime="application/pdf",
                    type="primary",
                    use_container_width=True,
                    key="stu_main_admit_dl",
                )
                st.markdown("<div class='spacer-sm'></div>", unsafe_allow_html=True)
                c_redir1, c_redir2 = st.columns(2, gap="medium")
                if c_redir1.button("Locate My Seat in 3D  →", use_container_width=True):
                    nav_go("student_page", "3D Locator")
                if c_redir2.button("Open Full Timetable  →", use_container_width=True):
                    nav_go("student_page", "Timetable")
                st.markdown("<div class='spacer-sm'></div>", unsafe_allow_html=True)
                with st.expander("QR Network Settings"):
                    qr_portal_input = st.text_input(
                        "Same-Network Portal Base URL",
                        value=qr_portal_base,
                        key="stu_qr_base_url",
                    ).rstrip("/")
                    qr_target_url = f"{qr_portal_input}/?admit_student={quote(str(student_id))}"
                    st.caption(f"QR Link: `{qr_target_url}`")

        with right_qr:
            qr_b64 = base64.b64encode(generate_qr_png_bytes(qr_target_url)).decode("utf-8")
            st.markdown(
                f"<div class='qr-card'>"
                f"<div style='font-family:JetBrains Mono,monospace; font-size:11px; color:#D2FF00; font-weight:700; margin-bottom:10px;'>SCAN TO DOWNLOAD ON PHONE</div>"
                f"<img src='data:image/png;base64,{qr_b64}' style='width:154px; height:154px; border-radius:12px; background:#FFFFFF; padding:6px;' />"
                f"<div style='font-size:11.5px; color:#A1A1AA; margin-top:10px;'>Reg. No.: <b>{student_id}</b></div>"
                f"</div>",
                unsafe_allow_html=True,
            )

        st.markdown("<div class='spacer-md'></div>", unsafe_allow_html=True)
        st.markdown("#### Your Exam Schedule Cards")
        stu_exams["dt_parsed"] = pd.to_datetime(stu_exams["date"])
        card_cols = st.columns(min(3, len(stu_exams)), gap="large")
        for idx, row in stu_exams.iterrows():
            gap_txt = "First Exam" if idx == 0 else f"{(row['dt_parsed'] - stu_exams.loc[idx - 1, 'dt_parsed']).days} Day Prep Gap"
            moved_note = my_exam_changes.get(str(row["exam_id"]))
            moved_html = f"<span class='moved-badge'>⚡ UPDATED</span>" if moved_note else ""
            with card_cols[idx % len(card_cols)]:
                st.markdown(
                    f"<div class='glass-panel' style='{'border-color:#D2FF00;' if moved_note else ''}'>"
                    f"<div style='display:flex; justify-content:space-between; font-family:JetBrains Mono,monospace; font-size:11px; color:#D2FF00; margin-bottom:8px;'>"
                    f"<span>{row['date']} • {row['slot_id']}</span><span>{gap_txt}</span></div>"
                    f"<div style='font-size:18px; font-weight:800; color:#FFFFFF;'>{row['exam_id']}{moved_html}</div>"
                    f"<div style='font-size:13px; color:#A1A1AA; margin-bottom:12px;'>{row['subject_name']}</div>"
                    f"<div style='font-size:12px; color:#A1A1AA; margin-bottom:10px;'>{row['start_time']} – {row['end_time']}</div>"
                    f"<div style='border-top:1px solid rgba(255,255,255,0.08); padding-top:10px; display:flex; justify-content:space-between; font-family:JetBrains Mono,monospace; font-size:12px;'>"
                    f"<span>ROOM: <b>{row['room_id']}</b></span><span>SEAT: <b style='color:#D2FF00;'>{row['seat_id']}</b></span>"
                    f"</div></div>",
                    unsafe_allow_html=True,
                )
                _admit_reg = str(locals().get("sel_reg") or locals().get("reg_input") or locals().get("active_reg") or "BT1-001").strip()
                _admit_seat_df = locals().get("seating_df") if "seating_df" in locals() else None
                _admit_stu_row = locals().get("stu_info") if isinstance(locals().get("stu_info"), dict) else None
                st.download_button(
                    label="Download Admit Card (PDF)",
                    data=build_student_admit_card_pdf(_admit_reg, _admit_stu_row, _admit_seat_df),
                    file_name=f"Admit_Card_{_admit_reg}.pdf",
                    mime="application/pdf",
                    use_container_width=True,
                    key="dl_admit_card_btn",
                )

        render_contributors_section()

    # --- STUDENT PAGE 2: MY TIMETABLE ---
    elif stu_page == "Timetable":
        st.markdown(f"""
        <div class="page-hero">
            <div>
                <div class="hero-kicker"><b>STUDENT PORTAL</b> • TIMETABLE</div>
                <div class="hero-title">Exam <span>Timetable</span></div>
                <div class="hero-sub">Inspect your enrolled dates or download the complete {stu_dept} department schedule PDF.</div>
            </div>
            <div class="status-chip"><span class="beacon-dot"></span> {stu_dept} • SEM {stu_sem}</div>
        </div>
        """, unsafe_allow_html=True)

        t_col1, t_col2 = st.columns([2, 1], gap="large")
        with t_col1:
            tt_scope = st.radio(
                "Scope",
                ["My Enrolled Courses", f"All {stu_dept} Department Courses"],
                horizontal=True,
                label_visibility="collapsed",
                key="stu_tt_scope",
            )
        with t_col2:
            st.download_button(
                f"Download {stu_dept} Schedule PDF",
                data=build_department_yearwise_schedule_pdf(str(DATA_DIR), str(OUT_DIR), dept_filter=stu_dept),
                file_name=f"ExamSync_Department_Schedule_{stu_dept}.pdf",
                mime="application/pdf",
                use_container_width=True,
            )

        st.markdown("<div class='spacer-sm'></div>", unsafe_allow_html=True)
        if tt_scope == "My Enrolled Courses":
            my_table = stu_exams[[
                "date", "slot_id", "start_time", "end_time", "exam_id",
                "subject_name", "duration_minutes", "room_id", "seat_id"
            ]].rename(columns={
                "date": "Exam Date", "slot_id": "Slot", "start_time": "Start",
                "end_time": "End", "exam_id": "Course", "subject_name": "Title",
                "duration_minutes": "Duration (Min)", "room_id": "Room", "seat_id": "Seat",
            })
            st.dataframe(my_table, use_container_width=True, hide_index=True)
        else:
            dept_tt = tt[tt["department"].astype(str) == stu_dept].sort_values(["date", "start_time", "semester"])
            clean_dept_tt = dept_tt[[
                "date", "slot_id", "start_time", "end_time", "semester",
                "exam_id", "subject_name", "duration_minutes"
            ]].rename(columns={
                "date": "Exam Date", "slot_id": "Slot", "start_time": "Start",
                "end_time": "End", "semester": "Sem", "exam_id": "Course",
                "subject_name": "Title", "duration_minutes": "Duration (Min)",
            })
            st.dataframe(clean_dept_tt, use_container_width=True, hide_index=True)

    # --- STUDENT PAGE 3: 3D SEAT LOCATOR ---
    else:
        st.markdown(f"""
        <div class="page-hero">
            <div>
                <div class="hero-kicker"><b>STUDENT PORTAL</b> • 3D DIGITAL TWIN</div>
                <div class="hero-title">3D Seat <span>Locator</span></div>
                <div class="hero-sub">Preview your exact examination room and spotlight your desk before exam day.</div>
            </div>
            <div class="status-chip"><span class="beacon-dot"></span> INTERACTIVE 3D HALL</div>
        </div>
        """, unsafe_allow_html=True)

        exam_opts = [
            f"{r.date} • {r.slot_id} • {r.exam_id} — Room {r.room_id} (Seat {r.seat_id})"
            for r in stu_exams.itertuples()
        ]
        lc1, lc2, lc3 = st.columns([2.2, 1.1, 1.1], gap="large")
        chosen_exam_idx = lc1.selectbox("Select Exam", range(len(exam_opts)), format_func=lambda i: exam_opts[i], key="stu_3d_exam_pick")
        loc_mode = lc2.selectbox("Highlight", ["Spotlight My Seat", "Show All Branches"], key="stu_3d_highlight")
        viz_mode = lc3.selectbox("View", ["3D Realistic Classroom", "2D Floor Grid"], key="stu_3d_viz_type")

        chosen_row = stu_exams.iloc[chosen_exam_idx]
        s_slot, s_room, s_seat = str(chosen_row["slot_id"]), str(chosen_row["room_id"]), str(chosen_row["seat_id"])
        rm_meta = rooms_df[rooms_df["room_id"] == s_room].iloc[0]
        slot_row = slots_df[slots_df["slot_id"] == s_slot].iloc[0].to_dict()
        sub_sp = sp[(sp["slot_id"] == s_slot) & (sp["room_id"] == s_room)]
        sub_ros = roster[(roster["slot_id"] == s_slot) & (roster["room_id"] == s_room)]
        fac_list = sub_ros[sub_ros["role"] == "Faculty_Regular"]["person_id"].tolist()
        ta_list = sub_ros[sub_ros["role"] == "TA"]["person_id"].tolist()

        st.markdown(
            f"<div class='session-header-card'>"
            f"<div><span style='color:#D2FF00; font-family:JetBrains Mono,monospace; font-weight:700;'>● YOUR ALLOTTED DESK</span><br>"
            f"<span style='font-size:15px;'><b>{chosen_row['exam_id']} ({chosen_row['subject_name']})</b> • "
            f"{rm_meta['building']}, Floor <b>{rm_meta['floor']}</b> • Room <b>{s_room}</b></span></div>"
            f"<div style='text-align:right;'><span style='font-family:JetBrains Mono,monospace; font-size:20px; font-weight:800; color:#D2FF00;'>SEAT {s_seat}</span><br>"
            f"<span style='font-size:11px; color:#A1A1AA;'>ROW {int(chosen_row['row'])}, COL {int(chosen_row['column'])}</span></div>"
            f"</div>",
            unsafe_allow_html=True,
        )

        seat_map = {r["seat_id"]: r for _, r in sub_sp.iterrows()}
        rm_seats = seats_df[seats_df["room_id"] == s_room]

        if viz_mode == "3D Realistic Classroom":
            seats_3d_payload = []
            for _, s in rm_seats.sort_values(["row", "column"]).iterrows():
                occ = seat_map.get(s["seat_id"])
                if occ is not None:
                    is_me = str(occ["student_id"]) == str(student_id)
                    seats_3d_payload.append({
                        "seat_id": str(s["seat_id"]),
                        "row": int(s["row"]),
                        "column": int(s["column"]),
                        "occupied": True,
                        "student_id": f"{occ['student_id']} (YOU)" if is_me else str(occ["student_id"]),
                        "department": str(occ["department"]).strip(),
                        "semester": str(occ["semester"]),
                        "exam_id": str(occ["exam_id"]),
                        "requires_ground_floor": int(occ["requires_ground_floor"]) == 1,
                        "is_changed": is_me,
                        "change_note": "",
                        "dimmed": (loc_mode == "Spotlight My Seat") and not is_me,
                    })
                else:
                    seats_3d_payload.append({"seat_id": str(s["seat_id"]), "row": int(s["row"]), "column": int(s["column"]), "occupied": False})
            render_3d_classroom(
                room_meta=rm_meta.to_dict(),
                seats_data=seats_3d_payload,
                slot_info=slot_row,
                faculty_list=fac_list,
                ta_list=ta_list,
                dept_palette=DEPT_PALETTE,
                spotlight=loc_mode,
                height=650,
            )
        else:
            st.markdown("<div class='stage-banner'>▲ FRONT OF CLASSROOM — INVIGILATOR DESK ▲</div>", unsafe_allow_html=True)
            html = f"<div style='display:grid; grid-template-columns: repeat({int(rm_meta['columns'])}, minmax(105px, 1fr)); gap:14px;'>"
            for _, s in rm_seats.sort_values(["row", "column"]).iterrows():
                occ = seat_map.get(s["seat_id"])
                if occ is not None:
                    bg, fg, bd = get_dept_colors(occ["department"])
                    is_me = str(occ["student_id"]) == str(student_id)
                    dimmed = (loc_mode == "Spotlight My Seat") and not is_me
                    html += (
                        f"<div class='seat-tile' style='background:{bg}; border:1.5px solid {bd}; opacity:{'0.22' if dimmed else '1.0'}; "
                        f"box-shadow:{'0 0 0 2.5px #D2FF00' if is_me else 'none'};'>"
                        f"<div style='display:flex; justify-content:space-between; font-family:JetBrains Mono,monospace; font-size:11px; font-weight:700; color:{fg};'>"
                        f"<span>{s['seat_id']}</span><span>{'♿' if int(occ['requires_ground_floor']) == 1 else ''}</span></div>"
                        f"<div style='font-weight:800; font-size:13.5px; color:#FFFFFF; margin-top:4px;'>{occ['department']} • {occ['exam_id']}</div>"
                        f"<div style='font-size:11px; color:#CBD5E1; margin-top:2px;'>{occ['student_id']}</div>"
                        f"{'<div style=\"font-size:10px; color:#D2FF00; font-weight:800; margin-top:3px;\">★ YOUR SEAT</div>' if is_me else ''}</div>"
                    )
                else:
                    html += (
                        f"<div style='background:#111215; border:1px dashed rgba(255,255,255,0.12); border-radius:12px; padding:12px; "
                        f"font-size:11px; color:#52525B; text-align:center;'><b>{s['seat_id']}</b><br>OPEN</div>"
                    )
            html += "</div>"
            st.markdown(html, unsafe_allow_html=True)

    st.stop()


# ==============================================================================
# 3B. ADMINISTRATOR STUDIO (UNCLUTTERED MULTI-WORKSPACE ARCHITECTURE)
# ==============================================================================
admin_username = st.session_state.get("auth_user", "admin").upper()
inject_heavy_ambient_engine()
admin_page = st.session_state.get("admin_page", "Overview")
last_res = st.session_state.get("last_result")
sched_diff = st.session_state.get("schedule_diff")

# --- MINIMAL, CALM ADMIN SIDEBAR ---
with st.sidebar:
    st.markdown(
        f"<div class='rail-brand'>"
        f"<div class='rail-title'>Exam<span>Sync</span></div>"
        f"<div class='rail-sub'>Team Strivers • MNNIT</div>"
        f"<div class='role-pill'>🛡️ ADMIN • {admin_username}</div>"
        f"</div>",
        unsafe_allow_html=True,
    )

    st.markdown("<div class='rail-section-label'>WORKSPACES</div>", unsafe_allow_html=True)
    nav_items = [
        ("Overview", "✦  Overview Hub"),
        ("Timetable", "🗓️  Timetable & Admit Cards"),
        ("Classrooms", "🏛️  3D Classroom Explorer"),
        ("Roster", "👥  Duty Roster"),
        ("Emergency", "⚡  Emergency & Policy"),
        ("Exports", "📦  Exports & Data Studio"),
    ]
    for page_key, page_label in nav_items:
        is_curr = admin_page == page_key
        if st.button(
            page_label,
            type="primary" if is_curr else "secondary",
            use_container_width=True,
            key=f"anav_{page_key}",
        ):
            nav_go("admin_page", page_key)

    st.markdown("<div class='rail-section-label'>SOLVER ENGINE</div>", unsafe_allow_html=True)
    if st.button("Run 3-Stage Optimizer", use_container_width=True, key="sb_run_opt"):
        with st.spinner("Optimizing timetable, seating & duties..."):
            st.session_state["last_result"] = solve_examsync(str(DATA_DIR), str(OUT_DIR))
            st.toast("Optimization complete", icon="⚡")
            st.rerun()

    st.markdown("<div class='rail-section-label'>SESSION</div>", unsafe_allow_html=True)
    if st.button("Sign Out / Switch Role", use_container_width=True, key="adm_signout"):
        st.session_state.pop("auth_role", None)
        st.session_state.pop("auth_user", None)
        st.rerun()
    if st.button("Replay Intro", use_container_width=True, key="adm_intro"):
        st.session_state["entered_dashboard"] = False
        st.rerun()


# --- CROSS-PAGE ALERT STRIPS (ONLY SHOWN WHEN AN EVENT NEEDS ATTENTION) ---
if last_res and last_res.get("status") == "INFEASIBLE" and admin_page != "Emergency":
    al1, al2 = st.columns([3.4, 1], gap="medium")
    with al1:
        st.error(f"**Resource Shortage Detected ({last_res.get('stage', 'Solver')})** — Constraints need extension to fit the plan.")
    with al2:
        if st.button("Resolve Shortage  →", type="primary", use_container_width=True):
            nav_go("admin_page", "Emergency")

if sched_diff and admin_page not in ("Overview", "Emergency"):
    cts = sched_diff["counts"]
    st.markdown(
        f"<div class='diff-banner' style='padding:12px 18px;'>"
        f"<span style='color:#D2FF00; font-family:JetBrains Mono,monospace; font-size:11px; font-weight:700;'>⚡ ACTIVE SCHEDULE DIFF:</span> "
        f"<span style='font-size:13px; color:#FAFAFA;'>{sched_diff['trigger']} — "
        f"<b>{cts['exams']}</b> courses, <b>{cts['seats']}</b> seats, <b>{cts['duties']}</b> duties highlighted.</span></div>",
        unsafe_allow_html=True,
    )


# ==============================================================================
# ADMIN PAGE 1: OVERVIEW HUB (SPACIOUS EXECUTIVE LAUNCHPAD)
# ==============================================================================
if admin_page == "Overview":
    if has_outputs:
        rep = json.loads((OUT_DIR / "validation_report.json").read_text())
        footer_right = (
            f"AUDIT <span class='ok'>{rep['status']}</span>  •  "
            f"<b>{rep['total_exams_scheduled']}</b> COURSES  •  "
            f"<b>{rep['total_registrations_seated']:,}</b> SEATS"
        )
        core_sub = f"{rep['constraint_violations_count']} VIOLATIONS"
    else:
        footer_right = "STATUS <span class='ok'>STANDBY</span>  •  RUN OPTIMIZER IN LEFT RAIL"
        core_sub = "3-STAGE MILP"

    st.markdown(f"""
    <div class="artist-hero">
        <div class="artist-orb-glow-1"></div>
        <div class="artist-orb-glow-2"></div>
        <span class="artist-reticle tl">+</span>
        <span class="artist-reticle tr">+</span>
        <span class="artist-reticle bl">+</span>
        <span class="artist-reticle br">+</span>
        <div class="artist-grid">
            <div class="artist-copy">
                <div class="artist-eyebrow"><b>TEAM STRIVERS</b>  //  MNNIT ALLAHABAD</div>
                <div class="artist-display">
                    Exam<span class="lime-grad">Sync</span><br/>
                    Command <span class="serif-italic">Studio.</span>
                </div>
                <div class="artist-lead">
                    Zero clashes. Zero guesswork. Orchestrating spatial seating, invigilation fairness, and live contingency repair in one calm space.
                </div>
            </div>
            <div class="artist-sculpture" aria-hidden="true">
                <div class="artist-ring-outer"></div>
                <div class="artist-ring-inner"></div>
                <div class="artist-core">
                    <span class="beacon-dot"></span>
                    <div class="artist-core-label">SOLVER<br/>READY</div>
                    <div class="artist-core-sub">{core_sub}</div>
                </div>
            </div>
        </div>
        <div class="artist-footer-strip">
            <div>MNNIT ALLAHABAD  //  EXAMINATION STUDIO</div>
            <div>{footer_right}</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    if has_outputs:
        _tt_ov = pd.read_csv(OUT_DIR / 'daywise_course_timetable.csv')
        _sp_ov = pd.read_csv(OUT_DIR / 'seating_plan.csv')
        _ros_ov = pd.read_csv(OUT_DIR / 'duty_roster.csv')
        _rm_ov = pd.read_csv(DATA_DIR / 'rooms.csv')
        render_3d_command_telemetry(rep, _tt_ov, _sp_ov, _ros_ov, _rm_ov)
        st.markdown("<div class='spacer-md'></div>", unsafe_allow_html=True)

    # Live Diff Inspector on Overview when active
    if sched_diff:
        cts = sched_diff["counts"]
        st.markdown(
            f"<div class='diff-banner'>"
            f"<div style='display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:12px;'>"
            f"<div><span style='color:#D2FF00; font-family:JetBrains Mono,monospace; font-size:11.5px; font-weight:700;'>⚡ LIVE EMERGENCY SCHEDULE DIFF</span><br>"
            f"<span style='font-size:15px; font-weight:700; color:#FAFAFA;'>Trigger: {sched_diff['trigger']}</span></div>"
            f"<div style='font-family:JetBrains Mono,monospace; font-size:12px; color:#E4E4E7;'>"
            f"<b style='color:#D2FF00;'>{cts['exams']}</b> Courses  |  <b style='color:#D2FF00;'>{cts['seats']}</b> Seats  |  <b style='color:#D2FF00;'>{cts['duties']}</b> Duties"
            f"</div></div></div>",
            unsafe_allow_html=True,
        )
        with st.expander("Inspect Before → After Schedule Changes", expanded=False):
            dt1, dt2, dt3 = st.tabs([f"Courses ({cts['exams']})", f"Seats ({cts['seats']})", f"Duties ({cts['duties']})"])
            with dt1:
                st.dataframe(sched_diff["timetable_df"], use_container_width=True, hide_index=True) if not sched_diff["timetable_df"].empty else st.caption("No courses moved.")
            with dt2:
                st.dataframe(sched_diff["seating_df"], use_container_width=True, hide_index=True) if not sched_diff["seating_df"].empty else st.caption("No seats moved.")
            with dt3:
                st.dataframe(sched_diff["duty_df"], use_container_width=True, hide_index=True) if not sched_diff["duty_df"].empty else st.caption("No duties changed.")
            if st.button("Clear Change Highlights", key="ov_clear_diff"):
                st.session_state.pop("schedule_diff", None)
                st.rerun()

    st.markdown(
        "<div class='sec-head'>"
        "<div><div class='sec-kicker'>COMMAND ARCHITECTURE</div>"
        "<div class='sec-title'>Control Workspaces</div></div>"
        "<div class='sec-sub'>Select a dedicated module below to inspect, simulate, or export.</div>"
        "</div>",
        unsafe_allow_html=True,
    )

    svg_cal = "<svg width='20' height='20' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'><rect x='3' y='4' width='18' height='18' rx='2'/><line x1='16' y1='2' x2='16' y2='6'/><line x1='8' y1='2' x2='8' y2='6'/><line x1='3' y1='10' x2='21' y2='10'/></svg>"
    svg_3d = "<svg width='20' height='20' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'><path d='M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z'/><polyline points='3.27 6.96 12 12.01 20.73 6.96'/><line x1='12' y1='22.08' x2='12' y2='12'/></svg>"
    svg_users = "<svg width='20' height='20' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'><path d='M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2'/><circle cx='9' cy='7' r='4'/><path d='M22 21v-2a4 4 0 0 0-3-3.87'/><path d='M16 3.13a4 4 0 0 1 0 7.75'/></svg>"
    svg_bolt = "<svg width='20' height='20' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'><polygon points='13 2 3 14 12 14 11 22 21 10 12 10 13 2'/></svg>"
    svg_box = "<svg width='20' height='20' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'><path d='M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4'/><polyline points='7 10 12 15 17 10'/><line x1='12' y1='15' x2='12' y2='3'/></svg>"

    r1c1, r1c2, r1c3 = st.columns(3, gap="large")
    with r1c1:
        st.markdown(
            f"<div class='hub-card' style='--hub-accent:#D2FF00; --hub-glow:rgba(210,255,0,0.16);'>"
            f"<div class='hub-top'><div class='hub-icon'>{svg_cal}</div><span class='hub-tag'>MODULE 01 • QR PASS</span></div>"
            f"<div><div class='hub-title'>Timetable & Admit Cards</div>"
            f"<div class='hub-desc'>Inspect day-wise session tracks, filter master schedules, and issue QR student hall tickets.</div></div></div>",
            unsafe_allow_html=True,
        )
        if st.button("Open Timetable  →", use_container_width=True, key="hub_go_tt"):
            nav_go("admin_page", "Timetable")
    with r1c2:
        st.markdown(
            f"<div class='hub-card' style='--hub-accent:#38BDF8; --hub-glow:rgba(56,189,248,0.16);'>"
            f"<div class='hub-top'><div class='hub-icon'>{svg_3d}</div><span class='hub-tag'>MODULE 02 • WEBGL 3D</span></div>"
            f"<div><div class='hub-title'>3D Classroom Explorer</div>"
            f"<div class='hub-desc'>Step inside a realistic 3D exam hall with real portraits, branch spotlights, and attendance sheets.</div></div></div>",
            unsafe_allow_html=True,
        )
        if st.button("Launch 3D Hall  →", use_container_width=True, key="hub_go_3d"):
            nav_go("admin_page", "Classrooms")
    with r1c3:
        st.markdown(
            f"<div class='hub-card' style='--hub-accent:#A855F7; --hub-glow:rgba(168,85,247,0.16);'>"
            f"<div class='hub-top'><div class='hub-icon'>{svg_users}</div><span class='hub-tag'>MODULE 03 • QUOTAS</span></div>"
            f"<div><div class='hub-title'>Duty Roster & Fairness</div>"
            f"<div class='hub-desc'>Verify exact Professor quotas, audit TA balance, and download individual duty charts.</div></div></div>",
            unsafe_allow_html=True,
        )
        if st.button("Open Duty Roster  →", use_container_width=True, key="hub_go_ros"):
            nav_go("admin_page", "Roster")

    st.markdown("<div class='spacer-sm'></div>", unsafe_allow_html=True)
    r2c1, r2c2 = st.columns(2, gap="large")
    with r2c1:
        st.markdown(
            f"<div class='hub-card' style='--hub-accent:#F59E0B; --hub-glow:rgba(245,158,11,0.16);'>"
            f"<div class='hub-top'><div class='hub-icon'>{svg_bolt}</div><span class='hub-tag'>MODULE 04 • LIVE REPAIR</span></div>"
            f"<div><div class='hub-title'>Emergency & Policy Center</div>"
            f"<div class='hub-desc'>Simulate teacher absences, room closures, or day suspensions with Before → After diffs and constraint extensions.</div></div></div>",
            unsafe_allow_html=True,
        )
        if st.button("Open Emergency Center  →", use_container_width=True, key="hub_go_em"):
            nav_go("admin_page", "Emergency")
    with r2c2:
        st.markdown(
            f"<div class='hub-card' style='--hub-accent:#10B981; --hub-glow:rgba(16,185,129,0.16);'>"
            f"<div class='hub-top'><div class='hub-icon'>{svg_box}</div><span class='hub-tag'>MODULE 05 • STUDIO</span></div>"
            f"<div><div class='hub-title'>Exports & Data Studio</div>"
            f"<div class='hub-desc'>Download branded PDFs and Excel workbooks, upload CSV/ZIP datasets, or customize the institute crest.</div></div></div>",
            unsafe_allow_html=True,
        )
        if st.button("Open Export Studio  →", use_container_width=True, key="hub_go_exp"):
            nav_go("admin_page", "Exports")

    render_contributors_section()


# ==============================================================================
# ADMIN PAGE 2: TIMETABLE & ADMIT CARDS
# ==============================================================================
elif admin_page == "Timetable":
    st.markdown("""
    <div class="page-hero">
        <div>
            <div class="hero-kicker"><b>WORKSPACE 01</b> • ACADEMIC SCHEDULING</div>
            <div class="hero-title">Timetable & <span>Admit Cards</span></div>
            <div class="hero-sub">Inspect clash-free session tracks, filter the master course ledger, or issue QR-enabled student hall tickets.</div>
        </div>
        <div class="status-chip"><span class="beacon-dot"></span> CLASH-FREE TIMETABLE</div>
    </div>
    """, unsafe_allow_html=True)

    if not has_outputs:
        st.info("Run the 3-Stage Optimizer from the left rail to generate the timetable.")
    else:
        render_dept_key_bar()
        tt = pd.read_csv(OUT_DIR / "daywise_course_timetable.csv")
        sp = pd.read_csv(OUT_DIR / "seating_plan.csv")
        render_interactive_gantt_timeline(tt)
        st.markdown("<div class='spacer-sm'></div>", unsafe_allow_html=True)

        view_mode = st.radio(
            "View",
            ["Session Track Cards", "Master Course Table", "Student Admit Card & QR"],
            horizontal=True,
            label_visibility="collapsed",
        )
        st.markdown("<div class='spacer-md'></div>", unsafe_allow_html=True)

        if view_mode == "Session Track Cards":
            dates = sorted(tt["date"].unique())
            sel_date = st.selectbox("Examination Date", dates)
            st.markdown("<div class='spacer-sm'></div>", unsafe_allow_html=True)

            changed_exams_map = (sched_diff or {}).get("changed_exams", {})
            day_df = tt[tt["date"] == sel_date]
            cols = st.columns(max(1, day_df["slot_id"].nunique()), gap="large")
            for idx, (sid, grp) in enumerate(day_df.groupby("slot_id")):
                with cols[idx]:
                    st.markdown(
                        f"<div class='session-header-card'>"
                        f"<div><span style='color:#D2FF00; font-family:JetBrains Mono,monospace; font-weight:700;'>SESSION {sid}</span><br>"
                        f"<span style='font-size:16px; font-weight:700;'>{grp.iloc[0]['start_time']} – {grp.iloc[0]['end_time']}</span></div>"
                        f"<div style='text-align:right;'><span style='font-family:JetBrains Mono,monospace; font-size:18px; font-weight:700;'>{len(grp)}</span><br>"
                        f"<span style='color:#A1A1AA; font-size:11px;'>COURSES ({grp['registered_students'].sum()} STU)</span></div>"
                        f"</div>",
                        unsafe_allow_html=True,
                    )
                    for _, row in grp.iterrows():
                        bg, fg, bd = get_dept_colors(row["department"])
                        prev_slot_note = changed_exams_map.get(str(row["exam_id"]))
                        extra_glow = "box-shadow:0 0 0 2px #D2FF00;" if prev_slot_note else ""
                        moved_html = f"<span class='moved-badge'>⚡ MOVED ({prev_slot_note})</span>" if prev_slot_note else ""
                        st.markdown(
                            f"<div class='course-tile' style='background:{bg}; border:1px solid {bd}; {extra_glow}'>"
                            f"<div><span style='font-family:JetBrains Mono,monospace; font-weight:700; color:{fg}; font-size:14px;'>{row['exam_id']}</span>{moved_html}"
                            f"<div style='color:#F4F4F5; font-size:13.5px; margin-top:2px;'>{row['subject_name']}</div></div>"
                            f"<span style='background:rgba(0,0,0,0.35); padding:5px 12px; border-radius:999px; font-family:JetBrains Mono,monospace; font-size:11.5px; font-weight:700; color:{fg};'>{row['registered_students']} STU</span>"
                            f"</div>",
                            unsafe_allow_html=True,
                        )

        elif view_mode == "Master Course Table":
            f1, f2, f3, f4 = st.columns(4, gap="medium")
            d_fil = f1.selectbox("Department", ["All Departments"] + sorted(tt["department"].unique()))
            s_fil = f2.selectbox("Semester", ["All Semesters"] + [str(x) for x in sorted(tt["semester"].unique())])
            dt_fil = f3.selectbox("Exam Date", ["All Dates"] + sorted(tt["date"].unique()))
            q_fil = f4.text_input("Search Course", placeholder="Code or title...")
            st.markdown("<div class='spacer-sm'></div>", unsafe_allow_html=True)

            filt = tt.copy()
            if d_fil != "All Departments":
                filt = filt[filt["department"] == d_fil]
            if s_fil != "All Semesters":
                filt = filt[filt["semester"].astype(str) == s_fil]
            if dt_fil != "All Dates":
                filt = filt[filt["date"] == dt_fil]
            if q_fil.strip():
                filt = filt[filt["exam_id"].str.contains(q_fil, case=False) | filt["subject_name"].str.contains(q_fil, case=False)]

            clean_tt = filt[[
                "date", "slot_id", "start_time", "end_time", "exam_id",
                "subject_name", "department", "semester", "duration_minutes", "registered_students"
            ]].rename(columns={
                "date": "Exam Date", "slot_id": "Slot", "start_time": "Start",
                "end_time": "End", "exam_id": "Course", "subject_name": "Title",
                "department": "Branch", "semester": "Sem",
                "duration_minutes": "Duration (Min)", "registered_students": "Students",
            })
            st.dataframe(clean_tt, use_container_width=True, hide_index=True)

        else:
            sc1, sc2 = st.columns([1.2, 1.4], gap="large")
            sel_stu = sc1.selectbox("Student Registration No.", sorted(sp["student_id"].unique()))
            qr_base_url = sc2.text_input(
                "Same-Network QR Base URL (Wi-Fi / Hotspot IP)",
                value=get_default_portal_base_url(),
                key="lan_qr_base_url",
            ).rstrip("/")
            st.markdown("<div class='spacer-sm'></div>", unsafe_allow_html=True)

            stu_exams = (
                sp[sp["student_id"] == sel_stu]
                .merge(tt[["exam_id", "subject_name", "date", "start_time", "end_time"]], on="exam_id")
                .sort_values(["date", "start_time"])
                .reset_index(drop=True)
            )
            if not stu_exams.empty:
                r0 = stu_exams.iloc[0]
                acc_badge = "♿ Ground Floor Required (Floor 0)" if int(r0["requires_ground_floor"]) == 1 else "Standard Access"
                qr_target_url = f"{qr_base_url}/?admit_student={quote(str(sel_stu))}"
                admit_pdf_bytes = build_student_admit_card_pdf(
                    str(DATA_DIR), str(OUT_DIR), student_id=str(sel_stu), qr_payload=qr_target_url
                )

                left_info, right_qr = st.columns([2.2, 1], gap="large")
                with left_info:
                    st.markdown(
                        f"<div class='session-header-card'>"
                        f"<div><span style='color:#D2FF00; font-family:JetBrains Mono,monospace; font-size:12px;'>STUDENT ADMIT PASS</span><br>"
                        f"<span style='font-size:22px; font-weight:800;'>{sel_stu} • {r0['department']} (Semester {r0['semester']})</span></div>"
                        f"<div style='color:#D2FF00; font-weight:700;'>{acc_badge}</div></div>",
                        unsafe_allow_html=True,
                    )
                    st.download_button(
                        f"Download Admit Card PDF ({sel_stu})",
                        data=admit_pdf_bytes,
                        file_name=f"ExamSync_Admit_Card_{sel_stu}.pdf",
                        mime="application/pdf",
                        type="primary",
                        use_container_width=True,
                    )
                    st.caption(f"Same-Network QR Link: `{qr_target_url}`")

                with right_qr:
                    qr_b64 = base64.b64encode(generate_qr_png_bytes(qr_target_url)).decode("utf-8")
                    st.markdown(
                        f"<div class='qr-card'>"
                        f"<div style='font-family:JetBrains Mono,monospace; font-size:11px; color:#D2FF00; font-weight:700; margin-bottom:8px;'>SCAN ON SAME WI-FI / HOTSPOT</div>"
                        f"<img src='data:image/png;base64,{qr_b64}' style='width:146px; height:146px; border-radius:10px; background:#FFFFFF; padding:6px;' />"
                        f"<div style='font-size:11px; color:#A1A1AA; margin-top:8px;'>Reg. No.: <b>{sel_stu}</b></div></div>",
                        unsafe_allow_html=True,
                    )

                st.markdown("<div class='spacer-md'></div>", unsafe_allow_html=True)
                stu_exams["dt_parsed"] = pd.to_datetime(stu_exams["date"])
                card_cols = st.columns(min(3, len(stu_exams)), gap="large")
                for idx, row in stu_exams.iterrows():
                    gap_txt = "First Exam" if idx == 0 else f"{(row['dt_parsed'] - stu_exams.loc[idx - 1, 'dt_parsed']).days} Day Prep Gap"
                    with card_cols[idx % len(card_cols)]:
                        st.markdown(
                            f"<div class='glass-panel'>"
                            f"<div style='display:flex; justify-content:space-between; font-family:JetBrains Mono,monospace; font-size:11px; color:#D2FF00; margin-bottom:8px;'>"
                            f"<span>{row['date']} • {row['slot_id']}</span><span>{gap_txt}</span></div>"
                            f"<div style='font-size:18px; font-weight:800; color:#FFFFFF;'>{row['exam_id']}</div>"
                            f"<div style='font-size:13px; color:#A1A1AA; margin-bottom:14px;'>{row['subject_name']}</div>"
                            f"<div style='border-top:1px solid rgba(255,255,255,0.08); padding-top:10px; display:flex; justify-content:space-between; font-family:JetBrains Mono,monospace; font-size:12px;'>"
                            f"<span>ROOM: <b>{row['room_id']}</b></span><span>SEAT: <b style='color:#D2FF00;'>{row['seat_id']}</b></span>"
                            f"</div></div>",
                            unsafe_allow_html=True,
                        )


# ==============================================================================
# ADMIN PAGE 3: 3D & 2D CLASSROOM EXPLORER
# ==============================================================================
elif admin_page == "Classrooms":
    st.markdown("""
    <div class="page-hero">
        <div>
            <div class="hero-kicker"><b>WORKSPACE 02</b> • SPATIAL SEATING ENGINE</div>
            <div class="hero-title">3D Classroom <span>Explorer</span></div>
            <div class="hero-sub">Inspect real-portrait 3D seating plans, isolate branches or PwD seats, and print room-wise branch attendance sheets.</div>
        </div>
        <div class="status-chip"><span class="beacon-dot"></span> REALISTIC 3D DIGITAL TWIN</div>
    </div>
    """, unsafe_allow_html=True)

    if not has_outputs:
        st.info("Run the 3-Stage Optimizer from the left rail to inspect classrooms.")
    else:
        render_dept_key_bar()
        sp = pd.read_csv(OUT_DIR / "seating_plan.csv")
        roster = pd.read_csv(OUT_DIR / "duty_roster.csv")
        slots_df = pd.read_csv(DATA_DIR / "slots.csv")
        rooms_df = pd.read_csv(DATA_DIR / "rooms.csv")
        seats_df = pd.read_csv(DATA_DIR / "seats.csv")

        c1, c2, c3 = st.columns([1.2, 1.2, 1], gap="large")
        slot_opts = [f"{r['slot_id']}  •  {r['date']} ({r['start_time']}–{r['end_time']})" for _, r in slots_df.iterrows()]
        slot_choice = c1.selectbox("Session Slot", slot_opts).split("  •  ")[0]

        reg_rooms = rooms_df[rooms_df["room_type"] == "regular"]
        room_opts = [f"{r['room_id']}  •  Floor {r['floor']} ({r['exam_capacity']} Seats)" for _, r in reg_rooms.iterrows()]
        room_choice = c2.selectbox("Classroom", room_opts, index=2 if len(room_opts) > 2 else 0).split("  •  ")[0]

        sub_sp = sp[(sp["slot_id"] == slot_choice) & (sp["room_id"] == room_choice)]
        active_depts = sorted(sub_sp["department"].unique())
        changed_seats_map = (sched_diff or {}).get("changed_seats", {})
        spotlight = c3.selectbox("Spotlight Filter", ["All Seats", "Changed Seats (⚡)", "PwD Priority (♿)"] + active_depts)

        rm_meta = reg_rooms[reg_rooms["room_id"] == room_choice].iloc[0]
        sub_ros = roster[(roster["slot_id"] == slot_choice) & (roster["room_id"] == room_choice)]
        fac_list = sub_ros[sub_ros["role"] == "Faculty_Regular"]["person_id"].tolist()
        ta_list = sub_ros[sub_ros["role"] == "TA"]["person_id"].tolist()

        st.markdown("<div class='spacer-sm'></div>", unsafe_allow_html=True)
        bar_l, bar_r = st.columns([1.4, 1], gap="large")
        with bar_l:
            grid_view_mode = st.radio(
                "View Mode",
                ["3D Realistic Classroom", "2D Seat Grid"],
                horizontal=True,
                label_visibility="collapsed",
                key="tab2_grid_view_mode",
            )
        with bar_r:
            st.download_button(
                f"Download Attendance Sheet PDF ({room_choice} • {slot_choice})",
                data=build_room_attendance_sheet_pdf(
                    str(DATA_DIR), str(OUT_DIR), slot_filter=slot_choice, room_filter=room_choice
                ),
                file_name=f"ExamSync_Attendance_{slot_choice}_{room_choice}.pdf",
                mime="application/pdf",
                use_container_width=True,
            )

        st.markdown("<div class='spacer-sm'></div>", unsafe_allow_html=True)
        if len(sub_sp) > 0:
            occ_pct = round(100 * len(sub_sp) / int(rm_meta["exam_capacity"]))
            st.markdown(
                f"<div class='session-header-card'>"
                f"<div><span style='color:#D2FF00; font-family:JetBrains Mono,monospace; font-weight:700;'>● CLASSROOM TELEMETRY</span><br>"
                f"<span style='font-size:15px;'>Branches ({len(active_depts)}): <b>{', '.join(active_depts)}</b> • Faculty: <b>{', '.join(fac_list)}</b> • TAs: <b>{', '.join(ta_list)}</b></span></div>"
                f"<div style='text-align:right;'><span style='font-family:JetBrains Mono,monospace; font-size:20px; font-weight:800; color:#D2FF00;'>{len(sub_sp)}/{rm_meta['exam_capacity']}</span><br>"
                f"<span style='font-size:11px; color:#A1A1AA;'>{occ_pct}% OCCUPANCY</span></div></div>",
                unsafe_allow_html=True,
            )
        else:
            st.warning(f"Classroom {room_choice} has no scheduled exam in {slot_choice}.")

        seat_map = {r["seat_id"]: r for _, r in sub_sp.iterrows()}
        rm_seats = seats_df[seats_df["room_id"] == room_choice]

        if grid_view_mode == "3D Realistic Classroom":
            slot_row = slots_df[slots_df["slot_id"] == slot_choice].iloc[0].to_dict()
            seats_3d_payload = []
            for _, s in rm_seats.sort_values(["row", "column"]).iterrows():
                occ = seat_map.get(s["seat_id"])
                if occ is not None:
                    is_pwd = int(occ["requires_ground_floor"]) == 1
                    seat_change_note = changed_seats_map.get((str(slot_choice), str(room_choice), str(s["seat_id"])))
                    is_changed = seat_change_note is not None
                    dimmed = (
                        (spotlight == "Changed Seats (⚡)" and not is_changed)
                        or (spotlight == "PwD Priority (♿)" and not is_pwd)
                        or (spotlight not in ("All Seats", "Changed Seats (⚡)", "PwD Priority (♿)") and occ["department"] != spotlight)
                    )
                    seats_3d_payload.append({
                        "seat_id": str(s["seat_id"]),
                        "row": int(s["row"]),
                        "column": int(s["column"]),
                        "occupied": True,
                        "student_id": str(occ["student_id"]),
                        "department": str(occ["department"]).strip(),
                        "semester": str(occ["semester"]),
                        "exam_id": str(occ["exam_id"]),
                        "requires_ground_floor": is_pwd,
                        "is_changed": is_changed,
                        "change_note": seat_change_note or "",
                        "dimmed": dimmed,
                    })
                else:
                    seats_3d_payload.append({"seat_id": str(s["seat_id"]), "row": int(s["row"]), "column": int(s["column"]), "occupied": False})

            render_3d_classroom(
                room_meta=rm_meta.to_dict(),
                seats_data=seats_3d_payload,
                slot_info=slot_row,
                faculty_list=fac_list,
                ta_list=ta_list,
                dept_palette=DEPT_PALETTE,
                spotlight=spotlight,
                height=670,
            )
        else:
            st.markdown("<div class='stage-banner'>▲ FRONT OF CLASSROOM — INVIGILATOR DESK ▲</div>", unsafe_allow_html=True)
            html = f"<div style='display:grid; grid-template-columns: repeat({int(rm_meta['columns'])}, minmax(105px, 1fr)); gap:14px;'>"
            for _, s in rm_seats.sort_values(["row", "column"]).iterrows():
                occ = seat_map.get(s["seat_id"])
                if occ is not None:
                    bg, fg, bd = get_dept_colors(occ["department"])
                    is_pwd = int(occ["requires_ground_floor"]) == 1
                    seat_change_note = changed_seats_map.get((str(slot_choice), str(room_choice), str(s["seat_id"])))
                    is_changed = seat_change_note is not None
                    dimmed = (
                        (spotlight == "Changed Seats (⚡)" and not is_changed)
                        or (spotlight == "PwD Priority (♿)" and not is_pwd)
                        or (spotlight not in ("All Seats", "Changed Seats (⚡)", "PwD Priority (♿)") and occ["department"] != spotlight)
                    )
                    glow = "0 0 0 2px #D2FF00" if (is_changed or (spotlight != "All Seats" and not dimmed)) else "none"
                    moved_tag = f"<div style='font-size:9.5px; color:#D2FF00; font-weight:700; margin-top:3px;'>⚡ {seat_change_note}</div>" if is_changed else ""
                    html += (
                        f"<div class='seat-tile' style='background:{bg}; border:1.5px solid {bd}; opacity:{'0.2' if dimmed else '1.0'}; box-shadow:{glow};'>"
                        f"<div style='display:flex; justify-content:space-between; font-family:JetBrains Mono,monospace; font-size:11px; font-weight:700; color:{fg};'>"
                        f"<span>{s['seat_id']}</span><span>{' ♿' if is_pwd else ''}</span></div>"
                        f"<div style='font-weight:800; font-size:13.5px; color:#FFFFFF; margin-top:4px;'>{occ['department']} • {occ['exam_id']}</div>"
                        f"<div style='font-size:11px; color:#CBD5E1; margin-top:2px;'>{occ['student_id']}</div>{moved_tag}</div>"
                    )
                else:
                    html += (
                        f"<div style='background:#111215; border:1px dashed rgba(255,255,255,0.12); border-radius:12px; padding:12px; "
                        f"font-size:11px; color:#52525B; text-align:center;'><b>{s['seat_id']}</b><br>OPEN</div>"
                    )
            html += "</div>"
            st.markdown(html, unsafe_allow_html=True)


# ==============================================================================
# ADMIN PAGE 4: DUTY ROSTER & FAIRNESS
# ==============================================================================
elif admin_page == "Roster":
    st.markdown("""
    <div class="page-hero">
        <div>
            <div class="hero-kicker"><b>WORKSPACE 03</b> • INVIGILATION STAFFING</div>
            <div class="hero-title">Duty <span>Roster</span> & Fairness</div>
            <div class="hero-sub">Audit exact faculty regular/reserve quotas, TA workload balance, and export individual duty orders.</div>
        </div>
        <div class="status-chip"><span class="beacon-dot"></span> EXACT QUOTA COMPLIANCE</div>
    </div>
    """, unsafe_allow_html=True)

    if not has_outputs:
        st.info("Run the 3-Stage Optimizer from the left rail to inspect duty rosters.")
    else:
        roster = pd.read_csv(OUT_DIR / "duty_roster.csv")
        pers_df = pd.read_csv(DATA_DIR / "personnel.csv")
        roster["Role Label"] = roster["role"].map(ROLE_LABELS).fillna(roster["role"])
        render_duty_balance_visualizer(roster, pers_df)
        st.markdown("<div class='spacer-sm'></div>", unsafe_allow_html=True)

        with st.container(border=True):
            dl_c1, dl_c2, dl_c3 = st.columns([1.4, 1.1, 1.1], gap="large")
            with dl_c1:
                indiv_opts = [f"{r.person_id} — {r.designation} ({r.department})" for r in pers_df.sort_values("person_id").itertuples()]
                sel_indiv_id = st.selectbox("Individual Invigilator / TA Duty Chart", indiv_opts, key="tab3_indiv_pers").split(" — ")[0]
            with dl_c2:
                st.markdown("<div style='height:28px;'></div>", unsafe_allow_html=True)
                st.download_button(
                    f"Download Individual PDF ({sel_indiv_id})",
                    data=build_individual_invigilator_pdf(str(DATA_DIR), str(OUT_DIR), person_id=sel_indiv_id),
                    file_name=f"ExamSync_Duty_Chart_{sel_indiv_id}.pdf",
                    mime="application/pdf",
                    type="primary",
                    use_container_width=True,
                )
            with dl_c3:
                st.markdown("<div style='height:28px;'></div>", unsafe_allow_html=True)
                st.download_button(
                    "Download Master Roster PDF",
                    data=build_duty_roster_pdf(str(DATA_DIR), str(OUT_DIR), slot_filter="ALL"),
                    file_name="ExamSync_Faculty_Invigilator_Duty_Roster.pdf",
                    mime="application/pdf",
                    use_container_width=True,
                )

        r_mode = st.radio("Roster View", ["Quota & Fairness Audit", "Slot Duty Schedule"], horizontal=True, label_visibility="collapsed")
        st.markdown("<div class='spacer-sm'></div>", unsafe_allow_html=True)

        if r_mode == "Quota & Fairness Audit":
            col_fac, col_ta = st.columns([1.25, 1], gap="large")
            with col_fac:
                st.markdown("#### Faculty Quota Verification")
                fac_only = pers_df[pers_df["designation"] != "Teaching Assistant"].copy()
                reg_assigned = roster[roster["role"].isin(["Faculty_Regular", "Faculty_Sick_Room"])].groupby("person_id").size()
                res_assigned = roster[roster["role"] == "Faculty_Reserve"].groupby("person_id").size()
                fac_only["Assigned Regular"] = fac_only["person_id"].map(reg_assigned).fillna(0).astype(int)
                fac_only["Target Regular"] = fac_only["regular_quota"].fillna(0).astype(int)
                fac_only["Assigned Reserve"] = fac_only["person_id"].map(res_assigned).fillna(0).astype(int)
                fac_only["Target Reserve"] = fac_only["reserve_quota"].fillna(0).astype(int)
                fac_only["Status"] = fac_only.apply(
                    lambda r: "Exact Match" if (r["Assigned Regular"] == r["Target Regular"] and r["Assigned Reserve"] == r["Target Reserve"]) else "Mismatch",
                    axis=1,
                )
                st.dataframe(
                    fac_only[["person_id", "designation", "department", "Assigned Regular", "Target Regular", "Assigned Reserve", "Target Reserve", "Status"]].rename(
                        columns={"person_id": "Faculty ID", "designation": "Designation", "department": "Branch"}
                    ),
                    use_container_width=True,
                    hide_index=True,
                )
            with col_ta:
                st.markdown("#### Teaching Assistant Balance")
                ta_only = pers_df[pers_df["designation"] == "Teaching Assistant"][["person_id", "department", "requires_ground_floor"]].copy()
                ta_assigned = roster[roster["role"] == "TA"].groupby("person_id").size()
                ta_only["Assigned Duties"] = ta_only["person_id"].map(ta_assigned).fillna(0).astype(int)
                ta_only["Floor Scope"] = ta_only["requires_ground_floor"].map({1: "Ground Floor Only", 0: "All Floors"})
                st.dataframe(
                    ta_only[["person_id", "department", "Floor Scope", "Assigned Duties"]].rename(columns={"person_id": "TA ID", "department": "Branch"}),
                    column_config={
                        "Assigned Duties": st.column_config.ProgressColumn(
                            "Assigned Duties", format="%d duties", min_value=0, max_value=max(12, int(ta_only["Assigned Duties"].max()))
                        )
                    },
                    use_container_width=True,
                    hide_index=True,
                )
        else:
            c1, c2, c3 = st.columns(3, gap="medium")
            role_f = c1.selectbox("Role", ["All Roles"] + sorted(roster["Role Label"].unique()))
            room_f = c2.selectbox("Room", ["All Rooms"] + sorted(roster["room_id"].unique()))
            pers_f = c3.text_input("Search ID", placeholder="F001 or TA05...")
            vr = roster.copy()
            if role_f != "All Roles":
                vr = vr[vr["Role Label"] == role_f]
            if room_f != "All Rooms":
                vr = vr[vr["room_id"] == room_f]
            if pers_f.strip():
                vr = vr[vr["person_id"].str.contains(pers_f, case=False)]

            changed_duties_map = (sched_diff or {}).get("changed_duties", {})
            vr["Change Status"] = [
                f"⚡ {changed_duties_map[(str(r.slot_id), str(r.person_id), str(r.room_id))]}"
                if (str(r.slot_id), str(r.person_id), str(r.room_id)) in changed_duties_map
                else "Unchanged"
                for r in vr.itertuples()
            ]
            if changed_duties_map and st.checkbox("Show Only Changed / Reassigned Duties (⚡)", key="only_changed_duties"):
                vr = vr[vr["Change Status"] != "Unchanged"]
            vr["Access Scope"] = vr["requires_ground_floor"].map({1: "Ground Floor Only", 0: "Standard"})
            st.dataframe(
                vr[["date", "start_time", "end_time", "slot_id", "room_id", "person_id", "designation", "department", "Role Label", "Access Scope", "Change Status"]].rename(
                    columns={"date": "Date", "start_time": "Start", "end_time": "End", "slot_id": "Slot", "room_id": "Room", "person_id": "ID", "designation": "Designation", "department": "Branch", "Role Label": "Role"}
                ),
                use_container_width=True,
                hide_index=True,
            )


# ==============================================================================
# ADMIN PAGE 5: EMERGENCY & POLICY CENTER
# ==============================================================================
elif admin_page == "Emergency":
    st.markdown("""
    <div class="page-hero">
        <div>
            <div class="hero-kicker"><b>WORKSPACE 04</b> • LIVE RESILIENCE & RULES</div>
            <div class="hero-title">Emergency & <span>Policy Center</span></div>
            <div class="hero-sub">Inject real-world disruptions, inspect every Before → After change, and interactively extend constraints if resources run short.</div>
        </div>
        <div class="status-chip"><span class="beacon-dot"></span> LIVE REPAIR ENGINE</div>
    </div>
    """, unsafe_allow_html=True)

    render_emergency_seismic_console(last_res, sched_diff, has_outputs)
    st.markdown("<div class='spacer-sm'></div>", unsafe_allow_html=True)

    # Interactive Resource Shortage & Constraint Extension Assistant
    if last_res and last_res.get("status") == "INFEASIBLE":
        st.markdown(
            f"<div class='relax-box'>"
            f"<div style='font-family:JetBrains Mono,monospace; font-size:12px; color:#FCA5A5; font-weight:700; letter-spacing:0.08em;'>"
            f"RESOURCE SHORTAGE DETECTED — {last_res.get('stage', 'SOLVER')}</div>"
            f"<div style='font-size:19px; font-weight:800; color:#FFFFFF; margin-top:4px;'>"
            f"Which constraint would you like to extend to fit the new plan?</div></div>",
            unsafe_allow_html=True,
        )
        for err in last_res.get("errors", []):
            st.error(f"• {err}")

        relax_options = diagnose_shortage_options(last_res, DATA_DIR)
        chosen_keys = []
        rc1, rc2 = st.columns(2, gap="large")
        for idx, opt in enumerate(relax_options):
            with (rc1 if idx % 2 == 0 else rc2):
                rec_tag = "  ★ Recommended" if opt["recommended"] else ""
                if st.checkbox(f"{opt['title']}{rec_tag}", value=False, key=f"relax_chk_{opt['key']}"):
                    chosen_keys.append(opt["key"])
                st.caption(opt["detail"])

        pc1, pc2, pc3 = st.columns(3, gap="large")
        extra_days = pc1.number_input("Extra Calendar Days", min_value=1, max_value=10, value=2, step=1)
        ovf_rows = pc2.number_input("Overflow Room Rows", min_value=3, max_value=10, value=6, step=1)
        ovf_cols = pc3.number_input("Overflow Room Columns", min_value=3, max_value=10, value=6, step=1)

        if st.button("Apply Selected Constraint Extension(s) & Re-Solve", type="primary", use_container_width=True):
            if not chosen_keys:
                st.warning("Select at least one constraint above to extend.")
            else:
                if not st.session_state.get("pending_snapshot"):
                    st.session_state["pending_snapshot"] = capture_schedule_snapshot(OUT_DIR)
                with st.spinner("Extending constraints and re-optimizing..."):
                    notes = apply_constraint_relaxations(
                        DATA_DIR, chosen_keys, extra_days=int(extra_days), overflow_rows=int(ovf_rows), overflow_cols=int(ovf_cols)
                    )
                    new_res = solve_examsync(str(DATA_DIR), str(OUT_DIR))
                    st.session_state["last_result"] = new_res
                    if new_res.get("status") != "INFEASIBLE":
                        prev_trigger = st.session_state.get("pending_trigger", "Constraint Extension")
                        st.session_state["schedule_diff"] = compute_schedule_diff(
                            st.session_state.get("pending_snapshot"),
                            OUT_DIR,
                            trigger_reason=f"{prev_trigger} → Extended: {'; '.join(notes)}",
                        )
                        st.session_state["pending_snapshot"] = None
                        st.session_state["pending_trigger"] = None
                        st.toast("Schedule repaired!", icon="⚡")
                st.rerun()
        st.markdown("<div class='spacer-md'></div>", unsafe_allow_html=True)

    # Active Diff Panel
    if sched_diff:
        cts = sched_diff["counts"]
        st.markdown(
            f"<div class='diff-banner'>"
            f"<div style='display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:12px;'>"
            f"<div><span style='color:#D2FF00; font-family:JetBrains Mono,monospace; font-size:11.5px; font-weight:700;'>⚡ LIVE SCHEDULE DIFF</span><br>"
            f"<span style='font-size:15px; font-weight:700; color:#FAFAFA;'>Trigger: {sched_diff['trigger']}</span></div>"
            f"<div style='font-family:JetBrains Mono,monospace; font-size:12px; color:#E4E4E7;'>"
            f"<b style='color:#D2FF00;'>{cts['exams']}</b> Courses  |  <b style='color:#D2FF00;'>{cts['seats']}</b> Seats  |  <b style='color:#D2FF00;'>{cts['duties']}</b> Duties"
            f"</div></div></div>",
            unsafe_allow_html=True,
        )
        with st.expander("Inspect Highlighted Schedule Changes (Before → After)", expanded=True):
            d1, d2, d3 = st.tabs([f"Timetable ({cts['exams']})", f"Seating ({cts['seats']})", f"Duties ({cts['duties']})"])
            with d1:
                st.dataframe(sched_diff["timetable_df"], use_container_width=True, hide_index=True) if not sched_diff["timetable_df"].empty else st.caption("No courses moved.")
            with d2:
                st.dataframe(sched_diff["seating_df"], use_container_width=True, hide_index=True) if not sched_diff["seating_df"].empty else st.caption("No seats moved.")
            with d3:
                st.dataframe(sched_diff["duty_df"], use_container_width=True, hide_index=True) if not sched_diff["duty_df"].empty else st.caption("No duties changed.")
            b1, b2, b3 = st.columns(3, gap="medium")
            if b1.button("View Moved Seats in 3D  →", use_container_width=True):
                nav_go("admin_page", "Classrooms")
            if b2.button("View Moved Courses  →", use_container_width=True):
                nav_go("admin_page", "Timetable")
            if b3.button("Clear Change Highlights", use_container_width=True):
                st.session_state.pop("schedule_diff", None)
                st.rerun()

    em_tab1, em_tab2, em_tab3 = st.tabs(["Emergency Disruption Simulator", "Policy, Calendar & Rooms", "Audit Report"])

    with em_tab1:
        with st.container(border=True):
            st.markdown("#### Simulate a Live Disruption")
            st.caption("Mark a teacher unavailable, close a classroom, or suspend an exam day—ExamSync repairs the plan and highlights every change.")
            sc1, sc2, sc3 = st.columns(3, gap="large")
            d_type = sc1.selectbox(
                "Disruption Type",
                ["Faculty or TA Unavailable", "Classroom Closed", "Entire Exam Day Suspended (Emergency Closure)"],
            )
            slots_csv = pd.read_csv(DATA_DIR / "slots.csv")
            if d_type == "Entire Exam Day Suspended (Emergency Closure)":
                d_date = sc2.selectbox("Affected Exam Date", sorted(slots_csv["date"].astype(str).unique()), key="dis_date")
                d_slot, d_id = None, d_date
                sc3.info("All exams on this date will be rescheduled.")
            else:
                d_slot = sc2.selectbox("Affected Session Slot", slots_csv["slot_id"].tolist(), key="dis_slot")
                if d_type == "Faculty or TA Unavailable":
                    d_id = sc3.selectbox("Personnel ID", pd.read_csv(DATA_DIR / "personnel.csv")["person_id"].tolist())
                else:
                    d_id = sc3.selectbox("Room Number", pd.read_csv(DATA_DIR / "rooms.csv")["room_id"].tolist())

            st.markdown("<div class='spacer-sm'></div>", unsafe_allow_html=True)
            if st.button("Inject Disruption & Re-Optimize", type="primary", use_container_width=True):
                pre_snapshot = capture_schedule_snapshot(OUT_DIR)
                trigger_label = f"{d_type}: {d_id}" + (f" in {d_slot}" if d_slot else "")
                st.session_state["pending_snapshot"] = pre_snapshot
                st.session_state["pending_trigger"] = trigger_label

                if d_type == "Faculty or TA Unavailable":
                    pa = pd.read_csv(DATA_DIR / "personnel_availability.csv")
                    pa.loc[(pa["person_id"] == d_id) & (pa["slot_id"] == d_slot), "available"] = 0
                    pa.to_csv(DATA_DIR / "personnel_availability.csv", index=False)
                elif d_type == "Classroom Closed":
                    ra = pd.read_csv(DATA_DIR / "room_availability.csv")
                    ra.loc[(ra["room_id"] == d_id) & (ra["slot_id"] == d_slot), "available"] = 0
                    ra.to_csv(DATA_DIR / "room_availability.csv", index=False)
                else:
                    days_f = DATA_DIR / "exam_days.csv"
                    days_df = pd.read_csv(days_f)
                    days_df.loc[days_df["date"].astype(str) == str(d_id), "is_exam_day"] = 0
                    days_df.to_csv(days_f, index=False)
                    rebuild_window_and_availability(str(DATA_DIR))

                with st.spinner("Repairing schedule & computing diff..."):
                    res = solve_examsync(str(DATA_DIR), str(OUT_DIR))
                    st.session_state["last_result"] = res
                    if res.get("status") != "INFEASIBLE":
                        st.session_state["schedule_diff"] = compute_schedule_diff(pre_snapshot, OUT_DIR, trigger_reason=trigger_label)
                        st.session_state["pending_snapshot"] = None
                        st.session_state["pending_trigger"] = None
                st.rerun()

    with em_tab2:
        p_left, p_right = st.columns([1.2, 1], gap="large")
        with p_left:
            st.markdown("#### Institutional Policy Rules")
            pol_df = pd.read_csv(DATA_DIR / "policy.csv")
            pol_display = pd.DataFrame({
                "Policy Setting": pol_df["parameter"].map(lambda k: POLICY_LABELS.get(k, k)),
                "Configured Value": pol_df["value"].astype(str),
            })
            ed_pol = st.data_editor(pol_display, disabled=["Policy Setting"], use_container_width=True, hide_index=True, key="ed_pol")
            if st.button("Save Policy & Rebuild Slots", type="primary", use_container_width=True):
                updated_rows = [{"parameter": REVERSE_POLICY_LABELS.get(r["Policy Setting"], r["Policy Setting"]), "value": r["Configured Value"]} for _, r in ed_pol.iterrows()]
                pd.DataFrame(updated_rows).to_csv(DATA_DIR / "policy.csv", index=False)
                rebuild_window_and_availability(str(DATA_DIR))
                st.success("Policy saved & slots rebuilt. Click Run 3-Stage Optimizer in the left rail.")

        with p_right:
            st.markdown("#### Calendar & Classroom Overrides")
            with st.expander("Calendar & Holiday Overrides", expanded=True):
                days_df = pd.read_csv(DATA_DIR / "exam_days.csv")
                days_disp = days_df.rename(columns={"date": "Calendar Date", "is_exam_day": "Working Day (1=Yes, 0=Holiday)"})
                ed_days = st.data_editor(days_disp, disabled=["Calendar Date"], use_container_width=True, hide_index=True, key="ed_days")
                if st.button("Save Calendar Changes", use_container_width=True):
                    ed_days.rename(columns={"Calendar Date": "date", "Working Day (1=Yes, 0=Holiday)": "is_exam_day"}).to_csv(DATA_DIR / "exam_days.csv", index=False)
                    rebuild_window_and_availability(str(DATA_DIR))
                    st.success("Calendar updated.")

            with st.expander("Classroom Capacities & Floors"):
                rm_df = pd.read_csv(DATA_DIR / "rooms.csv")
                rm_disp = rm_df.rename(columns={
                    "room_id": "Room", "building": "Building", "floor": "Floor",
                    "exam_capacity": "Capacity", "rows": "Rows", "columns": "Cols",
                    "accessible": "Accessible", "room_type": "Type", "required_tas": "TAs",
                })
                ed_rm = st.data_editor(rm_disp, num_rows="dynamic", use_container_width=True, hide_index=True, key="ed_rm")
                if st.button("Save Classroom Changes", use_container_width=True):
                    ed_rm.rename(columns={
                        "Room": "room_id", "Building": "building", "Floor": "floor",
                        "Capacity": "exam_capacity", "Rows": "rows", "Cols": "columns",
                        "Accessible": "accessible", "Type": "room_type", "TAs": "required_tas",
                    }).to_csv(DATA_DIR / "rooms.csv", index=False)
                    rebuild_window_and_availability(str(DATA_DIR))
                    st.success("Classrooms updated.")

    with em_tab3:
        if has_outputs:
            st.json(json.loads((OUT_DIR / "validation_report.json").read_text()))
        else:
            st.info("Run the optimizer first to generate a validation report.")


# ==============================================================================
# ADMIN PAGE 6: EXPORTS & DATA STUDIO (DEDICATED CLEAN HUB)
# ==============================================================================
else:
    st.markdown("""
    <div class="page-hero">
        <div>
            <div class="hero-kicker"><b>WORKSPACE 05</b> • PUBLISHING & DATA MANAGEMENT</div>
            <div class="hero-title">Exports & <span>Data Studio</span></div>
            <div class="hero-sub">Download print-ready branded PDFs and Excel workbooks, upload new datasets, or customize your institute crest.</div>
        </div>
        <div class="status-chip"><span class="beacon-dot"></span> BRANDED PDF ENGINE</div>
    </div>
    """, unsafe_allow_html=True)

    ex_tab1, ex_tab2, ex_tab3 = st.tabs(["PDF & Excel Export Center", "Dataset Upload & Reset", "Institute Branding"])

    with ex_tab1:
        if not has_outputs:
            st.info("Run the 3-Stage Optimizer first to unlock PDF and Excel exports.")
        else:
            with st.container(border=True):
                e1, e2 = st.columns([2, 1], gap="large")
                with e1:
                    st.markdown("#### Complete Multi-Sheet Excel Workbook")
                    st.caption("Includes formatted Timetable, Room Occupancy, Seating Plan, Duty Roster, and Validation Summary.")
                with e2:
                    st.download_button(
                        "Export Excel Workbook (.xlsx)",
                        data=build_clean_excel_workbook(str(DATA_DIR), str(OUT_DIR)),
                        file_name="ExamSync_Schedule.xlsx",
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        type="primary",
                        use_container_width=True,
                    )

            st.markdown("#### Print-Ready Branded PDF Plans")
            st.caption("Your active institute logo is permanently embedded on every generated PDF.")
            st.markdown("<div class='spacer-sm'></div>", unsafe_allow_html=True)

            p1, p2 = st.columns(2, gap="large")
            with p1:
                with st.container(border=True):
                    st.markdown("##### 1. Student Seating Plan (Notice Board)")
                    st.caption("Landscape room-by-room bench layouts with branch colors and PwD markers.")
                    st.download_button(
                        "Download Seating Plan PDF",
                        data=build_seating_plan_pdf(str(DATA_DIR), str(OUT_DIR), slot_filter="ALL"),
                        file_name="ExamSync_Student_Seating_Plan.pdf",
                        mime="application/pdf",
                        use_container_width=True,
                    )

                with st.container(border=True):
                    st.markdown("##### 2. Master Faculty & TA Duty Roster")
                    st.caption("1 slot per page, sorted into 3 clean columns: TA, PROF, and ASST PROF.")
                    st.download_button(
                        "Download Master Duty Roster PDF",
                        data=build_duty_roster_pdf(str(DATA_DIR), str(OUT_DIR), slot_filter="ALL"),
                        file_name="ExamSync_Faculty_Invigilator_Plan.pdf",
                        mime="application/pdf",
                        use_container_width=True,
                    )

                with st.container(border=True):
                    st.markdown("##### 3. Individual Invigilator Duty Chart")
                    pers_sb = pd.read_csv(DATA_DIR / "personnel.csv").sort_values("person_id")
                    pers_opts = [f"{r.person_id} — {r.designation} ({r.department})" for r in pers_sb.itertuples()]
                    chosen_pers_id = st.selectbox("Select Invigilator / TA", pers_opts, key="exp_indiv_pers").split(" — ")[0]
                    st.download_button(
                        f"Download Duty Chart ({chosen_pers_id})",
                        data=build_individual_invigilator_pdf(str(DATA_DIR), str(OUT_DIR), person_id=chosen_pers_id),
                        file_name=f"ExamSync_Duty_Chart_{chosen_pers_id}.pdf",
                        mime="application/pdf",
                        use_container_width=True,
                    )

            with p2:
                with st.container(border=True):
                    st.markdown("##### 4. Room-Wise Attendance Sheets (Branch-Wise)")
                    st.caption("Registration numbers grouped by branch with Answer Booklet & Signature columns.")
                    slots_for_att = pd.read_csv(DATA_DIR / "slots.csv")["slot_id"].astype(str).tolist()
                    att_slot = st.selectbox("Session Scope", ["All Sessions"] + slots_for_att, key="exp_att_slot")
                    sel_att_slot = "ALL" if att_slot == "All Sessions" else att_slot
                    st.download_button(
                        "Download Attendance Sheets PDF",
                        data=build_room_attendance_sheet_pdf(str(DATA_DIR), str(OUT_DIR), slot_filter=sel_att_slot, room_filter="ALL"),
                        file_name=f"ExamSync_Attendance_Sheets_{sel_att_slot}.pdf",
                        mime="application/pdf",
                        use_container_width=True,
                    )

                with st.container(border=True):
                    st.markdown("##### 5. Department & Year-Wise Exam Schedule")
                    st.caption("1 department per page, grouped cleanly by Academic Year.")
                    tt_for_dept = pd.read_csv(OUT_DIR / "daywise_course_timetable.csv")
                    dept_choice = st.selectbox(
                        "Department Scope",
                        ["All Departments (1 Dept / Page)"] + sorted(tt_for_dept["department"].unique()),
                        key="exp_dept_scope",
                    )
                    selected_dept = "ALL" if dept_choice.startswith("All") else dept_choice
                    st.download_button(
                        "Download Dept & Year-Wise PDF",
                        data=build_department_yearwise_schedule_pdf(str(DATA_DIR), str(OUT_DIR), dept_filter=selected_dept),
                        file_name=f"ExamSync_Department_Schedule_{selected_dept}.pdf",
                        mime="application/pdf",
                        use_container_width=True,
                    )

    with ex_tab2:
        u1, u2 = st.columns([1.4, 1], gap="large")
        with u1:
            with st.container(border=True):
                st.markdown("#### Upload New CSV or ZIP Dataset")
                st.caption("Drop individual CSV files or a single ZIP archive—then run the optimizer.")
                uploaded = st.file_uploader("Upload CSVs or ZIP", type=["csv", "zip"], accept_multiple_files=True)
                if uploaded:
                    for f in uploaded:
                        if f.name.endswith(".zip"):
                            with zipfile.ZipFile(io.BytesIO(f.read())) as zf:
                                for m in zf.namelist():
                                    if m.endswith(".csv") and not m.startswith("__MACOSX"):
                                        (DATA_DIR / Path(m).name).write_bytes(zf.read(m))
                        else:
                            (DATA_DIR / f.name).write_bytes(f.read())
                    st.success("Dataset loaded into `data/`. Click Run 3-Stage Optimizer to solve.")
        with u2:
            with st.container(border=True):
                st.markdown("#### Restore Clean Baseline")
                st.caption("Undo all disruptions, uploads, or policy edits in one click.")
                if BACKUP_DIR.exists():
                    if st.button("Reset Clean Dataset & Re-Solve", type="primary", use_container_width=True):
                        for csv_file in BACKUP_DIR.glob("*.csv"):
                            shutil.copy2(csv_file, DATA_DIR / csv_file.name)
                        st.session_state["last_result"] = solve_examsync(str(DATA_DIR), str(OUT_DIR))
                        st.session_state.pop("schedule_diff", None)
                        st.session_state.pop("pending_snapshot", None)
                        st.session_state.pop("pending_trigger", None)
                        st.toast("Clean baseline restored", icon="⚡")
                        st.rerun()

    with ex_tab3:
        b1, b2 = st.columns([1.4, 1], gap="large")
        with b1:
            with st.container(border=True):
                st.markdown("#### Upload Institute Logo")
                st.caption("Immediately updates the intro screen, login portal, QR portal, and all generated PDFs.")
                uploaded_logo = st.file_uploader("Upload PNG or JPG Crest", type=["png", "jpg", "jpeg"], key="institute_logo_uploader")
                if uploaded_logo is not None:
                    raw_bytes = uploaded_logo.getvalue()
                    logo_hash = hashlib.md5(raw_bytes).hexdigest()
                    if st.session_state.get("last_logo_hash") != logo_hash:
                        PILImage.open(io.BytesIO(raw_bytes)).convert("RGBA").save(CUSTOM_LOGO_PATH, format="PNG")
                        st.session_state["last_logo_hash"] = logo_hash
                        st.toast("Institute logo updated!", icon="🏛️")
                        st.rerun()
                    st.success("Custom institute logo is active.")
                if CUSTOM_LOGO_PATH.exists():
                    if st.button("Reset Default MNNIT Logo", use_container_width=True):
                        CUSTOM_LOGO_PATH.unlink(missing_ok=True)
                        st.session_state.pop("last_logo_hash", None)
                        st.toast("Default logo restored", icon="⚡")
                        st.rerun()
        with b2:
            st.markdown(
                f"<div class='glass-panel' style='text-align:center;'>"
                f"<div style='font-family:JetBrains Mono,monospace; font-size:11px; color:#A1A1AA; margin-bottom:14px;'>ACTIVE INSTITUTE CREST</div>"
                f"{get_mnnit_logo_html(124)}</div>",
                unsafe_allow_html=True,
            )