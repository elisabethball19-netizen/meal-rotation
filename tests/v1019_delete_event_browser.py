"""S299 (v1019): an event planned ahead can be deleted from its own window (trash between the check and X), with Undo.
Both app files at 360px. Run: python3 tests/v1019_delete_event_browser.py (shots in /tmp/v1019)"""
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
OUT = Path('/tmp/v1019'); OUT.mkdir(exist_ok=True)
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
    cards = lambda: ev("[...document.querySelectorAll('.planned-ahead-card')].map(c=>[c.querySelector('strong').textContent,c.querySelector('.planned-ahead-title small')?.textContent||'',c.querySelector('.planned-ahead-fold').getAttribute('aria-expanded'),[...c.querySelectorAll('.plan-span-name')].map(x=>x.textContent)])")
    undo = lambda: (ev("()=>document.getElementById('undo').click()"), p.wait_for_timeout(300)); redo = lambda: (ev("()=>document.getElementById('redo').click()"), p.wait_for_timeout(300))
    def choose(date, text): p.locator(f'.plan-span .plan-span-row[data-date="{date}"] .plan-span-name').click(); p.locator('.plan-meal-picker input[type=search]').fill(text); p.locator('.plan-meal-picker .weekday-add-row' if 'typed' in text else '.plan-meal-picker [data-meal-id]').first.click(); p.locator('.plan-meal-picker').get_by_label('Save', exact=True).click(); p.wait_for_timeout(200)
    empty = 'Choose a meal'

    toast = lambda: p.locator('.serving-undo-toast > span').inner_text(); trash = lambda: p.locator('.plan-event-delete')
    menu = lambda w=0: ev("w=>{const plan=mealPlans.find(p=>p.id===activePlanId);return (w?previewMealPlanAdvance(null,null,activePlanId).entries:getDisplayedWeekdayMealsForPlan(plan)).map(e=>e.day+e.meal.name)}", w)
    labels = lambda: ev("()=>[...document.querySelectorAll('.plan-event-label')].map(x=>x.textContent)")
    state = lambda: (cards(), plans(), names(), menu(), menu(1), labels())

    # nothing to delete: no trash on a new plan, one day or several
    openit(); assert not trash().is_visible(); field('Feb 1 to 3'); assert not trash().is_visible(); field('Feb 1'); assert not trash().is_visible(); p.get_by_label('Cancel', exact=True).last.click(); p.wait_for_timeout(300)
    # a trip far ahead with two dinners, one next to it that is its own event, and a lone dinner
    openit(); field('Jan 8 to 14'); nf().fill(LONG[:60]); choose('2027-01-08', 'baked ziti'); choose('2027-01-09', 'shrimp'); save()
    openit(); field('Jan 15 to 16'); nf().fill('Birthday'); choose('2027-01-15', 'honey'); save()
    openit(); field('Jan 20'); p.get_by_label('Search recipes to plan').fill('shrimp'); p.locator('.plan-ahead-choice').first.click(); save()
    full = state(); assert [x[0] for x in full[0]] == [LONG[:60].strip(), 'Birthday', 'Planned ahead'], full[0]
    p.locator('.planned-ahead-title').first.click(); p.wait_for_timeout(300); assert trash().is_visible(); assert trash().get_attribute('aria-label') == 'Delete ' + LONG[:60].strip()
    box = [p.locator('.plan-ahead-dialog > .meal-unified-actions > button').nth(i).bounding_box() for i in range(3)]; assert len({(round(x['width']), round(x['height']), round(x['y'])) for x in box}) == 1 and box[0]['x'] < box[1]['x'] < box[2]['x'], box; shot('window')
    trash().click(); p.wait_for_timeout(400); assert p.locator('.recipe-bulk-dialog').count() == 0
    assert toast() == LONG[:60].strip() + ' deleted, with its 2 planned meals', toast(); assert [x[0] for x in cards()] == ['Birthday', 'Planned ahead'] and len(plans()) == 2; p.screenshot(path=str(OUT / f'{tag}-toast.png')); assert ev('document.documentElement.scrollWidth') <= 360
    p.locator('.serving-undo-toast .toast-undo').click(); p.wait_for_timeout(400); assert state() == full; redo(); assert len(cards()) == 2; undo(); assert state() == full
    # X and phone Back after opening it change nothing
    p.locator('.planned-ahead-title').first.click(); p.wait_for_timeout(300); p.get_by_label('Cancel', exact=True).last.click(); p.wait_for_timeout(300); p.locator('.planned-ahead-title').first.click(); p.wait_for_timeout(300); p.go_back(); p.wait_for_timeout(400); assert p.locator('.recipe-bulk-dialog').count() == 0 and state() == full
    # reached from the list inside Plan ahead; the days made longer first: the neighbour keeps its name and dinner
    (leave_overview(p), tidy(), p.locator('.plan-ahead-open').first.click(), p.wait_for_timeout(250)); assert not trash().is_visible(); p.locator('.plan-name-head').first.click(); assert trash().is_visible(); field('Jan 8 to 15'); assert trash().is_visible(); trash().click(); p.wait_for_timeout(400); leave_overview(p)
    assert [x[:2] for x in cards()] == [full[0][1][:2], full[0][2][:2]] and cards()[0][3] == full[0][1][3], cards(); undo(); assert state() == full
    # made shorter first: the whole saved event still goes
    p.locator('.planned-ahead-title').first.click(); field('Jan 9 to 10'); nf().fill('Other name'); trash().click(); p.wait_for_timeout(400); assert [x[0] for x in cards()] == ['Birthday', 'Planned ahead'] and len(plans()) == 2; undo(); assert state() == full
    # S354 (v1102): the name opens a window about that event only; no pencil; the arrow folds the card and opens nothing
    assert p.locator('.planned-ahead-card button[aria-label^="Edit"]').count() == 2 and p.locator('.planned-ahead-head').first.locator('button').count() == 2
    p.locator('.planned-ahead-fold').first.click(); assert cards()[0][2] == 'false' and p.locator('.recipe-bulk-dialog').count() == 0; p.locator('.planned-ahead-fold').first.click()
    head = lambda: p.locator('.plan-ahead-dialog > strong').first.inner_text(); listed = lambda: p.locator('.plan-ahead-dialog .plan-ahead-section:not(.plan-day-section)').first.is_visible()
    p.locator('.planned-ahead-title').nth(1).click(); p.wait_for_timeout(300); assert head() == 'Edit Birthday' and not listed(); shot('edit-event')
    # a new name stays in the box while the days change; one Undo step
    nf().fill('Party'); field('Jan 15 to 17'); assert nf().input_value() == 'Party'; save(); assert cards()[1][:2] == ['Party', 'Fri, Jan 15 – Sun, Jan 17']; undo(); assert state() == full
    # other days move the event (its planned meals stay on their dates, as when it is made shorter); one day is still the event, with its meal in a row
    p.locator('.planned-ahead-title').nth(1).click(); field('Mar 1 to 3'); assert nf().input_value() == 'Birthday' and trash().is_visible(); save(); assert cards()[-1][:2] == ['Birthday', 'Mon, Mar 1 – Wed, Mar 3'] and len([x for x in cards() if x[0] == 'Birthday']) == 1, cards(); undo(); assert state() == full
    p.locator('.planned-ahead-title').nth(1).click(); field('Mar 1 to 3'); trash().click(); p.wait_for_timeout(400); assert 'Birthday' not in [x[0] for x in cards()] and len(plans()) == 3; undo(); assert state() == full
    p.locator('.planned-ahead-title').nth(1).click(); field('Jan 15'); assert [r[1] for r in rows()] == ['Honey garlic pork chops'] and nf().input_value() == 'Birthday'; field(''); assert len(rows()) == 1; save(); assert cards()[1][0] == 'Birthday' and len(cards()[1][3]) == 1, cards()
    p.locator('.planned-ahead-title').nth(1).click(); assert head() == 'Edit Birthday' and len(rows()) == 1; trash().click(); p.wait_for_timeout(400); undo(); undo(); assert state() == full
    # the unnamed card and the calendar icon still open Plan ahead with its list
    p.locator('.planned-ahead-title').nth(2).click(); p.wait_for_timeout(300); assert head() == 'Plan ahead' and listed(); leave_overview(p); p.wait_for_timeout(300)
    (tidy(), p.locator('.plan-ahead-open').first.click(), p.wait_for_timeout(250)); assert head() == 'Plan ahead' and listed(); leave_overview(p); p.wait_for_timeout(300); assert state() == full
    # an event without dinners, and days without a name
    openit(); field('Feb 1 to 3'); nf().fill('Snow days'); save(); p.locator('.planned-ahead-title').last.click(); trash().click(); p.wait_for_timeout(400); assert toast() == 'Snow days deleted' and state() == full, toast()
    openit(); field('Feb 1 to 3'); choose('2027-02-01', 'baked ziti'); save(); tidy(); p.locator('.plan-ahead-open').first.click(); p.wait_for_timeout(250); p.locator('.plan-name-head').last.click(); assert trash().get_attribute('aria-label') == 'Delete the plan for these days'; trash().click(); p.wait_for_timeout(400); assert toast() == 'Mon, Feb 1 – Wed, Feb 3 deleted, with its planned meal', toast(); assert state() == full
    # deleting meals keeps the event and all its days (her report): the first, a middle and the last day, down to none, on the Meals page; also after a reload
    openit(); field('Mar 1 to 4'); nf().fill('Balls Visit'); choose('2027-03-01', 'baked ziti'); choose('2027-03-02', 'shrimp'); choose('2027-03-04', 'honey'); save()
    visit = lambda: next((x for x in cards() if x[0] == 'Balls Visit'), None); card = lambda: p.locator('.planned-ahead-card[aria-label="Balls Visit"]')
    want = ['Baked ziti', 'Shrimp tacos', empty, 'Honey garlic pork chops']; assert visit()[3] == want
    for i in (0, 3, 1):
        day_ = f'2027-03-0{i + 1}'; card().locator('.planned-ahead-title').click(); p.locator(f'.plan-span .plan-span-row[data-date="{day_}"] .right-chevron').click(); p.get_by_label('Delete plan for').click(); save(); p.wait_for_timeout(300); want[i] = empty
        assert visit() == ['Balls Visit', 'Mon, Mar 1 – Thu, Mar 4', 'true', want], visit()
    undo(); assert visit()[3][1] == 'Shrimp tacos'; redo(); assert visit()[3] == [empty] * 4; p.reload(); p.wait_for_timeout(1000); assert visit()[1:] == ['Mon, Mar 1 – Thu, Mar 4', 'true', [empty] * 4]
    ev("()=>{const r=document.querySelector('.planned-ahead-card[aria-label=\"Balls Visit\"]').getBoundingClientRect();scrollBy(0,r.top-130)}"); shot('emptied')
    # longer days join it, before its first day and after its last, with or without meals; the same from inside the window
    card().locator('.planned-ahead-title').click(); field('Feb 27 to Mar 5'); assert nf().input_value() == 'Balls Visit'; save(); assert visit()[1] == 'Sat, Feb 27 – Fri, Mar 5' and len(visit()[3]) == 7, visit()
    card().locator('.planned-ahead-title').click(); choose('2027-02-27', 'baked ziti'); p.locator('.plan-span .plan-span-row[data-date="2027-02-27"] .plan-ahead-chevron').click(); p.locator('.plan-span').get_by_label('Delete plan for').click(); save(); assert visit()[1] == 'Sat, Feb 27 – Fri, Mar 5' and visit()[3] == [empty] * 7
    card().locator('.planned-ahead-title').click(); assert trash().is_visible(); trash().click(); p.wait_for_timeout(400); assert toast() == 'Balls Visit deleted' and state() == full
    # days without a name keep their days too; a lone dinner has no event to keep
    openit(); field('Mar 1 to 3'); choose('2027-03-02', 'baked ziti'); save(); r = p.locator('.planned-ahead-card').last; r.locator('[data-date="2027-03-02"] .plan-ahead-chevron').click(); r.get_by_label('Delete plan for').click(); p.wait_for_timeout(300); assert cards()[-1][3] == ['Shrimp tacos'] + [empty] * 3, cards()
    tidy(); p.locator('.plan-ahead-open').first.click(); p.wait_for_timeout(250); p.locator('.plan-name-head').last.click(); trash().click(); p.wait_for_timeout(400); assert state() == full; leave_overview(p)
    p.locator('[data-date="2027-01-20"] .plan-ahead-chevron').click(); p.locator('.planned-ahead-card').last.get_by_label('Delete plan for').click(); p.wait_for_timeout(300); assert [x[0] for x in cards()] == [LONG[:60].strip(), 'Birthday']; undo(); assert state() == full
    # an event in next week whose day had a meal chosen by hand: planning over it, then deleting that, keeps the day and shows the meal it goes back to
    ev("()=>{const s=plannedDateSlot(activePlanId,'2026-12-30');rotationWeekOffset=1;applyRecipeBulk(['902'],{},{mealSelection:{planId:activePlanId,week:1,day:s.day,category:s.cat,replaceFuture:[],mealId:'902',occasional:false,sourceKey:null,destinationKey:s.key},render:false});rotationWeekOffset=0;renderList()}"); assert 'WednesdayBaked ziti' in menu(1)
    openit(); field('Dec 28 to 31'); nf().fill('New Year'); choose('2026-12-30', 'honey'); save(); ny = lambda: next(x for x in cards() if x[0] == 'New Year'); nxt = ev("()=>{const m=new Map();for(const e of previewMealPlanAdvance(null,null,activePlanId).entries)if(e.meal&&!e.linkedTo&&!e.servingParentId&&!m.has(e.day))m.set(e.day,e.meal.name);return Object.fromEntries(m)}"); assert ny()[3] == [nxt['Monday'], nxt['Tuesday'], 'Honey garlic pork chops', nxt['Thursday']], ny()  # v1165: what Next week says
    c2 = p.locator('.planned-ahead-card[aria-label="New Year"]'); c2.locator('.planned-ahead-title').click(); p.locator('.plan-span .plan-span-row[data-date="2026-12-30"] .right-chevron').click(); p.locator('.plan-span').get_by_label('Delete plan for').click(); save(); p.wait_for_timeout(300); print('  after delete next week:', ny()[3]); assert len(ny()[3]) == 4 and ny()[1] == 'Mon, Dec 28 – Thu, Dec 31', ny()
    c2.get_by_label('Change dinner for Wed, Dec 30').click(); p.locator('.plan-meal-picker input[type=search]').fill('honey'); p.locator('.plan-meal-picker [data-meal-id]').first.click(); p.locator('.plan-meal-picker').get_by_label('Save', exact=True).click(); p.wait_for_timeout(300); assert ny()[3][2] == 'Honey garlic pork chops' and 'WednesdayHoney garlic pork chops' in menu(1)
    c2.locator('.planned-ahead-title').click(); trash().click(); p.wait_for_timeout(400); assert not [x for x in cards() if x[0] == 'New Year']
    for _ in range(20):
        if state() == full: break
        undo()
    assert state() == full, state()
    # this week and next week: the days go back to their usual meals, and Undo puts the event back
    openit(); field('Dec 25 to 30'); nf().fill('Cousins'); choose('2026-12-26', 'shrimp'); choose('2026-12-29', 'Soup typed by hand'); choose('2026-12-30', 'honey'); save(); on = state()
    assert 'SaturdayShrimp tacos' in on[3] and 'WednesdayHoney garlic pork chops' in on[4] and len(on[5]) == 3, on
    p.locator('.plan-event-label').first.click(); p.wait_for_timeout(300); assert head() == 'Edit Cousins'; trash().click(); p.wait_for_timeout(400); assert state() == full, (state(), full); undo(); assert state() == on, (state(), on)
    # once it has begun, the days gone by lose the name too; reload with the event deleted, then undo is gone but nothing breaks
    p.clock.set_fixed_time(datetime(2026, 12, 27, 19, tzinfo=timezone.utc)); ev('()=>renderList()'); assert len(labels()) == 3; p.locator('.plan-event-label:visible').first.click(); p.wait_for_timeout(300); trash().click(); p.wait_for_timeout(400); assert labels() == [], labels(); undo(); assert len(labels()) == 3; redo(); assert labels() == []
    p.reload(); p.wait_for_timeout(1000); assert labels() == [] and [x[0] for x in cards()] == [LONG[:60].strip(), 'Birthday', 'Planned ahead']
    assert not errors, errors
    c.close(); print('PASS', name)


srv = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(ROOT))); threading.Thread(target=srv.serve_forever, daemon=True).start()
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path='/opt/pw-browsers/chromium')
    for n in ['index.html', 'meal-rotation-test.html']: run(b, f'http://127.0.0.1:{srv.server_port}/', n)
    b.close()
