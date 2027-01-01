"""S474, S476: one Print window on Meals and on Groceries. Both app files: from the Shopping List's three dots it starts on the page's week with only the list on, and comes first; one page per
store and no meals; Meals turned on there prints them too; both weeks = each week's meals and one list, in every layout; what was picked on Meals (Shopping list off) is kept; nothing
on, nothing left or no store picked says so and prints nothing; X and Back print nothing.
Run: python3 tests/s474_print_list_browser.py (shots in /tmp/s474)"""
import json
import re
import threading
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright
from s469_print_choices_browser import STORES
from v1053_print_week_browser import CUT, ROOT, Quiet
OUT = Path('/tmp/s474'); OUT.mkdir(exist_ok=True)
SAMPLE = {}


def run(b, base, name, width):
    errors = []; test = name != 'index.html'; store = 'testStorage' if test else 'localStorage'
    c = b.new_context(viewport={'width': width, 'height': 740}, device_scale_factor=2, is_mobile=True, has_touch=True, service_workers='block', timezone_id='America/Boise')
    c.add_init_script("window.printed=0;window.print=()=>{printed++;dispatchEvent(new Event('beforeprint'))}")
    if test: c.add_init_script("for(const [k,v] of Object.entries(%s))if(localStorage.getItem('mealRotationTestSandboxV1:'+k)===null)localStorage.setItem('mealRotationTestSandboxV1:'+k,v)" % json.dumps(SAMPLE))
    p = c.new_page(); p.set_default_timeout(6000); p.on('pageerror', lambda e: errors.append(str(e))); p.goto(base + name); p.wait_for_timeout(700)
    ev = (lambda code: p.evaluate('s=>inApp(s)', code)) if test else p.evaluate; wait = p.wait_for_timeout; tag = f'{name.split(".")[0]}-{width}'
    if not test: ev('quickStartSampleWeek()'); wait(900); SAMPLE.update(ev('captureBackupStorage()'))
    no = p.get_by_text('Not now', exact=True); no.count() and no.first.click()
    panel = p.locator('.print-week-panel'); stores = panel.locator('.print-shop-more [role=group] .recipe-bulk-choice'); pages = p.locator('.pw-page')
    def openit(): p.get_by_role('button', name='More grocery options').tap(); wait(250); p.locator('.compact-meal-dialog').get_by_role('button', name='Print', exact=True).tap(); wait(350)
    def go(): panel.get_by_role('button', name='Print').tap(); wait(350); return p.evaluate("()=>document.getElementById('printWeek')?.textContent")
    def done(): wait(350); p.mouse.click(width / 2, 3); wait(50)
    kept = lambda: ev(f"JSON.parse({store}.getItem('mealRotationPrintV1'))")
    # the week's own window first: grid, without the list
    p.locator('.plan-print-open').tap(); wait(250); panel.locator('input[value=grid]').check(force=True); panel.locator('.print-shop').filter(has_text='Shopping list').tap(); words = go(); assert 'This week’s dinners' in words and pages.count() == 1; done()
    p.locator('[data-destination=grocery]').tap(); wait(400); before = ev('captureState()')
    p.get_by_role('button', name='More grocery options').tap(); wait(250); p.screenshot(path=str(OUT / f'{tag}-menu.png')); assert p.evaluate("()=>{const r=document.querySelector('.compact-meal-dialog').getBoundingClientRect();return r.top>=0&&r.bottom<=innerHeight+1}"); p.go_back(); wait(250)
    openit(); assert panel.locator('input[name=print-week]').count() == 3 and not panel.get_by_role('switch', name='Meals').is_checked() and panel.locator('.print-shop').first.text_content() == 'Shopping list' and panel.locator('.print-shop-more.is-off input[name=print-layout]:disabled').count() == 3 and panel.locator('input[value=current]').is_checked() and stores.count() == 0
    p.go_back(); wait(250); openit(); panel.get_by_role('button', name='Cancel').tap(); wait(250); assert p.evaluate('printed') == 1
    openit(); words = go(); assert 'Shopping list' in words and 'dinners' not in words and pages.count() == 1 and p.evaluate(CUT) == 0; done()
    ev(STORES % json.dumps([{'id': 'store-a', 'name': 'WinCo'}, {'id': 'store-b', 'name': 'Costco'}])); ev("saveGroceryPeriod('next');renderList({readOnly:true})"); wait(300)
    openit(); assert panel.locator('input[value=next]').is_checked() and stores.count() == 2; p.screenshot(path=str(OUT / f'{tag}-window.png'))
    panel.locator('input[value=both]').check(force=True); n = [int(stores.nth(i).locator('small').text_content().split()[0]) for i in (0, 1)]; panel.locator('.print-shop').filter(has_text='What it').tap(); words = go()
    assert 'WinCo list' in words and 'Costco list' in words and ' – ' in words and ev("groceryWeekDates('both')") in words and pages.count() == 2 and p.evaluate(CUT) == 0 and p.locator('#printWeek .pw-task').count() == sum(n); done()
    assert kept() == {'layout': 'grid', 'shop': False, 'amounts': True, 'forWhat': True}, kept()
    # everything from here: both weeks' meals and one list a store, and the same from Meals
    for layout, most in (('grid', 4), ('list', 4), ('half', 4)):
        openit(); panel.locator('input[value=both]').check(force=True); panel.locator('.print-shop').filter(has_text='Meals').tap(); panel.locator(f'input[value={layout}]').check(force=True); p.screenshot(path=str(OUT / f'{tag}-all.png')); words = go()
        assert all(words.count(x) == 1 for x in ('WinCo list', 'Costco list')) and words.index('This week’s dinners') < words.index('Next week’s dinners') < words.index('WinCo list') and p.evaluate(CUT) == 0 and pages.count() == most, (layout, pages.count())
        p.pdf(path=str(OUT / f'{tag}-{layout}.pdf'), format='Letter'); assert len(re.findall(rb'/Type\s*/Page[^s]', (OUT / f'{tag}-{layout}.pdf').read_bytes())) == most; done()
    assert kept()['shop'] is False and kept()['layout'] == 'half'
    openit(); panel.locator('.print-shop').filter(has_text='Shopping list').tap(); go(); assert panel.get_by_text('Turn on Meals or Shopping list.').is_visible(); p.go_back(); wait(250)
    p.locator('[data-destination=top]').tap(); wait(400); p.locator('.plan-print-open').tap(); wait(250); p.screenshot(path=str(OUT / f'{tag}-meals.png')); assert panel.locator('.print-shop').first.text_content() == 'Meals' and not panel.get_by_role('switch', name='Shopping list').is_checked()
    panel.locator('.print-shop').filter(has_text='Meals').tap(); panel.locator('.print-shop').filter(has_text='Shopping list').tap(); panel.locator('input[value=both]').check(force=True); words = go(); assert 'dinners' not in words and 'WinCo list' in words and pages.count() == 2; done()
    p.locator('[data-destination=grocery]').tap(); wait(400)
    openit(); stores.nth(0).tap(); words = go(); assert 'Costco list' in words and 'WinCo' not in words and pages.count() == 1; done(); count = p.evaluate('printed')
    openit(); stores.nth(0).tap(); stores.nth(1).tap(); go(); assert panel.get_by_text('Pick a store to print.').is_visible(); p.go_back(); wait(250)
    assert ev('captureState()') == before and ev('groceryPeriod') == 'next'
    ev("saveGroceryShop({...groceryShop(),stores:{...groceryShop().stores,show:false}});renderList({readOnly:true})"); wait(200)
    ev("saveGroceryPeriod('current');renderList({readOnly:true})"); p.get_by_role('button', name='More grocery options').tap(); wait(250); p.get_by_role('button', name='Select all', exact=True).tap(); wait(400)
    openit(); go()
    if panel.count(): assert panel.get_by_text('nothing to print').is_visible(); p.screenshot(path=str(OUT / f'{tag}-none.png')); p.go_back(); wait(250)
    else: raise AssertionError('printed an empty list')
    assert p.evaluate('printed') == count and not errors, errors; c.close(); print(name, width, 'ok')


if __name__ == '__main__':
    server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(ROOT))); threading.Thread(target=server.serve_forever, daemon=True).start()
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path='/usr/bin/chromium')
        for name, width in (('index.html', 360), ('meal-rotation-test.html', 320)): run(b, f'http://127.0.0.1:{server.server_port}/', name, width)
        b.close()
    print('PASS s474')
