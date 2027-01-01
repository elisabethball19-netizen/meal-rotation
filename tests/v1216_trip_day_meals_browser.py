"""S455 (Elisabeth 2027-01-01 9:15 and 11:33 AM Pacific): breakfasts and lunches of a trip, days that fold, one meal on several days, Shopping List card, saved menus. S459 (12:08 PM): no Snacks; one Other meals card under the days of every event, and saved snacks move into it. Both app files at 360px.
Run: python3 tests/v1216_trip_day_meals_browser.py (shots in /tmp/v1216)"""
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
OUT = Path('/tmp/v1216'); OUT.mkdir(exist_ok=True)
LONG = 'Overnight oats with berries and a name that is long enough to wrap'


def run(b, base, name):
    test = name != 'index.html'; errors = []
    c = b.new_context(viewport={'width': 360, 'height': 740}, device_scale_factor=2, is_mobile=True, has_touch=True, service_workers='block', timezone_id='America/Boise')
    p = c.new_page(); p.set_default_timeout(4000); p.on('pageerror', lambda e: errors.append(str(e)))
    p.clock.install(time=datetime(2026, 12, 23, 19, tzinfo=timezone.utc))  # Wednesday; the week starts Mon Dec 21
    c.add_init_script("""for(const k of ["","mealRotationTestSandboxV1:"])localStorage.setItem(k+"mealRotationBackupNudgeV1",'{"first":"2026-12-22","asked":"2027-12-31"}')""")
    if test: c.add_init_script("for(const [k,v] of Object.entries(%s))if(localStorage.getItem('mealRotationTestSandboxV1:'+k)===null)localStorage.setItem('mealRotationTestSandboxV1:'+k,v)" % json.dumps(run.sample))
    p.goto(base + name); p.wait_for_timeout(900)
    ev = (lambda code, arg=None: p.evaluate('([s,a])=>inApp(s,a)', [code, arg])) if test else p.evaluate
    if not test: ev('quickStartSampleWeek()'); p.wait_for_timeout(1200); run.sample = ev('captureBackupStorage()')
    no = p.get_by_text('Not now', exact=True)
    if no.count(): no.first.click()
    ev("n=>{const b=JSON.parse(JSON.stringify(meals[0]));cats.push('Breakfasts');for(const [id,name,cat,ingredients]of [[901,'Campfire chili',b.cat,['2 cans beans']],[910,n,'Breakfasts',['1 cup oats','2 cups milk']],[911,'Scrambled eggs','Breakfasts',['4 eggs']]])meals.push({...b,id,name,cat,ingredients,lastCooked:null});persist();renderList()}", LONG)
    menu = lambda w=0: ev("w=>(w?previewMealPlanAdvance(null,null,activePlanId).entries:getDisplayedWeekdayMealsForPlan(mealPlans.find(p=>p.id===activePlanId))).filter(e=>!e.linkedTo).map(e=>e.day.slice(0,3)+' '+e.meal.name)", w)
    data = lambda: ev("()=>allDayMeals(activePlanId).map(r=>[r.date.slice(5),r.part,plannedMealName(r)]).sort((a,b)=>a.join().localeCompare(b.join()))")
    other = lambda: ev("()=>allTripRecipes(activePlanId).map(r=>r.trip+': '+plannedMealName(r))")
    def more(text, root='.plan-ahead-dialog'):
        p.locator(root + ' .trip-recipe-add').first.click(); d = p.get_by_role('dialog', name='Add other meals'); d.locator('input[type=search]').fill(text); d.get_by_text('as just a name').click(); d.get_by_label('Add recipe', exact=True).click(); p.wait_for_timeout(450)
    rec = lambda k: ev("k=>readPlannedMeals()[k]?.[String(activePlanId)]??null", k)
    shot = lambda n: (p.wait_for_timeout(250), p.screenshot(path=str(OUT / f'{name.split(".")[0]}-{n}.png')))
    pop = p.locator('.plan-meal-picker'); blocks = p.locator('.plan-span .event-day-block'); lines = p.locator('.day-part-line'); tick = lambda k: p.locator(f'.event-part-ticks input[value={k}]')
    summary = lambda root='.plan-span': p.locator(root + ' .event-day-sum').all_inner_texts()
    undo = lambda: (ev("()=>document.getElementById('undo').click()"), p.wait_for_timeout(300)); redo = lambda: (ev("()=>document.getElementById('redo').click()"), p.wait_for_timeout(300))
    save = lambda: (p.get_by_label('Save planned meals').click(), p.wait_for_timeout(450)); use = lambda: (pop.get_by_label('Save', exact=True).click(), p.wait_for_timeout(450))
    edit = lambda a='2026-12-30', z='2027-01-02': (ev("([a,z])=>openPlanAheadDialog(a,z,true)", [a, z]), p.wait_for_timeout(300))
    def typed(text, days=()):
        pop.locator('input[type=search]').fill(text); pop.locator('.weekday-add-row').click()
        for i in days: pop.locator('.day-part-circles button').nth(i).click()
    tab = lambda: (ev("()=>{mealsEventsOpen=true;renderList({readOnly:true});scrollTo(0,0)}"), p.wait_for_timeout(300))
    m0, m1 = menu(), menu(1)

    # a new trip: nothing but Dinner is ticked and the days look as before; ticking gives folded days, the first one open
    ev("()=>openPlanAheadDialog('2026-12-30','2027-01-02',false,true)"); p.wait_for_timeout(250); assert not p.locator('.event-part-ticks').is_visible()
    p.get_by_label('Name for these days (optional)').fill('Barnes Campout'); p.locator('.event-kind-choice input[value=trip]').check(); p.wait_for_timeout(150)
    assert p.locator('.event-part-ticks label').all_inner_texts() == ['Breakfast', 'Lunch', 'Dinner'] and tick('dinner').is_checked() and not tick('lunch').is_checked() and not blocks.count(); shot('1')
    tick('breakfast').click(); assert blocks.count() == 4 and lines.count() == 2; tick('dinner').click(); tick('breakfast').click(); assert tick('breakfast').is_checked()  # never none
    for k in ('dinner', 'lunch'): tick(k).click()
    assert [x.split('\n')[0] for x in lines.all_inner_texts()] == ['Breakfast', 'Lunch', 'Dinner'] and summary() == ['Wednesday'] + ['Nothing planned yet'] * 3; shot('2')

    # breakfast for two days out of the Breakfasts group; X and Back change nothing
    lines.nth(0).locator('.iconbtn').click(); p.wait_for_timeout(300); assert pop.locator('h3').inner_text() == 'Choose breakfast' and pop.locator('.master-category-title').first.get_attribute('aria-expanded') == 'true'
    assert pop.locator('.day-part-circles button[aria-pressed=true]').count() == 1 and pop.get_by_text('Suggest meal').is_visible() and not pop.get_by_text('Swap day').count()
    pop.locator('[data-meal-id="910"]').click(); p.go_back(); p.wait_for_timeout(450); assert not pop.count() and blocks.count() == 4 and not lines.nth(0).locator('small').count()
    lines.nth(0).locator('.iconbtn').click(); p.wait_for_timeout(300); pop.locator('.day-part-circles button').nth(0).click(); assert pop.get_by_label('Save', exact=True).is_disabled(); pop.locator('.day-part-circles button').nth(0).click(); pop.locator('.day-part-circles button').nth(2).click(); pop.locator('[data-meal-id="910"]').click(); shot('3'); use()
    assert summary() == ['Wednesday', 'Nothing planned yet', LONG, 'Nothing planned yet']
    # Suggest meal gives something out of that group, on the chosen days
    blocks.nth(1).locator('.event-day-sum').click(); lines.nth(3).locator('.iconbtn').click(); p.wait_for_timeout(300); pop.get_by_text('Suggest meal').click(); p.wait_for_timeout(300); assert p.locator('.suggest-meal-name').inner_text() == 'Scrambled eggs'; p.get_by_label('Use this meal').click(); p.wait_for_timeout(700); assert 'Scrambled eggs' in lines.nth(3).inner_text()
    # replacing one on another day says so
    lines.nth(0).locator('.iconbtn').click(); p.get_by_label('Change breakfast for Wed, Dec 30').click(); p.wait_for_timeout(300); assert pop.locator('[data-meal-id="910"]').get_attribute('aria-pressed') == 'true'; pop.locator('.day-part-circles button').nth(1).click(); assert pop.locator('.day-part-days [role=status]').inner_text() == 'Replaces Scrambled eggs on Thu'; pop.get_by_label('Cancel', exact=True).click(); p.wait_for_timeout(450); assert 'Scrambled eggs' in lines.nth(3).inner_text()
    # Other meals, right under the last day and above Suggest: no day asked, a typed name and a long one
    assert p.evaluate("()=>{const e=s=>[...document.querySelectorAll('.plan-ahead-form>*')].findIndex(x=>x.matches(s)||x.querySelector(':scope>'+s));return [e('.trip-recipes')-e('.plan-span'),e('.plan-suggest:not(.event-menu-line)')-e('.trip-recipes')]}") == [1, 1]
    box = p.locator('.plan-ahead-dialog .trip-recipes'); assert box.locator('strong').inner_text() == 'Other meals'; more('Trail mix'); more('Granola bars, apples'); assert box.locator('.inline-side-name').all_inner_texts() == ['Trail mix', 'Granola bars, apples']; shot('4')
    # dinner through the same lines
    lines.nth(2).locator('.iconbtn').click(); p.wait_for_timeout(300); assert pop.locator('h3').inner_text().startswith("Choose Wednesday's meal") and not pop.locator('.day-part-circles').count(); pop.locator('input[type=search]').fill('chili'); pop.locator('[data-meal-id="901"]').click(); use()
    # rename, remove
    p.get_by_label('Actions for Granola bars, apples').click(); box.get_by_label('Rename', exact=True).or_(box.get_by_text('Rename')).first.click(); p.get_by_role('dialog', name='Rename').locator('input').fill('Granola bars'); p.get_by_role('dialog', name='Rename').get_by_label('Save name').click(); p.wait_for_timeout(450); assert 'Granola bars' in box.inner_text() and 'apples' not in box.inner_text()
    more('Chips'); p.get_by_label('Actions for Chips').click(); p.get_by_label('Remove Chips').click(); assert 'Chips' not in box.inner_text()
    # folding
    for i in (0, 1): blocks.nth(i).locator('.right-chevron').first.click()
    assert summary() == [LONG + ' · Campfire chili', 'Scrambled eggs', LONG, 'Nothing planned yet'] and not lines.count(), summary(); shot('5')
    assert p.evaluate("document.querySelector('.plan-ahead-dialog').scrollWidth<=document.querySelector('.plan-ahead-dialog').clientWidth+1") if p.locator('.plan-ahead-dialog').count() else True
    # without a name they can't be kept
    p.get_by_label('Name for these days (optional)').fill(''); p.get_by_label('Save planned meals').click(); assert 'Give these days a name' in p.locator('.recipe-bulk-error').first.inner_text(); p.get_by_label('Name for these days (optional)').fill('Barnes Campout')
    assert data() == []; save()
    want = [['01-01', 'breakfast', LONG], ['12-30', 'breakfast', LONG], ['12-31', 'breakfast', 'Scrambled eggs']]; snacks = ['Barnes Campout: Trail mix', 'Barnes Campout: Granola bars']; assert other() == snacks
    assert sorted(data()) == want and rec('parts') == {'Barnes Campout@2027-01-02': ['breakfast', 'lunch', 'dinner']}, (data(), rec('parts'))
    assert menu() == m0 and [x for x in menu(1) if x[:3] in ('Wed', 'Thu', 'Fri', 'Sat')] == ['Wed Campfire chili'], menu(1)  # the week only knows its dinners
    undo(); assert data() == [] and other() == [] and rec('parts') is None and menu(1) == m1; redo(); assert sorted(data()) == want and other() == snacks

    # the trip's tab: folded; opened, its lines work and save at once
    tab(); assert summary('#list')[:2] == [LONG + ' · Campfire chili', 'Scrambled eggs'] and not lines.count(); shot('6')
    p.locator('#list .event-day-sum').nth(3).click(); p.wait_for_timeout(300); assert lines.count() == 3; lines.nth(1).locator('.iconbtn').click(); p.wait_for_timeout(300); typed('Sandwiches', (1,)); use(); assert ['12-31', 'lunch', 'Sandwiches'] in data() and ['01-02', 'lunch', 'Sandwiches'] in data() and 'Sandwiches' in lines.nth(1).inner_text()
    undo(); assert sorted(data()) == want; shot('7')
    p.locator('#list .event-day-sum').nth(0).click(); p.wait_for_timeout(300); lines.nth(0).locator('.day-part-name').click(); p.wait_for_timeout(400); assert p.locator('#recipeViewer').is_visible(); p.go_back(); p.wait_for_timeout(500)
    lines.nth(0).locator('.iconbtn').click(); p.get_by_label('Change breakfast for Wed, Dec 30').click(); p.wait_for_timeout(300); pop.locator('.day-part-circles button').nth(0).click(); pop.locator('.day-part-circles button').nth(3).click(); use()  # off Wednesday, on Saturday
    assert [x[0] for x in data() if x[2] == LONG] == ['01-01', '01-02']; undo()
    # the same card on the tab: adds at once, a day for its dinner, and off again
    card = p.locator('#list .event-trip-recipes'); more('Juice', '#list'); assert other() == snacks + ['Barnes Campout: Juice']; p.get_by_label('Actions for Juice').click(); p.wait_for_timeout(300); card.get_by_text('Reschedule').click(); p.locator('.trip-day-choice input').nth(2).check(); p.locator('.trip-day-choice').get_by_label('Save', exact=True).click(); p.wait_for_timeout(450); assert other() == snacks and 'Thu Juice' in menu(1), menu(1); undo()
    p.get_by_label('Actions for Juice').click() if not p.get_by_label('Remove Juice').count() else None
    p.get_by_label('Remove Juice').click(); p.wait_for_timeout(300); assert other() == snacks; shot('7b')
    assert p.evaluate('document.documentElement.scrollWidth') <= 360

    # Shopping List: asked once, one breakfast on two days bought for two, typed food as an item
    lists = ev("()=>tripRecipeNotices().map(n=>n.items.map(i=>[plannedMealName(i),i.times||1]))"); assert lists == [] or sorted(map(tuple, lists[0])) == sorted([(LONG, 2), ('Trail mix', 1), ('Granola bars', 1), ('Scrambled eggs', 1)]), lists
    ev("()=>{const n=tripRecipeNotices()[0];document.body.append(Object.assign(tripRecipeNoticeCard(n),{id:'noticeTry'}))}"); assert p.locator('#noticeTry .spice-mix-tip-text').inner_text() == 'Add food for ' + ', '.join(x[0] for x in lists[0][:-1]) + ' and ' + lists[0][-1][0] + ' (Barnes Campout) to your shopping list?'; ev("()=>document.getElementById('noticeTry').remove()")
    before = ev('manualGroceryItems().length'); ev("()=>answerTripRecipes(tripRecipeNotices()[0],'added')"); got = ev("n=>manualGroceryItems().slice(n).map(i=>i.text)", before); assert sorted(got) == sorted(['2 cups oats', '4 cups milk', 'Trail mix', 'Granola bars', '4 eggs']), got; assert ev('tripRecipeNotices().length') == 0
    undo(); assert ev('manualGroceryItems().length') == before and ev('tripRecipeNotices().length') == 1

    # another name and one day longer: they stay; other dates: they move along; a day less: its meals go; all with one Undo
    edit(); assert tick('lunch').is_checked() and len(summary()) == 4; p.get_by_label('Name for these days (optional)').fill('Barnes Camp'); p.get_by_label('Meal date').fill('Dec 30 to Jan 3'); p.get_by_label('Meal date').press('Tab'); save(); assert sorted(data()) == want and other() == ['Barnes Camp: Trail mix', 'Barnes Camp: Granola bars'] and rec('parts') == {'Barnes Camp@2027-01-03': ['breakfast', 'lunch', 'dinner']}, rec('parts'); undo(); assert rec('parts') == {'Barnes Campout@2027-01-02': ['breakfast', 'lunch', 'dinner']}
    edit(); p.get_by_label('Meal date').fill('Jan 11 to Jan 14'); p.get_by_label('Meal date').press('Tab'); save(); assert sorted({x[0] for x in data()}) == ['01-11', '01-12', '01-13'] and len(data()) == 3 and other() == snacks; undo(); assert sorted(data()) == want
    edit(); p.get_by_label('Meal date').fill('Dec 30 to Dec 31'); p.get_by_label('Meal date').press('Tab'); save(); assert sorted({x[0] for x in data()}) == ['12-30', '12-31']; undo(); assert sorted(data()) == want
    # unticked: empty lines go, planned ones stay; the switch off keeps them
    edit(); tick('lunch').click(); blocks.nth(3).locator('.right-chevron').first.click(); assert p.locator('.plan-span .day-part-line').all_inner_texts() == ['Breakfast', 'Dinner']; save(); assert sorted(data()) == want and rec('parts') == {'Barnes Campout@2027-01-02': ['breakfast', 'dinner']}; undo()
    edit(); p.locator('.trip-cooks input').evaluate('e=>e.click()'); p.wait_for_timeout(150); assert not p.locator('.event-part-ticks').is_visible() and len(summary()) == 3; p.get_by_label('Cancel', exact=True).last.click(); p.wait_for_timeout(400)
    cook0 = rec('cook')
    # company has them too; its blank dinners keep the usual meals
    edit(); p.locator('.event-kind-choice input[value=company]').check(); p.wait_for_timeout(150); assert box.is_visible() and box.locator('.inline-side-row').count() == 2 and tick('breakfast').is_checked() and p.locator('.plan-span-hint').inner_text() == 'A blank dinner keeps its usual meal.'; save(); assert sorted(data()) == want and other() == snacks and len(menu(1)) == 7 and ev('tripRecipeNotices().length') == 1; tab(); more('Cheese and crackers', '#list'); assert len(other()) == 3 and rec('cook') == cook0, rec('cook'); undo(); undo(); assert len(menu(1)) == len([x for x in m1 if x[:3] not in ('Wed', 'Thu', 'Fri', 'Sat')]) + 1

    # a saved menu keeps them, by day, and puts them on the next trip
    ev("()=>{const g=planNameGroups(planNamesFor(activePlanId)).find(g=>g.name),draft=eventMenuDraft({...g,home:activePlanId});draft.name='Camping';changeEventMenus(v=>putEventMenu(v,draft))}")
    m = ev("()=>eventMenus()[0]"); assert sorted([x['day'], x['part'], x['name']] for x in m['extra']) == sorted([[1, 'breakfast', LONG], [2, 'breakfast', 'Scrambled eggs'], [3, 'breakfast', LONG]]) and [x['name'] for x in m['trip']] == ['Trail mix', 'Granola bars'], m
    ev("()=>openEventMenu(eventMenus()[0])"); p.wait_for_timeout(250); assert p.locator('.event-menu-rows .plan-span-name small').all_inner_texts()[:3] == ['Breakfast', 'Dinner', 'Breakfast'] and p.locator('.event-menu-dialog .trip-recipes .inline-side-row').count() == 2; shot('8')
    row = p.locator('.event-menu-rows .plan-ahead-item', has_text='Scrambled eggs'); row.locator('.plan-ahead-chevron').click(); p.get_by_label('Move Scrambled eggs').click(); p.wait_for_timeout(250); p.locator('.event-menu-place input[type=radio]').nth(2).check(); p.locator('.event-menu-place').get_by_label('Save', exact=True).click(); p.wait_for_timeout(450); p.get_by_label('Save menu').click(); p.wait_for_timeout(450)
    assert [x['day'] for x in ev("()=>eventMenus()[0]")['extra'] if x['name'] == 'Scrambled eggs'] == [3]; undo()
    ev("()=>openUseMenu(eventMenus()[0],{use:useEventMenu,from:'2027-01-20',to:'2027-01-22'})"); p.wait_for_timeout(300); shot('9'); p.locator('.event-menu-ticks label', has_text='Granola').locator('input').click(); p.get_by_label('Use this menu').click(); p.wait_for_timeout(700)
    new = [x for x in data() if x[0] > '01-15' and x[0] < '02']; assert len(new) == 3 and other()[-1] == 'Camping: Trail mix' and len(other()) == 3 and ['01-21', 'breakfast', 'Scrambled eggs'] in new and not any('Granola' in x[2] for x in new) and rec('parts').get('Camping@2027-01-22') == ['breakfast', 'dinner'], (new, rec('parts')); undo(); assert sorted(data()) == want
    # updating a menu: only what changed; the same meals give nothing
    assert ev("()=>{const g=planNameGroups(planNamesFor(activePlanId)).find(g=>g.name),d=eventMenuDraft({...g,home:activePlanId}),m=eventMenus()[0];if(menuUpdatedFrom(m,d))return 'same';d.extra[0].name='Pancakes';delete d.extra[0].mealId;const u=menuUpdatedFrom(m,d);return u.extra.length+u.extra.filter(x=>x.name==='Pancakes').length}") == 4

    # backup and reload keep them; deleting the trip takes them, Undo brings them back
    p.reload(); p.wait_for_timeout(900); assert sorted(data()) == want and other() == snacks
    edit(); p.locator('.plan-event-delete').click(); p.wait_for_timeout(450); assert data() == [] and other() == [] and rec('parts') is None and p.locator('.serving-undo-toast').inner_text().count('with its 6 planned meals') == 1, p.locator('.serving-undo-toast').inner_text(); undo(); assert sorted(data()) == want and other() == snacks
    # Smorgas Chored moves the trip two days: they go along (writeDayMeals with shift)
    assert ev("()=>{const v=readPlannedMeals(),k=String(activePlanId),was={name:'Barnes Campout',from:'2026-12-30',to:'2027-01-02'},keep=localStorage.getItem(PLANNED_MEALS_KEY);v.names[k]={};for(let i=0;i<4;i++)v.names[k][shiftPlanDate('2027-01-01',i)]='Barnes Campout';storePlannedRecord(v);writeEventKind(activePlanId,'Barnes Campout',null,null,{on:'2027-01-04',was,recipes:[],shift:2});const out=[allDayMeals(activePlanId).map(r=>r.date).sort()[0],allDayMeals(activePlanId).length,Object.keys(readPlannedMeals().parts[k])[0]];restorePlannedRecord(keep);return out}".replace('localStorage', 'testStorage' if test else 'localStorage')) == ['2027-01-01', 3, 'Barnes Campout@2027-01-04']
    # a trip that is running: today's card is open, the day in this week says what This week has
    p.clock.set_fixed_time(datetime(2026, 12, 31, 19, tzinfo=timezone.utc)); p.reload(); p.wait_for_timeout(1200)
    if p.get_by_text('Not now', exact=True).count(): p.get_by_text('Not now', exact=True).first.click()
    tab(); assert summary('#list')[0] == 'Thursday' and 'Scrambled eggs' in lines.nth(0).inner_text() and len(data()) == 3, summary('#list'); shot('10')
    edit('2026-12-31'); save(); assert len(data()) == 3  # a past day's stay for the saved menu

    # a Lunch meal of its own in the title: no Lunch tick, and a word why
    ev("()=>{const a=mealPlans[0];mealPlans.push({...JSON.parse(JSON.stringify(a)),id:'lunchplan',name:'Lunch'});showMealPlanTabs=true;renderList()}"); edit('2026-12-31'); assert p.locator('.event-part-ticks label').all_inner_texts() == ['Breakfast', 'Dinner'] and p.locator('.event-part-ticks p').inner_text() == 'Lunch has its own list: choose it in the title on Meals.'; shot('11')
    # snacks saved by v1216 to v1218 become Other meals, each once; also in a saved menu, and only-snacks ticks fall back to dinner. Reading twice gives the same.
    got = ev('''()=>{const v={version:1,plans:{},parts:{a:{'Camp@2027-02-03':['snacks']}},recipes:{a:[{id:'r1',trip:'Camp',on:'2027-02-03',name:'trail mix'}]},dayMeals:{a:[{id:'s2',trip:'Camp',on:'2027-02-03',date:'2027-02-02',part:'snacks',name:'Trail mix',ingredients:['nuts']},{id:'s3',trip:'Camp',on:'2027-02-03',date:'2027-02-02',part:'snacks',mealId:'910',shop:'added'},{id:'s1',trip:'Camp',on:'2027-02-03',date:'2027-02-01',part:'snacks',mealId:'910',shop:'added'},{id:'b',trip:'Camp',on:'2027-02-03',date:'2027-02-01',part:'breakfast',name:'Eggs'}],b:[{id:'s4',trip:'Visit',on:'2027-02-09',date:'2027-02-09',part:'snacks',name:'Nuts'}]},menus:[{id:'m',name:'Camp',byDay:true,days:2,items:[],extra:[{id:'x',day:1,part:'snacks',name:'Nuts'},{id:'y',day:2,part:'snacks',name:'Nuts'},{id:'z',day:2,part:'lunch',name:'Wraps'}]}]};const one=JSON.stringify(snacksToOtherMeals(v));return [JSON.parse(one),one===JSON.stringify(snacksToOtherMeals(JSON.parse(one)))]}''')
    v, twice = got; assert twice and v['recipes'] == {'a': [{'id': 'r1', 'trip': 'Camp', 'on': '2027-02-03', 'name': 'trail mix', 'ingredients': ['nuts']}, {'id': 's1', 'trip': 'Camp', 'on': '2027-02-03', 'mealId': '910', 'shop': 'added'}], 'b': [{'id': 's4', 'trip': 'Visit', 'on': '2027-02-09', 'name': 'Nuts'}]} and [r['id'] for r in v['dayMeals']['a']] == ['b'] and 'b' not in v['dayMeals'], v
    assert v['menus'][0]['trip'] == [{'id': 'x', 'name': 'Nuts'}] and [x['id'] for x in v['menus'][0]['extra']] == ['z'], v['menus']
    assert not errors, errors; c.close(); print('PASS', name)


if __name__ == '__main__':
    s = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(ROOT))); threading.Thread(target=s.serve_forever, daemon=True).start()
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for f in ('index.html', 'meal-rotation-test.html'): run(b, f'http://127.0.0.1:{s.server_port}/', f)
        b.close()
    s.shutdown()
