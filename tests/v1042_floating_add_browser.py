"""S315: the Shopping List's floating +. Both app files at 320 and 360px: same place and look as the + on Recipes, no + in the title row, stays put while scrolling,
nothing under it at the end of the page in either view, opens Add grocery item (save, X, Back), hidden while items are picked on the All tab, there on an empty list,
and the Groceries tutorial points at it with its card above it.
Run: python3 tests/v1042_floating_add_browser.py (shots in /tmp/v1042)"""
import json
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT = Path(__file__).resolve().parents[1]
OUT = Path('/tmp/v1042'); OUT.mkdir(exist_ok=True)
UNDER = '''()=>{const f=document.querySelector('.add-recipe-fab').getBoundingClientRect();return [...document.querySelectorAll('#list button,#list input')].filter(e=>{const r=e.getBoundingClientRect();return r.width&&r.right>f.left&&r.left<f.right&&r.bottom>f.top&&r.top<f.bottom}).map(e=>e.getAttribute('aria-label')||e.textContent)}'''


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

    def do_GET(self):  # the test app keeps its code private, so its copy gets one way in
        if not self.path.startswith('/meal-rotation-test.html'): return super().do_GET()
        a = 'function validateBackupCore(d){'; src = (ROOT / 'meal-rotation-test.html').read_text(); assert src.count(a) == 1
        body = src.replace(a, 'window.inApp=src=>eval(src);' + a).encode()
        self.send_response(200); self.send_header('Content-Type', 'text/html; charset=utf-8'); self.send_header('Content-Length', str(len(body))); self.end_headers(); self.wfile.write(body)


def run(b, base, name, width):
    tag = f'{name.split(".")[0]}-{width}'; errors = []
    c = b.new_context(viewport={'width': width, 'height': 740}, device_scale_factor=2, is_mobile=True, has_touch=True, service_workers='block', timezone_id='America/Boise')
    p = c.new_page(); p.set_default_timeout(6000); p.on('pageerror', lambda e: errors.append(str(e))); 
    if name != 'index.html': c.add_init_script("for(const [k,v] of Object.entries(%s))if(localStorage.getItem('mealRotationTestSandboxV1:'+k)===null)localStorage.setItem('mealRotationTestSandboxV1:'+k,v)" % json.dumps(run.sample))
    p.goto(base + name); p.wait_for_timeout(700)
    ev = (lambda code: p.evaluate('s=>inApp(s)', code)) if name != 'index.html' else p.evaluate
    wait = p.wait_for_timeout; shot = lambda n: p.screenshot(path=str(OUT / f'{tag}-{n}.png')); end = lambda: (p.evaluate('scrollTo(0,1e6)'), wait(200))
    fab = p.locator('.add-recipe-fab'); field = p.locator('.manual-grocery-field'); towels = p.locator('.master-grocery-item', has_text='Paper towels')
    look = lambda: p.evaluate("()=>{const b=document.querySelector('.add-recipe-fab'),r=b.getBoundingClientRect(),s=getComputedStyle(b);return [r.x,r.y,r.width,r.height,s.backgroundColor,s.boxShadow,s.color]}")
    if name == 'index.html': ev('quickStartSampleWeek()'); wait(900); run.sample = ev('captureBackupStorage()')
    no = p.get_by_text('Not now', exact=True); no.count() and no.first.click()
    assert fab.count() == 0, 'S318: none on Meals'; p.locator('[data-destination=groups]').tap(); wait(400); recipes_plus = look(); p.locator('[data-destination=grocery]').tap(); wait(400)
    assert look() == recipes_plus and fab.count() == 1 and fab.get_attribute('aria-label') == 'Add grocery item'
    assert p.locator('.grocery-title-actions>button:not([hidden])').evaluate_all("x=>x.map(b=>b.getAttribute('aria-label'))") == ['Choose meals', 'More grocery options']; shot('top')
    end(); assert look() == recipes_plus and p.evaluate(UNDER) == [], p.evaluate(UNDER); shot('end')
    fab.tap(); wait(300); field.fill('Paper towels'); p.get_by_role('button', name='Save grocery item').tap(); wait(400); assert towels.count() == 1
    fab.tap(); wait(300); field.fill('Napkins'); p.get_by_role('button', name='Cancel', exact=True).tap(); wait(300); fab.tap(); wait(300); p.go_back(); wait(300)
    assert not p.locator('[role=dialog]').count() and ev('groceryTabActive') and not p.locator('.master-grocery-item', has_text='Napkins').count()
    p.evaluate('scrollTo(0,0)'); p.get_by_role('button', name='More grocery options').tap(); wait(400); p.get_by_role('button', name='Group by meal', exact=True).tap(); wait(1400); end(); assert p.evaluate(UNDER) == [] and fab.is_visible(), p.evaluate(UNDER); p.evaluate('scrollTo(0,0)'); p.get_by_role('button', name='More grocery options').tap(); wait(400); p.get_by_role('button', name='Show as one list', exact=True).tap(); wait(1400); p.evaluate('scrollTo(0,0)')
    # All with store tabs: the bar of picked items takes over, X brings the + back
    ev("(()=>{const s=groceryShop();saveGroceryShop({...s,stores:{...s.stores,list:[{id:'store-0',name:'WinCo'},{id:'store-1',name:'Costco'}]}});render()})()"); wait(300)
    tabs = p.locator('.grocery-store-tabs [role=tab]'); assert tabs.count() == 3; p.locator('.grocery-store-tabs [role=tab]', has_text='All').tap(); wait(300)
    assert fab.is_visible(); p.locator('.grocery-pick').first.tap(); wait(200); assert p.locator('.grocery-pick-bar').is_visible() and not fab.is_visible(); shot('picked')
    p.get_by_role('button', name='Stop selecting').tap(); wait(200); assert fab.is_visible()
    p.locator('.grocery-store-tabs [role=tab]', has_text='Costco').tap(); wait(300); assert fab.is_visible(); shot('empty-store')
    fab.tap(); wait(300); field.fill('Batteries'); p.get_by_role('button', name='Save grocery item').tap(); wait(400); assert p.locator('.master-grocery-item', has_text='Batteries').count() == 1
    # the tutorial: the ring is on the +, the card is above it
    p.locator('.grocery-store-tabs [role=tab]', has_text='All').tap(); ev("syncIngredientMaster();void startMealTour('groceries')"); wait(700); ring = p.locator('.meal-tour-tap')
    still = lambda: (wait(150), p.wait_for_function("()=>!document.querySelector('.meal-tour-waiting,.meal-tour-rising')&&document.getAnimations().every(a=>a.playState!=='running'||a.effect.getTiming().iterations===Infinity)"))
    for _ in range(12):
        still()
        if 'bottom right' in p.locator('.meal-tour-card').inner_text(): break
        (ring if ring.count() else p.locator('.onboarding-next')).click()
    else: raise AssertionError('the + step never came')
    wait(300); shot('tour'); r, f, card = ring.bounding_box(), fab.bounding_box(), p.locator('.meal-tour-card').bounding_box()
    assert abs(r['x'] + r['width'] / 2 - f['x'] - 22) < 3 and abs(r['y'] + r['height'] / 2 - f['y'] - 22) < 3 and card['y'] + card['height'] < f['y'], (r, f, card)
    ring.click(); still(); assert 'Add anything else' in p.locator('.meal-tour-card').inner_text(); ev('endMealTour()'); wait(200)
    assert not errors, errors; c.close(); print('PASS', tag)


if __name__ == '__main__':
    server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(ROOT))); threading.Thread(target=server.serve_forever, daemon=True).start()
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for name in ('index.html', 'meal-rotation-test.html'):
            for width in (360, 320): run(b, f'http://127.0.0.1:{server.server_port}/', name, width)
        b.close()
