/* The play of the game, recorded (issue #126). As each card is played, playCard keeps what the field looked like just
   before it (recBegin: the card, its target, each enemy, the player, the score and the sport's field state), the fx
   events the card makes (fx() copies them while REC is open) and, when the card is done (recEnd), the field after it.
   The recording is kept in B.rec, by the card's seq (B.sc.seq, sportCardStart), only while that card is the play of
   the game or may still be credited with one later (a field goal, a stone, a boxing round, or a moment after the last
   card: B.sc.fgBy, curlBy, rdBest, last), so in practice at most three (the play of the game's, the last card's and
   one sport's source); every other recording is dropped. A moment no card made (a stone swept in) gets a recording of
   its own, with no card and no events (recMoment). finishFight copies the play of the game's
   into RUN.panel.replay, so it outlasts a reload, and ui/fight/replay-view.js plays it back. B.rec is plain JSON, for
   mid-fight saves, and its events sit under `ev`, never under a key named fx (snapBattle empties every fx key). Each
   recording is held under REC_CAP: minor events (pop-up numbers, status pops, speech) go first, then hits, then
   anything but the card's play event and the last event, always from the middle. Enemies that join during the card
   (a split, a boss's call) are in the field after it, so the replay draws them. LAB records nothing. */
const REC_CAP = { ev: 60, bytes: 8000 };
let REC = null;
function recBegin(card, tgt) {
  REC = null;
  if (LAB || !B || !B.sc || !card) return;
  const d = def(card);
  REC = { seq: 0, ev: [], pre: Object.assign({ card: { id: card.id, up: card.up ? 1 : 0, uid: card.uid, kind: d.kind, type: d.type, who: ownerOf(card) }, tgt: tgt ? tgt.uid : null }, recState()) };
}
// the field as the replay draws it (ui/fight/replay-view.js): taken before the card (pre) and after it (post)
function recState() {
  const S = B.sc, st = o => Object.assign({}, o.st || {});
  return { turn: B.turn, sport: B.sport, type: B.type, energy: B.energy, yards: B.yards, nStart: B.nStart || 0, strike: B.strike || 0,
    me: { hp: RUN ? RUN.hp : 0, max: RUN ? RUN.maxhp : 0, block: B.P.block, st: st(B.P) },
    pet: B.pet ? { kind: B.pet.kind, spooked: !!B.pet.spooked } : null, foePet: B.foePet ? { kind: B.foePet.kind } : null,
    enemies: B.enemies.map(e => ({ uid: e.uid, id: e.id, kind: e.kind, hp: e.hp, max: e.max, block: e.block, dead: !!e.dead, fled: !!e.fled, st: st(e),
      team: e.team || null, num: e.num || 0, shade: e.shade || 0, disguised: e.disguised || 0, sp: e.sp || null, intent: e.intent || null, hist: (e.hist || []).slice(-1), phase: e.phase || 0, pocket: (e.pocket || []).length })),
    hits: B.sport === 'baseball' && B.hits ? Object.assign({}, B.hits) : undefined, // (baseball's hit pips)
    engulfed: (B.engulfed || []).length, // (cards the cube holds: the replay draws only how many)
    sc: { us: S.us, them: S.them, bases: (S.bases || []).slice(), outs: S.outs, goals: S.goals, pts: S.pts, td: S.td, lances: S.lances, stones: S.stones,
      free: S.free, rounds: (S.rounds || []).slice(), rd: (S.rd || []).slice(), passes: S.passes || 0, tier: S.tier || 0, basket: !!S.basket } };
}
function recEnd() {
  const R = REC; REC = null;
  if (!R || !R.seq || !B || !B.sc) return; // (a card that never started, e.g. its toll ended the fight, has no seq)
  const rec = recTrim({ seq: R.seq, pre: R.pre, post: recState(), ev: JSON.parse(JSON.stringify(R.ev)) });
  B.rec = B.rec || {}; B.rec[R.seq] = rec;
  recPrune();
}
// what can still be (or is) the play of the game
function recPrune() {
  if (!B || !B.rec || !B.sc) return;
  const S = B.sc, keep = [S.potg, S.last, S.fgBy, S.curlBy, S.rdBest && S.rdBest.by].filter(Boolean).map(x => String(x.seq));
  for (const k of Object.keys(B.rec)) if (!keep.includes(k)) delete B.rec[k];
}
// a moment no card made (POTG_NONE, engine/sports.js): the field as it is, no card and no events; the replay shows its score
function recMoment(seq, k, n) {
  if (LAB || !B || !B.sc) return;
  const S = recState();
  if (k === 'stone') { S.sc.us -= n; S.sc.stones--; } // (taken as it is scored: the field just before, as a card's is)
  B.rec = B.rec || {}; B.rec[seq] = { seq, pre: S, post: JSON.parse(JSON.stringify(S)), ev: [], cut: 0 };
  recPrune();
}
const recOfPotg = () => (B && B.sc && B.sc.potg && B.rec && B.rec[B.sc.potg.seq]) || null;
// hold a recording under REC_CAP, dropping the least of it first; `cut` counts what was dropped
function recTrim(rec) {
  const n0 = rec.ev.length, size = e => JSON.stringify(e).length + 1;
  let sizes = rec.ev.map(size), total = JSON.stringify(Object.assign({}, rec, { ev: [], cut: 0 })).length + sizes.reduce((a, b) => a + b, 0);
  const fits = () => rec.ev.length <= REC_CAP.ev && total <= REC_CAP.bytes;
  const drop = i => { total -= sizes[i]; rec.ev.splice(i, 1); sizes.splice(i, 1); };
  for (const kinds of [['num', 'pst', 'say', 'addcard', 'sky', 'pet', 'vfx'], ['hit', 'say2', 'lunge']]) { // (never the play event)
    while (!fits()) {
      const at = rec.ev.map((e, i) => kinds.includes(e.k) ? i : -1).filter(i => i >= 0); if (!at.length) break;
      drop(at[Math.floor(at.length / 2)]);
    }
  }
  // then anything but the play event and the last, from the middle
  while (!fits()) { const at = rec.ev.map((e, i) => e.k !== 'play' && i < rec.ev.length - 1 ? i : -1).filter(i => i >= 0); if (!at.length) break; drop(at[Math.floor(at.length / 2)]); }
  if (!fits()) for (const S of [rec.pre, rec.post]) { for (const e of S.enemies) e.st = {}; S.me.st = {}; }
  rec.cut = n0 - rec.ev.length;
  return rec;
}
