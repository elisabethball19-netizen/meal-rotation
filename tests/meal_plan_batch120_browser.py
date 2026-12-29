"""Issue #120: disposable browser checks for both existing storage namespaces."""
import json
from datetime import datetime,timezone
from playwright.sync_api import sync_playwright
import batch1_ideas_browser as base
base.HOOK+='''window.plan120={
 historyLength:()=>history.length,dialog:(all=false)=>openRotateOptions(all),emptyPlan:()=>{const plan=mealPlans.find(p=>p.id===activePlanId);weekdayCategories={};weekdayMealOverrides={};plan.weekdayCategories={};plan.weekdayMealOverrides={};plan.occasionalMeals={};plan.weekSchedule={version:1,slots:{},order:{}};plan.cycleRetainedSlots={};plan.cycleSlotChoices={}},
 home:()=>{showTop=true;allMealsActive=false;groceryTabActive=false;render()},
 tabs:value=>{showMealPlanTabs=value;renderList({readOnly:true})},
 raw:()=>JSON.stringify(Object.fromEntries(Array.from({length:localStorage.length},(_,i)=>{const key=localStorage.key(i);return [key,localStorage.getItem(key)]}).filter(([key])=>key!=='mealRotationRecipeViewPrefsV1'))),
 state:()=>JSON.stringify({meals,mealPlans,sessions:cookingSessions,scales:occurrenceScales,manual:manualGroceryItems(),grocery:groceryOccurrenceChecks,checked:[...checkedIngredients]}),
 seed:()=>{meals.push({id:70,cat:'Meals',name:'Next recipe',rotation:true,ingredients:['2 cups beans'],instructions:['Cook beans.']});meals.push({id:71,cat:'Meals',name:'Retained Wednesday',rotation:true,ingredients:['rice'],instructions:['Cook.']},{id:72,cat:'Meals',name:'Another alternative',rotation:true,ingredients:['beans'],instructions:['Cook.']});weekdayCategories.Wednesday=['Meals'];weekdayMealOverrides['Wednesday::Meals']='71';showMealPlanTabs=true;saveActiveMealPlan();batch1.seedProgress();const task=scheduledMakeAheadTasks()[0];if(task)setMakeAheadComplete(task,true);saveManualGroceryItems([{id:'done',text:'Done grocery',checked:true},{id:'keep',text:'Keep grocery',checked:false}]);render()},
 viewer:()=>openSavedMealRecipe(meals.find(m=>m.id===1)),awake:()=>({enabled:recipeViewPrefs.keepScreenAwake,wake:!!recipeViewer?.wake}),
 bulk:value=>document.body.classList.toggle('recipe-bulk-select',value),
 longSlots:()=>{mealPlans.push({id:'long',name:'Extra long custom meal slot for Sunday dessert',weekdayCategories:{},weekdayMealOverrides:{}});renderList({readOnly:true})}
};'''

def assert_state(actual,expected):
 a,b=json.loads(actual),json.loads(expected)
 if a!=b:
  for key in b:
   if a.get(key)!=b[key]:print('DIFF',key,json.dumps(b[key]),json.dumps(a.get(key)),flush=True)
 assert a==b

def wake_lifecycle(browser,name):
 c,p,errors,prefix=base.setup(browser,name)
 p.evaluate("""window.wakeProbe={requests:0,releases:0,locks:[]};Object.defineProperty(navigator,'wakeLock',{configurable:true,value:{request:async()=>{wakeProbe.requests++;if(wakeProbe.deny)throw Error('denied');if(wakeProbe.defer)await new Promise(resolve=>wakeProbe.resolve=resolve);const lock=new EventTarget();lock.released=false;lock.release=async()=>{if(lock.released)return;lock.released=true;wakeProbe.releases++;lock.dispatchEvent(new Event('release'))};wakeProbe.locks.push(lock);return lock}}});plan120.home();plan120.viewer()""")
 awake=p.locator('.recipe-keep-awake');assert awake.get_attribute('aria-pressed')=='false'
 awake.tap();p.wait_for_function("document.querySelector('.recipe-keep-awake').dataset.state==='active'")
 assert p.evaluate('wakeProbe.requests')==1
 p.evaluate("Object.defineProperty(document,'visibilityState',{configurable:true,value:'hidden'});document.dispatchEvent(new Event('visibilitychange'))")
 assert p.evaluate('wakeProbe.releases')==1 and awake.get_attribute('data-state')=='inactive'
 p.evaluate("Object.defineProperty(document,'visibilityState',{configurable:true,value:'visible'});document.dispatchEvent(new Event('visibilitychange'))")
 p.wait_for_function('wakeProbe.requests===2&&!!recipeViewer.wake') if name=='index.html' else p.wait_for_function("document.querySelector('.recipe-keep-awake').dataset.state==='active'")
 awake.tap();assert p.evaluate('wakeProbe.releases')==2 and awake.get_attribute('data-state')=='off'
 p.get_by_role('button',name='Close recipe',exact=True).tap();assert p.evaluate('wakeProbe.releases')==2
 p.evaluate('plan120.viewer();wakeProbe.deny=true')
 awake=p.locator('.recipe-keep-awake');assert p.evaluate('wakeProbe.requests')==2
 awake.tap();p.wait_for_function("document.querySelector('.recipe-keep-awake').dataset.state==='unavailable'")
 assert not awake.evaluate("x=>x.classList.contains('active')")
 awake.tap();p.evaluate('wakeProbe.deny=false;wakeProbe.defer=true');awake.tap();p.wait_for_function('!!wakeProbe.resolve')
 p.get_by_role('button',name='Close recipe',exact=True).tap();p.evaluate('wakeProbe.resolve()');p.wait_for_function('wakeProbe.releases===3')
 assert not p.locator('#recipeViewer').count() and not errors,errors
 c.close();print('PASS',name,'supported, denied, hidden/foreground, off, close and pending wake-lock lifecycle',flush=True)

base.HOOK+='''window.review120={
 seed:()=>{plan120.home();plan120.seed();const m=meals.find(m=>m.id===1);m.prep=10;m.total=40;m.marinate='2 hrs';m.lastCooked='2026-11-10T12:00:00.000Z';m.needsTweaking=true;m.needsTweakingNote='Less salt next time.';const saturday=meals.find(m=>m.id===70);saturday.name='Slow-Cooker Italian Beef Sandwiches';weekdayCategories.Saturday=['Meals'];weekdayMealOverrides['Saturday::Meals']='70';saveActiveMealPlan();persist();renderList()},
 prefs:value=>{timeDisplayPrefs.top.cooking=value;timeDisplayPrefs.top.marinate=value;showLastCooked=value;makeAheadDisplayPrefs.showMakeAheadReminders=value;renderList({readOnly:true})},
 groups:()=>mealPlans.map(p=>({id:p.id,name:p.name})),
 manage:id=>openMealSlotManager(id),longSlots:()=>{for(let n=0;n<7;n++)mealPlans.push({id:'custom'+n,name:'Extra long custom meal '+n,weekdayCategories:{},weekdayMealOverrides:{}});renderList({readOnly:true})},
 future:()=>{const plan=mealPlans.find(p=>p.id===activePlanId),key=rotationOccurrenceKey({...getDisplayedWeekdayMeals().find(e=>e.day==='Monday'),planId:plan.id});plan.rotationCalendar.occurrences[key]='2026-11-16';saveActiveMealPlan(false);renderList({readOnly:true})},
 mixed:()=>{meals.push({id:73,name:'Other alternative',cat:'Other',rotation:true,ingredients:['bread'],url:''});weekdayCategories.Tuesday=['Other'];weekdayMealOverrides['Tuesday::Other']='73';saveActiveMealPlan();const plan=mealPlans.find(p=>p.id===activePlanId);for(const [day,date]of [['Monday','2026-11-16'],['Tuesday','2026-11-17'],['Wednesday','2026-11-18'],['Saturday','2026-11-14']]){for(const e of getDisplayedWeekdayMeals().filter(e=>e.day===day)){const key=rotationOccurrenceKey({...e,planId:plan.id});plan.rotationCalendar.occurrences[key]=date;plan.rotationCalendar.assignedOn[key]='2026-11-09';plan.rotationCalendar.assignedAt[key]='2026-11-09T20:00:00.000Z'}}plan.rotationCalendar=rotationCalendarForPlan(plan,getDisplayedWeekdayMeals());saveActiveMealPlan(false);renderList({readOnly:true})},
 preview:slots=>previewMealPlanAdvance(slots?new Set(slots):null).entries.map(e=>[e.day,e.cat,String(e.meal.id),String(e.linkedTo||'')]),
 actual:()=>getDisplayedWeekdayMeals().map(e=>[e.day,e.cat,String(e.meal.id),String(e.linkedTo||'')]),
 partial:slots=>moveDisplayedMealsToBottom(new Set(slots)),
 viewer:id=>openSavedMealRecipe(meals.find(m=>m.id===id)),
 note:id=>{const m=meals.find(m=>m.id===id);m.needsTweaking=true;m.needsTweakingNote='Stable note '+id;persist()},
 longRecipe:()=>{const m=meals.find(m=>m.id===1);m.instructions=Array.from({length:24},(_,i)=>'Step '+(i+1)+': Mix the ingredients carefully and cook until tender.');persist()},
 scale:factor=>{mealTextSize=factor;applyMealTextSize()},
 aggregate:view=>{showTop=true;allMealsActive=view==='week';groceryTabActive=view==='grocery';render()},
 grocery:()=>JSON.stringify({checks:groceryOccurrenceChecks,selected:localStorage.getItem('mealRotationSelectedIngredientsV1'),excludedPlans:[...masterGroceryExcludedPlanIds],excludedMeals:[...masterGroceryExcludedMealKeys]}),
 independent:()=>{weekdayCategories.Monday=['Meals','Reference'];weekdayMealOverrides['Monday::Reference']='8';meals.find(m=>m.id===8).rotation=true;meals.find(m=>m.id===8).recipeStatus='rotation';saveActiveMealPlan();persist();renderList()},footer:()=>{const m=meals.find(m=>m.id===71);m.url='https://example.test/source';m.linkedMealIds=[8];openSavedMealRecipe(m)},
 overviewTask:()=>{meals.find(m=>m.id===14).makeAheadTasks=[{id:'defrost',description:'Defrost steak',daysBefore:0}];persist();overviewWeekOffset=1;showTop=true;allMealsActive=true;groceryTabActive=false;renderList({readOnly:true})},
 rawPrefs:()=>localStorage.getItem(RECIPE_VIEW_PREFS_KEY)
};'''

def setup_review(browser,name,width=360):
 c,p,errors,prefix=base.setup(browser,name,width);p.clock.set_fixed_time(datetime(2026,11,15,12,tzinfo=timezone.utc));p.evaluate('review120.seed()');return c,p,errors,prefix

def card(p,day='Monday'):
 return p.locator('.plan-meal-card[data-schedule-day="'+day+'"]').first

def expand(p,day='Monday'):
 row=card(p,day);button=row.locator(':scope>.meal-actions-toggle')
 if button.get_attribute('aria-expanded')=='false':button.tap()
 return row.locator('.expanded-meal-actions')

def layout_and_actions(browser,name):
 c,p,errors,prefix=setup_review(browser,name,320)
 title=p.get_by_role('heading',name='My Meal Plan',exact=True).bounding_box();tabs=p.locator('.meal-plan-tabs').bounding_box();controls=p.locator('.rotation-week-controls').bounding_box();first=card(p).bounding_box()
 assert title['y']<tabs['y']<controls['y']<first['y']
 controls=p.locator('.rotation-week-controls button').evaluate_all('(xs)=>xs.map(x=>{const b=x.getBoundingClientRect();return {x:b.x,y:b.y,r:b.right,w:b.width,h:b.height}})')
 assert len(controls)==3 and len(set(x['y'] for x in controls))==1 and all(x['h']>=44 and x['r']<=320 for x in controls)
 assert controls[0]['w']<100 and controls[1]['w']<100 and controls[2]['x']>=controls[1]['r']
 assert not p.locator('.plan-meal-card [data-recipe-favorite]:visible').count()
 assert not card(p).locator('.plan-linked-names .meal-actions-toggle').count()
 for row in p.locator('.plan-meal-card').all():
  box=row.bounding_box();stamp=row.locator('.plan-date').bounding_box();body=row.locator('.plan-card-content').bounding_box();arrow=row.locator(':scope>.meal-actions-toggle').bounding_box()
  assert body['x']>=stamp['x']+stamp['width'] and abs(body['y']-stamp['y'])<2
  assert arrow['x']>=body['x']+body['width']-6 and box['height']>=72
 assert card(p,'Saturday').locator('.mealname').inner_text()=='Slow-Cooker Italian Beef Sandwiches'
 p.screenshot(path='/workspace/work/review120/'+name+'-cards-320.png',full_page=True)
 empty=expand(p,'Tuesday');assert empty.locator('button').all_text_contents()==['Choose a meal'];empty.get_by_role('button',name='Choose a meal',exact=True).tap();p.get_by_role('dialog',name="Choose Tuesday's meal",exact=True).get_by_role('button',name='Cancel',exact=True).tap()
 # Display off moves information into the expanded card; on does not duplicate it.
 p.evaluate('review120.prefs(false)');assert card(p).locator('.plan-detail:visible').count()==0
 panel=expand(p);assert card(p).locator('.plan-cooking-detail').is_visible() and card(p).locator('.plan-marinate-detail').is_visible()
 assert panel.locator('.meal-inline-action').all_text_contents()==['Use next recipe','Choose a different meal','Leave this meal empty','Edit recipe','Edit groceries','Add or edit sides']
 assert panel.locator('[data-recipe-favorite]').count()==1 and card(p).locator('.plan-cooked-detail').is_hidden()
 grid=panel.locator('.meal-action-group').bounding_box() if panel.locator('.meal-action-group').count()==1 else None
 groups=panel.locator('.meal-action-group').all();assert groups[0].bounding_box()['x']<groups[1].bounding_box()['x']
 for a,b in zip(groups[0].locator('button').all(),groups[1].locator('button').all()):assert abs(a.bounding_box()['y']-b.bounding_box()['y'])<2
 p.screenshot(path='/workspace/work/review120/'+name+'-expanded-320.png',full_page=True)
 baseline=p.evaluate('plan120.state()');panel.get_by_role('button',name='Choose a different meal',exact=True).tap();p.get_by_role('dialog',name="Choose Monday's meal",exact=True).get_by_role('button',name='Cancel',exact=True).tap();assert_state(p.evaluate('plan120.state()'),baseline)
 expand(p).get_by_role('button',name='Edit groceries',exact=True).tap();p.get_by_role('dialog',name='Edit groceries',exact=True).get_by_role('button',name='Cancel',exact=True).tap();assert_state(p.evaluate('plan120.state()'),baseline)
 expand(p).get_by_role('button',name='Add or edit sides',exact=True).tap();p.get_by_role('button',name='Close sides',exact=True).tap();assert_state(p.evaluate('plan120.state()'),baseline)
 expand(p).get_by_role('button',name='Edit recipe',exact=True).tap();p.locator('#cancel').tap();assert_state(p.evaluate('plan120.state()'),baseline)
 expand(p).get_by_role('button',name='Use next recipe',exact=True).tap();assert not any(e[0]=='Monday' and e[2]=='1' for e in p.evaluate('review120.actual()'));p.locator('#undo').tap();assert_state(p.evaluate('plan120.state()'),baseline)
 expand(p).get_by_role('button',name='Leave this meal empty',exact=True).tap();panel=expand(p)
 assert panel.locator('button').all_text_contents()==['Choose a meal','Restore meal'] and not p.get_by_role('dialog').count()
 p.screenshot(path='/workspace/work/review120/'+name+'-empty.png');panel.get_by_role('button',name='Restore meal',exact=True).tap()
 card(p).locator('.plan-linked-names button').tap();assert p.locator('#recipeViewer').is_visible();p.get_by_role('button',name='Close recipe',exact=True).tap()
 p.evaluate('review120.prefs(true)');panel=expand(p);assert card(p).locator('.plan-cooked-detail').is_hidden() and panel.locator('[data-recipe-favorite]').count()==1
 heart=panel.locator('[data-recipe-favorite]');heart.tap();assert expand(p).locator('[data-recipe-favorite]').get_attribute('aria-pressed')=='false'
 p.evaluate('review120.prefs(false)');p.locator('#settings').tap();p.locator('[data-settings-group=display]>summary').tap();assert p.get_by_text('Show on collapsed meal cards',exact=True).is_visible();assert p.get_by_role('switch',name='Show cooking times',exact=True).count()==1
 p.get_by_role('button',name='Cancel settings',exact=True).tap()
 p.evaluate('plan120.tabs(false)');assert not p.locator('.meal-plan-tabs').count() and p.locator('#mealBottomNav button').count()==3
 assert not errors,errors
 if prefix:assert p.evaluate("localStorage.getItem('mealRotationDataV1')")=='WORKING SENTINEL'
 c.close();print('PASS',name,'mobile header/date/cards, details, two-column actions, one expanded heart, linked/empty actions and staged cancellation',flush=True)

def weeks_and_dialog(browser,name):
 c,p,errors,prefix=setup_review(browser,name)
 p.evaluate('review120.mixed()');before=p.evaluate('plan120.raw()');dates=p.locator('.plan-meal-card').evaluate_all('(xs)=>xs.map(x=>x.dataset.date)')
 assert dates[0]=='2026-11-16' and dates[1]=='2026-11-17' and dates[2]=='2026-11-18' and dates[3]=='2026-11-12' and dates[5]=='2026-11-14'
 predicted=p.evaluate('review120.preview()');p.get_by_role('button',name='Next week',exact=True).tap();assert p.evaluate('plan120.raw()')==before
 assert not p.locator('.plan-meal-card .meal-actions-toggle').count() and not p.locator('.meal-plan-title ~ .meal-plan-title').count()
 assert p.locator('.rotation-week-controls .start-week-text').is_visible()
 p.screenshot(path='/workspace/work/review120/'+name+'-preview.png',full_page=True)
 p.get_by_role('button',name='This week',exact=True).tap();assert p.evaluate('plan120.raw()')==before
 baseline=p.evaluate('plan120.state()');raw=p.evaluate('plan120.raw()')
 p.get_by_role('button',name='Start next week',exact=True).tap();d=p.get_by_role('dialog',name='Start next week',exact=True)
 assert d.locator('.start-week-choice input').evaluate_all('(xs)=>xs.length>0&&xs.every(x=>x.checked)')
 for row in d.locator('.start-week-choice').all():
  check=row.locator('input').bounding_box();day=row.locator('.start-week-choice-day').bounding_box();recipe=row.locator('span').first.bounding_box();assert check['x']<recipe['x']<day['x']
 assert d.get_by_role('switch',name='Mark replaced meals as cooked',exact=True).count()==1
 d.get_by_role('switch',name='Mark replaced meals as cooked',exact=True).check();p.screenshot(path='/workspace/work/review120/'+name+'-dialog.png');d.get_by_role('button',name='Close Start next week',exact=True).tap();assert p.evaluate('plan120.raw()')==raw
 # Same all-selected default: preview and the actual operation agree despite mixed saved dates.
 count=p.evaluate('plan120.historyLength()');p.get_by_role('button',name='Start next week',exact=True).tap();d=p.get_by_role('dialog',name='Start next week',exact=True);d.get_by_role('button',name='Start next week →',exact=True).evaluate('(button)=>{button.click();button.click()}')
 assert p.evaluate('plan120.historyLength()')==count+1 and p.evaluate('review120.actual()')==predicted
 after=p.evaluate('plan120.state()');p.locator('#undo').tap();assert_state(p.evaluate('plan120.state()'),baseline);p.locator('#redo').tap();assert_state(p.evaluate('plan120.state()'),after);p.locator('#undo').tap()
 # Selective replacement uses the same preview operation, retaining explicit unchecked meals.
 partial=p.evaluate("review120.preview(['Monday::Meals'])");p.get_by_role('button',name='Start next week',exact=True).tap();d=p.get_by_role('dialog',name='Start next week',exact=True);d.locator('.start-week-choice input').evaluate_all('(xs)=>xs.forEach((x,i)=>x.checked=i===0)');d.get_by_role('switch',name='Mark replaced meals as cooked',exact=True).check();d.get_by_role('button',name='Start next week →',exact=True).tap();assert p.evaluate('review120.actual()')==partial
 assert [m['id'] for m in json.loads(p.evaluate('plan120.state()'))['manual']]==['keep']
 p.locator('#undo').tap();assert_state(p.evaluate('plan120.state()'),baseline)
 p.get_by_role('button',name='Start next week',exact=True).tap();d=p.get_by_role('dialog',name='Start next week',exact=True);d.locator('.start-week-choice input').evaluate_all('(xs)=>xs.forEach(x=>x.checked=false)');d.get_by_role('button',name='Start next week →',exact=True).tap();assert_state(p.evaluate('plan120.state()'),baseline)
 assert not errors,errors;c.close();print('PASS',name,'mixed occurrence dates preserved, mutation-free preview/default and partial parity, colored rows/switch/cancel, single dispatch and complete Undo/Redo',flush=True)


def slot_management(browser,name):
 c,p,errors,prefix=setup_review(browser,name,320)
 p.get_by_role('tab',name='Lunch',exact=True).tap();assert p.get_by_role('tab',name='Lunch',exact=True).get_attribute('aria-selected')=='true';p.get_by_role('tab',name='Dinner',exact=True).tap()
 before=p.evaluate('plan120.state()');tabs=p.locator('.meal-plan-tabs');first=p.get_by_role('tab',name='Dinner',exact=True)
 # A hold opens only on release; rename/reorder drafts cancel together.
 box=first.bounding_box();p.mouse.move(box['x']+20,box['y']+20);p.mouse.down();p.wait_for_timeout(620);assert not p.get_by_role('dialog',name='Rename meal slot',exact=True).count();p.mouse.up()
 d=p.get_by_role('dialog',name='Rename meal slot',exact=True);d.wait_for(state='visible');bounds=d.locator(':scope>div').bounding_box();assert d.locator('.meal-unified-actions button').evaluate_all('(xs)=>xs.every(x=>x.getBoundingClientRect().width>=44)');assert all(button.bounding_box()['x']>=bounds['x'] and button.bounding_box()['x']+button.bounding_box()['width']<=bounds['x']+bounds['width'] for button in d.locator('.meal-unified-actions button').all());assert d.get_by_role('button',name='Delete meal slot',exact=True).is_visible();d.get_by_role('textbox',name='Meal slot name',exact=True).fill('Changed');d.get_by_role('button',name='Move slot right',exact=True).tap();d.get_by_role('button',name='Cancel meal slot changes',exact=True).tap();assert_state(p.evaluate('plan120.state()'),before)
 # Accessible ordering shares stable IDs; saving rename does not change schedules.
 first=p.get_by_role('tab',name='Dinner',exact=True);first.focus();p.keyboard.press('Alt+ArrowRight');assert p.evaluate('review120.groups()')[1]['id']=='original';p.locator('#undo').tap();assert_state(p.evaluate('plan120.state()'),before)
 p.evaluate("review120.manage('original')");d=p.get_by_role('dialog',name='Rename meal slot',exact=True);d.get_by_role('textbox',name='Meal slot name',exact=True).fill('Evening');d.get_by_role('button',name='Save meal slot',exact=True).tap();assert p.get_by_role('tab',name='Evening',exact=True).get_attribute('aria-selected')=='true'
 # Horizontal hold/drag changes only display order and does not open rename.
 p.evaluate('review120.longSlots()');initial=p.evaluate('review120.groups()');button=p.get_by_role('tab',name='Evening',exact=True);box=button.bounding_box();bar=tabs.bounding_box();p.mouse.move(box['x']+20,box['y']+20);p.mouse.down();p.wait_for_timeout(620);p.mouse.move(bar['x']+bar['width']-4,box['y']+20,steps=10);p.wait_for_timeout(350);p.mouse.up();assert not p.get_by_role('dialog',name='Rename meal slot',exact=True).count();assert p.evaluate('review120.groups()')!=initial
 assert p.evaluate("review120.groups().some(p=>p.id==='original'&&p.name==='Evening')")
 tabs.evaluate('(x)=>x.scrollLeft=x.scrollWidth');assert p.locator('.meal-plan-add').bounding_box()['x']<360
 p.reload();p.wait_for_function('window.review120!==undefined');p.evaluate('plan120.home()');assert p.evaluate("review120.groups().some(p=>p.id==='original'&&p.name==='Evening')")
 assert not errors,errors;c.close();print('PASS',name,'hold-release manager, cancel, keyboard/drag ordering with edge scroll, stable selected IDs and reload',flush=True)


def aggregates(browser,name):
 c,p,errors,prefix=setup_review(browser,name);p.evaluate("review120.aggregate('week')")
 assert not p.locator('.meal-plan-tabs,.meal-plan-add').count()
 assert p.locator('.week-selector button').first.bounding_box()['width']<100
 p.evaluate('review120.overviewTask()');task=p.locator('.all-meals-day .make-ahead-reminder').first;assert task.is_visible();row=task.bounding_box();text=task.locator('.make-ahead-task-link').bounding_box();check=task.locator('input').bounding_box();assert row['height']<=max(text['height'],check['height'])+8;parent=task.locator('xpath=..').bounding_box();assert parent['y']+parent['height']-(row['y']+row['height'])<=16
 p.screenshot(path='/workspace/work/review120/'+name+'-overview.png',full_page=True)
 p.evaluate("review120.aggregate('grocery')");assert not p.locator('.meal-plan-tabs,.meal-plan-add,.grocery-week-options').count();checks=p.evaluate('review120.grocery()')
 p.get_by_role('button',name='More grocery options',exact=True).tap();p.get_by_role('button',name='Filter meals',exact=True).tap();d=p.get_by_role('dialog',name='Filter meals',exact=True)
 assert d.get_by_role('checkbox',name='This week',exact=True).is_checked();d.get_by_role('checkbox',name='Next week',exact=True).check();p.get_by_role('button',name='Cancel',exact=True).tap();assert p.locator('.grocery-week-summary').inner_text().startswith('Shopping for 2 weeks')
 # Week choices preserve their previous immediate preference semantics; meal choices cancel.
 assert p.evaluate('review120.grocery()')==checks
 p.get_by_role('button',name='More grocery options',exact=True).tap();p.get_by_role('button',name='Filter meals',exact=True).tap();d=p.get_by_role('dialog',name='Filter meals',exact=True);d.get_by_role('checkbox',name='This week',exact=True).uncheck();d.get_by_role('checkbox',name='Next week',exact=True).uncheck();d.get_by_role('button',name='Save meal selections',exact=True).tap();assert p.locator('.grocery-week-summary').inner_text().startswith('No week selected')
 p.get_by_role('button',name='More grocery options',exact=True).tap();p.get_by_role('button',name='Filter meals',exact=True).tap();d=p.get_by_role('dialog',name='Filter meals',exact=True);d.get_by_role('checkbox',name='This week',exact=True).check();d.get_by_role('checkbox',name='Next week',exact=True).check();p.screenshot(path='/workspace/work/review120/'+name+'-grocery-filter.png');d.get_by_role('button',name='Save meal selections',exact=True).tap()
 p.reload();p.wait_for_function('window.review120!==undefined');p.evaluate("review120.aggregate('grocery')");assert p.locator('.grocery-week-summary').inner_text().startswith('Shopping for 2 weeks') and p.evaluate('review120.grocery()')==checks
 assert not errors,errors;c.close();print('PASS',name,'aggregate selectors removed, compact overview, grocery popup weeks/summary/none/both/reload and check preservation',flush=True)


def recipe_review(browser,name):
 c,p,errors,prefix=setup_review(browser,name);p.evaluate('review120.note(8);review120.longRecipe();review120.viewer(1)')
 assert p.get_by_role('button',name='Keep screen awake',exact=True).is_visible();assert p.locator('.recipe-keep-awake svg path').get_attribute('d').startswith('M9 17')
 p.get_by_role('button',name='Collapse Needs Adjusting note',exact=True).tap();assert p.locator('.recipe-tweaking-note').is_hidden()
 p.get_by_role('button',name='Close recipe',exact=True).tap();p.evaluate('review120.viewer(1)');assert p.locator('.recipe-tweaking-note').is_hidden()
 p.get_by_role('button',name='Close recipe',exact=True).tap();p.evaluate('review120.viewer(8)');assert p.locator('.recipe-tweaking-note').is_visible()
 p.get_by_role('button',name='Close recipe',exact=True).tap();p.reload();p.wait_for_function('window.review120!==undefined');p.evaluate('review120.viewer(1)');assert p.locator('.recipe-tweaking-note').is_hidden()
 # Jump occupies an actual toolbar grid row, above all panes in every geometry.
 for width,height in [(320,800),(740,360)]:
  p.set_viewport_size({'width':width,'height':height})
  for size in ['normal','extra']:
   p.evaluate('s=>review120.scale(s)',size)
   for split in [False,True]:
    mode=p.locator('.recipe-view-mode')
    is_split=p.locator('#recipeViewer').evaluate("x=>x.classList.contains('recipe-split')")
    if is_split!=split:mode.tap()
    p.evaluate('()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)))');p.wait_for_timeout(100)
    if split:p.locator('.recipe-instructions-pane').evaluate('(pane)=>pane.scrollTop=pane.scrollHeight')
    else:p.locator('#recipeViewer').evaluate('(view)=>view.scrollTop=view.scrollHeight')
    p.locator('.recipe-current-step').wait_for(state='visible')
    rect=p.locator('.recipe-current-step').bounding_box();bar=p.locator('.recipe-viewer-bar').bounding_box();panes=p.locator('.recipe-panes').bounding_box()
    assert rect['y']>=bar['y'] and rect['y']+rect['height']<=bar['y']+bar['height']+1,(width,height,size,split,rect,panes)
    assert p.locator('.recipe-current-step').evaluate('(b)=>getComputedStyle(b).position')=='static'
    if split:assert bar['y']+bar['height']<=panes['y']+1
    assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
    p.screenshot(path='/workspace/work/review120/'+name+'-viewer-'+str(width)+'-'+size+'-'+str(split)+'.png')
 p.get_by_role('button',name='Close recipe',exact=True).tap();p.evaluate('review120.viewer(8)')
 assert p.locator('.recipe-original svg').count()==1
 assert not errors,errors;c.close();print('PASS',name,'lightbulb, stable per-ID note collapse/reload and nonoverlapping jump in full/split portrait/landscape with large text',flush=True)

def touch_slots(browser,name):
 c,p,errors,prefix=setup_review(browser,name);p.evaluate('review120.longSlots()');cdp=c.new_cdp_session(p)
 def touch(kind,x=0,y=0):cdp.send('Input.dispatchTouchEvent',{'type':kind,'touchPoints':[] if kind in ['touchEnd','touchCancel'] else [{'x':x,'y':y,'id':1}]})
 bar=p.locator('.meal-plan-tabs');box=p.get_by_role('tab',name='Dinner',exact=True).bounding_box();bounds=bar.bounding_box();before=p.evaluate('review120.groups()')
 touch('touchStart',box['x']+20,box['y']+20);p.wait_for_timeout(620)
 for i in range(1,11):touch('touchMove',box['x']+20+(bounds['x']+bounds['width']-5-box['x']-20)*i/10,box['y']+20);p.wait_for_timeout(16)
 p.wait_for_timeout(250);touch('touchEnd');assert p.evaluate('review120.groups()')!=before and not p.get_by_role('dialog',name='Rename meal slot',exact=True).count()
 # Cancelling a real held touch restores saved order and never opens rename.
 before=p.evaluate('review120.groups()');box=p.get_by_role('tab',name='Dinner',exact=True).bounding_box();touch('touchStart',box['x']+20,box['y']+20);p.wait_for_timeout(620);touch('touchMove',max(bounds['x']+5,box['x']-40),box['y']+20);touch('touchCancel');assert p.evaluate('review120.groups()')==before and not p.get_by_role('dialog',name='Rename meal slot',exact=True).count()
 p.get_by_role('tab',name='Dinner',exact=True).scroll_into_view_if_needed();p.evaluate('()=>new Promise(requestAnimationFrame)');box=p.get_by_role('tab',name='Dinner',exact=True).bounding_box();touch('touchStart',box['x']+20,box['y']+20);p.wait_for_timeout(620);assert not p.get_by_role('dialog',name='Rename meal slot',exact=True).count();touch('touchEnd');p.get_by_role('dialog',name='Rename meal slot',exact=True).get_by_role('button',name='Cancel meal slot changes',exact=True).tap()
 assert not errors,errors;c.close();print('PASS',name,'real touch hold/drag, edge scroll, cancelled drag and no rename/drop activation',flush=True)

def accompaniments_and_footer(browser,name):
 c,p,errors,prefix=setup_review(browser,name)
 assert not p.locator('.plan-meal-card[data-meal-id="8"]').count()
 p.evaluate('review120.independent()');side=p.locator('.plan-meal-card[data-meal-id="8"]');assert side.count()==1 and side.locator(':scope>.meal-actions-toggle').count()==1
 assert not card(p).locator('.plan-linked-names').count()
 baseline=p.evaluate('plan120.state()');side.locator(':scope>.meal-actions-toggle').tap();assert side.locator('.meal-inline-action').count()==6
 side.get_by_role('button',name='Edit recipe',exact=True).tap();p.locator('#cancel').tap();assert_state(p.evaluate('plan120.state()'),baseline)
 p.evaluate('review120.footer()');assert p.locator('.recipe-footer-linked svg').count()==1 and p.locator('.recipe-original svg').count()==1
 assert p.locator('.recipe-needs-tweaking').evaluate('(x)=>getComputedStyle(x).borderTopWidth')=='0px'
 assert p.locator('.recipe-footer-linked').evaluate('(x)=>getComputedStyle(x).textDecorationLine')=='none'
 p.screenshot(path='/workspace/work/review120/'+name+'-footer.png');assert not errors,errors;c.close();print('PASS',name,'linked accompaniment versus independent side controls, occurrence data preservation and compact footer actions',flush=True)


base.HOOK+='''window.followup120={
 seed:()=>{review120.seed();meals.push({id:74,name:'Thai Garlic Pork',cat:'Meals',rotation:true,ingredients:['1 kg pork'],instructions:['Cook pork.'],url:''},{id:75,name:'Thai Khao Soi',cat:'Meals',rotation:true,ingredients:['2 cups noodles'],instructions:['Cook.'],url:''});weekdayCategories.Sunday=['Meals'];weekdayMealOverrides['Sunday::Meals']='72';saveActiveMealPlan();const plan=mealPlans.find(p=>p.id===activePlanId),start=parseCookingLocalDate('2026-11-09');for(const e of getDisplayedWeekdayMeals()){const key=rotationOccurrenceKey({...e,planId:plan.id});plan.rotationCalendar.occurrences[key]=cookingLocalDate(cookingDateInWeek(e.day,start));plan.rotationCalendar.assignedOn[key]='2026-11-09';plan.rotationCalendar.assignedAt[key]='2026-11-09T12:00:00.000Z'}plan.rotationCalendar=rotationCalendarForPlan(plan,getDisplayedWeekdayMeals());const selected=Object.fromEntries(meals.map(m=>[String(m.id),m.ingredients||[]]));localStorage.setItem('mealRotationSelectedIngredientsV1',JSON.stringify(selected));persist();saveActiveMealPlan();render()},
 sources:period=>groceryPeriodSchedules(period).map(s=>({id:s.plan.id,preview:s.preview,entries:s.entries.map(e=>[e.day,e.cat,String(e.meal.id)])})),
 groceries:period=>getGroceryContributions(false,period).map(s=>({id:s.id,day:s.day,plan:s.planId,meal:String(s.mealId),checked:grocerySourceChecked(s),amount:groceryCheckedAmount(s),scale:s.multiplier})),
 seedChecks:()=>{const sources=getGroceryContributions(true);sources.forEach((s,i)=>groceryOccurrenceChecks.checks[s.id]=i%2===0);saveGroceryOccurrenceChecks();const records=Object.fromEntries([...getMasterGroceryItems()].map(([key,line])=>[groceryTextKey(line),'Custom '+line.line]));localStorage.setItem(GROCERY_TEXT_OVERRIDES_KEY,JSON.stringify(records))},
 wording:()=>[...getMasterGroceryItems().values()].map(groceryDisplayText),
 period:value=>{groceryPeriod=value;localStorage.setItem(GROCERY_PERIOD_KEY,value)},
 badDates:()=>{const plan=mealPlans.find(p=>p.id===activePlanId);weekdayCategories.Tuesday=['Meals'];weekdayMealOverrides['Tuesday::Meals']='74';saveActiveMealPlan();for(const [day,id,date]of [['Tuesday',74,'2026-11-17'],['Wednesday',71,'2026-11-18']]){const e=getDisplayedWeekdayMeals().find(e=>e.day===day&&e.meal.id===id),key=rotationOccurrenceKey({...e,planId:plan.id});plan.rotationCalendar.occurrences[key]=date;plan.rotationCalendar.assignedOn[key]='2026-11-15';plan.rotationCalendar.assignedAt[key]='2026-11-15T10:00:00.000Z';plan.cycleSlotChoices[weekdaySlotKey(day,e.cat)]={...plan.cycleSlotChoices[weekdaySlotKey(day,e.cat)],mealId:String(id),parentId:'',skipReplacement:true};}plan.rotationCalendar=rotationCalendarForPlan(plan,getDisplayedWeekdayMeals());saveActiveMealPlan(false);persist();renderList({readOnly:true})},
 repair:()=>{legacyLocalDatesChecked=false;repairLegacyCurrentPlanDates();renderList({readOnly:true})},
 dates:()=>mealPlans.map(plan=>({id:plan.id,calendar:plan.rotationCalendar,repairs:plan.occurrenceDateRepairsV1})),
 ambiguousFuture:()=>{const plan=mealPlans.find(p=>p.id===activePlanId),e=getDisplayedWeekdayMeals().find(e=>e.day==='Saturday'),key=rotationOccurrenceKey({...e,planId:plan.id});plan.rotationCalendar.occurrences[key]='2026-11-28';plan.rotationCalendar.assignedOn[key]='2026-11-09';saveActiveMealPlan(false)},
 tasks:kind=>{const plan=mealPlans.find(p=>p.id===activePlanId),meal=meals.find(m=>m.id===72);plan.makeAheadChecks={};meal.makeAheadTasks=kind==='none'?[]:[{id:'today',description:'Defrost Sunday meal',daysBefore:0}];makeAheadDisplayPrefs.showMakeAheadReminders=true;makeAheadDisplayPrefs.showCompletedToday=true;persist();renderList({readOnly:true})},
 futureTask:()=>{const meal=meals.find(m=>m.id===74);meal.makeAheadTasks=[{id:'future',description:'Future preparation',daysBefore:1}];persist();renderList({readOnly:true})},
 reminders:value=>{makeAheadDisplayPrefs.showMakeAheadReminders=value;saveMakeAheadDisplayPrefs();renderList({readOnly:true})},
 validate:()=>recipeBulkBackupAPI.validate(recipeBulkBackupAPI.capture()),raw:()=>plan120.state(),progress:()=>JSON.stringify({sessions:cookingSessions,scales:occurrenceScales,recipes:meals.map(m=>[m.id,m.lastCooked,m.makeAheadTasks])}),
 scaleRetained:()=>{const e=getDisplayedWeekdayMeals().find(e=>e.day==='Wednesday'),context={...cookingContext(activePlanId,e.day,e.cat,e.meal,e.linkedTo),scaleGroupId:groupIdentity(e.cat,true)};occurrenceScales.occurrences[scaleOccurrenceKey(context)]={context,multiplier:2};writeOccurrenceScales(occurrenceScales)},
 skip:day=>skipScheduledMeal(day,'Meals',getDisplayedWeekdayMeals().find(e=>e.day===day).meal),
 render:()=>renderList({readOnly:true})
};'''

def setup_followup(browser,name,width=360):
 c,p,errors,prefix=base.setup(browser,name,width);p.clock.set_fixed_time(datetime(2026,11,15,12,tzinfo=timezone.utc));p.evaluate('followup120.seed()');return c,p,errors,prefix

def expanded_card(p,day):
 row=card(p,day);button=row.get_by_role('button',name='Meal actions for ',exact=False).first
 if button.get_attribute('aria-expanded')=='false':button.tap()
 return row

def renewed_controls(browser,name):
 c,p,errors,prefix=setup_followup(browser,name,320);p.locator('#settings').tap();p.locator('[data-settings-group=display]>summary').tap()
 manual=p.get_by_role('switch',name='Enable manual recipe ordering',exact=True);assert manual.count()==1
 for switch in p.locator('input.preference-switch').all():
  assert switch.locator('xpath=..').get_attribute('class')=='preference-switch-control'
 target=p.get_by_role('switch',name='Show cooking times',exact=True);thumb=target.locator('xpath=..').locator('.preference-switch-thumb');before=thumb.bounding_box();target.check();p.wait_for_timeout(160);after=thumb.bounding_box();assert abs(after['x']-before['x'])>=14
 target.focus();assert thumb.is_visible();p.screenshot(path='/workspace/work/renew120/'+name+'-switches.png')
 assert not target.locator('xpath=ancestor::fieldset').get_by_role('switch',name='Show Make Ahead Reminders',exact=True).count()
 p.get_by_role('button',name='Cancel settings',exact=True).tap()
 tabs=p.locator('.meal-plan-tab');assert tabs.first.evaluate('(e)=>getComputedStyle(e).backgroundColor')=='rgb(255, 255, 255)';assert tabs.nth(1).evaluate('(e)=>getComputedStyle(e).backgroundColor')!='rgb(255, 255, 255)'
 for view in ['meals','week']:
  if view=='week':p.evaluate("review120.aggregate('week')")
  selector=p.locator('.week-selector');first=selector.get_by_role('button',name='This week',exact=True);second=selector.get_by_role('button',name='Next week',exact=True)
  assert first.evaluate('(e)=>getComputedStyle(e).fontWeight')=='600';assert second.evaluate('(e)=>getComputedStyle(e).fontWeight')=='400'
  p.screenshot(path='/workspace/work/renew120/'+name+'-'+view+'-buttons.png')
 assert not errors,errors;c.close();print('PASS',name,'real switch thumbs, manual-order semantics, separate reminders, recognizable tabs and both week-button states',flush=True)

def renewed_todo(browser,name):
 c,p,errors,prefix=setup_followup(browser,name);p.evaluate("followup120.tasks('today')")
 assert not p.locator('.plan-meal-card .make-ahead-reminder').count();section=p.locator('#todaysTodo');assert section.is_visible();section.get_by_role('button',name='Collapse to-do tasks',exact=True).tap();assert section.locator('#todoTaskItems').is_hidden();section.get_by_role('button',name='Expand to-do tasks',exact=True).tap()
 expanded_card(p,'Sunday');p.evaluate('scrollTo(0,0)');assert not p.locator('.plan-meal-card .make-ahead-reminder').count();p.screenshot(path='/workspace/work/renew120/'+name+'-todo.png')
 for checkbox in section.locator('input[type=checkbox]').all():
  if not checkbox.is_checked():checkbox.click()
 assert not p.locator('#todaysTodo').count()
 p.evaluate("followup120.tasks('none');followup120.futureTask()");assert not p.locator('#todaysTodo').count()
 p.evaluate("followup120.tasks('today');followup120.reminders(false)");expanded_card(p,'Sunday');assert not p.locator('#todaysTodo,.plan-meal-card .make-ahead-reminder').count()
 assert not errors,errors;c.close();print('PASS',name,'separate collapsible due-today section, completion removes header/eye/spacing, future isolation and reminder off',flush=True)

def renewed_expansion(browser,name):
 c,p,errors,prefix=setup_followup(browser,name);row=expanded_card(p,'Sunday');p.evaluate('scrollTo(0,document.body.scrollHeight)');p.wait_for_timeout(50);position=p.evaluate('scrollY');row.locator('[data-recipe-favorite]').tap();p.wait_for_function("document.querySelector('.plan-meal-card[data-schedule-day=Sunday]').classList.contains('plan-card-expanded')")
 assert not card(p,'Saturday').evaluate("e=>e.classList.contains('plan-card-expanded')");p.wait_for_function('(y)=>Math.abs(scrollY-y)<3',arg=position)
 for action,dialog,close in [('Choose a different meal',"Choose Sunday's meal",'Cancel'),('Edit groceries','Edit groceries','Cancel'),('Add or edit sides','Sides for Another alternative','Close sides')]:
  row=card(p,'Sunday');row.get_by_role('button',name=action,exact=True).tap();p.get_by_role('dialog',name=dialog,exact=True).get_by_role('button',name=close,exact=True).tap();assert row.evaluate("e=>e.classList.contains('plan-card-expanded')")
 row.get_by_role('button',name='Edit recipe',exact=True).tap();p.locator('#cancel').tap();assert card(p,'Sunday').evaluate("e=>e.classList.contains('plan-card-expanded')")
 row=card(p,'Sunday');row.get_by_role('button',name='Edit last cooked date for Another alternative',exact=True).tap();p.get_by_role('button',name='Cancel',exact=True).last.tap();assert card(p,'Sunday').evaluate("e=>e.classList.contains('plan-card-expanded')")
 card(p,'Sunday').get_by_role('button',name='Edit groceries',exact=True).tap();d=p.get_by_role('dialog',name='Edit groceries',exact=True);d.get_by_role('textbox',name='New recipe ingredient',exact=True).fill('Salt');d.get_by_role('button',name='Add',exact=True).tap();d.get_by_role('button',name='Save',exact=True).tap();assert card(p,'Sunday').evaluate("e=>e.classList.contains('plan-card-expanded')")
 card(p,'Sunday').get_by_role('button',name='Add or edit sides',exact=True).tap();d=p.get_by_role('dialog').last;d.get_by_role('textbox',name='Side name',exact=True).fill('Steamed vegetables');d.get_by_role('button',name='Save sides',exact=True).tap();assert card(p,'Sunday').evaluate("e=>e.classList.contains('plan-card-expanded')")
 card(p,'Sunday').get_by_role('button',name='Edit last cooked date for Another alternative',exact=True).tap();d=p.get_by_role('dialog',name='Edit last cooked date',exact=True);d.get_by_label('Choose last cooked date',exact=True).fill('2026-11-13');d.get_by_role('button',name='Save',exact=True).tap();assert card(p,'Sunday').evaluate("e=>e.classList.contains('plan-card-expanded')")
 card(p,'Sunday').get_by_role('button',name='Edit recipe',exact=True).tap();p.get_by_role('button',name='Edit meal name',exact=True).tap();p.locator('#name').fill('Another alternative revised');p.locator('#save').tap();assert card(p,'Sunday').evaluate("e=>e.classList.contains('plan-card-expanded')")
 p.screenshot(path='/workspace/work/renew120/'+name+'-sunday-expanded.png')
 card(p,'Sunday').get_by_role('button',name='Use next recipe',exact=True).tap();p.wait_for_function("!document.querySelector('.plan-meal-card[data-schedule-day=Sunday]').classList.contains('plan-card-expanded')");assert not card(p,'Saturday').evaluate("e=>e.classList.contains('plan-card-expanded')")
 row=expanded_card(p,'Sunday');row.get_by_role('button',name='Leave this meal empty',exact=True).tap();assert not card(p,'Sunday').evaluate("e=>e.classList.contains('plan-card-expanded')");row=expanded_card(p,'Sunday');row.get_by_role('button',name='Restore meal',exact=True).tap();assert not card(p,'Sunday').evaluate("e=>e.classList.contains('plan-card-expanded')")
 assert not errors,errors;c.close();print('PASS',name,'Sunday stable identity/scroll, favorite/date/edit save and cancellation, planning completion and empty/resume lifecycle',flush=True)

def renewed_weeks(browser,name):
 c,p,errors,prefix=setup_followup(browser,name);p.evaluate('followup120.badDates();followup120.seedChecks()');progress=p.evaluate('followup120.progress()');p.evaluate('followup120.ambiguousFuture()');future=p.evaluate('followup120.dates()')[0]['calendar']['occurrences'];p.evaluate('followup120.repair()');dates=p.evaluate('followup120.dates()')[0]
 assert dates['repairs'] and card(p,'Tuesday').get_attribute('data-date')=='2026-11-10' and card(p,'Wednesday').get_attribute('data-date')=='2026-11-11';assert card(p,'Saturday').get_attribute('data-date')=='2026-11-28';assert p.evaluate('followup120.progress()')==progress
 p.evaluate("followup120.period('current')");assert all(text.startswith('Custom ') for text in p.evaluate('followup120.wording()'))
 raw=p.evaluate('plan120.raw()');predicted=p.evaluate('review120.preview()');expected={tuple([row[0],row[1],row[2]]) for row in predicted};sources=p.evaluate("followup120.sources('next')");actual={tuple(row) for source in sources if source['id']=='original' for row in source['entries']};assert actual==expected
 p.get_by_role('button',name='Next week',exact=True).tap();p.screenshot(path='/workspace/work/renew120/'+name+'-next-week.png');p.get_by_role('button',name='This week',exact=True).tap();assert p.evaluate('plan120.raw()')==raw
 p.evaluate("review120.aggregate('grocery')");p.get_by_role('button',name='More grocery options',exact=True).tap();p.get_by_role('button',name='Filter meals',exact=True).tap();d=p.get_by_role('dialog',name='Filter meals',exact=True);d.get_by_role('checkbox',name='This week',exact=True).uncheck();d.get_by_role('checkbox',name='Next week',exact=True).check();p.screenshot(path='/workspace/work/renew120/'+name+'-next-groceries.png');d.get_by_role('button',name='Cancel',exact=True).tap()
 included=set(row['meal'] for row in p.evaluate("followup120.groceries('next')") if row['plan']=='original');assert included==set(row[2] for row in predicted)
 assert p.evaluate("followup120.sources('none')")==[];assert len(p.evaluate("followup120.sources('both')"))==2*len(sources)
 p.evaluate('plan120.home()');before=p.evaluate('plan120.state()');p.get_by_role('button',name='Start next week',exact=True).tap();d=p.get_by_role('dialog',name='Start next week',exact=True);d.get_by_role('button',name='Close Start next week',exact=True).tap();assert_state(p.evaluate('plan120.state()'),before)
 p.get_by_role('button',name='Start next week',exact=True).tap();p.get_by_role('dialog',name='Start next week',exact=True).get_by_role('button',name='Start next week →',exact=True).tap();assert p.evaluate('review120.actual()')==predicted;after=p.evaluate('plan120.state()');p.locator('#undo').tap();assert_state(p.evaluate('plan120.state()'),before);p.locator('#redo').tap();assert_state(p.evaluate('plan120.state()'),after)
 p.locator('#undo').tap();p.evaluate('followup120.scaleRetained();followup120.seedChecks()');retained=[row for row in p.evaluate("followup120.groceries('current')") if row['day']=='Wednesday'];assert retained and all(row['scale']==2 for row in retained)
 partial=p.evaluate("review120.preview(['Monday::Meals'])");p.get_by_role('button',name='Start next week',exact=True).tap();d=p.get_by_role('dialog',name='Start next week',exact=True);d.locator('.start-week-choice input').evaluate_all('(xs)=>xs.forEach((x,i)=>x.checked=i===0)');d.get_by_role('button',name='Start next week →',exact=True).tap();assert p.evaluate('review120.actual()')==partial
 carried=[row for row in p.evaluate("followup120.groceries('current')") if row['day']=='Wednesday'];assert [(r['meal'],r['checked'],r['amount'],r['scale']) for r in carried]==[(r['meal'],r['checked'],r['amount'],r['scale']) for r in retained]
 assert card(p,'Saturday').get_attribute('data-date')=='2026-11-28'
 p.evaluate('followup120.validate()');p.reload();p.wait_for_function('window.followup120!==undefined');p.evaluate('plan120.home()');assert p.evaluate('review120.actual()')==partial,(p.evaluate('review120.actual()'),partial);assert not errors,errors
 if prefix:assert p.evaluate("localStorage.getItem('mealRotationDataV1')")=='WORKING SENTINEL'
 c.close();print('PASS',name,'evidenced date repair/ambiguous-date guard/history, next-plan grocery parity, filters, reload, cancellation and Undo/Redo',flush=True)

if __name__=='__main__':
 with sync_playwright() as pw:
  browser=pw.chromium.launch(args=['--no-sandbox'])
  for name in ['index.html','meal-rotation-test.html']:
   renewed_controls(browser,name);touch_slots(browser,name);slot_management(browser,name);renewed_todo(browser,name);renewed_expansion(browser,name);renewed_weeks(browser,name)
  browser.close()
