/* The anchal slider: the close-ups joined into one long cloth that drifts past and waves.
   Scrolling the page or pulling the cloth is the wind. Without motion it stays a plain row of pictures. */
const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
const DRIFT = 34, SLICE = 2, clamp = (v, a, b) => Math.max(a, Math.min(b, v));

export async function cloth(root) {
  const links = $$('.sn-strip a', root), canvas = $('.sn-cloth', root), cap = $('.sn-cap', root), ctx = canvas.getContext('2d', { alpha: true });
  const pics = await Promise.all(links.map((a) => { const i = new Image(); i.src = $('img', a).src; return i.decode().then(() => i, () => null); }));
  const items = links.map((a, i) => ({ a, img: pics[i], name: $('span', a).textContent, price: a.dataset.price })).filter((x) => x.img);
  if (items.length < 3) return;
  root.classList.add('sn-waving');

  let W, H, P, pad, total, dpr, x = 0, v = 0, gust = 0, goal = null, hold = 0, paused = false, shown = -1, open = 0, live = false, last = 0, t = 0, raf = 0;
  const mouse = { x: -1e4, y: 0, on: 0 };
  const size = () => {
    const mid = P ? (x + W / 2) / P : 0.5;
    W = canvas.clientWidth; const h = canvas.clientHeight; dpr = Math.min(devicePixelRatio || 1, 2);
    canvas.width = W * dpr; canvas.height = h * dpr;
    pad = Math.min(46, h * 0.08); H = h - pad * 2; P = H * 0.72; total = P * items.length;
    x = mid * P - W / 2;
    if (!live) draw();
  };
  const mod = (n, m) => ((n % m) + m) % m;
  const at = (px) => Math.floor(mod(x + px, total) / P);
  const wave = (px, amp) => Math.sin(px * 0.0062 - t * 1.25) * amp + Math.sin(px * 0.0137 - t * 2.1 + 1.3) * amp * 0.38;

  function draw() {
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, W, H + pad * 2);
    const amp = clamp(9 + Math.abs(v) * 0.012 + gust, 9, pad * 0.72), edge = W * open;
    for (let px = 0; px < edge; px += SLICE) {
      const pos = mod(x + px, total), it = items[Math.floor(pos / P)], u = (pos % P) / P, w = Math.min(SLICE + 0.6, W - px);
      const y0 = wave(px, amp), near = Math.exp(-(((px - mouse.x) / 110) ** 2)) * mouse.on, y = pad + y0 - near * 9;
      // the cloth leaves the frame a little taller on a crest than in a fold
      const lift = (wave(px + 60, amp) - y0) / amp, h = H * (1 + lift * 0.012);
      const img = it.img, iw = img.naturalWidth, ih = img.naturalHeight, sw = iw * 0.9, sh = ih * 0.8;
      ctx.drawImage(img, u * sw, ih - sh, Math.max(1, (SLICE / P) * sw), sh, px, y, w, h);
      const s = lift * 0.8 + near * 0.12;
      ctx.fillStyle = s > 0 ? `rgba(255,255,255,${Math.min(0.24, s * 0.5)})` : `rgba(26,6,12,${Math.min(0.42, -s)})`;
      ctx.fillRect(px, y, w, h);
      const seam = Math.min(u, 1 - u) * P; // two sarees meet in a soft fold
      if (seam < 16) { ctx.fillStyle = `rgba(26,6,12,${0.5 * (1 - seam / 16) ** 2})`; ctx.fillRect(px, y, w, h); }
    }
    const mid = at(W / 2);
    if (mid !== shown) name(mid);
  }
  let swap;
  function name(i) {
    shown = i; cap.classList.add('out'); clearTimeout(swap);
    swap = setTimeout(() => { const it = items[i]; cap.href = it.a.href; $('b', cap).textContent = it.name; $('em', cap).textContent = it.price; cap.classList.remove('out'); }, 180);
  }
  function frame(now) {
    const dt = Math.min(0.05, (now - last) / 1000 || 0); last = now;
    t += dt * (1 + gust * 0.03); open += (1 - open) * (1 - Math.exp(-dt * 2.6)); if (open > 0.999) open = 1;
    gust *= Math.exp(-dt * 1.8); hold = Math.max(0, hold - dt);
    if (!drag) {
      if (goal !== null) { const d = goal - x; x += d * (1 - Math.exp(-dt * 5)); v = d * 2; if (Math.abs(d) < 0.5) { x = goal; goal = null; } }
      else { const want = paused || hold ? 0 : DRIFT; v += (want - v) * (1 - Math.exp(-dt * 2.2)); x += v * dt; }
    }
    draw();
    raf = live ? requestAnimationFrame(frame) : 0;
  }
  const centre = (i) => { const c = x + W / 2, target = (i + 0.5) * P, turns = Math.round((c - target) / total); goal = target + turns * total - W / 2; hold = 5; };
  const step = (n) => centre(Math.floor(((goal ?? x) + W / 2) / P) + n);

  /* pull it, or press to open the saree under the finger */
  let drag = null;
  canvas.addEventListener('pointerdown', (e) => { if (e.button) return; drag = { x: e.clientX, from: x, moved: 0, lastX: e.clientX, at: performance.now() }; goal = null; });
  addEventListener('pointermove', (e) => {
    if (!drag) return;
    const now = performance.now(), dx = e.clientX - drag.lastX;
    drag.moved = Math.max(drag.moved, Math.abs(e.clientX - drag.x));
    if (drag.moved > 6 && !drag.held) { drag.held = true; canvas.setPointerCapture?.(e.pointerId); canvas.classList.add('held'); }
    x = drag.from - (e.clientX - drag.x);
    v = v * 0.6 + (-dx / Math.max(8, now - drag.at)) * 1000 * 0.4; drag.lastX = e.clientX; drag.at = now;
  });
  const drop = (e) => { if (!drag) return; const d = drag; drag = null; canvas.classList.remove('held'); if (e.type === 'pointerup' && d.moved <= 6) { const r = canvas.getBoundingClientRect(); location.href = items[at(e.clientX - r.left)].a.href; } else { v = clamp(v, -2600, 2600); hold = 0.8; } };
  addEventListener('pointerup', drop); addEventListener('pointercancel', drop);
  canvas.addEventListener('pointermove', (e) => { if (e.pointerType !== 'mouse') return; mouse.x = e.clientX - canvas.getBoundingClientRect().left; mouse.on = 1; if (!drag) hold = Math.max(hold, 0.4); });
  canvas.addEventListener('pointerleave', () => { mouse.on = 0; });
  canvas.addEventListener('wheel', (e) => { if (Math.abs(e.deltaX) > Math.abs(e.deltaY)) { e.preventDefault(); goal = null; x += e.deltaX; v = e.deltaX * 12; } }, { passive: false });
  let sy = scrollY; addEventListener('scroll', () => { gust = Math.min(26, gust + Math.abs(scrollY - sy) * 0.035); sy = scrollY; }, { passive: true });

  const stop = $('.sn-stop', root);
  stop.addEventListener('click', () => { paused = !paused; stop.setAttribute('aria-pressed', paused); });
  $('.sn-prev', root).addEventListener('click', () => step(-1)); $('.sn-next', root).addEventListener('click', () => step(1));
  items.forEach((it, i) => it.a.addEventListener('focus', () => centre(i))); // the links stay reachable by keyboard

  new ResizeObserver(size).observe(canvas); size(); x = P * 0.5 - W / 2;
  new IntersectionObserver(([e]) => { const was = live; live = e.isIntersecting; if (live && !was) { last = performance.now(); if (!raf) raf = requestAnimationFrame(frame); } }, { threshold: 0.08 }).observe(canvas);
}
