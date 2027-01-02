/* Plan-owned composite servings. Optional fields leave legacy links, simple sides,
   independent slots and dated source identities intact until an explicit save. */
function servingRules(meal){
 if(Array.isArray(meal.serveWithEntriesV1))return JSON.parse(JSON.stringify(meal.serveWithEntriesV1));
 return [...new Set((meal.linkedMealIds||[]).map(String))].map(recipeId=>({id:'fixed:'+recipeId,type:'fixed',recipeId,always:true})).concat(copySimpleSides(meal.simpleSides).map(side=>({...side,type:'simple',always:true})));
}
function servingParentKey(plan,entry){return simpleSideOccurrenceKey(plan,entry)}
function servingRuleStateKey(meal,rule){return JSON.stringify([sharedRecipeIdentity(meal),rule.id])}
function chooseServingRule(plan,parent,rule,avoid=[],offset=0){
 if(rule.type==='simple')return {...rule,ingredients:copySimpleSides(rule.ingredients),always:rule.always!==false};
 if(rule.type==='fixed')return {...rule,mealId:String(rule.recipeId),always:rule.always!==false};
 const state=plan.sideRuleStateV1?.[servingRuleStateKey(parent.meal,rule)]||{turn:0,used:{}},groups=rule.groupIds||[],used=JSON.parse(JSON.stringify(state.used||{})),projection=offset?{...plan,favoriteRotationScores:JSON.parse(JSON.stringify(plan.favoriteRotationScores||{}))}:plan;let last=state.lastMealId;
 for(let step=0;step<=offset;step++){const groupId=groups[((state.turn||0)+step)%groups.length],cat=sequenceGroup(groupId);if(!cat)return {...rule,unavailable:'Choose a replacement for this side group',always:rule.always!==false};
  const rotates=groupUsesRotation(cat),candidates=(rotates?automaticRecipeCandidates(cat,[],meals,projection):masterRecipeOrder(cat)).filter(m=>sharedRecipeIdentity(m)!==sharedRecipeIdentity(parent.meal)&&!avoid.includes(String(m.id))&&!(rule.excludeIds||[]).includes(String(m.id))),pool=candidates.length>1?candidates.filter(m=>String(m.id)!==String(last)):candidates,prior=used[groupId]||[],weighted=candidates.some(m=>m.favorite===true),next=weighted?pool[0]:(pool.find(m=>!prior.includes(String(m.id)))||pool[0]);
  if(step===offset)return {...rule,...(next?{mealId:String(next.id),chosenGroupId:groupId}:{unavailable:'No eligible side recipes in '+cat}),always:rule.always!==false};
  if(next){last=String(next.id);used[groupId]=[...(pool.every(m=>prior.includes(String(m.id)))?[]:prior),String(next.id)];if(rotates)advanceFavoriteRotation(projection,cat,next)}
 }
}

function servingSides(plan,parent,entries=null){
 const key=servingParentKey(plan,parent),saved=plan.servingSidesV1?.[key];if(Array.isArray(saved))return JSON.parse(JSON.stringify(saved));if(parent.servingSideChoices)return JSON.parse(JSON.stringify(parent.servingSideChoices));
 const siblings=(entries||[]).filter(e=>!e.linkedTo&&!e.servingParentId&&sharedRecipeIdentity(e.meal)===sharedRecipeIdentity(parent.meal)),offset=Math.max(0,siblings.findIndex(e=>e.day===parent.day&&e.cat===parent.cat&&String(e.meal.id)===String(parent.meal.id))),rules=servingRules(parent.meal),reserved=rules.filter(r=>r.type==='fixed').map(r=>String(r.recipeId)),sides=[];for(const rule of rules){const chosen=chooseServingRule(plan,parent,rule,reserved,offset);sides.push(chosen);if(chosen.mealId&&rule.type==='rotating')reserved.push(String(chosen.mealId))}
 // Existing automatic/independently chosen Sides slots keep their own provenance.
 for(const side of sides)if(side.mealId){const existing=entries?.find(e=>e.day===parent.day&&String(e.meal.id)===side.mealId&&(String(e.linkedTo||'')===String(parent.meal.id)||!e.linkedTo));if(existing){side.sourceCat=existing.cat;side.sourceParentId=String(existing.linkedTo||'');side.independent=!!existing.scheduledSlot}}
 // Authored simple-side overrides, including explicit empty arrays, remain authoritative.
 if(Object.hasOwn(plan.simpleSideOccurrences||{},key)){const simple=copySimpleSides(plan.simpleSideOccurrences[key]);return sides.filter(s=>s.type!=='simple').concat(simple.map(side=>({...side,type:'simple',always:rules.some(rule=>rule.id===side.id)})))}
 return sides;
}
function applyServingAccompaniments(plan,entries){
 if(!plan.servingSidesV1&&!entries.some(e=>Array.isArray(e.meal.serveWithEntriesV1)))return entries;
 let result=[...entries];const parents=entries.filter(e=>!e.linkedTo&&!pairedMainGroup(plan,e.day,e.cat));
 for(const parent of parents){const hasSnapshot=Object.hasOwn(plan.servingSidesV1||{},servingParentKey(plan,parent));if(!hasSnapshot&&!Array.isArray(parent.meal.serveWithEntriesV1))continue;
  const sides=servingSides(plan,parent,entries);parent.servingSideChoices=sides;const allowed=new Set(sides.filter(s=>s.type!=='simple'&&s.mealId).map(s=>s.mealId));
  result=result.filter(e=>String(e.linkedTo||'')!==String(parent.meal.id)||e.day!==parent.day||allowed.has(String(e.meal.id))||e.scheduledSlot&&manualWeekdayMealChoice(plan,e.day,e.cat,e.meal.id));
  for(const side of sides.filter(s=>s.type!=='simple'&&s.mealId)){
   const meal=meals.find(m=>String(m.id)===String(side.mealId));if(!meal)continue;const existing=result.find(e=>e.day===parent.day&&String(e.meal.id)===String(meal.id));
   if(existing){if(String(existing.linkedTo||'')===String(parent.meal.id)||side.legacy){existing.servingParentId=String(parent.meal.id);if(side.sourceOccurrence)existing.sourceOccurrenceIdentity=side.sourceOccurrence;if(side.type==='rotating')existing.servingRuleManaged=true}continue}
   result.push({day:parent.day,cat:side.sourceCat||meal.cat,meal,linkedTo:side.sourceParentId!==undefined?(side.sourceParentId||undefined):parent.meal.id,servingParentId:String(parent.meal.id),servingSideId:side.id,servingRuleManaged:side.type==='rotating',...(side.sourceOccurrence?{sourceOccurrenceIdentity:side.sourceOccurrence}:{}),...(side.legacy?{scheduledSlot:true}:{})});
  }
 }
 return result;
}
function advanceServingRules(plan,entries,selected){
 const affected=new Set(selected.map(e=>rotationOccurrenceKey({...e,planId:plan.id})));
 for(const parent of entries.filter(e=>!e.linkedTo&&affected.has(rotationOccurrenceKey({...e,planId:plan.id})))){
  for(const rule of servingSides(plan,parent,entries).filter(s=>s.type==='rotating')){const key=servingRuleStateKey(parent.meal,rule),prior=plan.sideRuleStateV1?.[key]||{turn:0,used:{}},group=rule.chosenGroupId||(rule.groupIds||[])[prior.turn%(rule.groupIds||[]).length],cat=sequenceGroup(group),pool=cat?automaticRecipeCandidates(cat,[],meals,plan):[],old=prior.used?.[group]||[],used=pool.every(m=>old.includes(String(m.id)))?[]:old;
   if(cat&&rule.mealId&&!rule.independent){const meal=meals.find(m=>String(m.id)===String(rule.mealId));if(meal)advanceFavoriteRotation(plan,cat,meal)}
   plan.sideRuleStateV1={...plan.sideRuleStateV1,[key]:{turn:(prior.turn||0)+1,lastMealId:String(rule.mealId),used:{...prior.used,[group]:[...new Set([...used,String(rule.mealId)])]}}};
  }
 }
}
function validateServingSides(parent,sides){
 const seen=new Set(),graph=new Map(meals.map(m=>[String(m.id),(m.linkedMealIds||[]).map(String)]));
 for(const side of sides){if(!side.id||seen.has(side.id)||!['fixed','rotating','simple'].includes(side.type))throw Error('Choose distinct valid sides.');seen.add(side.id);
  if(side.type==='simple'){validateSimpleSides([{id:side.id,name:side.name,ingredients:side.ingredients||[]}]);continue}
  if(side.type==='rotating'&&(!side.groupIds?.length||side.groupIds.some(id=>!sequenceGroup(id))))throw Error('Choose existing side groups.');
  const id=String(side.mealId||side.recipeId||'');if(!meals.some(m=>String(m.id)===id))throw Error('Choose an existing side recipe.');if(id===String(parent.id)||sharedRecipeIdentity(meals.find(m=>String(m.id)===id))===sharedRecipeIdentity(parent))throw Error('A recipe cannot be its own side.');
  const visit=(next,path=new Set())=>{if(next===String(parent.id))throw Error('This would create a circular recipe link.');if(path.has(next))return;path.add(next);for(const child of graph.get(next)||[])visit(child,new Set(path))};visit(id);
 }
 const ids=sides.filter(s=>s.type!=='simple').map(s=>String(s.mealId||s.recipeId));if(new Set(ids).size!==ids.length)throw Error('This recipe is already included as a side.');
}
function snapshotOtherServings(parent,ownerKey){
 const identity=sharedRecipeIdentity(parent),sources=mealPlans.map(plan=>({plan,entries:getDisplayedWeekdayMealsForPlan(plan)})).concat(previewNextWeekPlans());
 for(const {plan,entries}of sources)for(const entry of entries)if(!entry.linkedTo&&sharedRecipeIdentity(entry.meal)===identity){const key=servingParentKey(plan,entry);if(key===ownerKey)continue;const actual=mealPlans.find(p=>p.id===plan.id);if(!Object.hasOwn(actual.servingSidesV1||{},key))actual.servingSidesV1={...actual.servingSidesV1,[key]:servingSides(plan,entry,entries)}}
}
function servingTransaction(mutate){
 if(recipeBulkBusy||groceryCheckStorageInvalid||cookingStorageInvalid||scaleStorageInvalid)throw Error('Saved progress could not be read. No side was changed.');
 const memory={meals,mealPlans,weekdayCategories,weekdayMealOverrides,weekdayRecipeFilters,cookingSessions,occurrenceScales,groceryOccurrenceChecks,signature:cookingScheduleSignature,linked:previouslyActiveLinkedIds,recipeStates:new Map(cookingRecipeStates)},before=JSON.parse(captureState()),planned=localStorage.getItem(PLANNED_MEALS_KEY),raw=JSON.parse(JSON.stringify({sessions:cookingSessions,scales:occurrenceScales})),storage=recipeBulkBackupAPI.capture();recipeBulkBackupAPI.validate(storage);recipeBulkBusy=true;
 try{bulkRecipeStorageDraft=new Map(Object.entries(storage));meals=JSON.parse(JSON.stringify(meals));mealPlans=JSON.parse(JSON.stringify(mealPlans));weekdayCategories=JSON.parse(JSON.stringify(weekdayCategories));weekdayMealOverrides={...weekdayMealOverrides};weekdayRecipeFilters=JSON.parse(JSON.stringify(weekdayRecipeFilters));cookingSessions=JSON.parse(JSON.stringify(cookingSessions));occurrenceScales=JSON.parse(JSON.stringify(occurrenceScales));groceryOccurrenceChecks=JSON.parse(JSON.stringify(groceryOccurrenceChecks));previouslyActiveLinkedIds=new Set(previouslyActiveLinkedIds);
  const grocery=captureGroceryCheckStates(true);mutate();if(localStorage.getItem(PLANNED_MEALS_KEY)!==planned)before.plannedMealsUndo=planned;/* S314 */saveActiveMealPlan();persist();reconcileRotatedGroceryChecks(grocery,[]);const proposed=recipeBulkBackupAPI.capture();recipeBulkBackupAPI.validate(proposed);bulkRecipeStorageDraft=null;recipeBulkBackupAPI.restore(proposed,{id:'serving:'+Date.now(),kind:'bulk-edit',ownerId:null,retry:()=>servingTransaction(mutate)});
  const keys=new Set();for(const [old,current]of [[raw.sessions.occurrences,cookingSessions.occurrences],[raw.scales.occurrences,occurrenceScales.occurrences]])for(const key of new Set([...Object.keys(old),...Object.keys(current)]))if(JSON.stringify(old[key])!==JSON.stringify(current[key]))keys.add(key);if(keys.size)before.skippedCookingState={keys:[...keys],sessions:raw.sessions.occurrences,scales:raw.scales.occurrences};snapshot(JSON.stringify(before));
 }catch(error){({meals,mealPlans,weekdayCategories,weekdayMealOverrides,weekdayRecipeFilters,cookingSessions,occurrenceScales,groceryOccurrenceChecks}=memory);cookingScheduleSignature=memory.signature;previouslyActiveLinkedIds=memory.linked;cookingRecipeStates.clear();for(const [key,value]of memory.recipeStates)cookingRecipeStates.set(key,value);throw error}finally{bulkRecipeStorageDraft=null;recipeBulkBusy=false}
}
function saveServingSession(target,sides,baseline){servingTransaction(()=>applyServingSession(target,sides,baseline))}
function applyServingSession(target,sides,baseline){/* runs inside a servingTransaction */
 const actual=mealPlans.find(p=>p.id===target.planId),source=target.week?previewMealPlanAdvance(null,null,target.planId):{plan:actual,entries:getDisplayedWeekdayMealsForPlan(actual)},parent=source.entries.find(e=>simpleSideOccurrenceKey(source.plan,e)===target.key);if(!parent)throw Error('This serving changed. Reopen its sides.');
  if(JSON.stringify(servingSides(source.plan,parent,source.entries))!==baseline)throw Error('These sides changed. Reopen the side editor.');validateServingSides(parent.meal,sides);
  const oldRules=servingRules(parent.meal),rules=sides.filter(s=>s.always).map(side=>{if(side.type==='rotating')return {id:side.id,type:'rotating',groupIds:[...side.groupIds],...mixExtras(side),always:true};if(side.type==='simple')return {id:side.id,type:'simple',name:side.name,ingredients:copySimpleSides(side.ingredients),always:true};return {id:side.id,type:'fixed',recipeId:String(side.mealId||side.recipeId),always:true}});
  if(servingDefinitionSignature(oldRules)!==servingDefinitionSignature(rules)&&meals.some(m=>String(m.id)===String(parent.meal.id)))applyGroupServingRules(parent.meal,sides.filter(s=>s.always!==false))/* v741 (S72): this week's meal and later ones follow, past days keep theirs; same code as Meal Groups */
  actual.servingSidesV1={...actual.servingSidesV1,[target.key]:JSON.parse(JSON.stringify(sides))};actual.simpleSideOccurrences={...actual.simpleSideOccurrences,[target.key]:sides.filter(s=>s.type==='simple').map(({id,name,ingredients})=>({id,name,ingredients}))};
}
// Inline Weekday Setup (2026-11-23): the same save as the day popup, from the dropdown rows. 2+ groups take turns.
function applyDayGroupSequence(day,groups,opts={}){
 const planId=activePlanId,plan=mealPlans.find(p=>p.id===planId),assigned=getDayCategories(day).filter(cat=>cats.includes(cat)),existing=Object.values(plan.alternatingGroupsV1||{}).find(seq=>seq.day===day);
 const legacy=getDisplayedWeekdayMealsForPlan(plan).filter(e=>e.day===day&&!e.linkedTo&&!e.servingParentId&&!pairedMainGroup(plan,day,e.cat)).length>1;if(legacy){openRecurringDayEditor(day);return}
 const leftovers=groups.includes(LEFTOVER_CHOICE);/* v956 (O33) */groups=leftovers?[]:[...new Set(groups)].filter(id=>sequenceGroup(id)&&groupUsesRotation(sequenceGroup(id)));
 const active=existing?existing.groups[existing.position||0]:assigned[0]?groupIdentity(assigned[0],true):null,position=opts.position??Math.max(0,groups.indexOf(active)),onceId=plan.occasionalMeals?.[day]??null;
 const change=()=>{const target=mealPlans.find(p=>p.id===planId);target.alternatingGroupsV1??={};for(const [key,seq]of Object.entries(target.alternatingGroupsV1))if(seq.day===day)delete target.alternatingGroupsV1[key];
  const selected=groups.length?sequenceGroup(groups[Math.min(position,groups.length-1)]):null;
  if(groups.length>1)target.alternatingGroupsV1[day]={day,groups:[...groups],position:Math.min(position,groups.length-1),...(existing?.credits?{credits:{...existing.credits}}:{})};
  weekdayCategories[day]=selected?[selected]:[EMPTY_DAY_ASSIGNMENT];target.weekdayCategories=JSON.parse(JSON.stringify(weekdayCategories));setLeftoverDay(target,day,leftovers);
  if(selected&&onceId&&!assigned.length){const key=weekdaySlotKey(day,selected);target.cycleSlotChoices={...target.cycleSlotChoices,[key]:{mealId:String(onceId),parentId:'',substitution:true,retain:true}};weekdayMealOverrides={...weekdayMealOverrides,[key]:String(onceId)};target.weekdayMealOverrides={...weekdayMealOverrides};if(target.occasionalMeals)delete target.occasionalMeals[day]}
 };
 servingTransaction(opts.wrap?()=>opts.wrap(change):change);
}
function openRecurringDayEditor(day){
 if(!appPlansMeals()){openWeekdayMealChooser(day,null,getDisplayedWeekdayMeals().find(e=>e.day===day&&e.linkedTo==null&&!e.servingParentId)?.meal||null,true);return}/* O38: no groups on days */
 const planId=activePlanId,plan=mealPlans.find(p=>p.id===planId),assigned=getDayCategories(day).filter(cat=>cats.includes(cat)),existing=Object.values(plan.alternatingGroupsV1||{}).find(seq=>seq.day===day),currentEntries=getDisplayedWeekdayMealsForPlan(plan).filter(e=>e.day===day&&!e.linkedTo&&!e.servingParentId&&!pairedMainGroup(plan,day,e.cat)),legacy=currentEntries.length>1;
 const onceId=plan.occasionalMeals?.[day]??null;
 let leftovers=leftoverDays(leftoverLivePlan(planId)).includes(day),groups=existing?[...existing.groups]:assigned.map(cat=>groupIdentity(cat,true)),main=legacy?null:currentEntries[0],position=existing?.position||0,busy=false;const initial=JSON.stringify([groups,position]);
 const d=recipeBulkDialog('Choose '+day+'’s meal groups',null,true),body=document.createElement('div');body.className='recurring-group-choices';const hint=document.createElement('p');hint.className='muted weekday-group-tip';hint.textContent='If you don’t want to schedule a meal on '+day+', leave everything unchecked.';d.panel.append(hint,body);dismissibleTip(d.panel,hint,'weekday-group-choices');/* v744 (S89): closable note */
 const error=document.createElement('p');error.className='recipe-bulk-error';error.setAttribute('role','status');
 function draw(){body.replaceChildren();const shown=masterGroupDisplayOrder().filter(cat=>groupUsesRotation(cat)).map(cat=>groupIdentity(cat,true)),order=[...shown,...groups.filter(id=>!shown.includes(id))];/* v744 (S88): a static list in the master group order; ticking a group never moves it (the turn order is still the order they were ticked) */for(const id of order){const cat=sequenceGroup(id),row=document.createElement('div');row.className='recurring-group-row';const label=document.createElement('label'),check=document.createElement('input');check.type='checkbox';check.checked=groups.includes(id);check.setAttribute('aria-label',cat||'Deleted group');check.onchange=()=>{const active=groups[position];groups=check.checked?[...groups,id]:groups.filter(old=>old!==id);if(groups.length)leftovers=false;position=Math.max(0,groups.indexOf(active));draw()};label.append(check,document.createTextNode(cat||'Deleted group — choose replacement'));if(cat)holdToEdit(row,()=>{d.overlay.style.visibility='hidden';openMasterCategoryEditMenu(cat,null,{parent:{overlay:d.overlay,close:d.close,refresh(){d.overlay.style.visibility='';draw()}}})});/* S344 */row.append(label);body.append(row)}
  if(!legacy){/* v956 (O33): Leftovers stands alone, so ticking it clears the groups */const row=document.createElement('div');row.className='recurring-group-row recurring-leftovers-row';const label=document.createElement('label'),check=document.createElement('input');check.type='checkbox';check.checked=leftovers;check.setAttribute('aria-label',leftoverChoiceLabel());check.onchange=()=>{leftovers=check.checked;if(leftovers){groups=[];position=0}draw()};label.append(check,document.createTextNode(leftoverChoiceLabel()));row.append(label);body.append(row);if(leftovers)requestAnimationFrame(()=>row.scrollIntoView({block:'nearest'}))}}draw();
 let retain=null;if(legacy){const review=document.createElement('fieldset');review.className='legacy-serving-review';const legend=document.createElement('legend');legend.textContent='Review this existing multi-meal day';review.append(legend);const note=document.createElement('p');note.textContent='Choose the main dish. Confirm that the other listed dishes stay with it as sides for this serving; their saved sources, dates and progress are kept.';review.append(note);for(const entry of currentEntries){const row=document.createElement('label'),radio=document.createElement('input');radio.type='radio';radio.name='legacy-main-dish';radio.setAttribute('aria-label','Main dish '+entry.meal.name);radio.onchange=()=>main=entry;row.append(radio,document.createTextNode(entry.meal.name+' · '+entry.cat));review.append(row)}const label=document.createElement('label');retain=document.createElement('input');retain.type='checkbox';retain.setAttribute('aria-label','Keep other listed dishes as sides for this serving');label.append(retain,document.createTextNode('Keep other listed dishes as sides for this serving'));review.append(label);d.panel.append(review)}
 const actions=document.createElement('div');actions.className='meal-unified-actions';const save=document.createElement('button'),cancel=document.createElement('button');save.type=cancel.type='button';setIconButton(save,'save','Save meal groups');setIconButton(cancel,'cancel','Cancel meal groups');cancel.onclick=d.close;
 save.onclick=()=>{if(busy)return;try{if(planId!==activePlanId)throw Error('The active plan changed. Reopen weekday setup.');if(groups.some(id=>!sequenceGroup(id)||!groupUsesRotation(sequenceGroup(id))))throw Error('Choose existing meal groups.');if(legacy&&(!main||!retain.checked))throw Error('Choose the main dish and confirm the listed sides, or cancel to keep the day unchanged.');if(legacy&&!groups.includes(groupIdentity(main.cat,true)))throw Error('Keep the selected main dish’s group in the sequence.');busy=true;
  servingTransaction(()=>{const target=mealPlans.find(p=>p.id===planId);target.alternatingGroupsV1??={};for(const [key,seq]of Object.entries(target.alternatingGroupsV1))if(seq.day===day)delete target.alternatingGroupsV1[key];
   const selected=groups.length?sequenceGroup(groups[legacy?groups.indexOf(groupIdentity(main.cat,true)):Math.min(position,groups.length-1)]):null;
   if(groups.length>1)target.alternatingGroupsV1[day]={day,groups:[...groups],position:legacy?groups.indexOf(groupIdentity(main.cat,true)):Math.min(position,groups.length-1),...(existing?.credits?{credits:{...existing.credits}}:{})};
   if(legacy){const sides=servingSides(target,main,getDisplayedWeekdayMealsForPlan(target)).concat(currentEntries.filter(e=>e!==main).map(entry=>({id:'legacy:'+entry.cat+':'+entry.meal.id,type:'fixed',mealId:String(entry.meal.id),recipeId:String(entry.meal.id),sourceCat:entry.cat,sourceParentId:String(entry.linkedTo||''),sourceOccurrence:groceryOccurrenceIdentity(target,entry),legacy:true,always:false})));target.servingSidesV1={...target.servingSidesV1,[servingParentKey(target,main)]:sides}}
   weekdayCategories[day]=selected?[selected]:[EMPTY_DAY_ASSIGNMENT];target.weekdayCategories=JSON.parse(JSON.stringify(weekdayCategories));setLeftoverDay(target,day,leftovers&&!groups.length);
   // A one-time meal chosen before the day had a group stays this week as that group's meal (one card per day).
   if(selected&&onceId&&!assigned.length){const key=weekdaySlotKey(day,selected);target.cycleSlotChoices={...target.cycleSlotChoices,[key]:{mealId:String(onceId),parentId:'',substitution:true,retain:true}};weekdayMealOverrides={...weekdayMealOverrides,[key]:String(onceId)};target.weekdayMealOverrides={...weekdayMealOverrides};if(target.occasionalMeals)delete target.occasionalMeals[day]}
  });d.close();renderList({readOnly:true});
 }catch(e){error.textContent=e.message}finally{busy=false}};actions.append(save,cancel);d.panel.append(error,actions);
}
function servingTarget(plan,entry,week=rotationWeekOffset){return {planId:plan.id,week,day:entry.day,cat:entry.cat,mealId:String(entry.meal?.id||''),key:entry.meal?servingParentKey(plan,entry):JSON.stringify([plan.id,week,entry.day,entry.cat,'empty'])}}
// Each expanded meal card keeps its Sides view state here (which side is open, which is being renamed). Every change saves as made.
const servingUi=new Map();
// Leaving the page area saves a typed-but-unsaved simple-side name.
async function confirmServingLeave(){for(const ui of servingUi.values())if(ui.dirty)commitServingSession(ui);commitGroupServingDrafts();return true}
function servingSource(target){const plan=mealPlans.find(p=>p.id===target.planId);if(!plan)return null;const source=target.week?previewMealPlanAdvance(null,null,target.planId):{plan,entries:getDisplayedWeekdayMealsForPlan(plan)},parent=source?.entries.find(e=>servingParentKey(source.plan,e)===target.key);return parent?{...source,parent}:null}
/* v647 (her request 2026-12-08): a side with no recipe edits its groceries in the same pop-up as recipe meals (Edit groceries):
   switch + name + pencil rows, Add an ingredient, select all / none, check and X. No 'Recipe and grocery edits save separately' line.
   Items switched off stay on the side but are not added to the shopping list (ingredient.off). */
function openSimpleSideGroceries(side,onSave){
 const original=JSON.stringify(side.ingredients||[]);let items=JSON.parse(original);const name=String(side.name||'').trim()||'this side';
 const overlay=document.createElement('div');overlay.setAttribute('role','dialog');overlay.setAttribute('aria-modal','true');overlay.setAttribute('aria-label','Edit groceries');overlay.className='simple-side-groceries';overlay.style.cssText='position:fixed;inset:0;background:#0008;z-index:10000;display:flex;align-items:center;justify-content:center;padding:16px';
 const box=document.createElement('div');box.style.cssText='background:white;color:#222;border-radius:14px;padding:18px;max-width:520px;width:100%;max-height:80vh;overflow:hidden;display:flex;flex-direction:column;box-shadow:0 8px 30px #0004';
 const title=document.createElement('h3');title.textContent='Edit groceries';title.style.marginTop='0';
 const purpose=document.createElement('p');purpose.className='muted grocery-purpose-note';purpose.textContent='Select which ingredients to automatically add to your shopping list whenever '+name+' is scheduled.';
 const list=document.createElement('div');list.style.cssText='overflow-y:auto;min-height:0;flex:1 1 auto';let boxes=[];
 const render=()=>{const scroll=list.scrollTop;list.replaceChildren();boxes=[];
  for(const item of items){const label=document.createElement('label');label.className='grocery-include-row';label.style.cssText='display:flex;gap:10px;align-items:center;padding:6px 0;border-bottom:1px solid #eee;touch-action:pan-y';
   const cb=document.createElement('input');cb.type='checkbox';cb.setAttribute('role','switch');cb.className='preference-switch grocery-include-switch';cb.setAttribute('aria-label','Include '+item.text);cb.checked=item.off!==true;cb.style.cssText='flex:0 0 auto';cb.onchange=()=>{if(cb.checked)delete item.off;else item.off=true};boxes.push(cb);
   const text=document.createElement('span');text.textContent=item.text;text.style.cssText='flex:1;min-width:0';
   const pencil=document.createElement('button');pencil.type='button';pencil.className='iconbtn grocery-include-edit';setIconButton(pencil,'rename','Edit '+item.text);
   pencil.onclick=async e=>{e.preventDefault();e.stopPropagation();const choice=await editGroceryIngredientDialog(item.text);if(!overlay.isConnected||choice.action==='cancel')return;if(choice.action==='delete'){const at=items.indexOf(item);items=items.filter(x=>x!==item);render();showStagedUndoToast(ingredientToastName(item.text)+' deleted',overlay,()=>{items.splice(Math.min(at,items.length),0,item);render()});return}/* v648: a side has no recipe, so the button deletes */const value=String(choice.value||'').trim();if(value){item.text=value;render()}};
   text.style.cursor='pointer';text.onclick=e=>pencil.onclick(e);/* v817 (S172): no pencil; tapping the name edits, like a scheduled meal */label.append(cb,text);holdToEdit(label,()=>pencil.click());/* S344 */list.append(label)}
  if(typeof decoratePreferenceSwitches==='function')decoratePreferenceSwitches(list);/* v648: same knob switch as everywhere else */list.scrollTop=scroll};
 const addRow=document.createElement('div');addRow.style.cssText='display:flex;gap:8px;align-items:center;padding-top:12px';
 const input=document.createElement('input');input.type='text';input.placeholder='Add an ingredient';input.setAttribute('aria-label','New side ingredient');input.style.cssText='min-width:0;flex:1;padding:10px;border:1px solid #bbb;border-radius:8px;font:inherit';
 const addBtn=document.createElement('button');addBtn.type='button';addBtn.className='smallbtn';addBtn.textContent='Add';
 const add=()=>{const value=input.value.trim();if(!value)return;if(!items.some(x=>x.text.trim().toLowerCase()===value.toLowerCase()))items.push({id:simpleSideId(),text:value});input.value='';render();showNewGroceryRow(list,()=>list.lastElementChild);/* v818 (S175) */input.focus()};
 addBtn.onclick=add;input.addEventListener('keydown',e=>{if(e.key==='Enter'){e.preventDefault();add()}});addRow.append(input,addBtn);
 const actions=document.createElement('div');actions.style.cssText='display:flex;gap:2px;justify-content:flex-start;flex-wrap:nowrap;margin-top:14px;width:100%;flex:0 0 auto';
 const triAll=createTriToggle({className:'smallbtn',scope:list,get:()=>items.map(item=>!item.off),apply:states=>{items.forEach((item,i)=>{if(states[i])delete item.off;else item.off=true});render()}});
 const save=document.createElement('button');save.type='button';save.className='smallbtn';save.innerHTML='<svg viewBox="0 0 24 24" width="25" height="25" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12l4 4L19 6"/></svg>';save.title='Save';save.setAttribute('aria-label','Save');
 const cancel=document.createElement('button');cancel.type='button';cancel.className='smallbtn';cancel.innerHTML='<svg viewBox="0 0 24 24" width="25" height="25" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M18 6 6 18M6 6l12 12"/></svg>';cancel.title='Cancel';cancel.setAttribute('aria-label','Cancel');
 [triAll,save,cancel].forEach(btn=>{btn.style.cssText='border:0;background:transparent;color:inherit;min-width:44px;min-height:44px;display:inline-flex;align-items:center;justify-content:center;padding:7px;cursor:pointer'});actions.append(triAll,save,cancel);actions.style.cssText='display:grid;grid-template-columns:repeat(3,minmax(0,1fr));justify-items:center;align-items:center;margin-top:14px;width:100%;flex:0 0 auto';
 const finish=()=>{overlay.remove();onSave(items.map(item=>({...item,text:item.text.trim()})).filter(item=>item.text))};
 save.onclick=async()=>{if(input.value.trim()&&overlay.isConnected)add();/* v818 (S176): the check adds a typed ingredient without asking */if(JSON.stringify(items)===original){overlay.remove();return}finish()};
 let asking=false;const requestClose=async()=>{if(!input.value.trim()){overlay.remove();return}/* v818 (S176): X closes without asking unless a typed ingredient is not added */if(asking)return;asking=true;try{const keep=await askAddTypedIngredient(input.value.trim());if(!overlay.isConnected||keep===null)return;if(keep){add();finish()}else overlay.remove()}finally{asking=false}};
 cancel.onclick=requestClose;trackGroupPopup(overlay,requestClose,editId===null&&!recipeViewer);/* v840 (O26): Back closes it on the Meals tab too */
 box.append(title,purpose,list,addRow,actions);overlay.append(box);dismissibleTip(box,purpose,'edit-groceries-purpose');const opened=Date.now();overlay.addEventListener('click',e=>{if(e.target===overlay&&Date.now()-opened>650)requestClose()});
 render();document.body.append(overlay);if(typeof fitOneTimeMealViewport==='function')fitOneTimeMealViewport(overlay,box);/* v812: keep the check and X above the phone keyboard */return overlay;
}
function commitServingSession(session){
 if(!session||session.recipeEditor)return true;if(session.groupRow)return commitGroupServingSession(session);const drafts=session.sides.filter(s=>s.type==='simple'&&!String(s.name||'').trim()),saved=session.sides.filter(s=>!drafts.includes(s));
 try{if(JSON.stringify(saved)!==session.baseline)saveServingSession(session.target,saved,session.baseline);return true}
 catch(error){showAppMessage(error.message);return false}
 finally{const source=servingSource(session.target);if(source){const fresh=servingSides(source.plan,source.parent,source.entries),known=new Map(session.sides.map(s=>[s.id,s]));session.baseline=JSON.stringify(fresh);session.sides=fresh.map(side=>{const old=known.get(side.id);if(!old)return side;for(const key of Object.keys(old))delete old[key];return Object.assign(old,side)}).concat(drafts)}session.dirty=drafts.length>0}
}
/* v950 (S3, her ask): every note shows at the top of the screen, with an X at its right end; a swipe up or to either side sends it away too */
function dismissibleToast(toast,close=()=>toast.remove()){
 const x=document.createElement('button');x.type='button';x.className='toast-dismiss';x.setAttribute('aria-label','Dismiss');x.innerHTML='<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="m6 6 12 12M18 6 6 18"/></svg>';x.onclick=e=>{e.preventDefault();e.stopPropagation();close()};toast.append(x);
 let start=null,moved=false,dx=0,dy=0;
 toast.addEventListener('pointerdown',e=>{if(e.button)return;start={x:e.clientX,y:e.clientY,id:e.pointerId};moved=false;dx=dy=0;toast.classList.remove('toast-settling')});
 toast.addEventListener('pointermove',e=>{if(!start||e.pointerId!==start.id)return;dx=e.clientX-start.x;dy=Math.min(0,e.clientY-start.y);if(!moved){if(Math.hypot(dx,dy)<8)return;moved=true;try{toast.setPointerCapture(e.pointerId)}catch(_){}}
  if(Math.abs(dx)>-dy)dy=0;else dx=0;toast.style.translate=dx+'px '+dy+'px';toast.style.opacity=String(Math.max(.3,1-Math.max(Math.abs(dx)/220,-dy/90)))});
 const end=e=>{if(!start||e.pointerId!==start.id)return;start=null;if(!moved)return;if(e.type==='pointerup'&&(Math.abs(dx)>60||dy<-24)){close();return}toast.classList.add('toast-settling');toast.style.translate='';toast.style.opacity=''};
 toast.addEventListener('pointerup',end);toast.addEventListener('pointercancel',end);
 toast.addEventListener('click',e=>{if(moved){moved=false;e.preventDefault();e.stopImmediatePropagation()}},true);/* a swipe that starts on Undo is not a tap on Undo */
}
let servingToastTimer=null;
/* S396 (her ask 2026-12-28 9:05 PM): only a message that says something she can't see shows; the Undo arrow takes the rest back. An older note's Undo no longer fits, so it goes. */
function clearUndoNote(){document.querySelector('.serving-undo-toast')?.remove();clearTimeout(servingToastTimer)}
function showServingUndoToast(message,afterUndo=null,openAction=null,undoBase=null){document.querySelector('.serving-undo-toast')?.remove();clearTimeout(servingToastTimer);const toast=document.createElement('div');toast.className='serving-undo-toast';toast.setAttribute('role','status');const text=document.createElement('span');text.textContent=message;const undo=document.createElement('button');undo.type='button';undo.textContent='Undo';const depth=history.length;undo.onclick=()=>{toast.remove();clearTimeout(servingToastTimer);if(undoBase!==null&&history.length>undoBase&&history.length-undoBase<=3){/* v741 (S65): undo back to where the save started, even if the screen added a step meanwhile */for(let n=0;n<3&&history.length>undoBase;n++)document.getElementById('undo')?.click();afterUndo?.()}else if(history.length===depth){document.getElementById('undo')?.click();afterUndo?.()}};if(openAction){const open=document.createElement('button');open.type='button';open.className='serving-toast-open';open.textContent='Open';open.onclick=()=>{toast.remove();clearTimeout(servingToastTimer);openAction()};toast.append(text,open,undo)}else toast.append(text,undo);undo.classList.add('toast-undo');dismissibleToast(toast,()=>{toast.remove();clearTimeout(servingToastTimer)});document.body.append(toast);toast.inert=false;for(const delay of [0,150,600])setTimeout(()=>{if(toast.isConnected)toast.inert=false},delay);servingToastTimer=setTimeout(()=>toast.remove(),openAction?8000:5000);if(typeof stackAppToasts==='function')stackAppToasts()/* v926: a note already up moves above the Undo toast instead of covering it */}
/* v927 (her pick 2026-12-23): deleting happens at once with Undo. For something deleted inside a window that is not saved yet: Undo puts it back in the window, and the note goes away with the window. */
function showStagedUndoToast(message,owner,restore){showServingUndoToast(message);const toast=document.querySelector('.serving-undo-toast');toast.classList.add('staged-undo-toast');toast.querySelector('.toast-undo').onclick=()=>{toast.remove();clearTimeout(servingToastTimer);if(owner.isConnected)restore()};const watch=setInterval(()=>{if(!toast.isConnected)clearInterval(watch);else if(!owner.isConnected){clearInterval(watch);toast.remove()}},150)}
function servingPersonalButtons(meal){/* v709 (S16): Favorite and Adjust for a side, built like the main card's */
 const current=()=>meals.find(m=>String(m.id)===String(meal.id));
 const make=(label,svg,pressed,run)=>{const b=document.createElement('button');b.type='button';b.className='meal-inline-action inline-personal-action';b.setAttribute('aria-pressed',String(pressed));b.setAttribute('aria-label',label+': '+(meal.name||'recipe'));b.innerHTML=svg;const t=document.createElement('span');t.textContent=label;b.append(t);for(const event of ['pointerdown','pointerup','touchstart','touchend','dblclick'])b.addEventListener(event,e=>e.stopPropagation());b.onclick=e=>{e.preventDefault();e.stopPropagation();keepPlanCardScroll();run()};return b};
 return[make(meal.favorite===true?'Unfavorite':'Favorite',recipeFavoriteButton(meal).innerHTML,meal.favorite===true,()=>{const m=current();if(m)toggleRecipeFavorite(m)}),make('Adjust',needsTweakingIconSvg(),meal.needsTweaking===true,()=>{const m=current();if(m)openNeedsTweaking(m)})];
}
function makeServingButton(label,icon,action){const button=document.createElement('button');button.type='button';button.className='meal-inline-action';setIconButton(button,icon,label);const text=document.createElement('span');text.textContent=label;button.append(text);button.onclick=event=>{event.preventDefault();event.stopPropagation();keepPlanCardScroll();action()};return button}
/* v713 (S24): one setting for every side card on screen */
function sideTipsAnyHidden(){const m=readHiddenTips();return !!(m['side-cleared-note']||m['side-restored-note'])}
function setSideTipsHidden(hide,which){const map=readHiddenTips();if(hide)map[which||'side-always-tip']=true;else{delete map['side-always-tip'];delete map['side-cleared-note'];delete map['side-restored-note']}writeHiddenTips(map);document.querySelectorAll('.side-always-tip').forEach(e=>{e.hidden=!!map['side-always-tip']});if(hide&&which!=='side-always-tip')document.querySelectorAll('.side-state-note[data-kind="'+(which==='side-cleared-note'?'cleared':'restored')+'"]').forEach(e=>e.remove());}
function makeServingIcon(label,icon,action){const button=document.createElement('button');button.type='button';button.className='iconbtn serving-icon-action';setIconButton(button,icon,label);button.onclick=event=>{event.preventDefault();event.stopPropagation();keepPlanCardScroll();action()};return button}
// Rarely used card controls (favorite heart, Needs adjusting, Scale) sit under a "More" button until used once, then stay in view.
const CARD_CONTROLS_USED_KEY='mealRotationCardControlsUsedV1';
function cardControlUsed(key){try{return !!JSON.parse(localStorage.getItem(CARD_CONTROLS_USED_KEY)||'{}')[key]}catch(_){return false}}
function markCardControlUsed(key){if(tourStaging)return;/* only a tutorial picture */try{const used=JSON.parse(localStorage.getItem(CARD_CONTROLS_USED_KEY)||'{}');if(used[key])return;used[key]=1;localStorage.setItem(CARD_CONTROLS_USED_KEY,JSON.stringify(used))}catch(_){}}
/* v1026 (S305): Skip on Next week. A meal on a day without groups is saved for the day itself, not under the recipe's own group, so the skip has to name the day too */
function skipNextWeekMeal(plan,entry){const own=!!entry.occasional||!entry.cat||entry.cat==='@day';applyRecipeBulk([String(entry.meal.id)],{},{mealSelection:{planId:plan.id,week:1,day:entry.day,category:own?null:entry.cat,mealId:String(entry.meal.id),occasional:own,empty:true}})}
function appendSharedMealActions(body,card,plan,entry,preview=false){
 const meal=entry.meal,toggle=planCardDisclosure(card,'Meal actions for '+(meal?.name||'empty meal')),panel=document.createElement('div');panel.className='expanded-meal-actions shared-meal-actions';panel.hidden=true;
 const showHeart=!!meal&&!meal.deletedRecipe&&(meal.favorite===true||cardControlUsed('favorite')),showFlag=!!meal&&!meal.deletedRecipe&&(meal.needsTweaking===true||cardControlUsed('needs')),showScale=!!meal&&(cardControlUsed('scale')||planEntryMultiplier(plan,entry,preview)!==1);
 /* v666: Favorite and Adjust live in the action grid below, not beside the name */
 const target=servingTarget(plan,entry,preview?1:0),uiKey=target.key+'|'+target.week;
 const grid=document.createElement('div');grid.className='shared-meal-action-grid';const personalButtons=()=>{if(!meal||meal.deletedRecipe)return[];const make=(label,svg,pressed,run)=>{const b=document.createElement('button');b.type='button';b.className='meal-inline-action inline-personal-action';b.setAttribute('aria-pressed',String(pressed));b.setAttribute('aria-label',label+': '+(meal.name||'recipe'));b.innerHTML=svg;const t=document.createElement('span');t.textContent=label;b.append(t);for(const event of ['pointerdown','pointerup','touchstart','touchend','dblclick'])b.addEventListener(event,e=>e.stopPropagation());b.onclick=e=>{e.preventDefault();e.stopPropagation();keepPlanCardScroll();run()};return b};const current=()=>meals.find(m=>String(m.id)===String(meal.id));return[...(favoriteApplies(meal)?[make(meal.favorite===true?'Unfavorite':'Favorite',recipeFavoriteButton(meal).innerHTML,meal.favorite===true,()=>{const m=current();if(m)toggleRecipeFavorite(m)})]:[]),make('Adjust',needsTweakingIconSvg(),meal.needsTweaking===true,()=>{const m=current();if(m)openNeedsTweaking(m)})]};/* v666 */const choose=()=>openWeekdayMealChooser(entry.day,entry.cat==='@day'||entry.occasional?null:entry.cat/* v649 */,meal||null,!!entry.occasional||!entry.cat||entry.cat==='@day',{...(preview?{futurePlan:plan}:{}),slotContext:!preview&&entry.temporaryEmpty?emptyWeekSlotContext(plan,entry.day,entry.cat):null,occurrenceKey:meal?simpleSideOccurrenceKey(plan,entry):null,cardIdentity:card.dataset.cardIdentity});
 if(meal?.deletedRecipe){/* v594: a deleted recipe kept on today/past day: Restore (puts it back on this day) and Choose meal */
  const binEntry=typeof deletedRecipes==='function'?deletedRecipes().find(item=>(item.records||[]).some(r=>String(r?.meal?.id)===String(meal.deletedFromId))):null;
  if(!preview&&binEntry)grid.append(makeServingButton('Restore recipe','right',()=>restoreDeletedRecipeToDay(binEntry.id,plan.id,entry.day,entry.cat,card.dataset.cardIdentity)));
  grid.append(makeServingButton('Choose meal','shuffle',choose));panel.append(grid);
  toggle.onclick=event=>{event.preventDefault();event.stopPropagation();togglePlanCard(card,panel.hidden)};card.append(panel);setPlanCardExpanded(card,expandedPlanCards.has(card.dataset.cardIdentity));return}
 if(meal&&meal.leftoversCard){grid.append(makeServingButton('Change meal','shuffle',choose),makeServingButton('Empty day','skip-meal',()=>{if(preview)skipNextWeekMeal(plan,entry);else skipMealOccurrence(plan.id,entry,simpleSideOccurrenceKey(plan,entry))}))}/* v649: Leftovers has no recipe, groceries or size */
 else if(meal?.plannedId)grid.append(...typedPlanButtons(plan.id,meal.plannedId));/* O37: a dinner typed in Plan ahead, shown on Next week */
 else if(meal){/* S409: no Open recipe here; a tap on the name opens it */grid.append(meal.temporaryMeal?makeServingButton('Edit meal','rename',()=>startOneTimeRename(plan,entry)):makeServingButton('Edit recipe','rename',()=>openEditor(meal.id,false,{...captureMealEditorOrigin(),servingTarget:target})),makeServingButton('Change meal','shuffle',choose),makeServingButton('Groceries','grocery',()=>meal.temporaryMeal?openOneTimeGroceries(plan,entry):openTopIngredientChooser(meal,{week:groceryEntryWeek(plan,entry)})),...(meal.temporaryMeal?[makeServingButton('Save as recipe','linespen',()=>saveOneTimeAsRecipe(plan,entry))]:[]),/* v811 (S155) */...(!meal.temporaryMeal&&typeof openAiRecipeMenu==='function'&&(typeof aiFeaturesOn!=='function'||aiFeaturesOn())?[makeServingButton('Ask AI','sparkle',()=>openAiRecipeMenu(meal))]:[]),(/* v741 (S69): this Pause means do not plan this meal this week; it never turns into Resume (a Paused recipe is resumed in Meal Groups) */makeServingButton('Empty day','skip-meal',()=>{if(preview)skipNextWeekMeal(plan,entry);else skipMealOccurrence(plan.id,entry,simpleSideOccurrenceKey(plan,entry))})),...(meal.temporaryMeal?[]:[makeServingButton('Scale','scale',()=>openPlanCardScale(plan,entry,preview)),...personalButtons()]))}
 if(meal&&!meal.deletedRecipe){/* S376 */const trip=tripMealOn(plan.id,cookingLocalDate(scheduledOccurrenceDate({...entry,planId:plan.id},plan.rotationCalendar)),meal.plannedId?'once-plan-'+meal.plannedId:meal.id);if(trip){/* S377 (her marks 2026-12-27 6:29 PM Pacific): Reschedule takes the place of Empty day */const move=makeServingButton('Reschedule','calendar',()=>openTripMealDay(plan.id,trip,meal.temporaryMeal||meal.plannedId?1:planEntryMultiplier(plan,entry,preview))),empty=grid.querySelector('[aria-label="Empty day"]');if(empty)empty.replaceWith(move);else grid.append(move)}}
/* v667: Scale is always shown; the More button is gone. v779 (her 10:31): not on one-time meals *//* v725: Pause and Scale lead the second row, Ask AI ends the first (her order) */
 else{grid.append(makeServingButton('Choose meal','shuffle',choose));if(!appPlansMeals()&&(!entry.cat||entry.cat==='@day'))grid.append(makeServingButton('Suggest meal','dice',()=>openSuggestMeal(plan.id,entry.day,card.dataset.date,preview?1:0,card.dataset.cardIdentity)));/* v1029 (S308) */if(appPlansMeals()&&(!entry.cat||entry.cat==='@day'))grid.append(makeServingButton('Choose meal groups','add',()=>openRecurringDayEditor(entry.day)));const saved=preview?mealPlans.find(p=>p.id===plan.id)?.pendingNextWeekV1?.choices?.[pendingChoiceKey(entry.day,entry.cat)]:null;if(preview&&saved?.empty)grid.append(makeServingButton('Restore meal','restore-meal',()=>applyRecipeBulk([saved.mealId],{},{mealSelection:{planId:plan.id,week:1,day:entry.day,category:entry.cat,mealId:saved.mealId,empty:false}})));else if(!preview&&underlyingSlotMeal(plan,entry.day,entry.cat)&&weekSchedule(plan).slots[temporarySlotKey(entry.day,entry.cat)])grid.append(makeServingButton('Restore meal','restore-meal',()=>resumeWeekSlot(entry.day,entry.cat)));else if(!preview&&entry.cat&&entry.cat!=='@day'&&typeof emptyChoiceRestorable==='function'&&emptyChoiceRestorable(plan,entry.day,entry.cat))grid.append(makeServingButton('Restore meal','restore-meal',()=>restoreEmptyChoice(plan.id,entry.day,entry.cat)))/* v775 (her report 08:45) */}
 if(meal&&card.querySelector('.leftover-also-cook')){/* v956 (O33): these actions are the main meal's, not the extra recipe's above them */const name=document.createElement('div');name.className='leftover-main-actions';name.textContent=meal.name;panel.append(name)}
 panel.append(grid);
 if(meal&&!meal.deletedRecipe&&!meal.leftoversCard&&!meal.temporaryMeal&&typeof pageTip==='function'){/* v839 (O27) */const tip=pageTip('meals-adjust-tip',['Adjust marks a recipe you want to tweak next time, with an optional note. It doesn\u2019t change your plan.'],true);if(tip)panel.append(tip)}
 // The Sides box sits under the main actions: a heading with a plus, then one collapsed row per side.
 // It is built when the card opens (not for every collapsed card) and rebuilt from saved data on each render.
 let fillSides=null;
 if(meal&&!mealInSideGroup(meal)){const box=document.createElement('div');box.className='serving-sides-box sides-edit-mode';
  fillSides=()=>{box.replaceChildren();const source=servingSource(target);if(!source)return;const ui=servingUi.get(uiKey)||{expanded:null,editing:null,autosave:true},sides=servingSides(source.plan,source.parent,source.entries);Object.assign(ui,{target,parent:source.parent.meal,sides,baseline:JSON.stringify(sides),dirty:false});servingUi.set(uiKey,ui);renderServingDraft(box,ui,()=>{keepPlanCardScroll();renderList({readOnly:true})})};
  if(expandedPlanCards.has(card.dataset.cardIdentity))fillSides();else servingUi.delete(uiKey);
  panel.append(box)}
 // Collapsing the card saves a typed side name and forgets which sides were open.
 toggle.onclick=event=>{event.preventDefault();event.stopPropagation();const open=panel.hidden;let saved=false;if(fillSides){if(open)fillSides();else{const ui=servingUi.get(uiKey);if(ui?.dirty){commitServingSession(ui);saved=true}servingUi.delete(uiKey)}}togglePlanCard(card,open);if(saved){keepPlanCardScroll();renderList({readOnly:true})}};card.append(panel);setPlanCardExpanded(card,expandedPlanCards.has(card.dataset.cardIdentity));
}
// v421: every More menu keeps its rows in one stack that is only as wide as its widest row and centered in the popup.
function centerMoreRows(box){const rows=[...box.querySelectorAll(':scope > .more-option-row')];if(!rows.length)return;const list=document.createElement('div');list.className='more-option-list';rows[0].before(list);list.append(...rows)}
function openMoreMealOptions(plan,entry,preview,shown){
 const meal=entry.meal,dialog=compactMealDialog(meal.name||'Meal','More options',{sheet:true});dialog.box.classList.add('meal-options-compact');dialog.box.querySelector('h3')?.classList.add('meal-options-recipe-title');dialog.box.querySelector('button')?.setAttribute('aria-label','Close more options');
 const current=()=>meals.find(m=>String(m.id)===String(meal.id)),heartPath='<path d="M20.8 4.6a5.5 5.5 0 0 0-7.8 0L12 5.7l-1.1-1.1a5.5 5.5 0 0 0-7.8 7.8L12 21l8.8-8.6a5.5 5.5 0 0 0 0-7.8z"/>';
 // Each row shows the same icon the control gets on the card once it has been used, with one short line of explanation.
 const row=(icon,label,note,action)=>{const button=document.createElement('button');button.type='button';button.className='smallbtn meal-full-action meal-option-row more-option-row';button.innerHTML='<svg viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'+icon+'</svg><span class="more-option-text"><span class="more-option-label"></span><span class="more-option-note"></span></span>';button.querySelector('.more-option-label').textContent=label;button.querySelector('.more-option-note').textContent=note;button.onclick=()=>dialog.run(action);dialog.box.append(button)};
 if(!shown.showHeart&&favoriteApplies(meal))row(heartPath,meal.favorite===true?'Remove from favorites':'Add to favorites',meal.favorite===true?'This meal will come up less often in your meal plan.':'Favorites come up more often in your meal plan.',()=>{const m=current();if(m)toggleRecipeFavorite(m)});
 if(!shown.showFlag)row('<circle cx="12" cy="12" r="9"/><path d="M12 7v6m0 4h.01"/>','Needs adjusting','Make a note of what to change next time.',()=>{const m=current();if(m)openNeedsTweaking(m)});
 if(!shown.showScale)row(appIconSvg.scale,'Scale','Adjust the meal size.',()=>openPlanCardScale(plan,entry,preview));
 centerMoreRows(dialog.box);
}
// "Mix it up": checked groups float to the top in the order they were checked.
function servingGroupChecklist(ids){
 const host=document.createElement('div'),hint=document.createElement('p'),list=document.createElement('div');hint.className='muted serving-mix-hint';hint.textContent='A different side each time, from these groups:';list.className='serving-group-checklist';host.append(hint,list);
 const order=[...new Set([...sidePickerGroups().map(cat=>groupIdentity(cat,true)),...ids])];/* S73: fixed order, ticking never moves a row; groups already saved stay listed so they can be unticked */const draw=()=>{list.replaceChildren();for(const id of order){const cat=sequenceGroup(id),label=document.createElement('label');label.className='serving-group-choice';const check=document.createElement('input');check.type='checkbox';check.checked=ids.includes(id);check.onchange=()=>{const i=ids.indexOf(id);if(check.checked&&i<0)ids.push(id);if(!check.checked&&i>=0)ids.splice(i,1);draw()};const name=document.createElement('span');name.textContent=cat||'Deleted group';const count=document.createElement('small'),n=cat?masterRecipeOrder(cat).length:0;count.textContent=n+' '+(n===1?'recipe':'recipes');label.append(check,name,count);list.append(label)}};draw();return host;
}
function servingMixedSide(parent,side,ids,avoid=[],extras={}){if(!ids.length)throw Error('Choose at least one group.');const next={...side,type:'rotating',groupIds:[...ids],...extras},chosen=chooseServingRule(mealPlans.find(p=>p.id===activePlanId),{meal:parent},next,avoid.map(String));/* v829 (S194): never the meal's other sides */if(!chosen.mealId)throw Error(chosen.unavailable||'No eligible side is available.');return chosen}
function servingDialogFooter(d,saveLabel,onSave,onCancel){const error=document.createElement('p');error.className='recipe-bulk-error';error.setAttribute('role','status');const footer=document.createElement('div');footer.className='meal-unified-actions serving-dialog-footer';const save=document.createElement('button'),cancel=document.createElement('button');save.type=cancel.type='button';setIconButton(save,'save',saveLabel);setIconButton(cancel,'cancel','Cancel');save.onclick=()=>{try{onSave()}catch(e){error.textContent=e.message}};cancel.onclick=()=>{d.close();onCancel?.()};footer.append(save,cancel);d.panel.append(error,footer);return error}
function chooseServingGroups(parent,side,onSave,avoid=[]){
 const d=recipeBulkDialog('Mix it up',null,true),ids=[...(side.groupIds||[])];d.panel.classList.add('serving-add-dialog');d.panel.append(servingGroupChecklist(ids));
 servingDialogFooter(d,'Save side groups',()=>{const chosen=servingMixedSide(parent,side,ids,avoid);d.close();Promise.resolve(groupHistorySettled).then(()=>onSave(chosen))});
}
// Groups used for sides (2026-11-19): the built-in Sides group, groups a Serve with rule rotates through,
// groups of fixed side recipes and paired side groups (only ones with recipes). None -> every group.
function derivedSideGroups(){
 const found=new Set(cats.filter(cat=>isBuiltinSides(cat))),addRules=(rules,own=null)=>{/* v935 (S258): a side from the main meal's own group does not turn that group into a sides group */for(const rule of Array.isArray(rules)?rules:[]){if(rule?.type==='rotating')for(const id of rule.groupIds||[]){const cat=sequenceGroup(id);if(cat)found.add(cat)}const id=rule?.type==='fixed'?rule.recipeId:rule?.mealId;const m=id!=null&&meals.find(x=>String(x.id)===String(id));if(m&&cats.includes(m.cat)&&m.cat!==own)found.add(m.cat)}};
 for(const meal of meals){try{addRules(servingRules(meal),meal.cat)}catch(e){}}
 for(const plan of mealPlans){for(const [key,rules]of Object.entries(plan.servingSidesV1||{})){let own=null;try{own=groupNameForIdentity(JSON.parse(key)[4])}catch(e){}addRules(rules,own)}for(const pairs of Object.values(plan.sideGroupPairs||{}))for(const id of Object.keys(pairs||{})){const cat=groupNameForIdentity(id);if(cat)found.add(cat)}}
 return cats.filter(cat=>found.has(cat)&&meals.some(m=>m.cat===cat));
}
// v741 (S74): the group editor's 'Use for sides' switch decides; with no choice made, the groups already used for sides count. Both Add side tabs use this list.
/* v1022 (S301, her ask 2026-12-26 1:11 PM): with no choice made, a group named like a side (Vegetables, Sides, Breads, Appetizers, Desserts) counts too, new or already there.
   Not while it has its own nights: its recipes are then the main meal and keep their Sides box. 'Salads' is left out, it is one of setup's dinner themes. */
function namedLikeSides(name){const text=String(name||'');return /\b(?:sides?|side[ -]?dish(?:es)?|vegetables?|veggies?|veg|breads?|appeti[sz]ers?|desserts?)\b/i.test(text)&&!/\b(?:mains?|dinners?|lunch(?:es)?|breakfasts?|brunch(?:es)?|soups?|stews?|pastas?|curry|curries|casseroles?|stir[ -]?fr(?:y|ies)|sandwich(?:es)?|bowls?|pizzas?|burgers?|sauces?|meals?)\b/i.test(text)}
function sideGroupByName(cat){return namedLikeSides(cat)&&!mealPlans.some(plan=>orderedDays().some(day=>planDayCategories(plan,day).includes(cat)))}
function usesForSides(cat,derived=derivedSideGroups()){const set=sideGroupSetting(cat);return set===null?derived.includes(cat)||sideGroupByName(cat):set}
let sideDerivedMemo=null;
/* v744 (S84): a recipe in a group that is used for sides never shows a Sides box (the saved pairings stay); the derived list is reused for a moment so a screen full of cards does not rescan every recipe */
function mealInSideGroup(meal){if(!meal||!meal.cat)return false;const set=sideGroupSetting(meal.cat);if(set!==null)return set;const now=Date.now();if(!sideDerivedMemo||now-sideDerivedMemo.at>400)sideDerivedMemo={at:now,list:derivedSideGroups()};return sideDerivedMemo.list.includes(meal.cat)||sideGroupByName(meal.cat)}
function sidePickerGroups(){const derived=derivedSideGroups(),groups=cats.filter(cat=>usesForSides(cat,derived)&&meals.some(m=>m.cat===cat));return groups.length?groups:[...cats]}
// Add side: "Choose a side" searches recipes or makes a simple side; "Mix it up" picks groups.
/* v828 (S193) / v829 (S195, her notes 10:38): Change side opens the full side picker. Choose a side = a constant side; Mix it up = a mix from the
   ticked groups (a mix opens on Mix it up with its own groups ticked). The new side takes the old one's place from now on (like the X; past days keep theirs). */
/* v830 (S197): the side object a button was drawn with can be replaced when the card re-draws while a window is open; save to the current one */
/* S344: rename a typed side from the Menu, saved like the meal card's own Rename side */
function renamePlannedSide(plan,entry,side,week){const target=servingTarget(plan,entry,week),source=servingSource(target);if(!source)return;const sides=servingSides(source.plan,source.parent,source.entries),session={target,parent:source.parent.meal,sides,baseline:JSON.stringify(sides),dirty:false,autosave:true};
 openNameDialog('Rename side',side.name||'',value=>{const live=liveSide(session,side);if(live.name===value)return;live.name=value;session.dirty=true;commitServingSession(session);renderList({readOnly:true})})}
function liveSide(session,side){return session.sides.find(s=>s.id===side.id)||side}
/* v933 (D10): a typed side has no recipe id, so its own stable id marks it as skipped for this main meal (same store as recipe sides) */
function simpleSideSkipped(parentId,side,date=null){return typeof linkIsSometimes==='function'&&parentId!=null&&!!side?.id&&sideSkippedOn(parentId,side.id,date)}
/* v936: the week a card's side is skipped for: the shown week of its plan (also when a swap or a late dinner puts the date outside it) */
function sideSkipRange(session){const source=session.target?servingSource(session.target):null,plan=source?.plan||mealPlans.find(p=>p.id===activePlanId);if(!plan)return null;const start=mealPlanWeekStart(plan),end=new Date(start);end.setDate(end.getDate()+6);const days=[cookingLocalDate(start),cookingLocalDate(end),...(source?[planEntryDate(source.plan,source.parent)]:[])].sort();return [days[0],days[days.length-1]]}
/* v936 (her idea 2026-12-23 2:56 PM): Skip side asks for how long, for recipe sides and typed sides */
function openSkipSide(session,name,childId,range,done){
 openSkipChoice(name,range?[session.target?.week?'Just next week':'Just this week',()=>setSideWeekSkips(session.parent.id,childId,[...sideWeekSkips(session.parent.id,childId),range])]:null,()=>setLinkSometimes(session.parent.id,childId,true),done);
}
/* S393: the same window for a side and for a pinned Other meal */
function openSkipChoice(name,week,always,done){
 const d=recipeBulkDialog('Skip '+name,null,true);d.overlay.classList.add('skip-side-dialog');
 const choice=(label,run)=>{const b=document.createElement('button');b.type='button';b.className='smallbtn meal-full-action';b.textContent=label;b.onclick=()=>{d.close();keepPlanCardScroll();run();done()};d.panel.append(b)};
 if(week)choice(...week);
 choice('Until I restore it',always);
 const actions=document.createElement('div');actions.className='meal-unified-actions';const cancel=document.createElement('button');cancel.type='button';setIconButton(cancel,'cancel','Cancel');cancel.onclick=()=>d.close();actions.append(cancel);d.panel.append(actions);
}
function restoreSkippedSide(session,childId,range){setLinkSometimes(session.parent.id,childId,false);if(range)setSideWeekSkips(session.parent.id,childId,sideWeekSkips(session.parent.id,childId).filter(r=>r[1]<range[0]||r[0]>range[1]))}
/* v933 (D10): opens the full-page editor with the side's name and groceries; saving makes the recipe and puts it in the side's place in one step */
function saveSimpleSideAsRecipe(session,side){
 const lines=(side.ingredients||[]).filter(x=>String(x.text||'').trim());
 const own=session.parent.cat,group=[...cats.filter(isBuiltinSides),...sidePickerGroups(),...cats].find(cat=>cat!==own)||own;/* v1022: Sides itself first, now that Desserts and the like count as side groups *//* starts in a side group, never the main meal's own group when there is another */
 return openCreateScheduledRecipe({category:group,side:{id:side.id,parentId:session.parent.id,target:session.groupRow?null:{...session.target},off:lines.filter(x=>x.off===true).map(x=>x.text)}},null,{name:side.name,ingredients:lines.map(x=>x.text)},true);
}
function createRecipeForSide(draft,where){
 servingTransaction(()=>{const source=where.target?servingSource(where.target):null,parent=where.target?source?.parent.meal:meals.find(m=>String(m.id)===String(where.parentId));if(!parent)throw Error('This meal changed. Reopen its sides.');
  const before=where.target?servingSides(source.plan,source.parent,source.entries):groupServingSides(parent),at=before.findIndex(s=>s.id===where.id&&s.type==='simple');if(at<0)throw Error('This side changed. Reopen the meal.');
  const made={};addScheduledRecipeDraft(draft,made);const recipeId=String(made.createdRecipeId);
  {const off=new Set(where.off.map(ingredientKey)),key='mealRotationSelectedIngredientsV1',all=JSON.parse(localStorage.getItem(key)||'{}');for(const copy of mealLinkedCopies(meals.find(m=>String(m.id)===recipeId)))all[String(copy.id)]=(all[String(copy.id)]||[]).filter(line=>!off.has(ingredientKey(line)));localStorage.setItem(key,JSON.stringify(all));stampGroceryWeekChoice(meals.find(m=>String(m.id)===recipeId),where.target?groceryOffsetWeek({id:where.target.planId},where.target.week):undefined)}/* that week's shopping list stays exactly as it was; later weeks follow the master list, like any recipe */
  const sides=before.slice();sides[at]={id:simpleSideId(),type:'fixed',always:before[at].always!==false,mealId:recipeId,recipeId};
  if(where.target)applyServingSession(where.target,sides,JSON.stringify(before));else applyGroupServingRules(parent,sides);
  {const weeks=sideWeekSkips(where.parentId,where.id);if(weeks.length){setSideWeekSkips(where.parentId,where.id,[]);setSideWeekSkips(where.parentId,recipeId,weeks)}}
  if(simpleSideSkipped(where.parentId,{id:where.id})){setLinkSometimes(where.parentId,where.id,false);setLinkSometimes(where.parentId,recipeId,true)}/* a skipped side stays skipped */
 });
}
/* S487: a side with always:false belongs to that week's meal only (the older kinds, kept from a swap or an old multi-meal day, say nothing about it) */
function isOnceSide(side){return side?.always===false&&!side.legacy&&!String(side.id).startsWith('own:')}
/* the week cards ask how often; Meal Groups and the recipe editor have no week, and a one-time meal only comes up once */
function sideWhen(session,once=false){return session.autosave&&session.target&&!session.groupRow&&session.parent?.temporaryMeal!==true&&!/^once-/.test(String(session.parent?.id||''))?{when:{week:!!session.target.week,once}}:{}}
function changeServingSide(session,side,changed){
 const others=session.sides.filter(s=>s!==side&&s.type!=='simple').map(s=>String(s.mealId||s.recipeId)),replace=picked=>{const at=session.sides.findIndex(s=>s.id===side.id);if(at<0)return;/* v830 (S197): by id; the card may have re-drawn (keyboard closing) while the picker was open */session.sides.splice(at,1,picked);if(session.expanded===side.id)session.expanded=picked.id;changed()};
 openAddSideDialog(session.parent,session.target?.day,others,replace,null,{title:'Change side for '+(session.parent.name||'this meal'),save:'Use this side',...(isOnceSide(side)?sideWhen(session,true):{}),preferAvoid:[side.mealId||side.recipeId].filter(Boolean).map(String),...(side.type==='rotating'?{mode:'mix',groupIds:side.groupIds||[],excludeIds:side.excludeIds||[]}:side.type==='fixed'?{mealId:String(side.mealId||side.recipeId)}:{})});
}
function openAddSideDialog(parent,day,exclude,onChoose,onCancel=null,opts={}){/* v760: opts lets Other meals reuse this dialog */
 let once=opts.when?.once===true;/* S487 */let facets={presets:[],tags:[]};const filtered=()=>opts.filter&&(facets.presets.length>0||facets.tags.length>0);/* S440 */const d=recipeBulkDialog(opts.title||'Add a side for '+(parent.name||'this meal'),null,true);d.panel.classList.add('weekday-meal-picker','serving-add-dialog');const forName=document.createElement('p');forName.className='muted serving-add-for';forName.hidden=true;
 const modes=document.createElement('div');modes.className='serving-add-modes';modes.setAttribute('role','tablist');let selected=null,swapOut=null;const tick=!opts.noMix,ticked=new Set(),wholeGroups=new Set(),expanded=new Set(),content=document.createElement('div');content.className='serving-add-content';
 /* v860 (D21, her design 2026-12-19 11:45): no Choose a side / Mix it up switch. Tick boxes on groups and recipes; one tick = always that side,
    a group or several ticks = a different side each time from what is ticked (unticked dishes in a ticked group are left out of this side only). */
 const search=document.createElement('input');search.type='search';search.placeholder=opts.placeholder||'Search recipes or type a side';search.setAttribute('aria-label',search.placeholder);search.className='serving-add-search';search.enterKeyHint='done';
 const results=document.createElement('div');results.className='serving-recipe-picker serving-add-results';
 const usable=m=>!m._scheduledEditorDraft&&String(m.id)!==String(parent.id)&&sharedRecipeIdentity(m)!==sharedRecipeIdentity(parent)&&!exclude.includes(String(m.id));
 const found=()=>allRecipesRows(facets,'az').map(r=>r.meal).filter(m=>usable(m)&&!m.spiceMix&&!m.freezerOf);/* every recipe that fits the filter, also paused and ungrouped ones */
 const rows=()=>{const text=search.value.trim(),lower=text.toLowerCase();if(!text)return filtered()?found().map(meal=>({kind:'recipe',meal})):[];const all=filtered()?found():meals.filter(usable),exact=all.find(m=>String(m.name||'').trim().toLowerCase()===lower),matches=all.filter(m=>m!==exact&&mealMatchesSearch(m,text)).sort((a,b)=>String(a.name).localeCompare(String(b.name)));return [...(exact?[{kind:'recipe',meal:exact}]:[]),{kind:'simple',name:text},...matches.map(meal=>({kind:'recipe',meal}))]};
 const key=row=>row.kind==='simple'?'simple':'recipe:'+row.meal.id,current=()=>{const list=rows();return list.find(row=>key(row)===selected)||(search.value.trim()?list[0]:null)||(selected?.startsWith('recipe:')?{kind:'recipe',meal:meals.find(m=>'recipe:'+m.id===selected)}:null)};
 function recipeRow(meal,label){const button=document.createElement('button');button.type='button';button.className='weekday-meal-choice serving-add-row';button.dataset.mealId=String(meal.id);const name=document.createElement('span');name.textContent=meal.name;button.append(name);if(label){const group=document.createElement('small');group.className='serving-add-group';group.textContent=(meal.cat||'Unassigned')+(filtered()&&meal.cat&&groupHasStatuses(meal.cat)&&recipeStatus(meal)==='up-next'?' · Paused':'');button.append(group)}button.setAttribute('aria-pressed',String(current()?.meal===meal));button.onclick=()=>{selected='recipe:'+meal.id;const restore=keepScroll();draw();restore()};return button}
 const groupEntries=cat=>(groupUsesRotation(cat)?pickerBrowseRecipes(cat,[...ticked].map(id=>meals.find(m=>String(m.id)===id)).filter(m=>m?.cat===cat)):masterRecipeOrder(cat)).filter(usable);
 const browseGroups=()=>{const base=opts.groups?opts.groups():sidePickerGroups(),extra=(opts.groupIds||[]).map(id=>sequenceGroup(id)).filter(cat=>cat&&!base.includes(cat));return [...base,...extra]};
 if(opts.turns){/* O56 */for(const id of opts.turns.groupIds||[]){const cat=sequenceGroup(id);if(!cat)continue;for(const m of groupEntries(cat))ticked.add(String(m.id));wholeGroups.add(cat)}for(const id of opts.turns.mealIds||[])if(meals.some(m=>String(m.id)===id)){ticked.add(id);expanded.add(meals.find(m=>String(m.id)===id).cat)}}
 if(tick){if(opts.mode==='mix'){const out=new Set((opts.excludeIds||[]).map(String));for(const id of opts.groupIds||[]){const cat=sequenceGroup(id);if(!cat)continue;const list=groupEntries(cat).map(m=>String(m.id));for(const r of list)if(!out.has(r))ticked.add(r);if(list.some(r=>out.has(r)))expanded.add(cat);else wholeGroups.add(cat)}}else if(opts.mealId&&meals.some(m=>String(m.id)===String(opts.mealId))){ticked.add(String(opts.mealId));swapOut=String(opts.mealId)}}
 const dropOld=()=>{if(swapOut!==null){ticked.delete(swapOut);swapOut=null}};/* Change side: the first new tick replaces the current side; tick the old one again and they take turns */
 const toggleTick=(id,on)=>{if(on){dropOld();ticked.add(id)}else{if(id===swapOut)swapOut=null;ticked.delete(id)}wholeGroups.delete(meals.find(m=>String(m.id)===id)?.cat);selected=null;const restore=keepScroll();draw();restore()};
 function tickRow(meal,label){const row=document.createElement('label');row.className='serving-tick-row'+(label?' serving-tick-found':'');row.dataset.mealId=String(meal.id);const box=document.createElement('input');box.type='checkbox';box.checked=ticked.has(String(meal.id));box.onchange=()=>toggleTick(String(meal.id),box.checked);const name=document.createElement('span');name.className='serving-tick-name';name.textContent=meal.name;row.append(box,name);if(label){const group=document.createElement('small');group.className='serving-add-group';group.textContent=(meal.cat||'Unassigned')+(filtered()&&meal.cat&&groupHasStatuses(meal.cat)&&recipeStatus(meal)==='up-next'?' · Paused':'');row.append(group)}return row}
 const keepScroll=()=>{const els=[results,content,d.panel,d.overlay,d.panel.parentElement].filter(Boolean),tops=els.map(e=>e.scrollTop);return ()=>els.forEach((e,i)=>{e.scrollTop=tops[i]})};/* v761: picking a recipe keeps the list where it was */
 const searchRow=document.createElement('div'),funnel=document.createElement('button'),setFacets=next=>{facets=next;selected=null;draw();results.scrollTop=0},chooseFacets=()=>openGroupsFacetFilter({now:facets,apply:setFacets});searchRow.className='serving-search-row';funnel.type='button';funnel.className='iconbtn serving-search-filter';funnel.onclick=()=>filtered()?setFacets({presets:[],tags:[]}):chooseFacets();searchRow.append(search,funnel);
 function draw(){
  content.replaceChildren();results.replaceChildren();content.append(opts.filter?searchRow:search,results);const chosen=current();if(opts.filter){const on=filtered();setIconButton(funnel,on?'filter-off':'filter',on?'Turn off filter':'Filter recipes');funnel.setAttribute('aria-pressed',String(on));if(on)results.before(groupsFacetLine({now:facets,n:found().length,change:chooseFacets,off:()=>setFacets({presets:[],tags:[]})}))}
  if(tick&&!opts.several&&ticked.size>1&&typeof pageTip==='function'){const tip=opts.turns?pageTip('other-mix-tip',['If you select more than one meal, they take turns, one each week.'],true):pageTip('side-mix-tip',[once?'If you select more than one side, one of them is picked for you.':'If you select more than one side, the selected sides will take turns each time this meal is scheduled.'],true);if(tip){tip.classList.add('serving-mix-tip');content.prepend(tip)}/* her 12:37: above the search, never on the list's edge */}
  if(search.value.trim()||filtered()){const list=rows();if(!list.length){const none=document.createElement('p');none.className='muted';none.textContent='No recipes match.';results.append(none)}for(const row of list){if(row.kind==='recipe'){results.append(tick?tickRow(row.meal,true):recipeRow(row.meal,true));continue}const button=document.createElement('button');button.type='button';button.className='weekday-meal-choice serving-add-row serving-add-simple';const plus=document.createElementNS('http://www.w3.org/2000/svg','svg');plus.setAttribute('viewBox','0 0 24 24');plus.setAttribute('aria-hidden','true');plus.innerHTML=appIconSvg.add;button.append(plus);const text=document.createElement('span'),title=document.createElement('span'),note=document.createElement('small');title.textContent='Add “'+row.name+'”';note.textContent=opts.simpleNote||'as just a name';text.append(title,note);button.append(text);button.setAttribute('aria-pressed',String(chosen?.kind==='simple'&&!ticked.size));button.onclick=()=>{selected='simple';ticked.clear();draw()};results.append(button)}return}
  for(const cat of (tick?browseGroups():opts.groups?opts.groups():sidePickerGroups())){const entries=tick?groupEntries(cat):(groupUsesRotation(cat)?pickerBrowseRecipes(cat,[chosen?.meal]):masterRecipeOrder(cat)).filter(usable);if(!entries.length)continue;const open=expanded.has(cat)||!tick&&entries.some(m=>chosen?.meal===m),card=document.createElement('div');card.className='master-category-card';card.dataset.group=cat;const toggle=document.createElement('button');toggle.type='button';toggle.className='master-category-title';toggle.setAttribute('aria-expanded',String(open));toggle.setAttribute('aria-label',cat+' ('+entries.length+' recipes)');const arrow=document.createElementNS('http://www.w3.org/2000/svg','svg');arrow.setAttribute('viewBox','0 0 24 24');arrow.setAttribute('aria-hidden','true');arrow.innerHTML='<path d="'+(open?'m6 15 6-6 6 6':'m6 9 6 6 6-6')+'"/>';const name=document.createElement('strong');name.textContent=cat;const count=document.createElement('span');count.className='master-category-count';count.textContent=entries.length+' '+(entries.length===1?'recipe':'recipes');toggle.append(arrow,name,count);toggle.onclick=()=>{if(open)expanded.delete(cat);else expanded.add(cat);if(!tick&&open&&chosen?.meal?.cat===cat)selected=null;const restore=keepScroll();draw();restore();if(!open)requestAnimationFrame(()=>results.querySelector('.master-category-card[data-group="'+CSS.escape(cat)+'"]')?.scrollIntoView({block:'start',behavior:'smooth'}))};/* v761: an opened group scrolls into view */if(tick){const ids=entries.map(m=>String(m.id)),n=ids.filter(id=>ticked.has(id)).length,head=document.createElement('div');head.className='serving-tick-head';const box=document.createElement('input');box.type='checkbox';const all=n===ids.length&&(ids.length>1||wholeGroups.has(cat));/* a group's only recipe ticked by itself is not the whole group */box.checked=all;box.indeterminate=n>0&&!all;box.setAttribute('aria-label','All of '+cat);box.onchange=()=>{if(!all)dropOld();for(const id of ids){if(all)ticked.delete(id);else ticked.add(id)}if(all)wholeGroups.delete(cat);else wholeGroups.add(cat);selected=null;const restore=keepScroll();draw();restore()};name.textContent=cat+' ('+entries.length+')';count.remove();toggle.append(arrow);/* her 12:37: count beside the name, chevron on the far right */head.append(box,toggle);card.append(head);card.classList.toggle('serving-tick-some',box.indeterminate)}else card.append(toggle);if(open){const body=document.createElement('div');body.className='master-category-meals';for(const meal of entries)body.append(tick?tickRow(meal,false):recipeRow(meal,false));card.append(body)}results.append(card)}
  if(!results.childElementCount){const empty=document.createElement('p');empty.className='muted';empty.textContent=opts.empty||'Type a name to find a recipe, or add just a name.';results.append(empty)}
 }
 search.oninput=()=>{selected=null;draw();search.focus({preventScroll:true})};/* typing keeps the ticks */
 const finish=side=>{if(once)side.always=false;opts.check?.(side);d.close();Promise.resolve(groupHistorySettled).then(()=>onChoose(side))};
 const save=()=>{const id=simpleSideId();
  if(tick&&ticked.size&&selected!=='simple'){const picked=[...ticked].map(t=>meals.find(m=>String(m.id)===t)).filter(Boolean);if(!picked.length)throw Error('Choose a '+(opts.noun||'side')+'.');
   if(opts.several&&picked.length>1)return finish({id,type:'several',mealIds:[...new Map(picked.map(m=>[sharedRecipeIdentity(m),String(m.id)])).values()]});
   if(picked.length===1&&!(wholeGroups.has(picked[0].cat)&&groupEntries(picked[0].cat).length===1))/* only a group ticked as a whole stays a group (new recipes join it); one ticked recipe is always that recipe, also a paused one */return finish({id,type:'fixed',always:true,mealId:String(picked[0].id),recipeId:String(picked[0].id)});
   if(opts.turns){/* O56: a group with every box ticked is the whole group, so recipes added later join in */const whole=browseGroups().filter(cat=>{const list=groupEntries(cat);return list.length&&(list.length>1||wholeGroups.has(cat))&&list.every(m=>ticked.has(String(m.id)))}),covered=new Set(whole.flatMap(groupTurnRecipes).map(m=>String(m.id)));return finish({id,type:'turns',groupIds:whole.map(cat=>groupIdentity(cat,true)),mealIds:picked.map(m=>String(m.id)).filter(m=>!covered.has(m))})}
   const order=[...(opts.groupIds||[]).map(g=>sequenceGroup(g)).filter(Boolean),...browseGroups()],groups=[...new Set([...order,...picked.map(m=>m.cat)])].filter(cat=>cat&&picked.some(m=>m.cat===cat)),ids=groups.map(cat=>groupIdentity(cat,true));
   const left=groups.flatMap(cat=>groupEntries(cat).map(m=>String(m.id)).filter(r=>!ticked.has(r))),extras=left.length?{excludeIds:left,knownIds:groups.flatMap(cat=>masterRecipeOrder(cat).map(m=>String(m.id)))}:{};
   /* v830 (S196): a changed side's mix starts on a new recipe; keep the old one only if the groups have nothing else */let mixed;if(opts.preferAvoid?.length){try{mixed=servingMixedSide(parent,{id,always:true},ids,[...exclude,...opts.preferAvoid],extras)}catch(_){}}return finish(mixed||servingMixedSide(parent,{id,always:true},ids,exclude,extras))}
  const chosen=current();if(!chosen)throw Error(search.value.trim()?'Choose a '+(opts.noun||'side')+'.':'Choose a recipe or type a '+(opts.noun||'side')+' name.');finish(chosen.kind==='simple'?{id,type:'simple',always:true,name:search.value.trim(),ingredients:[]}:{id,type:'fixed',always:true,mealId:String(chosen.meal.id),recipeId:String(chosen.meal.id)})};
 d.panel.append(forName,content);
 if(opts.when){/* S487: for that week's meal only, or a standing side of the recipe */const choices=document.createElement('fieldset');choices.className='schedule-plan-options schedule-when serving-add-when';choices.setAttribute('aria-label','How often');for(const [value,text]of [[true,opts.when.week?'Just next week':'Just this week'],[false,'Every time']]){const label=document.createElement('label'),radio=document.createElement('input');label.className='recipe-bulk-choice';radio.type='radio';radio.name='side-when';radio.checked=value===once;radio.onchange=()=>{once=value;const restore=keepScroll();draw();restore()};label.append(radio,document.createTextNode(text));choices.append(label)}d.panel.append(choices)}
 const error=servingDialogFooter(d,opts.save||'Add selected side',save,onCancel);search.onkeydown=event=>{if(event.key!=='Enter')return;event.preventDefault();try{save()}catch(e){error.textContent=e.message}};draw();
}
function renderServingDraft(host,session,refresh){
 // Card sessions save each change as made; the recipe editor keeps its draft until its own Save.
 const auto=!!session.autosave,changed=()=>{if(auto)commitServingSession(session);else session.onChange?.();refresh()};
 if(auto){const header=document.createElement('div');header.className='inline-sides-header';const title=document.createElement('strong');title.textContent='Sides';header.append(title);header.append(makeServingIcon('Add side','add',()=>addSide()));host.append(header)}
 const addSide=()=>openAddSideDialog(session.parent,session.target?.day,session.sides.filter(s=>s.type!=='simple').map(s=>String(s.mealId||s.recipeId)),side=>{session.sides.push(side);session.expanded=auto?null:side.id;session.editing=null;changed()},null,sideWhen(session));
 const list=document.createElement('div');list.className='inline-side-rows';host.append(list);
 const skipRange=session.parent?.id!=null?sideSkipRange(session):null;/* v936 */
 for(const side of session.sides){const row=document.createElement('section');row.className='inline-side-row';row.dataset.sideId=side.id;const heading=document.createElement('div');heading.className='inline-side-heading';const meal=side.type!=='simple'?meals.find(m=>String(m.id)===String(side.mealId||side.recipeId)):null,expanded=session.expanded===side.id,editing=side.type==='simple'&&session.editing===side.id;
  let name;if(editing){name=document.createElement('input');name.type='text';name.value=side.name||'';name.placeholder='Side name';name.setAttribute('aria-label','Side name');name.oninput=()=>{side.name=name.value;session.dirty=true;session.onChange?.()};if(auto)name.onchange=()=>{if(String(side.name||'').trim())commitServingSession(session)}}else{const mixLabel=session.groupRow&&side.type==='rotating';/* v740 (O15): a Meal Groups row has no week, so a mixed side shows Mix it up */name=document.createElement(side.type==='simple'||mixLabel?'span':'button');name.textContent=mixLabel?'Mix it up':meal?.name||side.name||side.unavailable||'Choose a side';if(side.type!=='simple'&&!mixLabel){name.type='button';name.onclick=()=>{if(!meal)return;const target=session.target,source=target?.week?previewMealPlanAdvance(null,null,target.planId):target?{plan:mealPlans.find(p=>p.id===target.planId),entries:recipePlanEntries(target.planId)}:null,entry=source?.entries.find(e=>e.day===target.day&&String(e.meal.id)===String(meal.id));openSavedMealRecipe(meal,entry?(target.week?pendingContext(source.plan,entry):cookingContext(target.planId,entry.day,entry.cat,meal,entry.linkedTo)):null)}}}
  name.classList.add('inline-side-name');heading.append(name);
  const renameSide=()=>openNameDialog('Rename side',side.name||'',value=>{keepPlanCardScroll();liveSide(session,side).name=value;session.dirty=true;session.onChange?.();if(auto)commitServingSession(session);refresh()});
  if(meal&&!(session.groupRow&&side.type==='rotating'))holdToEditRecipe(row,meal,()=>{if(auto)commitServingSession(session)});else holdToEdit(row,side.type==='simple'&&!editing?renameSide:null);/* S340 */
  /* v898 (her ask 2026-12-21): a scaled side shows the same ×2 pill as its main recipe; tapping it opens the side's Scale window */if(meal&&!meal.deletedRecipe&&!meal.spiceMix&&(auto||session.groupRow)&&session.parent?.id!=null&&!(session.groupRow&&side.type==='rotating')&&typeof sideScaleInfo==='function'){const info=sideScaleInfo(session,meal),badge=info?scaleBadgeText(info.current):'';if(badge){const chip=document.createElement('button');chip.type='button';chip.className='plan-scale-badge inline-side-scale-badge';chip.textContent=badge;chip.setAttribute('aria-label','Scaled '+badge.slice(1)+' times. Change scale');chip.onclick=e=>{e.preventDefault();e.stopPropagation();if(auto&&session.dirty)commitServingSession(session);openSideScale(session,meal)};heading.append(chip)}}
  const skipId=side.type==='simple'?side.id:meal?.id,weekOff=!!(skipRange&&skipId!=null&&(auto||side.type!=='simple')&&sideWeekSkipped(session.parent.id,skipId,...skipRange)),alwaysOff=side.type==='simple'?!!(auto&&session.parent?.id!=null&&simpleSideSkipped(session.parent.id,side)):(side.type==='fixed'||side.type==='rotating')&&meal&&session.parent?.id!=null&&linkIsSometimes(session.parent.id,meal.id),sometimes=alwaysOff||weekOff,weekKey=alwaysOff&&meal&&auto&&session.target?sometimesWeekKeyForTarget(session.target,session.parent.id,meal.id):null;if(weekOff||alwaysOff&&!(weekKey&&sometimesWeekOn(weekKey)))row.classList.add('side-sometimes-off');const removeSide=()=>{const draft=side.type==='simple'&&!String(side.name||'').trim(),depth=history.length;session.sides=session.sides.filter(s=>s.id!==side.id);if(session.expanded===side.id)session.expanded=!auto&&session.sides.length===1?session.sides[0].id:null;changed();if(auto&&!draft&&history.length>depth)showServingUndoToast('Side removed')};/* v709 (S16): the trash beside the name removes the side */
  if(expanded){const trash=document.createElement('button');trash.type='button';trash.className='iconbtn inline-side-trash';setIconButton(trash,'cancel','Remove side '+(meal?.name||side.name||''));trash.onclick=e=>{e.preventDefault();e.stopPropagation();keepPlanCardScroll();removeSide()};if(editing){/* S120: a check saves the new name */const ok=document.createElement('button');ok.type='button';ok.className='iconbtn inline-side-save';setIconButton(ok,'save','Save side name');ok.onpointerdown=e=>e.preventDefault();ok.onclick=e=>{e.preventDefault();e.stopPropagation();keepPlanCardScroll();if(auto&&String(side.name||'').trim())commitServingSession(session);session.editing=null;refresh()};heading.append(ok)}heading.append(trash)}
  const toggle=document.createElement('button');toggle.type='button';toggle.className='iconbtn';setIconButton(toggle,'right','Side actions for '+(meal?.name||side.name||'new side'));toggle.classList.add('side-arrow-toggle','nested-arrow');toggle.dataset.open=String(expanded);toggle.setAttribute('aria-expanded',String(expanded));toggle.onclick=()=>{if(auto&&session.dirty)commitServingSession(session);if(expanded){session.editing=null;session.expanded=null;}else{session.expanded=side.id;session.editing=null}refresh();if(!expanded)setTimeout(()=>document.querySelector('.inline-side-row[data-side-id="'+CSS.escape(String(side.id))+'"]')?.scrollIntoView({block:'nearest',behavior:'smooth'}),260)/* v731 (S43): an opened side card scrolls into view above the bottom bar */};heading.prepend(toggle);row.append(heading);if(side.type==='rotating'&&!session.groupRow&&expanded){/* v745 (S94): shown only on an opened side (no Mix it up line on a closed one) */const from=side.chosenGroupId&&sequenceGroup(side.chosenGroupId)?[sequenceGroup(side.chosenGroupId)]:(side.groupIds||[]).map(id=>sequenceGroup(id)).filter(Boolean),note=document.createElement('button');note.className='side-mix-note';note.textContent='Mix it up'+(from.length?': '+from.join(', '):'');if(expanded){note.type='button';note.setAttribute('aria-label','Change the Mix it up groups: '+(note.textContent));if(from.length){/* v745 (S93): only the group names are underlined (like the Last cooked date); the whole line is the tap target */const u=document.createElement('u');u.textContent=from.join(', ');note.replaceChildren(document.createTextNode('Mix it up: '),u)}note.onclick=()=>{if(auto&&session.dirty)commitServingSession(session);changeServingSide(session,side,changed)}/* v860 (D21): the same tick list as Change side */}row.append(note)}if(expanded&&auto&&isOnceSide(side)&&sideWhen(session).when){/* S487 */const note=document.createElement('button'),u=document.createElement('u');note.type='button';note.className='side-mix-note side-once-note';u.textContent=session.target.week?'Just next week':'Just this week';note.append(u);note.setAttribute('aria-label',u.textContent+'. Change this side');note.onclick=()=>{if(session.dirty)commitServingSession(session);changeServingSide(session,side,changed)};row.append(note)}if(auto&&meal&&session.target)appendHowWasItSideLine(row,session.target,meal);
  if(expanded){const body=document.createElement('div');body.className='inline-side-body';
   if(meal){const details=session.groupRow?groupServingSideDetails(meal):servingSideDetails(session,meal);if(details)body.append(details)}
   /* v647: simple-side groceries are edited in the Edit groceries pop-up (openSimpleSideGroceries), not inline */
   /* v741 (S72): no 'Always serve' switch; every side is a standing side and X removes it (this week and later, past days keep theirs) */
   if(side.type==='rotating'&&session.groupRow){/* v744 (S83): week cards drop this line; the Mix it up line under the name opens the same group picker */const rule=document.createElement('button');rule.type='button';rule.className='side-rule-edit';rule.textContent='One from: '+(side.groupIds||[]).map(id=>sequenceGroup(id)||'Deleted group').join(' → ');rule.onclick=()=>changeServingSide(session,side,changed);body.append(rule)}
   const row2=document.createElement('div');row2.className='serving-icon-row side-action-grid shared-meal-action-grid';/* v623: labeled like the main card */
   // Recipe sides edit the recipe; simple sides edit the name. The cart opens the ingredient list.
   if(!(session.groupRow&&side.type==='rotating')){row2.append(meal?makeServingButton('Edit recipe','rename',()=>{if(auto)commitServingSession(session);openEditor(meal.id,false,captureMealEditorOrigin())}):makeServingButton('Edit side','rename',renameSide));
   row2.append(makeServingButton('Groceries','grocery',meal?()=>{if(auto)commitServingSession(session);openTopIngredientChooser(meal,session.target?{week:groceryOffsetWeek({id:session.target.planId},session.target.week)}:{})}:()=>openSimpleSideGroceries(side,next=>{liveSide(session,side).ingredients=next;session.dirty=true;if(auto){if(String(side.name||'').trim())commitServingSession(session)}else session.onChange?.();refresh()})))}
   const sideScale=meal&&!meal.deletedRecipe&&!meal.spiceMix&&(auto||session.groupRow)&&session.parent?.id!=null&&!(session.groupRow&&side.type==='rotating')&&typeof openSideScale==='function'?makeServingButton('Scale','scale',()=>{if(auto&&session.dirty)commitServingSession(session);openSideScale(session,meal)}):null;/* v826 (S188): a recipe side has its own Scale */
   const onceParent=session.parent?.temporaryMeal===true||/^once-/.test(String(session.parent?.id||''));/* v650: a one-time meal's sides are made that one time; no Make this week */
   if(meal&&!meal.deletedRecipe){/* v709 (S16): the same recipe actions as the main card; Clear side / Restore side replaces the every-time switch and Make this week */
    const ai=typeof aiFeaturesOn!=='function'||aiFeaturesOn()?makeServingButton('Ask AI','sparkle',()=>openAiRecipeMenu(meal)):null,labelled=typeof actionLabelsOn!=='function'||actionLabelsOn();
    const skip=!onceParent&&(side.type==='fixed'||side.type==='rotating')&&session.parent?.id!=null?(sometimes?makeServingButton('Restore side','restore-meal',()=>{restoreSkippedSide(session,meal.id,skipRange);(session.restoredSides||(session.restoredSides=new Set())).add(side.id);refresh()}):makeServingButton('Skip side','skip-meal',()=>openSkipSide(session,meal.name,meal.id,skipRange,()=>{session.restoredSides&&session.restoredSides.delete(side.id);refresh()}))):null;
    const [,adjust]=servingPersonalButtons(meal);
    const changeSide=(auto||session.groupRow)&&session.parent?.id!=null&&typeof changeServingSide==='function'?makeServingButton('Change side','shuffle',()=>{if(auto&&session.dirty)commitServingSession(session);changeServingSide(session,side,changed)}):null;
    /* v828 (S193, her idea 10:03): Change side sits where the main meal's Change meal (Meal Groups: Schedule) is, so every icon is in the same place:
       labels on Edit, Groceries / Change side, Scale / Skip side, Ask AI / Adjust (Change side stays in the left column, on the right it is cut off in the Recipes page's narrow Sides box); icons only Edit, Change side, Groceries / Ask AI, Skip side, Scale, Adjust (v950, D11: no Favorite on a side) */
    if(labelled)row2.append(...[changeSide,sideScale,skip,ai,adjust].filter(Boolean));else{if(changeSide){const edit=row2.querySelector('[aria-label="Edit recipe"]');if(edit)edit.after(changeSide);else row2.append(changeSide)}row2.append(...[ai,skip,sideScale,adjust].filter(Boolean))}}
   if(side.type==='simple'&&auto&&session.parent?.id!=null&&String(side.name||'').trim()){/* v933 (D10): a typed side can be changed, skipped and saved as a recipe; Change side and Skip side work like a recipe side's */
    const settle=()=>!session.dirty||commitServingSession(session),labelled=typeof actionLabelsOn!=='function'||actionLabelsOn();
    const change=makeServingButton('Change side','shuffle',()=>{if(settle())changeServingSide(session,side,changed)});
    const skip=onceParent?null:sometimes?makeServingButton('Restore side','restore-meal',()=>{restoreSkippedSide(session,side.id,skipRange);(session.restoredSides||(session.restoredSides=new Set())).add(side.id);refresh()}):makeServingButton('Skip side','skip-meal',()=>openSkipSide(session,side.name,side.id,skipRange,()=>{session.restoredSides&&session.restoredSides.delete(side.id);refresh()}));
    const save=makeServingButton('Save as recipe','linespen',()=>{if(settle())saveSimpleSideAsRecipe(session,liveSide(session,side))});save.classList.add('side-save-recipe');
    if(labelled)row2.append(...[change,skip,save].filter(Boolean));else{row2.firstElementChild.after(change);row2.append(...[skip,save].filter(Boolean))}}
   if(row2.childElementCount)body.append(row2);/* v711 (S20): closable notes instead of pop-ups */
   {const sName=String(meal?.name||side.name||'This side').trim(),kind=sometimes?'cleared':(session.restoredSides&&session.restoredSides.has(side.id)?'restored':'');const noteKey=kind==='cleared'?'side-cleared-note':'side-restored-note';if(kind&&!readHiddenTips()[noteKey]){const note=document.createElement('div');note.className='side-state-note';note.dataset.kind=kind;const t=document.createElement('span');t.textContent=kind==='cleared'?(weekOff&&!alwaysOff?sName+' ingredients will not be added to your shopping list '+(session.target?.week?'next week. It comes back the week after.':'this week. It comes back next week.'):sName+' ingredients will not be added to your weekly shopping list until you restore it.'):sName+' ingredients added to shopping list.';const x=document.createElement('button');x.type='button';x.className='side-state-note-close';x.textContent='\u00d7';x.setAttribute('aria-label','Close note');x.onclick=e=>{e.preventDefault();e.stopPropagation();setSideTipsHidden(true,noteKey)};note.append(t,x);body.append(note)}}
   row.append(body);
  }list.append(row);
 }
 // Card sessions add from the footer plus beside the check; the recipe editor has no footer, so it gets its own plus.
 session.addSide=addSide;
 decoratePreferenceSwitches(host);
}
// Recipe sides show the same time and Last cooked details as the main meal, only while expanded.
function servingSideDetails(session,meal){const target=session.target;if(!target)return null;const source=target.week?previewMealPlanAdvance(null,null,target.planId):{plan:mealPlans.find(p=>p.id===target.planId),entries:recipePlanEntries(target.planId)},entry=source?.entries.find(e=>e.day===target.day&&String(e.meal.id)===String(meal.id));if(!entry)return null;const details=planCardDetails(source.plan,entry,!!target.week);details.classList.add('plan-side-details');return details}

function servingProblem(plan,entries){for(const parent of entries.filter(e=>!e.linkedTo&&!e.servingParentId)){const invalid=servingSides(plan,parent,entries).find(s=>s.unavailable||s.type!=='simple'&&!meals.some(m=>String(m.id)===String(s.mealId||s.recipeId)));if(invalid)return invalid.unavailable||'A saved side recipe needs a replacement.'}return ''}
function appendCompositeNames(body,plan,parent,linked,preview){
 const shown=new Set(),sides=servingSides(plan,parent,[parent,...linked]),names=document.createElement('div');names.className='top-inline-linked plan-linked-names';
 for(const side of sides){if(side.type==='simple'){const label=document.createElement('span');label.textContent=side.name;if(simpleSideSkipped(parent.meal.id,side,planEntryDate(plan,parent)))label.classList.add('side-sometimes-off');names.append(label);continue}const entry=linked.find(e=>String(e.meal.id)===String(side.mealId||side.recipeId));if(!entry)continue;append(entry)}
 for(const entry of linked)if(!shown.has(String(entry.meal.id)))append(entry);
 function append(entry){shown.add(String(entry.meal.id));const link=document.createElement('button');link.type='button';link.textContent=entry.meal.name;holdToEditRecipe(link,entry.meal);link.dataset.rotationOccurrence=rotationOccurrenceKey({...entry,planId:plan.id});link.onclick=()=>openSavedMealRecipe(entry.meal,preview?pendingContext(plan,entry):cookingContext(plan.id,entry.day,entry.cat,entry.meal,entry.linkedTo));
  // Recipe sides: the main meal's detail lines, shown only on an expanded card.
  const line=document.createElement('div'),heading=document.createElement('div'),details=planCardDetails(plan,entry,preview);line.className='plan-side-line';heading.className='plan-side-heading';details.classList.add('plan-side-details');heading.append(link);
  if(sideWeekSkipped(parent.meal.id,entry.meal.id,planEntryDate(plan,parent))||linkIsSometimes(parent.meal.id,entry.meal.id)&&!sometimesWeekOn(sometimesWeekKey(plan.id,entry.day,entry.meal.id,parent.meal.id,cookingLocalDate(scheduledOccurrenceDate({...entry,planId:plan.id},plan.rotationCalendar)))))line.classList.add('side-sometimes-off');/* v623: not making it this week: muted, groceries left off */
  line.append(heading,details);names.append(line)}
 if(names.childElementCount)body.append(names);
}
function directServingRecipes(meal,context=null){
 const ids=new Set((meal.linkedMealIds||[]).map(String));if(context){const source=context.scaleDate?previewMealPlanAdvance(null,null,context.planId):{plan:mealPlans.find(p=>p.id===context.planId),entries:recipePlanEntries(context.planId)},parent=source.entries.find(e=>e.day===context.day&&e.cat===context.cat&&String(e.meal.id)===String(meal.id)&&String(e.linkedTo||'')===String(context.parentId||''));if(parent){ids.clear();for(const side of servingSides(source.plan,parent,source.entries))if(side.type!=='simple'&&side.mealId)ids.add(String(side.mealId))}}
 return [...ids].map(id=>meals.find(m=>String(m.id)===id)).filter(m=>m&&String(m.id)!==String(meal.id));
}

function servingDefinitionSignature(rules){return JSON.stringify(rules.map(rule=>[rule.id,rule.type,rule.type==='fixed'?String(rule.recipeId||rule.mealId):rule.type==='rotating'?[rule.groupIds,rule.excludeIds||[],rule.knownIds||[]]:[rule.name,(rule.ingredients||[]).map(i=>[i.id,i.text])]]))}
function recipeServingDraft(meal,origin=null){
 let target=origin?.servingTarget||null;const context=recipeEditorReturn?.context;if(!target&&context){const source=context.scaleDate?previewMealPlanAdvance(null,null,context.planId):{plan:mealPlans.find(p=>p.id===context.planId),entries:recipePlanEntries(context.planId)},entry=source.entries.find(e=>e.day===context.day&&e.cat===context.cat&&String(e.meal.id)===String(meal.id)&&String(e.linkedTo||'')===String(context.parentId||''));if(entry)target=servingTarget(source.plan,entry,context.scaleDate?1:0)}
 const source=target?(target.week?previewMealPlanAdvance(null,null,target.planId):{plan:mealPlans.find(p=>p.id===target.planId),entries:recipePlanEntries(target.planId)}):null,parent=source?.entries.find(e=>servingParentKey(source.plan,e)===target.key),plan=source?.plan||mealPlans.find(p=>p.id===activePlanId),reserved=servingRules(meal).filter(r=>r.type==='fixed').map(r=>String(r.recipeId));
 return {parent:meal,target:parent?target:null,sides:parent?servingSides(source.plan,parent,source.entries):servingRules(meal).map(rule=>chooseServingRule(plan,{meal},rule,reserved)),recipeEditor:true,expanded:null,editing:null};
}
/* v740 (O15): a Meal Groups row edits the recipe's own sides. There is no week, so every change saves to the recipe's
   standing sides at once. This week's meals today or later follow the change; past days keep the sides they had. */
const groupServingUi=new Map();
/* v860 (D21): a mix can leave single dishes out (excludeIds); knownIds lists the group's recipes when it was ticked, so a later new recipe can be asked about */
function mixExtras(side){const out={};if(Array.isArray(side?.excludeIds)&&side.excludeIds.length){out.excludeIds=side.excludeIds.map(String);if(Array.isArray(side.knownIds))out.knownIds=side.knownIds.map(String)}return out}
function groupServingSides(meal){return servingRules(meal).map(rule=>rule.type==='rotating'?{id:rule.id,type:'rotating',groupIds:[...(rule.groupIds||[])],...mixExtras(rule),always:true}:rule.type==='fixed'?{...rule,mealId:String(rule.recipeId),always:true}:{...rule,ingredients:copySimpleSides(rule.ingredients),always:true})}
function groupServingRules(sides){return sides.map(side=>{if(side.type==='rotating')return {id:side.id,type:'rotating',groupIds:[...side.groupIds],...mixExtras(side),always:true};if(side.type==='simple')return {id:side.id,type:'simple',name:side.name,ingredients:copySimpleSides(side.ingredients),always:true};return {id:side.id,type:'fixed',recipeId:String(side.mealId||side.recipeId),always:true}})}
function applyGroupServingRules(meal,sides){/* v741: one place changes a recipe's standing sides; used by Meal Groups and by week cards. Runs inside a servingTransaction. */
 const parent=meals.find(m=>String(m.id)===String(meal.id));if(!parent)throw Error('This recipe changed. Reopen its sides.');if(sides.some(s=>s.type==='rotating'&&(!s.groupIds?.length||s.groupIds.some(id=>!sequenceGroup(id)))))throw Error('Choose existing side groups.');validateServingSides(parent,sides.filter(s=>s.type!=='rotating'));/* a mixed side has no fixed recipe here */
  const rules=groupServingRules(sides);if(servingDefinitionSignature(servingRules(parent))===servingDefinitionSignature(rules))return;
  const identity=sharedRecipeIdentity(parent),today=cookingLocalDate(new Date()),updates=[],keepSimple=(actual,key,list)=>{actual.simpleSideOccurrences={...actual.simpleSideOccurrences,[key]:list.filter(s=>s.type==='simple').map(({id,name,ingredients})=>({id,name,ingredients:copySimpleSides(ingredients)}))}};
  const sources=mealPlans.map(plan=>({plan,entries:getDisplayedWeekdayMealsForPlan(plan),week:0})).concat(previewNextWeekPlans().map(source=>({...source,week:1})));
  for(const {plan,entries,week}of sources){const actual=mealPlans.find(p=>p.id===plan.id);if(!actual||!entries)continue;
   for(const entry of entries){if(entry.linkedTo||entry.servingParentId||!entry.meal||sharedRecipeIdentity(entry.meal)!==identity)continue;
    const key=servingParentKey(plan,entry),saved=Object.hasOwn(actual.servingSidesV1||{},key),past=!week&&cookingLocalDate(scheduledOccurrenceDate({...entry,planId:plan.id},plan.rotationCalendar))<today;
    if(past){if(!saved){const kept=servingSides(plan,entry,entries);actual.servingSidesV1={...actual.servingSidesV1,[key]:kept};if(!Object.hasOwn(actual.simpleSideOccurrences||{},key))keepSimple(actual,key,kept)}continue}/* a past day keeps the sides it had */
    if(saved)updates.push({actual,plan,entry,key,current:servingSides(plan,entry,entries)})}}/* today or later without its own sides simply follows the recipe */
  assignSharedRecipeFields(parent,{serveWithEntriesV1:rules,linkedMealIds:rules.filter(r=>r.type==='fixed').map(r=>Number(r.recipeId)),simpleSides:rules.filter(r=>r.type==='simple').map(({id,name,ingredients})=>({id,name,ingredients}))});
  for(const u of updates){const byId=new Map(u.current.map(s=>[s.id,s])),reserved=rules.filter(r=>r.type==='fixed').map(r=>String(r.recipeId)),next=[];
   for(const rule of rules){const old=byId.get(rule.id);if(old&&old.type===rule.type&&(rule.type!=='rotating'||JSON.stringify(old.groupIds)===JSON.stringify(rule.groupIds)&&JSON.stringify(old.excludeIds||[])===JSON.stringify(rule.excludeIds||[])&&!(rule.excludeIds||[]).includes(String(old.mealId)))){next.push(rule.type==='simple'?{...old,name:rule.name,ingredients:copySimpleSides(rule.ingredients),always:true}:rule.type==='rotating'?{...old,...mixExtras(rule),always:true}:{...old,always:true});continue}
    const chosen=chooseServingRule(u.plan,u.entry,rule,reserved);next.push(chosen);if(chosen.mealId&&rule.type==='rotating')reserved.push(String(chosen.mealId))}
   for(const side of u.current)if(side.always===false&&!next.some(s=>s.id===side.id||side.type!=='simple'&&s.type!=='simple'&&String(s.mealId||s.recipeId)===String(side.mealId||side.recipeId)))next.push(side);/* a this-week-only side stays, unless it is now a standing side */
   u.actual.servingSidesV1={...u.actual.servingSidesV1,[u.key]:next};keepSimple(u.actual,u.key,next)}
}
function saveGroupServingRules(meal,sides){
 servingTransaction(()=>applyGroupServingRules(meal,sides));
}
function commitGroupServingSession(session){
 const drafts=session.sides.filter(s=>s.type==='simple'&&!String(s.name||'').trim()),saved=session.sides.filter(s=>!drafts.includes(s));
 try{if(JSON.stringify(saved)!==session.baseline)saveGroupServingRules(session.parent,saved);return true}
 catch(error){showAppMessage(error.message);return false}
 finally{const fresh=meals.find(m=>String(m.id)===String(session.parent.id));if(fresh){session.parent=fresh;const sides=groupServingSides(fresh),known=new Map(session.sides.map(s=>[s.id,s]));session.baseline=JSON.stringify(sides);session.sides=sides.map(side=>{const old=known.get(side.id);if(!old)return side;for(const key of Object.keys(old))delete old[key];return Object.assign(old,side)}).concat(drafts)}session.dirty=drafts.length>0}
}
function commitGroupServingDrafts(){for(const ui of groupServingUi.values())if(ui.dirty)commitServingSession(ui)}
function groupServingSideDetails(meal){const details=document.createElement('div');details.className='plan-side-details group-side-details';groupMealTimes(details,meal,true);const cooked=document.createElement('button');cooked.type='button';cooked.className='meal-options-last-cooked group-last-cooked';setLastCookedValue(cooked,meal);cooked.setAttribute('aria-label','Edit last cooked date for '+meal.name);cooked.onclick=e=>{e.preventDefault();e.stopPropagation();groupInlineAction(()=>editMealCookedDate(meal))};details.append(cooked);return details}
function appendGroupRowSides(panel,meal,key){
 if(mealInSideGroup(meal))return;
 const box=document.createElement('div');box.className='serving-sides-box sides-edit-mode group-sides-box';const ui=groupServingUi.get(key)||{expanded:null,editing:null,autosave:true,groupRow:true},sides=groupServingSides(meal);
 Object.assign(ui,{target:null,parent:meal,sides,baseline:JSON.stringify(sides),dirty:false});for(const old of [...groupServingUi.keys()])if(old!==key)groupServingUi.delete(old);groupServingUi.set(key,ui);
 renderServingDraft(box,ui,()=>{groupReturnScroll=scrollY;renderList({readOnly:true});restoreGroupReturnScroll()});panel.append(box);
}
function applyEditorServingDraft(edit,source,transaction){
 if(!edit.servingSidesDraft||!edit.servingTarget)return;const target=edit.servingTarget,plan=mealPlans.find(p=>p.id===target.planId);if(!plan||String(source.id)!==target.mealId)throw Error('This serving changed. Reopen the recipe editor.');validateServingSides(source,edit.servingSidesDraft);plan.servingSidesV1={...plan.servingSidesV1,[target.key]:JSON.parse(JSON.stringify(edit.servingSidesDraft))};plan.simpleSideOccurrences={...plan.simpleSideOccurrences,[target.key]:edit.servingSidesDraft.filter(s=>s.type==='simple').map(({id,name,ingredients})=>({id,name,ingredients}))};transaction.allowedDays.push({planId:plan.id,day:target.day});
}

/* v860 (D21, her idea 2026-12-19 11:45): a recipe added to a group that a side mix only partly ticks is not joined silently.
   The next quiet moment (no window open) asks once per recipe: tick = it joins those mixes, untick = it is left out. Close asks again next time the app opens. */
const askedNewMixRecipes=new Set();let newMixTimer=null;
function pendingNewMixRecipes(){const out=[],seen=new Set();
 for(const parent of meals){if(!Array.isArray(parent.serveWithEntriesV1)||parent._scheduledEditorDraft)continue;const owner=sharedRecipeIdentity(parent);
  for(const rule of parent.serveWithEntriesV1){if(rule?.type!=='rotating'||!Array.isArray(rule.knownIds)||!(rule.excludeIds||[]).length)continue;const known=new Set([...rule.knownIds,...rule.excludeIds].map(String));
   for(const gid of rule.groupIds||[]){const cat=sequenceGroup(gid);if(!cat)continue;for(const m of meals.filter(x=>x.cat===cat)){const id=String(m.id),key=owner+'|'+rule.id+'|'+id;if(known.has(id)||m._scheduledEditorDraft||sharedRecipeIdentity(m)===owner||seen.has(key)||askedNewMixRecipes.has(key))continue;seen.add(key);out.push({parent,rule,meal:m,key})}}}}
 return out}
function scheduleNewMixRecipeCheck(){clearTimeout(newMixTimer);newMixTimer=setTimeout(()=>{if(document.querySelector('.recipe-bulk-dialog,.weekday-meal-picker,[role="dialog"],[aria-modal="true"]')||editId!==null||typeof recipeViewer!=='undefined'&&recipeViewer||recipeBulkBusy)return;const list=pendingNewMixRecipes();if(list.length)openNewMixRecipesDialog(list)},700)}
function openNewMixRecipesDialog(list){
 for(const item of list)askedNewMixRecipes.add(item.key);/* asked once per app session, however the window closes */
 const d=recipeBulkDialog(list.length===1&&new Set(list.map(i=>i.meal.id)).size===1?'New side recipe':'New side recipes',null,true);d.panel.classList.add('serving-add-dialog','serving-new-mix-dialog');const keep=new Set(list.map(i=>i.key)),body=document.createElement('div');body.className='serving-new-mix-list';
 const byMeal=new Map();for(const item of list){if(!byMeal.has(item.meal.id))byMeal.set(item.meal.id,[]);byMeal.get(item.meal.id).push(item)}
 for(const items of byMeal.values()){const meal=items[0].meal,question=document.createElement('p');question.className='serving-new-mix-question';question.textContent='Add “'+(meal.name||'this recipe')+'” to the sides for:';body.append(question);
  for(const item of items){const row=document.createElement('label');row.className='serving-tick-row';const box=document.createElement('input');box.type='checkbox';box.checked=true;box.onchange=()=>{if(box.checked)keep.add(item.key);else keep.delete(item.key)};const name=document.createElement('span');name.className='serving-tick-name';name.textContent=item.parent.name||'Untitled meal';row.append(box,name);body.append(row)}}
 d.panel.append(body);
 servingDialogFooter(d,'Save side choices',()=>{servingTransaction(()=>{for(const item of list){const parent=meals.find(m=>sharedRecipeIdentity(m)===sharedRecipeIdentity(item.parent));if(!parent)continue;const id=String(item.meal.id),joins=keep.has(item.key);
   const patch=r=>r?.type==='rotating'&&r.id===item.rule.id&&Array.isArray(r.knownIds)?{...r,knownIds:[...new Set([...r.knownIds,id])],excludeIds:joins?(r.excludeIds||[]).filter(x=>x!==id):[...new Set([...(r.excludeIds||[]),id])]}:r;
   assignSharedRecipeFields(parent,{serveWithEntriesV1:servingRules(parent).map(patch)});
   for(const plan of mealPlans)for(const [k,sides]of Object.entries(plan.servingSidesV1||{}))if(Array.isArray(sides)&&sides.some(s=>s?.type==='rotating'&&s.id===item.rule.id&&Array.isArray(s.knownIds)))plan.servingSidesV1={...plan.servingSidesV1,[k]:sides.map(patch)}}});
  d.close();renderList({readOnly:true})});
}
/* v956 (O33, her go 2026-12-24): bulk cooking. A day set to Leftovers in Weekly schedule (plan.leftoverDaysV1) eats what the last cooking night made.
   Everything here is worked out from the week's own meals; nothing extra is planned by the rotation itself. Saved with the plan:
   leftoverDaysV1 [weekday], leftoverPicksV1 {week:{day:mealId|'none'}} (nights changed by hand), leftoverExtrasV1 {week:{cook day:{ids,skipped}}}
   (the extra recipes for that cooking night), leftoverCarryV1 {week,days} (what last week's last cooking night left for this week's first nights). */
const LEFTOVER_CHOICE='@leftovers',LEFTOVER_DINNERS_PER_RECIPE=3,LEFTOVER_FRIDGE_DAYS=3;
function leftoverDayGroups(plan,day){const raw=plan?.weekdayCategories?.[day];return (Array.isArray(raw)?raw:[raw]).filter(cat=>typeof cat==='string'&&cats.includes(cat))}
/* A group on the day always wins over Leftovers. */
function leftoverDays(plan){return Array.isArray(plan?.leftoverDaysV1)?weekdays.filter(day=>plan.leftoverDaysV1.includes(day)&&!leftoverDayGroups(plan,day).length):[]}
function setLeftoverDay(plan,day,on){const next=leftoverDays(plan).filter(other=>other!==day);if(on)next.push(day);if(next.length)plan.leftoverDaysV1=weekdays.filter(other=>next.includes(other));else delete plan.leftoverDaysV1}
function leftoverChoiceLabel(){return cats.some(cat=>cat.trim().toLowerCase()==='leftovers')?'Leftovers (cooked earlier)':'Leftovers'}
function leftoverWeekKey(plan){return cookingLocalDate(mealPlanWeekStart(plan))}
function leftoverRecord(value){return value&&typeof value==='object'&&!Array.isArray(value)?value:{}}
function leftoverPicks(plan){return leftoverRecord(leftoverRecord(plan?.leftoverPicksV1)[leftoverWeekKey(plan)])}
function leftoversInUse(plan){return !!plan&&(leftoverDays(plan).length>0||Object.keys(leftoverPicks(plan)).length>0)}
function leftoverLivePlan(planId){const plan=mealPlans.find(p=>String(p.id)===String(planId));return plan&&plan.id===activePlanId?{...plan,weekdayCategories,weekdayMealOverrides,weekdayRecipeFilters}:plan}
/* A cooking night whose food is eaten on the next night too: recipes marked Bad leftovers are not picked for it. */
function leftoverNightFeeds(plan,day,days=orderedDays()){return leftoverDays(plan).includes(days[(days.indexOf(day)+1)%days.length])}
function leftoverMainEntry(entry){return !!entry.meal&&!entry.batchExtra&&!entry.linkedTo&&!entry.servingParentId&&!entry.dependentSide}
/* The extra recipes of one cooking night: the saved ones first, then the day's own groups, then the week's other groups. */
/* S268: recipes another meal tab has this week (elsewhere) are only passed over while there are others; the night's own saved ones stay. */
function leftoverExtraRecipes(plan,library,days,day,want,used,saved,elsewhere=new Set()){
 const out=[],skipped=new Set((saved.skipped||[]).map(String)),add=meal=>{for(const key of weekTwinKeys(meal))used.add(key);out.push(meal)},free=meal=>!!meal&&!meal.deletedRecipe&&!meal.leftoversCard&&!weekTwinKeys(meal).some(key=>used.has(key));
 for(const id of saved.ids||[]){if(out.length>=want)break;const meal=library.find(m=>String(m.id)===String(id));if(free(meal))add(meal)}
 if(out.length>=want)return out;
 const own=[...leftoverDayGroups(plan,day),...Object.values(plan.alternatingGroupsV1||{}).filter(seq=>seq.day===day).flatMap(seq=>seq.groups.map(sequenceGroup))],order=[...new Set([...own,...days.flatMap(other=>leftoverDayGroups(plan,other))])].filter(cat=>cat&&cats.includes(cat)&&!isBuiltinSides(cat)&&!days.some(other=>pairedMainGroup(plan,other,cat)));
 for(const last of [false,true])for(const cat of order)for(const meal of automaticRecipeCandidates(cat,[],library,plan)){if(out.length>=want)return out;if((last||!weekTwinKeys(meal).some(key=>elsewhere.has(key)))&&free(meal)&&meal.badLeftovers!==true&&!skipped.has(String(meal.id))&&(own.includes(cat)||!planMealIsRecipeless(meal)))add(meal)}
 return out;
}
/* cooks: day -> {day, parent, recipes:[{meal, entry, extra, dinners, nights}]}; nights: day -> {day, meal, name, from, gap, frozen, entry, skipped, nothing}.
   A night is {day, gap (days since cooking), next (it falls in next week)}. */
function leftoverWeek(plan,entries,library=meals,days=orderedDays()){
 const out={cooks:new Map(),nights:new Map()};if(!leftoversInUse(plan))return out;
 const flagged=leftoverDays(plan),picks=leftoverPicks(plan),week=leftoverWeekKey(plan),saved=leftoverRecord(leftoverRecord(plan.leftoverExtrasV1)[week]),mains=new Map(),used=new Set(),elsewhere=new Set(),size=days.length;
 for(const entry of entries)if(entry.meal&&!entry.batchExtra){for(const key of weekTwinKeys(entry.meal))used.add(key);if(leftoverMainEntry(entry)&&!mains.has(entry.day))mains.set(entry.day,entry)}
 const others=new Set(mealPlans.filter(other=>String(other.id)!==String(plan.id)).flatMap(other=>Object.values(other.weekdayMealOverrides||{}).map(String)));for(const meal of library)if(others.has(String(meal.id)))for(const key of weekTwinKeys(meal))elsewhere.add(key);
 const setup=typeof setupGroceryFrom==='function'?setupGroceryFrom():'',start=mealPlanWeekStart(plan);/* a cooking night before setup was never cooked, so nothing is left from it */
 const isNight=day=>!mains.has(day)&&(flagged.includes(day)||Object.hasOwn(picks,day)),isCook=day=>!isNight(day)&&leftoverDayGroups(plan,day).length>0&&!mains.get(day)?.meal.leftoversCard;
 days.forEach((day,index)=>{
  if(!isCook(day))return;const parent=setup&&cookingLocalDate(cookingDateInWeek(day,start))<setup?null:mains.get(day)||null,nights=[];
  for(let gap=1;gap<size;gap++){const other=days[(index+gap)%size];if(isCook(other))break;if(isNight(other))nights.push({day:other,gap,next:index+gap>=size})}
  const want=parent?Math.ceil((nights.length+1)/LEFTOVER_DINNERS_PER_RECIPE)-1:0,extras=want>0?leftoverExtraRecipes(plan,library,days,day,want,used,leftoverRecord(saved[day]),elsewhere):[];
  out.cooks.set(day,{day,parent,nights,recipes:parent?[{meal:parent.meal,entry:parent,extra:false,dinners:1,nights:[]},...extras.map(meal=>({meal,entry:{day,cat:meal.cat,meal,servingParentId:String(parent.meal.id),batchExtra:true},extra:true,dinners:0,nights:[]}))]:[]});
 });
 const eat=(cook,recipe,night)=>{recipe.nights.push(night);recipe.dinners++;if(!night.next)out.nights.set(night.day,{day:night.day,meal:recipe.meal,name:recipe.meal.name,from:cook.day,gap:night.gap,frozen:night.gap>LEFTOVER_FRIDGE_DAYS,entry:recipe.entry})};
 const emptied=day=>weekSchedule(plan).slots[temporarySlotKey(day,null)]?.kind==='empty';
 for(const cook of out.cooks.values())cook.nights.forEach((night,index)=>{
  const usual=cook.recipes.length?cook.recipes[(index+1)%cook.recipes.length]:null;if(night.next){if(usual)eat(cook,usual,night);return}
  const pick=Object.hasOwn(picks,night.day)?String(picks[night.day]):null;if(pick==='none'||pick===null&&emptied(night.day)){out.nights.set(night.day,{day:night.day,skipped:true});return}
  if(pick!==null)for(let at=days.indexOf(night.day)-1;at>=0;at--){const source=out.cooks.get(days[at]),recipe=source?.recipes.find(item=>String(item.meal.id)===pick);if(recipe){eat(source,recipe,{...night,gap:days.indexOf(night.day)-at});return}}
  if(usual)eat(cook,usual,night);
 });
 const carry=leftoverRecord(plan.leftoverCarryV1),carried=carry.week===week?leftoverRecord(carry.days):{};
 for(const day of days)if(isNight(day)&&!out.nights.has(day)){
  const left=carried[day],first=days.findIndex(isCook),leading=first<0||days.indexOf(day)<first;if(picks[day]==='none'||!Object.hasOwn(picks,day)&&emptied(day)){out.nights.set(day,{day,skipped:true});continue}
  if(!leading||!left){out.nights.set(day,{day,nothing:true});continue}
  const meal=library.find(m=>String(m.id)===String(left.mealId))||null;out.nights.set(day,{day,meal,mealId:String(left.mealId),name:meal?.name||left.name||'Leftovers',from:left.from,gap:left.gap,frozen:left.gap>LEFTOVER_FRIDGE_DAYS,entry:null});
 }
 for(const cook of out.cooks.values()){for(const recipe of cook.recipes)recipe.nights.sort((a,b)=>a.gap-b.gap)}
 return out;
}
/* The extra recipes stand under their cooking night's meal, as sides do, so groceries, dates and the rotation follow them. */
function addLeftoverExtras(plan,entries,library=meals,days=orderedDays()){
 if(!leftoversInUse(plan))return entries;let result=entries;
 for(const cook of leftoverWeek(plan,entries,library,days).cooks.values()){const extras=cook.recipes.filter(recipe=>recipe.extra&&recipe.dinners>0).map(recipe=>recipe.entry);if(!extras.length)continue;
  const id=String(cook.parent.meal.id);let at=-1;result.forEach((entry,index)=>{if(entry.day===cook.day&&(entry===cook.parent||String(entry.linkedTo||'')===id||String(entry.servingParentId||'')===id))at=index});result=[...result.slice(0,at+1),...extras,...result.slice(at+1)]}
 return result;
}
/* The worked-out week behind one planned meal: this week, or Next week's preview for a date in it. */
function leftoverWeekFor(planId,scaleDate=''){
 const plan=leftoverLivePlan(planId);if(!plan)return null;const end=new Date(mealPlanWeekStart(plan));end.setDate(end.getDate()+7);
 if(scaleDate&&scaleDate>=cookingLocalDate(end)){
  if(allocationPreviewDepth>0||!leftoverDays(plan).length)return null;const memo=allocationMemoMap(),key='leftovers-next|'+String(plan.id);if(memo.has(key))return memo.get(key);
  const source=previewMealPlanAdvance(null,null,plan.id),week=source?leftoverWeek(source.plan,source.entries):null;allocationMemoMap().set(key,week);return week;
 }
 if(!leftoversInUse(plan))return null;
 const key='leftovers|'+JSON.stringify([plan.id,allocationMemoId(meals),leftoverWeekKey(plan),plan.weekdayCategories,plan.weekdayMealOverrides,plan.weekSchedule||null,plan.occasionalMeals||null,plan.cycleSlotChoices||null,plan.leftoverDaysV1||null,plan.leftoverPicksV1||null,plan.leftoverExtrasV1||null]),memo=allocationMemoMap();
 if(!memo.has(key)){const week=leftoverWeek(plan,getDisplayedWeekdayMealsForPlan(plan));allocationMemoMap().set(key,week);return week}return memo.get(key);
}
function leftoverCookRecipe(context){return !context||context.parentId?null:leftoverWeekFor(context.planId,context.scaleDate||'')?.cooks.get(context.day)?.recipes.find(recipe=>String(recipe.meal.id)===String(context.mealId))||null}
/* How many dinners one cooking has to make: 1 when nothing is left over. The recipe's own size counts as one dinner. */
function leftoverDinners(context){return Math.max(1,leftoverCookRecipe(context)?.dinners||1)}
/* Called where automatic picks are saved: keeps this week's extra recipes, drops past weeks and a Leftovers mark a group has replaced. */
function settleLeftovers(plan,live=leftoverLivePlan(plan.id)){
 if(Array.isArray(plan.leftoverDaysV1)){const keep=leftoverDays(live);if(!keep.length)delete plan.leftoverDaysV1;else if(keep.length!==plan.leftoverDaysV1.length)plan.leftoverDaysV1=keep}
 const week=leftoverWeekKey(plan);for(const field of ['leftoverPicksV1','leftoverExtrasV1'])if(plan[field]){const keep=Object.fromEntries(Object.entries(leftoverRecord(plan[field])).filter(([key])=>key>=week));if(Object.keys(keep).length)plan[field]=keep;else delete plan[field]}
 if(plan.leftoverCarryV1&&plan.leftoverCarryV1.week!==week)delete plan.leftoverCarryV1;
 if(!leftoversInUse(live))return;const current=leftoverRecord(leftoverRecord(plan.leftoverExtrasV1)[week]),next={...current};
 for(const cook of leftoverWeek(live,getDisplayedWeekdayMealsForPlan(live)).cooks.values()){const ids=cook.recipes.filter(recipe=>recipe.extra).map(recipe=>String(recipe.meal.id));if(!ids.length)continue;const old=leftoverRecord(current[cook.day]);next[cook.day]={...old,ids:[...ids,...(old.ids||[]).map(String).filter(id=>!ids.includes(id)&&meals.some(m=>String(m.id)===id))]}}
 if(JSON.stringify(next)!==JSON.stringify(current))plan.leftoverExtrasV1={...leftoverRecord(plan.leftoverExtrasV1),[week]:next};
}
/* What this week's cooking leaves for the first nights of the next one. */
function leftoverCarryOut(plan){
 if(!leftoverDays(plan).length)return null;const days={};
 for(const cook of leftoverWeek(plan,getDisplayedWeekdayMealsForPlan(plan)).cooks.values())for(const recipe of cook.recipes)for(const night of recipe.nights)if(night.next)days[night.day]={mealId:String(recipe.meal.id),name:String(recipe.meal.name||''),from:cook.day,gap:night.gap};
 return Object.keys(days).length?days:null;
}
function carryLeftovers(plan,days,oldStart,newStart){const due=new Date(oldStart);due.setDate(due.getDate()+7);delete plan.leftoverCarryV1;if(days&&cookingLocalDate(due)===cookingLocalDate(newStart))plan.leftoverCarryV1={week:cookingLocalDate(newStart),days}}
/* Changes which leftovers a night eats: a recipe's id, 'none', or null for the usual ones (an ordinary night gets its own meal back). One Undo step. */
function editLeftoverPicks(plan,week,changes){const all={...leftoverRecord(plan.leftoverPicksV1)},picks={...leftoverRecord(all[week])};for(const [day,value]of Object.entries(changes))if(value===null)delete picks[day];else picks[day]=String(value);if(Object.keys(picks).length)all[week]=picks;else delete all[week];if(Object.keys(all).length)plan.leftoverPicksV1=all;else delete plan.leftoverPicksV1}
function applyLeftoverPicks(plan,preview,changes){
 const week=leftoverWeekKey(plan);if(preview){servingTransaction(()=>editLeftoverPicks(mealPlans.find(p=>p.id===plan.id),week,changes));renderList({readOnly:true});return true}
 return changeTemporaryWeek(target=>{
  const cooked=new Set(getDisplayedWeekdayMealsForPlan(target).filter(leftoverMainEntry).map(entry=>entry.day)),taken=Object.entries(changes).filter(([day,value])=>value!==null&&cooked.has(day)).map(([day])=>day);if(taken.length)emptyWholeDays(target,taken);
  editLeftoverPicks(target,week,changes);
  for(const [day,value]of Object.entries(changes))if(value===null)for(const [key,slot]of Object.entries(weekSchedule(target).slots))if(key.startsWith(day+'::')&&slot.kind==='empty'){restoreEmptySlotCalendar(target,slot);delete target.weekSchedule.slots[key]}
 });
}
/* Week cards. */
function leftoverDayNames(days){return days.map(day=>day.slice(0,3)).join(', ')}
function leftoverCookLine(cook,recipe){const days=[...(recipe.extra?[]:[cook.day]),...recipe.nights.map(night=>night.day)];return days.length>1||cook.recipes.some(item=>item.extra&&item.dinners)?'For '+leftoverDayNames(days):''}
function leftoverDetail(text){const line=document.createElement('div');line.className='plan-detail leftover-detail';line.dataset.collapsedVisible='true';line.textContent=text;return line}
function leftoverScaleChip(plan,entry,preview){const badge=scaleBadgeText(planEntryMultiplier(plan,entry,preview));if(!badge)return null;const chip=document.createElement('button');chip.type='button';chip.className='plan-scale-badge leftover-scale-badge';chip.textContent=badge;chip.setAttribute('aria-label','Scaled '+badge.slice(1)+' times. Change scale');chip.onclick=event=>{event.preventDefault();event.stopPropagation();openPlanCardScale(plan,entry,preview)};return chip}
function leftoverCookOf(plan,entry,preview){return leftoverWeekFor(plan.id,preview?pendingContext(plan,entry).scaleDate:'')?.cooks.get(entry.day)||null}
/* The cooking night's card: which days its meal is for, then each extra recipe. */
function appendLeftoverDays(details,plan,entry,preview){
 const cook=entry.linkedTo||entry.batchExtra?null:leftoverCookOf(plan,entry,preview),recipe=cook?.recipes[0];if(!recipe||String(recipe.meal.id)!==String(entry.meal.id))return;
 const line=leftoverCookLine(cook,recipe);if(line)details.prepend(leftoverDetail(line));
}
function appendAlsoCook(body,plan,entry,extras,preview){
 const cook=extras.length?leftoverCookOf(plan,entry,preview):null;
 for(const extra of extras){
  const part=document.createElement('div');part.className='leftover-also-cook';holdToEditRecipe(part,extra.meal);const label=document.createElement('div');label.className='top-meal-category plan-card-group';label.textContent='Also cook';
  const title=document.createElement('div');title.className='plan-card-recipe';const name=document.createElement('button');name.type='button';name.className='mealname';name.textContent=extra.meal.name;name.dataset.rotationOccurrence=rotationOccurrenceKey({...extra,planId:plan.id});name.onclick=()=>openSavedMealRecipe(extra.meal,preview?pendingContext(plan,extra):cookingContext(plan.id,extra.day,extra.cat,extra.meal));
  title.append(name);const chip=leftoverScaleChip(plan,extra,preview);if(chip)title.append(chip);
  const details=planCardDetails(plan,extra,preview),recipe=cook?.recipes.find(item=>String(item.meal.id)===String(extra.meal.id)),line=recipe&&leftoverCookLine(cook,recipe);if(line)details.prepend(leftoverDetail(line));
  part.append(label,title,details);appendCompositeNames(part,plan,extra,[],preview);
  const actions=document.createElement('div');actions.className='shared-meal-action-grid leftover-extra-actions';actions.append(makeServingButton('Next recipe','shuffle',()=>replaceLeftoverExtra(plan,extra)),makeServingButton('Groceries','grocery',()=>openTopIngredientChooser(extra.meal,{week:groceryEntryWeek(plan,extra)})),makeServingButton('Scale','scale',()=>openPlanCardScale(plan,extra,preview)));part.append(actions);body.append(part);
 }
}
function replaceLeftoverExtra(plan,extra){
 const week=leftoverWeekKey(plan),day=extra.day,id=String(extra.meal.id),real=mealPlans.find(p=>p.id===plan.id),entries=getDisplayedWeekdayMealsForPlan(plan),shown=leftoverWeek(plan,entries).cooks.get(day)?.recipes.filter(item=>item.extra).map(item=>String(item.meal.id))||[];if(!shown.includes(id))return;
 const saved=leftoverRecord(leftoverRecord(leftoverRecord(real.leftoverExtrasV1)[week])[day]),skipped=[...new Set([...(saved.skipped||[]).map(String),id])],others=shown.filter(other=>other!==id);
 const trial={...plan,leftoverExtrasV1:{...leftoverRecord(plan.leftoverExtrasV1),[week]:{...leftoverRecord(leftoverRecord(plan.leftoverExtrasV1)[week]),[day]:{ids:others,skipped}}}},next=leftoverWeek(trial,entries).cooks.get(day)?.recipes.filter(item=>item.extra).map(item=>String(item.meal.id)).find(other=>!shown.includes(other));
 if(!next){showAppMessage('No other recipe is available for this cooking night.');return}
 servingTransaction(()=>{const target=mealPlans.find(p=>p.id===plan.id),all=leftoverRecord(target.leftoverExtrasV1);target.leftoverExtrasV1={...all,[week]:{...leftoverRecord(all[week]),[day]:{ids:shown.map(other=>other===id?next:other),skipped}}}});renderList({readOnly:true});
}
/* A leftovers night's card. */
function leftoverNightEntry(night){return {day:night.day,cat:null,meal:null,leftover:night}}
function fillLeftoverCard(body,card,title,plan,entry,preview){
 const night=entry.leftover,meal=night.meal||null,label=document.createElement('div');label.className='top-meal-category plan-card-group';label.textContent='Leftovers';body.insertBefore(label,title);card.classList.add('leftover-card');card.classList.toggle('empty-plan-card',!night.name);
 if(night.name){
  const name=document.createElement(meal?'button':'span');if(meal){name.type='button';name.onclick=()=>openSavedMealRecipe(meal,night.entry?(preview?pendingContext(plan,night.entry):cookingContext(plan.id,night.entry.day,night.entry.cat,night.entry.meal,night.entry.linkedTo)):null)}name.className='mealname';name.textContent=night.name;name.dataset.rotationOccurrence=rotationOccurrenceKey({planId:plan.id,day:night.day,meal:{id:meal?.id??night.mealId}});title.append(name);
  const details=document.createElement('div');details.className='plan-card-details';details.append(leftoverDetail(night.frozen?'From the freezer':'Cooked '+night.from));body.append(details);holdToEditRecipe(card,meal);
 }else{const dash=document.createElement('span');dash.className='mealname';dash.textContent='—';const none=document.createElement('span');none.className='empty-plan-note';none.textContent=night.skipped?'No scheduled meal':'Nothing left over yet';title.append(dash,none)}
 const toggle=planCardDisclosure(card,'Meal actions for '+(night.name||'leftovers')),panel=document.createElement('div');panel.className='expanded-meal-actions shared-meal-actions';panel.hidden=true;const grid=document.createElement('div');grid.className='shared-meal-action-grid';
 const picked=Object.hasOwn(leftoverPicks(plan),night.day)||night.skipped,ordinary=leftoverDayGroups(plan,night.day).length>0,change=value=>applyLeftoverPicks(plan,preview,{[night.day]:value});
 grid.append(makeServingButton(night.name?'Change meal':'Choose meal','shuffle',()=>openWeekdayMealChooser(night.day,null,null,true,{...(preview?{futurePlan:plan}:{}),cardIdentity:card.dataset.cardIdentity})));
 if(night.name)grid.append(makeServingButton('Empty day','skip-meal',()=>change('none')));
 if(night.skipped||picked&&ordinary)grid.append(makeServingButton('Restore meal','restore-meal',()=>change(null)));
 if(meal&&!meal.temporaryMeal){const bad=makeServingButton('Bad leftovers','thumb-down',()=>toggleBadLeftovers(meal));bad.setAttribute('aria-pressed',String(meal.badLeftovers===true));grid.append(bad)}
 if(!night.name&&!ordinary)grid.append(makeServingButton('Choose meal groups','add',()=>openRecurringDayEditor(night.day)));
 panel.append(grid);toggle.onclick=event=>{event.preventDefault();event.stopPropagation();togglePlanCard(card,panel.hidden)};card.append(panel);setPlanCardExpanded(card,expandedPlanCards.has(card.dataset.cardIdentity));
}
/* Bad leftovers: the recipe stays in the rotation but is not picked for a cooking night that feeds other nights. This week's meals stay. */
function toggleBadLeftovers(meal){
 const current=meals.find(m=>String(m.id)===String(meal.id));if(!current)return;const marked=current.badLeftovers!==true;snapshot();for(const cat of new Set(sharedRecipeMembers(current).map(m=>m.cat).filter(Boolean)))holdGroupWeek(cat);
 assignSharedRecipeFields(current,{badLeftovers:marked?true:undefined});saveActiveMealPlan();persist();renderList({readOnly:true});showServingUndoToast(marked?current.name+' won’t be picked when a night is cooked for leftovers.':current.name+' can be picked for leftovers again.');
}
/* To-dos: freeze on the cooking night what is eaten more than 3 days later, and defrost it the day before. */
function leftoverTaskRows(real,plan,entries,preview){
 const week=leftoverWeek(plan,entries),start=mealPlanWeekStart(plan),tab=String(plan.name||'').trim().toLowerCase(),word=!showMealPlanTabs?'dinner':['breakfast','lunch','dinner','supper'].includes(tab)?tab:'',rows=[],row=(entry,day,task)=>{const scheduled=cookingLocalDate(cookingDateInWeek(day,start)),key=JSON.stringify([rotationOccurrenceKey({planId:plan.id,day,meal:entry.meal,linkedTo:entry.linkedTo}),scheduled,'',task.id]);rows.push({plan:real,entry,task,key,preview:preview===true,due:cookingLocalDate(makeAheadDueDate(parseCookingLocalDate(scheduled),task)),scheduled,complete:makeAheadTaskComplete(real,key)})};
 for(const cook of week.cooks.values()){const late=cook.recipes.flatMap(recipe=>recipe.nights).filter(night=>night.gap>LEFTOVER_FRIDGE_DAYS).sort((a,b)=>a.gap-b.gap).map(night=>night.day.slice(0,3));if(!late.length)continue;
  const list=late.length>1?late.slice(0,-1).join(', ')+' and '+late.at(-1):late[0];row(cook.parent,cook.day,{id:'leftover-freeze',description:word?'Freeze '+list+' '+word+(late.length>1?word==='lunch'?'es':'s':''):'Freeze leftovers for '+list,daysBefore:0,leftover:'freeze'})}
 for(const night of week.nights.values())if(night.frozen&&night.name)row({day:night.day,cat:null,meal:night.meal||{id:night.mealId,name:night.name}},night.day,{id:'leftover-thaw',description:'Defrost '+night.name,daysBefore:1,leftover:'thaw'});
 return rows;
}
/* The Scale window's 'Eat the leftovers on' circles (her note 2026-12-24: each in its day's own color). Tapping one works the week out again, so the circles
   always show what will be saved. Returns null when leftovers are not in use for this meal. */
function leftoverEatRow({meal,context,onChange}){
 if(!context||context.parentId||String(context.planId)!==String(activePlanId)||meal.temporaryMeal)return null;
 const live=leftoverLivePlan(context.planId),end=new Date(mealPlanWeekStart(live));end.setDate(end.getDate()+7);const preview=!!context.scaleDate&&context.scaleDate>=cookingLocalDate(end),source=preview?previewMealPlanAdvance(null,null,live.id):{plan:live,entries:getDisplayedWeekdayMealsForPlan(live)};if(!source||!leftoversInUse(source.plan))return null;
 const plan=source.plan,id=String(meal.id),days=orderedDays(),week=leftoverWeekKey(plan),saved=leftoverPicks(plan),base=preview?null:getDisplayedWeekdayMealsForPlan(plan,null,null,null,true),start=mealPlanWeekStart(plan),today=cookingLocalDate(new Date()),changes={};
 const work=()=>{const picks={...saved};for(const [day,value]of Object.entries(changes))if(value===null)delete picks[day];else picks[day]=value;
  let entries=source.entries.filter(entry=>!entry.batchExtra&&!(changes[entry.day]!=null));if(base)for(const [day,value]of Object.entries(changes))if(value===null&&!entries.some(entry=>entry.day===day))entries=entries.concat(base.filter(entry=>entry.day===day&&!entry.batchExtra));
  return leftoverWeek({...plan,leftoverPicksV1:{...leftoverRecord(plan.leftoverPicksV1),[week]:picks}},entries)};
 const find=result=>result.cooks.get(context.day)?.recipes.find(recipe=>String(recipe.meal.id)===id);let now=work();if(!find(now)||!now.nights.size)return null;/* S334: only in a week with leftovers nights, also when a night changed by hand went back to a group */
 const box=document.createElement('div');box.className='leftover-eat-on';const label=document.createElement('div');label.className='leftover-eat-label';label.textContent='Eat the leftovers on';const row=document.createElement('div');row.className='leftover-day-circles';box.append(label,row);
 const flagged=leftoverDays(plan),at=days.indexOf(context.day),draw=()=>{row.replaceChildren();const recipe=find(now),eaten=new Set((recipe?.nights||[]).map(night=>night.day));/* S334: the cooking day itself is not lit, nothing is left over yet */
  for(const day of days){const on=eaten.has(day),index=days.indexOf(day),fixed=index<=at||cookingLocalDate(cookingDateInWeek(day,start))<today||preview&&!flagged.includes(day)&&!Object.hasOwn(saved,day),b=document.createElement('button');b.type='button';b.className='leftover-day-circle';b.textContent=day.slice(0,3);b.setAttribute('aria-label',day);b.setAttribute('aria-pressed',String(on));b.disabled=fixed;if(on)b.style.background=colorForDay(day);b.onclick=()=>toggle(day,on);row.append(b)}};
 const toggle=(day,on)=>{
  if(!on)changes[day]=id;else{
   delete changes[day];const other=find(work())?.nights.some(night=>night.day===day);/* back to the night's own plan first; if that is this recipe again, the next recipe or nothing */
   if(other||Object.hasOwn(saved,day)&&saved[day]===id){if(Object.hasOwn(saved,day))changes[day]=null;if(find(work())?.nights.some(night=>night.day===day)){const rest=(now.cooks.get(context.day)?.recipes||[]).filter(recipe=>String(recipe.meal.id)!==id);changes[day]=rest.length?String(rest[0].meal.id):'none'}}}
  if(Object.hasOwn(changes,day)&&(changes[day]===null?!Object.hasOwn(saved,day):saved[day]===changes[day]))delete changes[day];
  now=work();draw();onChange?.(Math.max(1,find(now)?.dinners||1));row.children[days.indexOf(day)]?.focus({preventScroll:true})};
 draw();return {box,dinners:()=>Math.max(1,find(now)?.dinners||1),changed:()=>Object.keys(changes).length>0,commit:()=>applyLeftoverPicks(plan,preview,{...changes})};
}
