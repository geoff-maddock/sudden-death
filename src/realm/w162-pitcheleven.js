/* w162: soccer ratings, the eleven, the formation, call-ups and the bench (issue #122, phase 3), as w89 is hockey's.
   Every Realm player has Hoarfrost Pitch ratings, p.sc: pace, touch, pass, vision, shoot, tackle, head, keep and stam,
   1 to 12. They are seeded from the kind's (wSC.rate), each moved by up to 1, and every level above 1 adds a point to one
   of them, weighted by what the kind is good at; an older save's players get theirs when it loads.
   The eleven: a soccer side is eleven (W_GRD_SQUAD.soccer: five of your own at least, W_PCU.minOwn). The Pitch tab on
   the Team screen sets the formation (4-4-2, 4-3-3, 3-5-2, 5-3-2), who plays which spot in it and the order of the bench.
   Call-ups fill the eleven when your roster is short: local players from Rimewatch, plainer and a little weaker than
   your own (every rating the same, W_PCU: about 5, a little more at higher levels, and a keeper's keeping higher),
   made from their number so the same call-up is the same player every time, and kept with the side. The bench is the
   rest of your roster, then call-ups to make it W_PCU.bench deep: three substitutions a match come from it. Left alone,
   the coach picks the eleven for the formation by how well each suits each role (wSC.fit) and puts the bench in order of
   who's best. Practice match plays your eleven against the Saltmere Soccer Club at the Pitch; nothing is won or lost.
   The Stats tab's Soccer view shows the ratings, where each plays and the box lines (goals, assists, shots on target,
   saves, tackles, passes, cards: WG.scstats, from matches from the world in phase 5); a player's card has a Soccer block.
   In a match on the Pitch, in You play, a change at a whistle is on the card under the pitch (wPitchRows).

   p.sc       { pace, touch, pass, vision, shoot, tackle, head, keep, stam, lv, got: { stat: points from levels } }; a
              call-up's has plain: true (its ratings are W_PCU's for its level, not its kind's)
   WG.pitch   { form, xi: [11 keys in the formation's order], bench: [keys, in order], cu: [call-ups], seq, mine?: true
              once you've changed something }; a key is a roster id, or a call-up's cid ('f1', 'f2', ...)
   WG.scstats { pid: { m, g, a, sot, sv, tk, pa, yc, rc } } (phase 5 records it)
   wScOf(p)            p's ratings, made or caught up first
   wElevenSync()       makes the eleven, or brings it up to date with the roster; returns WG.pitch
   wElevenMine()       your eleven and bench as the engine takes a team (through wPitchPlayer)
   wElevenSetSpot(key, spot), wElevenMove(key, dir), wElevenForm(form), wElevenAuto()   changes; '' when it worked
   Wrapped: wMakePlayer (wW162MakePlayer), wGiveXp (wW162GiveXp), wStart (wW162Start), wStatsCard (wW162StatsCard: a
   Soccer block), wCampStats (wW162CampStats: the Soccer view), wOpenCamp (wW162OpenCamp: the Pitch tab), wRenderCamp
   (wW162RenderCamp), wPitchRows (wW162PitchRows: the change card), renderHelp (wW162RenderHelp: #wHelpPitchTab). */

// (spotW: how much a spot's fit moves results, by role, for the coach's pick: a keeper's keeping most, a forward's more
// than a defender's or a midfielder's; measured like for like, phase 9's rework)
const W_PCU = { spotW: { keeper: 1.8, defender: 1, midfielder: 1, forward: 1.2 }, minOwn: 5, bench: 3, cuKinds: ['skeleton', 'zombie', 'witch', 'kobold', 'goblin', 'dwarf', 'troll', 'harpy'], keep: 4 };
const W_SCR = {
  stat: { pace: ['Pac', 'Pace: top speed, and getting to it'], touch: ['Tou', 'Touch: the first touch, dribbling, holding off a challenge'], pass: ['Pas', 'Passing: how true and how weighted'],
    vision: ['Vis', 'Vision: seeing the run, and reading a pass to cut out'], shoot: ['Sho', 'Shooting: power and aim'], tackle: ['Tac', 'Tackling: winning the ball cleanly'],
    head: ['Hea', 'Heading: crosses, at both ends'], keep: ['Kee', 'Keeping: a keeper\'s reach, reflexes and hands'], stam: ['Sta', 'Stamina: how long the legs last'] },
  role: { keeper: 'keeper', defender: 'defender', midfielder: 'midfielder', forward: 'forward' },
};
const wScCap = () => wSC.cap;
// a call-up's ratings at level lvl: the same in every one, a keeper's keeping higher
const wScPlainAt = lvl => Math.max(1, Math.min(wScCap(), Math.round(5 + (lvl - 1) / 9)));

/* ---------- ratings ---------- */
function wScOf(p) {
  if (!p || !p.kind) return null;
  if (p.sc && p.sc.plain) { const b = wScPlainAt(p.lvl || 1); for (const s of wSC.stats) p.sc[s] = s === 'keep' ? Math.min(wScCap(), b + W_PCU.keep) : b; p.sc.lv = p.lvl || 1; return p.sc; }
  if (!p.sc) { const r = wSC.rate(p.kind); p.sc = { lv: 1, got: {} }; for (const s of wSC.stats) p.sc[s] = Math.max(1, Math.min(wScCap(), r[s] + Math.floor(Math.random() * 3) - 1)); }
  const b = p.sc, lvl = p.lvl || 1;
  while (b.lv < lvl) { b.lv++; const s = wScGrowStat(p); if (s) { b[s]++; b.got[s] = (b.got[s] || 0) + 1; } }
  return b;
}
// a level's point: any rating below the cap, weighted by the kind's own
function wScGrowStat(p) {
  const K = wSC.rate(p.kind), open = wSC.stats.filter(s => p.sc[s] < wScCap());
  if (!open.length) return null;
  let r = Math.random() * open.reduce((a, s) => a + K[s], 0);
  for (const s of open) { r -= K[s]; if (r < 0) return s; }
  return open[open.length - 1];
}
function wScAll() { if (!WG) return; for (const p of WG.roster || []) wScOf(p); for (const p of WG.wwait || []) wScOf(p); for (const c of (WG.pitch && WG.pitch.cu) || []) wScOf(c); }
const wScSum = p => { const b = wScOf(p); return wSC.stats.reduce((a, s) => a + b[s], 0); };
const wW162MakePlayer = wMakePlayer;
wMakePlayer = function (spec, from) { const p = wW162MakePlayer(spec, from); wScOf(p); return p; };
const wW162GiveXp = wGiveXp;
wGiveXp = function (p, n) { const r = wW162GiveXp(p, n); wScOf(p); return r; };
const wW162Start = wStart;
wStart = function (save, opts) { const r = wW162Start(save, opts); wScAll(); if (save) wSave(); return r; };

/* ---------- the eleven ---------- */
const wElevenCu = k => typeof k === 'string';
function wElevenWho(k) { if (wElevenCu(k)) return ((WG.pitch && WG.pitch.cu) || []).find(c => c.cid === k) || null; return wPlayer(k); }
const wElevenForm = () => wSC.forms[WG.pitch && wSC.forms[WG.pitch.form] ? WG.pitch.form : '4-4-2'];
const wElevenKeys = C => C.xi.filter(k => k != null).concat(C.bench);
/* a call-up: a local player made from their number (the same number is the same player), at your squad's level, with
   plain ratings; a name no one else in your side has */
function wElevenCallUp(C) {
  const n = C.seq++, kind = W_PCU.cuKinds[(n * 5 + 3) % W_PCU.cuKinds.length], taken = new Set(wRoster().map(p => p.n).concat(C.cu.map(c => c.n)));
  const names = (FA_NAMES[kind] || []).filter(x => !taken.has(x)), base = kind[0].toUpperCase() + kind.slice(1);
  let nm = names.length ? names[(n * 7) % names.length] : `${base} of Rimewatch`;
  for (let k = 2; taken.has(nm); k++) nm = `${base} of Rimewatch ${k}`;
  const p = wMakePlayer({ kind, lvl: wNineTier(), n: nm }, 'callup');
  p.n = nm; p.cid = 'f' + n; p.sc = { plain: true, lv: 1, got: {} }; wScOf(p);
  C.cu.push(p);
  return p;
}
// the coach's pick: your own players first, each where they add most over a call-up (fit for the spot's role, less a
// plain call-up's, weighed by how much that spot moves results: W_PCU.spotW), best first, one spot each; call-ups fill what's left; then the bench by who's best (your own; call-ups
// only where needed). A keeper of your own only goes in goal if they keep at least as well as a call-up would.
function wElevenAutoPick(C) {
  const F = wElevenForm(), xi = new Array(F.length).fill(null), base = {}, plain = Object.fromEntries(wSC.stats.map(s => [s, wScPlainAt(wNineTier())]));
  plain.keep = Math.min(wScCap(), plain.keep + W_PCU.keep);
  for (const role of wSC.roles) base[role] = wSC.fit(plain, role);
  const pairs = [];
  for (const p of wRoster()) { const r = wScOf(p); F.forEach(([, role], k) => { if (role === 'keeper' && r.keep < plain.keep) return; pairs.push([(wSC.fit(r, role) - base[role]) * (W_PCU.spotW[role] || 1), p.id, k]); }); }
  pairs.sort((a, b) => b[0] - a[0]);
  const used = new Set();
  for (const [, id, k] of pairs) { if (xi[k] != null || used.has(id)) continue; xi[k] = id; used.add(id); }
  const cuLeft = C.cu.map(c => c.cid);
  for (let k = 0; k < F.length; k++) if (xi[k] == null && cuLeft.length) xi[k] = cuLeft.shift();
  C.xi = xi;
  C.bench = wRoster().map(p => p.id).filter(id => !used.has(id)).sort((a, b) => wScSum(wElevenWho(b)) - wScSum(wElevenWho(a)));
  C.cu = C.cu.filter(c => xi.includes(c.cid));
}
function wElevenSync() {
  if (!WG) return null;
  let fresh = false;
  if (!WG.pitch || !Array.isArray(WG.pitch.xi)) { WG.pitch = { form: '4-4-2', xi: [], bench: [], cu: [], seq: 1 }; fresh = true; }
  const C = WG.pitch, F = wElevenForm(), before = JSON.stringify([C.xi, C.bench]);
  if (!wSC.forms[C.form]) C.form = '4-4-2';
  C.xi = F.map((_, k) => C.xi[k] != null && wElevenWho(C.xi[k]) ? C.xi[k] : null);
  const inXi = new Set(C.xi.filter(k => k != null));
  C.bench = C.bench.filter((k, i) => wElevenWho(k) && !inXi.has(k) && C.bench.indexOf(k) === i);
  const used = new Set(C.xi.concat(C.bench));
  C.cu = C.cu.filter(c => used.has(c.cid));
  const tier = wNineTier();
  for (const c of C.cu) if (c.lvl !== tier) { c.lvl = tier; wScOf(c); }
  // anyone of yours missing: the outfield call-up's spot that suits them best (never the keeper's: that's your call),
  // else the end of your own bench
  for (const p of wRoster()) {
    if (C.xi.includes(p.id) || C.bench.includes(p.id)) continue;
    let k = -1, kv = -1e9;
    C.xi.forEach((x, i) => { if (i === 0 || !wElevenCu(x) || !F[i] || F[i][1] === 'keeper') return; const v = wSC.fit(wScOf(p), F[i][1]); if (v > kv) { kv = v; k = i; } });
    if (k >= 0) { const old = C.xi[k]; C.xi[k] = p.id; C.cu = C.cu.filter(c => c.cid !== old); }
    else { const j = C.bench.findIndex(x => wElevenCu(x)); if (j >= 0) C.bench.splice(j, 0, p.id); else C.bench.push(p.id); }
  }
  // a gap in the eleven: the first of your own on the bench, or a call-up
  for (let k = 0; k < F.length; k++) if (C.xi[k] == null) { const j = C.bench.findIndex(x => !wElevenCu(x)); C.xi[k] = j >= 0 ? C.bench.splice(j, 1)[0] : wElevenCallUp(C).cid; }
  if (fresh || (!C.mine && JSON.stringify([C.xi, C.bench]) !== before)) wElevenAutoPick(C);
  for (let k = 0; k < F.length; k++) if (C.xi[k] == null) C.xi[k] = wElevenCallUp(C).cid;
  // the bench: your own, then call-ups to make it W_PCU.bench deep (no more call-ups than that)
  const own = C.bench.filter(k => !wElevenCu(k)), cuB = C.bench.filter(k => wElevenCu(k)).slice(0, Math.max(0, W_PCU.bench - own.length));
  C.bench = own.concat(cuB);
  while (C.bench.length < W_PCU.bench) C.bench.push(wElevenCallUp(C).cid);
  const keep = new Set(C.xi.concat(C.bench)); C.cu = C.cu.filter(c => keep.has(c.cid));
  return C;
}
// a player as the engine takes one
function wPitchPlayer(p) { const b = wScOf(p); return { n: p.n, kind: p.kind, num: p.num, r: Object.fromEntries(wSC.stats.map(s => [s, b[s]])) }; }
function wElevenMine() {
  const C = wElevenSync(), t = wPartyTeam(), keys = wElevenKeys(C);
  return { name: t.name, short: t.short, color: t.color, light: t.light, form: C.form, roster: keys.map(k => wPitchPlayer(wElevenWho(k))), spot: C.xi.map((_, k) => k), keys };
}
// where a player plays: { spot: index in the eleven } or { spot: 'bench', n }, or null (C: the side, synced by the caller)
function wElevenSpotOf(k, C) {
  C = C || wElevenSync(); const i = C.xi.indexOf(k);
  if (i >= 0) return { spot: i };
  const j = C.bench.indexOf(k); return j >= 0 ? { spot: 'bench', n: j + 1 } : null;
}
const wElevenSpotName = (C, i) => { const F = wSC.forms[C.form] || wSC.forms['4-4-2']; return F[i] ? F[i][0] : ''; };

/* ---------- changes ---------- */
function wElevenDone() { WG.pitch.mine = true; wSave(); return ''; }
// k to a spot (index in the eleven; whoever was there takes k's old place) or to the bench (the first of your own on
// the bench takes their spot)
function wElevenSetSpot(k, spot) {
  const C = wElevenSync(), at = wElevenSpotOf(k, C); if (!at) return '';
  if (spot === 'bench') {
    if (at.spot === 'bench') return '';
    const j = C.bench.findIndex(x => !wElevenCu(x)), jj = j >= 0 ? j : 0;
    if (!C.bench.length) return 'Nobody on the bench to take their spot.';
    const sub = C.bench[jj]; C.bench.splice(jj, 1, k); C.xi[at.spot] = sub;
    return wElevenDone();
  }
  spot = +spot; if (!Number.isInteger(spot) || spot < 0 || spot >= C.xi.length || at.spot === spot) return '';
  const other = C.xi[spot];
  if (at.spot === 'bench') { const j = C.bench.indexOf(k); C.xi[spot] = k; C.bench[j] = other; }
  else { C.xi[spot] = k; C.xi[at.spot] = other; }
  return wElevenDone();
}
function wElevenMove(k, dir) {
  const C = wElevenSync(), i = C.bench.indexOf(k), j = i + dir;
  if (i < 0 || j < 0 || j >= C.bench.length) return '';
  [C.bench[i], C.bench[j]] = [C.bench[j], C.bench[i]];
  return wElevenDone();
}
// a formation: the eleven stay, spot for spot (the coach re-picks only if you've never changed the side)
function wElevenSetForm(form) {
  if (!wSC.forms[form]) return 'Pick 4-4-2, 4-3-3, 3-5-2 or 5-3-2.';
  const C = wElevenSync(); if (C.form === form) return '';
  C.form = form; if (!C.mine) wElevenAutoPick(C);
  WG.pitch.mine = true; wElevenSync(); wSave(); return '';
}
function wElevenAuto() { const form = WG.pitch ? WG.pitch.form : '4-4-2'; WG.pitch = null; wElevenSync(); WG.pitch.form = wSC.forms[form] ? form : '4-4-2'; wElevenAutoPick(WG.pitch); wElevenSync(); wSave(); return ''; }
function wElevenPractice() {
  if (WCAMP.close) WCAMP.close();
  const mine = wElevenMine(); delete mine.keys;
  wPitchGame({ teams: [mine, wPitchTeams()[1]], title: 'A practice match at the Hoarfrost Pitch', again: () => wElevenPractice() });
}

/* ---------- the Soccer block on a player's stats ---------- */
function wScCard(p) {
  const b = wScOf(p); if (!b) return '';
  const bars = wSC.stats.map(s => { const [ab, what] = W_SCR.stat[s], got = b.got && b.got[s] || 0;
    return `<div class="wbdr" title="${esc(what)}"><span>${ab}</span><i><em style="width:${Math.round(100 * b[s] / wScCap())}%"></em></i><b>${b[s]}</b><small>${got ? `+${got}` : ''}</small></div>`; }).join('');
  const C = WG && WG.pitch, at = C ? wElevenSpotOf(p.cid || p.id, C) : null, F = C && (wSC.forms[C.form] || wSC.forms['4-4-2']);
  const st = WG && WG.scstats && WG.scstats[p.id], line = st ? `${st.m} matches · ${st.g} goals · ${st.a} assists · ${st.sot} on target · ${st.tk} tackles · ${st.pa} passes${st.sv ? ` · ${st.sv} saves` : ''}${st.yc ? ` · ${st.yc} booked` : ''}${st.rc ? ` · ${st.rc} sent off` : ''}` : '';
  return `<div class="wbd wbkc wscc"><h5>Soccer</h5><p class="wbdpos">${!at ? 'Not in your squad.' : at.spot === 'bench' ? `On your bench, ${wOrd(at.n)} in line.` : `In your eleven at ${esc(F[at.spot][0])}, a ${esc(F[at.spot][1])} (${esc(C.form)}).`}</p>
    <div class="wbdbars">${bars}</div>${line ? `<p class="hint">${line}.</p>` : ''}<p class="hint">Each level adds a point to one rating (shown as +), mostly to what their kind is good at. Ratings run from 1 to ${wScCap()}.</p></div>`;
}
const wW162StatsCard = wStatsCard;
wStatsCard = function (p) { return wW162StatsCard(p).replace(/<\/section>\s*$/, wScCard(p) + '</section>'); };

/* ---------- the Pitch tab ---------- */
function wElevenRow(k, C) {
  const p = wElevenWho(k), b = wScOf(p), cu = wElevenCu(k), at = wElevenSpotOf(k, C), key = esc(String(k)), F = wSC.forms[C.form];
  const opts = F.map(([n, role], i) => `<option value="${i}"${at.spot === i ? ' selected' : ''}>${esc(n)}: ${esc(role)}</option>`).join('') + `<option value="bench"${at.spot === 'bench' ? ' selected' : ''}>Bench</option>`;
  const i = at.spot === 'bench' ? at.n - 1 : -1, fitRole = at.spot === 'bench' ? null : F[at.spot][1];
  return `<li class="wpr wnr wcrt${cu ? ' wcu' : ''}" data-fid="${key}">
    <span class="wno">${at.spot === 'bench' ? at.n : esc(F[at.spot][0])}</span><img src="${wPlayerPort(p, 64)}" alt="">
    <div class="wpi"><div class="wpn"><b>${esc(p.n)}</b><span class="k">${esc(wKindName(p.kind))}, level ${p.lvl}</span>${cu ? '<span class="wtag wb">Call-up</span>' : ''}</div>
      <small class="wnst">${wSC.stats.map(s => `<span title="${esc(W_SCR.stat[s][1])}">${W_SCR.stat[s][0]} <b>${b[s]}</b></span>`).join(' ')}${fitRole ? ` <span title="How well their ratings suit the role">fit <b>${Math.round(wSC.fit(b, fitRole))}</b></span>` : ''}</small></div>
    <div class="wpa"><label class="wsvl">Spot <select data-fspot aria-label="${esc(p.n)}'s spot">${opts}</select></label>
      ${i >= 0 ? `<button class="ghost" data-fmove="-1" ${i === 0 ? 'disabled' : ''} aria-label="Up the bench">&uarr;</button><button class="ghost" data-fmove="1" ${i === C.bench.length - 1 ? 'disabled' : ''} aria-label="Down the bench">&darr;</button>` : ''}</div>
  </li>`;
}
function wCampPitch(C) {
  const own = wRoster().length;
  return `<p class="hint">Your soccer eleven, the formation and the bench. Pick a formation, then who plays where in it: a keeper, defenders, midfielders and forwards. Change a spot and whoever had it swaps with them; send a player to the bench and the first of your own on the bench takes their spot. ${own < W_PCU.minOwn ? `<b>A match needs ${W_PCU.minOwn} of your own players</b>; you have ${own}. ` : ''}Call-ups from Rimewatch fill the rest of the eleven, and the bench up to ${W_PCU.bench}: plainer and a little weaker than your own. Three substitutions a match come from the bench, at a stoppage. Until you change something, the coach picks the eleven again whenever your squad changes, by how well each suits each role.</p>
    <label class="wsvl">Formation <select data-fform>${Object.keys(wSC.forms).map(f => `<option value="${f}"${C.form === f ? ' selected' : ''}>${f}</option>`).join('')}</select></label>
    <small class="hint">${esc(W_PITCH_FORM_WORDS[C.form] || '')}</small>
    <h4>The eleven</h4><ol class="wroster wnine wcourt wpitchxi">${C.xi.map(k => wElevenRow(k, C)).join('')}</ol>
    <h4>The bench</h4><ol class="wroster wnine wcourtb wpitchbench">${C.bench.map(k => wElevenRow(k, C)).join('')}</ol>
    <div class="row wnbtn"><button class="ghost" data-fauto>The coach's pick</button><button class="btn" data-fpractice>Practice match</button></div>`;
}
// (each formation's words follow SC_FORM_EDGE: what it's good against and weak against, and by how much)
const W_PITCH_FORM_WORDS = {
  '4-4-2': 'Two banks of four and two up front: wide midfielders get the crosses in. Good against a 5-3-2; weak against a 3-5-2, which outnumbers it in midfield.',
  '4-3-3': 'Three forwards, the wingers high and wide: they stretch a back three. Strong against a 3-5-2; weak against a 5-3-2, whose back five leaves them no room.',
  '3-5-2': 'Three at the back, five in midfield with wing-backs: it outnumbers a 4-4-2 in the middle. Weak against a 4-3-3, whose wingers get in behind it; even with a 5-3-2.',
  '5-3-2': 'Five at the back, the wing-backs pushing on: it smothers three forwards (good against a 4-3-3); weak against a 4-4-2, which pins it back; even with a 3-5-2.',
};
const wW162OpenCamp = wOpenCamp;
wOpenCamp = function (tab) {
  const want = tab || WCAMP.tab;
  wW162OpenCamp(want === 'pitch' ? 'team' : tab);
  const tabs = document.querySelector('#modalBox .wctabs');
  if (!tabs || tabs.querySelector('[data-ctab="pitch"]')) return;
  tabs.lastElementChild.insertAdjacentHTML('afterend', '<button role="tab" data-ctab="pitch">Pitch</button>');
  tabs.querySelector('[data-ctab="pitch"]').onclick = () => { WCAMP.tab = 'pitch'; WCAMP.swap = null; WCAMP.msg = ''; wRenderCamp(); };
  if (want === 'pitch') { WCAMP.tab = 'pitch'; wRenderCamp(); }
};
const wW162RenderCamp = wRenderCamp;
wRenderCamp = function () {
  if (WCAMP.tab !== 'pitch') return wW162RenderCamp();
  const body = $('wCampBody'); if (!body) return;
  if (!$('modalBox').querySelector('[data-ctab="pitch"]')) { WCAMP.tab = 'team'; return wRenderCamp(); }
  $('modalBox').querySelectorAll('[data-ctab]').forEach(b => { const on = b.dataset.ctab === 'pitch'; b.setAttribute('aria-pressed', on); b.setAttribute('aria-selected', on); });
  const before = JSON.stringify(WG.pitch), C = wElevenSync(); if (JSON.stringify(C) !== before) wSave();
  body.innerHTML = `<div class="wcsum"><span>Players <b>${wRoster().length}/${W_PARTY.max}</b></span><span>Call-ups <b>${C.cu.length}</b> at level ${wNineTier()}</span><span>Formation <b>${esc(C.form)}</b></span></div>
    ${WCAMP.msg ? `<p class="wbad wcmsg" role="alert">${esc(WCAMP.msg)}</p>` : ''}` + wCampPitch(C);
  const keyOf = el => { const k = el.closest('[data-fid]').dataset.fid; return /^f\d+$/.test(k) ? k : +k; };
  body.querySelectorAll('[data-fspot]').forEach(s => s.onchange = () => wCampSay(wElevenSetSpot(keyOf(s), s.value)));
  body.querySelectorAll('[data-fmove]').forEach(b => b.onclick = () => wCampSay(wElevenMove(keyOf(b), +b.dataset.fmove)));
  const fm = body.querySelector('[data-fform]'); if (fm) fm.onchange = () => wCampSay(wElevenSetForm(fm.value));
  const auto = body.querySelector('[data-fauto]'); if (auto) auto.onclick = () => wCampSay(wElevenAuto());
  const pr = body.querySelector('[data-fpractice]'); if (pr) pr.onclick = () => wElevenPractice();
};

/* ---------- the Soccer view on the Stats tab: ratings, where each plays, and the box lines ---------- */
const W_SC_LINE = [['m', 'M', 'Matches'], ['g', 'G', 'Goals'], ['a', 'A', 'Assists'], ['sot', 'SoT', 'Shots on target'], ['sv', 'Sv', 'Saves'], ['tk', 'Tk', 'Tackles won'], ['pa', 'Pa', 'Passes completed'], ['yc', 'YC', 'Yellow cards'], ['rc', 'RC', 'Red cards']];
const wW162CampStats = wCampStats;
wCampStats = function () {
  const html = wW162CampStats().replace(/(<button data-wsview="career"[^>]*>Career<\/button>)/, `$1<button data-wsview="soccer" aria-pressed="${WSTAT.view === 'soccer'}">Soccer</button>`);
  if (WSTAT.view !== 'soccer') return html;
  const cols = wSC.stats.map(s => [s, W_SCR.stat[s][0], W_SCR.stat[s][1]]).concat(W_SC_LINE.map(([k, s, l]) => ['l_' + k, s, l]));
  const k = WSTAT.sort && cols.some(c => c[0] === WSTAT.sort) ? WSTAT.sort : null;
  const C = wElevenSync(), val = (r, c) => c.startsWith('l_') ? ((WG.scstats && WG.scstats[r.p.id]) || {})[c.slice(2)] || 0 : r.b[c];
  const rows = wRoster().map((p, i) => ({ p, i, b: wScOf(p), at: wElevenSpotOf(p.id, C) }));
  if (k) rows.sort((a, b) => (val(b, k) - val(a, k)) || a.i - b.i);
  const head = `<th scope="col"><button class="wsth" data-wsort="" aria-pressed="${!k}">Player</button></th><th scope="col">Spot</th>` + cols.map(([c, s, l]) => `<th scope="col"><button class="wsth" data-wsort="${c}" title="${esc(l)}" aria-pressed="${k === c}">${s}</button></th>`).join('');
  const body = rows.map(r => `<tr data-wsp="${r.p.id}"${WSTAT.pid === r.p.id ? ' class="wsel"' : ''}><th scope="row"><button class="wsname" data-wsp-open aria-expanded="${WSTAT.pid === r.p.id}"><img src="${wPlayerPort(r.p, 40)}" alt=""><span><b>${esc(r.p.n)}</b><small>${esc(wKindName(r.p.kind))}</small></span></button></th>
    <td>${!r.at ? '&ndash;' : r.at.spot === 'bench' ? `Bench ${r.at.n}` : esc(wElevenSpotName(C, r.at.spot))}</td>${cols.map(([c]) => `<td>${val(r, c)}</td>`).join('')}</tr>`).join('');
  const sel = WSTAT.pid != null && wPlayer(WSTAT.pid);
  return html.replace(/<small class="hint">[\s\S]*?<\/small>/, '<small class="hint">Every player\'s soccer ratings, where they play (set on the Pitch tab) and their box lines from matches: goals, assists, shots on target, saves, tackles, passes and cards. Pick a heading to sort, a player to see more.</small>')
    .replace(/<div class="tablewrap">[\s\S]*$/, `<div class="tablewrap"><table class="wstats"><thead><tr>${head}</tr></thead><tbody>${body}</tbody></table></div>${sel ? wStatsCard(sel) : ''}`);
};

/* ---------- a change by hand, on the card under the pitch ---------- */
const wW162PitchRows = wPitchRows;
wPitchRows = function (force) {
  const S = WSC && !WSC.over ? wSC.subCard : null;
  if (!S) { if (W_PITCH_CARDKEY.startsWith('sub:')) W_PITCH_CARDKEY = ''; return wW162PitchRows(force); }
  const G = wSC.G, key = 'sub:' + JSON.stringify(S);
  $('wPitchCard').hidden = false; if (key === W_PITCH_CARDKEY && !force) return; W_PITCH_CARDKEY = key;
  const F = wSC.forms[G.teams[wSC.GD.you].form], R0 = G.teams[wSC.GD.you].roster, L = wSC.L;
  $('wPitchCardL').textContent = `A change (${S.left} left)`;
  $('wPitchCardB').innerHTML = `<label class="hint">Off <select id="wPitchSubOut">${(S.on || S.tired).map(([k, st]) => `<option value="${k}">${esc(L.pl[wSC.GD.you * 11 + k].n)} (${esc(F[k][0])}, legs ${Math.round(st * 100)}%)</option>`).join('')}</select></label>
    <label class="hint">On <select id="wPitchSubIn">${S.bench.map(ri => `<option value="${ri}">${esc(R0[ri].n)} (${esc(wKindName(R0[ri].kind))})</option>`).join('')}</select></label>
    <button class="ghost on" data-psub="1">Make the change</button> <button class="ghost" data-psub="0">Play on</button> <small class="hint">The game waits for you.</small>`;
};
$('wPitchCardB').addEventListener('click', e => {
  const b = e.target.closest('[data-psub]'); if (!b || !WSC) return;
  // (an empty list is nobody: never read as player 0)
  const int = id => { const v = $(id) && $(id).value; return v === '' || v == null ? null : +v; };
  const why = b.dataset.psub === '1' ? wSC.subChoose({ out: int('wPitchSubOut'), in: int('wPitchSubIn') }) : wSC.subChoose(null);
  if (why) $('wPitchNote').textContent = why;
  W_PITCH_CARDKEY = ''; wPitchRows(true); wPitchBox();
}, true);

const wW162RenderHelp = renderHelp;
renderHelp = function () {
  wW162RenderHelp();
  const after = $('wHelpPitch'); if (!after || $('wHelpPitchTab')) return;
  after.insertAdjacentHTML('afterend', `<p class="hint" id="wHelpPitchTab"><b>Soccer ratings, the eleven and the bench.</b> Every player also has soccer ratings: pace, touch, passing, vision, shooting, tackling, heading, keeping and stamina (1 to ${wScCap()}). Each level adds a point, mostly to what their kind is good at; pick a player on the Stats tab to see them, or use its Soccer view. The Pitch tab on the Team screen sets the formation (4-4-2, 4-3-3, 3-5-2 or 5-3-2), who plays where (a keeper, defenders, midfielders and forwards: how well each suits each role is shown), and the order of the bench. A match needs ${W_PCU.minOwn} of your own players; call-ups from Rimewatch fill the rest, plainer and a little weaker. Formations meet: 4-3-3 is strong against 3-5-2, 3-5-2 against 4-4-2, 4-4-2 against 5-3-2, and 5-3-2 against 4-3-3 (3-5-2 and 5-3-2 are even). The side with the edge makes a little more of its chances and cuts out a few more of the other side's passes. In a match stamina runs down: a tired player is slower and goes in late. Three substitutions a match come from the bench, at a stoppage (in You play, a card offers your tired players). Pressure (the last ten minutes when behind, extra time, penalties) costs accuracy, less for a kind with nerve: a lich or a zombie doesn't feel it, a goblin does. Practice match there plays your eleven against Saltmere; nothing is won or lost.</p>`);
};
