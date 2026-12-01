/* The Pitch's page in the Realm (issue #122, phases 0 and 2). A canvas in #v-pitch, after the Lists', and a frame loop
   that runs only while it is on screen (show/hide): it moves the match on (scTick) and draws it (scDraw), at the
   screen's density. The engine's parts don't touch the page; this file is the only one that does.
   In You play it hears the keys: WASD or the arrows to steer, J to pass (hold for a through ball) or tackle, Space to
   shoot (hold to wind up) or slide, L to cross or lob, Shift held to press, E to switch, Q a power, R the ultimate, M a
   situation power; only while the pitch is on
   screen (not under How to play), in the capture phase so nothing else on the page takes them. A key taken stays
   taken until it's let go; releases are always heard.
   In the shoot-out a swipe on the pitch picks too (scSwipe): its way up or down the screen is the corner (or the dive),
   a long one is a blast (or an early dive), a short one placed (or late). */
const SC_KEYS = { w: [0, -1], arrowup: [0, -1], s: [0, 1], arrowdown: [0, 1], a: [-1, 0], arrowleft: [-1, 0], d: [1, 0], arrowright: [1, 0] };
const SCK = new Set(), SCHELD = new Set();
function scKeySteer() { let x = 0, y = 0; for (const k of SCK) if (SC_KEYS[k]) { x += SC_KEYS[k][0]; y += SC_KEYS[k][1]; } return [x, y]; }
function scKey(e, down) {
  if (!SCP.on || !GD || !e.key) return;
  const k = e.key.toLowerCase(), ours = !!SC_KEYS[k] || k === ' ' || k === 'j' || k === 'shift' || k === 'e' || k === 'l' || k === 'q' || k === 'r' || k === 'm';
  if (!ours) return;
  const swallow = () => { e.preventDefault(); e.stopPropagation(); };
  if (!down) {
    const held = SCHELD.delete(k);
    if (SC_KEYS[k]) { SCK.delete(k); scInput({ steer: scKeySteer() }); } else if (k === ' ') scInput({ shoot: false }); else if (k === 'j') scInput({ pass: false }); else if (k === 'shift') scInput({ press: false });
    // (a Space let go over a focused button would press it: the game's too, while the pitch is on screen)
    const ownKeys = SCP.cv.offsetParent !== null && !(e.target && e.target.closest && e.target.closest('textarea,select,input:not([type=checkbox]):not([type=button])')) && !(document.getElementById('modal') && !document.getElementById('modal').hidden);
    if (held || ownKeys) swallow(); return;
  }
  if (SCHELD.has(k)) { swallow(); return; }
  // (while the pitch is on screen the game's keys are the game's, live or not: a Space never presses a focused button or
  // ticks a box under it; a text field, a list or a box on top keeps its keys)
  if (SCP.cv.offsetParent === null || e.ctrlKey || e.metaKey || e.altKey) return;
  if (e.target && e.target.closest && e.target.closest('textarea,select,input:not([type=checkbox]):not([type=button])')) return;
  if (document.getElementById('modal') && !document.getElementById('modal').hidden) return;
  // (a power: Q your player's, R the ultimate, M a situation power that fits; M works at a stoppage too, for a penalty)
  if (GD.mode === 'play' && (k === 'q' || k === 'r' || k === 'm')) { SCHELD.add(k); scInput({ cast: k === 'q' ? 'pow' : k === 'r' ? 'ult' : 'sit' }); swallow(); return; }
  if (GD.mode !== 'play' || GD.ph !== 'live') { swallow(); return; }
  SCHELD.add(k);
  if (SC_KEYS[k]) { SCK.add(k); scInput({ steer: scKeySteer() }); }
  else if (k === ' ') scInput({ shoot: true });
  else if (k === 'j') scInput({ pass: true });
  else if (k === 'shift') scInput({ press: true });
  else if (k === 'l') scInput({ lob: true });
  else scInput({ act: 'switch' });
  swallow();
}
window.addEventListener('keydown', e => scKey(e, true), true);
window.addEventListener('keyup', e => scKey(e, false), true);
window.addEventListener('blur', () => { SCK.clear(); SCHELD.clear(); if (GD) scInputClear(); });
// speed: steps a frame, 1 to watch; the tests raise it (wSC.speed)
const SCP = { on: false, paused: false, host: null, cv: null, c: null, raf: 0, last: 0, dpr: 1, speed: 1, swipe: null };
(() => {
  const h = document.createElement('div'); h.id = 'v-pitch'; h.hidden = true;
  const cv = document.createElement('canvas'); cv.width = 960; cv.height = 600;
  cv.style.cssText = 'display:block;width:100%;max-width:1180px;margin:0 auto;aspect-ratio:960/600;background:#0d1418;border-radius:6px;touch-action:none';
  h.appendChild(cv);
  (document.getElementById('v-lists') || document.getElementById('v-shed') || document.getElementById('v-world') || document.getElementById('v-panel')).insertAdjacentElement('afterend', h);
  Object.assign(SCP, { host: h, cv, c: cv.getContext('2d') });
  // a swipe in the shoot-out: down, then up somewhere else
  // (the pointer is captured, so a swipe that ends off the canvas still counts)
  cv.addEventListener('pointerdown', e => { if (GD && GD.ph === 'so' && GD.so && GD.so.wait) { SCP.swipe = { x: e.clientX, y: e.clientY }; try { cv.setPointerCapture(e.pointerId); } catch (er) { /* a synthetic press */ } e.preventDefault(); } });
  cv.addEventListener('pointerup', e => { const S = SCP.swipe; SCP.swipe = null; if (!S) return; const r = cv.getBoundingClientRect(), k = 960 / (r.width || 960); scSwipe((e.clientX - S.x) * k, (e.clientY - S.y) * k); });
})();
// a swipe of (dx, dy) canvas pixels: up or down the screen picks the side, its length the power (or how early the dive)
function scSwipe(dx, dy) {
  if (!GD || !GD.so || !GD.so.wait) return '';
  const len = hyp(dx, dy); if (len < 25) return '';
  const side = dy < -len * .35 ? 'left' : dy > len * .35 ? 'right' : 'centre', big = len > 160;
  return GD.so.wait === 'kick' ? scSoPick({ aim: side, pow: big ? 'blast' : 'placed' }) : scSoPick({ dive: side, early: big });
}
function scRender() {
  const d = Math.min(2, window.devicePixelRatio || 1);
  if (d !== SCP.dpr || SCP.cv.width !== Math.round(960 * d)) { SCP.dpr = d; SCP.cv.width = Math.round(960 * d); SCP.cv.height = Math.round(600 * d); }
  const c = SCP.c; c.save(); c.setTransform(d, 0, 0, d, 0, 0); scDraw(c); c.restore();
}
// (a throw in one frame is logged and the next frame still comes)
function scFrame(now) {
  if (!SCP.on) return;
  try {
    const dt = Math.min(.05, Math.max(0, (now - SCP.last) / 1000)); SCP.last = now;
    if (!SCP.paused) for (let i = 0; i < SCP.speed && !SCP.paused; i++) { SCT.t += dt; SCI.now += dt; scTick(dt); }
    scRender();
  } catch (e) { console.warn('The Pitch: a frame threw', e); }
  finally { if (SCP.on) SCP.raf = requestAnimationFrame(scFrame); }
}
function scShow() { SCP.host.hidden = false; if (SCP.on) return; SCP.on = true; SCP.last = performance.now(); SCP.raf = requestAnimationFrame(scFrame); }
function scHide() { SCK.clear(); SCHELD.clear(); if (GD) scInputClear(); SCP.host.hidden = true; SCP.on = false; cancelAnimationFrame(SCP.raf); }
