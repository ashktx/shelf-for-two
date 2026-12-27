// The mailbox behind a shared shelf. Each pair gets its own small database, named by a key only their phones know.
// It holds locked records and cannot read them: no names, titles, dates or addresses.
import { DurableObject } from 'cloudflare:workers';

const MAX_BODY = 200000, MAX_DATA = 40000, MAX_PUT = 40, MAX_ITEMS = 5000, PAGE = 200;
// shortcut: 5,000 records is about seven years for two readers. Raise it before a shelf gets there.
const YEARS_2 = 730 * 864e5;
const HEADERS = { 'access-control-allow-origin': '*', 'cache-control': 'no-store', 'content-type': 'application/json', 'referrer-policy': 'no-referrer', 'strict-transport-security': 'max-age=31536000', 'x-content-type-options': 'nosniff', 'x-frame-options': 'DENY', 'content-security-policy': "default-src 'none'; frame-ancestors 'none'" };
const reply = (body, status = 200) => new Response(JSON.stringify(body), { status, headers: HEADERS });

export default {
  async fetch(request, env) {
    if (request.method !== 'POST') return reply({ error: 'This is the mailbox for Shelf for Two.' }, request.method === 'GET' ? 200 : 405);
    const { success } = await env.RATE.limit({ key: request.headers.get('cf-connecting-ip') || 'local' });
    if (!success) return reply({ error: 'Too many requests.' }, 429);
    if (+request.headers.get('content-length') > MAX_BODY) return reply({ error: 'Too large.' }, 413);
    let b; try { const t = await request.text(); if (t.length > MAX_BODY) return reply({ error: 'Too large.' }, 413); b = JSON.parse(t); } catch { return reply({ error: 'Not readable.' }, 400); }
    const put = b?.put ?? [], since = b?.since ?? 0;
    const good = typeof b?.token === 'string' && /^[\w-]{43}$/.test(b.token) && Number.isSafeInteger(since) && since >= 0 && Array.isArray(put) && put.length <= MAX_PUT
      && put.every(p => Array.isArray(p) && p.length === 2 && typeof p[0] === 'string' && /^[\w-]{22}$/.test(p[0]) && typeof p[1] === 'string' && p[1].length <= MAX_DATA && /^[\w-]+$/.test(p[1]));
    if (!good) return reply({ error: 'Not readable.' }, 400);
    // The token is the only way in. Only its hash is used here, as the name of the pair's own database.
    const hash = new Uint8Array(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(b.token)));
    const shelf = env.SHELF.get(env.SHELF.idFromName([...hash].map(x => x.toString(16).padStart(2, '0')).join('')));
    const [status, body] = b.remove === true ? await shelf.remove() : await shelf.trade(since, put);
    return reply(body, status);
  },
};

export class Shelf extends DurableObject {
  // Takes new records and hands back everything the phone has not seen.
  async trade(since, put) {
    const { storage } = this.ctx, sql = storage.sql;
    if (await storage.get('gone')) return [410, { error: 'This shelf is no longer shared.' }];
    if (put.length) {
      sql.exec('CREATE TABLE IF NOT EXISTS item (rev INTEGER PRIMARY KEY, id TEXT NOT NULL UNIQUE, data TEXT NOT NULL)');
      const { n, rev } = sql.exec('SELECT COUNT(*) AS n, COALESCE(MAX(rev), 0) AS rev FROM item').one();
      if (n + put.length > MAX_ITEMS) return [507, { error: 'This shelf is full.' }];
      put.forEach(([id, data], i) => sql.exec('INSERT OR REPLACE INTO item (rev, id, data) VALUES (?, ?, ?)', rev + i + 1, id, data));
      await storage.setAlarm(Date.now() + YEARS_2);
    }
    if (!sql.exec("SELECT 1 FROM sqlite_master WHERE name = 'item'").toArray().length) return [200, { rev: 0, items: [], more: false }];
    const own = new Set(put.map(p => p[0])), rows = sql.exec('SELECT rev, id, data FROM item WHERE rev > ? ORDER BY rev LIMIT ?', since, PAGE).toArray();
    const top = sql.exec('SELECT COALESCE(MAX(rev), 0) AS rev FROM item').one().rev, more = rows.length === PAGE;
    return [200, { rev: more ? rows.at(-1).rev : top, items: rows.filter(r => !own.has(r.id)).map(r => [r.id, r.data]), more }];
  }
  // Leaves one mark behind, so the other phone learns that sharing stopped instead of filling the shelf again.
  async remove() { await this.ctx.storage.deleteAll(); await this.ctx.storage.put('gone', true); return [200, { gone: true }]; }
  // Nobody has added a book for two years.
  async alarm() { await this.ctx.storage.deleteAll(); }
}
