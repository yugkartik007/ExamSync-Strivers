from __future__ import annotations
import json
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components


def _safe_json(obj) -> str:
    return json.dumps(obj).replace("</", "<\\/")


def inject_heavy_ambient_engine() -> None:
    """Injects interactive 3D card tilt physics, cursor spotlight, and scroll progress bar into the inner app."""
    html = r"""<!DOCTYPE html>
<html>
<head><meta charset="UTF-8" /></head>
<body style="margin:0;padding:0;background:transparent;">
<script>
(function() {
  try {
    const doc = window.parent.document;
    const win = window.parent;
    if (!doc || doc.getElementById('examsync-heavy-fx-root')) return;

    // 1. Ambient Cursor Spotlight + Film Grain + Top Scroll Progress Bar
    const root = doc.createElement('div');
    root.id = 'examsync-heavy-fx-root';
    root.innerHTML = `
      <div id="es-cursor-glow" style="
        position:fixed; inset:0; pointer-events:none; z-index:0;
        background: radial-gradient(560px circle at var(--mx, 50%) var(--my, 20%), rgba(210,255,0,0.06), rgba(56,189,248,0.035) 38%, transparent 70%);
        transition: opacity 0.3s ease;
      "></div>
      <div id="es-grain-layer" style="
        position:fixed; inset:0; pointer-events:none; z-index:1; opacity:0.028;
        background-image:url(&quot;data:image/svg+xml,%3Csvg viewBox='0 0 200 200' xmlns='http://www.w3.org/2000/svg'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.85' numOctaves='3' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)'/%3E%3C/svg%3E&quot;);
      "></div>
      <div id="es-scroll-rail" style="
        position:fixed; top:0; left:0; height:2.5px; width:0%; z-index:999999; pointer-events:none;
        background:linear-gradient(90deg, #D2FF00, #38BDF8, #10B981);
        box-shadow:0 0 12px rgba(210,255,0,0.75);
        transition: width 0.08s linear;
      "></div>
    `;
    doc.body.appendChild(root);

    const glow = doc.getElementById('es-cursor-glow');
    const rail = doc.getElementById('es-scroll-rail');

    // Global mouse spotlight tracking
    win.addEventListener('pointermove', (e) => {
      if (glow) {
        glow.style.setProperty('--mx', e.clientX + 'px');
        glow.style.setProperty('--my', e.clientY + 'px');
      }
      // Magnetic 3D tilt + specular sheen on heavy cards
      const card = e.target && e.target.closest
        ? e.target.closest('.hub-card, .bento-card, .contrib-card, .glass-panel')
        : null;
      if (card) {
        const r = card.getBoundingClientRect();
        const x = (e.clientX - r.left) / Math.max(1, r.width);
        const y = (e.clientY - r.top) / Math.max(1, r.height);
        const rx = (0.5 - y) * 7.5;
        const ry = (x - 0.5) * 7.5;
        card.style.setProperty('--gx', (x * 100).toFixed(1) + '%');
        card.style.setProperty('--gy', (y * 100).toFixed(1) + '%');
        card.style.transform = `perspective(950px) rotateX(${rx.toFixed(2)}deg) rotateY(${ry.toFixed(2)}deg) translateY(-4px)`;
        card.dataset.tilted = '1';
      }
    }, { passive: true });

    doc.addEventListener('pointerout', (e) => {
      const card = e.target && e.target.closest
        ? e.target.closest('.hub-card, .bento-card, .contrib-card, .glass-panel')
        : null;
      if (card && card.dataset.tilted === '1' && (!e.relatedTarget || !card.contains(e.relatedTarget))) {
        card.style.transform = '';
        card.dataset.tilted = '0';
      }
    }, true);

    // Track scroll container progress
    function bindScroll() {
      const scroller = doc.querySelector('[data-testid="stAppViewContainer"]') || doc.documentElement;
      if (!scroller || scroller.dataset.esScrollBound) return;
      scroller.dataset.esScrollBound = '1';
      scroller.addEventListener('scroll', () => {
        const max = Math.max(1, scroller.scrollHeight - scroller.clientHeight);
        const pct = Math.min(100, Math.max(0, (scroller.scrollTop / max) * 100));
        if (rail) rail.style.width = pct.toFixed(1) + '%';
      }, { passive: true });
    }
    bindScroll();
    setInterval(bindScroll, 1500);
  } catch (_) {}
})();
</script>
</body>
</html>"""
    components.html(html, height=0, scrolling=False)


def render_login_security_header() -> None:
    """Renders an interactive 3D cryptographic orbital vault header for the Login Portal."""
    html = r"""<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8" />
<style>
  * { box-sizing:border-box; margin:0; padding:0; }
  body { background:transparent; overflow:hidden; font-family:'SF Mono', Menlo, monospace; }
  .vault-bar {
    position:relative; width:100%; height:112px; border-radius:18px; overflow:hidden;
    background: linear-gradient(145deg, rgba(16,20,30,0.92), rgba(7,9,14,0.98));
    border:1px solid rgba(255,255,255,0.12);
    border-top:1px solid rgba(255,255,255,0.28);
    box-shadow: 0 20px 44px -20px rgba(0,0,0,0.95), inset 0 1px 0 rgba(255,255,255,0.18);
    display:flex; align-items:center; justify-content:space-between; padding:0 22px;
  }
  canvas { position:absolute; inset:0; width:100%; height:100%; pointer-events:none; }
  .v-left, .v-right { position:relative; z-index:2; }
  .v-kicker { font-size:9.5px; font-weight:700; letter-spacing:0.2em; color:#D2FF00; }
  .v-main { font-family:-apple-system,sans-serif; font-size:17px; font-weight:800; color:#FFFFFF; margin-top:4px; }
  .v-sub { font-size:10px; color:#94A3B8; margin-top:3px; }
  .v-pill {
    display:inline-flex; align-items:center; gap:7px; padding:6px 12px; border-radius:999px;
    background:rgba(16,185,129,0.12); border:1px solid rgba(16,185,129,0.42);
    font-size:10px; font-weight:700; color:#6EE7B7; letter-spacing:0.1em;
  }
  .v-dot { width:7px; height:7px; border-radius:50%; background:#D2FF00; box-shadow:0 0 10px #D2FF00; }
</style>
</head>
<body>
<div class="vault-bar">
  <canvas id="vc"></canvas>
  <div class="v-left">
    <div class="v-kicker">EXAMSYNC SECURITY GATEWAY</div>
    <div class="v-main">Role-Verified Institutional Access</div>
    <div class="v-sub">MILP SOLVER ENGINE • 3D DIGITAL TWIN • QR HALL TICKETS</div>
  </div>
  <div class="v-right">
    <div class="v-pill"><span class="v-dot"></span>SYSTEM ONLINE</div>
  </div>
</div>
<script>
const c = document.getElementById('vc');
const ctx = c.getContext('2d');
function resize() {
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  c.width = c.clientWidth * dpr;
  c.height = c.clientHeight * dpr;
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
}
resize();
window.addEventListener('resize', resize);

let t = 0;
function draw() {
  requestAnimationFrame(draw);
  t += 0.016;
  const w = c.clientWidth, h = c.clientHeight;
  ctx.clearRect(0, 0, w, h);

  // Perspective grid lines
  ctx.strokeStyle = 'rgba(56,189,248,0.08)';
  ctx.lineWidth = 1;
  for (let x = (t * 22) % 32; x < w; x += 32) {
    ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, h); ctx.stroke();
  }

  // Animated dual holographic rings centered right-of-middle
  const cx = w * 0.62, cy = h * 0.52;
  [36, 54, 72].forEach((r, idx) => {
    ctx.save();
    ctx.translate(cx, cy);
    ctx.rotate(t * (idx % 2 === 0 ? 0.6 : -0.45) + idx);
    ctx.strokeStyle = idx === 0 ? 'rgba(210,255,0,0.45)' : (idx === 1 ? 'rgba(56,189,248,0.32)' : 'rgba(16,185,129,0.22)');
    ctx.lineWidth = idx === 0 ? 1.8 : 1.1;
    ctx.setLineDash(idx === 1 ? [8, 6] : [18, 10]);
    ctx.beginPath();
    ctx.ellipse(0, 0, r, r * 0.48, 0.25 * idx, 0, Math.PI * 2);
    ctx.stroke();
    ctx.restore();
  });

  // Subtle horizontal scanner wave
  const sx = ((t * 95) % (w + 160)) - 80;
  const g = ctx.createLinearGradient(sx - 60, 0, sx + 60, 0);
  g.addColorStop(0, 'rgba(210,255,0,0)');
  g.addColorStop(0.5, 'rgba(210,255,0,0.12)');
  g.addColorStop(1, 'rgba(210,255,0,0)');
  ctx.fillStyle = g;
  ctx.fillRect(sx - 60, 0, 120, h);
}
draw();
</script>
</body>
</html>"""
    components.html(html, height=120, scrolling=False)


def render_3d_command_telemetry(
    rep: dict,
    tt_df: pd.DataFrame,
    sp_df: pd.DataFrame,
    roster_df: pd.DataFrame,
    rooms_df: pd.DataFrame,
) -> None:
    """Renders a heavy 3D WebGL Room-Occupancy Architectural Matrix + Animated Telemetry HUD on the Overview Hub."""
    reg_rooms = rooms_df[rooms_df["room_type"].astype(str).str.lower() == "regular"].copy() if "room_type" in rooms_df.columns else rooms_df.copy()
    if reg_rooms.empty:
        reg_rooms = rooms_df.copy()

    # Compute average / peak room utilization across scheduled slots
    n_slots = max(1, sp_df["slot_id"].nunique()) if not sp_df.empty else 1
    room_slot_counts = sp_df.groupby(["room_id", "slot_id"]).size().reset_index(name="seated") if not sp_df.empty else pd.DataFrame(columns=["room_id", "slot_id", "seated"])
    peak_map = room_slot_counts.groupby("room_id")["seated"].max().to_dict() if not room_slot_counts.empty else {}
    avg_map = room_slot_counts.groupby("room_id")["seated"].mean().to_dict() if not room_slot_counts.empty else {}

    towers = []
    for r in reg_rooms.head(24).itertuples():
        rid = str(r.room_id)
        cap = max(1, int(getattr(r, "exam_capacity", 36)))
        peak = int(peak_map.get(rid, 0))
        avg = float(avg_map.get(rid, 0.0))
        pct = min(100, round(100.0 * peak / cap))
        towers.append({
            "id": rid,
            "floor": str(getattr(r, "floor", 0)),
            "cap": cap,
            "peak": peak,
            "avg": round(avg, 1),
            "pct": pct,
        })

    dept_counts = sp_df["department"].astype(str).value_counts().head(6).to_dict() if not sp_df.empty else {}
    total_seated = int(rep.get("total_registrations_seated", len(sp_df)))
    total_exams = int(rep.get("total_exams_scheduled", len(tt_df)))
    violations = int(rep.get("constraint_violations_count", 0))
    avg_occ = round(sum(t["pct"] for t in towers) / max(1, len(towers))) if towers else 0
    pwd_count = int((sp_df["requires_ground_floor"] == 1).sum()) if ("requires_ground_floor" in sp_df.columns and not sp_df.empty) else 0
    total_duties = len(roster_df) if roster_df is not None else 0

    payload = {
        "towers": towers,
        "depts": [{"name": k, "count": int(v)} for k, v in dept_counts.items()],
        "metrics": {
            "seated": total_seated,
            "exams": total_exams,
            "violations": violations,
            "avg_occ": avg_occ,
            "pwd": pwd_count,
            "duties": total_duties,
            "slots": int(n_slots),
            "rooms": len(towers),
        },
    }
    safe_json = _safe_json(payload)

    html = r"""<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8" />
<style>
  * { box-sizing:border-box; margin:0; padding:0; }
  html, body { width:100%; height:100%; background:transparent; overflow:hidden; font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif; color:#FAFAFA; user-select:none; }
  .cmd-shell {
    width:100%; height:358px; border-radius:24px; overflow:hidden;
    display:grid; grid-template-columns: 1.32fr 1fr;
    background: linear-gradient(145deg, rgba(16,20,30,0.92), rgba(7,9,14,0.98));
    border:1px solid rgba(255,255,255,0.13);
    border-top:1px solid rgba(255,255,255,0.28);
    box-shadow: 0 26px 56px -26px rgba(0,0,0,0.96), inset 0 1px 0 rgba(255,255,255,0.16);
  }
  @media (max-width:860px) { .cmd-shell { grid-template-columns:1fr; height:auto; } }

  .stage-pane {
    position:relative; height:100%; min-height:320px;
    border-right:1px solid rgba(255,255,255,0.08);
    background: radial-gradient(circle at 50% 42%, rgba(56,189,248,0.10) 0%, rgba(5,6,9,0.96) 72%);
  }
  #cityCanvas { width:100%; height:100%; display:block; cursor:grab; }
  #cityCanvas:active { cursor:grabbing; }
  .stage-badge {
    position:absolute; top:14px; left:16px; pointer-events:none;
    background:rgba(8,10,16,0.82); backdrop-filter:blur(12px);
    border:1px solid rgba(255,255,255,0.12); border-radius:11px; padding:7px 12px;
  }
  .sb-k { font-family:'SF Mono',Menlo,monospace; font-size:9.5px; font-weight:700; color:#D2FF00; letter-spacing:0.14em; }
  .sb-t { font-size:13px; font-weight:800; color:#FFFFFF; margin-top:2px; }
  .stage-tip {
    position:absolute; bottom:12px; left:16px; pointer-events:none;
    font-family:'SF Mono',Menlo,monospace; font-size:9.5px; color:#94A3B8;
    background:rgba(8,10,16,0.75); border:1px solid rgba(255,255,255,0.08);
    padding:4px 9px; border-radius:8px;
  }
  .tower-tooltip {
    position:absolute; top:14px; right:14px; display:none;
    background:rgba(9,12,18,0.92); backdrop-filter:blur(12px);
    border:1px solid rgba(210,255,0,0.48); border-radius:11px; padding:8px 12px;
    font-family:'SF Mono',Menlo,monospace; font-size:10.5px;
    box-shadow:0 12px 26px rgba(0,0,0,0.75);
  }

  .hud-pane {
    padding:18px 20px; display:flex; flex-direction:column; justify-content:space-between;
  }
  .hp-head {
    display:flex; justify-content:space-between; align-items:center;
    padding-bottom:10px; border-bottom:1px solid rgba(255,255,255,0.08);
  }
  .hp-k { font-family:'SF Mono',Menlo,monospace; font-size:9.5px; font-weight:700; color:#38BDF8; letter-spacing:0.16em; }
  .hp-live { font-family:'SF Mono',Menlo,monospace; font-size:9.5px; font-weight:700; color:#D2FF00; }

  .rings-row {
    display:grid; grid-template-columns:repeat(3, 1fr); gap:10px; margin:12px 0;
  }
  .ring-card {
    background:rgba(255,255,255,0.035); border:1px solid rgba(255,255,255,0.09);
    border-top:1px solid rgba(255,255,255,0.18); border-radius:14px;
    padding:10px 8px; text-align:center;
  }
  .ring-svg { width:64px; height:64px; transform:rotate(-90deg); }
  .ring-bg { fill:none; stroke:rgba(255,255,255,0.08); stroke-width:5.5; }
  .ring-fg { fill:none; stroke-width:5.5; stroke-linecap:round; transition:stroke-dashoffset 1.2s cubic-bezier(0.16,1,0.3,1); }
  .ring-wrap { position:relative; width:64px; height:64px; margin:0 auto; }
  .ring-val {
    position:absolute; inset:0; display:flex; align-items:center; justify-content:center;
    font-family:'SF Mono',Menlo,monospace; font-size:12.5px; font-weight:800; color:#FFFFFF;
  }
  .ring-lbl { font-family:'SF Mono',Menlo,monospace; font-size:9px; color:#94A3B8; margin-top:6px; letter-spacing:0.08em; }

  .bars-box { display:flex; flex-direction:column; gap:6px; }
  .bar-row { display:grid; grid-template-columns:46px 1fr 48px; align-items:center; gap:8px; font-family:'SF Mono',Menlo,monospace; font-size:10px; }
  .bar-track { height:7px; border-radius:999px; background:rgba(255,255,255,0.07); overflow:hidden; }
  .bar-fill { height:100%; border-radius:999px; transition:width 1.1s cubic-bezier(0.16,1,0.3,1); }

  .stat-strip {
    display:grid; grid-template-columns:repeat(4,1fr); gap:8px;
    margin-top:10px; padding-top:10px; border-top:1px solid rgba(255,255,255,0.08);
  }
  .ss-v { font-family:'SF Mono',Menlo,monospace; font-size:14px; font-weight:800; color:#FAFAFA; }
  .ss-k { font-family:'SF Mono',Menlo,monospace; font-size:8.5px; color:#71717A; margin-top:2px; letter-spacing:0.08em; }
</style>
</head>
<body>
<div class="cmd-shell">
  <div class="stage-pane" id="stagePane">
    <canvas id="cityCanvas"></canvas>
    <div class="stage-badge">
      <div class="sb-k">● LIVE 3D CAMPUS OCCUPANCY MATRIX</div>
      <div class="sb-t" id="cityTitle">Interactive Room Skyline</div>
    </div>
    <div class="tower-tooltip" id="towerTip"></div>
    <div class="stage-tip">Drag to Orbit • Hover Any 3D Classroom Tower for Peak Load</div>
  </div>

  <div class="hud-pane">
    <div class="hp-head">
      <div class="hp-k">REAL-TIME SOLVER TELEMETRY</div>
      <div class="hp-live" id="auditBadge">● VERIFIED</div>
    </div>

    <div class="rings-row" id="ringsRow"></div>
    <div class="bars-box" id="deptBars"></div>

    <div class="stat-strip" id="statStrip"></div>
  </div>
</div>

<script src="https://cdn.jsdelivr.net/npm/three@0.128.0/build/three.min.js"
        onerror="var s=document.createElement('script');s.src='https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js';document.head.appendChild(s);"></script>

<script>
const D = __DATA__;

// Populate Telemetry HUD
const m = D.metrics;
document.getElementById('cityTitle').textContent = `${m.rooms} Active Halls • ${m.slots} Exam Sessions`;
document.getElementById('auditBadge').textContent = m.violations === 0 ? '● 0 CLASHES VERIFIED' : `⚠ ${m.violations} ALERTS`;

const ringSpecs = [
  { val: m.violations === 0 ? 100 : Math.max(0, 100 - m.violations * 10), txt: m.violations === 0 ? '100%' : `${m.violations}`, lbl: 'CLASH-FREE', col: '#D2FF00' },
  { val: m.avg_occ, txt: `${m.avg_occ}%`, lbl: 'PEAK FILL', col: '#38BDF8' },
  { val: 100, txt: `${m.pwd}`, lbl: 'PwD FLOOR-0', col: '#10B981' },
];
const C = 2 * Math.PI * 26;
document.getElementById('ringsRow').innerHTML = ringSpecs.map((r, i) => `
  <div class="ring-card">
    <div class="ring-wrap">
      <svg class="ring-svg" viewBox="0 0 64 64">
        <circle class="ring-bg" cx="32" cy="32" r="26"></circle>
        <circle class="ring-fg" id="rfg_${i}" cx="32" cy="32" r="26" stroke="${r.col}"
                stroke-dasharray="${C.toFixed(1)}" stroke-dashoffset="${C.toFixed(1)}"></circle>
      </svg>
      <div class="ring-val">${r.txt}</div>
    </div>
    <div class="ring-lbl">${r.lbl}</div>
  </div>
`).join('');

setTimeout(() => {
  ringSpecs.forEach((r, i) => {
    const el = document.getElementById('rfg_' + i);
    if (el) el.style.strokeDashoffset = (C * (1 - r.val / 100)).toFixed(1);
  });
}, 80);

const maxDept = Math.max(1, ...D.depts.map(x => x.count));
const barCols = ['#D2FF00', '#38BDF8', '#10B981', '#0EA5E9', '#84CC16', '#2DD4BF'];
document.getElementById('deptBars').innerHTML = D.depts.slice(0, 5).map((dp, idx) => {
  const wPct = Math.round((dp.count / maxDept) * 100);
  const col = barCols[idx % barCols.length];
  return `<div class="bar-row">
    <span style="color:#E4E4E7;font-weight:700;">${dp.name}</span>
    <div class="bar-track"><div class="bar-fill" style="width:${wPct}%;background:linear-gradient(90deg,${col},rgba(255,255,255,0.65));box-shadow:0 0 10px ${col};"></div></div>
    <span style="text-align:right;color:#94A3B8;">${dp.count}</span>
  </div>`;
}).join('');

document.getElementById('statStrip').innerHTML = `
  <div><div class="ss-v" style="color:#D2FF00;">${m.seated.toLocaleString()}</div><div class="ss-k">SEATINGS</div></div>
  <div><div class="ss-v">${m.exams}</div><div class="ss-k">COURSES</div></div>
  <div><div class="ss-v" style="color:#38BDF8;">${m.duties}</div><div class="ss-k">DUTIES</div></div>
  <div><div class="ss-v" style="color:#10B981;">${m.slots}</div><div class="ss-k">SESSIONS</div></div>
`;

// 3D WebGL Classroom Skyline
function bootCity() {
  if (typeof THREE === 'undefined') return;
  const pane = document.getElementById('stagePane');
  const canvas = document.getElementById('cityCanvas');
  const w = pane.clientWidth || 640, h = pane.clientHeight || 358;

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(38, w / h, 0.1, 100);
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.setSize(w, h);

  scene.add(new THREE.AmbientLight(0x94A3B8, 0.8));
  const dl1 = new THREE.DirectionalLight(0xD2FF00, 1.1);
  dl1.position.set(6, 10, 6);
  scene.add(dl1);
  const dl2 = new THREE.DirectionalLight(0x38BDF8, 0.9);
  dl2.position.set(-7, 6, -5);
  scene.add(dl2);

  const world = new THREE.Group();
  scene.add(world);

  // Dark Glass Base Plinth & Grid
  const grid = new THREE.GridHelper(11, 22, 0x38BDF8, 0x1E293B);
  grid.position.y = -0.01;
  world.add(grid);

  const baseDisc = new THREE.Mesh(
    new THREE.CylinderGeometry(4.6, 4.9, 0.18, 48),
    new THREE.MeshStandardMaterial({ color: 0x0B0F18, roughness: 0.35, metalness: 0.7 })
  );
  baseDisc.position.y = -0.10;
  world.add(baseDisc);

  const ringLine = new THREE.Mesh(
    new THREE.RingGeometry(4.52, 4.62, 64),
    new THREE.MeshBasicMaterial({ color: 0xD2FF00, side: THREE.DoubleSide, transparent: true, opacity: 0.55 })
  );
  ringLine.rotation.x = -Math.PI / 2;
  ringLine.position.y = 0.005;
  world.add(ringLine);

  const towers = D.towers;
  const n = Math.max(1, towers.length);
  const cols = Math.ceil(Math.sqrt(n));
  const rows = Math.ceil(n / cols);
  const spacing = Math.min(1.28, 5.8 / Math.max(cols, rows));

  const pickables = [];
  towers.forEach((tw, idx) => {
    const r = Math.floor(idx / cols);
    const c = idx % cols;
    const x = (c - (cols - 1) / 2) * spacing;
    const z = (r - (rows - 1) / 2) * spacing;
    const targetH = Math.max(0.32, (tw.pct / 100) * 2.55);

    const colHex = tw.pct >= 85 ? 0xD2FF00 : (tw.pct >= 55 ? 0x38BDF8 : 0x10B981);
    const bodyMat = new THREE.MeshStandardMaterial({
      color: colHex,
      emissive: colHex,
      emissiveIntensity: 0.28,
      roughness: 0.22,
      metalness: 0.45,
      transparent: true,
      opacity: 0.84,
    });
    const boxW = spacing * 0.62;
    const mesh = new THREE.Mesh(new THREE.BoxGeometry(boxW, 1, boxW), bodyMat);
    mesh.position.set(x, targetH / 2, z);
    mesh.scale.y = 0.01;
    mesh.userData = { tw, targetH, baseEmissive: 0.28 };
    world.add(mesh);
    pickables.push(mesh);

    // Crisp luminous cap plate
    const cap = new THREE.Mesh(
      new THREE.BoxGeometry(boxW + 0.03, 0.05, boxW + 0.03),
      new THREE.MeshBasicMaterial({ color: colHex })
    );
    cap.position.set(x, targetH + 0.03, z);
    world.add(cap);
  });

  // Orbit + Hover Raycast
  let theta = 0.65, phi = 0.96, radius = 9.2;
  let dTheta = theta, dPhi = phi;
  let dragging = false, lx = 0, ly = 0;
  const raycaster = new THREE.Raycaster();
  const mouse = new THREE.Vector2(-9, -9);
  const tipEl = document.getElementById('towerTip');

  canvas.addEventListener('pointerdown', e => { dragging = true; lx = e.clientX; ly = e.clientY; canvas.setPointerCapture(e.pointerId); });
  canvas.addEventListener('pointermove', e => {
    const rect = canvas.getBoundingClientRect();
    mouse.x = ((e.clientX - rect.left) / rect.width) * 2 - 1;
    mouse.y = -((e.clientY - rect.top) / rect.height) * 2 + 1;
    if (dragging) {
      dTheta -= (e.clientX - lx) * 0.008;
      dPhi = Math.max(0.35, Math.min(1.38, dPhi - (e.clientY - ly) * 0.006));
      lx = e.clientX; ly = e.clientY;
    }
  });
  canvas.addEventListener('pointerup', () => { dragging = false; });
  canvas.addEventListener('pointerleave', () => { mouse.set(-9, -9); tipEl.style.display = 'none'; });

  const clock = new THREE.Clock();
  function anim() {
    requestAnimationFrame(anim);
    const t = clock.getElapsedTime();
    if (!dragging) dTheta += 0.0028;

    theta += (dTheta - theta) * 0.08;
    phi += (dPhi - phi) * 0.08;

    camera.position.set(
      radius * Math.sin(phi) * Math.sin(theta),
      radius * Math.cos(phi) + 0.6,
      radius * Math.sin(phi) * Math.cos(theta)
    );
    camera.lookAt(0, 0.85, 0);

    // Smooth rise entrance animation
    pickables.forEach(p => {
      const th = p.userData.targetH;
      p.scale.y += (th - p.scale.y) * 0.08;
      p.position.y = p.scale.y / 2;
      p.material.emissiveIntensity = p.userData.baseEmissive;
    });

    raycaster.setFromCamera(mouse, camera);
    const hits = raycaster.intersectObjects(pickables, false);
    if (hits.length > 0) {
      const hObj = hits[0].object;
      const tw = hObj.userData.tw;
      hObj.material.emissiveIntensity = 0.85;
      tipEl.innerHTML = `<b style="color:#D2FF00;">ROOM ${tw.id}</b> (Floor ${tw.floor})<br>` +
        `Peak: <b style="color:#FFFFFF;">${tw.peak}/${tw.cap}</b> (${tw.pct}%) • Avg: ${tw.avg}`;
      tipEl.style.display = 'block';
    } else {
      tipEl.style.display = 'none';
    }

    renderer.render(scene, camera);
  }
  anim();
}

window.addEventListener('load', () => {
  if (typeof THREE !== 'undefined') bootCity();
  else setTimeout(bootCity, 500);
});
</script>
</body>
</html>"""
    components.html(html.replace("__DATA__", safe_json), height=370, scrolling=False)


def render_interactive_gantt_timeline(tt_df: pd.DataFrame) -> None:
    """Renders an interactive, animated Session Load & Exam Density Deck for the Timetable workspace."""
    if tt_df is None or tt_df.empty:
        return

    grouped = (
        tt_df.groupby(["date", "slot_id", "start_time", "end_time"], as_index=False)
        .agg(courses=("exam_id", "count"), students=("registered_students", "sum"))
        .sort_values(["date", "start_time"])
    )
    bars = [
        {
            "date": str(r.date),
            "slot": str(r.slot_id),
            "time": f"{r.start_time}–{r.end_time}",
            "courses": int(r.courses),
            "students": int(r.students),
        }
        for r in grouped.itertuples()
    ]
    safe_json = _safe_json({"bars": bars})

    html = r"""<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8" />
<style>
  * { box-sizing:border-box; margin:0; padding:0; }
  body { background:transparent; overflow:hidden; font-family:-apple-system,sans-serif; color:#FAFAFA; user-select:none; }
  .tl-card {
    width:100%; height:196px; border-radius:20px; padding:16px 20px;
    background:linear-gradient(145deg, rgba(16,20,30,0.90), rgba(7,9,14,0.96));
    border:1px solid rgba(255,255,255,0.12); border-top:1px solid rgba(255,255,255,0.25);
    box-shadow:0 20px 44px -22px rgba(0,0,0,0.95), inset 0 1px 0 rgba(255,255,255,0.14);
    display:flex; flex-direction:column; justify-content:space-between;
  }
  .tl-top { display:flex; justify-content:space-between; align-items:center; gap:12px; }
  .tl-k { font-family:'SF Mono',Menlo,monospace; font-size:10px; font-weight:700; color:#D2FF00; letter-spacing:0.15em; }
  .tl-readout { font-family:'SF Mono',Menlo,monospace; font-size:11px; color:#7DD3FC; }
  .tl-bars {
    display:flex; align-items:flex-end; gap:8px; height:112px; padding-top:12px;
    border-bottom:1px solid rgba(255,255,255,0.10);
  }
  .tl-col {
    flex:1; min-width:22px; height:100%; display:flex; flex-direction:column; justify-content:flex-end; align-items:center;
    cursor:pointer; position:relative;
  }
  .tl-bar {
    width:100%; max-width:44px; border-radius:8px 8px 3px 3px;
    transition:transform 0.2s ease, filter 0.2s ease;
  }
  .tl-col:hover .tl-bar { transform:scaleY(1.06); filter:brightness(1.25); }
  .tl-lbl {
    font-family:'SF Mono',Menlo,monospace; font-size:9px; color:#94A3B8;
    margin-top:6px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; max-width:100%;
  }
</style>
</head>
<body>
<div class="tl-card">
  <div class="tl-top">
    <div class="tl-k">● SESSION LOAD & EXAMINATION DENSITY SPECTRUM</div>
    <div class="tl-readout" id="tlReadout">Hover any session bar to inspect student throughput</div>
  </div>
  <div class="tl-bars" id="tlBars"></div>
</div>
<script>
const D = __DATA__;
const maxStu = Math.max(1, ...D.bars.map(b => b.students));
const readout = document.getElementById('tlReadout');
const container = document.getElementById('tlBars');

D.bars.forEach((b, i) => {
  const pct = Math.max(12, Math.round((b.students / maxStu) * 100));
  const isPeak = b.students === maxStu;
  const col = isPeak
    ? 'linear-gradient(180deg, #D2FF00 0%, rgba(210,255,0,0.32) 100%)'
    : (i % 2 === 0
      ? 'linear-gradient(180deg, #38BDF8 0%, rgba(56,189,248,0.28) 100%)'
      : 'linear-gradient(180deg, #10B981 0%, rgba(16,185,129,0.28) 100%)');
  const el = document.createElement('div');
  el.className = 'tl-col';
  el.innerHTML = `
    <div class="tl-bar" style="height:${pct}%; background:${col}; box-shadow:0 0 14px -4px ${isPeak ? '#D2FF00' : '#38BDF8'};"></div>
    <div class="tl-lbl">${b.slot}</div>
  `;
  el.addEventListener('mouseenter', () => {
    readout.innerHTML = `<b style="color:#D2FF00;">${b.slot}</b> • ${b.date} (${b.time}) — <b style="color:#FFFFFF;">${b.courses} Courses</b> • <b style="color:#38BDF8;">${b.students} Students</b>`;
  });
  container.appendChild(el);
});
</script>
</body>
</html>"""
    components.html(html.replace("__DATA__", safe_json), height=206, scrolling=False)


def render_duty_balance_visualizer(roster_df: pd.DataFrame, pers_df: pd.DataFrame) -> None:
    """Renders an animated Invigilation Fairness & Quota Compliance Studio for the Duty Roster workspace."""
    if roster_df is None or roster_df.empty or pers_df is None or pers_df.empty:
        return

    fac_only = pers_df[pers_df["designation"].astype(str) != "Teaching Assistant"].copy()
    reg_assigned = roster_df[roster_df["role"].isin(["Faculty_Regular", "Faculty_Sick_Room"])].groupby("person_id").size()
    res_assigned = roster_df[roster_df["role"] == "Faculty_Reserve"].groupby("person_id").size()
    exact_matches = 0
    for r in fac_only.itertuples():
        pid = str(r.person_id)
        ra = int(reg_assigned.get(pid, 0))
        rsa = int(res_assigned.get(pid, 0))
        tq = int(getattr(r, "regular_quota", 0) or 0)
        tr = int(getattr(r, "reserve_quota", 0) or 0)
        if ra == tq and rsa == tr:
            exact_matches += 1
    quota_pct = round(100.0 * exact_matches / max(1, len(fac_only)))

    ta_only = pers_df[pers_df["designation"].astype(str) == "Teaching Assistant"].copy()
    ta_assigned = roster_df[roster_df["role"] == "TA"].groupby("person_id").size()
    ta_vals = [int(ta_assigned.get(str(pid), 0)) for pid in ta_only["person_id"]] if not ta_only.empty else [0]
    ta_spread = (max(ta_vals) - min(ta_vals)) if ta_vals else 0

    dept_duties = roster_df["department"].astype(str).value_counts().head(6).to_dict()
    safe_json = _safe_json({
        "quota_pct": quota_pct,
        "exact_matches": exact_matches,
        "total_fac": len(fac_only),
        "ta_spread": ta_spread,
        "ta_avg": round(sum(ta_vals) / max(1, len(ta_vals)), 1),
        "total_duties": len(roster_df),
        "depts": [{"name": k, "count": int(v)} for k, v in dept_duties.items()],
    })

    html = r"""<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8" />
<style>
  * { box-sizing:border-box; margin:0; padding:0; }
  body { background:transparent; overflow:hidden; font-family:-apple-system,sans-serif; color:#FAFAFA; }
  .db-card {
    width:100%; height:172px; border-radius:20px; padding:16px 20px;
    display:grid; grid-template-columns: 1fr 1fr 1.35fr; gap:18px; align-items:center;
    background:linear-gradient(145deg, rgba(16,20,30,0.92), rgba(7,9,14,0.97));
    border:1px solid rgba(255,255,255,0.12); border-top:1px solid rgba(255,255,255,0.25);
    box-shadow:0 20px 44px -22px rgba(0,0,0,0.95);
  }
  .db-metric {
    display:flex; align-items:center; gap:14px;
    padding-right:14px; border-right:1px solid rgba(255,255,255,0.08);
  }
  .db-ring { position:relative; width:76px; height:76px; flex-shrink:0; }
  .db-ring svg { width:76px; height:76px; transform:rotate(-90deg); }
  .db-rv { position:absolute; inset:0; display:flex; align-items:center; justify-content:center; font-family:'SF Mono',Menlo,monospace; font-size:14px; font-weight:800; }
  .db-k { font-family:'SF Mono',Menlo,monospace; font-size:9.5px; color:#94A3B8; letter-spacing:0.12em; }
  .db-h { font-size:15px; font-weight:800; margin-top:3px; }
  .db-s { font-size:11px; color:#A1A1AA; margin-top:3px; }
  .db-bars { display:flex; flex-direction:column; gap:6px; }
  .db-br { display:grid; grid-template-columns:46px 1fr 36px; align-items:center; gap:8px; font-family:'SF Mono',Menlo,monospace; font-size:10px; }
  .db-tr { height:6.5px; border-radius:999px; background:rgba(255,255,255,0.08); overflow:hidden; }
  .db-fl { height:100%; border-radius:999px; }
</style>
</head>
<body>
<div class="db-card">
  <div class="db-metric">
    <div class="db-ring">
      <svg viewBox="0 0 76 76">
        <circle cx="38" cy="38" r="31" fill="none" stroke="rgba(255,255,255,0.08)" stroke-width="6"/>
        <circle id="qArc" cx="38" cy="38" r="31" fill="none" stroke="#D2FF00" stroke-width="6" stroke-linecap="round"/>
      </svg>
      <div class="db-rv" style="color:#D2FF00;" id="qVal">100%</div>
    </div>
    <div>
      <div class="db-k">FACULTY QUOTAS</div>
      <div class="db-h" id="qHead">Exact Compliance</div>
      <div class="db-s" id="qSub">All designations matched</div>
    </div>
  </div>

  <div class="db-metric">
    <div class="db-ring">
      <svg viewBox="0 0 76 76">
        <circle cx="38" cy="38" r="31" fill="none" stroke="rgba(255,255,255,0.08)" stroke-width="6"/>
        <circle id="tArc" cx="38" cy="38" r="31" fill="none" stroke="#38BDF8" stroke-width="6" stroke-linecap="round"/>
      </svg>
      <div class="db-rv" style="color:#38BDF8;" id="tVal">±1</div>
    </div>
    <div>
      <div class="db-k">TA EQUILIBRIUM</div>
      <div class="db-h" id="tHead">Fairness Verified</div>
      <div class="db-s" id="tSub">Avg duties balanced</div>
    </div>
  </div>

  <div>
    <div class="db-k" style="margin-bottom:8px;color:#10B981;">DUTIES BY DEPARTMENT</div>
    <div class="db-bars" id="dbBars"></div>
  </div>
</div>
<script>
const D = __DATA__;
const C = 2 * Math.PI * 31;
const qArc = document.getElementById('qArc');
qArc.setAttribute('stroke-dasharray', C);
qArc.setAttribute('stroke-dashoffset', C * (1 - D.quota_pct / 100));
document.getElementById('qVal').textContent = D.quota_pct + '%';
document.getElementById('qSub').textContent = `${D.exact_matches}/${D.total_fac} faculty exact match`;

const tArc = document.getElementById('tArc');
tArc.setAttribute('stroke-dasharray', C);
tArc.setAttribute('stroke-dashoffset', C * (D.ta_spread <= 1 ? 0.04 : 0.25));
document.getElementById('tVal').textContent = `±${D.ta_spread}`;
document.getElementById('tSub').textContent = `Avg ${D.ta_avg} duties • ${D.total_duties} total`;

const maxD = Math.max(1, ...D.depts.map(x => x.count));
const cols = ['#D2FF00', '#38BDF8', '#10B981', '#0EA5E9', '#84CC16'];
document.getElementById('dbBars').innerHTML = D.depts.slice(0, 5).map((d, i) => `
  <div class="db-br">
    <span style="font-weight:700;">${d.name}</span>
    <div class="db-tr"><div class="db-fl" style="width:${Math.round(100*d.count/maxD)}%;background:${cols[i%cols.length]};"></div></div>
    <span style="text-align:right;color:#94A3B8;">${d.count}</span>
  </div>
`).join('');
</script>
</body>
</html>"""
    components.html(html.replace("__DATA__", safe_json), height=182, scrolling=False)


def render_emergency_seismic_console(last_res: dict | None, sched_diff: dict | None, has_outputs: bool) -> None:
    """Renders a live dual-channel Resilience & Contingency Waveform Console for the Emergency workspace."""
    state = "nominal"
    headline = "All Examination Constraints Nominal — Zero Active Disruptions"
    if last_res and last_res.get("status") == "INFEASIBLE":
        state = "critical"
        headline = f"Resource Shortage Triggered ({last_res.get('stage', 'Solver')}) — Interactive Relaxation Ready"
    elif sched_diff:
        state = "repaired"
        cts = sched_diff.get("counts", {})
        headline = f"Live Repair Active — {cts.get('exams', 0)} Courses • {cts.get('seats', 0)} Seats • {cts.get('duties', 0)} Duties Re-balanced"
    elif not has_outputs:
        state = "standby"
        headline = "Solver Engine on Standby — Run Optimizer to Arm Live Contingency Telemetry"

    safe_json = _safe_json({"state": state, "headline": headline})

    html = r"""<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8" />
<style>
  * { box-sizing:border-box; margin:0; padding:0; }
  body { background:transparent; overflow:hidden; font-family:-apple-system,sans-serif; color:#FAFAFA; }
  .seis-card {
    position:relative; width:100%; height:148px; border-radius:20px; overflow:hidden;
    background:linear-gradient(145deg, rgba(16,20,30,0.92), rgba(7,9,14,0.98));
    border:1px solid rgba(255,255,255,0.12); border-top:1px solid rgba(255,255,255,0.24);
    box-shadow:0 20px 44px -22px rgba(0,0,0,0.95);
    padding:14px 20px; display:flex; flex-direction:column; justify-content:space-between;
  }
  canvas { position:absolute; inset:0; width:100%; height:100%; pointer-events:none; }
  .sc-top, .sc-bot { position:relative; z-index:2; display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px; }
  .sc-k { font-family:'SF Mono',Menlo,monospace; font-size:10px; font-weight:700; letter-spacing:0.16em; }
  .sc-h { font-size:13.5px; font-weight:700; color:#F8FAFC; }
  .sc-nodes { display:flex; gap:8px; flex-wrap:wrap; }
  .sc-node {
    font-family:'SF Mono',Menlo,monospace; font-size:9.5px; font-weight:700;
    padding:4px 10px; border-radius:999px;
    background:rgba(255,255,255,0.05); border:1px solid rgba(255,255,255,0.12); color:#CBD5E1;
  }
</style>
</head>
<body>
<div class="seis-card">
  <canvas id="sc"></canvas>
  <div class="sc-top">
    <div>
      <div class="sc-k" id="scKicker">● CONTINGENCY TELEMETRY</div>
      <div class="sc-h" id="scHead"></div>
    </div>
    <div class="sc-nodes">
      <span class="sc-node">TIMETABLE MILP</span>
      <span class="sc-node">CHECKERBOARD PACKER</span>
      <span class="sc-node">QUOTA BALANCER</span>
    </div>
  </div>
  <div class="sc-bot">
    <span style="font-family:'SF Mono',Menlo,monospace;font-size:9.5px;color:#71717A;">REAL-TIME CONSTRAINT INTEGRITY OSCILLOSCOPE</span>
    <span id="scStateTag" style="font-family:'SF Mono',Menlo,monospace;font-size:10px;font-weight:800;"></span>
  </div>
</div>
<script>
const D = __DATA__;
const palette = {
  nominal:  { main: '#10B981', sec: '#38BDF8', amp: 14, freq: 0.025, tag: 'STATUS: NOMINAL' },
  repaired: { main: '#D2FF00', sec: '#38BDF8', amp: 20, freq: 0.036, tag: 'STATUS: REPAIRED ⚡' },
  critical: { main: '#EF4444', sec: '#F59E0B', amp: 32, freq: 0.065, tag: 'STATUS: SHORTAGE DETECTED' },
  standby:  { main: '#38BDF8', sec: '#64748B', amp: 10, freq: 0.020, tag: 'STATUS: STANDBY' },
}[D.state] || { main: '#10B981', sec: '#38BDF8', amp: 14, freq: 0.025, tag: 'NOMINAL' };

document.getElementById('scHead').textContent = D.headline;
document.getElementById('scKicker').style.color = palette.main;
document.getElementById('scStateTag').style.color = palette.main;
document.getElementById('scStateTag').textContent = palette.tag;

const c = document.getElementById('sc');
const ctx = c.getContext('2d');
function resize() {
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  c.width = c.clientWidth * dpr; c.height = c.clientHeight * dpr;
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
}
resize();
window.addEventListener('resize', resize);

let t = 0;
function draw() {
  requestAnimationFrame(draw);
  t += 0.045;
  const w = c.clientWidth, h = c.clientHeight;
  ctx.clearRect(0, 0, w, h);

  // Subtle horizontal oscilloscope grid
  ctx.strokeStyle = 'rgba(255,255,255,0.04)';
  ctx.lineWidth = 1;
  for (let y = 26; y < h; y += 26) { ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(w, y); ctx.stroke(); }

  // Dual animated wave tracks
  [
    { col: palette.sec, amp: palette.amp * 0.55, spd: 0.8, lw: 1.4, alpha: 0.45 },
    { col: palette.main, amp: palette.amp, spd: 1.3, lw: 2.2, alpha: 0.85 },
  ].forEach(wv => {
    ctx.save();
    ctx.globalAlpha = wv.alpha;
    ctx.strokeStyle = wv.col;
    ctx.lineWidth = wv.lw;
    ctx.shadowColor = wv.col;
    ctx.shadowBlur = 12;
    ctx.beginPath();
    for (let x = 0; x <= w; x += 4) {
      const env = Math.sin((x / w) * Math.PI);
      const y = h * 0.54 + Math.sin(x * palette.freq - t * wv.spd) * wv.amp * env
                + Math.sin(x * palette.freq * 2.3 + t * 1.9) * (wv.amp * 0.28) * env;
      if (x === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
    }
    ctx.stroke();
    ctx.restore();
  });
}
draw();
</script>
</body>
</html>"""
    components.html(html.replace("__DATA__", safe_json), height=156, scrolling=False)


def render_student_holographic_pass(
    student_id: str,
    dept: str,
    semester: str,
    access_label: str,
    exam_count: int,
    first_date: str,
    last_date: str,
) -> None:
    """Renders an interactive 3D tiltable metallic-glass Student Hall Ticket with holographic light sheen."""
    safe_json = _safe_json({
        "id": str(student_id),
        "dept": str(dept),
        "sem": str(semester),
        "acc": str(access_label),
        "count": int(exam_count),
        "window": f"{first_date} → {last_date}",
    })

    html = r"""<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8" />
<style>
  * { box-sizing:border-box; margin:0; padding:0; }
  body { background:transparent; display:flex; align-items:center; justify-content:center; padding:8px 4px; font-family:-apple-system,sans-serif; overflow:hidden; }
  .stage { width:100%; perspective:1100px; }
  .holo-card {
    position:relative; width:100%; height:210px; border-radius:22px; overflow:hidden;
    padding:22px 26px; display:flex; flex-direction:column; justify-content:space-between;
    background:
      radial-gradient(circle at var(--mx, 75%) var(--my, 20%), rgba(210,255,0,0.20), rgba(56,189,248,0.12) 34%, transparent 65%),
      linear-gradient(135deg, #131824 0%, #090C13 55%, #0F1722 100%);
    border:1px solid rgba(255,255,255,0.16);
    border-top:1px solid rgba(255,255,255,0.38);
    box-shadow: 0 26px 52px -22px rgba(0,0,0,0.95), inset 0 1px 0 rgba(255,255,255,0.22);
    transform-style:preserve-3d;
    transition:transform 0.14s ease-out;
    cursor:pointer;
  }
  .holo-foil {
    position:absolute; inset:0; pointer-events:none; opacity:0.32; mix-blend-mode:screen;
    background:linear-gradient(115deg, transparent 22%, rgba(210,255,0,0.45) 45%, rgba(56,189,248,0.55) 55%, transparent 78%);
    transform:translateX(var(--fx, -25%));
    transition:transform 0.12s ease-out;
  }
  .hc-top, .hc-mid, .hc-bot { position:relative; z-index:2; display:flex; justify-content:space-between; align-items:center; }
  .hc-kicker { font-family:'SF Mono',Menlo,monospace; font-size:10px; font-weight:700; color:#D2FF00; letter-spacing:0.18em; }
  .hc-chip {
    width:40px; height:28px; border-radius:6px;
    background:linear-gradient(135deg, #D2FF00 0%, #94A3B8 55%, #38BDF8 100%);
    border:1px solid rgba(255,255,255,0.45);
    box-shadow:inset 0 0 8px rgba(0,0,0,0.45);
  }
  .hc-id { font-family:'SF Mono',Menlo,monospace; font-size:30px; font-weight:800; color:#FFFFFF; letter-spacing:0.06em; }
  .hc-dept { font-family:'SF Mono',Menlo,monospace; font-size:12px; font-weight:700; color:#7DD3FC; margin-top:2px; }
  .hc-stat { font-family:'SF Mono',Menlo,monospace; font-size:10.5px; color:#CBD5E1; }
  .hc-stat b { color:#D2FF00; }
  .hc-ver {
    font-family:'SF Mono',Menlo,monospace; font-size:9.5px; font-weight:800; color:#050609;
    background:#D2FF00; padding:4px 10px; border-radius:999px; letter-spacing:0.08em;
  }
</style>
</head>
<body>
<div class="stage">
  <div class="holo-card" id="hCard">
    <div class="holo-foil"></div>
    <div class="hc-top">
      <div>
        <div class="hc-kicker">MNNIT ALLAHABAD • DIGITAL ADMIT PASS</div>
        <div style="font-size:11px;color:#94A3B8;margin-top:2px;">EXAMSYNC SOLVER-VERIFIED CREDENTIAL</div>
      </div>
      <div class="hc-chip"></div>
    </div>

    <div class="hc-mid">
      <div>
        <div class="hc-id" id="hcId"></div>
        <div class="hc-dept" id="hcDept"></div>
      </div>
      <div class="hc-ver">VERIFIED ✓</div>
    </div>

    <div class="hc-bot">
      <div class="hc-stat">EXAMS: <b id="hcCount"></b> &nbsp;|&nbsp; WINDOW: <b id="hcWin"></b></div>
      <div class="hc-stat" id="hcAcc" style="color:#6EE7B7;"></div>
    </div>
  </div>
</div>
<script>
const D = __DATA__;
document.getElementById('hcId').textContent = D.id;
document.getElementById('hcDept').textContent = `${D.dept} • SEMESTER ${D.sem}`;
document.getElementById('hcCount').textContent = D.count;
document.getElementById('hcWin').textContent = D.window;
document.getElementById('hcAcc').textContent = D.acc.toUpperCase();

const card = document.getElementById('hCard');
card.addEventListener('pointermove', e => {
  const r = card.getBoundingClientRect();
  const x = (e.clientX - r.left) / r.width;
  const y = (e.clientY - r.top) / r.height;
  const rx = (0.5 - y) * 14;
  const ry = (x - 0.5) * 14;
  card.style.transform = `rotateX(${rx.toFixed(2)}deg) rotateY(${ry.toFixed(2)}deg) scale(1.015)`;
  card.style.setProperty('--mx', (x * 100).toFixed(1) + '%');
  card.style.setProperty('--my', (y * 100).toFixed(1) + '%');
  card.style.setProperty('--fx', ((x - 0.5) * 65).toFixed(1) + '%');
});
card.addEventListener('pointerleave', () => {
  card.style.transform = 'rotateX(0deg) rotateY(0deg) scale(1)';
  card.style.setProperty('--fx', '-25%');
});
</script>
</body>
</html>"""
    components.html(html.replace("__DATA__", safe_json), height=228, scrolling=False)
