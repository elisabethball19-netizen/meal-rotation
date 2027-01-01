"""S367: Plan meals for this trip (off to start), Away days in a row fold into one line, the days left empty and brought back.
Both app files at 360px. Run: python3 tests/v1114_trip_meals_browser.py (shots in /tmp/s364)"""
import json
import threading
from datetime import datetime, timezone
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright
import events_under_week
from plan_add import NameBox, leave_overview, open_add
ROOT = Path(__file__).resolve().parents[1]
OUT = Path('/tmp/s366'); OUT.mkdir(exist_ok=True)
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


def cooks_saved(ev): return ev('()=>Object.values(readPlannedMeals().cook||{})[0]')


def run(b, base, name):
    tag = name.split('.')[0]; test = name != 'index.html'; errors = []
    c = b.new_context(viewport={'width': 360, 'height': 740}, device_scale_factor=2, is_mobile=True, has_touch=True, service_workers='block', timezone_id='America/Boise')
    p = c.new_page(); p.set_default_timeout(3000); p.on('pageerror', lambda e: errors.append(str(e)))
    p.clock.install(time=datetime(2026, 12, 25, 19, tzinfo=timezone.utc))  # Friday noon in Boise; the week starts Mon Dec 21
    if test:  # the test app has no example week of its own: it starts with the one index.html made
        c.add_init_script("for(const [k,v] of Object.entries(%s))if(localStorage.getItem('mealRotationTestSandboxV1:'+k)===null)localStorage.setItem('mealRotationTestSandboxV1:'+k,v)" % json.dumps(run.sample))
    c.add_init_script("document.addEventListener('DOMContentLoaded',()=>{const s=document.createElement('style');s.textContent='#aiToast,.serving-undo-toast{pointer-events:none!important}';document.head.append(s)})")
    p.goto(base + name); p.wait_for_timeout(900)
    ev = (lambda code, arg=None: p.evaluate('([s,a])=>inApp(s,a)', [code, arg])) if test else p.evaluate
    if not test: ev('quickStartSampleWeek()'); p.wait_for_timeout(1200); run.sample = ev('captureBackupStorage()')
    no = p.get_by_text('Not now', exact=True)
    if no.count(): no.first.click()
    p.wait_for_timeout(400); ev(SEED); p.wait_for_timeout(300)
    events_under_week.install(p, ev)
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
    cards = lambda: ev("[...document.querySelectorAll('.planned-ahead-card')].map(c=>[c.querySelector('strong').textContent,c.querySelector('.planned-ahead-title small')?.textContent||'',c.querySelector('.planned-ahead-fold').getAttribute('aria-expanded'),[...c.querySelectorAll('.plan-span-name,.trip-recipes .inline-side-name')].map(x=>x.textContent)])")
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
    raw = lambda: json.loads(ev("()=>localStorage.getItem(PLANNED_MEALS_KEY)" if not test else "()=>testStorage.getItem(PLANNED_MEALS_KEY)"))
    tops = lambda: ev("()=>[...document.querySelectorAll('#list>.planned-ahead-card')].map(c=>c.querySelector('strong').textContent)")
    small = lambda k: p.locator(f'.event-group-card[data-kind={k}] .event-group-title small').inner_text()
    inside = lambda k: ev("k=>[...document.querySelectorAll('.event-group-card[data-kind='+k+'] .event-group-item')].map(c=>[c.querySelector('strong').textContent,c.querySelector('.planned-ahead-fold').getAttribute('aria-expanded'),c.getClientRects().length>0])", k)
    kind = lambda: ev("()=>{const b=document.querySelector('.event-kind-choice');return b.hidden?null:b.querySelector('input:checked').value}")
    pick = lambda k: p.locator(f'.event-kind-choice input[value={k}]').check()
    def full(label): p.set_viewport_size({'width': 360, 'height': 1350}); tidy(); ev("()=>{scrollTo(0,0);document.activeElement?.blur()}"); p.wait_for_timeout(300); assert ev('document.documentElement.scrollWidth') <= 360; p.screenshot(path=str(OUT / f'{tag}-{label}.png')); p.set_viewport_size({'width': 360, 'height': 740})
    ev("()=>{showLastCooked=false;resumeWeekSlot(['Monday','Thursday','Friday','Saturday'],null,true);history.length=0;renderList()}")
    away = lambda: [x[:3] for x in days() if x.endswith(' away')]
    ask = lambda day: (p.locator(f'#list>.plan-meal-card[data-schedule-day={day}] .calendar-day-note').click(), p.wait_for_timeout(300))
    days = lambda: ev("()=>[...document.querySelectorAll('#list>.plan-meal-card')].filter(c=>c.getClientRects().length).map(c=>c.dataset.scheduleDay.slice(0,3)+(c.classList.contains('trip-empty-card')?' away':c.classList.contains('empty-plan-card')?' empty':''))")
    cooks = lambda: ev("()=>{const l=document.querySelector('.trip-cooks');return l.hidden?null:l.querySelector('input').checked}")
    week = lambda w: (ev("w=>{rotationWeekOffset=w;renderList({readOnly:true})}", w), p.wait_for_timeout(150))
    steps = lambda: ev('()=>history.length')
    groc = lambda period: ev("k=>{const was=groceryPeriod;try{groceryPeriod=k;return printShopLists(k).flatMap(l=>l.sections.flatMap(s=>s.items)).length}finally{groceryPeriod=was}}", period)
    cal = lambda v: ev(f"v=>{store}.setItem('sharedHandoffV1:taskCalendar',v)", json.dumps({'app': 'task-planner', 'version': 1, 'days': v}))
    cal({}); ev('()=>renderList()')
    m0, m1, g1 = menu(), menu(1), groc('next')
    # a new trip: off to start, no list of days, one saved step; its days (Fri Dec 25 to Tue Dec 29) are left empty on both weeks and fold
    openit(); field('Dec 25 to 29'); nf().fill('Birthday'); assert cooks() is None; nf().fill('Visit to Boise'); assert cooks() is None; pick('trip'); assert cooks() is False and rows() == []
    shot('window-off'); p.locator('.trip-cooks .preference-switch-control').click(); assert cooks() is True and len(rows()) == 5; shot('window-on'); p.locator('.trip-cooks .preference-switch-control').click(); assert rows() == []
    n = len(ev('()=>history')) if False else None; save()
    assert days() == ['Mon', 'Tue', 'Wed', 'Thu', 'Fri away', 'Sat away', 'Sun away'] and p.locator('.away-fold').count() == 0 and p.locator('#list>.plan-meal-card[data-schedule-day=Friday] .calendar-day-note').inner_text() == 'Away · Visit to Boise' and tops() == ['Visit to Boise'], (days(), tops())
    full('this'); week(1); assert days() == ['Mon away', 'Tue away', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'], days(); full('next')
    assert len(menu(1)) == len(m1) - 2 and groc('next') < g1, (menu(1), groc('next'), g1)
    week(0); undo(); assert away() == [] and menu() == m0 and menu(1) == m1 and names() == {}; redo(); assert len(away()) == 3 and names() != {}
    pr = ev("()=>printWeekData(0,{shop:false}).days.map(d=>[d.name.slice(0,3),d.events,d.meals.length])"); assert pr[4:] == [[x, ['Visit to Boise'], 0] for x in ('Fri', 'Sat', 'Sun')], pr
    # a day opens like any other and can get a meal, which stays
    p.locator('#list>.plan-meal-card[data-schedule-day=Saturday] .meal-actions-toggle').click(); p.wait_for_timeout(300); full('day-open'); p.locator('#list>.plan-meal-card[data-schedule-day=Saturday] .meal-actions-toggle').click()
    ask('Friday'); assert cooks() is False and dlg().locator('strong').first.inner_text() == 'Edit Visit to Boise'; p.get_by_label('Cancel', exact=True).last.click(); p.wait_for_timeout(200)
    ev("()=>{const l=plannedMealsFor().map(x=>({...x}));putPlannedMeal(l,'2026-12-26',meals.find(m=>m.id===902));savePlannedMeals(activePlanId,l)}"); p.wait_for_timeout(300)
    assert days()[4:] == ['Fri away', 'Sat', 'Sun away'] and 'SaturdayBaked ziti' in menu() and tops() == ['Visit to Boise'], (days(), menu(), tops()); full('one-meal')
    p.reload(); p.wait_for_timeout(900); ev("()=>{showLastCooked=false;renderList()}"); assert days()[4:] == ['Fri away', 'Sat', 'Sun away'] and cooks_saved(ev) == {'Visit to Boise@2026-12-29': False}
    # a single Away day opens the trip's window; switched on, its blank days stay empty (S454), This week and Next week; on a visit (company) the usual meals are back
    p.locator('#list>.plan-meal-card[data-schedule-day=Sunday] .calendar-day-note').click(); p.wait_for_timeout(250); assert dlg().locator('strong').first.inner_text() == 'Edit Visit to Boise' and rows() == [['2026-12-26', 'Baked ziti']]
    p.locator('.trip-cooks .preference-switch-control').click(); save(); assert days()[4:] == ['Fri empty', 'Sat', 'Sun empty'] and tops() == ['Visit to Boise'] and len(menu(1)) == len(m1) - 2, (days(), tops(), menu(1)); full('cooks-this'); week(1); full('cooks-next'); week(0)
    ev("()=>openPlanAheadDialog('2026-12-25','2026-12-29',true)"); p.wait_for_timeout(250); assert not p.locator('.plan-span-hint').is_visible() and p.get_by_text('Suggest the rest').is_visible(); pick('company'); assert p.locator('.plan-span-hint').inner_text() == 'A day left blank keeps its usual meal.'; save(); assert not any('away' in x or 'empty' in x for x in days()) and len(menu(1)) == len(m1), (days(), menu(1)); undo()
    undo(); assert days()[4:] == ['Fri away', 'Sat', 'Sun away'] and tops() == ['Visit to Boise']
    # deleted: every day has its usual meal again
    p.locator('#list>.plan-meal-card[data-schedule-day=Sunday] .calendar-day-note').click(); p.wait_for_timeout(250); trash().click(); p.wait_for_timeout(400); assert menu() == m0 and menu(1) == m1 and away() == [], (menu(), m0); assert ev(f"()=>{store}.getItem(PLANNED_MEALS_KEY)") is None
    # a hand-picked meal stays on a no trip; a trip far ahead has no card, unless a planned meal has nowhere else to show; it is in the Planned list
    ev("()=>openWeekdayMealChooser('Friday',getDayCategories('Friday')[0],null,false,{})"); p.wait_for_timeout(200); ev("()=>document.querySelectorAll('[role=dialog]').forEach(x=>x.querySelector('[aria-label=Close],[aria-label=Cancel]')?.click())"); p.wait_for_timeout(200)
    openit(); field('Feb 5 to 9'); nf().fill('Camping'); assert cooks() is False; save(); assert tops() == ['Camping']
    (leave_overview(p), tidy(), p.locator('.plan-ahead-open').first.click(), p.wait_for_timeout(250)); p.locator('.plan-name-head', has_text='Camping').last.click(); p.wait_for_timeout(200); assert cooks() is False and nf().input_value() == 'Camping'; p.get_by_label('Cancel', exact=True).last.click(); p.wait_for_timeout(200); leave_overview(p)
    ev("()=>{const l=plannedMealsFor().map(x=>({...x}));putPlannedMeal(l,'2027-02-06',meals.find(m=>m.id===902));savePlannedMeals(activePlanId,l)}"); assert cards() == [['Camping', 'Fri, Feb 5 – Tue, Feb 9', 'true', ['Baked ziti']]], cards()
    ev("()=>{const l=plannedMealsFor().map(x=>({...x}));savePlannedMeals(activePlanId,[],{})}"); assert tops() == []
    # an older trip without an answer: with a planned meal it keeps its card, without one it has none, and its meals are never taken off
    ev(f"()=>{{const id=activePlanId;{store}.setItem(PLANNED_MEALS_KEY,JSON.stringify({{version:1,plans:{{}},names:{{[id]:{{'2026-12-26':'Camping trip','2026-12-27':'Camping trip'}}}}}}));applyPlannedMeals();renderList()}}"); assert menu() == m0 and away() == [] and tops() == ['Camping trip']
    ev(f"()=>{{const id=activePlanId;{store}.setItem(PLANNED_MEALS_KEY,JSON.stringify({{version:1,plans:{{[id]:[{{id:'x',date:'2027-01-09',mealId:'902'}}]}},names:{{[id]:{{'2027-01-08':'Camping trip','2027-01-09':'Camping trip'}}}}}}));renderList()}}"); assert cards() == [['Camping trip', 'Fri, Jan 8 – Sat, Jan 9', 'true', ['Choose a meal', 'Baked ziti']]], cards()
    ev(f"()=>{{{store}.removeItem(PLANNED_MEALS_KEY);renderList()}}")
    # a trip from Task Planner: nothing is taken off by itself, its empty days are a card each; a day's window leads to that trip's food and to planning it
    tr = {'id': 't@1', 'name': 'Idaho', 'start': '2026-12-21', 'end': '2026-12-30'}; cal({f'2026-12-{d}': {'trip': tr} for d in range(21, 31)}); ev('()=>renderList()'); assert away() == [] and menu() == m0
    ev("()=>leaveWeekEmpty(orderedDays(),null,true)"); assert len(away()) == 7, days(); full('chored')
    hs = ev("()=>[...document.querySelectorAll('#list>.plan-meal-card')].map(c=>Math.round(c.getBoundingClientRect().height))"); assert hs == [44] * 2 + [62] * 5, hs  # the two days gone by are shorter (S373)
    btns = lambda: p.locator('.calendar-questions-dialog').last.locator('.meal-inline-action, .meal-option-row').all_inner_texts()
    ask('Friday'); shot('day-window'); assert btns() == ['Trip groceries', "Restore Friday’s meal", 'Restore the whole trip’s meals', 'Add a recipe', 'Plan meals for this trip'], btns()
    # trip food: still offered on the Shopping List, and the line opens the same window
    hand = json.loads(ev(f"()=>{store}.getItem('sharedHandoffV1:taskCalendar')")); hand['tripFood'] = {'t@1': ['Trail mix', 'Apples']}; ev(f"v=>{store}.setItem('sharedHandoffV1:taskCalendar',v)", json.dumps(hand))
    p.locator('.calendar-questions-dialog button', has_text='Trip groceries').click(); p.wait_for_timeout(300); body = p.locator('[role=dialog]').last.inner_text(); assert 'Trail mix' in body and 'Apples' in body, body; shot('trip-groceries'); ev("()=>[...document.querySelectorAll('[role=dialog]')].at(-1).querySelector('[aria-label^=Cancel],[aria-label^=Close]').click()"); p.wait_for_timeout(300)
    assert ev("()=>eventNotices(true).map(e=>e.kind+' '+e.name)") == ['trip Idaho'], 'the food card'
    ask('Friday') if not p.locator('.calendar-questions-dialog').count() else None; p.locator('.calendar-questions-dialog button', has_text='Plan meals').click(); p.wait_for_timeout(300); assert nf().input_value() == 'Idaho' and cooks() is True and [r[0] for r in rows()][0] == '2026-12-23', rows(); save(); assert tops() == ['Idaho'], (days(), tops())
    undo(); assert len(away()) == 7
    # Start next week with a no trip further on: that week's days are left empty when it becomes next week, in the same Undo step
    cal({}); ev(f"()=>{{{store}.removeItem(PLANNED_MEALS_KEY);resumeWeekSlot(orderedDays(),null,true);renderList()}}")
    openit(); field('Jan 6 to 8'); nf().fill('Visit'); pick('trip'); save(); assert 'Visit' in tops() and len(menu(1)) == len(m1); before = (menu(), menu(1))
    p.clock.set_fixed_time(datetime(2026, 12, 28, 19, tzinfo=timezone.utc)); ev('()=>{rotationWeekOffset=0;renderList()}'); p.wait_for_timeout(300); p.get_by_role('button', name='Start next week', exact=True).first.click(); p.wait_for_timeout(300); p.locator('.start-next-week-dialog').get_by_role('button', name='Start next week →').click(); p.wait_for_timeout(900); tidy()
    week(1); assert away() == ['Wed', 'Thu', 'Fri'], days(); week(0); undo(); assert (menu(), menu(1)) == before, 'one Undo brings the week back'
    # your own weeks: nothing is emptied, a chosen meal stays
    assert ev('document.documentElement.scrollWidth') <= 360
    assert not errors, errors
    c.close(); print('PASS', name)


srv = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(ROOT))); threading.Thread(target=srv.serve_forever, daemon=True).start()
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path='/opt/pw-browsers/chromium')
    for n in __import__('sys').argv[1:] or ['index.html', 'meal-rotation-test.html']: run(b, f'http://127.0.0.1:{srv.server_port}/', n)
    b.close()
