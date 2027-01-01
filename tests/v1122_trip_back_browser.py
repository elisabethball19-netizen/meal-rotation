"""S376: a trip keeps its card and + with nothing on it; a trip meal on a day can go back to no day or to another day.
Both app files at 360px. Run: python3 tests/v1122_trip_back_browser.py (shots in /tmp/s376)"""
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
OUT = Path('/tmp/s376'); OUT.mkdir(exist_ok=True)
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
    c.add_init_script("for(const k of ['mealRotationBackupNudgeV1','mealRotationTestSandboxV1:mealRotationBackupNudgeV1'])localStorage.setItem(k,'{\"first\":\"2026-12-01\",\"shown\":\"2099-01-01\"}')")  # the backup reminder has been shown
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
    days = lambda: ev("()=>[...document.querySelectorAll('#list>.plan-meal-card')].filter(c=>c.getClientRects().length).map(c=>c.dataset.scheduleDay.slice(0,3)+(c.classList.contains('trip-empty-card')?' away':c.classList.contains('empty-plan-card')?' empty':''))")
    cooks = lambda: ev("()=>{const l=document.querySelector('.trip-cooks');return l.hidden?null:l.querySelector('input').checked}")
    week = lambda w: (ev("w=>{rotationWeekOffset=w;renderList({readOnly:true})}", w), p.wait_for_timeout(150))
    steps = lambda: ev('()=>history.length')
    groc = lambda period: ev("k=>{const was=groceryPeriod;try{groceryPeriod=k;return printShopLists(k).flatMap(l=>l.sections.flatMap(s=>s.items)).length}finally{groceryPeriod=was}}", period)
    cal = lambda v: ev(f"v=>{store}.setItem('sharedHandoffV1:taskCalendar',v)", json.dumps({'app': 'task-planner', 'version': 1, 'days': v}))
    cal({}); ev('()=>renderList()')
    m0, m1, g1 = menu(), menu(1), groc('next')
    recs = lambda: ev("()=>[...document.querySelectorAll('#list .trip-recipes [data-trip-recipe] .inline-side-name')].map(x=>x.textContent)")
    saved = lambda: ev("()=>allTripRecipes(activePlanId).map(r=>[r.trip,r.on,r.mealId??r.name,r.shop||''])")
    def groc_typed(text):
        for line in text.split('\n'): p.get_by_label('New side ingredient').fill(line); p.locator('.simple-side-groceries').get_by_text('Add', exact=True).click()
        p.locator('.simple-side-groceries').get_by_label('Save', exact=True).click()
    findr = lambda t, save='Add recipe': (p.locator('.serving-add-dialog .serving-add-search').fill(t), p.locator('.serving-add-dialog .serving-add-simple' if 'typed' in t else '.serving-add-dialog .serving-add-row[data-meal-id]').first.click(), p.locator('.serving-add-dialog').get_by_label(save, exact=True).click(), p.wait_for_timeout(300))
    pickr = lambda t: (findr(t), p.wait_for_timeout(300), p.locator('.trip-day-choice').get_by_label('Save', exact=True).click() if p.locator('.trip-day-choice').count() else None, p.wait_for_timeout(300))
    addrow = lambda scope: p.locator(scope + ' .trip-recipe-add').click()
    manual = lambda: ev("()=>manualGroceryItems().map(i=>[i.text,i.recipeName||''])")
    shop = lambda on: (p.locator(f"#mealBottomNav [data-destination={'grocery' if on else 'top'}]").click(), p.wait_for_timeout(500))
    ev("()=>{meals.find(m=>m.id===902).name='Banana bread';meals.find(m=>m.id===902).ingredients=['3 bananas','2 cups flour','Topping:','1 tsp cinnamon'];persist();renderList()}")
    # S371: recipes for a trip with one of its days. Today is Wed Dec 23
    def asked(t, d):  # S459: a trip whose days are on the page doesn't ask for a day; Reschedule gives one
        if d and not p.locator('.trip-day-choice').count():
            box = p.locator('.plan-ahead-dialog .trip-recipes' if p.locator('.plan-ahead-dialog').count() else '#list .trip-recipes').first; row = box.locator('.inline-side-row').last
            if row.locator('.side-arrow-toggle').get_attribute('aria-expanded') != 'true': row.locator('.side-arrow-toggle').click(); p.wait_for_timeout(300)
            p.locator('.trip-recipes button:visible', has_text='Reschedule').last.click(); p.wait_for_timeout(200)
        if p.locator('.trip-day-choice').count(): p.locator(f'.trip-day-choice input[value="{d}"]').check()
    pickd = lambda t, d='': (findr(t), p.wait_for_timeout(300), asked(t, d), p.wait_for_timeout(80))
    okd = lambda: (p.locator('.trip-day-choice').get_by_label('Save', exact=True).click() if p.locator('.trip-day-choice').count() else None, p.wait_for_timeout(350))
    dayrows = lambda: ev("()=>[...document.querySelectorAll('.trip-day-choice .schedule-day')].map(r=>[r.querySelector('input').value,r.querySelector('input').checked,r.querySelector('input').disabled,r.querySelector('.schedule-day-note')?.textContent||''])")
    acts = lambda d: ev("d=>[...document.querySelectorAll('#list>.plan-meal-card[data-schedule-day='+d+'] .shared-meal-action-grid button')].filter(x=>x.getClientRects().length).map(x=>x.innerText)", d)
    arrow = lambda d: (p.locator(f'#list>.plan-meal-card[data-schedule-day={d}] .meal-actions-toggle').click(), p.wait_for_timeout(450))
    dayact = lambda d: (p.locator(f'#list>.plan-meal-card[data-schedule-day={d}] .shared-meal-action-grid button', has_text='Reschedule').click(), p.wait_for_timeout(250))
    # a trip planned here, with usual meals under it, meals off: made with nothing on it, its card has the +; a day, another day, next week, back to none
    p.clock.set_fixed_time(datetime(2026, 12, 23, 19, tzinfo=timezone.utc)); cal({}); ev(f"()=>{{{store}.removeItem(PLANNED_MEALS_KEY);resumeWeekSlot(orderedDays(),null,true);history.length=0;renderList()}}"); assert menu() == m0 and tops() == []
    openit(); field('Dec 25 to 29'); nf().fill('Idaho'); pick('trip'); save(); assert tops() == ['Idaho'] and recs() == []; full('empty-card'); a0, a1 = menu(), menu(1); assert len(a0) == len(m0) - 3 and days()[4:] == ['Fri away', 'Sat away', 'Sun away'], (a0, days())
    for what, title in (('honey', 'Honey garlic pork chops'), ('typed jerky', 'typed jerky')):
        addrow('#list'); pickd(what, '2026-12-26'); okd(); assert 'Saturday' + title in menu() and len(menu()) == len(a0) + 1, menu()
        if not acts('Saturday'): arrow('Saturday')
        dayact('Saturday'); p.locator('.trip-day-choice input[value="2026-12-29"]').check(); okd(); assert p.locator('.serving-undo-toast').count()==0
        assert menu() == a0 and any(x.startswith('Tuesday' + title) for x in menu(1)), (menu(), menu(1)); week(1)
        if not acts('Tuesday'): arrow('Tuesday')
        assert acts('Tuesday').count('Reschedule') == 1, acts('Tuesday'); dayact('Tuesday'); assert dayrows()[-1][1], dayrows(); p.locator('.trip-day-choice input[value=""]').check(); okd(); week(0)
        assert menu() == a0 and not any(x[:3] in ('Mon', 'Tue') for x in menu(1)) and plans() == [] and recs()[-1] == title, (menu(1), a1, plans(), recs())
    # next week's day left empty by hand is empty again too; so is one whose planned meal is deleted in its window
    ev("()=>{setNextWeekEmptyDays(activePlanId,['Tuesday'],true);history.length=0;renderList()}"); e1 = menu(1); addrow('#list'); pickd('shrimp', '2026-12-29'); okd(); assert menu(1) != e1; week(1)
    if not acts('Tuesday'): arrow('Tuesday')
    dayact('Tuesday'); p.locator('.trip-day-choice input[value=""]').check(); okd(); week(0); assert menu(1) == e1, (menu(1), e1); p.get_by_label('Actions for Shrimp tacos').click(); p.wait_for_timeout(300); p.get_by_label('Remove Shrimp tacos').click(); p.wait_for_timeout(300)
    # in its window: a meal's Choose a day; nothing saved until the check
    addrow('#list'); pickd('shrimp', '2026-12-27'); okd(); ev("()=>openPlanAheadDialog('2026-12-25','2026-12-29',true)"); p.wait_for_timeout(250); p.locator('.plan-span .plan-span-row[data-date="2026-12-27"] .plan-span-name').click(); p.wait_for_timeout(150); shot('window'); p.get_by_label('Reschedule Shrimp tacos').click(); p.wait_for_timeout(200); p.locator('.trip-day-choice input[value=""]').check(); okd()
    assert rows() == [] and p.locator('.plan-ahead-dialog .trip-recipes .inline-side-name').all_inner_texts() == ['Honey garlic pork chops', 'typed jerky', 'Shrimp tacos'] and len(plans()) == 1; save(); assert menu() == a0 and recs()[-1] == 'Shrimp tacos' and plans() == [], (menu(), recs())
    # a trip never answered, on because of its one meal: that day goes Away, its other days have no usual meal either (S454); Sunday's was put back by hand above
    ev(f"()=>{{const id=activePlanId;{store}.removeItem(PLANNED_MEALS_KEY);resumeWeekSlot(orderedDays(),null,true);{store}.setItem(PLANNED_MEALS_KEY,JSON.stringify({{version:1,plans:{{[id]:[{{id:'x',date:'2026-12-26',mealId:'902'}}]}},names:{{[id]:{{'2026-12-25':'Idaho','2026-12-26':'Idaho','2026-12-27':'Idaho'}}}},kinds:{{[id]:{{Idaho:'trip'}}}}}}));applyPlannedMeals(id);renderList()}}"); assert 'SaturdayBanana bread' in menu(), menu(); b0 = menu()
    if not acts('Saturday'): arrow('Saturday')
    dayact('Saturday'); p.locator('.trip-day-choice input[value=""]').check(); okd(); assert menu() == [x for x in b0 if not x.startswith('Saturday')] and days()[4:] == ['Fri away', 'Sat away', 'Sun'] and recs() == ['Banana bread'], (menu(), days(), recs())
    # a planned day that belongs to no trip has no such button
    ev("()=>{const d=[];putPlannedMeal(d,'2026-12-25',{id:903});savePlannedMeals(activePlanId,d,{})}"); 
    if not acts('Friday'): arrow('Friday')
    assert 'FridayHoney garlic pork chops' in menu() and 'Reschedule' not in acts('Friday') and 'Empty day' in acts('Friday')
    # her Idaho trip from Smorgas Chored, on its last day (Sunday), every day left empty; banana bread added without a day from the Away line
    ev(f"()=>{{{store}.removeItem(PLANNED_MEALS_KEY);resumeWeekSlot(orderedDays(),null,true);renderList()}}")
    p.clock.set_fixed_time(datetime(2026, 12, 28, 1, tzinfo=timezone.utc)); home = {'id': 't@2', 'name': 'Idaho', 'start': '2026-12-21', 'end': '2026-12-27'}; cal({f'2026-12-{d}': {'trip': home} for d in range(21, 28)})
    ev("()=>{leaveWeekEmpty(orderedDays(),null,true);history.length=0;renderList()}"); was, was1 = menu(), menu(1); assert was == [] and tops() == [], (was, tops())
    p.locator('#list>.plan-meal-card[data-schedule-day=Sunday] .calendar-day-note').click(); p.wait_for_timeout(300); p.locator('.calendar-questions-dialog button', has_text='Add a recipe').click(); p.wait_for_timeout(200); pickd('banana'); okd(); assert recs() == ['Banana bread'] and tops() == ['Idaho']
    # it gets Sunday: the card and its + stay; Sunday's card can take it back
    p.get_by_label('Actions for Banana bread').click(); p.wait_for_timeout(300); p.locator('.trip-recipes button', has_text='Reschedule').click(); p.wait_for_timeout(200); p.locator('.trip-day-choice input[value="2026-12-27"]').check(); shot('choose'); okd()
    assert menu() == ['SundayBanana bread'] and tops() == ['Idaho'] and recs() == [] and p.locator('#list .trip-recipe-add').is_visible(), (menu(), tops()); full('sunday')
    arrow('Sunday'); assert acts('Sunday').count('Reschedule') == 1 and 'Empty day' not in acts('Sunday'), acts('Sunday'); full('sunday-open')
    gap = ev("()=>{const c=document.querySelector('.plan-card-expanded'),d=c.querySelector('.plan-date').getBoundingClientRect(),a=c.querySelector('.shared-meal-actions');return d.right-1-(a.getBoundingClientRect().left+parseFloat(getComputedStyle(a,'::before').left))}"); assert abs(gap) < .01, gap
    dayact('Sunday'); assert dayrows() == [['', False, False, ''], ['2026-12-27', True, False, '']], dayrows(); shot('back'); assert ev("()=>[...document.querySelectorAll('.trip-day-choice .recipe-bulk-choice')].every(x=>getComputedStyle(x).borderRadius==='0px')")
    okd(); assert menu() == ['SundayBanana bread']  # the same day again changes nothing
    if not acts('Sunday'): arrow('Sunday')
    dayact('Sunday'); p.locator('.trip-day-choice input[value=""]').check(); okd(); assert p.locator('.serving-undo-toast').count()==0; full('no-day')
    assert menu() == was and menu(1) == was1 and recs() == ['Banana bread'] and days()[6] == 'Sun away' and plans() == [], (menu(), recs(), days(), plans())
    undo(); assert menu() == ['SundayBanana bread'] and recs() == []; redo(); assert menu() == was and recs() == ['Banana bread']
    p.reload(); p.wait_for_timeout(900); ev("()=>{showLastCooked=false;renderList()}"); assert menu() == was and recs() == ['Banana bread'] and days()[6] == 'Sun away'
    p.get_by_label('Actions for Banana bread').click(); p.wait_for_timeout(300); p.get_by_label('Remove Banana bread').click(); p.wait_for_timeout(300); assert tops() == ['Idaho'] and recs() == []; undo(); assert recs() == ['Banana bread']
    # the day after, the trip is over: no card
    p.clock.set_fixed_time(datetime(2026, 12, 28, 19, tzinfo=timezone.utc)); ev('()=>renderList()'); assert tops() == [], tops()
    # someone who picks their own meals: a day of the trip and back, this week and next
    p.clock.set_fixed_time(datetime(2026, 12, 23, 19, tzinfo=timezone.utc)); cal({}); ev(f"()=>{{{store}.removeItem(PLANNED_MEALS_KEY);resumeWeekSlot(orderedDays(),null,true);setAppPlansMeals(false);renderList()}}"); p.wait_for_timeout(300)
    openit(); field('Jan 1 to 3'); nf().fill('Cabin'); pick('trip'); save(); openit(); field('Dec 26 to 29'); nf().fill('Idaho'); pick('trip'); save(); ev("()=>{leaveWeekEmpty(['Saturday','Sunday'],null,true);renderList()}"); o0, o1 = menu(), menu(1)
    pass
    for d, name, w, what, title in (('2026-12-26', 'Saturday', 0, 'shrimp', 'Shrimp tacos'), ('2026-12-29', 'Tuesday', 1, 'honey', 'Honey garlic pork chops')):
        p.locator('#list .trip-recipe-add').first.click(); pickd(what, d); okd(); assert name + title in menu(w), menu(w); o1 = menu(1) if not w else o1; week(w)
        if not acts(name): arrow(name)
        dayact(name); p.locator('.trip-day-choice input[value=""]').check(); okd(); week(0); assert menu() == o0 and menu(1) == o1 and plans() == [], (name, menu(), o0, menu(1), o1)
    assert ev('document.documentElement.scrollWidth') <= 360
    assert not errors, errors
    c.close(); print('PASS', name)


srv = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(ROOT))); threading.Thread(target=srv.serve_forever, daemon=True).start()
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path='/opt/pw-browsers/chromium')
    for n in __import__('sys').argv[1:] or ['index.html', 'meal-rotation-test.html']: run(b, f'http://127.0.0.1:{srv.server_port}/', n)
    b.close()
