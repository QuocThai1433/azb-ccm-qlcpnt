// Cảnh 3D NỀN phía sau hero Trang chủ (03/12/2026, Three.js). Lão đại thấy thước 3D khó đọc (mốc chồng nhau, người dùng không xem được số),
// nên thước đã trả về dạng phẳng; 3D chỉ còn là lớp trang trí phía sau, KHÔNG mang số liệu: lưới sàn trôi về phía người xem, vài khối hình
// (vòng xuyến, bát diện, khối vuông, hai mặt nhiều cạnh) mờ, lơ lửng và xoay chậm bằng ba màu dãy số, hạt sáng bay lên, cảnh nghiêng nhẹ theo con trỏ.
// Canvas nằm dưới nội dung (`z-index: 0`), không bắt chuột, độ đậm thấp để chữ vẫn đọc rõ.
//
// Thư viện: thư mục vendor/three của giao diện (xem NGUON.txt ở đó), chỉ tải khi hero hiện ra, không gọi internet.
// Không dùng khi: máy bật "giảm chuyển động", màn hẹp (≤ 768px), không có WebGL, hoặc người dùng bấm "Tắt 3D".
// Tiết kiệm: vòng lặp tự dừng khi hero ra khỏi màn hình hoặc tab bị ẩn; huỷ sạch (geometry, material, renderer, ngữ cảnh WebGL) khi hero rời khỏi trang.

const THREE_URL = "/static/vendor/three/three.module.js";
const PREF = "ccm.home3d";
const FOV = 38;
const CAM_Z = 560;

const reduced = () => window.matchMedia("(prefers-reduced-motion: reduce)").matches;
const small = () => window.matchMedia("(max-width: 768px)").matches;

let webgl = null;
function webglOk() {
  if (webgl === null) {
    try { const c = document.createElement("canvas"); webgl = !!(c.getContext("webgl2") || c.getContext("webgl")); } catch (error) { webgl = false; }
  }
  return webgl;
}

/** Máy này có dùng được nền 3D không (chưa tính lựa chọn của người dùng). */
export function canUse3d() { return !reduced() && !small() && webglOk(); }
export function prefersOn() { try { return localStorage.getItem(PREF) !== "off"; } catch (error) { return true; } }
export function savePref(on) { try { localStorage.setItem(PREF, on ? "on" : "off"); } catch (error) { /* trình duyệt chặn lưu: bỏ qua */ } }

let threePromise = null;
const loadThree = () => { threePromise = threePromise || import(THREE_URL); return threePromise; };

const easeOut = (k) => 1 - Math.pow(1 - Math.max(0, Math.min(1, k)), 4);

/** Màu lấy từ biến CSS đang có hiệu lực (sáng hoặc tối), không viết màu cứng ở đây. */
function palette(host) {
  const cs = getComputedStyle(host);
  const get = (name, fallback) => cs.getPropertyValue(name).trim() || fallback;
  return { time: get("--viz-1", "#2a78d6"), plan: get("--viz-2", "#eb6834"), cost: get("--viz-3", "#1baf7a"), panel: get("--panel", "#ffffff"), dark: document.documentElement.dataset.theme === "dark" };
}

function disposeTree(root) {
  root.traverse((o) => {
    if (o.geometry) o.geometry.dispose();
    if (o.material) (Array.isArray(o.material) ? o.material : [o.material]).forEach((m) => m.dispose());
  });
}

/** Dựng nền 3D phía sau `hero` (phần tử `position: relative`). Trả `{ destroy }`, hoặc null nếu không dựng được (khi đó hero vẫn đầy đủ, chỉ không có nền). */
export async function enable3d(hero) {
  let THREE;
  try { THREE = await loadThree(); } catch (error) { threePromise = null; return null; }
  if (!hero.isConnected || !canUse3d()) return null;

  const canvas = document.createElement("canvas");
  canvas.className = "hm-bg";
  canvas.setAttribute("aria-hidden", "true");
  let renderer;
  try {
    renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, powerPreference: "low-power" });
  } catch (error) { return null; }
  renderer.setClearColor(0x000000, 0);
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  hero.prepend(canvas);
  hero.classList.add("hm-has-bg");

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(FOV, 1, 10, 4000);
  const rig = new THREE.Group();
  scene.add(rig);

  let W = 0, H = 0, built = null, running = false, visible = true, destroyed = false, ready = false;
  let tx = 0, ty = 0;                                  // con trỏ chuẩn hoá -1..1
  const t0 = performance.now() / 1000;
  let last = t0;

  function size() {
    W = Math.max(320, Math.floor(hero.clientWidth));
    H = Math.max(200, Math.floor(hero.clientHeight));
    renderer.setSize(W, H, false);
    camera.aspect = W / H;
    camera.position.set(0, 40, CAM_Z);
    camera.lookAt(0, -10, 0);
    camera.updateProjectionMatrix();
  }

  function build() {
    if (built) { rig.remove(built.root); disposeTree(built.root); }
    const pal = palette(hero);
    const dark = pal.dark;
    const root = new THREE.Group();
    rig.add(root);
    scene.fog = new THREE.Fog(new THREE.Color(pal.panel), 520, 1150);   // lưới xa mờ dần vào màu nền thẻ

    root.add(new THREE.HemisphereLight(0xffffff, new THREE.Color(dark ? "#223355" : "#aab4c4"), dark ? 1.5 : 1.7));
    const key = new THREE.DirectionalLight(0xffffff, dark ? 2.2 : 2.4); key.position.set(-160, 260, 300); root.add(key);
    const fill = new THREE.DirectionalLight(new THREE.Color("#2bc4ff"), dark ? 1.3 : 0.5); fill.position.set(220, 80, 240); root.add(fill);

    const halfH = Math.tan(THREE.MathUtils.degToRad(FOV / 2)) * CAM_Z;
    const halfW = halfH * (W / H);

    // lưới sàn trôi về phía người xem
    const cell = 64, gw = halfW * 2.2, zFar = 1000, zNear = 260, floorY = -halfH * 0.92;
    const pts = [];
    for (let z = -zFar; z <= zNear; z += cell) pts.push(-gw, floorY, z, gw, floorY, z);
    for (let x = -gw; x <= gw; x += cell) pts.push(x, floorY, -zFar, x, floorY, zNear);
    const gridGeo = new THREE.BufferGeometry();
    gridGeo.setAttribute("position", new THREE.Float32BufferAttribute(pts, 3));
    const grid = new THREE.LineSegments(gridGeo, new THREE.LineBasicMaterial({ color: new THREE.Color(dark ? "#2bc4ff" : pal.time), transparent: true, opacity: dark ? 0.3 : 0.2 }));
    root.add(grid);

    // khối hình mờ lơ lửng, dồn về mép phải và hai góc dưới để không đè lên chữ
    const solid = (hex, opacity) => new THREE.MeshStandardMaterial({ color: new THREE.Color(hex), roughness: 0.4, metalness: 0.1, transparent: true, opacity, depthWrite: false, emissive: new THREE.Color(hex), emissiveIntensity: dark ? 0.25 : 0.08 });
    const wire = (hex, opacity) => new THREE.MeshBasicMaterial({ color: new THREE.Color(hex), wireframe: true, transparent: true, opacity });
    const op = dark ? 0.42 : 0.26;
    const SLOTS = [
      { geo: new THREE.TorusGeometry(18, 5.5, 16, 44), mat: solid(pal.time, op), fx: 0.93, fy: 0.55, z: -60, spin: 0.5 },
      { geo: new THREE.OctahedronGeometry(21), mat: solid(pal.plan, op), fx: 0.86, fy: -0.62, z: -20, spin: 0.7 },
      { geo: new THREE.BoxGeometry(24, 24, 24), mat: solid(pal.cost, op), fx: 0.97, fy: -0.1, z: -90, spin: 0.55 },
      { geo: new THREE.TorusGeometry(11, 3.6, 14, 36), mat: solid(pal.cost, op), fx: -0.95, fy: -0.78, z: -50, spin: 0.8 },
      { geo: new THREE.OctahedronGeometry(13), mat: solid(pal.time, op), fx: -0.74, fy: -0.9, z: -10, spin: 0.6 },
      { geo: new THREE.IcosahedronGeometry(20, 1), mat: wire(dark ? "#a9e3ff" : pal.time, dark ? 0.45 : 0.3), fx: 0.62, fy: 0.9, z: -200, spin: 0.35 },
    ];
    const shapes = SLOTS.map((s, i) => {
      const mesh = new THREE.Mesh(s.geo, s.mat);
      root.add(mesh);
      return { mesh, x: s.fx * halfW, y: s.fy * halfH, z: s.z, spin: s.spin, phase: i * 1.7 };
    });

    // hạt sáng trôi lên chậm
    const N = 90, pos = new Float32Array(N * 3), speed = new Float32Array(N);
    for (let i = 0; i < N; i++) {
      pos[i * 3] = (Math.random() - 0.5) * halfW * 2.2; pos[i * 3 + 1] = (Math.random() - 0.5) * halfH * 2; pos[i * 3 + 2] = -220 + Math.random() * 320;
      speed[i] = 8 + Math.random() * 14;
    }
    const pGeo = new THREE.BufferGeometry();
    pGeo.setAttribute("position", new THREE.BufferAttribute(pos, 3));
    const dots = new THREE.Points(pGeo, new THREE.PointsMaterial({ color: new THREE.Color(dark ? "#a9e3ff" : pal.time), size: 3.4, transparent: true, opacity: dark ? 0.6 : 0.4, depthWrite: false }));
    root.add(dots);

    built = { root, shapes, grid, dots, pos, speed, cell, halfH };
    renderer.render(scene, camera);
  }

  function frame(now) {
    if (destroyed) return;
    if (!canvas.isConnected) { destroy(); return; }    // hero đã bị thay khi đổi trang
    const t = now / 1000;
    const dt = Math.min(0.05, t - last);
    last = t;
    const b = built;
    const enter = easeOut((t - t0) / 1.2);

    rig.rotation.y += ((tx * 0.12 + Math.sin(t * 0.3) * 0.04) - rig.rotation.y) * 0.05;
    rig.rotation.x += ((-ty * 0.06 + Math.sin(t * 0.22) * 0.02) - rig.rotation.x) * 0.05;

    for (const s of b.shapes) {
      s.mesh.position.set(s.x + Math.sin(t * 0.4 + s.phase) * 10, (s.y + Math.sin(t * 0.9 + s.phase) * 12) * enter - b.halfH * (1 - enter), s.z);
      s.mesh.rotation.y = t * s.spin;
      s.mesh.rotation.x = t * s.spin * 0.6 + s.phase;
    }
    b.grid.position.z = (t * 26) % b.cell;
    const p = b.pos;
    for (let i = 0; i < p.length / 3; i++) { p[i * 3 + 1] += b.speed[i] * dt; if (p[i * 3 + 1] > b.halfH) p[i * 3 + 1] = -b.halfH; }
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
  io.observe(hero);
  let rebuild = 0;
  const ro = new ResizeObserver(() => {
    const w = Math.floor(hero.clientWidth), h = Math.floor(hero.clientHeight);
    if (destroyed || (Math.abs(w - W) < 4 && Math.abs(h - H) < 4)) return;
    window.clearTimeout(rebuild);
    rebuild = window.setTimeout(() => { if (!destroyed) { size(); build(); } }, 120);
  });
  ro.observe(hero);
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
    hero.classList.remove("hm-has-bg");
  }

  size();
  build();
  setRun();
  return { destroy };
}
