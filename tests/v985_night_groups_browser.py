"""v985 (her note 2026-12-25 4:10 PM): on setup step 4, the window for a night lists what is picked first, with a check mark; rows stay put while tapping.
Run: python3 -m http.server 8765, then python3 tests/v985_night_groups_browser.py [index.html|meal-rotation-test.html]"""
import os, sys
from playwright.sync_api import sync_playwright
BASE = os.environ.get('BASE', 'http://localhost:8765'); SHOTS = os.environ.get('SHOTS')
FILES = sys.argv[1:] or ['index.html', 'meal-rotation-test.html']
KINDS = ['Tacos', 'Pasta', 'Soup', 'Slow cooker', 'Stir-fry', 'Pizza', 'Asian', 'Casserole', 'Breakfast for dinner', 'Leftovers']

def run(b, file):
    errors = []; p = b.new_context(viewport={'width': 360, 'height': 640}, device_scale_factor=2).new_page(); p.on('pageerror', lambda e: errors.append(str(e)))
    def click(name): p.get_by_role('button', name=name, exact=True).click(); p.wait_for_timeout(250)
    def shot(n):
        if SHOTS: p.screenshot(path='%s/%s-n%s.png' % (SHOTS, file.split('.')[0], n))
    rows = lambda: p.locator('[aria-modal=true] .setup-pick').evaluate_all("e=>e.map(x=>[x.querySelector('.setup-pick-dot+span').textContent,x.getAttribute('aria-pressed')==='true'])")
    names = lambda: [r[0] for r in rows()]; on = lambda: [r[0] for r in rows() if r[1]]
    def night(d): p.locator('.setup-day-card[aria-label^="%s:"]' % d).click(); p.wait_for_timeout(300)
    def row(n): p.locator('[aria-modal=true] .setup-pick').filter(has=p.get_by_text(n, exact=True)).click(); p.wait_for_timeout(120)
    label = lambda d: p.locator('.setup-day-card[aria-label^="%s:"]' % d).get_attribute('aria-label')
    p.goto(BASE + '/' + file); p.get_by_role('button', name='Get started').wait_for(); p.wait_for_timeout(400)
    click('Get started'); click('Tuesday'); click('Saturday'); click('Next'); click('No recipes yet')
    p.get_by_placeholder('Add your own…').fill('Grandma’s slow Sunday suppers and other very long favorites'); p.keyboard.press('Enter'); p.wait_for_timeout(250)
    for t in KINDS: p.locator('.onboarding-themes label').filter(has=p.get_by_text(t, exact=True)).locator('input').check()
    click('Next'); was = {d: label(d).split(': ')[1] for d in ('Tuesday', 'Saturday')}
    # the night's own group leads, though it is not first in the usual order
    for d in was: night(d); assert names()[0] == was[d] and on() == [was[d]], (d, was, rows()); click('Done')
    night('Saturday'); order = names(); shot('1-open')
    dot = p.locator('[aria-modal=true] .setup-pick.is-current .setup-pick-dot').evaluate("e=>{const s=getComputedStyle(e);return [s.backgroundImage.includes('svg'),s.backgroundColor,s.boxShadow,s.borderTopLeftRadius]}")
    assert dot == [True, 'rgb(255, 255, 255)', 'none', '4px'], dot
    # tapping never moves a row or the scroll place
    lst = p.locator('[aria-modal=true] .recipe-bulk-choice-list'); row('Dinners'); assert names() == order and on() == [was['Saturday'], 'Dinners'], rows(); shot('2-dinners')
    sc = p.evaluate("()=>{let e=document.querySelector('[aria-modal=true] .recipe-bulk-choice-list');while(e&&e.scrollHeight<=e.clientHeight+1)e=e.parentElement;return e?e.scrollTop:0}")
    row('Casserole') if 'Casserole' not in on() else None
    after = p.evaluate("()=>{let e=document.querySelector('[aria-modal=true] .recipe-bulk-choice-list');while(e&&e.scrollHeight<=e.clientHeight+1)e=e.parentElement;return e?e.scrollTop:0}")
    assert names() == order and abs(after - sc) < 60, (sc, after); row(was['Saturday']); assert names() == order and was['Saturday'] not in on(); row(was['Saturday']); picked = on(); assert len(picked) >= 3; click('Done')
    # opened again: all of the picked ones lead
    night('Saturday'); assert names()[:len(picked)] == on() and set(on()) == set(picked) and names() != order, rows(); shot('3-again'); assert sorted(names()) == sorted(order)
    p.go_back(); p.wait_for_timeout(300); assert p.locator('[aria-modal=true]').count() == 0 and 'Step 4' in p.locator('#onboardingStep').inner_text()
    # a night with nothing cooked: that choice leads; Dinners alone leads too (her photo)
    night('Monday'); assert len(on()) == 1 and rows()[0][1] and [r[1] for r in rows()].count(True) == 1 and names()[-1] == 'Add a group…', rows(); shot('4-off'); row('Dinners'); assert on() == ['Dinners']; click('Done'); assert label('Monday') == 'Monday: Dinners'
    night('Monday'); assert names()[0] == 'Dinners' and on() == ['Dinners']; shot('5-dinners-only'); assert p.evaluate("document.documentElement.scrollWidth<=innerWidth"); click('Done')
    assert not errors, errors
    print('PASS', file)

with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
    for f in FILES: run(b, f)
    b.close()
