"""S453, S454 (Elisabeth 2027-01-01 9:19 AM Pacific): a day of Plan ahead gets its meal in the Change meal window, and a trip's blank day stays empty. Both app files at 360px.
Run: python3 tests/v1212_trip_days_browser.py (shots in /tmp/v1212)"""
import json
import re
import sys
import threading
from datetime import datetime, timezone
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).resolve().parent))
from v1165_week_tabs_browser import Quiet, ROOT
OUT = Path('/tmp/v1212'); OUT.mkdir(exist_ok=True)


def run(b, base, name):
    test = name != 'index.html'; errors = []
    c = b.new_context(viewport={'width': 360, 'height': 740}, device_scale_factor=2, is_mobile=True, has_touch=True, service_workers='block', timezone_id='America/Boise')
    p = c.new_page(); p.set_default_timeout(4000); p.on('pageerror', lambda e: errors.append(str(e)))
    p.clock.install(time=datetime(2026, 12, 23, 19, tzinfo=timezone.utc))  # Wednesday; the week starts Mon Dec 21
    c.add_init_script("""for(const k of ["","mealRotationTestSandboxV1:"])localStorage.setItem(k+"mealRotationBackupNudgeV1",'{"first":"2026-12-22","asked":"2027-12-31"}')""")
    if test: c.add_init_script("for(const [k,v] of Object.entries(%s))if(localStorage.getItem('mealRotationTestSandboxV1:'+k)===null)localStorage.setItem('mealRotationTestSandboxV1:'+k,v)" % json.dumps(run.sample))
    p.goto(base + name); p.wait_for_timeout(900)
    ev = (lambda code, arg=None: p.evaluate('([s,a])=>inApp(s,a)', [code, arg])) if test else p.evaluate
    if not test: ev('quickStartSampleWeek()'); p.wait_for_timeout(1200); run.sample = ev('captureBackupStorage()')
    no = p.get_by_text('Not now', exact=True)
    if no.count(): no.first.click()
    store = 'testStorage' if test else 'localStorage'
    ev("()=>{const b=JSON.parse(JSON.stringify(meals[0]));for(const [id,name]of [[901,'Campfire chili with beans and a very long name that wraps twice'],[902,'Foil packets']])meals.push({...b,id,name,lastCooked:'2026-11-0'+(id-900)+'T12:00:00Z'});persist();renderList()}")
    menu = lambda w=0: ev("w=>(w?previewMealPlanAdvance(null,null,activePlanId).entries:getDisplayedWeekdayMealsForPlan(mealPlans.find(p=>p.id===activePlanId))).filter(e=>!e.linkedTo).map(e=>e.day.slice(0,3)+' '+e.meal.name)", w)
    on = lambda w=0: [x[:3] for x in menu(w)]
    seed = lambda plans, names, kinds=None, cook=None: (ev(f"v=>{{const id=activePlanId,o={{version:1,plans:{{[id]:v.plans}},names:{{[id]:v.names}}}};if(v.kinds)o.kinds={{[id]:v.kinds}};if(v.cook)o.cook={{[id]:v.cook}};{store}.setItem(PLANNED_MEALS_KEY,JSON.stringify(o))}}", {'plans': plans, 'names': names, 'kinds': kinds, 'cook': cook}), p.reload(), p.wait_for_timeout(900))
    clean = lambda: (ev(f"()=>{{{store}.removeItem(PLANNED_MEALS_KEY);resumeWeekSlot(orderedDays(),null,true);setNextWeekEmptyDays(activePlanId,orderedDays(),false);history.length=0;renderList()}}"))
    names = lambda a, z, n: {f'2026-12-{d}': n for d in range(a, z + 1)}
    pop = p.locator('.plan-meal-picker'); rows = lambda: p.locator('.plan-span .plan-span-name').all_inner_texts(); undo = lambda: (ev("()=>document.getElementById('undo').click()"), p.wait_for_timeout(300))
    save = lambda: (p.get_by_label('Save planned meals').click(), p.wait_for_timeout(400)); use = lambda: (pop.get_by_label('Save', exact=True).click(), p.wait_for_timeout(450))
    m0, m1 = menu(), menu(1); assert len(m0) == 7 and len(m1) == 7

    # a trip saved by an older version, with one planned meal and blank days on both weeks: opening the app empties them
    seed([{'id': 'x', 'date': '2026-12-26', 'mealId': '901', 'applied': None}], names(25, 29, 'Campout'), {'Campout': 'trip'}, {'Campout@2026-12-29': True})
    assert on() == ['Mon', 'Tue', 'Wed', 'Thu', 'Sat'] and on(1) == ['Wed', 'Thu', 'Fri', 'Sat', 'Sun'], (menu(), menu(1))
    p.reload(); p.wait_for_timeout(900); assert on() == ['Mon', 'Tue', 'Wed', 'Thu', 'Sat'] and len(menu(1)) == 5
    # deleted: the usual meals are back, in one Undo step
    ev("()=>openPlanAheadDialog('2026-12-25','2026-12-29',true)"); p.wait_for_timeout(250); assert not p.locator('.plan-span-hint').is_visible(); p.locator('.plan-event-delete').click(); p.wait_for_timeout(400)
    assert menu() == m0 and menu(1) == m1, (menu(), menu(1)); undo(); assert on() == ['Mon', 'Tue', 'Wed', 'Thu', 'Sat'] and len(menu(1)) == 5; clean(); assert menu() == m0 and menu(1) == m1
    # one from Smorgas Chored (its kind saved, no answer, no meals) is emptied too; one only guessed from a word in its name, and company, are not
    seed([], names(25, 29, 'Idaho'), {'Idaho': 'trip'}); assert on() == ['Mon', 'Tue', 'Wed', 'Thu'] and len(menu(1)) == 5; clean()
    seed([], names(25, 29, 'Summer camp')); assert menu() == m0 and menu(1) == m1; clean()
    seed([{'id': 'x', 'date': '2026-12-26', 'mealId': '901', 'applied': None}], names(25, 29, 'Grandma'), {'Grandma': 'company'}); assert len(menu()) == 7 and len(menu(1)) == 7; clean()

    # the window: + opens Change meal for that day, without Swap day; a tap marks a recipe, the check uses it, X and Back don't
    ev("()=>openPlanAheadDialog('2027-08-19','2027-08-23',false,true)"); p.wait_for_timeout(250); p.get_by_label('Name for these days (optional)').fill('Barnes Campout'); p.locator('.event-kind-choice input[value=trip]').check(); p.wait_for_timeout(150)
    assert rows() == ['Choose a meal'] * 5 and not p.locator('.plan-span-hint').is_visible() and p.get_by_text('Suggest the rest').is_visible()
    def pick(n): p.locator('.plan-span .plan-span-row').nth(n).locator('.iconbtn').click(); p.wait_for_timeout(300)
    pick(0); assert pop.locator('h3').inner_text() == 'Choose dinner' and pop.locator('.day-part-circles button').count() == 5 and pop.get_by_text('Suggest meal').is_visible() and not pop.get_by_text('Swap day').count() and pop.get_by_label('Filter recipes').is_visible()
    assert not pop.locator('.weekday-next-note').count() and pop.locator('.master-category-card').count() > 3
    pop.locator('input[type=search]').fill('chili'); p.wait_for_timeout(150); assert pop.locator('.weekday-add-row').count() == 1  # typed: a one-time meal or a recipe
    pop.locator('[data-meal-id="901"]').click(); assert 'Last cooked' in pop.locator('[data-meal-id="901"]').inner_text(); p.screenshot(path=str(OUT / f'{name.split(".")[0]}-pick.png')); pop.get_by_label('Cancel', exact=True).click(); p.wait_for_timeout(450); assert rows()[0] == 'Choose a meal'
    pick(0); pop.locator('input[type=search]').fill('chili'); pop.locator('[data-meal-id="901"]').click(); p.go_back(); p.wait_for_timeout(450); assert rows()[0] == 'Choose a meal' and not pop.count() and p.locator('.plan-ahead-dialog').count() == 1
    pick(0); pop.locator('input[type=search]').fill('chili'); pop.locator('[data-meal-id="901"]').click(); use(); assert rows()[0].startswith('Campfire chili')
    pick(1); pop.locator('input[type=search]').fill('Hot dogs'); pop.locator('.weekday-add-row').click(); use(); assert rows()[1] == 'Hot dogs'
    # a recipe already on the trip says its day; Suggest meal never gives it again
    pick(2); pop.locator('input[type=search]').fill('chili'); assert 'Thu, Aug 19' in pop.locator('[data-meal-id="901"]').inner_text(); pop.locator('input[type=search]').fill(''); pop.get_by_text('Suggest meal').click(); p.wait_for_timeout(300)
    idea = p.locator('.suggest-meal-name').inner_text(); ideas = set()
    for _ in range(14): ideas.add(p.locator('.suggest-meal-name').inner_text()); p.get_by_text('Another idea').click() if p.get_by_text('Another idea').is_enabled() else None
    assert not any(x.startswith('Campfire') for x in ideas) and idea, ideas; idea = p.locator('.suggest-meal-name').inner_text(); p.get_by_label('Use this meal').click(); p.wait_for_timeout(600); use(); assert rows()[2] == idea and not pop.count(), rows()
    # changing one: its group is open and it is marked
    p.locator('.plan-span .plan-span-name').nth(0).click(); p.get_by_label(re.compile('Change (meal|dinner) for Thu, Aug 19')).click(); p.wait_for_timeout(300); assert pop.locator('[data-meal-id="901"]').get_attribute('aria-pressed') == 'true'; p.screenshot(path=str(OUT / f'{name.split(".")[0]}-change.png')); pop.get_by_label('Cancel', exact=True).click(); p.wait_for_timeout(450)
    assert ev('plannedMealsFor().length') == 0; save(); assert ev('plannedMealsFor().length') == 3 and menu() == m0
    # the trip's tab: + there uses the same window and saves at once; one Undo takes it back
    ev("()=>{mealsEventsOpen=true;renderList({readOnly:true});scrollTo(0,0)}"); p.wait_for_timeout(300); p.get_by_label('Choose dinner for Sun, Aug 22').click(); p.wait_for_timeout(300); pop.locator('input[type=search]').fill('foil'); pop.locator('[data-meal-id="902"]').click(); use(); assert ev('plannedMealsFor().length') == 4
    assert p.locator('.event-days .days-meals').nth(3).inner_text() == 'Foil packets'; undo(); assert ev('plannedMealsFor().length') == 3
    # people who pick their own meals: nothing to empty, the window is the same and has no line about blank days on a trip
    clean(); ev("()=>{setAppPlansMeals(false);renderList()}"); own = menu(); ev("()=>openPlanAheadDialog('2027-08-19','2027-08-23',false,true)"); p.wait_for_timeout(250); assert p.locator('.plan-span-hint').inner_text() == 'You can leave days empty.'; p.get_by_label('Name for these days (optional)').fill('Camping trip'); p.wait_for_timeout(100); assert not p.locator('.plan-span-hint').is_visible()
    pick(0); pop.locator('input[type=search]').fill('foil'); pop.locator('[data-meal-id="902"]').click(); use(); save(); assert menu() == own and ev('plannedMealsFor().length') == 1
    assert ev('document.documentElement.scrollWidth') <= 360 and not errors, errors
    c.close(); print('PASS', name)


if __name__ == '__main__':
    srv = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(ROOT))); threading.Thread(target=srv.serve_forever, daemon=True).start()
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path='/opt/pw-browsers/chromium')
        for n in ['index.html', 'meal-rotation-test.html']: run(b, f'http://127.0.0.1:{srv.server_port}/', n)
        b.close()
