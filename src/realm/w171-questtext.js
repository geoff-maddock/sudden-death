/* w171: text that points the right way (issue #129, phase 4). After every ground's engine part, so each keeper's
   own word for a real match is there to point to.
     - A keeper's [sport] topic tells the card game's rule; it now says so, and how a real match is played on that
       ground, pointing to the keeper's own topic that starts one (W_GRD_REAL; baseball's innings from W_BALL.innings).
     - Halla Frost's hello keeps its MATCH and SNOW once the league table replaces it (as Tilda's and Fenna's do).
     - A story game that waits for the weather (a step's cond.weather: Halvard's SNOW, Liss Varo's SOCCER) is played
       in it, wherever in town it is played.
   W_GRD_REAL
   Wraps: wSay (wW171Say: Halla's hello), wMatchWeather (wW171MatchWeather: story games in their weather). */

// each ground's real match: how it is played there, and the keeper's topic that puts one on (ask: how the line asks
// for it, when the keyword alone would read wrong; Ma Gristle's CARD is the fight card, not the card game)
const wW171Num = n => ['no', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten', 'eleven', 'twelve'][n] || String(n);
const W_GRD_REAL = {
  g_ballpark: { kw: 'game', how: `${wW171Num(W_BALL.innings)} innings on the diamond` },
  g_court: { kw: 'hoops', how: 'four quarters on these boards, five a side' },
  g_links: { kw: 'match', how: 'match play over my nine, one ball a side' },
  g_lists: { kw: 'match', how: 'heats on the sand, two to ride and two to squire' },
  g_lanes: { kw: 'match', how: 'one team game on the lanes, five a side' },
  g_shed: { kw: 'match', how: 'ends on the ice, a rink of four a side' },
  g_bowl: { kw: 'gridiron', how: 'two halves on the grass, seven a side' },
  g_ring: { kw: 'card', how: 'three bouts in the ring, one at a time', ask: 'ask me for a fight CARD' },
  g_rink: { kw: 'shinny', how: 'three periods on the pond, six a side' },
  g_sheet: { kw: 'match', how: 'two halves on the snow, eleven a side' },
};
for (const g of W_GRDS) {
  const K = DB.chars['gk_' + g.id.slice(2)], R = W_GRD_REAL[g.id], T = K && K.topics[g.sport];
  if (!T || !R || !K.topics[R.kw]) continue;
  T.t = T.t.replace(/^In a match here it goes like this\. /, 'With cards, it goes like this. ') + ` A real match here is ${R.how}: ${R.ask || `ask me about the ${R.kw.toUpperCase()}`}.`;
}

/* ---------- Halla Frost's hello, after the table ---------- */
const wW171Say = wSay;
wSay = function (id, kw) {
  const r = wW171Say.apply(this, arguments);
  // (w24's wrap swaps a fan's hello for where you stand in the table: Halla's still names what she talks about)
  if (id === 'gf_sheet' && r && r.text && !(kw || '').trim() && WG && typeof wMyPlace === 'function' && wMyPlace() && !/\bSNOW\b/.test(r.text))
    return Object.assign({}, r, { text: `${r.text} I watch every MATCH from the bank, in the SNOW.` });
  return r;
};

/* ---------- story games in the weather they wait for ---------- */
const wW171MatchWeather = wMatchWeather;
wMatchWeather = function (W) {
  const k = wW171MatchWeather(W);
  if (k || !W || W.kind !== 'adv' || W.ref == null) return k;
  const [id, ch, si] = String(W.ref).split(':'), D = W_ADV.find(d => d.id === id), C = D && D.chapters[+ch], s = C && C.steps[+si];
  const want = s && s.cond && s.cond.weather;
  return want && wWeather(W.region || wRegionHere()) === want ? want : null;
};
