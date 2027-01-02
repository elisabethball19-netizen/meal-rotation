"""S473: my rating on closed rows of the Recipes page. Both app files at 360px: '5★' first on the Last cooked line in Groups (before the times when that is off) and first on All recipes' grey line, nothing extra when not rated, on rows without
times too, never on mixes, once on an opened row; Settings > Display > Meal cards switch hides it (an opened row and Most stars first still show it), is kept with Save and after a
reload, undone with Cancel; long names fit at 320px.
Run: python3 tests/s473_ratings_in_lists_browser.py (shots in /tmp/s473)"""
import json
import threading
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright
from v1051_recipe_stars_browser import LONG, ROOT, Quiet
OUT = Path('/tmp/s473'); OUT.mkdir(exist_ok=True)
SAMPLE = {}


def run(b, base, name):
    errors = []; test = name != 'index.html'; tag = name.split('.')[0]
    c = b.new_context(viewport={'width': 360, 'height': 780}, device_scale_factor=2, is_mobile=True, has_touch=True, service_workers='block', timezone_id='America/Boise')
    if test: c.add_init_script("for(const [k,v] of Object.entries(%s))if(localStorage.getItem('mealRotationTestSandboxV1:'+k)===null)localStorage.setItem('mealRotationTestSandboxV1:'+k,v)" % json.dumps(SAMPLE))
    p = c.new_page(); p.set_default_timeout(6000); p.on('pageerror', lambda e: errors.append(str(e))); p.goto(base + name); p.wait_for_timeout(900)
    ev = (lambda code: p.evaluate('s=>inApp(s)', code)) if test else p.evaluate; wait = p.wait_for_timeout
    if not test: ev('quickStartSampleWeek()'); wait(1200); SAMPLE.update(ev('captureBackupStorage()'))
    no = p.get_by_text('Not now', exact=True); no.count() and no.first.click()
    A, B, C, D = ev("""()=>{const g=meals.filter(m=>m.cat&&!m.spiceMix&&groupUsesRotation(m.cat)).slice(0,3),cat=g[0].cat;for(const m of g){m.cat=cat;m.recipeStatus='rotation';m.rotation=true}
      g[0].name=%s;Object.assign(g[0],{starRating:5,prep:'15',cook:'45',total:'60',lastCooked:'2026-12-20T12:00:00.000Z'});Object.assign(g[1],{starRating:1,prep:'',cook:'',total:'',marinate:''});delete g[2].starRating;Object.assign(g[2],{prep:'10',cook:'',total:'20'});
      meals.push({id:9002,name:'Taco spice',cat,spiceMix:true,starRating:4,rotation:false,ingredients:[],instructions:[]});timeDisplayPrefs.category.cooking=true;saveTimeDisplayPrefs();persist();
      masterExpansionInitialized=true;masterExpandedCategories.clear();masterExpandedCategories.add(cat);renderList();return [...g.map(m=>m.id),9002]}""" % json.dumps(LONG))
    cat = ev('meals.find(m=>m.id===%d).cat' % A); group = lambda: ev('renderList()') or ev('masterExpandedCategories.has(%s)' % json.dumps(cat)) or (p.locator('.master-category-card').filter(has_text=cat).first.locator('button[aria-expanded]').first.tap(), wait(400))
    page = lambda: (p.locator('#mealBottomNav').get_by_role('button', name='Recipes', exact=True).tap(), wait(500), p.locator('.recipes-tabs [aria-selected=true]').inner_text() == 'Groups' and group())
    tab = lambda n: (p.get_by_role('tab', name=n, exact=True).tap(), wait(400))
    row = lambda i: p.locator('.master-category-meal[data-meal-id="%s"]' % i).first
    stars = lambda i: row(i).locator('.times [role=img], .cooked-stars, .all-recipes-meta [role=img]').all_inner_texts()
    flat = lambda w: p.evaluate('w=>document.documentElement.scrollWidth<=w', w)
    def toggle(how):
        p.locator('#settings').tap(); wait(300)
        for s in ('details[data-settings-group=display]', 'details[data-display-section=cards]'):
            d = p.locator(s); d.evaluate('e=>e.open') or d.locator('summary').first.tap(); wait(150)
        sw = p.get_by_role('switch', name='Show my ratings in recipe lists'); was = sw.is_checked(); sw.evaluate("e=>e.closest('label').scrollIntoView({block:'center'})"); wait(200); was and p.screenshot(path=str(OUT / f'{tag}-settings.png'))
        p.get_by_text('Show my ratings in recipe lists').tap(); wait(200); assert sw.is_checked() != was
        p.get_by_role('button', name=how).first.tap(); wait(500); return was

    page(); assert (stars(A), stars(B), stars(C), stars(D)) == (['5★'], ['1★'], [], []), [stars(i) for i in (A, B, C, D)]
    line = row(A).locator('.times .time-segment').all_inner_texts(); assert '5★' not in line and len(line) == 3, line
    def beside(i, n):  # first on Last cooked's line, and no taller than without it
        s, u = row(i).locator('.cooked-stars').bounding_box(), row(i).locator('.group-last-cooked u').bounding_box()
        assert 0 <= s['x'] - row(i).locator('.group-last-cooked').bounding_box()['x'] < 1 and s['x'] + s['width'] < u['x'] and abs(s['y'] + s['height'] / 2 - u['y'] - u['height'] / 2) < 2 and s['x'] + s['width'] <= n - 20, (s, u)
    row(A).locator('.cooked-stars').tap(); wait(250); assert p.locator('[role=dialog]:visible').count() == 0, 'a tap on the stars is not the date'
    beside(A, 360); beside(B, 360); assert row(B).locator('.times').count() == 0 and row(B).locator('.group-last-cooked').get_attribute('aria-label').endswith(', 1 star')
    high = row(A).bounding_box()['height']; ev('()=>{showRatings=false;renderList()}' if not test else '(()=>{showRatings=false;renderList()})()'); wait(200); bare = row(A).bounding_box()['height']; assert abs(high - bare) < 1.5, (high, bare)
    ev('()=>{showRatings=true;showLastCooked=false;renderList()}' if not test else '(()=>{showRatings=true;showLastCooked=false;renderList()})()'); wait(200)  # no last cooked: before the times
    assert row(A).locator('.times .time-segment').all_inner_texts() == ['5★'] + line and row(B).locator('.times').inner_text().strip() == '1★' and row(A).locator('.cooked-stars').count() == 0; row(A).evaluate("e=>e.scrollIntoView({block:'center'})"); p.screenshot(path=str(OUT / f'{tag}-groups-nocooked.png'))
    tab('All recipes'); assert row(A).locator('.all-recipes-meta').inner_text().startswith('5★ · '); tab('Groups'); group(); ev('()=>{showLastCooked=true;renderList()}' if not test else '(()=>{showLastCooked=true;renderList()})()'); wait(200)
    row(A).evaluate("e=>e.scrollIntoView({block:'center'})"); wait(200); p.screenshot(path=str(OUT / f'{tag}-groups.png'))
    row(A).locator('.group-recipe-toggle').tap(); wait(400); assert stars(A) == ['5★']; beside(A, 360); p.screenshot(path=str(OUT / f'{tag}-groups-open.png')); row(A).locator('.group-recipe-toggle').tap(); wait(300)
    tab('All recipes'); assert (stars(A), stars(B), stars(C), stars(D)) == (['5★'], ['1★'], [], []) and row(A).locator('.all-recipes-meta').inner_text().startswith('5★ · ')
    row(A).evaluate("e=>e.scrollIntoView({block:'center'})"); wait(200); p.screenshot(path=str(OUT / f'{tag}-all.png'))
    row(A).locator('.group-recipe-toggle').tap(); wait(400); assert stars(A) == ['5★'], stars(A); row(A).locator('.group-recipe-toggle').tap(); wait(300)
    for w in (320, 360): p.set_viewport_size({'width': w, 'height': 780}); wait(250); assert flat(w), w

    assert toggle('Cancel settings'); page(); tab('All recipes'); assert stars(A) == ['5★'], 'Cancel puts it back'
    assert toggle('Save settings'); page(); tab('All recipes'); assert stars(A) == stars(B) == []
    row(A).locator('.group-recipe-toggle').tap(); wait(400); assert stars(A) == ['5★'], 'an opened row shows all'; row(A).locator('.group-recipe-toggle').tap(); wait(300)
    p.locator('.master-sort-recipes').tap(); wait(300); p.get_by_text('Most stars first').tap(); wait(400); assert stars(A) == ['5★'], 'sorted by it, shown'
    p.locator('.master-sort-recipes').tap(); wait(300); p.get_by_text('A to Z').tap(); wait(400)
    tab('Groups'); group(); assert stars(A) == stars(B) == [] and row(A).locator('.times .time-segment').count() == len(line) and row(B).locator('.times').count() == 0
    p.reload(); wait(900); assert ev('showRatings') is False and ev("captureBackupStorage()")['mealRotationShowRatingsV1'] == 'false'
    assert toggle('Save settings') is False and ev('showRatings') is True
    assert not errors, errors; c.close(); print('PASS', name)


if __name__ == '__main__':
    srv = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(ROOT))); threading.Thread(target=srv.serve_forever, daemon=True).start()
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for n in ('index.html', 'meal-rotation-test.html'): run(b, f'http://127.0.0.1:{srv.server_port}/', n)
        b.close()
    srv.shutdown()
