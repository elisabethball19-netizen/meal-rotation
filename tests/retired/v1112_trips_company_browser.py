"""S365: two or more trips share one Trips card, visits one Company card; icons at the top hide and show them.
Both app files at 360px. Run: python3 tests/v1112_trips_company_browser.py (shots in /tmp/s364)"""
import json
import threading
from datetime import datetime, timezone
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT = Path(__file__).resolve().parents[1]
OUT = Path('/tmp/s364'); OUT.mkdir(exist_ok=True)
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
    c.add_init_script("document.addEventListener('DOMContentLoaded',()=>{const s=document.createElement('style');s.textContent='#aiToast,.serving-undo-toast{pointer-events:none!important}';document.head.append(s)})")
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
    openit = lambda: (tidy(), p.locator('.plan-ahead-open').first.click(), p.wait_for_timeout(250))
    save = lambda: (p.get_by_label('Save planned meals').click(), p.wait_for_timeout(400))
    field = lambda t: (p.get_by_label('Meal date').fill(t), p.get_by_label('Meal date').press('Enter'), ev('()=>document.activeElement?.blur()'), p.wait_for_timeout(200))
    day = lambda d: p.locator(f'.plan-date-popup .plan-ahead-day[data-date="{d}"]').click()

    names = lambda: ev('planNamesFor()'); nf = lambda: p.get_by_label('Name for these days (optional)')
    cards = lambda: ev("[...document.querySelectorAll('.planned-ahead-card')].map(c=>[c.querySelector('strong').textContent,c.querySelector('.planned-ahead-title small')?.textContent||'',c.querySelector('.planned-ahead-fold').getAttribute('aria-expanded'),[...c.querySelectorAll('.plan-span-name')].map(x=>x.textContent)])")
    undo = lambda: (ev("()=>document.getElementById('undo').click()"), p.wait_for_timeout(300)); redo = lambda: (ev("()=>document.getElementById('redo').click()"), p.wait_for_timeout(300))
    def choose(date, text): p.locator(f'.plan-span .plan-span-row[data-date="{date}"] .plan-span-name').click(); p.locator('.plan-meal-picker input[type=search]').fill(text); p.locator('.plan-meal-picker .plan-ahead-custom' if 'typed' in text else '.plan-meal-picker .plan-ahead-choice').first.click(); p.wait_for_timeout(200)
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
    icon = lambda k: ev("k=>{const b=document.getElementById('events-'+k);return !b||b.hidden||!b.getClientRects().length?'':b.title}", k)
    tops = lambda: ev("()=>[...document.querySelectorAll('#list>.planned-ahead-card')].map(c=>c.querySelector('strong').textContent)")
    small = lambda k: p.locator(f'.event-group-card[data-kind={k}] .event-group-title small').inner_text()
    inside = lambda k: ev("k=>[...document.querySelectorAll('.event-group-card[data-kind='+k+'] .event-group-item')].map(c=>[c.querySelector('strong').textContent,c.querySelector('.planned-ahead-fold').getAttribute('aria-expanded'),c.getClientRects().length>0])", k)
    kind = lambda: ev("()=>{const b=document.querySelector('.event-kind-choice');return b.hidden?null:b.querySelector('input:checked').value}")
    pick = lambda k: p.locator(f'.event-kind-choice input[value={k}]').check()
    def full(label): p.set_viewport_size({'width': 360, 'height': 1350}); tidy(); ev("()=>{scrollTo(0,0);document.activeElement?.blur()}"); p.wait_for_timeout(300); assert ev('document.documentElement.scrollWidth') <= 360; p.screenshot(path=str(OUT / f'{tag}-{label}.png')); p.set_viewport_size({'width': 360, 'height': 740})
    ev('()=>{showLastCooked=false;renderList()}'); assert icon('trip') == icon('company') == '', 'nothing to hide: no icons'
    # the name decides at first: the same trip in Task Planner, a word, else Other; the choice shows only once there is a name
    openit(); assert kind() is None if ev("()=>!!document.querySelector('.event-kind-choice')") else True
    field('Dec 26 to 30'); nf().fill(''); assert kind() is None; nf().fill('Idaho'); assert kind() == 'trip'; nf().fill('Balls Visit'); assert kind() == 'company'; nf().fill('Birthday'); assert kind() == 'other'
    nf().fill('Idaho'); p.locator('.trip-cooks .preference-switch-control').click(); shot('window'); save(); assert tops() == ['Idaho'] and icon('trip') == 'Hide trips' and icon('company') == '' and 'kinds' not in raw(), (tops(), icon('trip'))
    # one trip keeps its own card, the icon still hides it
    p.locator('#events-trip').click(); p.wait_for_timeout(300); assert tops() == [] and icon('trip') == 'Show trips'; p.locator('#events-trip').click(); p.wait_for_timeout(300); assert tops() == ['Idaho']
    openit(); field('Jan 15 to 17'); nf().fill('Lake'); assert kind() == 'other'; pick('trip'); nf().fill('Lake Tahoe with everyone and a long name'); assert kind() == 'trip', 'a picked kind stays while the name is typed'; p.locator('.trip-cooks .preference-switch-control').click(); save()
    assert tops() == ['Trips'] and small('trip') == 'Idaho, Lake Tahoe with everyone and a long name' and raw()['kinds'] == {ev('activePlanId'): {'Lake Tahoe with everyone and a long name': 'trip'}}, (tops(), raw())
    undo(); assert tops() == ['Idaho'] and 'kinds' not in raw(); redo(); assert tops() == ['Trips']
    openit(); field('Jan 4 to 6'); nf().fill('Balls Visit'); save(); assert tops() == ['Trips', 'Balls Visit'] and icon('company') == 'Hide company'
    openit(); field('Feb 2 to 3'); nf().fill('Birthday'); save(); openit(); field('Feb 10 to 12'); nf().fill('Grandma'); pick('company'); save()
    openit(); field('Jan 20'); p.get_by_label('Search recipes to plan').fill('shrimp'); p.locator('.plan-ahead-choice').first.click(); assert kind() is None; save()
    assert tops() == ['Trips', 'Company', 'Planned ahead', 'Birthday'], tops()
    hts = ev("()=>[...document.querySelectorAll('#list .event-group-card')].map(c=>+c.getBoundingClientRect().height.toFixed(1))"); assert hts == [62, 62], hts
    full('closed')
    # opens and closes, each trip inside starts closed; a reload remembers
    p.locator('.event-group-card[data-kind=trip] .event-group-title').click(); assert [x[1:] for x in inside('trip')] == [['false', True]] * 2 and [x[2] for x in inside('company')] == [False, False]
    full('open'); p.locator('.event-group-item .planned-ahead-fold').first.click(); assert inside('trip')[0][1] == 'true'; full('trip-open')
    p.reload(); p.wait_for_timeout(900); ev('()=>{showLastCooked=false;renderList()}'); assert inside('trip')[0] == ['Idaho', 'true', True] and inside('trip')[1][1] == 'false' and tops() == ['Trips', 'Company', 'Planned ahead', 'Birthday']
    # a meal chosen inside, a tap on the name edits, delete with Undo
    p.locator('.event-group-item .plan-span-name').first.click(); p.locator('.plan-meal-picker input[type=search]').fill('ziti'); p.locator('.plan-meal-picker .plan-ahead-choice').first.click(); p.wait_for_timeout(400); assert 'Baked ziti' in [x[1] for x in plans()]
    p.locator('.event-group-item .planned-ahead-title').first.click(); p.wait_for_timeout(250); assert dlg().locator('strong').first.inner_text() == 'Edit Idaho' and kind() == 'trip'; before = raw(); pick('company'); p.get_by_label('Cancel', exact=True).last.click(); p.wait_for_timeout(200); assert raw() == before
    # changing only the kind saves, moves the card, and Undo brings it back
    tidy(); p.locator('.event-group-item .planned-ahead-title').first.click(); p.wait_for_timeout(250); pick('company'); save(); assert tops() == ['Company', 'Lake Tahoe with everyone and a long name', 'Planned ahead', 'Birthday'] and len(inside('company')) == 3, tops()
    undo(); assert tops()[:2] == ['Trips', 'Company'] and len(inside('company')) == 2
    # a renamed event keeps the kind she picked
    p.locator('.event-group-card[data-kind=company] .event-group-title').click(); p.locator('.event-group-card[data-kind=company] .event-group-item .planned-ahead-title', has_text='Grandma').click(); p.wait_for_timeout(250); assert kind() == 'company'; nf().fill('Nana'); assert kind() == 'company'; save(); assert small('company') == 'Balls Visit, Nana' and list(raw()['kinds'][ev('activePlanId')]) == ['Lake Tahoe with everyone and a long name', 'Nana'], raw()['kinds']
    # hide each; remembered after a reload and on Next week; day cards keep the event's name; other pages have no icons
    lab = labels(); p.locator('#events-trip').click(); p.wait_for_timeout(300); assert tops() == ['Company', 'Planned ahead', 'Birthday'] and icon('trip') == 'Show trips' and icon('company') == 'Hide company' and labels() == lab
    p.locator('#events-company').click(); p.wait_for_timeout(300); assert tops() == ['Planned ahead', 'Birthday']; full('hidden')
    p.reload(); p.wait_for_timeout(900); assert tops() == ['Planned ahead', 'Birthday'] and icon('trip') == 'Show trips'
    ev("()=>{rotationWeekOffset=1;showLastCooked=false;renderList({readOnly:true})}"); assert tops() == ['Planned ahead', 'Birthday']; ev("()=>scrollTo(0,0)"); p.locator('#events-trip').click(); p.locator('#events-company').click(); p.wait_for_timeout(900); full('next')
    ev("()=>{rotationWeekOffset=0;renderList({readOnly:true})}")
    # showing brings the card into view
    p.locator('#events-company').click(); p.wait_for_timeout(300); ev("()=>scrollTo(0,0)"); p.locator('#events-company').click(); p.wait_for_timeout(1200); box = p.locator('.event-group-card[data-kind=company]').bounding_box(); nav = p.locator('#mealBottomNav').bounding_box(); assert box['y'] >= 0 and box['y'] + min(box['height'], 62) <= nav['y'], (box, nav)
    # a new trip while trips are hidden shows them again; an edit that keeps the kind does not
    ev("()=>scrollTo(0,0)"); p.locator('#events-trip').click(); p.wait_for_timeout(300); openit(); field('Mar 3 to 5'); nf().fill('Beach trip'); p.locator('.trip-cooks .preference-switch-control').click(); save(); assert tops()[0] == 'Trips' and icon('trip') == 'Hide trips'
    p.locator('#mealBottomNav [data-destination=groups]').click(); p.wait_for_timeout(400); assert icon('trip') == icon('company') == ''; p.locator('#mealBottomNav [data-destination=top]').click(); p.wait_for_timeout(400); assert icon('trip') == 'Hide trips'
    # the top bar fits on one line, also on a small phone and with larger text; the copy link icon may be there too
    for w in (320, 360, 412):
        p.set_viewport_size({'width': w, 'height': 740}); ev("()=>scrollTo(0,0)"); b = ev("()=>[...document.querySelectorAll('.tab-actions>*')].filter(x=>x.getClientRects().length).map(x=>{const r=x.getBoundingClientRect();return [x.id||x.className,Math.round(r.left),Math.round(r.right),Math.round(r.top+r.height/2)]})"); print('  ', w, b); assert b[-1][2] <= w and all(x[2] <= y[1] + 1 for x, y in zip(b, b[1:])) and len({x[3] for x in b}) == 1 and ev('document.documentElement.scrollWidth') <= w, b
    assert not errors, errors
    c.close(); print('PASS', name)


srv = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(ROOT))); threading.Thread(target=srv.serve_forever, daemon=True).start()
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path='/opt/pw-browsers/chromium')
    for n in __import__('sys').argv[1:] or ['index.html', 'meal-rotation-test.html']: run(b, f'http://127.0.0.1:{srv.server_port}/', n)
    b.close()
