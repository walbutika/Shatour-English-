// Runs cloudflare/shatour-voice/worker.js locally with an in-memory stand-in for R2, for the automated tests.
// usage: node local_server.mjs <port>   (keys come from INVITE_KEY / REVIEW_KEY / ADMIN_KEY in the environment)
import http from 'node:http';
import { pathToFileURL } from 'node:url';
import path from 'node:path';
const root = path.resolve(path.dirname(new URL(import.meta.url).pathname), '../..');
const worker = (await import(pathToFileURL(path.join(root, 'cloudflare/shatour-voice/worker.js')).href)).default;
const enc = new TextEncoder();
class R2 {           // the parts of the R2 Workers API the Worker uses, with R2's 2 KB custom-metadata limit
  m = new Map(); calls = [];
  obj(k, withBody) { const o = this.m.get(k); if (!o) return null; const data = o.data;
    const r = { key: k, size: data.length, uploaded: o.uploaded, httpMetadata: { ...o.httpMetadata }, customMetadata: { ...o.customMetadata } };
    if (withBody) Object.assign(r, { body: new Blob([data]).stream(), arrayBuffer: async () => data.slice().buffer, text: async () => new TextDecoder().decode(data), json: async () => JSON.parse(new TextDecoder().decode(data)) });
    return r; }
  async put(k, v, o = {}) { this.calls.push(['put', k]);
    const cm = o.customMetadata || {}; for (const x of Object.values(cm)) if (typeof x !== 'string') throw new Error('R2: customMetadata values must be strings');
    const sz = Object.entries(cm).reduce((a, [x, y]) => a + enc.encode(x).length + enc.encode(y).length, 0); if (sz > 2048) throw new Error('R2: custom metadata over 2 KB: ' + sz);
    let data; if (typeof v === 'string') data = enc.encode(v); else if (v instanceof ArrayBuffer) data = new Uint8Array(v.slice(0)); else if (ArrayBuffer.isView(v)) data = new Uint8Array(v); else if (v == null) data = new Uint8Array(); else data = new Uint8Array(await new Response(v).arrayBuffer());
    this.m.set(k, { data, httpMetadata: o.httpMetadata || {}, customMetadata: cm, uploaded: new Date() }); return this.obj(k); }
  async get(k) { return this.obj(k, true); }
  async head(k) { return this.obj(k); }
  async delete(k) { this.calls.push(['delete', k]); for (const x of [].concat(k)) this.m.delete(x); }
  async list({ prefix = '', cursor, limit = 1000, include = [] } = {}) {
    const keys = [...this.m.keys()].filter(k => k.startsWith(prefix)).sort(); const start = cursor ? +cursor : 0, page = keys.slice(start, start + Math.min(limit, 3));  // tiny pages to exercise paging
    const objects = page.map(k => { const o = this.obj(k); if (!include.includes('customMetadata')) delete o.customMetadata; return o; });
    const truncated = start + page.length < keys.length; return { objects, truncated, cursor: truncated ? String(start + page.length) : undefined }; }
}
const env = { BUCKET: new R2(), INVITE_KEY: process.env.INVITE_KEY, REVIEW_KEY: process.env.REVIEW_KEY, ADMIN_KEY: process.env.ADMIN_KEY };
globalThis.__R2 = env.BUCKET;
http.createServer(async (q, s) => {
  const chunks = []; for await (const c of q) chunks.push(c); const body = Buffer.concat(chunks);
  if (q.url === '/__r2') { s.setHeader('Content-Type', 'application/json'); s.end(JSON.stringify({ keys: [...env.BUCKET.m.keys()], calls: env.BUCKET.calls.length })); return; }   // test inspection only
  const req = new Request('http://' + q.headers.host + q.url, { method: q.method, headers: q.headers, body: ['GET', 'HEAD'].includes(q.method) ? undefined : body });
  try { const r = await worker.fetch(req, env, {}); s.writeHead(r.status, Object.fromEntries(r.headers)); s.end(Buffer.from(await r.arrayBuffer())); }
  catch (e) { console.error('WORKER ERROR', e); s.writeHead(500); s.end(String(e)); }
}).listen(+process.argv[2] || 8787, '127.0.0.1', () => console.log('ready'));
