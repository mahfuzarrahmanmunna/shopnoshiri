import { gsap } from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import Lenis from 'lenis';
gsap.registerPlugin(ScrollTrigger);

const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
const root = document.documentElement, has = (c) => root.classList.contains(c);
const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
const framed = !has('sn-free'); // inside the Odoo website editor
const wide = matchMedia('(min-width: 900px)').matches;

/* ---------- smooth scroll */
let lenis;
if (!calm && !framed && has('sn-smooth') && matchMedia('(pointer: fine)').matches) {
  lenis = new Lenis({ lerp: 0.11, prevent: (n) => n.closest?.('.modal, .offcanvas, .dropdown-menu, textarea, select') });
  lenis.on('scroll', ScrollTrigger.update);
  gsap.ticker.add((t) => lenis.raf(t * 1000));
  gsap.ticker.lagSmoothing(0);
}
document.addEventListener('click', (e) => {
  const a = e.target.closest?.('.sn-home a[href^="#"]'); if (!a) return;
  const to = $(a.getAttribute('href')); if (!to) return;
  e.preventDefault();
  lenis ? lenis.scrollTo(to, { immediate: true, force: true }) : to.scrollIntoView();
  to.setAttribute('tabindex', '-1'); to.focus({ preventScroll: true });
});

/* ---------- header */
const head = $('.sn-head');
if (head) {
  let last = 0;
  const onScroll = () => { const y = scrollY; root.classList.toggle('sn-down', y > 160 && y > last); root.classList.toggle('sn-moved', y > 20); last = y; };
  addEventListener('scroll', onScroll, { passive: true }); onScroll();
  const find = $('.sn-find'), form = $('#sn-search'), burger = $('.sn-burger');
  const search = (on) => { form.hidden = !on; find.setAttribute('aria-expanded', on); if (on) $('input', form).focus(); };
  const menu = (on) => { root.classList.toggle('sn-open', on); burger.setAttribute('aria-expanded', on); burger.textContent = on ? 'Close' : 'Menu'; on ? lenis?.stop() : lenis?.start(); };
  find?.addEventListener('click', () => search(form.hidden));
  burger?.addEventListener('click', () => menu(!has('sn-open')));
  addEventListener('keydown', (e) => { if (e.key === 'Escape') { if (!form.hidden) { search(false); find.focus(); } if (has('sn-open')) { menu(false); burger.focus(); } } });
}

/* ---------- the staircase wipe between pages */
if (has('sn-wipe') && !calm && !framed) {
  const wipe = document.createElement('div'); wipe.className = 'sn-curtain'; wipe.innerHTML = '<i></i><i></i><i></i><i></i><i></i>'; wipe.setAttribute('aria-hidden', 'true');
  document.body.append(wipe);
  document.addEventListener('click', (e) => {
    const a = e.target.closest?.('a[href]');
    if (!a || e.defaultPrevented || e.button || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey || a.target || a.hasAttribute('download') || a.dataset.bsToggle) return;
    if (!a.closest('.sn-head, .sn-home, .sn-foot, .o_wsale_products_page, .sn-shop-head')) return;
    const u = new URL(a.href, location.href);
    if (u.origin !== location.origin || (u.pathname === location.pathname && u.hash) || /^\/(web|my|shop\/(cart|wishlist|compare))/.test(u.pathname)) return;
    e.preventDefault(); sessionStorage.snWipe = 1; root.classList.add('sn-leave');
    setTimeout(() => { location.href = u.href; }, 520);
  });
  addEventListener('pageshow', (e) => { if (e.persisted) root.classList.remove('sn-leave'); });
}

/* ---------- homepage climb */
const climbEl = $('.sn-climb');
if (climbEl) startClimb();
async function startClimb() {
  if (!has('sn-3d') || calm || framed) return;
  let mod; try { mod = await import('./scene.js'); } catch { /* handled below */ }
  if (!mod?.canRender()) { root.classList.add('sn-flat'); return; }
  const stage = $('.sn-stage', climbEl), items = JSON.parse($('.sn-data', climbEl).textContent), stops = $$('.sn-stops > li', climbEl), word = $$('.sn-hero-word > span[aria-hidden]', climbEl), intro = $('.sn-intro', climbEl), hint = $('.sn-hint', climbEl), flood = $('.sn-flood', climbEl);
  root.classList.add('sn-live');
  let cur = -2;
  const scene = await mod.climb({
    stage, canvas: $('.sn-canvas', climbEl), items,
    onTint: (bg, p) => {
      stage.style.background = bg;
      stage.style.setProperty('--ink', p > 0.66 ? '#fff' : '#1B2170');
      root.classList.toggle('sn-night', p > 0.66 && stage.getBoundingClientRect().bottom > 80);
      word.forEach((w, i) => { w.style.transform = `translateY(${(-p * (9 - i * 1.4)) * 60}vh)`; });
      const o = 1 - Math.min(1, p / 0.07); intro.style.opacity = o; intro.style.visibility = o < 0.02 ? 'hidden' : ''; hint.style.opacity = o;
      flood.style.opacity = Math.max(0, (p - 0.955) / 0.03);
    },
    onStop: (k, x, y, W, H) => {
      if (k !== cur) { stops.forEach((s, i) => { s.classList.toggle('on', i === k); s.inert = i !== k; }); cur = k; }
      if (k < 0) return;
      const el = stops[k], w = el.offsetWidth;
      if (wide) el.style.transform = `translate(${Math.min(W - w - 24, x + W * 0.09)}px, ${Math.max(100, Math.min(H - 220, y - 70))}px)`;
      else el.style.transform = '';
    },
  });
  const st = ScrollTrigger.create({ trigger: climbEl, start: 'top top', end: 'bottom bottom', onUpdate: (s) => scene.set(s.progress) });
  scene.set(st.progress, true);
  new IntersectionObserver(([e]) => { if (e.isIntersecting) scene.play(); else { scene.pause(); root.classList.remove('sn-night'); } }).observe(stage);
  gsap.from(word, { yPercent: 70, opacity: 0, duration: 1.1, ease: 'expo.out', stagger: 0.09, clearProps: 'opacity' });
  ScrollTrigger.refresh();
}

/* ---------- section motion */
if (!calm && !framed) {
  $$('.sn-home .sn-h, .sn-shop-head .sn-h').forEach((h) => {
    const words = h.textContent.trim().split(' ');
    h.innerHTML = words.map((w) => `<span class="sn-w"><span>${w.replace(/&/g, '&amp;').replace(/</g, '&lt;')}</span></span>`).join(' ');
    gsap.from($$('.sn-w > span', h), { yPercent: 115, duration: 0.9, ease: 'expo.out', stagger: 0.07, scrollTrigger: { trigger: h, start: 'top 88%' } });
  });
  if ($('.sn-flight')) gsap.from('.sn-step', { yPercent: 100, ease: 'none', stagger: 0.14, scrollTrigger: { trigger: '.sn-flight', start: 'top 92%', end: 'top 25%', scrub: 0.4 } });
  if (wide) {
    const cols = 4, cards = $$('.sn-cards > li');
    cards.forEach((c, i) => gsap.fromTo(c, { y: 0 }, { y: () => -(i % cols) * innerWidth * 0.035, ease: 'none', scrollTrigger: { trigger: '.sn-cards', start: 'top 95%', end: 'top 20%', scrub: 0.5 } }));
    $$('.sn-promise dl > div').forEach((c, i) => gsap.from(c, { y: 120 + i * 60, ease: 'none', scrollTrigger: { trigger: '.sn-promise', start: 'top bottom', end: 'center center', scrub: 0.5 } }));
  }
  if ($('.sn-foot-word')) gsap.from('.sn-foot-word > span', { yPercent: 100, ease: 'none', stagger: 0.12, scrollTrigger: { trigger: '.sn-foot-word', start: 'top bottom', end: 'bottom bottom', scrub: 0.4 } });
  addEventListener('load', () => ScrollTrigger.refresh());
  document.fonts?.ready.then(() => ScrollTrigger.refresh());
}

/* ---------- product page: colour the stage from the picture, and turn it in 3D */
const gallery = $('.o_wsale_product_images');
if (gallery) {
  const img = $('img', gallery);
  const tint = () => { try { const c = document.createElement('canvas'); c.width = c.height = 1; const x = c.getContext('2d'); x.drawImage(img, 4, 4, 8, 8, 0, 0, 1, 1); const [r, g, b] = x.getImageData(0, 0, 1, 1).data; gallery.style.setProperty('--tint', `rgb(${r},${g},${b})`); } catch { /* picture stays on the default colour */ } };
  if (img) img.complete && img.naturalWidth ? tint() : img.addEventListener('load', tint, { once: true });
  const turn = $('.sn-turn', gallery); let stop;
  turn?.addEventListener('click', async () => {
    if (stop) { stop(); stop = null; $('.sn-viewer', gallery).remove(); turn.textContent = 'Turn it around'; return; }
    turn.disabled = true; turn.textContent = 'Loading';
    const el = document.createElement('div'); el.className = 'sn-viewer'; gallery.append(el);
    try { const m = await import('./scene.js'); if (!m.canRender()) throw 0; stop = await m.viewer(el, turn.dataset.model); turn.textContent = 'Back to the picture'; } catch { el.remove(); turn.textContent = '3D is not available here'; return; }
    turn.disabled = false;
  });
  if (turn) turn.hidden = false;
}
