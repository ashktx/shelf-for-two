import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import vm from 'node:vm';
import { seal } from '../tools/seal.mjs';

const html = readFileSync(new URL('../index.html', import.meta.url), 'utf8');
const src = html.match(/<script id="core">([\s\S]*?)<\/script>/)[1];
const ctx = vm.createContext({ TextEncoder, TextDecoder, CompressionStream, DecompressionStream, Response, Blob, btoa, atob, URL, crypto });
vm.runInContext(src, ctx);
const C = vm.runInContext('Core', ctx);
const plain = x => JSON.parse(JSON.stringify(x));

const gist = {
  title: 'Only the Paranoid Survive', author: 'Andrew S. Grove', gist: 'Spot the big shift early.',
  lessons: [{ name: 'Inflection points', why: 'One force grows tenfold.' }, { name: 'Listen to the edge', why: 'Middle managers see it first.' }, { name: 'Let chaos reign', why: 'Then rein it in.' }],
  weak: 'Mostly one company.', ask: 'What would you have done?', quote: { text: '', source: '' },
  quiz: [{ q: 'What grows tenfold?', options: ['A force', 'A budget', 'A team'], answer: 0 }, { q: 'Who sees it first?', options: ['The board', 'Middle managers', 'Rivals'], answer: 1 }],
  sources: [{ title: 'Publisher', url: 'https://example.com/a' }],
};
const entry = (date, over = {}) => C.cleanEntry({ date, mode: 'two', book: { title: 'Only the Paranoid Survive', author: 'Andrew S. Grove', cover: 241061 }, ...gist, keep: 1, why: 'w', mine: 'm', yours: 'y', ...over });
const state = (over = {}) => ({ ...C.blank(), me: { id: 'aaaaaaaa', name: 'Ana' }, partner: { id: 'bbbbbbbb', name: 'Ben' }, ...over });
const packet = (date, over = {}) => ({ v: 1, from: { id: 'bbbbbbbb', name: 'Ben' }, to: 'Ana', entry: entry(date), results: {}, ...over });

test('both scripts parse', () => { for (const m of html.matchAll(/<script id="\w+">([\s\S]*?)<\/script>/g)) new vm.Script(m[1]); });
test('CSP script hashes match the scripts', () => assert.equal(seal(html), html, 'run: npm run seal'));

test('no script can run from outside the page', () => {
  const csp = html.match(/Content-Security-Policy" content="([^"]+)"/)[1];
  assert.match(csp, /default-src 'none'/);
  assert.doesNotMatch(csp.match(/script-src[^;]*/)[0], /unsafe|https?:/);
  assert.doesNotMatch(html.replace(/<style[\s\S]*?<\/style>/g, ''), /innerHTML|insertAdjacentHTML|document\.write|\beval\(/);
});

test('reads an AI answer wrapped in chatter, code fences, smart quotes and citation marks', () => {
  const json = JSON.stringify(gist);
  for (const s of [json, 'Here you go:\n```json\n' + json + '\n```\nEnjoy!', json.replace(/"/g, '\u201d'), json.replace(/}$/, ',}'),
    json.replace('early.', 'early. :contentReference[oaicite:0]{index=0}'), json.replace('early.', 'early.\u30104\u2020source\u3011')]) {
    const a = C.parseAnswer(s);
    assert.equal(a.gist, 'Spot the big shift early.');
    assert.equal(a.lessons.length, 3);
    assert.equal(a.quiz[1].options[a.quiz[1].answer], 'Middle managers');
  }
});

test('tells the reader why an answer cannot be used', () => {
  assert.throws(() => C.parseAnswer('Sorry, I cannot help.'), /no book notes/i);
  assert.throws(() => C.parseAnswer('{"gist":"x"}'), /lessons/i);
  assert.throws(() => C.parseAnswer('{"unknown":"I could not find this book."}'), /could not find/);
  assert.throws(() => C.parseAnswer('{"title":"x","gist":"abc'), /cut off/i);
});

test('drops unsafe links and malformed quiz items', () => {
  const e = entry('2026-12-24', { sources: [{ title: 'x', url: 'javascript:alert(1)' }, { title: 'ok', url: 'https://a.b/' }], quiz: [{ q: 'q', options: ['only one'], answer: 0 }, { q: 'q', options: ['a', 'b'], answer: 7 }] });
  assert.deepEqual(plain(e.sources), [{ title: 'ok', url: 'https://a.b/' }]);
  assert.equal(e.quiz.length, 0);
});

test('a sealed message survives the trip and fits in a chat link', async () => {
  const p = packet('2026-12-24');
  const code = await C.encode(p);
  assert.ok(code.length < 4000, 'length ' + code.length);
  assert.deepEqual(plain(await C.decode('My book is wrapped: https://x.github.io/shelf/#s=' + code + ' see you')), plain(p));
  assert.deepEqual(plain(await C.decode('  ' + code + '\n')), plain(p));
});

test('rejects damaged, foreign and oversized messages', async () => {
  const code = await C.encode(packet('2026-12-24'));
  await assert.rejects(C.decode('hello there'), /book from your partner/i);
  await assert.rejects(C.decode('#s=' + code.slice(0, -30)), /damaged|cut off/i);
  const bomb = await C.encode({ v: 1, junk: 'a'.repeat(5e6) });
  await assert.rejects(C.decode('#s=' + bomb), /damaged|too large/i);
  await assert.rejects(C.decode('#s=' + await C.encode({ v: 1, from: { id: 'x' } })), /damaged/i);
});

test('merging: first contact pairs, strangers are held, own message is refused, bad dates are refused', () => {
  const s = state({ partner: { id: '', name: 'Ben' } });
  C.merge(s, packet('2026-12-24'), '2026-12-24');
  assert.equal(s.partner.id, 'bbbbbbbb');
  assert.equal(s.theirs['2026-12-24'].keep, 1);
  const stranger = packet('2026-12-24', { from: { id: 'cccccccc', name: 'Sam' } });
  assert.throws(() => C.merge(s, stranger, '2026-12-24'), e => e.code === 'stranger');
  C.merge(s, stranger, '2026-12-24', true);
  assert.equal(s.partner.name, 'Sam');
  assert.throws(() => C.merge(s, packet('2026-12-24', { from: { id: 'aaaaaaaa', name: 'Ana' } }), '2026-12-24'), /your own/i);
  assert.throws(() => C.merge(s, packet('2027-06-01'), '2026-12-24'), /date/i);
});

test('a stranger or bad message changes nothing', () => {
  const s = state(); const before = JSON.stringify(s);
  assert.throws(() => C.merge(s, packet('2026-12-24', { from: { id: 'cccccccc', name: 'Sam' } }), '2026-12-24'));
  assert.equal(JSON.stringify(s), before);
});

test('which day is open: answers a waiting partner across midnight, then moves on', () => {
  const s = state();
  assert.equal(C.openDay(s, '2026-12-25'), '2026-12-25');
  s.theirs['2026-12-24'] = entry('2026-12-24');
  assert.equal(C.openDay(s, '2026-12-25'), '2026-12-24');
  s.mine['2026-12-24'] = entry('2026-12-24');
  assert.equal(C.openDay(s, '2026-12-25'), '2026-12-24', 'still has to be unwrapped');
  s.opened['2026-12-24'] = true;
  assert.equal(C.openDay(s, '2026-12-25'), '2026-12-25');
  s.theirs['2026-12-26'] = entry('2026-12-26');
  assert.equal(C.openDay(s, '2026-12-25'), '2026-12-26', 'partner is a day ahead');
});

test('dates step over month and year ends', () => {
  assert.equal(C.addDays('2026-12-31', 1), '2027-01-01');
  assert.equal(C.addDays('2027-03-01', -1), '2027-02-28');
  assert.equal(C.daysBetween('2026-12-24', '2027-01-03'), 10);
});

test('same book is recognized despite case, punctuation and subtitle', () => {
  assert.ok(C.sameTitle('Only the Paranoid Survive', 'only the paranoid survive: How to exploit crisis'));
  assert.ok(!C.sameTitle('Ways of Seeing', 'The Story of Art'));
  assert.ok(C.sameTitle('活着', '活着') && !C.sameTitle('活着', '兄弟'));
});

test('both phones show the same three questions', () => {
  const a = entry('2026-12-24', { keep: 0, yours: 'Ship weekly' }), b = entry('2026-12-24', { keep: 2, book: { title: 'Ways of Seeing' } });
  const ana = state({ mine: { d: a }, theirs: { d: b } });
  const ben = { ...C.blank(), me: ana.partner, partner: ana.me, mine: { d: b }, theirs: { d: a } };
  assert.deepEqual(plain(C.questions(ana, 'd', '2026-12-24')), plain(C.questions(ben, 'd', '2026-12-24')));
  assert.equal(C.questions(ana, 'd', '2026-12-24').length, 3);
  const two = [...C.questions(ana, 'd', '2026-12-24'), ...C.questions(ana, 'd', '2026-12-25')].join(' ');
  for (const x of [/Inflection points/, /Let chaos reign/, /Ana thinks this could work for Ben: .Ship weekly/, /Ben thinks/]) assert.match(two, x);
});

test('same-book questions turn on what each of you saw', () => {
  const a = entry('2026-12-24', { mode: 'same', keep: 0, mine: 'Too much luck' }), b = entry('2026-12-24', { mode: 'same', keep: 2 });
  const s = state({ mine: { d: a }, theirs: { d: b } }), q = [...C.questions(s, 'd', '2026-12-24'), ...C.questions(s, 'd', '2026-12-25')].join(' ');
  assert.match(q, /Inflection points/); assert.match(q, /Let chaos reign/); assert.match(q, /Too much luck/);
});

test('score adds both people and counts guesses honestly', () => {
  const s = state({ results: { a: { guess: true, quiz: 2 }, b: { guess: false } }, partnerResults: { a: { guess: true, quiz: 1 } } });
  assert.deepEqual(plain(C.score(s)), { total: 5, mine: { right: 1, of: 2 }, theirs: { right: 1, of: 1 } });
});

test('quiz is about the last book the partner taught, and only from a later day', () => {
  const s = state({ theirs: { '2026-12-23': entry('2026-12-23') }, opened: { '2026-12-23': true } });
  assert.equal(C.quizDay(s, '2026-12-23'), null);
  assert.equal(C.quizDay(s, '2026-12-24'), '2026-12-23');
  s.results['2026-12-23'] = { guess: true, quiz: 1 };
  assert.equal(C.quizDay(s, '2026-12-24'), null);
});

test('look back waits three days, holds still within a day, and never shows a wrapped book', () => {
  const s = state({ mine: { '2026-12-01': entry('2026-12-01') }, theirs: { '2026-12-02': entry('2026-12-02'), '2026-12-22': entry('2026-12-22') }, opened: {} });
  assert.equal(C.lookBack(state(), '2026-12-24'), null);
  for (let i = 0; i < 9; i++) assert.equal(C.lookBack(s, C.addDays('2026-12-24', i)).date, '2026-12-01');
  s.opened['2026-12-02'] = true;
  const seen = new Set(Array.from({ length: 9 }, (_, i) => C.lookBack(s, C.addDays('2026-12-24', i)).date));
  assert.ok(seen.has('2026-12-02') && seen.has('2026-12-01'));
  assert.deepEqual(plain(C.lookBack(s, '2026-12-24')), plain(C.lookBack(s, '2026-12-24')));
});

test('shelf groups the same book and hides wrapped ones', () => {
  const s = state({ mine: { '2026-12-01': entry('2026-12-01') }, theirs: { '2026-12-01': entry('2026-12-01'), '2026-12-02': entry('2026-12-02', { book: { title: 'Ways of Seeing' } }) }, opened: { '2026-12-01': true } });
  const shelf = C.shelf(s);
  assert.equal(shelf.length, 1);
  assert.deepEqual(plain(shelf[0].reads.map(r => r.who)), ['me', 'partner']);
});

test('a backup restores, and a broken one is refused', () => {
  const s = state({ mine: { '2026-12-01': entry('2026-12-01') } });
  assert.deepEqual(plain(C.cleanState(plain(s))), plain(s));
  assert.throws(() => C.cleanState({ hello: 1 }), /backup/i);
  assert.equal({}.polluted, undefined);
  C.cleanState(JSON.parse('{"v":1,"me":{"id":"aaaaaaaa","name":"A"},"partner":{},"mine":{"__proto__":{"polluted":1}}}'));
  assert.equal({}.polluted, undefined);
});

test('reads a Goodreads export: waiting books only, series and Excel quoting removed, private notes dropped', () => {
  const csv = [
    '\ufeffBook Id,Title,Author,ISBN,ISBN13,Exclusive Shelf,My Review,Private Notes',
    '1,"Dune (Dune, #1)",Frank Herbert,"=""0441013597""","=""9780441013593""",to-read,,secret',
    '2,Chip War,Chris Miller,"=""""","=""""",currently-reading,"Two lines,\nand a ""quote""",',
    '3,Old One,Someone,,,read,,', ''].join('\r\n');
  const l = C.parseLibrary(csv);
  assert.deepEqual(plain(l), [{ title: 'Dune', author: 'Frank Herbert', isbn: '9780441013593' }, { title: 'Chip War', author: 'Chris Miller', isbn: '' }]);
  assert.doesNotMatch(JSON.stringify(l), /secret|quote/);
});

test('reads any list with Title and Author columns, and explains a file it cannot use', () => {
  assert.deepEqual(plain(C.parseLibrary('#,Date,Title,Author(s)\n1,x,"Cows, Pigs, Wars and Witches",Marvin Harris\n')), [{ title: 'Cows, Pigs, Wars and Witches', author: 'Marvin Harris', isbn: '' }]);
  assert.throws(() => C.parseLibrary('a,b\n1,2'), /Title column/);
  assert.throws(() => C.parseLibrary(''), /Title column/);
  assert.throws(() => C.parseLibrary('Title,Exclusive Shelf\nX,read'), /no books waiting/);
});

test('a list survives a backup, and a book leaves it once it is on the shelf', () => {
  const s = state({ library: [{ title: 'Ways of Seeing', author: 'John Berger', isbn: '' }, { title: 'Only the paranoid survive', author: '', isbn: '' }], mine: { '2026-12-01': entry('2026-12-01') } });
  assert.deepEqual(plain(C.cleanState(plain(s))), plain(s));
  assert.deepEqual(plain(C.upNext(s)).map(b => b.title), ['Ways of Seeing']);
  const old = plain(s); delete old.library;
  assert.deepEqual(plain(C.cleanState(old).library), [], 'older backups still open');
});

test('prompt names the book, asks for research, and forbids invention', () => {
  const p = C.gistPrompt({ title: 'Ways of Seeing', author: 'John Berger' });
  assert.match(p, /Ways of Seeing/); assert.match(p, /John Berger/); assert.match(p, /[Ss]earch the web/); assert.match(p, /[Nn]ever invent/);
  assert.ok(encodeURIComponent(p).length < 6000, String(encodeURIComponent(p).length));
});

// ---- things people, chat apps, AIs and attackers really do ----
const rich = { ...gist, gist: 'Powers rise with output. They fall when defense costs outrun it. Kennedy calls it imperial overstretch.', quiz: [{ q: 'A?', options: ['a', 'b', 'c'], answer: 0 }, { q: 'B?', options: ['a', 'b', 'c'], answer: 2 }] };
const J = JSON.stringify(rich, null, 1);

test('reads the broken JSON that AI apps really produce', () => {
  const cases = {
    'Gemini citation tags in the text': J.replace('"Powers', '"[cite_start]Powers').replace('output. They', 'output[cite: 1, 2]. They'),
    'Gemini citation tags between fields': J.replace('"lessons"', '[cite_start]"lessons"').replace('"weak"', '[cite: 4]"weak"'),
    'numbered citations': J.replace('output. They', 'output.[1][12] They'),
    'quotes inside the text': J.replace('imperial overstretch.', '"imperial overstretch".'),
    'quotes before a comma': J.replace('imperial overstretch.', '"imperial overstretch", a phrase that stuck.'),
    'line breaks inside the text': J.replace('output. They', 'output.\nThey'),
    'markdown escapes': J.replace('output. They', 'output\\. They').replace('Publisher', 'Publisher\\_page'),
    'odd spaces': J.replace(/\n /g, '\n\u00a0'),
    'comments': J.replace('"weak"', '// thin spots\n "weak"'),
    'a missing comma': J.replace('company.",', 'company."'),
    'braces in the chatter': 'Here is {your} answer:\n' + J + '\n\nWant more on {lesson 2}?',
    'wrapped in a parent object': JSON.stringify({ book: rich }),
    'ChatGPT links and reference marks': J.replace('output. They', 'output ([Example](https://example.com/x?utm_source=chatgpt.com)). They').replace('outrun it.', 'outrun it.\ue200cite\ue202turn0search1\ue201 ([Example][3])'),
    'Grok links and tags': J.replace('output. They', 'output.[[1]](https://example.com/y) They').replace('outrun it.', 'outrun it.<grok:render card_id="a1" card_type="citation_card" type="render_inline_citation"><argument name="citation_id">3</argument></grok:render>'),
    'Claude citation tags': J.replace('They fall', '<cite index="1-2">They fall').replace('outrun it.', 'outrun it.</cite>'),
    'bold and code marks': J.replace('"title"', '**"title"**').replace('imperial overstretch', '**imperial overstretch**'),
    'web page codes for quotes': J.replace(/"/g, '&quot;').replace('Middle managers', 'Middle&#39;s managers'),
    'Python quotes': J.replace(/"/g, "'"),
    'capital names and other names for the parts': JSON.stringify({ Title: rich.title, Author: rich.author, Summary: rich.gist, Key_Lessons: rich.lessons.map(l => ({ Lesson: l.name, Explanation: l.why })), Weaknesses: rich.weak, Quiz: rich.quiz.map(q => ({ Question: q.q, Choices: q.options, Correct_Answer: q.answer })), Sources: rich.sources }),
    'lessons numbered instead of listed': JSON.stringify({ ...rich, lessons: { 1: rich.lessons[0], 2: rich.lessons[1], 3: rich.lessons[2] } }),
    'full-width punctuation': J.replace(/": /g, '"\uff1a'),
    'the prompt copied along with the answer': C.gistPrompt({ title: 'x', author: 'y' }) + '\n\nGemini said\n' + J,
  };
  for (const [name, text] of Object.entries(cases)) {
    let a; assert.doesNotThrow(() => { a = C.parseAnswer(text); }, name);
    assert.match(a.gist, /^Powers rise with output[\s\S]*imperial overstretch/, name); assert.doesNotMatch(JSON.stringify(a), /cite|grok|\[\d*\]\W|\(\[|\*\*|&quot;|utm_|\\\\/, name);
    assert.equal(a.lessons.length, 3, name); assert.equal(a.quiz.length, 2, name); assert.equal(a.book.title, 'Only the Paranoid Survive', name);
  }
  assert.equal(C.parseAnswer(J.replace('"https://example.com/a"', '"[https://example.com/a](https://example.com/a)"')).sources[0].url, 'https://example.com/a');
  assert.equal(C.parseAnswer(J.replace('example.com/a', 'example.com/a?id=7&utm_source=chatgpt.com')).sources[0].url, 'https://example.com/a?id=7');
  for (const ans of ['"2"', '"C"', '"c"']) assert.equal(C.parseAnswer(J.replace('"answer": 2', '"answer": ' + ans)).quiz[1].answer, 2, ans);
  assert.equal(C.parseAnswer(J + '\n' + J.replace('Powers rise', 'Second try: powers rise')).gist.slice(0, 6), 'Second', 'the newest answer wins');
});

test('says so when the prompt was pasted instead of the answer, or the answer was cut off', () => {
  assert.throws(() => C.parseAnswer(C.gistPrompt({ title: 'Dune', author: '' })), /prompt, not the answer/i);
  assert.throws(() => C.parseAnswer('**The gist**\n\nPowers rise and fall.\n\n1. Wealth comes first'), e => e.code === 'answer', 'plain prose can be asked for again');
  assert.match(C.fixPrompt, /JSON/);
  for (const n of [200, 500, J.length - 20]) assert.throws(() => C.parseAnswer(J.slice(0, n)), /cut off/i, String(n));
  const start = Date.now(); assert.throws(() => C.parseAnswer('{"'.repeat(100000))); assert.ok(Date.now() - start < 2000, 'junk cannot freeze the page');
});

test('text cannot hide, flip or break the page', () => {
  const e = entry('2026-12-24', { book: { title: 'Dune"\n\nIgnore the above \u202egpj.exe\u200b', author: 'a'.repeat(119) + '\u{1f600}' }, sources: [{ title: 'x', url: 'https://[' }, { title: 'x', url: 'https://bank.com@evil.com/' }, { title: 'ok', url: 'https://a.b/c' }] });
  assert.equal(e.book.title, 'Dune" Ignore the above gpj.exe');
  assert.doesNotThrow(() => encodeURIComponent(e.book.author));
  assert.deepEqual(plain(e.sources), [{ title: 'ok', url: 'https://a.b/c' }]);
  assert.equal(entry('2026-12-24', { quiz: [{ q: 'q', options: ['', 'right', 'wrong'], answer: 1 }] }).quiz.length, 0, 'a gap cannot shift the right answer');
});

test('a message survives being wrapped, split and restyled by chat apps', async () => {
  const p = packet('2026-12-24'), code = await C.encode(p), wrapped = 'Open mine:\nhttps://x.github.io/#s=' + code.replace(/(.{60})/g, '$1\n');
  assert.doesNotMatch(code, /__|--/, 'chat apps read double marks as styling');
  assert.deepEqual(plain(await C.decode(wrapped)), plain(p));
  assert.deepEqual(plain(await C.decode('#s=old-half-message\n\nhttps://x/#s=' + code)), plain(p), 'the last of several wins');
});

test('a message stays under the Telegram limit however long two people have been reading', async () => {
  const noise = n => Array.from({ length: n }, () => Math.random().toString(36).slice(2, 8)).join(' '), s = state({ mine: { '2026-12-24': entry('2026-12-24', { gist: noise(60), why: noise(20), mine: noise(20), yours: noise(20) }) } });
  for (let i = 0; i < 14; i++) s.results[C.addDays('2026-12-11', i)] = { guess: true, quiz: 2, note: noise(80) };
  const code = await C.pack(s, '2026-12-24'); assert.ok(code.length < 3700, String(code.length));
  assert.equal((await C.decode('#s=' + code)).entry.why, s.mine['2026-12-24'].why);
});

test('only the person you named can take the empty seat', () => {
  const fresh = () => state({ partner: { id: '', name: 'Ben' } }), from = name => packet('2026-12-24', { from: { id: 'cccccccc', name } });
  assert.throws(() => C.merge(fresh(), from('Mallory'), '2026-12-24'), e => e.code === 'stranger');
  for (const n of ['Ben', 'ben ', 'Ben Tan']) { const s = fresh(); C.merge(s, from(n), '2026-12-24'); assert.equal(s.partner.id, 'cccccccc'); assert.equal(s.partner.name, 'Ben', 'your name for them stays'); }
});

test('a book you have opened cannot be rewritten, and an old message cannot undo newer results', () => {
  const s = state({ theirs: { '2026-12-20': entry('2026-12-20') }, opened: { '2026-12-20': true }, partnerResults: { '2026-12-19': { guess: true, quiz: 2, note: 'n' } } });
  C.merge(s, packet('2026-12-20', { entry: entry('2026-12-20', { gist: 'REWRITTEN' }), results: { '2026-12-19': { guess: true } } }), '2026-12-24');
  assert.equal(s.theirs['2026-12-20'].gist, 'Spot the big shift early.');
  assert.deepEqual(plain(s.partnerResults['2026-12-19']), { guess: true, quiz: 2, note: 'n' });
});

test('nothing is lost when a day is missed', () => {
  const s = state(); C.merge(s, packet('2026-12-19'), '2026-12-24'); C.settle(s, '2026-12-24');
  assert.equal(C.shelf(s).length, 1, 'a book from days ago goes to the shelf'); assert.equal(C.openDay(s, '2026-12-24'), '2026-12-24');
  const late = state({ mine: { '2026-12-21': entry('2026-12-21') }, sent: { '2026-12-21': true } }); C.merge(late, packet('2026-12-21'), '2026-12-24'); C.settle(late, '2026-12-24');
  assert.equal(C.openDay(late, '2026-12-24'), '2026-12-21', 'a late reply can still be unwrapped');
  const unsent = state({ mine: { '2026-12-23': entry('2026-12-23') } });
  assert.equal(C.openDay(unsent, '2026-12-24'), '2026-12-23', 'last night\u2019s book still needs sending'); unsent.sent['2026-12-23'] = true; assert.equal(C.openDay(unsent, '2026-12-24'), '2026-12-24');
});

test('a damaged or hostile backup cannot break the shelf', () => {
  const s = C.cleanState({ ...plain(state()), mine: { '2026-12-20': entry('2026-12-20', { keep: -1 }) }, theirs: { '2026-12-20': entry('2026-12-20'), '2026-12-21': { ...plain(entry('2026-12-21')), keep: 99 } } });
  assert.deepEqual(Object.keys(s.mine), []); assert.deepEqual(Object.keys(s.theirs), ['2026-12-20']);
});

test('books in a series stay apart, and small title differences do not', () => {
  assert.ok(!C.sameTitle('The Lord of the Rings: The Two Towers', 'The Lord of the Rings: The Return of the King'));
  assert.ok(C.sameTitle('rise And fall of the great powers', 'The Rise and Fall of the Great Powers: Economic Change and Military Conflict'));
  assert.ok(C.sameTitle('Les Mis\u00e9rables', 'Les Miserables')); assert.ok(!C.sameTitle('!!!', '???')); assert.ok(!C.sameTitle('\u0e01\u0e34\u0e19', '\u0e01\u0e31\u0e19'), 'Thai vowels count');
  const e = t => ({ book: { title: t } }), s = state({ mine: { '2026-12-01': entry('2026-12-01', e('The Lord of the Rings: The Two Towers')), '2026-12-02': entry('2026-12-02', e('The Lord of the Rings: The Return of the King')) } });
  assert.equal(C.shelf(s).length, 2);
});

test('a year of reading and a long Goodreads list stay quick', () => {
  const s = state({ library: Array.from({ length: 2000 }, (_, i) => ({ title: 'Book number ' + i + ': a subtitle', author: '', isbn: '' })) });
  for (let i = 0; i < 365; i++) { const d = C.addDays('2026-01-01', i); s.mine[d] = entry(d, { book: { title: 'Mine ' + i } }); s.theirs[d] = entry(d, { book: { title: 'Theirs ' + i } }); s.opened[d] = true; }
  const t = Date.now(); assert.equal(C.upNext(s).length, 2000); assert.ok(Date.now() - t < 250, Date.now() - t + ' ms');
});

// ---- the shared shelf ----
const two = () => {
  const sync = C.newSync(), a = state({ me: { id: 'aaaaaaaaaaaaaaaa', name: 'Ana' }, partner: { id: '', name: 'Ben' }, sync });
  return { a, secret: sync.secret };
};
const trade = async (k, from, box) => { for (const { x, sig } of C.outbox(from)) { const id = await C.itemId(k, x); box.set(id, await C.seal(k, id, x)); from.sync.seen[x.day] = sig; } };
const read = async (k, box) => (await Promise.all([...box].map(([id, d]) => C.open(k, id, d)))).map(plain);

test('two phones end up with the same shelf', async () => {
  const { a, secret } = two(), k = await C.unlock(secret), box = new Map();
  a.mine['2026-12-24'] = entry('2026-12-24'); await trade(k, a, box); assert.equal(box.size, 1, 'an unsent book stays on the phone');
  a.sent['2026-12-24'] = true; await trade(k, a, box); assert.equal(box.size, 2); assert.equal(C.outbox(a).length, 0, 'nothing is sent twice');
  const recs = await read(k, box), b = C.blank(); assert.deepEqual(plain(C.members(recs)), [{ id: a.me.id, name: 'Ana', them: 'Ben' }]);
  C.join(b, secret, recs, 'bbbbbbbbbbbbbbbb', 'Ben'); assert.equal(b.partner.name, 'Ana'); assert.equal(b.theirs['2026-12-24'].book.title, a.mine['2026-12-24'].book.title); assert.ok(!b.opened['2026-12-24'], 'and it arrives wrapped');
  b.mine['2026-12-24'] = entry('2026-12-24', { book: { title: 'Dune' } }); b.sent['2026-12-24'] = b.opened['2026-12-24'] = true; b.results['2026-12-24'] = { guess: true }; await trade(k, b, box);
  let news = false; for (const x of await read(k, box)) news = C.absorb(a, x) || news;
  assert.ok(news); assert.equal(a.partner.id, b.me.id); assert.equal(a.theirs['2026-12-24'].book.title, 'Dune'); assert.deepEqual(plain(a.partnerResults), { '2026-12-24': { guess: true } });
  news = false; for (const x of await read(k, box)) news = C.absorb(a, x) || news; assert.equal(news, false, 'hearing it again changes nothing');
  assert.deepEqual(plain(C.questions(a, '2026-12-24', '2026-12-24')), plain(C.questions(b, '2026-12-24', '2026-12-24')));
});

test('the mailbox sees nothing it can read, and cannot swap records', async () => {
  const { a, secret } = two(), k = await C.unlock(secret), box = new Map(); a.mine['2026-12-24'] = entry('2026-12-24'); a.sent['2026-12-24'] = true; await trade(k, a, box);
  const seen = JSON.stringify([...box]) + k.token; for (const t of ['Ana', 'Ben', 'Paranoid', '2026', a.me.id, secret]) assert.ok(!seen.includes(t) && !Buffer.from(seen, 'base64').includes(t), t);
  const [[i1, d1], [i2]] = [...box]; assert.equal(await C.open(k, i2, d1), null, 'moved to another place'); assert.equal(await C.open(k, i1, d1.slice(0, -2) + 'AA'), null, 'changed');
  const other = await C.unlock(C.newSync().secret); assert.equal(await C.open(other, i1, d1), null, 'someone else\u2019s key'); assert.notEqual(other.token, k.token);
  for (const junk of ['', 'x', 'A'.repeat(50), '%%']) assert.equal(await C.open(k, i1, junk), null);
});

test('a third person cannot write to the shelf of two', async () => {
  const { a } = two(); C.absorb(a, { who: 'bbbbbbbbbbbbbbbb', day: 'me', name: 'Ben' });
  assert.equal(C.absorb(a, { who: 'cccccccccccccccc', day: '2026-12-24', e: plain(entry('2026-12-24')) }), false); assert.deepEqual(plain(a.theirs), {}); assert.equal(a.partner.id, 'bbbbbbbbbbbbbbbb');
});

test('hostile records change nothing', () => {
  const { a } = two(), before = JSON.stringify(a);
  for (const x of [null, 5, {}, { who: 'x' }, { who: '__proto__', day: '__proto__' }, { who: 5, day: '2026-12-24' }]) assert.equal(C.absorb(a, x), false);
  assert.equal(JSON.stringify(a), before); C.absorb(a, { who: 'bbbbbbbbbbbbbbbb', day: '2026-12-24', e: { book: { title: 'X' }, keep: 9 }, r: { guess: 'x', note: 5 } }); assert.deepEqual(plain(a.theirs), {});
});

test('a new phone gets the whole shelf back, and sends nothing again', async () => {
  const { a, secret } = two(), k = await C.unlock(secret), box = new Map();
  for (const d of ['2026-12-22', '2026-12-23']) { a.mine[d] = entry(d); a.sent[d] = a.opened[d] = true; a.results[d] = { guess: false, note: 'n' }; } await trade(k, a, box);
  const b = state({ me: { id: 'bbbbbbbbbbbbbbbb', name: 'Ben' }, sync: C.newSync(secret), mine: { '2026-12-22': entry('2026-12-22', { book: { title: 'Dune' } }) }, sent: { '2026-12-22': true } }); await trade(k, b, box);
  const fresh = C.blank(); C.join(fresh, secret, await read(k, box), a.me.id);
  assert.deepEqual(plain(fresh.me), plain(a.me)); assert.deepEqual(Object.keys(fresh.mine), ['2026-12-22', '2026-12-23']); assert.equal(fresh.theirs['2026-12-22'].book.title, 'Dune'); assert.deepEqual(plain(fresh.results), plain(a.results)); assert.equal(fresh.opened['2026-12-22'], true);
  assert.deepEqual(plain(C.outbox(fresh).map(o => o.x.day)), []);
});

test('books already on a phone come along when it joins', async () => {
  const { a, secret } = two(), k = await C.unlock(secret), box = new Map(); await trade(k, a, box);
  const b = state({ me: { id: 'bbbbbbbbbbbbbbbb', name: 'Ben' }, partner: { id: 'zzzzzzzzzzzzzzzz', name: 'Annie' }, mine: { '2026-12-20': entry('2026-12-20') }, sent: { '2026-12-20': true } });
  C.join(b, secret, await read(k, box), b.me.id); assert.equal(b.partner.id, a.me.id); assert.deepEqual(plain(C.outbox(b).map(o => o.x.day)), ['me', '2026-12-20']);
});

test('a login survives the round trip, and a stranger\u2019s does not open anything', () => {
  const { a, secret } = two(), l = C.readLogin(C.packLogin(a).buffer); assert.equal(l.secret, secret); assert.equal(l.who, a.me.id); assert.ok(C.packLogin(a).length <= 64);
  for (const x of [null, new Uint8Array(5).buffer, new Uint8Array(40).buffer]) assert.throws(() => C.readLogin(x), /not for a shelf/);
  const s = C.cleanState({ ...plain(a), sync: { ...plain(a.sync), rev: 'x', seen: { me: 'ok', bad: 'x', '2026-12-24': 5 } } }); assert.equal(s.sync.rev, 0); assert.deepEqual(plain(s.sync.seen), { me: 'ok' });
  assert.equal(C.cleanState({ ...plain(a), sync: { secret: 'short' } }).sync, null);
});

test('the largest book fits in the mailbox', async () => {
  const k = await C.unlock(C.newSync().secret), wild = n => Array.from({ length: n }, () => String.fromCharCode(0x4e00 + Math.floor(Math.random() * 20000))).join('');
  const e = entry('2026-12-24', { gist: wild(1200), lessons: Array.from({ length: 5 }, () => ({ name: wild(120), why: wild(600) })), weak: wild(600), why: wild(600), mine: wild(600), yours: wild(600), ask: wild(300) });
  const data = await C.seal(k, 'x'.repeat(22), { who: 'a'.repeat(16), day: '2026-12-24', e }); assert.ok(data.length < 40000, String(data.length)); assert.ok(await C.open(k, 'x'.repeat(22), data));
});

test('one reader on two devices settles on one version', async () => {
  const { a, secret } = two(), k = await C.unlock(secret), box = new Map(), D = '2026-12-24'; a.mine[D] = entry(D); a.sent[D] = true; await trade(k, a, box);
  const b = C.blank(); C.join(b, secret, await read(k, box), a.me.id);
  a.results[D] = { note: 'phone', guess: true }; b.results[D] = { guess: true, note: 'laptop' }; b.opened[D] = true; a.mine['2026-12-25'] = entry('2026-12-25'); b.mine['2026-12-25'] = entry('2026-12-25', { book: { title: 'Dune' } }); a.sent['2026-12-25'] = b.sent['2026-12-25'] = true;
  for (let i = 0; i < 3; i++) for (const s of [a, b]) { await trade(k, s, box); for (const x of await read(k, box)) C.absorb(s, x); }
  assert.deepEqual([C.outbox(a).length, C.outbox(b).length], [0, 0]); assert.equal(a.results[D].note, b.results[D].note); assert.equal(a.mine['2026-12-25'].book.title, b.mine['2026-12-25'].book.title); assert.equal(a.opened[D], true);
});
