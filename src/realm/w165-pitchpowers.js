/* w165: powers at the Hoarfrost Pitch (issue #122, phase 6), as w153 is the Lists'. Every match on the pitch has the
   monster powers (the engine's 13-powers.js), except the kick-about wall: flow from passes and moves; each player's
   attacking power and defending power (one of two each by their kind, picked on the Pitch tab: p.scPw { att, def }, 0
   or 1; a call-up brings none); curses until half time, which the physio lifts at a stoppage for one of your changes;
   the terrace's song, which pays for the ultimate, once a match; and the situation powers (Injury Time, Back in It,
   Golden Goal, From the Spot). The CPU casts by its skill; the other clubs' players bring the pair their names pick,
   the same every time, and the team sheet shows them.
   Under the pitch, the Powers strip: the flow and the song, your player's power (Q), the ultimate (R) and a situation
   power that fits (M) in You play, Auto powers in Manage and Watch (your captain casts for your side, as a Knight
   would; on unless you switch it off, and it stays as you left it for the next match), and the physio for each
   cursed player of yours at a stoppage. This match lists every cast (✦), curse and physio.
   wScSetPw(key, role, v)   a player's pick ('' when done)
   Wraps: wPitchPlayer (wW165PitchPlayer: your pick; a call-up none), wPitchGame (wW165PitchGame: powers on, Auto
   powers as you left it), wMakePlayer and wStart (wW165MakePlayer, wW165Start: a pick for every player, old saves too),
   wElevenRow (wW165ElevenRow: the picks), wCampPitch (wW165CampPitch: a line on powers), wRenderCamp (wW165RenderCamp:
   the picks' changes), wPitchRows (wW165PitchRows: the Powers strip), wPitchSheet (wW165PitchSheet: their powers),
   wPitchLogHTML (wW165PitchLogHTML: the casts), renderHelp (wW165RenderHelp: #wPitchHowPow and #wHelpPitchPow). */

const W_SCPOW = { auto: true, keys: { pow: 'Q', ult: 'R', sit: 'M' } };
const wScPwOf = p => { const v = p && p.scPw; return { att: v && v.att === 1 ? 1 : 0, def: v && v.def === 1 ? 1 : 0 }; };

/* ---------- the players bring their picks; powers on ---------- */
const wW165PitchPlayer = wPitchPlayer;
// (your own players bring their pick; a call-up brings none; another club's player leaves it to the engine: by name)
wPitchPlayer = function (p) { const m = wW165PitchPlayer(p); if (p && p.cid) m.pw = null; else if (WG && wRoster().includes(p)) m.pw = wScPwOf(p); return m; };
const wW165PitchGame = wPitchGame;
wPitchGame = function (opts) { const o = Object.assign({ powers: true, autoPow: W_SCPOW.auto }, opts || {}); return wW165PitchGame(o); };
const wW165MakePlayer = wMakePlayer;
wMakePlayer = function (spec, from) { const p = wW165MakePlayer(spec, from); if (!p.scPw) p.scPw = { att: 0, def: 0 }; return p; };
const wW165Start = wStart;
wStart = function (save, opts) { const r = wW165Start(save, opts); if (WG) for (const p of (WG.roster || []).concat(WG.wwait || [])) p.scPw = wScPwOf(p); return r; };

/* ---------- the picks, on the Pitch tab ---------- */
function wScSetPw(k, role, v) {
  const p = typeof k === 'number' ? wPlayer(k) : null; if (!p || (role !== 'att' && role !== 'def')) return '';
  p.scPw = Object.assign(wScPwOf(p), { [role]: v === 1 ? 1 : 0 }); wSave(); return '';
}
const wScPwTitle = P => `${P.n} (${P.cost} flow): ${P.desc}`;
const wW165ElevenRow = wElevenRow;
wElevenRow = function (k, C) {
  const html = wW165ElevenRow(k, C), p = wElevenWho(k); if (!p) return html;
  const add = wElevenCu(k) ? '<small class="hint">A call-up brings no powers.</small>' : ['att', 'def'].map(r => {
    const [a, b] = [0, 1].map(alt => wSC.powOf(p.kind, r, alt)), cur = wScPwOf(p)[r];
    return `<label class="wsvl" title="${esc(`${wScPwTitle(a)} / ${wScPwTitle(b)}`)}">${r === 'att' ? 'Attacking' : 'Defending'} <select data-scpw="${r}" aria-label="${esc(p.n)}'s ${r === 'att' ? 'attacking' : 'defending'} power"><option value="0"${cur ? '' : ' selected'}>${esc(a.n)}${a.curse ? ' (curse)' : ''}</option><option value="1"${cur ? ' selected' : ''}>${esc(b.n)}${b.curse ? ' (curse)' : ''}</option></select></label>`;
  }).join(' ');
  return html.replace(/<\/div>\s*<\/li>\s*$/, `${add}</div>\n  </li>`);
};
const wW165CampPitch = wCampPitch;
wCampPitch = function (C) {
  return wW165CampPitch(C).replace('<h4>The eleven</h4>', `<p class="hint">Each of your players brings an <b>attacking power</b> and a <b>defending power</b> to the pitch, one of two each by their kind, picked here (hover for what each does). They cost flow, which passes and moves build; a curse lasts on the player it lands on until half time. Call-ups bring none.</p><h4>The eleven</h4>`);
};
const wW165RenderCamp = wRenderCamp;
wRenderCamp = function () {
  wW165RenderCamp();
  const body = $('wCampBody'); if (!body || WCAMP.tab !== 'pitch') return;
  body.querySelectorAll('[data-scpw]').forEach(s => s.onchange = () => { const k = s.closest('[data-fid]').dataset.fid; wCampSay(wScSetPw(/^\d+$/.test(k) ? +k : k, s.dataset.scpw, +s.value)); });
};

/* ---------- on the pitch: the Powers strip, Auto powers, the physio ---------- */
$('wPitchPad').insertAdjacentHTML('afterend', '<div id="wPitchPowRow" class="wccalls" hidden><div class="wccrow"><span class="wccl">Powers</span><span id="wPitchPow"></span></div></div>');
$('wPitchPowRow').addEventListener('click', e => {
  const b = e.target.closest('button'); if (!b || b.disabled || !WSC) return;
  b.blur(); let why = '';
  if (b.dataset.scpow) why = wSC.castMine(b.dataset.scpow);
  else if (b.dataset.scauto) { W_SCPOW.auto = !wSC.autoPow; wSC.autoPow = W_SCPOW.auto; }
  else if (b.dataset.scphys) why = wSC.physio(wSC.GD.you, +b.dataset.scphys);
  if (why) $('wPitchNote').textContent = why;
  wPitchRows(true);
});
let W_SCPOW_KEY = '';
function wPitchPowStrip(force) {
  const G = wSC.G, row = $('wPitchPowRow'), on = !!WSC && !WSC.over && !WSC.yard && !!G && !!G.teams && !!G.powers && !!G.powSides && G.powSides[wSC.GD.you];
  if (!on) { row.hidden = true; W_SCPOW_KEY = ''; return; }
  const s = wSC.GD.you, play = wSC.mode === 'play', F = wSC.flowRules, S = wSC.songRules, K = W_SCPOW.keys;
  const me = play ? wSC.me : -1, po = me >= 0 ? wSC.powOpt(s, me) : null, uo = wSC.ultOpts(s), u = (me >= 0 && uo.find(o => o.i === me)) || uo.find(o => o.ok) || uo[0], sits = wSC.sitOpts(s).filter(o => o.why !== 'Not the moment for it.' && o.why !== 'Once a match.');
  const curses = wSC.curses.filter(c => c.side === s), stop = wSC.stopped();
  const key = JSON.stringify([Math.floor(G.flow[s] * 4), G.song[s], G.ultUsed[s], wSC.mode, wSC.autoPow, po && [po.id, po.ok, po.why], u && [u.id, u.ok], sits.map(o => [o.id, o.ok]), curses.map(c => c.i), stop, G.subs[s]]);
  row.hidden = false; if (key === W_SCPOW_KEY && !force) return; W_SCPOW_KEY = key;
  const btn = (k, label, ok, title) => `<button class="ghost" data-scpow="${k}" ${ok ? '' : 'disabled'} title="${esc(title)}">${esc(label)}</button>`;
  let html = `<small class="hint" title="Flow: every completed pass adds to it, more in a move of three passes or more. The song: the terrace sings for moves, shots on target, saves, tackles that win the ball and goals; the ultimate takes ${S.ult}.">Flow <b>${Math.floor(G.flow[s] * 10) / 10}</b>/${F.max} · Song <b>${G.song[s]}</b>/${S.ult}${G.ultUsed[s] ? ' (ultimate used)' : ''}</small>`;
  if (play) {
    html += ' ' + (po ? btn('pow', `${K.pow}: ${po.name} (${po.cost})`, po.ok, `${po.desc}${po.why ? ` (${po.why})` : ''}`) : `<small class="hint">${me >= 0 ? 'No power for this player now.' : ''}</small>`);
    if (u) html += ' ' + btn('ult', `${K.ult}: ${u.name}`, u.ok, `${u.desc} Takes ${S.ult} of the song, once a match.${u.why ? ` (${u.why})` : ''}`);
    html += sits.map(o => ' ' + btn('sit', `${K.sit}: ${o.name} (${o.cost})`, o.ok, `${o.desc}${o.why ? ` (${o.why})` : ''}`)).join('');
  } else html += ` <button class="ghost${wSC.autoPow ? ' on' : ''}" data-scauto="1" aria-pressed="${wSC.autoPow}" title="Your captain casts your side's powers, the ultimate and the situation powers, as a Knight would">Auto powers</button>`;
  html += curses.map(c => { const p = wSC.L.pl[c.i], why = !stop ? 'at a stoppage' : G.subs[s] >= wSC.subRules.max ? 'no changes left' : ''; return ` <button class="ghost" data-scphys="${c.i}" ${why ? 'disabled' : ''} title="${esc(`${p.n} has ${c.w} (${c.n}, from ${c.by}) until half time. The physio lifts it, for one of your three changes${why ? ` (${why})` : ''}.`)}">Physio: ${esc(p.n)} (${esc(c.w)})</button>`; }).join('');
  $('wPitchPow').innerHTML = html;
}
const wW165PitchRows = wPitchRows;
wPitchRows = function (force) { wW165PitchRows(force); wPitchPowStrip(force); };
const wW165PitchBarNote = wPitchBarNote;
wPitchBarNote = function () { wW165PitchBarNote(); wPitchPowStrip(true); };

/* ---------- the team sheet and This match ---------- */
const wW165PitchSheet = wPitchSheet;
wPitchSheet = function () {
  wW165PitchSheet();
  const el = $('wPitchSheet'), S = !el.hidden && wSC.G && wSC.G.teams ? wSC.sheet(0) : null; if (!S || !S.pw) return;
  el.insertAdjacentHTML('beforeend', `<span class="wpsheetpw">Their powers: ${S.pw.map(x => `<b>${esc(x.n)}</b> ${esc(x.att)} / ${esc(x.def)}`).join('; ')}</span>`);
};
const wW165PitchLogHTML = wPitchLogHTML;
wPitchLogHTML = function () {
  const html = wW165PitchLogHTML(), G = wSC.G; if (!G || !G.casts || !G.casts.length) return html;
  const W = { pow: 'casts', ult: 'casts the ultimate', sit: 'call', curse: 'curses with', physio: 'is seen to by the physio, lifting' };
  return html.replace(/<li class="hint">No goals yet\.<\/li>/, '') + G.casts.map(c => `<li style="border-left-color:${G.teams[c.side].color}"><small>${c.min}' ✦</small> <b>${esc(c.who)}</b> (${esc(G.teams[c.side].name)}) ${W[c.k] || 'casts'} ${esc(c.n)}${c.why ? ` <small class="hint">${esc(c.why)}</small>` : ''}.</li>`).join('');
};

/* ---------- How to play ---------- */
const wScUltList = () => Object.entries(wSC.ult).map(([k, U]) => `${wKindName(k)}: ${U.n}`).join(', ');
function wPitchPowHow() {
  const F = wSC.flowRules, S = wSC.songRules;
  return `<p class="hint" id="wPitchHowPow"><b>Powers.</b> Every player brings an attacking power (cast while your side has the ball) and a defending power (while it doesn't), one of two each by their kind, picked on the Pitch tab; a call-up brings none, and another club's players bring the pair their names pick (the team sheet shows them). A power costs flow (${F.cost}, a curse ${F.curse}), the team's: every completed pass adds to it, more in a move of three passes or more (up to ${F.max}). It lasts ${wSC.powK.secs} seconds of play, one cast at a time a side (a curse counts too, for those seconds), and it is marked on the pitch: some help the whole side, some only the player who cast it (a golem nobody can knock off the ball, a harpy's header from any cross, a wraith through a tackle). A curse lands on the opponent nearest the caster, the player they mark, and lasts until half time; at a stoppage the physio can lift it, for one of your three changes. Powers work in open play: at a penalty or a shoot-out kick only From the Spot counts, and none goes on into a shoot-out. The terrace's song fills on moves of three passes and more, shots on target, saves, tackles that win the ball and goals; at ${S.ult} it pays for your ultimate, once a match, for ${wSC.powK.ult} seconds (${esc(wScUltList())}). The situation powers are the team's, once a match each, for flow, when the moment fits: ${Object.values(wSC.sit).map(x => `${x.n} (${x.desc})`).join(' ')} In You play, Q casts your player's power, R the ultimate and M a situation power that fits (the Powers strip under the pitch does the same). In Manage and Watch, Auto powers lets your captain cast for your side; the CPU casts by its skill, and every cast is in This match.</p>`;
}
const wW165RenderHelp = renderHelp;
renderHelp = function () {
  wW165RenderHelp();
  const how = $('wPitchHow'); if (how && !$('wPitchHowPow')) how.insertAdjacentHTML('beforeend', wPitchPowHow());
  const after = $('wHelpPitchGame') || $('wHelpPitchTac'); if (after && !$('wHelpPitchPow')) after.insertAdjacentHTML('afterend', `<p class="hint" id="wHelpPitchPow"><b>Soccer powers.</b> On the Pitch tab, pick each player's attacking power and defending power (one of two each by their kind). In a match they cost flow, which passes and moves build; the terrace's song pays for the ultimate, once a match; situation powers come when the moment fits; a curse lasts until half time unless the physio lifts it, for a change. Q, R and M cast in You play; Auto powers casts for you in Manage and Watch. See Soccer: how it works.</p>`);
};
