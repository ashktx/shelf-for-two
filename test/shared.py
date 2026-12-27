# The shared shelf on several phones, against the real mailbox code running in Cloudflare's local simulator.
import atexit, time, kit, subprocess, shutil, tempfile, threading, http.server, functools
from kit import *

box = subprocess.Popen(['node', str(ROOT / 'test/mailbox.mjs')], stdout=subprocess.PIPE, text=True); MAIL = box.stdout.readline().strip(); atexit.register(box.kill)
site = pathlib.Path(tempfile.mkdtemp()); (site / 'tools').mkdir()
for f in ['sw.js', 'icon.png', 'manifest.webmanifest']: shutil.copy(ROOT / f, site)
for f in ['fonts', 'sample']: shutil.copytree(ROOT / f, site / f)
shutil.copy(ROOT / 'tools/seal.mjs', site / 'tools'); page = (ROOT / 'index.html').read_text(); (site / 'index.html').write_text(re.sub(r"const SYNC = '[^']*'", f"const SYNC = '{MAIL}'", page, count=1)); subprocess.run(['node', str(site / 'tools/seal.mjs')], check=True)
web = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=str(site))); threading.Thread(target=web.serve_forever, daemon=True).start()
kit.URL = URL = f'http://localhost:{web.server_port}/index.html'

def until(p, js, wait=9):  # wait_for_function needs eval, which the page forbids
    t = time.time()
    while not p.evaluate(js):
        if time.time() - t > wait: raise TimeoutError(js + ' | ' + p.inner_text('body')[:300])
        p.wait_for_timeout(100)
state = lambda p: json.loads(saved(p) or '{}')
def key(p, creds=()):
    c = p.context.new_cdp_session(p); c.send('WebAuthn.enable'); i = c.send('WebAuthn.addVirtualAuthenticator', {'options': {'protocol': 'ctap2', 'transport': 'internal', 'hasResidentKey': True, 'hasUserVerification': True, 'isUserVerified': True, 'automaticPresenceSimulation': True}})['authenticatorId']
    for x in creds: c.send('WebAuthn.addCredential', {'authenticatorId': i, 'credential': x})
    return lambda: c.send('WebAuthn.getCredentials', {'authenticatorId': i})['credentials']
def start(who, me, them): p = phone(who); p.goto(URL); p.click('text=Start your shelf'); p.fill('#me', me); p.fill('#them', them); p.click('text=Start the shelf'); p.wait_for_selector(f'h1:has-text("Invite {them}")'); return p
def invite(p, them): p.click(f'text=Send {them} the link'); p.wait_for_selector('h1:has-text("Save your login"), #title'); return re.search(r'http\S+#join=\S+', clip(p))[0]
def nudge(p): p.evaluate("document.dispatchEvent(new Event('visibilitychange'))"); p.wait_for_timeout(700)
def write(p, title, lesson, them, yours='Try it on Monday.'): cloth(p, title); answer(p, title, 'An Author', ['First idea', 'Second idea', 'Third idea'], f'What would {title} change here?'); keep(p, lesson); p.fill('#yours', yours); p.click(f'text=Wrap it for {them}'); p.click(f'text=Send it to {them}'); p.wait_for_timeout(1500)

# ---- Ana starts and invites ----
a = phone('ana'); keysA = key(a); a.goto(URL); scan(a, 'shared welcome'); ok(a.locator('text=Sign in').count() == 1, 'the welcome offers sign in')
a.click('text=Start your shelf'); a.fill('#me', 'Ana'); a.fill('#them', 'Ben'); a.click('text=Start the shelf'); a.wait_for_selector('h1:has-text("Invite Ben")'); scan(a, 'invite step')
link = invite(a, 'Ben'); ok(len(link.split('#join=')[1]) == 43, 'the invite is one link'); scan(a, 'login step')
a.click('text=Save my login'); a.wait_for_selector('#title'); ok(state(a)['sync']['login'] and len(keysA()) == 1, 'the login is saved'); scan(a, 'pick, not joined')
tab(a, 'Shelf'); a.wait_for_selector('#share'); scan(a, 'shelf, not joined'); ok('Ben has not joined yet' in a.inner_text('#share'), 'the shelf says Ben has not joined'); tab(a, 'Today')
write(a, 'Ways of Seeing', 1, 'Ben'); ok('Waiting for Ben' in a.inner_text('main') and '#s=' not in clip(a), 'sending needs no message'); scan(a, 'waiting, not joined')

# ---- Ben taps the link ----
b = phone('ben'); keysB = key(b); b.goto(link); b.wait_for_selector('text=Ana invited you'); ok('#' not in b.url, 'the key leaves the address bar'); ok(b.input_value('#j-me') == 'Ben', 'his name is filled in'); scan(b, 'invited')
b.fill('#j-me', 'ana'); b.click('text=Join the shelf'); ok('two different names' in b.inner_text('#j-err'), 'the same name twice is caught'); b.fill('#j-me', 'Ben'); b.click('text=Join the shelf'); b.wait_for_selector('h1:has-text("Save your login")'); b.click('text=Save my login'); b.wait_for_selector('#title')
ok('Ways of Seeing' not in b.inner_text('body') and 'Ways of Seeing' not in b.inner_html('main'), 'the wrapped book keeps its title'); ok('Got a message' not in b.inner_text('main'), 'no message box when sharing'); scan(b, 'pick, joined')
tab(b, 'Shelf'); b.wait_for_selector('#share'); ok('Shared with Ana' in b.inner_text('#share') and 'Ana has a book wrapped for you' in b.inner_text('main'), 'his shelf says a book waits'); scan(b, 'shelf, joined'); tab(b, 'Today')
nudge(a); until(a, "document.querySelector('main').innerText.includes('on the shared shelf')"); ok(True, 'Ana sees that Ben joined'); scan(a, 'waiting, joined')

# ---- the day crosses by itself ----
write(b, 'Range', 0, 'Ana'); b.wait_for_selector('text=Unwrap it'); scan(b, 'arrived by itself'); nudge(a); a.wait_for_selector('text=Unwrap it'); ok(True, 'both books are there, with no message sent')
unwrap(b, 1); unwrap(a, 1); qa, qb = talk(a), talk(b); ok(qa == qb and len(qa) == 3, 'both phones ask the same questions')
b.click('text=Finish'); b.wait_for_selector('#note'); ok('sees this line too' in b.inner_text('main'), 'the note says it is shared'); b.fill('#note', 'Look twice.'); b.click('text=Put them on the shelf'); b.wait_for_selector('#shelf'); ok(b.locator('.gi').count() == 2, 'both books on his shelf')
b.wait_for_timeout(1500); a.click('text=Finish'); a.wait_for_selector('#note'); a.click('text=Put them on the shelf'); a.wait_for_selector('#shelf'); nudge(a); d = a.evaluate('Core.localDay()'); ok(state(a)['partnerResults'][d].get('note') == 'Look twice.', 'his line reaches Ana'); ok(a.locator('.gi').count() == 2, 'both books on hers'); scan(a, 'shelf, shared')

# ---- what the mailbox holds ----
def ask(token, **k): return a.context.request.post(MAIL, data=json.dumps({'token': token, 'since': 0, **k}))
secret = link.split('#join=')[1]; token = a.evaluate('async x => (await Core.unlock(x)).token', secret); raw = ask(token).text()
ok(not any(w in raw for w in ['Ana', 'Ben', 'Seeing', 'Range', 'Look twice', d]) and len(json.loads(raw)['items']) == 4, 'the mailbox holds four locked records and no words'); ok(json.loads(ask('A' * 43).text())['items'] == [], 'another key finds nothing')

# ---- a new phone ----
n = phone('ben, new phone'); key(n, keysB()); n.goto(URL); n.click('text=Sign in'); until(n, "!!localStorage['shelf-for-two']"); n.wait_for_timeout(1500); tab(n, 'Shelf'); n.wait_for_selector('.gi'); ok(n.locator('.gi').count() == 2 and state(n)['me'] == state(b)['me'], 'signing in brings Ben his whole shelf')
c = phone('third phone'); c.goto(link); c.wait_for_selector('text=Who are you?'); scan(c, 'who are you'); c.click('main button:has-text("Ana")'); c.wait_for_timeout(1500); ok(state(c)['me'] == state(a)['me'] and len(state(c)['mine']) == 1, 'the private link opens the shelf too'); c.close()
z = phone('no login here'); key(z); z.goto(URL); z.click('text=Sign in'); until(z, "document.querySelector('#in-err').textContent !== ''", 130); ok('open your private link' in z.inner_text('#in-err'), 'no saved login is explained'); scan(z, 'sign in failed'); z.close()

# ---- offline, then back ----
b.wait_for_timeout(1000); b.evaluate("() => { const x = JSON.parse(localStorage['shelf-for-two']), d = Core.addDays(Core.localDay(), -1); x.mine[d] = { ...Object.values(x.mine)[0], date: d, book: { title: 'Late Book', author: 'L', cover: 0 } }; x.sent[d] = true; localStorage['shelf-for-two'] = JSON.stringify(x); location.reload(); }")
b.wait_for_timeout(2500); nudge(a); ok('Late Book' in json.dumps(state(a)['theirs']), 'a book from another day crosses too')
box_down = lambda p, on: p.context.route(MAIL + '**', lambda r: r.abort()) if on else p.context.unroute(MAIL + '**')
box_down(a, True); tab(a, 'Today'); nudge(a); tab(a, 'Shelf'); a.wait_for_selector('#share'); ok('offline' in a.inner_text('#share'), 'a dead mailbox is said plainly'); scan(a, 'shelf, mailbox down'); box_down(a, False); errs[:] = [e for e in errs if 'Failed to load resource' not in e]

# ---- a stranger opens the link after both joined, and both invite each other ----
x, y = start('xi', 'Xi', 'Yu'), start('yu', 'Yu', 'Xi'); lx, ly = invite(x, 'Yu'), invite(y, 'Xi'); y.wait_for_timeout(800); y.goto(lx); y.wait_for_selector('text=Xi invited you'); ok(y.locator('#j-me').count() == 0, 'someone with a shelf is not asked for a name'); y.click('text=Join the shelf'); y.wait_for_timeout(1500)
nudge(x); ok(state(x)['sync']['mate'] == state(y)['me']['id'], 'two invites end on one shelf'); x.goto(ly); until(x, "/already shares|no shelf|stopped/.test(document.body.innerText)"); ok(state(x)['sync']['mate'] == state(y)['me']['id'], 'and the other link changes nothing')
y.goto(link); until(y, "document.body.innerText.includes('already shares')"); ok(state(y)['sync']['secret'] == lx.split('#join=')[1], 'a shared phone does not jump to another shelf')
bad = phone('bad link'); bad.goto(URL + '#join=' + 'B' * 43); until(bad, "document.body.innerText.includes('no shelf behind this link')"); ok(True, 'a wrong link is explained'); scan(bad, 'wrong link'); bad.close()

# ---- a link made to look like this phone already belongs on a stranger's shelf ----
v = phone('vic'); v.goto(URL); v.click('text=Start your shelf'); v.fill('#me', 'Vic'); v.fill('#them', 'Wen'); v.click('text=Start the shelf'); v.click('text=Later'); v.wait_for_selector('#title'); trap = v.evaluate('() => Core.newSync().secret')
v.evaluate('''async ([mail, secret, id]) => { const k = await Core.unlock(secret), put = []; for (const x of [{ who: id, day: 'me', name: 'Vic', them: 'Mal' }, { who: 'm'.repeat(16), day: 'me', name: 'Mal', them: 'Vic' }]) { const i = await Core.itemId(k, x); put.push([i, await Core.seal(k, i, x)]); } await fetch(mail, { method: 'POST', body: JSON.stringify({ token: k.token, since: 0, put }) }); }''', [MAIL, trap, state(v)['me']['id']])
v.goto(URL + '#join=' + trap); v.wait_for_selector('text=Who are you?'); ok(state(v)['sync'] is None, 'a link never joins a shelf without asking'); v.click('text=Not now'); ok(state(v)['sync'] is None and state(v)['partner']['name'] == 'Wen', 'and saying no changes nothing'); v.close()

# ---- the mailbox lost everything ----
f = phone('fay'); f.goto(URL); load(f, json.dumps({**state(a), 'sync': {'secret': f.evaluate('Core.newSync().secret'), 'rev': 999, 'mate': '', 'login': False, 'seen': a.evaluate("() => { const s = Core.cleanState(JSON.parse(localStorage['shelf-for-two'])); s.sync.seen = {}; return Object.fromEntries(Core.outbox(s).map(o => [o.x.day, o.sig])); }")}}), URL); f.wait_for_timeout(2000)
left = json.loads(ask(f.evaluate("async () => (await Core.unlock(JSON.parse(localStorage['shelf-for-two']).sync.secret)).token")).text()); ok(len(left['items']) == 2 and state(f)['sync']['rev'] == left['rev'], 'an emptied mailbox is filled again from the phone'); f.close()

# ---- the owner opens the link on a second device before the partner joins ----
o = start('olu', 'Olu', 'Pam'); lo = invite(o, 'Pam'); o.wait_for_timeout(800); o2 = phone('olu laptop', w=1280, h=800); o2.goto(lo); o2.click('text=I am Olu'); o2.wait_for_timeout(1000); ok(state(o2)['me'] == state(o)['me'], 'the owner can open their own link'); o2.close()
o.click('text=Later'); box_down(o, True); write(o, 'Offline Book', 0, 'Pam'); ok('Waiting for Pam' in o.inner_text('main'), 'a book can be finished with the mailbox down'); box_down(o, False); nudge(o); o.wait_for_timeout(800)
ok(len(json.loads(ask(o.evaluate("async () => (await Core.unlock(JSON.parse(localStorage['shelf-for-two']).sync.secret)).token")).text())['items']) == 2, 'and it crosses once the mailbox is back'); errs[:] = [e for e in errs if 'Failed to load resource' not in e]

# ---- a mailbox that misbehaves ----
def lie(body): return lambda r: (calls.append(1), r.fulfill(body=body, content_type='application/json', headers=OPEN))
h = phone('hal'); load(h, saved(o), URL); h.wait_for_timeout(1000); was = {k: v for k, v in state(h).items() if k != 'sync'}; calls = []
for name, body in [('a web page', '<html>'), ('null', 'null'), ('a word for a number', '{"rev":"9","items":[]}'), ('junk records', json.dumps({'rev': 9, 'more': False, 'items': [None, 5, ['x'], [{}, {}], ['a', 'b'], ['__proto__', 'AAAA']]})), ('pages without end', '{"rev":9,"more":true,"items":[]}')]:
    calls.clear(); h.context.route(MAIL + '**', lie(body)); nudge(h); h.wait_for_timeout(900); ok({k: v for k, v in state(h).items() if k != 'sync'} == was and 0 < len(calls) < 200, f'a mailbox that answers with {name} changes nothing'); h.context.unroute(MAIL + '**')
h.close()

# ---- the smallest phone, with long names ----
LONG = 'Maximiliana-Bartholomew Oyelaran-Featherst'[:40]; w = phone('small', w=320, h=568); w.goto(URL); w.click('text=Start your shelf'); w.fill('#me', 'Jo'); w.fill('#them', LONG); w.click('text=Start the shelf'); w.wait_for_selector('h1:has-text("Invite")'); scan(w, '320 invite step')
lw = invite(w, LONG); scan(w, '320 login step'); w.click('text=Later'); tab(w, 'Shelf'); w.wait_for_selector('#share'); scan(w, '320 shelf not joined'); w2 = phone('small partner', w=320, h=568); w2.goto(lw); w2.wait_for_selector('text=Jo invited you'); scan(w2, '320 invited'); w2.click('text=Join the shelf'); w2.wait_for_timeout(1200)
w3 = phone('small third', w=320, h=568); w3.goto(lw); w3.wait_for_selector('text=Who are you?'); scan(w3, '320 who are you'); w3.close(); nudge(w); w.wait_for_selector('#share:has-text("Shared with")'); w.evaluate("document.querySelector('#share').scrollIntoView()"); scan(w, '320 shelf joined')

# ---- stopping ----
tab(a, 'Shelf'); a.click('#share >> text=Stop sharing'); a.wait_for_selector('text=The shared copy is deleted'); scan(a, 'stop sharing'); a.locator('#sh-err button', has_text='Stop sharing').click(); a.wait_for_selector('#share:has-text("only on this phone")'); ok(state(a)['sync'] is None and len(state(a)['mine']) == 1, 'Ana stops sharing and keeps her books')
ok(ask(token).status == 410, 'the shared copy is gone'); tab(b, 'Today'); nudge(b); until(b, "document.body.innerText.includes('Sharing with Ana has stopped')"); ok(state(b)['sync'] is None and len(state(b)['theirs']) == 1, 'Ben is told, and keeps his books too'); scan(b, 'sharing stopped')
errs[:] = [e for e in errs if '410' not in e]; finish()
