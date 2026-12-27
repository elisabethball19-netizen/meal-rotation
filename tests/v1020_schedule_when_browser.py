"""S300 (v1020): Schedule on the Recipes page: This week, Next week or Planned trips at the top, same day rows below.
Both app files at 360px. Run: python3 tests/v1020_schedule_when_browser.py (shots in /tmp/v1020)"""
import json
import re
import threading
from datetime import datetime, timezone
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT = Path(__file__).resolve().parents[1]
OUT = Path('/tmp/v1020'); OUT.mkdir(exist_ok=True)
LONG = 'Slow-cooker beef stew with root vegetables and a very long name that wraps'


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

    def do_GET(self):  # the test app keeps its code private, so its copy gets one way in
        if not self.path.startswith('/meal-rotation-test.html'): return super().do_GET()
        a = 'function validateBackupCore(d){'; src = (ROOT / 'meal-rotation-test.html').read_text(); assert src.count(a) == 1
        body = src.replace(a, 'window.inApp=(src,arg)=>{const r=eval(src);return typeof r==="function"?r(arg):r};' + a).encode()
        self.send_response(200); self.send_header('Content-Type', 'text/html; charset=utf-8'); self.send_header('Content-Length', str(len(body))); self.end_headers(); self.wfile.write(body)


SEED = '''()=>{const add=(id,name,cat,x={})=>meals.push({...JSON.parse(JSON.stringify(meals[0])),id,name,cat,rotation:true,recipeStatus:'rotation',ingredients:['1 lb '+name.split(' ')[0].toLowerCase()],...x});
 add(901,%s,'Slow Cooker / Soup',{labels:['Company']});add(902,'Baked ziti','Quick Pasta',{lastCooked:'2026-10-01T12:00:00Z'});add(903,'Honey garlic pork chops','Grill / Skillet',{labels:['company']});
 add(904,'Paused pie','Sheet Pan',{rotation:false,recipeStatus:'up-next',labels:['Company']});add(905,'Shrimp tacos','Tacos & Bowls');persist();renderList()}''' % json.dumps(LONG)


def run(b, base, name):
    tag = name.split('.')[0]; test = name != 'index.html'; errors = []
    c = b.new_context(viewport={'width': 360, 'height': 740}, device_scale_factor=2, is_mobile=True, has_touch=True, service_workers='block', timezone_id='America/Boise')
    p = c.new_page(); p.set_default_timeout(6000); p.on('pageerror', lambda e: errors.append(str(e)))
    p.clock.install(time=datetime(2026, 12, 25, 19, tzinfo=timezone.utc))  # Friday noon in Boise; the week starts Mon Dec 21
    if test:  # the test app has no example week of its own: it starts with the one index.html made
        c.add_init_script("for(const [k,v] of Object.entries(%s))if(localStorage.getItem('mealRotationTestSandboxV1:'+k)===null)localStorage.setItem('mealRotationTestSandboxV1:'+k,v)" % json.dumps(run.sample))
    p.goto(base + name); p.wait_for_timeout(900)
    ev = (lambda code, arg=None: p.evaluate('([s,a])=>inApp(s,a)', [code, arg])) if test else p.evaluate
    if not test: ev('quickStartSampleWeek()'); p.wait_for_timeout(1200); run.sample = ev('captureBackupStorage()')
    no = p.get_by_text('Not now', exact=True)
    if no.count(): no.first.click()
    p.wait_for_timeout(400); ev(SEED); p.wait_for_timeout(300)
    tidy = lambda: ev("()=>document.querySelectorAll('#aiToast,.page-tip').forEach(e=>e.remove())")
    shot = lambda label: (tidy(), ev('()=>document.activeElement?.blur()'), p.wait_for_timeout(350), p.screenshot(path=str(OUT / f'{tag}-{label}.png')))
    plans = lambda: ev('plannedMealsFor().map(p=>[p.date,p.mealId==null?p.name:meals.find(m=>String(m.id)===String(p.mealId)).name]).sort()')

    toast = lambda: p.locator('.serving-undo-toast')
    on = lambda date: ev("d=>{const s=plannedDateSlot(activePlanId,d,true);return s?.mealName??null}", date)
    d = p.locator('.schedule-multiple-panel')
    def openit(i): tidy(); ev('i=>openScheduleMealDialog(meals.find(m=>m.id===i))', i); p.wait_for_timeout(250)
    FULL = {x[:3]: x for x in ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']}
    # a day is picked by its weekday, a trip day as 'Sat, Jan 16'; the row itself says 'Saturday, Jan 16' (S326)
    pick = lambda label: ((d.locator('.schedule-day input[type=checkbox][aria-label^="' + label + ',"]') if label in FULL.values() else d.get_by_label(re.sub(r'^(\w{3}),', lambda m: FULL[m[1]] + ',', label), exact=True)).click(), p.wait_for_timeout(120))
    rows = lambda: d.locator('.schedule-day').evaluate_all('x=>x.map(r=>[r.querySelector("input").getAttribute("aria-label"),r.querySelector("input").disabled,r.querySelector(".schedule-day-note")?.textContent||""])')
    save = lambda: (d.get_by_label('Schedule selected days').click(), p.wait_for_timeout(600))
    undo = lambda: (toast().get_by_text('Undo').click(), p.wait_for_timeout(400))
    names = lambda: [x[0].split(',')[0] for x in rows()]; seen = lambda: d.locator('.schedule-day>label').evaluate_all('x=>x.map(l=>l.querySelector(".schedule-day-pill").textContent+" "+l.lastChild.textContent)')
    order = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
    view = lambda i, ctx='null': (ev('([i])=>{if(recipeViewer)closeRecipeViewer()}', [i]), p.wait_for_timeout(300), ev("([i])=>openSavedMealRecipe(meals.find(m=>m.id===i),%s,null)" % ctx, [i]), p.wait_for_timeout(500), p.get_by_label('Show recipe tools').click(), p.wait_for_timeout(350))
    icon = lambda: p.locator('#recipeViewer .recipe-schedule')
    still = lambda: p.locator('#recipeViewer').count() == 1
    # the icon ends the row under the title, the same size and line as its neighbours, inside the screen; also with a hidden timer's icon after it
    view(905); g = ev("[...document.querySelectorAll('.recipe-title-actions button')].map(b=>{const r=b.getBoundingClientRect(),s=b.querySelector('svg').getBoundingClientRect();return [b.getAttribute('aria-label'),r.left,r.right,r.top,r.width,s.width]})")
    print(g); assert g[-1][0] == 'Schedule recipe' and len({round(x[3]) for x in g}) == 1 and g[-1][2] <= 360 and g[-1][4:] == g[-2][4:], g
    shot('row')
    ev("()=>{localStorage.setItem(AI_FEATURES_KEY,'on');cookingTimers.push({id:'t1',recipeId:'905',recipeName:'Shrimp tacos',status:'paused',remaining:60000,duration:60000,remainingMs:60000});renderRecipeViewer();hideRecipeCookingTimer('t1')}"); p.wait_for_timeout(200)
    g = ev("[...document.querySelectorAll('.recipe-title-actions button')].map(b=>{const r=b.getBoundingClientRect();return [b.getAttribute('aria-label'),r.left,r.right,r.top]})"); print(g); shot('row-full'); assert max(x[2] for x in g) <= 350 and len({x[3] for x in g}) == 1, g
    ev("()=>{cookingTimers.length=0;renderRecipeViewer()}")
    # the same window opens over the recipe; Back closes only the window; save, Undo; the recipe stays open
    base_state = ev('captureState()'); icon().click(); p.wait_for_timeout(250); assert d.locator('.schedule-day').count() == 7; shot('recipe'); p.go_back(); p.wait_for_timeout(400); assert still() and not d.count()
    icon().click(); pick('Next week'); pick('Thursday'); was = on('2026-12-31'); save(); assert still() and on('2026-12-31') == 'Shrimp tacos' and not d.count(); undo(); assert still() and on('2026-12-31') == was
    icon().click(); pick('Saturday'); was = on('2026-12-26'); save(); assert still() and on('2026-12-26') == 'Shrimp tacos'; undo(); assert still() and on('2026-12-26') == was
    view(904); ev('()=>{window.keepMaster=ingredientMasterActive;ingredientMasterActive=()=>false}'); icon().click(); pick('Next week'); pick('Wednesday'); save(); assert ev("document.elementFromPoint(180,500).closest('[role=dialog]').getAttribute('aria-label')") == 'Edit groceries', 'in front of the recipe'
    p.go_back(); p.wait_for_timeout(400); assert still(); undo(); ev('()=>{ingredientMasterActive=window.keepMaster;closeRecipeViewer()}'); p.wait_for_timeout(400)
    # looking at the other version of a recipe: no Schedule, like the pencil
    ev("()=>{const m=meals.find(m=>m.id===902);m.aiAltVersion={ingredients:['x'],instructions:[],notes:''}}"); view(902); assert icon().count(); ev("()=>{const m=meals.find(m=>m.id===902);setViewingOtherVersion(m,true);renderRecipeViewer()}"); assert not icon().count(); ev("()=>{const m=meals.find(m=>m.id===902);setViewingOtherVersion(m,false);delete m.aiAltVersion;persist();closeRecipeViewer()}"); p.wait_for_timeout(400)

    base_state = ev('captureState()')

    # it opens on This week with the same seven rows; no trips yet, so that choice isn't there; Back and X save nothing
    openit(905); assert names() == order and d.get_by_label('This week', exact=True).is_checked() and not d.get_by_label('Planned trips', exact=True).is_visible(); shot('this'); assert seen() == [f'{x} Dec {21 + i}' for i, x in enumerate(order)], seen()
    ONE="[...document.querySelectorAll('.schedule-when label:not([hidden])')].every((l,i,a)=>l.getBoundingClientRect().right<=340&&l.getBoundingClientRect().top===a[0].getBoundingClientRect().top)"; assert ev(ONE), 'one line at 360px'
    pick('Next week'); assert names() == order and seen()[0] == 'Monday Dec 28' and seen()[6] == 'Sunday Jan 3', seen(); pick('Tuesday'); p.go_back(); p.wait_for_timeout(400); assert not d.count() and ev('captureState()') == base_state, 'Back'
    # this week: names the meal it replaces, saves with a note and Undo
    had = on('2026-12-26'); openit(905); pick('Saturday'); assert rows()[5][2] == 'Replaces ' + had, rows(); shot('this-picked'); save(); assert on('2026-12-26') == 'Shrimp tacos' and 'Scheduled for Saturday' in toast().inner_text(); undo(); assert on('2026-12-26') == had
    past = lambda: d.locator('.schedule-day>label').evaluate_all('x=>x.filter(l=>Number(getComputedStyle(l.querySelector(".schedule-day-pill")).opacity)<1).map(l=>l.querySelector(".schedule-day-pill").textContent)')
    openit(905); assert past() == order[:4], past(); pick('Tuesday'); assert past() == ['Monday', 'Wednesday', 'Thursday'], past(); shot('past'); pick('Next week'); assert not d.locator('.is-past').count(); d.get_by_label('Cancel scheduling').click(); p.wait_for_timeout(300)
    # a day of this week that is already past can still be ticked; it goes onto that past day, with Undo
    had = on('2026-12-22'); openit(905); pick('Tuesday'); print('past day', rows()[1]); save(); print('past saved', on('2026-12-22'), toast().inner_text(), ev('meals.find(m=>m.id===905).lastCooked')); assert on('2026-12-22') == 'Shrimp tacos'; undo(); assert on('2026-12-22') == had
    # next week: several days in one Undo step; the note names the old meals; the chosen days then read Already planned
    t, f = on('2026-12-29'), on('2027-01-01'); openit(901); pick('Next week'); pick('Tuesday'); pick('Friday'); r = rows(); assert r[1][2] == ('Replaces ' + t if t else ''), (r, t); assert r[4][2] == ('Replaces ' + f if f else ''), (r, f); shot('next')
    save(); assert on('2026-12-29') == on('2027-01-01') == LONG and 'Scheduled for 2 days' in toast().inner_text(), (on('2026-12-29'), on('2027-01-01')); openit(901); pick('Next week'); assert rows()[1] == ['Tuesday, Dec 29', True, 'Already planned'], rows(); shot('already')
    d.get_by_label('Cancel scheduling').click(); p.wait_for_timeout(300); undo(); assert (on('2026-12-29'), on('2027-01-01')) == (t, f) and not plans(), plans()
    # switching the choice starts over
    openit(905); pick('Monday'); pick('Next week'); assert d.get_by_label('Schedule selected days').is_disabled() and not d.locator('.schedule-day input:checked:not(:disabled)').count(); d.get_by_label('Cancel scheduling').click(); p.wait_for_timeout(300)
    # planned trips: events from Meals (named, unnamed, one partly past), then Task Planner's trip and company days no event covers
    ev("""()=>{const n={};for(const [a,b,t] of [['2026-12-24','2026-12-26','Christmas'],['2027-01-15','2027-01-20','Balls Visit'],['2027-02-01','2027-02-02','']])for(let d=a;d<=b;d=shiftPlanDate(d,1))n[d]=t;writePlanNames(activePlanId,n);
     const days={};for(let d='2027-01-19';d<='2027-01-22';d=shiftPlanDate(d,1))days[d]={company:{id:'c1',name:'The Balls',guests:4}};days['2027-03-05']={trip:{id:'t1',name:'Idaho with the whole family and a long name'}};STORE.setItem(TASK_CALENDAR_KEY,JSON.stringify({app:'task-planner',version:1,days}));
     const l=plannedMealsFor();putPlannedMeal(l,'2027-01-16',{custom:true,name:'Pizza night'});savePlannedMeals(activePlanId,l);renderList({readOnly:true})}""".replace('STORE', 'testStorage' if test else 'localStorage'))
    openit(905); shot('three'); p.set_viewport_size({'width': 411, 'height': 800}); p.wait_for_timeout(200); assert ev(ONE.replace('340', '391')), 'three on one line at 411px, her phone'; shot('three-411'); p.set_viewport_size({'width': 360, 'height': 740}); pick('Planned trips'); heads = d.locator('.schedule-days .schedule-week-label').all_inner_texts(); print(heads, [r[0] for r in rows()])
    assert heads == ['Christmas', 'Balls Visit', 'The Balls', 'Mon, Feb 1 – Tue, Feb 2', 'Idaho with the whole family and a long name'], heads
    got = [r[0] for r in rows()]; assert got[:3] == ['Friday, Dec 25', 'Saturday, Dec 26', 'Friday, Jan 15'] and seen()[2] == 'Friday Jan 15' and len(got) == 2 + 6 + 2 + 2 + 1, got; shot('trips')
    pick('Sat, Jan 16'); pick('Mon, Jan 18'); assert ['Saturday, Jan 16', False, 'Replaces Pizza night'] in rows(); shot('trips-picked'); save()
    assert [x for x in plans() if x[0] > '2027-01-10'] == [['2027-01-16', 'Shrimp tacos'], ['2027-01-18', 'Shrimp tacos']], plans(); assert ev("planNamesFor(activePlanId)['2027-01-20']") == 'Balls Visit'
    ev("()=>{showTop=true;allMealsActive=false;render()}"); p.wait_for_timeout(400); assert p.get_by_text('Balls Visit').count(); undo(); assert ['2027-01-16', 'Pizza night'] in plans() and len(plans()) == 1, plans()
    # a trip day in this week goes straight onto the week; a reload keeps it all
    openit(905); pick('Planned trips'); pick('Sat, Dec 26'); pick('Fri, Jan 15'); save(); assert on('2026-12-26') == 'Shrimp tacos'; p.reload(); p.wait_for_timeout(1200); assert on('2026-12-26') == 'Shrimp tacos' and ['2027-01-15', 'Shrimp tacos'] in plans() and not p.get_by_text('needs recovery').count()
    # with the Meals page left on Next week, This week still means this week; also when the recipe moves from another day
    ev('()=>{rotationWeekOffset=1;renderList({readOnly:true})}'); nxt = ev('(previewMealPlanAdvance(null,null,activePlanId).entries).map(e=>[e.day,e.meal?.name])'); openit(905); pick('Sunday')
    save()
    if p.get_by_text('already planned for').count(): p.locator('.meal-dialog-radio-choices input').first.click(); p.get_by_label('Confirm meal choice').click(); p.wait_for_timeout(700)
    err = d.locator('.recipe-bulk-error').inner_text() if d.count() else ''; print('moved', on('2026-12-27'), on('2026-12-26'), repr(err)); assert on('2026-12-27') == 'Shrimp tacos' and on('2026-12-26') != 'Shrimp tacos' and ev('rotationWeekOffset') == 1, err
    ev('()=>{rotationWeekOffset=0;renderList({readOnly:true})}')
    # a day with two groups still asks which one this week; the line shows once it is chosen
    ev("()=>{weekdayCategories.Friday=['Quick Pasta','Sheet Pan'];saveActiveMealPlan(false);persist();renderList()}"); openit(903); pick('Friday'); assert d.locator('.schedule-day-groups input').count() == 2 and d.get_by_label('Schedule selected days').is_disabled(); d.locator('.schedule-day-groups label').first.click(); assert d.get_by_label('Schedule selected days').is_enabled(); shot('groups'); save(); assert on('2026-12-25') == 'Honey garlic pork chops', on('2026-12-25')
    # paused recipe on next week: the master grocery list has it covered, otherwise its groceries are asked
    ev('()=>{window.keepMaster=ingredientMasterActive;ingredientMasterActive=()=>false}'); openit(904); pick('Next week'); pick('Wednesday'); save(); assert on('2026-12-30') == 'Paused pie' and p.locator('[role=dialog][aria-label="Edit groceries"]').count() == 1; p.go_back(); p.wait_for_timeout(300); ev('()=>{ingredientMasterActive=window.keepMaster}')
    # another meal tab: next week goes to that tab, which has no trips of its own
    ev("()=>{const a=activePlanId;createMealPlan('Lunch');loadMealPlan(a)}"); p.wait_for_timeout(500); openit(903); pick('Lunch'); pick('Next week'); pick('Thursday'); shot('tabs'); save()
    assert ev("plannedDateSlot(mealPlans.find(p=>p.name==='Lunch').id,'2026-12-31',true).mealName") == 'Honey garlic pork chops' and on('2026-12-31') != 'Honey garlic pork chops' and ev('mealPlans.find(p=>p.id===activePlanId).name') != 'Lunch'
    lunch = "mealPlans.find(p=>p.name==='Lunch').id"
    # a new week for every tab: what the Lunch tab had planned arrives too, in the same one Undo step; undone and started again it arrives again
    ev(f"()=>{{const m=meals.find(m=>m.id===903);scheduleRecipeOn(m,{lunch},['2027-01-07']);scheduleRecipeOn(m,activePlanId,['2027-01-07'])}}")
    ev("()=>{window.startWas=startNextWeekAllowed;startNextWeekAllowed=()=>true;}"); p.wait_for_timeout(300); lp = f"JSON.stringify(plannedMealsFor({lunch}).map(p=>[p.date,p.applied]))"; at = lambda: ev(f"plannedDateSlot({lunch},'2027-01-07',true)?.mealName")
    for turn in range(2):
        ev('()=>openRotateOptions(true)'); p.wait_for_timeout(300); d = p.locator('[role=dialog]').last
        if turn == 0: shot('newweek')
        d.get_by_role('button', name='Start next week').last.click(); p.wait_for_timeout(700); print('week', turn, ev(lp), at(), ev('history.length'))
        assert at() == 'Honey garlic pork chops' and on('2027-01-07') == 'Honey garlic pork chops', (at(), on('2027-01-07'))
        if turn == 0:
            for _ in range(4):
                if ev(f"plannedDateSlot({lunch},'2027-01-07',true)") is None: break
                ev("document.getElementById('undo').click()"); p.wait_for_timeout(400)
            assert ev(f"plannedDateSlot({lunch},'2027-01-07',true)") is None and ev('mealPlans.find(p=>p.id===activePlanId).name') != 'Lunch'
    for _ in range(4):
        if on('2027-01-07') is None: break
        ev("document.getElementById('undo').click()"); p.wait_for_timeout(400)
    ev('()=>{startNextWeekAllowed=window.startWas}')
    # a day the week can't take (forced here): nothing changes, and it says so
    was = on('2026-12-28'); ev('()=>{window.keepApply=applyRecipeBulk;applyRecipeBulk=()=>{throw Error("no")}}'); n = len(plans()); assert ev("scheduleRecipeOn(meals.find(m=>m.id===902),activePlanId,['2026-12-28'])") is False; ev('()=>{applyRecipeBulk=window.keepApply}'); assert on('2026-12-28') == was and len(plans()) == n and p.get_by_text('Nothing was changed.').count() == 1
    assert not errors, errors
    c.close(); print('PASS', name)


srv = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(ROOT))); threading.Thread(target=srv.serve_forever, daemon=True).start()
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path='/opt/pw-browsers/chromium')
    for n in ['index.html', 'meal-rotation-test.html']: run(b, f'http://127.0.0.1:{srv.server_port}/', n)
    b.close()
