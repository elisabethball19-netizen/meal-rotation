"""S446 (v1208, Elisabeth's yes 2027-01-01 7:56 AM Pacific): Tags in the bar for picked recipes, as in Smorgas Chored: shared tags are on, an added one goes on all,
an X takes it off all, tags only some have stay, one Undo. Both app files, 320 and 360px.
Run: python3 tests/v1208_bulk_tags_browser.py (shots in /tmp/v1208)"""
import json
import sys
import threading
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).resolve().parent))
from v1165_week_tabs_browser import Quiet, ROOT
OUT = Path('/tmp/v1208'); OUT.mkdir(exist_ok=True)
SEED = '''()=>{const g=meals.find(m=>m.cat&&m.rotation).cat,make=(n,name,labels)=>meals.push({...JSON.parse(JSON.stringify(meals[0])),id:900+n,name,cat:g,rotation:true,recipeStatus:'rotation',labels,linkGroup:undefined});
 make(1,'Chicken noodle soup with a very long name that wraps twice',['Sick','Soup']);make(2,'Rice porridge',['sick']);make(3,'Ginger tea',['Sick','Quick']);persist();return g}'''
OPEN = '''g=>{showTop=false;masterExpandedCategories.add(g);setMasterRecipeSectionOpen(g,'rotation',true);renderList()}'''


def run(b, base, name, width, text):
    test = name != 'index.html'; errors = []; tag = f'{name.split(".")[0]}-{width}'
    c = b.new_context(viewport={'width': width, 'height': 780}, device_scale_factor=2, is_mobile=True, has_touch=True, service_workers='block')
    p = c.new_page(); p.set_default_timeout(6000); p.on('pageerror', lambda e: errors.append(str(e)))
    if test: c.add_init_script("for(const [k,v] of Object.entries(%s))if(localStorage.getItem('mealRotationTestSandboxV1:'+k)===null)localStorage.setItem('mealRotationTestSandboxV1:'+k,v)" % json.dumps(run.sample))
    p.goto(base + name); p.wait_for_timeout(900)
    ev = (lambda code, arg=None: p.evaluate('([s,a])=>inApp(s,a)', [code, arg])) if test else p.evaluate
    if not test: ev('quickStartSampleWeek()'); p.wait_for_timeout(1000); run.sample = ev('captureBackupStorage()')
    no = p.get_by_text('Not now', exact=True)
    if no.count(): no.first.click()
    group = ev(SEED); ev(OPEN, group); ev("t=>{document.body.dataset.mealTextSize=t;document.documentElement.style.setProperty('--text-factor',t==='extra'?1.27:1)}", text); p.wait_for_timeout(400)
    fails = []; ok = lambda good, what: good or fails.append(f'{tag}: {what}')
    labels = lambda: ev("()=>[901,902,903].map(i=>(meals.find(m=>m.id===i).labels||[]).join(','))")
    bar, win = p.locator('#recipeBulkToolbar'), p.locator('.recipe-tag-dialog')
    pick = lambda *ids: [p.locator(f'.master-category-meal[data-meal-id="{i}"] .recipe-bulk-check input').first.click() or p.wait_for_timeout(150) for i in ids]
    tags = lambda: [x.replace('×', '').strip() for x in win.locator('.recipe-tag-dialog-chips .recipe-tag-chip').all_inner_texts()]

    def open_tags(*ids): pick(*ids); bar.get_by_label('Tags', exact=True).click(); p.wait_for_timeout(300)

    start = labels(); pick(901, 902, 903)
    words = [t.strip() for t in bar.locator('button span').all_inner_texts()]; ok(words == ['Move', 'Tags', 'Pause', 'Delete', 'Close'], f'bar {words}')
    box = bar.bounding_box(); ok(box['x'] >= 0 and box['x'] + box['width'] <= width, f'bar leaves the screen {box}')
    fits = lambda: ev("()=>{const r=[...document.querySelectorAll('#recipeBulkToolbar button')].map(b=>b.getBoundingClientRect());const bar=document.getElementById('recipeBulkToolbar');return bar.scrollWidth<=bar.clientWidth+1&&r.every((x,i)=>x.width>=38&&x.height>=44&&(!i||x.left>=r[i-1].right-.5)&&Math.abs(x.top-r[0].top)<1)}")
    ok(fits(), 'buttons overlap or are cut')
    p.screenshot(path=str(OUT / f'{tag}-bar.png'))
    bar.get_by_label('Tags', exact=True).click(); p.wait_for_timeout(300)
    ok(tags() == ['Sick'], f'shared {tags()}'); ok('Soup' in win.locator('.recipe-tag-note').inner_text() and 'Quick' in win.locator('.recipe-tag-note').inner_text(), 'note')
    p.screenshot(path=str(OUT / f'{tag}-window.png'))
    # X and Back change nothing and keep the picks
    win.get_by_label('Add tag Quick').click(); win.get_by_label('Cancel tags').click(); p.wait_for_timeout(300); ok(labels() == start and bar.count() == 1, 'Cancel')
    bar.get_by_label('Tags', exact=True).click(); p.wait_for_timeout(300); p.go_back(); p.wait_for_timeout(400); ok(win.count() == 0 and labels() == start and bar.count() == 1, 'Back')
    # add one some have, a new one, take off the shared one; a typed tag left in the box counts
    bar.get_by_label('Tags', exact=True).click(); p.wait_for_timeout(300); win.get_by_label('Add tag Quick').click(); win.get_by_label('Remove tag Sick').click(); win.locator('input').fill('  Comfort  food '); win.get_by_label('Save tags').click(); p.wait_for_timeout(500)
    ok(labels() == ['Soup,Quick,Comfort food', 'Quick,Comfort food', 'Quick,Comfort food'], f'saved {labels()}'); ok(win.count() == 0 and bar.count() == 0, 'still open')
    ok('Tags saved for 3 recipes' in p.locator('.serving-undo-toast').inner_text(), 'toast'); p.screenshot(path=str(OUT / f'{tag}-saved.png'))
    p.locator('.serving-undo-toast .toast-undo').click(); p.wait_for_timeout(500); ok(labels() == start, f'Undo {labels()}'); ok('Comfort food' not in ev('()=>allRecipeLabels()'), 'new tag stays after Undo')
    p.locator('#redo').evaluate('e=>e.click()'); p.wait_for_timeout(400); ok(labels()[1] == 'Quick,Comfort food', 'Redo')
    p.reload(); p.wait_for_timeout(1000); ok(labels()[1] == 'Quick,Comfort food', 'after a reload')
    ev(OPEN, group); p.wait_for_timeout(300)
    # one recipe; saving without a change says nothing; a tag nobody has any more is gone
    open_tags(902); ok(tags() == ['Quick', 'Comfort food'] and not win.locator('.recipe-tag-note').is_visible(), 'one recipe'); win.get_by_label('Save tags').click(); p.wait_for_timeout(300); ok(p.locator('.serving-undo-toast').count() == 0, 'message without a change')
    pick(901, 903); bar.get_by_label('Tags', exact=True).click(); p.wait_for_timeout(300); win.get_by_label('Remove tag Comfort food').click(); win.get_by_label('Save tags').click(); p.wait_for_timeout(400)
    ok('Comfort food' not in ev('()=>allRecipeLabels()'), 'unused tag still offered')
    # paused recipes: Resume is the longest word in the bar
    ev("()=>{for(const m of meals)if(m.id>900){m.rotation=false;m.recipeStatus='up-next'}persist()}"); ev(OPEN.replace("'rotation'", "'up-next'"), group); p.wait_for_timeout(300); pick(902); ok(bar.get_by_label('Resume', exact=True).count() == 1 and fits(), 'Resume bar')
    c.close(); return fails + [f'{tag}: {e}' for e in errors]


if __name__ == '__main__':
    server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(ROOT))); threading.Thread(target=server.serve_forever, daemon=True).start()
    bad = []
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for width, text in ((360, 'normal'), (320, 'extra')):
            for name in ('index.html', 'meal-rotation-test.html'): bad += run(b, f'http://127.0.0.1:{server.server_port}/', name, width, text)
        b.close()
    print('\n'.join(map(str, bad)) or 'PASS'); sys.exit(bool(bad))
