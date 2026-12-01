/* The Hoarfrost Pitch's superstars (issue #122, phase 9), inside the wSC scope: each superstar's soccer ratings, size
   and nerve, and its powers, added to the engine's own tables after its parts load, as the Lists' are
   (lists/j0-stars.js). Plain assignments and one call each (scPowAdd), nothing declared. Ratings are [pace, touch,
   pass, vision, shoot, tackle, head, keep, stam] (SC_STATS); each has two attacking and two defending powers (picked on
   the Pitch tab), one of the defending ones a curse, and an ultimate. Effects use only the engine's own (SC_FX0). Every
   id here ends in 'sc', so it is never one of the engine's own (13-powers.js) or another engine's
   (test/realm_pitch_stars.py asserts both). A superstar is never picked for a CPU side by kind: the Realm only ever
   sends one as your own player. */

// The Phoenix: fast, fearless, the best shot on the snow (it is on fire already). Rebirth: its side rises, legs and all.
SC_KIND.phoenix = [10, 9, 7, 8, 11, 5, 7, 5, 9]; SC_SIZE.phoenix = 1; SC_NERVE.phoenix = .9;
scPowAdd('phoenix',
  [scPw('flameshotsc', 'Flame Shot', 'The ball leaves the boot alight: their shots are far harder to keep out, and truer.', { me: { shot: .1, aim: .06 } }),
    scPw('firewingsc', 'Fire Wings', 'On wings of flame: much faster, and hard to knock off the ball.', { me: { spd: 1.16, guard: -.3 } })],
  [scPw('ashcloudsc', 'Ash Cloud', 'A curse: ash in the eyes of the player they mark, their shots weak and wide until half time.', { curse: { w: 'ash in the eyes', fx: { aim: -.12, shot: -.05 } } }),
    scPw('heatsc', 'Wall of Heat', 'The air shimmers in front of your goal: their shots go astray.', { fx: { wild: .1 } })],
  scUl('rebirthsc', 'Rebirth', 'Your side rises from the ashes: it hardly tires, runs faster, and its shots are harder to keep out.', { tire: .2, spd: 1.06, shot: .05 }));

// The Kraken: eight arms, the best keeper there is, and a back line no pass gets round; slow feet. From the Depths:
// tentacles fill your box.
SC_KIND.kraken = [5, 9, 9, 8, 7, 10, 9, 12, 8]; SC_SIZE.kraken = 1.5; SC_NERVE.kraken = .8;
scPowAdd('kraken',
  [scPw('tentaclepasssc', 'Tentacle Pass', 'Eight arms for the ball: your passes are hardly ever cut out, and first touches stick.', { fx: { safe: -.12, touch: -.05 } }),
    scPw('inkshotsc', 'Ink Shot', 'A cloud of ink in front of their keeper: set late for every shot.', { fx: { blind: .6 } })],
  [scPw('inkcloudsc', 'Ink Cloud', 'A curse: ink in the eyes of the player they mark, every first touch fumbled and slower, until half time.', { curse: { w: 'ink in the eyes', fx: { touch: .12, spd: .92 } } }),
    scPw('armsoutsc', 'Arms Out', 'A tentacle in every lane: far more passes cut out, and tackles win more.', { fx: { cut: .1, tk: .05 } })],
  scUl('depthssc', 'From the Depths', 'Tentacles fill your box: their shots go in far less, and their passes are cut out.', { save: .14, cut: .08 }));

// The Behemoth: a wall that moves, the biggest thing on the pitch, every header its own; no feet. Earthquake: the
// pitch heaves under the other side.
SC_KIND.behemoth = [5, 6, 6, 6, 9, 12, 12, 8, 11]; SC_SIZE.behemoth = 1.7; SC_NERVE.behemoth = .9;
scPowAdd('behemoth',
  [scPw('mossploughsc', 'Moss Plough', 'Straight through them like a landslide: nothing knocks it off the ball while it lasts.', { me: { guard: -1.2, spd: 1.05 } }),
    scPw('rockfallsc', 'Rockfall', 'A shot and a header like falling rock: harder to keep out, and every ball in the air its own.', { me: { shot: .12, head: 2.2 } })],
  [scPw('stompsc', 'Stomp', 'A curse: the ground shakes under the player they mark, heavy legs until half time.', { curse: { w: 'heavy ground', fx: { spd: .82 } } }),
    scPw('boulderwallsc', 'Boulder Wall', 'Boulders across your box: their shots go in less, and tackles win more.', { fx: { save: .07, tk: .05 } })],
  scUl('earthquakesc', 'Earthquake', 'The pitch heaves under the other side: they are far slower.', { slow: .7 }));

// The Djinn: all guile, the best feet and the best eye on the pitch, light in the tackle. Three Wishes grants three at
// once.
SC_KIND.djinn = [10, 12, 11, 11, 10, 6, 6, 6, 8]; SC_SIZE.djinn = .9; SC_NERVE.djinn = .7;
scPowAdd('djinn',
  [scPw('wishshotsc', 'Wish Shot', 'It goes where it was wished: their shots on target, and harder to keep out.', { me: { aim: .14, shot: .05 } }),
    scPw('vanishsc', 'Vanishing Ball', 'The ball is gone and back again: tackles miss them, and it sticks to their feet.', { me: { guard: -.8, touch: -.1 } })],
  [scPw('miragesc', 'Mirage', 'A curse: a mirage on the pitch, and the player they mark shoots wide and fumbles until half time.', { curse: { w: 'a mirage', fx: { aim: -.1, touch: .06 } } }),
    scPw('smokebodysc', 'Smoke Body', 'Half smoke in front of your goal: their shots go astray, and passes are cut out.', { fx: { wild: .08, cut: .04 } })],
  scUl('threewishessc', 'Three Wishes', 'Three at once: shots harder to keep out, passes that get through, and tackles that win the ball.', { shot: .05, safe: -.08, tk: .06 }));

// The Hydra: three heads, the nerves of nine, and legs that never stop. Regrow: nothing hurts it and nothing tires it.
SC_KIND.hydra = [9, 9, 9, 9, 10, 9, 10, 6, 11]; SC_SIZE.hydra = 1.2; SC_NERVE.hydra = 1;
scPowAdd('hydra',
  [scPw('threeheadsc', 'Three Heads', 'Three heads for every cross: the side wins far more in the air, and heads it truer.', { fx: { head: 1.6, aim: .04 } }),
    scPw('regrowlegssc', 'Regrow Legs', 'Cut one off and two grow back: your side tires half as fast.', { fx: { tire: .5 } })],
  [scPw('venomspitsc', 'Venom Spit', 'A curse: venom in the legs of the player they mark, tiring fast and slower until half time.', { curse: { w: 'venom', fx: { tire: 1.8, spd: .92 } } }),
    scPw('coilsc', 'Coil', 'Coiled round the ball: your tackles win it far more often.', { fx: { tk: .1 } })],
  scUl('regrowsc', 'Regrow', 'Nothing hurts it and nothing tires it: your side hardly tires, tackles bounce off, and yours win more.', { tire: .2, guard: -.2, tk: .06 }));

// The Frost Wyrm (kind frostwyrm): strong at everything, cold and steady, and at home on the snow. Blizzard: the snow
// comes down on the other side.
SC_KIND.frostwyrm = [9, 9, 9, 9, 10, 10, 10, 7, 10]; SC_SIZE.frostwyrm = 1.3; SC_NERVE.frostwyrm = .85;
scPowAdd('frostwyrm',
  [scPw('iceshotsc', 'Ice Shot', 'A shot frozen hard: harder to keep out, and their keeper is set for where it was.', { me: { shot: .1 }, fx: { blind: .85 } }),
    scPw('frostwingsc', 'Frost Wing', 'A wingbeat of cold air: the other side runs slower.', { fx: { slow: .9 } })],
  [scPw('rimesc', 'Rime', 'A curse: rime on the legs of the player they mark, slower and tiring until half time.', { curse: { w: 'rime', fx: { spd: .85, tire: 1.3 } } }),
    scPw('coldbloodsc', 'Cold Blood', 'No nerves at all in front of your goal: their shots go in less, and your tackles foul less.', { fx: { save: .05, foul: .7 } })],
  scUl('blizzardsc', 'Blizzard', 'A blizzard on the other side: they are far slower, and their shots go astray.', { slow: .8, wild: .08 }));
