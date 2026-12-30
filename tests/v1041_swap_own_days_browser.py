"""S314: Swap day under Change meal for people who pick their own meals: this week and Next week, full and empty days, typed dinners; sides and sizes go
along; Undo, Redo, Back, reload and Start next week. Both app files at 360px. Run: python3 tests/v1041_swap_own_days_browser.py (shots in /tmp/v1041)"""
import json, sys, threading
from datetime import datetime, timezone
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT = Path(__file__).resolve().parents[1]
OUT = Path('/tmp/v1041'); OUT.mkdir(exist_ok=True)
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
    fits = lambda: p.evaluate('document.documentElement.scrollWidth<=innerWidth')
    def pick(day, meal):
        p.get_by_label('Choose a meal for ' + day, exact=True).click(); p.wait_for_timeout(250)
        p.locator('.weekday-chooser-search').fill(meal); p.wait_for_timeout(200)
        p.locator('.weekday-meal-picker [data-meal-id]').filter(has_text=meal).first.click(); p.wait_for_timeout(120); p.locator('.weekday-meal-picker').get_by_label('Save', exact=True).click(); p.wait_for_timeout(400)
    def swap(day, to, button='Change meal', label=None):  # card > Change meal > Swap day > the other day > Save
        ev("()=>document.querySelectorAll('#aiToast').forEach(e=>e.remove())"); card = p.locator('#list .plan-meal-card[data-schedule-day=%s]' % day).first
        if not card.get_by_text(button, exact=True).first.is_visible(): card.locator('[aria-label^="Meal actions"]').first.click(); p.wait_for_timeout(350)
        card.get_by_text(button, exact=True).first.click(); p.wait_for_timeout(400); b2 = p.locator('.weekday-swap-open'); assert b2.count() == 1 and b2.is_visible()
        if label: shot(label + '-change-meal')
        b2.click(); p.wait_for_timeout(300); rows = p.locator('.week-swap-pick-dialog .week-swap-row'); assert rows.count() == 7 and rows.filter(has_text=day).first.is_disabled()
        rows.filter(has=p.locator('strong', has_text=to)).first.click(); p.wait_for_timeout(100)
        if label: shot(label + '-swap')
        p.locator('.week-swap-pick-dialog').get_by_label('Save', exact=True).click(); p.wait_for_timeout(600)
        assert p.locator('.week-swap-pick-dialog,.weekday-meal-picker,.plan-meal-picker').count() == 0
    tab = lambda t: (p.get_by_text(t, exact=True).first.click(), p.wait_for_timeout(300))
    at = lambda *a: p.clock.set_fixed_time(datetime(*a, 19, tzinfo=timezone.utc)) or ev('()=>renderList()')
    def start_week():  # nothing was cooked: every meal comes along
        p.get_by_role('button', name='Start next week', exact=True).first.click(); p.wait_for_timeout(300)
        for box in p.locator('.start-week-choice input:enabled').all(): box.uncheck()
        p.locator('.start-next-week-dialog').get_by_role('button', name='Start next week →').click(); p.wait_for_timeout(700)
    T, S, L, Z, P = 'Tomato & chickpea pasta', 'Sheet-pan chicken & potatoes', 'Skillet lemon chicken', 'Baked ziti', 'Lemon pea pasta'
    # app-planned weeks: Next week's swap takes the side along too
    mains = nextw(); assert ev("weekSwapTargets(mealPlans[0].id,'Monday',previewMealPlanAdvance().entries.find(e=>e.day==='Monday'&&e.linkedTo==null).cat,String(previewMealPlanAdvance().entries.find(e=>e.day==='Monday'&&e.linkedTo==null).meal.id),1).filter(t=>!t.disabled).length") >= 5
    SIDE = """day=>{const pv=previewMealPlanAdvance(),e=pv.entries.find(x=>x.day===day&&x.linkedTo==null&&!x.servingParentId),t=servingTarget(pv.plan,e,1),s=servingSides(pv.plan,e,pv.entries);saveServingSession(t,[...s,{id:'s1',type:'simple',name:'Green salad',ingredients:[],always:false}],JSON.stringify(s))}"""
    SIDES = """()=>{const pv=previewMealPlanAdvance();return Object.fromEntries(pv.entries.filter(x=>x.linkedTo==null&&!x.servingParentId&&!x.meal.temporaryMeal).map(e=>[e.day.slice(0,3),servingSides(pv.plan,e,pv.entries).filter(s=>s.name==='Green salad').length]).filter(x=>x[1]))}"""
    ev(SIDE, 'Monday'); assert ev(SIDES) == {'Mon': 1}, ev(SIDES); tab('Next week'); ev("()=>{const es=previewMealPlanAdvance().entries,m=es.find(e=>e.day==='Monday'&&e.linkedTo==null),pl=mealPlans[0],t=weekSwapTargets(pl.id,'Monday',m.cat,String(m.meal.id),1).find(t=>t.day==='Tuesday');applyWeekSwap(pl.id,'Monday',m.cat,m.meal,1,t)}"); p.wait_for_timeout(300)
    n = nextw(); assert n['Mon'] == mains['Tue'] and n['Tue'] == mains['Mon'] and ev(SIDES) == {'Tue': 1}, (mains, n, ev(SIDES)); undo(); assert nextw() == mains and ev(SIDES) == {'Mon': 1}; undo(); tab('This week')
    # --- picking your own meals, this week
    ev("()=>{setAppPlansMeals(false);const o=mealPlans[0].occasionalMeals;mealPlans[0].occasionalMeals={Monday:o.Monday,Wednesday:o.Wednesday,Friday:o.Friday};saveActiveMealPlan();persist();renderList()}"); p.wait_for_timeout(300)
    w0 = {'Mon': T, 'Wed': S, 'Fri': L}; assert week() == w0, week()
    swap('Wednesday', 'Friday'); w1 = {'Mon': T, 'Wed': L, 'Fri': S}; assert week() == w1, week(); undo(); assert week() == w0; redo(); assert week() == w1
    swap('Thursday', 'Monday', 'Choose meal'); w2 = {'Thu': T, 'Wed': L, 'Fri': S}; assert week() == w2, week()
    # --- next week: two meals, an empty day, a side and a size that go along
    tab('Next week'); assert nextw() == {}; pick('Tuesday', P); pick('Thursday', LONG); ev(SIDE, 'Tuesday')
    SIZE = "()=>{const pv=previewMealPlanAdvance();return Object.fromEntries(pv.entries.filter(x=>x.linkedTo==null&&!x.servingParentId).map(e=>[e.day.slice(0,3),planEntryMultiplier(pv.plan,e,true)]).filter(x=>x[1]!==1))}"
    ev("()=>{const pv=previewMealPlanAdvance(),e=pv.entries.find(x=>x.day==='Tuesday'&&x.linkedTo==null),c=pendingContext(pv.plan,e);occurrenceScales.occurrences[scaleOccurrenceKey(c)]={context:c,multiplier:2};writeOccurrenceScales(occurrenceScales);clearAllocationMemo();renderList()}"); p.wait_for_timeout(200); assert ev(SIDES) == {'Tue': 1} and ev(SIZE) == {'Tue': 2}, (ev(SIDES), ev(SIZE))
    swap('Tuesday', 'Thursday', label='1'); n1 = {'Tue': LONG, 'Thu': P}; assert nextw() == n1 and ev(SIDES) == {'Thu': 1} and ev(SIZE) == {'Thu': 2}, (nextw(), ev(SIDES), ev(SIZE)); shot('2-after')
    undo(); assert nextw() == {'Tue': P, 'Thu': LONG} and ev(SIDES) == {'Tue': 1} and ev(SIZE) == {'Tue': 2}, (nextw(), ev(SIZE)); redo(); assert nextw() == n1 and ev(SIZE) == {'Thu': 2}, (nextw(), ev(SIZE), ev('JSON.stringify(occurrenceScales.occurrences)'))
    swap('Thursday', 'Saturday'); assert nextw() == {'Tue': LONG, 'Sat': P} and ev(SIDES) == {'Sat': 1} and ev(SIZE) == {'Sat': 2}, nextw()
    assert ev("Object.values(mealPlans[0].pendingNextWeekV1.choices).map(c=>[c.day,!!c.empty])") == [['Tuesday', False], ['Saturday', False]] or len(ev("Object.values(mealPlans[0].pendingNextWeekV1.choices)")) == 2
    swap('Friday', 'Saturday', 'Choose meal', label='3-empty'); assert nextw() == {'Tue': LONG, 'Fri': P}, nextw()
    # Cancel and Back change nothing
    p.locator('#list .plan-meal-card[data-schedule-day=Monday]').get_by_text('Choose meal', exact=True).first.click() if p.locator('#list .plan-meal-card[data-schedule-day=Monday]').get_by_text('Choose meal', exact=True).first.is_visible() else (p.locator('#list .plan-meal-card[data-schedule-day=Monday] [aria-label^="Meal actions"]').first.click(), p.wait_for_timeout(300), p.locator('#list .plan-meal-card[data-schedule-day=Monday]').get_by_text('Choose meal', exact=True).first.click())
    p.wait_for_timeout(300); ev("()=>document.querySelectorAll('#aiToast').forEach(e=>e.remove())"); p.locator('.weekday-swap-open').click(); p.wait_for_timeout(300); p.locator('.week-swap-pick-dialog .week-swap-row').nth(1).click(); p.go_back(); p.wait_for_timeout(400); assert p.locator('.week-swap-pick-dialog').count() == 0 and p.locator('.weekday-meal-picker').count() == 1
    p.locator('.weekday-meal-picker').get_by_label('Cancel', exact=False).first.click(); p.wait_for_timeout(300); assert nextw() == {'Tue': LONG, 'Fri': P}
    # --- a typed dinner on Next week swaps from its own card and from another day's
    G = 'Dinner at Grandma’s'; ev("name=>{const d=[...plannedMealsFor()];putPlannedMeal(d,'2027-01-03',{custom:true,name});savePlannedMeals(activePlanId,d)}", G); p.wait_for_timeout(300)  # typed in Plan ahead
    n2 = {'Tue': LONG, 'Fri': P, 'Sun': G}; assert nextw() == n2, nextw()
    swap('Sunday', 'Friday', label='4-typed'); n3 = {'Tue': LONG, 'Fri': G, 'Sun': P}; assert nextw() == n3, nextw(); undo(); assert nextw() == n2, nextw(); redo(); assert nextw() == n3, nextw()
    swap('Tuesday', 'Friday'); assert nextw() == {'Tue': G, 'Fri': LONG, 'Sun': P}, nextw()
    swap('Tuesday', 'Monday'); n4 = {'Mon': G, 'Fri': LONG, 'Sun': P}; assert nextw() == n4, nextw(); assert fits()
    ev('()=>validateBackupStorage(captureBackupStorage())'); p.reload(); p.wait_for_timeout(1000); assert nextw() == n4 and week() == w2, (nextw(), week())
    # --- the new week: swapped days hold, uncooked meals come along on their new day
    tab('Next week'); swap('Friday', 'Tuesday'); tab('This week'); at(2026, 12, 27); start_week()
    if p.get_by_label('Confirm meal choice').count(): raise AssertionError('no day clashes')
    assert week() == {'Mon': G, 'Tue': LONG, 'Wed': L, 'Thu': T, 'Fri': S, 'Sun': P} and nextw() == {}, (week(), nextw())
    # a pinned meal swapped for this week goes back to its own day
    ev("()=>{const pl=mealPlans[0],e=recipePlanEntries(pl.id).find(x=>x.day==='Friday');setSlotPin(pl,e,true);persist();renderList()}"); at(2026, 12, 30); assert nextw() == {'Fri': S}, nextw()
    swap('Friday', 'Saturday'); assert week().get('Sat') == S and 'Fri' not in week() and nextw() == {'Fri': S}, (week(), nextw())
    # and one swapped on Next week only moves for that week's plan
    tab('Next week'); swap('Friday', 'Tuesday'); assert nextw() == {'Tue': S}, nextw(); undo(); assert nextw() == {'Fri': S}
    assert not errors, errors
    print('PASS', name)


server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(ROOT))); threading.Thread(target=server.serve_forever, daemon=True).start()
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
    files = sys.argv[1:] or ['index.html', 'meal-rotation-test.html']
    if files == ['meal-rotation-test.html']: files.insert(0, 'index.html')  # the test page starts from the sample week made there
    for f in files: run(b, f'http://127.0.0.1:{server.server_port}/', f)
    b.close()
