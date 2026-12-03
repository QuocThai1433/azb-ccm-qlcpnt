// Cảnh 3D thật cho "thước tiến độ" ở hero Trang chủ (03/12/2026, lão đại chọn Three.js, mức chuyển động vừa phải).
// Thước thành một thanh 3D có chiều sâu; ba mốc là ba vật thể thật cùng nghĩa với bản phẳng: vòng xuyến = thời gian, thoi (bát diện) = kế hoạch
// luỹ kế, khối vuông = chi phí thực tế (có vòng sóng lan ra). Vùng tô giữa kế hoạch và thực tế là một khối mờ. Phía sau là lưới sàn trôi chậm và vài hạt sáng.
// Vị trí mốc trên trục khớp nhãn 0 %…100 % bên dưới (camera chiếu sao cho một đơn vị cảnh bằng một px CSS ở mặt phẳng thước), nên số vẫn đọc đúng.
//
// Thư viện: thư mục vendor/three của giao diện (xem NGUON.txt ở đó), chỉ tải khi hero hiện ra, không gọi internet.
// Không dùng khi: máy bật "giảm chuyển động", màn hẹp (≤ 768px), không có WebGL, hoặc người dùng bấm "Tắt 3D": khi đó vẫn là thước phẳng.
// Tiết kiệm: vòng lặp tự dừng khi hero ra khỏi màn hình hoặc tab bị ẩn; huỷ sạch (geometry, material, renderer, ngữ cảnh WebGL) khi hero rời khỏi trang.
import { rulerTop } from "./progress-ruler.js";

const THREE_URL = "/static/vendor/three/three.module.js";
const PREF = "ccm.home3d";
const FIELD_H = 170;            // chiều cao vùng thước (px)
const FOV = 24;

const reduced = () => window.matchMedia("(prefers-reduced-motion: reduce)").matches;
const small = () => window.matchMedia("(max-width: 768px)").matches;

let webgl = null;
function webglOk() {
  if (webgl === null) {
    try { const c = document.createElement("canvas"); webgl = !!(c.getContext("webgl2") || c.getContext("webgl")); } catch (error) { webgl = false; }
  }
  return webgl;
}

/** Máy này có dùng được cảnh 3D không (chưa tính lựa chọn của người dùng). */
export function canUse3d() { return !reduced() && !small() && webglOk(); }
export function prefersOn() { try { return localStorage.getItem(PREF) !== "off"; } catch (error) { return true; } }
export function savePref(on) { try { localStorage.setItem(PREF, on ? "on" : "off"); } catch (error) { /* trình duyệt chặn lưu: bỏ qua */ } }

let threePromise = null;
const loadThree = () => { threePromise = threePromise || import(THREE_URL); return threePromise; };

const clamp01 = (v) => Math.max(0, Math.min(1, v));
const easeOut = (k) => 1 - Math.pow(1 - clamp01(k), 5);

/** Màu lấy từ biến CSS đang có hiệu lực (sáng hoặc tối), không viết màu cứng ở đây. */
function palette(host) {
  const cs = getComputedStyle(host);
  const get = (name, fallback) => cs.getPropertyValue(name).trim() || fallback;
  return {
    time: get("--viz-1", "#2a78d6"), plan: get("--viz-2", "#eb6834"), cost: get("--viz-3", "#1baf7a"),
    bad: get("--bad", "#dc3545"), line: get("--line", "#e4e8ef"), line2: get("--line-2", "#c4ccd8"), panel: get("--panel", "#ffffff"),
    dark: document.documentElement.dataset.theme === "dark",
  };
}

function disposeTree(root) {
  root.traverse((o) => {
    if (o.geometry) o.geometry.dispose();
    if (o.material) (Array.isArray(o.material) ? o.material : [o.material]).forEach((m) => m.dispose());
  });
}

/**
 * Nâng `rl` (khối thước phẳng) lên 3D. `model` = { top, items: [{ key, shape, value }] } do `rulerBlock` đưa ra; `hero` nhận chuyển động con trỏ.
 * Trả `{ destroy }`, hoặc null nếu không dựng được (khi đó thước phẳng vẫn nguyên).
 */
export async function enable3d(rl, model, hero) {
  if (!model || model.items.every((i) => i.value == null)) return null;
  let THREE;
  try { THREE = await loadThree(); } catch (error) { threePromise = null; return null; }
  if (!rl.isConnected || !canUse3d()) return null;

  const canvas = document.createElement("canvas");
  canvas.className = "rl-canvas";
  canvas.setAttribute("aria-hidden", "true");
  let renderer;
  try {
    renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, powerPreference: "low-power" });
  } catch (error) { return null; }
  renderer.setClearColor(0x000000, 0);
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  rl.append(canvas);
  rl.classList.add("rl-3d");

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(FOV, 1, 10, 4000);
  const rig = new THREE.Group();
  scene.add(rig);

  let W = 0, built = null, running = false, visible = true, destroyed = false, ready = false;
  let tx = 0, ty = 0;                                  // con trỏ chuẩn hoá -1..1
  const t0 = performance.now() / 1000;
  let last = t0;

  function size() {
    W = Math.max(320, Math.floor(rl.clientWidth));
    renderer.setSize(W, FIELD_H, false);
    camera.aspect = W / FIELD_H;
    camera.position.set(0, 0, (FIELD_H / 2) / Math.tan(THREE.MathUtils.degToRad(FOV / 2)));   // một đơn vị cảnh = một px ở mặt phẳng thước
    camera.lookAt(0, 0, 0);
    camera.updateProjectionMatrix();
  }

  function build() {
    if (built) { rig.remove(built.root); disposeTree(built.root); }
    const pal = palette(rl);
    const root = new THREE.Group();
    rig.add(root);
    const dark = pal.dark;
    scene.fog = new THREE.Fog(new THREE.Color(pal.panel), 400, 900);   // lưới xa mờ dần vào màu nền thẻ

    root.add(new THREE.HemisphereLight(0xffffff, new THREE.Color(dark ? "#223355" : "#aab4c4"), dark ? 1.5 : 1.7));
    const key = new THREE.DirectionalLight(0xffffff, dark ? 2.2 : 2.6); key.position.set(-120, 220, 260); root.add(key);
    const fill = new THREE.DirectionalLight(new THREE.Color("#2bc4ff"), dark ? 1.3 : 0.5); fill.position.set(160, 60, 200); root.add(fill);

    const pad = 14;
    const trackW = W - pad * 2;
    const top = model.top || rulerTop(model.items.map((i) => i.value));
    const xAt = (v) => (clamp01(v / top) - 0.5) * trackW;

    // thanh thước và cột mốc 25 %
    const track = new THREE.Mesh(new THREE.BoxGeometry(trackW, 10, 14), new THREE.MeshStandardMaterial({ color: new THREE.Color(pal.line), roughness: 0.8, metalness: 0 }));
    root.add(track);
    for (let v = 0; v <= top; v += 25) {
      const post = new THREE.Mesh(new THREE.BoxGeometry(2, 26, 2), new THREE.MeshStandardMaterial({ color: new THREE.Color(pal.line2), roughness: 0.7 }));
      post.position.set(xAt(v), 0, 0);
      root.add(post);
    }
    if (top > 100) {
      const ref = new THREE.Mesh(new THREE.BoxGeometry(1.5, 72, 1.5), new THREE.MeshStandardMaterial({ color: new THREE.Color(pal.line2) }));
      ref.position.set(xAt(100), 0, 0);
      root.add(ref);
    }

    // vùng tô giữa kế hoạch và thực tế
    const by = Object.fromEntries(model.items.map((i) => [i.key, i.value]));
    let gap = null;
    if (by.plan != null && by.cost != null && by.plan !== by.cost) {
      const x1 = xAt(Math.min(by.plan, by.cost)), x2 = xAt(Math.max(by.plan, by.cost));
      gap = new THREE.Mesh(new THREE.BoxGeometry(Math.max(2, x2 - x1), 32, 22),
        new THREE.MeshBasicMaterial({ color: new THREE.Color(by.cost > by.plan ? pal.bad : pal.cost), transparent: true, opacity: 0.24, depthWrite: false }));
      gap.position.set((x1 + x2) / 2, 0, 0);
      root.add(gap);
    }

    // ba mốc: vòng xuyến, thoi, khối vuông
    const mats = (hex) => new THREE.MeshStandardMaterial({ color: new THREE.Color(hex), roughness: 0.35, metalness: 0.15, emissive: new THREE.Color(hex), emissiveIntensity: dark ? 0.28 : 0.1 });
    const SHAPES = {
      ring: () => new THREE.Mesh(new THREE.TorusGeometry(10, 3.8, 18, 48), mats(pal.time)),
      diamond: () => new THREE.Mesh(new THREE.OctahedronGeometry(14), mats(pal.plan)),
      square: () => new THREE.Mesh(new THREE.BoxGeometry(21, 21, 21), mats(pal.cost)),
    };
    const marks = [];
    model.items.forEach((item, idx) => {
      if (item.value == null) return;
      const mesh = SHAPES[item.shape]();
      mesh.position.z = 18;
      root.add(mesh);
      const shade = new THREE.Mesh(new THREE.CircleGeometry(13, 32), new THREE.MeshBasicMaterial({ color: 0x000000, transparent: true, opacity: dark ? 0.35 : 0.16, depthWrite: false }));
      shade.rotation.x = -Math.PI / 2; shade.position.y = 5.2; shade.position.z = 18;
      root.add(shade);
      marks.push({ mesh, shade, x: xAt(item.value), key: item.key, phase: idx * 2.1 });
    });
    let halo = null;                                   // vòng sóng quanh chi phí thực tế
    const cost = marks.find((m) => m.key === "cost");
    if (cost) {
      halo = new THREE.Mesh(new THREE.RingGeometry(18, 20, 56), new THREE.MeshBasicMaterial({ color: new THREE.Color(pal.cost), transparent: true, opacity: 0.5, side: THREE.DoubleSide, depthWrite: false }));
      halo.position.z = 18;
      root.add(halo);
    }

    // lưới sàn trôi về phía người xem
    const cell = 46, gw = W / 2 + 220, zFar = 620, zNear = 140, floorY = -74;
    const pts = [];
    for (let z = -zFar; z <= zNear; z += cell) pts.push(-gw, floorY, z, gw, floorY, z);
    for (let x = -gw; x <= gw; x += cell) pts.push(x, floorY, -zFar, x, floorY, zNear);
    const gridGeo = new THREE.BufferGeometry();
    gridGeo.setAttribute("position", new THREE.Float32BufferAttribute(pts, 3));
    const grid = new THREE.LineSegments(gridGeo, new THREE.LineBasicMaterial({ color: new THREE.Color(dark ? "#2bc4ff" : pal.time), transparent: true, opacity: dark ? 0.32 : 0.3 }));
    root.add(grid);

    // hạt sáng trôi lên chậm
    const N = 64, pos = new Float32Array(N * 3), speed = new Float32Array(N);
    for (let i = 0; i < N; i++) {
      pos[i * 3] = (Math.random() - 0.5) * W; pos[i * 3 + 1] = -50 + Math.random() * 140; pos[i * 3 + 2] = -60 + Math.random() * 180;
      speed[i] = 6 + Math.random() * 10;
    }
    const pGeo = new THREE.BufferGeometry();
    pGeo.setAttribute("position", new THREE.BufferAttribute(pos, 3));
    const dots = new THREE.Points(pGeo, new THREE.PointsMaterial({ color: new THREE.Color(dark ? "#a9e3ff" : pal.time), size: 3.2, transparent: true, opacity: dark ? 0.7 : 0.45, depthWrite: false }));
    root.add(dots);

    built = { root, marks, halo, gap, grid, dots, pos, speed, cell };
    renderer.render(scene, camera);
  }

  function frame(now) {
    if (destroyed) return;
    if (!canvas.isConnected) { destroy(); return; }    // hero đã bị thay khi đổi trang
    const t = now / 1000;
    const dt = Math.min(0.05, t - last);
    last = t;
    const b = built;
    const enter = easeOut((t - t0) / 1.0);

    rig.rotation.y += ((tx * 0.16 + Math.sin(t * 0.35) * 0.05) - rig.rotation.y) * 0.06;
    rig.rotation.x += ((-ty * 0.1 + 0.3 + Math.sin(t * 0.27) * 0.03) - rig.rotation.x) * 0.06;

    for (const m of b.marks) {
      m.mesh.position.x = m.x * enter;
      m.mesh.position.y = 12 + Math.sin(t * 1.25 + m.phase) * 5;
      m.shade.position.x = m.mesh.position.x;
      m.shade.scale.setScalar(1 - (m.mesh.position.y - 12) / 40);
      if (m.key === "time") { m.mesh.rotation.y = t * 0.9; m.mesh.rotation.x = 0.5 + Math.sin(t * 0.7) * 0.2; }
      else if (m.key === "plan") { m.mesh.rotation.y = t * 0.8; m.mesh.rotation.z = Math.sin(t * 0.6) * 0.2; }
      else { m.mesh.rotation.y = t * 0.6; m.mesh.rotation.x = t * 0.4; }
    }
    if (b.halo) {                                      // vòng sóng: 2,4 giây một nhịp
      const k = (t % 2.4) / 2.4;
      const cost = b.marks.find((m) => m.key === "cost");
      b.halo.position.x = cost.mesh.position.x; b.halo.position.y = cost.mesh.position.y;
      b.halo.scale.setScalar(1 + k * 1.6);
      b.halo.material.opacity = 0.5 * (1 - k) * enter;
    }
    if (b.gap) b.gap.material.opacity = (0.2 + 0.1 * Math.sin(t * 1.6)) * enter;
    b.grid.position.z = (t * 20) % b.cell;
    const p = b.pos;
    for (let i = 0; i < p.length / 3; i++) { p[i * 3 + 1] += b.speed[i] * dt; if (p[i * 3 + 1] > 90) p[i * 3 + 1] = -50; }
    b.dots.geometry.attributes.position.needsUpdate = true;

    renderer.render(scene, camera);
    if (!ready) { ready = true; canvas.classList.add("is-ready"); }
  }

  function setRun() {
    const should = visible && !document.hidden && !destroyed;
    if (should && !running) { running = true; last = performance.now() / 1000; renderer.setAnimationLoop(frame); }
    else if (!should && running) { running = false; renderer.setAnimationLoop(null); }
  }

  const onMove = (e) => {
    const r = hero.getBoundingClientRect();
    tx = ((e.clientX - r.left) / r.width) * 2 - 1;
    ty = ((e.clientY - r.top) / r.height) * 2 - 1;
  };
  const onLeave = () => { tx = 0; ty = 0; };
  hero.addEventListener("pointermove", onMove);
  hero.addEventListener("pointerleave", onLeave);
  document.addEventListener("visibilitychange", setRun);
  const io = new IntersectionObserver(([entry]) => { visible = entry.isIntersecting; setRun(); });
  io.observe(canvas);
  let rebuild = 0;
  const ro = new ResizeObserver(() => {
    const w = Math.floor(rl.clientWidth);
    if (destroyed || Math.abs(w - W) < 4) return;
    window.clearTimeout(rebuild);
    rebuild = window.setTimeout(() => { if (!destroyed) { size(); build(); } }, 120);
  });
  ro.observe(rl);
  const mo = new MutationObserver(() => { if (!destroyed) build(); });   // đổi sáng/tối: lấy lại màu
  mo.observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });

  function destroy() {
    if (destroyed) return;
    destroyed = true;
    renderer.setAnimationLoop(null);
    window.clearTimeout(rebuild);
    hero.removeEventListener("pointermove", onMove);
    hero.removeEventListener("pointerleave", onLeave);
    document.removeEventListener("visibilitychange", setRun);
    io.disconnect(); ro.disconnect(); mo.disconnect();
    if (built) { rig.remove(built.root); disposeTree(built.root); }
    renderer.dispose();
    renderer.forceContextLoss();
    canvas.remove();
    rl.classList.remove("rl-3d");
  }

  size();
  build();
  setRun();
  return { destroy };
}
