import test from 'node:test';
import assert from 'node:assert/strict';
import { start } from './mailbox.mjs';

const token = c => c.repeat(43), id = c => c.repeat(22);
let mf, url; test.before(async () => { mf = start(); url = await mf.ready; }); test.after(() => mf.dispose());
const send = async (body, raw) => { const r = await fetch(url, { method: 'POST', body: raw ?? JSON.stringify(body) }); return { status: r.status, headers: r.headers, ...await r.json() }; };

test('hands each phone what it has not seen', async () => {
  assert.deepEqual((await send({ token: token('a'), since: 0 })).items, []);
  assert.deepEqual((await send({ token: token('a'), since: 0, put: [[id('1'), 'one'], [id('2'), 'two']] })).items, [], 'your own records are not echoed');
  let r = await send({ token: token('a'), since: 0 }); assert.deepEqual(r.items, [[id('1'), 'one'], [id('2'), 'two']]); assert.equal(r.rev, 2);
  await send({ token: token('a'), since: 2, put: [[id('1'), 'new']] }); r = await send({ token: token('a'), since: 2 }); assert.deepEqual(r.items, [[id('1'), 'new']]); assert.equal(r.rev, 3);
});
test('one pair can never see another', async () => {
  await send({ token: token('b'), since: 0, put: [[id('1'), 'secret']] });
  assert.deepEqual((await send({ token: token('c'), since: 0 })).items, []);
  assert.equal((await send({ token: token('b').slice(1) })).status, 400);
});
test('a long shelf arrives in pages with nothing missing', async () => {
  for (let k = 0; k < 11; k++) await send({ token: token('d'), since: 0, put: Array.from({ length: 40 }, (_, i) => [String(k * 40 + i).padStart(22, '0'), 'x' + i]) });
  let since = 0, got = [], r; do { r = await send({ token: token('d'), since }); got.push(...r.items); since = r.rev; } while (r.more);
  assert.equal(got.length, 440); assert.equal(new Set(got.map(x => x[0])).size, 440);
});
test('stopping leaves nothing to read, and says so', async () => {
  await send({ token: token('e'), since: 0, put: [[id('1'), 'x']] }); await send({ token: token('e'), remove: true });
  const r = await send({ token: token('e'), since: 0, put: [[id('2'), 'y']] }); assert.equal(r.status, 410); assert.equal(r.items, undefined);
});
test('junk is refused', async () => {
  const t = token('f'), bad = [null, 5, {}, { token: 5 }, { token: t, since: -1 }, { token: t, since: 'x' }, { token: t, put: 'x' }, { token: t, put: [[id('1')]] }, { token: t, put: [['short', 'x']] }, { token: t, put: [[id('1'), '<b>']] }, { token: t, put: [[id('1'), 'x'.repeat(40001)]] }, { token: t, put: Array(41).fill([id('1'), 'x']) }, { token: "x' OR 1=1 --".padEnd(43, 'x') }];
  for (const b of bad) assert.equal((await send(b)).status, 400, JSON.stringify(b)?.slice(0, 60));
  assert.equal((await send(null, '{')).status, 400); assert.equal((await send(null, 'x'.repeat(200001))).status, 413);
  assert.equal((await fetch(url, { method: 'PUT', body: 'x' })).status, 405);
});
test('answers carry the security headers, and set no cookies', async () => {
  const { headers } = await send({ token: token('g') });
  for (const h of ['strict-transport-security', 'x-content-type-options', 'x-frame-options', 'referrer-policy', 'content-security-policy']) assert.ok(headers.get(h), h);
  assert.equal(headers.get('set-cookie'), null); assert.equal(headers.get('cache-control'), 'no-store');
});
test('a flood is slowed down', async () => {
  const m = start(0, 5), u = await m.ready, codes = []; for (let i = 0; i < 8; i++) codes.push((await fetch(u, { method: 'POST', body: JSON.stringify({ token: token('h') }) })).status);
  await m.dispose(); assert.deepEqual(codes, [200, 200, 200, 200, 200, 429, 429, 429]);
});
