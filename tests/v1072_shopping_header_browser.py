"""S330, S384: the Shopping List's Hide checked switch sits in the title row, and the week line, close under it, has the filter and the three dots at its right. Both app files at 320, 360 and 412px:
order, size and pixels (three dots straight under Recipes' own), the switch only while something is ticked and it hides and shows, the filter and week windows open and Back closes them,
the longest week text with the largest letters, nothing shows through under the title row while scrolling, and Undo of a tick.
Run: python3 tests/v1072_shopping_header_browser.py (shots in /tmp/v1072)"""
import json
import sys
import threading
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
from v1042_floating_add_browser import Quiet, ROOT  # noqa: E402
OUT = Path('/tmp/v1072'); OUT.mkdir(exist_ok=True)
sample = {}
ROW = '''()=>[...document.querySelectorAll('.grocery-title-actions>button')].filter(b=>b.offsetParent).map(b=>{const r=b.getBoundingClientRect(),s=b.querySelector('svg').getBoundingClientRect();return [b.getAttribute('aria-label'),r.width,r.height,r.top,s.width,s.top,getComputedStyle(b).color]})'''


def run(b, base, name, width):
    tag = f'{name.split(".")[0]}-{width}'; errors = []
    c = b.new_context(viewport={'width': width, 'height': 740}, device_scale_factor=2, is_mobile=True, has_touch=True, service_workers='block', timezone_id='America/Boise')
    p = c.new_page(); p.set_default_timeout(6000); p.on('pageerror', lambda e: errors.append(str(e)))
    if name != 'index.html': c.add_init_script("for(const [k,v] of Object.entries(%s))if(localStorage.getItem('mealRotationTestSandboxV1:'+k)===null)localStorage.setItem('mealRotationTestSandboxV1:'+k,v)" % json.dumps(sample['data']))
    p.goto(base + name); p.wait_for_timeout(700)
    ev = (lambda code: p.evaluate('s=>inApp(s)', code)) if name != 'index.html' else p.evaluate
    wait = lambda ms=350: p.wait_for_timeout(ms); shot = lambda n: p.screenshot(path=str(OUT / f'{tag}-{n}.png'))
    box = lambda s: p.locator(s).first.bounding_box(); labels = lambda: [x[0] for x in p.evaluate(ROW)]
    if name == 'index.html': ev('quickStartSampleWeek()'); wait(900); sample.setdefault('data', ev('captureBackupStorage()'))
    no = p.get_by_text('Not now', exact=True); no.count() and no.first.click()
    p.locator('[data-destination=groups]').tap(); wait(); dots = box('[aria-label="More options for Recipes"]')
    p.locator('[data-destination=grocery]').tap(); wait(); d = box('[aria-label="More grocery options"]'); assert abs(d['x'] - dots['x']) <= 1 and d['y'] > dots['y'] and p.locator('.grocery-hide-checked').is_hidden(), (d, dots)
    assert labels() == ['Choose meals', 'More grocery options'], labels(); shot('nothing-ticked')
    ev("(()=>{const s=groceryShop();saveGroceryShop({...s,stores:{...s.stores,list:[{id:'store-0',name:'Walmart'},{id:'store-1',name:'Grocery outlet'}]}});render()})()"); wait()
    p.locator('.grocery-store-tabs [role=tab]', has_text='Walmart').tap(); wait()
    items = p.locator('.master-grocery-item'); n = items.count(); before = box('.grocery-choose-meals'); items.first.locator('input[type=checkbox]').first.tap(); wait()
    row = p.evaluate(ROW); assert [x[0] for x in row] == ['Choose meals', 'More grocery options'], row
    assert all(x[1:] == row[-1][1:] for x in row) and row[0][1:3] == [44, 44] and row[0][4] == 25, row; assert box('.grocery-choose-meals') == before
    h, w = box('.grocery-compact-header>h2'), box('.grocery-week-line'); assert 0 <= w['y'] - h['y'] - h['height'] <= 4 and w['height'] >= 36, (h, w); assert box('.grocery-store-tabs')['y'] >= w['y'] + w['height']; shot('ticked')
    sw = p.get_by_role('checkbox', name='Hide checked', exact=True); lab, t = p.locator('.grocery-hide-checked'), box('.grocery-hide-checked .preference-switch-track')
    assert abs(t['y'] + t['height'] / 2 - h['y'] - h['height'] / 2) <= 1.5 and (t['width'], t['height']) == (32, 19) and p.evaluate("()=>{const c=getComputedStyle(document.querySelector('.grocery-hide-checked'));return [c.fontSize,c.color]}") == ['13px', 'rgb(102, 102, 102)'] and abs(box('.grocery-hide-checked')['x'] + box('.grocery-hide-checked')['width'] - d['x'] - d['width']) <= 1.5, (t, h)
    wk = p.evaluate("()=>{const a=document.querySelector('.grocery-week-line').getBoundingClientRect(),b=document.querySelector('.grocery-choose-meals').getBoundingClientRect();return [a.right<=b.left,Math.abs(a.top+a.height/2-b.top-b.height/2)]}"); assert wk[0] and wk[1] <= 1, wk
    lab.tap(); wait(); assert items.count() == n - 1 and sw.is_checked(); shot('hidden')
    p.locator('[data-destination=groups]').tap(); wait(); p.locator('[data-destination=grocery]').tap(); wait(); assert sw.is_checked() and items.count() == n - 1
    lab.tap(); wait(); assert items.count() == n and not sw.is_checked()
    for target in ('.grocery-choose-meals', '.grocery-week-line'):
        p.locator(target).tap(); wait(500); assert p.locator('[role=dialog]').count(), target; p.go_back(); wait(500); assert not p.locator('[role=dialog]').count() and ev('groceryTabActive'), target
    p.evaluate('scrollTo(0,230)'); wait(); shot('scrolled')
    head = box('.grocery-compact-header'); assert head['y'] <= (1 if name == 'index.html' else 80), head  # the test app keeps its yellow bar above
    p.evaluate('scrollTo(0,0)'); ev("saveGroceryPeriod('both');render()"); wait()
    if not lab.is_visible(): items.first.locator('input[type=checkbox]').first.tap(); wait()
    p.evaluate("()=>{document.body.dataset.mealTextSize='large';document.body.style.setProperty('--meal-text-factor','1.3')}"); wait()
    m = p.evaluate("()=>{const q=s=>document.querySelector(s).getBoundingClientRect(),r=document.createRange();r.selectNodeContents(document.querySelector('.grocery-compact-header>h2'));return [document.documentElement.scrollWidth<=innerWidth,r.getBoundingClientRect().right<=q('.grocery-hide-checked').left&&q('.grocery-hide-checked').right<=innerWidth&&q('.grocery-week-line').right<=q('.grocery-choose-meals').left,q('.grocery-week-line').right<=innerWidth,r.getBoundingClientRect().height]}")
    shot('both-weeks'); assert m[:3] == [True] * 3 and m[3] < 40, m
    assert not errors, errors; c.close(); print('PASS', tag)


if __name__ == '__main__':
    server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(ROOT))); threading.Thread(target=server.serve_forever, daemon=True).start()
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for name in ('index.html', 'meal-rotation-test.html'):
            for width in (360, 320, 412): run(b, f'http://127.0.0.1:{server.server_port}/', name, width)
        b.close()
