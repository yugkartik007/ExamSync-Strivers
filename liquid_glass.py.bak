from __future__ import annotations
import streamlit as st


def inject_liquid_glass_theme() -> None:
    """Injects an Apple-inspired Liquid Glass design system across every page, card, and widget."""
    st.markdown("""
    <style>
        /* =====================================================================
           GLOBAL LIQUID GLASS DESIGN SYSTEM (ALL PAGES & WORKSPACES)
           ===================================================================== */
        :root {
            --lg-fill: linear-gradient(
                135deg,
                rgba(255, 255, 255, 0.085) 0%,
                rgba(255, 255, 255, 0.025) 52%,
                rgba(255, 255, 255, 0.055) 100%
            );
            --lg-fill-hover: linear-gradient(
                135deg,
                rgba(255, 255, 255, 0.125) 0%,
                rgba(255, 255, 255, 0.045) 52%,
                rgba(210, 255, 0, 0.06) 100%
            );
            --lg-border: rgba(255, 255, 255, 0.13);
            --lg-border-top: rgba(255, 255, 255, 0.30);
            --lg-shadow:
                inset 0 1px 0 rgba(255, 255, 255, 0.24),
                inset 0 -1px 0 rgba(0, 0, 0, 0.38),
                0 22px 48px -22px rgba(0, 0, 0, 0.88);
            --lg-blur: blur(26px) saturate(185%);
        }

        /* Ambient color mesh behind glass surfaces so refraction is visible everywhere */
        [data-testid="stAppViewContainer"] {
            background-color: #050609 !important;
            background-image:
                radial-gradient(ellipse 65% 48% at 14% 0%, rgba(210, 255, 0, 0.11), transparent 62%),
                radial-gradient(ellipse 55% 46% at 88% 12%, rgba(56, 189, 248, 0.10), transparent 60%),
                radial-gradient(ellipse 58% 48% at 52% 102%, rgba(139, 92, 246, 0.09), transparent 65%),
                radial-gradient(rgba(255, 255, 255, 0.04) 1px, transparent 1px) !important;
            background-size: 100% 100%, 100% 100%, 100% 100%, 28px 28px !important;
        }

        /* Liquid Glass Sidebar Rail */
        [data-testid="stSidebar"] {
            background: linear-gradient(
                180deg,
                rgba(18, 21, 30, 0.62) 0%,
                rgba(10, 12, 18, 0.72) 100%
            ) !important;
            backdrop-filter: blur(32px) saturate(190%) !important;
            -webkit-backdrop-filter: blur(32px) saturate(190%) !important;
            border-right: 1px solid rgba(255, 255, 255, 0.14) !important;
            box-shadow: inset -1px 0 0 rgba(255, 255, 255, 0.08), 16px 0 44px -18px rgba(0, 0, 0, 0.8) !important;
        }

        /* Core Cards, Heroes, Containers & Contributors */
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
            background: var(--lg-fill) !important;
            backdrop-filter: var(--lg-blur) !important;
            -webkit-backdrop-filter: var(--lg-blur) !important;
            border: 1px solid var(--lg-border) !important;
            border-top: 1px solid var(--lg-border-top) !important;
            box-shadow: var(--lg-shadow) !important;
        }

        .hub-card:hover,
        .bento-card:hover,
        .contrib-card:hover,
        [data-testid="stVerticalBlockBorderWrapper"]:hover {
            background: var(--lg-fill-hover) !important;
            border-color: rgba(210, 255, 0, 0.42) !important;
            border-top-color: rgba(255, 255, 255, 0.42) !important;
            box-shadow:
                inset 0 1px 0 rgba(255, 255, 255, 0.32),
                0 26px 54px -22px rgba(0, 0, 0, 0.92),
                0 0 28px -12px rgba(210, 255, 0, 0.25) !important;
        }

        /* Front Page Liquid Glass Refraction (over the 3D GLSL sculpture) */
        .fp-inst-lockup {
            padding: 0 !important;
            border-radius: 0 !important;
            background: transparent !important;
            backdrop-filter: none !important;
            -webkit-backdrop-filter: none !important;
            border: none !important;
            box-shadow: none !important;
        }
        .fp-creator-card {
            background: linear-gradient(
                140deg,
                rgba(255, 255, 255, 0.10) 0%,
                rgba(255, 255, 255, 0.03) 55%,
                rgba(255, 255, 255, 0.06) 100%
            ) !important;
            backdrop-filter: blur(28px) saturate(200%) !important;
            -webkit-backdrop-filter: blur(28px) saturate(200%) !important;
            border: 1px solid rgba(255, 255, 255, 0.16) !important;
            border-top: 1px solid rgba(255, 255, 255, 0.34) !important;
            box-shadow:
                inset 0 1px 0 rgba(255, 255, 255, 0.26),
                0 22px 46px -22px rgba(0, 0, 0, 0.92) !important;
        }
        .fp-index-tag {
            padding: 7px 16px !important;
            border-radius: 999px !important;
            background: rgba(255, 255, 255, 0.055) !important;
            backdrop-filter: blur(22px) saturate(185%) !important;
            -webkit-backdrop-filter: blur(22px) saturate(185%) !important;
            border: 1px solid rgba(255, 255, 255, 0.14) !important;
            border-top: 1px solid rgba(255, 255, 255, 0.28) !important;
            box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.2) !important;
        }

        /* Liquid Glass Status Chips & Role Pills */
        .status-chip,
        .role-pill {
            background: linear-gradient(135deg, rgba(255, 255, 255, 0.10), rgba(255, 255, 255, 0.03)) !important;
            backdrop-filter: blur(20px) saturate(180%) !important;
            -webkit-backdrop-filter: blur(20px) saturate(180%) !important;
            border: 1px solid rgba(255, 255, 255, 0.18) !important;
            border-top: 1px solid rgba(255, 255, 255, 0.34) !important;
            box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.22) !important;
        }

        /* Liquid Glass Buttons (Secondary & Download) */
        .stButton > button[kind="secondary"],
        .stDownloadButton > button {
            background: linear-gradient(
                135deg,
                rgba(255, 255, 255, 0.09) 0%,
                rgba(255, 255, 255, 0.03) 100%
            ) !important;
            backdrop-filter: blur(20px) saturate(180%) !important;
            -webkit-backdrop-filter: blur(20px) saturate(180%) !important;
            border: 1px solid rgba(255, 255, 255, 0.15) !important;
            border-top: 1px solid rgba(255, 255, 255, 0.30) !important;
            box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.20), 0 10px 24px -14px rgba(0, 0, 0, 0.8) !important;
        }
        .stButton > button[kind="secondary"]:hover,
        .stDownloadButton > button:hover {
            background: linear-gradient(
                135deg,
                rgba(255, 255, 255, 0.15) 0%,
                rgba(210, 255, 0, 0.08) 100%
            ) !important;
            border-color: rgba(210, 255, 0, 0.50) !important;
            border-top-color: rgba(255, 255, 255, 0.45) !important;
            box-shadow:
                inset 0 1px 0 rgba(255, 255, 255, 0.32),
                0 14px 30px -12px rgba(210, 255, 0, 0.28) !important;
        }

        /* Primary CTA Luminous Glass Bevel */
        .stButton > button[kind="primary"],
        [data-testid="stFormSubmitButton"] > button[kind="primary"] {
            box-shadow:
                inset 0 1px 1px rgba(255, 255, 255, 0.65),
                inset 0 -2px 4px rgba(0, 0, 0, 0.20),
                0 14px 34px -8px rgba(210, 255, 0, 0.55) !important;
        }

        /* Liquid Glass Tabs & Segmented Radio Controls */
        .stTabs [data-baseweb="tab-list"],
        div[role="radiogroup"] {
            background: linear-gradient(135deg, rgba(255, 255, 255, 0.08), rgba(255, 255, 255, 0.025)) !important;
            backdrop-filter: blur(22px) saturate(185%) !important;
            -webkit-backdrop-filter: blur(22px) saturate(185%) !important;
            border: 1px solid rgba(255, 255, 255, 0.14) !important;
            border-top: 1px solid rgba(255, 255, 255, 0.28) !important;
            box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.18), 0 12px 28px -16px rgba(0, 0, 0, 0.85) !important;
        }
        .stTabs [aria-selected="true"],
        div[role="radiogroup"] label:has(input:checked) {
            background: linear-gradient(135deg, rgba(255, 255, 255, 0.16), rgba(210, 255, 0, 0.10)) !important;
            border: 1px solid rgba(255, 255, 255, 0.22) !important;
            box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.30), 0 6px 18px rgba(0, 0, 0, 0.45) !important;
        }

        /* Liquid Glass Inputs, Selectboxes, Expanders & Tables */
        [data-baseweb="select"] > div,
        [data-baseweb="input"] > div,
        [data-baseweb="base-input"],
        [data-testid="stExpander"],
        [data-testid="stDataFrame"],
        [data-testid="stFileUploaderDropzone"] {
            background: rgba(255, 255, 255, 0.045) !important;
            backdrop-filter: blur(18px) saturate(175%) !important;
            -webkit-backdrop-filter: blur(18px) saturate(175%) !important;
            border: 1px solid rgba(255, 255, 255, 0.13) !important;
            border-top: 1px solid rgba(255, 255, 255, 0.24) !important;
            border-radius: 14px !important;
            box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.14) !important;
        }
        [data-baseweb="select"] > div:hover,
        [data-baseweb="input"] > div:hover,
        [data-testid="stExpander"]:hover {
            border-color: rgba(210, 255, 0, 0.38) !important;
        }

        /* Frosted Alert Banners */
        [data-testid="stAlert"] {
            backdrop-filter: blur(20px) saturate(180%) !important;
            -webkit-backdrop-filter: blur(20px) saturate(180%) !important;
            border-radius: 16px !important;
            border-top: 1px solid rgba(255, 255, 255, 0.24) !important;
            box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.16), 0 16px 34px -18px rgba(0, 0, 0, 0.85) !important;
        }

        /* Hide Streamlit heading anchor link icons globally */
        [data-testid="stHeaderActionElements"],
        a.header-anchor {
            display: none !important;
        }

        /* Compact, Interactive Liquid Glass Branch Key Dock */
        .dept-dock {
            display: inline-flex;
            align-items: center;
            flex-wrap: wrap;
            gap: 10px;
            width: fit-content;
            max-width: 100%;
            padding: 7px 12px 7px 14px;
            margin-bottom: 18px;
            border-radius: 999px;
            background: linear-gradient(135deg, rgba(255, 255, 255, 0.085), rgba(255, 255, 255, 0.025));
            backdrop-filter: blur(22px) saturate(185%);
            -webkit-backdrop-filter: blur(22px) saturate(185%);
            border: 1px solid rgba(255, 255, 255, 0.14);
            border-top: 1px solid rgba(255, 255, 255, 0.28);
            box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.18), 0 12px 28px -16px rgba(0, 0, 0, 0.85);
        }
        .dept-dock-label {
            font-family: 'JetBrains Mono', monospace;
            font-size: 9.5px;
            font-weight: 700;
            letter-spacing: 0.16em;
            color: #A1A1AA;
            padding-right: 4px;
            border-right: 1px solid rgba(255, 255, 255, 0.12);
        }
        .dept-dock-pills {
            display: inline-flex;
            flex-wrap: wrap;
            gap: 6px;
        }
        .dept-pill {
            display: inline-flex;
            align-items: center;
            gap: 5px;
            padding: 3px 10px;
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
            box-shadow: 0 6px 16px -4px var(--dp-bd);
            filter: brightness(1.18);
        }
        .dept-dot {
            width: 5.5px;
            height: 5.5px;
            border-radius: 50%;
            background: var(--dp-bd);
            box-shadow: 0 0 6px var(--dp-bd);
        }

        /* Cohesive Liquid Glass Polish for Workspace Heroes & Data Tables */
        .page-hero {
            position: relative !important;
            overflow: hidden !important;
            border-radius: 24px !important;
            padding: 26px 32px !important;
        }
        .page-hero::before {
            content: "";
            position: absolute;
            top: -70px;
            right: 8%;
            width: 240px;
            height: 240px;
            border-radius: 50%;
            background: radial-gradient(circle, rgba(210, 255, 0, 0.12) 0%, transparent 70%);
            filter: blur(18px);
            pointer-events: none;
        }
        /* Minimalist Liquid Glass Session Cards & Course Rows */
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
            padding: 11px 16px !important;
            margin-bottom: 7px !important;
            border-radius: 13px !important;
            background: linear-gradient(
                135deg,
                rgba(255, 255, 255, 0.055) 0%,
                rgba(255, 255, 255, 0.020) 100%
            ) !important;
            backdrop-filter: blur(18px) saturate(175%) !important;
            -webkit-backdrop-filter: blur(18px) saturate(175%) !important;
            border: 1px solid rgba(255, 255, 255, 0.09) !important;
            border-top: 1px solid rgba(255, 255, 255, 0.20) !important;
            box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.12), 0 8px 20px -14px rgba(0, 0, 0, 0.85) !important;
            transition: transform 0.2s cubic-bezier(0.16, 1, 0.3, 1), border-color 0.2s ease, background 0.2s ease !important;
        }
        .course-tile:hover {
            transform: translateX(3px) !important;
            background: linear-gradient(
                135deg,
                rgba(255, 255, 255, 0.095) 0%,
                rgba(255, 255, 255, 0.035) 100%
            ) !important;
            border-color: rgba(255, 255, 255, 0.22) !important;
        }
        .ct-left {
            display: flex;
            align-items: center;
            gap: 11px;
            min-width: 0;
        }
        .ct-accent-bar {
            width: 3px;
            height: 28px;
            border-radius: 999px;
            flex-shrink: 0;
        }
        .ct-code {
            font-family: 'JetBrains Mono', monospace;
            font-size: 12.5px;
            font-weight: 700;
            letter-spacing: 0.06em;
            color: #FAFAFA;
            line-height: 1.2;
        }
        .ct-name {
            font-family: 'Plus Jakarta Sans', sans-serif;
            font-size: 12px;
            color: #94A3B8;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
            margin-top: 2px;
        }
        .ct-count {
            font-family: 'JetBrains Mono', monospace;
            font-size: 10.5px;
            font-weight: 700;
            letter-spacing: 0.08em;
            color: #E2E8F0;
            background: rgba(255, 255, 255, 0.06);
            border: 1px solid rgba(255, 255, 255, 0.14);
            padding: 4px 10px;
            border-radius: 999px;
            white-space: nowrap;
            flex-shrink: 0;
        }
    
    </style>
    """, unsafe_allow_html=True)
