"""O46 (v1010): recipes tagged Company come first in the list for a planned day, for everyone, and in Suggest the rest (not in an ordinary week picked by hand).
Then sure main dishes, then the rest; sides only by searching. Both app files at 360px. Run: python3 tests/v1010_company_first_browser.py (shots in /tmp/v1010)"""
import json
import threading
from datetime import datetime, timezone
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright
from plan_add import NameBox, leave_overview, open_add
ROOT = Path(__file__).resolve().parents[1]
OUT = Path('/tmp/v1010'); OUT.mkdir(exist_ok=True)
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
    dlg = lambda: p.locator('.plan-ahead-dialog').last
    rows = lambda: ev("[...document.querySelectorAll('.plan-span .plan-span-row')].map(r=>[r.dataset.date,r.querySelector('.plan-span-name').textContent])")
    openit = lambda: (leave_overview(p), tidy(), p.locator('.plan-ahead-open').first.click(), p.wait_for_timeout(250), open_add(p))
    save = lambda: (p.get_by_label('Save planned meals').click(), p.wait_for_timeout(400), leave_overview(p))
    field = lambda t: (p.get_by_label('Meal date').fill(t), p.get_by_label('Meal date').press('Enter'), ev('()=>document.activeElement?.blur()'), p.wait_for_timeout(200))
    day = lambda d: p.locator(f'.plan-date-popup .plan-ahead-day[data-date="{d}"]').click()
    base_state = ev('captureState()')

    listed = lambda date, **o: ev("([d,o])=>planMealSuggestions(activePlanId,d,new Set(),new Map(),o).map(m=>m.name)", [date, o])
    def picker(date): p.locator(f'[aria-label="Choose a meal for {date}"],[aria-label="Choose dinner for {date}"]').first.click(); p.wait_for_timeout(200); out = p.locator('.plan-meal-picker .weekday-meal-choice>span:first-child').all_inner_texts(); return out
    def close(n=1):
        for _ in range(n): p.get_by_label('Cancel', exact=True).last.click(); p.wait_for_timeout(250)
    company = {LONG, 'Honey garlic pork chops'}
    # the app plans the week: Company first, on a far day and on a day of next week, also when one is already on this week
    openit(); field('Jan 8 to 14'); assert 'Company meals' not in (picker('Fri, Jan 8, 2027'), p.locator('.plan-meal-picker').inner_text())[1]; close(2)  # S453: the ordinary Change meal window, except for company
    visit = lambda: (NameBox(p, ev).fill('Company coming'), p.wait_for_timeout(100))
    openit(); field('Jan 8 to 14'); visit(); got = picker('Fri, Jan 8, 2027'); assert set(got[:3]) == company | {'Paused pie'}, got; close(2)
    ev("()=>{const m=meals.find(m=>m.id===901);applyRecipeBulk(['901'],{},{mealSelection:{planId:activePlanId,week:0,day:'Saturday',category:getDisplayedWeekdayMealsForPlan(mealPlans[0]).find(e=>e.day==='Saturday').cat,mealId:'901'}})}")
    assert LONG in ev("recipePlanEntries(activePlanId).map(e=>e.meal?.name)"), 'on this week'
    openit(); field('Dec 29 to 31'); visit(); got = picker('Tue, Dec 29'); assert set(got[:3]) == company | {'Paused pie'}, got; close(2)
    # someone who picks their own meals, everything in Dinners: a Company recipe the app isn't sure is a dinner still comes first; sides stay out
    ev("""()=>{cats.push('Dinners');const add=(id,name,x={})=>meals.push({...JSON.parse(JSON.stringify(meals.find(m=>m.id===902))),id,name,cat:'Dinners',lastCooked:null,rotation:true,recipeStatus:'rotation',ingredients:['1 cup thing'],...x});
     add(911,'Aunt Zelda special',{labels:['Company']});add(912,'Beef stew dinner',{labels:['Dinner']});add(913,'Chicken pot pie',{labels:['Dinner']});add(914,'Mystery number nine');add(915,'Garden side salad',{labels:['Company','Side dish']});weekdayCategories.Monday=['Dinners'];saveActiveMealPlan(false);persist();setAppPlansMeals(false);renderList()}""")
    assert not ev('appPlansMeals()'); openit(); field('Jan 8 to 14'); visit(); got = picker('Fri, Jan 8, 2027'); tagged = company | {'Aunt Zelda special', 'Paused pie'}  # nothing is paused for someone who picks their own
    assert set(got[:5]) == tagged | {'Garden side salad'}, got; shot('own')
    p.locator('.plan-meal-picker input[type=search]').fill('garden'); assert p.get_by_text('Garden side salad').count() == 1; close()
    p.get_by_text('Suggest the rest').click(); assert {r[1] for r in rows()[:4]} == tagged, rows(); assert not tagged & {r[1] for r in rows()[4:]}, 'none twice'; close()
    # an ordinary week picked by hand: the list starts with Company, Suggest the rest does not push them; an event name brings them back
    assert set(listed('2026-12-30', list=True)[:4]) == tagged
    openit(); field('Dec 29 to 30'); p.get_by_text('Suggest the rest').click(); assert not tagged & {r[1] for r in rows()}, rows(); close()
    openit(); field('Dec 29 to 30'); NameBox(p, ev).fill('Company coming'); p.get_by_text('Suggest the rest').click(); assert {r[1] for r in rows()} <= tagged, rows()
    save()
    assert not errors, errors
    c.close(); print('PASS', name)


srv = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(ROOT))); threading.Thread(target=srv.serve_forever, daemon=True).start()
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path='/opt/pw-browsers/chromium')
    for n in ['index.html', 'meal-rotation-test.html']: run(b, f'http://127.0.0.1:{srv.server_port}/', n)
    b.close()
