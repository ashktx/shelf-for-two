# Runs the whole app as two separate phones, with accessibility scans and measured text contrast.
from kit import *

# ---- Ana picks, reads, wraps and sends ----
a = phone('ana'); a.goto(URL); scan(a, 'welcome')
a.click('text=Start your shelf'); scan(a, 'names'); a.click('text=Start the shelf'); ok('Both names' in a.inner_text('#s-err'), 'empty names are explained')
a.fill('#me', 'Ana'); a.fill('#them', 'Ben'); a.click('text=Start the shelf'); a.wait_for_selector('#title'); scan(a, 'pick')
tab(a, 'Shelf'); scan(a, 'empty shelf')
a.set_input_files('#books', {'name': 'g.csv', 'mimeType': 'text/csv', 'buffer': f'Title,Author,ISBN13,Exclusive Shelf\n"Dune (Dune, #1)",Frank Herbert,="9780441013593",to-read\n{EVIL},Donella Meadows,,to-read\nRange,David Epstein,,read\n'.encode()})
a.wait_for_selector('text=2 books waiting'); tab(a, 'Today'); a.wait_for_selector('.ri'); ok(a.locator('.ri').count() == 2, 'Goodreads list shows the two unread books'); scan(a, 'pick with a list')
a.fill('#title', 'only the paranoid survive'); a.wait_for_selector('.fi[aria-label]'); scan(a, 'found')
ok(a.locator('.fi').count() == 2 and a.locator('img[src="x"]').count() == 0, 'hostile title from search shows as text')
ok(a.locator('.fi .drawn').count() == 1, 'a missing cover falls back to cloth')
f = a.evaluate("(() => { const t = document.querySelector('.flow'), e = t.children[0].getBoundingClientRect(); return Math.abs(e.left + e.width / 2 - innerWidth / 2) < 3 && t.scrollWidth > t.clientWidth; })()"); ok(f, 'the first cover sits in the middle')
a.click('text=More covers'); a.wait_for_function("document.querySelector('.fi:nth-child(2)')?.getAttribute('aria-label').includes('cover 2 of 2')"); a.locator('.fi').nth(1).click(); a.wait_for_timeout(1000); a.click('text=Read this one'); a.wait_for_selector('#answer')
ok(json.loads(saved(a))['draft']['book']['cover'] == 222, 'another edition can be chosen'); scan(a, 'ask')
href = a.get_attribute('a.btn:has-text("ChatGPT")', 'href'); ok('Paranoid' in href and len(href) < 8000, f'AI link carries the prompt ({len(href)} characters)')
a.click('text=Copy the prompt'); ok('Never invent' in clip(a), 'the prompt copies')
put(a, 'Sorry, I could not do that today.'); a.click('text=Paste the answer'); a.wait_for_timeout(300); ok('no book notes' in a.inner_text('#answer-err'), 'a bad answer is explained')
answer(a, 'Only the Paranoid Survive', 'Andrew S. Grove', ['Watch for the tenfold force', 'Listen to the edge', 'Let chaos reign, then rein it in'], 'How do you tell a real shift from noise?'); scan(a, 'choose a lesson')
keep(a, 1); a.fill('#why', 'The people nearest customers knew first.'); a.fill('#mine', 'A Friday note from every tester.'); a.reload(); a.wait_for_selector('.lessons-pick')
ok(a.locator('.lesson').nth(1).get_attribute('aria-pressed') == 'true', 'the draft survives a reload'); keep(a, 1); ok(a.input_value('#mine') == 'A Friday note from every tester.', 'so do the answers')
a.fill('#yours', 'Ask three customers before the next build.'); scan(a, 'write'); a.click('text=Wrap it for Ben'); scan(a, 'wrapped')
a.click('text=Send it to Ben'); a.wait_for_timeout(1200); msg = clip(a); ok('#s=' in msg and 'Paranoid' not in msg, f'the message hides the title ({len(msg)} characters)'); scan(a, 'waiting'); link = re.search(r'http\S+', msg)[0]

# ---- Ben opens the link on another phone ----
b = phone('ben'); b.goto(link); b.wait_for_timeout(500); ok('#s=' not in b.url, 'the message leaves the address bar'); scan(b, 'invite')
b.click('text=Begin'); ok(b.input_value('#me') == 'Ben' and b.input_value('#them') == 'Ana', 'names arrive filled in'); b.click('text=Start, and see the book'); b.wait_for_selector('#title')
ok('Paranoid' not in b.inner_text('body') and 'Paranoid' not in b.inner_html('main'), 'a wrapped book does not reveal its title'); scan(b, 'partner pick')
cloth(b, 'Ways of Seeing'); answer(b, 'Ways of Seeing', 'John Berger', ['Seeing comes before words', 'Copies change the original', 'Ads sell envy'], 'What did a copy ever ruin for you?'); keep(b, 2); b.fill('#yours', 'Notice one ad a day and name the envy.')
b.click('text=Wrap it for Ana'); b.wait_for_timeout(1200); ok(b.locator('text=Unwrap it').count() == 0, 'you must send before you unwrap'); b.click('text=Send it to Ana'); b.wait_for_selector('text=Unwrap it'); back = clip(b); scan(b, 'arrived')
band = b.locator('.band').bounding_box(); y = band['y'] + band['height'] / 2; x0 = band['x'] + 40
b.mouse.move(x0, y); b.mouse.down(); b.mouse.move(x0 + 30, y, steps=3); b.mouse.move(x0 + 60, y, steps=3); b.wait_for_timeout(200); b.mouse.up(); b.wait_for_timeout(900); ok(b.locator('#guess').count() == 0, 'a short tug lets the band slide back')
b.mouse.move(x0, y); b.mouse.down(); b.mouse.move(x0 + 210, y, steps=12); b.mouse.up(); b.wait_for_selector('#guess'); ok(True, 'pulling the band unwraps the book'); scan(b, 'guess')
b.locator('.lesson').nth(1).click(); b.wait_for_selector('#result'); ok('You know Ana well' in b.inner_text('#result'), 'a right guess'); scan(b, 'right')
b.click('text=Start talking'); scan(b, 'question', 2500); b.click('[aria-label^="Lay it flat"]'); scan(b, 'laid flat', 2500); b.click('[aria-label^="Lay it flat"]'); b.click('[aria-label="Leave the table"]'); b.wait_for_timeout(800)
qb = talk(b); b.click('text=Finish'); b.wait_for_selector('#note'); b.fill('#note', 'Start with who sees it first.'); scan(b, 'landed'); b.click('text=Put them on the shelf'); b.wait_for_selector('#shelf'); ok(b.locator('.gi').count() == 2, 'both books are on the shelf')

# ---- Ana pastes Ben's message ----
put(a, back); a.click('text=Paste Ben'); a.wait_for_selector('text=Unwrap it'); unwrap(a, 0); r = a.inner_text('#result'); ok('Ben surprised you' in r and 'You guessed' in r, 'a wrong guess says what they kept'); scan(a, 'wrong')
qa = talk(a); ok(qa == qb and len(qa) == 3, 'both phones ask the same three questions'); a.click('[aria-label="Leave the table"]'); scan(a, 'rest')
tab(a, 'Shelf'); a.wait_for_selector('.gi'); scan(a, 'shelf')
a.locator('.gi').first.click(); scan(a, 'open book', 2600); a.click('text=Turn the page'); a.wait_for_timeout(300); a.screenshot(path=str(SHOTS / 'turning.png')); ok(a.locator('.strip').count() > 8, 'the page bends as it turns'); a.wait_for_timeout(1500); ok(a.locator('.strip').count() == 0, 'and lies flat after')
a.click('text=Turn the page'); scan(a, 'third page', 2000); ok(len(set(a.evaluate("[...document.querySelectorAll('.pager .btn')].map(b => b.getBoundingClientRect().top)"))) == 1, 'reader buttons fit on one row'); ok(not re.search(r'^0$', a.inner_text('#reader'), re.M), 'no stray zero in the book')
a.keyboard.press('Escape'); a.wait_for_timeout(1500); ok(not a.evaluate("document.querySelector('#reader').open"), 'Escape puts the book back'); ok(a.evaluate("document.activeElement.className") == 'gi', 'focus returns to the book')
with a.expect_download() as d: a.click('button:has-text("Save a backup")')
d.value.save_as(str(SHOTS / 'backup.json')); n = phone('new'); n.goto(URL); n.set_input_files('#restore', str(SHOTS / 'backup.json')); n.wait_for_selector('#bar:not([hidden])'); tab(n, 'Shelf'); n.wait_for_selector('.gi'); ok(n.locator('.gi').count() == 2, 'a backup restores on a new phone')
n.set_input_files('#restore', {'name': 'x.json', 'mimeType': 'application/json', 'buffer': b'{"no":1}'}); n.wait_for_timeout(300); ok('not a Shelf for Two backup' in n.inner_text('main') and n.locator('.gi').count() == 2, 'a wrong file changes nothing')

# ---- a sender this shelf has not seen ----
s = phone('sam'); begin(s, 'Sam', 'Ana')
fake = s.evaluate("async () => { const st = JSON.parse(localStorage['shelf-for-two']); const e = Core.cleanEntry({ date: Core.localDay(), book: { title: 'Sneaky' }, lessons: [{ name: 'a' }, { name: 'b' }], keep: 0 }); return '#s=' + await Core.encode({ v: 1, from: st.me, to: 'Ana', entry: e, results: {} }); }")
a.click('#tabs >> text=Shelf'); a.wait_for_selector('.gi'); a.wait_for_timeout(700); a.evaluate('scrollTo(0, 400)'); a.goto(URL + fake); a.wait_for_selector('.alert'); ok('Is this still Ben?' in a.inner_text('main'), 'an unknown sender waits for a yes'); a.wait_for_timeout(900); ok(a.locator('.alert').bounding_box()['y'] >= 0, 'and the question is in view'); scan(a, 'unknown sender'); a.click('text=No, ignore it'); a.wait_for_timeout(900); ok(a.locator('.alert').count() == 0, 'and can be ignored')

# ---- later days ----
st = saved(a); t = phone('ana, next day', days=1); load(t, st); t.wait_for_selector('.answer'); scan(t, 'recall quiz')
t.locator('.answer').nth(0).click(); t.click('#qnext'); t.locator('.answer').nth(1).click(); t.click('#qnext'); ok('2 of 2' in t.inner_text('.extra'), 'the recall quiz scores')
l = phone('ana, day nine', days=9); load(l, saved(t)); l.wait_for_selector('.memory'); ok('9 days ago' in l.inner_text('.memory'), 'a past book comes back')
l.click('.memory .tome'); l.wait_for_timeout(2500); ok(l.evaluate("document.querySelector('#reader').open"), 'and opens from there')

# ---- the same book ----
x = phone('x'); begin(x, 'Ana', 'Ben'); x.click('text=The same book'); cloth(x, 'Meditations'); answer(x, 'Meditations', 'Marcus Aurelius', ['One', 'Two', 'Three'], 'Q?'); keep(x, 0); ok('push back' in x.inner_text('main'), 'the same book asks different things'); m = wrap(x, 'Ben')
y = phone('y'); y.goto(re.search(r'http\S+', m)[0]); y.click('text=Begin'); y.click('text=Start, and see the book'); y.wait_for_selector('text=Read it too'); scan(y, 'same book'); y.click('text=Read it too'); y.wait_for_selector('.lessons-pick'); keep(y, 2); wrap(y, 'Ana'); unwrap(y, 0)
ok('the other missed' in ' '.join(talk(y)), 'the talk is about what each of you saw'); y.click('[aria-label="Leave the table"]'); y.wait_for_timeout(700); tab(y, 'Shelf'); y.wait_for_selector('.gi'); ok(y.locator('.gi').count() == 1, 'a book you both read stands once')
k = phone('k'); k.goto(link); k.click('text=Begin'); k.click('text=Start, and see the book'); k.click('text=Skip this one'); k.wait_for_timeout(800); tab(k, 'Shelf'); k.wait_for_selector('.gi'); ok(k.locator('.gi').count() == 1, 'skipping a day still shelves their book')

# ---- a full shelf with long and foreign titles, on other screens ----
full = a.evaluate('''() => { const st = JSON.parse(localStorage['shelf-for-two']), base = Object.values(st.theirs)[0];
  const T = [['Ways of Seeing', 'John Berger'], ['Donaudampfschifffahrtsgesellschaftskapitän', 'A Very Long Author Name That Keeps Going'], ['Cows, Pigs, Wars and Witches: The Riddles of Culture and Everything Else Besides', 'Marvin Harris'], ['活着', '余华'], ['كليلة ودمنة', 'ابن المقفع'], ['Range', '']];
  T.forEach(([title, author], i) => { const d = Core.addDays(Core.localDay(), -4 - i), e = { ...base, date: d, book: { title, author, cover: i % 3 == 1 ? 111 : 0 } }; if (i % 3 != 2) st.mine[d] = e; if (i % 3) st.theirs[d] = e; st.opened[d] = true; }); return JSON.stringify(st); }''')
w = phone('desktop', 1280, 720); load(w, full); scan(w, 'desktop today'); ok(w.evaluate('scrollY') == 0, 'the page starts at the top'); tab(w, 'Shelf'); w.wait_for_selector('.gi'); scan(w, 'desktop shelf'); w.locator('.gi').nth(3).click(); scan(w, 'desktop book', 2600); w.keyboard.press('ArrowRight')
far = w.evaluate('''() => new Promise(done => { let m = 0, end = performance.now() + 1800; const t = () => { for (const l of document.querySelectorAll('.leaf')) m = Math.max(m, -parseFloat(l.style.transform.split('rotateY(')[1])); performance.now() < end ? requestAnimationFrame(t) : done(m); }; t(); })'''); ok(far == 180, f'a turned page lies on the one below, never through it ({far})')
ok(w.evaluate("document.activeElement.closest('#reader') !== null"), 'focus stays in the open book')
z = phone('small', 320, 568); load(z, full); scan(z, '320 today'); tab(z, 'Shelf'); z.wait_for_selector('.gi'); scan(z, '320 shelf'); z.locator('.gi').nth(4).click(); scan(z, '320 book', 2600)
# The book that comes back changes with the date, and so does the light behind the text. Check a full round, not only today's.
for n in range(1, 8): z = phone(f'small, {n} days on', 320, 568, days=n); load(z, full); tab(z, 'Shelf'); z.wait_for_selector('.memory'); z.wait_for_timeout(1500); contrast(z, f'320 shelf, {n} days on'); z.close()
q = phone('calm', reduced_motion='reduce'); load(q, full); tab(q, 'Shelf'); q.locator('.gi').nth(1).click(); q.wait_for_timeout(300); q.screenshot(path=str(SHOTS / 'calm.png')); ok(q.evaluate("document.getAnimations().length") == 0, 'reduced motion plays no animation'); q.keyboard.press('Escape'); q.wait_for_timeout(80); ok(not q.evaluate("document.querySelector('#reader').open"), 'and the book still opens and closes')
f = phone('file'); f.goto((ROOT / 'index.html').as_uri()); f.click('text=Start your shelf'); f.fill('#me', 'A'); f.fill('#them', 'B'); f.click('text=Start the shelf'); f.wait_for_selector('#title'); f.reload(); f.wait_for_selector('#title'); ok(True, 'runs and saves by double-clicking the file')
v = phone('sample'); v.goto(URL); v.click('text=Look around a sample shelf'); v.wait_for_selector('text=Unwrap it'); tab(v, 'Shelf'); v.wait_for_selector('.gi'); v.wait_for_timeout(900); ok(v.locator('.gi').count() == 8 and v.evaluate("[...document.querySelectorAll('.gi img')].every(i => i.naturalWidth)"), 'the sample shelf has eight books with covers'); v.click('text=Start your own'); v.wait_for_selector('text=Start your shelf'); ok(not v.evaluate("localStorage['shelf-for-two']"), 'the sample leaves nothing behind')
finish()
