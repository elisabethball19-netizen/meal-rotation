const UP_NEXT_ORDER_KEY='mealRotationUpNextOrderV1',GROUP_ROTATION_KEY='mealRotationGroupRotationV1',SIDE_GROUPS_KEY='mealRotationSideGroupsV1';
const timePreferencesStorageKey='mealRotationTimeVisibilityV1';
const previousMarinateVisibility=localStorage.getItem('mealRotationShowMarinateV1')==='true';
let timeDisplayPrefs={top:{cooking:false,marinate:previousMarinateVisibility},category:{cooking:false,marinate:previousMarinateVisibility},all:{cooking:false,marinate:false}};
function setTimeDisplayPrefs(next){
  for(const view of ['top','category','all'])for(const field of ['cooking','marinate']){
    if(next&&next[view]&&typeof next[view][field]==='boolean')timeDisplayPrefs[view][field]=next[view][field];
  }
}
try{setTimeDisplayPrefs(JSON.parse(localStorage.getItem(timePreferencesStorageKey)||'null'))}catch(e){}
function saveTimeDisplayPrefs(){try{localStorage.setItem(timePreferencesStorageKey,JSON.stringify(timeDisplayPrefs))}catch(e){}}
const cookedDateVisibilityKey='mealRotationShowLastCookedV1';
let showLastCooked=localStorage.getItem(cookedDateVisibilityKey)!=='false';
const manualRecipeOrderingKey='mealRotationManualRecipeOrderingV1';
let manualRecipeOrdering=false; // setting removed 2026-11-23; saved value ignored
function saveManualRecipeOrdering(){}
const ratingVisibilityKey='mealRotationShowRatingsV1';/* S473: my stars on closed rows of the Recipes page */
let showRatings=localStorage.getItem(ratingVisibilityKey)!=='false';
function saveRatingVisibility(){try{localStorage.setItem(ratingVisibilityKey,String(showRatings))}catch(e){}}
function saveLastCookedVisibility(){try{localStorage.setItem(cookedDateVisibilityKey,String(showLastCooked))}catch(e){}}
const mealChooserSortKey='mealRotationChooserCookedSortV1';
const mealChooserUndatedKey='mealRotationChooserIncludeUndatedV1';
let mealChooserSort=['oldest','newest','original'].includes(localStorage.getItem(mealChooserSortKey))?localStorage.getItem(mealChooserSortKey):'oldest';
let mealChooserIncludeUndated=localStorage.getItem(mealChooserUndatedKey)!=='false';

let groceryUndo=null;let topCounts={};try{const ts=JSON.parse(localStorage.getItem('mealRotationTopCountsV1')||'{}');if(ts&&typeof ts==='object')topCounts=ts}catch(e){}function getTopCount(c){return Number.isFinite(Number(topCounts[c]))?Math.max(0,Math.min(10,Number(topCounts[c]))):1}function saveTopCounts(){try{localStorage.setItem('mealRotationTopCountsV1',JSON.stringify(topCounts))}catch(e){}}const weekdays=['Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday'];let weekdayCategories={};try{const wc=JSON.parse(localStorage.getItem('mealRotationWeekdayCategoriesV1')||'{}');if(wc&&typeof wc==='object')weekdayCategories=wc}catch(e){}// Optional recipe labels and per-plan weekday group filters.
const weekdayRecipeFiltersKey='mealRotationWeekdayRecipeFiltersV1';
let weekdayRecipeFilters={};try{weekdayRecipeFilters=JSON.parse(localStorage.getItem(weekdayRecipeFiltersKey)||'{}')||{}}catch(e){}
function saveWeekdayRecipeFilters(){try{localStorage.setItem(weekdayRecipeFiltersKey,JSON.stringify(weekdayRecipeFilters))}catch(e){}saveActiveMealPlan()}
const recipeLabelCatalogKey='mealRotationRecipeLabelCatalogV1';
let recipeLabelCatalog=[];try{const saved=JSON.parse(localStorage.getItem(recipeLabelCatalogKey)||'[]');if(Array.isArray(saved))recipeLabelCatalog=saved.filter(x=>typeof x==='string'&&x.trim()).map(x=>x.trim())}catch(e){}
function labelKey(x){return String(x).trim().replace(/\s+/g,' ').toLocaleLowerCase()}
function allRecipeLabels(){const result=new Map();for(const name of [...recipeLabelCatalog,...meals.flatMap(m=>Array.isArray(m.labels)?m.labels:[])]){const value=String(name).trim().replace(/\s+/g,' ');if(value&&!result.has(labelKey(value)))result.set(labelKey(value),value)}return [...result.values()].sort((a,b)=>a.localeCompare(b))}
function saveRecipeLabelCatalog(){localStorage.setItem(recipeLabelCatalogKey,JSON.stringify(recipeLabelCatalog))}

function recipeLabels(meal){return Array.isArray(meal.labels)?meal.labels.map(x=>String(x).trim()).filter(Boolean):[]}
// Legacy label fields remain restorable, but no longer constrain rotation.
function recipeMatchesFilters(){return true}
// Optional stable identities leave the existing name-based group memberships intact.
const GROUP_IDENTITIES_KEY='mealRotationGroupIdentitiesV1';
function readGroupIdentities(){const raw=localStorage.getItem(GROUP_IDENTITIES_KEY);if(!raw)return Object.create(null);const value=JSON.parse(raw);if(!value||Array.isArray(value)||typeof value!=='object'||Object.values(value).some(id=>typeof id!=='string'||!id))throw Error('Saved group identities could not be read. Restore a backup before changing side preferences.');return Object.assign(Object.create(null),value)}
function groupIdentity(name,create=false){const ids=readGroupIdentities();if(!Object.hasOwn(ids,name)&&create){ids[name]='group-'+(crypto.randomUUID?.()||Date.now()+'-'+Math.random().toString(36).slice(2));localStorage.setItem(GROUP_IDENTITIES_KEY,JSON.stringify(ids))}return Object.hasOwn(ids,name)?ids[name]:null}
function groupNameForIdentity(id){const ids=readGroupIdentities();return cats.find(cat=>Object.hasOwn(ids,cat)&&ids[cat]===id)||null}
function renameGroupIdentity(oldName,newName){const ids=readGroupIdentities();if(Object.hasOwn(ids,oldName)){ids[newName]=ids[oldName];delete ids[oldName];localStorage.setItem(GROUP_IDENTITIES_KEY,JSON.stringify(ids))}const next=JSON.parse(JSON.stringify(occurrenceScales));let changed=false;for(const entry of Object.values(next.occurrences))if(entry.context.cat===oldName){entry.context.cat=newName;changed=true}if(changed)writeOccurrenceScales(next)}
function removeGroupIdentity(name){const ids=readGroupIdentities();if(Object.hasOwn(ids,name)){delete ids[name];localStorage.setItem(GROUP_IDENTITIES_KEY,JSON.stringify(ids))}}
// The backed-up role points to an existing group ID; display names remain editable.
const BUILTIN_SIDES_ROLE='mealRotationBuiltinSidesGroupV1';
let builtinSidesMigrationNotice='';
function builtinSidesGroup(){const id=JSON.parse(localStorage.getItem(BUILTIN_SIDES_ROLE)||'null');return id?groupNameForIdentity(id):null}
function isBuiltinSides(cat){const id=JSON.parse(localStorage.getItem(BUILTIN_SIDES_ROLE)||'null');return !!id&&!!cat&&groupIdentity(cat)===id}
function initializeBuiltinSides(){
 if(mealPersistence.paused)return;
 const ids=readGroupIdentities(),role=JSON.parse(localStorage.getItem(BUILTIN_SIDES_ROLE)||'null');if(role){if(!groupNameForIdentity(role))builtinSidesMigrationNotice='The saved Sides group could not be found. No groups were changed. Restore a backup to recover it.';return}
 const matches=cats.filter(cat=>cat.trim().toLocaleLowerCase()==='sides');
 if(matches.length>1){builtinSidesMigrationNotice='Multiple groups are named Sides (ignoring case). No groups were merged. Rename one to disambiguate, then reload.';return}
 const name=matches[0]||'Sides',adding=!matches.length,next={...ids,[name]:ids[name]||'group-'+(crypto.randomUUID?.()||Date.now()+'-'+Math.random().toString(36).slice(2))};if(adding)cats.push(name);
 mealPersistence.transaction(()=>{localStorage.setItem(GROUP_IDENTITIES_KEY,JSON.stringify(next));localStorage.setItem(BUILTIN_SIDES_ROLE,JSON.stringify(next[name]));if(adding)localStorage.setItem('mealRotationDataV1',JSON.stringify({cats,active,meals}))});
}
function builtinSidePreferenceResult(plan,day,entries){
 const side=builtinSidesGroup(),paired=side&&pairedMainGroup(plan,day,side),parents=entries.filter(entry=>entry.day===day&&entry.cat!==side&&(!paired||entry.cat===paired)&&entry.linkedTo==null&&normalizeServeWith(entry.meal?.serveWith).length),sets=new Map();
 for(const parent of parents){const values=normalizeServeWith(parent.meal.serveWith);sets.set(JSON.stringify(values.map(serveWithWords).sort()),values)}
 return {preferences:sets.size===1?[...sets.values()][0]:[],conflict:sets.size>1};
}
function builtinSideProvenance(plan,day,cat,mealId){
 const key=weekdaySlotKey(day,cat),choice=plan.cycleSlotChoices?.[key];
 if(choice?.sideSelection==='manual'||manualWeekdayMealChoice(plan,day,cat,mealId))return 'manual';
 if(choice?.sideSelection==='automatic'||choice?.substitution===false)return 'automatic';
 const state=plan.dependentSideState?.[dependentSideKey(day,cat)];if(state?.automatic&&state.mealId===String(mealId))return 'automatic';
 const raw=plan.weekdayCategories?.[day],groups=Array.isArray(raw)?raw:[raw],chosen=plan.weekdayMealOverrides?.[key]??(groups[0]===cat?plan.weekdayMealOverrides?.[day]:null);
 return chosen==null&&!plan.cycleRetainedSlots?.[key]?'automatic':'unknown';
}
function renameDependentGroupState(oldName,newName){
 const id=groupIdentity(newName),relevant=id===JSON.parse(localStorage.getItem(BUILTIN_SIDES_ROLE)||'null')||mealPlans.some(p=>Object.values(p.sideGroupPairs||{}).some(pairs=>Object.hasOwn(pairs,id)||Object.values(pairs).includes(id)));if(!id||!relevant)return;
 for(const plan of mealPlans){for(const day of weekdays)for(const field of ['cycleRetainedSlots','cycleSlotChoices']){const map=plan[field],old=weekdaySlotKey(day,oldName);if(map&&Object.hasOwn(map,old)){map[weekdaySlotKey(day,newName)]=map[old];delete map[old]}}
  for(const key of Object.keys(plan.favoriteRotationScores||{})){let parts;try{parts=JSON.parse(key)}catch(e){continue}if(Array.isArray(parts)&&parts[0]===oldName){parts[0]=newName;plan.favoriteRotationScores[JSON.stringify(parts)]=plan.favoriteRotationScores[key];delete plan.favoriteRotationScores[key]}}
 }
}

function pairedMainGroup(plan,day,side){const sideId=groupIdentity(side),parent=sideId&&groupNameForIdentity(plan.sideGroupPairs?.[day]?.[sideId]);const raw=plan.weekdayCategories?.[day],groups=Array.isArray(raw)?raw:[raw];return parent&&parent!==side&&groups.includes(side)&&groups.includes(parent)?parent:null}
// Offline title vocabulary. Each row is bidirectional; custom terms match whole phrases.
const SERVE_WITH_SYNONYMS=[
 ['potato','potatoes','mash','mashed','spud','spuds'],
 ['rice','pilaf','risotto'],
 ['pasta','noodle','noodles','spaghetti','macaroni','penne','linguine','fettuccine'],
 ['vegetable','vegetables','veggie','veggies','broccoli','carrot','carrots','green beans','cauliflower'],
 ['bread','roll','rolls','biscuit','biscuits','toast','garlic bread']
];
function serveWithWords(value){return String(value||'').normalize('NFKC').toLowerCase().replace(/[’']/g,'').replace(/[^\p{L}\p{N}]+/gu,' ').trim().split(/\s+/).filter(Boolean).map(word=>word.length>4&&word.endsWith('ies')?word.slice(0,-3)+'y':word.length>4&&/(oes|ches|shes|xes|zes)$/.test(word)?word.slice(0,-2):word.length>3&&word.endsWith('s')&&!/(ss|us|is)$/.test(word)?word.slice(0,-1):word).join(' ')}
// Simple sides are separate from legacy Serve with keywords and linked recipes.
function simpleSideId(){return 'side-'+(crypto.randomUUID?.()||Date.now()+'-'+Math.random().toString(36).slice(2))}
function simpleSideNameKey(name){return String(name).trim().normalize('NFKC').toLocaleLowerCase()}
function copySimpleSides(value){return JSON.parse(JSON.stringify(Array.isArray(value)?value:[]))}
function simpleSideIngredients(text,previous=[],fallback=[]){
 const ids=new Set(previous.map(item=>item.id)),pool=[...previous,...fallback.filter(item=>!ids.has(item.id))],available=new Map();for(const ingredient of pool){if(!available.has(ingredient.text))available.set(ingredient.text,[]);available.get(ingredient.text).push(ingredient)}
 /* v647: an item switched off in Edit groceries stays off (off:true = listed on the side, not added to the shopping list) */
 return String(text).split(/\r?\n/).map(line=>line.trim()).filter(Boolean).map(text=>{const old=available.get(text)?.shift();return {id:old?.id||simpleSideId(),text,...(old?.off===true?{off:true}:{})}});
}
function mergeSimpleSide(list,side){
 const existing=list.find(item=>item.id===side.id)||list.find(item=>simpleSideNameKey(item.name)===simpleSideNameKey(side.name));
 const result={...side,id:existing?.id||side.id,ingredients:simpleSideIngredients(side.ingredients.map(item=>item.text).join('\n'),existing?.ingredients||[],side.ingredients)};
 return {sides:existing?list.map(item=>item===existing?result:item):[...list,result],side:result};
}
function simpleSideOccurrenceKey(plan,entry,calendar=plan.rotationCalendar){return JSON.stringify([...JSON.parse(groceryOccurrenceIdentity(plan,entry)),cookingLocalDate(scheduledOccurrenceDate({...entry,planId:plan.id},calendar))])}
function simpleSidesForEntry(plan,entry){if(plan.servingSidesV1?.[simpleSideOccurrenceKey(plan,entry)])return plan.servingSidesV1[simpleSideOccurrenceKey(plan,entry)].filter(s=>s.type==='simple').map(({id,name,ingredients})=>({id,name,ingredients}));if(Array.isArray(entry.meal.serveWithEntriesV1))return servingSides(plan,entry).filter(side=>side.type==='simple');return plan.simpleSideOccurrences?.[simpleSideOccurrenceKey(plan,entry)]||[]}
function initializeSimpleSideOccurrence(plan,entry,calendar=plan.rotationCalendar){
 const sides=copySimpleSides(entry.meal.simpleSides);if(!sides.length&&!plan.simpleSideOccurrences)return;
 plan.simpleSideOccurrences={...(plan.simpleSideOccurrences||{}),[simpleSideOccurrenceKey(plan,entry,calendar)]:sides};
}
function inheritNewSimpleSideOccurrences(plan,entries,before,calendar){
 if(restoringRotationCalendars||before?.version!==2)return;
 for(const entry of entries){const key=rotationOccurrenceKey({...entry,planId:plan.id});if(!Object.hasOwn(before.occurrences||{},key)||before.occurrences[key]!==calendar.occurrences[key])initializeSimpleSideOccurrence(plan,entry,calendar)}
}
function restoreSimpleSideOccurrence(plan,entry,old,calendar,prior){
 const key=simpleSideOccurrenceKey(plan,entry,calendar),oldKey=simpleSideOccurrenceKey(old,entry,prior);
 if(Object.hasOwn(old.simpleSideOccurrences||{},oldKey))plan.simpleSideOccurrences={...(plan.simpleSideOccurrences||{}),[key]:copySimpleSides(old.simpleSideOccurrences[oldKey])};
 else if(plan.simpleSideOccurrences)delete plan.simpleSideOccurrences[key];
}
function appendSimpleSideNames(parent,plan,entry){
 const sides=simpleSidesForEntry(plan,entry);if(!sides.length)return;
 for(const side of sides){const line=document.createElement('div');line.className='top-inline-linked simple-side-names';line.textContent=side.name;parent.append(line)}
}
function simpleSideDefaultsFingerprint(meal){return JSON.stringify(sharedRecipeMembers(meal).map(record=>[String(record.id),record.simpleSides||[]]))}
function applySimpleSideMutation(change){
 const plan=mealPlans.find(plan=>plan.id===change.target.planId),entry=plan&&recipePlanEntries(plan.id).find(entry=>entry.day===change.target.day&&entry.cat===change.target.cat&&String(entry.meal.id)===change.target.mealId&&String(entry.linkedTo||'')===change.target.parentId);
 if(!entry||simpleSideOccurrenceKey(plan,entry)!==change.target.key)throw Error('This scheduled meal changed. Cancel and reopen Serve with.');
 if(JSON.stringify(simpleSidesForEntry(plan,entry))!==change.baseline)throw Error('These sides changed. Cancel and reopen Serve with.');
 validateSimpleSides(change.sides);
 if(change.defaults){validateSimpleSides(change.defaults);if(simpleSideDefaultsFingerprint(entry.meal)!==change.defaultsBaseline)throw Error('Recipe defaults changed. Cancel and reopen Serve with.');assignSharedRecipeFields(entry.meal,{simpleSides:change.defaults})}
 plan.simpleSideOccurrences={...(plan.simpleSideOccurrences||{}),[change.target.key]:copySimpleSides(change.sides)};
}
function simpleSideDialogClose(dialog,label){
 const close=document.createElement('button');close.type='button';close.className='dialog-heading-add';setIconButton(close,'cancel',label);close.onclick=()=>dialog.close();dialog.panel.firstElementChild.append(close);return close;
}
function editSimpleSide(side,onSave){
 const d=recipeBulkDialog(side?'Edit side (just a name)':'Add a side (just a name)');simpleSideDialogClose(d,'Cancel side edit');
 const fields=document.createElement('div');fields.className='recipe-bulk-fields simple-side-fields';
 const name=document.createElement('input');name.type='text';name.setAttribute('aria-label','Side name');name.placeholder='Side name';name.required=true;name.value=side?.name||'';
 const ingredients=document.createElement('textarea');ingredients.className='ingredients-input';ingredients.setAttribute('aria-label','Side ingredients (optional)');ingredients.placeholder='Optional ingredients, one per line';ingredients.value=(side?.ingredients||[]).map(item=>item.text).join('\n');
 const label=document.createElement('label');label.textContent='Name';label.append(name);const ingredientLabel=document.createElement('label');ingredientLabel.textContent='Ingredients (optional)';ingredientLabel.append(ingredients);fields.append(label,ingredientLabel);
 const error=document.createElement('p');error.className='recipe-bulk-error';error.setAttribute('role','status');const actions=document.createElement('div');actions.className='meal-unified-actions';const save=document.createElement('button'),cancel=document.createElement('button');save.type=cancel.type='button';setIconButton(save,'save','Confirm side');setIconButton(cancel,'cancel','Cancel side edit');cancel.onclick=()=>d.close();
 save.onclick=()=>{if(!name.value.trim()){error.textContent='Enter a side name.';name.setAttribute('aria-invalid','true');name.focus();return}
  const next={id:side?.id||simpleSideId(),name:name.value.trim(),ingredients:simpleSideIngredients(ingredients.value,side?.ingredients||[])};
  onSave(next);d.close();
 };actions.append(save,cancel);d.panel.append(fields,error,actions);name.focus({preventScroll:true});
}
function buildSimpleSideControls(parent,value,onChange){
 let draft=copySimpleSides(value);const section=document.createElement('div');section.className='simple-side-controls';const heading=document.createElement('strong');heading.textContent='Sides with just a name';const list=document.createElement('div');list.className='meal-editor-chips simple-side-list';const add=document.createElement('button');add.type='button';add.className='smallbtn';add.textContent='Add just a name';
 const update=()=>{list.replaceChildren();for(const side of draft){const row=document.createElement('span');row.className='simple-side-row';const edit=document.createElement('button');edit.type='button';edit.className='meal-editor-chip';edit.textContent=side.name;edit.setAttribute('aria-label','Edit side '+side.name);edit.onclick=()=>editSimpleSide(side,next=>{const match=draft.find(item=>item.id!==side.id&&simpleSideNameKey(item.name)===simpleSideNameKey(next.name));draft=match?mergeSimpleSide(draft.filter(item=>item.id!==side.id),{...next,id:match.id}).sides:draft.map(item=>item.id===side.id?next:item);update();onChange(copySimpleSides(draft))});const remove=document.createElement('button');remove.type='button';remove.className='meal-editor-inline-icon';setIconButton(remove,'delete','Remove side '+side.name);remove.onclick=()=>{draft=draft.filter(item=>item.id!==side.id);update();onChange(copySimpleSides(draft))};row.append(edit,remove);list.append(row)}};
 add.onclick=()=>editSimpleSide(null,side=>{draft=mergeSimpleSide(draft,side).sides;update();onChange(copySimpleSides(draft))});
 section.append(heading,list,add);parent.append(section);update();return {readDraft:()=>copySimpleSides(draft)};
}
function openOccurrenceServeWith(planId,entry,expectedKey=null){
 const plan=mealPlans.find(plan=>plan.id===planId);if(!plan||!recipePlanEntries(planId).some(item=>item.day===entry.day&&item.cat===entry.cat&&String(item.meal.id)===String(entry.meal.id)&&String(item.linkedTo||'')===String(entry.linkedTo||'')))return;
 const key=simpleSideOccurrenceKey(plan,entry);if(expectedKey&&key!==expectedKey){showAppMessage('This scheduled meal changed. Reopen sides.');return}
 const target={planId,day:entry.day,cat:entry.cat,mealId:String(entry.meal.id),parentId:String(entry.linkedTo||''),key},baseSides=copySimpleSides(simpleSidesForEntry(plan,entry)),baseline=JSON.stringify(baseSides),baseDefaults=copySimpleSides(entry.meal.simpleSides),defaultsBaseline=simpleSideDefaultsFingerprint(entry.meal);
 const d=recipeBulkDialog('Sides for '+(entry.meal.name||'meal'));d.panel.classList.add('occurrence-side-editor');simpleSideDialogClose(d,'Close sides');
 const body=document.createElement('div');body.className='recipe-bulk-fields simple-side-fields';const list=document.createElement('div');list.className='simple-side-list';body.append(list);
 const linked=(entry.meal.linkedMealIds||[]).map(id=>meals.find(meal=>String(meal.id)===String(id))?.name).filter(Boolean);if(linked.length){const names=document.createElement('p');names.className='top-inline-linked';names.textContent='Linked recipes: '+linked.join(' · ');body.append(names)}
 const name=document.createElement('input');name.type='text';name.setAttribute('aria-label','Side name');const label=document.createElement('label');label.textContent='Side name';label.append(name);
 const ingredientDetails=document.createElement('details'),summary=document.createElement('summary');summary.append(document.createTextNode('Ingredients (optional)'));summary.insertAdjacentHTML('beforeend','<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m6 9 6 6 6-6"/></svg>');const ingredients=document.createElement('textarea');ingredients.className='ingredients-input';ingredients.placeholder='One ingredient per line';ingredients.setAttribute('aria-label','Side ingredients (optional)');ingredientDetails.append(summary,ingredients);body.append(label,ingredientDetails);
 const question=document.createElement('p');question.className='simple-side-question';const scopes=document.createElement('div');scopes.className='meal-dialog-radio-choices';const radios=[];
 for(const [value,text]of [['always','Always'],['once','This time only']]){const row=document.createElement('label'),radio=document.createElement('input');radio.type='radio';radio.name='simple-side-scope';radio.value=value;radio.checked=value==='once';row.append(radio,document.createTextNode(text));scopes.append(row);radios.push(radio)}
 const error=document.createElement('p');error.className='recipe-bulk-error';error.setAttribute('role','status');const actions=document.createElement('div');actions.className='meal-unified-actions';const save=document.createElement('button'),cancel=document.createElement('button');save.type=cancel.type='button';setIconButton(save,'save','Save sides');setIconButton(cancel,'cancel','Cancel side edit');cancel.onclick=()=>d.close();actions.append(save,cancel);if(!(entry.meal?.temporaryMeal===true||/^once-/.test(String(entry.meal?.id||''))))body.append(question,scopes);/* v649: no 'Always' question for a one-time meal ('This time only' stays selected) */d.panel.append(body,error,actions);
 let selected=null,pending=copySimpleSides(baseSides),busy=false,finished=false,prepared=null;const newId=simpleSideId(),defaultIds=new Set();
 const update=()=>{const valid=!!name.value.trim(),dirty=JSON.stringify(pending)!==baseline;question.hidden=scopes.hidden=!!selected||!valid;question.textContent='Always serve '+name.value.trim()+' with '+entry.meal.name+'?';save.disabled=busy||(!valid&&(!dirty||!!ingredients.value.trim()||!!name.value));};
 function stage(){
  if(!name.value.trim()){if(name.value||ingredients.value.trim())throw Error('Enter a side name.');return}
  const fingerprint=JSON.stringify([selected?.id||newId,name.value.trim(),ingredients.value]);if(prepared?.fingerprint!==fingerprint)prepared={fingerprint,side:{id:selected?.id||newId,name:name.value.trim(),ingredients:simpleSideIngredients(ingredients.value,selected?.ingredients||[])}};
  const side=prepared.side,match=pending.find(item=>item.id!==side.id&&simpleSideNameKey(item.name)===simpleSideNameKey(side.name));
  if(selected)pending=pending.filter(item=>item.id!==selected.id);
  const merged=mergeSimpleSide(pending,match?{...side,id:match.id}:side);pending=merged.sides;
  if(!selected){if(radios[0].checked)defaultIds.add(merged.side.id);else defaultIds.delete(merged.side.id);}
 }
 function renderSides(){list.replaceChildren();for(const side of pending){const row=document.createElement('div');row.className='simple-side-row';const text=document.createElement('span');text.textContent=side.name;const edit=document.createElement('button');edit.type='button';edit.className='meal-editor-inline-icon';setIconButton(edit,'rename','Edit side '+side.name);edit.onclick=()=>{try{stage();selected=pending.find(item=>item.id===side.id)||side;name.value=selected.name;ingredients.value=selected.ingredients.map(item=>item.text).join('\n');ingredientDetails.open=false;error.textContent='';prepared=null;renderSides();update();name.focus({preventScroll:true})}catch(e){error.textContent=e.message}};const remove=document.createElement('button');remove.type='button';remove.className='meal-editor-inline-icon';setIconButton(remove,'delete','Remove side '+side.name);remove.onclick=()=>{if(busy)return;pending=pending.filter(item=>item.id!==side.id);defaultIds.delete(side.id);if(selected?.id===side.id){selected=null;name.value='';ingredients.value='';prepared=null}renderSides();update()};row.append(text,edit,remove);list.append(row)}}
 save.onclick=()=>{if(busy||finished||!d.overlay.isConnected||save.disabled)return;busy=true;update();error.textContent='';const prior=copySimpleSides(pending),priorDefaults=new Set(defaultIds);
  try{stage();let sides=copySimpleSides(pending),defaults=copySimpleSides(baseDefaults);for(const id of defaultIds){const side=sides.find(item=>item.id===id);if(!side)continue;const merged=mergeSimpleSide(defaults,side);defaults=merged.sides;sides=sides.map(item=>item.id===id?merged.side:item)}
   applyRecipeBulk([target.mealId],{}, {render:false,simpleSides:{target,baseline,sides,...(defaultIds.size?{defaults,defaultsBaseline}:{})}});finished=true;d.close();renderList();
  }catch(e){pending=prior;defaultIds.clear();for(const id of priorDefaults)defaultIds.add(id);error.textContent='Sides could not be saved: '+e.message+' Your draft is still here.'}finally{busy=false;update()}
 };name.oninput=update;ingredients.oninput=()=>{prepared=null;update()};renderSides();update();name.focus({preventScroll:true});
}

function normalizeServeWith(value){return [...new Map((Array.isArray(value)?value:[]).filter(v=>typeof v==='string').map(v=>v.trim()).filter(v=>serveWithWords(v)).map(v=>[serveWithWords(v),v])).values()]}
function serveWithMatches(title,preferences,derived=null){
 const key=derived&&JSON.stringify([title,preferences]);if(derived?.matches.has(key))return derived.matches.get(key);
 const text=' '+serveWithWords(title)+' ',result=normalizeServeWith(preferences).some(value=>{const term=serveWithWords(value),exact=text.includes(' '+term+' ');if(exact)return true;return SERVE_WITH_SYNONYMS.some(words=>words.some(word=>serveWithWords(word)===term)&&words.some(word=>text.includes(' '+serveWithWords(word)+' ')))});
 if(derived)derived.matches.set(key,result);return result;
}
function sideServeWith(plan,day,side,entries){const parent=pairedMainGroup(plan,day,side),main=parent&&entries?.find(item=>item.day===day&&item.cat===parent)?.meal;return normalizeServeWith(main?.serveWith)}
function automaticSlotCandidates(plan,day,cat,library=meals,entries=null,derived=null){return dependentSideCandidates(plan,day,cat,library,entries||getDisplayedWeekdayMealsForPlan(plan),derived)}
function hasDependentSideSlots(){return mealPlans.some(plan=>Object.values(plan.sideGroupPairs||{}).some(pairs=>Object.keys(pairs||{}).length))}
function dependentSideKey(day,cat){const id=groupIdentity(cat);return id?JSON.stringify([day,id]):null}
function sharedRecipeIdentity(meal){return meal?.linkGroup?'shared:'+meal.linkGroup:'recipe:'+String(meal?.id)}
function dependentSideAutomatic(plan,entry,entries){return !!entry?.dependentSide&&!manualWeekdayMealChoice(plan,entry.day,entry.cat,entry.meal.id)&&entry.linkedTo==null&&!entries.some(parent=>parent.day===entry.day&&parent!==entry&&(parent.meal.linkedMealIds||[]).some(id=>String(id)===String(entry.meal.id)))}
function rememberDependentSideState(plan,entries,replace=false){
 for(const day of weekdays){const raw=plan.weekdayCategories?.[day];for(const cat of Array.isArray(raw)?raw:[raw]){if(!cat)continue;const parent=pairedMainGroup(plan,day,cat);if(!parent)continue;const key=dependentSideKey(day,cat);if(!replace&&plan.dependentSideState?.[key])continue;const main=entries.find(item=>item.day===day&&item.cat===parent),side=entries.find(item=>item.day===day&&item.cat===cat);plan.dependentSideState={...(plan.dependentSideState||{}),[key]:{mainId:main?String(main.meal.id):'',mealId:side?String(side.meal.id):'',automatic:dependentSideAutomatic(plan,side,entries)&&plan.cycleSlotChoices?.[weekdaySlotKey(day,parent)]?.preserveSideQueue!==true}}}}
}
function builtinSideIssue(plan,day,entries){
 const side=builtinSidesGroup();if(!side||!rotationGroupScheduled(plan,day,side))return '';
 const result=builtinSidePreferenceResult(plan,day,entries);if(result.conflict)return 'Conflicting side preferences. Choose a side.';
 return result.preferences.length&&!dependentSideCandidates(plan,day,side,meals,entries).length?'No matching side in rotation.':'';
}
async function preparePreferredSideChanges(source,preferences){
 const canonical=value=>JSON.stringify(normalizeServeWith(value).map(serveWithWords).sort());if(canonical(source.serveWith)===canonical(preferences))return [];
 const side=builtinSidesGroup();if(!side)return [];
 const changes=[],notices=new Set(),week=cookingPlanningWeekStart(),end=new Date(week);end.setDate(end.getDate()+7);
 for(const plan of mealPlans){
  const entries=recipePlanEntries(plan.id),days=new Set(entries.filter(entry=>entry.cat!==side&&entry.linkedTo==null&&sharedRecipeIdentity(entry.meal)===sharedRecipeIdentity(source)).map(entry=>entry.day));
  for(const day of days){
   if(!rotationGroupScheduled(plan,day,side)||weekSchedule(plan).slots[temporarySlotKey(day,side)]||weekSchedule(plan).slots[temporarySlotKey(day,null)])continue;
   const parents=entries.filter(entry=>entry.day===day&&entry.cat!==side&&entry.linkedTo==null&&sharedRecipeIdentity(entry.meal)===sharedRecipeIdentity(source));if(!parents.some(entry=>{const date=scheduledOccurrenceDate({...entry,planId:plan.id},plan.rotationCalendar);return date>=week&&date<end}))continue;
   const current=entries.filter(entry=>entry.day===day&&entry.cat===side);if(current.length>1){notices.add('Multiple side occurrences on '+day+'. Existing sides kept.');continue}
   const old=current[0];if(old){const date=scheduledOccurrenceDate({...old,planId:plan.id},plan.rotationCalendar);if(date<week||date>=end)continue}
   const proposed=entries.map(entry=>sharedRecipeIdentity(entry.meal)===sharedRecipeIdentity(source)?{...entry,meal:{...entry.meal,serveWith:preferences}}:entry),result=builtinSidePreferenceResult(plan,day,proposed);
   if(result.conflict){notices.add('Conflicting side preferences on '+day+'. Existing side kept.');continue}
   const pool=automaticSlotCandidates(plan,day,side,meals,proposed);if(old&&pool.some(meal=>String(meal.id)===String(old.meal.id)))continue;
   if(old?.linkedTo!=null){notices.add('The linked side on '+day+' was kept. Edit its link to change it.');continue}
   if(!pool.length){notices.add('No matching side in rotation for '+day+'. Existing side kept.');continue}
   if(old&&builtinSideProvenance(plan,day,side,old.meal.id)!=='automatic'&&!await confirmPreferredSideReplacement(day,old.meal.name,plan.name))continue;
   const used=new Set(entries.filter(entry=>entry!==old).map(entry=>String(entry.meal.id))),next=pool.find(meal=>!used.has(String(meal.id)))||pool[0],date=old?cookingLocalDate(scheduledOccurrenceDate({...old,planId:plan.id},plan.rotationCalendar)):cookingLocalDate(scheduledOccurrenceDate({...parents[0],planId:plan.id},plan.rotationCalendar));
   changes.push({planId:plan.id,day,category:side,key:old?simpleSideOccurrenceKey(plan,old):null,mealId:String(next.id),date});
  }
 }
 if(notices.size)await showAppMessage([...notices].join(' '));return changes;
}
function dependentSideCandidates(plan,day,cat,library,entries,derived=null){
 if(isBuiltinSides(cat)){
  if(!rotationGroupScheduled(plan,day,cat))return [];
  const result=builtinSidePreferenceResult(plan,day,entries),choice=plan.cycleSlotChoices?.[weekdaySlotKey(day,cat)];if(result.conflict)return [];
  const links=entries.filter(entry=>entry.day===day&&entry.cat!==cat).flatMap(entry=>(entry.meal.linkedMealIds||[]).map(id=>library.find(meal=>String(meal.id)===String(id))).filter(Boolean));
  return automaticRecipeCandidates(cat,[],library,plan,derived).filter(meal=>(!choice?.skipReplacement||!(choice.excludedMealIds||[]).includes(String(meal.id)))&&(!result.preferences.length||serveWithMatches(meal.name,result.preferences,derived))&&!links.some(link=>link.cat!==cat&&sharedRecipeIdentity(link)===sharedRecipeIdentity(meal)));
 }
 const parent=pairedMainGroup(plan,day,cat);if(!parent)return automaticRecipeCandidates(cat,[],library,plan,derived);
 if(!entries.some(item=>item.day===day&&item.cat===parent))return [];
 const preferences=sideServeWith(plan,day,cat,entries),pool=automaticRecipeCandidates(cat,[],library,plan,derived);
 return preferences.length?pool.filter(meal=>serveWithMatches(meal.name,preferences,derived)):pool;
}
// Only the selected source membership advances; other side-group queues stay intact.
function advanceDependentSource(plan,meal){
 if(!meal?.rotation)return;advanceFavoriteRotation(plan,meal.cat,meal);
 const slots=[];meals.forEach((record,index)=>{if(record.cat===meal.cat&&record.rotation)slots.push(index)});const records=slots.map(index=>meals[index]);const ordered=records.filter(record=>String(record.id)!==String(meal.id)).concat(records.filter(record=>String(record.id)===String(meal.id)));slots.forEach((index,i)=>meals[index]=ordered[i]);
}
let coordinatingDependentSides=false;
function coordinateDependentSides(restore=false){
 if(coordinatingDependentSides||restoringRotationCalendars||groceryCheckStorageInvalid)return false;coordinatingDependentSides=true;let changed=false;
 try{
  for(const plan of mealPlans){
   if(!plan.sideGroupPairs)continue;if(plan.id===activePlanId)plan.weekdayMealOverrides={...weekdayMealOverrides};
   let entries=getDisplayedWeekdayMealsForPlan(plan,null,null,null,true);rememberDependentSideState(plan,entries);
   for(const day of weekdays){const raw=plan.weekdayCategories?.[day];for(const cat of Array.isArray(raw)?raw:[raw]){
    if(!cat)continue;const parent=pairedMainGroup(plan,day,cat);if(!parent)continue;const stateKey=dependentSideKey(day,cat),old=plan.dependentSideState[stateKey],main=entries.find(item=>item.day===day&&item.cat===parent),mainId=main?String(main.meal.id):'';
    if(!restore&&old.mainId!==mainId){
     const outgoing=meals.find(meal=>String(meal.id)===String(old.mealId));if(old.automatic&&outgoing&&plan.cycleSlotChoices?.[weekdaySlotKey(day,parent)]?.preserveSideQueue!==true)advanceDependentSource(plan,outgoing);
     const key=weekdaySlotKey(day,cat),prior=plan.cycleSlotChoices?.[key]||{};plan.weekdayMealOverrides={...(plan.weekdayMealOverrides||{})};plan.cycleRetainedSlots={...(plan.cycleRetainedSlots||{})};delete plan.weekdayMealOverrides[key];delete plan.cycleRetainedSlots[key];if((Array.isArray(raw)?raw:[raw])[0]===cat)delete plan.weekdayMealOverrides[day];
     plan.cycleSlotChoices={...(plan.cycleSlotChoices||{}),[key]:{parentId:'',blockedParents:[],avoidMealId:outgoing?String(outgoing.id):String(prior.avoidMealId||''),previousGroupId:outgoing?groupIdentity(outgoing.cat):prior.previousGroupId}};
     if(plan.id===activePlanId)weekdayMealOverrides={...plan.weekdayMealOverrides};entries=getDisplayedWeekdayMealsForPlan(plan,null,null,null,true);const selected=entries.find(item=>item.day===day&&item.cat===cat);
     if(selected){plan.weekdayMealOverrides[key]=String(selected.meal.id);plan.cycleRetainedSlots[key]=String(selected.meal.id);plan.cycleSlotChoices[key]={...plan.cycleSlotChoices[key],mealId:String(selected.meal.id),parentId:String(selected.linkedTo??'')};resolveRotatedMealSlots(plan,[selected],entries.filter(item=>item.day!==day||item.cat!==cat))}
     else plan.cycleSlotChoices[key]={...plan.cycleSlotChoices[key],empty:true,sideUnavailable:true};
     if(plan.id===activePlanId)weekdayMealOverrides={...plan.weekdayMealOverrides};changed=true;
    }
   }}
   entries=getDisplayedWeekdayMealsForPlan(plan,null,null,null,true);rememberDependentSideState(plan,entries,true);
  }
  return changed;
 }finally{coordinatingDependentSides=false}
}
function linkedRecipePlacement(plan,day,parent,target,entries,library=meals){
 if(rotationGroupScheduled(plan,day,target.cat))return target.cat;
 const raw=plan.weekdayCategories?.[day],groups=(Array.isArray(raw)?raw:[raw]).filter(Boolean),identity=sharedRecipeIdentity(target);
 const matches=groups.filter(cat=>pairedMainGroup(plan,day,cat)===parent.cat&&(library.some(peer=>peer.cat===cat&&sharedRecipeIdentity(peer)===identity)||serveWithMatches(target.name,sideServeWith(plan,day,cat,entries))||String(plan.dependentSideState?.[dependentSideKey(day,cat)]?.mealId||'')===String(target.id)));
 return matches.length===1?matches[0]:target.cat;
}
function setSideGroupPair(plan,day,side,parent){
 if(groceryCheckStorageInvalid)throw Error('Saved grocery selections could not be read. No group role was changed.');if(pairedMainGroup(plan,day,side)===(parent||null))return;
 applyRecipeBulk([],{}, {render:false,dependentRole:{planId:plan.id,day,side,parent}});bulkRecipeRender();
}
function applyDependentRoleMutation(change,transaction){
 const {day,side,parent}=change,plan=mealPlans.find(plan=>plan.id===change.planId);if(!plan)throw Error('The meal plan no longer exists.');const groups=(Array.isArray(plan.weekdayCategories?.[day])?plan.weekdayCategories[day]:[plan.weekdayCategories?.[day]]).filter(cat=>cats.includes(cat));
 if(!groups.includes(side)||parent&&(!groups.includes(parent)||parent===side))throw Error('Choose another assigned main group.');
 const sideId=groupIdentity(side,true),parentId=parent?groupIdentity(parent,true):null,activeIds=new Set(groups.map(cat=>groupIdentity(cat)).filter(Boolean)),pairs=Object.fromEntries(Object.entries(plan.sideGroupPairs?.[day]||{}).filter(([side,main])=>activeIds.has(side)&&activeIds.has(main)));if(parentId)pairs[sideId]=parentId;else delete pairs[sideId];
 if(parentId&&(pairs[parentId]||Object.values(pairs).some(id=>id===sideId)))throw Error('A side group cannot also be a main group on this day.');
 const entries=transaction.schedules.get(plan.id)||[],oldSide=entries.find(item=>item.day===day&&item.cat===side),automatic=dependentSideAutomatic(plan,oldSide,entries);plan.sideGroupPairs={...(plan.sideGroupPairs||{}),[day]:pairs};const key=dependentSideKey(day,side);
 if(parentId)plan.dependentSideState={...(plan.dependentSideState||{}),[key]:{mainId:'__role_changed__',mealId:oldSide?String(oldSide.meal.id):'',automatic}};
 else{delete plan.dependentSideState?.[key];if(oldSide&&oldSide.meal.cat!==side){const choice=plan.cycleSlotChoices?.[weekdaySlotKey(day,side)];if(choice){choice.substitution=true;choice.retain=true}}}
 transaction.allowedDays.push({planId:plan.id,day});
}
function buildSidePairControls(holder,day){
 holder.replaceChildren();const assigned=getDayCategories(day);if(assigned.length<2)return;const plan=mealPlans.find(p=>p.id===activePlanId);
 for(const side of assigned){const row=document.createElement('div');row.style.cssText='display:flex;align-items:center;gap:8px;margin-top:5px;font-size:13px';const name=document.createElement('span');name.textContent=side;name.style.cssText='flex:1;min-width:0;overflow-wrap:anywhere';const button=document.createElement('button');button.type='button';button.className='smallbtn';const parent=pairedMainGroup(plan,day,side);button.textContent=parent?'Dependent side · '+parent:'Independent';button.style.cssText='max-width:65%;min-height:44px;white-space:normal;overflow-wrap:anywhere;text-align:left';button.setAttribute('aria-label','Side for '+side);button.onclick=()=>chooseBulkValue('Side for '+side,parent||'',()=>[['','Independent'],...assigned.filter(cat=>cat!==side).map(cat=>[cat,'Dependent side for '+cat])],value=>{try{setSideGroupPair(plan,day,side,value);buildSidePairControls(holder,day)}catch(e){showAppMessage(e.message)}},false,()=>[...holder.querySelectorAll('button')].find(el=>el.getAttribute('aria-label')==='Side for '+side));row.append(name,button);holder.append(row)}
}
function chooseServeWith(value,onSave){
 const dialog=recipeBulkDialog('Serve with'),list=document.createElement('div');list.className='recipe-bulk-choice-list';const draft=new Set(normalizeServeWith(value));
 function render(){list.replaceChildren();for(const name of normalizeServeWith(['Rice','Potatoes','Pasta','Vegetables','Bread',...draft])){const label=document.createElement('label');label.className='recipe-bulk-choice';const input=document.createElement('input');input.type='checkbox';input.className='check';input.checked=[...draft].some(v=>serveWithWords(v)===serveWithWords(name));input.onchange=()=>{for(const v of draft)if(serveWithWords(v)===serveWithWords(name))draft.delete(v);if(input.checked)draft.add(name)};label.append(input,document.createTextNode(name));list.append(label)}}
 const custom=document.createElement('input');custom.type='text';custom.placeholder='Custom keyword';custom.setAttribute('aria-label','Custom Serve with keyword');const add=document.createElement('button');add.type='button';add.className='smallbtn';add.textContent='+';add.setAttribute('aria-label','Add Serve with keyword');function addCustom(){const name=custom.value.trim();if(!serveWithWords(name))return;draft.add(name);custom.value='';render()}add.onclick=addCustom;custom.onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();addCustom()}};const row=document.createElement('div');row.style.cssText='display:flex;gap:8px;align-items:center';custom.style.minWidth='0';row.append(custom,add);
 const actions=document.createElement('div');actions.className='meal-unified-actions';const save=document.createElement('button'),cancel=document.createElement('button');save.type=cancel.type='button';setIconButton(save,'save','Save Serve with');setIconButton(cancel,'cancel','Cancel Serve with');save.onclick=()=>{if(custom.value.trim())addCustom();onSave(normalizeServeWith([...draft]));dialog.close()};cancel.onclick=dialog.close;actions.append(save,cancel);render();dialog.panel.append(list,row,actions);cancel.focus({preventScroll:true});
}

const EMPTY_DAY_ASSIGNMENT="__meal_rotation_empty_day__";
function isEmptyDay(day,assignments=weekdayCategories){
 const value=assignments[day];return (Array.isArray(value)?value:[value]).includes(EMPTY_DAY_ASSIGNMENT);
}
function getDayCategories(day){
  const raw=weekdayCategories[day];
  return [...new Set((Array.isArray(raw)?raw:[raw]).filter(c=>typeof c==='string'&&cats.includes(c)))];
}
function saveWeekdayCategories(){
  try{localStorage.setItem('mealRotationWeekdayCategoriesV1',JSON.stringify(weekdayCategories))}catch(e){}
  if(typeof mealPlans!=='undefined')saveActiveMealPlan();
}
function weekdaySlotKey(day,cat){return day+'::'+cat}
function boundOccasionalGroup(plan,day){
 const id=plan.occasionalMeals?.[day];if(id==null)return null;
 const prefix=day+'::';return Object.entries(plan.cycleSlotChoices||{}).find(([key,choice])=>key.startsWith(prefix)&&key!==prefix+'@day'&&choice.occasional===true&&String(choice.mealId)===String(id))?.[0].slice(prefix.length)||null;
}
function unassignedWeekGroupSlots(plan,day,assigned,entries=getDisplayedWeekdayMealsForPlan(plan)){
 const linkedMasks=new Set();
 for(const parent of entries)if(parent.day===day&&(assigned.includes(parent.cat)||parent.cat==='@day'||parent.occasional))for(const id of parent.meal.linkedMealIds||[]){const side=meals.find(meal=>String(meal.id)===String(id));if(side){linkedMasks.add(side.cat);linkedMasks.add(linkedRecipePlacement(plan,day,parent,side,entries))}}
 const orphaned=[];for(const [key,item]of Object.entries(weekSchedule(plan).slots)){const prefix=day+'::';if(key.startsWith(prefix)){const cat=key.slice(prefix.length);if(cat!=='@day'&&!assigned.includes(cat)&&(item.kind==='once'||!linkedMasks.has(cat)))orphaned.push(cat)}}
 const owner=boundOccasionalGroup(plan,day);if(owner&&owner!=='@day'&&!assigned.includes(owner))orphaned.push(owner);
 return {orphaned,linkedMasks};
}
function setDayCategories(day,values){
  const previous=getDayCategories(day);
  const next=values.includes(EMPTY_DAY_ASSIGNMENT)?[EMPTY_DAY_ASSIGNMENT]:[...new Set(values.filter(c=>cats.includes(c)&&groupUsesRotation(c)))];
  const plan=mealPlans.find(plan=>plan.id===activePlanId),occasional=meals.find(meal=>String(meal.id)===String(plan?.occasionalMeals?.[day]));
  const occasionalOwner=boundOccasionalGroup(plan,day),removeOccasional=occasionalOwner&&!next.includes(occasionalOwner);
  const groceryBefore=captureGroceryCheckStates(),schedules=new Map(mealPlans.map(p=>[p.id,getDisplayedWeekdayMealsForPlan(p.id===activePlanId?{...p,weekdayCategories,weekdayMealOverrides,weekdayRecipeFilters}:p)]));
  snapshot();preserveOtherMealPlanChoices(null,null,schedules);if(removeOccasional)delete plan.occasionalMeals[day];
  const {orphaned,linkedMasks}=unassignedWeekGroupSlots(plan,day,next,schedules.get(plan.id)||[]),removed=new Set([...previous.filter(cat=>!next.includes(cat)),...orphaned,...(removeOccasional?[occasionalOwner]:[])]);
  // Delete only unassigned group state; day-only meals and deliberate linked
  // side masks remain valid even without an independent group assignment.
  for(const cat of new Set([...previous,...next,...removed]))if(previous.includes(cat)!==next.includes(cat)||removed.has(cat)){
   const key=weekdaySlotKey(day,cat);delete weekdayMealOverrides[key];delete plan.cycleRetainedSlots?.[key];delete plan.cycleSlotChoices?.[key];
   if(removed.has(cat)){if(weekSchedule(plan).slots[temporarySlotKey(day,cat)]?.kind!=='empty'||!linkedMasks.has(cat))clearTemporarySlot(plan,day,cat);const sideKey=dependentSideKey(day,cat);if(sideKey)delete plan.dependentSideState?.[sideKey]}
  }
  weekdayCategories[day]=next;
  for(const c of previous)if(!next.includes(c)){delete weekdayMealOverrides[weekdaySlotKey(day,c)];}saveWeekdayRecipeFilters();
  delete weekdayMealOverrides[day];
  if(occasional&&!removeOccasional&&(occasionalOwner||!previous.length)&&next.some(cat=>cats.includes(cat))&&(next.includes(occasional.cat)||!(occasional.linkedMealIds||[]).some(id=>meals.some(meal=>String(meal.id)===String(id)&&next.includes(meal.cat))))){
   const cat=occasionalOwner&&next.includes(occasionalOwner)?occasionalOwner:next.includes(occasional.cat)?occasional.cat:next.find(cat=>cats.includes(cat)),key=weekdaySlotKey(day,cat);
   weekdayMealOverrides[key]=String(occasional.id);plan.cycleRetainedSlots={...(plan.cycleRetainedSlots||{}),[key]:String(occasional.id)};
   plan.cycleSlotChoices={...(plan.cycleSlotChoices||{}),[key]:{mealId:String(occasional.id),parentId:'',retain:true,substitution:true,occasional:true,blockedParents:[]}};
  }
  saveWeekdayCategories();saveWeekdayMealOverrides();
  if(groceryBefore){
   reconcileRotatedGroceryChecks(groceryBefore,[]);
   // Settings Cancel may restore the pre-assignment slots; keep their exact checks too.
   preserveGroceryCheckStates(groceryBefore);
   for(const source of getGroceryContributions(true))if(!groceryBefore.has(source.id)){
    const token=JSON.parse(source.id),previous=[...groceryBefore.values()].find(item=>item.source.planId===source.planId&&item.source.day===source.day&&String(item.source.mealId)===String(source.mealId)&&JSON.stringify(JSON.parse(item.source.id).slice(1))===JSON.stringify(token.slice(1)));
    if(previous){groceryOccurrenceChecks.checks[source.id]=previous.checked;if(previous.amount)(groceryOccurrenceChecks.quantities??={})[source.id]={...previous.amount}}
   }
   saveGroceryOccurrenceChecks();
  }
  renderTabs();renderList();
}
let startWeekday=localStorage.getItem('mealRotationStartWeekdayV1')||'Monday';let pinnedCats=[];try{pinnedCats=JSON.parse(localStorage.getItem('mealRotationPinnedCategoriesV1')||'[]')}catch(e){}let expandedCats=[];try{expandedCats=JSON.parse(localStorage.getItem('mealRotationExpandedCategoriesV1')||'[]')}catch(e){}
let autoPinTopCategories=true;
let applyPinsToAllTabs=localStorage.getItem('mealRotationApplyPinsAllTabsV1')==='true';
// Master Categories opening behavior. These two checkbox options are exclusive.
let masterOpenMode=localStorage.getItem('mealRotationMasterOpenModeV1')||'all';
if(!['all','current','across','none'].includes(masterOpenMode))masterOpenMode='all';
let masterPinsOverride=localStorage.getItem('mealRotationMasterPinsOverrideV1')!=='false';
function saveMasterOpeningPrefs(){localStorage.setItem('mealRotationMasterOpenModeV1',masterOpenMode);localStorage.setItem('mealRotationMasterPinsOverrideV1',String(masterPinsOverride))}

let groceryTabOpen=false,groceryTabActive=false,aiTabActive=false,allMealsActive=false;
const masterGroceryPlanExclusionsKey='mealRotationMasterGroceryExcludedPlansV1';
let masterGroceryExcludedPlanIds=new Set();
try{const stored=JSON.parse(localStorage.getItem(masterGroceryPlanExclusionsKey)||'[]');if(Array.isArray(stored))masterGroceryExcludedPlanIds=new Set(stored.map(String))}catch(e){}
const masterGroceryMealExclusionsKey='mealRotationMasterGroceryExcludedMealsV1';
let masterGroceryExcludedMealKeys=new Set();
try{const stored=JSON.parse(localStorage.getItem(masterGroceryMealExclusionsKey)||'[]');if(Array.isArray(stored))masterGroceryExcludedMealKeys=new Set(stored.map(String))}catch(e){}
function saveMasterGroceryMealExclusions(){try{localStorage.setItem(masterGroceryMealExclusionsKey,JSON.stringify([...masterGroceryExcludedMealKeys]))}catch(e){}}
function groceryMealKey(plan,meal){return String(plan.id)+'::'+String(meal.id)}
function saveMasterGroceryPlanExclusions(){try{localStorage.setItem(masterGroceryPlanExclusionsKey,JSON.stringify([...masterGroceryExcludedPlanIds]))}catch(e){}}

let lastTopPinnedCategories=new Set();
// Manually pinned categories always remain available. Automatic pinning
// follows the ACTIVE meal-plan tab and its own saved checkbox.
function effectivePinnedCategories(){
 // Automatic shortcuts represent groups with meals actually displayed in
 // the active plan's weekly rotation, not merely scheduled empty groups.
 const plan=mealPlans.find(p=>p.id===activePlanId);
 const assigned=plan?getDisplayedWeekdayMealsForPlan(plan).filter(entry=>!entry.linkedTo).map(entry=>entry.cat):[];
 const manual=applyPinsToAllTabs?
  mealPlans.flatMap(p=>Array.isArray(p.pinnedCats)?p.pinnedCats:[]):pinnedCats;
 return new Set([...manual,...assigned].filter(c=>cats.includes(c)));
}const catColors=['#e9f1fc','#e9f4ed','#fff1df','#f3eafa','#e9f4f3','#fff0ef','#f1f1e5','#eef0fa'];let categoryColors={};try{const savedColors=JSON.parse(localStorage.getItem('mealRotationCategoryColorsV1')||'{}');if(savedColors&&typeof savedColors==='object'&&!Array.isArray(savedColors))categoryColors=Object.fromEntries(Object.entries(savedColors).filter(([name,color])=>typeof name==='string'&&/^#[0-9a-fA-F]{6}$/.test(color)))}catch(e){}
function saveCategoryColors(){try{localStorage.setItem('mealRotationCategoryColorsV1',JSON.stringify(categoryColors))}catch(e){}}
const defaultColorForCat=c=>c==='Weekend'?catColors[Math.max(0,cats.indexOf('Misc'))%catColors.length]:c==='Misc'?'#eee7df':catColors[Math.max(0,cats.indexOf(c))%catColors.length];
// Color is attached to the weekday, not to the category assigned to it.
// Existing category colors are used once to preserve familiar colors during migration.
const weekdayColorDefaults={Tuesday:'#D1DEC0',Wednesday:'#F6DEAA',Thursday:'#E0CDE4',Friday:'#EDC2B3',Saturday:'#C9E5DC',Sunday:'#E9C5CC',Monday:'#D1DCEA'};
// Shortcut colors retain a little more definition than the larger meal cards.
const weekdayShortcutColors={Tuesday:'#C5D6AE',Wednesday:'#F3D493',Thursday:'#D7BFDC',Friday:'#E9B19E',Saturday:'#B8DCD0',Sunday:'#E2B3BD',Monday:'#C2D1E4'};
let weekdayColors={};
try{const stored=JSON.parse(localStorage.getItem('mealRotationWeekdayColorsV1')||'{}');if(stored&&typeof stored==='object'&&!Array.isArray(stored))weekdayColors=Object.fromEntries(Object.entries(stored).filter(([d,color])=>weekdays.includes(d)&&/^#[0-9a-fA-F]{6}$/.test(color)))}catch(e){}
function saveWeekdayColors(){weekdayColors={...weekdayColorDefaults};try{localStorage.setItem('mealRotationWeekdayColorsV1',JSON.stringify(weekdayColors))}catch(e){}}
function deriveWeekdayColors(legacy=categoryColors){return Object.fromEntries(weekdays.map(day=>{const cat=getDayCategories(day)[0];return [day,cat?(legacy[cat]||defaultColorForCat(cat)):weekdayColorDefaults[day]]}))}
const colorForDay=day=>weekdayColorDefaults[day]||'#ffffff';
// A category assigned to several weekdays displays every assigned day's color.
// This is derived from the active plan, so no saved category data is changed.
const colorForCat=c=>{
 const colors=[...new Set(orderedDays().filter(d=>getDayCategories(d).includes(c)).map(d=>weekdayShortcutColors[d]||colorForDay(d)))];
 if(!colors.length)return '#ffffff';
 if(colors.length===1)return colors[0];
 const stops=colors.flatMap((color,i)=>[`${color} ${100*i/colors.length}%`,`${color} ${100*(i+1)/colors.length}%`]);
 return `linear-gradient(90deg, ${stops.join(', ')})`;
};
function applyCategoryBackground(element,category){
 const color=colorForCat(category);
 element.style.background=color;
}

function orderedDays(){const n=weekdays.indexOf(startWeekday);return weekdays.slice(n<0?0:n).concat(weekdays.slice(0,n<0?0:n))}function clearOverridesForCat(c){
  for(const day of weekdays){
    if(manualWeekdayMealChoice({...mealPlans.find(p=>p.id===activePlanId),weekdayCategories,weekdayMealOverrides},day,c))continue;
    delete weekdayMealOverrides[weekdaySlotKey(day,c)];
    if(getDayCategories(day)[0]===c)delete weekdayMealOverrides[day];
  }
  saveWeekdayMealOverrides();
}
// Manual choices survive unrelated queue changes; explicit cycling expires them.
// Older explicit
// overrides without a cycle pin remain protected without migrating saved data.
function manualWeekdayMealChoice(plan,day,cat,mealId=null){
 const key=weekdaySlotKey(day,cat),raw=plan?.weekdayCategories?.[day],groups=Array.isArray(raw)?raw:[raw];
 const chosen=plan?.weekdayMealOverrides?.[key]??(groups[0]===cat?plan?.weekdayMealOverrides?.[day]:undefined);
 if(chosen==null||(mealId!=null&&String(chosen)!==String(mealId)))return false;
 const choice=plan.cycleSlotChoices?.[key];
 if(choice&&String(choice.mealId)===String(chosen))return choice.substitution===true;
 return !choice&&String(plan.cycleRetainedSlots?.[key]??'')!==String(chosen);
}
function getWeekdayOverride(day,cat){
  return weekdayMealOverrides[weekdaySlotKey(day,cat)]??
    (getDayCategories(day)[0]===cat?weekdayMealOverrides[day]:undefined);
}
function setWeekdayOverride(day,cat,mealId){
  weekdayMealOverrides[weekdaySlotKey(day,cat)]=String(mealId);
  if(getDayCategories(day)[0]===cat)delete weekdayMealOverrides[day];
}
function clearWeekdayOverride(day,cat){
  delete weekdayMealOverrides[weekdaySlotKey(day,cat)];
  if(getDayCategories(day)[0]===cat)delete weekdayMealOverrides[day];
}
let weekdayMealOverrides={};try{const wo=JSON.parse(localStorage.getItem('mealRotationWeekdayMealOverridesV1')||'{}');if(wo&&typeof wo==='object')weekdayMealOverrides=wo}catch(e){}function saveWeekdayMealOverrides(){try{localStorage.setItem('mealRotationWeekdayMealOverridesV1',JSON.stringify(weekdayMealOverrides))}catch(e){}if(typeof mealPlans!=='undefined')saveActiveMealPlan()}
dropOldSafetyCopies();migrateSavedIngredientFractions();migrateClearSavedStepLinks();
let meals=[];let hasValidSavedData=false;try{const saved=localStorage.getItem('mealRotationDataV1');if(saved){const d=JSON.parse(saved);if(Array.isArray(d.cats)&&Array.isArray(d.meals)){cats=d.cats;meals=d.meals.map(m=>normalizeRecipeStatus({...m,ingredients:Array.isArray(m.ingredients)?m.ingredients:[]}));for(const meal of meals)if(meal.linkGroup)meal.upNextStar=meals.some(peer=>peer.linkGroup===meal.linkGroup&&peer.upNextStar===true);id=Math.max(0,...meals.map(m=>Number(m.id)||0))+1;active=cats.includes(d.active)?d.active:(cats[0]||'Chicken');hasValidSavedData=true}}}catch(e){}
initializeBuiltinSides();
// The built-in Sides group starts empty and unassigned.
weekdayColors={...weekdayColorDefaults};saveWeekdayColors();
// Keep Top Recipes as the default landing page, but restore the current view
// when this browser tab refreshes. A fresh navigation still opens Top Recipes.
// Meal-plan tabs: keep this plan's weekday selection and individual meal overrides separate.

// Saved globally, independently of recipes and meal-plan tabs.
/* S346 (her ask 2026-12-27 9:31 AM: tap hold times are too long for her): how long a hold takes, for every hold in the app. Settings > Display > General > Hold time.
   Task Planner reads and writes the same key, so one choice counts in both apps; it stays with the phone, not in backups. */
const HOLD_TIME_KEY='sharedHandoffV1:holdTime',HOLD_TIMES={short:300,medium:550,long:800};
function holdTime(){try{const v=localStorage.getItem(HOLD_TIME_KEY);return HOLD_TIMES[v]?v:'medium'}catch(e){return 'medium'}}
function holdMs(){return HOLD_TIMES[holdTime()]}
function setHoldTime(value){if(HOLD_TIMES[value])localStorage.setItem(HOLD_TIME_KEY,value)}
const mealTextSizeKey='mealRotationTextSizeV1';
let mealTextSize=localStorage.getItem(mealTextSizeKey)||'normal';
if(!['normal','large','extra'].includes(mealTextSize))mealTextSize='normal';
function applyMealTextSize(){document.body.dataset.mealTextSize=mealTextSize;}
applyMealTextSize();
const ACTION_LABELS_KEY='mealRotationActionLabelsV1';
function actionLabelsOn(){try{return localStorage.getItem(ACTION_LABELS_KEY)!=='off'}catch(e){return true}}
function applyActionLabels(){document.body.classList.toggle('hide-action-labels',!actionLabelsOn())}
applyActionLabels();/* v722 (S39): icons-only meal actions when labels are off */
const mealPlansKey='mealRotationPlansV1';
// Only brand-new installations receive the three starter plans. Existing saved
// installations retain their own plan names, order, and visibility preference.
const isFirstMealPlanSetup=!hasValidSavedData && localStorage.getItem('mealRotationPlansV1')===null;
const starterDinner={id:'original',name:isFirstMealPlanSetup?'Dinner':'Meal Plan',weekdayCategories:JSON.parse(JSON.stringify(weekdayCategories)),weekdayMealOverrides:{...weekdayMealOverrides},weekdayRecipeFilters:JSON.parse(JSON.stringify(weekdayRecipeFilters)),autoPinTopCategories};
let mealPlans=isFirstMealPlanSetup?[
// v578: new installations start with only the Dinner tab; Breakfast/Lunch tabs are offered later from their groups.
 starterDinner
]:[starterDinner];
let activePlanId='original';
const savedTabVisibility=localStorage.getItem('mealRotationShowPlanTabsV1');
let showMealPlanTabs=savedTabVisibility===null?isFirstMealPlanSetup:savedTabVisibility==='true';
try{
 const stored=JSON.parse(localStorage.getItem(mealPlansKey)||'null');
 if(stored&&Array.isArray(stored.plans)&&stored.plans.length){
  const valid=stored.plans.filter(p=>p&&typeof p.id==='string'&&typeof p.name==='string'&&p.weekdayCategories&&typeof p.weekdayCategories==='object');
  if(valid.length){mealPlans=valid;
   mealPlans.forEach(p=>{if(typeof p.autoPinTopCategories!=='boolean')p.autoPinTopCategories=p.id==='original'?autoPinTopCategories:true});
   activePlanId=valid.some(p=>p.id===stored.activeId)?stored.activeId:valid[0].id;
   const selected=mealPlans.find(p=>p.id===activePlanId);
   autoPinTopCategories=true;
   weekdayCategories=JSON.parse(JSON.stringify(selected.weekdayCategories));
   weekdayMealOverrides={...(selected.weekdayMealOverrides||{})};
  }
 }
}catch(e){}
// Keep manual pins independent per tab, while retaining the user's existing pins.
mealPlans.forEach(plan=>{
 if(!Array.isArray(plan.pinnedCats))plan.pinnedCats=plan.id===activePlanId?[...pinnedCats]:[];
});
pinnedCats=[...(mealPlans.find(p=>p.id===activePlanId)?.pinnedCats||[])];
if(isFirstMealPlanSetup){try{localStorage.setItem('mealRotationPlansV1',JSON.stringify({plans:mealPlans,activeId:activePlanId}));localStorage.setItem('mealRotationShowPlanTabsV1',String(showMealPlanTabs))}catch(e){}}
/* S420 (her ask 2026-12-30): 'Use multiple meal tabs' is gone, every meal is in the title's drop-down. Who had it off with more than one meal gets the others back
   there, left off the shopping list until they are ticked in its Filter meals. showMealPlanTabs stays only for one meal's wording ('tonight').
   Display week menu: the Menu page. Until the switch is used it shows as before, with two meals or more. */
let weekMenuPref=localStorage.getItem('mealRotationShowWeekMenuV1');
function weekMenuOn(){return weekMenuPref==='true'||weekMenuPref!=='false'&&showMealPlanTabs&&mealPlans.length>1}
function setWeekMenu(on){weekMenuPref=on===null?null:String(on);try{if(on===null)localStorage.removeItem('mealRotationShowWeekMenuV1');else localStorage.setItem('mealRotationShowWeekMenuV1',weekMenuPref)}catch(e){}}
function showHiddenMeals(){
 if(showMealPlanTabs||mealPlans.length<2)return;if(weekMenuPref===null)setWeekMenu(false);
 for(const plan of mealPlans)if(plan.id!==activePlanId)masterGroceryExcludedPlanIds.add(String(plan.id));saveMasterGroceryPlanExclusions();
 showMealPlanTabs=true;try{localStorage.setItem('mealRotationShowPlanTabsV1','true')}catch(e){}
}
showHiddenMeals();
function saveActiveMealPlan(reconcile=true){if(typeof clearAllocationMemo==='function')clearAllocationMemo();
 const plan=mealPlans.find(p=>p.id===activePlanId);
 if(plan){plan.weekdayCategories=JSON.parse(JSON.stringify(weekdayCategories));plan.weekdayMealOverrides={...weekdayMealOverrides};plan.autoPinTopCategories=autoPinTopCategories;plan.pinnedCats=[...pinnedCats];plan.weekdayRecipeFilters=JSON.parse(JSON.stringify(weekdayRecipeFilters));}
 if(reconcile)reconcileRotationCalendars();
 try{localStorage.setItem(mealPlansKey,JSON.stringify({plans:mealPlans,activeId:activePlanId}))}catch(e){}
 if(typeof scheduleMealTodoHandoff==='function')scheduleMealTodoHandoff();/* v845: a ticked to-do reaches the Task Planner */
}
function loadMealPlan(planId,renderView=true){if(typeof clearAllocationMemo==='function')clearAllocationMemo();
 const plan=mealPlans.find(p=>p.id===planId);if(!plan)return;
 saveActiveMealPlan();activePlanId=planId;
 weekdayCategories=JSON.parse(JSON.stringify(plan.weekdayCategories||{}));
 weekdayMealOverrides={...(plan.weekdayMealOverrides||{})};weekdayRecipeFilters=JSON.parse(JSON.stringify(plan.weekdayRecipeFilters||{}));try{localStorage.setItem(weekdayRecipeFiltersKey,JSON.stringify(weekdayRecipeFilters))}catch(e){}
 autoPinTopCategories=true;pinnedCats=[...(plan.pinnedCats||[])];
 groceryTabActive=false,aiTabActive=false;allMealsActive=false;saveActiveMealPlan();
 try{localStorage.setItem('mealRotationWeekdayCategoriesV1',JSON.stringify(weekdayCategories));localStorage.setItem('mealRotationWeekdayMealOverridesV1',JSON.stringify(weekdayMealOverrides))}catch(e){}
 topIngredientExpanded.clear();topIngredientManualHiddenOverride.clear();
 showTop=true;editId=null;menuCat=null;if(typeof catchUpEmptyMealPlans==='function')try{catchUpEmptyMealPlans()}catch(e){}if(renderView){render();if(typeof maybePromptStartNextWeek==='function')setTimeout(maybePromptStartNextWeek,400)}/* v846 (O30) */
}
function nextMealPlanId(){return 'plan-'+Date.now().toString(36)+'-'+Math.random().toString(36).slice(2,8)}
// Stage 2 entry points reuse the existing plan and manual-slot formats.
function stage2FormField(parent,label,control){const wrap=document.createElement('label');wrap.className='recipe-bulk-field';const text=document.createElement('span');text.textContent=label;control.setAttribute('aria-label',label);if(control.type==='checkbox'){wrap.style.cssText='flex-direction:row;align-items:center;min-height:44px;gap:10px';control.style.cssText='width:20px;height:20px;min-height:20px;flex:none;margin:0';wrap.append(control,text)}else{if(control.tagName==='TEXTAREA')control.style.cssText='width:100%;box-sizing:border-box;padding:8px;border:1px solid #cfd5dd;border-radius:7px;font:inherit;resize:vertical';wrap.append(text,control)}parent.append(wrap);return control}
function stage2Select(items){const select=document.createElement('select');for(const [value,label]of items){const option=document.createElement('option');option.value=value;option.textContent=label;select.append(option)}return select}
function openAddMealTabDialog(){
 if(editId!==null){showAppMessage('Save or cancel the open recipe first.');return}
 const d=recipeBulkDialog('Add a meal'),field=document.createElement('input');field.type='text';field.placeholder='Any name, like Desserts';
 const suggestions=document.createElement('div');suggestions.style.cssText='display:flex;gap:8px;flex-wrap:wrap';
 for(const name of ['Breakfast','Lunch','Dinner'])if(!mealPlans.some(plan=>plan.name.trim().toLowerCase()===name.toLowerCase())){const button=document.createElement('button');button.type='button';button.className='smallbtn';button.textContent=name;button.style.minHeight='44px';button.onclick=()=>{field.value=name;field.focus()};suggestions.append(button)}
 d.panel.append(suggestions);stage2FormField(d.panel,'Meal name',field);field.previousElementSibling.remove();const error=document.createElement('p');error.className='recipe-bulk-error';error.setAttribute('role','status');d.panel.append(error);
 const actions=document.createElement('div');actions.className='meal-unified-actions';const save=document.createElement('button'),cancel=document.createElement('button');save.type=cancel.type='button';setIconButton(save,'save','Add meal');setIconButton(cancel,'cancel','Cancel');cancel.onclick=d.close;
 save.onclick=()=>{const name=field.value.trim();if(!name){error.textContent='Enter a name.';field.focus();return}if(mealPlans.some(plan=>plan.name.trim().toLowerCase()===name.toLowerCase())){error.textContent='You already have a meal with that name.';return}d.close();navigateAfterSettings(()=>createMealPlan(name))};
 field.onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();save.click()}};actions.append(save,cancel);d.panel.append(actions);field.focus();
}
function validateScheduleTarget(target){
 const plan=mealPlans.find(plan=>plan.id===target.planId);if(!plan||!weekdays.includes(target.day))throw Error('The selected meal or weekday is no longer available.');
 const raw=(target.week===1?previewMealPlanAdvance(null,null,plan.id)?.plan:plan)?.weekdayCategories?.[target.day]/* S475 */,groups=(Array.isArray(raw)?raw:[raw]).filter(cat=>cats.includes(cat));
 if(groups.length&&!target.occasional&&!groups.includes(target.category))throw Error('Choose one of this weekday’s assigned meal slots.');return plan;
}
function withSchedulingPlan(planId,action){
 saveActiveMealPlan();const previousId=activePlanId,target=mealPlans.find(plan=>plan.id===planId);if(!target)throw Error('The selected meal is no longer available.');
 function select(plan){activePlanId=plan.id;weekdayCategories=JSON.parse(JSON.stringify(plan.weekdayCategories||{}));weekdayMealOverrides={...plan.weekdayMealOverrides};weekdayRecipeFilters=JSON.parse(JSON.stringify(plan.weekdayRecipeFilters||{}));pinnedCats=[...(plan.pinnedCats||[])];autoPinTopCategories=plan.autoPinTopCategories}
 select(target);try{return action(target)}finally{saveActiveMealPlan();const previous=mealPlans.find(plan=>plan.id===previousId);if(previous)select(previous);saveActiveMealPlan()}
}
function validateRecipeScheduleTarget(mealId,target){
 if(editId!==null||mealPersistence.paused||groceryCheckStorageInvalid){throw Error('Save or recover the open changes before scheduling a meal.')}
 const plan=validateScheduleTarget(target),meal=meals.find(meal=>String(meal.id)===String(mealId));if(!meal)throw Error('This recipe is no longer available.');
 // The allocator emits a recipe once per day. Reject an unrepresentable second
 // slot before taking an Undo snapshot or changing any schedule or groceries.
 const displayed=getDisplayedWeekdayMealsForPlan(plan.id===activePlanId?{...plan,weekdayCategories,weekdayMealOverrides,weekdayRecipeFilters}:plan);
 const duplicate=displayed.find(entry=>entry.day===target.day&&String(entry.meal.id)===String(meal.id)&&!(target.occasional?entry.occasional&&entry.linkedTo==null:entry.cat===target.category||target.startGroup&&entry.occasional&&entry.linkedTo==null));
 if(duplicate)throw Error('This recipe is already scheduled in another group ('+duplicate.cat+') on '+target.day+'. A recipe can only appear once per weekday in each meal. Choose another group or day, or cancel to select another recipe.');
 return {plan,meal};
}
function scheduleMealFromGroups(mealId,target,options={}){
 const {plan,meal}=validateRecipeScheduleTarget(mealId,target);
 saveActiveMealPlan();const before=JSON.parse(captureState());
 withSchedulingPlan(target.planId,()=>applyManualWeekdayMeal(target.day,target.category,meal,null,!!target.occasional,{quiet:true,schedulingOnly:true,beforeState:before,startGroup:target.startGroup,automatic:target.startGroup&&meal.rotation}));
 if(options.transaction){options.transaction.allowedDays.push({planId:plan.id,day:target.day});return true}
 snapshot(JSON.stringify(before));finishScheduleChangeUndo(before);renderList();return true;
}
function openScheduleMealDialog(meal,fromPlan=null){
 if(editId!==null){showAppMessage('Save or cancel the open recipe first.');return}
 const d=recipeBulkDialog('Schedule '+(meal.name||'Untitled meal'));d.panel.classList.add('schedule-multiple-panel');d.panel.firstElementChild.setAttribute('role','heading');d.panel.firstElementChild.setAttribute('aria-level','2');
 const body=document.createElement('div');body.className='schedule-multiple-body';let planId=mealPlans.some(plan=>plan.id===fromPlan)?fromPlan:activePlanId,busy=false,when='this',on=new Set();const selected=new Set(),destinations=new Map();
 /* S300 (her ask 2026-12-26 1:06 PM): This week, Next week or Planned trips at the top. This week picks weekdays as before; the other two pick dates and save them as planned meals. */
 const weekDate=(day,week)=>{const d=cookingDateInWeek(day,mealPlanWeekStart(mealPlans.find(plan=>plan.id===planId)));if(week)d.setDate(d.getDate()+7);return cookingLocalDate(d)};
 const choices=document.createElement('fieldset'),whenRadios={};choices.className='schedule-plan-options schedule-when';choices.setAttribute('aria-label','When');for(const [value,text]of [['this','This week'],['next','Next week'],['trips','Planned trips']]){const label=document.createElement('label'),radio=document.createElement('input');label.className='recipe-bulk-choice';radio.type='radio';radio.name='schedule-when';radio.checked=value===when;radio.onchange=()=>{when=value;selected.clear();destinations.clear();error.textContent='';draw()};whenRadios[value]=radio;label.append(radio,document.createTextNode(text));choices.append(label)}
 const days=document.createElement('div');days.className='schedule-days';const error=document.createElement('p');error.className='recipe-bulk-error';error.setAttribute('role','status');
 const actions=document.createElement('div');actions.className='meal-unified-actions';const save=document.createElement('button'),cancel=document.createElement('button');save.type=cancel.type='button';setIconButton(save,'save','Schedule selected days');setIconButton(cancel,'cancel','Cancel scheduling');cancel.onclick=d.close;
 function groupsFor(day){const plan=mealPlans.find(plan=>plan.id===planId);if(!plan)return [];const raw=plan.id===activePlanId?weekdayCategories[day]:plan.weekdayCategories?.[day];return [...new Set((Array.isArray(raw)?raw:[raw]).filter(cat=>cats.includes(cat)))]}
 function update(){save.disabled=busy||!selected.size||when==='this'&&[...selected].some(day=>groupsFor(day).length>1&&!groupsFor(day).includes(destinations.get(day)))}
 // Each day's name sits on a small pill in its own color (her yes 2026-12-26 1:08 PM), the date beside it on every row (S326, her ask 2026-12-27).
 const today=cookingLocalDate(new Date());/* S327: a day already past is a little gray until ticked, and can still be ticked */const shortDate=date=>planDateLabel(date,false).replace(/^[^,]*, /,''),pill=(day,date)=>{const s=document.createElement('span');s.className='schedule-day-pill';s.style.background=colorForDay(day);s.textContent=day;return [s,document.createTextNode(shortDate(date))]};
 // The same rows for dates; a day that already has this recipe can't be ticked, and a ticked day names the meal it replaces.
 const note=text=>{const p=document.createElement('p');p.className='muted schedule-day-note';p.textContent=text;return p},replaces=(date,cat=null)=>{const now=plannedDayMeal(planId,date);return !now.name||cat&&now.cat!==cat||String(now.mealId)===String(meal.id)?null:note('Replaces '+now.name)};
 function dateRow(date){const item=document.createElement('div');item.className='schedule-day';item.dataset.date=date;const label=document.createElement('label'),check=document.createElement('input'),has=on.has(date),full=!has&&plannedDayMeal(planId,date).full;label.className='recipe-bulk-choice';label.classList.toggle('is-off',has||full);label.classList.toggle('is-past',date<today);check.type='checkbox';check.checked=has||selected.has(date);check.disabled=has||full;check.setAttribute('aria-label',planWeekday(date)+', '+shortDate(date));check.onchange=()=>{if(check.checked)selected.add(date);else selected.delete(date);draw();days.querySelector('[data-date="'+date+'"] input')?.focus({preventScroll:true})};label.append(check,...pill(planWeekday(date),date));item.append(label);if(has||full)item.append(note(has?'Already planned':'Can’t take a meal'));else if(selected.has(date)){const line=replaces(date);if(line)item.append(line)}return item}
 function draw(){days.replaceChildren();const trips=plannedTripDays(planId);whenRadios.trips.parentElement.hidden=!trips.length;if(when==='trips'&&!trips.length){when='this';whenRadios.this.checked=true;selected.clear()}
  if(when!=='this'){on=recipeScheduledDates(meal,planId);if(when==='next')for(const day of orderedDays())days.append(dateRow(weekDate(day,1)));else for(const trip of trips){const head=document.createElement('p');head.className='schedule-week-label';head.textContent=trip.name;days.append(head,...trip.dates.map(date=>dateRow(date)))}update();return}
  for(const day of orderedDays()){
  const item=document.createElement('div');item.className='schedule-day';item.dataset.day=day;const label=document.createElement('label'),check=document.createElement('input');label.className='recipe-bulk-choice';label.classList.toggle('is-past',weekDate(day,0)<today);check.type='checkbox';check.checked=selected.has(day);check.setAttribute('aria-label',day+', '+shortDate(weekDate(day,0)));check.onchange=()=>{if(check.checked)selected.add(day);else{selected.delete(day);destinations.delete(day)}draw();days.querySelector('[data-day="'+day+'"] input')?.focus({preventScroll:true})};label.append(check,...pill(day,weekDate(day,0)));item.append(label);
  const groups=groupsFor(day);if(check.checked&&groups.length>1){const field=document.createElement('fieldset');field.className='schedule-day-groups';field.setAttribute('aria-label','Meal group for '+day);const legend=document.createElement('legend');legend.textContent='Meal group';field.append(legend);for(const group of groups){const choice=document.createElement('label'),radio=document.createElement('input');choice.className='recipe-bulk-choice';radio.type='radio';radio.name='schedule-group-'+day;radio.checked=destinations.get(day)===group;radio.onchange=()=>{destinations.set(day,group);draw();[...days.querySelectorAll('input[type=radio]:checked')].find(input=>input.name==='schedule-group-'+day)?.focus({preventScroll:true})};choice.append(radio,document.createTextNode(group));field.append(choice)}item.append(field)}if(check.checked){const line=replaces(weekDate(day,0),groups.length>1?destinations.get(day)||'-':null);if(line)item.append(line)}days.append(item)
 }update()}
 if(showMealPlanTabs&&mealPlans.length>1){const plans=document.createElement('fieldset');plans.className='schedule-plan-options';const legend=document.createElement('legend');legend.textContent='Meal';plans.append(legend);for(const plan of mealPlans){const label=document.createElement('label'),radio=document.createElement('input');label.className='recipe-bulk-choice';radio.type='radio';radio.name='schedule-plan';radio.checked=plan.id===planId;radio.onchange=()=>{planId=plan.id;destinations.clear();if(when==='trips')selected.clear();error.textContent='';draw()};label.append(radio,document.createTextNode(plan.name));plans.append(label)}body.append(plans)}body.append(days);
 const signature=()=>JSON.stringify({activePlanId,planId,plans:mealPlans.map(plan=>[plan.id,plan.weekdayCategories,plan.weekdayMealOverrides,plan.weekSchedule,plan.cycleSlotChoices]),meals:meals.map(m=>[m.id,m.cat,m.linkedMealIds])});
 save.onclick=async()=>{if(busy)return;error.textContent='';busy=true;update();const requestPlan=planId,week=0,shownWeek=rotationWeekOffset,offMenu=recipeStatus(meal)!=='rotation';rotationWeekOffset=0;/* the days here are this week's, whichever week the Meals page shows */
  try{
   if(!showMealPlanTabs&&planId!==activePlanId)throw Error('The active meal plan changed. Reopen scheduling.');
   if(when!=='this'){const dates=[...selected].sort();if(!dates.length)throw Error('Choose at least one day.');rotationWeekOffset=shownWeek;d.close();await groupHistorySettled;if(!scheduleRecipeOn(meal,requestPlan,dates))return}else{
   const targets=orderedDays().filter(day=>selected.has(day)).map(day=>{const groups=groupsFor(day);if(groups.length>1&&!groups.includes(destinations.get(day)))throw Error('Choose a meal group for '+day+'.');return {planId:requestPlan,day,category:groups.length===1?groups[0]:destinations.get(day)||null,occasional:!groups.length}});if(!targets.length)throw Error('Choose at least one weekday.');
   for(const target of targets)validateRecipeScheduleTarget(meal.id,target);
   const plan=mealPlans.find(plan=>plan.id===requestPlan),duplicates=getDisplayedWeekdayMealsForPlan(plan).filter(entry=>!selected.has(entry.day)&&String(entry.meal.id)===String(meal.id)&&(rotationSelectable(entry,plan)||entry.occasional&&!entry.linkedTo)),stamp=signature();
   const decision=duplicates.length?await confirmDuplicateMealChoice(meal,duplicates,targets[0]):{replace:null};await groupHistorySettled;if(!d.overlay.isConnected)return;if(!decision)return;
   const replaceFuture=[];for(const info of futureDuplicateInfo(plan,meal).filter(info=>info.provenance!=='automatic')){const answer=await confirmDuplicateMealChoice(meal,[{...info.entry,weekLabel:'next week'}],targets[0]);if(!answer||!d.overlay.isConnected)return;if(answer.replace)replaceFuture.push(pendingChoiceKey(info.entry.day,info.entry.cat))}
   if(stamp!==signature()||requestPlan!==planId||rotationWeekOffset!==0)throw Error('The scheduled meals changed. Reopen scheduling.');
   applyRecipeBulk([String(meal.id)],{}, {scheduleMeals:{targets,replaceFuture,replacement:decision.replace?simpleSideOccurrenceKey(plan,decision.replace):null,week}});rotationWeekOffset=shownWeek;if(shownWeek)renderList({readOnly:true});d.close();clearUndoNote()}
   // v514: a recipe that is not in rotation may never have had its groceries chosen, so pick them right after scheduling.
   if(offMenu&&typeof openTopIngredientChooser==='function'&&!(typeof ingredientMasterActive==='function'&&ingredientMasterActive())){/* v668: the master grocery list chooses */await groupHistorySettled;const current=meals.find(m=>String(m.id)===String(meal.id));if(current){openTopIngredientChooser(current);const chooser=recipeViewer&&document.querySelector('[role=dialog][aria-label="Edit groceries"]');if(chooser)chooser.style.zIndex='30050'/* above the recipe page */}}
  }catch(problem){error.textContent=problem.message}finally{busy=false;rotationWeekOffset=shownWeek;if(d.overlay.isConnected)update()}
 };
 actions.append(save,cancel);d.panel.append(choices,body,error,actions);draw();
}
function prepareRecipeCreation(){
 if(document.querySelector('#editor .editor,[data-scheduled-recipe-draft],[data-viewer-recipe-draft],[data-recovery-draft="one-time-meal"]')||recipeViewer?.linkEdit){showAppMessage('Save or cancel the open recipe first.');return false}
 if(editId!==null||newRecipeDraftId!==null){editId=null;newRecipeDraftId=null;editorCategoryBaseline=null;editorDraftCategories=null;stopMealEditorPositioning()}
 return true;
}
let scheduledMealEditor=null;
function openCreateScheduledRecipe(target,selectionContext=null,current=null,asRecipe=false){
 if(!prepareRecipeCreation())return false;
 const origin=captureMealEditorOrigin(),group=cats.includes(current?.mealGroup)?current.mealGroup:cats.includes(target.category)?target.category:cats[0]||'';
 const draft={...(current?JSON.parse(JSON.stringify(current)):{}),id:id++,cat:group,name:current?.name||'',rotation:!appPlansMeals(),prep:current?.prep||'',cook:current?.cook||'',total:current?.total||'',url:current?.url||'',ingredients:current?.ingredients||[],_scheduledEditorDraft:true};
 delete draft.temporaryMeal;meals.push(draft);newRecipeDraftId=draft.id;
 scheduledMealEditor={target:{...target},selectionContext,current,oneTime:!asRecipe&&!!current,draftId:draft.id,origin,dialog:null,asRecipe};
 openEditor(draft.id,true,origin);stopMealEditorPositioning();
 /* v811 (S155): a new recipe from a week card (or a one-time meal saved as a recipe) opens the full-page editor, not a pop-up */
 $('editor').inert=false;
 decorateScheduledMealEditor();
 for(const cat of current?.mealGroups||[]){if(cat===group||!cats.includes(cat))continue;const add=$('categoryRows').querySelector('[aria-label="Add group membership"]');if(!add)break;add.click();const selects=$('categoryRows').querySelectorAll('select');const select=selects[selects.length-1];if(select){select.value=cat;select.dispatchEvent(new Event('change',{bubbles:true}))}}
 if(!current&&$('name').revealCardField)$('name').revealCardField();return true;
}
function decorateScheduledMealEditor(){
 const ctx=scheduledMealEditor;if(!ctx||editId!==ctx.draftId)return;
 let check=$('scheduledOneTime');if(!check&&ctx.oneTime){/* v811 (S155): one-time meals are made by name from Change meal; no One-time box here */check=document.createElement('input');check.type='checkbox';check.id='scheduledOneTime';check.checked=ctx.oneTime;const label=document.createElement('label');label.className='meal-checkbox-option';label.append(check,document.createTextNode('One-time meal'));const card=document.querySelector('#editor .meal-card-edit-mode');if(card)card.after(label);else $('name').after(label)}
 if(check)check.onchange=()=>{ctx.oneTime=check.checked;if(ctx.dialog)ctx.dialog.panel.querySelector('strong').textContent=ctx.current&&ctx.oneTime?'Edit one-time meal':ctx.oneTime?'Add One-Time Meal':'Create New Meal'};
 const groupLabel=$('categoryRows')?.previousElementSibling;if(groupLabel?.tagName==='LABEL'){/* v812: keep the + (picker) that sits inside the label */const t=[...groupLabel.childNodes].find(n=>n.nodeType===3);if(t)t.textContent='Meal Group';else groupLabel.prepend('Meal Group')}
 $('cancel').onclick=()=>finishScheduledMealEditor(false);
 $('delete').onclick=()=>{if(ctx.current&&!ctx.asRecipe){const target=ctx.target;finishScheduledMealEditor(false);withSchedulingPlan(target.planId,()=>resumeWeekSlot(target.day,target.category))}else finishScheduledMealEditor(false)};
}
function finishScheduledMealEditor(saved){
 const ctx=scheduledMealEditor;if(!ctx)return;
 if(!saved)rollbackEditorCategories();scheduledMealEditor=null;newRecipeDraftId=null;editId=null;editorCategoryBaseline=null;editorDraftCategories=null;
 const root=$('editor');root.innerHTML='';document.body.insertBefore(root,$('list'));ctx.dialog?.close();restoreMealEditorScroll();
 if(saved)ctx.selectionContext?.complete?.();else ctx.selectionContext?.cancel?.();
}
function saveScheduledMealEditor(next,memberships,rotation){
 const ctx=scheduledMealEditor;if(!ctx)return false;if(!ctx.target.side)validateScheduleTarget(ctx.target);
 const recipe={...next,rotation,cat:memberships.find(item=>String(item.id)===String(ctx.draftId))?.cat||next.cat};delete recipe.id;delete recipe._scheduledEditorDraft;delete recipe.temporaryMeal;
 const draftIndex=meals.findIndex(meal=>meal.id===ctx.draftId),draft=meals[draftIndex];meals.splice(draftIndex,1);
 try{
  /* v647: a new one-time 'Leftovers' uses the built-in Leftovers card */const builtIn=ctx.oneTime&&!ctx.current&&String(recipe.name||'').trim().toLocaleLowerCase()==='leftovers'&&typeof leftoversCardMeal==='function'?(leftoversCardMeal()||(ensureLeftoversCard(),leftoversCardMeal())):null;
  if(builtIn){applyRecipeBulk([String(builtIn.id)],{},{render:false,mealSelection:{planId:ctx.target.planId,week:0,day:ctx.target.day,category:ctx.target.occasional?null:ctx.target.category,mealId:String(builtIn.id),occasional:!!ctx.target.occasional}});finishScheduledMealEditor(true);return true}
  if(ctx.oneTime){const details={...recipe,mealGroup:recipe.cat,mealGroups:memberships.map(item=>item.cat).filter(Boolean)};let saved=false;withSchedulingPlan(ctx.target.planId,()=>{saved=saveOneTimeMeal(ctx.target.day,ctx.target.category,recipe.name,recipe.ingredients,ctx.current?.id,details)});if(!saved){meals.splice(draftIndex,0,draft);return false}}
  else if(ctx.target.side)createRecipeForSide({recipe,groups:memberships.map(item=>item.cat).filter(Boolean),includeGroceries:true},ctx.target.side);/* v933 (D10) */
  else applyRecipeBulk([],{}, {render:false,createScheduledRecipe:{owner:'recipe:'+ctx.draftId,target:ctx.target,recipe,groups:memberships.map(item=>item.cat).filter(Boolean),includeGroceries:true}});
  finishScheduledMealEditor(true);return true;
 }catch(error){meals.splice(Math.min(draftIndex,meals.length),0,draft);throw error}
}
function addScheduledRecipeDraft(draft,transaction){
 if(draft.target)validateScheduleTarget(draft.target);const recipe=draft.recipe;if(!recipe||!String(recipe.name||'').trim()||!Array.isArray(recipe.ingredients)||recipe.ingredients.some(line=>typeof line!=='string')||typeof recipe.rotation!=='boolean')throw Error('Invalid recipe draft.');
 if(!cats.length&&recipe.cat==='Misc')cats.push('Misc');if(!cats.includes(recipe.cat))throw Error('Choose an existing recipe group.');
 const created={...recipe,groceryDefaultAll:true,keepAsIdea:!recipe.rotation,id:id++,name:recipe.name.trim(),prep:recipe.prep??'',cook:recipe.cook??'',total:recipe.total??'',linkedMealIds:recipe.linkedMealIds||[]};meals.push(created);transaction.createdRecipeId=created.id;
 const selections=JSON.parse(localStorage.getItem('mealRotationSelectedIngredientsV1')||'{}');selections[String(created.id)]=draft.includeGroceries?[...created.ingredients]:[];
 const groups=[...new Set(draft.groups||[recipe.cat])].filter(cat=>cat!==recipe.cat);if(groups.length){created.linkGroup='linked-'+created.id+'-'+Date.now();for(const cat of groups){if(!cats.includes(cat))throw Error('Choose an existing meal group.');const copy={...JSON.parse(JSON.stringify(created)),id:id++,cat};meals.push(copy);selections[String(copy.id)]=draft.includeGroceries?[...copy.ingredients]:[]}}
 localStorage.setItem('mealRotationSelectedIngredientsV1',JSON.stringify(selections));
}

function createMealPlan(name){
 const clean=String(name||'').trim();if(!clean)return;
 saveActiveMealPlan();snapshot();showMealPlanTabs=true;localStorage.setItem('mealRotationShowPlanTabsV1','true');const created={id:nextMealPlanId(),name:clean,weekdayCategories:{},weekdayMealOverrides:{},weekdayRecipeFilters:{},autoPinTopCategories:true,pinnedCats:[],...(appPlansMeals()?{}:{ownMealsV1:{schedule:{days:{},turns:{},leftovers:[]}}})};
 mealPlans.push(created);loadMealPlan(created.id);
}
function restoreMealPlansFromBackup(data){
 if(!data||!Array.isArray(data.plans)||!data.plans.length)return;
 const valid=data.plans.filter(p=>p&&typeof p.id==='string'&&typeof p.name==='string'&&p.weekdayCategories&&typeof p.weekdayCategories==='object');
 if(!valid.length)return;
 mealPlans=JSON.parse(JSON.stringify(valid));mealPlans.forEach(p=>{if(typeof p.autoPinTopCategories!=='boolean')p.autoPinTopCategories=false});activePlanId=valid.some(p=>p.id===data.activeId)?data.activeId:valid[0].id;
 const plan=mealPlans.find(p=>p.id===activePlanId);
 weekdayCategories=JSON.parse(JSON.stringify(plan.weekdayCategories));
 weekdayMealOverrides={...(plan.weekdayMealOverrides||{})};autoPinTopCategories=true;pinnedCats=[...(plan.pinnedCats||[])];saveActiveMealPlan();
}
// Meal Groups display order is independent of category/weekday/schedule ordering.
const MASTER_GROUP_ORDER_KEY='mealRotationGroupDisplayOrderV1';
let masterGroupOrder=null,masterGroupDragCleanup=null;
const validMasterGroupOrder=value=>Array.isArray(value)&&value.every(x=>typeof x==='string'&&x.trim())&&new Set(value).size===value.length;
try{const raw=localStorage.getItem(MASTER_GROUP_ORDER_KEY);if(raw!==null){const value=JSON.parse(raw);if(validMasterGroupOrder(value))masterGroupOrder=value}}catch(e){/* Keep unknown legacy storage intact until an explicit reorder/reset. */}
function masterOrderedGroups(automatic){return masterGroupOrder===null?automatic:[...masterGroupOrder.filter(c=>cats.includes(c)),...cats.filter(c=>!masterGroupOrder.includes(c))]}
function writeMasterGroupOrder(next,recordHistory=true){
 if(typeof groupReorderState!=='undefined'&&groupReorderState){if(next!==null)groupReorderState.resetDefault=false;masterGroupOrder=next===null?null:[...next];return true}
 try{if(next===null)localStorage.removeItem(MASTER_GROUP_ORDER_KEY);else localStorage.setItem(MASTER_GROUP_ORDER_KEY,JSON.stringify(next))}catch(e){showAppMessage('Group order could not be saved. Your previous order and meal data are unchanged.');return false}
 if(recordHistory)snapshot();masterGroupOrder=next===null?null:[...next];return true;
}
function restoreMasterGroupOrder(next){const value=validMasterGroupOrder(next)?next:null;return JSON.stringify(value)===JSON.stringify(masterGroupOrder)||writeMasterGroupOrder(value,false)}
function renameMasterGroupOrder(old,next){return masterGroupOrder===null||!masterGroupOrder.includes(old)||writeMasterGroupOrder(masterGroupOrder.map(c=>c===old?next:c),false)}
function removeMasterGroupOrder(category){return masterGroupOrder===null||!masterGroupOrder.includes(category)||writeMasterGroupOrder(masterGroupOrder.filter(c=>c!==category),false)}
function weekdayOrderedGroups(){return [...weekdayAssignedGroups(cats)].filter(group=>cats.includes(group))}
function weekdayGroupOrderNeedsReset(){const assigned=weekdayOrderedGroups(),set=new Set(assigned);return JSON.stringify(masterOrderedGroups(masterDisplayOrder()).filter(group=>set.has(group)))!==JSON.stringify(assigned)}
function resetWeekdayGroupOrder(){const assigned=weekdayOrderedGroups(),set=new Set(assigned);return writeMasterGroupOrder([...assigned,...masterOrderedGroups(masterDisplayOrder()).filter(group=>!set.has(group))])}
function currentMasterGroupOrder(){const shown=[...document.querySelectorAll('#list .master-category-card')].map(card=>card.dataset.category).filter(category=>cats.includes(category));return shown.length===cats.length?shown:masterOrderedGroups(masterDisplayOrder())}
function installMasterGroupDragging(wrap,reset){
 const events=new AbortController(),signal=events.signal;let gesture=null,suppressClick=false;
 const on=(target,event,handler,options={})=>target.addEventListener(event,handler,{...options,signal});
 const weekdayLocked=(parent,card)=>parent?.parentElement?.dataset?.groupSection==='weekly'&&!(typeof groupReorderState!=='undefined'&&groupReorderState)&&weekdayAssignedGroups(cats).includes(card.dataset.category);/* v730 (S54): only weekly groups that HAVE a weekday are locked to weekday order */
 /* v1001 (O45, her ask 2026-12-25 7:05 PM): a held group can also be dropped on the other heading. That heading waits at the edge of the screen while the real one is out of sight. */
 const dropHeading={weekly:'Weekly meal groups',other:'Other meal groups'};
 const dropKeyFor=(parent,category)=>{const from=parent?.parentElement?.dataset?.groupSection;return typeof groupReorderState!=='undefined'&&groupReorderState||!dropHeading[from]||from==='other'&&isSpiceMixGroupName(category)?null:from==='weekly'?'other':'weekly'};
 const makeDrop=(key,height)=>{const bar=document.createElement('div');bar.className='group-drop-bar';bar.setAttribute('aria-hidden','true');const name=document.createElement('span'),hint=document.createElement('span');name.className='master-group-section-name';name.textContent=dropHeading[key];hint.className='master-group-section-count';hint.textContent='Drop here';bar.append(name,hint);bar.style.visibility='hidden';document.body.append(bar);
  const slot=document.createElement('div');slot.className='group-drop-slot';slot.style.height=height+'px';return {key,bar,slot,over:false,onHeading:false,snap:0,before:undefined}};
 /* v1005 (her phone check 2026-12-25): the held group lands inside the box. The box opens to make room for it and holds on until the finger is clearly out, and the page keeps still meanwhile. */
 const updateDrop=drag=>{
  const drop=drag.drop;if(!drop)return;const other=drop.key==='other',box=wrap.querySelector('.master-group-section[data-group-section="'+drop.key+'"]'),head=box?.querySelector('.master-group-section-toggle'),body=box?.querySelector('.master-group-section-body');
  const top=Math.max(0,wrap.querySelector('.master-categories-heading')?.getBoundingClientRect().bottom||0),bottom=Math.min(innerHeight,...[...document.querySelectorAll('.unified-nav-fab')].map(b=>b.getBoundingClientRect()).filter(r=>r.height&&r.top>innerHeight/2).map(r=>r.top-8));
  const at=head?.getBoundingClientRect(),shown=!!at&&at.top>=top-2&&at.bottom<=bottom,open=!!body&&!body.hidden,y=drag.y;
  const rest=shown?at.height:56,full=44+drag.height+10,restTop=shown?at.top:other?bottom-rest-6:Math.max(70,top+6),fullTop=Math.max(4,Math.min(restTop,bottom-full-6));
  const boxTop=drop.onHeading?fullTop:restTop,boxBottom=drop.onHeading?fullTop+full:restTop+rest,list=shown&&open;
  /* past the box toward the screen edge still counts as in it */
  const reach=other?(!shown||at.bottom>bottom-90?Infinity:list?0:90):Infinity;
  drop.onHeading=!!drag.moved&&(other?y>=boxTop&&y<=boxBottom+reach:y<=boxBottom&&y>=boxTop-reach);
  const inList=!drop.onHeading&&open&&(other?shown&&y>at.bottom:y>top&&y<bottom&&y<=body.getBoundingClientRect().bottom&&y>=body.getBoundingClientRect().top);
  drop.over=!!drag.moved&&(drop.onHeading||inList);
  /* near the waiting box the page scrolls toward the real heading */
  drop.waitTop=other&&(!shown||at.bottom>bottom-90)?restTop:null;drop.waitBottom=!other&&!shown?restTop+rest:null;
  drop.snap+=((drop.onHeading?1:0)-drop.snap)*.3;if(Math.abs((drop.onHeading?1:0)-drop.snap)<.02)drop.snap=drop.onHeading?1:0;const snap=drop.snap;
  drop.bar.style.visibility=!shown||snap>0?'visible':'hidden';drop.bar.style.top=restTop+(fullTop-restTop)*snap+'px';drop.bar.style.height=rest+(full-rest)*snap+'px';drop.bar.style.paddingBottom=(drag.height+10)*snap+'px';
  drop.landing=fullTop+44;
  drop.bar.classList.toggle('group-drop-over',drop.onHeading);head?.classList.toggle('group-drop-here',shown);head?.classList.toggle('group-drop-over',shown&&drop.over);drag.card.classList.toggle('group-drop-leaving',drop.over);
  /* the open Other list also takes the exact spot; Weekly keeps its own night order, and two columns only take the section */
  if(inList&&other&&wrap.dataset.groupsLayout!=='two'){const cards=[...body.querySelectorAll(':scope>.master-category-card')],gap=drop.slot.isConnected?drop.slot.offsetHeight+8:0;let passed=false;const next=cards.find(card=>{passed=passed||!!(gap&&drop.slot.compareDocumentPosition(card)&Node.DOCUMENT_POSITION_FOLLOWING);const r=card.querySelector('.master-category-header').getBoundingClientRect();return drag.y<r.top+r.height/2-(passed?gap:0)});drop.before=next?.dataset.category??null;if(drop.slot.parentElement!==body||drop.slot.nextElementSibling!==(next||null))body.insertBefore(drop.slot,next||null)}
  else{drop.before=drop.onHeading&&other&&list&&wrap.dataset.groupsLayout!=='two'?body.querySelector(':scope>.master-category-card')?.dataset.category??null:undefined;drop.slot.remove()}/* on the open list's heading it goes first */
 };
 const clearDrop=drag=>{const drop=drag.drop;if(!drop)return;drop.bar.remove();drop.slot.remove();drag.card.classList.remove('group-drop-leaving');wrap.querySelectorAll('.group-drop-here').forEach(x=>x.classList.remove('group-drop-here','group-drop-over'))};
 const cardsIn=parent=>[...parent.querySelectorAll(':scope>.master-category-card')].filter(card=>cats.includes(card.dataset.category)&&!weekdayLocked(parent,card));/* v729 (S52): groups sit inside the Weekly/Other section bodies, so a drag only moves cards inside its own body */
 const eligible=target=>{
  if(recipeBulkMode)return null;const card=target.closest('.master-category-card');if(!card||!cats.includes(card.dataset.category)||target.closest('.master-category-meal,.editor,[contenteditable="true"]'))return null;
  const control=target.closest('button,a,input,select,textarea,summary,[role="button"]');
  if(control&&!control.classList.contains('organize-drag-handle')&&(!control.classList.contains('master-category-title')||target.closest('svg')))return null;
  return card;
 };
 const arrange=drag=>{
  drag.order.forEach((category,index)=>{const card=drag.nodes.find(card=>card.dataset.category===category);if(card)card.style.order=index+1});
 };
 const end=(cancel=false)=>{
  const drag=gesture;if(!drag)return;gesture=null;clearTimeout(drag.timer);cancelAnimationFrame(drag.frame);
  if(drag.phase==='drag'){
   const moving=!cancel&&drag.drop?.over?drag.drop:null;if(moving)drag.order=[...drag.before];/* leaving the section: its own order stays */
   const changed=JSON.stringify(drag.order)!==JSON.stringify(drag.before);
   const full=masterOrderedGroups(masterDisplayOrder()),members=new Set(drag.before);let slot=0;const merged=full.map(group=>members.has(group)?drag.order[slot++]:group);/* the section's groups swap places in the full order; every other group keeps its place */
   const accepted=!cancel&&(!changed||writeMasterGroupOrder(merged));
   const final=accepted?drag.order:drag.before,top=drag.card.getBoundingClientRect().top;
   for(const category of final){const card=drag.nodes.find(card=>card.dataset.category===category);if(card){card.style.removeProperty('order');card.style.removeProperty('--group-closed-height');drag.parent.append(card)}}
   drag.parent.classList.remove('master-group-drag-active');drag.card.classList.remove('master-group-dragging');drag.ghost?.remove();
   for(const card of drag.parent.querySelectorAll(':scope>.master-category-card'))card.style.removeProperty('--group-closed-height');clearDrop(drag);
   if(reset)reset.hidden=!!groupReorderState||!weekdayGroupOrderNeedsReset();
   if(accepted&&changed){window.scrollBy({top:drag.card.getBoundingClientRect().top-top,behavior:'instant'})}else window.scrollTo({top:drag.originalScroll,behavior:'instant'});
   drag.focus?.isConnected&&drag.focus.focus({preventScroll:true});
   if(moving)requestAnimationFrame(()=>moveMealGroup(drag.category,moving.key==='weekly',moving.before));
   else if(drag.blocked&&drag.moved&&!cancel&&typeof aiToast==='function')aiToast('Groups with a weekday follow their weekday order.');
  }
  if(drag.phase!=='pending')suppressClick=true;
  if(drag.source==='pointer'&&wrap.hasPointerCapture(drag.id))wrap.releasePointerCapture(drag.id);
 };
 masterGroupDragCleanup=()=>{end(true);events.abort()};
 const frame=now=>{
  const drag=gesture;if(drag?.phase!=='drag')return;
  const elapsed=Math.min(40,drag.last?now-drag.last:16.7)/16.7;drag.last=now;
  const edge=65,up=drag.drop?.waitBottom,down=drag.drop?.waitTop,velocity=!drag.moved||drag.drop?.onHeading?0:down!=null&&drag.y>down-90?Math.min(7,(drag.y-down+90)/8):up!=null&&drag.y<up+90?-Math.min(7,(up+90-drag.y)/8):drag.y<edge?-Math.min(14,(edge-drag.y)/3):drag.y>innerHeight-edge?Math.min(14,(drag.y-innerHeight+edge)/3):0;
  if(velocity){window.scrollBy(0,velocity*elapsed);drag.direction=Math.sign(velocity);drag.correction=0}
  updateDrop(drag);
  const free=Math.max(4,Math.min(innerHeight-drag.height-4,drag.y-drag.offset)),snap=drag.drop?.snap||0;
  drag.ghost.style.top=free+((drag.drop?.landing??free)-free)*snap+'px';drag.ghost.style.left=drag.left+10*snap+'px';drag.ghost.style.width=drag.width-20*snap+'px';
  const index=drag.order.indexOf(drag.category),next=index<0||drag.drop?.over?null:drag.order[index+(drag.direction>0?1:-1)];
  if(drag.direction&&next){const node=drag.nodes.find(card=>card.dataset.category===next),box=node.getBoundingClientRect(),y=drag.y-drag.correction;
   if(drag.direction>0?y>box.top+box.height/2:y<box.top+box.height/2){drag.order.splice(index,1);drag.order.splice(index+(drag.direction>0?1:-1),0,drag.category);arrange(drag)}
  }
  drag.frame=requestAnimationFrame(frame);
 };
 const activate=drag=>{
  if(gesture!==drag||drag.phase!=='pending'||!wrap.isConnected)return;
  clearTimeout(drag.timer);if(Math.abs(scrollY-drag.originalScroll)>3){drag.phase='scroll';return}
  const dropKey=dropKeyFor(drag.card.parentElement,drag.category);
  if(drag.blocked&&!dropKey){drag.phase='blocked';suppressClick=true;return}/* S340: a hold edits the group; the reason shows once she tries to drag it */
  drag.parent=drag.card.parentElement;drag.phase='drag';suppressClick=true;drag.nodes=cardsIn(drag.parent);drag.before=drag.nodes.map(card=>card.dataset.category);drag.order=[...drag.before];drag.focus=document.activeElement;
  const box=drag.card.getBoundingClientRect(),header=drag.card.querySelector('.master-category-header'),head=header.getBoundingClientRect();
  drag.height=head.height+2;drag.left=box.left;drag.width=box.width;drag.offset=Math.max(8,Math.min(drag.height/2,drag.startY-head.top));
  for(const card of drag.parent.querySelectorAll(':scope>.master-category-card'))card.style.setProperty('--group-closed-height',card.querySelector('.master-category-header').offsetHeight+2+'px');
  // Clip bodies without detaching the held target or changing expansion state.
  drag.parent.classList.add('master-group-drag-active');drag.card.classList.add('master-group-dragging');
  window.scrollBy({top:drag.card.getBoundingClientRect().top-(drag.startY-drag.offset),behavior:'instant'});
  drag.correction=drag.startY-(drag.card.getBoundingClientRect().top+drag.height/2);
  drag.ghost=document.createElement('div');drag.ghost.className='master-category-card master-group-drag-ghost';drag.ghost.setAttribute('aria-hidden','true');drag.ghost.inert=true;drag.ghost.append(header.cloneNode(true));
  for(const node of drag.ghost.querySelectorAll('[id]'))node.removeAttribute('id');
  drag.ghost.style.cssText='position:fixed;left:'+box.left+'px;top:'+(drag.startY-drag.offset)+'px;width:'+box.width+'px;height:'+drag.height+'px;pointer-events:none;z-index:10010';document.body.append(drag.ghost);if(dropKey)drag.drop=makeDrop(dropKey,drag.height);navigator.vibrate?.(15);
  if(drag.source==='pointer')wrap.setPointerCapture(drag.id);drag.frame=requestAnimationFrame(frame);
 };
 const begin=(target,x,y,source,id)=>{
  suppressClick=false;const card=eligible(target);if(!card||editId!==null||document.querySelector('[role="dialog"]'))return;
  const drag={card,category:card.dataset.category,source,id,startX:x,startY:y,y,previousY:y,originalScroll:scrollY,phase:'pending',blocked:weekdayLocked(card.parentElement,card)};gesture=drag;if(target.closest('.organize-drag-handle'))activate(drag);else drag.timer=setTimeout(()=>activate(drag),holdMs());
 };
 const move=(x,y,event)=>{
  const drag=gesture;if(!drag)return;
  if(drag.phase==='pending'&&(Math.hypot(x-drag.startX,y-drag.startY)>8||event.cancelable===false)){clearTimeout(drag.timer);drag.phase='scroll'}
  if(drag.phase==='blocked'&&Math.hypot(x-drag.startX,y-drag.startY)>8){drag.phase='scroll';if(typeof aiToast==='function')aiToast('Groups with a weekday follow their weekday order.')}
  if(drag.phase!=='drag')return; // The browser owns ordinary vertical swipes.
  if(event.cancelable===false){end(true);return}
  event.preventDefault();event.stopPropagation();if(!drag.moved&&Math.hypot(x-drag.startX,y-drag.startY)<8)return;drag.moved=true;const delta=y-drag.previousY;if(delta)drag.direction=Math.sign(delta);drag.previousY=y;drag.y=y;
 };
 on(wrap,'touchstart',e=>{suppressClick=false;if(e.touches.length!==1||gesture){end(true);return}const t=e.changedTouches[0];begin(e.target,t.clientX,t.clientY,'touch',t.identifier)},{passive:false});
 on(document,'touchmove',e=>{const drag=gesture;if(drag?.source!=='touch')return;const t=[...e.changedTouches].find(t=>t.identifier===drag.id);if(t)move(t.clientX,t.clientY,e)},{capture:true,passive:false});
 on(document,'touchend',e=>{const drag=gesture;if(drag?.source!=='touch'||![...e.changedTouches].some(t=>t.identifier===drag.id))return;if(drag.phase==='drag'){if(e.cancelable)e.preventDefault();e.stopPropagation()}end()},{capture:true,passive:false});
 on(document,'touchcancel',()=>{if(gesture?.source==='touch')end(true)},{capture:true});
 on(wrap,'pointerdown',e=>{suppressClick=false;if(e.pointerType==='touch'||e.button!==0)return;if(gesture){end(true);return}begin(e.target,e.clientX,e.clientY,'pointer',e.pointerId)});
 on(document,'pointermove',e=>{if(gesture?.source==='pointer'&&gesture.id===e.pointerId)move(e.clientX,e.clientY,e)},{capture:true,passive:false});
 on(document,'pointerup',e=>{const drag=gesture;if(drag?.source!=='pointer'||drag.id!==e.pointerId)return;if(drag.phase==='drag'){e.preventDefault();e.stopPropagation()}end()},{capture:true});
 on(document,'pointercancel',e=>{if(gesture?.source==='pointer'&&gesture.id===e.pointerId)end(true)},{capture:true});
 on(wrap,'lostpointercapture',e=>{if(e.target===wrap&&gesture?.source==='pointer'&&gesture.id===e.pointerId)end(true)});
 on(wrap,'click',e=>{if(suppressClick){suppressClick=false;e.preventDefault();e.stopImmediatePropagation()}},{capture:true});
 on(wrap,'contextmenu',e=>{if(gesture?.phase==='pending'){e.preventDefault();activate(gesture)}});
 on(document,'keydown',e=>{suppressClick=false;if(e.key==='Escape'&&gesture){e.preventDefault();e.stopPropagation();end(true)}},{capture:true});
 on(window,'blur',()=>end(true));on(window,'resize',()=>end(true));on(document,'visibilitychange',()=>{if(document.hidden)end(true)});
}

const MASTER_CATEGORIES_VALUE='__all_categories__';
let masterCategoriesView=false;try{masterCategoriesView=sessionStorage.getItem('mealRotationMasterCategoriesV1')==='true'}catch(e){}
// UI-only section visibility, independent for each group and included in backups.
const masterSectionExpansionKey='mealRotationGroupSectionExpansionV1',masterSectionExpansion=new Map();
try{const saved=JSON.parse(localStorage.getItem(masterSectionExpansionKey)||'null');if(saved?.version===1&&saved.groups&&typeof saved.groups==='object'&&!Array.isArray(saved.groups))for(const [category,sections]of Object.entries(saved.groups)){
 if(sections&&typeof sections==='object'&&!Array.isArray(sections)){const known={};for(const key of ['rotation','ideas','up-next','back-burner'])if(typeof sections[key]==='boolean')known[key]=sections[key];masterSectionExpansion.set(category,known)}
}}catch(e){}
function masterRecipeSectionOpen(category,rotation){const key=rotation===true?'rotation':rotation===false?'up-next':rotation;return masterSectionExpansion.get(category)?.[key]??(key!=='back-burner'&&key!=='explore')}
// v635: a section that nobody has opened or closed starts closed when it is empty; her own choice always wins.
function masterRecipeSectionSaved(category,rotation){return masterSectionExpansion.get(category)?.[rotation===true?'rotation':rotation===false?'up-next':rotation]!==undefined}
function forceMasterRecipeSectionOpen(category,rotation,open){masterSectionExpansion.set(category,{...masterSectionExpansion.get(category),[rotation===true?'rotation':rotation===false?'up-next':rotation]:open});saveMasterSectionExpansion()}
function saveMasterSectionExpansion(){try{localStorage.setItem(masterSectionExpansionKey,JSON.stringify({version:1,groups:Object.fromEntries(masterSectionExpansion)}))}catch(e){/* Keep navigation preferences in memory if storage is unavailable. */}}
function setMasterRecipeSectionOpen(category,rotation,open){
 if(masterRecipeSectionOpen(category,rotation)===open)return false;
 masterSectionExpansion.set(category,{...masterSectionExpansion.get(category),[rotation===true?'rotation':rotation===false?'up-next':rotation]:open});saveMasterSectionExpansion();return true;
}
function copyMasterSectionExpansion(oldName,newName){if(masterSectionExpansion.has(oldName)){masterSectionExpansion.set(newName,{...masterSectionExpansion.get(oldName)});saveMasterSectionExpansion()}}
const masterExpandedCategories=new Set();let masterExpansionInitialized=false;
function initializeMasterCategoryExpansion(extraCategory){
 masterExpansionInitialized=true;
 masterExpandedCategories.clear();
 // Menu navigation starts collapsed; a category button opens only its category.
 if(extraCategory&&cats.includes(extraCategory))masterExpandedCategories.add(extraCategory);
}

function buildGroupedMealPicker(container,search,entries,searchMode,pinSelected=false,scrollExpandedToTop=false,resetOnSelect=false,compactPinned=false,leftChevrons=false,behavior={}){
 // Entries: {meal, checked, onChange}. Keep selections when groups collapse or searches change.
 const groups=new Map();entries.forEach(entry=>{const cat=entry.meal.cat||'Unassigned meals';if(!groups.has(cat))groups.set(cat,[]);groups.get(cat).push(entry)});
 const sections=[];let searching=false,searchExpansion=[];
 const selectedArea=document.createElement('div');
 if(pinSelected){selectedArea.style.cssText='border-bottom:1px solid #ddd;margin-bottom:8px';container.append(selectedArea)}
 const selectedRows=[];
 function refreshPinned(){
  if(!pinSelected)return;
  selectedArea.replaceChildren();selectedRows.length=0;
  const selected=entries.filter(e=>e.checked).sort((a,b)=>a.meal.name.localeCompare(b.meal.name));
  for(const entry of selected){
   const row=document.createElement('label');row.style.cssText=compactPinned?'display:flex;align-items:center;gap:8px;padding:3px 4px;line-height:1.25;min-height:32px;cursor:pointer':'display:flex;align-items:center;gap:10px;padding:10px 4px';
   const cb=document.createElement('input');cb.type='checkbox';cb.checked=true;cb.style.cssText='width:20px;height:20px;flex-shrink:0';
   cb.onchange=()=>{entry.checked=false;if(entry.checkbox)entry.checkbox.checked=false;entry.onChange(false);search.dispatchEvent(new Event('input'));if(resetOnSelect)sections.forEach(s=>s.setExpanded(false));container.scrollTop=0};
   const label=document.createElement('span');label.textContent=entry.meal.name;label.style.flex='1';
   const group=document.createElement('small');group.textContent=entry.meal.cat||'Unassigned meals';group.style.cssText='color:#777;font-size:12px';
   if(leftChevrons)row.className='meal-editor-linked-row';row.append(cb,label,group);selectedArea.append(row);selectedRows.push(row);
  }
  selectedArea.style.display=selected.length?'block':'none';
 }
 [...groups.keys()].sort((a,b)=>Number(groups.get(b).some(x=>x.checked))-Number(groups.get(a).some(x=>x.checked))||a.localeCompare(b)).forEach(cat=>{
  const section=document.createElement('div');section.style.cssText='border-bottom:1px solid #ddd';
  const header=document.createElement('button');header.type='button';header.style.cssText='display:flex;align-items:center;justify-content:space-between;width:100%;padding:12px 6px;text-align:left;background:transparent;border:0;color:inherit;font-weight:600;cursor:pointer';
  const name=document.createElement('span');name.textContent=cat;const arrow=document.createElement('span');if(leftChevrons){arrow.className='meal-editor-group-chevron';arrow.innerHTML='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m6 9 6 6 6-6"/></svg>'}else arrow.textContent='▸';if(leftChevrons){header.append(arrow,name);header.classList.add('meal-editor-group-heading');name.style.flex='1'}else header.append(name,arrow);
  const body=document.createElement('div');body.style.cssText=leftChevrons?'display:none;padding:0 0 4px':'display:none;padding:0 4px 6px 14px';
  groups.get(cat).sort((a,b)=>Number(!!b.checked)-Number(!!a.checked)||a.meal.name.localeCompare(b.meal.name)).forEach(entry=>{
   const row=document.createElement('label');row.style.cssText='display:flex;align-items:center;gap:10px;padding:9px 3px;cursor:pointer';
   const cb=document.createElement('input');cb.type='checkbox';cb.checked=!!entry.checked;cb.style.cssText='width:20px;height:20px;flex-shrink:0';cb.onchange=()=>{entry.checked=cb.checked;entry.onChange(cb.checked);search.dispatchEvent(new Event('input'));if(resetOnSelect){sections.forEach(s=>s.setExpanded(false));container.scrollTop=0;const outer=container.closest('[data-label-manager-list]');if(outer)outer.scrollTop=0;}else if(cb.checked&&pinSelected)container.scrollTop=0};
   const text=document.createElement('span');text.textContent=entry.meal.name;if(leftChevrons)row.className='meal-editor-linked-row';row.append(cb,text);body.append(row);entry.row=row;entry.checkbox=cb;
  });
  let expanded=!behavior.startCollapsed&&!pinSelected&&groups.get(cat).some(x=>x.checked);const setExpanded=value=>{expanded=value;body.style.display=value?'block':'none';if(leftChevrons){arrow.classList.toggle('expanded',value);header.setAttribute('aria-expanded',String(value))}else arrow.textContent=value?'▾':'▸'};
  header.onclick=()=>{const opening=!expanded;setExpanded(opening);if(opening&&scrollExpandedToTop){requestAnimationFrame(()=>{const offset=header.getBoundingClientRect().top-container.getBoundingClientRect().top;container.scrollTop+=offset})}};setExpanded(expanded);section.append(header,body);container.append(section);sections.push({section,entries:groups.get(cat),setExpanded,getExpanded:()=>expanded});
 });
 const empty=behavior.emptyText?document.createElement('p'):null;if(empty){empty.className='muted';empty.textContent=behavior.emptyText;container.append(empty)}
 container.collapseMealGroups=()=>sections.forEach(group=>group.setExpanded(false));
 search.oninput=()=>{
  const query=search.value.trim().toLocaleLowerCase();
  if(behavior.restoreExpansion){if(query&&!searching)searchExpansion=sections.map(group=>[group,group.getExpanded()]);if(!query&&searching)for(const [group,expanded]of searchExpansion)group.setExpanded(expanded);searching=!!query}
  const words=query.split(/\s+/).filter(Boolean);
  refreshPinned();
  sections.forEach(group=>{
   let visible=0;group.entries.forEach(entry=>{const title=entry.meal.name.toLocaleLowerCase();const match=(!pinSelected||!entry.checked)&&(!query||(searchMode&&!searchMode.checked?words.every(word=>title.includes(word)):title.includes(query)));entry.row.style.display=match?'flex':'none';if(match)visible++});
   group.section.style.display=visible?'block':'none';if(query&&visible)group.setExpanded(true);if(!query&&!behavior.restoreExpansion)group.setExpanded(resetOnSelect?false:group.entries.some(entry=>entry.checkbox.checked));
  });
  if(empty)empty.hidden=sections.some(group=>group.section.style.display!=='none');
 };
 search.dispatchEvent(new Event('input'));
}
function chooseExistingMealsForNewGroup(category,existingGroup=false){
 return new Promise(resolve=>{
  const unique=new Map();
  meals.forEach(m=>{if(!m.name||m.cat===category)return;const key=m.linkGroup||'meal-'+m.id;if(!unique.has(key))unique.set(key,m)});
  if(!unique.size){if(existingGroup)showAppMessage('No other meals available.');resolve('cancel');return}
  const overlay=document.createElement('div');overlay.style.cssText='position:fixed;inset:0;background:#0008;z-index:14000;display:flex;align-items:center;justify-content:center;padding:16px';
  const dialog=document.createElement('div');dialog.setAttribute('role','dialog');dialog.setAttribute('aria-modal','true');dialog.style.cssText='background:#fff;color:#222;border-radius:14px;width:100%;max-width:460px;max-height:85vh;display:flex;flex-direction:column;padding:18px;gap:12px';
  dialog.classList.add('add-meals-picker');const title=document.createElement('strong');title.textContent='Add meals to '+category;
  const search=document.createElement('input');search.type='search';search.placeholder='Search meals';search.setAttribute('aria-label','Search meals');search.style.cssText='width:100%;padding:10px;border:1px solid #bbb;border-radius:8px';
  const list=document.createElement('div');list.style.cssText='overflow:auto;min-height:60px;flex:1';
  // S302: a meal is in Unassigned only while it has no group, so an unassigned meal is always moved; Copy or Move is asked only for meals that have a group.
  const modeRow=document.createElement('div'),modeNote=document.createElement('p');modeNote.className='muted recipe-bulk-note';modeNote.style.cssText='margin:0;flex-basis:100%';modeNote.textContent='Unassigned meals are always moved.';
  const syncMode=()=>{const picked=selections.filter(x=>x.checked),grouped=picked.some(x=>x.meal.cat);modeRow.style.display=grouped?'flex':'none';modeNote.hidden=!picked.some(x=>!x.meal.cat)};
  const selections=[...unique.values()].map(m=>({meal:m,checked:false,onChange(value){this.checked=value;const wasHidden=modeRow.style.display==='none';syncMode();if(wasHidden&&modeRow.style.display!=='none')this.row?.scrollIntoView({block:'nearest'})}}));
  buildGroupedMealPicker(list,search,selections,undefined,false,false,false,false,true);
  modeRow.style.cssText='display:flex;flex-wrap:wrap;gap:14px;padding:7px 2px;border-top:1px solid #ddd';
  const modeName='group-meal-mode-'+Date.now();
  for(const [value,label] of [['copy','Copy (keep in original group)'],['move','Move (remove from original group)']]){
   const option=document.createElement('label');option.style.cssText='display:flex;align-items:center;gap:6px;cursor:pointer;font-size:14px';
   const radio=document.createElement('input');radio.type='radio';radio.name=modeName;radio.value=value;radio.checked=value==='copy';option.append(radio,document.createTextNode(label));modeRow.append(option);
  }
  modeRow.append(modeNote);syncMode();
  const actions=document.createElement('div');actions.className='meal-unified-actions';actions.style.cssText='flex-shrink:0;padding-top:12px;border-top:1px solid #ddd;background:#fff;color:#242424';
  const iconButton=(label,paths)=>{const btn=document.createElement('button');btn.type='button';btn.className='iconbtn';btn.title=label;btn.setAttribute('aria-label',label);btn.style.cssText='width:52px;height:48px';btn.innerHTML='<svg viewBox="0 0 24 24" width="25" height="25" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'+paths+'</svg>';return btn};
  const remove=iconButton('Delete new group','<path d="M3 6h18M8 6V4h8v2m3 0-1 15H6L5 6m5 4v7m4-7v7"/>');
  const skip=iconButton('Cancel','<path d="M18 6 6 18M6 6l12 12"/>');
  const add=iconButton('Add selected meals','<path d="M5 12l4 4L19 6"/>');
  const close=result=>{overlay.remove();resolve(result)};
  skip.onclick=()=>close('cancel');
  remove.onclick=()=>close('delete');
  add.onclick=()=>{
   const chosen=selections.filter(x=>x.checked).map(x=>x.meal);
   const mode=modeRow.querySelector('input[name="'+modeName+'"]:checked').value;
   if(chosen.length){
    snapshot();
    chosen.forEach(m=>{
     const group=m.linkGroup?meals.filter(x=>x.linkGroup===m.linkGroup):[m];
     if(group.some(x=>x.cat===category))return;
     if(mode==='move'||!m.cat){
      const oldCat=m.cat;
      m.cat=category;
      if(oldCat&&typeof clearOverridesForCat==='function')clearOverridesForCat(oldCat);
     }else{
      const link=m.linkGroup||'linked-'+m.id+'-'+Date.now();
      group.forEach(x=>x.linkGroup=link);
      const copy={...m,id:id++,cat:category,linkGroup:link,ingredients:Array.isArray(m.ingredients)?[...m.ingredients]:[]};
      meals.push(copy);
     }
    });
    persist();
   }
   close('added');
  };
  actions.append(add,skip);if(!existingGroup)actions.append(remove);dialog.append(title,search,list,modeRow,actions);overlay.append(dialog);document.body.append(overlay);
 });
}
function showRelatedMeals(meal){
 const sameRecipe=x=>String(x.id)===String(meal.id)||(meal.linkGroup&&x.linkGroup===meal.linkGroup);
 const outgoing=new Set((Array.isArray(meal.linkedMealIds)?meal.linkedMealIds:[]).map(String));
 const related=meals.filter(other=>!sameRecipe(other)&&(outgoing.has(String(other.id))||meals.some(source=>sameRecipe(source)&&Array.isArray(source.linkedMealIds)&&source.linkedMealIds.some(id=>String(id)===String(other.id)))||(Array.isArray(other.linkedMealIds)&&other.linkedMealIds.some(id=>meals.some(source=>sameRecipe(source)&&String(source.id)===String(id))))));
 const unique=[...new Map(related.map(other=>[other.linkGroup||String(other.id),other])).values()];
 if(!unique.length)return;
 const shade=document.createElement('div');shade.className='shared-groups-shade';
 const panel=document.createElement('div');panel.className='shared-groups-panel';panel.setAttribute('role','dialog');panel.setAttribute('aria-modal','true');panel.setAttribute('aria-label','Shared meals: '+(meal.name||'this recipe'));
 const heading=document.createElement('h3');heading.textContent='Shared meals: '+(meal.name||'this recipe');panel.append(heading);
 unique.forEach(target=>{const button=document.createElement('button');button.type='button';button.className='shared-groups-choice';button.textContent=(target.name||'Untitled meal')+' — '+target.cat;button.onclick=()=>{shade.remove();openMasterCategories(target.cat);requestAnimationFrame(()=>{const card=[...document.querySelectorAll('.master-category-card')].find(x=>x.dataset.category===target.cat);const row=card&&[...card.querySelectorAll('[data-meal-id]')].find(x=>x.dataset.mealId===String(target.id));if(row)row.scrollIntoView({block:'center',behavior:'smooth'})})};panel.append(button)});
 const close=document.createElement('button');close.type='button';close.className='shared-groups-close';setIconButton(close,'cancel','Close');close.setAttribute('aria-label','Close');close.onclick=()=>shade.remove();panel.append(close);shade.onclick=e=>{if(e.target===shade)shade.remove()};shade.append(panel);document.body.append(shade);close.focus();
}
function showSharedRecipeGroups(meal){
 const copies=meal.linkGroup?meals.filter(x=>x.linkGroup===meal.linkGroup):[meal];
 const categories=[...new Set(copies.map(x=>x.cat).filter(Boolean))];
 const shade=document.createElement('div');shade.className='shared-groups-shade';shade.setAttribute('role','presentation');
 const panel=document.createElement('div');panel.className='shared-groups-panel';panel.setAttribute('role','dialog');panel.setAttribute('aria-modal','true');panel.setAttribute('aria-label','Groups containing '+(meal.name||'this recipe'));
 const title=document.createElement('h3');title.textContent='Groups containing '+(meal.name||'this recipe');panel.append(title);
 categories.forEach(cat=>{const button=document.createElement('button');button.type='button';button.className='shared-groups-choice';button.textContent=cat+(cat===meal.cat?' (current)':'');button.onclick=()=>{shade.remove();openMasterCategories(cat);requestAnimationFrame(()=>{const card=[...document.querySelectorAll('.master-category-card')].find(x=>x.dataset.category===cat);const target=card&&[...card.querySelectorAll('[data-meal-id]')].find(x=>copies.some(m=>m.cat===cat&&String(m.id)===x.dataset.mealId));if(target)target.scrollIntoView({block:'center',behavior:'smooth'})})};panel.append(button)});
 const close=document.createElement('button');close.type='button';close.className='shared-groups-close';setIconButton(close,'cancel','Close');close.setAttribute('aria-label','Close');close.onclick=()=>shade.remove();panel.append(close);
 shade.onclick=e=>{if(e.target===shade)shade.remove()};shade.append(panel);document.body.append(shade);close.focus();
}
function openMasterCategories(focusCategory){
 if(showTop)resetStaleRecipesTab();markRecipesUsed();/* v1068 */
 setMasterCategoriesView(true);showTop=false;groceryTabActive=false,aiTabActive=false;allMealsActive=false;
 if(focusCategory){setRecipesTab('groups');/* v1054: the group itself, not the list of all recipes */initializeMasterCategoryExpansion(focusCategory);
  // Arriving at a group from elsewhere: Regulars open, Off menu closed (other sections keep their own state).
  if(cats.includes(focusCategory)){setMasterRecipeSectionOpen(focusCategory,true,true);setMasterRecipeSectionOpen(focusCategory,false,false)}}
 else initializeMasterCategoryExpansion();
 editId=null;menuCat=null;render();
 if(!focusCategory)requestAnimationFrame(()=>window.scrollTo({top:0,behavior:'instant'}));
 if(focusCategory&&cats.includes(focusCategory)){
  requestAnimationFrame(()=>{
   const card=[...document.querySelectorAll('.master-category-card')].find(el=>el.dataset.category===focusCategory);
   if(card)card.scrollIntoView({behavior:'smooth',block:'start'});
  });
 }
}

function setMasterCategoriesView(value){masterCategoriesView=!!value;try{sessionStorage.setItem('mealRotationMasterCategoriesV1',String(masterCategoriesView))}catch(e){}}
// Individual category pages have been replaced by the Master Categories page.
masterCategoriesView=true;
// Default to all expanded until the first user transition initializes the chosen mode.

const currentViewKey='mealRotationCurrentViewV1';
let isPageReload=false;
try{
  const nav=performance.getEntriesByType('navigation')[0];
  isPageReload=nav?nav.type==='reload':performance.navigation?.type===1;
}catch(e){}
// Batch 5: the first open on a new day starts on Meals; otherwise the app returns to the last page.
// Last page + local day are a UI preference only (never part of meal data or backups).
const lastViewKey='mealRotationLastViewV1';
function appLocalDay(){const d=new Date();return d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0')}
function savedLastView(){try{const v=JSON.parse(localStorage.getItem(lastViewKey)||'null');return v&&typeof v.view==='string'&&typeof v.day==='string'?v:null}catch(e){return null}}
function applyStartView(view){
  showTop=view!=='category';allMealsActive=view==='all';groceryTabActive=view==='grocery',aiTabActive=false;
}
// Start on My Meal Plan when there are no recipes, including after a test reset.
if(meals.length){
  try{
    const saved=savedLastView(),sameDay=saved?.day===appLocalDay();
    const previousView=isPageReload?sessionStorage.getItem(currentViewKey)||saved?.view:saved?.view;
    /* v680 (her request): a fresh launch (app closed, not a page reload) always opens on the Meals tab; a reload keeps the screen */
    if(isPageReload&&sameDay&&['category','top','all','grocery'].includes(previousView))applyStartView(previousView);else applyStartView('top');
  }catch(e){}
}
function rememberCurrentView(){
  const view=!showTop?'category':allMealsActive?'all':groceryTabActive?'grocery':'top';
  try{sessionStorage.setItem(currentViewKey,view)}catch(e){}
  const next=JSON.stringify({view,day:appLocalDay()});try{if(localStorage.getItem(lastViewKey)!==next)localStorage.setItem(lastViewKey,next)}catch(e){}
}
// Resuming from the background on a new day also starts on Meals, unless something is open.
document.addEventListener('visibilitychange',()=>{
  if(document.hidden||!meals.length)return;const saved=savedLastView();
  if(!saved||saved.day===appLocalDay())return;
  const busy=editId!==null||recipeViewer||document.querySelector('[role=dialog]:not([hidden]),dialog[open]');
  if(busy){try{localStorage.setItem(lastViewKey,JSON.stringify({...saved,day:appLocalDay()}))}catch(e){}return}
  const onMeals=showTop&&!allMealsActive&&!groceryTabActive;applyStartView('top');
  if(onMeals)rememberCurrentView();else{render();window.scrollTo(0,0)}
});
// Rendered-page identity is also used to close Settings on navigation.
let lastRenderedPageKey=null;
const $=x=>document.getElementById(x);let backupRestoreReloadPending=false;window.addEventListener('mealRotationBeforeStorageReset',()=>{backupRestoreReloadPending=true});function persist(){if(typeof clearAllocationMemo==='function')clearAllocationMemo();if(backupRestoreReloadPending||mealPersistence.paused)return;if(typeof scheduleMealTodoHandoff==='function')scheduleMealTodoHandoff();/* v841 (O29) */normalizeAiRecipeMarkers();if(typeof spiceMixRelink==='function')spiceMixRelink();/* v945 */saveUpNextOrder();if(hasDependentSideSlots()&&!coordinatingDependentSides&&!restoringRotationCalendars){const before=captureGroceryCheckStates();if(coordinateDependentSides())reconcileRotatedGroceryChecks(before,[]);saveActiveMealPlan()}reconcileRotationCalendars();reconcileAllCookingData();try{localStorage.setItem('mealRotationDataV1',JSON.stringify({cats,active,meals:meals.filter(meal=>!meal._scheduledEditorDraft)}))}catch(e){}if(typeof scheduleIngredientMasterSync==='function')scheduleIngredientMasterSync()/* v668 */}window.addEventListener('pagehide',persist);document.addEventListener('visibilitychange',()=>{if(document.visibilityState==='hidden')persist()});const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));function captureState(){return JSON.stringify({upNextOrder:normalizedUpNextOrder(),groupIdentities:localStorage.getItem(GROUP_IDENTITIES_KEY),groceryTextUndo:localStorage.getItem('mealRotationGroceryTextOverridesV1'),groceryRemovedUndo:localStorage.getItem('mealRotationGroceryRemovedV1'),groupRotation:localStorage.getItem(GROUP_ROTATION_KEY),sideGroups:localStorage.getItem(SIDE_GROUPS_KEY),groupGroceryExtras:localStorage.getItem('mealRotationGroupGroceryExtrasV1'),deletedRecipes:localStorage.getItem('mealRotationDeletedRecipesV1'),recipeDislikes:localStorage.getItem('mealRotationRecipeDislikesV1'),kitchenNotes:localStorage.getItem('mealRotationKitchenNotesV1'),lastRotationBefore:localStorage.getItem('mealRotationLastRotationBeforeV1'),cats,active,meals:meals.filter(meal=>!meal._scheduledEditorDraft&&!(typeof newRecipeDraftId!=='undefined'&&newRecipeDraftId!==null&&meal.id===newRecipeDraftId))/* v840 (S204): a new recipe still being written is not part of an Undo step, so Undo after its Save removes it */,masterGroupOrder,groceryOccurrenceChecks,checkedIngredients:[...checkedIngredients],weekdayCategories,weekdayMealOverrides,weekdayRecipeFilters,pinnedCats,expandedCats,startWeekday,topCounts,categoryColors,weekdayColors,autoPinTopCategories,applyPinsToAllTabs,masterOpenMode,masterPinsOverride,mealPlans,activePlanId,showMealPlanTabs})}
function snapshot(state=captureState()){if(typeof clearAllocationMemo==='function')clearAllocationMemo();dismissOnboardingHint();if(history[history.length-1]!==state){history.push(state);if(history.length>100)history.shift()}redoHistory=[];groceryUndo=null;syncUndoLook()}
// v926: Undo and Redo look muted while there is nothing to undo or redo (UI rule 14, as in Task Planner). Looks only: they stay clickable for code that presses them.
function syncUndoLook(){for(const [id,steps]of [['undo',history],['redo',redoHistory]])for(const b of document.querySelectorAll('#'+id+',#topQuickBar [data-quick='+id+']')){b.classList.toggle('nothing-to-do',!steps.length);b.setAttribute('aria-disabled',String(!steps.length))}}
// Change Meal snapshots describe scheduling, never a replacement recipe library.
function captureScheduleUndoChecks(){return Object.fromEntries([...captureGroceryCheckStates()].map(([id,item])=>[id,item.checked]))}
function captureHistoryCounterpart(target){
 const current=JSON.parse(captureState());
 if(Object.hasOwn(target,'plannedMealsUndo'))current.plannedMealsUndo=localStorage.getItem(PLANNED_MEALS_KEY);/* O37: Redo brings planned meals back too */
 if(target.scaleUndo)current.scaleUndo=JSON.parse(JSON.stringify(occurrenceScales));
 if(Object.hasOwn(target,'ingredientMasterUndo'))current.ingredientMasterUndo=localStorage.getItem('mealRotationIngredientMasterV1');/* v668 */
 if(target.manualGroceriesUndo)current.manualGroceriesUndo=manualGroceryItems();if(Object.hasOwn(target,'regularGroceriesUndo'))current.regularGroceriesUndo=localStorage.getItem(REGULAR_GROCERIES_KEY);/* S457 */if(target.restockTicksUndo)current.restockTicksUndo=restockTicks();/* S254 */
 if(target.tripFoodAddsUndo)current.tripFoodAddsUndo=tripFoodAdds();/* S244 */if(target.eventNoticesUndo)current.eventNoticesUndo=eventNoticeAnswers();if(target.cookShopUndo)current.cookShopUndo=cookTasks().shop;/* O62 */
 if(target.autoMoveUndo!==undefined)current.autoMoveUndo=autoMoveUndoState();
 if(target.startWeekUndo){current.startWeekUndo=true;current.skippedCookingState=JSON.parse(JSON.stringify({keys:target.skippedCookingState.keys,sessions:cookingSessions.occurrences,scales:occurrenceScales.occurrences}))}
 if(target.recipePhotoUndo)current.recipePhotoUndo={refs:recipePhotoReferences(Object.keys(target.recipePhotoUndo.refs))};
 if(target.scheduleChangeUndo){current.scheduleChangeUndo={...target.scheduleChangeUndo,checks:captureScheduleUndoChecks()};if(target.skippedCookingState)current.skippedCookingState=JSON.parse(JSON.stringify({keys:target.skippedCookingState.keys,sessions:cookingSessions.occurrences,scales:occurrenceScales.occurrences}))}
 if(target.groupUndoIngredientSelections){const selected=JSON.parse(localStorage.getItem('mealRotationSelectedIngredientsV1')||'{}');current.groupUndoIngredientSelections=Object.fromEntries(Object.keys(target.groupUndoIngredientSelections).map(key=>[key,Object.hasOwn(selected,key)?selected[key]:null]));current.skippedCookingState=JSON.parse(JSON.stringify({keys:target.skippedCookingState?.keys||[],sessions:cookingSessions.occurrences,scales:occurrenceScales.occurrences}))}
 if(target.groupUndoGrocery){current.groupUndoGrocery=groupGrocerySnapshot(target.groupUndoGrocery,captureGroceryCheckStates());if(target.skippedCookingState)current.skippedCookingState=JSON.parse(JSON.stringify({keys:target.skippedCookingState.keys,sessions:cookingSessions.occurrences,scales:occurrenceScales.occurrences}))}
 if(target.skippedCookingState&&!current.skippedCookingState)current.skippedCookingState=JSON.parse(JSON.stringify({keys:target.skippedCookingState.keys,sessions:cookingSessions.occurrences,scales:occurrenceScales.occurrences}));/* S314: Redo of a swap brings the size back too */
 return JSON.stringify(current);
}
// Group history owns only grocery occurrences changed by that group operation.
function groupGrocerySnapshot(meta,states){
 const occurrences=new Set(meta.occurrences),ids=new Set(meta.sourceIds),owned=id=>ids.has(id)||occurrences.has(JSON.parse(id)[0]);
 const entries=[...states].filter(([id])=>owned(id));
 return {...meta,sourceIds:[...new Set([...ids,...entries.map(([id])=>id),...Object.keys(groceryOccurrenceChecks.checks).filter(owned)])],checks:Object.fromEntries(entries.map(([id,item])=>[id,item.checked])),sources:Object.fromEntries(entries.map(([id,item])=>[id,item.source]))};
}
function captureGroupGroceryUndo(prior,saved){
 const next=captureGroceryCheckStates(),occurrences=new Set(),oldChecks=saved.groceryOccurrenceChecks.checks;
 for(const id of new Set([...prior.keys(),...next.keys()])){const old=prior.get(id),now=next.get(id);if(!old||!now||old.checked!==now.checked||JSON.stringify(old.source)!==JSON.stringify(now.source))occurrences.add((old||now).source.occurrence)}
 // Include changed inactive ledger entries without claiming unchanged legacy
 // materialization on an unrelated active occurrence.
 for(const id of new Set([...Object.keys(oldChecks),...Object.keys(groceryOccurrenceChecks.checks)]))if(!prior.has(id)&&!next.has(id)&&oldChecks[id]!==groceryOccurrenceChecks.checks[id])occurrences.add(JSON.parse(id)[0]);
 const ids=[...new Set([...prior.keys(),...next.keys(),...Object.keys(oldChecks),...Object.keys(groceryOccurrenceChecks.checks)])].filter(id=>occurrences.has(JSON.parse(id)[0]));
 const legacyKeys=new Set();for(const states of [prior,next])for(const [id,item]of states)if(occurrences.has(item.source.occurrence))for(const key of [item.source.baseKey,...item.source.checkKeys])legacyKeys.add(key);
 const oldLegacy=new Set(saved.checkedIngredients);for(const key of new Set([...oldLegacy,...checkedIngredients]))if(oldLegacy.has(key)!==checkedIngredients.has(key))legacyKeys.add(key);
 return groupGrocerySnapshot({occurrences:[...occurrences],sourceIds:ids,legacyKeys:[...legacyKeys]},prior);
}
function restoreGroupGroceryUndo(saved){
 const meta=saved.groupUndoGrocery,states=captureGroceryCheckStates(),occurrences=new Set(meta.occurrences),ids=new Set(meta.sourceIds),owned=id=>ids.has(id)||occurrences.has(JSON.parse(id)[0]),legacy=new Set(checkedIngredients),oldLegacy=new Set(saved.checkedIngredients),shared=new Set();
 for(const [id,item]of states)if(!owned(id))for(const key of [item.source.baseKey,...item.source.checkKeys])shared.add(key);
 for(const key of meta.legacyKeys)if(!shared.has(key)){if(oldLegacy.has(key))legacy.add(key);else legacy.delete(key)}
 const ledger={...groceryOccurrenceChecks,checks:{...groceryOccurrenceChecks.checks},quantities:{...groceryOccurrenceChecks.quantities}},empty={checks:{}};
 for(const [id,item]of states)if(!owned(id)&&typeof ledger.checks[id]!=='boolean'&&grocerySourceChecked(item.source,empty,legacy)!==item.checked)ledger.checks[id]=item.checked;
 for(const id of new Set([...ids,...Object.keys(ledger.checks).filter(owned)])){
  if(Object.hasOwn(saved.groceryOccurrenceChecks.checks,id))ledger.checks[id]=saved.groceryOccurrenceChecks.checks[id];
  else if(Object.hasOwn(meta.checks,id)&&grocerySourceChecked(meta.sources[id],empty,legacy)!==meta.checks[id])ledger.checks[id]=meta.checks[id];
  else delete ledger.checks[id];
  const amount=saved.groceryOccurrenceChecks.quantities?.[id];if(amount)ledger.quantities[id]={...amount};else delete ledger.quantities[id];
 }
 return {...saved,checkedIngredients:[...legacy],groceryOccurrenceChecks:ledger};
}
function restoreScheduleUndoState(saved){
 const current=JSON.parse(captureState()),meta=saved.scheduleChangeUndo;
 const fields=['weekdayCategories','weekdayMealOverrides','weekdayRecipeFilters','cycleSlotChoices','cycleRetainedSlots','weekSchedule','rotationCalendar','simpleSideOccurrences','favoriteRotationScores','dependentSideState','occasionalMeals','servingSidesV1','sideRuleStateV1','pendingNextWeekV1','alternatingGroupsV1','pinnedMealsV1','pinnedSwapsV1','leftoverDaysV1','leftoverPicksV1','leftoverExtrasV1','leftoverCarryV1','ownMealsV1','occasionalSwapsV1',...(meta.restoreMakeAhead?['makeAheadPending','makeAheadChecks']:[])];
 current.mealPlans=current.mealPlans.map(plan=>{const old=saved.mealPlans.find(p=>p.id===plan.id);if(!old)return plan;for(const key of fields){if(Object.hasOwn(old,key))plan[key]=JSON.parse(JSON.stringify(old[key]));else delete plan[key]}return plan});
 for(const key of ['weekdayCategories','weekdayMealOverrides','weekdayRecipeFilters','activePlanId','lastRotationBefore'])current[key]=saved[key];
 if(meta.restoreOrder){const records=new Map(meals.map(m=>[String(m.id),m]));current.meals=saved.meals.map(m=>records.get(String(m.id))).filter(Boolean).concat(meals.filter(m=>!saved.meals.some(old=>String(old.id)===String(m.id))))}
 // Keep later shopping progress on retained occurrences; recover only sources
 // that entered/left the schedule during this particular change.
 current.groceryOccurrenceChecks={version:1,checks:{...groceryOccurrenceChecks.checks},quantities:{...groceryOccurrenceChecks.quantities}};
 for(const id of meta.sourceIds){if(Object.hasOwn(meta.checks,id))current.groceryOccurrenceChecks.checks[id]=meta.checks[id];else delete current.groceryOccurrenceChecks.checks[id];const amount=saved.groceryOccurrenceChecks?.quantities?.[id];if(amount)current.groceryOccurrenceChecks.quantities[id]={...amount};else delete current.groceryOccurrenceChecks.quantities[id]}
 if(saved.skippedCookingState)current.skippedCookingState=saved.skippedCookingState;
 return current;
}
function finishScheduleChangeUndo(before){
 if(!before.scheduleChangeUndo)return;
 const after=captureScheduleUndoChecks(),prior=before.scheduleChangeUndo.checks;
 before.scheduleChangeUndo.sourceIds=[...new Set([...before.scheduleChangeUndo.sourceIds,...Object.keys(prior).filter(id=>!Object.hasOwn(after,id)),...Object.keys(after).filter(id=>!Object.hasOwn(prior,id))])];
 if(before.skippedCookingState){const saved=before.skippedCookingState;for(const [old,now]of [[saved.sessions,cookingSessions.occurrences],[saved.scales,occurrenceScales.occurrences]])for(const key of Object.keys(old))if(!now[key])saved.keys.push(key);saved.keys=[...new Set(saved.keys)]}
 history[history.length-1]=JSON.stringify(before);
}


function showRecipePhotoRestoreNotice(){let notice='';try{const key=recipePhotoStorage.test?'mealRotationTestPhotoNotice':'mealRotationPhotoNotice';notice=sessionStorage.getItem(key)||'';sessionStorage.removeItem(key)}catch(e){}if(notice)setTimeout(()=>showAppMessage(notice),0)}

function time(v){v=Number(v);if(!Number.isFinite(v)||v<0)return '—';if(v<60)return v+'m';let h=Math.floor(v/60),m=v%60;return h+'h'+(m?' '+m+'m':'')}
// Times remain stored in minutes, so existing recipes and backups stay compatible.
// For NEW bare-number entries: 0–9, 12 and 24 mean hours; other two- and
// three-digit values mean minutes. Explicit units always override this shortcut.
function inferBareTimeMinutes(text){
  if(!/^\d+$/.test(text))return NaN;
  const amount=Number(text);
  return (text.length===1||amount===12||amount===24)?amount*60:amount;
}
function parseDurationInput(raw){
  const value=String(raw??'').trim().toLowerCase();
  if(!value)return null;
  if(/^\d+$/.test(value))return inferBareTimeMinutes(value);
  // A bare decimal is a fractional number of HOURS (1.5 = 90 minutes),
  // not a range separator. Only a dash or "to" denotes a range.
  if(/^\d+\.\d+$/.test(value))return Math.round(Number(value)*60);
  const colon=value.match(/^(\d+):(\d{1,2})$/);
  if(colon&&Number(colon[2])<60)return Number(colon[1])*60+Number(colon[2]);
  const pattern=/(\d+(?:\.\d+)?)\s*(hours?|hrs?|h|minutes?|mins?|m)\b/g;
  let total=0,last=0,matched=false,unitType=new Set(),hit;
  while((hit=pattern.exec(value))!==null){
    if(value.slice(last,hit.index).trim())return NaN;
    const u=hit[2],kind=/^h/.test(u)?'hour':'minute';
    if(unitType.has(kind))return NaN;
    unitType.add(kind);total+=Number(hit[1])*(kind==='hour'?60:1);
    matched=true;last=pattern.lastIndex;
  }
  if(!matched||value.slice(last).trim()||!Number.isFinite(total))return NaN;
  return Math.round(total);
}
// Values already saved in the recipe are minutes, not fresh text entries.
// Do not run new bare-number shortcuts on those existing saved minute values.
function prettyTimeInput(raw){
  if(raw===null||raw===undefined||String(raw).trim()==='')return '';
  const text=String(raw).trim();
  const value=/^\d+(?:\.\d+)?$/.test(text)?Number(text):parseDurationInput(text);
  return Number.isFinite(value)?time(value):text;
}
// A marinade duration can be a single time or a dash/"to" range.
// A dot is always a decimal fraction of hours (1.5 = 90 min), never a range.
// Explicit units continue to take priority (1.5 min = 1.5 minutes).
function normalizeMarinadeDurationWords(raw){
 const numbers={a:1,an:1,one:1,two:2,three:3,four:4,five:5,six:6,seven:7,eight:8,nine:9,ten:10,eleven:11,twelve:12,half:.5,'half a':.5,'half an':.5};
 return String(raw??'').replace(/\b(half(?: an?)?|an?|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve)\s+(?=(?:days?|hours?|hrs?|minutes?|mins?)\b)/gi,word=>String(numbers[word.trim().toLowerCase()])+' ');
}
function parseMarinateInput(raw){
  const text=normalizeMarinadeDurationWords(raw).trim();if(!text)return null;
  if(/^overnight$/i.test(text))return {low:1440,high:null,overnight:true};
  const days=text.match(/^(\d+(?:\.\d+)?)(?:\s*[-–—]\s*(\d+(?:\.\d+)?))?\s*days?$/i);if(days){const low=Number(days[1])*1440,high=days[2]===undefined?null:Number(days[2])*1440;return high!==null&&high<low?NaN:{low,high}}
  const parts=text.split(/\s*(?:[-–—]|\bto\b)\s*/i);
  if(parts.length>2||parts.some(x=>!x.trim()))return NaN;
  let [first,second]=parts;
  const bare=/^\d+$/;
  if(second!==undefined){
    // A bare one-digit start followed by a bare two-digit end denotes
    // hours at BOTH ends, e.g. 2-20 means 2–20 hours.
    if(bare.test(first.trim())&&bare.test(second.trim())&&
       first.trim().length===1&&second.trim().length===2){
      first+=' hrs';second+=' hrs';
    }else if(bare.test(first.trim())){
      // Keep supporting 2-5 hours and 30-60 minutes when just the
      // second endpoint specifies the unit.
      const unit=second.trim().match(/^\d+(?:\.\d+)?\s*(hours?|hrs?|h|minutes?|mins?|m)\s*$/i);
      if(unit)first+=' '+unit[1];
    }
  }
  const low=parseDurationInput(first);
  if(low===null||!Number.isFinite(low))return NaN;
  if(second===undefined)return {low,high:null};
  const high=parseDurationInput(second);
  if(high===null||!Number.isFinite(high)||high<low)return NaN;
  return {low,high};
}
function displayMarinateTime(raw){
  const parsed=parseMarinateInput(raw);
  if(!parsed||typeof parsed!=='object')return '';
  return parsed.overnight?'Overnight':parsed.high===null?time(parsed.low):time(parsed.low)+'–'+time(parsed.high);
}
function mealTimeDescription(meal,omitEmpty=false){
  const parts=[];
  const visibility=timeDisplayPrefs[showTop?(allMealsActive?'all':'top'):'category'];
  if(visibility.cooking){
    let prep=meal.prep===''||meal.prep==null?'—':time(meal.prep);
    let total=meal.total!==undefined&&meal.total!==''?time(meal.total):((meal.prep===''&&meal.cook==='')?'—':time((Number(meal.prep)||0)+(Number(meal.cook)||0)));
    if(omitEmpty){
      const recorded=value=>['string','number'].includes(typeof value)&&String(value).trim()!==''&&time(value)!=='—';
      if(!recorded(meal.prep))prep='—';
      if(!recorded(meal.total)){const known=[meal.prep,meal.cook].filter(recorded);total=known.length?time(known.reduce((sum,value)=>sum+Number(value),0)):'—'}
    }
    if(!omitEmpty||prep!=='—')parts.push(prep+' prep');
    if(!omitEmpty||total!=='—')parts.push(total+' total');
  }
  if(visibility.marinate&&String(meal.marinate??'').trim()){
    const value=displayMarinateTime(meal.marinate);
    if(value)parts.push(value+' marinate');
  }
  return parts.join(' · ');
}
function setTimeSegments(el,summary){el.replaceChildren();summary.split(' · ').forEach((part,i)=>{if(i){const separator=document.createElement('span');separator.textContent=' · ';separator.className='time-separator';el.append(separator)}const segment=document.createElement('span');segment.className='time-segment';segment.textContent=part;el.append(segment)})}
function appendMealTimes(body,meal,omitEmpty=false){
  const summary=mealTimeDescription(meal,omitEmpty);
  if(!summary)return;
  const el=document.createElement('div');el.className='times';setTimeSegments(el,summary);body.append(el);
}let topPanel=null;let renderTopSettingsPanel=null;let topIngredientExpanded=new Set();let topIngredientManualHiddenOverride=new Set();
function openHelpModal(){
 const plans=appPlansMeals();/* O38: the words fit how the weeks are planned */
 const page=!showTop?'groups':groceryTabActive?'grocery':aiTabActive?'ai':'top',top=showTop;
 const overlay=document.createElement('div');overlay.setAttribute('role','dialog');overlay.setAttribute('aria-modal','true');overlay.style.cssText='position:fixed;inset:0;background:#0008;z-index:10020;display:flex;align-items:center;justify-content:center;padding:16px';
 const box=document.createElement('div');box.style.cssText='background:var(--panel,#fff);color:var(--text,#222);border-radius:14px;width:100%;max-width:520px;max-height:82vh;display:flex;flex-direction:column;box-shadow:0 8px 30px #0004;overflow:hidden';
 const header=document.createElement('div');header.style.cssText='padding:18px 20px 10px;flex:0 0 auto;border-bottom:1px solid var(--border,#ddd);display:flex;align-items:center;justify-content:space-between;gap:12px;background:var(--panel,#fff)';
 const title=document.createElement('h2');title.textContent=({top:'Meals help',groups:'Recipes help',grocery:'Groceries help',ai:'Ask AI help'})[page];title.style.cssText='margin:0';
 const close=document.createElement('button');close.type='button';setIconButton(close,'cancel','Close');close.style.flex='0 0 44px';close.onclick=()=>overlay.remove();header.append(title,close);
 const content=document.createElement('div');content.style.cssText='padding:10px 20px 20px;overflow-y:auto;overscroll-behavior:contain';
 const intro=document.createElement('p');intro.textContent=page==='grocery'?'The Shopping List has what your planned meals need, plus anything you add.':page==='ai'?'Ask AI writes a request for the AI app you use. You paste the answer back here.':top?'This page shows your meals for the week.':'This page has all your recipes, sorted into groups.'+(plans?' Each day takes its next meal from the top of its group.':' Pin the ones you cook most, and they come first when you choose a meal.');content.append(intro);
 if(page==='groups'&&plans){/* v980 (her ask): how the order works (placeRotatedOut), and sorting by hand */const order=document.createElement('p');order.textContent='When you start a new week, the meals you cooked move to the bottom, so the ones you haven’t cooked for longest come up first. To change the order yourself, hold a meal and drag it up or down.';content.append(order)}
 /* v976 (S278): each button is drawn as it looks in the app, with its name and what it does; rows taken from the page or the bottom bar show only while their button does (v978: the other pages too) */
 const art=svg=>{const t=document.createElement('template');t.innerHTML=svg.startsWith('<svg')?svg:'<svg viewBox="0 0 24 24" aria-hidden="true">'+svg+'</svg>';return t.content.firstChild},aiOn=typeof aiFeaturesOn!=='function'||aiFeaturesOn(),heart=document.createElement('span');setRecipeToolbarIcon(heart,'heart','');
 const navText={top:['Meals','What you’re having each day, this week and next.'],all:['Menu','The next seven days of meals and prep.'],groups:['Recipes','All your recipes, sorted into groups.'],grocery:['Groceries','Your shopping list.'],ai:['Ask AI','Recipe ideas and help from your AI.']};
 const bold=words=>{const b=document.createElement('b');b.textContent=words;return b};/* v979: section names stand out in the words */
 const live=(selector,name,text)=>{const svg=document.querySelector(selector)?.querySelector('svg')?.cloneNode(true);if(svg)svg.setAttribute('viewBox','0 0 24 24');return svg?[[svg,name,text]]:[]};
 const mealRows=groups=>[
   [art(appIconSvg.rename),'Edit recipe','Permanently change the recipe.'],
   [art(appIconSvg.grocery),'Groceries',groups?'Choose what to buy for the meal.':'Choose what to buy for the meal this week.'],
   groups?plans?[art('<path d="M9 5v14M15 5v14"/>'),'Pause','Keep the recipe, but stop planning it. Tap Resume to bring it back.']:[art(appIconSvg.pin),'Pin','Keep it at the top of its group.']:[art(appIconSvg['skip-meal']),'Empty day','Take the meal off that day.'],
   [art(appIconSvg.scale),'Scale','Make more or less.'],
   groups?[art(appIconSvg.calendar),'Schedule','Put the meal on the day you choose.']:[art(appIconSvg.shuffle),'Change meal','Pick another meal, get an idea, or swap days.'],
   [art(needsTweakingIconSvg()),'Adjust','Mark it to tweak next time.'],
   ...(aiOn?[[art(appIconSvg.sparkle),'Ask AI','Get help with the recipe.']]:[]),
   ...(plans?[[heart.firstElementChild,'Favorite','Have it come around more often.']]:[]),
   [art(appIconSvg.add),'Sides','Add a side to the meal, just this week or every time.']];
 const tapMeal=['Tap a meal’s name to open its recipe. Tap the down arrow ',art(appIconSvg.down),' to see these options:'],bottomBar=['The bottom bar','',[...document.querySelectorAll('#mealBottomNav [data-destination]')].map(b=>[b.querySelector('svg').cloneNode(true),...navText[b.dataset.destination]])];
 const jobText={idea:['New recipe idea','Get ideas for new recipes.'],fridge:['What’s in my fridge','Say what you have, and get recipes that use it.'],write:['Get a recipe','Say what you’d like. AI can write it, or find real ones on websites.'],convert:['Change a recipe','Make it less spicy, dairy-free or quicker.'],scale:['Scale a recipe','Rewrite it at a new size.'],like:['Would I like it?','Check a recipe against your family’s tastes.'],ask:['Ask a question','Ask anything about a recipe.'],out:['Out of an ingredient','Get a swap for what’s missing.'],feedback:['Give feedback','Say how a meal went.'],regroup:['Group ideas','Get simpler ways to group your recipes.']};
 const items=page==='grocery'?[
  ['At the top','',[
   ...live('[aria-label="More grocery options"]','More','Sort items by meal or by store section, tick everything, or merge similar items.')]],
  ['Search','Type an item, or a section like Produce, to find it. Tap the X to see the whole list again.'],
  ['Filter meals',['Tap ',art(appIconSvg.more),' and Filter meals to pick which meals to shop for. A line above the list tells you when some are left out. Tap Clear there to bring them all back.']],
  ['Hide checked','This switch appears beside the title once you tick something. Turn it on to hide what you’ve ticked.'],
  ['Add an item',['Tap the floating ',art(appIconSvg.add),' at the bottom right to add something no meal needs. Put a comma between items to add several at once. Turn on Repeat weekly to add it every week.']],
  ['Tap the week',['Tap the down arrow ',art(appIconSvg.down),' beside the week to shop for this week, next week or both.']],
  ['Tap an item',['Tap an item to see which meal needs it. Then tap the pencil ',art(appIconSvg.rename),' to edit it, or just hold the item. When items are sorted by meal, tapping an item edits it. The trash can ',art(appIconSvg.delete),' there takes it off this week’s list only.']],
  ['Merged items',['When items are in store sections, similar ones share a row, like lime juice and lime wedges. Tap the row to see each one, or to unmerge them. To merge others, hold one, drag it onto the other and pause until it lights up, or tap ',art(appIconSvg.more),' and Merge items. The app remembers both.']],
  ['Tap a section name','Tap a name like Produce to close that section, and again to open it.'],
  ['Your store’s sections',['When items are in store sections, hold an item or a section name and drag it. The app remembers the order. Tap ',art(appIconSvg.more),' and Store sections to add, rename or delete one.']],
  ['More than one store',['In Settings, open Groceries, turn on Display store tabs, and tick the stores you shop at. Your list then has a tab for each store, and each tab has its own sections. To move one item, hold it and pick its store. To move several, tick them on the All tab. The app remembers them for next time.']],
  ['Print the list',['Tap ',art(appIconSvg.more),' and Print to print it or save it as a PDF. Pick the stores, and whether to print amounts and what each item is for. Turn on Meals there to print those too.']],
  ['Master grocery list','In Settings, open Groceries to find it. Choose once which ingredients you buy and which you always have at home.'],
  ['Store links','Turn them on in Settings, under Groceries, to look up each item at your store.']
 ]:page==='ai'?[
  ['Choose your AI','In Settings, under Ask AI, pick the AI app you use.'],
  ['What you can ask','',[...document.querySelectorAll('.ai-job-card-head .ai-job-icon')].filter(e=>jobText[e.dataset.job]).map(e=>[e.querySelector('svg').cloneNode(true),...jobText[e.dataset.job]])],
  ['Send a request','Tap one of these, fill it in and send it. The request is copied too, in case you need to paste it into your AI.'],
  ['Paste an answer','Copy your AI’s whole answer, come back here and tap Paste an answer. You see it before anything is saved.'],
  ['Family tastes','Write down what your family likes and can’t eat. It goes along with your requests.']
 ]:top?[
  ['More than one meal','Tap the title, like This Week’s Dinners, to see another meal’s week or to add one, like Breakfast or Desserts. The pencil beside a meal renames, moves or deletes it.'],
  ['Tap a meal',tapMeal,mealRows(false)],
  ['Edit with a hold','Hold a meal or a side, then let go, to edit it.'],
  ['Other meals',['For things that have no day, like juice or bread, tap the ',art(appIconSvg.add),' beside Other meals. If you pick several, or a whole group, they take turns, one each week. Pinned ones stay every week. Add on Next week for what starts then.']],
  ...(plans?[['Tap a day','Tap a day’s name, like MON, to choose which groups its meals come from.'],
  ['Tap a group name','The small name above a meal is its group. Tap it to open that group.']]:[['Tap an empty day','Choose a meal for it, or type one, like Dinner out. For an idea, tap the day’s down arrow, then Suggest meal.'],
  ['Pick several days',['Tap the calendar ',art(appIconSvg.calendar),' at the top to fill in several days at once.']],
  ['Let the app plan','In Settings, under Weekly schedule, turn on Plan my meals for me.']]),
  ['Print the week',['Tap the printer ',art(appIconSvg.print),' at the top to print this week, next week or both for a paper planner, or to save it as a PDF. Pick a list, a grid or a half page, and whether to add the shopping list.']],
  ...(mealsEvents().length?[['Trips and company','While a trip, a visit or another event is planned, it has its own tab beside Next week. Tap its dates there to change or delete it.']]:[]),
  ['Saved menus',['For events that come back, like camping or company. After a trip or visit, the app asks whether to save its meals as a menu. Next time, tap the calendar ',art(appIconSvg.calendar),' at the top and choose the days, then tap Use a saved menu. You can also tap a menu in the list there. The pencil changes the menu itself.']],
  ['Start next week',plans?'Untick any meal you didn’t cook, and it stays for next week.':'Check the meals you cooked. The rest move to next week, and the other days start empty.'],
  ['Add a recipe',['Open Recipes, then tap the ',art(appIconSvg.add),' at the bottom of the page.']],
  bottomBar,
  ['Settings','Change how the app looks and works, and save or restore a backup.'+(aiOn?'':' Turn on Show Ask AI there to get recipe ideas and help from an AI of your choice.'),null,document.querySelector('#settings svg')?.cloneNode(true)]
 ]:[
  ['At the top','',[
   ...live('.master-sort-recipes','Sort','Put the list in another order, like shortest first.'),
   ...live('.master-filter-groups','Filter',plans?'Show only some of your recipes, like favorites or quick ones.':'Show only some of your recipes, like quick ones or ones you’ve never cooked.'),
   ...live('.master-edit-groups','Edit groups','Add, rename, move or delete a group.'),
   ...live('.master-layout-toggle','More',recipesTab()==='notes'?'Bring back deleted ready-made notes.':recipesTab()==='all'?'Tidy up recipes, and find spice mixes and freezer meals.':'Reorder your groups, tidy up recipes or regroup your meals.')]],
  ['Tabs',[bold('Groups'),' has your recipes in their meal groups. ',bold('All recipes'),' has every recipe in one list that you can sort and filter. ',bold('Kitchen notes'),' has lists you look up while cooking.']],
  ['Tap a group',plans?['Tap a group’s name to see its meals. The app plans the ones under ',bold('In rotation'),'. The ones under ',bold('Paused'),' are saved, but not planned.']:'Tap a group’s name to see its meals. Pinned meals come first.'],
  ['Edit with a hold','Hold a meal, a group’s name or a note, then let go, to edit it.'],
  ['Move a group','Hold a group’s name, then drag it to the other heading. Or tap the group, then its pencil.'],
  ['Add a recipe',['Tap the ',art(appIconSvg.add),' at the bottom of the page to add one from a website, a photo, text or a file, or to type it in. The ',art(appIconSvg.add),' inside an open group adds one to that group.']],
  ['Tap a meal',tapMeal,mealRows(true)],
  ['Kitchen notes','Lists you look up while cooking, like temperatures and substitutions, are on the Kitchen notes tab. Tap a note to read or change it. Hold it to edit it, or hold and drag to move it. The + at the bottom of the page adds one. In a recipe, the notebook at the top opens them.'],
  ['Print or share a recipe',['Open the recipe, then tap ',art(appIconSvg.more),' beside its name. It prints at the size it is scaled to.']],
  ['Select several meals','Tick the boxes beside the meals to move or delete them together.'],
  ['Shared meals','A meal can be in more than one group. If you edit it in one, it may change in the others too.'],
  ['Last cooked','The last day you cooked the meal. Tap it to change the date.'],
  bottomBar
 ];
 items.forEach(([gesture,desc,rows,icon])=>{const h=document.createElement('strong');h.className='help-heading';h.textContent=gesture;if(icon)h.prepend(icon);content.append(h);
  if(desc){const d=document.createElement('div');d.className='help-text';d.append(...[].concat(desc));content.append(d)}
  for(const [svg,name,text]of rows||[]){const row=document.createElement('div'),words=document.createElement('div'),b=document.createElement('b');row.className='help-icon-row';b.textContent=name;words.className='help-text';words.append(b,text);row.append(svg,words);content.append(row)}});
 const tours=document.createElement('div'),toursTitle=document.createElement('div');tours.className='help-tours';toursTitle.className='tip-section-name';toursTitle.textContent='Tutorials';tours.append(toursTitle);/* v965 (O35) */
 const own={groups:'picked',grocery:'groceries',ai:'ai'}[page];for(const [key,name]of [...TOURS].sort((a,b)=>(b[0]===own)-(a[0]===own))){const b=document.createElement('button');b.type='button';b.className='help-tour-row';b.innerHTML='<span></span><svg viewBox="0 0 24 24" aria-hidden="true">'+appIconSvg.right+'</svg>';b.firstChild.textContent=key==='picked'&&!plans?'Choosing your meals':name;b.onclick=()=>{overlay.remove();startMealTour(key)};tours.append(b)}content.prepend(tours);{const shut=()=>overlay.remove(),video=pageVideoHelpRow(shut),tips=pageTipsHelpRow(shut);if(video)content.prepend(video);if(tips)content.prepend(tips)}
 box.append(header,content);overlay.append(box);overlay.addEventListener('click',e=>{if(e.target===overlay)overlay.remove()});document.body.append(overlay)
 }function appDialog(message,initial,kind='confirm',options=[],description='',toggle=null){return new Promise(resolve=>{const shade=document.createElement('div');shade.style.cssText='position:fixed;inset:0;z-index:20000;background:#0008;display:flex;align-items:center;justify-content:center;padding:18px';const panel=document.createElement('div');panel.style.cssText='background:#fff;color:#242424;border-radius:16px;padding:22px;width:100%;max-width:480px;box-shadow:0 12px 36px #0003';panel.setAttribute('role','dialog');panel.setAttribute('aria-modal','true');const heading=document.createElement('div');heading.textContent=message;heading.style.cssText='font-size:19px;font-weight:600;margin-bottom:18px';panel.append(heading);if(description){shade.style.zIndex='36000';shade.setAttribute('role','dialog');shade.setAttribute('aria-modal','true');shade.setAttribute('aria-label',message);panel.setAttribute('role','presentation');panel.removeAttribute('aria-modal');panel.style.maxHeight='85dvh';panel.style.overflowY='auto';const detail=document.createElement('p');detail.textContent=description;detail.style.cssText='font-size:16px;line-height:1.45;margin:0 0 18px';panel.append(detail);if(kind==='tracking-remove'&&typeof dismissibleTip==='function')dismissibleTip(panel,detail,'needs-adjusting-removal-note')/* v737: the explanation can be closed */}let field=null;if(kind==='prompt'){shade.classList.add('keyboard-pinned');shade.style.alignItems='flex-start';shade.style.paddingTop='64px';/* v820 (S179) */field=document.createElement('input');field.type='text';field.value=initial||'';field.setAttribute('aria-label',message);field.style.cssText='width:100%;border:1px solid #ccc;border-radius:9px;padding:12px;margin-bottom:'+(toggle?'12px':'20px')+';background:#fff;color:#242424';panel.append(field);if(toggle){for(const item of Array.isArray(toggle)?toggle:[toggle]){const label=document.createElement('label');label.className='settings-display-option';label.style.marginBottom='6px';const sw=document.createElement('input');sw.type='checkbox';sw.className='preference-switch';sw.setAttribute('role','switch');sw.checked=item.checked;item.input=sw;label.append(sw,document.createTextNode(item.label));panel.append(label);if(item.hint){const hint=document.createElement('p');hint.className='muted';hint.style.cssText='font-size:13px;margin:0 0 12px';hint.textContent=item.hint;panel.append(hint)}}const spacer=document.createElement('div');spacer.style.height='12px';panel.append(spacer);if(typeof decoratePreferenceSwitches==='function')decoratePreferenceSwitches(panel)}}const actions=document.createElement('div');actions.style.cssText='display:flex;gap:12px;justify-content:center';function btn(label,result){const b=document.createElement('button');b.type='button';b.textContent=label;b.className='smallbtn';b.style.cssText='min-width:100px;padding:11px 20px';b.onclick=()=>{const value=result&&field?field.value:result;shade.remove();resolve(value)};actions.append(b)}if(kind==='yesnocancel'){
  actions.className='meal-unified-actions';
  function iconChoice(type,label,result){const b=document.createElement('button');b.type='button';setIconButton(b,type,label);b.onclick=()=>{shade.remove();resolve(result)};actions.append(b)}
  iconChoice('save','Yes',true);iconChoice('delete','No',false);iconChoice('cancel','Cancel',null);if(/^Save /.test(message))actions.firstElementChild.classList.add('recommended-choice');
}else if(kind==='prompt'){
  actions.className='meal-unified-actions';
  function promptIcon(type,label,result){const b=document.createElement('button');b.type='button';setIconButton(b,type,label);b.onclick=()=>{const value=result?field.value:null;shade.remove();resolve(value)};actions.append(b)}
  promptIcon('save','Save',true);promptIcon('cancel','Cancel',false);
}else if(kind==='yesno'||kind==='tracking-remove'){
  actions.className='meal-unified-actions';
  function iconChoice(type,label,result){const b=document.createElement('button');b.type='button';setIconButton(b,type,label);b.onclick=()=>{shade.remove();resolve(result)};actions.append(b)}
  iconChoice('save',kind==='tracking-remove'?'Confirm removal':'Yes',true);iconChoice('cancel',kind==='tracking-remove'?'Cancel removal':'No',null);if(kind==='yesno'&&/^Save /.test(message))actions.firstElementChild.classList.add('recommended-choice');
}else if(kind==='options'){
  // Return the selected option verbatim to callers such as Recipe Labels.
  for(const option of options)btn(option,option==='Cancel'?null:option);
}else if(kind==='alert'){
  btn('OK',null);
}else{
  btn(kind==='prompt'?'Save':kind==='yesno'?'Yes':'Delete',true);
  btn(kind==='yesno'?'No':'Cancel',null);
}
panel.append(actions);shade.append(panel);document.body.append(shade);
if(description){actions.lastElementChild.focus({preventScroll:true});shade.addEventListener('click',e=>{if(e.target===shade)actions.lastElementChild.click()});shade.addEventListener('keydown',e=>{if(e.key==='Escape'){e.preventDefault();e.stopPropagation();actions.lastElementChild.click()}if(e.key==='Tab'){const controls=[...actions.querySelectorAll('button')],first=controls[0],last=controls.at(-1);if(e.shiftKey&&document.activeElement===first){e.preventDefault();last.focus()}else if(!e.shiftKey&&document.activeElement===last){e.preventDefault();first.focus()}}})}
// Keep the entire prompt, including Save and Cancel, above Android's keyboard.
let promptFrame=0;
function fitPrompt(){if(!shade.isConnected)return;cancelAnimationFrame(promptFrame);promptFrame=requestAnimationFrame(()=>{if(!shade.isConnected)return;const vv=window.visualViewport;const top=vv?vv.offsetTop:0;const height=vv?vv.height:window.innerHeight;const bottom=top+height;shade.style.top=top+'px';shade.style.bottom='auto';shade.style.height=height+'px';shade.style.alignItems='center';shade.style.overflowY='auto';panel.style.maxHeight=Math.max(160,height-24)+'px';panel.style.overflowY='auto';});}
if(kind==='prompt'){window.visualViewport?.addEventListener('resize',fitPrompt);window.visualViewport?.addEventListener('scroll',fitPrompt);fitPrompt();}
if(field){field.focus({preventScroll:true});field.select();setTimeout(fitPrompt,120);field.onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();actions.firstChild.click()}}}})}
const weekCalendarArtwork='<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M7 3v4M17 3v4M3 10h18M8 14h3M14 14h3M8 18h3M14 18h3"/>';
const appIconSvg={back:'<path d="M19.5 12h-15M11 5.5 4.5 12l6.5 6.5"/>',tag:'<path d="M3 12V4a1 1 0 0 1 1-1h8l9 9-9 9z"/><circle cx="7.5" cy="7.5" r="1.3"/>'/* S446, from Smorgas Chored */,print:'<path d="M7 9V3.5h10V9"/><path d="M7 17.5H5a2 2 0 0 1-2-2V11a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2v4.5a2 2 0 0 1-2 2h-2"/><path d="M7 14h10v6.5H7z"/>'/* O49: Print this week */,dice:'<rect x="4" y="4" width="16" height="16" rx="3.5"/><path d="M8.7 8.7h.01M15.3 8.7h.01M12 12h.01M8.7 15.3h.01M15.3 15.3h.01" stroke-width="2.6"/>'/* v1029 (S308): Suggest meal */,book:'<path d="M12 6.5C10.3 5 7.6 4.5 3.5 4.5V18c4.1 0 6.8.5 8.5 2 1.7-1.5 4.4-2 8.5-2V4.5c-4.1 0-6.8.5-8.5 2zM12 6.5V20"/>',groupgrid:'<rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><path d="M17.5 14v7M14 17.5h7"/>',filter:'<path d="M3 4h18l-7 8v7l-4 2v-9z"/>','filter-off':'<mask id="filterOffCut"><rect x="-2" y="-2" width="28" height="28" fill="#fff"/><path d="M3 3l18 18" stroke="#000" stroke-width="4.4"/></mask><path d="M3 4h18l-7 8v7l-4 2v-9z" mask="url(#filterOffCut)"/><path d="M3 3l18 18"/>'/* v921: slash cuts a gap in the funnel; v920: struck funnel, like the struck eye (hide) *//* v912: Meal Groups header filter (same funnel as the old Filter groups row) */,'import-list':'<rect x="3" y="3" width="18" height="18" rx="2"/><circle cx="8.5" cy="8.5" r="1.5"/><path d="m3 17 5-5 4 4 3-3 6 6"/>'/* O31: the recipe Import row's photo icon */,star:'<path d="M12 3l2.7 5.6 6.1.9-4.4 4.3 1 6.1L12 17l-5.4 2.9 1-6.1L3.2 9.5l6.1-.9z"/>',thumb:'<g transform="translate(2.2 2.2) scale(.82)"><path d="M7 10v11M15 5.9 14 10h5.8a2 2 0 0 1 1.9 2.6l-2.3 8a2 2 0 0 1-1.9 1.4H4a2 2 0 0 1-2-2v-8a2 2 0 0 1 2-2h2.8a2 2 0 0 0 1.8-1.1L12 2a3.1 3.1 0 0 1 3 3.9Z"/></g>',bubble:'<path d="M20.5 11a8.5 7.5 0 0 1-8.500 7.500c-1.200 0-2.300-.2-3.300-.6L4 19.500l1.400-3.600A7.300 7.300 0 0 1 3.500 11a8.500 7.500 0 0 1 17 0z"/><path d="M9.800 9.300a2.200 2.200 0 1 1 3.300 1.900c-.7.400-1.100.800-1.100 1.500M12 15h.01"/>',chef:'<path d="M17 21a1 1 0 0 0 1-1v-5.35c0-.457.316-.844.727-1.041a4 4 0 0 0-2.134-7.589 5 5 0 0 0-9.186 0 4 4 0 0 0-2.134 7.588c.411.198.727.585.727 1.041V20a1 1 0 0 0 1 1Z"/><path d="M6 17h12"/>',fridge:'<rect x="5" y="2.5" width="14" height="19" rx="2"/><path d="M5 10.5h14M9 6v1.500M9 13.500V16"/>',link:'<path d="M10 13a5 5 0 0 0 7.1 0l3-3a5 5 0 0 0-7.1-7.1l-1.7 1.7M14 11a5 5 0 0 0-7.1 0l-3 3a5 5 0 0 0 7.1 7.1l1.7-1.7"/>',linespen:'<path d="M3.5 7h9M3.5 12h6M3.5 17h6"/><path d="M12.5 20.5l.7-3 6.6-6.6a1.8 1.8 0 0 1 2.5 2.5l-6.6 6.6z"/><path d="M18 12.5l2.5 2.5"/>',cartx:'<path d="M2.5 3.5h2.2l2.7 11.5h11l2.1-6.5"/><path d="M9 20h.01M17.5 20h.01"/><path d="M10.5 4.5l5 5M15.5 4.5l-5 5"/>','skip-meal':'<rect x="3" y="4" width="18" height="17" rx="2"/><path d="M3 9h18M8 2v4M16 2v4M9.5 12.5l5 5M14.5 12.5l-5 5"/>','thumb-down':'<g transform="rotate(180 12 12)"><g transform="translate(2.2 2.2) scale(.82)"><path d="M7 10v11M15 5.9 14 10h5.8a2 2 0 0 1 1.9 2.6l-2.3 8a2 2 0 0 1-1.9 1.4H4a2 2 0 0 1-2-2v-8a2 2 0 0 1 2-2h2.8a2 2 0 0 0 1.8-1.1L12 2a3.1 3.1 0 0 1 3 3.9Z"/></g></g>','restore-meal':'<rect x="3" y="4" width="18" height="17" rx="2"/><path d="M3 9h18M8 2v4M16 2v4M8.5 15l2.5 2.5 4.5-5"/>',tip:'<circle cx="12" cy="12" r="9"/><path d="M12 11v5M12 8h.01"/>',help:'<circle cx="12" cy="12" r="9"/><path d="M9.6 9a2.5 2.5 0 1 1 4.2 1.8c-1.1 1-1.8 1.3-1.8 2.7M12 17h.01"/>','check-circle':'<circle cx="12" cy="12" r="9"/><path d="m8 12.4 2.8 2.8 5.4-5.6"/>',linked:'<path d="M14 4h6v6M20 4l-9 9"/><path d="M18 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5"/>',pin:'<path d="M16 9V4l1-1H7l1 1v5l-3 3v2h14v-2Z"/><path d="M12 14v7" fill="none"/>',more:'<circle cx="5" cy="12" r="1.5"/><circle cx="12" cy="12" r="1.5"/><circle cx="19" cy="12" r="1.5"/>',scale:'<rect x="3" y="13" width="8" height="8" rx="1"/><path d="M3 9V3h18v18h-6M13 11l7-7M14 4h6v6"/>',repeat:'<path d="M17 2l4 4-4 4"/><path d="M3 11V9a3 3 0 0 1 3-3h15"/><path d="M7 22l-4-4 4-4"/><path d="M21 13v2a3 3 0 0 1-3 3H3"/>',calendar:weekCalendarArtwork,sparkle:'<path d="M12 3l1.9 5.1L19 10l-5.1 1.9L12 17l-1.9-5.1L5 10l5.1-1.9z"/><path d="M19 15l.7 1.8 1.8.7-1.8.7L19 20l-.7-1.8-1.8-.7 1.8-.7z"/>',up:'<path d="m6 15 6-6 6 6"/>',down:'<path d="m6 9 6 6 6-6"/>',search:'<circle cx="10" cy="10" r="6"/><path d="m15 15 6 6"/>',grocery:'<path d="M3 3h2l3 12h11l3-9H6M9 20h1M18 20h1"/>','grocery-add':'<path d="M2.5 3.5h2.2l2.7 11.5h11l2.1-6.5"/><path d="M9 20h.01M17.5 20h.01"/><path d="M13 4.5V11M10.5 8.5 13 11l2.5-2.5"/>',settings:'<path d="M12 3.5v2M12 18.5v2M3.5 12h2M18.5 12h2M6 6l1.4 1.4M16.6 16.6 18 18M18 6l-1.4 1.4M7.4 16.6 6 18"/><circle cx="12" cy="12" r="6.5"/><circle cx="12" cy="12" r="2"/>','chevrons-down':'<path d="m6 4 6 6 6-6M6 12l6 6 6-6"/>','chevrons-up':'<path d="m6 20 6-6 6 6M6 12l6-6 6 6"/>',left:'<path d="M15 18l-6-6 6-6"/>',right:'<path d="m9 18 6-6-6-6"/>',save:'<path d="M5 12l5 5L20 7"/>',cancel:'<path d="M5 5l14 14M19 5L5 19"/>',delete:'<path d="M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13M10 11v6M14 11v6"/>',rename:'<path d="M4 20h16M6 16l10-10 3 3-10 10-4 1z"/>',add:'<path d="M12 5v14M5 12h14"/>',move:'<path d="M5 12h14m-6-6 6 6-6 6"/>',pause:'<path d="M9 5v14M15 5v14"/>',hide:'<path d="M3 3l18 18M10.6 6.2A9.8 9.8 0 0 1 12 6c5 0 8.5 4 9.5 6a14 14 0 0 1-2.6 3.3M6.6 6.7A14 14 0 0 0 2.5 12c1 2 4.5 6 9.5 6 1.5 0 2.9-.4 4.1-1M9.9 9.9a3 3 0 0 0 4.2 4.2"/>',play:'<path d="M7 4.5v15l12-7.5z"/>',shuffle:'<path d="M3 6h3c4 0 6.5 12 11 12h4M3 18h3c4 0 6.5-12 11-12h4M18.5 3.5 21 6l-2.5 2.5M18.5 15.5 21 18l-2.5 2.5"/>'};function setIconButton(b,type,label){b.textContent='';b.innerHTML='<svg viewBox="0 0 24 24" width="25" height="25" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round">'+appIconSvg[type]+'</svg>';b.title=label;b.setAttribute('aria-label',label);b.style.cssText='border:0;background:transparent;color:#444;display:grid;place-items:center;min-width:42px;min-height:42px;padding:6px'}
  function normalizeSearchText(value){
    return String(value||'').normalize('NFKD').replace(/[\u0300-\u036f]/g,'').toLocaleLowerCase().trim().replace(/\s+/g,' ');
  }
  function searchWords(value){return normalizeSearchText(value).match(/[\p{L}\p{N}]+/gu)||[]}
  function singularSearchWord(word){
    if(word.length>4&&word.endsWith('ies'))return word.slice(0,-3)+'y';
    if(word.length>4&&word.endsWith('oes'))return word.slice(0,-2);
    if(word.length>4&&/(ches|shes|sses|xes|zes)$/.test(word))return word.slice(0,-2);
    if(word.length>3&&word.endsWith('s')&&!/(ss|us|is)$/.test(word))return word.slice(0,-1);
    return word;
  }
function mealIngredientHit(m,query){const q=normalizeSearchText(query),queryWords=searchWords(q);if(!queryWords.length)return '';const wm=(word,c)=>c.includes(word)||singularSearchWord(c)===singularSearchWord(word);for(const line of Array.isArray(m.ingredients)?m.ingredients:[]){const text=typeof line==='string'?line:(line&&(line.name||line.text))||'',words=searchWords(normalizeSearchText(text));if(queryWords.every(w=>words.some(c=>wm(w,c))))return String(text).trim()}return ''}
// v558: search also finds a recipe by its tags (labels, e.g. an imported Trello list); shown as 'Tag: X'.
function mealLabelHit(m,query){const queryWords=searchWords(normalizeSearchText(query));if(!queryWords.length)return '';const wm=(word,c)=>c.includes(word)||singularSearchWord(c)===singularSearchWord(word);for(const label of Array.isArray(m.labels)?m.labels:[]){const words=searchWords(normalizeSearchText(String(label||'')));if(words.length&&queryWords.every(w=>words.some(c=>wm(w,c))))return String(label).trim()}return ''}
function mealMatchesSearch(m,query,withIngredients=false){
 const q=normalizeSearchText(query),queryWords=searchWords(q);
      const mealName=normalizeSearchText(m.name);
      const mealWords=searchWords(mealName);
      const wordMatches=(word,candidate)=>candidate.includes(word)||singularSearchWord(candidate)===singularSearchWord(word);
      if(queryWords.length>0&&queryWords.every(word=>mealWords.some(candidate=>wordMatches(word,candidate))))return true;
      if(!withIngredients||!queryWords.length)return false;
      return (Array.isArray(m.ingredients)?m.ingredients:[]).some(line=>{const words=searchWords(normalizeSearchText(typeof line==='string'?line:(line&&(line.name||line.text))||''));return queryWords.every(word=>words.some(candidate=>wordMatches(word,candidate)))});
}
// Search -> "Show in Meal Groups" (2026-11-19): open the recipe's section, group and Regulars/Off menu list,
// scroll it to the middle of the screen and flash it. Shared copies go to the first one in a Weekly group.
function locateRecipeInGroups(meal,land=null){
 const copies=meal.linkGroup?meals.filter(m=>m.linkGroup===meal.linkGroup):[meal],target=copies.find(m=>m.cat&&groupUsesRotation(m.cat))||copies[0]||meal,cat=target.cat&&cats.includes(target.cat)?target.cat:'';
 setRecipesTab('groups');setMasterCategoriesView(true);showTop=false;groceryTabActive=false,aiTabActive=false;allMealsActive=false;editId=null;menuCat=null;expandedGroupRecipe=null;masterExpansionInitialized=true;
 if(cat){const assigned=new Set([weekdayCategories,...mealPlans.map(p=>p.weekdayCategories)].flatMap(map=>Object.values(map||{}).flatMap(v=>Array.isArray(v)?v:[v])));setGroupPageSectionOpen(groupUsesRotation(cat)||assigned.has(cat)?'weekly':'other',true);masterExpandedCategories.add(cat);if(groupUsesRotation(cat))setMasterRecipeSectionOpen(cat,recipeStatus(target)==='rotation'?'rotation':'up-next',true)}
 else{setGroupPageSectionOpen(target.aiRecipe?'ai':target.clippedRecipe?'clipped':'unassigned',true);masterExpandedCategories.add('')}/* v874: AI and Clipped recipes open their own section */
 render();
 const reduce=window.matchMedia?.('(prefers-reduced-motion: reduce)').matches,find=()=>{
  const card=cat?[...document.querySelectorAll('#list .master-category-card')].find(el=>el.dataset.category===cat):null;
  return [...(card||document.getElementById('list')).querySelectorAll('[data-meal-id]')].find(el=>el.dataset.mealId===String(target.id)&&el.getClientRects().length)};
 if(land){land(find);return}/* v941: the Meal Groups search bar places and highlights it like a group */
 requestAnimationFrame(()=>requestAnimationFrame(()=>{
  const row=find();if(!row)return;
  row.scrollIntoView({block:'center',behavior:reduce?'instant':'smooth'});row.classList.remove('search-locate-flash');void row.offsetWidth;row.classList.add('search-locate-flash');setTimeout(()=>row.classList.remove('search-locate-flash'),1600);
 }));
}
function openMealSearch(saved=null){
  const navigationOrigin=captureMealEditorOrigin();
  const shade=document.createElement('div');
  shade.style.cssText='position:fixed;inset:0;z-index:13020;background:#0008;display:flex;align-items:center;justify-content:center;padding:16px';
  const panel=document.createElement('div');
  panel.setAttribute('role','dialog');
  panel.setAttribute('aria-modal','true');
  panel.setAttribute('aria-label','Search meals');
  panel.style.cssText='width:100%;max-width:520px;max-height:85%;min-height:240px;background:#fff;color:#242424;border-radius:14px;box-shadow:0 10px 30px #0004;padding:18px;display:flex;flex-direction:column;gap:12px;overflow:hidden';
  const header=document.createElement('div');
  header.style.cssText='display:flex;align-items:center;justify-content:space-between;gap:10px';
  const title=document.createElement('strong');
  title.textContent='Search meals';
  title.style.cssText='font-size:19px';
  const closeButton=document.createElement('button');
  closeButton.type='button';
  setIconButton(closeButton,'cancel','Close');
  const input=document.createElement('input');
  input.type='search';
  input.placeholder='Enter a meal name';
  input.setAttribute('aria-label','Search meal names');
  input.autocomplete='off';
  input.value=saved?.query||'';
  input.style.cssText='width:100%;min-height:46px;padding:9px 12px;border:1px solid #ccc;border-radius:9px;background:#fff;color:#242424;font-size:16px';
  const selectedGroups=new Set((Array.isArray(saved?.groups)?saved.groups:[]).filter(group=>cats.includes(group)));
  const groupFilter=document.createElement('fieldset');
  groupFilter.style.cssText='margin:0;padding:8px;border:1px solid #ccc;border-radius:9px;max-height:150px;overflow-y:auto;flex-shrink:0';
  const legend=document.createElement('legend');legend.textContent='Filter meal groups';groupFilter.append(legend);
  const clearGroups=document.createElement('button');clearGroups.type='button';clearGroups.className='iconbtn';setIconButton(clearGroups,'save','Deselect all meal groups');clearGroups.innerHTML='<svg viewBox="0 0 24 24" width="25" height="25" fill="none" stroke="currentColor" stroke-width="1.9"><circle cx="12" cy="12" r="9"/><path d="M8 12h8"/></svg>';clearGroups.style.cssText='width:30px;height:30px;min-width:30px;min-height:30px;padding:4px;margin-left:auto';
  clearGroups.onclick=()=>{selectedGroups.clear();groupFilter.querySelectorAll('input').forEach(check=>check.checked=false);updateResults()};
  legend.style.cssText='display:flex;align-items:center;gap:8px;width:100%';legend.append(clearGroups);
  for(const group of cats){
    const label=document.createElement('label');label.style.cssText='display:flex;align-items:center;gap:8px;min-height:44px;font-size:15px;cursor:pointer';
    const check=document.createElement('input');check.type='checkbox';check.className='check';check.checked=selectedGroups.has(group);
    check.onchange=()=>{if(check.checked)selectedGroups.add(group);else selectedGroups.delete(group);updateResults()};
    label.append(check,document.createTextNode(group));groupFilter.append(label);
  }
  const searchRow=document.createElement('div');searchRow.style.cssText='display:flex;align-items:center;gap:8px';input.style.minWidth='0';
  const filterButton=document.createElement('button');filterButton.type='button';filterButton.className='iconbtn search-filter-toggle';filterButton.setAttribute('aria-label','Meal group filters');filterButton.setAttribute('aria-expanded','false');
  filterButton.innerHTML='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 4h18l-7 8v7l-4 2v-9z"/></svg>';
  groupFilter.hidden=true;filterButton.onclick=()=>{groupFilter.hidden=!groupFilter.hidden;filterButton.setAttribute('aria-expanded',String(!groupFilter.hidden))};searchRow.append(input,filterButton);
  let searchIngredients=saved?.ingredients===true;const ingRow=document.createElement('label');ingRow.className='search-ingredients-row';const ingWrap=document.createElement('span');ingWrap.className='preference-switch-control';const ingSwitch=document.createElement('input');ingSwitch.type='checkbox';ingSwitch.setAttribute('role','switch');ingSwitch.className='preference-switch';ingSwitch.checked=searchIngredients;const ingTrack=document.createElement('span');ingTrack.className='preference-switch-track';ingTrack.setAttribute('aria-hidden','true');const ingThumb=document.createElement('span');ingThumb.className='preference-switch-thumb';ingTrack.append(ingThumb);ingWrap.append(ingSwitch,ingTrack);ingSwitch.onchange=()=>{searchIngredients=ingSwitch.checked;updateResults()};ingRow.append(ingWrap,document.createTextNode('Search ingredients too'));
  const results=document.createElement('div');
  results.setAttribute('aria-live','polite');
  results.style.cssText='overflow-y:auto;min-height:100px;flex:1;overscroll-behavior:contain';
  const selectedRecipes=new Set(recipeBulkMode?[...recipeBulkIds]:[]);let selectedSourceGroup=recipeBulkMode?recipeBulkSourceGroup:null,selectedSubgroup=recipeBulkMode?recipeBulkSubgroup:null;const bulk=document.createElement('button');bulk.type='button';bulk.className='smallbtn';bulk.hidden=true;bulk.setAttribute('aria-label','Bulk actions for selected recipes');
  const updateSelection=()=>{bulk.hidden=!selectedRecipes.size;bulk.textContent='Bulk actions ('+selectedRecipes.size+')'};updateSelection();
  bulk.onclick=async()=>{if(!selectedRecipes.size)return;closeSearch();await groupHistorySettled;setRecipesTab('groups');setMasterCategoriesView(true);showTop=false;groceryTabActive=false,aiTabActive=false;allMealsActive=false;recipeBulkMode=true;recipeBulkIds=new Set(selectedRecipes);recipeBulkSubgroup=selectedSubgroup;beginGroupSelectionHistory();recipeBulkSourceGroup=selectedSourceGroup;recipeBulkFilter={query:input.value,groups:[...selectedGroups]};render()};
  function fitSearch(){
    const vv=window.visualViewport;
    if(!vv)return;
    shade.style.top=vv.offsetTop+'px';
    shade.style.bottom='auto';
    shade.style.height=vv.height+'px';
    panel.style.maxHeight=Math.max(200,vv.height-32)+'px';
  }
  let finishSearchHistory=()=>{};
  function closeSearch(){
    shade.remove();finishSearchHistory();
    document.removeEventListener('keydown',onKeyDown);
    window.visualViewport?.removeEventListener('resize',fitSearch);
    window.visualViewport?.removeEventListener('scroll',fitSearch);
  }
  async function chooseMeal(mealId){
    const fromGroups=!showTop;input.blur();closeSearch();if(fromGroups)await groupHistorySettled;
    const meal=meals.find(m=>String(m.id)===String(mealId));
    if(meal){const search={query:input.value,groups:[...selectedGroups],ingredients:searchIngredients,scroll:results.scrollTop};fromGroups?openSavedMealRecipe(meal,null,{...navigationOrigin,resumeDialog:()=>openMealSearch(search)}):openTopMealActionMenu(null,meal.cat,meal,false,null,{...navigationOrigin,resumeDialog:()=>openMealSearch(search)})}
  }
  function updateResults(){if(typeof setSelectAllDisabled==='function')setSelectAllDisabled(clearGroups,!selectedGroups.size);
    clearGroups.hidden=!selectedGroups.size;
    filterButton.classList.toggle('active',selectedGroups.size>0);filterButton.title=selectedGroups.size?'Meal group filters ('+selectedGroups.size+' active)':'Meal group filters';
    results.replaceChildren();
    const q=normalizeSearchText(input.value);
    if(!q&&!selectedGroups.size)return;
    const matches=meals.filter(m=>(!selectedGroups.size||selectedGroups.has(m.cat))&&(!q||mealMatchesSearch(m,q,searchIngredients)||mealLabelHit(m,q)));
    // Name matches first; recipes found only by an ingredient follow, showing the matching ingredient line.
    const byName=new Set(q?matches.filter(m=>mealMatchesSearch(m,q,false)).map(m=>m.id):matches.map(m=>m.id));const rank=m=>byName.has(m.id)?0:mealLabelHit(m,q)?1:2,live=searchInRotationOrder();/* S231 (her ask 2026-12-20 6:55 PM): meals in rotation first, then name, tag and ingredient matches */matches.sort((a,b)=>live(a)-live(b)||rank(a)-rank(b));
    // v568: a shared recipe (one recipe in several groups) is one row listing all its groups. The row stands for the selected copy, else the copy in the bulk source group, else the first.
    const prefer=m=>selectedRecipes.has(String(m.id))?2:selectedSourceGroup!==null&&m.cat===selectedSourceGroup?1:0,shown=new Map();for(const m of matches){const key=sharedRecipeIdentity(m),cur=shown.get(key);if(!cur||prefer(m)>prefer(cur))shown.set(key,m)}
    const rows=[...new Set(matches.map(sharedRecipeIdentity))].map(key=>shown.get(key)),groupsOf=meal=>{const key=sharedRecipeIdentity(meal);return [...new Set([meal,...meals.filter(m=>m!==meal&&sharedRecipeIdentity(m)===key)].map(m=>m.cat||'Unassigned meals'))].join(', ')};
    const notes=q&&!selectedGroups.size?kitchenNoteHits(q):{title:[],text:[]},showNotes=list=>{for(const note of list){const row=kitchenNoteSearchRow(note,async()=>{input.blur();closeSearch();await groupHistorySettled;openKitchenNote(note.id)});results.append(row)}};/* O48 */showNotes(notes.title);
    if(!matches.length){showNotes(notes.text);if(notes.title.length||notes.text.length)return;
      const empty=document.createElement('p');
      empty.textContent='No matching meals.';
      empty.style.cssText='font-size:14px;color:#666;margin:8px 0';
      results.append(empty);
      return;
    }
    rows.forEach(meal=>{
      const button=document.createElement('button');
      button.type='button';
      button.style.cssText='display:block;width:100%;padding:12px 8px;text-align:left;border:0;border-bottom:1px solid #e3e3e3;background:#fff;color:inherit';
      const name=document.createElement('span');
      name.textContent=meal.name||'Untitled meal';
      name.style.cssText='display:block;font-size:17px';
      const meta=document.createElement('span');
      meta.textContent=groupsOf(meal)+(appPlansMeals()?' · '+recipeStatusLabel(recipeStatus(meal)):'');
      meta.style.cssText='display:block;font-size:13px;color:#666;margin-top:4px';
      button.append(name,meta);
      if(q&&!byName.has(meal.id)){const tag=mealLabelHit(meal,q),hit=tag?'Tag: '+tag:mealIngredientHit(meal,q)&&'Ingredient: '+mealIngredientHit(meal,q);if(hit){const ing=document.createElement('span');ing.textContent=hit;ing.style.cssText='display:block;font-size:13px;color:#4a5560;margin-top:3px';button.append(ing)}}
      button.dataset.mealId=String(meal.id);
      button.onclick=()=>chooseMeal(meal.id);
      const locate=document.createElement('button');locate.type='button';locate.className='iconbtn recipe-search-locate';setIconButton(locate,'move','Show '+(meal.name||'Untitled meal')+' in its group');locate.onclick=async()=>{input.blur();closeSearch();await groupHistorySettled;const current=meals.find(m=>String(m.id)===String(meal.id));if(current)locateRecipeInGroups(current)};
      const row=document.createElement('div');row.style.cssText='display:flex;align-items:center;gap:8px';
      const check=document.createElement('input');check.type='checkbox';check.className='check';check.setAttribute('aria-label','Select '+(meal.name||'Untitled meal'));check.checked=selectedRecipes.has(String(meal.id));check.disabled=selectedSourceGroup!==null&&(meal.cat!==selectedSourceGroup||selectedSubgroup!==null&&bulkRecipeSubgroup(meal)!==selectedSubgroup);check.title=check.disabled?'Select recipes from '+(selectedSourceGroup||'Unassigned meals'):'';check.onchange=()=>{if(selectedSourceGroup!==null&&(meal.cat!==selectedSourceGroup||selectedSubgroup!==null&&bulkRecipeSubgroup(meal)!==selectedSubgroup)){check.checked=false;return}if(check.checked){if(!selectedRecipes.size){selectedSourceGroup=meal.cat;selectedSubgroup=bulkRecipeSubgroup(meal)}selectedRecipes.add(String(meal.id))}else selectedRecipes.delete(String(meal.id));if(!selectedRecipes.size){selectedSourceGroup=null;selectedSubgroup=null}updateSelection();updateResults()};const target=document.createElement('label');target.className='recipe-search-select';target.append(check);row.append(target,button,locate);results.append(row);
    });showNotes(notes.text);
  }
  function onKeyDown(event){if(event.key==='Escape'){event.preventDefault();closeSearch()}}
  closeButton.onclick=closeSearch;
  shade.onclick=event=>{if(event.target===shade)closeSearch()};
  input.oninput=updateResults;
  input.onkeydown=event=>{
    if(event.key==='Enter'){
      const first=results.querySelector('button');
      if(first){event.preventDefault();first.click()}
    }
  };
  header.append(title,closeButton);
  panel.append(header,searchRow,ingRow,groupFilter,results,bulk);
  shade.append(panel);
  document.body.append(shade);finishSearchHistory=trackGroupPopup(shade,closeSearch);
  document.addEventListener('keydown',onKeyDown);
  window.visualViewport?.addEventListener('resize',fitSearch);
  window.visualViewport?.addEventListener('scroll',fitSearch);
  updateResults();
  results.scrollTop=saved?.scroll||0;
  fitSearch();
  requestAnimationFrame(()=>{if(shade.isConnected){input.focus({preventScroll:true});fitSearch()}});
}

function readUpNextOrder(){const value=JSON.parse(localStorage.getItem(UP_NEXT_ORDER_KEY)||'[]');return Array.isArray(value)?[...new Set(value.filter(id=>typeof id==='string'))]:[]}
function normalizedUpNextOrder(){
 const savedOrder=readUpNextOrder(),eligible=meals.filter(m=>recipeStatus(m)==='up-next'||!groupHasStatuses(m.cat)||savedOrder.includes(String(m.id))),ids=new Set(eligible.map(m=>String(m.id)));
 const order=savedOrder.filter(id=>ids.has(id));
 // Former Back Burner/Ideas displayed alphabetically; append them in that same relative order.
 const missing=eligible.filter(m=>!order.includes(String(m.id))).sort((a,b)=>String(a.name||'').localeCompare(String(b.name||''),undefined,{sensitivity:'base'}));
 for(const meal of missing){
  const peer=meal.linkGroup&&meals.find(other=>other!==meal&&other.linkGroup===meal.linkGroup&&order.includes(String(other.id)));
  if(peer)order.splice(order.indexOf(String(peer.id))+1,0,String(meal.id));else order.push(String(meal.id));
 }
 const starred=id=>meals.find(m=>String(m.id)===id)?.upNextStar===true;
 return [...order.filter(starred),...order.filter(id=>!starred(id))];
}
function saveUpNextOrder(){const order=normalizedUpNextOrder();if(JSON.stringify(order)!==localStorage.getItem(UP_NEXT_ORDER_KEY))localStorage.setItem(UP_NEXT_ORDER_KEY,JSON.stringify(order));return order}
function upNextRank(meal,order){const peers=meal.linkGroup?meals.filter(m=>m.linkGroup===meal.linkGroup):[meal];return Math.min(...peers.map(m=>order.indexOf(String(m.id))).filter(i=>i>=0),Infinity)}
function setRecipeStatus(meal,status){
 const peers=meal.linkGroup?meals.filter(m=>m.linkGroup===meal.linkGroup):[meal];
 for(const record of peers){if(record.rotation===true&&status!=='rotation'&&!Number.isFinite(record.groceriesChosenCount)&&Array.isArray(record.ingredients))record.groceriesChosenCount=record.ingredients.length;/* v602: ingredients added while paused count as new when it comes back */if(record.rotation!==(status==='rotation'))delete record.queuedCatV1;record.rotation=status==='rotation';record.recipeStatus=status;if(typeof record.upNextStar!=='boolean')record.upNextStar=false;if(!record.rotation)delete record.rotationPromotionPriority}
}
/* v741 (S74): the group editor's 'Use for sides' choice; null means she has not chosen, so the groups already used for sides count */
function sideGroupSetting(category){let values={};try{values=JSON.parse(localStorage.getItem(SIDE_GROUPS_KEY)||'{}')}catch(e){}const key=groupIdentity(category);return key&&typeof values[key]==='boolean'?values[key]:null}
/* S231: search results put meals in rotation first. Returns m=>0 for a meal marked In rotation in a group that has a rotation, else 1. */function searchInRotationOrder(){const uses=new Map(),on=c=>{if(!uses.has(c))uses.set(c,groupHasStatuses(c));return uses.get(c)};return m=>m?.rotation&&m.cat&&on(m.cat)?0:1}
function groupUsesRotation(category){const values=JSON.parse(localStorage.getItem(GROUP_ROTATION_KEY)||'{}');const key=groupIdentity(category);return !key||values[key]!==false}
/* O38 (her go 2026-12-25 8:27 PM): Settings > Weekly schedule > 'Plan my meals for me'. Off = people pick their own meals: every week starts empty,
   a day holds one meal (plan.occasionalMeals) and Start next week clears the cooked ones. The mode sits on the meal plans, so Undo and backups carry it:
   ownMealsV1 {schedule:{days:{Monday:[group ids]},turns:alternatingGroupsV1,leftovers:[days]},since} keeps the schedule for when it is turned back on; recipes added since (id >= since) then start In rotation. */
function appPlansMeals(){return !mealPlans.some(plan=>plan.ownMealsV1)}
// In rotation / Paused only mean something while the app plans; without it a group is one list with its pinned recipes on top.
function groupHasStatuses(category){return appPlansMeals()&&groupUsesRotation(category)}
function ownMealsHasSchedule(){return mealPlans.some(plan=>Object.values(plan.ownMealsV1?.schedule?.days||{}).some(ids=>ids.some(id=>sequenceGroup(id))))}
function ownWeekMains(plan){const entries=getDisplayedWeekdayMealsForPlan(plan),mains=new Map();for(const day of weekdays){const own=entries.filter(e=>e.day===day&&e.meal&&e.linkedTo==null&&!e.servingParentId&&!e.batchExtra&&!pairedMainGroup(plan,day,e.cat));if(own.length)mains.set(day,{main:own[0],others:own.slice(1)})}return {entries,mains}}
// A meal that changes from its group's night to the day itself (or back) keeps its sides, size and cooking progress.
function moveOwnMealRecords(plan,from,to,sides){
 if(!to)return;const key=servingParentKey(plan,to);if(sides.length||Array.isArray(from.meal.serveWithEntriesV1))plan.servingSidesV1={...plan.servingSidesV1,[key]:sides};
 if(String(from.cat)===String(to.cat))return;const context=cookingContext(plan.id,to.day,to.cat,to.meal),old=cookingContext(plan.id,from.day,from.cat,from.meal),scale=occurrenceScales.occurrences[scaleOccurrenceKey(old)],session=cookingSessions.occurrences[cookingOccurrenceKey(old)];
 if(scale)occurrenceScales.occurrences[scaleOccurrenceKey(context)]={...scale,context};if(session)cookingSessions.occurrences[cookingOccurrenceKey(context)]={...session,context};
}
function ownMealsStart(plan){
 const {entries,mains}=ownWeekMains(plan),days={},pins=plan.pinnedMealsV1||{},nights=leftoverWeek(plan,entries).nights;
 for(const day of weekdays){const ids=[].concat(plan.weekdayCategories?.[day]||[]).filter(cat=>cats.includes(cat)).map(cat=>groupIdentity(cat,true));if(ids.length)days[day]=ids}
 const kept=new Map([...mains].map(([day,{main,others}])=>[day,{main,sides:servingSides(plan,main,entries).concat(others.filter(e=>!e.meal.temporaryMeal).map(e=>({id:'own:'+e.meal.id,type:'fixed',mealId:String(e.meal.id),recipeId:String(e.meal.id),always:false})))}]));
 plan.ownMealsV1={schedule:{days,turns:JSON.parse(JSON.stringify(plan.alternatingGroupsV1||{})),leftovers:leftoverDays(plan)},since:Math.max(0,...meals.map(meal=>Number(meal.id)||0))+1};
 plan.weekdayCategories=Object.fromEntries(weekdays.map(day=>[day,[EMPTY_DAY_ASSIGNMENT]]));plan.weekdayMealOverrides={};plan.cycleSlotChoices={};plan.cycleRetainedSlots={};
 for(const field of ['alternatingGroupsV1','leftoverDaysV1','occasionalSwapsV1','pinnedSwapsV1','pinnedMealsV1'])delete plan[field];
 const slots={};plan.occasionalMeals={};
 for(const [day,{main}]of kept){if(main.meal.temporaryMeal)slots[temporarySlotKey(day,null)]={kind:'once',meal:{...main.meal,cat:'@day'}};else plan.occasionalMeals[day]=String(main.meal.id);if(!main.meal.temporaryMeal&&pins[weekdaySlotKey(day,main.cat)]===String(main.meal.id))plan.pinnedMealsV1={...plan.pinnedMealsV1,[weekdaySlotKey(day,main.meal.cat)]:String(main.meal.id)}}
 for(const day of nights.keys())if(!kept.has(day))slots[temporarySlotKey(day,null)]={kind:'once',meal:{id:'once-own-'+plan.id+'-'+day,name:'Leftovers',cat:'@day',rotation:false,temporaryMeal:true,ingredients:[]}};
 if(plan.weekSchedule||Object.keys(slots).length){const state=editableWeekSchedule(plan);state.slots=slots;state.order={}}
 const pending=plan.pendingNextWeekV1;if(pending){const own=Object.values(pending.choices||{}).filter(choice=>choice.provenance!=='automatic'&&!choice.empty);if(own.length||pending.emptyDaysV1)pending.choices=Object.fromEntries(own.map(choice=>[pendingChoiceKey(choice.day,null),{...choice,groupId:'@day'}]));else delete plan.pendingNextWeekV1}
 return kept;
}
/* O45: a group moved to Other meal groups meanwhile gets no night back; the groups it took turns with carry on */
function weeklyOnlySchedule(schedule){
 const weekly=id=>{const group=sequenceGroup(id);return !group||groupUsesRotation(group)},days={...schedule.days},turns={...schedule.turns};
 for(const day of Object.keys(days))days[day]=days[day].filter(weekly);
 for(const [key,seq]of Object.entries(turns)){const groups=seq.groups.filter(weekly);if(groups.length===seq.groups.length)continue;const position=Math.max(0,Math.min(seq.position||0,groups.length-1));days[seq.day]=groups.length?[groups[position]]:[];if(groups.length>1)turns[key]={...seq,groups,position};else delete turns[key]}
 return {...schedule,days,turns};
}
function ownMealsEnd(plan){
 const {entries,mains}=ownWeekMains(plan),schedule=weeklyOnlySchedule(plan.ownMealsV1?.schedule||{}),pins={...(plan.pinnedMealsV1||{})},slots=editableWeekSchedule(plan).slots,kept=new Map([...mains].map(([day,{main}])=>[day,{main,sides:servingSides(plan,main,entries)}]));
 delete plan.ownMealsV1;for(const day of weekdays){const groups=(schedule.days?.[day]||[]).map(sequenceGroup).filter(Boolean);plan.weekdayCategories={...plan.weekdayCategories,[day]:groups.length?groups:[EMPTY_DAY_ASSIGNMENT]}}
 const turns=Object.fromEntries(Object.entries(schedule.turns||{}).filter(([,seq])=>seq.groups.some(sequenceGroup)));if(Object.keys(turns).length)plan.alternatingGroupsV1=turns;if(schedule.leftovers?.length)plan.leftoverDaysV1=[...schedule.leftovers];
 for(const [day,{main}]of kept){const cat=[].concat(plan.weekdayCategories[day]).find(group=>cats.includes(group)),id=String(main.meal.id),own=weekdaySlotKey(day,main.cat);
  if(!cat){if(!main.meal.temporaryMeal&&pins[own]!==id)plan.occasionalSwapsV1={...plan.occasionalSwapsV1,[day]:null};continue}
  const key=weekdaySlotKey(day,cat);
  if(main.meal.temporaryMeal){const once=slots[temporarySlotKey(day,null)];delete slots[temporarySlotKey(day,null)];if(once)slots[key]={...once,meal:{...once.meal,cat}};continue}
  delete plan.occasionalMeals[day];if(pins[own]===id){delete pins[own];pins[key]=id}
  plan.weekdayMealOverrides={...plan.weekdayMealOverrides,[key]:id};plan.cycleRetainedSlots={...plan.cycleRetainedSlots,[key]:id};plan.cycleSlotChoices={...plan.cycleSlotChoices,[key]:{mealId:id,parentId:'',retain:true,substitution:true,blockedParents:[]}}}
 if(Object.keys(pins).length)plan.pinnedMealsV1=pins;else delete plan.pinnedMealsV1;
 // Nothing is planned onto days that have already passed.
 const today=cookingLocalDate(new Date()),start=mealPlanWeekStart(plan);emptyWholeDays(plan,weekdays.filter(day=>!kept.has(day)&&cookingLocalDate(cookingDateInWeek(day,start))<today&&[].concat(plan.weekdayCategories[day]).some(group=>cats.includes(group))));
 const pending=plan.pendingNextWeekV1;if(pending)pending.choices=Object.fromEntries(Object.values(pending.choices||{}).filter(choice=>!choice.empty)/* v1026: a skipped day fills in like any empty one */.map(choice=>{const seq=Object.values(plan.alternatingGroupsV1||{}).find(s=>s.day===choice.day),turn=seq&&nextSequenceTurn(plan,seq),cat=turn?sequenceGroup(seq.groups[turn.index]):[].concat(plan.weekdayCategories[choice.day]).find(group=>cats.includes(group))||null;return [pendingChoiceKey(choice.day,cat),{...choice,groupId:cat?groupIdentity(cat,true):'@day'}]}));
 return kept;
}
function setAppPlansMeals(on,days=null){
 if(on===appPlansMeals())return;
 servingTransaction(()=>{saveActiveMealPlan();const first=mealPlans.find(plan=>plan.id===activePlanId);if(on&&days&&first?.ownMealsV1)first.ownMealsV1={...first.ownMealsV1,schedule:{...first.ownMealsV1.schedule,days}};/* the nights just picked: day -> group ids */const since=Math.min(...mealPlans.map(plan=>plan.ownMealsV1?.since??Infinity));
  for(const plan of mealPlans){const kept=on?ownMealsEnd(plan):ownMealsStart(plan);
   if(plan.id===activePlanId){weekdayCategories=JSON.parse(JSON.stringify(plan.weekdayCategories));weekdayMealOverrides={...plan.weekdayMealOverrides}}
   clearAllocationMemo();const now=getDisplayedWeekdayMealsForPlan(plan);for(const [day,{main,sides}]of kept)if(!main.meal.temporaryMeal)moveOwnMealRecords(plan,main,now.find(e=>e.day===day&&e.linkedTo==null&&!e.servingParentId&&String(e.meal.id)===String(main.meal.id)),sides)}
  if(on)for(const meal of meals)if(Number(meal.id)>=since&&meal.cat&&!meal.spiceMix&&!meal.leftoversCard&&recipeStatus(meal)==='up-next')setRecipeStatus(meal,'rotation');
 });
 groupsFacets={...groupsFacets,presets:groupsFacets.presets.filter(key=>key!=='rotation'&&key!=='paused'&&key!=='favorite')};
}
