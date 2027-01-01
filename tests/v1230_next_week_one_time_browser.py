"""S474: a one-time meal (and a new recipe) typed in Change meal on Next week: days with a group, without one, with two groups, emptied days, trip days,
and weeks picked by hand; cancel, Undo, Redo, reload, groceries, Start next week. Both app files at 360px.
Run: python3 tests/v1230_next_week_one_time_browser.py (shots in /tmp/v1230)"""
import json, sys, threading
from datetime import datetime, timezone
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT = Path(__file__).resolve().parents[1]
OUT = Path('/tmp/v1230'); OUT.mkdir(exist_ok=True)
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
    tab = lambda t: (p.get_by_text(t, exact=True).first.click(), p.wait_for_timeout(250))
    at = lambda *a: p.clock.set_fixed_time(datetime(*a, 19, tzinfo=timezone.utc)) or ev('()=>renderList()')
    def start_week(cooked=True):
        p.get_by_role('button', name='Start next week', exact=True).first.click(); p.wait_for_timeout(300)
        for box in p.locator('.start-week-choice input:enabled').all(): box.check() if cooked else box.uncheck()
        p.locator('.start-next-week-dialog').get_by_role('button', name='Start next week →').click(); p.wait_for_timeout(700)
    mains = lambda w: ev("w=>(w?previewMealPlanAdvance().entries:recipePlanEntries(activePlanId)).filter(e=>e.linkedTo==null&&!e.servingParentId).map(e=>[e.day.slice(0,3),e.cat,e.meal.name])", w)
    on = lambda day, w=1: [m[2] for m in mains(w) if m[0] == day]
    picker = p.locator('.weekday-meal-picker'); S = lambda: picker.get_by_label('Save', exact=True)
    def choose(day, text, n=0, kind='once', save=True, shot_as=None):  # card > Change / Choose meal > type > the Add row > check
        ev("()=>document.querySelectorAll('#aiToast').forEach(e=>e.remove())"); card = p.locator('#list .plan-meal-card[data-schedule-day=%s]' % day).nth(n)
        b = card.get_by_text('Change meal', exact=True).or_(card.get_by_text('Choose meal', exact=True)).first
        if not b.is_visible(): card.locator('.meal-actions-toggle').first.click(); p.wait_for_timeout(250)
        b.click(); p.wait_for_timeout(250); p.locator('.weekday-chooser-search').fill(text); p.wait_for_timeout(150)
        rows = p.locator('.weekday-add-row'); assert [r.inner_text().split('\n')[-1] for r in rows.all()][:1] == ['as a one-time meal'], rows.all_inner_texts()
        p.locator('.weekday-add-row[data-add=%s]' % kind).click(); p.wait_for_timeout(100)
        if shot_as: shot(shot_as)
        if save: S().click(); p.wait_for_timeout(500)
    G = 'Dinner at Grandma’s with everyone from the whole family'
    ev("""()=>{weekdayCategories={Monday:['Quick Pasta'],Tuesday:[],Wednesday:['Slow Cooker / Soup'],Thursday:['Quick Pasta'],Friday:['Slow Cooker / Soup','Quick Pasta'],Saturday:['Quick Pasta'],Sunday:[]};weekdayMealOverrides={};
     for(let i=1;i<9;i++)for(const cat of ['Quick Pasta','Slow Cooker / Soup'])meals.push({...JSON.parse(JSON.stringify(meals[0])),id:1000+i+(cat==='Quick Pasta'?0:50),name:(cat==='Quick Pasta'?'Pasta ':'Soup ')+i,cat,rotation:true,recipeStatus:'rotation',ingredients:['1 lb '+cat+i]});id=1200;
     mealPlans[0].occasionalMeals={};saveActiveMealPlan();persist();renderList()}"""); p.wait_for_timeout(300)
    this = mains(0); before = mains(1); assert len(on('Fri')) == 2, before
    tab('Next week')
    # a day with a group: cancel and Back change nothing; the check adds it on that week only
    choose('Wednesday', G, save=False, shot_as='1-typed'); assert p.locator('.weekday-add-row').count() == 2; picker.get_by_label('Cancel', exact=True).click(); p.wait_for_timeout(300); assert mains(1) == before
    choose('Wednesday', G, save=False); p.go_back(); p.wait_for_timeout(400); assert picker.count() == 0 and mains(1) == before
    choose('Wednesday', G); assert picker.count() == 0 and on('Wed') == [G] and mains(0) == this, mains(1)
    assert p.locator('#list .plan-meal-card[data-schedule-day=Wednesday] .mealname').first.inner_text() == G; shot('2-added'); assert fits()
    undo(); assert mains(1) == before; redo(); assert on('Wed') == [G]
    choose('Wednesday', 'Takeout'); assert on('Wed') == ['Takeout']; undo(); assert on('Wed') == [G], mains(1)  # typing over a typed one
    # a name that is a recipe already offers the recipe; one recipe picked over a typed meal takes its place
    p.locator('#list .plan-meal-card[data-schedule-day=Monday]').first.locator('.meal-actions-toggle').first.click(); p.locator('#list .plan-meal-card[data-schedule-day=Monday]').get_by_text('Change meal', exact=True).first.click(); p.wait_for_timeout(250)
    p.locator('.weekday-chooser-search').fill('pasta 7'); p.wait_for_timeout(150); assert p.locator('.weekday-add-row').count() == 0 and p.locator('.weekday-chooser-search').get_attribute('placeholder') == 'Search or type a meal'; picker.get_by_label('Cancel', exact=True).click(); p.wait_for_timeout(250)
    # a day without a group
    choose('Tuesday', 'Pizza out'); assert on('Tue') == ['Pizza out']
    # a day with two groups: each has its own
    fri = on('Fri'); choose('Friday', 'Leftover stew', n=1); assert on('Fri') == [fri[0], 'Leftover stew'], on('Fri'); choose('Friday', 'Sandwiches', n=0); assert on('Fri') == ['Sandwiches', 'Leftover stew'], on('Fri')
    undo(); assert on('Fri') == [fri[0], 'Leftover stew'], on('Fri'); redo(); assert on('Fri') == ['Sandwiches', 'Leftover stew']
    # a day left empty first
    c1 = p.locator('#list .plan-meal-card[data-schedule-day=Saturday]').first; c1.locator('.meal-actions-toggle').first.click(); p.wait_for_timeout(200); c1.get_by_text('Empty day', exact=True).first.click(); p.wait_for_timeout(400); assert on('Sat') == [], on('Sat')
    choose('Saturday', 'Birthday dinner'); assert on('Sat') == ['Birthday dinner']; undo(); assert on('Sat') == []; redo(); assert on('Sat') == ['Birthday dinner']
    # a new recipe for next week
    n0 = ev('meals.length'); choose('Thursday', 'Corn chowder', kind='recipe'); assert p.locator('#editor .editor').count() == 1 and p.locator('#name').input_value() == 'Corn chowder'
    p.locator('#save').evaluate('b=>b.click()'); p.wait_for_timeout(900); assert picker.count() == 0 and ev('meals.length') == n0 + 1, ev('meals.length')
    assert on('Thu') == ['Corn chowder'] and mains(0) == this, (mains(1), mains(0)); assert ev('rotationWeekOffset') == 1; undo(); assert ev('meals.length') == n0 and on('Thu') != ['Corn chowder']; redo(); assert on('Thu') == ['Corn chowder'] and ev('meals.length') == n0 + 1
    # saved, in a backup too, and there when the week starts
    ev('()=>validateBackupStorage(captureBackupStorage())'); plan = mains(1); p.reload(); p.wait_for_timeout(1000); assert mains(1) == plan, (plan, mains(1)); tab('This week'); at(2026, 12, 27); start_week(); now = {d: on(d, 0) for d in ('Tue', 'Wed', 'Thu', 'Fri', 'Sat')}
    assert now == {'Tue': ['Pizza out'], 'Wed': [G], 'Thu': ['Corn chowder'], 'Fri': ['Sandwiches', 'Leftover stew'], 'Sat': ['Birthday dinner']}, now; shot('3-started')
    assert not [m for m in mains(1) if m[2] in (G, 'Pizza out', 'Sandwiches', 'Leftover stew', 'Birthday dinner')], mains(1)
    # a trip's day next week (Mon Jan 4 on): the typed meal is that day's, the trip stays as it was
    at(2026, 12, 29); ev("()=>{savePlannedMeals(activePlanId,plannedMealsFor().map(p=>({...p})),{...planNamesFor(activePlanId),'2027-01-06':'Cabin trip','2027-01-07':'Cabin trip'},[],{name:'Cabin trip',kind:'trip',on:'2027-01-07'})}"); tab('Next week'); others = on('Thu')
    choose('Wednesday', 'Campfire chili'); assert on('Wed') == ['Campfire chili'] and on('Thu') == others, mains(1); undo()
    # weeks picked by hand, and a pick over the typed meal
    ev("()=>{setAppPlansMeals(false);renderList()}"); p.wait_for_timeout(300); choose('Monday', 'Soup from the freezer aisle'); assert on('Mon') == ['Soup from the freezer aisle'], mains(1)
    c2 = p.locator('#list .plan-meal-card[data-schedule-day=Monday]').first; b2 = c2.get_by_text('Change meal', exact=True).first
    if not b2.is_visible(): c2.locator('.meal-actions-toggle').first.click(); p.wait_for_timeout(200)
    b2.click(); p.wait_for_timeout(250); p.locator('.weekday-chooser-search').fill('Pasta 7'); p.wait_for_timeout(150); picker.locator('[data-meal-id]').first.click(); S().click(); p.wait_for_timeout(400); assert on('Mon') == ['Pasta 7'], mains(1)
    undo(); assert on('Mon') == ['Soup from the freezer aisle']; at(2027, 1, 3); tab('This week'); start_week(); assert on('Mon', 0) == ['Soup from the freezer aisle'], mains(0)
    assert not errors, errors
    print('PASS', name)


server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(ROOT))); threading.Thread(target=server.serve_forever, daemon=True).start()
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
    files = sys.argv[1:] or ['index.html', 'meal-rotation-test.html']
    if files == ['meal-rotation-test.html']: files.insert(0, 'index.html')  # the test page starts from the sample week made there
    for f in files: run(b, f'http://127.0.0.1:{server.server_port}/', f)
    b.close()
