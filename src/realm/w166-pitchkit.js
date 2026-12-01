/* w166: soccer gear and potions (issue #122, phase 7), by #61's conventions, as w154 is the Lists'; the engine's side is
   src/sc/parts/14-kit.js, the plumbing (W_GEAR, W_POTIONS, the slot, the Bag) is w72.
   Gear (W_PITCH_GEAR, one piece a player, p.gear.pitch): Spiked Boots (grip in the snow), a Laced Ball (a better first
   touch) and Shin Guards (shorter knocks from a tackle that takes the ball) from Sister Hogline's stall at the Pitch (ask her for
   KIT) and the Rimewatch store; Keeper's Mittens (in goal: more saves held), a Captain's Armband (more nerve under
   pressure) and a Lucky Scarf (tiring slower late on) from chests. Small effects (measured in the lab). It reaches the
   engine through wPitchPlayer as the piece's effects, never by changing the player's own ratings, and shows on the
   stats card's Gear block and the Pitch tab.
   Potions: the Stamina Draught (football's item, serving the pitch too), and a Steadying Tonic, Hogline's Hot Cider (at
   half time) and Boot Grease from the same shops. In a real match, at a stoppage, from the Bag row under the pitch (one
   a stoppage), with your bench's advice; each comes out of your bag when given, and the match is saved with it at once,
   so the saved bag and the saved match always agree. Your coaches never open your bag (Watch, Manage and Auto powers
   don't), and Simulate leaves it alone. The other side brings W_PITCH_KIT.opp[tier] and gives at its skill; every use
   goes in This match with its reason, and the match card says what each club brings. W_PITCH_KIT.prize lists what the
   Frost Boot (phase 10) may hand out.
   wPitchPotion(id, ri)   gives one of yours ('' or why not)
   Wraps: wGearLive (wW166GearLive: the pitch), wPitchPlayer (wW166PitchPlayer: the piece), wStartPitch (wW166StartPitch:
   their bag goes in, for that match only), wResumePitch (wW166ResumePitch: an older save's bag), wPitchRows
   (wW166PitchRows: the Bag row), wElevenRow (wW166ElevenRow: the gear on the Pitch tab), wOpenPitchCard
   (wW166OpenPitchCard: the bags on the card), wPitchLogHTML (wW166PitchLogHTML: the potions), renderHelp (wW166RenderHelp:
   #wPitchHowKit and #wHelpPitchKit); wSC.start and wSC.simMatch (the bags go in). */

W_GEAR_CFG.sports.pitch = 'soccer';
W_GEAR_STATN.pitch = { pace: 'pace', touch: 'touch', pass: 'passing', vision: 'vision', shoot: 'shooting', tackle: 'tackling', head: 'heading', keep: 'keeping', stam: 'stamina' };
const W_PITCH_GEAR = {
  sc_spikes: { sport: 'pitch', name: 'Spiked Boots', price: 55, desc: 'Grip in the snow: they get going a twelfth quicker, turn a little tighter at speed, and on the Pitch\'s ice they slip far less.', fx: { grip: .08 } },
  sc_laced: { sport: 'pitch', name: 'Laced Ball', price: 45, desc: 'Kept to practise with, an old laced ball: a poor first touch is a little rarer.', fx: { touch: .03 } },
  sc_shins: { sport: 'pitch', name: 'Shin Guards', price: 40, desc: 'A tackle that takes the ball off them knocks them down half as long.', fx: { knock: .5 } },
  sc_mittens: { sport: 'pitch', name: 'Keeper\'s Mittens', price: 60, desc: 'In goal only: they hold more of what they save, and keep out a little more.', fx: { hands: .08 } },
  sc_armband: { sport: 'pitch', name: 'Captain\'s Armband', price: 50, desc: 'Pressure weighs less on them: their nerve is three tenths better late on, in extra time and in a shoot-out.', fx: { nerve: .3 } },
  sc_scarf: { sport: 'pitch', name: 'Lucky Scarf', price: 45, desc: 'From the hour on, they tire a fifth slower.', fx: { late: .2 } },
};
for (const id of Object.keys(W_PITCH_GEAR)) wGearAdd(id, W_PITCH_GEAR[id]);
const W_PITCH_KIT = {
  potions: { sctonic: 35, sccider: 30, scgrease: 40 }, // prices (the Stamina Draught's is football's: one item, every sport)
  store: ['sc_spikes', 'sc_laced', 'sc_shins'],
  opp: { 1: { draught: 1 }, 2: { draught: 1, scgrease: 1 }, 3: { draught: 2, sctonic: 1, sccider: 1, scgrease: 1 } },
  // (phase 10: the Frost Boot's prizes come from here)
  prize: ['sc_mittens', 'sc_armband', 'sc_scarf', 'sccider'],
};
for (const id of Object.keys(wSC.potions)) {
  const P = wSC.potions[id];
  if (id === 'draught') {
    W_POTIONS[id].sports = (W_POTIONS[id].sports || ['grid']).concat('pitch');
    DB.items[id].desc += ` On the pitch: ${P.desc.charAt(0).toLowerCase()}${P.desc.slice(1)}`;
    DB.items[id].use += ' Or in a soccer match, at a stoppage, one a stoppage.';
    continue;
  }
  wPotionAdd(id, { sport: 'pitch' });
  DB.items[id] = { name: P.n, desc: P.desc, use: 'In a soccer match, at a stoppage: the Bag row under the pitch. One potion a stoppage.', price: W_PITCH_KIT.potions[id] };
}
// Sister Hogline's stall at the Pitch (a store like any other: what every store carries, at the same prices), and Rimewatch's
const wPitchCommon = (() => { const S = Object.values(DB.shops), H = DB.shops.hq || {}; return Object.fromEntries(Object.keys(H).filter(id => S.every(x => x[id])).map(id => [id, H[id]])); })();
DB.shops.pitch = Object.assign({}, wPitchCommon, W_PITCH_KIT.potions, { draught: (DB.shops.hq || {}).draught || 30 });
for (const id of W_PITCH_KIT.store) DB.shops.pitch[id] = W_PITCH_GEAR[id].price;
if (DB.shops.rime) { for (const id of Object.keys(W_PITCH_KIT.potions)) DB.shops.rime[id] = W_PITCH_KIT.potions[id]; for (const id of W_PITCH_KIT.store) DB.shops.rime[id] = W_PITCH_GEAR[id].price; }
(() => {
  const K = DB.chars.gk_sheet; if (!K) return;
  K.shop = 'pitch';
  K.topics.job.t += ' And I keep a stall of soccer KIT by the stove: boots, shin guards, a laced ball or two, and a few bottles.';
  K.topics.kit = { t: 'Spiked boots for the snow, shin guards, an old laced ball to practise your touch with. And my cider: half time, a mug of it, and the legs come back.', act: 'shop' };
})();
for (const [c, it] of [['chapel_chest', 'sc_armband'], ['emberdeep_c3', 'sc_mittens'], ['hatchery_c6', 'sc_scarf'], ['deepseam_c3', 'sctonic'], ['genevault_c6', 'scgrease']]) {
  const C = DB.chests[c]; if (C) { C.items = C.items || {}; C.items[it] = (C.items[it] || 0) + 1; }
}
const wW166GearLive = wGearLive;
wGearLive = function (sport) { return sport === 'pitch' ? wPitchLive() : wW166GearLive(sport); };
// (the piece and its effects, never the player's own ratings)
const wW166PitchPlayer = wPitchPlayer;
wPitchPlayer = function (p) {
  const m = wW166PitchPlayer(p), G = p && p.id != null && wPlayer(p.id) === p ? wGearOf(p, 'pitch') : null;
  if (G) m.gear = wGearTag(G);
  return m;
};

/* ---------- the bags go in ---------- */
const WSCK = { next: null };
let W_PITCH_KITMSG = '';
const wPitchBagMine = () => Object.fromEntries(wMatchBag('pitch').filter(x => wSC.potions[x.id]).map(x => [x.id, x.n]));
const wPitchBagTheirs = tier => Object.assign({}, W_PITCH_KIT.opp[tier] || {});
const wPitchBagWords = bag => { const ks = Object.keys(bag).filter(id => bag[id] > 0 && wSC.potions[id]); return ks.length ? ks.map(id => `${bag[id]} ${wSC.potions[id].n}`).join(', ') : 'nothing'; };
const wW166StartPitch = wStartPitch;
wStartPitch = function (o) {
  W_PITCH_KITMSG = '';
  WSCK.next = [null, wPitchBagTheirs((o && o.tier) || (o && o.club ? wBallTier(o.club) : 1))];
  try { return wW166StartPitch(o); } finally { WSCK.next = null; }
};
// (the bag is taken by the first match started after it is set, and only that one)
const wW166Start = wSC.start, wW166SimMatch = wSC.simMatch;
const wSckTake = o => { const b = WSCK.next; WSCK.next = null; return b ? Object.assign({}, o, { bags: b }) : o; };
wSC.start = o => wW166Start(wSckTake(o));
wSC.simMatch = o => wW166SimMatch(wSckTake(o));
// a match saved before bags came in: potions from here on (the other club's bag by its tier)
const wW166ResumePitch = wResumePitch;
wResumePitch = function () {
  wW166ResumePitch();
  const L = WG.scg && WG.scg.live, G = wSC.G;
  if (L && L.world && G && G.teams && !G.bags && WSC && WSC.world) {
    Object.assign(G, { bags: [null, wPitchBagTheirs(L.world.tier || wBallTier(L.world.club) || 1)], pots: [], tonic: [-1, -1], grease: [-1, -1] });
    L.snap = wSC.snapshot(); wSave(); wPitchRows(true);
  }
};

/* ---------- your Bag, in a real match ---------- */
// (the bag and the match are saved together, at once: a reload finds them agreeing)
function wPitchPotion(id, ri) {
  if (!wPitchWorld()) return 'Potions are for real matches, not exhibitions or practice.';
  if (!wHas(id)) return `You have no ${(wSC.potions[id] || {}).n || 'such potion'}.`;
  const r = wSC.potion(id, ri); if (r) return r;
  wAddItem(id, -1); if (WG.scg && WG.scg.live) WG.scg.live.snap = wSC.snapshot(); wSave(); return '';
}
$('wPitchPowRow').insertAdjacentHTML('afterend', '<div id="wPitchBagRow" class="wccalls" hidden><div class="wccrow"><span class="wccl">Bag</span><span id="wPitchBag"></span></div></div>');
let W_PITCH_BAGKEY = '';
function wPitchBagStrip(force) {
  const row = $('wPitchBagRow'), G = wSC.G, show = !!WSC && !WSC.over && !WSC.yard && wPitchWorld() && !!G && !!G.teams && (wSC.mode === 'play' || wSC.mode === 'manage');
  row.hidden = !show; if (!show) { W_PITCH_BAGKEY = ''; return; }
  const s = wSC.GD.you, bag = wPitchBagMine(), ids = Object.keys(bag), stop = wSC.stopped() && !G.so, L = wSC.L;
  const on = L.pl.filter(p => p.side === s && !p.off), adv = stop ? wSC.advice(bag) : null;
  const key = JSON.stringify([stop, wSC.phase, bag, on.map(p => [p.ri, Math.round(p.sta * 20)]), W_PITCH_KITMSG, (G.pots || []).length, adv]);
  if (!force && key === W_PITCH_BAGKEY) return;
  if (!force && row.contains(document.activeElement) && document.activeElement.tagName === 'SELECT') return;
  W_PITCH_BAGKEY = key;
  const who = id => { const P = wSC.potions[id]; if (!P.one) return ''; const list = on.slice().sort((a, b) => a.sta - b.sta);
    return `<select data-scwho="${id}" aria-label="Who gets the ${esc(P.n)}">${list.map(p => `<option value="${p.ri}"${adv && adv.id === id && adv.ri === p.ri ? ' selected' : ''}>${esc(p.n)} (${Math.round(p.sta * 100)}%)</option>`).join('')}</select>`; };
  const theirs = (G.pots || []).filter(x => x.side !== s).slice(-1).map(x => `${wSC.potions[x.id].n} (${x.why})`);
  $('wPitchBag').innerHTML = (ids.length ? ids.map(id => { const P = wSC.potions[id], why = stop ? wSC.potionWhy(id, P.one ? (adv && adv.id === id ? adv.ri : (on[0] || {}).ri) : -1) : 'Only at a stoppage: a whistle, or half time.';
      return `<span class="wcpot">${who(id)}<button class="ghost${adv && adv.id === id ? ' on' : ''}" data-scuse="${id}" ${stop ? '' : 'disabled'} title="${esc(P.desc + (why && !/Pick|fresh/.test(why) ? ` (${why})` : ''))}">${esc(P.n)} (${bag[id]})</button></span>`; }).join(' ') : '<small class="hint">No soccer potions in your bag. Sister Hogline\'s stall at the Pitch and the Rimewatch store sell them.</small>')
    + (W_PITCH_KITMSG ? ` <small class="wbad">${esc(W_PITCH_KITMSG)}</small>` : '') + (adv ? ` <small class="hint">Your bench says: <b>${esc(wSC.potions[adv.id].n)}</b>${adv.ri >= 0 ? ` for ${esc(G.teams[s].roster[adv.ri].n)}` : ''}, ${esc(adv.why)}.</small>` : '')
    + (theirs.length ? ` <small class="hint">Their bench gave ${esc(theirs[0])}.</small>` : '');
}
$('wPitchBagRow').addEventListener('click', e => {
  const b = e.target.closest('[data-scuse]'); if (!b || b.disabled) return;
  b.blur(); const id = b.dataset.scuse, sel = document.querySelector(`[data-scwho="${id}"]`);
  W_PITCH_KITMSG = wPitchPotion(id, sel ? +sel.value : -1); wPitchBagStrip(true);
});
const wW166PitchRows = wPitchRows;
wPitchRows = function (force) { wW166PitchRows(force); wPitchBagStrip(force); };
// (a refusal is for the stoppage it was about)
const wW166OnPhase = wSC.onPhase;
wSC.onPhase = ph => { if (ph === 'live') W_PITCH_KITMSG = ''; if (wW166OnPhase) wW166OnPhase(ph); };
// every potion given, in This match
const wW166PitchLogHTML = wPitchLogHTML;
wPitchLogHTML = function () {
  const html = wW166PitchLogHTML(), G = wSC.G; if (!G || !G.pots || !G.pots.length) return html;
  return html.replace(/<li class="hint">No goals yet\.<\/li>/, '') + G.pots.map(x => { const T = G.teams[x.side]; return `<li style="border-left-color:${T.color}"><small>${x.min}' ⚗</small> ${esc(T.name)}: <b>${esc(wSC.potions[x.id].n)}</b>${x.ri >= 0 ? ` for ${esc(T.roster[x.ri].n)}` : ''}${x.why ? ` <small class="hint">${esc(x.why)}</small>` : ''}.</li>`; }).join('');
};

/* ---------- the Pitch tab and the card ---------- */
const wW166ElevenRow = wElevenRow;
wElevenRow = function (k, C) {
  const html = wW166ElevenRow(k, C), p = wElevenWho(k), g = p && typeof k === 'number' ? wGearOf(p, 'pitch') : null;
  return g ? html.replace('<small class="wnst">', `<small class="wnst" title="${esc(g.desc)}">Wears the <b>${esc(g.name)}</b>.</small><small class="wnst">`) : html;
};
const wW166OpenPitchCard = wOpenPitchCard;
wOpenPitchCard = function () {
  wW166OpenPitchCard();
  const ul = document.querySelector('#modalBox .wbclubs'); if (!ul) return;
  ul.insertAdjacentHTML('afterend', `<p class="hint">What their benches bring: ${[1, 2, 3].map(t => `tier ${t}, ${esc(wPitchBagWords(W_PITCH_KIT.opp[t]))}`).join('; ')}. Yours is your bag: give from it at a stoppage, in the Bag row under the pitch.</p>`);
};

/* ---------- How to play ---------- */
function wPitchKitHow() {
  return `<p class="hint" id="wPitchHowKit"><b>Gear and potions.</b> Each player can wear one piece for the pitch: Spiked Boots (they get going quicker in the snow, and slip far less on ice), a Laced Ball (a better first touch) and Shin Guards (a tackle that takes the ball off them knocks them down half as long) from Sister Hogline's stall (ask her for KIT) and the Rimewatch store; Keeper's Mittens (in goal: more saves held), a Captain's Armband (pressure weighs less) and a Lucky Scarf (they tire slower from the hour on) from chests. Gear never changes a player's ratings. Potions come from your bag in a real match, at a stoppage, one a stoppage: ${Object.values(wSC.potions).map(P => `the ${P.n} (${P.desc.charAt(0).toLowerCase()}${P.desc.slice(1).replace(/\.$/, '')})`).join('; ')}. Your bench gives advice, but only you open your bag: Manage, Watch, Auto powers and Simulate never do. The other side's bench brings potions by its tier and gives them at its skill, every one in This match with its reason.</p>`;
}
const wW166RenderHelp = renderHelp;
renderHelp = function () {
  wW166RenderHelp();
  const how = $('wPitchHow'); if (how && !$('wPitchHowKit')) how.insertAdjacentHTML('beforeend', wPitchKitHow());
  const after = $('wHelpPitchPow') || $('wHelpPitchGame'); if (after && !$('wHelpPitchKit')) after.insertAdjacentHTML('afterend', `<p class="hint" id="wHelpPitchKit"><b>Soccer gear and potions.</b> One piece of soccer gear a player (Sister Hogline's stall at the Pitch and the Rimewatch store sell Spiked Boots, a Laced Ball and Shin Guards; chests hold Keeper's Mittens, a Captain's Armband and a Lucky Scarf); put it on from the Bag on the Team screen. Soccer potions come from your bag in a real match, at a stoppage, one a stoppage. See Soccer: how it works.</p>`);
};
