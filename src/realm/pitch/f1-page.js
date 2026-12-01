/* The Pitch's page in the Realm (issue #122, phase 0). #v-pitch, after the Lists', empty for now: the view the engine
   plays in, shown and hidden by the Realm's view switching (wEnginesShow) as every engine's is. The engine's parts
   don't touch the page; this file is the only one that does. The canvas and its frame loop come with phase 2. */
const SCP = { on: false, host: null };
(() => {
  const h = document.createElement('div'); h.id = 'v-pitch'; h.hidden = true;
  (document.getElementById('v-lists') || document.getElementById('v-shed') || document.getElementById('v-world') || document.getElementById('v-panel')).insertAdjacentElement('afterend', h);
  SCP.host = h;
})();
function scShow() { SCP.host.hidden = false; SCP.on = true; }
function scHide() { SCP.host.hidden = true; SCP.on = false; }
