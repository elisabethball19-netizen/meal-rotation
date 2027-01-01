"""D27 (v1193): saved menus for events that come back. The card after an event, the menu window, Use this menu on new dates, a changed event, sick days,
several meals, one meal from a menu on a day, a week that ended, deleted recipes, Undo and Redo, backup, reload. Both app files at 360px.
Run: python3 tests/v1193_event_menus_browser.py (shots in /tmp/v1193)"""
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
OUT = Path('/tmp/v1193'); OUT.mkdir(exist_ok=True)
LONG = 'Foil packet sausage and potatoes with a very long name that wraps twice'
SEED = '''()=>{const add=(id,name,cat)=>meals.push({...JSON.parse(JSON.stringify(meals[0])),id,name,cat,rotation:true,recipeStatus:'rotation',ingredients:['1 lb '+name.split(' ')[0].toLowerCase()]});
 add(901,%s,'Slow Cooker / Soup');add(902,'Campfire chili','Quick Pasta');add(903,'Chicken noodle soup','Slow Cooker / Soup');add(904,'Rice porridge','Quick Pasta');add(905,'Shrimp tacos','Tacos & Bowls');add(906,'Banana bread','Sheet Pan');persist();showMealPlanTabs=false;renderList()}''' % json.dumps(LONG)
MENUS = "JSON.parse(localStorage.getItem(PLANNED_MEALS_KEY)||'{}').menus||[]"


def run(b, base, name):
    tag = name.split('.')[0]; test = name != 'index.html'; errors = []
    c = b.new_context(viewport={'width': 360, 'height': 740}, device_scale_factor=2, is_mobile=True, has_touch=True, service_workers='block', timezone_id='America/Boise')
    p = c.new_page(); p.set_default_timeout(5000); p.on('pageerror', lambda e: errors.append(str(e)))
    clock = lambda y, m, d: p.clock.set_fixed_time(datetime(y, m, d, 19, tzinfo=timezone.utc))
    p.clock.install(time=datetime(2026, 12, 25, 19, tzinfo=timezone.utc))  # Friday noon in Boise; the week starts Mon Dec 21
    c.add_init_script("""for(const k of ["","mealRotationTestSandboxV1:"])localStorage.setItem(k+"mealRotationBackupNudgeV1",'{"first":"2026-12-25","asked":"2027-12-31"}')""")  # no backup reminder over the page
    if test:
        c.add_init_script("for(const [k,v] of Object.entries(%s))if(localStorage.getItem('mealRotationTestSandboxV1:'+k)===null)localStorage.setItem('mealRotationTestSandboxV1:'+k,v)" % json.dumps(run.sample))
    p.goto(base + name); p.wait_for_timeout(900)
    ev = (lambda code, arg=None: p.evaluate('([s,a])=>inApp(s,a)', [code.replace('localStorage', 'testStorage'), arg])) if test else p.evaluate
    if not test: ev('quickStartSampleWeek()'); p.wait_for_timeout(1200); run.sample = ev('captureBackupStorage()')
    no = p.get_by_text('Not now', exact=True)
    if no.count(): no.first.click()
    p.wait_for_timeout(300); ev(SEED)
    tidy = lambda: ev("()=>document.querySelectorAll('#aiToast,.page-tip,.serving-undo-toast,.app-notes').forEach(e=>e.remove())")
    shot = lambda label: (tidy(), ev('()=>document.activeElement?.blur()'), p.wait_for_timeout(300), p.screenshot(path=str(OUT / f'{tag}-{label}.png')))
    draw = lambda: (ev('()=>{mealsEventsOpen=false;renderList({readOnly:true})}'), p.wait_for_timeout(150))
    menus = lambda: ev(MENUS)
    note = lambda: [x.strip() for x in p.locator('.event-menu-notice .spice-mix-tip-text').all_text_contents()]
    undo = lambda: (ev("()=>document.getElementById('undo').click()"), p.wait_for_timeout(300)); redo = lambda: (ev("()=>document.getElementById('redo').click()"), p.wait_for_timeout(300))
    rows = lambda: [' '.join(x.split()) for x in p.locator('.event-menu-rows .plan-span-row').all_inner_texts()]
    wide = lambda: ev("document.documentElement.scrollWidth-innerWidth")
    dlg = lambda: p.locator('.event-menu-dialog')
    def put(days, event, kind, cooks=None, trip=()):
        ev('''([days,name,kind,cooks,trip])=>{const names=planNamesFor(),plan=plannedMealsFor().map(p=>({...p}));for(const [date,meal]of days){names[date]=name;if(meal)putPlannedMeal(plan,date,typeof meal==='string'?{custom:true,name:meal}:{id:meal})}
         savePlannedMeals(activePlanId,plan,names,[],{name,kind,cooks,recipes:trip.map(id=>({id:newPlannedId(),mealId:String(id)})),on:days.at(-1)[0]})}''', [days, event, kind, cooks, list(trip)]); p.wait_for_timeout(200)
    def add(text, recipe=True):
        p.locator('.event-menu-dialog').get_by_text('Add a meal', exact=True).click(); pick(text, recipe)
    def pick(text, recipe=True):
        p.locator('.serving-add-dialog .serving-add-search').fill(text); p.wait_for_timeout(150)
        (p.locator('.serving-add-dialog .serving-add-row[data-meal-id], .serving-add-dialog .serving-tick-row').first if recipe else p.locator('.serving-add-dialog .serving-add-simple').first).click()
        p.locator('.serving-add-dialog .meal-unified-actions button').first.click(); p.wait_for_timeout(250)
    def dates(first, last=None):
        pop = p.locator('.plan-date-popup')
        for _ in range(14):
            if pop.locator(f'[data-date="{first}"]').count(): break
            pop.get_by_label('Next month').click()
        pop.locator(f'[data-date="{first}"]').click()
        if last: pop.locator(f'[data-date="{last}"]').click()
        pop.get_by_label('Use this date').click(); p.wait_for_timeout(600)
    planned = lambda plan='activePlanId': ev(f"plannedMealsFor({plan}).map(x=>[x.date,plannedMealName(x)]).sort()")
    def use(first, i=0, check=True):  # a tap on a menu in Plan ahead: pick day 1, then the check
        plan_ahead(); p.locator('.event-menus .plan-visit').nth(i).click(); p.wait_for_timeout(250); p.locator('.event-menu-when').click(); p.wait_for_timeout(200); dates(first)
        if check: p.locator('.event-menu-use').get_by_label('Use this menu').click(); p.wait_for_timeout(600)
    ticks = lambda: [' | '.join(x.split('\n')) for x in p.locator('.event-menu-use .serving-tick-row').all_inner_texts()]
    edit = lambda i=0: (p.locator('.event-menus .plan-visit').nth(i).click(), p.wait_for_timeout(200), p.get_by_label('Change this menu').click(), p.wait_for_timeout(250))
    def plan_ahead():
        p.get_by_label('Plan ahead', exact=True).click(); p.wait_for_timeout(300)

    # 1. a trip that ended (planned past the week it is now): the card, its preview, X and Undo, the check and Undo
    put([['2026-12-28', 901], ['2026-12-29', 902], ['2026-12-30', 0], ['2026-12-31', 'Hot dogs and corn']], 'Camping', 'trip', True, [906]); draw(); assert note() == [], note()
    ev("()=>{const v=readPlannedMeals();for(const x of v.plans[activePlanId])x.applied=x.date;localStorage.setItem(PLANNED_MEALS_KEY,JSON.stringify(v))}")
    clock(2027, 1, 1); draw(); assert note() == ['Save the meals from Camping as a menu for next time?'], note(); assert wide() <= 0; shot('card')
    assert p.locator('.event-menu-notice').bounding_box()['y'] < p.locator('#list .plan-meal-card').first.bounding_box()['y']
    p.locator('.event-menu-notice .spice-mix-notice-name').click(); p.wait_for_timeout(300); assert rows() == ['Day 1 ' + LONG, 'Day 2 Campfire chili', 'Day 3 No meal', 'Day 4 Hot dogs and corn'], rows(); shot('preview')
    assert p.locator('.event-menu-dialog .inline-side-name').all_text_contents() == ['Banana bread'] and not p.get_by_label('Delete menu').is_visible()
    p.go_back(); p.wait_for_timeout(300); assert not dlg().count() and not menus() and len(note()) == 1
    p.get_by_label('No menu from Camping').click(); p.wait_for_timeout(200); assert not note() and not menus(); undo(); assert len(note()) == 1
    p.get_by_label('Save Camping as a menu').click(); p.wait_for_timeout(200); assert not note() and [m['name'] for m in menus()] == ['Camping']; undo(); assert not menus() and len(note()) == 1; redo(); assert len(menus()) == 1 and not note()

    # 2. Plan ahead lists it; change, take a day out, move, rename, cancel saves nothing
    plan_ahead(); assert p.locator('.event-menus .plan-visit').all_inner_texts() == ['Camping\n4 days · 1 for the trip']; shot('list')
    edit(); shot('menu'); assert p.get_by_label('Delete menu').is_visible() and wide() <= 0
    p.get_by_label('Take day 3 out').click(); assert rows()[2] == 'Day 3 Hot dogs and corn' and len(rows()) == 3
    p.get_by_label('Show options for Campfire chili').click(); p.wait_for_timeout(100); shot('menu-open'); p.get_by_label('Move Campfire chili').click(); p.wait_for_timeout(200); p.locator('.event-menu-place').get_by_text('Day 1', exact=True).click(); shot('place'); p.locator('.event-menu-place').get_by_label('Save', exact=True).click(); p.wait_for_timeout(200)
    assert rows()[:2] == ['Day 1 Campfire chili', 'Day 2 ' + LONG], rows()
    saved = ev('captureState()'); before = menus(); dlg().get_by_label('Cancel', exact=True).click(); p.wait_for_timeout(200); assert menus() == before and ev('captureState()') == saved and p.locator('.plan-ahead-dialog').count() == 2
    p.get_by_label('Change this menu').click(); p.wait_for_timeout(200); p.get_by_label('Take day 3 out').click(); dlg().get_by_label('Save menu').click(); p.wait_for_timeout(300)
    assert len(menus()[0]['items']) == 3 and p.locator('.event-menus .plan-visit small').inner_text() == '3 days · 1 for the trip'
    assert ticks() == [LONG + ' | Day 1', 'Campfire chili | Day 2', 'Hot dogs and corn | Day 3', 'Banana bread | For the trip'], ticks(); shot('use'); p.locator('.event-menu-use').get_by_label('Cancel', exact=True).click(); p.go_back(); p.wait_for_timeout(300)

    # 3. used on new dates: the check without a day asks for it; an unticked meal is left out; the event is normal and the menu stays
    plan_ahead(); p.locator('.event-menus .plan-visit').click(); p.wait_for_timeout(200); p.locator('.event-menu-use').get_by_label('Use this menu').click(); p.wait_for_timeout(200); dates('2027-06-17'); assert ticks()[0] == LONG + ' | Thu, Jun 17' and not planned()[-1][0] > '2027-06'; shot('use-dated')
    p.locator('.event-menu-use .serving-tick-row').nth(1).click(); p.locator('.event-menu-use').get_by_label('Use this menu').click(); p.wait_for_timeout(600)
    assert not p.locator('.recipe-bulk-dialog').count(); assert ev("[...document.querySelectorAll('.week-tabs [aria-selected=true]')].map(b=>b.textContent)") == ['Camping']
    day = lambda: [' '.join(x.split()) for x in p.locator('.event-day-card').all_inner_texts()]
    assert day() == ['THU 17 ' + LONG, 'FRI 18 Choose a meal', 'SAT 19 Hot dogs and corn'], day(); assert p.locator('.event-trip-recipes .inline-side-name').all_text_contents() == ['Banana bread']; shot('used')
    undo(); assert not [x for x in planned() if x[0] > '2027-06'] and not ev("mealsEvents().length"); redo(); assert len([x for x in planned() if x[0] > '2027-06']) == 2
    kept = menus()
    ev("()=>{const d=plannedMealsFor().map(p=>({...p}));putPlannedMeal(d,'2027-06-19',{id:905});const n=planNamesFor();n['2027-06-20']='Camping';putPlannedMeal(d,'2027-06-20',{custom:true,name:'Pizza in town'});savePlannedMeals(activePlanId,d,n)}"); assert menus() == kept
    # the same days with other dates and name still know their menu
    ev("()=>{const g=planNameGroups(planNamesFor()).find(g=>g.name==='Camping'),n=planNamesFor();delete n['2027-06-17'];for(const d in n)if(d>'2027-06')n[d]='Lake camping';savePlannedMeals(activePlanId,plannedMealsFor().filter(p=>p.date!=='2027-06-17').map(p=>({...p})),n,[],{name:'Lake camping',recipes:tripRecipes(activePlanId,g),on:g.to,was:g,cooks:true})}")
    assert ev("readPlannedMeals().menuLinks.map(l=>l.name)") == ['Lake camping']; undo()
    # 4. afterwards: the offer to update; the menu's own days stay; same again = no question
    ev("()=>{const v=readPlannedMeals();for(const x of v.plans[activePlanId])x.applied=x.date;localStorage.setItem(PLANNED_MEALS_KEY,JSON.stringify(v))}")
    clock(2027, 6, 21); draw(); assert note() == ['Update the menu Camping with the meals you had this time?'], note(); shot('update')
    p.get_by_label('Update the menu Camping').click(); p.wait_for_timeout(200); assert [(i['day'], i['name']) for i in sorted(menus()[0]['items'], key=lambda i: i['day'])] == [(1, LONG), (2, 'Campfire chili'), (3, 'Shrimp tacos'), (4, 'Pizza in town')], menus(); assert len(menus()) == 1 and not note()
    undo(); assert len(menus()[0]['items']) == 3 and len(note()) == 1; redo()
    clock(2027, 7, 1); use('2027-08-02'); assert [x[0][-2:] for x in planned() if x[0] > '2027-08'] == ['02', '03', '04', '05'], planned()
    ev("()=>{const v=readPlannedMeals();for(const x of v.plans[activePlanId])x.applied=x.date;localStorage.setItem(PLANNED_MEALS_KEY,JSON.stringify(v))}"); clock(2027, 8, 6); draw(); assert note() == [], note()
    # 5. a list without days from before (S445): not shown, not asked about, kept in the record; a new menu always has days and needs a name once
    clock(2026, 12, 25); ev("()=>{const v=readPlannedMeals();delete v.names;delete v.cook;delete v.recipes;v.plans={};v.menus.push({id:'sick',name:'Sick days',byDay:false,days:0,items:[menuItemFrom(meals.find(m=>m.id===903),0,activePlanId)],trip:[]});v.menuLinks=[{menu:'sick',name:'Sick days',on:'2026-12-24'}];localStorage.setItem(PLANNED_MEALS_KEY,JSON.stringify(v))}")
    ev("()=>{const n={};n['2026-12-25']=n['2026-12-26']='Sick days';savePlannedMeals(activePlanId,[{id:'s',date:'2026-12-25',mealId:'902'}],n)}"); clock(2026, 12, 27); draw(); assert not note(), note(); clock(2026, 12, 25); ev("()=>{savePlannedMeals(activePlanId,[],{})}"); draw()
    week = lambda: ev("recipePlanEntries(activePlanId).filter(e=>!e.linkedTo&&!e.servingParentId).map(e=>[e.day,e.meal.name])"); usual = week()
    plan_ahead(); assert p.locator('.event-menus .plan-visit b').all_inner_texts() == ['Camping']; p.locator('.event-menu-new').click(); p.wait_for_timeout(200); assert not dlg().get_by_text('Give each meal a day').count(); dlg().get_by_label('Save menu').click(); assert dlg().locator('.recipe-bulk-error').inner_text() == 'Give the menu a name.'
    dlg().get_by_label('Menu name').fill('camping'); dlg().get_by_label('Save menu').click(); assert 'already have a menu' in dlg().locator('.recipe-bulk-error').inner_text()
    dlg().get_by_label('Menu name').fill('Christmas'); dlg().get_by_label('Save menu').click(); assert dlg().locator('.recipe-bulk-error').inner_text() == 'Add a meal first.'
    assert not dlg().locator('.trip-recipes').is_visible(); add('chicken noodle'); add('rice porr'); add('Toast and tea', False); assert rows() == ['Day 1 Chicken noodle soup', 'Day 2 Rice porridge', 'Day 3 Toast and tea'], rows(); shot('new')
    dlg().get_by_label('Save menu').click(); p.wait_for_timeout(300); assert [m['name'] for m in menus()] == ['Camping', 'Sick days', 'Christmas']; p.go_back(); p.wait_for_timeout(300)
    use('2026-12-25', 1, False); assert ticks()[0] == 'Chicken noodle soup | Today' and p.locator('.event-menu-when').inner_text().startswith('Today, '), ticks(); p.locator('.event-menu-use').get_by_label('Use this menu').click(); p.wait_for_timeout(600)
    assert [x[1] for x in week() if x[0] in ('Friday', 'Saturday', 'Sunday')] == ['Chicken noodle soup', 'Rice porridge', 'Toast and tea'], week(); assert ev("rotationWeekOffset===0&&!mealsEventsOpen")
    undo(); assert week() == usual, (week(), usual); redo(); assert [x[1] for x in week() if x[0] == 'Friday'] == ['Chicken noodle soup']; ev("()=>{savePlannedMeals(activePlanId,[],{})}"); assert week() == usual, week()
    ask = lambda label: (use('2026-12-25', 1), shot('ask') if label == 'Keep Shrimp' else 0, p.locator('.event-menu-ask').get_by_text(label).click(), p.locator('.event-menu-ask').get_by_label('Use this choice').click(), p.wait_for_timeout(500))
    ev("()=>{savePlannedMeals(activePlanId,[{id:'t',date:'2026-12-25',mealId:'905'}],{})}")
    ask('Keep Shrimp'); assert planned()[0] == ['2026-12-25', 'Shrimp tacos'] and len(planned()) == 3, planned(); undo(); ask('Use Chicken'); assert planned()[0] == ['2026-12-25', 'Chicken noodle soup'], planned()

    # 5b. O61: the event first, then a menu in its window; nothing is saved before the check, one Undo takes it all back
    ev("()=>{savePlannedMeals(activePlanId,[],{})}"); before = ev("localStorage.getItem(PLANNED_MEALS_KEY)")
    def event(a, z, name):
        ev("([a,z])=>{openPlanAheadDialog(a,z)}", [a, z]); p.wait_for_timeout(300)
        if name: p.locator('.plan-ahead-dialog .plan-name-field').fill(name); p.wait_for_timeout(150)
    span = lambda: [' '.join(x.split()) for x in p.locator('.plan-ahead-dialog .plan-span .plan-span-row').all_inner_texts()]; line = lambda: p.locator('.plan-ahead-dialog .event-menu-line')
    event('2027-07-01', '2027-07-02', 'Camping again'); assert line().is_visible(); shot('event'); line().click(); p.wait_for_timeout(250); assert p.locator('.event-menu-choice .plan-visit b').all_inner_texts() == ['Camping', 'Christmas']; shot('event-choice')
    p.locator('.event-menu-choice .plan-visit').first.click(); p.wait_for_timeout(250); assert not p.locator('.event-menu-when').is_visible(); t = ticks(); assert t[0].endswith('Thu, Jul 1') and t[2].endswith('No day left') and t[3].endswith('No day left') and t[4] == 'Banana bread | For the trip', t; shot('event-ticks')
    p.locator('.event-menu-use').get_by_label('Use this menu').click(); p.wait_for_timeout(400); assert p.locator('.recipe-bulk-dialog').count() == 1 and span() == ['THU 1 ' + LONG, 'FRI 2 Campfire chili'], span(); assert p.locator('.plan-ahead-dialog .trip-cooks input').is_checked() and p.locator('.plan-ahead-dialog .inline-side-name').all_text_contents() == ['Banana bread'] and not line().is_visible(); shot('event-filled')
    assert ev("localStorage.getItem(PLANNED_MEALS_KEY)") == before; p.get_by_label('Save planned meals').click(); p.wait_for_timeout(500); assert [x[0] for x in planned()] == ['2027-07-01', '2027-07-02'] and ev("readPlannedMeals().menuLinks.some(l=>l.name==='Camping again'&&l.on==='2027-07-02')"), planned()
    undo(); assert not planned() and 'Camping again' not in ev("localStorage.getItem(PLANNED_MEALS_KEY)"); redo(); assert len(planned()) == 2; undo()
    event('2027-07-01', '2027-07-03', ''); line().click(); p.wait_for_timeout(200); p.locator('.event-menu-choice .plan-visit').nth(1).click(); p.wait_for_timeout(200); p.locator('.event-menu-use').get_by_label('Use this menu').click(); p.wait_for_timeout(300); assert p.locator('.plan-ahead-dialog .plan-name-field').input_value() == 'Christmas'
    p.locator('.plan-ahead-dialog').get_by_label('Cancel', exact=True).click(); p.wait_for_timeout(200); assert not planned()
    # from the tab of an event without meals, like one that came from Smorgas Chored
    ev("()=>{const n={};for(const d of ['2027-01-08','2027-01-09','2027-01-10'])n[d]='Cabin trip';savePlannedMeals(activePlanId,[],n,[],{name:'Cabin trip',kind:'trip',on:'2027-01-10'});mealsEventsOpen=true;renderList({readOnly:true})}"); p.wait_for_timeout(200); shot('tab')
    p.locator('.event-part .event-menu-line').click(); p.wait_for_timeout(200); p.locator('.event-menu-choice .plan-visit').first.click(); p.wait_for_timeout(200); p.locator('.event-menu-use').get_by_label('Use this menu').click(); p.wait_for_timeout(600)
    assert day()[:2] == ['FRI 8 ' + LONG, 'SAT 9 Campfire chili'] and not p.locator('.event-part .event-menu-line').count() and not p.locator('.recipe-bulk-dialog').count(), day(); shot('tab-used'); undo(); assert not planned(); ev("()=>{savePlannedMeals(activePlanId,[],{});mealsEventsOpen=false;renderList()}")

    # 6. S445: no Saved menus in Change meal or a day of Plan ahead, a filter beside the search there, with paused recipes too
    ev("()=>{for(const [id,x]of [[903,{}],[904,{rotation:false,recipeStatus:'up-next'}],[906,{cat:''}]])Object.assign(meals.find(m=>m.id===id),{labels:['sick'],...x});persist();renderList()}"); clock(2026, 12, 27); draw(); flt = lambda: p.locator('.groups-facet-dialog')
    def filter_in(box):
        box.get_by_label('Filter recipes').click(); p.wait_for_timeout(250); flt().get_by_text('sick', exact=True).click(); flt().get_by_label('Apply filter').click(); p.wait_for_timeout(250); assert 'Showing 3 recipes: sick.' in box.inner_text() and wide() <= 0
    def chooser():
        p.locator('.plan-meal-card[data-date="2026-12-27"] .meal-actions-toggle').click(); p.wait_for_timeout(400); p.locator('.plan-meal-card[data-date="2026-12-27"]').get_by_role('button', name='Change meal').first.click(); p.wait_for_timeout(400)
    pop = p.locator('.weekday-meal-picker'); names = lambda: [x.split('\n')[0] for x in pop.locator('.weekday-meal-choice').all_inner_texts()]
    chooser(); assert 'Saved menus' not in pop.inner_text(); shot('change'); filter_in(pop); shot('change-filtered'); assert names() == ['Banana bread', 'Chicken noodle soup', 'Rice porridge'] and 'Quick Pasta · Paused' in pop.inner_text() and 'Unassigned' in pop.inner_text(), names(); assert ev('groupsFacetsOn()') is False
    pop.locator('input[type=search]').fill('porr'); p.wait_for_timeout(150); assert names()[-1] == 'Rice porridge' and len(names()) == 3, names(); pop.locator('input[type=search]').fill(''); pop.get_by_label('Turn off filter').click(); p.wait_for_timeout(150); assert pop.locator('.master-category-card').count() > 1
    filter_in(pop); pop.get_by_text('Rice porridge').click(); pop.get_by_label('Save', exact=True).click(); p.wait_for_timeout(600); assert ['Sunday', 'Rice porridge'] in week(), week(); assert ev("meals.find(m=>m.id===904).rotation") is False
    undo(); chooser(); filter_in(pop); pop.get_by_text('Banana bread').click(); pop.get_by_label('Save', exact=True).click(); p.wait_for_timeout(600); print('   ungrouped:', [x for x in week() if x[0] == 'Sunday'], p.locator('[role=dialog]').all_inner_texts()[:2])
    ev("()=>{openPlanMealPicker(activePlanId,'2027-02-01',[],v=>{window.__v=v})}"); p.wait_for_timeout(200); one = p.locator('.plan-meal-picker'); assert 'Saved menus' not in one.inner_text() and one.locator('.master-category-card').count() > 3; filter_in(one); assert not one.locator('.master-category-card').count(); shot('pick-one'); one.get_by_text('Rice porridge').click(); one.get_by_label('Save', exact=True).click(); assert ev('window.__v.id') == 904

    # 7. a deleted recipe keeps its name; deleting a menu, Undo; backup and reload
    ev("()=>{meals.splice(meals.findIndex(m=>m.id===904),1);persist();renderList()}"); plan_ahead(); edit(1); assert 'Day 2 Rice porridge' in rows(); dlg().get_by_label('Delete menu').click(); p.wait_for_timeout(300); assert not p.locator('.event-menu-use').count()
    assert [m['name'] for m in menus()] == ['Camping', 'Sick days'] and p.locator('.event-menus .plan-visit').count() == 1; p.locator('.serving-undo-toast').get_by_text('Undo').click(); p.wait_for_timeout(300); assert len(menus()) == 3 and p.locator('.event-menus .plan-visit').count() == 2; p.go_back(); p.wait_for_timeout(300)
    ev("()=>{savePlannedMeals(activePlanId,[],{});const v=readPlannedMeals();delete v.names;storePlannedRecord(v)}"); assert len(menus()) == 3; back = ev('captureBackupStorage()'); ev('d=>validateBackupStorage(d)', back); assert 'Sick days' in back['mealRotationPlannedMealsV1']
    p.reload(); p.wait_for_timeout(900); assert len(menus()) == 3 and p.locator('#list .plan-meal-card').count(); draw()

    # 8. the week ends before the event is asked about: the meals of its days are kept as they were that week
    ev("()=>{const n={};n['2026-12-26']=n['2026-12-27']='Visit from Aunt May';savePlannedMeals(activePlanId,[],n,[],{name:'Visit from Aunt May',kind:'company',on:'2026-12-27'})}"); had = [x[1] for x in week() if x[0] in ('Saturday', 'Sunday')]
    clock(2026, 12, 28); ev("()=>{advanceMealPlanWeek();renderList()}"); p.wait_for_timeout(300); assert note() == ['Save the meals from Visit from Aunt May as a menu for next time?'], note()
    p.get_by_label('Save Visit from Aunt May as a menu').click(); p.wait_for_timeout(200); assert [i['name'] for i in menus()[-1]['items']] == had, (menus()[-1], had)

    # 8b. S439: a planned meal changed on its day, in a week that ended before menus kept their days: the menu has what the day showed, not the first plan
    def trip(cooks):
        ev("()=>{const v=readPlannedMeals();for(const k of ['menuDays','menuAsked','menus','names','kinds','cook'])delete v[k];v.plans={};storePlannedRecord(v)}")
        put([['2026-12-29', 902], ['2026-12-30', 0], ['2026-12-31', 903], ['2027-01-01', 'Pizza night']], 'Idaho', 'trip', cooks)
        draw(); card = p.locator('.plan-meal-card[data-date="2026-12-29"]', has_text='Campfire chili'); card.locator('.meal-actions-toggle').click(); p.wait_for_timeout(300); card.get_by_role('button', name='Change meal').first.click(); p.wait_for_timeout(300)
        p.locator('.weekday-meal-picker input[type=search]').fill('shrimp'); p.wait_for_timeout(200); p.locator('.weekday-meal-picker .weekday-meal-choice', has_text='Shrimp tacos').first.click(); p.locator('.weekday-meal-picker .meal-unified-actions button').first.click(); p.wait_for_timeout(300)
        for _ in range(2):
            if p.locator('[role=dialog]').count(): p.keyboard.press('Escape'); p.wait_for_timeout(150)
        assert [x[1] for x in week() if x[0] == 'Tuesday'] == ['Shrimp tacos'], week()
    draft = lambda: ev("()=>{const e=endedEvents().find(x=>x.name==='Idaho');return e&&eventMenuDraft(e).items.map(i=>[i.day,i.name])}")
    for cooks in (False, True):
        state = ev('captureState()'); rec = ev("localStorage.getItem(PLANNED_MEALS_KEY)"); back = ev("localStorage.getItem('mealRotationLastRotationBeforeV1')")
        trip(cooks); assert ['2026-12-29', 'Campfire chili'] in planned(), planned()
        clock(2027, 1, 4); ev("()=>{advanceMealPlanWeek();renderList()}"); p.wait_for_timeout(200)
        want = draft(); assert [1, 'Shrimp tacos'] in want and [4, 'Pizza night'] in want and [3, 'Chicken noodle soup'] in want and 'Campfire chili' not in str(want), want
        ev("()=>{const v=readPlannedMeals();delete v.menuDays;storePlannedRecord(v)}"); assert draft() == want, (draft(), want)  # as for a week that ended before v1193: read from the Rotate back copy
        clock(2027, 1, 11); ev("()=>{advanceMealPlanWeek();renderList()}"); assert draft() == want, (draft(), want)  # and kept when one more week ends
        ev("([s,r,b])=>{restoreState(JSON.parse(s));localStorage.setItem(PLANNED_MEALS_KEY,r);b===null?localStorage.removeItem('mealRotationLastRotationBeforeV1'):localStorage.setItem('mealRotationLastRotationBeforeV1',b);persist();renderList()}", [state, rec, back]); clock(2026, 12, 28)
    # a meal left unticked in Start next week wasn't cooked, so it isn't in the menu
    trip(True); clock(2027, 1, 4)
    ev("()=>{const plan=mealPlans[0],all=rotationSelectionEntries(plan).filter(e=>rotationSelectable(e,plan));advanceMealPlanWeek(new Set(all.filter(e=>e.day!=='Tuesday').map(e=>weekdaySlotKey(e.day,e.cat))));renderList()}"); got = draft(); assert 'Shrimp' not in str(got) and [3, 'Chicken noodle soup'] in got, got
    ev("()=>{const v=readPlannedMeals();delete v.menuDays;storePlannedRecord(v)}"); assert draft() == got, (draft(), got)
    ev("([s,r])=>{restoreState(JSON.parse(s));localStorage.setItem(PLANNED_MEALS_KEY,r);persist();renderList()}", [state, rec]); clock(2026, 12, 28)

    # 8c. S440: the filter of All recipes in Add a meal, also for paused and ungrouped recipes, and several at once
    ev("()=>{meals.push({...JSON.parse(JSON.stringify(meals.find(m=>m.id===902))),id:904,name:'Rice porridge'});for(const [id,x]of [[903,{}],[904,{rotation:false,recipeStatus:'up-next'}],[906,{cat:''}]])Object.assign(meals.find(m=>m.id===id),{labels:['sick'],...x});groupsFacets={presets:[],tags:[]};persist();renderList()}")
    D = p.locator('.serving-add-dialog'); found = lambda: D.locator('.serving-tick-row').all_inner_texts()
    plan_ahead(); p.locator('.event-menu-new').click(); p.wait_for_timeout(200); dlg().get_by_label('Menu name').fill('Sick week'); dlg().get_by_text('Add a meal', exact=True).click(); p.wait_for_timeout(200); shot('add-meal')
    D.get_by_label('Filter recipes').click(); p.wait_for_timeout(250); flt().get_by_text('sick', exact=True).click(); shot('add-filter'); flt().get_by_label('Apply filter').click(); p.wait_for_timeout(250)
    assert [' / '.join(t.split('\n')) for t in found()] == ['Banana bread / Unassigned', 'Chicken noodle soup / Slow Cooker / Soup', 'Rice porridge / Quick Pasta · Paused'], found(); assert ev('groupsFacetsOn()') is False
    for i in (1, 2): D.locator('.serving-tick-row input').nth(i).check()
    shot('add-filtered'); assert 'Showing 3 recipes: sick.' in D.inner_text(); D.locator('.serving-add-search').fill('chili'); p.wait_for_timeout(150); assert found() == [], found(); D.locator('.serving-add-search').fill('porr'); p.wait_for_timeout(150); assert len(found()) == 1
    D.locator('.serving-add-search').fill(''); D.get_by_label('Turn off filter').click(); p.wait_for_timeout(150); assert D.locator('.master-category-card').count() > 1 and not D.locator('.groups-facet-line').count()
    D.locator('.meal-unified-actions button').first.click(); p.wait_for_timeout(300); assert rows() == ['Day 1 Chicken noodle soup', 'Day 2 Rice porridge'], rows(); shot('added')
    dlg().get_by_text('Add a meal', exact=True).click(); p.wait_for_timeout(200); D.get_by_label('Filter recipes').click(); p.wait_for_timeout(200); flt().get_by_text('sick', exact=True).click(); flt().get_by_label('Close without filtering').click(); p.wait_for_timeout(200); assert not D.locator('.groups-facet-line').count()
    D.locator('.serving-add-search').fill('chili'); p.wait_for_timeout(150); D.locator('.serving-tick-row input').first.check(); D.locator('.serving-add-search').fill('shrimp'); p.wait_for_timeout(150); D.locator('.serving-tick-row input').first.check(); D.locator('.meal-unified-actions button').first.click(); p.wait_for_timeout(300)
    assert rows() == ['Day 1 Chicken noodle soup', 'Day 2 Rice porridge', 'Day 3 Campfire chili', 'Day 4 Shrimp tacos'], rows()
    dlg().get_by_label('Cancel', exact=True).last.click(); p.wait_for_timeout(200); p.get_by_label('Cancel', exact=True).last.click(); p.wait_for_timeout(200)

    # 9. Dinner and Lunch: a menu holds both and puts each back in its own meal, as one Undo step
    ev("()=>{const c=JSON.parse(JSON.stringify(mealPlans[0]));c.id='lunch';c.name='Lunch';mealPlans.push(c);showMealPlanTabs=true;renderList()}"); p.wait_for_timeout(200)
    plan_ahead(); p.locator('.event-menu-new').click(); p.wait_for_timeout(200); dlg().get_by_label('Menu name').fill('Cabin'); assert dlg().locator('.trip-recipes').is_visible()
    for meal, text in (('Dinner', 'campfire'), ('Lunch', 'shrimp')):
        add(text); p.locator('.event-menu-place').get_by_text(meal, exact=True).click(); p.locator('.event-menu-place').get_by_label('Save', exact=True).click(); p.wait_for_timeout(200)
    assert rows() == ['Day 1 Dinner Campfire chili', 'Lunch Shrimp tacos'], rows(); shot('two-meals')
    dlg().get_by_label('Add a recipe for the trip').click(); p.wait_for_timeout(200); pick('banana'); assert dlg().locator('.inline-side-name').all_text_contents() == ['Banana bread'] and not p.locator('.trip-day-choice').count()
    dlg().get_by_label('Save menu').click(); p.wait_for_timeout(300); p.go_back(); p.wait_for_timeout(300); n = [x['name'] for x in sorted((m for m in menus() if m['byDay']), key=lambda m: m['name'].lower())].index('Cabin'); use('2027-03-05', n)
    assert [x for x in planned() if x[0] == '2027-03-05'] == [['2027-03-05', 'Campfire chili']] and planned("'lunch'") == [['2027-03-05', 'Shrimp tacos']] and menus()[-1]['name'] == 'Cabin'
    undo(); assert not planned("'lunch'") and not [x for x in planned() if x[0] == '2027-03-05']; redo(); assert planned("'lunch'"); undo()
    # the same from an event's window: Lunch is put in its own meal with the check, as one Undo step
    event('2027-03-05', '2027-03-06', 'Cabin'); line().click(); p.wait_for_timeout(250); assert p.locator('.event-menu-choice .plan-visit b').first.inner_text() == 'Cabin'; p.locator('.event-menu-choice .plan-visit').first.click(); p.wait_for_timeout(250); shot('two-ticks'); assert (ticks() or [menus()])[0] == 'Campfire chili | Dinner · Fri, Mar 5', ticks(); p.locator('.event-menu-use').get_by_label('Use this menu').click(); p.wait_for_timeout(300); assert not planned("'lunch'")
    p.get_by_label('Save planned meals').click(); p.wait_for_timeout(500); assert planned("'lunch'") == [['2027-03-05', 'Shrimp tacos']] and ['2027-03-05', 'Campfire chili'] in planned(); undo(); assert not planned("'lunch'") and not [x for x in planned() if x[0] == '2027-03-05']
    # largest text on a narrow phone
    p.set_viewport_size({'width': 320, 'height': 640}); ev('()=>{document.body.dataset.mealTextSize="extra";document.body.style.setProperty("--meal-text-factor","1.3")}'); ev("()=>openEventMenu(eventMenus()[0])"); p.wait_for_timeout(300); assert wide() <= 0 and ev("()=>{const d=document.querySelector('.event-menu-dialog');return d.scrollWidth<=d.clientWidth+1}"); shot('narrow')
    assert not errors, errors; c.close(); print('PASS', name)


if __name__ == '__main__':
    s = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(ROOT))); threading.Thread(target=s.serve_forever, daemon=True).start()
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for n in ('index.html', 'meal-rotation-test.html'): run(b, f'http://127.0.0.1:{s.server_port}/', n)
