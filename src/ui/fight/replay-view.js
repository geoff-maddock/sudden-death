/* The replay of the play of the game (issue #126, phase 3). After a won fight's final whistle, finishFight saves the
   reward panel with the play of the game's recording (engine/replay.js) and, if replays are on (SET.replay, on unless
   set false), plays it before it opens the panel: the field as it stood before the card (the score, the enemies, the
   card over your player), then the card's own events through the fight's drawing (consumeFx, drawFight, the field
   and the VFX) against a B-shaped state built from the recording, never the live B. A moment scored after its card (a
   field goal, a stone, a boxing round, a golf hole) is shown from the play of the game's record. A caption names the
   play, under the field; a click, Space or Esc skips it. It lasts 3.6 to 5 seconds by sport. The panel waits (RUN.panel.rpWait), so a
   reload during the replay plays it again before the panel (resumeRun). If the game moves on without it (another
   panel, view or run), it stops quietly. LAB never replays. The Realm's card matches replay the same way (their wins
   reach finishFight through wSdFinishFight, and w8-boot.js's wStart plays a waiting one after a reload); a loss never does.
   The frame loop (app/boot.js) calls drawReplay while RPLAY is set; the live B, the A animation state it set aside and
   the UI fields drawFight reads are put back after every frame and at the end. */
let RPLAY = null;
const RP_PRE = .9;                                    // the field before the play, the card over your player
const RP_LEN = { baseball: 4, football: 4, golf: 3.8, soccer: 3.8 }, RP_AFTER = 1;   // seconds; a moment after the card adds RP_AFTER
const RP_BARE = 3;                                    // a moment no card made (a stone swept in): the field, then the moment
// a moment that came after its card: how the replay shows it (banner, sound, and what it does to the score)
const RP_LATE = {
  'field goal': g => ({ t: 'Field goal', ev: [{ k: 'score', side: 0, n: g.n, what: 'field goal' }], set: S => { S.sc.us += g.n; S.yards = 20; } }),
  stone: g => ({ t: 'In the house', ev: [{ k: 'score', side: 0, n: g.n, what: 'stone' }], set: S => { S.sc.us += g.n; S.sc.stones++; } }),
  round: g => ({ t: 'Round won', sub: g.n >= 15 ? 'They’re rocked' : '', ev: [{ k: 'bell', win: true }], set: S => { S.sc.rounds[0]++; } }),
  ko: g => ({ t: 'Knockout', sub: '', ev: [{ k: 'bell', win: true }], set: () => {} }), // (the round was already counted mid-card: the field after the card has it)
  hole: g => ({ t: g.what.replace(/^an? /, '').replace(/^./, m => m.toUpperCase()), sub: 'The hole is yours', ev: [{ k: 'drive' }], set: () => {} }),
};
const replayOn = P => !LAB && SET.replay !== false && !!(P && P.replay && P.potg && P.replay.seq === P.potg.seq && P.replay.pre && P.replay.post);
// the replay stops, quietly, if the game moves on without it (another panel, another view, another profile's run)
const rpLive = R => !!(R && RUN && RUN.panel === R.panel && UI.view === 'fight');
// a B-shaped state to draw, from one side of the recording (plain data, never the live B)
function rpState(s) {
  const c = JSON.parse(JSON.stringify(s));
  return { type: c.type || 'normal', sport: c.sport, turn: c.turn, nStart: c.nStart, yards: c.yards, strike: c.strike, energy: c.energy, quarter: 0,
    phase: 'done', over: 'win', hand: [], draw: [], discard: [], exhaust: [], fx: [], hits: c.hits || {}, pet: c.pet, foePet: c.foePet, engulfed: new Array(c.engulfed || 0).fill(0),
    P: { block: c.me.block, st: c.me.st || {} },
    sc: Object.assign({ hl: [], bases: [0, 0, 0], rounds: [0, 0], rd: [0, 0], done: true }, c.sc),
    enemies: c.enemies.map(e => Object.assign({ intent: null, hist: [], st: {}, plan: null }, e, { team: e.team || undefined, pocket: new Array(e.pocket || 0).fill(0) })) };
}
function playReplay(P, done) {
  if (RPLAY) rpFinish(true);
  const rec = P.replay, g = P.potg, late = g.seq === rec.seq && RP_LATE[g.k] ? RP_LATE[g.k](g) : null;
  const keep = {}; for (const k of Object.keys(A)) if (k !== 't' && k !== 'swirl') keep[k] = A[k];
  Object.assign(A, { ent: {}, pops: [], spops: [], vfx: [], runs: [], banner: null, dice: null, scoreFlash: null, crowd: null, lamp: null, shake: 0, momX: null, momT: null });
  RPLAY = { panel: P, rec, g, late, t0: A.t, len: !rec.pre.card ? RP_BARE : Math.min(5, (RP_LEN[rec.pre.sport] || 3.6) + (late ? RP_AFTER : 0)), b: rpState(rec.pre), step: 0, keep, done, busy: UI.busy };
  UI.busy = true;
  if (UI.view !== 'fight') showView('fight');
  const v = $('v-fight'); if (v) v.classList.add('replaying');
  rpCaption(true);
  // on a short screen (a phone, after a reload, starts at the top) the caption can be below the fold: scroll this page,
  // no more than needed, to bring it into view
  const cap = $('rpcap'), cr = cap && cap.getBoundingClientRect();
  if (cr && (cr.bottom > innerHeight || cr.top < 0)) window.scrollBy(0, cr.bottom > innerHeight ? cr.bottom - innerHeight + 4 : cr.top - 4);
  window.addEventListener('keydown', rpKey, true); window.addEventListener('click', rpClick, true);
  sfx.whistle();
}
// the pause menu, a coach's note and a window keep their own keys and clicks during a replay (it stands still while
// paused: the frame loop's clock stops)
const rpAside = ev => UI.paused || !$('modal').hidden || !!(ev.target && ev.target.closest && ev.target.closest('#pause, #coach, #modal'));
function rpKey(ev) {
  if (!RPLAY) return;
  if (!rpLive(RPLAY)) return rpFinish(true);
  if (rpAside(ev)) return;
  if (ev.key === ' ' || ev.key === 'Escape' || ev.key === 'Esc' || ev.key === 'Enter') { ev.preventDefault(); ev.stopImmediatePropagation(); rpFinish(); }
}
// (the Pause button opens the pause menu rather than skipping)
function rpClick(ev) { if (!RPLAY) return; if (!rpLive(RPLAY)) return rpFinish(true); if (rpAside(ev) || (ev.target && ev.target.closest && ev.target.closest('#bPause'))) return; ev.preventDefault(); ev.stopImmediatePropagation(); rpFinish(); }
function rpFinish(quiet) {
  const R = RPLAY; if (!R) return; RPLAY = null;
  window.removeEventListener('keydown', rpKey, true); window.removeEventListener('click', rpClick, true);
  for (const k of Object.keys(A)) if (k !== 't' && k !== 'swirl' && !(k in R.keep)) delete A[k]; // (what the replay added goes)
  Object.assign(A, R.keep);
  const v = $('v-fight'); if (v) v.classList.remove('replaying');
  rpCaption(false);
  UI.busy = R.busy;
  if (!quiet && R.done) R.done();
}
// the caption over the field: crisp at any width, so it is the page's, not the canvas's
function rpCaption(on) {
  let el = $('rpcap');
  if (!on) { if (el) el.hidden = true; return; }
  // (under the field, in the dock's place while the dock is hidden, so it covers no player or HP bar)
  const dock = document.querySelector('#v-fight .dock'); if (!dock) return;
  if (!el) { el = document.createElement('div'); el.id = 'rpcap'; el.className = 'rpcap'; el.setAttribute('role', 'status'); dock.appendChild(el); }
  const g = RPLAY.g, who = g.who && g.who !== 'line' ? memberName(g.who) + '’s ' : '';
  // (a moment no card made, a stone swept in, is named on its own)
  el.innerHTML = `<small>Play of the game</small>${g.card ? `<b>${esc(who + g.card)}</b><span>${esc(g.what)}</span>` : `<b>${esc(g.what.replace(/^./, m => m.toUpperCase()))}</b>`}<em><i class="key">Click, Space or Esc to skip</i><i class="tap">Tap to skip</i></em>`;
  el.hidden = false;
}
// one frame: advance the replay's own clock, then draw its state through the fight's drawing
function drawReplay(c, dt) {
  const R = RPLAY; if (!R) return;
  if (!rpLive(R)) { rpFinish(true); return; }
  const k = A.t - R.t0;
  if (R.step === 0 && k >= RP_PRE) { R.step = 1; R.b = rpState(R.rec.post); R.b.fx = JSON.parse(JSON.stringify(R.rec.ev)); } // (the field jumps to after the card as its events play, as in the fight)
  if (R.step === 1 && R.late && k >= R.len - RP_AFTER - .2) { R.step = 2; R.late.set(R.b); R.b.fx.push({ k: 'banner', t: R.late.t, sub: R.late.sub == null ? R.g.what : R.late.sub || undefined, small: 1 }, ...R.late.ev); }
  if (k >= R.len) { rpFinish(); return; }
  const live = B, ui = { preview: UI.preview, sel: UI.sel, why: UI.why, hit: UI.hit, kbTarget: UI.kbTarget, hover: UI.hover };
  B = R.b; UI.preview = null; UI.sel = -1; UI.why = null; UI.kbTarget = null; UI.hover = null;
  try { consumeFx(); drawFight(c, dt); rpOverlay(c, k); }
  finally { B = live; Object.assign(UI, ui); }
}
// the card over your player before the play, and the replay's tag in the corner
function rpOverlay(c, k) {
  const R = RPLAY, card = R.rec.pre.card || null, i = !card ? 0 : Math.max(0, RUN.party.findIndex(p => p.kind === card.who)), pos = PARTY_POS[i] || PARTY_POS[0];
  if (card && k < RP_PRE + .35) {
    const up = Math.min(1, k / .3), go = Math.max(0, (k - RP_PRE) / .35), d = cardDef(card);
    const x = pos.x + go * 260, y = pos.y - 170 - (1 - up) * 30 - go * 40, w = 190, h = 46;
    c.save(); c.globalAlpha = Math.min(up, 1 - go);
    rr(c, x - w / 2, y - h / 2, w, h, 6); c.fillStyle = '#efe4cc'; c.fill(); c.lineWidth = 4; c.strokeStyle = { atk: '#c94a3a', skl: '#3a6ab8', pow: '#9b5ab8', play: '#d9a33a' }[d.type] || '#8a7a66'; c.stroke();
    let fs = 24; c.font = F_DSP(fs); while (c.measureText(d.n).width > w - 16 && fs > 14) { fs--; c.font = F_DSP(fs); }
    txt(c, d.n, x, y + fs * .35, F_DSP(fs), '#21160f', 'center');
    c.restore();
  }
  c.save(); rr(c, 14, 14, 112, 30, 4); c.fillStyle = 'rgba(14,9,7,.82)'; c.fill();
  if (Math.sin(A.t * 6) > -.3) { c.fillStyle = '#ff4a3a'; c.beginPath(); c.arc(32, 29, 6, 0, Math.PI * 2); c.fill(); }
  txt(c, 'REPLAY', 46, 37, F_HUD(22), '#efe4cc'); c.restore();
}
