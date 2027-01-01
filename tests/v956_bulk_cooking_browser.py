"""v956 (O33): bulk cooking. Days set to Leftovers eat what the last cooking night made.
Both app files at 360px: which night eats what, amounts and Shopping List, extra recipes, freeze and defrost to-dos, next week and rolling over,
'Eat the leftovers on' circles in each day's own color, sizes changed by hand, Skip / Restore / Change meal, Next recipe, Bad leftovers, Undo, reload, odd saved data.
Run: python3 tests/v956_bulk_cooking_browser.py [index.html|meal-rotation-test.html] (360px shots in /tmp/v956)"""
import sys
from datetime import datetime, timezone
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
from start_week_window_helper import register
OUT = Path('/tmp/v956'); OUT.mkdir(exist_ok=True)
sb.fixture.HOOK += r'''window.bk={
 plan:()=>mealPlans.find(p=>p.id===activePlanId),
 show:()=>{showTop=true;allMealsActive=false;groceryTabActive=false;aiTabActive=false;rotationWeekOffset=0;expandedPlanCards.clear();localStorage.setItem(ACTION_LABELS_KEY,'on');applyActionLabels();renderList({readOnly:true})},
 seed:()=>{const make=(id,name,cat,extra={})=>({id,name,cat,rotation:true,recipeStatus:'rotation',ingredients:['2 cups thing'+id],instructions:['Cook.'],...extra});
  cats=[...cats.filter(isBuiltinSides),'Rice','Soup'];meals=[make(1,'Rice A with a very long name that wraps','Rice'),make(2,'Rice B','Rice'),make(3,'Rice C','Rice',{serveWithEntriesV1:[{id:'c',type:'simple',name:'Chips',ingredients:[{id:'i',text:'1 bag chips'}],always:true}],simpleSides:[{id:'c',name:'Chips',ingredients:[{id:'i',text:'1 bag chips'}]}]}),make(4,'Rice D','Rice'),make(5,'Rice E','Rice'),make(6,'Soup A','Soup'),make(7,'Soup B','Soup'),make(8,'Soup C','Soup')];
  const plan=bk.plan();mealPlans=[plan];weekdayMealOverrides={};weekdayRecipeFilters={};for(const k of ['cycleSlotChoices','cycleRetainedSlots','weekSchedule','rotationCalendar','servingSidesV1','occasionalMeals','pinnedMealsV1','alternatingGroupsV1','leftoverDaysV1','leftoverPicksV1','leftoverExtrasV1','leftoverCarryV1','dependentSideState','pendingNextWeekV1'])delete plan[k];plan.weekdayMealOverrides={};
  startWeekday='Monday';plan.mealPlanWeekStartV1='2026-11-16';weekdayCategories=Object.fromEntries(weekdays.map(d=>[d,['Rice']]));plan.weekdayCategories={...weekdayCategories};
  const sel={};for(const m of meals)sel[m.id]=[...m.ingredients];localStorage.setItem('mealRotationSelectedIngredientsV1',JSON.stringify(sel));occurrenceScales={version:1,occurrences:{}};saveActiveMealPlan();persist();history.length=0;quietSeed();bk.show();render()},
 set:cook=>{for(const d of weekdays)applyDayGroupSequence(d,[cook[d]?groupIdentity(cook[d],true):LEFTOVER_CHOICE]);bk.show()},
 week:(plan,entries)=>{const w=leftoverWeek(plan,entries),n=m=>m.split(' ').slice(0,2).join(' ');return {cooks:Object.fromEntries([...w.cooks.values()].map(c=>[c.day,c.recipes.filter(r=>r.dinners).map(r=>[n(r.meal.name),r.dinners,r.nights.map(x=>x.day.slice(0,3)+(x.next?'+':'')).join()])])),nights:Object.fromEntries([...w.nights.values()].map(x=>[x.day,x.skipped?'skipped':x.nothing?'nothing':n(x.name)+(x.frozen?'*':'')]))}},
 now:()=>bk.week(leftoverLivePlan(activePlanId),recipePlanEntries(activePlanId)),
 next:()=>{const s=previewMealPlanAdvance(null,null,activePlanId);return bk.week(s.plan,s.entries)},
 sizes:()=>recipePlanEntries(activePlanId).map(e=>[e.day.slice(0,3),e.meal.name.split(' ').slice(0,2).join(' '),occurrenceMultiplier(cookingContext(activePlanId,e.day,e.cat,e.meal,e.linkedTo))]),
 nextSizes:()=>{const s=previewMealPlanAdvance(null,null,activePlanId);return s.entries.map(e=>[e.day.slice(0,3),e.meal.name.split(' ').slice(0,2).join(' '),projectedOccurrenceMultiplier(s.plan,e)])},
 groc:()=>getGroceryContributions(true).map(s=>s.line),
 todos:()=>[...document.querySelectorAll('#todaysTodo .make-ahead-task-link')].map(x=>x.textContent),
 tasks:()=>scheduledMakeAheadTasks().filter(t=>t.task.leftover).map(t=>[t.due,makeAheadTaskDescription(t)]),
 scales:()=>JSON.stringify(occurrenceScales),depth:()=>history.length,top:()=>bk.plan(),
 hand:()=>mealHandoffMeals('2026-11-16','2026-11-22').map(m=>[m.date,m.name,m.sides]),
 menu:()=>{allMealsActive=true;showMealPlanTabs=true;const box=document.createElement('div');renderAllMealsOverview(box);allMealsActive=false;return [...box.querySelectorAll('.days-mealname')].map(x=>x.textContent)},
 mark:(id,on)=>{const m=meals.find(x=>x.id===id);if((m.badLeftovers===true)!==on)toggleBadLeftovers(m);return m.badLeftovers===true},
 roll:()=>{moveOn=advanceMealPlanWeek(null,false,false,null,null,false);return bk.now()},order:()=>meals.filter(m=>m.cat==='Rice').map(m=>m.name.split(' ')[1]),
 color:d=>colorForDay(d),empty:(d)=>{leaveWeekEmpty([d],null,true);bk.show()},back:d=>{resumeWeekSlot([d],null,true);bk.show()},
 junk:v=>{const p=bk.plan();p.leftoverDaysV1=v;p.leftoverPicksV1=v;p.leftoverExtrasV1=v;p.leftoverCarryV1=v;saveActiveMealPlan();persist();renderList();return bk.now()},
 stale:()=>{applyLeftoverPicks(leftoverLivePlan(activePlanId),false,{Sunday:'1'});for(const d of weekdays)applyDayGroupSequence(d,[groupIdentity('Rice',true)]);bk.show()},
 next1:()=>{rotationWeekOffset=1;renderList({readOnly:true})},edit:id=>{bk.show();openEditor(id,false)},bad:id=>meals.find(x=>x.id===id).badLeftovers===true
};let moveOn;'''
register(sb.fixture)
def run(b, name):
    tag = name.split('.')[0]; c, p, errors, _ = sb.open_page(b, name); p.set_viewport_size({'width': 360, 'height': 780}); p.set_default_timeout(5000)
    ev = p.evaluate; now = lambda: ev('bk.now()'); wait = lambda ms=350: p.wait_for_timeout(ms)
    def shot(n): p.screenshot(path=OUT / ('%s-%s.png' % (tag, n))); assert ev('document.documentElement.scrollWidth<=innerWidth'), n
    def undo(): p.locator('#undo').click(); wait(500)
    card = lambda day: p.locator('.plan-meal-card[data-schedule-day=%s]' % day)
    def expand(day):
        if card(day).locator('.meal-actions-toggle').first.get_attribute('aria-expanded') != 'true': card(day).locator('.meal-actions-toggle').first.click(); wait()
    ev('bk.seed()'); wait()
    # nobody who doesn't use it sees or saves anything new
    assert now() == {'cooks': {}, 'nights': {}} and p.locator('.leftover-card,.leftover-also-cook').count() == 0
    assert not [k for k in ev('Object.keys(bk.plan())') if k.startswith('leftover')]
    # Weekly schedule: the choice in the day's menu, one Undo step each
    p.get_by_role('button', name='Settings').first.click(); wait(); p.get_by_text('Weekly schedule', exact=True).first.click(); wait()
    for d in ('Tuesday', 'Wednesday'): p.get_by_label('Meal group for ' + d, exact=True).select_option(label='Leftovers'); wait()
    assert p.get_by_label('Meal group for Tuesday', exact=True).input_value() == '@leftovers' and p.locator('[data-weekday=Tuesday] .weekday-add').is_disabled(); shot('settings')
    assert ev('bk.top().leftoverDaysV1') == ['Tuesday', 'Wednesday']
    p.get_by_label('Meal group for Tuesday', exact=True).select_option(label='Soup'); wait(); assert ev('bk.top().leftoverDaysV1') == ['Wednesday'] and now()['cooks']['Tuesday'][0][1] == 2
    p.locator('#undo').click(); wait(); d = p.get_by_role('dialog').last; print('settings asks:', d.inner_text()[:80]); d.get_by_role('button').last.click(); wait()
    ev('bk.seed()')
    # the day's own window
    p.locator('.plan-date').nth(1).click(); wait(); d = p.get_by_role('dialog').last; d.get_by_label('Leftovers', exact=True).check(); assert not d.get_by_label('Rice', exact=True).is_checked(); shot('day')
    d.get_by_label('Rice', exact=True).check(); assert not d.get_by_label('Leftovers', exact=True).is_checked(); d.get_by_label('Leftovers', exact=True).check(); d.get_by_role('button', name='Save meal groups').click(); wait(); assert ev('bk.top().leftoverDaysV1') == ['Tuesday']
    # two cooking nights: three dinners from one recipe, four from two
    ev('bk.seed()'); ev("bk.set({Monday:'Rice',Thursday:'Soup'})"); wait(); w = now(); print(w)
    a = w['cooks']['Monday'][0]; assert len(w['cooks']['Monday']) == 1 and a[1:] == [3, 'Tue,Wed'], w
    t = w['cooks']['Thursday']; assert [x[1:] for x in t] == [[2, 'Sat'], [2, 'Fri,Sun']], w
    assert w['nights']['Tuesday'] == w['nights']['Wednesday'] == a[0] and w['nights']['Friday'] == t[1][0] and w['nights']['Saturday'] == t[0][0]
    assert sorted(x[2] for x in ev('bk.sizes()')) == [2, 2, 3]; g = ev('bk.groc()'); assert any(x.startswith('6 cups thing') for x in g) and sum(x.startswith('4 cups thing') for x in g) == 2, g
    shot('week'); assert card('Monday').locator('.leftover-detail').inner_text() == 'For Mon, Tue, Wed' and card('Tuesday').inner_text().find('Cooked Monday') > 0
    saved = now(); p.reload(); wait(900); ev('bk.show()'); assert now() == saved, 'reload'
    hand = ev('bk.hand()'); assert [h for h in hand if h[0] == '2026-11-17'][0][1].startswith('Leftovers: Rice') and any('Also cook: ' in s for h in hand for s in h[2]), hand
    menu = ev('bk.menu()'); assert any(m.startswith('Leftovers: ') for m in menu) and any(m.startswith('Also cook: ') for m in menu), menu
    ev('bk.show()')
    # Next week's page, then starting it: the same meals, and the extra recipe went down its list too
    nxt, sizes = ev('bk.next()'), ev('bk.nextSizes()'); assert sorted(x[2] for x in sizes) == [2, 2, 3], sizes; ev('bk.next1()'); wait(); shot('next'); assert p.locator('.leftover-card').count() == 5; ev('bk.show()')
    depth = ev('bk.depth()'); rolled = ev('bk.roll()'); wait(); assert rolled == nxt, (rolled, nxt); assert rolled['cooks']['Monday'][0][0] != a[0]
    undo(); assert now() == saved, now()
    # the scale window: each day's own color; the size follows the nights; one Undo step
    ev('bk.show()'); expand('Monday'); card('Monday').get_by_role('button', name='Scale', exact=True).click(); wait(); circle = lambda d: p.locator('.leftover-day-circle[aria-label=%s]' % d); size = p.get_by_label('Other multiplier')
    on = lambda: p.locator('.leftover-day-circle[aria-pressed=true]').evaluate_all('e=>e.map(x=>x.textContent)')
    assert on() == ['Tue', 'Wed'] and size.input_value() == '3' and circle('Monday').is_disabled(); assert p.locator('.leftover-eat-label').inner_text() == 'Eat the leftovers on'; shot('scale')
    for d in ('Tuesday', 'Wednesday'): assert circle(d).evaluate('(e,c)=>{const x=document.createElement("i");x.style.background=c;return e.style.background===x.style.background}', ev('d=>bk.color(d)', d)), d
    assert circle('Friday').evaluate('e=>getComputedStyle(e).backgroundColor') == 'rgb(255, 255, 255)'; assert len({ev('d=>bk.color(d)', d) for d in ('Tuesday', 'Wednesday')}) == 2
    box = p.locator('.leftover-day-circle').evaluate_all('e=>e.map(x=>{const r=x.getBoundingClientRect();return [Math.round(r.width),Math.round(r.height)]})'); assert all(x[0] == x[1] and x[0] >= 34 for x in box), box
    circle('Friday').click(); assert size.input_value() == '4'; circle('Tuesday').click(); assert size.input_value() == '3' and on() == ['Wed', 'Fri']; circle('Tuesday').click(); circle('Friday').click(); assert on() == ['Tue', 'Wed'] and size.input_value() == '3'
    p.get_by_role('button', name='Cancel', exact=True).last.click(); wait(); assert now() == saved
    # S334: the row is only there in a week with leftovers nights, not after the last one went back to a group with an old pick still saved
    ev('bk.stale()'); wait(); assert not now()['nights'] and ev('bk.top().leftoverPicksV1'), now()
    expand('Monday'); card('Monday').locator('.shared-meal-actions').get_by_role('button', name='Scale', exact=True).click(); wait(); assert size.count() and p.locator('.leftover-eat-on').count() == 0; p.get_by_role('button', name='Cancel', exact=True).last.click(); wait()
    ev('bk.seed()'); ev("bk.set({Monday:'Rice',Thursday:'Soup'})"); wait(); assert now() == saved, now()
    def scale(day, taps=(), value=None, week=True):
        ev('bk.show()'); expand(day); card(day).locator('.shared-meal-actions').get_by_role('button', name='Scale', exact=True).click(); wait()
        for d in taps: circle(d).click()
        if value: size.fill(value)
        if not week: p.get_by_label('This week only').uncheck()
        p.get_by_role('button', name='Apply recipe scale').click(); wait(500)
    depth = ev('bk.depth()'); before = ev('bk.scales()'); scale('Monday', ['Friday', 'Tuesday']); w = now(); assert w['cooks']['Monday'][0][2] == 'Wed,Fri' and w['nights']['Tuesday'] == 'skipped' and w['nights']['Friday'] == a[0] + '*', w; assert ev('bk.scales()') == before and ev('bk.depth()') == depth + 1
    undo(); assert now() == saved, now()
    # an ordinary cooking night taken over: its own leftovers come from the earlier night too; Restore meal gives it back
    scale('Monday', ['Thursday']); w = now(); assert 'Thursday' not in w['cooks'] and len(w['cooks']['Monday']) == 3 and w['nights']['Thursday'] == a[0] and 'nothing' not in w['nights'].values(), w; assert max(x[2] for x in ev('bk.sizes()')) == w['cooks']['Monday'][0][1]
    expand('Thursday'); card('Thursday').get_by_role('button', name='Restore meal').click(); wait(500); assert now() == saved, now()
    # nights and a size typed by hand: still one step, and Undo returns both
    depth = ev('bk.depth()'); scale('Monday', ['Friday'], '5'); assert ['Mon', a[0], 5] in ev('bk.sizes()') and ev('bk.depth()') == depth + 1; undo(); assert now() == saved and ev('bk.scales()') == before, ev('bk.scales()')
    # remembered: a bigger dinner every time, times the nights
    scale('Monday', value='6', week=False); assert ['Mon', a[0], 6] in ev('bk.sizes()') and '"defaults":{"' in ev('bk.scales()') and ':2}' in ev('bk.scales()'), ev('bk.scales()'); undo(); assert now() == saved
    # Skip, Restore, Change meal on a leftovers night
    ev('bk.show()'); expand('Tuesday'); shot('night'); card('Tuesday').get_by_role('button', name='Empty day').click(); wait(500); assert now()['nights']['Tuesday'] == 'skipped' and ['Mon', a[0], 2] in ev('bk.sizes()')
    ev('bk.show()'); expand('Tuesday'); card('Tuesday').get_by_role('button', name='Restore meal').click(); wait(500); assert now() == saved
    ev('bk.show()'); expand('Tuesday'); card('Tuesday').get_by_role('button', name='Change meal').click(); wait(500); d = p.get_by_role('dialog').last; d.locator('.weekday-chooser-search').fill('Rice E'); wait(); d.locator('.weekday-meal-choice[data-meal-id]', has_text='Rice E').click(); d.get_by_role('button', name='Save').click(); wait(800); w = now(); assert 'Tuesday' not in w['nights'] and ['Tue', 'Rice E', 1] in ev('bk.sizes()') and ['Mon', a[0], 2] in ev('bk.sizes()'), w
    undo(); assert now() == saved, now()
    # a day left empty (a trip) eats nothing; a skipped cooking night leaves nothing
    ev("bk.empty('Wednesday')"); wait(); assert now()['nights']['Wednesday'] == 'skipped'; ev("bk.back('Wednesday')"); wait(); assert now() == saved
    ev('bk.show()'); expand('Monday'); card('Monday').locator('.shared-meal-actions').get_by_role('button', name='Empty day').click(); wait(600); w = now(); assert w['nights']['Tuesday'] == 'nothing' and w['cooks']['Monday'] == [], w; undo(); assert now() == saved, now()
    # the extra recipe: next recipe, Undo, its own size
    extra = t[1][0]; ev('bk.show()'); expand('Thursday'); shot('cook'); card('Thursday').get_by_role('button', name='Next recipe').click(); wait(500); w = now(); assert w['cooks']['Thursday'][1][0] not in (extra, t[0][0]) and w['nights']['Friday'] == w['cooks']['Thursday'][1][0], w; undo(); assert now() == saved
    # Bad leftovers: this week stays, later cooking nights skip it, Undo; the editor has it too
    order = ev('bk.next()')['cooks']['Monday'][0][0]; number = {'Rice ' + 'ABCDE'[i]: i + 1 for i in range(5)}[order]
    ev('([i])=>bk.mark(i,true)', [number]); wait(); assert now() == saved, now(); assert ev('bk.next()')['cooks']['Monday'][0][0] != order; p.locator('.serving-undo-toast .toast-undo').click(); wait(500); assert ev('bk.next()') == nxt
    ev('bk.edit(1)'); wait(500); box = p.locator('#editBadLeftovers'); assert not box.is_checked(); box.scroll_into_view_if_needed(); shot('editor'); p.locator('.editor-bad-leftovers').click(); p.locator('#save').click(); wait(800); assert ev('bk.bad(1)') is True and now() == saved, now()
    ev('bk.edit(1)'); wait(500); assert box.is_checked(); p.locator('.editor-bad-leftovers').click(); p.locator('#save').click(); wait(800); assert ev('bk.bad(1)') is False and now() == saved
    # one cooking night a week: three recipes, freezing and defrosting
    ev('bk.seed()'); ev("bk.set({Monday:'Rice'})"); wait(); w = now(); assert [x[1:] for x in w['cooks']['Monday']] == [[3, 'Thu,Sun'], [2, 'Tue,Fri'], [2, 'Wed,Sat']] and [d for d, n in w['nights'].items() if n.endswith('*')] == ['Friday', 'Saturday', 'Sunday'], w
    assert ev('bk.todos()') == ['Freeze Fri, Sat and Sun dinners'], ev('bk.todos()'); shot('one'); tasks = ev('bk.tasks()'); assert ['2026-11-19', 'Defrost ' + [r[0] for r in w['cooks']['Monday']][1] + ' for Friday’s dinner'] in [[x[0], x[1].replace(' with a very long name that wraps', '')] for x in tasks], tasks
    ev("bk.show()"); p.locator('#todaysTodo input[type=checkbox]').first.click(); wait(900); assert [k for k, v in ev('bk.top().makeAheadChecks').items() if v and 'leftover-freeze' in k]; p.clock.set_fixed_time(datetime(2026, 11, 19, 20, tzinfo=timezone.utc)); p.reload(); wait(900); ev('bk.show()'); assert any(x.startswith('Defrost Rice') and 'for tomorrow' in x for x in ev('bk.todos()')) and not any('Freeze' in x for x in ev('bk.todos()')), ev('bk.todos()')
    ev("()=>{const b=[...document.querySelectorAll('[aria-modal=true] button')].find(b=>b.textContent==='Not now');b?.click()}"); wait()  # the reload, days later, can ask for a backup
    p.locator('#todaysTodo .make-ahead-task-link', has_text='Defrost').click(); wait(900); assert p.locator('[aria-modal=true]').count() == 0 and card('Friday').is_visible(); p.clock.set_fixed_time(datetime(2026, 11, 16, 20, tzinfo=timezone.utc))
    # cooking in the middle of the week carries over to the next one
    ev('bk.seed()'); ev("bk.set({Saturday:'Rice'})"); wait(); w = now(); assert w['nights']['Sunday'] and [w['nights'][d] for d in ('Monday', 'Friday')] == ['nothing', 'nothing'], w; nxt = ev('bk.next()'); assert nxt['nights']['Monday'] == w['cooks']['Saturday'][2][0] and nxt['nights']['Friday'].endswith('*'), nxt
    assert ev('bk.roll()') == nxt; shot('carry'); p.reload(); wait(900); assert now() == nxt
    # odd saved data never breaks the page
    ev('bk.seed()')
    for junk in ('x', 5, [1, None], {'a': 1}, None): ev('v=>bk.junk(v)', junk)
    assert p.locator('.plan-meal-card').count() == 7 and not errors, errors; print('PASS', name); c.close()
if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for n in (sys.argv[1:] or ['index.html', 'meal-rotation-test.html']): run(b, n)
        b.close()
