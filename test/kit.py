# Shared by two_phones.py and attacks.py: a local server, fake phones, sample answers, and the accessibility and contrast checks.
# Needs: pip install playwright pillow, npm install, and Chrome. Screenshots land in .shots/
import pathlib, json, re, sys, io, http.server, threading, functools, datetime
from playwright.sync_api import sync_playwright
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
SHOTS = ROOT / '.shots'; SHOTS.mkdir(exist_ok=True)

class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=str(ROOT)))
threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = f'http://127.0.0.1:{srv.server_port}/index.html'
AXE = (ROOT / 'node_modules/axe-core/axe.min.js').read_text()
OPEN = {'access-control-allow-origin': '*'}
EVIL = '<img src=x onerror=alert(1)>'
fails = []

def ok(good, what):
    print(('PASS ' if good else 'FAIL ') + what)
    if not good: fails.append(what)

def notes(title, author, lessons, ask):
    return 'Here are your notes:\n```json\n' + json.dumps({
        'title': title, 'author': author, 'gist': 'This is the central argument in three sentences. It says one clear thing. Then it says why that matters to you.',
        'lessons': [{'name': n, 'why': 'It works because small causes stack up, and it changes which option you pick when two look alike.'} for n in lessons],
        'weak': 'Most examples come from one company.', 'ask': ask, 'quote': {'text': '', 'source': ''},
        'quiz': [{'q': 'A rival cuts prices tenfold. What do you check first?', 'options': ['The force that changed', 'Your logo', 'The weather'], 'answer': 0}, {'q': 'Who notices first?', 'options': ['The board', 'People near customers', 'Nobody'], 'answer': 1}],
        'sources': [{'title': 'Publisher page', 'url': 'https://example.com/book'}]}) + '\n```'

# ---- contrast, measured from the pixels behind each line of text ----
TEXT = '''() => { const out = [], w = document.createTreeWalker(document.querySelector('dialog[open]') || document.body, NodeFilter.SHOW_TEXT);
  while (w.nextNode()) { const n = w.currentNode, e = n.parentElement; if (!n.data.trim() || e.closest('.tome,.cv,.fi,.sr,script,style,noscript,option,[hidden],[inert],:disabled')) continue;
    let a = 1; for (let x = e; x; x = x.parentElement) a *= +getComputedStyle(x).opacity; const c = getComputedStyle(e); if (a < .05 || !e.checkVisibility({ contentVisibilityAuto: true, visibilityProperty: true })) continue;
    const r = document.createRange(); r.selectNodeContents(n);
    for (const b of r.getClientRects()) { if (b.width < 4 || b.top < 0 || b.left < 0 || b.bottom > innerHeight || b.right > innerWidth) continue; const at = document.elementFromPoint(b.left + b.width / 2, b.top + b.height / 2); if (!at || !(e.contains(at) || at.contains(e))) continue;
      out.push([n.data.trim().slice(0, 40), b.left, b.top, b.right, b.bottom, c.color, a, parseFloat(c.fontSize), +c.fontWeight]); } }
  return out; }'''
HIDE = '*,*::before,*::after{color:transparent!important;-webkit-text-fill-color:transparent!important;text-decoration-color:transparent!important;transition:none!important}svg{visibility:hidden!important}'
lin = lambda v: v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4
lum = lambda c: .2126 * lin(c[0] / 255) + .7152 * lin(c[1] / 255) + .0722 * lin(c[2] / 255)
lowest = [21, '']

def contrast(p, name):
    text = p.evaluate(TEXT); tag = p.evaluate_handle('c => { const s = document.createElement("style"); s.textContent = c; document.head.append(s); return s; }', HIDE)
    im = Image.open(io.BytesIO(p.screenshot(scale='css'))).convert('RGB'); tag.evaluate('s => s.remove()')
    bad = []
    for t, x0, y0, x1, y1, color, alpha, size, weight in text:
        n = [float(v) for v in re.findall(r'[\d.]+', color)]; fg = n[:3]; a = (n[3] if len(n) > 3 else 1) * alpha
        px = sorted(im.crop((int(x0), int(y0), int(x1), int(y1))).get_flattened_data(), key=lum)
        if not px: continue
        bg = px[int(len(px) * .97)] if lum(fg) > .3 else px[int(len(px) * .03)]
        seen = [fg[i] * a + bg[i] * (1 - a) for i in range(3)]; hi, lo = sorted([lum(seen), lum(bg)], reverse=True); r = (hi + .05) / (lo + .05)
        if r < lowest[0]: lowest[:] = [r, f'{name}: {t}']
        if r < (3 if size >= 24 or size >= 18.66 and weight >= 700 else 4.5): bad.append(f'{t!r} {r:.2f}')
    ok(text and not bad, f'text contrast, {name} ({len(text)} lines) ' + '; '.join(bad[:4]))

# Text that ends past the edge of the screen, or past the edge of a box that hides it.
CUT = '''() => { const out = [], w = document.createTreeWalker(document.querySelector('dialog[open]') || document.body, NodeFilter.SHOW_TEXT);
  while (w.nextNode()) { const n = w.currentNode, e = n.parentElement; if (!n.data.trim() || e.closest('.tome,.cv,.flow,.track,.seg,.sr,.strip,script,style,noscript,textarea,[hidden],[inert]') || !e.checkVisibility()) continue;
    const r = document.createRange(); r.selectNodeContents(n); for (const b of r.getClientRects()) if (b.width && (b.right > innerWidth + 1 || b.left < -1)) { out.push(n.data.trim().slice(0, 40)); break; } }
  return out; }'''

def scan(p, name, wait=1500):
    p.wait_for_timeout(wait); p.screenshot(path=str(SHOTS / (re.sub(r'\W+', '-', name) + '.png')))
    r = p.evaluate("() => axe.run(document, { runOnly: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'] }).then(r => r.violations.map(v => v.id + ': ' + v.nodes.slice(0, 3).map(n => n.target.join(' ') + ' ' + (n.any[0]?.message || '')).join(' | ')))")
    ok(not r, f'accessibility scan, {name} ' + str(r or ''))
    cut = p.evaluate(CUT); ok(not cut and p.evaluate('document.documentElement.scrollWidth <= innerWidth'), f'nothing runs off the side, {name} ' + '; '.join(cut[:4]))
    contrast(p, name)

pw = sync_playwright().start()
chrome = pw.chromium.launch(channel='chrome', args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
errs = []

def phone(who, w=390, h=664, days=0, **k):
    c = chrome.new_context(viewport={'width': w, 'height': h}, device_scale_factor=2, has_touch=w < 600, permissions=['clipboard-read', 'clipboard-write'], timezone_id='Asia/Singapore', **{'service_workers': 'block', **k})
    def search(r):
        if 'editions.json' in r.request.url: return r.fulfill(json={'entries': [{'covers': [111, 222]}, {'covers': [-1]}, {}]}, headers=OPEN)
        r.fulfill(json={'docs': [{'key': '/works/OL1W', 'title': 'Only the Paranoid Survive', 'author_name': ['Andrew S. Grove'], 'cover_i': 111}, {'key': '/works/OL2W', 'title': EVIL, 'author_name': ['X'], 'cover_i': 404}] if 'aranoid' in r.request.url else []}, headers=OPEN)
    def cover(r):
        if '404' in r.request.url: return r.fulfill(status=404, headers=OPEN)
        r.fulfill(path=str(ROOT / 'sample' / ('walden.jpg' if '222' in r.request.url else 'frankenstein.jpg')), headers=OPEN)
    c.route('https://openlibrary.org/**', search); c.route('https://covers.openlibrary.org/**', cover)
    p = c.new_page(); p.set_default_timeout(9000)
    p.on('pageerror', lambda e: errs.append(f'{who}: {e}')); p.on('console', lambda m: errs.append(f'{who} console: {m.text}') if m.type == 'error' and '404' not in m.text else None)
    p.add_init_script('delete Navigator.prototype.share;'); p.add_init_script(AXE)
    if days: p.clock.install(time=datetime.datetime.now() + datetime.timedelta(days=days))
    return p

clip = lambda p: p.evaluate('navigator.clipboard.readText()')
put = lambda p, t: p.evaluate('t => navigator.clipboard.writeText(t)', t)
tab = lambda p, t: p.click(f'#tabs >> text={t}')
saved = lambda p: p.evaluate("localStorage['shelf-for-two']")
def load(p, state, url=URL): p.goto(url); p.evaluate("t => localStorage['shelf-for-two'] = t", state); p.reload(); p.wait_for_selector('#bar:not([hidden])')
def begin(p, me, them): p.goto(URL); p.click('text=Start your shelf'); p.fill('#me', me); p.fill('#them', them); p.click('text=Start the shelf'); p.wait_for_selector('#title')
def cloth(p, title): p.fill('#title', title); p.click('text=Carry on with'); p.wait_for_selector('#answer')
def answer(p, *n): put(p, notes(*n)); p.click('text=Paste the answer'); p.wait_for_selector('.lessons-pick')
def keep(p, i): p.locator('.lesson').nth(i).click(); p.wait_for_selector('#yours')
def wrap(p, them): p.click(f'text=Wrap it for {them}'); p.click(f'text=Send it to {them}'); p.wait_for_timeout(1200); return clip(p)
def unwrap(p, i): p.click('text=Unwrap it'); p.wait_for_selector('#guess'); p.locator('.lesson').nth(i).click(); p.wait_for_selector('#result')
def talk(p):
    p.click('text=Start talking'); p.wait_for_selector('#question'); out = [p.inner_text('#question')]
    while p.locator('text=Next question').count(): p.click('text=Next question'); p.wait_for_timeout(900); out.append(p.inner_text('#question'))
    return out

def finish():
    ok(not errs, 'no page errors ' + str(errs[:5])); chrome.close(); pw.stop()
    if lowest[1]: print(f'\nLowest text contrast {lowest[0]:.2f}, on {lowest[1]}')
    print(f'{len(fails)} failed'); sys.exit(bool(fails))
