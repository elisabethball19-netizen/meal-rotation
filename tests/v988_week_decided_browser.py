"""Mark a week's meals as decided (first tester's idea, 2026-12-25). Both app files at 360px, fixed clock (Fri Dec 25 2026, week starts Monday):
the button, both checks, Undo / Redo, reload, changes made on the week's page, a pick made elsewhere, meals the app changes itself, Start next week with a
meal carried over, separate tabs, the Shopping List's week, backups, nothing to mark, and the top line on one row.
Run: python3 -m http.server 8765, then python3 tests/v988_week_decided_browser.py [index.html|meal-rotation-test.html]"""
import datetime, json, os, sys
from playwright.sync_api import sync_playwright
BASE = os.environ.get('BASE', 'http://localhost:8765'); SHOTS = os.environ.get('SHOTS')
FILES = sys.argv[1:] or ['index.html', 'meal-rotation-test.html']

def run(b, file):
    errs = []; p = b.new_context(viewport={'width': 360, 'height': 760}, device_scale_factor=2, has_touch=True, service_workers='block').new_page(); p.on('pageerror', lambda e: errs.append(str(e)))
    
    # the test app keeps its functions to itself, so a way in is added to the page on its way to the browser
    p.route('**/*', lambda r: r.fulfill(response=(x := r.fetch()), body=x.text().replace('function rotationWeekControls(){', 'window.hh=s=>eval(s);function rotationWeekControls(){', 1)) if r.request.url.endswith(('/ui.js', 'meal-rotation-test.html')) else r.continue_())
    p.clock.install(time=datetime.datetime(2026, 12, 25, 15, 0)); p.goto(BASE + '/' + file); p.set_default_timeout(5000); p.wait_for_timeout(900)
    ev = lambda s, a=None: p.evaluate("([s,a])=>{const f=hh('('+s+')');return typeof f==='function'?f(a):f}", [s, a])
    if file == 'index.html': ev('quickStartSampleWeek()'); p.wait_for_timeout(900); p.locator('.tour-offer-dialog button').last.click()
    else:  # the test app has no example week of its own: it gets the one the app makes
        q = b.new_context(service_workers='block').new_page(); q.clock.install(time=datetime.datetime(2026, 12, 25, 15, 0)); q.goto(BASE + '/index.html'); q.wait_for_timeout(700)
        ev("d=>{cats=d.cats;active=d.active;meals=d.meals;id=meals.length+1;mealPlans=d.mealPlans.plans;activePlanId=d.mealPlans.activeId;weekdayCategories=d.weekdayCategories;weekdayMealOverrides={};weekdayRecipeFilters={};document.querySelectorAll('[role=dialog]').forEach(e=>e.remove());render()}", q.evaluate('sampleWeekBackup()')); q.context.close(); p.wait_for_timeout(500); p.reload(); p.wait_for_timeout(900)
    p.wait_for_timeout(400)
    tidy = lambda: ev("document.querySelectorAll('.page-tip,#aiToast,.onboarding-hint,.serving-undo-toast').forEach(e=>e.remove())")
    shot = lambda n: SHOTS and (tidy(), p.screenshot(path='%s/%s-%s.png' % (SHOTS, file.split('.')[0], n)))
    btn = p.locator('.week-decided-button'); marks = lambda: ev("[...document.querySelectorAll('.rotation-week-controls>label')].map(l=>!!l.querySelector('.week-decided-mark'))")
    week = lambda n: (p.locator('.rotation-week-controls input').nth(n).click(), p.wait_for_timeout(300))
    nav = lambda d: (p.locator('#mealBottomNav [data-destination=%s]' % d).click(), p.wait_for_timeout(500))
    names = lambda w: ev("w=>decidedWeekEntries(mealPlans.find(p=>p.id===activePlanId),w).map(e=>e.meal.name)", w)
    saved = lambda: ev("Object.keys(mealPlans.find(p=>p.id===activePlanId).decidedWeeksV1||{})")
    # marking, unmarking, staying in place
    assert marks() == [False, False] and btn.inner_text() == 'Mark this week as decided' and btn.get_attribute('aria-pressed') == 'false'
    ev('scrollTo(0,99999)'); y = ev('scrollY'); btn.click(); p.wait_for_timeout(300)
    assert marks() == [True, False] and btn.inner_text() == 'This week is decided' and saved() == ['2026-12-21'] and abs(ev('scrollY') - y) < 2, (marks(), saved(), y, ev('scrollY'))
    order = ev("[...document.querySelector('#list').children].map(e=>e.className)"); at = order.index('week-decided-button'); assert 'plan-meal-card' in order[at - 1] and 'extra-meals-card' in order[-1], order
    btn.click(); assert marks() == [False, False] and saved() == []
    p.locator('#undo').click(); p.wait_for_timeout(300); assert marks() == [True, False]
    p.locator('#undo').click(); p.wait_for_timeout(300); assert marks() == [False, False]
    p.locator('#redo').click(); p.wait_for_timeout(300); assert marks() == [True, False]
    week(1); assert btn.inner_text() == 'Mark next week as decided'; btn.click(); assert marks() == [True, True] and saved() == ['2026-12-21', '2026-12-28']; ev('scrollTo(0,99999)'); shot('next')
    p.reload(); p.wait_for_timeout(1200); assert marks() == [True, True]; ev('scrollTo(0,0)'); shot('both')
    # changed on its own page (Change meal): the mark follows, and Undo brings the meal back still decided
    week(1); before = names(1); card = p.locator('.plan-meal-card').first; tidy(); card.locator('.meal-actions-toggle').click(); p.wait_for_timeout(300)
    card.get_by_role('button', name='Change meal').first.click(); p.wait_for_timeout(500); d = p.locator('[role=dialog]').last
    d.get_by_role('button', name='Tomato & chickpea pasta').click(); d.get_by_role('button', name='Save').first.click(); p.wait_for_timeout(700)
    assert names(1) == ['Tomato & chickpea pasta'] + before[1:] and marks() == [True, True], (names(1), marks())
    p.locator('#undo').click(); p.wait_for_timeout(400); assert names(1) == before and marks() == [True, True], (names(1), marks())
    # the app changes a meal by itself (new recipe first in line): both weeks need another look, and the check returns if the meal does
    was = [names(0), names(1)]; nav('groups'); ev("()=>{const m=meals.find(m=>m.name==='%s');meals.unshift({...m,id:9001,name:'New first'});persist();clearAllocationMemo()}" % before[0]); nav('top'); week(0)
    assert 'New first' in names(0) + names(1), (names(0), names(1)); changed = [names(w) != was[w] for w in (0, 1)]; assert marks() == [not c for c in changed], (marks(), changed)
    week(1); week(0); assert marks() == [not c for c in changed], 'looking is not deciding'
    nav('groups'); ev("()=>{meals=meals.filter(m=>m.id!==9001);persist();clearAllocationMemo()}"); nav('top'); assert marks() == [True, True], (marks(), names(0), names(1))
    # a meal picked for next week from another page keeps it
    nav('groups'); other = ev("""()=>{const plan=mealPlans.find(p=>p.id===activePlanId),e=decidedWeekEntries(plan,1)[0],m=meals.find(m=>m.cat===e.cat&&m.id!==e.meal.id);
      applyRecipeBulk([String(m.id)],{},{mealSelection:{planId:plan.id,week:1,day:e.day,category:e.cat,mealId:String(m.id)}});return m.name}"""); p.wait_for_timeout(300); nav('top')
    assert names(1)[0] == other and marks() == [True, True], (names(1), other, marks())
    # Shopping List week
    line = p.locator('.grocery-week-line'); on = lambda: line.locator('.week-decided-mark').count() == 1; setp = lambda v: (ev("v=>{saveGroceryPeriod(v);groceryPeriod=v;renderList()}", v), p.wait_for_timeout(200))
    nav('grocery'); assert on() and line.inner_text().replace('\n', '').startswith('This week') and 'decided' in line.get_attribute('aria-label')
    for v in ('next', 'both'): setp(v); assert on() and ev("document.querySelector('.grocery-week-line>span').offsetHeight") < 25, (v, line.inner_text()); shot('shop-' + v); assert ev('document.documentElement.scrollWidth') == 360
    nav('top'); week(1); btn.click(); nav('grocery'); assert not on() and 'decided' not in line.get_attribute('aria-label'); setp('current'); assert on()
    nav('top'); week(1); btn.click(); week(0)
    # backup keeps it, an older backup has none, a broken one is refused
    data = ev('JSON.parse(captureState())'); plans = ev("JSON.parse((typeof testStorage==='undefined'?localStorage:testStorage).getItem(mealPlansKey))"); assert len(plans['plans'][0]['decidedWeeksV1']) == 2
    check = lambda rec: ev("""([d,plans,rec])=>{const x=JSON.parse(JSON.stringify(plans));if(rec===null)delete x.plans[0].decidedWeeksV1;else if(rec!=='same')x.plans[0].decidedWeeksV1=rec;try{validateBackupCore({...d,mealPlans:x});return 'ok'}catch(e){return e.message}}""", [data, plans, rec])
    assert check('same') == check(None) == 'ok', (check('same'), check(None))
    for bad in ([], {'x': {'menu': {}}}, {'2026-12-21': 1}, {'2026-12-21': {'at': ''}}): assert check(bad) == 'Invalid decided weeks', (bad, check(bad))
    # a second tab has its own marks; the Shopping List waits for both
    ev("""()=>{const a=mealPlans[0];mealPlans.push({...JSON.parse(JSON.stringify(a)),id:'lunch',name:'Lunch'});delete mealPlans[1].decidedWeeksV1;showMealPlanTabs=true;saveActiveMealPlan();loadMealPlan('lunch')}"""); p.wait_for_timeout(400)
    assert marks() == [False, False]; nav('grocery'); assert not on(); nav('top'); btn.click(); assert marks() == [True, False]; nav('grocery'); assert on(); nav('top')
    ev("()=>{loadMealPlan(mealPlans[0].id);mealPlans=mealPlans.filter(p=>p.id!=='lunch');saveActiveMealPlan();renderList()}"); assert marks() == [True, True]
    # Start next week (due Saturday): one row at the top; one meal not cooked comes along; next week's mark is now this week's
    p.clock.set_fixed_time(datetime.datetime(2026, 12, 26, 9, 0)); ev('renderList()'); tops = ev("[...document.querySelector('.rotation-week-controls').children].map(e=>Math.round(e.getBoundingClientRect().top+e.getBoundingClientRect().height/2))")
    assert len(tops) == 3 and max(tops) - min(tops) <= 1 and ev('document.documentElement.scrollWidth') == 360, tops; ev('scrollTo(0,0)'); shot('start')
    kept = names(0)[1]; p.get_by_role('button', name='Start next week').click(); p.wait_for_timeout(400); d = p.locator('.start-next-week-dialog'); d.locator('.start-week-choice input').nth(1).click()
    d.get_by_role('button', name='Start next week →').click(); p.wait_for_timeout(1200); assert kept in names(0) and marks() == [True, False] and saved() == ['2026-12-28'], (names(0), kept, marks(), saved())
    p.locator('#undo').click(); p.wait_for_timeout(500); assert marks() == [True, True] and '2026-12-21' in saved(), (marks(), saved())
    p.locator('#redo').click(); p.wait_for_timeout(500); assert marks() == [True, False], marks()
    # not decided: starting the week marks nothing
    p.clock.set_fixed_time(datetime.datetime(2027, 1, 2, 9, 0)); ev('renderList()'); p.get_by_role('button', name='Start next week').click(); p.wait_for_timeout(300); p.locator('.start-next-week-dialog').get_by_role('button', name='Start next week →').click(); p.wait_for_timeout(1000); assert marks() == [False, False], marks()
    # old weeks are cleaned up at the next mark; nothing planned or still in setup: no button
    btn.click(); assert saved() == ['2027-01-04'], saved()
    ev("()=>{(typeof testStorage==='undefined'?localStorage:testStorage).setItem(SETUP_KEY,JSON.stringify({stage:'nights'}));renderList()}"); assert btn.count() == 0; ev("()=>{(typeof testStorage==='undefined'?localStorage:testStorage).removeItem(SETUP_KEY);renderList()}"); assert btn.count() == 1
    ev("()=>{meals=[];renderList()}"); assert btn.count() == 0
    assert not errs, errs; p.close()

if __name__ == '__main__':
  with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
    for f in FILES: run(b, f); print('PASS', f)
    b.close()
