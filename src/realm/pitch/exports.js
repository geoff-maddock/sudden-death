/* the end of the wSC scope: what the Realm may call (w19b-engines.js).
   Phase 0 is the rules (02-rules.js): rules, restartWords, fouls and cards are the tables (copies); G is the match,
   plain JSON. newMatch(opts) starts one ({ mins: 3 | 4 | 6, offside: false to switch it off, first: the side that
   kicks off, soFirst: the side that kicks first in a shoot-out }), with the kick-off waiting.
   The clock: run(dt) (seconds of play; { end }), periodEnd() ('half', 'et', 'shootout', 'over', or null while the period
   has time left or a penalty waits: time is added for it), minute() (0 to 90, 90 to 120 in extra time), clockText(), periodName(), inEt().
   The ends: dir(s), goalX(s) (the goal line side s attacks), homeX(s), up(s, x), inBox(s, p) (in the box side s
   defends), penSpot(s), soSpot().
   Play: live() (the ball in play), goal(s, { ri, assist, own, move }), out({ x, y, last, high }), foul({ side, ri, at, k,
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
   shot from where they are); onOver hears the summary, onPhase a new beat, onEv each of the play's events.
   Phase 2 is the page and by hand: start(opts) also takes mode ('watch' | 'play') and you (0); setMode(m), mode,
   input({ steer: [x, y], pass, shoot, press (true | false: down and up), lob: true, act: 'switch' }) (your keys;
   answers what happened), me (the player you play), yoursNow(i), hands (SC_HANDS); choice (a set piece of yours
   waiting: { k, opts }), choose({ pick, pow }) ('' or why not), choices (SC_CHOICES); the penalty and the shoot-out
   (pen: SC_PEN; so: the shoot-out's beat, { cur, wait: 'kick' | 'dive' | null, last }), soPick({ aim, pow } | { dive,
   early }), swipe(dx, dy); show, hide, on, pause, paused, speed and render drive the canvas; scr(x, y, z) is where a
   pitch point is on the canvas through the camera; rel (your last shot or pass, as released); now (the hands' clock); give(i) (tests: player i has the ball, in a live play).
   Phase 1's review: G.rng is the random stream's state (so a match kept as plain JSON plays on exactly), restore({ G, L,
   GD }) puts a kept match back on the pitch ('' or why not; phase 5's save and resume builds on it); summary() has the
   result's score (a short side's award) and played (the score as it stood, or null).
   Phase 3 is ratings, roles, formations, the bench and pressure: kinds (every league kind's row), sizes, nerves, roles,
   cap, fit(r, role), nerve(kind), forms (4-4-2, 4-3-3, 3-5-2, 5-3-2), autoSpots(roster, form) (the coach's eleven:
   roster indexes in the formation's order); a team's roster members may bring r and nerve. sub(s, k, ri) brings bench
   player ri on for spot k at a stoppage ('' or why not), bench(s), subRules (three a match), subCard (in You play, the
   change on offer at a whistle: { tired: [[spot, stamina]], bench, left }) and subChoose({ out, in } | null),
   pressure(s), pressK(i), pressRules, stopped(); summary() adds subs; G adds subs, subOff and subLog.
   Phase 4 is tactics, set pieces and the read: tacs (SC_TAC: press, deep, counter), tacBeats, start({ tac: [2] }) (or a
   team's tac), tac(s), setTac(t) (yours: now at a stoppage, else at the next whistle; tacNext), sheet(v) (the team
   sheet side v sees: the other side's tactic, formation, corners and penalties, danger man, and the suggestion),
   habits and reads (G.habit, G.read), cornerPick(s) (the CPU's corner), spTrial({ teams, skill, k, side, at, pick, tac,
   seed }) (a set piece played out in the lab: { goal, shot, kept }), readRules, cornerRules; summary() adds tac,
   tacLog, habit, read, line, pressD, longShare and sp (each set piece: goal, shot, kept).
   Phase 6 is the powers (13-powers.js): start({ powers: true | [yours, theirs], autoPow }); pows (SC_POW: by kind, att
   and def, two each), powOf(kind, role, alt), ult (SC_ULT by kind), ultOf(kind), sit (SC_SIT), flowRules (SC_FLOW),
   songRules (SC_SONG: ult, what the ultimate takes), powK (SC_POWK), fx0 (the effects at none), pwByName(n) (a CPU
   club's player's pair), powOpts(s), ultOpts(s), sitOpts(s), cast(s, i), castUlt(s, i), castSit(s, id), castMine('pow' |
   'ult' | 'sit'), physio(s, i), autoPow (get and set: Auto powers), curses, casts, fx(s, k) and fxOf(i, k) (what is
   going for a side and for player i); input({ cast }) by hand; summary() adds powers, casts, ultUsed, flow and song;
   G adds powers, powSides, flow, song, fxs, curses, ultUsed, sitUsed, spot, casts.
   Phase 7 is gear and potions (14-kit.js): a team's roster members may bring gear ({ id, name, fx }: fx's grip, touch,
   hands, knock, nerve, late; never their ratings); start({ bags: [yours or null, theirs] }); potions (SC_POTIONS), kitRules
   (SC_KIT), potionWhy(id, ri) and potion(id, ri) (yours, at a stoppage: '' or why not), potionWhyFor(s, id, ri),
   advice(bag) (your bench's), pots (every potion given, with its reason), bags, gxOf(i) (player i's gear effects),
   tonic(s), grease(s), and what the live play reads for player i: accel(i), badTouch(i), hold(i) (a keeper), late(i);
   summary() adds pots.
   Phase 8 is the Pitch's own ways (15-ground.js): start({ ground: true | { noRead: [a, b] } }) (off unless asked);
   groundRules (SC_GND), ground (G.ground: the snow, the drifts, the ice, the tally), drift(x, y), onIce(x, y),
   snowWord(), gndPassV(i, tx, ty) (a ground pass's pace in snow, as player i weighs it), gndCap(i) (the CPU's pace cap
   on ice), passV(d); summary() adds ground (the tally).
   Phase 11 is the Umbral (16-umbral.js): start({ skill: 3 for a side (the Lich: G.skill 2, G.lich), hexes: [ids in
   hexes], hexOn, sign }); hexes (SC_HEX), lich (SC_LICH), skillFx (SC_SKILL_FX: an Archmage's side's sharper play, phase 12), ultOwn (SC_ULT_OWN: a roster member's { ult }), hex(), hexLine(); a team
   sent with shade: 1 is drawn in shadow.
   Phase 9 is the superstars (src/realm/pitch/f0-stars.js): their kinds, sizes, nerves, powers and ultimates join the
   tables (scPowAdd); figKnows(kind) (the figures draw that kind as itself).
   Phase 5's review: onSave hears each commit point (a whistle once its changes are made, a set-piece pick, a shoot-out
   pick and each kick as it settles, a change, a power cast at the end of its tick, the physio): the Realm saves there. */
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
  model: { shot: SC_SHOT, tackle: SC_TACKLE, fouls: SC_FOULS, touch: SC_TOUCH, run: SC_RUN, sta: SC_STA, cpu: SC_CPU, think: SC_THINK, tac: SC_TAC },
  rate: k => scRate(k), team: t => scTeam(t), start: o => scStart(o), tick: dt => scTick(dt), summary: () => G && G.teams ? scSummary() : null, simMatch: o => scSimMatch(o),
  get phase() { return GD ? GD.ph : null; }, get msg() { return GD ? GD.msg : ''; }, get L() { return L; }, get GD() { return GD; },
  shotOdds: (i, kind) => L && L.pl[i] ? scShotOdds(L.pl[i], kind || 'shot', L.pl[i].x, L.pl[i].y) : null,
  // the page and by hand (phase 2)
  get mode() { return GD ? GD.mode : null; }, setMode: m => scSetMode(m), input: o => scInput(o || {}), get me() { return L && GD ? scMe() : -1; }, yoursNow: i => !!L && !!GD && scYoursNow(i),
  hands: JSON.parse(JSON.stringify(SC_HANDS)), choices: JSON.parse(JSON.stringify(SC_CHOICES)), pen: SC_PEN,
  get choice() { return GD && GD.choice ? JSON.parse(JSON.stringify(GD.choice)) : null; }, choose: o => scChoose(o), get picked() { return GD ? GD.picked : null; },
  get so() { return GD && GD.so ? JSON.parse(JSON.stringify({ cur: GD.so.cur, wait: GD.so.wait, last: GD.so.last })) : null; }, soPick: o => scSoPick(o), swipe: (dx, dy) => scSwipe(dx, dy),
  get rel() { return GD ? GD.rel : null; }, get now() { return SCI.now; }, set now(v) { SCI.now = +v || 0; },
  render: () => scRender(), pause: on => { SCP.paused = !!on; }, get paused() { return SCP.paused; }, get speed() { return SCP.speed; }, set speed(n) { SCP.speed = clamp(Math.round(n) || 1, 1, 16); },
  scr: (x, y, z) => scScrCam(x, y, z), give: i => !!L && !!L.pl[i] && GD && GD.ph === 'live' && scGain(i, 'test'), restore: sn => scRestore(sn),
  // matches from the world (phase 5)
  snapshot: () => scSnapshot(), startYard: o => scStartYard(o), get yard() { return G && G.yard ? JSON.parse(JSON.stringify(G.yard)) : null; }, yardRules: SC_YARD,
  get autoSubs() { return !!(GD && GD.autoSubs); }, set autoSubs(v) { if (GD) { GD.autoSubs = !!v; if (GD.autoSubs && GD.sub && !scYourSubs()) GD.sub = null; } },
  // ratings, roles, formations, the bench and pressure (phase 3)
  sizes: JSON.parse(JSON.stringify(SC_SIZE)), nerves: JSON.parse(JSON.stringify(SC_NERVE)), roles: SC_ROLES.slice(), cap: SC_RCAP, fit: (r, role) => scFit(r, role), nerve: k => scNerve(k),
  autoSpots: (roster, form) => scAutoSpots((roster || []).map(m => Object.assign({ r: Object.assign(scRate(m.kind), m.r || {}) }, m)), form), subRules: JSON.parse(JSON.stringify(SC_SUB)), formEdge: SC_FORM_EDGE, edge: s => scFormEdge(s), pressRules: JSON.parse(JSON.stringify(SC_PRESS)),
  sub: (s, k, ri) => scSub(s, k, ri, 'by hand'), bench: s => G && G.teams ? scBench(s) : [], get subCard() { return GD && GD.sub ? JSON.parse(JSON.stringify(GD.sub)) : null; }, subChoose: o => scSubChoose(o),
  top: i => L && L.pl[i] ? scTop(L.pl[i], i) : 0, get shownScore() { return G && G.teams ? scShownScore().slice() : null; },
  penKick: (i, g, o, d, first) => L && L.pl[i] && L.pl[g] ? scPenKick(L.pl[i], L.pl[g], o, d, first) : null, pressure: s => scPressure(s),
  // the powers (phase 6)
  pows: SC_POW, powOf: (k, r, alt) => scPowOf(k, r, alt), ult: SC_ULT, ultOf: k => scUltOf(k), sit: SC_SIT, flowRules: SC_FLOW, songRules: SC_SONG, powK: SC_POWK, spotRules: SC_SPOT, fx0: Object.assign({}, SC_FX0), pwByName: n => scPwByName(n),
  powOpts: s => G && G.teams ? scPowOpts(s) : [], ultOpts: s => G && G.teams ? scUltOpts(s) : [], sitOpts: s => G && G.teams ? scSitOpts(s) : [], powOpt: (s, i) => G && G.teams ? scPowOpt(s, i) : null,
  cast: (s, i) => scCast(s, i, 'by hand'), castUlt: (s, i) => scCastUlt(s, i, 'by hand'), castSit: (s, id) => scCastSit(s, id, 'by hand'), castMine: k => scCastMine(k), physio: (s, i) => G && G.teams ? scPhysio(s, i, 'by hand') : 'No match.',
  get autoPow() { return !!(GD && GD.autoPow); }, set autoPow(v) { if (GD) GD.autoPow = !!v; }, get curses() { return G && G.curses ? JSON.parse(JSON.stringify(G.curses)) : []; }, get casts() { return G && G.casts ? JSON.parse(JSON.stringify(G.casts)) : []; },
  fx: (s, k) => scFx(s, k), fxOf: (i, k) => L && L.pl[i] ? scFxP(L.pl[i], k) : null, fxNow: () => scFxNow(),
  // gear and potions (phase 7)
  potions: SC_POTIONS, kitRules: SC_KIT, potionWhy: (id, ri) => GD && G && G.teams ? scPotionWhy(GD.you, id, ri) : 'No match.', potionWhyFor: (s, id, ri) => GD && G && G.teams ? scPotionWhy(s, id, ri) : 'No match.',
  potion: (id, ri) => GD && G && G.teams ? scPotion(id, ri) : 'No match.', advice: bag => scPotionAdvice(bag), get pots() { return G && G.pots ? JSON.parse(JSON.stringify(G.pots)) : []; },
  get bags() { return G && G.bags ? JSON.parse(JSON.stringify(G.bags)) : null; }, gxOf: i => L && L.pl[i] ? Object.assign({}, scGxOf(L.pl[i])) : null, tonic: s => scTonic(s), grease: s => scGrease(s),
  accel: i => L && L.pl[i] ? scAccel(L.pl[i], false) : 0, badTouch: i => L && L.pl[i] ? scBadTouch(L.pl[i], 12, 0, 9, false) : 0, hold: i => L && L.pl[i] ? scHold(L.pl[i], 'shot') : 0, late: i => L && L.pl[i] ? scLate(L.pl[i]) : 1,
  // the Umbral (phase 11: 16-umbral.js)
  hexes: SC_HEX, lich: SC_LICH, skillFx: SC_SKILL_FX, ultOwn: SC_ULT_OWN, hex: () => G && G.hex ? JSON.parse(JSON.stringify(G.hex)) : null, hexLine: () => scHexLine(),
  // the superstars (phase 9: src/realm/pitch/f0-stars.js, their figures from src/realm/stars/s1-figures.js)
  figKnows: k => typeof KIND !== 'undefined' && !!KIND[k],
  // the Pitch's own ways (phase 8)
  groundRules: SC_GND, get ground() { return G && G.ground ? JSON.parse(JSON.stringify(G.ground)) : null; }, drift: (x, y) => scDrift(x, y), onIce: (x, y) => scOnIce(x, y), snowWord: () => scSnowWord(), gndPassV: (i, tx, ty) => L && L.pl[i] && G.ground ? scGndPassV(i, hyp(tx - L.ball.x, ty - L.ball.y), tx, ty) : null, gndCap: i => L && L.pl[i] && G.ground ? scGndCap(L.pl[i], i) : 1, passV: d => scPassV(d), slipNow: i => L && L.pl[i] && G.ground ? (scGndSlip(i), true) : false,
  // tactics, set pieces and the read (phase 4)
  tacs: JSON.parse(JSON.stringify(SC_TAC)), tacBeats: Object.assign({}, SC_TAC_BEATS), readRules: SC_READ, cornerRules: SC_CORNER, tac: s => G && G.tac ? G.tac[s] : null, setTac: t => scSetTacMine(t),
  get tacNext() { return GD ? GD.tacNext : null; }, sheet: v => G && G.teams && G.habit ? scSheet(v == null ? 0 : v) : null, get habits() { return G && G.habit ? JSON.parse(JSON.stringify(G.habit)) : null; },
  get reads() { return G && G.read ? JSON.parse(JSON.stringify(G.read)) : null; }, spTrial: o => scSpTrial(o || {}), cornerPick: s => L && G.teams ? scCornerPick(s) : null, pressK: i => L && L.pl[i] ? scPressK(L.pl[i]) : 0, stopped: () => scStopped(),
  set onSave(f) { SC_HOOK.onSave = f; }, get onSave() { return SC_HOOK.onSave; },
  set onOver(f) { SC_HOOK.onOver = f; }, get onOver() { return SC_HOOK.onOver; }, set onPhase(f) { SC_HOOK.onPhase = f; }, get onPhase() { return SC_HOOK.onPhase; }, set onEv(f) { SC_HOOK.onEv = f; }, get onEv() { return SC_HOOK.onEv; }
};
