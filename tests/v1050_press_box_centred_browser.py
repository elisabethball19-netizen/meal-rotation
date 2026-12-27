"""v1050 (S323): the green press box is centred on its icon in every row of meal actions. Both app files, labels on and off, at 360 and 320px:
the week card, a recipe on the Recipes page and a side in each; icon and label level with each other; the box shows while pressed and is gone after a tap,
a long press, and Edit recipe opened and closed. Run: python3 tests/v1050_press_box_centred_browser.py (shots in /tmp/v1050)"""
import sys
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402
OUT = Path('/tmp/v1050'); OUT.mkdir(parents=True, exist_ok=True)
sb.fixture.HOOK += r'''window.pb={setup:()=>{const plan=mealPlans.find(p=>p.id===activePlanId)||mealPlans[0];const main=meals.find(m=>getDisplayedWeekdayMealsForPlan(plan).some(x=>x.meal.id===m.id&&x.linkedTo==null));const sd={id:id++,name:'Salsa Roja',cat:cats.find(c=>c!==cats[0])||cats[0],rotation:false,ingredients:['4 tomatoes'],instructions:[]};meals.push(sd);main.linkedMealIds=[sd.id];persist();showTop=true;allMealsActive=false;groceryTabActive=false;aiTabActive=false;render();return [main.name,main.cat]},
 set:v=>{(typeof testStorage!=='undefined'?testStorage:localStorage).setItem(ACTION_LABELS_KEY,v);applyActionLabels()}};'''
MEASURE = """()=>[...document.querySelectorAll('.shared-meal-action-grid button')].filter(b=>b.offsetParent&&b.querySelector('svg')).map(b=>{const m=r=>[r.left+r.width/2,r.top+r.height/2],r=m(b.getBoundingClientRect()),i=m(b.querySelector('svg').getBoundingClientRect()),t=[...b.querySelectorAll('span')].find(s=>s.offsetParent&&s.textContent.trim());
 const lines=t?Math.round(t.getBoundingClientRect().height/parseFloat(getComputedStyle(t).lineHeight)||1):0;
 return {name:b.getAttribute('aria-label')||b.textContent,side:!!b.closest('.side-action-grid'),dx:i[0]-r[0],dy:i[1]-r[1],text:t?m(t.getBoundingClientRect())[1]-i[1]:null,lines}})"""


def check(p, tag, icons_only, sides):
    got = p.evaluate(MEASURE); assert len(got) >= 8 and any(g['side'] for g in got) == sides, (tag, got)
    for g in got:
        assert abs(g['dy']) <= .6, (tag, g)
        if icons_only: assert abs(g['dx']) <= .6 and g['text'] is None, (tag, g)
        else: assert abs(g['text']) <= 1, (tag, g)
    print(tag, len(got), 'centred', 'wrapped labels: %d' % sum(g['lines'] > 1 for g in got)); p.screenshot(path=str(OUT / f'{tag}.png'))


def press(p, cdp, button, tag):
    """The green is gone after a tap that opens Edit recipe, after closing it, and after a hold; plus a picture of the pressed pencil."""
    active = lambda: p.evaluate("()=>[...document.querySelectorAll('.shared-meal-action-grid button')].filter(b=>getComputedStyle(b).boxShadow!=='none').map(b=>b.getAttribute('aria-label'))")
    editing = lambda: p.evaluate("()=>!!document.querySelector('#editor')?.firstElementChild")
    button.tap(); p.wait_for_timeout(900); assert editing() and not active(), (tag, active())
    p.go_back(); p.wait_for_timeout(900); assert not editing() and not active(), (tag, active())
    if not button.count(): p.locator('.group-recipe-toggle').first.tap(); p.wait_for_timeout(500)  # Edit recipe closes the row's icons
    button.scroll_into_view_if_needed(); b = button.bounding_box()
    cdp.send('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': [{'x': b['x'] + b['width'] / 2, 'y': b['y'] + b['height'] / 2}]}); p.wait_for_timeout(1000)
    cdp.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []}); p.wait_for_timeout(900); assert not active(), (tag, 'hold', active())
    cdp.send('DOM.enable'); cdp.send('CSS.enable'); root = cdp.send('DOM.getDocument')['root']['nodeId']; button.evaluate("e=>e.id='pressed-one'")
    node = cdp.send('DOM.querySelector', {'nodeId': root, 'selector': '#pressed-one'})['nodeId']; cdp.send('CSS.forcePseudoState', {'nodeId': node, 'forcedPseudoClasses': ['active']})
    p.wait_for_timeout(200); assert len(active()) == 1; p.screenshot(path=str(OUT / f'pressed-{tag}.png')); print(tag, 'green shows while pressed, gone after tap, close and hold')


def run(b, name):
    base = name.split('.')[0]; c, p, errors, prefix = sb.open_page(b, name); p.set_default_timeout(6000)
    main, group = p.evaluate('pb.setup()'); p.wait_for_timeout(600)
    for page in ('week', 'recipes'):
        if page == 'recipes':
            p.screenshot(path=str(OUT / 'nav.png')); p.locator('#mealBottomNav button', has_text='Recipes').click(); p.wait_for_timeout(500)
            p.locator('button.master-category-title', has_text=group).first.click(); p.wait_for_timeout(500)
            scope = p.locator('.master-category-meal').filter(has_text=main).first
            scope.locator('.group-recipe-toggle').first.click()
        else:
            scope = p.locator('.plan-meal-card').filter(has_text='Salsa Roja').first
            scope.locator('.meal-actions-toggle').first.click()
        p.wait_for_timeout(500); side = p.locator('.inline-side-row', has_text='Salsa Roja').first
        side.locator('.side-arrow-toggle').first.evaluate('e=>e.click()'); p.wait_for_timeout(500)
        for labels in ('off', 'on'):
            p.evaluate('v=>pb.set(v)', labels)
            for width in (320, 360):
                p.set_viewport_size({'width': width, 'height': 780}); p.wait_for_timeout(250)
                p.locator('.shared-meal-action-grid:visible').first.evaluate("e=>e.scrollIntoView({block:'center'})")
                check(p, f'{base}-{page}-labels-{labels}-{width}', labels == 'off', True)
    assert not errors, errors; c.close()


def run_press(b, base):  # a real touch screen (the shared fixture has none), sample recipes
    c = b.new_context(viewport={'width': 360, 'height': 780}, device_scale_factor=2, is_mobile=True, has_touch=True, service_workers='block'); p = c.new_page(); p.set_default_timeout(6000)
    p.goto(base + 'index.html'); p.wait_for_timeout(900); p.evaluate("()=>{quickStartSampleWeek();localStorage.setItem(ACTION_LABELS_KEY,'off');applyActionLabels()}"); p.wait_for_timeout(1000)
    no = p.get_by_text('Not now', exact=True)
    if no.count(): no.first.tap()
    cdp = c.new_cdp_session(p); p.locator('#list .plan-meal-card .meal-actions-toggle').first.tap(); p.wait_for_timeout(500)
    edit = p.locator('.shared-meal-action-grid:visible [aria-label^="Edit recipe"]').first; press(p, cdp, edit, 'week')
    p.locator('#mealBottomNav').get_by_role('button', name='Recipes', exact=True).tap(); p.wait_for_timeout(500)
    p.locator('button.master-category-title', has_text='Quick Pasta').first.tap(); p.wait_for_timeout(500); p.locator('.group-recipe-toggle').first.tap(); p.wait_for_timeout(500)
    press(p, cdp, edit, 'recipes'); c.close()


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a): pass


server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(Path(__file__).resolve().parents[1]))); threading.Thread(target=server.serve_forever, daemon=True).start()
with sync_playwright() as pw:
    b = pw.chromium.launch(); run_press(b, f'http://127.0.0.1:{server.server_port}/')
    for n in ('index.html', 'meal-rotation-test.html'): run(b, n)
    b.close()
print('PASS v1050')
