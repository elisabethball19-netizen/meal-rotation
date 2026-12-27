"""S324: one to five stars on a recipe. Both app files at 360px (and 320px for the fit).
Edit recipe: stars beside 'serves', a draft until the check; X and Back's question; same star clears; keyboard's ABC button fits beside them.
Recipe page: saves at once, stays open, shared by copies in other groups, Undo and Redo, reload, backup. Not on spice mixes.
Filter: 4 and up, 3 and up, Not rated yet, one at a time, together with a preset, Clear. Rating never changes the planned week.
Run: python3 tests/v1051_recipe_stars_browser.py (shots in /tmp/v1051)"""
import json
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT = Path(__file__).resolve().parents[1]
OUT = Path('/tmp/v1051'); OUT.mkdir(exist_ok=True)
LONG = 'Slow-cooker beef stew with root vegetables and a very long name that wraps'


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

    def do_GET(self):  # the test app keeps its code private, so its copy gets one way in
        if not self.path.startswith('/meal-rotation-test.html'): return super().do_GET()
        a = 'function validateBackupCore(d){'; src = (ROOT / 'meal-rotation-test.html').read_text(); assert src.count(a) == 1
        body = src.replace(a, 'window.inApp=(src,arg)=>{const r=eval(src);return typeof r==="function"?r(arg):r};' + a).encode()
        self.send_response(200); self.send_header('Content-Type', 'text/html; charset=utf-8'); self.send_header('Content-Length', str(len(body))); self.end_headers(); self.wfile.write(body)


def run(b, base, name):
    tag = name.split('.')[0]; test = name != 'index.html'; errors = []
    c = b.new_context(viewport={'width': 360, 'height': 740}, device_scale_factor=2, is_mobile=True, has_touch=True, service_workers='block', timezone_id='America/Boise')
    p = c.new_page(); p.set_default_timeout(6000); p.on('pageerror', lambda e: errors.append(str(e)))
    if test: c.add_init_script("for(const [k,v] of Object.entries(%s))if(localStorage.getItem('mealRotationTestSandboxV1:'+k)===null)localStorage.setItem('mealRotationTestSandboxV1:'+k,v)" % json.dumps(run.sample))
    p.goto(base + name); p.wait_for_timeout(900)
    ev = (lambda code, arg=None: p.evaluate('([s,a])=>inApp(s,a)', [code, arg])) if test else p.evaluate
    if not test: ev('quickStartSampleWeek()'); p.wait_for_timeout(1200); run.sample = ev('captureBackupStorage()')
    no = p.get_by_text('Not now', exact=True)
    if no.count(): no.first.click()
    wait = p.wait_for_timeout; shot = lambda n: p.screenshot(path=str(OUT / f'{tag}-{n}.png'))
    wait(400)
    # three recipes in one group; the first also has a copy in another group, one is a spice mix
    ids = ev("""()=>{const g=meals.filter(m=>m.cat&&!m.spiceMix).slice(0,3),a=g[0];a.name=%s;a.linkGroup='pair';a.servings=4;delete g[1].servings;
      meals.push({...JSON.parse(JSON.stringify(a)),id:9001,cat:cats.find(c=>c!==a.cat)},{id:9002,name:'Taco spice',cat:'',spiceMix:true,rotation:false,ingredients:['1 tsp salt'],instructions:[]});persist();renderList();return g.map(m=>m.id)}""" % json.dumps(LONG))
    A, B, C = ids
    star = lambda i: ev('i=>meals.find(m=>m.id===i).starRating??null', i)
    week = lambda: ev("JSON.stringify(mealPlans.map(pl=>getDisplayedWeekdayMealsForPlan(pl).map(e=>[e.day,e.cat,e.meal.id])))")
    p.locator('#mealBottomNav').get_by_role('button', name='Recipes', exact=True).tap(); wait(500); planned = week()
    edit = lambda i: (ev('i=>openEditor(i,false,captureMealEditorOrigin())', i), wait(700))
    ed = p.locator('#editor .recipe-stars'); tap = lambda box, n: (box.locator('.recipe-star').nth(n - 1).tap(), wait(150))

    # Edit recipe: a draft until the check
    edit(A); assert ed.count() == 1 and ed.get_attribute('aria-label') == 'Not rated yet'; shot('edit-empty')
    for w in (320, 360):
        p.set_viewport_size({'width': w, 'height': 740}); wait(300)
        s, f = ed.bounding_box(), p.locator('#editor .meal-card-time-field').last.bounding_box()
        assert abs(s['y'] + s['height'] / 2 - f['y'] - f['height'] / 2) < 1.5 and s['x'] >= f['x'] + f['width'], (w, s, f)
        last = ed.locator('.recipe-star').last.bounding_box(); assert last['x'] + last['width'] <= w - 15 and last['width'] >= 30, (w, last)
        assert p.evaluate("()=>{const e=document.querySelector('#editor');return e.scrollWidth<=e.clientWidth}"), w
        p.locator('#editor .meal-card-time-field button').first.tap(); wait(300)
        tool = p.locator('#editor .time-keyboard-tools')
        if tool.is_visible():
            k, last = tool.bounding_box(), ed.locator('.recipe-star').last.bounding_box(); assert last['x'] + last['width'] <= k['x'] + 1, (w, last, k); shot('edit-keyboard-%s' % w)
        else: ev("()=>document.querySelector('#editor .time-keyboard-tools').classList.remove('hidden')"); wait(150); k, last = tool.bounding_box(), ed.locator('.recipe-star').last.bounding_box(); assert last['x'] + last['width'] <= k['x'] + 1, (w, last, k); shot('edit-keyboard-%s' % w)
        p.locator('#editor .meal-editor-page-title').tap(); wait(200); ev("()=>{document.activeElement?.blur();document.querySelector('#editor .time-keyboard-tools').classList.add('hidden')}")
    assert not ev('editorHasPendingChanges()')
    tap(ed, 4); assert ed.locator('.is-on').count() == 4 and star(A) is None and ev('editorHasPendingChanges()'); shot('edit-4'); assert ed.locator('.is-on svg').first.evaluate('e=>[getComputedStyle(e).fill,getComputedStyle(e).stroke]') == ['rgb(99, 112, 128)'] * 2, 'like a filled heart or pin'
    p.locator('#editor #cancel').tap(); wait(600); assert star(A) is None, 'X keeps nothing'
    edit(A); tap(ed, 4); p.locator('#editor #save').tap(); wait(900); assert star(A) == 4 and star(9001) == 4, 'the copy in the other group too'
    ev("document.getElementById('undo').click()"); wait(300); assert star(A) is None and star(9001) is None; ev("document.getElementById('redo').click()"); wait(300); assert star(A) == 4
    edit(A); assert ed.locator('.is-on').count() == 4; tap(ed, 4); assert ed.locator('.is-on').count() == 0; p.locator('#editor #save').tap(); wait(900); assert star(A) is None and not ev('i=>Object.hasOwn(meals.find(m=>m.id===i),"starRating")', A)
    edit(A); tap(ed, 2); tap(ed, 5); p.locator('#editor #save').tap(); wait(900); assert star(A) == 5
    # saving another field leaves the stars alone; the mix has none
    edit(A); p.locator('#recipeNotes').fill('Good with rice'); p.locator('#editor #save').tap(); wait(900); assert star(A) == 5
    edit(9002); assert ed.count() == 0; p.locator('#editor #cancel').tap(); wait(600)

    [x.tap() for x in p.locator('[class*=toast] button[aria-label*=lose], [class*=toast] button[aria-label*=ismiss]').all() if x.is_visible()]; wait(300)
    # Recipe page: saved at once. The stars are in its top, behind the arrow, with the heart
    view = p.locator('#recipeViewer .recipe-stars'); show = lambda i: (ev('i=>openSavedMealRecipe(meals.find(m=>m.id===i))', i), wait(500), p.locator('#recipeViewer .recipe-collapsed-bar .recipe-collapse-toggle').tap(), wait(300))
    show(A); assert view.locator('.is-on').count() == 5; tap(view, 3); assert star(A) == 3 and star(9001) == 3 and view.locator('.is-on').count() == 3 and ev('!!recipeViewer'); shot('view')
    serves, s = p.locator('#recipeViewer .recipe-servings').bounding_box(), view.bounding_box(); assert serves['x'] < s['x'] and abs(serves['y'] + serves['height'] / 2 - s['y'] - s['height'] / 2) < 1.5, (serves, s)
    p.go_back(); wait(600)
    show(B); assert view.locator('.is-on').count() == 0; shot('view-no-serves'); tap(view, 4); assert star(B) == 4; tap(view, 4); assert star(B) is None; tap(view, 4); p.go_back(); wait(600)
    show(9002); assert view.count() == 0; p.go_back(); wait(600)
    ev("document.getElementById('undo').click()"); wait(300); assert star(B) is None; ev("document.getElementById('redo').click()"); wait(300); assert star(B) == 4
    assert week() == planned, 'rating changes no planned meal'

    # Filter: A 3, B 4, C none
    names = lambda: set(ev('meals.filter(m=>groupsFacetMatch(m)).map(m=>m.id)'))
    sheet = p.locator('[role=dialog][aria-label="Filter recipes"]'); chip = lambda t: sheet.get_by_role('button', name=t, exact=True)
    p.locator('[data-recipes-tab=all]').tap(); wait(400)  # v1054: the filter is on the All recipes tab
    pick = lambda *t: (p.locator('.master-filter-groups').tap(), wait(400), [(chip(x).tap(), wait(150)) for x in t])
    apply = lambda: (sheet.get_by_role('button', name='Apply filter').tap(), wait(500)); off = lambda: (p.locator('.groups-facet-line .groups-facet-clear').tap(), wait(400))
    pick('4 stars and up'); shot('filter'); apply(); assert names() == {B}, names(); assert p.locator('.groups-facet-line').inner_text().startswith('Showing 1 recipe: 4 stars and up.'); shot('filtered'); off()
    pick('4 stars and up', '3 stars and up'); assert chip('4 stars and up').get_attribute('aria-pressed') == 'false'; apply(); assert names() == {A, B, 9001}; off()
    pick('Not rated yet'); apply(); n = names(); assert C in n and not n & {A, B, 9001, 9002}; off()
    ev("i=>{meals.find(m=>m.id===i).needsTweaking=true;persist()}", A)
    pick('3 stars and up', 'Needs tweaking'); apply(); assert names() == {A}; off()

    # odd saved values count as not rated; reload and a backup keep the stars
    assert ev("[0,6,2.5,'x',null,undefined,'4'].map(v=>recipeStars({starRating:v}))") == [0, 0, 0, 0, 0, 0, 4]
    wait(300); p.reload(); wait(1200); assert star(A) == 3 and star(B) == 4
    stored = ev('captureBackupStorage()')['mealRotationDataV1']; assert [m.get('starRating') for m in json.loads(stored)['meals'] if m['id'] in (A, B)] == [3, 4]
    assert ev("()=>{const s=captureBackupStorage();try{validateBackupStorage(s);validateBackupCore(JSON.parse(s.mealRotationDataV1));return true}catch(e){return String(e)}}") is True
    assert not errors, errors
    c.close(); print('PASS', name)


if __name__ == '__main__':
    srv = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(ROOT))); threading.Thread(target=srv.serve_forever, daemon=True).start()
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path='/usr/bin/chromium')
        for n in ('index.html', 'meal-rotation-test.html'): run(b, f'http://127.0.0.1:{srv.server_port}/', n)
        b.close()
