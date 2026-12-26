"""v1025 (S304, S305): 'Empty day' (was 'Skip meal') on Next week, tapped on the real cards at 360px in both app files.
Picking your own meals: it empties a picked day, a day from Schedule or Plan ahead, and one with a side; Undo, Redo, Restore meal, reload, Change meal, a pinned meal;
Start next week keeps the day empty, keeps another uncooked meal that moves there, and adds no meal group to the day. App-planned weeks: a group's day and a day without groups;
turning the app's planning on fills an emptied day. Run: python3 tests/v1025_empty_day_next_week_browser.py (shots in /tmp/v1025)"""
import json, sys, threading
from datetime import datetime, timezone
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT = Path(__file__).resolve().parents[1]
OUT = Path('/tmp/v1025'); OUT.mkdir(exist_ok=True)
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
    tab = lambda t: (p.get_by_text(t, exact=True).first.click(), p.wait_for_timeout(350))
    def choose(meal):
        p.locator('.weekday-chooser-search').fill(meal); p.wait_for_timeout(250); p.locator('.weekday-meal-picker [data-meal-id]').filter(has_text=meal).first.click(); p.wait_for_timeout(120); p.locator('.weekday-meal-picker').get_by_label('Save', exact=True).click(); p.wait_for_timeout(450)
    def pick(day, meal): p.get_by_label('Choose a meal for ' + day, exact=True).click(); p.wait_for_timeout(250); choose(meal)
    card = lambda d: p.locator('#list .plan-meal-card[data-schedule-day=%s]' % d).first
    def tap(day, label):
        c = card(day)
        if not c.locator('.shared-meal-actions').is_visible(): c.locator('.meal-actions-toggle').click(); p.wait_for_timeout(250)
        b = c.locator('.shared-meal-actions').get_by_role('button', name=label, exact=True).first; b.click(); p.wait_for_timeout(450)
    groups = lambda: ev('JSON.stringify(mealPlans[0].weekdayCategories)')
    advance = lambda keep=(): (p.get_by_role('button', name='Start next week', exact=True).first.click(), p.wait_for_timeout(300), [p.locator('.start-week-choice').filter(has_text=k).locator('input').first.uncheck() for k in keep], p.locator('.start-next-week-dialog').get_by_role('button', name='Start next week →').click(), p.wait_for_timeout(700))
    # --- app-planned weeks: a day with a group
    tab('Next week'); before = nextw(); assert len(before) == 7, before; tap('Tuesday', 'Empty day'); assert 'Tue' not in nextw() and len(nextw()) == 6, nextw(); shot('1-app-planned')
    assert p.get_by_text('Skip meal').count() == 0
    undo(); assert nextw() == before, nextw(); redo(); assert 'Tue' not in nextw(); tap('Tuesday', 'Restore meal'); assert nextw() == before, nextw()
    # a planned meal emptied on Next week is no longer listed under Planned ahead on This week
    ev("()=>savePlannedMeals(activePlanId,[{id:'pa',date:'2027-01-01',mealId:'902'}],{},new Set(['2027-01-01']))"); p.wait_for_timeout(400); assert nextw()['Fri'] == 'Baked ziti', nextw(); tap('Friday', 'Empty day'); assert 'Fri' not in nextw()
    tab('This week'); assert 'Baked ziti' not in week().values() and 'Baked ziti' not in p.locator('#list').inner_text(); undo(); undo()
    # a day without groups
    ev("()=>{weekdayCategories.Saturday=[EMPTY_DAY_ASSIGNMENT];saveActiveMealPlan();persist();renderList()}"); p.wait_for_timeout(300); tab('Next week'); assert 'Sat' not in nextw(), nextw(); g0 = groups()
    tap('Saturday', 'Choose meal'); choose('Baked ziti'); assert nextw()['Sat'] == 'Baked ziti', nextw(); tap('Saturday', 'Empty day'); assert 'Sat' not in nextw(), nextw(); tap('Saturday', 'Restore meal'); assert nextw()['Sat'] == 'Baked ziti'; tap('Saturday', 'Empty day'); p.reload(); p.wait_for_timeout(1000); assert 'Sat' not in nextw()
    p.clock.set_fixed_time(datetime(2026, 12, 27, 19, tzinfo=timezone.utc)); ev('()=>renderList()'); base = ev('captureState()'); advance(); assert 'Sat' not in week() and 'Baked ziti' not in week().values(), week(); undo(); assert groups() == g0
    # --- picking your own meals
    p.clock.set_fixed_time(datetime(2026, 12, 23, 19, tzinfo=timezone.utc)); ev("()=>{setAppPlansMeals(false);const pl=mealPlans[0];pl.occasionalMeals={};delete pl.pendingNextWeekV1;if(pl.weekSchedule)pl.weekSchedule.slots={};saveActiveMealPlan();persist();renderList()}"); p.wait_for_timeout(400); assert not ev('appPlansMeals()')
    tab('Next week'); assert nextw() == {}, nextw(); g1 = groups()
    pick('Friday', LONG); ev("()=>savePlannedMeals(activePlanId,[{id:'pb',date:'2027-01-02',mealId:'902'}],{},new Set(['2027-01-02']))"); p.wait_for_timeout(400); assert nextw() == {'Fri': LONG, 'Sat': 'Baked ziti'}, nextw()
    card('Friday').locator('.meal-actions-toggle').click(); p.wait_for_timeout(300); shot('2-own-open'); assert fits(); card('Friday').locator('.meal-actions-toggle').click(); p.wait_for_timeout(200)
    tap('Friday', 'Empty day'); assert nextw() == {'Sat': 'Baked ziti'}, nextw(); tap('Saturday', 'Empty day'); assert nextw() == {}, nextw(); assert [t[1] for t in texts()] == ['Choose a meal'] * 7, texts(); shot('3-own-emptied')
    undo(); assert nextw() == {'Sat': 'Baked ziti'}; undo(); assert len(nextw()) == 2; redo(); redo(); assert nextw() == {}
    p.reload(); p.wait_for_timeout(1000); assert nextw() == {}; ev('()=>validateBackupStorage(captureBackupStorage())'); assert 'Baked ziti' not in p.locator('#list').inner_text(); tab('Next week')
    tap('Saturday', 'Restore meal'); assert nextw() == {'Sat': 'Baked ziti'}, nextw(); tap('Saturday', 'Change meal'); choose('Lemon pea pasta'); assert nextw() == {'Sat': 'Lemon pea pasta'}; tap('Saturday', 'Empty day'); assert nextw() == {}
    # taps made before this fix left a stray note under the recipe's group: it must not touch the day or its groups
    pick('Tuesday', 'Lemon pea pasta'); ev("()=>{const pl=mealPlans[0];pl.pendingNextWeekV1.choices[pendingChoiceKey('Tuesday','Quick Pasta')]={day:'Tuesday',groupId:groupIdentity('Quick Pasta',true),mealId:'902',provenance:'manual',empty:true};saveActiveMealPlan();persist();renderList()}"); assert nextw() == {'Tue': 'Lemon pea pasta'}, nextw()
    # this week's uncooked Friday meal moves to the emptied Friday
    tab('This week'); pick('Friday', 'Baked ziti'); p.clock.set_fixed_time(datetime(2026, 12, 27, 19, tzinfo=timezone.utc)); ev('()=>renderList()'); advance(('Baked ziti',)); assert week() == {'Tue': 'Lemon pea pasta', 'Fri': 'Baked ziti'} and groups() == g1, (week(), groups())
    # a pinned meal, picked and typed, can be emptied for next week and comes back with Restore
    ev("()=>{const pl=mealPlans[0],e=getDisplayedWeekdayMeals().find(x=>x.day==='Friday');pl.pinnedMealsV1={[slotPinKey(e)]:String(e.meal.id)};saveActiveMealPlan();persist();renderList()}"); tab('Next week'); assert nextw() == {'Fri': 'Baked ziti'}, nextw(); tap('Friday', 'Empty day'); assert nextw() == {}, nextw(); tap('Friday', 'Restore meal'); assert nextw() == {'Fri': 'Baked ziti'}, nextw(); undo(); undo()
    ev("()=>{delete mealPlans[0].pinnedMealsV1;saveOneTimeMeal('Sunday','@day','Dinner out');const pl=mealPlans[0],e=getDisplayedWeekdayMeals().find(x=>x.day==='Sunday');pl.pinnedMealsV1={[slotPinKey(e)]:String(e.meal.id)};saveActiveMealPlan();persist();renderList()}"); p.wait_for_timeout(300); assert nextw() == {'Sun': 'Dinner out'}, nextw(); tap('Sunday', 'Empty day'); assert nextw() == {}, nextw(); tap('Sunday', 'Restore meal'); assert nextw() == {'Sun': 'Dinner out'}, nextw()
    # This week's button does the same
    tab('This week'); tap('Friday', 'Empty day'); assert 'Fri' not in week(), week(); undo(); assert week()['Fri'] == 'Baked ziti'
    # turning the app's planning on: an emptied day fills in
    ev("()=>{delete mealPlans[0].pinnedMealsV1;persist();renderList()}"); tab('Next week'); pick('Wednesday', 'Baked ziti'); tap('Wednesday', 'Empty day'); ev('()=>setAppPlansMeals(true)'); p.wait_for_timeout(400); assert 'Wed' in nextw(), nextw()
    assert not errors, errors
    print('PASS', name)


server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(ROOT))); threading.Thread(target=server.serve_forever, daemon=True).start()
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
    files = sys.argv[1:] or ['index.html', 'meal-rotation-test.html']
    if files == ['meal-rotation-test.html']: files.insert(0, 'index.html')  # the test page starts from the sample week made there
    for f in files: run(b, f'http://127.0.0.1:{server.server_port}/', f)
    b.close()
