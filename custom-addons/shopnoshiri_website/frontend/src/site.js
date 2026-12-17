import { cloth } from './cloth.js';

const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
const root = document.documentElement;

/* ---------- header */
const find = $('.sn-find'), form = $('#sn-search'), burger = $('.sn-burger');
if (form) {
  const search = (on) => { form.hidden = !on; find.setAttribute('aria-expanded', on); if (on) $('input', form).focus(); };
  const menu = (on) => { root.classList.toggle('sn-open', on); burger.setAttribute('aria-expanded', on); };
  find.addEventListener('click', () => { menu(false); search(form.hidden); });
  burger.addEventListener('click', () => { search(false); menu(!root.classList.contains('sn-open')); });
  addEventListener('keydown', (e) => {
    if (e.key !== 'Escape') return;
    if (!form.hidden) { search(false); find.focus(); }
    if (root.classList.contains('sn-open')) { menu(false); burger.focus(); }
  });
}

/* ---------- the shelf: pointing at a folded saree opens it; on touch the first tap opens, the second goes in */
const rack = $('.sn-rack');
if (rack) {
  const folds = $$('.sn-fold', rack);
  const open = (f) => folds.forEach((x) => x.classList.toggle('on', x === f));
  let touch = false;
  rack.addEventListener('pointerdown', (e) => { touch = e.pointerType !== 'mouse'; });
  folds.forEach((f) => {
    f.addEventListener('pointerenter', (e) => { if (e.pointerType === 'mouse') open(f); });
    f.addEventListener('focus', () => { if (f.matches(':focus-visible')) open(f); });
    f.addEventListener('click', (e) => { if (touch && !f.classList.contains('on')) { e.preventDefault(); open(f); } });
  });
}

/* ---------- whole-taka prices: no ".00", also after Odoo rewrites the price */
const whole = () => $$('.oe_currency_value').forEach((n) => { if (n.textContent.endsWith('.00')) n.textContent = n.textContent.slice(0, -3); });
whole();
const shop = $('#wrap');
if (shop && $('.oe_currency_value', shop)) new MutationObserver(whole).observe(shop, { childList: true, subtree: true, characterData: true });

/* ---------- homepage: smooth scrolling, loaded only here and not in the editor */
const page = $('.sn-home');
if (page && root.classList.contains('sn-free')) import('./home.js').then(({ home }) => home(page));

/* ---------- the waving cloth, loaded as it comes near */
const anchal = $('.sn-close');
if (anchal && root.classList.contains('sn-free') && !matchMedia('(prefers-reduced-motion: reduce)').matches) {
  const near = new IntersectionObserver(([e]) => { if (e.isIntersecting) { near.disconnect(); cloth(anchal); } }, { rootMargin: '700px' });
  near.observe(anchal);
}
