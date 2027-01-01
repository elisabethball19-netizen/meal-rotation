"""S441 (v1196, Elisabeth 2026-12-31 9:17 PM Pacific: 'this list is frozen. I can't scroll'): a long saved menu and the other saved menu windows scroll with a real
finger drag that starts on a name, an arrow, a gap or a heading, and Use this menu is in sight without scrolling. Both app files.
Run: python3 tests/v1196_menu_scroll_browser.py (shots in /tmp/v1196)"""
import json
import sys
import threading
from datetime import datetime, timezone
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).resolve().parent))
from v1165_week_tabs_browser import Quiet, ROOT
OUT = Path('/tmp/v1196'); OUT.mkdir(exist_ok=True)
SEED = '''()=>{const items=[],trip=[];for(let n=1;n<=12;n++){meals.push({...JSON.parse(JSON.stringify(meals[0])),id:900+n,name:'Soup number '+n,cat:meals[0].cat,rotation:true,recipeStatus:'rotation'});items.push({...menuItemFrom(meals.at(-1),0,activePlanId)})}persist();
 changeEventMenus(v=>{putEventMenu(v,{id:'m1',name:'Sick days',byDay:false,days:0,items,trip});putEventMenu(v,{id:'m2',name:'Camping',byDay:true,days:12,items:items.map((x,i)=>({...x,id:'c'+i,day:i+1})),trip})});renderList()}'''
# the nearest box that is showing more than fits
SCROLLER = '''sel=>{for(let e=[...document.querySelectorAll(sel)].at(-1);e;e=e.parentElement)if(e.scrollHeight>e.clientHeight+4&&/auto|scroll/.test(getComputedStyle(e).overflowY))return e;return null}'''


def run(b, base, name, size):
    test = name != 'index.html'; errors = []
    c = b.new_context(viewport=size, device_scale_factor=2, is_mobile=True, has_touch=True, service_workers='block', timezone_id='America/Boise')
    p = c.new_page(); p.set_default_timeout(5000); p.on('pageerror', lambda e: errors.append(str(e))); cdp = c.new_cdp_session(p)
    p.clock.install(time=datetime(2026, 12, 31, 19, tzinfo=timezone.utc))
    c.add_init_script("""for(const k of ["","mealRotationTestSandboxV1:"])localStorage.setItem(k+"mealRotationBackupNudgeV1",'{"first":"2026-12-25","asked":"2027-12-31"}')""")
    if test: c.add_init_script("for(const [k,v] of Object.entries(%s))if(localStorage.getItem('mealRotationTestSandboxV1:'+k)===null)localStorage.setItem('mealRotationTestSandboxV1:'+k,v)" % json.dumps(run.sample))
    p.goto(base + name); p.wait_for_timeout(900)
    ev = (lambda code, arg=None: p.evaluate('([s,a])=>inApp(s,a)', [code, arg])) if test else p.evaluate
    if not test: ev('quickStartSampleWeek()'); p.wait_for_timeout(1200); run.sample = ev('captureBackupStorage()')
    no = p.get_by_text('Not now', exact=True)
    if no.count(): no.first.click()
    ev(SEED); p.wait_for_timeout(300)
    top = lambda sel: ev(f"sel=>({SCROLLER})(sel)?.scrollTop??-1", sel)

    room = lambda sel: ev(f"sel=>{{const e=({SCROLLER})(sel);return e?e.scrollHeight-e.clientHeight:99}}", sel)

    def swipe(x, y, dy):
        cdp.send('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': [{'x': x, 'y': y}]})
        for n in range(1, 9): cdp.send('Input.dispatchTouchEvent', {'type': 'touchMove', 'touchPoints': [{'x': x, 'y': y + dy * n / 8}]}); p.wait_for_timeout(16)
        cdp.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []}); p.wait_for_timeout(250)

    def scrolls(label, sel, starts):
        bad = []
        if top(sel) < 0:  # nothing scrolls: fine only while nothing is cut off
            if ev("sel=>{for(let e=document.querySelector(sel);e&&e!==document.body;e=e.parentElement)if(getComputedStyle(e).overflowY==='hidden'&&e.scrollHeight>e.clientHeight+4)return true;return false}", sel): fails.append((name, size['width'], label, 'cut off'))
            return
        for what, start, pos in starts:
            ev(f"sel=>{{const e=({SCROLLER})(sel);if(e)e.scrollTop=0}}", sel); p.wait_for_timeout(60)
            box = p.locator(start).first.bounding_box(); x, y = box['x'] + box['width'] * pos[0], box['y'] + box['height'] * pos[1]
            before = top(sel); swipe(x, y, -180)
            if top(sel) < before + min(60, room(sel) - 2): bad.append((what, before, top(sel)))
        if bad: fails.append((name, size['width'], label, bad))
    fails = []
    for menu in ('m1', 'm2'):
        ev("id=>{openEventMenu(eventMenus().find(m=>m.id===id))}", menu); p.wait_for_timeout(250)
        use = p.locator('.event-menu-dialog .event-menu-use'); seen = use.count() and use.bounding_box()
        foot = p.locator('.event-menu-dialog>.meal-unified-actions').bounding_box()
        if not seen or seen['y'] + seen['height'] > foot['y'] + 1: fails.append((name, menu, 'Use this menu is not in sight'))
        p.screenshot(path=str(OUT / f'{name.split(".")[0]}-{menu}-{size["width"]}.png'))
        row = '.event-menu-dialog .plan-ahead-item:nth-child(6)'
        scrolls(menu, '.event-menu-rows', [('name', row + ' .plan-span-name', (.3, .5)), ('arrow', row + ' .plan-ahead-chevron', (.5, .5)), ('gap', row, (.99, .98)), ('name field', '.event-menu-dialog .plan-name-field', (.5, .5)), ('switch', '.event-menu-dialog .trip-cooks', (.8, .5))] if size['height'] > 700 else [('name', '.event-menu-dialog .plan-ahead-item:nth-child(2) .plan-span-name', (.3, .5))])
        p.locator('.event-menu-dialog').get_by_text('Add a meal', exact=True).click(); p.wait_for_timeout(300)
        scrolls('Add a meal', '.serving-add-results', [('row', '.serving-add-results>*:nth-child(3)', (.4, .5)), ('edge', '.serving-add-results>*:nth-child(3)', (.97, .5))])
        p.locator('.serving-add-dialog').get_by_label('Cancel', exact=True).last.click(); p.wait_for_timeout(200)
        p.locator('.event-menu-dialog').get_by_label('Cancel', exact=True).click(); p.wait_for_timeout(200)
    # the saved menus on one day, and in Change meal
    for label, opener, sel in (('one day', "()=>{openPlanMealPicker(activePlanId,'2027-01-05',[],()=>{})}", '.plan-meal-picker'), ('Change meal', "()=>{const e=recipePlanEntries(activePlanId)[2];openWeekdayMealChooser(e.day,e.cat,e.meal)}", '.weekday-meal-picker')):
        ev(opener); p.wait_for_timeout(250); p.locator(sel + ' .event-menu-choices .master-category-title').first.click(); p.wait_for_timeout(250)
        scrolls(label, sel + ' .event-menu-choices', [('title', sel + ' .event-menu-choices .master-category-title', (.5, .5)), ('meal', sel + ' .event-menu-choices .weekday-meal-choice >> nth=2', (.4, .5))])
        p.screenshot(path=str(OUT / f'{name.split(".")[0]}-{label.replace(" ", "-")}.png'))
        p.keyboard.press('Escape'); p.wait_for_timeout(200)
        if p.locator(sel).count(): p.locator(sel).get_by_label('Cancel', exact=True).last.click(); p.wait_for_timeout(200)
    ev("()=>{openPlanAheadDialog()}"); p.wait_for_timeout(300)
    if top('.plan-ahead-dialog .plan-ahead-section') >= 0: scrolls('Plan ahead', '.plan-ahead-dialog .plan-ahead-section', [('heading', '.plan-ahead-dialog .plan-ahead-section h4', (.1, .5))])
    c.close(); return fails + errors


if __name__ == '__main__':
    server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(ROOT))); threading.Thread(target=server.serve_forever, daemon=True).start()
    bad = []
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for name in ('index.html', 'meal-rotation-test.html'):
            for size in ({'width': 360, 'height': 780}, {'width': 412, 'height': 820}): bad += run(b, f'http://127.0.0.1:{server.server_port}/', name, size)
        b.close()
    print('\n'.join(map(str, bad)) or 'PASS'); sys.exit(bool(bad))
