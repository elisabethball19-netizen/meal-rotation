"""O60, O65 (Elisabeth 2026-12-31 and 2027-01-01): Regroup your meals, without AI. Both app files: only recipes in rotation count; wider groups than now; it opens with the new groups and one green button;
one group opened (rename, nights, combine, move a recipe, a new group); Try something different (a group the person wants, fewer, more, cuisine, main ingredient); nothing changes before 'Use these
groups'; then this week (turns, a skipped and a one-time meal, sides), next week's pick, paused recipes, other groups, mixed sides and group groceries; one Undo and Redo; X and Back;
someone who picks every meal; few recipes. Run: python3 tests/o65_regroup_browser.py [index.html|meal-rotation-test.html]  (360px shots in /tmp/o65)"""
import sys, os, json; from pathlib import Path; sys.path.insert(0, str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
sb.fixture.HOOK += r'''window.o65={run:code=>eval(code)};'''
OUT = Path('/tmp/o65'); OUT.mkdir(parents=True, exist_ok=True)
SEED = r'''(()=>{localStorage.removeItem(REGROUP_WANTS_KEY);const base=JSON.parse(JSON.stringify(meals[0]));let n=9000;const mk=(name,cat,rot)=>({...JSON.parse(JSON.stringify(base)),id:++n,name,cat,rotation:!!rot,recipeStatus:rot?'rotation':'up-next',labels:[],ingredients:[/bean|minestrone|veg/i.test(name)?'1 can beans':/beef|burger|meat|pot roast/i.test(name)?'1 lb beef':'1 lb chicken',...Array(9).fill(0).map((_,i)=>'1 tsp spice '+i)],instructions:[{type:'step',text:/Pot roast|Pulled/.test(name)?'Cook it in the slow cooker.':'Cook it.'}],prep:20,cook:/Skillet/.test(name)?5:40,total:/Skillet/.test(name)?25:60,marinate:'',linkGroup:'',linkedMealIds:[],serveWithEntriesV1:[],simpleSides:[],makeAheadTasks:[]});
const on={Tacos:['Fish tacos','Carne asada','Chicken tinga tacos'],Soup:['Chicken noodle soup','Minestrone','Potato leek soup','Chicken and wild rice soup'],Easy:['Pot roast','Pulled pork sandwiches','Skillet ham and potatoes','Skillet sausage and peppers with onions for the whole hungry family','Cuban roast pork','Meatloaf','Spaghetti with meat sauce'],'Serve with rice':['Teriyaki chicken','Beef and broccoli','Red curry with chicken','Chickpea curry','Arroz con pollo','Ginger chicken stir-fry'],Grill:['Burgers','Peruvian chicken skewers','Grilled pork chops'],Pasta:['Lemon linguine','Baked ziti'],Sides:['Green beans'],Breakfast:['Pancakes']};
const off={Tacos:['Old beef tacos'],Soup:['Old tomato soup'],Easy:['Old chicken and dumplings','Old pizza'],Asian:['Old pho bowls','Old bulgogi'],Breakfast:['Old waffles']};
cats=['Tacos','Soup','Easy','Serve with rice','Grill','Pasta','Asian','Sides','Breakfast'];meals=[...Object.entries(on).flatMap(([c,l])=>l.map(x=>mk(x,c,1))),...Object.entries(off).flatMap(([c,l])=>l.map(x=>mk(x,c,0)))];for(const c of cats)groupIdentity(c,true);
const a=meals.find(m=>m.name==='Carne asada'),b={...JSON.parse(JSON.stringify(a)),id:++n,cat:'Grill'};a.linkGroup=b.linkGroup='lg1';meals.push(b);
for(const d of weekdays)weekdayCategories[d]=[];weekdayMealOverrides={};for(const p of mealPlans){for(const k of ['alternatingGroupsV1','cycleSlotChoices','cycleRetainedSlots','weekSchedule','servingSidesV1','occasionalMeals','extraMealsV1','sideGroupPairs','pinnedMealsV1','pendingNextWeekV1'])delete p[k];p.weekdayCategories={};p.weekdayMealOverrides={}}
Object.assign(weekdayCategories,{Sunday:['Easy'],Monday:['Grill'],Tuesday:['Serve with rice'],Wednesday:['Soup'],Thursday:['Pasta'],Friday:['Tacos']});saveWeekdayCategories();saveWeekdayMealOverrides();saveActiveMealPlan();persist();const v=JSON.parse(localStorage.getItem(GROUP_ROTATION_KEY)||'{}');for(const c of ['Sides','Breakfast'])v[groupIdentity(c)]=false;localStorage.setItem(GROUP_ROTATION_KEY,JSON.stringify(v));
saveGroupNights('Serve with rice',new Set(['Tuesday','Thursday']));const g=c=>groupIdentity(c);meals.find(m=>m.name==='Minestrone').serveWithEntriesV1=[{id:'mix',type:'rotating',groupIds:[g('Tacos'),g('Sides')],always:true}];setGroupGroceryExtras('Grill',[{text:'Charcoal'}]);setGroupGroceryExtras('Tacos',[{text:'Limes'}]);persist();saveActiveMealPlan();history.length=0;openMasterCategories();renderList()})()'''
STATE = "JSON.stringify([cats,meals.map(m=>[m.id,m.name,m.cat,recipeStatus(m),m.linkGroup,m.serveWithEntriesV1]),weekdayCategories,mealPlans.map(p=>[p.weekdayCategories,p.alternatingGroupsV1||{},p.cycleSlotChoices||{},p.weekSchedule||{},p.pendingNextWeekV1||null]),cats.map(groupUsesRotation),cats.map(c=>groupIdentity(c)),cats.map(groupGroceryExtras)])"
WEEK = "recipePlanEntries(activePlanId).map(e=>e.day+(e.linkedTo?' side ':' ')+e.meal.name).sort()"
NEXT = "previewNextWeekPlans().find(x=>x.plan.id===activePlanId).entries.filter(e=>!e.linkedTo).map(e=>e.day+' '+e.cat+': '+e.meal.name)"


def run(b, name):
    c, p, errors, _ = sb.open_page(b, name, 360, 740); wait = p.wait_for_timeout
    ev = lambda code: p.evaluate('c=>o65.run(c)', code.replace('localStorage', 'testStorage') if 'test' in name else code)
    shot = lambda label: (p.screenshot(path=str(OUT / (name.split('.')[0] + '-' + label + '.png'))), print('SLIDES', label, still()) if still() else None)
    dlg = lambda label: p.locator('[role=dialog][aria-label="%s"]' % label)
    names = lambda g, s='': ev("meals.filter(m=>m.cat===%s%s).map(m=>m.name).sort()" % (json.dumps(g), "&&recipeStatus(m)===" + json.dumps(s) if s else ''))
    nights = lambda g: set(ev("orderedDays().filter(d=>planDayCategories(mealPlans.find(p=>p.id===activePlanId),d).includes(%s))" % json.dumps(g)))
    def tap(d, t): d.get_by_role('button', name=t, exact=True).click(); wait(450)
    def start(): ev('openRegroup()'); wait(350); return p.locator('.regroup-dialog').first
    top = lambda: p.locator('.regroup-dialog').last
    def other(d, t): tap(d, 'Try something different'); top().locator('.regroup-row', has_text=t).first.click(); wait(500)
    def heads(): return p.locator('.regroup-dialog').first.locator('.regroup-row b').all_inner_texts()
    def head(t): p.locator('.regroup-dialog').first.locator('.regroup-row', has_text=t).first.click(); wait(400); return top()
    def undo_redo(before, what):
        after = ev(STATE); p.locator('#undo').evaluate('b=>b.click()'); wait(500); assert ev(STATE) == before, ('undo', what)
        p.locator('#redo').evaluate('b=>b.click()'); wait(500); assert ev(STATE) == after, ('redo', what)
        p.locator('#undo').evaluate('b=>b.click()'); wait(500); assert ev(STATE) == before, ('undo again', what)
    still = lambda: p.evaluate("[...document.querySelectorAll('.recipe-bulk-dialog>div,.recipe-bulk-dialog>div *')].filter(x=>x.scrollWidth>x.clientWidth&&(x.matches('.regroup-list,.regroup-body')||['auto','scroll'].includes(getComputedStyle(x).overflowX))).map(x=>x.className+' '+x.scrollWidth+'>'+x.clientWidth)")
    inside = lambda d: not still() and d.evaluate("e=>[...e.firstElementChild.querySelectorAll('*')].every(x=>x.getBoundingClientRect().right<=e.firstElementChild.getBoundingClientRect().right+1)&&e.firstElementChild.getBoundingClientRect().bottom<=innerHeight")
    ev(SEED); wait(300); before = ev(STATE)
    # ---- the set: in rotation only, wider than now, a night for each
    s = ev("(()=>{const s=regroupSuggest('mix');return {g:s.groups.map(g=>[g.name,g.ids.map(i=>s.recipes.get(i).name),[...g.nights]]),old:s.old}})()"); by = {g[0]: g[1] for g in s['g']}; print({g[0]: (g[1], g[2]) for g in s['g']})
    every = [x for g in s['g'] for x in g[1]]; assert len(every) == len(set(every)) == 25 and not [x for x in every if x.startswith('Old')] and 'Pancakes' not in every and 'Green beans' not in every, every
    assert {'Fish tacos', 'Carne asada', 'Cuban roast pork', 'Arroz con pollo', 'Peruvian chicken skewers'} <= set(by['Latin']) and set(s['old']) == {'Tacos', 'Soup', 'Easy', 'Serve with rice', 'Grill', 'Pasta', 'Asian'}
    assert len(s['g']) <= 6 and all(g[2] for g in s['g']) and len({n for g in s['g'] for n in g[2]}) == 6 and ['Friday'] == [g[2] for g in s['g'] if g[0] == 'Latin'][0][:1], s['g']
    # ---- groups the person wants
    d = start(); t = d.inner_text(); print(t); assert 'new groups' in t and 'Made from your 25 recipes in rotation' in t and d.locator('.regroup-main').inner_text() == 'Use these groups' and inside(d), t; shot('1-groups')
    tap(d, 'Try something different'); assert inside(top()); shot('2-other'); top().locator('.regroup-row', has_text='Add a group I want').click(); wait(400); w = dlg('Add a group I want'); tap(w, 'Add this group'); assert 'Enter a group name' in w.inner_text(); f = w.get_by_label('Group name')
    f.fill('Easy weekend'); wait(100); assert w.get_by_label('Quick (30 min or less)').is_checked() and w.get_by_label('Slow cooker or Instant Pot').is_checked() and not w.get_by_label('Few ingredients').is_checked() and 'Sat, Sun' in w.inner_text(), w.inner_text()
    assert '4 of your recipes fit' in w.inner_text(), w.inner_text(); assert inside(w); shot('3-want'); tap(w, '4 of your recipes fit'); assert 'Pot roast' in w.locator('.regroup-fit-list').inner_text(); shot('3-fit')
    f.fill('Soup and curry'); wait(100); assert w.get_by_label('Soup', exact=True).is_checked() and not w.get_by_label('Quick (30 min or less)').is_checked() and '6 of your recipes fit' in w.inner_text() and 'Any' in w.locator('.group-place-nights').inner_text(), w.inner_text()
    f.fill('Easy'); wait(100); w.locator('.regroup-fold', has_text='Kind of food').click(); w.locator('label', has_text='Pizza').click(); assert 'Nothing' not in w.inner_text() and '0 of your recipes fit' in w.inner_text(), w.inner_text(); w.locator('label', has_text='Pizza').click()
    f.fill('Chicken'); wait(100); assert w.get_by_label('Quick (30 min or less)').is_checked(), 'ticks the person touched stay'; f.fill('Sides'); tap(w, 'Add this group'); assert 'already exists' in w.inner_text(); f.fill('Easy weekend')
    w.locator('.group-place-nights').click(); wait(300); k = p.locator('[role=dialog]').last; k.get_by_label('Saturday').check(); k.get_by_label('Sunday').check(); k.get_by_role('button', name='Save weekdays').click(); wait(400); tap(w, 'Add this group'); wait(300)
    assert p.locator('.regroup-dialog').count() == 1 and heads()[0] == 'Easy weekend (4)', heads(); other(d, 'Add another group I want'); w = top(); w.get_by_label('Group name').fill('Soup and curry'); tap(w, 'Add this group'); wait(300)
    h = heads(); assert h[0] == 'Easy weekend (4)' and h[1] == 'Soup and curry (6)', h; shot('4-wanted'); assert inside(d)
    tap(d, 'Try something different'); o = top(); assert 'You asked for: Quick, Slow cooker or Instant Pot' in o.inner_text(), o.inner_text(); assert inside(o); shot('5-other-wanted'); o.locator('.regroup-row', has_text='Soup and curry').first.click(); wait(400); w = dlg('Change Soup and curry'); assert w.get_by_label('Group name').input_value() == 'Soup and curry'; p.go_back(); wait(400); assert not w.count() and o.count(); tap(o, 'Back to the groups'); assert heads() == h and ev(STATE) == before
    # ---- changing one group
    n = d; g = head('Latin'); shot('6-open'); assert inside(g) and 'paused recipe comes along' in g.inner_text(), g.inner_text(); tap(g, 'Rename'); r = dlg('Rename group'); r.get_by_label('Group name').fill('breakfast'); tap(r, 'Save'); assert 'already exists' in r.inner_text(); r.get_by_label('Group name').fill('Latin nights'); tap(r, 'Save'); assert 'Latin nights' in ' '.join(heads()) and g.locator('strong').first.inner_text() == 'Latin nights'
    g.locator('.regroup-row', has_text='Arroz con pollo').click(); wait(400); m = dlg('Arroz con pollo'); shot('7-move'); m.locator('label', has_text='New group').click(); wait(600); r = dlg('New group'); r.get_by_label('Group name').fill('Rice'); tap(r, 'Save'); assert 'Rice (1)' in heads() and 'Arroz' not in g.inner_text(), heads(); tap(g, 'Done'); assert 'Rice has no night yet' in n.inner_text()
    g = head('Rice (1)'); assert 'no night yet' in g.inner_text(); tap(g, 'Combine'); dlg('Combine Rice with').locator('label', has_text='Latin nights').click(); wait(500); assert 'rice and latin nights' in ' '.join(heads()).lower(), heads()
    tap(g, 'Rename'); r = dlg('Rename group'); r.get_by_label('Group name').fill('Latin'); tap(r, 'Save')
    tap(g, 'Nights'); k = p.locator('[role=dialog]').last; assert 'Easy weekend' in k.inner_text() and 'Tacos' not in k.inner_text(), k.inner_text(); assert k.locator('.schedule-day-pill').count() == 7 and ev("[...document.querySelectorAll('.recurring-group-row .schedule-day-pill')].every(x=>{const t=document.createElement('i');t.style.background=colorForDay(x.textContent);return t.style.background===x.style.background})"); shot('10-nights'); k.get_by_label('Friday').uncheck(); k.get_by_role('button', name='Save weekdays').click(); wait(400); tap(g, 'Done'); assert 'Friday has no group' in n.inner_text(), n.inner_text()
    # one recipe left: moving it takes the group away and its window with it
    tap(head('Latin'), 'Nights'); k = p.locator('[role=dialog]').last; k.get_by_label('Friday').check(); k.get_by_role('button', name='Save weekdays').click(); wait(400); g = top(); g.locator('.regroup-row').first.click(); wait(400); top().locator('label', has_text='New group').click(); wait(600); dlg('New group').get_by_label('Group name').fill('Solo'); tap(dlg('New group'), 'Save'); tap(g, 'Done'); head('Solo (1)').locator('.regroup-row').click(); wait(400); top().locator('label', has_text='Latin').click(); wait(600); assert p.locator('.regroup-dialog').count() == 1 and 'Solo' not in ' '.join(heads()), heads()
    # ---- try something different: what was changed by hand starts over, and it says so
    tap(n, 'Try something different'); assert 'your changes to them start over' in top().inner_text(); tap(top(), 'Back to the groups'); base = len(heads()); other(n, 'Fewer, bigger'); few = len(heads()); assert few < base, (few, base); other(n, 'More, smaller'); other(n, 'More, smaller'); assert len(heads()) > base, (heads(), base); shot('8-more')
    other(n, 'main ingredient'); assert any(x.startswith('Chicken') for x in heads()), heads(); other(n, 'cuisine'); assert any(x.startswith('Everyday') for x in heads()), heads(); tap(n, 'Try something different'); assert 'Group by a mix' in top().inner_text() and 'Group by cuisine' not in top().inner_text(); top().get_by_role('button', name='Remove Easy weekend').click(); wait(600); assert 'Easy weekend' not in ' '.join(heads()) and len(ev('regroupWants()')) == 1
    for more in range(-5, 9):
        for way in ('mix', 'cuisine', 'main'): assert ev("(()=>{const s=regroupSuggest('%s',[],%d);const a=s.groups.flatMap(g=>g.ids);return a.length===25&&new Set(a).size===25&&s.groups.every(g=>g.ids.length&&g.nights.size)})()" % (way, more)), (way, more)
    assert ev(STATE) == before; n.get_by_role('button', name='Close').click(); wait(400); assert not p.locator('[role=dialog]').count() and ev(STATE) == before; start(); p.go_back(); wait(400); assert not p.locator('[role=dialog]').count()
    # ---- use it, in a week with turns, a skipped meal, a one-time meal, a next week pick
    ev("localStorage.removeItem(REGROUP_WANTS_KEY)")
    ev("(()=>{const e=recipePlanEntries(activePlanId).find(e=>e.day==='Wednesday'&&!e.linkedTo);skipMealOccurrence(activePlanId,e,simpleSideOccurrenceKey(mealPlans.find(p=>p.id===activePlanId),e));const plan=mealPlans.find(p=>p.id===activePlanId);editableWeekSchedule(plan).slots[temporarySlotKey('Friday','Tacos')]={kind:'once',meal:{id:'once-1',name:'Takeout',cat:'Tacos',rotation:false,temporaryMeal:true,ingredients:[]}};const nx=previewMealPlanAdvance(null,null,plan.id).plan,ms=meals.find(m=>m.name==='Meatloaf');plan.pendingNextWeekV1={version:1,week:nx.mealPlanWeekStartV1,choices:{[pendingChoiceKey('Sunday','Easy')]:{day:'Sunday',groupId:groupIdentity('Easy'),mealId:String(ms.id),provenance:'manual',empty:false}}};saveActiveMealPlan();persist();history.length=0;renderList()})()"); wait(200)
    before, week, nxt = ev(STATE), ev(WEEK), ev(NEXT); assert 'Friday Takeout' in week and any('Sunday Easy: Meatloaf' == x for x in nxt), (week, nxt); oldids = ev("['Tacos','Soup','Easy','Serve with rice','Grill','Asian'].map(c=>groupIdentity(c))")
    n = start(); assert 'Charcoal will no longer be added to your list for Grill' in n.inner_text(), n.inner_text(); want = ev("(()=>{const s=regroupSuggest('mix');return Object.fromEntries(s.groups.map(g=>[g.name,g.ids.map(i=>s.recipes.get(i).name).sort()]))})()")
    tap(n, 'Use these groups'); wait(700); assert not p.locator('[role=dialog]').count(), p.locator('[role=dialog]').all_inner_texts(); shot('9-done')
    for g, l in want.items(): assert names(g, 'rotation') == l, (g, l, names(g, 'rotation'))
    left = ev('cats'); assert set(left) == set(want) | {'Sides', 'Breakfast'}, left; assert ev(WEEK) == week, (week, ev(WEEK)); print('next week', nxt, ev(NEXT))
    now = ev(NEXT); assert any(x.startswith('Sunday') and x.endswith(': Meatloaf') for x in now), now; assert len([x for x in now if x.startswith('Friday')]) == 1
    assert 'Old beef tacos' in names('Latin', 'up-next') and len([x for g in want for x in names(g) if x.startswith('Old')]) == 6 and names('Breakfast') == ['Old waffles', 'Pancakes'] and names('Sides') == ['Green beans']
    gone = [i for i in oldids if i not in ev("cats.map(c=>groupIdentity(c))")]; assert not [i for i in gone if i in ev("JSON.stringify([meals,mealPlans.map(p=>[p.alternatingGroupsV1,p.pendingNextWeekV1,p.extraMealsV1])])")]
    assert ev("meals.find(m=>m.name==='Minestrone').serveWithEntriesV1[0].groupIds") == ev("[groupIdentity('Latin'),groupIdentity('Sides')]"); assert ev("meals.filter(m=>m.name==='Carne asada').length") == 1
    assert 'Undo' in p.locator('.serving-undo-toast').inner_text(); undo_redo(before, 'regroup')
    # ---- the real turn of the week afterwards, and regrouping twice
    ev("applyRegroup(regroupSuggest('mix'))"); wait(200); coming = ev(NEXT); ev("advanceMealPlanWeek(null)"); wait(300); print('advanced', ev(WEEK)); ev("applyRegroup(regroupSuggest('main'))"); assert 'Chicken' in ev('cats') and 'Latin' not in ev('cats'), ev('cats'); ev('previewNextWeekPlans()')
    # ---- only some nights, and a night on two groups
    ev(SEED); before = ev(STATE); week = ev(WEEK); ev("(()=>{const s=regroupSuggest('mix');const l=s.groups[0],o=s.groups[1];for(const g of s.groups)g.nights.delete('Friday');l.nights.add('Saturday');o.nights.add('Saturday');applyRegroup(s)})()"); wait(200); assert ev(WEEK) == week, (week, ev(WEEK)); assert ev("weekdayCategories.Friday") == ['__meal_rotation_empty_day__'] and ev("Object.values(mealPlans.find(p=>p.id===activePlanId).alternatingGroupsV1).find(s=>s.day==='Saturday').groups.length") == 2; undo_redo(before, 'nights')
    # ---- someone who picks every meal: all recipes count, no nights
    ev("(()=>{window.__plans=appPlansMeals;appPlansMeals=()=>false})()"); n = start(); assert 'in rotation' not in n.inner_text() and 'Made from your 31 recipes.' in n.inner_text() and not n.locator('.regroup-nights').count(), n.inner_text(); g = head('Latin'); assert not g.get_by_role('button', name='Nights').count(); tap(g, 'Done'); other(n, 'Add a group I want'); assert not top().locator('.group-place-nights').count(); p.go_back(); wait(400); tap(top(), 'Back to the groups'); tap(n, 'Use these groups'); wait(600); assert 'Latin' in ev('cats'); ev("appPlansMeals=window.__plans"); p.locator('#undo').evaluate('b=>b.click()'); wait(400); assert ev(STATE) == before
    # ---- the menu, ready-made names, few recipes
    d = start(); other(d, 'Pick names from a list'); wait(300); e = dlg('Suggested groups'); assert e.locator('label', has_text='Pizza').is_visible(); tap(e, 'Cancel'); ev('openGroupsPageMenu()'); wait(300); p.get_by_role('button', name='Regroup your meals').click(); wait(400); assert 'Use these groups' in top().inner_text(); p.go_back(); wait(400)
    ev("(()=>{meals=meals.slice(0,5);persist()})()"); ev('openRegroup()'); wait(300); assert dlg('Suggested groups').count(); tap(dlg('Suggested groups'), 'Cancel')
    assert not errors, errors; c.close(); print('PASS', name, flush=True)


if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=os.environ.get('CHROMIUM', '/opt/pw-browsers/chromium'))
        for n in sys.argv[1:] or ['index.html', 'meal-rotation-test.html']: run(b, n)
        b.close()
