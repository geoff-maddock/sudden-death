/* The Hoarfrost Pitch: monster powers (issue #122, phase 6), as at the Pond Rink (hk 14-powers.js), adapted to soccer.
   - Flow (G.flow, by side): the team resource. Every completed pass adds SC_FLOW.pass, and each pass of a move from
     the third on adds SC_FLOW.move more; from SC_FLOW.start up to SC_FLOW.max. Everyday powers spend it.
   - Everyday powers by role: every kind has two attacking powers and two defending ones (SC_POW[kind].att, .def); a
     player brings one of each (m.pw: { att, def }, 0 or 1; picked on the Pitch tab; a CPU club's player brings the pair
     its name picks, scPwByName; a call-up brings none: m.pw null). A player on the pitch casts theirs in live play:
     the attacking power while their side has the ball, the defending one while it doesn't (a keeper's attacking power
     only when it is for the whole side). A
     side has one everyday power going at a time, for SC_POWK.secs seconds of play. Each power is a set of effects for
     the side (fx) and some for the caster alone (me): a golem who can't be knocked off the ball, a harpy who heads
     at goal from any cross, a wraith through a tackle.
   - Curses: some defending powers lay a curse instead (curse): on the opponent nearest the caster (the player they
     mark), effects on that player alone until half time (G.curses). At a stoppage the physio can lift one, at the cost
     of one of the side's substitutions (scPhysio).
   - The terrace's song (G.song, by side, 0 to SC_SONG.max): the crowd meter, filled by moves of three passes and more,
     shots on target, saves, tackles that win the ball and goals. It pays for the ultimate (SC_SONG.ult).
   - The ultimate: one per kind (SC_ULT), once a match per side, for SC_POWK.ult seconds of play, marked on the pitch
     round the player who cast it.
   - Situation powers (SC_SIT), the team's, once a match each, for flow, when the moment fits: Injury Time (behind,
     past 85'), Back in It (the kick-off after conceding), Golden Goal (extra time) and From the Spot (a penalty or a
     shoot-out kick of yours).
   - Who casts: the CPU by its skill (scCpuPowers: a Squire now and then at random; a Knight in the right third of the
     pitch, a power for the whole side first and the carrier's own in range of goal, a flow kept back early; an Archmage only what helps the player who matters,
     and its song kept while it is ahead, until the last half hour); your side the same way under Auto powers (GD.autoPow, in
     Manage and Watch), or what you press in You play (scCastMine). Every cast is logged with a reason (G.casts).
   On the pitch every power is effects (SC_FX0), merged for each side (SC_FXS) and for each player on top of their side
   (SC_FXP: the caster's own, a curse): added ones add, multiplied ones multiply. scFx(side, k) and scFxP(p, k) read
   them; they are kept from G (plain JSON: G.fxs, G.curses) and drawn again whenever those change (scFxNow).
   G adds powers, powSides, flow, song, fxs ([{ side, k: 'pow' | 'ult' | 'sit', id, n, i, ri, t }]), curses ([{ side, i,
   ri, id, n, w, by }]), ultUsed, sitUsed, spot (From the Spot waiting, by side), casts. Powers are off unless start()
   is given powers (true, or [yours, theirs]); the Realm's matches have them on. */
const SC_FLOW = { start: 2, max: 8, pass: .15, move: .1, cost: 2, curse: 3 };
const SC_SONG = { max: 100, ult: 70, move: 3, sot: 5, save: 5, tackle: 2, goal: 15 };
// (k: how strong every power is: an added effect this many times its table's, a multiplied one to this power)
// (star: a superstar's powers, each effect this many times a league kind's: src/realm/pitch/f0-stars.js)
// (starDef: a superstar's defending power lasts this many times as long; cap: the most a multiplied effect may grow to,
// by kind of effect, so no single power is extreme: phase 9's review)
const SC_POWK = { secs: 16, ult: 14, check: .5, k: 2.5, star: 1.6, starDef: 1.5, cap: { spd: 1.35, head: 2.5, tire: 2.2, drain: 2.2, foul: 2 } };
/* the effects at none. Added: shot (this side's shots beat the keeper more), aim (they're on target more), save (shots
   at this side's keeper go in less), wild (they're on target less), tk (this side's tackles win the ball more), guard
   (tackles on this side's carrier win it more: negative is safer; -1 or less and no tackle takes it), cut (this side
   cuts out more passes), safe (how often its own passes are cut out: negative is safer), touch (a poor first touch:
   negative is surer), wall (their shots don't beat this side's keeper at all), reach (yards further out a header at
   goal is tried from a cross), leech (stamina a second drawn from the nearest opponent), block (added to the odds a
   shot through their lane hits them). Multiplied: head (headers
   won), spd (this side's speed), slow (the other side's), tire (how fast this side tires), drain (how fast the other
   side does), blind (how set the other side's keeper is), foul (this side's tackles that are fouls). */
const SC_FX0 = { shot: 0, aim: 0, save: 0, wild: 0, tk: 0, guard: 0, cut: 0, safe: 0, touch: 0, wall: 0, reach: 0, leech: 0, block: 0, head: 1, spd: 1, slow: 1, tire: 1, drain: 1, blind: 1, foul: 1 };
const SC_FX_MUL = new Set(['head', 'spd', 'slow', 'tire', 'drain', 'blind', 'foul']);
// a power: id, name, what it does, and { fx (the side), me (the caster), curse ({ w: the curse's name, fx }) }
const scPw = (id, n, desc, o) => Object.assign({ id, n, desc, fx: {}, me: null, curse: null }, o, { cost: o && o.curse ? SC_FLOW.curse : SC_FLOW.cost });
const SC_POW = {
  goblin: { att: [scPw('nutmeg', 'Nutmeg', 'Through their legs: tackles on them miss far more, and the ball stays close.', { me: { guard: -.3, touch: -.05, spd: 1.06 } }), scPw('scurry', 'Scurry', 'Little legs everywhere: the whole side runs faster.', { fx: { spd: 1.07 } })],
    def: [scPw('pickpocket', 'Pickpocket', 'Quick fingers: your tackles win the ball far more often.', { fx: { tk: .1 } }), scPw('anklekick', 'Ankle Kick', 'A kick the referee never sees: the player they mark has heavy legs until half time.', { curse: { w: 'heavy legs', fx: { spd: .85 } } })] },
  kobold: { att: [scPw('emberboot', 'Ember Boot', 'A coal in the boot: their shots are harder to keep out, and truer.', { me: { shot: .1, aim: .06 } }), scPw('tunnel', 'Tunnel Run', 'Under everybody: much faster, and hard to tackle.', { me: { spd: 1.14, guard: -.15 } })],
    def: [scPw('smoke', 'Smoke', 'Smoke in front of your goal: their shots go astray.', { fx: { wild: .1 } }), scPw('cinders', 'Cinders', 'Hot coals on the grass: the other side runs slower.', { fx: { slow: .92 } })] },
  werewolf: { att: [scPw('wolfstride', 'Wolf Stride', 'On all fours: they run away from everybody.', { me: { spd: 1.2 } }), scPw('packrun', 'Pack Run', 'The pack runs together: faster, and hardly tiring.', { fx: { spd: 1.05, tire: .7 } })],
    def: [scPw('thehunt', 'The Hunt', 'The pack closes in: tackles win more, and passes are cut out.', { fx: { tk: .06, cut: .05 } }), scPw('howl', 'Howl', 'A howl in the ear: the player they mark fumbles every first touch until half time.', { curse: { w: 'shaken', fx: { touch: .12 } } })] },
  dwarf: { att: [scPw('hammershot', 'Hammer Shot', 'Hard boots, true aim: their shots beat the keeper more.', { me: { shot: .09, aim: .05 } }), scPw('anvilfoot', 'Anvil Foot', 'Planted like an anvil: tackles bounce off.', { me: { guard: -.4 } })],
    def: [scPw('shieldwall', 'Shield Wall', 'Shields across the box: their shots go in less, and passes are cut out.', { fx: { save: .05, cut: .04 } }), scPw('ironshins', 'Iron Shins', 'Tackles that win it cleanly: more won, fewer fouls.', { fx: { tk: .07, foul: .6 } })] },
  ogre: { att: [scPw('cartrush', 'Bulldoze', 'Through them like a cart: tackles hardly ever take it off them.', { me: { guard: -.5, spd: 1.05 } }), scPw('bighead', 'Big Head', 'Every ball in the air is theirs: headers are won by the whole side far more.', { fx: { head: 1.6 } })],
    def: [scPw('smother', 'Smother', 'A wall of ogre in front of goal: their shots go in less.', { fx: { save: .06 } }), scPw('crush', 'Crush', 'Every tackle a wall falling on them: won far more, and fouls more too.', { fx: { tk: .12, foul: 1.3 } })] },
  minotaur: { att: [scPw('bullrush', 'Bull Rush', 'Horns down: faster, and hard to knock off the ball.', { me: { spd: 1.12, guard: -.3 } }), scPw('horns', 'Horns', 'Head first: they win every header, and head it harder.', { me: { head: 2.2, shot: .06 } })],
    def: [scPw('gore', 'Gore', 'Horns up: tackles win the ball far more often.', { fx: { tk: .1 } }), scPw('labyrinth', 'Labyrinth', 'Lost in the maze: the player they mark is slower and fumbles their touch until half time.', { curse: { w: 'lost', fx: { spd: .9, touch: .07 } } })] },
  troll: { att: [scPw('oarreach', 'Long Reach', 'Arms like oars: the side wins more in the air, and first touches stick.', { fx: { head: 1.3, touch: -.05 } }), scPw('clubshot', 'Club Shot', 'A swing like a falling tree: much harder to keep out, if it\'s on target.', { me: { shot: .14, aim: -.04 } })],
    def: [scPw('regenerate', 'Regenerate', 'Troll blood: your side tires far slower.', { fx: { tire: .5 } }), scPw('bridgetoll', 'Bridge Toll', 'Nothing crosses the middle free: far more passes cut out.', { fx: { cut: .08 } })] },
  golem: { att: [scPw('rooted', 'Rooted', 'Rooted like a stone: nobody can knock them off the ball while it lasts.', { me: { guard: -1.2 } }), scPw('standingstone', 'Standing Stone', 'A boulder in front of their keeper: hardly set for your shots.', { fx: { blind: .7 } })],
    def: [scPw('fillthegoal', 'Fill the Goal', 'The golem fills the net: their shots go in far less.', { fx: { save: .08 } }), scPw('gravel', 'Gravel', 'Grit thrown on the grass: the other side runs slower.', { fx: { slow: .9 } })] },
  harpy: { att: [scPw('skyheader', 'Sky Header', 'Up above everyone: they win every header, and head at goal from any cross.', { me: { head: 3, reach: 9 } }), scPw('endtoend', 'End to End', 'Nobody catches her: much faster.', { me: { spd: 1.22 } })],
    def: [scPw('swoop', 'Swoop', 'Down on every pass from above: far more cut out.', { fx: { cut: .08 } }), scPw('shriek', 'Shriek', 'A cry in their ear: the player they mark can\'t hit the target until half time.', { curse: { w: 'rattled', fx: { aim: -.14 } } })] },
  elf: { att: [scPw('threadneedle', 'Thread the Needle', 'A pass through anything: your passes are hardly ever cut out.', { fx: { safe: -.09 } }), scPw('trueaim', 'True Aim', 'Every shot on target, and a little better.', { me: { aim: .14, shot: .03 } })],
    def: [scPw('eagleeye', 'Eagle Eye', 'Reads every pass: far more cut out.', { fx: { cut: .08 } }), scPw('longshadow', 'Long Shadow', 'An elf in every lane: their shots go astray, and tackles win a little more.', { fx: { wild: .06, tk: .03 } })] },
  wraith: { att: [scPw('phase', 'Phase', 'Through a tackle like smoke: tackles pass through them.', { me: { guard: -.7, spd: 1.04 } }), scPw('haunt', 'Haunt', 'Their keeper keeps looking behind them: set late for every shot.', { fx: { blind: .75 } })],
    def: [scPw('chilltouch', 'Chill Touch', 'A cold hand on the player they mark: slow and tiring until half time.', { curse: { w: 'chilled', fx: { spd: .87, tire: 1.4 } } }), scPw('fade', 'Fade', 'There and not there: their shots go astray.', { fx: { wild: .07 } })] },
  vampire: { att: [scPw('drain', 'Drain', 'Feeds on whoever marks them: the nearest opponent\'s legs drain into theirs.', { me: { leech: .06, spd: 1.04 } }), scPw('mesmerize', 'Mesmerize', 'Their keeper follows the wrong thing: set late for every shot.', { fx: { blind: .65 } })],
    def: [scPw('thrall', 'Thrall', 'The player they mark is in thrall: their shots weak and wide until half time.', { curse: { w: 'in thrall', fx: { shot: -.08, aim: -.07 } } }), scPw('bloodlust', 'Bloodlust', 'They smell blood: faster, and tackles win more.', { fx: { tk: .06, spd: 1.04 } })] },
  lich: { att: [scPw('telekinesis', 'Telekinesis', 'The ball is guided: passes hardly cut out, first touches sure.', { fx: { safe: -.1, touch: -.04 } }), scPw('cursedball', 'Cursed Ball', 'It swerves late: their shot beats the keeper more, and the keeper is set for where it was.', { me: { shot: .07 }, fx: { blind: .85 } })],
    def: [scPw('frost', 'Frost', 'A frost on the grass: the other side is much slower.', { fx: { slow: .88 } }), scPw('wither', 'Wither', 'The player they mark withers: tiring fast and slower until half time.', { curse: { w: 'withered', fx: { tire: 1.6, spd: .92 } } })] },
  zombie: { att: [scPw('relentless', 'Relentless', 'They keep coming: your side hardly tires.', { fx: { tire: .45 } }), scPw('shamble', 'Shamble', 'Slow, and never off the ball: tackles fail on them.', { me: { guard: -.4 } })],
    def: [scPw('horde', 'Horde', 'Bodies everywhere: more tackles won, more passes cut out.', { fx: { tk: .06, cut: .04 } }), scPw('rot', 'Rot', 'The player they mark rots on their feet: tiring fast until half time.', { curse: { w: 'rotting legs', fx: { tire: 1.8 } } })] },
  gorgon: { att: [scPw('stare', 'Stare', 'A look at their keeper: frozen, hardly set for anything.', { fx: { blind: .4 } }), scPw('serpentshot', 'Serpent Shot', 'It finds the gap: truer, and harder to keep out.', { me: { shot: .07, aim: .07 } })],
    def: [scPw('stonelegs', 'Stone Legs', 'The player they mark has legs of stone until half time.', { curse: { w: 'stone legs', fx: { spd: .8 } } }), scPw('stoneglance', 'Stone Glance', 'A look that stiffens the shooter: their shots go in less.', { fx: { save: .06 } })] },
  spider: { att: [scPw('silkpass', 'Silk Pass', 'A thread on every pass: far fewer cut out.', { fx: { safe: -.09 } }), scPw('eightlegs', 'Eight Legs', 'A foot for every touch: the ball sticks, and tackles miss.', { me: { touch: -.1, guard: -.25 } })],
    def: [scPw('web', 'Web', 'Threads across the grass: the other side is slower, and passes stick.', { fx: { slow: .92, cut: .04 } }), scPw('venombite', 'Venom Bite', 'The player they mark has numb legs until half time: slower, and the ball bounces off them.', { curse: { w: 'numb legs', fx: { spd: .88, touch: .06 } } })] },
  skeleton: { att: [scPw('rattleshot', 'Rattle Shot', 'It rattles in off anything: truer and a little harder to keep out.', { me: { shot: .06, aim: .07 } }), scPw('quickrelease', 'Quick Release', 'Gone before the keeper moves: set late.', { fx: { blind: .8 } })],
    def: [scPw('boneshins', 'Bone Shins', 'Rattling shins everywhere: tackles win more, and shots are kept out more.', { fx: { tk: .05, save: .03 } }), scPw('scatter', 'Scatter', 'Falls apart and gets up behind them: hardly tiring, and more passes cut out.', { fx: { tire: .7, cut: .03 } })] },
  witch: { att: [scPw('broomstick', 'Broomstick', 'A ball with ideas of its own: passes get through, and the side is quicker.', { fx: { safe: -.06, spd: 1.04 } }), scPw('hexedball', 'Hexed Ball', 'A word on the ball: their shot beats the keeper more, and the keeper is set late.', { me: { shot: .07 }, fx: { blind: .85 } })],
    def: [scPw('hex', 'Hex', 'A word on the boot of the player they mark: numb, weak and wide until half time.', { curse: { w: 'numb boot', fx: { shot: -.1, aim: -.1 } } }), scPw('fog', 'Fog', 'They can\'t see the goal: their shots go astray.', { fx: { wild: .1 } })] },
};
// the ultimates: { id, n, desc, fx (the side), me (the caster) }
const scUl = (id, n, desc, fx, me) => ({ id, n, desc, fx: fx || {}, me: me || null });
const SC_ULT = {
  goblin: scUl('swarm', 'Swarm', 'Goblins everywhere: nobody takes the ball off your side, and you take it off everybody.', { tk: .12, guard: -.2 }),
  kobold: scUl('bonfire', 'Bonfire', 'A fire on the halfway line: they run round it slowly, and your shots carry its heat.', { slow: .85, shot: .05 }),
  werewolf: scUl('fullmoon', 'Full Moon', 'The moon comes out: your side is much faster, and tackles win more.', { spd: 1.12, tk: .05 }),
  dwarf: scUl('forgewall', 'Forge Wall', 'An iron wall across your box: their shots go in far less, and passes are cut out.', { save: .12, cut: .06 }),
  ogre: scUl('avalanche', 'Avalanche', 'The ogre runs through any tackle to the box, and shoots like a landslide.', {}, { guard: -2, spd: 1.25, shot: .12 }),
  minotaur: scUl('stampede', 'Stampede', 'The whole side with its head down: faster, and hard to knock off the ball.', { spd: 1.1, guard: -.25 }),
  troll: scUl('thickhide', 'Thick Hide', 'Nothing hurts and nothing tires: your side hardly tires, and tackles bounce off.', { tire: .3, guard: -.2, tk: .05 }),
  golem: scUl('rampart', 'Rampart', 'A rampart of stone in your goal: their shots go in far less.', { save: .15 }),
  harpy: scUl('tailwind', 'Tailwind', 'A wind at your backs: much faster, and passes ride it.', { spd: 1.15, safe: -.06 }),
  elf: scUl('moonlit', 'Moonlit Pitch', 'Every line on the pitch is clear: shots on target and better, passes through.', { aim: .1, shot: .04, safe: -.08 }),
  wraith: scUl('fogbank', 'Fog Bank', 'Fog rolls over their end: their keeper can\'t find the ball, and their shots go astray.', { blind: .5, wild: .06 }),
  vampire: scUl('eclipse', 'Eclipse', 'The light goes: their keeper is set late for everything, and they slow.', { blind: .45, slow: .94 }),
  lich: scUl('gravewall', 'Grave Wall', 'A wall of the dead in your goal: in open play, nothing gets past your keeper while it lasts.', { wall: 1 }),
  zombie: scUl('risingtide', 'Rising Tide', 'More of them every second: your side never tires, and tackles win more.', { tire: .2, tk: .08 }),
  gorgon: scUl('petrify', 'Petrify', 'Their whole side half turned to stone: far slower.', { slow: .72 }),
  spider: scUl('greatweb', 'Great Web', 'A web from touchline to touchline: they are slower, and their passes stick in it.', { slow: .86, cut: .1 }),
  skeleton: scUl('bonestorm', 'Bone Storm', 'Bones in the air: your shots harder to keep out, theirs off shins.', { shot: .08, save: .05 }),
  witch: scUl('greathex', 'Great Hex', 'A word on all of them: their shots go astray, and they slow.', { wild: .12, slow: .88 }),
};
// the team's situation powers: { n, cost, desc, fx (while it lasts), secs, sta (stamina back for the side), when(side) }
const SC_SIT = {
  injurytime: { n: 'Injury Time', cost: 2, secs: 30, desc: 'Behind, past 85 minutes: one last push. Your side is faster, and its shots are truer and harder to keep out.', fx: { spd: 1.08, shot: .05, aim: .05 }, when: s => !G.so && scMinute() >= 85 && G.score[s] < G.score[1 - s] },
  backinit: { n: 'Back in It', cost: 1, secs: 20, desc: 'At the kick-off after conceding: heads up. Your side is faster and wins the ball back more for a while.', fx: { spd: 1.05, tk: .06 }, when: s => !!G.restart && G.restart.k === 'kickoff' && G.restart.why === 'the goal' && G.restart.side === s },
  goldengoal: { n: 'Golden Goal', cost: 2, secs: 20, sta: .35, desc: 'In extra time: your side gets its legs back, and its shots are truer for a while.', fx: { aim: .05 }, when: () => !G.so && scInEt() },
  fromthespot: { n: 'From the Spot', cost: 1, desc: 'A penalty or a shoot-out kick of yours: the kick is surer, and harder to save.', fx: {}, when: s => (!!G.restart && G.restart.k === 'penalty' && G.restart.side === s) || (!!GD && GD.ph === 'so' && !!GD.so && !!GD.so.cur && GD.so.cur.side === s && GD.so.cur.st === 'ready') },
};
// (From the Spot's kick: on target this much more, and the keeper's save this much less)
const SC_SPOT = { onT: .06, save: .2 };
const SC_POW_BY = {}; for (const k in SC_POW) for (const r of ['att', 'def']) for (const P of SC_POW[k][r]) SC_POW_BY[P.id] = Object.assign({ kind: k, role: r }, P);
const SC_ULT_BY = {}; for (const k in SC_ULT) SC_ULT_BY[SC_ULT[k].id] = SC_ULT[k];
// a kind's powers and ultimate added after these parts load (the superstars: src/realm/pitch/f0-stars.js)
// (k: a superstar's powers are stronger than a league kind's: each effect k times as far from doing nothing, added or
// multiplied as the merge does; and each a flow cheaper)
// (a superstar's guard stays above -1 once merged, the line where no tackle takes the ball, unless its own table
// already says nobody can tackle it, as Rooted's -1.2 does)
const scPowScale = (fx, k) => { const o = {}; for (const f in fx || {}) o[f] = SC_FX_MUL.has(f) ? Math.pow(Math.max(.05, fx[f]), k) : fx[f] * k; if (o.guard < -.95 / SC_POWK.k && !(fx.guard <= -1)) o.guard = -.95 / SC_POWK.k; return o; };
function scPowAdd(kind, att, def, ult, k) {
  if (k && k !== 1) { for (const P of att.concat(def)) { P.star = true; P.cost = Math.max(1, P.cost - 1); P.fx = scPowScale(P.fx, k); if (P.me) P.me = scPowScale(P.me, k); if (P.curse) P.curse.fx = scPowScale(P.curse.fx, k); } ult.fx = scPowScale(ult.fx, k); if (ult.me) ult.me = scPowScale(ult.me, k); }
  SC_POW[kind] = { att, def }; SC_ULT[kind] = ult;
  for (const r of ['att', 'def']) for (const P of SC_POW[kind][r]) SC_POW_BY[P.id] = Object.assign({ kind, role: r }, P);
  SC_ULT_BY[ult.id] = ult;
}
// a kind's power for a role (alt 0 or 1), and the kind's ultimate; an unknown kind plays as a skeleton
const scPowKind = kind => scOwn(SC_POW, kind) ? kind : 'skeleton';
const scPowOf = (kind, role, alt) => SC_POW[scPowKind(kind)][role === 'def' ? 'def' : 'att'][alt === 1 ? 1 : 0];
const scUltOf = kind => SC_ULT[scPowKind(kind)];
// the power roster member m brings for role ('att' | 'def'), or null (a call-up brings none)
// (the lab's pw.only, 'att' | 'def' | 'ult': that one power alone, phase 12's each power alone)
const scPowFor = (m, role) => m && m.pw && (!m.pw.only || m.pw.only === role) ? scPowOf(m.kind, role, m.pw[role]) : null;
// a CPU club's player's pair, from the name: the same every time
function scPwByName(n) { let h = 0; for (const c of String(n || '')) h = (h * 31 + c.charCodeAt(0)) | 0; h = Math.abs(h); return { att: h & 1, def: (h >> 1) & 1 }; }
const scPwOk = v => v === null || (v && typeof v === 'object');
const scPwNorm = v => v === null ? null : Object.assign({ att: v.att === 1 ? 1 : 0, def: v.def === 1 ? 1 : 0 }, ['att', 'def', 'ult'].includes(v.only) ? { only: v.only } : {});

let SC_FXS = [Object.assign({}, SC_FX0), Object.assign({}, SC_FX0)], SC_FXP = [];
// on: false for none; [yours, theirs] for one side only (the lab's powers on and off)
function scPowersStart(on) {
  G.powSides = Array.isArray(on) ? [!!on[0], !!on[1]] : [!!on, !!on];
  G.powers = G.powSides[0] || G.powSides[1];
  G.flow = [SC_FLOW.start, SC_FLOW.start]; G.song = [0, 0]; G.fxs = []; G.curses = []; G.ultUsed = [false, false]; G.sitUsed = [{}, {}]; G.spot = [false, false]; G.casts = [];
  scFxNow();
}
const scPowOn = s => !!G && !!G.powers && !!G.powSides && !!G.powSides[s];
function scFlowAdd(s, n) { if (scPowOn(s)) G.flow[s] = clamp(G.flow[s] + n, 0, SC_FLOW.max); }
// the song, from the play: k one of SC_SONG's moments
function scSongEv(s, k) { if (scPowOn(s) && G.song) G.song[s] = clamp(G.song[s] + (SC_SONG[k] || 0), 0, SC_SONG.max); }
// (strength K: an added effect K times its table's; a multiplied one to the power K, so a big cut, such as a power that
// halves the tiring, grows strong without hitting the floor: phase 9's rework found a straight scale clipped those to
// nothing, a keeper not set at all and legs that never tired, and they outweighed everything)
function scFxMerge(F, fx) { const K = SC_POWK.k; for (const k in fx || {}) { if (!(k in SC_FX0)) continue; F[k] = SC_FX_MUL.has(k) ? F[k] * Math.min(SC_POWK.cap[k] || 9, Math.pow(Math.max(.05, fx[k]), K)) : F[k] + fx[k] * K; } return F; }
// the effects of what is going now: each side's, and each player's own on top (by index in L.pl, while the same player
// is in that spot: a substitute brings none of it on)
function scFxNow() {
  SC_FXS = [Object.assign({}, SC_FX0), Object.assign({}, SC_FX0)]; SC_FXP = [];
  // (the Umbral's hexes, whether or not the match has powers: 16-umbral.js)
  if (G && G.skill) scHexFx();
  if (!G || !G.powers || !G.fxs || !L) return;
  // (a player who leaves, subbed off or sent off, takes their curse with them, and a power only for its caster; a
  // power for the whole side stays its side's)
  const here = (i, ri) => !!L.pl[i] && L.pl[i].ri === ri && !L.pl[i].off;
  G.curses = G.curses.filter(c => here(c.i, c.ri));
  G.fxs = G.fxs.filter(e => { if (e.i < 0 || here(e.i, e.ri)) return true; const P = e.k === 'ult' ? SC_ULT_BY[e.id] : e.k === 'sit' ? SC_SIT[e.id] : SC_POW_BY[e.id]; return e.k !== 'curse' && !!P && Object.keys(P.fx || {}).length > 0; });
  const mine = (i, fx) => { if (!fx) return; SC_FXP[i] = scFxMerge(SC_FXP[i] || Object.assign({}, SC_FX0), fx); };
  for (const e of G.fxs) {
    const P = e.k === 'ult' ? SC_ULT_BY[e.id] : e.k === 'sit' ? SC_SIT[e.id] : SC_POW_BY[e.id]; if (!P) continue;
    scFxMerge(SC_FXS[e.side], P.fx);
    if (P.me && e.i >= 0 && L.pl[e.i] && L.pl[e.i].ri === e.ri) mine(e.i, P.me);
  }
  for (const c of G.curses) { const P = SC_POW_BY[c.id]; if (P && P.curse) mine(c.i, P.curse.fx); }
}
const scFx = (s, k) => SC_FXS[s][k];
// player p's: their side's, and their own on top
function scFxP(p, k) {
  const v = SC_FXS[p.side][k], P = SC_FXP[p.side * SC_RULES.side + p.k];
  return P ? (SC_FX_MUL.has(k) ? v * P[k] : v + P[k]) : v;
}
// play goes on dt seconds: what is going runs down; a leech draws the nearest opponent's legs
function scPowersStep(dt) {
  if (!G.powers) return;
  let ch = false;
  for (const e of G.fxs.slice()) { e.t -= dt; if (e.t <= 0) { G.fxs.splice(G.fxs.indexOf(e), 1); ch = true; } }
  if (ch) scFxNow();
  for (let i = 0; i < SC_FXP.length; i++) {
    const P = SC_FXP[i]; if (!P || !(P.leech > 0)) continue;
    const p = L.pl[i]; if (!p || p.off) continue;
    const [q, d] = scNearest(p.x, p.y, scOut10(1 - p.side)); if (!q || d > 4) continue;
    q.sta = Math.max(SC_STA.floor, q.sta - P.leech * dt); p.sta = Math.min(1, p.sta + P.leech * dt * .5);
  }
  scCpuPowers(dt);
}
// a stoppage between halves: curses wear off
function scCursesOff() { if (G && G.curses && G.curses.length) { G.curses = []; scFxNow(); } }

/* ---------- what can be cast ---------- */
// the opponent nearest player i: who a curse of theirs lands on (outfield, not cursed already, within 15 yards), or -1
function scCurseTarget(i) {
  const p = L.pl[i]; let b = -1, bd = 15;
  L.pl.forEach((q, j) => { if (q.side === p.side || q.off || scIsGk(q) || G.curses.some(c => c.i === j)) return; const d = hyp(q.x - p.x, q.y - p.y); if (d < bd) { bd = d; b = j; } });
  return b;
}
// the everyday power player i could cast now: { i, ri, n, role, id, name, cost, desc, curse, me, ok, why }, or null
function scPowOpt(s, i) {
  if (!scPowOn(s) || !L) return null;
  const p = L.pl[i]; if (!p || p.side !== s || p.off) return null;
  // (a keeper's attacking power only when it is the side's, not its own: a keeper doesn't carry the ball up)
  const role = G.poss === s ? 'att' : 'def';
  const P = scPowFor(G.teams[s].roster[p.ri], role); if (!P || (role === 'att' && scIsGk(p) && (P.me || P.curse))) return null;
  const why = GD.ph !== 'live' ? 'Only in live play.' : G.fxs.some(e => e.side === s && (e.k === 'pow' || e.k === 'curse')) ? 'One power at a time.' : G.flow[s] < P.cost ? 'Not enough flow.' : P.curse && scCurseTarget(i) < 0 ? 'Nobody near enough to curse.' : '';
  return { i, ri: p.ri, n: p.n, role, id: P.id, name: P.n, cost: P.cost, desc: P.desc, curse: !!P.curse, me: !!P.me, ok: !why, why };
}
const scPowOpts = s => !scPowOn(s) || !L ? [] : L.pl.map((p, i) => scPowOpt(s, i)).filter(Boolean);
// the ultimate player i could cast now (a call-up has none)
function scUltOpt(s, i) {
  if (!scPowOn(s) || !L) return null;
  const p = L.pl[i]; if (!p || p.side !== s || p.off) return null;
  const m = G.teams[s].roster[p.ri]; if (!m.pw || (m.pw.only && m.pw.only !== 'ult')) return null;
  // (a player's own ultimate, the Nadir champion's: 16-umbral.js)
  const U = (typeof m.ult === 'string' && SC_ULT_OWN[m.ult]) || scUltOf(p.kind);
  const why = GD.ph !== 'live' ? 'Only in live play.' : G.ultUsed[s] ? 'One ultimate a match.' : G.song[s] < SC_SONG.ult ? 'The song isn\'t loud enough yet.' : '';
  return { i, ri: p.ri, n: p.n, id: U.id, name: U.n, desc: U.desc, ok: !why, why };
}
const scUltOpts = s => !scPowOn(s) || !L ? [] : L.pl.map((p, i) => scUltOpt(s, i)).filter(Boolean);
function scSitOpts(s) {
  if (!scPowOn(s) || !L) return [];
  return Object.entries(SC_SIT).map(([id, S]) => {
    const why = G.over ? 'The match is over.' : G.sitUsed[s][id] ? 'Once a match.' : !S.when(s) ? 'Not the moment for it.' : G.flow[s] < S.cost ? 'Not enough flow.' : '';
    return { id, name: S.n, cost: S.cost, desc: S.desc, ok: !why, why };
  });
}

/* ---------- casting ---------- */
// (every cast is a commit point: a power spent, an ultimate or a situation power used, never given back by a reload)
function scCastLog(s, k, id, n, p, why) { G.casts.push({ side: s, k, id, n, ri: p ? p.ri : -1, who: p ? p.n : G.teams[s].name, min: scMinute(), why: why || '' }); GD.commit = k; }
// side s's player i casts their everyday power. '' when cast, or why not
function scCast(s, i, why) {
  const o = scPowOpt(s, i); if (!o) return 'No power to cast.'; if (!o.ok) return o.why;
  const p = L.pl[i], P = SC_POW_BY[o.id];
  G.flow[s] -= o.cost;
  if (P.curse) {
    const j = scCurseTarget(i), q = L.pl[j];
    G.curses.push({ side: q.side, i: j, ri: q.ri, id: P.id, n: P.n, w: P.curse.w, by: p.n });
    // (the cast counts as the side's one at a time for its seconds, as any power does; the curse itself lasts to half time)
    G.fxs.push({ side: s, k: 'curse', id: P.id, n: P.n, i, ri: p.ri, t: SC_POWK.secs });
    scCastLog(s, 'curse', P.id, P.n, p, why);
    scFxNow(); scEv('curse', p.n, q.n);
    GD.msg = `${p.n} casts ${P.n}: ${q.n} has ${P.curse.w} until half time.`; GD.big = { k: 'power', w: P.n };
    return '';
  }
  // (a superstar's defending power lasts half as long again: SC_POWK.starDef)
  G.fxs.push({ side: s, k: 'pow', id: P.id, n: P.n, i, ri: p.ri, t: SC_POWK.secs * (P.star && P.role === 'def' ? SC_POWK.starDef : 1) });
  scCastLog(s, 'pow', P.id, P.n, p, why);
  scFxNow(); scEv('power', p.n, P.n);
  GD.msg = `${p.n} casts ${P.n}.`; GD.big = { k: 'power', w: P.n };
  return '';
}
function scCastUlt(s, i, why) {
  const o = scUltOpt(s, i); if (!o) return 'No ultimate to cast.'; if (!o.ok) return o.why;
  const p = L.pl[i];
  G.song[s] -= SC_SONG.ult; G.ultUsed[s] = true;
  G.fxs.push({ side: s, k: 'ult', id: o.id, n: o.name, i, ri: p.ri, t: SC_POWK.ult });
  scCastLog(s, 'ult', o.id, o.name, p, why);
  scFxNow(); scEv('ult', p.n, o.name);
  GD.msg = `${p.n} casts ${o.name}! ${o.desc}`; GD.big = { k: 'ult', w: o.name };
  return '';
}
function scCastSit(s, id, why) {
  const o = scSitOpts(s).find(x => x.id === id); if (!o) return 'No such power.'; if (!o.ok) return o.why;
  const S = SC_SIT[id];
  G.flow[s] -= S.cost; G.sitUsed[s][id] = true;
  if (S.sta) for (const p of scOn(s)) p.sta = Math.min(1, p.sta + S.sta);
  if (id === 'fromthespot') G.spot[s] = true;
  else G.fxs.push({ side: s, k: 'sit', id, n: S.n, i: -1, ri: -1, t: S.secs || 20 });
  scCastLog(s, 'sit', id, S.n, null, why);
  scFxNow(); scEv('sit', G.teams[s].name, S.n);
  GD.msg = `${G.teams[s].name}: ${S.n}.`; GD.big = { k: 'power', w: S.n };
  return '';
}
// the physio: at a stoppage, side s's cursed player i is seen to, at the cost of one of the side's substitutions
function scPhysio(s, i, why) {
  if (!scPowOn(s) && !(G && G.curses && G.curses.length)) return 'No curse to lift.';
  const c = (G.curses || []).find(x => x.i === i && x.side === s); if (!c) return 'That player has no curse on them.';
  if (!L.pl[i] || L.pl[i].off || L.pl[i].ri !== c.ri) return 'That player has left the pitch.';
  if (!scStopped() || G.so) return 'The physio comes on at a stoppage.';
  if (G.subs[s] >= SC_SUB.max) return `All ${SC_SUB.max} substitutions are used: the physio can't come on.`;
  // (it costs a change, but it isn't one: nobody comes on or off, so it's in the casts, not the changes)
  G.curses.splice(G.curses.indexOf(c), 1); G.subs[s]++;
  scCastLog(s, 'physio', c.id, c.n, L.pl[i], why);
  scFxNow(); scEv('physio', L.pl[i].n, c.w);
  GD.msg = `The physio sees to ${L.pl[i].n}: the ${c.w} lifted, for one of ${G.teams[s].name}'s changes.`;
  return '';
}
// From the Spot waiting for side s's kick: used up by it (scPenKick)
function scSpotTake(s) { if (G.spot && G.spot[s]) { G.spot[s] = false; return true; } return false; }

/* ---------- who casts ---------- */
// how much a power does, for an Archmage's choice: its effects' size (a multiplied one by its log), the side's and its own
// the CPU's pick among powers it could cast: an Archmage the strongest; a Knight one drawn by strength (a stronger power
// more often)
function scPowPick(list, sk) { if (!list.length) return null; if (sk >= 2) return list.slice().sort((a, b) => scPowVal(b.id) - scPowVal(a.id))[0]; const w = list.map(o => .2 + scPowVal(o.id)); let r = R() * w.reduce((a, b) => a + b, 0); for (let k = 0; k < list.length; k++) { r -= w[k]; if (r <= 0) return list[k]; } return list[list.length - 1]; }
// (a superstar's power counts double: a side builds its casting round its superstar)
function scPowVal(id) { const P = SC_POW_BY[id]; if (!P) return 0; let v = 0; for (const fx of [P.fx, P.me, P.curse && P.curse.fx]) for (const k in fx || {}) v += SC_FX_MUL.has(k) ? Math.abs(Math.log(Math.max(.05, fx[k]))) * 2.5 : Math.abs(fx[k]) * (k === 'guard' ? 3 : k === 'reach' ? .1 : k === 'block' ? 4 : 10); return P.star ? v * 2 : v; }
// is side s's casting the CPU's now (the other side, or yours under Auto powers in Manage and Watch)
const scCpuCasts = s => scPowOn(s) && (s !== GD.you || (GD.mode !== 'play' && GD.autoPow !== false));
/* a side's casting, a couple of times a second in live play: sk 0 a Squire (now and then, anything), 1 a Knight (in the
   right third: a power for the whole side first, the carrier's own in range of goal; a flow kept back before the last quarter), 2 an Archmage (a power for
   the caster only on the player who matters; the song kept while it is ahead, until the last half hour) */
function scCpuPowers(dt) {
  if (GD.ph !== 'live') return;
  L.powT = (L.powT || 0) - dt; if (L.powT > 0) return; L.powT = SC_POWK.check;
  for (const s of [0, 1]) {
    if (!scCpuCasts(s)) continue;
    const sk = G.skill[s], has = G.poss === s, up = scUp(s, L.ball.x), h = scHand(), lead = G.score[s] - G.score[1 - s], m = scMinute();
    // the right third: theirs with the ball, your own without it
    const right = has ? up > 62 : up < 40;
    for (const o of scSitOpts(s)) if (o.ok && (sk > 0 || R() < .2)) { scCastSit(s, o.id, sk > 0 ? 'the moment fits' : 'at random'); break; }
    const near = list => list.slice().sort((a, b) => hyp(L.pl[a.i].x - L.ball.x, L.pl[a.i].y - L.ball.y) - hyp(L.pl[b.i].x - L.ball.x, L.pl[b.i].y - L.ball.y))[0];
    const us = scUltOpts(s).filter(o => o.ok);
    if (us.length) {
      // (an Archmage: when it isn't ahead, or in the last half hour; never early with the match won)
      const go = sk === 0 ? R() < .08 : sk === 1 ? right : right && (lead <= 0 || m >= 60 || scInEt());
      if (go) { const u = us.find(o => o.i === h) || near(us); scCastUlt(s, u.i, sk === 0 ? 'at random' : sk === 2 ? (lead < 0 ? 'behind' : 'a close finish') : has ? 'in their third' : 'defending the box'); continue; }
    }
    const os = scPowOpts(s).filter(o => o.ok); if (!os.length) continue;
    // (one curse a half from a CPU side: it lays it while there's time in the half for it to tell)
    const half0 = G.half === 1 ? 0 : G.half === 2 ? 45 : 90, cursed = G.casts.some(c => c.side === s && c.k === 'curse' && c.min >= half0), curseTime = !cursed && (G.half === 1 ? m < 35 : G.half === 2 && m < 80);
    // (a Squire too: its curse, at random, only by the rule)
    if (sk === 0) { const so = os.filter(o => !o.curse || curseTime); if (so.length && R() < .06) { const o = so[(R() * so.length) | 0]; scCast(s, o.i, 'at random'); } continue; }
    // (a Knight keeps a flow back before the last twenty minutes, for a situation power; an Archmage spends it as it comes)
    let keep = sk === 1 && m < 70 ? 1 : 0;
    // (a Knight and up lays a curse when it fits, anywhere on the pitch, while there's time in the half for it to tell:
    // on their player on the ball, one of their best shooters, or whoever marks its own best attacker)
    if (!has && curseTime) {
      const top = L.pl.filter(q => q.side !== s && !q.off && !scIsGk(q)).sort((a, b) => b.r.shoot - a.r.shoot).slice(0, 3).map(q => q.ri);
      const ours = L.pl.filter(q => q.side === s && !q.off && !scIsGk(q)).sort((a, b) => b.r.shoot - a.r.shoot)[0], mk = ours ? scNearest(ours.x, ours.y, scOut10(1 - s))[0] : null;
      const cu = os.filter(o => o.ok && o.curse && G.flow[s] - o.cost >= keep).map(o => { const j = scCurseTarget(o.i), q = L.pl[j]; return { o, why: j === h ? 'cursing their player on the ball' : q && top.includes(q.ri) ? 'cursing one of their best shooters' : q && q === mk ? 'cursing the player marking their best attacker' : '' }; }).find(x => x.why);
      if (cu && R() < (sk === 2 ? 1 : .7)) { scCast(s, cu.o.i, cu.why); continue; }
    }
    // (and keeps the flow for its curse while it has one to lay this half)
    const curser = curseTime && L.pl.some(p => p.side === s && !p.off && (scPowFor(G.teams[s].roster[p.ri], 'def') || {}).curse);
    if (curser) keep = Math.max(keep, SC_FLOW.curse);
    // (anywhere on the pitch, now and then, a power for the whole side: it lasts through a change of the ball; an
    // Archmage's the strongest it has; a superstar's whenever it can)
    if (!right) {
      // (a superstar's defending power for itself too, its side without the ball: the wall it makes is where it stands)
      const any = os.filter(o => (!o.me || (o.role === 'def' && SC_POW_BY[o.id].star)) && !o.curse && G.flow[s] - o.cost >= keep); if (!any.length || R() > (any.some(o => SC_POW_BY[o.id].star) ? 1 : .35)) continue;
      const pk = scPowPick(any, sk);
      scCast(s, pk.i, 'for the whole side'); continue;
    }
    // (a curse only by the branch above's rule: one a half, while there's time for it)
    const afford = os.filter(o => G.flow[s] - o.cost >= keep && (!o.curse || curseTime));
    // with the ball: a power for the whole side; the carrier's own power when they're in range of goal (a power for the
    // caster alone is wasted on anyone else, and on a carrier about to pass it on: a Knight now and then all the same)
    const own = afford.find(o => o.i === h && o.me), wide = afford.filter(o => !o.me);
    const pick = has ? (own && up > 76 ? own : wide.length ? scPowPick(wide, sk) : sk === 1 && R() < .25 ? own : null) : afford.length ? scPowPick(afford, sk) : null;
    if (!pick || R() > (sk === 2 ? 1 : .5)) continue;
    scCast(s, pick.i, has ? (pick === own ? 'on the ball in range of goal' : 'in their third') : pick.curse ? 'cursing the player they mark' : 'defending their third');
  }
}
// at a stoppage (a whistle's restart, a shoot-out kick): the situation powers that fit, for the sides the CPU casts for
function scCpuSits() {
  if (!G.powers) return;
  for (const s of [0, 1]) { if (!scCpuCasts(s)) continue; const sk = G.skill[s]; for (const o of scSitOpts(s)) if (o.ok && (sk > 0 || R() < .2)) { scCastSit(s, o.id, sk > 0 ? 'the moment fits' : 'at random'); break; } }
}
// the physio for the sides the CPU runs, at a whistle: a Knight and up lifts a curse while it has a change to spare
// beyond one for tired legs, a quarter of an hour of the half is left, and the curse is on one of its four best
function scCpuPhysio() {
  if (!G.curses || !G.curses.length) return;
  for (const s of [0, 1]) {
    if (scYourSubs() && s === GD.you) continue;
    // (a change to spare, kept for the tired legs; and a quarter of an hour or more of the half left for it to matter)
    const m = scMinute(), left = G.half === 1 ? 45 - m : G.half === 2 ? 90 - m : 0;
    if (G.skill[s] < 1 || G.subs[s] >= SC_SUB.max - 1 || left < 15) continue;
    // (only for a player who matters: one of its four best, shooting and tackling together)
    const best = L.pl.filter(p => p.side === s && !p.off && !scIsGk(p)).sort((a, b) => (b.r.shoot + b.r.tackle) - (a.r.shoot + a.r.tackle)).slice(0, 4).map(p => p.ri);
    const c = G.curses.find(x => x.side === s && best.includes(x.ri)); if (c) scPhysio(s, c.i, `${c.w} on ${L.pl[c.i].n}, ${Math.round(left)} minutes of the half left`);
  }
}
/* by hand: 'pow' (your player's power), 'ult' (the ultimate: your player's, else whoever has one), 'sit' (the first
   situation power that fits). '' when cast, or why not */
function scCastMine(k) {
  if (!GD || !G || !G.teams) return 'No match.';
  const s = GD.you; if (!scPowOn(s)) return 'Powers are off.';
  if (k === 'sit') { const o = scSitOpts(s).find(x => x.ok); return o ? scCastSit(s, o.id, 'by hand') : 'No situation power fits now.'; }
  const me = scHandsOn() ? scMe() : scHand() >= 0 && L.pl[scHand()].side === s ? scHand() : -1;
  if (k === 'ult') { const o = (me >= 0 && scUltOpt(s, me)) || scUltOpts(s).find(x => x.ok) || scUltOpts(s)[0]; return o ? scCastUlt(s, o.i, 'by hand') : 'No ultimate.'; }
  if (me < 0) return 'Nobody of yours on the ball.';
  return scCast(s, me, 'by hand');
}
