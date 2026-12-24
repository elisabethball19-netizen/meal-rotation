"""v766 (O3 + S120): Swap with another day in Change meal (this week and next week, empty day, Undo; sides, scale,
grocery checks and cooking progress move with the meal; rotation order unchanged) and the rename check button.
Run: python3 tests/v766_swap_days_browser.py (360px shots in /tmp/v766)"""
import os, sys, json
from datetime import date, timedelta
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
exec((Path(__file__).parent / 'v756_short_editor_browser.py').read_text().split("def shown")[0].split('"""', 2)[2])
OUT = Path(os.environ.get('V766_OUT', '/tmp/v766')); OUT.mkdir(parents=True, exist_ok=True)
t.base.HOOK += """window.h766={
 week:w=>{showTop=true;setMasterCategoriesView(false);groceryTabActive=false;aiTabActive=false;allMealsActive=false;rotationWeekOffset=w||0;renderList()},
 entries:()=>recipePlanEntries(activePlanId).filter(e=>e.linkedTo==null).map(e=>[e.day,e.cat,String(e.meal.id),e.meal.name]),
 next:()=>previewMealPlanAdvance(null,null,activePlanId).entries.filter(e=>e.linkedTo==null).map(e=>[e.day,e.cat,String(e.meal.id)]),
 today:()=>cookingLocalDate(new Date()),
 dates:()=>recipePlanEntries(activePlanId).filter(e=>e.linkedTo==null).map(e=>[e.day,cookingLocalDate(scheduledOccurrenceDate({...e,planId:activePlanId},mealPlans.find(p=>p.id===activePlanId).rotationCalendar))]),
 targets:(day,cat,id,w)=>weekSwapTargets(activePlanId,day,cat,id,w||0).map(t=>[t.day,t.cat,t.entry?String(t.entry.meal.id):null,!!t.disabled]),
 choose:(day,cat,id)=>{const m=meals.find(x=>String(x.id)===String(id))||recipePlanEntries(activePlanId).find(e=>e.day===day&&e.cat===cat).meal;openWeekdayMealChooser(day,cat,m)},
 queue:()=>cats.map(c=>[c,automaticRecipeCandidates(c,[],meals,mealPlans.find(p=>p.id===activePlanId)).map(m=>String(m.id))]),
 setScale:(day,cat,id,x)=>{const e=recipePlanEntries(activePlanId).find(e=>e.day===day&&String(e.meal.id)===String(id));const c=cookingContext(activePlanId,e.day,e.cat,e.meal,e.linkedTo);occurrenceScales.occurrences[scaleOccurrenceKey(c)]={context:c,multiplier:x};writeOccurrenceScales(occurrenceScales)},
 scale:(day,id)=>{const e=recipePlanEntries(activePlanId).find(e=>e.day===day&&String(e.meal.id)===String(id));return e?occurrenceMultiplier(cookingContext(activePlanId,e.day,e.cat,e.meal,e.linkedTo)):null},
 checkOne:(day,id)=>{const s=getGroceryContributions(true).find(s=>s.day===day&&String(s.mealId)===String(id));groceryOccurrenceChecks.checks[s.id]=true;saveGroceryOccurrenceChecks();return s.line||s.text||s.id},
 checked:(day,id)=>getGroceryContributions(true).filter(s=>s.day===day&&String(s.mealId)===String(id)&&grocerySourceChecked(s)).length,
 sides:(day,id)=>{const pl=mealPlans.find(p=>p.id===activePlanId),e=recipePlanEntries(activePlanId).find(e=>e.day===day&&String(e.meal.id)===String(id));return e?simpleSidesForEntry(pl,e).map(s=>s.name):null},
 addSide:(day,id,name)=>{const pl=mealPlans.find(p=>p.id===activePlanId),e=recipePlanEntries(activePlanId).find(e=>e.day===day&&String(e.meal.id)===String(id)),k=simpleSideOccurrenceKey(pl,e);pl.simpleSideOccurrences={...(pl.simpleSideOccurrences||{}),[k]:[{id:'s1',name,ingredients:[]}]};saveActiveMealPlan();persist()},
 setup:()=>{for(let i=1;i<=4;i++){meals.push({id:9200+i,cat:'Soup',name:'Soup '+i,rotation:true,ingredients:['1 onion '+i,'2 carrots '+i],prep:'',cook:'',total:'',url:''});meals.push({id:9300+i,cat:'Tacos',name:'Taco '+i,rotation:true,ingredients:['1 lb beef '+i,'8 tortillas '+i],prep:'',cook:'',total:'',url:''})}
  weekdayCategories={Monday:['Soup'],Tuesday:[],Wednesday:['Soup'],Thursday:['Soup'],Friday:['Tacos'],Saturday:['Tacos'],Sunday:[]};weekdayMealOverrides={};saveActiveMealPlan();persist();renderList()},
 undo:()=>undo(),
 s127:()=>{const pl=mealPlans.find(p=>p.id===activePlanId);setSlotPin(pl,recipePlanEntries(activePlanId).find(e=>e.day==='Saturday'&&e.linkedTo==null),true);applyManualWeekdayMeal('Saturday','@day',meals.find(m=>m.id===9303),null,true,{quiet:true});renderList()},
 sat:()=>[recipePlanEntries(activePlanId).filter(e=>e.day==='Saturday'&&e.linkedTo==null).map(e=>String(e.meal.id)),previewMealPlanAdvance(null,null,activePlanId).entries.filter(e=>e.day==='Saturday'&&e.linkedTo==null).map(e=>String(e.meal.id))],
 chooseOcc:()=>openWeekdayMealChooser('Saturday',null,meals.find(m=>m.id===9303),true),
 occ:()=>{weekdayCategories.Saturday=[];const pl=mealPlans.find(p=>p.id===activePlanId);pl.occasionalMeals={...(pl.occasionalMeals||{}),Saturday:'9304'};saveActiveMealPlan();persist();renderList()},
 nextOcc:()=>previewMealPlanAdvance(null,null,activePlanId).entries.filter(e=>e.linkedTo==null&&e.occasional).map(e=>[e.day,e.cat,String(e.meal.id)]),
 chooseEmpty:(d,c)=>openWeekdayMealChooser(d,c,null),
 gap:(a,b)=>{const x=document.querySelector(a).getBoundingClientRect(),y=document.querySelector(b).getBoundingClientRect();return Math.round((y.left+y.width/2)-(x.left+x.width/2))},
 empty:(d,c)=>leaveWeekEmpty(d,c),
 extra:()=>{const pl=mealPlans.find(p=>p.id===activePlanId);pl.extraMealsV1=[{id:'x1',name:'Chocolate chip cookies for the school bake sale on Friday'}];extraMealOpen='x1';extraMealEditing='x1';saveActiveMealPlan();renderList({readOnly:true})},
 extraName:()=>mealPlans.find(p=>p.id===activePlanId).extraMealsV1[0].name,
 longNames:()=>{for(const m of meals)if(m.cat)m.name=m.name+' with roasted garlic and a long wrapped name';persist();renderList()}
};"""
with sync_playwright() as pw:
    b = pw.chromium.launch()
    for name in ['index.html', 'meal-rotation-test.html']:
        tag = name.split('.')[0]
        c, p, e, prefix = t.setup(b, name); p.set_viewport_size({'width': 360, 'height': 740})
        p.add_style_tag(content='#aiToast{display:none!important}')
        p.evaluate('h766.setup()'); p.evaluate('h766.week(0)'); p.wait_for_timeout(400)
        E = lambda: p.evaluate('h766.entries()')
        start = E(); queue0 = p.evaluate('h766.queue()'); next0 = p.evaluate('h766.next()')
        T = p.evaluate('h766.targets("Wednesday","Soup","9201")')
        assert T == [['Monday','Soup','100',False],['Tuesday','@day',None,False],['Wednesday','Soup','9201',True],['Thursday','Soup','9202',False],['Friday','Tacos','9301',False],['Saturday','Tacos','9302',False],['Sunday','@day',None,False]], T  # S126: every day; own day muted
        assert len([x for x in p.evaluate('h766.targets("Monday","Soup","100")') if not x[3]]) == 6, 'past days can swap (S121)'
        p.evaluate('h766.setScale("Wednesday","Soup","9201",2)'); p.evaluate('h766.addSide("Wednesday","9201","Garlic bread")'); p.evaluate('h766.checkOne("Wednesday","9201")')
        # Change meal dialog: Swap day is a tab listing the days (O5, v777)
        p.evaluate('h766.choose("Wednesday","Soup","9201")'); p.wait_for_timeout(500)
        row = p.locator('.weekday-meal-picker').first
        assert row.locator('.weekday-swap-open').count() == 1 and row.get_by_role('tab').count() == 0 and p.get_by_role('button', name='Use next recipe').count() == 0
        p.screenshot(path=str(OUT / (tag + '-1-change-meal.png')))
        row.locator('.weekday-swap-open').click(); p.wait_for_timeout(500)
        assert p.locator('.week-swap-row').count() == 7 and p.locator('.week-swap-row[disabled]').count() == 1
        assert p.evaluate('[...document.querySelectorAll(".week-swap-row")].every(b=>b.style.background===b.style.borderColor&&b.style.background)'), 'day colors (S122)'
        p.screenshot(path=str(OUT / (tag + '-2-swap-sheet.png')))
        p.locator('.week-swap-row', has_text='Friday').click(); p.locator('.week-swap-pick-dialog').get_by_role('button', name='Save').evaluate('b=>b.click()'); p.wait_for_timeout(700)
        now = E(); assert ['Wednesday','Soup','9301','Taco 1'] in now and ['Friday','Tacos','9201','Soup 1'] in now, now
        assert p.evaluate('h766.scale("Friday","9201")') == 2, 'scale moved'
        assert p.evaluate('h766.scale("Wednesday","9301")') == 1
        assert p.evaluate('h766.sides("Friday","9201")') == ['Garlic bread'], p.evaluate('h766.sides("Friday","9201")')
        assert p.evaluate('h766.checked("Friday","9201")') == 1 and p.evaluate('h766.checked("Wednesday","9301")') == 0, 'grocery check moved'
        today = date.fromisoformat(p.evaluate('h766.today()')); friday = today - timedelta(days=today.weekday()) + timedelta(days=4)
        assert dict(p.evaluate('h766.dates()'))['Friday'] == friday.isoformat(), (p.evaluate('h766.dates()'), friday)  # this week's Friday
        assert p.evaluate('h766.queue()') == queue0, 'rotation order unchanged'
        assert p.evaluate('h766.next()') == next0, ('next week unchanged', next0, p.evaluate('h766.next()'))
        assert p.locator('.serving-undo-toast').count() == 1
        p.screenshot(path=str(OUT / (tag + '-3-swapped.png')))
        p.locator('.serving-undo-toast .toast-undo').first.click(); p.wait_for_timeout(700)
        assert E() == start, E()
        assert p.evaluate('h766.scale("Wednesday","9201")') == 2 and p.evaluate('h766.checked("Wednesday","9201")') == 1
        # move to an empty day
        p.evaluate('h766.empty("Thursday","Soup")'); p.wait_for_timeout(300)
        T = p.evaluate('h766.targets("Wednesday","Soup","9201")'); assert ['Thursday','Soup',None,False] in T, T
        p.evaluate('h766.choose("Wednesday","Soup","9201")'); p.wait_for_timeout(400)
        p.locator('.weekday-swap-open').click(); p.wait_for_timeout(400)
        p.locator('.week-swap-row', has_text='Thursday').click(); p.locator('.week-swap-pick-dialog').get_by_role('button', name='Save').evaluate('b=>b.click()'); p.wait_for_timeout(600)
        now = E(); assert ['Thursday','Soup','9201','Soup 1'] in now and not any(x[0]=='Wednesday' for x in now), now
        assert p.evaluate('h766.scale("Thursday","9201")') == 2
        p.screenshot(path=str(OUT / (tag + '-4-moved-to-empty.png')))
        # S123: from the now-empty Wednesday, pull Friday's meal in
        p.evaluate('openWeekdayMealChooser("Wednesday","Soup",null)') if False else p.evaluate('h766.chooseEmpty("Wednesday","Soup")'); p.wait_for_timeout(500)
        p.locator('.weekday-swap-open').click(); p.wait_for_timeout(400)
        assert p.locator('.week-swap-row').count() == 7  # S126: same list from an empty day
        p.screenshot(path=str(OUT / (tag + '-4b-from-empty.png')))
        p.locator('.week-swap-row', has_text='Friday').click(); p.locator('.week-swap-pick-dialog').get_by_role('button', name='Save').evaluate('b=>b.click()'); p.wait_for_timeout(600)
        now = E(); assert ['Wednesday','Soup','9301','Taco 1'] in now and not any(x[0]=='Friday' and x[1]=='Tacos' for x in now), now
        # O18: a day with no meal group (its own meal) swaps this week only; the meal is back next week
        p.evaluate('h766.occ()'); p.wait_for_timeout(300)
        assert ['Saturday','@day','9304',False] in p.evaluate('h766.targets("Thursday","Soup","9201")')
        p.evaluate('h766.choose("Thursday","Soup","9201")'); p.wait_for_timeout(400)
        p.locator('.weekday-swap-open').click(); p.wait_for_timeout(400)
        p.locator('.week-swap-row', has_text='Saturday').click(); p.locator('.week-swap-pick-dialog').get_by_role('button', name='Save').evaluate('b=>b.click()'); p.wait_for_timeout(800)
        now = E(); assert ['Thursday','Soup','9304','Taco 4'] in now and ['Saturday','Soup','9201','Soup 1'] in now, now
        assert ['Saturday','Tacos','9304'] in [x for x in p.evaluate('h766.nextOcc()')], p.evaluate('h766.nextOcc()')
        # next week
        p.evaluate('h766.week(1)'); p.wait_for_timeout(500)
        n0 = p.evaluate('h766.next()'); wed = [x for x in n0 if x[0]=='Wednesday'][0]; fri = [x for x in n0 if x[0]=='Friday' and x[1]=='Tacos'][0]
        p.evaluate('([d,c,i])=>h766.choose(d,c,i)', wed); p.wait_for_timeout(500)
        p.locator('.weekday-swap-open').click(); p.wait_for_timeout(400)
        p.screenshot(path=str(OUT / (tag + '-5-next-week-sheet.png')))
        p.locator('.week-swap-row', has_text='Friday').click(); p.locator('.week-swap-pick-dialog').get_by_role('button', name='Save').evaluate('b=>b.click()'); p.wait_for_timeout(700)
        n1 = p.evaluate('h766.next()'); assert ['Wednesday','Soup',fri[2]] in n1 and ['Friday','Tacos',wed[2]] in n1, (n0, n1)
        # S127: a one-off on a pinned day with no meal group lasts this week only, and Change meal offers Back to pinned
        p.evaluate('h766.week(0)'); p.evaluate('h766.occ()'); p.wait_for_timeout(300)
        p.evaluate("h766.s127()"); p.wait_for_timeout(300)
        sat = lambda: p.evaluate("h766.sat()")
        assert sat() == [['9303'],['9304']], sat()
        p.evaluate("h766.chooseOcc()"); p.wait_for_timeout(400)
        p.locator('.weekday-back-to-pinned').click(); p.wait_for_timeout(600)
        assert sat() == [['9304'],['9304']], sat()
        # S120: Other meals rename shows a check instead of the pin
        p.evaluate('h766.week(0)'); p.evaluate('h766.extra()'); p.wait_for_timeout(400)
        card = p.locator('.extra-meals-card'); card.scroll_into_view_if_needed()
        assert card.locator('.extra-meal-save').count() == 1 and card.locator('.extra-meal-pin:not(.extra-meal-save)').count() == 0
        card.locator('input.extra-meal-name').fill('Brownies for the school bake sale'); p.wait_for_timeout(100)
        p.screenshot(path=str(OUT / (tag + '-6-other-rename.png')))
        card.locator('.extra-meal-save').click(); p.wait_for_timeout(500)
        assert p.evaluate('h766.extraName()') == 'Brownies for the school bake sale'
        assert p.locator('.extra-meals-card .extra-meal-save').count() == 0 and p.locator('.extra-meals-card .extra-meal-pin-action').count() == 1
        assert not e, e
        print(name, 'OK'); c.close()
    b.close()
