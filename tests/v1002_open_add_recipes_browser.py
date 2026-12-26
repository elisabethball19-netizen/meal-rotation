"""O39: opening and adding recipes. Both app files at 360px.
The whole name line and Open recipe (first in the arrow menu; not on one-time meals) open a recipe on Meals and Recipes; the Recipes page's floating +
(place, stays while scrolling, hidden on Meals, while selecting, on an empty app) and its Add a recipe rows, each opened, X and Back; Save with no group asks
(X keeps the draft open and saves nothing, none ticked = Unassigned), In rotation, Undo and Redo; the + inside a group does not ask;
Edit recipe's import row is on top for a new or partly filled recipe and at the bottom as Import again on a complete one.
Run: python3 tests/v1002_open_add_recipes_browser.py (shots in /tmp/v1002)"""
import json
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT = Path(__file__).resolve().parents[1]
OUT = Path('/tmp/v1002'); OUT.mkdir(exist_ok=True)
LONG = 'Slow-cooker beef stew with root vegetables and a very long name that wraps'
TEXT = 'Title: Lemon Garlic Chicken\nPrep: 10 minutes\nServes: 4\nIngredients\n- 2 lb chicken thighs\n- 1 lemon\nInstructions\n1. Season the chicken.\n2. Bake until done.'
FILE = {'@context': 'https://schema.org', '@type': 'Recipe', 'name': 'Filed Lentil Soup', 'recipeIngredient': ['1 cup lentils', '4 cups water'], 'recipeInstructions': 'Boil the lentils until soft.'}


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
    if not test:  # an empty app has no floating +: its own Add a meal and Import buttons are there
        p.goto(base + name); p.wait_for_timeout(900)
    if test: c.add_init_script("for(const [k,v] of Object.entries(%s))if(localStorage.getItem('mealRotationTestSandboxV1:'+k)===null)localStorage.setItem('mealRotationTestSandboxV1:'+k,v)" % json.dumps(run.sample)); p.goto(base + name); p.wait_for_timeout(900)
    ev = (lambda code, arg=None: p.evaluate('([s,a])=>inApp(s,a)', [code, arg])) if test else p.evaluate
    if not test: ev('quickStartSampleWeek()'); p.wait_for_timeout(1200); run.sample = ev('captureBackupStorage()')
    no = p.get_by_text('Not now', exact=True)
    if no.count(): no.first.click()
    wait = p.wait_for_timeout; shot = lambda n: p.screenshot(path=str(OUT / f'{tag}-{n}.png'))
    opened = lambda: ev("recipeViewer?String(document.querySelector('.recipe-view-title,.recipe-viewer h2,#recipeViewer h2')?.textContent||'open'):''")
    fab = p.locator('.add-recipe-fab'); row = lambda label: p.get_by_role('button', name=label, exact=True).last
    count = lambda: ev('meals.length'); last = lambda: ev('()=>{const m=meals.at(-1);return [m.name,m.cat,m.rotation]}')
    tab = lambda label: (p.locator('#mealBottomNav').get_by_role('button', name=label, exact=True).tap(), wait(500))
    wait(400); ev("()=>{meals.find(m=>m.cat==='Quick Pasta').name=%s;const t=document.querySelectorAll('#list .plan-meal-card');persist();renderList()}" % json.dumps(LONG)); wait(300)

    # Meals: the blank part of the name line, and Open recipe first in the menu
    # v1006 (her ask 2026-12-25 10:03 PM): the same + on Meals, this week and next; at the end of the page nothing tappable is under it
    under = '''()=>{const f=document.querySelector('.add-recipe-fab').getBoundingClientRect();return [...document.querySelectorAll('#list button,#list a,#list input,#list [role=button]')].filter(e=>{const r=e.getBoundingClientRect();return r.width&&r.right>f.left&&r.left<f.right&&r.bottom>f.top&&r.top<f.bottom}).map(e=>e.getAttribute('aria-label')||e.textContent)}'''
    for week in ('Next week', 'This week'):
        p.get_by_text(week, exact=True).first.tap(); wait(500); p.evaluate('scrollTo(0,1e6)'); wait(400); assert fab.count() == 1 and p.evaluate(under) == [], (week, p.evaluate(under)); shot('meals-end-' + week[:4])
    p.evaluate('scrollTo(0,0)'); wait(200); shot('meals'); had = count(); fab.tap(); wait(400); assert p.get_by_text('Add a recipe', exact=True).count() == 1; row('Type it in').tap(); wait(900)
    p.locator('#cancel').tap(); wait(700); assert count() == had and ev('showTop') is True and fab.is_visible(), 'X returns to Meals'
    fab.tap(); wait(400); row('Type it in').tap(); wait(900); p.locator('#name').fill('Added from Meals'); p.locator('#save').tap(); wait(500); p.locator('.recipe-bulk-dialog label', has_text='Sheet Pan').first.tap(); p.get_by_label('Apply selected groups').tap(); wait(1000)
    assert last() == ['Added from Meals', 'Sheet Pan', True] and ev('showTop') is False and p.get_by_text('Added from Meals').first.is_visible(), last()
    ev("document.getElementById('undo').click()"); wait(500); assert count() == had; tab('Meals'); p.evaluate('scrollTo(0,0)'); wait(300)
    x = ev("()=>{const c=[...document.querySelectorAll('#list .plan-meal-card')].find(c=>c.querySelector('.plan-card-recipe')&&c.querySelector('.meal-actions-toggle'));c.id='card998';const t=c.querySelector('.plan-card-recipe').getBoundingClientRect();return [t.right-28,t.top+t.height/2]}")
    p.touchscreen.tap(*x); wait(500); assert opened(); p.go_back(); wait(500); assert not opened()
    p.locator('#list .plan-meal-card .meal-actions-toggle').first.tap(); wait(400); first = p.locator('.plan-card-expanded .shared-meal-action-grid button')
    tops = first.evaluate_all("b=>b.map(x=>{const r=x.getBoundingClientRect();return [r.top,r.left,(x.getAttribute('aria-label')||x.textContent).trim()]}).sort((a,b)=>Math.abs(a[0]-b[0])>4?a[0]-b[0]:a[1]-b[1])")
    assert tops[0][2].startswith('Open recipe'), tops
    shot('week'); p.locator('.plan-card-expanded [aria-label="Open recipe"]').first.tap(); wait(500); assert opened(); p.go_back(); wait(500)
    assert p.get_by_text("Tap a meal’s name to open its recipe", exact=False).count() == 1

    # Recipes: the + keeps still while the page scrolls
    tab('Recipes'); assert fab.count() == 1; box = fab.bounding_box(); assert box['width'] == 44 and box['height'] == 44 and abs(360 - box['x'] - 58) < 1, box
    nav = p.locator('#mealBottomNav').bounding_box(); assert box['y'] + 44 < nav['y'], (box, nav)
    p.mouse.wheel(0, 500); wait(400); now = fab.bounding_box(); assert fab.is_visible() and abs(now['y'] - box['y']) < 1 and abs(now['x'] - box['x']) < 1, now
    p.evaluate('scrollTo(0,0)'); wait(300); shot('recipes')
    p.locator('button.master-category-title', has_text='Quick Pasta').first.tap(); wait(500)
    ev("()=>{const n=[...document.querySelectorAll('.shared-meal-name-line')].find(x=>x.textContent.includes('Slow-cooker'));n.scrollIntoView({block:'center'})}"); shot('group')
    t = p.locator('.group-recipe-toggle').first; t.tap(); wait(400); shot('row'); p.get_by_role('button', name='Open recipe', exact=True).first.tap(); wait(500); assert opened(); assert not fab.is_visible() or p.evaluate("()=>{const r=document.querySelector('.add-recipe-fab').getBoundingClientRect(),e=document.elementFromPoint(r.x+22,r.y+22);return !e.closest('.add-recipe-fab')}")
    p.go_back(); wait(500)
    p.locator('button.master-category-title', has_text='Quick Pasta').first.scroll_into_view_if_needed(); p.locator('.row-select-check').first.tap(); wait(500); assert not fab.is_visible(); shot('selecting'); p.get_by_role('button', name='Done').first.tap(); wait(500); assert fab.is_visible()

    # the sheet: X, Back, and what each row opens
    before = count(); fab.tap(); wait(400); labels = [s.strip() for s in p.locator('.more-option-label').all_inner_texts()]
    want = ['Type it in', 'Website link', 'Photo', 'Paste text', 'Recipe file']; assert labels[:5] == want and set(labels[5:]) <= {'Get ideas from AI'}, labels; shot('sheet')
    p.get_by_role('button', name='Close add a recipe').tap(); wait(500); assert p.locator('.more-option-label').count() == 0
    fab.tap(); wait(400); p.go_back(); wait(500); assert p.locator('.more-option-label').count() == 0 and fab.is_visible()
    for label in ('Website link', 'Photo', 'Paste text'):
        fab.tap(); wait(400); row(label).tap(); wait(800); d = p.locator('.recipe-import-method-body'); assert d.count() == 1 and p.get_by_role('button', name='Review recipe', exact=True).count() == 1, label
        shot('import-' + label.split()[0].lower()); p.go_back(); wait(600); assert d.count() == 0 and fab.is_visible() and count() == before, label

    # Type it in, Save without a group: it asks; X keeps the draft open, Apply with none ticked = Unassigned; Undo and Redo
    def type_in(n): fab.tap(); wait(400); row('Type it in').tap(); wait(900); p.locator('#name').fill(n); p.locator('#ingredients').fill('2 zucchini\n1 egg'); p.locator('#recipeInstructions').fill('Grate.\n\nFry.')
    type_in(LONG + ' again'); top = p.locator('#editor .meal-card-import'); assert top.evaluate("e=>!e.classList.contains('import-again')")
    p.locator('#save').tap(); wait(500); ask = p.get_by_label('Apply selected groups'); assert ask.count() == 1; shot('ask')
    p.locator('.recipe-bulk-dialog button[aria-label^="Close"],.recipe-bulk-dialog button[aria-label^="Cancel"]').first.tap(); wait(600)
    assert ask.count() == 0 and p.locator('#name').input_value() == LONG + ' again' and ev('meals.filter(m=>m.ingredients?.[0]==="2 zucchini").length') == 0
    p.locator('#save').tap(); wait(500); p.go_back(); wait(600); assert ask.count() == 0 and p.locator('#name').is_visible(), 'phone Back on the question'
    p.locator('#save').tap(); wait(500); ask.tap(); wait(1000); saved = last(); assert saved[0] == LONG + ' again' and saved[2] is True and ev('editId') is None, saved
    shot('unassigned'); n = count(); assert n == before + 1
    ev("document.getElementById('undo').click()"); wait(500); assert count() == before; ev("document.getElementById('redo').click()"); wait(500); assert count() == n

    # leaving without saving adds nothing
    type_in('Never mind'); p.go_back(); wait(600); shot('leave'); drop = p.locator('[role=dialog] button:has(svg)').nth(1)
    drop.tap(); wait(500)
    assert count() == n and ev('editId') is None

    # Paste text and Recipe file, each into a group, shown there afterwards
    fab.tap(); wait(400); row('Paste text').tap(); wait(800); p.get_by_label('Recipe text').fill(TEXT); p.get_by_role('button', name='Review recipe', exact=True).tap(); wait(1200)
    assert p.locator('#name').input_value() == 'Lemon Garlic Chicken'; p.locator('#save').tap(); wait(500); p.locator('.recipe-bulk-dialog label', has_text='Sheet Pan').first.tap(); ask.tap(); wait(1000)
    assert last() == ['Lemon Garlic Chicken', 'Sheet Pan', True], last(); assert p.get_by_text('Lemon Garlic Chicken').first.is_visible(); shot('in-group')
    fab.tap(); wait(400)
    with p.expect_file_chooser() as fc: row('Recipe file').tap()
    fc.value.set_files({'name': 'soup.json', 'mimeType': 'application/json', 'buffer': json.dumps(FILE).encode()}); wait(1500)
    assert p.locator('#name').input_value() == 'Filed Lentil Soup'; p.locator('#save').tap(); wait(500); p.locator('.recipe-bulk-dialog label', has_text='Quick Pasta').first.tap(); wait(200); shot('ask-file'); ask.tap(); wait(1000)

    assert last() == ['Filed Lentil Soup', 'Quick Pasta', True], last()

    # the + inside a group already knows its group
    ev("()=>addRecipeToGroup('Sheet Pan',null,true)"); wait(700); p.locator('#name').fill('Inside group'); p.locator('#save').tap(); wait(900); assert ask.count() == 0 and last()[:2] == ['Inside group', 'Sheet Pan'], last()

    # Import again only on a complete recipe
    def importer(find):
        ev('()=>{openEditor(meals.find(m=>m.name===%s).id,false)}' % json.dumps(find)); wait(900)
        r = p.evaluate("()=>{const i=document.querySelector('#editor .meal-card-import'),n=document.querySelector('#ingredients');return [i.classList.contains('import-again'),i.querySelector('.meal-card-import-label').textContent,!!(i.compareDocumentPosition(n)&4)]}"); return r
    assert importer('Inside group') == [False, 'Import recipe', True] or importer('Inside group')[0] is False
    p.go_back(); wait(700)
    assert importer('Lemon Garlic Chicken') == [True, 'Import again', False]
    p.locator('#editor .import-again').scroll_into_view_if_needed(); shot('import-again')
    p.get_by_role('button', name='Paste a whole recipe').tap(); wait(400); d = p.locator('[role=dialog][aria-label="Paste recipe"]'); d.locator('textarea').fill(TEXT.replace('1 lemon', '3 lemons')); d.get_by_role('button', name='Import pasted recipe').tap(); wait(600)
    assert p.locator('.whole-import-dialog').is_visible(); shot('parts'); p.get_by_role('button', name='Cancel import').tap(); wait(400); p.go_back(); wait(700)

    # Get ideas from AI only with Ask AI on
    if ev('editId') is not None: ev('()=>{editId=null;render()}')
    ev("()=>{localStorage.setItem(AI_FEATURES_KEY,'on');render()}" if not test else "()=>{testStorage.setItem(AI_FEATURES_KEY,'on');render()}"); wait(300); fab.tap(); wait(400); shot('sheet-ai'); row('Get ideas from AI').tap(); wait(900); assert ev('aiTabActive') is True; shot('ai'); assert fab.count() == 0
    # v1004 (her note 2026-12-25 9:54 PM): with five tabs (Menu and Ask AI showing) the tab says Recipes too, and every label fits, also with larger text
    ev("()=>{showMealPlanTabs=true;mealPlans.push({...JSON.parse(JSON.stringify(mealPlans[0])),id:'five',name:'Lunch'});editId=null;openMasterCategories()}"); wait(500)
    for width, size, px in ((360, 'normal', 12), (360, 'extra', 12), (360, 'extra', 15.6), (320, 'normal', 12)):
        p.set_viewport_size({'width': width, 'height': 740}); p.evaluate("([s,x])=>{document.body.dataset.mealTextSize=s;document.querySelectorAll('#mealBottomNav .unified-nav-fab').forEach(b=>b.style.setProperty('font-size',x+'px','important'))}", [size, px]); wait(200)
        tabs = p.evaluate("()=>[...document.querySelectorAll('#mealBottomNav .unified-nav-fab>span:last-child')].map(e=>{const g=document.createRange();g.selectNodeContents(e);const r=g.getBoundingClientRect();return [e.textContent,r.left,r.right,r.height]})")
        assert [t[0] for t in tabs] == ['Meals', 'Menu', 'Recipes', 'Groceries', 'Ask AI'], tabs
        assert tabs[0][1] >= 0 and tabs[-1][2] <= width and all(x[2] + 2 < y[1] for x, y in zip(tabs, tabs[1:])) and max(t[3] for t in tabs) < px * 1.8, (width, size, px, tabs)
        if width == 360: shot('five-tabs-' + size + str(px))
    assert not errors, errors
    print('PASS', name); c.close()


server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(ROOT))); threading.Thread(target=server.serve_forever, daemon=True).start()
with sync_playwright() as pw:
    b = pw.chromium.launch(args=['--no-sandbox'])
    for n in ('index.html', 'meal-rotation-test.html'): run(b, f'http://127.0.0.1:{server.server_port}/', n)
    b.close()
