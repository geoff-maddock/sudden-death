/* ---------- the fight screen ---------- */
const cv = $('cv'), ctx = cv.getContext('2d');
// keep the stage's backing store matched to its on-screen size. Layout shifts mid-fight (a scrollbar appearing,
// the hand or log growing, a zoom) change the displayed size without a resize event, and a stretched canvas looks blurry.
function fitStage(force) {
  if (!cv.clientWidth) return; // hidden: measure when it is shown
  const d = Math.min(3, Math.max(1, (window.devicePixelRatio || 1) * cv.clientWidth / SW));
  if (!force && cv._d && Math.abs(cv._d - d) < .01) return;
  cv.width = Math.round(SW * d); cv.height = Math.round(SH * d); cv._d = d;
}
if (window.ResizeObserver) new ResizeObserver(() => { if (UI.view === 'fight') fitStage(); }).observe(cv);
function intentDesc(e) {
  const m = ENEMIES[e.id].moves[e.intent]; if (!m || e.disguised) return 'Just sitting there. Being a chest.';
  return (e.plan || planOps(e)).map(op => {
    switch (op[0]) {
      case 'a': return `attack for ${enemyHitDmg(e, op[1])}${(op[2] || 1) > 1 ? ` × ${op[2]}` : ''}${op[3] === 'drain' ? ', healing what gets through' : op[3] === 'pierce' ? ', straight through your Block' : ''}`;
      case 'b': return `gain ${op[1]} Block`; case 'ba': return `give every ally ${op[1]} Block`;
      case 's': return `gain ${op[2]} ${ST[op[1]].n}`; case 'sa': return `give every ally ${op[2]} ${ST[op[1]].n}`;
      case 'p': return `give you ${op[2]} ${ST[op[1]].n}`; case 'add': return `shuffle ${op[2]} ${CARDS[op[1]].n} into your ${op[3] === 'draw' ? 'draw' : 'discard'} pile`;
      case 'steal': return `steal up to ${op[1]} gold`; case 'flee': return 'run for home with your gold'; case 'summon': return 'call a Bone Lineman onto the field';
      case 'engulf': return `swallow ${op[1]} of your cards until it falls`; case 'heal': return `heal ${op[1]}`;
      // the bosses' own moves (engine/boss-ops.js)
      case 'stripblock': return 'wipe away all your Block'; case 'cleanse': { const n = BOSS_CLEANSE.map(k => ST[k].n); return `shake off its ${n.slice(0, -1).join(', ')} and ${n[n.length - 1]}`; }
      case 'dispel': return `undo ${op[1] > 1 ? `${op[1]} of your Powers` : 'one of your Powers'}`; case 'charge': return 'wind up for something big';
      case 'land': return 'come back down'; case 'sacrifice': return `eat one of its own side, healing ${op[1]} and gaining ${op[2]} Strength`;
      case 'stealbest': return 'steal the best card in your deck until you beat it'; case 'mirrorstr': return 'copy your Strength';
    }
    return '';
  }).filter(Boolean).join(', then ');
}
function enemyTip(e) {
  const D = ENEMIES[e.id];
  const sts = Object.keys(e.st).filter(k => e.st[k] && ST[k] && ST[k].n).map(k => `<br><b>${ST[k].n} ${e.st[k]}</b>: ${ST[k].desc}`).join('');
  return `<span class="t">${esc(e.disguised ? 'A Treasure Chest?' : e.n)}</span>${e.sp ? `<b style="color:#ffd166">${SPORT_PERKS[e.sp].n}:</b> ${esc(SPORT_PERKS[e.sp].desc)}<br><br>` : ''}${e.disguised ? 'Looks like a perfectly ordinary chest.' : esc(D.flav || '')}<br><br><b>Next:</b> ${esc(ENEMIES[e.id].moves[e.intent] ? (e.disguised ? '???' : ENEMIES[e.id].moves[e.intent].n) : '')}. It will ${esc(intentDesc(e))}.${sts}`;
}
function renderFightHUD() {
  if (!B) return;
  const P = B.P;
  const sts = Object.keys(P.st).filter(k => P.st[k] && ST[k] && ST[k].n);
  $('meBox').innerHTML = `
    <div style="display:flex;gap:10px;align-items:center"><div class="energy${B.energy ? '' : ' out'}" data-tip="${esc('<span class="t">Stamina</span>Pays for cards. Refills every turn.')}" tabindex="0">${B.energy}<small>/${B.maxE}</small></div>
    <div style="flex:1;display:grid;gap:6px"><div class="hpbar" aria-label="HP ${RUN.hp} of ${RUN.maxhp}"><i style="width:${100 * RUN.hp / RUN.maxhp}%"></i><span>${RUN.hp}/${RUN.maxhp}</span></div>
    ${P.block ? `<span class="blockchip" data-tip="${esc('<span class="t">Block</span>Soaks up damage before your HP. Drains away at the start of your turn' + (B.sport === 'hockey' ? ' (on black ice, half of it slides over)' : '') + '.')}" tabindex="0">Block ${P.block}</span>` : ''}</div></div>
    <div class="pst">${sts.map(k => `<span class="chip" style="color:${ST[k].col};border-color:${ST[k].col}" tabindex="0" data-tip="${esc(`<span class="t">${ST[k].n} ${P.st[k]}</span>${ST[k].desc}`)}">${ST[k].n} ${P.st[k]}</span>`).join('')}</div>`;
  const busy = B.phase !== 'player' || !!B.over || UI.busy;
  $('ctlBox').innerHTML = `
    <div class="piles"><button class="pile" id="pDraw" title="Draw pile">Draw ${B.draw.length}</button><button class="pile" id="pDisc" title="Discard pile">Discard ${B.discard.length}</button>${B.exhaust.length ? `<button class="pile" id="pEx" title="Exhausted">Out ${B.exhaust.length}</button>` : ''}</div>
    <button class="btn endturn" id="bEnd" ${busy ? 'disabled' : ''}>${B.phase === 'enemy' ? 'Their turn' : 'End turn'}</button>
    <span class="hint" style="font-size:13px">Keys: <kbd>1</kbd>–<kbd>0</kbd> cards, <kbd>E</kbd> end turn${B.pet ? ', <kbd>T</kbd> your pet\'s trick' : ''}</span>`;
  $('bEnd').onclick = () => doEndTurn();
  $('pDraw').onclick = () => showDeck(B.draw, `Draw pile (${B.draw.length}), in no particular order`);
  $('pDisc').onclick = () => showDeck(B.discard, `Discard pile (${B.discard.length})`);
  if ($('pEx')) $('pEx').onclick = () => showDeck(B.exhaust, `Exhausted this fight (${B.exhaust.length})`);
  renderHand();
  renderRunBar();
}
function renderHand() {
  const h = $('hand'), n = B.hand.length;
  h.classList.toggle('wait', B.phase !== 'player' || !!B.over || UI.busy);
  h.innerHTML = B.hand.map((c, i) => {
    const rot = n > 1 ? (i - (n - 1) / 2) * Math.min(4, 22 / n) : 0, lift = Math.abs(i - (n - 1) / 2) * 3;
    return cardHTML(c, { live: true, tgt: UI.sel === i ? UI.kbTarget : null, key: i < 10 ? String((i + 1) % 10) : '', cls: (UI.sel === i ? 'sel ' : '') + (canPlay(c) ? '' : 'no'), attrs: `style="transform:rotate(${rot}deg) translateY(${lift}px)" data-i="${i}"` });
  }).join('');
  h.classList.toggle('pickdisc', !!UI.disc);
  fitHand();
  h.querySelectorAll('.card').forEach(el => {
    const i = +el.dataset.i;
    el.onclick = () => { if (UI.dragged) { UI.dragged = false; return; } if (DRAG_NOW && DRAG_NOW.touch && DRAG_NOW.el !== el) return; selectCard(i); };
    el.onkeydown = e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); selectCard(i); } };
    el.onmouseenter = () => { UI.hoverCard = i; updatePreview(); };
    el.onmouseleave = () => { if (UI.hoverCard === i) UI.hoverCard = -1; updatePreview(); };
    el.onpointerdown = ev => startDrag(ev, el, i);
  });
  $('thint').hidden = UI.sel < 0 && !UI.disc;
  if (UI.disc) $('thint').textContent = `${def(B.hand[UI.disc.i]).n}: choose a card to discard (Esc cancels)`;
  else if (UI.sel >= 0) $('thint').textContent = `Pick a target for ${def(B.hand[UI.sel]).n} (click an enemy, or arrows and Enter)`;
  // nothing left to play: nudge the End turn button
  const any = B.phase === 'player' && !B.over && B.hand.some(c => canPlay(c) && !['junk', 'curse'].includes(def(c).type));
  const be = $('bEnd'); if (be) be.classList.toggle('nudge', B.phase === 'player' && !B.over && !UI.busy && !any);
  updatePreview();
}
// a big hand overlaps more, so it never spills over the buttons beside it or off the screen
function fitHand() {
  const h = $('hand'), cards = h.querySelectorAll('.card'), n = cards.length;
  if (!n) return;
  const cw = cards[0].offsetWidth, room = h.clientWidth - 32; // room for the tilt of the outer cards
  const step = n > 1 ? Math.min(cw * .8, (room - cw) / (n - 1)) : cw;
  h.style.setProperty('--hov', n > 1 && room > 0 ? `${(step - cw) / 2}px` : '');
}
function updatePreview() {
  UI.why = null;
  if (!B || B.phase !== 'player') { UI.preview = null; return; }
  const i = UI.sel >= 0 ? UI.sel : UI.disc ? UI.disc.i : UI.hoverCard;
  const c = i != null && i >= 0 ? B.hand[i] : null;
  if (!c || !canPlay(c)) { UI.preview = null; return; }
  const t = UI.kbTarget && !UI.kbTarget.dead ? UI.kbTarget : UI.hover || alive()[0];
  UI.preview = estDamage(c, t);
  const w = dmgWhy(c, t); if (w) UI.why = Object.assign(w, { card: def(c).n, tgt: t.n });
}
/* dragging a card to play it. The drop plays it only if nothing happened while it was held: no action (a card, a
   tonic, the pet's trick, the end of the turn: UI.acts), the pick not let go (Escape: UI.sel), no pause, dialog or
   waiting discard, the same card in the same place. A gesture the browser takes over, or the window losing focus,
   ends the drag with nothing played and the target as it was, and so does a mouse let go where the page never heard
   it (a move with no button held, once one was). Only the pointer that started it drives it.
   Issue #107: while a touch drag is live (DRAG_NOW), a second finger is ignored, its press and its tap, until the
   first lifts. A drag the game has moved on from (the pick let go, an action, a window, the tab hidden) ends at once, even
   with the pointer outside the frame, so a card never hangs there. A drop let go outside the page plays nothing. */
let DRAG_NOW = null;
function startDrag(ev, el, i) {
  // (a second finger waits; a mouse or pen press takes over from a drag of its own kind it never heard end, as a pen
  // lifted outside the frame may come back with a new id)
  if (DRAG_NOW) { if (DRAG_NOW.pid !== ev.pointerId && DRAG_NOW.touch) return; DRAG_NOW.cancel(); }
  // (a new press: the last drop's click, if it was ever coming, is past)
  UI.dragged = false;
  if (ev.button !== 0 || B.phase !== 'player' || B.over || UI.busy || UI.disc) return;
  const c = B.hand[i]; if (!c || !canPlay(c)) return;
  const x0 = ev.clientX, y0 = ev.clientY, base = el.style.transform, acts0 = UI.acts || 0, kb0 = UI.kbTarget, hv0 = UI.hover; let moved = false;
  // (only this pointer drives this drag: a second finger is its own)
  const pid = ev.pointerId, mine = e => e.pointerId == null || pid == null || e.pointerId === pid;
  let held = !!ev.buttons;
  const mv = e => {
    if (!mine(e)) return;
    // (a mouse or pen let go where the page never heard it, outside the window or the frame: a move with no button held,
    // after one with it held, ends the drag with nothing played; it locks nothing, and a tap-and-drag that never
    // reports a button isn't touched)
    if (e.pointerType && e.pointerType !== 'touch') { if (e.buttons) held = true; else if (held) { cancel(); return; } }
    // (the pick let go mid-drag, by Escape or an action: the drag ends, rather than go on choosing targets)
    if (moved && UI.sel !== i) { cancel(); return; }
    const dx = e.clientX - x0, dy = e.clientY - y0;
    if (!moved && Math.hypot(dx, dy) < 12) return;
    if (!moved) { moved = true; el.classList.add('drag'); UI.sel = i; if (!UI.kbTarget || UI.kbTarget.dead) UI.kbTarget = alive()[0]; }
    el.style.transform = `translate(${dx}px, ${dy}px) scale(1.06)`;
    const r = cv.getBoundingClientRect(), x = (e.clientX - r.left) * SW / r.width, y = (e.clientY - r.top) * SH / r.height;
    const h = (UI.hit || []).find(o => !o.e.dead && x >= o.x0 && x <= o.x1 && y >= o.y0 && y <= o.y1);
    if (h) { UI.hover = h.e; UI.kbTarget = h.e; }
    updatePreview();
  };
  // (the drag over: its listeners off, the card back, and the click that follows the drop ignored (UI.dragged): the
  // card's click clears it, and so does the next press)
  // (once: a drag ends one way only, whichever comes first)
  let over = false;
  const off = () => { if (over) return false; over = true; if (DRAG_NOW && DRAG_NOW.cancel === cancel) DRAG_NOW = null; clearInterval(watch); document.removeEventListener('visibilitychange', cancel); window.removeEventListener('pointermove', mv); window.removeEventListener('pointerup', up); window.removeEventListener('pointercancel', cancel); window.removeEventListener('blur', cancel); el.classList.remove('drag'); el.style.transform = base; if (moved) { UI.hoverCard = -1; UI.dragged = true; } return true; };
  // (the card back, nothing played; the target and hover as they were before the drag, the pick let go. If another pick
  // (another finger's, a key's) has taken over, the drag touches nothing: that pick keeps the target it was made with)
  const drop = () => {
    if (!B || UI.view !== 'fight' || (UI.sel !== i && UI.sel !== -1)) return;
    UI.kbTarget = kb0 && !kb0.dead ? kb0 : null; UI.hover = hv0 && !hv0.dead ? hv0 : null; UI.sel = -1; renderHand();
  };
  const cancel = e => { if (e && e.type === 'pointercancel' && !mine(e)) return; if (!off()) return; if (moved) drop(); };
  const up = e => {
    if (!mine(e)) return;
    if (!off()) return;
    if (!moved) return;
    if (!B || UI.view !== 'fight' || (UI.acts || 0) !== acts0 || UI.sel !== i || B.phase !== 'player' || B.over || UI.busy || UI.paused || UI.disc || !$('modal').hidden || B.hand[i] !== c) { drop(); return; }
    const r = cv.getBoundingClientRect();
    const outside = e.clientX < 0 || e.clientY < 0 || e.clientX > window.innerWidth || e.clientY > window.innerHeight;
    const overStage = e.clientY < r.bottom + 10;
    if (outside || !overStage) { drop(); return; }
    const x = (e.clientX - r.left) * SW / r.width, y = (e.clientY - r.top) * SH / r.height;
    const h = (UI.hit || []).find(o => !o.e.dead && x >= o.x0 && x <= o.x1 && y >= o.y0 && y <= o.y1);
    if (needsTarget(c) && alive().length > 1 && !h) { renderHand(); return; } // dropped on open ice: keep it selected
    playSelected(h ? h.e : UI.kbTarget || alive()[0]);
  };
  // (the game moved on while the pointer was elsewhere: Escape, an action, the end of the turn, a window, a pause)
  const stale = () => !B || UI.view !== 'fight' || B.over || B.phase !== 'player' || UI.busy || UI.paused || UI.disc || !$('modal').hidden || (UI.acts || 0) !== acts0 || B.hand[i] !== c || (moved && UI.sel !== i) || document.hidden;
  const watch = setInterval(() => { if (stale()) cancel(); }, 150);
  document.addEventListener('visibilitychange', cancel);
  DRAG_NOW = { pid: ev.pointerId, el, cancel, touch: ev.pointerType !== 'mouse' && ev.pointerType !== 'pen' };
  window.addEventListener('pointermove', mv); window.addEventListener('pointerup', up); window.addEventListener('pointercancel', cancel); window.addEventListener('blur', cancel);
}
function selectCard(i) {
  if (!B || B.phase !== 'player' || B.over || UI.busy) return;
  if (UI.disc) { if (i === UI.disc.i) { UI.disc = null; renderHand(); return; } const D = UI.disc; UI.disc = null; const keep = B.hand[i]; UI.sel = -1; playCard(D.i, D.ti, { disc: keep.uid }); afterAction(); return; }
  const c = B.hand[i]; if (!c) return;
  if (!canPlay(c)) { sfx.bad(); const el = $('hand').querySelector(`[data-i="${i}"]`); if (el) { el.animate([{ transform: el.style.transform + ' translateX(-6px)' }, { transform: el.style.transform + ' translateX(6px)' }, { transform: el.style.transform }], { duration: 180 }); } return; }
  if (UI.sel === i) { playSelected(UI.kbTarget); return; }
  const tgts = alive();
  if (needsTarget(c) && tgts.length > 1) { UI.sel = i; UI.kbTarget = UI.kbTarget && !UI.kbTarget.dead ? UI.kbTarget : tgts[0]; renderHand(); return; }
  UI.sel = i; playSelected(tgts[0]);
}
function playSelected(e) {
  const i = UI.sel; UI.sel = -1;
  const ti = e ? B.enemies.indexOf(e) : null;
  const c = B.hand[i];
  if (c && def(c).disc && B.hand.length > 2) { UI.disc = { i, ti }; renderHand(); return; } // choose what to discard first
  playCard(i, ti);
  afterAction();
}
function drinkTonic(slot) {
  if (!B || B.phase !== 'player' || B.over || UI.busy) return;
  const id = RUN.tonics[slot]; if (!id) return;
  // (a picked card or a waiting discard is let go: the tonic can change the hand and the enemies under them)
  UI.sel = -1; UI.disc = null;
  const needsT = TONICS[id].fx.some(o => o[0] === 'd' && o[3] !== 'all');
  useTonic(slot, needsT ? B.enemies.indexOf(UI.kbTarget || alive()[0]) : null);
  hideTip(); afterAction();
}
function afterAction() {
  // (an action happened: a card held in a drag won't play on its drop)
  UI.acts = (UI.acts || 0) + 1;
  consumeFx(); renderFightHUD();
  if (B.over) { UI.busy = true; setTimeout(() => finishFight(), 1100); }
}
function doEndTurn() {
  if (!B || B.phase !== 'player' || B.over || UI.busy) return;
  UI.acts = (UI.acts || 0) + 1; UI.sel = -1; UI.busy = true;
  const steps = endTurn(); consumeFx(); renderFightHUD();
  let i = 0;
  const next = () => {
    if (i >= steps.length || B.over) { UI.busy = false; consumeFx(); renderFightHUD(); if (B.over) { UI.busy = true; setTimeout(finishFight, 1100); } else sfx.card(); return; }
    const acted = steps[i++]();
    consumeFx(); renderFightHUD();
    setTimeout(next, acted ? 620 / UI.speed : 40);
  };
  setTimeout(next, 300);
}
cv.addEventListener('mousemove', ev => {
  if (UI.view !== 'fight' || !B) return;
  const r = cv.getBoundingClientRect(), x = (ev.clientX - r.left) * SW / r.width, y = (ev.clientY - r.top) * SH / r.height;
  const h = (UI.hit || []).find(o => !o.e.dead && x >= o.x0 && x <= o.x1 && y >= o.y0 && y <= o.y1);
  UI.hover = h ? h.e : null;
  cv.style.cursor = h && UI.sel >= 0 ? 'crosshair' : h ? 'help' : 'default';
  if (h) { showTip(enemyTip(h.e), ev.clientX, ev.clientY); if (UI.sel >= 0 && UI.kbTarget !== h.e) { UI.kbTarget = h.e; renderHand(); } } else hideTip();
  updatePreview();
});
cv.addEventListener('mouseleave', () => { UI.hover = null; hideTip(); });
cv.addEventListener('click', ev => {
  if (UI.view !== 'fight' || !B) return;
  const r = cv.getBoundingClientRect(), x = (ev.clientX - r.left) * SW / r.width, y = (ev.clientY - r.top) * SH / r.height;
  const h = (UI.hit || []).find(o => !o.e.dead && x >= o.x0 && x <= o.x1 && y >= o.y0 && y <= o.y1);
  if (UI.sel >= 0) { if (h) playSelected(h.e); else { UI.sel = -1; renderHand(); } }
});
document.addEventListener('keydown', ev => {
  if (UI.view !== 'fight' || !B || !$('modal').hidden || UI.paused || ev.target.closest('input,textarea')) return;
  // (a browser's own shortcut, Cmd+E or Ctrl+1, isn't a move in the fight; Escape still lets go of a pick)
  if (ev.key !== 'Escape' && (ev.ctrlKey || ev.metaKey || ev.altKey)) return;
  if (/^[0-9]$/.test(ev.key)) { const i = (+ev.key + 9) % 10; if (i < B.hand.length) selectCard(i); ev.preventDefault(); return; }
  if (ev.key === 'e' || ev.key === 'E') { doEndTurn(); return; }
  if (UI.sel >= 0) {
    const al = alive(); let j = al.indexOf(UI.kbTarget);
    if (ev.key === 'ArrowLeft' || ev.key === 'ArrowRight') { j = (j + (ev.key === 'ArrowRight' ? 1 : -1) + al.length) % al.length; UI.kbTarget = al[j]; renderHand(); ev.preventDefault(); }
    else if (ev.key === 'Enter') { playSelected(UI.kbTarget); ev.preventDefault(); }
    else if (ev.key === 'Escape') { UI.sel = -1; renderHand(); ev.sdSpent = true; ev.preventDefault(); }
  }
  // (an Escape that let go of something is spent (ev.sdSpent): the pause, whose handler runs after this one, leaves it alone)
  if (UI.disc && ev.key === 'Escape') { UI.disc = null; renderHand(); ev.sdSpent = true; ev.preventDefault();
  }
});
