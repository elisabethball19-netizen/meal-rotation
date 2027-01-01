"""S441 (v1196, Elisabeth 2026-12-31 9:17 PM Pacific: 'this list is frozen. I can't scroll'): a long saved menu and the other saved menu windows scroll with a real
finger drag that starts on a name, an arrow, a gap or a heading. Since O61 (v1206): using a menu and changing one are two windows, and Change meal has the filter. Both app files.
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
SEED = '''()=>{const items=[],trip=[];for(let n=1;n<=12;n++){meals.push({...JSON.parse(JSON.stringify(meals[0])),id:900+n,name:'Soup number '+n,cat:meals[0].cat,rotation:true,recipeStatus:'rotation',labels:['sick']});items.push({...menuItemFrom(meals.at(-1),0,activePlanId)})}persist();
 changeEventMenus(v=>{putEventMenu(v,{id:'m2',name:'Camping',byDay:true,days:12,items:items.map((x,i)=>({...x,id:'c'+i,day:i+1})),trip})});renderList()}'''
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
    ev("()=>{openUseMenu(eventMenus()[0],{use:()=>false})}"); p.wait_for_timeout(250); p.screenshot(path=str(OUT / f'{name.split(".")[0]}-use-{size["width"]}.png'))
    scrolls('use', '.event-menu-ticks', [('name', '.event-menu-ticks>*:nth-child(5) .serving-tick-name', (.3, .5)), ('tick', '.event-menu-ticks>*:nth-child(5) input', (.5, .5)), ('day', '.event-menu-ticks>*:nth-child(5) small', (.5, .5)), ('date', '.event-menu-when', (.5, .5)), ('heading', '.event-menu-use strong', (.3, .5))])
    p.get_by_label('Change this menu').click(); p.wait_for_timeout(250); row = '.event-menu-dialog .plan-ahead-item:nth-child(6)'
    scrolls('change', '.event-menu-rows', [('name', row + ' .plan-span-name', (.3, .5)), ('day', row + ' .menu-day-chip', (.5, .5)), ('arrow', row + ' .plan-ahead-chevron', (.5, .5)), ('gap', row, (.99, .98)), ('name field', '.event-menu-dialog .plan-name-field', (.5, .5))])
    p.locator('.event-menu-dialog').get_by_text('Add a meal', exact=True).click(); p.wait_for_timeout(300)
    scrolls('Add a meal', '.serving-add-results', [('row', '.serving-add-results>*:nth-child(3)', (.4, .5)), ('edge', '.serving-add-results>*:nth-child(3)', (.97, .5))])
    p.locator('.serving-add-dialog').get_by_label('Cancel', exact=True).last.click(); p.wait_for_timeout(200)
    for box in ('.event-menu-dialog', '.event-menu-use'): p.locator(box).get_by_label('Cancel', exact=True).click(); p.wait_for_timeout(200)
    # the filter's list on one day of Plan ahead, and in Change meal
    for label, opener, sel, rows in (('one day', "()=>{openPlanMealPicker(activePlanId,'2027-01-05',[],()=>{})}", '.plan-meal-picker', '.plan-ahead-choice'), ('Change meal', "()=>{const e=recipePlanEntries(activePlanId)[2];openWeekdayMealChooser(e.day,e.cat,e.meal)}", '.weekday-meal-picker', '.weekday-meal-choice')):
        ev(opener); p.wait_for_timeout(250); p.locator(sel).get_by_label('Filter recipes').click(); p.wait_for_timeout(250); p.locator('.groups-facet-dialog').get_by_text('sick', exact=True).click(); p.locator('.groups-facet-dialog').get_by_label('Apply filter').click(); p.wait_for_timeout(300)
        scrolls(label, f'{sel} {rows}', [('meal', f'{sel} {rows} >> nth=3', (.4, .5)), ('edge', f'{sel} {rows} >> nth=3', (.97, .5))]); p.screenshot(path=str(OUT / f'{name.split(".")[0]}-{label.replace(" ", "-")}.png'))
        p.locator(sel).get_by_label('Cancel', exact=True).last.click(); p.wait_for_timeout(200)
    ev("()=>{openPlanAheadDialog()}"); p.wait_for_timeout(300)
    if top('.plan-ahead-dialog .plan-ahead-section') >= 0: scrolls('Plan ahead', '.plan-ahead-dialog .plan-ahead-section', [('heading', '.plan-ahead-dialog .plan-ahead-section h4', (.1, .5))])
    c.close(); return fails + errors


if __name__ == '__main__':
    server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(ROOT))); threading.Thread(target=server.serve_forever, daemon=True).start()
    bad = []
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for size in ({'width': 360, 'height': 780}, {'width': 412, 'height': 820}):
            for name in ('index.html', 'meal-rotation-test.html'): bad += run(b, f'http://127.0.0.1:{server.server_port}/', name, size)
        b.close()
    print('\n'.join(map(str, bad)) or 'PASS'); sys.exit(bool(bad))
