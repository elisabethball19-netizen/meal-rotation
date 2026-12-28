"""S368: recipes saved with a trip, without a day: on its card, in its window, from an Away line, and offered on the Shopping List.
Both app files at 360px. Run: python3 tests/v1115_trip_recipes_browser.py (shots in /tmp/s364)"""
import json
import threading
from datetime import datetime, timezone
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT = Path(__file__).resolve().parents[1]
OUT = Path('/tmp/s368'); OUT.mkdir(exist_ok=True)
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
    pickr = lambda t: (findr(t), p.wait_for_timeout(300), p.locator('.trip-day-choice').get_by_label('Save', exact=True).click(), p.wait_for_timeout(300))
    addrow = lambda scope: p.locator(scope + ' .trip-recipe-add').click()
    manual = lambda: ev("()=>manualGroceryItems().map(i=>[i.text,i.recipeName||''])")
    shop = lambda on: (p.locator(f"#mealBottomNav [data-destination={'grocery' if on else 'top'}]").click(), p.wait_for_timeout(500))
    ev("()=>{meals.find(m=>m.id===902).name='Banana bread';meals.find(m=>m.id===902).ingredients=['3 bananas','2 cups flour','Topping:','1 tsp cinnamon'];persist();renderList()}")
    # added while the trip is made, meals off: nothing on the page but the card that holds it; X in the window saves nothing
    openit(); field('Dec 26 to 27'); nf().fill('Idaho'); assert p.locator('.plan-ahead-dialog .trip-recipes').count() == 1 and not p.locator('.plan-ahead-dialog .trip-recipes').is_visible(); pick('trip'); assert p.locator('.plan-ahead-dialog .trip-recipes').is_visible()
    addrow('.plan-ahead-dialog'); shot('picker'); pickr('banana'); shot('window'); w = p.locator('.plan-ahead-dialog .trip-recipes')
    # S375, in the window: the same row and actions; Change recipe and phone Back keep the window; X takes it off
    w.get_by_label('Actions for Banana bread').click(); p.wait_for_timeout(300); shot('window-open'); assert w.locator('.side-action-grid button').all_inner_texts() == ['Change recipe', 'Groceries', 'Choose a day'], w.locator('.side-action-grid button').all_inner_texts()
    w.locator('button', has_text='Change recipe').click(); p.wait_for_timeout(300); p.go_back(); p.wait_for_timeout(400); assert w.count() == 1 and not p.locator('.serving-add-dialog').count() and w.locator('.inline-side-name').all_inner_texts() == ['Banana bread']
    w.locator('button', has_text='Change recipe').click(); p.wait_for_timeout(300); findr('shrimp', 'Use this recipe'); assert w.locator('.inline-side-name').all_inner_texts() == ['Shrimp tacos'], w.locator('.inline-side-name').all_inner_texts()
    if not w.locator('.inline-side-body').count(): w.get_by_label('Actions for Shrimp tacos').click(); p.wait_for_timeout(200)
    w.get_by_label('Take Shrimp tacos off the trip').click(); p.wait_for_timeout(200); assert w.locator('.inline-side-name').count() == 0; addrow('.plan-ahead-dialog'); pickr('banana'); assert w.locator('.inline-side-name').all_inner_texts() == ['Banana bread']
    p.get_by_label('Cancel', exact=True).last.click(); p.wait_for_timeout(200); assert saved() == [] and names() == {}
    openit(); field('Dec 26 to 27'); nf().fill('Idaho'); pick('trip'); addrow('.plan-ahead-dialog'); pickr('banana'); save()
    assert saved() == [['Idaho', '2026-12-27', '902', '']] and tops() == ['Idaho'] and recs() == ['Banana bread'] and p.locator('#list>.trip-empty-card').count() == 2 and icon('trip') == 'Hide trips', (saved(), tops(), recs())
    undo(); assert saved() == [] and tops() == []; redo(); assert recs() == ['Banana bread']; full('card')
    p.reload(); p.wait_for_timeout(900); ev("()=>{showLastCooked=false;renderList()}"); assert recs() == ['Banana bread']
    week(1); assert recs() == ['Banana bread'], 'on Next week too, until the trip is over'; week(0)
    # on the card: open the recipe, add another, a typed one, its groceries, take it off with Undo
    p.locator('#list .trip-recipes [data-trip-recipe] .inline-side-name').click(); p.wait_for_timeout(500); assert p.locator('#recipeViewer').inner_text().find('Banana bread') >= 0; p.go_back(); p.wait_for_timeout(500)
    addrow('#list'); pickr('honey'); addrow('#list'); pickr('typed snack mix'); assert recs() == ['Banana bread', 'Honey garlic pork chops', 'typed snack mix'], recs()
    p.get_by_label('Actions for typed snack mix').click(); p.locator('.trip-recipes button', has_text='Groceries').click(); p.wait_for_timeout(200); groc_typed('Pretzels\nRaisins'); p.wait_for_timeout(300); assert ev("()=>allTripRecipes(activePlanId)[2].ingredients") == ['Pretzels', 'Raisins']
    p.get_by_label('Actions for Honey garlic pork chops').click(); full('open-options'); p.get_by_label('Take Honey garlic pork chops off the trip').click(); p.wait_for_timeout(300); assert recs() == ['Banana bread', 'typed snack mix'] and toast() == 'Honey garlic pork chops is off the trip', toast(); undo(); assert len(recs()) == 3; redo(); assert len(recs()) == 2
    # S375: the same look as Sides on a meal; the same actions; Change recipe, Scale (its groceries too), Undo each; opening one closes the other cards
    look = lambda sel: ev("s=>{const b=document.querySelector(s),f=e=>{const c=getComputedStyle(e);return [c.fontSize,c.fontWeight,Math.round(e.getBoundingClientRect().height),Math.round(e.getBoundingClientRect().left-b.getBoundingClientRect().left)].join()};return ['.inline-sides-header strong','.inline-sides-header .serving-icon-action','.inline-side-heading','.side-arrow-toggle','.inline-side-name','.inline-side-trash','.side-action-grid','.side-action-grid button'].map(q=>q+' '+(q.includes('grid')&&!q.includes('button')||q.includes('trash')||q.includes('header .')?'':f(b.querySelector(q))))}", sel)
    acts = lambda: p.locator('.trip-recipes .side-action-grid button').all_inner_texts()
    p.locator('#list>.plan-meal-card[data-schedule-day=Thursday] .meal-actions-toggle').click(); p.wait_for_timeout(300); p.locator('.plan-card-expanded').get_by_label('Add side', exact=True).click(); p.wait_for_timeout(200); p.locator('.serving-add-search').fill('honey'); p.locator('.serving-tick-row input').first.check(); p.locator('.serving-add-dialog').get_by_label('Add selected side').click(); p.wait_for_timeout(500)
    if not p.locator('.plan-card-expanded .inline-side-body').count(): p.locator('.plan-card-expanded .side-arrow-toggle').first.click(); p.wait_for_timeout(300)
    sides = look('.plan-card-expanded .serving-sides-box'); full('sides'); p.get_by_label('Actions for Banana bread').click(); p.wait_for_timeout(500); assert p.locator('.plan-card-expanded').count() == 0; mine = look('#list .trip-recipes'); full('like-sides'); print(*[x for x in zip(sides, mine) if x[0] != x[1]], sep='\n')
    assert acts()[:6] == ['Open recipe', 'Edit recipe', 'Change recipe', 'Groceries', 'Scale', 'Choose a day'], acts()
    p.locator('.trip-recipes button', has_text='Scale').click(); p.wait_for_timeout(300); p.locator('.recipe-scale-window').get_by_text('2×', exact=True).first.click(); p.locator('.recipe-scale-window').get_by_label('Apply recipe scale').click(); p.wait_for_timeout(400); assert ev("()=>allTripRecipes(activePlanId)[0].scale") == 2 and 'Scaled 2×' in p.locator('.trip-recipes').inner_text() and ev("()=>tripRecipeNotices()[0].items[0].scale") == 2; undo(); assert ev("()=>allTripRecipes(activePlanId)[0].scale??1") == 1
    if not acts(): p.get_by_label('Actions for Banana bread').click(); p.wait_for_timeout(300)
    p.locator('.trip-recipes button', has_text='Change recipe').click(); p.wait_for_timeout(200); findr('shrimp', 'Use this recipe'); assert recs() == ['Shrimp tacos', 'typed snack mix'] and not p.locator('.trip-day-choice').count(), recs(); undo(); assert recs() == ['Banana bread', 'typed snack mix']
    if acts(): p.locator('.trip-recipes .side-arrow-toggle[aria-expanded=true]').click(); p.wait_for_timeout(300)
    # Shopping List: one card, one tap; headings left out; Undo; X answers no; asked once
    had = manual(); shop(True); note = p.locator('.trip-recipe-notice'); assert note.count() == 1 and note.locator('.spice-mix-tip-text').inner_text() == 'Add ingredients for Banana bread and typed snack mix (Idaho) to your shopping list?', note.inner_text(); shot('shopping')
    note.locator('.spice-mix-notice-name').first.click(); p.wait_for_timeout(300); sw = p.locator('.plan-groceries-row'); assert sw.count() == 4 or sw.count() == 3, sw.count(); sw.filter(has_text='flour').locator('.preference-switch-control').click(); p.get_by_label('Done', exact=True).click(); p.wait_for_timeout(400)
    note.locator('.spice-mix-notice-yes').click(); p.wait_for_timeout(400); got = [x for x in manual() if x not in had]; assert got == [['3 bananas', 'Banana bread'], ['Pretzels', ''], ['Raisins', '']], got; assert note.count() == 0 and [x[3] for x in saved()] == ['added', 'added']; shot('shopping-added')
    undo(); assert manual() == had and note.count() == 1; note.locator('.spice-mix-tip-close').click(); p.wait_for_timeout(300); assert note.count() == 0 and manual() == had and [x[3] for x in saved()] == ['no', 'no']; undo(); assert note.count() == 1; shop(False)
    # new days and a new name keep them; switching meals on shows the days too; two trips share the card
    p.locator('#list .planned-ahead-title').first.click(); p.wait_for_timeout(250); nf().fill('Grandma in Idaho'); field('Jan 8 to 10'); save(); assert [x[:2] for x in saved()] == [['Grandma in Idaho', '2027-01-10']] * 2 and tops() == ['Grandma in Idaho'] and p.locator('#list>.trip-empty-card').count() == 0, (saved(), tops())
    p.locator('#list .planned-ahead-title').first.click(); p.wait_for_timeout(250); p.locator('.trip-cooks .preference-switch-control').click(); save(); assert cards()[0][3] == ['Choose a meal'] * 3 + ['Banana bread', 'typed snack mix'], cards(); full('with-days')
    openit(); field('Feb 5 to 7'); nf().fill('Grandma in Idaho'); assert kind() == 'trip'; save(); assert len(saved()) == 2 and tops() == ['Trips'], (saved(), tops()); assert ev("()=>Object.values(readPlannedMeals().cook)[0]") == {'Grandma in Idaho@2027-01-10': True, 'Grandma in Idaho@2027-02-07': False}, 'the second trip of that name has its own answer'
    openit(); field('Mar 5 to 7'); nf().fill('Camping'); addrow('.plan-ahead-dialog'); pickr('shrimp'); save(); assert tops() == ['Trips'] and small('trip') == 'Grandma in Idaho, Grandma in Idaho, Camping'; ev("()=>document.querySelectorAll('.event-group-title,.event-group-item .planned-ahead-fold').forEach(b=>b.click())"); full('two-trips')
    shop(True); assert note.count() == 0, 'Jan 8 is more than two weeks off'; p.clock.set_fixed_time(datetime(2026, 12, 27, 19, tzinfo=timezone.utc)); shop(False); shop(True); assert note.count() == 1, 'asked from two weeks before'; shop(False); p.clock.set_fixed_time(datetime(2026, 12, 23, 19, tzinfo=timezone.utc)); ev('()=>renderList()')
    # deleting a trip takes its recipes, the other trip keeps its own; Undo
    p.locator('#list .event-group-item .planned-ahead-title').first.click(); p.wait_for_timeout(250); trash().click(); p.wait_for_timeout(400); assert [x[0] for x in saved()] == ['Camping']; undo(); assert len(saved()) == 3
    # a deleted recipe is simply gone from the trip
    # a trip only Task Planner knows: Add a recipe on its Away line; the meals of its days are not touched
    ev(f"()=>{{{store}.removeItem(PLANNED_MEALS_KEY);renderList()}}"); tr = {'id': 't@1', 'name': 'Boise', 'start': '2026-12-24', 'end': '2026-12-29'}; cal({f'2026-12-{d}': {'trip': tr} for d in range(24, 30)}); ev("()=>leaveWeekEmpty(['Thursday','Friday'],null,true)"); m = (menu(), menu(1))
    p.locator('#list>.plan-meal-card[data-schedule-day=Friday] .calendar-day-note').click(); p.wait_for_timeout(300); shot('away'); txt = p.locator('.calendar-questions-dialog button.smallbtn').all_inner_texts(); assert txt[0] == 'Trip groceries' and txt[-2:] == ['Add a recipe', 'Plan meals for this trip'], txt
    p.locator('.calendar-questions-dialog button', has_text='Add a recipe').click(); p.wait_for_timeout(200); pickr('banana'); assert saved() == [['Boise', '2026-12-29', '902', '']] and (menu(), menu(1)) == m and recs() == ['Banana bread'], (saved(), menu())
    full('away-card'); undo(); assert saved() == [] and names() == {}
    # it is in a backup
    redo(); assert 'recipes' in ev('()=>JSON.stringify(captureBackupStorage())')
    assert ev('document.documentElement.scrollWidth') <= 360
    assert not errors, errors
    c.close(); print('PASS', name)


srv = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(ROOT))); threading.Thread(target=srv.serve_forever, daemon=True).start()
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path='/opt/pw-browsers/chromium')
    for n in __import__('sys').argv[1:] or ['index.html', 'meal-rotation-test.html']: run(b, f'http://127.0.0.1:{srv.server_port}/', n)
    b.close()
