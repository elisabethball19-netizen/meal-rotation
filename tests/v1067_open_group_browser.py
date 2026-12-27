"""S328: opening or closing a group, In rotation or Paused on the Recipes page never goes by way of the top. About 500 recipes, real taps, both app files.
Every drawn frame is recorded: the first one has the tapped header where it was, and an opening then only slides toward the group's pinned header.
Run: python3 tests/v1067_open_group_browser.py"""
import json
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT = Path(__file__).resolve().parents[1]
CHROME = next((p for p in ('/opt/pw-browsers/chromium', '/usr/bin/chromium') if Path(p).is_file()), None)
SEED = '''()=>{const gs=cats.filter(c=>groupHasStatuses(c));for(let i=0;i<480;i++)meals.push({id:id++,name:'Meal '+i+(i%3?'':' with a very long name that wraps over two lines'),cat:gs[i%gs.length],rotation:i%4<2,prep:10,cook:20,total:30,url:'',ingredients:['1 egg'],instructions:['Mix']});
 for(let k=0;k<14;k++){cats.push('Extra '+k);meals.push({id:id++,name:'E'+k,cat:'Extra '+k,rotation:true,prep:'',cook:'',total:'',url:'',ingredients:['1 egg'],instructions:['Mix']})}persist()}'''


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

    def do_GET(self):  # the test app keeps its code private, so its copy gets one way in
        if not self.path.startswith('/meal-rotation-test.html'): return super().do_GET()
        a = 'function validateBackupCore(d){'; src = (ROOT / 'meal-rotation-test.html').read_text(); assert src.count(a) == 1
        body = src.replace(a, 'window.inApp=(src,arg)=>{const r=eval(src);return typeof r==="function"?r(arg):r};' + a).encode()
        self.send_response(200); self.send_header('Content-Type', 'text/html; charset=utf-8'); self.send_header('Content-Length', str(len(body))); self.end_headers(); self.wfile.write(body)


def run(b, base, name):
    test = name != 'index.html'; errors, bad = [], []
    c = b.new_context(viewport={'width': 360, 'height': 740}, is_mobile=True, has_touch=True, service_workers='block', timezone_id='America/Boise')
    p = c.new_page(); p.set_default_timeout(5000); p.on('pageerror', lambda e: errors.append(str(e))); wait = p.wait_for_timeout
    if test: c.add_init_script("for(const [k,v] of Object.entries(%s))if(localStorage.getItem('mealRotationTestSandboxV1:'+k)===null)localStorage.setItem('mealRotationTestSandboxV1:'+k,v)" % json.dumps(run.sample))
    p.goto(base + name); wait(900); ev = (lambda code, arg=None: p.evaluate('([s,a])=>inApp(s,a)', [code, arg])) if test else p.evaluate
    if not test: ev('()=>{quickStartSampleWeek()}'); wait(1000); run.sample = ev('captureBackupStorage()')
    if p.get_by_text('Not now', exact=True).count(): p.get_by_text('Not now', exact=True).first.click()
    ev(SEED); p.locator('#mealBottomNav').get_by_role('button', name='Recipes', exact=True).tap(); wait(600)

    def tap(label, sel, at=420, slides=True, scroll=True):
        e = p.locator(sel)
        if scroll: e.evaluate("(e,at)=>scrollTo(0,scrollY+e.getBoundingClientRect().top-at)", at); wait(350)
        want = round(e.evaluate('e=>e.getBoundingClientRect().top'))
        p.evaluate('''sel=>{window.F=[];const mine=F,t0=performance.now(),look=()=>{if(F!==mine)return;const e=document.querySelector(sel),top=e?Math.round(e.getBoundingClientRect().top):null;if(window.TAPPED&&F.at(-1)?.[1]!==top)F.push([Math.round(scrollY),top]);if(performance.now()-t0<2200)frame()},
          frame=()=>requestAnimationFrame(()=>{const c=new MessageChannel();c.port1.onmessage=look;c.port2.postMessage(0)});window.TAPPED=false;document.querySelector(sel).addEventListener('click',()=>{window.TAPPED=true},{capture:true,once:true});frame()}''', sel)
        e.tap(); wait(1300); seen = p.evaluate('F'); tops = [t for _, t in seen]; ends = tops[-1]
        clamped = seen[0][0] == p.evaluate('Math.round(document.documentElement.scrollHeight-innerHeight)')
        lo, hi = sorted((want, ends)); ok = (abs(tops[0] - want) <= 45 or clamped) and (all(lo - 45 <= t <= hi + 45 for t in tops) if slides else clamped or len(tops) <= 2)
        print(' ', 'ok  ' if ok else 'JUMP', label, 'was at', want, 'drawn', tops if len(tops) < 7 else tops[:3] + ['..'] + tops[-2:], 'of the page', seen[0][0], '->', seen[-1][0]); ok or bad.append(label)

    names = p.evaluate("[...document.querySelectorAll('.master-category-card')].map(e=>e.dataset.category)"); card = lambda i: '.master-category-card[data-category="' + names[i] + '"]'
    part = lambda i, s: card(i) + ' .master-recipe-section[data-recipe-section="' + s + '"] .master-category-group-label'; head = lambda i: card(i) + ' .master-category-title'
    tap('open the 5th group', head(4)); tap('open Paused', part(4, 'up-next')); tap('open In rotation', part(4, 'rotation')); tap('close In rotation', part(4, 'rotation'), slides=False); tap('open In rotation again', part(4, 'rotation'))
    tap('open the 7th group below the open one', head(6)); tap('open the 3rd group above it', head(2), 300)
    p.evaluate("sel=>{const r=document.querySelectorAll(sel);r[20].scrollIntoView({block:'center'})}", card(2) + ' .master-category-meal'); wait(300); tap('close it by its pinned header', head(2), slides=False, scroll=False)
    tap('open the 3rd group again', head(2)); tap('open a group near the end', head(-3)); tap('close a group near the end', head(-3), slides=False)
    assert not errors, errors
    c.close(); assert not bad, (name, bad); print('PASS', name)


server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(ROOT))); threading.Thread(target=server.serve_forever, daemon=True).start()
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
    for n in ('index.html', 'meal-rotation-test.html'): run(b, f'http://127.0.0.1:{server.server_port}/', n)
    b.close()
