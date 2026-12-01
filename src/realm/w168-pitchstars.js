/* w168: superstars at the Hoarfrost Pitch (issue #122, phase 9), the Realm's side of src/realm/pitch/f0-stars.js, as
   w156 is the Lists'. Each of the six superstars has a soccer kind there: ratings, size and nerve, two attacking and two
   defending powers (one a curse), and an ultimate. The rest follows by itself: wScOf seeds p.sc from the kind, the
   Pitch tab offers the two picks of each pair (w165), the Powers strip lists the power and the ultimate, the team sheet
   names them, and a superstar on the pitch is drawn as itself (08-draw.js, with the superstars' figures from
   src/realm/stars/s1-figures.js).
   What this part adds:
   - A superstar signed before this part had no soccer kind, so their p.sc was seeded as an average player's. Once,
     when the journey is next loaded, it is made again from their own kind and grown to their level (p.sc.st marks it
     done; a superstar made from now on has it from the start). Gear is untouched: it never changed the ratings.
   - How to play: #wHelpPitchStars, each superstar's game at the Pitch; and a line in Soccer: how it works
     (#wPitchHowStars).
   The redeemed Umbral champions (u9-redeemed.js) are league kinds, so soccer already knows them, with their kind's
   powers; none has the Pitch for a home yet (their own ultimates are in their own sports), so they are not superstars
   here (W_STARS only).
   wPitchStarFix(p)   true when p's ratings were made again
   Wraps: wMakePlayer (wW168MakePlayer: the mark), wStart (wW168Start: older saves), renderHelp (wW168RenderHelp). */

const wPitchStarKind = k => W_STARS.some(s => s.kind === k) && Object.prototype.hasOwnProperty.call(wSC.pows, k);
function wPitchStarFix(p) {
  if (!p || !wPitchStarKind(p.kind) || (p.sc && (p.sc.st || p.sc.plain))) return false;
  const had = !!p.sc;
  delete p.sc; const b = wScOf(p); b.st = 1;
  return had;
}
const wW168MakePlayer = wMakePlayer;
wMakePlayer = function (spec, from) { const p = wW168MakePlayer.apply(this, arguments); if (p && wPitchStarKind(p.kind)) { const b = wScOf(p); if (b) b.st = 1; } return p; };
const wW168Start = wStart;
wStart = function (save, opts) {
  const r = wW168Start(save, opts);
  // (ratings made again: the coach picks the eleven again from your roster, unless you set it yourself)
  if (WG) { let n = 0; for (const p of (WG.roster || []).concat(WG.wwait || [])) if (wPitchStarFix(p)) n++; if (n && WG.pitch && !WG.pitch.mine) { wElevenAutoPick(WG.pitch); wElevenSync(); } if (n && save) wSave(); }
  return r;
};

/* ---------- How to play ---------- */
const W_SCSTAR_WORD = { pace: 'pace', touch: 'touch', pass: 'passing', vision: 'vision', shoot: 'shooting', tackle: 'tackling', head: 'heading', keep: 'keeping', stam: 'stamina' };
function wPitchStarLine(s) {
  const P = wSC.pows[s.kind], U = wSC.ult[s.kind], r = wSC.rate(s.kind), top = wSC.stats.slice().sort((a, b) => r[b] - r[a]).slice(0, 2).map(k => W_SCSTAR_WORD[k]);
  return `<b>The ${esc(s.n)}</b> (${esc(top.join(' and '))}): ${esc(P.att[0].n)} or ${esc(P.att[1].n)} with the ball, ${esc(P.def[0].n)} or ${esc(P.def[1].n)} without it, and ${esc(U.n)}. ${esc(U.desc)}`;
}
const wPitchStarsAll = () => W_STARS.filter(s => s.kind && wPitchStarKind(s.kind));
const wW168RenderHelp = renderHelp;
renderHelp = function () {
  wW168RenderHelp();
  const how = $('wPitchHow'); if (how && !$('wPitchHowStars')) how.insertAdjacentHTML('beforeend', `<p class="hint" id="wPitchHowStars"><b>Superstars at the Pitch.</b> A superstar on your team plays soccer as its own kind: its own ratings, two attacking powers and two defending powers to pick from on the Pitch tab (one of the defending ones lays a curse), and an ultimate of its own. A superstar's powers are stronger than a league kind's and a flow cheaper, and its defending power lasts half as long again. ${wPitchStarsAll().map(wPitchStarLine).join(' ')}</p>`);
  const after = $('wHelpPitchGround') || $('wHelpPitchKit'); if (after && !$('wHelpPitchStars')) after.insertAdjacentHTML('afterend', `<p class="hint" id="wHelpPitchStars"><b>Superstars at the Pitch.</b> A superstar on your team plays soccer as its own kind: its own ratings on the Stats tab, two attacking and two defending powers to pick from on the Pitch tab, and an ultimate. ${wPitchStarsAll().map(s => `The ${esc(s.n)}: ${esc(wSC.ult[s.kind].n)}.`).join(' ')}</p>`);
};
