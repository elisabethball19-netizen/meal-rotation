"""O41-O44 (v996): an optional name for days in Plan ahead, empty days of a span kept on the Meals page, one card per event that folds,
the event name after the group name on day cards.
Also: the week's decided button shows once first-time setup is done. Both app files at 360px. Run: python3 tests/v996_planned_events_browser.py (shots in /tmp/v996)"""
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
OUT = Path('/tmp/v996'); OUT.mkdir(exist_ok=True)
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
    events_under_week.install(p, ev)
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

    names = lambda: ev('planNamesFor()'); nf = lambda: NameBox(p, ev)
    cards = lambda: ev("[...document.querySelectorAll('.planned-ahead-card:not(.event-group-card),.event-group-item')].map(c=>[c.querySelector('strong').textContent,c.querySelector('.planned-ahead-title small')?.textContent||'',c.querySelector('.planned-ahead-fold').getAttribute('aria-expanded'),[...c.querySelectorAll('.plan-span-name')].map(x=>x.textContent)])")
    undo = lambda: (ev("()=>document.getElementById('undo').click()"), p.wait_for_timeout(300)); redo = lambda: (ev("()=>document.getElementById('redo').click()"), p.wait_for_timeout(300))
    def choose(date, text): p.locator(f'.plan-span .plan-span-row[data-date="{date}"] .plan-span-name').click(); p.locator('.plan-meal-picker input[type=search]').fill(text); p.locator('.plan-meal-picker [data-meal-id]').first.click(); p.locator('.plan-meal-picker').get_by_label('Save', exact=True).click(); p.wait_for_timeout(200)
    empty = 'Choose a meal'

    # the tester's case: seven days, two dinners, no name; the empty days are kept
    openit(); assert not nf().is_visible(); field('Jan 8 to 14'); assert not nf().is_visible() and nf().input_value() == ''; shot('span')
    choose('2027-01-08', 'baked ziti'); choose('2027-01-09', 'shrimp'); save()
    assert cards() == [['Planned ahead', '', 'true', ['Baked ziti', 'Shrimp tacos'] + [empty] * 5]], cards()
    assert len(plans()) == 2, 'an empty day is not a planned meal'
    undo(); assert cards() == [] and names() == {}; redo(); assert len(cards()[0][3]) == 7
    # filling one in from the Meals page, one Undo
    p.locator('.planned-ahead-card [data-date="2027-01-13"] .plan-span-name').click(); p.locator('.plan-meal-picker input[type=search]').fill('honey'); p.locator('.plan-meal-picker [data-meal-id]').first.click(); p.locator('.plan-meal-picker').get_by_label('Save', exact=True).click(); p.wait_for_timeout(400)
    assert cards()[0][3][5] == 'Honey garlic pork chops'; undo(); assert cards()[0][3][5] == empty; redo()
    # the pencil opens those days; a name turns it into its own card; only the name changed is still one Undo step
    p.locator('.planned-ahead-title').click(); p.wait_for_timeout(300); assert len(rows()) == 7 and nf().input_value() == ''
    nf().fill('Company coming: Aunt Margaret, Uncle Theodore and the cousins'); p.screenshot(path=str(OUT / f'{tag}-name.png')); save()
    long = 'Company coming: Aunt Margaret, Uncle Theodore and the cousins'[:60]; assert cards()[0][:2] == [long, 'Fri, Jan 8 – Thu, Jan 14'], cards()
    undo(); assert cards()[0][0] == 'Planned ahead'; redo(); assert cards()[0][0] == long
    # X keeps the old name; clearing it goes back
    p.locator('.planned-ahead-title').click(); nf().fill('Nope'); p.get_by_label('Cancel', exact=True).last.click(); p.wait_for_timeout(300); assert cards()[0][0] == long
    # a second event and a dinner on its own: three cards, by date
    openit(); field('Jan 20 to 22'); nf().fill('Birthday'); choose('2027-01-20', 'baked ziti'); save()
    openit(); field('Jan 18'); p.get_by_label('Search recipes to plan').fill('shrimp'); p.locator('.plan-ahead-choice').first.click(); save()
    assert [c[0] for c in cards()] == [long, 'Planned ahead', 'Birthday'], cards()
    ev("()=>{const r=document.querySelector('.planned-ahead-card').getBoundingClientRect();scrollBy(0,r.top-130)}"); shot('cards')
    # fold by the arrow (the name edits since v1102); it stays folded after a redraw and a reload
    p.locator('.planned-ahead-fold').nth(0).click(); p.locator('.planned-ahead-fold').nth(1).click(); assert [c[2] for c in cards()] == ['false', 'false', 'true'] and not p.locator('.planned-ahead-card').first.locator('.plan-span-row').first.is_visible()
    ev('()=>renderList()'); assert [c[2] for c in cards()] == ['false', 'false', 'true']; shot('folded'); p.reload(); p.wait_for_timeout(1000); assert [c[2] for c in cards()] == ['false', 'false', 'true']
    p.locator('.planned-ahead-fold').nth(0).click(); p.locator('.planned-ahead-fold').nth(1).click(); assert [c[2] for c in cards()] == ['true'] * 3
    # Plan ahead lists the events; a tap opens one; shorter days leave the rest out, other events stay
    (leave_overview(p), tidy(), p.locator('.plan-ahead-open').first.click(), p.wait_for_timeout(250)); assert p.locator('.plan-name-head b').all_inner_texts() == [long, 'Birthday']; shot('dialog-list'); p.locator('.plan-name-head').nth(1).click(); assert [r[0] for r in rows()] == ['2027-01-20', '2027-01-21', '2027-01-22'] and nf().input_value() == 'Birthday'
    field('Jan 20 to 21'); assert nf().input_value() == 'Birthday'; save(); assert cards()[2][1] == 'Wed, Jan 20 – Thu, Jan 21' and len(cards()[0][3]) == 7
    # the last dinner leaves the event and its days (S299, v1019), and Undo brings the dinner back
    third = p.locator('.planned-ahead-card').nth(2); third.locator('.planned-ahead-title').click(); p.locator('.plan-span .plan-span-row .right-chevron').first.click(); p.locator('.plan-span').get_by_label('Delete plan for').click(); save(); p.wait_for_timeout(300);  # O66: taken off in its window
    assert cards()[2] == ['Birthday', 'Wed, Jan 20 – Thu, Jan 21', 'true', [empty] * 2]
    undo(); assert cards()[2][3] == ['Baked ziti', empty]
    # a name with no dinners yet is kept, its days too when the name goes; days that never had either are not
    openit(); field('Feb 1 to 3'); nf().fill('Snow days'); save(); assert cards()[-1] == ['Snow days', 'Mon, Feb 1 – Wed, Feb 3', 'true', [empty] * 3]
    p.locator('.planned-ahead-title').last.click(); nf().fill(''); save(); assert len([d for d in names() if d > '2027-01-31']) == 3; (leave_overview(p), tidy(), p.locator('.plan-ahead-open').first.click(), p.wait_for_timeout(250)); p.locator('.plan-name-head').last.click(); p.locator('.plan-event-delete').click(); p.wait_for_timeout(300); leave_overview(p); assert 'Snow days' not in [c[0] for c in cards()] and not [d for d in names() if d > '2027-02']
    openit(); field('Mar 1 to 3'); save(); assert not [d for d in names() if d > '2027-02']
    # a named day in this week and next week shows its name after the group; the usual meal stays
    ev("()=>window.eventNames=()=>[...document.querySelectorAll('.plan-meal-card')].filter(c=>c.querySelector('.plan-event-label')).map(c=>[c.dataset.date.slice(5),c.querySelector('.plan-event-label').parentElement.textContent])")
    labels = lambda: p.evaluate('eventNames()'); menu = lambda: ev("()=>getDisplayedWeekdayMealsForPlan(mealPlans.find(p=>p.id===activePlanId)).map(e=>e.day+e.meal.name)")
    before = menu(); openit(); field('Dec 25 to 30'); nf().fill('Cousins'); save()
    assert labels() == [['12-25', 'Grill / Skillet · Cousins'], ['12-26', 'Slow Cooker / Soup · Cousins'], ['12-27', 'Leftovers / Takeout · Cousins']], labels()
    assert cards()[0][:2] == ['Cousins', 'Fri, Dec 25 – Wed, Dec 30'] and cards()[0][3] == [ev("()=>{const m=new Map();for(const e of previewMealPlanAdvance(null,null,activePlanId).entries)if(e.meal&&!e.linkedTo&&!e.servingParentId&&!m.has(e.day))m.set(e.day,e.meal.name);return Object.fromEntries(m)}")[d] for d in ('Monday', 'Tuesday', 'Wednesday')] and before == menu()
    ev("()=>scrollTo(0,document.querySelector('.plan-event-label').getBoundingClientRect().top+scrollY-200)"); shot('labels')
    ev('()=>{rotationWeekOffset=1;renderList()}'); assert [x[0] for x in labels()] == ['12-28', '12-29', '12-30'] and all(x[1].endswith(' · Cousins') for x in labels()) and [x[0] for x in cards()][:2] == ['Cousins', long]  # v1165: an event stays on its tab until it is over
    p.locator('.plan-event-label').first.click(); p.wait_for_timeout(200); assert len(rows()) == 6; nf().fill('Company coming: Aunt Margaret and Uncle Theodore'); save(); ev('()=>scrollTo(0,0)'); shot('labels-long'); assert ev('document.documentElement.scrollWidth') <= 360
    p.locator('.plan-event-label').first.click(); nf().fill('Cousins'); save(); ev('()=>{rotationWeekOffset=0;renderList()}')
    # a day with no group, and one with two groups
    kept = ev("()=>JSON.stringify(weekdayCategories)"); ev("()=>{weekdayCategories.Saturday=[weekdayCategories.Saturday,weekdayCategories.Friday].flat();weekdayCategories.Sunday=[];saveActiveMealPlan(false);renderList()}")
    got = dict(labels()); assert got['12-27'] == 'Cousins' and got['12-26'].endswith(' · Cousins') and got['12-26'].count('·') == 2, got; ev("()=>scrollTo(0,document.querySelectorAll('.plan-event-label')[1].getBoundingClientRect().top+scrollY-200)"); shot('labels-groups')
    ev("k=>{weekdayCategories=JSON.parse(k);saveActiveMealPlan(false);renderList()}", kept)
    # two days later, the days that went by keep the name, and the card its first day
    p.clock.set_fixed_time(datetime(2026, 12, 27, 19, tzinfo=timezone.utc)); ev('()=>renderList()'); assert len(labels()) == 3 and cards()[0][1] == 'Fri, Dec 25 – Wed, Dec 30'
    p.locator('.plan-event-label:visible').first.click(); p.wait_for_timeout(200); assert rows()[0][0] == '2026-12-27'; p.get_by_label('Cancel', exact=True).last.click(); p.wait_for_timeout(300)
    # names travel in a backup
    assert 'Birthday' in ev("()=>captureBackupStorage().mealRotationPlannedMealsV1")
    # Task Planner's company and trip give the name to start with; nothing is saved from looking
    store = 'testStorage' if test else 'localStorage'; co = {'id': 'g1', 'name': 'Grandma', 'guests': 3}; tr = {'id': 't', 'name': 'Lake Tahoe'}
    days = {**{f'2027-04-0{n}': {'company': co} for n in range(1, 5)}, '2027-04-10': {'trip': tr}, '2027-04-11': {'trip': tr}}
    ev(f"v=>{store}.setItem('sharedHandoffV1:taskCalendar',v)", json.dumps({'app': 'task-planner', 'version': 1, 'days': days})); was = names()
    (leave_overview(p), tidy(), p.locator('.plan-ahead-open').first.click(), p.wait_for_timeout(250)); p.locator('.plan-visit').first.click(); assert nf().input_value() == 'Grandma'; field('Apr 12 to 13'); assert nf().input_value() == 'Grandma'  # other dates for the visit keep its name (S461)
    p.go_back(); p.wait_for_timeout(300); openit(); field('Apr 10 to 11'); assert nf().input_value() == 'Lake Tahoe'; field('Apr 4 to 10'); assert nf().input_value() == ''; save(); assert names() == was
    openit(); field('Apr 1 to 4'); choose('2027-04-01', 'baked ziti'); save(); assert ['Grandma', 'Thu, Apr 1 – Sun, Apr 4'] in [x[:2] for x in cards()]
    assert not errors, errors
    c.close(); print('PASS', name)


srv = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(ROOT))); threading.Thread(target=srv.serve_forever, daemon=True).start()
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path='/opt/pw-browsers/chromium')
    for n in ['index.html', 'meal-rotation-test.html']: run(b, f'http://127.0.0.1:{srv.server_port}/', n)
    b.close()
