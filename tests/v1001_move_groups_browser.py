"""O45 (her go 2026-12-25): moving a meal group between Weekly and Other by dragging it or in Edit group, and the pencil on the open group.
Checks on both app files: drag to the waiting heading and to an exact spot, both ways, touch and mouse; this week's meal, its sides, scale and
grocery ticks stay; next week is empty; nights shared with another group; one Undo and Redo; the weekday window (check, X, Back); Escape and a drop
in its own section change nothing; Edit group buttons, nights, name errors; long names at 360px; no nights when appPlansMeals() is false.
Run: python3 tests/v1001_move_groups_browser.py [index.html|meal-rotation-test.html]  (360px shots in /tmp/v1001)"""
import sys, os, json; from pathlib import Path; sys.path.insert(0, str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
sb.fixture.HOOK += r'''window.v1001={run:code=>eval(code)};'''
OUT = Path(os.environ.get('V1001_OUT', '/tmp/v1001')); OUT.mkdir(parents=True, exist_ok=True)
LONG = 'Slow cooker and Instant Pot weeknight dinners for the whole family'
STATE = "JSON.stringify([cats,weekdayCategories,mealPlans.map(p=>[p.weekdayCategories,p.alternatingGroupsV1||{},p.occasionalMeals||{},p.occasionalSwapsV1||{}]),cats.map(groupUsesRotation),groceryOccurrenceChecks.checks,Object.entries(occurrenceScales.occurrences).map(([k,v])=>[k,v.multiplier]),masterGroupOrder])"
WEEK = "getDisplayedWeekdayMealsForPlan(mealPlans.find(p=>p.id===activePlanId)).filter(e=>!e.linkedTo).map(e=>e.day+':'+e.meal.name)"
NEXT = "previewNextWeekPlans()[0].entries.filter(e=>!e.linkedTo).map(e=>e.day+':'+e.meal.name)"


def run(b, name):
    c, p, errors, _ = sb.open_page(b, name)
    ev = lambda code: p.evaluate('c=>v1001.run(c)', code)
    cdp = p.context.new_cdp_session(p)
    wait = p.wait_for_timeout
    shot = lambda label: p.screenshot(path=str(OUT / (name.split('.')[0] + '-' + label + '.png')))
    dlg = lambda label: p.locator('[role=dialog][aria-label="%s"]' % label)
    card = lambda g: p.locator('.master-category-card[data-category="%s"]:not(.master-group-drag-ghost)' % g)
    toast = lambda: ' '.join(p.locator('.serving-undo-toast span').all_inner_texts())
    section = lambda g: ev("document.querySelector('#list .master-category-card[data-category=\"%s\"]').closest('.master-group-section').dataset.groupSection" % g)

    def grab(g):
        t = card(g).locator('.master-category-title'); t.evaluate("e=>e.scrollIntoView({block:'center'})"); wait(150)
        r = t.bounding_box(); x, y = r['x'] + 60, r['y'] + r['height'] / 2
        cdp.send('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': [{'x': x, 'y': y, 'id': 1}]}); wait(700); return x, y

    def to(x, y0, y1, n=8):
        for i in range(1, n + 1):
            cdp.send('Input.dispatchTouchEvent', {'type': 'touchMove', 'touchPoints': [{'x': x, 'y': y0 + (y1 - y0) * i / n, 'id': 1}]}); wait(30)
        wait(80)

    def up():
        cdp.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []}); wait(700)

    def drag_to_bar(g, label=None):
        x, y = grab(g); to(x, y, y + 12, 2); bar = p.locator('.group-drop-bar')
        if ev("getComputedStyle(document.querySelector('.group-drop-bar')).visibility") == 'hidden': bar = p.locator('.master-group-section-toggle.group-drop-here')  # the real heading is on screen
        else: assert section(g) == 'weekly' or bar.bounding_box()['y'] >= 66
        r = bar.bounding_box(); to(x, y + 12, r['y'] + r['height'] / 2); assert 'group-drop-over' in bar.get_attribute('class')
        if label: shot(label)
        up(); shot('after-drop')

    def undo(expect, what):
        p.locator('#undo').evaluate('b=>b.click()'); wait(400); assert ev(STATE) == expect, what

    ev("cats.push(%r,'Desserts','Drinks');persist();for(const g of [%r,'Desserts','Drinks','Sides'])if(cats.includes(g))saveMealGroupSettings(g,g,false,false)" % (LONG, LONG))
    ev("cats.push(...'Pasta,Soup,Grill,Tacos,Curry,Pizza,Salads,Stir-fry'.split(','));weekdayCategories.Thursday=['Potatoes'];saveWeekdayCategories();persist();openMasterCategories();setGroupPageSectionOpen('other',false);renderList()"); wait(400)
    print(name, ev('JSON.stringify(weekdayCategories)'), ev(WEEK))
    g = ev("Object.values(weekdayCategories).flat().find(c=>c!=='Potatoes'&&cats.includes(c))"); day = ev("Object.keys(weekdayCategories).find(d=>[].concat(weekdayCategories[d]).includes('%s'))" % g)
    # ---- something saved with this week's meal
    main = "getDisplayedWeekdayMealsForPlan(mealPlans[0]).find(e=>e.cat==='%s'&&e.day==='%s'&&!e.linkedTo)" % (g, day)
    ev("(()=>{const e=%s;applyRecipeScale({meal:e.meal,value:3,weekOnly:true,context:cookingContext(mealPlans[0].id,e.day,e.cat,e.meal,e.linkedTo)})})()" % main)
    ev("(()=>{const e=%s,plan=mealPlans[0];plan.servingSidesV1={...plan.servingSidesV1,[servingParentKey(plan,e)]:[...servingSides(plan,e,getDisplayedWeekdayMealsForPlan(plan)),{id:'x1',type:'simple',name:'Pickles',ingredients:[{id:'x2',text:'1 jar pickles'}],always:false}]};saveActiveMealPlan();persist()})()" % main)
    kept = "(()=>{const plan=mealPlans[0],all=getDisplayedWeekdayMealsForPlan(plan),e=all.find(e=>e.day==='%s'&&!e.linkedTo);return [e.meal.name,planEntryMultiplier(plan,e),servingSides(plan,e,all).map(s=>s.name||s.mealId)]})()" % day; kept0 = ev(kept); assert kept0[1] == 3 and 'Pickles' in kept0[2], kept0
    ev("(()=>{const e=%s;for(const s of getGroceryContributions(true))if(s.day==='%s'&&String(s.mealId)===String(e.meal.id))groceryOccurrenceChecks.checks[s.id]=true;saveGroceryOccurrenceChecks()})()" % (main, day))
    ticks = "getGroceryContributions(true).filter(s=>s.day==='%s').map(s=>[s.mealId,s.text,grocerySourceChecked(s)])" % day
    before, week0, next0, ticks0 = ev(STATE), ev(WEEK), ev(NEXT), ev(ticks); depth = ev('history.length')
    # ---- drag Weekly -> Other (closed): the heading waits at the bottom
    drag_to_bar(g, 'drag-to-other'); why = p.locator('[role=dialog]').all_inner_texts(); assert not why, why
    assert section(g) == 'other' and not ev("groupUsesRotation('%s')" % g), ('moved', errors)
    assert ev(WEEK) == week0, ("this week's meals stay", week0, ev(WEEK)); assert ev(ticks) == ticks0 and any(t[2] for t in ticks0), ('grocery ticks stay', ticks0, ev(ticks)); assert ev(kept) == kept0, ('scale and sides stay', kept0, ev(kept))
    lost = [d for d in ev("orderedDays().filter(d=>!getDayCategories(d).length)")]; assert day in lost
    assert not [x for x in ev(NEXT) if x.startswith(day + ':')], ('next week has no meal that day', ev(NEXT))
    assert ' no group from next week on.' in toast() and day in toast(), toast(); assert ev('history.length') == depth + 1, 'one Undo step'
    shot('moved-to-other'); after = ev(STATE)
    p.locator('.serving-undo-toast .toast-undo').evaluate('b=>b.click()'); wait(400); assert ev(STATE) == before and ev(NEXT) == next0, 'Undo gives everything back'
    p.locator('#redo').evaluate('b=>b.click()'); wait(400); assert ev(STATE) == after, 'Redo'
    # ---- the week rolls over: the kept meal does not come back
    ev("(()=>{const plan=mealPlans[0];restorePinnedClears(plan)})()"); assert not ev("(mealPlans[0].occasionalMeals||{})['%s']" % day)
    undo(before, 'Undo after Redo')
    # ---- Other -> Weekly: asks for nights; check saves both in one step, X keeps the move, Back too
    ev("setGroupPageSectionOpen('other',true);renderList()"); wait(300)
    drag_to_bar('Drinks', 'drag-to-weekly'); d = dlg('Choose Drinks’s weekdays'); assert d.is_visible(), 'weekday window'
    has = d.locator('.recurring-group-row', has_text=day); assert g in has.inner_text(), 'shows what the day has'; shot('nights')
    d.get_by_role('checkbox', name=day).check(); d.get_by_role('button', name='Save weekdays').click(); wait(600)
    assert section('Drinks') == 'weekly' and ev("planDayCategories(mealPlans[0],'%s')" % day) == [g, 'Drinks'], ev("planDayCategories(mealPlans[0],'%s')" % day)
    assert ev(WEEK) == week0 and 'Drinks moved to Weekly' in toast(), toast(); both = ev(STATE)
    assert ev('history.length') == depth + 1; undo(before, 'one Undo for the move and its nights')
    for how in ('X', 'Back'):
        drag_to_bar('Drinks'); (d.get_by_role('button', name='Cancel weekdays').click() if how == 'X' else p.evaluate('window.history.back()')); wait(700)
        assert d.count() == 0 and section('Drinks') == 'weekly' and not ev("[...groupNights('Drinks')].length"), how; assert 'index' in p.url or 'test' in p.url
        undo(before, how + ' then Undo')
    # ---- a shared night: this week's meal stays, the other group carries on
    p.locator('#redo').evaluate('b=>b.click()'); wait(300)
    ev("saveGroupNights('Drinks',new Set(['%s']))" % day); shared = ev(STATE)
    ev("setGroupPageSectionOpen('other',false);renderList()"); wait(200); drag_to_bar(g)
    assert ev(WEEK) == week0 and ev(kept) == kept0, ('shared night keeps the meal', ev(WEEK), ev(kept)); assert not [x for x in ev(NEXT) if x.split(':')[1] == kept0[0]]; assert ev("planDayCategories(mealPlans[0],'%s')" % day) == ['Drinks']
    assert (day not in toast()), toast(); undo(shared, 'shared night Undo')
    while ev(STATE) != before and ev('history.length') > depth: p.locator('#undo').evaluate('b=>b.click()'); wait(200)
    assert ev(STATE) == before
    # ---- exact spot in the open Other list
    ev("setGroupPageSectionOpen('other',true);renderList()"); wait(300)
    others = lambda: ev("[...document.querySelectorAll('[data-group-section=other] .master-category-card')].map(c=>c.dataset.category)")
    o = others(); x, y = grab(ev("weekdayAssignedGroups(cats).at(-1)")); held = ev("weekdayAssignedGroups(cats).at(-1)")
    target = o[1]; card(target).evaluate("e=>scrollTo(0,scrollY+e.getBoundingClientRect().top-330)"); wait(150); to(x, y, y + 40, 3)
    r = card(target).bounding_box(); to(x, y + 40, r['y'] + 6); wait(200); shot('drop-spot'); assert p.locator('.group-drop-slot').count() == 1, 'drop spot'; up()
    assert others() == [o[0], held] + o[1:], (others(), o); undo(before, 'spot Undo')
    # ---- nothing changes: dropped in its own section, Escape, touch cancelled
    ev("setGroupPageSectionOpen('other',false);renderList()"); wait(200)
    x, y = grab(g); to(x, y, y + 60); up(); assert ev(STATE) == before and section(g) == 'weekly' and p.locator('.group-drop-bar,.master-group-drag-ghost').count() == 0
    x, y = grab(g); to(x, y, y + 60); p.keyboard.press('Escape'); wait(200); up(); assert ev(STATE) == before and p.locator('.group-drop-bar').count() == 0
    x, y = grab(g); to(x, y, y + 300); cdp.send('Input.dispatchTouchEvent', {'type': 'touchCancel', 'touchPoints': []}); wait(300); assert ev(STATE) == before and p.locator('.group-drop-bar').count() == 0
    assert ev('history.length') == depth
    # ---- the real heading takes the drop when it is on screen
    p.evaluate('scrollTo(0,99999)'); wait(200); low = ev("[...document.querySelectorAll('[data-group-section=weekly] .master-category-card')].at(-1).dataset.category"); x, y = grab(low); to(x, y, y + 12, 2)
    h = p.locator('[data-group-section=other]>.master-group-section-toggle'); r = h.bounding_box(); assert 'group-drop-here' in h.get_attribute('class') and ev("getComputedStyle(document.querySelector('.group-drop-bar')).visibility") == 'hidden'
    to(x, y + 12, r['y'] + 20); shot('on-heading'); up(); assert section(low) == 'other' and toast().startswith(low + ' moved to Other meal groups'), toast(); undo(before, 'heading Undo'); p.evaluate('scrollTo(0,0)'); wait(200)
    # ---- mouse
    t = card(g).locator('.master-category-title'); r = t.bounding_box(); p.mouse.move(r['x'] + 50, r['y'] + 15); p.mouse.down(); wait(650); p.mouse.move(r['x'] + 50, r['y'] + 40, steps=3); wait(60)
    q = p.locator('.group-drop-bar').bounding_box(); p.mouse.move(r['x'] + 50, q['y'] + 20, steps=5); wait(80); p.mouse.up(); wait(600); assert section(g) == 'other'; undo(before, 'mouse Undo')
    # ---- pencil on the open group only
    assert p.locator('.group-card-edit').count() == 0; ev("masterExpandedCategories.add('%s');setGroupPageSectionOpen('weekly',true);renderList()" % g); wait(300)
    assert p.locator('.group-card-edit').count() == 1; p.evaluate('scrollTo(0,0)'); wait(200); shot('open-card'); p.locator('.group-card-edit').click(); wait(300); ed = dlg('Edit group'); assert ed.is_visible()
    W, O = ed.get_by_role('button', name='Weekly meal groups'), ed.get_by_role('button', name='Other meal groups'); assert W.get_attribute('aria-pressed') == 'true'
    nights = ed.locator('.group-place-nights'); assert day[:3] in nights.inner_text(); shot('edit-weekly')
    nights.click(); wait(400); w = dlg('Choose %s’s weekdays' % g); w.get_by_role('checkbox', name='Sunday').click(); w.get_by_role('button', name='Save weekdays').click(); wait(500)
    assert ed.is_visible() and ev(STATE) == before, 'nights wait for the check mark'; n1 = nights.inner_text()
    ed.get_by_role('button', name='Cancel group editing').click(); wait(400); assert ev(STATE) == before
    p.locator('.group-card-edit').click(); wait(300); nights.click(); wait(400); p.evaluate('window.history.back()'); wait(500); assert ed.is_visible() and w.count() == 0, 'Back closes only the weekday window'
    nights.click(); wait(400); w.get_by_role('checkbox', name='Sunday').click(); w.get_by_role('button', name='Save weekdays').click(); wait(500); ed.get_by_label('Group name').fill('Renamed'); ed.get_by_role('button', name='Save group changes').click(); wait(500)
    assert 'Renamed' in ev('cats') and ('Sunday' in ev("[...groupNights('Renamed')]")) != (g in json.loads(before)[1].get("Sunday", [])), ev("[...groupNights('Renamed')]"); assert ev('history.length') == depth + 1; undo(before, 'name and nights in one Undo')
    # ---- Edit group -> Other, with a name that is taken first
    ev("masterExpandedCategories.add('%s');renderList()" % g); wait(200); p.locator('.group-card-edit').click(); wait(300); O.click(); assert not nights.is_visible() and 'will have no group from next week on' in ed.locator('.group-place-note').inner_text(); shot('edit-other')
    ed.get_by_label('Group name').fill('Drinks'); ed.get_by_role('button', name='Save group changes').click(); wait(300); assert 'already exists' in ed.locator('.recipe-bulk-error').inner_text() and ev(STATE) == before
    ed.get_by_label('Group name').fill(g); ed.get_by_role('button', name='Save group changes').click(); wait(500); assert section(g) == 'other' and ev(WEEK) == week0 and ev('history.length') == depth + 1 and 'moved' in toast(), toast()
    undo(before, 'Edit group Undo')
    # ---- a meal typed by name, a pinned meal and an emptied night
    ev("saveOneTimeMeal('%s','%s','Leftover pizza',[{text:'1 pizza'}])" % (day, g)); wait(200); s1, w1 = ev(STATE), ev(WEEK); assert day + ':Leftover pizza' in w1, w1
    ev("asOneUndoStep(()=>{takeGroupOffNights('%s');saveMealGroupSettings('%s','%s',false)})" % (g, g, g)); assert ev(WEEK) == w1, (w1, ev(WEEK)); undo(s1, 'typed meal Undo'); assert ev(WEEK) == w1; p.locator('#undo').evaluate('b=>b.click()'); wait(400); assert ev(WEEK) == week0; before = ev(STATE)
    # ---- two meal tabs: every tab lets go of the group, and the page does not change
    ev("(()=>{const a=mealPlans[0];mealPlans.push({...JSON.parse(JSON.stringify(a)),id:'lunch',name:'Lunch',weekdayCategories:{Friday:['%s']},weekdayMealOverrides:{},cycleSlotChoices:{},cycleRetainedSlots:{},alternatingGroupsV1:{},weekSchedule:undefined,servingSidesV1:{}});showMealPlanTabs=true;openMasterCategories();setGroupPageSectionOpen('other',false);renderList()})()" % g); wait(300)
    s2, home = ev(STATE), ev('activePlanId'); lunch = "getDisplayedWeekdayMealsForPlan(mealPlans[1]).filter(e=>!e.linkedTo).map(e=>e.day+e.meal.name)"; l0 = ev(lunch); assert len(l0) == 1, l0
    drag_to_bar(g); assert section(g) == 'other' and ev('activePlanId') == home and ev('showTop') is False and ev(lunch) == l0 and ev(WEEK) == week0, (l0, ev(lunch))
    assert 'Tuesday and Friday have no group' in toast(), toast(); undo(s2, 'two tabs Undo'); ev("mealPlans.pop();showMealPlanTabs=false;renderList()"); wait(200)
    # ---- long name, and pick-my-own (no nights)
    ev("setGroupPageSectionOpen('other',true);masterExpandedCategories.clear();masterExpandedCategories.add(%r);renderList()" % LONG); wait(300); card(LONG).evaluate("e=>scrollTo(0,scrollY+e.getBoundingClientRect().top-250)"); wait(200); shot('long-open')
    assert ev('document.documentElement.scrollWidth') <= 360
    ev("masterExpandedCategories.clear();renderList();saveGroupNights('Vegetables',new Set(['%s','Saturday']));setAppPlansMeals(false);openMasterCategories();renderList()" % day); wait(300); own = ev(STATE)
    drag_to_bar('Drinks'); assert p.locator('[role=dialog]').count() == 0 and section('Drinks') == 'weekly' and 'moved to Weekly' in toast(), toast(); undo(own, 'pick-my-own Undo')
    ev("masterExpandedCategories.add('%s');renderList()" % g); wait(200); p.locator('.group-card-edit').click(); wait(300); assert not nights.is_visible() and W.is_visible(); O.click(); assert not ed.locator('.group-place-note').is_visible(); shot('edit-own')
    ed.get_by_role('button', name='Save group changes').click(); wait(500); assert section(g) == 'other' and toast().startswith(g + ' moved to Other meal groups')
    ev("setAppPlansMeals(true);renderList()"); wait(200); assert ev("planDayCategories(mealPlans[0],'%s')" % day) == ['Vegetables'] and ev("planDayCategories(mealPlans[0],'Saturday')") == ['Vegetables'], ev("mealPlans[0].weekdayCategories")
    assert not errors, errors; c.close(); print('PASS', name)


if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for n in (sys.argv[1:] or ['index.html', 'meal-rotation-test.html']): run(b, n)
        b.close()
