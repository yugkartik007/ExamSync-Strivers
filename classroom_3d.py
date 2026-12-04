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
    height: int = 680,
) -> None:
    """Renders a realistic interactive 3D WebGL classroom with branch-labelled students inside Streamlit."""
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

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: 100%;
    height: 100%;
    overflow: hidden;
    background: #09090B;
    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
    color: #F4F4F5;
    user-select: none;
  }}
  #viewport {{
    position: relative;
    width: 100%;
    height: {height}px;
    border-radius: 16px;
    overflow: hidden;
    border: 1px solid rgba(255, 255, 255, 0.1);
    background: radial-gradient(circle at 50% 25%, #191B22 0%, #09090B 75%);
  }}
  canvas {{ display: block; width: 100%; height: 100%; cursor: grab; }}
  canvas:active {{ cursor: grabbing; }}

  .hud-top-left {{
    position: absolute;
    top: 14px;
    left: 14px;
    background: rgba(12, 13, 16, 0.82);
    backdrop-filter: blur(10px);
    -webkit-backdrop-filter: blur(10px);
    border: 1px solid rgba(255, 255, 255, 0.12);
    border-radius: 12px;
    padding: 10px 14px;
    pointer-events: none;
    max-width: 340px;
  }}
  .hud-kicker {{
    font-family: 'SF Mono', Menlo, monospace;
    font-size: 10px;
    font-weight: 700;
    color: #D2FF00;
    letter-spacing: 0.1em;
    text-transform: uppercase;
  }}
  .hud-title {{
    font-size: 15px;
    font-weight: 800;
    color: #FFFFFF;
    margin-top: 2px;
  }}
  .hud-sub {{
    font-size: 11.5px;
    color: #A1A1AA;
    margin-top: 3px;
  }}

  .hud-controls {{
    position: absolute;
    top: 14px;
    right: 14px;
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
    justify-content: flex-end;
    max-width: 440px;
  }}
  .hud-btn {{
    background: rgba(17, 18, 22, 0.86);
    backdrop-filter: blur(8px);
    -webkit-backdrop-filter: blur(8px);
    border: 1px solid rgba(255, 255, 255, 0.14);
    color: #E4E4E7;
    font-family: 'SF Mono', Menlo, monospace;
    font-size: 10.5px;
    font-weight: 700;
    padding: 6px 10px;
    border-radius: 8px;
    cursor: pointer;
    transition: all 0.15s ease;
  }}
  .hud-btn:hover {{
    border-color: #D2FF00;
    color: #FFFFFF;
    background: rgba(30, 32, 38, 0.95);
  }}
  .hud-btn.active {{
    background: #D2FF00;
    color: #09090B;
    border-color: #D2FF00;
  }}

  .hud-legend {{
    position: absolute;
    bottom: 14px;
    left: 14px;
    background: rgba(12, 13, 16, 0.84);
    backdrop-filter: blur(10px);
    -webkit-backdrop-filter: blur(10px);
    border: 1px solid rgba(255, 255, 255, 0.12);
    border-radius: 12px;
    padding: 9px 12px;
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    align-items: center;
    max-width: 62%;
  }}
  .legend-chip {{
    display: inline-flex;
    align-items: center;
    gap: 6px;
    font-family: 'SF Mono', Menlo, monospace;
    font-size: 11px;
    font-weight: 700;
    padding: 3px 9px;
    border-radius: 999px;
  }}
  .legend-dot {{
    width: 8px;
    height: 8px;
    border-radius: 50%;
  }}

  .hud-inspector {{
    position: absolute;
    bottom: 14px;
    right: 14px;
    width: 265px;
    background: rgba(12, 13, 16, 0.9);
    backdrop-filter: blur(12px);
    -webkit-backdrop-filter: blur(12px);
    border: 1px solid rgba(210, 255, 0, 0.35);
    border-radius: 14px;
    padding: 12px 14px;
    display: none;
    box-shadow: 0 14px 30px rgba(0, 0, 0, 0.55);
  }}
  .insp-head {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 6px;
  }}
  .insp-branch {{
    font-family: 'SF Mono', Menlo, monospace;
    font-size: 10.5px;
    font-weight: 800;
    padding: 2px 8px;
    border-radius: 999px;
  }}
  .insp-seat {{
    font-family: 'SF Mono', Menlo, monospace;
    font-size: 11px;
    color: #D2FF00;
    font-weight: 700;
  }}
  .insp-stu {{
    font-size: 16px;
    font-weight: 800;
    color: #FFFFFF;
  }}
  .insp-meta {{
    font-size: 12px;
    color: #A1A1AA;
    margin-top: 4px;
    line-height: 1.45;
  }}
  .insp-change {{
    margin-top: 6px;
    font-family: 'SF Mono', Menlo, monospace;
    font-size: 10.5px;
    color: #D2FF00;
    background: rgba(210, 255, 0, 0.12);
    border: 1px solid rgba(210, 255, 0, 0.4);
    border-radius: 6px;
    padding: 4px 7px;
  }}
  .hud-hint {{
    position: absolute;
    bottom: 14px;
    right: 14px;
    background: rgba(12, 13, 16, 0.72);
    border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 10px;
    padding: 6px 10px;
    font-size: 10.5px;
    color: #A1A1AA;
    pointer-events: none;
  }}
  #fallback {{
    display: none;
    position: absolute;
    inset: 0;
    align-items: center;
    justify-content: center;
    text-align: center;
    padding: 24px;
    color: #FCA5A5;
    font-size: 14px;
  }}
</style>
</head>
<body>
<div id="viewport">
  <div id="fallback">Could not load Three.js WebGL engine. Ensure internet access is active and refresh.</div>

  <div class="hud-top-left">
    <div class="hud-kicker">● 3D CLASSROOM DIGITAL TWIN</div>
    <div class="hud-title" id="hudRoomTitle">Room</div>
    <div class="hud-sub" id="hudRoomSub">Session telemetry</div>
  </div>

  <div class="hud-controls">
    <button class="hud-btn active" id="btnIso" onclick="setPreset('iso')">Isometric</button>
    <button class="hud-btn" id="btnFront" onclick="setPreset('front')">Invigilator POV</button>
    <button class="hud-btn" id="btnBack" onclick="setPreset('back')">Back View</button>
    <button class="hud-btn" id="btnTop" onclick="setPreset('top')">Top-Down</button>
    <button class="hud-btn" id="btnTour" onclick="toggleTour()">Auto-Tour</button>
    <button class="hud-btn active" id="btnLabels" onclick="cycleLabels()">Labels: Full</button>
  </div>

  <div class="hud-legend" id="hudLegend"></div>
  <div class="hud-hint" id="hudHint">Drag: Rotate • Shift+Drag / Right-Drag: Pan • Scroll: Zoom • Hover/Click Student</div>
  <div class="hud-inspector" id="hudInspector"></div>
</div>

<script src="https://cdn.jsdelivr.net/npm/three@0.128.0/build/three.min.js"
        onerror="var s=document.createElement('script');s.src='https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js';document.head.appendChild(s);"></script>

<script>
const DATA = {safe_json};

function roundRectPath(ctx, x, y, w, h, r) {{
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
}}

function boot3D() {{
  if (typeof THREE === 'undefined') {{
    document.getElementById('fallback').style.display = 'flex';
    return;
  }}

  const container = document.getElementById('viewport');
  const nRows = Math.max(1, DATA.room.rows);
  const nCols = Math.max(1, DATA.room.columns);
  const occupiedSeats = DATA.seats.filter(s => s.occupied);

  // Populate HUD header
  document.getElementById('hudRoomTitle').textContent =
    `Room ${{DATA.room.room_id}} • Floor ${{DATA.room.floor}} (${{DATA.room.building}})`;
  document.getElementById('hudRoomSub').textContent =
    `${{DATA.slot.slot_id}} (${{DATA.slot.date}} ${{DATA.slot.start_time}}–${{DATA.slot.end_time}}) • ${{occupiedSeats.length}}/${{DATA.room.capacity}} Seated`;

  // Populate Branch Legend
  const branchCounts = {{}};
  occupiedSeats.forEach(s => {{
    branchCounts[s.department] = (branchCounts[s.department] || 0) + 1;
  }});
  const legendEl = document.getElementById('hudLegend');
  const sortedBranches = Object.keys(branchCounts).sort();
  if (sortedBranches.length === 0) {{
    legendEl.innerHTML = `<span style="font-size:11px;color:#A1A1AA;">No students scheduled in this room-session</span>`;
  }} else {{
    legendEl.innerHTML = sortedBranches.map(b => {{
      const pal = DATA.palette[b] || {{ bg: '#1E293B', fg: '#F8FAFC', accent: '#64748B' }};
      return `<span class="legend-chip" style="background:${{pal.bg}};color:${{pal.fg}};border:1px solid ${{pal.accent}};">` +
             `<span class="legend-dot" style="background:${{pal.accent}};"></span>${{b}} (${{branchCounts[b]}})</span>`;
    }}).join('');
  }}

  // Scene & Renderer
  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0x0B0C10);
  scene.fog = new THREE.FogExp2(0x0B0C10, 0.015);

  const renderer = new THREE.WebGLRenderer({{ antialias: true, powerPreference: 'high-performance' }});
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.setSize(container.clientWidth, container.clientHeight);
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.12;
  container.appendChild(renderer.domElement);

  const camera = new THREE.PerspectiveCamera(44, container.clientWidth / container.clientHeight, 0.1, 140);

  // Room dimensions scaled dynamically to grid
  const colSpacing = 1.62;
  const rowSpacing = 1.82;
  const seatBlockW = (nCols - 1) * colSpacing;
  const seatBlockD = (nRows - 1) * rowSpacing;
  const frontZone = 3.6;
  const backZone = 2.0;
  const sideMargin = 2.1;
  const roomW = Math.max(9.5, seatBlockW + sideMargin * 2 + 1.4);
  const roomD = Math.max(10.5, seatBlockD + frontZone + backZone + 1.6);
  const roomH = 4.2;

  // Lighting
  const hemiLight = new THREE.HemisphereLight(0xF8FAFC, 0x27272A, 0.82);
  hemiLight.position.set(0, roomH, 0);
  scene.add(hemiLight);

  const sunLight = new THREE.DirectionalLight(0xFFF7ED, 0.95);
  sunLight.position.set(-roomW * 0.65, roomH * 1.9, -roomD * 0.2);
  sunLight.castShadow = true;
  sunLight.shadow.mapSize.width = 2048;
  sunLight.shadow.mapSize.height = 2048;
  sunLight.shadow.camera.near = 1;
  sunLight.shadow.camera.far = 45;
  const dCam = Math.max(roomW, roomD) * 0.8;
  sunLight.shadow.camera.left = -dCam;
  sunLight.shadow.camera.right = dCam;
  sunLight.shadow.camera.top = dCam;
  sunLight.shadow.camera.bottom = -dCam;
  sunLight.shadow.bias = -0.0005;
  scene.add(sunLight);

  const fillLight = new THREE.DirectionalLight(0xDBEAFE, 0.35);
  fillLight.position.set(roomW * 0.7, roomH * 1.2, roomD * 0.5);
  scene.add(fillLight);

  // Procedural Floor Tile Texture
  function makeFloorTexture() {{
    const c = document.createElement('canvas');
    c.width = 512; c.height = 512;
    const ctx = c.getContext('2d');
    ctx.fillStyle = '#D6D3CD';
    ctx.fillRect(0, 0, 512, 512);
    // Subtle speckled ceramic look
    for (let i = 0; i < 1600; i++) {{
      const shade = 195 + Math.floor(Math.random() * 28);
      ctx.fillStyle = `rgba(${{shade}},${{shade-3}},${{shade-8}},0.22)`;
      ctx.fillRect(Math.random()*512, Math.random()*512, 3, 3);
    }}
    ctx.strokeStyle = 'rgba(110, 108, 102, 0.38)';
    ctx.lineWidth = 3;
    for (let p = 0; p <= 512; p += 128) {{
      ctx.beginPath(); ctx.moveTo(p, 0); ctx.lineTo(p, 512); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(0, p); ctx.lineTo(512, p); ctx.stroke();
    }}
    const tex = new THREE.CanvasTexture(c);
    tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
    tex.repeat.set(Math.round(roomW / 2.2), Math.round(roomD / 2.2));
    return tex;
  }}

  // Procedural Wood Texture for desks & dais
  function makeWoodTexture(baseHex, grainHex) {{
    const c = document.createElement('canvas');
    c.width = 256; c.height = 256;
    const ctx = c.getContext('2d');
    ctx.fillStyle = baseHex;
    ctx.fillRect(0, 0, 256, 256);
    ctx.strokeStyle = grainHex;
    for (let y = 0; y < 256; y += 5) {{
      ctx.globalAlpha = 0.14 + Math.random() * 0.12;
      ctx.lineWidth = 1 + Math.random() * 2;
      ctx.beginPath();
      ctx.moveTo(0, y);
      ctx.bezierCurveTo(85, y + (Math.random()*6-3), 170, y + (Math.random()*6-3), 256, y);
      ctx.stroke();
    }}
    ctx.globalAlpha = 1;
    const tex = new THREE.CanvasTexture(c);
    tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
    return tex;
  }}

  // Live Chalkboard Texture
  function makeChalkboardTexture() {{
    const c = document.createElement('canvas');
    c.width = 1024; c.height = 384;
    const ctx = c.getContext('2d');
    const grad = ctx.createLinearGradient(0, 0, 1024, 384);
    grad.addColorStop(0, '#14382A');
    grad.addColorStop(0.5, '#194534');
    grad.addColorStop(1, '#113024');
    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, 1024, 384);

    // Subtle chalk dust smudges
    for (let i = 0; i < 45; i++) {{
      ctx.fillStyle = 'rgba(255,255,255,0.018)';
      ctx.beginPath();
      ctx.arc(Math.random()*1024, Math.random()*384, 25 + Math.random()*55, 0, Math.PI*2);
      ctx.fill();
    }}

    ctx.strokeStyle = 'rgba(210, 255, 0, 0.45)';
    ctx.lineWidth = 3;
    ctx.strokeRect(22, 22, 980, 340);

    ctx.fillStyle = '#D2FF00';
    ctx.font = 'bold 26px monospace';
    ctx.textAlign = 'center';
    ctx.fillText('MNNIT ALLAHABAD  •  EXAMSYNC EXAMINATION HALL', 512, 74);

    ctx.fillStyle = '#F8FAFC';
    ctx.font = 'bold 58px sans-serif';
    ctx.fillText(`ROOM ${{DATA.room.room_id}}  (FLOOR ${{DATA.room.floor}})`, 512, 152);

    ctx.fillStyle = '#E2E8F0';
    ctx.font = 'bold 30px monospace';
    ctx.fillText(
      `SESSION ${{DATA.slot.slot_id}}  |  ${{DATA.slot.date}}  |  ${{DATA.slot.start_time}} – ${{DATA.slot.end_time}}`,
      512, 214
    );

    const facTxt = DATA.faculty.length ? DATA.faculty.join(', ') : 'Assigned';
    const taTxt = DATA.tas.length ? DATA.tas.join(', ') : 'Assigned';
    ctx.fillStyle = '#A7F3D0';
    ctx.font = '24px monospace';
    ctx.fillText(
      `OCCUPIED: ${{occupiedSeats.length}}/${{DATA.room.capacity}}  •  INVIGILATOR: ${{facTxt}}  •  TA: ${{taTxt}}`,
      512, 274
    );

    ctx.fillStyle = 'rgba(255,255,255,0.6)';
    ctx.font = '20px sans-serif';
    ctx.fillText('STRICT SILENCE • CHECK YOUR SEAT ID • ELECTRONIC DEVICES PROHIBITED', 512, 330);

    return new THREE.CanvasTexture(c);
  }}

  const woodDeskTex = makeWoodTexture('#C59B6D', '#8C6239');
  const darkWoodTex = makeWoodTexture('#6B4423', '#3E2511');

  // --- ARCHITECTURAL SHELL (Single-sided inward cutaway) ---
  // Floor slab (visible underside edge for diorama look)
  const slabGeo = new THREE.BoxGeometry(roomW + 0.36, 0.24, roomD + 0.36);
  const slabMat = new THREE.MeshStandardMaterial({{ color: 0x1E2028, roughness: 0.85 }});
  const slab = new THREE.Mesh(slabGeo, slabMat);
  slab.position.set(0, -0.125, 0);
  slab.receiveShadow = true;
  scene.add(slab);

  const floorMesh = new THREE.Mesh(
    new THREE.PlaneGeometry(roomW, roomD),
    new THREE.MeshStandardMaterial({{ map: makeFloorTexture(), roughness: 0.62, metalness: 0.05 }})
  );
  floorMesh.rotation.x = -Math.PI / 2;
  floorMesh.receiveShadow = true;
  scene.add(floorMesh);

  const wallMat = new THREE.MeshStandardMaterial({{
    color: 0xE7E5E0,
    roughness: 0.9,
    side: THREE.FrontSide,
  }});
  const accentWallMat = new THREE.MeshStandardMaterial({{
    color: 0xDDDAD2,
    roughness: 0.88,
    side: THREE.FrontSide,
  }});
  const baseboardMat = new THREE.MeshStandardMaterial({{ color: 0x3F3F46, roughness: 0.7, side: THREE.FrontSide }});

  // Front Wall (faces +Z)
  const frontWall = new THREE.Mesh(new THREE.PlaneGeometry(roomW, roomH), accentWallMat);
  frontWall.position.set(0, roomH / 2, -roomD / 2);
  frontWall.receiveShadow = true;
  scene.add(frontWall);

  // Back Wall (faces -Z)
  const backWall = new THREE.Mesh(new THREE.PlaneGeometry(roomW, roomH), wallMat);
  backWall.position.set(0, roomH / 2, roomD / 2);
  backWall.rotation.y = Math.PI;
  backWall.receiveShadow = true;
  scene.add(backWall);

  // Left Wall (faces +X)
  const leftWall = new THREE.Mesh(new THREE.PlaneGeometry(roomD, roomH), wallMat);
  leftWall.position.set(-roomW / 2, roomH / 2, 0);
  leftWall.rotation.y = Math.PI / 2;
  leftWall.receiveShadow = true;
  scene.add(leftWall);

  // Right Wall (faces -X)
  const rightWall = new THREE.Mesh(new THREE.PlaneGeometry(roomD, roomH), wallMat);
  rightWall.position.set(roomW / 2, roomH / 2, 0);
  rightWall.rotation.y = -Math.PI / 2;
  rightWall.receiveShadow = true;
  scene.add(rightWall);

  // Ceiling (faces -Y, invisible from above!)
  const ceiling = new THREE.Mesh(
    new THREE.PlaneGeometry(roomW, roomD),
    new THREE.MeshStandardMaterial({{ color: 0xF4F4F5, roughness: 0.95, side: THREE.FrontSide }})
  );
  ceiling.position.set(0, roomH, 0);
  ceiling.rotation.x = Math.PI / 2;
  scene.add(ceiling);

  // Overhead LED light fixtures on ceiling (facing down, invisible from above)
  const ledMat = new THREE.MeshBasicMaterial({{ color: 0xFFFBEB, side: THREE.FrontSide }});
  for (let lx = -roomW * 0.28; lx <= roomW * 0.29; lx += roomW * 0.28) {{
    for (let lz = -roomD * 0.28; lz <= roomD * 0.3; lz += roomD * 0.28) {{
      const led = new THREE.Mesh(new THREE.PlaneGeometry(1.5, 0.36), ledMat);
      led.position.set(lx, roomH - 0.02, lz);
      led.rotation.x = Math.PI / 2;
      scene.add(led);
    }}
  }}

  // Baseboards (inward FrontSide)
  const bbFront = new THREE.Mesh(new THREE.PlaneGeometry(roomW, 0.16), baseboardMat);
  bbFront.position.set(0, 0.08, -roomD / 2 + 0.01);
  scene.add(bbFront);

  // Sunlit Windows on Left Wall (inward facing +X)
  const winGlassMat = new THREE.MeshBasicMaterial({{ color: 0xBAE6FD, side: THREE.FrontSide }});
  const winFrameMat = new THREE.MeshStandardMaterial({{ color: 0x334155, roughness: 0.5, side: THREE.FrontSide }});
  const numWindows = Math.max(2, Math.min(4, Math.floor(roomD / 3.4)));
  for (let i = 0; i < numWindows; i++) {{
    const wz = -roomD * 0.34 + (i * (roomD * 0.68)) / Math.max(1, numWindows - 1);
    const frame = new THREE.Mesh(new THREE.PlaneGeometry(2.05, 1.75), winFrameMat);
    frame.position.set(-roomW / 2 + 0.015, 2.35, wz);
    frame.rotation.y = Math.PI / 2;
    scene.add(frame);

    const glass = new THREE.Mesh(new THREE.PlaneGeometry(1.86, 1.56), winGlassMat);
    glass.position.set(-roomW / 2 + 0.025, 2.35, wz);
    glass.rotation.y = Math.PI / 2;
    scene.add(glass);

    // Mullion bar
    const barV = new THREE.Mesh(new THREE.PlaneGeometry(0.06, 1.56), winFrameMat);
    barV.position.set(-roomW / 2 + 0.032, 2.35, wz);
    barV.rotation.y = Math.PI / 2;
    scene.add(barV);
  }}

  // Classroom Door on Right Wall near front (inward facing -X)
  const doorPanel = new THREE.Mesh(
    new THREE.PlaneGeometry(1.15, 2.3),
    new THREE.MeshStandardMaterial({{ map: darkWoodTex, roughness: 0.65, side: THREE.FrontSide }})
  );
  doorPanel.position.set(roomW / 2 - 0.02, 1.15, -roomD / 2 + 1.45);
  doorPanel.rotation.y = -Math.PI / 2;
  scene.add(doorPanel);

  // Chalkboard on Front Wall (inward facing +Z)
  const boardW = Math.min(roomW - 2.2, 6.2);
  const boardH = 2.15;
  const boardFrame = new THREE.Mesh(
    new THREE.PlaneGeometry(boardW + 0.24, boardH + 0.24),
    new THREE.MeshStandardMaterial({{ map: darkWoodTex, roughness: 0.6, side: THREE.FrontSide }})
  );
  boardFrame.position.set(0, 2.25, -roomD / 2 + 0.015);
  scene.add(boardFrame);

  const boardMesh = new THREE.Mesh(
    new THREE.PlaneGeometry(boardW, boardH),
    new THREE.MeshStandardMaterial({{ map: makeChalkboardTexture(), roughness: 0.85, side: THREE.FrontSide }})
  );
  boardMesh.position.set(0, 2.25, -roomD / 2 + 0.03);
  scene.add(boardMesh);

  // Raised Front Dais / Platform
  const daisW = Math.min(roomW - 1.2, 6.6);
  const dais = new THREE.Mesh(
    new THREE.BoxGeometry(daisW, 0.16, 1.95),
    new THREE.MeshStandardMaterial({{ map: darkWoodTex, roughness: 0.72 }})
  );
  dais.position.set(0, 0.08, -roomD / 2 + 1.05);
  dais.receiveShadow = true;
  dais.castShadow = true;
  scene.add(dais);

  // --- HELPER: Floating Crisp Sprite Badge ---
  function createLabelSprite(branch, studentId, seatId, accentHex, bgHex, fgHex, isPwd, isChanged, dimmed, mode) {{
    const c = document.createElement('canvas');
    c.width = 420;
    c.height = 128;
    const ctx = c.getContext('2d');

    ctx.globalAlpha = dimmed ? 0.24 : 0.98;

    const pillW = mode === 'branch' ? 210 : 392;
    const pillH = mode === 'branch' ? 76 : 106;
    const px = (c.width - pillW) / 2;
    const py = (c.height - pillH) / 2;

    // Outer dark pill
    roundRectPath(ctx, px, py, pillW, pillH, 24);
    ctx.fillStyle = 'rgba(10, 11, 15, 0.92)';
    ctx.fill();
    ctx.lineWidth = isChanged ? 6 : 4;
    ctx.strokeStyle = isChanged ? '#D2FF00' : accentHex;
    ctx.stroke();

    if (mode === 'branch') {{
      ctx.fillStyle = fgHex;
      ctx.font = '800 38px Menlo, monospace';
      ctx.textAlign = 'center';
      ctx.textBaseline = 'middle';
      ctx.fillText(branch + (isPwd ? ' ♿' : ''), c.width / 2, c.height / 2 + 2);
    }} else {{
      // Left branch badge pill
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

      // Right text: Student ID + Seat ID
      ctx.textAlign = 'left';
      ctx.fillStyle = '#FFFFFF';
      ctx.font = '800 29px sans-serif';
      ctx.fillText(studentId, px + 148, py + 39);

      ctx.fillStyle = isChanged ? '#D2FF00' : '#CBD5E1';
      ctx.font = '700 22px Menlo, monospace';
      let subLine = `SEAT ${{seatId}}`;
      if (isPwd) subLine += ' • PwD';
      if (isChanged) subLine += ' ⚡';
      ctx.fillText(subLine, px + 148, py + 76);
    }}

    const tex = new THREE.CanvasTexture(c);
    tex.minFilter = THREE.LinearFilter;
    const mat = new THREE.SpriteMaterial({{ map: tex, transparent: true, depthTest: true }});
    const sp = new THREE.Sprite(mat);
    sp.scale.set(1.48, 0.45, 1);
    return sp;
  }}

  function createStaffSprite(roleTag, personId, colorHex) {{
    const c = document.createElement('canvas');
    c.width = 360; c.height = 96;
    const ctx = c.getContext('2d');
    roundRectPath(ctx, 18, 14, 324, 68, 18);
    ctx.fillStyle = 'rgba(15, 23, 42, 0.92)';
    ctx.fill();
    ctx.lineWidth = 4;
    ctx.strokeStyle = colorHex;
    ctx.stroke();
    ctx.fillStyle = colorHex;
    ctx.font = '800 24px Menlo, monospace';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText(`${{roleTag}}: ${{personId}}`, 180, 48);
    const tex = new THREE.CanvasTexture(c);
    const sp = new THREE.Sprite(new THREE.SpriteMaterial({{ map: tex, transparent: true }}));
    sp.scale.set(1.55, 0.42, 1);
    return sp;
  }}

  // --- SHARED GEOMETRIES & MATERIALS ---
  const deskTopGeo = new THREE.BoxGeometry(1.16, 0.055, 0.6);
  const deskLegGeo = new THREE.BoxGeometry(0.045, 0.72, 0.045);
  const deskPanelGeo = new THREE.BoxGeometry(1.08, 0.34, 0.03);
  const paperGeo = new THREE.BoxGeometry(0.32, 0.008, 0.24);
  const chairSeatGeo = new THREE.BoxGeometry(0.46, 0.045, 0.44);
  const chairBackGeo = new THREE.BoxGeometry(0.46, 0.42, 0.045);
  const chairLegGeo = new THREE.BoxGeometry(0.035, 0.44, 0.035);

  const deskTopMat = new THREE.MeshStandardMaterial({{ map: woodDeskTex, roughness: 0.55 }});
  const metalMat = new THREE.MeshStandardMaterial({{ color: 0x27272A, roughness: 0.4, metalness: 0.65 }});
  const chairPlasticMat = new THREE.MeshStandardMaterial({{ color: 0x334155, roughness: 0.6 }});
  const paperMat = new THREE.MeshStandardMaterial({{ color: 0xFFFFFF, roughness: 0.9 }});
  const penMat = new THREE.MeshStandardMaterial({{ color: 0x2563EB, roughness: 0.3 }});
  const pantsMat = new THREE.MeshStandardMaterial({{ color: 0x1E293B, roughness: 0.85 }});
  const shoeMat = new THREE.MeshStandardMaterial({{ color: 0x18181B, roughness: 0.7 }});

  const skinTones = [0xE0AC69, 0xC68642, 0xD49A6A, 0xA56B46, 0xF1C27D];
  const hairTones = [0x18181B, 0x271C19, 0x362419];

  // --- INVIGILATOR DESK & STAFF ---
  const invDeskGrp = new THREE.Group();
  const invTop = new THREE.Mesh(
    new THREE.BoxGeometry(1.65, 0.07, 0.78),
    new THREE.MeshStandardMaterial({{ map: darkWoodTex, roughness: 0.5 }})
  );
  invTop.position.set(0, 0.8, 0);
  invTop.castShadow = true;
  invDeskGrp.add(invTop);

  const invBody = new THREE.Mesh(
    new THREE.BoxGeometry(1.52, 0.74, 0.66),
    new THREE.MeshStandardMaterial({{ color: 0x3F2E21, roughness: 0.75 }})
  );
  invBody.position.set(0, 0.39, 0);
  invBody.castShadow = true;
  invDeskGrp.add(invBody);

  // Attendance folder on invigilator desk
  const folder = new THREE.Mesh(
    new THREE.BoxGeometry(0.36, 0.02, 0.26),
    new THREE.MeshStandardMaterial({{ color: 0xD2FF00, roughness: 0.5 }})
  );
  folder.position.set(0.25, 0.845, 0.05);
  invDeskGrp.add(folder);

  invDeskGrp.position.set(0, 0.16, -roomD / 2 + 1.32);
  scene.add(invDeskGrp);

  function addStandingStaff(x, y, z, shirtHex, roleTag, personId, badgeHex) {{
    const g = new THREE.Group();
    const legGeo = new THREE.CylinderGeometry(0.065, 0.06, 0.82, 10);
    const l1 = new THREE.Mesh(legGeo, pantsMat); l1.position.set(-0.09, 0.41, 0); l1.castShadow = true; g.add(l1);
    const l2 = new THREE.Mesh(legGeo, pantsMat); l2.position.set(0.09, 0.41, 0); l2.castShadow = true; g.add(l2);

    const torso = new THREE.Mesh(
      new THREE.BoxGeometry(0.36, 0.54, 0.22),
      new THREE.MeshStandardMaterial({{ color: shirtHex, roughness: 0.75 }})
    );
    torso.position.set(0, 1.07, 0);
    torso.castShadow = true;
    g.add(torso);

    const head = new THREE.Mesh(
      new THREE.SphereGeometry(0.13, 16, 16),
      new THREE.MeshStandardMaterial({{ color: 0xD49A6A, roughness: 0.65 }})
    );
    head.position.set(0, 1.49, 0);
    head.castShadow = true;
    g.add(head);

    const hair = new THREE.Mesh(
      new THREE.SphereGeometry(0.135, 14, 12, 0, Math.PI * 2, 0, Math.PI * 0.55),
      new THREE.MeshStandardMaterial({{ color: 0x18181B, roughness: 0.85 }})
    );
    hair.position.set(0, 1.50, -0.01);
    g.add(hair);

    const sp = createStaffSprite(roleTag, personId, badgeHex);
    sp.position.set(0, 1.92, 0);
    g.add(sp);

    g.position.set(x, y, z);
    scene.add(g);
  }}

  DATA.faculty.slice(0, 2).forEach((fid, idx) => {{
    const fx = idx === 0 ? -1.45 : 1.45;
    addStandingStaff(fx, 0.16, -roomD / 2 + 1.25, 0x0F172A, 'INVIGILATOR', fid, '#D2FF00');
  }});
  DATA.tas.slice(0, 2).forEach((tid, idx) => {{
    const tx = idx === 0 ? -roomW / 2 + 0.95 : roomW / 2 - 0.95;
    addStandingStaff(tx, 0, -roomD / 2 + frontZone + 0.4, 0x334155, 'TA', tid, '#38BDF8');
  }});

  // --- BUILD DESKS, CHAIRS & BRANCH-LABELLED STUDENTS ---
  const interactiveMeshes = [];
  const labelEntries = [];
  const pulseRings = [];

  const firstRowZ = -roomD / 2 + frontZone + 0.65;

  DATA.seats.forEach((seat, idx) => {{
    const x = (seat.column - (nCols + 1) / 2) * colSpacing;
    const z = firstRowZ + (seat.row - 1) * rowSpacing;

    const unit = new THREE.Group();
    unit.position.set(x, 0, z);

    // Desk
    const top = new THREE.Mesh(deskTopGeo, deskTopMat);
    top.position.set(0, 0.74, 0);
    top.castShadow = true;
    top.receiveShadow = true;
    unit.add(top);

    const panel = new THREE.Mesh(deskPanelGeo, metalMat);
    panel.position.set(0, 0.54, -0.25);
    panel.castShadow = true;
    unit.add(panel);

    [[-0.53, -0.25], [0.53, -0.25], [-0.53, 0.25], [0.53, 0.25]].forEach(([lx, lz]) => {{
      const leg = new THREE.Mesh(deskLegGeo, metalMat);
      leg.position.set(lx, 0.36, lz);
      leg.castShadow = true;
      unit.add(leg);
    }});

    // Chair behind desk (+Z side, facing -Z toward blackboard)
    const chairZ = 0.48;
    const cSeat = new THREE.Mesh(chairSeatGeo, chairPlasticMat);
    cSeat.position.set(0, 0.44, chairZ);
    cSeat.castShadow = true;
    unit.add(cSeat);

    const cBack = new THREE.Mesh(chairBackGeo, chairPlasticMat);
    cBack.position.set(0, 0.67, chairZ + 0.2);
    cBack.castShadow = true;
    unit.add(cBack);

    [[-0.19, -0.18], [0.19, -0.18], [-0.19, 0.18], [0.19, 0.18]].forEach(([cx, cz]) => {{
      const cLeg = new THREE.Mesh(chairLegGeo, metalMat);
      cLeg.position.set(cx, 0.22, chairZ + cz);
      unit.add(cLeg);
    }});

    if (seat.occupied) {{
      const pal = DATA.palette[seat.department] || {{ bg: '#1E293B', fg: '#F8FAFC', accent: '#64748B' }};
      const isDimmed = Boolean(seat.dimmed);
      const shirtColor = new THREE.Color(pal.accent);
      if (isDimmed) {{
        shirtColor.lerp(new THREE.Color(0x3F3F46), 0.72);
      }}

      // Exam answer booklet + pen on desk
      const paper = new THREE.Mesh(paperGeo, paperMat);
      paper.position.set(-0.04, 0.772, 0.04);
      paper.rotation.y = (idx % 3 - 1) * 0.05;
      unit.add(paper);

      const pen = new THREE.Mesh(new THREE.CylinderGeometry(0.008, 0.008, 0.14, 6), penMat);
      pen.rotation.z = Math.PI / 2;
      pen.rotation.y = 0.35;
      pen.position.set(0.18, 0.775, 0.06);
      unit.add(pen);

      // Front branch color accent strip on desk modesty panel
      const stripMat = new THREE.MeshStandardMaterial({{
        color: shirtColor,
        emissive: shirtColor,
        emissiveIntensity: isDimmed ? 0.05 : 0.35,
        roughness: 0.4,
      }});
      const strip = new THREE.Mesh(new THREE.BoxGeometry(1.08, 0.07, 0.036), stripMat);
      strip.position.set(0, 0.66, -0.26);
      unit.add(strip);

      // Seated Student Figure
      const studentGrp = new THREE.Group();
      const shirtMat = new THREE.MeshStandardMaterial({{
        color: shirtColor,
        roughness: 0.72,
        transparent: isDimmed,
        opacity: isDimmed ? 0.38 : 1.0,
      }});
      const skinMat = new THREE.MeshStandardMaterial({{
        color: skinTones[idx % skinTones.length],
        roughness: 0.65,
        transparent: isDimmed,
        opacity: isDimmed ? 0.38 : 1.0,
      }});
      const hairMat = new THREE.MeshStandardMaterial({{
        color: hairTones[idx % hairTones.length],
        roughness: 0.85,
        transparent: isDimmed,
        opacity: isDimmed ? 0.38 : 1.0,
      }});
      const stuPantsMat = isDimmed
        ? new THREE.MeshStandardMaterial({{ color: 0x27272A, roughness: 0.85, transparent: true, opacity: 0.38 }})
        : pantsMat;

      // Thighs (seated on chair)
      const thighGeo = new THREE.BoxGeometry(0.13, 0.11, 0.38);
      [-0.095, 0.095].forEach(ox => {{
        const th = new THREE.Mesh(thighGeo, stuPantsMat);
        th.position.set(ox, 0.51, chairZ - 0.12);
        studentGrp.add(th);

        const shin = new THREE.Mesh(new THREE.BoxGeometry(0.11, 0.42, 0.11), stuPantsMat);
        shin.position.set(ox, 0.25, chairZ - 0.27);
        studentGrp.add(shin);

        const shoe = new THREE.Mesh(new THREE.BoxGeometry(0.12, 0.06, 0.2), shoeMat);
        shoe.position.set(ox, 0.03, chairZ - 0.31);
        studentGrp.add(shoe);
      }});

      // Torso (branch-colored hoodie/shirt)
      const torso = new THREE.Mesh(new THREE.BoxGeometry(0.36, 0.45, 0.21), shirtMat);
      torso.position.set(0, 0.77, chairZ + 0.02);
      torso.rotation.x = -0.14; // slight forward lean while writing
      torso.castShadow = !isDimmed;
      studentGrp.add(torso);

      // Shoulders rounded cap
      const shoulders = new THREE.Mesh(new THREE.CylinderGeometry(0.105, 0.105, 0.41, 10), shirtMat);
      shoulders.rotation.z = Math.PI / 2;
      shoulders.position.set(0, 0.96, chairZ - 0.01);
      studentGrp.add(shoulders);

      // Arms reaching forward onto desk
      const armGeo = new THREE.CylinderGeometry(0.048, 0.042, 0.42, 8);
      [-0.21, 0.21].forEach((ax, aIdx) => {{
        const arm = new THREE.Mesh(armGeo, shirtMat);
        arm.rotation.x = Math.PI / 2 - 0.25;
        arm.rotation.z = aIdx === 0 ? -0.18 : 0.18;
        arm.position.set(ax * 0.85, 0.82, chairZ - 0.2);
        studentGrp.add(arm);
      }});

      // Head & Hair
      const head = new THREE.Mesh(new THREE.SphereGeometry(0.128, 16, 16), skinMat);
      head.position.set(0, 1.13, chairZ - 0.03);
      head.castShadow = !isDimmed;
      studentGrp.add(head);

      const hair = new THREE.Mesh(
        new THREE.SphereGeometry(0.134, 14, 12, 0, Math.PI * 2, 0, Math.PI * 0.58),
        hairMat
      );
      hair.position.set(0, 1.14, chairZ - 0.01);
      hair.rotation.x = -0.15;
      studentGrp.add(hair);

      unit.add(studentGrp);

      // PwD or Changed Seat Highlight Ring on floor
      if (seat.is_changed || (seat.requires_ground_floor && !isDimmed)) {{
        const ringColor = seat.is_changed ? 0xD2FF00 : 0x38BDF8;
        const ring = new THREE.Mesh(
          new THREE.RingGeometry(0.58, 0.67, 28),
          new THREE.MeshBasicMaterial({{ color: ringColor, side: THREE.DoubleSide, transparent: true, opacity: 0.85 }})
        );
        ring.rotation.x = -Math.PI / 2;
        ring.position.set(0, 0.015, 0.2);
        unit.add(ring);
        if (seat.is_changed) pulseRings.push(ring);
      }}

      // Floating Branch-Wise Label + thin stem
      const stem = new THREE.Mesh(
        new THREE.CylinderGeometry(0.008, 0.008, 0.22, 6),
        new THREE.MeshBasicMaterial({{ color: pal.accent, transparent: true, opacity: isDimmed ? 0.15 : 0.65 }})
      );
      stem.position.set(0, 1.4, chairZ - 0.03);
      unit.add(stem);

      const spriteFull = createLabelSprite(
        seat.department, seat.student_id, seat.seat_id,
        pal.accent, pal.bg, pal.fg,
        Boolean(seat.requires_ground_floor), Boolean(seat.is_changed), isDimmed, 'full'
      );
      spriteFull.position.set(0, 1.66, chairZ - 0.03);
      unit.add(spriteFull);

      const spriteBranch = createLabelSprite(
        seat.department, seat.student_id, seat.seat_id,
        pal.accent, pal.bg, pal.fg,
        Boolean(seat.requires_ground_floor), Boolean(seat.is_changed), isDimmed, 'branch'
      );
      spriteBranch.position.set(0, 1.66, chairZ - 0.03);
      spriteBranch.visible = false;
      unit.add(spriteBranch);

      labelEntries.push({{ full: spriteFull, branch: spriteBranch, stem }});

      // Invisible forgiving hitbox for hover/click inspection
      const hitBox = new THREE.Mesh(
        new THREE.BoxGeometry(1.22, 1.8, 1.15),
        new THREE.MeshBasicMaterial({{ visible: false }})
      );
      hitBox.position.set(0, 0.9, 0.22);
      hitBox.userData = {{ seat, pal }};
      unit.add(hitBox);
      interactiveMeshes.push(hitBox);
    }}

    scene.add(unit);
  }});

  // --- SMOOTH DAMPED ORBIT CAMERA CONTROLLER (Zero External Dependencies) ---
  const baseRadius = Math.max(roomW, roomD) * 1.15;
  const target = new THREE.Vector3(0, 0.7, 0.2);
  const desiredTarget = target.clone();
  const spherical = {{ theta: 0.62, phi: 1.02, radius: baseRadius }};
  const desired = {{ theta: 0.62, phi: 1.02, radius: baseRadius }};

  let autoTour = false;
  let labelMode = 'full'; // 'full' -> 'branch' -> 'off'

  window.setPreset = function(name) {{
    autoTour = false;
    document.getElementById('btnTour').classList.remove('active');
    ['btnIso', 'btnFront', 'btnBack', 'btnTop'].forEach(id =>
      document.getElementById(id).classList.remove('active')
    );

    if (name === 'iso') {{
      document.getElementById('btnIso').classList.add('active');
      desiredTarget.set(0, 0.7, 0.2);
      desired.theta = 0.62; desired.phi = 1.02; desired.radius = baseRadius;
    }} else if (name === 'front') {{
      document.getElementById('btnFront').classList.add('active');
      desiredTarget.set(0, 0.95, 0.8);
      desired.theta = 0.0; desired.phi = 1.24; desired.radius = roomD * 0.56;
    }} else if (name === 'back') {{
      document.getElementById('btnBack').classList.add('active');
      desiredTarget.set(0, 1.1, -1.0);
      desired.theta = Math.PI; desired.phi = 1.2; desired.radius = roomD * 0.72;
    }} else if (name === 'top') {{
      document.getElementById('btnTop').classList.add('active');
      desiredTarget.set(0, 0.4, 0.2);
      desired.theta = 0.0; desired.phi = 0.14; desired.radius = baseRadius * 1.12;
    }}
  }};

  window.toggleTour = function() {{
    autoTour = !autoTour;
    document.getElementById('btnTour').classList.toggle('active', autoTour);
  }};

  window.cycleLabels = function() {{
    const btn = document.getElementById('btnLabels');
    if (labelMode === 'full') {{
      labelMode = 'branch';
      btn.textContent = 'Labels: Branch';
      btn.classList.add('active');
    }} else if (labelMode === 'branch') {{
      labelMode = 'off';
      btn.textContent = 'Labels: Off';
      btn.classList.remove('active');
    }} else {{
      labelMode = 'full';
      btn.textContent = 'Labels: Full';
      btn.classList.add('active');
    }}
    labelEntries.forEach(e => {{
      e.full.visible = (labelMode === 'full');
      e.branch.visible = (labelMode === 'branch');
      e.stem.visible = (labelMode !== 'off');
    }});
  }};

  // Pointer Controls (Orbit, Pan, Zoom)
  let isDragging = false;
  let dragMode = 'orbit';
  let prevX = 0, prevY = 0;
  let downX = 0, downY = 0;

  const dom = renderer.domElement;
  dom.addEventListener('contextmenu', e => e.preventDefault());

  dom.addEventListener('pointerdown', e => {{
    isDragging = true;
    autoTour = false;
    document.getElementById('btnTour').classList.remove('active');
    dragMode = (e.button === 2 || e.shiftKey) ? 'pan' : 'orbit';
    prevX = downX = e.clientX;
    prevY = downY = e.clientY;
    dom.setPointerCapture(e.pointerId);
  }});

  dom.addEventListener('pointermove', e => {{
    if (isDragging) {{
      const dx = e.clientX - prevX;
      const dy = e.clientY - prevY;
      prevX = e.clientX;
      prevY = e.clientY;

      if (dragMode === 'orbit') {{
        desired.theta -= dx * 0.0075;
        desired.phi = Math.max(0.12, Math.min(Math.PI / 2 - 0.04, desired.phi - dy * 0.0065));
      }} else {{
        const panScale = desired.radius * 0.0014;
        const rightX = Math.cos(spherical.theta);
        const rightZ = -Math.sin(spherical.theta);
        const fwdX = -Math.sin(spherical.theta);
        const fwdZ = -Math.cos(spherical.theta);
        desiredTarget.x -= (dx * rightX - dy * fwdX) * panScale;
        desiredTarget.z -= (dx * rightZ - dy * fwdZ) * panScale;
      }}
      return;
    }}
    updateHover(e);
  }});

  dom.addEventListener('pointerup', e => {{
    const moved = Math.hypot(e.clientX - downX, e.clientY - downY);
    isDragging = false;
    if (moved < 5) {{
      handleClick(e);
    }}
  }});

  dom.addEventListener('wheel', e => {{
    e.preventDefault();
    desired.radius = Math.max(4.5, Math.min(baseRadius * 1.9, desired.radius * (1 + e.deltaY * 0.0011)));
  }}, {{ passive: false }});

  // --- RAYCASTER HOVER & CLICK INSPECTOR ---
  const raycaster = new THREE.Raycaster();
  const mouse = new THREE.Vector2();
  const inspectorEl = document.getElementById('hudInspector');
  const hintEl = document.getElementById('hudHint');
  let lockedSeat = null;

  function renderInspector(hitObj) {{
    if (!hitObj) {{
      inspectorEl.style.display = 'none';
      hintEl.style.display = 'block';
      return;
    }}
    const {{ seat, pal }} = hitObj.userData;
    const pwdLine = seat.requires_ground_floor ? '♿ Ground Floor Priority (PwD)' : 'Standard Access';
    const chgHtml = seat.change_note ? `<div class="insp-change">⚡ MOVED: ${{seat.change_note}}</div>` : '';
    inspectorEl.innerHTML =
      `<div class="insp-head">` +
        `<span class="insp-branch" style="background:${{pal.bg}};color:${{pal.fg}};border:1px solid ${{pal.accent}};">${{seat.department}} • SEM ${{seat.semester}}</span>` +
        `<span class="insp-seat">SEAT ${{seat.seat_id}}</span>` +
      `</div>` +
      `<div class="insp-stu">${{seat.student_id}}</div>` +
      `<div class="insp-meta">` +
        `<b>Course:</b> ${{seat.exam_id}}<br/>` +
        `<b>Position:</b> Row ${{seat.row}}, Column ${{seat.column}}<br/>` +
        `<b>Access:</b> ${{pwdLine}}` +
      `</div>` +
      chgHtml;
    inspectorEl.style.display = 'block';
    hintEl.style.display = 'none';
  }}

  function pickSeat(e) {{
    const rect = dom.getBoundingClientRect();
    mouse.x = ((e.clientX - rect.left) / rect.width) * 2 - 1;
    mouse.y = -((e.clientY - rect.top) / rect.height) * 2 + 1;
    raycaster.setFromCamera(mouse, camera);
    const hits = raycaster.intersectObjects(interactiveMeshes, false);
    return hits.length > 0 ? hits[0].object : null;
  }}

  function updateHover(e) {{
    const hit = pickSeat(e);
    dom.style.cursor = hit ? 'pointer' : 'grab';
    if (!lockedSeat) renderInspector(hit);
  }}

  function handleClick(e) {{
    const hit = pickSeat(e);
    if (hit) {{
      lockedSeat = hit;
      renderInspector(hit);
    }} else {{
      lockedSeat = null;
      renderInspector(null);
    }}
  }}

  // Resize listener
  window.addEventListener('resize', () => {{
    const w = container.clientWidth;
    const h = container.clientHeight;
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
    renderer.setSize(w, h);
  }});

  // Animation Loop
  let clock = 0;
  function animate() {{
    requestAnimationFrame(animate);
    clock += 0.04;

    if (autoTour) {{
      desired.theta += 0.0045;
    }}

    spherical.theta += (desired.theta - spherical.theta) * 0.1;
    spherical.phi += (desired.phi - spherical.phi) * 0.1;
    spherical.radius += (desired.radius - spherical.radius) * 0.1;
    target.lerp(desiredTarget, 0.1);

    camera.position.set(
      target.x + spherical.radius * Math.sin(spherical.phi) * Math.sin(spherical.theta),
      target.y + spherical.radius * Math.cos(spherical.phi),
      target.z + spherical.radius * Math.sin(spherical.phi) * Math.cos(spherical.theta)
    );
    camera.lookAt(target);

    // Subtle pulse on moved seats
    pulseRings.forEach(r => {{
      const s = 1 + 0.08 * Math.sin(clock * 2.2);
      r.scale.set(s, s, 1);
    }});

    renderer.render(scene, camera);
  }}
  animate();
}}

// Wait briefly if fallback script is loading
window.addEventListener('load', () => {{
  if (typeof THREE !== 'undefined') boot3D();
  else setTimeout(boot3D, 600);
}});
</script>
</body>
</html>"""

    components.html(html, height=height + 8, scrolling=False)