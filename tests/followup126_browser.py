"""Only issue 126's authorized phone follow-up; disposable regular/test origins."""
import json
from pathlib import Path
from datetime import datetime, timezone
from playwright.sync_api import sync_playwright
import batch1_ideas_browser as fixture
fixture.HOOK+='''window.follow126={
 seed:()=>{
 expandedPlanCards.clear();localStorage.setItem(GROCERY_TEXT_OVERRIDES_KEY,'{}');saveManualGroceryItems([]);restoringRotationCalendars=true;cats=['Rice','Potatoes','Vegetables','Sides'];active='Rice';startWeekday='Tuesday';localStorage.setItem('mealRotationStartWeekdayV1','Tuesday');manualRecipeOrdering=false;
 const names=['Chicken Curry','Chili-Garlic Broth Bowls','Thai Garlic Pork','Thai Red Curry Chicken','Crying Tiger'],dates=['2026-11-10',null,'2026-10-15','2026-10-20','2026-10-27'];meals=names.map((name,i)=>({id:i+1,name,cat:'Rice',rotation:true,recipeStatus:'rotation',ingredients:['1 cup rice','1 lb chicken'],url:'',instructions:[{type:'step',text:'Cook the rice and chicken.'}],groceryDefaultAll:true,...(dates[i]?{lastCooked:dates[i]+'T12:00:00'}:{})}));
 meals.push({id:10,name:'Golden roast potatoes with rosemary and garlic for the whole family',cat:'Potatoes',rotation:true,recipeStatus:'rotation',ingredients:['1 lb potatoes'],groceryDefaultAll:true},{id:11,name:'Creamy mashed potatoes',cat:'Potatoes',rotation:true,recipeStatus:'rotation',ingredients:['2 lb potatoes'],groceryDefaultAll:true},{id:12,name:'Green vegetables',cat:'Vegetables',rotation:true,recipeStatus:'rotation',ingredients:['1 cup peas'],groceryDefaultAll:true,url:''});
 mealPlans=[{id:'original',name:'Dinner',mealPlanWeekStartV1:'2026-11-17',weekdayCategories:{Tuesday:['Rice']},weekdayMealOverrides:{'Tuesday::Rice':'3'},cycleSlotChoices:{'Tuesday::Rice':{mealId:'3',parentId:'',substitution:false}},weekdayRecipeFilters:{},pinnedCats:[]},{id:'hidden',name:'Lunch',mealPlanWeekStartV1:'2026-11-10',weekdayCategories:{Wednesday:['Vegetables']},weekdayMealOverrides:{'Wednesday::Vegetables':'12'},cycleSlotChoices:{'Wednesday::Vegetables':{mealId:'12',parentId:'',retain:true,substitution:true}},weekdayRecipeFilters:{},pinnedCats:[]}];activePlanId='original';weekdayCategories={Tuesday:['Rice']};weekdayMealOverrides={'Tuesday::Rice':'3'};weekdayRecipeFilters={};pinnedCats=[];showMealPlanTabs=false;occurrenceScales={version:1,occurrences:{}};cookingSessions={version:1,occurrences:{}};groceryOccurrenceChecks={version:1,checks:{},quantities:{}};checkedIngredients=new Set();
 for(const p of mealPlans){const entries=getDisplayedWeekdayMealsForPlan(p),calendar=rotationCalendarForPlan(p,entries),anchor=parseCookingLocalDate(p.mealPlanWeekStartV1);calendar.weekStart=p.mealPlanWeekStartV1;for(const e of entries){const key=rotationOccurrenceKey({...e,planId:p.id}),date=cookingLocalDate(cookingDateInWeek(e.day,anchor));calendar.occurrences[key]=date;calendar.assignedOn[key]=date;calendar.assignedAt[key]='2026-11-16T12:00:00.000Z';calendar.slots[rotationCalendarSlot(e)]=date}p.rotationCalendar=calendar}
 for(const m of meals)m.url??='';restoringRotationCalendars=false;saveActiveMealPlan(false);writeOccurrenceScales(occurrenceScales);writeCookingSessions(cookingSessions);saveGroceryOccurrenceChecks();persist();follow126.home();
 },
 state:()=>JSON.stringify({meals,mealPlans,weekdayCategories,weekdayMealOverrides,occurrenceScales,cookingSessions,groceryOccurrenceChecks}),
 home:(week=0)=>{showTop=true;allMealsActive=false;groceryTabActive=false;rotationWeekOffset=week;renderList({readOnly:true})},
 overview:(week=0,tabs=false)=>{showTop=true;allMealsActive=true;groceryTabActive=false;overviewWeekOffset=week;showMealPlanTabs=tabs;renderList({readOnly:true})},
 current:()=>getDisplayedWeekdayMealsForPlan(mealPlans[0]).map(e=>({id:e.meal.id,cat:e.cat,parent:e.linkedTo||'',side:e.servingParentId||'',date:cookingLocalDate(scheduledOccurrenceDate({...e,planId:activePlanId},mealPlans[0].rotationCalendar))})),
 next:()=>{const s=previewMealPlanAdvance();return s.entries.map(e=>({id:e.meal.id,cat:e.cat,parent:e.linkedTo||'',date:cookingLocalDate(scheduledOccurrenceDate({...e,planId:activePlanId},s.plan.rotationCalendar))}))},
 order:()=>masterRecipeOrder('Rice').map(m=>m.id),pool:()=>automaticRecipeCandidates('Rice',[],meals,mealPlans[0]).map(m=>m.id),
 picker:()=>{const e=getDisplayedWeekdayMeals()[0];openWeekdayMealChooser(e.day,e.cat,e.meal)},
 manual:()=>{weekdayMealOverrides['Tuesday::Rice']='3';mealPlans[0].weekdayMealOverrides={...weekdayMealOverrides};mealPlans[0].cycleSlotChoices['Tuesday::Rice']={mealId:'3',parentId:'',substitution:true,retain:true};follow126.home()},
 rules:()=>{const p=mealPlans[0],parent=getDisplayedWeekdayMealsForPlan(p)[0].meal;parent.serveWithEntriesV1=[{id:'fixed10',type:'fixed',recipeId:'10',always:true},{id:'rotate',type:'rotating',groupIds:[groupIdentity('Vegetables',true),groupIdentity('Potatoes',true)],always:true},{id:'simple',type:'simple',name:'Butter',ingredients:[{id:'butter',text:'1 tbsp butter'}],always:true}];parent.linkedMealIds=[10];parent.simpleSides=[{id:'simple',name:'Butter',ingredients:[{id:'butter',text:'1 tbsp butter'}]}];saveActiveMealPlan();persist();reconcileRotatedGroceryChecks(captureGroceryCheckStates(true),[]);follow126.home()},
 sides:()=>{const p=mealPlans[0],e=getDisplayedWeekdayMealsForPlan(p)[0];return servingSides(p,e,getDisplayedWeekdayMealsForPlan(p))},
 grocery:()=>{showTop=true;allMealsActive=false;groceryTabActive=true;groceryPeriod='both';localStorage.setItem(GROCERY_PERIOD_KEY,'both');renderList({readOnly:true})},
 scale:()=>{const e=getDisplayedWeekdayMealsForPlan(mealPlans[0])[0];openSavedMealRecipe(e.meal,cookingContext(activePlanId,e.day,e.cat,e.meal))},close:()=>closeRecipeViewer(),
 viewer:()=>recipeViewer?{id:recipeViewer.mealId,context:recipeViewer.context}:null,
 staleTask:()=>{follow126.home();const plan=mealPlans[0],entry=getDisplayedWeekdayMealsForPlan(plan)[0],date=n=>{const d=new Date();d.setDate(d.getDate()+n);return cookingLocalDate(d)};renderTodayTodo([{plan,entry,key:JSON.stringify([rotationOccurrenceKey({...entry,planId:plan.id}),date(1),'','future']),task:{id:'future',description:'Future task',daysBefore:0},due:date(-1),scheduled:date(1),complete:false}])},
 legacy:()=>{const p=mealPlans[0];weekdayCategories.Tuesday=['Rice','Potatoes'];p.weekdayCategories={...weekdayCategories};weekdayMealOverrides['Tuesday::Potatoes']='10';p.weekdayMealOverrides={...weekdayMealOverrides};p.cycleSlotChoices['Tuesday::Potatoes']={mealId:'10',parentId:'',substitution:true,retain:true};saveActiveMealPlan();persist();follow126.home()},
 advance:()=>advanceMealPlanWeek(),undo:()=>{const s=JSON.parse(history.pop());redoHistory.push(captureHistoryCounterpart(s));restoreState(s)},redo:()=>{const s=JSON.parse(redoHistory.pop());history.push(captureHistoryCounterpart(s));restoreState(s)},
 editor:()=>openEditor(getDisplayedWeekdayMealsForPlan(mealPlans[0])[0].meal.id,false,captureMealEditorOrigin()),settings:()=>{showTop=true;topSettingsOpen=true;renderMenu()},backup:()=>{const b=recipeBulkBackupAPI.capture();recipeBulkBackupAPI.validate(b);return b}
};'''
# Issue 127: Add side is one dialog (search/new name, Mix it up) and card side edits save as made.
def open_sides(scope):
 scope.locator('.serving-sides-box').first.wait_for()
def open_add(p,scope):
 if not p.locator('.serving-add-dialog').count():scope.get_by_role('button',name='Add side',exact=True).click()
def add_simple(p,scope,name):
 open_add(p,scope);d=p.locator('.serving-add-dialog');d.get_by_role('searchbox').fill(name);d.get_by_role('button',name='Add selected side',exact=True).click();p.wait_for_timeout(250);open_side(scope.locator('.inline-side-row').last)
def open_side(row):
 if not row.locator('.inline-side-body').count():row.get_by_role('button',name='Side actions',exact=False).click()
def add_recipe(p,scope,text,meal_id):
 open_add(p,scope);d=p.locator('.serving-add-dialog');d.get_by_role('searchbox').fill(text);d.locator('[data-meal-id="%s"]'%meal_id).click();d.get_by_role('button',name='Add selected side',exact=True).click();p.wait_for_timeout(250);open_side(scope.locator('.inline-side-row').last)
OUT=Path('/workspace/work/follow126/screenshots');OUT.mkdir(parents=True,exist_ok=True)
def shot(p,name,label):p.screenshot(path=str(OUT/(name+'-'+label+'.png')),full_page=False)
# Its own checks drove the old Weekly Overview, scale menu and side editor, which the app no longer has; they are covered by
# days_view, part2e_overview, v826_scale_window, v829_side_change and v860_side_ticks. Old version: git history before 2026-12-23.
if __name__=='__main__':
 print('SKIP followup126: fixture for other tests (tests/helper_scripts.txt); run days_view_browser.py or part2e_overview_browser.py for the Menu page')
