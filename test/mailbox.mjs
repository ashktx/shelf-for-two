// Runs the real mailbox code in Cloudflare's local simulator. As a script it serves on the port given, for shared.py.
import { Miniflare, convertV4MiniflareOptions } from 'miniflare';
import { readFileSync } from 'node:fs';
export const start = (port = 0, limit = 100000) => new Miniflare(convertV4MiniflareOptions({
  port, host: '127.0.0.1', name: 'mailbox', modules: [{ type: 'ESModule', path: 'worker.js', contents: readFileSync(new URL('../server/worker.js', import.meta.url), 'utf8') }], compatibilityDate: '2026-12-01',
  durableObjects: { SHELF: { className: 'Shelf', useSQLite: true } }, ratelimits: { RATE: { namespace_id: '7402', simple: { limit, period: 60 } } },
}));
if (process.argv[1] === new URL(import.meta.url).pathname) { const mf = start(+process.argv[2] || 0); console.log(String(await mf.ready)); }
