/* w167: the Hoarfrost Pitch's ways (issue #122, phase 8), soccer's ground; the engine's side is src/sc/parts/15-ground.js.
   On in every match the Realm plays at the Pitch (Play, Manage and Simulate against a club, the exhibition GAME, the
   practice match; the fixtures and the Frost Boot when they come); never at the kick-about wall (a keeper and a wall,
   no pitch to snow on), and in LAB mode off unless the lab sets W_SCGND.lab, so the other balance numbers stand. A
   match whose options already say (ground, even false) plays that.
   - The falling snow comes and goes through a match: the panel at the top of the pitch names it, and it falls on screen
     as hard as it falls. It lies over the pitch, and drifts build along the touchlines and in the goalmouths, drawn as
     soft white banks: a ball rolled through snow slows, and in a deep drift can stop dead; a ball in the air flies
     true. A Knight and up (and you) hit a ground pass harder for the snow in its way; a Squire doesn't. Sister Hogline
     rolls the pitch at half time, and the second half starts clear.
   - The ice patches: where the snow is packed hardest it turns to glass, drawn as a pale blue sheen. A player running
     fast on it may slip (less with a good touch, much less in Spiked Boots), a rolled ball skids on, and a slide goes
     further than meant and is more often a foul. A Knight steers the ball round it; an Archmage keeps everyone off a
     sprint on it. Rolling packs it: it stays after half time.
   Sister Hogline has a line for the SNOW and the ICE (and calls the snow from the stove as it comes and goes), and
   Halla Frost's SNOW tells it from the bank. Soccer: how it works has both (#wPitchHowGround), with a line in How to
   play (#wHelpPitchGround).
   Wraps: wPitchGame (wW167PitchGame: the ground in, at the Realm's call sites; the engine called bare has none; w164's
   wStartPitch asks wScGndRules for Simulate), renderHelp (wW167RenderHelp: #wPitchHowGround, #wHelpPitchGround). */

const W_SCGND = { on: true, lab: false };
function wScGndRules() {
  if (!W_SCGND.on) return false;
  if (LAB) return !!W_SCGND.lab;
  return true;
}
const wScGndNext = o => { o = o || {}; if (o.ground !== undefined || o.yard) return o; return wScGndRules() ? Object.assign({}, o, { ground: true }) : o; };
const wW167PitchGame = wPitchGame;
wPitchGame = function (opts) { return wW167PitchGame(wScGndNext(opts)); };

/* ---------- Sister Hogline and Halla Frost ---------- */
(() => {
  const K = DB.chars.gk_sheet, H = DB.chars.gf_sheet;
  if (K) {
    K.topics.job.t += ' Ask me about the SNOW, or the ICE, before you play.';
    K.topics.snow = { t: 'It comes and goes, out here. While it falls it lies on the pitch and drifts up along the touchlines and in the goalmouths: roll a ball through it and it slows, and in a deep drift it stops dead. A ball in the air flies true over it. Hit your ground passes harder in it. I roll the pitch at half time, so the second half starts clear.' };
    K.topics.ice = { t: 'Where the snow packs hardest it turns to glass: you will see the blue on it. Run flat out across it and you go over, unless you have a good touch or spiked boots. The ball skids on, and a slide goes further than you meant, and the referee sees it. Rolling only packs it harder, so it stays.' };
  }
  if (H && H.topics.snow) H.topics.snow.t = 'It falls on the bank, and on me, and on the pitch: the drifts build along the touchlines and in the goalmouths, and a ball rolled into one dies in it. In the air it flies true. Sister Hogline rolls it flat at half time. I help. Mostly I watch.';
})();

/* ---------- How to play ---------- */
function wPitchGroundHow() {
  return `<p class="hint" id="wPitchHowGround"><b>The Hoarfrost Pitch's ways.</b> In every match at the Pitch (not at the kick-about wall), the falling snow comes and goes, and the panel at the top of the pitch names it. While it falls it lies on the pitch and drifts build along the touchlines and in the goalmouths, the soft white banks: a ball rolled through snow slows, and in a deep drift it can stop dead, but a ball in the air flies true. Your player hits a ground pass harder for the snow in its way, as a Knight or an Archmage does (a Squire doesn't). Sister Hogline rolls the pitch at half time, so the second half starts clear. Where the snow packs hardest it turns to ice, the pale blue sheen: a player running fast on it may slip (less with a good touch, much less in Spiked Boots), the ball skids on, and a slide goes further than meant and is more often a foul. The ice stays after half time. A Knight steers the ball round it, and an Archmage keeps its players off a sprint on it. Ask Sister Hogline about the SNOW and the ICE.</p>`;
}
const wW167RenderHelp = renderHelp;
renderHelp = function () {
  wW167RenderHelp();
  const how = $('wPitchHow'); if (how && !$('wPitchHowGround')) how.insertAdjacentHTML('beforeend', wPitchGroundHow());
  const after = $('wHelpPitchKit') || $('wHelpPitchPow'); if (after && !$('wHelpPitchGround')) after.insertAdjacentHTML('afterend', `<p class="hint" id="wHelpPitchGround"><b>The Hoarfrost Pitch's ways.</b> The falling snow comes and goes: it slows a ball rolled through it and drifts up along the touchlines and in the goalmouths (a ball in the air flies true), and Sister Hogline rolls it flat at half time; where it packs hardest it turns to ice, where a fast runner may slip and a slide goes too far. See Soccer: how it works.</p>`);
};
