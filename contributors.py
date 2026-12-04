from __future__ import annotations
import base64
import io
from pathlib import Path
from PIL import Image, ImageOps
import streamlit as st

BASE_DIR = Path(__file__).resolve().parent

CONTRIBUTORS = [
    {
        "name": "Yash Vardhan",
        "initials": "YV",
        "photo_stem": "yash",
        "role": "Systems & Architecture • Team Strivers",
        "year_branch": "1st Year • B.Tech CSE",
        "institute": "MNNIT Allahabad, Prayagraj",
        "tags": ["B.Tech CSE", "1st Year", "Systems & Architecture"],
        "linkedin": "https://www.linkedin.com/in/yash-vardhan-77956942a/",
        "accent": "#D2FF00",
        "glow": "rgba(210, 255, 0, 0.20)",
    },
    {
        "name": "Yug Singh",
        "initials": "YS",
        "photo_stem": "yug",
        "role": "UI & Website Design • Team Strivers",
        "year_branch": "1st Year • B.Tech CSE",
        "institute": "MNNIT Allahabad, Prayagraj",
        "tags": ["B.Tech CSE", "1st Year", "UI & Website Design"],
        "linkedin": "https://www.linkedin.com/in/yug2007/",
        "accent": "#38BDF8",
        "glow": "rgba(56, 189, 248, 0.20)",
    },
]

LINKEDIN_SVG = (
    "<svg width='15' height='15' viewBox='0 0 24 24' fill='currentColor' aria-hidden='true'>"
    "<path d='M19 3A2 2 0 0 1 21 5V19A2 2 0 0 1 19 21H5A2 2 0 0 1 3 19V5A2 2 0 0 1 5 3H19M8.34 17.34V10.17H6.01V17.34H8.34M7.17 9.21A1.35 1.35 0 1 0 7.17 6.51A1.35 1.35 0 0 0 7.17 9.21M18 17.34V13.4C18 11.29 16.87 10.31 15.37 10.31C14.16 10.31 13.62 10.97 13.32 11.45V10.48H10.99C11.02 11.13 10.99 17.34 10.99 17.34H13.32V13.51C13.32 13.3 13.34 13.1 13.4 12.95C13.57 12.54 13.95 12.12 14.59 12.12C15.43 12.12 15.77 12.76 15.77 13.69V17.34H18Z'/>"
    "</svg>"
)


def _load_profile_data_uri(stem: str) -> str | None:
    """Finds <stem>.jpg/.jpeg/.png/.webp, center-crops to 256x256, and returns a lightweight data URI."""
    search_dirs = [BASE_DIR, Path("."), BASE_DIR / "assets", BASE_DIR / "portraits"]
    exts = {".jpg", ".jpeg", ".png", ".webp"}
    resample = getattr(Image, "Resampling", Image).LANCZOS

    for folder in search_dirs:
        if not folder.exists() or not folder.is_dir():
            continue
        for p in sorted(folder.iterdir()):
            if p.stem.lower() == stem.lower() and p.suffix.lower() in exts:
                try:
                    with Image.open(p) as im:
                        im = ImageOps.exif_transpose(im).convert("RGB")
                        im = ImageOps.fit(im, (256, 256), method=resample, centering=(0.5, 0.25))
                        buf = io.BytesIO()
                        im.save(buf, format="JPEG", quality=88, optimize=True)
                        b64 = base64.b64encode(buf.getvalue()).decode("utf-8")
                        return f"data:image/jpeg;base64,{b64}"
                except Exception:
                    b64 = base64.b64encode(p.read_bytes()).decode("utf-8")
                    return f"data:image/jpeg;base64,{b64}"
    return None


def render_contributors_section() -> None:
    """Renders heavy machined glassmorphic Contributors cards with dual orbital rings and 3D tilt hooks."""
    css = (
        "<style>"
        "@keyframes contribRingSpin{0%{transform:rotate(0deg);}100%{transform:rotate(360deg);}}"
        "@keyframes contribRingRev{0%{transform:rotate(360deg);}100%{transform:rotate(0deg);}}"
        ".contrib-wrap{margin-top:38px;padding-top:28px;border-top:1px solid rgba(255,255,255,0.09);}"
        ".contrib-head{display:flex;justify-content:space-between;align-items:flex-end;flex-wrap:wrap;gap:12px;margin-bottom:22px;}"
        ".contrib-kicker{font-family:'JetBrains Mono',monospace;font-size:10.5px;font-weight:700;letter-spacing:0.18em;color:#D2FF00;text-transform:uppercase;}"
        ".contrib-title{font-family:'Space Grotesk',sans-serif;font-size:26px;font-weight:700;letter-spacing:-0.025em;color:#FAFAFA;margin:4px 0 0 0;line-height:1.15;}"
        ".contrib-title span{color:#D2FF00;}"
        ".contrib-sub{font-size:13px;color:#A1A1AA;margin-top:4px;}"
        ".contrib-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:22px;}"
        "@media (max-width:860px){.contrib-grid{grid-template-columns:1fr;}}"
        ".contrib-card{position:relative;overflow:hidden;border-radius:24px;padding:28px 28px 24px 28px;"
        "background:linear-gradient(155deg,rgba(24,29,42,0.88) 0%,rgba(10,12,18,0.96) 100%);"
        "backdrop-filter:blur(22px) saturate(185%);-webkit-backdrop-filter:blur(22px) saturate(185%);"
        "border:1px solid rgba(255,255,255,0.12);border-top:1px solid rgba(255,255,255,0.28);"
        "box-shadow:inset 0 1px 0 rgba(255,255,255,0.2),0 26px 56px -24px rgba(0,0,0,0.96);"
        "transition:transform 0.24s cubic-bezier(0.16,1,0.3,1),border-color 0.25s ease,box-shadow 0.25s ease;}"
        ".contrib-card:hover{border-color:var(--c-accent);"
        "box-shadow:0 30px 62px -22px var(--c-glow),0 0 0 1px var(--c-accent);}"
        ".contrib-ambient{position:absolute;top:-55px;right:-55px;width:230px;height:230px;border-radius:50%;"
        "background:radial-gradient(circle,var(--c-glow) 0%,transparent 70%);pointer-events:none;}"
        ".contrib-top{display:flex;align-items:center;gap:20px;position:relative;z-index:2;}"
        ".contrib-avatar-stage{position:relative;width:104px;height:104px;flex-shrink:0;display:flex;align-items:center;justify-content:center;}"
        ".contrib-orbit{position:absolute;inset:0;border-radius:50%;border:1.5px dashed var(--c-accent);opacity:0.62;animation:contribRingSpin 20s linear infinite;}"
        ".contrib-orbit-inner{position:absolute;inset:6px;border-radius:50%;border:1.5px solid transparent;border-top-color:var(--c-accent);border-right-color:rgba(255,255,255,0.35);animation:contribRingRev 11s linear infinite;}"
        ".contrib-photo{width:82px;height:82px;border-radius:50%;object-fit:cover;object-position:center top;"
        "border:2.5px solid var(--c-accent);background:#12141B;box-shadow:0 10px 26px rgba(0,0,0,0.75);position:relative;z-index:2;}"
        ".contrib-monogram{width:82px;height:82px;border-radius:50%;display:flex;align-items:center;justify-content:center;"
        "font-family:'Space Grotesk',sans-serif;font-size:26px;font-weight:700;color:#FFFFFF;"
        "background:radial-gradient(circle at 30% 25%,var(--c-glow),#151822 72%);"
        "border:2.5px solid var(--c-accent);box-shadow:0 10px 26px rgba(0,0,0,0.75);position:relative;z-index:2;}"
        ".contrib-dot{position:absolute;bottom:10px;right:10px;width:13px;height:13px;border-radius:50%;"
        "background:var(--c-accent);border:2.5px solid #0B0D12;box-shadow:0 0 10px var(--c-accent);z-index:3;}"
        ".contrib-role{font-family:'JetBrains Mono',monospace;font-size:10.5px;font-weight:700;letter-spacing:0.12em;"
        "color:var(--c-accent);text-transform:uppercase;margin-bottom:4px;}"
        ".contrib-name{font-family:'Space Grotesk',sans-serif;font-size:22px;font-weight:700;letter-spacing:-0.02em;color:#FFFFFF;line-height:1.15;margin:0;}"
        ".contrib-inst{font-size:13px;color:#CBD5E1;margin-top:5px;font-weight:500;}"
        ".contrib-tags{display:flex;flex-wrap:wrap;gap:8px;margin:18px 0 20px 0;position:relative;z-index:2;}"
        ".contrib-tag{font-family:'JetBrains Mono',monospace;font-size:10.5px;font-weight:700;color:#E4E4E7;"
        "background:rgba(255,255,255,0.055);border:1px solid rgba(255,255,255,0.12);padding:5px 11px;border-radius:999px;}"
        ".contrib-li-btn{display:flex;align-items:center;justify-content:center;gap:9px;width:100%;padding:11px 16px;"
        "border-radius:13px;text-decoration:none!important;font-family:'Plus Jakarta Sans',sans-serif;font-size:13px;"
        "font-weight:700;color:#FFFFFF!important;background:linear-gradient(135deg,rgba(10,102,194,0.34),rgba(10,102,194,0.16));"
        "border:1px solid rgba(56,189,248,0.42);border-top:1px solid rgba(255,255,255,0.28);position:relative;z-index:2;"
        "transition:transform 0.2s ease,background 0.2s ease,border-color 0.2s ease,box-shadow 0.2s ease;}"
        ".contrib-li-btn:hover{transform:translateY(-2px);background:linear-gradient(135deg,#0A66C2,#004182);"
        "border-color:#38BDF8;box-shadow:0 14px 28px -10px rgba(10,102,194,0.85);color:#FFFFFF!important;}"
        "</style>"
    )

    cards_html = []
    for c in CONTRIBUTORS:
        photo_uri = _load_profile_data_uri(c["photo_stem"])
        avatar_html = (
            f"<img class='contrib-photo' src='{photo_uri}' alt='{c['name']}' />"
            if photo_uri
            else f"<div class='contrib-monogram'>{c['initials']}</div>"
        )
        tags_html = "".join(f"<span class='contrib-tag'>{t}</span>" for t in c["tags"])
        cards_html.append(
            f"<div class='contrib-card' style='--c-accent:{c['accent']};--c-glow:{c['glow']};'>"
            f"<div class='contrib-ambient'></div>"
            f"<div class='contrib-top'>"
            f"<div class='contrib-avatar-stage'><div class='contrib-orbit'></div><div class='contrib-orbit-inner'></div>{avatar_html}<span class='contrib-dot'></span></div>"
            f"<div><div class='contrib-role'>{c['role']}</div>"
            f"<div class='contrib-name'>{c['name']}</div>"
            f"<div class='contrib-inst'>{c['year_branch']} • {c['institute']}</div></div>"
            f"</div>"
            f"<div class='contrib-tags'>{tags_html}</div>"
            f"<a class='contrib-li-btn' href='{c['linkedin']}' target='_blank' rel='noopener noreferrer'>"
            f"{LINKEDIN_SVG}<span>Connect on LinkedIn</span><span style='opacity:0.8;'>↗</span>"
            f"</a></div>"
        )

    st.markdown(
        f"{css}<div class='contrib-wrap'><div class='contrib-head'><div>"
        f"<div class='contrib-kicker'>ARCHITECTS & CONTRIBUTORS</div>"
        f"<div class='contrib-title'>Built by Team <span>Strivers</span></div>"
        f"<div class='contrib-sub'>1st Year B.Tech Computer Science & Engineering • MNNIT Prayagraj</div>"
        f"</div></div><div class='contrib-grid'>{''.join(cards_html)}</div></div>",
        unsafe_allow_html=True,
    )
