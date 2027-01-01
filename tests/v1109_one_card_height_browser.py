"""S362 (v1109): every closed card on the Meals page has one height and the same gap, this week and next week.
Both app files at 360px. Run: python3 tests/v1109_one_card_height_browser.py (shots in /tmp/v1109)"""
import json
import threading
from datetime import datetime, timezone
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright
from plan_add import NameBox, leave_overview, open_add
ROOT = Path(__file__).resolve().parents[1]
OUT = Path('/tmp/v1109'); OUT.mkdir(exist_ok=True)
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
    p = c.new_page(); p.set_default_timeout(3000); p.on('pageerror', lambda e: errors.append(str(e)))
    p.clock.install(time=datetime(2026, 12, 25, 19, tzinfo=timezone.utc))  # Friday noon in Boise; the week starts Mon Dec 21
    if test:  # the test app has no example week of its own: it starts with the one index.html made
        c.add_init_script("for(const [k,v] of Object.entries(%s))if(localStorage.getItem('mealRotationTestSandboxV1:'+k)===null)localStorage.setItem('mealRotationTestSandboxV1:'+k,v)" % json.dumps(run.sample))
    p.goto(base + name); p.wait_for_timeout(900)
    ev = (lambda code, arg=None: p.evaluate('([s,a])=>inApp(s,a)', [code, arg])) if test else p.evaluate
    if not test: ev('quickStartSampleWeek()'); p.wait_for_timeout(1200); run.sample = ev('captureBackupStorage()')
    no = p.get_by_text('Not now', exact=True)
    if no.count(): no.first.click()
    p.wait_for_timeout(400); ev(SEED); p.wait_for_timeout(300)
    tidy = lambda: ev("()=>document.querySelectorAll('#aiToast,.page-tip,.serving-undo-toast').forEach(e=>e.remove())")
    shot = lambda label: (tidy(), ev('()=>document.activeElement?.blur()'), p.wait_for_timeout(350), p.screenshot(path=str(OUT / f'{tag}-{label}.png')))
    plans = lambda: ev('plannedMealsFor().map(p=>[p.date,p.mealId==null?p.name:meals.find(m=>String(m.id)===String(p.mealId)).name]).sort()')
    dlg = lambda: p.locator('.plan-ahead-dialog').last
    rows = lambda: ev("[...document.querySelectorAll('.plan-span .plan-span-row')].map(r=>[r.dataset.date,r.querySelector('.plan-span-name').textContent])")
    openit = lambda: (leave_overview(p), tidy(), p.locator('.plan-ahead-open').first.click(), p.wait_for_timeout(250), open_add(p))
    save = lambda: (p.get_by_label('Save planned meals').click(), p.wait_for_timeout(400), leave_overview(p))
    field = lambda t: (p.get_by_label('Meal date').fill(t), p.get_by_label('Meal date').press('Enter'), ev('()=>document.activeElement?.blur()'), p.wait_for_timeout(200))
    day = lambda d: p.locator(f'.plan-date-popup .plan-ahead-day[data-date="{d}"]').click()

    names = lambda: ev('planNamesFor()'); nf = lambda: NameBox(p, ev)
    cards = lambda: ev("[...document.querySelectorAll('.planned-ahead-card')].map(c=>[c.querySelector('strong').textContent,c.querySelector('.planned-ahead-title small')?.textContent||'',c.querySelector('.planned-ahead-fold').getAttribute('aria-expanded'),[...c.querySelectorAll('.plan-span-name')].map(x=>x.textContent)])")
    undo = lambda: (ev("()=>document.getElementById('undo').click()"), p.wait_for_timeout(300)); redo = lambda: (ev("()=>document.getElementById('redo').click()"), p.wait_for_timeout(300))
    def choose(date, text): p.locator(f'.plan-span .plan-span-row[data-date="{date}"] .plan-span-name').click(); p.locator('.plan-meal-picker input[type=search]').fill(text); p.locator('.plan-meal-picker .weekday-add-row' if 'typed' in text else '.plan-meal-picker [data-meal-id]').first.click(); p.locator('.plan-meal-picker').get_by_label('Save', exact=True).click(); p.wait_for_timeout(200)
    empty = 'Choose a meal'

    toast = lambda: p.locator('.serving-undo-toast > span').inner_text(); trash = lambda: p.locator('.plan-event-delete')
    menu = lambda w=0: ev("w=>{const plan=mealPlans.find(p=>p.id===activePlanId);return (w?previewMealPlanAdvance(null,null,activePlanId).entries:getDisplayedWeekdayMealsForPlan(plan)).map(e=>e.day+e.meal.name)}", w)
    labels = lambda: ev("()=>[...document.querySelectorAll('.plan-event-label')].map(x=>x.textContent)")
    state = lambda: (cards(), plans(), names(), menu(), menu(1), labels())

    store = 'testStorage' if test else 'localStorage'
    # Wednesday, with a trip in Task Planner Dec 24-25 (Thu, Fri), an event Dec 26 to 30, one far ahead, a lone planned dinner
    p.clock.set_fixed_time(datetime(2026, 12, 23, 19, tzinfo=timezone.utc))
    tr = {'id': 't', 'name': 'Idaho'}
    ev("()=>{meals.forEach(m=>{if(m.name==='Skillet lemon chicken')m.favorite=true});persist();renderList()}")
    ev(f"v=>{store}.setItem('sharedHandoffV1:taskCalendar',v)", json.dumps({'app': 'task-planner', 'version': 1, 'days': {'2026-12-21': {'trip': tr}, '2026-12-24': {'trip': tr}, '2026-12-25': {'trip': tr}}}))
    ev("()=>leaveWeekEmpty(['Monday','Thursday','Friday','Saturday'],null,true)")
    openit(); field('Dec 26 to 30'); nf().fill('Idaho'); p.locator('.trip-cooks .preference-switch-control').click(); save(); openit(); field('Jan 15 to 17'); nf().fill('Lake'); save()
    openit(); field('Jan 20'); p.get_by_label('Search recipes to plan').fill('shrimp'); p.locator('.plan-ahead-choice').first.click(); save()
    p.locator('.planned-ahead-fold').first.click()
    read = """()=>{const c=[...document.querySelectorAll('.plan-meal-card,.planned-ahead-card,.extra-meals-card')].filter(x=>x.getClientRects().length&&!x.closest('.leftover-also-cook'));let last=null;return c.map(x=>{const r=x.getBoundingClientRect(),gap=last===null?null:+(r.top-last).toFixed(1);last=r.bottom;return [(x.querySelector('.plan-date')?.innerText||'').replace(/\\s+/g,' ')+' '+(x.querySelector('.plan-card-content,.away-fold-text')||x.querySelector('strong')).innerText.replace(/\\s+/g,' ').slice(0,42),+r.height.toFixed(1),gap,x.className.replace('top-recipe-wrap plan-meal-card','').slice(0,40)]})}"""
    def full(label): p.set_viewport_size({'width': 360, 'height': 1250}); tidy(); ev("()=>{scrollTo(0,0);document.activeElement?.blur()}"); p.wait_for_timeout(300); p.screenshot(path=str(OUT / f'{tag}-{label}.png')); p.set_viewport_size({'width': 360, 'height': 740})
    # one height for every closed card whose name fits on one line, a taller one only for a name that wraps; the same gap everywhere
    # S373: the days gone by share one shorter height, 44px like Task Planner's
    def same(label, want, past=44, gone=2):
        got = ev(read); old = [x for x in got if 'past-day-coll' in x[3]]; assert len(old) == gone and {x[1] for x in old} <= {past}, old; print('  ', label, sorted({x[1] for x in got})); wraps = [x for x in got if x not in old and any(w in x[0] for w in ('Sheet-pan', 'Leftover vegg', 'One-pot'))]
        assert {x[1] for x in got if x not in wraps and x not in old} == {want}, got; assert all(want < x[1] < want + 40 for x in wraps), got; assert {x[2] for x in got[1:]} == {6}, got
        mids = ev("""()=>[...document.querySelectorAll('.planned-ahead-card,.extra-meals-card')].map(c=>{const m=e=>{const r=e.getBoundingClientRect();return r.top+r.height/2};return [m(c)-m(c.querySelector('.planned-ahead-title,strong')),m(c)-m(c.querySelector('.iconbtn'))]})"""); assert all(abs(v) <= 1 for x in mids for v in x), mids
        assert ev('document.documentElement.scrollWidth') <= 360; full(label)
    week = lambda w: ev("w=>{rotationWeekOffset=w;renderList({readOnly:true})}", w)
    week(0); n = len(ev(read)); assert n == 9, n;  # v1165: trips are on their own tab
    same('last-cooked', 70.4); week(1); same('last-cooked-next', 70.4, gone=0)
    ev('()=>{showLastCooked=false}'); week(0); same('this', 62); week(1); same('next', 62, gone=0)
    ev("()=>document.body.style.setProperty('--meal-text-factor','1.25')"); week(0); same('large-text', 67.8, 49.8); ev("()=>document.body.style.removeProperty('--meal-text-factor')")
    # v1165: the days of an event are the same height
    ev('()=>{mealsEventsOpen=true;renderList({readOnly:true})}'); hs = ev("[...document.querySelectorAll('.event-days .days-card')].map(x=>+x.getBoundingClientRect().height.toFixed(1))"); assert len(hs) > 3 and min(hs) >= 58 and hs.count(min(hs)) >= len(hs) - 2, hs; ev('()=>{mealsEventsOpen=false}')
    # opening one card leaves the others as they are; closing it brings its height back
    week(0); was = ev(read); p.locator('.plan-meal-card .meal-actions-toggle').nth(1).click(); p.wait_for_timeout(400); now = ev(read); assert now[1][1] > 100 and [x[1] for x in now[2:]] == [x[1] for x in was[2:]], now
    p.locator('.plan-meal-card .meal-actions-toggle').nth(1).click(); p.wait_for_timeout(400); assert ev(read) == was
    # Sunday: six days gone by, long names on one line
    p.clock.set_fixed_time(datetime(2026, 12, 27, 19, tzinfo=timezone.utc)); week(0); same('sunday', 62, gone=6)
    assert not errors, errors
    c.close(); print('PASS', name)


srv = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(ROOT))); threading.Thread(target=srv.serve_forever, daemon=True).start()
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path='/opt/pw-browsers/chromium')
    for n in ['index.html', 'meal-rotation-test.html']: run(b, f'http://127.0.0.1:{srv.server_port}/', n)
    b.close()
