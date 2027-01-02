"""S504 (Elisabeth 2027-01-01 5:34 PM Pacific): a visit's Company snacks, and a trip's food, are listed in the event's Other meals on the Events tab; a tap opens the list.
Both app files at 360px. Run: python3 tests/v1260_event_snacks_browser.py (shots in /tmp/v1260)"""
import json
import sys
import threading
from datetime import datetime, timezone
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).resolve().parent))
from v1165_week_tabs_browser import Quiet, ROOT
OUT = Path('/tmp/v1260'); OUT.mkdir(exist_ok=True)
SNACKS = ['Chips', 'Jalapeno Cheetos', 'Chopped veggies', 'Oreos']


def run(b, base, name):
    test = name != 'index.html'; errors = []
    c = b.new_context(viewport={'width': 360, 'height': 740}, device_scale_factor=2, is_mobile=True, has_touch=True, service_workers='block', timezone_id='America/Boise')
    p = c.new_page(); p.set_default_timeout(4000); p.on('pageerror', lambda e: errors.append(str(e)))
    p.clock.install(time=datetime(2027, 1, 1, 19, tzinfo=timezone.utc))
    c.add_init_script("""for(const k of ["","mealRotationTestSandboxV1:"])localStorage.setItem(k+"mealRotationBackupNudgeV1",'{"first":"2026-12-22","asked":"2027-12-31"}')""")
    if test: c.add_init_script("for(const [k,v] of Object.entries(%s))if(localStorage.getItem('mealRotationTestSandboxV1:'+k)===null)localStorage.setItem('mealRotationTestSandboxV1:'+k,v)" % json.dumps(run.sample))
    p.goto(base + name); p.wait_for_timeout(900)
    ev = (lambda code, arg=None: p.evaluate('([s,a])=>inApp(s,a)', [code, arg])) if test else p.evaluate
    if not test: ev('quickStartSampleWeek()'); p.wait_for_timeout(1200); run.sample = ev('captureBackupStorage()')
    no = p.get_by_text('Not now', exact=True)
    if no.count(): no.first.click()
    store = 'testStorage' if test else 'localStorage'
    tab = lambda: (ev("()=>{mealsEventsOpen=true;renderList({readOnly:true})}"), p.wait_for_timeout(250))
    undo = lambda: (ev("()=>document.getElementById('undo').click()"), p.wait_for_timeout(300))
    shot = lambda n: (ev("()=>document.querySelectorAll('#aiToast,.page-tip,.serving-undo-toast,.page-video-card').forEach(e=>e.remove())"), p.wait_for_timeout(250), p.screenshot(path=str(OUT / f'{name.split(".")[0]}-{n}.png')))
    evs = [('g1', 'Ball family', 'company', '2027-01-05', '2027-01-09'), ('g2', 'The Hendersons', 'company', '2027-03-05', '2027-03-07'), ('t1', 'Barnes Family Campout', 'trip', '2027-08-19', '2027-08-23')]
    days = {}
    for i, n, k, a, z in evs:
        for d in range(int(a[-2:]), int(z[-2:]) + 1): days[f'{a[:8]}{d:02d}'] = {k: {'id': f'{i}@{a}', 'name': n, 'start': a, 'end': z, **({'guests': 5} if k == 'company' else {})}}
    food = ['Trail mix', 'Hot dog buns for both nights and the lunch on the way home', 'Marshmallows']

    def chored(d=days, trip=food):
        ev(f"v=>{store}.setItem('sharedHandoffV1:taskCalendar',v)", json.dumps({'app': 'task-planner', 'version': 1, 'household': 4, 'days': d, 'tripFood': {'t1@2027-08-19': trip}, 'events': [{'id': i, 'name': n, 'kind': k, 'start': a, 'end': z} for i, n, k, a, z in evs], 'gone': []}))
        ev('()=>syncSharedEvents()'); p.wait_for_timeout(300); tab()
    part = lambda n: p.locator(f'.event-part[aria-label="{n}"]'); row = lambda n='Ball family': part(n).locator('.event-food-row'); names = lambda n='Ball family': row(n).locator('.event-food-names').inner_text().split(', ')
    win = p.locator('.event-grocery-window'); flip = lambda n: (win.get_by_label('Include ' + n, exact=True).click(), p.wait_for_timeout(100)); ok = lambda: (win.get_by_role('button', name='Save', exact=True).click(), p.wait_for_timeout(450))
    texts = lambda: ev("()=>manualGroceryItems().map(i=>i.text)")
    chored(trip=[]); assert part('Ball family').count() == 1 and not p.locator('.event-food-row').count()  # an empty list: nothing
    ev("n=>{const v=eventGroceryStore();v.lists.company={items:n.map((name,i)=>({id:'eg-'+i,name})),seeded:true};saveEventGroceryStore(v)}", SNACKS); chored()
    # listed under Other meals; a visit months away waits like its switches do; a trip lists its food
    assert names() == SNACKS and row().locator('.event-food-title').inner_text() == 'Company snacks'; assert not row('The Hendersons').count()
    assert names('Barnes Family Campout') == food and row('Barnes Family Campout').locator('.event-food-title').inner_text() == 'Trip groceries'
    ev("()=>{const h=eventHome(activePlanId,{name:'Ball family',from:'2027-01-05',to:'2027-01-09'}),g={name:'Ball family',from:'2027-01-05',to:'2027-01-09'};saveTripRecipes(h,g,[{id:'r1',mealId:String(meals[0].id)},{id:'r2',name:'Banana bread for the drive home'}])}"); tab()
    row().scroll_into_view_if_needed(); p.evaluate('()=>scrollBy(0,200)'); shot('1-visit'); row('Barnes Family Campout').scroll_into_view_if_needed(); p.evaluate('()=>scrollBy(0,200)'); shot('2-trip')
    left = p.evaluate("()=>{const b=document.querySelector('.event-trip-recipes:has(.event-food-row)');return [...b.querySelectorAll('.inline-side-name,.event-food-title')].map(e=>{const r=document.createRange();r.selectNodeContents(e);return Math.round(r.getBoundingClientRect().left)})}"); assert len(left) == 3 and len(set(left)) == 1, left
    # a tap opens that list; X and Back change nothing; a switch off takes it out, Undo brings it back, and the page stays where it was
    row().evaluate("e=>e.scrollIntoView({block:'center'})"); p.wait_for_timeout(200); y = p.evaluate('()=>scrollY'); row().click(); assert win.count() == 1 and win.locator('h3').inner_text() == 'Company snacks'; flip('Oreos'); p.go_back(); p.wait_for_timeout(400); assert not win.count() and names() == SNACKS
    row().click(); flip('Oreos'); ok(); assert names() == SNACKS[:3], names(); assert abs(p.evaluate('()=>scrollY') - y) < 3, (y, p.evaluate('()=>scrollY')); undo(); tab(); assert names() == SNACKS
    row().click(); win.get_by_label('Add an ingredient').fill('Salsa'); win.get_by_role('button', name='Add', exact=True).click(); flip('Chips'); ok(); assert names() == SNACKS[1:] + ['Salsa'], names()
    # all off: the row stays, so they can be switched on again
    row().click(); [flip(n) for n in SNACKS[1:] + ['Salsa']]; ok(); assert names() == ['None switched on']; shot('3-none'); undo(); tab(); assert names() == SNACKS[1:] + ['Salsa']
    # onto the shopping list, bought and cleared: still this visit's snacks; switched off while on the list: gone
    add = lambda: (ev("()=>addEventFood(comingEvents().find(e=>e.kind==='company'))"), tab())
    add(); assert sorted(texts()) == sorted(SNACKS[1:] + ['Salsa']) and names() == SNACKS[1:] + ['Salsa']
    row().click(); flip('Salsa'); ok(); assert names() == SNACKS[1:]; add(); assert 'Salsa' not in texts() and names() == SNACKS[1:]
    ev("()=>saveManualGroceryItems([])"); tab(); assert names() == SNACKS[1:], names(); row().click(); ok(); assert names() == SNACKS[1:]
    # food on the list for another visit isn't this one's
    ev("()=>saveManualGroceryItems([{id:'x1',text:'Chips',checked:false,event:{kind:'company',id:'g9@2027-01-12',name:'Others'}}])"); tab(); assert names() == SNACKS[1:]
    # switched off in Settings, or no Smorgas Chored: no row; not in Plan ahead's own window, which saves only on its check
    ev(f"()=>{store}.setItem('mealRotationEventGroceriesOnV1','{{\"company\":false}}')"); tab(); assert not row().count() and row('Barnes Family Campout').count(); ev(f"()=>{store}.removeItem('mealRotationEventGroceriesOnV1')"); tab(); assert row().count()
    ev("()=>openPlanAheadDialog('2027-01-05','2027-01-09',true)"); p.wait_for_timeout(300); assert p.locator('.plan-ahead-dialog .trip-recipes').count() and not p.locator('.plan-ahead-dialog .event-food-row').count(); p.go_back(); p.wait_for_timeout(400)
    ev(f"()=>{store}.removeItem('sharedHandoffV1:taskCalendar')"); tab(); assert not p.locator('.event-food-row').count()
    assert p.evaluate('()=>document.documentElement.scrollWidth') <= 360 and not errors, errors
    print(name, 'ok'); c.close()


if __name__ == '__main__':
    server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(ROOT))); threading.Thread(target=server.serve_forever, daemon=True).start()
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for f in ('index.html', 'meal-rotation-test.html'): run(b, f'http://127.0.0.1:{server.server_port}/', f)
        b.close()
    server.shutdown()
