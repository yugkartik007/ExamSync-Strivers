from __future__ import annotations
import base64
import io
from pathlib import Path
from PIL import Image, ImageOps
import streamlit as st
import streamlit.components.v1 as components

BASE_DIR = Path(__file__).resolve().parent


def _load_avatar_uri(stem: str) -> str | None:
    """Finds <stem>.jpg/.jpeg/.png/.webp, center-crops to 256x256, and returns a data URI."""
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
                        im.save(buf, format="JPEG", quality=90, optimize=True)
                        b64 = base64.b64encode(buf.getvalue()).decode("utf-8")
                        return f"data:image/jpeg;base64,{b64}"
                except Exception:
                    b64 = base64.b64encode(p.read_bytes()).decode("utf-8")
                    return f"data:image/jpeg;base64,{b64}"
    return None


def _render_fullscreen_3d_backdrop() -> None:
    """Full-viewport (100vw x 100vh) Three.js crystal gyroscope backdrop sitting cleanly behind the webpage."""
    html = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body {
    width: 100vw;
    height: 100vh;
    overflow: hidden;
    background: #050608;
    font-family: 'JetBrains Mono', 'SF Mono', Menlo, monospace;
    user-select: none;
  }
  #bg-stage {
    position: fixed;
    inset: 0;
    width: 100vw;
    height: 100vh;
    overflow: hidden;
    background:
      radial-gradient(ellipse 58% 62% at 73% 48%, rgba(210, 255, 0, 0.11) 0%, rgba(56, 189, 248, 0.06) 42%, transparent 74%),
      radial-gradient(ellipse 46% 52% at 14% 86%, rgba(56, 189, 248, 0.085) 0%, transparent 66%),
      radial-gradient(ellipse 42% 40% at 18% 12%, rgba(210, 255, 0, 0.055) 0%, transparent 65%),
      #050608;
  }
  canvas {
    display: block;
    width: 100vw;
    height: 100vh;
    cursor: grab;
  }
  canvas:active { cursor: grabbing; }

  @keyframes hudDriftA {
    0%, 100% { transform: translateY(0px); }
    50% { transform: translateY(-8px); }
  }
  @keyframes hudDriftB {
    0%, 100% { transform: translateY(0px); }
    50% { transform: translateY(8px); }
  }
  .hud-pill {
    position: fixed;
    pointer-events: none;
    padding: 8px 15px;
    border-radius: 999px;
    font-size: 10.5px;
    font-weight: 700;
    letter-spacing: 0.15em;
    color: #F4F4F5;
    background: linear-gradient(145deg, rgba(22, 26, 36, 0.72), rgba(9, 11, 16, 0.84));
    backdrop-filter: blur(14px);
    -webkit-backdrop-filter: blur(14px);
    border: 1px solid rgba(255, 255, 255, 0.13);
    box-shadow: 0 14px 32px -12px rgba(0, 0, 0, 0.85), inset 0 1px 0 rgba(255, 255, 255, 0.12);
    display: inline-flex;
    align-items: center;
    gap: 8px;
    z-index: 4;
  }
  .hud-pill .dot {
    width: 6.5px;
    height: 6.5px;
    border-radius: 50%;
  }
  .hud-top-right {
    top: 13%;
    right: 6%;
    border-color: rgba(210, 255, 0, 0.34);
    animation: hudDriftA 5.4s ease-in-out infinite;
  }
  .hud-bot-right {
    bottom: 11%;
    right: 7%;
    border-color: rgba(56, 189, 248, 0.36);
    animation: hudDriftB 6.1s ease-in-out infinite;
  }
  .bg-reticle {
    position: fixed;
    font-size: 13px;
    color: rgba(255, 255, 255, 0.16);
    pointer-events: none;
    z-index: 3;
  }
  .r-tl { top: 20px; left: 24px; }
  .r-tr { top: 20px; right: 24px; }
  .r-bl { bottom: 20px; left: 24px; }
  .r-br { bottom: 20px; right: 24px; }

  .drag-caption {
    position: fixed;
    bottom: 22px;
    right: 50%;
    transform: translateX(50%);
    font-size: 9.5px;
    letter-spacing: 0.2em;
    color: rgba(161, 161, 170, 0.42);
    text-transform: uppercase;
    pointer-events: none;
    z-index: 3;
  }
  @media (max-width: 960px) {
    .hud-pill { display: none; }
  }
</style>
</head>
<body>
<div id="bg-stage">
  <span class="bg-reticle r-tl">+</span>
  <span class="bg-reticle r-tr">+</span>
  <span class="bg-reticle r-bl">+</span>
  <span class="bg-reticle r-br">+</span>
  <div class="hud-pill hud-top-right">
    <span class="dot" style="background:#D2FF00; box-shadow:0 0 10px #D2FF00;"></span>0 CLASHES • MILP
  </div>
  <div class="hud-pill hud-bot-right">
    <span class="dot" style="background:#38BDF8; box-shadow:0 0 10px #38BDF8;"></span>3D DIGITAL TWIN
  </div>
  <div class="drag-caption">Interactive 3D Core • Drag Background to Spin</div>
</div>

<script src="https://cdn.jsdelivr.net/npm/three@0.128.0/build/three.min.js"
        onerror="var s=document.createElement('script');s.src='https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js';document.head.appendChild(s);"></script>

<script>
function bootFullscreen3D() {
  if (typeof THREE === 'undefined') return;
  const stage = document.getElementById('bg-stage');
  let w = window.innerWidth || 1280;
  let h = window.innerHeight || 760;

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(40, w / h, 0.1, 120);
  camera.position.set(0, 0.15, 10.6);

  const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, powerPreference: 'high-performance' });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.setSize(w, h);
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.32;
  stage.appendChild(renderer.domElement);

  // Studio 4-Point Lighting for crisp metallic reflections & glowing crystal facets
  scene.add(new THREE.AmbientLight(0xB8C7E0, 0.65));

  const keyLime = new THREE.PointLight(0xD2FF00, 3.8, 26);
  keyLime.position.set(6.5, 4.2, 6.2);
  scene.add(keyLime);

  const fillCyan = new THREE.PointLight(0x38BDF8, 3.4, 26);
  fillCyan.position.set(-4.5, -3.5, 5.5);
  scene.add(fillCyan);

  const rimWhite = new THREE.DirectionalLight(0xFFFFFF, 1.55);
  rimWhite.position.set(2.5, 7.5, -5.0);
  scene.add(rimWhite);

  const coreBackGlow = new THREE.PointLight(0xA3E635, 2.2, 14);
  coreBackGlow.position.set(2.0, 0.0, -2.6);
  scene.add(coreBackGlow);

  // Architectural Horizon Dot Grid spanning full bottom depth
  const gridDots = [];
  const gxCount = 26, gzCount = 16;
  const gPos = new Float32Array(gxCount * gzCount * 3);
  const gCol = new Float32Array(gxCount * gzCount * 3);
  const cDim = new THREE.Color(0x334155);
  const cAccent = new THREE.Color(0xD2FF00);
  let gi = 0;
  for (let ix = 0; ix < gxCount; ix++) {
    for (let iz = 0; iz < gzCount; iz++) {
      const px = (ix - (gxCount - 1) / 2) * 0.95;
      const pz = -2.0 - iz * 0.85;
      gPos[gi * 3] = px;
      gPos[gi * 3 + 1] = -3.65;
      gPos[gi * 3 + 2] = pz;
      const mix = Math.max(0, 1 - iz / gzCount) * 0.45;
      const c = cDim.clone().lerp(cAccent, mix * 0.28);
      gCol[gi * 3] = c.r; gCol[gi * 3 + 1] = c.g; gCol[gi * 3 + 2] = c.b;
      gi++;
    }
  }
  const gGeo = new THREE.BufferGeometry();
  gGeo.setAttribute('position', new THREE.BufferAttribute(gPos, 3));
  gGeo.setAttribute('color', new THREE.BufferAttribute(gCol, 3));
  const floorDots = new THREE.Points(
    gGeo,
    new THREE.PointsMaterial({ size: 0.055, vertexColors: true, transparent: true, opacity: 0.48 })
  );
  scene.add(floorDots);

  // Master 3D Sculpture Group
  const rig = new THREE.Group();
  scene.add(rig);

  // 1. Renovated Dual-Layer Crystal Geodesic Core
  const outerIcoGeo = new THREE.IcosahedronGeometry(1.36, 0);
  const outerIcoMat = new THREE.MeshPhysicalMaterial({
    color: 0x162438,
    emissive: 0x0B1622,
    emissiveIntensity: 0.6,
    roughness: 0.09,
    metalness: 0.42,
    clearcoat: 1.0,
    clearcoatRoughness: 0.06,
    transparent: true,
    opacity: 0.72,
    flatShading: true,
  });
  const outerIco = new THREE.Mesh(outerIcoGeo, outerIcoMat);
  rig.add(outerIco);

  // Luminous Beveled Wireframe Edges
  const icoWire = new THREE.LineSegments(
    new THREE.EdgesGeometry(outerIcoGeo),
    new THREE.LineBasicMaterial({ color: 0xD2FF00, transparent: true, opacity: 0.92 })
  );
  icoWire.scale.setScalar(1.012);
  outerIco.add(icoWire);

  // Glowing Vertex Nodes at Every Corner of the Icosahedron
  const vAttr = outerIcoGeo.attributes.position;
  const seenVerts = new Set();
  const nodeGeo = new THREE.SphereGeometry(0.052, 12, 12);
  const nodeMat = new THREE.MeshBasicMaterial({ color: 0xEEFF88 });
  for (let i = 0; i < vAttr.count; i++) {
    const vx = vAttr.getX(i), vy = vAttr.getY(i), vz = vAttr.getZ(i);
    const key = `${vx.toFixed(2)},${vy.toFixed(2)},${vz.toFixed(2)}`;
    if (!seenVerts.has(key)) {
      seenVerts.add(key);
      const n = new THREE.Mesh(nodeGeo, nodeMat);
      n.position.set(vx * 1.015, vy * 1.015, vz * 1.015);
      outerIco.add(n);
    }
  }

  // Secondary Cyan Geodesic Cage inside
  const innerCageGeo = new THREE.IcosahedronGeometry(0.92, 1);
  const innerCage = new THREE.LineSegments(
    new THREE.WireframeGeometry(innerCageGeo),
    new THREE.LineBasicMaterial({ color: 0x38BDF8, transparent: true, opacity: 0.42 })
  );
  rig.add(innerCage);

  // Radiant Energy Nucleus
  const nucleus = new THREE.Mesh(
    new THREE.OctahedronGeometry(0.56, 0),
    new THREE.MeshStandardMaterial({
      color: 0xD2FF00,
      emissive: 0xBEF264,
      emissiveIntensity: 1.25,
      roughness: 0.14,
      metalness: 0.35,
    })
  );
  rig.add(nucleus);

  // Soft Volumetric Halo Sprite Behind Core
  function makeHaloTexture() {
    const c = document.createElement('canvas');
    c.width = 256; c.height = 256;
    const ctx = c.getContext('2d');
    const g = ctx.createRadialGradient(128, 128, 8, 128, 128, 128);
    g.addColorStop(0, 'rgba(210, 255, 0, 0.32)');
    g.addColorStop(0.45, 'rgba(56, 189, 248, 0.12)');
    g.addColorStop(1, 'rgba(0, 0, 0, 0)');
    ctx.fillStyle = g;
    ctx.fillRect(0, 0, 256, 256);
    return new THREE.CanvasTexture(c);
  }
  const coreHalo = new THREE.Sprite(
    new THREE.SpriteMaterial({ map: makeHaloTexture(), transparent: true, depthWrite: false, blending: THREE.AdditiveBlending })
  );
  coreHalo.scale.set(5.4, 5.4, 1);
  rig.add(coreHalo);

  // 2. Precision Brushed-Titanium + Neon Gyroscope Rings with Degree Ticks & Racing Beacons
  const beacons = [];
  function makePrecisionRing(radius, tube, metalHex, glowHex, tiltX, tiltY, tickCount) {
    const g = new THREE.Group();
    const mainTorus = new THREE.Mesh(
      new THREE.TorusGeometry(radius, tube, 24, 140),
      new THREE.MeshStandardMaterial({ color: metalHex, roughness: 0.18, metalness: 0.94 })
    );
    const neonFront = new THREE.Mesh(
      new THREE.TorusGeometry(radius, tube * 0.32, 12, 140),
      new THREE.MeshBasicMaterial({ color: glowHex, transparent: true, opacity: 0.95 })
    );
    neonFront.position.z = tube * 0.88;
    const neonBack = neonFront.clone();
    neonBack.position.z = -tube * 0.88;
    g.add(mainTorus, neonFront, neonBack);

    // Subtle precision degree ticks around the inner rim
    const tickGeo = new THREE.BoxGeometry(0.022, 0.085, 0.022);
    const tickMat = new THREE.MeshBasicMaterial({ color: glowHex, transparent: true, opacity: 0.55 });
    for (let i = 0; i < tickCount; i++) {
      const ang = (i / tickCount) * Math.PI * 2;
      const tick = new THREE.Mesh(tickGeo, tickMat);
      tick.position.set(Math.cos(ang) * (radius - tube * 1.9), Math.sin(ang) * (radius - tube * 1.9), 0);
      tick.rotation.z = ang + Math.PI / 2;
      g.add(tick);
    }

    // Racing Crystal Satellite Node on this ring
    const sat = new THREE.Mesh(
      new THREE.OctahedronGeometry(0.115, 0),
      new THREE.MeshBasicMaterial({ color: glowHex })
    );
    g.add(sat);
    beacons.push({ mesh: sat, radius: radius + tube * 1.6, speed: (beacons.length % 2 === 0 ? 1 : -1) * (0.9 + beacons.length * 0.25), phase: beacons.length * 2.1 });

    g.rotation.set(tiltX, tiltY, 0);
    return g;
  }

  const ring1 = makePrecisionRing(2.08, 0.062, 0x263245, 0xD2FF00, 1.08, 0.42, 36);
  const ring2 = makePrecisionRing(2.44, 0.052, 0x1E293B, 0x38BDF8, -0.78, 0.68, 48);
  const ring3 = makePrecisionRing(2.78, 0.032, 0x334155, 0xD2FF00, 0.34, -0.88, 24);
  rig.add(ring1, ring2, ring3);

  // 3. Full-Viewport Floating Luminous Starfield Particles (spans behind left text & right core)
  const pCount = 260;
  const pPos = new Float32Array(pCount * 3);
  const pCol = new Float32Array(pCount * 3);
  const colLime = new THREE.Color(0xD2FF00);
  const colCyan = new THREE.Color(0x38BDF8);
  const colSlate = new THREE.Color(0xCBD5E1);
  for (let i = 0; i < pCount; i++) {
    pPos[i * 3] = (Math.random() - 0.5) * 20;
    pPos[i * 3 + 1] = (Math.random() - 0.5) * 11;
    pPos[i * 3 + 2] = (Math.random() - 0.5) * 9 - 1.5;
    const c = (i % 4 === 0) ? colLime : ((i % 4 === 1) ? colCyan : colSlate);
    pCol[i * 3] = c.r; pCol[i * 3 + 1] = c.g; pCol[i * 3 + 2] = c.b;
  }
  const pGeo = new THREE.BufferGeometry();
  pGeo.setAttribute('position', new THREE.BufferAttribute(pPos, 3));
  pGeo.setAttribute('color', new THREE.BufferAttribute(pCol, 3));
  const starField = new THREE.Points(
    pGeo,
    new THREE.PointsMaterial({ size: 0.06, vertexColors: true, transparent: true, opacity: 0.78 })
  );
  scene.add(starField);

  // Clip-Proof Responsive Layout Framing
  let baseRigX = 2.4;
  function updateResponsiveLayout() {
    w = window.innerWidth || 1280;
    h = window.innerHeight || 760;
    const aspect = w / Math.max(1, h);
    camera.aspect = aspect;
    camera.updateProjectionMatrix();
    renderer.setSize(w, h);

    const halfH = camera.position.z * Math.tan(THREE.MathUtils.degToRad(camera.fov * 0.5));
    const halfW = halfH * aspect;
    const sculptureRadius = 3.02;

    if (aspect >= 1.18) {
      // Widescreen: position sculpture cleanly in the right half with guaranteed edge padding
      const maxScaleH = (halfH * 0.78) / sculptureRadius;
      const maxScaleW = (halfW * 0.44) / sculptureRadius;
      const s = Math.max(0.62, Math.min(1.06, maxScaleH, maxScaleW));
      rig.scale.setScalar(s);
      const safeMaxX = halfW - sculptureRadius * s - 0.55;
      baseRigX = Math.max(1.2, Math.min(halfW * 0.46, safeMaxX));
      rig.position.x = baseRigX;
      coreBackGlow.position.x = baseRigX;
    } else {
      // Narrow/mobile: center behind content at softer scale
      const s = Math.max(0.55, Math.min(0.85, (halfW * 0.82) / sculptureRadius));
      rig.scale.setScalar(s);
      baseRigX = 0;
      rig.position.x = 0;
      coreBackGlow.position.x = 0;
    }
  }
  updateResponsiveLayout();
  window.addEventListener('resize', updateResponsiveLayout);

  // Mouse Parallax (listens both inside canvas and on parent page if same-origin) + Drag-to-Spin
  let targetRotX = 0.08, targetRotY = -0.22;
  let dragging = false, lastX = 0, lastY = 0;
  let dragOffsetX = 0, dragOffsetY = 0;

  function applyPointerLook(clientX, clientY, vw, vh) {
    const nx = (clientX / Math.max(1, vw)) * 2 - 1;
    const ny = (clientY / Math.max(1, vh)) * 2 - 1;
    targetRotY = nx * 0.36;
    targetRotX = ny * 0.28;
  }

  const dom = renderer.domElement;
  dom.addEventListener('pointerdown', e => {
    dragging = true; lastX = e.clientX; lastY = e.clientY;
    dom.setPointerCapture(e.pointerId);
  });
  dom.addEventListener('pointermove', e => {
    if (dragging) {
      dragOffsetY += (e.clientX - lastX) * 0.0085;
      dragOffsetX += (e.clientY - lastY) * 0.0085;
      lastX = e.clientX; lastY = e.clientY;
    } else {
      applyPointerLook(e.clientX, e.clientY, w, h);
    }
  });
  dom.addEventListener('pointerup', () => { dragging = false; });

  try {
    if (window.parent && window.parent !== window) {
      window.parent.addEventListener('pointermove', e => {
        if (!dragging) applyPointerLook(e.clientX, e.clientY, window.parent.innerWidth, window.parent.innerHeight);
      }, { passive: true });
    }
  } catch (_) {}

  let t = 0;
  function animate() {
    requestAnimationFrame(animate);
    t += 0.013;

    outerIco.rotation.y += 0.0048;
    outerIco.rotation.x += 0.0024;
    innerCage.rotation.y -= 0.0065;
    innerCage.rotation.z += 0.0032;
    nucleus.rotation.y -= 0.014;
    nucleus.rotation.x += 0.008;
    const pulse = 1 + 0.075 * Math.sin(t * 2.5);
    nucleus.scale.setScalar(pulse);

    ring1.rotation.z += 0.0065;
    ring1.rotation.x += 0.0018;
    ring2.rotation.y -= 0.0072;
    ring2.rotation.z -= 0.0024;
    ring3.rotation.x -= 0.0052;
    ring3.rotation.y += 0.0034;

    beacons.forEach(b => {
      const a = t * b.speed + b.phase;
      b.mesh.position.set(Math.cos(a) * b.radius, Math.sin(a) * b.radius, 0);
      b.mesh.rotation.x += 0.04;
      b.mesh.rotation.y += 0.05;
    });

    starField.rotation.y += 0.0009;
    starField.rotation.x = Math.sin(t * 0.3) * 0.03;

    rig.position.y = Math.sin(t * 1.15) * 0.14;
    rig.position.x += (baseRigX - rig.position.x) * 0.08;
    rig.rotation.y += ((targetRotY + dragOffsetY) - rig.rotation.y) * 0.065;
    rig.rotation.x += ((targetRotX + dragOffsetX) - rig.rotation.x) * 0.065;

    renderer.render(scene, camera);
  }
  animate();
}

window.addEventListener('load', () => {
  if (typeof THREE !== 'undefined') bootFullscreen3D();
  else setTimeout(bootFullscreen3D, 500);
});
</script>
</body>
</html>"""
    components.html(html, height=1, scrolling=False)


def render_spatial_front_page(logo_html: str) -> bool:
    """Renders the full-viewport 3D backdrop behind an editorial foreground with real creator portraits."""
    yash_uri = _load_avatar_uri("yash")
    yug_uri = _load_avatar_uri("yug")

    yash_av = f"<img class='fp-photo' src='{yash_uri}' alt='Yash Vardhan'/>" if yash_uri else "<div class='fp-mono'>YV</div>"
    yug_av = f"<img class='fp-photo' src='{yug_uri}' alt='Yug Singh'/>" if yug_uri else "<div class='fp-mono'>YS</div>"

    # Full-viewport seamless background CSS (only active while on the front page)
    st.markdown("""
    <style>
        [data-testid="stSidebar"], [data-testid="stHeader"] { display: none !important; }

        /* Prevent any parent animation/transform from trapping position:fixed */
        [data-testid="stAppViewContainer"],
        [data-testid="stMain"],
        [data-testid="stMainBlockContainer"],
        .block-container {
            animation: none !important;
            transform: none !important;
            filter: none !important;
            background: transparent !important;
        }

        [data-testid="stMainBlockContainer"],
        .block-container {
            padding-top: 7vh !important;
            padding-bottom: 3rem !important;
            padding-left: clamp(1.5rem, 5vw, 5.2rem) !important;
            padding-right: clamp(1.5rem, 5vw, 5.2rem) !important;
            max-width: 1520px !important;
            pointer-events: none !important;
        }

        /* Pin the Three.js iframe edge-to-edge behind the entire webpage */
        [data-testid="stElementContainer"]:has(iframe),
        div.element-container:has(iframe) {
            position: fixed !important;
            inset: 0 !important;
            width: 100vw !important;
            height: 100vh !important;
            z-index: 0 !important;
            margin: 0 !important;
            padding: 0 !important;
            pointer-events: auto !important;
        }
        [data-testid="stElementContainer"]:has(iframe) iframe,
        div.element-container:has(iframe) iframe {
            position: fixed !important;
            inset: 0 !important;
            width: 100vw !important;
            height: 100vh !important;
            border: none !important;
            display: block !important;
        }

        /* Float all foreground content cleanly above the 3D background */
        [data-testid="stElementContainer"]:not(:has(iframe)) {
            position: relative !important;
            z-index: 3 !important;
        }

        @keyframes fpSlideIn {
            0% { opacity: 0; transform: translateY(20px); }
            100% { opacity: 1; transform: translateY(0); }
        }
        .fp-foreground {
            max-width: 640px;
            animation: fpSlideIn 0.75s cubic-bezier(0.16, 1, 0.3, 1) both;
        }
        .fp-crest-row {
            display: inline-flex;
            align-items: center;
            gap: 14px;
            padding: 7px 18px 7px 9px;
            border-radius: 999px;
            background: rgba(14, 17, 24, 0.65);
            backdrop-filter: blur(14px);
            -webkit-backdrop-filter: blur(14px);
            border: 1px solid rgba(255, 255, 255, 0.1);
            margin-bottom: 30px;
            pointer-events: auto;
        }
        .fp-crest-text {
            font-family: 'JetBrains Mono', monospace;
            font-size: 11px;
            font-weight: 600;
            letter-spacing: 0.2em;
            color: #D4D4D8;
            text-transform: uppercase;
        }
        .fp-brand-main {
            font-family: 'Space Grotesk', sans-serif;
            font-size: clamp(54px, 6.2vw, 86px);
            font-weight: 700;
            letter-spacing: -0.048em;
            line-height: 0.93;
            color: #FAFAFA;
            margin: 0;
            text-shadow: 0 12px 42px rgba(0, 0, 0, 0.75);
        }
        .fp-brand-main span {
            background: linear-gradient(120deg, #D2FF00 0%, #F1FF9E 52%, #B5E600 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            filter: drop-shadow(0 0 28px rgba(210, 255, 0, 0.32));
        }
        .fp-brand-sub {
            font-family: 'Space Grotesk', sans-serif;
            font-size: clamp(34px, 4vw, 56px);
            font-weight: 700;
            letter-spacing: -0.03em;
            line-height: 1.06;
            color: #F4F4F5;
            margin-top: 6px;
        }
        .fp-brand-sub em {
            font-family: 'Instrument Serif', Georgia, serif;
            font-style: italic;
            font-weight: 400;
            font-size: clamp(44px, 5vw, 70px);
            letter-spacing: -0.01em;
            color: #D2FF00;
            text-shadow: 0 0 38px rgba(210, 255, 0, 0.36);
            margin-left: 6px;
        }
        .fp-pills {
            display: flex;
            flex-wrap: wrap;
            gap: 9px;
            margin: 22px 0 30px 0;
        }
        .fp-pill {
            font-family: 'JetBrains Mono', monospace;
            font-size: 11px;
            font-weight: 600;
            letter-spacing: 0.05em;
            color: #E4E4E7;
            background: rgba(16, 19, 27, 0.72);
            backdrop-filter: blur(12px);
            -webkit-backdrop-filter: blur(12px);
            border: 1px solid rgba(255, 255, 255, 0.11);
            padding: 6px 13px;
            border-radius: 999px;
        }
        .fp-pill.hi {
            border-color: rgba(210, 255, 0, 0.35);
            color: #D2FF00;
        }
        .fp-creators {
            display: grid;
            grid-template-columns: repeat(2, minmax(0, 1fr));
            gap: 14px;
            margin-bottom: 26px;
            max-width: 560px;
            pointer-events: auto;
        }
        @media (max-width: 640px) { .fp-creators { grid-template-columns: 1fr; } }
        .fp-creator-card {
            display: flex;
            align-items: center;
            gap: 14px;
            padding: 13px 16px;
            border-radius: 18px;
            text-decoration: none !important;
            background: linear-gradient(155deg, rgba(22, 26, 36, 0.78) 0%, rgba(10, 12, 18, 0.88) 100%);
            backdrop-filter: blur(18px);
            -webkit-backdrop-filter: blur(18px);
            border: 1px solid rgba(255, 255, 255, 0.12);
            border-top: 1px solid rgba(255, 255, 255, 0.22);
            box-shadow: 0 20px 44px -22px rgba(0, 0, 0, 0.92);
            transition: transform 0.28s cubic-bezier(0.16, 1, 0.3, 1), border-color 0.28s ease, box-shadow 0.28s ease;
        }
        .fp-creator-card:hover {
            transform: translateY(-4px);
            border-color: var(--cc-accent);
            box-shadow: 0 22px 48px -20px var(--cc-glow), 0 0 0 1px var(--cc-accent);
        }
        .fp-photo {
            width: 58px;
            height: 58px;
            border-radius: 50%;
            object-fit: cover;
            object-position: center top;
            border: 2.5px solid var(--cc-accent);
            box-shadow: 0 0 20px var(--cc-glow);
            flex-shrink: 0;
        }
        .fp-mono {
            width: 58px;
            height: 58px;
            border-radius: 50%;
            display: flex;
            align-items: center;
            justify-content: center;
            font-family: 'Space Grotesk', sans-serif;
            font-size: 19px;
            font-weight: 700;
            color: #FFFFFF;
            background: radial-gradient(circle at 30% 30%, var(--cc-glow), #131620 75%);
            border: 2.5px solid var(--cc-accent);
            flex-shrink: 0;
        }
        .fp-cname {
            font-family: 'Space Grotesk', sans-serif;
            font-size: 16px;
            font-weight: 700;
            color: #FFFFFF;
            line-height: 1.2;
        }
        .fp-cmeta {
            font-family: 'JetBrains Mono', monospace;
            font-size: 10.5px;
            color: #A1A1AA;
            margin-top: 3px;
        }
        .fp-cli {
            font-family: 'JetBrains Mono', monospace;
            font-size: 9.5px;
            color: var(--cc-accent);
            margin-top: 4px;
            letter-spacing: 0.07em;
        }

        /* Make the CTA button fully interactive and luminous over the 3D background */
        .stButton, [data-testid="stButton"] {
            pointer-events: auto !important;
            position: relative !important;
            z-index: 6 !important;
        }
        .stButton > button[kind="primary"] {
            border-radius: 999px !important;
            padding: 0.82rem 1.7rem !important;
            font-size: 15px !important;
            box-shadow: 0 12px 34px -8px rgba(210, 255, 0, 0.55) !important;
        }
    </style>
    """, unsafe_allow_html=True)

    # 1. Mount full-viewport 3D backdrop behind everything
    _render_fullscreen_3d_backdrop()

    # 2. Render clean foreground editorial stack on the left
    entered = False
    st.markdown(f"""
    <div class="fp-foreground">
        <div class="fp-crest-row">
            <div>{logo_html}</div>
            <div class="fp-crest-text">MNNIT ALLAHABAD  •  PRAYAGRAJ</div>
        </div>
        <div class="fp-brand-main">Exam<span>Sync</span></div>
        <div class="fp-brand-sub">by Team <em>Strivers.</em></div>
        <div class="fp-pills">
            <span class="fp-pill">Spatial 3D Seating</span>
            <span class="fp-pill hi">Zero-Clash MILP Engine</span>
            <span class="fp-pill">Live Contingency Repair</span>
        </div>
        <div class="fp-creators">
            <a class="fp-creator-card" style="--cc-accent:#D2FF00; --cc-glow:rgba(210,255,0,0.3);"
               href="https://www.linkedin.com/in/yash-vardhan-77956942a/" target="_blank" rel="noopener noreferrer">
                {yash_av}
                <div>
                    <div class="fp-cname">Yash Vardhan</div>
                    <div class="fp-cmeta">B.Tech CSE • 1st Year</div>
                    <div class="fp-cli">LINKEDIN ↗</div>
                </div>
            </a>
            <a class="fp-creator-card" style="--cc-accent:#38BDF8; --cc-glow:rgba(56,189,248,0.3);"
               href="https://www.linkedin.com/in/yug2007/" target="_blank" rel="noopener noreferrer">
                {yug_av}
                <div>
                    <div class="fp-cname">Yug Singh</div>
                    <div class="fp-cmeta">B.Tech CSE • 1st Year</div>
                    <div class="fp-cli">LINKEDIN ↗</div>
                </div>
            </a>
        </div>
    </div>
    """, unsafe_allow_html=True)

    cta_col, _ = st.columns([0.34, 0.66])
    with cta_col:
        if st.button("Enter ExamSync Studio  →", type="primary", use_container_width=True, key="fp_enter_btn"):
            entered = True

    return entered
