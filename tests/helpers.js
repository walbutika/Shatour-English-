/* JAWNA startup logo (16 Dec 2026): tests start from the game itself, so end the 3 s studio logo at once (as a tap does) */
if(window.JW&&JW.on){const s=document.getElementById('jwSplash');if(s)s.click()}
/* Test helpers injected into the game page. Nothing here ships to players.
   Exposes window.T with an auto-player that answers like a child (right or wrong). */
window.QA = {
  /* fresh player, no saved data, tutorial done */
  fresh(g = 'boy') {
    S = Object.assign(JSON.parse(JSON.stringify(DEF)), { name: 'Test', g, tut: 1, lang: 'ar' });
    S.st = Object.assign({}, DEF.st, { freeze: 1 }); S.v2 = 1;
    S.look = DEFLOOK(g); S.look.g = g; freeOwn(); save();
    document.querySelectorAll('.modal,.conf').forEach(m => m.remove());
    if (typeof MQ !== 'undefined') { MQ = []; MOPEN = false; }
  },
  /* the correct answer for the question on screen */
  right(q) {
    if (q.k === 'cv') return q.c.q;
    if (q.k === 'mp') return q.l;
    if (q.w) return q.w.en;
    return null;
  },
  /* play one step; ok=false answers wrong where possible. Returns what it did. */
  act(ok = true) {
    document.querySelectorAll('.modal').forEach(m => m.remove());
    const q = LS.q[LS.i]; if (!q) return 'end';
    const nx = document.getElementById('nx'); if (nx) { nx.click(); return 'next'; }
    const opts = [...document.querySelectorAll('.opt')];
    if (opts.length) {
      const r = QA.right(q); const b = opts.find(x => ok ? x.dataset.a === r : x.dataset.a !== r);
      if (!b) return 'no-option:' + q.k; b.click(); const conf = document.getElementById('phOk'); if (conf) conf.click(); return 'opt:' + q.k + ':' + (ok ? 'right' : 'wrong');
    }
    if (q.k === 'match') {
      const left = [...document.querySelectorAll('.mi[data-s="e"]')];
      if (!ok) { const a = left[0], w = [...document.querySelectorAll('.mi[data-s="w"]')].find(x => x.dataset.m !== a.dataset.m); a.click(); w.click(); }
      for (const a of left) { const w = document.querySelector(`.mi[data-s="w"][data-m="${a.dataset.m}"]`); a.click(); w.click(); }
      return 'match';
    }
    const tiles = [...document.querySelectorAll('.tiles .tile')];
    if (tiles.length) {
      const want = (q.k === 'spell' || q.k === 'phS') ? q.w.en.split('') : (q.s || sentOf(q.w)).en.replace(/\.$/, '').split(' ');
      const order = ok ? want : want.slice().reverse();
      const used = new Set();
      for (const ch of order) { const t = tiles.find((x, i) => !used.has(i) && x.textContent === ch && !x.classList.contains('used')); if (!t) break; used.add(tiles.indexOf(t)); t.click(); }
      return 'tiles:' + q.k;
    }
    const sk = document.getElementById('skip'); if (sk) { sk.click(); return 'skip:' + q.k; }
    return 'stuck:' + q.k;
  },
  /* game-wide errors captured */
  errors: [],
};
addEventListener('error', e => QA.errors.push(String(e.message)));
/* Phase 1B.1: outfit pictures are decoded on demand; tests decode both genders up front so screens render at once */
window.__artWarm = window.artAll ? Promise.all([artAll('boy'), artAll('girl')]) : Promise.resolve();
