"""O67 (Elisabeth's idea 2027-01-01 12:47 PM Pacific): a bar on a visit's tab scales all its recipes for the guests, with their groceries; one meal can have its own amount. S477: an event
moved by a day takes its meals along. Both app files at 360px. Run: python3 tests/v1233_guest_bar_browser.py (shots in /tmp/v1233)"""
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
OUT = Path('/tmp/v1233'); OUT.mkdir(exist_ok=True)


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
    LONG = 'Overnight oats'
    ev("n=>{const b=JSON.parse(JSON.stringify(meals[0]));cats.push('Breakfasts');for(const [id,name,cat,ingredients]of [[901,'Campfire chili',b.cat,['2 cans beans']],[910,n,'Breakfasts',['1 cup oats','2 cups milk']],[911,'Scrambled eggs','Breakfasts',['4 eggs']]])meals.push({...b,id,name,cat,ingredients,lastCooked:null});persist();renderList()}", LONG)
    store = 'testStorage' if test else 'localStorage'; undo = lambda: (ev("()=>document.getElementById('undo').click()"), p.wait_for_timeout(300)); redo = lambda: (ev("()=>document.getElementById('redo').click()"), p.wait_for_timeout(300))
    def guests(n, a=30, home=4): days = {str(d): {'company': {'id': 'g1', 'name': 'Ball family', 'guests': n}} for d in ('2026-12-26', '2026-12-27', '2026-12-28', '2026-12-29')} if n is not None else {}; ev(f"v=>{store}.setItem('sharedHandoffV1:taskCalendar',v)", json.dumps({'app': 'task-planner', 'version': 1, 'household': home, 'days': days})); tab()
    tab = lambda: (ev("()=>{mealsEventsOpen=true;renderList({readOnly:true});scrollTo(0,0)}"), p.wait_for_timeout(300))
    shot = lambda n: (ev("()=>document.querySelectorAll('#aiToast,.page-tip,.serving-undo-toast').forEach(e=>e.remove())"), p.wait_for_timeout(250), p.screenshot(path=str(OUT / f'{name.split(".")[0]}-{n}.png')))
    size = lambda w=0: ev("w=>{const s=w?previewMealPlanAdvance(null,null,activePlanId):{plan:mealPlans.find(p=>p.id===activePlanId)};return Object.fromEntries((w?s.entries:getDisplayedWeekdayMealsForPlan(s.plan)).filter(e=>!e.linkedTo).map(e=>[e.day.slice(0,3),planEntryMultiplier(s.plan,e,!!w)]))}", w)
    bar = p.locator('.visit-scale-notice'); done = p.locator('.visit-scaled'); win = p.locator('.recipe-scale-window'); other = win.get_by_label('Other multiplier'); ok = lambda: (win.get_by_label('Apply recipe scale').click(), p.wait_for_timeout(400))
    NAME = 'Ball family'; save = lambda plan, days, extra=None: ev("([pl,d,x])=>{const names={};for(const q of d)names[q]='Ball family';const list=plannedMealsFor(activePlanId).map(p=>({...p}));for(const [date,id] of pl)putPlannedMeal(list,date,meals.find(m=>m.id===id));savePlannedMeals(activePlanId,list,names,[],{name:'Ball family',kind:'company',on:d.at(-1),was:null,...(x||{})})}", [plan, days, extra])
    lines = lambda: ev("()=>getGroceryContributions(true,'both').filter(s=>String(s.mealId)==='901').map(s=>[s.scheduledDate.slice(5),s.line])")
    span = ['2026-12-26', '2026-12-27', '2026-12-28', '2026-12-29']  # Saturday and Sunday of this week, Monday and Tuesday of the next
    save([['2026-12-28', 901]], span, {'parts': ['breakfast', 'dinner'], 'dayMeals': [{'id': 'b1', 'date': '2026-12-26', 'part': 'breakfast', 'mealId': '911'}, {'id': 'b2', 'date': '2026-12-27', 'part': 'breakfast', 'mealId': '911'}], 'recipes': [{'id': 'r1', 'mealId': '910'}]})
    usual = [size(), size(1)]; assert set(usual[0].values()) | set(usual[1].values()) == {1}
    # without Smorgas Chored, or without a number of guests, nothing is asked; with one the question is above the days
    tab(); assert not bar.count() and not done.count(); guests(0); assert not bar.count(); guests(5); assert bar.count() == 1 and bar.locator('.spice-mix-tip-text').inner_text() == 'You have five guests coming. Scale these recipes?'
    assert p.evaluate("()=>document.querySelector('.visit-scale-notice').nextElementSibling.classList.contains('event-days')"); shot('bar')
    # X closes it for this visit, Undo brings it back; another number of guests asks again
    bar.get_by_label('Don’t scale for Ball family').click(); p.wait_for_timeout(300); assert not bar.count() and size() == usual[0]; tab(); assert not bar.count(); guests(6); assert bar.count() == 1; guests(5); assert not bar.count(); undo(); tab(); assert bar.count() == 1
    # the check opens Scale with the amount for 4 at home and 5 guests; X changes nothing
    bar.get_by_label('Scale the recipes of Ball family').click(); p.wait_for_timeout(300); assert other.input_value() == '2.25' and 'Scale for 5 guests' in win.inner_text() and not win.locator('.recipe-scale-switch').count(); shot('window'); p.go_back(); p.wait_for_timeout(400); assert not win.count() and bar.count() == 1 and size() == usual[0]
    # breakfasts bought before: their food on the list gets the new amount, a bought one doesn't
    ev("()=>{const n=tripRecipeNotices()[0];answerTripRecipes(n,'added')}"); food = lambda: ev("()=>manualGroceryItems().map(i=>i.text)"); assert sorted(food()) == ['1 cup oats', '2 cups milk', '8 eggs'], food()
    ev("()=>saveManualGroceryItems(manualGroceryItems().map(i=>i.text==='2 cups milk'?{...i,checked:true}:i))"); tab()
    before = lines(); assert before == [['12-28', '2 cans beans']], before
    bar.get_by_label('Scale the recipes of Ball family').click(); ok(); assert not bar.count() and done.inner_text() == 'Recipes scaled 2.25× for 5 guests', done.inner_text(); shot('scaled')
    want = [{**usual[0], 'Sat': 2.25, 'Sun': 2.25}, {**usual[1], 'Mon': 2.25, 'Tue': 2.25}]; assert [size(), size(1)] == want, (size(), size(1))
    assert lines() == [['12-28', '4½ cans beans']], lines(); assert sorted(food()) == sorted(['2¼ cups oats', '2 cups milk', '18 eggs']), food()
    undo(); assert [size(), size(1)] == usual and lines() == before and sorted(food()) == ['1 cup oats', '2 cups milk', '8 eggs'] and bar.count() == 1; redo(); assert [size(), size(1)] == want and '18 eggs' in food() and done.count() == 1
    # a recipe's page opens in that amount; one meal keeps its own: a dinner of a week, a breakfast, one of the Other meals
    days = p.locator('.event-days .days-card'); days.nth(2).locator('.days-mealname').count() or days.nth(2).locator('.days-summary').click(); p.wait_for_timeout(300); days.nth(2).locator('.days-row[data-part=dinner] .days-mealname').click(); p.wait_for_timeout(400); assert '4½ cans beans' in p.locator('#recipeViewer').inner_text(); p.go_back(); p.wait_for_timeout(400)
    eggs = lambda: days.nth(0).locator('.days-row[data-part=breakfast] .days-mealname'); eggs().click(); p.wait_for_timeout(400); assert '9 eggs' in p.locator('#recipeViewer').inner_text(); ev("()=>openViewerScale(recipeViewer,meals.find(m=>m.id===911),2.25)"); p.wait_for_timeout(250); assert other.input_value() == '2.25' and win.locator('.recipe-scale-units').count() == 1; win.get_by_role('button', name='3×').click(); ok(); assert '12 eggs' in p.locator('#recipeViewer').inner_text(); p.go_back(); p.wait_for_timeout(400)
    eggs().click(); p.wait_for_timeout(400); assert '12 eggs' in p.locator('#recipeViewer').inner_text(); p.go_back(); p.wait_for_timeout(400); assert ev("()=>allDayMeals(activePlanId).map(r=>r.scale??null)") == [3, None]; undo(); assert ev("()=>allDayMeals(activePlanId).map(r=>r.scale??null)") == [None, None]
    ev("()=>{const s=previewMealPlanAdvance(null,null,activePlanId),e=s.entries.find(e=>e.meal.id===901);applyRecipeScale({meal:e.meal,value:3,context:pendingContext(s.plan,e)})}"); assert size(1)['Mon'] == 3 and size(1)['Tue'] == 2.25; undo(); assert size(1)['Mon'] == 2.25
    ev("()=>{tripRecipeOpen='r1';renderList({readOnly:true})}"); assert p.locator('.extra-meal-scale-note').inner_text() == 'Scaled 2.25×'; ev('()=>{tripRecipeOpen=null}')
    # added or changed later: the same amount, without asking
    ev("()=>{const l=plannedMealsFor(activePlanId).map(p=>({...p}));putPlannedMeal(l,'2026-12-29',meals.find(m=>m.id===911));savePlannedMeals(activePlanId,l)}"); tab(); assert size(1)['Tue'] == 2.25 and not bar.count()
    # a tap on the line changes it; 1 puts everything back and doesn't ask again; the recipe's own larger size stays
    done.click(); p.wait_for_timeout(300); assert other.input_value() == '2.25'; win.get_by_role('button', name='2×', exact=True).click(); ok(); assert size()['Sat'] == 2 and done.inner_text() == 'Recipes scaled 2× for 5 guests' and '16 eggs' in food(), food(); done.click(); p.wait_for_timeout(300); win.get_by_role('button', name='1×', exact=True).click(); ok(); assert size() == usual[0] and not done.count() and not bar.count(); undo()
    ev("()=>{occurrenceScales.defaults={901:3}}"); assert size(1)['Mon'] == 3, size(1); ev("()=>{delete occurrenceScales.defaults}"); tab()
    guests(7); assert bar.locator('.spice-mix-tip-text').inner_text() == 'You have seven guests coming now. Scale these recipes?' and size()['Sat'] == 2; guests(5); assert done.count() == 1
    # another name, other dates: it goes along; deleted: it goes, Undo brings it back; a reload keeps it
    rec = lambda: ev("()=>readPlannedMeals().scaled?.[String(activePlanId)]??null"); ev("()=>openPlanAheadDialog('2026-12-26','2026-12-29',true)"); p.wait_for_timeout(300); p.get_by_label('Name for these days (optional)').fill('The Balls'); p.get_by_label('Save planned meals').click(); p.wait_for_timeout(450); assert list(rec()) == ['The Balls@2026-12-29'] and size()['Sat'] == 2; undo(); assert list(rec()) == ['Ball family@2026-12-29']
    move = lambda d: (ev("()=>openPlanAheadDialog('2026-12-26','2026-12-29',true)"), p.wait_for_timeout(300), p.get_by_label('Meal date').fill(d), p.get_by_label('Meal date').press('Tab'), p.get_by_label('Save planned meals').click(), p.wait_for_timeout(450))
    # S477: moved by one day, the same number of days: breakfasts and dinners go along
    was = ev("()=>[plannedMealsFor(activePlanId),allDayMeals(activePlanId)].map(l=>l.map(r=>r.date.slice(5)).sort())"); assert was == [['12-28', '12-29'], ['12-26', '12-27']], was; move('Dec 27 to Dec 30'); now = ev("()=>[plannedMealsFor(activePlanId),allDayMeals(activePlanId)].map(l=>l.map(r=>r.date.slice(5)).sort())"); assert now == [['12-29', '12-30'], ['12-27', '12-28']] and list(rec()) == ['Ball family@2026-12-30'], (now, rec()); assert size()['Sat'] == 1 and size()['Sun'] == 2 and size(1)['Wed'] == 2; undo(); assert ev("()=>[plannedMealsFor(activePlanId),allDayMeals(activePlanId)].map(l=>l.map(r=>r.date.slice(5)).sort())") == was
    move('Dec 25 to Dec 28'); assert ev("()=>[plannedMealsFor(activePlanId),allDayMeals(activePlanId)].map(l=>l.map(r=>r.date.slice(5)).sort())") == [['12-27', '12-28'], ['12-25', '12-26']]; undo()
    move('Dec 26 to Dec 30'); assert ev("()=>[plannedMealsFor(activePlanId),allDayMeals(activePlanId)].map(l=>l.map(r=>r.date.slice(5)).sort())") == was and list(rec()) == ['Ball family@2026-12-30']; undo()  # a day longer: nothing moves
    # a visit after next week, shopped early; its dinner can have its own amount, which goes with it into the week
    move('Jan 11 to Jan 14'); ev("()=>{const l=plannedMealsFor(activePlanId).map(p=>({...p,shopEarly:true,shopFrom:'2026-12-23'}));savePlannedMeals(activePlanId,l)}"); assert ['01-13', '4 cans beans'] in lines(), lines(); tab(); ev("()=>{for(const x of document.querySelectorAll('.days-summary'))x.click()}"); p.wait_for_timeout(300)
    p.locator('.days-mealname', has_text='Campfire chili').click(); p.wait_for_timeout(400); assert '4 cans beans' in p.locator('#recipeViewer').inner_text(); ev("()=>openViewerScale(recipeViewer,meals.find(m=>m.id===901),2)"); p.wait_for_timeout(250); win.get_by_role('button', name='3×').click(); ok(); p.go_back(); p.wait_for_timeout(400); assert ['01-13', '6 cans beans'] in lines(), lines()
    p.clock.set_fixed_time(datetime(2027, 1, 5, 19, tzinfo=timezone.utc)); p.reload(); p.wait_for_timeout(1000); assert list(rec()) == ['Ball family@2027-01-14'] and ev("()=>visitMultiplier({planId:String(activePlanId),mealId:'901',scaleDate:'2027-01-13'}).multiplier") == 3
    ev("()=>savePlannedMeals(activePlanId,[],{})"); assert rec() is None; undo(); assert rec()
    # a trip isn't asked
    ev("()=>{const g=planNameGroups(planNamesFor(activePlanId)).find(g=>g.name);savePlannedMeals(activePlanId,plannedMealsFor(activePlanId).map(p=>({...p})),null,[],{name:g.name,kind:'trip',cooks:true,on:g.to,was:g})}"); tab(); assert not bar.count() and not done.count() and p.evaluate('document.documentElement.scrollWidth') <= 360
    assert not errors, errors; c.close(); print('PASS', name)


if __name__ == '__main__':
    s = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(ROOT))); threading.Thread(target=s.serve_forever, daemon=True).start()
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for f in ('index.html', 'meal-rotation-test.html'): run(b, f'http://127.0.0.1:{s.server_port}/', f)
        b.close()
    s.shutdown()
