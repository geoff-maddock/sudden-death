/* w170: the feel of soccer (issue #122, phase 13), as w158 is jousting's and w96 hockey's. Sound at the Pitch, the
   Pitch's own music (w160's row), tips, medals and the Quick start.

   Sound. Built from Sudden Death's own tone and noise (src/app/sound.js), following your Sound effects setting, only
   while the Pitch is on screen and never in LAB, from the engine's events (wSC.onEv), its beats (wSC.onPhase), the end
   (wSC.onOver), and a short look of our own at the play (wPitchKickBeat, on a timer: a pass struck, a move growing):
   - the kick: a soft thump for a pass, a harder one for a shot (and each kick of the shoot-out);
   - the net: a swish as a goal goes in;
   - the whistle: a short blast for a foul or an offside, two at half time and before extra time, three at full time;
   - the abbey bell: at half time and at full time, over the whistle;
   - the terrace: a swell when a move of yours reaches five passes (once a move), a roar for a goal of yours, a groan
     for one of theirs; at the end a match from the world, and an exhibition you play, sounds by its result (a roar for
     a win, a low note and a groan for a loss); an exhibition you only watch ends on the roar.
   The kick-about wall (practice) has the kicks and the net, and no whistle, bell or terrace.
   Music. The Pitch's own tune (w26's g_sheet, "Hoarfrost Pitch") plays on the Pitch view: calm between matches, fight
   in a match, hype at a penalty and in the shoot-out (w160's W_GRD_MUSIC.pitch, #120). A match against the Nadir (the
   Lich or its hexes) keeps whatever played before.
   Tips. TIPS.w_pitch once your team can play soccer (W_PCU.minOwn players of your own), TIPS.w_fboot once you have won
   a soccer match, TIPS.w_pitchplay the first time you play a match of your own by hand.
   Medals, on SD's ACH, from matches from the world (exhibitions and the wall don't count; a conceded one doesn't):
   soccer matches won (realmPitchWins), Frost Boots (realmFrostBoots), hat-tricks by one of your own players (a call-up's
   don't count: the match's own lines, WG.scg.games[0].line, as hockey's medal reads them) (realmScHatTricks), clean sheets (realmCleanSheets: they score nothing, whoever wins the shoot-out), shoot-outs won
   (realmShootouts) and goals of yours at the end of a move of ten passes or more (realmTenPassGoals: the goal's log
   line keeps its move, the engine's own count of completed passes).
   The Quick start: soccer's four steps (on the ball, the shot, without it, the shoot-out; the screenshots from
   test/realm_quick_shots.py pitch), with its button beside How to play on the Pitch's bar.
   wPitchKickBeat() the timer's look at the play, wPitchWhistle(n) n blasts, wPitchBell() the abbey bell
   Loads after w112-quickstart.js (it joins W_QUICK) and before w138-petfeel.js (the pets' tab stays the last).
   Wraps: wSC.onEv (wW170OnEv: the kicks, the net, the whistle, the terrace), wSC.onPhase (wW170OnPhase: half time),
   wSC.onOver (wW170OnOver: full time and the end), wPitchSettle (wW170PitchSettle: the medals), wBootWon (wW170BootWon),
   renderHelp (wW170RenderHelp: #wHelpPitchFeel after #wHelpPitchCup). */

const wPitchSoundOn = () => !LAB && SET.sfx !== false && UI.view === 'pitch' && !!wSC.G && !!wSC.G.teams;
const W_PITCH_SND = { beat: 40, pass: [220, .2], shot: [260, .34], net: [3200, .2], whistle: 2900, bell: 330, groan: [480, .12], swell: 5 };
// (g: the match these belong to; tries: the passes struck so far; armed: the next move of yours to reach five passes swells)
const WSCS = { g: null, tries: 0, armed: true };
function wPitchSndMatch() { const G = wSC.G; if (WSCS.g !== G) Object.assign(WSCS, { g: G, tries: G && G.passTry ? G.passTry[0] + G.passTry[1] : 0, armed: true }); return G; }
const wPitchYard = () => !!(wSC.G && wSC.G.yard);
const wPitchKick = big => { const K = big ? W_PITCH_SND.shot : W_PITCH_SND.pass; noise(big ? .07 : .05, K[1], K[0], 1.4); tone(big ? 80 : 95, big ? .08 : .05, 'sine', big ? .1 : .06, -35); };
const wPitchNet = () => { noise(.28, W_PITCH_SND.net[1], W_PITCH_SND.net[0], .8, .02, -1600); };
function wPitchWhistle(n) { let t = 0; for (let i = 0; i < n; i++) { const d = i === n - 1 && n > 1 ? .55 : .22; tone(W_PITCH_SND.whistle, d, 'triangle', .045, 0, t); tone(W_PITCH_SND.whistle + 180, d, 'sine', .015, 0, t); t += d + .1; } }
function wPitchBell() { for (const [k, t] of [[1, .35], [1, 1.5]]) { tone(W_PITCH_SND.bell * k, 1.4, 'triangle', .06, 0, t); tone(W_PITCH_SND.bell * 2.01, 1, 'sine', .02, 0, t); } }
const wPitchGroan = () => { noise(.9, W_PITCH_SND.groan[1], W_PITCH_SND.groan[0], .6, 0, -250); tone(200, .6, 'triangle', .04, -60); };
const wPitchMine = () => (wSC.GD && wSC.GD.you === 1 ? 1 : 0);
// the timer's look at the play: a pass struck (the engine counts each try), and a move of yours growing to five passes
function wPitchKickBeat() {
  if (!wPitchSoundOn() || wSC.paused || wSC.phase !== 'live') return;
  const G = wPitchSndMatch(), L = wSC.L; if (!G || !G.passTry || !L) return;
  const n = G.passTry[0] + G.passTry[1]; if (n > WSCS.tries) wPitchKick(false); WSCS.tries = n;
  const M = L.move; if (!M || wPitchYard()) return;
  // (once a move: armed while it is short, heard as it reaches five passes)
  if (M.side !== wPitchMine() || M.n < W_PITCH_SND.swell) { WSCS.armed = true; return; }
  if (WSCS.armed) { WSCS.armed = false; sfx.crowd(.7); }
}
setInterval(wPitchKickBeat, W_PITCH_SND.beat);
const wW170OnEv = wSC.onEv;
wSC.onEv = e => {
  if (wW170OnEv) wW170OnEv(e);
  try {
    if (!wPitchSoundOn() || !e) return;
    wPitchSndMatch();
    if (e.k === 'shot' || e.k === 'so') wPitchKick(true);
    else if (e.k === 'goal') {
      wPitchNet();
      if (wPitchYard()) return;
      const G = wSC.G, last = (G.log || []).filter(x => x.k === 'goal').slice(-1)[0], s = last ? last.side : e.side;
      if (s === wPitchMine()) sfx.crowd(2); else wPitchGroan();
    } else if ((e.k === 'foul' || e.k === 'offside') && !wPitchYard()) wPitchWhistle(1);
  } catch (er) { console.error(er); }
};
const wW170OnPhase = wSC.onPhase;
wSC.onPhase = ph => {
  if (wW170OnPhase) wW170OnPhase(ph);
  try {
    if (!wPitchSoundOn() || wPitchYard() || ph !== 'break') return;
    // (half time: two blasts and the bell; before extra time, the two blasts alone)
    wPitchWhistle(2); if (wSC.G.half === 2) wPitchBell();
  } catch (er) { console.error(er); }
};
const wW170OnOver = wSC.onOver;
wSC.onOver = s => {
  if (wW170OnOver) wW170OnOver(s);
  try {
    if (!wPitchSoundOn() || !s || wPitchYard()) return;
    wPitchWhistle(3); wPitchBell();
    if (!(WSC && WSC.world) && wSC.mode === 'watch') { sfx.crowd(1.6); return; }
    if (s.win === wPitchMine()) sfx.crowd(WSC && WSC.world ? 2.2 : 1.6); else { sfx.bad(); wPitchGroan(); }
  } catch (er) { console.error(er); }
};

/* (the Pitch's own music on the Pitch view: w160's W_GRD_MUSIC.pitch, #120) */

/* ---------- tips ---------- */
Object.assign(TIPS, {
  w_pitch: ['Soccer', 'Your team is big enough for soccer. On the Team screen (C), the Pitch tab picks your eleven, the formation and the bench (call-ups fill the rest), and Play a match plays a club. Sister Hogline at the Hoarfrost Pitch books a MATCH too.'],
  w_fboot: ['The Frost Boot', 'Soccer has its own cup, every week. Ask Sister Hogline at the Hoarfrost Pitch about the CUP, or use the Frost Boot button on the Pitch tab.'],
  w_pitchplay: ['Playing a match', 'You play the player on the ball (the dashed yellow ring): WASD to run, J to pass (hold for a through ball), Space to shoot (hold to wind up), L to cross. Without the ball, J tackles, Space slides, Shift presses and E switches. Quick start shows each step.'],
});
function wPitchTips() {
  if (LAB || !SET.tips || !WG || !RUN || UI.screen !== 'run') return;
  if (UI.view === 'pitch') { if (wSC.mode === 'play' && WSC && WSC.world && !WSC.over && wSC.phase === 'live') tip('w_pitchplay'); return; }
  if (UI.view !== 'world') return;
  if (wRoster().length >= W_PCU.minOwn) tip('w_pitch');
  if (WG.scg && WG.scg.w > 0) tip('w_fboot');
}
setInterval(wPitchTips, 700);

/* ---------- medals ---------- */
ACH.push(
  { id: 'w_pitch', n: 'Hoarfrost Eleven', d: 'Win soccer matches at the Hoarfrost Pitch', stat: 'realmPitchWins', at: [1, 10, 30] },
  { id: 'w_fboot', n: 'Frozen Footed', d: 'Win the Frost Boot', stat: 'realmFrostBoots', at: [1, 3, 8] },
  { id: 'w_schat', n: 'Three in the Net', d: 'One of your players scores three goals in a soccer match', stat: 'realmScHatTricks', at: [1, 3, 10] },
  { id: 'w_scclean', n: 'Nothing Past Us', d: 'Keep a clean sheet: the other side scores nothing in a soccer match', stat: 'realmCleanSheets', at: [1, 5, 20] },
  { id: 'w_scpens', n: 'Nerves of Ice', d: 'Win a soccer match in the shoot-out', stat: 'realmShootouts', at: [1, 3, 10] },
  { id: 'w_tenpass', n: 'Ten Passes', d: 'Score at the end of a move of ten passes or more', stat: 'realmTenPassGoals', at: [1, 3, 10] },
);
const wW170PitchSettle = wPitchSettle;
wPitchSettle = function (sum) {
  const S = sum || {}, m = wW170PitchSettle.apply(this, arguments);
  if (LAB || S.text === 'conceded') return m;
  const sc = S.score || [0, 0];
  if (S.win === 0) achAdd('realmPitchWins', 1);
  if (S.win === 0 && S.by === 'so') achAdd('realmShootouts', 1);
  if (sc[1] === 0) achAdd('realmCleanSheets', 1);
  // (a hat-trick is one of your own players': the match's own lines, as hockey's medal reads them; a call-up has none)
  const L = (WG.scg && WG.scg.games[0] && WG.scg.games[0].line) || {}, hat = Object.values(L).filter(r => (r.g || 0) >= 3).length; if (hat) achAdd('realmScHatTricks', hat);
  const ten = (S.goals || []).filter(g => g.side === 0 && !g.own && (g.move || 0) >= 10).length; if (ten) achAdd('realmTenPassGoals', ten);
  return m;
};
const wW170BootWon = wBootWon;
wBootWon = function () { wW170BootWon.apply(this, arguments); if (!LAB) achAdd('realmFrostBoots', 1); };

/* ---------- the Quick start ---------- */
W_QUICK.push({ id: 'pitch', n: 'Soccer', where: 'the Hoarfrost Pitch', more: 'wPitchHow',
  lede: 'You play the player of yours nearest the ball; the rest of your side plays on around you, and your keeper is always the CPU\'s. Leave the keys alone for two seconds and your player plays on by themselves.',
  steps: [
    { img: 'pitch-ball', h: 'On the ball: run and pass', t: 'The dashed yellow ring is you. WASD or the arrows run. Tap J to pass to the teammate most the way you steer; hold J for a through ball into the space ahead of them (further the longer you hold). L crosses from out wide, or lofts it anywhere else.' },
    { img: 'pitch-shot', h: 'Shoot with Space', t: 'Hold Space to wind up (the bar beside your player fills: harder, but wilder), then let go. Steer up or down the screen as you let go for one corner or the other, or nothing for the middle. Held too long, it goes on its own.' },
    { img: 'pitch-defend', h: 'Without the ball', t: 'J is a standing tackle: safe, and it often misses. Space slides in: it wins the ball more often, but late or from behind it\'s a foul, and in your box a penalty. Hold Shift to press the carrier hard (it tires your player), and E switches to the player of yours nearest the ball.' },
    { img: 'pitch-so', h: 'Set pieces and penalties', t: 'A corner, free kick, throw-in or penalty of yours stops the game on the card under the pitch until you pick. In a penalty or the shoot-out, pick a corner (left, centre, right) and Placed or Blast; when they kick, pick which way to dive, early or late.' },
  ],
  tip: 'Your flow fills with every pass: Q casts the power of the player you play, R your ultimate once the terrace sings loud enough, M a situation power that fits. The tactic on the bar (Press high, Sit deep, Counter) is yours to change at any stoppage.',
  keys: [['WASD or the arrows', 'run'], ['J', 'pass (hold for a through ball); tackle without the ball'], ['Space', 'shoot (hold to wind up); slide without the ball'], ['L', 'cross or lob'], ['Shift (held)', 'press the carrier'], ['E', 'switch player'], ['Q, R, M', 'a power, the ultimate, a situation power']],
  phone: 'On a phone, the stick under the pitch runs and the buttons beside it pass, shoot and cross (or tackle, slide and press without the ball). In the shoot-out, swipe on the pitch: up or down for the side, a long swipe for a blast (or an early dive).' });
{ const b = $('wPitchHowBtn'); if (b) { b.insertAdjacentHTML('beforebegin', '<button class="ghost" id="wQuick_pitch">Quick start</button> '); $('wQuick_pitch').addEventListener('click', () => wQuickOpen('pitch')); } }

const wW170RenderHelp = renderHelp;
renderHelp = function () {
  wW170RenderHelp();
  const d = $('wHelpPitchCup'); if (!d || $('wHelpPitchFeel')) return;
  d.insertAdjacentHTML('afterend', `<p class="hint" id="wHelpPitchFeel"><b>At the Pitch</b> you hear every kick (a harder thump for a shot), the swish of the net, the referee's whistle for a foul or an offside, at half time and at full time, and the abbey bell over the half time and full time whistles. The terrace swells as a move of yours builds, roars for your goals and groans at theirs. The Pitch has its own music. Medals: soccer matches won, Frost Boots, a hat-trick, a clean sheet, a shoot-out won, and a goal at the end of a move of ten passes.</p>`);
};
