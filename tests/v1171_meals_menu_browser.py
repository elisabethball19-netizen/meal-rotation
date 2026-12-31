"""S420 (v1171): the meals are in the title's drop-down on Meals (switch, add with any name, edit, move, delete, hold, Back, Undo), 'Use multiple meal tabs' is gone,
and Display week menu in Settings shows or hides the Menu page. Both app files at 360px. Run: python3 tests/v1171_meals_menu_browser.py"""
import json, threading, sys
from datetime import datetime, timezone
from functools import partial
from http.server import ThreadingHTTPServer
from playwright.sync_api import sync_playwright
from v1165_week_tabs_browser import ROOT, Quiet


def run(b, base, name):
    test = name != 'index.html'; errors = []; pre = 'mealRotationTestSandboxV1:' if test else ''
    c = b.new_context(viewport={'width': 360, 'height': 740}, is_mobile=True, has_touch=True, service_workers='block', timezone_id='America/Boise')
    p = c.new_page(); p.set_default_timeout(5000); p.on('pageerror', lambda e: errors.append(str(e)))
    p.clock.install(time=datetime(2026, 12, 30, 19, tzinfo=timezone.utc)); wait = lambda n=400: p.wait_for_timeout(n)
    if test: c.add_init_script("if(!sessionStorage.s){sessionStorage.s=1;for(const [k,v] of Object.entries(%s))localStorage.setItem('%s'+k,v)}" % (json.dumps(run.sample), pre))
    p.goto(base + name); wait(900)
    ev = (lambda code, arg=None: p.evaluate('([s,a])=>inApp(s,a)', [code, arg])) if test else p.evaluate
    if not test: ev('quickStartSampleWeek()'); wait(1200); run.sample = ev('captureBackupStorage()')
    def tidy():
        no = p.get_by_text('Not now', exact=True)
        if no.count() and no.first.is_visible(): no.first.click()
        ev("()=>document.querySelectorAll('#aiToast,.page-tip,.serving-undo-toast,.app-notes').forEach(e=>e.remove())")
    tidy()
    title = lambda: ev("document.querySelector('.meal-plan-title').textContent.trim()"); nav = lambda: ev("[...document.querySelectorAll('#mealBottomNav .unified-nav-fab')].map(b=>b.dataset.destination)")
    names = lambda: ev('mealPlans.map(p=>p.name)'); open_ = lambda: (tidy(), p.locator('.meals-menu-open').click(), wait(250)); rows = lambda: ev("[...document.querySelectorAll('.meals-menu .keep-meal-choice')].map(l=>l.textContent+(l.querySelector('input').checked?'*':''))")
    row = lambda t: (p.locator('.meals-menu-row', has_text=t).click(), wait()); pick = lambda t: (open_(), p.locator('.keep-meal-choice', has_text=t).click(), wait(500))
    undo = lambda: (ev("()=>document.getElementById('undo').click()"), wait())

    # one meal: no Menu page yet, the title opens its list; Back, Escape and a tap beside it only close the list
    assert title() == 'This Week’s Dinners' and nav() == ['top', 'groups', 'grocery'], (title(), nav()); before = ev('captureState()')
    for close in (p.go_back, lambda: p.keyboard.press('Escape'), lambda: p.mouse.click(330, 600)):
        open_(); assert rows() == ['Dinner*'] and p.locator('#mealBottomNav').is_visible(); close(); wait(); assert not p.locator('.meals-menu').count() and title() == 'This Week’s Dinners'
    assert ev('captureState()') == before
    # add one with any name; empty and double names are not taken
    def add(n): open_(); row('Add a meal'); p.locator('.recipe-bulk-dialog input').fill(n); p.get_by_label('Add meal', exact=True).click(); wait(600); tidy()
    add(''); assert p.locator('.recipe-bulk-error').text_content() == 'Enter a name.'; p.locator('.recipe-bulk-dialog input').fill('dinner'); p.get_by_label('Add meal', exact=True).click(); assert 'already have' in p.locator('.recipe-bulk-error').text_content(); p.go_back(); wait(); assert names() == ['Dinner'] and not p.locator('.recipe-bulk-dialog').count()
    add('Desserts'); assert title() == 'This Week’s Desserts' and names() == ['Dinner', 'Desserts'] and 'all' in nav(), (title(), nav()); undo(); assert names() == ['Dinner']; add('Desserts')
    add('Lunch'); assert title() == 'This Week’s Lunches'; pick('Dinner'); assert title() == 'This Week’s Dinners'; open_(); assert rows() == ['Dinner*', 'Desserts', 'Lunch']; p.go_back(); wait()
    p.locator('[data-meals-tab="1"]').click(); wait(); assert title() == 'Next Week’s Dinners'; pick('Lunch'); assert 'Lunches' in title()
    # rename, move, delete; Undo for each; a hold on a row opens the same window
    pick('Desserts'); open_(); p.get_by_label('Edit Desserts', exact=True).click(); wait(); d = p.locator('.meal-slot-manager'); d.locator('input').fill('Sweets'); d.get_by_label('Move up').click(); assert 'Position 1 of 3' in d.text_content(); assert d.get_by_label('Move up').is_disabled() and d.get_by_label('Move down').is_enabled() and d.locator('.meal-unified-actions button').count() == 3 and d.locator('.meal-slot-place button').count() == 2; d.get_by_label('Save meal').click(); wait(); assert names() == ['Sweets', 'Dinner', 'Lunch'] and 'Sweets' in title(), names()
    undo(); assert names() == ['Dinner', 'Desserts', 'Lunch']
    open_(); r = p.locator('.keep-meal-choice', has_text='Lunch').bounding_box(); p.mouse.move(r['x'] + 60, r['y'] + 20); p.mouse.down(); wait(900); p.mouse.up(); wait(); assert d.locator('input').input_value() == 'Lunch' and not p.locator('.meals-menu').count(), 'hold'
    d.get_by_label('Delete meal').click(); wait(500); assert names() == ['Dinner', 'Desserts']; undo(); assert names() == ['Dinner', 'Desserts', 'Lunch']; tidy()

    # S423: every meal has a pencil, also one that isn't showing; scrolling closes the list and the page moves on
    pick('Dinner'); open_(); p.get_by_label('Edit Lunch', exact=True).click(); wait(); assert d.locator('input').input_value() == 'Lunch' and 'Dinner' in title(); p.go_back(); wait(); assert not d.count() and 'Dinner' in title()
    cdp = c.new_cdp_session(p)
    def swipe(y, dy, x=300):
        cdp.send('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': [{'x': x, 'y': y}]})
        for i in range(1, 16): cdp.send('Input.dispatchTouchEvent', {'type': 'touchMove', 'touchPoints': [{'x': x, 'y': y + dy * i / 15}]}); wait(16)
        cdp.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []}); wait(700)
    menu = p.locator('.meals-menu'); y = lambda: ev('scrollY')
    for x, at in ((300, 600), (100, 200)):  # beside the list, and on it
        ev('scrollTo(0,0)'); wait(); open_(); swipe(at, -150, x); assert not menu.count() and y() > 60 and 'Dinner' in title() and not d.count(), (x, y(), menu.count())
    open_(); swipe(400, 150); assert not menu.count(), 'down at the top of the page'
    open_(); assert menu.count() == 1; p.keyboard.press('Escape'); wait(); p.locator('[data-destination=groups]').click(); wait(); p.go_back(); wait(500); assert 'Dinner' in title(), 'Back after a scroll-close'

    # Settings: the old switch is gone; Display week menu shows and hides the Menu page, X puts it back
    def settings(): tidy(); p.locator('#settings').click(); wait(); ev("()=>{document.querySelector('#weekMenuLabel').closest('.settings-group,details').open=true;document.querySelectorAll('#settingsPanel details').forEach(x=>{if(x.querySelector('#weekMenuLabel'))x.open=true})}")
    settings(); assert 'multiple meal tabs' not in p.locator('#settingsPanel').text_content(); sw = p.locator('input[aria-labelledby=weekMenuLabel]'); assert sw.is_checked()
    sw.evaluate('e=>e.click()'); wait(); assert 'all' not in nav(); p.locator('.settings-footer button').last.click(); wait(500); assert 'all' in nav(), 'X'
    settings(); p.locator('input[aria-labelledby=weekMenuLabel]').evaluate('e=>e.click()'); p.locator('.settings-footer button').first.click(); wait(500); assert 'all' not in nav() and names() == ['Dinner', 'Desserts', 'Lunch']
    backup = ev('captureBackupStorage()'); p.reload(); wait(900); assert 'all' not in nav(), 'kept'; assert any('ShowWeekMenu' in k and v == 'false' for k, v in backup.items()), 'backup'
    # on with one meal: the page works
    ev("()=>{mealPlans.splice(1);loadMealPlan(mealPlans[0].id);setWeekMenu(true);renderList()}"); wait(); tidy(); p.locator('[data-destination=all]').click(); wait(500); assert p.locator('.days-card.days-open').count() == 2 and ev("[...new Set([...document.querySelectorAll('.days-tab')].map(e=>e.textContent))]") == ['Dinner']

    # someone who had the meal tabs off with a Lunch behind them: Lunch is in the list, off the shopping list, and the bottom bar stays as it was
    k = lambda n: pre + 'mealRotation' + n
    ev("()=>{const a=mealPlans[0];mealPlans.push({...JSON.parse(JSON.stringify(a)),id:'lunch',name:'Lunch'});saveActiveMealPlan();persist()}")
    p.evaluate("([a,b,x])=>{addEventListener('pagehide',()=>{localStorage.setItem(a,'false');localStorage.removeItem(b);localStorage.removeItem(x)})}", [k('ShowPlanTabsV1'), k('ShowWeekMenuV1'), k('MasterGroceryExcludedPlansV1')]); p.reload(); wait(900); tidy()
    ev("()=>{showTop=true;allMealsActive=false;render()}"); wait()
    assert nav() == ['top', 'groups', 'grocery'] and ev('[...masterGroceryExcludedPlanIds]') == ['lunch'], (nav(), ev('[...masterGroceryExcludedPlanIds]')); open_(); assert rows() == ['Dinner*', 'Lunch']; p.go_back(); wait()
    p.reload(); wait(900); assert ev('[...masterGroceryExcludedPlanIds]') == ['lunch'] and names() == ['Dinner', 'Lunch']
    assert not errors, errors; c.close(); print('PASS', name)


if __name__ == '__main__':
    s = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(ROOT))); threading.Thread(target=s.serve_forever, daemon=True).start()
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for n in ('index.html', 'meal-rotation-test.html'): run(b, f'http://127.0.0.1:{s.server_port}/', n)
        b.close()
