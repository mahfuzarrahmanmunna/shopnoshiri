import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';

const RUN = 1.9, RISE = 1.05, N = 15, DEPTH = 4.4;
const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
const ease = (t) => t * t * (3 - 2 * t);

export function canRender() {
  try { return !!document.createElement('canvas').getContext('webgl2'); } catch { return false; }
}

function makeRenderer(canvas) {
  const r = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, powerPreference: 'high-performance' });
  r.setPixelRatio(Math.min(devicePixelRatio, 1.75));
  r.shadowMap.enabled = true;
  r.shadowMap.type = THREE.PCFSoftShadowMap;
  return r;
}

const loader = new GLTFLoader();
function prepare(root) {
  root.traverse((o) => { if (o.isMesh) { o.castShadow = o.receiveShadow = true; if (o.material.metalness > 0.5) o.userData.metal = true; } });
  return root;
}
/** Product without a 3D file: its picture, standing on the step like a framed print. */
async function card(img) {
  const tex = await new THREE.TextureLoader().loadAsync(img);
  tex.colorSpace = THREE.SRGBColorSpace;
  const g = new THREE.Group(), ar = tex.image.height / tex.image.width || 1.25;
  const m = new THREE.Mesh(new THREE.BoxGeometry(1.6, 1.6 * ar, 0.08), [0, 0, 0, 0, 1, 0].map((f) => (f ? new THREE.MeshBasicMaterial({ map: tex }) : new THREE.MeshStandardMaterial({ color: '#fff' }))));
  m.position.y = 0.8 * ar; m.castShadow = true; g.add(m);
  return g;
}

/* ------------------------------------------------------------------ the staircase */
function viaduct(n, color, arches = true) {
  const s = new THREE.Shape(), bottom = -46;
  s.moveTo(-40, bottom); s.lineTo(-40, 0); s.lineTo(0, 0);
  for (let i = 0; i < n; i++) { s.lineTo(i * RUN, (i + 1) * RISE); s.lineTo((i + 1) * RUN, (i + 1) * RISE); }
  s.lineTo(n * RUN + 34, n * RISE); s.lineTo(n * RUN + 34, bottom); s.closePath();
  if (arches) for (let k = -4; k < n / 2 + 4; k++) {
    const x = (2 * k + 1) * RUN, half = RUN * 0.64, top = clamp(2 * k, 0, n) * RISE - 1.15 - half, h = new THREE.Path();
    h.moveTo(x - half, bottom + 1); h.lineTo(x - half, top); h.absarc(x, top, half, Math.PI, 0, true); h.lineTo(x + half, bottom + 1); h.closePath();
    s.holes.push(h);
  }
  const g = new THREE.ExtrudeGeometry(s, { depth: DEPTH, bevelEnabled: false, curveSegments: 28 });
  g.translate(0, 0, -DEPTH / 2);
  const m = new THREE.Mesh(g, new THREE.MeshStandardMaterial({ color, roughness: 1, envMapIntensity: 0.15 }));
  m.castShadow = m.receiveShadow = true;
  return m;
}

function cloud(seed) {
  const g = new THREE.Group(), mat = new THREE.MeshStandardMaterial({ color: '#fff', roughness: 1, envMapIntensity: 0.6 });
  const geo = new THREE.SphereGeometry(1, 28, 20);
  [[0, 0, 1.3], [1.3, -0.25, 1], [-1.35, -0.3, 0.95], [0.5, 0.6, 0.9], [2.2, -0.5, 0.6], [-2.1, -0.55, 0.55]].forEach(([x, y, r], i) => {
    const m = new THREE.Mesh(geo, mat); m.position.set(x, y, Math.sin(seed + i) * 0.4); m.scale.set(r, r * 0.78, r * 0.8); g.add(m);
  });
  return g;
}

const SKY = [ // [progress, top, bottom, sunColour, sun, ambient]
  [0.0, '#A9CBFA', '#E4EEFD', '#FFF3DC', 2.15, 1.0],
  [0.3, '#8FBDF8', '#FFE3A6', '#FFE6B8', 2.2, 0.95],
  [0.58, '#B9A6F2', '#FFB7A8', '#FFC79A', 1.9, 0.8],
  [0.8, '#2B2F96', '#E07AA0', '#FF9E9E', 1.1, 0.62],
  [1.0, '#141854', '#3B3AA8', '#9FA8FF', 0.8, 0.5],
];
const cA = new THREE.Color(), cB = new THREE.Color();
function sky(p) {
  let i = SKY.findIndex((s) => s[0] >= p); i = Math.max(1, i < 0 ? SKY.length - 1 : i);
  const a = SKY[i - 1], b = SKY[i], t = clamp((p - a[0]) / (b[0] - a[0]));
  const mix = (k) => cA.set(a[k]).lerp(cB.set(b[k]), t).clone();
  return { top: mix(1), bottom: mix(2), sun: mix(3), k: a[4] + (b[4] - a[4]) * t, amb: a[5] + (b[5] - a[5]) * t };
}

export async function climb({ stage, canvas, items, onStop, onTint }) {
  const renderer = makeRenderer(canvas), scene = new THREE.Scene();
  renderer.shadowMap.needsUpdate = true;
  const pm = new THREE.PMREMGenerator(renderer); const env = pm.fromScene(new RoomEnvironment(), 0.04).texture; scene.environment = env; scene.environmentIntensity = 0.1;
  const cam = new THREE.PerspectiveCamera(26, 1, 0.1, 220);

  scene.add(viaduct(N, '#F2674B'));
  const far = viaduct(N, '#C3AEF5'); far.scale.set(-1, 1, 1); far.material.side = THREE.DoubleSide; far.position.set(38, -17, -20); scene.add(far);
  const far2 = viaduct(N, '#FFC02E'); far2.position.set(8, -17, -36); scene.add(far2);

  const clouds = [[-13, -1, -12, 0.9], [12, 10, -15, 1.1], [17, 4, 5.5, 0.6], [21, 19, -13, 1.2], [33, 14, -24, 1.5], [4, -4, 5, 0.8]].map(([x, y, z, s], i) => {
    const c = cloud(i); c.position.set(x, y, z); c.scale.setScalar(s); c.userData.x = x; scene.add(c); return c;
  });
  const moon = new THREE.Mesh(new THREE.CircleGeometry(4.6, 64), new THREE.MeshBasicMaterial({ color: '#FFF1C9', transparent: true })); moon.position.set(52, 33, -60); scene.add(moon);
  const starG = new THREE.BufferGeometry(); starG.setAttribute('position', new THREE.Float32BufferAttribute(Array.from({ length: 900 }, (_, i) => (i % 3 === 0 ? Math.random() * 150 - 40 : i % 3 === 1 ? Math.random() * 75 - 8 : -72)), 3));
  const stars = new THREE.Points(starG, new THREE.PointsMaterial({ color: '#fff', size: 2.2, sizeAttenuation: false, transparent: true, opacity: 0 })); scene.add(stars);

  // the door at the top
  const DX = N * RUN + 5.5, DY = N * RISE, half = 1.25, rise = 2.3;
  const wall = new THREE.Shape(); wall.moveTo(-DEPTH / 2, 0); wall.lineTo(-DEPTH / 2, 4.2); wall.absarc(0, 4.2, DEPTH / 2, Math.PI, 0, true); wall.lineTo(DEPTH / 2, 0); wall.closePath();
  const hole = new THREE.Path(); hole.moveTo(-half, 0.01); hole.lineTo(-half, rise); hole.absarc(0, rise, half, Math.PI, 0, true); hole.lineTo(half, 0.01); hole.closePath(); wall.holes.push(hole);
  const dg = new THREE.ExtrudeGeometry(wall, { depth: 0.9, bevelEnabled: false, curveSegments: 40 });
  const door = new THREE.Mesh(dg, new THREE.MeshStandardMaterial({ color: '#F2674B', roughness: 1, envMapIntensity: 0.15 })); door.rotation.y = -Math.PI / 2; door.position.set(DX + 0.9, DY, 0); door.castShadow = door.receiveShadow = true; scene.add(door);
  const gs = new THREE.Shape(); gs.moveTo(-half, 0); gs.lineTo(-half, rise); gs.absarc(0, rise, half, Math.PI, 0, true); gs.lineTo(half, 0); gs.closePath();
  const glow = new THREE.Mesh(new THREE.ShapeGeometry(gs, 40), new THREE.MeshBasicMaterial({ color: '#FFC02E' })); glow.rotation.y = -Math.PI / 2; glow.scale.setScalar(1.07); glow.position.set(DX + 0.12, DY - 0.01, 0); scene.add(glow);
  const spill = new THREE.PointLight('#FFB52E', 0, 16, 1.4); spill.position.set(DX - 1.2, DY + 1.8, 0); scene.add(spill);

  const hemi = new THREE.HemisphereLight('#ffffff', '#ffb9a6', 1); scene.add(hemi);
  const sun = new THREE.DirectionalLight('#fff', 2.5); sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048); sun.shadow.normalBias = 0.04; sun.shadow.bias = -0.0004;
  Object.assign(sun.shadow.camera, { left: -15, right: 15, top: 15, bottom: -15, near: 1, far: 60 }); scene.add(sun, sun.target);

  const K = items.length, stops = items.map((it, k) => 2 + Math.round((k * (N - 4)) / Math.max(1, K - 1)));
  const props = items.map((it, k) => {
    const g = new THREE.Group(), i = stops[k];
    g.position.set((i + 0.5) * RUN, (i + 1) * RISE, 0.75); g.userData = { hop: 0, on: false, spin: 0 }; g.scale.setScalar(0.72); scene.add(g);
    (it.model ? loader.loadAsync(it.model).then((x) => prepare(x.scene)).catch(() => card(it.img)) : card(it.img)).then((o) => { o.traverse((m) => { if (m.userData.metal) { m.material.envMap = env; m.material.envMapIntensity = 1.1; } }); g.add(o); }).catch(() => {});
    return g;
  });

  const pos = new THREE.Vector3(), look = new THREE.Vector3(), p2 = new THREE.Vector3(), l2 = new THREE.Vector3();
  let W = 1, H = 1, progress = 0, shown = 0, active = -1, mx = 0, my = 0, smx = 0, smy = 0;
  function size() { W = stage.clientWidth; H = stage.clientHeight; renderer.setSize(W, H, false); cam.aspect = W / H; cam.updateProjectionMatrix(); }
  new ResizeObserver(size).observe(stage); size();
  addEventListener('pointermove', (e) => { mx = e.clientX / innerWidth - 0.5; my = e.clientY / innerHeight - 0.5; }, { passive: true });

  const END = 0.84, first = 0.1;
  const stopAt = (k) => first + (END - first) * (k + 0.5) / K;       // where in the scroll each product is centred
  function stepAt(p) {                                              // piecewise: linger on each product
    const pts = [[0, -0.6], ...stops.map((s, k) => [stopAt(k), s]), [END + 0.04, N + 1]];
    for (let i = 1; i < pts.length; i++) if (p <= pts[i][0]) { const [a, va] = pts[i - 1], [b, vb] = pts[i]; return va + (vb - va) * ease((p - a) / (b - a)); }
    return N + 1;
  }
  const clock = new THREE.Clock();
  function frame(now) {
    const dt = Math.min(clock.getDelta(), 0.05), t = clock.elapsedTime;
    shown += (progress - shown) * (1 - Math.exp(-dt * 9)); if (Math.abs(progress - shown) < 0.0002) shown = progress;
    smx += (mx - smx) * 0.05; smy += (my - smy) * 0.05;
    const s = stepAt(shown), tall = W / H < 0.8, intro = 1 - ease(clamp(shown / first));
    // look at the current step; on the opening shot the stairs sit low and right
    const x = (s + 0.5) * RUN, y = Math.min(s + 1, N) * RISE;
    const dist = tall ? 24 : 19.5;
    look.set(x + (tall ? 0.1 : 1.6) - intro * (tall ? -3 : 0.2), y + (tall ? -0.6 : 0.75) + intro * (tall ? 3.8 : 3.1), 0);
    pos.set(look.x - 0.36 * dist + smx * 1.6, look.y + 0.3 * dist - intro * 3.4 - smy, 0.88 * dist + intro * 5);
    const d = ease(clamp((shown - END - 0.03) / (1 - END - 0.03)));
    if (d > 0) { // turn to face the door and walk in
      const near = DX - 11 + d * 10.6; p2.set(near, DY + 1.9 + (1 - d) * 1.4, (1 - d) * 5); l2.set(DX + 1, DY + 1.75, 0);
      const q = ease(clamp(d * 1.7)); pos.lerp(p2, q); look.lerp(l2, q);
    }
    cam.position.copy(pos); cam.lookAt(look);

    const c = sky(shown); hemi.intensity = c.amb * 1.5; hemi.color.copy(c.top).lerp(cA.set('#fff'), 0.55); sun.color.copy(c.sun); sun.intensity = c.k; 
    sun.target.position.set(x + 1, y, 0); sun.position.set(x - 9, y + 15, 12);
    onTint(`linear-gradient(#${c.top.getHexString()},#${c.bottom.getHexString()})`, shown);
    stars.material.opacity = clamp((shown - 0.68) * 5); moon.material.opacity = 0.35 + 0.65 * clamp((shown - 0.5) * 3); spill.intensity = 26 * clamp((shown - 0.6) * 3);
    clouds.forEach((k, i) => { k.position.x = k.userData.x + Math.sin(t * 0.12 + i * 2) * 1.2; k.children[0].material.emissive.set('#000'); });

    let best = -1; if (shown > first * 0.75 && shown < END + 0.02) best = clamp(Math.floor((shown - first) / (END - first) * K), 0, K - 1);
    if (best !== active) { active = best; props.forEach((g, k) => { if (k === best) g.userData.hop = 1; }); }
    props.forEach((g, k) => {
      const u = g.userData; u.hop = Math.max(0, u.hop - dt * 1.7); const j = 1 - u.hop;
      g.position.y = (stops[k] + 1) * RISE + (u.hop ? Math.sin(j * Math.PI) * 0.55 * u.hop : 0);
      u.v = (u.v || 0) + ((k === active ? 0.7 : 0.08) - (u.v || 0)) * 0.05; g.rotation.y += dt * u.v;
      const sq = u.hop ? 1 + Math.sin(j * Math.PI * 4) * 0.08 * u.hop : 1; g.scale.set(0.72 / sq, 0.72 * sq, 0.72 / sq);
    });
    if (active >= 0) { p2.copy(props[active].position); p2.y += 0.9; p2.project(cam); onStop(active, (p2.x * 0.5 + 0.5) * W, (-p2.y * 0.5 + 0.5) * H, W, H); } else onStop(-1);
    renderer.render(scene, cam);
  }
  return {
    set: (p, now) => { progress = p; if (now) shown = p; },
    play: () => { clock.getDelta(); renderer.setAnimationLoop(frame); },
    pause: () => renderer.setAnimationLoop(null),
  };
}

/* ------------------------------------------------------------------ product viewer */
export async function viewer(el, url) {
  const canvas = document.createElement('canvas'); el.append(canvas);
  const r = makeRenderer(canvas), scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(24, 1, 0.1, 60);
  scene.environment = new THREE.PMREMGenerator(r).fromScene(new RoomEnvironment(), 0.04).texture; scene.environmentIntensity = 0.25;
  const model = prepare((await loader.loadAsync(url)).scene); scene.add(model);
  const box = new THREE.Box3().setFromObject(model), h = box.max.y - box.min.y, c = box.getCenter(new THREE.Vector3());
  const floor = new THREE.Mesh(new THREE.CircleGeometry(8, 48), new THREE.ShadowMaterial({ opacity: 0.22 })); floor.rotation.x = -Math.PI / 2; floor.receiveShadow = true; floor.position.y = box.min.y; scene.add(floor);
  const sun = new THREE.DirectionalLight('#FFF3DC', 2.6); sun.position.set(-4, 6, 5); sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048); sun.shadow.normalBias = 0.03; Object.assign(sun.shadow.camera, { left: -3, right: 3, top: 3, bottom: -3 }); scene.add(sun, new THREE.HemisphereLight('#fff', '#ddd', 0.8));
  cam.position.set(0, c.y + h * 0.55 + 0.6, 7.4);
  const o = new OrbitControls(cam, canvas); Object.assign(o, { enableZoom: false, enablePan: false, enableDamping: true, autoRotate: !matchMedia('(prefers-reduced-motion: reduce)').matches, autoRotateSpeed: 2.2, minPolarAngle: 0.5, maxPolarAngle: 1.5 }); o.target.copy(c); canvas.style.touchAction = 'pan-y';
  const size = () => { const w = el.clientWidth, k = el.clientHeight; if (!w || !k) return; r.setSize(w, k, false); cam.aspect = w / k; cam.updateProjectionMatrix(); };
  new ResizeObserver(size).observe(el); size();
  r.setAnimationLoop(() => { o.update(); r.render(scene, cam); });
  return () => { r.setAnimationLoop(null); o.dispose(); r.dispose(); r.forceContextLoss(); canvas.remove(); };
}
