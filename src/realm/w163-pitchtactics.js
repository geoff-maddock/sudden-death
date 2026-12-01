/* w163: tactics, set pieces and the read at the Hoarfrost Pitch (issue #122, phase 4).
   Your tactic: press high, sit deep or counter (wSC.tacs), picked on the Pitch tab (WG.pitch.tac, kept with the side)
   and on the bar in a match (in You play it changes at the next stoppage; the note says when). The team sheet under the
   pitch (#wPitchSheet) shows the other side's tactic and formation, their corners and penalties so far, their danger
   man, and your side's suggestion with its reason; it is drawn at the kick-off, at each whistle and at half time. How
   to play adds the tactics, what each set piece is good against, the team sheet and how the CPU reads you.
   W_PITCH_TAC: the tactic on the bar for an exhibition (the last picked; not saved).
   Wraps: wElevenMine (wW163ElevenMine: the side brings its tactic), wCampPitch (wW163CampPitch: the tactic row on the
   tab), wRenderCamp (wW163RenderCamp: its change), wPitchGame (wW163PitchGame: your tactic into the match), wPitchBarNote
   (wW163PitchBarNote: the tactic on the bar), renderHelp (wW163RenderHelp: #wHelpPitchTac, and How soccer works). */

let W_PITCH_TAC = 'counter';
const W_PITCH_TAC_WORDS = {
  press: 'Press high: the line steps up and everyone closes the ball down, anywhere. It wins the ball near their goal and pins a deep side in, but the legs go fast and the space is behind your line: a counter finds it.',
  deep: 'Sit deep: the line drops off and stays narrow, and the ball is only met near your box. Hard to break down, and it leaves a counter no space to run into, but a high press pins you in.',
  counter: 'Counter: sit back with the forwards on the last defender\'s shoulder, and the moment the ball is won, go long and early into the space. It punishes a high press, but a deep side gives it no space.',
};
const wPitchTacOf = () => WG && WG.pitch && wSC.tacs[WG.pitch.tac] ? WG.pitch.tac : 'counter';

// the side brings its tactic
const wW163ElevenMine = wElevenMine;
wElevenMine = function () { const t = wW163ElevenMine(); t.tac = wPitchTacOf(); return t; };
// the tactic row on the Pitch tab
const wW163CampPitch = wCampPitch;
wCampPitch = function (C) {
  const t = wPitchTacOf();
  return wW163CampPitch(C).replace('<h4>The eleven</h4>', `<label class="wsvl">Tactic <select data-ftac>${Object.entries(wSC.tacs).map(([k, T]) => `<option value="${k}"${t === k ? ' selected' : ''}>${esc(T.n)}</option>`).join('')}</select></label>
    <small class="hint">${esc(W_PITCH_TAC_WORDS[t])}</small><h4>The eleven</h4>`);
};
const wW163RenderCamp = wRenderCamp;
wRenderCamp = function () {
  wW163RenderCamp();
  const s = document.querySelector('#wCampBody [data-ftac]'); if (!s) return;
  s.onchange = () => { WG.pitch.tac = s.value; WG.pitch.mine = true; wSave(); wCampSay(''); };
};

// on the bar: your tactic in this match (now at a stoppage, else at the next whistle)
$('wPitchMins').closest('label').insertAdjacentHTML('beforebegin', `<label class="hint" title="Your tactic. In a match it changes at the next stoppage.">Tactic <select id="wPitchTac">${Object.entries(wSC.tacs).map(([k, T]) => `<option value="${k}">${esc(T.n)}</option>`).join('')}</select></label>`);
$('wPitchTac').addEventListener('change', e => {
  W_PITCH_TAC = e.target.value; e.target.blur();
  if (WSC && !WSC.over && wSC.G && wSC.G.teams) { const why = wSC.setTac(W_PITCH_TAC); $('wPitchNote').textContent = why || (wSC.tacNext ? `${wSC.tacs[W_PITCH_TAC].n} from the next stoppage.` : `${wSC.tacs[W_PITCH_TAC].n} now.`); wPitchSheet(); }
});
const wW163PitchGame = wPitchGame;
wPitchGame = function (opts) {
  const o = Object.assign({}, opts || {});
  // (your tactic: the side's own when it brings one, else the bar's)
  const mine = o.teams && o.teams[0] && o.teams[0].tac;
  if (!mine) { o.teams = (o.teams || wPitchTeams()).map((t, i) => i === 0 ? Object.assign({}, t, { tac: W_PITCH_TAC }) : t); }
  else W_PITCH_TAC = mine;
  const r = wW163PitchGame(o); wPitchSheet(); return r;
};
const wW163PitchBarNote = wPitchBarNote;
wPitchBarNote = function () { wW163PitchBarNote(); if (WSC && wSC.G && wSC.G.tac) $('wPitchTac').value = wSC.tacNext || wSC.G.tac[0]; else $('wPitchTac').value = W_PITCH_TAC; };

/* ---------- the team sheet ---------- */
$('wPitchCard').insertAdjacentHTML('afterend', '<div id="wPitchSheet" class="wjtcard wpsheet" hidden></div>');
function wPitchSheet() {
  const el = $('wPitchSheet'), S = WSC && wSC.G && wSC.G.teams ? wSC.sheet(0) : null;
  el.hidden = !S; if (!S) return;
  const c = S.corner, p = S.pen, nC = c.near + c.far + c.short, nP = p.left + p.centre + p.right;
  el.innerHTML = `<b class="wjtcl">Team sheet: ${esc(S.name)}</b>
    <span>Tactic: <b>${esc(S.tacN)}</b></span><span>Formation: <b>${esc(S.form)}</b></span>
    <span>Corners: ${nC ? `near ${c.near}, far ${c.far}, short ${c.short}` : 'none yet'}</span>
    <span>Penalties: ${nP ? `left ${p.left}, centre ${p.centre}, right ${p.right}` : 'none yet'}</span>
    <span>Danger man: <b>${esc(S.danger.n)}</b> (${esc(wKindName(S.danger.kind))}, ${esc(S.danger.why)})</span>
    <span class="hint">Your bench says: <b>${esc(wSC.tacs[S.suggest.tac].n)}</b>. ${esc(S.suggest.why)}</span>`;
}
const wW163OnPhase = wSC.onPhase;
// (and the bar's tactic: your side's CPU may have changed it at the whistle, in Watch)
wSC.onPhase = ph => { if (wW163OnPhase) wW163OnPhase(ph); if (WSC && UI.view === 'pitch' && ['intro', 'dead', 'break', 'over'].includes(ph)) { wPitchSheet(); if (wSC.G && wSC.G.tac) $('wPitchTac').value = wSC.tacNext || wSC.G.tac[0]; } };

const wW163RenderHelp = renderHelp;
renderHelp = function () {
  wW163RenderHelp();
  const after = $('wHelpPitchTab'); if (after && !$('wHelpPitchTac')) after.insertAdjacentHTML('afterend', `<p class="hint" id="wHelpPitchTac"><b>Soccer tactics, set pieces and the team sheet.</b> Pick a tactic on the Pitch tab, or on the bar in a match (it changes at the next stoppage): ${Object.values(W_PITCH_TAC_WORDS).map(esc).join(' ')} The team sheet under the pitch shows the other side's tactic, formation, corners, penalties and danger man, and what your bench suggests.</p>`);
  const how = $('wPitchHow'); if (how && !$('wPitchHowTac')) how.insertAdjacentHTML('beforeend', `<p class="hint" id="wPitchHowTac"><b>Tactics.</b> ${Object.values(W_PITCH_TAC_WORDS).map(esc).join(' ')} Press beats sitting deep, sitting deep beats the counter, and the counter beats the press, through the play itself; no tactic wins matches on its own.</p>
    <p class="hint"><b>What each set piece is good for.</b> A short corner is cut back along the ground to the edge of the box: no header to win, and the most shots. Near post or far post: by themselves there's little between them; their three best in the air mark the near post, and a clever side marks whichever one you keep using, so mix them. A free kick near the box: from wide, cross it (far better than a shot from that angle); in front of goal, shooting and crossing are about even, and both beat playing it short. In your own half, a long ball keeps it against a side that presses high, and short does better against a side that sits deep. A long throw into the box makes more chances than a short one.</p>
    <p class="hint"><b>The read.</b> A Squire doesn't read you. A Knight reacts to the score and the clock: behind late, it presses; ahead late, it sits deep. An Archmage also reads your habits: it marks the post your corners keep going to, its keeper guesses the side your penalties keep going, and it switches to the tactic that beats yours. Mix it up.</p>`);
};
