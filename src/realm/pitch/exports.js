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
   The page: show() and hide() (#v-pitch, empty until phase 2), on.
   Phase 1 is the live play, CPU against CPU: stats, kinds, forms (the formations: each spot [name, role, u, v]),
   skills (Squire, Knight, Archmage), cpu (each skill's numbers) and the model's tables (model: shot, tackle, fouls,
   touch, run, sta, the live ones a lab may tune); rate(kind), team(t) (a team as the engine takes it). start(opts)
   puts a match on the pitch ({ teams: [2 × { name, short, color, light, form, roster: [{ n, kind, num, r }] | kinds }],
   skill: n | [2], mins, offside, first, soFirst, seed }), tick(dt) moves it on, phase (intro, live, dead, set, take,
   break, so, over), msg, L (the play: players, ball, move; plain JSON), summary(), simMatch(opts) (a whole match
   headless; keep: true leaves the match on show and the random stream as they were); shotOdds(i, kind) (player i's
   shot from where they are); onOver hears the summary, onPhase a new beat, onEv each of the play's events. */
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
  show: () => scShow(), hide: () => scHide(), get on() { return SCP.on; },
  // the live play, CPU against CPU (phase 1)
  stats: SC_STATS.slice(), kinds: JSON.parse(JSON.stringify(SC_KIND)), forms: JSON.parse(JSON.stringify(SC_FORM)), skills: SC_SKILL.slice(), cpu: JSON.parse(JSON.stringify(SC_CPU)),
  model: { shot: SC_SHOT, tackle: SC_TACKLE, fouls: SC_FOULS, touch: SC_TOUCH, run: SC_RUN, sta: SC_STA, cpu: SC_CPU, think: SC_THINK },
  rate: k => scRate(k), team: t => scTeam(t), start: o => scStart(o), tick: dt => scTick(dt), summary: () => G && G.teams ? scSummary() : null, simMatch: o => scSimMatch(o),
  get phase() { return GD ? GD.ph : null; }, get msg() { return GD ? GD.msg : ''; }, get L() { return L; }, get GD() { return GD; },
  shotOdds: (i, kind) => L && L.pl[i] ? scShotOdds(L.pl[i], kind || 'shot', L.pl[i].x, L.pl[i].y) : null,
  set onOver(f) { SC_HOOK.onOver = f; }, get onOver() { return SC_HOOK.onOver; }, set onPhase(f) { SC_HOOK.onPhase = f; }, get onPhase() { return SC_HOOK.onPhase; }, set onEv(f) { SC_HOOK.onEv = f; }, get onEv() { return SC_HOOK.onEv; }
};
