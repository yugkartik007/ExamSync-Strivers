from __future__ import annotations
import streamlit as st


def inject_liquid_glass_theme() -> None:
    """Injects a heavy machined Obsidian & Liquid Glass design system across every page, card, and widget."""
    st.markdown("""
    <style>
        /* =====================================================================
           HEAVY MACHINED OBSIDIAN & LIQUID GLASS SYSTEM (ZERO PURPLE)
           ===================================================================== */
        :root {
            --lg-fill: linear-gradient(
                145deg,
                rgba(24, 29, 42, 0.72) 0%,
                rgba(11, 14, 21, 0.86) 55%,
                rgba(16, 21, 32, 0.80) 100%
            );
            --lg-fill-hover: linear-gradient(
                145deg,
                rgba(30, 38, 54, 0.82) 0%,
                rgba(13, 17, 26, 0.90) 55%,
                rgba(210, 255, 0, 0.07) 100%
            );
            --lg-border: rgba(255, 255, 255, 0.13);
            --lg-border-top: rgba(255, 255, 255, 0.30);
            --lg-shadow:
                inset 0 1px 0 rgba(255, 255, 255, 0.22),
                inset 0 -1px 0 rgba(0, 0, 0, 0.55),
                0 26px 56px -24px rgba(0, 0, 0, 0.96);
            --lg-blur: blur(26px) saturate(185%);
        }

        /* Custom sleek obsidian scrollbars */
        ::-webkit-scrollbar { width: 8px; height: 8px; }
        ::-webkit-scrollbar-track { background: #050609; }
        ::-webkit-scrollbar-thumb {
            background: linear-gradient(180deg, rgba(210, 255, 0, 0.35), rgba(56, 189, 248, 0.35));
            border-radius: 999px;
            border: 2px solid #050609;
        }
        ::-webkit-scrollbar-thumb:hover {
            background: linear-gradient(180deg, #D2FF00, #38BDF8);
        }

        /* Deep obsidian studio mesh (Acid-Lime + Sky-Cyan + Emerald-Teal only — zero purple) */
        [data-testid="stAppViewContainer"] {
            background-color: #050609 !important;
            background-image:
                radial-gradient(ellipse 64% 44% at 14% 0%, rgba(210, 255, 0, 0.095), transparent 62%),
                radial-gradient(ellipse 56% 44% at 88% 10%, rgba(56, 189, 248, 0.095), transparent 60%),
                radial-gradient(ellipse 58% 48% at 52% 104%, rgba(16, 185, 129, 0.085), transparent 65%),
                linear-gradient(rgba(255, 255, 255, 0.022) 1px, transparent 1px),
                linear-gradient(90deg, rgba(255, 255, 255, 0.022) 1px, transparent 1px) !important;
            background-size: 100% 100%, 100% 100%, 100% 100%, 44px 44px, 44px 44px !important;
        }

        /* Heavy Machined Left Sidebar Rail */
        [data-testid="stSidebar"] {
            background: linear-gradient(
                180deg,
                rgba(14, 18, 27, 0.86) 0%,
                rgba(7, 9, 14, 0.94) 100%
            ) !important;
            backdrop-filter: blur(32px) saturate(190%) !important;
            -webkit-backdrop-filter: blur(32px) saturate(190%) !important;
            border-right: 1px solid rgba(255, 255, 255, 0.14) !important;
            box-shadow:
                inset -1px 0 0 rgba(255, 255, 255, 0.08),
                20px 0 54px -18px rgba(0, 0, 0, 0.92) !important;
        }
        [data-testid="stSidebar"] .stButton > button[kind="primary"] {
            box-shadow:
                inset 0 1px 1px rgba(255, 255, 255, 0.7),
                0 10px 26px -8px rgba(210, 255, 0, 0.55) !important;
        }

        /* Core Heavy Elevated Glass Cards with Specular Cursor Glare */
        .page-hero,
        .artist-hero,
        .hub-card,
        .glass-panel,
        .session-header-card,
        .bento-card,
        .qr-card,
        .contrib-card,
        .dept-bar,
        .marquee-wrap,
        .auth-hint-box,
        [data-testid="stVerticalBlockBorderWrapper"] {
            position: relative !important;
            background: var(--lg-fill) !important;
            backdrop-filter: var(--lg-blur) !important;
            -webkit-backdrop-filter: var(--lg-blur) !important;
            border: 1px solid var(--lg-border) !important;
            border-top: 1px solid var(--lg-border-top) !important;
            box-shadow: var(--lg-shadow) !important;
            will-change: transform;
        }

        .hub-card::after,
        .bento-card::after,
        .contrib-card::after {
            content: "";
            position: absolute;
            inset: 0;
            border-radius: inherit;
            pointer-events: none;
            opacity: 0;
            background: radial-gradient(
                380px circle at var(--gx, 50%) var(--gy, 20%),
                rgba(255, 255, 255, 0.11),
                rgba(210, 255, 0, 0.06) 35%,
                transparent 70%
            );
            transition: opacity 0.25s ease;
        }
        .hub-card:hover::after,
        .bento-card:hover::after,
        .contrib-card:hover::after {
            opacity: 1;
        }

        .hub-card:hover,
        .bento-card:hover,
        .contrib-card:hover,
        [data-testid="stVerticalBlockBorderWrapper"]:hover {
            background: var(--lg-fill-hover) !important;
            border-color: rgba(210, 255, 0, 0.45) !important;
            border-top-color: rgba(255, 255, 255, 0.46) !important;
            box-shadow:
                inset 0 1px 0 rgba(255, 255, 255, 0.34),
                0 30px 60px -22px rgba(0, 0, 0, 0.96),
                0 0 34px -12px rgba(210, 255, 0, 0.28) !important;
        }

        /* Heavy Page Hero Architectural Frame + Animated Laser Accent Line */
        .page-hero {
            overflow: hidden !important;
            border-radius: 24px !important;
            padding: 28px 34px !important;
        }
        .page-hero::before {
            content: "";
            position: absolute;
            top: -75px;
            right: 7%;
            width: 260px;
            height: 260px;
            border-radius: 50%;
            background: radial-gradient(circle, rgba(210, 255, 0, 0.14) 0%, rgba(56, 189, 248, 0.06) 45%, transparent 72%);
            filter: blur(18px);
            pointer-events: none;
        }
        .page-hero::after {
            content: "";
            position: absolute;
            bottom: 0;
            left: 24px;
            right: 24px;
            height: 1.5px;
            background: linear-gradient(90deg, transparent, rgba(210, 255, 0, 0.55), rgba(56, 189, 248, 0.45), transparent);
            pointer-events: none;
        }

        /* Front Page Overrides Preserved */
        .fp-inst-lockup {
            padding: 0 !important;
            border-radius: 0 !important;
            background: transparent !important;
            backdrop-filter: none !important;
            -webkit-backdrop-filter: none !important;
            border: none !important;
            box-shadow: none !important;
        }

        /* Status Chips & Role Pills */
        .status-chip,
        .role-pill {
            background: linear-gradient(135deg, rgba(255, 255, 255, 0.10), rgba(255, 255, 255, 0.03)) !important;
            backdrop-filter: blur(20px) saturate(180%) !important;
            -webkit-backdrop-filter: blur(20px) saturate(180%) !important;
            border: 1px solid rgba(255, 255, 255, 0.18) !important;
            border-top: 1px solid rgba(255, 255, 255, 0.34) !important;
            box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.22), 0 10px 24px -14px rgba(0, 0, 0, 0.9) !important;
        }

        /* Machined Secondary & Download Buttons */
        .stButton > button[kind="secondary"],
        .stDownloadButton > button {
            background: linear-gradient(
                145deg,
                rgba(255, 255, 255, 0.095) 0%,
                rgba(255, 255, 255, 0.025) 100%
            ) !important;
            backdrop-filter: blur(20px) saturate(180%) !important;
            -webkit-backdrop-filter: blur(20px) saturate(180%) !important;
            border: 1px solid rgba(255, 255, 255, 0.15) !important;
            border-top: 1px solid rgba(255, 255, 255, 0.32) !important;
            box-shadow:
                inset 0 1px 0 rgba(255, 255, 255, 0.22),
                0 12px 28px -14px rgba(0, 0, 0, 0.9) !important;
        }
        .stButton > button[kind="secondary"]:hover,
        .stDownloadButton > button:hover {
            background: linear-gradient(
                145deg,
                rgba(255, 255, 255, 0.15) 0%,
                rgba(210, 255, 0, 0.09) 100%
            ) !important;
            border-color: rgba(210, 255, 0, 0.55) !important;
            border-top-color: rgba(255, 255, 255, 0.48) !important;
            box-shadow:
                inset 0 1px 0 rgba(255, 255, 255, 0.35),
                0 16px 32px -12px rgba(210, 255, 0, 0.32) !important;
        }

        /* Primary CTA Heavy Luminous Bevel */
        .stButton > button[kind="primary"],
        [data-testid="stFormSubmitButton"] > button[kind="primary"] {
            box-shadow:
                inset 0 1px 1px rgba(255, 255, 255, 0.72),
                inset 0 -2px 5px rgba(0, 0, 0, 0.25),
                0 16px 38px -8px rgba(210, 255, 0, 0.58) !important;
        }

        /* Heavy Segmented Tabs & Radios */
        .stTabs [data-baseweb="tab-list"],
        div[role="radiogroup"] {
            background: linear-gradient(145deg, rgba(20, 25, 36, 0.85), rgba(10, 12, 18, 0.92)) !important;
            backdrop-filter: blur(22px) saturate(185%) !important;
            -webkit-backdrop-filter: blur(22px) saturate(185%) !important;
            border: 1px solid rgba(255, 255, 255, 0.14) !important;
            border-top: 1px solid rgba(255, 255, 255, 0.28) !important;
            box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.18), 0 16px 32px -18px rgba(0, 0, 0, 0.92) !important;
        }
        .stTabs [aria-selected="true"],
        div[role="radiogroup"] label:has(input:checked) {
            background: linear-gradient(135deg, rgba(210, 255, 0, 0.18), rgba(56, 189, 248, 0.10)) !important;
            border: 1px solid rgba(210, 255, 0, 0.42) !important;
            box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.30), 0 8px 20px rgba(0, 0, 0, 0.55) !important;
        }

        /* Heavy Inputs, Selectboxes, Expanders & DataFrames */
        [data-baseweb="select"] > div,
        [data-baseweb="input"] > div,
        [data-baseweb="base-input"],
        [data-testid="stExpander"],
        [data-testid="stDataFrame"],
        [data-testid="stFileUploaderDropzone"] {
            background: linear-gradient(145deg, rgba(22, 27, 38, 0.62), rgba(10, 12, 18, 0.78)) !important;
            backdrop-filter: blur(20px) saturate(175%) !important;
            -webkit-backdrop-filter: blur(20px) saturate(175%) !important;
            border: 1px solid rgba(255, 255, 255, 0.14) !important;
            border-top: 1px solid rgba(255, 255, 255, 0.26) !important;
            border-radius: 15px !important;
            box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.14), 0 14px 32px -20px rgba(0, 0, 0, 0.9) !important;
        }
        [data-baseweb="select"] > div:hover,
        [data-baseweb="input"] > div:hover,
        [data-testid="stExpander"]:hover {
            border-color: rgba(210, 255, 0, 0.44) !important;
        }

        [data-testid="stAlert"] {
            backdrop-filter: blur(20px) saturate(180%) !important;
            -webkit-backdrop-filter: blur(20px) saturate(180%) !important;
            border-radius: 16px !important;
            border-top: 1px solid rgba(255, 255, 255, 0.24) !important;
            box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.16), 0 16px 34px -18px rgba(0, 0, 0, 0.85) !important;
        }

        [data-testid="stHeaderActionElements"],
        a.header-anchor { display: none !important; }

        /* Compact Interactive Branch Key Dock */
        .dept-dock {
            display: inline-flex;
            align-items: center;
            flex-wrap: wrap;
            gap: 10px;
            width: fit-content;
            max-width: 100%;
            padding: 8px 14px 8px 16px;
            margin-bottom: 18px;
            border-radius: 999px;
            background: linear-gradient(135deg, rgba(22, 27, 38, 0.84), rgba(10, 12, 18, 0.92));
            backdrop-filter: blur(22px) saturate(185%);
            -webkit-backdrop-filter: blur(22px) saturate(185%);
            border: 1px solid rgba(255, 255, 255, 0.14);
            border-top: 1px solid rgba(255, 255, 255, 0.28);
            box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.18), 0 14px 30px -16px rgba(0, 0, 0, 0.9);
        }
        .dept-dock-label {
            font-family: 'JetBrains Mono', monospace;
            font-size: 9.5px;
            font-weight: 700;
            letter-spacing: 0.16em;
            color: #A1A1AA;
            padding-right: 6px;
            border-right: 1px solid rgba(255, 255, 255, 0.12);
        }
        .dept-dock-pills { display: inline-flex; flex-wrap: wrap; gap: 6px; }
        .dept-pill {
            display: inline-flex;
            align-items: center;
            gap: 5px;
            padding: 3.5px 10px;
            border-radius: 999px;
            font-family: 'JetBrains Mono', monospace;
            font-size: 10.5px;
            font-weight: 700;
            color: var(--dp-fg);
            background: var(--dp-bg);
            border: 1px solid var(--dp-bd);
            cursor: default;
            transition: transform 0.2s cubic-bezier(0.16, 1, 0.3, 1), box-shadow 0.2s ease, filter 0.2s ease;
        }
        .dept-pill:hover {
            transform: translateY(-2px) scale(1.08);
            box-shadow: 0 6px 18px -4px var(--dp-bd);
            filter: brightness(1.18);
        }
        .dept-dot {
            width: 5.5px; height: 5.5px; border-radius: 50%;
            background: var(--dp-bd); box-shadow: 0 0 6px var(--dp-bd);
        }

        .session-header-card {
            border-radius: 18px !important;
            padding: 16px 20px !important;
            margin-bottom: 12px !important;
        }
        .course-tile {
            display: flex !important;
            align-items: center !important;
            justify-content: space-between !important;
            gap: 14px !important;
            padding: 12px 16px !important;
            margin-bottom: 8px !important;
            border-radius: 14px !important;
            backdrop-filter: blur(18px) saturate(175%) !important;
            -webkit-backdrop-filter: blur(18px) saturate(175%) !important;
            border-top: 1px solid rgba(255, 255, 255, 0.22) !important;
            box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.14), 0 10px 24px -14px rgba(0, 0, 0, 0.88) !important;
            transition: transform 0.2s cubic-bezier(0.16, 1, 0.3, 1), box-shadow 0.2s ease !important;
        }
        .course-tile:hover {
            transform: translateX(5px) !important;
            box-shadow: 0 14px 30px -12px rgba(0, 0, 0, 0.92), 0 0 0 1px rgba(210, 255, 0, 0.35) !important;
        }
    </style>
    """, unsafe_allow_html=True)
