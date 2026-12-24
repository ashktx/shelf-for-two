# Tries to break the app: careless users, odd names, dead networks, old browsers, midnight, strangers and hostile messages.
from kit import *

LONG, SHORT = 'Aleksandra Wi\u015bniewska-Kowalczyk-Montgom', '\u674e'   # 40 characters, the limit, and one
def state(p, me='Ana', them='Ben', id='bbbbbbbbbbbbbbbb', **more):
    return p.evaluate('''([me, them, id, more]) => { const s = Core.blank(); s.me = { id: 'aaaaaaaaaaaaaaaa', name: me }; s.partner = { id, name: them }; return JSON.stringify({ ...s, ...more }); }''', [me, them, id, more])
def entry(p, ago=0, **more):
    return p.evaluate('''([ago, more]) => Core.cleanEntry({ date: Core.addDays(Core.localDay(), -ago), book: { title: 'Dune', author: 'Frank Herbert', cover: 111 }, gist: 'Sand.', lessons: [{ name: 'One', why: 'w' }, { name: 'Two', why: 'w' }], keep: 0, ...more })''', [ago, more])
def link(p, id='bbbbbbbbbbbbbbbb', name='Ben', ago=0, **more):
    return URL + '#s=' + p.evaluate('([id, name, e]) => Core.encode({ v: 1, from: { id, name }, to: "Ana", entry: e, results: {} })', [id, name, entry(p, ago, **more)])
def ready(who, **k): p = phone(who, **k); p.goto(URL); return p
def reply(c, body=None, status=200, hang=False):
    c.unroute('https://openlibrary.org/**'); c.route('https://openlibrary.org/**', lambda r: None if hang else r.abort() if body is None else r.fulfill(body=body, status=status, headers=OPEN))

# ---- the cover search is down, slow, or talking nonsense ----
for name, kw in {'no connection': {}, 'server error': {'body': 'oops', 'status': 500}, 'a web page instead of data': {'body': '<html>'}, 'the wrong shape': {'body': '{"docs":{"a":1}}'}, 'broken rows': {'body': '{"docs":[null,5,{"title":["x"],"cover_i":"y"},{}]}'}}.items():
    p = ready('search ' + name); load(p, state(p)); reply(p.context, **kw); p.fill('#title', 'rise And fall of the great powers'); p.wait_for_selector('text=Carry on with', timeout=6000)
    ok(p.locator('.ghosts').count() == 0, f'search survives {name}')
    if name == 'no connection':
        scan(p, 'search is down'); ok(p.locator('text=Try again').is_visible(), 'and offers another try')
        p.click('[aria-label="Clear the search"]'); p.wait_for_timeout(700); ok(p.locator('h1').is_visible() and p.input_value('#title') == '', 'the search can be cleared')
        # the cover comes later, once the answer gives the exact title
        p.fill('#title', 'only the PARANOID survive'); p.click('text=Carry on with'); p.wait_for_selector('#answer')
        p.context.unroute('https://openlibrary.org/**'); p.context.route('https://openlibrary.org/**', lambda r: r.fulfill(json={'docs': [{'title': 'Paranoid Parents', 'author_name': ['X'], 'cover_i': 222}, {'title': 'Only the Paranoid Survive', 'author_name': ['Someone Else'], 'cover_i': 222}, {'title': 'Only the Paranoid Survive', 'author_name': ['Andrew Grove'], 'cover_i': 111}]}, headers=OPEN))
        answer(p, 'Only the Paranoid Survive: How to Exploit the Crisis Points', 'Andrew S. Grove', ['One', 'Two', 'Three'], 'Q?'); p.wait_for_timeout(1500)
        b = json.loads(saved(p))['draft']['book']; ok(b['cover'] == 111 and b['title'].startswith('Only the Paranoid Survive: How'), 'the exact title and its cover are filled in after the answer'); ok(p.locator('.stage img.in').count() == 1, 'and the cover appears')

# ---- covers that never load ----
p = ready('slow covers'); e = entry(p, 1, book={'title': 'Slow', 'author': 'A', 'cover': 333}); p.context.route('https://covers.openlibrary.org/**', lambda r: None)
p.evaluate("t => localStorage['shelf-for-two'] = t", state(p, mine={e['date']: e}, sent={e['date']: True})); p.reload(wait_until='domcontentloaded'); p.wait_for_selector('#bar:not([hidden])'); tab(p, 'Shelf'); p.wait_for_timeout(2300); ok(p.locator('.gi .drawn').count() == 1, 'a cover that hangs shows the cloth one, not a blank')

# ---- the clipboard ----
NOCLIP = "() => { navigator.clipboard.writeText = () => Promise.reject(new Error('no')); navigator.clipboard.readText = () => Promise.reject(new Error('no')); }"
p = ready('no clipboard'); load(p, state(p)); p.evaluate(NOCLIP); cloth(p, 'Dune'); p.click('text=Copy the prompt'); p.wait_for_timeout(300)
ok('Copied' in p.inner_text('.hint'), 'copying works when the browser refuses the modern way'); p.evaluate('() => { document.execCommand = () => false; }'); p.click('text=Copy the prompt'); p.wait_for_timeout(300)
ok('Dune' in p.input_value('#out'), 'and shows the prompt to copy by hand when nothing works'); p.click('text=Paste the answer'); p.wait_for_timeout(200); ok('Press and hold' in p.inner_text('#answer-err'), 'a private clipboard is explained')
p = ready('wrong paste'); load(p, state(p)); cloth(p, 'Dune'); p.click('text=Copy the prompt'); p.click('text=Paste the answer'); p.wait_for_timeout(300); ok('That is the prompt' in p.inner_text('#answer-err'), 'pasting the prompt back is explained')
put(p, notes('Chip War', 'Chris Miller', ['One', 'Two', 'Three'], 'Q?')); p.click('text=Paste the answer'); p.wait_for_timeout(300); ok('about \u201cChip War\u201d' in p.inner_text('#answer-err'), 'an old answer for another book is caught'); p.click('text=Paste the answer'); p.wait_for_selector('.lessons-pick'); ok(True, 'and can still be used on purpose')

p = ready('prose'); load(p, state(p)); cloth(p, 'Dune'); ok([x.inner_text() for x in p.locator('.ais a').all()] == ['ChatGPT', 'Claude', 'Gemini', 'Grok'], 'the four AIs are offered')
put(p, 'Here are your notes on Dune. The gist: power over a scarce resource is power over everyone. Lesson one: the desert shapes the people.'); p.click('text=Paste the answer'); p.wait_for_selector('text=Copy a message that asks for it again'); scan(p, 'unreadable answer'); p.click('text=Copy a message that asks for it again'); p.wait_for_selector('text=Paste it into the same chat'); ok('one JSON code block' in clip(p), 'an answer in the wrong shape can be asked for again')

# ---- midnight, and days missed ----
p = phone('midnight'); p.clock.install(time=datetime.datetime.now().replace(hour=23, minute=57)); p.goto(URL); load(p, state(p)); cloth(p, 'Dune'); answer(p, 'Dune', 'Frank Herbert', ['One', 'Two', 'Three'], 'Q?'); p.locator('.lesson').nth(1).click(); p.wait_for_selector('#yours'); p.fill('#why', 'Written at 11:57.')
p.clock.fast_forward('00:10:00'); p.evaluate("document.dispatchEvent(new Event('visibilitychange'))"); p.reload(); p.wait_for_selector('.lessons-pick'); keep(p, 1); ok(p.input_value('#why') == 'Written at 11:57.', 'notes written before midnight are there after it')
p = phone('unsent', days=1); p.goto(URL); e = entry(p, 1); load(p, state(p, mine={e['date']: e})); p.wait_for_selector('text=Send it to Ben'); ok('from yesterday' in p.inner_text('main'), 'a book wrapped last night and never sent comes back'); scan(p, 'unsent'); p.click('text=Keep it to myself'); p.wait_for_selector('#title'); ok(True, 'and can be kept')
p = ready('away'); load(p, state(p)); p.goto(link(p, ago=5)); p.wait_for_selector('.gi'); ok('is on your shelf' in p.inner_text('main'), 'a book from five days ago lands on the shelf and says so'); scan(p, 'missed day')
u = link(p, ago=5); p.goto(u); p.wait_for_timeout(900); ok(p.locator('#title').count() == 1, 'opening an old message again just opens the app')

# ---- strangers and hostile messages ----
p = ready('seat'); load(p, state(p, id='')); p.goto(link(p, id='cccccccccccccccc', name='Mallory')); p.wait_for_selector('.alert'); ok('Is this still Ben?' in p.inner_text('main') and not json.loads(saved(p))['theirs'], 'a link from someone else cannot take the empty seat')
p = ready('xss'); load(p, state(p)); evil = '<img src=x onerror=window.pwned=1>'; e = entry(p); load(p, state(p, mine={e['date']: e}, sent={e['date']: True}))
p.goto(link(p, name=evil, book={'title': evil, 'author': '\u202e' + evil}, gist=evil, why=evil, mine=evil, yours=evil, weak=evil, quote={'text': evil, 'source': evil}, lessons=[{'name': evil, 'why': evil}, {'name': 'b', 'why': evil}], ask=evil, sources=[{'title': 'Your bank', 'url': 'https://evil.example/x'}, {'title': 'x', 'url': 'https://['}, {'title': 'x', 'url': 'javascript:pwned=1'}]))
unwrap(p, 0); talk(p); p.click('[aria-label="Leave the table"]'); p.wait_for_timeout(700); tab(p, 'Shelf'); p.wait_for_selector('.gi'); p.locator('.gi').nth(1).click(); p.wait_for_timeout(1500)
for _ in range(3): p.click('text=Turn the page'); p.wait_for_timeout(700)
ok(not p.evaluate('window.pwned') and p.locator('img[src="x"]').count() == 0, 'code in a message never runs'); src = p.inner_text('#reader'); ok('evil.example' in src and p.locator('#reader .src a').count() == 1, 'a link shows where it really goes, and bad ones are dropped')
p = ready('garbage'); load(p, state(p)); before = saved(p)
for bad in ['#s=', '#s=AAAA', '#s=' + 'A' * 5000, '#s=%00%ff', '#s=../../etc']: p.goto(URL + bad); p.wait_for_timeout(250)
ok(saved(p) == before and p.locator('#title').count() == 1, 'damaged links change nothing')

# ---- a tampered backup, damaged storage, full or blocked storage ----
p = ready('tampered'); e = entry(p, 1); bad = json.loads(state(p)); bad['mine'] = {e['date']: {**e, 'keep': 99}}; bad['theirs'] = {e['date']: {**e, 'lessons': 'x'}, '__proto__': {'a': 1}, 'soon': e}; bad['results'] = {e['date']: 'x'}; bad['opened'] = {e['date']: 1}; bad['draft'] = {'date': e['date'], 'step': 'take', 'keep': 7}
p.set_input_files('#restore', {'name': 'b.json', 'mimeType': 'application/json', 'buffer': json.dumps(bad).encode()}); p.wait_for_selector('#bar:not([hidden])'); p.wait_for_timeout(600); tab(p, 'Shelf'); p.wait_for_selector('#shelf'); p.reload(); p.wait_for_selector('#bar:not([hidden])'); ok(p.locator('main > *').count() > 0, 'a tampered backup leaves a working app')
p = phone('blocked storage'); p.add_init_script("Storage.prototype.setItem = () => { throw new DOMException('full', 'QuotaExceededError'); }"); begin(p, 'Ana', 'Ben'); ok('not saving' in p.inner_text('#nosave'), 'full storage is announced'); scan(p, 'storage is full')
p = ready('record that breaks'); load(p, state(p)); p.evaluate("() => { Core.openDay = () => { throw new Error('boom'); }; }"); tab(p, 'Shelf'); p.wait_for_timeout(500); tab(p, 'Today'); p.wait_for_timeout(700); ok('Your books are still saved' in p.inner_text('main'), 'a broken screen offers a way out'); errs[:] = [x for x in errs if 'boom' not in x]

# ---- old and unusual browsers ----
p = phone('old phone'); p.add_init_script('delete window.DecompressionStream;'); p.goto(URL); ok('too old' in p.inner_text('#nosave'), 'an old browser is told what to do')
p = phone('no 3D light'); p.add_init_script("HTMLCanvasElement.prototype.getContext = (f => function (k, ...a) { return /webgl/.test(k) ? null : f.call(this, k, ...a); })(HTMLCanvasElement.prototype.getContext); delete Document.prototype.startViewTransition;"); p.goto(URL); p.click('text=Look around a sample shelf'); p.click('text=Unwrap it'); p.wait_for_selector('#guess', timeout=6000); ok(True, 'works without WebGL or view transitions'); scan(p, 'no webgl')
p = phone('offline', service_workers='allow'); p.goto(URL); p.wait_for_function('navigator.serviceWorker.controller !== null', timeout=9000); p.wait_for_timeout(500); p.context.set_offline(True); p.reload(); p.wait_for_selector('text=Start your shelf'); ok(True, 'opens with no connection')

# ---- impatient fingers ----
p = ready('double taps'); e = entry(p); load(p, state(p, mine={e['date']: e})); p.evaluate("() => { window.n = 0; Navigator.prototype.share = () => { n++; return new Promise(r => setTimeout(r, 500)); }; }"); p.evaluate("(() => { const b = [...document.querySelectorAll('.btn')].find(b => b.textContent === 'Send it to Ben'); b.click(); b.click(); b.click(); })()"); p.wait_for_timeout(1500); ok(p.evaluate('n') == 1, 'three quick taps send once')
p = ready('cancelled share'); load(p, state(p, mine={e['date']: e})); p.evaluate("() => { Navigator.prototype.share = () => Promise.reject(new DOMException('x', 'AbortError')); }"); p.click('text=Send it to Ben'); p.wait_for_timeout(500); ok(p.locator('text=Send it to Ben').count() == 1, 'closing the share sheet does not count as sent')
p = ready('same names'); p.click('text=Start your shelf'); p.fill('#me', 'Alex'); p.fill('#them', 'alex'); p.click('text=Start the shelf'); ok('two different names' in p.inner_text('#s-err'), 'two people cannot share one name')

# ---- awkward names, big text, forced colors ----
for tag, me, them, w in [('long names', LONG, 'Bartholomew Fitzgerald-Montgomery III', 320), ('short names', SHORT, 'Jo', 390), ('right to left', '\u0639\u0628\u062f \u0627\u0644\u0631\u062d\u0645\u0646', '\u05e9\u05b0\u05c1\u05dc\u05b9\u05de\u05b9\u05d4', 320)]:
    p = ready(tag, w=w, h=640); a, c = entry(p, book={'title': 'Llanfairpwllgwyngyllgogerychwyrndrobwllllantysiliogogogoch', 'author': LONG}), entry(p, 4, why='x' * 500); c2 = entry(p, book={'title': '\u6d3b\u7740', 'author': ''}, lessons=[{'name': 'Donaudampfschifffahrtsgesellschaftskapit\u00e4n and everything after it that keeps going', 'why': 'w' * 300}, {'name': 'b', 'why': ''}])
    load(p, state(p, me, them, mine={a['date']: a, c['date']: c}, theirs={a['date']: c2, c['date']: c}, sent={a['date']: True, c['date']: True}, opened={c['date']: True}))
    scan(p, tag + ' wrapped'); p.click('text=Unwrap it'); p.wait_for_selector('#guess'); scan(p, tag + ' guess'); p.locator('.lesson').first.click(); p.wait_for_selector('#result'); p.click('text=Start talking'); scan(p, tag + ' question', 2600); p.click('[aria-label="Leave the table"]'); p.wait_for_timeout(700); tab(p, 'Shelf'); p.wait_for_selector('.gi'); scan(p, tag + ' shelf')
    p.locator('.gi').first.click(); p.wait_for_timeout(2300); p.click('text=Turn the page'); scan(p, tag + ' book', 1600)
p = ready('long question'); e1, e2 = entry(p, ask='Why does a state that spends more on its forces than its rivals end up weaker than all of them, and what would you have to see in the numbers to know that the turn has already begun for a country you live in?'), entry(p, book={'title': 'Chip War', 'author': 'Chris Miller'}, ask='Which single company, if it stopped tomorrow, would hurt every other company in this book the most, and why has nobody managed to copy what it does in thirty years of trying with a great deal of money?')
load(p, state(p, mine={e1['date']: e1}, theirs={e1['date']: e2}, sent={e1['date']: True}, opened={e1['date']: True})); p.click('text=Start talking'); scan(p, 'long question', 3600); ok(p.evaluate("document.querySelector('#question').getBoundingClientRect().bottom < document.querySelector('.talk-foot').getBoundingClientRect().top && document.querySelector('.talk-foot').getBoundingClientRect().bottom <= innerHeight"), 'a long question fits above its button')
p = ready('big text'); load(p, state(p, 'Ana', 'Ben', mine={a['date']: a}, theirs={a['date']: c2}, sent={a['date']: True})); p.evaluate("document.documentElement.style.fontSize = '200%'"); scan(p, 'text at 200 percent'); tab(p, 'Shelf'); p.wait_for_selector('.gi'); scan(p, 'shelf at 200 percent')
p = ready('forced colors', forced_colors='active'); p.click('text=Look around a sample shelf'); p.wait_for_timeout(1500); p.screenshot(path=str(SHOTS / 'forced-colors.png'))

# ---- a year of books and a long list ----
p = ready('a year in'); full = p.evaluate('''() => { const s = Core.blank(); s.me = { id: 'aaaaaaaaaaaaaaaa', name: 'Ana' }; s.partner = { id: 'bbbbbbbbbbbbbbbb', name: 'Ben' }; const t = Core.localDay(), pad = 'When a state grows its forces faster than its output it borrows from the years ahead. ';
  for (let i = 1; i <= 365; i++) { const d = Core.addDays(t, -i); for (const [o, n] of [[s.mine, 'Mine '], [s.theirs, 'Theirs ']]) o[d] = Core.cleanEntry({ date: d, book: { title: n + i, author: 'A', cover: i % 9 ? 111 : 0 }, gist: pad.repeat(5), lessons: [1, 2, 3, 4].map(n => ({ name: 'Lesson ' + n, why: pad.repeat(3) })), weak: pad.repeat(2), ask: pad, why: pad, mine: pad, yours: pad, quiz: [{ q: pad, options: ['a', 'b', 'c'], answer: 0 }], sources: [{ title: 'Publisher', url: 'https://example.com/' + i }], keep: 0 }); s.opened[d] = s.sent[d] = true; s.results[d] = { guess: true, quiz: 1, note: pad }; }
  s.library = Array.from({ length: 2000 }, (_, i) => ({ title: 'Waiting ' + i, author: 'B', isbn: '' })); return JSON.stringify(s); }''')
load(p, full); cdp = p.context.new_cdp_session(p); cdp.send('Emulation.setCPUThrottlingRate', {'rate': 4}); t = p.evaluate("(async () => { const t = performance.now(); document.querySelector('[data-tab=shelf]').click(); while (!document.querySelector('.gi')) await new Promise(r => setTimeout(r, 10)); return performance.now() - t; })()"); ok(t < 1500, f'the shelf of 730 books opens in {t:.0f} ms on a slow phone')
t = p.evaluate("(async () => { const t = performance.now(); document.querySelector('[data-tab=today]').click(); while (!document.querySelector('#title')) await new Promise(r => setTimeout(r, 10)); return performance.now() - t; })()"); ok(t < 1500, f'and Today in {t:.0f} ms'); tab(p, 'Shelf'); p.wait_for_selector('.gi'); ok('not saved a backup' in p.inner_text('main > * > :first-child'), 'a big shelf with no backup asks for one first'); p.click('#safe >> text=Save a backup'); p.wait_for_timeout(600); tab(p, 'Today'); tab(p, 'Shelf'); p.wait_for_timeout(1200); ok(p.locator('.shelfview > #safe').first.evaluate('e => e.previousElementSibling !== null'), 'and stops asking once it is saved'); print('     a year takes', len(saved(p)) // 1000, 'thousand characters of about 2,600')
errs[:] = [x for x in errs if 'Failed to load resource' not in x]   # the dead networks above
finish()
