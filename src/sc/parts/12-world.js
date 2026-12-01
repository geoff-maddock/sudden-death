/* The Hoarfrost Pitch: matches from the world (issue #122, phase 5).
   - Manage (GD.mode 'manage'): your side plays on its own, at its skill, as the CPU would; the tactic is your call (the
     bar), and the changes are its own unless you switch Auto subs off (GD.autoSubs), when the change card comes to you
     as in You play. Set pieces are its own.
   - A match kept and resumed: snapshot() is { G, L, GD } as plain JSON at any moment (the random stream with it, G.rng),
     and restore() puts it back to play on exactly.
   - Habits carried over: start({ habits: [yours, theirs] }) starts each side's habits from what was seen last time
     against that club (the Realm keeps them), so an Archmage remembers your corners and your penalties.
   - The kick-about wall (startYard): practice with nothing at stake. Your player and a teammate against a keeper, nine
     reps: three passes to the teammate's feet, three lofted balls to bring down with a first touch, three shots at the
     keeper. Each rep is a success or not; the clock doesn't run; at the end onOver hears the yard's summary. */
const SC_YARD = { reps: ['pass', 'pass', 'pass', 'touch', 'touch', 'touch', 'shot', 'shot', 'shot'], secs: 6, gap: .9, me: 10, mate: 9 };
const scManage = () => !!GD && GD.mode === 'manage';
// your calls: the tactic in You play and Manage; the changes in You play, and in Manage with Auto subs off
const scYourCalls = () => scHandsOn() || scManage();
const scYourSubs = () => scHandsOn() || (scManage() && !GD.autoSubs);
const scSnapshot = () => G && G.teams ? JSON.parse(JSON.stringify({ G, L, GD })) : null;
// a side's habits from last time (counts only, plain JSON): added to the new match's
function scHabitsFrom(H) {
  if (!Array.isArray(H)) return;
  for (const s of [0, 1]) { const h = H[s]; if (!h || typeof h !== 'object') continue; for (const g of ['corner', 'pen', 'tac']) { const c = h[g]; if (!c) continue; for (const k in G.habit[s][g]) if (Number.isFinite(c[k])) G.habit[s][g][k] += Math.max(0, Math.round(c[k])); } }
}

/* ---------- the kick-about wall ---------- */
function scStartYard(o) {
  o = o || {};
  scStart({ teams: [o.team || SC_CLUBS.home, SC_CLUBS.away], seed: o.seed, mode: o.mode, skill: [1, 1] });
  G.yard = { reps: [], n: 0, cur: null, done: false }; G.offside = false;
  L.pl.forEach((p, i) => { if (i !== SC_YARD.me && i !== SC_YARD.mate && i !== scGk(1)) { p.off = true; p.x = SC_RULES.len / 2; p.y = -SC_RULES.wid / 2 - 6; } });
  G.restart = null; GD.ph = 'live'; GD.msg = 'The kick-about wall: three passes, three first touches, three shots.';
  scYardRep();
  return G;
}
const scPut = (i, x, y) => { const p = L.pl[i]; p.x = x; p.y = y; p.vx = p.vy = 0; p.stun = 0; p.cd = 0; p.act = ''; p.sta = 1; return p; };
function scYardRep() {
  const Y = G.yard, k = SC_YARD.reps[Y.n], me = SC_YARD.me, mate = SC_YARD.mate;
  if (!k) { Y.done = true; GD.ph = 'over'; GD.msg = `Done at the wall: ${scYardText()}.`; if (SC_HOOK.onOver) try { SC_HOOK.onOver(scYardSummary()); } catch (e) { console.error(e); } return; }
  Y.cur = { k, t: L.t, st: 'go' };
  scPut(scGk(1), SC_RULES.len - 1, 0); L.eye[1] = [SC_RULES.len - 1, 0];
  G.restart = null; L.move = { side: 0, n: 0, sw: 0 }; L.runs = {};
  if (k === 'pass') { scPut(me, 52, 0); scPut(mate, 74, (Y.n % 2 ? -1 : 1) * 12); scGain(me, 'restart'); }
  else if (k === 'touch') { scPut(me, 58, 0); scPut(mate, 74, -14); scGain(mate, 'restart'); scPassTo(mate, me, 'air', 58, 0); }
  else { scPut(me, 82, (Y.n % 2 ? -1 : 1) * 6); scPut(mate, 70, 20); scGain(me, 'restart'); }
  GD.msg = k === 'pass' ? 'A pass to the teammate\'s feet (J).' : k === 'touch' ? 'A lofted ball: bring it down with a good first touch.' : 'A shot at the keeper (hold Space, steer for the corner).';
}
// a rep's end: success or not, a moment to see it, then the next
function scYardResult(ok, why) {
  const Y = G.yard, C = Y && Y.cur; if (!C || C.st !== 'go') return;
  C.st = 'done'; C.ok = !!ok; C.why = why || ''; C.end = L.t;
  Y.reps.push({ k: C.k, ok: !!ok, why: C.why });
  scBallAt(clamp(L.ball.x, 0, SC_RULES.len), clamp(L.ball.y, -SC_RULES.wid / 2, SC_RULES.wid / 2));
  GD.msg = `${ok ? 'Good' : 'Not that time'}: ${C.why}. ${scYardText()}.`;
}
// each step at the wall: a rep out of time is missed; a finished one waits a moment for the next
function scYardStep() {
  const Y = G.yard, C = Y.cur; if (!C) return;
  if (C.st === 'go' && L.t - C.t > SC_YARD.secs) scYardResult(false, 'too slow');
  if (C.st === 'done' && L.t - C.end > SC_YARD.gap) { Y.n++; scYardRep(); }
}
// the CPU at the wall (Watch, or your player left idle): the pass, or the shot
function scYardThink(h) {
  const C = G.yard.cur; if (!C || C.st !== 'go') return;
  if (h !== SC_YARD.me) return;
  if (C.k === 'pass' && L.t - C.t > .4) return scPassTo(h, SC_YARD.mate, 'feet');
  if (C.k === 'shot' && L.t - C.t > .5) return scShoot(h, 'shot');
}
const scYardText = () => ['pass', 'touch', 'shot'].map(k => { const r = G.yard.reps.filter(x => x.k === k); return `${k === 'pass' ? 'passes' : k === 'touch' ? 'first touches' : 'shots'} ${r.filter(x => x.ok).length} of ${r.length}`; }).join(', ');
function scYardSummary() {
  const Y = G.yard, by = k => { const r = Y.reps.filter(x => x.k === k); return { ok: r.filter(x => x.ok).length, n: r.length }; };
  return { yard: true, reps: Y.reps.map(r => Object.assign({}, r)), pass: by('pass'), touch: by('touch'), shot: by('shot'), text: scYardText() };
}
