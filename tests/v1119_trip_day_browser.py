"""S371, S372: a trip recipe can get one of its days; a trip made before the switch agrees everywhere; the Planned list in Plan ahead.
Both app files at 360px. Run: python3 tests/v1119_trip_day_browser.py (shots in /tmp/s370)"""
import json
import threading
from datetime import datetime, timezone
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright
import events_under_week
ROOT = Path(__file__).resolve().parents[1]
OUT = Path('/tmp/s370'); OUT.mkdir(exist_ok=True)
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
    openit = lambda: (tidy(), p.locator('.plan-ahead-open').first.click(), p.wait_for_timeout(250))
    save = lambda: (p.get_by_label('Save planned meals').click(), p.wait_for_timeout(400))
    field = lambda t: (p.get_by_label('Meal date').fill(t), p.get_by_label('Meal date').press('Enter'), ev('()=>document.activeElement?.blur()'), p.wait_for_timeout(200))
    day = lambda d: p.locator(f'.plan-date-popup .plan-ahead-day[data-date="{d}"]').click()

    names = lambda: ev('planNamesFor()'); nf = lambda: p.get_by_label('Name for these days (optional)')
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
    # in the window, meals off: a day makes it that day's meal, the switch stays off, the other days stay Away
    openit(); field('Dec 24 to 29'); nf().fill('Idaho'); pick('trip'); addrow('.plan-ahead-dialog'); pickd('banana'); assert dayrows() == [['', True, False, '']] + [[f'2026-12-{d}', False, False, ''] for d in range(24, 30)], dayrows(); shot('choose-day'); okd(); assert len(rows()) == 0
    addrow('.plan-ahead-dialog'); pickd('honey', '2026-12-26'); okd(); assert cooks() is False and rows() == [['2026-12-26', 'Honey garlic pork chops']], rows(); shot('window')
    addrow('.plan-ahead-dialog'); pickd('shrimp', '2026-12-28'); assert dayrows()[3] == ['2026-12-26', False, True, 'Honey garlic pork chops']; shot('day-taken'); okd(); save()
    assert days() == ['Mon', 'Tue', 'Wed', 'Thu away', 'Fri away', 'Sat', 'Sun away'] and 'SaturdayHoney garlic pork chops' in menu() and cards()[0][3] == ['Banana bread'], (days(), menu(), cards()); full('this')
    week(1); assert days()[:3] == ['Mon', 'Tue away', 'Wed'] and any('MondayShrimp' in x for x in menu(1)), (days(), menu(1)); full('next'); week(0)
    undo(); assert menu() == m0 and menu(1) == m1 and names() == {} and saved() == []; redo(); assert len(plans()) == 2
    # on the card: X adds nothing; a day; later a day for one without; its typed groceries go along; one Undo each
    addrow('#list'); pickd('typed snack mix'); p.locator('.trip-day-choice').get_by_label('Cancel', exact=True).click(); p.wait_for_timeout(200); assert len(saved()) == 1
    addrow('#list'); pickd('typed snack mix'); okd(); p.get_by_label('Actions for typed snack mix').click(); p.locator('.trip-recipes button', has_text='Groceries').click(); p.wait_for_timeout(200); groc_typed('Pretzels'); p.wait_for_timeout(300)
    if not p.locator('.trip-recipes button', has_text='Reschedule').count(): p.get_by_label('Actions for typed snack mix').click()
    full('options'); p.locator('.trip-recipes button', has_text='Reschedule').click(); p.wait_for_timeout(200); p.locator('.trip-day-choice input[value="2026-12-25"]').check(); okd()
    assert recs() == ['Banana bread'] and days()[3:] == ['Thu away', 'Fri', 'Sat', 'Sun away'] and [x.get('ingredients') for x in ev('plannedMealsFor()') if x['date'] == '2026-12-25'] == [['Pretzels']], (recs(), days()); undo(); assert recs() == ['Banana bread', 'typed snack mix'] and days()[4] == 'Fri away'
    # a trip only Task Planner knows, some days left empty by hand: the day gets the meal, no other day changes, no rows for empty days
    ev("()=>savePlannedMeals(activePlanId,[],{})"); ev(f"()=>{{{store}.removeItem(PLANNED_MEALS_KEY);renderList()}}"); assert menu() == m0
    tr = {'id': 't@1', 'name': 'Boise', 'start': '2026-12-24', 'end': '2027-01-01'}; cal({**{f'2026-12-{d}': {'trip': tr} for d in range(24, 32)}, '2027-01-01': {'trip': tr}}); ev("()=>leaveWeekEmpty(['Thursday','Friday'],null,true)"); was, was1 = menu(), menu(1)
    ask = lambda: (p.locator('#list>.plan-meal-card[data-schedule-day=Friday] .calendar-day-note').click(), p.wait_for_timeout(300), p.locator('.calendar-questions-dialog button', has_text='Add a recipe').click(), p.wait_for_timeout(200))
    ask(); pickd('honey', '2026-12-25'); okd(); assert sorted(menu()) == sorted(was + ['FridayHoney garlic pork chops']) and menu(1) == was1 and tops() == ['Boise'], (menu(), was, tops())
    p.reload(); p.wait_for_timeout(900); ev("()=>{showLastCooked=false;renderList()}"); assert len(menu()) == len(was) + 1 and menu(1) == was1
    undo_ok = ev('()=>history.length'); ev("()=>openPlanAheadDialog('2026-12-24','2027-01-01',true)"); p.wait_for_timeout(200); assert cooks() is False; p.get_by_label('Cancel', exact=True).last.click(); p.wait_for_timeout(200)
    # her trip, Sunday Dec 27: made before the switch, its one planned meal is over. Card, day cards and window agree: no meals, from Sat on
    home = {'id': 't@2', 'name': 'Idaho', 'start': '2026-12-21', 'end': '2026-12-27'}; cal({f'2026-12-{d}': {'trip': home} for d in range(21, 28)}); ev(f"()=>{{{store}.removeItem(PLANNED_MEALS_KEY);resumeWeekSlot(orderedDays(),null,true);renderList()}}"); p.clock.set_fixed_time(datetime(2026, 12, 27, 19, tzinfo=timezone.utc))
    ev(f"()=>{{const id=activePlanId;{store}.setItem(PLANNED_MEALS_KEY,JSON.stringify({{version:1,plans:{{[id]:[{{id:'x',date:'2026-12-26',mealId:'902',applied:'2026-12-26'}},{{id:'y',date:'2026-12-31',mealId:'903'}},{{id:'z',date:'2027-01-20',name:'Pizza night'}}]}},names:{{[id]:Object.fromEntries(['2026-12-26','2026-12-27','2026-12-28','2026-12-29'].map(d=>[d,'Idaho']).concat([['2027-01-10','Company'],['2027-01-11','Company']]))}}}}));renderList();leaveWeekEmpty(['Sunday'],null,true);setNextWeekEmptyDays(id,['Monday'],true)}}")
    assert 'Idaho' in tops() and days()[6] == 'Sun away', (tops(), days()); week(1); assert days()[0] == 'Mon away' and 'Idaho' in tops(), (days(), tops()); week(0)
    # Planned in Plan ahead: one order by date, a day on its own looks like the events: name, then date, the same left edge and height
    openit(); lst = ev("()=>[...document.querySelector('.plan-ahead-list').children].map(x=>x.innerText.replace(/\\n+/g,' / '))"); assert lst[0].startswith('Idaho / ') and lst[1].endswith(' / Thu, Dec 31') and lst[2].startswith('Company') and lst[3] == 'Pizza night / Wed, Jan 20, 2027' and len(lst) == 4, lst  # S461: Idaho is on this and next week, so only its name is listed; the plan for Dec 31 was written without putting it on its day, so it stays listed
    look = ev("()=>[...document.querySelector('.plan-ahead-list').children].map(x=>{const b=x.querySelector('b,.plan-ahead-meal'),s=x.querySelector('small,.plan-ahead-date'),f=e=>{const c=getComputedStyle(e);return [e.getBoundingClientRect().left,c.fontSize,c.fontWeight,c.color].join()};return [f(b),f(s),Math.round(x.getBoundingClientRect().height)].join('|')})"); assert len(set(look)) <= 2 and look[0].split('|')[:2] == look[1].split('|')[:2], look
    shot('planned'); p.locator('.plan-ahead-text', has_text='Pizza night').click(); p.wait_for_timeout(150); shot('planned-open')
    # its window: the whole trip; typing its own dates back is fine, a longer one too; saved, the days are left empty as it says
    p.get_by_label('Cancel', exact=True).last.click(); p.wait_for_timeout(300); ev("()=>openPlanAheadDialog('2026-12-26','2026-12-29',true)"); p.wait_for_timeout(200); f = p.get_by_label('Meal date'); assert f.input_value() == 'Sat, Dec 26 – Tue, Dec 29' and cooks() is False, f.input_value(); assert not p.locator('.plan-ahead-list').is_visible(), 'S374: only while nothing is open'; shot('edit')
    field('Dec 26 to 30'); assert f.input_value() == 'Sat, Dec 26 – Wed, Dec 30' and p.locator('.recipe-bulk-error').last.inner_text() == '', f.input_value(); field('Dec 26 to 29'); assert f.input_value() == 'Sat, Dec 26 – Tue, Dec 29'; save()
    week(1); assert days()[:3] == ['Mon away', 'Tue away', 'Wed'], days(); week(0); assert ev("()=>Object.keys(readPlannedMeals().names[activePlanId])")[:4] == ['2026-12-26', '2026-12-27', '2026-12-28', '2026-12-29']
    # S374: hidden once dates are picked, back after Add (the meal joins it) and when the dates are cleared
    openit(); L = p.locator('.plan-ahead-list'); assert L.is_visible(); field('Feb 3'); assert not L.is_visible(); field(''); assert L.is_visible(); field('Feb 3 to 5'); assert not L.is_visible(); field('Feb 3'); p.get_by_label('Search recipes to plan').fill('shrimp'); p.locator('.plan-ahead-choice').first.click(); p.get_by_label('Add to planned meals').click(); p.wait_for_timeout(150); assert L.is_visible() and 'Shrimp tacos' in L.inner_text(), L.inner_text(); p.get_by_label('Cancel', exact=True).last.click()
    assert ev('document.documentElement.scrollWidth') <= 360
    assert not errors, errors
    c.close(); print('PASS', name)


srv = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(ROOT))); threading.Thread(target=srv.serve_forever, daemon=True).start()
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path='/opt/pw-browsers/chromium')
    for n in __import__('sys').argv[1:] or ['index.html', 'meal-rotation-test.html']: run(b, f'http://127.0.0.1:{srv.server_port}/', n)
    b.close()
