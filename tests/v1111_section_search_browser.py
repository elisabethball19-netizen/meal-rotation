"""S364: search finds sections by name as well as items (Master grocery list, Merge items, what you buy at a store, what goes in a section).
Both app files at 360px. Run: python3 tests/v1111_section_search_browser.py [folder for pictures]"""
import json, sys, threading
from datetime import datetime, timezone
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT = Path(__file__).resolve().parents[1]; SHOTS = Path(sys.argv[1]) if len(sys.argv) > 1 else None


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

    def do_GET(self):  # the test app keeps its code private, so its copy gets one way in
        if not self.path.startswith('/meal-rotation-test.html'): return super().do_GET()
        a = 'function validateBackupCore(d){'; src = (ROOT / 'meal-rotation-test.html').read_text(); assert src.count(a) == 1
        body = src.replace(a, 'window.inApp=(src,arg)=>{const r=eval(src);return typeof r==="function"?r(arg):r};' + a).encode()
        self.send_response(200); self.send_header('Content-Type', 'text/html; charset=utf-8'); self.send_header('Content-Length', str(len(body))); self.end_headers(); self.wfile.write(body)


ITEMS = ['Eggs', 'Butter', 'Whole milk', 'Egg noodles', 'Milk chocolate', 'Apples', 'Chicken thighs', 'Extra-long-named shredded part-skim low-moisture mozzarella cheese']
# {heading: [rows]} in the order on screen
READ = '''e=>{const out=[];for(const x of e.querySelectorAll('.ingredient-master-heading,.recipe-bulk-choice')){if(x.classList.contains('ingredient-master-heading'))out.push([x.querySelector('span')?.textContent||x.textContent,[]]);else{if(!out.length)out.push(['',[]]);out.at(-1)[1].push(x.querySelector('.ingredient-master-name,.grocery-section-item-name').firstChild.textContent)}}return out}'''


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
    wait = lambda: p.wait_for_timeout(300)
    ev('()=>{saveManualGroceryItems(%s.map((text,i)=>({id:"t"+i,text,checked:false})));persist();renderList()}' % json.dumps(ITEMS))
    dialog = lambda: p.locator('[role=dialog],[aria-modal=true]').last
    box = lambda: dialog().locator('input[type=search]')
    def find(text): box().fill(text); wait(); return dialog().locator('.recipe-bulk-choice-list').first.evaluate(READ)
    def shot(what):
        assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
        if SHOTS and not test: SHOTS.mkdir(parents=True, exist_ok=True); p.screenshot(path=str(SHOTS / (what + '.png')))
    close = lambda: (p.go_back(), wait())
    kept = lambda: ev("()=>JSON.stringify([localStorage.getItem(INGREDIENT_MASTER_KEY),manualGroceryItems()])")

    # the rule itself, the same as Smorgas Chored's
    hit = lambda n, q: ev('()=>grocerySectionHit(%s,%s)' % (json.dumps(n), json.dumps(q)))
    for n, q, want in [('Dairy & eggs', 'dairy', True), ('Dairy & eggs', 'EGG', True), ('Dairy & eggs', 'da eg', True), ('Dairy & eggs', 'dairy & eggs', True), ('Dairy & eggs', 'airy', False), ('Dairy & eggs', 'd', False),
                       ('Dairy & eggs', 'dairy milk', False), ('Dairy & eggs', '&', False), ('Crème', 'crè', True), ('Produce', '  ', False)]: assert hit(n, q) is want, (n, q)

    before = kept()
    # Merge items
    ev('()=>openGroceryMerge(()=>{})'); wait(); everything = find(''); dairy = dict(everything)['Dairy & eggs']; assert {'Eggs', 'Butter', 'Whole milk'} <= set(dairy), everything
    got = find('dairy'); assert got[0][0] == 'Dairy & eggs' and sorted(got[0][1]) == sorted(dairy), got; shot('merge-dairy')
    got = find('egg'); assert got[0][0] == 'Dairy & eggs' and got[0][1][0] == 'Eggs' and sorted(got[0][1]) == sorted(dairy) and any('Egg noodles' in r for _, r in got[1:]), got
    got = find('milk'); assert all('milk' in r.lower() for _, rows in got for r in rows) and len(got) >= 2, got
    dialog().locator('input[type=checkbox]').first.click(); assert '1 selected' in dialog().inner_text(); find('produce'); assert '1 selected' in dialog().inner_text()
    assert find('zzz') == [] and 'No items match.' in dialog().inner_text(); assert find('') == everything; close()

    # Master grocery list
    ev('()=>openIngredientMaster()'); wait(); browse = dialog().locator('.ingredient-master-cat').count(); assert browse > 3
    for title, q in [('Dairy & eggs', 'dairy'), ('Produce', 'produce'), ('Spices & seasonings', 'spices')]:
        size = int(dialog().locator('.ingredient-master-cat', has_text=title).locator('.ingredient-master-cat-count').inner_text().split(' of ')[1].split()[0]); got = find(q); assert got[0][0] == title and len(got[0][1]) == size, (q, size, got)
        if q == 'dairy': shot('master-dairy')
        find('')
    got = find('dairy'); switch = dialog().locator('input.preference-switch').first; was = switch.is_checked(); switch.evaluate('e=>e.click()'); wait(); assert find('dairy') == got and dialog().locator('input.preference-switch').first.is_checked() is not was
    p.locator('.ingredient-master-select').click(); wait(); assert find('dairy') == got; close(); assert find('zzz') == [] and 'No ingredients match.' in dialog().inner_text(); find(''); assert dialog().locator('.ingredient-master-cat').count() == browse; close(); assert kept() == before

    # What goes in a section
    ev('()=>openGrocerySection(null,()=>{})'); wait(); got = find('dairy')[0][1]; assert {'Eggs', 'Butter', 'Whole milk'} <= set(got), got; shot('section-dairy')
    box().press('Enter'); wait(); assert box().input_value() == 'dairy'  # a section's name only searches
    assert dialog().get_by_text('Add “Dairy”').count() == 1; box().fill('Quark spread'); box().press('Enter'); wait(); assert box().input_value() == ''; close()

    # What you buy at a store
    ev("()=>{const list=[{id:'store-0',name:'Walmart'}];saveGroceryShop({...groceryShop(),stores:{...groceryShop().stores,list,show:true}});openGroceryStore(null,()=>{})}"); wait()
    dialog().locator('input[type=text]').first.fill('Costco'); got = find('dairy'); assert got[0][0] == 'Dairy & eggs' and set(dairy) <= set(got[0][1]), got; shot('store-dairy')
    box().press('Enter'); wait(); assert box().input_value() == 'dairy'
    head = dialog().locator('.grocery-store-head').first; assert head.locator('input').count() == 1; head.locator('input').click(); wait(); n = len(got[0][1]); rows = dialog().locator('.grocery-section-item input'); assert all(rows.nth(i).is_checked() for i in range(n)) and 'New ones too' in dialog().inner_text(); shot('store-dairy-picked')
    got = find('milk'); assert not dialog().locator('.grocery-store-head input').count() and got, got  # only some of a section is on screen, so no box for all of it
    box().fill('Quark spread'); box().press('Enter'); wait(); assert box().input_value() == ''
    dialog().locator('[aria-label="Save store"]').click(); wait()
    rule = ev("()=>JSON.stringify(groceryShop().stores)"); s = json.loads(rule); costco = next(x['id'] for x in s['list'] if x['name'] == 'Costco'); assert s['rules'].get('dairy') == [costco] and list(s['rules']) == ['dairy'], s
    ev("()=>document.getElementById('undo').click()"); wait(); assert 'Costco' not in ev("()=>JSON.stringify(groceryShop().stores)")
    assert not errors, errors
    c.close(); print('PASS', name, flush=True)


srv = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(ROOT))); threading.Thread(target=srv.serve_forever, daemon=True).start()
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path='/opt/pw-browsers/chromium')
    for n in ['index.html', 'meal-rotation-test.html']: run(b, f'http://127.0.0.1:{srv.server_port}/', n)
    b.close()
