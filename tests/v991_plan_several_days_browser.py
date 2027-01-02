"""O37: Plan ahead for several days, Planned ahead on the Meals page, typed dinners on Next week. Both app files at 360px, the real files.
Calendar range (one day, reversed tap, across months), typed ranges, one row per day, Suggest the rest (Company first, none twice, paused and side
recipes left out), Change / Groceries / Delete with Undo, the company shortcut (only with Task Planner), X and phone Back save nothing, one Undo and
Redo for all days; the Meals page section (names open recipes, options save at once); a dinner typed by name on Next week, its groceries,
Start next week, Undo of that; choosing another meal for its day. Run both (the test app uses index.html's example week): python3 tests/v991_plan_several_days_browser.py (shots in /tmp/v991)"""
import json
import threading
from datetime import datetime, timezone
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright
from plan_add import NameBox, leave_overview, open_add
ROOT = Path(__file__).resolve().parents[1]
OUT = Path('/tmp/v991'); OUT.mkdir(exist_ok=True)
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

    # --- no Task Planner: no company shortcut; calendar range
    openit = lambda plus=True: (leave_overview(p), tidy(), p.locator('.plan-ahead-open').first.click(), p.wait_for_timeout(250), plus and open_add(p))
    openit(False); assert p.locator('.plan-visit').count() == 0
    open_add(p); p.get_by_label('Open calendar').last.click(); p.wait_for_timeout(200)  # S485: days are picked in the window of the +
    p.get_by_label('Next month').last.click()
    day('2027-01-04')
    day('2027-01-09'); shot('calendar')
    assert p.locator('.plan-date-popup .plan-ahead-day.in-range').count() == 6
    day('2027-01-12'); assert p.locator('.plan-date-popup .plan-ahead-day[aria-pressed=true]').count() == 1, 'a third tap starts over'
    day('2027-01-05'); day('2027-01-04'); day('2027-01-09')  # an earlier tap becomes the first day
    p.get_by_label('Use this date').first.click(); p.wait_for_timeout(200)
    assert p.get_by_label('Meal date').input_value() == 'Mon, Jan 4 – Sat, Jan 9'
    assert [r[0] for r in rows()] == [f'2027-01-0{n}' for n in range(4, 10)]
    assert not p.get_by_label('Search recipes to plan').is_visible()
    # a typed name on Tuesday, a recipe on Friday, then the rest
    p.get_by_label('Choose a meal for Tue, Jan 5, 2027').last.click(); p.wait_for_timeout(200); shot('picker')
    sugg = ev("[...document.querySelectorAll('.plan-meal-picker .weekday-meal-choice>span:first-child')].map(e=>e.textContent)")
    assert sugg and p.locator('.plan-meal-picker .master-category-card').count() > 3 and p.locator('.plan-meal-picker h3').inner_text() == 'Choose dinner' and p.locator('.weekday-suggest-open').is_visible(), sugg[:4]
    assert 'Paused pie' not in sugg
    p.locator('.plan-meal-picker input').fill('Prime rib for Grandma'); p.locator('.plan-meal-picker .weekday-add-row').click(); p.locator('.plan-meal-picker').get_by_label('Save', exact=True).click(); p.wait_for_timeout(200)
    p.get_by_label('Choose a meal for Fri, Jan 8, 2027').first.click(); p.locator('.plan-meal-picker input').fill('ziti'); p.locator('.plan-meal-picker [data-meal-id]', has_text='Baked ziti').click(); p.locator('.plan-meal-picker').get_by_label('Save', exact=True).click(); p.wait_for_timeout(200)
    shot('some'); p.get_by_text('Suggest the rest').click(); p.wait_for_timeout(200)
    full = rows(); names = [r[1] for r in full]
    assert len(set(names)) == 6 and 'Choose a meal' not in names and names[1] == 'Prime rib for Grandma' and names[4] == 'Baked ziti', names
    assert {names[0], names[2]} == {LONG, 'Honey garlic pork chops'}, names
    assert not p.locator('.plan-suggest:not(.event-menu-new,.event-menu-line)').is_visible()
    p.locator('.plan-span .plan-ahead-chevron').nth(1).click(); p.wait_for_timeout(150); shot('full')
    # delete one, its Undo puts it back; change one
    p.get_by_label('Delete plan for Tue, Jan 5, 2027').click(); assert rows()[1][1] == 'Choose a meal'
    p.locator('.staged-undo-toast .toast-undo').click(); assert rows()[1][1] == 'Prime rib for Grandma'
    # groceries for the typed one
    p.locator('.plan-span .plan-ahead-chevron').nth(1).click(); p.get_by_label('Groceries for Prime rib for Grandma').click()
    p.get_by_label('Show ingredients').count(); p.locator('.plan-groceries-toggle').click(); p.get_by_label('Groceries for this one-time meal').last.fill('1 prime rib'); p.get_by_label('Done').click(); p.wait_for_timeout(200)
    # X and phone Back save nothing
    p.get_by_label('Cancel', exact=True).last.click(); p.wait_for_timeout(300); assert plans() == []
    openit(); field('Jan 4 to 9'); p.get_by_text('Suggest the rest').click(); p.go_back(); p.wait_for_timeout(400)
    assert p.locator('.plan-ahead-dialog').count() == 1 and plans() == []; p.go_back(); p.wait_for_timeout(400); assert p.locator('.plan-ahead-dialog').count() == 0
    # typed ranges
    openit()
    for text, want in (('Jan 4 - 9', 'Mon, Jan 4 – Sat, Jan 9'), ('Dec 30 to Jan 2', 'Wed, Dec 30 – Sat, Jan 2'), ('Mon, Jan 4 – Sat, Jan 9', 'Mon, Jan 4 – Sat, Jan 9'), ('Jan 6', 'Wed, Jan 6, 2027')):
        field(text); assert p.get_by_label('Meal date').input_value() == want, (text, p.get_by_label('Meal date').input_value())
    field('Jan 4 to Mar 9'); assert 'up to 31' in dlg().inner_text()
    field('Jan 9 to Jan 4 2027'); assert 'like Dec 4' in dlg().inner_text()
    field('Jan 4 to 9'); p.get_by_text('Suggest the rest').click(); names = [r[1] for r in rows()]
    depth = ev('history.length'); save(); assert [x[1] for x in plans()] == names and ev('history.length') == depth + 1
    # one Undo / Redo
    p.locator('#undo').click(); p.wait_for_timeout(300); assert plans() == []
    p.locator('#redo').click(); p.wait_for_timeout(300); assert [x[1] for x in plans()] == names
    assert ev('recipeBulkBackupAPI.validate(recipeBulkBackupAPI.capture()),1') == 1

    # --- Meals page section
    sec = p.locator('.planned-ahead-card'); assert sec.count() == 1 and sec.locator('.plan-span-row').count() == 6
    order = ev("()=>{const l=[...document.querySelectorAll('.plan-meal-card,.planned-ahead-card,.extra-meals-card:not(.planned-ahead-card)')];return [l.at(-2).classList.contains('planned-ahead-card'),l.at(-1).classList.contains('extra-meals-card')]}")
    assert order == [True, True], order
    sec.locator('.plan-span-row .plan-ahead-chevron').nth(2).click(); p.wait_for_timeout(200)
    ev("()=>{const r=document.querySelector('.planned-ahead-card').getBoundingClientRect();scrollBy(0,r.top-150)}"); shot('meals-page')
    assert ev('document.documentElement.scrollWidth') <= 360
    sec.locator('.plan-span-name').first.click(); p.wait_for_timeout(500); assert ev('!!recipeViewer') and names[0] in p.locator('.recipe-viewer, #recipeViewer, body').first.inner_text()
    p.go_back(); p.wait_for_timeout(500); assert not ev('!!recipeViewer')
    # delete there: at once, with Undo
    if not sec.locator('.plan-ahead-actions').count(): sec.locator('.plan-span-row .plan-ahead-chevron').nth(2).click()
    p.get_by_label('Delete plan for Wed, Jan 6, 2027').click(); p.wait_for_timeout(300); assert len(plans()) == 5
    p.locator('.serving-undo-toast .toast-undo').click(); p.wait_for_timeout(300); assert len(plans()) == 6
    # Next week lists only what is after next week
    ev('()=>{rotationWeekOffset=1;renderList()}'); assert p.locator('.planned-ahead-card .plan-span-row').count() == 6
    ev('()=>{rotationWeekOffset=0;renderList()}')
    ev('()=>{savePlannedMeals(activePlanId,[],{});renderList()}'); assert p.locator('.planned-ahead-card').count() == 0

    # --- this week and next week: a span from today, one Undo puts every day back
    week = lambda w: ev("w=>{const s=w?previewMealPlanAdvance():{plan:mealPlans[0],entries:recipePlanEntries(activePlanId)};return Object.fromEntries(s.entries.filter(e=>!e.linkedTo).map(e=>[e.day,e.meal.name]))}", w)
    t0, n0 = week(0), week(1)
    openit(); field('Dec 26 to Jan 1'); assert len(rows()) == 7
    p.get_by_label('Choose a meal for Sun, Dec 27').first.click(); p.locator('.plan-meal-picker input').fill('Prime rib'); p.locator('.plan-meal-picker .weekday-add-row').click(); p.locator('.plan-meal-picker').get_by_label('Save', exact=True).click()
    p.get_by_label('Choose a meal for Wed, Dec 30').first.click(); p.locator('.plan-meal-picker input').fill('Ham dinner'); p.locator('.plan-meal-picker .weekday-add-row').click(); p.locator('.plan-meal-picker').get_by_label('Save', exact=True).click()
    p.get_by_text('Suggest the rest').click(); want = dict(rows()); assert 'Choose a meal' not in want.values(), want
    depth = ev('history.length'); save(); t1, n1 = week(0), week(1)
    assert t1['Saturday'] == want['2026-12-26'] and t1['Sunday'] == 'Prime rib', (t1, want)
    for d, k in (('Monday', '2026-12-28'), ('Tuesday', '2026-12-29'), ('Wednesday', '2026-12-30'), ('Thursday', '2026-12-31'), ('Friday', '2027-01-01')): assert n1[d] == want[k], (d, n1, want)
    assert ev('history.length') == depth + 1
    p.locator('#undo').click(); p.wait_for_timeout(300); assert (week(0), week(1), plans()) == (t0, n0, []), (t0, week(0), n0, week(1))
    p.locator('#redo').click(); p.wait_for_timeout(300); assert (week(0), week(1)) == (t1, n1), (t1, week(0), n1, week(1))
    ev('()=>savePlannedMeals(activePlanId,[],{})'); assert (week(0), week(1)) == (t0, n0), ('back to usual', t0, week(0), n0, week(1), want)

    # --- a dinner typed by name on Next week
    openit(); field('Dec 30'); p.get_by_label('Search recipes to plan').fill('Ham dinner'); p.locator('.plan-ahead-custom').click(); p.get_by_label('Groceries for this one-time meal').fill('1 ham'); save()
    assert week(1)['Wednesday'] == 'Ham dinner' and n0['Wednesday'] not in week(1).values()
    groc = ev("getGroceryContributions(false,'next').map(s=>s.line+'|'+s.mealName)"); assert '1 ham|Ham dinner' in groc and not any(n0['Wednesday'] in g for g in groc), groc
    assert p.locator('.planned-ahead-card').count() == 0, 'a dinner in next week shows on its day only (S350)'
    ev('()=>{rotationWeekOffset=1;renderList()}'); cardx = p.locator('.plan-meal-card[data-schedule-day=Wednesday]'); assert cardx.locator('.mealname').inner_text() == 'Ham dinner'
    cardx.locator('.meal-actions-toggle').click(); p.wait_for_timeout(300)
    cardx.scroll_into_view_if_needed(); shot('next-week-card')
    acts = cardx.locator('.shared-meal-action-grid button').all_inner_texts(); assert acts == ['Edit meal', 'Change meal', 'Groceries', 'Restore meal'], acts
    cardx.get_by_text('Edit meal').click(); p.get_by_label('Name', exact=True).fill('Baked ham'); p.get_by_label('Save name').click(); p.wait_for_timeout(300); assert week(1)['Wednesday'] == 'Baked ham'
    now = week(0); assert now == t0, 'this week untouched'
    # leaving the day empty ahead wins over the plan
    ev("()=>setNextWeekEmptyDays(activePlanId,['Wednesday'],true)"); assert 'Wednesday' not in week(1); ev("()=>setNextWeekEmptyDays(activePlanId,['Wednesday'],false)"); assert week(1)['Wednesday'] == 'Baked ham'
    # another choice for that day takes it off; Undo brings it back
    ev("()=>{rotationWeekOffset=1;const e=previewMealPlanAdvance().entries.find(e=>e.day==='Wednesday');applyRecipeBulk(['902'],{},{mealSelection:{planId:activePlanId,week:1,day:'Wednesday',category:e.cat,mealId:'902'}})}")
    assert week(1)['Wednesday'] == 'Baked ziti' and plans() == []
    ev("()=>document.getElementById('undo').click()"); p.wait_for_timeout(300); assert week(1)['Wednesday'] == 'Baked ham' and len(plans()) == 1
    # Start next week keeps it; undoing that and starting again keeps it too
    ev('()=>{rotationWeekOffset=0;renderList()}')
    for again in (0, 1):
        ev('()=>{advanceMealPlanWeek();setTimeout(()=>applyPlannedMeals(),0)}'); p.wait_for_timeout(500); assert week(0)['Wednesday'] == 'Baked ham', week(0)
        assert any('ham' in x for x in ev("getGroceryContributions(false,'rotation').map(s=>s.line)"))
        if not again:
            for _ in range(4):
                if week(0) == t0: break
                ev("()=>document.getElementById('undo').click()"); p.wait_for_timeout(300)
            assert week(0) == t0 and week(1)['Wednesday'] == 'Baked ham', (week(0), week(1))

    # --- company from Task Planner
    key = 'sharedHandoffV1:taskCalendar'; store = 'testStorage' if test else 'localStorage'
    comp = {'id': 'g1', 'name': 'Grandma', 'start': '2027-01-04', 'end': '2027-01-09', 'guests': 3}
    days = {f'2027-01-0{n}': {'company': comp} for n in range(4, 10)}; days['2027-01-06'] = {'company': comp, 'trip': {'id': 't', 'name': 'Lake Tahoe', 'start': '2027-01-06', 'end': '2027-01-06'}}
    days['2027-01-15'] = {'company': {'id': 'g2', 'name': 'Sam', 'guests': 1}}
    ev(f"v=>{store}.setItem('{key}',v)", json.dumps({'app': 'task-planner', 'version': 1, 'days': days}))
    openit(False); assert p.locator('.plan-visit').all_inner_texts() == ['Grandma\nMon, Jan 4 – Sat, Jan 9 · 3 guests', 'Sam\nFri, Jan 15, 2027 · 1 guest'], p.locator('.plan-visit').all_inner_texts()
    shot('company'); p.locator('.plan-visit').first.click(); p.wait_for_timeout(200); assert rows()[2][1] == 'Away · Lake Tahoe'
    p.get_by_text('Suggest the rest').click(); assert rows()[2][1] == 'Away · Lake Tahoe' and sum(r[1] == 'Choose a meal' for r in rows()) == 0; shot('away')
    p.get_by_label('Cancel', exact=True).last.click(); p.wait_for_timeout(300)
    openit(False); p.locator('.plan-visit').nth(1).click(); assert p.get_by_label('Search recipes to plan').is_visible() and not p.locator('.plan-span').is_visible()
    # a meal chosen first goes on the first free day
    p.get_by_label('Search recipes to plan').fill('shrimp'); p.locator('.plan-ahead-choice').first.click(); field('Jan 18 to 20'); assert [r[1] for r in rows()] == ['Shrimp tacos', 'Choose a meal', 'Choose a meal']
    p.get_by_label('Cancel', exact=True).last.click()
    assert not errors, errors
    c.close(); print('PASS', name)


srv = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(ROOT))); threading.Thread(target=srv.serve_forever, daemon=True).start()
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path='/opt/pw-browsers/chromium')
    for n in ['index.html', 'meal-rotation-test.html']: run(b, f'http://127.0.0.1:{srv.server_port}/', n)
    b.close()
