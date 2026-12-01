/* w161: the Hoarfrost Pitch (issue #122, phase 2). The soccer engine runs in the wSC scope (src/sc/ and
   src/realm/pitch/: a canvas in #v-pitch, and none of its names reach ours). This part gives it a view beside the
   world, laid out as the other sports' pages are: the bar with the status line under it, the pitch, the pad (a stick
   and buttons, in You play), the card for a set piece or a shoot-out kick of yours, the two sides' box scores, then
   This match (every goal and card).
   A match is the Hoarfrost Pitch's own eleven against a visiting eleven from Saltmere: two halves on the running clock
   (SET.pitchMins: 3, 4 or 6 minutes a half; 4 by default), offside on unless SET.pitchOffside is false (both on the bar
   and the Settings panel), extra time and penalties if level. Sister Hogline's GAME card has it at the top (Watch or
   You play), with the card match below it as before. Nothing is won or lost, and nothing is saved.
   Two modes on the bar (W_PITCH_MODES): Watch (the CPU plays both sides) and You play (you play Rimewatch: the keys are
   in f1-page.js, and the pad under the pitch does the same with a finger). Switching goes on with the same match.
   On a phone the scoreboard strip (w86) covers the pitch too: W_SB_VIEWS.pitch and W_SB_HTML.pitch.
   Wraps: showView (wW161ShowView: the bar), openPause (wW161OpenPause: not on the pitch), wOpenGrdCard
   (wW161OpenGrdCard: the exhibition at the top of the Hoarfrost Pitch's card), showPage (wW161ShowPage: the match
   waits while another page is up), renderHelp (wW161RenderHelp: #wHelpPitch and #wPitchHow). The Settings row goes in
   by an observer on the modal, as w88's does. */

const W_PITCH = {
  home: { kinds: ['golem', 'troll', 'dwarf', 'minotaur', 'ogre', 'werewolf', 'vampire', 'witch', 'gorgon', 'harpy', 'wraith', 'zombie', 'skeleton'], color: '#3a6ab8', light: '#e2eeff', short: 'HFP' },
  away: { city: 'saltmere', kinds: ['spider', 'gorgon', 'kobold', 'goblin', 'skeleton', 'elf', 'dwarf', 'troll', 'witch', 'harpy', 'vampire', 'werewolf', 'zombie'], color: '#c9862a', light: '#fff0d8', short: 'SAL' },
};
const W_PITCH_MODES = {
  watch: { n: 'Watch', title: 'The CPU plays both sides. Switching goes on with the same match.' },
  play: { n: 'You play', title: 'You play Rimewatch by hand: WASD to run, J to pass (hold for a through ball) or tackle, Space to shoot (hold to wind up) or slide, L to cross, Shift to press, E to switch. Let go of the keys and your player plays on.' },
};
let W_PITCH_MODE = 'play', W_PITCH_SPEED = 1;
const wPitchMins = () => wSC.rules.minsAt.includes(SET.pitchMins) ? SET.pitchMins : wSC.rules.mins;
const wPitchOffside = () => SET.pitchOffside !== false;
// the pad: with the ball and without it, [key for wSC.input, label, the key it stands for, held?]
const W_PITCH_PAD = {
  ball: [['pass', 'Pass', 'J: tap to feet, hold for a through ball', 1], ['shoot', 'Shoot', 'Space: hold to wind up, steer for the corner', 1], ['lob', 'Cross', 'L: from wide into the box, or a lofted ball', 0]],
  none: [['pass', 'Tackle', 'J: a standing tackle', 1], ['shoot', 'Slide', 'Space: a slide (late is a foul)', 1], ['press', 'Press', 'Shift, held: close the carrier down', 1], ['switch', 'Switch', 'E: the next of yours nearest the ball', 0]],
};
const W_PITCH_PICK = { near: ['Near post', 'Cross it to the near post'], far: ['Far post', 'Cross it to the far post'], short: ['Short', 'Play it short to the nearest teammate'], shoot: ['Shoot', 'Shoot at goal'], cross: ['Cross', 'Cross it into the box'], long: ['Long', 'A long ball up the pitch (a long throw up the line)'], left: ['Left', 'The left side of the goal, as you look at it'], centre: ['Centre', 'Down the middle'], right: ['Right', 'The right side of the goal, as you look at it'] };
// the match on the pitch: plain data, never saved
let WSC = null, W_PITCH_POW = 'placed', W_PITCH_EARLY = false, W_PITCH_AGAIN = null;

$('v-pitch').insertAdjacentHTML('beforebegin', `<div id="wPitchBar" class="wdbar" hidden>
  <b id="wPitchTitle">An exhibition at the Hoarfrost Pitch</b><span id="wPitchNote" class="hint wsnote"></span>
  <span id="wPitchModes" class="wgmodes" role="group" aria-label="Who plays it">${Object.entries(W_PITCH_MODES).map(([k, m]) => `<button class="ghost" data-pmode="${k}" title="${esc(m.title)}">${esc(m.n)}</button>`).join('')}</span>
  <label class="hint" title="How long a half is on the clock (shown as 45 minutes). Applies from the next match. Also on the Settings panel.">Half <select id="wPitchMins">${wSC.rules.minsAt.map(m => `<option value="${m}">${m} min</option>`).join('')}</select></label>
  <label class="hint" title="Offside: a player in the other half, beyond the ball and the last defender but one when the pass is played. Applies from the next match. Also on the Settings panel."><input type="checkbox" id="wPitchOff"> Offside</label>
  <label class="hint" id="wPitchSpeedL" title="How fast the match runs while you watch. In You play it is always 1.">Speed <select id="wPitchSpeed"><option value="1">1×</option><option value="2">2×</option><option value="4">4×</option><option value="8">8×</option></select></label>
  <button class="ghost" id="wPitchAgain">Another match</button>
  <button class="ghost" id="wPitchBack">Back to the world</button></div>`);
$('wPitchBar').addEventListener('click', e => {
  const b = e.target.closest('button'); if (!b) return;
  // (the focus doesn't stay on a bar button, where a game key could press it)
  b.blur();
  if (b.dataset.pmode) { W_PITCH_MODE = b.dataset.pmode; if (WSC && !WSC.over) wSC.setMode(W_PITCH_MODE); wPitchBarNote(); wPitchRows(); }
  // (the same kind of match again: a practice replays your eleven)
  else if (b.id === 'wPitchAgain') { if (typeof W_PITCH_AGAIN === 'function') W_PITCH_AGAIN(); else wPitchGame(); }
  else if (b.id === 'wPitchBack') wLeavePitch();
});
function wPitchSpeedSet() { const play = wSC.mode === 'play'; wSC.speed = play ? 1 : W_PITCH_SPEED; $('wPitchSpeedL').hidden = play || !WSC || !!WSC.over; $('wPitchSpeed').value = String(W_PITCH_SPEED); }
$('wPitchSpeed').addEventListener('change', e => { W_PITCH_SPEED = +e.target.value || 1; wPitchSpeedSet(); e.target.blur(); });
$('wPitchMins').addEventListener('change', e => { SET.pitchMins = +e.target.value; saveSettings(); wPitchBarNote(); e.target.blur(); });
$('wPitchOff').addEventListener('change', e => { SET.pitchOffside = !!e.target.checked; saveSettings(); wPitchBarNote(); e.target.blur(); });

// under the pitch: the pad, the card, the box score, this match, and How soccer works
$('v-pitch').insertAdjacentHTML('beforeend', `<div id="wPitchPad" class="wppad" hidden role="group" aria-label="Play">
    <div id="wPitchStick" class="wpstick" aria-label="Steer: drag"><i></i></div><div id="wPitchBtns" class="wppadb"></div></div>
  <div id="wPitchCard" class="wccalls wscoach" hidden><div class="wccrow"><span class="wccl" id="wPitchCardL">Your pick</span><span id="wPitchCardB"></span></div></div>
  <h4 class="wsh">Box score</h4><div id="wPitchBox" class="wcbox"></div>
  <h4 class="wsh">This match</h4><ol id="wPitchLog" class="wglog wslog"></ol>
  <p class="hint wghowlink">How soccer works here: the halves, passing and the move, shots and keepers, tackles, offside and the restarts. <button class="ghost" id="wPitchHowBtn">How to play soccer</button> <small>The match waits while you read.</small></p>`);
$('wPitchHowBtn').addEventListener('click', () => { showPage('help'); const h = $('wPitchHow'); if (h) h.scrollIntoView({ block: 'start' }); });

// the pad's buttons: held ones (pass, shoot, press) send down and up; the rest are a tap
const W_PITCH_HELD = new Set();
function wPitchPadUp(k) { if (W_PITCH_HELD.delete(k)) wSC.input({ [k]: false }); }
function wPitchPadRelease() { for (const k of [...W_PITCH_HELD]) wPitchPadUp(k); wSC.input({ steer: [0, 0] }); }
$('wPitchBtns').addEventListener('pointerdown', e => {
  const b = e.target.closest('[data-ppad]'); if (!b) return;
  e.preventDefault();
  const k = b.dataset.ppad;
  if (b.dataset.hold) { wSC.input({ [k]: true }); W_PITCH_HELD.add(k); try { b.setPointerCapture(e.pointerId); } catch (er) { /* a synthetic press */ } }
  else if (k === 'lob') wSC.input({ lob: true });
  else wSC.input({ act: k });
});
for (const ev of ['pointerup', 'pointercancel', 'lostpointercapture']) $('wPitchBtns').addEventListener(ev, e => { const b = e.target.closest('[data-ppad]'); if (b && b.dataset.hold) wPitchPadUp(b.dataset.ppad); });
// the stick: a drag from its middle is the way to steer (a little way out does nothing)
const W_PITCH_STICK = { id: null };
function wPitchStickAt(e) {
  const r = $('wPitchStick').getBoundingClientRect(), dx = (e.clientX - (r.left + r.width / 2)) / (r.width / 2), dy = (e.clientY - (r.top + r.height / 2)) / (r.height / 2), n = Math.hypot(dx, dy);
  const v = n < .2 ? [0, 0] : [dx / Math.max(1, n), dy / Math.max(1, n)];
  $('wPitchStick').firstChild.style.transform = `translate(${v[0] * 26}px,${v[1] * 26}px)`;
  wSC.input({ steer: v });
}
$('wPitchStick').addEventListener('pointerdown', e => { e.preventDefault(); W_PITCH_STICK.id = e.pointerId; try { $('wPitchStick').setPointerCapture(e.pointerId); } catch (er) { /* synthetic */ } wPitchStickAt(e); });
$('wPitchStick').addEventListener('pointermove', e => { if (W_PITCH_STICK.id === e.pointerId) wPitchStickAt(e); });
for (const ev of ['pointerup', 'pointercancel', 'lostpointercapture']) $('wPitchStick').addEventListener(ev, e => { if (W_PITCH_STICK.id !== e.pointerId) return; W_PITCH_STICK.id = null; $('wPitchStick').firstChild.style.transform = ''; wSC.input({ steer: [0, 0] }); });
// the pad for whether you have the ball (a pass of yours on its way counts). Drawn again only when that changes
function wPitchPad() {
  const pad = $('wPitchPad'), show = !!WSC && !WSC.over && wSC.mode === 'play';
  if (!show && !pad.hidden) wPitchPadRelease();
  pad.hidden = !show; if (!show) return;
  const L = wSC.L, B = L && L.ball, side = B && (B.st === 'feet' && B.h === wSC.me || (B.st === 'free' && B.k === 'pass' && B.to === wSC.me)) ? 'ball' : 'none';
  if (pad.dataset.side === side) return;
  for (const k of [...W_PITCH_HELD]) wPitchPadUp(k);
  pad.dataset.side = side;
  $('wPitchBtns').innerHTML = W_PITCH_PAD[side].map(([k, n, key, hold]) => `<button class="ghost" data-ppad="${k}" ${hold ? 'data-hold="1"' : ''} data-key="${esc(key.split(/[,:]/)[0])}" title="${esc(key)}">${esc(n)}</button>`).join('');
}
// the card: a set piece of yours waiting, or your kick or dive in the shoot-out
$('wPitchCardB').addEventListener('click', e => {
  const b = e.target.closest('button'); if (!b || !WSC) return;
  const d = b.dataset; let why = '';
  if (d.ppow) { W_PITCH_POW = d.ppow; return wPitchRows(true); }
  if (d.pearly) { W_PITCH_EARLY = d.pearly === '1'; return wPitchRows(true); }
  if (d.ppick) why = wSC.choose({ pick: d.ppick, pow: W_PITCH_POW });
  else if (d.psoaim) why = wSC.soPick({ aim: d.psoaim, pow: W_PITCH_POW });
  else if (d.psodive) why = wSC.soPick({ dive: d.psodive, early: W_PITCH_EARLY });
  if (why) $('wPitchNote').textContent = why;
  wPitchRows(true);
});
let W_PITCH_CARDKEY = '';
function wPitchRows(force) {
  const C = WSC && !WSC.over ? wSC.choice : null, S = WSC && !WSC.over ? wSC.so : null, wait = S && S.wait;
  const key = C ? 'c:' + C.k : wait ? 's:' + wait : '';
  $('wPitchCard').hidden = !key; if (!key) { W_PITCH_CARDKEY = ''; return; }
  if (key === W_PITCH_CARDKEY && !force) return; W_PITCH_CARDKEY = key;
  const btn = (attr, k, on) => `<button class="ghost${on ? ' on' : ''}" ${attr}="${k}" title="${esc((W_PITCH_PICK[k] || [k, k])[1])}">${esc((W_PITCH_PICK[k] || [k])[0])}</button>`;
  const pow = `<span class="wpcpow">${['placed', 'blast'].map(p => `<button class="ghost${W_PITCH_POW === p ? ' on' : ''}" data-ppow="${p}" title="${p === 'placed' ? 'Placed: surer to hit the target, easier to save if the keeper guesses right' : 'Blast: harder to save, more likely to miss'}">${p === 'placed' ? 'Placed' : 'Blast'}</button>`).join(' ')}</span>`;
  if (C) {
    const W = { corner: 'Your corner', free: 'Your free kick', throw: 'Your throw-in', penalty: 'Your penalty' };
    $('wPitchCardL').textContent = W[C.k] || 'Your pick';
    $('wPitchCardB').innerHTML = C.opts.map(k => btn(C.k === 'penalty' ? 'data-ppick' : 'data-ppick', k)).join(' ') + (C.k === 'penalty' ? ` ${pow} <small class="hint">The keeper guesses a side.</small>` : ' <small class="hint">The game waits for you.</small>');
    return;
  }
  if (wait === 'kick') { $('wPitchCardL').textContent = 'Your kick'; $('wPitchCardB').innerHTML = ['left', 'centre', 'right'].map(k => btn('data-psoaim', k)).join(' ') + ` ${pow} <small class="hint">Or swipe on the pitch: up or down for the side, long for a blast.</small>`; return; }
  $('wPitchCardL').textContent = 'Your dive';
  $('wPitchCardB').innerHTML = ['left', 'centre', 'right'].map(k => btn('data-psodive', k)).join(' ') + ` <span class="wpcpow"><button class="ghost${!W_PITCH_EARLY ? ' on' : ''}" data-pearly="0" title="Late: you see more of the kick, but cover less">Late</button> <button class="ghost${W_PITCH_EARLY ? ' on' : ''}" data-pearly="1" title="Early: you cover more if you guess right, but the kicker may see you go">Early</button></span> <small class="hint">Or swipe: up or down for the side, long to go early.</small>`;
}
// (kept up a few times a second while a match is on the pitch, and stopped when it's left)
let W_PITCH_TICK = 0;
function wPitchTick(on) { clearInterval(W_PITCH_TICK); W_PITCH_TICK = on ? setInterval(() => { if (WSC && UI.view === 'pitch') { wPitchPad(); wPitchRows(); } }, 120) : 0; }

function wPitchTeams() {
  const g = W_GRDS.find(x => x.id === 'g_sheet'), H = W_PITCH.home, A = W_PITCH.away, used = new Set();
  return [Object.assign({ name: wGrdClub(g) }, H), Object.assign({ name: `${W_GRD_CITY[A.city]} ${SPORT_NAME.soccer} Club` }, A)].map(t => ({
    name: t.name, short: t.short, color: t.color, light: t.light, roster: t.kinds.map((kind, i) => ({ n: wRinkName(kind, used), kind, num: i + 1 })),
  }));
}
/* one match on the pitch. opts: { teams, mins, offside, seed, mode, title, skill } (the half length, offside and the
   mode on the bar when not given) */
function wPitchGame(opts) {
  const o = opts || {};
  WSC = { over: null }; wPitchTick(true); W_PITCH_CARDKEY = ''; W_PITCH_AGAIN = typeof o.again === 'function' ? o.again : null;
  $('wPitchTitle').textContent = o.title || 'An exhibition at the Hoarfrost Pitch';
  if (o.mode) W_PITCH_MODE = o.mode;
  wSC.start({ teams: o.teams || wPitchTeams(), mins: o.mins || wPitchMins(), offside: o.offside == null ? wPitchOffside() : !!o.offside, seed: o.seed, mode: W_PITCH_MODE, skill: o.skill == null ? 1 : o.skill, habits: o.habits, powers: o.powers, autoPow: o.autoPow, ground: o.ground });
  showView('pitch');
  wPitchBarNote(); wPitchRows(); wPitchBox();
}
function wPitchBarNote() {
  if (!WSC) return;
  const G = wSC.G, mode = WSC.over ? W_PITCH_MODE : wSC.mode || W_PITCH_MODE;
  for (const b of $('wPitchModes').querySelectorAll('button')) { b.classList.toggle('on', b.dataset.pmode === mode); b.setAttribute('aria-pressed', b.dataset.pmode === mode); }
  $('wPitchPad').dataset.side = ''; wPitchPad(); wPitchSpeedSet();
  $('wPitchNote').textContent = WSC.over ? wSC.msg : !G || !G.teams ? '' : mode === 'play'
    ? `You play ${G.teams[0].name}: WASD to run, J to pass (hold for a through ball), Space to shoot (hold to wind up, steer for the corner), L to cross. Without the ball: J tackles, Space slides, Shift presses, E switches.`
    : `${G.teams[0].name} against ${G.teams[1].name}: two halves of ${G.mins} minutes${G.offside ? '' : ', offside off'}. Level at full time, extra time (the next goal wins), then penalties. An exhibition: nothing is won or lost.`;
  // (the half and offside on the bar apply from the next match: this one keeps its own)
  if (!WSC.over && G && G.teams && (G.mins !== wPitchMins() || G.offside !== wPitchOffside())) $('wPitchNote').textContent += ` From the next match: halves of ${wPitchMins()} minutes, offside ${wPitchOffside() ? 'on' : 'off'}.`;
  $('wPitchMins').value = String(wPitchMins()); $('wPitchOff').checked = wPitchOffside();
}
// the box score under the pitch: each side's eleven, and the team's totals
function wPitchBox() {
  const G = wSC.G; if (!G || !G.teams || !G.stat) { $('wPitchBox').innerHTML = ''; $('wPitchLog').innerHTML = ''; return; }
  const keys = [['g', 'G', 'Goals'], ['a', 'A', 'Assists'], ['sh', 'Sh', 'Shots'], ['sot', 'SoT', 'Shots on target'], ['pa', 'Pa', 'Passes completed'], ['tk', 'Tk', 'Tackles won'], ['int', 'Int', 'Passes cut out'], ['fo', 'Fo', 'Fouls'], ['sv', 'Sv', 'Saves']];
  $('wPitchBox').innerHTML = G.teams.map((T, s) => {
    // (everyone who played: the eleven on now, and those who came off, marked)
    const F = wSC.forms[T.form], log = G.subLog || [], offK = ri => { const e = log.find(e => e.side === s && e.off === ri); return e ? e.k : -1; };
    const rows = G.lineup[s].map((ri, k) => ({ ri, pos: F[k][0], m: T.roster[ri], b: G.stat[s][ri], tag: (log.find(e => e.side === s && e.on === ri) || {}).min }))
      .concat((G.subOff ? G.subOff[s] : []).map(ri => ({ ri, pos: offK(ri) >= 0 ? F[offK(ri)][0] : '', m: T.roster[ri], b: G.stat[s][ri], off: (log.find(e => e.side === s && e.off === ri) || {}).min })));
    const tot = {}; for (const [k] of keys) tot[k] = rows.reduce((a, r) => a + r.b[k], 0);
    const card = b => b.rc ? ' · sent off' : b.yc ? ' · booked' : '';
    return `<div style="overflow-x:auto;max-width:100%"><table class="wrpow wcboxt"><caption>${esc(T.name)}</caption><tr><th>Player</th>${keys.map(([, h, t]) => `<th title="${t}">${h}</th>`).join('')}</tr>${rows.map(r => `<tr><td>${esc(r.m.n)} <small>${esc(r.pos)} · ${esc(wKindName(r.m.kind))}${card(r.b)}${r.off != null ? ` · off ${r.off}'` : r.tag != null ? ` · on ${r.tag}'` : ''}</small></td>${keys.map(([k]) => `<td>${r.b[k] || ''}</td>`).join('')}</tr>`).join('')}<tr><td><b>Team</b></td>${keys.map(([k]) => `<td><b>${tot[k]}</b></td>`).join('')}</tr></table></div>`;
  }).join('');
  $('wPitchLog').innerHTML = wPitchLogHTML();
}
// every goal and card so far, oldest first
function wPitchLogHTML() {
  const G = wSC.G, log = (G.log || []).filter(e => e.k === 'goal' || e.k === 'card'); if (!log.length) return '<li class="hint">No goals yet.</li>';
  const sc = [0, 0], who = (s, ri) => ri == null ? '' : esc(G.teams[s].roster[ri].n);
  return log.map(e => { const T = G.teams[e.side];
    if (e.k === 'card') return `<li style="border-left-color:${T.color}"><small>${e.min}'</small> ${e.card === 'r' ? (e.second ? 'A second yellow, and a red,' : 'A red card') : 'A yellow card'} for <b>${who(e.side, e.ri)}</b> (${esc(T.name)})${e.why ? `: ${esc(e.why)}` : ''}.</li>`;
    sc[e.side]++; return `<li style="border-left-color:${T.color}"><small>${e.min}' · ${sc[0]}–${sc[1]}</small> <b>${e.own ? 'An own goal' : who(e.side, e.ri)}</b> for ${esc(T.name)}${e.assist != null ? `, from ${who(e.side, e.assist)}` : ''}.</li>`; }).join('');
}
function wLeavePitch() {
  wPitchPadRelease(); wPitchTick(false);
  WSC = null; wSC.pause(false);
  if (WG) showView('world');
  else { wSC.hide(); showScreen('title'); renderTitle(); }
}
wSC.onPhase = ph => { if (WSC && UI.view === 'pitch') { if (['dead', 'break', 'so', 'over'].includes(ph)) wPitchBox(); wPitchRows(); } };
wSC.onOver = s => { if (WSC) { WSC.over = s; wPitchBarNote(); wPitchBox(); wPitchPad(); wPitchRows(); } };

// the scoreboard strip on a phone (w86): both sides and the score, the period and the clock, and the move
W_SB_VIEWS.pitch = 'wSbPitch';
W_SB_HTML.pitch = function () {
  const G = wSC.G; if (!G || !G.teams) return '';
  const over = wSC.phase === 'over', live = wSC.phase === 'live', L = wSC.L, mv = L && L.move && L.move.side === G.poss ? L.move.n : 0;
  const mid = over ? 'Final' : G.so ? `Penalties ${wSC.soGoals()[0]}–${wSC.soGoals()[1]}` : `${wSC.periodName()} ${wSC.clockText()}`;
  const S = wSC.shownScore || G.score;
  return wSbSide(G.teams[0].name, G.teams[0].color, S[0], live && G.poss === 0, `<small>Shots ${G.shots[0]}</small>`) + `<div class="wsbmid"><b>${esc(mid)}</b><small>${over ? '' : mv ? `Move ${mv}` : ''}</small></div>` + wSbSide(G.teams[1].name, G.teams[1].color, S[1], live && G.poss === 1, `<small>Shots ${G.shots[1]}</small>`);
};

const wW161ShowView = showView;
showView = function (v) {
  wW161ShowView(v);
  $('wPitchBar').hidden = v !== 'pitch';
  if (v === 'pitch') $('runbar').hidden = true;
};
const wW161OpenPause = openPause;
openPause = function () { if (UI.view === 'pitch') return; return wW161OpenPause.apply(this, arguments); };
const wW161ShowPage = showPage;
showPage = function (p) {
  wW161ShowPage(p);
  if (WSC && UI.view === 'pitch') wSC.pause(p !== 'play');
};

// Sister Hogline's GAME: the real thing on the snow at the top of her card (Watch or You play), the card match below it
const wW161OpenGrdCard = wOpenGrdCard;
wOpenGrdCard = function (id, msg) {
  const r = wW161OpenGrdCard.apply(this, arguments);
  if (id !== 'g_sheet') return r;
  const box = $('modalBox'), head = box && box.querySelector('header'); if (!head || $('wPitchCardGo')) return r;
  head.insertAdjacentHTML('afterend', `<div id="wPitchCardGo" class="wbcl wpgo"><span class="wbsw" style="background:#3a6ab8"></span><div><b>Soccer on the pitch</b><small>Eleven a side on the snow, Rimewatch against Saltmere: two halves of ${wPitchMins()} minutes, extra time and penalties if level. An exhibition: nothing is won or lost, and no squad is needed.</small></div>
    <div class="row"><button class="ghost" data-pgo="watch">Watch</button> <button class="btn" data-pgo="play">You play</button></div></div>`);
  box.querySelectorAll('[data-pgo]').forEach(b => b.onclick = () => { const c = box.querySelector('[data-close]'); if (c) c.click(); wPitchGame({ mode: b.dataset.pgo }); });
  return r;
};
(() => { const K = DB.chars.gk_sheet; if (K && K.topics.game) K.topics.game.t += ' Or play it for real, out on the snow, eleven a side: it is on the card.'; })();

// the Settings panel: the half length and offside, under the rest (put back whenever the panel draws itself again)
function wPitchSetRow() {
  const g = document.querySelector('#modalBox .setgrid'); if (!g || $('sPitchMins')) return;
  g.insertAdjacentHTML('beforeend', `<label class="rng"><span>Soccer half length (from the next match)</span><select id="sPitchMins">${wSC.rules.minsAt.map(m => `<option value="${m}" ${wPitchMins() === m ? 'selected' : ''}>${m} minutes</option>`).join('')}</select></label>
    <label class="rng"><span>Soccer offside (from the next match)</span><select id="sPitchOff"><option value="1" ${wPitchOffside() ? 'selected' : ''}>On</option><option value="0" ${wPitchOffside() ? '' : 'selected'}>Off</option></select></label>`);
  $('sPitchMins').onchange = e => { SET.pitchMins = +e.target.value; saveSettings(); if (WSC) wPitchBarNote(); };
  $('sPitchOff').onchange = e => { SET.pitchOffside = e.target.value === '1'; saveSettings(); if (WSC) wPitchBarNote(); };
}
new MutationObserver(wPitchSetRow).observe($('modalBox'), { childList: true });

// How to play: Soccer, how it works
function wPitchHowHTML() {
  const R = wSC.rules, H = wSC.hands;
  return `<p class="hint">A match is eleven a side, two halves on a running clock shown as 0' to 90' (${R.mins} minutes a half unless you change it in Settings: ${R.minsAt.join(', ')}). The clock runs through every stoppage. Level at full time, it goes to <b>extra time</b>: one period, shown 90' to 120', and the first goal wins it (a golden goal). Still level, a <b>penalty shoot-out</b>: five kicks each, ended early when one side can't catch up, then one each until it's settled. A match never ends level.</p>
  <p class="hint"><b>Pass and move.</b> Every completed pass adds to the <b>move</b>, counted on the scoreboard. A shot from a move of three passes or more is more accurate, and a move that switched the play from one side of the pitch to the other leaves the keeper less set. A turnover or a dead ball ends the move.</p>
  <p class="hint"><b>The ball</b> is at a player's feet, rolling on the snow, or in the air. Whoever reaches a loose ball first has it, and two who arrive together contest it on touch and size. A pass that runs close to a defender can be cut out. The first touch settles it, or a poor one knocks it loose.</p>
  <p class="hint"><b>Shots and keepers.</b> A shot can be blocked, go wide or over (a goal kick), be saved, or go in. The keeper follows the ball a moment late, so a ball across the box and a quick shot finds them out of place. A save is held, pushed round the post (a corner), or comes loose as a rebound. Headers come from crosses.</p>
  <p class="hint"><b>Tackles and fouls.</b> A standing tackle is safe but often misses. A slide wins the ball more often, but a late one (from behind, or by a tired player) is a foul: a free kick, or a <b>penalty</b> in the box. A bad foul is a yellow card; two yellows are a red, and a red card means the side plays a man short for the rest of the match.</p>
  <p class="hint"><b>Offside.</b> A player is offside if, when the pass is played, they are in the other half, beyond the ball and beyond the last defender but one (usually the keeper is one of the two). It gives the other side a free kick. Not from a throw-in, a goal kick or a corner. It can be switched off on the bar or in Settings.</p>
  <p class="hint"><b>Restarts.</b> A kick-off after a goal and at the start of each half. Over the touchline, a throw-in to the side that didn't touch it last. Over the goal line, a goal kick if the attackers touched it last, a corner if the defenders did. Free kicks and penalties for fouls. Time is added for a penalty given as the half ends.</p>
  <p class="hint"><b>Playing it by hand.</b> Pick <b>You play</b> on the bar to play Rimewatch. You play whoever has the ball, and without it the player nearest the ball (marked) until you switch. The keeper is never yours. <b>WASD</b> or the arrows to run. <b>J</b> passes: a tap to feet, to the teammate most the way you're steering; hold it for a <b>through ball</b> into the space ahead of them, further the longer you hold. While you hold, the runs your teammates are making show as faint lines, sooner for a player with good vision. <b>Space</b> shoots: hold to wind up (more power, less accuracy), and the way you steer as you let go picks the corner. <b>L</b> crosses from wide in the final third, or lofts the ball the way you steer. Without the ball: <b>J</b> is a standing tackle, <b>Space</b> a slide, <b>Shift</b> held presses (and tires you), <b>E</b> switches. Leave the keys for ${H.idle} seconds and your player plays on by themselves. On a phone, the stick and buttons under the pitch do the same.</p>
  <p class="hint"><b>Set pieces.</b> In You play, a corner, free kick, throw-in or penalty of yours stops the game on a small card until you pick: near post, far post or short for a corner; shoot, cross or short for a free kick in their half (short or long in your own); short or long for a throw-in; a side and a power for a penalty, against a keeper who guesses.</p>
  <p class="hint"><b>Penalties and the shoot-out.</b> The kicker picks a side (left, centre or right, as they look at the goal) and a power: <b>placed</b> is surer to hit the target, a <b>blast</b> harder to save. The keeper picks a way to dive, <b>early</b> or <b>late</b>: an early dive that's right reaches the corner and saves far more often, but a kicker who sees it go may put it the other way (a clever kicker more often); a late dive is safer and saves less. Staying in the centre is never early.</p><p class="hint"> In You play you take your side's kicks and dive for theirs, on the card or with a swipe on the pitch (up or down for the side; a long swipe is a blast, or an early dive).</p>
  <p class="hint"><b>The CPU.</b> Three skills: a Squire plays to feet, shoots from anywhere and chases the ball; a Knight plays through balls, keeps its shape and presses high when ahead; an Archmage also switches play, picks its shots, cuts out passing lanes and saves its legs for the last half hour, and its side plays a little sharper all match (a few more shots on target, its passes a little harder to cut out, its keeper a little surer). In the Umbral a Lich coaches the Nadir: an Archmage's game, with surer feet and hands again.</p>
  <p class="hint"><b>Speed.</b> In Watch, Speed on the bar runs the match at 2, 4 or 8 times; You play is always at 1.</p>`;
}
const wW161RenderHelp = renderHelp;
renderHelp = function () {
  wW161RenderHelp();
  const h = $('wHelp'); if (!h || $('wHelpPitch') || !$('wHelpGrounds')) return;
  const after = $('wHelpLists') || $('wHelpRink') || [...h.querySelectorAll('[id^="wHelpG"]')].pop();
  h.insertAdjacentHTML('beforeend', `<section id="wPitchHow" class="wghelp"><h3>Soccer: how it works</h3>${wPitchHowHTML()}</section>`);
  after.insertAdjacentHTML('afterend', `<p class="hint" id="wHelpPitch"><b>Real soccer.</b> The Hoarfrost Pitch plays soccer on the snow itself now, eleven a side. Ask Sister Hogline for a GAME: the real thing is at the top of her card (Watch, or You play), and the card match is still below it. Two halves of ${wSC.rules.mins} minutes on a running clock, extra time and penalties if level (see Soccer: how it works). It is an exhibition: nothing is won or lost.</p>`);
};
