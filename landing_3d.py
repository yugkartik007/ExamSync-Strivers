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


def _render_awwwards_liquid_backdrop() -> None:
    """Full-viewport (100vw x 100vh) custom GLSL liquid-obsidian iridescent sculpture + silk light ribbons."""
    html = r"""<!DOCTYPE html>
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
    background: #040507;
    user-select: none;
  }
  #canvas-stage {
    position: fixed;
    inset: 0;
    width: 100vw;
    height: 100vh;
    background:
      radial-gradient(ellipse 62% 68% at 74% 50%, rgba(210, 255, 0, 0.095) 0%, rgba(56, 189, 248, 0.065) 38%, transparent 72%),
      radial-gradient(ellipse 48% 55% at 10% 92%, rgba(99, 102, 241, 0.085) 0%, transparent 65%),
      radial-gradient(ellipse 40% 38% at 22% 8%, rgba(210, 255, 0, 0.045) 0%, transparent 60%),
      #040507;
  }
  canvas {
    display: block;
    width: 100vw;
    height: 100vh;
    cursor: grab;
  }
  canvas:active { cursor: grabbing; }

  /* Subtle cinematic film-grain texture (prevents dark banding, Awwwards finish) */
  .film-grain {
    position: fixed;
    inset: 0;
    pointer-events: none;
    z-index: 2;
    opacity: 0.032;
    background-image: url("data:image/svg+xml,%3Csvg viewBox='0 0 200 200' xmlns='http://www.w3.org/2000/svg'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.82' numOctaves='3' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)'/%3E%3C/svg%3E");
  }
  /* Subtle architectural vignette */
  .vignette {
    position: fixed;
    inset: 0;
    pointer-events: none;
    z-index: 1;
    background: radial-gradient(ellipse 88% 88% at 50% 50%, transparent 56%, rgba(2, 3, 5, 0.72) 100%);
  }
</style>
</head>
<body>
<div id="canvas-stage"></div>
<div class="vignette"></div>
<div class="film-grain"></div>

<script src="https://cdn.jsdelivr.net/npm/three@0.128.0/build/three.min.js"
        onerror="var s=document.createElement('script');s.src='https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js';document.head.appendChild(s);"></script>

<script>
const LIQUID_VERT = `
  uniform float uTime;
  uniform float uPulse;
  uniform vec2 uMouse;

  varying vec3 vWorldPos;
  varying vec3 vWorldNormal;
  varying float vDisp;
  varying float vCrest;

  // Ashima 3D Simplex Noise
  vec4 permute(vec4 x) { return mod(((x * 34.0) + 1.0) * x, 289.0); }
  vec4 taylorInvSqrt(vec4 r) { return 1.79284291400159 - 0.85373472095314 * r; }

  float snoise(vec3 v) {
    const vec2 C = vec2(1.0 / 6.0, 1.0 / 3.0);
    const vec4 D = vec4(0.0, 0.5, 1.0, 2.0);

    vec3 i  = floor(v + dot(v, C.yyy));
    vec3 x0 = v - i + dot(i, C.xxx);

    vec3 g = step(x0.yzx, x0.xyz);
    vec3 l = 1.0 - g;
    vec3 i1 = min(g.xyz, l.zxy);
    vec3 i2 = max(g.xyz, l.zxy);

    vec3 x1 = x0 - i1 + C.xxx;
    vec3 x2 = x0 - i2 + C.yyy;
    vec3 x3 = x0 - D.yyy;

    i = mod(i, 289.0);
    vec4 p = permute(permute(permute(
              i.z + vec4(0.0, i1.z, i2.z, 1.0))
            + i.y + vec4(0.0, i1.y, i2.y, 1.0))
            + i.x + vec4(0.0, i1.x, i2.x, 1.0));

    float n_ = 1.0 / 7.0;
    vec3 ns = n_ * D.wyz - D.xzx;

    vec4 j = p - 49.0 * floor(p * ns.z * ns.z);
    vec4 x_ = floor(j * ns.z);
    vec4 y_ = floor(j - 7.0 * x_);

    vec4 x = x_ * ns.x + ns.yyyy;
    vec4 y = y_ * ns.x + ns.yyyy;
    vec4 h = 1.0 - abs(x) - abs(y);

    vec4 b0 = vec4(x.xy, y.xy);
    vec4 b1 = vec4(x.zw, y.zw);

    vec4 s0 = floor(b0) * 2.0 + 1.0;
    vec4 s1 = floor(b1) * 2.0 + 1.0;
    vec4 sh = -step(h, vec4(0.0));

    vec4 a0 = b0.xzyw + s0.xzyw * sh.xxyy;
    vec4 a1 = b1.xzyw + s1.xzyw * sh.zzww;

    vec3 p0 = vec3(a0.xy, h.x);
    vec3 p1 = vec3(a0.zw, h.y);
    vec3 p2 = vec3(a1.xy, h.z);
    vec3 p3 = vec3(a1.zw, h.w);

    vec4 norm = taylorInvSqrt(vec4(dot(p0, p0), dot(p1, p1), dot(p2, p2), dot(p3, p3)));
    p0 *= norm.x; p1 *= norm.y; p2 *= norm.z; p3 *= norm.w;

    vec4 m = max(0.6 - vec4(dot(x0, x0), dot(x1, x1), dot(x2, x2), dot(x3, x3)), 0.0);
    m = m * m;
    return 42.0 * dot(m * m, vec4(dot(p0, x0), dot(p1, x1), dot(p2, x2), dot(p3, x3)));
  }

  float calcDisplacement(vec3 p) {
    vec3 dir = normalize(p);
    float t = uTime * 0.36;

    // Layered organic fluid waves
    float n1 = snoise(dir * 1.45 + vec3(t, -t * 0.65, t * 0.45));
    float n2 = snoise(dir * 2.85 - vec3(t * 0.8, t * 0.55, -t * 0.7)) * 0.42;
    float n3 = snoise(dir * 5.2 + vec3(-t * 0.5, t * 0.9, t * 0.4)) * 0.14;

    // Subtle silk ridge folding
    float fold = sin(dir.y * 4.2 + n1 * 2.4 + t * 1.4) * 0.085;

    // Interactive click shockwave ripple
    float ripple = sin(length(dir.xy - uMouse * 0.35) * 11.0 - uTime * 7.5) * uPulse * 0.22;

    return (n1 * 0.44 + n2 * 0.28 + n3 * 0.16 + fold + ripple);
  }

  void main() {
    vec3 dir = normalize(position);
    float baseRadius = length(position);

    float d0 = calcDisplacement(position);
    vec3 displaced = dir * (baseRadius + d0);

    // Analytic tangent-space normal recalculation for crisp studio-chrome reflections
    vec3 upVec = abs(dir.y) < 0.98 ? vec3(0.0, 1.0, 0.0) : vec3(1.0, 0.0, 0.0);
    vec3 tangent = normalize(cross(upVec, dir));
    vec3 bitangent = normalize(cross(dir, tangent));

    float eps = 0.018;
    vec3 nDirT = normalize(dir + tangent * eps);
    vec3 nDirB = normalize(dir + bitangent * eps);
    vec3 pT = nDirT * (baseRadius + calcDisplacement(nDirT * baseRadius));
    vec3 pB = nDirB * (baseRadius + calcDisplacement(nDirB * baseRadius));

    vec3 smoothNormal = normalize(cross(pT - displaced, pB - displaced));

    vec4 worldPos = modelMatrix * vec4(displaced, 1.0);
    vWorldPos = worldPos.xyz;
    vWorldNormal = normalize(mat3(modelMatrix) * smoothNormal);
    vDisp = d0;
    vCrest = smoothstep(-0.18, 0.42, d0);

    gl_Position = projectionMatrix * viewMatrix * worldPos;
  }
`;

const LIQUID_FRAG = `
  uniform float uTime;
  uniform float uPulse;
  uniform vec2 uMouse;

  varying vec3 vWorldPos;
  varying vec3 vWorldNormal;
  varying float vDisp;
  varying float vCrest;

  void main() {
    vec3 N = normalize(vWorldNormal);
    vec3 V = normalize(cameraPosition - vWorldPos);
    if (dot(N, V) < 0.0) N = -N;

    float NdotV = max(dot(N, V), 0.0);
    float fresnel = pow(1.0 - NdotV, 3.2);
    float fresnelSoft = pow(1.0 - NdotV, 1.65);

    vec3 R = reflect(-V, N);

    // Deep luxury liquid-obsidian core with cool midnight blue undertone
    vec3 obsidianBase = vec3(0.022, 0.028, 0.042);
    vec3 deepSapphire = vec3(0.035, 0.075, 0.135);
    vec3 col = mix(obsidianBase, deepSapphire, fresnelSoft * 0.65);

    // 4-Light Procedural Studio HDRI Softbox Reflections
    vec3 L1 = normalize(vec3(0.65, 0.72, 0.58));  // Overhead key softbox
    vec3 L2 = normalize(vec3(0.92, -0.15, 0.35)); // Acid-lime rim strip
    vec3 L3 = normalize(vec3(-0.88, -0.32, 0.48));// Electric-cyan fill panel
    vec3 L4 = normalize(vec3(-0.35, 0.85, -0.42));// Crisp top-back rim

    // Razor-sharp liquid-glass specular highlights
    float specKey  = pow(max(dot(R, L1), 0.0), 42.0);
    float specKeyBroad = pow(max(dot(R, L1), 0.0), 7.0);
    float specLime = pow(max(dot(R, L2), 0.0), 14.0);
    float specCyan = pow(max(dot(R, L3), 0.0), 10.0);
    float specRim  = pow(max(dot(R, L4), 0.0), 22.0);

    // Sleek studio softbox reflection band (like Apple Vision / Porsche studio lighting)
    float studioBand = smoothstep(0.62, 0.92, dot(R, normalize(vec3(0.25 + uMouse.x * 0.2, 0.88, 0.42))));
    float microHorizon = smoothstep(-0.08, 0.16, R.y) * (1.0 - smoothstep(0.16, 0.45, R.y));

    vec3 limeCol   = vec3(0.824, 1.0, 0.0);    // #D2FF00
    vec3 cyanCol   = vec3(0.220, 0.741, 0.973);// #38BDF8
    vec3 violetCol = vec3(0.506, 0.549, 0.973);// #818CF8
    vec3 pearlCol  = vec3(0.94, 0.97, 1.0);

    // Thin-film iridescent glass sheen controlled strictly to our luxury palette
    float filmPhase = fresnel * 2.4 + vDisp * 1.85 + R.x * 0.55 + uTime * 0.12;
    vec3 irid = mix(cyanCol, limeCol, 0.5 + 0.5 * sin(filmPhase));
    irid = mix(irid, violetCol, 0.28 * (0.5 + 0.5 * cos(filmPhase * 1.4 + 1.1)));

    // Combine speculars & internal caustic glow
    col += pearlCol * specKey * 1.35;
    col += mix(pearlCol, cyanCol, 0.35) * specKeyBroad * 0.24;
    col += limeCol * specLime * (0.95 + uPulse * 0.65);
    col += cyanCol * specCyan * 0.85;
    col += pearlCol * specRim * 0.55;
    col += mix(pearlCol, limeCol, 0.32) * studioBand * 0.34;
    col += mix(cyanCol, limeCol, vCrest) * microHorizon * 0.22;

    // Luminous Fresnel rim (gives that hyper-expensive translucent blown-glass edge)
    col += irid * fresnel * (1.28 + uPulse * 0.45);

    // Subtle glowing liquid-lime energy in elevated crests
    col += limeCol * pow(vCrest, 3.0) * fresnelSoft * 0.38;

    // Subtle contour sheen lines
    float contour = smoothstep(0.96, 1.0, abs(sin(vDisp * 28.0 - uTime * 0.8)));
    col += limeCol * contour * fresnel * 0.24;

    // Filmic contrast curve
    col = col / (col + vec3(0.82));
    col = pow(col, vec3(0.96));

    gl_FragColor = vec4(col, 0.97);
  }
`;

const RIBBON_VERT = `
  varying vec2 vUv;
  void main() {
    vUv = uv;
    gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
  }
`;

const RIBBON_FRAG = `
  uniform float uTime;
  uniform vec3 uColorA;
  uniform vec3 uColorB;
  uniform float uSpeed;
  uniform float uOffset;
  varying vec2 vUv;

  void main() {
    float wave1 = pow(0.5 + 0.5 * sin((vUv.x * 6.28318 * 2.0) - uTime * uSpeed + uOffset), 8.0);
    float wave2 = pow(0.5 + 0.5 * sin((vUv.x * 6.28318 * 3.0) + uTime * (uSpeed * 0.65) + uOffset * 1.7), 12.0);
    float glow = 0.07 + wave1 * 0.85 + wave2 * 0.55;
    vec3 col = mix(uColorA, uColorB, 0.5 + 0.5 * sin(vUv.x * 6.28318 + uTime * 0.4));
    gl_FragColor = vec4(col * (1.0 + wave1 * 0.7), min(0.95, glow));
  }
`;

function bootAwwwards3D() {
  if (typeof THREE === 'undefined') return;
  const stage = document.getElementById('canvas-stage');
  let w = window.innerWidth || 1280;
  let h = window.innerHeight || 760;

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(38, w / h, 0.1, 100);
  camera.position.set(0, 0, 9.6);

  const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, powerPreference: 'high-performance' });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.setSize(w, h);
  stage.appendChild(renderer.domElement);

  const rig = new THREE.Group();
  scene.add(rig);

  // 1. Hero Liquid Obsidian & Iridescent Chrome Sculpture
  const uniforms = {
    uTime: { value: 0 },
    uPulse: { value: 0 },
    uMouse: { value: new THREE.Vector2(0, 0) },
  };

  const liquidGeo = new THREE.SphereGeometry(1.78, 128, 128);
  const liquidMat = new THREE.ShaderMaterial({
    vertexShader: LIQUID_VERT,
    fragmentShader: LIQUID_FRAG,
    uniforms,
    transparent: true,
  });
  const liquidSculpture = new THREE.Mesh(liquidGeo, liquidMat);
  rig.add(liquidSculpture);

  // Soft Volumetric Halo Glow Behind Sculpture
  function makeAuraSprite(colorInner, colorMid, size) {
    const c = document.createElement('canvas');
    c.width = 256; c.height = 256;
    const ctx = c.getContext('2d');
    const g = ctx.createRadialGradient(128, 128, 6, 128, 128, 128);
    g.addColorStop(0, colorInner);
    g.addColorStop(0.42, colorMid);
    g.addColorStop(1, 'rgba(0,0,0,0)');
    ctx.fillStyle = g;
    ctx.fillRect(0, 0, 256, 256);
    const sp = new THREE.Sprite(
      new THREE.SpriteMaterial({
        map: new THREE.CanvasTexture(c),
        transparent: true,
        depthWrite: false,
        blending: THREE.AdditiveBlending,
      })
    );
    sp.scale.set(size, size, 1);
    return sp;
  }
  const auraLime = makeAuraSprite('rgba(210, 255, 0, 0.24)', 'rgba(56, 189, 248, 0.09)', 7.4);
  auraLime.position.set(0.25, 0.15, -1.8);
  rig.add(auraLime);

  // 2. Two Razor-Thin Sweeping 3D Orbital Silk Light Ribbons
  const ribbonMats = [];
  function makeOrbitalSilkRibbon(rx, ry, rz, tiltX, tiltY, tiltZ, colA, colB, speed, offset) {
    const pts = [];
    const segs = 96;
    for (let i = 0; i < segs; i++) {
      const a = (i / segs) * Math.PI * 2;
      const x = Math.cos(a) * rx;
      const y = Math.sin(a) * ry + Math.sin(a * 2.0) * 0.26;
      const z = Math.sin(a) * rz + Math.cos(a * 3.0) * 0.18;
      pts.push(new THREE.Vector3(x, y, z));
    }
    const curve = new THREE.CatmullRomCurve3(pts, true);
    const tubeGeo = new THREE.TubeGeometry(curve, 180, 0.014, 8, true);
    const mat = new THREE.ShaderMaterial({
      vertexShader: RIBBON_VERT,
      fragmentShader: RIBBON_FRAG,
      uniforms: {
        uTime: { value: 0 },
        uColorA: { value: new THREE.Color(colA) },
        uColorB: { value: new THREE.Color(colB) },
        uSpeed: { value: speed },
        uOffset: { value: offset },
      },
      transparent: true,
      depthWrite: false,
      blending: THREE.AdditiveBlending,
    });
    ribbonMats.push(mat);
    const mesh = new THREE.Mesh(tubeGeo, mat);
    mesh.rotation.set(tiltX, tiltY, tiltZ);
    return mesh;
  }

  const ribbon1 = makeOrbitalSilkRibbon(2.62, 2.38, 1.35, 0.58, 0.35, -0.42, 0xD2FF00, 0x38BDF8, 1.35, 0.0);
  const ribbon2 = makeOrbitalSilkRibbon(2.85, 2.15, 1.55, -0.72, -0.48, 0.65, 0x38BDF8, 0x818CF8, -1.05, 2.4);
  rig.add(ribbon1, ribbon2);

  // 3. Soft Circular Bokeh Orbs Floating Across Full Viewport
  function makeBokehTex() {
    const c = document.createElement('canvas');
    c.width = 64; c.height = 64;
    const ctx = c.getContext('2d');
    const g = ctx.createRadialGradient(32, 32, 2, 32, 32, 32);
    g.addColorStop(0, 'rgba(255,255,255,1)');
    g.addColorStop(0.32, 'rgba(255,255,255,0.62)');
    g.addColorStop(1, 'rgba(255,255,255,0)');
    ctx.fillStyle = g;
    ctx.fillRect(0, 0, 64, 64);
    return new THREE.CanvasTexture(c);
  }

  const pCount = 140;
  const pPos = new Float32Array(pCount * 3);
  const pCol = new Float32Array(pCount * 3);
  const c1 = new THREE.Color(0xD2FF00);
  const c2 = new THREE.Color(0x38BDF8);
  const c3 = new THREE.Color(0xE2E8F0);
  for (let i = 0; i < pCount; i++) {
    pPos[i * 3] = (Math.random() - 0.5) * 18.0;
    pPos[i * 3 + 1] = (Math.random() - 0.5) * 10.5;
    pPos[i * 3 + 2] = (Math.random() - 0.5) * 8.0 - 2.0;
    const c = (i % 4 === 0) ? c1 : ((i % 4 === 1) ? c2 : c3);
    pCol[i * 3] = c.r; pCol[i * 3 + 1] = c.g; pCol[i * 3 + 2] = c.b;
  }
  const pGeo = new THREE.BufferGeometry();
  pGeo.setAttribute('position', new THREE.BufferAttribute(pPos, 3));
  pGeo.setAttribute('color', new THREE.BufferAttribute(pCol, 3));
  const bokehField = new THREE.Points(
    pGeo,
    new THREE.PointsMaterial({
      size: 0.14,
      map: makeBokehTex(),
      vertexColors: true,
      transparent: true,
      opacity: 0.58,
      depthWrite: false,
      blending: THREE.AdditiveBlending,
    })
  );
  scene.add(bokehField);

  // Responsive Clip-Proof Positioning
  let baseRigX = 2.35;
  function handleResize() {
    w = window.innerWidth || 1280;
    h = window.innerHeight || 760;
    const aspect = w / Math.max(1, h);
    camera.aspect = aspect;
    camera.updateProjectionMatrix();
    renderer.setSize(w, h);

    const halfH = camera.position.z * Math.tan(THREE.MathUtils.degToRad(camera.fov * 0.5));
    const halfW = halfH * aspect;
    const boundR = 3.05;

    if (aspect >= 1.15) {
      const s = Math.max(0.68, Math.min(1.08, (halfH * 0.84) / boundR, (halfW * 0.48) / boundR));
      rig.scale.setScalar(s);
      const safeX = halfW - boundR * s - 0.35;
      baseRigX = Math.max(1.25, Math.min(halfW * 0.45, safeX));
      rig.position.x = baseRigX;
    } else {
      const s = Math.max(0.55, Math.min(0.85, (halfW * 0.82) / boundR));
      rig.scale.setScalar(s);
      baseRigX = 0;
      rig.position.x = 0;
    }
  }
  handleResize();
  window.addEventListener('resize', handleResize);

  // Smooth Magnetic Mouse Tracking + Click/Drag Harmonic Pulse & Spin
  let targetMouseX = 0, targetMouseY = 0;
  let dragging = false, lastX = 0, lastY = 0;
  let spinX = 0, spinY = 0, velX = 0, velY = 0;
  let pulseTarget = 0;

  function onPointerMoveGlobal(clientX, clientY, vw, vh) {
    targetMouseX = (clientX / Math.max(1, vw)) * 2 - 1;
    targetMouseY = -((clientY / Math.max(1, vh)) * 2 - 1);
  }

  const dom = renderer.domElement;
  dom.addEventListener('pointerdown', e => {
    dragging = true;
    lastX = e.clientX;
    lastY = e.clientY;
    pulseTarget = 1.0;
    dom.setPointerCapture(e.pointerId);
  });
  dom.addEventListener('pointermove', e => {
    if (dragging) {
      velY = (e.clientX - lastX) * 0.009;
      velX = (e.clientY - lastY) * 0.009;
      spinY += velY;
      spinX += velX;
      lastX = e.clientX;
      lastY = e.clientY;
    } else {
      onPointerMoveGlobal(e.clientX, e.clientY, w, h);
    }
  });
  dom.addEventListener('pointerup', () => { dragging = false; });

  try {
    if (window.parent && window.parent !== window) {
      window.parent.addEventListener('pointermove', e => {
        if (!dragging) onPointerMoveGlobal(e.clientX, e.clientY, window.parent.innerWidth, window.parent.innerHeight);
      }, { passive: true });
    }
  } catch (_) {}

  const clock = new THREE.Clock();
  function animate() {
    requestAnimationFrame(animate);
    const t = clock.getElapsedTime();

    uniforms.uTime.value = t;
    uniforms.uMouse.value.x += (targetMouseX - uniforms.uMouse.value.x) * 0.05;
    uniforms.uMouse.value.y += (targetMouseY - uniforms.uMouse.value.y) * 0.05;

    pulseTarget *= 0.94;
    uniforms.uPulse.value += (pulseTarget - uniforms.uPulse.value) * 0.14;

    if (!dragging) {
      velX *= 0.94;
      velY *= 0.94;
      spinX += velX;
      spinY += velY;
    }

    liquidSculpture.rotation.y = t * 0.14 + spinY + uniforms.uMouse.value.x * 0.35;
    liquidSculpture.rotation.x = Math.sin(t * 0.25) * 0.12 + spinX - uniforms.uMouse.value.y * 0.25;

    ribbon1.rotation.z -= 0.0022;
    ribbon1.rotation.y += 0.0018;
    ribbon2.rotation.x += 0.0016;
    ribbon2.rotation.y -= 0.0024;
    ribbonMats.forEach(m => { m.uniforms.uTime.value = t; });

    bokehField.rotation.y = t * 0.018 + uniforms.uMouse.value.x * 0.08;
    bokehField.rotation.x = -uniforms.uMouse.value.y * 0.05;

    rig.position.y = Math.sin(t * 0.85) * 0.13;
    rig.position.x += (baseRigX - rig.position.x) * 0.08;

    renderer.render(scene, camera);
  }
  animate();
}

window.addEventListener('load', () => {
  if (typeof THREE !== 'undefined') bootAwwwards3D();
  else setTimeout(bootAwwwards3D, 450);
});
</script>
</body>
</html>"""
    components.html(html, height=1, scrolling=False)


def render_spatial_front_page(logo_html: str) -> bool:
    """Renders an Awwwards-grade luxury editorial front page over the interactive GLSL liquid sculpture."""
    yash_uri = _load_avatar_uri("yash")
    yug_uri = _load_avatar_uri("yug")

    yash_av = f"<img class='fp-photo' src='{yash_uri}' alt='Yash Vardhan'/>" if yash_uri else "<div class='fp-mono'>YV</div>"
    yug_av = f"<img class='fp-photo' src='{yug_uri}' alt='Yug Singh'/>" if yug_uri else "<div class='fp-mono'>YS</div>"

    st.markdown("""
    <style>
        [data-testid="stSidebar"], [data-testid="stHeader"] { display: none !important; }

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
            padding-top: 4.5vh !important;
            padding-bottom: 2.5rem !important;
            padding-left: clamp(1.6rem, 5.2vw, 5.5rem) !important;
            padding-right: clamp(1.6rem, 5.2vw, 5.5rem) !important;
            max-width: 1560px !important;
            pointer-events: none !important;
        }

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

        [data-testid="stElementContainer"]:not(:has(iframe)) {
            position: relative !important;
            z-index: 4 !important;
        }

        @keyframes fpReveal {
            0% { opacity: 0; transform: translateY(22px); }
            100% { opacity: 1; transform: translateY(0); }
        }
        @keyframes sheenFlow {
            0% { background-position: 0% 50%; }
            50% { background-position: 100% 50%; }
            100% { background-position: 0% 50%; }
        }
        @keyframes crestOrbit {
            0% { transform: rotate(0deg); }
            100% { transform: rotate(360deg); }
        }

        /* ================= TOP MINIMAL ARCHITECTURAL BAR ================= */
        .fp-topbar {
            display: flex;
            align-items: center;
            justify-content: space-between;
            flex-wrap: wrap;
            gap: 16px;
            margin-bottom: clamp(32px, 6.5vh, 68px);
            animation: fpReveal 0.7s cubic-bezier(0.16, 1, 0.3, 1) both;
        }
        .fp-inst-lockup {
            display: inline-flex;
            align-items: center;
            gap: 16px;
            pointer-events: auto;
            transition: transform 0.25s cubic-bezier(0.16, 1, 0.3, 1);
        }
        .fp-inst-lockup:hover { transform: translateX(3px); }
        .fp-crest-medallion {
            position: relative;
            width: 66px;
            height: 66px;
            display: flex;
            align-items: center;
            justify-content: center;
            filter: drop-shadow(0 8px 22px rgba(0, 0, 0, 0.75));
            flex-shrink: 0;
        }
        .fp-crest-ring { display: none; }
        .fp-inst-name {
            font-family: 'Space Grotesk', sans-serif;
            font-size: 16px;
            font-weight: 700;
            letter-spacing: 0.18em;
            text-transform: uppercase;
            background: linear-gradient(110deg, #FFFFFF 0%, #E4E4E7 62%, #D2FF00 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            line-height: 1.15;
        }
        .fp-inst-full {
            font-family: 'Plus Jakarta Sans', sans-serif;
            font-size: 11.5px;
            font-weight: 500;
            letter-spacing: 0.03em;
            color: #94A3B8;
            margin-top: 3px;
        }
        .fp-index-tag {
            display: inline-flex;
            align-items: center;
            gap: 10px;
            font-family: 'JetBrains Mono', monospace;
            font-size: 10.5px;
            font-weight: 600;
            letter-spacing: 0.22em;
            color: rgba(212, 212, 216, 0.72);
            text-transform: uppercase;
        }
        .fp-live-dot {
            width: 6px;
            height: 6px;
            border-radius: 50%;
            background: #D2FF00;
            box-shadow: 0 0 12px #D2FF00;
        }

        /* ================= EDITORIAL HERO LOCKUP ================= */
        .fp-hero-stack {
            max-width: 610px;
            animation: fpReveal 0.82s cubic-bezier(0.16, 1, 0.3, 1) 0.08s both;
        }
        .fp-kicker {
            font-family: 'JetBrains Mono', monospace;
            font-size: 10.5px;
            font-weight: 600;
            letter-spacing: 0.26em;
            color: #D2FF00;
            text-transform: uppercase;
            margin-bottom: 16px;
            opacity: 0.92;
        }
        .fp-brand-main {
            font-family: 'Space Grotesk', sans-serif;
            font-size: clamp(60px, 6.8vw, 96px);
            font-weight: 700;
            letter-spacing: -0.052em;
            line-height: 0.9;
            color: #FAFAFA;
            margin: 0;
            text-shadow: 0 16px 48px rgba(0, 0, 0, 0.78);
        }
        .fp-brand-main span {
            background: linear-gradient(115deg, #D2FF00 0%, #F4FFAE 45%, #38BDF8 85%, #D2FF00 100%);
            background-size: 220% auto;
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            animation: sheenFlow 7s ease-in-out infinite;
            filter: drop-shadow(0 0 30px rgba(210, 255, 0, 0.28));
        }
        .fp-brand-sub {
            font-family: 'Space Grotesk', sans-serif;
            font-size: clamp(34px, 4vw, 56px);
            font-weight: 700;
            letter-spacing: -0.032em;
            line-height: 1.05;
            color: #F4F4F5;
            margin-top: 8px;
        }
        .fp-brand-sub em {
            font-family: 'Instrument Serif', Georgia, serif;
            font-style: italic;
            font-weight: 400;
            font-size: clamp(46px, 5.2vw, 74px);
            letter-spacing: -0.01em;
            color: #D2FF00;
            text-shadow: 0 0 42px rgba(210, 255, 0, 0.34);
            margin-left: 6px;
        }
        .fp-manifesto {
            font-family: 'Plus Jakarta Sans', sans-serif;
            font-size: 16px;
            font-weight: 400;
            line-height: 1.65;
            color: rgba(212, 212, 216, 0.78);
            margin: 22px 0 30px 0;
            max-width: 495px;
        }

        /* ================= PRIMARY MAGNETIC CTA ================= */
        .stButton, [data-testid="stButton"] {
            pointer-events: auto !important;
            position: relative !important;
            z-index: 8 !important;
        }
        .stButton > button[kind="primary"] {
            border-radius: 999px !important;
            padding: 0.88rem 1.9rem !important;
            font-size: 15px !important;
            font-weight: 800 !important;
            letter-spacing: 0.01em !important;
            box-shadow: 0 14px 38px -8px rgba(210, 255, 0, 0.55), 0 0 0 1px rgba(210, 255, 0, 0.35) !important;
            transition: transform 0.25s cubic-bezier(0.16, 1, 0.3, 1), box-shadow 0.25s ease !important;
        }
        .stButton > button[kind="primary"]:hover {
            transform: translateY(-2px) scale(1.015) !important;
            box-shadow: 0 18px 46px -8px rgba(210, 255, 0, 0.72), 0 0 0 1px rgba(255, 255, 255, 0.4) !important;
        }

        /* ================= BOTTOM CREATOR GALLERY CARDS ================= */
        .fp-creators-wrap {
            margin-top: clamp(28px, 5.2vh, 52px);
            max-width: 550px;
            pointer-events: auto;
            animation: fpReveal 0.9s cubic-bezier(0.16, 1, 0.3, 1) 0.16s both;
        }
        .fp-creators-label {
            font-family: 'JetBrains Mono', monospace;
            font-size: 9.5px;
            font-weight: 600;
            letter-spacing: 0.24em;
            color: rgba(161, 161, 170, 0.65);
            text-transform: uppercase;
            margin-bottom: 12px;
        }
        .fp-creators {
            display: grid;
            grid-template-columns: repeat(2, minmax(0, 1fr));
            gap: 14px;
        }
        @media (max-width: 640px) { .fp-creators { grid-template-columns: 1fr; } }
        .fp-creator-card {
            position: relative;
            overflow: hidden;
            display: flex;
            align-items: center;
            gap: 14px;
            padding: 12px 15px;
            border-radius: 18px;
            text-decoration: none !important;
            background: linear-gradient(155deg, rgba(20, 24, 34, 0.68) 0%, rgba(8, 10, 15, 0.84) 100%);
            backdrop-filter: blur(20px);
            -webkit-backdrop-filter: blur(20px);
            border: 1px solid rgba(255, 255, 255, 0.1);
            border-top: 1px solid rgba(255, 255, 255, 0.2);
            box-shadow: 0 22px 48px -24px rgba(0, 0, 0, 0.95);
            transition: transform 0.28s cubic-bezier(0.16, 1, 0.3, 1), border-color 0.28s ease, box-shadow 0.28s ease;
        }
        .fp-creator-card::after {
            content: "";
            position: absolute;
            inset: 0;
            background: linear-gradient(115deg, transparent 35%, rgba(255, 255, 255, 0.08) 50%, transparent 65%);
            transform: translateX(-120%);
            transition: transform 0.65s cubic-bezier(0.16, 1, 0.3, 1);
            pointer-events: none;
        }
        .fp-creator-card:hover::after { transform: translateX(120%); }
        .fp-creator-card:hover {
            transform: translateY(-4px);
            border-color: var(--cc-accent);
            box-shadow: 0 24px 50px -20px var(--cc-glow), 0 0 0 1px var(--cc-accent);
        }
        .fp-photo {
            width: 54px;
            height: 54px;
            border-radius: 50%;
            object-fit: cover;
            object-position: center top;
            border: 2px solid var(--cc-accent);
            box-shadow: 0 0 18px var(--cc-glow);
            flex-shrink: 0;
        }
        .fp-mono {
            width: 54px;
            height: 54px;
            border-radius: 50%;
            display: flex;
            align-items: center;
            justify-content: center;
            font-family: 'Space Grotesk', sans-serif;
            font-size: 18px;
            font-weight: 700;
            color: #FFFFFF;
            background: radial-gradient(circle at 30% 30%, var(--cc-glow), #121520 75%);
            border: 2px solid var(--cc-accent);
            flex-shrink: 0;
        }
        .fp-cname {
            font-family: 'Space Grotesk', sans-serif;
            font-size: 15.5px;
            font-weight: 700;
            color: #FFFFFF;
            line-height: 1.2;
        }
        .fp-cmeta {
            font-family: 'JetBrains Mono', monospace;
            font-size: 10px;
            color: #A1A1AA;
            margin-top: 3px;
        }
        .fp-cli {
            font-family: 'JetBrains Mono', monospace;
            font-size: 9.5px;
            color: var(--cc-accent);
            margin-top: 4px;
            letter-spacing: 0.08em;
        }
    </style>
    """, unsafe_allow_html=True)

    # 1. Mount full-viewport GLSL liquid obsidian & iridescent chrome sculpture behind everything
    _render_awwwards_liquid_backdrop()

    # 2. Top architectural bar + Monumental Editorial Hero
    st.markdown(f"""
    <div class="fp-topbar">
        <div class="fp-inst-lockup">
            <div class="fp-crest-medallion">
                <div class="fp-crest-ring"></div>
                {logo_html}
            </div>
            <div class="fp-crest-divider"></div>
            <div>
                <div class="fp-inst-name">MNNIT ALLAHABAD</div>
                <div class="fp-inst-full">Motilal Nehru National Institute of Technology</div>
            </div>
        </div>
    </div>

    <div class="fp-hero-stack">
        <div class="fp-kicker">AUTONOMOUS EXAMINATION ARCHITECTURE</div>
        <div class="fp-brand-main">Exam<span>Sync</span></div>
        <div class="fp-brand-sub">by Team <em>Strivers.</em></div>
        <div class="fp-manifesto">
            Zero-clash scheduling, spatial 3D seating, and real-time contingency intelligence—sculpted into one quiet system.
        </div>
    </div>
    """, unsafe_allow_html=True)

    # 3. Luminous Magnetic CTA Button
    entered = False
    cta_col, _ = st.columns([0.33, 0.67])
    with cta_col:
        if st.button("Enter ExamSync Studio  →", type="primary", use_container_width=True, key="fp_enter_btn"):
            entered = True

    # 4. Bottom Frosted-Glass Creator Gallery Cards
    st.markdown(f"""
    <div class="fp-creators-wrap">
        <div class="fp-creators-label">DESIGNED & ENGINEERED BY</div>
        <div class="fp-creators">
            <a class="fp-creator-card" style="--cc-accent:#D2FF00; --cc-glow:rgba(210,255,0,0.32);"
               href="https://www.linkedin.com/in/yash-vardhan-77956942a/" target="_blank" rel="noopener noreferrer">
                {yash_av}
                <div>
                    <div class="fp-cname">Yash Vardhan</div>
                    <div class="fp-cmeta">B.Tech CSE • 1st Year</div>
                    <div class="fp-cli">LINKEDIN ↗</div>
                </div>
            </a>
            <a class="fp-creator-card" style="--cc-accent:#38BDF8; --cc-glow:rgba(56,189,248,0.32);"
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

    return entered
