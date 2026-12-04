import json
import streamlit.components.v1 as components


def render_3d_classroom(
    room_meta: dict,
    seats_data: list[dict],
    slot_info: dict,
    faculty_list: list[str],
    ta_list: list[str],
    dept_palette: dict,
    spotlight: str = "All Seats",
    height: int = 720,
) -> None:
    """Renders a heavy-GUI, post-processed architectural 3D WebGL classroom digital twin inside Streamlit."""
    payload = {
        "room": {
            "room_id": str(room_meta.get("room_id", "ROOM")),
            "building": str(room_meta.get("building", "Academic Block")),
            "floor": str(room_meta.get("floor", "0")),
            "rows": int(room_meta.get("rows", 6)),
            "columns": int(room_meta.get("columns", 6)),
            "capacity": int(room_meta.get("exam_capacity", len(seats_data))),
        },
        "slot": {
            "slot_id": str(slot_info.get("slot_id", "")),
            "date": str(slot_info.get("date", "")),
            "start_time": str(slot_info.get("start_time", "")),
            "end_time": str(slot_info.get("end_time", "")),
        },
        "faculty": [str(x) for x in faculty_list],
        "tas": [str(x) for x in ta_list],
        "palette": {
            str(k): {"bg": v[0], "fg": v[1], "accent": v[2]}
            for k, v in dept_palette.items()
        },
        "spotlight": str(spotlight),
        "seats": seats_data,
    }

    safe_json = json.dumps(payload).replace("</", "<\\/")

    html_template = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body {
    width: 100%;
    height: 100%;
    overflow: hidden;
    background: #050609;
    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
    color: #F4F4F5;
    user-select: none;
  }
  #viewport {
    position: relative;
    width: 100%;
    height: __HEIGHT__px;
    border-radius: 20px;
    overflow: hidden;
    border: 1px solid rgba(255, 255, 255, 0.14);
    border-top: 1px solid rgba(255, 255, 255, 0.28);
    background: radial-gradient(circle at 50% 25%, #121622 0%, #050609 78%);
    box-shadow: 0 24px 60px -24px rgba(0, 0, 0, 0.92), inset 0 1px 0 rgba(255, 255, 255, 0.14);
  }
  #viewport:fullscreen {
    width: 100vw !important;
    height: 100vh !important;
    border-radius: 0 !important;
    border: none !important;
  }
  canvas { display: block; width: 100%; height: 100%; cursor: grab; }
  canvas:active { cursor: grabbing; }

  /* ================= GLASSMORPHIC STUDIO HUD ================= */
  .glass-box {
    background: linear-gradient(145deg, rgba(16, 20, 30, 0.82), rgba(7, 9, 14, 0.90));
    backdrop-filter: blur(18px) saturate(180%);
    -webkit-backdrop-filter: blur(18px) saturate(180%);
    border: 1px solid rgba(255, 255, 255, 0.13);
    border-top: 1px solid rgba(255, 255, 255, 0.26);
    box-shadow: 0 16px 38px -16px rgba(0, 0, 0, 0.9);
  }

  /* TOP-LEFT TELEMETRY + LIVE SEARCH */
  .hud-top-left {
    position: absolute;
    top: 14px;
    left: 14px;
    width: 315px;
    border-radius: 15px;
    padding: 11px 14px;
    z-index: 20;
  }
  .hud-kicker {
    display: flex;
    align-items: center;
    justify-content: space-between;
    font-family: 'SF Mono', Menlo, monospace;
    font-size: 9.5px;
    font-weight: 700;
    color: #D2FF00;
    letter-spacing: 0.12em;
    text-transform: uppercase;
  }
  .hud-fps {
    color: #38BDF8;
    font-size: 9.5px;
  }
  .hud-title {
    font-size: 14.5px;
    font-weight: 800;
    color: #FFFFFF;
    margin-top: 3px;
  }
  .hud-sub {
    font-size: 11px;
    color: #A1A1AA;
    margin-top: 2px;
  }
  .hud-search-wrap {
    position: relative;
    margin-top: 9px;
  }
  .hud-search {
    width: 100%;
    background: rgba(255, 255, 255, 0.06);
    border: 1px solid rgba(255, 255, 255, 0.14);
    border-radius: 9px;
    padding: 6.5px 10px 6.5px 28px;
    color: #FAFAFA;
    font-family: 'SF Mono', Menlo, monospace;
    font-size: 11px;
    outline: none;
    transition: border-color 0.18s ease, background 0.18s ease;
    user-select: text;
  }
  .hud-search:focus {
    border-color: #D2FF00;
    background: rgba(255, 255, 255, 0.10);
  }
  .hud-search-ico {
    position: absolute;
    left: 9px;
    top: 50%;
    transform: translateY(-50%);
    font-size: 11px;
    color: #94A3B8;
    pointer-events: none;
  }
  .search-results {
    position: absolute;
    top: calc(100% + 5px);
    left: 0;
    right: 0;
    max-height: 190px;
    overflow-y: auto;
    border-radius: 11px;
    display: none;
    z-index: 40;
    padding: 4px;
  }
  .sr-item {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 6px 9px;
    border-radius: 7px;
    cursor: pointer;
    font-size: 11px;
    transition: background 0.14s ease;
  }
  .sr-item:hover { background: rgba(210, 255, 0, 0.16); }
  .sr-id { font-weight: 800; color: #FFFFFF; }
  .sr-meta { font-family: 'SF Mono', Menlo, monospace; font-size: 10px; color: #94A3B8; }

  /* TOP-RIGHT CAMERA & STUDIO TOOLBAR */
  .hud-controls {
    position: absolute;
    top: 14px;
    right: 14px;
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
    justify-content: flex-end;
    max-width: 580px;
    z-index: 20;
  }
  .hud-btn {
    background: rgba(13, 16, 24, 0.84);
    backdrop-filter: blur(14px);
    -webkit-backdrop-filter: blur(14px);
    border: 1px solid rgba(255, 255, 255, 0.14);
    border-top: 1px solid rgba(255, 255, 255, 0.24);
    color: #E4E4E7;
    font-family: 'SF Mono', Menlo, monospace;
    font-size: 10.5px;
    font-weight: 700;
    padding: 6px 10px;
    border-radius: 9px;
    cursor: pointer;
    transition: all 0.16s ease;
  }
  .hud-btn:hover {
    border-color: #D2FF00;
    color: #FFFFFF;
    background: rgba(26, 31, 44, 0.95);
    transform: translateY(-1px);
  }
  .hud-btn.active {
    background: #D2FF00;
    color: #07080A;
    border-color: #D2FF00;
    box-shadow: 0 6px 18px -5px rgba(210, 255, 0, 0.65);
  }
  .hud-btn.cyan {
    border-color: rgba(56, 189, 248, 0.48);
    color: #7DD3FC;
  }
  .hud-btn.cyan.active {
    background: #38BDF8;
    color: #050609;
    border-color: #38BDF8;
    box-shadow: 0 6px 18px -5px rgba(56, 189, 248, 0.65);
  }
  #btnResetFocus {
    display: none;
    background: rgba(210, 255, 0, 0.16);
    border-color: #D2FF00;
    color: #D2FF00;
  }

  /* COLLAPSIBLE STUDIO & LIGHTING GUI DRAWER (RIGHT) */
  .studio-drawer {
    position: absolute;
    top: 56px;
    right: 14px;
    width: 268px;
    max-height: calc(100% - 130px);
    overflow-y: auto;
    border-radius: 16px;
    padding: 13px 14px;
    z-index: 25;
    display: none;
  }
  .studio-drawer.open { display: block; }
  .sd-section {
    margin-bottom: 12px;
    padding-bottom: 10px;
    border-bottom: 1px solid rgba(255, 255, 255, 0.08);
  }
  .sd-section:last-child { margin-bottom: 0; padding-bottom: 0; border-bottom: none; }
  .sd-label {
    font-family: 'SF Mono', Menlo, monospace;
    font-size: 9.5px;
    font-weight: 700;
    letter-spacing: 0.14em;
    color: #94A3B8;
    text-transform: uppercase;
    margin-bottom: 7px;
    display: flex;
    justify-content: space-between;
  }
  .sd-label span { color: #D2FF00; }
  .sd-pills {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 5px;
  }
  .sd-pills.four { grid-template-columns: repeat(4, 1fr); }
  .sd-pill {
    background: rgba(255, 255, 255, 0.05);
    border: 1px solid rgba(255, 255, 255, 0.12);
    color: #CBD5E1;
    font-family: 'SF Mono', Menlo, monospace;
    font-size: 9.5px;
    font-weight: 700;
    padding: 5px 4px;
    border-radius: 7px;
    cursor: pointer;
    text-align: center;
    transition: all 0.15s ease;
  }
  .sd-pill:hover { border-color: #38BDF8; color: #FFFFFF; }
  .sd-pill.active { background: #D2FF00; color: #050609; border-color: #D2FF00; }

  .sd-slider-row { margin-bottom: 8px; }
  .sd-slider-row:last-child { margin-bottom: 0; }
  .sd-slider {
    width: 100%;
    height: 4px;
    accent-color: #D2FF00;
    cursor: pointer;
  }
  .sd-toggles {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 6px;
  }
  .sd-toggle {
    display: flex;
    align-items: center;
    justify-content: space-between;
    background: rgba(255, 255, 255, 0.045);
    border: 1px solid rgba(255, 255, 255, 0.10);
    border-radius: 8px;
    padding: 5px 8px;
    font-size: 10px;
    color: #CBD5E1;
    cursor: pointer;
  }
  .sd-toggle.on {
    border-color: rgba(210, 255, 0, 0.45);
    color: #FFFFFF;
    background: rgba(210, 255, 0, 0.08);
  }
  .sd-dot {
    width: 7px; height: 7px; border-radius: 50%;
    background: #475569;
  }
  .sd-toggle.on .sd-dot {
    background: #D2FF00;
    box-shadow: 0 0 8px #D2FF00;
  }

  /* INTERACTIVE 2D MINI-MAP OVERLAY (LEFT) */
  .minimap-panel {
    position: absolute;
    left: 14px;
    bottom: 66px;
    width: 248px;
    border-radius: 15px;
    padding: 10px 11px;
    z-index: 22;
    display: none;
  }
  .minimap-panel.open { display: block; }
  .mm-head {
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-family: 'SF Mono', Menlo, monospace;
    font-size: 9.5px;
    font-weight: 700;
    letter-spacing: 0.12em;
    color: #38BDF8;
    margin-bottom: 6px;
  }
  .mm-board {
    text-align: center;
    font-family: 'SF Mono', Menlo, monospace;
    font-size: 8.5px;
    color: #D2FF00;
    background: rgba(210, 255, 0, 0.1);
    border: 1px solid rgba(210, 255, 0, 0.35);
    border-radius: 5px;
    padding: 2px 0;
    margin-bottom: 7px;
  }
  .mm-grid {
    display: grid;
    gap: 4px;
  }
  .mm-cell {
    aspect-ratio: 1.25 / 1;
    border-radius: 5px;
    display: flex;
    align-items: center;
    justify-content: center;
    font-family: 'SF Mono', Menlo, monospace;
    font-size: 8.5px;
    font-weight: 800;
    cursor: pointer;
    border: 1px solid rgba(255, 255, 255, 0.14);
    transition: transform 0.14s ease, box-shadow 0.14s ease, opacity 0.14s ease;
  }
  .mm-cell.empty {
    background: rgba(255, 255, 255, 0.03);
    border-style: dashed;
    color: #475569;
    cursor: default;
  }
  .mm-cell.occ:hover {
    transform: scale(1.14);
    box-shadow: 0 0 0 1.5px #FFFFFF;
    z-index: 3;
  }
  .mm-cell.active {
    box-shadow: 0 0 0 2px #D2FF00, 0 0 12px rgba(210, 255, 0, 0.75);
    transform: scale(1.1);
  }
  .mm-cell.dim { opacity: 0.24; }

  /* BOTTOM-LEFT INTERACTIVE BRANCH FILTER LEGEND */
  .hud-legend {
    position: absolute;
    bottom: 14px;
    left: 14px;
    border-radius: 13px;
    padding: 7px 11px;
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
    align-items: center;
    max-width: 60%;
    z-index: 20;
  }
  .legend-chip {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    font-family: 'SF Mono', Menlo, monospace;
    font-size: 10.5px;
    font-weight: 700;
    padding: 3.5px 9px;
    border-radius: 999px;
    cursor: pointer;
    transition: transform 0.15s ease, opacity 0.15s ease, box-shadow 0.15s ease;
  }
  .legend-chip:hover { transform: translateY(-1px); }
  .legend-chip.dimmed { opacity: 0.35; }
  .legend-chip.selected { box-shadow: 0 0 0 1.5px #FFFFFF, 0 0 14px rgba(210, 255, 0, 0.45); }
  .legend-dot { width: 7px; height: 7px; border-radius: 50%; }

  /* BOTTOM-RIGHT ENHANCED INSPECTOR CARD */
  .hud-inspector {
    position: absolute;
    bottom: 14px;
    right: 14px;
    width: 286px;
    border-radius: 15px;
    padding: 13px 15px;
    display: none;
    z-index: 26;
    border: 1px solid rgba(210, 255, 0, 0.48) !important;
    box-shadow: 0 18px 42px rgba(0, 0, 0, 0.72), 0 0 26px -10px rgba(210, 255, 0, 0.38);
  }
  .insp-head {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 6px;
  }
  .insp-branch {
    font-family: 'SF Mono', Menlo, monospace;
    font-size: 10px;
    font-weight: 800;
    padding: 2px 8px;
    border-radius: 999px;
  }
  .insp-seat {
    font-family: 'SF Mono', Menlo, monospace;
    font-size: 11px;
    color: #D2FF00;
    font-weight: 700;
  }
  .insp-stu {
    font-size: 16.5px;
    font-weight: 800;
    color: #FFFFFF;
  }
  .insp-meta {
    font-size: 11.8px;
    color: #A1A1AA;
    margin-top: 5px;
    line-height: 1.5;
  }
  .insp-change {
    margin-top: 7px;
    font-family: 'SF Mono', Menlo, monospace;
    font-size: 10px;
    color: #D2FF00;
    background: rgba(210, 255, 0, 0.12);
    border: 1px solid rgba(210, 255, 0, 0.4);
    border-radius: 6px;
    padding: 4px 7px;
  }
  .insp-actions {
    display: flex;
    gap: 6px;
    margin-top: 10px;
    padding-top: 8px;
    border-top: 1px solid rgba(255, 255, 255, 0.08);
  }
  .insp-btn {
    flex: 1;
    background: rgba(255, 255, 255, 0.06);
    border: 1px solid rgba(255, 255, 255, 0.14);
    color: #E4E4E7;
    font-family: 'SF Mono', Menlo, monospace;
    font-size: 10px;
    font-weight: 700;
    padding: 5px 6px;
    border-radius: 7px;
    cursor: pointer;
    transition: all 0.15s ease;
  }
  .insp-btn:hover { border-color: #D2FF00; color: #FFFFFF; background: rgba(210, 255, 0, 0.12); }

  .hud-hint {
    position: absolute;
    bottom: 14px;
    right: 14px;
    border-radius: 10px;
    padding: 6px 11px;
    font-size: 10.5px;
    color: #A1A1AA;
    pointer-events: none;
    z-index: 18;
  }
  .walk-banner {
    position: absolute;
    top: 62px;
    left: 50%;
    transform: translateX(-50%);
    padding: 6px 14px;
    border-radius: 999px;
    font-family: 'SF Mono', Menlo, monospace;
    font-size: 10.5px;
    font-weight: 700;
    color: #D2FF00;
    border: 1px solid rgba(210, 255, 0, 0.5);
    display: none;
    z-index: 30;
    pointer-events: none;
  }
  #fallback {
    display: none;
    position: absolute;
    inset: 0;
    align-items: center;
    justify-content: center;
    text-align: center;
    padding: 24px;
    color: #FCA5A5;
    font-size: 14px;
  }
</style>
</head>
<body>
<div id="viewport">
  <div id="fallback">Could not load Three.js WebGL engine. Ensure internet access is active and refresh.</div>

  <!-- TOP-LEFT TELEMETRY & LIVE STUDENT SEARCH -->
  <div class="hud-top-left glass-box">
    <div class="hud-kicker">
      <span>● 3D ARCHITECTURAL STUDIO</span>
      <span class="hud-fps" id="hudFps">60 FPS</span>
    </div>
    <div class="hud-title" id="hudRoomTitle">Room</div>
    <div class="hud-sub" id="hudRoomSub">Session telemetry</div>
    <div class="hud-search-wrap">
      <span class="hud-search-ico">⌕</span>
      <input type="text" id="seatSearch" class="hud-search" placeholder="Fly to Student ID, Seat, or Course..." autocomplete="off" />
      <div id="searchResults" class="search-results glass-box"></div>
    </div>
  </div>

  <!-- TOP-RIGHT CAMERA & HEAVY GUI CONTROLS -->
  <div class="hud-controls">
    <button class="hud-btn active" id="btnIso" onclick="setPreset('iso')">Isometric</button>
    <button class="hud-btn" id="btnFront" onclick="setPreset('front')">Invigilator</button>
    <button class="hud-btn" id="btnBack" onclick="setPreset('back')">Back</button>
    <button class="hud-btn" id="btnTop" onclick="setPreset('top')">Top-Down</button>
    <button class="hud-btn" id="btnWalk" onclick="toggleWalkMode()">Walk (WASD)</button>
    <button class="hud-btn" id="btnTour" onclick="toggleTour()">Tour</button>
    <button class="hud-btn cyan active" id="btnMap" onclick="toggleMinimap()">2D Map</button>
    <button class="hud-btn cyan" id="btnStudio" onclick="toggleStudioDrawer()">Studio ⚙</button>
    <button class="hud-btn" id="btnFull" onclick="toggleFullscreen()" title="Fullscreen">⛶</button>
    <button class="hud-btn" id="btnResetFocus" onclick="resetFocus()">✕ Exit Focus</button>
  </div>

  <div class="walk-banner glass-box" id="walkBanner">INVIGILATOR WALK MODE • WASD / ARROWS TO MOVE • DRAG TO LOOK • ESC TO EXIT</div>

  <!-- COLLAPSIBLE STUDIO & LIGHTING GUI DRAWER -->
  <div class="studio-drawer glass-box" id="studioDrawer">
    <div class="sd-section">
      <div class="sd-label">ATMOSPHERE MOOD <span id="lblMood">OBSIDIAN</span></div>
      <div class="sd-pills">
        <button class="sd-pill active" id="moodObsidian" onclick="setMood('obsidian')">Obsidian</button>
        <button class="sd-pill" id="moodGolden" onclick="setMood('golden')">Golden</button>
        <button class="sd-pill" id="moodDaylight" onclick="setMood('daylight')">Daylight</button>
      </div>
    </div>

    <div class="sd-section">
      <div class="sd-label">STUDENT LABELS <span id="lblTagMode">SMART</span></div>
      <div class="sd-pills four">
        <button class="sd-pill active" id="tagSmart" onclick="setLabelMode('smart')">Smart</button>
        <button class="sd-pill" id="tagFull" onclick="setLabelMode('full')">Full</button>
        <button class="sd-pill" id="tagBranch" onclick="setLabelMode('branch')">Branch</button>
        <button class="sd-pill" id="tagOff" onclick="setLabelMode('off')">Off</button>
      </div>
    </div>

    <div class="sd-section">
      <div class="sd-slider-row">
        <div class="sd-label">BLOOM GLOW <span id="valBloom">0.42</span></div>
        <input class="sd-slider" type="range" min="0" max="1.2" step="0.02" value="0.42" oninput="setBloom(this.value)" />
      </div>
      <div class="sd-slider-row">
        <div class="sd-label">EXPOSURE <span id="valExp">1.15</span></div>
        <input class="sd-slider" type="range" min="0.7" max="1.65" step="0.05" value="1.15" oninput="setExposure(this.value)" />
      </div>
      <div class="sd-slider-row">
        <div class="sd-label">SUNBEAMS <span id="valSun">100%</span></div>
        <input class="sd-slider" type="range" min="0" max="2.0" step="0.1" value="1.0" oninput="setSunbeams(this.value)" />
      </div>
      <div class="sd-slider-row">
        <div class="sd-label">CAMERA FOV <span id="valFov">42°</span></div>
        <input class="sd-slider" type="range" min="26" max="68" step="1" value="42" oninput="setFov(this.value)" />
      </div>
      <div class="sd-slider-row">
        <div class="sd-label">CEILING FANS <span id="valFan">1.0x</span></div>
        <input class="sd-slider" type="range" min="0" max="3.0" step="0.2" value="1.0" oninput="setFanSpeed(this.value)" />
      </div>
    </div>

    <div class="sd-section">
      <div class="sd-label">ARCHITECTURAL LAYERS</div>
      <div class="sd-toggles">
        <div class="sd-toggle on" id="togWalls" onclick="toggleLayer('walls')"><span>Walls</span><span class="sd-dot"></span></div>
        <div class="sd-toggle on" id="togCeiling" onclick="toggleLayer('ceiling')"><span>Ceiling</span><span class="sd-dot"></span></div>
        <div class="sd-toggle on" id="togDust" onclick="toggleLayer('dust')"><span>Dust Motes</span><span class="sd-dot"></span></div>
        <div class="sd-toggle on" id="togMotion" onclick="toggleLayer('motion')"><span>Live Motion</span><span class="sd-dot"></span></div>
      </div>
    </div>
  </div>

  <!-- INTERACTIVE 2D MINI-MAP SYNCED WITH 3D -->
  <div class="minimap-panel glass-box open" id="minimapPanel">
    <div class="mm-head">
      <span>2D FLOOR PLAN</span>
      <span id="mmCount">0 SEATS</span>
    </div>
    <div class="mm-board">▲ CHALKBOARD / FRONT DAIS ▲</div>
    <div class="mm-grid" id="minimapGrid"></div>
  </div>

  <!-- BOTTOM-LEFT INTERACTIVE BRANCH FILTER LEGEND -->
  <div class="hud-legend glass-box" id="hudLegend"></div>

  <!-- BOTTOM-RIGHT HINT & INSPECTOR -->
  <div class="hud-hint glass-box" id="hudHint">Click Any Student or 2D Map Seat to Fly Spotlight • Click Branch Pill to Filter</div>
  <div class="hud-inspector glass-box" id="hudInspector"></div>
</div>

<!-- Three.js Core + Post-Processing Bloom Pipeline -->
<script src="https://cdn.jsdelivr.net/npm/three@0.128.0/build/three.min.js"
        onerror="var s=document.createElement('script');s.src='https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js';document.head.appendChild(s);"></script>
<script src="https://cdn.jsdelivr.net/npm/three@0.128.0/examples/js/shaders/CopyShader.js"></script>
<script src="https://cdn.jsdelivr.net/npm/three@0.128.0/examples/js/shaders/LuminosityHighPassShader.js"></script>
<script src="https://cdn.jsdelivr.net/npm/three@0.128.0/examples/js/postprocessing/EffectComposer.js"></script>
<script src="https://cdn.jsdelivr.net/npm/three@0.128.0/examples/js/postprocessing/RenderPass.js"></script>
<script src="https://cdn.jsdelivr.net/npm/three@0.128.0/examples/js/postprocessing/ShaderPass.js"></script>
<script src="https://cdn.jsdelivr.net/npm/three@0.128.0/examples/js/postprocessing/UnrealBloomPass.js"></script>

<script>
const DATA = __SAFE_JSON__;

function roundRectPath(ctx, x, y, w, h, r) {
  ctx.beginPath();
  ctx.moveTo(x + r, y);
  ctx.lineTo(x + w - r, y);
  ctx.quadraticCurveTo(x + w, y, x + w, y + r);
  ctx.lineTo(x + w, y + h - r);
  ctx.quadraticCurveTo(x + w, y + h, x + w - r, y + h);
  ctx.lineTo(x + r, y + h);
  ctx.quadraticCurveTo(x, y + h, x, y + h - r);
  ctx.lineTo(x, y + r);
  ctx.quadraticCurveTo(x, y, x + r, y);
  ctx.closePath();
}

function createRoundedBoxGeo(w, h, d, radius) {
  const shape = new THREE.Shape();
  const x = -w / 2, y = -d / 2;
  const r = Math.min(radius, w * 0.4, d * 0.4);
  shape.moveTo(x + r, y);
  shape.lineTo(x + w - r, y);
  shape.quadraticCurveTo(x + w, y, x + w, y + r);
  shape.lineTo(x + w, y + d - r);
  shape.quadraticCurveTo(x + w, y + d, x + w - r, y + d);
  shape.lineTo(x + r, y + d);
  shape.quadraticCurveTo(x, y + d, x, y + d - r);
  shape.lineTo(x, y + r);
  shape.quadraticCurveTo(x, y, x + r, y);
  const bev = Math.min(0.008, h * 0.2);
  const geo = new THREE.ExtrudeGeometry(shape, {
    depth: Math.max(0.01, h - bev * 2),
    bevelEnabled: true,
    bevelThickness: bev,
    bevelSize: bev,
    bevelSegments: 2,
    curveSegments: 5,
  });
  geo.rotateX(Math.PI / 2);
  geo.center();
  return geo;
}

function boot3D() {
  if (typeof THREE === 'undefined') {
    document.getElementById('fallback').style.display = 'flex';
    return;
  }

  const container = document.getElementById('viewport');
  const nRows = Math.max(1, DATA.room.rows);
  const nCols = Math.max(1, DATA.room.columns);
  const occupiedSeats = DATA.seats.filter(s => s.occupied);

  // Header & Count
  document.getElementById('hudRoomTitle').textContent =
    `Room ${DATA.room.room_id} • Floor ${DATA.room.floor} (${DATA.room.building})`;
  document.getElementById('hudRoomSub').textContent =
    `${DATA.slot.slot_id} (${DATA.slot.date} ${DATA.slot.start_time}–${DATA.slot.end_time}) • ${occupiedSeats.length}/${DATA.room.capacity} Seated`;
  document.getElementById('mmCount').textContent = `${occupiedSeats.length}/${DATA.room.capacity}`;

  // Interactive Branch Legend
  const branchCounts = {};
  occupiedSeats.forEach(s => {
    branchCounts[s.department] = (branchCounts[s.department] || 0) + 1;
  });
  const sortedBranches = Object.keys(branchCounts).sort();
  let activeBranchFilter = null;

  function renderBranchLegend() {
    const legendEl = document.getElementById('hudLegend');
    if (sortedBranches.length === 0) {
      legendEl.innerHTML = `<span style="font-size:11px;color:#A1A1AA;">No students scheduled in this room-session</span>`;
      return;
    }
    const allBtn = activeBranchFilter
      ? `<span class="legend-chip" onclick="filterByBranch(null)" style="background:rgba(255,255,255,0.08);color:#FAFAFA;border:1px solid rgba(255,255,255,0.28);">✕ All</span>`
      : '';
    legendEl.innerHTML = allBtn + sortedBranches.map(b => {
      const pal = DATA.palette[b] || { bg: '#1E293B', fg: '#F8FAFC', accent: '#64748B' };
      const cls = activeBranchFilter ? (activeBranchFilter === b ? 'selected' : 'dimmed') : '';
      return `<span class="legend-chip ${cls}" onclick="filterByBranch('${b}')" style="background:${pal.bg};color:${pal.fg};border:1px solid ${pal.accent};">` +
             `<span class="legend-dot" style="background:${pal.accent};"></span>${b} (${branchCounts[b]})</span>`;
    }).join('');
  }
  renderBranchLegend();

  // --- SCENE, RENDERER, STUDIO PMREM & UNREAL BLOOM COMPOSER ---
  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0x05060A);
  scene.fog = new THREE.FogExp2(0x05060A, 0.011);

  const renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.setSize(container.clientWidth, container.clientHeight);
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.15;
  container.appendChild(renderer.domElement);

  const camera = new THREE.PerspectiveCamera(42, container.clientWidth / container.clientHeight, 0.1, 160);

  let composer = null;
  let bloomPass = null;
  if (typeof THREE.EffectComposer === 'function' && typeof THREE.RenderPass === 'function' && typeof THREE.UnrealBloomPass === 'function') {
    composer = new THREE.EffectComposer(renderer);
    composer.addPass(new THREE.RenderPass(scene, camera));
    bloomPass = new THREE.UnrealBloomPass(
      new THREE.Vector2(container.clientWidth, container.clientHeight),
      0.42, // strength
      0.52, // radius
      0.74  // threshold (only true emissives & highlights bloom)
    );
    composer.addPass(bloomPass);
  }

  function buildStudioEnv(mode) {
    const pmrem = new THREE.PMREMGenerator(renderer);
    pmrem.compileEquirectangularShader();
    const envScene = new THREE.Scene();
    const bgHex = mode === 'obsidian' ? 0x080B12 : (mode === 'golden' ? 0x1D1410 : 0xDCE6F2);
    envScene.background = new THREE.Color(bgHex);

    const panels = mode === 'obsidian' ? [
      { pos: [0, 9, 0],   rot: [Math.PI/2, 0, 0],  scale: [13, 9, 1], color: 0xFFF3DB },
      { pos: [-11, 4, 0], rot: [0, Math.PI/2, 0],  scale: [11, 5, 1], color: 0x38BDF8 },
      { pos: [11, 4, 2],  rot: [0, -Math.PI/2, 0], scale: [9, 4, 1],  color: 0xD2FF00 },
      { pos: [0, 3, -11], rot: [0, 0, 0],          scale: [10, 4, 1], color: 0x475569 },
    ] : mode === 'golden' ? [
      { pos: [0, 9, 0],   rot: [Math.PI/2, 0, 0],  scale: [12, 8, 1], color: 0xFDE68A },
      { pos: [-11, 3, 0], rot: [0, Math.PI/2, 0],  scale: [13, 6, 1], color: 0xFB923C },
      { pos: [11, 4, 2],  rot: [0, -Math.PI/2, 0], scale: [10, 5, 1], color: 0x38BDF8 },
      { pos: [0, 3, -11], rot: [0, 0, 0],          scale: [10, 4, 1], color: 0x78350F },
    ] : [
      { pos: [0, 9, 0],   rot: [Math.PI/2, 0, 0],  scale: [14, 10, 1], color: 0xFFFFFF },
      { pos: [-11, 4, 0], rot: [0, Math.PI/2, 0],  scale: [12, 6, 1],  color: 0xBAE6FD },
      { pos: [11, 4, 2],  rot: [0, -Math.PI/2, 0], scale: [10, 5, 1],  color: 0xFEF3C7 },
      { pos: [0, 3, -11], rot: [0, 0, 0],          scale: [10, 5, 1],  color: 0xE2E8F0 },
    ];
    const pGeo = new THREE.PlaneGeometry(1, 1);
    panels.forEach(p => {
      const m = new THREE.Mesh(pGeo, new THREE.MeshBasicMaterial({ color: p.color, side: THREE.DoubleSide }));
      m.position.set(...p.pos);
      m.rotation.set(...p.rot);
      m.scale.set(...p.scale);
      envScene.add(m);
    });
    const rt = pmrem.fromScene(envScene, 0.04);
    pmrem.dispose();
    return rt.texture;
  }

  const envMapObsidian = buildStudioEnv('obsidian');
  const envMapGolden   = buildStudioEnv('golden');
  const envMapDaylight = buildStudioEnv('daylight');
  scene.environment = envMapObsidian;

  // --- ROOM DIMENSIONS ---
  const colSpacing = 1.68;
  const rowSpacing = 1.88;
  const seatBlockW = (nCols - 1) * colSpacing;
  const seatBlockD = (nRows - 1) * rowSpacing;
  const frontZone = 3.95;
  const backZone = 2.15;
  const sideMargin = 2.25;
  const roomW = Math.max(10.2, seatBlockW + sideMargin * 2 + 1.4);
  const roomD = Math.max(11.2, seatBlockD + frontZone + backZone + 1.6);
  const roomH = 4.40;
  const wallThick = 0.26;

  // --- LIGHTING RIG ---
  const hemiLight = new THREE.HemisphereLight(0x94A3B8, 0x0C1220, 0.68);
  hemiLight.position.set(0, roomH, 0);
  scene.add(hemiLight);

  const sunLight = new THREE.DirectionalLight(0xBAE6FD, 0.88);
  sunLight.position.set(-roomW * 0.90, roomH * 1.72, -roomD * 0.14);
  sunLight.castShadow = true;
  sunLight.shadow.mapSize.width = 2048;
  sunLight.shadow.mapSize.height = 2048;
  sunLight.shadow.camera.near = 1;
  sunLight.shadow.camera.far = 52;
  const dCam = Math.max(roomW, roomD) * 0.84;
  sunLight.shadow.camera.left = -dCam;
  sunLight.shadow.camera.right = dCam;
  sunLight.shadow.camera.top = dCam;
  sunLight.shadow.camera.bottom = -dCam;
  sunLight.shadow.bias = -0.0004;
  scene.add(sunLight);

  const fillLight = new THREE.DirectionalLight(0x38BDF8, 0.30);
  fillLight.position.set(roomW * 0.78, roomH * 1.1, roomD * 0.65);
  scene.add(fillLight);

  const roomLights = [];
  for (let lz of [-roomD * 0.22, roomD * 0.20]) {
    const pl = new THREE.PointLight(0xFFF0D4, 0.92, Math.max(roomW, roomD) * 1.15, 1.45);
    pl.position.set(0, roomH - 0.52, lz);
    scene.add(pl);
    roomLights.push(pl);
  }

  // --- PROCEDURAL PBR TEXTURES (Diffuse + Bump Maps) ---
  function makeTerrazzoTextures(mode) {
    const c = document.createElement('canvas');
    const b = document.createElement('canvas');
    c.width = b.width = 512;
    c.height = b.height = 512;
    const ctx = c.getContext('2d');
    const bctx = b.getContext('2d');

    ctx.fillStyle = mode === 'obsidian' ? '#141923' : (mode === 'golden' ? '#2A2420' : '#DCD8D0');
    ctx.fillRect(0, 0, 512, 512);
    bctx.fillStyle = '#888888';
    bctx.fillRect(0, 0, 512, 512);

    // Subtle terrazzo stone flecks
    for (let i = 0; i < 2400; i++) {
      const x = Math.random() * 512, y = Math.random() * 512;
      const sz = 1.5 + Math.random() * 3.5;
      if (mode === 'obsidian') {
        const v = 22 + Math.floor(Math.random() * 30);
        ctx.fillStyle = i % 25 === 0 ? 'rgba(56,189,248,0.14)' : `rgba(${v},${v+5},${v+14},0.42)`;
      } else if (mode === 'golden') {
        const v = 42 + Math.floor(Math.random() * 34);
        ctx.fillStyle = `rgba(${v+10},${v+2},${v-6},0.35)`;
      } else {
        const v = 188 + Math.floor(Math.random() * 38);
        ctx.fillStyle = `rgba(${v},${v-3},${v-8},0.32)`;
      }
      ctx.fillRect(x, y, sz, sz);
      bctx.fillStyle = 'rgba(155,155,155,0.22)';
      bctx.fillRect(x, y, sz, sz);
    }

    // Crisp architectural tile grout lines (diffuse + indented bump)
    ctx.strokeStyle = mode === 'daylight' ? 'rgba(115, 110, 102, 0.36)' : 'rgba(5, 7, 12, 0.78)';
    ctx.lineWidth = 3;
    bctx.strokeStyle = '#202020';
    bctx.lineWidth = 4;
    for (let p = 0; p <= 512; p += 128) {
      ctx.beginPath(); ctx.moveTo(p, 0); ctx.lineTo(p, 512); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(0, p); ctx.lineTo(512, p); ctx.stroke();
      bctx.beginPath(); bctx.moveTo(p, 0); bctx.lineTo(p, 512); bctx.stroke();
      bctx.beginPath(); bctx.moveTo(0, p); bctx.lineTo(512, p); bctx.stroke();
    }

    const repX = Math.round(roomW / 2.2), repY = Math.round(roomD / 2.2);
    const diff = new THREE.CanvasTexture(c);
    const bump = new THREE.CanvasTexture(b);
    diff.wrapS = diff.wrapT = bump.wrapS = bump.wrapT = THREE.RepeatWrapping;
    diff.repeat.set(repX, repY);
    bump.repeat.set(repX, repY);
    return { diff, bump };
  }

  function makeWoodTextures(baseHex, grainHex) {
    const c = document.createElement('canvas');
    const b = document.createElement('canvas');
    c.width = b.width = 256; c.height = b.height = 256;
    const ctx = c.getContext('2d');
    const bctx = b.getContext('2d');
    ctx.fillStyle = baseHex;
    ctx.fillRect(0, 0, 256, 256);
    bctx.fillStyle = '#808080';
    bctx.fillRect(0, 0, 256, 256);

    for (let y = 0; y < 256; y += 3) {
      const a = 0.12 + Math.random() * 0.16;
      const lw = 1 + Math.random() * 1.6;
      const dy1 = Math.random() * 5 - 2.5;
      const dy2 = Math.random() * 5 - 2.5;
      ctx.strokeStyle = grainHex;
      ctx.globalAlpha = a;
      ctx.lineWidth = lw;
      ctx.beginPath(); ctx.moveTo(0, y); ctx.bezierCurveTo(85, y + dy1, 170, y + dy2, 256, y); ctx.stroke();

      bctx.strokeStyle = '#505050';
      bctx.globalAlpha = a * 0.9;
      bctx.lineWidth = lw;
      bctx.beginPath(); bctx.moveTo(0, y); bctx.bezierCurveTo(85, y + dy1, 170, y + dy2, 256, y); bctx.stroke();
    }
    ctx.globalAlpha = bctx.globalAlpha = 1;
    const diff = new THREE.CanvasTexture(c);
    const bump = new THREE.CanvasTexture(b);
    diff.wrapS = diff.wrapT = bump.wrapS = bump.wrapT = THREE.RepeatWrapping;
    return { diff, bump };
  }

  function makeContactShadowTex() {
    const c = document.createElement('canvas');
    c.width = 128; c.height = 128;
    const ctx = c.getContext('2d');
    const g = ctx.createRadialGradient(64, 64, 8, 64, 64, 62);
    g.addColorStop(0, 'rgba(0, 0, 0, 0.58)');
    g.addColorStop(0.55, 'rgba(0, 0, 0, 0.24)');
    g.addColorStop(1, 'rgba(0, 0, 0, 0)');
    ctx.fillStyle = g;
    ctx.fillRect(0, 0, 128, 128);
    return new THREE.CanvasTexture(c);
  }

  function makeSunbeamTex() {
    const c = document.createElement('canvas');
    c.width = 128; c.height = 256;
    const ctx = c.getContext('2d');
    const g = ctx.createLinearGradient(0, 0, 0, 256);
    g.addColorStop(0, 'rgba(255, 255, 255, 0.50)');
    g.addColorStop(0.45, 'rgba(255, 255, 255, 0.16)');
    g.addColorStop(1, 'rgba(255, 255, 255, 0)');
    ctx.fillStyle = g;
    ctx.fillRect(0, 0, 128, 256);
    const hFade = ctx.createLinearGradient(0, 0, 128, 0);
    hFade.addColorStop(0, 'rgba(0,0,0,1)');
    hFade.addColorStop(0.18, 'rgba(0,0,0,0)');
    hFade.addColorStop(0.82, 'rgba(0,0,0,0)');
    hFade.addColorStop(1, 'rgba(0,0,0,1)');
    ctx.globalCompositeOperation = 'destination-out';
    ctx.fillStyle = hFade;
    ctx.fillRect(0, 0, 128, 256);
    return new THREE.CanvasTexture(c);
  }

  function makeDeskPlateTex(seatId, accentHex) {
    const c = document.createElement('canvas');
    c.width = 128; c.height = 48;
    const ctx = c.getContext('2d');
    ctx.fillStyle = '#0D111A';
    ctx.fillRect(0, 0, 128, 48);
    ctx.strokeStyle = accentHex || '#64748B';
    ctx.lineWidth = 4;
    ctx.strokeRect(3, 3, 122, 42);
    ctx.fillStyle = '#F8FAFC';
    ctx.font = 'bold 24px Menlo, monospace';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText(seatId, 64, 25);
    return new THREE.CanvasTexture(c);
  }

  function makeChalkboardTexture() {
    const c = document.createElement('canvas');
    c.width = 1024; c.height = 384;
    const ctx = c.getContext('2d');
    const grad = ctx.createLinearGradient(0, 0, 1024, 384);
    grad.addColorStop(0, '#0E241C');
    grad.addColorStop(0.5, '#133327');
    grad.addColorStop(1, '#0C1E17');
    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, 1024, 384);

    for (let i = 0; i < 45; i++) {
      ctx.fillStyle = 'rgba(255,255,255,0.018)';
      ctx.beginPath();
      ctx.arc(Math.random() * 1024, Math.random() * 384, 24 + Math.random() * 55, 0, Math.PI * 2);
      ctx.fill();
    }

    ctx.strokeStyle = 'rgba(210, 255, 0, 0.5)';
    ctx.lineWidth = 3;
    ctx.strokeRect(22, 22, 980, 340);

    ctx.fillStyle = '#D2FF00';
    ctx.font = 'bold 24px monospace';
    ctx.textAlign = 'center';
    ctx.fillText('MNNIT ALLAHABAD  •  EXAMSYNC EXAMINATION HALL', 512, 74);

    ctx.fillStyle = '#F8FAFC';
    ctx.font = 'bold 58px sans-serif';
    ctx.fillText(`ROOM ${DATA.room.room_id}  (FLOOR ${DATA.room.floor})`, 512, 152);

    ctx.fillStyle = '#E2E8F0';
    ctx.font = 'bold 29px monospace';
    ctx.fillText(
      `SESSION ${DATA.slot.slot_id}  |  ${DATA.slot.date}  |  ${DATA.slot.start_time} – ${DATA.slot.end_time}`,
      512, 214
    );

    const facTxt = DATA.faculty.length ? DATA.faculty.join(', ') : 'Assigned';
    const taTxt = DATA.tas.length ? DATA.tas.join(', ') : 'Assigned';
    ctx.fillStyle = '#6EE7B7';
    ctx.font = '23px monospace';
    ctx.fillText(
      `OCCUPIED: ${occupiedSeats.length}/${DATA.room.capacity}  •  INVIGILATOR: ${facTxt}  •  TA: ${taTxt}`,
      512, 274
    );

    ctx.fillStyle = 'rgba(255,255,255,0.58)';
    ctx.font = '19px sans-serif';
    ctx.fillText('STRICT SILENCE • CHECK YOUR SEAT ID • ELECTRONIC DEVICES PROHIBITED', 512, 330);
    return new THREE.CanvasTexture(c);
  }

  function makeLaptopScreenTex() {
    const c = document.createElement('canvas');
    c.width = 256; c.height = 160;
    const ctx = c.getContext('2d');
    ctx.fillStyle = '#07090F';
    ctx.fillRect(0, 0, 256, 160);
    ctx.fillStyle = '#D2FF00';
    ctx.font = 'bold 14px monospace';
    ctx.fillText('EXAMSYNC LIVE', 16, 26);
    ctx.fillStyle = '#38BDF8';
    ctx.font = '11px monospace';
    ctx.fillText(`ROOM ${DATA.room.room_id} • ${occupiedSeats.length} SEATED`, 16, 44);
    for (let r = 0; r < 4; r++) {
      for (let col = 0; col < 6; col++) {
        ctx.fillStyle = (r + col) % 3 === 0 ? '#38BDF8' : ((r + col) % 2 === 0 ? '#10B981' : '#D2FF00');
        ctx.globalAlpha = 0.82;
        ctx.fillRect(16 + col * 37, 58 + r * 22, 30, 15);
      }
    }
    ctx.globalAlpha = 1;
    return new THREE.CanvasTexture(c);
  }

  function makeNoticeBoardTex() {
    const c = document.createElement('canvas');
    c.width = 256; c.height = 192;
    const ctx = c.getContext('2d');
    ctx.fillStyle = '#111622';
    ctx.fillRect(0, 0, 256, 192);
    ctx.strokeStyle = '#38BDF8';
    ctx.lineWidth = 4;
    ctx.strokeRect(8, 8, 240, 176);
    ctx.fillStyle = '#D2FF00';
    ctx.font = 'bold 15px monospace';
    ctx.fillText('SEATING NOTICE', 22, 34);
    [[22, 50, '#F8FAFC'], [100, 50, '#E2E8F0'], [178, 50, '#FEF08A'], [22, 114, '#BAE6FD'], [100, 114, '#F8FAFC']].forEach(([x, y, col]) => {
      ctx.fillStyle = col;
      ctx.fillRect(x, y, 60, 50);
      ctx.fillStyle = '#334155';
      for (let l = 0; l < 4; l++) ctx.fillRect(x + 6, y + 10 + l * 9, 44 - (l % 2) * 12, 3);
    });
    return new THREE.CanvasTexture(c);
  }

  const floorObs = makeTerrazzoTextures('obsidian');
  const floorGold = makeTerrazzoTextures('golden');
  const floorDay = makeTerrazzoTextures('daylight');
  const oakWood = makeWoodTextures('#B98B5A', '#7A512B');
  const walnutWood = makeWoodTextures('#57361C', '#2D1A0B');
  const contactShadowTex = makeContactShadowTex();
  const sunbeamTex = makeSunbeamTex();

  // --- PHYSICAL PBR ARCHITECTURAL MATERIALS ---
  const floorMat = new THREE.MeshPhysicalMaterial({
    map: floorObs.diff,
    bumpMap: floorObs.bump,
    bumpScale: 0.015,
    roughness: 0.28,
    metalness: 0.12,
    clearcoat: 0.65,
    clearcoatRoughness: 0.20,
  });
  const wallMat = new THREE.MeshStandardMaterial({ color: 0x151A24, roughness: 0.84, metalness: 0.06 });
  const accentWallMat = new THREE.MeshStandardMaterial({ color: 0x10141D, roughness: 0.82, metalness: 0.08 });
  const wallCapMat = new THREE.MeshStandardMaterial({ color: 0x090C12, roughness: 0.65, metalness: 0.3 });
  const baseboardMat = new THREE.MeshStandardMaterial({ color: 0x262D3E, roughness: 0.45, metalness: 0.35 });
  const windowGlassMat = new THREE.MeshStandardMaterial({
    color: 0x38BDF8, emissive: 0x0EA5E9, emissiveIntensity: 0.62,
    roughness: 0.10, metalness: 0.25, transparent: true, opacity: 0.74,
  });
  const sunbeamMat = new THREE.MeshBasicMaterial({
    map: sunbeamTex, color: 0x7DD3FC, transparent: true, opacity: 0.18,
    blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide,
  });
  const coveLedMat = new THREE.MeshBasicMaterial({ color: 0xD2FF00 });
  const cyanCoveMat = new THREE.MeshBasicMaterial({ color: 0x38BDF8 });

  // --- DIORAMA PLINTH + SUBTLE ARCHITECTURAL BASE GRID ---
  const slab = new THREE.Mesh(
    new THREE.BoxGeometry(roomW + wallThick * 2 + 0.36, 0.34, roomD + wallThick * 2 + 0.36),
    new THREE.MeshStandardMaterial({ color: 0x0A0D14, roughness: 0.7, metalness: 0.3 })
  );
  slab.position.set(0, -0.175, 0);
  slab.receiveShadow = true;
  scene.add(slab);

  const plinthGlow = new THREE.Mesh(
    new THREE.BoxGeometry(roomW + wallThick * 2 + 0.40, 0.028, roomD + wallThick * 2 + 0.40),
    new THREE.MeshBasicMaterial({ color: 0xD2FF00, transparent: true, opacity: 0.55 })
  );
  plinthGlow.position.set(0, -0.025, 0);
  scene.add(plinthGlow);

  const gridHelper = new THREE.GridHelper(Math.max(roomW, roomD) * 2.2, 34, 0x1E293B, 0x0F172A);
  gridHelper.position.y = -0.35;
  scene.add(gridHelper);

  const floorMesh = new THREE.Mesh(new THREE.PlaneGeometry(roomW, roomD), floorMat);
  floorMesh.rotation.x = -Math.PI / 2;
  floorMesh.receiveShadow = true;
  scene.add(floorMesh);

  // --- WALL & CEILING CUTAWAY GROUPS ---
  const frontWallGroup = new THREE.Group();
  const backWallGroup = new THREE.Group();
  const leftWallGroup = new THREE.Group();
  const rightWallGroup = new THREE.Group();
  const ceilingSlabGroup = new THREE.Group();
  const ceilingFixturesGroup = new THREE.Group();
  scene.add(frontWallGroup, backWallGroup, leftWallGroup, rightWallGroup, ceilingSlabGroup, ceilingFixturesGroup);

  function addWallBlock(group, w, h, d, x, y, z, mat) {
    const wall = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), mat);
    wall.position.set(x, y, z);
    wall.receiveShadow = true;
    wall.castShadow = true;
    group.add(wall);
    const cap = new THREE.Mesh(new THREE.BoxGeometry(w + 0.01, 0.045, d + 0.01), wallCapMat);
    cap.position.set(x, y + h / 2 + 0.022, z);
    group.add(cap);
  }

  // Front Wall (-Z) with Acoustic Walnut Wood-Slat Paneling & Cove LEDs
  addWallBlock(frontWallGroup, roomW + wallThick * 2, roomH, wallThick, 0, roomH / 2, -roomD / 2 - wallThick / 2, accentWallMat);
  const bbFront = new THREE.Mesh(new THREE.BoxGeometry(roomW, 0.16, 0.03), baseboardMat);
  bbFront.position.set(0, 0.08, -roomD / 2 + 0.015);
  frontWallGroup.add(bbFront);

  // Acoustic Vertical Walnut Louvers flanking the front wall
  const slatMat = new THREE.MeshStandardMaterial({
    map: walnutWood.diff, bumpMap: walnutWood.bump, bumpScale: 0.01, roughness: 0.55, metalness: 0.08,
  });
  const boardW = Math.min(roomW - 2.6, 6.4);
  const slatZoneStart = boardW / 2 + 0.35;
  for (let side of [-1, 1]) {
    for (let sx = slatZoneStart; sx < roomW / 2 - 0.28; sx += 0.16) {
      const slat = new THREE.Mesh(new THREE.BoxGeometry(0.065, roomH - 0.38, 0.075), slatMat);
      slat.position.set(side * sx, roomH / 2 + 0.04, -roomD / 2 + 0.04);
      slat.castShadow = true;
      frontWallGroup.add(slat);
    }
  }
  // Top Architectural Cove LED Strip along Front Wall
  const frontCoveLed = new THREE.Mesh(new THREE.BoxGeometry(roomW - 0.4, 0.028, 0.03), cyanCoveMat);
  frontCoveLed.position.set(0, roomH - 0.10, -roomD / 2 + 0.04);
  frontWallGroup.add(frontCoveLed);

  // Back Wall (+Z)
  addWallBlock(backWallGroup, roomW + wallThick * 2, roomH, wallThick, 0, roomH / 2, roomD / 2 + wallThick / 2, wallMat);
  const bbBack = new THREE.Mesh(new THREE.BoxGeometry(roomW, 0.16, 0.03), baseboardMat);
  bbBack.position.set(0, 0.08, roomD / 2 - 0.015);
  backWallGroup.add(bbBack);

  // Right Wall (+X)
  addWallBlock(rightWallGroup, wallThick, roomH, roomD, roomW / 2 + wallThick / 2, roomH / 2, 0, wallMat);
  const bbRight = new THREE.Mesh(new THREE.BoxGeometry(0.03, 0.16, roomD), baseboardMat);
  bbRight.position.set(roomW / 2 - 0.015, 0.08, 0);
  rightWallGroup.add(bbRight);

  // Left Wall (-X) with 3D Recessed Windows, Louver Blinds & Volumetric Sunbeams
  addWallBlock(leftWallGroup, wallThick, roomH, roomD, -roomW / 2 - wallThick / 2, roomH / 2, 0, wallMat);
  const bbLeft = new THREE.Mesh(new THREE.BoxGeometry(0.03, 0.16, roomD), baseboardMat);
  bbLeft.position.set(-roomW / 2 + 0.015, 0.08, 0);
  leftWallGroup.add(bbLeft);

  const winFrameMat = new THREE.MeshStandardMaterial({ color: 0x1D2432, roughness: 0.35, metalness: 0.72 });
  const blindMat = new THREE.MeshStandardMaterial({ color: 0x334155, roughness: 0.48, metalness: 0.35 });
  const numWindows = Math.max(2, Math.min(4, Math.floor(roomD / 3.4)));
  for (let i = 0; i < numWindows; i++) {
    const wz = -roomD * 0.32 + (i * (roomD * 0.64)) / Math.max(1, numWindows - 1);
    const winW = 2.08, winH = 1.74, winY = 2.45;

    const sill = new THREE.Mesh(new THREE.BoxGeometry(0.25, 0.07, winW + 0.18), winFrameMat);
    sill.position.set(-roomW / 2 + 0.10, winY - winH / 2 - 0.02, wz);
    sill.castShadow = true;
    leftWallGroup.add(sill);

    const topFrame = new THREE.Mesh(new THREE.BoxGeometry(0.18, 0.07, winW + 0.14), winFrameMat);
    topFrame.position.set(-roomW / 2 + 0.07, winY + winH / 2 + 0.02, wz);
    leftWallGroup.add(topFrame);

    [-winW / 2 - 0.03, 0, winW / 2 + 0.03].forEach(oz => {
      const jamb = new THREE.Mesh(new THREE.BoxGeometry(0.16, winH, 0.07), winFrameMat);
      jamb.position.set(-roomW / 2 + 0.06, winY, wz + oz);
      leftWallGroup.add(jamb);
    });

    const glass = new THREE.Mesh(new THREE.PlaneGeometry(winW, winH), windowGlassMat);
    glass.position.set(-roomW / 2 + 0.02, winY, wz);
    glass.rotation.y = Math.PI / 2;
    leftWallGroup.add(glass);

    for (let s = 0; s < 5; s++) {
      const slat = new THREE.Mesh(new THREE.BoxGeometry(0.06, 0.015, winW - 0.04), blindMat);
      slat.position.set(-roomW / 2 + 0.09, winY + winH / 2 - 0.11 - s * 0.075, wz);
      slat.rotation.z = 0.25;
      leftWallGroup.add(slat);
    }

    const beamLen = Math.min(5.4, roomW * 0.50);
    const beam = new THREE.Mesh(new THREE.PlaneGeometry(winW * 0.94, beamLen), sunbeamMat);
    beam.position.set(-roomW / 2 + beamLen * 0.42, winY - beamLen * 0.26, wz);
    beam.rotation.y = Math.PI / 2;
    beam.rotation.x = -0.95;
    leftWallGroup.add(beam);
  }

  // --- FLOATING SUNLIT DUST MOTES ---
  function makeBokehDotTex() {
    const c = document.createElement('canvas');
    c.width = 32; c.height = 32;
    const ctx = c.getContext('2d');
    const g = ctx.createRadialGradient(16, 16, 1, 16, 16, 16);
    g.addColorStop(0, 'rgba(255,255,255,1)');
    g.addColorStop(0.4, 'rgba(255,255,255,0.45)');
    g.addColorStop(1, 'rgba(255,255,255,0)');
    ctx.fillStyle = g;
    ctx.fillRect(0, 0, 32, 32);
    return new THREE.CanvasTexture(c);
  }
  const dustCount = 130;
  const dustPos = new Float32Array(dustCount * 3);
  const dustBase = [];
  for (let i = 0; i < dustCount; i++) {
    const dx = -roomW * 0.46 + Math.random() * roomW * 0.72;
    const dy = 0.65 + Math.random() * (roomH - 1.1);
    const dz = -roomD * 0.40 + Math.random() * roomD * 0.80;
    dustPos[i * 3] = dx; dustPos[i * 3 + 1] = dy; dustPos[i * 3 + 2] = dz;
    dustBase.push({ x: dx, y: dy, z: dz, ph: Math.random() * Math.PI * 2, sp: 0.25 + Math.random() * 0.45 });
  }
  const dustGeo = new THREE.BufferGeometry();
  dustGeo.setAttribute('position', new THREE.BufferAttribute(dustPos, 3));
  const dustMat = new THREE.PointsMaterial({
    size: 0.075, map: makeBokehDotTex(), color: 0xBAE6FD,
    transparent: true, opacity: 0.52, blending: THREE.AdditiveBlending, depthWrite: false,
  });
  const dustPoints = new THREE.Points(dustGeo, dustMat);
  scene.add(dustPoints);

  // --- RIGHT WALL CAMPUS PROPS (Door, Notice Board, Split ACs) ---
  const doorGrp = new THREE.Group();
  doorGrp.add(new THREE.Mesh(new THREE.BoxGeometry(0.10, 2.42, 1.32), winFrameMat));
  doorGrp.children[0].position.y = 1.21;
  const doorPanel = new THREE.Mesh(
    new THREE.BoxGeometry(0.06, 2.34, 1.18),
    new THREE.MeshStandardMaterial({ map: walnutWood.diff, bumpMap: walnutWood.bump, bumpScale: 0.01, roughness: 0.5 })
  );
  doorPanel.position.set(-0.025, 1.17, 0);
  doorGrp.add(doorPanel);
  const doorGlass = new THREE.Mesh(new THREE.BoxGeometry(0.07, 0.72, 0.20), windowGlassMat);
  doorGlass.position.set(-0.028, 1.58, 0.22);
  doorGrp.add(doorGlass);
  const doorHandle = new THREE.Mesh(
    new THREE.CylinderGeometry(0.014, 0.014, 0.16, 8),
    new THREE.MeshStandardMaterial({ color: 0xCBD5E1, roughness: 0.2, metalness: 0.9 })
  );
  doorHandle.position.set(-0.08, 1.05, -0.42);
  doorGrp.add(doorHandle);
  doorGrp.position.set(roomW / 2 - 0.02, 0, -roomD / 2 + 1.55);
  rightWallGroup.add(doorGrp);

  const nbGrp = new THREE.Group();
  nbGrp.add(new THREE.Mesh(new THREE.BoxGeometry(0.06, 1.18, 1.56), winFrameMat));
  const nbContent = new THREE.Mesh(
    new THREE.PlaneGeometry(1.44, 1.06),
    new THREE.MeshStandardMaterial({ map: makeNoticeBoardTex(), roughness: 0.28, metalness: 0.1 })
  );
  nbContent.position.set(-0.036, 0, 0);
  nbContent.rotation.y = -Math.PI / 2;
  nbGrp.add(nbContent);
  nbGrp.position.set(roomW / 2 - 0.03, 1.82, -roomD / 2 + 3.45);
  rightWallGroup.add(nbGrp);

  const acBodyMat = new THREE.MeshStandardMaterial({ color: 0xE2E8F0, roughness: 0.32, metalness: 0.18 });
  const acVentsMat = new THREE.MeshStandardMaterial({ color: 0x1E293B, roughness: 0.6 });
  [-roomD * 0.15, roomD * 0.22].forEach(az => {
    const ac = new THREE.Group();
    ac.add(new THREE.Mesh(new THREE.BoxGeometry(0.26, 0.34, 1.28), acBodyMat));
    const vent = new THREE.Mesh(new THREE.BoxGeometry(0.27, 0.08, 1.14), acVentsMat);
    vent.position.set(-0.01, -0.10, 0);
    ac.add(vent);
    const led = new THREE.Mesh(new THREE.BoxGeometry(0.02, 0.025, 0.07), new THREE.MeshBasicMaterial({ color: 0x38BDF8 }));
    led.position.set(-0.135, 0.04, -0.45);
    ac.add(led);
    ac.position.set(roomW / 2 - 0.14, roomH - 0.68, az);
    rightWallGroup.add(ac);
  });

  // --- FRONT WALL CHALKBOARD, CHALK TRAY, LIVE DIGITAL CLOCK & CCTV ---
  const boardH = 2.15;
  const boardFrame = new THREE.Mesh(
    new THREE.BoxGeometry(boardW + 0.24, boardH + 0.24, 0.08),
    new THREE.MeshStandardMaterial({ map: walnutWood.diff, roughness: 0.52 })
  );
  boardFrame.position.set(0, 2.22, -roomD / 2 + 0.04);
  frontWallGroup.add(boardFrame);

  const boardMesh = new THREE.Mesh(
    new THREE.PlaneGeometry(boardW, boardH),
    new THREE.MeshStandardMaterial({ map: makeChalkboardTexture(), roughness: 0.78 })
  );
  boardMesh.position.set(0, 2.22, -roomD / 2 + 0.085);
  frontWallGroup.add(boardMesh);

  const chalkTray = new THREE.Mesh(
    new THREE.BoxGeometry(boardW + 0.16, 0.045, 0.14),
    new THREE.MeshStandardMaterial({ color: 0x3F2E21, roughness: 0.45 })
  );
  chalkTray.position.set(0, 2.22 - boardH / 2 - 0.12, -roomD / 2 + 0.11);
  frontWallGroup.add(chalkTray);

  const duster = new THREE.Mesh(
    new THREE.BoxGeometry(0.18, 0.045, 0.06),
    new THREE.MeshStandardMaterial({ color: 0x8C5A32, roughness: 0.7 })
  );
  duster.position.set(-0.85, 2.22 - boardH / 2 - 0.075, -roomD / 2 + 0.12);
  frontWallGroup.add(duster);

  [0.25, 0.42, 0.56].forEach((cx, i) => {
    const chalk = new THREE.Mesh(
      new THREE.CylinderGeometry(0.008, 0.008, 0.09, 6),
      new THREE.MeshBasicMaterial({ color: i === 1 ? 0xD2FF00 : 0xF8FAFC })
    );
    chalk.rotation.z = Math.PI / 2;
    chalk.position.set(cx, 2.22 - boardH / 2 - 0.09, -roomD / 2 + 0.12);
    frontWallGroup.add(chalk);
  });

  // Live Digital Exam Countdown Clock
  const clockCanvas = document.createElement('canvas');
  clockCanvas.width = 512; clockCanvas.height = 128;
  const clockCtx = clockCanvas.getContext('2d');
  const clockTex = new THREE.CanvasTexture(clockCanvas);
  let examSecsLeft = 2 * 3600 + 44 * 60 + 55;

  function updateDigitalClock() {
    clockCtx.fillStyle = '#06080E';
    clockCtx.fillRect(0, 0, 512, 128);
    clockCtx.strokeStyle = 'rgba(210, 255, 0, 0.65)';
    clockCtx.lineWidth = 4;
    clockCtx.strokeRect(4, 4, 504, 120);

    const hrs = String(Math.floor(examSecsLeft / 3600)).padStart(2, '0');
    const mins = String(Math.floor((examSecsLeft % 3600) / 60)).padStart(2, '0');
    const secs = String(examSecsLeft % 60).padStart(2, '0');

    clockCtx.fillStyle = '#38BDF8';
    clockCtx.font = 'bold 20px monospace';
    clockCtx.textAlign = 'left';
    clockCtx.fillText('TIME REMAINING', 24, 42);

    clockCtx.fillStyle = '#D2FF00';
    clockCtx.font = 'bold 54px monospace';
    clockCtx.textAlign = 'right';
    clockCtx.fillText(`${hrs}:${mins}:${secs}`, 488, 86);

    clockCtx.fillStyle = '#94A3B8';
    clockCtx.font = 'bold 18px monospace';
    clockCtx.textAlign = 'left';
    clockCtx.fillText(`${DATA.slot.slot_id || 'LIVE'} • ACTIVE`, 24, 92);

    clockTex.needsUpdate = true;
    examSecsLeft = Math.max(0, examSecsLeft - 1);
  }
  updateDigitalClock();

  const clockBox = new THREE.Mesh(
    new THREE.BoxGeometry(1.82, 0.45, 0.10),
    new THREE.MeshStandardMaterial({ color: 0x0D111A, roughness: 0.35, metalness: 0.65 })
  );
  clockBox.position.set(0, 3.76, -roomD / 2 + 0.05);
  frontWallGroup.add(clockBox);

  const clockScreen = new THREE.Mesh(new THREE.PlaneGeometry(1.72, 0.37), new THREE.MeshBasicMaterial({ map: clockTex }));
  clockScreen.position.set(0, 3.76, -roomD / 2 + 0.105);
  frontWallGroup.add(clockScreen);

  // Corner CCTV Camera
  const cctvGrp = new THREE.Group();
  cctvGrp.add(new THREE.Mesh(new THREE.BoxGeometry(0.05, 0.05, 0.24), winFrameMat));
  const cctvBody = new THREE.Mesh(
    new THREE.CylinderGeometry(0.055, 0.065, 0.24, 12),
    new THREE.MeshStandardMaterial({ color: 0xCBD5E1, roughness: 0.32, metalness: 0.45 })
  );
  cctvBody.rotation.x = Math.PI / 2;
  cctvBody.position.set(0, -0.04, 0.14);
  cctvGrp.add(cctvBody);
  const cctvLens = new THREE.Mesh(
    new THREE.CylinderGeometry(0.042, 0.042, 0.04, 12),
    new THREE.MeshStandardMaterial({ color: 0x050608, roughness: 0.1, metalness: 0.9 })
  );
  cctvLens.rotation.x = Math.PI / 2;
  cctvLens.position.set(0, -0.04, 0.26);
  cctvGrp.add(cctvLens);
  const cctvLedMat = new THREE.MeshBasicMaterial({ color: 0xEF4444 });
  const cctvLed = new THREE.Mesh(new THREE.SphereGeometry(0.013, 8, 8), cctvLedMat);
  cctvLed.position.set(0.032, -0.015, 0.265);
  cctvGrp.add(cctvLed);
  cctvGrp.position.set(roomW / 2 - 0.55, roomH - 0.42, -roomD / 2 + 0.14);
  cctvGrp.rotation.set(0.32, -0.58, 0);
  frontWallGroup.add(cctvGrp);

  // --- CEILING BEAMS, PENDANT LEDS, FANS & PROJECTOR ---
  const ceilingSlab = new THREE.Mesh(
    new THREE.PlaneGeometry(roomW, roomD),
    new THREE.MeshStandardMaterial({ color: 0x131722, roughness: 0.92, side: THREE.FrontSide })
  );
  ceilingSlab.position.set(0, roomH, 0);
  ceilingSlab.rotation.x = Math.PI / 2;
  ceilingSlabGroup.add(ceilingSlab);

  const beamMat = new THREE.MeshStandardMaterial({ color: 0x1A202E, roughness: 0.5, metalness: 0.5 });
  const ledStripMat = new THREE.MeshBasicMaterial({ color: 0xFFF7E6 });
  const fanRotors = [];

  for (let bz of [-roomD * 0.20, roomD * 0.18]) {
    const beam = new THREE.Mesh(new THREE.BoxGeometry(roomW - 0.2, 0.12, 0.16), beamMat);
    beam.position.set(0, roomH - 0.08, bz);
    ceilingFixturesGroup.add(beam);

    const ledHousing = new THREE.Mesh(new THREE.BoxGeometry(roomW * 0.58, 0.04, 0.10), winFrameMat);
    ledHousing.position.set(0, roomH - 0.22, bz);
    ceilingFixturesGroup.add(ledHousing);

    const ledDiffuser = new THREE.Mesh(new THREE.PlaneGeometry(roomW * 0.56, 0.08), ledStripMat);
    ledDiffuser.position.set(0, roomH - 0.242, bz);
    ledDiffuser.rotation.x = Math.PI / 2;
    ceilingFixturesGroup.add(ledDiffuser);

    [-roomW * 0.26, roomW * 0.26].forEach(fx => {
      const fanGrp = new THREE.Group();
      const rod = new THREE.Mesh(new THREE.CylinderGeometry(0.018, 0.018, 0.42, 8), winFrameMat);
      rod.position.y = -0.21;
      fanGrp.add(rod);

      const rotor = new THREE.Group();
      rotor.position.y = -0.43;
      const hub = new THREE.Mesh(
        new THREE.CylinderGeometry(0.11, 0.11, 0.06, 16),
        new THREE.MeshStandardMaterial({ color: 0x272D3C, roughness: 0.3, metalness: 0.8 })
      );
      rotor.add(hub);
      const bladeMat = new THREE.MeshStandardMaterial({ color: 0x334155, roughness: 0.38, metalness: 0.55 });
      for (let b = 0; b < 3; b++) {
        const blade = new THREE.Mesh(new THREE.BoxGeometry(0.58, 0.012, 0.10), bladeMat);
        const ang = (b * Math.PI * 2) / 3;
        blade.position.set(Math.cos(ang) * 0.34, 0, Math.sin(ang) * 0.34);
        blade.rotation.y = -ang;
        blade.rotation.x = 0.14;
        rotor.add(blade);
      }
      fanGrp.add(rotor);
      fanGrp.position.set(fx, roomH - 0.10, bz);
      ceilingFixturesGroup.add(fanGrp);
      fanRotors.push(rotor);
    });
  }

  // Ceiling Projector + Glowing Beam
  const projGrp = new THREE.Group();
  const projRod = new THREE.Mesh(new THREE.CylinderGeometry(0.02, 0.02, 0.44, 8), winFrameMat);
  projRod.position.y = -0.22;
  projGrp.add(projRod);
  const projBody = new THREE.Mesh(
    new THREE.BoxGeometry(0.42, 0.13, 0.34),
    new THREE.MeshStandardMaterial({ color: 0xE2E8F0, roughness: 0.28, metalness: 0.38 })
  );
  projBody.position.y = -0.46;
  projGrp.add(projBody);
  const projLens = new THREE.Mesh(
    new THREE.CylinderGeometry(0.038, 0.044, 0.05, 12),
    new THREE.MeshBasicMaterial({ color: 0x7DD3FC })
  );
  projLens.rotation.x = Math.PI / 2;
  projLens.position.set(0.08, -0.46, -0.18);
  projGrp.add(projLens);

  const projDist = Math.max(2.6, roomD * 0.28);
  const projConeMat = new THREE.MeshBasicMaterial({
    color: 0x38BDF8, transparent: true, opacity: 0.06,
    blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide,
  });
  const projCone = new THREE.Mesh(new THREE.ConeGeometry(1.15, projDist, 24, 1, true), projConeMat);
  projCone.position.set(0.05, -0.98, -0.2 - projDist * 0.48);
  projCone.rotation.x = -Math.PI / 2 + 0.36;
  projGrp.add(projCone);
  projGrp.position.set(0, roomH - 0.05, -roomD / 2 + projDist + 0.4);
  ceilingFixturesGroup.add(projGrp);

  // --- FRONT DAIS, LECTURER PODIUM & INVIGILATOR DESK ---
  const daisW = Math.min(roomW - 1.4, 7.2);
  const dais = new THREE.Mesh(
    new THREE.BoxGeometry(daisW, 0.18, 2.10),
    new THREE.MeshStandardMaterial({ map: walnutWood.diff, bumpMap: walnutWood.bump, bumpScale: 0.01, roughness: 0.58 })
  );
  dais.position.set(0, 0.09, -roomD / 2 + 1.10);
  dais.receiveShadow = true;
  dais.castShadow = true;
  scene.add(dais);

  const daisLed = new THREE.Mesh(new THREE.BoxGeometry(daisW - 0.1, 0.026, 0.022), coveLedMat);
  daisLed.position.set(0, 0.022, -roomD / 2 + 2.16);
  scene.add(daisLed);

  const podiumGrp = new THREE.Group();
  const podCol = new THREE.Mesh(
    new THREE.BoxGeometry(0.42, 1.04, 0.34),
    new THREE.MeshStandardMaterial({ map: walnutWood.diff, roughness: 0.52 })
  );
  podCol.position.y = 0.52;
  podCol.castShadow = true;
  podiumGrp.add(podCol);
  const podTop = new THREE.Mesh(
    new THREE.BoxGeometry(0.62, 0.045, 0.46),
    new THREE.MeshStandardMaterial({ color: 0x1A202E, roughness: 0.35, metalness: 0.45 })
  );
  podTop.position.set(0, 1.06, 0.02);
  podTop.rotation.x = 0.24;
  podiumGrp.add(podTop);
  const micStem = new THREE.Mesh(
    new THREE.CylinderGeometry(0.006, 0.008, 0.24, 6),
    new THREE.MeshStandardMaterial({ color: 0xCBD5E1, metalness: 0.9, roughness: 0.2 })
  );
  micStem.position.set(0.18, 1.18, 0.08);
  micStem.rotation.x = -0.35;
  podiumGrp.add(micStem);
  podiumGrp.position.set(-daisW * 0.35, 0.18, -roomD / 2 + 1.44);
  scene.add(podiumGrp);

  const invDeskGrp = new THREE.Group();
  const invTop = new THREE.Mesh(
    createRoundedBoxGeo(1.76, 0.06, 0.82, 0.06),
    new THREE.MeshPhysicalMaterial({ map: walnutWood.diff, bumpMap: walnutWood.bump, bumpScale: 0.01, roughness: 0.42, clearcoat: 0.35 })
  );
  invTop.position.set(0, 0.80, 0);
  invTop.castShadow = true;
  invDeskGrp.add(invTop);

  const invBody = new THREE.Mesh(
    new THREE.BoxGeometry(1.58, 0.74, 0.66),
    new THREE.MeshStandardMaterial({ color: 0x201814, roughness: 0.68 })
  );
  invBody.position.set(0, 0.39, 0);
  invBody.castShadow = true;
  invDeskGrp.add(invBody);

  const lapBase = new THREE.Mesh(
    new THREE.BoxGeometry(0.36, 0.016, 0.24),
    new THREE.MeshStandardMaterial({ color: 0x94A3B8, roughness: 0.22, metalness: 0.88 })
  );
  lapBase.position.set(-0.34, 0.838, 0.06);
  invDeskGrp.add(lapBase);

  const lapLid = new THREE.Group();
  lapLid.position.set(-0.34, 0.846, 0.18);
  lapLid.rotation.x = -0.32;
  const lidBack = new THREE.Mesh(
    new THREE.BoxGeometry(0.36, 0.23, 0.012),
    new THREE.MeshStandardMaterial({ color: 0x64748B, roughness: 0.22, metalness: 0.88 })
  );
  lidBack.position.set(0, 0.115, 0);
  lapLid.add(lidBack);
  const lidScreen = new THREE.Mesh(new THREE.PlaneGeometry(0.33, 0.20), new THREE.MeshBasicMaterial({ map: makeLaptopScreenTex() }));
  lidScreen.position.set(0, 0.115, -0.008);
  lidScreen.rotation.y = Math.PI;
  lapLid.add(lidScreen);
  invDeskGrp.add(lapLid);

  const folder = new THREE.Mesh(
    new THREE.BoxGeometry(0.34, 0.022, 0.25),
    new THREE.MeshStandardMaterial({ color: 0xD2FF00, roughness: 0.42 })
  );
  folder.position.set(0.32, 0.84, 0.04);
  folder.rotation.y = -0.14;
  invDeskGrp.add(folder);

  invDeskGrp.position.set(0.15, 0.18, -roomD / 2 + 1.40);
  scene.add(invDeskGrp);

  // --- FLOATING SPRITES ---
  function createLabelSprite(branch, studentId, seatId, accentHex, bgHex, fgHex, isPwd, isChanged, dimmed, mode) {
    const c = document.createElement('canvas');
    c.width = 420; c.height = 128;
    const ctx = c.getContext('2d');
    ctx.globalAlpha = dimmed ? 0.22 : 0.98;

    const pillW = mode === 'branch' ? 205 : 396;
    const pillH = mode === 'branch' ? 74 : 106;
    const px = (c.width - pillW) / 2;
    const py = (c.height - pillH) / 2;

    roundRectPath(ctx, px, py, pillW, pillH, 24);
    ctx.fillStyle = 'rgba(7, 9, 14, 0.92)';
    ctx.fill();
    ctx.lineWidth = isChanged ? 6 : 4;
    ctx.strokeStyle = isChanged ? '#D2FF00' : accentHex;
    ctx.stroke();

    if (mode === 'branch') {
      ctx.fillStyle = fgHex;
      ctx.font = '800 38px Menlo, monospace';
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.fillText(branch + (isPwd ? ' ♿' : ''), c.width / 2, c.height / 2 + 2);
    } else {
      roundRectPath(ctx, px + 14, py + 18, 118, pillH - 36, 16);
      ctx.fillStyle = bgHex;
      ctx.fill();
      ctx.lineWidth = 3;
      ctx.strokeStyle = accentHex;
      ctx.stroke();

      ctx.fillStyle = fgHex;
      ctx.font = '800 30px Menlo, monospace';
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.fillText(branch, px + 73, py + pillH / 2 + 1);

      ctx.textAlign = 'left';
      ctx.fillStyle = '#FFFFFF';
      ctx.font = '800 29px sans-serif';
      ctx.fillText(studentId, px + 148, py + 39);

      ctx.fillStyle = isChanged ? '#D2FF00' : '#CBD5E1';
      ctx.font = '700 22px Menlo, monospace';
      let subLine = `SEAT ${seatId}`;
      if (isPwd) subLine += ' • PwD';
      if (isChanged) subLine += ' ⚡';
      ctx.fillText(subLine, px + 148, py + 76);
    }

    const tex = new THREE.CanvasTexture(c);
    tex.minFilter = THREE.LinearFilter;
    const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: tex, transparent: true, depthTest: true }));
    sp.scale.set(1.40, 0.42, 1);
    return sp;
  }

  function createStaffSprite(roleTag, personId, colorHex) {
    const c = document.createElement('canvas');
    c.width = 360; c.height = 96;
    const ctx = c.getContext('2d');
    roundRectPath(ctx, 18, 14, 324, 68, 18);
    ctx.fillStyle = 'rgba(10, 14, 24, 0.92)';
    ctx.fill();
    ctx.lineWidth = 4;
    ctx.strokeStyle = colorHex;
    ctx.stroke();
    ctx.fillStyle = colorHex;
    ctx.font = '800 23px Menlo, monospace';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText(`${roleTag}: ${personId}`, 180, 48);
    const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: new THREE.CanvasTexture(c), transparent: true }));
    sp.scale.set(1.50, 0.40, 1);
    return sp;
  }

  // --- FURNITURE, PROPS & AVATAR MATERIALS ---
  const deskTopGeo = createRoundedBoxGeo(1.18, 0.052, 0.62, 0.055);
  const deskLegGeo = new THREE.CylinderGeometry(0.022, 0.020, 0.72, 10);
  const deskTrayGeo = new THREE.BoxGeometry(0.96, 0.02, 0.36);
  const deskPanelGeo = new THREE.BoxGeometry(1.06, 0.32, 0.026);
  const deskPlateGeo = new THREE.PlaneGeometry(0.20, 0.075);
  const paperGeo = new THREE.BoxGeometry(0.31, 0.008, 0.23);
  const admitSlipGeo = new THREE.BoxGeometry(0.14, 0.006, 0.19);
  const calcGeo = new THREE.BoxGeometry(0.085, 0.016, 0.145);
  const bottleBodyGeo = new THREE.CylinderGeometry(0.032, 0.032, 0.21, 12);
  const bottleCapGeo = new THREE.CylinderGeometry(0.018, 0.020, 0.032, 10);
  const bagGeo = createRoundedBoxGeo(0.28, 0.34, 0.16, 0.055);

  const chairSeatGeo = createRoundedBoxGeo(0.46, 0.046, 0.44, 0.06);
  const chairBackGeo = createRoundedBoxGeo(0.45, 0.36, 0.042, 0.06);
  const chairLegGeo = new THREE.CylinderGeometry(0.016, 0.015, 0.44, 8);
  const shadowPlaneGeo = new THREE.PlaneGeometry(1.52, 1.52);

  const deskTopMat = new THREE.MeshPhysicalMaterial({
    map: oakWood.diff, bumpMap: oakWood.bump, bumpScale: 0.008,
    roughness: 0.38, metalness: 0.06, clearcoat: 0.28, clearcoatRoughness: 0.32,
  });
  const steelFrameMat = new THREE.MeshStandardMaterial({ color: 0x353D4F, roughness: 0.24, metalness: 0.86 });
  const chairShellMat = new THREE.MeshStandardMaterial({ color: 0x1F2636, roughness: 0.45, metalness: 0.20 });
  const paperMat = new THREE.MeshStandardMaterial({ color: 0xF8FAFC, roughness: 0.88 });
  const admitMat = new THREE.MeshStandardMaterial({ color: 0xFEF9C3, roughness: 0.85 });
  const calcMat = new THREE.MeshStandardMaterial({ color: 0x1E293B, roughness: 0.38, metalness: 0.28 });
  const penMat = new THREE.MeshStandardMaterial({ color: 0x38BDF8, roughness: 0.22, metalness: 0.45 });
  const bottleGlassMat = new THREE.MeshPhysicalMaterial({
    color: 0xBAE6FD, roughness: 0.06, metalness: 0.1, clearcoat: 1.0, transparent: true, opacity: 0.56,
  });
  const pantsMat = new THREE.MeshStandardMaterial({ color: 0x1E293B, roughness: 0.82 });
  const shoeMat = new THREE.MeshStandardMaterial({ color: 0x111318, roughness: 0.65 });
  const glassesMat = new THREE.MeshStandardMaterial({ color: 0xE2E8F0, roughness: 0.18, metalness: 0.92 });
  const contactShadowMat = new THREE.MeshBasicMaterial({
    map: contactShadowTex, transparent: true, depthWrite: false, opacity: 0.84,
  });

  const skinTones = [0xE0AC69, 0xC68642, 0xD49A6A, 0xA56B46, 0xF1C27D];
  const hairTones = [0x141418, 0x261B16, 0x3A2618, 0x1C1A1F];
  const bagTones = [0x1E3A5F, 0x2F3640, 0x3D2C2E, 0x1B4332, 0x312E81];

  // --- PATROLLING STAFF ---
  const staffMovers = [];
  function addStandingStaff(x, y, z, shirtHex, roleTag, personId, badgeHex, patrolAxis, patrolRange, phase) {
    const g = new THREE.Group();
    const legGeo = new THREE.CylinderGeometry(0.062, 0.054, 0.82, 12);
    const l1 = new THREE.Mesh(legGeo, pantsMat); l1.position.set(-0.09, 0.41, 0); l1.castShadow = true; g.add(l1);
    const l2 = new THREE.Mesh(legGeo, pantsMat); l2.position.set(0.09, 0.41, 0); l2.castShadow = true; g.add(l2);

    const torso = new THREE.Mesh(
      new THREE.CylinderGeometry(0.18, 0.15, 0.54, 14),
      new THREE.MeshStandardMaterial({ color: shirtHex, roughness: 0.68 })
    );
    torso.scale.set(1.12, 1, 0.72);
    torso.position.set(0, 1.07, 0);
    torso.castShadow = true;
    g.add(torso);

    const collar = new THREE.Mesh(
      new THREE.TorusGeometry(0.085, 0.018, 8, 16),
      new THREE.MeshStandardMaterial({ color: 0xE2E8F0, roughness: 0.7 })
    );
    collar.rotation.x = Math.PI / 2;
    collar.position.set(0, 1.34, 0);
    g.add(collar);

    const head = new THREE.Mesh(
      new THREE.SphereGeometry(0.128, 16, 16),
      new THREE.MeshStandardMaterial({ color: 0xD49A6A, roughness: 0.60 })
    );
    head.position.set(0, 1.49, 0);
    head.castShadow = true;
    g.add(head);

    const hair = new THREE.Mesh(
      new THREE.SphereGeometry(0.134, 14, 12, 0, Math.PI * 2, 0, Math.PI * 0.56),
      new THREE.MeshStandardMaterial({ color: 0x18181B, roughness: 0.85 })
    );
    hair.position.set(0, 1.50, -0.01);
    g.add(hair);

    const sp = createStaffSprite(roleTag, personId, badgeHex);
    sp.position.set(0, 1.94, 0);
    g.add(sp);

    g.position.set(x, y, z);
    scene.add(g);
    staffMovers.push({ group: g, baseX: x, baseZ: z, axis: patrolAxis, range: patrolRange, phase });
  }

  DATA.faculty.slice(0, 2).forEach((fid, idx) => {
    const fx = idx === 0 ? -1.15 : 1.55;
    addStandingStaff(fx, 0.18, -roomD / 2 + 1.25, 0x0F172A, 'INVIGILATOR', fid, '#D2FF00', 'x', 0.45, idx * 2.1);
  });
  DATA.tas.slice(0, 2).forEach((tid, idx) => {
    const tx = idx === 0 ? -roomW / 2 + 1.0 : roomW / 2 - 1.0;
    addStandingStaff(tx, 0, -roomD / 2 + frontZone + 1.1, 0x1E293B, 'TA', tid, '#38BDF8', 'z', 1.25, idx * 3.0 + 1.0);
  });

  // --- FOCUS SPOTLIGHT BEAM ---
  const focusSpotGrp = new THREE.Group();
  const focusCone = new THREE.Mesh(
    new THREE.CylinderGeometry(0.28, 0.78, 3.7, 28, 1, true),
    new THREE.MeshBasicMaterial({
      color: 0xD2FF00, transparent: true, opacity: 0.16,
      blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide,
    })
  );
  focusCone.position.y = 1.86;
  focusSpotGrp.add(focusCone);

  const focusFloorRing = new THREE.Mesh(
    new THREE.RingGeometry(0.65, 0.78, 36),
    new THREE.MeshBasicMaterial({ color: 0xD2FF00, side: THREE.DoubleSide, transparent: true, opacity: 0.95 })
  );
  focusFloorRing.rotation.x = -Math.PI / 2;
  focusFloorRing.position.y = 0.022;
  focusSpotGrp.add(focusFloorRing);
  focusSpotGrp.visible = false;
  scene.add(focusSpotGrp);

  // --- BUILD SEATS, DESK PLATES, PROPS, STUDENTS & SYNCED 2D MINI-MAP ---
  const interactiveMeshes = [];
  const labelEntries = [];
  const seatRecords = [];
  const seatById = {};
  const orderedOccupiedIds = [];
  const studentAnimators = [];
  const pulseRings = [];
  const mmCellsById = {};

  const firstRowZ = -roomD / 2 + frontZone + 0.65;
  const seatLookupRC = {};
  DATA.seats.forEach(s => { seatLookupRC[`${s.row}_${s.column}`] = s; });

  DATA.seats.forEach((seat, idx) => {
    const x = (seat.column - (nCols + 1) / 2) * colSpacing;
    const z = firstRowZ + (seat.row - 1) * rowSpacing;

    const unit = new THREE.Group();
    unit.position.set(x, 0, z);

    const cShadow = new THREE.Mesh(shadowPlaneGeo, contactShadowMat);
    cShadow.rotation.x = -Math.PI / 2;
    cShadow.position.set(0, 0.004, 0.16);
    unit.add(cShadow);

    const top = new THREE.Mesh(deskTopGeo, deskTopMat);
    top.position.set(0, 0.74, 0);
    top.castShadow = true;
    top.receiveShadow = true;
    unit.add(top);

    const tray = new THREE.Mesh(deskTrayGeo, steelFrameMat);
    tray.position.set(0, 0.61, -0.02);
    unit.add(tray);

    const panel = new THREE.Mesh(deskPanelGeo, steelFrameMat);
    panel.position.set(0, 0.54, -0.26);
    panel.castShadow = true;
    unit.add(panel);

    [[-0.53, -0.25], [0.53, -0.25], [-0.53, 0.25], [0.53, 0.25]].forEach(([lx, lz]) => {
      const leg = new THREE.Mesh(deskLegGeo, steelFrameMat);
      leg.position.set(lx, 0.36, lz);
      leg.castShadow = true;
      unit.add(leg);
    });

    const chairZ = 0.49;
    const cSeat = new THREE.Mesh(chairSeatGeo, chairShellMat);
    cSeat.position.set(0, 0.44, chairZ);
    cSeat.castShadow = true;
    unit.add(cSeat);

    const cBack = new THREE.Mesh(chairBackGeo, chairShellMat);
    cBack.position.set(0, 0.69, chairZ + 0.21);
    cBack.rotation.x = 0.08;
    cBack.castShadow = true;
    unit.add(cBack);

    [[-0.19, -0.18], [0.19, -0.18], [-0.19, 0.18], [0.19, 0.18]].forEach(([cx, cz]) => {
      const cLeg = new THREE.Mesh(chairLegGeo, steelFrameMat);
      cLeg.position.set(cx, 0.22, chairZ + cz);
      unit.add(cLeg);
    });

    if (seat.occupied) {
      const pal = DATA.palette[seat.department] || { bg: '#1E293B', fg: '#F8FAFC', accent: '#64748B' };
      const baseDimmed = Boolean(seat.dimmed);
      const branchColor = new THREE.Color(pal.accent);
      const shirtColor = baseDimmed ? branchColor.clone().lerp(new THREE.Color(0x3F3F46), 0.72) : branchColor.clone();

      // Printed Metallic Seat-ID Nameplate on Desk Surface
      const plateMesh = new THREE.Mesh(
        deskPlateGeo,
        new THREE.MeshBasicMaterial({ map: makeDeskPlateTex(seat.seat_id, pal.accent) })
      );
      plateMesh.rotation.x = -Math.PI / 2;
      plateMesh.position.set(0.43, 0.768, 0.21);
      unit.add(plateMesh);

      const paper = new THREE.Mesh(paperGeo, paperMat);
      paper.position.set(-0.04, 0.772, 0.04);
      paper.rotation.y = ((idx % 5) - 2) * 0.04;
      unit.add(paper);

      const pen = new THREE.Mesh(new THREE.CylinderGeometry(0.007, 0.007, 0.13, 6), penMat);
      pen.rotation.z = Math.PI / 2;
      pen.rotation.y = 0.35;
      pen.position.set(0.16, 0.775, 0.07);
      unit.add(pen);

      if (idx % 2 === 0) {
        const bx = idx % 4 === 0 ? 0.43 : -0.44;
        const bottle = new THREE.Mesh(bottleBodyGeo, bottleGlassMat);
        bottle.position.set(bx, 0.87, -0.14);
        unit.add(bottle);
        const cap = new THREE.Mesh(
          bottleCapGeo,
          new THREE.MeshStandardMaterial({ color: idx % 4 === 0 ? 0x38BDF8 : 0xD2FF00, roughness: 0.3 })
        );
        cap.position.set(bx, 0.99, -0.14);
        unit.add(cap);
      }
      if (idx % 3 === 1) {
        const calc = new THREE.Mesh(calcGeo, calcMat);
        calc.position.set(-0.34, 0.774, 0.08);
        calc.rotation.y = 0.18;
        unit.add(calc);
      }
      if (idx % 2 === 1) {
        const slip = new THREE.Mesh(admitSlipGeo, admitMat);
        slip.position.set(0.28, 0.770, 0.04);
        slip.rotation.y = -0.12;
        unit.add(slip);
      }
      if (idx % 3 === 0) {
        const bagSide = idx % 6 === 0 ? 0.46 : -0.46;
        const bag = new THREE.Mesh(
          bagGeo,
          new THREE.MeshStandardMaterial({ color: bagTones[idx % bagTones.length], roughness: 0.85 })
        );
        bag.position.set(bagSide, 0.17, chairZ + 0.02);
        bag.rotation.y = bagSide > 0 ? -0.3 : 0.3;
        bag.castShadow = true;
        unit.add(bag);
      }

      // Luminous Emissive Front Strip (glows cleanly under UnrealBloomPass)
      const stripMat = new THREE.MeshStandardMaterial({
        color: shirtColor,
        emissive: shirtColor,
        emissiveIntensity: baseDimmed ? 0.06 : 1.05,
        roughness: 0.3,
      });
      const strip = new THREE.Mesh(new THREE.BoxGeometry(1.06, 0.062, 0.034), stripMat);
      strip.position.set(0, 0.65, -0.27);
      unit.add(strip);

      // Rounded Student Avatar
      const studentGrp = new THREE.Group();
      const shirtMat = new THREE.MeshStandardMaterial({
        color: shirtColor, roughness: 0.66, transparent: true, opacity: baseDimmed ? 0.32 : 1.0,
      });
      const skinMat = new THREE.MeshStandardMaterial({
        color: skinTones[idx % skinTones.length], roughness: 0.58, transparent: true, opacity: baseDimmed ? 0.32 : 1.0,
      });
      const hairMat = new THREE.MeshStandardMaterial({
        color: hairTones[idx % hairTones.length], roughness: 0.82, transparent: true, opacity: baseDimmed ? 0.32 : 1.0,
      });
      const stuPantsMat = new THREE.MeshStandardMaterial({
        color: 0x1E293B, roughness: 0.85, transparent: true, opacity: baseDimmed ? 0.32 : 1.0,
      });

      const thighGeo = new THREE.CylinderGeometry(0.062, 0.056, 0.36, 10);
      const shinGeo = new THREE.CylinderGeometry(0.052, 0.044, 0.41, 10);
      [-0.095, 0.095].forEach(ox => {
        const th = new THREE.Mesh(thighGeo, stuPantsMat);
        th.rotation.x = Math.PI / 2;
        th.position.set(ox, 0.51, chairZ - 0.12);
        studentGrp.add(th);

        const shin = new THREE.Mesh(shinGeo, stuPantsMat);
        shin.position.set(ox, 0.25, chairZ - 0.27);
        studentGrp.add(shin);

        const shoe = new THREE.Mesh(new THREE.BoxGeometry(0.11, 0.055, 0.19), shoeMat);
        shoe.position.set(ox, 0.03, chairZ - 0.31);
        studentGrp.add(shoe);
      });

      const upperBody = new THREE.Group();
      upperBody.position.set(0, 0.55, chairZ + 0.02);

      const torso = new THREE.Mesh(new THREE.CylinderGeometry(0.175, 0.145, 0.44, 14), shirtMat);
      torso.scale.set(1.14, 1, 0.68);
      torso.position.set(0, 0.23, 0);
      torso.rotation.x = -0.14;
      torso.castShadow = !baseDimmed;
      upperBody.add(torso);

      const shoulders = new THREE.Mesh(new THREE.CylinderGeometry(0.092, 0.092, 0.40, 12), shirtMat);
      shoulders.rotation.z = Math.PI / 2;
      shoulders.position.set(0, 0.41, -0.02);
      upperBody.add(shoulders);

      const armGeo = new THREE.CylinderGeometry(0.044, 0.036, 0.41, 10);
      const leftArm = new THREE.Mesh(armGeo, shirtMat);
      leftArm.rotation.set(Math.PI / 2 - 0.26, 0, -0.18);
      leftArm.position.set(-0.18, 0.28, -0.20);
      upperBody.add(leftArm);

      const rightArmPivot = new THREE.Group();
      rightArmPivot.position.set(0.18, 0.38, -0.02);
      const rightArm = new THREE.Mesh(armGeo, shirtMat);
      rightArm.rotation.set(Math.PI / 2 - 0.26, 0, 0.18);
      rightArm.position.set(0, -0.10, -0.18);
      rightArmPivot.add(rightArm);
      upperBody.add(rightArmPivot);

      const headGrp = new THREE.Group();
      headGrp.position.set(0, 0.58, -0.05);

      const neck = new THREE.Mesh(new THREE.CylinderGeometry(0.044, 0.052, 0.09, 10), skinMat);
      neck.position.y = -0.11;
      headGrp.add(neck);

      const head = new THREE.Mesh(new THREE.SphereGeometry(0.125, 16, 16), skinMat);
      head.castShadow = !baseDimmed;
      headGrp.add(head);

      const hair = new THREE.Mesh(
        new THREE.SphereGeometry(0.132, 14, 12, 0, Math.PI * 2, 0, Math.PI * 0.58),
        hairMat
      );
      hair.position.set(0, 0.01, 0.015);
      hair.rotation.x = -0.16;
      headGrp.add(hair);

      if (idx % 3 === 2) {
        const bun = new THREE.Mesh(new THREE.SphereGeometry(0.055, 10, 10), hairMat);
        bun.position.set(0, 0.02, 0.135);
        headGrp.add(bun);
      }
      if (idx % 4 === 1) {
        [-0.044, 0.044].forEach(gx => {
          const rim = new THREE.Mesh(new THREE.TorusGeometry(0.028, 0.004, 6, 14), glassesMat);
          rim.position.set(gx, 0.005, -0.122);
          headGrp.add(rim);
        });
      }

      upperBody.add(headGrp);
      studentGrp.add(upperBody);
      unit.add(studentGrp);

      studentAnimators.push({
        rightArm: rightArmPivot, head: headGrp,
        phase: idx * 1.37, speed: 1.8 + (idx % 4) * 0.35,
      });

      if (seat.is_changed || (seat.requires_ground_floor && !baseDimmed)) {
        const ringColor = seat.is_changed ? 0xD2FF00 : 0x38BDF8;
        const ring = new THREE.Mesh(
          new THREE.RingGeometry(0.58, 0.67, 28),
          new THREE.MeshBasicMaterial({ color: ringColor, side: THREE.DoubleSide, transparent: true, opacity: 0.90 })
        );
        ring.rotation.x = -Math.PI / 2;
        ring.position.set(0, 0.016, 0.2);
        unit.add(ring);
        if (seat.is_changed) pulseRings.push(ring);
      }

      const stemMat = new THREE.MeshBasicMaterial({
        color: pal.accent, transparent: true, opacity: baseDimmed ? 0.14 : 0.68,
      });
      const stem = new THREE.Mesh(new THREE.CylinderGeometry(0.007, 0.007, 0.20, 6), stemMat);
      stem.position.set(0, 1.40, chairZ - 0.04);
      unit.add(stem);

      const pinDot = new THREE.Mesh(
        new THREE.SphereGeometry(0.058, 12, 12),
        new THREE.MeshBasicMaterial({ color: seat.is_changed ? 0xD2FF00 : pal.accent, transparent: true, opacity: baseDimmed ? 0.22 : 0.98 })
      );
      pinDot.position.set(0, 1.52, chairZ - 0.04);
      unit.add(pinDot);

      const spriteFull = createLabelSprite(
        seat.department, seat.student_id, seat.seat_id,
        pal.accent, pal.bg, pal.fg,
        Boolean(seat.requires_ground_floor), Boolean(seat.is_changed), baseDimmed, 'full'
      );
      spriteFull.position.set(0, 1.66, chairZ - 0.04);
      unit.add(spriteFull);

      const spriteBranch = createLabelSprite(
        seat.department, seat.student_id, seat.seat_id,
        pal.accent, pal.bg, pal.fg,
        Boolean(seat.requires_ground_floor), Boolean(seat.is_changed), baseDimmed, 'branch'
      );
      spriteBranch.position.set(0, 1.66, chairZ - 0.04);
      spriteBranch.visible = false;
      unit.add(spriteBranch);

      const worldPos = new THREE.Vector3(x, 0.95, z + 0.18);
      const labelEntry = { full: spriteFull, branch: spriteBranch, stem, pinDot, worldPos, baseDimmed, seatKey: seat.seat_id, dept: seat.department };
      labelEntries.push(labelEntry);

      const hitBox = new THREE.Mesh(
        new THREE.BoxGeometry(1.26, 1.84, 1.20),
        new THREE.MeshBasicMaterial({ visible: false })
      );
      hitBox.position.set(0, 0.9, 0.22);
      hitBox.userData = { seat, pal, x, z, labelEntry };
      unit.add(hitBox);
      interactiveMeshes.push(hitBox);

      const rec = {
        seatId: seat.seat_id,
        dept: seat.department,
        baseDimmed,
        mats: [shirtMat, skinMat, hairMat, stuPantsMat],
        stripMat,
        labelEntry,
        hitBox,
      };
      seatRecords.push(rec);
      seatById[seat.seat_id] = rec;
      orderedOccupiedIds.push(seat.seat_id);
    }

    scene.add(unit);
  });

  // --- BUILD INTERACTIVE 2D MINI-MAP ---
  const mmGrid = document.getElementById('minimapGrid');
  mmGrid.style.gridTemplateColumns = `repeat(${nCols}, 1fr)`;
  for (let r = 1; r <= nRows; r++) {
    for (let c = 1; c <= nCols; c++) {
      const s = seatLookupRC[`${r}_${c}`];
      const cell = document.createElement('div');
      if (s && s.occupied) {
        const pal = DATA.palette[s.department] || { bg: '#1E293B', fg: '#F8FAFC', accent: '#64748B' };
        cell.className = 'mm-cell occ' + (s.dimmed ? ' dim' : '');
        cell.style.background = pal.bg;
        cell.style.color = pal.fg;
        cell.style.borderColor = s.is_changed ? '#D2FF00' : pal.accent;
        cell.textContent = s.department.slice(0, 3);
        cell.title = `${s.student_id} • ${s.department} • Seat ${s.seat_id} (${s.exam_id})`;
        cell.onclick = () => focusSeatById(s.seat_id);
        mmCellsById[s.seat_id] = cell;
      } else {
        cell.className = 'mm-cell empty';
        cell.textContent = '·';
      }
      mmGrid.appendChild(cell);
    }
  }

  // --- CAMERA STATE, WALK MODE & GUI CONTROLS ---
  const baseRadius = Math.max(roomW, roomD) * 1.12;
  const target = new THREE.Vector3(0, 0.78, 0.15);
  const desiredTarget = target.clone();
  const spherical = { theta: 0.64, phi: 1.00, radius: baseRadius };
  const desired = { theta: 0.64, phi: 1.00, radius: baseRadius };

  let autoTour = false;
  let walkMode = false;
  let walkYaw = 0, walkPitch = -0.10;
  const walkPos = new THREE.Vector3(0, 1.65, -roomD / 2 + 2.4);
  const keysPressed = {};

  let labelMode = 'smart';
  let currentMood = 'obsidian';
  let fanSpeedMult = 1.0;
  let sunbeamMult = 1.0;
  let baseSunOpacity = 0.18;
  const layers = { walls: true, ceiling: true, dust: true, motion: true };

  let focusedSeatId = null;
  let hoveredSeatId = null;
  let lockedSeat = null;

  function applySeatVisualStates() {
    seatRecords.forEach(rec => {
      const isFocused = focusedSeatId && rec.seatId === focusedSeatId;
      const branchDim = activeBranchFilter && rec.dept !== activeBranchFilter;
      const dimmed = focusedSeatId ? !isFocused : (branchDim || rec.baseDimmed);
      const op = dimmed ? 0.20 : 1.0;
      rec.mats.forEach(m => { m.opacity = op; });
      rec.stripMat.emissiveIntensity = isFocused ? 1.85 : (dimmed ? 0.05 : 1.05);

      const cell = mmCellsById[rec.seatId];
      if (cell) {
        cell.classList.toggle('active', Boolean(isFocused));
        cell.classList.toggle('dim', Boolean(dimmed));
      }
    });
  }

  window.filterByBranch = function(branch) {
    activeBranchFilter = (activeBranchFilter === branch) ? null : branch;
    if (focusedSeatId) {
      focusedSeatId = null;
      lockedSeat = null;
      focusSpotGrp.visible = false;
      document.getElementById('btnResetFocus').style.display = 'none';
      renderInspector(null);
    }
    renderBranchLegend();
    applySeatVisualStates();
  };

  function focusSeatById(seatId) {
    const rec = seatById[seatId];
    if (!rec) return;
    if (walkMode) toggleWalkMode();

    lockedSeat = rec.hitBox;
    focusedSeatId = seatId;
    const { x, z } = rec.hitBox.userData;

    autoTour = false;
    document.getElementById('btnTour').classList.remove('active');
    ['btnIso', 'btnFront', 'btnBack', 'btnTop'].forEach(id =>
      document.getElementById(id).classList.remove('active')
    );

    desiredTarget.set(x, 0.94, z + 0.18);
    desired.radius = 4.0;
    desired.phi = 1.05;
    desired.theta = x >= 0 ? 0.50 : -0.50;

    focusSpotGrp.position.set(x, 0, z + 0.18);
    focusSpotGrp.visible = true;
    document.getElementById('btnResetFocus').style.display = 'inline-block';

    applySeatVisualStates();
    renderInspector(rec.hitBox);
  }
  window.focusSeatById = focusSeatById;

  window.hopStudent = function(dir) {
    if (orderedOccupiedIds.length === 0) return;
    const pool = activeBranchFilter
      ? orderedOccupiedIds.filter(id => seatById[id].dept === activeBranchFilter)
      : orderedOccupiedIds;
    if (pool.length === 0) return;
    const curIdx = focusedSeatId ? pool.indexOf(focusedSeatId) : -1;
    const nextIdx = (curIdx + dir + pool.length) % pool.length;
    focusSeatById(pool[nextIdx]);
  };

  window.resetFocus = function() {
    focusedSeatId = null;
    lockedSeat = null;
    focusSpotGrp.visible = false;
    document.getElementById('btnResetFocus').style.display = 'none';
    renderInspector(null);
    applySeatVisualStates();
    if (!walkMode) setPreset('iso');
  };

  window.setPreset = function(name) {
    if (walkMode) toggleWalkMode();
    autoTour = false;
    document.getElementById('btnTour').classList.remove('active');
    ['btnIso', 'btnFront', 'btnBack', 'btnTop'].forEach(id =>
      document.getElementById(id).classList.remove('active')
    );

    if (name === 'iso') {
      document.getElementById('btnIso').classList.add('active');
      desiredTarget.set(0, 0.78, 0.15);
      desired.theta = 0.64; desired.phi = 1.00; desired.radius = baseRadius;
    } else if (name === 'front') {
      document.getElementById('btnFront').classList.add('active');
      desiredTarget.set(0, 0.95, 1.4);
      desired.theta = Math.PI; desired.phi = 1.32; desired.radius = Math.max(4.8, roomD * 0.50);
    } else if (name === 'back') {
      document.getElementById('btnBack').classList.add('active');
      desiredTarget.set(0, 1.15, -1.2);
      desired.theta = 0.0; desired.phi = 1.24; desired.radius = roomD * 0.68;
    } else if (name === 'top') {
      document.getElementById('btnTop').classList.add('active');
      desiredTarget.set(0, 0.35, 0.2);
      desired.theta = 0.0; desired.phi = 0.14; desired.radius = baseRadius * 1.12;
    }
  };

  window.toggleWalkMode = function() {
    walkMode = !walkMode;
    document.getElementById('btnWalk').classList.toggle('active', walkMode);
    document.getElementById('walkBanner').style.display = walkMode ? 'block' : 'none';
    if (walkMode) {
      autoTour = false;
      document.getElementById('btnTour').classList.remove('active');
      ['btnIso', 'btnFront', 'btnBack', 'btnTop'].forEach(id =>
        document.getElementById(id).classList.remove('active')
      );
      walkPos.set(0, 1.65, -roomD / 2 + 2.55);
      walkYaw = Math.PI; // looking down the classroom toward students
      walkPitch = -0.10;
    } else {
      setPreset('iso');
    }
  };

  window.toggleTour = function() {
    if (walkMode) toggleWalkMode();
    autoTour = !autoTour;
    document.getElementById('btnTour').classList.toggle('active', autoTour);
  };

  window.toggleMinimap = function() {
    const el = document.getElementById('minimapPanel');
    const open = el.classList.toggle('open');
    document.getElementById('btnMap').classList.toggle('active', open);
  };

  window.toggleStudioDrawer = function() {
    const el = document.getElementById('studioDrawer');
    const open = el.classList.toggle('open');
    document.getElementById('btnStudio').classList.toggle('active', open);
  };

  window.toggleFullscreen = function() {
    if (!document.fullscreenElement) {
      container.requestFullscreen && container.requestFullscreen();
    } else {
      document.exitFullscreen && document.exitFullscreen();
    }
  };

  window.setLabelMode = function(mode) {
    labelMode = mode;
    document.getElementById('lblTagMode').textContent = mode.toUpperCase();
    ['Smart', 'Full', 'Branch', 'Off'].forEach(k => {
      document.getElementById('tag' + k).classList.toggle('active', k.toLowerCase() === mode);
    });
  };

  window.setMood = function(mode) {
    currentMood = mode;
    document.getElementById('lblMood').textContent = mode.toUpperCase();
    ['Obsidian', 'Golden', 'Daylight'].forEach(k => {
      document.getElementById('mood' + k).classList.toggle('active', k.toLowerCase() === mode);
    });

    if (mode === 'obsidian') {
      scene.background.setHex(0x05060A);
      scene.fog.color.setHex(0x05060A);
      scene.environment = envMapObsidian;
      floorMat.map = floorObs.diff; floorMat.bumpMap = floorObs.bump; floorMat.roughness = 0.28; floorMat.clearcoat = 0.65;
      wallMat.color.setHex(0x151A24); accentWallMat.color.setHex(0x10141D); baseboardMat.color.setHex(0x262D3E);
      hemiLight.color.setHex(0x94A3B8); hemiLight.groundColor.setHex(0x0C1220); hemiLight.intensity = 0.68;
      sunLight.color.setHex(0xBAE6FD); sunLight.intensity = 0.88; sunLight.position.set(-roomW * 0.90, roomH * 1.72, -roomD * 0.14);
      fillLight.color.setHex(0x38BDF8); fillLight.intensity = 0.30;
      roomLights.forEach(pl => { pl.color.setHex(0xFFF0D4); pl.intensity = 0.92; });
      windowGlassMat.color.setHex(0x38BDF8); windowGlassMat.emissive.setHex(0x0EA5E9); windowGlassMat.emissiveIntensity = 0.62;
      sunbeamMat.color.setHex(0x7DD3FC); baseSunOpacity = 0.18;
      dustMat.color.setHex(0xBAE6FD);
      plinthGlow.visible = true; daisLed.visible = true; frontCoveLed.visible = true;
    } else if (mode === 'golden') {
      scene.background.setHex(0x100B09);
      scene.fog.color.setHex(0x100B09);
      scene.environment = envMapGolden;
      floorMat.map = floorGold.diff; floorMat.bumpMap = floorGold.bump; floorMat.roughness = 0.32; floorMat.clearcoat = 0.55;
      wallMat.color.setHex(0x2B221D); accentWallMat.color.setHex(0x211915); baseboardMat.color.setHex(0x3F2F27);
      hemiLight.color.setHex(0xFDE68A); hemiLight.groundColor.setHex(0x1C1410); hemiLight.intensity = 0.72;
      sunLight.color.setHex(0xFDBA74); sunLight.intensity = 1.32; sunLight.position.set(-roomW * 1.05, roomH * 1.15, -roomD * 0.18);
      fillLight.color.setHex(0x38BDF8); fillLight.intensity = 0.24;
      roomLights.forEach(pl => { pl.color.setHex(0xFDE68A); pl.intensity = 0.65; });
      windowGlassMat.color.setHex(0xFED7AA); windowGlassMat.emissive.setHex(0xFB923C); windowGlassMat.emissiveIntensity = 0.75;
      sunbeamMat.color.setHex(0xFDBA74); baseSunOpacity = 0.28;
      dustMat.color.setHex(0xFDE68A);
      plinthGlow.visible = true; daisLed.visible = true; frontCoveLed.visible = true;
    } else {
      scene.background.setHex(0x11151E);
      scene.fog.color.setHex(0x11151E);
      scene.environment = envMapDaylight;
      floorMat.map = floorDay.diff; floorMat.bumpMap = floorDay.bump; floorMat.roughness = 0.36; floorMat.clearcoat = 0.45;
      wallMat.color.setHex(0xE8E5DE); accentWallMat.color.setHex(0xDDD8CE); baseboardMat.color.setHex(0x475569);
      hemiLight.color.setHex(0xF8FAFC); hemiLight.groundColor.setHex(0x3F3F46); hemiLight.intensity = 0.95;
      sunLight.color.setHex(0xFFF9EC); sunLight.intensity = 1.15; sunLight.position.set(-roomW * 0.85, roomH * 1.85, -roomD * 0.12);
      fillLight.color.setHex(0xDBEAFE); fillLight.intensity = 0.40;
      roomLights.forEach(pl => { pl.color.setHex(0xFFFFFF); pl.intensity = 0.22; });
      windowGlassMat.color.setHex(0xE0F2FE); windowGlassMat.emissive.setHex(0xBAE6FD); windowGlassMat.emissiveIntensity = 0.50;
      sunbeamMat.color.setHex(0xFEF3C7); baseSunOpacity = 0.22;
      dustMat.color.setHex(0xFEF3C7);
      plinthGlow.visible = false; daisLed.visible = false; frontCoveLed.visible = false;
    }
    sunbeamMat.opacity = baseSunOpacity * sunbeamMult;
    floorMat.needsUpdate = true;
  };

  window.setBloom = function(v) {
    const val = parseFloat(v);
    document.getElementById('valBloom').textContent = val.toFixed(2);
    if (bloomPass) bloomPass.strength = val;
  };
  window.setExposure = function(v) {
    const val = parseFloat(v);
    document.getElementById('valExp').textContent = val.toFixed(2);
    renderer.toneMappingExposure = val;
  };
  window.setSunbeams = function(v) {
    sunbeamMult = parseFloat(v);
    document.getElementById('valSun').textContent = `${Math.round(sunbeamMult * 100)}%`;
    sunbeamMat.opacity = baseSunOpacity * sunbeamMult;
  };
  window.setFov = function(v) {
    const val = parseInt(v, 10);
    document.getElementById('valFov').textContent = `${val}°`;
    camera.fov = val;
    camera.updateProjectionMatrix();
  };
  window.setFanSpeed = function(v) {
    fanSpeedMult = parseFloat(v);
    document.getElementById('valFan').textContent = `${fanSpeedMult.toFixed(1)}x`;
  };
  window.toggleLayer = function(name) {
    layers[name] = !layers[name];
    const idMap = { walls: 'togWalls', ceiling: 'togCeiling', dust: 'togDust', motion: 'togMotion' };
    document.getElementById(idMap[name]).classList.toggle('on', layers[name]);
    if (name === 'dust') dustPoints.visible = layers.dust;
  };

  // --- LIVE STUDENT / SEAT / COURSE SEARCH ---
  const searchInput = document.getElementById('seatSearch');
  const searchResults = document.getElementById('searchResults');
  let currentMatches = [];

  searchInput.addEventListener('input', () => {
    const q = searchInput.value.trim().toLowerCase();
    if (!q) { searchResults.style.display = 'none'; currentMatches = []; return; }
    currentMatches = occupiedSeats.filter(s =>
      s.student_id.toLowerCase().includes(q) ||
      s.seat_id.toLowerCase().includes(q) ||
      s.department.toLowerCase().includes(q) ||
      s.exam_id.toLowerCase().includes(q)
    ).slice(0, 8);

    if (currentMatches.length === 0) {
      searchResults.innerHTML = `<div class="sr-item"><span class="sr-meta">No matching seat found</span></div>`;
    } else {
      searchResults.innerHTML = currentMatches.map(s =>
        `<div class="sr-item" onclick="selectSearchSeat('${s.seat_id}')">` +
        `<span class="sr-id">${s.student_id}</span>` +
        `<span class="sr-meta">${s.department} • ${s.seat_id}</span></div>`
      ).join('');
    }
    searchResults.style.display = 'block';
  });

  searchInput.addEventListener('keydown', e => {
    if (e.key === 'Enter' && currentMatches.length > 0) {
      selectSearchSeat(currentMatches[0].seat_id);
      searchInput.blur();
    } else if (e.key === 'Escape') {
      searchResults.style.display = 'none';
      searchInput.blur();
    }
  });

  window.selectSearchSeat = function(seatId) {
    searchResults.style.display = 'none';
    searchInput.value = '';
    focusSeatById(seatId);
  };

  // --- POINTER & KEYBOARD CONTROLS ---
  let isDragging = false;
  let dragMode = 'orbit';
  let prevX = 0, prevY = 0;
  let downX = 0, downY = 0;

  const dom = renderer.domElement;
  dom.addEventListener('contextmenu', e => e.preventDefault());

  dom.addEventListener('pointerdown', e => {
    searchResults.style.display = 'none';
    isDragging = true;
    autoTour = false;
    document.getElementById('btnTour').classList.remove('active');
    dragMode = (e.button === 2 || e.shiftKey) ? 'pan' : 'orbit';
    prevX = downX = e.clientX;
    prevY = downY = e.clientY;
    dom.setPointerCapture(e.pointerId);
  });

  dom.addEventListener('pointermove', e => {
    if (isDragging) {
      const dx = e.clientX - prevX;
      const dy = e.clientY - prevY;
      prevX = e.clientX;
      prevY = e.clientY;

      if (walkMode) {
        walkYaw -= dx * 0.0055;
        walkPitch = Math.max(-0.75, Math.min(0.65, walkPitch - dy * 0.0045));
      } else if (dragMode === 'orbit') {
        desired.theta -= dx * 0.0072;
        desired.phi = Math.max(0.12, Math.min(Math.PI / 2 - 0.04, desired.phi - dy * 0.0062));
      } else {
        const panScale = desired.radius * 0.0014;
        const rightX = Math.cos(spherical.theta);
        const rightZ = -Math.sin(spherical.theta);
        const fwdX = -Math.sin(spherical.theta);
        const fwdZ = -Math.cos(spherical.theta);
        desiredTarget.x -= (dx * rightX - dy * fwdX) * panScale;
        desiredTarget.z -= (dx * rightZ - dy * fwdZ) * panScale;
      }
      return;
    }
    updateHover(e);
  });

  dom.addEventListener('pointerup', e => {
    const moved = Math.hypot(e.clientX - downX, e.clientY - downY);
    isDragging = false;
    if (moved < 5) handleClick(e);
  });

  dom.addEventListener('wheel', e => {
    e.preventDefault();
    if (!walkMode) {
      desired.radius = Math.max(3.0, Math.min(baseRadius * 1.9, desired.radius * (1 + e.deltaY * 0.0011)));
    }
  }, { passive: false });

  window.addEventListener('keydown', e => {
    if (document.activeElement && document.activeElement.tagName === 'INPUT') return;
    keysPressed[e.key.toLowerCase()] = true;
    if (e.key === 'Escape') {
      if (walkMode) toggleWalkMode();
      else if (focusedSeatId) resetFocus();
    }
  });
  window.addEventListener('keyup', e => { keysPressed[e.key.toLowerCase()] = false; });

  // --- RAYCASTER HOVER & INSPECTOR ---
  const raycaster = new THREE.Raycaster();
  const mouse = new THREE.Vector2();
  const inspectorEl = document.getElementById('hudInspector');
  const hintEl = document.getElementById('hudHint');

  function renderInspector(hitObj) {
    if (!hitObj) {
      inspectorEl.style.display = 'none';
      hintEl.style.display = 'block';
      return;
    }
    const { seat, pal } = hitObj.userData;
    const pwdLine = seat.requires_ground_floor ? '♿ Ground Floor Priority (PwD)' : 'Standard Access';
    const chgHtml = seat.change_note ? `<div class="insp-change">⚡ MOVED: ${seat.change_note}</div>` : '';
    inspectorEl.innerHTML =
      `<div class="insp-head">` +
        `<span class="insp-branch" style="background:${pal.bg};color:${pal.fg};border:1px solid ${pal.accent};">${seat.department} • SEM ${seat.semester}</span>` +
        `<span class="insp-seat">SEAT ${seat.seat_id}</span>` +
      `</div>` +
      `<div class="insp-stu">${seat.student_id}</div>` +
      `<div class="insp-meta">` +
        `<b>Course:</b> ${seat.exam_id}<br/>` +
        `<b>Position:</b> Row ${seat.row}, Column ${seat.column}<br/>` +
        `<b>Access:</b> ${pwdLine}` +
      `</div>` +
      chgHtml +
      `<div class="insp-actions">` +
        `<button class="insp-btn" onclick="hopStudent(-1)">← Prev</button>` +
        `<button class="insp-btn" onclick="hopStudent(1)">Next →</button>` +
        `<button class="insp-btn" onclick="resetFocus()">Reset</button>` +
      `</div>`;
    inspectorEl.style.display = 'block';
    hintEl.style.display = 'none';
  }

  function pickSeat(e) {
    const rect = dom.getBoundingClientRect();
    mouse.x = ((e.clientX - rect.left) / rect.width) * 2 - 1;
    mouse.y = -((e.clientY - rect.top) / rect.height) * 2 + 1;
    raycaster.setFromCamera(mouse, camera);
    const hits = raycaster.intersectObjects(interactiveMeshes, false);
    return hits.length > 0 ? hits[0].object : null;
  }

  function updateHover(e) {
    const hit = pickSeat(e);
    dom.style.cursor = hit ? 'pointer' : 'grab';
    hoveredSeatId = hit ? hit.userData.seat.seat_id : null;
    if (!lockedSeat) renderInspector(hit);
  }

  function handleClick(e) {
    const hit = pickSeat(e);
    if (hit) {
      focusSeatById(hit.userData.seat.seat_id);
    } else if (focusedSeatId) {
      resetFocus();
    } else {
      lockedSeat = null;
      renderInspector(null);
    }
  }

  function handleResize() {
    const w = container.clientWidth;
    const h = container.clientHeight;
    camera.aspect = w / Math.max(1, h);
    camera.updateProjectionMatrix();
    renderer.setSize(w, h);
    if (composer) composer.setSize(w, h);
    if (bloomPass) bloomPass.setSize(w, h);
  }
  window.addEventListener('resize', handleResize);
  document.addEventListener('fullscreenchange', () => setTimeout(handleResize, 80));

  // --- MAIN RENDER LOOP ---
  const clock = new THREE.Clock();
  let lastClockSec = -1;
  let fpsFrames = 0, fpsLastTime = performance.now();

  function animate() {
    requestAnimationFrame(animate);
    const dt = Math.min(clock.getDelta(), 0.05);
    const t = clock.elapsedTime;

    // Live FPS Counter
    fpsFrames++;
    const nowMs = performance.now();
    if (nowMs - fpsLastTime >= 600) {
      const fps = Math.round((fpsFrames * 1000) / (nowMs - fpsLastTime));
      document.getElementById('hudFps').textContent = `${fps} FPS`;
      fpsFrames = 0;
      fpsLastTime = nowMs;
    }

    // Update digital exam clock once per second
    const wholeSec = Math.floor(t);
    if (wholeSec !== lastClockSec) {
      lastClockSec = wholeSec;
      updateDigitalClock();
    }

    cctvLedMat.color.setHex(Math.sin(t * 4.5) > 0 ? 0xEF4444 : 0x3F0D0D);

    if (layers.motion) {
      for (let i = 0; i < fanRotors.length; i++) {
        fanRotors[i].rotation.y += dt * (3.4 + (i % 2) * 0.45) * fanSpeedMult;
      }
      for (let i = 0; i < studentAnimators.length; i++) {
        const sa = studentAnimators[i];
        const wv = t * sa.speed + sa.phase;
        sa.rightArm.rotation.y = Math.sin(wv) * 0.085;
        sa.rightArm.rotation.x = Math.cos(wv * 1.4) * 0.04;
        sa.head.rotation.x = 0.24 + Math.sin(wv * 0.45) * 0.04;
        sa.head.rotation.y = Math.sin(wv * 0.25) * 0.05;
      }
      for (let i = 0; i < staffMovers.length; i++) {
        const sm = staffMovers[i];
        const offset = Math.sin(t * 0.32 + sm.phase) * sm.range;
        if (sm.axis === 'x') {
          sm.group.position.x = sm.baseX + offset;
          sm.group.rotation.y = Math.cos(t * 0.32 + sm.phase) * 0.22;
        } else {
          sm.group.position.z = sm.baseZ + offset;
          sm.group.rotation.y = sm.baseX < 0 ? Math.PI / 2.2 : -Math.PI / 2.2;
        }
      }
      if (layers.dust) {
        const pArr = dustGeo.attributes.position.array;
        for (let i = 0; i < dustCount; i++) {
          const b = dustBase[i];
          pArr[i * 3]     = b.x + Math.sin(t * b.sp + b.ph) * 0.22;
          pArr[i * 3 + 1] = b.y + Math.cos(t * b.sp * 0.8 + b.ph) * 0.16;
          pArr[i * 3 + 2] = b.z + Math.sin(t * b.sp * 0.6 - b.ph) * 0.18;
        }
        dustGeo.attributes.position.needsUpdate = true;
      }
    }

    // Camera Update: Walk Mode vs Damped Orbit
    if (walkMode) {
      const spd = 3.8 * dt;
      const fwdX = -Math.sin(walkYaw), fwdZ = -Math.cos(walkYaw);
      const rgtX = Math.cos(walkYaw),  rgtZ = -Math.sin(walkYaw);
      if (keysPressed['w'] || keysPressed['arrowup'])    { walkPos.x += fwdX * spd; walkPos.z += fwdZ * spd; }
      if (keysPressed['s'] || keysPressed['arrowdown'])  { walkPos.x -= fwdX * spd; walkPos.z -= fwdZ * spd; }
      if (keysPressed['d'] || keysPressed['arrowright']) { walkPos.x += rgtX * spd; walkPos.z += rgtZ * spd; }
      if (keysPressed['a'] || keysPressed['arrowleft'])  { walkPos.x -= rgtX * spd; walkPos.z -= rgtZ * spd; }
      walkPos.x = Math.max(-roomW / 2 + 0.45, Math.min(roomW / 2 - 0.45, walkPos.x));
      walkPos.z = Math.max(-roomD / 2 + 0.45, Math.min(roomD / 2 - 0.45, walkPos.z));
      camera.position.copy(walkPos);
      camera.lookAt(
        walkPos.x + fwdX * Math.cos(walkPitch),
        walkPos.y + Math.sin(walkPitch),
        walkPos.z + fwdZ * Math.cos(walkPitch)
      );
    } else {
      if (autoTour) desired.theta += 0.0042;
      spherical.theta += (desired.theta - spherical.theta) * 0.095;
      spherical.phi += (desired.phi - spherical.phi) * 0.095;
      spherical.radius += (desired.radius - spherical.radius) * 0.095;
      target.lerp(desiredTarget, 0.095);

      camera.position.set(
        target.x + spherical.radius * Math.sin(spherical.phi) * Math.sin(spherical.theta),
        target.y + spherical.radius * Math.cos(spherical.phi),
        target.z + spherical.radius * Math.sin(spherical.phi) * Math.cos(spherical.theta)
      );
      camera.lookAt(target);
    }

    // Smart Cutaway Walls & Ceiling Layer Control
    frontWallGroup.visible = layers.walls && (walkMode || camera.position.z > -roomD / 2 + 0.12);
    backWallGroup.visible  = layers.walls && (walkMode || camera.position.z <  roomD / 2 - 0.12);
    leftWallGroup.visible  = layers.walls && (walkMode || camera.position.x > -roomW / 2 + 0.12);
    rightWallGroup.visible = layers.walls && (walkMode || camera.position.x <  roomW / 2 - 0.12);
    ceilingSlabGroup.visible = layers.ceiling && (walkMode || camera.position.y < roomH - 0.15);
    ceilingFixturesGroup.visible = layers.ceiling && (walkMode || spherical.phi > 0.56);

    // Distance-Smart Labels
    const camPos = camera.position;
    for (let i = 0; i < labelEntries.length; i++) {
      const le = labelEntries[i];
      const isSpecial = (le.seatKey === focusedSeatId) || (le.seatKey === hoveredSeatId);
      const branchDim = activeBranchFilter && le.dept !== activeBranchFilter;
      const effDim = focusedSeatId ? !isSpecial : (branchDim || le.baseDimmed);

      if (labelMode === 'off' && !isSpecial) {
        le.full.visible = le.branch.visible = le.stem.visible = le.pinDot.visible = false;
      } else if (labelMode === 'full' || isSpecial) {
        le.full.visible = true; le.branch.visible = false; le.stem.visible = true; le.pinDot.visible = false;
        le.full.material.opacity = isSpecial ? 1.0 : (effDim ? 0.16 : 0.96);
      } else if (labelMode === 'branch') {
        le.full.visible = false; le.branch.visible = true; le.stem.visible = true; le.pinDot.visible = false;
        le.branch.material.opacity = effDim ? 0.16 : 0.96;
      } else {
        const dist = camPos.distanceTo(le.worldPos);
        if (dist < 7.8) {
          le.full.visible = true; le.branch.visible = false; le.pinDot.visible = false; le.stem.visible = true;
          le.full.material.opacity = effDim ? 0.16 : 0.96;
        } else if (dist < 13.8) {
          le.full.visible = false; le.branch.visible = true; le.pinDot.visible = false; le.stem.visible = true;
          le.branch.material.opacity = effDim ? 0.14 : 0.90;
        } else {
          le.full.visible = false; le.branch.visible = false; le.pinDot.visible = true; le.stem.visible = true;
          le.pinDot.material.opacity = effDim ? 0.18 : 0.96;
        }
      }
    }

    const pulseS = 1 + 0.08 * Math.sin(t * 3.8);
    for (let i = 0; i < pulseRings.length; i++) pulseRings[i].scale.set(pulseS, pulseS, 1);
    if (focusSpotGrp.visible) focusFloorRing.scale.set(pulseS, pulseS, 1);

    if (composer) composer.render();
    else renderer.render(scene, camera);
  }
  animate();
}

window.addEventListener('load', () => {
  if (typeof THREE !== 'undefined') boot3D();
  else setTimeout(boot3D, 700);
});
</script>
</body>
</html>"""

    html = (
        html_template
        .replace("__SAFE_JSON__", safe_json)
        .replace("__HEIGHT__", str(height))
    )
    components.html(html, height=height + 8, scrolling=False)
