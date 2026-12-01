/* The Hoarfrost Pitch: the rules (issue #122, phase 0), as pure functions on a plain-JSON match (G). The Realm takes the
   engine inside a scope (src/realm/pitch/manifest.txt, through `scope wSC ...`), so none of these names reach the page.

   Eleven a side. The pitch is SC_RULES.len yards long (x, 0 at the left goal line) and SC_RULES.wid wide (y, across,
   0 in the middle, the touchlines at +-wid/2). In the first half side 0 attacks the right-hand goal (x = len); the sides
   swap ends at half time, and extra time is played the first half's way.
   - The clock: two halves of G.plen seconds of play each (SC_RULES.mins minutes, 4 by default; 3, 4 or 6 by option),
     on a running clock (it runs through every stoppage), shown as 0' to 45' and 45' to 90'. Level at full time: extra
     time, one period of G.etLen seconds (SC_RULES.etShare of a half, two-thirds as 30 minutes is of 45: 2, 2:40 or 4
     minutes; phase 12 lengthened it from a flat 2, which sent one match in five to penalties), shown 90' to 120', and the first goal in it wins
     (the golden goal). Still level: the penalty shoot-out. Time is added for a penalty: a period can't end while one
     waits (scPeriodEnd answers null); once it's taken a goal counts (at the end of extra time, a golden goal), and
     anything else ends the period. A free kick waiting when time is up is dropped.
   - A goal is 1. After a goal the side that conceded kicks off; each half's kick-off is taken by the side that didn't
     take the last one (side G.first takes the first half's and extra time's).
   - The shoot-out: SC_RULES.so kicks each, taken in turn (G.soFirst first), ended as soon as one side can't catch up
     with the kicks it has left; level after them, sudden death in pairs: a pair that leaves the sides apart ends it.
     Its goals don't count in the match score: they are kept in G.so and in G.over.so.
   - Fouls (SC_FOUL): a free kick to the other side where it happened, or a penalty when it happened in the fouling
     side's own box (the lines are part of the box).
   - Cards: a yellow; a second yellow is a red; a straight red. A player sent off is off for good and can't be replaced,
     so the side plays one short (G.on). A side left with fewer than SC_RULES.minOn players can't go on: the match is
     the other side's, awarded 3-0 (or the score, when the winner already leads by three or more; over.played keeps
     the score as it stood). In the shoot-out a red card still sends the player off, but the kicks go on.
   - Offside, at the moment of a pass: the receiver is offside when they are in the opponents' half, beyond the ball and
     beyond the second-last defender (the keeper usually counts as one of the two; level is onside; a side with fewer
     than two players back has the missing one counted at the halfway line). Never straight from a throw-in, a goal
     kick or a corner. Offside gives the other side a free kick where the receiver was. On by default (G.offside).
   - Restarts (G.restart, null while the ball is in play): { k, side (who takes it), at: { x, y } (from where), why }.
     A kick-off from the centre spot; a throw-in where the ball crossed the touchline, to the side that didn't touch it
     last; over the goal line outside the goal, a goal kick from the goal area (the attackers touched it last) or a
     corner from the corner on that side (the defenders did); a free kick; a penalty from the penalty spot. A pass takes
     the restart (scPass), and scTake takes one without a pass (a penalty's kick, a shot from a free kick). While a
     restart waits, the ball isn't in play: no goal, no foul, no ball out.
   - A match ends with a winner at full time, a golden goal or the shoot-out (or a side too short to go on). It can't
     end level.

   G: { mins, plen, etLen, offside, first, soFirst, half (1, 2; 3 is extra time), clock (seconds of play gone in this
   period), score: [2], on: [2 × players on the pitch], yellow: [2 × { roster index: yellows }], sent: [2 × [roster
   indexes]], restart, so: null | { first, kicks: [2 × [true | false, ...]] }, log: [{ k, ... }], over: null | { win,
   score, by: 'full' | 'golden' | 'so' | 'short', so?, played? } }. */
const SC_RULES = { side: 11, minOn: 7, mins: 4, minsAt: [3, 4, 6], etShare: 2 / 3, halfShow: 45, etShow: 30, so: 5,
  len: 100, wid: 65, box: { d: 18, w: 44 }, six: { d: 6, w: 20 }, spot: 12, goal: 8, circle: 10 };
// the restarts, in the referee's words
const SC_RESTART = { kickoff: 'a kick-off', throw: 'a throw-in', goalkick: 'a goal kick', corner: 'a corner', free: 'a free kick', penalty: 'a penalty' };
// no offside straight from these
const SC_NO_OFFSIDE = ['throw', 'goalkick', 'corner'];
// the fouls (how often each happens comes with the live play)
const SC_FOUL = { slide: 'a late slide', behind: 'a tackle from behind', shove: 'a shove in a header', hold: 'a hold' };
const SC_CARD = { y: 'a yellow card', r: 'a red card' };
let G = null;
// is k one of table t's own keys? (never an inherited name such as toString or __proto__): every table looked up by a
// key from outside goes through this
const scOwn = (t, k) => typeof k === 'string' && Object.prototype.hasOwnProperty.call(t, k);
const scIsSide = s => s === 0 || s === 1;
const scIsRi = ri => Number.isInteger(ri) && ri >= 0;
const scPt = p => !!p && typeof p === 'object' && Number.isFinite(p.x) && Number.isFinite(p.y);
const scNo = why => ({ ok: false, why });

// a new match: { mins: 3 | 4 | 6, offside: false to switch it off, first: the side that kicks off, soFirst: the side
// that kicks first in a shoot-out }
function scNewMatch(o) {
  o = o || {};
  const mins = SC_RULES.minsAt.includes(o.mins) ? o.mins : SC_RULES.mins, first = scIsSide(o.first) ? o.first : 0;
  G = { mins, plen: mins * 60, etLen: Math.round(mins * 60 * SC_RULES.etShare), offside: o.offside !== false, first, soFirst: scIsSide(o.soFirst) ? o.soFirst : 0,
    half: 1, clock: 0, score: [0, 0], on: [SC_RULES.side, SC_RULES.side], yellow: [{}, {}], sent: [[], []],
    restart: null, so: null, log: [], over: null };
  scKickOff(first, 'the start');
  return G;
}
// the play stops for a restart
function scSetRestart(k, side, at, why) {
  G.restart = { k, side, at: { x: at.x, y: at.y }, why: why || '' };
  return G.restart;
}
const scKickOff = (side, why) => scSetRestart('kickoff', side, { x: SC_RULES.len / 2, y: 0 }, why);

/* ---------- the ends ---------- */
// the way side attacks: +1 toward the right-hand goal (x = len), -1 toward the left; the sides swap at half time
const scDir = side => (G && G.half === 2) === (side === 0) ? -1 : 1;
// the goal line side attacks, and the one it defends
const scGoalX = side => scDir(side) > 0 ? SC_RULES.len : 0;
const scHomeX = side => SC_RULES.len - scGoalX(side);
// how far up the pitch x is for side, from its own goal line (0) to the one it attacks (len)
const scUp = (side, x) => scDir(side) > 0 ? x : SC_RULES.len - x;
// is p in the box side defends? (its lines are part of it)
const scInBox = (side, p) => scPt(p) && p.x >= 0 && p.x <= SC_RULES.len && scUp(side, p.x) <= SC_RULES.box.d && Math.abs(p.y) <= SC_RULES.box.w / 2;
// the penalty spot side shoots from (at the goal it attacks)
const scPenSpot = side => ({ x: scGoalX(side) - scDir(side) * SC_RULES.spot, y: 0 });
// the shoot-out is at one end: the right-hand goal
const scSoSpot = () => ({ x: SC_RULES.len - SC_RULES.spot, y: 0 });

/* ---------- the clock ---------- */
const scInEt = () => !!G && G.half === 3;
// how long this period is, in seconds of play
const scLen = () => scInEt() ? G.etLen : G.plen;
// the clock as shown: 0' to 90', and 90' to 120' in extra time
function scMinute() {
  if (!G) return 0;
  if (G.so) return SC_RULES.halfShow * 2 + SC_RULES.etShow;
  const f = Math.min(1, G.clock / scLen());
  return scInEt() ? SC_RULES.halfShow * 2 + Math.floor(f * SC_RULES.etShow) : (G.half - 1) * SC_RULES.halfShow + Math.floor(f * SC_RULES.halfShow);
}
const scClockText = () => G ? `${scMinute()}'` : '';
const scPeriodName = () => !G ? '' : G.so ? 'Penalties' : ['', '1st half', '2nd half', 'Extra time'][G.half];
// the clock runs dt seconds of play (through every stoppage). Returns { end: the period's time is up }
function scRun(dt) {
  if (!G || G.over || G.so) return { end: false };
  G.clock = Math.min(scLen(), G.clock + Math.max(0, +dt || 0));
  return { end: G.clock >= scLen() };
}
/* the period's time is up: half time (the second half, the sides swapped), full time (a winner, or extra time when
   level), the end of extra time (level, or there'd have been a golden goal: the shoot-out). Returns 'half', 'et',
   'shootout' or 'over'; null while the period still has time to run. */
function scPeriodEnd() {
  if (!G) return null;
  if (G.over) return 'over';
  if (G.so || G.clock < scLen()) return null;
  // (time is added for a penalty: the period can't end while one waits; once it's taken, a goal counts and anything
  // else ends the period. A free kick waiting at the whistle is dropped.)
  if (G.restart && G.restart.k === 'penalty') return null;
  if (G.half === 1) { G.half = 2; G.clock = 0; G.log.push({ k: 'ht', score: G.score.slice() }); scKickOff(1 - G.first, 'the second half'); return 'half'; }
  if (G.half === 2 && G.score[0] !== G.score[1]) return scEnd(G.score[0] > G.score[1] ? 0 : 1, 'full');
  if (G.half === 2) { G.half = 3; G.clock = 0; G.log.push({ k: 'ft', score: G.score.slice() }); scKickOff(G.first, 'extra time'); return 'et'; }
  G.so = { first: G.soFirst, kicks: [[], []] };
  G.log.push({ k: 'et', score: G.score.slice() });
  scSetRestart('penalty', G.soFirst, scSoSpot(), 'the shoot-out');
  return 'shootout';
}
function scEnd(win, by) {
  G.over = { win, score: G.score.slice(), by };
  // (a match ended by a side too short to go on is awarded 3-0, or the score when the winner already leads by three)
  if (by === 'short') { G.over.played = G.score.slice(); if (G.score[win] - G.score[1 - win] < 3) { G.over.score = [0, 0]; G.over.score[win] = 3; } }
  if (G.so) G.over.so = scSoGoals();
  G.restart = null;
  G.log.push({ k: 'over', win, by });
  return 'over';
}

/* ---------- goals ---------- */
// is the ball in play? (a match on, not over, no restart waiting, not the shoot-out)
const scLive = () => !!G && !G.over && !G.so && !G.restart;
function scDeadWhy() {
  if (!G) return 'No match.';
  if (G.over) return 'The match is over.';
  if (G.so) return 'It\'s the shoot-out.';
  if (G.restart) return `The ball isn't in play: ${SC_RESTART[G.restart.k]} is to be taken.`;
  return '';
}
// side scores (o: { ri: the scorer, assist, own: an own goal by the other side }). In extra time it wins the match
function scGoal(side, o) {
  const why = scDeadWhy(); if (why) return scNo(why);
  if (!scIsSide(side)) return scNo('A goal is scored by side 0 or side 1.');
  return scScore(side, o || {});
}
function scScore(side, o) {
  G.score[side]++;
  const e = { k: 'goal', side, min: scMinute() };
  if (scIsRi(o.ri)) e.ri = o.ri;
  if (scIsRi(o.assist)) e.assist = o.assist;
  if (o.own) e.own = true;
  if (Number.isInteger(o.move) && o.move > 0) e.move = o.move;
  G.log.push(e);
  const golden = scInEt();
  if (golden) scEnd(side, 'golden'); else scKickOff(1 - side, 'the goal');
  return { ok: true, goal: true, side, score: G.score.slice(), golden, over: !!G.over, restart: G.restart };
}

/* ---------- the ball out ---------- */
/* the ball crossed a line at { x, y }, side last touched it (high: over the bar). Over a touchline: a throw-in to the
   other side. Over a goal line: between the posts (and not over the bar) it's a goal for the side attacking that end,
   whoever touched it last (an own goal); outside them, a goal kick to the defending side when the attackers touched it
   last, a corner to the attackers when the defenders did. */
function scOut(o) {
  const why = scDeadWhy(); if (why) return scNo(why);
  o = o || {};
  if (!scPt(o) || !scIsSide(o.last)) return scNo('The ball goes out at { x, y }, last touched by side 0 or side 1.');
  const L = SC_RULES.len, hw = SC_RULES.wid / 2, sy = o.y < 0 ? -1 : 1;
  if (o.x <= 0 || o.x >= L) {
    const endX = o.x <= 0 ? 0 : L, d = scHomeX(0) === endX ? 0 : 1, a = 1 - d;
    if (Math.abs(o.y) <= SC_RULES.goal / 2 && !o.high) return scScore(a, { own: o.last === d });
    const r = o.last === a
      ? scSetRestart('goalkick', d, { x: endX === 0 ? SC_RULES.six.d : L - SC_RULES.six.d, y: sy * SC_RULES.six.w / 2 }, 'over the goal line')
      : scSetRestart('corner', a, { x: endX, y: sy * hw }, 'over the goal line');
    G.log.push({ k: 'out', r: r.k, side: r.side });
    return { ok: true, goal: false, restart: r };
  }
  if (Math.abs(o.y) >= hw) {
    const r = scSetRestart('throw', 1 - o.last, { x: o.x, y: sy * hw }, 'over the touchline');
    G.log.push({ k: 'out', r: r.k, side: r.side });
    return { ok: true, goal: false, restart: r };
  }
  return scNo('The ball is still in play.');
}

/* ---------- fouls and cards ---------- */
/* a foul by side's player ri at { x, y } (k: one of SC_FOUL; card: 'y' or 'r', or none): a free kick to the other side
   there, or a penalty when it's in side's own box. Returns { ok, pen, foul, restart (null when a red card left the side
   too short to go on), card (scCard's answer, or null) } */
function scFoul(o) {
  const why = scDeadWhy(); if (why) return scNo(why);
  o = o || {};
  if (!scIsSide(o.side) || !scIsRi(o.ri)) return scNo('A foul is by a player (ri) of side 0 or side 1.');
  if (!scPt(o.at) || o.at.x < 0 || o.at.x > SC_RULES.len || Math.abs(o.at.y) > SC_RULES.wid / 2) return scNo('A foul happens on the pitch, at { x, y }.');
  const k = o.k == null ? 'slide' : o.k;
  if (!scOwn(SC_FOUL, k)) return scNo(`A foul is one of: ${Object.keys(SC_FOUL).join(', ')}.`);
  if (o.card != null && !scOwn(SC_CARD, o.card)) return scNo('A card is y (yellow) or r (red).');
  if (G.sent[o.side].includes(o.ri)) return scNo('That player has been sent off.');
  const pen = scInBox(o.side, o.at), by = 1 - o.side;
  G.log.push({ k: 'foul', side: o.side, ri: o.ri, foul: k, pen, min: scMinute() });
  if (pen) scSetRestart('penalty', by, scPenSpot(by), SC_FOUL[k]); else scSetRestart('free', by, o.at, SC_FOUL[k]);
  const card = o.card != null ? scCard(o.side, o.ri, o.card, SC_FOUL[k]) : null;
  return { ok: true, pen, foul: k, restart: G.restart, card };
}
/* a card for side's player ri ('y' or 'r'). A second yellow is a red. A red sends the player off for good: the side
   plays one short, and below SC_RULES.minOn the match is the other side's. Returns { ok, card ('y' | 'r', what it
   came to), second (a second yellow), off, on (the side's players left on) } */
function scCard(side, ri, c, why) {
  if (!G) return scNo('No match.');
  if (G.over) return scNo('The match is over.');
  if (!scIsSide(side) || !scIsRi(ri)) return scNo('A card is for a player (ri) of side 0 or side 1.');
  if (!scOwn(SC_CARD, c)) return scNo('A card is y (yellow) or r (red).');
  if (G.sent[side].includes(ri)) return scNo('That player has been sent off.');
  let card = c, second = false;
  if (c === 'y') { const n = (G.yellow[side][ri] || 0) + 1; G.yellow[side][ri] = n; if (n >= 2) { card = 'r'; second = true; } }
  G.log.push({ k: 'card', side, ri, card, second, why: why || '', min: scMinute() });
  if (card === 'r') {
    G.sent[side].push(ri); G.on[side]--;
    // (falling below seven in the shoot-out doesn't end the match: the kicks go on)
    if (G.on[side] < SC_RULES.minOn && !G.so) scEnd(1 - side, 'short');
  }
  return { ok: true, card, second, off: card === 'r', on: G.on[side] };
}
// may side's player ri play? (not if they've been sent off; a substitute can't take their place either)
const scCanPlay = (side, ri) => !!G && scIsSide(side) && scIsRi(ri) && !G.sent[side].includes(ri);
const scYellows = (side, ri) => G && scIsSide(side) ? G.yellow[side][ri] || 0 : 0;

/* ---------- offside ---------- */
// would a pass by side from ball ({ x, y }) find the receiver at `to` offside? opp: the other side's players ({ x, y },
// the keeper among them)
function scOffside(side, ball, to, opp) {
  if (!G || !scIsSide(side) || !scPt(ball) || !scPt(to)) return false;
  const u = scUp(side, to.x), half = SC_RULES.len / 2;
  if (u <= half || u <= scUp(side, ball.x)) return false;
  const back = (Array.isArray(opp) ? opp : []).filter(scPt).map(p => scUp(side, p.x)).sort((a, b) => b - a);
  const second = back.length >= 2 ? back[1] : half;
  return u > second;
}
/* side plays a pass from ball to the receiver at `to` (opp: the other side's players, for offside). A pass takes the
   restart that's waiting, when it's side's. Offside (when it's on, and not straight from a throw-in, goal kick or
   corner): a free kick to the other side where the receiver was. Returns { ok, offside, took (the restart it took,
   or null), restart (the one now waiting, or null) } */
function scPass(o) {
  o = o || {};
  if (!G) return scNo('No match.');
  if (G.over) return scNo('The match is over.');
  if (G.so) return scNo('It\'s the shoot-out.');
  if (!scIsSide(o.side) || !scPt(o.ball) || !scPt(o.to)) return scNo('A pass is by side 0 or side 1, from the ball { x, y } to { x, y }.');
  if (G.restart && G.restart.side !== o.side) return scNo(`It's the other side's restart: ${SC_RESTART[G.restart.k]}.`);
  const took = G.restart ? G.restart.k : null;
  G.restart = null;
  const offside = G.offside && !SC_NO_OFFSIDE.includes(took) && scOffside(o.side, o.ball, o.to, o.opp);
  if (offside) { G.log.push({ k: 'offside', side: o.side, min: scMinute() }); scSetRestart('free', 1 - o.side, o.to, 'offside'); }
  return { ok: true, offside, took, restart: G.restart };
}
// the restart waiting is taken without a pass (a penalty's kick, a shot from a free kick): the ball is in play
function scTake() {
  if (!G || !G.restart || G.so || G.over) return scNo(G && G.so ? 'A shoot-out kick is scSoKick.' : 'No restart to take.');
  const r = G.restart; G.restart = null;
  return { ok: true, took: r };
}

/* ---------- the shoot-out ---------- */
const scSoGoals = () => G && G.so ? G.so.kicks.map(k => k.filter(Boolean).length) : [0, 0];
// whose kick is next (null when there's no shoot-out, or it's over)
function scSoTurn() {
  if (!G || !G.so || G.over) return null;
  const f = G.so.first, k = G.so.kicks;
  return k[f].length <= k[1 - f].length ? f : 1 - f;
}
/* the next kick of the shoot-out, scored or not (side, when given, must be the side whose kick it is). In the first
   SC_RULES.so kicks each it ends as soon as one side can't catch up; after them, at the end of a pair that leaves
   the sides apart. Returns { ok, side, scored, goals, win (null until it's settled), sudden } */
function scSoKick(scored, side) {
  if (!G) return scNo('No match.');
  if (!G.so) return scNo('There\'s no shoot-out.');
  if (G.over) return scNo('The match is over.');
  const t = scSoTurn();
  if (side != null && side !== t) return scNo(`It's side ${t}'s kick.`);
  const k = G.so.kicks, n = SC_RULES.so, sudden = k[t].length >= n;
  k[t].push(!!scored);
  const g = scSoGoals(), left = s => Math.max(0, n - k[s].length);
  let win = null;
  if (k[0].length <= n && k[1].length <= n) { for (const s of [0, 1]) if (g[s] > g[1 - s] + left(1 - s)) win = s; }
  if (win == null && k[0].length === k[1].length && k[0].length >= n && g[0] !== g[1]) win = g[0] > g[1] ? 0 : 1;
  G.log.push({ k: 'kick', side: t, scored: !!scored });
  if (win != null) scEnd(win, 'so'); else scSetRestart('penalty', scSoTurn(), scSoSpot(), 'the shoot-out');
  return { ok: true, side: t, scored: !!scored, goals: g, win, sudden };
}

/* ---------- in words ---------- */
// (the result's score once it's over: a short side's match is the award, never the score as it stood)
const scScoreText = s => { if (!G) return ''; const S = G.over ? G.over.score : G.score; return `${S[s]}-${S[1 - s]}`; };
// the match from side s's point of view
function scMatchText(s) {
  if (!G || !scIsSide(s)) return '';
  const sc = scScoreText(s), O = G.over;
  if (O) {
    const w = O.win === s ? 'Won' : 'Lost';
    if (O.by === 'golden') return `${w} ${sc} with a golden goal`;
    if (O.by === 'so') return `${w} on penalties, ${O.so[s]}-${O.so[1 - s]} (${sc} after extra time)`;
    if (O.by === 'short') { const aw = `${O.score[s]}-${O.score[1 - s]}`; return O.win === s ? `Won ${aw}, awarded: the other side were down to ${G.on[1 - s]}` : `Lost ${aw}, awarded: down to ${G.on[s]}, too few to go on`; }
    return `${w} ${sc}`;
  }
  if (G.so) { const g = scSoGoals(); return `Penalties, ${g[s]}-${g[1 - s]} (${sc} after extra time)`; }
  const lead = G.score[s] > G.score[1 - s] ? 'Ahead' : G.score[s] < G.score[1 - s] ? 'Behind' : 'Level';
  return `${lead}, ${sc}, ${scClockText()}`;
}
// a restart in words: what, and who takes it
const scRestartText = r => r && scOwn(SC_RESTART, r.k) ? `${SC_RESTART[r.k][0].toUpperCase()}${SC_RESTART[r.k].slice(1)} to side ${r.side}${r.why ? ` (${r.why})` : ''}` : '';
