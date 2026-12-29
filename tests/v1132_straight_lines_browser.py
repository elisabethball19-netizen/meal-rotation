"""S386: the line under a tappable row runs straight to both ends (rounded corners used to curl it up), on every page and window opened here.
Both app files at 360px. Run: python3 tests/v1132_straight_lines_browser.py [folder for pictures]"""
import json, sys, threading
from datetime import datetime, timezone
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT = Path(__file__).resolve().parents[1]; SHOTS = Path(sys.argv[1]) if len(sys.argv) > 1 else None
ROWS = [['label', 'groups-search-ingredients', ''], ['label', 'recipe-open-choice', ''], ['label', 'recipe-bulk-choice', ''], ['button', 'recipe-bulk-choice setup-pick', ''], ['label', 'serving-group-choice', ''],
        ['label', 'serving-tick-row', ''], ['button', 'ai-recipe-result', ''], ['label', 'ai-multi-row', ''], ['button', 'plan-ahead-choice', ''], ['button', 'bulk-group-section-head', ''], ['label', 'shopmeal', ''],
        ['label', 'group-extra-item', 'group-extras-list'], ['label', '', 'meal-group-picker-options'], ['label', 'keep-meal-choice', 'bottom-sheet'], ['button', 'more-option-row', 'bottom-sheet']]
# Rows with a line on top or bottom only, whose corners there are rounded and whose line is not drawn as a border image
CURLED = '''()=>[...document.querySelectorAll('body *')].filter(e=>{const s=getComputedStyle(e),r=e.getBoundingClientRect();if(!r.width||!r.height||e.matches('.meal-card-edit-mode'))return false;
 const w=k=>s['border'+k+'Style']==='none'?0:parseFloat(s['border'+k+'Width']);if(w('Left')||w('Right')||s.borderImageSource!=='none')return false;
 const clear=k=>/rgba\\(.*, 0\\)/.test(s['border'+k+'Color']);return w('Bottom')&&!clear('Bottom')&&parseFloat(s.borderBottomLeftRadius)||w('Top')&&!clear('Top')&&parseFloat(s.borderTopLeftRadius)}).map(e=>e.className||e.tagName)'''


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

    def do_GET(self):  # the test app keeps its code private, so its copy gets one way in
        if not self.path.startswith('/meal-rotation-test.html'): return super().do_GET()
        a = 'function validateBackupCore(d){'; src = (ROOT / 'meal-rotation-test.html').read_text(); assert src.count(a) == 1
        body = src.replace(a, 'window.inApp=(src,arg)=>{const r=eval(src);return typeof r==="function"?r(arg):r};' + a).encode()
        self.send_response(200); self.send_header('Content-Type', 'text/html; charset=utf-8'); self.send_header('Content-Length', str(len(body))); self.end_headers(); self.wfile.write(body)


def run(b, base, name):
    test = name != 'index.html'; errors = []
    c = b.new_context(viewport={'width': 360, 'height': 740}, device_scale_factor=2, is_mobile=True, has_touch=True, service_workers='block', timezone_id='America/Boise')
    p = c.new_page(); p.set_default_timeout(6000); p.on('pageerror', lambda e: errors.append(str(e))); p.clock.install(time=datetime(2026, 12, 25, 19, tzinfo=timezone.utc))
    if test: c.add_init_script("for(const [k,v] of Object.entries(%s))if(localStorage.getItem('mealRotationTestSandboxV1:'+k)===null)localStorage.setItem('mealRotationTestSandboxV1:'+k,v)" % json.dumps(run.sample))
    p.goto(base + name); p.wait_for_timeout(900)
    ev = (lambda code: p.evaluate('s=>inApp(s)', code)) if test else p.evaluate
    if not test: ev('quickStartSampleWeek()'); p.wait_for_timeout(1200); run.sample = ev('captureBackupStorage()')
    no = p.get_by_text('Not now', exact=True)
    if no.count(): no.first.click()
    ev('()=>{saveManualGroceryItems(["Eggs","Extra-long-named shredded part-skim low-moisture mozzarella cheese"].map((text,i)=>({id:"t"+i,text,checked:false})));persist();renderList()}')
    seen = []

    def check(what, row=None):
        p.wait_for_timeout(300)
        if row: assert p.locator(row).count(), (what, 'no ' + row)
        curled = p.evaluate(CURLED); seen.append(what); assert not curled, (name, what, curled)
        if SHOTS: SHOTS.mkdir(parents=True, exist_ok=True); p.screenshot(path=str(SHOTS / f"{name.split('.')[0]}-{what}.png"))
    # rows of windows not opened here: [tag, class, wrapper class]
    bad = p.evaluate('''rows=>rows.filter(([tag,cls,wrap])=>{const w=document.createElement('div');w.className=wrap;document.body.append(w);let e;for(let i=0;i<3;i++){const x=document.createElement(tag);x.className=cls;w.append(x);if(i===1)e=x}
     const s=getComputedStyle(e),line=parseFloat(s.borderBottomWidth)||parseFloat(s.borderTopWidth),ok=line&&(s.borderImageSource!=='none'||s.borderRadius==='0px');w.remove();return !ok})''', ROWS)
    assert not bad, (name, bad)
    tab = lambda t: p.locator('#bottomNav button, nav button').filter(has_text=t).last.click()
    check('meals')
    tab('Recipes'); check('recipes', '.master-group-section-toggle')
    line = p.locator('.master-group-section-toggle').first
    assert line.evaluate('e=>getComputedStyle(e).borderRadius') == '8px', 'the press shade keeps its rounded corners'
    line.click(); check('recipes-tapped')
    p.locator('.groups-page-search').first.fill('a'); check('recipes-search'); p.locator('.groups-page-search').first.fill('')
    p.get_by_role('tab', name='All recipes').click(); check('all-recipes')
    p.get_by_role('tab', name='Kitchen notes').click(); check('kitchen-notes')
    tab('Groceries'); check('groceries', '.manual-grocery-item')
    ai = p.locator('nav button').filter(has_text='Ask AI')
    if ai.count(): ai.last.click(); check('ask-ai')
    assert not errors, errors
    c.close(); print(name, 'ok:', ', '.join(seen))


if __name__ == '__main__':
    server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(ROOT))); threading.Thread(target=server.serve_forever, daemon=True).start()
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
        for f in ('index.html', 'meal-rotation-test.html'): run(b, f'http://127.0.0.1:{server.server_port}/', f)
        b.close()
