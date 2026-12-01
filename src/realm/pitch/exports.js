/* the end of the wSC scope: what the Realm may call (w19b-engines.js).
   Phase 0 is the rules (02-rules.js): rules, restartWords, fouls and cards are the tables (copies); G is the match,
   plain JSON. newMatch(opts) starts one ({ mins: 3 | 4 | 6, offside: false to switch it off, first: the side that
   kicks off, soFirst: the side that kicks first in a shoot-out }), with the kick-off waiting.
   The clock: run(dt) (seconds of play; { end }), periodEnd() ('half', 'et', 'shootout', 'over', or null while the period
   has time left or a penalty waits: time is added for it), minute() (0 to 90, 90 to 120 in extra time), clockText(), periodName(), inEt().
   The ends: dir(s), goalX(s) (the goal line side s attacks), homeX(s), up(s, x), inBox(s, p) (in the box side s
   defends), penSpot(s), soSpot().
   Play: live() (the ball in play), goal(s, { ri, assist, own }), out({ x, y, last, high }), foul({ side, ri, at, k,
   card }), card(s, ri, 'y' | 'r', why), canPlay(s, ri), yellows(s, ri), offside(s, ball, to, opp), pass({ side, ball,
   to, opp }), take(); restart (the restart waiting: { k, side, at, why }, or null), restartText(r).
   The shoot-out: soTurn(), soKick(scored, side), soGoals().
   The end: over (G.over: { win, score, by: 'full' | 'golden' | 'so' | 'short', so, played }: short is awarded 3-0), scoreText(s), matchText(s).
   Every call that changes the match answers { ok, ... }, or { ok: false, why } and changes nothing.
   The page: show() and hide() (#v-pitch, empty until phase 2), on. */
return {
  rules: JSON.parse(JSON.stringify(SC_RULES)), restartWords: JSON.parse(JSON.stringify(SC_RESTART)), fouls: JSON.parse(JSON.stringify(SC_FOUL)), cards: JSON.parse(JSON.stringify(SC_CARD)),
  get G() { return G; }, newMatch: o => scNewMatch(o),
  run: dt => scRun(dt), periodEnd: () => scPeriodEnd(), minute: () => scMinute(), clockText: () => scClockText(), periodName: () => scPeriodName(), inEt: () => scInEt(),
  dir: s => G ? scDir(s) : null, goalX: s => G ? scGoalX(s) : null, homeX: s => G ? scHomeX(s) : null, up: (s, x) => G ? scUp(s, x) : null,
  inBox: (s, p) => !!G && scInBox(s, p), penSpot: s => G ? scPenSpot(s) : null, soSpot: () => scSoSpot(),
  live: () => scLive(), goal: (s, o) => scGoal(s, o), out: o => scOut(o), foul: o => scFoul(o), card: (s, ri, c, why) => scCard(s, ri, c, why),
  canPlay: (s, ri) => scCanPlay(s, ri), yellows: (s, ri) => scYellows(s, ri), offside: (s, ball, to, opp) => scOffside(s, ball, to, opp),
  pass: o => scPass(o), take: () => scTake(), get restart() { return G && G.restart ? JSON.parse(JSON.stringify(G.restart)) : null; }, restartText: r => scRestartText(r),
  soTurn: () => scSoTurn(), soKick: (scored, s) => scSoKick(scored, s), soGoals: () => scSoGoals(),
  get over() { return G && G.over ? JSON.parse(JSON.stringify(G.over)) : null; }, scoreText: s => scScoreText(s), matchText: s => scMatchText(s),
  // the page
  show: () => scShow(), hide: () => scHide(), get on() { return SCP.on; }
};
