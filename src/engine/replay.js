/* The play of the game, recorded (issue #126). As each card is played, playCard keeps what the field looked like just
   before it (recBegin: the card, its target, each enemy, the player, the score and the sport's field state) and the fx
   events the card makes (fx() copies them while REC is open), until the card is done (recEnd). The recording is kept
   in B.rec, by the card's seq (B.sc.seq, sportCardStart), only while that card is the play of the game or may still
   be credited with one later (a field goal, a stone, a boxing round, or a moment after the last card: B.sc.fgBy,
   curlBy, rdBest, last); every other recording is dropped. finishFight copies the play of the game's into
   RUN.panel.replay, so it outlasts a reload. B.rec is plain JSON, for mid-fight saves, and its events sit under `ev`,
   never under a key named fx (snapBattle empties every fx key). Each recording is held under REC_CAP: minor events
   (pop-up numbers, status pops, speech) go first, then hits, then anything, always from the middle. LAB records nothing. */
const REC_CAP = { ev: 60, bytes: 6000 };
let REC = null;
function recBegin(card, tgt) {
  REC = null;
  if (LAB || !B || !B.sc || !card) return;
  const S = B.sc, d = def(card), st = o => Object.assign({}, o.st || {});
  REC = { seq: 0, ev: [], pre: {
    card: { id: card.id, up: card.up ? 1 : 0, uid: card.uid, kind: d.kind, who: ownerOf(card) }, tgt: tgt ? tgt.uid : null,
    turn: B.turn, sport: B.sport, energy: B.energy, yards: B.yards, nStart: B.nStart || 0,
    me: { hp: RUN ? RUN.hp : 0, max: RUN ? RUN.maxhp : 0, block: B.P.block, st: st(B.P) },
    enemies: B.enemies.map(e => ({ uid: e.uid, id: e.id, kind: e.kind, hp: e.hp, max: e.max, block: e.block, dead: !!e.dead, fled: !!e.fled, st: st(e) })),
    sc: { us: S.us, them: S.them, bases: (S.bases || []).slice(), outs: S.outs, goals: S.goals, pts: S.pts, td: S.td, lances: S.lances, stones: S.stones,
      free: S.free, rounds: (S.rounds || []).slice(), rd: (S.rd || []).slice(), passes: S.passes || 0, tier: S.tier || 0 } } };
}
function recEnd() {
  const R = REC; REC = null;
  if (!R || !R.seq || !B || !B.sc) return; // (a card that never started, e.g. its toll ended the fight, has no seq)
  const rec = recTrim({ seq: R.seq, pre: R.pre, ev: JSON.parse(JSON.stringify(R.ev)) });
  B.rec = B.rec || {}; B.rec[R.seq] = rec;
  recPrune();
}
// what can still be (or is) the play of the game
function recPrune() {
  if (!B || !B.rec || !B.sc) return;
  const S = B.sc, keep = [S.potg, S.last, S.fgBy, S.curlBy, S.rdBest && S.rdBest.by].filter(Boolean).map(x => String(x.seq));
  for (const k of Object.keys(B.rec)) if (!keep.includes(k)) delete B.rec[k];
}
const recOfPotg = () => (B && B.sc && B.sc.potg && B.rec && B.rec[B.sc.potg.seq]) || null;
// hold a recording under REC_CAP, dropping the least of it first; `cut` counts what was dropped
function recTrim(rec) {
  const n0 = rec.ev.length, size = e => JSON.stringify(e).length + 1;
  let sizes = rec.ev.map(size), total = JSON.stringify(Object.assign({}, rec, { ev: [], cut: 0 })).length + sizes.reduce((a, b) => a + b, 0);
  const fits = () => rec.ev.length <= REC_CAP.ev && total <= REC_CAP.bytes;
  const drop = i => { total -= sizes[i]; rec.ev.splice(i, 1); sizes.splice(i, 1); };
  for (const kinds of [['num', 'pst', 'say', 'addcard', 'sky', 'pet', 'vfx'], ['hit', 'say2', 'lunge']]) {
    while (!fits()) {
      const at = rec.ev.map((e, i) => kinds.includes(e.k) ? i : -1).filter(i => i >= 0); if (!at.length) break;
      drop(at[Math.floor(at.length / 2)]);
    }
  }
  while (!fits() && rec.ev.length > 1) drop(Math.max(1, Math.floor(rec.ev.length / 2))); // (the card's start and its last events stay)
  if (!fits()) { for (const e of rec.pre.enemies) e.st = {}; rec.pre.me.st = {}; }
  rec.cut = n0 - rec.ev.length;
  return rec;
}
