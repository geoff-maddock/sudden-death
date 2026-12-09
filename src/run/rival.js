/* The rival club's memory (issue #127, phase 2). The club itself is run/run.js's (giveRival, rivalClub).
   - After each rivalry game you win (the fight; a lost fight ends the run), rivalRecord keeps what the rival remembers
     of the sports game in RUN.rival.games: the act, the sport, the score, whether you won it, your player of the game
     (by name) and the card that did them the most harm (B.sc.harm, kept by sportCardEnd). The season log's entry gets
     the club's id (g.rv), so the series can be counted from the games alone, archived runs included.
   - Before the next one, rivalLine is the captain's line (the fight log and a speech bubble) and rivalBanner the
     opening banner, both from the last record only, with its true names and numbers.
   - The series is the rivalry games' sports results, yours against theirs (a draw is not a win for you).
   - Phase 3: the third record settles the series (rivalPrize, once: RUN.rival.prize): a sweep pays the Series Pennant
     (a trophy of its own, core/hooks.js), 2-1 pays RIVAL_SERIES.gold, 1-2 and 0-3 nothing. The record keeps what was
     paid (m.prize, m.gold) for the reward panel. And they adjust: when a rematch's lineup draws a sport perk (the same
     odds and the same draw from the fight's stream as any rival room), rivalAnswer picks the perk that answers how you
     beat them last time and works in the next game's sport (rivalPerkWorks; none does in bowling, where they keep
     their draw and say nothing), with the reason said (B.rvWhy). RIVAL_SERIES.prize and .adjust turn each off for the bots.
   Plain data only; the Realm reads none of it (rivalClub is null there, and its games carry no g.rv). */
const RIVAL_SERIES = { gold: 60, prize: true, adjust: true };
const RIVAL_AT = { baseball: 'on the diamond', football: 'on the gridiron', hockey: 'on the ice', basketball: 'on the court', soccer: 'on the pitch', golf: 'on the links', bowling: 'on the lanes', curling: 'on the sheet', jousting: 'in the lists', boxing: 'in the ring' };
function rivalRecord(g) {
  const R = RUN.rival; if (!R || !CLUBS[R.club] || !g || g.type !== 'rival' || g.fell) return null;
  const m = { act: g.act, sport: g.sport, us: g.us, them: g.them, won: g.won ? 1 : 0 };
  if (g.sport === 'boxing' && (g.ko || (g.hl || []).includes('ko'))) { m.ko = 1; m.rd = g.turns; }
  if (g.sport === 'golf') { m.strokes = Math.max(0, g.strokes); m.par = g.par; }
  // (a strike wins only by frame 4: a later one is kept with its frame, m.frame, so the words can say it came too late)
  if (g.sport === 'bowling') { m.strike = g.strike ? 1 : 0; if (g.strike && B && B.strike) m.frame = B.strike; }
  if (g.mvp) m.mvp = memberName(g.mvp);
  const h = B && B.sc && B.sc.harm; if (h && CARDS[h.id]) m.card = { id: h.id, up: h.up ? 1 : 0, dmg: h.dmg };
  g.rv = R.club;
  (R.games = R.games || []).push(m);
  rivalPrize(m);
  return m;
}
// the series settled on its third game, once
function rivalPrize(m) {
  const R = RUN.rival; if (R.prize || R.games.length !== 3 || !RIVAL_SERIES.prize) return;
  const w = R.games.filter(x => x.won).length;
  if (w === 3) { R.prize = 'sweep'; m.prize = 'pennant'; gainRelic('pennant'); }
  else if (w === 2) { R.prize = 'win'; m.prize = 'gold'; m.gold = gainGold(RIVAL_SERIES.gold); }
  else R.prize = 'lost';
}
// what the series paid, for the reward panel: a line, or null
function rivalPrizeText(m) {
  if (!m || !m.prize) return null;
  return m.prize === 'pennant' ? `A clean sweep: the ${RELICS.pennant.n} is yours. ${RELICS.pennant.desc}` : `Series won 2–1: ${m.gold} gold in your purse.`;
}
// they adjust: the perk that answers how you beat them last time, and why, or null (no rematch, or they won it)
const RIVAL_ANSWER = { stopper: 'So we brought a stopper.', ace: 'Today every score of ours counts double.', headstart: 'Today we start a score ahead.' };
function rivalAnswer(sport) {
  if (!RIVAL_SERIES.adjust || !rivalClub()) return null;
  const G = RUN.rival.games || [], m = G[G.length - 1]; if (!m || !m.won) return null;
  const u = SPORT_UNIT[m.sport], margin = m.us - m.them;
  // each kind of win, and the answers to it in order: the first that works in the next game's sport
  let ids, why;
  if (m.ko) { ids = ['stopper', 'headstart']; why = 'You knocked us out last time.'; }
  else if (u && margin >= 3 * u) { ids = ['stopper', 'headstart']; why = 'You ran up the score last time.'; }
  else if (u && m.them === 0) { ids = ['ace', 'stopper']; why = 'We never got on the board last time.'; }
  else if (u) { ids = ['headstart', 'stopper']; why = 'You won a close one last time.'; }
  else { ids = ['stopper', 'headstart']; why = 'You beat us last time.'; }
  const id = ids.find(x => rivalPerkWorks(x, sport));
  return id ? { id, why: `${why} ${RIVAL_ANSWER[id]}` } : null; // (none works in bowling: they keep their draw and say nothing)
}
// whether a sport perk does anything in a sport: Stopper raises the bars of SKT (curling scores from Block and bowling
// from pins, neither reads them); Ace, Hot start and Clutch need a game whose score they keep (SPORT_UNIT)
function rivalPerkWorks(id, sport) {
  return id === 'stopper' ? !['curling', 'bowling'].includes(sport) : !!SPORT_UNIT[sport];
}
const rivalStrokes = m => `${m.strokes} stroke${m.strokes === 1 ? '' : 's'}`;
const rivalCardName = c => CARDS[c.id].n + (c.up ? '+' : '');
// the series so far, from a season's games: { club, w, l }, or null with no rivalry game in it
function rivalSeries(games) {
  let s = null;
  for (const g of games || []) if (g.rv && CLUBS[g.rv] && !g.fell) { s = s || { club: g.rv, w: 0, l: 0 }; s[g.won ? 'w' : 'l']++; }
  return s;
}
function rivalSeriesText(s) {
  const W = rivalWord(CLUBS[s.club]);
  return s.w + s.l >= 3 ? (s.w > s.l ? `Series won ${s.w}–${s.l} against ${W}` : `Series lost ${s.w}–${s.l} to ${W}`) : `Series ${s.w}–${s.l} against ${W}`;
}
// the last game in a few words, for the banner: "you won 3–1 at baseball"
function rivalLast(m) {
  const sp = SPORT_NAME[m.sport].toLowerCase();
  if (m.sport === 'boxing') return m.ko ? `you knocked them out in round ${m.rd}` : `${m.won ? 'you' : 'they'} won ${m.won ? m.us : m.them}–${m.won ? m.them : m.us} on the cards`;
  if (m.sport === 'golf') return `${rivalStrokes(m)} on a par ${m.par}: ${m.won ? 'you' : 'they'} won at golf`;
  if (m.sport === 'bowling') return m.won ? 'you bowled a strike' : m.strike ? `your strike came too late${m.frame ? ` (frame ${m.frame})` : ''}: they won at bowling` : 'no strike from you: they won at bowling';
  if (!m.won && m.us === m.them) return `a ${m.us}–${m.them} draw at ${sp}`;
  if (!m.won && m.us > m.them) return `they won at ${sp}: your last score came after the whistle`;
  return `${m.won ? 'you' : 'they'} won ${m.won ? m.us : m.them}–${m.won ? m.them : m.us} at ${sp}`;
}
// the captain's line before a rivalry game, in the club's voice
function rivalLine() {
  const c = rivalClub(); if (!c) return null;
  const G = RUN.rival.games || [], m = G[G.length - 1], at = m && RIVAL_AT[m.sport];
  if (!m) return `First meeting. ${rivalWord(c)} will remember this one.`;
  if (m.won) {
    const how = m.sport === 'boxing' ? (m.ko ? `with a knockout in round ${m.rd}` : `on the cards, ${m.us}–${m.them}`)
      : m.sport === 'golf' ? `${at}, ${rivalStrokes(m)} on a par ${m.par}` : m.sport === 'bowling' ? `${at} with a strike${m.frame ? ` in frame ${m.frame}` : ''}` : `${m.us}–${m.them} ${at}`;
    const who = m.mvp && m.card ? ` ${m.mvp} had a big game, and ${rivalCardName(m.card)} hurt us most.` : m.mvp ? ` ${m.mvp} had a big game.` : m.card ? ` ${rivalCardName(m.card)} hurt us most.` : '';
    return `Last time you beat us ${how}.${who} Not again.`;
  }
  if (m.sport === 'boxing') return m.us === m.them ? `The cards said ${m.us}–${m.them} last time. A draw is no win for you.` : `We won on the cards last time, ${m.them}–${m.us}. Your scoreboard still says so.`;
  if (m.sport === 'golf') return `We won the game last time: ${rivalStrokes(m)} from you on a par ${m.par}. Your scoreboard still says so.`;
  if (m.sport === 'bowling') return m.strike ? `Your strike came too late last time${m.frame ? `: frame ${m.frame}` : ''}. The game was ours.` : `We won the game last time: no strike from you ${at}. Your scoreboard still says so.`;
  if (m.us === m.them) return `It finished ${m.us}–${m.them} ${at} last time. A draw is no win for you.`;
  // (the last card's score can land after the final whistle: the board shows it, the game stays a loss)
  if (m.us > m.them) return `Your last score came after the whistle last time, so the game was ours. We remember.`;
  return `We won the game last time, ${m.them}–${m.us} ${at}. Your scoreboard still says so.`;
}
// the opening banner: { t, sub }
function rivalBanner() {
  const c = rivalClub(); if (!c) return null;
  const G = RUN.rival.games || [], m = G[G.length - 1];
  if (!m) return { t: `Rivalry game: ${c.name}`, sub: 'First meeting. Three rivalry games make the series.' };
  // (the season's games keep the series; should they hold no rivalry game, the club's own memory counts it)
  const s = rivalSeries(RUN.games) || { club: RUN.rival.club, w: G.filter(x => x.won).length, l: G.filter(x => !x.won).length };
  return { t: `Rematch: ${c.name}`, sub: `${rivalSeriesText(s)}. Last time ${rivalLast(m)}.` };
}
