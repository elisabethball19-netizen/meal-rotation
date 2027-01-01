"""O38: picking your own meals (Settings > Weekly schedule > Plan my meals for me). Both app files at 360px, the real files.
Turning it off keeps this week's meals, sides, sizes and ticked groceries, next week starts empty, the schedule is kept; empty days say Choose a meal; the
hint, and several days from the calendar; Start next week (ticked meals clear, the rest carry over, pinned stay, nothing planned still works); picking for next week ahead,
also on a day whose meal carries over; one recipe list with the pinned ones on top; every recipe can be chosen; no Pause, no 'decided'; turning it on fills
only the empty days from today and brings the schedule back; Undo, Redo, reload and backup. Run: python3 tests/v997_pick_own_meals_browser.py (shots in /tmp/v997)"""
import json, sys, threading
from datetime import datetime, timezone
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT = Path(__file__).resolve().parents[1]
OUT = Path('/tmp/v997'); OUT.mkdir(exist_ok=True)
LONG = 'Slow-cooker beef stew with root vegetables and a very long name that wraps'


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

    def do_GET(self):  # the test app keeps its code private, so its copy gets one way in
        if not self.path.startswith('/meal-rotation-test.html'): return super().do_GET()
        a = 'function validateBackupCore(d){'; src = (ROOT / 'meal-rotation-test.html').read_text(); assert src.count(a) == 1
        body = src.replace(a, 'window.inApp=(src,arg)=>{const r=eval(src);return typeof r==="function"?r(arg):r};' + a).encode()
        self.send_response(200); self.send_header('Content-Type', 'text/html; charset=utf-8'); self.send_header('Content-Length', str(len(body))); self.end_headers(); self.wfile.write(body)


SEED = '''()=>{const add=(id,name,cat,x={})=>meals.push({...JSON.parse(JSON.stringify(meals[0])),id,name,cat,rotation:true,recipeStatus:'rotation',ingredients:['1 lb '+name.split(' ')[0].toLowerCase()],...x});
 add(901,%s,'Slow Cooker / Soup');add(902,'Baked ziti','Quick Pasta');add(904,'Paused pie','Quick Pasta',{rotation:false,recipeStatus:'up-next',upNextStar:true});add(905,'Unpinned paused lasagna','Quick Pasta',{rotation:false,recipeStatus:'up-next',upNextStar:false});id=950;persist();renderList()}''' % json.dumps(LONG)


def run(b, base, name):
    tag = name.split('.')[0]; test = name != 'index.html'; errors = []
    c = b.new_context(viewport={'width': 360, 'height': 740}, device_scale_factor=2, is_mobile=True, has_touch=True, service_workers='block', timezone_id='America/Boise')
    p = c.new_page(); p.set_default_timeout(6000); p.on('pageerror', lambda e: errors.append(str(e)))
    p.clock.install(time=datetime(2026, 12, 23, 19, tzinfo=timezone.utc))  # Wednesday noon in Boise; the week starts Mon Dec 21
    c.add_init_script("localStorage.setItem('mealRotationBackupNudgeV1','{\"first\":\"2026-12-01\",\"shown\":\"2099-01-01\"}')")  # the backup reminder has been shown already
    if test: c.add_init_script("for(const [k,v] of Object.entries(%s))if(localStorage.getItem('mealRotationTestSandboxV1:'+k)===null)localStorage.setItem('mealRotationTestSandboxV1:'+k,v)" % json.dumps(run.sample))
    p.goto(base + name); p.wait_for_timeout(900)
    ev = (lambda code, arg=None: p.evaluate('([s,a])=>inApp(s,a)', [code, arg])) if test else p.evaluate
    if not test: ev('quickStartSampleWeek()'); p.wait_for_timeout(1200); run.sample = ev('captureBackupStorage()')
    no = p.get_by_text('Not now', exact=True)
    if no.count(): no.first.click()
    p.wait_for_timeout(400); ev(SEED); p.wait_for_timeout(300)
    shot = lambda label: (ev("()=>{document.querySelectorAll('#aiToast').forEach(e=>e.remove());document.activeElement?.blur()}"), p.wait_for_timeout(300), p.screenshot(path=str(OUT / f'{tag}-{label}.png')))
    week = lambda: ev("Object.fromEntries(getDisplayedWeekdayMeals().filter(e=>e.linkedTo==null&&!e.servingParentId).map(e=>[e.day.slice(0,3),e.meal.name]))")
    nextw = lambda: ev("Object.fromEntries(previewMealPlanAdvance().entries.filter(e=>e.linkedTo==null&&!e.servingParentId).map(e=>[e.day.slice(0,3),e.meal.name]))")
    texts = lambda: ev("[...document.querySelectorAll('#list .plan-meal-card')].map(e=>[e.dataset.scheduleDay.slice(0,3),e.querySelector('.mealname').textContent])")
    undo = lambda: (ev("()=>document.getElementById('undo').onclick()"), p.wait_for_timeout(250)); redo = lambda: (ev("()=>document.getElementById('redo').onclick()"), p.wait_for_timeout(250))
    def settings():
        p.locator('#settings').click(); p.wait_for_timeout(200); d = p.locator('details[data-settings-group=weekdays]')
        if not d.evaluate('e=>e.open'): d.locator('summary').click()
        p.wait_for_timeout(200)
    sw = lambda: p.locator('.plan-meals-setting input')
    def pick(day, meal):
        p.get_by_label('Choose a meal for ' + day, exact=True).click(); p.wait_for_timeout(250)
        p.locator('.weekday-meal-picker [data-meal-id]').filter(has_text=meal).first.click(); p.wait_for_timeout(120); p.locator('.weekday-meal-picker').get_by_label('Save', exact=True).click(); p.wait_for_timeout(400)
    fits = lambda: p.evaluate('document.documentElement.scrollWidth<=innerWidth')
    start = week(); state0 = ev('captureState()'); sched = ev('JSON.stringify(mealPlans[0].weekdayCategories)')
    ev("()=>{const g=getGroceryContributions(true)[0];groceryOccurrenceChecks.checks[g.id]=true;saveGroceryOccurrenceChecks()}")
    checks = lambda: ev("getGroceryContributions(true).filter(s=>grocerySourceChecked(s)).length")
    had = checks(); assert had >= 1 and len(start) == 7, (had, start)
    # --- turning it off
    settings(); assert sw().is_checked(); shot('1-settings-on'); sw().click(); p.wait_for_timeout(500)
    assert not sw().is_checked() and not ev('appPlansMeals()'); shot('2-settings-off')
    assert p.locator('.weekday-group-row').count() == 0 and p.locator('.weekday-radio-label').count() == 7 and p.locator('.auto-move-setting').count() == 0
    assert week() == start and nextw() == {}, (start, week(), nextw()); assert checks() == had, checks()
    undo(); assert ev('appPlansMeals()') and week() == start and ev('JSON.stringify(mealPlans[0].weekdayCategories)') == sched and len(nextw()) == 7
    redo(); assert not ev('appPlansMeals()') and week() == start and nextw() == {}
    p.reload(); p.wait_for_timeout(1200); assert not ev('appPlansMeals()') and week() == start and nextw() == {}, week()
    ev('()=>validateBackupStorage(captureBackupStorage())')
    shot('3-week'); assert p.locator('.plan-card-group').count() == 0 and fits()
    # --- choosing a day's meal: every recipe is there, pinned ones first
    ev("()=>{const pl=mealPlans[0];pl.occasionalMeals={Monday:pl.occasionalMeals.Monday,Wednesday:pl.occasionalMeals.Wednesday};saveActiveMealPlan();persist();renderList()}"); p.wait_for_timeout(300)
    assert [t[1] for t in texts()].count('Choose a meal') == 5, texts(); shot('4-empty-days')
    p.locator('.plan-meal-card[data-schedule-day=Friday] .choose-a-meal').click(); p.wait_for_timeout(300)
    opened = p.locator('.weekday-meal-picker .master-category-title[aria-expanded=true]').all_inner_texts(); assert len(opened) == 1 and 'Quick Pasta' in opened[0], opened
    names = p.locator('.weekday-meal-picker .weekday-meal-choice span:first-child').all_inner_texts(); assert names[0] == 'Paused pie' and 'Unpinned paused lasagna' in names and p.locator('.weekday-choice-pin').count() == 1, (names, p.locator('.weekday-meal-choice').first.inner_html())
    shot('5-picker'); p.locator('.weekday-meal-picker').get_by_label('Cancel', exact=False).first.click(); p.wait_for_timeout(250); assert 'Fri' not in week()
    pick('Friday', 'Unpinned paused lasagna'); assert week()['Fri'] == 'Unpinned paused lasagna'; undo(); assert 'Fri' not in week(); redo(); assert week()['Fri'] == 'Unpinned paused lasagna'
    # --- S383: the hint has no link; the calendar at the top picks several days (today to the end of the week); days with a meal show it
    p.locator('#pageVideoCard').get_by_role('button', name='Hide this').click(); ev('render()'); tip = p.locator('[data-page-tip=meals-pick-tip]'); assert ' '.join(tip.inner_text().replace('\u00d7', '').split()) == 'Tap an empty day to choose a meal. Tap a meal\u2019s name to open its recipe.', tip.inner_text()
    assert tip.locator('button').count() == 1 and p.get_by_text('pick several days').count() == 0; tip.scroll_into_view_if_needed(); shot('6-tip')
    p.locator('.plan-ahead-open').first.click(); p.wait_for_timeout(200)  # S464: the month is there at once
    p.locator('.plan-ahead-plus').click(); p.wait_for_timeout(200); p.get_by_label('Open calendar').click(); p.wait_for_timeout(200)
    for d in ('2026-12-23', '2026-12-27'): p.locator(f'.plan-date-popup .plan-ahead-day[data-date="{d}"]').click()
    p.get_by_label('Use this date').first.click(); p.wait_for_timeout(400)
    rows = lambda: ev("[...document.querySelectorAll('.plan-span .plan-span-row')].map(r=>[r.dataset.date,r.querySelector('.plan-span-name').textContent])")
    assert rows() == [['2026-12-23', 'Sheet-pan chicken & potatoes'], ['2026-12-24', 'Choose a meal'], ['2026-12-25', 'Unpinned paused lasagna'], ['2026-12-26', 'Choose a meal'], ['2026-12-27', 'Choose a meal']], rows(); shot('6-several-days')
    p.get_by_text('Suggest the rest', exact=True).click(); p.wait_for_timeout(200); r = [x[1] for x in rows()]; assert 'Choose a meal' not in r and len(set(r)) == 5, r
    p.get_by_label('Save planned meals').click(); p.wait_for_timeout(500); p.locator('.plan-ahead-dialog .meal-unified-actions button').last.click(); p.wait_for_timeout(300); assert set(week()) == {'Mon', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'}, week(); undo(); assert set(week()) == {'Mon', 'Wed', 'Fri'}, week()
    # --- next week by hand, then Start next week
    p.get_by_text('Next week', exact=True).first.click(); p.wait_for_timeout(300); assert [t[1] for t in texts()] == ['Choose a meal'] * 7
    pick('Tuesday', 'Lemon pea pasta'); pick('Wednesday', 'Baked ziti'); assert nextw() == {'Tue': 'Lemon pea pasta', 'Wed': 'Baked ziti'}, nextw(); shot('7-next-week')
    p.get_by_text('This week', exact=True).first.click(); p.wait_for_timeout(300); assert week()['Wed'] == 'Sheet-pan chicken & potatoes'
    p.clock.set_fixed_time(datetime(2026, 12, 27, 19, tzinfo=timezone.utc)); ev('()=>renderList()'); p.wait_for_timeout(200)
    begin = ev('captureState()'); starts = lambda: p.get_by_role('button', name='Start next week', exact=True).first.click() or p.wait_for_timeout(300); boxes = p.locator('.start-week-choice')
    starts(); assert boxes.count() == 3, boxes.all_inner_texts(); shot('8-start'); assert p.get_by_text('Check the meals you cooked. The rest move to next week, and other days start empty.').count() == 1
    go = lambda: (p.locator('.start-next-week-dialog').get_by_role('button', name='Start next week →').click(), p.wait_for_timeout(700))
    box = lambda n: boxes.filter(has_text=n).locator('input')
    box('lasagna').uncheck(); go(); assert week() == {'Tue': 'Lemon pea pasta', 'Wed': 'Baked ziti', 'Fri': 'Unpinned paused lasagna'} and nextw() == {}, week()
    assert ev("mealPlanWeekStart(mealPlans[0]).toDateString()") == 'Mon Dec 28 2026'; undo(); assert week() == {'Mon': 'Tomato & chickpea pasta', 'Wed': 'Sheet-pan chicken & potatoes', 'Fri': 'Unpinned paused lasagna'} and nextw() == {'Tue': 'Lemon pea pasta', 'Wed': 'Baked ziti'}, (week(), nextw())
    # a day whose uncooked meal meets the one picked ahead: it asks; a pinned meal stays; marked as cooked only when checked
    starts(); box('Sheet-pan').uncheck(); boxes.filter(has_text='lasagna').locator('.start-week-pin').click(); p.wait_for_timeout(150); assert box('lasagna').is_disabled()
    p.locator('.start-next-week-dialog').get_by_text('Mark checked meals as cooked').locator('input').check(); go(); assert p.get_by_text('Which meal for Wednesday next week?').count() == 1; shot('9-conflict')
    p.get_by_label('Back to Start next week').click(); p.wait_for_timeout(200); assert ev("mealPlanWeekStart(mealPlans[0]).toDateString()") == 'Mon Dec 21 2026'; go()
    p.locator('label', has_text='Baked ziti (picked').locator('input').check(); p.get_by_label('Confirm meal choice').click(); p.wait_for_timeout(700)
    assert week() == {'Tue': 'Lemon pea pasta', 'Wed': 'Baked ziti', 'Fri': 'Unpinned paused lasagna'}, week(); cooked = lambda n: ev("n=>meals.find(m=>m.name===n).lastCooked||''", n)
    assert cooked('Tomato & chickpea pasta') and not cooked('Sheet-pan chicken & potatoes') and not cooked('Unpinned paused lasagna'); undo(); assert not cooked('Tomato & chickpea pasta')
    starts(); box('Sheet-pan').uncheck(); go(); p.locator('label', has_text='Sheet-pan').last.locator('input').check(); p.get_by_label('Confirm meal choice').click(); p.wait_for_timeout(700); assert week()['Wed'] == 'Sheet-pan chicken & potatoes'
    # nothing planned: the new week still starts; a pinned meal is there every week
    p.clock.set_fixed_time(datetime(2027, 1, 3, 19, tzinfo=timezone.utc)); ev('()=>renderList()'); starts(); assert box('lasagna').is_disabled() and not box('lasagna').is_checked(); go(); assert week() == {'Fri': 'Unpinned paused lasagna'} and nextw() == week(), (week(), nextw())
    ev("()=>{const pl=mealPlans[0];pl.occasionalMeals={};delete pl.pinnedMealsV1;saveActiveMealPlan();persist();renderList()}"); p.clock.set_fixed_time(datetime(2027, 1, 10, 19, tzinfo=timezone.utc)); ev('()=>renderList()'); starts(); assert boxes.count() == 0; shot('10-none'); go(); assert ev("mealPlanWeekStart(mealPlans[0]).toDateString()") == 'Mon Jan 11 2027' and week() == {}
    # a typed meal that was not cooked comes along; a skipped one does not; Skip on Next week works
    p.clock.set_fixed_time(datetime(2027, 1, 13, 19, tzinfo=timezone.utc)); ev('()=>renderList()')
    p.get_by_label('Choose a meal for Thursday', exact=True).click(); p.locator('.weekday-chooser-search').fill('Dinner at Grandma’s'); p.wait_for_timeout(200); p.locator('[data-add=once]').click(); p.locator('.weekday-meal-picker').get_by_label('Save', exact=True).click(); p.wait_for_timeout(300)
    pick('Friday', 'Baked ziti'); ev("()=>{const pl=mealPlans[0],e=getDisplayedWeekdayMeals().find(x=>x.day==='Friday');skipMealOccurrence(pl.id,e,simpleSideOccurrenceKey(pl,e))}"); p.wait_for_timeout(300); assert week() == {'Thu': 'Dinner at Grandma’s'}, week()
    p.clock.set_fixed_time(datetime(2027, 1, 17, 19, tzinfo=timezone.utc)); ev('()=>renderList()'); starts(); assert boxes.count() == 1; box('Grandma').uncheck(); go(); assert week() == {'Thu': 'Dinner at Grandma’s'} and nextw() == {}, (week(), nextw())
    p.clock.set_fixed_time(datetime(2027, 1, 20, 19, tzinfo=timezone.utc)); ev('()=>renderList()')
    p.reload(); p.wait_for_timeout(1000); assert week() == {'Thu': 'Dinner at Grandma’s'}
    # --- the recipe page: one list, pinned first, no Pause
    ev("()=>openMasterCategories('Quick Pasta')"); p.wait_for_timeout(500); card = p.locator('.master-category-card[data-category="Quick Pasta"]')
    assert card.locator('[data-recipe-section=rotation],[data-recipe-section=up-next]').count() == 0 and card.locator('.pin-reorder-caption').count() == 1
    rows2 = lambda: card.locator('.master-category-meal').evaluate_all('e=>e.map(x=>x.dataset.mealId)'); assert rows2()[0] == '904' and len(rows2()) == 5, rows2()
    assert card.get_by_label('Add meal', exact=True).count() == 1; shot('11-one-list')
    card.locator('.master-category-meal[data-meal-id="902"]').locator('button[aria-expanded]').first.click(); p.wait_for_timeout(400); acts = card.locator('.group-inline-actions').inner_text(); assert 'Pause' not in acts and 'Pin' in acts and 'avorite' not in acts, acts; shot('12-row')
    card.locator('.group-inline-actions').get_by_text('Pin', exact=True).click(); p.wait_for_timeout(400); assert set(rows2()[:2]) == {'904', '902'} and ev("recipeStatus(meals.find(m=>m.id===902))") == 'rotation', rows2()
    assert ev("groupFacetPresets().map(x=>x[0]).join()") == 'never,quick,stale,tweak' and fits()
    ev("()=>{const m={...JSON.parse(JSON.stringify(meals[0])),id:id++,name:'Added meanwhile',cat:'Quick Pasta'};meals.push(m);setRecipeStatus(m,'up-next');persist()}")
    ev("()=>openMasterCategoryEditMenu('Quick Pasta')"); p.wait_for_timeout(300)
    shot('12b-edit-group'); auto = p.locator('.group-auto-move-option')
    assert auto.count() == 1 and not auto.is_visible(); shot('12b-edit-group'); p.go_back(); p.wait_for_timeout(300)
    # --- turning it back on: picked meals stay, only empty days from today fill in, the schedule returns
    ev("()=>{showTop=true;render()}"); p.wait_for_timeout(300); pick('Monday', 'Lemon pea pasta'); pick('Saturday', 'Paused pie'); settings(); sw().click(); p.wait_for_timeout(500); w = week(); assert ev('appPlansMeals()')
    assert ev('JSON.stringify(mealPlans[0].weekdayCategories)') == sched, ev('JSON.stringify(mealPlans[0].weekdayCategories)')
    assert w['Mon'] == 'Lemon pea pasta' and w['Thu'] == 'Dinner at Grandma’s' and w['Sat'] == 'Paused pie' and 'Tue' not in w and all(d in w for d in ('Wed', 'Fri', 'Sun')), w
    n = nextw(); assert len(n) >= 6 and n.get('Sat') != 'Paused pie', n
    st = lambda i: ev("i=>recipeStatus(meals.find(m=>m.name===i))", i); assert st('Added meanwhile') == 'rotation' and st('Paused pie') == 'up-next'
    ev("()=>{showTop=true;render()}"); p.wait_for_timeout(300); shot('13-on-again'); assert p.locator('.plan-card-group').count() >= 5
    undo(); assert not ev('appPlansMeals()') and week() == {'Mon': 'Lemon pea pasta', 'Thu': 'Dinner at Grandma’s', 'Sat': 'Paused pie'}, week(); redo(); assert week() == w
    ev('()=>validateBackupStorage(captureBackupStorage())'); p.reload(); p.wait_for_timeout(1000); assert week() == w, (w, week())
    # X in Settings takes the switch back too
    settings(); sw().click(); p.wait_for_timeout(400); (p.get_by_role('button', name='Not now').click(), p.wait_for_timeout(300)) if p.get_by_role('button', name='Not now').count() else None; assert not ev('appPlansMeals()'); p.get_by_label('Cancel settings').first.click(); p.wait_for_timeout(500); assert ev('appPlansMeals()') and week() == w and ev('JSON.stringify(mealPlans[0].weekdayCategories)') == sched, week()
    assert not errors, errors
    print('PASS', name)


server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(ROOT))); threading.Thread(target=server.serve_forever, daemon=True).start()
with sync_playwright() as pw:
    b = pw.chromium.launch(args=['--no-sandbox'])
    files = sys.argv[1:] or ['index.html', 'meal-rotation-test.html']
    if files == ['meal-rotation-test.html']: files.insert(0, 'index.html')  # the test page starts from the sample week made there
    for f in files: run(b, f'http://127.0.0.1:{server.server_port}/', f)
    b.close()
