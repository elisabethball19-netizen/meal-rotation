"""S297 (v1017): Schedule on the recipe page: the calendar at the end of its icon row, what the day has now, this week / next week / later, Undo, Back, tabs.
Both app files at 360px. Run: python3 tests/v1017_schedule_from_recipe_browser.py (shots in /tmp/v1017)"""
import json
import threading
from datetime import datetime, timezone
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT = Path(__file__).resolve().parents[1]
OUT = Path('/tmp/v1017'); OUT.mkdir(exist_ok=True)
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

    view = lambda i, ctx='null': (ev('([i])=>{if(recipeViewer)closeRecipeViewer()}', [i]), p.wait_for_timeout(300), ev("([i])=>openSavedMealRecipe(meals.find(m=>m.id===i),%s,null)" % ctx, [i]), p.wait_for_timeout(500), p.get_by_label('Show recipe tools').click(), p.wait_for_timeout(350))
    icon = lambda: p.locator('#recipeViewer .recipe-schedule')
    def openit(): tidy(); icon().click(); p.wait_for_timeout(250)
    note = lambda: p.locator('.recipe-schedule-note').inner_text()
    ok = lambda: p.locator('.plan-date-popup').get_by_label('Schedule recipe')
    def tap(date):
        while not p.locator(f'.plan-date-popup [data-date="{date}"]').count(): p.get_by_label('Next month').click()
        p.locator(f'.plan-date-popup [data-date="{date}"]').click(); return note()
    save = lambda: (ok().click(), p.wait_for_timeout(500))
    toast = lambda: p.locator('.serving-undo-toast')
    on = lambda date: ev("d=>{const s=plannedDateSlot(activePlanId,d,true);return s?.mealName??null}", date)
    week = lambda: ev("[...recipePlanEntries(activePlanId),...(previewMealPlanAdvance(null,null,activePlanId)?.entries||[])].map(e=>[e.day,e.cat,e.meal?.name])")
    still = lambda: p.locator('#recipeViewer').count() == 1

    # the icon ends the row under the title, the same size and line as its neighbours, inside the screen; also with a hidden timer's icon after it
    view(905); g = ev("[...document.querySelectorAll('.recipe-title-actions button')].map(b=>{const r=b.getBoundingClientRect(),s=b.querySelector('svg').getBoundingClientRect();return [b.getAttribute('aria-label'),r.left,r.right,r.top,r.width,s.width]})")
    print(g); assert g[-1][0] == 'Schedule recipe' and len({round(x[3]) for x in g}) == 1 and g[-1][2] <= 360 and g[-1][4:] == g[-2][4:], g
    shot('row')
    ev("()=>{localStorage.setItem(AI_FEATURES_KEY,'on');cookingTimers.push({id:'t1',recipeId:'905',recipeName:'Shrimp tacos',status:'paused',remaining:60000,duration:60000,remainingMs:60000});renderRecipeViewer();hideRecipeCookingTimer('t1')}"); p.wait_for_timeout(200)
    g = ev("[...document.querySelectorAll('.recipe-title-actions button')].map(b=>{const r=b.getBoundingClientRect();return [b.getAttribute('aria-label'),r.left,r.right,r.top]})"); print(g); shot('row-full'); assert max(x[2] for x in g) <= 350 and len({x[3] for x in g}) == 1, g
    ev("()=>{cookingTimers.length=0;renderRecipeViewer()}")
    # nothing picked: the check waits; X and phone Back save nothing and leave the recipe open
    before = ev('captureState()'); openit(); assert note() == 'Tap a day.' and ok().is_disabled()
    had = on('2026-12-26'); assert had and tap('2026-12-26') == f'Sat, Dec 26 has {had}. Tap the check to replace it.', (had, note()); shot('replace')
    p.locator('.plan-date-popup').get_by_label('Cancel').click(); p.wait_for_timeout(300); assert still() and ev('captureState()') == before
    openit(); tap('2026-12-26'); p.go_back(); p.wait_for_timeout(400); assert still() and not p.locator('.plan-date-popup').count() and ev('captureState()') == before, 'Back'
    assert p.locator('.plan-date-popup').count() == 0
    # this week: replaces that day, one Undo step, Undo puts the old meal back with the recipe still open
    w0 = week(); openit(); assert p.locator('.plan-date-popup [data-date="2026-12-24"]').is_disabled(); tap('2026-12-26'); save(); assert on('2026-12-26') == 'Shrimp tacos' and still()
    assert 'Scheduled for Sat, Dec 26' in toast().inner_text(); p.screenshot(path=str(OUT / f'{tag}-toast.png'))
    print([x for x in zip(w0, week()) if x[0] != x[1]])
    toast().get_by_text('Undo').click(); p.wait_for_timeout(500); assert on('2026-12-26') == had and week() == w0 and still() and not plans(), (on('2026-12-26'), plans())
    ev("document.getElementById('redo').click()"); p.wait_for_timeout(400); assert on('2026-12-26') == 'Shrimp tacos' and len(plans()) == 1
    openit(); assert tap('2026-12-26') == 'Already planned for Sat, Dec 26.' and ok().is_disabled(); shot('already')
    # next week and later; a far day that already has a plan names it
    n = on('2026-12-30'); assert tap('2026-12-30') == f'Wed, Dec 30 has {n}. Tap the check to replace it. Also planned for Sat, Dec 26.', note(); save(); assert on('2026-12-30') == 'Shrimp tacos'
    openit(); assert tap('2027-01-14').startswith('Thu, Jan 14 has no meal yet. Also planned for'), note(); save(); assert ['2027-01-14', 'Shrimp tacos'] in plans()
    view(901); shot('long-row'); openit(); assert tap('2027-01-14') == 'Thu, Jan 14 has Shrimp tacos. Tap the check to replace it.', note(); shot('long'); save(); assert [x for x in plans() if x[0] == '2027-01-14'] == [['2027-01-14', LONG]]
    toast().get_by_text('Undo').click(); p.wait_for_timeout(400); assert ['2027-01-14', 'Shrimp tacos'] in plans()
    # saved for good: a reload keeps it all
    ev("()=>{closeRecipeViewer()}"); p.wait_for_timeout(500); p.reload(); p.wait_for_timeout(1200); assert on('2026-12-26') == on('2026-12-30') == 'Shrimp tacos' and len(plans()) == 3, plans()
    assert p.get_by_text('needs recovery').count() == 0
    # opened from its own day on the week: another day is added, its own stays
    view(905, "cookingContext(activePlanId,'Saturday',recipePlanEntries(activePlanId).find(e=>e.day==='Saturday').cat,meals.find(m=>m.id===905),null)"); openit(); tap('2026-12-27'); save(); assert on('2026-12-27') == on('2026-12-26') == 'Shrimp tacos', (on('2026-12-27'), on('2026-12-26'))
    # a paused recipe: scheduled, then its groceries are asked, like Schedule on the Recipes page
    view(904); openit(); tap('2026-12-29'); save(); assert on('2026-12-29') == 'Paused pie' and p.locator('[role=dialog]').count() == 1, 'the master grocery list already chose them'
    toast().get_by_text('Undo').click(); p.wait_for_timeout(300); ev('()=>{window.keepMaster=ingredientMasterActive;ingredientMasterActive=()=>false}'); openit(); tap('2026-12-29'); save(); assert on('2026-12-29') == 'Paused pie' and p.locator('[role=dialog]').count() == 2; shot('paused'); assert ev("document.elementFromPoint(180,500).closest('[role=dialog]').getAttribute('aria-label')") == 'Edit groceries', 'in front of the recipe'
    p.go_back(); p.wait_for_timeout(400); assert still() and p.locator('[role=dialog]').count() == 1, 'Back closes the groceries first'
    ev('()=>{ingredientMasterActive=window.keepMaster}')
    # a recipe in no group, a side, a typed dinner already there, a day left empty, a leftovers day
    ev("()=>{const add=(id,name,cat)=>meals.push({...JSON.parse(JSON.stringify(meals.find(m=>m.id===902))),id,name,cat,lastCooked:null});add(921,'No group stew','');meals.at(-1).rotation=false;meals.at(-1).recipeStatus='up-next';add(922,'Green salad',cats.find(c=>!groupUsesRotation(c))||cats[0]);persist();const l=plannedMealsFor();putPlannedMeal(l,'2027-01-20',{custom:true,name:'Dinner out'});putPlannedMeal(l,'2026-12-28',{custom:true,name:'Pizza night'});savePlannedMeals(activePlanId,l)}")
    view(921); openit(); assert 'has Dinner out. Tap the check' in tap('2027-01-20'); save(); assert ['2027-01-20', 'No group stew'] in plans(); p.keyboard.press('Escape'); p.wait_for_timeout(300)
    if not still(): view(921)
    openit(); print(tap('2026-12-28')); assert 'Pizza night' in note(); save(); assert on('2026-12-28') == 'No group stew', on('2026-12-28')
    ev("()=>document.querySelectorAll('.recipe-bulk-dialog').forEach(d=>d.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape'})))"); p.wait_for_timeout(300)
    ev("()=>{mealPlans.find(p=>p.id===activePlanId).leftoverDaysV1=['Thursday'];delete weekdayCategories.Thursday;saveActiveMealPlan(false);persist();renderList()}")
    view(922); openit(); print('leftovers day:', tap('2026-12-31'), ok().is_disabled())
    if not ok().is_disabled(): save(); print(on('2026-12-31'), plans())
    # more than one meal tab: the tab can be chosen
    ev("()=>{if(recipeViewer)closeRecipeViewer()}"); p.wait_for_timeout(300); ev("()=>{const a=activePlanId;createMealPlan('Lunch');loadMealPlan(a)}"); p.wait_for_timeout(500)
    view(903); openit(); tap('2027-01-14'); assert 'Shrimp tacos' in note(); p.get_by_label('Lunch', exact=True).check(); assert 'no meal yet' in note(), note(); shot('tabs'); save()
    lunch = "mealPlans.find(p=>p.name==='Lunch').id"; assert ev(f'plannedMealsFor({lunch}).length') == 1 and ['2027-01-14', 'Shrimp tacos'] in plans()
    openit(); p.get_by_label('Lunch', exact=True).check(); tap('2026-12-27'); print(note()); save(); assert ev(f"plannedDateSlot({lunch},'2026-12-27',true).mealName") == 'Honey garlic pork chops' and on('2026-12-27') == 'Shrimp tacos'
    toast().get_by_text('Undo').click(); p.wait_for_timeout(400); assert ev(f"plannedDateSlot({lunch},'2026-12-27',true).mealName") is None
    # a new week for every tab: what the Lunch tab had planned arrives too, in the same one Undo step; undone and started again it arrives again
    openit(); p.get_by_label('Lunch', exact=True).check(); tap('2027-01-07'); save(); openit(); tap('2027-01-07'); save()
    ev("()=>{window.startWas=startNextWeekAllowed;startNextWeekAllowed=()=>true;closeRecipeViewer()}"); p.wait_for_timeout(300); lp = f"JSON.stringify(plannedMealsFor({lunch}).map(p=>[p.date,p.applied]))"; at = lambda: ev(f"plannedDateSlot({lunch},'2027-01-07',true)?.mealName")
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
    ev('()=>{startNextWeekAllowed=window.startWas}'); view(903)
    # a day the week can't take it (forced here): nothing changes, and it says so
    was = ev('captureState()'); ev('()=>{window.keepApply=applyRecipeBulk;applyRecipeBulk=()=>{throw Error("no")}}'); openit(); tap('2026-12-27'); save(); assert p.get_by_text('Could not schedule this recipe for Sun, Dec 27. Nothing was changed.').count() == 1 and not toast().count()
    ev('()=>{applyRecipeBulk=window.keepApply}'); assert on('2026-12-27') == 'Shrimp tacos' and '2026-12-27' in [x[0] for x in plans()] and [x for x in plans() if x[0] == '2026-12-27'][0][1] == 'Shrimp tacos', plans(); p.keyboard.press('Enter'); p.wait_for_timeout(300)
    # someone who picks their own meals
    ev("()=>{closeRecipeViewer()}"); p.wait_for_timeout(300); ev('()=>{setAppPlansMeals(false);renderList()}'); view(902); openit(); t = tap('2027-01-01'); print('own:', t); save(); assert on('2027-01-01') == 'Baked ziti'
    # looking at the other version of a recipe: no Schedule, like the pencil
    ev("()=>{const m=meals.find(m=>m.id===902);m.aiAltVersion={ingredients:['x'],instructions:[],notes:''};setViewingOtherVersion(m,true);renderRecipeViewer()}"); assert not icon().count()
    assert not errors, errors
    c.close(); print('PASS', name)


srv = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(ROOT))); threading.Thread(target=srv.serve_forever, daemon=True).start()
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path='/opt/pw-browsers/chromium')
    for n in ['index.html', 'meal-rotation-test.html']: run(b, f'http://127.0.0.1:{srv.server_port}/', n)
    b.close()
