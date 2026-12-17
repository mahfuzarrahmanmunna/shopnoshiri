/* The homepage's motion: smooth scrolling (Lenis) and the steps climbing into place.
   Loaded only on the homepage, outside the website editor. With reduced motion everything is simply shown. */
import Lenis from 'lenis';

const $$ = (s, r = document) => [...r.querySelectorAll(s)];

export function home(page) {
  const still = matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (still) { $$('[data-reveal]', page).forEach((el) => el.classList.add('in')); return; }

  page.classList.add('sn-motion');
  const lenis = new Lenis({ autoRaf: true, lerp: 0.11, wheelMultiplier: 0.95, anchors: true });
  window.snLenis = lenis;

  /* sections that climb into place once, as they come into view */
  const io = new IntersectionObserver((seen) => seen.forEach((e) => { if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); } }), { rootMargin: '0px 0px -15% 0px' });
  $$('[data-reveal]', page).forEach((el) => io.observe(el));
}
