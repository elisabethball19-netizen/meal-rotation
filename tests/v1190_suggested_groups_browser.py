"""O59 (Elisabeth's go 2026-12-31): Suggested groups from the person's own recipes, without AI.
Both app files: which suggestions show and which don't; a new group by moving or keeping recipes; splitting with the nights shared; filling a nearly empty
group; combining two groups with their nights, turns, Other meals and mixed sides; this week's meals stay; one Undo and Redo; name errors; X, Back and
closing change nothing; hiding for good and bringing back; ready-made names as before; no nights when appPlansMeals() is false; long names at 360px.
Run: python3 tests/v1190_suggested_groups_browser.py [index.html|meal-rotation-test.html]  (360px shots in /tmp/v1190)"""
import sys, os, json; from pathlib import Path; sys.path.insert(0, str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
sb.fixture.HOOK += r'''window.v1190={run:code=>eval(code)};'''
OUT = Path('/tmp/v1190'); OUT.mkdir(parents=True, exist_ok=True)
SEED = r'''(()=>{const base=JSON.parse(JSON.stringify(meals[0]));let n=9000;const mk=(name,cat,rot)=>({...JSON.parse(JSON.stringify(base)),id:++n,name,cat,rotation:!!rot,recipeStatus:rot?'rotation':'up-next',labels:[],ingredients:['1 lb chicken'],instructions:[{type:'step',text:'Cook it.'}],prep:20,cook:40,total:60,marinate:'',linkGroup:'',linkedMealIds:[],serveWithEntriesV1:[],simpleSides:[],makeAheadTasks:[]});
const G={Easy:['Slow cooker pulled pork','Slow cooker beef stew','Slow cooker chicken tortilla soup','Crock pot pot roast with carrots','Slow cooker honey garlic chicken','Slow cooker turkey chili','Slow cooker salsa chicken','Crock pot Italian beef','Slow cooker meatballs','Skillet lasagna','Baked ziti','Turkey burgers','Tuna melts','Sausage and peppers','Chicken quesadillas','Egg fried rice with ham','Pesto chicken','Sloppy joes','Pork chops with apples','Chili dogs','Ham and cheese sliders','Chicken and dumplings'],Soup:['Minestrone','Chicken noodle soup','Potato soup','Tomato soup','Lentil soup'],Tacos:['Fish tacos','Beef tacos','Carnitas','Shrimp tacos','Chicken tacos'],Asian:['Beef and broccoli','Teriyaki salmon'],Curry:['Chicken tikka masala','Red curry with shrimp','Chickpea curry'],Chicken:['Roast chicken','Sheet pan chicken fajitas','Sheet pan lemon chicken and potatoes','Chicken parmesan','Baked chicken thighs','Honey mustard chicken'],Sides:['Sheet pan potatoes'],'':['Sheet pan sausage and vegetables','Sheet pan salmon with green beans','Sheet pan pork chops, apples and Brussels sprouts for a whole hungry family','Sheet pan gnocchi with chicken','Stuffed peppers with beef']};
cats=Object.keys(G).filter(Boolean);meals=Object.entries(G).flatMap(([c,l])=>l.map((x,i)=>mk(x,c,c&&i<5)));for(const c of cats)groupIdentity(c,true);
for(const d of weekdays){weekdayCategories[d]=[]}weekdayMealOverrides={};for(const p of mealPlans){for(const k of ['alternatingGroupsV1','cycleSlotChoices','cycleRetainedSlots','weekSchedule','servingSidesV1','occasionalMeals','extraMealsV1','sideGroupPairs'])delete p[k];p.weekdayCategories={};p.weekdayMealOverrides={}}
Object.assign(weekdayCategories,{Sunday:['Easy'],Monday:['Easy'],Tuesday:['Chicken'],Wednesday:['Soup'],Thursday:['Curry'],Friday:['Tacos']});saveWeekdayCategories();saveWeekdayMealOverrides();saveActiveMealPlan();persist();const v=JSON.parse(localStorage.getItem(GROUP_ROTATION_KEY)||'{}');v[groupIdentity('Sides')]=false;localStorage.setItem(GROUP_ROTATION_KEY,JSON.stringify(v));openMasterCategories();renderList()})()'''
STATE = "JSON.stringify([cats,meals.map(m=>[m.id,m.name,m.cat,recipeStatus(m),m.serveWithEntriesV1]).sort((a,b)=>String(a[0]).localeCompare(String(b[0]))),weekdayCategories,mealPlans.map(p=>[p.weekdayCategories,p.alternatingGroupsV1||{},p.extraMealsV1||[]]),cats.map(groupUsesRotation),cats.map(c=>groupIdentity(c))])"
WEEK = "getDisplayedWeekdayMealsForPlan(mealPlans.find(p=>p.id===activePlanId)).filter(e=>!e.linkedTo).map(e=>e.day+':'+e.meal.name).sort()"
LIST = "groupSuggestions().map(s=>s.title)"


def run(b, name):
    c, p, errors, _ = sb.open_page(b, name, 360, 740)
    ev = lambda code: p.evaluate('c=>v1190.run(c)', code.replace('localStorage', 'testStorage') if 'test' in name else code)
    wait = p.wait_for_timeout
    shot = lambda label: p.screenshot(path=str(OUT / (name.split('.')[0] + '-' + label + '.png')))
    dlg = lambda label: p.locator('[role=dialog][aria-label="%s"]' % label)
    names = lambda g: ev("meals.filter(m=>m.cat===%s).map(m=>m.name).sort()" % json.dumps(g))
    nights = lambda g: ev("orderedDays().filter(d=>planDayCategories(mealPlans.find(p=>p.id===activePlanId),d).includes(%s))" % json.dumps(g))
    def open_list(): ev('openExampleGroups()'); wait(350); return dlg('Suggested groups')
    def tap(d, t): d.get_by_role('button', name=t, exact=True).click(); wait(450)
    def row(d, t): d.locator('.group-sugg-open', has_text=t).click(); wait(450)
    def undo_redo(before, what):
        after = ev(STATE); p.locator('#undo').evaluate('b=>b.click()'); wait(400); assert ev(STATE) == before, ('undo', what)
        p.locator('#redo').evaluate('b=>b.click()'); wait(400); assert ev(STATE) == after, ('redo', what)
        p.locator('#undo').evaluate('b=>b.click()'); wait(400); assert ev(STATE) == before, ('undo again', what)
    ev(SEED); wait(300); start, week = ev(STATE), ev(WEEK)
    assert ev(LIST) == ['Split Easy', 'Sheet pan', 'Combine Asian and Curry'], ev(LIST)
    # ---- the window: suggestions first, ready-made names folded up, no Add button until they are open
    d = open_list(); shot('1-list'); text = d.inner_text()
    assert text.upper().index('FROM YOUR RECIPES') < text.index('Sheet pan') < text.upper().index('GROUPS THAT COULD USE A CHANGE') < text.index('Split Easy') < text.index('Ready-made names'), text
    assert '6 recipes: 4 unassigned, 2 in Chicken' in text and '9 of its 22 recipes' in text and 'They have 2 and 3 recipes' in text, text
    assert not d.locator('.example-groups-add').is_visible() and not d.get_by_label('Add your own group').is_visible()
    tap(d, 'Ready-made names'); assert d.locator('.example-groups-add').is_visible() and d.locator('label', has_text='Pizza').is_visible(); shot('2-ready'); assert d.locator('.example-group-list').evaluate('e=>e.scrollWidth<=e.clientWidth'), 'the + stays inside'; tap(d, 'Ready-made names')
    # ---- new group: names, untick, move; the recipes from Sides never come up
    row(d, 'Sheet pan'); n = dlg('New group'); shot('3-new'); assert n.locator('input[type=checkbox]').count() == 6 and 'Sheet pan potatoes' not in n.inner_text()
    assert n.evaluate("e=>e.firstElementChild.scrollWidth<=e.firstElementChild.clientWidth+1"), 'no sideways scroll'
    f = n.get_by_label('Group name'); f.fill('soup'); tap(n, 'Add group'); assert 'already exists' in n.locator('.recipe-bulk-error').inner_text(); f.fill(' '); tap(n, 'Add group'); assert 'Enter a group name' in n.inner_text(); assert ev(STATE) == start
    f.fill('Sheet pan'); n.locator('label', has_text='Sheet pan gnocchi').locator('input').uncheck()
    for t in ('fajitas', 'lemon'): n.locator('label', has_text=t).locator('input').uncheck()
    assert not n.locator('.group-sugg-keep').is_visible(), 'nothing ticked is in a group'
    for t in ('fajitas', 'lemon'): n.locator('label', has_text=t).locator('input').check()
    assert 'Move out of Chicken' in n.inner_text()
    n.get_by_role('button', name='Nights: None').click(); wait(400); w = p.locator('[role=dialog]').last; w.get_by_label('Saturday').check(); w.get_by_label('Tuesday').check(); w.get_by_role('button', name='Save weekdays').click(); wait(450)
    assert 'Takes turns with Chicken.' in n.inner_text(), n.inner_text()
    tap(n, 'Add group'); wait(600); assert not p.locator('[role=dialog]').count(), p.locator('[role=dialog]').all_inner_texts()
    assert len(names('Sheet pan')) == 5 and not [x for x in names('Chicken') if 'Sheet' in x] and 'Sheet pan gnocchi with chicken' in names(''), (names('Sheet pan'), names('Chicken'))
    assert nights('Sheet pan') == ['Tuesday', 'Saturday'] or set(nights('Sheet pan')) == {'Tuesday', 'Saturday'}; assert ev("meals.filter(m=>m.cat==='Sheet pan').some(m=>recipeStatus(m)==='rotation')")
    now = ev(WEEK); assert [x for x in now if not x.startswith('Saturday')] == [x for x in week if not x.startswith('Saturday')], (week, now); assert any(x.startswith('Saturday:Sheet pan') for x in now), now
    shot('4-made'); assert 'Sheet pan added with 5 recipes' in p.locator('.serving-undo-toast').inner_text(); undo_redo(start, 'new')
    # ---- keep in both groups
    d = open_list(); row(d, 'Sheet pan'); n = dlg('New group'); n.get_by_label('Keep in Chicken too').check(); tap(n, 'Add group'); wait(600)
    assert len(names('Sheet pan')) == 6 and len(names('Chicken')) == 6 and len(names('')) == 1; undo_redo(start, 'keep')
    # ---- split: Easy's nights are shared, the week stays
    d = open_list(); row(d, 'Split Easy'); s = dlg('Split Easy'); shot('5-split'); assert '13 recipes stay in Easy.' in s.inner_text() and 'Takes turns with Easy.' in s.inner_text()
    s.get_by_label('Deselect all').click(); assert s.get_by_role('button', name='Split', exact=True).is_disabled(); s.get_by_label('Select all', exact=True).click()
    s.locator('label', has_text='turkey chili').locator('input').uncheck(); assert '14 recipes stay in Easy.' in s.inner_text()
    tap(s, 'Split'); wait(600); assert len(names('Slow cooker')) == 8 and len(names('Easy')) == 14 and nights('Slow cooker') == nights('Easy') and len(nights('Easy')) == 2, (nights('Slow cooker'), nights('Easy'))
    assert ev(WEEK) == week, (week, ev(WEEK)); undo_redo(start, 'split')
    # ---- combine: nights, turns, Other meals and a mixed side follow; this week's meal stays
    ev("(()=>{saveGroupNights('Asian',new Set(['Saturday','Wednesday']));const g=groupIdentity('Asian'),p=mealPlans.find(p=>p.id===activePlanId);p.extraMealsV1=[{id:'x1',name:'Mix it up',mealId:String(meals.find(m=>m.cat==='Asian').id),groupIds:[g],turns:{}}];meals.find(m=>m.name==='Minestrone').serveWithEntriesV1=[{id:'mix',type:'rotating',groupIds:[g,groupIdentity('Curry')],always:true}];saveActiveMealPlan();persist();history.length=0;renderList()})()"); wait(300)
    before, week2 = ev(STATE), ev(WEEK); old = ev("groupIdentity('Asian')"), ev("groupIdentity('Curry')")
    d = open_list(); row(d, 'Combine'); m = dlg('Combine Asian and Curry'); shot('6-combine'); f = m.get_by_label('Group name'); assert f.input_value() == 'Asian and curry'; f.fill('Tacos'); tap(m, 'Combine'); assert 'already exists' in m.inner_text() and ev(STATE) == before
    f.fill('Asian'); tap(m, 'Combine'); wait(600); assert not m.count(), m.inner_text()
    assert 'Curry' not in ev('cats') and len(names('Asian')) == 5 and set(nights('Asian')) == {'Saturday', 'Wednesday', 'Thursday'}, (ev('cats'), names('Asian'), nights('Asian')); assert ev(WEEK) == week2, (week2, ev(WEEK))
    left = ev("groupIdentity('Asian')"); gone = old[0] if left == old[1] else old[1]; assert gone not in ev("JSON.stringify([mealPlans,meals])"), 'nothing names the old group'
    assert ev("meals.find(m=>m.name==='Minestrone').serveWithEntriesV1[0].groupIds") == [left]; undo_redo(before, 'combine')
    # two groups that take turns on one night become one
    ev("(()=>{saveGroupNights('Asian',new Set(['Thursday']));history.length=0})()"); before, week3 = ev(STATE), ev(WEEK); assert ev("Object.values(mealPlans.find(p=>p.id===activePlanId).alternatingGroupsV1||{}).filter(s=>s.day==='Thursday').length") == 1
    ev("combineMealGroups(['Asian','Curry'],'Asian and curry',new Set(['Thursday']))"); assert nights('Asian and curry') == ['Thursday'] and not ev("Object.values(mealPlans.find(p=>p.id===activePlanId).alternatingGroupsV1||{}).filter(s=>s.day==='Thursday').length"); assert ev(WEEK) == week3, (week3, ev(WEEK)); undo_redo(before, 'combine turns')
    ev("previewNextWeekPlans()")
    # ---- a nearly empty group is filled
    ev(SEED); ev("(()=>{cats.push('Sheet pan');groupIdentity('Sheet pan',true);persist();history.length=0})()"); start = ev(STATE); assert ev(LIST) == ['Split Easy', 'Fill Sheet pan', 'Combine Asian and Curry'], ev(LIST)
    d = open_list(); assert 'It is empty. 6 would fit.' in d.inner_text(); row(d, 'Fill Sheet pan'); n = dlg('Add recipes to Sheet pan'); assert not n.get_by_label('Group name').count() and not n.locator('.group-place-nights').count(); tap(n, 'Add 6'); wait(600); assert len(names('Sheet pan')) == 6; undo_redo(start, 'fill')
    # ---- X hides a suggestion for good; they can all come back; X and Back change nothing
    d = open_list(); d.get_by_role('button', name='Don’t suggest Split Easy').click(); wait(200); assert 'Split Easy' not in d.inner_text(); tap(d, 'Cancel'); d = open_list(); assert 'Split Easy' not in d.inner_text(); shot('7-hidden'); tap(d, 'Show hidden suggestions'); assert 'Split Easy' in d.inner_text()
    row(d, 'Split Easy'); p.go_back(); wait(450); assert not dlg('Split Easy').count() and dlg('Suggested groups').count(); p.go_back(); wait(450); assert not p.locator('[role=dialog]').count() and ev(STATE) == start
    # ---- someone who picks their own meals: no nights
    ev("(()=>{window.__plans=appPlansMeals;appPlansMeals=()=>false})()"); d = open_list(); row(d, 'Split Easy'); assert not dlg('Split Easy').locator('.group-place-nights').is_visible() if dlg('Split Easy').locator('.group-place-nights').count() else True
    tap(dlg('Split Easy'), 'Split'); wait(600); assert len(names('Slow cooker')) == 9 and not nights('Slow cooker'); ev("appPlansMeals=window.__plans"); p.locator('#undo').evaluate('b=>b.click()'); wait(300)
    # ---- few recipes: only the ready-made names, as before
    ev("(()=>{meals=meals.slice(0,3);persist()})()"); d = open_list(); assert d.locator('label', has_text='Pizza').is_visible() and not d.locator('.group-sugg-fold').is_visible() and d.locator('.example-groups-add').is_visible(); tap(d, 'Cancel')
    assert not errors, errors
    c.close(); print('PASS', name, flush=True)


if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=os.environ.get('CHROMIUM', '/opt/pw-browsers/chromium'))
        for n in sys.argv[1:] or ['index.html', 'meal-rotation-test.html']: run(b, n)
        b.close()
