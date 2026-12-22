// Shatour English — collaborative voice recording (V3). One Cloudflare Worker + one private R2 bucket.
// Built by tools/voice_build.py; do not edit dist/worker.js by hand.
// Bindings: BUCKET (R2). Secrets: INVITE_KEY (contributors), REVIEW_KEY (reviewers), ADMIN_KEY (owner).
// No accounts, no analytics, no external services, no AI. Separate from the game.
const INDEX_HTML = __INDEX__;
const ADMIN_HTML = __ADMIN__;
const ITEMS = __ITEMS__;               // { "<audio id>": ["<voice>", isChild] } — the 103 approved script entries
const MAX_BYTES = 6 * 1024 * 1024, MAX_TEXT = 560, MAX_NAME = 60;   // text limits in UTF-8 bytes: R2 custom metadata is capped at 2 KB per object
const SEC = {
  'Content-Security-Policy': "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; media-src 'self' blob:; img-src data: blob:; connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'",
  'Permissions-Policy': 'microphone=(self), camera=(), geolocation=()',
  'X-Robots-Tag': 'noindex, nofollow', 'Referrer-Policy': 'no-referrer', 'X-Content-Type-Options': 'nosniff', 'Cache-Control': 'no-store',
};
const json = (o, s = 200) => new Response(JSON.stringify(o), { status: s, headers: { 'Content-Type': 'application/json; charset=utf-8', ...SEC } });
const err = (s, code) => json({ error: code }, s);
const page = h => new Response(h, { headers: { 'Content-Type': 'text/html; charset=utf-8', ...SEC } });
async function sha(s) { const d = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(s)); return [...new Uint8Array(d)].map(b => b.toString(16).padStart(2, '0')).join(''); }
async function same(a, b) { if (!a || !b) return false; const [x, y] = await Promise.all([sha(a), sha(b)]); let r = 0; for (let i = 0; i < x.length; i++) r |= x.charCodeAt(i) ^ y.charCodeAt(i); return r === 0; }
async function role(req, env) {
  const k = req.headers.get('X-Key') || '';
  if (env.ADMIN_KEY && await same(k, env.ADMIN_KEY)) return 'admin';
  if (env.REVIEW_KEY && await same(k, env.REVIEW_KEY)) return 'reviewer';
  if (env.INVITE_KEY && await same(k, env.INVITE_KEY)) return 'invite';
  return '';
}
function clean(s, n) {   // strip control characters, then cut to n UTF-8 bytes without splitting a character
  let t = [...String(s || '').replace(/[\u0000-\u001f\u007f]/g, ' ').trim()].slice(0, n).join(''); const e = new TextEncoder();
  while (e.encode(t).length > n) t = [...t].slice(0, -1).join('');
  return t;
}
// Re-record requests (owner, 17 Dec 2026): one small map, audio ID -> { note, at }. The owner writes them on /admin;
// everyone with the link sees them on the recording page. Approving a newer take of that line (original or suggestion) clears it.
async function redoMap(env) { const o = await env.BUCKET.get('redo.json'); return o ? await o.json() : {}; }
async function redoSave(env, r) { await env.BUCKET.put('redo.json', JSON.stringify(r), { httpMetadata: { contentType: 'application/json' } }); }
// Final wording for accepted suggestions (owner, 22 Dec): audio ID -> { text, at }, written on /admin so the game's text
// can be aligned with what the accepted recording says. Staff only.
async function fixMap(env) { const o = await env.BUCKET.get('fixtext.json'); return o ? await o.json() : {}; }
async function config(env) { const o = await env.BUCKET.get('cfg.json'); return o ? await o.json() : { childOpen: false }; }
// What a caller may see of one stored recording
function view(o, who, tokenHash) {
  const m = o.customMetadata || {}, mine = !!tokenHash && m.owner === tokenHash, child = m.child === '1', staff = who === 'admin' || who === 'reviewer';
  if (m.private === '1' && who !== 'admin') return null;   // the owner's own takes from /admin (22 Dec): nobody else sees them
  if (!staff && !mine && m.status === 'rejected') return null;
  const canPlay = m.kind !== 'note' && (staff || mine || (!child && m.share === '1'));
  const v = { key: o.key, id: m.id, voice: m.voice, kind: m.kind, status: m.status, at: m.at, dur: +m.dur || 0, mine, canPlay };
  if (staff || mine || !child) Object.assign(v, { by: m.by, share: m.share === '1', proposal: m.proposal || '', notes: m.notes || '' });
  if (who === 'admin') Object.assign(v, { mime: m.mime, guardian: m.guardian === '1', size: o.size, private: m.private === '1' });
  return v;
}
async function listAll(env, prefix) {
  const out = []; let cursor;
  do { const r = await env.BUCKET.list({ prefix, cursor, limit: 1000, include: ['customMetadata'] }); out.push(...r.objects); cursor = r.truncated ? r.cursor : null; } while (cursor);
  return out;
}
export default {
  async fetch(req, env) {
    const url = new URL(req.url), p = url.pathname;
    if (req.method === 'GET' && (p === '/' || p === '/index.html')) return page(INDEX_HTML);
    if (req.method === 'GET' && p === '/admin') return page(ADMIN_HTML);
    if (!p.startsWith('/api/')) return err(404, 'not_found');
    if (!env.BUCKET || !env.INVITE_KEY || !env.ADMIN_KEY) return err(503, 'not_configured');
    const who = await role(req, env);
    if (!who) return err(401, 'invite_needed');
    const token = req.headers.get('X-Owner') || '', tokenHash = token.length >= 32 ? (await sha('owner:' + token)).slice(0, 32) : '';

    if (p === '/api/hello' && req.method === 'GET') { const c = await config(env); return json({ role: who, childOpen: !!c.childOpen }); }

    if (p === '/api/list' && req.method === 'GET') {
      const voice = url.searchParams.get('voice') || '';
      if (voice === 'all' ? who !== 'admin' : !/^(shatour|shatoura|salem|mum)$/.test(voice)) return err(400, 'bad_voice');
      const objs = await listAll(env, voice === 'all' ? 'r/' : `r/${voice}/`);
      return json({ items: objs.map(o => view(o, who, tokenHash)).filter(Boolean) });
    }

    if (p === '/api/submit' && req.method === 'POST') {
      if (who === 'reviewer') return err(403, 'reviewers_listen_only');
      if (!tokenHash) return err(400, 'owner_token_needed');
      const len = +req.headers.get('Content-Length') || 0; if (len > MAX_BYTES + 20000) return err(413, 'too_large');
      let f; try { f = await req.formData(); } catch (e) { return err(400, 'bad_form'); }
      const id = String(f.get('id') || ''), it = ITEMS[id]; if (!it) return err(400, 'unknown_line');
      const kind = String(f.get('kind') || ''); if (!['main', 'alt', 'note'].includes(kind)) return err(400, 'bad_kind');
      const by = clean(f.get('by'), MAX_NAME); if (!by) return err(400, 'name_needed');
      const mine_ = who === 'admin' && f.get('private') === '1';   // owner recording from /admin: private, no child gate (it is the owner's own voice)
      const child = it[1] === 1 && !mine_;
      if (child) { const c = await config(env); if (!c.childOpen) return err(403, 'child_recording_closed'); if (f.get('guardian') !== '1') return err(403, 'guardian_needed'); }
      if (f.get('confirm') !== '1') return err(400, 'not_confirmed');
      const proposal = clean(f.get('proposal'), MAX_TEXT), notes = clean(f.get('notes'), MAX_TEXT);
      let body = '', mime = '', dur = 0;
      if (kind === 'note') { if (!proposal && !notes) return err(400, 'empty_note'); }
      else {
        const a = f.get('audio'); if (!a || typeof a === 'string' || !a.size) return err(400, 'audio_needed');
        if (a.size > MAX_BYTES) return err(413, 'too_large');
        mime = String(a.type || '').split(';')[0]; if (!/^audio\/(webm|mp4|aac|ogg|mpeg|x-m4a)$/.test(mime)) return err(415, 'not_audio');
        body = await a.arrayBuffer(); dur = Math.min(60, Math.max(0, +f.get('dur') || 0));
      }
      const at = new Date().toISOString();
      const key = `r/${it[0]}/${id}/${at.replace(/[-:.TZ]/g, '')}-${crypto.randomUUID().slice(0, 8)}`;   // new key every time: nothing is ever overwritten
      await env.BUCKET.put(key, body, { httpMetadata: { contentType: mime || 'application/octet-stream' }, customMetadata: {
        id, voice: it[0], kind, by, at, status: mine_ && f.get('approve') === '1' ? 'approved' : 'pending', owner: tokenHash, child: child ? '1' : '0', guardian: child ? '1' : '0',
        share: !mine_ && !child && kind !== 'note' && f.get('share') === '1' ? '1' : '0', private: mine_ ? '1' : '0', proposal, notes, dur: String(dur), mime } });
      return json({ ok: true, key });
    }

    if (p === '/api/redo' && req.method === 'GET') return json({ redo: await redoMap(env) });

    const keyOf = async () => { const k = req.method === 'GET' ? url.searchParams.get('key') : (await req.json().catch(() => ({}))).key; return /^r\/[a-z]+\/[A-Za-z0-9_-]+\/[0-9a-f-]+$/.test(k || '') ? k : null; };

    if (p === '/api/audio' && req.method === 'GET') {
      const key = await keyOf(); if (!key) return err(400, 'bad_key');
      const o = await env.BUCKET.get(key); if (!o) return err(404, 'not_found');
      const v = view(o, who, tokenHash); if (!v || !v.canPlay) return err(403, 'private');
      const h = { ...SEC, 'Content-Type': (o.customMetadata || {}).mime || 'application/octet-stream' };
      if (url.searchParams.get('dl') === '1' && who === 'admin') h['Content-Disposition'] = `attachment; filename="${key.split('/')[2]}.${/mp4|aac|m4a/.test(h['Content-Type']) ? 'm4a' : /ogg/.test(h['Content-Type']) ? 'ogg' : 'webm'}"`;
      return new Response(o.body, { headers: h });
    }

    if (p === '/api/withdraw' && req.method === 'POST') {          // a contributor takes back their own recording, until it is approved
      const key = await keyOf(); if (!key) return err(400, 'bad_key');
      const o = await env.BUCKET.head(key); if (!o) return err(404, 'not_found');
      const m = o.customMetadata || {};
      if (!tokenHash || m.owner !== tokenHash) return err(403, 'not_yours');
      if (m.status === 'approved') return err(409, 'already_approved');
      await env.BUCKET.delete(key); return json({ ok: true });
    }

    if (p.startsWith('/api/admin/')) {
      if (who !== 'admin') return err(403, 'admin_only');
      if (p === '/api/admin/config' && req.method === 'POST') {
        const b = await req.json().catch(() => ({})); const c = { childOpen: b.childOpen === true, changedAt: new Date().toISOString() };
        await env.BUCKET.put('cfg.json', JSON.stringify(c), { httpMetadata: { contentType: 'application/json' } }); return json(c);
      }
      if (p === '/api/admin/status' && req.method === 'POST') {
        const b = await req.json().catch(() => ({})); const key = /^r\/[a-z]+\/[A-Za-z0-9_-]+\/[0-9a-f-]+$/.test(b.key || '') ? b.key : null;
        if (!key || !['approved', 'rejected', 'pending'].includes(b.status)) return err(400, 'bad_request');
        const o = await env.BUCKET.get(key); if (!o) return err(404, 'not_found');
        const data = await o.arrayBuffer();
        await env.BUCKET.put(key, data, { httpMetadata: o.httpMetadata, customMetadata: { ...o.customMetadata, status: b.status, reviewedAt: new Date().toISOString() } });
        const m = o.customMetadata || {};
        if (b.status === 'approved' && (m.kind === 'main' || m.kind === 'alt')) { const r = await redoMap(env); if (r[m.id] && (m.at || '') > (r[m.id].at || '')) { delete r[m.id]; await redoSave(env, r); return json({ ok: true, redoCleared: m.id }); } }
        return json({ ok: true });
      }
      if (p === '/api/admin/fixtext' && req.method === 'GET') return json({ fix: await fixMap(env) });
      if (p === '/api/admin/fixtext' && req.method === 'POST') {
        const b = await req.json().catch(() => ({})); const id = String(b.id || ''); if (!ITEMS[id]) return err(400, 'unknown_line');
        const r = await fixMap(env); const t = clean(b.text, MAX_TEXT);
        if (t) r[id] = { text: t, at: new Date().toISOString() }; else delete r[id];
        await env.BUCKET.put('fixtext.json', JSON.stringify(r), { httpMetadata: { contentType: 'application/json' } }); return json({ fix: r });
      }
      if (p === '/api/admin/redo' && req.method === 'POST') {
        const b = await req.json().catch(() => ({})); const id = String(b.id || ''); if (!ITEMS[id]) return err(400, 'unknown_line');
        const r = await redoMap(env);
        if (b.clear === true) delete r[id]; else r[id] = { note: clean(b.note, MAX_TEXT), at: new Date().toISOString() };
        await redoSave(env, r); return json({ redo: r });
      }
      if (p === '/api/admin/delete' && req.method === 'POST') { const key = await keyOf(); if (!key) return err(400, 'bad_key'); await env.BUCKET.delete(key); return json({ ok: true }); }
    }
    return err(404, 'not_found');
  },
};
