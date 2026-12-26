"""The 'Mark this week as decided' button and its green checks are gone (S287, her note 2026-12-26). Both app files at 360px: a week marked with an
older version shows no check, still loads, saves, undoes, rolls on and comes back from a backup, and Help no longer mentions it.
Run: python3 -m http.server 8765, then python3 tests/v1021_week_mark_removed_browser.py [index.html|meal-rotation-test.html]"""
import datetime, os, sys
from playwright.sync_api import sync_playwright
BASE = os.environ.get('BASE', 'http://localhost:8765'); SHOTS = os.environ.get('SHOTS')
FILES = sys.argv[1:] or ['index.html', 'meal-rotation-test.html']

def run(b, file):
    errs = []; p = b.new_context(viewport={'width': 360, 'height': 760}, device_scale_factor=2, has_touch=True, service_workers='block').new_page(); p.on('pageerror', lambda e: errs.append(str(e)))
    # the test app keeps its functions to itself, so a way in is added to the page on its way to the browser
    p.route('**/*', lambda r: r.fulfill(response=(x := r.fetch()), body=x.text().replace('function rotationWeekControls(){', 'window.hh=s=>eval(s);function rotationWeekControls(){', 1)) if r.request.url.endswith(('/ui.js', 'meal-rotation-test.html')) else r.continue_())
    p.clock.install(time=datetime.datetime(2026, 12, 26, 9, 0)); p.goto(BASE + '/' + file); p.set_default_timeout(5000); p.wait_for_timeout(900)
    ev = lambda s, a=None: p.evaluate("([s,a])=>{const f=hh('('+s+')');return typeof f==='function'?f(a):f}", [s, a])
    q = b.new_context(service_workers='block').new_page(); q.clock.install(time=datetime.datetime(2026, 12, 26, 9, 0)); q.goto(BASE + '/index.html'); q.wait_for_timeout(700)
    ev("""d=>{cats=d.cats;active=d.active;meals=d.meals;id=meals.length+1;mealPlans=d.mealPlans.plans;activePlanId=d.mealPlans.activeId;weekdayCategories=d.weekdayCategories;weekdayMealOverrides={};weekdayRecipeFilters={};
      document.querySelectorAll('[role=dialog]').forEach(e=>e.remove());const mark={at:'2026-12-26T00:00:00Z',menu:{}};mealPlans[0].decidedWeeksV1={'2026-12-21':mark,'2026-12-28':mark};render()}""", q.evaluate('sampleWeekBackup()')); q.context.close()
    p.wait_for_timeout(400); p.reload(); p.wait_for_timeout(1000)
    clean = lambda: p.locator('[class*=week-decided]').count() == 0 and 'decided' not in p.locator('body').inner_text() and ev('document.documentElement.scrollWidth') == 360
    shot = lambda n: SHOTS and (ev("document.querySelectorAll('.page-tip,#aiToast').forEach(e=>e.remove())"), p.screenshot(path='%s/%s-%s.png' % (SHOTS, file.split('.')[0], n)))
    assert ev("!!mealPlans[0].decidedWeeksV1"), 'the older mark is in the saved data'
    order = lambda: ev("[...document.querySelector('#list').children].filter(e=>e.offsetHeight).map(e=>e.className)")
    assert clean() and 'extra-meals-card' in order()[-1], order(); shot('top'); ev('scrollTo(0,99999)'); shot('this')
    p.locator('.rotation-week-controls input').nth(1).click(); p.wait_for_timeout(300); assert clean() and 'plan-meal-card' in order()[-1], order(); ev('scrollTo(0,99999)'); shot('next')
    p.locator('.rotation-week-controls input').nth(0).click(); p.wait_for_timeout(300)
    # a backup from the older version is still accepted
    assert ev("""()=>{const plans=JSON.parse(JSON.stringify({plans:mealPlans,activeId:activePlanId}));validateBackupCore({...JSON.parse(captureState()),mealPlans:plans});return 'ok'}""") == 'ok'
    # Start next week with one meal left over, then Undo and Redo
    names = lambda: ev('recipePlanEntries(activePlanId).map(e=>e.meal.name)'); before = names()
    p.get_by_role('button', name='Start next week').click(); p.wait_for_timeout(300); d = p.locator('.start-next-week-dialog'); d.locator('.start-week-choice input').nth(1).click()
    d.get_by_role('button', name='Start next week →').click(); p.wait_for_timeout(1000); after = names(); assert before[1] in after and after != before and clean(), after
    p.locator('#undo').click(); p.wait_for_timeout(400); assert names() == before and clean(); p.locator('#redo').click(); p.wait_for_timeout(400); assert names() == after and clean()
    # Help
    p.locator('button[aria-label*="elp"]:visible').first.click(); p.wait_for_timeout(400); text = p.locator('[role=dialog]').last.inner_text(); assert 'Start next week' in text and 'decided' not in text, text
    assert not errs, errs; p.context.close()

if __name__ == '__main__':
  with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
    for f in FILES: run(b, f); print('PASS', f)
    b.close()
