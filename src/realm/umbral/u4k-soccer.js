/* u4k: soccer in the Umbral (issue #122, phase 11), as u4j is jousting's and u4e hockey's. Loads after u4j-jousting.js;
   changes earlier parts only by reassignment (saved originals carry the wWU4K prefix). The engine's side is
   src/sc/parts/16-umbral.js: the Lich (CPU skill 3), the hexes (opts.hexes), a player's own ultimate and a side drawn in
   shadow. The dark ground itself, the Rimed Pitch (u:g_sheet, the Hoarfrost Pitch on the dark Rimewatch), is u4's:
   W_UMB4.grounds lists it, so u0's transform builds it, u4 sets its two guards and its gate (the Rimewatch's frostmint,
   as the Dead Pond's) and places its champion, and u8d walls it.

   Tier U at the Pitch is tier 4 in soccer's tables: W_SCG.oppBonus[4] rating points on each of their eleven and bench
   (an umbral form changes only their ratings, never yours), the Lich coaching them (W_BALL.diff[4] = 3, the skill every
   engine reads by tier, named in W_BALL_SKILL: an Archmage's choices, and its side's surer feet and hands, SC_LICH.fx) and a full bag (W_PITCH_KIT.opp[4]). Tiers 1 to 3 are as they
   were.
   The champion of the Rimed Pitch: Ingrid Hale, the White Captain, holds the Frozen Whistle. Past the two guards and the
   gate (u4), PLAY opens the game card (wUmbScCard): tier U, the Nadir eleven (W_UMB4K.squad, at your team's level: Hale
   up front with W_UMB4K.champ.more points more and her own ultimate, The White-Out), the hexes for this try, and Play,
   Manage or Simulate. The match is the Realm's own soccer match (wStartPitch: Save and leave, Resume after a reload,
   Concede, the result) against club 'nadir:pitch' (or 'nadir:pitch:finale', Nadir Athletic, for a round of the Seal) at
   tier 4 with kind 'unadirsc': its end goes to wUmbNadirEnd (a soccer match never ends level: extra time, then
   penalties). Always the standard match, two halves of the rules' minutes with offside on, whatever Settings says, and
   the Pitch's own ways are off (ground: false: no snow falls on the Rimed Pitch and no ice forms; the Umbral's other
   grounds turn their layers off too). Your eleven play as a Knight in Manage and Simulate, against the Lich, with the
   same hexes, so Simulate is no way round them. The toll, on a retry, is paid at the kick-off (wUmbTollAtKickoff);
   backing away from the card costs nothing.
   Hexes: soccer's own (wSC.hexes, the engine's table: Grave Cold, The Blind Referee, The Shrouded Goal, The Grave Turf),
   W_NADIR.pitch.hexes of them (a finale round its own count), drawn for each try by wUmbScHexes (fixed for the try: a
   reload doesn't redraw them), named on the card, in the log, at the kick-off, on the pitch all match (under the
   scoreboard) and on the bar.
   In LAB mode PLAY skips the card and plays W_UMB4K.labHow (Simulate) at once. A soccer match left half-played
   (W_UMB4.live.pitch) is picked up by PLAY where it was, with no card and no toll.
   The finale (u5) drives the same adapter with id 'finale' (no piece, no toll).
   The Seal's count: an Umbral opened before this part asks for the pieces it opened with (u3's wUmbNeed): one opened
   after jousting's champion has its ten on it already (WG.umbral.need, written at the unlock: u3's W_UMB_TEN is that
   list), one opened before has the nine u4j gives it on loading. Either way its soccer champion still plays, and the
   piece still sings (u8j), but the Seal never waits for it. Nothing to set here.

   W_UMB4K, wUmbScClub, wUmbScTeam, wUmbScHexes, wUmbScCard, wUmbScKick, wUmbScHelp (u6's How to play); W_NADIR.pitch,
   DB.chars.nadir_pitch, W_UMB4.start.pitch, W_UMB4.live.pitch, W_ON_END.unadirsc
   Wraps: wBallRegion (wWU4KBallRegion), wBallTeam (wWU4KBallTeam), wPitchOpp (wWU4KPitchOpp): the Nadir's clubs are the
   Rimewatch's and the Nadir eleven; wSC.start and wSC.simMatch (wWU4KStart, wWU4KSimMatch: the hexes go in, and the
   ground is off; a clubs' match kept apart, keep: true, never takes them); wPitchBarNote (wWU4KPitchBarNote: tier U and
   the hexes on the bar; the ground's board reads the Rimed Pitch, opts.sign), wPitchResultCard (wWU4KPitchResultCard: never over the end screen of a journey the finale
   ended). */

const W_UMB4K = {
  id: 'pitch', club: 'nadir:pitch', finaleClub: 'nadir:pitch:finale', kind: 'unadirsc', tier: 4, labHow: 'sim',
  team: { name: 'Rimed Pitch Nadir', short: 'NDR', color: '#2a2c44', light: '#d0c8ff', shade: 1 },
  finaleTeam: { name: 'Nadir Athletic', short: 'NDR', color: '#2a1e34', light: '#e4defa', shade: 1 },
  form: '4-4-2', tac: 'press',
  // the eleven, then the bench; the champion plays up front
  squad: [
    { n: 'Old Lantern', kind: 'lich', num: 1 }, { n: 'Barrow', kind: 'zombie', num: 2 }, { n: 'Gristle', kind: 'skeleton', num: 3 }, { n: 'Cairn', kind: 'troll', num: 4 },
    { n: 'Thread', kind: 'spider', num: 5 }, { n: 'Wane', kind: 'wraith', num: 6 }, { n: 'Sable', kind: 'vampire', num: 7 }, { n: 'Mire', kind: 'witch', num: 8 },
    { n: 'Ingrid Hale', kind: 'gorgon', num: 9, champ: true }, { n: 'Hollow Rook', kind: 'werewolf', num: 10 }, { n: 'Ashgrave', kind: 'minotaur', num: 11 },
    { n: 'Bram', kind: 'skeleton', num: 12 }, { n: 'Wisp', kind: 'wraith', num: 14 }, { n: 'Tallow', kind: 'zombie', num: 15 },
  ],
  champ: { more: 2, ult: 'whiteoutsc' },
};
// tier U in soccer's tables (W_BALL.diff and W_BALL_SKILL are shared with the other sports' tier U: set once)
W_SCG.oppBonus[4] = 2;
W_PITCH_KIT.opp[4] = { draught: 2, sctonic: 1, sccider: 1, scgrease: 2 };
if (W_BALL.diff[4] == null) W_BALL.diff[4] = 3;
if (!W_BALL_SKILL[3]) W_BALL_SKILL[3] = 'Lich';

W_NADIR.pitch = { piece: 'soccer', char: 'nadir_pitch', ground: 'g_sheet', map: 'u:g_sheet', region: 'rime', engine: 'pitch', hexes: 1, toll: 20, gold: 100 };
DB.chars.nadir_pitch = { name: 'Ingrid Hale, the White Captain', kind: 'gorgon', look: { coat: '#2a2c44', acc: 'scarf', hair: '#e8ecf4' },
  greet: 'Nobody sweeps the snow off this pitch. It never falls here. I captain the Nadir eleven, and I keep the WHISTLE. Say PLAY when you want to try for it. Ask about the RULES first. Our referee keeps his own.',
  topics: {
    job: { t: 'I scored the last goal ever scored on the Hoarfrost Pitch. Then the lights went out, and I kept playing. I have never been taken off.' },
    whistle: { t: 'The Frozen Whistle. One piece of your Seal, and the last time it blew, it stopped the game for good. Beat my eleven at soccer and it is yours. Lose, and the next match costs a TOLL.' },
    rules: { t: 'Real soccer, eleven a side, two halves, our pitch: offside on, and nobody leaves level. My eleven play at your level and a little better at everything, a Lich runs our touchline and steadies our feet and our keeper\'s hands, and our bench brings a full bag. No snow here, and no ice. Before the kick-off I draw the HEXES.' },
    hexes: { t: 'A cold that gets into your legs. A referee who sees only what he wants. A shroud in our goalmouth. Dead grass, where your passes die. One of them, for you. You will hear which before the kick-off, and it stays up under the score.' },
    whiteout: { t: 'Once a match I call the White-Out. It comes down over your goal: your keeper can barely see, my shots go in harder, and nobody can knock me off the ball while it lasts.' },
    toll: { t: 'Twenty gold a match, after the first. Paid at the kick-off. Walking away from the card costs nothing.' },
    play: { t: 'Then pick your eleven.', act: 'unadir:pitch' },
  } };

/* ---------- the Nadir eleven ---------- */
// which of the Nadir's clubs this is: 'champ', 'finale', or ''
const wUmbScClub = club => club === W_UMB4K.club ? 'champ' : club === W_UMB4K.finaleClub ? 'finale' : '';
// at your team's level (level parity), tier U's points on each (spread as wPitchOpp spreads a tier's), the champion with
// W_UMB4K.champ.more points more and her own ultimate; the coach's eleven, the champion up front
function wUmbScTeam(lvl, finale) {
  const L = lvl != null ? lvl : Math.max(1, Math.min(W_PARTY.maxLvl, wNineTier())), k = W_SCG.oppBonus[W_UMB4K.tier] || 0, X = W_UMB4K.champ, st = wSC.stats;
  const roster = W_UMB4K.squad.map((f, j) => {
    const p = wPitchPlayer(wMakePlayer({ kind: f.kind, lvl: L, n: f.n, num: f.num }, 'opp')), n = k + (f.champ ? X.more : 0);
    p.n = f.n; p.num = f.num;
    for (let i = 0; i < n; i++) { const s = st[(i * 4 + j) % st.length]; p.r[s] = Math.min(wSC.cap, p.r[s] + 1); }
    if (f.champ) p.ult = X.ult;
    delete p.gear; delete p.pw;
    return p;
  });
  const spot = wSC.autoSpots(roster, W_UMB4K.form), F = wSC.forms[W_UMB4K.form], c = W_UMB4K.squad.findIndex(f => f.champ);
  // (the champion up front: into the first forward's spot, whoever was there taking hers)
  const fw = F.findIndex(x => x[1] === 'forward'), at = spot.indexOf(c);
  if (fw >= 0 && at !== fw) { if (at >= 0) spot[at] = spot[fw]; spot[fw] = c; }
  const T = finale ? W_UMB4K.finaleTeam : W_UMB4K.team;
  return { name: T.name, short: T.short, color: T.color, light: T.light, shade: 1, form: W_UMB4K.form, tac: W_UMB4K.tac, roster, spot };
}
const wWU4KBallRegion = wBallRegion;
wBallRegion = function (club) { return wUmbScClub(club) ? W_NADIR.pitch.region : wWU4KBallRegion.apply(this, arguments); };
const wWU4KBallTeam = wBallTeam;
wBallTeam = function (club) {
  const f = wUmbScClub(club); if (!f) return wWU4KBallTeam.apply(this, arguments);
  const T = f === 'finale' ? W_UMB4K.finaleTeam : W_UMB4K.team;
  return { name: T.name, short: T.short, color: T.color, dark: tint(T.color, -.6), light: T.light, motto: '' };
};
const wWU4KPitchOpp = wPitchOpp;
wPitchOpp = function (club, tier) { const f = wUmbScClub(club); return f ? wUmbScTeam(null, f === 'finale') : wWU4KPitchOpp.apply(this, arguments); };

/* ---------- the hexes, and the ground off ---------- */
const WU4K = { next: null };
const wWU4KStart = wSC.start, wWU4KSimMatch = wSC.simMatch;
const wUmbScOpts = o => WU4K.next && !(o && o.keep) ? Object.assign({}, o, { hexes: wUmbTakeHex(WU4K), hexOn: 0, ground: false, sign: W_UMB4.names.g_sheet }) : o;
wSC.start = o => wWU4KStart(wUmbScOpts(o));
wSC.simMatch = o => wWU4KSimMatch(wUmbScOpts(o));
// n of soccer's hexes for this try of the champion (or this round of the finale): fixed for the try (the same draw
// after a reload)
function wUmbScHexes(id, n) {
  const U = wUmb(), ks = Object.keys(wSC.hexes);
  const r = mulberry(wUmbHash('sc:' + id) + 977 * ((U && U.tries[id]) || 0) + ((WG && WG.year) || 1) + (id === 'finale' && U ? 1013 * (U.finale || 0) : 0));
  const out = []; while (out.length < Math.min(Math.max(0, n), ks.length)) { const k = ks[Math.floor(r() * ks.length)]; if (!out.includes(k)) out.push(k); }
  return out;
}
const wUmbScHexWords = hx => hx.map(h => wSC.hexes[h]).filter(Boolean);

/* ---------- PLAY: the card, then the kick-off ---------- */
function wUmbScCard(C, id, hx) {
  const ch = DB.chars[C.char], U = wUmb(), tries = (U && U.tries[id]) || 0, lvl = Math.max(1, Math.min(W_PARTY.maxLvl, wNineTier()));
  const fin = id === 'finale' || !C.piece, T = fin ? W_UMB4K.finaleTeam : W_UMB4K.team, H = wUmbScHexWords(hx), uo = wSC.ultOwn[W_UMB4K.champ.ult], champ = W_UMB4K.squad.find(f => f.champ).n;
  const k = W_SCG.oppBonus[W_UMB4K.tier] || 0;
  // (a round of the Seal holds no piece and costs no toll)
  const toll = !C.toll ? '' : tries > 0 ? ` This match costs the toll, ${C.toll} gold, at the kick-off.` : ` The first match is free; after a loss, each costs a toll of ${C.toll} gold.`;
  const prize = fin ? 'Win, and the round is yours.' : `Win, and ${esc(W_UMB_PIECES[C.piece].n)} is yours, with ${C.gold} gold.${toll}`;
  const close = modal(`<header><h3>${esc(ch.name)}</h3></header><div class="wmsg">
    <p><b>${fin ? 'The Seal: soccer' : 'The Rimed Pitch'}: tier U.</b> Soccer against ${esc(T.name)}: level ${lvl}, in umbral form${k ? ` (${k} rating point${k === 1 ? '' : 's'} on each of their players)` : ''}, coached by a ${esc(W_BALL_SKILL[wPitchSkillOf(W_UMB4K.tier)[1]])}, who reads the game as an Archmage does and gives their players surer feet and hands than any Archmage can: more shots on target, passes harder to cut out, a surer keeper. A full bag (${esc(wPitchBagWords(W_PITCH_KIT.opp[W_UMB4K.tier]))}). ${esc(champ)} plays up front, and once a match calls ${esc(uo.n)}: ${esc(uo.desc)} No snow on the Rimed Pitch, and no ice.</p>
    <p class="hint wumbpg" id="wUscHexes"><b>Hexes:</b> ${H.length ? H.map(h => `${esc(h.n)} (${esc(h.d)})`).join(' ') : 'none'}</p>
    <p class="hint">${prize} Always two halves of ${wSC.rules.mins} minutes with offside on; nobody goes home level (extra time, then penalties). <b>Play</b>: you play your side by hand. <b>Manage</b>: your eleven play; the tactic and the changes are your calls. <b>Simulate</b>: the result now.</p></div>
    <div class="row"><button class="btn" data-usc="play">Play</button><button class="ghost" data-usc="manage">Manage</button><button class="ghost" data-usc="sim">Simulate</button><button class="ghost" id="wUscNo">Not now</button></div>`, () => wDrain());
  $('modalBox').querySelectorAll('[data-usc]').forEach(b => b.onclick = () => { close(); const why = wUmbScKick(C, id, hx, b.dataset.usc); if (why) wLog(why, 'b'); });
  $('wUscNo').onclick = () => close();
  const f = $('modalBox').querySelector('[data-usc="play"]'); if (f) f.focus();
}
// why your team can't play the champion now, or ''
function wUmbScWhy() { const probs = wPitchProblems(); if (probs.length) return probs.join(' '); return wPitchLive() ? 'Finish the soccer match you started first.' : ''; }
// the kick-off: the toll (on a retry), the hexes in the log, and the Realm's soccer match at tier U ('' when it started)
function wUmbScKick(C, id, hx, how) {
  const why = wUmbScWhy(); if (why) return why;
  wUmbTollAtKickoff(id);
  const H = wUmbScHexWords(hx);
  if (H.length) wLog(`${DB.chars[C.char].name.split(',')[0]} draws the hexes: ${H.map(h => `${h.n} (${h.d})`).join(' ')}`, 'b');
  WU4K.next = hx.slice();
  // (the champion's match is the standard one, whatever Settings says: as the rules say and the lab measured)
  const m0 = SET.pitchMins, o0 = SET.pitchOffside; SET.pitchMins = wSC.rules.mins; SET.pitchOffside = true;
  try { return wStartPitch({ club: id === 'finale' ? W_UMB4K.finaleClub : W_UMB4K.club, how, tier: W_UMB4K.tier, kind: W_UMB4K.kind, ref: { id, hexes: hx.slice() }, cup: true }); }
  finally {
    WU4K.next = null;
    if (m0 === undefined) delete SET.pitchMins; else SET.pitchMins = m0;
    if (o0 === undefined) delete SET.pitchOffside; else SET.pitchOffside = o0;
  }
}
W_UMB4.live.pitch = () => wPitchLive();
W_UMB4.start.pitch = function (C, id) {
  // (a match left half-played picks up where it was, here as anywhere, and nothing else opens)
  if (wPitchLive()) { wResumePitch(); return ''; }
  const why = wUmbScWhy(); if (why) return why;
  // (a round of the Seal draws exactly its own count)
  const hx = wUmbScHexes(id, C.hexes != null ? C.hexes : 1);
  if (LAB) return wUmbScKick(C, id, hx, W_UMB4K.labHow);
  wUmbScCard(C, id, hx);
  return '';
};
// the end (wPitchSettle has paid the match's own XP, gold and fans): the piece (or the finale's round), or a try counted
W_ON_END[W_UMB4K.kind] = function (r, ref) { if (ref && ref.id) wUmbNadirEnd(ref.id, r === 'win' ? 'win' : 'lose'); };

/* ---------- on screen ---------- */
// tier U and the hexes on the bar, while a Nadir match is on
const wUmbScLive = () => { const L = WG && WG.scg && WG.scg.live; return !!(L && L.world && L.world.kind === W_UMB4K.kind && WSC && WSC.world && !WSC.over); };
const wWU4KPitchBarNote = wPitchBarNote;
wPitchBarNote = function () {
  const r = wWU4KPitchBarNote.apply(this, arguments), el = $('wPitchNote');
  if (el && wUmbScLive()) {
    const hx = wSC.hex();
    el.textContent = el.textContent.replace(/\s*From the next match: halves of \d+ minutes, offside (on|off)\./, '') + ` The Umbral, tier U: a ${W_BALL_SKILL[3]} coaches them. Hexes: ${hx ? wUmbScHexWords(hx.ids).map(h => h.n).join(', ') : 'none'}.`;
  }
  return r;
};
// after a Hardcore journey ends on the finale's lost round, the soccer result card stays off the end screen
const wWU4KPitchResultCard = wPitchResultCard;
wPitchResultCard = function () { if ((RUN && RUN.over) || UI.screen === 'end') return; return wWU4KPitchResultCard.apply(this, arguments); };

/* ---------- How to play: a line in the Umbral's section (u6 writes the section, after this part: it calls this) ---------- */
const wUmbScHelp = () => `<p class="hint" id="wHelpUmbPitch"><b>The Rimed Pitch.</b> The Hoarfrost Pitch's dark mirror, on the dark Rimewatch: Ingrid Hale, the White Captain, holds the Frozen Whistle. Her eleven play at your level with ${W_SCG.oppBonus[W_UMB4K.tier] === 1 ? 'a point' : `${W_SCG.oppBonus[W_UMB4K.tier]} points`} more on every player, a full bag, and a Lich on the touchline, who reads the game as an Archmage does and gives them surer feet and hands than an Archmage can (more shots on target, passes harder to cut out, a surer keeper). Always two halves of ${wSC.rules.mins} minutes with offside on; no snow falls, and no ice forms. She plays up front, and once a match calls the White-Out. Her hexes: ${Object.values(wSC.hexes).map(x => `<b>${esc(x.n)}</b> (${esc(x.d)})`).join(' ')} An Umbral opened before she came asks only for the pieces it opened with: her whistle can still be won, and sings like the rest.</p>`;
