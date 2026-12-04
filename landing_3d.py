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


def _render_raymarched_glass_backdrop() -> None:
    """Full-viewport (100vw x 100vh) pure-WebGL raymarched optical-glass sculpture matching ExamSync's palette."""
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
    background: #050609;
    user-select: none;
  }
  canvas {
    position: fixed;
    inset: 0;
    width: 100vw;
    height: 100vh;
    display: block;
    cursor: grab;
  }
  canvas:active { cursor: grabbing; }
</style>
</head>
<body>
<canvas id="glcanvas"></canvas>

<script>
const VERT_SRC = `
  attribute vec2 aPos;
  void main() {
    gl_Position = vec4(aPos, 0.0, 1.0);
  }
`;

const FRAG_SRC = `
  precision highp float;

  uniform vec2  uRes;
  uniform float uTime;
  uniform vec2  uMouse;
  uniform vec2  uSpin;
  uniform float uPulse;
  uniform float uObjX;
  uniform float uScale;

  // Palette strictly matched to ExamSync inner app (#050609, #D2FF00, #38BDF8, #10B981)
  const vec3 COL_BG      = vec3(0.0196, 0.0235, 0.0353); // #050609
  const vec3 COL_LIME    = vec3(0.8235, 1.0000, 0.0000); // #D2FF00
  const vec3 COL_CYAN    = vec3(0.2196, 0.7412, 0.9725); // #38BDF8
  const vec3 COL_EMERALD = vec3(0.0627, 0.7255, 0.5059); // #10B981
  const vec3 COL_MIST    = vec3(0.7600, 0.9000, 0.9400); // Soft satin highlight

  mat2 rot(float a) {
    float s = sin(a), c = cos(a);
    return mat2(c, -s, s, c);
  }

  float smin(float a, float b, float k) {
    float h = clamp(0.5 + 0.5 * (b - a) / k, 0.0, 1.0);
    return mix(b, a, h) - k * h * (1.0 - h);
  }

  float sdTorus(vec3 p, vec2 t) {
    vec2 q = vec2(length(p.xz) - t.x, p.y);
    return length(q) - t.y;
  }

  vec3 aces(vec3 x) {
    return clamp((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14), 0.0, 1.0);
  }

  // Background shader matching liquid_glass.py ambience without purple
  vec3 renderBackground(vec2 screenUv, vec2 centeredUv) {
    vec3 col = COL_BG;

    // Top-left subtle acid-lime ambient glow
    float g1 = exp(-dot(screenUv - vec2(0.14, 0.98), screenUv - vec2(0.14, 0.98)) * 2.6);
    // Top-right subtle sky-cyan ambient glow
    float g2 = exp(-dot(screenUv - vec2(0.86, 0.88), screenUv - vec2(0.86, 0.88)) * 2.8);
    // Behind-sculpture soft atmospheric emerald-cyan halo
    vec2 scPos = vec2(uObjX * 0.28, 0.0);
    float g3 = exp(-dot(centeredUv - scPos, centeredUv - scPos) * 1.9);

    col += COL_LIME    * g1 * 0.065;
    col += COL_CYAN    * g2 * 0.070;
    col += mix(COL_CYAN, COL_EMERALD, 0.5) * g3 * 0.085;
    col += COL_LIME    * g3 * 0.025 * (0.6 + 0.4 * sin(uTime * 0.7));

    // Gentle vignette
    float vig = 1.0 - 0.42 * dot(screenUv - 0.5, screenUv - 0.5) * 1.4;
    return col * clamp(vig, 0.55, 1.0);
  }

  // Minimal luxury studio softbox environment (deep darks + silky curved light panels)
  vec3 sampleStudio(vec3 d) {
    vec3 env = vec3(0.010, 0.015, 0.024);

    // 1. Curved overhead satin softbox
    vec3 L1 = normalize(vec3(0.22 + uMouse.x * 0.22, 0.88, 0.42));
    float softbox = smoothstep(0.68, 0.95, dot(d, L1));
    float keyHair = smoothstep(0.88, 0.985, abs(dot(d, normalize(vec3(-0.45, 0.78, 0.43)))));

    // 2. Sky-cyan architectural strip (#38BDF8)
    vec3 L2 = normalize(vec3(-0.82, 0.36, 0.45));
    float cyanPanel = smoothstep(0.32, 0.88, dot(d, L2));

    // 3. Emerald-teal side fill (#10B981)
    vec3 L3 = normalize(vec3(0.84, -0.18, 0.50));
    float tealPanel = smoothstep(0.36, 0.90, dot(d, L3));

    // 4. ExamSync acid-lime lower rim strip (#D2FF00)
    vec3 L4 = normalize(vec3(-0.24, -0.86, 0.45));
    float limePanel = smoothstep(0.46, 0.92, dot(d, L4));

    // 5. Rear rim bounce
    vec3 L5 = normalize(vec3(0.16, 0.44, -0.88));
    float backRim = smoothstep(0.60, 0.94, dot(d, L5));

    env += COL_MIST    * softbox   * 1.15;
    env += COL_MIST    * keyHair   * 0.55;
    env += COL_CYAN    * cyanPanel * 1.25;
    env += COL_EMERALD * tealPanel * 1.10;
    env += COL_LIME    * limePanel * 0.95;
    env += mix(COL_CYAN, COL_MIST, 0.4) * backRim * 0.85;

    return env;
  }

  // Transform world point into sculpture local space
  vec3 toLocal(vec3 p) {
    float floatY = sin(uTime * 0.82) * 0.075;
    p -= vec3(uObjX, floatY, 0.0);
    p /= uScale;
    p.xz *= rot(-(uTime * 0.14 + uSpin.x + uMouse.x * 0.42));
    p.yz *= rot(-(sin(uTime * 0.28) * 0.14 + uSpin.y - uMouse.y * 0.28));
    return p;
  }

  // Scene SDF: returns vec2(distance, materialID)
  // mat 1.0 = Liquid Smoked-Obsidian Glass Core
  // mat 2.0 = Beveled Optical Crystal Halo Ring
  // mat 3.0 = Fine Luminous Lime-Cyan Filament Ring
  vec2 map(vec3 wp) {
    vec3 p = toLocal(wp);
    float t = uTime;

    // --- 1. Zero-Gravity Liquid Glass Core (Smooth Metaball Cluster) ---
    vec3 q = p;
    q.xz *= rot(t * 0.12);
    q.xy *= rot(sin(t * 0.24) * 0.18);

    float pulseR = uPulse * 0.045;
    float dCore = length(q) - (0.76 + 0.025 * sin(t * 1.1) + pulseR);

    vec3 b1 = vec3(sin(t * 0.68) * 0.66, cos(t * 0.54) * 0.48, cos(t * 0.61) * 0.56);
    vec3 b2 = vec3(cos(t * 0.57 + 2.1) * 0.68, sin(t * 0.72 + 1.2) * 0.50, sin(t * 0.49 + 0.9) * 0.54);
    vec3 b3 = vec3(sin(t * 0.51 + 4.1) * 0.60, sin(t * 0.63 + 3.5) * 0.62, cos(t * 0.67 + 2.4) * 0.50);
    vec3 b4 = vec3(cos(t * 0.75 + 5.0) * 0.56, cos(t * 0.46 + 4.4) * 0.60, sin(t * 0.58 + 4.7) * 0.54);

    dCore = smin(dCore, length(q - b1) - 0.42, 0.56);
    dCore = smin(dCore, length(q - b2) - 0.38, 0.56);
    dCore = smin(dCore, length(q - b3) - 0.35, 0.54);
    dCore = smin(dCore, length(q - b4) - 0.33, 0.54);

    // Subtle organic liquid ripple
    dCore += sin(q.x * 3.1 + t * 0.9) * cos(q.y * 2.8 - t * 0.7) * sin(q.z * 3.0 + t * 0.6) * 0.018;

    // --- 2. Precision Optical Crystal Halo Ring ---
    vec3 r1 = p;
    r1.yz *= rot(0.56 + sin(t * 0.26) * 0.12);
    r1.xy *= rot(-0.36);
    r1.xz *= rot(t * 0.22);
    float dRing1 = sdTorus(r1, vec2(1.44, 0.082));
    // Gentle organic thickness modulation
    dRing1 -= 0.014 * sin(atan(r1.z, r1.x) * 2.0 - t * 0.7);

    // --- 3. Delicate Luminous Filament Ring ---
    vec3 r2 = p;
    r2.xy *= rot(0.72 + cos(t * 0.21) * 0.10);
    r2.yz *= rot(-0.48);
    r2.xz *= rot(-t * 0.30);
    float dRing2 = sdTorus(r2, vec2(1.72, 0.022));

    vec2 res = vec2(dCore, 1.0);
    if (dRing1 < res.x) res = vec2(dRing1, 2.0);
    if (dRing2 < res.x) res = vec2(dRing2, 3.0);

    res.x *= uScale;
    return res;
  }

  // Smooth 4-tap tetrahedral normal
  vec3 calcNormal(vec3 p) {
    const float e = 0.0014;
    const vec2 k = vec2(1.0, -1.0);
    return normalize(
      k.xyy * map(p + k.xyy * e).x +
      k.yyx * map(p + k.yyx * e).x +
      k.yxy * map(p + k.yxy * e).x +
      k.xxx * map(p + k.xxx * e).x
    );
  }

  // Fast soft ambient occlusion for contact depth between rings and core
  float calcAO(vec3 pos, vec3 nor) {
    float occ = 0.0;
    float sca = 1.0;
    for (int i = 0; i < 4; i++) {
      float h = 0.04 + 0.14 * float(i);
      float d = map(pos + h * nor).x;
      occ += (h - d) * sca;
      sca *= 0.75;
    }
    return clamp(1.0 - 2.1 * occ, 0.15, 1.0);
  }

  void main() {
    vec2 screenUv = gl_FragCoord.xy / uRes;
    vec2 uv = (gl_FragCoord.xy - 0.5 * uRes) / min(uRes.x, uRes.y);

    vec3 bgCol = renderBackground(screenUv, uv);
    vec3 col = bgCol;

    // Telephoto architectural camera (clean, minimal distortion)
    vec3 ro = vec3(0.0, 0.0, 5.4);
    vec3 rd = normalize(vec3(uv, -1.78));

    // Bounding-sphere optimization: skips raymarching completely for empty background pixels
    vec3 center = vec3(uObjX, sin(uTime * 0.82) * 0.075, 0.0);
    float boundR = 2.05 * uScale;
    vec3 oc = ro - center;
    float b = dot(oc, rd);
    float c = dot(oc, oc) - boundR * boundR;
    float disc = b * b - c;

    if (disc >= 0.0) {
      float sq = sqrt(disc);
      float tStart = max(0.0, -b - sq);
      float tEnd   = -b + sq;

      float t = tStart;
      float matId = -1.0;
      float minDist = 10.0;

      for (int i = 0; i < 72; i++) {
        vec3 pos = ro + rd * t;
        vec2 h = map(pos);
        minDist = min(minDist, h.x);
        if (h.x < 0.0016) {
          matId = h.y;
          break;
        }
        t += h.x * 0.85;
        if (t > tEnd) break;
      }

      if (matId > 0.5) {
        vec3 pos = ro + rd * t;
        vec3 N = calcNormal(pos);
        vec3 V = -rd;
        float NdotV = max(dot(N, V), 0.0);
        float fresnel = pow(1.0 - NdotV, 3.0);
        float fresnelTight = pow(1.0 - NdotV, 5.2);
        float ao = calcAO(pos, N);

        vec3 R = reflect(-V, N);
        vec3 refl = sampleStudio(R);

        // True chromatic glass refraction (3 slightly shifted indices of refraction)
        vec3 Tr = refract(-V, N, 1.0 / 1.44);
        vec3 Tg = refract(-V, N, 1.0 / 1.48);
        vec3 Tb = refract(-V, N, 1.0 / 1.52);
        vec3 refr = vec3(
          sampleStudio(Tr).r,
          sampleStudio(Tg).g,
          sampleStudio(Tb).b
        );

        vec3 lp = toLocal(pos);

        if (matId < 1.5) {
          // --- MATERIAL 1: SMOKED OBSIDIAN LIQUID GLASS CORE ---
          // Deep glossy dark center with rich refracted teal/cyan/lime edges
          float thickness = pow(NdotV, 1.35);
          vec3 absorption = mix(vec3(0.45, 0.85, 0.90), vec3(0.03, 0.06, 0.09), thickness);
          vec3 glassBody = refr * absorption * 0.72 + vec3(0.004, 0.008, 0.014);

          // Flowing internal caustic sheen
          float phase = sin(lp.x * 2.6 + lp.y * 2.1 + uTime * 0.45) * 0.5 + 0.5;
          vec3 irid = mix(COL_CYAN, COL_EMERALD, phase);
          irid = mix(irid, COL_LIME, 0.34 * (0.5 + 0.5 * cos(lp.y * 2.8 - uTime * 0.38)));

          vec3 surf = mix(glassBody, refl, 0.14 + 0.84 * fresnel);
          surf += irid * fresnel * (0.62 + uPulse * 0.45);
          surf += mix(COL_MIST, COL_LIME, 0.28) * fresnelTight * 0.48;
          surf *= (0.35 + 0.65 * ao);

          col = surf;
        } else if (matId < 2.5) {
          // --- MATERIAL 2: OPTICAL CRYSTAL HALO RING ---
          // Brighter, clear blown-glass ring with crisp chromatic edge refraction
          vec3 ringGlass = mix(bgCol * 0.55 + refr * 0.58, refl, 0.22 + 0.74 * fresnel);
          float ang = atan(lp.z, lp.x);
          float shimmer = 0.5 + 0.5 * sin(ang * 2.0 + uTime * 0.75);
          vec3 rimTint = mix(COL_CYAN, COL_LIME, shimmer * 0.55);

          ringGlass += rimTint * fresnel * (0.75 + uPulse * 0.45);
          ringGlass += COL_MIST * fresnelTight * 0.58;
          ringGlass *= (0.48 + 0.52 * ao);

          col = ringGlass;
        } else {
          // --- MATERIAL 3: FINE LUMINOUS FILAMENT RING ---
          float ang = atan(lp.z, lp.x);
          float wave1 = pow(0.5 + 0.5 * sin(ang * 2.0 - uTime * 1.4), 5.0);
          float wave2 = pow(0.5 + 0.5 * sin(ang * 3.0 + uTime * 0.9), 7.0);
          vec3 glowCol = mix(COL_CYAN, COL_LIME, 0.5 + 0.5 * sin(ang + uTime * 0.6));
          vec3 baseRing = mix(refl * 0.55, glowCol * 1.35, 0.35 + 0.65 * max(wave1, wave2));
          col = baseRing + glowCol * fresnel * (0.6 + uPulse * 0.5);
        }
      } else {
        // Subtle atmospheric halo around the glass silhouette
        float halo = exp(-minDist * 14.0);
        col += mix(COL_CYAN, COL_LIME, 0.35) * halo * (0.08 + uPulse * 0.08);
      }
    }

    // Filmic ACES tone mapping + subtle dithering to eliminate dark banding
    col = aces(col);
    col = pow(col, vec3(0.95));
    float dither = (fract(sin(dot(gl_FragCoord.xy, vec2(12.9898, 78.233))) * 43758.5453) - 0.5) / 255.0;
    col += dither;

    gl_FragColor = vec4(col, 1.0);
  }
`;

function bootRaymarchedGlass() {
  const canvas = document.getElementById('glcanvas');
  const gl = canvas.getContext('webgl', { antialias: false, alpha: false, powerPreference: 'high-performance' });
  if (!gl) return;

  function compile(type, src) {
    const sh = gl.createShader(type);
    gl.shaderSource(sh, src);
    gl.compileShader(sh);
    if (!gl.getShaderParameter(sh, gl.COMPILE_STATUS)) {
      console.error(gl.getShaderInfoLog(sh));
      return null;
    }
    return sh;
  }

  const vs = compile(gl.VERTEX_SHADER, VERT_SRC);
  const fs = compile(gl.FRAGMENT_SHADER, FRAG_SRC);
  if (!vs || !fs) return;

  const prog = gl.createProgram();
  gl.attachShader(prog, vs);
  gl.attachShader(prog, fs);
  gl.linkProgram(prog);
  gl.useProgram(prog);

  const buf = gl.createBuffer();
  gl.bindBuffer(gl.ARRAY_BUFFER, buf);
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);
  const aPos = gl.getAttribLocation(prog, 'aPos');
  gl.enableVertexAttribArray(aPos);
  gl.vertexAttribPointer(aPos, 2, gl.FLOAT, false, 0, 0);

  const uRes   = gl.getUniformLocation(prog, 'uRes');
  const uTime  = gl.getUniformLocation(prog, 'uTime');
  const uMouse = gl.getUniformLocation(prog, 'uMouse');
  const uSpin  = gl.getUniformLocation(prog, 'uSpin');
  const uPulse = gl.getUniformLocation(prog, 'uPulse');
  const uObjX  = gl.getUniformLocation(prog, 'uObjX');
  const uScale = gl.getUniformLocation(prog, 'uScale');

  let cssW = window.innerWidth || 1280;
  let cssH = window.innerHeight || 760;
  let targetObjX = 1.15;
  let curObjX = 1.15;
  let curScale = 1.0;

  function resize() {
    cssW = window.innerWidth || 1280;
    cssH = window.innerHeight || 760;
    const dpr = Math.min(window.devicePixelRatio || 1, 1.75);
    canvas.width = Math.floor(cssW * dpr);
    canvas.height = Math.floor(cssH * dpr);
    gl.viewport(0, 0, canvas.width, canvas.height);

    const aspect = cssW / Math.max(1, cssH);
    const halfH = 5.4 / 1.78;
    const halfW = halfH * aspect;

    if (aspect >= 1.15) {
      curScale = Math.max(0.84, Math.min(1.12, (halfW * 0.44) / 2.05));
      const safeMaxX = Math.max(0.0, halfW - 2.05 * curScale - 0.18);
      targetObjX = Math.min(halfW * 0.42, safeMaxX);
    } else {
      curScale = Math.max(0.68, Math.min(0.92, (halfW * 0.82) / 2.05));
      targetObjX = 0.0;
    }
  }
  resize();
  curObjX = targetObjX;
  window.addEventListener('resize', resize);

  // Smooth magnetic cursor tracking + click-and-drag 360 spin
  let tMouseX = 0, tMouseY = 0, mouseX = 0, mouseY = 0;
  let dragging = false, lastX = 0, lastY = 0;
  let spinX = 0, spinY = 0, velX = 0, velY = 0;
  let pulseTarget = 0, pulseVal = 0;

  function onGlobalMove(cx, cy, vw, vh) {
    tMouseX = (cx / Math.max(1, vw)) * 2.0 - 1.0;
    tMouseY = -((cy / Math.max(1, vh)) * 2.0 - 1.0);
  }

  canvas.addEventListener('pointerdown', e => {
    dragging = true;
    lastX = e.clientX;
    lastY = e.clientY;
    pulseTarget = 1.0;
    canvas.setPointerCapture(e.pointerId);
  });
  canvas.addEventListener('pointermove', e => {
    if (dragging) {
      velX = (e.clientX - lastX) * 0.008;
      velY = (e.clientY - lastY) * 0.008;
      spinX += velX;
      spinY += velY;
      lastX = e.clientX;
      lastY = e.clientY;
    } else {
      onGlobalMove(e.clientX, e.clientY, cssW, cssH);
    }
  });
  canvas.addEventListener('pointerup', () => { dragging = false; });

  try {
    if (window.parent && window.parent !== window) {
      window.parent.addEventListener('pointermove', e => {
        if (!dragging) onGlobalMove(e.clientX, e.clientY, window.parent.innerWidth, window.parent.innerHeight);
      }, { passive: true });
    }
  } catch (_) {}

  const startMs = performance.now();
  function frame(now) {
    requestAnimationFrame(frame);
    const t = (now - startMs) * 0.001;

    mouseX += (tMouseX - mouseX) * 0.045;
    mouseY += (tMouseY - mouseY) * 0.045;
    curObjX += (targetObjX - curObjX) * 0.08;

    pulseTarget *= 0.94;
    pulseVal += (pulseTarget - pulseVal) * 0.12;

    if (!dragging) {
      velX *= 0.94;
      velY *= 0.94;
      spinX += velX;
      spinY += velY;
    }

    gl.uniform2f(uRes, canvas.width, canvas.height);
    gl.uniform1f(uTime, t);
    gl.uniform2f(uMouse, mouseX, mouseY);
    gl.uniform2f(uSpin, spinX, spinY);
    gl.uniform1f(uPulse, pulseVal);
    gl.uniform1f(uObjX, curObjX);
    gl.uniform1f(uScale, curScale);

    gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
  }
  requestAnimationFrame(frame);
}

window.addEventListener('load', bootRaymarchedGlass);
</script>
</body>
</html>"""
    components.html(html, height=1, scrolling=False)


def render_spatial_front_page(logo_html: str) -> bool:
    """Renders the editorial front page over the raymarched optical-glass centerpiece."""
    yash_uri = _load_avatar_uri("yash")
    yug_uri = _load_avatar_uri("yug")

    yash_av = f"<img class='fp-photo' src='{yash_uri}' alt='Yash Vardhan'/>" if yash_uri else "<div class='fp-mono'>YV</div>"
    yug_av = f"<img class='fp-photo' src='{yug_uri}' alt='Yug Singh'/>" if yug_uri else "<div class='fp-mono'>YS</div>"

    st.markdown("""
    <style>
        [data-testid="stSidebar"], [data-testid="stHeader"] { display: none !important; }

        /* Cleanly match the inner site's #050609 obsidian base without purple or dot grid */
        html, body, [data-testid="stAppViewContainer"] {
            background-color: #050609 !important;
            background-image: none !important;
            animation: none !important;
            transform: none !important;
            filter: none !important;
        }

        [data-testid="stMain"],
        [data-testid="stMainBlockContainer"],
        .block-container {
            animation: none !important;
            transform: none !important;
            filter: none !important;
            background: transparent !important;
            background-image: none !important;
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
            text-shadow: 0 16px 48px rgba(0, 0, 0, 0.85);
        }
        .fp-brand-main span {
            background: linear-gradient(115deg, #D2FF00 0%, #E6FF5C 36%, #38BDF8 74%, #10B981 100%);
            background-size: 220% auto;
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            animation: sheenFlow 7s ease-in-out infinite;
            filter: drop-shadow(0 0 28px rgba(210, 255, 0, 0.26));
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
            text-shadow: 0 0 38px rgba(210, 255, 0, 0.30);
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

        /* ================= PRIMARY ACID-LIME CTA ================= */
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
            color: #07080A !important;
            background: linear-gradient(110deg, #D2FF00 0%, #E6FF5C 50%, #D2FF00 100%) !important;
            border: 1px solid rgba(210, 255, 0, 0.45) !important;
            box-shadow:
                inset 0 1px 1px rgba(255, 255, 255, 0.65),
                0 14px 36px -8px rgba(210, 255, 0, 0.50) !important;
            transition: transform 0.25s cubic-bezier(0.16, 1, 0.3, 1), box-shadow 0.25s ease !important;
        }
        .stButton > button[kind="primary"]:hover {
            transform: translateY(-2px) scale(1.015) !important;
            box-shadow:
                inset 0 1px 1px rgba(255, 255, 255, 0.80),
                0 18px 44px -8px rgba(210, 255, 0, 0.68) !important;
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
            color: rgba(161, 161, 170, 0.68);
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
            background: linear-gradient(155deg, rgba(20, 24, 34, 0.66) 0%, rgba(8, 10, 15, 0.86) 100%) !important;
            backdrop-filter: blur(22px) saturate(185%) !important;
            -webkit-backdrop-filter: blur(22px) saturate(185%) !important;
            border: 1px solid rgba(255, 255, 255, 0.12) !important;
            border-top: 1px solid rgba(255, 255, 255, 0.24) !important;
            box-shadow: 0 22px 48px -24px rgba(0, 0, 0, 0.95) !important;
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
            border-color: var(--cc-accent) !important;
            box-shadow: 0 24px 50px -20px var(--cc-glow), 0 0 0 1px var(--cc-accent) !important;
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

    # 1. Mount full-viewport raymarched optical-glass sculpture
    _render_raymarched_glass_backdrop()

    # 2. Top architectural bar + Editorial Hero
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

    # 3. Primary Acid-Lime CTA Button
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
            <a class="fp-creator-card" style="--cc-accent:#D2FF00; --cc-glow:rgba(210,255,0,0.30);"
               href="https://www.linkedin.com/in/yash-vardhan-77956942a/" target="_blank" rel="noopener noreferrer">
                {yash_av}
                <div>
                    <div class="fp-cname">Yash Vardhan</div>
                    <div class="fp-cmeta">B.Tech CSE • 1st Year</div>
                    <div class="fp-cli">LINKEDIN ↗</div>
                </div>
            </a>
            <a class="fp-creator-card" style="--cc-accent:#38BDF8; --cc-glow:rgba(56,189,248,0.30);"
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
