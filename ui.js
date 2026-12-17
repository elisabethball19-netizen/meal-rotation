/* v809: constants the startup recipe reopen needs, declared before any startup code runs */
const PLANNED_MEALS_KEY='mealRotationPlannedMealsV1';
const SPICE_MIX_DISMISS_KEY='mealRotationSpiceMixDismissedV1',SPICE_MIX_TIP_KEY='mealRotationSpiceMixTipV1',SPICE_MIX_OPEN_KEY='mealRotationSpiceMixOpenV1',SPICE_MIX_GROUP='Mixes',SPICE_MIX_DEFAULT_BATCHES=8;
const SPICE_MIX_UNITS={tsp:1,teaspoon:1,teaspoons:1,tbsp:3,tbs:3,tbsps:3,tablespoon:3,tablespoons:3,cup:48,cups:48,pinch:1/16,pinches:1/16,dash:1/8,dashes:1/8};
const SPICE_MIX_REAL=/\b(?:cumin|paprika|chil[ie] powder|chipotle|ancho|cayenne|red pepper flakes|crushed red pepper|chil[ie] flakes|pepper flakes|curry powder|turmeric|cinnamon|nutmeg|garlic powder|granulated garlic|garlic salt|onion powder|onion salt|five[- ]spice|garam masala|seasoning|oregano|thyme|rosemary|sage|marjoram|basil|parsley|dill|tarragon|coriander|cardamom|allspice|cloves|ginger|mustard powder|dry mustard|ground mustard|celery seeds?|celery salt|fennel seeds?|cumin seeds?|caraway|anise|sumac|za'?atar|herbes de provence|bay lea(?:f|ves)|msg|white pepper|lemon pepper|old bay|adobo|mace|fenugreek|ras el hanout|berbere|cocoa powder|minced onion|onion flakes|garlic flakes|dried onion)\b/;
const SPICE_MIX_HERB=/\b(?:oregano|thyme|rosemary|sage|marjoram|basil|parsley|dill|tarragon)\b/;
const SPICE_MIX_MATCH_TOLERANCE=.25,SPICE_MIX_USE_DISMISS_KEY='mealRotationSpiceMixUseDismissedV1';
let settingsBaseline=null;
let activeSettingsPanel=null; // 'upper' or 'lower'
let lowerSettingsVisible=false;
let lowerOpenGroups=new Set();
let activeTabMenuId=null;
function captureSettingsDraft(){
 saveActiveMealPlan();
 return JSON.stringify({weekdayCategories,weekdayMealOverrides,weekdayRecipeFilters,weekdayColors,pinnedCats,expandedCats,autoPinTopCategories,applyPinsToAllTabs,timeDisplayPrefs,mealTextSize,showLastCooked,showMakeAheadReminders:makeAheadDisplayPrefs.showMakeAheadReminders,automaticMarinating:makeAheadDisplayPrefs.automaticMarinating,automaticDefrost:makeAheadDisplayPrefs.automaticDefrost,automaticSourdough:makeAheadDisplayPrefs.automaticSourdough,manualRecipeOrdering,showMealPlanTabs,mealPlans,activePlanId,startWeekday,masterOpenMode,masterPinsOverride,familyTastes});
}
function restoreSettingsDraft(json){
 if(!json)return;
 const state=JSON.parse(json);if(state.familyTastes)saveFamilyTastes(state.familyTastes);
 makeAheadDisplayPrefs.showMakeAheadReminders=state.showMakeAheadReminders!==false;for(const key of ['automaticMarinating','automaticDefrost','automaticSourdough'])if(typeof state[key]==='boolean')makeAheadDisplayPrefs[key]=state[key];saveMakeAheadDisplayPrefs();
 if(['normal','large','extra'].includes(state.mealTextSize)){mealTextSize=state.mealTextSize;localStorage.setItem(mealTextSizeKey,mealTextSize);applyMealTextSize()}
 weekdayCategories=JSON.parse(JSON.stringify(state.weekdayCategories));weekdayMealOverrides={...state.weekdayMealOverrides};weekdayRecipeFilters=JSON.parse(JSON.stringify(state.weekdayRecipeFilters||{}));
 weekdayColors={...state.weekdayColors};pinnedCats=[...state.pinnedCats];expandedCats=[...state.expandedCats];
 autoPinTopCategories=true;applyPinsToAllTabs=!!state.applyPinsToAllTabs;timeDisplayPrefs=JSON.parse(JSON.stringify(state.timeDisplayPrefs));
  showLastCooked=state.showLastCooked!==false;saveLastCookedVisibility();showMealPlanTabs=!!state.showMealPlanTabs;if(['all','current','across','none'].includes(state.masterOpenMode))masterOpenMode=state.masterOpenMode;masterPinsOverride=state.masterPinsOverride!==false;saveMasterOpeningPrefs();mealPlans=JSON.parse(JSON.stringify(state.mealPlans));activePlanId=state.activePlanId;startWeekday=state.startWeekday;autoPinTopCategories=true;
 try{
 localStorage.setItem('mealRotationWeekdayCategoriesV1',JSON.stringify(weekdayCategories));
 localStorage.setItem('mealRotationWeekdayMealOverridesV1',JSON.stringify(weekdayMealOverrides));
 localStorage.setItem(weekdayRecipeFiltersKey,JSON.stringify(weekdayRecipeFilters));
 localStorage.setItem('mealRotationWeekdayColorsV1',JSON.stringify(weekdayColors));
 localStorage.setItem('mealRotationPinnedCategoriesV1',JSON.stringify(pinnedCats));
 localStorage.setItem('mealRotationExpandedCategoriesV1',JSON.stringify(expandedCats));
 localStorage.setItem('mealRotationAutoPinTopCategoriesV1',String(autoPinTopCategories));
 localStorage.setItem('mealRotationShowPlanTabsV1',String(showMealPlanTabs));
 localStorage.setItem('mealRotationStartWeekdayV1',startWeekday);
 }catch(e){}
 saveTimeDisplayPrefs();saveActiveMealPlan();
}
function settingsAreDirty(){return settingsBaseline!==null&&captureSettingsDraft()!==settingsBaseline}
async function finishSettings(mode='ask'){
 if(settingsBaseline===null)return true;
 const baseline=settingsBaseline;let keep=true;
 if(mode==='cancel')keep=false;
 else if(mode==='ask'&&settingsAreDirty())keep=await appDialog('Save settings changes?',null,'yesno')===true;
 settingsBaseline=null;
 const openPanel=document.getElementById('settingsPanel');if(openPanel)openPanel.classList.add('hidden');
 const lowerPanel=document.getElementById('planSettingsPanel');if(lowerPanel)lowerPanel.classList.add('hidden');
 lowerSettingsVisible=false;activeSettingsPanel=null;
 const settingsToggle=document.getElementById('settings');if(settingsToggle){settingsToggle.classList.remove('active');settingsToggle.setAttribute('aria-expanded','false')}
 const lowerToggle=document.getElementById('planSettings');if(lowerToggle){lowerToggle.classList.remove('active');lowerToggle.setAttribute('aria-expanded','false')}
 if(!keep)restoreSettingsDraft(baseline);
 return true;
}
// Browser history tracks views, not recipe edits or localStorage snapshots.
function appViewSnapshot(){return {view:!showTop?'groups':groceryTabActive?'grocery':allMealsActive?'all':aiTabActive?'ai':'top',planId:activePlanId};}
function pushAppViewHistory(){
 const next=appViewSnapshot();
 const previous=window.history.state?.mealRotationView;
 if(previous&&(previous.view!==next.view||previous.planId!==next.planId)){
  window.history.pushState({mealRotationView:next},'');
 }
}
// Editor and its child dialogs consume Back before view navigation.
let editorHistoryClosing=false,editorHistoryPending=0,editorBackBusy=false,editorHistorySettled=Promise.resolve(),resolveEditorHistory=null;
// Two closes in a row (a confirm dialog, then the editor) each need their own popstate swallowed.
function stepEditorHistoryBack(){editorHistoryClosing=true;if(++editorHistoryPending===1)editorHistorySettled=new Promise(resolve=>resolveEditorHistory=resolve);window.history.back()}
const editorDialogStack=[];
function dismissEditorHistory(){
 if(window.history.state?.mealRotationEditor&&editId===null){stepEditorHistoryBack()}
}
async function closeMealEditorWithPrompt(){
 if(editId===null)return true;
 if(editorHasPendingChanges()){
  const save=await appDialog('Save meal changes before closing?',null,'yesnocancel');
  if(save===null)return false;
  if(save){const current=editId;await document.getElementById('save')?.onclick?.();await editorHistorySettled;return editId!==current}
 }
 if(editId!==null){mealPersistence.cancelOwner('recipe:'+editId);rollbackEditorCategories();editId=null;restoreMealEditorScroll()}await editorHistorySettled;return true;
}
window.addEventListener('popstate',event=>{
 if(editorHistoryClosing){editorHistoryPending=Math.max(0,editorHistoryPending-1);if(!editorHistoryPending){editorHistoryClosing=false;resolveEditorHistory?.();resolveEditorHistory=null}event.stopImmediatePropagation();return}
 if(editId===null||recipeViewer||recipeEditorReturn||!mealEditorReturnView||mealEditorReturnView.view!=='groups')return;
 event.stopImmediatePropagation();const state={...window.history.state,mealRotationView:{view:'groups',planId:activePlanId},mealRotationEditor:String(editId)};
 const child=editorDialogStack.at(-1),active=document.activeElement,keyboard=active?.matches('input:not([type=checkbox]),textarea')&&(document.querySelector('#editor .meal-editor-keyboard-open')||innerHeight-(window.visualViewport?.height||innerHeight)>120);
 if(keyboard){window.history.pushState(child?{...state,mealRotationEditorDialog:child.id}:state,'');active.blur();return}
 const modal=[...document.querySelectorAll('[aria-modal=true]')].filter(el=>!el.closest('[inert]')&&el.getClientRects().length).at(-1);
 if(modal&&(!child||!child.overlay.contains(modal))&&!editorBackBusy){window.history.pushState(child?{...state,mealRotationEditorDialog:child.id}:state,'');const cancel=modal.querySelector('button[aria-label^=Cancel],button[aria-label^=Close],button[aria-label=No]');if(cancel)cancel.click();else modal.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true}));return}
 if(child){child.close(true);return}
 if(editorBackBusy){window.history.pushState(state,'');const prompt=[...document.querySelectorAll('[role=dialog]')].find(dialog=>dialog.textContent.includes('Save meal changes before closing?'));prompt?.querySelector('button[aria-label=Cancel]')?.click();return}
 if(editorHasPendingChanges())window.history.pushState(state,'');
 editorBackBusy=true;closeMealEditorWithPrompt().finally(()=>{editorBackBusy=false});
},true);
function bindGroupControlLabel(button){
 let timer=null,tip=null,start=null,held=false;const clear=()=>{clearTimeout(timer);tip?.remove();tip=null};
 button.addEventListener('pointerdown',e=>{if(e.button!==0)return;clear();held=false;start={x:e.clientX,y:e.clientY};timer=setTimeout(()=>{held=true;tip=document.createElement('div');tip.className='group-control-label';tip.setAttribute('role','tooltip');tip.textContent=button.getAttribute('aria-label');const box=button.getBoundingClientRect();tip.style.left=Math.max(8,Math.min(innerWidth-150,box.left))+'px';tip.style.top=Math.min(innerHeight-40,box.bottom+5)+'px';document.body.append(tip)},550)});
 button.addEventListener('pointermove',e=>{if(start&&Math.hypot(e.clientX-start.x,e.clientY-start.y)>8){clear();start=null}});button.addEventListener('pointerup',()=>{clearTimeout(timer);setTimeout(clear,900)});button.addEventListener('pointercancel',clear);button.addEventListener('click',e=>{if(held){held=false;e.preventDefault();e.stopImmediatePropagation()}clear()},true);button.addEventListener('contextmenu',e=>e.preventDefault());
}
const groupDialogStack=[];let groupHistoryClosing=false,groupSelectionExitPending=false,groupHistorySettled=Promise.resolve(),resolveGroupHistory=null;
function trackGroupPopup(overlay,cancel,force=false){
 if(groupHistoryClosing){let finish=()=>{};groupHistorySettled.then(()=>{if(overlay.isConnected)finish=trackGroupPopup(overlay,cancel,force)});return ()=>finish()}
 if(!force&&(showTop||editId!==null||recipeViewer))return ()=>{};
 const prior=window.history.state,layer={id:'group-popup-'+(crypto.randomUUID?.()||Date.now()),overlay,fromHistory:false,close(fromHistory){layer.fromHistory=fromHistory===true;cancel();if(!overlay.isConnected)finish()}};let finished=false;
 const observer=new MutationObserver(()=>{if(!overlay.isConnected)finish()});
 function finish(){if(finished)return;finished=true;observer.disconnect();const index=groupDialogStack.indexOf(layer);if(index>=0)groupDialogStack.splice(index,1);if(window.history.state?.mealRotationGroupDialog===layer.id){if(layer.fromHistory)window.history.replaceState(prior,'');else stepGroupHistoryBack()}}
 groupDialogStack.push(layer);window.history.pushState({...prior,mealRotationGroupDialog:layer.id},'');observer.observe(document.body,{subtree:true,childList:true});return finish;
}
function stepGroupHistoryBack(){groupHistoryClosing=true;groupHistorySettled=new Promise(resolve=>resolveGroupHistory=resolve);window.history.back()}
function beginGroupSelectionHistory(){if(!window.history.state?.mealRotationSelection)window.history.pushState({...window.history.state,mealRotationView:{view:'groups',planId:activePlanId},mealRotationSelection:true},'')}
function endGroupSelectionHistory(){if(groupDialogStack.length){groupSelectionExitPending=true;return}if(window.history.state?.mealRotationSelection)stepGroupHistoryBack()}
window.addEventListener('popstate',event=>{
 if(groupHistoryClosing){groupHistoryClosing=false;resolveGroupHistory?.();resolveGroupHistory=null;event.stopImmediatePropagation();if(groupSelectionExitPending&&event.state?.mealRotationSelection){groupSelectionExitPending=false;stepGroupHistoryBack()}return}
 const child=groupDialogStack.at(-1);if(child){event.stopImmediatePropagation();const modal=[...document.querySelectorAll('[role=dialog]')].filter(el=>el.getClientRects().length&&!el.closest('[inert]')).at(-1);if(modal&&!child.overlay.contains(modal)&&!(modal.compareDocumentPosition(child.overlay)&Node.DOCUMENT_POSITION_FOLLOWING)){window.history.pushState({...event.state,mealRotationGroupDialog:child.id},'');const cancel=modal.querySelector('button[aria-label^=Cancel],button[aria-label=No],button[aria-label^=Close]');if(cancel)cancel.click();else modal.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true}));return}child.close(true);return}
 if(recipeBulkMode&&!showTop&&editId===null&&!recipeViewer){event.stopImmediatePropagation();const top=scrollY;endRecipeBulk(false);renderList({readOnly:true});scrollTo({top,behavior:'instant'});requestAnimationFrame(()=>scrollTo({top,behavior:'instant'}))}
},true);
window.addEventListener('popstate',event=>{
 const destination=event.state?.mealRotationView;
 if(!destination)return;
 if(destination.planId!==activePlanId&&mealPlans.some(p=>p.id===destination.planId))loadMealPlan(destination.planId);
 showTop=destination.view!=='groups';
 groceryTabActive=destination.view==='grocery';aiTabActive=destination.view==='ai';
 allMealsActive=destination.view==='all';
 if(!showTop)initializeMasterCategoryExpansion();
 editId=null;menuCat=null;activeTabMenuId=null;
 render();window.scrollTo(0,0);
});
async function navigateAfterSettings(callback){if(!await confirmServingLeave())return;
 if(settingsBaseline!==null){await finishSettings('ask');render();}
 callback();
 pushAppViewHistory();
}

/* v679 (her request): coming back after an hour or more away lands on the weekly plan (Meals tab); under an hour the last screen stays.
   Never jumps away from an open editor, recipe, dialog, selection or typed text. Timestamp is localStorage only (not in the version 2 export). */
const LAST_ACTIVE_KEY='mrLastActiveV1',IDLE_RETURN_MS=60*60*1000;
function markAppActive(){try{localStorage.setItem(LAST_ACTIVE_KEY,String(Date.now()))}catch(_){}}
function returnToMealsAfterIdle(){
 let last=0;try{last=Number(localStorage.getItem(LAST_ACTIVE_KEY))||0}catch(_){}markAppActive();
 if(!last||Date.now()-last<IDLE_RETURN_MS)return false;
 if(editId!==null||recipeViewer||recipeBulkMode||document.querySelector('[aria-modal=true]'))return false;
 if([...document.querySelectorAll('textarea,input[type=text],input[type=search]')].some(el=>el.getClientRects().length&&el.value))return false;
 if(showTop&&!groceryTabActive&&!allMealsActive&&!aiTabActive)return false;
 showTop=true;groceryTabActive=false;aiTabActive=false;allMealsActive=false;menuCat=null;activeTabMenuId=null;render();window.scrollTo(0,0);pushAppViewHistory();return true;
}
document.addEventListener('visibilitychange',()=>{if(document.hidden)markAppActive();else returnToMealsAfterIdle()});
window.addEventListener('pagehide',markAppActive);
{let tick=0;for(const type of ['pointerdown','keydown','scroll'])window.addEventListener(type,()=>{const now=Date.now();if(now-tick>30000){tick=now;markAppActive()}},{passive:true,capture:true});markAppActive()}
const displaySectionKey='mrDisplaySectionV1',displaySectionMs=5*60*1000;
function displaySectionLoad(){try{const saved=JSON.parse(localStorage.getItem(displaySectionKey)||'null');if(saved&&saved.key&&Date.now()-saved.at<displaySectionMs)return saved.key}catch(_){}return null}
function displaySectionSave(key){try{if(key)localStorage.setItem(displaySectionKey,JSON.stringify({key,at:Date.now()}));else localStorage.removeItem(displaySectionKey)}catch(_){}}
function displaySectionsApplyExpiry(){const live=displaySectionLoad();for(const open of document.querySelectorAll('.settings-subgroup[open]'))if(open.dataset.displaySection!==live)open.open=false}
function displaySubgroups(parent){
 const remembered=displaySectionLoad(),list=[],subs={};
 for(const [key,title,hasSwitch] of [['general','General',false],['cards','Meal cards',false],['make','Recipe to-dos',true],['groceries','Groceries',false]]){
  const details=document.createElement('details');details.className='settings-subgroup';details.dataset.displaySection=key;
  const summary=document.createElement('summary'),arrow=document.createElementNS('http://www.w3.org/2000/svg','svg');arrow.setAttribute('class','settings-subarrow');arrow.setAttribute('viewBox','0 0 24 24');arrow.setAttribute('aria-hidden','true');arrow.innerHTML='<path d="m9 6 6 6-6 6" stroke-linecap="round" stroke-linejoin="round"/>';
  const name=document.createElement('span');name.className='settings-subname';name.textContent=title;const status=document.createElement('span');status.className='settings-substatus';
  summary.append(arrow,name,status);
  const content=document.createElement('div');content.className='settings-group-content settings-subgroup-content';
  details.append(summary,content);details.open=remembered===key;
  details.addEventListener('toggle',()=>{if(details.open){for(const other of list)if(other!==details&&other.open)other.open=false;displaySectionSave(key)}else if(displaySectionLoad()===key)displaySectionSave(null)});
  list.push(details);subs[key]={details,content,status,hasSwitch};parent.append(details);
 }
 subs.refresh=()=>{for(const key of ['make']){const sub=subs[key],master=sub.content.querySelector('input[type=checkbox]');sub.status.textContent=master&&!master.checked?'Off':''}};
 parent.addEventListener('change',()=>subs.refresh());
 parent.addEventListener('click',()=>{const open=displaySectionLoad();if(open)displaySectionSave(open)});
 return subs;
}
function makeSettingsGroup(key,title){
  const details=document.createElement('details');details.className='settings-group';details.dataset.settingsGroup=key;
  const summary=document.createElement('summary');summary.textContent=title;
  const chevron=document.createElementNS('http://www.w3.org/2000/svg','svg');
  chevron.setAttribute('class','settings-chevron');
  chevron.setAttribute('viewBox','0 0 24 24');
  chevron.setAttribute('aria-hidden','true');
  chevron.innerHTML='<path d="m6 9 6 6 6-6" stroke-linecap="round" stroke-linejoin="round"/>';
  summary.append(chevron);
  const content=document.createElement('div');content.className='settings-group-content';
  details.append(summary,content);return {details,content};
}
// Short settings groups stay open rather than requiring an extra chevron.
function settingsFlatGroup(title){
 const wrap=document.createElement('div');wrap.className='settings-flat-group';
 const heading=document.createElement('strong');heading.textContent=title;
 const body=document.createElement('div');body.className='settings-flat-content';
 wrap.append(heading,body);return {wrap,body};
}
function decoratePreferenceSwitches(root=document){
 for(const label of root.querySelectorAll('.settings-display-option')){for(const node of [...label.childNodes])if(node.nodeType===Node.TEXT_NODE&&node.textContent.trim()){const text=document.createElement('span');text.className='settings-display-option-copy';node.replaceWith(text);text.append(node)}}

 for(const input of root.querySelectorAll('input.preference-switch')){if(input.parentElement?.classList.contains('preference-switch-control'))continue;const wrap=document.createElement('span');wrap.className='preference-switch-control';input.before(wrap);const track=document.createElement('span');track.className='preference-switch-track';track.setAttribute('aria-hidden','true');const thumb=document.createElement('span');thumb.className='preference-switch-thumb';track.append(thumb);wrap.append(input,track)}
}
function populateCookedDateSetting(parent){
 const label=document.createElement('label');label.className='settings-display-option';
 const check=document.createElement('input');check.type='checkbox';check.setAttribute('role','switch');check.className='preference-switch';check.checked=showLastCooked;
 check.onchange=()=>{showLastCooked=check.checked;saveLastCookedVisibility();renderList()};
 label.append(check,document.createTextNode('Show last cooked dates'));parent.append(label);
}
function populateTimeSettings(parent){
 for(const [field,title] of [['cooking','Show cooking times'],['marinate','Show marinade time']]){
  const label=document.createElement('label');label.className='settings-display-option';
  const check=document.createElement('input');check.type='checkbox';check.setAttribute('role','switch');check.className='preference-switch';
  check.checked=timeDisplayPrefs[showTop?(allMealsActive?'all':'top'):'category'][field];
  check.onchange=()=>{timeDisplayPrefs[showTop?(allMealsActive?'all':'top'):'category'][field]=check.checked;saveTimeDisplayPrefs();renderList()};
  label.append(check,document.createTextNode(title));parent.append(label);
 }
}
function makeSettingsFooter(){
 const footer=document.createElement('div');footer.className='settings-footer';
 const save=document.createElement('button');save.type='button';
 setIconButton(save,'save','Save settings');
 save.onclick=async()=>{await finishSettings('save');render()};
 const cancel=document.createElement('button');cancel.type='button';
 setIconButton(cancel,'cancel','Cancel settings');
 cancel.onclick=async()=>{await finishSettings('cancel');render()};
 footer.append(save,cancel);return footer;
}
// The cart is a temporary tab, not a new meal plan or a popup.

function navigateToOverviewPlan(planId){loadMealPlan(planId);window.scrollTo({top:0,behavior:'instant'})}
function navigateToOverviewMeal(planId,mealId){
 // Open the selected meal inside its group, rather than returning to My Meal Plan.
 const meal=meals.find(m=>String(m.id)===String(mealId));
 if(!meal)return;
 loadMealPlan(planId);
 openMasterCategories(meal.cat);

}
function addOverviewHomeButton(){
 if(!showTop||!(groceryTabActive||allMealsActive))return;
 const b=document.createElement('button');b.type='button';b.className='smallbtn add-meal-floating overview-home-fab';b.title='Return to Meals';b.setAttribute('aria-label',b.title);
 b.innerHTML='<svg viewBox="0 0 24 24" aria-hidden="true" style="width:27px;height:27px;fill:none;stroke:currentColor;stroke-width:1.8;stroke-linejoin:round"><path d="M3 10.2 12 3l9 7.2V21h-6.5v-7h-5v7H3z"/></svg>';
 b.onclick=()=>{groceryTabActive=false,aiTabActive=false;allMealsActive=false;renderList()};document.body.append(b);
}
let overviewWeekOffset=0,rotationWeekOffset=0,weekSelectorId=0;
function weekSelector(offset,onChange){
 const row=document.createElement('div');row.className='week-selector';row.setAttribute('role','radiogroup');row.setAttribute('aria-label','Displayed week');const name='displayed-week-'+(++weekSelectorId);
 for(const [value,text]of [[0,'This week'],[1,'Next week']]){const label=document.createElement('label'),input=document.createElement('input');input.type='radio';input.name=name;input.value=value;input.checked=offset===value;input.onchange=()=>{if(!input.checked)return;const focused=document.activeElement===input;onChange(value);if(focused)document.querySelector((row.classList.contains('rotation-week-controls')?'.rotation-week-controls':'.overview-week-sticky')+' input[value="'+value+'"]')?.focus({preventScroll:true})};label.append(input,document.createTextNode(text));row.append(label)}return row;
}
function rotationWeekControls(){
 const controls=weekSelector(rotationWeekOffset,async value=>{if(!await confirmServingLeave()){renderList({readOnly:true});return}rotationWeekOffset=value;renderList({readOnly:true})});controls.classList.add('rotation-week-controls');
 const start=document.createElement('button');start.type='button';start.className='start-week-text';start.textContent='Start next week →';start.setAttribute('aria-label','Start next week');start.onclick=async()=>{if(await confirmServingLeave())openStartNextWeek()};if(startNextWeekDue())start.classList.add('start-week-due');
 // Issue #130: outside the due window (or once next week is started) show a quiet, non-interactive label instead.
 if(!startWeekPlanIds().length){return controls}
 controls.append(start);return controls;
}
function appendWeekdayDate(heading,date){
 const label=document.createElement('small');label.className='weekday-date';label.textContent=' · '+date.toLocaleDateString(undefined,{month:'short',day:'numeric'});heading.append(label);
}
// The displayed week always begins on the chosen start weekday: a stored start earlier than that (e.g. after the
// start weekday was changed mid-week) moves forward to the next start weekday, so dates run in order.
// Changing the start weekday re-dates the displayed week's meals (and their carried prep reminders) into the new
// week, in either direction, so dates keep running in order. Dates outside the old displayed week are untouched.
function realignPlanWeeks(oldStarts){
 // Callers save the active plan BEFORE changing startWeekday, so the calendar still holds the old dates here.
 for(const plan of mealPlans){
  const old=oldStarts.get(plan.id),start=mealPlanWeekStart(plan);if(!old||!plan.rotationCalendar?.occurrences||cookingLocalDate(old)===cookingLocalDate(start))continue;
  const end=new Date(old);end.setDate(end.getDate()+6);const lo=cookingLocalDate(old),hi=cookingLocalDate(end);
  const entries=getDisplayedWeekdayMealsForPlan(plan.id===activePlanId?{...plan,weekdayCategories,weekdayMealOverrides}:plan);
  for(const entry of entries){const key=rotationOccurrenceKey({...entry,planId:plan.id}),current=plan.rotationCalendar.occurrences[key];if(!current||current<lo||current>hi)continue;const target=cookingDateInWeek(entry.day,start);if(target)copyOccurrenceDate(plan,entry,cookingLocalDate(target),true,true)}
 }
 saveActiveMealPlan();
}
function mealPlanWeekStart(plan){const raw=parseCookingLocalDate(plan.mealPlanWeekStartV1)||parseCookingLocalDate(plan.rotationCalendar?.weekStart)||cookingPlanningWeekStart(),start=cookingWeekdays.indexOf(startWeekday),date=new Date(raw);date.setDate(date.getDate()+(((start<0?1:start)-date.getDay()+7)%7));return date}
function carryRepairedPendingTasks(plan,key,oldDate,date){
 if(Array.isArray(plan.makeAheadPending))plan.makeAheadPending=plan.makeAheadPending.map(item=>{try{const parts=JSON.parse(item.key);if(parts[0]!==key||parts[1]!==oldDate||parts[2]==='preview'||item.scheduled!==oldDate||!item.task)return item;parts[1]=date;return {...item,key:JSON.stringify(parts),scheduled:date,due:cookingLocalDate(makeAheadDueDate(parseCookingLocalDate(date),item.task))}}catch(_){return item}});
}
function copyOccurrenceDate(plan,entry,date,carry=true,repairPending=false){
 const calendar=plan.rotationCalendar,key=rotationOccurrenceKey({...entry,planId:plan.id}),oldDate=calendar.occurrences[key],oldSideKey=simpleSideOccurrenceKey(plan,entry,calendar);if(oldDate===date)return;
 const sides=plan.simpleSideOccurrences?.[oldSideKey];calendar.occurrences[key]=date;calendar.slots[rotationCalendarSlot(entry)]=date;if(!calendar.assignedOn[key]||calendar.assignedOn[key]>date)calendar.assignedOn[key]=date;if(!calendar.assignedAt[key])calendar.assignedAt[key]=new Date().toISOString();
 if(sides&&carry)plan.simpleSideOccurrences={...(plan.simpleSideOccurrences||{}),[simpleSideOccurrenceKey(plan,entry,calendar)]:copySimpleSides(sides)};
 if(carry&&plan.servingSidesV1?.[oldSideKey]){const nextKey=simpleSideOccurrenceKey(plan,entry,calendar);if(!Object.hasOwn(plan.servingSidesV1,nextKey))plan.servingSidesV1[nextKey]=JSON.parse(JSON.stringify(plan.servingSidesV1[oldSideKey]))}
 if(carry)for(const [taskKey,value]of Object.entries(plan.makeAheadChecks||{})){try{const parts=JSON.parse(taskKey);if(parts[0]===key&&parts[1]===oldDate){parts[1]=date;plan.makeAheadChecks[JSON.stringify(parts)]=value}}catch(e){}}
 if(repairPending)carryRepairedPendingTasks(plan,key,oldDate,date);
}
function stableGrocerySource(source){const token=JSON.parse(source.id);return JSON.stringify([source.planId,source.day,source.cat,String(source.mealId),source.parentId||'',source.simpleSideId||'',token[1],token[2]])}
function carryDatedGroceryChecks(before,retained){
 const old=new Map([...before.values()].map(item=>[stableGrocerySource(item.source),item])),aliases=new Map(),wording=groceryTextOverrides();
 for(const source of getGroceryContributions(true)){if(retained){const plan=mealPlans.find(p=>p.id===source.planId),entry=plan&&getDisplayedWeekdayMealsForPlan(plan).find(e=>e.day===source.day&&e.cat===source.cat&&String(e.meal.id)===String(source.mealId));if(!entry||!retained.has(rotationOccurrenceKey({...entry,planId:plan.id})))continue;}let item=old.get(stableGrocerySource(source));if(!item&&retained)item=[...before.values()].find(item=>{const a=JSON.parse(stableGrocerySource(item.source)),b=JSON.parse(stableGrocerySource(source));a.splice(2,1);b.splice(2,1);return JSON.stringify(a)===JSON.stringify(b)});if(!item)continue;aliases.set(item.source.id,source.id);groceryOccurrenceChecks.checks[source.id]=item.checked;if(item.amount)(groceryOccurrenceChecks.quantities??={})[source.id]={...item.amount}}
 for(const [key,record]of Object.entries({...wording})){let ids;try{ids=JSON.parse(key)}catch(_){continue}if(!Array.isArray(ids)||!ids.every(id=>aliases.has(id)))continue;const next=JSON.stringify(ids.map(id=>aliases.get(id)).sort());if(next!==key&&!Object.hasOwn(wording,next))wording[next]=record}if(aliases.size)localStorage.setItem(GROCERY_TEXT_OVERRIDES_KEY,JSON.stringify(wording));
 saveGroceryOccurrenceChecks();
}
// Optional plan-owned future choices and ordered assignment sequences. They travel
// through the existing plan backup/history, without changing the current week.
function sequenceGroup(id){const identities=readGroupIdentities();return cats.find(cat=>(identities[cat]||cat)===id)}
// v448: a one-time meal (id 'once-...', e.g. Leftovers) is never in the recipe library and needs no group, so a saved
// next-week choice for one is valid (it used to show 'needs a replacement' and block Start next week).
function sequenceProblem(plan){for(const choice of Object.values(plan.pendingNextWeekV1?.choices||{})){if(String(choice.mealId||'').startsWith('once-'))continue;if(choice.provenance!=='automatic'&&(choice.groupId!=='@day'&&!sequenceGroup(choice.groupId)||!meals.some(m=>String(m.id)===choice.mealId)))return 'A saved next-week meal or group needs a replacement.'}for(const seq of Object.values(plan.alternatingGroupsV1||{}))for(const id of seq.groups){const cat=sequenceGroup(id);if(!cat||!groupUsesRotation(cat)||!automaticRecipeCandidates(cat).length)return 'Alternating group '+(cat||'deleted group')+' needs a replacement with eligible recipes.'}return ''}
// Balanced day groups (2026-11-19): each of a day's groups gets turns in proportion to its
// distinct Regulars (a recipe shared by two of the day's groups counts once, split between them),
// with every group getting at least 1 in 4 of that day's meals. Smooth weighted round-robin keeps
// turns spread out; credits live on the day's sequence record (seq.credits) so Undo/backups carry them.
function sequenceGroupShares(plan,seq){
 const groups=seq.groups.map(id=>({id,cat:sequenceGroup(id)})).filter(g=>g.cat&&groupUsesRotation(g.cat));
 const pools=groups.map(g=>automaticRecipeCandidates(g.cat,[],meals,plan)),owners=new Map();
 pools.forEach((pool,i)=>{for(const m of pool){const key=sharedRecipeIdentity(m);if(!owners.has(key))owners.set(key,new Set());owners.get(key).add(i)}});
 const weight=groups.map(()=>0);for(const set of owners.values())for(const i of set)weight[i]+=1/set.size;
 const live=groups.map((g,i)=>({...g,w:weight[i]})).filter(g=>g.w>0);if(!live.length)return [];
 const min=Math.min(.25,1/live.length),fixed=new Set();let shares;
 for(;;){const free=live.filter(g=>!fixed.has(g.id)),rest=1-fixed.size*min,total=free.reduce((t,g)=>t+g.w,0);
  shares=new Map(live.map(g=>[g.id,fixed.has(g.id)?min:rest*g.w/total]));const low=free.filter(g=>shares.get(g.id)<min-1e-9);if(!low.length||low.length===free.length)break;for(const g of low)fixed.add(g.id)}
 return live.map(g=>({id:g.id,cat:g.cat,share:shares.get(g.id)}));
}
function nextSequenceTurn(plan,seq){
 const shares=sequenceGroupShares(plan,seq);if(!shares.length)return null;const forced=shares.find(g=>g.id===seq.forceNext);
 const prior=seq.credits&&typeof seq.credits==='object'?seq.credits:{},credits={};for(const g of shares)credits[g.id]=(Number.isFinite(prior[g.id])?prior[g.id]:0)+g.share;
 const current=seq.groups[seq.position%seq.groups.length];let pick=null;
 if(forced)pick=forced;else for(const g of shares){if(!pick||credits[g.id]>credits[pick.id]+1e-9||Math.abs(credits[g.id]-credits[pick.id])<=1e-9&&pick.id===current&&g.id!==current)pick=g}
 credits[pick.id]-=1;for(const id of Object.keys(credits))credits[id]=Math.round(credits[id]*1e6)/1e6;
 return {index:seq.groups.indexOf(pick.id),credits};
}
// "Use next <Group> meal" (2026-11-19). The day's other groups, active first; empty unless 2+ usable groups.
function dayGroupChoices(plan,day,active){const seq=Object.values(plan?.alternatingGroupsV1||{}).find(s=>s.day===day);if(!seq)return [];const groups=sequenceGroupShares(plan,seq).map(g=>g.cat);return groups.length>1&&groups.includes(active)?[active,...groups.filter(g=>g!==active)]:[]}
// This week: make another of the day's groups active now; it takes that group's turn (its credit is
// charged and the replaced group's refunded) and the slot fills with that group's next recipe.
function switchDayGroupThisWeek(day,toCat){servingTransaction(()=>switchDayGroupMutate(day,toCat))}
function switchDayGroupMutate(day,toCat){{
 const plan=mealPlans.find(p=>p.id===activePlanId),seq=Object.values(plan.alternatingGroupsV1||{}).find(s=>s.day===day),fromId=seq.groups[seq.position],old=sequenceGroup(fromId),to=groupIdentity(toCat,true);if(!seq.groups.includes(to)||old===toCat)return;
 seq.position=seq.groups.indexOf(to);seq.credits={...(seq.credits||{})};seq.credits[fromId]=(seq.credits[fromId]||0)+1;seq.credits[to]=(seq.credits[to]||0)-1;
 for(const field of ['weekdayMealOverrides','cycleSlotChoices','cycleRetainedSlots'])for(const cat of [old,toCat])if(plan[field])delete plan[field][weekdaySlotKey(day,cat)];
 clearTemporarySlot(plan,day,old);plan.weekdayCategories[day]=(plan.weekdayCategories[day]||[]).map(g=>g===old?toCat:g);weekdayCategories=JSON.parse(JSON.stringify(plan.weekdayCategories));weekdayMealOverrides={...plan.weekdayMealOverrides};
}}
// Next week: the next Start next week gives this day to that group (shown at once in the Next week view).
function forceDayGroupNextWeek(day,toCat){servingTransaction(()=>forceDayGroupMutate(day,toCat))}
function forceDayGroupMutate(day,toCat){{
 const plan=mealPlans.find(p=>p.id===activePlanId),seq=Object.values(plan.alternatingGroupsV1||{}).find(s=>s.day===day),to=groupIdentity(toCat,true);if(!seq.groups.includes(to))return;seq.forceNext=to;
 if(plan.pendingNextWeekV1?.choices)for(const [key,choice]of Object.entries(plan.pendingNextWeekV1.choices))if(choice.day===day)delete plan.pendingNextWeekV1.choices[key];
}}
/* O5 (v777): run a schedule change on throwaway copies to see which meal it gives; nothing is saved or drawn */
function chooserDryRun(run){
 const saved={meals,mealPlans,weekdayCategories,weekdayMealOverrides,weekdayRecipeFilters,pinnedCats};allocationPreviewDepth++;
 try{meals=JSON.parse(JSON.stringify(meals));mealPlans=JSON.parse(JSON.stringify(mealPlans));weekdayCategories=JSON.parse(JSON.stringify(weekdayCategories));weekdayMealOverrides={...weekdayMealOverrides};weekdayRecipeFilters=JSON.parse(JSON.stringify(weekdayRecipeFilters));pinnedCats=[...pinnedCats];const found=run();return found?saved.meals.find(m=>String(m.id)===String(found.id))||found:null}
 catch(_){return null}
 finally{allocationPreviewDepth--;meals=saved.meals;mealPlans=saved.mealPlans;weekdayCategories=saved.weekdayCategories;weekdayMealOverrides=saved.weekdayMealOverrides;weekdayRecipeFilters=saved.weekdayRecipeFilters;pinnedCats=saved.pinnedCats}
}
function dayGroupSwitchPreview(planId,week,day,cat){return chooserDryRun(()=>{
 if(week){forceDayGroupMutate(day,cat);return previewMealPlanAdvanceRun(null,null,planId)?.entries.find(e=>e.day===day&&e.cat===cat&&e.linkedTo==null)?.meal||null}
 switchDayGroupMutate(day,cat);return getDisplayedWeekdayMealsForPlan(mealPlans.find(p=>p.id===activePlanId)).find(e=>e.day===day&&e.cat===cat&&e.linkedTo==null)?.meal||null;
})}
/* O3 (v766): Swap with another day. This week: the two meals change days for this week only (no change to the rotation order or the saved
   schedule); each keeps its sides, scale, grocery checks, cooking progress and make-ahead reminders, re-timed to its new day.
   Next week: two saved next-week choices. A meal can also move to an empty day (its old day becomes empty). */
function swapSlotDate(plan,entry,day,cat){if(entry)return cookingLocalDate(scheduledOccurrenceDate({...entry,planId:plan.id},plan.rotationCalendar));const rec=weekSchedule(plan).slots[temporarySlotKey(day,cat)]||weekSchedule(plan).slots[temporarySlotKey(day,null)];return rec?.scheduledDate||cookingLocalDate(cookingDateInWeek(day,mealPlanWeekStart(plan)))}
function swapSlotOk(plan,day,cat,week){return cat==='@day'?!week&&!swapDayGroups(plan,day).length:!!cat&&cats.includes(cat)&&!pairedMainGroup(plan,day,cat)}
function swapSourceOk(plan,meal,day,cat,week){return !!meal&&!meal.deletedRecipe&&!(week&&meal.temporaryMeal)&&swapSlotOk(plan,day,cat,week)}
function swapDayGroups(plan,day){const raw=plan.weekdayCategories?.[day];return (Array.isArray(raw)?raw:[raw]).filter(c=>cats.includes(c)&&!pairedMainGroup(plan,day,c))}
/* O18 (v770): a day with no meal group is one day-level slot ('@day', its occasional meal). In a group slot an occasional meal is not swappable. */
function swapMainEntry(entries,day,cat){return entries.find(e=>e.day===day&&e.linkedTo==null&&(cat==='@day'?e.occasional:e.cat===cat))}
function weekSwapTargets(planId,day,cat,mealId,week){
 const real=mealPlans.find(p=>p.id===planId);if(!real)return [];const source=week?previewMealPlanAdvance(null,null,planId):null,plan=week?source.plan:{...real,weekdayCategories,weekdayMealOverrides,weekdayRecipeFilters},entries=week?source.entries:recipePlanEntries(planId);
 if(!swapDayGroups(plan,day).length)cat='@day';const own=swapMainEntry(entries,day,cat)||null,fromEmpty=mealId==null;
 if(!swapSlotOk(plan,day,cat,week)||(fromEmpty?own:!own||String(own.meal.id)!==String(mealId)||!swapSourceOk(plan,own.meal,day,cat,week)||own.occasional&&cat!=='@day'))return [];
 /* S126 (v770): the list always shows every day; the day it was opened from, and anything that cannot swap, show muted */
 const out=[];for(const d of orderedDays()){const groups=swapDayGroups(plan,d),slots=groups.length?groups:['@day'];
  for(const c of slots){const e=swapMainEntry(entries,d,c)||null,ok=d!==day&&swapSlotOk(plan,d,c,week)&&(!e||swapSourceOk(plan,e.meal,d,c,week)&&!(e.occasional&&c!=='@day'))&&!(c==='@day'&&own?.meal.temporaryMeal)&&!(cat==='@day'&&e?.meal.temporaryMeal);out.push({day:d,cat:c,entry:e,many:slots.length>1,disabled:!ok})}}
 return out.some(t=>!t.disabled)?out:[];
}
function swapNextWeekMeals(planId,a,b){servingTransaction(()=>{
 const real=mealPlans.find(p=>p.id===planId),source=previewMealPlanAdvance(null,null,planId),main=s=>source.entries.find(e=>e.day===s.day&&e.cat===s.cat&&e.linkedTo==null&&!e.occasional);
 const ea=main(a),eb=main(b);if(!ea||String(ea.meal.id)!==String(a.entry.meal.id)||String(eb?.meal.id??'')!==String(b.entry?.meal.id??''))throw Error('Next week changed. Reopen Change meal.');
 const pending=real.pendingNextWeekV1?.week===source.plan.mealPlanWeekStartV1?real.pendingNextWeekV1:{version:1,week:source.plan.mealPlanWeekStartV1,choices:{}};
 const choice=(s,meal,empty=false)=>({day:s.day,groupId:groupIdentity(s.cat,true),mealId:String(meal.id),provenance:'manual',empty});
 pending.choices[pendingChoiceKey(a.day,a.cat)]=eb?choice(a,eb.meal):choice(a,ea.meal,true);pending.choices[pendingChoiceKey(b.day,b.cat)]=choice(b,ea.meal);real.pendingNextWeekV1=pending;
})}
function swapWeekMeals(planId,a,b){servingTransaction(()=>{
 const plan=mealPlans.find(p=>p.id===planId);if(!plan||planId!==activePlanId)throw Error('This week changed. Reopen Change meal.');stabilizeAutomaticWeekSlots();
 const base=recipePlanEntries(planId),main=s=>swapMainEntry(base,s.day,s.cat);
 const ea=main(a),eb=main(b);if(!ea||String(ea.meal.id)!==String(a.entry.meal.id)||String(eb?.meal.id??'')!==String(b.entry?.meal.id??''))throw Error('This week changed. Reopen Change meal.');
 const dates={a:swapSlotDate(plan,ea,a.day,a.cat),b:swapSlotDate(plan,eb,b.day,b.cat)};
 // What travels: the main meal and any recipe linked to it that day. Recorded before anything changes.
 const moves=[[ea,b,dates.b],[eb,a,dates.a]].filter(([e])=>e).map(([e,to,date])=>({from:e,to,date,items:base.filter(x=>x.day===e.day&&(x===e||x.linkedTo!=null&&String(x.linkedTo)===String(e.meal.id))).map(x=>({entry:x,rot:rotationOccurrenceKey({...x,planId}),side:simpleSideOccurrenceKey(plan,x),date:swapSlotDate(plan,x,x.day,x.cat)}))}));
 const ids=new Set(moves.map(m=>String(m.from.meal.id))),onceRecord=e=>e.meal.temporaryMeal?JSON.parse(JSON.stringify(weekSchedule(plan).slots[temporarySlotKey(e.day,e.cat)]||{kind:'once',meal:e.meal})):null;
 const onceA=onceRecord(ea),onceB=eb&&onceRecord(eb),pinA=pinnedSwapFor(plan,a.day,a.cat,eb?eb.meal:{id:''},false,{}),pinB=eb?pinnedSwapFor(plan,b.day,b.cat,ea.meal,false,{}):null;
 const groceries=new Map(),gkey=(m,s)=>{const token=JSON.parse(s.id);return JSON.stringify([m.to.day,String(s.mealId),String(s.parentId||''),String(s.simpleSideId||''),token[1],token[2]])};
 for(const {source}of captureGroceryCheckStates(true).values())for(const m of moves)if(String(source.planId)===String(planId)&&source.day===m.from.day&&m.items.some(i=>String(i.entry.meal.id)===String(source.mealId)&&String(i.entry.linkedTo??'')===String(source.parentId||'')))groceries.set(gkey(m,source),{checked:grocerySourceChecked(source),amount:groceryCheckedAmount(source)});
 const place=(slot,entry,once)=>{if(slot.cat==='@day'){/* O18: this week only; restorePinnedClears gives the day its own meal back when the week rolls forward */const prev=plan.occasionalMeals?.[slot.day];if(!Object.hasOwn(plan.occasionalSwapsV1||{},slot.day))plan.occasionalSwapsV1={...(plan.occasionalSwapsV1||{}),[slot.day]:prev==null?null:String(prev)};clearMealDestinationEmpty(plan,slot.day,null,true);const next={...(plan.occasionalMeals||{})};if(entry)next[slot.day]=String(entry.meal.id);else delete next[slot.day];plan.occasionalMeals=next;return}
  const key=weekdaySlotKey(slot.day,slot.cat),old=plan.cycleSlotChoices?.[key],deferred=(old?.deferredMealIds||[]).filter(id=>!ids.has(String(id)));
  clearMealDestinationEmpty(plan,slot.day,slot.cat);clearTemporarySlot(plan,slot.day,slot.cat);
  if(!entry||once){clearWeekdayOverride(slot.day,slot.cat);if(plan.cycleRetainedSlots)delete plan.cycleRetainedSlots[key];plan.cycleSlotChoices={...plan.cycleSlotChoices,[key]:{mealId:'',parentId:'',empty:true,blockedParents:[],swapVacatedV1:true}};if(once)editableWeekSchedule(plan).slots[temporarySlotKey(slot.day,slot.cat)]=once;return}
  const id=String(entry.meal.id);setWeekdayOverride(slot.day,slot.cat,id);plan.cycleRetainedSlots={...plan.cycleRetainedSlots,[key]:id};
  plan.cycleSlotChoices={...plan.cycleSlotChoices,[key]:{mealId:id,parentId:'',retain:true,substitution:true,...(deferred.length?{deferredMealIds:deferred}:{}),blockedParents:[],swappedV1:true,...(isBuiltinSides(slot.cat)?{sideSelection:'manual'}:{})}};
 };
 place(b,ea,onceA);place(a,eb,onceB);recordPinnedSwap(plan,a.day,a.cat,eb?eb.meal:{id:''},pinA);if(eb)recordPinnedSwap(plan,b.day,b.cat,ea.meal,pinB);
 if(plan.id===activePlanId)plan.weekdayMealOverrides={...weekdayMealOverrides};
 // Re-key each moved occurrence's saved data to its new day and date.
 const after=getDisplayedWeekdayMealsForPlan({...plan,weekdayCategories,weekdayMealOverrides,weekdayRecipeFilters}),cal=plan.rotationCalendar,writes=[];
 for(const m of moves)for(const item of m.items){const now=after.find(e=>e.day===m.to.day&&String(e.meal.id)===String(item.entry.meal.id)&&String(e.linkedTo??'')===String(item.entry.linkedTo??''));if(!now)continue;
  const rot=rotationOccurrenceKey({...now,planId}),pick=(o,k)=>o&&Object.hasOwn(o,k)?o[k]:undefined;
  writes.push({item,now,rot,date:m.date,cal:cal?{assignedAt:pick(cal.assignedAt,item.rot)}:null,sides:pick(plan.simpleSideOccurrences,item.side),serving:pick(plan.servingSidesV1,item.side),
   checks:Object.entries(plan.makeAheadChecks||{}).filter(([k])=>{try{const p=JSON.parse(k);return p[0]===item.rot&&p[1]===item.date}catch(e){return false}}),
   sessions:Object.entries(cookingSessions.occurrences).filter(([,v])=>v?.context&&(!v.context.scaleDate||v.context.scaleDate===item.date)&&String(v.context.planId)===String(planId)&&v.context.day===item.entry.day&&String(v.context.mealId)===String(item.entry.meal.id)&&String(v.context.parentId||'')===String(item.entry.linkedTo??'')),
   scales:Object.entries(occurrenceScales.occurrences).filter(([,v])=>v?.context&&(!v.context.scaleDate||v.context.scaleDate===item.date)&&String(v.context.planId)===String(planId)&&v.context.day===item.entry.day&&String(v.context.mealId)===String(item.entry.meal.id)&&String(v.context.parentId||'')===String(item.entry.linkedTo??''))})}
 for(const w of writes){if(cal)for(const f of ['occurrences','assignedOn','assignedAt'])if(cal[f])delete cal[f][w.item.rot];if(plan.simpleSideOccurrences)delete plan.simpleSideOccurrences[w.item.side];if(plan.servingSidesV1)delete plan.servingSidesV1[w.item.side];for(const [k]of w.checks)delete plan.makeAheadChecks[k];for(const [k]of w.sessions)delete cookingSessions.occurrences[k];for(const [k]of w.scales)delete occurrenceScales.occurrences[k]}
 for(const w of writes){
  if(cal?.occurrences){cal.occurrences[w.rot]=w.date;if(cal.assignedOn)cal.assignedOn[w.rot]=w.date;if(cal.assignedAt)cal.assignedAt[w.rot]=w.cal.assignedAt||new Date().toISOString()}
  const side=simpleSideOccurrenceKey(plan,w.now);if(w.sides!==undefined)plan.simpleSideOccurrences={...(plan.simpleSideOccurrences||{}),[side]:w.sides};if(w.serving!==undefined)plan.servingSidesV1={...(plan.servingSidesV1||{}),[side]:w.serving};
  for(const [k,v]of w.checks){const p=JSON.parse(k);p[0]=w.rot;p[1]=w.date;plan.makeAheadChecks[JSON.stringify(p)]=v}
  if(Array.isArray(plan.makeAheadPending))plan.makeAheadPending=plan.makeAheadPending.map(t=>{try{const p=JSON.parse(t.key);if(p[0]!==w.item.rot||p[1]!==w.item.date||p[2]==='preview')return t;p[0]=w.rot;p[1]=w.date;return {...t,key:JSON.stringify(p),scheduled:w.date,...(t.task?{due:cookingLocalDate(makeAheadDueDate(parseCookingLocalDate(w.date),t.task))}:{})}}catch(e){return t}});
  const move=v=>{const context={...v.context,day:w.now.day,cat:w.now.cat};if(context.scaleDate)context.scaleDate=w.date;if(context.scaleGroupId)context.scaleGroupId=groupIdentity(w.now.cat,true);return {...v,context}};
  for(const [,v]of w.sessions){const n=move(v);cookingSessions.occurrences[cookingOccurrenceKey(n.context)]=n}
  for(const [,v]of w.scales){const n=move(v);occurrenceScales.occurrences[scaleOccurrenceKey(n.context)]=n}
 }
 writeCookingSessions(cookingSessions);writeOccurrenceScales(occurrenceScales);
 for(const source of getGroceryContributions(true))for(const m of moves){if(String(source.planId)!==String(planId)||source.day!==m.to.day)continue;const saved=groceries.get(gkey(m,source));if(!saved)continue;groceryOccurrenceChecks.checks[source.id]=saved.checked;if(saved.amount&&source.quantity)(groceryOccurrenceChecks.quantities??={})[source.id]={...saved.amount};else if(groceryOccurrenceChecks.quantities)delete groceryOccurrenceChecks.quantities[source.id]}
 saveGroceryOccurrenceChecks();
})}
/* O5 (v777): one swap step and one row look, used by the Swap sheet and the Change meal 'Swap day' tab */
function applyWeekSwap(planId,day,cat,meal,week,t,done){if(activePlanId!==planId||rotationWeekOffset!==week||!meal&&!t.entry)return;const own={day,cat,entry:meal?{meal}:null},[a,to]=meal?[own,t]:[t,own];if(week)swapNextWeekMeals(planId,a,to);else swapWeekMeals(planId,a,to);expandedPlanCards.clear();done?.();renderList({readOnly:true});showServingUndoToast(meal&&t.entry?'Meals swapped':(meal||t.entry.meal).name+' moved to '+to.day)}
function openWeekSwapPicker(planId,day,cat,meal,week,done){
 const targets=weekSwapTargets(planId,day,cat,meal?meal.id:null,week);if(!targets.length)return;
 const dialog=compactMealDialog('Swap with another day',meal?'Swap '+meal.name+' with another day':'Move a meal to '+day,{sheet:true});dialog.box.classList.add('meal-options-compact','week-swap-dialog');
 for(const t of targets)decorateWeekSwapRow(compactMealButton(dialog,'',()=>applyWeekSwap(planId,day,cat,meal,week,t,done)),t);
 dialog.box.querySelector('.week-swap-row')?.focus({preventScroll:true});
}
function decorateWeekSwapRow(b,t){
  b.classList.add('meal-option-row','week-swap-row');b.style.background=colorForDay(t.day);b.style.borderColor=colorForDay(t.day);const label=document.createElement('strong');label.textContent=t.day+(t.many?' · '+t.cat:'');const name=document.createElement('span');name.textContent=' · '+(t.entry?t.entry.meal.name:'empty');if(!t.entry)name.className='muted';
  /* S125 (v770, her decision 08:13): rows flush left, no check buttons (the colored row is the button) */
  const text=document.createElement('span');text.className='week-swap-text';text.append(label,name);b.append(text);b.setAttribute('aria-label','Swap with '+t.day+(t.many?' '+t.cat:'')+': '+(t.entry?t.entry.meal.name:'empty'));
  if(t.disabled){b.disabled=true;b.classList.add('week-swap-off')}return b;
}
function advanceGroupSequences(plan,retained=new Set()){
 for(const seq of Object.values(plan.alternatingGroupsV1||{})){
  const old=sequenceGroup(seq.groups[seq.position%seq.groups.length]),turn=nextSequenceTurn(plan,seq);delete seq.forceNext;if(!turn)continue;seq.position=turn.index;seq.credits=turn.credits;const cat=sequenceGroup(seq.groups[seq.position]);if(!cat||!groupUsesRotation(cat)||!automaticRecipeCandidates(cat).length)continue;
  const groups=plan.weekdayCategories[seq.day]||[];plan.weekdayCategories[seq.day]=groups.map(group=>group===old?cat:group);if(!groups.includes(old))continue;
  for(const field of ['weekdayMealOverrides','cycleSlotChoices','cycleRetainedSlots']){const prior=plan[field]?.[weekdaySlotKey(seq.day,old)];delete plan[field]?.[weekdaySlotKey(seq.day,old)];delete plan[field]?.[weekdaySlotKey(seq.day,cat)];if(prior!==undefined&&retained.has(JSON.stringify([plan.id,seq.day,old]))){plan[field]??={};plan[field][weekdaySlotKey(seq.day,cat)]=field==='cycleSlotChoices'?{...prior,retain:true,substitution:true,carried:true}:prior}}
 }
 if(plan.id===activePlanId){weekdayCategories=JSON.parse(JSON.stringify(plan.weekdayCategories));weekdayMealOverrides={...plan.weekdayMealOverrides}}
}
function pendingChoiceKey(day,cat){return JSON.stringify([day,cat?groupIdentity(cat,true):'@day'])}
function applyPendingWeek(plan,pending=plan.pendingNextWeekV1){
 if(!pending||pending.week!==plan.mealPlanWeekStartV1)return;
 for(const choice of Object.values(pending.choices||{})){
  const cat=choice.groupId==='@day'?null:sequenceGroup(choice.groupId),meal=meals.find(m=>String(m.id)===choice.mealId);if(!meal&&!choice.empty)continue;
  if(!cat&&choice.groupId!=='@day')continue;
  if(!cat){plan.occasionalMeals={...(plan.occasionalMeals||{}),[choice.day]:choice.mealId};continue}
  const key=weekdaySlotKey(choice.day,cat);if(!(plan.weekdayCategories[choice.day]||[]).includes(cat)){if(choice.provenance==='automatic')continue;plan.weekdayCategories[choice.day]=[...(plan.weekdayCategories[choice.day]||[]).filter(group=>cats.includes(group)),cat]}
  clearTemporarySlot(plan,choice.day,cat);plan.weekdayMealOverrides={...plan.weekdayMealOverrides,[key]:choice.mealId};plan.cycleRetainedSlots={...plan.cycleRetainedSlots,[key]:choice.mealId};plan.cycleSlotChoices={...plan.cycleSlotChoices,[key]:{mealId:choice.mealId,parentId:'',retain:true,substitution:choice.provenance!=='automatic',empty:!!choice.empty}};
 }
 if(plan.id===activePlanId){weekdayMealOverrides={...plan.weekdayMealOverrides};weekdayCategories=JSON.parse(JSON.stringify(plan.weekdayCategories))}
}
function savePendingSelection(change){
 const real=mealPlans.find(p=>p.id===change.planId),source=previewMealPlanAdvance(null,null,real.id),plan=source.plan;
 const cat=change.category,slot=source.entries.find(e=>e.day===change.day&&(change.occasional?e.occasional:e.cat===cat));
 if(change.destinationKey&&slot&&simpleSideOccurrenceKey(plan,slot)!==change.destinationKey)throw Error('Next week changed. Reopen the picker.');
 const pending=real.pendingNextWeekV1?.week===plan.mealPlanWeekStartV1?real.pendingNextWeekV1:{version:1,week:plan.mealPlanWeekStartV1,choices:{}};
 const key=pendingChoiceKey(change.day,cat);pending.choices[key]={day:change.day,groupId:cat?groupIdentity(cat,true):'@day',mealId:change.mealId,provenance:change.automatic?'automatic':'manual',empty:!!change.empty};
 if(change.sourceKey){const duplicate=source.entries.find(e=>simpleSideOccurrenceKey(plan,e)===change.sourceKey);if(duplicate){const replacement=futureReplacement(source,duplicate,change.mealId);pending.choices[pendingChoiceKey(duplicate.day,duplicate.cat)]={day:duplicate.day,groupId:groupIdentity(duplicate.cat,true),mealId:String(replacement.id),provenance:'automatic'}}}
 real.pendingNextWeekV1=pending;
}
function futureReplacement(source,entry,avoid){const used=new Set(source.entries.map(e=>String(e.meal.id)));const next=automaticSlotCandidates(source.plan,entry.day,entry.cat,meals,source.entries).find(m=>String(m.id)!==String(avoid)&&!used.has(String(m.id)));if(!next)throw Error('No different eligible meal is available for '+entry.day+' next week. Keep your selections or choose another meal.');return next}
function futureDuplicateInfo(plan,meal){const source=previewMealPlanAdvance(null,null,plan.id);return source.entries.filter(e=>String(e.meal.id)===String(meal.id)&&!e.linkedTo&&!e.meal.leftoversCard&&!slotPinned(source.plan,e)/* v653: a pinned slot or the Leftovers card is never swapped out as a duplicate */).map(entry=>{const saved=plan.pendingNextWeekV1?.choices?.[pendingChoiceKey(entry.day,entry.cat)];return {source,entry,provenance:saved?saved.provenance:(manualWeekdayMealChoice(source.plan,entry.day,entry.cat,entry.meal.id)?'unknown':'automatic')}})}
function replaceFutureDuplicates(plan,meal,replaceProtected=false){
 for(const {source,entry,provenance}of futureDuplicateInfo(plan,meal)){
  if(provenance!=='automatic'&&replaceProtected!==true&&!(Array.isArray(replaceProtected)&&replaceProtected.includes(pendingChoiceKey(entry.day,entry.cat))))continue;const next=futureReplacement(source,entry,meal.id),pending=plan.pendingNextWeekV1?.week===source.plan.mealPlanWeekStartV1?plan.pendingNextWeekV1:{version:1,week:source.plan.mealPlanWeekStartV1,choices:{}};
  pending.choices[pendingChoiceKey(entry.day,entry.cat)]={day:entry.day,groupId:groupIdentity(entry.cat,true),mealId:String(next.id),provenance:'automatic'};plan.pendingNextWeekV1=pending;
 }
}
function pendingCarryConflicts(plans,retained,allTabs=false){
 const conflicts=[];for(const plan of plans)for(const choice of Object.values(plan.pendingNextWeekV1?.choices||{})){
  if(choice.provenance==='automatic')continue;let cat=sequenceGroup(choice.groupId);const seq=Object.values(plan.alternatingGroupsV1||{}).find(seq=>seq.day===choice.day&&seq.groups[nextSequenceTurn(plan,seq)?.index??((seq.position+1)%seq.groups.length)]===choice.groupId);if(seq)cat=sequenceGroup(seq.groups[seq.position%seq.groups.length]);
  if(!retained.has((allTabs?plan.id+'||':'')+weekdaySlotKey(choice.day,cat)))continue;
  const outgoing=getDisplayedWeekdayMealsForPlan(plan).find(e=>e.day===choice.day&&e.cat===cat);if(outgoing&&String(outgoing.meal.id)!==choice.mealId)conflicts.push({plan,choice,outgoing});
 }return conflicts;
}
function projectedOccurrenceMultiplier(plan,entry,retainedKeys=null){const context=pendingContext(plan,entry),saved=occurrenceScales.occurrences[scaleOccurrenceKey(context)];if(saved)return saved.multiplier;return retainedKeys?.has(rotationOccurrenceKey({...entry,planId:plan.id}))?occurrenceMultiplier(cookingContext(plan.id,entry.day,entry.cat,entry.meal,entry.linkedTo)):recipeDefaultMultiplier(entry.meal.id)}
function pendingContext(plan,entry){return {...cookingContext(plan.id,entry.day,entry.cat,entry.meal,entry.linkedTo),scaleDate:cookingLocalDate(scheduledOccurrenceDate({...entry,planId:plan.id},plan.rotationCalendar))}}
function appendFutureMealActions(body,card,plan,entry){return appendSharedMealActions(body,card,plan,entry,true)}

// allTabs: false = active plan, true = every plan, array = those plan ids (issue #130 all-tabs roll).
function advanceScopePlans(allTabs){return Array.isArray(allTabs)?mealPlans.filter(plan=>allTabs.includes(plan.id)):allTabs?mealPlans:mealPlans.filter(plan=>plan.id===activePlanId)}
function advanceMealPlanWeek(selectedSlots=null,allTabs=false,markCooked=false,retainedSlots=null,beforeState=null,preview=false){
 const own=!rotationPendingCookTimes;if(own)rotationPendingCookTimes=outgoingWeekCookTimes(advanceScopePlans(allTabs));
 try{return advanceMealPlanWeekCore(selectedSlots,allTabs,markCooked,retainedSlots,beforeState,preview)}finally{if(own)rotationPendingCookTimes=rotationRecentCookTimes=null}
}
function advanceMealPlanWeekCore(selectedSlots=null,allTabs=false,markCooked=false,retainedSlots=null,beforeState=null,preview=false){
 const scope=advanceScopePlans(allTabs),anchors=new Map(scope.map(plan=>[plan.id,mealPlanWeekStart(plan)])),retainedKeys=new Set(),retainedGroups=new Set(),selectedByPlan=new Map();
 for(const plan of scope){const selected=rotationSelectionEntries(plan).filter(item=>rotationSelectable(item,plan)&&(!selectedSlots||selectedSlots.has((allTabs?plan.id+'||':'')+weekdaySlotKey(item.day,item.cat))));selectedByPlan.set(plan.id,selected);const entries=getDisplayedWeekdayMealsForPlan(plan),affected=cycleAffectedEntries(entries,selected,plan);for(const entry of entries)if(!affected.some(item=>rotationOccurrenceKey({...item,planId:plan.id})===rotationOccurrenceKey({...entry,planId:plan.id}))) {retainedKeys.add(rotationOccurrenceKey({...entry,planId:plan.id}));retainedGroups.add(JSON.stringify([plan.id,entry.day,entry.cat]))}}
 if(![...selectedByPlan.values()].some(items=>items.length)&&!preview){snapshot(beforeState?JSON.stringify(beforeState):captureState());retainDueMakeAheadTasks()}
 if(!preview){const problem=scope.map(p=>sequenceProblem(p)||servingProblem(p,getDisplayedWeekdayMealsForPlan(p))).find(Boolean);if(problem)throw Error(problem)}
 const pending=new Map(scope.map(plan=>[plan.id,JSON.parse(JSON.stringify(plan.pendingNextWeekV1||null))]));
 const servingBefore=beforeState||(!preview?JSON.parse(captureState()):null),grocery=preview?null:captureGroceryCheckStates(),carriedParents=new Map();for(const plan of scope)for(const entry of getDisplayedWeekdayMealsForPlan(plan))if(retainedKeys.has(rotationOccurrenceKey({...entry,planId:plan.id})))carriedParents.set(rotationOccurrenceKey({...entry,planId:plan.id}),{entry,sides:servingSides(plan,entry,getDisplayedWeekdayMealsForPlan(plan)),scale:occurrenceMultiplier(cookingContext(plan.id,entry.day,entry.cat,entry.meal,entry.linkedTo))});
 for(const plan of scope){const entries=getDisplayedWeekdayMealsForPlan(plan);for(const parent of entries.filter(e=>!e.linkedTo&&Array.isArray(e.meal.serveWithEntriesV1))){const key=servingParentKey(plan,parent);if(!Object.hasOwn(plan.servingSidesV1||{},key))plan.servingSidesV1={...plan.servingSidesV1,[key]:servingSides(plan,parent,entries)}}advanceServingRules(plan,entries,selectedByPlan.get(plan.id)||[])}
 moveDisplayedMealsToBottom(selectedSlots,allTabs,markCooked,retainedSlots,servingBefore,preview);
 for(const plan of mealPlans.filter(plan=>selectedByPlan.has(plan.id))){
  const start=new Date(anchors.get(plan.id));start.setDate(start.getDate()+7);const current=cookingPlanningWeekStart();if(start<current&&!pending.get(plan.id))start.setTime(current.getTime());plan.mealPlanWeekStartV1=cookingLocalDate(start);advanceGroupSequences(plan,retainedGroups);applyPendingWeek(plan,pending.get(plan.id));if(!preview)delete plan.pendingNextWeekV1;
  for(const entry of getDisplayedWeekdayMealsForPlan(plan)){const key=rotationOccurrenceKey({...entry,planId:plan.id});const target=cookingLocalDate(cookingDateInWeek(entry.day,start)),prior=plan.rotationCalendar.occurrences[key];copyOccurrenceDate(plan,entry,retainedKeys.has(key)&&prior>target?prior:target,retainedKeys.has(key));const carried=carriedParents.get(key);if(carried&&carried.entry.cat!==entry.cat){const sideKey=servingParentKey(plan,entry);plan.servingSidesV1={...plan.servingSidesV1,[sideKey]:JSON.parse(JSON.stringify(carried.sides))};if(!preview){const context={...cookingContext(plan.id,entry.day,entry.cat,entry.meal,entry.linkedTo),scaleGroupId:groupIdentity(entry.cat,true)};occurrenceScales.occurrences[scaleOccurrenceKey(context)]={context,multiplier:carried.scale}}}}
  plan.rotationCalendar=rotationCalendarForPlan(plan,getDisplayedWeekdayMealsForPlan(plan));
  const scheduled=getDisplayedWeekdayMealsForPlan(plan);for(const parent of scheduled.filter(e=>!e.linkedTo&&!e.servingParentId&&Array.isArray(e.meal.serveWithEntriesV1))){const key=servingParentKey(plan,parent);if(!Object.hasOwn(plan.servingSidesV1||{},key))plan.servingSidesV1={...plan.servingSidesV1,[key]:servingSides(plan,parent,scheduled)}}
 }
 if(!preview){for(const plan of scope)for(const [key,record]of Object.entries(occurrenceScales.occurrences)){if(record.context.planId!==plan.id||!record.context.scaleDate||record.context.scaleDate<plan.mealPlanWeekStartV1)continue;const entry=getDisplayedWeekdayMealsForPlan(plan).find(e=>e.day===record.context.day&&e.cat===record.context.cat&&String(e.meal.id)===record.context.mealId);if(!entry||cookingLocalDate(scheduledOccurrenceDate({...entry,planId:plan.id},plan.rotationCalendar))!==record.context.scaleDate)continue;const context={...record.context};delete context.scaleDate;occurrenceScales.occurrences[scaleOccurrenceKey(context)]={context,multiplier:record.multiplier}}for(const plan of scope)for(const [key,record]of Object.entries(cookingSessions.occurrences)){const context=record.context;if(context.planId!==plan.id||!context.scaleDate||context.scaleDate<plan.mealPlanWeekStartV1)continue;if(!getDisplayedWeekdayMealsForPlan(plan).some(e=>e.day===context.day&&e.cat===context.cat&&String(e.meal.id)===context.mealId))continue;const next={...context};delete next.scaleDate;cookingSessions.occurrences[cookingOccurrenceKey(next)]={...record,context:next}}writeCookingSessions(cookingSessions);writeOccurrenceScales(occurrenceScales);carryDatedGroceryChecks(grocery,retainedKeys);saveActiveMealPlan();renderList({readOnly:true})}return retainedKeys;
}
function previewMealPlanAdvance(selectedSlots=null,retainedSlots=null,planId=activePlanId){
 // v587: the plain next-week preview of a tab is worked out once per tap / page draw (it deep-copies all data each time).
 if(selectedSlots==null&&retainedSlots==null){const key='preview|'+String(planId)+'|'+(typeof rotationWeekOffset==='undefined'?0:rotationWeekOffset);let hit=allocationMemoMap().get(key);if(!hit){allocationPreviewDepth++;try{hit=previewMealPlanAdvanceRun(null,null,planId)}finally{allocationPreviewDepth--}if(hit)allocationMemoMap().set(key,hit)}return hit?{...hit,entries:hit.entries.map(entry=>({...entry}))}:hit}
 return previewMealPlanAdvanceRun(selectedSlots,retainedSlots,planId);
}
function previewMealPlanAdvanceRun(selectedSlots=null,retainedSlots=null,planId=activePlanId){
 const saved={meals,mealPlans,weekdayMealOverrides,storage:bulkRecipeStorageDraft,activePlanId,weekdayCategories,weekdayRecipeFilters,pinnedCats,autoPinTopCategories};
 try{
  meals=JSON.parse(JSON.stringify(meals));mealPlans=JSON.parse(JSON.stringify(mealPlans));const active=mealPlans.find(p=>p.id===activePlanId);Object.assign(active,{weekdayCategories:JSON.parse(JSON.stringify(weekdayCategories)),weekdayMealOverrides:{...weekdayMealOverrides},weekdayRecipeFilters:JSON.parse(JSON.stringify(weekdayRecipeFilters))});
  activePlanId=planId;const target=mealPlans.find(p=>p.id===planId);weekdayCategories=JSON.parse(JSON.stringify(target.weekdayCategories));weekdayMealOverrides={...target.weekdayMealOverrides};weekdayRecipeFilters=JSON.parse(JSON.stringify(target.weekdayRecipeFilters||{}));pinnedCats=[...(target.pinnedCats||[])];
  bulkRecipeStorageDraft=new Map(Array.from({length:localStorage.length},(_,i)=>{const key=localStorage.key(i);return [key,localStorage.getItem(key)]}));
  restorePinnedClears(target);if(target.id===activePlanId)weekdayMealOverrides={...target.weekdayMealOverrides};
  rotationPendingCookTimes=outgoingWeekCookTimes([target]);
  // Pinned slots stay on next week's menu (the dialog unchecks them), so the preview must carry them too.
  if(selectedSlots===null){const rows=rotationSelectionEntries(target).filter(item=>rotationSelectable(item,target)),pinned=rows.filter(item=>slotPinned(target,item));if(pinned.length){const key=item=>weekdaySlotKey(item.day,item.cat);selectedSlots=new Set(rows.filter(item=>!pinned.includes(item)).map(key));retainedSlots=new Set([...(retainedSlots||[]),...pinned.map(key)]);for(const item of pinned){const slot=key(item),id=String(item.meal.id);target.weekdayMealOverrides={...target.weekdayMealOverrides,[slot]:id};target.cycleRetainedSlots={...target.cycleRetainedSlots,[slot]:id};target.cycleSlotChoices={...target.cycleSlotChoices,[slot]:{...target.cycleSlotChoices?.[slot],mealId:id,parentId:String(item.linkedTo??''),retain:true}};weekdayMealOverrides={...weekdayMealOverrides,[slot]:id}}}}
  const retainedKeys=advanceMealPlanWeek(selectedSlots,false,false,retainedSlots,null,true);rotationRecentCookTimes=rotationPendingCookTimes;if(hasDependentSideSlots())coordinateDependentSides();const plan=mealPlans.find(p=>p.id===planId);return {plan,entries:getDisplayedWeekdayMealsForPlan(plan),preview:true,retainedKeys};
 }finally{rotationRecentCookTimes=rotationPendingCookTimes=null;({meals,mealPlans,weekdayMealOverrides,activePlanId,weekdayCategories,weekdayRecipeFilters,pinnedCats,autoPinTopCategories}=saved);bulkRecipeStorageDraft=saved.storage}
}
function renderRotationWeekPreview(list){
 const source=previewMealPlanAdvance();if(!source)return;
 const problem=sequenceProblem(source.plan);if(problem){const warning=document.createElement('p');warning.className='recipe-bulk-error';warning.textContent=problem;list.append(warning)}
 const entries=source.entries,inline=planInlineAccompaniments(source.plan,entries),tasks=scheduledMakeAheadTasks(true,[source]);
 for(const day of orderedDays()){
  const shown=entries.filter(entry=>entry.day===day&&!inline.hidden.has(entry));
  if(!shown.length){const groups=source.plan.weekdayCategories[day]||[];for(const cat of groups.length?groups:[null])list.append(renderPlanMealCard(source.plan,{day,cat:cats.includes(cat)?cat:null,meal:null},{preview:true}))}
  for(const entry of shown)list.append(renderPlanMealCard(source.plan,entry,{preview:true,linked:inline.byParent.get(day+'|'+entry.meal.id)||[],tasks}));
 }

 renderTodayTodo(makeAheadDisplayPrefs.showMakeAheadReminders?tasks.filter(item=>item.plan.id===activePlanId):[]);
}
function planInlineAccompaniments(plan,entries){
 const hidden=new Set(),byParent=new Map();
 for(const entry of entries){if(!entry.meal||!(entry.servingParentId||entry.linkedTo))continue;const parent=entries.find(other=>other.day===entry.day&&String(other.meal?.id)===String(entry.servingParentId||entry.linkedTo));if(!parent)continue;hidden.add(entry);const key=entry.day+'|'+parent.meal.id;if(!byParent.has(key))byParent.set(key,[]);byParent.get(key).push(entry)}return {hidden,byParent};
}
const expandedPlanCards=new Set();let planCardReturnScroll=null;
function planCardIdentity(plan,entry){return JSON.stringify([plan.id,rotationWeekOffset,entry.day,entry.cat?groupIdentity(entry.cat,true):'@day',String(entry.meal?.id||'empty'),String(entry.linkedTo||''),entry.meal?cookingLocalDate(scheduledOccurrenceDate({...entry,planId:plan.id},plan.rotationCalendar)):emptyWeekSlotContext(plan,entry.day,entry.cat).date])}
function setPlanCardExpanded(card,open){
 const key=card.dataset.cardIdentity;
 if(open){expandedPlanCards.clear();expandedPlanCards.add(key);if(typeof extraMealOpen!=='undefined'&&extraMealOpen!==null){extraMealOpen=null;extraMealEditing=null;const row=document.querySelector('.extra-meal-row .inline-side-body');if(row)setTimeout(()=>renderList({readOnly:true}),0)}/* S119 */for(const other of document.querySelectorAll('.plan-meal-card.plan-card-expanded'))if(other!==card)setPlanCardExpanded(other,false)}else expandedPlanCards.delete(key);
 card.classList.toggle('plan-card-expanded',open);const panel=card.querySelector('.expanded-meal-actions'),button=card.querySelector('.meal-actions-toggle');if(panel)panel.hidden=!open;button?.setAttribute('aria-expanded',String(open));
}

function togglePlanCard(card,open){const top=card.getBoundingClientRect().top,h0=card.offsetHeight;setPlanCardExpanded(card,open);if(open){const delta=card.getBoundingClientRect().top-top;if(delta)scrollBy({top:delta,behavior:'instant'});const sticky=document.querySelector('.meal-controls-sticky'),edge=(sticky?.getBoundingClientRect().bottom||0)+8;if(card.getBoundingClientRect().top<edge)scrollBy({top:card.getBoundingClientRect().top-edge,behavior:'instant'});
  // If the opened card runs under the bottom bar, bring it to the middle of the visible area (top-aligned when taller than that area). Cards that already fit don't move.
  const navTop=document.getElementById('mealBottomNav')?.getBoundingClientRect().top||innerHeight,r=card.getBoundingClientRect(),room=navTop-edge-8;if(r.bottom>navTop-8)scrollBy({top:r.height>=room?r.top-edge:r.top+r.height/2-(edge+navTop)/2,behavior:'smooth'})}}

function keepPlanCardScroll(){planCardReturnScroll={planId:activePlanId,week:rotationWeekOffset,y:scrollY}}
function restorePlanCardScroll(){if(!planCardReturnScroll)return;const position=planCardReturnScroll;requestAnimationFrame(()=>{if(position.planId===activePlanId&&position.week===rotationWeekOffset&&showTop&&!groceryTabActive&&!allMealsActive&&editId===null){scrollTo({top:position.y,behavior:'instant'});if(planCardReturnScroll===position)planCardReturnScroll=null}})}
function watchPlanCardReturn(){const modal=[...document.querySelectorAll('[role=dialog]')].at(-1);if(!modal){restorePlanCardScroll();return}const observer=new MutationObserver(()=>{if(!modal.isConnected){observer.disconnect();restorePlanCardScroll()}});observer.observe(document.body,{childList:true,subtree:true})}
function finishPlanCardAction(key,before){if(before!==JSON.stringify(recipePlanEntries(activePlanId).map(e=>[e.day,e.cat,e.meal.id,e.linkedTo||'']))){expandedPlanCards.delete(key);const card=[...document.querySelectorAll('.plan-meal-card')].find(card=>card.dataset.cardIdentity===key);if(card)setPlanCardExpanded(card,false)}}
// Part 2d: past days show as a slim row until their chevron opens the edit view; closing returns to the slim row. Today gets a soft outline.
function decoratePastAndTodayCard(card){
 const date=card.dataset.date,today=cookingLocalDate(new Date());
 if(date===today)card.classList.add('today-card');
 if(date&&date<today&&!(typeof setupWeekHas==='function'&&setupWeekHas(date)))card.classList.add('past-day-collapsed');
 return card;
}
function renderPlanMealCard(plan,entry,{preview=false,linked=[],tasks=null}={}){
 const {day,cat,meal,linkedTo}=entry,card=document.createElement('section');card.className='top-recipe-wrap plan-meal-card'+(!meal?' empty-plan-card':'')+(preview?' preview-plan-card':'');card.style.background=colorForDay(day);card.dataset.scheduleDay=day;card.dataset.cardIdentity=planCardIdentity(plan,entry);if(meal?.deletedRecipe)card.classList.add('plan-meal-deleted');/* v593 */
 if(!preview){card.dataset.weekRow='true';card.dataset.displayKey=scheduleDisplayKey(entry)}
 const date=meal?scheduledOccurrenceDate({...entry,planId:plan.id},plan.rotationCalendar):entry.temporaryEmpty?parseCookingLocalDate(emptyWeekSlotContext(plan,day,cat).date):cookingDateInWeek(day,mealPlanWeekStart(plan));card.dataset.date=cookingLocalDate(date);
 const stamp=document.createElement('button');stamp.type='button';stamp.onclick=()=>openRecurringDayEditor(day);stamp.setAttribute('aria-label','Meal groups for '+day);;stamp.className='plan-date';stamp.title=date.toLocaleDateString(undefined,{weekday:'long',month:'long',day:'numeric',year:'numeric'});const weekday=document.createElement('strong');weekday.textContent=day.slice(0,3).toUpperCase();const number=document.createElement('span');number.textContent=date.getDate();stamp.append(weekday,number);card.append(stamp);
 const body=document.createElement('div');body.className='mealbody plan-card-content';card.append(body);
 if(cat&&cat!=='@day'){const group=document.createElement(preview?'div':'button');group.className='top-meal-category plan-card-group';const groupName=pairedMainGroup(plan,day,cat)?meal?.cat||cat:cat;
  // All of the weekday's main groups, active first ("Rice · Soup"); visual order isn't rotation priority.
  const rawGroups=plan.weekdayCategories?.[day],daySeq=Object.values(plan.alternatingGroupsV1||{}).find(s=>s.day===day),dayGroups=[...(Array.isArray(rawGroups)?rawGroups:[rawGroups]),...(daySeq?daySeq.groups.map(sequenceGroup):[])].filter(g=>g&&cats.includes(g)&&!pairedMainGroup(plan,day,g));const labelGroups=[groupName,...dayGroups.filter(g=>g!==groupName)].filter((g,i,all)=>all.indexOf(g)===i);
  if(preview||labelGroups.length<2){group.textContent=labelGroups.join(' · ');if(!preview){group.type='button';group.setAttribute('aria-label','Open '+groupName+' group in Meal Groups');group.onclick=()=>navigateAfterSettings(()=>openMasterCategories(groupName))}}
  // Several groups on one day ("Potato · Pasta"): each name opens its own group.
  else{const wrap=document.createElement('div');wrap.className=group.className;labelGroups.forEach((name,i)=>{if(i)wrap.append(document.createTextNode(' · '));const link=document.createElement('button');link.type='button';link.className='plan-card-group-link';link.textContent=name;link.setAttribute('aria-label','Open '+name+' group in Meal Groups');link.onclick=()=>navigateAfterSettings(()=>openMasterCategories(name));wrap.append(link)});body.append(wrap);group.hidden=true}
  if(!group.hidden)body.append(group)}
 const title=document.createElement('div');title.className='plan-card-recipe';body.append(title);
 if(meal){
  card.dataset.mealId=String(meal.id);const name=document.createElement('button');name.type='button';name.className='mealname';name.textContent=meal.name;name.dataset.rotationOccurrence=rotationOccurrenceKey({...entry,planId:plan.id});name.onclick=()=>openSavedMealRecipe(meal,preview?pendingContext(plan,entry):cookingContext(plan.id,day,cat,meal,linkedTo));title.append(name);/* v733: the pin mark is not shown on the week cards (pins live in Start next week) */{const badge=scaleBadgeText(planEntryMultiplier(plan,entry,preview));if(badge){const chip=document.createElement('button');chip.type='button';chip.className='plan-scale-badge';chip.textContent=badge;chip.setAttribute('aria-label','Scaled '+badge.slice(1)+' times. Change scale');chip.style.cssText='border:0;font:inherit;font-size:.8em;font-weight:650;cursor:pointer;touch-action:manipulation';chip.onclick=event=>{event.preventDefault();event.stopPropagation();openPlanCardScale(plan,entry,preview)};title.append(chip)}}bindRecipeTimerName(name,meal,false);appendWeekNeedsTweaking(title,name,meal,card);if(!preview&&meal.favorite===true){const mark=document.createElement('span');mark.className='week-favorite-watermark';mark.setAttribute('aria-hidden','true');mark.innerHTML='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 21s-7.5-4.6-9.6-9.2C1 8.6 2.9 5 6.3 5c2 0 3.5 1.1 4.2 2.4.3.5.9.5 1.2 0C12.4 6.1 13.9 5 15.9 5 19.3 5 21.2 8.6 19.8 11.8 19.5 12.4 12 21 12 21z"/></svg>';title.append(mark)}
  const details=planCardDetails(plan,entry,preview,tasks);body.append(details);if(!preview)appendHowWasItLine(body,plan,entry,date);appendCompositeNames(body,plan,entry,linked,preview);const issue=servingProblem(plan,[entry,...linked]);if(issue){const warning=document.createElement('p');warning.className='recipe-bulk-error';warning.textContent=issue;body.append(warning)}
  if(preview)appendFutureMealActions(body,card,plan,entry);
  if(!preview){appendExpandableMealActions(body,card,entry);bindWeekMealGestures(card,name,day,entry,name.onclick);if(!meal.temporaryMeal)bindMealSwipe(body,meal)}
 }else{
  const message=document.createElement('span');message.className='mealname';message.textContent='—';const none=document.createElement('span');none.className='empty-plan-note';none.textContent='No scheduled meal';title.append(message,none);/* v776 (her request 08:48): an opened empty card says so */if(preview)appendFutureMealActions(body,card,plan,entry);
  if(!preview)appendSharedMealActions(body,card,plan,entry,false);
 }if(!preview)setPlanCardExpanded(card,expandedPlanCards.has(card.dataset.cardIdentity));return card;
}
// Scale from an expanded week card (2026-11-23): same per-occurrence scale the recipe screen writes, one dialog, this meal this time only.
function scaleBadgeText(value){const n=Number(value);if(!(n>0)||n===1)return '';const whole=Math.floor(n),frac=n-whole,named={.25:'¼',.5:'½',.75:'¾'}[Math.round(frac*100)/100];return '×'+(frac===0?String(whole):named?(whole?String(whole):'')+named:String(Math.round(n*100)/100))}
function planEntryMultiplier(plan,entry,preview){return preview?projectedOccurrenceMultiplier(plan,entry):occurrenceMultiplier(cookingContext(plan.id,entry.day,entry.cat,entry.meal,entry.linkedTo))}
function openPlanCardScale(plan,entry,preview){
 markCardControlUsed('scale');
 if(scaleStorageInvalid||groceryCheckStorageInvalid||!entry.meal)return;
 const context=preview?pendingContext(plan,entry):cookingContext(plan.id,entry.day,entry.cat,entry.meal,entry.linkedTo),current=planEntryMultiplier(plan,entry,preview);
 const d=recipeBulkDialog('Scale '+(entry.meal.name||'meal'),null,true);d.panel.classList.add('serving-add-dialog');
 const grid=document.createElement('div');grid.className='recipe-scale-grid';const input=document.createElement('input');grid.style.cssText='display:flex;gap:6px;flex-wrap:nowrap;margin:2px 0 0';
 const sync=()=>{for(const b of grid.children)b.setAttribute('aria-pressed',String(Number(b.dataset.multiplier)===Number(input.value)))};
 for(const [value,text]of [[.5,'½×'],[1,'1×'],[1.5,'1½×'],[2,'2×'],[3,'3×']]){const b=document.createElement('button');b.type='button';b.className='recipe-scale-option';b.textContent=text;b.dataset.multiplier=String(value);b.style.cssText='flex:1 1 0;min-width:0;padding:10px 0;font-size:16px';b.onclick=()=>{input.value=String(value);input.setCustomValidity('');sync()};grid.append(b)}
 const custom=document.createElement('label');custom.className='recipe-scale-custom';custom.append(document.createTextNode('Other'));input.type='number';input.inputMode='decimal';input.min='0';input.step='any';input.value=String(current);input.setAttribute('aria-label','Other multiplier');input.style.cssText='width:7em;flex:none';input.oninput=()=>{input.setCustomValidity('');sync()};custom.append(input);
 const note=document.createElement('p');note.className='muted';note.textContent='Scaling applies to this meal and its groceries, this week only.';note.style.cssText='margin:6px 0 0;font-size:14px';custom.style.cssText='display:flex;align-items:center;gap:12px;margin:10px 0 0';
 d.panel.append(grid,custom,note);dismissibleTip(d.panel,note,'scale-note');sync();
 servingDialogFooter(d,'Apply recipe scale',()=>{
  const value=input.value.trim()?Number(input.value):NaN;if(!validRecipeMultiplier(value)){input.setCustomValidity('Enter a number greater than zero.');input.reportValidity();return}
  const before=JSON.parse(captureState());before.scaleUndo=JSON.parse(JSON.stringify(occurrenceScales));const checks=captureGroceryCheckStates(),next=JSON.parse(JSON.stringify(occurrenceScales)),saved={...context,scaleGroupId:context.scaleGroupId||groupIdentity(context.cat,true)||context.cat};
  next.occurrences[scaleOccurrenceKey(saved)]={context:saved,multiplier:value};const legacy=cookingOccurrenceKey(saved);if(!saved.scaleDate&&next.occurrences[legacy]?.context.cat===saved.cat)delete next.occurrences[legacy];
  if(!writeOccurrenceScales(next))return;snapshot(JSON.stringify(before));preserveGroceryCheckStates(checks);saveGroceryOccurrenceChecks();d.close();renderList({readOnly:true});
 });
}
function appendWeekNeedsTweaking(title,name,meal,card){/* v727 (S42): the Adjust icon sits right after the last word of the name, not by the chevron; a past collapsed card keeps it beside the name */
 const icon=needsTweakingIndicator(meal);if(!icon)return;
 if(card.classList.contains('past-day-collapsed')){title.append(icon);return}
 const full=name.textContent,at=full.lastIndexOf(' ');icon.classList.add('week-name-needs');
 if(at>0){name.textContent=full.slice(0,at+1);const tail=document.createElement('span');tail.className='week-name-tail';tail.textContent=full.slice(at+1);tail.append(icon);name.append(tail)}else name.append(icon)
}
function planCardDisclosure(card,label){const toggle=document.createElement('button');toggle.type='button';toggle.className='iconbtn meal-actions-toggle';setIconButton(toggle,'down',label);toggle.setAttribute('aria-expanded','false');(card.querySelector('.plan-card-recipe')||card).append(toggle);return toggle}
// A day-only item like "Leftovers" (no group, no recipe text) is not cooked from a recipe, so it shows no Last cooked.
function planMealIsRecipeless(meal){const has=v=>Array.isArray(v)?v.some(x=>String(x||'').trim()):String(v||'').trim()!=='';return !has(meal.ingredients)&&!has(meal.instructions)&&!has(meal.url)&&!has(meal.sourceUrl)}
function planCardDetails(plan,entry,preview=false,tasks=null){
 const details=document.createElement('div');details.className='plan-card-details';const meal=entry.meal;
 const parts=[];for(const [key,label]of [['prep','prep'],['total','total']]){const raw=key==='total'?(meal.total||((Number(meal.prep)||0)+(Number(meal.cook)||0))):meal.prep;if(raw!==''&&raw!=null&&Number(raw)>0)parts.push(time(raw)+' '+label)}
 {const marinate=String(meal.marinate||'').trim()?displayMarinateTime(meal.marinate)+' marinate':'',line=document.createElement('div');line.className='plan-detail plan-time-line';line.dataset.collapsedVisible=String(!!(parts.length&&timeDisplayPrefs.top.cooking||marinate&&timeDisplayPrefs.top.marinate));for(const [field,text,visible]of [['plan-cooking-detail',parts.join(' · '),timeDisplayPrefs.top.cooking],['plan-marinate-detail',marinate,timeDisplayPrefs.top.marinate]])if(text){const part=document.createElement('span');part.className='plan-time-part '+field;part.dataset.collapsedVisible=String(visible);part.textContent=text;line.append(part)}if(line.childElementCount)details.append(line)}
 if(!meal.temporaryMeal&&(!(!entry.cat||entry.cat==='@day')||!planMealIsRecipeless(meal))){const date=document.createElement('button');date.type='button';date.className='plan-detail plan-cooked-detail meal-options-last-cooked';date.dataset.collapsedVisible=String(showLastCooked);setLastCookedValue(date,meal);date.setAttribute('aria-label','Edit last cooked date for '+meal.name);date.onclick=e=>{e.stopPropagation();keepPlanCardScroll();editMealCookedDate(meal,null,preview?pendingContext(plan,entry):cookingContext(plan.id,entry.day,entry.cat,meal,entry.linkedTo));watchPlanCardReturn()};details.append(date)}
 return details;
}
function bindMealNamePress(name,entry,context=null){
 const meal=meals.find(meal=>String(meal.id)===String(entry.meal.id))||entry.meal;let timer=null,start=null,held=false;
 name.style.touchAction='pan-y';name.style.userSelect='none';
 name.onpointerdown=e=>{if(e.button!==0)return;held=false;start={x:e.clientX,y:e.clientY,scroll:scrollY};timer=setTimeout(()=>{if(start&&Math.abs(scrollY-start.scroll)<3)held=true},550)};
 name.onpointermove=e=>{if(start&&Math.hypot(e.clientX-start.x,e.clientY-start.y)>8){clearTimeout(timer);start=null;held=false}};
 name.onpointerup=e=>{clearTimeout(timer);if(start&&held){e.preventDefault();/* Inline actions replace the old held-name editor. */}start=null};
 for(const event of ['pointerleave','pointercancel'])name.addEventListener(event,()=>{clearTimeout(timer);start=null;held=false});
 name.onclick=e=>{if(held){held=false;e.preventDefault();e.stopImmediatePropagation();return}openSavedMealRecipe(meal,context)};name.oncontextmenu=e=>e.preventDefault();
}
function previewNextWeekPlans(){return mealPlans.map(plan=>previewMealPlanAdvance(null,null,plan.id))}
// Days (2026-11-24): rolling view of today, tomorrow and the next five days across all meal tabs, whatever week they fall in.
// Today and Tomorrow are always open; the other five are collapsed rows that expand on tap. Each day also lists the
// prep tasks DUE that day (checkable, same completion as Today's To-Do), worded with the meal they are for.
const daysOpenDates=new Set();
function daysViewTasks(today){
 const seen=new Set();
 return scheduledMakeAheadTasks(true).map(item=>({...item,due:realPreparationDue(item)})).filter(item=>{
  const id=JSON.stringify([item.plan.id,item.key]),pending=item.plan.makeAheadPending?.some(saved=>saved.key===item.key);
  if(!item.due||(!makeAheadTaskVisible(item,today)&&!pending)||stalePrepReminder(item,today)||seen.has(id))return false;
  seen.add(id);return true;
 });
}
function renderAllMealsOverview(list){
 overviewWeekOffset=0;
 const section=document.createElement('section');section.className='all-meals-overview days-view';section.setAttribute('aria-label','Menu');/* v583: the Days page is called Menu */
 const heading=document.createElement('h2');heading.textContent='Menu';section.append(heading);
 const scope=showMealPlanTabs?mealPlans:mealPlans.filter(p=>p.id===activePlanId),current=scope.map(p=>{const plan=p.id===activePlanId?{...p,weekdayCategories,weekdayMealOverrides,weekdayRecipeFilters}:p;return {plan,entries:getDisplayedWeekdayMealsForPlan(plan)}}),upcoming=scope.map(p=>previewMealPlanAdvance(null,null,p.id)).filter(Boolean);
 const today=cookingLocalDate(new Date()),dates=[];for(let i=0;i<7;i++){const d=parseCookingLocalDate(today);d.setDate(d.getDate()+i);dates.push(cookingLocalDate(d))}
 const tasks=makeAheadDisplayPrefs.showMakeAheadReminders?daysViewTasks(today):[];
 const dishesFor=(plan,date)=>{const out=[],seen=new Set();for(const source of [...current,...upcoming]){if(source.plan.id!==plan.id)continue;for(const entry of source.entries){if(cookingLocalDate(scheduledOccurrenceDate({...entry,planId:source.plan.id},source.plan.rotationCalendar))!==date)continue;const identity=JSON.stringify([entry.cat,String(entry.meal.id),String(entry.linkedTo||'')]);if(seen.has(identity))continue;seen.add(identity);out.push({source,entry})}}return out};
 const savedOffset=rotationWeekOffset;rotationWeekOffset=0;// task wording is relative to today, not to the Meals page's week choice
 try{
  const chip=(date)=>{const when=parseCookingLocalDate(date),day=weekdays[(when.getDay()+6)%7],c=document.createElement('div');c.className='days-chip';c.style.setProperty('--days-chip',colorForDay(day));const a=document.createElement('span');a.textContent=day.slice(0,3);const n=document.createElement('b');n.textContent=String(when.getDate());c.append(a,n);return c};
  const body=(date)=>{
   const box=document.createElement('div');box.className='days-body';
   for(const plan of scope){
    const row=document.createElement('div');row.className='days-row';const tab=document.createElement('span');tab.className='days-tab';tab.textContent=plan.name;const meals_=document.createElement('div');meals_.className='days-meals';
    const dishes=dishesFor(plan,date);
    if(!dishes.length){const none=document.createElement('span');none.className='days-none';none.textContent='—';meals_.append(none)}
    for(const {source,entry} of dishes){const name=document.createElement('button');name.type='button';name.className='mealname days-mealname';name.dataset.mealId=String(entry.meal.id);name.textContent=entry.meal.name;name.onclick=()=>openSavedMealRecipe(entry.meal,source.preview?pendingContext(source.plan,entry):cookingContext(source.plan.id,entry.day,entry.cat,entry.meal,entry.linkedTo));meals_.append(name);
     for(const side of simpleSidesForEntry(source.plan,entry)){const simple=document.createElement('div');simple.className='days-side';simple.textContent=side.name;meals_.append(simple)}}
    row.append(tab,meals_);box.append(row);
   }
   const due=tasks.filter(item=>(date===today?(item.due<=today&&!(item.due<today&&item.complete)):item.due===date)).sort((a,b)=>Number(a.complete)-Number(b.complete)||a.due.localeCompare(b.due));
   if(due.length){const prep=document.createElement('div');prep.className='days-prep';for(const item of due)prep.append(makeAheadReminderRow(item,true,{navigate:false}));box.append(prep)}
   return box;
  };
  const summary=(date)=>{const names=[];for(const plan of scope){const first=dishesFor(plan,date)[0];if(first)names.push(first.entry.meal.name)}return names.join(' · ')||'Nothing planned'};
  dates.forEach((date,index)=>{
   if(index<2){
    const card=document.createElement('section');card.className='days-card days-open';card.dataset.date=date;
    const head=document.createElement('div');head.className='days-head';const title=document.createElement('div');title.className='days-name';title.textContent=index?'Tomorrow':'Today';head.append(chip(date),title);card.append(head,body(date));section.append(card);
   }else{
    const card=document.createElement('details');card.className='days-card days-collapsible';card.dataset.date=date;card.open=daysOpenDates.has(date);
    const head=document.createElement('summary');head.className='days-head';const text=document.createElement('span');text.className='days-summary';text.textContent=summary(date);const chev=document.createElementNS('http://www.w3.org/2000/svg','svg');chev.setAttribute('class','days-chev');chev.setAttribute('viewBox','0 0 24 24');chev.setAttribute('aria-hidden','true');chev.innerHTML='<path d="m6 9 6 6 6-6"/>';head.append(chip(date),text,chev);
    card.addEventListener('toggle',()=>{if(card.open)daysOpenDates.add(date);else daysOpenDates.delete(date)});card.append(head,body(date));
    if(index===2){const label=document.createElement('p');label.className='days-label';label.textContent='Next five days';section.append(label)}
    section.append(card);
   }
  });
  for(const date of [...daysOpenDates])if(!dates.includes(date))daysOpenDates.delete(date);
 }finally{rotationWeekOffset=savedOffset}
 list.append(section);
}
// From an empty weekday, take the user directly to the relevant recipe group.
// Choosing a group here never changes the weekday assignment.
function openDayGroupForRotation(day){
 const assigned=getDayCategories(day);
 if(!assigned.length){openDayCategoryPicker(day);return;}
 const goToGroup=cat=>navigateAfterSettings(()=>openMasterCategories(cat));
 if(assigned.length===1){goToGroup(assigned[0]);return;}
 const shade=document.createElement('div');shade.style.cssText='position:fixed;inset:0;background:#0008;z-index:13000;display:grid;place-items:center;padding:18px';
 const panel=document.createElement('div');panel.style.cssText='background:#fff;border-radius:14px;padding:18px;width:min(420px,100%);max-height:80vh;overflow:auto';
 const heading=document.createElement('h3');heading.textContent='Which '+day+' meal group would you like to view?';heading.style.margin='0 0 12px';panel.append(heading);
 assigned.forEach(cat=>{const button=document.createElement('button');button.type='button';button.className='smallbtn';button.textContent=cat;button.style.cssText='display:block;width:100%;text-align:left;margin:8px 0;padding:12px';button.onclick=()=>{shade.remove();goToGroup(cat)};panel.append(button)});
 const cancel=document.createElement('button');cancel.type='button';cancel.className='iconbtn';setIconButton(cancel,'cancel','Cancel');cancel.onclick=()=>shade.remove();panel.append(cancel);
 shade.append(panel);shade.onclick=e=>{if(e.target===shade)shade.remove()};document.body.append(shade);
}
function openWeekdayCard(day){
 if(getDayCategories(day).length){openDayCategoryPicker(day);return}
 const shade=document.createElement('div');shade.style.cssText='position:fixed;inset:0;background:#0008;z-index:13000;display:grid;place-items:center;padding:18px';
 const panel=document.createElement('div');panel.setAttribute('role','dialog');panel.setAttribute('aria-modal','true');panel.setAttribute('aria-label','Plan '+day+"'s meal");panel.style.cssText='background:#fff;color:#242424;border-radius:14px;padding:18px;width:min(420px,100%);max-height:80vh;overflow-y:auto';
 appendRotationCloseHeader(panel,'Plan '+day+"'s meal",()=>shade.remove());
 for(const [label,action] of [['Select Meal',()=>{const current=getDisplayedWeekdayMeals().find(item=>item.day===day&&item.occasional&&!item.linkedTo);openWeekdayMealChooser(day,null,current?.meal,true)}],['Choose Meal Groups',()=>openDayCategoryPicker(day)]]){const button=document.createElement('button');button.type='button';button.className='smallbtn';button.textContent=label;button.style.cssText='display:block;width:100%;min-height:44px;padding:12px 14px;margin-top:10px;text-align:center';button.onclick=()=>{shade.remove();action()};panel.append(button)}
 shade.append(panel);shade.onclick=e=>{if(e.target===shade)shade.remove()};shade.onkeydown=e=>{if(e.key==='Escape'){e.preventDefault();shade.remove()}};document.body.append(shade);
}
function removeOccasionalMeal(day,occurrence=null){
 const before=captureGroceryCheckStates(),plan=mealPlans.find(plan=>plan.id===activePlanId),undo=JSON.parse(captureState());if(occurrence)undo.skippedCookingState=captureSkippedCookingState(plan,occurrence);snapshot(JSON.stringify(undo));const id=plan.occasionalMeals?.[day];delete plan.occasionalMeals?.[day];
 for(const [key,choice] of Object.entries(plan.cycleSlotChoices||{}))if(key.startsWith(day+'::')&&choice.occasional&&String(choice.mealId)===String(id)){delete weekdayMealOverrides[key];delete plan.cycleRetainedSlots?.[key];delete plan.cycleSlotChoices[key]}
 saveWeekdayMealOverrides();reconcileRotatedGroceryChecks(before,[]);persist();renderList();if(occurrence)finishSkippedCookingUndo(undo);
}
function openDayCategoryPicker(day){return openRecurringDayEditor(day)}

function getVisibleTopMeals(){
 if(allMealsActive)return mealPlans.flatMap(plan=>getDisplayedWeekdayMealsForPlan(plan));
 if(groceryTabActive)return mealPlans.filter(plan=>!masterGroceryExcludedPlanIds.has(String(plan.id))).flatMap(plan=>getDisplayedWeekdayMealsForPlan(plan));
 return getDisplayedWeekdayMeals();
}
// A chosen first weekday can also reorder the pinned category buttons in
// this meal plan, without changing the global category order or other plans.
function getCategoryButtonOrder(){
 // Assigned categories follow the displayed weekday sequence; unassigned categories
 // retain their existing manual order. This does not mutate saved category data.
 const assigned=[];
 for(const day of orderedDays())for(const c of getDayCategories(day)){
  if(cats.includes(c)&&!assigned.includes(c))assigned.push(c);
 }
 return [...assigned,...cats.filter(c=>!assigned.includes(c))];
}
function rotatePinnedCategoriesToWeekdayOrder(){
 const plan=mealPlans.find(p=>p.id===activePlanId);
 if(!plan)return;
 const pinned=effectivePinnedCategories();
 const ordered=[];
 for(const day of orderedDays()){
  for(const category of getDayCategories(day)){
   if(pinned.has(category)&&!ordered.includes(category))ordered.push(category);
  }
 }
 // Retain manually pinned categories not associated with a weekday, followed
 // by unpinned categories, in the order they were displayed before.
 const existing=getCategoryButtonOrder();
 const remainder=existing.filter(c=>!ordered.includes(c));
 plan.pinnedDisplayOrder=[...ordered,...remainder];
 saveActiveMealPlan();
}
const weekdayDraftRows=new Set();
function splitPlanSettings(){return showTop&&showMealPlanTabs&&mealPlans.length>1}
function renderTabs(){let t=$('tabs');const previousRow=document.getElementById('categoryButtons');const oldCatMenu=document.getElementById('catmenu');if(oldCatMenu&&previousRow&&previousRow.contains(oldCatMenu))document.body.append(oldCatMenu);if(previousRow)previousRow.remove();const pageKey=showTop?'top-recipes':(masterCategoriesView?'master-groups':'group:'+active);const keepSettingsOpen=activeSettingsPanel==='upper'&&lastRenderedPageKey===pageKey&&!!t.querySelector('#settingsPanel:not(.hidden)');const openSettingsGroups=keepSettingsOpen?new Set([...t.querySelectorAll('details[data-settings-group][open]')].map(d=>d.dataset.settingsGroup)):new Set();lastRenderedPageKey=pageKey;const categoryMenu=$('catmenu');if(categoryMenu&&categoryMenu.parentNode===t)categoryMenu.remove();t.innerHTML='';const categoryRow=document.createElement('div');categoryRow.id='categoryButtons';categoryRow.className='tabs category-button-row';if(categoryMenu)categoryRow.append(categoryMenu);const effectivePins=effectivePinnedCategories();
// Group shortcuts were retired. Keep the empty anchor for older UI callers,
// but do not display it or change stored group preferences.
categoryRow.classList.add('hidden');

let actions=document.createElement('div');actions.className='tab-actions';let undo=document.createElement('button');undo.id='undo';undo.className='iconbtn';undo.title='Undo';undo.setAttribute('aria-label','Undo');undo.innerHTML='<svg viewBox="0 0 24 24"><path d="M9 14 4 9l5-5"/><path d="M4 9h9a6 6 0 0 1 0 12h-2"/></svg>';actions.append(undo);let redo=document.createElement('button');redo.id='redo';redo.className='iconbtn';redo.title='Redo';redo.setAttribute('aria-label','Redo');redo.innerHTML='<svg viewBox="0 0 24 24"><path d="M15 14 20 9l-5-5"/><path d="M20 9h-9a6 6 0 0 0 0 12h2"/></svg>';undo.onclick=()=>{if(!history.length)return;const target=JSON.parse(history.pop());redoHistory.push(captureHistoryCounterpart(target));restoreState(target)};redo.onclick=()=>{if(!redoHistory.length)return;const target=JSON.parse(redoHistory.pop());history.push(captureHistoryCounterpart(target));restoreState(target)};actions.append(redo);let summary=document.createElement('button');summary.id='summary';summary.className='iconbtn view-switch'+(showTop?' active':'');summary.title=showTop?'Switch to Groups view':'Switch to My Meal Plan view';summary.setAttribute('aria-label',summary.title);summary.setAttribute('aria-pressed',String(showTop));summary.innerHTML=showTop?'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 6h16M4 12h16M4 18h16" stroke-linecap="round"/></svg>':'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 10.2 12 3l9 7.2V21h-6.5v-7h-5v7H3z" stroke-linejoin="round" stroke-linecap="round"/></svg>';summary.onclick=()=>navigateAfterSettings(()=>{if(showTop)openMasterCategories();else{showTop=true;groceryTabActive=false,aiTabActive=false;allMealsActive=false;editId=null;render()}});actions.insertBefore(summary,actions.firstChild);const search=document.createElement('button');search.id='search';search.className='iconbtn';search.title='Search meals';search.setAttribute('aria-label','Search meals');search.innerHTML='<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="10.8" cy="10.8" r="6.7"/><path d="m16 16 5 5" stroke-linecap="round"/></svg>';search.onclick=()=>openMealSearch();

topPanel=document.createElement('div');topPanel.id='topSettingsPanel';topPanel.className='settings-sections';renderTopSettingsPanel=function(){
  topPanel.innerHTML='';
  const weekGroup=makeSettingsGroup('weekdays','Weekly schedule');
  weekGroup.details.classList.remove('hidden');
  topPanel.append(weekGroup.details);
  const hint=document.createElement('div');hint.textContent='Choose the groups each day can select meals from. Removing a group never deletes recipes.';
  hint.className='weekday-setup-hint';weekGroup.content.append(hint);
  /* v592: fixed Monday-first order; the radio only sets which day the week starts on, so nothing moves when it is tapped */
  const startNote=document.createElement('p');startNote.className='muted weekday-start-note';startNote.textContent='Tap a day’s circle to start your week on that day.';weekGroup.content.append(startNote);
  weekdays.forEach(day=>{
    const outer=document.createElement('div');outer.className='weekday-assignment';
    outer.dataset.weekday=day;
    const head=document.createElement('label');head.className='weekday-radio-label';
    const radio=document.createElement('input');radio.type='radio';radio.name='firstWeekday';
    radio.title='Start weekly plan on '+day;radio.setAttribute('aria-label','Start weekly plan on '+day);
    radio.checked=startWeekday===day;radio.value=day;
    radio.onchange=async()=>{
      if(startWeekday===day)return;
      // Prompt only if the proposed first day has categories assigned to it.
      // Cancel restores the original weekday; No changes only the weekday;
      // Yes also reorders pinned category buttons for the new weekday sequence.
      let answer=false;
      if(getDayCategories(day).length){
        answer=true; // 2026-11-25: no prompt; group order follows the new first day automatically.
      }
      if(answer===null){
        // No state was saved; restore the radio choice in the current editor.
        radio.checked=false;
        const original=document.querySelector('#topSettingsPanel input[name="firstWeekday"][value="'+startWeekday+'"]');
        if(original)original.checked=true;
        renderTabs();renderList();
        return;
      }
      snapshot();
      saveActiveMealPlan();
      const oldWeekStarts=new Map(mealPlans.map(p=>[p.id,mealPlanWeekStart(p)]));
      startWeekday=day;
      localStorage.setItem('mealRotationStartWeekdayV1',day);
      realignPlanWeeks(oldWeekStarts);
      if(answer===true)rotatePinnedCategoriesToWeekdayOrder();
      renderTabs();renderList();
    };
    const label=document.createElement('strong');label.textContent=day;
    head.append(radio,label);outer.append(head);
    const plan=mealPlans.find(p=>p.id===activePlanId),seq=Object.values(plan.alternatingGroupsV1||{}).find(s=>s.day===day),ids=seq?[...seq.groups]:getDayCategories(day).map(c=>groupIdentity(c,true)),rows=weekdayDraftRows.has(day)?[...ids,null]:ids.length?ids:[null];
    const choices=masterGroupDisplayOrder().filter(cat=>groupUsesRotation(cat));
    const commit=next=>{weekdayDraftRows.delete(day);const top=scrollY;try{applyDayGroupSequence(day,next.filter(Boolean))}catch(e){showAppMessage(e.message)}renderTabs();renderList();scrollTo({top,behavior:'instant'})};
    rows.forEach((id,index)=>{
     const row=document.createElement('div');row.className='weekday-group-row'+(index===0?' weekday-group-first':'');
     const select=document.createElement('select');select.setAttribute('aria-label',(index?'Another meal group':'Meal group')+' for '+day);
     const blank=document.createElement('option');blank.value='';blank.textContent='Choose…';select.append(blank);
     for(const cat of choices){const value=groupIdentity(cat,true);if(value!==id&&rows.includes(value))continue;const option=document.createElement('option');option.value=value;option.textContent=cat;select.append(option)}
     if(id&&!sequenceGroup(id)){const gone=document.createElement('option');gone.value=id;gone.textContent='Deleted group';select.append(gone)}
     select.value=id||'';select.onchange=()=>{const next=[...rows];if(select.value)next[index]=select.value;else next.splice(index,1);commit(next)};row.append(select);
     if(index>0){const remove=document.createElement('button');remove.type='button';remove.className='weekday-remove iconbtn';setIconButton(remove,'delete','Remove '+(sequenceGroup(id)||'this row')+' from '+day);remove.onclick=()=>{if(!id){weekdayDraftRows.delete(day);renderTabs();return}commit(rows.filter((_,i)=>i!==index))};row.append(remove)}
     outer.append(row);
    });
    const add=document.createElement('button');add.type='button';add.className='weekday-add iconbtn';setIconButton(add,'add','Add another group to '+day);add.disabled=!ids.length||weekdayDraftRows.has(day)||choices.length<=ids.length;add.onclick=()=>{weekdayDraftRows.add(day);renderTabs()};outer.append(add);
    weekGroup.content.append(outer);
  });
  populateAutoMoveSetting(weekGroup.content);
}
;let settings=document.createElement('button');settings.id='settings';settings.className='iconbtn';settings.title='Settings and backups';settings.setAttribute('aria-label','Settings and backups');settings.setAttribute('aria-expanded','false');settings.innerHTML='<svg viewBox="0 0 24 24">'+appIconSvg.settings+'</svg>';actions.append(settings);let panel=document.createElement('div');panel.id='settingsPanel';panel.className='settings-panel hidden';const upperSplit=splitPlanSettings();
const displayGroup=makeSettingsGroup('display','Display'),collapsedOptions=document.createElement('fieldset'),collapsedHeading=document.createElement('legend');collapsedOptions.className='collapsed-card-options';collapsedHeading.textContent='Show on collapsed meal cards';collapsedOptions.append(collapsedHeading);populateTimeSettings(collapsedOptions);populateCookedDateSetting(collapsedOptions);const subs=displaySubgroups(displayGroup.content);collapsedOptions.setAttribute('aria-label','Show on collapsed meal cards');collapsedHeading.hidden=true;subs.cards.content.append(collapsedOptions);populateMakeAheadSetting(subs.make.content);/* v668: resume pop-up replaced by the master grocery list */populateAutoCleanGrocerySetting(subs.groceries.content);populateShoppingLinksSetting(subs.groceries.content);populateActionLabelsSetting(subs.cards.content);const aiGroup=makeSettingsGroup('ai','Ask AI');/* v639: Ask AI is its own settings section */{const status=document.createElement('span');status.className='settings-substatus settings-group-status';const summary=aiGroup.details.querySelector('summary');summary.insertBefore(status,summary.querySelector('.settings-chevron'));const refreshStatus=()=>{status.textContent=aiFeaturesOn()?'':'Off'};aiGroup.content.addEventListener('change',refreshStatus);refreshStatus()}populateAiFeaturesSetting(aiGroup.content);populateAiTargetSetting(aiGroup.content);populateExploreSetting(aiGroup.content);populateHowWasItSetting(aiGroup.content);/* v637: moved here from Weekly schedule; the note under Explore is gone */



const sizeWrap=document.createElement('div');sizeWrap.className='meal-text-size-setting';
const sizeLabel=document.createElement('span');sizeLabel.className='meal-text-size-label';sizeLabel.textContent='Text Size';
const sizeSet=document.createElement('fieldset');sizeSet.className='text-size-options';sizeSet.setAttribute('aria-label','Text Size');
for(const [value,label] of [['normal','Normal'],['large','Large'],['extra','Extra Large']]){const row=document.createElement('label');row.className='settings-display-option';const radio=document.createElement('input');radio.type='radio';radio.name='mealTextSize';radio.value=value;radio.checked=mealTextSize===value;radio.onchange=()=>{if(!radio.checked)return;mealTextSize=value;localStorage.setItem(mealTextSizeKey,mealTextSize);applyMealTextSize()};row.append(radio,document.createTextNode(label));sizeSet.append(row)}
sizeWrap.append(sizeLabel,sizeSet);subs.general.content.prepend(sizeWrap);
subs.refresh();panel.append(displayGroup.details,aiGroup.details);
recipeBulkBackupAPI={capture:captureBackupStorage,validate:validateBackupStorage,restore:restoreBackupStorage};
let exportBtn=document.createElement('button');exportBtn.textContent='Save backup';exportBtn.onclick=()=>{persist();saveActiveMealPlan();saveTimeDisplayPrefs();return exportRecipeBackup({version:2,cats,active,meals,weekdayCategories,weekdayMealOverrides,weekdayColors,categoryColors,timeDisplayPrefs,masterOpenMode,masterPinsOverride,autoPinTopCategories,applyPinsToAllTabs,pinnedCats,expandedCats,mealPlans:{plans:mealPlans,activeId:activePlanId},showMealPlanTabs,storage:captureBackupStorage()})};
const exportRecipesBtn=document.createElement('button');exportRecipesBtn.textContent='Export recipes';exportRecipesBtn.onclick=()=>exportRecipeBackup({version:2,cats,meals:meals.filter(meal=>!meal._scheduledEditorDraft)},'meal-rotation-recipes.json');
let restoreBtn=document.createElement('button');restoreBtn.textContent='Restore backup';
restoreBtn.onclick=()=>{
 const input=document.createElement('input');input.type='file';input.accept='.json,application/json,*/*';
 input.onchange=async()=>{
  const file=input.files?.[0];if(!file)return;
  try{
   const d=JSON.parse(await file.text());
   if(d.version>=2){
    const replacement=normalizeImportedBackup(d);validateBackupStorage(replacement);
    const preparation=await prepareOptionalBackupPhotos(d);if(preparation.cancelled)return;
    const photoWarnings=preparation.warnings;
    restoreBackupStorage(replacement,{id:'backup-restore',kind:'backup-restore',ownerId:null,retry:()=>{restoreBackupStorage(replacement);recipePhotoNotice(photoWarnings);mealPersistence.reload()}});
    recipePhotoNotice(photoWarnings);backupRestoreReloadPending=true;location.reload();return;
   }
   validateBackupCore(startupCore(d));
   const legacyPreparation=await prepareOptionalBackupPhotos(d);if(legacyPreparation.cancelled)return;
   const legacyPhotoWarnings=legacyPreparation.warnings;snapshot();
   if(!writeMasterGroupOrder(null,false))throw Error('Group order could not be reset');
   cats=d.cats;meals=d.meals.map(normalizeRecipeStatus);localStorage.removeItem(UP_NEXT_ORDER_KEY);localStorage.removeItem(GROUP_ROTATION_KEY);localStorage.removeItem(SIDE_GROUPS_KEY);
   if(d.weekdayCategories&&typeof d.weekdayCategories==='object')weekdayCategories=d.weekdayCategories;
   if(typeof d.autoPinTopCategories==='boolean'){autoPinTopCategories=true;localStorage.setItem('mealRotationAutoPinTopCategoriesV1',String(autoPinTopCategories))}
   if(typeof d.applyPinsToAllTabs==='boolean'){applyPinsToAllTabs=d.applyPinsToAllTabs;localStorage.setItem('mealRotationApplyPinsAllTabsV1',String(applyPinsToAllTabs))}
   if(['all','current','across','none'].includes(d.masterOpenMode))masterOpenMode=d.masterOpenMode;
   if(typeof d.masterPinsOverride==='boolean')masterPinsOverride=d.masterPinsOverride;saveMasterOpeningPrefs();
   if(Array.isArray(d.pinnedCats)){pinnedCats=d.pinnedCats.filter(c=>cats.includes(c));localStorage.setItem('mealRotationPinnedCategoriesV1',JSON.stringify(pinnedCats))}
   if(Array.isArray(d.expandedCats)){expandedCats=d.expandedCats.filter(c=>cats.includes(c));localStorage.setItem('mealRotationExpandedCategoriesV1',JSON.stringify(expandedCats))}
   if(d.weekdayMealOverrides&&typeof d.weekdayMealOverrides==='object')weekdayMealOverrides=d.weekdayMealOverrides;
   if(d.mealPlans)restoreMealPlansFromBackup(d.mealPlans);
   if(typeof d.showMealPlanTabs==='boolean'){showMealPlanTabs=d.showMealPlanTabs;localStorage.setItem('mealRotationShowPlanTabsV1',String(showMealPlanTabs))}
   saveWeekdayCategories();saveWeekdayMealOverrides();
   if(d.categoryColors&&typeof d.categoryColors==='object'&&!Array.isArray(d.categoryColors)){categoryColors=Object.fromEntries(Object.entries(d.categoryColors).filter(([c,color])=>typeof c==='string'&&/^#[0-9a-fA-F]{6}$/.test(color)));saveCategoryColors()}
   weekdayColors=d.weekdayColors&&typeof d.weekdayColors==='object'&&!Array.isArray(d.weekdayColors)?Object.fromEntries(Object.entries(d.weekdayColors).filter(([day,color])=>weekdays.includes(day)&&/^#[0-9a-fA-F]{6}$/.test(color))):deriveWeekdayColors(categoryColors);saveWeekdayColors();
   if(d.timeDisplayPrefs){setTimeDisplayPrefs(d.timeDisplayPrefs);saveTimeDisplayPrefs()}
   active=cats.includes(d.active)?d.active:(cats[0]||'Soup');id=Math.max(0,...meals.map(m=>Number(m.id)||0))+1;editId=null;menuCat=null;
   localStorage.removeItem(COOKING_SESSIONS_KEY);cookingSessions={version:1,occurrences:{}};cookingStorageInvalid=false;
   localStorage.removeItem(OCCURRENCE_SCALES_KEY);occurrenceScales={version:1,occurrences:{}};scaleStorageInvalid=false;
   persist();render();panel.classList.add('hidden');settings.setAttribute('aria-expanded','false');if(legacyPhotoWarnings.length)showAppMessage(legacyPhotoWarnings.join(' '));
  }catch(e){alert('Backup rejected or restore failed: '+e.message+'. No changes were made if validation failed.')}
 };input.click();
};
let closeSettings=document.createElement('button');closeSettings.textContent='Close';closeSettings.onclick=async()=>{await finishSettings('ask');render()};let importBtn=document.createElement('button');importBtn.textContent='Import recipes';importBtn.title='Import recipes from a link, photo, text or file';importBtn.onclick=()=>openRecipeImportSourcePicker();const planGroup=subs.general;
 const planOption=document.createElement('label');planOption.className='settings-display-option settings-display-option-with-help';
 const planCheck=document.createElement('input');planCheck.type='checkbox';planCheck.setAttribute('role','switch');planCheck.className='preference-switch';planCheck.checked=showMealPlanTabs;
 planCheck.onchange=()=>{const apply=on=>{showMealPlanTabs=on;planCheck.checked=on;localStorage.setItem('mealRotationShowPlanTabsV1',String(on));renderList()};if(planCheck.checked||mealPlans.length<2){apply(planCheck.checked);return}planCheck.checked=true;const keep=id=>{if(id!==activePlanId)loadMealPlan(id,false);allMealsActive=false;groceryTabActive=false,aiTabActive=false;apply(false)};/* v609: the meal with the most scheduled meals is preselected (tie: Dinner); only one busy meal means no question */const counts=mealPlans.map(p=>({id:p.id,n:recipePlanEntries(p.id).length,dinner:/^dinner$/i.test(String(p.name||'').trim())})),busy=counts.filter(c=>c.n>0),best=[...counts].sort((a,b)=>(b.n-a.n)||(Number(b.dinner)-Number(a.dinner)))[0]?.id??activePlanId;if(busy.length<=1){keep(busy.length?busy[0].id:(counts.find(c=>c.dinner)?.id??activePlanId));return}chooseMealToKeep(keep,best)};
 const planCopy=document.createElement('span');planCopy.className='settings-display-option-copy';
 const planLabel=document.createElement('span');planLabel.id='mealPlanTabsLabel';planLabel.textContent='Use multiple meal tabs';
 const planHint=document.createElement('small');planHint.id='mealPlanTabsHint';planHint.className='settings-display-option-help';planHint.textContent='Plan breakfast, lunch, dinner, or your own meals separately.';
 planCheck.setAttribute('aria-labelledby',planLabel.id);planCheck.setAttribute('aria-describedby',planHint.id);
 planCopy.append(planLabel,planHint);planOption.append(planCheck,planCopy);planGroup.content.append(planOption);
 const recipeGroup=makeSettingsGroup('recipes','Import or share recipes'),recipeRow=document.createElement('div');recipeRow.className='settings-backup-controls';
 recipeRow.append(importBtn,exportRecipesBtn);const recipeHint=document.createElement('p');recipeHint.className='muted';recipeHint.textContent='';recipeHint.hidden=true;recipeGroup.content.append(recipeHint,recipeRow);panel.append(recipeGroup.details);
 panel.append(deletedRecipesSettingsGroup());
 const backupGroup=makeSettingsGroup('backups','Backups'),backupRow=document.createElement('div');backupRow.className='settings-backup-controls';backupRow.append(exportBtn,restoreBtn);const diagnostic=document.createElement('button');diagnostic.type='button';diagnostic.textContent='Export meal-date diagnostic';diagnostic.title='Read-only dates and assignment details for the selected meal plan; no recipe names or contents.';diagnostic.onclick=()=>exportRecipeBackup(occurrenceDateDiagnostic(),'meal-date-diagnostic.json');backupRow.append(diagnostic);const backupHint=document.createElement('p');backupHint.className='muted';backupHint.textContent='Save or restore your full collection, meal plans, progress and settings.';backupGroup.content.append(backupHint,backupRow);panel.append(backupGroup.details);
 panel.append(makeSettingsFooter());decoratePreferenceSwitches(panel);
 const help=document.createElement('button');help.id='help';help.className='iconbtn';help.title='Help and gestures';help.setAttribute('aria-label','Help and gestures');help.innerHTML='<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M9.6 9a2.5 2.5 0 1 1 4.2 1.8c-1.1 1-1.8 1.3-1.8 2.7M12 17h.01" stroke-linecap="round"/></svg>';help.onclick=()=>openHelpModal();actions.append(help);settings.onclick=async()=>{
 const opening=panel.classList.contains('hidden');if(opening)displaySectionsApplyExpiry();
 if(!opening){await finishSettings('ask');render();return}
 if(settingsBaseline!==null&&activeSettingsPanel==='lower'){
  await finishSettings('ask');render();document.getElementById('settings')?.click();return;
 }
 if(settingsBaseline===null)settingsBaseline=captureSettingsDraft();
 activeSettingsPanel='upper';
 renderTopSettingsPanel();topPanel.classList.remove('hidden');panel.insertBefore(topPanel,displayGroup.details);
 panel.classList.remove('hidden');settings.classList.add('active');settings.setAttribute('aria-expanded','true');requestAnimationFrame(()=>window.scrollTo({top:0,behavior:'instant'}));/* v662: the browser keeps the list steady when the panel opens above it, which pushed Settings off screen */
 };t.append(actions,panel,categoryRow);if(menuCat&&cats.includes(menuCat)){const menu=$('catmenu');categoryRow.append(menu)}if(splitPlanSettings()&&document.querySelector('#list .meal-plan-tabs'))document.querySelector('#list .meal-plan-tabs').after(categoryRow);if(keepSettingsOpen){settings.click();t.querySelectorAll('details[data-settings-group]').forEach(d=>{d.open=openSettingsGroups.has(d.dataset.settingsGroup)})}}// Capture the category before opening a dialog: a click on the dialog is outside
// the category toolbar and will clear menuCat via the document pointer handler.
function openCategoryDeleteDialog(category){
 if(isBuiltinSides(category)){showAppMessage('This is the built-in Sides group. You can rename or reorder it, but cannot delete it.');return}
 if(!category||!cats.includes(category))return;
 const count=meals.filter(m=>m.cat===category).length;
 const d=recipeBulkDialog('Delete “'+category+'” group?');d.overlay.id='categoryDeleteDialog';d.overlay.classList.add('recipe-delete-dialog');
 const overlay=d.overlay,panel=d.panel,heading=null;
 const explanation=document.createElement('p');explanation.textContent=count?count+' '+(count===1?'recipe':'recipes')+' in this group':'This group has no recipes.';explanation.className='recipe-bulk-names-line';explanation.style.cssText='font-size:17px;margin:4px 0 14px';
 const info=document.createElement('p');info.className='muted recipe-bulk-note';info.textContent='Recipes that exist only here are deleted with it; shared recipes stay in their other groups.';
 const choices=document.createElement('div');choices.className='recipe-delete-reasons';choices.setAttribute('role','radiogroup');choices.setAttribute('aria-label','What to do with the recipes');
 const radio=(value,label)=>{const row=document.createElement('label');row.className='recipe-bulk-choice';const input=document.createElement('input');input.type='radio';input.name='categoryDeleteMode';input.value=value;row.append(input,document.createTextNode(label));choices.append(row);return input};
 const keepRadio=radio('keep','Delete group, but keep recipes'),deleteRadio=radio('delete','Delete group and its recipes');keepRadio.checked=true;keepRadio.closest('label').classList.add('recommended-choice');/* v601: the safe choice is first and outlined */
 const UNASSIGNED='__unassigned__',NEW_GROUP='__create_new_category__';
 const options=cats.filter(c=>c!==category);
 const destination={value:UNASSIGNED};
 const destLabel=value=>value===UNASSIGNED?'Unassigned':value===NEW_GROUP?'New group…':value;
 const moveLabel=document.createElement('div');moveLabel.textContent='Move recipes to:';moveLabel.style.cssText='font-size:14px;margin-top:2px';
 const destButton=document.createElement('button');destButton.type='button';destButton.className='smallbtn';destButton.setAttribute('aria-label','Move recipes to group');destButton.style.cssText='display:flex;align-items:center;justify-content:space-between;gap:8px;width:100%;min-height:44px;padding:9px 12px;font-size:16px;text-align:left';
 const destText=document.createElement('span');const destChevron=document.createElementNS('http://www.w3.org/2000/svg','svg');destChevron.setAttribute('viewBox','0 0 24 24');destChevron.setAttribute('width','20');destChevron.setAttribute('height','20');destChevron.setAttribute('fill','none');destChevron.setAttribute('stroke','currentColor');destChevron.setAttribute('stroke-width','2');destChevron.setAttribute('stroke-linecap','round');destChevron.setAttribute('stroke-linejoin','round');destChevron.innerHTML='<path d="m6 9 6 6 6-6"/>';destButton.append(destText,destChevron);
 const newName=document.createElement('input');newName.type='text';newName.setAttribute('aria-label','New group name');newName.placeholder='New group name';newName.style.cssText='display:none;width:100%;min-height:44px;padding:9px;border:1px solid #ccc;border-radius:9px;background:#fff;color:#242424';
 const moveControls=document.createElement('div');moveControls.style.cssText='display:flex;flex-direction:column;gap:10px;margin:8px 0 10px';
 const error=document.createElement('div');error.setAttribute('role','alert');error.style.cssText='display:none;font-size:13px;color:#a33';
 const syncNew=()=>{destText.textContent=destLabel(destination.value);newName.style.display=destination.value===NEW_GROUP?'block':'none';error.style.display='none';moveControls.style.display=keepRadio.checked?'flex':'none'};
 destButton.onclick=()=>{
  const picker=recipeBulkDialog('Move recipes to'),list=document.createElement('div');list.className='meal-group-picker-options';list.setAttribute('role','radiogroup');list.setAttribute('aria-label','Move recipes to group');
  for(const value of [UNASSIGNED,...options,NEW_GROUP]){const row=document.createElement('label'),input=document.createElement('input'),text=document.createElement('span');input.type='radio';input.name='categoryDeleteDestination';input.value=value;input.checked=destination.value===value;text.textContent=destLabel(value);row.append(input,text);input.onchange=()=>{destination.value=value;syncNew();picker.close();if(value===NEW_GROUP)newName.focus()};list.append(row)}
  picker.panel.append(list);
 };
 keepRadio.onchange=deleteRadio.onchange=syncNew;syncNew();
 function finish(kind,target){
  if(!cats.includes(category)){d.close();return}
  if(kind==='move'){
   if(target===NEW_GROUP){target=newName.value.trim();if(!target){error.textContent='Enter a name for the new group.';error.style.display='block';newName.focus();return}}
   if(target!==UNASSIGNED){const existing=cats.find(c=>c.toLowerCase()===target.toLowerCase());if(existing)target=existing;if(target===category){error.textContent='Choose a different group.';error.style.display='block';return}}
  }
  try{removeMealCategory(category,kind,target)}catch(e){error.textContent='Could not update group. No changes saved.';error.style.display='block';return}
  d.close();
 }
 const confirm=document.createElement('button');confirm.type='button';confirm.className='smallbtn';setIconButton(confirm,'save','Confirm deleting group');
 const cancel=document.createElement('button');cancel.type='button';cancel.className='smallbtn';setIconButton(cancel,'cancel','Cancel group deletion');
  confirm.onclick=()=>count&&keepRadio.checked?finish('move',destination.value):finish('delete',null);
 cancel.onclick=()=>d.close();
 const actions=document.createElement('div');actions.className='meal-unified-actions';actions.append(confirm,cancel);
 moveControls.append(moveLabel,destButton,newName,error);
 panel.append(explanation);if(count){choices.append(moveControls);panel.append(choices,info)}else panel.append(error);panel.append(actions);
 (count?keepRadio:confirm).focus({preventScroll:true});overlay.onkeydown=e=>{if(e.key==='Escape'){e.preventDefault();d.close()}if(e.key==='Tab'){const controls=[...panel.querySelectorAll('button,input,select')].filter(el=>el.getClientRects().length&&!el.disabled),first=controls[0],last=controls.at(-1);if(e.shiftKey&&document.activeElement===first){e.preventDefault();last?.focus()}else if(!e.shiftKey&&document.activeElement===last){e.preventDefault();first?.focus()}}};
}
function removeMealCategory(category,action,target){
 if(isBuiltinSides(category))throw Error('The built-in Sides group can be renamed or reordered, but cannot be deleted.');
 if(!cats.includes(category)||!['delete','move'].includes(action))return;
 if(action==='move'&&(!target||target===category))throw Error('Invalid destination group');
 if(recipeBulkBusy)throw Error('Another recipe update is in progress.');
 if(groceryCheckStorageInvalid||cookingStorageInvalid||scaleStorageInvalid)throw Error('Saved progress could not be read. Export a backup before changing groups.');
 const stored=recipeBulkBackupAPI.capture();recipeBulkBackupAPI.validate(stored);
 const before=JSON.parse(captureState()),raw=JSON.parse(JSON.stringify({sessions:cookingSessions,scales:occurrenceScales})),selections=JSON.parse(localStorage.getItem('mealRotationSelectedIngredientsV1')||'{}');
 const memory={cats,active,meals,masterGroupOrder,weekdayCategories,weekdayMealOverrides,weekdayRecipeFilters,pinnedCats,expandedCats,topCounts,categoryColors,weekdayColors,mealPlans,editId,menuCat,cookingSessions,occurrenceScales,groceryOccurrenceChecks,previouslyActiveLinkedIds,cookingScheduleSignature,recipeStates:new Map(cookingRecipeStates)};
 recipeBulkBusy=true;
 try{
  bulkRecipeStorageDraft=new Map(Array.from({length:mealBulkStorageBase.length},(_,i)=>{const key=mealBulkStorageBase.key(i);return [key,mealBulkStorageBase.getItem(key)]}));
  ({cats,active,meals,masterGroupOrder,weekdayCategories,weekdayMealOverrides,weekdayRecipeFilters,pinnedCats,expandedCats,topCounts,categoryColors,weekdayColors,mealPlans}=JSON.parse(JSON.stringify(before)));
  cookingSessions=JSON.parse(JSON.stringify(raw.sessions));occurrenceScales=JSON.parse(JSON.stringify(raw.scales));groceryOccurrenceChecks=JSON.parse(JSON.stringify(before.groceryOccurrenceChecks));previouslyActiveLinkedIds=new Set(previouslyActiveLinkedIds);
  const groceryBefore=captureGroceryCheckStates();removeMealCategoryMutation(category,action,target);
  before.groupUndoGrocery=captureGroupGroceryUndo(groceryBefore,before);
  // Reuse dependency-aware occurrence restoration: recover removed or changed
  // contexts and remove contexts created by the group operation on Undo.
  const keys=new Set();for(const [prior,current]of [[raw.sessions.occurrences,cookingSessions.occurrences],[raw.scales.occurrences,occurrenceScales.occurrences]])for(const key of new Set([...Object.keys(prior),...Object.keys(current)]))if(JSON.stringify(prior[key])!==JSON.stringify(current[key]))keys.add(key);
  before.skippedCookingState={keys:[...keys],sessions:raw.sessions.occurrences,scales:raw.scales.occurrences};
  const nextSelections=JSON.parse(localStorage.getItem('mealRotationSelectedIngredientsV1')||'{}');before.groupUndoIngredientSelections={};for(const key of new Set([...Object.keys(selections),...Object.keys(nextSelections)]))if(JSON.stringify(selections[key])!==JSON.stringify(nextSelections[key]))before.groupUndoIngredientSelections[key]=Object.hasOwn(selections,key)?selections[key]:null;
  const proposed=recipeBulkBackupAPI.capture();recipeBulkBackupAPI.validate(proposed);bulkRecipeStorageDraft=null;
  recipeBulkBackupAPI.restore(proposed,{id:'group:'+JSON.stringify([category,action,target]),kind:'group-removal',ownerId:null,retry:()=>removeMealCategory(category,action,target)});
  snapshot(JSON.stringify(before));
 }catch(error){
  bulkRecipeStorageDraft=null;({cats,active,meals,masterGroupOrder,weekdayCategories,weekdayMealOverrides,weekdayRecipeFilters,pinnedCats,expandedCats,topCounts,categoryColors,weekdayColors,mealPlans,editId,menuCat,cookingSessions,occurrenceScales,groceryOccurrenceChecks,previouslyActiveLinkedIds,cookingScheduleSignature}=memory);cookingRecipeStates.clear();for(const [key,value]of memory.recipeStates)cookingRecipeStates.set(key,value);throw error;
 }finally{bulkRecipeStorageDraft=null;recipeBulkBusy=false}
 render();document.getElementById('categoryDeleteDialog')?.remove();
}
function removeMealCategoryMutation(category,action,target){
 if(!cats.includes(category)||!['delete','move'].includes(action))return;
 const move=action==='move';
 if(move&&(!target||target===category))throw new Error('Invalid destination group');
 if(!removeMasterGroupOrder(category))throw Error('Group order could not be saved');
 const wasPinned=pinnedCats.includes(category),wasExpanded=expandedCats.includes(category);
 const unassigned=move&&target==='__unassigned__';
 if(move){
  if(!unassigned&&!cats.includes(target))cats.push(target);
  // A recipe can already be linked to the destination category. Reuse that
  // entry rather than making a duplicate and preserve its grocery selections.
  const existingByIdentity=new Map();
  for(const meal of meals.filter(m=>m.cat===target)){
   const identity=meal.importSourceId?'source:'+meal.importSourceId:meal.linkGroup?'group:'+meal.linkGroup:null;
   if(identity&&!existingByIdentity.has(identity))existingByIdentity.set(identity,meal);
  }
  const redundantIds=new Set();
  let selected=null;
  try{const value=JSON.parse(localStorage.getItem('mealRotationSelectedIngredientsV1')||'{}');if(value&&typeof value==='object'&&!Array.isArray(value))selected=value}catch(e){}
  for(const meal of meals.filter(m=>m.cat===category)){
   const identity=meal.importSourceId?'source:'+meal.importSourceId:meal.linkGroup?'group:'+meal.linkGroup:null;
   const duplicate=identity?existingByIdentity.get(identity):null;
   const sharedElsewhere=unassigned&&identity&&meals.some(o=>o!==meal&&o.cat!==category&&(meal.importSourceId?o.importSourceId===meal.importSourceId:o.linkGroup===meal.linkGroup));
   if(sharedElsewhere)redundantIds.add(meal.id);
   else if(duplicate){
    redundantIds.add(meal.id);
    if(selected&&Array.isArray(selected[String(meal.id)])){
     const oldSelection=Array.isArray(selected[String(duplicate.id)])?selected[String(duplicate.id)]:[];
     selected[String(duplicate.id)]=[...new Set([...oldSelection,...selected[String(meal.id)]])];
    }
   }else{
    meal.cat=unassigned?'':target;
    if(unassigned)meal.rotation=false;
    if(identity)existingByIdentity.set(identity,meal);
   }
  }
  if(redundantIds.size)meals=meals.filter(m=>!redundantIds.has(m.id));
  if(selected)try{localStorage.setItem('mealRotationSelectedIngredientsV1',JSON.stringify(selected))}catch(e){}
 }else{
  // This removes category memberships. Other linked category entries survive.
  meals=meals.filter(m=>m.cat!==category);
 }
 removeGroupIdentity(category);cats=cats.filter(c=>c!==category);
 // Entries with only one remaining category no longer need a link group.
 const groupCounts=new Map();
 for(const m of meals)if(m.linkGroup)groupCounts.set(m.linkGroup,(groupCounts.get(m.linkGroup)||0)+1);
 for(const m of meals)if(m.linkGroup&&groupCounts.get(m.linkGroup)===1)m.linkGroup='';
 for(const day of weekdays){
  const original=(Array.isArray(weekdayCategories[day])?weekdayCategories[day]:[weekdayCategories[day]]).filter(Boolean);
  if(!original.includes(category))continue;
  weekdayCategories[day]=[...new Set(original.flatMap(c=>c===category?(move&&!unassigned?[target]:[]):[c]))];
  clearWeekdayOverride(day,category);
  if(original[0]===category)delete weekdayMealOverrides[day];
}

 saveWeekdayCategories();saveWeekdayMealOverrides();updateOtherMealPlansForCategory(category,move&&!unassigned?target:null);
 pinnedCats=pinnedCats.filter(c=>c!==category);
 expandedCats=expandedCats.filter(c=>c!==category);
 if(move&&!unassigned&&!pinnedCats.includes(target)&&!expandedCats.includes(target)){
  (wasPinned?pinnedCats:expandedCats).push(target);
 }
 try{localStorage.setItem('mealRotationPinnedCategoriesV1',JSON.stringify(pinnedCats));localStorage.setItem('mealRotationExpandedCategoriesV1',JSON.stringify(expandedCats))}catch(e){}
 delete topCounts[category];saveTopCounts();
 delete categoryColors[category];saveCategoryColors();
 if(active===category||!cats.includes(active))active=move&&!unassigned?target:(cats[0]||'');
 editId=null;menuCat=null;
 persist();
}
function renameCategoryDirect(categoryToRename){
  if(!cats.includes(categoryToRename))return;
  (async()=>{const n=await appDialog('Rename group',categoryToRename,'prompt');if(n&&n.trim()&&cats.includes(categoryToRename)&&!cats.includes(n.trim()))renameMealGroup(categoryToRename,n.trim())
  })();
}
function renameMealGroup(categoryToRename,n,record=true,redraw=true){
if(record)snapshot();let old=categoryToRename;if(!renameMasterGroupOrder(old,n.trim()))return;renameGroupIdentity(old,n.trim());renameDependentGroupState(old,n.trim());cats[cats.indexOf(old)]=n.trim();if(categoryColors[old]){categoryColors[n.trim()]=categoryColors[old];delete categoryColors[old];saveCategoryColors()}meals.forEach(m=>{if(m.cat===old)m.cat=n.trim()});pinnedCats=pinnedCats.map(c=>c===old?n.trim():c);expandedCats=expandedCats.map(c=>c===old?n.trim():c);mealPlans.forEach(p=>{if(Array.isArray(p.pinnedDisplayOrder))p.pinnedDisplayOrder=p.pinnedDisplayOrder.map(c=>c===old?n.trim():c)});try{localStorage.setItem('mealRotationPinnedCategoriesV1',JSON.stringify(pinnedCats));localStorage.setItem('mealRotationExpandedCategoriesV1',JSON.stringify(expandedCats))}catch(e){}weekdays.forEach(day=>{weekdayCategories[day]=(Array.isArray(weekdayCategories[day])?weekdayCategories[day]:[weekdayCategories[day]]).filter(Boolean).map(c=>c===old?n.trim():c);if(weekdayMealOverrides[weekdaySlotKey(day,old)]!==undefined){weekdayMealOverrides[weekdaySlotKey(day,n.trim())]=weekdayMealOverrides[weekdaySlotKey(day,old)];delete weekdayMealOverrides[weekdaySlotKey(day,old)]}});saveWeekdayMealOverrides();saveWeekdayCategories();updateOtherMealPlansForCategory(old,n.trim());active=n.trim();menuCat=n.trim();copyMasterSectionExpansion(old,n.trim());if(recipeBulkMode&&recipeBulkSourceGroup===old){recipeBulkSourceGroup=n.trim();if(recipeBulkFocus)recipeBulkFocus.cat=n.trim();if(recipeBulkFilter)recipeBulkFilter.groups=recipeBulkFilter.groups.map(group=>group===old?n.trim():group)}if(masterExpandedCategories.delete(old))masterExpandedCategories.add(n.trim());if(redraw)render();
}
function renderMenu(){let box=$('catmenu');if(!box)return;box.innerHTML='';if(!showTop||!menuCat||!cats.includes(menuCat)){box.classList.add('hidden');return}box.classList.remove('hidden');const categoryRow=document.getElementById('categoryButtons');if(categoryRow)categoryRow.append(box);function arrow(direction,label){let b=document.createElement('button');b.className='arrow iconbtn';b.title=label;b.setAttribute('aria-label',label);b.innerHTML=direction<0?'<svg viewBox="0 0 24 24"><path d="M19 12H5M11 6l-6 6 6 6"/></svg>':'<svg viewBox="0 0 24 24"><path d="M5 12h14m-6-6 6 6-6 6"/></svg>';b.onclick=()=>{
  const ordered=getCategoryButtonOrder();
  const i=ordered.indexOf(menuCat),j=i+direction;
  if(j<0||j>=ordered.length)return;
  snapshot();
  if(showTop&&Array.isArray(mealPlans.find(p=>p.id===activePlanId)?.pinnedDisplayOrder)){
    [ordered[i],ordered[j]]=[ordered[j],ordered[i]];
    mealPlans.find(p=>p.id===activePlanId).pinnedDisplayOrder=ordered;
    saveActiveMealPlan();
  }else{
    const a=cats.indexOf(menuCat),b=a+direction;
    if(b<0||b>=cats.length)return;
    [cats[a],cats[b]]=[cats[b],cats[a]];
  }
  renderTabs();renderMenu();
 };box.append(b)}arrow(-1,'Move group left');arrow(1,'Move group right');[['Rename',()=>renameCategoryDirect(menuCat)],['Delete',()=>{const selectedCategory=menuCat;openCategoryDeleteDialog(selectedCategory)}],['Cancel',()=>{menuCat=null;renderMenu()}]].forEach(([txt,fn])=>{let b=document.createElement('button');b.className='smallbtn';setIconButton(b,txt==='Rename'?'rename':txt==='Delete'?'delete':'cancel',txt);b.onclick=fn;box.append(b)})}function bindRenameLongPress(name,m){
  let timer=null,ingredientHeld=false,pressActive=false;
  const stopTimer=()=>{clearTimeout(timer);timer=null};
  name.addEventListener('pointerdown',e=>{
    if(e.pointerType==='mouse'&&e.button!==0)return;
    stopTimer();pressActive=true;ingredientHeld=false;
    // Recognize the long press, but don't create the popup beneath a finger
    // that is still pressed. That could start a second ingredient-row gesture.
    timer=setTimeout(()=>{if(pressActive)ingredientHeld=true},550);
  });
  name.addEventListener('pointerup',e=>{
    stopTimer();
    const shouldOpen=pressActive&&ingredientHeld;
    pressActive=false;
    if(shouldOpen){e.preventDefault();openTopIngredientChooser(m)}
  });
  ['pointerleave','pointercancel'].forEach(ev=>name.addEventListener(ev,()=>{stopTimer();pressActive=false}));
  name.addEventListener('click',e=>{
    if(ingredientHeld){e.preventDefault();e.stopImmediatePropagation();ingredientHeld=false}
  },true);
  name.oncontextmenu=e=>e.preventDefault();
}
function ingredientKey(line){return String(line??'').normalize('NFKC').trim().replace(/\s+/g,' ').toLowerCase()}
// A single whole-week allocation is used by every group and meal-plan tab.
// Keep manual choices and established automatic slots before filling new openings.
function recipeLastCookedTime(meal){
 const time=meal?.lastCooked?new Date(meal.lastCooked).getTime():NaN;
 if(!Number.isFinite(time))return null;const day=new Date(time);day.setHours(0,0,0,0);return day.getTime();
}
// Recipe favorites share one deterministic weighted selector with normal cycling.
// Rendering only reads credits. Explicit outgoing occurrences advance them.
function favoriteRotationPool(category,labels,library,plan,eligible=null){
 if(!groupUsesRotation(category))return null;
 const pool=eligible||library.filter(m=>recipeStatus(m)==='rotation'&&m.cat===category&&recipeMatchesFilters(m,labels));
 if(!plan||pool.length<2||!pool.some(m=>m.favorite===true))return null;
 const key=JSON.stringify([category,[]]),signature=JSON.stringify(pool.map(m=>[String(m.id),m.favorite===true?2:1]).sort((a,b)=>a[0].localeCompare(b[0])));
 const stored=plan.favoriteRotationScores?.[key],scores=stored?.signature===signature&&stored.scores&&typeof stored.scores==='object'?stored.scores:{};
 return {pool,key,signature,scores};
}
function advanceFavoriteRotation(plan,category,outgoing,labels=[],library=meals){
 const state=favoriteRotationPool(category,labels,library,plan);if(!state||!state.pool.some(m=>String(m.id)===String(outgoing.id)))return;
 const scores={},total=state.pool.reduce((sum,m)=>sum+(m.favorite===true?2:1),0);
 for(const m of state.pool){const id=String(m.id),prior=Number.isFinite(state.scores[id])?state.scores[id]:0;scores[id]=prior+(m.favorite===true?2:1)-(id===String(outgoing.id)?total:0)}
 plan.favoriteRotationScores={...(plan.favoriteRotationScores||{}),[state.key]:{signature:state.signature,scores}};return state.signature;
}
function restoreFavoriteRotationTurns(previous,desired){
 for(const turn of previous.favoriteRotationTurns||[]){if(!desired.some(item=>item.planId===turn.planId&&item.day===turn.day&&item.cat===(turn.slotCat||turn.cat)))continue;const plan=mealPlans.find(p=>p.id===turn.planId),state=favoriteRotationPool(turn.cat,[],meals,plan);if(!state||state.signature!==turn.signature)continue;const scores={},total=state.pool.reduce((sum,m)=>sum+(m.favorite===true?2:1),0);for(const m of state.pool){const id=String(m.id),prior=Number.isFinite(state.scores[id])?state.scores[id]:0;scores[id]=prior-(m.favorite===true?2:1)+(id===turn.mealId?total:0)}plan.favoriteRotationScores={...(plan.favoriteRotationScores||{}),[state.key]:{signature:state.signature,scores}}}
}
function refreshFavoriteButtons(){for(const b of document.querySelectorAll('[data-recipe-favorite]')){const meal=meals.find(m=>String(m.id)===b.dataset.recipeFavorite);if(!meal)continue;b.setAttribute('aria-pressed',String(meal.favorite===true));const label=(meal.favorite===true?'Remove from favorites: ':'Add to favorites: ')+(meal.name||'Recipe');b.setAttribute('aria-label',label);b.title=label}}
function toggleRecipeFavorite(meal){
 markCardControlUsed('favorite');snapshot();preserveOtherMealPlanChoices(null,null);assignSharedRecipeFields(meal,{favorite:meal.favorite===true?undefined:true});
 persist();renderList();refreshFavoriteButtons();if(recipeViewer)recipeViewer.contentChanged=true;
}
function recipeFavoriteButton(meal){
 const b=document.createElement('button');b.type='button';b.className='recipe-personal-icon recipe-favorite-toggle';b.dataset.recipeFavorite=String(meal.id);b.setAttribute('aria-pressed',String(meal.favorite===true));setRecipeToolbarIcon(b,'heart',(meal.favorite===true?'Remove from favorites: ':'Add to favorites: ')+(meal.name||'Recipe'));
 b.onclick=e=>{e.preventDefault();e.stopPropagation();const current=meals.find(m=>String(m.id)===String(meal.id));if(current)toggleRecipeFavorite(current)};
 for(const event of ['pointerdown','pointerup','touchstart','touchend','dblclick'])b.addEventListener(event,e=>e.stopPropagation());return b;
}
function bindRecipePersonalName(name,meal,showFavorite=true){
 const target=name.parentElement?.classList.contains('recipe-name-with-timer')?name.parentElement:name;
 const wrap=document.createElement('span');wrap.className='recipe-personal-name';target.replaceWith(wrap);wrap.append(target);if(showFavorite&&meal.favorite===true)wrap.append(recipeFavoriteButton(meal));
}

// Plan ahead: a recipe planned within the next three weeks of this plan's week is ranked last for automatic
// picks (a soft preference, never a removal, so slots don't go empty; manual choices are untouched).
function deferPlannedRecipes(plan,list){
 if(!plan||typeof plannedMealsFor!=='function'||!list.length)return list;
 try{const start=mealPlanWeekStart(plan),end=new Date(start);end.setDate(end.getDate()+20);const from=cookingLocalDate(start),to=cookingLocalDate(end),soon=new Set(plannedMealsFor(plan.id).filter(p=>p.date>=from&&p.date<=to).map(p=>String(p.mealId)));
  return soon.size?[...list.filter(m=>!soon.has(String(m.id))),...list.filter(m=>soon.has(String(m.id)))]:list}catch(e){return list}
}
// v447: while next week is being chosen, a recipe that is on the outgoing week in ANY slot (even a manual choice
// on another group's day, e.g. a Weekend recipe put on a Rice day) goes last for automatic picks: a soft preference,
// so small groups still fill. Regulars that were scheduled normally are already sent to the back of their queue.
function deferOutgoingWeekRecipes(list){
 const recent=rotationRecentCookTimes;if(!recent?.size||!list.length)return list;
 const onWeek=m=>recent.has(String(m.id))||!!(m.linkGroup&&recent.has('linked:'+m.linkGroup));
 return [...list.filter(m=>!onWeek(m)),...list.filter(onWeek)];
}
// While next week is being chosen, a meal on the outgoing week's plan counts as cooked on its scheduled day,
// so it goes behind waiting recipes instead of repeating straight away. Never stored; Last cooked is unchanged.
let rotationRecentCookTimes=null,rotationPendingCookTimes=null;
function rotationRankTime(meal){const own=recipeLastCookedTime(meal),recent=rotationRecentCookTimes?.get(String(meal?.id))??(meal?.linkGroup?rotationRecentCookTimes?.get('linked:'+meal.linkGroup):undefined);return recent!=null&&(own==null||recent>own)?recent:own}
function outgoingWeekCookTimes(plans){const times=new Map(),note=(key,time)=>times.set(key,Math.max(times.get(key)??-Infinity,time));for(const plan of plans){const start=mealPlanWeekStart(plan);for(const entry of getDisplayedWeekdayMealsForPlan(plan)){if(entry.scheduleOnly||!entry.meal||entry.meal.temporaryMeal)continue;const day=new Date(cookingDateInWeek(entry.day,start));day.setHours(0,0,0,0);note(String(entry.meal.id),day.getTime());if(entry.meal.linkGroup)note('linked:'+entry.meal.linkGroup,day.getTime())}}return times}
// Regulars queue (2026-11-23): each weekly group's Regulars are ONE saved queue, kept as their order in meals.
// A recipe holds its place once meal.queuedCatV1===meal.cat; recipes without a place yet (new, just moved to
// Regulars, or never sorted) sit on top, oldest-cooked first. Weekdays take from the top; the Meal Groups list
// shows the same order; Start next week sends cooked meals to the bottom (favorites two thirds down).
function queueLastCookedCompare(a,b){const x=rotationRankTime(a),y=rotationRankTime(b);return x===null?(y===null?0:-1):y===null?1:x-y}
function regularsQueue(category,library=meals){
 const all=library.filter(m=>recipeStatus(m)==='rotation'&&m.cat===category);
 return [...all.filter(m=>m.queuedCatV1!==category).sort(queueLastCookedCompare),...all.filter(m=>m.queuedCatV1===category)];
}
function writeRegularsQueue(category,order){
 const slots=[];meals.forEach((m,i)=>{if(recipeStatus(m)==='rotation'&&m.cat===category)slots.push(i)});
 if(slots.length!==order.length||new Set(order).size!==order.length)return false;
 slots.forEach((slot,i)=>{meals[slot]=order[i];order[i].queuedCatV1=category});return true;
}
function placeRotatedOut(category,outgoing){
 const ids=new Set(outgoing.map(m=>String(m.id))),list=regularsQueue(category).filter(m=>!ids.has(String(m.id))),gone=regularsQueue(category).filter(m=>ids.has(String(m.id)));
 for(const m of gone.filter(m=>m.favorite!==true))list.push(m);
 for(const m of gone.filter(m=>m.favorite===true))list.splice(Math.round(list.length*2/3),0,m);
 writeRegularsQueue(category,list);
}
// Reordering never changes this week by itself: this week's automatic picks for the group are kept as they are.
function holdGroupWeek(category){
 saveActiveMealPlan(false);
 for(const plan of mealPlans){
  const active=plan.id===activePlanId,overrides=active?weekdayMealOverrides:(plan.weekdayMealOverrides=plan.weekdayMealOverrides||{});
  for(const entry of getDisplayedWeekdayMealsForPlan(plan)){
   if(entry.cat!==category||entry.linkedTo!=null||entry.scheduleOnly||entry.occasional||!entry.meal||entry.meal.cat!==category||String(entry.meal.id).startsWith('empty:'))continue;
   const key=weekdaySlotKey(entry.day,entry.cat),choice=plan.cycleSlotChoices?.[key];if(choice&&String(choice.mealId)===String(entry.meal.id)&&(choice.retain||choice.substitution))continue;
   overrides[key]=String(entry.meal.id);plan.cycleSlotChoices={...(plan.cycleSlotChoices||{}),[key]:{...(choice||{}),mealId:String(entry.meal.id),parentId:'',retain:true,substitution:false,blockedParents:choice?.blockedParents||[]}};
  }
 }
 saveWeekdayMealOverrides();
}
function reorderQueueRecipe(meal,target,before){
 if(!meal||!target||meal===target||meal.cat!==target.cat||recipeStatus(meal)!=='rotation'||recipeStatus(target)!=='rotation')return;
 const state=captureState(),category=meal.cat;holdGroupWeek(category);
 const order=regularsQueue(category).filter(m=>m!==meal),at=order.indexOf(target);if(at<0)return;order.splice(before?at:at+1,0,meal);
 if(!writeRegularsQueue(category,order))return;snapshot(state);persist();saveActiveMealPlan();renderList();
 if(regularsQueue(category)[0]===meal){const top=history.at(-1);offerQueueSwap(meal,()=>{if(history.at(-1)!==top)return;const target=JSON.parse(history.pop());redoHistory.push(captureHistoryCounterpart(target));restoreState(target)})}
}
// Dragged to the very top: offer it for this week's next not-yet-cooked meal of that group (user, 2026-11-23).
// Radio choice + check/X; X (or tapping outside / Escape) undoes the drag.
function offerQueueSwap(meal,cancelDrag){
 const plan=mealPlans.find(p=>p.id===activePlanId);if(!plan)return;const entries=getDisplayedWeekdayMealsForPlan(plan);
 if(entries.some(e=>String(e.meal?.id)===String(meal.id)))return;const today=cookingLocalDate(new Date());
 const slot=entries.filter(e=>e.cat===meal.cat&&e.linkedTo==null&&!e.scheduleOnly&&!e.occasional&&e.meal&&!String(e.meal.id).startsWith('empty:')).map(e=>({e,date:cookingLocalDate(scheduledOccurrenceDate({...e,planId:plan.id},plan.rotationCalendar))})).filter(x=>x.date>=today&&!cookingSession(cookingContext(plan.id,x.e.day,x.e.cat,x.e.meal,null))?.cookedDate).sort((a,b)=>a.date<b.date?-1:a.date>b.date?1:0)[0];
 if(!slot)return;
 const d=recipeBulkDialog((meal.name||'This recipe')+' is up next',null,true);d.panel.classList.add('serving-add-dialog');
 const name='queueSwap'+Date.now(),options=document.createElement('div');options.style.cssText='display:flex;flex-direction:column;gap:12px;margin:12px 0 4px';let replace=false;
 for(const [value,text] of [[true,'Replace this '+slot.e.day+"'s "+(slot.e.meal.name||'meal')],[false,"Don't change this week"]]){
  const label=document.createElement('label'),radio=document.createElement('input');radio.type='radio';radio.name=name;radio.checked=value===false;radio.onchange=()=>{replace=value};
  label.style.cssText='display:flex;align-items:flex-start;gap:10px;font-size:16px;line-height:1.3';radio.style.cssText='flex:none;margin:2px 0 0;width:20px;height:20px';label.append(radio,document.createTextNode(text));options.append(label)}
 d.panel.append(options);
 const cancel=()=>{d.close();cancelDrag?.()};
 d.overlay.onclick=e=>{if(e.target===d.overlay)cancel()};
 d.overlay.addEventListener('keydown',e=>{if(e.key==='Escape'){e.preventDefault();e.stopImmediatePropagation();cancel()}},true);
 servingDialogFooter(d,'Apply',()=>{d.close();if(replace&&meals.includes(meal))applyManualWeekdayMeal(slot.e.day,meal.cat,meal,null)},cancelDrag);
}
function automaticRecipeCandidates(category,labels=[],library=meals,plan=null,derived=null){
 const cacheKey=derived&&JSON.stringify([plan?.id||'',category,labels]);if(derived?.candidates.has(cacheKey))return [...derived.candidates.get(cacheKey)];
 if(!groupUsesRotation(category))return [];
 const ordered=regularsQueue(category,library).filter(meal=>recipeMatchesFilters(meal,labels));
 {const result=deferOutgoingWeekRecipes(deferPlannedRecipes(plan,ordered));if(derived)derived.candidates.set(cacheKey,result);return [...result]}
 const credit=m=>(Number.isFinite(weighted.scores[String(m.id)])?weighted.scores[String(m.id)]:0)+(m.favorite===true?2:1);
 const result=deferPlannedRecipes(plan,ordered.sort((a,b)=>credit(b)-credit(a)));if(derived)derived.candidates.set(cacheKey,result);return [...result];
}
// v559 (her 2026-12-01 note): one week never shows the same recipe twice, even from two groups (a shared copy or two
// recipes with the same name). A soft rule: a twin is used only when a group has nothing else.
function weekTwinKeys(m){return [sharedRecipeIdentity(m),'name:'+String(m?.name||'').normalize('NFKD').replace(/[\u0300-\u036f]/g,'').toLowerCase().replace(/[^a-z0-9]+/g,' ').trim()]}
// v588: across meal tabs the same recipe (or its shared copy / same name) is avoided on the same day; soft, like the week rule.
function sameDayOtherTab(slots,slot,meal){const keys=weekTwinKeys(meal);return slots.some(o=>o!==slot&&o.meal&&o.day===slot.day&&String(o.plan.id)!==String(slot.plan.id)&&(String(o.meal.id)===String(meal.id)||weekTwinKeys(o.meal).some(k=>keys.includes(k))))}
function weekTwinTaken(slots,slot,meal){const keys=weekTwinKeys(meal);return slots.some(o=>o!==slot&&o.meal&&String(o.meal.id)!==String(meal.id)&&weekTwinKeys(o.meal).some(k=>keys.includes(k)))}
function allocateScheduledWeek(library,categories,plans,days,reservedPlanId=null,reservedByGroup=null){
 // These derived values are valid only within this immutable allocation, never across edits.
 const derived={candidates:new Map(),matches:new Map()},slots=[],occasional=[],used=new Set(),result=new Map(plans.map(plan=>[String(plan.id),[]]));
 for(const plan of plans)for(const day of days){
  const raw=plan.weekdayCategories?.[day],groups=[...new Set((Array.isArray(raw)?raw:[raw]).filter(cat=>categories.includes(cat)))];
  const once=library.find(meal=>String(meal.id)===String(plan.occasionalMeals?.[day]));
  if(once){occasional.push({plan,day,cat:once.cat,meal:once,occasional:true});used.add(String(once.id))}
  for(const cat of groups){
   const key=weekdaySlotKey(day,cat),choice=plan.cycleSlotChoices?.[key];if(choice?.empty===true)continue;
   const chosen=plan.weekdayMealOverrides?.[key]??(groups[0]===cat?plan.weekdayMealOverrides?.[day]:undefined);
   const manual=manualWeekdayMealChoice(plan,day,cat)||(isBuiltinSides(cat)&&chosen!=null&&builtinSideProvenance(plan,day,cat,chosen)!=='automatic'),possible=automaticRecipeCandidates(cat,plan.weekdayRecipeFilters?.[key]||[],library,plan,derived).filter(m=>!choice?.skipReplacement||!(choice.excludedMealIds||[]).includes(String(m.id)));
   const dependent=isBuiltinSides(cat)||!!pairedMainGroup(plan,day,cat),preferred=(manual||dependent?library:possible).find(meal=>String(meal.id)===String(chosen)&&(manual||meal.rotation||choice?.parentId)&&(manual||dependent||choice?.retain||choice?.skipReplacement||choice?.avoidMealId||choice?.parentId||String(possible[0]?.id)===String(chosen)));
   slots.push({plan,day,cat,key,choice,possible,preferred,dependent,manual:manual&&!!preferred,meal:null});
  }
 }
 const pendingSides=slots.filter(slot=>slot.dependent&&!slot.manual);for(const slot of pendingSides)slots.splice(slots.indexOf(slot),1);
 // The same recipe twice in one group in one week is never wanted when the later slot only holds an automatic replacement (substitution); that slot picks again. Picks the user made themselves stay exact.
 const seenManual=new Map();for(const slot of slots){if(!slot.manual)continue;const dupKey=String(slot.plan.id)+'|'+slot.cat+'|'+String(slot.preferred.id);if(seenManual.has(dupKey)&&slot.choice?.substitution===true){slot.manual=false;slot.preferred=null}else seenManual.set(dupKey,slot)}
 // Deliberate manual duplicates stay exact. Their IDs reserve ordinary automatic slots.
 for(const slot of slots.filter(slot=>slot.manual)){slot.meal=slot.preferred;used.add(String(slot.meal.id))}
 const fixed=new Set(used),owners=new Map(),dependentReservations=new Set(pendingSides.filter(slot=>slot.preferred).map(slot=>sharedRecipeIdentity(slot.preferred)));for(const slot of pendingSides)if(slot.preferred){fixed.add(String(slot.preferred.id));used.add(String(slot.preferred.id))}
 for(const slot of slots)if(!slot.manual&&slot.preferred&&slot.choice?.retain&&fixed.has(String(slot.preferred.id)))slot.meal=slot.preferred;
 for(const slot of slots.filter(slot=>!slot.meal&&slot.preferred).sort((a,b)=>(a.choice?.skipReplacement===true)-(b.choice?.skipReplacement===true)))if(!used.has(String(slot.preferred.id))&&(!weekTwinTaken(slots,slot,slot.preferred)||slot.choice?.keepTwin===true)){slot.meal=slot.preferred;used.add(String(slot.meal.id));owners.set(String(slot.meal.id),slot)}
 function place(slot,seenSlots=new Set(),seenIds=new Set()){
  if(seenSlots.has(slot))return false;seenSlots.add(slot);
  const reserved=String(slot.plan.id)===String(reservedPlanId)?reservedByGroup?.get(slot.cat):null;
  const avoid=String(slot.choice?.avoidMealId??''),options=slot.possible.filter(meal=>!fixed.has(String(meal.id))&&!reserved?.has(String(meal.id))&&!seenIds.has(String(meal.id)));
  options.sort((a,b)=>(String(a.id)===avoid)-(String(b.id)===avoid));
  // Try unused choices before moving an established automatic meal. An augmenting
  // path handles overlapping label filters without disturbing manual/retained slots.
  const twin=new Set(options.filter(meal=>weekTwinTaken(slots,slot,meal)).map(meal=>String(meal.id))),ok=options.filter(meal=>!twin.has(String(meal.id))),later=options.filter(meal=>twin.has(String(meal.id)));
  const dayLast=list=>[...list.filter(meal=>!sameDayOtherTab(slots,slot,meal)),...list.filter(meal=>sameDayOtherTab(slots,slot,meal))];
  for(const meal of [...dayLast(ok.filter(meal=>!owners.has(String(meal.id)))),...dayLast(ok.filter(meal=>owners.has(String(meal.id)))),...dayLast(later.filter(meal=>!owners.has(String(meal.id)))),...dayLast(later.filter(meal=>owners.has(String(meal.id))))]){
   const id=String(meal.id),owner=owners.get(id);if(owner===slot)continue;
   const ownerReserved=owner&&String(owner.plan.id)===String(reservedPlanId)?reservedByGroup?.get(owner.cat):null;
   if(owner&&(owner.choice?.retain||owner.choice?.parentId||ownerReserved?.has(id)||!place(owner,seenSlots,new Set([...seenIds,id]))))continue;/* v580: slots visited once per search (copying the set made a failed search exponential and froze the app when Lunch had too few recipes and shared one with Breakfast) */
   if(slot.meal&&owners.get(String(slot.meal.id))===slot){owners.delete(String(slot.meal.id));used.delete(String(slot.meal.id))}
   slot.meal=meal;owners.set(id,slot);used.add(id);return true;
  }
  return false;
 }
 for(const slot of slots.filter(slot=>!slot.meal))place(slot);
 // Repeats are a bounded fallback only after all distinct assignments were tried.
 // v589: an unavoidable repeat goes as far as possible from the other days that recipe is on in the same tab (Beans & Avocados was on Sat and Sun).
 const repeatGap=(slot,meal)=>{const keys=weekTwinKeys(meal),at=days.indexOf(slot.day);let gap=days.length;for(const o of slots)if(o!==slot&&o.meal&&String(o.plan.id)===String(slot.plan.id)&&(String(o.meal.id)===String(meal.id)||weekTwinKeys(o.meal).some(k=>keys.includes(k))))gap=Math.min(gap,Math.abs(days.indexOf(o.day)-at));return gap};
 for(const slot of slots.filter(slot=>!slot.meal)){const avoid=String(slot.choice?.avoidMealId??''),pool=slot.possible.filter(meal=>String(meal.id)!==avoid),list=pool.length?pool:slot.possible;let best=null,bestScore=null;for(const meal of list){const score=[sameDayOtherTab(slots,slot,meal)?0:1,repeatGap(slot,meal)];if(!best||score[0]>bestScore[0]||(score[0]===bestScore[0]&&score[1]>bestScore[1])){best=meal;bestScore=score}}slot.meal=best||slot.possible[0]}
 // Main slots are resolved before compatible side openings; side allocation cannot reassign a main.
 for(const slot of slots)if(slot.meal)fixed.add(String(slot.meal.id));
 for(const slot of pendingSides){
  const entries=slots.filter(other=>other.plan.id===slot.plan.id&&other.meal).map(other=>({day:other.day,cat:other.cat,meal:other.meal}));
  slot.possible=automaticSlotCandidates(slot.plan,slot.day,slot.cat,library,entries,derived).filter(m=>!slot.choice?.skipReplacement||!(slot.choice.excludedMealIds||[]).includes(String(m.id)));
  if(slot.preferred){slot.meal=slot.preferred;used.add(String(slot.meal.id));fixed.add(String(slot.meal.id))}
  else{const prior=library.find(m=>String(m.id)===String(slot.choice?.avoidMealId)),avoid=prior&&sharedRecipeIdentity(prior),unused=slot.possible.filter(m=>!dependentReservations.has(sharedRecipeIdentity(m))&&!slots.some(other=>other.meal&&sharedRecipeIdentity(other.meal)===sharedRecipeIdentity(m))),distinct=(unused.length?unused:slot.possible).filter(m=>sharedRecipeIdentity(m)!==avoid);if(distinct.length)slot.possible=distinct;else if(unused.length)slot.possible=unused;place(slot);if(!slot.meal)slot.meal=slot.possible[0];}
  slots.push(slot);
 }
 for(const slot of slots)if(slot.meal){
  const parent=String(slot.choice?.mealId)===String(slot.meal.id)?slot.choice?.parentId:'';
  result.get(String(slot.plan.id)).push({day:slot.day,cat:slot.cat,meal:slot.meal,scheduledSlot:true,...(slot.dependent?{dependentSide:true}:{}),...(String(slot.plan.occasionalMeals?.[slot.day])===String(slot.meal.id)?{occasional:true}:{}),...(parent?{linkedTo:parent}:{})});
 }
 for(const item of occasional){const entries=result.get(String(item.plan.id));if(!entries.some(entry=>entry.day===item.day&&String(entry.meal.id)===String(item.meal.id)))entries.push({day:item.day,cat:item.cat,meal:item.meal,occasional:true})}
 for(const entries of result.values())entries.sort((a,b)=>days.indexOf(a.day)-days.indexOf(b.day));return result;
}
// Persist optional choices in the existing plan structure so date edits or view
// changes cannot silently reassign established meals. Never modify the manual queue.
function stabilizeAutomaticWeekSlots(){
 if(restoringRotationCalendars)return false;
 const before=JSON.stringify(mealPlans),schedules=new Map();
 for(const plan of mealPlans){const current=plan.id===activePlanId?{...plan,weekdayCategories,weekdayMealOverrides,weekdayRecipeFilters}:plan;schedules.set(plan.id,getDisplayedWeekdayMealsForPlan(current,null,null,null,true))}
 for(const plan of mealPlans){
  rememberDependentSideState(plan,schedules.get(plan.id)||[]);plan.weekdayMealOverrides={...(plan.weekdayMealOverrides||{})};plan.cycleRetainedSlots={...(plan.cycleRetainedSlots||{})};plan.cycleSlotChoices={...(plan.cycleSlotChoices||{})};
  for(const item of schedules.get(plan.id)||[]){
   if(!rotationSelectable(item,plan))continue;const key=weekdaySlotKey(item.day,item.cat),id=String(item.meal.id),old=plan.cycleSlotChoices[key],manual=manualWeekdayMealChoice(plan,item.day,item.cat,id),sideSelection=isBuiltinSides(item.cat)?builtinSideProvenance(plan,item.day,item.cat,id):null;
   plan.weekdayMealOverrides[key]=id;plan.cycleRetainedSlots[key]=id;
   plan.cycleSlotChoices[key]={...(old&&String(old.mealId)===id?old:{}),...(manual?{substitution:true}:{}),...(isBuiltinSides(item.cat)?{sideSelection}:{}),mealId:id,parentId:String(item.linkedTo??'')};
  }
 }
 weekdayMealOverrides={...(mealPlans.find(plan=>plan.id===activePlanId)?.weekdayMealOverrides||{})};return before!==JSON.stringify(mealPlans);
}
// Current-week presentation is separate from the permanent recipe queues.
// Optional plan fields travel through existing snapshots, backups and recovery.
function weekSchedule(plan){return plan.weekSchedule||{version:1,slots:{},order:{}}}
function editableWeekSchedule(plan){return plan.weekSchedule||(plan.weekSchedule={version:1,slots:{},order:{}})}
function temporarySlotKey(day,cat){return weekdaySlotKey(day,cat||'@day')}
function scheduleDisplayKey(entry){return JSON.stringify([entry.cat,...(entry.occasional?['occasional',String(entry.meal?.id??'')]:[])])}
function weekDisplayRank(plan,entry,base){
 const order=weekSchedule(plan).order[entry.day]||[],token=entry.meal?scheduleDisplayKey(entry):null;
 // Assigned groups are stable display slots, independent of recipe IDs, empties,
 // occasional/one-time presentation, or the number of meals the planner emits.
 const raw=plan.weekdayCategories?.[entry.day],groups=(Array.isArray(raw)?raw:[raw]).filter(cat=>typeof cat==='string');
 if(groups.includes(entry.cat)){
  const arranged=[];for(const key of order){try{const cat=JSON.parse(key)[0];if(groups.includes(cat)&&!arranged.includes(cat))arranged.push(cat)}catch(e){}}
  for(const cat of groups)if(!arranged.includes(cat))arranged.push(cat);return arranged.indexOf(entry.cat);
 }
 let index=order.indexOf(token);
 const original=base.find(item=>item.day===entry.day&&(item.cat===entry.cat&&(entry.temporary||entry.temporaryEmpty||entry.emptyWeek)||scheduleDisplayKey(item)===token));
 if(index<0&&original&&(entry.temporary||entry.temporaryEmpty||entry.emptyWeek))index=order.indexOf(scheduleDisplayKey(original));
 if(index>=0)return index;const fallback=base.filter(item=>item.day===entry.day).indexOf(original);return order.length+(fallback<0?base.length:fallback);
}
function temporarySlotHidesEntry(plan,entry){const item=weekSchedule(plan).slots[temporarySlotKey(entry.day,entry.cat)];return !!item&&(!Array.isArray(item.occurrences)||item.occurrences.includes(rotationOccurrenceKey({...entry,planId:plan.id})))}
// Removing a meal that was only HELD (an automatic pick kept when Regulars were reordered) releases the hold,
// so the slot goes back to the top of the Regulars order instead of re-filling with the same meal.
function releaseHeldAutomaticSlot(plan,entry){
 if(!entry?.cat||entry.cat==='@day')return;const key=weekdaySlotKey(entry.day,entry.cat),choice=plan.cycleSlotChoices?.[key];
 if(!choice||!choice.retain||choice.substitution||String(choice.mealId)!==String(entry.meal?.id))return;
 delete plan.cycleSlotChoices[key];if(plan.weekdayMealOverrides)delete plan.weekdayMealOverrides[key];if(plan.cycleRetainedSlots)delete plan.cycleRetainedSlots[key];
}
function skipMealOccurrence(planId,entry,key){
 const plan=mealPlans.find(plan=>plan.id===planId),current=plan&&recipePlanEntries(planId).find(item=>simpleSideOccurrenceKey(plan,item)===key);if(activePlanId!==planId||!current)return;
 if(current.occasional&&current.linkedTo==null){removeOccasionalMeal(current.day,current);return}
 changeTemporaryWeek(plan=>{const prior=weekSchedule(plan).slots[temporarySlotKey(current.day,current.cat)];releaseHeldAutomaticSlot(plan,current);const item=emptyWeekSlotRecord(plan,current.day,current.cat);if(prior?.kind==='once'&&prior.meal&&String(plan.pinnedMealsV1?.[slotPinKey(current)]??'')===String(prior.meal.id))item.clearedPinnedMeal=prior.meal;item.scheduledDate=JSON.parse(key).at(-1);const base=queueWeekEntries(plan),masked=current.meal.temporaryMeal?base.filter(item=>item.day===current.day&&item.cat===current.cat&&!item.occasional&&item.linkedTo==null):[current],affected=cycleAffectedEntries(base,masked,plan),keys=new Set(affected.map(item=>rotationOccurrenceKey({...item,planId}))),slots=new Set(affected.map(rotationCalendarSlot));for(const field of ['occurrences','assignedOn','assignedAt'])item.calendar[field]=Object.fromEntries(Object.entries(item.calendar[field]).filter(([key])=>keys.has(key)));item.calendar.slots=Object.fromEntries(Object.entries(item.calendar.slots).filter(([key])=>slots.has(key)));item.occurrences=[...new Set([...(weekSchedule(plan).slots[temporarySlotKey(current.day,current.cat)]?.occurrences||[]),...masked.map(entry=>rotationOccurrenceKey({...entry,planId}))])];editableWeekSchedule(plan).slots[temporarySlotKey(current.day,current.cat)]=item},current);
}
function applyWeekSchedule(plan,entries,days){
 if(!plan.weekSchedule)return entries;
 const state=weekSchedule(plan),hidden=new Set(entries.filter(entry=>temporarySlotHidesEntry(plan,entry)).map(entry=>entry.day+'|'+String(entry.meal.id)));
 const result=entries.filter(entry=>!temporarySlotHidesEntry(plan,entry)&&!(entry.linkedTo!=null&&hidden.has(entry.day+'|'+String(entry.linkedTo))&&!rotationGroupScheduled(plan,entry.day,entry.cat))&&!state.slots[temporarySlotKey(entry.day,null)]);
 for(const [key,item] of Object.entries(state.slots))if(item.kind==='once'){
  const split=key.indexOf('::'),day=key.slice(0,split),cat=key.slice(split+2);
  result.push({day,cat,meal:item.meal,scheduleOnly:true,temporary:true});
 }
 for(const parent of result.filter(entry=>entry.meal.temporaryMeal))for(const id of parent.meal.linkedMealIds||[]){
  const side=meals.find(meal=>String(meal.id)===String(id));if(!side||result.some(entry=>entry.day===parent.day&&String(entry.meal.id)===String(id)))continue;
  const cat=linkedRecipePlacement(plan,parent.day,parent,side,result),key=temporarySlotKey(parent.day,cat),choice=plan.cycleSlotChoices?.[weekdaySlotKey(parent.day,cat)];
  if(temporarySlotHidesEntry(plan,{day:parent.day,cat,meal:side,linkedTo:parent.meal.id})||(choice?.blockedParents||[]).some(id=>String(id)===String(parent.meal.id))||(choice?.excludedMealIds||[]).some(id=>String(id)===String(side.id)))continue;
  const prior=result.findIndex(entry=>entry.day===parent.day&&entry.cat===cat);if(prior>=0&&manualWeekdayMealChoice(plan,parent.day,cat,result[prior].meal.id))continue;
  const linked={day:parent.day,cat,meal:side,linkedTo:parent.meal.id,scheduledSlot:rotationGroupScheduled(plan,parent.day,cat)};if(prior>=0)result.splice(prior,1,linked);else result.push(linked);
 }
 return result.sort((a,b)=>{
  if(a.day!==b.day)return days.indexOf(a.day)-days.indexOf(b.day);
  return weekDisplayRank(plan,a,entries)-weekDisplayRank(plan,b,entries);
 });
}
function emptyWeekEntries(plan){
 return Object.entries(weekSchedule(plan).slots).filter(([,item])=>item.kind==='empty').map(([key])=>{
  const split=key.indexOf('::'),day=key.slice(0,split),cat=key.slice(split+2);
  return {day,cat,scheduleOnly:true,emptyWeek:true,meal:{id:'empty:'+plan.id+':'+key,name:'Empty this week'+(cat==='@day'?'':' · '+cat),cat,ingredients:[]}};
 });
}
function queueWeekEntries(plan){return getDisplayedWeekdayMealsForPlan(plan,null,null,null,true)}
function rotationWeekEntries(plan,saved=null){return getDisplayedWeekdayMealsForPlan(plan,null,saved).concat(emptyWeekEntries(plan))}
function rotationSelectionEntries(plan,saved=null){
 const entries=getDisplayedWeekdayMealsForPlan(plan,null,saved).concat(emptyWeekEntries(plan));
 for(const day of weekdays){const raw=plan.weekdayCategories?.[day];for(const cat of Array.isArray(raw)?raw:[raw]){
  if(!cats.includes(cat)||entries.some(item=>item.day===day&&(item.cat===cat||item.cat==='@day')))continue;
  entries.push({day,cat,scheduleOnly:true,emptyWeek:true,emptyAssigned:true,meal:{id:'empty:'+plan.id+':'+weekdaySlotKey(day,cat),name:'—',cat,ingredients:[]}});
 }}return entries;
}
function rotationAdvancesRecipe(item,plan,entries=[]){
 const parent=pairedMainGroup(plan,item.day,item.cat);if(parent&&plan.cycleSlotChoices?.[weekdaySlotKey(item.day,parent)]?.preserveSideQueue===true)return false;
 return !item.scheduleOnly&&!manualWeekdayMealChoice(plan,item.day,item.cat,item.meal.id)&&!entries.some(parent=>parent.day===item.day&&String(parent.meal.id)===String(item.linkedTo)&&(parent.scheduleOnly||parent.meal.temporaryMeal||manualWeekdayMealChoice(plan,parent.day,parent.cat,parent.meal.id)));
}
function clearTemporarySlot(plan,day,cat){if(plan.weekSchedule)delete plan.weekSchedule.slots[temporarySlotKey(day,cat)]}
// Each temporary slot holds only shopping progress for its current cycle.
// Permanent ingredient selections and recipe definitions are never copied here.
function temporaryGroceryOwner(plan,entry,base=queueWeekEntries(plan)){
 const slots=weekSchedule(plan).slots,own=temporarySlotKey(entry.day,entry.cat),day=temporarySlotKey(entry.day,null);
 if(temporarySlotHidesEntry(plan,entry))return own;if(slots[day])return day;
 if(entry.linkedTo!=null&&!rotationGroupScheduled(plan,entry.day,entry.cat)){
  const parent=base.find(item=>item.day===entry.day&&String(item.meal.id)===String(entry.linkedTo)),key=parent&&temporarySlotKey(parent.day,parent.cat);if(key&&slots[key])return key;
 }
 return null;
}
function hiddenWeekEntries(plan){const base=queueWeekEntries(plan);return base.filter(entry=>temporaryGroceryOwner(plan,entry,base))}
function heldWeekGroceryChecks(plan){
 const checks={};for(const item of Object.values(weekSchedule(plan).slots))Object.assign(checks,item.groceryChecks||{});return checks;
}
function heldWeekGroceryQuantities(plan){const amounts={...weekSchedule(plan).linkedGroceryQuantities};for(const item of Object.values(weekSchedule(plan).slots))Object.assign(amounts,item.groceryQuantities||{});return amounts}
function updateTemporaryGroceryChecks(plan,previousSlots,before){
 const slots=weekSchedule(plan).slots,base=queueWeekEntries(plan),visible=new Set(getGroceryContributions(true).map(source=>source.id));
 for(const [key,item]of Object.entries(slots))if(previousSlots[key]?.groceryChecks){item.groceryChecks={...previousSlots[key].groceryChecks,...item.groceryChecks};item.groceryQuantities={...previousSlots[key].groceryQuantities,...item.groceryQuantities}};
 for(const [id,item]of before){const source=item.source;if(!source||source.planId!==plan.id||visible.has(id))continue;
  const occurrence=JSON.parse(source.occurrence),entry=base.find(entry=>entry.day===source.day&&String(entry.meal.id)===String(source.mealId))||{day:source.day,cat:source.cat,meal:{id:source.mealId},...(occurrence[3].startsWith('linked:')?{linkedTo:occurrence[3].slice(7)}:{})};
  const key=temporaryGroceryOwner(plan,entry,base);if(key){slots[key].groceryChecks={...slots[key].groceryChecks,[id]:item.checked};if(item.amount)slots[key].groceryQuantities={...slots[key].groceryQuantities,[id]:{...item.amount}}}
 }
}

function changeTemporaryWeek(update,occurrence=null){
 if(groceryCheckStorageInvalid||mealPersistence.paused){showAppMessage('Saved data is unavailable. No meal was changed.');return false}
 saveActiveMealPlan();const before=captureGroceryCheckStates(),plan=mealPlans.find(plan=>plan.id===activePlanId),previousSlots=JSON.parse(JSON.stringify(weekSchedule(plan).slots)),undo=JSON.parse(captureState());
 undo.scheduleChangeUndo={sourceIds:[],checks:Object.fromEntries([...before].map(([id,item])=>[id,item.checked])),restoreOrder:false};if(occurrence)undo.skippedCookingState=captureSkippedCookingState(plan,occurrence);snapshot(JSON.stringify(undo));
 const rememberedAmounts=heldWeekGroceryQuantities(plan),remembered=heldWeekGroceryChecks(plan);
 // Pin the underlying planner before hiding anything. Temporary IDs never enter
 // its overrides, reservations, linked activation, or Favorites score ledger.
 stabilizeAutomaticWeekSlots();update(plan);updateTemporaryGroceryChecks(plan,previousSlots,before);
 const sameCycle=new Map(before);for(const [id,checked]of Object.entries(remembered))if(!sameCycle.has(id))sameCycle.set(id,{checked,amount:rememberedAmounts[id]});
 saveActiveMealPlan();reconcileRotatedGroceryChecks(sameCycle,[]);persist();renderList();finishScheduleChangeUndo(undo);return true;
}
function leaveWeekEmpty(day,cat=null,wholeDay=false){
 return changeTemporaryWeek(plan=>{
  const state=editableWeekSchedule(plan);
  if(wholeDay){
   const entries=getDisplayedWeekdayMealsForPlan(plan,null,null,null,true).filter(entry=>entry.day===day),raw=plan.weekdayCategories?.[day],groups=(Array.isArray(raw)?raw:[raw]).filter(group=>cats.includes(group));
   const independent=entries.filter(entry=>entry.linkedTo==null);const keys=new Set([...groups.map(group=>temporarySlotKey(day,group)),...independent.map(entry=>temporarySlotKey(day,entry.cat)),...Object.keys(state.slots).filter(key=>key.startsWith(day+'::')&&(key===temporarySlotKey(day,null)||groups.some(group=>key===temporarySlotKey(day,group))))]);
   if(!keys.size)keys.add(temporarySlotKey(day,null));for(const key of keys){const split=key.indexOf('::');state.slots[key]=emptyWeekSlotRecord(plan,key.slice(0,split),key.slice(split+2))}
  }else state.slots[temporarySlotKey(day,cat)]=emptyWeekSlotRecord(plan,day,cat);
 });
}
/* v775: a day left empty by Swap day (or with nothing to plan) gets its planned meal back */
function emptyChoiceRestorable(plan,day,cat){const c=plan?.cycleSlotChoices?.[weekdaySlotKey(day,cat)];return !!c&&c.empty===true&&!c.mealId}
function restoreEmptyChoice(planId,day,cat){servingTransaction(()=>{const plan=mealPlans.find(p=>p.id===planId),key=weekdaySlotKey(day,cat),next={...(plan.cycleSlotChoices||{})};delete next[key];plan.cycleSlotChoices=next});expandedPlanCards.clear();renderList({readOnly:true})}
function resumeWeekSlot(day,cat=null,wholeDay=false){return changeTemporaryWeek(plan=>{for(const key of Object.keys(weekSchedule(plan).slots))if(wholeDay?key.startsWith(day+'::'):key===temporarySlotKey(day,cat)){restoreEmptySlotCalendar(plan,weekSchedule(plan).slots[key]);delete plan.weekSchedule.slots[key]}})}
function saveOneTimeMeal(day,cat,name,ingredients=[],existingId=null,details={}){
 const clean=String(name||'').trim();if(!clean)return false;
 return changeTemporaryWeek(plan=>{editableWeekSchedule(plan).slots[temporarySlotKey(day,cat)]={kind:'once',meal:{...details,id:existingId||'once-'+(crypto.randomUUID?.()||Date.now()+'-'+Math.random().toString(36).slice(2)),name:clean,cat:cat||'@day',rotation:false,temporaryMeal:true,ingredients:ingredients.map(line=>String(line).trim()).filter(Boolean)}}});
}
function fitOneTimeMealViewport(shade,box){
 if(shade.dataset.viewportFitted)return;shade.dataset.viewportFitted='true';const view=window.visualViewport;if(!view)return;
 // v544: page scroll lock is counted, so overlapping dialogs can't leave the page stuck unscrollable (the last one to close restores it).
 const pageY=scrollY,pageX=scrollX;if(!(window.__pageScrollLocks>0))window.__pageScrollSaved=[document.documentElement.style.overflow,document.body.style.overflow];window.__pageScrollLocks=(window.__pageScrollLocks||0)+1;
 document.documentElement.style.overflow='hidden';document.body.style.overflow='hidden';box.style.overscrollBehavior='contain';
 let frame=0;
 const keepPage=()=>{if(shade.isConnected&&(scrollY!==pageY||scrollX!==pageX))window.scrollTo({left:pageX,top:pageY,behavior:'instant'})};
 window.addEventListener('scroll',keepPage,{passive:true});
 const reveal=()=>{
  const active=document.activeElement;if(!box.contains(active))return;
  let scroller=active.parentElement;while(scroller!==box&&scroller&&(!/(auto|scroll)/.test(getComputedStyle(scroller).overflowY)||scroller.scrollHeight<=scroller.clientHeight))scroller=scroller.parentElement;
  if(!scroller)return;const bounds=scroller.getBoundingClientRect(),field=active.getBoundingClientRect();
  // v434: a sticky action row (Import recipes' Review recipe) covers the bottom edge; keep the field above it.
  let limit=bounds.bottom;for(const el of scroller.children){const style=getComputedStyle(el);if(el!==active&&!el.contains(active)&&style.position==='sticky'&&style.bottom!=='auto')limit=Math.min(limit,el.getBoundingClientRect().top)}
  if(shade.hasAttribute('data-viewer-recipe-draft')&&field.height>bounds.height-16)scroller.scrollTop+=field.top-bounds.top-8;else if(field.bottom>limit-8)scroller.scrollTop+=field.bottom-limit+8;
  else if(field.top<bounds.top+8)scroller.scrollTop-=bounds.top+8-field.top;
 };
 const fit=()=>{
  shade.style.inset='auto';shade.style.top=view.offsetTop+'px';shade.style.left=view.offsetLeft+'px';shade.style.width=view.width+'px';shade.style.height=view.height+'px';
  box.style.maxHeight=Math.max(80,view.height-36)+'px';box.style.overflowY='auto';
  cancelAnimationFrame(frame);frame=requestAnimationFrame(reveal);
 };
 const observer=new MutationObserver(()=>{if(!shade.isConnected){view.removeEventListener('resize',fit);view.removeEventListener('scroll',fit);box.removeEventListener('focusin',fit);window.removeEventListener('scroll',keepPage);cancelAnimationFrame(frame);window.__pageScrollLocks=Math.max(0,(window.__pageScrollLocks||1)-1);if(!window.__pageScrollLocks){const [r,b]=window.__pageScrollSaved||['',''];document.documentElement.style.overflow=r==='hidden'?'':r;document.body.style.overflow=b==='hidden'?'':b}window.scrollTo({left:pageX,top:pageY,behavior:'instant'});observer.disconnect()}});
 view.addEventListener('resize',fit);view.addEventListener('scroll',fit);box.addEventListener('focusin',fit);observer.observe(document.body,{childList:true});fit();
}
function openOneTimeMealEditor(day,cat,current=null){return openCreateScheduledRecipe({planId:activePlanId,day,category:cat==='@day'?null:cat,occasional:cat==='@day'||!getDayCategories(day).length},null,current)}
function slotEmptyLabel(day,cat){return 'Leave '+day+(getDayCategories(day).length>1&&cat&&cat!=='@day'?' '+cat.toLocaleLowerCase():'')+' empty'}
function shieldMealDialog(shade,box=null){
 box?.remove();shade.className='meal-action-shield';shade.inert=false;shade.setAttribute('aria-hidden','true');shade.style.cssText='position:fixed;inset:0;z-index:2147483647;background:transparent;touch-action:none';if(!shade.isConnected)document.body.append(shade);
 let timer=null;const release=()=>{clearTimeout(timer);timer=setTimeout(()=>shade.remove(),350)};
 for(const type of ['pointerdown','pointerup','touchstart','touchend','click','dblclick'])shade.addEventListener(type,event=>{if(event.cancelable)event.preventDefault();event.stopImmediatePropagation();release()},{capture:true,passive:false});return release;
}
function compactMealDialog(title,label,opts={}){
 const shade=document.createElement('div');shade.className='recipe-timer-dialog compact-meal-dialog'+(opts.sheet?' bottom-sheet':'');
 const box=document.createElement('div');box.setAttribute('role','dialog');box.setAttribute('aria-modal','true');box.setAttribute('aria-label',label);
 let closed=false;
 // Keep the dismissed surface over queued retaps, including during synchronous work.
 const dismiss=()=>{if(closed)return null;closed=true;box.querySelectorAll('button').forEach(button=>button.disabled=true);return shieldMealDialog(shade,box)};
 const close=()=>dismiss()?.();
 const run=(action,resume=null)=>{
  const release=dismiss();if(!release)return;
  const failed=error=>showAppMessage('Meal action could not be completed. '+(error?.message||error));
  try{return Promise.resolve(action()).then(result=>{
   if(!resume)return;
   // Inline controls return to a fresh popup after their nested dialog closes.
   if(result?.overlay?.isConnected){const observer=new MutationObserver(()=>{if(!result.overlay.isConnected){observer.disconnect();resume()}});observer.observe(document.body,{childList:true})}else resume();
  }).catch(failed)}catch(error){return failed(error)}finally{release()}
 };
 appendRotationCloseHeader(box,title,close,true);
 if(opts.sheet)makeBottomSheet(box,close);
 shade.append(box);shade.onclick=e=>{if(e.target===shade)close()};shade.onkeydown=e=>{if(e.key==='Escape'){e.preventDefault();close()}};
 document.body.append(shade);
 /* v611: on the Groceries, AI, Days and Menu pages the back arrow closes just this menu (it used to leave the page and strand the menu) */
 if(editId===null&&!recipeViewer)trackGroupPopup(shade,close,true);
 return {shade,box,close,run};
}
/* v645 (item 18): bottom sheet = the compact dialog anchored to the bottom, with a drag handle; drag the handle or title down to close */
function makeBottomSheet(box,close){
 const handle=document.createElement('div');handle.className='sheet-handle';handle.setAttribute('aria-hidden','true');box.prepend(handle);
 const header=handle.nextElementSibling;header?.classList.add('sheet-header');let startY=null,dy=0;
 const down=e=>{if(e.target.closest('button'))return;startY=e.clientY;dy=0;box.style.transition='none';try{e.currentTarget.setPointerCapture(e.pointerId)}catch(err){}};
 const move=e=>{if(startY==null)return;dy=Math.max(0,e.clientY-startY);box.style.transform=dy?'translateY('+dy+'px)':''};
 const up=()=>{if(startY==null)return;startY=null;box.style.transition='';if(dy>70)close();else box.style.transform=''};
 for(const el of [handle,header].filter(Boolean)){el.addEventListener('pointerdown',down);el.addEventListener('pointermove',move);el.addEventListener('pointerup',up);el.addEventListener('pointercancel',up)}
}
function compactMealButton(dialog,label,action){
 const button=document.createElement('button');button.type='button';button.className='smallbtn meal-full-action';button.textContent=label;button.onclick=()=>dialog.run(action);dialog.box.append(button);return button;
}
function compactMealLinks(dialog,actions){
 const links=document.createElement('div');links.className='meal-quick-actions';
 actions.forEach(([label,action],index)=>{if(index){const dot=document.createElement('span');dot.textContent='·';dot.setAttribute('aria-hidden','true');links.append(dot)}const button=document.createElement('button');button.type='button';button.textContent=label;button.onclick=()=>dialog.run(action);links.append(button)});dialog.box.append(links);
}
function underlyingSlotMeal(plan,day,cat){const entries=getDisplayedWeekdayMealsForPlan(plan,null,null,null,true).filter(entry=>entry.day===day&&(cat==='@day'||cat==null||entry.cat===cat)),masked=weekSchedule(plan).slots[temporarySlotKey(day,cat)]?.occurrences;return entries.find(entry=>!masked||masked.includes(rotationOccurrenceKey({...entry,planId:plan.id})))||entries[0]}
function emptySlotAutomaticCandidate(day,cat){
 const plan=mealPlans.find(p=>p.id===activePlanId);if(!plan||!rotationGroupScheduled(plan,day,cat)&&!underlyingSlotMeal(plan,day,cat)?.occasional)return null;
 const entries=getDisplayedWeekdayMealsForPlan(plan,null,null,null,true),choice=plan.cycleSlotChoices?.[weekdaySlotKey(day,cat)];
 const candidates=automaticSlotCandidates(plan,day,cat,meals,entries).filter(meal=>!(choice?.excludedMealIds||[]).some(id=>String(id)===String(meal.id)));
 const others=mealPlans.flatMap(other=>getDisplayedWeekdayMealsForPlan(other,null,null,null,true).filter(entry=>other.id!==plan.id||entry.day!==day||entry.cat!==cat)),used=new Set(others.map(entry=>String(entry.meal.id))),usedShared=new Set(others.filter(entry=>entry.meal&&!entry.meal.temporaryMeal).map(entry=>sharedRecipeIdentity(entry.meal)));
 /* v596: skip shared copies of a meal already planned this week (the week-twin rule would move it away and the slot could not be filled) */
 return candidates.find(meal=>!used.has(String(meal.id))&&!usedShared.has(sharedRecipeIdentity(meal)))||candidates.find(meal=>!used.has(String(meal.id)))||candidates[0]||null;
}
function autoPopulateWeekSlot(day,cat){
 const meal=emptySlotAutomaticCandidate(day,cat);if(!meal)return false;
 applyManualWeekdayMeal(day,cat,meal,null,false,{automatic:true,schedulingOnly:true});return true;
}
function openUnscheduledGroupActions(day,cat){
 const dialog=compactMealDialog(day+' · '+cat,'Empty group options',{sheet:true});
 compactMealButton(dialog,'Select Meal',()=>openWeekdayMealChooser(day,cat,null));
 compactMealButton(dialog,slotEmptyLabel(day,cat),()=>leaveWeekEmpty(day,cat));
 dialog.box.querySelector('button')?.focus();
}
function emptyWeekSlotRecord(plan,day,cat){
 const previous=weekSchedule(plan).slots[temporarySlotKey(day,cat)];if(previous?.kind==='empty')return previous;
 const base=queueWeekEntries(plan),parents=base.filter(entry=>entry.day===day&&(cat==='@day'||cat==null||entry.cat===cat)),entries=cycleAffectedEntries(base,parents,plan),calendar={occurrences:{},assignedOn:{},assignedAt:{},slots:{}};
 for(const entry of entries){const key=rotationOccurrenceKey({...entry,planId:plan.id});for(const field of ['occurrences','assignedOn','assignedAt'])if(Object.hasOwn(plan.rotationCalendar?.[field]||{},key))calendar[field][key]=plan.rotationCalendar[field][key];const slot=rotationCalendarSlot(entry);if(Object.hasOwn(plan.rotationCalendar?.slots||{},slot))calendar.slots[slot]=plan.rotationCalendar.slots[slot]}
 return {kind:'empty',scheduledDate:emptyWeekSlotContext(plan,day,cat).date,calendar};
}
function restoreEmptySlotCalendar(plan,item){
 if(!item?.calendar||!plan.rotationCalendar)return;
 for(const field of ['occurrences','assignedOn','assignedAt','slots'])plan.rotationCalendar[field]={...(plan.rotationCalendar[field]||{}),...item.calendar[field]};
}
function emptyWeekSlotContext(plan,day,cat){
 const entry=underlyingSlotMeal(plan,day,cat),date=entry?scheduledOccurrenceDate({...entry,planId:plan.id},plan.rotationCalendar):cookingDateInWeek(day,mealPlanWeekStart(plan));
 return {planId:plan.id,day,cat,date:weekSchedule(plan).slots[temporarySlotKey(day,cat)]?.scheduledDate||cookingLocalDate(date)};
}
function openWeekEmptyActions(day,cat,context=emptyWeekSlotContext(mealPlans.find(p=>p.id===activePlanId),day,cat)){
 const plan=mealPlans.find(p=>p.id===context.planId);
 const valid=()=>activePlanId===context.planId&&weekSchedule(plan).slots[temporarySlotKey(day,cat)]?.kind==='empty'&&emptyWeekSlotContext(plan,day,cat).date===context.date;
 if(!plan||!valid())return;
 const dialog=compactMealDialog(day+' · Empty this week','Empty meal options',{sheet:true});
 const act=action=>()=>{if(valid())action()};
 compactMealButton(dialog,'Select Meal',act(()=>{const assigned=getDayCategories(day),destination=cat==='@day'&&assigned.length===1?assigned[0]:cat;openWeekdayMealChooser(day,destination==='@day'?null:destination,null,destination==='@day',{slotContext:context})}));
 if(underlyingSlotMeal(plan,day,cat))compactMealButton(dialog,'Restore meal',act(()=>resumeWeekSlot(day,cat)));
}

function reorderableWeekEntries(){const entries=getDisplayedWeekdayMeals();return entries.filter(entry=>!(entry.linkedTo!=null&&!rotationGroupScheduled(mealPlans.find(p=>p.id===activePlanId),entry.day,entry.cat)&&entries.some(parent=>parent.day===entry.day&&String(parent.meal.id)===String(entry.linkedTo))))}
function setWeekDisplayOrder(day,keys){if(mealPersistence.paused)return false;saveActiveMealPlan();snapshot();const plan=mealPlans.find(p=>p.id===activePlanId);editableWeekSchedule(plan).order[day]=keys;saveActiveMealPlan();renderList();return true}
// Row gestures share one recognizer so a held drag cannot also open a recipe.
function bindWeekMealGestures(row,name,day,entry,openRecipe,openEmpty=null){
 const reorderable=()=>rows().length>1;
 let press=null,suppressUntil=0;
 const originalKey=scheduleDisplayKey(entry),rows=()=>[...document.querySelectorAll('[data-week-row][data-schedule-day]')].filter(w=>w.dataset.scheduleDay===day);
 const begin=(e,x,y,source,id)=>{
  if(press||e.target.closest('button,input,a,select')&&!e.target.closest('.mealname,.top-meal-inline-category'))return;
  press={x,y,source,id,phase:'pending',scroll:scrollY,ordered:null,onName:!!e.target.closest('.mealname')};
  const current=press;current.timer=setTimeout(()=>{if(press===current&&Math.abs(scrollY-current.scroll)<3)current.phase='held'},550);
 };
 const move=(e,x,y)=>{
  if(!press)return;const distance=Math.hypot(x-press.x,y-press.y);
  if(press.phase==='pending'&&distance>8){clearTimeout(press.timer);press.phase='scroll'}
  if(press.phase==='held'&&distance>10)press.phase=reorderable()?'drag':'scroll';
  if(['held','drag'].includes(press.phase)&&e.cancelable===false){clearTimeout(press.timer);press.phase='scroll'}
  if(!['held','drag'].includes(press.phase))return;
  e.preventDefault();e.stopImmediatePropagation();
  if(press.phase!=='drag')return;
  if(press.source==='pointer'&&!row.hasPointerCapture(press.id))row.setPointerCapture(press.id);
  row.style.opacity='.55';const target=rows().find(w=>{const r=w.getBoundingClientRect();return y>=r.top&&y<=r.bottom});
  if(!target||target.dataset.displayKey===originalKey)return;
  const rect=target.getBoundingClientRect(),keys=rows().map(w=>w.dataset.displayKey).filter(k=>k!==originalKey),index=keys.indexOf(target.dataset.displayKey)+(y>rect.top+rect.height/2?1:0);
  keys.splice(index,0,originalKey);press.ordered=keys;
  for(const wrap of rows())wrap.style.outline=wrap===target?'2px solid #6f9a84':'';
 };
 const finish=(e,cancel=false)=>{
  if(!press)return;const current=press;press=null;clearTimeout(current.timer);row.style.opacity='';for(const wrap of rows())wrap.style.outline='';
  if(current.phase==='pending'&&!cancel)return;
  suppressUntil=Date.now()+700;if(e.cancelable)e.preventDefault();e.stopImmediatePropagation();
  if(cancel)return;
  if(current.phase==='drag'){if(current.ordered)setWeekDisplayOrder(day,current.ordered)}
  else if(current.phase==='held'&&!entry.meal)openEmpty?.()
 };
 row.addEventListener('touchstart',e=>{if(e.touches.length!==1){if(press)finish(e,true);return}const t=e.changedTouches[0];begin(e,t.clientX,t.clientY,'touch',t.identifier)},{capture:true,passive:true});
 row.addEventListener('touchmove',e=>{if(press?.source!=='touch')return;const t=[...e.changedTouches].find(t=>t.identifier===press.id);if(t)move(e,t.clientX,t.clientY)},{capture:true,passive:false});
 row.addEventListener('touchend',e=>{if(press?.source==='touch')finish(e)},{capture:true,passive:false});
 row.addEventListener('touchcancel',e=>{if(press?.source==='touch')finish(e,true)},{capture:true,passive:false});
 row.addEventListener('pointerdown',e=>{if(e.pointerType==='touch'||e.button!==0)return;begin(e,e.clientX,e.clientY,'pointer',e.pointerId)},{capture:true});
 row.addEventListener('pointermove',e=>{if(press?.source==='pointer')move(e,e.clientX,e.clientY)},{capture:true});
 row.addEventListener('pointerup',e=>{if(press?.source==='pointer')finish(e)},{capture:true});
 for(const event of ['pointercancel','lostpointercapture'])row.addEventListener(event,e=>{if(press?.source==='pointer')finish(e,true)},{capture:true});
 row.addEventListener('click',e=>{if(Date.now()<suppressUntil){e.preventDefault();e.stopImmediatePropagation()}},{capture:true});
 row.addEventListener('contextmenu',e=>e.preventDefault());
 name.addEventListener('keydown',e=>{if(!e.altKey||!['ArrowUp','ArrowDown'].includes(e.key)||!reorderable())return;e.preventDefault();const keys=rows().map(w=>w.dataset.displayKey),from=keys.indexOf(originalKey),to=from+(e.key==='ArrowUp'?-1:1);if(to<0||to>=keys.length)return;[keys[from],keys[to]]=[keys[to],keys[from]];setWeekDisplayOrder(day,keys);[...document.querySelectorAll('[data-week-row]')].find(w=>w.dataset.scheduleDay===day&&w.dataset.displayKey===originalKey)?.querySelector('.mealname')?.focus({preventScroll:true})});
}

// v587: one tap / one page draw plans each week once instead of hundreds of times (lag with three tabs). The memo lives
// only until the current task ends and is cleared by snapshot/persist/saveActiveMealPlan/loadMealPlan; hits return copies.
let allocationMemo=null;const allocationMemoIds=new WeakMap();let allocationMemoNext=1;
let allocationPreviewDepth=0;
function clearAllocationMemo(){if(allocationPreviewDepth>0)return;/* a next-week preview works on throwaway copies */allocationMemo=null}
function allocationMemoMap(){if(!allocationMemo){allocationMemo=new Map();const memo=allocationMemo;queueMicrotask(()=>{if(allocationMemo===memo)allocationMemo=null})}return allocationMemo}
function allocationMemoId(o){if(!o||typeof o!=='object')return String(o);if(!allocationMemoIds.has(o))allocationMemoIds.set(o,allocationMemoNext++);return allocationMemoIds.get(o)}
function memoAllocateScheduledWeek(library,categories,plans,days,reservedPlanId,reservedByGroup){
 let key;try{key=JSON.stringify([allocationMemoId(library),allocationMemoId(categories),categories?.length,library?.length,days,String(reservedPlanId),reservedByGroup?[...reservedByGroup].map(([k,v])=>[k,[...v]]):null,typeof rotationWeekOffset==='undefined'?0:rotationWeekOffset,plans])}catch(_){return allocateScheduledWeek(library,categories,plans,days,reservedPlanId,reservedByGroup)}
 const memo=allocationMemoMap();let hit=memo.get(key);if(!hit){hit=allocateScheduledWeek(library,categories,plans,days,reservedPlanId,reservedByGroup);allocationMemoMap().set(key,hit)}
 return new Map([...hit].map(([k,v])=>[k,v.map(entry=>({...entry}))]))
}
function getDisplayedWeekdayMealsForPlan(plan, priorUsedByGroup=null, savedSchedule=null, reservedByGroup=null, ignoreTemporary=false){
 const library=savedSchedule?savedSchedule.meals:meals,categories=savedSchedule?savedSchedule.cats:cats,plans=savedSchedule?savedSchedule.mealPlans:mealPlans,tabsVisible=savedSchedule?savedSchedule.showMealPlanTabs:showMealPlanTabs;
 const start=savedSchedule?weekdays.indexOf(savedSchedule.startWeekday):0;
 const days=savedSchedule?weekdays.slice(start<0?0:start).concat(weekdays.slice(0,start<0?0:start)):orderedDays();
 const schedulingPlans=plans.map(other=>String(other.id)===String(plan.id)?plan:!savedSchedule&&other.id===activePlanId?{...other,weekdayCategories,weekdayMealOverrides,weekdayRecipeFilters}:other);
 const shown=memoAllocateScheduledWeek(library,categories,schedulingPlans,days,plan.id,reservedByGroup).get(String(plan.id))||[];
 // Linked recipes follow the chosen main recipe, replacing an assigned group's
 // normal choice without changing the underlying rotation order.
 const result=[];
 for(const day of days){
  const dayEntries=shown.filter(entry=>entry.day===day);
  const originalIds=new Set(dayEntries.map(entry=>String(entry.meal.id)));
  const additions=[];
  const replacements=new Map();
  const visited=new Set(originalIds);
  for(const entry of dayEntries){
   const ids=Array.isArray(entry.meal.linkedMealIds)?entry.meal.linkedMealIds:[];
   for(const targetId of ids){
    const target=library.find(m=>String(m.id)===String(targetId));
    if(!target||String(target.id)===String(entry.meal.id)||visited.has(String(target.id)))continue;
    const placement=linkedRecipePlacement(plan,day,entry,target,dayEntries,library);
    if((plan.cycleSlotChoices?.[weekdaySlotKey(day,placement)]?.excludedMealIds||[]).some(id=>String(id)===String(target.id)))continue;
    const slot=dayEntries.find(e=>e.cat===placement),choice=plan.cycleSlotChoices?.[weekdaySlotKey(day,placement)];
    const applies=slot&&choice&&(choice.mealId==null||String(choice.mealId)===String(slot.meal.id));
    if(slot&&manualWeekdayMealChoice(plan,day,placement,slot.meal.id)||applies&&(choice.retain||(choice.blockedParents||[]).some(id=>String(id)===String(entry.meal.id))))continue;
    visited.add(String(target.id));
    const linked={day,cat:placement,meal:target,linkedTo:entry.meal.id,...(entry.occasional&&!rotationGroupScheduled(plan,day,target.cat)?{occasional:true}:{}),scheduledSlot:rotationGroupScheduled(plan,day,placement),...(pairedMainGroup(plan,day,placement)?{dependentSide:true}:{})};
    if(slot){
     if(!replacements.has(placement))replacements.set(placement,linked);
    }else additions.push(linked);
   }
  }
  const emitted=new Set();
  for(const entry of dayEntries){
   const current=replacements.get(entry.cat)||entry;
   if(!emitted.has(String(current.meal.id))||current.linkedTo==null&&rotationGroupScheduled(plan,day,current.cat)){result.push(current);emitted.add(String(current.meal.id))}
   for(const addition of additions.filter(x=>String(x.linkedTo)===String(entry.meal.id))){
    if(!emitted.has(String(addition.meal.id))){result.push(addition);emitted.add(String(addition.meal.id))}
   }
  }
 }
 return applyServingAccompaniments(plan,ignoreTemporary?result:applyWeekSchedule(plan,result,days));
}
// Newly activated In Rotation links keep their existing queue priority.
// Scheduling linked recipes never changes their status.
let previouslyActiveLinkedIds=new Set();
function reconcileActiveLinkedMeals(){
 const activeLinks=new Set(),automaticLinks=new Set();
 for(const plan of mealPlans){
  const entries=getDisplayedWeekdayMealsForPlan(plan.id===activePlanId?{...plan,weekdayCategories,weekdayMealOverrides,weekdayRecipeFilters}:plan,null,null,null,true);
  for(const entry of entries){
   if(entry.linkedTo!=null&&!entry.occasional&&String(plan.occasionalMeals?.[entry.day])!==String(entry.linkedTo)){activeLinks.add(String(entry.meal.id));if(rotationAdvancesRecipe(entry,plan,entries))automaticLinks.add(String(entry.meal.id))}
  }
 }
 let changed=false;
 for(const targetId of activeLinks){
  const target=meals.find(m=>String(m.id)===targetId);
  if(!target?.cat||!automaticLinks.has(targetId)||recipeStatus(target)!=='rotation'||!groupUsesRotation(target.cat))continue;
  const newlyActivated=!previouslyActiveLinkedIds.has(targetId);
  if(newlyActivated){
   const from=meals.indexOf(target);
   if(from>=0){
    meals.splice(from,1);
    const first=meals.findIndex(m=>m.cat===target.cat&&m.rotation);
    if(first<0)meals.push(target);else meals.splice(first,0,target);
    changed=true;
   }
  }
 }
 previouslyActiveLinkedIds=activeLinks;
 if(changed)persist();
}
function getDisplayedWeekdayMeals(){
 return getDisplayedWeekdayMealsForPlan({...mealPlans.find(p=>p.id===activePlanId),id:activePlanId,weekdayCategories,weekdayMealOverrides,weekdayRecipeFilters});
}
// Keep grocery-list membership independent from checked-off grocery items.
// Only a meal ENTERING Top Recipes gets new unchecked source quantities;
// never clear mealRotationSelectedIngredientsV1, which determines what remains
// on the grocery list. The current plan is persisted so view changes do not
// repeatedly uncheck the same ingredients.
function resetGroceriesForNewTopMeals(previousIdsOverride=null){
  const storageKey='mealRotationLastTopMealIdsV1:'+activePlanId;
  const currentIds=[...new Set(getDisplayedWeekdayMeals().map(({meal})=>String(meal.id)))];
  let previousIds=null;
  if(previousIdsOverride!==null){
    previousIds=new Set([...previousIdsOverride].map(String));
  }else{
    try{
      const stored=JSON.parse(localStorage.getItem(storageKey)||'null');
      if(Array.isArray(stored))previousIds=new Set(stored.map(String));
    }catch(e){}
  }
  if(previousIds){
    const enteringIds=currentIds.filter(mealId=>!previousIds.has(mealId));
    if(enteringIds.length){
      const entering=new Set(enteringIds);
      for(const source of getGroceryContributions(true))if(source.planId===activePlanId&&entering.has(String(source.mealId))&&typeof groceryOccurrenceChecks.checks[source.id]!=='boolean')groceryOccurrenceChecks.checks[source.id]=false;
      saveGroceryOccurrenceChecks();
    }
  }
  // An existing installation should not lose checks just for loading this file.
  try{localStorage.setItem(storageKey,JSON.stringify(currentIds))}catch(e){}
}
// Reordering the shared recipe library must not switch the displayed meal in another plan.
// Category renames/deletions also update meal plans not currently selected.
function updateOtherMealPlansForCategory(category,replacement=null){
 saveActiveMealPlan();
 // Temporary slots and display keys follow an explicit group rename/removal.
 for(const plan of mealPlans)if(plan.weekSchedule){
  for(const day of weekdays){const old=temporarySlotKey(day,category),next=temporarySlotKey(day,replacement),item=plan.weekSchedule.slots[old];if(item){if(replacement&&!plan.weekSchedule.slots[next]){plan.weekSchedule.slots[next]=item;if(item.meal)item.meal.cat=replacement}delete plan.weekSchedule.slots[old]}
   const order=plan.weekSchedule.order[day];if(order)plan.weekSchedule.order[day]=[...new Set(order.flatMap(key=>{try{const parts=JSON.parse(key);if(parts[0]!==category)return [key];if(!replacement)return [];parts[0]=replacement;return [JSON.stringify(parts)]}catch(e){return [key]}}))];
  }
 }

 for(const plan of mealPlans){
  if(plan.id===activePlanId)continue;
  const assignments=plan.weekdayCategories||{};
  const overrides=plan.weekdayMealOverrides||{};
  for(const day of weekdays){
   const raw=assignments[day];const entries=(Array.isArray(raw)?raw:[raw]).filter(Boolean);
   if(!entries.includes(category))continue;
   assignments[day]=[...new Set(entries.flatMap(c=>c===category?(replacement?[replacement]:[]):[c]))];
   const oldKey=weekdaySlotKey(day,category);
   if(overrides[oldKey]!==undefined){
    if(replacement)overrides[weekdaySlotKey(day,replacement)]=overrides[oldKey];
    delete overrides[oldKey];
   }
   if(entries[0]===category)delete overrides[day];
  }
  plan.weekdayCategories=assignments;plan.weekdayMealOverrides=overrides;
  if(Array.isArray(plan.pinnedCats))plan.pinnedCats=[...new Set(plan.pinnedCats.flatMap(c=>c===category?(replacement?[replacement]:[]):[c]))];
 }
 saveActiveMealPlan();
}
function preserveOtherMealPlanChoices(day,category,capturedSchedules=null){
 saveActiveMealPlan();
 const schedules=capturedSchedules||new Map(mealPlans.map(plan=>[plan.id,getDisplayedWeekdayMealsForPlan(plan)]));
 for(const plan of mealPlans){
  rememberDependentSideState(plan,schedules.get(plan.id)||[]);plan.weekdayMealOverrides={...(plan.weekdayMealOverrides||{})};plan.cycleRetainedSlots={...(plan.cycleRetainedSlots||{})};plan.cycleSlotChoices={...(plan.cycleSlotChoices||{})};
  for(const item of schedules.get(plan.id)||[]){
   if(item.scheduleOnly||!rotationSelectable(item,plan)||(plan.id===activePlanId&&item.day===day&&item.cat===category))continue;
   const key=weekdaySlotKey(item.day,item.cat),id=String(item.meal.id),old=plan.cycleSlotChoices[key],manual=manualWeekdayMealChoice(plan,item.day,item.cat,id);
   plan.weekdayMealOverrides[key]=id;plan.cycleRetainedSlots[key]=id;
   plan.cycleSlotChoices[key]={...(old&&String(old.mealId)===id?old:{}),...(manual?{substitution:true,retain:true}:{}),...(day!=null?{retain:true}:{}),mealId:id,parentId:String(item.linkedTo??'')};
  }
 }
 weekdayMealOverrides={...(mealPlans.find(plan=>plan.id===activePlanId)?.weekdayMealOverrides||{})};
}
// Capture the whole schedule before a shared queue changes. Promotion replaces
// one unprotected active-plan slot; all other plan/weekday choices remain exact.
function prepareRecipePromotion(meal,pin=true){
 saveActiveMealPlan();
 const schedules=new Map(mealPlans.map(plan=>[plan.id,getDisplayedWeekdayMealsForPlan(plan)]));
 const plan=mealPlans.find(p=>p.id===activePlanId),entries=schedules.get(plan.id),grocery=captureGroceryCheckStates();
 const alreadyScheduled=[...schedules.values()].some(entries=>entries.some(item=>String(item.meal.id)===String(meal.id)));
 const candidates=alreadyScheduled?[]:orderedDays().filter(day=>{
  if(!rotationGroupScheduled(plan,day,meal.cat)||!recipeMatchesFilters(meal,plan.weekdayRecipeFilters?.[weekdaySlotKey(day,meal.cat)]||[]))return false;
  const current=entries.find(item=>item.day===day&&item.cat===meal.cat);
  if(!automaticSlotCandidates(plan,day,meal.cat,[...meals.filter(m=>String(m.id)!==String(meal.id)),{...meal,rotation:true}],entries).some(candidate=>String(candidate.id)===String(meal.id)))return false;
  const linked=current&&(current.linkedTo!=null||entries.some(parent=>parent.day===day&&parent!==current&&(parent.meal.linkedMealIds||[]).some(id=>String(id)===String(current.meal.id))));
  return !manualWeekdayMealChoice(plan,day,meal.cat)&&!current?.occasional&&!linked;
 });
 const today=new Date();today.setHours(0,0,0,0);
 function score(day){const current=entries.find(item=>item.day===day&&item.cat===meal.cat);if(!current)return Infinity;const date=recipeLastCookedTime(current.meal);return date!==null&&date<=today.getTime()?date:-Infinity}
 // Stable sorting leaves equal/unknown dates in the configured weekday order.
 candidates.sort((a,b)=>{const x=score(a),y=score(b);return x===y?0:x>y?-1:1});const day=candidates[0]||null;
 if(pin)preserveOtherMealPlanChoices(null,null,schedules);
 return {day,grocery,schedules,pinned:pin};
}
function finishRecipePromotion(meal,before){
 if(!before.pinned)preserveOtherMealPlanChoices(null,null,before.schedules);
 const plan=mealPlans.find(p=>p.id===activePlanId);
 meal.rotationPromotionPriority=Math.max(Date.now(),...meals.map(m=>Number(m.rotationPromotionPriority)||0))+1;
 for(const p of mealPlans)for(const choice of Object.values(p.cycleSlotChoices||{}))if(Array.isArray(choice.excludedMealIds))choice.excludedMealIds=choice.excludedMealIds.filter(id=>String(id)!==String(meal.id));
 if(before.day){
  const key=weekdaySlotKey(before.day,meal.cat),id=String(meal.id);
  setWeekdayOverride(before.day,meal.cat,id);
  plan.cycleRetainedSlots={...(plan.cycleRetainedSlots||{}),[key]:id};
  plan.cycleSlotChoices={...(plan.cycleSlotChoices||{}),[key]:{mealId:id,parentId:'',blockedParents:[]}};
 }
 saveWeekdayMealOverrides();reconcileActiveLinkedMeals();reconcileRotatedGroceryChecks(before.grocery,[]);
}
function promoteMealToRotation(meal){
 if(!meal.cat||meal.rotation)return;
 if(groceryCheckStorageInvalid){showAppMessage('Saved grocery check states could not be read. Export a backup before repairing this browser data.');return}
 snapshot();const before=prepareRecipePromotion(meal);
 meal.rotation=true;meal.recipeStatus='rotation';const from=meals.indexOf(meal);if(from>=0)meals.splice(from,1);
 const first=meals.findIndex(m=>m.cat===meal.cat&&m.rotation);if(first<0)meals.push(meal);else meals.splice(first,0,meal);
 finishRecipePromotion(meal,before);persist();renderList();
}
// Section moves reuse occurrence-aware scheduling and groceries without cooking events.
function prepareRecipeDemotion(){saveActiveMealPlan();return {schedules:new Map(mealPlans.map(p=>[p.id,queueWeekEntries(p)])),grocery:captureGroceryCheckStates()}}
function demoteMealToIdeas(meal,updateRecipe=null,prepared=null){
 if(updateRecipe)updateRecipe();applyRecipeBulk([String(meal.id)],{status:'up-next',upNextStar:true},{upNextFirst:String(meal.id)});
}
function recipeSectionMoveButton(meal){
 const button=document.createElement('button');button.type='button';button.className='recipe-section-move';
 const rotation=recipeStatus(meal)==='rotation',label=(rotation?'Pause ':'Resume ')+(meal.name||'recipe');button.title=label;button.setAttribute('aria-label',label);
 button.innerHTML='<svg viewBox="0 0 24 24" aria-hidden="true">'+(rotation?appIconSvg.pause:appIconSvg.play)+'</svg>';/* v609: pause and resume icons, not arrows */
 button.onclick=async e=>{e.preventDefault();e.stopPropagation();if(!rotation&&!await confirmRegularsMove([meal]))return;try{const organizing=recipeBulkMode,moved=selectedSharedRecipeIds([String(meal.id)]);applyRecipeBulk([String(meal.id)],rotation?{status:'up-next',upNextStar:true}:{status:'rotation'},{...(rotation?{upNextFirst:String(meal.id)}:{promoteQueue:true}),...(organizing?{render:false}:{})});if(organizing)for(const id of moved)recipeBulkIds.delete(String(id));setMasterRecipeSectionOpen(meal.cat,rotation?'up-next':'rotation',true);if(organizing)bulkRecipeRender({readOnly:true});else renderList()}catch(error){showAppMessage('Recipe could not be moved. '+error.message)}};return button;
}
// A recipe rotating out advances in every plan where it was being shown.
// Other visible recipes are preserved with explicit overrides so a category
// reorder does not unexpectedly rotate unrelated Breakfast/Lunch/Dinner meals.
// One-step restore of the display immediately before the most recent rotation.
// Kept separately from general Undo so the dedicated arrow remains available after a reload.
// Shared close header for the rotation menus and their empty-history message.
function appendRotationCloseHeader(panel,message,dismiss,compact=false){
 const header=document.createElement('div');header.style.cssText='display:flex;align-items:center;justify-content:space-between;gap:12px;margin-bottom:'+(compact?'0':'18px');
 const heading=document.createElement('h3');heading.textContent=message;heading.style.cssText='font-size:19px;font-weight:600;margin:0;min-width:0;flex:1;overflow-wrap:anywhere';
 const close=document.createElement('button');close.type='button';setIconButton(close,'cancel','Close');close.style.cssText+=';width:44px;height:44px;min-width:44px;min-height:44px;flex:0 0 44px';close.onclick=dismiss;
 header.append(heading,close);panel.append(header);
}
function showNoPreviousRotation(){
 const overlay=document.createElement('div');overlay.style.cssText='position:fixed;inset:0;z-index:20000;background:#0008;display:flex;align-items:center;justify-content:center;padding:18px';
 const panel=document.createElement('div');panel.setAttribute('role','dialog');panel.setAttribute('aria-modal','true');panel.setAttribute('aria-label','No previous rotation to restore.');panel.style.cssText='background:#fff;color:#242424;border-radius:16px;padding:16px 18px;width:100%;max-width:480px;box-shadow:0 12px 36px #0003';
 appendRotationCloseHeader(panel,'No previous rotation to restore.',()=>overlay.remove(),true);
 overlay.append(panel);overlay.addEventListener('click',event=>{if(event.target===overlay)overlay.remove()});overlay.addEventListener('keydown',event=>{if(event.key==='Escape'){event.preventDefault();overlay.remove()}});document.body.append(overlay);panel.querySelector('button').focus({preventScroll:true});
}
const ROTATION_BACK_KEY='mealRotationLastRotationBeforeV1';
// v674: the Rotate back copy keeps scheduling details only; recipe content (ingredients, steps, notes, links, AI version) is left out
// so the copy no longer doubles the app's storage. Rotate back never reads recipe content from it.
const ROTATION_BACK_DROP=['ingredients','instructions','notes','recipeNotes','ingredientStepLinks','recipeImportReferences','aiAltVersion','url','sourceUrl','originalRecipeUrl','ingredientImportUrl'];
function slimRotationRecord(record){if(!record||typeof record!=='object'||!Array.isArray(record.meals))return record;return {...record,meals:record.meals.map(meal=>{if(!meal||typeof meal!=='object')return meal;const copy={...meal};for(const key of ROTATION_BACK_DROP)delete copy[key];return copy})}}
function slimStoredRotationBack(){try{const raw=localStorage.getItem(ROTATION_BACK_KEY);if(!raw)return;const slim=JSON.stringify(slimRotationRecord(JSON.parse(raw)));if(slim.length<raw.length)localStorage.setItem(ROTATION_BACK_KEY,slim)}catch(e){}}
function rotateAllBack(){
 const previous=readPreviousRotation();if(!previous){showNoPreviousRotation();return}
 const slots=restorableRotationSlots(previous);if(!slots.length){showNoPreviousRotation();return}
 rotateSelectedBack(slots.map(rotationSlotKey),true);
}
// Offer all/select choices; closing leaves the one-step rotation history intact.
function openRotateBackOptions(){
 const previous=readPreviousRotation();
 if(!previous){showNoPreviousRotation();return;}
 const overlay=document.createElement('div');overlay.style.cssText='position:fixed;inset:0;background:#0008;z-index:10002;display:flex;align-items:center;justify-content:center;padding:18px';
 const panel=document.createElement('div');panel.setAttribute('role','dialog');panel.setAttribute('aria-modal','true');panel.setAttribute('aria-label','Rotate back recipes');panel.style.cssText='background:#fff;color:#242424;border-radius:16px;padding:22px;width:100%;max-width:480px;box-shadow:0 12px 36px #0003';
 appendRotationCloseHeader(panel,'Rotate back recipes',()=>overlay.remove());
 const actions=document.createElement('div');actions.style.cssText='display:flex;flex-direction:column;gap:12px';
 [['Rotate back all recipes',rotateAllBack],['Select recipes to rotate back',openRotateBackChooser]].forEach(([label,action])=>{const button=document.createElement('button');button.type='button';button.className='smallbtn';button.textContent=label;button.style.cssText='padding:12px 14px;width:100%;font-size:16px';button.onclick=()=>{overlay.remove();action()};actions.append(button)});
 panel.append(actions);overlay.append(panel);overlay.addEventListener('click',e=>{if(e.target===overlay)overlay.remove()});overlay.addEventListener('keydown',e=>{if(e.key==='Escape')overlay.remove()});document.body.append(overlay);
}
function readPreviousRotation(){
 try{const value=JSON.parse(localStorage.getItem(ROTATION_BACK_KEY)||'null');return value&&Array.isArray(value.meals)&&Array.isArray(value.mealPlans)?value:null}catch(e){return null}
}
function rotationGroupScheduled(plan,day,cat){const raw=plan?.weekdayCategories?.[day];return (Array.isArray(raw)?raw:[raw]).includes(cat)}
function rotationSelectable(item,plan){if(item.servingParentId)return false;if(item.scheduleOnly)return true;if(item.occasional)return false;return item.scheduledSlot===true||rotationGroupScheduled(plan,item.day,item.cat)||(item.linkedTo==null&&!item.parentId)}
function cycleAffectedEntries(entries,selected,plan){
 const keys=new Set(selected.map(rotationOccurrenceKey));
 return entries.filter(item=>keys.has(rotationOccurrenceKey(item))||selected.some(owner=>String(item.servingParentId||'')===String(owner.meal.id)&&item.day===owner.day)||selected.some(owner=>!owner.scheduleOnly&&owner.day===item.day&&pairedMainGroup(plan,item.day,item.cat)===owner.cat)||(!rotationGroupScheduled(plan,item.day,item.cat)&&item.linkedTo!=null&&selected.some(owner=>owner.day===item.day&&String(owner.meal?.id??owner.mealId)===String(item.linkedTo))));
}
function previousRotationSlots(previous){
 const entries=Array.isArray(previous.rotationOccurrences)?previous.rotationOccurrences.map(item=>({...item,meal:previous.meals.find(m=>String(m.id)===String(item.mealId))||(item.scheduleOnly?rotationWeekEntries(previous.mealPlans.find(p=>p.id===item.planId),previous).find(entry=>entry.day===item.day&&entry.cat===item.cat)?.meal:null)})).filter(item=>item.meal):previous.mealPlans.flatMap(plan=>rotationWeekEntries(plan,previous).map(item=>({...item,planId:plan.id,planName:plan.name})));
 return entries.filter(item=>rotationSelectable(item,previous.mealPlans.find(p=>p.id===item.planId)));
}
function rotationOccurrenceKey(item){return cookingOccurrenceKey({planId:String(item.planId),day:item.day,mealId:String(item.meal?.id??item.mealId),parentId:String(item.parentId??item.linkedTo??'')})}
function rotationSlotKey(item){return item.planId+'||'+weekdaySlotKey(item.day,item.cat)}
// A history snapshot supplies scheduling choices, never recipe records.
function restorableRotationSlots(previous){
 return previousRotationSlots(previous).filter(item=>{
  const plan=mealPlans.find(p=>p.id===item.planId),meal=meals.find(m=>String(m.id)===String(item.meal.id));
  if(item.scheduleOnly)return !!plan&&!!weekSchedule(previous.mealPlans.find(p=>p.id===item.planId)).slots[temporarySlotKey(item.day,item.cat)]&&(item.cat==='@day'||cats.includes(item.cat));
  if(!plan||!meal||!rotationGroupScheduled(plan,item.day,item.cat))return false;
  const old=previous.mealPlans.find(p=>p.id===item.planId),substitution=manualWeekdayMealChoice(old,item.day,item.cat,item.meal.id),dependent=!!pairedMainGroup(old,item.day,item.cat);
  return substitution||meal.rotation&&(meal.cat===item.cat||dependent);
 });
}
function rotateSelectedBack(selected,restoreAll=false){
 const previous=readPreviousRotation();if(!previous||!selected.length)return;
 saveActiveMealPlan();
 const beforeIds=new Set(getDisplayedWeekdayMeals().map(({meal})=>String(meal.id)));
 const priorSlots=restorableRotationSlots(previous),requested=priorSlots.filter(item=>selected.includes(rotationSlotKey(item))),desired=priorSlots.filter(item=>cycleAffectedEntries([item],requested.filter(owner=>owner.planId===item.planId),previous.mealPlans.find(plan=>plan.id===item.planId)).length);
 if(!desired.length)return;
 const restoringSlots=new Set(desired.map(rotationSlotKey));
 const retained=new Map(mealPlans.map(plan=>[plan.id,getDisplayedWeekdayMealsForPlan(plan).filter(item=>rotationSelectable(item,plan)&&!restoringSlots.has(rotationSlotKey({...item,planId:plan.id})))]));
 const groceryBefore=captureGroceryCheckStates();
 if(restoreAll)clearCookingForCycleBack(previous);else clearCookingForSlots(desired);
 snapshot();
 for(const plan of mealPlans){const overrides={...(plan.weekdayMealOverrides||{})},pins={...(plan.cycleRetainedSlots||{})},choices={...(plan.cycleSlotChoices||{})};for(const item of retained.get(plan.id)||[]){if(item.scheduleOnly)continue;const key=weekdaySlotKey(item.day,item.cat);overrides[key]=String(item.meal.id);pins[key]=String(item.meal.id);const old=choices[key],valid=old&&String(old.mealId)===String(item.meal.id),manual=manualWeekdayMealChoice(plan,item.day,item.cat,item.meal.id);choices[key]={...(valid?old:{}),...(manual?{substitution:true}:{}),mealId:String(item.meal.id),parentId:String(item.linkedTo??''),retain:manual||desired.some(x=>x.planId===plan.id&&x.day===item.day)||!!(valid&&old.retain),blockedParents:valid?old.blockedParents||[]:[]}}plan.weekdayMealOverrides=overrides;plan.cycleRetainedSlots=pins;plan.cycleSlotChoices=choices;}
 // Keep unselected meals and current edits intact; restore only selected slots.
 for(const item of desired){
  const plan=mealPlans.find(p=>p.id===item.planId);
  if(item.scheduleOnly){
   const old=previous.mealPlans.find(p=>p.id===item.planId),key=temporarySlotKey(item.day,item.cat);editableWeekSchedule(plan).slots[key]=JSON.parse(JSON.stringify(old.weekSchedule.slots[key]));
   // Rotating a hidden slot may reopen its deferred original. Restore the
   // underlying choice as well as the empty/one-time presentation on Rotate Back.
   const keys=item.cat==='@day'?new Set(['weekdayMealOverrides','cycleRetainedSlots','cycleSlotChoices'].flatMap(field=>Object.keys(old[field]||{}).concat(Object.keys(plan[field]||{}))).filter(key=>key.startsWith(item.day+'::'))):new Set([weekdaySlotKey(item.day,item.cat)]);
   const raw=plan.weekdayCategories?.[item.day],groups=Array.isArray(raw)?raw:[raw];if(item.cat==='@day'||groups[0]===item.cat)keys.add(item.day);
   for(const field of ['weekdayMealOverrides','cycleRetainedSlots','cycleSlotChoices'])for(const key of keys){
    plan[field]={...(plan[field]||{})};if(Object.hasOwn(old[field]||{},key))plan[field][key]=JSON.parse(JSON.stringify(old[field][key]));else delete plan[field][key];
   }
   continue;
  }
  clearTemporarySlot(plan,item.day,item.cat);
  const priorPlan=previous.mealPlans.find(p=>p.id===item.planId),priorChoice=priorPlan?.cycleSlotChoices?.[weekdaySlotKey(item.day,item.cat)],dependent=!!pairedMainGroup(priorPlan,item.day,item.cat),substitution=priorPlan?.cycleSlotChoices?.[weekdaySlotKey(item.day,item.cat)]?.substitution===true||!!(dependent&&plan&&!pairedMainGroup(plan,item.day,item.cat)&&item.meal.cat!==item.cat);
  if(!plan||!meals.some(m=>String(m.id)===String(item.meal.id)&&(substitution||(m.rotation&&(m.cat===item.cat||dependent)))))continue;
  const overrides={...(plan.weekdayMealOverrides||{})};
  const raw=(plan.weekdayCategories||{})[item.day];const groups=Array.isArray(raw)?raw:[raw];
  if(groups[0]===item.cat)delete overrides[item.day];
  overrides[weekdaySlotKey(item.day,item.cat)]=String(item.meal.id);
  plan.cycleRetainedSlots={...(plan.cycleRetainedSlots||{}),[weekdaySlotKey(item.day,item.cat)]:String(item.meal.id)};
  // Preserve the saved choice metadata, including paired-side queue protection;
  // validate IDs against current recipes rather than restoring recipe records.
  plan.cycleSlotChoices={...(plan.cycleSlotChoices||{}),[weekdaySlotKey(item.day,item.cat)]:{...(String(priorChoice?.mealId)===String(item.meal.id)?JSON.parse(JSON.stringify(priorChoice)):{}),...(substitution?{substitution:true}:{}),mealId:String(item.meal.id),parentId:(()=>{const parent=String(item.parentId??item.linkedTo??'');return meals.some(m=>String(m.id)===parent&&(m.linkedMealIds||[]).some(id=>String(id)===String(item.meal.id)))?parent:''})(),retain:true}};
  plan.weekdayMealOverrides=overrides;
 }
 // Restore linked children's positions from the saved pre-cycle order.
 const restoringIds=new Set(desired.filter(item=>rotationAdvancesRecipe(item,previous.mealPlans.find(plan=>plan.id===item.planId),rotationWeekEntries(previous.mealPlans.find(plan=>plan.id===item.planId),previous))).map(item=>String(item.meal.id)));
 for(const item of desired.filter(item=>rotationAdvancesRecipe(item,previous.mealPlans.find(plan=>plan.id===item.planId))))for(const linkedId of (Array.isArray(item.meal.linkedMealIds)?item.meal.linkedMealIds:[]))restoringIds.add(String(linkedId));
 for(const item of desired){const meal=meals.find(m=>String(m.id)===String(item.meal.id)),prior=previous.meals.find(m=>String(m.id)===String(item.meal.id));if(meal?.rotation&&meal.rotationPromotionPriority==null&&Number.isFinite(prior?.rotationPromotionPriority))meal.rotationPromotionPriority=prior.rotationPromotionPriority;}
 for(const cat of new Set(previous.meals.filter(m=>restoringIds.has(String(m.id))).map(m=>m.cat))){
  const priorOrder=previous.meals.filter(m=>m.cat===cat&&m.rotation).map(m=>String(m.id));
  const currentSlots=[];
  meals.forEach((m,i)=>{if(m.cat===cat&&m.rotation)currentSlots.push(i)});
  const current=currentSlots.map(i=>meals[i]);
  const rank=id=>priorOrder.indexOf(String(id));
  const restored=current.filter(m=>restoringIds.has(String(m.id))).sort((a,b)=>rank(a.id)-rank(b.id));
  const remaining=current.filter(m=>!restoringIds.has(String(m.id)));
  const reordered=restored.concat(remaining);
  currentSlots.forEach((slot,i)=>{meals[slot]=reordered[i]});
 }
 const restoredEntries=previous.mealPlans.flatMap(plan=>cycleAffectedEntries(getDisplayedWeekdayMealsForPlan(plan,null,previous).map(item=>({...item,planId:plan.id})),desired.filter(item=>item.planId===plan.id),plan));
 applyRestoredCookedDates(meals,restoredRotationCookedDates(previous,new Set(restoredEntries.map(rotationOccurrenceKey))));
 restoreRotationCalendarSlots(previous,desired);restoreFavoriteRotationTurns(previous,desired);
 if(restoreAll)for(const plan of mealPlans){const old=previous.mealPlans.find(p=>p.id===plan.id);for(const day of new Set(desired.filter(item=>item.planId===plan.id).map(item=>item.day))){const order=old?.weekSchedule?.order?.[day];if(order&&!weekSchedule(plan).order[day])editableWeekSchedule(plan).order[day]=[...order]}}
 if(desired.some(item=>rotationAdvancesRecipe(item,previous.mealPlans.find(p=>p.id===item.planId))))previouslyActiveLinkedIds=new Set();
 const activePlan=mealPlans.find(p=>p.id===activePlanId);
 weekdayMealOverrides={...(activePlan?.weekdayMealOverrides||{})};saveWeekdayMealOverrides();
 try{localStorage.removeItem(ROTATION_BACK_KEY)}catch(e){}
 const groceryRestored=mealPlans.flatMap(plan=>cycleAffectedEntries((getDisplayedWeekdayMealsForPlan(plan)).map(item=>({...item,planId:plan.id})),desired.filter(item=>item.planId===plan.id),plan));
 if(restoreAll){checkedIngredients=new Set(previous.checkedIngredients||[]);localStorage.setItem('mealRotationCheckedIngredientsV1',JSON.stringify([...checkedIngredients]));}
 reconcileRotatedGroceryChecks(groceryBefore,groceryRestored,previous);
 resetGroceriesForNewTopMeals(beforeIds);topIngredientExpanded.clear();topIngredientManualHiddenOverride.clear();persist();renderTabs();renderList();
}
function openRotateBackChooser(){
 const previous=readPreviousRotation();if(!previous){showNoPreviousRotation();return;}
 const currentPlans=new Map(mealPlans.map(plan=>[plan.id,getDisplayedWeekdayMealsForPlan(plan)]));
 const choices=restorableRotationSlots(previous).filter(item=>{
  const plan=mealPlans.find(p=>p.id===item.planId);if(!plan)return false;
  const now=(currentPlans.get(item.planId)||[]).find(x=>x.day===item.day&&x.cat===item.cat);
  if(item.scheduleOnly){const old=previous.mealPlans.find(p=>p.id===item.planId),key=temporarySlotKey(item.day,item.cat);return JSON.stringify(weekSchedule(plan).slots[key]??null)!==JSON.stringify(weekSchedule(old).slots[key]??null)}
  return now&&String(now.meal.id)!==String(item.meal.id);
 });
 if(!choices.length){appDialog('Meals already match the previous rotation.','','alert');return;}
 const overlay=document.createElement('div');overlay.style.cssText='position:fixed;inset:0;background:#0008;z-index:10002;display:flex;align-items:center;justify-content:center;padding:16px';
 const box=document.createElement('div');box.style.cssText='background:white;color:#222;border-radius:14px;padding:18px;max-width:520px;width:100%;max-height:82vh;overflow:hidden;display:flex;flex-direction:column;box-shadow:0 8px 30px #0004';
 const title=document.createElement('h3');title.textContent='Select meals to rotate back';title.style.margin='0 0 8px';box.append(title);
 const list=document.createElement('div');list.style.cssText='overflow-y:auto;min-height:0;flex:1';const boxes=[];
 choices.forEach(item=>{const label=document.createElement('label');label.style.cssText='display:flex;align-items:center;gap:10px;padding:10px 2px;border-bottom:1px solid #eee;font-size:16px';const cb=document.createElement('input');cb.type='checkbox';cb.checked=true;cb.style.cssText='width:20px;height:20px;flex:0 0 20px';const key=item.planId+'||'+weekdaySlotKey(item.day,item.cat);boxes.push({cb,key});const span=document.createElement('span');span.textContent=(mealPlans.length>1?item.planName+' · ':'')+item.day+' · '+item.cat+' — '+item.meal.name;label.append(cb,span);list.append(label)});box.append(list);
 const controls=document.createElement('div');controls.style.cssText='display:flex;gap:14px;align-items:center;margin-top:10px';
 const selectAll=document.createElement('button');selectAll.type='button';selectAll.textContent='Select all';selectAll.className='smallbtn';selectAll.onclick=()=>boxes.forEach(x=>x.cb.checked=true);
 const selectNone=document.createElement('button');selectNone.type='button';selectNone.textContent='Deselect all';selectNone.className='smallbtn';selectNone.onclick=()=>boxes.forEach(x=>x.cb.checked=false);bindSelectAllState(selectAll,selectNone,()=>boxes.map(x=>x.cb));
 const apply=document.createElement('button');apply.type='button';apply.textContent='Move selected';apply.className='smallbtn';apply.onclick=()=>{const chosen=boxes.filter(x=>x.cb.checked).map(x=>x.key);overlay.remove();rotateSelectedBack(chosen)};
 const cancel=document.createElement('button');cancel.type='button';cancel.textContent='Cancel';cancel.className='smallbtn';cancel.onclick=()=>overlay.remove();controls.append(selectAll,selectNone,apply,cancel);controls.style.flexWrap='wrap';box.append(controls);overlay.append(box);overlay.addEventListener('click',e=>{if(e.target===overlay)overlay.remove()});document.body.append(overlay);
}
// Resolve a rotation against the whole resulting plan, not only earlier days.
// Reservations and temporary choices affect selection only; skipped recipes never
// leave their queue positions or acquire cooking/history changes.
function resolveRotatedMealSlots(plan, selected, retained){
 const slots=new Set(selected.map(item=>weekdaySlotKey(item.day,item.cat)));
 const reserved=new Map();
 for(const item of retained){if(!reserved.has(item.cat))reserved.set(item.cat,new Set());reserved.get(item.cat).add(String(item.meal.id))}
 function keepChoice(item){
  const key=weekdaySlotKey(item.day,item.cat),id=String(item.meal.id);
  plan.weekdayMealOverrides[key]=id;plan.cycleRetainedSlots[key]=id;
  plan.cycleSlotChoices[key]={...plan.cycleSlotChoices[key],...(isBuiltinSides(item.cat)?{sideSelection:'automatic'}:{}),mealId:id,parentId:String(item.linkedTo??'')};
 }
 let resolved=getDisplayedWeekdayMealsForPlan(plan,null,null,reserved);
 for(const item of resolved)if(slots.has(weekdaySlotKey(item.day,item.cat)))keepChoice(item);
 const tried=new Map();
 // Linked replacements take priority. Resolve any ordinary selected slot that
 // now conflicts with a retained meal, a linked replacement, or another new pick.
 // Each slot tries a recipe at most once, including cyclic linked definitions.
 while(true){
  resolved=getDisplayedWeekdayMealsForPlan(plan);
  const linked=item=>item.linkedTo!=null||resolved.some(parent=>parent!==item&&parent.day===item.day&&(parent.meal.linkedMealIds||[]).some(id=>String(id)===String(item.meal.id))&&!(plan.cycleSlotChoices[weekdaySlotKey(item.day,item.cat)]?.blockedParents||[]).some(id=>String(id)===String(parent.meal.id)));
  const fixed=resolved.filter(item=>!slots.has(weekdaySlotKey(item.day,item.cat))||linked(item));
  const used=new Map(),dependentUsed=new Set(fixed.map(item=>sharedRecipeIdentity(item.meal)));
  for(const item of fixed){if(!used.has(item.cat))used.set(item.cat,new Set());used.get(item.cat).add(String(item.meal.id))}
  let changed=false;
  for(const item of resolved){
   const key=weekdaySlotKey(item.day,item.cat);
   if(!slots.has(key)||linked(item))continue;
   const ids=used.get(item.cat)||new Set(),id=String(item.meal.id);
   if(ids.has(id)||(item.dependentSide&&dependentUsed.has(sharedRecipeIdentity(item.meal)))){
    if(!tried.has(key))tried.set(key,new Set());tried.get(key).add(id);
    const occupied=new Set(resolved.filter(other=>other!==item&&(item.dependentSide||other.cat===item.cat)).map(other=>item.dependentSide?sharedRecipeIdentity(other.meal):String(other.meal.id)));
    const next=automaticSlotCandidates(plan,item.day,item.cat,meals,resolved).find(meal=>!occupied.has(item.dependentSide?sharedRecipeIdentity(meal):String(meal.id))&&!tried.get(key).has(String(meal.id)));
    if(next){tried.get(key).add(String(next.id));keepChoice({day:item.day,cat:item.cat,meal:next});changed=true;break}
   }
   ids.add(id);used.set(item.cat,ids);if(item.dependentSide)dependentUsed.add(sharedRecipeIdentity(item.meal));
  }
  if(!changed)return;
 }
}
function moveDisplayedMealsToBottom(selectedSlots=null,allTabs=false,markCooked=false,retainedSlots=null,beforeState=null,preview=false,transactional=false){
 if(groceryCheckStorageInvalid){showAppMessage('Saved grocery check states could not be read. Export a backup before repairing this browser data.');return;}
 saveActiveMealPlan();
 const prior=new Map(mealPlans.map(plan=>[plan.id,rotationWeekEntries(plan)]));
 const scope=advanceScopePlans(allTabs);
 // Explicit cycling advances manual substitutions too. Unchecked slots and
 // automatic queue changes retain their existing manual-choice protections.
 const selected=[];
 for(const plan of scope){
  for(const item of rotationSelectionEntries(plan)){
   const key=allTabs?plan.id+'||'+weekdaySlotKey(item.day,item.cat):weekdaySlotKey(item.day,item.cat);
   if(rotationSelectable(item,plan)&&(!selectedSlots||selectedSlots.has(key)))selected.push({...item,planId:plan.id});
  }
 }
 for(const plan of scope){const entries=prior.get(plan.id)||[],owners=selected.filter(item=>item.planId===plan.id);for(const item of entries)if(rotationSelectable(item,plan)&&owners.some(owner=>!owner.scheduleOnly&&owner.day===item.day&&pairedMainGroup(plan,item.day,item.cat)===owner.cat)&&!selected.some(other=>rotationOccurrenceKey(other)===rotationOccurrenceKey({...item,planId:plan.id})))selected.push({...item,planId:plan.id});}
 if(!selected.length)return;
 const hiddenRotated=[];for(const plan of scope){const base=queueWeekEntries(plan),keys=new Set(selected.filter(item=>item.planId===plan.id&&item.scheduleOnly).map(item=>temporarySlotKey(item.day,item.cat)));for(const entry of base)if(keys.has(temporaryGroceryOwner(plan,entry,base)))hiddenRotated.push({...entry,planId:plan.id,exact:true,scheduleOnly:true})}
 const rotationNow=new Date(),calendars=new Map();
 for(const plan of scope)if(selected.some(item=>item.planId===plan.id)){
  const calendar=rotationCalendarForPlan(plan,prior.get(plan.id)||[],rotationNow);calendars.set(plan.id,calendar);plan.rotationCalendar=calendar;
 }
 if(beforeState)beforeState={...beforeState,mealPlans:beforeState.mealPlans.map(plan=>calendars.has(plan.id)?{...plan,rotationCalendar:rotationCalendarForPlan(plan,getDisplayedWeekdayMealsForPlan(plan,null,beforeState),rotationNow)}:plan)};
 const selectedKeys=new Set(selected.map(rotationOccurrenceKey));
 const affected=[];const rotationOccurrences=[];
 for(const plan of mealPlans)for(const item of prior.get(plan.id)||[]){
  const occurrence={...item,planId:plan.id,planName:plan.name};
  rotationOccurrences.push({planId:plan.id,planName:plan.name,day:item.day,cat:item.cat,mealId:String(item.meal.id),parentId:String(item.linkedTo??''),scheduledSlot:rotationGroupScheduled(plan,item.day,item.cat),...(item.occasional?{occasional:true}:{}),...(item.scheduleOnly?{scheduleOnly:true}:{})});
  if(cycleAffectedEntries([occurrence],selected.filter(x=>x.planId===plan.id),plan).length)affected.push({...occurrence,exact:true});
 }
 // Capture the exact state before this rotation, including cross-tab meal overrides.
 // A manual move stages its destination first; keep its true pre-change Undo/Cycle Back state.
 const undoBefore=beforeState||JSON.parse(captureState()),{lastRotationBefore:oldRotationHistory,manualGroceriesUndo,...rotationBefore}=undoBefore;
 const rotationRecord={...rotationBefore,cycledAt:rotationNow.toISOString(),rotationOccurrences:beforeState?beforeState.mealPlans.flatMap(plan=>rotationWeekEntries(plan,beforeState).map(item=>({planId:plan.id,planName:plan.name,day:item.day,cat:item.cat,mealId:String(item.meal.id),parentId:String(item.linkedTo??''),scheduledSlot:rotationGroupScheduled(plan,item.day,item.cat),...(item.occasional?{occasional:true}:{}),...(item.scheduleOnly?{scheduleOnly:true}:{})}))):rotationOccurrences,cookingCycledContexts:affected.concat(hiddenRotated).map(x=>({planId:x.planId,day:x.day,cat:x.cat,mealId:String(x.meal.id),parentId:String(x.linkedTo??''),exact:true}))};
 const linkedIds=new Set();
 for(const item of selected){const {meal,cat}=item,plan=mealPlans.find(p=>p.id===item.planId);if(!rotationAdvancesRecipe(item,plan,prior.get(plan.id)||[]))continue;if(dependentSideAutomatic(plan,item,prior.get(plan.id)||[])){linkedIds.add(String(meal.id));continue}
  if(meal.cat!==cat)continue;
  linkedIds.add(String(meal.id));
  if(meal.linkGroup)meals.filter(m=>m.linkGroup===meal.linkGroup).forEach(m=>linkedIds.add(String(m.id)));
 }
 for(const item of affected)if(item.meal.cat===item.cat&&rotationAdvancesRecipe(item,mealPlans.find(p=>p.id===item.planId),prior.get(item.planId)||[]))linkedIds.add(String(item.meal.id));
 // Queue: any served Regular that leaves (hand-picked ones too) goes down its group's list.
 // v448: also when it was served on another group's day (e.g. a Weekend Regular put by hand on a Rice day).
 for(const item of selected)if(!item.scheduleOnly&&item.meal&&!item.meal.temporaryMeal&&item.meal.cat&&recipeStatus(item.meal)==='rotation')linkedIds.add(String(item.meal.id));
 const groceryBefore=captureGroceryCheckStates();
 const beforeIds=new Set(getDisplayedWeekdayMeals().map(({meal})=>String(meal.id)));
 if(!preview){if(!transactional)snapshot(JSON.stringify(undoBefore));retainDueMakeAheadTasks()}
 rotationRecord.favoriteRotationTurns=[];for(const item of selected.filter(item=>!item.servingRuleManaged&&rotationAdvancesRecipe(item,mealPlans.find(p=>p.id===item.planId),prior.get(item.planId)||[]))){const plan=mealPlans.find(p=>p.id===item.planId),source=dependentSideAutomatic(plan,item,prior.get(plan.id)||[])?item.meal.cat:item.cat,signature=plan&&advanceFavoriteRotation(plan,source,item.meal);if(signature)rotationRecord.favoriteRotationTurns.push({planId:plan.id,day:item.day,cat:source,slotCat:item.cat,mealId:String(item.meal.id),labels:[],signature})}

 for(const meal of meals)if(linkedIds.has(String(meal.id)))delete meal.rotationPromotionPriority;
 const byCategory={};
 for(const m of meals){
  if(m.rotation&&linkedIds.has(String(m.id))){
   if(!byCategory[m.cat])byCategory[m.cat]=[];
   byCategory[m.cat].push(m);
  }
 }
 for(const [cat,toMove] of Object.entries(byCategory))placeRotatedOut(cat,toMove);
 for(const plan of mealPlans){
  const overrides={...(plan.weekdayMealOverrides||{})},pins={...(plan.cycleRetainedSlots||{})},choices=JSON.parse(JSON.stringify(plan.cycleSlotChoices||{}));
  const entries=prior.get(plan.id)||[],planSelected=selected.filter(item=>item.planId===plan.id);
  for(const [key,choice]of Object.entries(choices))if((selectedSlots===null&&scope.includes(plan))||planSelected.some(item=>key.startsWith(item.day+'::'))){delete choice.excludedMealIds;delete choice.empty;}
  for(const item of entries){
   if(!rotationSelectable(item,plan)||item.scheduleOnly)continue;
   const {day,cat,meal}=item,key=weekdaySlotKey(day,cat),scopedKey=(allTabs?plan.id+'||':'')+key;
   const raw=plan.weekdayCategories?.[day],categories=Array.isArray(raw)?raw:[raw];
   if(categories[0]===cat)delete overrides[day];
   if(selectedKeys.has(rotationOccurrenceKey({...item,planId:plan.id}))){
    delete overrides[key];delete pins[key];
    const blocked=entries.filter(parent=>parent.day===day&&!planSelected.some(x=>x.day===day&&String(x.meal.id)===String(parent.meal.id))&&(parent.meal.linkedMealIds||[]).some(id=>{const target=meals.find(m=>String(m.id)===String(id));return target&&linkedRecipePlacement(plan,day,parent,target,entries)===cat})).map(parent=>String(parent.meal.id));
    choices[key]={parentId:'',avoidMealId:String(meal.id),...(pairedMainGroup(plan,day,cat)?{previousGroupId:groupIdentity(meal.cat)}:{}),blockedParents:[...new Set(blocked)]};
   }else{
    const old=choices[key],valid=old&&String(old.mealId)===String(meal.id),manual=manualWeekdayMealChoice(plan,day,cat,meal.id);
    const blocked=(valid?old.blockedParents||[]:[]).filter(id=>entries.some(parent=>parent.day===day&&String(parent.meal.id)===String(id))&&!planSelected.some(parent=>parent.day===day&&String(parent.meal.id)===String(id)));
    overrides[key]=String(meal.id);pins[key]=String(meal.id);
    choices[key]={...(valid?old:{}),...(manual?{substitution:true}:{}),mealId:String(meal.id),parentId:String(item.linkedTo??''),retain:manual||!!((allTabs||plan.id===activePlanId)&&retainedSlots?.has(scopedKey))||!!(valid&&old.retain),blockedParents:blocked};
   }
  }
  // A temporary empty/one-time slot can conceal a real queued recipe. When
  // it expires, release automatic pins; the hidden meal was not consumed, so
  // do not mark it as an outgoing recipe to avoid. Explicit manual choices stay.
  for(const hidden of hiddenRotated.filter(item=>item.planId===plan.id)){
   if(!rotationGroupScheduled(plan,hidden.day,hidden.cat))continue;
   const key=weekdaySlotKey(hidden.day,hidden.cat),old=choices[key];
   if(manualWeekdayMealChoice(plan,hidden.day,hidden.cat,hidden.meal.id))continue;
   delete overrides[key];delete pins[key];
   const assigned=plan.weekdayCategories?.[hidden.day];
   if((Array.isArray(assigned)?assigned:[assigned])[0]===hidden.cat)delete overrides[hidden.day];
   choices[key]={parentId:'',blockedParents:old?.blockedParents||[]};
  }
  for(const item of planSelected.filter(item=>item.emptyAssigned)){
   const key=weekdaySlotKey(item.day,item.cat);delete overrides[key];delete pins[key];
   const raw=plan.weekdayCategories?.[item.day];if((Array.isArray(raw)?raw:[raw])[0]===item.cat)delete overrides[item.day];
   choices[key]={parentId:'',blockedParents:choices[key]?.blockedParents||[]};
  }
  plan.weekdayMealOverrides=overrides;
  if(Object.keys(pins).length||plan.cycleRetainedSlots)plan.cycleRetainedSlots=pins;
  plan.cycleSlotChoices=choices;
 }
 for(const item of selected.filter(item=>item.scheduleOnly)){const plan=mealPlans.find(p=>p.id===item.planId);clearTemporarySlot(plan,item.day,item.cat)}
 // Reopen affected groups through automatic preferences, not hidden pins.
 // Include earlier unconsumed queue entries when old metadata identifies only
 // one deferred day. This also supports schedules saved before deferredMealIds.
 const outgoingIds=new Set(selected.filter(item=>!item.scheduleOnly).map(item=>String(item.meal.id)));
 const affectedKeys=new Set(affected.map(rotationOccurrenceKey));
 const fixedIds=new Set([...prior].flatMap(([planId,items])=>items.filter(item=>!item.scheduleOnly&&!affectedKeys.has(rotationOccurrenceKey({...item,planId}))).map(item=>String(item.meal.id))));
 // Unselected temporary slots also reserve their underlying selections. They
 // are absent from the visible prior list, but another tab must keep its turn.
 for(const oldPlan of rotationBefore.mealPlans){
  const base=getDisplayedWeekdayMealsForPlan(oldPlan,null,rotationBefore,null,true);
  for(const entry of base){
   const owner=temporaryGroceryOwner(oldPlan,entry,base);if(!owner)continue;
   const cycled=selected.some(item=>item.planId===oldPlan.id&&item.scheduleOnly&&temporarySlotKey(item.day,item.cat)===owner);
   const choice=oldPlan.cycleSlotChoices?.[weekdaySlotKey(entry.day,entry.cat)],deferred=choice?.deferredMealIds?.some(id=>String(id)!==String(entry.meal.id));
   if(!cycled||manualWeekdayMealChoice(oldPlan,entry.day,entry.cat,entry.meal.id)&&!deferred)fixedIds.add(String(entry.meal.id));
  }
 }
 for(const plan of scope){
  const oldPlan=rotationBefore.mealPlans.find(old=>old.id===plan.id),hidden=hiddenRotated.filter(item=>item.planId===plan.id),hiddenSet=new Set(hidden);
  const reopening=selected.filter(item=>item.planId===plan.id&&!item.scheduleOnly).concat(hidden).sort((a,b)=>orderedDays().indexOf(a.day)-orderedDays().indexOf(b.day));
  // This week has been read; from here next week is being chosen.
  if(rotationPendingCookTimes)rotationRecentCookTimes=rotationPendingCookTimes;
  const due=new Map(),groups=new Set(),manualHidden=new Set(),reset=new Set();
  const hiddenGroups=new Set(hidden.filter(item=>rotationGroupScheduled(plan,item.day,item.cat)).map(item=>item.cat));
  for(const item of reopening){
   if(!rotationGroupScheduled(plan,item.day,item.cat))continue;
   const key=weekdaySlotKey(item.day,item.cat),old=oldPlan?.cycleSlotChoices?.[key];
   const raw=old?.deferredMealIds?.length?old.deferredMealIds:old?.skipReplacement&&old.avoidMealId?[old.avoidMealId]:[];
   const ids=raw.map(String).filter(id=>id!==String(item.meal.id)&&!linkedIds.has(id));
   if(hiddenSet.has(item)&&manualWeekdayMealChoice(oldPlan,item.day,item.cat,item.meal.id)&&!ids.length){manualHidden.add(key);fixedIds.add(String(item.meal.id));continue;}
   if(raw.length)reset.add(key);
   if(hiddenSet.has(item)||raw.length)groups.add(item.cat);
   if(!due.has(item.cat))due.set(item.cat,[]);
   for(const id of ids)if(!due.get(item.cat).includes(id))due.get(item.cat).push(id);
  }
  const rank=new Map(rotationBefore.meals.map((meal,index)=>[String(meal.id),index])),pending=new Map(),assigned=new Map();
  for(const cat of groups){
   const held=(due.get(cat)||[]).sort((a,b)=>(rank.get(a)??Infinity)-(rank.get(b)??Infinity));
   if(!hiddenGroups.has(cat)){pending.set(cat,held);continue;}
   const first=reopening.find(item=>item.cat===cat&&!manualHidden.has(weekdaySlotKey(item.day,item.cat))),old=first&&oldPlan?.cycleSlotChoices?.[weekdaySlotKey(first.day,cat)];
   const firstHeld=old?.deferredMealIds?.some(id=>String(id)!==String(first.meal.id))||old?.skipReplacement&&old.avoidMealId&&String(old.avoidMealId)!==String(first.meal.id);
   const queue=automaticRecipeCandidates(cat,[],meals,plan).map(meal=>String(meal.id)),end=Math.max(-1,...held.map(id=>queue.indexOf(id)));
   const ids=firstHeld?held:queue.slice(0,end+1);
   pending.set(cat,ids.filter(id=>!outgoingIds.has(id)&&!fixedIds.has(id)));
   assigned.set(cat,new Set());
  }
  for(const item of reopening){
   const key=weekdaySlotKey(item.day,item.cat);if(!groups.has(item.cat)||manualHidden.has(key)||!rotationGroupScheduled(plan,item.day,item.cat))continue;
   // No temporary slot in this group: retain the established rotation behavior.
   if(!hiddenGroups.has(item.cat)){
    const ids=pending.get(item.cat);if(!ids.length&&!reset.has(key))continue;
    delete plan.weekdayMealOverrides[key];delete plan.cycleRetainedSlots[key];
    const raw=plan.weekdayCategories?.[item.day],categories=Array.isArray(raw)?raw:[raw];if(categories[0]===item.cat)delete plan.weekdayMealOverrides[item.day];
    plan.cycleSlotChoices[key]={parentId:'',avoidMealId:String(item.meal.id),blockedParents:plan.cycleSlotChoices[key]?.blockedParents||[]};
    const possible=automaticSlotCandidates(plan,item.day,item.cat),next=ids.map(id=>possible.find(meal=>String(meal.id)===id)).find(Boolean);
    if(next){const id=String(next.id);ids.splice(ids.indexOf(id),1);plan.weekdayMealOverrides[key]=id;plan.cycleRetainedSlots[key]=id;plan.cycleSlotChoices[key].mealId=id;}
    continue;
   }
   delete plan.weekdayMealOverrides[key];delete plan.cycleRetainedSlots[key];
   const raw=plan.weekdayCategories?.[item.day],categories=Array.isArray(raw)?raw:[raw];if(categories[0]===item.cat)delete plan.weekdayMealOverrides[item.day];
   plan.cycleSlotChoices[key]={parentId:'',blockedParents:plan.cycleSlotChoices[key]?.blockedParents||[],...(!hiddenSet.has(item)?{avoidMealId:String(item.meal.id)}:{})};
   const possible=automaticSlotCandidates(plan,item.day,item.cat),used=assigned.get(item.cat),available=possible.filter(meal=>!used.has(String(meal.id))&&!fixedIds.has(String(meal.id)));
   const ids=pending.get(item.cat),next=ids.map(id=>available.find(meal=>String(meal.id)===id)).find(Boolean)||available.find(meal=>!outgoingIds.has(String(meal.id)))||available[0];
   if(next){const id=String(next.id);used.add(id);if(ids.includes(id))ids.splice(ids.indexOf(id),1);plan.weekdayMealOverrides[key]=id;plan.cycleRetainedSlots[key]=id;plan.cycleSlotChoices[key].mealId=id;}
  }
 }
 for(const plan of scope){const entries=prior.get(plan.id)||[];rememberDependentSideState(plan,entries);for(const day of weekdays){const raw=plan.weekdayCategories?.[day];for(const cat of Array.isArray(raw)?raw:[raw]){if(!cat)continue;const parent=pairedMainGroup(plan,day,cat);if(!parent)continue;const owner=selected.some(item=>!item.scheduleOnly&&item.planId===plan.id&&item.day===day&&item.cat===parent),side=selected.some(item=>!item.scheduleOnly&&item.planId===plan.id&&item.day===day&&item.cat===cat);if(!owner&&!side)continue;const key=dependentSideKey(day,cat),old=plan.dependentSideState[key];plan.dependentSideState[key]={...old,...(owner?{mainId:'__rotating__'}:{}),mealId:'',automatic:false};if(owner&&!entries.some(item=>item.day===day&&item.cat===cat)){delete plan.cycleSlotChoices?.[weekdaySlotKey(day,cat)];delete plan.weekdayMealOverrides?.[weekdaySlotKey(day,cat)];delete plan.cycleRetainedSlots?.[weekdaySlotKey(day,cat)]}}}}
 const resolvingActive=mealPlans.find(plan=>plan.id===activePlanId);weekdayMealOverrides={...(resolvingActive?.weekdayMealOverrides||{})};
 // Resolve selected slots through the existing linked-priority planner. Retained
 // parents are suppressed only in explicitly rotated groups; new mains may link in.
 for(const plan of mealPlans){
  const planSelected=selected.filter(item=>item.planId===plan.id&&!item.scheduleOnly);
  if(!planSelected.length)continue;
  plan.cycleRetainedSlots={...(plan.cycleRetainedSlots||{})};
  const retained=(prior.get(plan.id)||[]).filter(item=>!affected.some(outgoing=>outgoing.planId===plan.id&&rotationOccurrenceKey(outgoing)===rotationOccurrenceKey({...item,planId:plan.id})));
  resolveRotatedMealSlots(plan,planSelected,retained);
  const resolved=getDisplayedWeekdayMealsForPlan(plan);for(const item of planSelected)if(pairedMainGroup(plan,item.day,item.cat)&&sideServeWith(plan,item.day,item.cat,resolved).length&&!resolved.some(now=>now.day===item.day&&now.cat===item.cat)){const key=weekdaySlotKey(item.day,item.cat);plan.cycleSlotChoices[key]={...plan.cycleSlotChoices[key],empty:true,sideUnavailable:true};}
 }
 const activePlan=mealPlans.find(plan=>plan.id===activePlanId);
 weekdayMealOverrides={...(activePlan?.weekdayMealOverrides||{})};
 const rotatedOut=affected.filter(item=>!item.scheduleOnly&&!getDisplayedWeekdayMealsForPlan(mealPlans.find(plan=>plan.id===item.planId)).some(next=>next.day===item.day&&next.cat===item.cat&&String(next.meal.id)===String(item.meal.id)));
 const cookedResult=markCooked?recordRotatedMealsCooked(rotatedOut,calendars,rotationNow):{updates:[],skipped:[]};rotationRecord.cookedDateUpdates=cookedResult.updates;
 advanceRotationCalendars(calendars,affected,rotationNow,selectedSlots===null);
 if(preview)return;
 saveWeekdayMealOverrides();
 clearCycledCookingContexts(affected.concat(hiddenRotated));
 reconcileRotatedGroceryChecks(groceryBefore,affected.concat(hiddenRotated));
 resetGroceriesForNewTopMeals(beforeIds);
 topIngredientExpanded.clear();topIngredientManualHiddenOverride.clear();
 try{localStorage.setItem(ROTATION_BACK_KEY,JSON.stringify(slimRotationRecord(rotationRecord)))}catch(e){}
 persist();if(!transactional){renderTabs();renderList()}
}
// Cooking history is stored on the meal itself so existing data exports include it.
function appendLastCookedLabel(parent,meal){
 const label=lastCookedLabel(meal);if(!showLastCooked||!label)return;
 const date=document.createElement('div');date.className='meal-last-cooked';date.textContent=label;
 date.title='Tap to edit last cooked date';date.setAttribute('role','button');date.tabIndex=0;
 date.onclick=e=>{e.stopPropagation();editMealCookedDate(meal)};
 date.onkeydown=e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();e.stopPropagation();editMealCookedDate(meal)}};
 parent.append(date);
}
function lastCookedLabel(meal){
 if(!meal.lastCooked)return '';
 const date=new Date(meal.lastCooked);
 return Number.isNaN(date.getTime())?'':'Last cooked '+date.toLocaleDateString(undefined,{month:'short',day:'numeric',year:'numeric'});
}
// Scheduled local dates are assigned when an occurrence is created, never inferred
// from the day it is cycled or from a number of rotations. V1 dates were guesses.
const cookingWeekdays=['Sunday','Monday','Tuesday','Wednesday','Thursday','Friday','Saturday'];
function cookingLocalDate(date){return date.getFullYear()+'-'+String(date.getMonth()+1).padStart(2,'0')+'-'+String(date.getDate()).padStart(2,'0')}
function parseCookingLocalDate(value){
 if(typeof value!=='string'||!/^\d{4}-\d{2}-\d{2}$/.test(value))return null;
 const date=new Date(value+'T12:00:00');return !Number.isNaN(date.getTime())&&cookingLocalDate(date)===value?date:null;
}
function cookingPlanningWeekStart(now=new Date()){
 const date=new Date(now),start=cookingWeekdays.indexOf(startWeekday);date.setHours(12,0,0,0);
 date.setDate(date.getDate()-(date.getDay()-(start<0?1:start)+7)%7);return date;
}
function cookingDateInWeek(day,start){
 const target=cookingWeekdays.indexOf(day);if(target<0||!start)return null;
 const date=new Date(start);date.setDate(date.getDate()+(target-start.getDay()+7)%7);return date;
}
function nextScheduledCookingDate(day,now,week=null,prior=null){
 let date=cookingDateInWeek(day,week||cookingPlanningWeekStart(now));if(!date)return null;
 while(cookingLocalDate(date)<cookingLocalDate(now))date.setDate(date.getDate()+7);
 const saved=parseCookingLocalDate(prior);if(saved&&saved>date)date=saved;
 return cookingLocalDate(date);
}
function rotationCalendarSlot(item){return weekdaySlotKey(item.day,item.cat)+(item.occasional?'::one-time':'::slot')}
function rotationCalendarForPlan(plan,entries,now=new Date()){
 const saved=plan.rotationCalendar,dated=saved?.version===2,occurrences={},assignedOn={},assignedAt={},slots={};
 const canAssign=!restoringRotationCalendars&&dated;
 for(const item of entries){
  const key=rotationOccurrenceKey({...item,planId:plan.id}),stored=dated?parseCookingLocalDate(saved.occurrences?.[key]):null;
  const on=dated?parseCookingLocalDate(saved.assignedOn?.[key]):null;
  const floor=plan.mealPlanWeekStartV1?mealPlanWeekStart(plan):null,stale=!!(floor&&stored&&stored<floor);
  let date=!stale&&stored&&on&&on<=stored&&cookingWeekdays[stored.getDay()]===item.day?cookingLocalDate(stored):null;
  const known=dated&&!stale&&Object.prototype.hasOwnProperty.call(saved.occurrences||{},key);
  if(!known&&canAssign){const prior=stale?null:parseCookingLocalDate(saved?.slots?.[rotationCalendarSlot(item)]);date=prior?cookingLocalDate(prior):cookingLocalDate(cookingDateInWeek(item.day,mealPlanWeekStart(plan)))}
  occurrences[key]=date;assignedOn[key]=known?saved.assignedOn?.[key]||null:date?(date<cookingLocalDate(now)?date:cookingLocalDate(now)):null;assignedAt[key]=known?saved.assignedAt?.[key]||null:date?now.toISOString():null;
 }
 // A linked-only attachment has its parent's scheduled date, not a separate week.
 for(const item of entries)if(item.linkedTo!=null&&!rotationGroupScheduled(plan,item.day,item.cat)){
  const parent=entries.find(parent=>parent.day===item.day&&String(parent.meal.id)===String(item.linkedTo));if(!parent)continue;
  const key=rotationOccurrenceKey({...item,planId:plan.id}),owner=rotationOccurrenceKey({...parent,planId:plan.id});
  occurrences[key]=occurrences[owner];assignedOn[key]=assignedOn[owner];assignedAt[key]=assignedAt[owner];
 }
 const weeks=[];
 for(const item of entries){const key=rotationOccurrenceKey({...item,planId:plan.id}),date=occurrences[key];slots[rotationCalendarSlot(item)]=date;if(date&&rotationSelectable(item,plan))weeks.push(cookingLocalDate(cookingPlanningWeekStart(parseCookingLocalDate(date))))}
 const calendar={version:2,weekStart:weeks.length?weeks.sort()[0]:null,occurrences,assignedOn,assignedAt,slots};
 if(dated&&saved.legacyCalendar)calendar.legacyCalendar=saved.legacyCalendar;
 else if(saved&&!dated)calendar.legacyCalendar=JSON.parse(JSON.stringify(saved));
 return calendar;
}
function occurrenceDateDiagnostic(){
 const draft=bulkRecipeStorageDraft;try{bulkRecipeStorageDraft=new Map(Array.from({length:localStorage.length},(_,i)=>{const key=localStorage.key(i);return [key,localStorage.getItem(key)]}));const data=basicOccurrenceDateDiagnostic();data.overviewWeekOffset=overviewWeekOffset;data.activePlanId=activePlanId;data.showMealPlanTabs=showMealPlanTabs;data.plans=mealPlans.map(plan=>({id:plan.id,currentAnchor:cookingLocalDate(mealPlanWeekStart(plan)),nextAnchor:previewMealPlanAdvance(null,null,plan.id).plan.mealPlanWeekStartV1}));data.tasks=scheduledMakeAheadTasks(true).filter(item=>item.plan.id===activePlanId).map(item=>({key:item.key,scheduled:item.scheduled,due:realPreparationDue(item),storedDue:item.due,daysBefore:item.task.daysBefore,hoursBefore:item.task.hoursBefore,preview:item.preview,complete:item.complete}));data.queues=cats.filter(groupUsesRotation).map(cat=>({groupId:groupIdentity(cat,true),queue:automaticRecipeCandidates(cat,[],meals,mealPlans.find(p=>p.id===activePlanId)).map(m=>({id:String(m.id),lastCooked:m.lastCooked||null,favorite:!!m.favorite})),choices:Object.entries(mealPlans.find(p=>p.id===activePlanId)?.cycleSlotChoices||{}).filter(([key])=>key.endsWith('::'+cat)).map(([key,choice])=>({key,mealId:choice.mealId,manual:!!choice.substitution,retain:!!choice.retain,skip:!!choice.skipReplacement,carried:!!choice.carried}))}));return data}finally{bulkRecipeStorageDraft=draft}
}
function basicOccurrenceDateDiagnostic(){
 const plan=mealPlans.find(p=>p.id===activePlanId);if(!plan)return {kind:'occurrence-date-diagnostic',version:1,rows:[]};
 const fixes=legacyLocalDateRepairs(),calendar=plan.rotationCalendar||{},anchor=mealPlanWeekStart(plan);
 return {kind:'occurrence-date-diagnostic',version:1,generatedAt:new Date().toISOString(),localToday:cookingLocalDate(new Date()),timezone:Intl.DateTimeFormat().resolvedOptions().timeZone,firstWeekday:orderedDays()[0],configuredWeekdayOrder:orderedDays(),planningWeekStartToday:cookingLocalDate(cookingPlanningWeekStart()),displayedWeekOffset:rotationWeekOffset,explicitWeekStart:plan.mealPlanWeekStartV1||null,calendarVersion:calendar.version||null,calendarWeekStart:calendar.weekStart||null,derivedWeekStart:cookingLocalDate(anchor),rows:getDisplayedWeekdayMealsForPlan(plan).map(entry=>{
  const key=rotationOccurrenceKey({...entry,planId:plan.id}),choice=plan.cycleSlotChoices?.[weekdaySlotKey(entry.day,entry.cat)]||{};
  return {day:entry.day,storedDate:calendar.occurrences?.[key]||null,slotDate:calendar.slots?.[rotationCalendarSlot(entry)]||null,assignedOn:calendar.assignedOn?.[key]||null,assignedAt:calendar.assignedAt?.[key]||null,anchorDate:cookingLocalDate(cookingDateInWeek(entry.day,anchor)),occasional:!!entry.occasional,linked:!!entry.linkedTo,temporary:!!entry.meal.temporaryMeal,manualSlot:!!weekSchedule(plan).slots[temporarySlotKey(entry.day,entry.cat)],choice:{skipReplacement:choice.skipReplacement===true,substitution:!!choice.substitution,avoidMeal:!!choice.avoidMealId},cooked:!!cookingSession(cookingContext(plan.id,entry.day,entry.cat,entry.meal))?.cookedDate,repairEligible:fixes.some(f=>f.planId===plan.id&&f.key===key),priorRepair:plan.occurrenceDateRepairsV1?.[key]||null};
 })};
}
let legacyLocalDatesChecked=false;
function legacyLocalDateRepairs(){
 const fixes=[];for(const plan of mealPlans){const calendar=plan.rotationCalendar;if(calendar?.version!==2||!calendar.weekStart)continue;const start=mealPlanWeekStart(plan),end=new Date(start);end.setDate(end.getDate()+7);
  for(const entry of getDisplayedWeekdayMealsForPlan(plan)){if(entry.occasional||entry.linkedTo||entry.meal.temporaryMeal||weekSchedule(plan).slots[temporarySlotKey(entry.day,entry.cat)])continue;const key=rotationOccurrenceKey({...entry,planId:plan.id}),choice=plan.cycleSlotChoices?.[weekdaySlotKey(entry.day,entry.cat)],date=parseCookingLocalDate(calendar.occurrences[key]),on=parseCookingLocalDate(calendar.assignedOn[key]),target=cookingDateInWeek(entry.day,start),next=new Date(target);next.setDate(next.getDate()+7);
   if(!(choice?.skipReplacement||choice?.substitution||choice?.avoidMealId)||!date||!on||date.getTime()!==next.getTime()||on<target||(on.getTime()===target.getTime()&&!(choice?.skipReplacement===true&&Number.isFinite(Date.parse(calendar.assignedAt?.[key]))&&cookingLocalDate(new Date(calendar.assignedAt[key]))===cookingLocalDate(target)))||on>=end||cookingSession(cookingContext(plan.id,entry.day,entry.cat,entry.meal))?.cookedDate)continue;
   fixes.push({planId:plan.id,key,day:entry.day,cat:entry.cat,from:cookingLocalDate(date),to:cookingLocalDate(target)});
  }
 }return fixes;
}
function recordedPendingDateRepairs(){
 const repairs=[];for(const plan of mealPlans)for(const [key,proof]of Object.entries(plan.occurrenceDateRepairsV1||{})){
  const from=parseCookingLocalDate(proof?.from),to=parseCookingLocalDate(proof?.to);if(proof?.reason!=='local-replacement-rollover'||!from||!to||plan.rotationCalendar?.occurrences?.[key]!==proof.to)continue;
  const next=new Date(to);next.setDate(next.getDate()+7);if(cookingLocalDate(next)!==proof.from)continue;
  if(!getDisplayedWeekdayMealsForPlan(plan).some(entry=>rotationOccurrenceKey({...entry,planId:plan.id})===key))continue;
  if((plan.makeAheadPending||[]).some(item=>{try{const parts=JSON.parse(item.key);return parts[0]===key&&parts[1]===proof.from&&parts[2]!=='preview'&&item.scheduled===proof.from&&!!item.task}catch(_){return false}}))repairs.push({planId:plan.id,key,from:proof.from,to:proof.to});
 }return repairs;
}
function repairLegacyCurrentPlanDates(){
 if(legacyLocalDatesChecked||bulkRecipeStorageDraft||!recipeBulkBackupAPI||groceryCheckStorageInvalid||cookingStorageInvalid)return;legacyLocalDatesChecked=true;const fixes=legacyLocalDateRepairs(),pendingRepairs=recordedPendingDateRepairs();if(!fixes.length&&!pendingRepairs.length)return;
 const undoBefore=captureState(),memory={mealPlans,groceryOccurrenceChecks},before=recipeBulkBackupAPI.capture(),grocery=captureGroceryCheckStates();
 try{
  recipeBulkBackupAPI.validate(before);bulkRecipeStorageDraft=new Map(Array.from({length:localStorage.length},(_,i)=>{const key=localStorage.key(i);return [key,localStorage.getItem(key)]}));mealPlans=JSON.parse(JSON.stringify(mealPlans));groceryOccurrenceChecks=JSON.parse(JSON.stringify(groceryOccurrenceChecks));
  for(const fix of fixes){const plan=mealPlans.find(p=>p.id===fix.planId),entries=getDisplayedWeekdayMealsForPlan(plan),entry=entries.find(e=>rotationOccurrenceKey({...e,planId:plan.id})===fix.key);if(!entry)continue;plan.occurrenceDateRepairsV1={...(plan.occurrenceDateRepairsV1||{}),[fix.key]:{from:fix.from,to:fix.to,assignedOn:plan.rotationCalendar.assignedOn[fix.key],reason:'local-replacement-rollover'}};copyOccurrenceDate(plan,entry,fix.to,true,true);for(const side of entries.filter(e=>e.day===entry.day&&String(e.linkedTo)===String(entry.meal.id)&&!rotationGroupScheduled(plan,e.day,e.cat)))copyOccurrenceDate(plan,side,fix.to,true,true);plan.rotationCalendar=rotationCalendarForPlan(plan,entries)}
  for(const fix of pendingRepairs){const plan=mealPlans.find(plan=>plan.id===fix.planId);carryRepairedPendingTasks(plan,fix.key,fix.from,fix.to)}
  if(fixes.length)carryDatedGroceryChecks(grocery,null);localStorage.setItem(mealPlansKey,JSON.stringify({plans:mealPlans,activeId:activePlanId}));const proposed=recipeBulkBackupAPI.capture();recipeBulkBackupAPI.validate(proposed);bulkRecipeStorageDraft=null;recipeBulkBackupAPI.restore(proposed,{id:'local-date-repair:'+JSON.stringify({fixes,pendingRepairs}),kind:'plan-date-repair',ownerId:null});snapshot(undoBefore);
 }catch(error){bulkRecipeStorageDraft=null;({mealPlans,groceryOccurrenceChecks}=memory);showAppMessage('The local replacement date repair could not be saved. Existing data was retained. '+error.message)}finally{bulkRecipeStorageDraft=null}
}
function scheduledCalendarEntries(plan){
 // Tab-strip visibility does not affect scheduling. Deduplicate the same occurrence once.
 const current=plan.id===activePlanId?{...plan,weekdayCategories,weekdayMealOverrides,weekdayRecipeFilters}:plan;
 return [...new Map(getDisplayedWeekdayMealsForPlan(current).map(item=>[rotationOccurrenceKey({...item,planId:plan.id}),item])).values()];
}
function reconcileRotationCalendars(){
 if(!rotationCalendarTrackingReady)return;
 let changed=stabilizeAutomaticWeekSlots();const now=new Date();
 for(const plan of mealPlans){
  const entries=scheduledCalendarEntries(plan),calendar=rotationCalendarForPlan(plan,entries,now);inheritNewSimpleSideOccurrences(plan,entries,plan.rotationCalendar,calendar);
  if(JSON.stringify(plan.rotationCalendar)!==JSON.stringify(calendar)){plan.rotationCalendar=calendar;changed=true}
 }
 if(changed)try{localStorage.setItem(mealPlansKey,JSON.stringify({plans:mealPlans,activeId:activePlanId}))}catch(e){}
}
function cookedDateForWeekday(day,weekStart=null,now=new Date()){
 const date=cookingDateInWeek(day,parseCookingLocalDate(weekStart));return date&&cookingLocalDate(date)<=cookingLocalDate(now)?date:null;
}
function outgoingOccurrenceDate(item,calendar=null,now=new Date()){
 const explicit=parseCookingLocalDate(cookingSession(cookingContext(item.planId,item.day,item.cat,item.meal,item.linkedTo??item.parentId))?.cookedDate);
 if(explicit)return explicit;
 return scheduledOccurrenceDate(item,calendar,now);
}
function scheduledOccurrenceDate(item,calendar=null,now=new Date()){
 const key=rotationOccurrenceKey(item),stored=parseCookingLocalDate(calendar?.occurrences?.[key]);if(stored)return stored;
 const legacy=calendar?.legacyCalendar||calendar;
 return cookingDateInWeek(item.day,parseCookingLocalDate(legacy?.weekStart)||cookingPlanningWeekStart(now));
}
function recordRotatedMealsCooked(selected,calendars=new Map(),now=new Date()){
 const groups=new Map(),skipped=[],identity=meal=>meal.linkGroup?'linked:'+meal.linkGroup:'meal:'+meal.id;
 for(const item of selected){
  const key=rotationOccurrenceKey(item),date=outgoingOccurrenceDate(item,calendars.get(item.planId),now);
  if(!date||cookingLocalDate(date)>cookingLocalDate(now)){skipped.push(item.meal.name||'Untitled meal');continue}
  const id=identity(item.meal);if(!groups.has(id))groups.set(id,[]);groups.get(id).push({key,date:cookingLocalDate(date)});
  spiceMixRecordUse(item.meal,cookingLocalDate(date),occurrenceMultiplier(cookingContext(item.planId,item.day,item.cat,item.meal,item.linkedTo??item.parentId)),key);
 }
 const updates=[];
 for(const meal of meals){
  const events=groups.get(identity(meal));if(!events?.length)continue;
  const date=parseCookingLocalDate(events.map(event=>event.date).sort().at(-1)),existing=meal.lastCooked?new Date(meal.lastCooked):null;
  if(!existing||Number.isNaN(existing.getTime())||date>existing){const before=meal.lastCooked??null,after=date.toISOString();meal.lastCooked=after;updates.push({mealId:String(meal.id),before,after,events})}
 }
 return {updates,skipped:[...new Set(skipped)]};
}
function advanceRotationCalendars(calendars,affected,now,wholeWeek=false){
 for(const plan of mealPlans){
  const before=calendars.get(plan.id);if(!before)continue;
  const entries=getDisplayedWeekdayMealsForPlan(plan),outgoing=new Set(affected.filter(item=>item.planId===plan.id).map(rotationOccurrenceKey));
  let incomingWeek=null;
  if(wholeWeek){
   const current=cookingPlanningWeekStart(now),old=parseCookingLocalDate(before.weekStart);
   if(old){old.setDate(old.getDate()+7);incomingWeek=old>current?old:current}
   else{incomingWeek=current;if(cookingLocalDate(incomingWeek)<cookingLocalDate(now))incomingWeek.setDate(incomingWeek.getDate()+7)}
  }
  const calendar={...before,occurrences:{},assignedOn:{},assignedAt:{},slots:{}};
  for(const item of entries){
   const key=rotationOccurrenceKey({...item,planId:plan.id}),known=Object.prototype.hasOwnProperty.call(before.occurrences||{},key);
   if(known&&!outgoing.has(key)){calendar.occurrences[key]=before.occurrences[key];calendar.assignedOn[key]=before.assignedOn[key];calendar.assignedAt[key]=before.assignedAt[key]}
   else{calendar.occurrences[key]=nextScheduledCookingDate(item.day,now,incomingWeek,before.occurrences?.[key]);calendar.assignedOn[key]=cookingLocalDate(now);calendar.assignedAt[key]=now.toISOString();initializeSimpleSideOccurrence(plan,item,calendar)}
  }
  plan.rotationCalendar=calendar;plan.rotationCalendar=rotationCalendarForPlan(plan,entries,now);
 }
}
function restoreRotationCalendarSlots(previous,desired){
 const wasRestoring=restoringRotationCalendars;restoringRotationCalendars=true;
 try{for(const plan of mealPlans){
  const selected=desired.filter(item=>item.planId===plan.id);if(!selected.length)continue;
  const old=previous.mealPlans.find(old=>old.id===plan.id);if(!old)continue;
  const prior=rotationCalendarForPlan(old,getDisplayedWeekdayMealsForPlan(old,null,previous));
  const entries=getDisplayedWeekdayMealsForPlan(plan),current=rotationCalendarForPlan(plan,entries);
  for(const item of cycleAffectedEntries(entries.map(item=>({...item,planId:plan.id})),selected,plan)){
   const key=rotationOccurrenceKey(item);current.occurrences[key]=prior.occurrences[key]??null;current.assignedOn[key]=prior.assignedOn[key]??null;current.assignedAt[key]=prior.assignedAt[key]??null;restoreSimpleSideOccurrence(plan,item,old,current,prior);
  }
  plan.rotationCalendar=current;plan.rotationCalendar=rotationCalendarForPlan(plan,entries);
 }}finally{restoringRotationCalendars=wasRestoring}
}
function restoredRotationCookedDates(previous,keys=null){
 const result=new Map(),updates=Array.isArray(previous.cookedDateUpdates)?previous.cookedDateUpdates:[];
 for(const meal of meals){
  const update=updates.find(update=>update.mealId===String(meal.id));let value=meal.lastCooked??null;
  if(update&&value===update.after){
   const remaining=keys?(update.events||[]).filter(event=>!keys.has(event.key)):[];
   value=update.before;for(const event of remaining){const date=parseCookingLocalDate(event.date),prior=value?new Date(value):null;if(date&&(!prior||Number.isNaN(prior.getTime())||date>prior))value=date.toISOString()}
  }
  result.set(String(meal.id),value);
 }
 return result;
}
function applyRestoredCookedDates(records,dates){for(const meal of records)if(dates.has(String(meal.id))){const value=dates.get(String(meal.id));if(value===null)delete meal.lastCooked;else meal.lastCooked=value}}
function refreshAutomaticCookedOrder(meal){
 const groups=new Set(sharedRecipeMembers(meal).map(m=>m.cat));for(const plan of mealPlans)for(const [key,choice]of Object.entries(plan.cycleSlotChoices||{})){
  const split=key.indexOf('::'),day=key.slice(0,split),cat=key.slice(split+2);if(!groups.has(cat)||choice.substitution||choice.parentId||choice.skipReplacement||manualWeekdayMealChoice(plan,day,cat,choice.mealId))continue;
  delete plan.weekdayMealOverrides?.[key];delete plan.cycleRetainedSlots?.[key];delete plan.cycleSlotChoices[key];
 }weekdayMealOverrides={...mealPlans.find(p=>p.id===activePlanId).weekdayMealOverrides};
}
function editMealCookedDate(meal,onChanged=null,context=null){
 const d=recipeBulkDialog('Edit last cooked date'),overlay=d.overlay,panel=d.panel;
 const name=document.createElement('div');name.textContent=meal.name||'Meal';name.style.marginBottom='12px';panel.append(name);
 const field=document.createElement('input');field.type='date';field.setAttribute('aria-label','Choose last cooked date');
 field.style.cssText='width:100%;min-width:0;min-height:44px;border:0;background:transparent;color:inherit;font-size:16px';
 if(meal.lastCooked){const d=new Date(meal.lastCooked);if(!Number.isNaN(d.getTime())){const local=new Date(d.getTime()-d.getTimezoneOffset()*60000);field.value=local.toISOString().slice(0,10)}}
 const dateWrap=document.createElement('div');dateWrap.style.cssText='position:relative;border:1px solid #aaa;border-radius:9px;padding:13px 14px;display:flex;align-items:center;justify-content:space-between;min-height:52px';
 const dateText=document.createElement('span');dateText.hidden=true;
 const showDate=()=>{dateText.textContent=field.value?new Date(field.value+'T12:00:00').toLocaleDateString(undefined,{month:'long',day:'numeric',year:'numeric'}):'Select a date'};
 showDate();field.addEventListener('change',showDate);
 dateWrap.append(dateText);const calendarIcon=document.createElement('span');calendarIcon.innerHTML='<svg width="23" height="23" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><rect x="3" y="5" width="18" height="16" rx="2"/><path d="M7 2v6M17 2v6M3 10h18"/></svg>';dateWrap.append(calendarIcon,field);
 dateWrap.onclick=event=>{if(event.target===field)return;try{field.showPicker()}catch(e){field.focus()}};panel.append(dateWrap);
 const actions=document.createElement('div');actions.className='meal-unified-actions';actions.style.marginTop='10px';
 const button=(label,type,fn)=>{const el=document.createElement('button');el.type='button';setIconButton(el,type,label);el.style.width='52px';el.style.height='48px';el.onclick=fn;actions.append(el)};
 button('Save','save',()=>{if(!field.value)return;const date=new Date(field.value+'T12:00:00');if(Number.isNaN(date.getTime()))return;snapshot();for(const m of meals)if(m.id===meal.id||(meal.linkGroup&&m.linkGroup===meal.linkGroup))m.lastCooked=date.toISOString();spiceMixRecordUse(meal,field.value,context?occurrenceMultiplier(context):recipeDefaultMultiplier(meal.id));if(context){cookingSession(context,true);const next=JSON.parse(JSON.stringify(cookingSessions));next.occurrences[cookingOccurrenceKey(context)].cookedDate=field.value;writeCookingSessions(next)}refreshAutomaticCookedOrder(meal);persist();d.close();renderList();onChanged?.()});
 button('Clear date','delete',async()=>{if(await appDialog('Are you sure you want to delete '+(meal.lastCooked?lastCookedLabel(meal).replace(/^Last cooked /,''):'this date')+'?',null,'yesno')!==true)return;snapshot();for(const m of meals)if(m.id===meal.id||(meal.linkGroup&&m.linkGroup===meal.linkGroup))delete m.lastCooked;if(context&&cookingSession(context)){const next=JSON.parse(JSON.stringify(cookingSessions));delete next.occurrences[cookingOccurrenceKey(context)].cookedDate;writeCookingSessions(next)}refreshAutomaticCookedOrder(meal);persist();d.close();renderList();onChanged?.()});
 button('Cancel','cancel',()=>d.close()); panel.append(actions);overlay.append(panel);
 overlay.addEventListener('click',e=>{if(e.target===overlay)d.close()});
 overlay.addEventListener('keydown',e=>{if(e.key==='Escape'){e.preventDefault();d.close()}});
 document.body.append(overlay);return d;
}
// Rotate-out menu: keep the cooking-date choice between uses.
const ROTATE_MARK_COOKED_KEY='mealRotationMarkRotatedCookedV1';
function advanceWholeGroceryWeek(allTabs,markCooked){
 const before=JSON.parse(captureState());before.manualGroceriesUndo=manualGroceryItems();const previous=history.at(-1);
 moveDisplayedMealsToBottom(null,allTabs,markCooked,null,before);
 if(history.at(-1)!==previous)saveManualGroceryItems(before.manualGroceriesUndo.filter(item=>!item.checked));
}
// "Pin a meal" (2026-11-23): a pin belongs to the day's slot plus the meal in it, so it clears itself when that slot's meal changes.
function slotPinKey(item){return weekdaySlotKey(item.day,item.cat)}
function slotPinMealId(item){const id=item?.meal?.id;return id==null||String(id).startsWith('empty:')||item.emptyWeek||item.dayPlaceholder||item.temporaryEmpty?null:String(id)}
function slotPinned(plan,item){const id=slotPinMealId(item);return !!id&&plan?.pinnedMealsV1?.[slotPinKey(item)]===id}
// v442: Clear meal on a pinned day hides it for THIS week only (a temporary slot); the pin stays. These find such
// days and, when the new week starts (or is previewed), give the pinned meal back so the pin keeps it.
function clearedPinnedEntry(plan,item){
 const pin=plan?.pinnedMealsV1?.[slotPinKey(item)],slot=weekSchedule(plan).slots[temporarySlotKey(item.day,item.cat)];if(!pin||slot?.kind!=='empty')return null;
 if(slot.clearedPinnedMeal&&String(slot.clearedPinnedMeal.id)===String(pin))return {day:item.day,cat:item.cat,meal:slot.clearedPinnedMeal,restore:{kind:'once',meal:slot.clearedPinnedMeal}};
 const under=underlyingSlotMeal(plan,item.day,item.cat);return under&&String(under.meal?.id)===String(pin)?under:null;
}
/* v647 (her request 2026-12-08): choosing a different meal on a pinned day lasts this week only. The pin stays, the pinned meal
   comes back on Start next week, and the chooser offers 'Back to pinned: <meal>' meanwhile. Saved as plan.pinnedSwapsV1[slot]={mealId,meal?}
   (meal = a copy of a one-time meal, which has no recipe record to come back from). */
function pinnedSwapFor(plan,day,category,meal,occasional,options){
 if(occasional||options.automatic||options.restoringPin||!category||category==='@day')return null;const key=weekdaySlotKey(day,category);if(!plan.pinnedMealsV1?.[key])return null;
 const now=getDisplayedWeekdayMealsForPlan(plan).find(x=>x.day===day&&x.cat===category&&x.linkedTo==null&&!x.occasional);if(!now||!slotPinned(plan,now)||String(now.meal.id)===String(meal.id))return null;
 return {mealId:String(now.meal.id),...(now.meal.temporaryMeal?{meal:JSON.parse(JSON.stringify(now.meal))}:{})};
}
function recordPinnedSwap(plan,day,category,meal,swap){
 if(!category||category==='@day')return;const key=weekdaySlotKey(day,category),old=plan.pinnedSwapsV1?.[key];
 if(swap)plan.pinnedSwapsV1={...(plan.pinnedSwapsV1||{}),[key]:swap};else if(old&&String(old.mealId)===String(meal.id)){const next={...plan.pinnedSwapsV1};delete next[key];if(Object.keys(next).length)plan.pinnedSwapsV1=next;else delete plan.pinnedSwapsV1}
}
function pinnedSwapRecord(plan,day,category){const key=weekdaySlotKey(day,category),rec=plan?.pinnedSwapsV1?.[key];return rec&&String(plan.pinnedMealsV1?.[key]||'')===String(rec.mealId)?rec:null}
function pinnedSwapMeal(rec){return rec?.meal||meals.find(m=>String(m.id)===String(rec?.mealId))||null}
/* Put the pinned meal back in its slot (used by Start next week and by 'Back to pinned'). */
function applyPinnedSwapBack(plan,day,category,rec){
 const key=weekdaySlotKey(day,category);
 if(rec.meal)editableWeekSchedule(plan).slots[temporarySlotKey(day,category)]={kind:'once',meal:JSON.parse(JSON.stringify(rec.meal))};
 else{const id=String(rec.mealId);clearTemporarySlot(plan,day,category);plan.weekdayMealOverrides={...plan.weekdayMealOverrides,[key]:id};plan.cycleRetainedSlots={...plan.cycleRetainedSlots,[key]:id};plan.cycleSlotChoices={...plan.cycleSlotChoices,[key]:{...plan.cycleSlotChoices?.[key],mealId:id,parentId:'',retain:true,substitution:true}};if(plan.id===activePlanId)weekdayMealOverrides={...weekdayMealOverrides,[key]:id}}
 const next={...plan.pinnedSwapsV1};delete next[key];if(Object.keys(next).length)plan.pinnedSwapsV1=next;else delete plan.pinnedSwapsV1;
}
/* O4 (v760): Other meals this week. plan.extraMealsV1=[{id,mealId?,name?,pinned?,groceries?}]. Not scheduled, no rotation change;
   Start next week keeps pinned ones and puts their groceries back on the list. */
function extraMeals(plan){return Array.isArray(plan?.extraMealsV1)?plan.extraMealsV1:[]}
function extraMealRecipe(item){return item?.mealId?meals.find(m=>String(m.id)===String(item.mealId)&&!m._scheduledEditorDraft)||null:null}
function extraMealName(item){return extraMealRecipe(item)?.name||item?.name||'Meal'}
function extraMealsSnapshot(){const state=JSON.parse(captureState());state.manualGroceriesUndo=manualGroceryItems();snapshot(JSON.stringify(state))}
function saveExtraMeals(plan,list){if(list.length)plan.extraMealsV1=list;else delete plan.extraMealsV1;if(plan.id===activePlanId)saveActiveMealPlan(false);else try{localStorage.setItem(mealPlansKey,JSON.stringify({plans:mealPlans,activeId:activePlanId}))}catch(e){}persist()}
function extraMealGroceryItems(item,texts){const meal=extraMealRecipe(item);return texts.map(text=>({id:newGroceryId('manual'),text,checked:false,extraMealId:item.id,...(meal?{recipeId:String(meal.id),recipeName:meal.name||''}:{})}))}
/* v761 (O16): the recipe's ingredients that the master grocery list (or the staple rule) switches on, like One-time add's defaults */
function extraDefaultLines(meal){const hidden=hiddenShoppingLines();return (Array.isArray(meal?.ingredients)?meal.ingredients:[]).map(l=>String(l||'').trim()).filter(l=>l&&!syncIngredientHeading(l)&&!(typeof groceryNonIngredientLine==='function'&&groceryNonIngredientLine(l))&&!hidden[pendingShoppingNameKey(meal,l)]).filter(l=>typeof ingredientMasterActive==='function'&&ingredientMasterActive()?ingredientMasterLineOn(l):!(typeof groceryStapleLine==='function'&&groceryStapleLine(l)))}
function extraScale(item){return Number(item?.scale)>0?Number(item.scale):1}
function addExtraMeal(plan){
 const parent={id:'__extra_meal__',name:''},exclude=extraMeals(plan).filter(x=>x.mealId).map(x=>String(x.mealId));
 openAddSideDialog(parent,null,exclude,side=>{
  const current=mealPlans.find(p=>p.id===plan.id);if(!current)return;
  const item={id:'extra-'+(crypto.randomUUID?.()||Date.now()+'-'+Math.random().toString(36).slice(2))};
  if(side.type==='simple')item.name=String(side.name||'').trim();else item.mealId=String(side.mealId);
  if(!item.name&&!item.mealId)return;
  extraMealsSnapshot();saveExtraMeals(current,[...extraMeals(current),item]);/* v762 (S109/S111): a recipe's groceries come from its normal grocery selection, like a week meal */
  renderList({readOnly:true});
 },null,{title:'Add another meal',simpleNote:'for this week',placeholder:'Search recipes or type a meal',empty:'Type a name to add it for this week.',groups:()=>masterOrderedGroups([...cats]).filter(cat=>meals.some(m=>m.cat===cat)),noMix:true,save:'Add meal'});
}
/* v762 (S109/S111): Other meals join the meal grocery list. Recipes use the recipe's own grocery selection (Edit groceries, master-list
   icons) at the item's scale; typed items carry their own ingredient list (like a simple side). One occurrence per item per week. */
function extraMealGrocerySources(plan,selected){
 const out=[];const start=mealPlanWeekStart(plan),end=cookingLocalDate(new Date(start.getFullYear(),start.getMonth(),start.getDate()+6));
 for(const item of extraMeals(plan)){
  const recipe=extraMealRecipe(item),meal=recipe||{id:'extra:'+item.id,name:item.name||'Meal',ingredients:(item.ingredients||[]).filter(x=>x.off!==true).map(x=>x.text),temporaryMeal:true};
  if(recipe&&typeof masterGroceryExcludedMealKeys!=='undefined'&&masterGroceryExcludedMealKeys.has(groceryMealKey(plan,recipe)))continue;
  const occurrence=JSON.stringify(['extra',String(plan.id),item.id,String(meal.id),end]),multiplier=recipe?extraScale(item):1;
  const keys=new Set((recipe?grocerySelectionsForMeal(recipe,selected,groceryWeekKey(plan,end)):meal.ingredients).map(ingredientKey)),tokens=recipe?cookingItemTokens(recipe).ingredients:[],counts=new Map();
  for(const [ingredientIndex,raw]of (Array.isArray(meal.ingredients)?meal.ingredients:[]).entries()){
   const original=String(raw??'').trim(),oldKey=ingredientKey(original);if(!oldKey||!keys.has(oldKey)||syncIngredientHeading(original)||groceryNonIngredientLine(original))continue;
   const normalized=ingredientKey(compactIngredientFractions(original)),index=counts.get(normalized)||0;counts.set(normalized,index+1);
   const line=scaleRecipeIngredient(original,multiplier),quantity=groceryQuantityParts(line);
   out.push({id:JSON.stringify([occurrence,normalized,index]),occurrence,scheduledDate:end,preview:false,extraMeal:true,extraMealId:item.id,legacyOwner:false,legacyIds:[],parentId:null,planId:plan.id,day:'',cat:'',mealId:meal.id,mealName:meal.name,original,ingredientToken:tokens[ingredientIndex]?.token,multiplier,line,quantity,baseKey:quantity?.key||'unmeasured:'+oldKey,checkKeys:[...new Set([oldKey,original.toLowerCase().replace(/\s+/g,' ').trim()])]});
  }
 }
 return out;
}
/* v762: v760-v761 put an Other meal recipe's groceries in Additional items; they now come from the meal list, so those copies go (once) */
function migrateExtraMealGroceries(){try{if(localStorage.getItem('mealRotationExtraGroceriesV2')==='1')return;const items=manualGroceryItems(),next=items.filter(g=>!g.extraMealId);if(next.length!==items.length)saveManualGroceryItems(next);
 let changed=false;for(const plan of mealPlans)if(Array.isArray(plan.extraMealsV1))plan.extraMealsV1=plan.extraMealsV1.map(x=>{if(!('groceries'in x)&&!('groceryLines'in x))return x;changed=true;const n={...x};delete n.groceries;delete n.groceryLines;return n});
 if(changed)saveActiveMealPlan(false);localStorage.setItem('mealRotationExtraGroceriesV2','1')}catch(e){}}
function openExtraMealGroceries(plan,item){
 const meal=extraMealRecipe(item);
 if(meal){openTopIngredientChooser(meal);return}/* S111: the same Edit groceries as a week meal */
 openSimpleSideGroceries({name:item.name,ingredients:JSON.parse(JSON.stringify(item.ingredients||[]))},next=>{extraMealsSnapshot();const live=mealPlans.find(p=>p.id===plan.id);saveExtraMeals(live,extraMeals(live).map(x=>{if(x.id!==item.id)return x;const n={...x};if(next.length)n.ingredients=next;else delete n.ingredients;return n}));renderList({readOnly:true})});/* S113 */
}
function openExtraMealAi(item){
 const meal=extraMealRecipe(item);if(meal){openAiRecipeMenu(meal);return}
 openAiJobDialog('write');setTimeout(()=>{const box=document.querySelector('.ask-ai-dialog[data-ai-job="write"] .ask-ai-input');if(box&&!box.value.trim()){box.value=item.name||'';box.dispatchEvent(new Event('input',{bubbles:true}))}},0);/* S113: a typed item asks for a recipe by its name */
}
function openExtraMealScale(plan,item){
 const meal=extraMealRecipe(item);if(!meal)return;
 const d=recipeBulkDialog('Scale '+(meal.name||'meal'),null,true);d.panel.classList.add('serving-add-dialog');
 const grid=document.createElement('div');grid.className='recipe-scale-grid';const input=document.createElement('input');grid.style.cssText='display:flex;gap:6px;flex-wrap:nowrap;margin:2px 0 0';
 const sync=()=>{for(const b of grid.children)b.setAttribute('aria-pressed',String(Number(b.dataset.multiplier)===Number(input.value)))};
 for(const [value,text]of [[.5,'½×'],[1,'1×'],[1.5,'1½×'],[2,'2×'],[3,'3×']]){const b=document.createElement('button');b.type='button';b.className='recipe-scale-option';b.textContent=text;b.dataset.multiplier=String(value);b.style.cssText='flex:1 1 0;min-width:0;padding:10px 0;font-size:16px';b.onclick=()=>{input.value=String(value);input.setCustomValidity('');sync()};grid.append(b)}
 const custom=document.createElement('label');custom.className='recipe-scale-custom';custom.append(document.createTextNode('Other'));input.type='number';input.inputMode='decimal';input.min='0';input.step='any';input.value=String(extraScale(item));input.setAttribute('aria-label','Other multiplier');input.style.cssText='width:7em;flex:none';input.oninput=()=>{input.setCustomValidity('');sync()};custom.append(input);custom.style.cssText='display:flex;align-items:center;gap:12px;margin:10px 0 0';
 d.panel.append(grid,custom);sync();
 servingDialogFooter(d,'Apply recipe scale',()=>{const value=input.value.trim()?Number(input.value):NaN;if(!validRecipeMultiplier(value)){input.setCustomValidity('Enter a number greater than zero.');input.reportValidity();return}
  d.close();const live=extraMeals(mealPlans.find(p=>p.id===plan.id)).find(x=>x.id===item.id);if(!live)return;extraMealsSnapshot();
  saveExtraMeals(plan,extraMeals(plan).map(x=>{if(x.id!==item.id)return x;const n={...x};if(value===1)delete n.scale;else n.scale=value;return n}));renderList({readOnly:true})});
}
function renameExtraMeal(plan,item,name){const value=String(name||'').trim();if(!value||value===item.name)return;extraMealsSnapshot();saveExtraMeals(plan,extraMeals(plan).map(x=>x.id===item.id?{...x,name:value}:x))}
let extraMealOpen=null,extraMealEditing=null;
function removeExtraMeal(plan,item){
 extraMealsSnapshot();saveManualGroceryItems(manualGroceryItems().filter(g=>!(g.extraMealId===item.id&&!g.checked)));
 saveExtraMeals(plan,extraMeals(plan).filter(x=>x.id!==item.id));renderList({readOnly:true});
 if(typeof showServingUndoToast==='function')showServingUndoToast(extraMealName(item)+' removed');
}
function toggleExtraMealPin(plan,item){extraMealsSnapshot();const list=extraMeals(plan).map(x=>{if(x.id!==item.id)return x;const next={...x};if(next.pinned)delete next.pinned;else next.pinned=true;return next});saveExtraMeals(plan,list);renderList({readOnly:true})}
/* Start next week: unpinned extras clear; pinned ones stay, and their groceries come back with the new week */
function rollExtraMeals(plans){
 let changed=false;
 for(const plan of plans){const list=extraMeals(plan);if(!list.length)continue;const keep=list.filter(x=>x.pinned&&(x.name||extraMealRecipe(x)));if(keep.length)plan.extraMealsV1=keep;else delete plan.extraMealsV1;changed=true}
 if(!changed)return;saveActiveMealPlan(false);persist();
}
/* S108: hold a row, then drag it up or down (same hold-and-drag look as the Meal Groups lists) */
function installExtraMealDragging(card,plan){
 const rows=card.querySelector('.inline-side-rows');if(!rows)return;let g=null,suppress=false;
 const point=e=>e.touches?.[0]||e.changedTouches?.[0]||e;
 const start=e=>{if(e.button>0||g)return;const row=e.target.closest('.extra-meal-row');if(!row||e.target.closest('.extra-meal-pin,.extra-meal-pin-mark,.extra-meal-remove,.side-arrow-toggle,input,.inline-side-body'))return;const p=point(e);g={row,x:p.clientX,y:p.clientY,phase:'wait',timer:setTimeout(()=>{if(!g||g.phase!=='wait')return;g.phase='drag';const r=row.getBoundingClientRect();const ghost=row.cloneNode(true);ghost.classList.add('master-group-drag-ghost','extra-meal-ghost');ghost.style.cssText='position:fixed;left:'+r.left+'px;top:'+r.top+'px;width:'+r.width+'px;z-index:13000;pointer-events:none;background:#eef3ef;border-radius:8px';document.body.append(ghost);g.ghost=ghost;g.dy=g.y-r.top;row.classList.add('master-group-dragging');navigator.vibrate?.(15)},450)}};
 const move=e=>{if(!g)return;const p=point(e);if(g.phase==='wait'){if(Math.abs(p.clientX-g.x)>8||Math.abs(p.clientY-g.y)>8){clearTimeout(g.timer);g=null}return}if(e.cancelable)e.preventDefault();g.ghost.style.top=(p.clientY-g.dy)+'px';
  const others=[...rows.querySelectorAll(':scope>.extra-meal-row')].filter(r=>r!==g.row);let before=null;for(const r of others){const b=r.getBoundingClientRect();if(p.clientY<b.top+b.height/2){before=r;break}}if(before)rows.insertBefore(g.row,before);else rows.append(g.row)};
 const end=()=>{if(!g)return;clearTimeout(g.timer);const drag=g;g=null;if(drag.phase!=='drag')return;drag.ghost.remove();drag.row.classList.remove('master-group-dragging');suppress=true;setTimeout(()=>{suppress=false},400);
  const order=[...rows.querySelectorAll(':scope>.extra-meal-row')].map(r=>r.dataset.extraId),list=extraMeals(plan);if(order.join()===list.map(x=>x.id).join())return;
  extraMealsSnapshot();saveExtraMeals(plan,order.map(id=>list.find(x=>x.id===id)).filter(Boolean));renderList({readOnly:true})};
 rows.addEventListener('touchstart',start,{passive:true});rows.addEventListener('touchmove',move,{passive:false});rows.addEventListener('touchend',end);rows.addEventListener('touchcancel',end);
 rows.addEventListener('mousedown',start);window.addEventListener('mousemove',move);window.addEventListener('mouseup',end,{once:false});
 rows.addEventListener('click',e=>{if(suppress){e.preventDefault();e.stopPropagation()}},true);rows.addEventListener('contextmenu',e=>{if(e.target.closest('.extra-meal-row'))e.preventDefault()});
}
function appendExtraMealsCard(list,plan){
 if(!plan)return;migrateExtraMealGroceries();const items=extraMeals(plan);
 /* v761: built like the Sides box (same rows, chevrons, X and action buttons) */
 const card=document.createElement('section');card.className='extra-meals-card serving-sides-box';card.setAttribute('aria-label','Other meals this week');
 const head=document.createElement('div');head.className='inline-sides-header extra-meals-head';const title=document.createElement('strong');title.textContent='Other meals';
 head.append(title,makeServingIcon('Add another meal','add',()=>addExtraMeal(plan)));card.append(head);
 const rows=document.createElement('div');rows.className='inline-side-rows';card.append(rows);
 for(const item of items){
  const meal=extraMealRecipe(item),open=extraMealOpen===item.id,editing=!meal&&extraMealEditing===item.id;
  const row=document.createElement('section');row.className='inline-side-row extra-meal-row';row.dataset.extraId=item.id;const heading=document.createElement('div');heading.className='inline-side-heading';
  {const toggle=document.createElement('button');toggle.type='button';toggle.className='iconbtn side-arrow-toggle nested-arrow';setIconButton(toggle,'right','Actions for '+extraMealName(item));toggle.dataset.open=String(open);toggle.setAttribute('aria-expanded',String(open));toggle.onclick=()=>{extraMealOpen=open?null:item.id;extraMealEditing=null;if(!open){expandedPlanCards.clear()}/* S119 */keepPlanCardScroll();renderList({readOnly:true});if(!open)setTimeout(()=>document.querySelector('.extra-meal-row[data-extra-id="'+CSS.escape(item.id)+'"]')?.scrollIntoView({block:'nearest',behavior:'smooth'}),260)};heading.append(toggle)}
  let name;
  if(editing){name=document.createElement('input');name.type='text';name.value=item.name||'';name.setAttribute('aria-label','Meal name');name.enterKeyHint='done';let done=false;const finish=save=>{if(done)return;done=true;extraMealEditing=null;keepPlanCardScroll();if(save)renameExtraMeal(plan,item,name.value);renderList({readOnly:true})};name.onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();finish(true)}if(e.key==='Escape'){e.preventDefault();finish(false)}};name.onblur=()=>finish(true);setTimeout(()=>{name.focus({preventScroll:true});name.select();const reveal=()=>name.isConnected&&name.scrollIntoView({block:'center',behavior:'smooth'});reveal();setTimeout(reveal,350);window.visualViewport?.addEventListener('resize',reveal,{once:true})},0)/* S112: stays above the keyboard */}
  else{name=document.createElement('button');name.type='button';name.textContent=extraMealName(item);if(meal){name.setAttribute('aria-label','Open recipe: '+meal.name);name.onclick=()=>openRecipeViewer(meal)}}if(!meal&&!editing){const span=document.createElement('span');span.textContent=name.textContent;name=span}/* v764 (S117): like a simple side, the name is plain text; Edit side renames it */
  name.classList.add('inline-side-name','extra-meal-name');heading.append(name);
  /* v767 (her request 07:41): like a side, the X shows only on an opened row; Pin/Unpin is one of the opened row's actions */
  const on=!!item.pinned,pin=makeServingButton(on?'Unpin':'Pin','rename',()=>toggleExtraMealPin(plan,item));pin.classList.add('extra-meal-pin-action');pin.setAttribute('aria-pressed',String(on));{const svg=pin.querySelector('svg');if(svg)svg.outerHTML=pinSvgMarkup(on,22)}
  const x=document.createElement('button');x.type='button';x.className='iconbtn inline-side-trash extra-meal-remove';setIconButton(x,'cancel','Remove '+extraMealName(item));x.onclick=e=>{e.preventDefault();e.stopPropagation();keepPlanCardScroll();removeExtraMeal(plan,item)};
  if(editing){/* S120: while renaming, the pin turns into a check that saves */const ok=document.createElement('button');ok.type='button';ok.className='iconbtn extra-meal-pin extra-meal-save';setIconButton(ok,'save','Save name');ok.onpointerdown=e=>e.preventDefault();ok.onclick=e=>{e.preventDefault();e.stopPropagation();name.dispatchEvent(new Event('blur'))};heading.append(ok,x)}else if(open)heading.append(x);else if(on){/* v767 (her request 07:44): a pinned meal shows a filled pin at the far right while closed; an unpinned one shows nothing */const mark=document.createElement('button');mark.type='button';mark.className='extra-meal-pin-mark';mark.setAttribute('aria-label','Unpin '+(item.name||'meal'));mark.innerHTML=pinSvgMarkup(true,20);/* v779 (her 10:35): tap the pin to unpin without opening the row */mark.onclick=e=>{e.preventDefault();e.stopPropagation();toggleExtraMealPin(plan,item);showServingUndoToast('Unpinned '+(item.name||'meal'))};heading.append(mark)}row.append(heading);
  if(open&&!meal){const body=document.createElement('div');body.className='inline-side-body';const grid=document.createElement('div');grid.className='serving-icon-row side-action-grid shared-meal-action-grid';grid.append(makeServingButton('Edit side','rename',()=>{extraMealEditing=item.id;extraMealOpen=item.id;renderList({readOnly:true})}),makeServingButton('Groceries','grocery',()=>openExtraMealGroceries(plan,item)),pin);/* v764 (S117): exactly a simple side's actions */body.append(grid);row.append(body)}/* S113 */
  if(open&&meal){const body=document.createElement('div');body.className='inline-side-body';const grid=document.createElement('div');grid.className='serving-icon-row side-action-grid shared-meal-action-grid';
   /* same order as the week card without Change and Skip: labelled Edit, Groceries / Scale, Ask AI / Favorite, Adjust; icons-only Edit, Groceries, Ask AI / Scale, Favorite, Adjust */
   const scale=makeServingButton('Scale','scale',()=>openExtraMealScale(plan,item)),ai=typeof openAiRecipeMenu==='function'&&(typeof aiFeaturesOn!=='function'||aiFeaturesOn())?makeServingButton('Ask AI','sparkle',()=>openAiRecipeMenu(meal)):null;
   const [,adjust]=servingPersonalButtons(meal),labelled=typeof actionLabelsOn!=='function'||actionLabelsOn();
   grid.append(makeServingButton('Edit recipe','rename',()=>openEditor(meal.id,false,captureMealEditorOrigin())),makeServingButton('Groceries','grocery',()=>openExtraMealGroceries(plan,item)),...(labelled?[scale,ai]:[ai,scale]).filter(Boolean));
   grid.append(pin,adjust);/* v767 (her decision 07:42): no Favorite on Other meals (favorites are for rotation scheduling); Pin takes its place */
   if(typeof groupServingSideDetails==='function')body.append(groupServingSideDetails(meal));/* times and Last cooked, like a side */
   if(extraScale(item)!==1){const note=document.createElement('p');note.className='muted extra-meal-scale-note';note.textContent='Scaled '+extraScale(item)+'×';body.append(note)}
   body.append(grid);row.append(body)}
  rows.append(row);
 }
 list.append(card);installExtraMealDragging(card,plan);
}
/* S127 (v773): a day with no meal group can hold a pinned meal (pinnedMealsV1 day::<its group>). Replacing it lasts this week only:
   occasionalSwapsV1 gives the pinned meal back on Start next week (restorePinnedClears), and Change meal offers 'Back to pinned'. */
function occasionalPinnedMeal(plan,day){const prev=String(plan?.occasionalSwapsV1?.[day]??''),ids=Object.entries(plan?.pinnedMealsV1||{}).filter(([k])=>k.startsWith(day+'::')).map(([,v])=>String(v)).sort((a,b)=>Number(b===prev)-Number(a===prev));return ids.map(id=>meals.find(m=>String(m.id)===id&&!m.deletedRecipe)).find(Boolean)||null}
function recordOccasionalPinSwap(plan,day,meal){const prev=plan.occasionalMeals?.[day];if(prev==null||String(prev)===String(meal?.id)||Object.hasOwn(plan.occasionalSwapsV1||{},day))return;if(!Object.entries(plan.pinnedMealsV1||{}).some(([k,v])=>k.startsWith(day+'::')&&String(v)===String(prev)))return;plan.occasionalSwapsV1={...(plan.occasionalSwapsV1||{}),[day]:String(prev)}}
function restorePinnedClears(plan){
 let changed=false;
 for(const [day,id]of Object.entries(plan?.occasionalSwapsV1||{})){const next={...(plan.occasionalMeals||{})};if(id==null)delete next[day];else next[day]=id;plan.occasionalMeals=next;changed=true}if(plan?.occasionalSwapsV1){delete plan.occasionalSwapsV1;changed=true}/* O18 (v770): a day-level meal swapped for one week comes back */
 for(const key of Object.keys(plan?.pinnedSwapsV1||{})){const [day,cat]=key.split('::');const rec=pinnedSwapRecord(plan,day,cat);if(rec&&pinnedSwapMeal(rec)){applyPinnedSwapBack(plan,day,cat,rec);changed=true}else{const next={...plan.pinnedSwapsV1};delete next[key];if(Object.keys(next).length)plan.pinnedSwapsV1=next;else delete plan.pinnedSwapsV1;changed=true}}
 for(const key of Object.keys(plan?.pinnedMealsV1||{})){const [day,cat]=key.split('::');if(!day)continue;const back=clearedPinnedEntry(plan,{day,cat});if(back){const slots=editableWeekSchedule(plan).slots;if(back.restore)slots[temporarySlotKey(day,cat)]=back.restore;else delete slots[temporarySlotKey(day,cat)];changed=true}}
 return changed;
}
function setSlotPin(plan,item,on){
 const id=slotPinMealId(item);if(!plan||!id)return false;snapshot(captureState());
 const next={...(plan.pinnedMealsV1||{})};if(on)next[slotPinKey(item)]=id;else delete next[slotPinKey(item)];
 if(Object.keys(next).length)plan.pinnedMealsV1=next;else delete plan.pinnedMealsV1;saveActiveMealPlan();return true;
}
function pinSvgMarkup(filled,size){return '<svg viewBox="-3 -3 30 30" width="'+size+'" height="'+size+'" fill="'+(filled?'currentColor':'none')+'" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><g transform="rotate(-45 12 12)"><path d="M9 10.76a2 2 0 0 1-1.11 1.79l-1.78.9A2 2 0 0 0 5 15.24V16a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1v-.76a2 2 0 0 0-1.11-1.79l-1.78-.9A2 2 0 0 1 15 10.76V7a1 1 0 0 1 1-1 2 2 0 0 0 0-4H8a2 2 0 0 0 0 4 1 1 0 0 1 1 1z"/><path d="M12 17v5" fill="none"/></g></svg>'}/* v731 (S59): the same pin as the meal cards */
/* v731 (S40): with the action labels hidden, holding an icon names it (reuses the app's toast); the release does not trigger the action */
(function installActionNameTip(){
 const sel='.shared-meal-action-grid>button,.side-action-grid>button,.group-inline-actions>button';let timer=null,start=null,fired=false;
 const cancel=()=>{clearTimeout(timer);timer=null},active=target=>document.body.classList.contains('hide-action-labels')&&target?.closest?.(sel);
 document.addEventListener('pointerdown',e=>{fired=false;cancel();if(e.pointerType==='mouse')return;const btn=active(e.target);if(!btn)return;start={x:e.clientX,y:e.clientY};timer=setTimeout(()=>{timer=null;const name=(btn.querySelector(':scope>span')?.textContent||btn.getAttribute('aria-label')||btn.title||'').trim();if(name){fired=true;aiToast(name)}},450)},true);
 document.addEventListener('pointermove',e=>{if(timer&&start&&Math.hypot(e.clientX-start.x,e.clientY-start.y)>8)cancel()},true);
 for(const type of ['pointerup','pointercancel'])document.addEventListener(type,()=>{cancel();if(fired)setTimeout(()=>document.getElementById('aiToast')?.remove(),900)},true);/* the name goes about 1 s after release */
 document.addEventListener('click',e=>{if(fired){fired=false;e.stopPropagation();e.preventDefault()}},true);
 document.addEventListener('contextmenu',e=>{if(active(e.target))e.preventDefault()},true);
})();

// Auto-move Off menu (2026-11-23): on each Nth "Start next week", one PINNED Off menu meal goes to the front of its
// group's Regulars before the new week is filled. Groups switched on (Edit group) take turns in Meal Groups order.
const AUTO_MOVE_KEY='mealRotationAutoMoveV1',AUTO_MOVE_GROUPS_KEY='mealRotationAutoMoveGroupsV1';
function autoMoveSettings(){try{const v=JSON.parse(localStorage.getItem(AUTO_MOVE_KEY)||'{}');return {on:v.on===true,every:[1,2,4].includes(v.every)?v.every:1,count:Number.isInteger(v.count)&&v.count>=0?v.count:0,turn:typeof v.turn==='string'?v.turn:null}}catch(e){return {on:false,every:1,count:0,turn:null}}}
function saveAutoMoveSettings(next){localStorage.setItem(AUTO_MOVE_KEY,JSON.stringify(next))}
function autoMoveGroups(){try{const v=JSON.parse(localStorage.getItem(AUTO_MOVE_GROUPS_KEY)||'{}');return v&&typeof v==='object'&&!Array.isArray(v)?v:{}}catch(e){return {}}}
function autoMoveGroupOn(category){const id=groupIdentity(category);return !!id&&autoMoveGroups()[id]===true}
function setAutoMoveGroup(category,on){const all=autoMoveGroups(),id=groupIdentity(category,true);if(on)all[id]=true;else delete all[id];if(Object.keys(all).length)localStorage.setItem(AUTO_MOVE_GROUPS_KEY,JSON.stringify(all));else localStorage.removeItem(AUTO_MOVE_GROUPS_KEY)}
function autoMoveUndoState(){return {settings:localStorage.getItem(AUTO_MOVE_KEY),groups:localStorage.getItem(AUTO_MOVE_GROUPS_KEY)}}
function restoreAutoMoveState(state){for(const [key,value] of [[AUTO_MOVE_KEY,state?.settings],[AUTO_MOVE_GROUPS_KEY,state?.groups]]){if(value==null)localStorage.removeItem(key);else localStorage.setItem(key,value)}}
function autoMoveActive(category){return autoMoveSettings().on&&autoMoveGroupOn(category)&&groupUsesRotation(category)&&groupRotationAssignments(category).length>0}
function autoMoveNextUp(category){
 const pinned=meals.filter(m=>m.cat===category&&recipeStatus(m)==='up-next'&&m.upNextStar===true);if(!pinned.length)return null;
 const order=normalizedUpNextOrder();return pinned.sort((a,b)=>upNextRank(a,order)-upNextRank(b,order))[0];
}
// Returns the moved meal, or null. Counts every Start next week while on; no catch-up for skipped weeks.
function runAutoMoveOffMenu(){
 const settings=autoMoveSettings();if(!settings.on)return null;settings.count+=1;
 if(settings.count%settings.every!==0){saveAutoMoveSettings(settings);return null}
 const groups=masterOrderedGroups(masterDisplayOrder()).filter(autoMoveActive);if(!groups.length){saveAutoMoveSettings(settings);return null}
 let start=groups.findIndex(cat=>groupIdentity(cat)===settings.turn);if(start<0)start=0;
 for(let i=0;i<groups.length;i++){
  const category=groups[(start+i)%groups.length],meal=autoMoveNextUp(category);if(!meal)continue;
  setRecipeStatus(meal,'rotation');assignSharedRecipeFields(meal,{tryingV1:{reason:'promoted',date:cookingLocalDate(new Date())}});writeRegularsQueue(category,[meal,...regularsQueue(category).filter(m=>m!==meal)]);
  settings.turn=groupIdentity(groups[(start+i+1)%groups.length]);saveAutoMoveSettings(settings);persist();return meal;
 }
 saveAutoMoveSettings(settings);return null;
}
function nextUpChip(){const chip=document.createElement('span');chip.className='off-menu-next-up';chip.textContent='Next up';chip.title='Goes into rotation at the next automatic turn';return chip}
function populateAutoMoveSetting(parent){
 const wrap=document.createElement('div');wrap.className='auto-move-setting';
 const label=document.createElement('label');label.className='settings-display-option';const check=document.createElement('input');check.type='checkbox';check.setAttribute('role','switch');check.className='preference-switch';
 const settings=autoMoveSettings();check.checked=settings.on;label.append(check,document.createTextNode('Automatically move paused meals into rotation'));
 const set=document.createElement('fieldset');set.className='collapsed-card-options auto-move-options';set.setAttribute('aria-label','How often');set.hidden=!settings.on;
 for(const [value,text] of [[1,'Every week'],[2,'Every 2 weeks'],[4,'Every 4 weeks']]){const row=document.createElement('label');row.className='settings-display-option';const radio=document.createElement('input');radio.type='radio';radio.name='autoMoveEvery';radio.checked=settings.every===value;radio.onchange=()=>{const next=autoMoveSettings();next.every=value;next.count=0;saveAutoMoveSettings(next)};row.append(radio,document.createTextNode(text));set.append(row)}
 const hint=document.createElement('p');hint.className='muted auto-move-hint';hint.textContent='Moves one pinned meal at a time. Must also be turned on in a group\'s Edit menu.';hint.hidden=!settings.on;
 check.onchange=()=>{const next=autoMoveSettings();next.on=check.checked;next.count=0;saveAutoMoveSettings(next);set.hidden=hint.hidden=!check.checked;renderList()};
 wrap.append(label,set,hint);parent.append(wrap);decoratePreferenceSwitches(wrap);
}
function pinIconNode(label){const span=document.createElement('span');span.className='plan-pin-mark';span.setAttribute('role','img');span.setAttribute('aria-label',label);span.innerHTML=pinSvgMarkup(true,16);span.style.cssText='display:inline-flex;align-items:center;margin-left:4px;color:#5c6670;vertical-align:middle';return span}
function clearedSlotMeal(plan,item){const slot=weekSchedule(plan).slots?.[temporarySlotKey(item.day,item.cat)];if(!slot||slot.kind!=='empty')return null;return underlyingSlotMeal(plan,item.day,item.cat)?.meal||null}
function openRotateOptions(allTabs=false,auto=false){
 // Reuse the existing active-plan scope; hidden plans are never included implicitly.
 if(allTabs)saveActiveMealPlan();const plans=advanceScopePlans(allTabs);if(!plans.length)return;
 const shown=plans.flatMap(plan=>{const all=displayedRotationSelectionEntries(plan.id===activePlanId?{...plan,weekdayCategories,weekdayMealOverrides}:plan),rows=all.filter(item=>!(item.emptyWeek&&!item.emptyAssigned&&all.some(other=>other!==item&&!other.emptyWeek&&!other.linkedTo&&other.day===item.day&&other.cat===item.cat))).filter(item=>!item.emptyAssigned&&rotationSelectable(item,plan)&&!(item.emptyWeek&&item.cat!=='@day'&&!(plan.id===activePlanId?getDayCategories(item.day):[].concat(plan.weekdayCategories?.[item.day]||[])).includes(item.cat))),out=[];for(const day of orderedDays()){const own=rows.filter(item=>item.day===day);if(own.length)out.push(...own);else out.push({day,cat:'@day',dayPlaceholder:true,occasionalItem:all.find(x=>x.day===day&&!x.emptyWeek&&!x.linkedTo&&x.meal&&!String(x.meal.id).startsWith('empty:'))||null,occasionalName:all.find(x=>x.day===day&&!x.emptyWeek&&!x.linkedTo&&x.meal&&!String(x.meal.id).startsWith('empty:'))?.meal.name||'',emptyWeek:true,scheduleOnly:true,meal:{id:'empty:'+plan.id+':'+day,name:'—',cat:'@day',ingredients:[]}})}return out.map(item=>({...item,planId:plan.id,planName:plan.name}))});
 const d=recipeBulkDialog('Start next week');d.overlay.classList.add('start-next-week-dialog');
 const header=document.createElement('div');header.className='start-week-header';header.append(d.panel.firstElementChild);
 const close=document.createElement('button');close.type='button';setIconButton(close,'cancel','Close Start next week');close.onclick=d.close;header.append(close);d.panel.append(header);
 const helper=document.createElement('p');helper.textContent="Select the meals you cooked this week. Unselected meals will be reused in next week's meal plan.";d.panel.append(helper);dismissibleTip(d.panel,helper,'start-next-week-intro');/* v730 (S57): closable instruction box */
 const list=document.createElement('div');list.className='start-week-checklist';const boxes=[];let previousPlan=null;
 for(const item of shown){
  if(showMealPlanTabs&&item.planId!==previousPlan){const heading=document.createElement('h4');heading.textContent=item.planName;list.append(heading);previousPlan=item.planId}
  const label=document.createElement('label'),check=document.createElement('input');check.type='checkbox';check.checked=true;
  label.className='start-week-choice';label.style.background=colorForDay(item.day);const recipe=document.createElement('span');recipe.textContent=item.dayPlaceholder?(item.occasionalName||'—'):item.emptyWeek||String(item.meal.id).startsWith('empty:')?'Empty meal':item.meal.name;const weekday=document.createElement('span');weekday.className='start-week-choice-day';weekday.textContent=item.day.slice(0,3).toUpperCase();const rowPlan=mealPlans.find(p=>p.id===item.planId);const pinItem=item.dayPlaceholder&&item.occasionalItem?item.occasionalItem:item,canPin=(!item.dayPlaceholder||!!item.occasionalItem)&&!!slotPinMealId(pinItem)&&!!rowPlan;/* v731 (S58): a pinned one-off stays on the menu */const pin=document.createElement('button');pin.type='button';pin.className='start-week-pin';const paintPin=()=>{const on=canPin&&slotPinned(rowPlan,pinItem);pin.setAttribute('aria-pressed',String(on));pin.setAttribute('aria-label',(on?'Unpin ':'Pin ')+(pinItem.meal.name||'meal')+' on '+item.day);pin.title=on?'Pinned: stays on next week\u2019s menu':'Pin this meal to keep it next week';pin.style.opacity=on?'1':'.45';label.style.opacity=on?'.6':'1';pin.innerHTML=pinSvgMarkup(on,22);check.disabled=on;if(on)check.checked=false};pin.innerHTML=pinSvgMarkup(false,22);pin.style.cssText='border:0;background:transparent;color:#2b3340;min-width:30px;min-height:30px;padding:0;display:inline-flex;align-items:center;justify-content:center;cursor:pointer;touch-action:manipulation';pin.onclick=event=>{event.preventDefault();event.stopPropagation();const turningOff=slotPinned(rowPlan,pinItem);setSlotPin(rowPlan,pinItem,!turningOff);paintPin();if(turningOff&&!item.dayPlaceholder)check.checked=true;renderList({readOnly:true})};if(canPin)label.classList.add('has-pin');label.append(check,recipe,...(canPin?[pin]:[]),weekday);list.append(label);if(canPin)paintPin();
  {const hidden=!canPin&&rowPlan&&item.emptyWeek&&!clearedPinnedEntry(rowPlan,item)&&clearedSlotMeal(rowPlan,item);if(hidden){recipe.textContent='Cleared this week';item.carryMealId=String(hidden.id)}}
  {const back=!canPin&&rowPlan&&clearedPinnedEntry(rowPlan,item);if(back){recipe.textContent='Cleared this week';recipe.after(pinIconNode('Pinned: back next week'));label.classList.add('has-pin');label.style.opacity='.6';check.checked=false;check.disabled=true}}
  {/* v647: a pinned day swapped this week keeps its slot; the pinned meal comes back next week */const swap=rowPlan&&!item.linkedTo&&!item.emptyWeek&&item.cat&&item.cat!=='@day'&&pinnedSwapRecord(rowPlan,item.day,item.cat),pm=swap&&pinnedSwapMeal(swap);if(pm){const note=document.createElement('small');note.className='start-week-pin-back';note.textContent='Pinned '+pm.name+' is back next week';note.style.cssText='display:block;font-size:12.5px;color:#5c6670';recipe.append(note);label.classList.add('has-pin');check.checked=false;check.disabled=true}}if(item.dayPlaceholder){check.checked=false;check.disabled=true}else boxes.push({item,check});
 }
 if(!shown.length){const empty=document.createElement('p');empty.textContent='No scheduled meals are ready to replace.';list.append(empty)}
 const label=document.createElement('label'),cooked=document.createElement('input');cooked.type='checkbox';cooked.setAttribute('role','switch');cooked.className='preference-switch';cooked.checked=(localStorage.getItem(ROTATE_MARK_COOKED_KEY)??localStorage.getItem('mealRotationMarkRotatedAsCookedV1'))==='true';label.append(cooked,document.createTextNode('Mark replaced meals as cooked'));
 const apply=document.createElement('button');apply.type='button';apply.className='smallbtn';apply.textContent='Start next week →';apply.disabled=!boxes.length;let busy=false;
 apply.onclick=async()=>{
  if(busy)return;busy=true;apply.disabled=true;
  // Issue #130: re-check the due window at apply time so weeks never stack (e.g. a dialog left open past a roll).
  if(advanceScopePlans(allTabs).some(plan=>!startNextWeekAllowed(plan))){d.close();renderList({readOnly:true});return}
  // v487 (her rule 2026-11-30): on a cleared day, ticked = its meal comes back next week; unticked = next week stays cleared.
  const carryRow=x=>!!x.item.carryMealId,selectedBox=x=>x.check.checked&&!carryRow(x),keptBox=x=>carryRow(x)?x.check.checked:!x.check.checked,clearAgain=boxes.filter(x=>carryRow(x)&&!x.check.checked);
  const key=item=>(allTabs?item.planId+'||':'')+weekdaySlotKey(item.day,item.cat),slots=new Set(boxes.filter(selectedBox).map(x=>key(x.item))),retained=new Set(boxes.filter(keptBox).map(x=>key(x.item)));
  // Unchecked meals carry forward; the explicit plan-week operation still advances.
  const plans=advanceScopePlans(allTabs),conflicts=pendingCarryConflicts(plans,retained,allTabs);
  for(const plan of plans){const problem=sequenceProblem(plan);if(problem){await showAppMessage(problem+' Open the weekday assignment to replace it.');busy=false;apply.disabled=false;return}}
  for(const {plan,choice}of conflicts)if(!await confirmPreferredSideReplacement(choice.day+' next week',meals.find(m=>String(m.id)===choice.mealId)?.name||'Your selected meal',plan.name)){busy=false;apply.disabled=false;return}
  const before=JSON.parse(captureState());before.manualGroceriesUndo=manualGroceryItems();const previous=history.at(-1),cookingBefore=JSON.parse(JSON.stringify({sessions:cookingSessions.occurrences,scales:occurrenceScales.occurrences}));
  for(const {choice,outgoing}of conflicts){choice.mealId=String(outgoing.meal.id);choice.provenance='manual';choice.empty=false}
  // A cleared day left unchecked is un-cleared first (like Resume meal), so its meal is an ordinary carried meal.
  for(const box of boxes)if(box.item.carryMealId){const plan=mealPlans.find(p=>p.id===box.item.planId)||mealPlans.find(p=>p.id===activePlanId),key=temporarySlotKey(box.item.day,box.item.cat),slot=weekSchedule(plan).slots[key];if(slot?.kind==='empty'){restoreEmptySlotCalendar(plan,slot);delete plan.weekSchedule.slots[key];if(plan.id===activePlanId)saveActiveMealPlan(false)}}
  // F7/F8 (2026-11-30): an unchecked day keeps its meal even when next week already holds an automatic pick for it;
  // a cleared (uncooked) day carries the meal it hid.
  for(const plan of plans)for(const choice of Object.values(plan.pendingNextWeekV1?.choices||{})){if(choice.provenance!=='automatic')continue;const box=boxes.find(x=>keptBox(x)&&(!allTabs||x.item.planId===plan.id)&&x.item.day===choice.day&&(x.item.cat===sequenceGroup(choice.groupId)));if(!box)continue;const id=box.item.carryMealId||(box.item.emptyWeek?null:String(box.item.meal.id));if(id){choice.mealId=id;choice.provenance='manual';choice.empty=false}}
  before.autoMoveUndo=autoMoveUndoState();const autoMoved=runAutoMoveOffMenu();const autoChanged=JSON.stringify(autoMoveUndoState())!==JSON.stringify(before.autoMoveUndo);
  localStorage.setItem(ROTATE_MARK_COOKED_KEY,String(cooked.checked));d.close();
  for(const plan of plans)if(restorePinnedClears(plan)&&plan.id===activePlanId)saveActiveMealPlan(); // v442: pinned meals cleared this week come back
  advanceMealPlanWeek(boxes.every(selectedBox)?null:slots,allTabs,cooked.checked,retained,before);
  // Unticked cleared days start the new week cleared again (same Undo step: Undo restores the saved before-state).
  for(const box of clearAgain){const plan=mealPlans.find(p=>p.id===box.item.planId)||mealPlans.find(p=>p.id===activePlanId);try{editableWeekSchedule(plan).slots[temporarySlotKey(box.item.day,box.item.cat)]=emptyWeekSlotRecord(plan,box.item.day,box.item.cat);if(plan.id===activePlanId)saveActiveMealPlan(false)}catch(e){}}
  if(clearAgain.length){persist();renderList({readOnly:true})}
  if(history.at(-1)!==previous){
   saveManualGroceryItems(before.manualGroceriesUndo.filter(item=>!item.checked));refreshRepeatingRegularItems();rollExtraMeals(plans);/* O4 */setTimeout(()=>applyPlannedMeals(),0);
   const undo=JSON.parse(history.at(-1)),keys=new Set();
   for(const [old,current]of [[cookingBefore.sessions,cookingSessions.occurrences],[cookingBefore.scales,occurrenceScales.occurrences]])for(const key of new Set([...Object.keys(old),...Object.keys(current)]))if(JSON.stringify(old[key])!==JSON.stringify(current[key]))keys.add(key);
   undo.startWeekUndo=true;undo.skippedCookingState={keys:[...keys],...cookingBefore};history[history.length-1]=JSON.stringify(undo);
  }
  else if(autoChanged)snapshot(JSON.stringify(before));
  if(autoMoved){const name=autoMoved.name||'Meal';setTimeout(()=>showServingUndoToast(name+' moved to rotation'),0)}
 };
 if(auto){const row=document.createElement('div');row.className='start-week-actions';const later=document.createElement('button');later.type='button';later.className='smallbtn';later.textContent='Not yet';later.onclick=d.close;row.append(apply,later);d.panel.append(list,label,row)}else d.panel.append(list,label,apply);decoratePreferenceSwitches(d.panel);close.focus({preventScroll:true});
}
// New-week prompt (2026-11-23): once per week, on the Meals page, when the calendar has reached a new week and
// the plan has not been advanced yet. Not yet / X just close; the 'Start next week' link then shows a dot until it is done.
const START_WEEK_PROMPT_KEY='mealRotationStartWeekPromptedV1';
function startNextWeekDue(plan=mealPlans.find(p=>p.id===activePlanId)){return !!plan&&cookingLocalDate(cookingPlanningWeekStart())>cookingLocalDate(mealPlanWeekStart(plan))}
// Due window (issue #130): Start next week is allowed from 2 days before the plan's displayed week ends, and any
// time after (catching up). A roll moves the plan to the real upcoming week, which closes the window until then.
const START_WEEK_WINDOW_DAYS=2;
function startNextWeekAllowed(plan=mealPlans.find(p=>p.id===activePlanId),now=new Date()){if(!plan)return false;const open=new Date(mealPlanWeekStart(plan));open.setDate(open.getDate()+7-START_WEEK_WINDOW_DAYS);return cookingLocalDate(now)>=cookingLocalDate(open)}
// With meal tabs on, one press rolls every tab whose window is open; single-tab mode keeps the active plan only.
function startWeekRollsAllTabs(){return showMealPlanTabs&&mealPlans.length>1}
function startWeekPlanIds(){return (startWeekRollsAllTabs()?mealPlans:mealPlans.filter(p=>p.id===activePlanId)).filter(p=>startNextWeekAllowed(p)).map(p=>p.id)}
function openStartNextWeek(auto=false){const ids=startWeekPlanIds();if(!ids.length){renderList({readOnly:true});return}openRotateOptions(startWeekRollsAllTabs()?ids:false,auto)}
function maybePromptStartNextWeek(){
 if(!showTop||editId!==null||recipeViewer||groceryTabActive||document.hidden||document.querySelector('[role="dialog"],.modal-overlay,.recipe-timer-dialog'))return;
 const plan=mealPlans.find(p=>p.id===activePlanId);if(!startNextWeekDue(plan))return;
 const week=plan.id+'|'+cookingLocalDate(cookingPlanningWeekStart());let saved={};try{saved=JSON.parse(localStorage.getItem(START_WEEK_PROMPT_KEY)||'{}')||{}}catch(e){}
 if(saved.week===week)return;try{localStorage.setItem(START_WEEK_PROMPT_KEY,JSON.stringify({week}))}catch(e){return}
 openStartNextWeek(true);
}
function displayedRotationSelectionEntries(plan){
 const days=orderedDays();return rotationSelectionEntries(plan).sort((a,b)=>days.indexOf(a.day)-days.indexOf(b.day));
}
function openMoveMealChooser(allTabs=false,markCooked=false){
 const shown=(allTabs?(saveActiveMealPlan(),mealPlans.flatMap(plan=>displayedRotationSelectionEntries(plan).map(x=>({...x,planId:plan.id,planName:plan.name})))):displayedRotationSelectionEntries({...mealPlans.find(p=>p.id===activePlanId),weekdayCategories,weekdayMealOverrides})).filter(item=>rotationSelectable(item,mealPlans.find(plan=>plan.id===(item.planId??activePlanId))));
 if(!shown.length)return;const overlay=document.createElement('div');overlay.style.cssText='position:fixed;inset:0;background:#0008;z-index:10002;display:flex;align-items:center;justify-content:center;padding:16px';const box=document.createElement('div');box.style.cssText='background:white;color:#222;border-radius:14px;padding:18px 18px 12px;max-width:520px;width:100%;max-height:82vh;overflow:hidden;display:grid;grid-template-columns:minmax(0,1fr) auto;grid-template-rows:auto minmax(0,1fr) auto;gap:10px 8px;box-shadow:0 8px 30px #0004';const title=document.createElement('h3');title.textContent='Select meals to rotate out';title.style.cssText='margin:0;min-width:0;align-self:center;overflow-wrap:break-word;grid-column:1;grid-row:1';const hint=document.createElement('p');hint.textContent='Select the meals you want to advance. Unselected meals will stay where they are.';hint.style.cssText='font-size:14px;color:#666;margin:0 0 10px';const list=document.createElement('div');list.style.cssText='overflow-y:auto;min-height:0;grid-column:1/-1;grid-row:2';const boxes=[];shown.forEach(({day,cat,meal,planId,planName})=>{const label=document.createElement('label');label.style.cssText='display:flex;align-items:center;gap:10px;padding:10px 2px;border-bottom:1px solid #eee;font-size:16px';const cb=document.createElement('input');cb.type='checkbox';cb.checked=true;cb.setAttribute('aria-label',(allTabs?planName+' · ':'')+day+' · '+cat+' — '+(meal.name==='—'||meal.id.toString().startsWith('empty:')?'—':meal.name));cb.style.cssText='width:20px;height:20px;flex:0 0 20px';boxes.push({day,cat,planId,cb});const text=document.createElement('span');text.style.cssText='display:flex;flex-direction:column;gap:4px;min-width:0';const weekday=document.createElement('span');weekday.className='section';weekday.style.cssText='margin:0;font-size:12px;letter-spacing:.09em;color:#777';weekday.textContent=day.slice(0,3).toUpperCase();const recipeName=document.createElement('span');recipeName.textContent=meal.id.toString().startsWith('empty:')?'—':meal.name;text.append(weekday,recipeName);const tint=colorForDay(day);label.style.background=tint;label.style.borderRadius='8px';label.style.padding='10px 8px';label.style.marginBottom='5px';label.append(cb,text);list.append(label)});const selectRow=document.createElement('div');selectRow.style.cssText='display:flex;align-items:center;gap:4px;grid-column:2;grid-row:1;align-self:start';const selectAll=document.createElement('button');selectAll.type='button';selectAll.innerHTML='<svg viewBox="0 0 24 24" width="25" height="25" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="18" height="18" rx="2"/><path d="m7 12 3 3 7-7"/></svg>';selectAll.title='Select all';selectAll.setAttribute('aria-label','Select all');selectAll.style.cssText='border:0;background:transparent;color:#555;padding:5px;min-width:44px;min-height:44px;display:flex;align-items:center;justify-content:center';selectAll.onclick=()=>boxes.forEach(x=>x.cb.checked=true);const selectNone=document.createElement('button');selectNone.type='button';selectNone.innerHTML='<svg viewBox="0 0 24 24" width="25" height="25" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="18" height="18" rx="2"/><path d="M8 12h8"/></svg>';selectNone.title='Deselect all';selectNone.setAttribute('aria-label','Deselect all');selectNone.style.cssText='border:0;background:transparent;color:#555;padding:5px;min-width:44px;min-height:44px;display:flex;align-items:center;justify-content:center';selectNone.onclick=()=>boxes.forEach(x=>x.cb.checked=false);bindSelectAllState(selectAll,selectNone,()=>boxes.map(x=>x.cb));selectRow.append(selectAll,selectNone);const actions=document.createElement('div');actions.style.cssText='display:flex;justify-content:space-between;align-items:center;gap:14px;grid-column:1/-1;grid-row:3';const apply=document.createElement('button');apply.type='button';apply.textContent='Move selected';apply.style.cssText='flex:1;padding:10px;border:1px solid #ccc;border-radius:8px;background:#ecf7f2;color:#222';apply.onclick=()=>{const slots=new Set(boxes.filter(x=>x.cb.checked).map(x=>(allTabs?x.planId+'||':'')+weekdaySlotKey(x.day,x.cat)));overlay.remove();if(slots.size)moveDisplayedMealsToBottom(slots,allTabs,markCooked,new Set(boxes.filter(x=>!x.cb.checked).map(x=>(allTabs?x.planId+'||':'')+weekdaySlotKey(x.day,x.cat))))};const cancel=document.createElement('button');cancel.type='button';cancel.textContent='Cancel';cancel.style.cssText='flex:1;padding:10px;border:1px solid #ccc;border-radius:8px;background:white;color:#222';cancel.onclick=()=>overlay.remove();setIconButton(apply,'save','Move selected');setIconButton(cancel,'cancel','Cancel');apply.style.minWidth=cancel.style.minWidth='44px';apply.style.minHeight=cancel.style.minHeight='44px';actions.append(apply,cancel);box.append(title,selectRow,list,actions);overlay.append(box);overlay.addEventListener('click',e=>{if(e.target===overlay)overlay.remove()});document.body.append(overlay)}
// Swipe right opens a choice rather than deleting the meal immediately.
function openMealSwipeMenu(meal){
 if(!meals.some(item=>item.id===meal.id))return;
 const shade=document.createElement('div');shade.id='mealSwipeMenu';
 shade.style.cssText='position:fixed;inset:0;z-index:15000;background:#0008;display:flex;align-items:center;justify-content:center;padding:16px';
 const panel=document.createElement('div');panel.setAttribute('role','dialog');panel.setAttribute('aria-modal','true');
 panel.setAttribute('aria-labelledby','mealSwipeMenuHeading');
 panel.style.cssText='background:#fff;color:#242424;border-radius:16px;padding:22px;width:100%;max-width:460px;box-shadow:0 12px 36px #0003';
 const top=document.createElement('div');top.style.cssText='display:flex;align-items:start;justify-content:space-between;gap:12px;margin-bottom:20px';
 const heading=document.createElement('strong');heading.id='mealSwipeMenuHeading';heading.textContent=meal.name||'Untitled meal';heading.style.cssText='font-size:19px;line-height:1.3';
 const dismiss=document.createElement('button');dismiss.type='button';setIconButton(dismiss,'cancel','Cancel');
 dismiss.onclick=()=>shade.remove();top.append(heading,dismiss);panel.append(top);
 const buttons=document.createElement('div');buttons.style.cssText='display:flex;flex-direction:column;gap:12px';
 function option(label,action){const b=document.createElement('button');b.type='button';b.className='smallbtn';b.textContent=label;b.style.cssText='width:100%;min-height:48px;padding:10px 14px;text-align:center;font-size:16px';b.onclick=()=>{shade.remove();action()};buttons.append(b);return b}
 const shared=sharedRecipeMembers(meal).length>1,hint=document.createElement('p');hint.textContent=shared?'Removing this recipe from this group keeps it in its other groups. The group itself is not deleted.':'Deleting this recipe removes it from the recipe collection and its scheduled slots.';hint.style.cssText='font-size:14px;color:#666';panel.append(hint);
 option(shared?'Remove from this group':'Delete recipe',()=>{
  if(!meals.some(item=>item.id===meal.id))return;
  try{applyRecipeBulk([String(meal.id)],{delete:true});if(editId===meal.id)editId=null}
  catch(error){showAppMessage('Recipe could not be deleted: '+error.message)}
 });
 if(meal.cat)option('Recipe status',()=>{
  const current=meals.find(item=>item.id===meal.id);if(!current)return;
  chooseBulkValue('Recipe status',recipeStatus(current),recipeStatusChoices,async status=>{if(status==='rotation'&&!await confirmRegularsMove([current]))return;applyRecipeBulk([String(current.id)],{status})});
 });
 panel.append(buttons);shade.append(panel);shade.onclick=e=>{if(e.target===shade)shade.remove()};
 shade.addEventListener('keydown',e=>{if(e.key==='Escape'){e.preventDefault();shade.remove()}});
 document.body.append(shade);
}
function bindMealSwipe(row,m){let startX=0,startY=0,tracking=false,swipedAt=0,touchStart=null;function finish(dx,dy,e){if(row.classList.contains('meal-card-edit-mode'))return false;if(Math.abs(dx)<55||Math.abs(dx)<Math.abs(dy)*1.2)return false;swipedAt=Date.now();if(e&&e.cancelable)e.preventDefault();if(e)e.stopPropagation();if(dx<0){openEditor(m.id)}else{openMealSwipeMenu(m)}return true}row.addEventListener('touchstart',e=>{touchStart=null;if(row.classList.contains('meal-card-edit-mode'))return;if(recipeBulkMode||e.target.closest('.move,.check,.recipe-section-move,.needs-tweaking-icon,.recipe-list-timer,.recipe-personal-icon,.week-reorder-handle'))return;const t=e.touches[0];if(t)touchStart={x:t.clientX,y:t.clientY}},{passive:true});row.addEventListener('touchend',e=>{if(!touchStart)return;const t=e.changedTouches[0],start=touchStart;touchStart=null;if(t)finish(t.clientX-start.x,t.clientY-start.y,e)},{passive:false});row.addEventListener('touchcancel',()=>{touchStart=null});row.addEventListener('pointerdown',e=>{if(row.classList.contains('meal-card-edit-mode'))return;if(e.pointerType!=='mouse')return;if(recipeBulkMode||e.button!==0||e.target.closest('.move,.check,.recipe-section-move,.needs-tweaking-icon,.recipe-list-timer,.recipe-personal-icon,.week-reorder-handle'))return;startX=e.clientX;startY=e.clientY;tracking=true});row.addEventListener('pointerup',e=>{if(!tracking)return;tracking=false;finish(e.clientX-startX,e.clientY-startY,e)},{passive:false});row.addEventListener('pointercancel',()=>{tracking=false});row.addEventListener('click',e=>{if(row.classList.contains('meal-card-edit-mode'))return;if(Date.now()-swipedAt<700){e.preventDefault();e.stopPropagation();swipedAt=0}},true)}
// My Meal Plan uses the single Settings button in the main toolbar.
// Keep these callers as no-ops so other view toolbars remain unchanged.
function appendMealPlanSettingsGear(topControls){}
function appendMealPlanSettingsPanel(list){}
function placeViewToolbar(controls){
 const tabBar=document.querySelector('#list .meal-plan-tabs');
 const categoryRow=document.getElementById('categoryButtons');
 if(tabBar){const tabMenu=document.querySelector('#list .meal-plan-menu');if(tabMenu){tabBar.after(tabMenu);tabMenu.after(controls)}else tabBar.after(controls);if(categoryRow)controls.after(categoryRow)}
 else document.querySelector('#list')?.prepend(controls);
}
// Groceries More menu (2026-11-24): Select all / Deselect all and Expand all / Collapse all live here; Filter, the eye and + stay on the toolbar.
let groceryMenuState=null;
function openGroceryMoreMenu(expandAll,expandState){
 const dialog=compactMealDialog('Groceries','Grocery options',{sheet:true});dialog.box.classList.add('meal-options-compact');dialog.box.querySelector('h3,strong')?.classList.add('meal-options-recipe-title');dialog.box.querySelector('button')?.setAttribute('aria-label','Close grocery options');
 const row=(icon,label,action,off=false)=>{const button=document.createElement('button');button.type='button';button.className='smallbtn meal-full-action meal-option-row more-option-row';button.innerHTML='<svg viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'+icon+'</svg><span class="more-option-text"><span class="more-option-label"></span></span>';button.querySelector('.more-option-label').textContent=label;if(off){button.disabled=true;button.setAttribute('aria-disabled','true');button.classList.add('select-all-muted')}else button.onclick=()=>dialog.run(action);dialog.box.append(button)};
 const state=groceryMenuState||{tickAll:()=>{},selectOff:true,deselectOff:true};
 row('<rect x="3" y="3" width="18" height="18" rx="3"/><path d="m7 12 3 3 7-7"/>','Select all',()=>state.tickAll(true),state.selectOff);
 row('<rect x="3" y="3" width="18" height="18" rx="3"/><path d="M7 12h10"/>','Deselect all',()=>state.tickAll(false),state.deselectOff);
 const open=expandState?expandState():{allOpen:false,allClosed:false};
 row(appIconSvg['chevrons-down'],'Expand all',()=>expandAll(true),open.allOpen);
 row(appIconSvg['chevrons-up'],'Collapse all',()=>expandAll(false),open.allClosed);
 row('<path d="M9 6h11M9 12h11M9 18h11"/><path d="m3.5 6 1 1 2-2M3.5 12l1 1 2-2M3.5 18l1 1 2-2"/>','Master grocery list',()=>openIngredientMaster());/* v668 */
 centerMoreRows(dialog.box);
}
function renderGroceryViewToolbar(list){
 const bar=document.createElement('div');bar.className='top-controls';
 function add(label,svg,handler){const b=document.createElement('button');b.type='button';b.className='iconbtn top-action-icon';b.title=label;b.setAttribute('aria-label',label);b.innerHTML=svg;b.onclick=handler;bar.append(b);return b}
 const keyset=()=>new Set(getMasterGroceryItems().keys());
 const tickAll=checked=>withGroceryCheckSchedules(()=>{const before=JSON.parse(captureState());before.manualGroceriesUndo=manualGroceryItems();snapshot(JSON.stringify(before));setGroceryItemsChecked(getMasterGroceryItems(),checked);setAllManualGroceries(checked);localStorage.setItem('mealRotationCheckedIngredientsV1',JSON.stringify([...checkedIngredients]));renderList({readOnly:true})});
 const groceryEntries=[...getMasterGroceryItems()],manualItems=manualGroceryItems(),allTicked=groceryEntries.every(([k,i])=>groceryItemChecked(k,i))&&manualItems.every(g=>g.checked),noneTicked=!groceryEntries.some(([k,i])=>groceryItemChecked(k,i))&&!manualItems.some(g=>g.checked),emptyList=!groceryEntries.length&&!manualItems.length;
 groceryMenuState={tickAll,selectOff:emptyList||allTicked,deselectOff:emptyList||noneTicked};
 const hide=localStorage.getItem('mealRotationHideCheckedGroceriesV1')==='true';
 add(hide?'Show checked groceries':'Hide checked groceries',hide?'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12Z"/><circle cx="12" cy="12" r="3"/><path d="M3 3l18 18"/></svg>':'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12Z"/><circle cx="12" cy="12" r="3"/></svg>',()=>{localStorage.setItem('mealRotationHideCheckedGroceriesV1',String(!hide));renderList()});
 appendMealPlanSettingsGear(bar);
 list.append(bar);placeViewToolbar(bar);
 appendMealPlanSettingsPanel(list);
}
function moveMasterCategoryMeal(m,direction,singleStep){
 const group=meals.filter(x=>x.cat===m.cat&&x.rotation);
 const pos=group.findIndex(x=>x.id===m.id);if(pos<0)return;
 if(singleStep){
  const idx=pos+direction;if(idx<0||idx>=group.length)return;
  snapshot();const other=group[idx];const a=meals.indexOf(m),b=meals.indexOf(other);
  if(a<0||b<0)return;[meals[a],meals[b]]=[meals[b],meals[a]];
  clearOverridesForCat(m.cat);persist();renderList();return;
 }
  snapshot();
  function shift(target){const from=meals.indexOf(target);if(from<0)return;meals.splice(from,1);
   if(direction<0){const first=meals.findIndex(x=>x.cat===target.cat&&x.rotation);if(first<0)meals.push(target);else meals.splice(first,0,target)}
   else{let last=-1;meals.forEach((x,i)=>{if(x.cat===target.cat&&x.rotation)last=i});meals.splice(last+1,0,target)}
   clearOverridesForCat(target.cat);
  }
  shift(m);persist();renderList();
}
function bindMasterCategoryMove(button,m,direction,onMove=singleStep=>moveMasterCategoryMeal(m,direction,singleStep)){
 let timer=null,held=false;
 button.addEventListener('pointerdown',e=>{if(e.pointerType==='mouse'&&e.button!==0)return;held=false;clearTimeout(timer);timer=setTimeout(()=>{held=true},500)});
 button.addEventListener('pointerup',e=>{clearTimeout(timer);if(held){e.preventDefault();e.stopPropagation();onMove(true)}});
 ['pointercancel','pointerleave'].forEach(ev=>button.addEventListener(ev,()=>clearTimeout(timer)));
 button.addEventListener('click',e=>{if(held){e.preventDefault();e.stopImmediatePropagation();held=false;return}onMove(false)},true);
 button.oncontextmenu=e=>{e.preventDefault();onMove(true)};
}
function openMasterCategoryEditMenu(category,draft=null){
 if(!cats.includes(category))return;
 const d=recipeBulkDialog('Edit group'),field=document.createElement('input');field.type='text';field.value=draft?.name??category;field.setAttribute('aria-label','Group name');field.className='recipe-bulk-new-group';
 const label=document.createElement('label');label.className='settings-display-option';const use=document.createElement('input');use.type='checkbox';use.className='preference-switch';use.setAttribute('role','switch');use.checked=draft?.use??groupUsesRotation(category);label.append(use,document.createTextNode('Use for weekly meals'));
 const autoLabel=document.createElement('label');autoLabel.className='settings-display-option group-auto-move-option';const auto=document.createElement('input');auto.type='checkbox';auto.className='preference-switch';auto.setAttribute('role','switch');auto.checked=draft?.auto??autoMoveGroupOn(category);autoLabel.append(auto,document.createTextNode('Automatically move pinned meals into rotation'));const autoHint=document.createElement('p');autoHint.className='muted group-auto-move-hint';const paintAuto=()=>{autoLabel.classList.toggle('settings-option-disabled',!use.checked);auto.disabled=!use.checked;/* v744 (S80): off for a group not used for weekly meals: muted and disabled, its saved value kept */autoHint.hidden=!use.checked||!auto.checked||autoMoveSettings().on;autoHint.textContent='Also turn this on in Settings › Weekly schedule.'};use.addEventListener('change',paintAuto);auto.addEventListener('change',paintAuto);paintAuto();
 const sidesLabel=document.createElement('label');sidesLabel.className='settings-display-option group-sides-option';const sidesSwitch=document.createElement('input');sidesSwitch.type='checkbox';sidesSwitch.className='preference-switch';sidesSwitch.setAttribute('role','switch');sidesSwitch.checked=draft?.sides??usesForSides(category);sidesLabel.append(sidesSwitch,document.createTextNode('Use for sides'));
 const error=document.createElement('p');error.className='recipe-bulk-error';error.setAttribute('role','status');
 const actions=document.createElement('div');actions.className='meal-unified-actions';
 for(const [kind,title,action]of [['save','Save group changes',()=>{try{saveMealGroupSettings(category,field.value.trim(),use.checked,use.checked?auto.checked:autoMoveGroupOn(category),sidesSwitch.checked);d.close()}catch(problem){error.textContent=problem.message}}],['delete','Delete group',()=>{d.close();groupHistorySettled.then(()=>openCategoryDeleteDialog(category))}],['cancel','Cancel group editing',()=>d.close()]]){const button=document.createElement('button');button.type='button';setIconButton(button,kind,title);button.onclick=action;if(kind==='delete')button.disabled=isBuiltinSides(category);actions.append(button)}
const mixesGroup=isSpiceMixGroupName(category);/* v609: the Mixes group never goes on the plan, so no weekly switches */
 d.panel.append(field,...(mixesGroup?[]:[label,autoLabel,autoHint,sidesLabel]),error,actions);decoratePreferenceSwitches(d.panel);
}
// Meal Groups title-bar More menu: layout, reorder groups and (only while a custom order is active) reset group order.
// v533 (onboarding plan D, her go 2026-12-01): "Show me some examples" - example groups with NO recipes, in sections by style.
// Tick rows (and "Add your own..."), "Add N groups" creates them empty (existing names skipped), then an optional
// "Pick a night" step that only offers nights with no group yet.
const EXAMPLE_GROUP_SECTIONS=[['Theme nights',['Tacos','Pasta','Soup','Slow cooker','Stir-fry','Pizza','Breakfast for dinner','Leftovers','Asian','Curry','Casserole','Burgers','Sandwiches','Salads','Grill','Sheet pan','Rice bowls']],['By main ingredient',['Chicken','Beef','Pork','Fish','Vegetarian']],['By effort',['Quick (30 min)','Weeknight','Weekend project','Company']]];
// v537 (onboarding plan C, her go 2026-12-01): sort as you go. A group with few recipes offers "Find recipes for <group>":
// unsorted (Unassigned) recipes, likely matches first (name words, then ingredients), tick and move. Nothing else changes.
const GROUP_MATCH_WORDS={seafood:['salmon','shrimp','fish','clam','crab','scallop','tuna','cod','tilapia','halibut','mahi','lobster','prawn','oyster','mussel','seafood','trout','catfish','calamari','sea bass'],latin:['latin','mexican','taco','burrito','enchilada','fajita','salsa','cilantro','carnitas','arroz','empanada','tamale'],international:['curry','thai','korean','indian','greek','italian','japanese','chinese','moroccan','tagine','paella','pad thai','bulgogi'],breakfast:['breakfast','pancake','waffle','omelet','omelette','biscuit','muffin','oatmeal','granola','french toast','scone','egg','bacon'],quick:['quick','easy','15 minute','20 minute','30 minute','15-minute','20-minute','30-minute','5 ingredient'],'serve with rice':['rice','teriyaki','curry','stir fry','stir-fry','adobo','jambalaya'],tacos:['taco','burrito','enchilada','quesadilla','fajita','tortilla','carnitas','birria','tostada','nacho','chimichanga'],pasta:['pasta','spaghetti','penne','lasagna','macaroni','mac and cheese','fettuccine','ziti','ravioli','gnocchi','alfredo','carbonara','linguine','rigatoni','tortellini','orzo'],soup:['soup','stew','chili','chowder','bisque','pho','ramen','gumbo','broth','minestrone'],'slow cooker':['slow cooker','crockpot','crock pot','crock-pot'],'stir-fry':['stir fry','stir-fry','stirfry','lo mein','chow mein','fried rice','teriyaki','kung pao','orange chicken'],pizza:['pizza','flatbread','calzone','stromboli'],'breakfast for dinner':['pancake','waffle','frittata','omelet','omelette','quiche','french toast','breakfast','hash','egg'],leftovers:['leftover'],asian:['asian','korean','thai','japanese','chinese','teriyaki','bulgogi','pho','ramen','sesame','soy','miso','gochujang','katsu','pad'],curry:['curry','masala','korma','tikka','dal','dhal','vindaloo'],casserole:['casserole','bake','gratin','hotdish','enchilada casserole'],burgers:['burger','slider','patty'],sandwiches:['sandwich','sub','panini','wrap','melt','grilled cheese','sloppy joe'],salads:['salad'],grill:['grill','grilled','bbq','barbecue','kebab','skewer'],'sheet pan':['sheet pan','sheet-pan','traybake'],'rice bowls':['bowl','rice bowl','poke','burrito bowl'],meatless:['lentil','bean','tofu','veggie','vegetable','chickpea','mushroom','vegetarian','vegan','falafel'],chicken:['chicken'],beef:['beef','steak','burger','meatball','brisket','meatloaf','ground beef'],pork:['pork','ham','bacon','sausage','carnitas','chop'],fish:['fish','salmon','tuna','cod','shrimp','tilapia','halibut','seafood','scallop','crab'],vegetarian:['lentil','bean','tofu','veggie','vegetable','chickpea','mushroom','vegetarian','vegan','falafel']};
function groupMatchWords(group){const key=String(group).toLowerCase().replace(/\s*\(.*?\)/g,'').trim();const own=key.split(/[^a-z0-9]+/).filter(w=>w.length>2&&!['night','nights','with','for','and','the'].includes(w)).map(w=>w.replace(/(es|s)$/,''));return [...new Set([...(GROUP_MATCH_WORDS[key]||[]),...own])]}
function groupMatchScore(meal,words,group=''){const name=String(meal.name||'').toLowerCase(),ing=(meal.ingredients||[]).join(' ').toLowerCase(),labels=(meal.labels||[]).map(x=>String(x).toLowerCase());let score=0;if(group&&labels.includes(String(group).toLowerCase()))score+=5;for(const w of words)if(labels.some(l=>l.includes(w)))score+=2;for(const w of words){if(name.includes(w))score+=3;else if(ing.includes(w))score+=1}return score}
const PAUSED_SORT_KEY='mealRotationPausedSortV1';function pausedSortKey(){try{const v=localStorage.getItem(PAUSED_SORT_KEY);return v==='recent'||v==='ai'||v==='manual'?v:'alpha'}catch(e){return 'alpha'}}
function pausedSortCompare(key){const numId=m=>{const n=Number(m.id);return Number.isFinite(n)?n:-Infinity},byName=(a,b)=>String(a.name||'').localeCompare(String(b.name||''),undefined,{sensitivity:'base'});const within=key==='manual'?()=>0:key==='recent'?(a,b)=>numId(b)-numId(a)||byName(a,b):key==='ai'?(a,b)=>((b.aiAdded||b.aiRecipe)?1:0)-((a.aiAdded||a.aiRecipe)?1:0)||byName(a,b):byName;
 /* v645: pinned meals always stay above unpinned; each sort works inside the pinned part and inside the unpinned part */
 return (a,b)=>Number(b.upNextStar===true)-Number(a.upNextStar===true)||within(a,b)}
/* v645: switching to Manual reorder saves the order now on screen as the paused order, so nothing jumps (undoable) */
function seedManualPausedOrder(category){
 const shown=meals.filter(m=>m.cat===category&&recipeStatus(m)==='up-next').sort(pausedSortCompare(pausedSortKey())).map(m=>String(m.id)),set=new Set(shown),order=normalizedUpNextOrder();if(shown.length<2)return;
 let i=0;const next=order.map(id=>set.has(id)?shown[i++]:id);for(;i<shown.length;i++)next.push(shown[i]);if(JSON.stringify(next)===JSON.stringify(order))return;
 const state=captureState();try{localStorage.setItem(UP_NEXT_ORDER_KEY,JSON.stringify(next));snapshot(state)}catch(error){showAppMessage('Order of paused meals could not be saved. '+error.message)}
}function setPausedSortKey(v){try{localStorage.setItem(PAUSED_SORT_KEY,v||'alpha')}catch(e){}}
function openFindRecipesForGroup(group){
 const pool=tidyUnassignedRecipes('unassigned');
 const inGroup=m=>sharedRecipeMembers(m).some(x=>x.cat===group);
 const all=meals.filter(m=>!m.spiceMix&&!m._scheduledEditorDraft&&!m.temporaryMeal&&m.name);
 if(!all.length){showAppMessage('You have no recipes yet.');return}
 const words=groupMatchWords(group),scored=pool.map(m=>({m,s:groupMatchScore(m,words,group)})).sort((a,b)=>b.s-a.s||String(a.m.name).localeCompare(String(b.m.name)));
 const likely=scored.filter(x=>x.s>0).slice(0,10).map(x=>x.m),rest=scored.map(x=>x.m).filter(m=>!likely.includes(m)),chosen=new Set();
 const d=recipeBulkDialog('Add meals to '+group,null,true);d.overlay.classList.add('find-recipes-dialog');/* v609: renamed from Recipes for <group> */
 /* v611: a search icon looks through ALL your meals; ones already in this group show greyed ("Already in <group>"). Copy keeps the meal where it is. */
 const bar=document.createElement('div');bar.className='find-recipes-search';bar.hidden=true;const field=document.createElement('input');field.type='search';field.placeholder='Search your meals…';field.setAttribute('aria-label','Search your meals');bar.append(field);
 const searchBtn=document.createElement('button');searchBtn.type='button';searchBtn.className='iconbtn find-recipes-search-btn';setIconButton(searchBtn,'search','Search your meals');{const head=document.createElement('div'),title=d.panel.querySelector('strong');head.className='find-recipes-head';title.before(head);head.append(title,searchBtn)}
 const help=document.createElement('p');help.className='muted';help.textContent=pool.length?'No likely matches.':'All your recipes already have a group. Search to copy one into '+group+'.';help.hidden=!!likely.length;/* v539: text only when there are no likely matches */
 const list=document.createElement('div');list.className='recipe-bulk-choice-list find-recipes-list';
 const actions=document.createElement('div');actions.className='meal-unified-actions';const ok=document.createElement('button'),copy=document.createElement('button'),no=document.createElement('button');ok.type=copy.type=no.type='button';ok.className='example-groups-add find-recipes-move';copy.className='example-groups-add find-recipes-copy';setIconButton(no,'cancel','Cancel');no.onclick=()=>d.close();
 const byId=id=>meals.find(m=>String(m.id)===String(id));
 const sync=()=>{const n=chosen.size,grouped=[...chosen].some(id=>byId(id)?.cat);ok.textContent=n?'Move '+n:'Move';ok.disabled=!n;copy.textContent=n?'Copy '+n:'Copy';copy.disabled=!n||!grouped;copy.title=grouped||!n?'':'Unsorted meals are moved, so there is nothing to copy'};
 const row=(m,parent)=>{const label=document.createElement('label');label.className='recipe-bulk-choice';const check=document.createElement('input');check.type='checkbox';check.className='check';const t=document.createElement('span');t.textContent=m.name||'Untitled meal';
  if(inGroup(m)){check.disabled=true;label.classList.add('find-recipes-have');const note=document.createElement('small');note.className='muted';note.textContent=' Already in '+group;t.append(note)}
  else{if(m.cat){const note=document.createElement('small');note.className='muted';note.textContent=' In '+m.cat;t.append(note)}check.checked=chosen.has(String(m.id));check.onchange=()=>{check.checked?chosen.add(String(m.id)):chosen.delete(String(m.id));sync()}}
  label.append(check,t);parent.append(label)};
 const suggestions=document.createElement('div');
 if(likely.length){const h=document.createElement('p');h.className='group-ideas-kind';h.textContent='Likely matches';suggestions.append(h);for(const m of likely)row(m,suggestions)}
 if(rest.length){const more=document.createElement('div');more.className='find-recipes-rest';more.hidden=!!likely.length;const t=document.createElement('button');t.type='button';t.className='group-idea-toggle find-recipes-more';t.setAttribute('aria-expanded',String(!more.hidden));t.innerHTML='<svg class="group-idea-arrow" viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m9 6 6 6-6 6"/></svg>';const s=document.createElement('span');s.textContent=(likely.length?'Other unassigned meals':'Unassigned meals')+' ('+rest.length+')';t.append(s);t.onclick=()=>{more.hidden=!more.hidden;t.setAttribute('aria-expanded',String(!more.hidden))};for(const m of rest)row(m,more);suggestions.append(t,more)}
 const results=document.createElement('div');results.hidden=true;list.append(suggestions,results);
 const norm=v=>String(v||'').normalize('NFKD').replace(/[̀-ͯ]/g,'').toLocaleLowerCase().trim();
 const runSearch=()=>{const q=norm(field.value);results.textContent='';suggestions.hidden=!!q;results.hidden=!q;help.hidden=!!q||!!likely.length;if(!q)return;const hits=all.filter(m=>norm(m.name).includes(q)).sort((a,b)=>String(a.name).localeCompare(String(b.name)));if(!hits.length){const p=document.createElement('p');p.className='muted';p.textContent='No meals match.';results.append(p);return}const seen=new Set();for(const m of hits){const key=m.linkGroup||'recipe:'+m.id;if(seen.has(key)&&!inGroup(m)&&hits.some(x=>x!==m&&(x.linkGroup||'recipe:'+x.id)===key))continue;seen.add(key);row(m,results)}};
 field.oninput=runSearch;searchBtn.onclick=()=>{bar.hidden=!bar.hidden;if(bar.hidden){field.value='';runSearch()}else field.focus()};
 const apply=(moving)=>{const ids=[...chosen].filter(id=>byId(id));if(!ids.length)return;const buckets=new Map();for(const id of ids){const c=byId(id).cat||'';if(!buckets.has(c))buckets.set(c,[]);buckets.get(c).push(id)}d.close();try{for(const [src,list_] of buckets){const changes={[group]:true};if(moving&&src)changes[src]=false;applyRecipeBulk(list_,{},{bulkGroups:{sourceGroup:src,changes,groups:[],add:false,remove:false,newGroups:[]}})}renderList({readOnly:true});aiToast((moving?'Moved ':'Copied ')+ids.length+(ids.length===1?' recipe':' recipes')+' to '+group+'.')}catch(e){showAppMessage(e.message)}};
 ok.onclick=()=>apply(true);copy.onclick=()=>apply(false);
 actions.append(ok,copy,no);d.panel.append(bar,help,list,actions);sync();
}
function openExampleGroups(){
 const have=name=>cats.some(c=>c.toLocaleLowerCase()===name.toLocaleLowerCase()),chosen=new Set(),own=[];
 const d=recipeBulkDialog('Suggested groups',null,true);d.overlay.classList.add('example-groups-dialog');
 const help=document.createElement('p');help.className='muted';help.textContent='Pick a few to start. A recipe sits in one group, so mostly stick to one style.';
 const list=document.createElement('div');list.className='recipe-bulk-choice-list example-group-list';const err=document.createElement('p');err.className='recipe-bulk-error';err.setAttribute('role','status');
 const actions=document.createElement('div');actions.className='meal-unified-actions';const ok=document.createElement('button'),no=document.createElement('button');ok.type=no.type='button';ok.className='example-groups-add';no.setAttribute('aria-label','Cancel');setIconButton(no,'cancel','Cancel');no.onclick=()=>d.close();
 const sync=()=>{const n=chosen.size;ok.textContent=n?'Add '+n+(n===1?' group':' groups'):'Add groups';ok.disabled=!n;err.textContent=''};
 const row=(name,parent,checked)=>{const label=document.createElement('label');label.className='recipe-bulk-choice';const check=document.createElement('input');check.type='checkbox';check.className='check';const t=document.createElement('span');t.textContent=name;
  if(have(name)){check.checked=true;check.disabled=true;label.classList.add('example-group-have');const note=document.createElement('small');note.className='muted';note.textContent=' (you have this)';t.append(note)}
  else{check.checked=!!checked;if(checked)chosen.add(name);check.onchange=()=>{check.checked?chosen.add(name):chosen.delete(name);sync()}}
  label.append(check,t);parent.append(label);return label};
 // v534: 'Add your own' sits above the scrolling list (not clipped, no scrolling to the bottom); your own groups list first.
 const ownHead=document.createElement('p');ownHead.className='group-ideas-kind';ownHead.textContent='Your own';ownHead.hidden=true;const ownBox=document.createElement('div');ownBox.className='example-group-own';list.append(ownHead,ownBox);
 for(const [title,names]of EXAMPLE_GROUP_SECTIONS){const h=document.createElement('p');h.className='group-ideas-kind';h.textContent=title;list.append(h);for(const n of names)row(n,list,false)}
 const add=document.createElement('div');add.className='group-keep-add';const field=document.createElement('input');field.type='text';field.placeholder='Add your own…';field.setAttribute('aria-label','Add your own group');const plus=document.createElement('button');plus.type='button';plus.className='iconbtn';setIconButton(plus,'add','Add this group');
 const addOwn=()=>{const name=field.value.trim();if(!name)return;if(have(name)||chosen.has(name)||[...chosen].some(c=>c.toLocaleLowerCase()===name.toLocaleLowerCase())){err.textContent=have(name)?'You already have a group called '+name+'.':name+' is already ticked.';return}own.push(name);ownHead.hidden=false;row(name,ownBox,true);field.value='';sync();field.blur();list.scrollTop=0};
 plus.onclick=addOwn;field.onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();addOwn()}};add.append(field,plus);add.classList.add('example-group-add');
 ok.onclick=async()=>{const names=[...chosen].filter(n=>!have(n));if(!names.length)return;
  try{for(const n of names)validateNewMealGroupName(n);const before=captureState();cats=[...cats,...names];for(const n of names)groupIdentity(n,true);persist();snapshot(before)}catch(e){err.textContent=e.message;return}
  d.close();await groupHistorySettled;openExampleGroupNights(names)};
 actions.append(ok,no);d.panel.append(help,add,list,err,actions);sync();
}
function openExampleGroupNights(names){
 // v535: every night is offered except nights that already hold two separate meals; on a night that has a group, the new group takes turns with it.
 const done=()=>{renderList({readOnly:true});aiToast('Added '+names.length+(names.length===1?' group':' groups')+'.')};
 const plan=mealPlans.find(p=>p.id===activePlanId),ids=readGroupIdentities();
 const nightInfo=day=>{const seq=Object.values(plan?.alternatingGroupsV1||{}).find(x=>x.day===day);const groups=seq?seq.groups.map(sequenceGroup).filter(Boolean):getDayCategories(day).filter(c=>cats.includes(c)&&groupUsesRotation(c));
  const legacy=plan&&getDisplayedWeekdayMealsForPlan(plan).filter(e=>e.day===day&&!e.linkedTo&&!e.servingParentId&&!pairedMainGroup(plan,day,e.cat)).length>1;return {day,groups,legacy}};
 const nights=orderedDays().map(nightInfo).filter(n=>!n.legacy);
 if(!nights.length){done();return}
 const picks=new Map(),d=recipeBulkDialog('Which night?',null,true);d.overlay.classList.add('example-nights-dialog');
 const help=document.createElement('p');help.className='muted';help.textContent='Optional. You can change it later.';
 const list=document.createElement('div');list.className='example-night-list';const chips=[],notes=new Map();
 const refresh=()=>{for(const c of chips){const owner=[...picks].find(([,day])=>day===c.dataset.day)?.[0];c.setAttribute('aria-pressed',String(owner===c.dataset.group));c.disabled=!!owner&&owner!==c.dataset.group}
  for(const [name,note]of notes){const day=picks.get(name),n=day&&nights.find(x=>x.day===day);note.textContent=n&&n.groups.length?day+' has '+n.groups.join(' and ')+'. '+name+' will take turns with '+(n.groups.length>1?'them.':'it.'):'';note.hidden=!note.textContent}};
 for(const name of names){const r=document.createElement('div');r.className='example-night-row';const n=document.createElement('strong');n.textContent=name;const days=document.createElement('div');days.className='example-night-days';
  for(const night of nights){const b=document.createElement('button');b.type='button';b.className='example-night-chip'+(night.groups.length?' has-group':'');b.dataset.day=night.day;b.dataset.group=name;b.textContent=night.day.slice(0,3);b.setAttribute('aria-label',name+' on '+night.day+(night.groups.length?' (has '+night.groups.join(', ')+')':''));b.onclick=()=>{picks.get(name)===night.day?picks.delete(name):picks.set(name,night.day);refresh()};chips.push(b);days.append(b)}
  const note=document.createElement('p');note.className='example-night-note';note.hidden=true;notes.set(name,note);r.append(n,days,note);list.append(r)}
 const actions=document.createElement('div');actions.className='meal-unified-actions';const ok=document.createElement('button'),skip=document.createElement('button');ok.type=skip.type='button';ok.className='example-nights-done';ok.textContent='Done';skip.className='example-nights-skip';skip.textContent='Skip';
 skip.onclick=()=>{d.close();done()};
 ok.onclick=()=>{d.close();for(const [name,day]of picks){try{const n=nightInfo(day),seq=Object.values(plan?.alternatingGroupsV1||{}).find(x=>x.day===day),existing=seq?[...seq.groups]:n.groups.map(c=>groupIdentity(c,true));applyDayGroupSequence(day,[...existing,groupIdentity(name,true)])}catch(e){showAppMessage(e.message)}}done()};
 actions.append(ok,skip);d.panel.append(help,list,actions);refresh();
}
function openGroupsPageMenu(){
 const dialog=compactMealDialog('Meal Groups','Meal Groups options',{sheet:true});dialog.box.classList.add('meal-options-compact');dialog.box.querySelector('h3,strong')?.classList.add('meal-options-recipe-title');dialog.box.querySelector('button')?.setAttribute('aria-label','Close meal groups options');
 const row=(icon,label,action)=>{const button=document.createElement('button');button.type='button';button.className='smallbtn meal-full-action meal-option-row more-option-row';button.innerHTML='<svg viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'+icon+'</svg><span class="more-option-text"><span class="more-option-label"></span></span>';button.querySelector('.more-option-label').textContent=label;button.onclick=()=>dialog.run(action);dialog.box.append(button)};
 const two=groupsLayoutPref()==='two';
 row('<circle cx="10.8" cy="10.8" r="6.7"/><path d="m16 16 5 5"/>','Search meals',()=>openMealSearch());
 row(two?'<rect x="3" y="4" width="18" height="6" rx="1.5"/><rect x="3" y="14" width="18" height="6" rx="1.5"/>':'<rect x="3" y="4" width="7.5" height="16" rx="1.5"/><rect x="13.5" y="4" width="7.5" height="16" rx="1.5"/>',two?'One column view':'Two column view',()=>{try{localStorage.setItem('mealRotationGroupsLayoutV1',two?'compact':'two')}catch(e){}renderList({readOnly:true})});
 row('<path d="M8 5h.01M16 5h.01M8 12h.01M16 12h.01M8 19h.01M16 19h.01" stroke-width="3.4"/>','Reorder groups',()=>beginGroupReorder('',null));
 row('<path d="M17 21a1 1 0 0 0 1-1v-5.35c0-.457.316-.844.727-1.041a4 4 0 0 0-2.134-7.589 5 5 0 0 0-9.186 0 4 4 0 0 0-2.134 7.588c.411.198.727.585.727 1.041V20a1 1 0 0 0 1 1Z"/><path d="M6 17h12"/>','Tidy up recipes',()=>openTidyRecipes());
 row('<path d="M9 3h6v3H9z"/><path d="M8 6h8l1.5 3v10a2 2 0 0 1-2 2h-7a2 2 0 0 1-2-2V9z"/><path d="M9.5 13.5h5"/>','Find spice mixes',()=>openSpiceMixReview());
 row('<rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><path d="M17.5 14v7M14 17.5h7"/>','Suggested groups',()=>openExampleGroups());
 if(weekdayGroupOrderNeedsReset())row(appIconSvg.repeat,'Reset group order',()=>{if(resetWeekdayGroupOrder())renderList()});
 centerMoreRows(dialog.box);
}
// v468: Tidy up recipes (Meal Groups ⋯): Empty, No steps yet and Possible duplicates, with a Delete pill.
// Nothing changes on its own. Hiding it only removes the menu row; Settings › General brings it back.
const TIDY_NOT_DUP_KEY='mealRotationTidyNotDuplicatesV1';
function tidyNotDuplicates(){try{const v=JSON.parse(localStorage.getItem(TIDY_NOT_DUP_KEY)||'[]');return new Set(Array.isArray(v)?v:[])}catch(e){return new Set()}}
function tidyPairKey(a,b){return [a,b].sort().join('|')}
function tidyHas(v){return Array.isArray(v)?v.some(x=>String(x||'').trim()):String(v||'').trim()!==''}
function tidyStepCount(meal){try{return instructionBlocks(meal.instructions).filter(b=>b.type!=='heading'&&String(b.text||'').trim()).length}catch(e){return tidyHas(meal.instructions)?1:0}}
function tidyIngredientCount(meal){return (Array.isArray(meal.ingredients)?meal.ingredients:[]).filter(x=>String(x||'').trim()).length}
const TIDY_NAME_STOP=new Set(['recipe','recipes','the','a','an','with','and','best','easy','simple','homemade','classic','quick','of','in','for','my','our','to']);
const TIDY_INGREDIENT_STOP=new Set(['cup','cups','c','tbsp','tablespoon','tablespoons','tsp','teaspoon','teaspoons','oz','ounce','ounces','lb','lbs','pound','pounds','g','gram','grams','kg','ml','l','liter','pinch','dash','can','cans','package','pkg','clove','cloves','large','medium','small','fresh','freshly','chopped','diced','minced','sliced','grated','shredded','ground','to','taste','and','or','of','the','a','for','divided','optional','plus','more','about','into','cut','pieces','piece','finely','roughly','thinly','peeled','whole','cooked','raw','extra','virgin','juice','zest','packed','softened','melted','room','temperature','inch','inches','each','x',
 'salt','pepper','water','flour','sugar','oil','olive','vegetable','butter','egg','milk','baking','powder','soda','yeast','vanilla','cinnamon','garlic','onion','black','white','brown','kosher','sea','purpose','all','unsalted','warm','cold','hot','lukewarm','active','dry','instant']);
function tidyWord(w){return w.length>3&&w.endsWith('s')&&!w.endsWith('ss')?w.slice(0,-1):w}
function tidyWords(text,stop){return String(text||'').normalize('NFKD').replace(/[\u0300-\u036f]/g,'').toLowerCase().replace(/&/g,' and ').replace(/\ba\s+la\b/g,'ala').replace(/\([^)]*\)/g,' ').replace(/[^a-z\s]/g,' ').split(/\s+/).filter(w=>w&&!stop.has(w)).map(tidyWord).filter(w=>!stop.has(w))}
function tidyJaccard(a,b){if(!a.size||!b.size)return 0;let shared=0;for(const x of a)if(b.has(x))shared++;return shared/(a.size+b.size-shared)}
function tidyFindings(){
 const seen=new Set(),reps=[];
 for(const m of meals){if(m._scheduledEditorDraft||m.temporaryMeal||m.leftoversCard)continue;const k=sharedRecipeIdentity(m);if(seen.has(k))continue;seen.add(k);reps.push(m)}
 const empty=[],noSteps=[],full=[];
 for(const m of reps){const ing=tidyIngredientCount(m),steps=tidyStepCount(m);if(!ing&&!steps)empty.push(m);else{if(ing&&!steps)noSteps.push(m);full.push(m)}}
 const dismissed=tidyNotDuplicates(),info=full.map(m=>{const name=new Set(tidyWords(m.name,TIDY_NAME_STOP)),ing=new Set((Array.isArray(m.ingredients)?m.ingredients:[]).flatMap(line=>tidyWords(line,TIDY_INGREDIENT_STOP)));return {m,key:sharedRecipeIdentity(m),name,ing,lines:tidyIngredientCount(m)}});
 // Two recipes match only when the names are (nearly) the same, or the real ingredients are almost the same and the names share a main word.
 const match=(a,b)=>{if(dismissed.has(tidyPairKey(a.key,b.key)))return false;
  if(a.name.size&&b.name.size&&tidyJaccard(a.name,b.name)>=0.75)return true;
  const shared=[...a.name].some(w=>b.name.has(w));return shared&&a.lines>=4&&b.lines>=4&&a.ing.size>=5&&b.ing.size>=5&&tidyJaccard(a.ing,b.ing)>=0.8};
 // Sets never chain: every recipe in a set matches every other one in it.
 const taken=new Set(),duplicates=[];
 info.forEach((x,i)=>{if(taken.has(i))return;const group=[i];for(let j=i+1;j<info.length;j++){if(taken.has(j))continue;if(group.every(k=>match(info[k],info[j])))group.push(j)}if(group.length>1){group.forEach(k=>taken.add(k));duplicates.push(group.map(k=>info[k].m))}});
 duplicates.sort((a,b)=>String(a[0].name||'').localeCompare(String(b[0].name||'')));
 const byName=(a,b)=>String(a.name||'').localeCompare(String(b.name||''));
 return {empty:empty.sort(byName),noSteps:noSteps.sort(byName),duplicates};
}
function tidyMeta(m){
 const group=m.cat||(m.aiRecipe?'AI recipes':'Unassigned'),ing=tidyIngredientCount(m),steps=tidyStepCount(m),parts=[group];
 if(ing||steps)parts.push(ing+(ing===1?' ingredient':' ingredients'),steps+(steps===1?' step':' steps'));
 if(!ing&&!steps&&tidyHas(m.url))parts.push('has a link');
 const cooked=typeof lastCookedLabel==='function'?lastCookedLabel(m):'';if(cooked)parts.push(cooked);return parts.join(' · ');
}
// v471: merge two recipes into one with an original and an updated version (the app's existing recipe versions).
function mergeRecipesAsVersions(originalId,updatedId){
 const orig=meals.find(m=>String(m.id)===String(originalId)),upd=meals.find(m=>String(m.id)===String(updatedId));
 if(!orig||!upd||sharedRecipeIdentity(orig)===sharedRecipeIdentity(upd))throw Error('Choose two different recipes.');
 if(orig.aiAltVersion||upd.aiAltVersion)throw Error('A recipe that already has two versions cannot be merged.');
 const before=captureState(),alt={kind:'original',merged:true,mergedName:orig.name,flagsV1:true,savedAt:new Date().toISOString(),...aiRecipeContent(orig)};
 assignSharedRecipeFields(upd,{aiAltVersion:alt});
 const top=history.at(-1);
 try{if(deleteRecipesToBin({ids:selectedSharedRecipeIds([String(orig.id)]),reason:'cleanup'},{noBin:true})===false)throw Error('The extra recipe could not be removed.')}
 catch(e){restoreState(JSON.parse(before));throw e}
 // One Undo puts both recipes back exactly as they were.
 if(history.at(-1)!==top)history[history.length-1]=before;else snapshot(before);
 persist();
}
// Tidy Part 2 option 3 (2026-11-30): local name clean-up suggestions (no AI). Only clutter is removed: a trailing
// 'Recipe', website names, filler brackets (photos/video/favorite...), all caps, trailing '!'.
function tidyNameSuggestion(name){
 let s=String(name||'');const orig=s;if(!s.trim())return '';
 const letters=s.replace(/[^A-Za-z]/g,'');
 if(letters.length>=6&&letters===letters.toUpperCase())s=s.toLowerCase().replace(/(^|[\s(\-/&])([a-z])/g,(m,a,b)=>a+b.toUpperCase());
 s=s.replace(/(\S)\(/g,'$1 (');
 s=s.replace(/\s*\((?:[^()]*\b(?:photos?|video|step[- ]by[- ]step|secret ingredient|favou?rite|the right way)\b[^()]*|\+\s*video)\)/gi,'');
 s=s.replace(/\s+[–—-]\s+([A-Za-z]{6,})\s*$/,(m,w)=>w===w.toUpperCase()||/recipe|eats|kitchen|blog|cook/i.test(w)?'':m);
 s=s.replace(/\s+recipe(?:\s+by\s+[\w'&. ]+)?\s*$/i,'');
 s=s.replace(/\s+recipe(?=\s*\()/i,'');
 s=s.replace(/\s*!+\s*$/,'').replace(/\s*!+\)/g,')');
 s=s.replace(/\s{2,}/g,' ').trim();
 return s&&s!==orig?s:'';
}
const TIDY_KEEP_NAMES_KEY='mealRotationTidyKeepNamesV1';
function tidyKeptNames(){try{const v=JSON.parse(localStorage.getItem(TIDY_KEEP_NAMES_KEY)||'[]');return new Set(Array.isArray(v)?v:[])}catch(e){return new Set()}}
// Tidy: Group ideas viewer (view only). The last AI answer is kept so it can be looked at again.
const GROUP_IDEAS_KEY='mealRotationGroupIdeasV1';
function savedGroupIdeas(){try{const v=JSON.parse(localStorage.getItem(GROUP_IDEAS_KEY)||'null');return v&&v.text?v:null}catch(e){return null}}
function parseGroupIdeas(text){
 // v517: tolerant of how AIs format it: "Plan 1:", "## Option A — Title", "**Approach 2: Title**", bullets, tables.
 const clean=String(text||'').replace(/\r/g,'').replace(/\*\*|__/g,''),plans=[];let plan=null,kind='weekly';
 for(const raw of clean.split('\n')){let line=raw.replace(/^\s*(?:[-*•]|\d+[.)])\s+/,'').replace(/^#+\s*/,'').trim();if(!line||/^\|?\s*:?-{3,}/.test(line))continue;
  let m=line.match(/^(?:plan|option|approach|idea set|grouping)\s*([0-9A-Za-z]{0,3})\s*[:.)–—-]*\s*(.*)$/i);if(m&&!/^\s*(weekly|other)\s*:/i.test(line)&&line.length<120){plan={title:(m[2]||'').replace(/[:–—-]+$/,'').trim()||('Plan '+(m[1]||plans.length+1)),idea:'',weekly:[],other:[]};plans.push(plan);kind='weekly';continue}
  if(!plan)continue;
  m=line.match(/^idea\s*:\s*(.*)$/i);if(m){plan.idea=m[1].trim();continue}
  if(/^(weekly|dinner|rotation)[^:|]*:?\s*$/i.test(line)){kind='weekly';continue}
  if(/^(other|extra|non.?dinner)[^:|]*:?\s*$/i.test(line)){kind='other';continue}
  m=line.match(/^(weekly|other)\s*:\s*(.*)$/i);let body=m?m[2]:line;const k=m?(m[1].toLowerCase()==='weekly'?'weekly':'other'):kind;
  let parts=body.replace(/^\|/,'').replace(/\|$/,'').split('|').map(x=>x.trim());
  if(parts.length<2){const d=body.match(/^([^:–—]{2,40})\s*[:–—]\s*(.+)$/);if(d)parts=[d[1].trim(),d[2].trim()];else if(m)parts=[body.trim()];else{if(!plan.idea&&body.length>30)plan.idea=body;continue}}
  if(/^(group|name)$/i.test(parts[0]))continue;
  const [name,what,ex]=parts;if(name&&name.length<=40)plan[k].push({name,what:what||'',examples:ex||''})}
 return plans.filter(p=>p.weekly.length||p.other.length);
}
function openGroupIdeasFromAnswer(text,onError){if(!String(text||'').trim()){onError?.('Paste the answer first.');return}const plans=parseGroupIdeas(text);if(!plans.length){onError?.('No group plans were found in that answer.');return}try{localStorage.setItem(GROUP_IDEAS_KEY,JSON.stringify({text,at:Date.now()}))}catch(e){}setAiPending(null);if(typeof aiPasteOpen!=='undefined')aiPasteOpen=false;renderList({readOnly:true});aiToast('Saved '+plans.length+(plans.length===1?' group plan':' group plans')+'. See them in Tidy up recipes, Group ideas.')} // v521: saved quietly, no recap
function openGroupIdeas(){
 const saved=savedGroupIdeas(),plans=saved?parseGroupIdeas(saved.text):[];if(!saved)return;
 const d=recipeBulkDialog('Group ideas',null,true);d.overlay.classList.add('group-ideas-dialog');
 const intro=document.createElement('p');intro.className='muted';const weekly=new Set(Object.values(weekdayCategories||{}).flatMap(v=>[].concat(v||[])).filter(c=>cats.includes(c)));intro.textContent='Ideas only: nothing changes. You have '+cats.length+' groups now ('+weekly.size+' on weekdays).';
 const body=document.createElement('div');body.className='tidy-body group-ideas-body';
 // v517: if the plans can't be picked out, show the whole answer as readable text.
 if(!plans.length){const raw=document.createElement('div');raw.className='group-ideas-raw';raw.textContent=String(saved.text).replace(/\*\*/g,'').replace(/^#+\s*/gm,'');body.append(raw)}
 plans.forEach((p,i)=>{const sec=document.createElement('section');sec.className='tidy-section';const head=document.createElement('button');head.type='button';head.className='tidy-section-head';head.setAttribute('aria-expanded','false');const label=document.createElement('span');label.textContent=p.title+' ('+(p.weekly.length+p.other.length)+')';const chev=document.createElement('span');chev.className='tidy-chevron';chev.setAttribute('aria-hidden','true');chev.innerHTML='<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m6 9 6 6 6-6"/></svg>';head.append(label,chev);
  const box=document.createElement('div');box.className='tidy-section-body';box.hidden=true;head.onclick=()=>{box.hidden=!box.hidden;head.setAttribute('aria-expanded',String(!box.hidden))};
  if(p.idea){const idea=document.createElement('p');idea.className='muted tidy-help';idea.textContent=p.idea;box.append(idea)}
  for(const [kind,list]of [['Weekly groups',p.weekly],['Other groups',p.other]]){if(!list.length)continue;const h=document.createElement('p');h.className='group-ideas-kind';h.textContent=kind+' ('+list.length+')';box.append(h);
   for(const g of list){const row=document.createElement('div');row.className='group-idea';const t=document.createElement('button');t.type='button';t.className='group-idea-toggle';t.setAttribute('aria-expanded','false');t.innerHTML='<svg class="group-idea-arrow" viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m9 6 6 6-6 6"/></svg>';const n=document.createElement('strong');n.textContent=g.name;t.append(n);row.append(t);const more=document.createElement('div');more.className='group-idea-more';more.hidden=true;if(g.what){const w=document.createElement('small');w.className='tidy-meta';w.textContent=g.what;more.append(w)}if(g.examples){const e=document.createElement('small');e.className='tidy-meta group-idea-examples';e.textContent='e.g. '+g.examples;more.append(e)}if(more.children.length)row.append(more);t.onclick=()=>{more.hidden=!more.hidden;t.setAttribute('aria-expanded',String(!more.hidden))};box.append(row)}}
  sec.append(head,box);body.append(sec)});
 const again=document.createElement('button');again.type='button';again.className='ai-group-again';again.textContent='Ask for new ideas';again.onclick=async()=>{d.close();await groupHistorySettled;openGroupIdeasKeep()};intro.append(' ',again);
 const actions=document.createElement('div');actions.className='meal-unified-actions';const x=document.createElement('button');x.type='button';setIconButton(x,'cancel','Close group ideas');x.onclick=()=>d.close();actions.append(x);
 d.panel.append(intro,body,actions);
}
// v519: before asking for Group ideas, tick the groups to keep as they are (remembered).
const GROUP_IDEAS_KEEP_KEY='mealRotationGroupIdeasKeepV1';
function openGroupIdeasKeep(){
 // v520: groups to keep (existing, ticked) plus new groups she wants the AI to include (e.g. "Asian"); not created in the app.
 let st={};try{st=JSON.parse(localStorage.getItem(GROUP_IDEAS_KEEP_KEY)||'{}')}catch(e){}if(Array.isArray(st))st={keep:st,wanted:[]};
 const chosen=new Set((st.keep||[]).filter(c=>cats.includes(c)));const wanted=[...new Set((st.wanted||[]).filter(x=>typeof x==='string'&&x.trim()))];
 const d=recipeBulkDialog('Groups to keep',null,true);const help=document.createElement('p');help.className='muted';help.textContent='Tick any groups you definitely want to keep, and add any new group you want. Your AI keeps these and suggests the rest around them.';
 const list=document.createElement('div');list.className='recipe-bulk-choice-list group-keep-list';
 const draw=()=>{list.replaceChildren();
  for(const w of wanted){const row=document.createElement('div');row.className='recipe-bulk-choice group-keep-new';const check=document.createElement('input');check.type='checkbox';check.className='check';check.checked=true;check.disabled=true;const t=document.createElement('span');t.textContent=w;const tag=document.createElement('small');tag.className='tidy-meta';tag.textContent='new';const rm=document.createElement('button');rm.type='button';rm.className='iconbtn';setIconButton(rm,'cancel','Remove '+w);rm.onclick=()=>{wanted.splice(wanted.indexOf(w),1);draw()};row.append(check,t,tag,rm);list.append(row)}
  for(const c of masterOrderedGroups([...cats])){const label=document.createElement('label');label.className='recipe-bulk-choice';const check=document.createElement('input');check.type='checkbox';check.className='check';check.checked=chosen.has(c);check.onchange=()=>{check.checked?chosen.add(c):chosen.delete(c)};const t=document.createElement('span');t.textContent=c;label.append(check,t);list.append(label)}};
 const addRow=document.createElement('div');addRow.className='group-keep-add';const field=document.createElement('input');field.type='text';field.placeholder='Add a group, e.g. Asian';field.setAttribute('aria-label','New group to include');const add=document.createElement('button');add.type='button';add.className='iconbtn';setIconButton(add,'add','Add group to include');
 const addIt=()=>{const name=field.value.replace(/\s+/g,' ').trim();if(!name)return;if(cats.some(c=>c.toLowerCase()===name.toLowerCase())){chosen.add(cats.find(c=>c.toLowerCase()===name.toLowerCase()))}else if(!wanted.some(w=>w.toLowerCase()===name.toLowerCase()))wanted.unshift(name);field.value='';draw()};
 add.onclick=addIt;field.onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();addIt()}};addRow.append(field,add);
 const actions=document.createElement('div');actions.className='meal-unified-actions';const ok=document.createElement('button'),no=document.createElement('button');ok.type=no.type='button';setIconButton(ok,'save','Send to AI');setIconButton(no,'cancel','Cancel group ideas');no.onclick=()=>d.close();
 ok.onclick=async()=>{addIt();const keep=masterOrderedGroups([...cats]).filter(c=>chosen.has(c));try{localStorage.setItem(GROUP_IDEAS_KEEP_KEY,JSON.stringify({keep,wanted}))}catch(e){}d.close();await groupHistorySettled;sendRegroupIdeasToAi(keep,wanted)};
 actions.append(ok,no);d.panel.append(help,addRow,list,actions);draw();
}
// Tidy Part 2 option 2 (2026-11-30): the pasted "Recipe => Group" answer becomes a checklist; Apply moves the ticked
// recipes into their groups as ONE Undo step, then Tidy reopens where she left it.
// v501: suggestions are SAVED (recipe id -> group, her changes included) so Tidy can bring them back later for the
// recipes that are still unassigned; "Suggest different groups" asks the AI again and a new paste replaces them.
const TIDY_GROUP_SUGG_KEY='mealRotationTidyGroupSuggestionsV1';
function tidyGroupSuggestions(){try{const v=JSON.parse(localStorage.getItem(TIDY_GROUP_SUGG_KEY)||'null');return v&&typeof v==='object'&&!Array.isArray(v)?v:{}}catch(e){return {}}}
function saveTidyGroupSuggestions(map){try{const live=Object.fromEntries(Object.entries(map).filter(([id])=>meals.some(m=>String(m.id)===id)));if(Object.keys(live).length)localStorage.setItem(TIDY_GROUP_SUGG_KEY,JSON.stringify(live));else localStorage.removeItem(TIDY_GROUP_SUGG_KEY)}catch(e){}}
// v504: matches the Meal Groups Unassigned section (AI recipes have their own section and are left out).
function tidyUnassignedRecipes(kind='unassigned'){return meals.filter(m=>m.cat===''&&(kind==='ai'?m.aiRecipe===true:!m.aiRecipe)&&!m._scheduledEditorDraft&&!m.temporaryMeal)}
// v503: beforeState makes the change part of this Tidy visit, so Tidy's X -> Undo changes reverses it.
function tidyReopenFromSaved(beforeState=null){let back=null;try{back=JSON.parse(localStorage.getItem('mealRotationTidyReturnV1')||'null');localStorage.removeItem('mealRotationTidyReturnV1')}catch(e){}if(!back)return false;setTimeout(async()=>{if(showTop||groceryTabActive||aiTabActive||allMealsActive){showTop=false;groceryTabActive=false;aiTabActive=false;allMealsActive=false;render()}await groupHistorySettled;const state={scroll:back.scroll||0,opened:new Set(back.opened||[])};if(beforeState){const now=captureState();state.session={start:beforeState,notDup:localStorage.getItem(TIDY_NOT_DUP_KEY),keepNames:localStorage.getItem(TIDY_KEEP_NAMES_KEY),changes:1,last:now}}openTidyRecipes(state)},150);return true}
function openAiGroupReview(text,onError){
 // v504: forgiving name matching (curly quotes, accents, punctuation, spacing) so fewer recipes go unmatched.
 const pending=aiPending(),norm=s=>String(s||'').normalize('NFKD').replace(/[\u0300-\u036f]/g,'').toLowerCase().replace(/[’‘`´]/g,"'").replace(/[^\p{L}\p{N}]+/gu,' ').trim();
 const pool=meals.filter(m=>m.cat===''&&!m._scheduledEditorDraft&&(!pending?.recipeIds||pending.recipeIds.includes(String(m.id))));
 const byName=new Map(pool.map(m=>[norm(m.name),m])),groupByName=new Map(cats.map(c=>[norm(c),c])),found={};
 for(const line of String(text||'').split(/\r?\n/)){const hit=line.match(/^\s*(?:[-*•]|\d+[.)])?\s*(.+?)\s*(?:=>|→|->)\s*(.+?)\s*$/);if(!hit)continue;const meal=byName.get(norm(hit[1]));if(!meal||Object.hasOwn(found,String(meal.id)))continue;found[String(meal.id)]=groupByName.get(norm(hit[2]))||''}
 if(!Object.keys(found).length){onError?.('No recipe => group lines matched your unassigned recipes. Paste the whole answer.');return}
 // A new answer replaces the saved suggestions.
 const kind=pending?.kind==='ai'?'ai':'unassigned';saveTidyGroupSuggestions(found);setAiPending(null);openSavedGroupSuggestions(null,0,kind);
}
function openSavedGroupSuggestions(keep=null,scroll=0,kind='unassigned'){
 // v504: every unassigned recipe is listed; ones the AI answer did not cover show 'No suggestion' (no group picked).
 const saved=tidyGroupSuggestions(),unassigned=tidyUnassignedRecipes(kind),rows=unassigned.map(meal=>{const prior=keep?.get(String(meal.id)),has=Object.hasOwn(saved,String(meal.id)),group=prior?prior.group:has?saved[String(meal.id)]:'';return {meal,group:cats.includes(group)?group:'',checkedPrior:prior?prior.checked:null,noSuggestion:!has}}).sort((a,b)=>String(a.meal.name||'').localeCompare(String(b.meal.name||'')));
 const missing=0;if(!rows.length||!rows.some(r=>!r.noSuggestion)){tidyReopenFromSaved();return}
 const d=recipeBulkDialog('Suggested groups',null,true);d.overlay.classList.add('ai-group-review');
 const help=document.createElement('p');help.className='muted';help.textContent='Untick any you want to leave unassigned, or pick a different group.'+(missing>0?' '+missing+(missing===1?' recipe has':' recipes have')+' no suggestion yet.':'');
 const list=document.createElement('div');list.className='recipe-bulk-choice-list ai-group-review-list';
 const ticks=document.createElement('div');ticks.className='unassigned-bulk-tick ai-group-ticks';for(const on of [true,false]){const bt=document.createElement('button');bt.type='button';bt.className='iconbtn unassigned-tick-all';bt.innerHTML=grocerySelectionIcon(on);bt.title=on?'Select all':'Deselect all';bt.setAttribute('aria-label',on?'Select all suggested groups':'Deselect all suggested groups');bt.onclick=()=>{for(const r of rows)if(r.check&&!r.deleted)r.check.checked=on&&!!r.group};ticks.append(bt)}
 const remember=()=>{const map=tidyGroupSuggestions();for(const r of rows)map[String(r.meal.id)]=r.group;saveTidyGroupSuggestions(map)};
 for(const row of rows){const label=document.createElement('div');label.className='recipe-bulk-choice ai-group-row';const check=document.createElement('input');check.type='checkbox';check.className='check';check.checked=row.checkedPrior===true&&!!row.group;/* v513: rows start unticked (her call), so looking never moves anything */check.setAttribute('aria-label','Move '+(row.meal.name||'recipe'));const name=document.createElement('button');name.type='button';name.className='master-category-meal-name tidy-name ai-group-name';name.textContent=row.meal.name||'Untitled meal';name.onclick=()=>viewRecipe(row.meal);// v502: the app's own picker (same style as elsewhere), groups in page order, instead of the phone's list.
  const pick=document.createElement('button');pick.type='button';pick.className='recipe-bulk-value recipe-bulk-picker ai-group-pick';pick.setAttribute('aria-haspopup','dialog');pick.setAttribute('aria-label','Group for '+(row.meal.name||'recipe'));pick.dataset.value=row.group;pick.textContent=row.group||(row.noSuggestion?'No suggestion':'No group');pick.onclick=()=>chooseBulkValue('Meal group',row.group,()=>[['','No group'],...masterOrderedGroups([...cats]).map(c=>[c,c])],value=>{row.group=value;pick.dataset.value=value;pick.textContent=value||'No group';check.checked=!!value;row.noSuggestion=false;remember()},false,()=>pick,true);check.onchange=()=>{if(check.checked&&!row.group)check.checked=false};row.check=check;
  // v505: trash beside every recipe; deletes right away (Deleted recipes keeps it 30 days).
  const trash=document.createElement('button');trash.type='button';trash.className='iconbtn ai-group-trash';setIconButton(trash,'delete','Delete '+(row.meal.name||'recipe'));trash.onclick=()=>{try{const ids=meals.filter(m=>sharedRecipeIdentity(m)===sharedRecipeIdentity(row.meal)).map(m=>String(m.id));if(deleteRecipesToBin({ids,reason:'cleanup'},{render:false})===false)return;persist();row.deleted=true;label.remove();renderList({readOnly:true})}catch(e){error.textContent='Delete could not be completed: '+e.message}};
  label.append(check,name,pick,trash);list.append(label)}
 const again=document.createElement('button');again.type='button';again.className='ai-group-again';again.textContent='Suggest different groups';
 again.onclick=async()=>{try{if(!localStorage.getItem('mealRotationTidyReturnV1'))localStorage.setItem('mealRotationTidyReturnV1',JSON.stringify({scroll:0,opened:['Unassigned'],at:Date.now()}))}catch(e){}d.close();await groupHistorySettled;sendUnassignedGroupsToAi(tidyUnassignedRecipes(kind),kind)};
 const error=document.createElement('p');error.className='recipe-bulk-error';error.setAttribute('role','status');
 const actions=document.createElement('div');actions.className='meal-unified-actions';const ok=document.createElement('button'),no=document.createElement('button');ok.type=no.type='button';setIconButton(ok,'save','Apply suggested groups');setIconButton(no,'cancel','Cancel suggested groups');
 // v503: X closes everything (no return to Tidy).
 no.onclick=()=>{try{localStorage.removeItem('mealRotationTidyReturnV1')}catch(e){}d.close()};
 ok.onclick=()=>{const chosen=rows.filter(r=>!r.deleted&&r.check.checked&&r.group&&cats.includes(r.group));if(!chosen.length){error.textContent='Tick at least one recipe with a group.';return}
  const before=captureState(),top=history.at(-1),buckets=new Map();for(const r of chosen){if(!buckets.has(r.group))buckets.set(r.group,[]);buckets.get(r.group).push(String(r.meal.id))}
  try{for(const [group,ids]of buckets)if(applyRecipeBulk(ids,{category:group},{render:false})===false)throw Error('The move could not be completed.')}catch(e){restoreState(JSON.parse(before));error.textContent='Moving could not be completed: '+e.message;return}
  while(history.length&&history.at(-1)!==top)history.pop();snapshot(before);persist();remember();d.close();renderList({readOnly:true});
  // Returning to Tidy: the move is one of this visit's changes (X -> Undo changes). Otherwise the Undo toast.
  if(!tidyReopenFromSaved(before))showServingUndoToast(chosen.length+(chosen.length===1?' recipe':' recipes')+' moved to groups')};
 // Tap a name to view the recipe; the checklist comes back as she left it once the recipe (and any editor) closes.
 const viewRecipe=async meal=>{remember();const at=list.scrollTop,kept=new Map(rows.map(r=>[String(r.meal.id),{checked:!!r.check?.checked,group:r.group}]));d.close();await groupHistorySettled;openSavedMealRecipe(meal,null,captureMealEditorOrigin());const tick=()=>{if(editId!==null||recipeViewer||document.getElementById('recipeViewer')||document.querySelector('.ai-group-review')){setTimeout(tick,250);return}openSavedGroupSuggestions(kept,at,kind)};setTimeout(tick,450)};
 d.panel.firstElementChild.classList.add('ai-group-heading');d.panel.firstElementChild.append(ticks);
 actions.append(ok,no);help.append(' ',again);d.panel.append(help,list,error,actions);
 // v505: come back to the same spot after viewing a recipe.
 if(scroll)for(const ms of [0,80,250,500])setTimeout(()=>{if(list.isConnected&&Math.abs(list.scrollTop-scroll)>2)list.scrollTop=scroll},ms);
}
function openTidyMerge(pair,done){
 const d=recipeBulkDialog('Merge into one recipe',null,true);
 const q=document.createElement('p');q.innerHTML='<strong>Which one do you want as your default?</strong>';
 let keep=String(pair[0].id);
 const wrap=document.createElement('div');wrap.className='recipe-delete-reasons tidy-merge-group';wrap.setAttribute('role','radiogroup');wrap.setAttribute('aria-label','Which one do you want as your default?');
 for(const m of pair){const l=document.createElement('label');l.className='recipe-bulk-choice';const r=document.createElement('input');r.type='radio';r.name='tidy-merge-keep';r.value=String(m.id);r.checked=String(m.id)===keep;r.onchange=()=>{keep=r.value};const t=document.createElement('span');t.textContent=(m.name||'Untitled meal')+' · '+tidyMeta(m);l.append(r,t);wrap.append(l)}
 const hint=document.createElement('p');hint.className='muted';hint.textContent='The other one is saved inside it as another version.';
 const error=document.createElement('p');error.className='recipe-bulk-error';error.setAttribute('role','status');
 const actions=document.createElement('div');actions.className='meal-unified-actions';const ok=document.createElement('button'),no=document.createElement('button');ok.type=no.type='button';setIconButton(ok,'save','Merge recipes');setIconButton(no,'cancel','Cancel');no.onclick=()=>d.close();
 // The default stays as the recipe; the other is saved as its other version (the app's existing recipe versions).
 ok.onclick=()=>{try{const other=pair.find(m=>String(m.id)!==keep);mergeRecipesAsVersions(String(other.id),keep)}catch(e){error.textContent=e.message;return}d.close();renderList({readOnly:true});done()};
 actions.append(ok,no);d.panel.append(q,wrap,hint,error,actions);
}
function tidySetInfo(set){
 const norm=s=>String(s||'').toLowerCase().replace(/\s+/g,' ').trim();
 const ings=m=>(Array.isArray(m.ingredients)?m.ingredients:[]).map(x=>norm(typeof x==='string'?x:x?.name||x?.text)).filter(Boolean).sort();
 const steps=m=>{try{return instructionBlocks(m.instructions).filter(b=>b.type!=='heading').map(b=>norm(b.text)).filter(Boolean)}catch(e){return []}};
 const a=set[0],ia=ings(a),sa=steps(a);let sameIng=true,sameSteps=true,diff=0;
 for(const m of set.slice(1)){const im=ings(m),sm=steps(m);if(JSON.stringify(im)!==JSON.stringify(ia)){sameIng=false;const A=new Set(ia),B=new Set(im);diff=Math.max(diff,[...A].filter(x=>!B.has(x)).length+[...B].filter(x=>!A.has(x)).length)}if(JSON.stringify(sm)!==JSON.stringify(sa))sameSteps=false}
 const identical=sameIng&&sameSteps;
 return {identical,hint:identical?'Same ingredients and steps':[sameIng?'':'ingredients differ by '+diff,sameSteps?'':'steps differ'].filter(Boolean).join(' · ')};
}
function openTidyRecipes(state={}){
 const d=recipeBulkDialog('Tidy up recipes',null,true);d.overlay.classList.add('tidy-recipes-dialog');
 // One visit: every Tidy action (delete, merge, not duplicates) is counted so X / Back can offer to undo them together.
 // An edit made to a recipe opened from here starts a new baseline, so Undo changes never reverses those edits.
 const nowState=captureState();let session=state.session;
 if(!session||session.last!==nowState){session={start:nowState,notDup:localStorage.getItem(TIDY_NOT_DUP_KEY),keepNames:localStorage.getItem(TIDY_KEEP_NAMES_KEY),changes:0,last:nowState}}state.session=session;
 const noteChange=()=>{session.changes++;session.last=captureState()};
 const intro=document.createElement('p');intro.className='muted tidy-intro';intro.textContent='Deleting is immediate. Deleted recipes stay in Settings › Deleted recipes for 30 days.';d.panel.append(intro);
 const body=document.createElement('div');body.className='tidy-body';d.panel.append(body);
 const reopen=()=>{const scroll=body.scrollTop;draw();requestAnimationFrame(()=>{body.scrollTop=scroll})};
 const allCopies=ids=>{const keys=new Set(meals.filter(m=>ids.includes(String(m.id))).map(sharedRecipeIdentity));return meals.filter(m=>keys.has(sharedRecipeIdentity(m))).map(m=>String(m.id))};
 const removeOne=m=>{try{if(deleteRecipesToBin({ids:allCopies([String(m.id)]),reason:'cleanup'})===false)return;noteChange();renderList({readOnly:true});reopen()}catch(e){showAppMessage('Delete could not be completed: '+e.message)}};
 const closeNow=()=>d.close(false,true);
 const askUndo=()=>{const c=recipeBulkDialog('Undo the changes you made here?',null,true);const p=document.createElement('p');p.textContent='This puts back everything you deleted, merged or marked in this visit.';const row=document.createElement('div');row.className='meal-unified-actions tidy-undo-actions';
  const undo=document.createElement('button'),keep=document.createElement('button');undo.type=keep.type='button';undo.className=keep.className='recipe-bulk-labeled-action';undo.textContent='Undo changes';keep.textContent='Keep changes';
  keep.onclick=()=>c.close();
  undo.onclick=()=>{try{restoreState(JSON.parse(session.start));if(session.notDup===null)localStorage.removeItem(TIDY_NOT_DUP_KEY);else localStorage.setItem(TIDY_NOT_DUP_KEY,session.notDup);if(session.keepNames===null)localStorage.removeItem(TIDY_KEEP_NAMES_KEY);else localStorage.setItem(TIDY_KEEP_NAMES_KEY,session.keepNames);persist()}catch(e){showAppMessage('Undo could not be completed: '+e.message);return}session.changes=0;c.close();Promise.resolve(groupHistorySettled).then(()=>{closeNow();renderList({readOnly:true})})};
  row.append(undo,keep);c.panel.append(p,row)};
 d.layer.guard=()=>{if(!session.changes)return true;askUndo();return false};
 const openRecipe=async m=>{const keepState={scroll:body.scrollTop,opened:state.opened,session};closeNow();await groupHistorySettled;openSavedMealRecipe(m,null,captureMealEditorOrigin());
  const tick=()=>{if(editId!==null||recipeViewer||document.getElementById('recipeViewer')||document.querySelector('.tidy-recipes-dialog')){setTimeout(tick,250);return}if(showTop||groceryTabActive||aiTabActive||allMealsActive)return;openTidyRecipes(keepState)};setTimeout(tick,450)};
 const row=m=>{const r=document.createElement('div');r.className='unassigned-row tidy-row';r.dataset.mealId=String(m.id);
  const text=document.createElement('div');text.className='tidy-row-text';const name=document.createElement('button');name.type='button';name.className='master-category-meal-name tidy-name';name.textContent=m.name||'Untitled meal';name.onclick=()=>openRecipe(m);
  const meta=document.createElement('small');meta.className='tidy-meta';meta.textContent=tidyMeta(m);text.append(name,meta);
  const trash=document.createElement('button');trash.type='button';trash.className='iconbtn tidy-trash';setIconButton(trash,'delete','Delete '+(m.name||'Untitled meal'));trash.onclick=()=>removeOne(m);r.append(text);
  // Part 2: placeholders (no steps) can be filled in by the AI; the answer fills this same recipe after review.
  if(!tidyStepCount(m)&&typeof sendRecipeFillToAi==='function'&&(typeof aiFeaturesOn!=='function'||aiFeaturesOn())){const fill=document.createElement('button');fill.type='button';fill.className='iconbtn tidy-fill';fill.setAttribute('aria-label','Fill in '+(m.name||'Untitled meal')+' with AI');fill.title='Fill in with AI';fill.innerHTML='<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l1.8 4.7L18.5 9.5l-4.7 1.8L12 16l-1.8-4.7L5.5 9.5l4.7-1.8z"/><path d="M19 15l.8 2.2L22 18l-2.2.8L19 21l-.8-2.2L16 18l2.2-.8z"/></svg>';fill.onclick=async()=>{try{localStorage.setItem('mealRotationTidyReturnV1',JSON.stringify({scroll:body.scrollTop,opened:[...opened],at:Date.now()}))}catch(e){}closeNow();await groupHistorySettled;sendRecipeFillToAi(m)};r.append(fill)}
  r.append(trash);return r};
 const opened=state.opened||(state.opened=new Set());
 const section=(title,help,count)=>{const sec=document.createElement('section');sec.className='tidy-section';const open=opened.has(title);
  const head=document.createElement('button');head.type='button';head.className='tidy-section-head';head.setAttribute('aria-expanded',String(open));const label=document.createElement('span');label.textContent=count===null?title:title+' ('+count+')';const chev=document.createElement('span');chev.className='tidy-chevron';chev.setAttribute('aria-hidden','true');chev.innerHTML='<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m6 9 6 6 6-6"/></svg>';head.append(label,chev);
  const s=document.createElement('div');s.className='tidy-section-body';s.hidden=!open;head.onclick=()=>{const now=s.hidden;s.hidden=!now;head.setAttribute('aria-expanded',String(now));if(now)opened.add(title);else opened.delete(title)};sec.append(head,s);
  if(help){const p=document.createElement('p');p.className='muted tidy-help';p.textContent=help;s.append(p)}
  body.append(sec);return s};
 const draw=()=>{body.replaceChildren();
 const f=tidyFindings();
 if(f.empty.length){const s=section('Empty','No ingredients and no steps.',f.empty.length);const rows=document.createElement('div');rows.className='unassigned-checklist';f.empty.forEach(m=>rows.append(row(m)));s.append(rows)}
 if(f.noSteps.length){const s=section('No steps yet','Ingredients, but no steps.',f.noSteps.length);const rows=document.createElement('div');rows.className='unassigned-checklist';f.noSteps.forEach(m=>rows.append(row(m)));s.append(rows)}
 if(f.duplicates.length){const s=section('Possible duplicates','Identical sets come first. Tap the trash to delete one, or Merge two into one recipe.',f.duplicates.length);
  const sets=f.duplicates.map(set=>({set,...tidySetInfo(set)}));sets.sort((a,b)=>Number(b.identical)-Number(a.identical));
  for(const {set,identical,hint}of sets){const box=document.createElement('div');box.className='tidy-dup-set';
   const tag=document.createElement('div');tag.className='tidy-set-tag';const badge=document.createElement('strong');badge.className='tidy-badge'+(identical?' identical':'');badge.textContent=identical?'Identical':'Similar';const why=document.createElement('small');why.className='tidy-meta';why.textContent=hint;tag.append(badge,why);box.append(tag);
   const rows=document.createElement('div');rows.className='unassigned-checklist';set.forEach(m=>rows.append(row(m)));box.append(rows);
   const acts=document.createElement('div');acts.className='tidy-set-actions';
   if(set.length===2){const merge=document.createElement('button');merge.type='button';merge.className='tidy-set-btn tidy-merge';merge.textContent='Merge';merge.onclick=()=>openTidyMerge(set,()=>{noteChange();reopen()});acts.append(merge)}
   const not=document.createElement('button');not.type='button';not.className='tidy-set-btn tidy-not-dup';not.textContent='Not duplicates';
   not.onclick=()=>{const v=tidyNotDuplicates(),keys=set.map(m=>sharedRecipeIdentity(m));for(let i=0;i<keys.length;i++)for(let j=i+1;j<keys.length;j++)v.add(tidyPairKey(keys[i],keys[j]));try{localStorage.setItem(TIDY_NOT_DUP_KEY,JSON.stringify([...v]))}catch(e){}noteChange();reopen()};
   acts.append(not);box.append(acts);s.append(box)}}
 const kept=tidyKeptNames(),seenNames=new Set(),renames=[];for(const m of meals){if(m._scheduledEditorDraft||m.temporaryMeal)continue;const k=sharedRecipeIdentity(m);if(seenNames.has(k))continue;seenNames.add(k);const sug=tidyNameSuggestion(m.name);if(sug&&!kept.has(k+'|'+m.name))renames.push([m,sug])}renames.sort((a,b)=>String(a[0].name).localeCompare(String(b[0].name)));
 if(renames.length){const s=section('Names to tidy','Rename uses the new name; Keep leaves the name as it is. Tap the pencil to change the new name first.',renames.length);const rows=document.createElement('div');rows.className='unassigned-checklist';
  for(const [m,sug]of renames){const r=document.createElement('div');r.className='unassigned-row tidy-row tidy-name-row';r.dataset.mealId=String(m.id);const text=document.createElement('div');text.className='tidy-row-text';const old=document.createElement('small');old.className='tidy-meta tidy-old-name';old.textContent=m.name;
   // v498: the new name shows in full (wraps); a pencil turns it into a wrapping text box; labeled Rename / Keep buttons.
   let value=sug;const line=document.createElement('div');line.className='tidy-new-line';const shown=document.createElement('span');shown.className='tidy-new-name';shown.textContent=sug;const pen=document.createElement('button');pen.type='button';pen.className='iconbtn tidy-edit-name';setIconButton(pen,'rename','Edit new name for '+m.name);const field=document.createElement('textarea');field.className='tidy-name-field';field.rows=2;field.hidden=true;field.value=sug;field.setAttribute('aria-label','New name for '+m.name);field.oninput=()=>{value=field.value};pen.onclick=()=>{line.hidden=true;field.hidden=false;field.focus();field.setSelectionRange(field.value.length,field.value.length)};line.append(shown,pen);text.append(old,line,field);
   const buttons=document.createElement('div');buttons.className='tidy-name-actions';const ok=document.createElement('button');ok.type='button';ok.className='tidy-set-btn tidy-rename';ok.textContent='Rename';ok.setAttribute('aria-label','Rename '+m.name);ok.onclick=()=>{const name=value.replace(/\s+/g,' ').trim();if(!name||name===m.name)return;try{const before=captureState();assignSharedRecipeFields(m,{name});snapshot(before);persist();noteChange();renderList({readOnly:true});reopen()}catch(e){showAppMessage('Rename could not be completed: '+e.message)}};
   const keep=document.createElement('button');keep.type='button';keep.className='tidy-set-btn tidy-keep-name';keep.textContent='Keep';keep.setAttribute('aria-label','Keep the name '+m.name);keep.onclick=()=>{const v=tidyKeptNames();v.add(sharedRecipeIdentity(m)+'|'+m.name);try{localStorage.setItem(TIDY_KEEP_NAMES_KEY,JSON.stringify([...v]))}catch(e){}noteChange();reopen()};
   buttons.append(ok,keep);text.append(buttons);r.append(text);rows.append(r)}s.append(rows)}
 const unassigned=tidyUnassignedRecipes();
 if(unassigned.length&&cats.length&&typeof sendUnassignedGroupsToAi==='function'&&(typeof aiFeaturesOn!=='function'||aiFeaturesOn())){const s=section('Unassigned','Recipes with no meal group. The AI suggests a group for each; you review them before anything moves.',unassigned.length);const saved=tidyGroupSuggestions(),ready=unassigned.filter(m=>Object.hasOwn(saved,String(m.id))).length,store=()=>{try{localStorage.setItem('mealRotationTidyReturnV1',JSON.stringify({scroll:body.scrollTop,opened:[...opened],at:Date.now()}))}catch(e){}};
  if(ready){const review=document.createElement('button');review.type='button';review.className='tidy-set-btn tidy-sort-ai';review.textContent='Review suggested groups ('+ready+')';review.onclick=async()=>{store();closeNow();await groupHistorySettled;openSavedGroupSuggestions()};s.append(review);
   // v508: with saved suggestions, tapping the Unassigned heading goes straight to Suggested groups.
   const head=s.parentElement?.querySelector('.tidy-section-head');if(head){head.onclick=review.onclick;head.removeAttribute('aria-expanded');head.setAttribute('aria-label','Unassigned: review suggested groups');s.hidden=true;opened.delete('Unassigned')}}
  else{const go=document.createElement('button');go.type='button';go.className='tidy-set-btn tidy-sort-ai';go.textContent='Suggest groups with AI';go.onclick=async()=>{store();closeNow();await groupHistorySettled;sendUnassignedGroupsToAi(unassigned)};s.append(go)}}
 // Group ideas: the AI suggests simpler ways to group everything (view only).
 if(cats.length&&typeof sendRegroupIdeasToAi==='function'&&(typeof aiFeaturesOn!=='function'||aiFeaturesOn())){const s=section('Group ideas','Too many groups for 7 days? Your AI looks at all your recipes and suggests simpler ways to group them. Paste its answer back in Ask AI to save the ideas here; nothing else changes.',null);const ask=document.createElement('button');ask.type='button';ask.className='tidy-set-btn tidy-sort-ai';ask.textContent='Suggest new groups with AI';ask.onclick=async()=>{closeNow();await groupHistorySettled;openGroupIdeasKeep()};s.append(ask);const saved=savedGroupIdeas(),count=saved?parseGroupIdeas(saved.text).length:0;if(count){const view=document.createElement('button');view.type='button';view.className='tidy-set-btn group-ideas-view';view.textContent='See saved ideas ('+count+(count===1?' plan)':' plans)');view.onclick=async()=>{closeNow();await groupHistorySettled;openGroupIdeas()};s.append(view)}}
 if(!f.empty.length&&!f.noSteps.length&&!f.duplicates.length&&!renames.length){const p=document.createElement('p');p.className='tidy-none';p.textContent='Nothing to tidy right now.';body.append(p)}};
 const close=document.createElement('div');close.className='meal-unified-actions';const ok=document.createElement('button'),x=document.createElement('button');ok.type=x.type='button';setIconButton(ok,'save','Done tidying: keep changes');setIconButton(x,'cancel','Close Tidy up recipes');ok.onclick=closeNow;x.onclick=()=>d.close();close.append(ok,x);
 d.panel.append(close);draw();if(state.scroll)requestAnimationFrame(()=>{body.scrollTop=state.scroll});
}
let groupReorderState=null;
function beginGroupReorder(category,draft){
 const state={category,draft,original:masterGroupOrder===null?null:[...masterGroupOrder],initial:currentMasterGroupOrder(),expanded:new Set(masterExpandedCategories),scroll:scrollY};groupReorderState=state;document.body.classList.add('group-reorder-active');
 renderList({readOnly:true});const overlay=document.querySelector('.master-categories');state.finishHistory=trackGroupPopup(overlay,()=>finishGroupReorder(false));
}
function finishGroupReorder(commit){
 const state=groupReorderState;if(!state)return;const next=masterGroupOrder===null?state.initial:[...masterGroupOrder];masterGroupOrder=state.original;groupReorderState=null;
 if(commit&&state.resetDefault){if(!writeMasterGroupOrder(null)){groupReorderState=state;masterGroupOrder=null;return}}else if(commit&&JSON.stringify(next)!==JSON.stringify(state.initial)&&!writeMasterGroupOrder(next)){groupReorderState=state;masterGroupOrder=next;return}
 document.body.classList.remove('group-reorder-active');state.finishHistory?.();masterExpandedCategories.clear();for(const category of state.expanded)masterExpandedCategories.add(category);renderList({readOnly:true});scrollTo({top:state.scroll,behavior:'instant'});
 groupHistorySettled.then(()=>scrollTo({top:state.scroll,behavior:'instant'}));
}
function saveMealGroupSettings(category,name,use,auto=autoMoveGroupOn(category),sides=usesForSides(category)){
 if(!name)throw Error('Enter a group name.');if(name!==category&&cats.some(cat=>cat!==category&&cat.toLocaleLowerCase()===name.toLocaleLowerCase()))throw Error('A group with that name already exists.');
 if(name===category&&use===groupUsesRotation(category)&&auto===autoMoveGroupOn(category)&&sides===usesForSides(category))return;
 if(!use){const assignments=groupRotationAssignments(category);if(assignments.length)throw Error('Remove this group’s weekday assignments before turning off weekly meals. '+assignments.join('; '))}
 const before=JSON.parse(captureState()),storage=recipeBulkBackupAPI.capture(),expandedBefore=new Set(masterExpandedCategories),top=scrollY;recipeBulkBackupAPI.validate(storage);before.autoMoveUndo=autoMoveUndoState();
 try{
  bulkRecipeStorageDraft=new Map(Array.from({length:localStorage.length},(_,i)=>{const key=localStorage.key(i);return [key,localStorage.getItem(key)]}));
  if(name!==category)renameMealGroup(category,name,false,false);
  const values=JSON.parse(localStorage.getItem(GROUP_ROTATION_KEY)||'{}');values[groupIdentity(name,true)]=use;localStorage.setItem(GROUP_ROTATION_KEY,JSON.stringify(values));if(sides!==usesForSides(category)){const sv=JSON.parse(localStorage.getItem(SIDE_GROUPS_KEY)||'{}');sv[groupIdentity(name,true)]=sides;localStorage.setItem(SIDE_GROUPS_KEY,JSON.stringify(sv))}persist();saveActiveMealPlan();setAutoMoveGroup(name,auto);
  const proposed=recipeBulkBackupAPI.capture();recipeBulkBackupAPI.validate(proposed);bulkRecipeStorageDraft=null;recipeBulkBackupAPI.restore(proposed,{id:'group-settings:'+JSON.stringify([category,name,use]),kind:'group-settings',ownerId:null});snapshot(JSON.stringify(before));renderList({readOnly:true});
 }catch(error){masterExpandedCategories.clear();for(const group of expandedBefore)masterExpandedCategories.add(group);bulkRecipeStorageDraft=new Map(Object.entries(storage));try{restoreState(before);scrollTo({top,behavior:'instant'})}finally{bulkRecipeStorageDraft=null}throw error}finally{bulkRecipeStorageDraft=null}
}
// Independent display choice for Meal Groups; never changes the active meal-plan tab.
function masterDisplayPlan(){return mealPlans.find(p=>p.id===activePlanId)}
function masterDisplayCategories(day){const plan=masterDisplayPlan();const raw=plan?.id===activePlanId?weekdayCategories[day]:plan?.weekdayCategories?.[day];const alternating=Object.values(plan?.alternatingGroupsV1||{}).filter(seq=>seq.day===day).flatMap(seq=>(seq.groups||[]).map(id=>sequenceGroup(id)));return [...new Set([...(Array.isArray(raw)?raw:[raw]),...alternating].filter(c=>typeof c==='string'&&cats.includes(c)))];}
// v581: Meal Groups shows every group's days from ALL meal tabs (not just the selected one) and sorts weekly groups by day: Every-day groups first, then by first day, more days first.
function planDayCategories(plan,day){const raw=plan?.id===activePlanId?weekdayCategories[day]:plan?.weekdayCategories?.[day];const alternating=Object.values(plan?.alternatingGroupsV1||{}).filter(seq=>seq.day===day).flatMap(seq=>(seq.groups||[]).map(id=>sequenceGroup(id)));return [...new Set([...(Array.isArray(raw)?raw:[raw]),...alternating].filter(c=>typeof c==='string'&&cats.includes(c)))]}
function masterDisplayCategoriesAll(day){const active=mealPlans.find(p=>p.id===activePlanId);/* v609: with meal tabs off only the visible meal counts, so a hidden tab's days no longer show as chips */return [...new Set([active,...(showMealPlanTabs?mealPlans.filter(p=>p!==active):[])].filter(Boolean).flatMap(plan=>planDayCategories(plan,day)))]}
function weekdayAssignedGroups(candidates){const days=orderedDays(),info=new Map();days.forEach((day,index)=>{for(const c of masterDisplayCategoriesAll(day)){if(!candidates.includes(c))continue;const i=info.get(c)||{first:index,count:0};i.count++;info.set(c,i)}});return [...info.keys()].sort((a,b)=>{const x=info.get(a),y=info.get(b),ex=x.count===days.length,ey=y.count===days.length;return (ey-ex)||(x.first-y.first)||(y.count-x.count)||(candidates.indexOf(a)-candidates.indexOf(b))})}
function groupHomePlan(category){const has=plan=>orderedDays().some(day=>planDayCategories(plan,day).includes(category));const active=mealPlans.find(p=>p.id===activePlanId);return active&&has(active)?active:mealPlans.find(has)||active}
function masterDisplayOrder(){const assigned=weekdayAssignedGroups(cats);return [...assigned,...cats.filter(c=>!assigned.includes(c))];}
// Part 2c: an active group wears the same weekday colors as its cards on the Meals page (split stripe when it spans days).
// One color per group (user, 2026-11-19 design): derived from the active plan, nothing saved. Each group takes the color of its first assigned day (in display order); if another group already holds it, the next unused weekday color is used. Weekend (Sat + Sun) is one teal on both days.
function masterGroupDisplayOrder(){
 const {scheduledEntries}=scheduledRecipeHighlights(null,{activePlanBadgesOnly:true}),active=new Set(scheduledEntries.map(entry=>entryDisplayGroup(entry)||entry.cat));
 for(const entry of scheduledEntries)for(const id of (Array.isArray(entry.meal.linkedMealIds)?entry.meal.linkedMealIds:[])){const linked=meals.find(m=>String(m.id)===String(id));if(linked&&cats.includes(linked.cat))active.add(linked.cat)}
 const base=masterDisplayOrder(),automatic=[...base.filter(c=>active.has(c)),...base.filter(c=>!active.has(c))],manual=masterOrderedGroups(automatic),dayAssigned=[];
 dayAssigned.push(...weekdayAssignedGroups(manual));
 // 2026-11-25: groups with a weekday always lead in weekday order (so Reset group order and the list agree); the saved manual order only orders the rest.
 return [...dayAssigned,...manual.filter(c=>!dayAssigned.includes(c))];
}
// Group colors (user design, 2026-11-22): only groups showing on a card in the displayed week get a color; a group keeps one color all week. Order of choice: its remembered color, the color of its first day, then any free color. The Next week preview is read-only; memory is saved only from the current week.
// The group shown for a card is the group of the meal on it (a slot can hold a meal from another group); empty and day-level cards have none.
function entryDisplayGroup(entry){const cat=entry.cat;if(!cat||cat==='@day')return null;const own=entry.meal&&entry.linkedTo==null&&cats.includes(entry.meal.cat)?entry.meal.cat:null;return own||(cats.includes(cat)?cat:null)}
// Colors belong to weekdays (colorForDay). A group shows one dot per assigned day, in that day's color.
function groupDayColors(category){return orderedDays().filter(day=>masterDisplayCategories(day).includes(category)).map(colorForDay)}
function colorForGroup(category){return groupDayColors(category)[0]||null}
function fillGroupDaysLine(line,days){
 line.textContent='';/* v579: all 7 days read 'Every day'; 3-6 days use two letters (Mo Tu We...) */if(days.length===7){const item=document.createElement('span');item.className='group-day-abbr group-day-every';item.textContent='Every day';line.append(item);return}
 /* v605: chips share one right-aligned row beside the name and wrap onto a second row only when they do not fit (CSS) */
 const rows=[days];line.classList.toggle('group-days-two',rows.length===2);
 rows.forEach(rowDays=>{let target=line;if(rows.length===2){target=document.createElement('span');target.className='group-day-row';line.append(target)}
  rowDays.forEach((abbr,index)=>{const full=orderedDays().find(day=>String(day).slice(0,3)===abbr),item=document.createElement('span');item.className='group-day-abbr';item.textContent=abbr;/* v601: always three letters */if(full)item.style.background=colorForDay(full);target.append(item);if(index<rowDays.length-1)target.append(document.createTextNode(' '))})});
}
function groupDayAbbreviations(category){return orderedDays().filter(d=>masterDisplayCategoriesAll(d).includes(category)).map(d=>String(d).slice(0,3))}
// Tapping a group's weekday pills opens this picker (same look as the day's "Choose meal groups" popup). Each changed day goes through applyDayGroupSequence, so Undo/Redo and rotation rules match Settings.
function openGroupWeekdayPicker(category){
 const gid=groupIdentity(category,true),days=orderedDays(),before=new Set(days.filter(d=>masterDisplayCategoriesAll(d).includes(category))),picked=new Set(before);/* v603: the chips show every meal tab's days, so the picker starts from the same days (a day on another tab no longer looks unchecked) */
 const d=recipeBulkDialog('Choose '+category+'’s weekdays',null,true),body=document.createElement('div');body.className='recurring-group-choices';
 const hint=document.createElement('p');hint.className='muted';hint.textContent='Pick the days this group is scheduled. Leave everything unchecked to take it off the weekly schedule.';d.panel.append(hint,body);dismissibleTip(d.panel,hint,'group-schedule-days');
 for(const day of days){const row=document.createElement('div');row.className='recurring-group-row';const label=document.createElement('label'),check=document.createElement('input'),text=document.createElement('span');check.type='checkbox';check.checked=picked.has(day);check.setAttribute('aria-label',day);text.textContent=day;check.onchange=()=>{if(check.checked)picked.add(day);else picked.delete(day)};label.append(check,text);row.append(label);body.append(row)}
 const error=document.createElement('p');error.className='recipe-bulk-error';error.setAttribute('role','status');
 const actions=document.createElement('div');actions.className='meal-unified-actions';const save=document.createElement('button'),cancel=document.createElement('button');save.type=cancel.type='button';setIconButton(save,'save','Save weekdays');setIconButton(cancel,'cancel','Cancel weekdays');cancel.onclick=d.close;
 save.onclick=()=>{const homeId=activePlanId;try{for(const day of days){if(picked.has(day)===before.has(day))continue;/* v603: checking adds to this tab; unchecking removes the group from every meal tab that has it that day */const targets=picked.has(day)?[mealPlans.find(p=>p.id===homeId)]:mealPlans.filter(p=>planDayCategories(p,day).includes(category));for(const target of targets){if(target.id!==activePlanId)loadMealPlan(target.id,false);const plan=mealPlans.find(p=>p.id===activePlanId),seq=Object.values(plan.alternatingGroupsV1||{}).find(s=>s.day===day),ids=seq?[...seq.groups]:getDayCategories(day).map(c=>groupIdentity(c,true));applyDayGroupSequence(day,picked.has(day)?[...ids,gid]:ids.filter(id=>id!==gid))}}if(activePlanId!==homeId)loadMealPlan(homeId,false);d.close();renderTabs();renderList({readOnly:true})}catch(e){if(activePlanId!==homeId)loadMealPlan(homeId,false);error.textContent=e.message}};
 actions.append(save,cancel);d.panel.append(error,actions);
}
function masterDisplayColor(category){return colorForGroup(category)||'#ffffff'}

let masterReorderCategory=null;
function shiftMasterCategory(category,dir){
 const at=cats.indexOf(category),next=at+dir;
 if(at<0||next<0||next>=cats.length)return;
 snapshot();[cats[at],cats[next]]=[cats[next],cats[at]];
 persist();renderList();
}
 // Consistent meal-name gestures in My Meal Plan and Meal Groups.
let recipeBulkBackupAPI=null;
let recipeBulkMode=false,recipeBulkIds=new Set(),recipeBulkFocus=null,recipeBulkSourceGroup=null,recipeBulkFilter=null,recipeBulkSuppress=null,recipeBulkBusy=false,recipeOrganizeKind='select';
let recipeBulkSubgroup=null;
function bulkRecipeSelected(){return meals.filter(m=>recipeBulkIds.has(String(m.id)))}
function bulkRecipeRender(options){const top=window.scrollY;renderList(options);window.scrollTo({top,behavior:'instant'});requestAnimationFrame(()=>window.scrollTo({top,behavior:'instant'}))}
// v597: Pause / Resume the selected meals (same move as each row's arrow, many at once). Paused meals are not pinned.
async function pauseResumeBulkSelected(){
 const picked=bulkRecipeSelected();if(!picked.length||recipeBulkBusy)return;const pausing=recipeBulkSubgroup!=='up-next',ids=picked.map(m=>String(m.id)),group=recipeBulkSourceGroup;
 if(!pausing&&!await confirmRegularsMove(picked))return;
 try{applyRecipeBulk(ids,{status:pausing?'up-next':'rotation'},{...(pausing?{}:{promoteQueue:true}),render:false})}catch(error){await showAppMessage('Meals could not be '+(pausing?'paused':'resumed')+'. '+error.message);return}
 endRecipeBulk(false);if(group)setMasterRecipeSectionOpen(group,pausing?'up-next':'rotation',true);bulkRecipeRender({readOnly:true});
}
async function deleteBulkSelectedRecipes(){
 const ids=bulkRecipeSelected().map(m=>String(m.id));if(!ids.length||recipeBulkBusy)return;
 const choice=await confirmDeleteRecipes(selectedSharedRecipeIds(ids));if(!choice)return;
 try{deleteRecipesToBin(choice,{render:false})}catch(e){await showAppMessage('Delete could not be completed: '+e.message);return}
 // Stay in this selection mode, same open group, same scroll, nothing selected.
 endRecipeBulk(false);bulkRecipeRender({readOnly:true});
}
function clearRecipeBulkSelection(){recipeBulkIds.clear();recipeBulkSourceGroup=null;recipeBulkFilter=null;recipeBulkSuppress=null;recipeBulkSubgroup=null}
function selectRecipeBulkFromGroup(meal,group,checked=true){
 if(typeof group!=='string'||meal.cat!==group||recipeBulkSourceGroup!==null&&recipeBulkSourceGroup!==group)return false;const subgroup=bulkRecipeSubgroup(meal);if(recipeBulkSubgroup!==null&&recipeBulkSubgroup!==subgroup)return false;if(checked&&recipeBulkSubgroup===null)recipeBulkSubgroup=subgroup;
 if(checked){if(!recipeBulkIds.size)recipeBulkSourceGroup=group;recipeBulkIds.add(String(meal.id))}else recipeBulkIds.delete(String(meal.id));
 return true;
}
function beginRecipeBulkGroup(group,meal=null,subgroup=null,kind='select'){
 if(showTop||editId!==null||recipeViewer||recipeBulkBusy||recipeBulkMode&&recipeBulkSourceGroup!==group)return;
 const top=scrollY;if(!recipeBulkMode){clearRecipeBulkSelection();recipeBulkSourceGroup=group;recipeBulkMode=true;recipeOrganizeKind=meal?'select':kind;recipeBulkSubgroup=meal?bulkRecipeSubgroup(meal):subgroup||(groupUsesRotation(group)?null:'all');if(meal)selectRecipeBulkFromGroup(meal,group)}
 recipeBulkFocus={cat:group,rotation:meal?!!meal.rotation:subgroup?subgroup==='rotation':true};recipeBulkSuppress=meal?String(meal.id):null;if(!meal)expandedGroupRecipe=null;beginGroupSelectionHistory();masterExpandedCategories.add(group);bulkRecipeRender({readOnly:true});if(!meal)requestAnimationFrame(()=>{const card=[...document.querySelectorAll('.master-category-card')].find(card=>card.dataset.category===group);if(card){const inset=parseFloat(getComputedStyle(card.querySelector('.master-category-header')).top)||0;scrollTo({top:Math.max(0,scrollY+card.getBoundingClientRect().top-inset),behavior:'instant'})}});
}
function beginRecipeBulk(meal,group){if(meal)beginRecipeBulkGroup(group,meal)}
/* v658: with meals ticked, tapping any muted control (subgroup +, sort, Explore, title-bar search/add/more, open-card actions) asks first; yes clears the ticks and carries on with the tapped action */
/* v662: center the pinned/unpinned line between the two meals it separates (rows differ in height, so measure) */
function centerPinLines(){for(const row of document.querySelectorAll('.master-category-meal.pin-divider-above')){const prev=row.previousElementSibling;if(!prev||!prev.classList.contains('master-category-meal')||!row.getClientRects().length)continue;row.style.paddingTop='';row.style.marginTop='';const edge=(el,fn)=>{let v=null;for(const n of el.querySelectorAll('*')){const r=n.getBoundingClientRect();if(!r.width||!r.height)continue;v=v===null?fn(r):(fn===top?Math.min(v,fn(r)):Math.max(v,fn(r)))}return v},top=r=>r.top,bottom=r=>r.bottom;const prevBottom=edge(prev,bottom),curTop=edge(row,top),line=row.getBoundingClientRect().top;if(prevBottom===null||curTop===null)continue;const above=line-prevBottom,below=curTop-line-(parseFloat(getComputedStyle(row).borderTopWidth)||1);if(above>below+1)row.style.paddingTop=(parseFloat(getComputedStyle(row).paddingTop)+(above-below))+'px';else if(below>above+1)row.style.marginTop=(below-above)+'px'}}
{let pinRaf=0;const queue=()=>{cancelAnimationFrame(pinRaf);pinRaf=requestAnimationFrame(()=>{try{centerPinLines()}catch(e){}})};new MutationObserver(queue).observe(document.body,{childList:true,subtree:true,attributes:true,attributeFilter:['class','hidden']});window.addEventListener('resize',queue)}
let selectionBypass=false;
/* v660: while meals are ticked. ABOVE the line (title icons, search, +, more): clear and run the action (ask first at 3+ ticks). BELOW the line (section buttons, Explore, AI ideas, card actions): only end the selection, do not run the action (ask first at 3+). Name, heart, pin, "!", AI marker, chevron and checkbox never clear. */
const SELECTION_ABOVE='.master-categories-heading .iconbtn,.tab-actions .iconbtn',SELECTION_BELOW='.master-add-group,[aria-label="Manage recipe labels"],.master-category-header .group-organize,.master-category-header .group-settings,.master-category-header button[aria-label="Add meal"],.group-section-organize,.master-explore-section,.group-ai-ideas,.group-inline-panel button,.group-inline-panel a,.group-row-actions button,.group-row-actions a';
document.addEventListener('click',async e=>{if(selectionBypass||!recipeBulkMode||recipeOrganizeKind!=='select'||!recipeBulkIds.size)return;if(e.target.closest('.group-recipe-toggle,.recipe-bulk-check,.recipe-up-next-star,.recipe-personal-icon,.needs-tweaking-icon,.ai-new-marker,.master-category-meal-name'))return;const above=e.target.closest(SELECTION_ABOVE),below=!above&&e.target.closest(SELECTION_BELOW);if(!above&&!below)return;e.preventDefault();e.stopPropagation();e.stopImmediatePropagation();const target=e.target.closest('button,a,[role=button],label,summary')||above||below,aboveAll=[...document.querySelectorAll(SELECTION_ABOVE)],aboveIndex=aboveAll.indexOf(target.closest(SELECTION_ABOVE)||target);if(recipeBulkIds.size>=3&&await appDialog('Clear your selection?',null,'yesno')!==true)return;if(below){const y=scrollY;endRecipeBulk(true);scrollTo(0,y);return}endRecipeBulk(true);/* v660: redraw first (the unticked boxes come back), then run the action once history has settled (v662: never wait forever, and re-find the button if the redraw rebuilt it) */await Promise.race([groupHistorySettled,new Promise(r=>setTimeout(r,500))]);const live=target.isConnected?target:(target.id&&document.getElementById(target.id))||[...document.querySelectorAll(SELECTION_ABOVE)][aboveIndex]||target;selectionBypass=true;try{live.click()}finally{selectionBypass=false}},true);
function endRecipeBulk(render=true){recipeBulkMode=false;recipeOrganizeKind='select';document.body.classList.remove('recipe-organize-left');endGroupSelectionHistory();clearRecipeBulkSelection();recipeBulkFocus=null;document.body.classList.remove('recipe-bulk-select');document.getElementById('recipeBulkToolbar')?.remove();document.querySelectorAll('.recipe-bulk-check,.recipe-group-selection,.organize-drag-handle').forEach(el=>el.remove());if(render&&!showTop&&editId===null)bulkRecipeRender()}
function toggleRecipeBulk(meal,checked=null,group){const prior=recipeBulkSubgroup;selectRecipeBulkFromGroup(meal,group,checked??!recipeBulkIds.has(String(meal.id)));if(recipeOrganizeKind==='select'&&!recipeBulkIds.size){keepRowInPlace(mealRowSelector(meal),()=>endRecipeBulk());return}/* v652: nothing ticked = no bar */if(prior===null&&recipeBulkSubgroup!==null)bulkRecipeRender({readOnly:true});else updateRecipeBulkUI()}
function bindRecipeBulkRow(row,meal){
 let hold=null,start=null;const stop=()=>{clearTimeout(hold);hold=null;start=null};
 row.addEventListener('pointerdown',e=>{if(recipeBulkMode){if(e.target.closest('.organize-drag-handle,.organize-row-status,.organize-row-delete'))return;recipeBulkSuppress=null;e.stopImmediatePropagation();return}if(recipeStatus(meal)==='up-next'&&groupUsesRotation(meal.cat)||row.dataset.upNextStar!==undefined&&!groupUsesRotation(meal.cat))return;if(e.pointerType==='mouse'&&e.button!==0||e.target.closest('button,input,a,select'))return;start={x:e.clientX,y:e.clientY};hold=setTimeout(()=>{if(start)beginRecipeBulk(meal,row.closest('.master-category-card')?.dataset.category)},550)},{capture:true});
 row.addEventListener('pointermove',e=>{if(start&&Math.hypot(e.clientX-start.x,e.clientY-start.y)>10)stop()});for(const event of ['pointerup','pointercancel','pointerleave'])row.addEventListener(event,stop);
 row.addEventListener('click',e=>{if(!recipeBulkMode||e.target.closest('.organize-drag-handle,.organize-row-status,.organize-row-delete'))return;if(e.target.closest('.group-recipe-toggle'))return;/* v655: the chevron of a ticked open card closes it; it does not untick */if(recipeOrganizeKind!=='select'){e.preventDefault();e.stopImmediatePropagation();return}if(recipeBulkSuppress!==null){recipeBulkSuppress=null;e.preventDefault();e.stopImmediatePropagation();return}if(e.target.closest('.recipe-bulk-check'))return;if(e.target.closest('.ai-new-marker,.recipe-up-next-star,.recipe-personal-icon,.needs-tweaking-icon'))return;/* v660: sparkle, pin, heart and "!" do their own thing and keep the ticks */if(e.target.closest('.master-category-meal-name')){/* v659: tapping a name while selecting opens that recipe; the ticks stay */e.preventDefault();e.stopImmediatePropagation();openSavedMealRecipe(meal,null,captureMealEditorOrigin());return}e.preventDefault();e.stopImmediatePropagation();toggleRecipeBulk(meal,null,row.closest('.master-category-card')?.dataset.category)},{capture:true});
}
function eligibleBulkRecipes(){
 if(recipeBulkSourceGroup===null||recipeBulkSubgroup===null)return [];const unique=new Map();for(const meal of meals){if(meal.cat!==recipeBulkSourceGroup||bulkRecipeSubgroup(meal)!==recipeBulkSubgroup||recipeBulkFilter?.query&&!mealMatchesSearch(meal,recipeBulkFilter.query)||recipeBulkFilter?.groups.length&&!recipeBulkFilter.groups.includes(meal.cat))continue;const key=meal.linkGroup||'recipe:'+meal.id;if(!unique.has(key))unique.set(key,meal)}return [...unique.values()];
}
function selectExpandedBulkRecipes(){for(const meal of eligibleBulkRecipes())selectRecipeBulkFromGroup(meal,recipeBulkSourceGroup);updateRecipeBulkUI()}
function updateRecipeBulkUI(){
 if(!recipeBulkMode)return;if(recipeBulkSourceGroup&&!cats.includes(recipeBulkSourceGroup)){endRecipeBulk(false);return}for(const id of recipeBulkIds)if(!meals.some(m=>String(m.id)===id))recipeBulkIds.delete(id);document.body.classList.add('recipe-bulk-select');document.body.classList.toggle('recipe-organize-left',recipeOrganizeKind!=='select');for(const button of document.querySelectorAll('.master-category-header .iconbtn,.master-add-group,[aria-label="Manage recipe labels"]'))button.disabled=recipeOrganizeKind!=='select';/* v662: while just selecting these stay tappable - a tap ends the selection */
 for(const row of document.querySelectorAll('.master-category-meal[data-meal-id]')){const meal=meals.find(m=>String(m.id)===row.dataset.mealId);if(!meal)continue;const allowed=row.closest('.master-category-card')?.dataset.category===recipeBulkSourceGroup&&(recipeBulkSubgroup===null||bulkRecipeSubgroup(meal)===recipeBulkSubgroup);row.querySelector('.recipe-bulk-check')?.remove();row.classList.toggle('recipe-bulk-other-group',!allowed);if(recipeOrganizeKind!=='select'&&(allowed||recipeOrganizeKind!=='reorder'))continue;/* v653: other sections keep a greyed box while reordering */const label=document.createElement('label');label.className='recipe-bulk-check';const check=document.createElement('input');check.type='checkbox';check.className='check';check.setAttribute('aria-label','Select '+(meal.name||'Untitled meal'));check.checked=recipeBulkIds.has(String(meal.id));check.disabled=!allowed;/* v652: other sections keep a greyed box so nothing shifts */check.onchange=()=>toggleRecipeBulk(meal,check.checked,row.closest('.master-category-card')?.dataset.category);label.append(check);row.prepend(label)}
 if(recipeOrganizeKind!=='select'){document.getElementById('recipeBulkToolbar')?.remove();updateRecipeBulkSelectionHeader();return}let bar=document.getElementById('recipeBulkToolbar');if(!bar){bar=document.createElement('section');bar.id='recipeBulkToolbar';bar.setAttribute('aria-label','Selected recipes');bar.dataset.recipeEditDraft='';const count=document.createElement('div');count.className='recipe-bulk-count';count.setAttribute('role','status');bar.append(count);const actions=document.createElement('div');actions.className='recipe-bulk-actions';for(const [kind,label,action]of [...(recipeOrganizeKind==='select'?[['move','Move',openRecipeBulkGroups],...(recipeBulkSourceGroup&&groupUsesRotation(recipeBulkSourceGroup)?[[recipeBulkSubgroup==='up-next'?'play':'pause',recipeBulkSubgroup==='up-next'?'Resume':'Pause',pauseResumeBulkSelected]]:[]),['delete','Delete',deleteBulkSelectedRecipes]]:[]),['cancel','Done',()=>{const id=[...recipeBulkIds][0];keepRowInPlace(id?mealRowSelector({id}):'.master-category-card[data-category="'+CSS.escape(recipeBulkSourceGroup||'')+'"] .master-category-header',()=>endRecipeBulk())}]]){const b=document.createElement('button');b.type='button';setIconButton(b,kind,label);const text=document.createElement('span');text.textContent=label;b.append(text);b.classList.add('recipe-bulk-labeled-action');b.dataset.needsSelection=String(label!=='Done');b.onclick=action;actions.append(b)}bar.append(actions);document.body.append(bar)}
 alignRowChecks();bar.querySelector('.recipe-bulk-count').textContent=recipeOrganizeKind!=='select'?organizeModeTitle():'';{/* v597: Pause/Resume follows the section being selected */const pr=bar.querySelector('.recipe-bulk-actions button[aria-label="Pause"],.recipe-bulk-actions button[aria-label="Resume"]');if(pr){const resume=recipeBulkSubgroup==='up-next';setIconButton(pr,resume?'play':'pause',resume?'Resume':'Pause');const t=document.createElement('span');t.textContent=resume?'Resume':'Pause';pr.append(t)}}for(const b of bar.querySelectorAll('button[data-needs-selection="true"]'))b.disabled=!recipeBulkIds.size||recipeBulkBusy;updateRecipeBulkSelectionHeader();
}
function groupsLayoutPref(){try{return localStorage.getItem('mealRotationGroupsLayoutV1')==='two'?'two':'compact'}catch(e){return 'compact'}}
function bulkRecipeSubgroup(meal){return meal.cat&&groupUsesRotation(meal.cat)?recipeStatus(meal):'all'}
function grocerySelectionIcon(checked){return checked?'<svg viewBox="0 0 24 24"><rect x="3" y="3" width="18" height="18" rx="3"/><path d="m7 12 3 3 7-7"/></svg>':'<svg viewBox="0 0 24 24"><rect x="3" y="3" width="18" height="18" rx="3"/><path d="M7 12h10"/></svg>'}
function updateRecipeBulkSelectionHeader(){
 document.querySelectorAll('.recipe-group-selection').forEach(el=>el.remove());return;/* v653: no select-all / deselect-all (her call) */const card=[...document.querySelectorAll('.master-category-card')].find(el=>el.dataset.category===recipeBulkSourceGroup);if(!card)return;
 const row=document.createElement('div');row.className='recipe-group-selection';const subHead=recipeBulkSubgroup&&recipeBulkSubgroup!=='all'?card.querySelector('.master-recipe-section[data-recipe-section="'+recipeBulkSubgroup+'"]>.master-category-group-head'):null;if(subHead)row.classList.add('recipe-group-selection-inline');
 for(const checked of [false,true]){/* v652: select-all stays where the section's select-all icon was */const button=document.createElement('button');button.type='button';button.className='iconbtn top-action-icon';button.innerHTML=grocerySelectionIcon(checked);button.title=checked?'Select all':'Deselect all';button.setAttribute('aria-label',button.title);bindGroupControlLabel(button);button.disabled=recipeBulkBusy||(checked?!eligibleBulkRecipes().some(meal=>!recipeBulkIds.has(String(meal.id))):!recipeBulkIds.size);button.onclick=()=>{if(checked)selectExpandedBulkRecipes();else{const head=button.closest('.master-category-group-head,.master-category-header');const sel=head?.closest('[data-recipe-section]')?'.master-category-card[data-category="'+CSS.escape(recipeBulkSourceGroup)+'"] [data-recipe-section="'+head.closest('[data-recipe-section]').dataset.recipeSection+'"] .master-category-group-head':'.master-category-card[data-category="'+CSS.escape(recipeBulkSourceGroup)+'"] .master-category-header';keepRowInPlace(sel,()=>endRecipeBulk())}};row.append(button)}if(subHead)subHead.append(row);else card.querySelector('.master-category-header').after(row);
}
function openRecipeBulkGroups(){
 const ids=bulkRecipeSelected().map(m=>String(m.id));if(!ids.length)return;
 try{chooseBulkGroups(null,change=>{if(bulkGroupChangePending(ids,change)){const note=bulkGroupOutcomeText(ids,change);applyRecipeBulk(ids,{}, {bulkGroups:change});showBriefNotice(note);endRecipeBulk()}})}catch(err){/* v655: never fail silently */showBriefNotice('Move could not open: '+(err&&err.message||err))}
}
/* v654: the one-time "touch and hold" tip is gone (Manual reorder is in the Sort menu) */
/* v652: the checkbox sits level with the name line (like the pin and chevron), one line or several */
/* v663: scrolling up reveals a slim bar with Undo, Redo, Settings and Help so they are never a long scroll away */
(function(){const ids=['undo','redo','settings','help'];let bar=null,lastY=window.scrollY,shown=false;
function build(){if(bar&&bar.isConnected)return bar;bar=document.createElement('div');bar.id='topQuickBar';bar.setAttribute('role','toolbar');bar.setAttribute('aria-label','Quick actions');for(const id of ids){const b=document.createElement('button');b.type='button';b.className='iconbtn';b.dataset.quick=id;b.onclick=()=>{const real=document.getElementById(id);if(real&&!real.disabled)real.click()};bar.append(b)}document.body.append(bar);return bar}
function sync(){const el=build();for(const b of el.children){const real=document.getElementById(b.dataset.quick);if(!real)continue;b.innerHTML=real.innerHTML;b.title=real.title||'';b.setAttribute('aria-label',real.getAttribute('aria-label')||real.title||'');b.disabled=real.disabled}}
function hide(){if(bar)bar.classList.remove('show');shown=false}
function update(){const y=window.scrollY,up=y<lastY-4,down=y>lastY+4;if(up||down)lastY=y;const real=document.getElementById('undo');if(!real||document.querySelector('#recipeViewer,#save,.editor,[role=dialog]')||document.body.classList.contains('group-reorder-active')||real.getBoundingClientRect().bottom>=0){hide();return}if(up&&!shown){sync();build().classList.add('show');shown=true}else if(down&&shown)hide()}
window.addEventListener('scroll',update,{passive:true})})();
function alignRowChecks(){alignRowChecksOnce();setTimeout(alignRowChecksOnce,250)/* v746: run again once the row icons have settled */}
function alignRowChecksOnce(){requestAnimationFrame(()=>{/* v653: a name reserves only the room its own right-side icons take (plus the heart's room on rows that show one when open), so names wrap less and the same open or closed */for(const line of document.querySelectorAll('.master-categories .master-category-meal .shared-meal-name-line')){const acts=line.querySelector(':scope>.group-row-actions');if(!acts||getComputedStyle(acts).position!=='absolute')continue;const row=line.closest('.master-category-meal'),heart=acts.querySelector('.group-title-heart,.recipe-up-next-star'),gap=parseFloat(getComputedStyle(acts).columnGap)||0,kids=[...acts.children].filter(k=>k.getClientRects().length),used=kids.reduce((s,k)=>s+k.getBoundingClientRect().width,0)+gap*Math.max(0,kids.length-1)+0;line.style.setProperty('padding-right',Math.ceil(used)+6+'px','important')}
 for(const row of document.querySelectorAll('.master-categories .master-category-meal[data-up-next-star]'))alignUpNextPin(row);
 for(const box of document.querySelectorAll('.master-categories .master-category-meal>.recipe-bulk-check,.master-categories .master-category-meal>.organize-drag-handle')){const line=box.parentElement.querySelector('.shared-meal-name-line');if(!line)continue;const l=line.getBoundingClientRect();if(!l.height)continue;box.style.marginTop='0px';const b=box.getBoundingClientRect();let mid=l.top+l.height/2;{/* v654: line up with the FIRST line of the name */const nm=line.querySelector('.master-category-meal-name');if(nm){const rg=document.createRange();rg.selectNodeContents(nm);const r0=[...rg.getClientRects()].find(r=>r.height>0);if(r0){mid=r0.top+r0.height/2;if([...rg.getClientRects()].some(r=>r.height>0&&r.top>r0.top+r0.height/2)){const cv=box.parentElement.querySelector('.group-row-actions .group-recipe-toggle svg,.group-row-actions .iconbtn svg');const cr=cv&&cv.getBoundingClientRect();if(cr&&cr.height)mid=cr.top+cr.height/2;else mid+=3}/* v746: a wrapped name's checkbox lines up with the chevron itself (measured), not a fixed offset */}}}box.style.marginTop=Math.round(mid-(b.top+b.height/2))+'px'}})}
/* v652 (item 22): every meal in a group section has a light checkbox; ticking one starts selection (bottom bar). */
function appendRowSelectCheck(row,meal,category,hidden=false){const box=document.createElement('label');box.className='recipe-bulk-check row-select-check';const cb=document.createElement('input');cb.type='checkbox';cb.className='check';cb.setAttribute('aria-label','Select '+(meal.name||'Untitled meal'));cb.onchange=()=>{if(cb.checked)keepRowInPlace(mealRowSelector(meal),()=>beginRecipeBulk(meal,category))};for(const ev of ['pointerdown','touchstart'])box.addEventListener(ev,e=>e.stopPropagation());box.append(cb);if(hidden){/* an open card keeps the space, so nothing shifts */box.style.visibility='hidden';cb.disabled=true;cb.tabIndex=-1}row.prepend(box);row.classList.add('has-row-check')}
function rowSelectAllButton(category,list,label,header=false){const button=document.createElement('button');button.type='button';button.className='iconbtn group-organize '+(header?'group-header-select':'group-section-organize group-section-select');button.innerHTML=grocerySelectionIcon(true);button.title='Select all';button.setAttribute('aria-label','Select all '+label+' meals');if(header)bindGroupControlLabel(button);button.onclick=e=>{e.preventDefault();e.stopPropagation();const first=list.find(m=>!m.temporaryMeal&&!m._scheduledEditorDraft);if(!first)return;keepRowInPlace(mealRowSelector(first),()=>{beginRecipeBulk(first,category);if(recipeBulkMode)selectExpandedBulkRecipes()})};return button}
/* v652: starting or ending selection re-draws the page; keep the row she touched where it was */
function mealRowSelector(meal){return '.master-categories .master-category-meal[data-meal-id="'+CSS.escape(String(meal.id))+'"]'}
function keepRowInPlace(selector,action){const el=document.querySelector(selector),top=el?el.getBoundingClientRect().top:null,height=document.querySelector('.master-categories')?.offsetHeight||0;action();if(top===null)return;{/* a shorter page (Explore hidden) must not pull the row down */const wrap=document.querySelector('.master-categories');if(wrap&&height&&wrap.offsetHeight<height)wrap.style.minHeight=height+'px'}const fix=()=>{const now=document.querySelector(selector);if(now){const d=now.getBoundingClientRect().top-top;if(Math.abs(d)>1)scrollBy({top:d,behavior:'instant'})}};fix();requestAnimationFrame(()=>{fix();requestAnimationFrame(fix)})}
function organizeDragHandle(label,move){
 const button=document.createElement('button');button.type='button';button.className='organize-drag-handle';button.setAttribute('aria-label',label);button.title=label+'; Alt+Up/Down to reorder';button.innerHTML='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 5h.01M16 5h.01M8 12h.01M16 12h.01M8 19h.01M16 19h.01"/></svg>';
 button.onclick=e=>{e.preventDefault();e.stopPropagation()};button.onkeydown=e=>{if(e.altKey&&['ArrowUp','ArrowDown'].includes(e.key)){e.preventDefault();e.stopPropagation();move(e.key==='ArrowUp'?-1:1)}};return button;
}
// Meal Groups "More" menu on each Regulars / Off menu row (and on groups without Regulars): four single-purpose modes.
// Each mode shows one control per row on the left; Select meals keeps the checkbox flow, so bulk delete is gone (trash mode instead).
function organizeModeTitle(){
 const status=recipeBulkSubgroup==='up-next'?'Resume meals':'Pause meals';
 return {reorder:'Reorder meals',status,delete:recipeBulkSourceGroup&&meals.some(m=>m.cat===recipeBulkSourceGroup&&m.spiceMix)?'Delete mixes':'Delete meals'}[recipeOrganizeKind]||'';
}
function organizeModeBar(){
 const bar=document.createElement('span');bar.className='organize-mode-bar';
 const done=document.createElement('button');done.type='button';done.className='organize-mode-done';done.textContent='Done';done.setAttribute('aria-label','Done: '+organizeModeTitle());done.onclick=e=>{e.preventDefault();e.stopPropagation();const sec=done.closest('[data-recipe-section]')?.dataset.recipeSection,group=recipeBulkSourceGroup||'';keepRowInPlace(sec?'.master-category-card[data-category="'+CSS.escape(group)+'"] [data-recipe-section="'+sec+'"] .master-category-group-head':'.master-category-card[data-category="'+CSS.escape(group)+'"] .master-category-header',()=>endRecipeBulk())};bar.append(done);return bar;
}
function organizeDeleteButton(meal){
 const button=document.createElement('button');button.type='button';button.className='organize-row-delete';const label='Delete '+(meal.name||'meal');button.title=label;button.setAttribute('aria-label',label);
 button.innerHTML='<svg viewBox="0 0 24 24" aria-hidden="true">'+appIconSvg.delete+'</svg>';
 button.onclick=async e=>{e.preventDefault();e.stopPropagation();const choice=await confirmDeleteRecipes([String(meal.id)]);if(!choice)return;try{deleteRecipesToBin(choice)}catch(error){await showAppMessage('Delete could not be completed: '+error.message)}};
 return button;
}
function openPausedSortMenu(category){
 const dialog=compactMealDialog(category+': Paused','Sort meals',{sheet:true});dialog.box.classList.add('meal-options-compact');dialog.box.querySelector('button')?.setAttribute('aria-label','Close sort options');const current=pausedSortKey();
 const list=document.createElement('div');list.className='keep-meal-choices';list.setAttribute('role','radiogroup');list.setAttribute('aria-label','Sort paused meals');
 const paused=meals.filter(m=>m.cat===category&&!m._scheduledEditorDraft&&!m.temporaryMeal&&recipeStatus(m)==='up-next').length;
 /* v645: Manual reorder keeps the order she drags (starts from the order on screen) */
 const pick=value=>{if(value!=='manual'){setPausedSortKey(value);renderList();return}if(current!=='manual')seedManualPausedOrder(category);setPausedSortKey('manual');if(paused>=2){/* v653: Manual reorder shows drag handles where the boxes were; Done on the Paused bar ends it */keepRowInPlace('.master-category-card[data-category="'+CSS.escape(category)+'"] [data-recipe-section="up-next"] .master-category-group-head',()=>beginRecipeBulkGroup(category,null,'up-next','reorder'))}else renderList()};
 for(const [value,label] of [['alpha','A to Z'],['recent','Recently added'],['ai','AI recipes first'],['manual','Manual reorder']]){const choice=document.createElement('label');choice.className='keep-meal-choice';const radio=document.createElement('input');radio.type='radio';radio.name='paused-sort';radio.value=value;radio.checked=value===current;radio.onclick=()=>dialog.run(()=>pick(value));choice.append(radio,document.createTextNode(label));list.append(choice)}
 dialog.box.append(list);
}
function openGroupMealsMenu(category,rot){
 const rotating=!!category&&groupUsesRotation(category)&&(rot==='rotation'||rot==='up-next'),sub=rotating?(rot==='rotation'?'In rotation':'Paused'):'';
 const dialog=compactMealDialog((category||'Unassigned')+(sub?': '+sub:''),'Meal options',{sheet:true});dialog.box.classList.add('meal-options-compact');dialog.box.querySelector('h3,strong')?.classList.add('meal-options-recipe-title');dialog.box.querySelector('button')?.setAttribute('aria-label','Close meal options');
 const count=meals.filter(m=>m.cat===category&&!m._scheduledEditorDraft&&!m.temporaryMeal&&(!rotating||recipeStatus(m)===rot)).length;/* v609: nothing to act on = greyed out (Reorder needs two or more) */
 const row=(icon,label,kind,custom)=>{const button=document.createElement('button');button.type='button';button.className='smallbtn meal-full-action meal-option-row more-option-row';const off=!custom&&(kind==='reorder'?count<2:count<1);button.disabled=off;button.setAttribute('aria-disabled',String(off));button.innerHTML='<svg viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'+icon+'</svg><span class="more-option-text"><span class="more-option-label"></span></span>';button.querySelector('.more-option-label').textContent=label;button.onclick=()=>dialog.run(custom||(()=>beginRecipeBulkGroup(category,null,rotating?rot:null,kind)));dialog.box.append(button)};
 // v608: the Mixes group menu is just Find spice mixes and Delete mixes.
 if(category&&meals.some(m=>m.cat===category&&m.spiceMix)){row('<path d="M9 3h6v3H9z"/><path d="M8 6h8l1.5 3v10a2 2 0 0 1-2 2h-7a2 2 0 0 1-2-2V9z"/><path d="M9.5 13.5h5"/>','Find spice mixes','',()=>openSpiceMixReview());row(appIconSvg.delete,'Delete mixes','delete');centerMoreRows(dialog.box);return}
 row('<rect x="2" y="2" width="8" height="8" rx="1"/><path d="m3.8 6 1.6 1.6 2.8-3M15 6h7"/><rect x="2" y="14" width="8" height="8" rx="1"/><path d="m3.8 18 1.6 1.6 2.8-3M15 18h7"/>','Move or copy meals','select');
 if(rot==='up-next'&&rotating)row('<path d="M3 6h13M3 12h9M3 18h5M18 8v10m0 0-3-3m3 3 3-3"/>','Sort meals','',()=>openPausedSortMenu(category));
 if(rotating){if(rot==='rotation')row('<path d="M8 5h.01M16 5h.01M8 12h.01M16 12h.01M8 19h.01M16 19h.01" stroke-width="3.4"/>','Reorder meals','reorder');/* v645: Paused reorders through Sort meals > Manual reorder */row(rot==='rotation'?appIconSvg.pause:appIconSvg.play,rot==='rotation'?'Pause meals':'Resume meals','status')}
 row(appIconSvg.delete,'Delete meals','delete');centerMoreRows(dialog.box);
}
// Turning meal tabs off: the person picks which meal stays on the Meals page (current one first). Cancel keeps tabs on.
function chooseMealToKeep(done,preferred=activePlanId){
 const d=recipeBulkDialog('Which meal should stay?');d.panel.classList.add('keep-meal-dialog');let chosen=preferred;const list=document.createElement('div');list.className='keep-meal-choices';list.setAttribute('role','radiogroup');list.setAttribute('aria-label','Meal to keep');
 for(const plan of [...mealPlans.filter(p=>p.id===preferred),...mealPlans.filter(p=>p.id!==preferred)]){const label=document.createElement('label');label.className='keep-meal-choice';const radio=document.createElement('input');radio.type='radio';radio.name='keep-meal';radio.value=plan.id;radio.checked=plan.id===chosen;radio.onchange=()=>{chosen=plan.id};label.append(radio,document.createTextNode(plan.name));list.append(label)}
 const actions=document.createElement('div');actions.className='meal-unified-actions';const save=document.createElement('button'),cancel=document.createElement('button');save.type=cancel.type='button';setIconButton(save,'save','Keep this meal');setIconButton(cancel,'cancel','Cancel');save.onclick=()=>{d.close();done(chosen)};cancel.onclick=()=>d.close();actions.append(save,cancel);d.panel.append(list,actions);
}
function recipeBulkDialog(title,returnFocus=null,historyScope=false){
 const overlay=document.createElement('div');overlay.className='recipe-timer-dialog recipe-bulk-dialog';overlay.setAttribute('role','dialog');overlay.setAttribute('aria-modal','true');overlay.setAttribute('aria-label',title);overlay.dataset.recipeEditDraft='';const panel=document.createElement('div'),heading=document.createElement('strong');heading.textContent=title;panel.append(heading);
 const focused=document.activeElement,inert=[...document.body.children].filter(el=>!el.classList.contains('meal-action-shield')).map(el=>[el,el.inert]);for(const [el]of inert)el.inert=true;let closed=false;
 const layered=editId!==null&&mealEditorReturnView?.view==='groups'&&!recipeViewer&&!recipeEditorReturn,layer={id:'editor-dialog-'+(crypto.randomUUID?.()||Date.now()),close:null,overlay};
 const groupLayer=!layered&&(historyScope||!showTop&&editId===null&&!recipeViewer||editId!==null&&!!(recipeViewer||recipeEditorReturn));if(groupLayer){groupDialogStack.push(layer);window.history.pushState({...window.history.state,mealRotationGroupDialog:layer.id},'')}
 if(layered){editorDialogStack.push(layer);window.history.pushState({...window.history.state,mealRotationEditorDialog:layer.id},'')}
 const close=(fromHistory=false,force=false)=>{if(closed||recipeBulkBusy)return;if(!force&&layer.guard&&layer.guard(fromHistory)===false){if(fromHistory===true&&groupLayer)window.history.pushState({...window.history.state,mealRotationGroupDialog:layer.id},'');return}closed=true;if(groupLayer){const index=groupDialogStack.indexOf(layer);if(index>=0)groupDialogStack.splice(index,1);if(fromHistory!==true&&window.history.state?.mealRotationGroupDialog===layer.id)stepGroupHistoryBack()}if(layered){const index=editorDialogStack.indexOf(layer);if(index>=0)editorDialogStack.splice(index,1);if(fromHistory!==true&&window.history.state?.mealRotationEditorDialog===layer.id){stepEditorHistoryBack()}}overlay.remove();for(const [el,was]of inert)if(el.isConnected)el.inert=was;const target=focused?.isConnected?focused:typeof returnFocus==='function'?returnFocus():null;if(target?.isConnected&&!target.closest('[inert]'))target.focus({preventScroll:true})};
 overlay.onclick=e=>{if(e.target===overlay)close()};overlay.onkeydown=e=>{if(e.key==='Escape'){e.preventDefault();close()}if(e.key==='Tab'){const inputs=[...panel.querySelectorAll('button:not([disabled]),input,textarea,select,summary')].filter(el=>el.getClientRects().length),first=inputs[0],last=inputs.at(-1);if(e.shiftKey&&document.activeElement===first){e.preventDefault();last?.focus()}else if(!e.shiftKey&&document.activeElement===last){e.preventDefault();first?.focus()}}};overlay.append(panel);document.body.append(overlay);fitOneTimeMealViewport(overlay,panel);layer.close=close;return {overlay,panel,close,layer};
}
function validateRecipeBulkChange(ids,patch,allowEmpty=false,groups=cats,membershipChange=null){
 if(patch.status!==undefined&&!recipeStatusChoices().some(([status])=>status===patch.status))throw Error('Invalid recipe status.');
 for(const key of ['rotation','upNextStar','favorite','adjusting','delete'])if(Object.hasOwn(patch,key)&&typeof patch[key]!=='boolean')throw Error('Invalid '+key+' change.');for(const key of ['addLabels','removeLabels'])if(patch[key]!==undefined&&(!Array.isArray(patch[key])||patch[key].some(label=>typeof label!=='string'||!label.trim())))throw Error('Invalid recipe labels.');
 if((!ids.length&&!allowEmpty)||ids.some(id=>!meals.some(m=>String(m.id)===id)))throw Error('The recipe selection changed. Select the recipes again.');if(patch.category&&!groups.includes(patch.category))throw Error('Choose an existing meal group.');
 if(patch.category===''&&(patch.rotation===true||patch.status==='rotation'))throw Error('Choose a meal group before adding unassigned recipes to rotation.');
 if((patch.rotation===true||patch.status==='rotation')&&!patch.category&&!(membershipChange&&membershipChange.add&&membershipChange.groups.length)&&meals.some(meal=>meal.cat===''&&ids.includes(String(meal.id))))throw Error('Choose a meal group before adding unassigned recipes to rotation.');
 if((patch.addLabels||[]).some(label=>(patch.removeLabels||[]).some(other=>labelKey(label)===labelKey(other))))throw Error('A label cannot be added and removed in the same update.');
 if(Object.hasOwn(patch,'category')){const groups=new Map();for(const m of meals){if(!m.linkGroup)continue;const cat=ids.includes(String(m.id))?patch.category:m.cat,key=JSON.stringify([m.linkGroup,cat]);if(groups.has(key)){const other=groups.get(key);if(ids.includes(String(m.id))&&m.cat!==patch.category||ids.includes(String(other.id))&&other.cat!==patch.category)throw Error('Shared copies of the same recipe cannot occupy the same group. Choose a different destination; no recipes were moved.')}groups.set(key,m)}}
}
function retainRecipeStatusOccurrences(ids,schedules){
 for(const plan of mealPlans)for(const entry of schedules.get(plan.id)||[]){
  if(!ids.has(String(entry.meal.id))||!rotationGroupScheduled(plan,entry.day,entry.cat)||entry.linkedTo!=null)continue;
  const key=weekdaySlotKey(entry.day,entry.cat),id=String(entry.meal.id);
  plan.weekdayMealOverrides={...(plan.weekdayMealOverrides||{}),[key]:id};
  plan.cycleRetainedSlots={...(plan.cycleRetainedSlots||{}),[key]:id};
  plan.cycleSlotChoices={...(plan.cycleSlotChoices||{}),[key]:{...plan.cycleSlotChoices?.[key],mealId:id,parentId:'',substitution:true,retain:true}};
 }
 weekdayMealOverrides={...mealPlans.find(p=>p.id===activePlanId).weekdayMealOverrides};
}
function freezeRecipeBulkSchedule(schedules){
 preserveOtherMealPlanChoices(null,null,schedules);for(const plan of mealPlans)for(const entry of schedules.get(plan.id)||[]){if(!rotationSelectable(entry,plan))continue;const key=weekdaySlotKey(entry.day,entry.cat),meal=meals.find(m=>String(m.id)===String(entry.meal.id));if(!meal)continue;const choice=plan.cycleSlotChoices[key];if(!choice)continue;choice.retain=true;if(!entry.dependentSide&&(meal.cat!==entry.cat||recipeStatus(meal)!=='rotation'||!recipeMatchesFilters(meal,plan.weekdayRecipeFilters?.[key]||[])))choice.substitution=true}
 weekdayMealOverrides={...mealPlans.find(p=>p.id===activePlanId).weekdayMealOverrides};
}
// Shared with individual demotion: replace only removed occurrences, never cook them.
function detachRecipeOccurrences(ids,schedules,grocery,deferReplacements=false){
 const outgoing=[];for(const plan of mealPlans){const entries=schedules.get(plan.id)||[],selected=entries.filter(item=>ids.has(String(item.meal.id))),affected=cycleAffectedEntries(entries,selected,plan);outgoing.push(...affected.map(item=>({...item,planId:plan.id})));const slots=[];
  for(const item of selected){const key=weekdaySlotKey(item.day,item.cat),old=plan.cycleSlotChoices[key]||{},excluded=[...new Set([...(old.excludedMealIds||[]),...ids])];if(String(plan.occasionalMeals?.[item.day])===String(item.meal.id))delete plan.occasionalMeals[item.day];
   if(rotationGroupScheduled(plan,item.day,item.cat)){delete plan.weekdayMealOverrides[key];delete plan.cycleRetainedSlots[key];const raw=plan.weekdayCategories[item.day],groups=Array.isArray(raw)?raw:[raw];if(groups[0]===item.cat)delete plan.weekdayMealOverrides[item.day];const possible=automaticSlotCandidates(plan,item.day,item.cat,meals,entries).some(m=>!ids.has(String(m.id)));plan.cycleSlotChoices[key]={parentId:'',blockedParents:[],excludedMealIds:excluded,...(!possible?{empty:true}:{})};if(possible)slots.push({...item,planId:plan.id})}
   else plan.cycleSlotChoices[key]={...old,excludedMealIds:excluded};
  }
  if(slots.length)resolveRotatedMealSlots(plan,slots,entries.filter(item=>!affected.includes(item)));if(deferReplacements){for(const parent of entries)for(const id of parent.meal.linkedMealIds||[]){const target=meals.find(m=>String(m.id)===String(id));if(!target||!ids.has(String(id)))continue;const key=weekdaySlotKey(parent.day,target.cat),choice=plan.cycleSlotChoices[key]||{};plan.cycleSlotChoices[key]={...choice,excludedMealIds:[...new Set([...(choice.excludedMealIds||[]),String(id)])]}}}if(deferReplacements)for(const item of slots){const choice=plan.cycleSlotChoices[weekdaySlotKey(item.day,item.cat)];if(choice)choice.skipReplacement=true}
 }
 weekdayMealOverrides={...mealPlans.find(p=>p.id===activePlanId).weekdayMealOverrides};saveWeekdayMealOverrides();clearCycledCookingContexts(outgoing);reconcileRotatedGroceryChecks(grocery,outgoing);return outgoing;
}
function pruneBulkRecipeReferences(records,plans,ids){
 for(const meal of records){if(Array.isArray(meal.linkedMealIds))meal.linkedMealIds=meal.linkedMealIds.filter(id=>!ids.has(String(id)));if(meal.linkGroup&&records.filter(m=>m.linkGroup===meal.linkGroup).length<2)meal.linkGroup=''}
 for(const plan of plans){for(const item of Object.values(plan.weekSchedule?.slots||{}))for(const key of Object.keys(item.groceryChecks||{})){const occurrence=JSON.parse(JSON.parse(key)[0]);if(ids.has(occurrence[2])||occurrence[3].startsWith('linked:')&&ids.has(occurrence[3].slice(7)))delete item.groceryChecks[key]}for(const key of Object.keys(plan.occasionalMeals||{}))if(ids.has(String(plan.occasionalMeals[key])))delete plan.occasionalMeals[key];for(const map of [plan.weekdayMealOverrides,plan.cycleRetainedSlots])for(const key of Object.keys(map||{}))if(ids.has(String(map[key])))delete map[key];for(const [key,choice]of Object.entries(plan.cycleSlotChoices||{})){if(ids.has(String(choice.mealId)))delete plan.cycleSlotChoices[key];else{if(ids.has(String(choice.parentId)))choice.parentId='';if(Array.isArray(choice.blockedParents))choice.blockedParents=choice.blockedParents.filter(id=>!ids.has(String(id)));if(Array.isArray(choice.excludedMealIds))choice.excludedMealIds=choice.excludedMealIds.filter(id=>!ids.has(String(id)));if(ids.has(String(choice.avoidMealId)))delete choice.avoidMealId}}for(const [pool,state]of Object.entries(plan.favoriteRotationScores||{}))if(Object.keys(state.scores||{}).some(id=>ids.has(id)))delete plan.favoriteRotationScores[pool];
  for(const field of ['occurrences','assignedOn','assignedAt'])for(const key of Object.keys(plan.rotationCalendar?.[field]||{})){const parts=JSON.parse(key);if(ids.has(String(parts[2]))||ids.has(String(parts[3])))delete plan.rotationCalendar[field][key]}
  for(const key of Object.keys(plan.makeAheadChecks||{})){const occurrence=JSON.parse(JSON.parse(key)[0]);if(ids.has(String(occurrence[2]))||ids.has(String(occurrence[3])))delete plan.makeAheadChecks[key]}
 }
}
function pruneBulkRotationHistory(raw,ids){if(!raw)return raw;const prior=JSON.parse(raw);if(!prior||!Array.isArray(prior.meals)||!Array.isArray(prior.mealPlans))throw Error('Saved rotation history could not be checked. Export a backup before deleting recipes.');prior.meals=prior.meals.filter(m=>!ids.has(String(m.id)));pruneBulkRecipeReferences(prior.meals,prior.mealPlans,ids);for(const key of ['rotationOccurrences','cookingCycledContexts','cookedDateUpdates','favoriteRotationTurns'])if(Array.isArray(prior[key]))prior[key]=prior[key].filter(item=>!ids.has(String(item.mealId))&&!ids.has(String(item.parentId)));if(prior.lastRotationBefore)prior.lastRotationBefore=pruneBulkRotationHistory(prior.lastRotationBefore,ids);return JSON.stringify(prior)}
function restoreBulkRecipeSelections(saved){const current=JSON.parse(localStorage.getItem('mealRotationSelectedIngredientsV1')||'{}');for(const [id,value]of Object.entries(saved))current[id]=value;localStorage.setItem('mealRotationSelectedIngredientsV1',JSON.stringify(current))}
function preserveBulkEmptySlots(schedules){
 for(const plan of mealPlans){const before=schedules.get(plan.id)||[],current=queueWeekEntries(plan);for(const entry of current)if(rotationGroupScheduled(plan,entry.day,entry.cat)&&!before.some(old=>old.day===entry.day&&old.cat===entry.cat)){const key=weekdaySlotKey(entry.day,entry.cat);plan.cycleSlotChoices[key]={...plan.cycleSlotChoices[key],empty:true}}}
}
function reparentDeletedBulkChildren(ids,schedules,raw){
 let changed=false;for(const plan of mealPlans){const current=queueWeekEntries(plan);for(const old of schedules.get(plan.id)||[]){if(!rotationGroupScheduled(plan,old.day,old.cat)||!ids.has(String(old.linkedTo))||ids.has(String(old.meal.id)))continue;const found=current.find(e=>e.day===old.day&&e.cat===old.cat&&String(e.meal.id)===String(old.meal.id));if(!found)continue;
  const key=weekdaySlotKey(old.day,old.cat),choice=plan.cycleSlotChoices[key];if(choice)choice.parentId='';const previous=rotationOccurrenceKey({...old,planId:plan.id}),context=cookingContext(plan.id,old.day,old.cat,found.meal),next=cookingOccurrenceKey(context);
  for(const [target,prior]of [[cookingSessions.occurrences,raw.sessions.occurrences],[occurrenceScales.occurrences,raw.scales.occurrences]]){
   for(const [oldKey,record]of Object.entries(prior)){if(cookingOccurrenceKey(record.context)!==previous||record.context.cat!==old.cat)continue;const scoped=target===occurrenceScales.occurrences,updated={...context,...(scoped?{scaleGroupId:groupIdentity(context.cat,true)||context.cat}:{})},newKey=scoped?scaleOccurrenceKey(updated):next;
    if(target[newKey]&&newKey!==oldKey)throw Error('A linked side has separate saved progress that cannot be safely merged. No recipes were deleted.');target[newKey]={...JSON.parse(JSON.stringify(record)),context:updated};if(newKey!==oldKey)delete target[oldKey];
   }
  }
  for(const field of ['occurrences','assignedOn','assignedAt'])if(plan.rotationCalendar?.[field]&&Object.hasOwn(plan.rotationCalendar[field],previous)){plan.rotationCalendar[field][next]=plan.rotationCalendar[field][previous];delete plan.rotationCalendar[field][previous]}
  {const timers=readStoredCookingTimers();let moved=false;for(const timer of timers)if(timer.context&&cookingOccurrenceKey(timer.context)===previous){timer.context={...context};moved=true}if(moved)writeStoredCookingTimers(timers)}
  for(const check of Object.keys(plan.makeAheadChecks||{})){const parts=JSON.parse(check);if(parts[0]!==previous)continue;parts[0]=next;plan.makeAheadChecks[JSON.stringify(parts)]=plan.makeAheadChecks[check];delete plan.makeAheadChecks[check]}changed=true;
 }}if(changed){writeCookingSessions(cookingSessions);writeOccurrenceScales(occurrenceScales)}
}
function validateBulkScheduleResult(schedules,departing,allowedDays=[],creating=false){
 const affected=new Set(allowedDays.map(item=>JSON.stringify([item.planId,item.day])));for(const [planId,entries]of schedules)for(const entry of entries)if(departing.has(String(entry.meal.id)))affected.add(JSON.stringify([planId,entry.day]));
 for(const plan of mealPlans){const before=schedules.get(plan.id)||[],current=queueWeekEntries(plan);if(current.some(e=>departing.has(String(e.meal.id))))throw Error('A linked relationship would keep a selected recipe scheduled. Adjust its destination or linked meal before retrying.');
  const stable=entry=>JSON.stringify([entry.day,String(entry.meal.id),String(entry.linkedTo||'')]);const hiddenNewEligibility=entry=>creating&&entry.linkedTo==null&&!before.some(old=>old.day===entry.day&&old.cat===entry.cat)&&(weekSchedule(plan).slots[temporarySlotKey(entry.day,entry.cat)]?.kind==='empty'||weekSchedule(plan).slots[temporarySlotKey(entry.day,null)]?.kind==='empty');const old=before.filter(e=>!affected.has(JSON.stringify([plan.id,e.day]))).map(stable).sort(),next=current.filter(e=>!affected.has(JSON.stringify([plan.id,e.day]))&&!hiddenNewEligibility(e)).map(stable).sort();if(JSON.stringify(old)!==JSON.stringify(next))throw Error('This change would alter another scheduled or linked meal. Choose a different destination or change that meal explicitly first.');
 }
}

function applyEditorRecipeMutation(edit,transaction){
 const source=meals.find(m=>String(m.id)===edit.sourceId);if(!source)throw Error('This recipe no longer exists.');const members=sharedRecipeMembers(source),memberIds=new Set(members.map(m=>String(m.id))),destinations=new Set();
 // Commit new groups with the recipe, so cancel and failed saves leave no empty groups.
 for(const name of edit.newGroups||[])cats=[...cats,validateNewMealGroupName(name)];
 for(const draft of edit.memberships){if(draft.id!==null&&!memberIds.has(String(draft.id)))throw Error('A group membership changed. Close and reopen the editor.');if(draft.cat&&!cats.includes(draft.cat))throw Error('Choose an existing group.');if(draft.cat&&destinations.has(draft.cat))throw Error('This recipe already belongs to that group.');if(draft.cat)destinations.add(draft.cat)}
 const primary=edit.memberships.find(draft=>String(draft.id)===edit.sourceId),wasRotation=source.rotation;
 if(!primary)throw Error('The recipe group changed. Close and reopen the editor.');
 const keepUnassigned=!destinations.size;if(keepUnassigned&&edit.status==='rotation')throw Error('Choose a meal group before adding unassigned recipes to rotation.');
 if(!edit.status&&primary.cat&&!wasRotation&&edit.rotation)transaction.promotion=prepareRecipePromotion({...source,...edit.fields,cat:primary.cat},false);
 if(Object.hasOwn(edit.fields,'serveWithEntriesV1'))snapshotOtherServings(source,edit.servingTarget?.key||null);
 assignSharedRecipeFields(source,edit.fields);applyEditorServingDraft(edit,source,transaction);if(Object.hasOwn(edit.fields,'ingredientStepLinks')&&sharedRecipeMembers(source).some(record=>JSON.stringify(validRecipeIngredientLinks(record))!==JSON.stringify(record.ingredientStepLinks||[])))throw Error('Shared ingredient links do not match the saved recipe content.');
 if(Object.hasOwn(edit.fields,'linkedMealIds'))for(const [planId,entries]of transaction.schedules)for(const entry of entries)if(memberIds.has(String(entry.meal.id)))transaction.allowedDays.push({planId,day:entry.day});
 for(const draft of edit.memberships){if(draft.id===null||(!draft.cat&&!(keepUnassigned&&draft===primary)))continue;const record=meals.find(m=>String(m.id)===String(draft.id)),previousCategory=record.cat;record.cat=draft.cat;transaction.selected.add(String(record.id));if(draft===primary&&!edit.preserveStatus){const rotation=!!draft.cat&&edit.rotation;if((!edit.status&&wasRotation&&!rotation)||(previousCategory&&!draft.cat))transaction.departing.add(String(record.id));record.rotation=rotation;if(edit.status)setRecipeStatus(record,edit.status);if(!record.rotation)delete record.rotationPromotionPriority}}
 for(const member of members)if(!edit.memberships.some(draft=>String(draft.id)===String(member.id)&&(draft.cat||(keepUnassigned&&draft===primary))))transaction.removed.add(String(member.id));
 const additions=edit.memberships.filter(draft=>draft.id===null&&draft.cat);let group=source.linkGroup;if(additions.length&&!group)group='linked-'+source.id+'-'+Date.now();
 for(const member of members)if(!transaction.removed.has(String(member.id)))member.linkGroup=group||'';
 for(const draft of additions){const record={...JSON.parse(JSON.stringify(source)),id:id++,cat:draft.cat,rotation:edit.rotation,linkGroup:group};delete record.rotationPromotionPriority;meals.push(record);const selections=JSON.parse(localStorage.getItem('mealRotationSelectedIngredientsV1')||'{}');selections[String(record.id)]=grocerySelectionsForMeal(source,selections);localStorage.setItem('mealRotationSelectedIngredientsV1',JSON.stringify(selections))}
 for(const record of meals)if(record.linkGroup&&meals.filter(m=>m.linkGroup===record.linkGroup&&!transaction.removed.has(String(m.id))).length<2)record.linkGroup='';
 transaction.promotionMealId=primary?.cat?edit.sourceId:null;if(transaction.promotion?.day)transaction.allowedDays.push({planId:activePlanId,day:transaction.promotion.day});
}

function bulkGroupMemberships(source,change){
 const members=sharedRecipeMembers(source),chosen=new Set(members.map(meal=>meal.cat).filter(Boolean));if(change.changes){for(const [group,checked]of Object.entries(change.changes)){if(checked)chosen.add(group);else chosen.delete(group)}return {members,chosen}}if(change.add)for(const group of change.groups)chosen.add(group);if(change.remove)chosen.delete(change.sourceGroup);return {members,chosen};
}
function bulkGroupOutcomeText(ids,change){/* v592: plain confirmation after a move/copy */
 const seen=new Set(),added=new Set();let removedSource=false,n=0;
 for(const key of ids){const source=meals.find(m=>String(m.id)===key);if(!source)continue;const identity=source.linkGroup||'recipe:'+source.id;if(seen.has(identity))continue;seen.add(identity);n++;const {members,chosen}=bulkGroupMemberships(source,change),prior=new Set(members.map(m=>m.cat).filter(Boolean));for(const g of chosen)if(!prior.has(g))added.add(g);if(change.sourceGroup&&prior.has(change.sourceGroup)&&!chosen.has(change.sourceGroup))removedSource=true}
 const meal=n===1?'1 meal':n+' meals',to=[...added].join(', ');
 if(added.size)return (removedSource?'Moved ':'Copied ')+meal+' to '+to;
 return removedSource?'Removed '+meal+' from '+change.sourceGroup:''
}
function showBriefNotice(text){if(!text)return;document.querySelector('.brief-notice')?.remove();const n=document.createElement('div');n.className='brief-notice';n.setAttribute('role','status');n.textContent=text;document.body.append(n);setTimeout(()=>n.remove(),3500)}
function bulkGroupChangePending(ids,change){return !!change&&ids.some(key=>{const source=meals.find(meal=>String(meal.id)===key);if(!source)return false;const {members,chosen}=bulkGroupMemberships(source,change),prior=new Set(members.map(meal=>meal.cat).filter(Boolean));return chosen.size!==prior.size||[...chosen].some(group=>!prior.has(group))})}
function applyBulkGroupMemberships(ids,change,transaction,rotation){
 const unique=new Map();for(const key of ids){const source=meals.find(m=>String(m.id)===key);if(!source||source.cat!==change.sourceGroup)throw Error('The source group changed. Select the recipes again.');const identity=source.linkGroup||'recipe:'+source.id;if(!unique.has(identity))unique.set(identity,source)}
 for(const source of unique.values()){
  const {members,chosen}=bulkGroupMemberships(source,change),prior=new Set(members.map(member=>member.cat)),primaryCat=chosen.has(source.cat)?source.cat:([...chosen].find(cat=>!prior.has(cat))||''),remaining=new Set([...chosen].filter(cat=>cat!==primaryCat)),memberships=[{id:String(source.id),cat:primaryCat}];
  for(const member of members.filter(member=>member!==source)){const keep=remaining.delete(member.cat);memberships.push({id:String(member.id),cat:keep?member.cat:'',removed:!keep})}for(const cat of remaining)memberships.push({id:null,cat});
  applyEditorRecipeMutation({sourceId:String(source.id),memberships,newGroups:[],fields:{},rotation:rotation??source.rotation},transaction);
 }
}

function recipeBulkOperationId(ids,patch,options){
 // Only an identical requested mutation may resolve its failed bulk operation.
 const ordered=value=>Array.isArray(value)?value.map(ordered):value&&typeof value==='object'?Object.fromEntries(Object.keys(value).sort().map(key=>[key,ordered(value[key])])):value;
 return 'bulk:'+JSON.stringify(ordered({type:options.dependentRole?'dependent-role':'bulk-edit',targets:[...ids].map(String).sort(),patch,dependentRole:options.dependentRole||null,firstMealPlan:options.firstMealPlan||undefined,bulkGroups:options.bulkGroups||undefined,simpleSides:options.simpleSides||undefined,mealSelection:options.mealSelection||undefined,scheduleMeals:options.scheduleMeals||undefined}));
}
function applyIdeaPin(ids,patch,options){
 const beforeStorage=recipeBulkBackupAPI.capture();recipeBulkBackupAPI.validate(beforeStorage);const before=captureState(),original=meals;recipeBulkBusy=true;
 try{
  bulkRecipeStorageDraft=new Map(Array.from({length:mealBulkStorageBase.length},(_,i)=>{const key=mealBulkStorageBase.key(i);return [key,mealBulkStorageBase.getItem(key)]}));
  const peers=new Set(selectedSharedRecipeIds(ids));meals=JSON.parse(JSON.stringify(meals));for(const meal of meals)if(peers.has(String(meal.id)))meal.upNextStar=patch.upNextStar;
  saveUpNextOrder();if(options.upNextFirst)placeUpNextFirst(meals.find(meal=>String(meal.id)===options.upNextFirst));
  localStorage.setItem('mealRotationDataV1',JSON.stringify({cats,active,meals:meals.filter(meal=>!meal._scheduledEditorDraft)}));
  const proposed=recipeBulkBackupAPI.capture();recipeBulkBackupAPI.validate(proposed);bulkRecipeStorageDraft=null;
  recipeBulkBackupAPI.restore(proposed,{id:recipeBulkOperationId(ids,patch,options),kind:'bulk-edit',ownerId:null,retry:()=>applyRecipeBulk([...ids],{...patch},{...options})});snapshot(before);
 }catch(error){meals=original;throw error}finally{bulkRecipeStorageDraft=null;recipeBulkBusy=false}
 if(options.render!==false)bulkRecipeRender({readOnly:true});return true;
}
function applyRecipeScheduleSelection(change,transaction){
   const plan=mealPlans.find(plan=>plan.id===change.planId);if(!plan||activePlanId!==change.planId||rotationWeekOffset!==change.week)throw Error('This meal occurrence changed. Reopen the picker.');
   if(change.week===1){savePendingSelection(change);return}
   const future=meals.find(m=>String(m.id)===change.mealId);replaceFutureDuplicates(plan,future,change.replaceFuture);
   const source=change.sourceKey?recipePlanEntries(plan.id).find(entry=>simpleSideOccurrenceKey(plan,entry)===change.sourceKey):null;
   if(change.sourceKey&&!source)throw Error('The original meal changed. Reopen the picker.');
   const selected=meals.find(meal=>String(meal.id)===change.mealId);if(!selected)throw Error('This recipe no longer exists.');
   applyManualWeekdayMeal(change.day,change.category,selected,source?.occasional?null:source,change.occasional,{quiet:true,transactional:true,independentOccasional:change.occasional,destinationKey:change.destinationKey,...(change.automatic?{automatic:true,schedulingOnly:true}:{})});
   if(source?.occasional){const entries=getDisplayedWeekdayMealsForPlan(plan),excluded=new Set([change.mealId,...activeSlotChoices(plan).flatMap(choice=>choice.deferredMealIds||[]).map(String)]),possible=automaticSlotCandidates(plan,source.day,source.cat,meals,entries).filter(meal=>!excluded.has(String(meal.id))),used=new Set(entries.map(entry=>String(entry.meal.id))),next=possible.find(meal=>!used.has(String(meal.id)))||possible[0];if(!next)throw Error('No different eligible meal is available for '+source.day+'. No meals were changed.');applyManualWeekdayMeal(source.day,source.cat,next,null,true,{quiet:true,transactional:true,independentOccasional:true,destinationKey:change.sourceKey})}
   const shown=getDisplayedWeekdayMealsForPlan(plan),destination=shown.find(entry=>entry.day===change.day&&(change.occasional?entry.occasional:entry.cat===change.category)&&String(entry.meal.id)===change.mealId);
   if(!destination)throw Error('The destination could not be filled. No meals were changed.');
   if(source){const replacement=shown.find(entry=>entry.day===source.day&&entry.cat===source.cat&&!entry.linkedTo&&!!entry.occasional===!!source.occasional);if(!replacement||String(replacement.meal.id)===change.mealId)throw Error('No different eligible meal is available for '+source.day+'. No meals were changed.');transaction.allowedDays.push({planId:plan.id,day:source.day})}
   transaction.allowedDays.push({planId:plan.id,day:change.day});
}
function applyPendingRecipeTransaction(change,options){
 if(recipeBulkBusy||groceryCheckStorageInvalid||scaleStorageInvalid)throw Error('Saved progress could not be read. No meal was changed.');
 const memory=mealPlans,before=captureState(),storage=recipeBulkBackupAPI.capture();recipeBulkBackupAPI.validate(storage);recipeBulkBusy=true;
 try{mealPlans=JSON.parse(JSON.stringify(mealPlans));bulkRecipeStorageDraft=new Map(Object.entries(storage));savePendingSelection(change);saveActiveMealPlan(false);const proposed=recipeBulkBackupAPI.capture();recipeBulkBackupAPI.validate(proposed);bulkRecipeStorageDraft=null;recipeBulkBackupAPI.restore(proposed,{id:'pending:'+JSON.stringify(change),kind:'bulk-edit',ownerId:null,retry:()=>applyPendingRecipeTransaction(change,options)});snapshot(before)}
 catch(error){mealPlans=memory;throw error}finally{bulkRecipeStorageDraft=null;recipeBulkBusy=false}
 if(options.render!==false)renderList({readOnly:true});return true;
}
function applyRecipeBulk(ids,patch,options={}){
 if(options.mealSelection?.week===1&&!Object.keys(patch).length)return applyPendingRecipeTransaction(options.mealSelection,options);

 const newGroup=options.firstMealPlan?.newGroup?validateNewMealGroupName(options.firstMealPlan.category):null;
 let groups=newGroup?[...cats,newGroup]:[...cats];for(const name of options.bulkGroups?.newGroups||[])groups.push(validateNewMealGroupName(name,groups));if(options.bulkGroups?.changes&&Object.entries(options.bulkGroups.changes).some(([name,value])=>!groups.includes(name)||typeof value!=='boolean'))throw Error('Choose valid meal groups.');if(options.bulkGroups&&(typeof options.bulkGroups.sourceGroup!=='string'||typeof options.bulkGroups.add!=='boolean'||typeof options.bulkGroups.remove!=='boolean'||options.bulkGroups.remove&&!options.bulkGroups.sourceGroup||options.bulkGroups.add&&!options.bulkGroups.groups?.length||!Array.isArray(options.bulkGroups.groups)||options.bulkGroups.groups.some(name=>!groups.includes(name)||name===options.bulkGroups.sourceGroup)||ids.some(key=>meals.find(meal=>String(meal.id)===key)?.cat!==options.bulkGroups.sourceGroup)))throw Error('Choose valid meal groups.');
 validateRecipeBulkChange(ids,patch,!!options.dependentRole||!!options.createScheduledRecipe,groups,options.bulkGroups);if(recipeBulkBusy)throw Error('A bulk update is already in progress.');if(groceryCheckStorageInvalid||cookingStorageInvalid||scaleStorageInvalid)throw Error('Saved recipe progress or groceries could not be read. Export a backup before making bulk changes.');
 if(Object.keys(patch).length===1&&typeof patch.upNextStar==='boolean'&&Object.keys(options).every(key=>['upNextFirst','render'].includes(key)))return applyIdeaPin(ids,patch,options);
 const beforeStorage=recipeBulkBackupAPI.capture();recipeBulkBackupAPI.validate(beforeStorage);const before=JSON.parse(captureState()),memory={id,cats,meals,mealPlans,weekdayCategories,weekdayMealOverrides,cookingSessions,occurrenceScales,groceryOccurrenceChecks,recipeLabelCatalog,excluded:masterGroceryExcludedMealKeys,linked:new Set(previouslyActiveLinkedIds),recipeStates:new Map(cookingRecipeStates),signature:cookingScheduleSignature};
 const raw=JSON.parse(JSON.stringify({sessions:cookingSessions,scales:occurrenceScales}));const selected=new Set(ids),removed=new Set(patch.delete?ids:[]),transaction={selected,removed,allowedDays:[],promotion:null,promotionMealId:null};let result=false;recipeBulkBusy=true;
 try{
  bulkRecipeStorageDraft=new Map(Array.from({length:mealBulkStorageBase.length},(_,i)=>{const key=mealBulkStorageBase.key(i);return [key,mealBulkStorageBase.getItem(key)]}));if(newGroup||options.createScheduledRecipe||options.bulkGroups)cats=[...groups];meals=JSON.parse(JSON.stringify(meals));mealPlans=JSON.parse(JSON.stringify(mealPlans));weekdayMealOverrides={...weekdayMealOverrides};cookingSessions=JSON.parse(JSON.stringify(cookingSessions));occurrenceScales=JSON.parse(JSON.stringify(occurrenceScales));groceryOccurrenceChecks=JSON.parse(JSON.stringify(groceryOccurrenceChecks));recipeLabelCatalog=[...recipeLabelCatalog];masterGroceryExcludedMealKeys=new Set(masterGroceryExcludedMealKeys);
  saveActiveMealPlan();const schedules=new Map(mealPlans.map(p=>[p.id,queueWeekEntries(p)])),grocery=captureGroceryCheckStates();preserveOtherMealPlanChoices(null,null,schedules);
  const departing=new Set();transaction.departing=departing;transaction.schedules=schedules;
  const sharedIds=new Set(selectedSharedRecipeIds(ids));if(patch.status||options.editor?.status)retainRecipeStatusOccurrences(sharedIds,schedules);for(const meal of meals){if(selected.has(String(meal.id))){if(Object.hasOwn(patch,'category')){meal.cat=patch.category;if(!patch.category){departing.add(String(meal.id));meal.rotation=false;delete meal.rotationPromotionPriority}}if(patch.rotation!==undefined){if(!patch.rotation&&meal.rotation)departing.add(String(meal.id));if(meal.rotation!==patch.rotation)delete meal.queuedCatV1;meal.rotation=patch.rotation;meal.recipeStatus=patch.rotation?'rotation':'up-next';if(!meal.rotation)delete meal.rotationPromotionPriority}}if(!sharedIds.has(String(meal.id)))continue;if(patch.upNextStar!==undefined)meal.upNextStar=patch.upNextStar;if(patch.favorite!==undefined){if(patch.favorite)meal.favorite=true;else delete meal.favorite}if(patch.adjusting!==undefined){if(patch.adjusting)meal.needsTweaking=true;else{delete meal.needsTweaking;delete meal.needsTweakingNote}}if(patch.addLabels?.length||patch.removeLabels?.length){const remove=new Set((patch.removeLabels||[]).map(labelKey));meal.labels=(Array.isArray(meal.labels)?[...meal.labels]:[]).filter(label=>!remove.has(labelKey(label)));for(const label of patch.addLabels||[])if(!meal.labels.some(old=>labelKey(old)===labelKey(label)))meal.labels.push(label)}}
  if(patch.status!==undefined)for(const key of ids){const record=meals.find(m=>String(m.id)===key);if(record)setRecipeStatus(record,patch.status)}
  if(options.bulkGroups)applyBulkGroupMemberships(ids,options.bulkGroups,transaction,patch.rotation);
  if(options.simpleSides)applySimpleSideMutation(options.simpleSides);if(options.viewerEdit)applyViewerRecipeMutation(options.viewerEdit,before);if(options.editor)applyEditorRecipeMutation(options.editor,transaction);if(options.editor?.ingredientRemap)remapSplitIngredientSelections(options.editor.sourceId,options.editor.ingredientRemap,before);if(options.dependentRole)applyDependentRoleMutation(options.dependentRole,transaction);if(options.createScheduledRecipe)addScheduledRecipeDraft(options.createScheduledRecipe,transaction);
  if(patch.addLabels?.length){before.bulkRecipeUndoLabels=[...recipeLabelCatalog];for(const label of patch.addLabels)if(!recipeLabelCatalog.some(old=>labelKey(old)===labelKey(label)))recipeLabelCatalog.push(label);saveRecipeLabelCatalog()}
  const moved=meals.filter(m=>selected.has(String(m.id))&&memory.meals.some(old=>String(old.id)===String(m.id)&&(old.cat!==m.cat||!!old.rotation!==!!m.rotation))),promoted=moved.filter(m=>!patch.status&&!options.editor?.status&&m.rotation&&!memory.meals.find(old=>String(old.id)===String(m.id)).rotation);
  const priority=Math.max(Date.now(),...meals.map(m=>Number(m.rotationPromotionPriority)||0))+promoted.length;promoted.forEach((m,i)=>m.rotationPromotionPriority=priority-i);
  for(const category of new Set(moved.filter(m=>!patch.status&&!options.editor?.status&&m.rotation).map(m=>m.cat))){const incoming=moved.filter(m=>m.cat===category&&m.rotation);meals=meals.filter(m=>!incoming.includes(m));const first=meals.findIndex(m=>m.cat===category&&m.rotation);meals.splice(first<0?meals.length:first,0,...incoming)}
  const ideas=moved.filter(m=>!patch.status&&!options.editor?.status&&!m.rotation);meals=meals.filter(m=>!ideas.includes(m)).concat(ideas);
  saveUpNextOrder();if(removed.size){for(const id of removed)departing.add(id);meals=meals.filter(m=>!removed.has(String(m.id)))}
  saveUpNextOrder();if(options.upNextFirst)placeUpNextFirst(meals.find(m=>String(m.id)===options.upNextFirst));if(options.promoteQueue){const incoming=meals.filter(m=>sharedIds.has(String(m.id))&&m.rotation&&groupUsesRotation(m.cat));for(const record of incoming){meals.splice(meals.indexOf(record),1);const first=meals.findIndex(m=>m.cat===record.cat&&m.rotation);meals.splice(first<0?meals.length:first,0,record);record.rotationPromotionPriority=Math.max(Date.now(),...meals.map(m=>Number(m.rotationPromotionPriority)||0))+1;record.rotationSectionPromotion=true}}freezeRecipeBulkSchedule(schedules);if(!departing.size)preserveBulkEmptySlots(schedules);if(departing.size)detachRecipeOccurrences(departing,schedules,grocery,true);else{saveWeekdayMealOverrides();reconcileRotatedGroceryChecks(grocery,[])}
  if(removed.size){{const timers=readStoredCookingTimers();if(timers.some(t=>removed.has(String(t.recipeId)))){writeStoredCookingTimers(timers.flatMap(timer=>{if(!removed.has(String(timer.recipeId)))return [timer];const owner=memory.meals.find(m=>String(m.id)===String(timer.recipeId)),peer=owner?.linkGroup&&meals.find(m=>memory.meals.some(old=>String(old.id)===String(m.id)&&old.linkGroup===owner.linkGroup));return peer?[{...timer,recipeId:String(peer.id),recipeName:peer.name,context:null}]:[]}))}}reparentDeletedBulkChildren(removed,schedules,raw);pruneBulkRecipeReferences(meals,mealPlans,removed);weekdayMealOverrides={...mealPlans.find(p=>p.id===activePlanId).weekdayMealOverrides};const selections=JSON.parse(localStorage.getItem('mealRotationSelectedIngredientsV1')||'{}');before.bulkRecipeUndoSelections={};for(const id of removed){if(Object.hasOwn(selections,id))before.bulkRecipeUndoSelections[id]=selections[id];delete selections[id]}localStorage.setItem('mealRotationSelectedIngredientsV1',JSON.stringify(selections));const history=pruneBulkRotationHistory(localStorage.getItem(ROTATION_BACK_KEY),removed);if(history)localStorage.setItem(ROTATION_BACK_KEY,history);for(const plan of mealPlans){const key='mealRotationLastTopMealIdsV1:'+plan.id,raw=localStorage.getItem(key);if(raw)localStorage.setItem(key,JSON.stringify(JSON.parse(raw).filter(id=>!removed.has(String(id)))))}before.bulkRecipeUndoExclusions=[...masterGroceryExcludedMealKeys].filter(key=>removed.has(String(key).slice(String(key).lastIndexOf('::')+2)));masterGroceryExcludedMealKeys=new Set([...masterGroceryExcludedMealKeys].filter(key=>!removed.has(String(key).slice(String(key).lastIndexOf('::')+2))));saveMasterGroceryMealExclusions();resetCookingContexts(c=>removed.has(String(c.mealId))||removed.has(String(c.parentId)));clearOccurrenceScales(c=>removed.has(String(c.mealId))||removed.has(String(c.parentId)))}
  for(const plan of mealPlans){const prior=memory.mealPlans.find(p=>p.id===plan.id);for(const [key,choice]of Object.entries(plan.cycleSlotChoices||{})){const old=prior?.cycleSlotChoices?.[key];if(old&&String(old.mealId)===String(choice.mealId)){if(Object.hasOwn(old,'retain'))choice.retain=old.retain;else delete choice.retain}}}
  if(options.createScheduledRecipe){const draft=options.createScheduledRecipe,created=meals.find(meal=>meal.id===transaction.createdRecipeId);withSchedulingPlan(draft.target.planId,()=>applyManualWeekdayMeal(draft.target.day,draft.target.category,created,null,!!draft.target.occasional,{quiet:true,schedulingOnly:true,beforeState:before}));transaction.allowedDays.push({planId:draft.target.planId,day:draft.target.day})}
  if(options.mealSelection)applyRecipeScheduleSelection(options.mealSelection,transaction);
  if(options.scheduleMeals){const batch=options.scheduleMeals;if(!Array.isArray(batch.targets)||!batch.targets.length||batch.targets.length>7||new Set(batch.targets.map(target=>target.planId+'|'+target.day)).size!==batch.targets.length)throw Error('Choose valid weekdays.');
   const futurePlan=mealPlans.find(plan=>plan.id===batch.targets[0].planId);replaceFutureDuplicates(futurePlan,meals.find(meal=>String(meal.id)===String(ids[0])),batch.replaceFuture);
   for(const [index,target]of batch.targets.entries()){
    if(index===0&&batch.replacement)withSchedulingPlan(target.planId,()=>applyRecipeScheduleSelection({...target,week:batch.week,mealId:String(ids[0]),sourceKey:batch.replacement},transaction));
    else scheduleMealFromGroups(ids[0],target,{transaction});
   }
   before.scheduleChangeUndo={sourceIds:[],checks:Object.fromEntries([...grocery].map(([id,item])=>[id,item.checked])),restoreOrder:!!batch.replacement,restoreMakeAhead:true};
   // Pure scheduling does not rotate a queue: keep untouched plans' original
   // provenance rather than adding bulk-edit retain flags to hidden slots.
   if(!batch.replacement){const touched=new Set(batch.targets.map(target=>target.planId));mealPlans=mealPlans.map(plan=>touched.has(plan.id)?plan:JSON.parse(JSON.stringify(memory.mealPlans.find(old=>old.id===plan.id)||plan)));
    if(!touched.has(activePlanId)){const active=mealPlans.find(plan=>plan.id===activePlanId);weekdayCategories=memory.weekdayCategories;weekdayMealOverrides=memory.weekdayMealOverrides;weekdayRecipeFilters=JSON.parse(JSON.stringify(active.weekdayRecipeFilters||{}));pinnedCats=[...(active.pinnedCats||[])];autoPinTopCategories=active.autoPinTopCategories!==false}
   }
  }
  for(const change of options.preferredSides||[]){
   const plan=mealPlans.find(plan=>plan.id===change.planId),entries=plan&&recipePlanEntries(plan.id),current=entries?.filter(entry=>entry.day===change.day&&entry.cat===change.category);if(!plan||!isBuiltinSides(change.category)||!rotationGroupScheduled(plan,change.day,change.category)||current.length!==(change.key?1:0)||change.key&&simpleSideOccurrenceKey(plan,current[0])!==change.key)throw Error('A scheduled side changed. Reopen the recipe editor.');
   const next=meals.find(meal=>String(meal.id)===change.mealId);if(!next||!automaticSlotCandidates(plan,change.day,change.category,meals,entries).some(meal=>String(meal.id)===change.mealId))throw Error('The preferred side is no longer eligible.');
   withSchedulingPlan(plan.id,()=>applyManualWeekdayMeal(change.day,change.category,next,null,false,{quiet:true,automatic:true,schedulingOnly:true,transactional:true,occurrenceDate:change.date}));transaction.allowedDays.push({planId:plan.id,day:change.day});
  }
  if(options.firstMealPlan){
   const {planId,day,category,previous}=options.firstMealPlan,meal=meals.find(record=>String(record.id)===ids[0]);
   if(previous&&(previous.planId!==planId||previous.day!==day)){
    withSchedulingPlan(previous.planId,plan=>{delete plan.occasionalMeals[previous.day]});
    transaction.allowedDays.push(previous);
   }
   withSchedulingPlan(planId,()=>applyManualWeekdayMeal(day,category,meal,null,false,{quiet:true,startGroup:true,automatic:recipeStatus(meal)==='rotation'}));
   transaction.allowedDays.push({planId,day});
  }
  if(transaction.promotion&&transaction.promotionMealId){const promoted=meals.find(m=>String(m.id)===transaction.promotionMealId);if(promoted)finishRecipePromotion(promoted,transaction.promotion)}reconcileActiveLinkedMeals();validateBulkScheduleResult(schedules,departing,transaction.allowedDays,!!options.createScheduledRecipe);reconcileRotatedGroceryChecks(grocery,[]);persist();saveActiveMealPlan();const keys=[...new Set([...Object.keys(raw.sessions.occurrences).filter(k=>!cookingSessions.occurrences[k]),...Object.keys(raw.scales.occurrences).filter(k=>!occurrenceScales.occurrences[k])])];if(keys.length)before.skippedCookingState={keys,sessions:raw.sessions.occurrences,scales:raw.scales.occurrences};before.bulkRecipeUndoNewSelections=meals.filter(m=>!memory.meals.some(old=>String(old.id)===String(m.id))).map(m=>String(m.id));
  if(options.preferredSides?.length||Object.hasOwn(options.editor?.fields||{},'serveWith')){
   before.groupUndoGrocery=captureGroupGroceryUndo(grocery,before);const saved=before.skippedCookingState||{keys:[],sessions:raw.sessions.occurrences,scales:raw.scales.occurrences};
   for(const change of options.preferredSides||[]){const plan=mealPlans.find(plan=>plan.id===change.planId),entries=recipePlanEntries(plan.id),owner=entries.find(entry=>entry.day===change.day&&entry.cat===change.category&&String(entry.meal.id)===change.mealId);if(!owner)continue;for(const entry of cycleAffectedEntries(entries,[owner],plan)){const context=cookingContext(plan.id,entry.day,entry.cat,entry.meal,entry.linkedTo);saved.keys.push(cookingOccurrenceKey(context),scaleOccurrenceKey(context))}}
   saved.keys=[...new Set(saved.keys)];if(saved.keys.length)before.skippedCookingState=saved;
  }
  if(options.scheduleMeals){const keys=new Set(before.skippedCookingState?.keys||[]);const identity=(plan,e)=>JSON.stringify([plan.id,e.day,e.cat,String(e.meal.id),String(e.linkedTo||'')]);
   for(const plan of mealPlans){const prior=schedules.get(plan.id)||[],current=queueWeekEntries(plan);for(const [entries,other]of [[prior,current],[current,prior]])for(const entry of entries)if(!other.some(item=>identity(plan,item)===identity(plan,entry))){const context=cookingContext(plan.id,entry.day,entry.cat,entry.meal,entry.linkedTo);keys.add(cookingOccurrenceKey(context));keys.add(scaleOccurrenceKey(context))}}
   for(const [old,current]of [[raw.sessions.occurrences,cookingSessions.occurrences],[raw.scales.occurrences,occurrenceScales.occurrences]])for(const key of new Set([...Object.keys(old),...Object.keys(current)]))if(JSON.stringify(old[key])!==JSON.stringify(current[key]))keys.add(key);
   before.skippedCookingState={keys:[...keys],sessions:raw.sessions.occurrences,scales:raw.scales.occurrences};
  }
  const proposed=recipeBulkBackupAPI.capture();recipeBulkBackupAPI.validate(proposed);bulkRecipeStorageDraft=null;recipeBulkBackupAPI.restore(proposed,{id:options.viewerEdit?options.viewerEdit.owner:options.createScheduledRecipe?options.createScheduledRecipe.owner:options.editor?'recipe:'+options.editor.sourceId:recipeBulkOperationId(ids,patch,options),kind:options.viewerEdit?'viewer-recipe-edit':options.createScheduledRecipe?'recipe-create-schedule':options.editor?'recipe-edit':'bulk-edit',ownerId:options.viewerEdit?options.viewerEdit.owner:options.createScheduledRecipe?options.createScheduledRecipe.owner:options.editor?'recipe:'+options.editor.sourceId:null,retry:()=>applyRecipeBulk([...ids],JSON.parse(JSON.stringify(patch)),JSON.parse(JSON.stringify(options)))});
  snapshot(JSON.stringify(before));if(options.createScheduledRecipe||options.scheduleMeals)finishScheduleChangeUndo(before);result=true;
 }catch(error){bulkRecipeStorageDraft=null;id=memory.id;cats=memory.cats;meals=memory.meals;mealPlans=memory.mealPlans;weekdayCategories=memory.weekdayCategories;weekdayMealOverrides=memory.weekdayMealOverrides;cookingSessions=memory.cookingSessions;occurrenceScales=memory.occurrenceScales;groceryOccurrenceChecks=memory.groceryOccurrenceChecks;recipeLabelCatalog=memory.recipeLabelCatalog;masterGroceryExcludedMealKeys=memory.excluded;previouslyActiveLinkedIds=memory.linked;cookingRecipeStates.clear();for(const [key,value]of memory.recipeStates)cookingRecipeStates.set(key,value);cookingScheduleSignature=memory.signature;throw error}
 finally{bulkRecipeStorageDraft=null;recipeBulkBusy=false}
 if(result){for(const removedId of removed)mealPersistence.cancelOwner('recipe:'+removedId);if(removed.size&&cookingTimers.length){const ids=new Set(cookingTimers.map(t=>t.id));loadCookingTimers();cookingTimers=cookingTimers.filter(t=>ids.has(t.id)&&!removed.has(String(t.recipeId)));saveCookingTimer();syncCookingTimer()}if(options.render!==false){if(recipeBulkMode&&options.bulkGroups&&recipeOrganizeKind==='select'){recipeBulkIds.clear();bulkRecipeRender({readOnly:true})}else if(recipeBulkMode)endRecipeBulk();else bulkRecipeRender()}}return result;
}
function appendBulkRecipeNames(parent,ids){
 const names=document.createElement('div');names.className='recipe-bulk-selected-names';const seen=new Set();for(const meal of meals.filter(meal=>ids.includes(String(meal.id)))){const key=meal.linkGroup||'recipe:'+meal.id;if(seen.has(key))continue;seen.add(key);const name=document.createElement('div');name.textContent=meal.name||'Untitled meal';names.append(name)}parent.append(names);return names;
}
async function confirmDeleteRecipes(ids){
 // One delete dialog for all recipes (2026-11-24): reason radios + optional note; recipes go to Deleted recipes for 30 days.
 const expanded=selectedSharedRecipeIds(ids);if(!expanded.length)return null;
 const chosen=meals.filter(m=>expanded.includes(String(m.id))),single=new Set(chosen.map(m=>m.linkGroup||'recipe:'+m.id)).size===1,them=single?'it':'them';
 /* v592: nothing to ask for an empty recipe (no ingredients and no steps) or one named 'test': delete straight away (Undo still works) */
 const trivial=m=>{const blank=x=>!String(x??'').trim();return (/\btest\b/i.test(String(m.name||''))||(!(Array.isArray(m.ingredients)?m.ingredients:[]).some(x=>!blank(x))&&blank(Array.isArray(m.instructions)?m.instructions.join(''):m.instructions)))};
 if(chosen.length&&chosen.every(trivial))return {ids:expanded,reason:'cleanup',note:''};
 return new Promise(resolve=>{const d=recipeBulkDialog(single?'Delete this recipe?':'Delete these recipes?');d.overlay.classList.add('recipe-delete-dialog');appendBulkRecipeNames(d.panel,expanded);
 let reason=chosen.some(m=>recipeStatus(m)==='rotation')?'disliked':'cleanup';
 const why=document.createElement('div');why.className='recipe-delete-reasons';why.setAttribute('role','radiogroup');why.setAttribute('aria-label','Why are you deleting '+them+'?');
 const noteWrap=document.createElement('label');noteWrap.className='recipe-delete-note';const noteText=document.createElement('span');noteText.textContent='What didn’t you like? (optional)';const note=document.createElement('textarea');note.rows=2;note.maxLength=300;note.placeholder='e.g. too spicy, the kids skipped it';noteWrap.append(noteText,note);
 for(const [key,text]of [['disliked','Didn’t like it'],['cleanup','Just cleaning up']]){const label=document.createElement('label');label.className='recipe-bulk-choice';const radio=document.createElement('input');radio.type='radio';radio.name='recipe-delete-reason';radio.value=key;radio.checked=reason===key;radio.onchange=()=>{reason=key;noteWrap.hidden=key!=='disliked'};label.append(radio,document.createTextNode(text));why.append(label)}
 noteWrap.hidden=reason!=='disliked';
 const info=document.createElement('p');info.className='muted recipe-bulk-note';info.textContent='You can restore '+them+' from Settings › Deleted recipes for 30 days.';/* v795: warnings get their own line; the restore note is closable */const warn=document.createElement('p');warn.className='muted recipe-delete-warning';warn.textContent=[chosen.some(m=>m.linkGroup)?'Unselected shared recipes will not be deleted.':'',...chosen.filter(m=>m.spiceMix&&typeof spiceMixUserNames==='function'&&spiceMixUserNames(m).length>1).map(m=>'Used in: '+spiceMixUserNames(m).join(', ')+'.')].filter(Boolean).join(' ');warn.hidden=!warn.textContent;
 const actions=document.createElement('div');actions.className='meal-unified-actions';const yes=document.createElement('button'),no=document.createElement('button');yes.type=no.type='button';setIconButton(yes,'save','Confirm deletion');setIconButton(no,'cancel','Cancel deletion');let settled=false;const finish=value=>{if(settled)return;settled=true;d.close();resolve(value)};yes.onclick=()=>finish({ids:expanded,reason,note:reason==='disliked'?note.value.trim():''});no.onclick=()=>finish(null);actions.append(yes,no);d.panel.append(why,noteWrap,info,warn,actions);if(typeof dismissibleTip==='function')dismissibleTip(d.panel,info,'recipe-delete-restore-note');const observer=new MutationObserver(()=>{if(!d.overlay.isConnected){observer.disconnect();if(!settled){settled=true;resolve(null)}}});observer.observe(document.body,{childList:true});no.focus({preventScroll:true});});
}
async function deleteRecipeBulk(){const choice=await confirmDeleteRecipes(bulkRecipeSelected().map(m=>String(m.id)));if(!choice)return;try{deleteRecipesToBin(choice)}catch(error){await showAppMessage('Bulk delete could not be completed: '+error.message)}}

// Deleted recipes bin + dislikes (2026-11-24). Keys are literals so Settings can read them before this block runs.
// mealRotationDeletedRecipesV1: [{id,deletedAt,reason,note?,name,records:[{meal,index,selection}]}], purged after 30 days on app open.
// mealRotationRecipeDislikesV1: [{id,name,group,note?,date}] kept after purge; sent with Ask AI requests. Both are in captureState (Undo/Redo) and full backups.
function readRecipeBinList(key){try{const v=JSON.parse(localStorage.getItem(key)||'[]');return Array.isArray(v)?v.filter(x=>x&&typeof x==='object'&&!Array.isArray(x)):[]}catch(e){return []}}
function writeRecipeBinList(key,list){if(list.length)localStorage.setItem(key,JSON.stringify(list));else localStorage.removeItem(key)}
function deletedRecipes(){return readRecipeBinList('mealRotationDeletedRecipesV1')}
function recipeDislikes(){return readRecipeBinList('mealRotationRecipeDislikesV1')}
function purgeDeletedRecipes(now=Date.now()){const list=deletedRecipes(),keep=list.filter(entry=>!(now-Date.parse(entry.deletedAt)>=30*864e5));if(keep.length!==list.length)writeRecipeBinList('mealRotationDeletedRecipesV1',keep)}
try{purgeDeletedRecipes()}catch(e){}
// v593: deleting a recipe never re-fills today or an earlier day of the shown week. Those slots keep a frozen,
// name-only entry (a one-time 'once' slot flagged deletedRecipe; no ingredients, so nothing reaches Groceries).
// Upcoming days are re-planned as before. Slots go away with the week like any one-time meal.
function deletedRecipeFreezeTargets(ids){
 const today=cookingLocalDate(new Date()),out=[];
 for(const stored of mealPlans){const plan=stored.id===activePlanId?{...stored,weekdayCategories,weekdayMealOverrides,weekdayRecipeFilters}:stored,start=mealPlanWeekStart(plan);
  for(const entry of getDisplayedWeekdayMealsForPlan(plan)){if(!entry.meal||entry.meal.temporaryMeal||entry.scheduleOnly||!ids.has(String(entry.meal.id)))continue;
   if(cookingLocalDate(cookingDateInWeek(entry.day,start))>today)continue;
   out.push({planId:stored.id,day:entry.day,cat:entry.cat,name:String(entry.meal.name||'Untitled meal'),mealId:String(entry.meal.id)})}}
 return out;
}
function freezeDeletedRecipeSlots(targets){
 let changed=false;
 for(const t of targets){const plan=mealPlans.find(p=>p.id===t.planId);if(!plan)continue;const state=editableWeekSchedule(plan),key=temporarySlotKey(t.day,t.cat);if(state.slots[key])continue;
  state.slots[key]={kind:'once',meal:{id:'once-deleted-'+(crypto.randomUUID?.()||Date.now()+'-'+Math.random().toString(36).slice(2)),name:t.name,cat:t.cat||'@day',rotation:false,temporaryMeal:true,deletedRecipe:true,deletedFromId:t.mealId,ingredients:[]}};changed=true}
 return changed;
}
function restoreDeletedRecipeToDay(entryId,planId,day,cat,cardIdentity){
 // v594: one Undo step (restoreDeletedRecipe's snapshot): restore from Deleted recipes, then pin the restored recipe back
 // on this day's slot the same way a manual choice is stored (override + retained slot choice).
 let restored;
 try{restored=restoreDeletedRecipe(entryId)}catch(error){showAppMessage(error.message);return}
 const plan=mealPlans.find(p=>p.id===planId);
 if(restored&&plan&&cat&&cat!=='@day'&&cats.includes(cat)&&String(restored.cat)===String(cat)){
  if(planId===activePlanId)saveActiveMealPlan(false);
  const key=weekdaySlotKey(day,cat),id=String(restored.id);clearTemporarySlot(plan,day,cat);
  plan.weekdayMealOverrides={...plan.weekdayMealOverrides,[key]:id};plan.cycleRetainedSlots={...plan.cycleRetainedSlots,[key]:id};plan.cycleSlotChoices={...plan.cycleSlotChoices,[key]:{mealId:id,parentId:'',retain:true,substitution:true}};
  if(planId===activePlanId)weekdayMealOverrides={...plan.weekdayMealOverrides};
  saveActiveMealPlan();persist();
 }
 expandedPlanCards.delete(cardIdentity);renderList();
}
function unfreezeRestoredRecipeSlots(restoredIds){
 const ids=new Set(restoredIds.map(String));let changed=false;
 for(const plan of mealPlans){const slots=plan.weekSchedule?.slots;if(!slots)continue;for(const [key,item]of Object.entries(slots))if(item?.kind==='once'&&item.meal?.deletedRecipe&&ids.has(String(item.meal.deletedFromId))){delete slots[key];changed=true}}
 return changed;
}
function deleteRecipesToBin(choice,options={}){
 if(choice.reason!=='cleanup'&&meals.some(m=>m.leftoversCard&&choice.ids.map(String).includes(String(m.id))))try{localStorage.setItem(LEFTOVERS_CARD_KEY,'deleted')}catch(_){}/* v648: she deleted the Leftovers card on purpose */
 const ids=new Set(choice.ids.map(String)),selections=JSON.parse(localStorage.getItem('mealRotationSelectedIngredientsV1')||'{}'),groups=new Map();
 meals.forEach((meal,index)=>{if(!ids.has(String(meal.id))||meal._scheduledEditorDraft)return;const key=meal.linkGroup||'recipe:'+meal.id;if(!groups.has(key))groups.set(key,[]);groups.get(key).push({meal:JSON.parse(JSON.stringify(meal)),index,selection:Array.isArray(selections[String(meal.id)])?selections[String(meal.id)]:null})});
 saveActiveMealPlan();const freeze=options.noBin?[]:deletedRecipeFreezeTargets(ids);
 const top=history.at(-1),done=applyRecipeBulk([...ids],{delete:true},options);if(done===false)return false;
 if(options.noBin)return true;
 try{
  const now=new Date().toISOString(),stamp=Date.now(),bin=deletedRecipes(),dislikes=recipeDislikes(),disliked=choice.reason==='disliked',note=String(choice.note||'').trim().slice(0,300);
  [...groups.values()].forEach((records,i)=>{const first=records[0].meal,entryId='deleted-'+stamp+'-'+i+'-'+Math.random().toString(36).slice(2,8),name=String(first.name||'Untitled meal');bin.unshift({id:entryId,deletedAt:now,reason:disliked?'disliked':'cleanup',...(disliked&&note?{note}:{}),name,records});if(disliked)dislikes.unshift({id:entryId,name,group:String(first.cat||''),...(note?{note}:{}),date:now.slice(0,10)})});
  writeRecipeBinList('mealRotationDeletedRecipesV1',bin);if(disliked)writeRecipeBinList('mealRotationRecipeDislikesV1',dislikes);
 }catch(error){
  // Never delete without a way back: undo the deletion when the bin cannot be saved.
  if(history.at(-1)!==top){const target=JSON.parse(history.pop());restoreState(target)}
  throw Error('Deleted recipes could not be saved (storage may be full), so nothing was deleted.');
 }
 if(freeze.length&&freezeDeletedRecipeSlots(freeze)){persist();renderList()}/* v594: after the bin is saved, so the card can offer Restore */
 return true;
}
function restoreDeletedRecipe(entryId){
 const bin=deletedRecipes(),entry=bin.find(item=>item.id===entryId);if(!entry||!Array.isArray(entry.records)||!entry.records.length)throw Error('This recipe is no longer in Deleted recipes.');
 snapshot();
 const items=entry.records.filter(item=>item&&item.meal&&typeof item.meal==='object').map(item=>({...item,meal:JSON.parse(JSON.stringify(item.meal))})).sort((a,b)=>(a.index||0)-(b.index||0));
 // A copy goes back to its own group; copies whose group is gone are dropped unless none survive, then one returns to Unassigned.
 let kept=items.filter(item=>!item.meal.cat||cats.includes(item.meal.cat));if(!kept.length)kept=items.slice(0,1);
 const used=new Set(meals.map(m=>String(m.id))),linkTaken=entry.records.some(item=>item.meal?.linkGroup&&meals.some(m=>m.linkGroup===item.meal.linkGroup)),newLink=kept.length>1?(linkTaken?'linked-restored-'+Date.now():kept[0].meal.linkGroup||'linked-restored-'+Date.now()):'';
 const selections=JSON.parse(localStorage.getItem('mealRotationSelectedIngredientsV1')||'{}'),restored=[];
 for(const item of kept){const meal=item.meal;delete meal._scheduledEditorDraft;if(used.has(String(meal.id))||!(typeof meal.id==='number'||typeof meal.id==='string'))meal.id=id++;used.add(String(meal.id));if(Number.isFinite(Number(meal.id)))id=Math.max(id,Number(meal.id)+1);
  if(meal.cat&&!cats.includes(meal.cat))meal.cat='';if(!meal.cat){meal.rotation=false;meal.recipeStatus='up-next';delete meal.queuedCatV1;delete meal.rotationPromotionPriority}
  meal.linkGroup=newLink;meal.linkedMealIds=(Array.isArray(meal.linkedMealIds)?meal.linkedMealIds:[]).filter(other=>meals.some(m=>String(m.id)===String(other)));
  meals.splice(Math.min(Math.max(0,Number(item.index)||0),meals.length),0,meal);if(item.selection)selections[String(meal.id)]=item.selection;restored.push(meal)}
 localStorage.setItem('mealRotationSelectedIngredientsV1',JSON.stringify(selections));
 writeRecipeBinList('mealRotationDeletedRecipesV1',bin.filter(item=>item.id!==entryId));writeRecipeBinList('mealRotationRecipeDislikesV1',recipeDislikes().filter(item=>item.id!==entryId));
 unfreezeRestoredRecipeSlots(entry.records.map(item=>item?.meal?.id).filter(x=>x!=null));/* v593 */
 persist();renderList();return restored[0];
}
// "How was it?" (v459). A recipe being tried gets one quiet line on its This week card once its day has passed.
// Being tried = tryingV1 (auto-moved into rotation, or re-tried after Adjust with AI), a new AI recipe not cooked before
// this week, or a recipe in Not in rotation / Unassigned that was scheduled by hand and never answered (triedFeedbackV1).
const HOW_WAS_IT_KEY='mealRotationHowWasItV1';
function howWasItOn(){try{/* v638: an AI-only feature; it follows Show Ask AI */if(typeof aiFeaturesOn==='function'&&!aiFeaturesOn())return false;const v=localStorage.getItem(HOW_WAS_IT_KEY);if(v==='on'||v==='off')return v==='on';return true}catch(e){return false}}
function populateActionLabelsSetting(parent){const label=document.createElement('label');label.className='settings-display-option';const check=document.createElement('input');check.type='checkbox';check.setAttribute('role','switch');check.className='preference-switch';check.checked=actionLabelsOn();check.onchange=()=>{try{localStorage.setItem(ACTION_LABELS_KEY,check.checked?'on':'off')}catch(e){}applyActionLabels()};const copy=document.createElement('span');copy.className='settings-display-option-copy';const text=document.createElement('span');text.textContent='Show labels on meal actions';const help=document.createElement('small');help.className='settings-display-option-help';help.textContent='Turn off to show only the icons, in two rows of four.';copy.append(text,help);label.append(check,copy);parent.append(label);decoratePreferenceSwitches(label)}
function populateHowWasItSetting(parent){
 const label=document.createElement('label');label.className='settings-display-option settings-sub-option how-was-it-setting';const check=document.createElement('input');check.type='checkbox';check.setAttribute('role','switch');check.className='preference-switch';const aiOn=typeof aiFeaturesOn!=='function'||aiFeaturesOn();const saved=(()=>{try{return localStorage.getItem(HOW_WAS_IT_KEY)}catch(e){return null}})();check.checked=saved==='on'||saved!=='off'&&aiOn;check.disabled=!aiOn;label.classList.toggle('settings-option-disabled',!aiOn);
 check.onchange=()=>{try{localStorage.setItem(HOW_WAS_IT_KEY,check.checked?'on':'off')}catch(e){}renderList()};
 const copy=document.createElement('span');copy.className='settings-display-option-copy';const text=document.createElement('span');text.textContent='Ask how new recipes went';const help=document.createElement('small');help.className='settings-display-option-help';help.textContent='Your answers help Ask AI suggest recipes you’ll like.';copy.append(text,help);label.append(check,copy);parent.append(label);decoratePreferenceSwitches(label);
}
function howWasItDue(plan,meal){
 if(!meal||meal.temporaryMeal||meal._scheduledEditorDraft||!meals.includes(meal))return false;
 if(meal.tryingV1)return true;if(meal.triedFeedbackV1)return false;
 if(meal.aiRecipe===true){const last=recipeLastCookedTime(meal),start=mealPlanWeekStart(plan);return last===null||!start||last>=new Date(start).setHours(0,0,0,0)}
 return recipeStatus(meal)!=='rotation';
}
function appendHowWasItLine(body,plan,entry,date){
 if(!howWasItOn()||rotationWeekOffset!==0||!date)return;const today=new Date();today.setHours(0,0,0,0);if(new Date(date).setHours(0,0,0,0)>=today.getTime())return;
 const meal=meals.find(m=>String(m.id)===String(entry.meal?.id));if(!howWasItDue(plan,meal))return;
 const line=document.createElement('button');line.type='button';line.className='how-was-it-line how-was-it-star';line.setAttribute('aria-label','How was '+(meal.name||'it')+'?');line.title='How was it?';
 line.innerHTML='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m12 3 2.7 5.6 6.1.9-4.4 4.3 1 6.1L12 17l-5.4 2.9 1-6.1-4.4-4.3 6.1-.9z"/></svg>';
 for(const event of ['pointerdown','pointerup','touchstart','touchend','click','dblclick'])line.addEventListener(event,e=>e.stopPropagation());
 line.addEventListener('click',()=>openHowWasItDialog(meal));(body.querySelector('.plan-card-recipe,.inline-side-heading')||body).append(line);
}
function appendHowWasItSideLine(host,target,meal){const plan=mealPlans.find(p=>p.id===target?.planId);if(!plan||!meal||target.week)return;appendHowWasItLine(host,plan,{meal},cookingDateInWeek(target.day,mealPlanWeekStart(plan)))}
function howWasItPlace(meal){return meal.cat?meal.cat+' · '+recipeStatusLabel(recipeStatus(meal)):meal.aiRecipe?'AI recipes':'Unassigned'}
function openHowWasItDialog(meal){
 /* v735 (S62): a static dialog. Three answers, comments always open, the Good-but choices sit under it and are muted until it is chosen. */
 const id=String(meal.id),d=recipeBulkDialog('How was '+(meal.name||'it')+'?',null,true);d.overlay.classList.add('how-was-it-dialog');
 if(meal.tryingV1?.reason==='adjusted'){const p=document.createElement('p');p.className='muted';p.textContent='Adjusted with AI since you last made it.';d.panel.append(p)}
 let answer='',place='stay';const list=document.createElement('div');list.className='recipe-delete-reasons how-was-it-answers';list.setAttribute('role','radiogroup');list.setAttribute('aria-label','How was it?');
 const canRotate=!meal.cat||groupUsesRotation(meal.cat),lovedText=canRotate?'Loved it. Move to rotation.':'Loved it';
 const extra=document.createElement('div');extra.className='how-was-it-extra';
 const noteWrap=document.createElement('label');noteWrap.className='recipe-delete-note';const noteText=document.createElement('span');noteText.textContent='Comments (optional)';const note=document.createElement('textarea');note.rows=2;note.maxLength=300;note.placeholder='e.g. too salty, needs more sauce';noteWrap.append(noteText,note);
 const places=document.createElement('div');places.className='how-was-it-places is-muted';places.setAttribute('role','radiogroup');places.setAttribute('aria-label','Where it goes');
 const placeInputs=[];for(const [value,text]of [['stay','Leave it where it is ('+howWasItPlace(meal)+')'],['up-next','Move to Paused']]){if(value==='up-next'&&meal.cat&&(recipeStatus(meal)!=='rotation'||!groupUsesRotation(meal.cat)))continue;const l=document.createElement('label');l.className='recipe-bulk-choice';const r=document.createElement('input');r.type='radio';r.name='how-was-it-place';r.checked=place===value;r.onchange=()=>{place=value;sync()};placeInputs.push(r);l.append(r,document.createTextNode(text));places.append(l)}
 let groupWrap=null,group=null;if(!meal.cat){groupWrap=document.createElement('label');groupWrap.className='how-was-it-group is-muted';const groupText=document.createElement('span');groupText.textContent='Which group?';group=document.createElement('select');group.setAttribute('aria-label','Which group?');const blank=document.createElement('option');blank.value='';blank.textContent='Choose a group';group.append(blank);for(const cat of masterGroupDisplayOrder().filter(c=>cats.includes(c))){const o=document.createElement('option');o.value=cat;o.textContent=cat;group.append(o)}groupWrap.append(groupText,group)}
 const adjust=document.createElement('button');adjust.type='button';adjust.className='how-was-it-ai';setIconButton(adjust,'sparkle','Adjust with AI');const aiOn=typeof aiFeaturesOn==='function'&&aiFeaturesOn();if(!aiOn)adjust.style.display='none';
 const error=document.createElement('p');error.className='recipe-bulk-error';error.setAttribute('role','status');
 const needsGroup=()=>!meal.cat&&((answer==='loved'&&canRotate)||answer==='adjust'&&place==='up-next');
 const sync=()=>{error.textContent='';const good=answer==='adjust';places.classList.toggle('is-muted',!good);placeInputs.forEach(r=>{r.disabled=!good});if(groupWrap){groupWrap.classList.toggle('is-muted',!needsGroup());group.disabled=!needsGroup()}adjust.disabled=answer!=='adjust';adjust.style.opacity=adjust.disabled?'.4':'';const talk=answer==='adjust'||answer==='no';note.disabled=!talk;noteWrap.classList.toggle('is-muted',!talk)};
 const rows=[];for(const [key,text]of [['loved',lovedText],['adjust','Good, but…'],['no','Not for us. Delete from recipes.']]){const l=document.createElement('label');l.className='recipe-bulk-choice';const r=document.createElement('input');r.type='radio';r.name='how-was-it-answer';r.value=key;r.onchange=()=>{answer=key;sync()};l.append(r,document.createTextNode(text));list.append(l);if(key==='adjust')list.append(places)}
 const actions=document.createElement('div');actions.className='meal-unified-actions';const save=document.createElement('button'),cancel=document.createElement('button');save.type=cancel.type='button';setIconButton(save,'save','Save answer');setIconButton(cancel,'cancel','Cancel');cancel.onclick=d.close;
 const commit=(usingAi=false)=>{
  if(!answer)throw Error('Choose an answer.');if(needsGroup()&&!group.value)throw Error('Choose a group.');
  const current=meals.find(m=>String(m.id)===id);if(!current)throw Error('This recipe is no longer saved.');
  const text=answer==='loved'?'':note.value.trim().slice(0,300),date=cookingLocalDate(new Date());
  const toRotation=answer==='loved'&&canRotate,toIdeas=answer==='adjust'&&place==='up-next';
  if(!current.cat&&(toRotation||toIdeas))applyRecipeBulk([id],{category:group.value,status:toRotation?'rotation':'up-next',...(toIdeas?{upNextStar:true}:{})});
  else if(toRotation&&recipeStatus(current)!=='rotation')promoteMealToRotation(current);
  else if(toIdeas)applyRecipeBulk([id],{status:'up-next',upNextStar:true});
  else snapshot();
  const record=meals.find(m=>String(m.id)===id);if(!record)return null;
  const patch={tryingV1:undefined,triedFeedbackV1:{answer,date,...(text?{note:text}:{})}};
  if(answer==='adjust'&&!usingAi){patch.needsTweaking=true;if(text)patch.needsTweakingNote=text}/* with AI the recipe is not marked Needs Adjusting; the AI adjusts it *//* with AI the comment only goes to the AI */
  assignSharedRecipeFields(record,patch);persist();renderList();return record;
 };
 save.onclick=async()=>{try{if(answer==='no'){const text=note.value.trim().slice(0,300);if(await appDialog('Delete this recipe?',null,'confirm',[],'It moves to Settings › Deleted recipes for 30 days.')!==true)return;if(deleteRecipesToBin({ids:[id],reason:'disliked',note:text})===false)throw Error('The recipe could not be deleted.');renderList();d.close();return}commit();d.close()}catch(e){error.textContent=e.message}};
 adjust.onclick=()=>{try{const text=note.value.trim(),record=commit(true);d.close();if(record)openAiCardFromRecipe('convert',record,{extra:text,chosenId:String(record.id),autoSend:true})}catch(e){error.textContent=e.message}};
 extra.append(noteWrap,...(groupWrap?[groupWrap]:[]));
 actions.append(save,adjust,cancel);d.panel.append(list,extra,error,actions);sync();
}
// Saving the AI's changes after Adjust with AI clears Needs adjusting and asks again after the next cook.
function howWasItAfterAiAdjust(original){if(original?.triedFeedbackV1?.answer!=='adjust'&&original?.needsTweaking!==true)return;assignSharedRecipeFields(original,{needsTweaking:undefined,needsTweakingNote:undefined,tryingV1:{reason:'adjusted',date:cookingLocalDate(new Date())}})}
function howWasItAiLines(){const seen=new Set(),out=[];for(const m of meals){const f=m.triedFeedbackV1,k=String(m.name||'').trim().toLowerCase();if(!f||f.answer==='no'||!k||seen.has(k))continue;seen.add(k);out.push([String(f.date||''),'- '+m.name+': '+({loved:'loved it',keep:'liked it',adjust:'good, but needs changes'}[f.answer]||'tried it')+(f.note?' ('+f.note+')':'')])}return out.sort((a,b)=>b[0].localeCompare(a[0])).slice(0,20).map(x=>x[1])}
function removeRecipeDislike(dislikeId){snapshot();writeRecipeBinList('mealRotationRecipeDislikesV1',recipeDislikes().filter(item=>item.id!==dislikeId))}
function deletedRecipesSettingsGroup(){
 const group=makeSettingsGroup('deleted','Deleted recipes'),body=document.createElement('div');body.className='deleted-recipes-settings';group.content.append(body);
 let dislikesOpen=false;const dateLabel=value=>{const t=Date.parse(value);return Number.isFinite(t)?new Date(t).toLocaleDateString(undefined,{month:'short',day:'numeric'}):''};
 const draw=()=>{body.replaceChildren();try{purgeDeletedRecipes()}catch(e){}
  const hint=document.createElement('p');hint.className='muted';hint.textContent='Deleted recipes are kept for 30 days, then removed for good.';body.append(hint);
  const bin=deletedRecipes();if(!bin.length){const empty=document.createElement('p');empty.className='muted deleted-recipes-empty';empty.textContent='No deleted recipes.';body.append(empty)}
  for(const entry of bin){const row=document.createElement('div');row.className='deleted-recipe-row';const text=document.createElement('div');text.className='deleted-recipe-text';const name=document.createElement('span');name.className='deleted-recipe-name';name.textContent=entry.name||'Untitled meal';const meta=document.createElement('small');meta.className='muted';const groupName=entry.records?.[0]?.meal?.cat;meta.textContent=[dateLabel(entry.deletedAt),entry.reason==='disliked'?'Didn’t like it':'Cleaning up',groupName||'Unassigned'].filter(Boolean).join(' · ');text.append(name,meta);
   const restore=document.createElement('button');restore.type='button';restore.className='smallbtn deleted-recipe-restore';restore.textContent='Restore';restore.setAttribute('aria-label','Restore '+(entry.name||'recipe'));restore.onclick=async()=>{try{const meal=restoreDeletedRecipe(entry.id);draw();showServingUndoToast((meal?.name||'Recipe')+' restored to '+(meal?.cat||'Unassigned'),draw)}catch(error){await showAppMessage('Recipe could not be restored: '+error.message);draw()}};row.append(text,restore);body.append(row)}
  const dislikes=recipeDislikes();if(dislikes.length){const head=document.createElement('button');head.type='button';head.className='deleted-recipes-subhead deleted-dislikes-toggle';head.setAttribute('aria-expanded',String(dislikesOpen));head.innerHTML='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m6 9 6 6 6-6"/></svg>';const label=document.createElement('span');label.textContent='Meals we didn’t like ('+dislikes.length+')';head.prepend(label);head.onclick=()=>{dislikesOpen=!dislikesOpen;draw()};body.append(head);if(!dislikesOpen)return;const sub=document.createElement('p');sub.className='muted';sub.textContent='Sent with Ask AI requests so it avoids similar meals.';body.append(sub);
   for(const item of dislikes){const row=document.createElement('div');row.className='deleted-recipe-row';const text=document.createElement('div');text.className='deleted-recipe-text';const name=document.createElement('span');name.className='deleted-recipe-name';name.textContent=item.name;const meta=document.createElement('small');meta.className='muted';meta.textContent=[item.note,item.group].filter(Boolean).join(' · ');text.append(name);if(meta.textContent)text.append(meta);const remove=document.createElement('button');remove.type='button';remove.className='iconbtn';setIconButton(remove,'delete','Remove '+item.name+' from meals we didn’t like');remove.onclick=()=>{removeRecipeDislike(item.id);draw()};row.append(text,remove);body.append(row)}}
 };
 draw();group.details.addEventListener('toggle',()=>{if(group.details.open)draw()});return group.details;
}

function newMealGroupButton(onCreated){
 const add=document.createElement('button');add.type='button';add.className='smallbtn';add.textContent='+ New Group';add.style.minHeight='44px';add.setAttribute('aria-haspopup','dialog');
 add.onclick=()=>{
  const prompt=recipeBulkDialog('New group');
  const field=document.createElement('input');field.type='text';field.setAttribute('aria-label','New group name');field.className='recipe-bulk-new-group';
  const error=document.createElement('p');error.className='recipe-bulk-error';error.setAttribute('role','alert');
  const buttons=document.createElement('div');buttons.className='meal-unified-actions';
  const create=document.createElement('button');create.type='button';setIconButton(create,'save','Create group');
  const close=document.createElement('button');close.type='button';setIconButton(close,'cancel','Cancel new group');close.onclick=prompt.close;
  create.onclick=()=>{
   let group;
   try{group=createMealGroup(field.value)}
   catch(problem){error.textContent=problem.message;field.focus({preventScroll:true});return}
   prompt.close();onCreated(group);
  };
  field.onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();create.click()}};
  buttons.append(create,close);prompt.panel.append(field,error,buttons);field.focus({preventScroll:true});
 };
 return add;
}
function chooseBulkValue(title,value,options,onSelect,allowNewGroup=false,returnFocus=null,instant=false){
 const d=recipeBulkDialog(title,returnFocus),list=document.createElement('div');list.className='recipe-bulk-choice-list';let draft=value;
 function draw(){list.replaceChildren();for(const [key,text]of options()){const label=document.createElement('label');label.className='recipe-bulk-choice';const check=document.createElement('input');check.type='radio';check.name='bulk-choice';check.checked=draft===key;check.value=key;check.onchange=()=>{draft=key;if(instant){try{onSelect(key);d.close()}catch(error){showAppMessage('Bulk update could not be completed: '+error.message)}}};label.append(check,document.createTextNode(text));list.append(label)}}
 const actions=document.createElement('div');actions.className='meal-unified-actions';const save=document.createElement('button');save.type='button';setIconButton(save,'save','Confirm '+title.toLowerCase());const cancel=document.createElement('button');cancel.type='button';setIconButton(cancel,'cancel','Cancel '+title.toLowerCase());save.onclick=()=>{try{onSelect(draft);d.close()}catch(error){showAppMessage('Bulk update could not be completed: '+error.message)}};cancel.onclick=d.close;actions.append(...(instant?[]:[save]),cancel);d.panel.append(list);
 if(allowNewGroup)d.panel.append(newMealGroupButton(group=>{onSelect(group);d.close();bulkRecipeRender()}));
 d.panel.append(actions);draw();cancel.focus({preventScroll:true});
}
function bulkChoiceField(parent,label,options,onChange,allowNewGroup=false){
 const wrapper=document.createElement('div');wrapper.className='recipe-bulk-field';const title=document.createElement('span');title.textContent=label;const button=document.createElement('button');button.type='button';button.className='recipe-bulk-value';button.setAttribute('aria-label',label);button.setAttribute('aria-haspopup','dialog');let value='';const field={get value(){return value}};
 function set(next){value=next;button.textContent=options().find(([key])=>key===next)?.[1]||'Unchanged';onChange()}
 button.textContent='Unchanged';button.onclick=()=>chooseBulkValue(label,value,options,set,allowNewGroup);wrapper.append(title,button);parent.append(wrapper);return field;
}

function chooseBulkGroups(value,onSelect,returnFocus){
 const sourceGroup=recipeBulkSourceGroup??'',ids=bulkRecipeSelected().map(m=>String(m.id));if(!ids.length)return;/* v655: a selection with no source group (started from an In rotation row) still opens Move */
 const d=recipeBulkDialog('Meal groups',returnFocus),list=document.createElement('div');list.className='recipe-bulk-choice-list bulk-group-destinations';const changes={...(value?.changes||{})},pending=[...(value?.newGroups||[])];
 const plus=document.createElement('button');plus.type='button';plus.className='dialog-heading-add';setIconButton(plus,'add','New group');d.panel.firstElementChild.append(plus);
 const newRow=document.createElement('div');newRow.className='bulk-new-group-row';newRow.hidden=true;const field=document.createElement('input');field.type='text';field.setAttribute('aria-label','New group');const create=document.createElement('button');create.type='button';setIconButton(create,'save','Create group');newRow.append(field,create);
 const error=document.createElement('p');error.className='recipe-bulk-error';error.setAttribute('role','status');plus.onclick=()=>{newRow.hidden=false;field.focus({preventScroll:true})};create.onclick=()=>{try{const name=validateNewMealGroupName(field.value,[...cats,...pending]);pending.push(name);changes[name]=true;startChecked.add(name);field.value='';newRow.hidden=true;error.textContent='';draw()}catch(problem){error.textContent=problem.message}};
 const actions=document.createElement('div');actions.className='meal-unified-actions';const save=document.createElement('button'),cancel=document.createElement('button');save.type=cancel.type='button';setIconButton(save,'save','Confirm meal groups');setIconButton(cancel,'cancel','Cancel meal groups');cancel.onclick=d.close;
 const openSections=new Set();
 /* v592: groups holding the picked meals sort to the top ONCE at open (never while tapping); a one-line summary shows where the meals will be */
 const groupsNow=()=>[...new Set([...masterOrderedGroups([...cats]),...pending].filter(Boolean))];
 const inGroup=(id,g)=>sharedRecipeMembers(meals.find(m=>String(m.id)===id)).some(m=>m.cat===g);
 const effective=g=>Object.hasOwn(changes,g)?changes[g]:ids.every(id=>inGroup(id,g));
 const startChecked=new Set(groupsNow().filter(effective));
 const summary=document.createElement('p');summary.className='muted bulk-group-summary';summary.setAttribute('role','status');
 function paintSummary(){const all=groupsNow(),on=all.filter(effective),part=all.filter(g=>!Object.hasOwn(changes,g)&&!effective(g)&&ids.some(id=>inGroup(id,g)));summary.textContent='Will be in: '+(on.length?on.join(', '):'no group')+(part.length?' · some meals also in '+part.join(', '):'')}
 function draw(){list.replaceChildren();const order=masterOrderedGroups([...cats]);const used=new Set([weekdayCategories,...mealPlans.map(p=>p.weekdayCategories)].flatMap(map=>Object.values(map||{}).flatMap(v=>Array.isArray(v)?v:[v])).filter(c=>cats.includes(c)));const weekly=new Set([...cats.filter(c=>groupUsesRotation(c)),...used]);const flat=[...new Set([...order,...pending].filter(Boolean))].sort((a,b)=>Number(startChecked.has(b))-Number(startChecked.has(a)));
 const sections=[['Weekly groups',flat.filter(c=>weekly.has(c))],['Other groups',flat.filter(c=>!weekly.has(c))]].filter(x=>x[1].length);
 for(const [title,groups]of sections){const box=document.createElement('section');box.className='bulk-group-section';const head=document.createElement('button');head.type='button';head.className='bulk-group-section-head';const body=document.createElement('div');body.className='bulk-group-section-body';
  if(groups.some(g=>Object.hasOwn(changes,g)?changes[g]:ids.every(id=>sharedRecipeMembers(meals.find(m=>String(m.id)===id)).some(m=>m.cat===g))))openSections.add(title);
  const sync=()=>{const open=openSections.has(title);head.setAttribute('aria-expanded',String(open));body.hidden=!open};head.innerHTML='<span class="bulk-group-section-name"></span><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 9l6 6 6-6"/></svg>';head.firstChild.textContent=title;head.onclick=()=>{openSections.has(title)?openSections.delete(title):openSections.add(title);sync()};sync();box.append(head,body);list.append(box);
  for(const group of groups){const memberships=ids.map(id=>sharedRecipeMembers(meals.find(m=>String(m.id)===id)).some(m=>m.cat===group)),allIn=memberships.every(Boolean),some=memberships.some(Boolean);const label=document.createElement('label');label.className='recipe-bulk-choice';const check=document.createElement('input');check.type='checkbox';check.checked=Object.hasOwn(changes,group)?changes[group]:allIn;check.indeterminate=!Object.hasOwn(changes,group)&&some&&!allIn;check.onchange=()=>{changes[group]=check.checked;check.indeterminate=false;paintSummary()};const text=document.createElement('span');text.textContent=group;label.append(check,text);body.append(label)}}paintSummary()}
 save.onclick=()=>{try{onSelect({sourceGroup,changes:Object.fromEntries(Object.entries(changes).filter(([name,checked])=>!pending.includes(name)||checked)),groups:[],add:false,remove:false,newGroups:pending.filter(name=>changes[name]===true)});d.close()}catch(problem){error.textContent='Bulk update could not be completed: '+problem.message}};actions.append(save,cancel);d.panel.append(newRow,list,error,summary,actions);draw();cancel.focus({preventScroll:true});
}
function openRecipeBulkEditor(moveOnly=false){
 const ids=bulkRecipeSelected().map(m=>String(m.id));if(!ids.length||recipeBulkSourceGroup===null)return;const d=recipeBulkDialog(moveOnly?'Move recipes':'Edit recipes'),body=document.createElement('div');body.className='recipe-bulk-fields';appendBulkRecipeNames(body,ids);
 let groupChange=null,rotation='';const group=document.createElement('button'),status=document.createElement('button');for(const button of [group,status]){button.type='button';button.className='recipe-bulk-value recipe-bulk-picker';button.setAttribute('aria-haspopup','dialog')}
 group.setAttribute('aria-label','Meal groups');status.setAttribute('aria-label','Rotation status');body.append(group,status);
 const actions=document.createElement('div');actions.className='meal-unified-actions';const apply=document.createElement('button'),cancel=document.createElement('button');apply.type=cancel.type='button';setIconButton(apply,'save','Apply to selected recipes');setIconButton(cancel,'cancel','Cancel bulk edit');cancel.onclick=d.close;actions.append(apply,cancel);d.panel.append(body,actions);
 function changed(){const summary=[];if(groupChange?.add)summary.push('Add to '+groupChange.groups.join(', '));if(groupChange?.remove)summary.push('Remove from '+groupChange.sourceGroup);group.textContent=summary.join(' · ')||'Meal groups';status.textContent=rotation===''?'Rotation status':recipeStatusLabel(rotation);apply.disabled=!bulkGroupChangePending(ids,groupChange)&&!ids.some(key=>rotation!==''&&recipeStatus(meals.find(meal=>String(meal.id)===key))!==rotation)}
 group.onclick=()=>chooseBulkGroups(groupChange,value=>{groupChange=value;changed()},()=>group);
 status.onclick=()=>chooseBulkValue('Rotation status',rotation,()=>[['','Keep existing'],...recipeStatusChoices()],value=>{rotation=value;changed()},false,()=>status);
 apply.onclick=async()=>{if(recipeBulkBusy)return;apply.disabled=true;try{const patch=rotation===''?{}:{status:rotation};if(rotation==='rotation'&&!await confirmRegularsMove(ids.map(id=>meals.find(m=>String(m.id)===String(id))))){d.overlay.isConnected&&changed();return}const change=groupChange&&{...groupChange,groups:groupChange.add?groupChange.groups:[],newGroups:groupChange.add?groupChange.newGroups.filter(name=>groupChange.groups.includes(name)):[]};applyRecipeBulk(ids,patch,bulkGroupChangePending(ids,change)?{bulkGroups:change}:{});d.close()}catch(error){await showAppMessage('Bulk update could not be completed: '+error.message)}finally{if(d.overlay.isConnected)changed()}};changed();cancel.focus({preventScroll:true});
}

function upNextPeerIds(meal){return new Set(sharedRecipeMembers(meal).map(m=>String(m.id)))}
function placeUpNextFirst(meal){
 if(!meal)return;
 const order=normalizedUpNextOrder(),ids=upNextPeerIds(meal),block=order.filter(id=>ids.has(id)),rest=order.filter(id=>!ids.has(id));
 let index=meal.upNextStar===true?0:rest.findIndex(id=>meals.find(m=>String(m.id)===id)?.upNextStar!==true);if(index<0)index=rest.length;
 rest.splice(index,0,...block);localStorage.setItem(UP_NEXT_ORDER_KEY,JSON.stringify(rest));
}
function upNextOrderable(meal){return recipeStatus(meal)==='up-next'||!groupUsesRotation(meal.cat)}/* v729 (S53): meals in a group that does not use the weekly rotation can be reordered by hand too */
function reorderUpNextRecipe(meal,target,before){
 if(meal&&target&&upNextOrderable(meal)&&upNextOrderable(target)&&meal.upNextStar!==target.upNextStar){aiToast('Pinned meals stay above unpinned ones.');renderList();return}/* v646: say why a drag across the pinned line did nothing */
 if(!meal||!target||!upNextOrderable(meal)||!upNextOrderable(target))return;
 const state=captureState(),order=normalizedUpNextOrder(),ids=upNextPeerIds(meal),targets=upNextPeerIds(target),block=order.filter(id=>ids.has(id)),rest=order.filter(id=>!ids.has(id));
 const indexes=rest.map((id,i)=>targets.has(id)?i:-1).filter(i=>i>=0);if(!indexes.length)return;
 rest.splice(before?Math.min(...indexes):Math.max(...indexes)+1,0,...block);
 try{localStorage.setItem(UP_NEXT_ORDER_KEY,JSON.stringify(rest));snapshot(state);renderList()}catch(error){showAppMessage('Order of paused meals could not be saved. '+error.message)}
}
/* v650: the pin sits level with the name line (and its chevron) whether the row is open or closed, one line or two */
function alignUpNextPin(row){const pin=row?.isConnected&&row.querySelector(':scope>.recipe-up-next-star'),line=pin&&row.querySelector('.shared-meal-name-line');if(!line)return;const l=line.getBoundingClientRect();if(!l.height)return;pin.style.setProperty('align-self','start','important');pin.style.setProperty('margin-top','0px','important');const p=pin.getBoundingClientRect();pin.style.setProperty('margin-top',Math.round((l.top+l.height/2)-(p.top+p.height/2))+'px','important')}
function upNextStarButton(meal){
 const button=document.createElement('button');button.type='button';button.className='recipe-personal-icon recipe-up-next-star';button.dataset.upNextStar=String(meal.id);button.setAttribute('aria-pressed',String(meal.upNextStar===true));
 const label=meal.upNextStar===true?'Unpin recipe':'Pin recipe';button.title=label;button.setAttribute('aria-label',label);
 button.innerHTML='<svg viewBox="-3 -3 30 30" aria-hidden="true" fill="'+(meal.upNextStar===true?'currentColor':'none')+'" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><g transform="rotate(-45 12 12)"><path d="M9 10.76a2 2 0 0 1-1.11 1.79l-1.78.9A2 2 0 0 0 5 15.24V16a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1v-.76a2 2 0 0 0-1.11-1.79l-1.78-.9A2 2 0 0 1 15 10.76V7a1 1 0 0 1 1-1 2 2 0 0 0 0-4H8a2 2 0 0 0 0 4 1 1 0 0 1 1 1z"/><path d="M12 17v5" fill="none"/></g></svg>';
 button.onclick=e=>{e.preventDefault();e.stopPropagation();try{applyRecipeBulk([String(meal.id)],{upNextStar:meal.upNextStar!==true},{upNextFirst:String(meal.id)})}catch(error){showAppMessage('Pin could not be saved. '+error.message)}};
 for(const event of ['pointerdown','pointerup','touchstart','touchend','dblclick'])button.addEventListener(event,e=>e.stopPropagation());return button;
}
// Same hold threshold, ghost styling and edge scrolling as group dragging.
// Only movement after the hold claims scrolling; a stationary hold retains selection access.
function installUpNextDragging(wrap){
 const events=new AbortController(),signal=events.signal,previousCleanup=masterGroupDragCleanup;let gesture=null,suppressClick=false;
 const on=(target,event,handler,options={})=>target.addEventListener(event,handler,{...options,signal});
 const eligible=target=>{
  if(editId!==null||document.querySelector('[role="dialog"]'))return null;if(recipeBulkMode&&!target.closest('.organize-drag-handle'))return null;
  const row=target.closest('.master-category-meal[data-up-next-star],.master-category-meal[data-queue-row]');if(!row)return null;
  const control=target.closest('button,a,input,select,textarea,summary,[contenteditable="true"]');
  if(control&&!control.classList.contains('master-category-meal-name')&&!control.classList.contains('organize-drag-handle'))return null;
  return row;
 };
 const placePinLine=body=>{if(!body.querySelector(':scope>.pin-divider-above,:scope>.pin-caption-above'))return;let prev=null;for(const row of body.querySelectorAll(':scope>.master-category-meal')){row.classList.toggle('pin-divider-above',!!prev&&prev.dataset.upNextStar==='true'&&row.dataset.upNextStar==='false');prev=row}};/* v649: the line stays between the last pinned and first unpinned slot while dragging */
 const arrange=drag=>{for(const row of drag.order)drag.body.insertBefore(row,drag.after);placePinLine(drag.body)};
 const end=(cancel=false)=>{
  const drag=gesture;if(!drag)return;gesture=null;clearTimeout(drag.timer);cancelAnimationFrame(drag.frame);
  const active=drag.phase==='drag',held=drag.phase==='held';
  if(active){if(cancel){for(const row of drag.allBefore)drag.body.append(row);placePinLine(drag.body)}drag.row.classList.remove('master-group-dragging');drag.ghost.remove()}
  if(drag.source==='pointer'&&wrap.hasPointerCapture(drag.id))wrap.releasePointerCapture(drag.id);
  if(active||held||cancel)suppressClick=true;
  if(active&&!cancel){const from=drag.before.indexOf(drag.row),to=drag.order.indexOf(drag.row);if(from!==to){const target=drag.order[to+(to<from?1:-1)],meal=meals.find(m=>String(m.id)===drag.row.dataset.mealId),other=meals.find(m=>String(m.id)===target?.dataset.mealId);if(drag.row.dataset.queueRow)reorderQueueRecipe(meal,other,to<from);else{if(drag.row.closest('[data-recipe-section="up-next"]')&&pausedSortKey()!=='manual'){seedManualPausedOrder(meal.cat);setPausedSortKey('manual')}/* v652: dragging a sorted Paused list switches it to your own order */reorderUpNextRecipe(meal,other,to<from)}}}
  else if(held&&!cancel){const meal=meals.find(m=>String(m.id)===drag.row.dataset.mealId);beginRecipeBulk(meal,drag.row.closest('.master-category-card').dataset.category)}
 };
 masterGroupDragCleanup=()=>{end(true);events.abort();previousCleanup?.()};
 const frame=now=>{
  const drag=gesture;if(drag?.phase!=='drag')return;
  const elapsed=Math.min(40,drag.last?now-drag.last:16.7)/16.7;drag.last=now;
  const edge=65,velocity=drag.y<edge?-Math.min(14,(edge-drag.y)/3):drag.y>innerHeight-edge?Math.min(14,(drag.y-innerHeight+edge)/3):0;
  if(velocity){window.scrollBy(0,velocity*elapsed);drag.direction=Math.sign(velocity)}
  drag.ghost.style.top=Math.max(4,Math.min(innerHeight-drag.height-4,drag.y-drag.offset))+'px';
  const index=drag.order.indexOf(drag.row),next=drag.order[index+(drag.direction>0?1:-1)];
  if(drag.direction&&next){const box=next.getBoundingClientRect();if(drag.direction>0?drag.y>box.top+box.height/2:drag.y<box.top+box.height/2){drag.order.splice(index,1);drag.order.splice(index+(drag.direction>0?1:-1),0,drag.row);arrange(drag)}}
  else if(drag.direction&&!next&&!drag.warned&&!drag.row.dataset.queueRow){/* v648: the drag only moves within pinned or unpinned meals, so say why it stops at the line */const beyond=drag.direction>0?drag.row.nextElementSibling:drag.row.previousElementSibling;if(beyond?.classList.contains('master-category-meal')&&beyond.dataset.upNextStar!==undefined&&beyond.dataset.upNextStar!==drag.row.dataset.upNextStar){const box=beyond.getBoundingClientRect();if(drag.direction>0?drag.y>box.top+box.height/3:drag.y<box.bottom-box.height/3){drag.warned=true;aiToast('Pinned meals stay above unpinned ones.')}}}
  drag.frame=requestAnimationFrame(frame);
 };
 const activate=drag=>{
  if(gesture!==drag||drag.phase!=='held')return;
  drag.body=drag.row.parentElement;drag.allBefore=[...drag.body.children];drag.before=[...drag.body.querySelectorAll(':scope>.master-category-meal')].filter(row=>row.dataset.upNextStar===drag.row.dataset.upNextStar&&row.dataset.queueRow===drag.row.dataset.queueRow&&row.getClientRects().length);drag.order=[...drag.before];drag.after=drag.before.at(-1)?.nextSibling||null;
  if(drag.before.length<2){drag.phase='scroll';return}
  drag.phase='drag';suppressClick=true;const box=drag.row.getBoundingClientRect();drag.height=box.height;drag.offset=Math.max(8,Math.min(box.height-8,drag.startY-box.top));
  drag.ghost=drag.row.cloneNode(true);drag.ghost.classList.remove('pin-divider-above','pin-caption-above');drag.ghost.classList.add('master-group-drag-ghost');drag.ghost.setAttribute('aria-hidden','true');drag.ghost.inert=true;for(const node of drag.ghost.querySelectorAll('[id]'))node.removeAttribute('id');
  drag.ghost.style.cssText='position:fixed;left:'+box.left+'px;top:'+box.top+'px;width:'+box.width+'px;height:'+box.height+'px;pointer-events:none;z-index:10010;background:#fff';(wrap.closest('.master-categories')||wrap).append(drag.ghost);drag.row.classList.add('master-group-dragging');
  if(drag.source==='pointer')wrap.setPointerCapture(drag.id);drag.frame=requestAnimationFrame(frame);
 };
 const begin=(target,x,y,source,id)=>{
  suppressClick=false;const row=eligible(target);if(!row)return;
  const drag={row,source,id,startX:x,startY:y,y,previousY:y,scroll:scrollY,phase:target.closest('.organize-drag-handle')?'held':'pending'};gesture=drag;
  drag.timer=setTimeout(()=>{if(gesture===drag&&drag.phase==='pending')drag.phase=Math.abs(scrollY-drag.scroll)>3?'scroll':'held'},550);
 };
 const move=(x,y,event)=>{
  const drag=gesture;if(!drag)return;const distance=Math.hypot(x-drag.startX,y-drag.startY);
  if(drag.phase==='pending'&&distance>8){clearTimeout(drag.timer);drag.phase='scroll'}
  if(drag.phase==='held'&&distance>8)activate(drag);
  if(drag.phase!=='drag')return;
  if(event.cancelable===false){end(true);return}event.preventDefault();event.stopImmediatePropagation();
  const delta=y-drag.previousY;if(delta)drag.direction=Math.sign(delta);drag.previousY=y;drag.y=y;
 };
 on(wrap,'touchstart',e=>{if(gesture||e.touches.length!==1){end(true);return}const t=e.changedTouches[0];begin(e.target,t.clientX,t.clientY,'touch',t.identifier);if(gesture&&e.target.closest('.organize-drag-handle,.organize-row-status'))e.preventDefault()},{passive:false});
 on(document,'touchmove',e=>{const drag=gesture;if(drag?.source!=='touch')return;const t=[...e.changedTouches].find(t=>t.identifier===drag.id);if(t)move(t.clientX,t.clientY,e)},{capture:true,passive:false});
 on(document,'touchend',e=>{const drag=gesture;if(drag?.source!=='touch'||![...e.changedTouches].some(t=>t.identifier===drag.id))return;if(['drag','held'].includes(drag.phase)){if(e.cancelable)e.preventDefault();e.stopImmediatePropagation()}end()},{capture:true,passive:false});
 on(document,'touchcancel',()=>{if(gesture?.source==='touch')end(true)},{capture:true});
 on(wrap,'pointerdown',e=>{if(e.pointerType==='touch'||e.button!==0)return;if(gesture){end(true);return}begin(e.target,e.clientX,e.clientY,'pointer',e.pointerId)});
 on(document,'pointermove',e=>{if(gesture?.source==='pointer'&&gesture.id===e.pointerId)move(e.clientX,e.clientY,e)},{capture:true,passive:false});
 on(document,'pointerup',e=>{const drag=gesture;if(drag?.source!=='pointer'||drag.id!==e.pointerId)return;if(['drag','held'].includes(drag.phase)){e.preventDefault();e.stopImmediatePropagation()}end()},{capture:true});
 on(document,'pointercancel',e=>{if(gesture?.source==='pointer'&&gesture.id===e.pointerId)end(true)},{capture:true});
 on(wrap,'lostpointercapture',e=>{if(e.target===wrap&&gesture?.source==='pointer'&&gesture.id===e.pointerId)end(true)});
 on(wrap,'click',e=>{if(suppressClick){suppressClick=false;e.preventDefault();e.stopImmediatePropagation()}},{capture:true});
 on(wrap,'contextmenu',e=>{if(eligible(e.target)||gesture)e.preventDefault()});
 on(document,'keydown',e=>{if(e.key==='Escape'&&gesture){e.preventDefault();e.stopPropagation();end(true)}},{capture:true});
 on(window,'blur',()=>end(true));on(window,'resize',()=>end(true));on(document,'visibilitychange',()=>{if(document.hidden)end(true)});
}

let expandedGroupRecipe=null,groupReturnScroll=null;
function groupRecipeKey(meal,category){return JSON.stringify([category?groupIdentity(category,true):'@unassigned',String(meal.id)])}
function restoreGroupReturnScroll(){if(groupReturnScroll===null||showTop||editId!==null||recipeViewer)return;const top=groupReturnScroll;requestAnimationFrame(()=>{if(!showTop&&editId===null&&!recipeViewer){scrollTo({top,behavior:'instant'});if(groupReturnScroll===top)groupReturnScroll=null}})}
function groupInlineAction(action,closeKey=null){
 groupReturnScroll=scrollY;if(closeKey&&expandedGroupRecipe===closeKey)expandedGroupRecipe=null;action();const modal=[...document.querySelectorAll('[role=dialog]')].at(-1);
 if(modal){const observer=new MutationObserver(()=>{if(!modal.isConnected){observer.disconnect();if(closeKey&&!showTop&&editId===null&&!recipeViewer)renderList({readOnly:true});restoreGroupReturnScroll()}});observer.observe(document.body,{subtree:true,childList:true})}else restoreGroupReturnScroll();
}
function setLastCookedValue(button,meal){button.replaceChildren(document.createTextNode('Last cooked: '));const value=document.createElement('u');value.textContent=(lastCookedLabel(meal)||'Last cooked Never').replace(/^Last cooked:?\s*/,'');button.append(value)}
function groupMealTimes(info,meal,expanded){
 const parts=[],prefs=timeDisplayPrefs.category;if(expanded||prefs.cooking){for(const [key,label]of [['prep','prep'],['cook','cook'],['total','total']]){const value=meal[key];if(value!==''&&value!=null&&time(value)!=='—')parts.push(time(value)+' '+label)}}
 if((expanded||prefs.marinate)&&String(meal.marinate||'').trim()){const value=displayMarinateTime(meal.marinate);if(value)parts.push(value+' marinate')}
 if(parts.length){const line=document.createElement('div'),flow=document.createElement('span');line.className='times';flow.className='time-flow';/* v744 (S79): each time is a segment; CSS draws the dot between them and hides it on a wrapped line */for(const part of parts){if(flow.childNodes.length)flow.append(document.createTextNode(' '));const segment=document.createElement('span');segment.className='time-segment';segment.textContent=part;flow.append(segment)}line.append(flow);info.append(line)}
}
function appendGroupInlineActions(row,info,nameLine,meal,category){
 const key=groupRecipeKey(meal,category),open=expandedGroupRecipe===key&&!(recipeBulkMode&&recipeOrganizeKind!=='select');/* v653: an open card stays open (and selectable) while meals are ticked */if(!meal.spiceMix&&(recipeStatus(meal)==='rotation'||row.dataset.upNextStar!==undefined))row.dataset.heartRoom='1';row.classList.toggle('group-recipe-expanded',open);
 if(meal.spiceMix){/* v608: a mix row is just the name and a pencil */row.classList.add('spice-mix-row');row.classList.remove('group-recipe-expanded');const controls=document.createElement('div');controls.className='group-row-actions';row.dataset.groupHasStatus='false';const pen=document.createElement('button');pen.type='button';pen.className='iconbtn spice-mix-row-edit';setIconButton(pen,'rename','Edit '+(meal.name||'mix'));pen.disabled=recipeBulkMode;pen.onclick=e=>{e.preventDefault();e.stopPropagation();groupInlineAction(()=>openEditor(meal.id,false,captureMealEditorOrigin()),key)};const cart=document.createElement('button');cart.type='button';cart.className='iconbtn spice-mix-row-groceries';setIconButton(cart,'grocery-add','Add '+(meal.name||'mix')+' to groceries');cart.disabled=recipeBulkMode;cart.onclick=e=>{e.preventDefault();e.stopPropagation();groupInlineAction(()=>openAddRecipeToGroceries(meal,recipeDefaultMultiplier(meal.id)),key)};controls.append(cart,pen);nameLine.append(controls);{const names=spiceMixUserNames(meal);if(names.length>1){const used=document.createElement('div');used.className='muted spice-mix-row-used';used.textContent='Used in: '+names.join(', ');nameLine.after(used)}}/* v794 */return}
 groupMealTimes(info,meal,open);
 const controls=document.createElement('div');controls.className='group-row-actions';row.dataset.groupHasStatus='false';
 const toggle=document.createElement('button');toggle.type='button';toggle.className='iconbtn group-recipe-toggle';setIconButton(toggle,'down','Recipe actions for '+meal.name);toggle.classList.add('right-chevron');toggle.setAttribute('aria-expanded',String(open));toggle.disabled=recipeBulkMode&&recipeOrganizeKind!=='select';/* v654: an open card keeps its chevron while meals are ticked */toggle.onclick=e=>{e.preventDefault();e.stopPropagation();if(typeof commitGroupServingDrafts==='function')commitGroupServingDrafts();groupReturnScroll=scrollY;expandedGroupRecipe=open?null:key;renderList({readOnly:true})};controls.append(toggle);nameLine.append(controls);
 if(row.dataset.upNextStar!==undefined&&!meal.spiceMix){/* v654: the pin lives in the open card where the heart sits; closed, a pinned meal shows a faint pin behind its name *//* v664: the pin moved into the open card's action grid */}
 if(!open&&meal.favorite===true){/* v656: the heart watermark stays while selecting */const mark=document.createElement('span');mark.className='favorite-watermark';mark.innerHTML='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 21s-7.5-4.6-9.6-9.2C1 8.6 2.9 5 6.3 5c2 0 3.5 1.1 4.2 2.4.3.5.9.5 1.2 0C12.4 6.1 13.9 5 15.9 5 19.3 5 21.2 8.6 19.8 11.8 19.5 12.4 12 21 12 21z"/></svg>';const label=document.createElement('span');label.className='sr-only';label.textContent='Favorite';mark.append(label);nameLine.prepend(mark)}
 const cooked=document.createElement('button');cooked.type='button';cooked.className='meal-options-last-cooked group-last-cooked';setLastCookedValue(cooked,meal);cooked.setAttribute('aria-label','Edit last cooked date for '+meal.name);cooked.onclick=e=>{e.stopPropagation();groupInlineAction(()=>editMealCookedDate(meal))};
 if(!open){if(showLastCooked&&!(category&&groupUsesRotation(category)&&recipeStatus(meal)==='up-next'&&!lastCookedLabel(meal)))info.append(cooked);return}
 const panel=document.createElement('div');panel.className='group-inline-panel';panel.append(cooked);
 const actions=document.createElement('div');actions.className='group-inline-actions shared-meal-action-grid';/* v623: labeled two-column grid like the week card; heart sits beside the name */const actionLabel=(button,text)=>{const span=document.createElement('span');span.className='group-action-label';span.textContent=text;button.append(span)};// v514: recipes not in rotation show pencil, calendar (which opens groceries after scheduling), sparkle and move only.
 let pendingMove=null;const extra=[],addExtra=(src,label,wrap)=>{const b=document.createElement('button');b.type='button';b.className='meal-inline-action inline-personal-action';b.innerHTML=src.innerHTML;b.setAttribute('aria-label',src.getAttribute('aria-label')||label);if(src.hasAttribute('aria-pressed'))b.setAttribute('aria-pressed',src.getAttribute('aria-pressed'));actionLabel(b,label);const run=src.onclick;b.onclick=e=>{e.preventDefault();e.stopPropagation();wrap?groupInlineAction(()=>run(e)):run(e)};extra.push(b)};/* v664: Favorite, Pin and Needs adjusting are a labeled last row of the grid */
 const offMenu=recipeStatus(meal)!=='rotation';for(const [title,icon,action]of [...(meal.leftoversCard?[]:[['Edit recipe','rename',()=>openEditor(meal.id,false,captureMealEditorOrigin())]]),['Schedule meal','calendar',()=>openScheduleMealDialog(meal)],...(meal.leftoversCard?[]:[['Groceries','grocery',()=>openTopIngredientChooser(meal)]]),...(meal.leftoversCard?[]:[['One-time add','grocery-add',()=>openAddRecipeToGroceries(meal,recipeDefaultMultiplier(meal.id))]])]){const button=document.createElement('button');button.type='button';button.className='meal-inline-action';setIconButton(button,icon,title);button.style.cssText='';actionLabel(button,{'Schedule meal':'Schedule'}[title]||title);button.onclick=e=>{e.preventDefault();e.stopPropagation();groupInlineAction(action,key)};actions.append(button)}if(!offMenu)addExtra(recipeFavoriteButton(meal),meal.favorite===true?'Unfavorite':'Favorite',true);if(row.dataset.upNextStar!==undefined&&!meal.spiceMix)addExtra(upNextStarButton(meal),meal.upNextStar===true?'Unpin':'Pin',false);{const flagged=meal.needsTweaking===true,flag={innerHTML:needsTweakingIconSvg(),onclick:()=>openNeedsTweaking(meal),getAttribute:k=>k==='aria-pressed'?String(flagged):'Adjust: '+(meal.name||'recipe'),hasAttribute:k=>k==='aria-pressed'};addExtra(flag,'Adjust',false)}/* v665: Adjust is on every card; it opens the note (empty when the meal is not flagged yet) */
 // v509: Ask AI sparkle (same menu as the recipe view), only when Ask AI is on.
 if(!meal.leftoversCard&&typeof openAiRecipeMenu==='function'&&(typeof aiFeaturesOn!=='function'||aiFeaturesOn())){const ai=document.createElement('button');ai.type='button';ai.className='meal-inline-action';setIconButton(ai,'sparkle','Ask AI about '+(meal.name||'this recipe'));ai.style.cssText='';actionLabel(ai,'Ask AI');ai.onclick=e=>{e.preventDefault();e.stopPropagation();groupInlineAction(()=>openAiRecipeMenu(meal),key)};actions.append(ai)}if(category&&groupUsesRotation(category)){const move=recipeSectionMoveButton(meal);move.classList.add('meal-inline-action');actionLabel(move,recipeStatus(meal)==='rotation'?'Pause':'Resume');if(actions.children.length%2===0)pendingMove=move;else actions.append(move)}for(const b of extra)actions.append(b);if(pendingMove)actions.append(pendingMove);/* v665: when Pause/Resume would sit alone mid-grid it goes last, so there is no blank cell */panel.append(actions);if(!meal.leftoversCard&&!meal.temporaryMeal&&!meal.deletedRecipe&&typeof appendGroupRowSides==='function')appendGroupRowSides(panel,meal,key);/* v740 (O15): the recipe's sides open and edit here */row.append(panel);
}
function bindGroupMealPress(name,meal){
 if((recipeStatus(meal)==='up-next'||recipeStatus(meal)==='rotation'&&!showTop)&&groupUsesRotation(meal.cat)||!groupUsesRotation(meal.cat)&&!showTop){name.style.cssText+=';user-select:none;-webkit-user-select:none;-webkit-touch-callout:none;touch-action:pan-y';name.onclick=()=>openSavedMealRecipe(meal,null,captureMealEditorOrigin());name.oncontextmenu=e=>e.preventDefault();name.addEventListener('keydown',e=>{if(e.altKey&&['ArrowUp','ArrowDown'].includes(e.key)){e.preventDefault();moveUpNextRecipe(meal,e.key==='ArrowUp'?-1:1,masterRecipeOrder(meal.cat).filter(m=>recipeStatus(m)==='up-next'&&m.upNextStar===meal.upNextStar))}});return}
 let timer=null,pressed=false,held=false,suppressClick=false,pressPoint=null;
 const stop=()=>{clearTimeout(timer);timer=null};
 name.style.userSelect='none';name.style.webkitUserSelect='none';name.style.webkitTouchCallout='none';name.style.touchAction='pan-y';
 name.addEventListener('selectstart',e=>e.preventDefault());
 name.addEventListener('pointerdown',e=>{if(e.pointerType==='mouse'&&e.button!==0)return;stop();pressed=true;held=false;pressPoint={x:e.clientX,y:e.clientY};timer=setTimeout(()=>{if(pressed){held=true;suppressClick=true;if(!showTop)beginRecipeBulk(meal,name.closest('.master-category-card')?.dataset.category)}},550)});
 name.addEventListener('pointermove',e=>{if(pressed&&pressPoint&&Math.hypot(e.clientX-pressPoint.x,e.clientY-pressPoint.y)>10){stop();pressed=false}});
 name.addEventListener('pointerup',e=>{stop();const wasHeld=pressed&&held;pressed=false;if(wasHeld){e.preventDefault();if(!showTop){if(!recipeBulkMode)beginRecipeBulk(meal,name.closest('.master-category-card')?.dataset.category)}else{suppressClick=true;openSavedMealRecipe(meal)}}});
 ['pointerleave','pointercancel'].forEach(ev=>name.addEventListener(ev,()=>{stop();pressed=false}));
 name.addEventListener('click',e=>{if(suppressClick){e.preventDefault();e.stopImmediatePropagation();suppressClick=false;return}openSavedMealRecipe(meal,null,captureMealEditorOrigin())});
 name.oncontextmenu=e=>e.preventDefault();
}
function openSavedMealRecipe(meal,context=null,navigationOrigin=null,initialNavigation=null){openRecipeViewer(meal,context,true,null,navigationOrigin,initialNavigation)}

const ideasRecipeNameCollator=new Intl.Collator(undefined,{sensitivity:'base'});
// Browse lists in pickers (2026-11-19): only Weekly groups' Regulars; anything in keep (the day's current or
// pending meal) always stays visible. Search still covers every recipe.
function pickerBrowseRecipes(category,keep=[]){const ids=new Set(keep.filter(Boolean).map(m=>String(m.id))),weekly=groupUsesRotation(category);return masterRecipeOrder(category).filter(m=>ids.has(String(m.id))||weekly&&recipeStatus(m)==='rotation')}
function masterRecipeOrder(category,highlights){
 /* v771: a non-weekly group's order never needs this week's highlights; computing them here looped forever when a side rule asked for it while the week was being built */
 const entries=meals.filter(meal=>meal.cat===category);if(category&&!groupUsesRotation(category)){const order=normalizedUpNextOrder();return entries.sort((a,b)=>Number(b.upNextStar===true)-Number(a.upNextStar===true)||upNextRank(a,order)-upNextRank(b,order))};highlights??=scheduledRecipeHighlights();const rotation=entries.filter(meal=>recipeStatus(meal)==='rotation'),order=normalizedUpNextOrder(),ideas=entries.filter(meal=>recipeStatus(meal)==='up-next').sort((a,b)=>upNextRank(a,order)-upNextRank(b,order));
 for(const m of entries)if(m.queuedCatV1!==undefined&&recipeStatus(m)!=='rotation')delete m.queuedCatV1;
 const rank=new Map(regularsQueue(category).map((m,i)=>[m,i]));
 return [...rotation.sort((a,b)=>(rank.get(a)??Infinity)-(rank.get(b)??Infinity)),...ideas];
}
function scheduledRecipeHighlights(preview=null,{activePlanBadgesOnly=false}={}){
 const featuredColorById=new Map();
 const scheduledDaysByMeal=new Map();
 // Weekday-only labels; recipes are allocated distinctly across tabs where possible.
 const multiplePlansVisible=showMealPlanTabs&&mealPlans.length>1;
 const scheduledEntries=[];
 if(!multiplePlansVisible){
  // Match My Meal Plan exactly when tabs are hidden: only the active plan
  // contributes highlighted recipes, weekday badges, and active groups.
  const activePlan=mealPlans.find(p=>p.id===activePlanId);
  for(const entry of getDisplayedWeekdayMeals()){
   scheduledEntries.push({...entry,planName:activePlan?.name||'',planId:activePlanId});
  }
 }else{
  // When tabs are visible, preserve the cross-tab allocation and highlights.
  const usedForLabels=new Map();
  for(const plan of mealPlans){
   const current=plan.id===activePlanId?{...plan,weekdayCategories,weekdayMealOverrides,weekdayRecipeFilters}:plan;
   for(const entry of getDisplayedWeekdayMealsForPlan(current,usedForLabels)){
    scheduledEntries.push({...entry,planName:plan.name,planId:plan.id});
    if(!usedForLabels.has(entry.cat))usedForLabels.set(entry.cat,new Set());
    usedForLabels.get(entry.cat).add(String(entry.meal.id));
   }
  }
 }
 // The chooser previews one pending slot without changing the saved schedule.
 // Reuse the same weekday colors and multi-day badges as Meal Groups.
 if(preview?.meal){
  const index=scheduledEntries.findIndex(entry=>entry.planId===activePlanId&&entry.day===preview.day&&(preview.occasional?entry.occasional&&!entry.linkedTo:entry.cat===preview.category));
  const entry={day:preview.day,cat:preview.category||preview.meal.cat,meal:preview.meal,planId:activePlanId,planName:mealPlans.find(plan=>plan.id===activePlanId)?.name||''};
  if(index>=0)scheduledEntries.splice(index,1,entry);
  else{
   scheduledEntries.push(entry);const days=orderedDays();
   scheduledEntries.sort((a,b)=>mealPlans.findIndex(plan=>plan.id===a.planId)-mealPlans.findIndex(plan=>plan.id===b.planId)||days.indexOf(a.day)-days.indexOf(b.day));
  }
 }
 // Meal Groups shows the same scheduled days for every membership of a shared recipe.
 const sharedMemberIds=new Map();
 if(activePlanBadgesOnly)for(const meal of meals){
  if(!meal.linkGroup)continue;
  if(!sharedMemberIds.has(meal.linkGroup))sharedMemberIds.set(meal.linkGroup,[]);
  sharedMemberIds.get(meal.linkGroup).push(String(meal.id));
 }
 for(const entry of scheduledEntries){
  if(activePlanBadgesOnly&&entry.planId!==activePlanId)continue;
  const ids=sharedMemberIds.get(entry.meal.linkGroup)||[String(entry.meal.id)];
  for(const key of ids){
   if(!featuredColorById.has(key))featuredColorById.set(key,colorForDay(entry.day));
   if(!scheduledDaysByMeal.has(key))scheduledDaysByMeal.set(key,new Map());
   const dayPlans=scheduledDaysByMeal.get(key);
   if(!dayPlans.has(entry.day))dayPlans.set(entry.day,[]);
   dayPlans.get(entry.day).push(entry);
  }
 }
 return {featuredColorById,scheduledDaysByMeal,scheduledEntries};
}
// Directly after the recipe name, on the same line: the scale badge, then the Needs Adjusting icon. Weekday and chevron stay at the right.
function placeNameBadges(nameLine,row){const name=nameLine?.querySelector('.recipe-personal-name,.master-category-meal-name');if(!name)return;let anchor=name;const text=row.dataset.scaleBadge;if(text){const chip=document.createElement('button');chip.type='button';chip.className='plan-scale-badge group-scale-badge';chip.textContent=text;chip.setAttribute('aria-label','Scaled '+text.slice(1)+' times. Change scale');chip.style.cssText='display:inline-block;margin:0 2px 0 4px;vertical-align:middle;border:0;font:inherit;font-size:.8em;font-weight:650;cursor:pointer;touch-action:manipulation';const target=row._scaleEntry,owner=target&&mealPlans.find(p=>p.id===target.planId);if(owner)chip.onclick=event=>{event.preventDefault();event.stopPropagation();openPlanCardScale(owner,target,false)};anchor.after(chip);anchor=chip}const icon=nameLine.querySelector('.needs-tweaking-icon');if(icon)anchor.after(icon);if(text||icon){nameLine.classList.add('has-name-badges');glueNameBadges(nameLine,[nameLine.querySelector('.group-scale-badge'),icon].filter(Boolean))}}
// The last word and the badges/'!' share one unbreakable span, so they never drop to a line of their own.
function glueNameBadges(nameLine,badges){const btn=nameLine.querySelector('.master-category-meal-name');if(!btn||!badges.length||nameLine.querySelector('.linked-name-ending')||btn.children.length)return;const full=btn.textContent,at=full.lastIndexOf(' ');if(at<=0)return;btn.textContent=full.slice(0,at+1);const tail=document.createElement('span');tail.className='name-badge-tail';const word=document.createElement('span');word.className='name-badge-tail-word';word.textContent=full.slice(at+1);word.onclick=e=>{e.preventDefault();e.stopPropagation();btn.click()};tail.append(word,...badges);btn.after(tail)}
function appendScheduledRecipeWeekdays(row,meal,scheduledDaysByMeal,skipDay=null){/* v779: the Change meal list leaves out the day being chosen (the row's color already shows it) */
 const scheduledDays=scheduledDaysByMeal.get(String(meal.id));
 if(!scheduledDays?.size)return;
 const dayTag=document.createElement('span');dayTag.className='master-meal-weekdays';
 const dayList=orderedDays().filter(day=>scheduledDays.has(day)&&day!==skipDay);/* v601: short text in group rows: 'Every day', or 'N days' for four or more */dayTag.textContent=row.classList.contains('master-category-meal')&&dayList.length>=4?(dayList.length===7?'Every day':dayList.length+' days'):dayList.map(day=>row.classList.contains('master-category-meal')?day.slice(0,3):day.slice(0,3).toUpperCase()).join(row.classList.contains('master-category-meal')?', ':' · ');
 dayTag.title='Scheduled: '+[...scheduledDays.entries()].map(([day,entries])=>day+' ('+[...new Set(entries.map(entry=>entry.planName))].join(', ')+')').join('; ');
 if(dayList.length)row.append(dayTag);
 // Scaled recipes: remember the badge text; placeNameBadges puts it right after the recipe name.
 {const hit=[...scheduledDays.values()].flat().map(entry=>({entry,value:entry.planId?occurrenceMultiplier(cookingContext(entry.planId,entry.day,entry.cat,entry.meal,entry.linkedTo)):1})).find(item=>item.value&&item.value!==1);const text=hit?scaleBadgeText(hit.value):'';if(text){row.dataset.scaleBadge=text;row._scaleEntry=hit.entry}else{delete row.dataset.scaleBadge;row._scaleEntry=null}}
}
// Onboarding reuses the existing creation/import and weekday-assignment workflows.
function needsRotationSetup(){
 if(!meals.some(meal=>cats.includes(meal.cat)))return false;
 return !mealPlans.some(plan=>weekdays.some(day=>Object.hasOwn(plan.id===activePlanId?weekdayCategories:plan.weekdayCategories||{},day)));
}
function appendRotationSetupPrompt(parent){
 if(!needsRotationSetup())return;
 const section=document.createElement('section');section.className='rotation-setup-prompt';section.style.cssText='padding:12px;margin:10px 0;border:1px solid #d5dde6;border-top:2px solid #bcc8d3;border-radius:10px;background:#f8fafc';
 const text=document.createElement('p');text.textContent='Pick a day to plan your first meal. You can set up the rest of the week later.';text.style.margin='0 0 8px';
 const first=meals[0],recipe=first&&meals.every(meal=>sharedRecipeIdentity(meal)===sharedRecipeIdentity(first))?first:null;
 const button=document.createElement('button');button.type='button';button.className='smallbtn';button.style.minHeight='44px';button.textContent='Set Up Your Rotation';button.onclick=()=>openRotationSetup(recipe);section.append(text,button);parent.append(section);
}
function chooseGroupForFirstMeal(meal,previous=null){
 const d=recipeBulkDialog('Choose a meal group for '+meal.name),list=document.createElement('div');
 list.className='meal-group-picker-options';list.setAttribute('role','group');list.setAttribute('aria-label','Meal groups');
 const pick=category=>{d.close();openRotationSetup(meal,{category,previous})};
 for(const category of cats){
  const label=document.createElement('label'),check=document.createElement('input');check.type='checkbox';
  label.append(check,document.createTextNode(category));list.append(label);
  check.onchange=()=>{if(check.checked)pick(category)};
 }
 const row=document.createElement('div');row.className='first-meal-new-group';
 const check=document.createElement('input');check.type='checkbox';check.setAttribute('aria-label','Create and choose new group');
 const field=document.createElement('input');field.type='text';field.className='recipe-bulk-new-group';field.placeholder='New group';field.setAttribute('aria-label',field.placeholder);
 const error=document.createElement('p');error.className='recipe-bulk-error';error.setAttribute('role','alert');error.hidden=true;
 check.onchange=()=>{
  if(!check.checked)return;
  let category;
  try{category=validateNewMealGroupName(field.value)}
  catch(problem){check.checked=false;error.textContent=problem.message;error.hidden=false;field.setAttribute('aria-invalid','true');field.focus({preventScroll:true});return}
  d.close();openRotationSetup(meal,{category,previous,newGroup:true});
 };
 field.oninput=()=>{error.hidden=true;field.removeAttribute('aria-invalid')};
 row.append(check,field);
 const close=document.createElement('button');close.type='button';setIconButton(close,'cancel','Close setup');close.style.minHeight='44px';close.onclick=d.close;
 const choices=document.createElement('div');choices.className='first-meal-group-choices';
 if(cats.length)choices.append(list);
 choices.append(row);
 d.panel.append(choices,error,close);close.focus({preventScroll:true});
}
function showFirstRotationTip(day,category){
 const button=document.querySelector('.rotation-heading-actions button[aria-label="Start next week"]'),header=button?.closest('.rotation-compact-header');
 if(!header)return;
 const tip=document.createElement('aside');tip.className='first-rotation-tip';
 tip.innerHTML='<svg class="first-rotation-arrow" viewBox="0 0 18 18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M9 16V3m-5 5 5-5 5 5"/></svg>';
 const message=document.createElement('p');message.setAttribute('role','status');
 const group=document.createElement('strong');group.textContent=category;
 message.textContent='Start next week to move to your next meal plan and update your grocery list.';
 const close=document.createElement('button');close.type='button';close.className='iconbtn first-rotation-close';setIconButton(close,'cancel','Dismiss rotation tip');close.onclick=()=>{tip.remove();button.focus({preventScroll:true})};
 tip.append(message,close);header.after(tip);
 const anchor=button.getBoundingClientRect(),bounds=tip.getBoundingClientRect();
 tip.style.setProperty('--tip-arrow',Math.max(14,Math.min(bounds.width-14,anchor.left+anchor.width/2-bounds.left))+'px');
 button.addEventListener('click',()=>tip.remove(),{once:true});
}
function openRotationSetup(recipe=null,groupChoice=null){
 if(editId!==null){showAppMessage('Save or cancel the open recipe first.');return}
 const title=recipe?'What day do you want to cook '+recipe.name+'?':'Set Up Your Rotation';
 const d=recipeBulkDialog(title);
 if(!recipe){
  const hint=document.createElement('p');hint.textContent='Pick a meal and a day. Then choose the group of recipes the app should pick from for that day.';hint.style.margin='0';d.panel.append(hint);dismissibleTip(d.panel,hint,'plan-meal-day-group');
 }
 const tab=stage2FormField(d.panel,'Meal to plan',stage2Select(mealPlans.map(plan=>[plan.id,plan.name])));tab.value=groupChoice?.previous?.planId||activePlanId;
 const members=recipe?sharedRecipeMembers(recipe).filter(meal=>cats.includes(meal.cat)&&groupUsesRotation(meal.cat)):[];
 const group=members.length>1?stage2FormField(d.panel,'Group to rotate',stage2Select([['','Choose a group'],...members.map(meal=>[meal.cat,meal.cat])])):null;
 const error=document.createElement('p');error.className='recipe-bulk-error';error.setAttribute('role','status');error.hidden=true;
 const days=document.createElement('div');days.className='recipe-bulk-fields';days.setAttribute('role','group');days.setAttribute('aria-label','Day of the week');days.style.cssText='display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:6px';
 for(const day of orderedDays()){
  const button=document.createElement('button');button.type='button';button.className='smallbtn';button.style.cssText='min-height:44px;text-align:left';button.textContent=day;
  const showCurrentDay=()=>{button.textContent=groupChoice?.previous?.day===day&&groupChoice.previous.planId===tab.value?day+' (current day)':day};
  showCurrentDay();tab.addEventListener('change',showCurrentDay);
  button.onclick=()=>{
   const plan=mealPlans.find(plan=>plan.id===tab.value);if(!plan)return;
   if(!recipe){d.close();navigateAfterSettings(()=>{if(activePlanId!==plan.id)loadMealPlan(plan.id,false);showTop=true;allMealsActive=false;groceryTabActive=false,aiTabActive=false;render();openDayCategoryPicker(day)});return}
   if(group&&!group.value){error.textContent='Choose which group to rotate.';error.hidden=false;group.focus();return}
   const meal=(group?members.find(meal=>meal.cat===group.value):members[0])||recipe,category=groupChoice?.category||meal.cat;
   try{
    if(category&&cats.includes(category)&&!groupUsesRotation(category))throw Error('Turn on Use for weekly meals before assigning this group.');
    const previous=groupChoice?.previous;
    const previousPlan=previous&&mealPlans.find(plan=>plan.id===previous.planId);
    if(previous&&String(previousPlan?.occasionalMeals?.[previous.day])!==String(meal.id))throw Error('The original plan has changed. Close setup and try again.');
    const keepDay=previous?.planId===plan.id&&previous.day===day;
    if(rotationWeekEntries(plan).some(entry=>entry.day===day&&!(keepDay&&entry.occasional&&(entry.meal.id===meal.id||String(entry.linkedTo)===String(meal.id)))))throw Error(day+' already has a plan. Choose another day.');
    if(category&&Object.hasOwn(plan.weekdayCategories||{},day))throw Error(day+' already has a group. Choose another day.');
    if(groupChoice)applyRecipeBulk([String(meal.id)],{category},{render:false,firstMealPlan:{planId:plan.id,day,category,previous,newGroup:groupChoice.newGroup}});
    else scheduleMealFromGroups(meal.id,{planId:plan.id,day,category,occasional:false,startGroup:true});
   }catch(problem){error.textContent=problem.message;error.hidden=false;return}
   d.close();navigateAfterSettings(()=>{
    if(activePlanId!==plan.id)loadMealPlan(plan.id,false);
    showTop=true;allMealsActive=false;groceryTabActive=false,aiTabActive=false;render();
    showFirstRotationTip(day,category);
   });
  };days.append(button)
 }
 const close=document.createElement('button');close.type='button';setIconButton(close,'cancel','Close setup');close.style.minHeight='44px';close.onclick=d.close;d.panel.append(days,error,close);tab.focus({preventScroll:true});
}
function renderEmptyMealGroups(list){
 const section=document.createElement('section');section.className='master-categories empty-meal-groups';section.setAttribute('aria-label','Meal Groups');const title=document.createElement('h2');title.textContent='Meal Groups';
 const ex=document.createElement('button');ex.type='button';ex.className='example-groups-prompt';ex.textContent='Show me some examples';ex.onclick=()=>openExampleGroups();const lead=document.createElement('p');lead.className='muted example-groups-lead';lead.textContent='Not sure how to group your recipes?';
 section.append(title,recipeStartActions(),lead,ex);list.append(section);
}
function recipeStartActions(startupDialog=null){
 const actions=document.createElement('div');actions.style.cssText='display:flex;flex-wrap:wrap;gap:12px';
 const buttons=[['Import Recipes',openRecipeImportSourcePicker],['Create Recipe',()=>addRecipeToGroup('')]];
 if(startupDialog)buttons.reverse();
 for(const [label,action]of buttons){
  const button=document.createElement('button');button.type='button';button.className='smallbtn';button.textContent=label;button.style.cssText='min-height:44px;padding:10px 14px';button.onclick=()=>{startupDialog?.close();action()};
  if(startupDialog&&label==='Create Recipe')button.classList.add('first-recipe-add');
  actions.append(button);
 }
 return actions;
}
let firstRecipePromptShown=false;
function appendFirstRecipePrompt(parent){
 const title='Create or import your first recipe.';
 const launch=document.createElement('button');launch.type='button';launch.className='smallbtn first-recipe-launcher';launch.textContent=title;launch.setAttribute('aria-haspopup','dialog');
 launch.onclick=()=>{
  firstRecipePromptShown=true;
  const d=recipeBulkDialog(title,()=>launch);d.overlay.classList.add('first-recipe-dialog');
  const close=document.createElement('button');close.type='button';close.className='iconbtn first-recipe-close';setIconButton(close,'cancel','Dismiss startup prompt');close.onclick=d.close;
  const heading=d.panel.firstElementChild;heading.tabIndex=-1;
  d.panel.append(recipeStartActions(d),close);heading.focus({preventScroll:true});
 };
 parent.append(launch);
 if(!firstRecipePromptShown)requestAnimationFrame(()=>{
  if(launch.isConnected&&!firstRecipePromptShown&&!meals.length&&!document.querySelector('[aria-modal="true"]')){launch.focus({preventScroll:true});launch.click()}
 });
}
// Batch 4: section open/closed state is a UI preference. Kept while using the app and across refresh;
// resets (Weekly open, others closed) after 5+ minutes in the background.
const groupPageSectionsKey='mealRotationGroupPageSectionsV1',groupPageSectionDefaults={weekly:true,other:false,ai:false,unassigned:false},GROUP_SECTION_RESET_MS=5*60*1000;
function readGroupPageSections(){try{const v=JSON.parse(localStorage.getItem(groupPageSectionsKey)||'null');return v&&typeof v==='object'&&!Array.isArray(v)?v:{}}catch(e){return {}}}
function writeGroupPageSections(v){try{localStorage.setItem(groupPageSectionsKey,JSON.stringify(v))}catch(e){}}
function groupPageSectionOpen(key){const v=readGroupPageSections();return typeof v[key]==='boolean'?v[key]:groupPageSectionDefaults[key]}
function setGroupPageSectionOpen(key,open){const v=readGroupPageSections();v[key]=!!open;writeGroupPageSections(v)}
function resetGroupPageSectionsIfStale(now=Date.now()){const v=readGroupPageSections();if(typeof v.hiddenAt==='number'&&now-v.hiddenAt>=GROUP_SECTION_RESET_MS){writeGroupPageSections({...groupPageSectionDefaults});return true}if('hiddenAt'in v){delete v.hiddenAt;writeGroupPageSections(v)}return false}
resetGroupPageSectionsIfStale();
document.addEventListener('visibilitychange',()=>{
 if(document.hidden){const v=readGroupPageSections();v.hiddenAt=Date.now();writeGroupPageSections(v);return}
 if(resetGroupPageSectionsIfStale()&&editId===null&&!recipeBulkMode){masterExpandedCategories.clear();if(!showTop)renderList({readOnly:true})}
});
// AI recipes section (2026-11-24): recipes saved from Ask AI carry an optional aiRecipe marker and have no group
// (cat ''). They are listed in their own Meal Groups section above Unassigned, with the same checklist tools.
// Giving one a group (Move, editor) removes the marker. Move from the section lands it PINNED at the top of that group's
// Off menu (2026-11-24); the editor keeps its own Regulars/Off menu choice. Delete uses the normal dialog and bin.
const aiRecipeSelection=new Set();
function normalizeAiRecipeMarkers(){for(const meal of meals)if(meal.aiRecipe&&meal.cat)delete meal.aiRecipe}
// One-time move of the old app-made 'AI recipes' GROUP into the section. Skipped (left alone) if that group is on a
// weekday in any plan. A recipe that also has a copy in a real group just loses its AI-group copy. Undoable.
const AI_SECTION_MIGRATION_KEY='mealRotationAiSectionMigratedV1';
/* v647 (her request 2026-12-08): a built-in Leftovers card (name only, no recipe) in an 'Other' group that is not in the weekly rotation.
   Created once; if she deletes it, it stays deleted. Typing 'Leftovers' as a new one-time meal schedules this card instead of a copy. */
const LEFTOVERS_CARD_KEY='mealRotationLeftoversCardV1';
function leftoversCardMeal(){return meals.find(m=>m.leftoversCard===true&&!m._scheduledEditorDraft)||null}
function ensureLeftoversCard(){
 /* v648: only her own delete keeps it away ('deleted'); if it went missing any other way it comes back */
 if(localStorage.getItem(LEFTOVERS_CARD_KEY)==='deleted'||mealPersistence.paused)return false;
 if(!meals.some(m=>!m._scheduledEditorDraft&&!m.temporaryMeal))return false;/* a brand-new, empty app stays empty until the first meal exists */
 if(leftoversCardMeal()){if(!localStorage.getItem(LEFTOVERS_CARD_KEY))localStorage.setItem(LEFTOVERS_CARD_KEY,'done');return false}
 let group=cats.find(c=>String(c).trim().toLocaleLowerCase()==='other');
 if(!group){group='Other';cats.push(group);const gid=groupIdentity(group,true),values=JSON.parse(localStorage.getItem(GROUP_ROTATION_KEY)||'{}');values[gid]=false;localStorage.setItem(GROUP_ROTATION_KEY,JSON.stringify(values))}
 id=Math.max(id,...meals.map(m=>(Number(m.id)||0)+1));/* use the app's id counter so later drafts never reuse this id */
 meals.push({id:id++,name:'Leftovers',cat:group,rotation:false,recipeStatus:'up-next',prep:'',cook:'',total:'',url:'',ingredients:[],leftoversCard:true});
 persist();localStorage.setItem(LEFTOVERS_CARD_KEY,'done');return true;
}
function migrateAiRecipesGroup(){
 if(localStorage.getItem(AI_SECTION_MIGRATION_KEY))return 0;
 const group=cats.find(cat=>String(cat).toLocaleLowerCase()==='ai recipes');
 if(!group){localStorage.setItem(AI_SECTION_MIGRATION_KEY,'none');return 0}
 const onDay=[weekdayCategories,...mealPlans.map(plan=>plan.weekdayCategories)].some(map=>Object.values(map||{}).some(value=>[].concat(value).includes(group)))||mealPlans.some(plan=>Object.values(plan.alternatingGroupsV1||{}).some(seq=>(seq.groups||[]).some(id=>id===group||sequenceGroup(id)===group)));
 if(onDay){localStorage.setItem(AI_SECTION_MIGRATION_KEY,'skipped-weekday');return 0}
 snapshot(captureState());let moved=0;
 for(const meal of meals.filter(m=>m.cat===group)){const elsewhere=meal.linkGroup&&meals.some(other=>other!==meal&&other.linkGroup===meal.linkGroup&&other.cat&&other.cat!==group);if(elsewhere)continue;meal.cat='';meal.aiRecipe=true;meal.rotation=false;moved++}
 removeMealCategoryMutation(group,'delete');localStorage.setItem(AI_SECTION_MIGRATION_KEY,'done');return moved;
}
// Unassigned meals: a flat checklist with an always-visible Move/Delete bar.
const unassignedSelection=new Set();
function renderUnassignedChecklist(body,list,selection=unassignedSelection,aiMode=false){
 const ids=new Set(list.map(m=>String(m.id)));for(const id of [...selection])if(!ids.has(id))selection.delete(id);
 const bar=document.createElement('div');bar.className='unassigned-bulk-bar';const count=document.createElement('span');count.className='unassigned-bulk-count';count.setAttribute('role','status');
 const move=document.createElement('button');move.type='button';move.className='recipe-bulk-labeled-action unassigned-move';setIconButton(move,'move','Move');const moveText=document.createElement('span');moveText.textContent='Move';move.append(moveText);
 const remove=document.createElement('button');remove.type='button';remove.className='recipe-bulk-labeled-action unassigned-delete';setIconButton(remove,'delete','Delete');const removeText=document.createElement('span');removeText.textContent='Delete';remove.append(removeText);
 const tickButtons=[];const refresh=()=>{count.textContent=selection.size+' selected';move.disabled=remove.disabled=!selection.size;bar.hidden=!selection.size;for(const [b,checked] of tickButtons)setSelectAllDisabled(b,checked?selection.size>=list.length:!selection.size)};
 const chosen=()=>[...selection].filter(id=>meals.some(m=>String(m.id)===id));
 // The shared group dialog reads its source and picks once, at open; borrow the bulk globals only for that moment.
 move.onclick=()=>{const picked=chosen();if(!picked.length||recipeBulkMode)return;const saved=[recipeBulkSourceGroup,new Set(recipeBulkIds)];recipeBulkSourceGroup='';recipeBulkIds=new Set(picked);try{chooseBulkGroups(null,change=>{if(bulkGroupChangePending(picked,change)){const note=bulkGroupOutcomeText(picked,change);applyRecipeBulk(picked,aiMode?{status:'up-next',upNextStar:true}:{}, {bulkGroups:change});if(aiMode)for(const id of [...picked].reverse())placeUpNextFirst(meals.find(m=>String(m.id)===id));picked.forEach(id=>selection.delete(id));renderList({readOnly:true});showBriefNotice(note)}},move)}finally{[recipeBulkSourceGroup,recipeBulkIds]=saved}};
 remove.onclick=async()=>{const picked=await confirmDeleteRecipes(chosen());if(!picked)return;try{deleteRecipesToBin(picked);picked.ids.forEach(id=>selection.delete(String(id)));renderList({readOnly:true})}catch(error){await showAppMessage('Delete could not be completed: '+error.message)}};
 const tick=document.createElement('div');tick.className='unassigned-bulk-tick';
 for(const checked of [true,false]){const button=document.createElement('button');button.type='button';button.className='iconbtn unassigned-tick-all';button.innerHTML=grocerySelectionIcon(checked);button.title=button.ariaLabel=checked?'Select all':'Deselect all';button.onclick=()=>{selection.clear();if(checked)for(const m of list)selection.add(String(m.id));rows.querySelectorAll('input.check').forEach(box=>{box.checked=checked});refresh()};tickButtons.push([button,checked]);tick.append(button)}
 // v511: Suggest groups link (same Suggested groups checklist as Tidy; asks the AI first if nothing is saved).

 const sugKind=list.length&&list.every(m=>m.aiRecipe)?'ai':'unassigned';
 if(list.length&&typeof openSavedGroupSuggestions==='function'&&typeof sendUnassignedGroupsToAi==='function'&&(typeof aiFeaturesOn!=='function'||aiFeaturesOn())){const link=document.createElement('button');link.type='button';link.className='unassigned-suggest-groups';link.textContent='Suggest groups';link.onclick=async()=>{const saved=tidyGroupSuggestions(),un=tidyUnassignedRecipes(sugKind);if(un.some(m=>Object.hasOwn(saved,String(m.id))))openSavedGroupSuggestions(null,0,sugKind);else sendUnassignedGroupsToAi(un,sugKind)};tick.append(link)}
 const actions=document.createElement('div');actions.className='unassigned-bulk-actions';actions.append(move,remove);bar.append(count,actions);body.append(tick); // v446: select icons at the top (no box); Move/Delete float at the bottom while something is selected, like a group's select mode
 bar.classList.add('unassigned-float');
 const rows=document.createElement('div');rows.className='unassigned-checklist';
 for(const m of list){const row=document.createElement('div');row.className='unassigned-row';row.dataset.mealId=String(m.id);
  const label=document.createElement('label');label.className='unassigned-check';const check=document.createElement('input');check.type='checkbox';check.className='check';check.setAttribute('aria-label','Select '+(m.name||'Untitled meal'));check.checked=selection.has(String(m.id));check.onchange=()=>{if(check.checked)selection.add(String(m.id));else selection.delete(String(m.id));refresh()};label.append(check);
  const name=document.createElement('button');name.type='button';name.className='master-category-meal-name unassigned-name';name.textContent=m.name||'Untitled meal';bindGroupMealPress(name,m);
  // Unassigned recipes can be edited in place (2026-11-19), like rows in other groups.
  const edit=document.createElement('button');edit.type='button';edit.className='iconbtn unassigned-edit';setIconButton(edit,'rename','Edit '+(m.name||'Untitled meal'));edit.onclick=()=>openEditor(m.id,false,captureMealEditorOrigin());
  row.append(label,name,edit);rows.append(row)}
 body.append(rows,bar);refresh();
}
function renderMasterCategories(list){
 if(!meals.length&&!cats.some(c=>c!=='Sides')){renderEmptyMealGroups(list);return} // v557: groups made in setup show (empty) before any recipes
 const wrap=document.createElement('section');wrap.className='master-categories';wrap.setAttribute('aria-label','Meal Groups');
 const {featuredColorById,scheduledDaysByMeal,scheduledEntries}=scheduledRecipeHighlights(null,{activePlanBadgesOnly:true});
 const hasUnassigned=meals.some(meal=>meal.cat===''&&!meal.aiRecipe),hasAiRecipes=meals.some(meal=>meal.cat===''&&meal.aiRecipe);
 const heading=document.createElement('div');heading.className='master-categories-heading';
 const title=document.createElement('h2');title.textContent=groupReorderState?'Reorder groups':'Meal Groups';heading.append(title);
 const controls=document.createElement('div');controls.className='master-expansion-controls';
 const addGroup=document.createElement('button');addGroup.type='button';addGroup.className='iconbtn master-add-group';addGroup.textContent='+';addGroup.title='Add group';addGroup.setAttribute('aria-label','Add group');
 addGroup.onclick=async()=>{const weekly={label:'Use for weekly meals',checked:true,hint:'Weekly groups can be assigned to days in your meal plan.'};const addMeals={label:'Add existing meals to this group',checked:false};let n=await appDialog('New group name','','prompt',[],'',[weekly,addMeals]);if(n&&n.trim()){try{n=createMealGroup(n)}catch(e){await showAppMessage(e.message);return}active=n;persist();if(weekly.input&&!weekly.input.checked){try{saveMealGroupSettings(n,n,false,false)}catch(e){await showAppMessage(e.message)}}const groupResult=addMeals.input?.checked?await chooseExistingMealsForNewGroup(n.trim()):'skip';if(groupResult==='delete'){cats=cats.filter(c=>c!==n.trim());active=cats[0]||'';persist();openMasterCategories()}else openMasterCategories(n.trim())}};
 const layoutBtn=document.createElement('button');layoutBtn.type='button';layoutBtn.className='iconbtn master-layout-toggle';setIconButton(layoutBtn,'more','More options for Meal Groups');layoutBtn.onclick=openGroupsPageMenu;wrap.dataset.groupsLayout=groupsLayoutPref();const searchBtn=document.createElement('button');searchBtn.type='button';searchBtn.className='iconbtn master-search-meals';setIconButton(searchBtn,'search','Search meals');searchBtn.onclick=()=>openMealSearch();/* v616: search is one tap from Meal Groups */controls.append(searchBtn,addGroup,layoutBtn);if(groupReorderState){controls.replaceChildren();for(const [icon,label,commit]of [['save','Finish reordering groups',true],['cancel','Cancel reordering groups',false]]){const button=document.createElement('button');button.type='button';button.className='iconbtn';setIconButton(button,icon,label);if(commit){button.append(document.createTextNode('Done'));button.classList.add('group-reorder-done')}button.onclick=()=>finishGroupReorder(commit);controls.append(button)}}heading.append(controls);wrap.append(heading);if(groupReorderState&&groupReorderState.original!==null&&!groupReorderState.resetDefault){/* v602: back to the size-sorted default; applies on Done */const reset=document.createElement('button');reset.type='button';reset.className='group-reorder-reset';reset.textContent='Reset to default order';reset.onclick=()=>{groupReorderState.resetDefault=true;masterGroupOrder=null;renderList({readOnly:true})};wrap.append(reset)}if(!groupReorderState)appendRotationSetupPrompt(wrap);if(!groupReorderState&&cats.length<3){const box=document.createElement('div');box.className='example-groups-nudge';const lead=document.createElement('p');lead.className='muted';lead.textContent='Not sure how to group your recipes?';const ex=document.createElement('button');ex.type='button';ex.className='example-groups-prompt';ex.textContent='Show me some examples';ex.onclick=()=>openExampleGroups();box.append(lead,ex);wrap.append(box)}

 // With visible tabs, group headers summarize the actual recipes scheduled
 // across all tabs. With tabs hidden, retain the existing single-plan display.
 const scheduledDaysByGroup=new Map();
 if(showMealPlanTabs&&mealPlans.length>1){
  for(const entry of scheduledEntries){
   if(!scheduledDaysByGroup.has(entry.cat))scheduledDaysByGroup.set(entry.cat,new Set());
   scheduledDaysByGroup.get(entry.cat).add(entry.day);
  }
 }
 function groupHeaderColor(category){
  if(!(showMealPlanTabs&&mealPlans.length>1))return masterDisplayColor(category);
  const days=orderedDays().filter(day=>scheduledDaysByGroup.get(category)?.has(day));
  const colors=days.map(colorForDay);
  if(!colors.length)return '#ffffff';
  if(colors.length===1)return colors[0];
  return 'linear-gradient(90deg, '+colors.flatMap((color,i)=>[`${color} ${100*i/colors.length}%`,`${color} ${100*(i+1)/colors.length}%`]).join(', ')+')';
 }
 // Linked side-dish groups are active even when they are not assigned as a weekday group.
 // Preserve the normal weekday order and the user's manual order within each tier.
 const baseGroupOrder=masterDisplayOrder();
 const activeGroupNames=new Set(scheduledEntries.map(entry=>entryDisplayGroup(entry)||entry.cat));
 for(const entry of scheduledEntries){
  for(const targetId of (Array.isArray(entry.meal.linkedMealIds)?entry.meal.linkedMealIds:[])){
   const linked=meals.find(m=>String(m.id)===String(targetId));
   if(linked&&cats.includes(linked.cat))activeGroupNames.add(linked.cat);
  }
 }
 const automaticGroups=[...baseGroupOrder];
 // Groups with a weekday lead in weekday order (a group newly given a day, like Pasta on Thursday, takes its place immediately); the saved manual order only orders the rest, and fully applies while reordering.
 const displayedGroups=groupReorderState&&masterGroupOrder!==null?masterOrderedGroups(automaticGroups):(()=>{const manual=masterOrderedGroups(automaticGroups),dayAssigned=weekdayAssignedGroups(manual);const rest=manual.filter(cat=>!dayAssigned.includes(cat));/* v601: groups without a weekday sort largest first (ties A-Z, 'Other' last) unless she saved her own order */if(masterGroupOrder===null){const size=cat=>meals.filter(m=>m.cat===cat).length;rest.sort((a,b)=>(String(a).toLowerCase()==='other')-(String(b).toLowerCase()==='other')||size(b)-size(a)||String(a).localeCompare(String(b),undefined,{sensitivity:'base'}))}return [...dayAssigned,...rest]})();
 if((hasUnassigned||hasAiRecipes)&&!groupReorderState)displayedGroups.unshift('');
 // Batch 4: Weekly groups / Other groups / Unassigned sections (flat while reordering groups).
 const sectioned=!groupReorderState,flatUnassigned=sectioned&&meals.length>1;
 const assignedGroups=new Set([weekdayCategories,...mealPlans.map(plan=>plan.weekdayCategories)].flatMap(map=>Object.values(map||{}).flatMap(v=>Array.isArray(v)?v:[v])).filter(cat=>cats.includes(cat)));
 const weeklyGroups=new Set([...cats.filter(cat=>groupUsesRotation(cat)),...assignedGroups].filter(cat=>cats.includes(cat)));
 const sectionOf=category=>category===''?'unassigned':weeklyGroups.has(category)?'weekly':'other';
 if(masterExpandedCategories.has('')&&flatUnassigned)setGroupPageSectionOpen('unassigned',true);
 const forced=new Set([recipeBulkMode&&recipeBulkSourceGroup!==null?sectionOf(recipeBulkSourceGroup):null,newRecipeDraftId!==null?(draft=>draft?.cat===''&&draft?.aiRecipe?'ai':sectionOf(draft?.cat??''))(meals.find(m=>m.id===newRecipeDraftId)):null,...[...masterExpandedCategories].filter(cat=>cat!==''&&displayedGroups.includes(cat)).map(sectionOf)].filter(Boolean));
 const groupSections=new Map();requestAnimationFrame(()=>{const h=document.querySelector('#list .master-categories-heading');if(h)document.documentElement.style.setProperty('--groups-heading-h',Math.round(h.getBoundingClientRect().height)+'px');const t=document.querySelector('#list .master-group-section-toggle');if(t)document.documentElement.style.setProperty('--groups-section-h',Math.round(t.getBoundingClientRect().height)+'px')});
 if(sectioned)for(const [key,label]of [['weekly','Weekly groups'],['other','Other groups'],['ai','AI recipes'],['unassigned','Unassigned']]){
  const members=displayedGroups.filter(cat=>sectionOf(cat)===key);if(key==='unassigned'&&!hasUnassigned||key!=='ai'&&!members.length)continue;
  const open=forced.has(key)||groupPageSectionOpen(key),box=document.createElement('section');box.className='master-group-section';box.dataset.groupSection=key;
  const toggle=document.createElement('button');toggle.type='button';toggle.className='master-group-section-toggle';toggle.setAttribute('aria-expanded',String(open));
  toggle.innerHTML='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="'+(open?'m6 15 6-6 6 6':'m6 9 6 6 6-6')+'"/></svg>';
  const name=document.createElement('span');name.className='master-group-section-name';name.textContent=label;
  const count=document.createElement('span');count.className='master-group-section-count';const n=key==='unassigned'?meals.filter(m=>m.cat===''&&!m.aiRecipe).length:key==='ai'?meals.filter(m=>m.cat===''&&m.aiRecipe).length:members.length;count.textContent=key==='unassigned'||key==='ai'?n+' '+(n===1?'meal':'meals'):n+' '+(n===1?'group':'groups');
  toggle.append(name,count);toggle.onclick=()=>{masterExpansionInitialized=true;if(open)for(const cat of members)masterExpandedCategories.delete(cat);/* v491 (her call 14:18): opening a section no longer closes the others; it opens in place */const wasStuck=open&&box.getBoundingClientRect().top<0;setGroupPageSectionOpen(key,!open);renderList({readOnly:true});
   // Item 21: closing from the pinned header (scrolled inside the section) scrolls back to that header.
   if(wasStuck)requestAnimationFrame(()=>{const head=document.querySelector('.master-group-section[data-group-section="'+key+'"]>.master-group-section-toggle');if(head)window.scrollTo({top:Math.max(0,scrollY+head.getBoundingClientRect().top-8),behavior:'instant'})});};
  const body=document.createElement('div');body.className='master-group-section-body';body.hidden=!open;box.append(toggle,body);wrap.append(box);groupSections.set(key,body);
  if(key==='ai'&&!hasAiRecipes){const empty=document.createElement('p');empty.className='muted ai-recipes-empty';empty.textContent='No AI recipes yet. Recipes you save from Ask AI appear here.';body.append(empty)}
 }
 for(const category of displayedGroups){ 
  const categoryMeals=masterRecipeOrder(category,{scheduledEntries});
  if(category===''&&flatUnassigned){const ai=categoryMeals.filter(m=>m.aiRecipe),rest=categoryMeals.filter(m=>!m.aiRecipe),aiBody=groupSections.get('ai'),body=groupSections.get('unassigned');if(aiBody&&ai.length)renderUnassignedChecklist(aiBody,ai,aiRecipeSelection,true);if(body&&rest.length)renderUnassignedChecklist(body,rest);continue}
  if(!manualRecipeOrdering&&groupUsesRotation(category)){
   const scheduledHere=new Set(scheduledEntries.filter(entry=>entry.planId===activePlanId&&entry.cat===category).map(entry=>sharedRecipeIdentity(entry.meal)));
   const displayRank=meal=>meal.rotation&&meal.rotationSectionPromotion&&Number.isFinite(meal.rotationPromotionPriority)?-1:!meal.rotation?3:scheduledHere.has(sharedRecipeIdentity(meal))?0:scheduledDaysByMeal.has(String(meal.id))?1:2;
   // Keep the underlying queue and the order within each display tier intact.
   categoryMeals.sort((a,b)=>Number(!a.rotation)-Number(!b.rotation));
  }
  const card=document.createElement('section');card.className='master-category-card';card.dataset.category=category;
  const header=document.createElement('div');header.className='master-category-header';header.style.background='#f8f9fa';if(activeGroupNames.has(category)){card.classList.add('master-category-this-week');}
  const expanded=!groupReorderState&&masterExpandedCategories.has(category);card.classList.toggle('master-category-open',expanded);
  const toggle=document.createElement('button');toggle.type='button';toggle.className='master-category-title';toggle.setAttribute('aria-expanded',String(expanded));
  toggle.onclick=()=>{if(groupReorderState)return;masterExpansionInitialized=true;const opening=!masterExpandedCategories.has(category);if(opening&&recipeBulkMode&&category!==recipeBulkSourceGroup)endRecipeBulk(false);if(!opening&&recipeBulkMode&&category===recipeBulkSourceGroup){masterExpandedCategories.delete(category);endRecipeBulk();return}if(opening){if(!recipeBulkMode){masterExpandedCategories.clear();if(category&&groupUsesRotation(category)){setMasterRecipeSectionOpen(category,'rotation',true);setMasterRecipeSectionOpen(category,'up-next',false)}}masterExpandedCategories.add(category)}else masterExpandedCategories.delete(category);if(recipeBulkMode){recipeBulkFocus={cat:category,rotation:true};bulkRecipeRender()}else renderList();if(opening&&!recipeBulkMode)requestAnimationFrame(()=>{const target=[...document.querySelectorAll('.master-category-card')].find(el=>el.dataset.category===category);if(target){/* v581: land the card where its pinned header sits, so nothing under it (like the meal-tab tip) is covered */const head=target.querySelector('.master-category-header'),stick=head?parseFloat(getComputedStyle(head).top)||0:0;scrollTo({top:Math.max(0,target.getBoundingClientRect().top+scrollY-stick),behavior:'smooth'})}});};
  const chevron=document.createElementNS('http://www.w3.org/2000/svg','svg');chevron.setAttribute('viewBox','0 0 24 24');chevron.setAttribute('aria-hidden','true');chevron.innerHTML=expanded?'<path d="m6 15 6-6 6 6"/>':'<path d="m6 9 6 6 6-6"/>';toggle.append(chevron);
  const name=document.createElement('strong'),nameText=document.createElement('span'),nameCount=document.createElement('span');nameText.className='group-name-text';String(category||'Unassigned').split('/').forEach((part,i,a)=>{nameText.append(part+(i<a.length-1?'/':''));if(i<a.length-1)nameText.append(document.createElement('wbr'))});/* v560: wraps after '/' */nameCount.className='group-name-count';nameCount.textContent=' ('+categoryMeals.length+')';name.append(nameText,nameCount);toggle.append(name);
  const count=document.createElement('span');count.className='master-category-count';toggle.append(count);{const days=category?groupDayAbbreviations(category):[];if(days.length){const line=document.createElement('span');line.className='master-category-days';count.append(line);fillGroupDaysLine(line,days);count.classList.add('master-category-count-days');if(days.length>3&&days.length<7)count.classList.add('master-category-count-many');line.onclick=e=>{e.stopPropagation();e.preventDefault();if(!groupReorderState&&!recipeBulkMode){const home=groupHomePlan(category);if(home&&home.id!==activePlanId){loadMealPlan(home.id,false);showTop=false}/* v582: switching the tab keeps you on Meal Groups */openGroupWeekdayPicker(category)}}/* v581: chips edit the tab the group is used on */}}

  header.append(toggle);
  {
  const addMeal=document.createElement('button');addMeal.type='button';addMeal.className='iconbtn';addMeal.title='Add meal';addMeal.setAttribute('aria-label',addMeal.title);addMeal.textContent='+';addMeal.style.cssText='font-size:24px';
  bindGroupControlLabel(addMeal);addMeal.disabled=addingGroupRecipe||newRecipeDraftId!==null;addMeal.onclick=()=>addRecipeToGroup(category);
  /* v597: one icon order everywhere: plus, pencil, three dots. Groups with In rotation / Paused bars get their + on those bars instead. */
  if(!groupReorderState&&!(category&&groupUsesRotation(category)))header.append(addMeal);
  const organize=document.createElement('button');organize.type='button';organize.className='iconbtn group-organize';setIconButton(organize,'more','More options for meals');bindGroupControlLabel(organize);organize.onclick=()=>openGroupMealsMenu(category,null);const organizeNode=expanded&&!(category&&groupUsesRotation(category))?(recipeBulkMode&&recipeOrganizeKind!=='select'&&category===recipeBulkSourceGroup?organizeModeBar():recipeBulkMode?null:(!category||categoryMeals.some(m=>m.spiceMix))?organize:null):null;/* v652: select-all replaces the meals menu (Mixes keep theirs) */
  if(category&&!groupReorderState){const edit=document.createElement('button');edit.type='button';edit.className='iconbtn group-settings';setIconButton(edit,'rename','Edit group');bindGroupControlLabel(edit);edit.onclick=()=>openMasterCategoryEditMenu(category);header.append(edit)}
  if(organizeNode)header.append(organizeNode);
  if(groupReorderState&&category)header.prepend(organizeDragHandle('Reorder group '+category,dir=>{const ids=currentMasterGroupOrder(),at=ids.indexOf(category),next=at+dir;if(next<0||next>=ids.length)return;[ids[at],ids[next]]=[ids[next],ids[at]];if(writeMasterGroupOrder(ids)){const cards=[...wrap.querySelectorAll(':scope>.master-category-card')];for(const id of ids){const card=cards.find(card=>card.dataset.category===id);if(card)wrap.append(card)}}}));
  }
  card.append(header);
  if(expanded){
   const items=document.createElement('div');items.className='master-category-meals';if(typeof appendMealTabTip==='function')appendMealTabTip(items,category,categoryMeals);
   for(const [label,rot] of category&&(groupUsesRotation(category)||isSpiceMixGroupName(category)&&categoryMeals.some(m=>m.spiceMix))?recipeStatusChoices().map(([status,label])=>[label,status]):[['Recipes','all']]){
    let groupMeals=rot==='all'?categoryMeals:categoryMeals.filter(m=>(m.spiceMix?spiceMixStatus(m):recipeStatus(m))===rot);const pausedSort=rot==='up-next'?pausedSortKey():'';if(pausedSort)groupMeals=[...groupMeals].sort(pausedSortCompare(pausedSort));
    const section=document.createElement('div');section.className='master-recipe-section';section.dataset.recipeSection=rot;
    const open=rot==='all'||(masterRecipeSectionSaved(category,rot)||groupMeals.length>0||recipeBulkMode?masterRecipeSectionOpen(category,rot):false),bodyId='master-section-'+cats.indexOf(category)+'-'+section.dataset.recipeSection;
    const group=document.createElement('button');group.type='button';group.className='master-category-group-label';group.setAttribute('aria-expanded',String(open));group.setAttribute('aria-controls',bodyId);group.setAttribute('aria-label',category+': '+label+' ('+groupMeals.length+' recipes)');
    const chevron=document.createElementNS('http://www.w3.org/2000/svg','svg');chevron.setAttribute('viewBox','0 0 24 24');chevron.setAttribute('aria-hidden','true');chevron.innerHTML='<path d="'+(open?'m6 9 6 6 6-6':'m9 6 6 6-6 6')+'"/>';
    const sectionName=document.createElement('span');sectionName.className='master-recipe-section-name';sectionName.textContent=label;
    const sectionCount=document.createElement('span');sectionCount.className='master-recipe-section-count';sectionCount.textContent='('+groupMeals.length+')';group.append(chevron,sectionName,sectionCount);
    group.onclick=async e=>{e.preventDefault();e.stopPropagation();/* v599: opening the other subgroup ends the active action; checked meals ask first */if(recipeBulkMode&&category===recipeBulkSourceGroup&&rot!=='all'&&rot!==recipeBulkSubgroup){if(recipeOrganizeKind==='select'&&recipeBulkIds.size>=3&&await appDialog('Clear your selection?',null,'yesno')!==true)return;endRecipeBulk(false)}const wasOpen=open;forceMasterRecipeSectionOpen(category,rot,!wasOpen);if(wasOpen&&recipeBulkMode&&category===recipeBulkSourceGroup&&rot===recipeBulkSubgroup){/* v660: collapsing keeps the ticks (and the page where it is) */keepRowInPlace('.master-category-card[data-category="'+CSS.escape(category)+'"] .master-recipe-section[data-recipe-section="'+rot+'"]>:first-child',()=>bulkRecipeRender());return}if(!wasOpen&&!recipeBulkMode){setMasterRecipeSectionOpen(category,rot==='rotation'?'up-next':'rotation',false);renderList();requestAnimationFrame(()=>{/* v592: land the GROUP header where it pins, so the opened subgroup bar sits directly beneath it (not hidden above the screen) */const card=[...document.querySelectorAll('.master-category-card')].find(el=>el.dataset.category===category);if(card){const head=card.querySelector('.master-category-header'),stick=head?parseFloat(getComputedStyle(head).top)||0:0;scrollTo({top:Math.max(0,card.getBoundingClientRect().top+scrollY-stick),behavior:'smooth'})}});return}if(recipeBulkMode){recipeBulkFocus={cat:category,rotation:rot};bulkRecipeRender()}else{/* v655: closing a subgroup keeps its header where it was (no page jump) */keepRowInPlace('.master-category-card[data-category="'+CSS.escape(category)+'"] .master-recipe-section[data-recipe-section="'+rot+'"]>:first-child',()=>renderList())}document.getElementById(bodyId)?.previousElementSibling?.querySelector?.('.master-category-group-label')?.focus({preventScroll:true})};
    const sectionBody=document.createElement('div');sectionBody.className='master-recipe-section-recipes';sectionBody.id=bodyId;sectionBody.hidden=!open;if((rot==='up-next'||rot==='rotation')&&!groupMeals.length&&!recipeBulkMode){const none=document.createElement('p');none.className='muted master-paused-empty';none.textContent=rot==='up-next'?'No paused meals yet.':'No meals in rotation yet.';sectionBody.append(none)}/* v633/v634: an empty section says so instead of looking broken */if(rot!=='all'){const head=document.createElement('div');head.className='master-category-group-head';head.append(group);if(open&&!groupReorderState&&!(recipeBulkMode&&recipeOrganizeKind!=='select'&&category===recipeBulkSourceGroup&&rot===recipeBulkSubgroup)&&!(isSpiceMixGroupName(category)&&categoryMeals.some(m=>m.spiceMix))/* v618: the Mixes group menu already has Find / Delete mixes */){const pick=document.createElement('button');pick.type='button';pick.className='iconbtn group-organize group-section-organize';setIconButton(pick,'more','More options for '+label);pick.onclick=e=>{e.preventDefault();e.stopPropagation();openGroupMealsMenu(category,rot)};const plus=document.createElement('button');plus.type='button';plus.className='iconbtn group-organize group-section-organize group-section-add';setIconButton(plus,'add','Add meal to '+label);plus.disabled=addingGroupRecipe||newRecipeDraftId!==null;/* v657: stays put, muted, while selecting; v658: tapping asks to clear the selection */plus.onclick=e=>{e.preventDefault();e.stopPropagation();addRecipeToGroup(category,null,rot==='rotation')};head.append(plus);/* v652: no section menu; sort (Paused) and select-all instead */if(rot==='up-next'&&groupMeals.length>=2){const sort=document.createElement('button');sort.type='button';sort.className='iconbtn group-organize group-section-organize group-section-sort';sort.innerHTML='<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 6h13M3 12h9M3 18h5M18 8v10m0 0-3-3m3 3 3-3"/></svg>';sort.title='Sort meals';sort.setAttribute('aria-label','Sort '+label+' meals');sort.onclick=e=>{e.preventDefault();e.stopPropagation();openPausedSortMenu(category)};head.append(sort)}/* v653: no select-all (her call) */}else if(open&&recipeBulkMode&&recipeOrganizeKind!=='select'&&category===recipeBulkSourceGroup&&rot===recipeBulkSubgroup)head.append(organizeModeBar());section.append(head)}section.append(sectionBody);items.append(section);
    for(const m of groupMeals){
     const row=document.createElement('div');row.className='master-category-meal';row.dataset.mealId=String(m.id);const manualMoves=[];if(featuredColorById.has(String(m.id))){row.style.backgroundColor=featuredColorById.get(String(m.id));row.style.borderRadius='8px';row.classList.add('featured-top-meal')}bindMealSwipe(row,m);
     if(rot==='rotation'&&manualRecipeOrdering&&!m.spiceMix){for(const [glyph,dir] of [['↑',-1],['↓',1]]){const btn=document.createElement('button');btn.type='button';btn.className='move';btn.textContent=glyph;btn.title=(dir<0?'Up':'Down')+': tap to move to '+(dir<0?'top':'bottom')+', hold to move one position';bindMasterCategoryMove(btn,m,dir);manualMoves.push(btn)}}

     const name=document.createElement('button');name.type='button';name.className='master-category-meal-name';name.textContent=m.name||'Untitled meal';bindGroupMealPress(name,m);const mealInfo=document.createElement('div');mealInfo.className='master-meal-info';const nameLine=document.createElement('div');nameLine.className='shared-meal-name-line';nameLine.append(name);
     const hasOutgoing=Array.isArray(m.linkedMealIds)&&m.linkedMealIds.some(id=>meals.some(other=>String(other.id)===String(id)));
     const hasIncoming=meals.some(other=>other!==m&&Array.isArray(other.linkedMealIds)&&other.linkedMealIds.some(id=>String(id)===String(m.id)));
     if(hasIncoming&&!hasOutgoing){const fullName=String(m.name||'Untitled meal');const lastSpace=fullName.lastIndexOf(' ');if(lastSpace>0){name.textContent=fullName.slice(0,lastSpace);nameLine.append(document.createTextNode(' '));const ending=document.createElement('span');ending.className='linked-name-ending';const lastWord=document.createElement('button');lastWord.type='button';lastWord.className='master-category-meal-name';lastWord.textContent=fullName.slice(lastSpace+1);bindGroupMealPress(lastWord,m);ending.append(lastWord);nameLine.append(ending)}const relatedButton=document.createElement('button');relatedButton.type='button';relatedButton.className='related-meal-indicator';relatedButton.innerHTML='<svg viewBox="0 0 24 24" aria-hidden="true">'+appIconSvg.linked+'</svg>';relatedButton.title='View shared meals';relatedButton.setAttribute('aria-label','View meals linked to '+(m.name||'this recipe'));relatedButton.onclick=e=>{e.preventDefault();e.stopPropagation();showRelatedMeals(m)};if(lastSpace>0){nameLine.lastElementChild.append(relatedButton)}else{nameLine.append(relatedButton)}}if(m.needsTweaking===true){const flag=needsTweakingIndicator(m);flag.classList.add('group-row-flag');nameLine.classList.add('has-group-flag');nameLine.append(flag)}if(recipeStatus(m)==='up-next'&&m.upNextStar===true&&autoMoveActive(category)&&autoMoveNextUp(category)===m)nameLine.append(nextUpChip());bindRecipeTimerName(nameLine.querySelector('.linked-name-ending .master-category-meal-name')||name,m,false);if(rot==='up-next'||rot==='all'){row.dataset.upNextStar=String(m.upNextStar===true)}else if(rot==='rotation'&&category&&groupUsesRotation(category)&&!showTop)row.dataset.queueRow='rotation';mealInfo.append(nameLine);
     if(Array.isArray(m.linkedMealIds)&&m.linkedMealIds.length){
      const linkedTargets=[...new Map(m.linkedMealIds.map(targetId=>meals.find(x=>String(x.id)===String(targetId))).filter(Boolean).map(target=>[String(target.id),target])).values()];
      if(linkedTargets.length&&!(expandedGroupRecipe===groupRecipeKey(m,category)&&!m.spiceMix)/* v740 (O15): an open row lists its sides in the Sides box */){
       const linkedInfo=document.createElement('div');linkedInfo.className='top-inline-linked';linkedInfo.style.cssText='font-size:13px;color:#637080;margin-top:2px;display:flex;flex-wrap:wrap;gap:2px 7px;align-items:center';
       
       linkedTargets.forEach((target,index)=>{
        if(index){const sep=document.createElement('span');sep.textContent='·';linkedInfo.append(sep)}
        const link=document.createElement('button');link.type='button';link.textContent=target.name||'Untitled meal';link.title='Meal options for '+(target.name||'meal');link.style.cssText='background:none;border:0;padding:0;color:inherit;font:inherit;text-decoration:none;cursor:pointer;text-align:left';
        link.onclick=e=>{e.preventDefault();e.stopPropagation();openSavedMealRecipe(target,null,captureMealEditorOrigin())};
        linkedInfo.append(link);bindRecipeTimerName(link,target,false);appendNeedsTweakingIndicator(linkedInfo,target)
       });mealInfo.append(linkedInfo)
      }
     }
     if(!category&&meals.length===1&&newRecipeDraftId===null){
      const planned=scheduledEntries.find(entry=>entry.meal.id===m.id&&entry.occasional&&!entry.linkedTo);
      const planRecipe=document.createElement('button');planRecipe.type='button';planRecipe.className='smallbtn';planRecipe.style.minHeight='44px';planRecipe.textContent=planned?'Choose a group for rotation':'Add to weekly plan';
      planRecipe.onclick=()=>chooseGroupForFirstMeal(m,planned?{day:planned.day,planId:planned.planId}:null);
      mealInfo.append(planRecipe);
     }

     row.append(mealInfo,...manualMoves);
     appendGroupInlineActions(row,mealInfo,nameLine,m,category);bindRecipeBulkRow(row,m);if(!recipeBulkMode&&!groupReorderState&&category&&!m.temporaryMeal)appendRowSelectCheck(row,m,category);/* v653: open cards keep their box *//* v652: always-visible checkbox */const bulkRowActive=recipeBulkMode&&category===recipeBulkSourceGroup&&(recipeBulkSubgroup===null||bulkRecipeSubgroup(m)===recipeBulkSubgroup);if(recipeBulkMode&&!bulkRowActive)row.classList.add('recipe-bulk-other-group');if(bulkRowActive&&recipeOrganizeKind==='delete')row.append(organizeDeleteButton(m));if(bulkRowActive&&recipeOrganizeKind==='status'&&category&&groupUsesRotation(category)){const status=recipeSectionMoveButton(m);status.classList.add('organize-row-status');row.append(status)}if(bulkRowActive&&recipeOrganizeKind==='reorder'&&rot==='up-next'){/* v653: pins stay visible, so no pinned line or caption (her call) */row.append(organizeDragHandle('Reorder '+m.name,dir=>moveUpNextRecipe(m,dir,groupMeals.filter(other=>other.upNextStar===m.upNextStar))))}else if(bulkRowActive&&recipeOrganizeKind==='reorder'&&rot==='rotation'&&category&&groupUsesRotation(category)){row.append(organizeDragHandle('Reorder '+m.name,dir=>{const queue=regularsQueue(category),at=queue.indexOf(m),other=queue[at+dir];if(other)reorderQueueRecipe(m,other,dir<0)}))}
     appendScheduledRecipeWeekdays(row,m,scheduledDaysByMeal);{const weekdays=row.querySelector(':scope>.master-meal-weekdays');if(weekdays)nameLine.querySelector('.group-row-actions').prepend(weekdays)}placeNameBadges(nameLine,row);
     if(category&&(m.aiAdded||m.aiRecipe)&&!m.lastCooked&&!m.aiSeen){const spark=document.createElement('span');spark.className='ai-new-marker';spark.setAttribute('role','img');spark.setAttribute('aria-label','New from AI. Tap to dismiss');spark.title='New from AI: tap to dismiss, or cook it to clear';spark.innerHTML='<svg viewBox="0 0 24 24" aria-hidden="true" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3l1.8 4.7L18.5 9.5l-4.7 1.8L12 16l-1.8-4.7L5.5 9.5l4.7-1.8z"/></svg>';spark.onclick=()=>{};name.append(spark);name.addEventListener('click',ev=>{const box=spark.getBoundingClientRect(),near=ev.clientX>=box.left-10&&ev.clientX<=box.right+10&&ev.clientY>=box.top-10&&ev.clientY<=box.bottom+10;if(!ev.target.closest('.ai-new-marker')&&!near)return;ev.preventDefault();ev.stopPropagation();snapshot();m.aiSeen=true;persist();if(recipeBulkMode)bulkRecipeRender();else renderList()},true)}
     
     if(row.dataset.upNextStar!==undefined)requestAnimationFrame(()=>alignUpNextPin(row));/* v650 */
     if((rot==='up-next'||rot==='all')&&row.dataset.upNextStar!==undefined&&!m.spiceMix){/* v661: flat groups too. v656: a thin line + tiny caption divide pinned from unpinned meals in every mode (replaces the pin watermark) */const ord=groupMeals.filter(o=>!o.spiceMix),at=ord.indexOf(m);if(ord.some(o=>o.upNextStar===true)&&ord.some(o=>o.upNextStar!==true)){if(at===0&&m.upNextStar===true)row.classList.add('pin-caption-above');else if(at>0&&m.upNextStar!==true&&ord[at-1].upNextStar===true)row.classList.add('pin-divider-above')}}
     if(row.classList.contains('pin-caption-above')){const caption=document.createElement('div');caption.className='pin-reorder-caption';caption.textContent='Pinned meals';sectionBody.append(caption)}/* v648: reorder mode only */
     sectionBody.append(row);
    }
   }
   /* v635: Add meals and Create AI recipes live in one collapsed Explore section, which the Explore new meals setting can switch off */
   const exploreItems=[];
   /* v640: search link sits above the AI link, same look */if(!groupReorderState&&category){const box=document.createElement('div');box.className='group-ai-ideas';const find=document.createElement('button');find.type='button';find.className='group-ai-ideas-toggle';find.innerHTML='<svg viewBox="0 0 24 24" aria-hidden="true" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>';const findLabel=document.createElement('span');findLabel.textContent='Find recipes for '+category;find.append(findLabel);find.onclick=ev=>{ev.preventDefault();ev.stopPropagation();openFindRecipesForGroup(category)};box.append(find);exploreItems.push(box)}
   {const ideasNode=!groupReorderState&&typeof aiGroupIdeasNode==='function'?aiGroupIdeasNode(category):null;if(ideasNode)exploreItems.push(ideasNode)}
   if(exploreItems.length&&aiFeaturesOn()&&exploreMealsOn()){const open=masterRecipeSectionOpen(category,'explore'),bodyId='master-explore-'+cats.indexOf(category);const section=document.createElement('div');section.className='master-recipe-section master-explore-section';section.dataset.recipeSection='explore';
    const group=document.createElement('button');group.type='button';group.className='master-category-group-label';group.setAttribute('aria-expanded',String(open));group.setAttribute('aria-controls',bodyId);group.setAttribute('aria-label',category+': Explore');
    const chevron=document.createElementNS('http://www.w3.org/2000/svg','svg');chevron.setAttribute('viewBox','0 0 24 24');chevron.setAttribute('aria-hidden','true');chevron.innerHTML='<path d="'+(open?'m6 9 6 6 6-6':'m9 6 6 6-6 6')+'"/>';
    const name=document.createElement('span');name.className='master-recipe-section-name';name.textContent='Explore';group.append(chevron,name);
    group.onclick=e=>{e.preventDefault();e.stopPropagation();forceMasterRecipeSectionOpen(category,'explore',!open);renderList();if(!open)requestAnimationFrame(()=>{/* v660: opening Explore brings it to mid-screen */const sec=[...document.querySelectorAll('.master-category-card')].find(el=>el.dataset.category===category)?.querySelector('.master-explore-section');if(sec)scrollTo({top:Math.max(0,sec.getBoundingClientRect().top+scrollY-innerHeight*.3),behavior:'smooth'})})};
    const head=document.createElement('div');head.className='master-category-group-head';head.append(group);
    const body=document.createElement('div');body.className='master-recipe-section-recipes master-explore-body';body.id=bodyId;body.hidden=!open;body.append(...exploreItems);
    section.append(head,body);items.append(section)}
   card.append(items);
  }
  (sectioned&&groupSections.get(sectionOf(category))||wrap).append(card);
 }
 if(!cats.length&&!hasUnassigned){const empty=document.createElement('div');empty.textContent='No groups yet. Tap + to add one.';wrap.append(empty)}
 list.append(wrap);restoreGroupReturnScroll();if(recipeBulkMode)updateRecipeBulkUI();installMasterGroupDragging(wrap,null);installUpNextDragging(wrap);alignRowChecks();
}
let mealSlotDragCleanup=null;
function saveMealSlotOrder(ids){
 if(ids.length!==mealPlans.length||new Set(ids).size!==ids.length||ids.some(id=>!mealPlans.some(plan=>plan.id===id)))return false;
 if(ids.every((id,i)=>id===mealPlans[i].id))return true;
 const before=captureState(),previous=mealPlans;mealPlans=ids.map(id=>previous.find(plan=>plan.id===id));
 try{localStorage.setItem(mealPlansKey,JSON.stringify({plans:mealPlans,activeId:activePlanId}));snapshot(before);return true}catch(error){mealPlans=previous;showAppMessage('Meal slots could not be reordered. Your previous order is unchanged.');return false}
}
function openMealSlotManager(planId){
 const plan=mealPlans.find(plan=>plan.id===planId);if(!plan)return;const initialIds=mealPlans.map(plan=>plan.id),ids=[...initialIds],d=recipeBulkDialog('Rename meal slot');d.panel.classList.add('meal-slot-manager');
 const field=document.createElement('input');field.type='text';field.value=plan.name;field.setAttribute('aria-label','Meal slot name');
 const actions=document.createElement('div');actions.className='meal-unified-actions';
 for(const [dir,label]of [[-1,'Move slot left'],[1,'Move slot right']]){const button=document.createElement('button');button.type='button';setIconButton(button,dir<0?'left':'right',label);button.onclick=()=>{const i=ids.indexOf(planId),j=i+dir;if(j<0||j>=ids.length)return;[ids[i],ids[j]]=[ids[j],ids[i]];position.textContent='Position '+(j+1)+' of '+ids.length};actions.append(button)}
 const position=document.createElement('small');position.textContent='Position '+(ids.indexOf(planId)+1)+' of '+ids.length;
 const save=document.createElement('button');save.type='button';setIconButton(save,'save','Save meal slot');save.onclick=()=>{const name=field.value.trim();if(!name){field.focus();return}if(initialIds.join()!==mealPlans.map(p=>p.id).join())return;const before=captureState(),oldName=plan.name,oldPlans=mealPlans;plan.name=name;mealPlans=ids.map(id=>oldPlans.find(p=>p.id===id));try{localStorage.setItem(mealPlansKey,JSON.stringify({plans:mealPlans,activeId:activePlanId}));if(oldName!==name||ids.join()!==initialIds.join())snapshot(before);d.close();renderList({readOnly:true})}catch(error){plan.name=oldName;mealPlans=oldPlans;showAppMessage('Meal slot could not be saved. Your previous name and order are unchanged.')}};
 const remove=document.createElement('button');remove.type='button';setIconButton(remove,'delete','Delete meal slot');remove.disabled=mealPlans.length<2;remove.onclick=async()=>{if(!await appDialog('Delete meal plan “'+plan.name+'”? Recipes will be kept.',null,'yesno'))return;snapshot();saveActiveMealPlan();mealPlans=mealPlans.filter(p=>p.id!==planId);d.close();if(activePlanId===planId)loadMealPlan(mealPlans[0].id);else{saveActiveMealPlan();renderList()}};
 const close=document.createElement('button');close.type='button';setIconButton(close,'cancel','Cancel meal slot changes');close.onclick=d.close;actions.append(save,remove,close);d.panel.append(field,position,actions);close.focus({preventScroll:true});
}
let mealSlotSuppressClickUntil=0;
function bindMealSlotGestures(button,plan,bar){
 let press=null,frame=0,events=null;
 const reset=()=>{cancelAnimationFrame(frame);clearTimeout(press?.timer);events?.abort();events=null;for(const tab of bar.querySelectorAll('.meal-plan-tab'))tab.style.opacity='';press=null};
 const reorderAt=x=>{if(!press?.drag)return;const target=[...bar.querySelectorAll('.meal-plan-tab')].find(tab=>{const r=tab.getBoundingClientRect();return x>=r.left&&x<=r.right}),moving=bar.querySelector('[data-plan-id="'+plan.id+'"]');if(target&&target!==moving){const box=target.getBoundingClientRect();bar.insertBefore(moving,x<box.left+box.width/2?target:target.nextSibling)}press.ids=[...bar.querySelectorAll('.meal-plan-tab')].map(tab=>tab.dataset.planId)};
 const edge=()=>{if(!press?.drag)return;const box=bar.getBoundingClientRect(),delta=press.x<box.left+35?-8:press.x>box.right-35?8:0;if(delta){bar.scrollLeft+=delta;reorderAt(press.x)}frame=requestAnimationFrame(edge)};
 const finish=(event,cancel=false)=>{if(!press)return;const {held,drag,ids}=press;reset();if(held){mealSlotSuppressClickUntil=performance.now()+450;if(event?.cancelable)event.preventDefault();event?.stopPropagation()}if(cancel){if(held)renderList({readOnly:true});return}if(drag){saveMealSlotOrder(ids);renderList({readOnly:true})}else if(held)requestAnimationFrame(()=>{if(button.isConnected)openMealSlotManager(plan.id)})};
 const move=(event,x,y)=>{if(!press)return;press.x=x;const dx=x-press.startX,dy=y-press.startY;if(!press.held){if(Math.hypot(dx,dy)>10)reset();return}if(event.cancelable)event.preventDefault();if(!press.drag&&Math.abs(dx)>10&&Math.abs(dx)>Math.abs(dy)){press.drag=true;bar.querySelector('[data-plan-id="'+plan.id+'"]').style.opacity='.6';edge()}if(press.drag)reorderAt(x)};
 const begin=(event,x,y,touchId=null)=>{if(press)return;events=new AbortController();press={x,startX:x,startY:y,held:false,drag:false,ids:mealPlans.map(p=>p.id),touchId,pointerId:event.pointerId};press.timer=setTimeout(()=>{if(!press)return;press.held=true;if(touchId===null)bar.setPointerCapture?.(event.pointerId)},550);
  if(touchId!==null){
   // Native touch events keep their original target while Android transfers/cancels
   // implicit pointer capture. They also let ordinary swipes scroll before the hold.
   document.addEventListener('touchmove',e=>{if(e.touches.length!==1){finish(e,true);return}const t=[...e.touches].find(t=>t.identifier===touchId);if(t)move(e,t.clientX,t.clientY)},{passive:false,signal:events.signal});
   document.addEventListener('touchend',e=>{if([...e.changedTouches].some(t=>t.identifier===touchId))finish(e)},{passive:false,signal:events.signal});
   document.addEventListener('touchcancel',e=>finish(e,true),{signal:events.signal});
  }
 };
 button.addEventListener('touchstart',e=>{if(e.touches.length!==1){finish(e,true);return}const t=e.changedTouches[0];begin(e,t.clientX,t.clientY,t.identifier)},{passive:true});
 button.addEventListener('pointerdown',e=>{if(e.pointerType==='touch'||e.button!==0)return;begin(e,e.clientX,e.clientY)});
 bar.addEventListener('pointermove',e=>{if(press?.touchId===null)move(e,e.clientX,e.clientY)});
 bar.addEventListener('pointerup',e=>{if(press?.touchId===null)finish(e)});
 bar.addEventListener('pointercancel',e=>{if(press?.touchId===null)finish(e,true)});
 bar.addEventListener('lostpointercapture',e=>{if(e.target===bar&&press?.touchId===null)finish(e,true)});
 button.addEventListener('click',e=>{if(performance.now()<mealSlotSuppressClickUntil){e.preventDefault();e.stopImmediatePropagation()}},true);button.oncontextmenu=e=>e.preventDefault();button.setAttribute('aria-keyshortcuts','F2 Alt+ArrowLeft Alt+ArrowRight');button.title='Hold to rename or drag to reorder; F2 to manage';
 button.addEventListener('keydown',e=>{if(e.altKey&&['ArrowLeft','ArrowRight'].includes(e.key)){e.preventDefault();const ids=mealPlans.map(p=>p.id),i=ids.indexOf(plan.id),j=i+(e.key==='ArrowLeft'?-1:1);if(j<0||j>=ids.length)return;[ids[i],ids[j]]=[ids[j],ids[i]];saveMealSlotOrder(ids);renderList({readOnly:true})}else if(e.key==='F2'){e.preventDefault();openMealSlotManager(plan.id)}else if(e.key==='Escape')finish(e,true)});
 const abort=()=>finish(null,true),hidden=()=>{if(document.hidden)abort()};window.addEventListener('blur',abort);document.addEventListener('visibilitychange',hidden);const previous=mealSlotDragCleanup;mealSlotDragCleanup=()=>{previous?.();window.removeEventListener('blur',abort);document.removeEventListener('visibilitychange',hidden);reset()};
}

function renderList(options={}){mealSlotDragCleanup?.();mealSlotDragCleanup=null;if(recipeBulkMode&&(showTop||editId!==null))endRecipeBulk();masterGroupDragCleanup?.();masterGroupDragCleanup=null;if(!options.readOnly)reconcileActiveLinkedMeals();rememberCurrentView();
 if(isOnboardingZeroState()){renderOnboardingWelcome();return}
 if(lowerSettingsVisible){
  const old=document.getElementById('planSettingsPanel');
  if(old)lowerOpenGroups=new Set([...old.querySelectorAll('details[data-settings-group][open]')].map(d=>d.dataset.settingsGroup));
 }

 if(allMealsActive&&!(showMealPlanTabs&&mealPlans.length>1))allMealsActive=false;// Week overview only exists with meal tabs on and 2+ tabs (v578).
 document.body.classList.toggle('overview-without-category-pins',showTop&&(allMealsActive||groceryTabActive));if(!options.readOnly)resetGroceriesForNewTopMeals();document.querySelectorAll('.add-meal-floating').forEach(b=>b.remove());if(!options.readOnly)persist();let list=$('list');restorePlanCardScroll();const categoryRow=document.getElementById('categoryButtons');if(categoryRow&&categoryRow.parentNode!==$('tabs'))$('tabs').append(categoryRow);const editorEl=$('editor');if(editorEl&&list.contains(editorEl))document.body.insertBefore(editorEl,list);list.classList.toggle('top-summary',showTop);list.innerHTML='';if(aiTabActive&&(!showTop||groceryTabActive||allMealsActive))aiTabActive=false;if(aiTabActive&&editId===null){renderAskAiPage(list);addFloatingViewButtons();return}if(!showTop){groceryTabActive=false,aiTabActive=false;allMealsActive=false;addFloatingViewButtons()}if(showTop){if(showTop&&showMealPlanTabs&&!allMealsActive&&!groceryTabActive){
 const tabBar=document.createElement('div');tabBar.className='meal-plan-tabs';tabBar.setAttribute('role','tablist');tabBar.setAttribute('aria-label','Meal plans');
 for(const plan of mealPlans){
  const tab=document.createElement('div');tab.className='meal-plan-tab'+(plan.id===activePlanId&&!groceryTabActive&&!allMealsActive?' selected':'');
  const name=document.createElement('button');name.type='button';name.className='meal-plan-tab-name';name.textContent=plan.name;name.setAttribute('role','tab');name.setAttribute('aria-selected',String(plan.id===activePlanId&&!groceryTabActive&&!allMealsActive));
  name.onclick=()=>{if(plan.id!==activePlanId)navigateAfterSettings(()=>loadMealPlan(plan.id));else if(groceryTabActive||allMealsActive)navigateAfterSettings(()=>{groceryTabActive=false,aiTabActive=false;allMealsActive=false;renderList()})};
  // Open tab editing as soon as the hold threshold is reached. On touch
  // devices a contextmenu/click may also fire; suppress both after a hold.
  tab.dataset.planId=plan.id;bindMealSlotGestures(name,plan,tabBar);
  tab.append(name);tabBar.append(tab);

 }
 const add=document.createElement('button');add.type='button';add.className='meal-plan-add';add.textContent='+';add.onclick=openAddMealTabDialog;add.setAttribute('aria-label','Add meal tab');add.title='Add meal tab';add.style.minWidth=add.style.minHeight='44px';tabBar.append(add);
 list.append(tabBar);requestAnimationFrame(()=>{const selected=tabBar.querySelector('.selected');if(selected)tabBar.scrollLeft=Math.max(0,selected.offsetLeft-tabBar.offsetLeft-16)});
 if(splitPlanSettings()&&categoryRow)tabBar.after(categoryRow);
 if(activeTabMenuId&&mealPlans.some(p=>p.id===activeTabMenuId)){
  const menu=document.createElement('div');menu.className='catmenu meal-plan-menu';
  const selected=mealPlans.find(p=>p.id===activeTabMenuId);
  function arrow(direction,label){
   const b=document.createElement('button');b.className='arrow iconbtn';b.title=label;b.setAttribute('aria-label',label);
   b.innerHTML=direction<0?'<svg viewBox="0 0 24 24"><path d="M19 12H5M11 6l-6 6 6 6"/></svg>':'<svg viewBox="0 0 24 24"><path d="M5 12h14m-6-6 6 6-6 6"/></svg>';
   b.onclick=()=>{const i=mealPlans.findIndex(p=>p.id===selected.id),j=i+direction;if(j<0||j>=mealPlans.length)return;snapshot();[mealPlans[i],mealPlans[j]]=[mealPlans[j],mealPlans[i]];saveActiveMealPlan();renderList()};menu.append(b);
  }
  arrow(-1,'Move tab left');arrow(1,'Move tab right');
  async function rename(){
   const next=await appDialog('Rename meal plan',selected.name,'prompt');
   if(next&&next.trim()){snapshot();selected.name=next.trim();saveActiveMealPlan();activeTabMenuId=null;renderList()}
  }
  async function remove(){
   if(mealPlans.length===1){await showAppMessage('Keep at least one meal plan.');return}
   if(!await appDialog('Delete meal plan “'+selected.name+'”? Recipes will be kept.',null,'yesno'))return;
   snapshot();saveActiveMealPlan();mealPlans=mealPlans.filter(p=>p.id!==selected.id);
   activeTabMenuId=null;
   if(activePlanId===selected.id){
    const plan=mealPlans[0];activePlanId=plan.id;
    weekdayCategories=JSON.parse(JSON.stringify(plan.weekdayCategories));weekdayMealOverrides={...(plan.weekdayMealOverrides||{})};autoPinTopCategories=true;
   }
   saveActiveMealPlan();render();
  }
  for(const [title,type,action] of [['Rename','rename',rename],['Delete','delete',remove],['Cancel','cancel',()=>{activeTabMenuId=null;renderList()}]]){
   const b=document.createElement('button');b.className='smallbtn';setIconButton(b,type,title);b.onclick=action;menu.append(b);
  }
  tabBar.after(menu);
 }
}
 if(!allMealsActive&&!groceryTabActive){const title=document.createElement('h2');title.className='view-page-title meal-plan-title';title.textContent=(rotationWeekOffset?'Next Week’s ':'This Week’s ')+mealPlanTitleNoun();{const planAhead=document.createElement('button');planAhead.type='button';planAhead.className='iconbtn plan-ahead-open';setIconButton(planAhead,'calendar','Plan ahead');planAhead.onclick=openPlanAheadDialog;title.classList.add('has-plan-ahead');const tipsBtn=document.createElement('button');tipsBtn.type='button';tipsBtn.className='iconbtn side-tips-restore plan-tips-restore';setIconButton(tipsBtn,'tip','Show tips');tipsBtn.hidden=!sideTipsAnyHidden();tipsBtn.onclick=()=>setSideTipsHidden(false);title.append(tipsBtn,planAhead)}list.prepend(title);const header=document.createElement('div');header.className='rotation-compact-header';header.append(rotationWeekControls());const sticky=document.createElement('div');sticky.className='meal-controls-sticky';const tabs=list.querySelector(':scope>.meal-plan-tabs');if(tabs&&mealPlans.length>1)sticky.append(tabs);/* v579: a single tab scrolls away with the page */sticky.append(header);list.append(sticky)}
 if(!allMealsActive&&!groceryTabActive&&rotationWeekOffset){renderRotationWeekPreview(list);addFloatingViewButtons();return;}
 if(groceryTabActive){renderGroceryViewToolbar(list);renderMasterGroceryTab(list);addFloatingViewButtons();return;}
const topControls=document.createElement('div');topControls.className='top-controls';appendMealPlanSettingsGear(topControls);list.append(topControls);placeViewToolbar(topControls);
if(!allMealsActive&&!groceryTabActive){appendOnboardingHint(list);const setup=typeof appendSetupBanner==='function'&&appendSetupBanner(list);if(!meals.length&&!setup&&!(typeof setupStage==='function'&&setupStage()))appendFirstRecipePrompt(list)}
if(!allMealsActive&&!groceryTabActive)appendRotationSetupPrompt(list);
appendMealPlanSettingsPanel(list);
if(allMealsActive){renderAllMealsOverview(list);addFloatingViewButtons();return;}
addFloatingViewButtons();renderTodayTodo();

 const displayedTop=getDisplayedWeekdayMeals(),currentPlan=mealPlans.find(p=>p.id===activePlanId),temporarySlots=weekSchedule(currentPlan).slots;
for(const day of orderedDays()){
 const assigned=getDayCategories(day);
 if(!assigned.length&&!displayedTop.some(item=>item.day===day))displayedTop.push({day,cat:null,meal:null});
 // The planner returns real meals only. Keep every assigned group visible when
 // some groups have no eligible recipe, even if another group already has one.
 if(!temporarySlots[temporarySlotKey(day,null)])for(const cat of assigned){
  if(!displayedTop.some(item=>item.day===day&&item.cat===cat)&&!temporarySlots[temporarySlotKey(day,cat)])displayedTop.push({day,cat,meal:null,needsRotation:true});
 }
}
for(const entry of emptyWeekEntries(currentPlan)){
 const assigned=getDayCategories(entry.day),independent=getDisplayedWeekdayMealsForPlan(currentPlan,null,null,null,true).some(item=>item.day===entry.day&&item.cat===entry.cat&&item.occasional&&item.linkedTo==null);
 if(entry.cat!=='@day'&&!assigned.includes(entry.cat)&&!independent)continue;
 // A leftover empty mark whose old meal is gone must not draw a second card beside the meal now in that slot.
 if(entry.cat!=='@day'&&displayedTop.some(item=>item.day===entry.day&&item.cat===entry.cat&&item.meal&&item.linkedTo==null&&!item.temporaryEmpty))continue;
 for(let i=displayedTop.length-1;i>=0;i--)if(displayedTop[i].day===entry.day&&!displayedTop[i].meal&&!displayedTop[i].temporaryEmpty&&(entry.cat==='@day'||displayedTop[i].cat===entry.cat||displayedTop[i].cat==null))displayedTop.splice(i,1);
 displayedTop.push({...entry,meal:null,temporaryEmpty:true});
}
const dayOrder=orderedDays(),displayPlan=mealPlans.find(p=>p.id===activePlanId),underlyingDisplay=displayPlan.weekSchedule?queueWeekEntries(displayPlan):null;const assignedRank=entry=>{const index=getDayCategories(entry.day).indexOf(entry.cat);return index<0?cats.length:index};
const orderedRank=entry=>weekDisplayRank(displayPlan,entry.meal?entry:{...entry,meal:{id:''}},underlyingDisplay);
displayedTop.sort((a,b)=>dayOrder.indexOf(a.day)-dayOrder.indexOf(b.day)||(underlyingDisplay&&weekSchedule(displayPlan).order[a.day]?.length?orderedRank(a)-orderedRank(b):assignedRank(a)-assignedRank(b)));
// Linked recipes without a manually assigned second group appear beneath
// their parent recipe, rather than occupying an additional weekday slot.
const composite=planInlineAccompaniments(currentPlan,displayedTop),inlineLinkedByParent=composite.byParent;for(let i=displayedTop.length-1;i>=0;i--)if(composite.hidden.has(displayedTop[i]))displayedTop.splice(i,1);
const mealSlotsByDay={};
for(const item of displayedTop)mealSlotsByDay[item.day]=(mealSlotsByDay[item.day]||0)+1;
let previousRenderedDay=null;
const renderedSlotsByDay={};
const cardTasks=null;displayedTop.forEach(entry=>{list.append(decoratePastAndTodayCard(renderPlanMealCard(currentPlan,entry,{tasks:cardTasks,linked:inlineLinkedByParent.get(entry.day+'|'+String(entry.meal?.id))||[]})))});appendExtraMealsCard(list,currentPlan);return}if(!showTop){renderMasterCategories(list);return}if(!active)return;const featuredColorById=new Map();for(const entry of getDisplayedWeekdayMealsForPlan(masterDisplayPlan())){if(!featuredColorById.has(String(entry.meal.id)))featuredColorById.set(String(entry.meal.id),colorForDay(entry.day))} [['IN ROTATION',true],['IDEAS',false]].forEach(([title,rot])=>{let h=document.createElement('div');h.className='section';h.textContent=title;list.append(h);masterRecipeOrder(active).filter(m=>m.rotation===rot).forEach(m=>{let row=document.createElement('div');row.className='meal';row.dataset.mealId=String(m.id);if(featuredColorById.has(String(m.id))){row.style.backgroundColor=featuredColorById.get(String(m.id));row.style.borderRadius='8px';row.classList.add('featured-top-meal')}bindMealSwipe(row,m);if(rot&&manualRecipeOrdering){let up=document.createElement('button');up.className='move';up.textContent='↑';up.title='Tap: move to top; long press: move up one';up.setAttribute('aria-label','Move '+(m.name||'meal')+' up');function bindMoveArrow(btn,dir){let holdTimer=null,held=false;btn.addEventListener('pointerdown',()=>{held=false;holdTimer=setTimeout(()=>{held=true;const group=meals.filter(x=>x.cat===m.cat&&x.rotation);const pos=group.findIndex(x=>x.id===m.id),target=pos+dir;if(pos<0||target<0||target>=group.length)return;snapshot();const other=group[target],a=meals.indexOf(m),b=meals.indexOf(other);if(a>=0&&b>=0){meals[a]=other;meals[b]=m;clearOverridesForCat(m.cat);persist();renderList()}},500)});['pointerup','pointerleave','pointercancel'].forEach(ev=>btn.addEventListener(ev,()=>clearTimeout(holdTimer)));btn.onclick=()=>{if(held){held=false;return}moveMasterCategoryMeal(m,dir,false)}}bindMoveArrow(up,-1);row.append(up);let down=document.createElement('button');down.className='move';down.textContent='↓';down.title='Tap: move to bottom; long press: move down one';down.setAttribute('aria-label','Move '+(m.name||'meal')+' down');bindMoveArrow(down,1);row.append(down)}else if(!rot){let cb=document.createElement('input');cb.type='checkbox';cb.className='check';cb.setAttribute('aria-label','Add to rotation');cb.onchange=()=>{if(cb.checked)promoteMealToRotation(m)};row.append(cb)}let body=document.createElement('div');body.className='mealbody';let name=document.createElement('button');name.className='mealname';name.textContent=m.name;name.style.userSelect='none';name.style.webkitUserSelect='none';name.style.webkitTouchCallout='none';name.style.touchAction='pan-y';name.addEventListener('selectstart',e=>e.preventDefault());name.onclick=e=>{if(m.url){e.preventDefault();window.open(m.url,'_blank','noopener')}};bindRenameLongPress(name,m);name.oncontextmenu=e=>e.preventDefault();body.append(name);bindRecipeTimerName(name,m);appendNeedsTweakingIndicator(body,m);appendMealTimes(body,m);row.append(body);list.append(row)})});let add=document.createElement('button');add.className='smallbtn add-meal-floating';add.textContent='+';add.title='Add meal';add.setAttribute('aria-label','Add meal');add.onclick=()=>{snapshot();let m={id:id++,cat:active,name:'',rotation:false,prep:'',cook:'',total:'',url:''};meals.push(m);openEditor(m.id)};document.body.append(add)}function openLinkedMealEditorInline(meal,navigationOrigin=null){openEditor(meal.id,false,navigationOrigin)}
// Undo restores only the removed occurrence and its linked cooking contexts.
// Progress made on retained meals after Skip must remain untouched.
function captureSkippedCookingState(plan,entry){
 const matches=c=>c&&String(c.planId)===String(plan.id)&&c.day===entry.day;
 const sessions=Object.fromEntries(Object.entries(cookingSessions.occurrences).filter(([,v])=>matches(v.context))),scales=Object.fromEntries(Object.entries(occurrenceScales.occurrences).filter(([,v])=>matches(v.context)));
 return JSON.parse(JSON.stringify({keys:[rotationOccurrenceKey({...entry,planId:plan.id})],sessions,scales}));
}
function finishSkippedCookingUndo(undo){
 const saved=undo.skippedCookingState;
 for(const [prior,current]of [[saved.sessions,cookingSessions.occurrences],[saved.scales,occurrenceScales.occurrences]])for(const key of Object.keys(prior))if(!current[key])saved.keys.push(key);
 saved.keys=[...new Set(saved.keys)];
 // Skip is synchronous after choosing an alternative; refine that one Undo entry.
 history[history.length-1]=JSON.stringify(undo);
}
function restoreSkippedCookingState(saved){
 if(!Array.isArray(saved?.keys))return;
 for(const key of saved.keys){for(const [target,prior]of [[cookingSessions.occurrences,saved.sessions],[occurrenceScales.occurrences,saved.scales]]){if(prior?.[key])target[key]=JSON.parse(JSON.stringify(prior[key]));else delete target[key]}}
 writeCookingSessions(cookingSessions);writeOccurrenceScales(occurrenceScales);
}

// A local schedule substitution: no queue movement, cooking event or week advance.
// Only slots whose group is still assigned to that day count; a day whose group was removed keeps no hold on recipes.
function activeSlotChoices(plan){return Object.entries(plan?.cycleSlotChoices||{}).filter(([key])=>{const i=key.indexOf('::');if(i<0)return true;const day=key.slice(0,i),cat=key.slice(i+2),raw=plan.weekdayCategories?.[day],groups=Array.isArray(raw)?raw:[raw];return groups.includes(cat)}).map(([,choice])=>choice)}
/* O5 (v777): the meal 'Use next recipe' picks, worked out without changing anything; skipScheduledMeal uses the same choice,
   so the 'Next scheduled meal' preview always matches what the check then schedules. */
function skipScheduledMealChoice(day,category,meal){
 saveActiveMealPlan();const plan=mealPlans.find(p=>p.id===activePlanId),schedules=new Map(mealPlans.map(p=>[p.id,getDisplayedWeekdayMealsForPlan(p)])),prior=schedules.get(plan.id)||[];
 const current=prior.find(item=>item.day===day&&item.cat===category&&String(item.meal.id)===String(meal.id));
 if(!current||!rotationGroupScheduled(plan,day,category)||current.occasional)return {plan,schedules,prior,current:null};
 const key=weekdaySlotKey(day,category),excluded=new Set([String(meal.id)]);
 // A replacement must not consume another meal displaced earlier this week.
 for(const choice of activeSlotChoices(plan))for(const id of choice.deferredMealIds||[])excluded.add(String(id));
 const possible=automaticSlotCandidates(plan,day,category,meals,prior).filter(m=>!excluded.has(String(m.id)));
 // A day whose original meal was pushed out gets that original back first; next week then chooses fresh.
 const usedNow=new Set([...schedules.values()].flat().filter(item=>item!==current).map(item=>String(item.meal.id))),own=(plan.cycleSlotChoices?.[key]?.deferredMealIds||[]).map(String);
 const original=own.map(id=>meals.find(m=>String(m.id)===id)).find(m=>m&&String(m.id)!==String(meal.id)&&m.cat===category&&recipeStatus(m)==='rotation'&&!usedNow.has(String(m.id)))||null;
 const used=new Set([...schedules.values()].flat().filter(item=>item!==current).map(item=>String(item.meal.id)));
 // Skipping is a schedule edit, not a consumed weighted rotation turn.
 const ranked=possible,next=original||ranked.find(m=>!used.has(String(m.id)))||ranked[0]||null;
 return {plan,schedules,prior,current,key,excluded,possible,own,original,used,ranked,next};
}
async function skipScheduledMeal(day,category,meal){
 if(groceryCheckStorageInvalid){await showAppMessage('Saved grocery selections could not be read. No meal was changed.');return false}
 const {plan,schedules,prior,current,key,excluded,possible,own,original,used,ranked,next}=skipScheduledMealChoice(day,category,meal);
 if(!current){await showAppMessage('This meal has no independent assigned group. Change the one-time meal or skip its parent meal instead.');return false}
 if(!possible.length&&!original){await showAppMessage('No alternative eligible recipe is available. This meal has been kept.');return false}
 const grocery=captureGroceryCheckStates();
 const skipUndo={...JSON.parse(captureState()),skippedCookingState:captureSkippedCookingState(plan,current)};snapshot(JSON.stringify(skipUndo));
 preserveOtherMealPlanChoices(null,null,schedules);
 // Fix unrelated days/tabs even when the only alternative is already scheduled.
 for(const other of mealPlans)for(const entry of schedules.get(other.id)||[]){if(other.id===plan.id&&entry.day===day)continue;const slot=weekdaySlotKey(entry.day,entry.cat),choice=other.cycleSlotChoices?.[slot];if(choice)choice.retain=true}
 const blocked=prior.filter(item=>item.day===day&&item!==current&&(item.meal.linkedMealIds||[]).some(id=>String(id)===String(meal.id))).map(item=>String(item.meal.id));
 plan.weekdayMealOverrides={...plan.weekdayMealOverrides,[key]:String(next.id)};plan.cycleRetainedSlots={...plan.cycleRetainedSlots,[key]:String(next.id)};
 plan.cycleSlotChoices={...plan.cycleSlotChoices,[key]:{mealId:String(next.id),parentId:'',...(isBuiltinSides(category)?{sideSelection:'automatic'}:{}),...(original?{deferredMealIds:own.filter(id=>id!==String(original.id)&&id!==String(meal.id)),blockedParents:blocked}:{skipReplacement:true,deferredMealIds:[...new Set([...own,String(meal.id)])],avoidMealId:String(meal.id),excludedMealIds:[...excluded],blockedParents:blocked})}};
 weekdayMealOverrides={...plan.weekdayMealOverrides};
 const affected=cycleAffectedEntries(prior,[current],plan),retained=prior.filter(item=>!affected.includes(item));if(ranked.some(m=>!used.has(String(m.id))))resolveRotatedMealSlots(plan,[current],retained);weekdayMealOverrides={...plan.weekdayMealOverrides};
 saveWeekdayMealOverrides();reconcileActiveLinkedMeals();reconcileRotatedGroceryChecks(grocery,affected.map(item=>({...item,planId:plan.id})));
 persist();finishSkippedCookingUndo(skipUndo);renderList();return true;
}

function hiddenLinkedSides(plan,day,category,parent){
 if(!day||!plan)return [];
 const entries=getDisplayedWeekdayMealsForPlan(plan),owner=entries.find(entry=>entry.day===day&&entry.cat===category&&String(entry.meal.id)===String(parent.id));if(!owner)return [];
 return [...new Set((parent.linkedMealIds||[]).map(String))].map(id=>meals.find(meal=>String(meal.id)===String(id))).filter(side=>{
  if(!side)return false;const cat=linkedRecipePlacement(plan,day,owner,side,entries),choice=plan.cycleSlotChoices?.[weekdaySlotKey(day,cat)],temp=weekSchedule(plan).slots[temporarySlotKey(day,cat)];
  const hidden=temp?.kind==='empty'||(choice?.blockedParents||[]).some(id=>String(id)===String(parent.id))||(choice?.excludedMealIds||[]).some(id=>String(id)===String(side.id));
  return hidden&&!entries.some(entry=>entry.day===day&&entry.cat===cat&&String(entry.meal.id)===String(side.id));
 }).map(side=>({side,cat:linkedRecipePlacement(plan,day,owner,side,entries)}));
}
function restoreHiddenLinkedSide(day,category,parent,sideId){
 const plan=mealPlans.find(p=>p.id===activePlanId),hidden=hiddenLinkedSides(plan,day,category,parent).find(item=>String(item.side.id)===String(sideId));if(!hidden)return false;
 const rememberedAmounts=heldWeekGroceryQuantities(plan),remembered={...heldWeekGroceryChecks(plan),...(weekSchedule(plan).linkedGroceryChecks||{})},side=hidden.side,cat=hidden.cat,otherHidden=hiddenLinkedSides(plan,day,category,parent).filter(item=>item.cat===cat&&String(item.side.id)!==String(side.id)).map(item=>String(item.side.id));
 const previous=readPreviousRotation(),cycled=previous?.cookingCycledContexts||[],oldPlan=previous?.mealPlans.find(item=>item.id===plan.id),sameParent=oldPlan&&getDisplayedWeekdayMealsForPlan(oldPlan,null,previous).some(entry=>entry.day===day&&entry.cat===category&&String(entry.meal.id)===String(parent.id));
 if(previous&&sameParent&&cycled.some(item=>item.planId===plan.id&&item.day===day&&item.cat===cat&&String(item.mealId)===String(side.id))&&!cycled.some(item=>item.planId===plan.id&&item.day===day&&String(item.mealId)===String(parent.id))){for(const [id,checked]of Object.entries(previous.groceryOccurrenceChecks?.checks||{}))if(!Object.hasOwn(remembered,id))remembered[id]=checked}
 previouslyActiveLinkedIds.add(String(side.id));
 const result=changeTemporaryWeek(current=>{
  clearTemporarySlot(current,day,cat);const key=weekdaySlotKey(day,cat),old=current.cycleSlotChoices?.[key]||{};
  current.cycleSlotChoices={...(current.cycleSlotChoices||{}),[key]:{...old,mealId:String(side.id),parentId:String(parent.id),retain:false,substitution:false,empty:false,blockedParents:(old.blockedParents||[]).filter(id=>String(id)!==String(parent.id)),excludedMealIds:[...new Set([...(old.excludedMealIds||[]).filter(id=>String(id)!==String(side.id)),...otherHidden])]}};
  if(rotationGroupScheduled(current,day,cat)){setWeekdayOverride(day,cat,side.id);current.weekdayMealOverrides={...weekdayMealOverrides};current.cycleRetainedSlots={...(current.cycleRetainedSlots||{}),[key]:String(side.id)}}
 });
 if(result){for(const source of getGroceryContributions(true))if(source.planId===plan.id&&source.day===day&&source.cat===cat&&String(source.mealId)===String(side.id)){const saved=remembered[source.id]??remembered[source.legacyId];if(typeof saved==='boolean')groceryOccurrenceChecks.checks[source.id]=saved;const amount=rememberedAmounts[source.id];if(amount)(groceryOccurrenceChecks.quantities??={})[source.id]={...amount}}saveGroceryOccurrenceChecks();saveActiveMealPlan();renderList()}
 return result;
}
function appendExpandableMealActions(body,card,entry){return appendSharedMealActions(body,card,mealPlans.find(p=>p.id===activePlanId),entry,false)}

function openTopMealActionMenu(day,category,meal,fromLinkedGroup=false,cookingOverride=null,navigationOrigin=null){
 const plan=mealPlans.find(p=>p.id===activePlanId);
 const select=()=>{const occasional=category==='@day'||!getDayCategories(day).length||String(plan?.occasionalMeals?.[day])===String(meal.id),current=occasional?getDisplayedWeekdayMeals().find(item=>item.day===day&&item.occasional&&!item.linkedTo)?.meal:meal;const entry=recipePlanEntries(plan.id).find(entry=>entry.day===day&&entry.cat===category&&String(entry.meal.id)===String(meal.id)&&String(entry.linkedTo||'')===String(cookingOverride?.parentId||''));openWeekdayMealChooser(day,category==='@day'||occasional?null:category/* v649: a one-off day has no group, even when its meal (e.g. Leftovers) belongs to one */,current||meal,occasional,{occurrenceKey:entry?simpleSideOccurrenceKey(plan,entry):null})};
 if(meal.temporaryMeal){
  const dialog=compactMealDialog(meal.name,'One-time meal options',{sheet:true});dialog.box.classList.add('meal-options-compact');const row=(label,action)=>compactMealButton(dialog,label,action).classList.add('meal-option-row');
  row('Change meal',select);row('Edit recipe',()=>openOneTimeMealEditor(day,category,meal));row('Groceries',()=>openTopIngredientChooser(meal));
  if(underlyingSlotMeal(plan,day,category))compactMealButton(dialog,'Restore meal',()=>resumeWeekSlot(day,category));
  {const planned=plannedMealOnDay(plan,day,meal);if(planned)compactMealButton(dialog,'Back to original',()=>backToOriginalMeal(plan.id,planned))}
  for(const item of hiddenLinkedSides(plan,day,category,meal))compactMealButton(dialog,'Restore '+item.side.name,()=>restoreHiddenLinkedSide(day,category,meal,item.side.id));
  return;
 }
 navigationOrigin=navigationOrigin||captureMealEditorOrigin();
 const dialog=compactMealDialog(meal.name||'Meal options',day?'Meal options for '+day:'Meal options',{sheet:true});
 dialog.box.classList.add('meal-options-compact');dialog.box.querySelector('h3').classList.add('meal-options-recipe-title');dialog.box.querySelector('button').setAttribute('aria-label','Close meal options');
 const menuWeek=rotationWeekOffset,resumeMenu=()=>{if(activePlanId!==plan?.id||rotationWeekOffset!==menuWeek)return;const current=meals.find(record=>String(record.id)===String(meal.id));if(current)openTopMealActionMenu(day,category,current,fromLinkedGroup,cookingOverride,navigationOrigin)};
 const edit=()=>fromLinkedGroup?openLinkedMealEditorInline(meal,navigationOrigin):openEditor(meal.id,false,navigationOrigin);
  const cooked=document.createElement('button');cooked.type='button';cooked.className='meal-options-last-cooked';cooked.style.cssText='display:flex;align-items:center;gap:6px;border:0;background:transparent;color:#707782;font:inherit;font-size:12px;font-weight:400;padding:2px 0;min-height:36px;max-width:100%;text-align:left;margin:0 0 12px';const cookedText=document.createElement('span');cooked.append(cookedText);cooked.insertAdjacentHTML('beforeend','<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'+appIconSvg.rename+'</svg>');
  function refreshCooked(){const current=meals.find(record=>String(record.id)===String(meal.id)),label=lastCookedLabel(current||meal);cookedText.textContent=label?label.replace(/^Last cooked /,'Last cooked: '):'Last cooked: Never';cooked.title='Edit last cooked date';cooked.setAttribute('aria-label',cookedText.textContent+' — Edit date for '+(current?.name||meal.name||'recipe'))}
  cooked.onclick=e=>{e.preventDefault();e.stopPropagation();const current=meals.find(record=>String(record.id)===String(meal.id));if(current)dialog.run(()=>editMealCookedDate(current,null,cookingOverride||currentRecipeContext(day,category,current)),resumeMenu)};refreshCooked();

 dialog.box.append(cooked);
 {const favorite=recipeFavoriteButton(meal),toggle=favorite.onclick;favorite.onclick=event=>dialog.run(()=>toggle(event),resumeMenu);favorite.classList.add('meal-options-favorite');dialog.box.firstElementChild.insertBefore(favorite,dialog.box.firstElementChild.lastElementChild)}
 const row=(label,action)=>{const button=compactMealButton(dialog,label,action);button.classList.add('meal-option-row')};
 if(day)row('Change meal',select);
 const entry=day&&recipePlanEntries(plan.id).find(item=>item.day===day&&item.cat===category&&String(item.meal.id)===String(meal.id)&&String(item.linkedTo||'')===String(cookingOverride?.parentId||''));
 if(entry){const key=simpleSideOccurrenceKey(plan,entry);row('Add or edit sides',()=>navigateAfterSettings(()=>openOccurrenceServeWith(plan.id,entry,key)))}
 if(!meal.leftoversCard){row('Edit recipe',edit);row('Groceries',()=>openTopIngredientChooser(meal))}/* v649 */
 if(!day){row('Open recipe',()=>openSavedMealRecipe(meal,null,navigationOrigin));row('Schedule meal',()=>openScheduleMealDialog(meal))}
 if(day&&underlyingSlotMeal(plan,day,category)&&weekSchedule(plan).slots[temporarySlotKey(day,category)])row('Restore meal',()=>resumeWeekSlot(day,category));
 for(const item of hiddenLinkedSides(plan,day,category,meal))row('Restore '+item.side.name,()=>restoreHiddenLinkedSide(day,category,meal,item.side.id));
 {const planned=day&&plannedMealOnDay(plan,day,meal);if(planned)row('Back to original',()=>backToOriginalMeal(plan.id,planned))}
}
// "Back to original": a day filled by Plan ahead returns to the meal that plan replaced, and the plan is removed.
function plannedMealOnDay(plan,day,meal){
 if(!plan||rotationWeekOffset!==0||typeof plannedMealsFor!=='function')return null;const date=cookingLocalDate(cookingDateInWeek(day,mealPlanWeekStart(plan)));
 return plannedMealsFor(plan.id).find(p=>p.date===date&&p.applied===p.date&&(p.mealId==null||p.replaced)&&(p.mealId!=null?String(p.mealId)===String(meal.id):p.name===meal.name))||null;
}
function backToOriginalMeal(planId,item){
 if(!revertPlannedMeal(planId,item)){showAppMessage('This day was changed after it was planned, so there is no original to go back to.');return}
 writePlannedMeals(planId,plannedMealsFor(planId).filter(p=>p.id!==item.id));renderList({readOnly:true});
}
function confirmDuplicateMealChoice(meal,occurrences,target=null){return new Promise(resolve=>{
 const source=occurrences[0],d=recipeBulkDialog((meal.name||'Meal')+' is already planned for '+source.day+(source.weekLabel?' '+source.weekLabel:' this week')+'.'),panel=d.panel;let settled=false,choice=null;
 function finish(value){if(settled)return;settled=true;panel.querySelectorAll('button,input').forEach(control=>control.disabled=true);d.close();shieldMealDialog(document.createElement('div'))();resolve(value)}
 const choices=document.createElement('div');choices.className='meal-dialog-radio-choices';const actions=document.createElement('div');actions.className='meal-unified-actions';const save=document.createElement('button'),cancel=document.createElement('button');save.type=cancel.type='button';setIconButton(save,'save','Confirm meal choice');setIconButton(cancel,'cancel','Cancel meal choice');save.disabled=true;
 for(const [value,label]of [['replace','Use a different meal on '+source.day+(source.weekLabel?' '+source.weekLabel:' this week')],['keep','Keep '+meal.name+' on '+source.day+(source.weekLabel?' '+source.weekLabel:' this week')+' too'],...(target?.swapLabel?[['swap',target.swapLabel]]:[])]){const row=document.createElement('label'),radio=document.createElement('input');radio.type='radio';radio.name='duplicate-meal-choice';radio.value=value;radio.onchange=()=>{choice=value;save.disabled=false};row.append(radio,document.createTextNode(label));choices.append(row)}
 save.onclick=()=>{if(choice)finish({replace:choice==='replace'?source:null,swap:choice==='swap'})};cancel.onclick=()=>finish(null);actions.append(save,cancel);panel.append(choices,actions);
 const observer=new MutationObserver(()=>{if(!d.overlay.isConnected){observer.disconnect();finish(null)}});observer.observe(document.body,{childList:true});cancel.focus({preventScroll:true});
})}
function clearMealDestinationEmpty(plan,day,category,occasional=false,targetKey=null){
 const entries=queueWeekEntries(plan),target=(targetKey&&entries.find(entry=>simpleSideOccurrenceKey(plan,entry)===targetKey))||entries.find(entry=>entry.day===day&&(occasional?entry.occasional:entry.cat===category&&!entry.occasional)&&entry.linkedTo==null),affected=target?cycleAffectedEntries(entries,[target],plan):[],keys=new Set(affected.map(entry=>rotationOccurrenceKey({...entry,planId:plan.id}))),slot=temporarySlotKey(day,category),item=weekSchedule(plan).slots[slot];
 restoreEmptySlotCalendar(plan,item);
 if(item?.kind==='empty'&&Array.isArray(item.occurrences)){item.occurrences=item.occurrences.filter(key=>!keys.has(key));if(!item.occurrences.length)clearTemporarySlot(plan,day,category)}else clearTemporarySlot(plan,day,category);
 const wholeDay=weekSchedule(plan).slots[temporarySlotKey(day,null)];
 if(category&&wholeDay?.kind==='empty'){
  // A legacy day-wide mask must become exact masks for the other dishes.
  const hidden=entries.filter(entry=>entry.day===day&&!keys.has(rotationOccurrenceKey({...entry,planId:plan.id})));
  for(const entry of hidden){const key=temporarySlotKey(day,entry.cat),old=weekSchedule(plan).slots[key];if(old?.kind==='once')continue;editableWeekSchedule(plan).slots[key]={...JSON.parse(JSON.stringify(wholeDay)),occurrences:[...new Set([...(old?.occurrences||[]),...hidden.filter(item=>item.cat===entry.cat).map(item=>rotationOccurrenceKey({...item,planId:plan.id}))])]}}
  restoreEmptySlotCalendar(plan,wholeDay);clearTemporarySlot(plan,day,null);
 }
}
function confirmPreferredSideReplacement(day,name,planName){return new Promise(resolve=>{
 const d=recipeBulkDialog('Replace your selected side for '+day+'?'),text=document.createElement('p');text.className='muted';text.textContent=name+(mealPlans.length>1?' · '+planName:'');const actions=document.createElement('div');actions.className='meal-unified-actions';let settled=false;
 const finish=value=>{if(settled)return;settled=true;d.close();shieldMealDialog(document.createElement('div'))();resolve(value)};
 const save=document.createElement('button'),cancel=document.createElement('button');setIconButton(save,'save','Replace selected side');setIconButton(cancel,'cancel','Keep selected side');save.onclick=()=>finish(true);cancel.onclick=()=>finish(false);actions.append(save,cancel);d.panel.append(text,actions);
 const observer=new MutationObserver(()=>{if(!d.overlay.isConnected){observer.disconnect();finish(false)}});observer.observe(document.body,{childList:true});cancel.focus({preventScroll:true});
})}
function applyManualWeekdayMeal(day,category,meal,replacing=null,occasional=false,options={}){
 if(!options.startGroup&&(category==='@day'||!getDayCategories(day).length)){if(category==='@day')category=null;occasional=true}
 const groceryBefore=captureGroceryCheckStates(),beforeIds=new Set(getDisplayedWeekdayMeals().map(({meal})=>String(meal.id)));
 saveActiveMealPlan();const beforeState=options.beforeState||JSON.parse(captureState()),plan=mealPlans.find(plan=>plan.id===activePlanId);
 const sameDayMove=replacing&&!options.transactional&&replacing.day===day&&replacing.cat!==category;
 if(options.schedulingOnly||sameDayMove||weekSchedule(plan).slots[temporarySlotKey(day,category)]){beforeState.scheduleChangeUndo={sourceIds:[],checks:Object.fromEntries([...groceryBefore].map(([id,item])=>[id,item.checked])),restoreOrder:!!replacing};beforeState.skippedCookingState=captureSkippedCookingState(plan,{day,cat:category,meal:{id:'schedule-change'}});if(replacing){const other=captureSkippedCookingState(plan,replacing),saved=beforeState.skippedCookingState;saved.keys.push(...other.keys);Object.assign(saved.sessions,other.sessions);Object.assign(saved.scales,other.scales)}}
 const pinSwap=pinnedSwapFor(plan,day,category,meal,occasional,options);/* v647: a pinned day swapped for one week */
 if(occasional&&!options.restoringPin&&!options.automatic)recordOccasionalPinSwap(plan,day,meal);/* S127 (v773) */
 clearMealDestinationEmpty(plan,day,category,occasional,options.destinationKey);
 const prior=getDisplayedWeekdayMealsForPlan(plan),retainedSimpleSideOccurrence=prior.some(entry=>entry.day===day&&(occasional?entry.occasional:entry.cat===category)&&String(entry.meal.id)===String(meal.id)&&entry.linkedTo==null),moving=replacing?cycleAffectedEntries(prior.map(item=>({...item,planId:plan.id})),[{...replacing,planId:plan.id}],plan):[];
 const rotateSource=replacing&&!sameDayMove&&rotationGroupScheduled(plan,replacing.day,replacing.cat);
 if(rotateSource&&beforeState.scheduleChangeUndo){const occurrences=new Set(moving.map(item=>groceryOccurrenceIdentity(plan,item)));beforeState.scheduleChangeUndo.sourceIds=[...groceryBefore].filter(([,item])=>occurrences.has(item.source.occurrence)).map(([id])=>id)}
 if(!rotateSource&&!options.quiet)snapshot(JSON.stringify(beforeState));preserveOtherMealPlanChoices(day,category);
 if(options.startGroup){
  if(!groupUsesRotation(category))throw Error('Turn on Use for weekly meals before assigning this group.');
  weekdayCategories[day]=[category];
  if(String(plan.occasionalMeals?.[day])===String(meal.id))delete plan.occasionalMeals[day];
 }
 if(occasional){
  const slot=prior.find(item=>item.day===day&&item.occasional&&!item.linkedTo&&rotationGroupScheduled(plan,day,item.cat));
  plan.occasionalMeals={...(plan.occasionalMeals||{}),[day]:String(meal.id)};
  if(slot&&!options.independentOccasional){const key=weekdaySlotKey(day,slot.cat);setWeekdayOverride(day,slot.cat,meal.id);plan.cycleRetainedSlots[key]=String(meal.id);plan.cycleSlotChoices[key]={mealId:String(meal.id),parentId:'',retain:true,substitution:true,occasional:true,...(options.schedulingOnly?{preserveSideQueue:true}:{}),blockedParents:[]}}
 }else{
  const key=weekdaySlotKey(day,category),oldChoice=plan.cycleSlotChoices?.[key],displaced=prior.find(item=>item.day===day&&item.cat===category);
  const deferredMealIds=[...new Set([...(oldChoice?.deferredMealIds||[]),...(displaced&&!manualWeekdayMealChoice(plan,day,category,displaced.meal.id)?[String(displaced.meal.id)]:[])])];setWeekdayOverride(day,category,meal.id);
  plan.cycleRetainedSlots={...(plan.cycleRetainedSlots||{}),[key]:String(meal.id)};
  plan.cycleSlotChoices={...(plan.cycleSlotChoices||{}),[key]:options.automatic?{...(oldChoice||{}),mealId:String(meal.id),parentId:'',empty:false,retain:false,substitution:false,blockedParents:[]}:{mealId:String(meal.id),parentId:'',retain:true,substitution:true,deferredMealIds,...(options.schedulingOnly?{preserveSideQueue:true}:{}),blockedParents:[]}};if(isBuiltinSides(category))plan.cycleSlotChoices[key].sideSelection=options.automatic?'automatic':'manual';
 }
 if(sameDayMove)editableWeekSchedule(plan).slots[temporarySlotKey(replacing.day,replacing.cat)]={kind:'empty'};
 if(replacing?.occasional)delete plan.occasionalMeals[replacing.day];
 recordPinnedSwap(plan,day,category,meal,pinSwap);
 if(options.occurrenceDate&&plan.rotationCalendar?.version===2){const entry={planId:plan.id,day,cat:category,meal},key=rotationOccurrenceKey(entry),calendar=plan.rotationCalendar;calendar.occurrences[key]=options.occurrenceDate;calendar.assignedOn[key]=options.occurrenceDate;calendar.assignedAt[key]=new Date().toISOString();calendar.slots[rotationCalendarSlot(entry)]=options.occurrenceDate}
 saveWeekdayMealOverrides();
 if(!retainedSimpleSideOccurrence){const entry=getDisplayedWeekdayMealsForPlan(plan).find(entry=>entry.day===day&&(occasional?entry.occasional:entry.cat===category)&&String(entry.meal.id)===String(meal.id)&&entry.linkedTo==null);if(entry)initializeSimpleSideOccurrence(plan,entry)}
 // Materialize retained checks and explicitly uncheck all newly added quantities.
 reconcileRotatedGroceryChecks(groceryBefore,[]);
 if(replacing){
  const from=new Set(moving.map(item=>groceryOccurrenceIdentity(plan,item))),transfers=new Map();
  for(const {source,checked} of groceryBefore.values())if(from.has(source.occurrence)){const token=JSON.parse(source.id);transfers.set(JSON.stringify([String(source.mealId),token[1],token[2]]),checked)}
  const target=getDisplayedWeekdayMealsForPlan(plan).find(item=>item.day===day&&(occasional?item.occasional:item.cat===category)&&String(item.meal.id)===String(meal.id));
  const destination=new Set(target?cycleAffectedEntries(getDisplayedWeekdayMealsForPlan(plan).map(item=>({...item,planId:plan.id})),[{...target,planId:plan.id}],plan).map(item=>groceryOccurrenceIdentity(plan,item)):[]);
  for(const source of getGroceryContributions(true))if(destination.has(source.occurrence)&&!groceryBefore.has(source.id)){const token=JSON.parse(source.id),checked=transfers.get(JSON.stringify([String(source.mealId),token[1],token[2]]));if(typeof checked==='boolean')groceryOccurrenceChecks.checks[source.id]=checked}
  saveGroceryOccurrenceChecks();
  if(rotateSource)moveDisplayedMealsToBottom(new Set([weekdaySlotKey(replacing.day,replacing.cat)]),false,false,null,beforeState,false,!!options.transactional);
  else{resetGroceriesForNewTopMeals(beforeIds);persist();if(!options.quiet)renderList()}
 }else{resetGroceriesForNewTopMeals(beforeIds);persist();if(!options.quiet)renderList()}
 if(!options.quiet)finishScheduleChangeUndo(beforeState);return beforeState;
}

function openWeekdayMealChooser(day,category,currentMeal,occasional=false,options={}){
 const assigned=options.futurePlan?.weekdayCategories?.[day]||getDayCategories(day),order=[...assigned,...masterOrderedGroups(masterDisplayOrder()).filter(cat=>!assigned.includes(cat))];
 // A persisted skipped one-time meal keeps its source group but is not an assigned rotation slot.
 occasional=occasional||!assigned.length||!!(options.slotContext&&!assigned.includes(category)&&underlyingSlotMeal(mealPlans.find(plan=>plan.id===activePlanId),day,category)?.occasional);
 const expanded=new Set(assigned);let pendingMeal=currentMeal,highlights,busy=false;const pickerPlanId=activePlanId,pickerWeek=rotationWeekOffset;
 const pickerEntries=()=>pickerWeek?previewMealPlanAdvance(null,null,pickerPlanId).entries:recipePlanEntries(pickerPlanId);
 const pickerPlan=()=>pickerWeek?previewMealPlanAdvance(null,null,pickerPlanId).plan:mealPlans.find(p=>p.id===pickerPlanId);
 const signature=()=>JSON.stringify(pickerEntries().filter(entry=>entry.day===day&&(occasional?entry.occasional:entry.cat===category)).map(entry=>simpleSideOccurrenceKey(pickerPlan(),entry)).sort()),initialSignature=signature();
 const overlay=document.createElement('div');overlay.style.cssText='position:fixed;inset:0;background:#0008;z-index:10001;display:flex;align-items:center;justify-content:center;padding:16px';
 const box=document.createElement('div');box.className='weekday-meal-picker';box.setAttribute('role','dialog');box.setAttribute('aria-modal','true');box.setAttribute('aria-label','Choose '+day+"'s meal");box.style.cssText='background:white;color:#222;border-radius:14px;padding:18px;max-width:520px;width:100%;max-height:88vh;overflow:hidden;display:flex;flex-direction:column;gap:10px;box-shadow:0 8px 30px #0004';
 const header=document.createElement('div');header.style.cssText='display:flex;align-items:center;gap:8px;flex-shrink:0';
 const title=document.createElement('h3');title.textContent='Choose '+day+"'s "+(assigned.length>1?category+' ':'')+'meal';title.style.cssText='margin:0;min-width:0;flex:1;overflow-wrap:anywhere';
 const searchButton=document.createElement('button');searchButton.type='button';searchButton.setAttribute('aria-label','Search recipes');searchButton.title='Search recipes';searchButton.setAttribute('aria-expanded','false');searchButton.style.cssText='border:0;background:transparent;display:grid;place-items:center;flex:0 0 44px;width:44px;height:44px;color:#444';header.append(title);/* O5 (v777): no magnifier; the search box is always there */
 const search=document.createElement('input');search.type='search';search.placeholder=pickerWeek?'Search recipes':'Search recipes or type a meal';search.setAttribute('aria-label',search.placeholder);search.className='serving-add-search weekday-chooser-search';search.enterKeyHint='done';search.style.flexShrink='0';search.style.marginBottom='0';
 let mode='choose',pendingAdd=null,swapPick=null;const nextOptions=[];/* O5 (v777): the day's next meals (marked in the list) and the typed 'Add' rows */
 const list=document.createElement('div');list.className='weekday-meal-picker-list';list.style.cssText='overflow-y:auto;min-height:0;flex:1;overscroll-behavior:contain';
 function recipeButton(meal,showGroup=false){
  const flagged=meal.needsTweaking===true,button=document.createElement(flagged?'div':'button');if(!flagged)button.type='button';else{button.setAttribute('role','group');button.setAttribute('aria-label',meal.name||'Recipe')}button.className='weekday-meal-choice';button.dataset.mealId=String(meal.id);const selected=String(meal.id)===String(pendingMeal?.id);if(!flagged)button.setAttribute('aria-pressed',String(selected));
  button.style.cssText='display:block;width:100%;min-height:45px;text-align:left;padding:5px 8px;margin:0;border:0;border-radius:8px;background:'+(highlights.featuredColorById.get(String(meal.id))||'white')+';color:#222;font-size:16px;overflow-wrap:anywhere';
  if(highlights.featuredColorById.has(String(meal.id)))button.style.paddingLeft='13px';
  const name=document.createElement('span'),fullName=meal.name||'Untitled meal';name.textContent=fullName;
  if(flagged){const space=fullName.lastIndexOf(' '),ending=document.createElement('span');ending.className='recipe-tweaking-name-ending';const select=document.createElement('button');select.type='button';select.className='weekday-meal-choice-name';select.textContent=space>0?fullName.slice(space+1):fullName;select.setAttribute('aria-label',fullName);select.setAttribute('aria-pressed',String(selected));name.textContent=space>0?fullName.slice(0,space)+' ':'';ending.append(select);appendNeedsTweakingIndicator(ending,meal,renderChoices);button.append(name,ending)}else button.append(name);
  
  if(showGroup){const group=document.createElement('small');group.textContent=meal.cat;group.style.cssText='display:block;color:#666;font-size:12px;margin-top:3px';button.append(group)}
  const cooked=lastCookedLabel(meal);if(cooked){const info=document.createElement('span');info.className='weekday-choice-cooked';info.textContent=cooked;info.style.cssText='display:block;font-size:12px;color:#69717a;margin-top:3px';button.append(info)}
  appendScheduledRecipeWeekdays(button,meal,highlights.scheduledDaysByMeal,day);markNextMeal(button,meal);
  button.onclick=()=>{pendingMeal=meal;pendingAdd=null;renderChoices()};return button;
 }
 function addRow(kind,text){/* reuses the Add a side picker's 'Add' row */
  const button=document.createElement('button');button.type='button';button.className='weekday-meal-choice serving-add-simple weekday-add-row';button.dataset.add=kind;button.setAttribute('aria-pressed',String(pendingAdd===kind));
  button.style.cssText='display:flex;align-items:center;gap:10px;width:100%;min-height:48px;text-align:left;padding:6px 8px;margin:0;border:0;border-radius:8px;background:'+(pendingAdd===kind?'#ecf7f2':'white')+';color:#222;font-size:16px;overflow-wrap:anywhere';
  const plus=document.createElementNS('http://www.w3.org/2000/svg','svg');plus.setAttribute('viewBox','0 0 24 24');plus.setAttribute('aria-hidden','true');plus.innerHTML=appIconSvg.add;
  const label=document.createElement('span'),title=document.createElement('span'),note=document.createElement('small');title.textContent='Add “'+text+'”';note.textContent=kind==='once'?'as a one-time meal':'as a new recipe';note.style.cssText='color:#69717a;font-size:12px';label.style.minWidth='0';label.append(title,note);button.append(plus,label);
  button.onclick=()=>{pendingAdd=kind;pendingMeal=null;renderChoices()};return button;
 }
 /* O5 (v777, her 09:55-09:57): no Next scheduled meal button; the next meal of each of the day's groups is outlined in the list with a small note,
    and the dialog opens scrolled to the one Use next recipe would give. Choosing it works like Use next recipe (skip, rotation kept). */
 const nextOptionFor=meal=>nextOptions.find(option=>String(option.meal.id)===String(meal?.id));
 function markNextMeal(button,meal){const option=nextOptionFor(meal);if(!option)return;button.classList.add('weekday-next-marked');if(option===nextOptions[0])button.dataset.nextPrimary='true';const note=document.createElement('span');note.className='weekday-next-note';note.textContent=nextOptions.length>1?'Next '+option.cat+' meal':'Next scheduled meal';button.append(note)}
 function renderSwapChoices(){
  list.replaceChildren();const rows=document.createElement('div');rows.className='week-swap-dialog weekday-swap-inline';
  for(const t of swapTargets){const b=document.createElement('button');b.type='button';b.className='smallbtn meal-full-action';decorateWeekSwapRow(b,t);const on=swapPick===t;b.classList.toggle('week-swap-picked',on);if(!t.disabled)b.setAttribute('aria-pressed',String(on));b.onclick=()=>{swapPick=t;save.disabled=false;save.style.opacity='';const top=list.scrollTop;renderSwapChoices();list.scrollTop=top};rows.append(b)}
  list.append(rows);
 }
 function renderChoices(){
  if(mode==='swap'){renderSwapChoices();return}
  const scroll=list.scrollTop;highlights=scheduledRecipeHighlights(pendingMeal&&String(pendingMeal.id)!==String(currentMeal?.id)?{day,category,meal:pendingMeal,occasional}:null);list.replaceChildren();
  if(normalizeSearchText(search.value)){
   const found=new Map();for(const cat of order)for(const meal of masterRecipeOrder(cat).filter(meal=>mealMatchesSearch(meal,search.value))){const key=mealLinkedCopies(meal).map(copy=>String(copy.id)).sort().join('|')||String(meal.id);if(!found.has(key))found.set(key,[]);found.get(key).push(meal)}
   const matches=[...found.values()].map(copies=>copies.find(meal=>meal.cat===category)||copies[0]);
   const typed=search.value.trim(),typedKey=typed.toLocaleLowerCase(),canAdd=!pickerWeek&&!matches.some(meal=>String(meal.name||'').trim().toLocaleLowerCase()===typedKey);
   if(canAdd)list.append(addRow('once',typed),addRow('recipe',typed));else if(pendingAdd)pendingAdd=null;
   for(const meal of matches)list.append(recipeButton(meal,true));
   if(!matches.length&&!canAdd){const empty=document.createElement('p');empty.textContent='No matching meals.';empty.style.color='#666';list.append(empty)}
  }else for(const cat of order){
   const entries=pickerBrowseRecipes(cat,[currentMeal,pendingMeal,...nextOptions.map(option=>option.meal)]),open=expanded.has(cat);if(!entries.length&&!assigned.includes(cat))continue;
   const card=document.createElement('div');card.className='master-category-card';card.dataset.group=cat;card.style.marginBottom='6px';
   const toggle=document.createElement('button');toggle.type='button';toggle.className='master-category-title';toggle.setAttribute('aria-expanded',String(open));toggle.setAttribute('aria-label',cat+' ('+entries.length+' recipes)');toggle.style.cssText='width:100%;min-height:44px;padding:10px;gap:8px';
   const arrow=document.createElementNS('http://www.w3.org/2000/svg','svg');arrow.setAttribute('viewBox','0 0 24 24');arrow.setAttribute('aria-hidden','true');arrow.innerHTML='<path d="'+(open?'m6 15 6-6 6 6':'m6 9 6 6 6-6')+'"/>';
   const name=document.createElement('strong');name.textContent=cat;name.style.flex='1';const count=document.createElement('span');count.className='master-category-count';count.textContent=entries.length+' '+(entries.length===1?'recipe':'recipes');toggle.append(arrow,name,count);
   toggle.onclick=()=>{if(expanded.has(cat))expanded.delete(cat);else expanded.add(cat);renderChoices()};card.append(toggle);
   if(open){const body=document.createElement('div');body.className='master-category-meals';for(const meal of entries)body.append(recipeButton(meal));if(!entries.length){const empty=document.createElement('p');empty.textContent='No recipes in this group.';empty.className='muted';body.append(empty)}card.append(body)}list.append(card);
  }
  list.scrollTop=scroll;
 }
 search.oninput=()=>{list.scrollTop=0;if(!search.value.trim()&&pendingAdd){pendingAdd=null;pendingMeal=currentMeal}renderChoices()};search.onkeydown=event=>{if(event.key==='Enter'){event.preventDefault();search.blur()}};
 const scheduleObserver=new MutationObserver(()=>{if(overlay.isConnected)renderChoices()});
 const scheduleList=document.getElementById('list');if(scheduleList)scheduleObserver.observe(scheduleList,{childList:true});
 const actions=document.createElement('div');actions.className='meal-unified-actions';actions.style.flexShrink='0';
 function close(){scheduleObserver.disconnect();window.visualViewport?.removeEventListener('resize',fit);window.visualViewport?.removeEventListener('scroll',fit);overlay.remove();restorePlanCardScroll();shieldMealDialog(document.createElement('div'))()}
 let heldHeight=0;/* O5 (v777): the dialog keeps its first height when switching tabs or searching (no jumping), but never grows past the space above the keyboard */
 function fit(){const view=window.visualViewport;if(!view)return;overlay.style.top=view.offsetTop+'px';overlay.style.bottom='auto';overlay.style.height=view.height+'px';const most=Math.min(innerHeight*.88,Math.max(120,view.height-32));box.style.maxHeight=most+'px';if(heldHeight)box.style.minHeight=Math.min(heldHeight,most)+'px'}
 const save=document.createElement('button');save.type='button';setIconButton(save,'save','Save');save.onclick=async()=>{
  if(busy||!overlay.isConnected)return;
  if(activePlanId!==pickerPlanId||rotationWeekOffset!==pickerWeek){close();return}
  if(mode==='swap'){if(!swapPick||signature()!==initialSignature)return;close();applyWeekSwap(pickerPlanId,day,swapCat,currentMeal,pickerWeek,swapPick);return}
  {const option=nextOptionFor(pendingMeal);if(option&&!pendingAdd&&String(pendingMeal.id)!==String(currentMeal?.id)){await option.run();return}}
  if(pendingAdd){const name=search.value.trim();if(!name)return;
   if(pendingAdd==='recipe'){const target={planId:activePlanId,day,category,occasional};overlay.style.display='none';const opened=openCreateScheduledRecipe(target,{complete:close,cancel:()=>{overlay.style.display='flex'}});if(!opened){overlay.style.display='flex';return}const field=$('name');if(field){field.value=name;field.dispatchEvent(new Event('input',{bubbles:true}))}return}
   let saved=false;try{withSchedulingPlan(pickerPlanId,()=>{saved=saveOneTimeMeal(day,category,name)})}catch(error){await showAppMessage('Meal could not be changed: '+error.message);return}if(saved){expandedPlanCards.delete(options.cardIdentity);close();renderList()}return}
  if(!pendingMeal||String(pendingMeal.id)===String(currentMeal?.id)){close();return}
  if(groceryCheckStorageInvalid){showAppMessage('Saved grocery check states could not be read. Export a backup before repairing this browser data.');return}
  busy=true;save.disabled=true;const planId=pickerPlanId,selectedMeal=pendingMeal;
  try{
   const plan=options.futurePlan||mealPlans.find(plan=>plan.id===planId),duplicates=(pickerWeek?previewMealPlanAdvance().entries:getDisplayedWeekdayMeals()).filter(item=>!(item.day===day&&item.cat===category)&&(String(item.meal.id)===String(selectedMeal.id)||sharedRecipeIdentity(item.meal)===sharedRecipeIdentity(selectedMeal))&&(rotationSelectable(item,plan)||item.occasional&&!item.linkedTo));/* v595: a shared copy in another group counts as the same meal */
   const duplicateKeys=duplicates.map(entry=>simpleSideOccurrenceKey(plan,entry));
   const swapWith=duplicates.length&&currentMeal?swapTargets.find(t=>!t.disabled&&t.entry&&t.day===duplicates[0].day&&sharedRecipeIdentity(t.entry.meal)===sharedRecipeIdentity(selectedMeal)):null;
   const decision=duplicates.length?await confirmDuplicateMealChoice(selectedMeal,duplicates,{day,category,swapLabel:swapWith?'Swap: '+swapWith.day+' gets '+(currentMeal.name||'this meal'):''}):{replace:null};
   if(!overlay.isConnected)return;if(activePlanId!==planId||rotationWeekOffset!==pickerWeek){close();return}
   if(signature()!==initialSignature||duplicates.some((entry,index)=>!pickerEntries().some(current=>simpleSideOccurrenceKey(pickerPlan(),current)===duplicateKeys[index]))){await showAppMessage('The scheduled meals changed. Reopen the meal picker.');close();return}
   if(options.slotContext){const context=options.slotContext;if(context.planId!==planId||emptyWeekSlotContext(plan,day,context.cat).date!==context.date||weekSchedule(plan).slots[temporarySlotKey(day,context.cat)]?.kind!=='empty'){close();return}}
   if(!decision){pendingMeal=currentMeal;renderChoices();return}
   if(decision.swap){close();applyWeekSwap(pickerPlanId,day,swapCat,currentMeal,pickerWeek,swapWith);return}
   let replaceFuture=[];if(!pickerWeek){const protectedFuture=futureDuplicateInfo(plan,selectedMeal).filter(x=>x.provenance!=='automatic');for(const info of protectedFuture){const answer=await confirmDuplicateMealChoice(selectedMeal,[{...info.entry,weekLabel:'next week'}],{day,category});if(!answer)return;if(answer.replace)replaceFuture.push(pendingChoiceKey(info.entry.day,info.entry.cat))}}
   if(!pickerWeek&&duplicates.length&&!decision.replace){/* v595: 'Keep' holds the other day's meal in place, even when it is a shared copy of the chosen recipe */stabilizeAutomaticWeekSlots();for(const item of duplicates){if(item.linkedTo!=null||!item.cat||item.cat==='@day')continue;const key=weekdaySlotKey(item.day,item.cat),old=plan.cycleSlotChoices?.[key];if(old&&String(old.mealId)===String(item.meal.id))plan.cycleSlotChoices={...plan.cycleSlotChoices,[key]:{...old,keepTwin:true}}}}
   applyRecipeBulk([String(selectedMeal.id)],{},{mealSelection:{planId,week:pickerWeek,day,category,replaceFuture,mealId:String(selectedMeal.id),occasional,sourceKey:decision.replace?simpleSideOccurrenceKey(plan,decision.replace):null,destinationKey:options.occurrenceKey||recipePlanEntries(planId).filter(entry=>entry.day===day&&(occasional?entry.occasional:entry.cat===category)&&String(entry.meal.id)===String(currentMeal?.id)).map(entry=>simpleSideOccurrenceKey(plan,entry))[0]||null},render:false});expandedPlanCards.delete(options.cardIdentity);close();renderList();
  }catch(error){await showAppMessage('Meal could not be changed: '+error.message)}finally{busy=false;save.disabled=false}
 };
 const quick=document.createElement('div');quick.className='weekday-meal-quick-actions';
 const create=document.createElement('button');create.type='button';setIconButton(create,'add','Create New Meal');create.style.cssText+=';flex:0 0 44px;width:44px;height:44px';create.onclick=()=>{const target={planId:activePlanId,day,category,occasional};overlay.style.display='none';const opened=openCreateScheduledRecipe(target,{complete:close,cancel:()=>{overlay.style.display='flex';create.focus({preventScroll:true})}});if(!opened)overlay.style.display='flex'};/* O5 (v777): the + is replaced by the typed 'Add … as a new recipe' row */
 const alternate=document.createElement('button');alternate.type='button';alternate.className='smallbtn';alternate.textContent='Use next recipe';const nextAvailable=()=>currentMeal&&!currentMeal.deletedRecipe?!occasional&&rotationGroupScheduled(mealPlans.find(plan=>plan.id===pickerPlanId),day,category):!!emptySlotAutomaticCandidate(day,category);alternate.disabled=!nextAvailable();alternate.onclick=async()=>{
  if(busy||!overlay.isConnected||activePlanId!==pickerPlanId||rotationWeekOffset!==pickerWeek||signature()!==initialSignature)return;busy=true;alternate.disabled=true;
  try{if(currentMeal&&!currentMeal.deletedRecipe){if(await skipScheduledMeal(day,category,currentMeal)){expandedPlanCards.delete(options.cardIdentity);close();renderList({readOnly:true})}}else{const candidate=emptySlotAutomaticCandidate(day,category);if(!candidate)throw Error('No alternative eligible recipe is available.');applyRecipeBulk([String(candidate.id)],{},{render:false,mealSelection:{planId:pickerPlanId,week:pickerWeek,day,category,mealId:String(candidate.id),occasional,automatic:true}});close();renderList()}}
  catch(error){await showAppMessage(error.message)}finally{busy=false;alternate.disabled=!nextAvailable()}
 };if(!pickerWeek)quick.append(alternate);
 // "Use next recipe" lives here, in Choose a different meal, instead of on the expanded card.
 const nextRow=document.createElement('div');nextRow.className='weekday-next-recipe-row';const groupChoices=currentMeal&&!occasional?dayGroupChoices(pickerPlan(),day,category):[];
 if(groupChoices.length){if(!pickerWeek)alternate.textContent='Use next '+category+' meal';for(const cat of groupChoices.slice(1)){const b=document.createElement('button');b.type='button';b.className='smallbtn weekday-next-group';b.textContent='Use next '+cat+' meal';b.onclick=async()=>{if(busy||!overlay.isConnected||activePlanId!==pickerPlanId||rotationWeekOffset!==pickerWeek||signature()!==initialSignature)return;busy=true;b.disabled=true;try{if(pickerWeek)forceDayGroupNextWeek(day,cat);else switchDayGroupThisWeek(day,cat);expandedPlanCards.delete(options.cardIdentity);close();renderList({readOnly:!pickerWeek})}catch(error){await showAppMessage(error.message)}finally{busy=false;b.disabled=false}};const preview=dayGroupSwitchPreview(pickerPlanId,pickerWeek,day,cat);if(preview)nextOptions.push({cat,meal:preview,run:b.onclick})}}
 // v441: an empty day with a group gets 'Use next recipe' at the top too (it used to sit in an unused row).
 if(!pickerWeek&&!alternate.disabled){const preview=currentMeal&&!currentMeal.deletedRecipe?chooserDryRun(()=>skipScheduledMealChoice(day,category,currentMeal).next):emptySlotAutomaticCandidate(day,category);if(preview)nextOptions.unshift({cat:category,meal:preview,run:alternate.onclick})}
 /* v647: a pinned day swapped this week offers its pinned meal back */
 if(!pickerWeek&&(occasional||!category||category==='@day'||!getDayCategories(day).length)){const pinnedMeal=occasionalPinnedMeal(pickerPlan(),day);if(pinnedMeal&&String(pinnedMeal.id)!==String(currentMeal?.id)){const back=document.createElement('button');back.type='button';back.className='smallbtn weekday-back-to-pinned';back.innerHTML=pinSvgMarkup(true,16);back.append(document.createTextNode(' Back to pinned: '+pinnedMeal.name));back.onclick=()=>{if(busy||!overlay.isConnected||activePlanId!==pickerPlanId||rotationWeekOffset!==pickerWeek)return;busy=true;try{applyManualWeekdayMeal(day,'@day',pinnedMeal,null,true,{restoringPin:true});const plan=mealPlans.find(p=>p.id===pickerPlanId);if(plan?.occasionalSwapsV1){const next={...plan.occasionalSwapsV1};delete next[day];if(Object.keys(next).length)plan.occasionalSwapsV1=next;else delete plan.occasionalSwapsV1;saveActiveMealPlan();persist()}expandedPlanCards.delete(options.cardIdentity);close();renderList()}catch(error){showAppMessage(error.message)}finally{busy=false}};nextRow.prepend(back)}}/* S127 (v773) */
 if(!pickerWeek&&!occasional&&category&&category!=='@day'){const swapRec=pinnedSwapRecord(pickerPlan(),day,category),pinnedMeal=pinnedSwapMeal(swapRec);if(swapRec&&pinnedMeal&&String(pinnedMeal.id)!==String(currentMeal?.id)&&String(pinnedMeal.name||'').trim().toLocaleLowerCase()!==String(currentMeal?.name||'').trim().toLocaleLowerCase()){const back=document.createElement('button');back.type='button';back.className='smallbtn weekday-back-to-pinned';back.innerHTML=pinSvgMarkup(true,16);back.append(document.createTextNode(' Back to pinned: '+pinnedMeal.name));back.onclick=()=>{if(busy||!overlay.isConnected||activePlanId!==pickerPlanId||rotationWeekOffset!==pickerWeek)return;busy=true;try{if(swapRec.meal)changeTemporaryWeek(plan=>applyPinnedSwapBack(plan,day,category,swapRec));else{applyManualWeekdayMeal(day,category,pinnedMeal,null,false,{restoringPin:true});const plan=mealPlans.find(p=>p.id===pickerPlanId);if(plan?.pinnedSwapsV1){const next={...plan.pinnedSwapsV1};delete next[weekdaySlotKey(day,category)];if(Object.keys(next).length)plan.pinnedSwapsV1=next;else delete plan.pinnedSwapsV1;saveActiveMealPlan();persist()}}expandedPlanCards.delete(options.cardIdentity);close();renderList()}catch(error){showAppMessage(error.message)}finally{busy=false}};nextRow.prepend(back)}}
 // v442: Next week, empty day with a group: 'Use next recipe' fills it with the group's next recipe.
 if(pickerWeek&&!currentMeal&&category&&category!=='@day'&&!occasional){const plan=mealPlans.find(p=>p.id===pickerPlanId),preview=previewMealPlanAdvance(null,null,pickerPlanId),taken=new Set((preview?.entries||[]).map(e=>String(e.meal?.id)));
  const candidate=plan?automaticRecipeCandidates(category,plan.weekdayRecipeFilters?.[weekdaySlotKey(day,category)]||[],meals,plan).find(m=>!taken.has(String(m.id))):null;
  if(candidate){const nextEmpty=document.createElement('button');nextEmpty.type='button';nextEmpty.className='smallbtn';nextEmpty.textContent='Use next recipe';nextEmpty.onclick=()=>{if(busy||!overlay.isConnected||activePlanId!==pickerPlanId||rotationWeekOffset!==pickerWeek)return;busy=true;try{applyRecipeBulk([String(candidate.id)],{},{mealSelection:{planId:pickerPlanId,week:1,day,category,mealId:String(candidate.id),automatic:true}});expandedPlanCards.delete(options.cardIdentity);close()}catch(error){showAppMessage(error.message)}finally{busy=false}};nextOptions.unshift({cat:category,meal:candidate,run:nextEmpty.onclick})}}
 if(pickerWeek&&currentMeal){const nextRecipe=document.createElement('button');nextRecipe.type='button';nextRecipe.className='smallbtn';nextRecipe.textContent=groupChoices.length?'Use next '+category+' meal':'Use next recipe';nextRecipe.onclick=()=>{if(busy||!overlay.isConnected||activePlanId!==pickerPlanId||rotationWeekOffset!==pickerWeek||signature()!==initialSignature)return;try{const source=previewMealPlanAdvance(null,null,pickerPlanId),entry=source.entries.find(e=>e.day===day&&e.cat===category&&!e.linkedTo&&String(e.meal?.id)===String(currentMeal.id)),next=futureReplacement(source,entry,currentMeal.id);applyRecipeBulk([String(next.id)],{},{mealSelection:{planId:pickerPlanId,week:1,day,category,mealId:String(next.id),automatic:true}});expandedPlanCards.delete(options.cardIdentity);close()}catch(error){showAppMessage(error.message)}};try{const source=previewMealPlanAdvance(null,null,pickerPlanId),entry=source.entries.find(e=>e.day===day&&e.cat===category&&!e.linkedTo&&String(e.meal?.id)===String(currentMeal.id)),next=entry&&futureReplacement(source,entry,currentMeal.id);if(next)nextOptions.unshift({cat:category,meal:next,run:nextRecipe.onclick})}catch(_){}}
 /* O3 (v766): Swap with another day; on the Use next row when the day has one group, on its own line below them otherwise */
 let swapRow=null;const swapCat=occasional||!category?'@day':category,swapTargets=weekSwapTargets(pickerPlanId,day,swapCat,currentMeal?currentMeal.id:null,pickerWeek);/* O5 (v777, her 09:52): Swap day is a tab; its days show in the dialog */
 for(const option of nextOptions)expanded.add(option.cat);/* v772 (her request 08:34): Swap day comes first so it stays put when Use next recipe is missing */
 const cancel=document.createElement('button');cancel.type='button';setIconButton(cancel,'cancel','Cancel');cancel.onclick=close;actions.append(save);actions.append(cancel);const empty=document.createElement('button');empty.type='button';empty.className='smallbtn';empty.textContent='Leave '+day+(showMealPlanTabs?'’s '+(mealPlans.find(plan=>plan.id===pickerPlanId)?.name||'meal').toLocaleLowerCase():'')+' empty';empty.onclick=()=>{if(busy||activePlanId!==pickerPlanId||rotationWeekOffset!==pickerWeek||signature()!==initialSignature)return;busy=true;empty.disabled=true;try{const plan=mealPlans.find(plan=>plan.id===pickerPlanId),entry=recipePlanEntries(pickerPlanId).find(entry=>(!options.occurrenceKey||simpleSideOccurrenceKey(plan,entry)===options.occurrenceKey)&&entry.day===day&&(occasional?entry.occasional:entry.cat===category)&&String(entry.meal.id)===String(currentMeal?.id));if(entry){skipMealOccurrence(pickerPlanId,entry,simpleSideOccurrenceKey(plan,entry));expandedPlanCards.delete(options.cardIdentity);renderList({readOnly:true})}close()}catch(error){busy=false;empty.disabled=false;showAppMessage(error.message)}};if(!pickerWeek)quick.append(empty);const heading=document.createElement('h4');heading.textContent='Choose a different meal';heading.style.margin='4px 0 0';const pinRow=document.createElement('div');pinRow.className='weekday-next-recipe-row weekday-pin-row';pinRow.append(...nextRow.querySelectorAll(':scope>.weekday-back-to-pinned'));/* v775 (her request 08:45): Swap day and Use next recipe share the first line */
 /* O5 (v777, her 'Go with B' and 09:52): tabs 'Choose a meal' | 'Swap day' (only when another day can swap); Back to pinned stays on Choose a meal */
 const chooseParts=[...(nextRow.childElementCount?[nextRow]:[]),...(swapRow?[swapRow]:[]),...(pinRow.childElementCount?[pinRow]:[]),search],tabs=document.createElement('div');tabs.className='serving-add-modes weekday-chooser-modes';tabs.setAttribute('role','tablist');tabs.style.cssText='margin:0;flex-shrink:0';
 const drawTabs=()=>{tabs.replaceChildren();for(const [value,label]of [['choose','Choose a meal'],['swap','Swap days']]){const tab=document.createElement('button');tab.type='button';tab.setAttribute('role','tab');tab.setAttribute('aria-selected',String(mode===value));tab.textContent=label;tab.onclick=()=>{if(mode===value)return;mode=value;showTop();drawTabs();for(const part of chooseParts)part.style.display=value==='swap'?'none':'';const idle=value==='swap'&&!swapPick;save.disabled=idle;save.style.opacity=idle?'.35':'';list.scrollTop=0;renderChoices();if(value==='choose')scrollToNext()};tabs.append(tab)}};drawTabs();
 const scrollToNext=()=>{const row=list.querySelector('[data-next-primary=true]');if(row)list.scrollTop=Math.max(0,row.getBoundingClientRect().top-list.getBoundingClientRect().top+list.scrollTop-Math.max(8,(list.clientHeight-row.offsetHeight)/2))};
 /* v782 (her 11:01 'jumpy', 11:55 go): tabs + search sit over the list (list padded below them) and slide up/down by exactly the scroll distance, via transform only */
  const topBox=document.createElement('div');topBox.className='weekday-chooser-top';topBox.style.cssText='position:absolute;top:0;left:0;right:0;z-index:3;display:flex;flex-direction:column;gap:10px;background:#fff;padding-bottom:10px';topBox.append(...(swapTargets.length?[tabs]:[]),...chooseParts);
  const pane=document.createElement('div');pane.style.cssText='position:relative;flex:1;min-height:0;display:flex;flex-direction:column;clip-path:inset(0 -10px)';pane.append(list,topBox);
  let topOffset=0,lastY=0;
  function place(){list.style.paddingTop=topBox.offsetHeight+'px'}
  function showTop(){topOffset=0;topBox.style.transform=''}
  list.addEventListener('scroll',()=>{const y=list.scrollTop,dy=y-lastY;lastY=y;if(mode!=='choose'||topBox.contains(document.activeElement)){showTop();return}topOffset=Math.min(Math.max(0,Math.min(topBox.offsetHeight,topOffset+dy)),Math.max(0,y));topBox.style.transform=topOffset?'translateY(-'+topOffset+'px)':''},{passive:true});
  topBox.addEventListener('focusin',showTop);if(window.ResizeObserver)new ResizeObserver(place).observe(topBox);
  box.append(header,pane,actions);overlay.append(box);
 overlay.addEventListener('click',event=>{if(event.target===overlay)close()});overlay.addEventListener('keydown',event=>{if(event.key==='Escape'){event.preventDefault();close()}});document.body.append(overlay);window.visualViewport?.addEventListener('resize',fit);window.visualViewport?.addEventListener('scroll',fit);fit();place();renderChoices();heldHeight=box.getBoundingClientRect().height;fit();scrollToNext();lastY=list.scrollTop;trackGroupPopup(overlay,close,true);
}

// The expanded Top Recipes list edits the same saved ingredient records as the
// grocery chooser. Keep its selection and grocery check status when renaming.
async function editTopRecipeIngredient(meal,originalLine){
  const response=await editGroceryIngredientDialog(originalLine);
  if(!response||response.action==='cancel')return;
  if(!Array.isArray(meal.ingredients))return;
  const index=meal.ingredients.findIndex(x=>String(x).trim()===originalLine);
  if(index<0)return;
  let newLine='';
  if(response.action==='delete'){
    if(!await appDialog('Delete ingredient “'+originalLine+'”?',null,'yesno'))return;
  }else if(response.action==='save'){
    newLine=String(response.value||'').trim();
    if(!newLine){await showAppMessage('Enter an ingredient name.');return}
    if(newLine===originalLine)return;
    if(meal.ingredients.some((x,i)=>i!==index&&String(x).trim().toLowerCase()===newLine.toLowerCase())){
      await showAppMessage('That ingredient is already in this list.');return;
    }
  }else return;
  snapshot();preserveGroceryCheckStates(captureGroceryCheckStates());
  const selectionKey=String(meal.id);
  let chosen={};
  try{chosen=JSON.parse(localStorage.getItem('mealRotationSelectedIngredientsV1')||'{}')}catch(e){}
  if(!chosen||typeof chosen!=='object'||Array.isArray(chosen))chosen={};
  const originalChoices=Array.isArray(chosen[selectionKey])?chosen[selectionKey]:meal.groceryDefaultAll===true?[...groceryDefaultLines(meal)]:[];
  if(response.action==='delete'){
    meal.ingredients.splice(index,1);
    chosen[selectionKey]=originalChoices.filter(x=>x!==originalLine);
  }else{
    meal.ingredients[index]=newLine;
    chosen[selectionKey]=originalChoices.map(x=>x===originalLine?newLine:x);
    const oldKey=originalLine.toLowerCase().replace(/\s+/g,' ').trim();
    const newKey=newLine.toLowerCase().replace(/\s+/g,' ').trim();
    if(checkedIngredients.has(oldKey))checkedIngredients.add(newKey);
  }
  try{
    localStorage.setItem('mealRotationSelectedIngredientsV1',JSON.stringify(chosen));
    localStorage.setItem('mealRotationCheckedIngredientsV1',JSON.stringify([...checkedIngredients]));
  }catch(e){}
  if(newLine)renameGrocerySourceChecks(meal,originalLine,newLine);saveGroceryOccurrenceChecks();
  persist();
  renderList();
}
/* v649: lines she adds in a recipe's Edit groceries can be deleted there later (recipe lines only hide); kept per recipe identity */
const GROCERY_ADDED_KEY='mealRotationGroceryAddedV1';
function groceryAddedSet(meal){try{const all=JSON.parse(localStorage.getItem(GROCERY_ADDED_KEY)||'{}');return new Set((all[sharedRecipeIdentity(meal)]||[]).map(x=>String(x).trim().toLowerCase()))}catch(_){return new Set()}}
function noteGroceryAdded(meal,line){try{const all=JSON.parse(localStorage.getItem(GROCERY_ADDED_KEY)||'{}'),k=sharedRecipeIdentity(meal),list=Array.isArray(all[k])?all[k]:[],v=String(line).trim();if(v&&!list.some(x=>String(x).toLowerCase()===v.toLowerCase()))list.push(v);all[k]=list;localStorage.setItem(GROCERY_ADDED_KEY,JSON.stringify(all))}catch(_){}}
function editGroceryIngredientDialog(initial,options={}){return new Promise(resolve=>{
  const shade=document.createElement('div');shade.style.cssText='position:fixed;inset:0;z-index:13050;background:#0008;display:flex;align-items:center;justify-content:center;padding:18px';
  const panel=document.createElement('div');panel.setAttribute('role','dialog');panel.setAttribute('aria-modal','true');panel.setAttribute('aria-label','Edit ingredient');panel.style.cssText='background:#fff;color:#242424;border-radius:16px;padding:22px;width:100%;max-width:480px;box-shadow:0 12px 36px #0003';
  const heading=document.createElement('div');heading.textContent='Edit ingredient';heading.style.cssText='font-size:19px;font-weight:600;margin-bottom:18px';
  const field=document.createElement('input');field.type='text';field.value=initial;field.setAttribute('aria-label','Ingredient');field.style.cssText='width:100%;border:1px solid #ccc;border-radius:9px;padding:12px;margin-bottom:20px;background:#fff;color:#242424;font:inherit';
  const actions=document.createElement('div');actions.style.cssText='display:flex;align-items:center;justify-content:space-evenly;gap:12px';
  let frame=0;
  function fit(){if(!shade.isConnected)return;cancelAnimationFrame(frame);frame=requestAnimationFrame(()=>{if(!shade.isConnected)return;const vv=window.visualViewport;const top=vv?vv.offsetTop:0;const height=vv?vv.height:window.innerHeight;shade.style.top=top+'px';shade.style.bottom='auto';shade.style.height=height+'px';shade.style.overflowY='auto';panel.style.maxHeight=Math.max(160,height-24)+'px';panel.style.overflowY='auto'})}
  function finish(action){window.visualViewport?.removeEventListener('resize',fit);window.visualViewport?.removeEventListener('scroll',fit);document.removeEventListener('keydown',keyHandler);cancelAnimationFrame(frame);shade.remove();resolve({action,value:field.value})}
  const save=document.createElement('button');save.type='button';setIconButton(save,'save','Save ingredient');save.onclick=()=>finish('save');
  const remove=document.createElement('button');remove.type='button';setIconButton(remove,options.hide?'hide':'delete',options.hide?'Hide from this list':'Delete ingredient');remove.onclick=()=>finish('delete');
  const cancel=document.createElement('button');cancel.type='button';setIconButton(cancel,'cancel','Cancel');cancel.onclick=()=>finish('cancel');
  for(const btn of [save,remove,cancel]){btn.style.minWidth='52px';btn.style.minHeight='48px'}
  const keyHandler=e=>{if(e.key==='Escape'){e.preventDefault();finish('cancel')}else if(e.key==='Enter'){e.preventDefault();finish('save')}};
  if(options.lockedDelete){remove.classList.add('grocery-delete-locked');remove.setAttribute('aria-disabled','true');remove.title='Delete this ingredient in your recipe editor';remove.onclick=()=>{if(typeof aiToast==='function')aiToast('Delete this ingredient in your recipe editor.')}}/* v650: recipe lines are deleted in the editor */
  const trash=document.createElement('button');trash.type='button';setIconButton(trash,'delete','Delete ingredient');trash.onclick=()=>finish('remove');trash.style.minWidth='52px';trash.style.minHeight='48px';/* v648: delete next to hide */
  if(options.bare&&!options.withDelete)actions.append(save,cancel);else if(options.bare)actions.append(save,remove,cancel);else if(options.hide&&options.remove)actions.append(save,remove,trash,cancel);else actions.append(save,remove,cancel);if(options.hide){const note=document.createElement('p');note.className='muted';note.style.cssText='font-size:13px;margin:-8px 2px 14px';note.textContent=options.remove?'Hide moves it under Show removed in this list. Delete removes it for good (you added it here).':'Hide moves it under Show removed in this list; the recipe keeps it.';panel.append(heading,field,note,actions)}else panel.append(heading,field,actions);shade.append(panel);(options.parent||document.body).append(shade);/* v625: a pop-up over a modal dialog must live inside it */
  window.visualViewport?.addEventListener('resize',fit);window.visualViewport?.addEventListener('scroll',fit);document.addEventListener('keydown',keyHandler);
  fit();field.focus({preventScroll:true});field.select();requestAnimationFrame(fit)
})}

function mealLinkedCopies(meal){
 if(!meal)return[];
 return meals.filter(m=>String(m.id)===String(meal.id)||
  (meal.linkGroup&&m.linkGroup===meal.linkGroup)||
  (meal.importSourceId&&m.importSourceId===meal.importSourceId));
}
/* v765 (O17, her decision 22:14): with the master grocery list on, it always decides. A choice saved in Edit groceries counts for that
   recipe in the week it was made only (stamped with that week); the next time the recipe comes up the master list is back. Older
   unstamped choices are kept in storage but no longer used. With the master list off, saved choices work as before. */
const GROCERY_WEEK_CHOICES_KEY='mealRotationGroceryWeekChoicesV1';
function groceryWeekChoices(){try{const v=JSON.parse(localStorage.getItem(GROCERY_WEEK_CHOICES_KEY)||'{}');return v&&typeof v==='object'&&!Array.isArray(v)?v:{}}catch(e){return {}}}
function groceryWeekKey(plan=null,date=null){const p=plan||mealPlans.find(x=>x.id===activePlanId)||mealPlans[0];if(!p)return '';const start=mealPlanWeekStart(p);if(!date)return cookingLocalDate(start);const d=typeof date==='string'?parseCookingLocalDate(date):date;if(!d)return cookingLocalDate(start);const k=Math.floor((new Date(d.getFullYear(),d.getMonth(),d.getDate())-new Date(start.getFullYear(),start.getMonth(),start.getDate()))/(7*864e5)+1e-6);return cookingLocalDate(new Date(start.getFullYear(),start.getMonth(),start.getDate()+7*k))}
function stampGroceryWeekChoice(meal){try{const v=groceryWeekChoices(),week=groceryWeekKey();for(const m of [meal,...mealLinkedCopies(meal)])v[String(m.id)]=week;localStorage.setItem(GROCERY_WEEK_CHOICES_KEY,JSON.stringify(v))}catch(e){}}
function grocerySelectionsForMeal(meal,selections,week=null){
 if(!meal.temporaryMeal&&selections&&typeof ingredientMasterActive==='function'&&ingredientMasterActive()){const stamps=groceryWeekChoices(),wk=week||groceryWeekKey(),own={};for(const [id,value]of Object.entries(selections))if(stamps[id]===wk)own[id]=value;selections=own}
 if(meal.temporaryMeal){const own=Array.isArray(meal.ingredients)?meal.ingredients:[],saved=selections?.[String(meal.id)];return Array.isArray(saved)?own.filter(line=>saved.some(item=>ingredientKey(item)===ingredientKey(line))):own}
 const merged=new Map(),copies=mealLinkedCopies(meal),explicit=copies.some(copy=>Array.isArray(selections?.[String(copy.id)]));
 // An explicit choice (including an empty list) wins over defaults on new memberships.
 /* v668: with no saved choice the master grocery list decides */const master=!explicit&&typeof ingredientMasterActive==='function'&&ingredientMasterActive();
 for(const copy of copies){
  const saved=selections&&selections[String(copy.id)],entries=Array.isArray(saved)?saved:master?(Array.isArray(copy.ingredients)?copy.ingredients:[]).filter(ingredientMasterLineOn):!explicit&&copy.groceryDefaultAll===true?groceryDefaultLines(copy):[];
  if(Array.isArray(entries))for(const entry of entries){const line=String(entry).trim();if(line)merged.set(ingredientKey(line),line)}
 }
 return [...merged.values()];
}
// Moving a recipe Off menu -> Regulars (2026-11-19): the ingredients pop-up opens first. Saved include choices
// are never changed; a recipe that never had any gets a suggested set. Resolves true (Save) / false (cancel).
const GROCERY_STAPLE_PATTERNS=[/\bsalt\b/,/\b(?:black|white|ground)\s+pepper(?:corns?)?\b/,/^[^a-z]*(?:[\d\/½¼¾⅓⅔.\s-]*(?:tsp|teaspoons?|tbsp|tablespoons?|pinch|dash)\b[^a-z]*)?pepper\b(?!\s*(?:s\b|jack))/,/\bpepper\s+to taste\b/,/\b(?:olive|vegetable|canola|avocado|neutral|peanut|coconut|cooking)\s+oil\b/,/^[^a-z]*(?:[\d\/½¼¾⅓⅔.\s-]*(?:tsp|teaspoons?|tbsp|tablespoons?|cups?)\b[^a-z]*)?oil\b/,/^(?!.*\brice\s+(?:wine\s+)?vinegar\b).*\bvinegar\b/,/\b(?:brown|white|granulated|cane|coconut|powdered|caster)?\s*sugar\b/,/\bflour\b/,/\bcorn\s*starch\b/,/\b(?:water|ice)\b(?!\s*cream)/,/\bbaking\s+(?:soda|powder)\b/,/\bdried\s+[a-z]+/,/\bground\s+(?!beef|pork|chicken|turkey|lamb|meat|sausage)[a-z]+/,/\b(?:cumin|paprika|chili powder|chilli powder|curry powder|turmeric|cinnamon|nutmeg|garlic powder|onion powder|cayenne|red pepper flakes|chili flakes|chilli flakes|pepper flakes|five[- ]spice|garam masala|italian seasoning|cajun seasoning|bay lea(?:f|ves)|cardamom|star anise|allspice|msg|bouillon|stock cubes?|smoked paprika|white pepper|vanilla)\b/,/^(?!.*\b(?:peanut|almond|apple|cashew|nut|seed|sunflower|cookie|pumpkin)\s+butter\b)(?!.*\bbutter\s+(?:beans?|lettuce|chicken|cookies?)\b).*\bbutter\b/];
const GROCERY_CONDIMENTS=['fish sauce','soy sauce','oyster sauce','hoisin','sriracha','chili crisp','chili oil','chilli oil','sambal','gochujang','gochugaru','ketchup','dijon','mustard','mayonnaise','mayo','worcestershire','hot sauce','tamari','coconut aminos','mirin','shaoxing','rice wine','cooking wine','honey','maple syrup','miso','tahini','sweet chili sauce','black bean sauce','doubanjiang','chili paste','curry paste','tomato paste','liquid smoke'];
// v567: imported recipes start with pantry staples unticked for groceries; she can tick one per recipe.
// v568: a line naming several things ('green onions and sesame seeds') is a staple only if every part is.
function groceryStapleLine(line){const text=String(line||'').toLowerCase().replace(/\([^)]*\)/g,' ');if(/\bfresh\b|\bbunch\b|\bhandful\b|\bsprigs?\b|\bleaves\b/.test(text)&&!/\bbay lea/.test(text))return false;const parts=text.split(/\s+(?:and|or|&|\+)\s+/).map(part=>part.trim()).filter(Boolean);return parts.length>0&&parts.every(part=>GROCERY_STAPLE_PATTERNS.some(re=>re.test(part)))}
// v571: imports split a line with no leading amount at an 'and' before the first comma ('Thinly sliced green onions and sesame seeds, optional'), so each item can be shopped for separately. Names like half and half never split.
function splitImportedIngredientLine(line){const text=String(line??'').trim();if(!text||/[()]/.test(text))return text?[text]:[];const comma=text.indexOf(','),head=comma<0?text:text.slice(0,comma),rest=comma<0?'':text.slice(comma);if(/^[\d\u00bc-\u00be\u2150-\u215e]/.test(head)||/\b(?:half\s+(?:and|&)\s+half|mac(?:aroni)?\s+(?:and|&)\s+cheese|sweet\s+(?:and|&)\s+sour|salt\s+(?:and|&)\s+vinegar)\b/i.test(head))return [text];const parts=head.split(/\s+(?:and|&)\s+/i).map(part=>part.trim()).filter(Boolean);if(parts.length<2||parts.some(part=>!/[a-z]{2,}/i.test(part))||parts.every(groceryStapleLine)||/\bwith\b|\brecipe\b/i.test(text)||/\b(?:salad|soup|sauce|dressing|slaw|bread|pie|cake|casserole|mix|blend|seasoning)s?\s*$/i.test(head))return [text];parts[parts.length-1]+=rest;return parts}
function groceryDefaultLines(meal){const lines=Array.isArray(meal?.ingredients)?meal.ingredients:[];return meal?.groceryStaplesOff===true?lines.filter(line=>!groceryStapleLine(line)):lines}
function suggestedGroceryLines(meal){
 const others=meals.filter(m=>recipeStatus(m)==='rotation'&&sharedRecipeIdentity(m)!==sharedRecipeIdentity(meal)),seen=new Set(),usage=word=>{let n=0;seen.clear();for(const m of others){const id=sharedRecipeIdentity(m);if(seen.has(id))continue;if((m.ingredients||[]).some(l=>String(l).toLowerCase().includes(word))){seen.add(id);n++}}return n};
 return (meal.ingredients||[]).map(l=>String(l).trim()).filter(line=>{if(!line||groceryNonIngredientLine(line)||/:\s*$/.test(line))return false;const text=line.toLowerCase().replace(/\([^)]*\)/g,' ');
  const condiment=GROCERY_CONDIMENTS.find(c=>text.includes(c));if(condiment)return usage(condiment)<3;
  return !groceryStapleLine(line);
 });
}
function setSelectAllDisabled(button,off){if(!button)return;button.disabled=!!off;button.setAttribute('aria-disabled',off?'true':'false');button.classList.toggle('select-all-muted',!!off)}
// Select all is muted once everything is selected, Deselect all once nothing is; both are muted when there are fewer than `min` items.
function bindSelectAllState(all,none,getBoxes,{min=0,scope=null}={}){const sync=()=>{const boxes=getBoxes().filter(b=>b&&!b.disabled),total=boxes.length,on=boxes.filter(b=>b.checked).length,few=total<min||total===0;setSelectAllDisabled(all,few||on===total);setSelectAllDisabled(none,few||on===0)};if(scope){scope.addEventListener('change',sync);try{new MutationObserver(sync).observe(scope,{childList:true,subtree:true})}catch(e){}}for(const b of [all,none])b?.addEventListener('click',()=>setTimeout(sync,0));for(const box of getBoxes())box?.addEventListener?.('change',sync);sync();return sync}
// v601: a recipe whose groceries were chosen before (and has no added ingredients since) does not reopen the selector when it comes back into rotation.
function groceriesAlreadyChosen(meal,real){
 let saved={};try{saved=JSON.parse(localStorage.getItem('mealRotationSelectedIngredientsV1')||'{}')}catch(e){}
 if(!mealLinkedCopies(real).concat(real).some(copy=>Array.isArray(saved[String(copy.id)])))return false;
 const count=Array.isArray(meal.ingredients)?meal.ingredients.length:0,marker=Number.isFinite(real.groceriesChosenCount)?real.groceriesChosenCount:null;
 if(marker===null){real.groceriesChosenCount=Array.isArray(real.ingredients)?real.ingredients.length:count;return true}
 return count<=marker;
}
async function confirmRegularsMove(list){
 // The meal moves first; the ingredient selector (when the setting is on) opens right after, so the move never looks like it failed.
 const done=new Set(),pending=[];for(const meal of list){const realMeal=meal&&(meals.find(m=>String(m.id)===String(meal.id))||meal);if(!meal||recipeStatus(realMeal)==='rotation'||groceriesAlreadyChosen(meal,realMeal))continue;const id=sharedRecipeIdentity(meal);if(done.has(id))continue;done.add(id);pending.push(meal)}
 if(pending.length&&autoIngredientSelectorOn()&&!(typeof ingredientMasterActive==='function'&&ingredientMasterActive()))/* v668: the master grocery list chooses */setTimeout(async()=>{for(const meal of pending)await openTopIngredientChooser(meal,{regularsMove:true})},50);
 return true;
}
const AUTO_INGREDIENT_SELECTOR_KEY='mealRotationAutoIngredientSelectorV1';
function autoIngredientSelectorOn(){try{return localStorage.getItem(AUTO_INGREDIENT_SELECTOR_KEY)!=='off'}catch(e){return true}}
function populateAutoCleanGrocerySetting(parent){const label=document.createElement('label');label.className='settings-display-option';const check=document.createElement('input');check.type='checkbox';check.setAttribute('role','switch');check.className='preference-switch';check.checked=groceryAutoCleanOn();check.onchange=()=>{try{localStorage.setItem(GROCERY_AUTO_CLEAN_KEY,check.checked?'on':'off')}catch(e){}renderList()};label.append(check,document.createTextNode('Clean up grocery list text (hide headings and prep notes)'));parent.append(label)}
// Optional (off by default) "Find at Walmart" link on each grocery item: opens Walmart search for the item name.
const SHOPPING_LINKS_KEY='mealRotationShoppingLinksV1';
function shoppingLinksOn(){try{return localStorage.getItem(SHOPPING_LINKS_KEY)==='walmart'}catch(e){return false}}
function shoppingSearchName(text){
 let t=String(text||'');for(let before;before!==t;){before=t;t=t.replace(/\s*\([^()]*\)/g,'')}
 t=t.replace(/\b(?:boneless|skinless|bone-in|skin-on)\b[\s,-]*/gi,'').split(',')[0].replace(/\s+or\s+.*$/i,'').replace(/^[\d\s\/.\u00bc-\u00be\u2150-\u215e-]+/,'');
 t=t.replace(/^(?:(?:cups?|tbsp|tablespoons?|tsp|teaspoons?|lbs?|pounds?|oz|ounces?|kg|g|grams?|ml|l|cans?|jars?|packages?|pkgs?|bunch(?:es)?|heads?|cloves?|stalks?|pinch(?:es)?|dash(?:es)?|large|small|medium)\b\.?\s*)+(?:of\s+)?/i,'');
 return t.replace(/[*]+/g,'').replace(/\s{2,}/g,' ').trim();
}
// Remembered product (2026-11-23): long-press an item's magnifier to save the exact Walmart product link; the magnifier then opens it directly.
const SHOPPING_PRODUCTS_KEY='mealRotationShoppingProductsV1';
function shoppingProducts(){try{const v=JSON.parse(localStorage.getItem(SHOPPING_PRODUCTS_KEY)||'{}');return v&&typeof v==='object'&&!Array.isArray(v)?v:{}}catch(e){return {}}}
function shoppingProductKey(name){return String(name||'').toLowerCase().replace(/\s+/g,' ').trim()}
function saveShoppingProduct(name,url){const key=shoppingProductKey(name),all=shoppingProducts();if(url)all[key]=url;else delete all[key];try{if(Object.keys(all).length)localStorage.setItem(SHOPPING_PRODUCTS_KEY,JSON.stringify(all));else localStorage.removeItem(SHOPPING_PRODUCTS_KEY)}catch(e){}}
function openShoppingProductEditor(name,refresh){
 const d=recipeBulkDialog('Usual product: '+name),field=document.createElement('input');field.type='url';field.className='manual-grocery-field';field.setAttribute('aria-label','Walmart product link');field.placeholder='Paste the Walmart product link';field.value=shoppingProducts()[shoppingProductKey(name)]||'';
 const note=document.createElement('p');note.className='muted';note.textContent='Open the product on Walmart, share its link, and paste it here. The magnifier will open it directly.';
 const error=document.createElement('p');error.className='recipe-bulk-error';error.setAttribute('role','status');
 const actions=document.createElement('div');actions.className='meal-unified-actions';const save=document.createElement('button'),trash=document.createElement('button'),cancel=document.createElement('button');for(const b of [save,trash,cancel])b.type='button';
 setIconButton(save,'save','Save product link');setIconButton(trash,'delete','Remove product link');setIconButton(cancel,'cancel','Cancel');if(!field.value)trash.style.setProperty('display','none','important');
 save.onclick=()=>{const url=field.value.trim();if(!url){saveShoppingProduct(name,'');d.close();refresh();return}if(!/^https:\/\/[^\s]+$/i.test(url)){error.textContent='Paste a full link that starts with https://';field.focus();return}saveShoppingProduct(name,url);d.close();refresh()};
 trash.onclick=()=>{saveShoppingProduct(name,'');d.close();refresh()};cancel.onclick=d.close;field.onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();save.click()}};
 actions.append(save,trash,cancel);d.panel.append(field,note,error,actions);dismissibleTip(d.panel,note,'walmart-product-note');fitOneTimeMealViewport(d.overlay,d.panel);field.focus({preventScroll:true});
}
function shoppingLinkNode(text,refresh=()=>renderList()){
 const name=shoppingSearchName(text);if(!shoppingLinksOn()||!name)return null;
 const saved=shoppingProducts()[shoppingProductKey(name)],a=document.createElement('a');a.className='iconbtn grocery-shopping-link'+(saved?' has-product':'');a.href=saved||'https://www.walmart.com/search?q='+encodeURIComponent(name);a.target='_blank';a.rel='noopener noreferrer';
 a.setAttribute('aria-label',saved?'Open your usual '+name+' at Walmart. Press and hold to change.':'Find '+name+' at Walmart. Press and hold to save your usual product.');a.title=saved?'Your usual product (press and hold to change)':'Find at Walmart (press and hold to save a product)';
 let timer=null,held=false,start=null;
 const openEditor=()=>{if(held)return;held=true;clearTimeout(timer);openShoppingProductEditor(name,refresh)};
 const begin=(x,y)=>{held=false;start={x,y};clearTimeout(timer);timer=setTimeout(openEditor,500)};
 const cancel=()=>{clearTimeout(timer);start=null};
 a.addEventListener('touchstart',event=>{const t=event.touches[0];begin(t.clientX,t.clientY)},{passive:true});
 a.addEventListener('touchmove',event=>{const t=event.touches[0];if(start&&Math.hypot(t.clientX-start.x,t.clientY-start.y)>10)cancel()},{passive:true});
 a.addEventListener('touchend',cancel);a.addEventListener('touchcancel',()=>clearTimeout(timer));
 a.addEventListener('mousedown',event=>{if(event.button===0)begin(event.clientX,event.clientY)});
 a.addEventListener('mouseup',cancel);a.addEventListener('mouseleave',cancel);
 a.addEventListener('contextmenu',event=>{event.preventDefault();openEditor()});
 a.draggable=false;a.addEventListener('dragstart',event=>event.preventDefault());
 a.addEventListener('click',event=>{event.stopPropagation();if(held){event.preventDefault();held=false}});
 a.innerHTML=saved?'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1"/><path d="M14 10a4 4 0 0 0-5.7 0l-3 3A4 4 0 0 0 11 18.7l1-1"/></svg>':'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3.5 9 5 4h14l1.5 5"/><path d="M3.5 9a2.8 2.8 0 0 0 5.6 0 2.8 2.8 0 0 0 5.8 0 2.8 2.8 0 0 0 5.6 0"/><path d="M5 11.6V20h14v-8.4"/><path d="M10 20v-4.5h4V20"/></svg>';return a;
}
function populateShoppingLinksSetting(parent){const label=document.createElement('label');label.className='settings-display-option';const check=document.createElement('input');check.type='checkbox';check.setAttribute('role','switch');check.className='preference-switch';check.checked=shoppingLinksOn();check.onchange=()=>{try{if(check.checked)localStorage.setItem(SHOPPING_LINKS_KEY,'walmart');else localStorage.removeItem(SHOPPING_LINKS_KEY)}catch(e){}renderList()};label.append(check,document.createTextNode('Show "Find at Walmart" links on grocery items'));parent.append(label)}
// Optional switch (default on): off hides the Ask AI tab and the recipe-page sparkle; saved tastes/links stay.
const AI_FEATURES_KEY='mealRotationAiFeaturesV1';
// Ask AI is off for a brand-new (empty) install and on for any install that already has data; the first check saves the choice
// so an existing collection keeps Ask AI exactly as it was. Unreadable or paused storage never counts as a new install.
function aiFreshInstall(){try{if(typeof meals==='undefined'||meals.length||(typeof mealPersistence!=='undefined'&&mealPersistence.paused))return false;const raw=localStorage.getItem('mealRotationDataV1');if(raw===null)return true;const core=JSON.parse(raw);return Array.isArray(core.meals)&&!core.meals.length}catch(e){return false}}
function aiFeaturesOn(){try{let value=localStorage.getItem(AI_FEATURES_KEY);if(value!=='on'&&value!=='off'){value=value===null&&aiFreshInstall()?'off':'on';localStorage.setItem(AI_FEATURES_KEY,value)}return value==='on'}catch(e){return true}}
const EXPLORE_MEALS_KEY='mealRotationExploreMealsV1';
function exploreMealsOn(){try{return localStorage.getItem(EXPLORE_MEALS_KEY)!=='off'}catch(e){return true}}
function populateExploreSetting(parent){const label=document.createElement('label');label.className='settings-display-option settings-sub-option';const check=document.createElement('input');check.type='checkbox';check.setAttribute('role','switch');check.className='preference-switch';check.checked=exploreMealsOn();/* v636: part of Show Ask AI */check.disabled=!aiFeaturesOn();label.classList.toggle('settings-option-disabled',check.disabled);check.onchange=()=>{try{localStorage.setItem(EXPLORE_MEALS_KEY,check.checked?'on':'off')}catch(e){}};const copy=document.createElement('span');copy.className='settings-display-option-copy';const text=document.createElement('span');text.textContent='Explore new meals';const help=document.createElement('small');help.className='settings-display-option-help';help.textContent='Adds an Explore section to each meal group with Create AI recipes. Needs Show Ask AI.';copy.append(text,help);label.append(check,copy);parent.append(label)}
function populateAiFeaturesSetting(parent){const label=document.createElement('label');label.className='settings-display-option';const check=document.createElement('input');check.type='checkbox';check.setAttribute('role','switch');check.className='preference-switch';check.checked=aiFeaturesOn();check.onchange=()=>{try{localStorage.setItem(AI_FEATURES_KEY,check.checked?'on':'off')}catch(e){}if(!check.checked)aiTabActive=false;render()};const copy=document.createElement('span');copy.className='settings-display-option-copy';const text=document.createElement('span');text.textContent='Show Ask AI';const help=document.createElement('small');help.className='settings-display-option-help';help.textContent='Get recipe ideas and help from an AI of your choice.';copy.append(text,help);label.append(check,copy);parent.append(label)}
function populateAiTargetSetting(parent){
 const set=document.createElement('fieldset');set.className='collapsed-card-options ai-target-options';set.setAttribute('aria-label','AI to open for Ask AI');set.hidden=!aiFeaturesOn();
 for(const [key,label]of [['claude','Claude'],['chatgpt','ChatGPT'],['copilot','Copilot'],['perplexity','Perplexity'],['gemini','Gemini (copy, then paste)'],['copy','Just copy the request']]){
  const row=document.createElement('label');row.className='settings-display-option';const radio=document.createElement('input');radio.type='radio';radio.name='aiTarget';radio.value=key;radio.checked=aiTargetKey()===key;
  radio.onchange=()=>{try{if(key==='claude')localStorage.removeItem(AI_TARGET_KEY);else localStorage.setItem(AI_TARGET_KEY,key)}catch(e){}};row.append(radio,document.createTextNode(label));set.append(row);
 }
 parent.append(set);
}
function populateAutoIngredientSelectorSetting(parent){const label=document.createElement('label');label.className='settings-display-option';const check=document.createElement('input');check.type='checkbox';check.setAttribute('role','switch');check.className='preference-switch';check.checked=autoIngredientSelectorOn();check.onchange=()=>{try{localStorage.setItem(AUTO_INGREDIENT_SELECTOR_KEY,check.checked?'on':'off')}catch(e){}};label.append(check,document.createTextNode('Auto open ingredient selector when a recipe is put in rotation'));parent.append(label)}
function openTopIngredientChooser(meal,options={}){
 let oneTime=null;if(meal.temporaryMeal){const entry=getDisplayedWeekdayMeals().find(item=>String(item.meal.id)===String(meal.id));if(!entry)return;oneTime={day:entry.day,cat:entry.cat}}
  meal={...meal,ingredients:Array.isArray(meal.ingredients)?[...meal.ingredients]:[]};
  const groceryBefore=captureGroceryCheckStates();
  let selectedByMeal={};try{selectedByMeal=JSON.parse(localStorage.getItem('mealRotationSelectedIngredientsV1')||'{}')}catch(e){}
  const key=String(meal.id),explicitSaved=mealLinkedCopies(meal).some(copy=>Array.isArray(selectedByMeal[String(copy.id)]));selectedByMeal[key]=grocerySelectionsForMeal(meal,selectedByMeal);if(options.regularsMove&&!explicitSaved)selectedByMeal[key]=suggestedGroceryLines(meal);
  let resolveDone=null;const done=options.regularsMove?new Promise(resolve=>resolveDone=resolve):undefined;
  const originalRecipeRecord=JSON.parse(JSON.stringify(meal));if(!Array.isArray(meal.ingredients))meal.ingredients=[];const originalIngredients=[...meal.ingredients];const originalSelected=[...selectedByMeal[key]];
  let pendingRecipeUrl=String(meal.url||'');
  let pendingIngredientImportUrl=String(meal.ingredientImportUrl||'');let pendingRecipeDetails=null;
  const overlay=document.createElement('div');overlay.setAttribute('role','dialog');overlay.setAttribute('aria-modal','true');overlay.setAttribute('aria-label','Edit groceries');overlay.dataset.recipeEditDraft='true';overlay.style.cssText='position:fixed;inset:0;background:#0008;z-index:10000;display:flex;align-items:center;justify-content:center;padding:16px';
  const box=document.createElement('div');box.style.cssText='background:white;color:#222;border-radius:14px;padding:18px;max-width:520px;width:100%;max-height:80vh;overflow:hidden;display:flex;flex-direction:column;box-shadow:0 8px 30px #0004';
  const title=document.createElement('h3');title.textContent='Edit groceries';title.style.marginTop='0';
  const intro=document.createElement('p');intro.className='muted grocery-include-intro';intro.hidden=true;
  const list=document.createElement('div');list.style.cssText='overflow-y:auto;min-height:0;flex:1 1 auto';
  const checks=[];const manualReselections=new Set();const flippedKeys=new Set();let masterHint=null,anyMasterButton=false;let masterMessage='';const syncMasterHint=()=>{if(masterHint){let seen=false;try{seen=localStorage.getItem('mrMasterButtonHintV1')==='1'}catch(_){}const tipOff=!!readHiddenTips()['edit-groceries-master-hint'];masterHint.querySelector('.grocery-master-text').textContent=masterMessage||'Tap the master list button to turn this item on or off in your master grocery list.';const hx=masterHint.querySelector('.tip-x');if(hx)hx.hidden=!!masterMessage;masterHint.hidden=!(masterMessage||(anyMasterButton&&!tipOff))}};const revealRow=key=>{const row=[...list.querySelectorAll('.grocery-include-row')].find(r=>r.dataset.groceryKey===key);if(row)row.scrollIntoView({block:'nearest'})};/* v684: the tip stays while a master button shows; the row she just changed is scrolled clear of it *//* v682: rows she flips while this pop-up is open may offer the master-list button */
  const renamedIngredients=[];
  // Shopping-only names staged until the outer Save (keyed by the recipe line; applied by ingredient token, never by name matching).
  const shoppingRenames=new Map();
  const hiddenStaged=new Set(Object.keys(hiddenShoppingLines()).filter(k=>k.startsWith(String(meal.id)+'|')));
  let chooserContributions=null;/* v624: a shopping name saved for a scheduled meal shows when the dialog reopens */const savedShoppingName=line=>{const source=shoppingSources(line)[0];if(!source)return '';const record=groceryTextOverrides()[JSON.stringify([source.id])];return record?groceryContributionText(source):''};const shoppingSources=line=>{const token=cookingItemTokens(meal).ingredients.find(i=>i.text===line)?.token;return token?(chooserContributions||=getGroceryContributions(true,'both')).filter(s=>String(s.mealId)===String(meal.id)&&s.ingredientToken===token):[]};
  overlay.mealRecoveryDraft={ownerId:'grocery:'+key,kind:'ingredient-editor',capture:()=>({recipe:JSON.parse(JSON.stringify(meal)),selectedIngredients:checks.filter(x=>x.cb.checked).map(x=>x.line),pendingRecipeUrl,pendingIngredientImportUrl,pendingRecipeDetails,renamedIngredients:[...renamedIngredients]}),dirty:()=>true,discard:()=>overlay.remove()};
  // Keep checkbox changes made in this dialog when a row has to be rebuilt.
  function rememberCheckedIngredients(){selectedByMeal[key]=checks.filter(x=>x.cb.checked).map(x=>x.line)}
  async function editGroceryIngredient(index,line){
    const choice=await editGroceryIngredientDialog(line);
    if(!overlay.isConnected||choice.action==='cancel')return;
    // Preserve all edits as pending until the grocery popup's main Save is pressed.
    if(choice.action==='delete'){
      if(!await appDialog('Delete ingredient “'+line+'”?',null,'yesno')||!overlay.isConnected)return;
      rememberCheckedIngredients();
      meal.ingredients.splice(index,1);
      selectedByMeal[key]=selectedByMeal[key].filter(x=>x!==line);
      renderIngredientRows();
      return;
    }
    const revised=String(choice.value).trim();
    if(!revised){await showAppMessage('Enter an ingredient name.');return}
    if(revised===line)return;
    if(meal.ingredients.some((item,i)=>i!==index&&String(item).trim().toLowerCase()===revised.toLowerCase())){
      await showAppMessage('That ingredient is already in this list.');return;
    }
    rememberCheckedIngredients();
    meal.ingredients[index]=revised;
    selectedByMeal[key]=selectedByMeal[key].map(item=>item===line?revised:item);
    renamedIngredients.push({from:line,to:revised});
    renderIngredientRows();
  }
  function renderIngredientRows(){
    renderIngredientRowsBase();
    const removedKeys=[...new Set(meal.ingredients.map(line=>pendingShoppingNameKey(meal,line)).filter(k=>k&&hiddenStaged.has(k)))];
    if(removedKeys.length){const restore=document.createElement('button');restore.type='button';restore.className='smallbtn grocery-show-removed';restore.textContent='Show removed ('+removedKeys.length+')';restore.style.cssText='margin:10px 0 2px;align-self:flex-start';restore.onclick=()=>{removedKeys.forEach(k=>hiddenStaged.delete(k));const scroll=list.scrollTop;renderIngredientRows();list.scrollTop=scroll};list.append(restore)}
    syncMasterHint();
  }
  function renderIngredientRowsBase(){
    list.innerHTML='';checks.length=0;anyMasterButton=false;
    meal.ingredients=(Array.isArray(meal.ingredients)?meal.ingredients:[]).map(x=>String(x).trim()).filter(Boolean);
    const orderedIngredients=meal.ingredients.map((line,index)=>({line,index})).filter(({line})=>!groceryNonIngredientLine(line)&&!hiddenStaged.has(pendingShoppingNameKey(meal,line)));
     /* v592: keep the recipe's ingredient order; lines never jump when ticked */
    // Lines split across steps ("2 tsp curry" + "1 tsp curry, remaining") show as one row, like the grocery list.
    const splitGroups=new Map(),byKey=new Map();for(const {line} of orderedIngredients){const k=groceryQuantityParts(line)?.key;if(!k)continue;if(!byKey.has(k))byKey.set(k,[]);byKey.get(k).push(line)}
    for(const group of byKey.values())if(group.length>1&&group.some(l=>/,\s*remaining\s*$/i.test(l)))for(const l of group)splitGroups.set(l,group);
    /* v741 (S68/S70): the same line listed twice is one row (its quantities add up), so its switch can turn both off again */
    const sameLine=new Map();for(const {line} of orderedIngredients){const k=ingredientKey(line);if(!sameLine.has(k))sameLine.set(k,[]);sameLine.get(k).push(line)}
    for(const group of sameLine.values())if(group.length>1&&!splitGroups.has(group[0]))for(const l of group)splitGroups.set(l,group);
    const shownFor=group=>{const qs=group.map(groceryQuantityParts),base=group[0].replace(/,\s*remaining\s*$/i,'');return qs.every(q=>q&&q.unit===qs[0].unit&&q.lo===q.hi)?scaleRecipeIngredient(base,qs.reduce((a,q)=>a+q.lo,0)/qs[0].lo):base};
    const shownGroups=new Set();
    orderedIngredients.forEach(({line,index})=>{
      const group=splitGroups.get(line);if(group){if(shownGroups.has(group))return;shownGroups.add(group)}const groupLines=group||[line],shown=group?shownFor(group):line;
      const label=document.createElement('label');
      label.className='grocery-include-row';label.style.cssText='display:flex;gap:10px;align-items:center;padding:6px 0;border-bottom:1px solid #eee;touch-action:pan-y';
      label.title='';label.dataset.groceryKey=ingredientKey(groupLines[0]);
      // Batch 2: inclusion is an on/off toggle (purchased state stays a checkbox on the grocery list).
      const cb=document.createElement('input');cb.type='checkbox';cb.setAttribute('role','switch');cb.className='preference-switch grocery-include-switch';cb.setAttribute('aria-label','Include '+shown);cb.checked=groupLines.some(l=>selectedByMeal[key].some(item=>ingredientKey(item)===ingredientKey(l)));cb.style.cssText='flex:0 0 auto';cb.onchange=()=>{masterMessage='';flippedKeys.add(ingredientKey(groupLines[0]));if(cb.checked)groupLines.forEach(l=>manualReselections.add(ingredientKey(l)));rememberCheckedIngredients();const scroll=list.scrollTop,held=list.offsetHeight;list.style.minHeight=held+'px';list.style.overflowAnchor='none';/* v741 (S67): hold the list's height while its rows are rebuilt so the phone cannot clamp or shift the scroll */renderIngredientRows();list.scrollTop=scroll;revealRow(ingredientKey(groupLines[0]));requestAnimationFrame(()=>{list.style.minHeight=''})};
      const text=document.createElement('span');text.textContent=ingredientDisplayText(shoppingRenames.has(line)?shoppingRenames.get(line):(pendingShoppingNames()[pendingShoppingNameKey(meal,line)]?.text||savedShoppingName(line)||shown));text.style.cssText='flex:1;min-width:0';
      const pencil=document.createElement('button');pencil.type='button';pencil.className='iconbtn grocery-include-edit';setIconButton(pencil,'rename','Edit shopping name for '+shown);
      pencil.onclick=async e=>{e.preventDefault();e.stopPropagation();const sources=shoppingSources(line),current=shoppingRenames.get(line)||pendingShoppingNames()[pendingShoppingNameKey(meal,line)]?.text||savedShoppingName(line)||ingredientDisplayText(shown);/* v625: the editor starts from the name shown in the list; v694: exactly as the row shows it, asterisk included */const oneTimeMeal=meal.temporaryMeal===true||/^once-/.test(String(meal.id)),added=groceryAddedSet(meal),own=groupLines.every(l=>added.has(String(l).trim().toLowerCase()));/* v649 (her rule): delete only what she added here, or on a one-time meal; recipe lines are deleted in the meal editor */
       const choice=await editGroceryIngredientDialog(current,{lockedDelete:!(oneTimeMeal||own)});/* v650: rename or delete only (no hide); recipe lines show a greyed trash */if(!overlay.isConnected||choice.action==='cancel')return;
       if(choice.action==='delete'){if(!(oneTimeMeal||own))return;rememberCheckedIngredients();const gone=new Set(groupLines.map(String));meal.ingredients=meal.ingredients.filter(x=>!gone.has(String(x)));selectedByMeal[key]=(selectedByMeal[key]||[]).filter(item=>!groupLines.some(l=>ingredientKey(item)===ingredientKey(l)));for(const l of groupLines)shoppingRenames.delete(l);const scroll=list.scrollTop;renderIngredientRows();list.scrollTop=scroll;return}/* v648: delete, staged until Save like Add */
       if(choice.action==='delete'){cb.checked=false;for(const l of groupLines){const hiddenKey=pendingShoppingNameKey(meal,l);if(hiddenKey)hiddenStaged.add(hiddenKey);selectedByMeal[key]=(selectedByMeal[key]||[]).filter(item=>ingredientKey(item)!==ingredientKey(l))}rememberCheckedIngredients();const scroll=list.scrollTop;renderIngredientRows();list.scrollTop=scroll;return}
       const value=String(choice.value).trim();if(!value)return;for(const l of groupLines){if(value===ingredientDisplayText(shown)&&!savedShoppingName(l)&&!pendingShoppingNames()[pendingShoppingNameKey(meal,l)]?.text)shoppingRenames.delete(l);else shoppingRenames.set(l,value)}const scroll=list.scrollTop;renderIngredientRows();list.scrollTop=scroll};
      /* v682 (her design): no pencil; tapping the ingredient name opens the edit box. A small master-list button appears at the right when she flips a row so it differs from the master grocery list. */
      text.style.cursor='pointer';text.onclick=e=>pencil.onclick(e);
      const masterState=flippedKeys.has(ingredientKey(groupLines[0]))&&typeof ingredientMasterState==='function'?ingredientMasterState(groupLines[0]):null;
      let masterButton=null;
      if(masterState&&masterState.on!==cb.checked){masterButton=document.createElement('button');masterButton.type='button';masterButton.className='iconbtn grocery-include-master';const verb=cb.checked?'on':'off';masterButton.title='Turn '+shown+' '+verb+' in your master grocery list';masterButton.setAttribute('aria-label','Turn '+shown+' '+verb+' in your master grocery list');masterButton.innerHTML='<svg viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M9 6h11M9 12h11M9 18h11"/><path d="m3.5 6 1 1 2-2M3.5 12l1 1 2-2M3.5 18l1 1 2-2"/></svg>';
        masterButton.onclick=e=>{e.preventDefault();e.stopPropagation();const on=cb.checked;if(!setIngredientMasterFromEdit(groupLines[0],on,selectedByMeal))return;try{localStorage.setItem('mrMasterButtonHintV1','1')}catch(_){}flippedKeys.delete(ingredientKey(groupLines[0]));masterMessage=(masterState.name||ingredientDisplayText(shown))+' is now turned '+(on?'on':'off')+' in your master grocery list.';/* v683: shown in the pop-up note line, never over the controls */const scroll=list.scrollTop;renderIngredientRows();list.scrollTop=scroll;revealRow(ingredientKey(groupLines[0]))};
        anyMasterButton=true}
      label.append(cb,text,...(masterButton?[masterButton]:[]));
      let sx=0,sy=0,tracking=false,held=false,holdTimer=null;
      const cancelHold=()=>{clearTimeout(holdTimer);holdTimer=null};
      label.addEventListener('pointerdown',e=>{
        // Batch 2: this dialog edits shopping only; recipe editing (long press / swipe) lives in Edit recipe.
        if(true)return;
        if(e.target===cb||(e.pointerType==='mouse'&&e.button!==0))return;
        sx=e.clientX;sy=e.clientY;tracking=true;held=false;
        cancelHold();
        holdTimer=setTimeout(()=>{if(!tracking)return;held=true;tracking=false;editGroceryIngredient(index,line)},550);
      },{passive:true});
      label.addEventListener('pointermove',e=>{
        if(tracking&&(Math.abs(e.clientX-sx)>12||Math.abs(e.clientY-sy)>12))cancelHold();
      },{passive:true});
      label.addEventListener('pointerup',e=>{
        cancelHold();
        if(held||!tracking){tracking=false;return}
        tracking=false;
        const dx=e.clientX-sx,dy=e.clientY-sy;
        if(dx>70&&dx>Math.abs(dy)*1.25){
          e.preventDefault();e.stopPropagation();
          if(confirm('Delete ingredient “'+line+'”?')){
            rememberCheckedIngredients();
            meal.ingredients.splice(index,1);
            selectedByMeal[key]=selectedByMeal[key].filter(x=>x!==line);
            renderIngredientRows();
          }
        }
      },{passive:false});
      ['pointerleave','pointercancel'].forEach(type=>label.addEventListener(type,()=>{cancelHold();tracking=false}));
      label.addEventListener('click',e=>{if(held){e.preventDefault();e.stopImmediatePropagation();held=false}},true);
      // Android may dispatch a delayed contextmenu for the *meal's* original
      // long press after this dialog opens. Never treat a contextmenu alone as
      // permission to edit a newly-created ingredient row. The row's own
      // pointerdown + hold timer above remains the editing gesture.
      label.addEventListener('contextmenu',e=>{
        e.preventDefault();cancelHold();tracking=false;
      });
      list.append(label);for(const l of groupLines)checks.push({line:l,cb});decoratePreferenceSwitches(label);
    });
  }
  renderIngredientRows();
  const addRow=document.createElement('div');addRow.style.cssText='display:flex;gap:8px;align-items:center;padding-top:12px';
  const input=document.createElement('input');input.type='text';input.placeholder='Add an ingredient';input.setAttribute('aria-label','New recipe ingredient');input.style.cssText='min-width:0;flex:1;padding:10px;border:1px solid #bbb;border-radius:8px;font:inherit';
  const addBtn=document.createElement('button');addBtn.type='button';addBtn.className='smallbtn';addBtn.textContent='Add';
  function addIngredient(){const value=input.value.trim();if(!value)return;const exists=meal.ingredients.some(x=>String(x).trim().toLowerCase()===value.toLowerCase());if(exists){input.value='';return}rememberCheckedIngredients();meal.ingredients.push(value);if(!(meal.temporaryMeal===true||/^once-/.test(String(meal.id))))noteGroceryAdded(meal,value);selectedByMeal[key].push(value);renderIngredientRows();input.value='';input.focus()}
  addBtn.onclick=addIngredient;input.addEventListener('keydown',e=>{if(e.key==='Enter'){e.preventDefault();addIngredient()}});addRow.append(input,addBtn);
  // The grocery chooser can import exactly like the meal editor, without
  // committing imported ingredients or URLs until its own Save is tapped.
  function mergeGroceryImport(lines){
    rememberCheckedIngredients();
    const existing=new Map((meal.ingredients||[]).map(line=>[String(line).trim().toLowerCase(),String(line).trim()]));
    for(const raw of lines){
      const line=cleanImportedIngredientDescriptors(raw);
      if(!line)continue;
      const normalized=line.toLowerCase();
      if(!existing.has(normalized)){
        meal.ingredients.push(line);
        existing.set(normalized,line);
      }
      const chosen=existing.get(normalized);
      if(!selectedByMeal[key].includes(chosen))selectedByMeal[key].push(chosen);
    }
    renderIngredientRows();
  }
  async function importGroceryFromLink(){
    const recipeUrl=pendingRecipeUrl.trim();
    let url=null,choice='other';
    if(recipeUrl){
      choice=await selectIngredientImportSource(true);
      if(!choice||!overlay.isConnected)return;
      url=choice==='recipe'?recipeUrl:await requestIngredientSourceUrl(pendingIngredientImportUrl,true);
    }else{
      url=await requestIngredientSourceUrl(pendingIngredientImportUrl,false);
      if(!url||!overlay.isConnected)return;
      const useAsRecipe=await askUseIngredientLinkAsRecipe();
      if(!overlay.isConnected)return;
      if(useAsRecipe)pendingRecipeUrl=url;
    }
    if(!url||!overlay.isConnected)return;
    const progress=showImportProgressDialog();
    try{
      const result=await Promise.race([
        importIngredientsFromWebsite(url,progress.signal).then(lines=>({lines})),
        progress.cancelled
      ]);
      if(!result.cancelled&&overlay.isConnected){
        mergeGroceryImport(result.lines);pendingRecipeDetails=result.lines.recipeDetails;
        if(choice==='other')pendingIngredientImportUrl=url;
        else pendingIngredientImportUrl='';
        const notice=websiteImportWarning(result.lines);if(notice)showAppMessage(notice);
      }
    }catch(e){
      if(!progress.signal.aborted&&overlay.isConnected)showAppMessage(e.message||'Ingredients could not be imported.');
    }finally{progress.close()}
  }
  async function importGroceryFromPhoto(file){
    if(!file||!file.type.startsWith('image/')||!overlay.isConnected)return;
    const progress=showImportProgressDialog('Reading ingredients from photo…');
    let deadline=null;
    try{
      const timedOut=new Promise(resolve=>{deadline=setTimeout(()=>resolve({timedOut:true}),60000)});
      const result=await Promise.race([
        (async()=>{
          if(await ingredientPhotoIsBlank(file))return {blank:true};
          if(progress.signal.aborted)return {cancelled:true};
          return {text:await recognizeIngredientPhoto(file,progress.signal)};
        })(),
        progress.cancelled,
        timedOut
      ]);
      if(result.timedOut)progress.abort();
      progress.close();
      if(result.cancelled||!overlay.isConnected)return;
      if(result.timedOut){await showAppMessage('The photo could not be read in time. Try a closer photo of the ingredients or enter them manually.');return}
      if(result.blank){await showAppMessage('No readable ingredients found in that photo. Try a photo containing an ingredient list.');return}
      const originalText=String(result.text||'').trim();
      if(!originalText){await showAppMessage('No readable text was found in the photo. Try a clearer picture or enter ingredients manually.');return}
      const extracted=extractPhotoIngredientLines(originalText);
      if(!extracted.lines.length){await showAppMessage('No clear ingredient list was found. Try a close-up photo of just the ingredients, or enter them manually.');return}
      const reviewed=await reviewPhotoIngredients(extracted.lines.join('\n'),originalText);
      if(reviewed!==null&&overlay.isConnected){mergeGroceryImport(reviewed.split(/\r?\n/));const sections=recipeTextSections(originalText);if(sections.instructions.length||sections.notes)pendingRecipeDetails={...(pendingRecipeDetails||{}),...sections};}
    }catch(e){
      progress.close();
      if(!progress.signal.aborted&&overlay.isConnected)await showAppMessage('Photo ingredients could not be read. Check your connection or enter them manually.');
    }finally{
      if(deadline!==null)clearTimeout(deadline);
      progress.close();
    }
  }
  const importRow=document.createElement('div');
  importRow.style.cssText='display:flex;flex-direction:column;align-items:flex-start;gap:8px;margin-top:12px;width:100%;flex:0 0 auto';
  const importLabel=document.createElement('span');importLabel.textContent='Import ingredients';importLabel.style.cssText='font-size:14px;color:#666';
  const importButtons=document.createElement('div');
  importButtons.style.cssText='display:flex;align-items:center;justify-content:flex-start;gap:10px;flex-wrap:wrap;width:100%';
  importRow.append(importLabel,importButtons);
  function importIcon(label,path,callback){
    const btn=document.createElement('button');btn.type='button';btn.className='smallbtn';
    btn.title=label;btn.setAttribute('aria-label',label);
    btn.style.cssText='width:48px;height:44px;padding:7px;display:grid;place-items:center';
    btn.innerHTML='<svg viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'+path+'</svg>';
    btn.onclick=callback;importButtons.append(btn);return btn;
  }
  importIcon('Import ingredients from link','<path d="M10 13a5 5 0 0 0 7.1 0l3-3a5 5 0 0 0-7.1-7.1l-1.7 1.7"/><path d="M14 11a5 5 0 0 0-7.1 0l-3 3a5 5 0 0 0 7.1 7.1l1.7-1.7"/>',importGroceryFromLink);
  const photoInput=document.createElement('input');photoInput.type='file';photoInput.accept='image/*';photoInput.hidden=true;
  const cameraInput=document.createElement('input');cameraInput.type='file';cameraInput.accept='image/*';cameraInput.setAttribute('capture','environment');cameraInput.hidden=true;
  photoInput.onchange=e=>{const f=e.target.files?.[0];e.target.value='';if(f)importGroceryFromPhoto(f)};
  cameraInput.onchange=e=>{const f=e.target.files?.[0];e.target.value='';if(f)importGroceryFromPhoto(f)};
  importIcon('Import ingredients from photo','<rect x="3" y="3" width="18" height="18" rx="2"/><circle cx="8.5" cy="8.5" r="1.5"/><path d="m3 17 5-5 4 4 3-3 6 6"/>',()=>photoInput.click());
  if(false)importIcon('Take photo of ingredients',/* v810 (S154): one photo icon */'<path d="M3 7h4l2-3h6l2 3h4v13H3z"/><circle cx="12" cy="13" r="4"/>',()=>cameraInput.click());
  importRow.append(photoInput,cameraInput);
  const actions=document.createElement('div');actions.style.cssText='display:flex;gap:5px;justify-content:space-between;flex-wrap:nowrap;margin-top:14px;width:100%;flex:0 0 auto';
  /* v697 (her design): one three-position toggle replaces Select all / Deselect all (see createTriToggle) */
  const triAll=createTriToggle({className:'smallbtn grocery-tri-toggle',width:34,height:20,scope:list,get:()=>checks.filter(x=>!x.cb.disabled).map(x=>x.cb.checked),apply:states=>{checks.filter(x=>!x.cb.disabled).forEach((x,i)=>{x.cb.checked=states[i]});rememberCheckedIngredients();renderIngredientRows()}});
  const deleteSelected=document.createElement('button');deleteSelected.type='button';deleteSelected.className='smallbtn';deleteSelected.innerHTML='<svg viewBox="0 0 24 24" width="25" height="25" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 6h18M8 6V4h8v2m3 0-1 14H6L5 6m5 4v7m4-7v7"/></svg>';deleteSelected.title='Delete checked ingredients';deleteSelected.setAttribute('aria-label','Delete checked ingredients');deleteSelected.onclick=async()=>{const chosen=checks.filter(x=>x.cb.checked).map(x=>x.line);if(!chosen.length){await showAppMessage('Select ingredients to delete first.');return}if(!await appDialog('Delete '+chosen.length+' selected ingredient'+(chosen.length===1?'':'s')+' from this recipe?',null,'yesno')||!overlay.isConnected)return;const remove=new Set(chosen.map(ingredientKey));meal.ingredients=meal.ingredients.filter(line=>!remove.has(ingredientKey(line)));selectedByMeal[key]=checks.filter(x=>x.cb.checked&&!remove.has(ingredientKey(x.line))).map(x=>x.line);renderIngredientRows()};
  const cancel=document.createElement('button');cancel.className='smallbtn';cancel.innerHTML='<svg viewBox="0 0 24 24" width="25" height="25" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M18 6 6 18M6 6l12 12"/></svg>';cancel.title='Cancel';cancel.setAttribute('aria-label','Cancel');
  const save=document.createElement('button');save.className='smallbtn';save.innerHTML='<svg viewBox="0 0 24 24" width="25" height="25" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12l4 4L19 6"/></svg>';save.title='Save';save.setAttribute('aria-label','Save');save.onclick=()=>{{const before=JSON.parse(captureState()),prior=JSON.parse(localStorage.getItem('mealRotationSelectedIngredientsV1')||'{}');before.bulkRecipeUndoSelections=Object.fromEntries([meal,...mealLinkedCopies(meal)].filter(m=>Object.hasOwn(prior,String(m.id))).map(m=>[String(m.id),prior[String(m.id)]]));snapshot(JSON.stringify(before))}preserveGroceryCheckStates(groceryBefore);meal.ingredients=(Array.isArray(meal.ingredients)?meal.ingredients:[]).map(x=>String(x).trim()).filter(Boolean);const checkedLines=checks.filter(x=>x.cb.checked).map(x=>x.line);const previousSelections=new Set(originalSelected.map(ingredientKey));checkedLines.forEach(line=>{if(!previousSelections.has(ingredientKey(line))||manualReselections.has(ingredientKey(line)))checkedIngredients.delete(ingredientKey(line))});selectedByMeal[key]=checkedLines;for(const sibling of mealLinkedCopies(meal))selectedByMeal[String(sibling.id)]=[...checkedLines];meal.url=pendingRecipeUrl;meal.ingredientImportUrl=pendingIngredientImportUrl;fillMissingRecipeContent(meal,pendingRecipeDetails);assignSharedRecipeFields(meal,sharedRecipeChanges(originalRecipeRecord,meal));renamedIngredients.forEach(({from,to})=>{const oldKey=from.toLowerCase().replace(/\s+/g,' ').trim(),newKey=to.toLowerCase().replace(/\s+/g,' ').trim();if(checkedIngredients.has(oldKey))checkedIngredients.add(newKey)});for(const copy of [meal,...mealLinkedCopies(meal)]){const real=meals.find(m=>String(m.id)===String(copy.id));if(real)real.groceriesChosenCount=meal.ingredients.length}/* v601: remembers how many ingredients the groceries were chosen for */try{localStorage.setItem('mealRotationSelectedIngredientsV1',JSON.stringify(selectedByMeal));stampGroceryWeekChoice(meal);/* O17 */localStorage.setItem('mealRotationCheckedIngredientsV1',JSON.stringify([...checkedIngredients]));localStorage.setItem('mealRotationDataV1',JSON.stringify({cats,active,meals}))}catch(e){}renamedIngredients.forEach(({from,to})=>sharedRecipeMembers(meal).forEach(peer=>renameGrocerySourceChecks(peer,from,to)));uncheckGrocerySourceLines(meal,checkedLines.filter(line=>!previousSelections.has(ingredientKey(line))||manualReselections.has(ingredientKey(line))));saveGroceryOccurrenceChecks();persist();overlay.remove();renderList();if(pendingRecipeDetails?.recipeImportReferences?.length)recipeImportNotice('Related recipe references were found. No new links have been selected.',[meal])};{const commit=save.onclick;save.onclick=()=>{const renames=[...shoppingRenames];{const hidden=hiddenShoppingLines();for(const k of Object.keys(hidden))if(k.startsWith(String(meal.id)+'|'))delete hidden[k];for(const k of hiddenStaged)hidden[k]=true;saveHiddenShoppingLines(hidden)}commit();if(!renames.length)return;try{const records=groceryTextOverrides();let missing=0;const pendingNames=pendingShoppingNames();for(const [rline,text]of renames){const sources=shoppingSources(rline),pendingKey=pendingShoppingNameKey(meal,rline);if(!sources.length){if(pendingKey)pendingNames[pendingKey]={text,multiplier:1};missing++;continue}if(pendingKey)delete pendingNames[pendingKey];const base=sources[0].multiplier||1;for(const source of sources)records[JSON.stringify([source.id])]={text,multiplier:base}}savePendingShoppingNames(pendingNames);localStorage.setItem(GROCERY_TEXT_OVERRIDES_KEY,JSON.stringify(records));renderList()}catch(e){showAppMessage('Shopping names could not be saved: '+e.message)}}}
  if(options.regularsMove){const commit=save.onclick;save.onclick=()=>{commit();resolveDone(true)}}
  // One-time meals keep their ingredients in the week schedule, so the chosen list is saved there too.
  if(oneTime){const commit=save.onclick;save.onclick=()=>{const ingredients=(Array.isArray(meal.ingredients)?meal.ingredients:[]).map(x=>String(x).trim()).filter(Boolean),details={...meal,ingredients};commit();withSchedulingPlan(activePlanId,()=>saveOneTimeMeal(oneTime.day,oneTime.cat==='@day'?null:oneTime.cat,meal.name,ingredients,meal.id,details))}}
  let closeConfirmationOpen=false;
  async function requestClose(){if(options.regularsMove){overlay.remove();resolveDone(false);return}const currentIngredients=(Array.isArray(meal.ingredients)?meal.ingredients:[]).map(x=>String(x).trim()).filter(Boolean);const currentSelected=checks.filter(x=>x.cb.checked).map(x=>x.line);const ingredientsChanged=JSON.stringify(currentIngredients)!==JSON.stringify(originalIngredients)||pendingRecipeUrl!==String(meal.url||'')||pendingIngredientImportUrl!==String(meal.ingredientImportUrl||'')||!!pendingRecipeDetails||shoppingRenames.size>0||renamedIngredients.length>0;const selectionsChanged=JSON.stringify([...new Set(currentSelected)].sort())!==JSON.stringify([...new Set(originalSelected)].filter(x=>currentIngredients.includes(x)&&!groceryNonIngredientLine(x)).sort());if(!ingredientsChanged&&!selectionsChanged){overlay.remove();return}if(closeConfirmationOpen)return;closeConfirmationOpen=true;try{const shouldSave=await appDialog('Save changes before closing?',null,'yesno');if(!overlay.isConnected)return;if(shouldSave){save.click()}else{meal.ingredients=[...originalIngredients];selectedByMeal[key]=[...originalSelected];overlay.remove()}}finally{closeConfirmationOpen=false}}
  cancel.onclick=requestClose;trackGroupPopup(overlay,requestClose);
  [triAll,deleteSelected,cancel,save].forEach(btn=>{btn.style.cssText='border:0;background:transparent;color:inherit;min-width:44px;min-height:44px;display:inline-flex;align-items:center;justify-content:center;padding:7px;cursor:pointer'});actions.append(triAll,save,cancel);actions.style.cssText='display:grid;grid-template-columns:repeat(3,minmax(0,1fr));justify-items:center;align-items:center;margin-top:14px;width:100%;flex:0 0 auto';/* v698: three equal columns, like One-time add */
  // Batch 2: importing stays in Edit recipe; this dialog only chooses what to shop for.
  const movedBanner=options.regularsMove?document.createElement('div'):null;if(movedBanner){movedBanner.className='regulars-moved-banner';movedBanner.setAttribute('role','status');movedBanner.textContent='✓ '+(meal.name||'Recipe')+' put in rotation';box.append(movedBanner)}
  {/* v624: a typed but un-added ingredient is not lost when the check mark is tapped */const commit=save.onclick;save.onclick=async function(event){if(input.value.trim()&&overlay.isConnected){const keep=await askAddTypedIngredient(input.value.trim());if(keep===null)return;if(keep)addIngredient();else input.value=''}return commit?.call(this,event)}}
  const purpose=document.createElement('p');purpose.className='muted grocery-purpose-note';purpose.textContent=typeof ingredientMasterActive==='function'&&ingredientMasterActive()?'Changes here are for this week only. The next time '+(String(meal.name||'').trim()||'this meal')+' is scheduled, your master grocery list decides again.':'Select which ingredients to automatically add to your shopping list whenever '+(String(meal.name||'').trim()||'this meal')+' is scheduled.';/* O17 */if(oneTime||meal.temporaryMeal)purpose.style.display='none';/* v651: a one-time meal never comes back */
  const saveNote=document.createElement('small');saveNote.className='muted grocery-save-note';saveNote.textContent='Recipe and grocery edits save separately.';/* v623: moved here from the side view */if(oneTime||meal.temporaryMeal)saveNote.style.display='none';/* v650: a one-time meal has no recipe */
  masterHint=document.createElement('p');masterHint.className='muted grocery-master-hint';masterHint.hidden=true;{const mt=document.createElement('span');mt.className='grocery-master-text';mt.textContent='Tap the master list button to turn this item on or off in your master grocery list.';masterHint.append(mt)}
  box.append(title,purpose,saveNote,intro,list,masterHint,addRow,actions);overlay.append(box);dismissibleTip(box,purpose,'edit-groceries-purpose',[saveNote]);dismissibleTip(box,masterHint,'edit-groceries-master-hint',[],()=>syncMasterHint());syncMasterHint();
  const chooserOpenedAt=Date.now();
  overlay.addEventListener('click',e=>{
    // Ignore the synthetic click generated when the finger that opened this
    // popup lifts. Otherwise the popup closes immediately on Android.
    if(e.target===overlay&&Date.now()-chooserOpenedAt>650)requestClose();
  });
  /* O5 (v777, held keyboard fix from v651): the dialog fits above the keyboard, so check and X stay reachable while typing (Add an ingredient, renames) */
  const fitKeyboard=()=>{const view=window.visualViewport;if(!view)return;if(!overlay.isConnected){view.removeEventListener('resize',fitKeyboard);view.removeEventListener('scroll',fitKeyboard);return}overlay.style.top=view.offsetTop+'px';overlay.style.bottom='auto';overlay.style.height=view.height+'px';box.style.maxHeight=Math.min(innerHeight*.8,Math.max(120,view.height-32))+'px'};
  window.visualViewport?.addEventListener('resize',fitKeyboard);window.visualViewport?.addEventListener('scroll',fitKeyboard);
  document.body.append(overlay);fitKeyboard();return done;
}
function renderTopGroceries(list){
  const section=document.createElement('div');section.className='top-groceries';section.style.cssText='margin-top:24px;border-top:2px solid #bbb;padding-top:10px';
  const head=document.createElement('button');head.type='button';head.className='smallbtn';head.style.cssText='width:100%;display:flex;align-items:center;justify-content:space-between;font-size:18px;font-weight:400;padding:10px 12px;text-align:left';
  const body=document.createElement('div');body.style.marginTop='8px';
  const chosen=[];cats.forEach(c=>{const count=getTopCount(c);if(count>0)chosen.push(...meals.filter(m=>m.cat===c&&m.rotation).slice(0,count))});
  let selectedByMeal={};try{selectedByMeal=JSON.parse(localStorage.getItem('mealRotationSelectedIngredientsV1')||'{}')}catch(e){}const ingredients=[];chosen.forEach(m=>{const mealKey=String(m.id);if(!Object.prototype.hasOwnProperty.call(selectedByMeal,mealKey)||!Array.isArray(selectedByMeal[mealKey]))return;const selectedSet=new Set(selectedByMeal[mealKey]);(Array.isArray(m.ingredients)?m.ingredients:[]).forEach(line=>{const clean=String(line).trim();if(clean&&selectedSet.has(clean))ingredients.push({line:clean,meal:m.name||'Untitled meal'})})});
  const groups=new Map();ingredients.forEach(item=>{const key=item.line.toLowerCase().replace(/\s+/g,' ').trim();if(!groups.has(key))groups.set(key,{line:item.line,meals:[]});groups.get(key).meals.push(item.meal)});
  const collapsed=localStorage.getItem('mealRotationGroceriesCollapsedV1')==='true';
  head.innerHTML='<span>Groceries</span><span aria-hidden="true">'+(collapsed?'＋':'−')+'</span>'; head.setAttribute('aria-expanded',String(!collapsed));body.classList.toggle('hidden',collapsed);head.onclick=()=>{const hide=!body.classList.contains('hidden');body.classList.toggle('hidden',hide);localStorage.setItem('mealRotationGroceriesCollapsedV1',String(hide));head.setAttribute('aria-expanded',String(!hide));head.lastElementChild.textContent=hide?'＋':'−'};section.append(head,body);
  let hideSelected=localStorage.getItem('mealRotationHideCheckedGroceriesV1')==='true';
  if(!groups.size){const p=document.createElement('p');p.className='muted';p.textContent='No groceries selected.';body.append(p)}else{
    groups.forEach((g,key)=>{if(hideSelected&&checkedIngredients.has(key))return;const row=document.createElement('label');row.className='shopmeal';row.style.cssText='display:flex;gap:10px;align-items:flex-start;padding:7px 2px;border-bottom:1px solid #eee';const cb=document.createElement('input');cb.type='checkbox';cb.checked=checkedIngredients.has(key);cb.onchange=()=>{snapshot();if(cb.checked)checkedIngredients.add(key);else checkedIngredients.delete(key);try{localStorage.setItem('mealRotationCheckedIngredientsV1',JSON.stringify([...checkedIngredients]))}catch(e){}renderList()};const text=document.createElement('span');text.textContent=g.line;text.style.cursor='pointer';text.title='Tap to see which recipes use this ingredient';text.onclick=e=>{e.preventDefault();e.stopPropagation();alert('Used in these top recipes:\n'+[...new Set(g.meals)].join('\n'))};row.append(cb,text);body.append(row)});
  }
  const controls=document.createElement('div');controls.style.cssText='display:flex;gap:14px;flex-wrap:wrap;justify-content:flex-end;margin:14px 2px 4px;font-size:12px;color:#666';
  const makeTextLink=(label,action)=>{const link=document.createElement('button');link.type='button';link.title=label;link.setAttribute('aria-label',label);link.innerHTML=label==='Select all'?'<svg viewBox="0 0 24 24" width="25" height="25" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="18" height="18" rx="3"/><path d="m7 12 3 3 7-7"/></svg>':label==='Deselect all'?'<svg viewBox="0 0 24 24" width="25" height="25" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="18" height="18" rx="3"/><path d="M7 12h10"/></svg>':label;link.style.cssText='cursor:pointer;border:0;background:transparent;color:#555;padding:4px;display:flex;align-items:center;justify-content:center';link.onclick=action;controls.append(link);return link};
  const selAllLink=makeTextLink('Select all',()=>{snapshot();groups.forEach((g,key)=>checkedIngredients.add(key));try{localStorage.setItem('mealRotationCheckedIngredientsV1',JSON.stringify([...checkedIngredients]))}catch(e){}renderList()});
  const selNoneLink=makeTextLink('Deselect all',()=>{snapshot();groups.forEach((g,key)=>checkedIngredients.delete(key));try{localStorage.setItem('mealRotationCheckedIngredientsV1',JSON.stringify([...checkedIngredients]))}catch(e){}renderList()});
  {const entries=[...groups.entries()],isOn=([k,g])=>typeof groceryItemChecked==='function'?groceryItemChecked(k,g):checkedIngredients.has(k);setSelectAllDisabled(selAllLink,!entries.length||entries.every(isOn));setSelectAllDisabled(selNoneLink,!entries.length||!entries.some(isOn))}
  makeTextLink(hideSelected?'Show selected':'Hide selected',()=>{hideSelected=!hideSelected;localStorage.setItem('mealRotationHideCheckedGroceriesV1',String(hideSelected));renderList()});
  const undoLink=document.createElement('span');undoLink.textContent='Undo';undoLink.style.cssText='cursor:pointer;text-decoration:none'+(groceryUndo?'':' ;opacity:.45;pointer-events:none');undoLink.onclick=()=>{if(!history.length)return;const target=JSON.parse(history.pop());redoHistory.push(captureHistoryCounterpart(target));restoreState(target)};controls.append(undoLink);body.append(controls);
  list.append(section);
}
// Ingredient import: read a public recipe page, preferring Recipe JSON-LD when available.
// Browsers cannot read many recipe sites directly because of CORS, so use public
// page-reading fallbacks. No API key, account data, or saved meals are transmitted.
// Some recipe page readers return Markdown task lists ("- [x] 1 cup flour").
// The checkbox is a website control, not part of the ingredient or quantity.
function removeIngredientListMarker(value){
  let line=String(value??'').trim();
  // Remove bullet + checklist, or a standalone checkbox, including checked and unchecked items.
  line=line.replace(/^(?:[-*+•–—]\s*)?(?:\[\s*(?:[xX✓✔]?)\s*\]|[☐☑☒✅✔✓])\s*/u,'');
  // Some structured recipe formats keep just the list bullet.
  line=line.replace(/^[-*+•–—]\s+(?=\S)/u,'');
  return line.trim();
}
// v567: imports drop price notes such as Budget Bytes' "($0.27)".
function stripIngredientPriceNote(line){return String(line??'').replace(/^[\s\u2610\u25a2\u25a1\u25fb\u25fd\u2751\u2752\u2611\u2713\u2714]+/,'')/* v575: drop checkbox characters copied from recipe sites */.replace(/\s*\(\s*(?:about\s+|approx\.?\s+|~\s*)?[$£€]\s*\d+(?:[.,]\d+)?\s*\*?\s*(?:each|ea\.?)?\s*\)/gi,'').replace(/\s{2,}/g,' ').trim()}
function ingredientLine(value){
  if(value&&typeof value==='object'){
    if(typeof value.text==='string')value=value.text;
    else if(typeof value.name==='string')value=[value.value,value.unitText||value.unitCode,value.name].filter(x=>x!==undefined&&x!==null&&String(x).trim()).join(' ');
    else if(value.item)value=value.item;
    else return '';
  }
  return compactIngredientFractions(String(value??'').replace(/<[^>]*>/g,'').replace(/\u00a0/g,' ').replace(/\s+/g,' ').trim());
}
// Format imported recipe quantities with compact Unicode fractions.
// Only change standalone quantity tokens; leave URLs, dates and ingredient names intact.
function uniqueIngredientLines(lines,limit=120){
  const seen=new Set();return lines.map(ingredientLine).filter(line=>{const k=line.toLowerCase();if(!line||seen.has(k))return false;seen.add(k);return true}).slice(0,limit);
}
function recipeIngredientsFromObject(obj){
  const recipes=[];const visited=new Set();
  function visit(value,depth=0){
    if(!value||typeof value!=='object'||depth>12||visited.has(value))return;
    visited.add(value);
    if(Array.isArray(value)){value.forEach(x=>visit(x,depth+1));return}
    const type=value['@type'];
    if((typeof type==='string'&&/(?:^|[:/])Recipe$/i.test(type))||(Array.isArray(type)&&type.some(x=>/(?:^|[:/])Recipe$/i.test(String(x))))){recipes.push(value)}
    for(const [k,v] of Object.entries(value))if(v&&typeof v==='object'&&['@graph','mainEntity','mainEntityOfPage','item','itemListElement','subjectOf','about','recipe'].includes(k))visit(v,depth+1);
  }
  visit(obj);
  for(const recipe of recipes){
    let raw=recipe.recipeIngredient??recipe.ingredients;
    if(raw&&typeof raw==='object'&&!Array.isArray(raw)&&Array.isArray(raw.itemListElement))raw=raw.itemListElement;
    const values=Array.isArray(raw)?raw:typeof raw==='string'?raw.split(/\r?\n/):raw?[raw]:[];
    const lines=uniqueIngredientLines(values);
    if(lines.length)return lines;
  }
  return [];
}
function recipeIngredientsFromMarkup(html){
  const doc=new DOMParser().parseFromString(html,'text/html');
  const jsonNodes=[...doc.querySelectorAll('script[type="application/ld+json"]')];
  for(const node of jsonNodes){
    try{const ingredients=recipeIngredientsFromObject(JSON.parse(node.textContent.trim()));if(ingredients.length)return ingredients}catch(e){}
  }
  const semantic=[...doc.querySelectorAll('[itemprop="recipeIngredient"], [itemprop="ingredients"]')];
  const semanticLines=uniqueIngredientLines(semantic.map(el=>el.getAttribute('content')||el.textContent));
  if(semanticLines.length)return semanticLines;
  const selectors=['[data-ingredient-name]','[data-testid="ingredient-list"] li','[class*="ingredient-list"] li','[class*="ingredients-list"] li','[class*="recipe-ingredient"] li','li[class*="ingredient"]','[class*="wprm-recipe-ingredient"]'];
  for(const selector of selectors){
    const nodes=[...doc.querySelectorAll(selector)];
    const lines=uniqueIngredientLines(nodes.map(el=>el.getAttribute('data-ingredient-name')||el.textContent));
    if(lines.length>=2)return lines;
  }
  return [];
}
// v432: strict reading first; if it finds nothing, the pre-v431 looser reading (result marked .loose = doubtful).
function recipeIngredientsFromMarkdown(markdown,loose=false){
  const source=String(markdown).split(/\r?\n/).slice(0,12000);
  let best=[];
  for(let i=0;i<source.length;i++){
    const heading=source[i].trim().replace(/^#{1,6}\s*/, '').replace(/\*\*/g,'').replace(/:$/,'').trim();
    // v431: also the recipe-card heading with its unit/scale buttons ('Ingredients US Customary Metric 1x 2x').
    if(!/^ingredients(?:\s+for\s+.{1,50}|\s+(?:us\s*customary|metric).*|\s+[\d.]+x\b.*)?$/i.test(heading))continue;
    const candidates=[];let seenItem=false;const startLevel=(source[i].trim().match(/^#{1,6}(?=\s)/)||[''])[0].length||7;
    for(let j=i+1;j<Math.min(source.length,i+135);j++){
      const line=source[j].trim(),level=(line.match(/^(#{1,6})\s/)||[,''])[1].length;
      // v431: a heading at the same or a higher level is the next section, even before any item.
      if(level&&(seenItem||!loose&&level<=startLevel))break;
      if(recipeTextJunkLine(line))continue;
      if(/^(?:directions|instructions|method|steps|preparation|nutrition|notes|equipment|reviews|you(?:'|’)ll need|how to make|print recipe|related recipes)\b/i.test(line.replace(/^#{1,6}\s*/,''))&&seenItem)break;
      // v435: a bare section heading ('Instructions', 'Method:') ends the list even before any item.
      if(/^(?:directions|instructions|method|steps|preparation|cooking instructions)\s*:?$/i.test(line.replace(/^#{1,6}\s*/,'').replace(/\*\*/g,'').trim()))break;
      if(!line){if(seenItem&&source.slice(j+1,j+4).every(x=>!x.trim()))break;continue}
      if(/^\*\*[\d./¼½¾⅓⅔⅛⅜⅝⅞]+\*\*\s+\S/.test(line)){candidates.push(line.replace(/\*\*/g,''));seenItem=true}
      else if(/^[-*+]\s+/.test(line)||/^\d+[.)]\s+/.test(line)){
        const item=line.replace(/^(?:[-*+]\s+|\d+[.)]\s+)/,'').replace(/^\[[ xX]\]\s*/, '').replace(/\*\*/g,'').replace(/\[([^\]]+)\]\([^)]*\)/g,'$1').trim();
        if(item&&!/^(?:image|video|pin it|save|print)$/i.test(item)){candidates.push(item);seenItem=true}
      }else if((seenItem||line.split(/\s+/).length<=12&&/^[\d¼½¾⅓⅔⅛⅜⅝⅞]/.test(line))&&/^\s*(?:[-–]|[0-9]|[¼½¾⅓⅔⅛⅜⅝⅞]|\d+\s*(?:cup|tbsp|tsp|oz|lb|g|ml|clove|pinch))/.test(line)&&!/^\d+\.\s+(?:preheat|heat|stir|mix|bake|cook|place)\b/i.test(line)){
        // v435: a plain amount line ('2 cups rice') may also start the list (pasted text, photos).
        candidates.push(line.replace(/^[-–]\s*/,''));seenItem=true;
      }else if(seenItem&&/^(?:\w+[\s'-]*){1,6}:$/.test(line)){continue}
      else if(seenItem)break;
    }
    const lines=uniqueIngredientLines(candidates),score=list=>list.filter(x=>/^(?:[\d¼½¾⅓⅔⅛⅜⅝⅞]|(?:a|an|one|two|three|half)\s)/i.test(x)).length*1000+list.length;
    if(loose?lines.length>best.length:score(lines)>score(best))best=lines;
  }
  if(best.length>=2)return best;
  if(loose)return [];
  const fallback=recipeIngredientsFromMarkdown(markdown,true);if(fallback.length)fallback.loose=true;return fallback;
}
function extractRecipeIngredients(payload){
  const value=String(payload||'').trim();if(!value)return [];
  if(value[0]==='{'||value[0]==='['){
    try{const obj=JSON.parse(value);const direct=recipeIngredientsFromObject(obj);if(direct.length)return direct;
      if(typeof obj?.data?.content==='string')return extractRecipeIngredients(obj.data.content);
      if(typeof obj?.contents==='string')return extractRecipeIngredients(obj.contents);
      if(typeof obj?.content==='string')return extractRecipeIngredients(obj.content);
    }catch(e){}
  }
  if(/<!doctype|<html|application\/ld\+json|itemprop=|class=["'][^"']*ingredient/i.test(value)){
    const lines=recipeIngredientsFromMarkup(value);if(lines.length)return lines;
  }
  return recipeIngredientsFromMarkdown(value);
}
// v431/v432: say so when a website import may be wrong or incomplete (shown after the import, never blocks it).
// Only for a plain-text read that looks doubtful (looser fallback, no steps, or ingredients mostly without amounts).
function websiteImportWarning(lines){
 if((lines?.textOnly||lines?.recipeDetails?.textOnly)&&(lines?.doubtful||lines?.recipeDetails?.doubtful))return 'This website could only be partly read, so the ingredients or steps may be wrong or missing. Please check them before saving.';
 if(lines?.recipeDetails?.instructionWarning)return 'Ingredients were found, but the steps could not be read reliably. Please check them, or add the steps yourself.';
 return '';
}
// v435: a likely recipe name from photo text - the first short line that is not an amount or a section heading.
function recipeTextTitleGuess(text){
  for(const raw of String(text||'').split(/\r?\n/).slice(0,8)){
    const line=raw.replace(/^#{1,6}\s*/,'').replace(/\*\*/g,'').trim();
    if(!line||/^[\d¼½¾⅓⅔⅛⅜⅝⅞]/.test(line)||/:$/.test(line)||/^(?:ingredients|instructions|directions|method|steps|notes|serves|servings|yield|prep|cook|total)\b/i.test(line))continue;
    const words=line.split(/\s+/).length;if(words>=1&&words<=9&&line.length<=70)return line;
  }
  return '';
}
async function importIngredientsFromWebsite(value,externalSignal,expectedName=''){
 let parsed;try{parsed=new URL(value)}catch(e){throw Error('Enter a valid recipe URL to import ingredients.')}
 if(!['http:','https:'].includes(parsed.protocol))throw Error('Enter a valid website URL.');
 const address=parsed.href,readers=['https://recipe-reader.elisabethball19.workers.dev/?url='+encodeURIComponent(address),'https://r.jina.ai/'+address];
 // v436: readers get 25 s (large pages through r.jina.ai can take longer than 14 s); failures keep a short reason.
 const failure=(message,reason)=>{const error=Error(message);error.importReason=reason;return error};
 const reasonOf=error=>externalSignal?.aborted?'cancelled':error?.importReason||(error?.name==='AbortError'?'took too long':error instanceof TypeError?'blocked or could not connect':'could not be read');
 async function request(endpoint,limit=25000){
  const controller=new AbortController(),abort=()=>controller.abort();if(externalSignal?.aborted)controller.abort();externalSignal?.addEventListener('abort',abort,{once:true});const timer=setTimeout(abort,limit);
  try{
   const response=await fetch(endpoint,{signal:controller.signal,credentials:'omit'});if(!response.ok)throw failure('The recipe website could not be read.','error '+response.status);const raw=recipeReaderTidy(await response.text());if(raw.length>2500000)throw failure('Recipe page too large.','page too large');
   const details=extractCompleteRecipe(raw,address,expectedName);if(details?.ingredients?.length)details.ingredients=details.ingredients.flatMap(line=>splitImportedIngredientLine(stripIngredientPriceNote(line)));const ingredients=details?.ingredients?.length?uniqueIngredientLines(details.ingredients,Infinity):extractRecipeIngredients(raw).flatMap(line=>splitImportedIngredientLine(stripIngredientPriceNote(line)));
   if(!ingredients.length&&!details?.instructions?.some(block=>block.type==='step'))throw failure('No supported recipe details found.','no recipe found');
   ingredients.recipeDetails=details;ingredients.textOnly=!!details?.textOnly||!details&&!/<(?:!doctype|html|body)\b/i.test(raw.slice(0,20000));
   ingredients.doubtful=!!details?.doubtful||!details&&ingredients.textOnly;return ingredients;
  }finally{clearTimeout(timer);externalSignal?.removeEventListener('abort',abort)}
 }
 const complete=result=>result?.length&&result?.recipeDetails?.instructions?.some(block=>block.type==='step');let partial=null;
 let directReason='not tried';
 if(parsed.protocol==='https:'){try{const result=await request(address,4500);if(complete(result))return result;partial=result;directReason='partly read'}catch(e){if(externalSignal?.aborted)throw e;directReason=reasonOf(e)}}
 if(externalSignal?.aborted)throw Error('Recipe import cancelled.');
 const results=await Promise.allSettled(readers.map(endpoint=>request(endpoint)));
 if(externalSignal?.aborted)throw Error('Recipe import cancelled.');
 const successes=results.filter(result=>result.status==='fulfilled').map(result=>result.value);
 const best=successes.find(result=>complete(result)&&!result.textOnly)||(partial&&!partial.textOnly&&partial.length?partial:null)||successes.find(complete)||partial||successes[0];
 if(!best){const reasons=results.map(result=>result.status==='fulfilled'?'read':reasonOf(result.reason));throw Error('Recipe details could not be imported from this website. Your saved recipe is unchanged; you can add instructions manually. (Website: '+directReason+'; reader 1: '+reasons[0]+'; reader 2: '+reasons[1]+'.)')}
 if(!best.length&&partial?.length){const details={...best.recipeDetails,ingredients:[...partial]};const combined=[...partial];combined.recipeDetails=details;combined.textOnly=!!(best.textOnly||partial.textOnly);combined.doubtful=!!(best.doubtful||partial.doubtful);return combined}
 if(!complete(best)&&best.recipeDetails)best.recipeDetails.instructionWarning='Ingredients were retrieved, but reliable cooking instructions were unavailable. Retry from the saved URL or add them manually.';
 return best;
}
function showImportProgressDialog(message="Importing ingredients from website…"){
  const controller=new AbortController();
  let resolveCancel;
  const cancelled=new Promise(resolve=>{resolveCancel=()=>resolve({cancelled:true})});
  const overlay=document.createElement('div');
  // v432: above the Import recipes dialog (36000) so the Settings website import shows it too.
  overlay.style.cssText='position:fixed;inset:0;z-index:36500;background:#0008;display:flex;align-items:center;justify-content:center;padding:18px';
  const panel=document.createElement('div');
  panel.setAttribute('role','dialog');panel.setAttribute('aria-modal','true');panel.setAttribute('aria-label','Import ingredients');
  panel.style.cssText='background:#fff;color:#242424;border-radius:16px;padding:22px;width:100%;max-width:480px;box-shadow:0 12px 36px #0003';
  const heading=document.createElement('div');
  heading.textContent=message;
  heading.setAttribute('role','status');heading.style.cssText='font-size:19px;font-weight:600;margin-bottom:18px';
  const actions=document.createElement('div');actions.style.cssText='display:flex;gap:12px;justify-content:center';
  const cancel=document.createElement('button');cancel.type='button';cancel.className='smallbtn';
  cancel.title='Cancel import';cancel.setAttribute('aria-label','Cancel ingredient import');
  cancel.style.cssText='min-width:56px;min-height:46px;display:grid;place-items:center;padding:9px 14px';
  cancel.innerHTML='<svg viewBox="0 0 24 24" width="25" height="25" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M18 6 6 18M6 6l12 12"/></svg>';
  const stop=()=>{resolveCancel();controller.abort();overlay.remove()};
  cancel.onclick=stop;
  const onKey=e=>{if(e.key==='Escape'){e.preventDefault();stop()}};
  overlay.addEventListener('keydown',onKey);
  actions.append(cancel);panel.append(heading,actions);overlay.append(panel);document.body.append(overlay);
  cancel.focus({preventScroll:true});
  return {signal:controller.signal,cancelled,abort:()=>controller.abort(),close:()=>overlay.remove()};
}
function showAppMessage(message){
  return new Promise(resolve=>{
    const overlay=document.createElement('div');
    overlay.style.cssText='position:fixed;inset:0;z-index:13021;background:#0008;display:flex;align-items:center;justify-content:center;padding:18px';
    const panel=document.createElement('div');panel.setAttribute('role','alertdialog');panel.setAttribute('aria-modal','true');
    panel.style.cssText='background:#fff;color:#242424;border-radius:16px;padding:22px;width:100%;max-width:480px;box-shadow:0 12px 36px #0003';
    const heading=document.createElement('div');heading.textContent=message;
    heading.style.cssText='font-size:19px;font-weight:600;margin-bottom:18px';
    const actions=document.createElement('div');actions.style.cssText='display:flex;gap:12px;justify-content:center';
    const ok=document.createElement('button');ok.type='button';ok.className='smallbtn';ok.textContent='OK';
    ok.style.cssText='min-width:100px;padding:11px 20px';
    ok.onclick=()=>{overlay.remove();resolve()};
    actions.append(ok);panel.append(heading,actions);overlay.append(panel);if(recipeViewer)overlay.style.zIndex='31000';if(document.querySelector('.recipe-bulk-dialog'))overlay.style.zIndex='37000';document.body.append(overlay);
    ok.focus({preventScroll:true});
  });
}
// Load photo text recognition only when the user chooses a photo/camera.
let ingredientOcrLoader=null;
function getIngredientOcr(){
  if(window.Tesseract)return Promise.resolve(window.Tesseract);
  if(!ingredientOcrLoader){
    ingredientOcrLoader=new Promise((resolve,reject)=>{
      const script=document.createElement('script');script.async=true;
      script.src='https://cdn.jsdelivr.net/npm/tesseract.js@5.1.1/dist/tesseract.min.js';
      let finished=false;
      const settle=(error)=>{
        if(finished)return;
        finished=true;clearTimeout(timeout);
        if(error){script.remove();reject(error)}
        else resolve(window.Tesseract);
      };
      const timeout=setTimeout(()=>settle(Error('Photo text reader could not load. Check your connection and try again.')),25000);
      script.onload=()=>settle(window.Tesseract?null:Error('Photo reader unavailable.'));
      script.onerror=()=>settle(Error('Could not load the photo text reader. Check your internet connection.'));
      document.head.append(script);
    }).catch(e=>{ingredientOcrLoader=null;throw e});
  }
  return ingredientOcrLoader;
}
// Quickly recognize nearly uniform photographs without starting OCR. This
// avoids spending minutes trying to read an image with no visible writing.
async function ingredientPhotoIsBlank(file){
  if(typeof createImageBitmap!=='function')return false;
  let bitmap;
  try{
    bitmap=await createImageBitmap(file,{resizeWidth:80,resizeHeight:80,resizeQuality:'low'});
    const canvas=document.createElement('canvas');canvas.width=80;canvas.height=80;
    const ctx=canvas.getContext('2d',{willReadFrequently:true});if(!ctx)return false;
    ctx.drawImage(bitmap,0,0,80,80);
    const pixels=ctx.getImageData(0,0,80,80).data;
    let sum=0,sumSquares=0,low=255,high=0,count=0;
    for(let i=0;i<pixels.length;i+=4){
      if(pixels[i+3]<24)continue;
      const lum=(pixels[i]*299+pixels[i+1]*587+pixels[i+2]*114)/1000;
      sum+=lum;sumSquares+=lum*lum;low=Math.min(low,lum);high=Math.max(high,lum);count++;
    }
    if(!count)return true;
    const variance=Math.max(0,sumSquares/count-(sum/count)**2);
    return Math.sqrt(variance)<4.5&&high-low<40;
  }catch(e){return false}
  finally{if(bitmap)bitmap.close()}
}
// Light text on a dark app screen is difficult for mobile OCR. Present a
// high-contrast copy to the reader, without modifying or uploading the photo.
async function prepareIngredientPhotoForOcr(file){
  if(typeof createImageBitmap!=='function')return file;
  let bitmap;
  try{
    bitmap=await createImageBitmap(file);
    const w=bitmap.width,h=bitmap.height;
    if(!w||!h)return file;
    const sample=document.createElement('canvas');sample.width=48;sample.height=48;
    const sc=sample.getContext('2d',{willReadFrequently:true});if(!sc)return file;
    sc.drawImage(bitmap,0,0,48,48);
    const data=sc.getImageData(0,0,48,48).data;
    let dark=0,n=0;
    for(let i=0;i<data.length;i+=4){
      if(data[i+3]<50)continue;
      if((data[i]*.299+data[i+1]*.587+data[i+2]*.114)<105)dark++;
      n++;
    }
    if(!n||dark/n<.57)return file; // Keep ordinary paper/photos unchanged.
    const canvas=document.createElement('canvas');
    const scale=Math.min(1.5,1900/Math.max(w,h));
    canvas.width=Math.max(1,Math.round(w*scale));canvas.height=Math.max(1,Math.round(h*scale));
    const ctx=canvas.getContext('2d',{willReadFrequently:true});if(!ctx)return file;
    ctx.drawImage(bitmap,0,0,canvas.width,canvas.height);
    const pixels=ctx.getImageData(0,0,canvas.width,canvas.height);
    for(let i=0;i<pixels.data.length;i+=4){
      const lum=pixels.data[i]*.299+pixels.data[i+1]*.587+pixels.data[i+2]*.114;
      // Ink becomes black, background white. Preserve enough anti-aliasing
      // to read thin characters and fractions.
      const grey=Math.max(0,Math.min(255,255-(lum-65)*2.9));
      pixels.data[i]=pixels.data[i+1]=pixels.data[i+2]=grey;
    }
    ctx.putImageData(pixels,0,0);
    return canvas;
  }catch(e){return file}
  finally{if(bitmap)bitmap.close()}
}
// A dedicated worker can be terminated if OCR is cancelled or times out.
async function recognizeIngredientPhoto(file,signal){
  const ocr=await getIngredientOcr();
  if(signal.aborted)return '';
  const input=await prepareIngredientPhotoForOcr(file);
  if(signal.aborted)return '';
  if(typeof ocr.createWorker!=='function'){
    const result=await ocr.recognize(input,'eng');
    return signal.aborted?'':(result?.data?.text||'');
  }
  let worker=null;
  const stopWorker=()=>{if(worker)Promise.resolve(worker.terminate()).catch(()=>{})};
  signal.addEventListener('abort',stopWorker,{once:true});
  try{
    worker=await ocr.createWorker('eng');
    if(signal.aborted)return '';
    const result=await worker.recognize(input);
    return signal.aborted?'':(result?.data?.text||'');
  }finally{
    signal.removeEventListener('abort',stopWorker);
    stopWorker();
  }
}
function ingredientDialog(title,build){
  const shade=document.createElement('div');
  shade.style.cssText='position:fixed;inset:0;z-index:13025;background:#0008;display:flex;align-items:center;justify-content:center;padding:18px';
  const panel=document.createElement('div');panel.setAttribute('role','dialog');panel.setAttribute('aria-modal','true');
  panel.setAttribute('aria-label',title);panel.style.cssText='background:#fff;color:#242424;border-radius:16px;padding:22px;width:100%;max-width:480px;max-height:85vh;overflow-y:auto;box-shadow:0 12px 36px #0003';
  const heading=document.createElement('div');heading.textContent=title;heading.style.cssText='font-size:19px;font-weight:600;margin-bottom:16px';panel.append(heading);
  const close=()=>shade.remove();build(panel,close);shade.append(panel);document.body.append(shade);
  fitOneTimeMealViewport(shade,panel); // v436: stay above the phone keyboard
  return {close,panel};
}
function ingredientModalButton(label,onClick){
  const b=document.createElement('button');b.type='button';b.className='smallbtn';b.textContent=label;
  b.style.cssText='min-height:44px;padding:10px 14px;font-size:15px';b.onclick=onClick;return b;
}
function selectIngredientImportSource(hasRecipeUrl){
  return new Promise(resolve=>{
    ingredientDialog('Import ingredients from link',(panel,close)=>{
      const controls=document.createElement('div');controls.style.cssText='display:flex;flex-direction:column;gap:10px';
      const choose=(label,value)=>ingredientModalButton(label,()=>{close();resolve(value)});
      const fromRecipe=choose('Import from recipe link','recipe');fromRecipe.disabled=!hasRecipeUrl;
      controls.append(fromRecipe,choose('Use a different link','other'),choose('Cancel',null));
      if(!hasRecipeUrl){const hint=document.createElement('div');hint.className='muted';hint.textContent='No recipe link. Choose an ingredient source.';panel.append(hint)}
      panel.append(controls);
    });
  });
}
function requestIngredientSourceUrl(previous,hasRecipeUrl=true,title='Import ingredients from link'){
  return new Promise(resolve=>{
    ingredientDialog(title,(panel,close)=>{
      const field=document.createElement('input');field.type='url';field.placeholder='https://';field.value=previous||'';
      field.style.cssText='display:block;width:100%;padding:11px;border:1px solid #ccc;border-radius:9px;margin-bottom:15px;font-size:16px';panel.append(field);
      const actions=document.createElement('div');actions.style.cssText='display:flex;gap:10px;justify-content:center';
      const submit=()=>{const url=field.value.trim();try{const parsed=new URL(url);if(!['https:','http:'].includes(parsed.protocol))throw Error()}catch(e){field.setCustomValidity('Enter a valid website link.');field.reportValidity();return}field.setCustomValidity('');close();resolve(url)};
      field.oninput=()=>field.setCustomValidity('');field.onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();submit()}};
      field.enterKeyHint='go';queueMicrotask(()=>field.focus({preventScroll:true})); // v437: ready to type, keyboard opens
      actions.append(ingredientModalButton('Import',submit),ingredientModalButton('Cancel',()=>{close();resolve(null)}));panel.append(actions);
    });
  });
}
function askUseIngredientLinkAsRecipe(){
  return new Promise(resolve=>{
    ingredientDialog('Save recipe link?',(panel,close)=>{
      const question=document.createElement('p');
      question.textContent='Use this as the recipe link?';
      question.style.cssText='font-size:16px;margin:0 0 16px';panel.append(question);
      const actions=document.createElement('div');actions.style.cssText='display:flex;gap:12px;justify-content:center';
      actions.append(
        ingredientModalButton('Yes',()=>{close();resolve(true)}),
        ingredientModalButton('No',()=>{close();resolve(false)})
      );
      panel.append(actions);
    });
  });
}
// Clean photo OCR before asking the user to review it. This runs locally in the browser.
// It deliberately favors omission of uncertain page text over inventing ingredients.
function cleanPhotoIngredientLine(value){
  let line=String(value||'').replace(/[\u00a0\u2000-\u200b]/g,' ').trim();
  // OCR often reads an empty checkbox as "(J", "[]", a bullet or a circled glyph.
  for(let n=0;n<3;n++){
    const cleaned=line.replace(/^(?:(?:\[\s*\]|\(\s*[JjVvUu✓✔]?\s*\)?|[☐☑☒□▢◻◯○✓✔•●])\s*|[-–*]\s+|[|¦]\s*)/u,'').trim();
    if(cleaned===line)break;
    line=cleaned;
  }
  line=line.replace(/^[()\[\]{}]+\s*/,'').trim();
  // Fix common OCR mistakes such as "3Tbsp.unsalted" and "1cup (235ml.)".
  line=line.replace(/^([Il|])\s+(?=(?:cups?|tbsp\.?|tsp\.?|tablespoons?|teaspoons?|lbs?|pounds?|oz\.?|ounces?|eggs?|cloves?)\b)/i,'1 ');
  line=line.replace(/(\d|[¼½¾⅓⅔⅛⅜⅝⅞])(?=[a-z])/gi,'$1 ');
  line=line.replace(/(\d)\s*([¼½¾⅓⅔⅛⅜⅝⅞])/g,'$1 $2');
  line=line.replace(/\b(tbsp|tsp)\.(?=[a-z])/gi,'$1. ');
  line=line.replace(/\b(ml|g|kg|oz|lb)\.(?=[a-z])/gi,'$1. ');
  // Restore word boundaries missed by OCR in ingredient quantities:
  // "1cup(120 g.)" -> "1 cup (120 g.)", including a space after conversions.
  line=line.replace(/([a-z])\s*\((?=\s*\d)/gi,'$1 (');
  line=line.replace(/\)(?=[a-z])/gi,') ');
  // A short, conservative list of common adjacent ingredient words that OCR
  // sometimes merges. Avoid splitting arbitrary valid ingredient names.
  line=line.replace(/\b(kosher|sea|table)(?=salt\b)/gi,'$1 ');
  line=line.replace(/\b(granulated|brown|powdered|caster)(?=sugar\b)/gi,'$1 ');
  line=line.replace(/\b(unsalted|salted)(?=butter\b)/gi,'$1 ');
  line=line.replace(/\b(whole|skim)(?=milk\b)/gi,'$1 ');
  line=line.replace(/\b(black|white)(?=pepper\b)/gi,'$1 ');
  line=line.replace(/\b(baking)(?=(?:powder|soda)\b)/gi,'$1 ');
  line=line.replace(/\b(olive|vegetable|coconut)(?=oil\b)/gi,'$1 ');
  line=line.replace(/\s+([,.])/g,'$1').replace(/([,;])(?=\S)/g,'$1 ');
  line=line.replace(/\s{2,}/g,' ').trim();
  return compactIngredientFractions(line);
}
// Remove instructions about handling/temperature from imported ingredients.
// Keep quantities, ingredient varieties (e.g. unsalted, whole, frozen) and
// shopping-relevant cuts or sizes (e.g. diced, minced, thinly sliced).
// Only automatic imports are cleaned: manually typed/reviewed wording is kept.
function cleanImportedIngredientDescriptors(value){
  let line=removeIngredientListMarker(stripIngredientPriceNote(ingredientLine(value)));
  if(!line)return '';
  const temp='(?:at\\s+|brought\\s+to\\s+)?room[\\s-]+temp(?:erature)?';
  const preparation='(?:'+temp+'|divided(?:\\s+into\\s+\\d+\\s+(?:parts?|portions?|batches?))?|softened|melted|thawed|cooled(?:\\s+slightly)?|chilled|warmed|lightly\\s+beaten|well\\s+beaten|beaten(?:\\s+lightly)?|whisked|peeled|seeded|de-?seeded|cored|stemmed|de-?veined|rinsed|well[\\s-]+drained|un-?drained|drained|washed|sifted|toasted|blanched|well\\s+shaken|shaken|stirred|scrubbed|stems?\\s+removed|spooned\\s+and\\s+leveled|patted\\s+dry|patted\\s+down|brought\\s+to\\s+a\\s+boil|separated)';
  // Parenthetical temperature/prep notes, but not quantity conversions like (235 ml).
  const prepParentheses=new RegExp('\\s*\\(\\s*(?:'+preparation+'|optional|for\\s+(?:serving|garnish|garnishing)|to\\s+taste)\\s*\\)','gi');
  line=line.replace(prepParentheses,'');
  // Strip serving and usage notes at the end without altering the ingredient name.
  line=line.replace(/(?:\s*[,;]?\s*(?:plus\s+(?:more|extra)(?:\s+[^,;]*)?|for\s+(?:serving|garnish(?:ing)?|dusting|greasing|drizzling|topping|brushing)(?:\s+[^,;]*)?|to\s+taste|as\s+needed|if\s+desired|optional))\s*$/i,'');
  const prep=new RegExp('\\b'+preparation+'\\b','gi');
  // First remove unwanted descriptors, preserving adjacent preparation cuts.
  line=line.replace(prep,'');
  // Also remove standalone temperature notes such as ', cold' or ', hot'.
  line=line.replace(/[,;]\s*(?:very\s+)?(?:ice[\s-]*cold|cold|hot|warm|lukewarm|boiling)\s*(?=[,;]|$)/gi,'');
  // Temperature adjectives directly modifying cooking liquids/eggs/butter.
  // Do not alter product descriptions such as "hot sauce" or "frozen peas".
  line=line.replace(/\b(?:ice[\s-]*cold|lukewarm|boiling|very\s+cold|cold|hot|warm)\s+(?=(?:water|milk|eggs?|butter|broth|stock|cream|juice)\b)/gi,'');
  // Clean punctuation left by removed phrases: ", and diced" -> ", diced".
  line=line.replace(/\s+,\s*,/g,',').replace(/,\s*(?:and\s+)?(?=,|;|$)/gi,'');
  line=line.replace(/,\s*and\s+/gi,', ').replace(/\s+and\s*(?=,|;|$)/gi,'');
  line=line.replace(/\s*[,;]\s*[,;]+/g,', ').replace(/\s*[,;]\s*$/,'');
  line=line.replace(/\(\s*(?:(?:and|or)\s*)?\)/gi,'').replace(/\s{2,}/g,' ').replace(/\s+([,;])/g,'$1').replace(/\s*[,;]\s*$/,'').trim();
  return line;
}
function extractPhotoIngredientLines(raw){
  // Only the ingredient section should reach the grocery list. Work on
  // original OCR rows so that wrapped ingredients can be reassembled first.
  const original=String(raw||'').replace(/\r\n?/g,'\n');
  const rows=original.split('\n').map(cleanPhotoIngredientLine).filter(Boolean);
  // OCR can read the icon beside 'Ingredients' as stray letters (e.g. 'ina Ingredients').
  const heading=/^(?:(?:the|[a-z]{1,5})\s+)?ingredients?(?:\s*[:：.]|\s*\([^)]*\))?\s*$/i;
  const headingIndex=rows.findIndex(x=>heading.test(x));
  const candidates=headingIndex<0?rows:rows.slice(headingIndex+1);
  const stop=/^(?:directions?|instructions?|instruct[il1]ons?|method|preparation|steps?|how to (?:make|cook|prepare)|recipe notes?|notes for this recipe|nutrition(?:al)?(?:\s+(?:information|facts|info))?|keep (?:the )?screen awake|shop recipe|shop ingredients|shop the recipe|related recipes|you may also like|comments?|reviews?|rate (?:this|the) recipe|frequently asked questions|advertisement|sponsored|video|watch video|print recipe|recipe card)\b/i;
  const scale=/^(?:\d+\s*[x×]\s*scale\b|(?:scale\s*[:·•-]?\s*)?original(?:\s*(?:size|scale))?$|\d+\s*[x×]\s*(?:original|metric)\b)/i;
  const noise=/^(?:save|print|i made it|made it|share|download|get it on|app store|google play|play store|see all nutrition|see nutritional|jump to recipe|skip to recipe|back to top|search|follow us|sign up|subscribe|log in|login|rating|rate it|cook mode|servings?|yield|author|total time|prep time|cook time|calories|reviews?|view recipe|add to cart|shop|select all|metric|us customary|cost|recipe by|read more|more information)\b/i;
  const section=/^(?:(?:for\s+the\s+)?(?:marinade|sauce|garnish|topping|filling|dough|batter|dry\s+ingredients?|wet\s+ingredients?|optional\s+ingredients?|for\s+serving|for\s+the\s+marinade|for\s+the\s+sauce))\s*:?$/i;
  // Include quantity ranges ("2 - 3 TBSP"), fractions and item counts.
  const qty=/^(?:(?:\d+(?:[.,]\d+)?|\d+\s*\/\s*\d+|[¼½¾⅓⅔⅛⅜⅝⅞])(?:\s*(?:-|–|—|to)\s*(?:\d+(?:[.,]\d+)?|\d+\s*\/\s*\d+|[¼½¾⅓⅔⅛⅜⅝⅞]))?(?:\s+(?:\d+\s*\/\s*\d+|[¼½¾⅓⅔⅛⅜⅝⅞]))?|one|two|three|four|five|six|seven|eight|nine|ten|a|an|pinch|dash|handful)(?:\s+|(?=[a-z]))/i;
  const cookStep=/^(?:(?:\d+\s*[.)]?\s*)?)(?:preheat|pound(?:\s+or\s+mash)?|mash|bake|roast|heat|whisk|stir|combine|mix|add\b|cook|pour|place|set aside|transfer|bring\s+to|boil|simmer|serve|remove|cover|refrigerate|whip|beat|grease|line\s+a|fold|knead|let\s+sit|allow\s+to)\b/i;
  const results=[];
  let ended=false;
  function openParentheses(line){return (line.match(/\(/g)||[]).length>(line.match(/\)/g)||[]).length}
  for(let i=0;i<candidates.length;i++){
    let entry=candidates[i];
    // A numbered instruction is not an amount of an ingredient. Treat it as
    // the start of the method even if OCR missed the Instructions heading.
    if(stop.test(entry)||scale.test(entry)||(/^(?:\d+\s+|\d+\s*[.)]\s*)/.test(entry)&&cookStep.test(entry)&&results.length>=1)){
      ended=true;break;
    }
    if(section.test(entry)||heading.test(entry))continue; // "MARINADE" is a group, not an ingredient.
    if(noise.test(entry)||/https?:\/\/|www\.|@|©|®|\b(?:app store|google play|download|print|rating|stars|subscribe|privacy policy|cookie|affiliate|advertis|copyright|replies)\b/i.test(entry))continue;
    if(/^\d{1,2}:\d{2}\b/.test(entry)||/[#<>]/.test(entry)||/^[^a-zA-Z]*$/.test(entry))continue;
    if(cookStep.test(entry)||/[!?]$/.test(entry))continue;
    // "Optional: 1 tsp cornstarch" is an ingredient, not a heading.
    entry=entry.replace(/^optional\s*[:\-]\s*/i,'').trim();
    if(!entry)continue;
    if(entry.length>190||entry.split(/\s+/).length>29)continue;
    const hasAmount=qty.test(entry);
    const prior=results[results.length-1];
    if(prior){
      // A line may wrap after a hyphen ("bite- / size"), inside alternatives
      // ("coconut aminos / and 1/2 tsp salt"), or inside parentheses.
      const hyphenWrap=/[-‐‑‒–—]$/.test(prior);
      const trailing=/[,;(]$|\b(?:and|or|to|of|at|for|plus|with|a|an|the|thin|bite|finely|roughly|freshly)$/i.test(prior);
      const lead=/^(?:and|or|of|to|with|in|for|size\b|pieces?\b|the\b|\))/i.test(entry);
      if(hyphenWrap||openParentheses(prior)||(!hasAmount&&(trailing||lead))){
        results[results.length-1]=hyphenWrap?prior+entry:prior+' '+entry;
        continue;
      }
    }
    // Even if the title was unreadable, keep a short, quantity-free item
    // embedded among known ingredients, such as 'Lime wedges' or 'Fresh basil'.
    // Do not accept unrelated introductory text before the first ingredients.
    if(!hasAmount&&headingIndex<0){
      const words=entry.split(/\s+/);
      const nearbyIngredient=results.some(x=>qty.test(x))&&
        candidates.slice(i+1,i+4).some(x=>qty.test(x.replace(/^optional\s*[:\-]\s*/i,''))||section.test(x));
      const ingredientPhrase=words.length<=5&&/^[a-z][a-z\s,'’\-/]*$/i.test(entry)&&
        !/^(?:this|these|those|you|your|my|our|try|use|recipe|delicious|perfect|all|more|made|good|ready|next)\b/i.test(entry);
      if(!nearbyIngredient||!ingredientPhrase)continue;
    }
    if(!hasAmount&&(entry.split(/\s+/).length>10||/^\d+\s*[x×]\s*scale/i.test(entry)))continue;
    results.push(entry);
  }
  const lines=uniqueIngredientLines(results.map(x=>cleanImportedIngredientDescriptors(
    // Standardize range spacing; don't change individual quantities.
    x.replace(/\b(\d+)\s*[-–—]\s*(\d+)\s+(?=(?:tbsp|tsp|cloves?|cups?|lbs?|oz|g|kg|pieces?)\b)/gi,'$1–$2 ')
  )));
  return {lines,hadHeading:headingIndex>=0,removedLines:Math.max(0,rows.length-results.length),ended};
}
function reviewPhotoIngredients(text,originalText,kind='ingredients'){
  return new Promise(resolve=>{
    ingredientDialog(kind==='instructions'?'Review photo cooking instructions':'Review photo ingredients',(panel,close)=>{
      const hint=document.createElement('div');hint.textContent=kind==='instructions'?'Review and correct the cooking instructions before applying them.':'Check ingredients before adding.';
      hint.style.cssText='font-size:14px;color:#666;margin-bottom:10px';panel.append(hint);
      const area=document.createElement('textarea');area.className='ingredients-input';area.value=text;area.setAttribute('aria-label',kind==='instructions'?'Reviewed cooking instructions':'Reviewed ingredients');
      area.style.cssText='width:100%;min-height:185px;margin-bottom:12px';panel.append(area);
      // Keep the raw scan available in case the automatic filter omitted a line.
      if(originalText&&String(originalText).trim()!==String(text).trim()){
        const details=document.createElement('details');details.style.cssText='margin:0 0 16px;font-size:14px;color:#555';
        const summary=document.createElement('summary');summary.textContent='View original scanned text';summary.style.cssText='cursor:pointer;padding:5px 0';
        const raw=document.createElement('textarea');raw.readOnly=true;raw.className='ingredients-input';raw.value=originalText;
        raw.setAttribute('aria-label','Original scanned text');raw.style.cssText='width:100%;min-height:110px;margin-top:8px;font-size:14px';
        details.append(summary,raw);panel.append(details);
      }
      const actions=document.createElement('div');actions.style.cssText='display:flex;gap:10px;justify-content:center;flex-wrap:wrap';
      actions.append(ingredientModalButton(kind==='instructions'?'Use instructions':'Add ingredients',()=>{close();resolve(area.value)}),ingredientModalButton('Cancel',()=>{close();resolve(null)}));panel.append(actions);
    });
  });
}
const RECIPE_EDITOR_SECTIONS_KEY='mealRotationEditorSectionsV1';
let recipeEditorSections={ingredients:false,instructions:false},recipeEditorReturn=null;
// Batch 3: one row, the site name plus a pencil (no link icon); the URL field opens only from the pencil.
function addRecipeEditorSourceLink(field){
 const row=document.createElement('div');row.className='recipe-source-row';
 const link=document.createElement('a');link.className='recipe-source-site';link.target='_blank';link.rel='noopener noreferrer';
 const empty=document.createElement('span');empty.className='recipe-source-empty';empty.textContent='No recipe link';
 const edit=document.createElement('button');edit.type='button';edit.className='iconbtn recipe-source-action';setIconButton(edit,'rename','Edit recipe link');
 field.before(row);row.append(link,empty,edit);field.hidden=true;if(field.parentElement.tagName==='LABEL')field.parentElement.querySelector('span')?.setAttribute('hidden','');
 const previous=row.previousElementSibling;if(previous?.tagName==='LABEL'){field.setAttribute('aria-label',previous.textContent);previous.remove()}
 edit.onclick=()=>{field.hidden=!field.hidden;if(!field.hidden)field.focus({preventScroll:true})};
 const update=()=>{let url;try{url=new URL(field.value.trim())}catch(_){}const valid=url&&['http:','https:'].includes(url.protocol);link.hidden=!valid;empty.hidden=!!valid;const caption=valid?'Edit recipe link':'Add recipe link';edit.setAttribute('aria-label',caption);edit.title=caption;if(valid){link.href=url.href;link.textContent=url.hostname.replace(/^www\./i,'')||url.href}else{link.removeAttribute('href');link.textContent=''}};
 field.addEventListener('input',update);update();return link;
}
function collapseRecipeEditorField(field,title){
 const label=field.parentElement,key=title==='Ingredients'?'ingredients':title==='Steps'?'instructions':'notes',group=makeSettingsGroup(key,title);
 const details=group.details;delete details.dataset.settingsGroup;details.classList.add('viewer-editor-section');details.dataset.editorSubsection=key;
 let saved={};try{saved=JSON.parse(localStorage.getItem(RECIPE_EDITOR_SECTIONS_KEY)||'{}')?.viewer||{}}catch(e){}
 // Batch 3: opening Edit recipe from the viewer always starts with these fields collapsed.
 details.open=false;void saved;label.before(details);group.content.append(label);label.querySelector('span')?.remove();
 details.addEventListener('toggle',()=>{try{const prefs=JSON.parse(localStorage.getItem(RECIPE_EDITOR_SECTIONS_KEY)||'{}')||{};prefs.viewer={...prefs.viewer,[key]:details.open};localStorage.setItem(RECIPE_EDITOR_SECTIONS_KEY,JSON.stringify(prefs))}catch(e){}});
 return details;
}
// Recipe-view pencil (2026-11-23): opens the same full editor as Meal Groups. The viewer (tabs, progress, scale,
// scroll) is saved first and reopened as it was when the editor saves, cancels, deletes or Back is pressed.
function openViewedRecipeEditor(section){
 const view=recipeViewer;if(!view)return;const only=section==='ingredients'||section==='steps'?section:null;
 if(view.linkEdit){recipeLinkMessage(view,'Save or cancel the current ingredient links before editing the recipe.');return}
 const meal=meals.find(m=>String(m.id)===view.mealId);if(!meal||document.querySelector('[data-viewer-recipe-draft]'))return;
 if(editId!==null||recipeEditorReturn)return openViewedRecipeQuickEditor();
 cancelRecipeAdvance(view);view.importController?.abort();
 const saved={mealId:view.mealId,context:view.context,viewerTabs:snapshotRecipeTabs(view),navigationOrigin:view.navigationOrigin,appScroll:view.scroll};
 finishRecipeViewerClose(false);recipeEditorReturn=saved;
 try{openEditor(meal.id)}catch(error){recipeEditorReturn=null;returnToSavedViewer(saved);throw error}
 if(editId===null){recipeEditorReturn=null;returnToSavedViewer(saved)}else{revealViewedRecipeEditing();if(only&&mealEditorIsPage())scrollFullPageEditorTo(only);else if(only)showOnlyEditorSection(only)}/* v810 (S153) */
}
// v738 (O14): a recipe-view section pencil opens the normal editor (same save, links, timers, copies, groceries, Undo) with only that section showing.
function showOnlyEditorSection(kind){
 const fields=document.querySelector('#editor .meal-editor-fields'),meal=meals.find(m=>String(m.id)===String(editId));if(!fields||!meal)return;
 fields.classList.add('section-only-editor','section-only-'+kind);fields.closest('.editor')?.classList.add('section-only-host');
 const keep=$(kind==='steps'?'editorInstructionsSection':'editorIngredientsSection');if(keep){keep.open=true;keep.querySelector('summary')?.addEventListener('click',e=>{if(!e.target.closest('button'))e.preventDefault()})}
 $(kind==='steps'?'instructionsPanel':'ingredientsPanel')?.classList.remove('hidden');
 const line=document.createElement('p');line.className='spice-mix-editor-source muted section-only-source';line.textContent=meal.name||'Recipe';fields.prepend(line);
 for(const ms of [200,500])setTimeout(()=>{if(!fields.isConnected||mealEditorIsPage())return;fields.scrollTop=0;const off=fields.getBoundingClientRect().top-spiceMixPinnedTop(fields)-14;if(Math.abs(off)>3)window.scrollBy({top:off,behavior:'instant'})},ms);
}
// Edit from the recipe view (v430): open Recipe with the ingredients as editable text and the steps open,
// scrolled so Ingredients sits at the top. Other ways into the editor keep their closed sections.
function revealViewedRecipeEditing(){
 const recipe=document.querySelector('#editor details[data-editor-section="recipe"]'),ingredients=$('editorIngredientsSection'),steps=$('editorInstructionsSection');
 if(!recipe||!ingredients)return;
 recipe.open=true;ingredients.open=true;if(steps)steps.open=true;$('recipeIngredientLinks')?.showIngredientText?.();
 // Scroll only inside the editor box; the page keeps its usual editor position under the group heading.
 const reveal=()=>{const fields=ingredients.closest('.meal-editor-fields');if(!fields||!ingredients.isConnected||!ingredients.open)return;fields.scrollTop+=ingredients.getBoundingClientRect().top-fields.getBoundingClientRect().top};
 // The page aligner places the editor first (it keeps the editor's top row in view for 0.8 s);
 // stop it before scrolling inside the box, or it would scroll the page back to that row.
 setTimeout(()=>{if(!ingredients.isConnected)return;stopMealEditorPositioning();reveal()},150);
}
function returnToSavedViewer(saved){recipeEditorReturn=saved;returnToEditedRecipe()}
function openViewedRecipeQuickEditor(){
 const view=recipeViewer;if(!view)return;
 if(view.linkEdit){recipeLinkMessage(view,'Save or cancel the current ingredient links before editing the recipe.');return}
 const meal=meals.find(m=>String(m.id)===view.mealId);if(!meal||document.querySelector('[data-viewer-recipe-draft]'))return;
 captureRecipeTab(view);cancelRecipeAdvance(view);view.importController?.abort();
 const original=JSON.parse(JSON.stringify(meal)),d=recipeBulkDialog('Edit Recipe'),fields=document.createElement('div');d.overlay.classList.add('viewer-recipe-editor');fields.className='recipe-bulk-fields';d.panel.append(fields);
 const ingredients=stage2FormField(fields,'Ingredients',document.createElement('textarea'));ingredients.rows=5;ingredients.value=(meal.ingredients||[]).join('\n');
 const instructions=stage2FormField(fields,'Steps',document.createElement('textarea'));instructions.rows=6;instructions.value=instructionEditorText(meal.instructions);
 const url=stage2FormField(fields,'Recipe source link',document.createElement('input'));url.type='url';url.value=recipeDisplaySourceUrl(meal);
 const notes=stage2FormField(fields,'Recipe notes',document.createElement('textarea'));notes.rows=3;notes.value=String(meal.notes||'');
 ingredients.placeholder='Enter one ingredient per line';addRecipeEditorSourceLink(url);
 for(const [field,title]of [[ingredients,'Ingredients'],[instructions,'Steps'],[notes,'Recipe notes']])collapseRecipeEditorField(field,title);
 const error=document.createElement('p');error.className='recipe-bulk-error';error.setAttribute('role','status');d.panel.append(error);
 const owner='viewer-recipe:'+meal.id+':'+(crypto.randomUUID?.()||Date.now()),read=()=>({ingredients:ingredients.value,instructions:instructions.value,url:url.value,notes:notes.value}),initial=JSON.stringify(read());
 const close=()=>{mealPersistence.cancelOwner(owner);d.close();view.contentEdit=null;requestRecipeImportResume()};
 view.contentEdit={close};d.overlay.dataset.viewerRecipeDraft='';const keys=d.overlay.onkeydown;d.overlay.onkeydown=e=>{e.stopPropagation();if(e.key==='Escape'){e.preventDefault();close()}else keys(e)};d.overlay.onclick=e=>{if(e.target===d.overlay)close()};
 const actions=document.createElement('div');actions.className='meal-unified-actions';const save=document.createElement('button'),cancel=document.createElement('button');save.type=cancel.type='button';setIconButton(save,'save','Save recipe');setIconButton(cancel,'cancel','Cancel');cancel.onclick=close;actions.append(save,cancel);d.panel.append(actions);
 let saving=false;save.onclick=()=>{if(saving)return;saving=true;error.textContent='';try{
  if(recipeViewer!==view)throw Error('Reopen this recipe before saving.');
  const current=meals.find(m=>String(m.id)===String(meal.id));if(!current)throw Error('This recipe no longer exists.');
  const draft=read(),patch={};if(draft.ingredients!==(original.ingredients||[]).join('\n'))patch.ingredients=draft.ingredients.split('\n').map(s=>s.trim()).filter(Boolean);
  if(draft.instructions!==instructionEditorText(original.instructions))patch.instructions=instructionBlocks(draft.instructions);
  if(draft.notes!==String(original.notes||''))patch.notes=draft.notes;
  if(draft.url!==recipeDisplaySourceUrl(original)){const value=draft.url.trim();patch.recipeSourceHidden=!value;if(value){patch.url=value;patch.originalRecipeUrl=value}}
  if(patch.ingredients||patch.instructions)if(Array.isArray(current.ingredientStepLinks))patch.ingredientStepLinks=remapRecipeIngredientLinks(current,{...current,...patch});
  const ids=sharedRecipeMembers(current).map(m=>String(m.id));
  applyRecipeBulk([String(current.id)],{}, {render:false,viewerEdit:{sourceId:String(current.id),fields:patch,owner}});
  for(const tab of view.tabCache.values())if(ids.includes(tab.mealId)){const record=meals.find(m=>String(m.id)===tab.mealId);tab.previewProgress=compatiblePreviewProgress(tab.previewProgress,tab.recipeContent,record);tab.recipeContent={ingredients:record.ingredients,instructions:record.instructions}}
  close();view.contentChanged=true;view.restoreTabScroll=true;view.syncGeometryHold=true;renderRecipeViewer();view.cover.querySelector('[aria-label="Edit Recipe"]')?.focus({preventScroll:true});
 }catch(e){error.textContent='Recipe could not be saved: '+e.message+' Your draft is still open.'}finally{saving=false}};
 d.overlay.mealRecoveryDraft={ownerId:owner,kind:'viewer-recipe-editor',capture:()=>({recipeId:String(meal.id),fields:read()}),dirty:()=>JSON.stringify(read())!==initial,save:()=>save.onclick(),discard:close};fitOneTimeMealViewport(d.overlay,d.panel);(ingredients.closest('details').open?ingredients:ingredients.closest('details').querySelector('summary')).focus({preventScroll:true});
}
// Sort by steps: a split line's grocery pick carries to every part (the grocery list combines them again).
function remapSplitIngredientSelections(sourceId,remap,before){
 const source=meals.find(m=>String(m.id)===String(sourceId));if(!source)return;
 const selections=JSON.parse(localStorage.getItem('mealRotationSelectedIngredientsV1')||'{}');let changed=false;
 for(const member of sharedRecipeMembers(source)){const key=String(member.id),selected=selections[key];if(!Array.isArray(selected))continue;
  const revised=[...new Set(selected.flatMap(line=>{const hit=Object.entries(remap).find(([from])=>ingredientKey(from)===ingredientKey(line));return hit?hit[1]:[line]}))];
  if(JSON.stringify(revised)!==JSON.stringify(selected)){(before.bulkRecipeUndoSelections||={})[key]=[...selected];selections[key]=revised;changed=true}}
 if(changed)localStorage.setItem('mealRotationSelectedIngredientsV1',JSON.stringify(selections));
}
function applyViewerRecipeMutation(edit,before){
 const source=meals.find(m=>String(m.id)===edit.sourceId);if(!source)throw Error('This recipe no longer exists.');
 const allowed=new Set(['ingredients','instructions','url','originalRecipeUrl','recipeSourceHidden','notes','ingredientStepLinks','makeAheadTasks']);if(Object.keys(edit.fields).some(key=>!allowed.has(key)))throw Error('Unsupported recipe content field.');
 if(edit.fields.ingredients){
  const selections=JSON.parse(localStorage.getItem('mealRotationSelectedIngredientsV1')||'{}');let changed=false;
  for(const member of sharedRecipeMembers(source)){
   const key=String(member.id),selected=selections[key];if(!Array.isArray(selected))continue;
   const next=edit.fields.ingredients,remap=line=>{if(next.some(value=>ingredientKey(value)===ingredientKey(line)))return line;const quantity=groceryQuantityParts(line),oldMatches=(member.ingredients||[]).filter(value=>groceryQuantityParts(value)?.key===quantity?.key),matches=quantity?next.filter(value=>groceryQuantityParts(value)?.key===quantity.key):[];return quantity&&oldMatches.length===1&&matches.length===1?matches[0]:line};
   const revised=selected.map(remap);if(JSON.stringify(selected)!==JSON.stringify(revised)){(before.bulkRecipeUndoSelections||={})[key]=[...selected];selections[key]=revised;changed=true}
  }
  if(changed)localStorage.setItem('mealRotationSelectedIngredientsV1',JSON.stringify(selections));
 }
 assignSharedRecipeFields(source,edit.fields);
 if(edit.fields.makeAheadTasks){const ids=new Set(sharedRecipeMembers(source).map(meal=>String(meal.id)));for(const plan of mealPlans)for(const item of plan.makeAheadPending||[]){if(!ids.has(String(item.entry?.meal?.id)))continue;const task=edit.fields.makeAheadTasks.find(task=>task.id===item.task.id);if(task){item.task={...task};item.due=cookingLocalDate(makeAheadDueDate(parseCookingLocalDate(item.scheduled),task))}}}
}
function compatiblePreviewProgress(progress,oldMeal,meal){
 const next=JSON.parse(JSON.stringify(progress)),items=cookingItemTokens(meal);
 for(const kind of ['ingredients','steps']){const changed=JSON.stringify(oldMeal?.[kind==='steps'?'instructions':kind])!==JSON.stringify(meal[kind==='steps'?'instructions':kind]),counts=new Map();for(const item of items[kind])if(item.token){const base=item.token.replace(/#\d+$/,'');counts.set(base,(counts.get(base)||0)+1)}const allowed=new Set(items[kind].filter(i=>i.token&&(!changed||counts.get(i.token.replace(/#\d+$/,''))===1)).map(i=>i.token));next[kind]=(next[kind]||[]).filter(t=>allowed.has(t));if(kind==='ingredients'){if(next.autoIngredients)next.autoIngredients=next.autoIngredients.filter(t=>allowed.has(t));if(next.ingredientOverrides)next.ingredientOverrides=Object.fromEntries(Object.entries(next.ingredientOverrides).filter(([t])=>allowed.has(t)))}}
 if((next.autoIngredients||next.ingredientOverrides)&&(JSON.stringify(oldMeal?.ingredients)!==JSON.stringify(meal.ingredients)||JSON.stringify(oldMeal?.instructions)!==JSON.stringify(meal.instructions)))updateAutomaticCookingIngredients(next,meal);return next;
}
function returnToEditedRecipe(){
 const saved=recipeEditorReturn;if(!saved)return false;recipeEditorReturn=null;
 const anchor=saved.viewerTabs?.anchor,meal=meals.find(m=>String(m.id)===String(anchor?.mealId||saved.mealId));
 if(!meal){if(window.history.state?.mealRotationRecipeViewer){const state={...window.history.state};delete state.mealRotationRecipeViewer;window.history.replaceState(state,'')}return true}
 const context=definiteRecipeContext(anchor?.context||saved.context);
 if(saved.viewerTabs)for(const tab of saved.viewerTabs.cache.values()){const record=meals.find(m=>String(m.id)===String(tab.mealId));if(!record||!tab.recipeContent)continue;if(JSON.stringify(tab.recipeContent.ingredients)!==JSON.stringify(record.ingredients)||JSON.stringify(tab.recipeContent.instructions)!==JSON.stringify(record.instructions)){if(tab.previewProgress)tab.previewProgress=compatiblePreviewProgress(tab.previewProgress,tab.recipeContent,record);tab.recipeContent={ingredients:record.ingredients,instructions:record.instructions}}}
 openRecipeViewer(meal,context,false,saved.viewerTabs,saved.navigationOrigin);const view=recipeViewer;view.scroll=saved.appScroll;
 if(!saved.viewerTabs){view.previewProgress=compatiblePreviewProgress(saved.previewProgress,saved.recipeContent,meal);view.previewScale=saved.previewScale;renderRecipeViewer();view.cover.scrollTop=saved.scroll;[...view.content.querySelectorAll('.recipe-pane')].forEach((p,i)=>p.scrollTop=saved.panes[i]||0)}
 window.history.replaceState({...window.history.state,mealRotationRecipeViewer:{mealId:view.anchorTab.mealId,context:view.anchorTab.context}},'');return true;
}

// Move the existing controls intact; collapse never re-renders or resets a draft.
function editorKeepsPlacement(meal){return newRecipeDraftId===meal.id||!!scheduledMealEditor||!!meal.spiceMix||!!meal.leftoversCard}/* S102: Meal Groups + status only while a recipe is new; existing ones change both from Meal Groups */
function organizeMealEditor(){
 const root=document.querySelector('#editor .editor'),actions=root.querySelector(':scope>.actions'),fields=document.createElement('div'),sections=document.createElement('div'),content={};
 fields.className='meal-editor-fields';sections.className='meal-editor-sections';
 const meal=meals.find(m=>m.id===editId),isNew=newRecipeDraftId===editId&&!scheduledMealEditor?.current;
 for(const [key,title]of [['serve','Serve with'],['recipe','Recipe'],['notes','Notes & Reminders'],['tags','Tags']]){
  const group=makeSettingsGroup(key,title);delete group.details.dataset.settingsGroup;group.details.dataset.editorSection=key;group.details.classList.add('meal-editor-section');
  const summary=document.createElement('span');summary.className='meal-editor-summary';summary.dataset.editorSummary=key;
  if(key==='serve'){const names=normalizeServeWith(meal.serveWith);summary.textContent=names.length===1?names[0]:names.length?names.length+' selected':''}
  if(key==='linked'){const ids=new Set((meal.linkedMealIds||[]).map(String));const count=meals.filter(m=>ids.has(String(m.id))).length;summary.textContent=count?count+' linked':''}
  if(key==='recipe')summary.textContent=(meal.ingredients||[]).some(x=>String(x).trim())||instructionBlocks(meal.instructions).some(x=>x.text?.trim())||String(meal.url||'').trim()?'Added':'';
  if(key==='notes')summary.textContent=String(meal.notes||'').trim()||meal.needsTweaking||recipeMakeAheadTasks(meal).length?'Added':'';
  if(key==='tags')summary.textContent=recipeLabels(meal).join(', ');
  group.details.querySelector('summary').insertBefore(summary,group.details.querySelector('.settings-chevron'));
  group.details.open=false;
  if(key==='serve'){
   // Serve with: just the label and a + on the right; chosen sides are listed underneath, slightly indented.
   const head=group.details.querySelector('summary');head.querySelector('.settings-chevron')?.remove();summary.remove();group.details.open=true;group.details.classList.add('meal-editor-serve');
   const add=document.createElement('button');add.type='button';add.className='iconbtn meal-editor-serve-add';setIconButton(add,'add','Add side');add.onclick=event=>{event.preventDefault();event.stopPropagation();$('serveWith')?.addServingSide?.()};head.append(add);head.addEventListener('click',event=>event.preventDefault());
  }
  content[key]=group.content;sections.append(group.details);
 }
 const rotation=$('rotation').closest('label');rotation.querySelector('span').textContent='Add to rotation';rotation.classList.add('meal-card-rotation-control');$('categoryRows').after(rotation);root.querySelector('label').htmlFor='name';$('categoryRows').previousElementSibling.htmlFor='cat';$('categoryRows').previousElementSibling.textContent='Meal Groups';
 for(const [id,title]of [['prep','Prep'],['totaltime','Total'],['marinate','Marinate']])document.querySelector('label[for="'+id+'"]').textContent=title;
 const buttons=$('serveWith').parentElement;content.serve.append($('serveWith'));const linkedBody=document.createElement('div');linkedBody.id='mealCardLinkedBody';linkedBody.className='settings-group-content';linkedBody.append($('editLinkedMeals'));root.append(linkedBody);buttons.remove();
 const url=$('url'),urlLabel=url.previousElementSibling;urlLabel.textContent='Recipe URL';urlLabel.htmlFor='url';content.recipe.append($('editorIngredientsSection'),$('editorInstructionsSection'),$('recipeIngredientLinks'),$('editorNeedsTweaking'),urlLabel,url);addRecipeEditorSourceLink(url);
 content.notes.append($('recipeMakeAhead'),$('editorNotesSection'));if($('editorTagsSection'))content.tags.append($('editorTagsSection'));
 for(const child of [...root.children])if(child!==actions)fields.append(child);fields.append(sections);
 {const rec=sections.querySelector('[data-editor-section=recipe]'),head=fields.querySelector('#categoryRows')?.previousElementSibling;if(rec&&head){const top=document.createElement('div');top.className='meal-editor-sections meal-editor-sections-top';top.append(rec);head.before(top)}}/* v566: Recipe sits right under the name card, above Meal Groups */
 actions.before(fields);installMealEditorLayout(root,fields);
 sections.querySelector('[data-editor-section=serve]').style.display='none';/* S102: sides are added from the week card or Meal Groups */
 if(!editorKeepsPlacement(meal)){const rows=fields.querySelector('#categoryRows');for(const el of [rows?.previousElementSibling,rows])el?.style.setProperty('display','none','important')}
 {const mixMeal=typeof decorateSpiceMixEditor==='function'?meals.find(m=>String(m.id)===String(editId)):null;if(mixMeal?.spiceMix)decorateSpiceMixEditor(fields,mixMeal);if(mixMeal?.leftoversCard)fields.classList.add('leftovers-card-editor')/* v648: name (and group) only */}/* v608 */
}
// The toolbar belongs to this bounded editor, never to the surrounding page.
function installMealEditorLayout(root,fields){
 const events=new AbortController(),viewport=window.visualViewport,vk=navigator.virtualKeyboard;let frame=0,baseline=Math.max(viewport?.height||0,innerHeight,document.documentElement.clientHeight),width=innerWidth,keyboardOpen=false;
 const fit=()=>{cancelAnimationFrame(frame);frame=requestAnimationFrame(()=>{
  if(!root.isConnected)return;const height=viewport?.height||innerHeight,offset=viewport?.offsetTop||0;
  if(Math.abs(innerWidth-width)>80){baseline=Math.max(height,innerHeight,document.documentElement.clientHeight);width=innerWidth;keyboardOpen=false}else baseline=Math.max(baseline,height,innerHeight,document.documentElement.clientHeight);
  const active=document.activeElement,editing=fields.contains(active)&&active.matches('textarea,input:not([type=checkbox]):not([type=radio]):not([type=hidden]):not([type=file]),[contenteditable=true]');
  const reduced=(viewport?.scale||1)===1&&baseline-height>=Math.max(120,baseline*.2);
  const wasOpen=root.classList.contains('meal-editor-keyboard-open');keyboardOpen=(vk?.boundingRect?.height||0)>0||reduced&&(editing||keyboardOpen);
  // Keyboard open: the whole editor scrolls (check/trash/X are its last row); carry the scroll position across the switch.
  if(keyboardOpen!==wasOpen){const inner=wasOpen?root.scrollTop:fields.scrollTop;root.classList.toggle('meal-editor-keyboard-open',keyboardOpen);if(keyboardOpen){fields.scrollTop=0;root.scrollTop=inner}else{root.scrollTop=0;fields.scrollTop=inner}}
  const top=root.closest('[role=dialog]')?130:Math.max(0,root.getBoundingClientRect().top-offset)+16;root.style.setProperty('--meal-editor-height',Math.max(140,height-top)+'px');
  if(fields.contains(active)){const sc=keyboardOpen?root:fields,field=active.getBoundingClientRect(),box=sc.getBoundingClientRect();if(field.height>box.height-16)sc.scrollTop+=field.top-box.top-8;else if(field.bottom>box.bottom-8)sc.scrollTop+=field.bottom-box.bottom+8;else if(field.top<box.top+8)sc.scrollTop-=box.top+8-field.top}
 })};
 viewport?.addEventListener('resize',fit,{signal:events.signal});viewport?.addEventListener('scroll',fit,{signal:events.signal});vk?.addEventListener('geometrychange',fit,{signal:events.signal});window.addEventListener('resize',fit,{signal:events.signal});fields.addEventListener('focusin',fit,{signal:events.signal});window.addEventListener('scroll',fit,{passive:true,signal:events.signal});
 const resize=new ResizeObserver(fit);resize.observe(root);const observer=new MutationObserver(()=>{if(!root.isConnected){events.abort();cancelAnimationFrame(frame);resize.disconnect();observer.disconnect()}});observer.observe(document.body,{childList:true,subtree:true});fit();
}
function revealMealEditorField(field){
 if(!field)return;field.revealCardField?.();for(let parent=field;parent&&parent.id!=='editor';parent=parent.parentElement)if(parent.tagName==='DETAILS')parent.open=true;
 (field.tagName==='DETAILS'?field.querySelector('summary'):field)?.focus({preventScroll:true});field.scrollIntoView({block:'nearest',behavior:'instant'});
}

function buildRecipeEditorSections(meal){
 const field=$('recipeInstructions'),label=field.previousElementSibling,hint=field.nextElementSibling;
 const ingredients=mealEditorSubsection('ingredients','Ingredients','editorIngredientsSection',meal).details;label.before(ingredients);ingredients.before($('rotation').closest('label'));ingredients.querySelector('.settings-group-content').append($('ingredientsClosed'),$('ingredientsPanel'));$('ingredientsClosed').classList.add('hidden');$('hideIngredients').classList.add('hidden');
 const instructions=mealEditorSubsection('instructions','Steps','editorInstructionsSection',meal).details;label.before(instructions);
 const closed=document.createElement('div');closed.id='instructionsClosed';const show=document.createElement('button');show.id='toggleInstructions';show.className='smallbtn';show.type='button';show.textContent='Steps';closed.append(show);
 const panel=document.createElement('div');panel.id='instructionsPanel';panel.className='ingredients-panel';const tools=document.createElement('div');tools.className='ingredient-toolrow';const hide=document.createElement('button');hide.id='hideInstructions';hide.type='button';hide.className='smallbtn';hide.textContent='Hide steps';tools.append(hide);
 for(const [id,source,title] of [['instructionPhotoButton','ingredientPhotoButton','Choose cooking instructions photo from gallery'],['instructionCameraButton','ingredientCameraButton','Take cooking instructions photo']]){const button=document.createElement('button');button.id=id;button.type='button';button.className='ingredient-tool';button.title=title;button.setAttribute('aria-label',title);button.innerHTML=$(source).innerHTML;tools.append(button)}
 field.setAttribute('aria-label','Steps');label.remove();panel.append(tools,field,hint);
 for(const [id,camera] of [['instructionGalleryInput',false],['instructionCameraInput',true]]){const input=document.createElement('input');input.id=id;input.type='file';input.accept='image/*';input.className='hidden';if(camera)input.setAttribute('capture','environment');panel.append(input)}
 instructions.querySelector('.settings-group-content').append(closed,panel);closed.classList.add('hidden');hide.classList.add('hidden');const links=$('recipeIngredientLinks');links.replaceWith(mealEditorSubsection('links','Link Steps','recipeIngredientLinks',meal).details);buildRecipeNotesSection(meal);
 for(const [section,row]of [[ingredients,$('ingredientsPanel').querySelector('.ingredient-toolrow')],[instructions,tools]]){
  const summary=section.querySelector('summary');summary.append(row);row.style.cssText='display:flex;gap:4px;margin:0 0 0 auto;flex-wrap:nowrap';
  for(const button of row.querySelectorAll('.ingredient-tool')){button.style.cssText='width:30px;height:30px;flex:0 0 30px;padding:5px';button.querySelector('svg').style.cssText='width:18px;height:18px';button.addEventListener('click',event=>event.stopPropagation())}
 }
 const display=open=>{instructions.open=open;panel.classList.toggle('hidden',!open)};show.onclick=()=>display(true);hide.onclick=()=>display(false);instructions.addEventListener('toggle',()=>display(instructions.open));display(false);
}
async function importInstructionsFromPhoto(file,mealId){
 const field=$('recipeInstructions');if(!file||!file.type.startsWith('image/')||!field)return;
 const progress=showImportProgressDialog('Reading cooking instructions from photo…');let timer;
 try{
  const result=await Promise.race([(async()=>{if(await ingredientPhotoIsBlank(file))return {blank:true};if(progress.signal.aborted)return {cancelled:true};return {text:await recognizeIngredientPhoto(file,progress.signal)}})(),progress.cancelled,new Promise(resolve=>{timer=setTimeout(()=>resolve({timedOut:true}),60000)})]);
  if(result.timedOut)progress.abort();progress.close();if(result.cancelled||editId!==mealId||!field.isConnected)return;
  if(result.timedOut||result.blank||!String(result.text||'').trim()){await showAppMessage(result.timedOut?'The photo could not be read in time. Try a clearer photo or type the instructions.':'No readable cooking instructions were found in the photo.');return}
  const raw=String(result.text).trim(),sections=recipeTextSections(raw),blocks=sections.instructions.some(b=>b.type==='step')?sections.instructions:cleanupRecipeInstructions(raw).instructions.map(cleanInstructionBlock);
  const reviewed=await reviewPhotoIngredients(instructionEditorText(blocks),raw,'instructions');if(reviewed===null||editId!==mealId||!field.isConnected)return;
  const clean=importedInstructionBlocks(reviewed).map(cleanInstructionBlock);if(!clean.some(b=>b.type==='step')){await showAppMessage('No cooking steps were provided. Your existing instructions have been kept.');return}
  if(field.value.trim()&&!await appDialog('Replace the existing cooking instructions with the reviewed text?',null,'yesno'))return;
  if(editId!==mealId||!field.isConnected)return;field.recipeImportReferences=mergeRecipeImportReferences(sections.recipeImportReferences||[],cleanupRecipeInstructions(raw).related);field.value=instructionEditorText(clean);field.dispatchEvent(new Event('change',{bubbles:true}));
 }catch(e){progress.close();if(!progress.signal.aborted&&editId===mealId)await showAppMessage('Cooking instructions could not be read from this photo. Your existing draft has been kept.')}finally{clearTimeout(timer);progress.close()}
}
function installInstructionPhotoControls(meal){
 for(const [button,input] of [['instructionPhotoButton','instructionGalleryInput'],['instructionCameraButton','instructionCameraInput']]){$(button).onclick=()=>$(input).click();$(input).onchange=e=>{const file=e.target.files?.[0];e.target.value='';if(file)importInstructionsFromPhoto(file,meal.id)}}
}

let addingGroupRecipe=false,newRecipeDraftId=null;
function addRecipeToGroup(category,imported=null,startInRotation=false){
 // Keep the whole create/open sequence single-flight, including detached old + controls.
 if(addingGroupRecipe||(category!==''&&!cats.includes(category))||!prepareRecipeCreation())return;
 addingGroupRecipe=true;
 try{
  if(tutorialStage==='2')setTutorialStage('editing');snapshot();
  const meal={name:'',rotation:false,groceryDefaultAll:true,prep:'',cook:'',total:'',url:'',ingredients:[],...imported,id:id++,cat:category};
  if(imported)meal._scheduledEditorDraft=true;
  if(!imported&&isSpiceMixGroupName(category))meal.spiceMix={version:1,source:'',sourceName:'',lines:[]};/* v609: + in the Mixes group makes a mix of your own, with the simple editor */
  if(startInRotation)meal.rotation=true;/* v598: the + on the In rotation bar starts the new recipe In rotation */
  meals.push(meal);newRecipeDraftId=meal.id;
  masterExpansionInitialized=true;masterExpandedCategories.add(category);
  if(category){const mixGroup=isSpiceMixGroupName(category);/* a new mix of your own sits In rotation; keep its section open so the editor shows */setMasterRecipeSectionOpen(category,mixGroup?true:!!startInRotation,true);if(!mixGroup)setMasterRecipeSectionOpen(category,!startInRotation,false)}
  openEditor(meal.id,!imported);/* v734 (S47): an AI/imported recipe opens for review without focusing the name field (no keyboard) */

 }finally{addingGroupRecipe=false}
}
let editorCategoryBaseline=null,editorDraftCategories=null;
let mealEditorReturnScroll=null,mealEditorReturnView=null;
// Capture the entry point before the inline editor switches to Meal Groups.
// Section preferences are part of that context, not a side effect of editing.
function captureMealEditorOrigin(){
 return {...appViewSnapshot(),activeCategory:active,expandedCategories:[...masterExpandedCategories],expansionInitialized:masterExpansionInitialized,sections:[...masterSectionExpansion].map(([cat,value])=>[cat,{...value}]),scroll:window.scrollY};
}
function restoreMealEditorScroll(){
 dismissEditorHistory();stopMealEditorPositioning();
 const position=mealEditorReturnScroll,origin=mealEditorReturnView;
 mealEditorReturnScroll=null;mealEditorReturnView=null;
 if(origin){
  if(origin.planId!==activePlanId&&mealPlans.some(plan=>plan.id===origin.planId))loadMealPlan(origin.planId,false);
  showTop=origin.view!=='groups';groceryTabActive=origin.view==='grocery';allMealsActive=origin.view==='all';setMasterCategoriesView(!showTop);
  if(cats.includes(origin.activeCategory))active=origin.activeCategory;
  masterExpansionInitialized=origin.expansionInitialized;masterExpandedCategories.clear();origin.expandedCategories.filter(cat=>cat===''||cats.includes(cat)).forEach(cat=>masterExpandedCategories.add(cat));
  if(origin.sections){masterSectionExpansion.clear();origin.sections.forEach(([cat,value])=>masterSectionExpansion.set(cat,{...value}));saveMasterSectionExpansion()}
 }
 // Render only after restoring the origin, avoiding a flash of the editor's host page.
 render();
 if(returnToEditedRecipe())return;
 // v440: the editor reviewed an AI answer for a recipe opened from its recipe page - go back to that recipe view.
 if(typeof aiReturnAfterEditor!=='undefined'&&aiReturnAfterEditor){aiRecipeReturn=aiReturnAfterEditor;aiReturnAfterEditor=null;returnFromAiToRecipe();return}
 origin?.resumeDialog?.();
 if(position===null)return;
 window.scrollTo({top:position,behavior:'instant'});
 requestAnimationFrame(()=>requestAnimationFrame(()=>{
  // An outside tap may intentionally navigate elsewhere after closing the editor.
  if(origin&&(activePlanId!==origin.planId||appViewSnapshot().view!==origin.view))return;
  if(editId===null)window.scrollTo({top:position,behavior:'instant'});
 }));
}
function rollbackEditorCategories(){if(!editorCategoryBaseline)return;if(newRecipeDraftId===editorCategoryBaseline.newMealId)newRecipeDraftId=null;meals=JSON.parse(editorCategoryBaseline.meals);id=editorCategoryBaseline.id;if(editorCategoryBaseline.labelCatalog!==undefined){recipeLabelCatalog=JSON.parse(editorCategoryBaseline.labelCatalog);weekdayRecipeFilters=JSON.parse(editorCategoryBaseline.labelFilters);mealPlans=JSON.parse(editorCategoryBaseline.labelPlans);const activePlan=mealPlans.find(p=>p.id===activePlanId);if(activePlan)activePlan.weekdayRecipeFilters=JSON.parse(editorCategoryBaseline.labelFilters);saveRecipeLabelCatalog();saveWeekdayRecipeFilters();}try{localStorage.setItem('mealRotationSelectedIngredientsV1',editorCategoryBaseline.selections)}catch(e){}editorCategoryBaseline=null;editorDraftCategories=null;persist()}
let stopMealEditorPositioning=()=>{};
function mealEditorRow(){
 const editing=document.querySelector('#editor .meal-card-edit-mode');if(editing&&editing.dataset.mealId===String(editId))return editing;
 const meal=meals.find(item=>String(item.id)===String(editId));
 if(!meal)return null;
 const card=[...document.querySelectorAll('#list .master-category-card')].find(el=>el.dataset.category===meal.cat);
 return [...(card||$('list')).querySelectorAll('[data-meal-id]')].find(el=>el.dataset.mealId===String(meal.id)&&el.querySelector('.master-meal-info'))||null;
}
function positionMealEditor(focusNewMeal=false){
 stopMealEditorPositioning();
 const targetId=editId;let frame=0;const timers=[];
 function align(){
  if(editId!==targetId||mealEditorIsPage())return;/* v808: a full-page editor needs no scrolling */
  const row=mealEditorRow();if(!row)return;
  // Reserve the space occupied by this group's sticky heading, including
  // visual-viewport offsets while a mobile keyboard is opening or closing.
  const viewportTop=window.visualViewport?.offsetTop||0;
  const header=row.closest('.master-category-card')?.querySelector('.master-category-header');
  const headerStyle=header&&getComputedStyle(header);
  const headerHeight=headerStyle&&headerStyle.position==='sticky'?header.getBoundingClientRect().height+Math.max(0,parseFloat(headerStyle.top)||0):0;
  const mixCard=row.querySelector?.('.spice-mix-editor')||row.closest?.('.spice-mix-editor');/* v614: a mix editor goes just under everything pinned, the same spot scrollSpiceMixEditorIntoView uses (no jog) */
  const top=mixCard?window.scrollY+row.getBoundingClientRect().top-viewportTop-spiceMixPinnedTop(row)-14:window.scrollY+row.getBoundingClientRect().top-viewportTop-headerHeight-24;
  window.scrollTo({top:Math.max(0,top),behavior:'instant'});
 }
 function schedule(){cancelAnimationFrame(frame);frame=requestAnimationFrame(align)}
 const viewport=window.visualViewport;
 viewport?.addEventListener('resize',schedule);
 viewport?.addEventListener('scroll',schedule);
 window.addEventListener('resize',schedule);
 stopMealEditorPositioning=()=>{cancelAnimationFrame(frame);timers.forEach(clearTimeout);viewport?.removeEventListener('resize',schedule);viewport?.removeEventListener('scroll',schedule);window.removeEventListener('resize',schedule)};
 requestAnimationFrame(()=>{
  if(editId!==targetId)return;
  const row=mealEditorRow();
  document.querySelectorAll('.meal-editor-located').forEach(el=>el.classList.remove('meal-editor-located'));
  if(row){row.classList.add('meal-editor-located');setTimeout(()=>row.classList.remove('meal-editor-located'),1800)}
  if(focusNewMeal){if(!scheduledMealEditor?.current&&$('name')?.revealCardField)$('name').revealCardField();else $('name')?.focus({preventScroll:true})}
  schedule();
 });
 timers.push(setTimeout(schedule,250),setTimeout(schedule,500),setTimeout(()=>stopMealEditorPositioning(),800));
}
function openEditor(n,focusNewMeal=false,navigationOrigin=null){
 if(editId===null){mealEditorReturnView=navigationOrigin||captureMealEditorOrigin();mealEditorReturnScroll=mealEditorReturnView.scroll}
 stopMealEditorPositioning();
 rollbackEditorCategories();
 const selectedMeal=meals.find(item=>String(item.id)===String(n));if(!selectedMeal)return;
 // Every entry point reveals the recipe's own group and row before attaching
 // the one shared editor. Recipe-viewer return state remains separate.
 editId=null;setMasterCategoriesView(true);showTop=false;groceryTabActive=false,aiTabActive=false;allMealsActive=false;
 masterExpansionInitialized=true;masterExpandedCategories.add(selectedMeal.cat);
 if(selectedMeal.cat)setMasterRecipeSectionOpen(selectedMeal.cat,selectedMeal.spiceMix?spiceMixStatus(selectedMeal):recipeStatus(selectedMeal),true);
 active=selectedMeal.cat;menuCat=null;render();
 editorCategoryBaseline={newMealId:newRecipeDraftId===selectedMeal.id?selectedMeal.id:null,meals:JSON.stringify(meals.filter(meal=>meal.id!==newRecipeDraftId)),id,selections:localStorage.getItem('mealRotationSelectedIngredientsV1')||'{}',labelCatalog:JSON.stringify(recipeLabelCatalog),labelFilters:JSON.stringify(weekdayRecipeFilters),labelPlans:JSON.stringify(mealPlans)};
 editId=selectedMeal.id;
 editorDraftCategories=[...new Set([selectedMeal.cat,...(selectedMeal.linkGroup?meals.filter(x=>x.linkGroup===selectedMeal.linkGroup):[selectedMeal]).map(x=>x.cat)].filter(Boolean))];
 if(mealEditorReturnView?.view==='groups'&&!recipeEditorReturn&&!window.history.state?.mealRotationEditor)window.history.pushState({...window.history.state,mealRotationView:{view:'groups',planId:activePlanId},mealRotationEditor:String(editId)},'');
 renderEditor();placeEditorInline();positionMealEditor(focusNewMeal);
}
function renderEditor(){let m=meals.find(x=>x.id===editId);if(!m){$('editor').innerHTML='';return}$('editor').innerHTML=`<div class="editor"><label>Meal name</label><textarea id="name" rows="1">${esc(m.name)}</textarea><label>Group</label><div id="categoryRows"></div><div class="grid time-editor-grid"><div class="time-prep"><label for="prep">Prep time</label><input id="prep" type="text" inputmode="decimal" value="${esc(prettyTimeInput(m.prep))}"></div><div class="time-total"><label for="totaltime">Total time</label><input id="totaltime" type="text" inputmode="decimal" value="${esc(prettyTimeInput(m.total!==undefined&&m.total!==''?m.total:(m.prep!==''||m.cook!==''?(Number(m.prep)||0)+(Number(m.cook)||0):'')))}"></div><div class="time-marinate"><label for="marinate">Marinate time</label><input id="marinate" type="text" inputmode="decimal" value="${esc(m.marinate??'')}"></div><div class="time-servings"><label for="servings">Serves</label><input id="servings" type="text" inputmode="numeric" value="${esc(m.servings??'')}"></div></div><div class="time-keyboard-tools hidden"><button id="timeKeyboardMode" type="button" title="Switch to letter keyboard for time units" aria-label="Switch to letter keyboard for time units">ABC</button></div><div class="recipe-related-buttons"><button id="serveWith" type="button" class="smallbtn">Serve with</button><button id="editLinkedMeals" type="button" class="smallbtn"><svg class="linked-inline-icon" viewBox="0 0 24 24" aria-hidden="true">${appIconSvg.linked}</svg> Linked Meals</button></div><label>Recipe URL</label><input id="url" type="text" placeholder="https://" value="${esc(m.url)}"><label for="recipeInstructions">Steps</label><textarea id="recipeInstructions" class="ingredients-input" placeholder="One step per line. Use ## for section headings.">${esc(instructionEditorText(m.instructions))}</textarea><div class="muted">One step per line; use ## Heading to start a section.</div><details id="recipeIngredientLinks"><summary>Step links</summary></details><label for="recipeNotes">Notes</label><textarea id="recipeNotes" class="ingredients-input">${esc(m.notes||'')}</textarea><div id="ingredientsClosed"><button id="toggleIngredients" class="smallbtn" type="button">Ingredients</button></div><div id="ingredientsPanel" class="ingredients-panel hidden"><div class="ingredient-toolrow"><button id="hideIngredients" class="smallbtn" type="button">Hide ingredients</button><button id="ingredientLinkButton" class="ingredient-tool" type="button" title="Import ingredients from website link" aria-label="Import ingredients from website link"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M10 13a5 5 0 0 0 7.1 0l3-3a5 5 0 0 0-7.1-7.1l-1.7 1.7M14 11a5 5 0 0 0-7.1 0l-3 3a5 5 0 0 0 7.1 7.1l1.7-1.7"/></svg></button><button id="ingredientPhotoButton" class="ingredient-tool" type="button" title="Choose ingredient photo from gallery" aria-label="Choose ingredient photo from gallery"><svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="3" width="18" height="18" rx="2"/><circle cx="8.5" cy="8.5" r="1.5"/><path d="m21 15-5-5L5 21"/></svg></button><button id="ingredientCameraButton" class="ingredient-tool" type="button" title="Take ingredient photo" aria-label="Take ingredient photo"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 7h4l2-3h4l2 3h4a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V9a2 2 0 0 1 2-2Z"/><circle cx="12" cy="13" r="4"/></svg></button></div><label id="ingredientsLabel">Enter one ingredient per line</label><textarea id="ingredients" class="ingredients-input" placeholder="Enter one ingredient per line">${esc((m.ingredients||[]).map(removeIngredientListMarker).join('\n'))}</textarea><input id="ingredientGalleryInput" type="file" accept="image/*" class="hidden"><input id="ingredientCameraInput" type="file" accept="image/*" capture="environment" class="hidden"></div><label class="meal-checkbox-option"><input id="rotation" type="checkbox" ${m.rotation||newRecipeDraftId===m.id?'checked':''}><span>Add to rotation</span></label><div class="actions"><button id="save" type="button" title="Save" aria-label="Save"><svg viewBox="0 0 24 24" width="25" height="25" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12l4 4L19 6"/></svg></button><button id="delete" type="button" title="Delete" aria-label="Delete"><svg viewBox="0 0 24 24" width="25" height="25" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 6h18M8 6V4h8v2m3 0-1 15H6L5 6m5 4v7m4-7v7"/></svg></button><button id="cancel" type="button" title="Cancel" aria-label="Cancel"><svg viewBox="0 0 24 24" width="25" height="25" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M18 6 6 18M6 6l12 12"/></svg></button></div></div>`;buildRecipeEditorSections(m);buildRecipeTweakingEditor(m);buildMakeAheadEditor(m);organizeMealEditor();installRecipeStatusEditor(m);function categoryMembers(){return m.linkGroup?meals.filter(x=>x.linkGroup===m.linkGroup):[m]}
let editorMembershipDraft=categoryMembers().map(record=>({id:String(record.id),cat:record.cat}));
const pendingEditorGroups=[];
const editorGroupNames=()=>[...cats,...pendingEditorGroups];
function draftGroupNameField(panel){
 const input=stage2FormField(panel,'New group',document.createElement('input'));input.type='text';input.placeholder='New group';input.setAttribute('aria-label','New group');input.parentElement.hidden=true;const add=document.createElement('button');add.type='button';setIconButton(add,'add','New group');add.className='dialog-heading-add';panel.firstElementChild.append(add);add.onclick=()=>{input.parentElement.hidden=false;input.focus({preventScroll:true})};
 const error=document.createElement('p');error.className='recipe-bulk-error';error.setAttribute('role','status');panel.append(error);
 return {input,error};
}
if(!editorDraftCategories)editorDraftCategories=[...new Set(categoryMembers().map(x=>x.cat).filter(Boolean))];
function renderCategoryRows(){
 const holder=$('categoryRows');if(!holder)return;holder.replaceChildren();
 const primary=editorMembershipDraft.find(item=>String(item.id)===String(m.id));
 if(!primary)return;
 const selectedGroups=()=>[...new Set(editorMembershipDraft.filter(item=>!item.removed&&item.cat).map(item=>item.cat))];
 const select=document.createElement('select');select.id='cat';select.hidden=true;select.tabIndex=-1;
 const current=selectedGroups();$('rotation').disabled=!current.length&&!scheduledMealEditor?.oneTime;const primaryOption=document.createElement('option');primaryOption.value=primary.cat||'';primaryOption.textContent=primary.cat||'No group';select.append(primaryOption);select.value=primary.cat||'';holder.append(select);
 const display=document.createElement('span');display.className='meal-group-assigned-list';display.textContent=current.length?(current.join(', ')):m.aiRecipe?'AI recipes':'Unassigned';if(!current.length)display.classList.add('is-unassigned');const picker=document.createElement('button');picker.type='button';picker.className='iconbtn meal-group-picker-button';setIconButton(picker,'add','Edit meal groups');picker.setAttribute('aria-haspopup','dialog');
 picker.onclick=()=>{
  const d=recipeBulkDialog(m.cat===''&&newRecipeDraftId===m.id?'Choose a group for your recipe':'Select Meal Group',()=>picker),list=document.createElement('div');list.className='meal-group-picker-options';list.setAttribute('role','group');list.setAttribute('aria-label','Meal Groups');
  const selected=new Set(selectedGroups());
  /* v601: same parent sections as the Meal Groups page (down chevron); sections holding a picked group start open, closed ones show a count */
  {const usedGroups=new Set([weekdayCategories,...mealPlans.map(p=>p.weekdayCategories)].flatMap(map=>Object.values(map||{}).flatMap(v=>Array.isArray(v)?v:[v])).filter(c=>cats.includes(c))),weeklySet=new Set([...cats.filter(c=>groupUsesRotation(c)),...usedGroups]),allNames=editorGroupNames();
   const picked=new Set(selected),selectedFirst=list=>[...list].sort((a,b)=>Number(picked.has(b))-Number(picked.has(a)));/* v602: groups already picked sit at the top once when the picker opens */
   const parts=[['Weekly groups',selectedFirst(allNames.filter(c=>weeklySet.has(c)))],['Other groups',selectedFirst(allNames.filter(c=>!weeklySet.has(c)))]].filter(x=>x[1].length);
   const openParts=new Set(parts.filter(([,groups])=>groups.some(c=>selected.has(c))).map(x=>x[0]));if(!openParts.size&&parts.length)openParts.add(parts[0][0]);
   for(const [title,groups]of parts){const sectionBox=document.createElement('section');sectionBox.className='bulk-group-section';const body=document.createElement('div');body.className='bulk-group-section-body';let sync=()=>{};
    if(parts.length>1){const head=document.createElement('button');head.type='button';head.className='bulk-group-section-head';head.innerHTML='<span class="bulk-group-section-name"></span><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 9l6 6 6-6"/></svg>';sync=()=>{const open=openParts.has(title),n=groups.filter(c=>selected.has(c)).length;head.setAttribute('aria-expanded',String(open));body.hidden=!open;head.firstChild.textContent=title+(!open&&n?' ('+n+')':'')};head.onclick=()=>{openParts.has(title)?openParts.delete(title):openParts.add(title);sync()};sectionBox.append(head)}
    sectionBox.append(body);list.append(sectionBox);
    for(const cat of groups){const label=document.createElement('label'),check=document.createElement('input'),text=document.createElement('span');check.type='checkbox';check.value=cat;check.checked=selected.has(cat);text.textContent=cat;label.append(check,text);check.onchange=()=>{if(check.checked)selected.add(cat);else selected.delete(cat);sync()};body.append(label)}
    sync()}}
  d.panel.append(list);const newGroup=scheduledMealEditor?null:draftGroupNameField(d.panel);
  const actions=document.createElement('div');actions.style.cssText='display:flex;align-items:center;justify-content:center;gap:48px;margin:12px auto 0';
  const apply=document.createElement('button');apply.type='button';apply.className='iconbtn';setIconButton(apply,'save','Apply selected groups');apply.style.cssText+=';width:44px;height:44px';
  apply.onclick=()=>{
   if(newGroup?.input.value.trim()){
    try{const name=validateNewMealGroupName(newGroup.input.value,editorGroupNames());pendingEditorGroups.push(name);selected.add(name)}
    catch(error){newGroup.error.textContent=error.message;newGroup.input.focus();return}
   }
   const chosen=editorGroupNames().filter(cat=>selected.has(cat)),existing=editorMembershipDraft.filter(item=>item!==primary&&!item.removed),oldPrimary=primary.cat;
   const primaryCat=selected.has(oldPrimary)?oldPrimary:(chosen[0]||'');primary.cat=primaryCat;primary.removed=false;
   const remaining=new Set(chosen.filter(cat=>cat!==primaryCat));
   for(const item of existing){if(remaining.has(item.cat)){remaining.delete(item.cat)}else{item.cat='';item.removed=true}}
   for(const cat of remaining)editorMembershipDraft.push({id:null,cat});
   editorDraftCategories=chosen;d.close();renderCategoryRows();
  };
  const cancel=document.createElement('button');cancel.type='button';cancel.className='iconbtn';setIconButton(cancel,'cancel','Close without changes');cancel.style.cssText+=';width:44px;height:44px';cancel.onclick=d.close;
  actions.append(apply,cancel);d.panel.append(actions);cancel.focus({preventScroll:true});
 };if(newRecipeDraftId===m.id&&m.importSourceId&&recipeImportLikelySide(m)&&builtinSidesGroup()){
  const side=builtinSidesGroup(),label=document.createElement('label'),check=document.createElement('input');label.className='import-side-suggestion';check.type='checkbox';check.checked=current.includes(side);label.append(check,document.createTextNode('Add this recipe to Sides?'));holder.append(label);
  check.onchange=()=>{if(check.checked){if(!primary.cat)primary.cat=side;else if(!selectedGroups().includes(side))editorMembershipDraft.push({id:null,cat:side})}else{for(const item of editorMembershipDraft)if(item.cat===side){if(item===primary){item.cat='';item.removed=false}else item.removed=true}}editorDraftCategories=selectedGroups();renderCategoryRows()};
 }
 const heading=holder.previousElementSibling;if(heading?.tagName==='LABEL'){heading.classList.add('meal-group-editor-heading');heading.querySelectorAll('.meal-group-assigned-list,.meal-group-picker-button').forEach(el=>el.remove());heading.append(display,picker)}else holder.append(display,picker);
}

['save','delete','cancel'].forEach(k=>{const b=$(k);b.style.cssText='border:0;background:transparent;color:inherit;min-height:44px;display:inline-flex;align-items:center;justify-content:center;cursor:pointer'});renderCategoryRows();
// Prefer the numeric/decimal keyboard, while providing a reliable ABC/123
// switch for phones whose numeric keyboard doesn't have a letters key.
const timeFields=['prep','totaltime','marinate'].map($);
const keyboardButton=$('timeKeyboardMode');
const keyboardTools=keyboardButton.parentElement;
let activeTimeField=timeFields[0];
let alphabetKeyboard=false;
timeFields.forEach(field=>field.addEventListener('focus',()=>{
  activeTimeField=field;
  keyboardTools.classList.remove('hidden');
}));
keyboardButton.onclick=()=>{
  alphabetKeyboard=!alphabetKeyboard;
  timeFields.forEach(field=>field.setAttribute('inputmode',alphabetKeyboard?'text':'decimal'));
  keyboardButton.textContent=alphabetKeyboard?'123':'ABC';
  const label=alphabetKeyboard?'Switch to number keyboard':'Switch to letter keyboard for time units';
  keyboardButton.title=label;
  keyboardButton.setAttribute('aria-label',label);
  // Re-focus to request the updated keyboard layout on Android browsers.
  if(activeTimeField.isConnected){activeTimeField.blur();if(activeTimeField.revealCardField)activeTimeField.revealCardField();else activeTimeField.focus();}
};
let serveWithDraft=normalizeServeWith(m.serveWith),simpleSidesDraft=copySimpleSides(m.simpleSides),linkedMealDraft=[...(m.linkedMealIds||[])];
const serveButton=$('serveWith'),linkedButton=$('editLinkedMeals'),serveBody=serveButton.parentElement,servingDraft=recipeServingDraft(m,mealEditorReturnView),initialServeRules=JSON.stringify(servingDraft.sides);serveButton.initialServingDraft=initialServeRules;
serveButton.hidden=true;linkedButton.hidden=true;linkedButton.classList.add('hidden');linkedButton.parentElement.hidden=true;linkedButton.parentElement.classList.add('hidden');serveButton.readDraft=()=>[...serveWithDraft];serveButton.readSimpleSides=()=>copySimpleSides(simpleSidesDraft);serveButton.readServingDraft=()=>JSON.parse(JSON.stringify(servingDraft.sides));linkedButton.readDraft=()=>[...linkedMealDraft];linkedButton.writeDraft=ids=>{linkedMealDraft=[...ids]};
function updateServingEditor(){
 linkedMealDraft=servingDraft.sides.filter(side=>side.always!==false&&side.type==='fixed').map(side=>Number(side.mealId||side.recipeId));simpleSidesDraft=servingDraft.sides.filter(side=>side.always!==false&&side.type==='simple').map(({id,name,ingredients})=>({id,name,ingredients}));document.querySelector('#editor .editor')?.refreshIndicators?.();
}
servingDraft.onChange=updateServingEditor;
// v451: the 'Always serve this side with …?' switch names the meal as it is typed (it showed '?' for a new meal).
servingDraft.parentName=()=>$('name')?.value||m.name;$('name')?.addEventListener('input',()=>{const n=$('name').value.trim()||'this meal';document.querySelectorAll('#editor .side-always-name').forEach(s=>{s.textContent=n})});serveButton.addServingSide=()=>servingDraft.addSide?.();const servingHost=document.createElement('div');servingHost.className='recipe-serving-defaults';serveBody.append(servingHost);
function drawServingEditor(){servingHost.replaceChildren();renderServingDraft(servingHost,servingDraft,()=>{updateServingEditor();drawServingEditor()})}drawServingEditor();
if(serveWithDraft.length){const legacyNote=document.createElement('small');legacyNote.className='muted';legacyNote.textContent='Existing side preferences retained: '+serveWithDraft.join(', ');serveBody.append(legacyNote)}
let ingredientImportUrl=String(m.ingredientImportUrl||'');let importedRecipeDetailsDraft=null;
const ingredientField=$('ingredients');
function draftIngredientLines(){return ingredientField.value.split(/\r?\n/).map(x=>x.trim()).filter(Boolean)}
function updateIngredientDisplay(){
  const present=draftIngredientLines().length>0;
  $('toggleIngredients').textContent='Ingredients';
  $('ingredientsLabel').classList.toggle('hidden',!present);document.querySelector('#editor .editor')?.refreshIndicators?.();
}
function displayIngredients(open,remember=true){
  $('editorIngredientsSection').open=open;
  $('ingredientsPanel').classList.toggle('hidden',!open);
  updateIngredientDisplay();
}
function applyImportedRecipeDraft(details){
 if(!details)return;importedRecipeDetailsDraft={...(importedRecipeDetailsDraft||{}),...details};
 if(!$('name').value.trim()&&details.name)$('name').value=details.name;
 if(!$('recipeInstructions').value.trim()&&details.instructions?.length)$('recipeInstructions').value=instructionEditorText(details.instructions);
 if(!$('recipeNotes').value.trim()&&details.notes)$('recipeNotes').value=details.notes;
 for(const id of ['recipeInstructions','recipeNotes'])$(id)?.dispatchEvent(new Event('input',{bubbles:true}));/* v810: boxes grow after an import */
 for(const [field,key] of [['prep','prep'],['totaltime','total'],['marinate','marinate']])if(!$(field).value.trim()&&details[key]!==''&&details[key]!=null)$(field).value=String(details[key]);
 if(!$('servings').value.trim()&&details.servings){$('servings').value=String(details.servings);$('servings').dispatchEvent(new Event('input',{bubbles:true}))}
}
function mergeIngredientDraft(lines){
  const merged=uniqueIngredientLines([...draftIngredientLines(),...lines],Infinity);
  ingredientField.value=merged.join('\n');
  updateIngredientDisplay();ingredientField.dispatchEvent(new Event('input',{bubbles:true}));
}
ingredientField.addEventListener('input',updateIngredientDisplay);
updateIngredientDisplay();
$('toggleIngredients').onclick=()=>displayIngredients(true);
$('hideIngredients').onclick=()=>displayIngredients(false);$('editorIngredientsSection').addEventListener('toggle',()=>displayIngredients($('editorIngredientsSection').open,false));displayIngredients(false,false);installInstructionPhotoControls(m);
$('ingredientLinkButton').onclick=async()=>{
  const recipeUrl=$('url').value.trim();
  let importUrl=null,choice='other';
  if(recipeUrl){
    choice=await selectIngredientImportSource(true);
    if(!choice||editId!==m.id)return;
    importUrl=choice==='recipe'?recipeUrl:await requestIngredientSourceUrl(ingredientImportUrl,true);
  }else{
    // No saved recipe URL: go straight to link entry; don't display a
    // disabled "Import from recipe link" choice.
    importUrl=await requestIngredientSourceUrl(ingredientImportUrl,false);
    if(!importUrl||editId!==m.id)return;
    const useAsRecipe=await askUseIngredientLinkAsRecipe();
    if(editId!==m.id)return;
    if(useAsRecipe)$('url').value=importUrl;
  }
  if(!importUrl||editId!==m.id)return;
  const progress=showImportProgressDialog();
  try{
    const result=await Promise.race([importIngredientsFromWebsite(importUrl,progress.signal).then(lines=>({lines})),progress.cancelled]);
    if(!result.cancelled&&editId===m.id&&ingredientField.isConnected){
      mergeIngredientDraft(result.lines.map(cleanImportedIngredientDescriptors));
      applyImportedRecipeDraft(result.lines.recipeDetails);
      // The import source remains independently editable from the recipe URL.
      ingredientImportUrl=choice==='other'?importUrl:'';
      const notice=websiteImportWarning(result.lines);if(notice)showAppMessage(notice);
    }
  }catch(e){
    if(!progress.signal.aborted&&editId===m.id)showAppMessage(e.message||'Ingredients could not be imported. You can type them manually.');
  }finally{progress.close()}
};
// v435: import a whole recipe into this (new, empty) recipe - from the row under the name, or when a link is
// added under 'No recipe link'. Fills only empty fields, then opens Recipe so the result can be checked.
function wholeRecipeIsEmpty(){return !ingredientField.value.trim()&&!$('recipeInstructions').value.trim()}
function finishWholeRecipeImport(notice){
  document.querySelector('#editor .editor')?.refreshCard?.();revealViewedRecipeEditing();if(notice)setTimeout(()=>showAppMessage(notice),200);
}
async function importWholeRecipeFromLink(url){
  url=url||await requestIngredientSourceUrl('',false,'Import recipe from link');
  if(!url||editId!==m.id)return;
  const progress=showImportProgressDialog('Importing recipe from website…');
  try{
    const result=await Promise.race([importIngredientsFromWebsite(url,progress.signal).then(lines=>({lines})),progress.cancelled]);
    if(result.cancelled||editId!==m.id||!ingredientField.isConnected)return;
    if(!$('url').value.trim()){$('url').value=url;$('url').dispatchEvent(new Event('input',{bubbles:true}))}
    mergeIngredientDraft(result.lines.map(cleanImportedIngredientDescriptors));applyImportedRecipeDraft(result.lines.recipeDetails);
    progress.close();finishWholeRecipeImport(websiteImportWarning(result.lines));
  }catch(e){
    if(!progress.signal.aborted&&editId===m.id)showAppMessage(e.message||'The recipe could not be imported. You can type it in instead.');
  }finally{progress.close()}
}
async function importWholeRecipeFromPhoto(file){
  if(!file||!file.type.startsWith('image/'))return;
  const progress=showImportProgressDialog('Reading recipe from photo…');let deadline=null;
  try{
    const timedOut=new Promise(resolve=>{deadline=setTimeout(()=>resolve({timedOut:true}),60000)});
    const result=await Promise.race([(async()=>{if(await ingredientPhotoIsBlank(file))return {blank:true};if(progress.signal.aborted)return {cancelled:true};return {text:await recognizeIngredientPhoto(file,progress.signal)}})(),progress.cancelled,timedOut]);
    if(result.timedOut)progress.abort();progress.close();
    if(result.cancelled||editId!==m.id||!ingredientField.isConnected)return;
    if(result.timedOut){await showAppMessage('The photo could not be read in time. Try a closer, clearer photo.');return}
    const text=String(result.text||'').trim();
    if(result.blank||!text){await showAppMessage('No readable text was found in this photo. Try a clearer photo.');return}
    const details=extractCompleteRecipe(text)||recipeTextSections(text),ingredients=(details.ingredients||[]).map(cleanPhotoIngredientLine).filter(Boolean);
    if(!ingredients.length&&!details.instructions?.some(block=>block.type==='step')){await showAppMessage('No recipe could be read from this photo. Try a clearer photo, or use the buttons beside Ingredients and Steps.');return}
    if(!details.name)details.name=recipeTextTitleGuess(text);
    mergeIngredientDraft(ingredients);applyImportedRecipeDraft(details);
    finishWholeRecipeImport('Recipes read from a photo can have mistakes. Please check the name, ingredients and steps before saving.');
  }catch(e){
    if(!progress.signal.aborted&&editId===m.id)showAppMessage(e.message||'The photo could not be read.');
  }finally{clearTimeout(deadline);progress.close()}
}
{const editorRoot=document.querySelector('#editor .editor');if(editorRoot){editorRoot.wholeRecipeImport=(kind,file)=>kind==='link'?importWholeRecipeFromLink():importWholeRecipeFromPhoto(file);editorRoot.wholeRecipeIsEmpty=wholeRecipeIsEmpty}}
// v436: the 'Import the recipe from this link?' offer on the recipe link box was removed (the Import row covers it).
async function importFromIngredientPhoto(file){
  if(!file||!file.type.startsWith('image/'))return;
  const progress=showImportProgressDialog('Reading ingredients from photo…');
  let deadline=null;
  try{
    // OCR can hang for an empty or extremely difficult picture on some phones.
    // Finish with a useful message instead of leaving the progress box open.
    const timedOut=new Promise(resolve=>{
      deadline=setTimeout(()=>resolve({timedOut:true}),60000);
    });
    const result=await Promise.race([
      (async()=>{
        if(await ingredientPhotoIsBlank(file))return {blank:true};
        if(progress.signal.aborted)return {cancelled:true};
        return {text:await recognizeIngredientPhoto(file,progress.signal)};
      })(),
      progress.cancelled,
      timedOut
    ]);
    if(result.timedOut)progress.abort();
    progress.close();
    if(result.cancelled||editId!==m.id||!ingredientField.isConnected)return;
    if(result.timedOut){
      await showAppMessage('The photo could not be read in time. Try a closer photo of the ingredients or enter them manually.');
      return;
    }
    if(result.blank){
      await showAppMessage('No readable ingredients found in that photo. Try a photo containing an ingredient list.');
      return;
    }
    const originalText=String(result.text||'').trim();
    if(!originalText){await showAppMessage('No readable text was found in the photo. Try a clearer picture or enter ingredients manually.');return}
    const extracted=extractPhotoIngredientLines(originalText);
    if(!extracted.lines.length){await showAppMessage('No clear ingredient list was found. Try a close-up photo of just the ingredients, or enter them manually.');return}
    const reviewed=await reviewPhotoIngredients(extracted.lines.join('\n'),originalText);
    if(reviewed!==null&&editId===m.id&&ingredientField.isConnected){mergeIngredientDraft(reviewed.split(/\r?\n/));applyImportedRecipeDraft(recipeTextSections(originalText))}
  }catch(e){
    progress.close();
    if(!progress.signal.aborted&&editId===m.id)await showAppMessage('Photo ingredients could not be read. Check your connection or enter them manually.');
  }finally{
    if(deadline!==null)clearTimeout(deadline);
    progress.close();
  }
}
$('ingredientGalleryInput').onchange=e=>{const file=e.target.files?.[0];e.target.value='';if(file)importFromIngredientPhoto(file)};
$('ingredientCameraInput').onchange=e=>{const file=e.target.files?.[0];e.target.value='';if(file)importFromIngredientPhoto(file)};
$('ingredientPhotoButton').onclick=()=>$('ingredientGalleryInput').click();
$('ingredientCameraButton').onclick=()=>$('ingredientCameraInput').click();
installRecipeIngredientLinkEditor(m);
const indicatorRoot=document.querySelector('#editor .editor');
indicatorRoot.refreshIndicators=event=>{
 if(event?.target.closest?.('#recipeStatus'))return;
 const names=servingDraft.sides.map(side=>side.type==='simple'?side.name:meals.find(meal=>String(meal.id)===String(side.mealId||side.recipeId))?.name||'Mixed side'),linked=new Set(linkedMealDraft.map(String)),count=meals.filter(record=>linked.has(String(record.id))).length;
 const values={serve:names.length===1?names[0]:names.length?names.length+' selected':'',linked:count?count+' linked':'',recipe:[$('ingredients').value,$('recipeInstructions').value,$('url').value,$('editNeedsTweakingNote').value].some(value=>value.trim())||$('editNeedsTweaking').checked?'Added':'',notes:$('recipeNotes').value.trim()||$('recipeMakeAhead').readDraft().length?'Added':''};
 for(const [key,value]of Object.entries(values)){const label=indicatorRoot.querySelector('[data-editor-summary="'+key+'"]');if(label&&label.textContent!==value)label.textContent=value}
};
indicatorRoot.addEventListener('input',indicatorRoot.refreshIndicators);indicatorRoot.addEventListener('change',indicatorRoot.refreshIndicators);indicatorRoot.refreshIndicators();
const savedEditorDraft={name:$('name').value,prep:$('prep').value,total:$('totaltime').value,marinate:$('marinate').value,servings:$('servings').value,ingredients:$('ingredients').value,instructions:$('recipeInstructions').value,notes:$('recipeNotes').value,url:$('url').value,serveWith:JSON.stringify(serveWithDraft),simpleSides:JSON.stringify(simpleSidesDraft),linked:JSON.stringify(linkedMealDraft),tasks:JSON.stringify($('recipeMakeAhead').readDraft()),adjusting:$('editNeedsTweaking').checked,adjustingNote:$('editNeedsTweakingNote').value};
const persistenceEditor=document.querySelector('#editor .editor');
const captureEditorRecoveryDraft=()=>({recipeId:String(m.id),rawControls:[...persistenceEditor.querySelectorAll('input:not([type=file]),textarea,select')].map(el=>({id:el.id,name:el.name,value:el.value,checked:el.checked})),originalRecipe:JSON.parse(JSON.stringify(m)),fields:Object.fromEntries(['name','prep','totaltime','marinate','servings','ingredients','recipeInstructions','recipeNotes','url','editNeedsTweakingNote'].map(id=>[id,$(id)?.value??''])),rotation:$('rotation')?.checked,needsTweaking:$('editNeedsTweaking')?.checked,memberships:JSON.parse(JSON.stringify(editorMembershipDraft)),newGroups:pendingEditorGroups.filter(cat=>editorDraftCategories.includes(cat)),serveWith:[...serveWithDraft],simpleSides:copySimpleSides(simpleSidesDraft),linkedMealIds:[...linkedMealDraft],makeAheadTasks:$('recipeMakeAhead')?.readDraft?.()||[],ingredientStepLinks:$('recipeIngredientLinks')?.captureRecoveryDraft?.(),ingredientImportUrl,importedRecipeDetails:importedRecipeDetailsDraft});
persistenceEditor.mealRecoveryDraft={ownerId:'recipe:'+m.id,kind:'recipe-editor',capture:captureEditorRecoveryDraft,dirty:editorHasPendingChanges,save:()=>$('save')?.onclick?.(),discard:()=>$('cancel')?.onclick?.()};
// Use a current editor handler for Retry Save. A confirmation must not commit an older draft.
let persistenceEditorSaving=false;
$('save').onclick=async()=>{
  {const pending=$('recipeIngredientLinks')?.commitPendingPicker?.();if(typeof pending==='string'){await showAppMessage(pending);return}}
 if(persistenceEditorSaving)return;
 persistenceEditorSaving=true;
 try{
  const validatedDraftFingerprint=JSON.stringify(captureEditorRecoveryDraft());
  // Check all time inputs before mutating any stored meal data.
  const prepInput=parseDurationInput($('prep').value);
  const totalInput=parseDurationInput($('totaltime').value);
  const marinateInput=parseMarinateInput($('marinate').value);
  if(Number.isNaN(prepInput)||Number.isNaN(totalInput)||Number.isNaN(marinateInput)){
    const field=Number.isNaN(prepInput)?$('prep'):Number.isNaN(totalInput)?$('totaltime'):$('marinate');
    await showAppMessage('Please enter a valid time, such as 30 min, 2 hrs, 1 hr 30 min, or a marinate range like 30 min - 3 hrs.');
    revealMealEditorField(field);return;
  }
  // Serving size: optional whole number (v430).
  const servingsText=$('servings').value.trim(),servingsValue=servingsText===''?null:Number(servingsText);
  if(servingsText!==''&&!(/^\d{1,3}$/.test(servingsText)&&servingsValue>=1)){await showAppMessage('Enter the number of servings as a whole number, such as 4.');revealMealEditorField($('servings'));return}
  const prepValue=prepInput===null?'':String(prepInput);
  const totalValue=totalInput===null?'':String(totalInput);
  const marinateValue=marinateInput===null?'':$('marinate').value.trim();
  const nextNeedsTweaking=$('editNeedsTweaking').checked,nextTweakingNote=$('editNeedsTweakingNote').value===String(m.needsTweakingNote||'')?String(m.needsTweakingNote||''):$('editNeedsTweakingNote').value.trim();
  const originalIngredients=Array.isArray(m.ingredients)?m.ingredients:[];
  const nextIngredients=draftIngredientLines();
  const nextInstructions=$('recipeInstructions').value===instructionEditorText(m.instructions)?instructionBlocks(m.instructions):instructionBlocks($('recipeInstructions').value);
  const nextNotes=$('recipeNotes').value===String(m.notes||'')?String(m.notes||''):$('recipeNotes').value.trim();
  const nextIngredientLinks=$('recipeIngredientLinks').getLinks({...m,ingredients:nextIngredients,instructions:nextInstructions});
  const cookValue=prepValue===String(m.prep??'')&&totalValue===String(m.total!==undefined&&m.total!==''?m.total:(m.prep!==''||m.cook!==''?(Number(m.prep)||0)+(Number(m.cook)||0):''))?(m.cook??''):'';

  const nextMakeAhead=$('recipeMakeAhead').readDraft();if(!$('recipeMakeAhead').validDraft()){await showAppMessage('Enter a valid reminder time: positive hours or days, or 0 days for the same day (up to 36600 days).');revealMealEditorField($('recipeMakeAhead'));return}
  const next={...m,name:$('name').value.trim()||'Untitled meal',prep:prepValue,total:totalValue,marinate:marinateValue,cook:cookValue,url:$('url').value.trim(),ingredientImportUrl,ingredients:nextIngredients,instructions:nextInstructions,notes:nextNotes,linkedMealIds:[...linkedMealDraft],serveWith:[...serveWithDraft]};{const tagSec=$('editorTagsSection'),nextTags=tagSec?.readTags?tagSec.readTags():null;if(nextTags&&JSON.stringify(nextTags)!==JSON.stringify(recipeLabels(m)))next.labels=nextTags}/* v558: tags */if(simpleSidesDraft.length||Object.hasOwn(m,'simpleSides'))next.simpleSides=copySimpleSides(simpleSidesDraft);if(JSON.stringify(servingDraft.sides)!==initialServeRules){const rules=servingDraft.sides.filter(side=>side.always!==false).map(side=>side.type==='fixed'?{id:side.id,type:'fixed',recipeId:String(side.mealId||side.recipeId),always:true}:side.type==='rotating'?{id:side.id,type:'rotating',groupIds:[...side.groupIds],always:true}:{id:side.id,type:'simple',name:side.name,ingredients:copySimpleSides(side.ingredients),always:true});validateServingSides(m,rules.map(rule=>chooseServingRule(mealPlans.find(p=>p.id===activePlanId),{meal:m},rule)));if(servingDefinitionSignature(rules)!==servingDefinitionSignature(servingRules(m)))next.serveWithEntriesV1=rules}
  if(servingsValue===null)delete next.servings;else next.servings=servingsValue;
  if(next.url!==String(m.url||'')){next.originalRecipeUrl=next.url;next.recipeSourceHidden=!next.url}
  if(nextIngredientLinks.length||Array.isArray(m.ingredientStepLinks))next.ingredientStepLinks=nextIngredientLinks;
  if(importedRecipeDetailsDraft?.recipeImportReferences?.length||$('recipeInstructions').recipeImportReferences?.length)next.recipeImportReferences=mergeRecipeImportReferences(m.recipeImportReferences||[],importedRecipeDetailsDraft?.recipeImportReferences||[],$('recipeInstructions').recipeImportReferences||[]);if(importedRecipeDetailsDraft?.originalRecipeUrl)next.originalRecipeUrl=importedRecipeDetailsDraft.originalRecipeUrl;
  if(nextMakeAhead.length||Array.isArray(m.makeAheadTasks))next.makeAheadTasks=nextMakeAhead;
  if(nextNeedsTweaking)next.needsTweaking=true;else delete next.needsTweaking;
  if(nextTweakingNote||nextNeedsTweaking||Object.hasOwn(m,'needsTweakingNote'))next.needsTweakingNote=nextTweakingNote;else delete next.needsTweakingNote;
  if($('rotation').checked&&recipeStatus(m)!=='rotation'&&!m._scheduledEditorDraft&&!await confirmRegularsMove([{...m,ingredients:nextIngredients}]))return;
  if(!persistenceEditor.isConnected||editId!==m.id)return;
  const removed=editorMembershipDraft.filter(draft=>draft.id!==null&&!draft.cat&&meals.some(record=>String(record.id)===String(draft.id)&&record.cat)).map(draft=>String(draft.id)),scheduled=mealPlans.flatMap(plan=>getDisplayedWeekdayMealsForPlan(plan)).some(entry=>removed.includes(String(entry.meal.id))),referenced=meals.some(record=>(record.linkedMealIds||[]).some(id=>removed.includes(String(id))));
  if(removed.length&&(scheduled||referenced)&&await appDialog('Remove from group?',null,'tracking-remove',[],'Only this recipe’s selected group memberships will be removed. The recipe stays in your collection. If it has no groups left, it moves to Unassigned. Scheduled slots and references use the existing replacement and cleanup rules.')!==true)return;
  if(!persistenceEditor.isConnected||editId!==m.id)return;
  if(JSON.stringify(captureEditorRecoveryDraft())!==validatedDraftFingerprint){await showAppMessage('Your draft changed while confirmation was open. Your latest changes are still here; save again to validate them.');return}
  const fields=sharedRecipeChanges(m,next);for(const [field,key]of [['name','name'],['marinate','marinate'],['servings','servings'],['ingredients','ingredients'],['instructions','recipeInstructions'],['notes','recipeNotes'],['url','url']])if($(key).value===savedEditorDraft[field])delete fields[field];if($('prep').value===savedEditorDraft.prep&&$('totaltime').value===savedEditorDraft.total){delete fields.prep;delete fields.total;delete fields.cook}if(JSON.stringify(simpleSidesDraft)===savedEditorDraft.simpleSides)delete fields.simpleSides;if(JSON.stringify(serveWithDraft)===savedEditorDraft.serveWith)delete fields.serveWith;if(JSON.stringify(linkedMealDraft)===savedEditorDraft.linked)delete fields.linkedMealIds;if(JSON.stringify(nextMakeAhead)===savedEditorDraft.tasks)delete fields.makeAheadTasks;if($('editNeedsTweaking').checked===savedEditorDraft.adjusting&&$('editNeedsTweakingNote').value===savedEditorDraft.adjustingNote){delete fields.needsTweaking;delete fields.needsTweakingNote}if(!$('recipeIngredientLinks').hasChanges()&&!fields.ingredients&&!fields.instructions)delete fields.ingredientStepLinks;
  if(newRecipeDraftId===m.id){fields.keepAsIdea=!$('rotation').checked;if(m._scheduledEditorDraft)fields._scheduledEditorDraft=undefined}
  if(scheduledMealEditor?.draftId===m.id){next.recipeStatus=$('recipeStatus').dataset.status;try{saveScheduledMealEditor(next,editorMembershipDraft,$('rotation').checked)}catch(error){await showAppMessage('Meal could not be saved: '+error.message+' Your draft is still open.')}return}
  const preferredSides=Object.hasOwn(fields,'serveWith')?await preparePreferredSideChanges(m,fields.serveWith):[];
  if(!persistenceEditor.isConnected||editId!==m.id||JSON.stringify(captureEditorRecoveryDraft())!==validatedDraftFingerprint){await showAppMessage('Your draft changed. Save again to validate the latest preferences.');return}
  try{applyRecipeBulk([String(m.id)],{}, {render:false,preferredSides,editor:{sourceId:String(m.id),...(()=>{const remap=$('recipeIngredientLinks').ingredientRemap,keys=new Set(nextIngredients.map(ingredientKey)),kept=Object.fromEntries(Object.entries(remap||{}).filter(([from,parts])=>!keys.has(ingredientKey(from))&&parts.every(t=>keys.has(ingredientKey(t)))));return Object.keys(kept).length?{ingredientRemap:kept}:{}})(),...(servingDraft.target&&JSON.stringify(servingDraft.sides)!==initialServeRules?{servingTarget:servingDraft.target,servingSidesDraft:servingDraft.sides}:{}),memberships:editorMembershipDraft.map(draft=>({...draft})),newGroups:pendingEditorGroups.filter(cat=>editorDraftCategories.includes(cat)),fields,rotation:$('rotation').checked,status:$('recipeStatus').hidden?null:$('recipeStatus').dataset.status,preserveStatus:$('recipeStatus').hidden}})}catch(e){await showAppMessage('Recipe could not be saved: '+e.message+' Your draft is still open.');return}
  let saved=meals.find(record=>String(record.id)===String(m.id));
  const aiReturn=!!saved?.aiReturnToGroups;if(aiReturn){delete saved.aiReturnToGroups;persist()}
  const aiNewRecipe=aiReturn&&saved&&!saved.aiReplacesRecipeId?saved:null;
  if(saved?.aiReplacesRecipeId){const target=aiFindRecipe(saved.aiReplacesRecipeId);if(mergeAiReplacement(saved))saved=target}
  const chooseFirstGroup=newRecipeDraftId===m.id&&saved?.cat===''&&meals.length===1;
  if(newRecipeDraftId===m.id){
   newRecipeDraftId=null;
   if(saved?.cat===''&&mealEditorReturnView){
    mealEditorReturnView={...mealEditorReturnView,view:'groups',expandedCategories:[''],expansionInitialized:true,scroll:0};
    mealEditorReturnScroll=0;
   }
  }
  editorCategoryBaseline=null;editorDraftCategories=null;editId=null;if(tutorialStage==='editing')setTutorialStage('3');restoreMealEditorScroll();
  // Tidy Part 2: when Tidy reopens after a Fill in, skip the scroll-and-highlight so there is no blip before it.
  if(aiReturn&&saved&&!chooseFirstGroup&&!(typeof tidyFillReturnPending!=='undefined'&&tidyFillReturnPending))setTimeout(()=>locateRecipeInGroups(saved),0);
  if(aiNewRecipe)setTimeout(()=>showServingUndoToast('Saved '+(aiNewRecipe.name||'recipe'),null,()=>openSavedMealRecipe(aiNewRecipe)),50);
  if(chooseFirstGroup)chooseGroupForFirstMeal(saved);
  else if(saved&&importedRecipeDetailsDraft?.recipeImportReferences?.length)recipeImportNotice('Related recipe references were found. No new links have been selected.',[saved]);

 }finally{persistenceEditorSaving=false}
};
$('cancel').onclick=()=>{mealPersistence.cancelOwner('recipe:'+m.id);rollbackEditorCategories();editId=null;if(tutorialStage==='editing')setTutorialStage('2');restoreMealEditorScroll()};$('delete').onclick=async()=>{const choice=await confirmDeleteRecipes([String(m.id)]);if(!choice)return;try{deleteRecipesToBin(choice,{render:false})}catch(e){await showAppMessage('Recipe could not be deleted: '+e.message);return}if(newRecipeDraftId===m.id)newRecipeDraftId=null;const deletedCat=m.cat;editorCategoryBaseline=null;editorDraftCategories=null;editId=null;restoreMealEditorScroll();
  // The page is shorter now: if the group's remaining rows ended up scrolled above the screen, bring them back into view.
  setTimeout(()=>{if(editId!==null)return;const card=[...document.querySelectorAll('.master-category-card')].find(el=>el.dataset.category===deletedCat);if(!card)return;const r=card.getBoundingClientRect();if(r.bottom<innerHeight*0.35)window.scrollBy({top:r.bottom-innerHeight*0.7,behavior:'instant'})},200)};installEditableMealCard(m);decorateScheduledMealEditor()}function installEditableMealCard(meal){
 const root=document.querySelector('#editor .editor'),fields=root.querySelector('.meal-editor-fields');let card=mealEditorRow();
 if(card){const anchor=document.createElement('div');anchor.dataset.mealEditorAnchor=String(meal.id);card.before(anchor)}
 else{card=document.createElement('div');card.className='master-category-meal';card.dataset.mealId=String(meal.id);const info=document.createElement('div');info.className='master-meal-info';card.append(info)}
 card.classList.add('meal-card-edit-mode');card.querySelector(':scope>.recipe-up-next-star')?.remove();const tint=getComputedStyle(card).backgroundColor;card.style.setProperty('--meal-edit-field','color-mix(in srgb, '+tint+' 55%, white)');fields.prepend(card);const info=card.querySelector('.master-meal-info');
 const nameInput=$('name'),nameLabel=root.querySelector('label[for="name"]');nameLabel?.remove();nameInput.setAttribute('aria-label','Meal name');
 const nameSlot=document.createElement('div');nameSlot.className='meal-card-name-field';const nameButton=document.createElement('button');nameButton.type='button';nameButton.className='master-category-meal-name meal-card-field-button';nameButton.setAttribute('aria-label','Edit meal name');const nameText=document.createTextNode('');nameButton.append(nameText);nameSlot.append(nameInput);/* v758: the name is always a wrapping text box, so a tap lands on any word */
 const warning=document.createElement('span');warning.className='meal-card-adjusting-warning';warning.innerHTML=needsTweakingIconSvg();warning.setAttribute('aria-label','Needs Adjusting');nameSlot.append(warning);
 const times=document.createElement('div');times.className='times meal-card-times';const bindings=[];
 function bind(input,button,title,caption){
  input.hidden=true;input.setAttribute('aria-label',title);button.onclick=()=>open();
  const slot=input.parentElement?.classList.contains('meal-card-time-field')?input.parentElement:null;
  const close=()=>{if(input.hidden)return;input.hidden=true;button.hidden=false;if(slot)slot.style.minWidth='';root.querySelector('.time-keyboard-tools')?.classList.add('hidden');refresh()};
  // Keep the chip at its closed width while typing, so the row never re-wraps under a tap (v430).
  const open=()=>{for(const other of bindings)other.close();if(slot&&!button.hidden)slot.style.minWidth=button.getBoundingClientRect().width+'px';input.hidden=false;button.hidden=true;input.focus({preventScroll:true});input.select()};
  input.revealCardField=open;input.addEventListener('blur',event=>{if(!event.relatedTarget?.closest?.('.time-keyboard-tools'))close()});input.addEventListener('keydown',event=>{if(['Enter','Escape'].includes(event.key)){event.preventDefault();event.stopPropagation();close();button.focus({preventScroll:true})}});
  bindings.push({input,button,caption,close,open});return open;
 }
 const fitName=()=>{nameInput.style.height='auto';if(nameInput.scrollHeight)nameInput.style.height=nameInput.scrollHeight+nameInput.offsetHeight-nameInput.clientHeight+'px'};
 const nameOpen=nameInput.revealCardField=()=>nameInput.focus({preventScroll:true});
 nameInput.addEventListener('keydown',event=>{if(event.key==='Enter'){event.preventDefault();nameInput.blur()}});
 nameInput.addEventListener('input',()=>{const flat=nameInput.value.replace(/[\r\n]+/g,' ');if(flat!==nameInput.value)nameInput.value=flat;fitName()});
 new ResizeObserver(()=>requestAnimationFrame(fitName)).observe(nameSlot);
 for(const [id,title,caption]of [['prep','Prep time','prep'],['totaltime','Total time','total'],['marinate','Marinate time','marinate'],['servings','Servings','serves']]){
  const input=$(id);root.querySelector('label[for="'+id+'"]')?.remove();const slot=document.createElement('span');slot.className='meal-card-time-field';const button=document.createElement('button');button.type='button';button.className='meal-card-field-button';button.setAttribute('aria-label','Edit '+title.toLowerCase());slot.append(button,input);times.append(slot);bind(input,button,title,caption);
 }
 root.querySelector('.time-editor-grid')?.remove();const keyboard=root.querySelector('.time-keyboard-tools');keyboard?.addEventListener('pointerdown',event=>{if(event.target.closest('button'))event.preventDefault()});
 const cooked=info.querySelector('.meal-last-cooked');info.replaceChildren(nameSlot,times);
 // v435: on a new, empty recipe, import the whole recipe from a link, a photo or the camera.
 const importRow=document.createElement('div');importRow.className='meal-card-import';
 if(!(meal.ingredients||[]).some(x=>String(x).trim())&&!instructionBlocks(meal.instructions).some(b=>b.type==='step')){
  const label=document.createElement('span');label.className='meal-card-import-label';label.textContent='Import recipe';importRow.append(label);
  for(const [kind,source,title] of [['link','ingredientLinkButton','Import recipe from a website link'],['photo','ingredientPhotoButton','Import recipe from a photo']]/* v810 (S154): one photo icon */){
   const button=document.createElement('button');button.type='button';button.className='ingredient-tool';button.title=title;button.setAttribute('aria-label',title);button.innerHTML=$(source)?.innerHTML||'';
   if(kind==='link')button.onclick=()=>root.wholeRecipeImport?.('link');
   else{const input=document.createElement('input');input.type='file';input.accept='image/*';input.hidden=true;if(kind==='camera')input.setAttribute('capture','environment');input.onchange=()=>{const file=input.files?.[0];input.value='';if(file)root.wholeRecipeImport?.('photo',file)};button.onclick=()=>input.click();importRow.append(input)}
   importRow.append(button);
  }
  nameSlot.before(importRow); // v436: above the name - import first, or type a name below
 }if(keyboard)times.append(keyboard);const rotationControl=root.querySelector('#recipeStatus');if(rotationControl)info.append(rotationControl);if(cooked)info.append(cooked);
 if(newRecipeDraftId!==meal.id&&!meal._scheduledEditorDraft){const cookedEdit=document.createElement('button');cookedEdit.type='button';cookedEdit.className='meal-editor-last-cooked';const live=()=>meals.find(record=>record.id===meal.id)||meal;const sync=()=>{setLastCookedValue(cookedEdit,live());cookedEdit.setAttribute('aria-label',cookedEdit.textContent+' — Edit last cooked date')};sync();cookedEdit.onclick=()=>editMealCookedDate(live(),sync);info.append(cookedEdit)}
 function refresh(){
  nameText.data=nameInput.value.trim()||'Untitled meal';fitName();warning.hidden=!$('editNeedsTweaking').checked;if(importRow.isConnected)importRow.hidden=root.wholeRecipeIsEmpty?!root.wholeRecipeIsEmpty():false;
  for(const item of bindings)if(item.caption){const value=item.input.value.trim(),parsed=item.caption==='marinate'||item.caption==='serves'?null:parseDurationInput(value);if(item.caption==='serves'){item.button.textContent=value?'serves '+value:'— serves';continue}item.button.textContent=(value?(item.caption==='marinate'?(displayMarinateTime(value)||value):Number.isFinite(parsed)?time(parsed):value):'—')+' '+item.caption}
 }
 // v436: mark chips that wrapped onto a later line so they keep their own width (no full-width 'serves').
 const markWrapped=()=>{if(!root.isConnected){window.removeEventListener('resize',relayout);return}const chips=[...times.children];chips.forEach(chip=>chip.classList.remove('meal-card-time-wrapped'));const top=chips[0]?.offsetTop;for(const chip of chips)if(chip.offsetTop>top+2)chip.classList.add('meal-card-time-wrapped')};
 const relayout=()=>requestAnimationFrame(markWrapped);root.addEventListener('input',relayout);root.addEventListener('focusout',relayout);window.addEventListener('resize',relayout);relayout();
 root.addEventListener('input',refresh);root.addEventListener('change',refresh);root.refreshCard=refresh;
 const originalRefresh=root.refreshIndicators;root.refreshIndicators=()=>{originalRefresh?.();refresh()};refresh();if(!meal.name?.trim())nameOpen();
}
/* v808 (O22): a recipe opens in a full-page editor (not a one-time meal dialog, a spice mix or the Leftovers card) */
function mealEditorIsPage(){const m=meals.find(x=>x.id===editId);return !!m&&!scheduledMealEditor&&!m.spiceMix&&!m.leftoversCard}
function setupFullPageEditor(){
 const editor=$('editor'),root=editor.querySelector('.editor'),fields=root?.querySelector('.meal-editor-fields');if(!fields||root.dataset.fullPage)return;root.dataset.fullPage='1';
 if(!fields.querySelector('.meal-editor-page-title')){const h=document.createElement('h2');h.className='meal-editor-page-title';h.textContent=newRecipeDraftId===editId?'New recipe':'Edit recipe';fields.prepend(h)}
 const keep=[...root.querySelectorAll('details[data-editor-section=recipe],details[data-editor-section=notes],details[data-editor-section=tags],#editorIngredientsSection,#editorInstructionsSection,#editorNotesSection,#editorTagsSection,#recipeMakeAhead')];
 for(const d of keep){d.open=true;d.classList.add('meal-editor-fixed-open');d.querySelector(':scope>summary')?.addEventListener('click',e=>{if(!e.target.closest('button'))e.preventDefault()})}
 $('instructionsPanel')?.classList.remove('hidden');$('ingredientsPanel')?.classList.remove('hidden');$('recipeIngredientLinks')?.showIngredientText?.();
 /* v810 (S154): Notes above To-dos; Meal Groups just above Tags; Import recipe out of the name card */
 {const notes=$('editorNotesSection'),todo=$('recipeMakeAhead');if(notes&&todo&&todo.compareDocumentPosition(notes)&Node.DOCUMENT_POSITION_FOLLOWING)todo.before(notes)}
 {const tags=root.querySelector('details[data-editor-section=tags]'),rows=$('categoryRows'),head=rows?.previousElementSibling;if(tags&&rows&&head?.classList.contains('meal-group-editor-heading')){tags.before(head);tags.before(rows)}}
 {const card=fields.querySelector('.meal-card-edit-mode'),imp=card?.querySelector('.meal-card-import');if(imp)card.before(imp);const bg=card&&getComputedStyle(card).backgroundColor;if(card&&(!bg||bg==='rgba(0, 0, 0, 0)'||bg==='rgb(255, 255, 255)'))card.classList.add('meal-editor-plain-card')}
 const grow=t=>{if(!t.isConnected||!t.offsetWidth)return;t.style.height='auto';t.style.height=t.scrollHeight+2+'px'};/* v810 (S152): CSS max-height caps it at half the screen; past that the box scrolls */
 for(const t of fields.querySelectorAll('#ingredients,#recipeInstructions,#recipeNotes')){t.classList.add('meal-editor-grow');t.addEventListener('input',()=>grow(t));let w=0;new ResizeObserver(()=>{if(t.offsetWidth!==w){w=t.offsetWidth;grow(t)}}).observe(t);requestAnimationFrame(()=>grow(t))}
}
function scrollFullPageEditorTo(kind){
 const go=()=>{const e=$('editor'),sec=$(kind==='steps'?'editorInstructionsSection':'editorIngredientsSection');if(!e||!sec)return;e.scrollTop+=sec.getBoundingClientRect().top-e.getBoundingClientRect().top-8};
 stopMealEditorPositioning();requestAnimationFrame(go);setTimeout(go,200);
}
function placeEditorInline(){
 if(scheduledMealEditor?.dialog){$('editor').classList.remove('meal-editor-page');scheduledMealEditor.dialog.panel.append($('editor'));return}
 if(mealEditorIsPage()){const e=$('editor');e.classList.add('meal-editor-page');if(e.parentNode!==document.body||e.nextElementSibling!==$('list'))document.body.insertBefore(e,$('list'));setupFullPageEditor();return}
 $('editor').classList.remove('meal-editor-page');
 const editor=$('editor'),row=document.querySelector('[data-meal-editor-anchor="'+editId+'"]')||mealEditorRow();
 if(row&&row.parentNode&&!editor.contains(row))row.insertAdjacentElement('afterend',editor);
 else if(editor.parentNode!==document.body)document.body.insertBefore(editor,$('list'));
}

// v583: the Meals page title names the tab: This Week's Breakfasts / Lunches / Dinners (the old default tab name 'Meal Plan' keeps Meals).
function mealPlanTitleNoun(){const name=String(mealPlans.find(p=>p.id===activePlanId)?.name||'').trim();if(!name||/^meal plan$/i.test(name)||/^meals?$/i.test(name))return 'Meals';if(/s$/i.test(name))return name;if(/(ch|sh|x|z)$/i.test(name))return name+'es';if(/[^aeiou]y$/i.test(name))return name.slice(0,-1)+'ies';return name+'s'}
function render(){repairImportedRecipeSageLinks();if(!showTop&&!masterCategoriesView)setMasterCategoriesView(true);if(!showTop&&!masterExpansionInitialized){masterExpansionInitialized=true;masterExpandedCategories.clear();}persist();rememberCurrentView();renderTabs();repairLegacyCurrentPlanDates();renderMenu();renderList();if(editId){renderEditor();placeEditorInline()}else{$('editor').innerHTML='';const e=$('editor');if(e.parentNode!==document.body)document.body.insertBefore(e,$('list'))}requestAnimationFrame(showTutorialHint);requestRecipeImportResume()}document.addEventListener('contextmenu',e=>{if(!e.target.closest('input,textarea,select')){e.preventDefault();e.stopPropagation()}});document.addEventListener('selectstart',e=>{if(!e.target.closest('input,textarea,select'))e.preventDefault()});document.addEventListener('pointerdown',e=>{if(menuCat&&!$('catmenu').classList.contains('hidden')&&!$('catmenu').contains(e.target)&&!$('tabs').contains(e.target)){menuCat=null;renderMenu()}});
// Outside-tap handling for inline meal editors and both settings panels.
// A single tap should first close the open pane, then perform the tapped action.
// When there are edits, finish the confirmation before replaying that tap.
function editorHasPendingChanges(){
 if(editId===null||!document.querySelector('#editor .editor'))return false;
 if(scheduledMealEditor&&scheduledMealEditor.oneTime!==!!scheduledMealEditor.current)return true;
 const meal=meals.find(m=>m.id===editId);if(!meal)return false;
 const byId=id=>document.getElementById(id);
 const prep=parseDurationInput(byId('prep')?.value||'');
 const total=parseDurationInput(byId('totaltime')?.value||'');
 const storedTotal=meal.total!==undefined&&meal.total!==''?meal.total:(meal.prep!==''||meal.cook!==''?(Number(meal.prep)||0)+(Number(meal.cook)||0):'');
 const oldCats=[...new Set((meal.linkGroup?meals.filter(x=>x.linkGroup===meal.linkGroup):[meal]).map(x=>x.cat).filter(Boolean))].sort();
 const newCats=[...(editorDraftCategories||[])].sort();
 return (byId('name')?.value.trim()||'Untitled meal')!==(meal.name||'Untitled meal')||
   (Number.isNaN(prep)||String(prep??'')!==String(meal.prep??''))||
   (Number.isNaN(total)||String(total??'')!==String(storedTotal))||
   (byId('marinate')?.value.trim()||'')!==String(meal.marinate||'')||
   (byId('servings')?.value.trim()||'')!==String(meal.servings??'')||
   (byId('url')?.value.trim()||'')!==String(meal.url||'')||
   (!!byId('editorTagsSection')?.readTags&&JSON.stringify(byId('editorTagsSection').readTags())!==JSON.stringify(recipeLabels(meal)))||
   (byId('recipeInstructions')?.value||'')!==instructionEditorText(meal.instructions)||
   (byId('recipeNotes')?.value||'')!==String(meal.notes||'')||
   !!byId('editNeedsTweaking')?.checked!==(meal.needsTweaking===true)||
   ((byId('editNeedsTweakingNote')?.value||'')!==String(meal.needsTweakingNote||''))||
   JSON.stringify(byId('recipeMakeAhead')?.readDraft?.()||[])!==JSON.stringify(rawMakeAheadTasks(meal))||
   JSON.stringify(byId('serveWith')?.readServingDraft?.()||[])!==byId('serveWith')?.initialServingDraft||
   JSON.stringify(byId('serveWith')?.readDraft?.()||[])!==JSON.stringify(meal.serveWith||[])||
   JSON.stringify(byId('serveWith')?.readSimpleSides?.()||[])!==JSON.stringify(meal.simpleSides||[])||
   JSON.stringify(byId('editLinkedMeals')?.readDraft?.()||[])!==JSON.stringify(meal.linkedMealIds||[])||
   !!byId('recipeIngredientLinks')?.hasChanges?.()||!!byId('recipeIngredientLinks')?.hasPendingPicker?.()||
   byId('recipeStatus')?.dataset.status!==recipeStatus(meal)||
   JSON.stringify((byId('ingredients')?.value||'').split(/\r?\n/).map(x=>x.trim()).filter(Boolean))!==JSON.stringify((meal.ingredients||[]).map(removeIngredientListMarker).map(x=>String(x).trim()).filter(Boolean))||
   JSON.stringify(oldCats)!==JSON.stringify(newCats);
}
let replayingOutsidePaneClick=false;
// A tap on a recipe name while dismissing Settings must NOT also open its link.
// Other outside taps (switch view/category, select a tab, etc.) still take effect.
function isRecipeLinkOutsideTap(target){
 const name=target instanceof Element?target.closest('.mealname'):null;
 if(!name)return false;
 const row=name.closest('[data-meal-id]');
 const mealId=row?.dataset.mealId;
 const meal=mealId===undefined?null:meals.find(m=>String(m.id)===mealId);
 return !!(meal&&meal.url);
}
function performOutsideAction(originalTarget){
 // Use the original control's handler: it retains its delegated/closure action
 // even if a redraw replaced the element during the confirmation dialogue.
 const control=originalTarget instanceof Element?(originalTarget.closest('button,a,input,select,[role="button"]')||originalTarget):originalTarget;
 if(!control||typeof control.click!=='function')return;
 replayingOutsidePaneClick=true;
 try{control.click()}finally{replayingOutsidePaneClick=false}
}
document.addEventListener('click',e=>{
 if(replayingOutsidePaneClick||!(e.target instanceof Element))return;
 // An existing modal (e.g. a recipe import or deletion confirmation) owns its taps.
 if(e.target.closest('[role="dialog"],[role="alertdialog"],#categoryDeleteDialog,#mealSwipeMenu,#mealSaveWarning,#mealDataRecovery'))return;
 const upper=document.getElementById('settingsPanel');
 const lower=document.getElementById('planSettingsPanel');
 const editor=document.querySelector('#editor .editor');
 const insideSettings=(upper&&!upper.classList.contains('hidden')&&upper.contains(e.target))||
                      (lower&&!lower.classList.contains('hidden')&&lower.contains(e.target));
 const onSettingsToggle=!!e.target.closest('#settings,#planSettings');
 const closeSettings=settingsBaseline!==null&&!insideSettings&&!onSettingsToggle;
 const closeEditor=editId!==null&&!!editor&&!editor.contains(e.target);
 if(!closeSettings&&!closeEditor)return;
 const needsConfirmation=(closeSettings&&settingsAreDirty())||(closeEditor&&editorHasPendingChanges());
 const suppressRecipeLink=closeSettings&&isRecipeLinkOutsideTap(e.target);
 if(!needsConfirmation){
  if(suppressRecipeLink){e.preventDefault();e.stopImmediatePropagation();}
  // Synchronous closure leaves the original click to perform its intended action.
  if(closeSettings)finishSettings('save');
  if(closeEditor){if(window.history.state?.mealRotationEditor){e.preventDefault();e.stopImmediatePropagation();const clicked=e.target;closeMealEditorWithPrompt().then(closed=>{if(closed&&!suppressRecipeLink)performOutsideAction(clicked)});return}rollbackEditorCategories();editId=null;document.getElementById('editor').innerHTML='';restoreMealEditorScroll()}
  return;
 }
 e.preventDefault();e.stopImmediatePropagation();
 const clicked=e.target;
 (async()=>{
  if(closeSettings)await finishSettings('ask');
  if(closeEditor&&editId!==null&&!await closeMealEditorWithPrompt())return;
  if(closeEditor&&editId===null&&mealEditorReturnView)restoreMealEditorScroll();else render();
  if(!suppressRecipeLink)performOutsideAction(clicked);
 })().catch(err=>{console.error('Could not complete outside action',err)});
},true);

mealPersistence.showRecovery({normalize:normalizeImportedBackup,validate:validateBackupStorage,validateCore:d=>validateBackupStorage(normalizeImportedBackup(d))});
if(!mealPersistence.recovery){
 try{rotationCalendarTrackingReady=true;if(typeof migrateAllVersionFlags==='function')migrateAllVersionFlags();try{if(typeof syncIngredientMaster==='function'&&readIngredientMaster()?.rules!==2)syncIngredientMaster();if(typeof ingredientMasterSavedChoiceGaps==='function')ingredientMasterSavedChoiceGaps()}catch(error){console.error('Master grocery list skipped',error)}try{slimStoredRotationBack()}catch(error){}/* v674 *//* v668: first build is quiet */let aiMoved=0;try{aiMoved=migrateAiRecipesGroup()}catch(error){console.error('AI recipes section migration skipped',error)}try{ensureLeftoversCard()}catch(error){console.error('Leftovers card skipped',error)}if(aiMoved)setTimeout(()=>showServingUndoToast(aiMoved+(aiMoved===1?' AI recipe moved':' AI recipes moved')+' to the new AI recipes section'),0);render();window.history.replaceState({...window.history.state,mealRotationView:appViewSnapshot()},'');syncCookingTimer();syncMakeAheadLocalDay();setTimeout(maybePromptStartNextWeek,800)}catch(error){mealPersistence.failStartup(error)}
 if(!mealPersistence.recovery){showRecipePhotoRestoreNotice();resumeRecipeViewer();if(builtinSidesMigrationNotice)setTimeout(()=>showAppMessage(builtinSidesMigrationNotice),0)}
}

/* Detect when each page-specific header actually reaches its sticky position.
   Page renders replace these elements, so re-evaluate after DOM changes. */
(()=>{
  const selector='#list .meal-controls-sticky, #list .meal-plan-grocery .grocery-compact-header, #list .overview-week-sticky';
  let queued=false,observed=null;const sizeObserver=new ResizeObserver(schedule);
  function update(){
    queued=false;
    const compact=document.querySelector('.meal-controls-sticky,.overview-week-sticky');if(compact!==observed){sizeObserver.disconnect();observed=compact;if(compact)sizeObserver.observe(compact)}document.documentElement.style.setProperty('--meal-controls-height',compact?compact.getBoundingClientRect().height+'px':'0px');
    document.querySelectorAll(selector).forEach(header=>{
      const stickyTop=parseFloat(getComputedStyle(header).top)||0;
      const stuck=window.scrollY>0 && header.getBoundingClientRect().top<=stickyTop+1;
      header.classList.toggle('is-stuck',stuck);
    });
  }
  function schedule(){if(!queued){queued=true;requestAnimationFrame(update)}}
  window.addEventListener('scroll',schedule,{passive:true});
  window.addEventListener('resize',schedule,{passive:true});
  const list=document.getElementById('list');
  if(list)new MutationObserver(schedule).observe(list,{childList:true,subtree:true});
  schedule();
})();

// Explicit move arrows reuse the app's touch-safe controls without claiming row gestures.
function moveUpNextRecipe(meal,direction,visible,singleStep=true){
 const list=visible.filter(m=>upNextOrderable(m)&&m.upNextStar===meal.upNextStar),at=list.indexOf(meal),target=list[singleStep?at+direction:direction<0?0:list.length-1];if(!target||target===meal)return;
 reorderUpNextRecipe(meal,target,direction<0);
}
function installRecipeStatusEditor(meal){
 const control=$('rotation'),old=control.closest('label'),group=document.createElement('div');group.id='recipeStatus';group.className='recipe-status-inline';group.setAttribute('role','radiogroup');group.setAttribute('aria-label','Recipe status');
 control.hidden=true;control.checked=recipeStatus(meal)==='rotation';group.append(control);
 for(const [status,title]of recipeStatusChoices()){
  const label=document.createElement('label'),radio=document.createElement('input');radio.type='radio';radio.name='editorRecipeStatus';radio.value=status;radio.checked=status===recipeStatus(meal);radio.disabled=control.disabled;
  radio.onchange=()=>{if(!radio.checked)return;group.dataset.status=status;control.checked=status==='rotation'};label.append(radio,document.createTextNode(title));group.append(label);
 }
 group.dataset.status=recipeStatus(meal);old.replaceWith(group);document.querySelector('#editor .time-keyboard-tools').after(group);
 const syncStatusVisible=()=>{const cats=[...new Set((typeof editorMembershipDraft!=='undefined'?editorMembershipDraft:[]).filter(i=>!i.removed&&i.cat).map(i=>i.cat))];if(!cats.length&&meal.cat)cats.push(meal.cat);const hide=!editorKeepsPlacement(meal)||cats.length>0&&cats.every(c=>!groupUsesRotation(c))||mealEditorReturnView?.view==='groups'&&!groupUsesRotation(meal.cat);group.hidden=hide;group.style.display=hide?'none':''};syncStatusVisible();const rowsHost=$('categoryRows');if(rowsHost)new MutationObserver(syncStatusVisible).observe(rowsHost,{childList:true,subtree:true,characterData:true});
 const observer=new MutationObserver(()=>{for(const radio of group.querySelectorAll('input[type=radio]'))radio.disabled=control.disabled});observer.observe(control,{attributes:true,attributeFilter:['disabled']});new MutationObserver((_,watch)=>{if(!group.isConnected){observer.disconnect();watch.disconnect()}}).observe($('editor'),{childList:true,subtree:true});
}

function groupRotationAssignments(category){
 const result=[];
 const collect=(plan,label)=>{for(const day of weekdays){const raw=plan.weekdayCategories?.[day];if((Array.isArray(raw)?raw:[raw]).includes(category))result.push(day+' · '+(plan.name||'Meal Plan')+' · '+label)}};
 for(const plan of mealPlans)collect(plan.id===activePlanId?{...plan,weekdayCategories}:plan,'Current week');
 for(const item of previewNextWeekPlans())collect(item.plan,'Next week');
 return [...new Set(result)];
}
// Shared modal scroll lock: while any modal is open, a vertical swipe never moves the page behind it, including
// when a list inside the modal reaches its top or bottom. Scrolling inside the modal is unchanged, and the page
// scroll position is never touched, so closing a dialog leaves the page exactly where it was.
(()=>{
 const topModal=()=>[...document.querySelectorAll('[aria-modal="true"],dialog[open]')].filter(el=>el.getClientRects().length).at(-1)||null;
 let start=null;
 document.addEventListener('touchstart',e=>{const t=e.touches[0];start=t?{x:t.clientX,y:t.clientY}:null},{passive:true,capture:true});
 document.addEventListener('touchmove',e=>{
  const modal=topModal(),t=e.touches[0];if(!modal||!t||!start||e.touches.length>1)return;
  const dx=t.clientX-start.x,dy=t.clientY-start.y;if(Math.abs(dy)<=Math.abs(dx))return;
  for(let el=e.target instanceof Element?e.target:null;el&&el!==document.documentElement;el=el.parentElement){
   if(!modal.contains(el))break;
   const style=getComputedStyle(el);if(!/(auto|scroll)/.test(style.overflowY)||el.scrollHeight<=el.clientHeight+1)continue;
   const atTop=el.scrollTop<=0,atBottom=el.scrollTop+el.clientHeight>=el.scrollHeight-1;
   if((dy>0&&!atTop)||(dy<0&&!atBottom))return;
  }
  if(e.cancelable)e.preventDefault();
 },{passive:false,capture:true});
})();
// Plan Ahead: meals planned for specific future dates (one meal per date, per meal plan). Stored separately as a
// UI-owned record so meal/plan data and backups stay compatible. A planned meal only changes the schedule when its
// date reaches this week or next week; it is then applied through the normal "choose a meal" path (replacing that
// day's main meal; sides unchanged), once. Nothing is added to groceries automatically.
function readPlannedMeals(){try{const v=JSON.parse(localStorage.getItem(PLANNED_MEALS_KEY)||'null');if(v&&v.version===1&&v.plans&&typeof v.plans==='object')return v}catch(e){}return {version:1,plans:{}}}
function plannedMealsFor(planId=activePlanId){const list=readPlannedMeals().plans[String(planId)];return Array.isArray(list)?list.filter(p=>p&&typeof p.id==='string'&&/^\d{4}-\d{2}-\d{2}$/.test(p.date)&&(p.mealId!=null?meals.some(m=>String(m.id)===String(p.mealId)):typeof p.name==='string'&&!!p.name.trim())):[]}
function writePlannedMeals(planId,list){const all=readPlannedMeals();if(list.length)all.plans[String(planId)]=list;else delete all.plans[String(planId)];if(Object.keys(all.plans).length)localStorage.setItem(PLANNED_MEALS_KEY,JSON.stringify(all));else localStorage.removeItem(PLANNED_MEALS_KEY)}
// The main meal slot shown on that date in this week (0) or next week (1), if any.
function plannedDateSlot(planId,date){
 const plan=mealPlans.find(p=>p.id===planId);if(!plan)return null;
 const current={week:0,plan:planId===activePlanId?{...plan,weekdayCategories,weekdayMealOverrides,weekdayRecipeFilters}:plan,entries:null};current.entries=getDisplayedWeekdayMealsForPlan(current.plan);
 let next=null;try{const preview=previewMealPlanAdvance(null,null,planId);if(preview)next={week:1,plan:preview.plan,entries:preview.entries}}catch(e){}
 for(const source of [current,next].filter(Boolean))for(const entry of source.entries){
  if(entry.linkedTo||entry.servingParentId||entry.occasional||!entry.cat||entry.cat==='@day')continue;
  if(cookingLocalDate(scheduledOccurrenceDate({...entry,planId},source.plan.rotationCalendar))!==date)continue;
  return {week:source.week,day:entry.day,cat:entry.cat,mealId:String(entry.meal.id),mealName:entry.meal.name,key:simpleSideOccurrenceKey(source.plan,entry)};
 }
 // A day with no meal group: the planned meal goes in as that day's one-time meal (same as Choose meal there).
 const start=mealPlanWeekStart(plan);
 for(const week of [0,1])for(const day of orderedDays()){
  const when=cookingDateInWeek(day,start);if(week)when.setDate(when.getDate()+7);if(cookingLocalDate(when)!==date)continue;
  const source=week?next:current;if(!source)return null;
  const groups=(source.plan.weekdayCategories?.[day]||[]),assigned=(Array.isArray(groups)?groups:[groups]).filter(g=>g&&cats.includes(g));
  if(assigned.length)return null;
  const existing=source.entries.find(e=>e.day===day&&e.occasional&&!e.linkedTo&&!e.servingParentId);
  return {week,day,cat:null,occasional:true,mealId:existing?String(existing.meal.id):null,mealName:existing?.meal?.name||null,key:existing?simpleSideOccurrenceKey(source.plan,existing):null};
 }
 return null;
}
// Removing or changing an applied plan puts the day back to the meal it replaced, unless the day was changed since.
function revertPlannedMeal(planId,item){
 if(!item||item.applied!==item.date||planId!==activePlanId)return false;const slot=plannedDateSlot(planId,item.date);if(!slot)return false;
 const savedWeek=rotationWeekOffset;
 try{
  if(item.mealId==null){if(slot.week!==0)return false;const cat=slot.occasional?'@day':slot.cat,record=weekSchedule(mealPlans.find(p=>p.id===planId)).slots[temporarySlotKey(slot.day,cat)];if(record?.kind!=='once'||record.meal?.name!==item.name)return false;rotationWeekOffset=0;resumeWeekSlot(slot.day,cat);return true}
  if(slot.mealId!==String(item.mealId)||!item.replaced||!meals.some(m=>String(m.id)===String(item.replaced)))return false;
  rotationWeekOffset=slot.week;applyRecipeBulk([String(item.replaced)],{},{mealSelection:{planId,week:slot.week,day:slot.day,category:slot.cat,replaceFuture:[],mealId:String(item.replaced),occasional:!!slot.occasional,sourceKey:null,destinationKey:slot.key},render:false});return true;
 }catch(e){return false}finally{rotationWeekOffset=savedWeek}
}
function applyPlannedMeals(planId=activePlanId){
 const list=plannedMealsFor(planId),today=cookingLocalDate(new Date());let changed=false,applied=0;
 for(const item of list){
  if(item.applied===item.date||item.date<today)continue;
  const slot=plannedDateSlot(planId,item.date);if(!slot)continue;
  // A custom (typed) planned meal goes in as that day's one-time meal.
  if(item.mealId==null){if(planId!==activePlanId||slot.week!==0)continue;if(slot.mealName!==item.name){item.replaced=slot.mealId;writePlannedMeals(planId,list);const savedWeek=rotationWeekOffset;try{rotationWeekOffset=slot.week;if(saveOneTimeMeal(slot.day,slot.occasional?'@day':slot.cat,item.name,Array.isArray(item.ingredients)?item.ingredients:[])!==false)applied++}catch(e){continue}finally{rotationWeekOffset=savedWeek}}item.applied=item.date;changed=true;continue}
  if(slot.mealId!==String(item.mealId)){
   item.replaced=slot.mealId;writePlannedMeals(planId,list);const savedWeek=rotationWeekOffset;
   try{rotationWeekOffset=slot.week;applyRecipeBulk([String(item.mealId)],{},{mealSelection:{planId,week:slot.week,day:slot.day,category:slot.cat,replaceFuture:[],mealId:String(item.mealId),occasional:!!slot.occasional,sourceKey:null,destinationKey:slot.key},render:false});applied++}
   catch(e){continue}finally{rotationWeekOffset=savedWeek}
  }
  item.applied=item.date;changed=true;
 }
 if(changed)writePlannedMeals(planId,list);
 if(applied)renderList({readOnly:true});
 return applied;
}
// Plan ahead: a date field (type it, or tap the calendar icon for a pop-up calendar), a recipe search that lists
// matching recipes or offers a one-time meal, an optional Shop early with plain "when" choices, the planned list,
// and a single Save / Cancel.
function parsePlanDateText(text,today){
 const raw=String(text||'').trim();if(!raw)return '';if(/^\d{4}-\d{2}-\d{2}$/.test(raw))return raw;
 const base=parseCookingLocalDate(today);let m=raw.match(/^(\d{1,2})[\/.-](\d{1,2})(?:[\/.-](\d{2,4}))?$/);
 let d=null;if(m){const y=m[3]?(m[3].length===2?2000+Number(m[3]):Number(m[3])):base.getFullYear();d=new Date(y,Number(m[1])-1,Number(m[2]))}
 else{const t=new Date(raw+(/\d{4}/.test(raw)?'':' '+base.getFullYear()));if(!isNaN(t))d=new Date(t.getFullYear(),t.getMonth(),t.getDate())}
 if(!d||isNaN(d))return null;let out=cookingLocalDate(d);if(!m?.[3]&&!/\d{4}/.test(raw)&&out<today){d.setFullYear(d.getFullYear()+1);out=cookingLocalDate(d)}return out;
}
function openPlanDatePopup({title,value,min,max,taken=new Set(),onPick}){
 const today=cookingLocalDate(new Date()),d=recipeBulkDialog(title);d.panel.classList.add('plan-date-popup');let picked=value||'';
 const start=parseCookingLocalDate(value||min||today);let month=new Date(start.getFullYear(),start.getMonth(),1);const cal=document.createElement('div');cal.className='plan-ahead-calendar';
 const draw=()=>{cal.replaceChildren();const head=document.createElement('div');head.className='plan-ahead-cal-head';
  const prev=document.createElement('button');prev.type='button';prev.className='iconbtn';setIconButton(prev,'left','Previous month');const lo=parseCookingLocalDate(min||today);prev.disabled=month<=new Date(lo.getFullYear(),lo.getMonth(),1);prev.onclick=()=>{month=new Date(month.getFullYear(),month.getMonth()-1,1);draw()};
  const next=document.createElement('button');next.type='button';next.className='iconbtn';setIconButton(next,'right','Next month');if(max){const hi=parseCookingLocalDate(max);next.disabled=month>=new Date(hi.getFullYear(),hi.getMonth(),1)}next.onclick=()=>{month=new Date(month.getFullYear(),month.getMonth()+1,1);draw()};
  const t=document.createElement('strong');t.textContent=month.toLocaleDateString(undefined,{month:'long',year:'numeric'});head.append(prev,t,next);cal.append(head);
  const grid=document.createElement('div');grid.className='plan-ahead-cal-grid';for(const n of ['M','T','W','T','F','S','S']){const c=document.createElement('span');c.className='plan-ahead-cal-dow';c.textContent=n;grid.append(c)}
  for(let i=0;i<(month.getDay()+6)%7;i++)grid.append(document.createElement('span'));
  const days=new Date(month.getFullYear(),month.getMonth()+1,0).getDate();
  for(let n=1;n<=days;n++){const date=cookingLocalDate(new Date(month.getFullYear(),month.getMonth(),n)),b=document.createElement('button');b.type='button';b.className='plan-ahead-day';b.textContent=String(n);b.dataset.date=date;b.disabled=date<(min||today)||(!!max&&date>max);if(date===today)b.classList.add('is-today');if(taken.has(date))b.classList.add('is-planned');b.setAttribute('aria-pressed',String(picked===date));b.onclick=()=>{picked=date;draw()};grid.append(b)}
  cal.append(grid)};
 const actions=document.createElement('div');actions.className='meal-unified-actions';const ok=document.createElement('button'),cancel=document.createElement('button');ok.type=cancel.type='button';setIconButton(ok,'save','Use this date');setIconButton(cancel,'cancel','Cancel');cancel.onclick=d.close;ok.onclick=()=>{if(!picked)return;d.close();onPick(picked)};
 actions.append(ok,cancel);d.panel.append(cal,actions);draw();
}
function openPlanAheadDialog(){
 // Plan ahead: date field (+ calendar pop-up), one meal (search -> pick; a typed name becomes a one-time meal with
 // optional groceries), Shop early (only for dates past next week) with an "Add groceries on" date, "+" to queue
 // another plan, planned rows with a chevron (Edit / Delete), single Save / Cancel.
 const planId=activePlanId,plan=mealPlans.find(p=>p.id===planId),d=recipeBulkDialog('Plan ahead');d.panel.classList.add('plan-ahead-dialog');
 const today=cookingLocalDate(new Date()),draft=plannedMealsFor(planId).map(p=>({...p}));
 const dateLabel=date=>parseCookingLocalDate(date).toLocaleDateString(undefined,{weekday:'short',month:'short',day:'numeric',year:date.slice(0,4)===today.slice(0,4)?undefined:'numeric'});
 const shiftDate=(date,days)=>{const t=parseCookingLocalDate(date);t.setDate(t.getDate()+days);return cookingLocalDate(t)};
 const coveredUntil=shiftDate(cookingLocalDate(mealPlanWeekStart(plan)),13);
 let editing=null,picked='',chosen=null,shopFrom='',openRow=null;const form=document.createElement('div');form.className='plan-ahead-form';
 const taken=()=>new Set(draft.filter(p=>p!==editing).map(p=>p.date));
 const error=document.createElement('p');error.className='recipe-bulk-error';error.setAttribute('role','status');
 // Date.
 const dateRow=document.createElement('div');dateRow.className='plan-ahead-date-row';
 const dateField=document.createElement('input');dateField.type='text';dateField.className='manual-grocery-field plan-ahead-date-field';dateField.placeholder='Choose date';dateField.setAttribute('aria-label','Meal date');
 const calButton=document.createElement('button');calButton.type='button';calButton.className='iconbtn plan-ahead-cal-open';setIconButton(calButton,'calendar','Open calendar');
 const setPicked=date=>{picked=date;dateField.value=date?dateLabel(date):'';if(shopFrom&&picked&&shopFrom>=picked)shopFrom='';error.textContent='';draw()};
 calButton.onclick=()=>openPlanDatePopup({title:'Choose date',value:picked,min:today,taken:taken(),onPick:setPicked});
 dateField.onchange=()=>{const v=parsePlanDateText(dateField.value,today);if(v===''){setPicked('');return}if(!v||v<today){error.textContent='Enter a date from today on, like Dec 4.';return}setPicked(v)};
 dateRow.append(dateField,calButton);
 // Meal.
 const search=document.createElement('input');search.type='search';search.className='manual-grocery-field plan-ahead-search';search.placeholder='Search recipes';search.setAttribute('aria-label','Search recipes to plan');
 const results=document.createElement('div');results.className='plan-ahead-results';const usable=m=>!m._scheduledEditorDraft&&!m.temporaryMeal&&m.cat;
 const chosenRow=document.createElement('div');chosenRow.className='plan-ahead-chosen';
 const groceries=document.createElement('textarea');groceries.className='plan-ahead-groceries';groceries.rows=3;groceries.placeholder='Groceries (optional), one per line';groceries.setAttribute('aria-label','Groceries for this one-time meal');
 const pick=value=>{chosen=value;search.value='';search.blur();error.textContent='';draw()};
 function recipeRow(meal){const b=document.createElement('button');b.type='button';b.className='weekday-meal-choice serving-add-row plan-ahead-choice';b.dataset.mealId=String(meal.id);const n=document.createElement('span');n.className='plan-ahead-choice-name';n.textContent=meal.name;const g=document.createElement('small');g.className='serving-add-group';g.textContent=meal.cat;b.append(n,g);b.onclick=()=>pick(meal);return b}
 function drawResults(){results.replaceChildren();const text=search.value.trim();if(!text)return;
  const pool=meals.filter(usable).filter(m=>mealMatchesSearch(m,text)).sort((a,b)=>String(a.name).localeCompare(String(b.name))),exact=pool.find(m=>String(m.name||'').trim().toLowerCase()===text.toLowerCase());
  if(exact)results.append(recipeRow(exact));
  if(!exact){const b=document.createElement('button');b.type='button';b.className='weekday-meal-choice serving-add-row serving-add-simple plan-ahead-custom';const plus=document.createElementNS('http://www.w3.org/2000/svg','svg');plus.setAttribute('viewBox','0 0 24 24');plus.setAttribute('aria-hidden','true');plus.innerHTML=appIconSvg.add;const t=document.createElement('span'),title=document.createElement('span'),note=document.createElement('small');title.textContent='Add “'+text+'”';note.textContent='as a one-time meal';t.append(title,note);b.append(plus,t);b.onclick=()=>{groceries.value='';pick({custom:true,name:text})};results.append(b)}
  for(const meal of pool)if(meal!==exact)results.append(recipeRow(meal));
 }
 search.oninput=drawResults;search.addEventListener('focus',()=>setTimeout(()=>search.scrollIntoView({block:'start',behavior:'smooth'}),250));
 // Shop early.
 const shopBox=document.createElement('div');shopBox.className='plan-ahead-shop-box';
 const shopLabel=document.createElement('label');shopLabel.className='settings-display-option plan-ahead-shop';const shop=document.createElement('input');shop.type='checkbox';shop.setAttribute('role','switch');shop.className='preference-switch';shopLabel.append(shop,document.createTextNode('Shop early'));
 const shopRow=document.createElement('div');shopRow.className='plan-ahead-date-row plan-ahead-shop-row';const shopText=document.createElement('span');shopText.className='plan-ahead-shop-label';shopText.textContent='Add groceries on';
 const shopField=document.createElement('input');shopField.type='text';shopField.className='manual-grocery-field plan-ahead-date-field';shopField.setAttribute('aria-label','Add groceries on');
 const shopCal=document.createElement('button');shopCal.type='button';shopCal.className='iconbtn plan-ahead-cal-open';setIconButton(shopCal,'calendar','Choose grocery date');
 const defaultShop=()=>{const w=shiftDate(picked,-7);return w<today?today:w};
 shopCal.onclick=()=>openPlanDatePopup({title:'Add groceries on',value:shopFrom||defaultShop(),min:today,max:shiftDate(picked,-1),onPick:date=>{shopFrom=date;draw()}});
 shopField.onchange=()=>{const v=parsePlanDateText(shopField.value,today);if(!v||v<today||v>=picked){error.textContent='Choose a grocery date between today and the meal date.';shopField.value=dateLabel(shopFrom||defaultShop());return}shopFrom=v;error.textContent='';draw()};
 shopRow.append(shopText,shopField,shopCal);shopBox.append(shopLabel,shopRow);shop.addEventListener('change',()=>{if(shop.checked&&!shopFrom)shopFrom=defaultShop();draw()});
 // Plan another.
 const another=document.createElement('button');another.type='button';another.className='smallbtn plan-ahead-another plan-ahead-add';setIconButton(another,'add','Add to planned meals');another.append(document.createTextNode(' Add'));
 const planNext=document.createElement('button');planNext.type='button';planNext.className='smallbtn plan-ahead-another plan-ahead-next';setIconButton(planNext,'add','Plan another meal');planNext.append(document.createTextNode(' Plan another'));let formOpen=true;
 // Planned list.
 const plannedBox=document.createElement('section');plannedBox.className='plan-ahead-section';const ph=document.createElement('h4');ph.textContent='Planned';const list=document.createElement('div');list.className='plan-ahead-list';plannedBox.append(ph,list);
 const nameOf=item=>item.mealId==null?item.name:meals.find(m=>String(m.id)===String(item.mealId))?.name||'Recipe';
 function drawList(){list.replaceChildren();const upcoming=draft.filter(p=>p.date>=today&&p!==editing).sort((a,b)=>a.date.localeCompare(b.date));plannedBox.hidden=!upcoming.length;
  for(const item of upcoming){const wrap=document.createElement('div');wrap.className='plan-ahead-item';const row=document.createElement('div');row.className='plan-ahead-row';row.dataset.date=item.date;const open=openRow===item;
   const text=document.createElement('button');text.type='button';text.className='plan-ahead-text';text.setAttribute('aria-expanded',String(open));
   const w=document.createElement('span');w.className='plan-ahead-date';w.textContent=dateLabel(item.date);const meal=document.createElement('span');meal.className='plan-ahead-meal';meal.textContent=nameOf(item);if(item.shopEarly){const tag=document.createElement('small');tag.className='plan-ahead-tag';tag.textContent=' · groceries '+(item.shopFrom?dateLabel(item.shopFrom):'a week early');meal.append(tag)}text.append(w,meal);
   const chev=document.createElement('button');chev.type='button';chev.className='iconbtn plan-ahead-chevron';setIconButton(chev,'down',(open?'Hide':'Show')+' options for '+dateLabel(item.date));chev.classList.add('right-chevron');chev.setAttribute('aria-expanded',String(open));
   text.onclick=chev.onclick=()=>{openRow=open?null:item;drawList()};row.append(text,chev);wrap.append(row);
   if(open){const acts=document.createElement('div');acts.className='plan-ahead-actions';const icon=(kind,label,action)=>{const b=document.createElement('button');b.type='button';b.className='iconbtn plan-ahead-act';setIconButton(b,kind,label);b.onclick=action;acts.append(b);return b};
    // One-time meals: rename inline. Both: groceries pop-up, delete.
    if(item.mealId==null)icon('rename','Rename '+nameOf(item),()=>{const field=document.createElement('input');field.type='text';field.value=item.name;field.className='manual-grocery-field plan-ahead-rename';field.setAttribute('aria-label','Meal name');const ok=document.createElement('button');ok.type='button';ok.className='iconbtn';setIconButton(ok,'save','Save name');const no=document.createElement('button');no.type='button';no.className='iconbtn';setIconButton(no,'cancel','Cancel rename');ok.onclick=()=>{const v=field.value.trim();if(v){item.name=v;item.applied=null}drawList()};no.onclick=()=>drawList();field.onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();ok.click()}};acts.replaceChildren(field,ok,no);field.focus();const reveal=()=>field.isConnected&&field.scrollIntoView({block:'nearest',behavior:'smooth'});setTimeout(reveal,150);setTimeout(reveal,500)});
    icon('grocery','Groceries for '+nameOf(item),()=>openPlanGroceries(item));
    icon('delete','Delete plan for '+dateLabel(item.date),()=>{draft.splice(draft.indexOf(item),1);openRow=null;drawList()});
    wrap.append(acts)}
   list.append(wrap)}}
 // Groceries pop-up for a planned meal: Shop early (only past next week) + ingredients.
 function openPlanGroceries(item){
  const g=recipeBulkDialog('Groceries · '+nameOf(item));g.panel.classList.add('plan-ahead-dialog','plan-groceries-popup');let from=item.shopFrom||'';
  const eligible=item.date>coveredUntil,first=()=>{const w=shiftDate(item.date,-7);return w<today?today:w};
  const box=document.createElement('div');box.className='plan-ahead-form';
  const sl=document.createElement('label');sl.className='settings-display-option plan-ahead-shop';const sw=document.createElement('input');sw.type='checkbox';sw.setAttribute('role','switch');sw.className='preference-switch';sw.checked=!!item.shopEarly;sl.append(sw,document.createTextNode('Shop early'));
  const row=document.createElement('div');row.className='plan-ahead-date-row plan-ahead-shop-row';const lab=document.createElement('span');lab.className='plan-ahead-shop-label';lab.textContent='Add groceries on';const f=document.createElement('input');f.type='text';f.className='manual-grocery-field plan-ahead-date-field';f.setAttribute('aria-label','Add groceries on');const c=document.createElement('button');c.type='button';c.className='iconbtn plan-ahead-cal-open';setIconButton(c,'calendar','Choose grocery date');row.append(lab,f,c);
  const err=document.createElement('p');err.className='recipe-bulk-error';err.setAttribute('role','status');
  const show=()=>{row.hidden=!sw.checked;if(sw.checked){if(!from||from>=item.date)from=first();f.value=dateLabel(from)}};
  sw.onchange=show;c.onclick=()=>openPlanDatePopup({title:'Add groceries on',value:from||first(),min:today,max:shiftDate(item.date,-1),onPick:date=>{from=date;show()}});
  f.onchange=()=>{const v=parsePlanDateText(f.value,today);if(!v||v<today||v>=item.date){err.textContent='Choose a grocery date between today and the meal date.';show();return}from=v;err.textContent='';show()};
  if(eligible)box.append(sl,row);
  // Ingredients: collapsible (small arrow), open when there is no Shop early option.
  const ingWrap=document.createElement('section');ingWrap.className='plan-groceries-ingredients';
  const ingHead=document.createElement('button');ingHead.type='button';ingHead.className='plan-groceries-toggle';const arrow=document.createElementNS('http://www.w3.org/2000/svg','svg');arrow.setAttribute('viewBox','0 0 24 24');arrow.setAttribute('aria-hidden','true');arrow.innerHTML=appIconSvg.right;const ingTitle=document.createElement('span');ingTitle.textContent='Ingredients';ingHead.append(arrow,ingTitle);
  const ingBody=document.createElement('div');ingBody.className='plan-groceries-body';ingBody.id='planGroceriesBody'+Date.now();ingHead.setAttribute('aria-controls',ingBody.id);
  const setOpen=open=>{ingHead.setAttribute('aria-expanded',String(open));ingBody.hidden=!open};setOpen(!eligible);ingHead.onclick=()=>setOpen(ingBody.hidden);
  ingWrap.append(ingHead,ingBody);box.append(ingWrap);
  let lines=null,meal=null,switches=[],originalPicked=[];const groceryBefore=captureGroceryCheckStates();
  const readPicked=()=>{let saved={};try{saved=JSON.parse(localStorage.getItem('mealRotationSelectedIngredientsV1')||'{}')}catch(e){}return grocerySelectionsForMeal(meal,saved)};
  function drawIngredients(){ingBody.replaceChildren();switches=[];originalPicked=readPicked();const on=new Set(originalPicked.map(ingredientKey));
   const rows=document.createElement('div');rows.className='plan-groceries-rows';
   for(const line of (meal.ingredients||[]).map(x=>String(x).trim()).filter(Boolean)){const label=document.createElement('label');label.className='settings-display-option plan-groceries-row';const sw=document.createElement('input');sw.type='checkbox';sw.setAttribute('role','switch');sw.className='preference-switch';sw.checked=on.has(ingredientKey(line));const t=document.createElement('span');t.className='plan-groceries-name';t.textContent=ingredientDisplayText(line);label.append(sw,t);rows.append(label);switches.push({sw,line})}
   if(!switches.length){const none=document.createElement('p');none.className='muted';none.textContent='No ingredients yet.';rows.append(none)}
   const more=document.createElement('button');more.type='button';more.className='plan-groceries-more';more.textContent='More options';
   more.onclick=()=>{openTopIngredientChooser(meal);const top=[...document.querySelectorAll('[role=dialog][aria-label="Edit groceries"]')].at(-1);if(!top)return;top.style.zIndex='36100';
    // Refresh the switches once the full list closes (it saves on its own).
    const watch=new MutationObserver(()=>{if(top.isConnected)return;watch.disconnect();meal=meals.find(m=>String(m.id)===String(item.mealId))||meal;if(g.panel.isConnected)drawIngredients()});watch.observe(document.body,{childList:true})};
   ingBody.append(rows,more);decoratePreferenceSwitches(rows)}
  if(item.mealId==null){lines=document.createElement('textarea');lines.className='plan-ahead-groceries';lines.rows=4;lines.placeholder='Groceries, one per line';lines.setAttribute('aria-label','Groceries for this one-time meal');lines.value=(item.ingredients||[]).join('\n');ingBody.append(lines)}
  else{meal=meals.find(m=>String(m.id)===String(item.mealId))||null;if(meal)drawIngredients();else ingWrap.hidden=true}
  // Saves include switches (per recipe, same as Ingredients to include).
  function saveIngredientSwitches(){if(!meal||!switches.length)return;const picked=switches.filter(x=>x.sw.checked).map(x=>x.line),before=new Set(originalPicked.map(ingredientKey));
   if(picked.length===before.size&&picked.every(l=>before.has(ingredientKey(l))))return;
   const undo=JSON.parse(captureState());let saved={};try{saved=JSON.parse(localStorage.getItem('mealRotationSelectedIngredientsV1')||'{}')}catch(e){}
   undo.bulkRecipeUndoSelections=Object.fromEntries([meal,...mealLinkedCopies(meal)].filter(m=>Object.hasOwn(saved,String(m.id))).map(m=>[String(m.id),saved[String(m.id)]]));snapshot(JSON.stringify(undo));
   preserveGroceryCheckStates(groceryBefore);const added=picked.filter(l=>!before.has(ingredientKey(l)));added.forEach(l=>checkedIngredients.delete(ingredientKey(l)));
   saved[String(meal.id)]=picked;for(const sibling of mealLinkedCopies(meal))saved[String(sibling.id)]=[...picked];
   localStorage.setItem('mealRotationSelectedIngredientsV1',JSON.stringify(saved));localStorage.setItem('mealRotationCheckedIngredientsV1',JSON.stringify([...checkedIngredients]));uncheckGrocerySourceLines(meal,added);saveGroceryOccurrenceChecks();persist();renderList({readOnly:true})}
  box.append(err);
  const acts=document.createElement('div');acts.className='meal-unified-actions';const ok=document.createElement('button'),no=document.createElement('button');ok.type=no.type='button';setIconButton(ok,'save','Done');setIconButton(no,'cancel','Cancel');no.onclick=g.close;
  ok.onclick=()=>{if(eligible){item.shopEarly=sw.checked;if(sw.checked)item.shopFrom=from||first();else delete item.shopFrom}if(lines){const v=lines.value.split(/\r?\n/).map(s=>s.trim()).filter(Boolean);if(v.length)item.ingredients=v;else delete item.ingredients}try{saveIngredientSwitches()}catch(e){err.textContent='Could not save ingredients: '+e.message;return}g.close();drawList()};
  acts.append(ok,no);g.panel.append(box,acts);decoratePreferenceSwitches(sl);show();
 }
 // Form state.
 function draw(){
  dateField.value=picked?dateLabel(picked):dateField.value;
  const hasMeal=!!chosen;search.hidden=hasMeal;results.hidden=hasMeal;if(hasMeal)results.replaceChildren();chosenRow.hidden=!hasMeal;chosenRow.replaceChildren();
  if(hasMeal){const n=document.createElement('span');n.className='plan-ahead-chosen-name';n.textContent=chosen.name;const tag=document.createElement('small');tag.textContent=chosen.custom?'one-time meal':chosen.cat;const clear=document.createElement('button');clear.type='button';clear.className='iconbtn';setIconButton(clear,'cancel','Choose a different meal');clear.onclick=()=>{chosen=null;draw();search.focus()};chosenRow.append(n,tag,clear)}else drawResults();
  groceries.hidden=!chosen?.custom;
  const canShop=!!picked&&!!chosen&&picked>coveredUntil;shopBox.hidden=!canShop;if(!canShop)shop.checked=false;
  shopRow.hidden=!shop.checked;if(shop.checked){if(!shopFrom||shopFrom>=picked)shopFrom=defaultShop();shopField.value=dateLabel(shopFrom)}
  another.hidden=!(picked&&chosen);form.hidden=!formOpen;planNext.hidden=formOpen;drawList();
 }
 function fillForm(item){editing=item;chosen=item?(item.mealId==null?{custom:true,name:item.name}:meals.find(m=>String(m.id)===String(item.mealId))||null):null;groceries.value=item?.mealId==null&&Array.isArray(item?.ingredients)?item.ingredients.join('\n'):'';shop.checked=!!item?.shopEarly;shopFrom=item?.shopFrom||'';search.value='';dateField.value='';error.textContent='';setPicked(item?.date||'')}
 // Puts the form into the draft; returns false (with a message) when it is incomplete.
 function commitForm(){
  if(dateField.value.trim()&&!picked){const v=parsePlanDateText(dateField.value,today);if(v&&v>=today)picked=v}
  if(!picked&&!chosen){editing=null;return true}
  if(!picked){error.textContent='Choose a date.';dateField.focus();return false}if(!chosen){error.textContent='Choose a recipe or type a meal name.';search.focus();return false}
  if(draft.some(p=>p!==editing&&p.date===picked)){error.textContent='A meal is already planned for '+dateLabel(picked)+'.';return false}
  const early=shop.checked&&picked>coveredUntil,items=chosen.custom?groceries.value.split(/\r?\n/).map(s=>s.trim()).filter(Boolean):[];
  const same=editing&&editing.date===picked&&(chosen.custom?editing.name===chosen.name:String(editing.mealId)===String(chosen.id));
  const record={id:editing?.id||(crypto.randomUUID?.()||'plan-'+Date.now()+'-'+Math.random().toString(36).slice(2)),date:picked,...(chosen.custom?{name:chosen.name,...(items.length?{ingredients:items}:{})}:{mealId:String(chosen.id)}),shopEarly:early,...(early?{shopFrom:shopFrom||defaultShop()}:{}),applied:same?editing.applied??null:null,...(same&&editing.replaced!=null?{replaced:editing.replaced}:{})};
  if(editing)draft[draft.indexOf(editing)]=record;else draft.push(record);return true;
 }
 // Add: the meal joins the Planned list and a fresh, empty form is ready.
 another.onclick=()=>{if(!commitForm())return;fillForm(null)};
 planNext.onclick=()=>{formOpen=true;fillForm(null);dateField.focus()};
 const actions=document.createElement('div');actions.className='meal-unified-actions';const save=document.createElement('button'),cancel=document.createElement('button');save.type=cancel.type='button';setIconButton(save,'save','Save planned meals');setIconButton(cancel,'cancel','Cancel');cancel.onclick=d.close;
 save.onclick=()=>{
  if(!commitForm())return;
  try{const before=JSON.parse(captureState());before.plannedMealsUndo=localStorage.getItem(PLANNED_MEALS_KEY);
   const original=plannedMealsFor(planId),same=(a,b)=>a.date===b.date&&String(a.mealId??'')===String(b.mealId??'')&&String(a.name??'')===String(b.name??'');
   for(const old of original){const now=draft.find(p=>p.id===old.id);if(!now||!same(old,now))revertPlannedMeal(planId,old)}
   writePlannedMeals(planId,draft);snapshot(JSON.stringify(before));d.close();applyPlannedMeals(planId);renderList({readOnly:true})}catch(e){error.textContent='Could not save: '+e.message}
 };
 actions.append(save,cancel);
 form.append(dateRow,search,results,chosenRow,groceries,shopBox,another,error);
 d.panel.append(form,planNext,plannedBox,actions);decoratePreferenceSwitches(shopLabel);fillForm(null);fitOneTimeMealViewport(d.overlay,d.panel);
}
// v608: the mix edit box keeps the name, where the mix comes from, the spice lines and one How-to-use line (CSS hides the rest).
/* v612: put the editor card just under whatever is pinned at the top (test banner, Meal Groups header, group header), measured rather than guessed */
function spiceMixPinnedTop(target){let pinned=0;const x=Math.round(innerWidth/2);for(let y=0;y<420;y+=4){const el=document.elementFromPoint(x,y);if(!el||target.contains(el))break;let n=el,stuck=false;while(n&&n!==document.body){const pos=getComputedStyle(n).position;if(pos==='sticky'||pos==='fixed'){stuck=true;break}n=n.parentElement}if(stuck)pinned=y+4;else if(pinned)break}return pinned}
function scrollSpiceMixEditorIntoView(fields){const target=fields.querySelector('.meal-card-edit-mode')||fields;const pinned=spiceMixPinnedTop(target);for(const el of [target,...target.querySelectorAll('*'),...(function*(){let n=target.parentElement;while(n&&n!==document.body){yield n;n=n.parentElement}})()])if(el.scrollTop>0&&el.scrollHeight>el.clientHeight)el.scrollTop=0;/* the card can scroll inside itself when a field takes focus */const off=target.getBoundingClientRect().top-pinned-14;if(Math.abs(off)>3)window.scrollBy({top:off,behavior:'instant'})}
function decorateSpiceMixEditor(fields,meal){
 fields.classList.add('spice-mix-editor');
 const src=meals.find(m=>!m.spiceMix&&sharedRecipeIdentity(m)===meal.spiceMix?.source),name=src?.name||meal.spiceMix?.sourceName||'';
 const users=spiceMixUserNames(meal);/* v794 */if(name||users.length){const line=document.createElement('p');line.className='spice-mix-editor-source muted';line.textContent=users.length>1?'Used in: '+users.join(', '):'For '+name;const card=fields.querySelector('.meal-card-edit-mode');(card||fields.firstElementChild)?.after(line)}
 for(const d of fields.querySelectorAll('details.meal-editor-section[data-editor-section=recipe], #editorIngredientsSection, #editorInstructionsSection'))d.open=true;
 if(meal.spiceMix?.source){const box=fields.querySelector('#editorInstructionsSection');if(box)box.hidden=true}/* v797: its Use list builds itself */const steps=fields.querySelector('#editorInstructionsSection>summary');if(steps?.firstChild?.nodeType===3)steps.firstChild.textContent='How to use';
 /* v609: show the plain text boxes however the sections were remembered; the layout can re-hide a panel a moment later, so re-assert */
 for(const ms of [0,120,400])setTimeout(()=>{if(!fields.isConnected)return;for(const id of ['ingredientsPanel','instructionsPanel'])fields.querySelector('#'+id)?.classList.remove('hidden');for(const d of fields.querySelectorAll('#editorIngredientsSection,#editorInstructionsSection'))d.open=true},ms);
  /* v609: open at the name (focus can scroll the page past it); only in the first moments so scrolling stays the person's */
 for(const ms of [150,450])setTimeout(()=>{if(!fields.isConnected)return;scrollSpiceMixEditorIntoView(fields)},ms);
}
// v607: Find spice mixes (Meal Groups ⋯). A recipe qualifies when one step first uses 3+ measured dry pantry items
// together, at least 2 of them real spices or dried herbs (salt, pepper and sugar alone are not a mix). Saved mixes are
// normal recipes in a 'Mixes' group (rotation off, created with the first mix). The source recipe is never changed:
// recipe view folds its spice lines under one row for the mix (display only). Batch count = the mix's remembered scale.
function spiceMixStored(key,fallback){try{const v=JSON.parse(localStorage.getItem(key)||'null');return v===null||typeof v!==typeof fallback||Array.isArray(v)!==Array.isArray(fallback)?fallback:v}catch(e){return fallback}}
function spiceMixDismissed(){return new Set(spiceMixStored(SPICE_MIX_DISMISS_KEY,[]).filter(x=>typeof x==='string'))}
function spiceMixTipDone(){try{return localStorage.getItem(SPICE_MIX_TIP_KEY)==='done'}catch(e){return true}}
function finishSpiceMixTip(){try{localStorage.setItem(SPICE_MIX_TIP_KEY,'done')}catch(e){}}
// {kind:'spice'|'basic', tsp} for a measured dry pantry line, else null.
function spiceMixLineInfo(line){
 const q=parseRecipeQuantity(String(line||''));if(!q)return null;
 const m=q.rest.match(/^([a-z]+)\.?\s+(.+)$/i);if(!m)return null;const per=SPICE_MIX_UNITS[m[1].toLowerCase()];if(!per)return null;
 const text=m[2].toLowerCase().replace(/\([^)]*\)/g,' ').replace(/\s+/g,' ').trim(),dried=/\bdried\b|\bdry\b|\bpowder(?:ed)?\b|\bflakes\b|\bground\b/.test(text);
 if(/\b(?:juice|zest|oil|sauce|vinegar|water|broth|stock|wine|milk|cream|butter|honey|syrup|paste|flour|starch|cornstarch|baking|yeast|bread ?crumbs?|panko|cheese|extract|ketchup|mustard(?! powder| seeds?)|mayo\w*|beans?|rice|nuts?|chips)\b/.test(text)&&!/\b(?:dry|ground) mustard\b|\bmustard powder\b/.test(text))return null;
 if(/\b(?:fresh|bunch|sprigs?|chopped|sliced|diced|grated|leaves)\b/.test(text)&&!/\bbay lea/.test(text)&&!dried)return null;
 if(/\bminced\b/.test(text)&&!dried)return null;
 const tsp=(q.hi+q.lo)/2*per;if(!(tsp>0))return null;
 if(SPICE_MIX_REAL.test(text)){
  if(SPICE_MIX_HERB.test(text)&&!dried&&per>1&&!/\b(?:seasoning)\b/.test(text))return null;
  if(/\bginger\b/.test(text)&&!dried)return null;
  if(/\bcloves\b/.test(text)&&(/\bgarlic\b/.test(text)||!/\b(?:ground|whole)\s+cloves\b/.test(text)))return null;
  return {kind:'spice',tsp};
 }
 if(/\bgarlic\b/.test(text))return null;
 if(/\bsalt\b|\bpepper(?:corns?)?\b|\bsugar\b/.test(text)&&!/\b(?:bell|jalape\w*|serrano|poblano|chipotles? in)\b/.test(text))return {kind:'basic',tsp};
 return null;
}
// v801 (S132): '1½ tbsp EACH: a, b, c' reads as one line per spice, each with the amount.
function spiceMixExpand(lines){return lines.flatMap(line=>{const m=String(line).match(/^\s*([\d¼½¾⅓⅔⅛⅜⅝⅞][\d¼½¾⅓⅔⅛⅜⅝⅞ \/.\-–]*(?:tsp|teaspoons?|tbsp|tablespoons?|cups?|pinch(?:es)?)\.?)\s+each\b\s*(?:of\b)?\s*:?\s*(.+)$/i);if(!m)return [line];
 const parts=m[2].split(/\s*,\s*(?:and\s+|&\s*)?|\s+and\s+|\s*&\s*/).map(s=>s.trim()).filter(Boolean);if(parts.length<2)return [line];
 const dried=/^dried\s/i.test(parts[0]);return parts.map(n=>m[1]+' '+(dried&&SPICE_MIX_HERB.test(n.toLowerCase())&&!/^dried\s/i.test(n)?'dried ':'')+n)})}
function spiceMixSpellOut(mix){
 if(!mix?.spiceMix||mix._scheduledEditorDraft||!Array.isArray(mix.ingredients)||!mix.ingredients.every(x=>typeof x==='string'))return;
 const next=spiceMixExpand(mix.ingredients);if(next.length===mix.ingredients.length)return;mix.ingredients=next;persist();
}
function spiceMixLinesTsp(lines){return spiceMixExpand(lines).reduce((sum,l)=>sum+(spiceMixLineInfo(l)?.tsp||0),0)}
// Friendly jar amount: under 1 tbsp in tsp, under ¼ cup in tbsp, else cups (nearest ¼).
function spiceMixAmountText(tsp){
 if(!(tsp>0))return '';
 if(tsp<3){const v=Math.max(1/8,Math.round(tsp*4)/4);return formatRecipeQuantity(v)+' tsp'}
 if(tsp<12){const v=Math.round(tsp/3*2)/2;return v>=4?'¼ cup':formatRecipeQuantity(v)+' tbsp'}
 const v=Math.max(.25,Math.round(tsp/48*4)/4);return formatRecipeQuantity(v)+(v>1?' cups':' cup');
}
function spiceMixSourceLabel(name){return String(name||'').replace(/\s+recipe\s*$/i,'').replace(/\s+/g,' ').trim()||'the recipe'}
// 'kosher salt, plus more to taste' -> 'kosher salt'
function spiceMixShortName(line){const q=parseRecipeQuantity(String(line||''));let t=q?q.rest.replace(/^[a-z]+\.?\s+/i,''):String(line||'');return t.replace(/\([^)]*\)/g,' ').split(',')[0].replace(/\s+/g,' ').trim().toLowerCase()}
function spiceMixDefaultName(name){
 const words=String(name||'').replace(/\([^)]*\)/g,' ').replace(/\s+recipe\s*$/i,'').replace(/\s+/g,' ').trim().split(' ').filter(Boolean);
 if(!words.length)return 'Spice Mix';const last=words.at(-1);if(last.length>3&&/s$/i.test(last)&&!/ss$/i.test(last))words[words.length-1]=last.slice(0,-1);
 return words.join(' ')+' Mix';
}
// v794 (O6 stage 2): reuse a saved mix. A recipe uses a mix when it has every spice in the mix in similar proportions
// (each spice's share of the total within 25%, amounts may differ); one extra spice is allowed and stays its own line.
function spiceMixSpiceName(line){let n=spiceMixShortName(line).split(/\s+or\s+/)[0];n=n.replace(/\b(?:kosher|sea|table|fine|flaky|coarse|ground|dried|dry|freshly|fresh|cracked|light|sweet|whole)\b/g,' ').replace(/[^a-z' -]/g,' ').replace(/\s+/g,' ').trim().replace(/ seeds$/,' seed');return /^(?:black )?pepper$/.test(n)?'black pepper':n}
function spiceMixShares(lines){const out=new Map();let sum=0;for(const l of spiceMixExpand(lines)){const i=spiceMixLineInfo(l),n=i&&spiceMixSpiceName(l);if(!n)continue;out.set(n,(out.get(n)||0)+i.tsp);sum+=i.tsp}if(sum>0)for(const [k,v]of out)out.set(k,v/sum);return out}
function spiceMixLines(mix){return (Array.isArray(mix?.ingredients)&&mix.ingredients.length?mix.ingredients.map(x=>typeof x==='string'?x:x?.text||''):mix?.spiceMix?.lines||[]).map(String).filter(l=>l.trim())}
function spiceMixUserKeys(mix){const s=mix?.spiceMix;return [...new Set([s?.source,...(Array.isArray(s?.usedIn)?s.usedIn:[])].filter(k=>typeof k==='string'&&k))]}
function spiceMixUserNames(mix){const out=[];for(const k of spiceMixUserKeys(mix)){const m=meals.find(x=>!x.spiceMix&&!x._scheduledEditorDraft&&sharedRecipeIdentity(x)===k);const name=m?.name||(k===mix.spiceMix?.source?mix.spiceMix?.sourceName:'');if(name)out.push(spiceMixSourceLabel(name))}return [...new Set(out)]}
function spiceMixUseDismissed(){return new Set(spiceMixStored(SPICE_MIX_USE_DISMISS_KEY,[]).filter(x=>typeof x==='string'))}
// {mix, lines (the recipe's lines the mix replaces), extra (its one extra spice line or ''), tsp} or null.
function spiceMixMatch(meal,cand){
 if(cand===undefined)cand=spiceMixCandidate(meal);if(!cand)return null;
 const shares=spiceMixShares(cand.lines);let best=null;
 for(const mix of meals){if(!mix.spiceMix||mix._scheduledEditorDraft||spiceMixUserKeys(mix).includes(cand.key))continue;
  const want=spiceMixShares(spiceMixLines(mix));if(want.size<2||![...want.keys()].every(k=>shares.has(k)))continue;
  const extra=[...shares.keys()].filter(k=>!want.has(k));if(extra.length>1)continue;
  const total=[...want.keys()].reduce((a,k)=>a+shares.get(k),0);if(!(total>0))continue;
  const off=Math.max(...[...want].map(([k,v])=>Math.abs(shares.get(k)/total-v)/v));if(off>SPICE_MIX_MATCH_TOLERANCE)continue;
  if(!best||off<best.off)best={mix,off,extra:extra[0]||''}}
 if(!best)return null;const lines=cand.lines.filter(l=>best.mix&&spiceMixSpiceName(l)!==best.extra);
 return {mix:best.mix,lines,extra:best.extra?cand.lines.find(l=>spiceMixSpiceName(l)===best.extra)||'':'',tsp:spiceMixLinesTsp(lines)};
}
// Words every recipe name shares ('Shrimp Tacos' + 'Fish Tacos' -> 'Taco Mix'); '' when they share none.
function spiceMixSharedName(names){const skip=new Set(['a','an','and','the','with','of','in','on','ala','a la','la','de','del','con','y','recipe','easy','best','my','moi','style','slow','cooker','crock','pot','crockpot','instant','oven','baked','grilled','roasted','homemade','simple','quick','dairy','free','dairy-free']);
 const words=n=>String(n||'').toLowerCase().replace(/\([^)]*\)/g,' ').replace(/[^a-z\u00c0-\u024f' -]/g,' ').split(/\s+/).filter(w=>w.length>1&&!skip.has(w)).map(w=>w.length>3&&/s$/.test(w)&&!/ss$/.test(w)?w.slice(0,-1):w);
 const lists=names.map(words);if(lists.length<2)return '';const common=lists[0].filter(w=>lists.every(l=>l.includes(w)));
 return common.length?[...new Set(common)].map(w=>w[0].toUpperCase()+w.slice(1)).join(' ')+' Mix':''}
function useSpiceMix(meal,mix){
 const key=sharedRecipeIdentity(meal),before=captureState();
 mix.spiceMix={...mix.spiceMix,usedIn:[...new Set([...(Array.isArray(mix.spiceMix.usedIn)?mix.spiceMix.usedIn:[]),key])]};
 const offer=!mix.spiceMix.renameOffered;if(offer)mix.spiceMix.renameOffered=true;
 snapshot(before);persist();return offer;
}
// Offered once, when a second recipe starts using a mix; skipping keeps the old name.
function offerSpiceMixRename(mix,done=null){
 const names=spiceMixUserNames(mix);if(names.length<2){done?.();return}
 const d=recipeBulkDialog('Rename '+(mix.name||'this mix')+'?');d.overlay.classList.add('spice-mix-rename-dialog');
 const used=document.createElement('p');used.className='muted spice-mix-used';used.textContent='Used in: '+names.join(', ');
 const field=document.createElement('input');field.type='text';field.className='manual-grocery-field spice-mix-rename-field';field.setAttribute('aria-label','Mix name');field.value=spiceMixSharedName(names)||mix.name||'';
 const actions=document.createElement('div');actions.className='meal-unified-actions';const ok=document.createElement('button'),no=document.createElement('button');ok.type=no.type='button';setIconButton(ok,'save','Rename mix');setIconButton(no,'cancel','Keep the name '+(mix.name||''));
 ok.onclick=()=>{const name=field.value.replace(/\s+/g,' ').trim();if(name&&name!==mix.name){const before=captureState();mix.name=name;snapshot(before);persist()}d.close();if(recipeViewer)renderRecipeViewer();else if(typeof renderList==='function')renderList({readOnly:true});done?.()};
 no.onclick=()=>{d.close();done?.()};actions.append(ok,no);d.panel.append(used,field,actions);
}
function spiceMixCandidate(meal){
 if(!meal||meal.spiceMix||meal._scheduledEditorDraft||meal.temporaryMeal||/\b(?:mix|seasoning|rub|blend|spices?)\s*$/i.test(String(meal.name||'').trim()))return null;
 let all;try{all=cookingItemTokens(meal)}catch(e){return null}
 const info=new Map();for(const i of all.ingredients){if(syncIngredientHeading(i.text))continue;const s=spiceMixLineInfo(i.text);if(s)info.set(i.token,s)}
 if(info.size<3)return null;
 const enough=tokens=>tokens.length>=3&&tokens.filter(t=>info.get(t).kind==='spice').length>=2;
 let best=null,matches=null;try{matches=recipeIngredientMatches(meal)}catch(e){matches=new Map()}
 const seen=new Set();
 for(const step of all.steps){if(!step.token)continue;const used=matches.get(step.token)||[],first=used.filter(t=>!seen.has(t));used.forEach(t=>seen.add(t));const spices=first.filter(t=>info.has(t));if(enough(spices)&&(!best||spices.length>best.length))best=spices}
 // An ingredient heading such as 'For the seasoning:' also counts when the steps don't name the spices.
 if(!best){let heading='',group=[];const flush=()=>{if(heading&&/season|spice|rub|blend|dry mix|taco mix/i.test(heading)&&enough(group)&&(!best||group.length>best.length))best=group};
  for(const i of all.ingredients){const h=syncIngredientHeading(i.text);if(h){flush();heading=h;group=[];continue}if(info.has(i.token))group.push(i.token)}flush()}
 if(!best)return null;const set=new Set(best),chosen=all.ingredients.filter(i=>set.has(i.token));
 return {meal,key:sharedRecipeIdentity(meal),lines:chosen.map(i=>i.text),tokens:chosen.map(i=>i.token),name:spiceMixDefaultName(meal.name)};
}
function spiceMixesFor(meal){if(!meal)return [];const key=sharedRecipeIdentity(meal);return meals.filter(m=>m.spiceMix&&!m._scheduledEditorDraft&&spiceMixUserKeys(m).includes(key))}/* v794: also recipes that reuse the mix */
function spiceMixFindings(){
 const seen=new Set(),found=[],saved=[],dismissed=spiceMixDismissed();
 for(const m of meals){if(m._scheduledEditorDraft||m.temporaryMeal||m.spiceMix)continue;const key=sharedRecipeIdentity(m);if(seen.has(key))continue;seen.add(key);
  const mix=spiceMixesFor(m)[0];if(mix){saved.push({meal:m,mix});continue}if(dismissed.has(key))continue;const c=spiceMixCandidate(m);if(c){c.match=spiceMixMatch(m,c);found.push(c)}}
 const byName=(a,b)=>String(a.meal.name||'').localeCompare(String(b.meal.name||''));return {found:found.sort(byName),saved:saved.sort(byName)};
}
// v611: the Mixes group is found by the mixes inside it, so renaming the group is safe (name match is only the fallback).
function spiceMixGroupName(){const held=meals.find(m=>m.spiceMix&&m.cat);if(held)return held.cat;return cats.find(c=>String(c).trim().toLocaleLowerCase()===SPICE_MIX_GROUP.toLocaleLowerCase())||''}
/* v617: a mix sits in In rotation or Paused with the recipe it came from (display only); a mix of your own is In rotation */
function spiceMixStatus(mix){/* v796: In rotation when ANY recipe using the mix is in rotation; Paused only when every one is paused */const keys=new Set(spiceMixUserKeys(mix)),users=meals.filter(x=>!x.spiceMix&&!x._scheduledEditorDraft&&keys.has(sharedRecipeIdentity(x)));return users.length&&users.every(x=>recipeStatus(x)==='up-next')?'up-next':'rotation'}
function isSpiceMixGroupName(name){const n=String(name||'').trim();if(!n)return false;const g=spiceMixGroupName();return g?g===name||g.trim()===n:n.toLocaleLowerCase()===SPICE_MIX_GROUP.toLocaleLowerCase()}
// One Undo removes every mix saved together (and the Mixes group if it was created then).
function saveSpiceMixes(chosen,report=null){
 if(!chosen.length)return 0;let used=0;const renames=[];
 const before=JSON.parse(captureState());before.scaleUndo=JSON.parse(JSON.stringify(occurrenceScales));
 const nextScales=JSON.parse(JSON.stringify(occurrenceScales));nextScales.defaults??={};
 try{
  let group=spiceMixGroupName();
  if(!group){group=SPICE_MIX_GROUP;cats.push(group);const gid=groupIdentity(group,true);const values=JSON.parse(localStorage.getItem(GROUP_ROTATION_KEY)||'{}');values[gid]=false;localStorage.setItem(GROUP_ROTATION_KEY,JSON.stringify(values))}
  for(const {cand,name}of chosen){const src=cand.meal,per=spiceMixAmountText(spiceMixLinesTsp(cand.lines));
   {const match=spiceMixMatch(src,cand);/* v794: same spices as a saved mix (or one saved just now): use it */if(match){const m=match.mix;m.spiceMix={...m.spiceMix,usedIn:[...new Set([...(Array.isArray(m.spiceMix.usedIn)?m.spiceMix.usedIn:[]),cand.key])]};if(!m.spiceMix.renameOffered){m.spiceMix.renameOffered=true;renames.push(m)}used++;continue}}
   const mix={id:id++,cat:group,name:String(name||'').replace(/\s+/g,' ').trim()||cand.name,rotation:false,recipeStatus:'up-next',prep:'',cook:'',total:'',url:'',ingredients:spiceMixExpand(cand.lines),
    instructions:[{type:'step',text:'Use about '+(per||'1 tbsp')+' per batch of '+spiceMixSourceLabel(src.name)+'.'}],
    spiceMix:{version:1,source:cand.key,sourceName:String(src.name||''),lines:[...cand.lines]}};
   meals.push(mix);nextScales.defaults[String(mix.id)]=SPICE_MIX_DEFAULT_BATCHES}
  if(!writeOccurrenceScales(nextScales))throw Error('The batch sizes could not be saved.');
  snapshot(JSON.stringify(before));persist();
 }catch(e){restoreState(before);persist();throw e}
 if(report){report.used=used;report.renames=renames}
 return chosen.length-used;
}
function openSpiceMixReview(only=null,after=null){
 const single=!!only,title=single?'Make a spice mix':'Find spice mixes';
 const d=recipeBulkDialog(title,null,true);d.overlay.classList.add('spice-mix-dialog');
 const intro=document.createElement('p');intro.className='muted spice-mix-intro';
 intro.textContent=single?'Save these spices as a bulk mix in your Mixes group.':'Select which recipes you’d like to create bulk mixes for.';
 const body=document.createElement('div');body.className='spice-mix-body';d.panel.append(intro,body);if(!single&&typeof dismissibleTip==='function')dismissibleTip(d.panel,intro,'find-spice-mixes-intro');/* v795: closable like other notes */
 const picks=new Map(),shown=new Set();let save;
 const chosen=()=>[...picks.values()].filter(p=>p.ticked&&shown.has(p.cand.key));
 const sync=()=>{if(save){const none=!chosen().length;save.disabled=none;save.setAttribute('aria-disabled',String(none))}};
 const draw=()=>{body.replaceChildren();shown.clear();
  const list=single?only:spiceMixFindings().found;
  for(const cand of list){const pick=picks.get(cand.key)||{cand,name:cand.name,ticked:single};pick.cand=cand;picks.set(cand.key,pick);shown.add(cand.key);const label=cand.meal.name||'Untitled meal';
   const card=document.createElement('div');card.className='spice-mix-card';card.dataset.mealId=String(cand.meal.id);
   const top=document.createElement('div');top.className='spice-mix-top';
   const pickLabel=document.createElement('label');pickLabel.className='spice-mix-pick';const tick=document.createElement('input');tick.type='checkbox';tick.className='spice-mix-tick';tick.checked=pick.ticked;tick.setAttribute('aria-label','Save a mix from '+label);tick.onchange=()=>{pick.ticked=tick.checked;sync()};
   const from=document.createElement('span');from.className='spice-mix-from';from.textContent=label;pickLabel.append(tick,from);top.append(pickLabel);
   if(!single){const not=document.createElement('button');not.type='button';not.className='iconbtn spice-mix-not';setIconButton(not,'cancel','Not a mix: '+label);
    not.onclick=()=>{const v=spiceMixDismissed();v.add(cand.key);try{localStorage.setItem(SPICE_MIX_DISMISS_KEY,JSON.stringify([...v]))}catch(e){}const scroll=body.scrollTop;draw();body.scrollTop=scroll};top.append(not)}
   const names=document.createElement('div');names.className='spice-mix-names muted';names.textContent=cand.match?'Use '+cand.match.mix.name+(cand.match.extra?' plus '+spiceMixShortName(cand.match.extra):''):cand.lines.map(spiceMixShortName).filter(Boolean).join(', ');
   card.append(top,names);body.append(card)}
  if(!list.length){const p=document.createElement('p');p.className='tidy-none spice-mix-none';p.textContent='No new spice mixes found. Your saved mixes are in the Mixes group.';body.append(p)}
  sync()};
 const actions=document.createElement('div');actions.className='meal-unified-actions';save=document.createElement('button');const x=document.createElement('button');save.type=x.type='button';save.classList.add('spice-mix-save');setIconButton(save,'save','Save ticked mixes');setIconButton(x,'cancel','Close '+title);
 x.onclick=()=>d.close();
 save.onclick=()=>{const list=chosen();if(!list.length)return;let n=0;const report={};try{n=saveSpiceMixes(list,report)}catch(e){showAppMessage('The mixes could not be saved: '+e.message);return}
  const group=spiceMixGroupName()||SPICE_MIX_GROUP;
  d.close();
  if(recipeViewer)renderRecipeViewer();
  else if(typeof renderList==='function'){
   // From Meal Groups: open the new Mixes group so a first-time user can see where the mixes went.
   if(!single){masterExpansionInitialized=true;masterExpandedCategories.add(group);try{setMasterRecipeSectionOpen(group,'all',true);setMasterRecipeSectionOpen(group,'rotation',true);setMasterRecipeSectionOpen(group,'up-next',true)}catch(e){}/* v617: the Mixes group now has In rotation / Paused sections too */}
   renderList({readOnly:true});
   if(!single){const reveal=()=>{const card=[...document.querySelectorAll('.master-category-card')].find(c=>c.dataset.category===group);card?.scrollIntoView({block:'start'})};requestAnimationFrame(()=>requestAnimationFrame(reveal));setTimeout(reveal,350)/* v609: the closing dialog and a later render could undo the first scroll */}}
  aiToast([n?'Saved '+n+(n===1?' mix':' mixes')+' to '+group+'.':'',report.used?'Used a saved mix for '+report.used+(report.used===1?' recipe.':' recipes.'):''].filter(Boolean).join(' '));
  if(report.renames?.length)offerSpiceMixRename(report.renames[0],after);else after?.()};
 if(!single){/* v800 (her request): two icons, select all and deselect all (not the three-position switch) */
  const all=[true,false].map(on=>{const btn=document.createElement('button');btn.type='button';btn.className='iconbtn spice-mix-all';btn.innerHTML='<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="3" width="18" height="18" rx="4"/>'+(on?'<path d="m7 12 3 3 7-7"/>':'')+'</svg>';/* her words: check boxes, ticked and empty */btn.title=on?'Select all':'Deselect all';btn.setAttribute('aria-label',btn.title);
   btn.onclick=()=>{for(const k of shown)picks.get(k).ticked=on;const scroll=body.scrollTop;draw();body.scrollTop=scroll};return btn});
  const mute=()=>{const st=[...shown].map(k=>picks.get(k).ticked);all[0].disabled=st.every(Boolean);all[1].disabled=!st.some(Boolean)};
  body.addEventListener('change',mute);new MutationObserver(mute).observe(body,{childList:true});actions.classList.add('spice-mix-selectactions');actions.append(...all)}
 actions.append(save,x);d.panel.append(actions);draw();
}
// Recipe view parts: the folded mix row in a source recipe, the one-time tip, and the batch stepper on a mix.
function spiceMixOpenState(){return spiceMixStored(SPICE_MIX_OPEN_KEY,{})}
function spiceMixFold(realMeal,items){
 const mix=spiceMixesFor(realMeal)[0];if(!mix)return null;
 if(mix.spiceMix.source!==sharedRecipeIdentity(realMeal)){/* v794: a recipe reusing the mix folds its own lines for the mix's spices (the spice-step lines first) */
  const names=new Set(spiceMixLines(mix).map(spiceMixSpiceName).filter(Boolean)),cand=spiceMixCandidate(realMeal),step=new Set(cand?.tokens||[]),taken=new Set(),chosen=[];
  for(const pass of [true,false])for(const i of items.ingredients){const ns=spiceMixExpand([i.text]).map(l=>spiceMixLineInfo(l)&&spiceMixSpiceName(l));if(!ns.every(n=>n&&names.has(n)&&!taken.has(n))||pass&&!step.has(i.token))continue;ns.forEach(n=>taken.add(n));chosen.push(i)}
  chosen.sort((a,b)=>items.ingredients.indexOf(a)-items.ingredients.indexOf(b));
  return chosen.length>=2?{mix,items:chosen,tokens:new Set(chosen.map(i=>i.token))}:null}const want=new Map();for(const l of (Array.isArray(mix.ingredients)&&mix.ingredients.length?mix.ingredients.map(x=>typeof x==='string'?x:x?.text||''):mix.spiceMix.lines||[]).flatMap(x=>spiceMixExpand([x]))){const k=String(l).trim();want.set(k,(want.get(k)||0)+1)}
 const chosen=[];for(const i of items.ingredients){const ks=spiceMixExpand([i.text]).map(l=>String(l).trim());if(ks.every(k=>(want.get(k)||0)>0)){ks.forEach(k=>want.set(k,want.get(k)-1));chosen.push(i)}}
 return chosen.length>=2?{mix,items:chosen,tokens:new Set(chosen.map(i=>i.token))}:null;
}
function spiceMixArrowSvg(){return '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m9 6 6 6-6 6"/></svg>'}
function toggleSpiceMixIngredients(tokens){
 const view=recipeViewer;if(!view||view.linkEdit||!tokens.length)return;cancelRecipeAdvance(view);let next,session;
 if(view.context){if(!cookingSession(view.context,true))return;next=JSON.parse(JSON.stringify(cookingSessions));session=next.occurrences[cookingOccurrenceKey(view.context)]}
 else session=JSON.parse(JSON.stringify(view.previewProgress));
 const completing=!tokens.every(t=>session.ingredients.includes(t));prepareIngredientChoices(session);for(const t of tokens)session.ingredientOverrides[t]=completing;materializeIngredientChoices(session);
 if(view.context){if(!writeCookingSessions(next))return}else view.previewProgress=session;renderRecipeViewer();
}
function spiceMixUseLine(meal){try{const step=instructionBlocks(meal.instructions).find(b=>b.type!=='section'&&String(b.text||'').trim());return String(step?.text||'').replace(/^Mix everything together and store in an airtight jar\.\s*/i,'').trim()}catch(e){return ''}}
// v797: rows for a mix page's Use list: one per recipe using it, with that recipe's own amount.
function spiceMixUseRows(mix){
 const out=[],seen=new Set();
 for(const k of spiceMixUserKeys(mix)){const r=meals.find(x=>!x.spiceMix&&!x._scheduledEditorDraft&&sharedRecipeIdentity(x)===k);if(!r||seen.has(k))continue;seen.add(k);
  let tsp=0;try{const fold=spiceMixFold(r,cookingItemTokens(r));tsp=fold?spiceMixLinesTsp(fold.items.map(i=>i.text)):0}catch(e){}
  out.push({recipe:r,amount:spiceMixAmountText(tsp)})}
 return out;
}
function spiceMixUseList(rows){
 const ul=document.createElement('ul');ul.className='recipe-viewer-steps spice-mix-use-list';
 for(const {recipe,amount}of rows){const li=document.createElement('li');const t=document.createElement('span');t.className='spice-mix-use-line';t.textContent=(amount?'About '+amount+' per batch of ':'For ')+spiceMixSourceLabel(recipe.name)+(amount?'.':'');
  const go=document.createElement('button');go.type='button';go.className='spice-mix-open spice-mix-open-source';go.setAttribute('aria-label','Open '+(recipe.name||'the recipe'));go.innerHTML='<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M14 4h6v6M20 4l-9 9"/><path d="M18 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5"/></svg>';go.onclick=()=>openLinkedRecipeTab(recipe);
  li.append(t,go);ul.append(li)}
 return ul;
}
function spiceMixOpenSourceButton(realMeal){
 const src=meals.find(m=>!m.spiceMix&&sharedRecipeIdentity(m)===realMeal.spiceMix?.source);if(!src)return null;
 const go=document.createElement('button');go.type='button';go.className='spice-mix-open spice-mix-open-source';go.setAttribute('aria-label','Open '+(src.name||'the recipe'));go.innerHTML='<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M14 4h6v6M20 4l-9 9"/><path d="M18 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5"/></svg>';go.onclick=()=>openLinkedRecipeTab(src);return go;
}
// v795 (her request): in recipe view a step that lists the mix's spices together calls for the mix instead
// ('..., garlic, oregano, cumin, salt and pepper.' -> '..., garlic and the Taco Mix.'). Display only; saved steps, links and
// ticks are unchanged. A step whose spices are not one unbroken list stays as written.
function spiceMixStepText(text,lines,mixName){
 const t=String(text||''),found=[];
 for(const line of lines){const words=spiceMixShortName(line).replace(/[^a-z' -]/g,' ').split(/\s+/).filter(Boolean);let hit=null;
  for(let k=0;k<words.length&&!hit;k++){const re=new RegExp('(^|[^a-z])('+words.slice(k).map(w=>w.replace(/[^a-z']/g,'')+'s?').join('\\s+')+')(?![a-z])','gi');let m;
   while((m=re.exec(t))){const start=m.index+m[1].length,end=start+m[2].length;if(!found.some(f=>start<f.end&&end>f.start)){hit={start,end};break}}}
  if(!hit)return t;found.push(hit)}
 found.sort((a,b)=>a.start-b.start);let hadAnd=false;
 for(let i=1;i<found.length;i++){const gap=t.slice(found[i-1].end,found[i].start);if(!/^[\s,]*(?:(?:and|&|the|dried|ground)\b[\s,]*)*$/i.test(gap))return t;if(/\band\b|&/i.test(gap))hadAnd=true}
 let before=t.slice(0,found[0].start),after=t.slice(found.at(-1).end);
 const listBefore=/,\s*$/.test(before);
 if(listBefore&&hadAnd)before=before.replace(/,\s*$/,' and ');
 if(!listBefore&&/^,?\s+and\b/i.test(after))after=after.replace(/^,\s+and\b/i,' and');
 if(!/\bthe\s*$/i.test(before))before+= 'the ';
 return before+mixName+after;
}
// v798 (O19): bulk mix stock. 'Made it' stores the jar on the mix (spiceMix.stock), so Undo and backups carry it.
// A use is recorded when a meal is marked cooked and only counts while the recipe's Last cooked date still reaches it,
// so Rotate back and Clear date take it back by themselves. The app only asks; it never adds groceries by itself.
function spiceMixRecipeTsp(recipe,mix){let lines=null;try{lines=spiceMixFold(recipe,cookingItemTokens(recipe))}catch(e){}return spiceMixLinesTsp(lines&&lines.mix===mix?lines.items.map(i=>i.text):spiceMixLines(mix))}
function spiceMixDate(value){const d=value?new Date(value):null;return d&&!Number.isNaN(d.getTime())?cookingLocalDate(d):''}
function spiceMixValidUses(mix){const s=mix.spiceMix?.stock;if(!s)return [];return (Array.isArray(s.uses)?s.uses:[]).filter(u=>{if(s.made&&u.d<s.made)return false;const all=meals.filter(m=>!m.spiceMix&&!m._scheduledEditorDraft&&sharedRecipeIdentity(m)===u.r);return !all.length||all.some(m=>spiceMixDate(m.lastCooked)>=u.d)})}
function spiceMixLeftTsp(mix){const s=mix.spiceMix?.stock;return s?Math.max(0,s.tsp-spiceMixValidUses(mix).reduce((a,u)=>a+u.tsp,0)):0}
function spiceMixRecordUse(meal,date,multiplier,occurrence=''){
 const real=meals.find(m=>String(m.id)===String(meal?.id));if(!real||!date)return;const r=sharedRecipeIdentity(real);
 for(const mix of spiceMixesFor(real)){const s=mix.spiceMix.stock;if(!s||date<s.made)continue;
  const uses=Array.isArray(s.uses)?s.uses:[];if(uses.some(u=>u.r===r&&u.d===date&&(!occurrence||!u.o||u.o===occurrence)))continue;
  const tsp=spiceMixRecipeTsp(real,mix)*multiplier;if(!(tsp>0))continue;
  mix.spiceMix={...mix.spiceMix,stock:{...s,uses:[...uses,{r,d:date,o:occurrence,tsp}]}}}
}
function spiceMixMade(mix,multiplier){
 const tsp=spiceMixLinesTsp(spiceMixLines(mix))*multiplier;if(!(tsp>0))return false;const before=captureState();
 mix.spiceMix={...mix.spiceMix,buyAsked:true,stock:{made:cookingLocalDate(new Date()),tsp,uses:[]}};snapshot(before);persist();return true;
}
// This week's planned meals that use the mix and are not yet counted as cooked.
function spiceMixPlannedTsp(mix){
 const s=mix.spiceMix?.stock;if(!s)return 0;const uses=spiceMixValidUses(mix),keys=new Set(spiceMixUserKeys(mix)),seen=new Set();let sum=0;
 for(const {plan,entries} of groceryPeriodSchedules('rotation')){
  if(!(showMealPlanTabs&&mealPlans.length>1)&&plan.id!==activePlanId)continue;
  for(const entry of entries){const real=meals.find(m=>String(m.id)===String(entry.meal?.id));if(!real||real.spiceMix)continue;const r=sharedRecipeIdentity(real);if(!keys.has(r))continue;
   const date=cookingLocalDate(scheduledOccurrenceDate({...entry,planId:plan.id},plan.rotationCalendar)),o=JSON.stringify([plan.id,entry.day,String(real.id),date]);
   if(seen.has(o)||date<s.made||uses.some(u=>u.r===r&&u.d===date))continue;seen.add(o);
   sum+=spiceMixRecipeTsp(real,mix)*occurrenceMultiplier(cookingContext(plan.id,entry.day,entry.cat,entry.meal,entry.linkedTo))}}
 return sum;
}
// 'One use' is the biggest amount any recipe using the mix takes (recipes in rotation first), so the reminder comes early.
function spiceMixOneUseTsp(mix){const keys=new Set(spiceMixUserKeys(mix)),users=meals.filter(m=>!m.spiceMix&&!m._scheduledEditorDraft&&keys.has(sharedRecipeIdentity(m))),on=users.filter(m=>recipeStatus(m)==='rotation');return Math.max(0,...(on.length?on:users).map(m=>spiceMixRecipeTsp(m,mix)*recipeDefaultMultiplier(m.id)))}
// Recipes on this week's menu (her rule 2026-12-16: mix notices only for this week's meals).
function spiceMixOnMenu(mix){
 const keys=new Set(spiceMixUserKeys(mix)),out=new Set();
 for(const {plan,entries}of groceryPeriodSchedules('rotation')){if(!(showMealPlanTabs&&mealPlans.length>1)&&plan.id!==activePlanId)continue;
  for(const e of entries){const real=meals.find(m=>String(m.id)===String(e.meal?.id));if(real&&!real.spiceMix&&keys.has(sharedRecipeIdentity(real)))out.add(String(real.id))}}
 return out;
}
// 'buy' (never made, used by a recipe in rotation), 'low', or ''.
function spiceMixNotice(mix){
 if(!mix.spiceMix||mix._scheduledEditorDraft||!spiceMixUserNames(mix).length)return '';const s=mix.spiceMix.stock;
 if(!s)return !mix.spiceMix.buyAsked&&spiceMixStatus(mix)==='rotation'?'buy':'';
 if(s.lowAsked)return '';const one=spiceMixOneUseTsp(mix);return one>0&&spiceMixLeftTsp(mix)-spiceMixPlannedTsp(mix)<one-.001?'low':'';
}
function spiceMixAnswerNotice(mix,kind){mix.spiceMix=kind==='low'?{...mix.spiceMix,stock:{...mix.spiceMix.stock,lowAsked:true}}:{...mix.spiceMix,buyAsked:true};persist()}
function appendSpiceMixNotices(rows,refresh){
 if(groceryPeriod!=='current'&&groceryPeriod!=='both')return;
 const top=[],after=new Map();
 for(const mix of meals){let kind='',menu;try{kind=spiceMixNotice(mix);if(kind)menu=spiceMixOnMenu(mix)}catch(e){}if(!kind||!menu?.size)continue;
  const box=document.createElement('div');box.className='spice-mix-tip spice-mix-notice';box.dataset.kind=kind;
  const p=document.createElement('span');p.className='spice-mix-tip-text';
  const name=document.createElement('button');name.type='button';name.className='spice-mix-notice-name';name.textContent=mix.name;name.onclick=()=>openRecipeViewer(mix);
  p.append(...(kind==='low'?[name,' may be running low. Add the ingredients to your shopping list?']:['Add the ingredients for ',name,' to your shopping list?']));
  const ok=document.createElement('button');ok.type='button';ok.className='iconbtn spice-mix-notice-yes';setIconButton(ok,'save','Choose ingredients for '+mix.name);
  ok.onclick=()=>openAddRecipeToGroceries(mix,recipeDefaultMultiplier(mix.id),{title:'Ingredients for '+mix.name,onAdded:()=>{spiceMixAnswerNotice(mix,kind);refresh()}});
  const x=document.createElement('button');x.type='button';x.className='iconbtn spice-mix-tip-close';setIconButton(x,'cancel','Close the '+mix.name+' reminder');x.onclick=()=>{const before=captureState();snapshot(before);spiceMixAnswerNotice(mix,kind);refresh()};
  const acts=document.createElement('div');acts.className='spice-mix-tip-actions';acts.append(ok,x);box.append(p,acts);
  /* grouped by meal: directly under its meal; otherwise at the top of the list */
  const section=[...rows.querySelectorAll(':scope>.grocery-meal-section')].find(s=>menu.has(s.dataset.mealId));
  if(section){(after.get(section)||section).after(box);after.set(section,box)}else top.push(box)}
 rows.prepend(...top);
}
// v801 (S135/S137/S138): 'Made it' sits under the ingredients, its status in Notes, and the note's (i) on the Ingredients line.
function spiceMixStockBlock(mix,multiplier){
 const box=document.createElement('div');box.className='spice-mix-stock';
 const made=document.createElement('button');made.type='button';made.className='tidy-set-btn spice-mix-made';made.textContent='Made it';
 made.onclick=()=>{if(!spiceMixMade(mix,multiplier))return;renderRecipeViewer();showServingUndoToast('Saved: you made '+mix.name+'.',()=>renderRecipeViewer())};
 const note=document.createElement('p');note.className='spice-mix-made-note muted';note.textContent='Tap Made it when you fill the jar. The app then tracks how much is left and asks on your shopping list when it runs low.';
 box.append(made,note);return {box,note};
}
function spiceMixStockStatus(mix){
 const s=mix.spiceMix?.stock;if(!s)return null;const left=spiceMixLeftTsp(mix),p=document.createElement('p');p.className='spice-mix-stock-status';
 /* v802 (S141/S143): underlined like a Last cooked date; tap to change */
 const link=(text,label,run,cls)=>{const b=document.createElement('button');b.type='button';b.className='spice-mix-stock-link '+cls;b.textContent=text;b.setAttribute('aria-label',label+': '+text);b.onclick=run;return b};
 p.append('Made ',link(new Date(s.made+'T12:00:00').toLocaleDateString(undefined,{month:'short',day:'numeric'}),'Change the made date',()=>openSpiceMixMadeDate(mix),'spice-mix-made-edit'),' · ',
  ...(left>0?['about ',link(spiceMixAmountText(left),'Change the amount left',()=>openSpiceMixLeft(mix),'spice-mix-left-edit'),' left']:[link('none','Change the amount left',()=>openSpiceMixLeft(mix),'spice-mix-left-edit'),' left']));return p;
}
function openSpiceMixLeft(mix){
 const s=mix.spiceMix?.stock;if(!s)return;const d=recipeBulkDialog('Amount left');
 const field=document.createElement('input');field.type='text';field.className='manual-grocery-field';field.setAttribute('aria-label','Amount left');field.placeholder='For example ½ cup or 3 tbsp';field.value=spiceMixAmountText(spiceMixLeftTsp(mix))||'0';
 const actions=document.createElement('div');actions.className='meal-unified-actions';const ok=document.createElement('button'),no=document.createElement('button');ok.type=no.type='button';setIconButton(ok,'save','Save amount');setIconButton(no,'cancel','Cancel');
 field.oninput=()=>field.setCustomValidity('');
 ok.onclick=()=>{const text=field.value.trim(),q=parseRecipeQuantity(text+' x'),m=q&&q.rest.match(/^([a-z]+)\.?\s+x$/i),per=m&&SPICE_MIX_UNITS[m[1].toLowerCase()],tsp=/^(?:0|none)$/i.test(text)?0:per?q.lo*per:null;
  if(tsp===null){field.setCustomValidity('Enter an amount with tsp, tbsp or cup.');field.reportValidity();return}
  if(text!==(spiceMixAmountText(spiceMixLeftTsp(mix))||'0')){const before=captureState();mix.spiceMix={...mix.spiceMix,stock:{...s,tsp:tsp+spiceMixValidUses(mix).reduce((a,u)=>a+u.tsp,0),lowAsked:false}};snapshot(before);persist()}d.close();renderRecipeViewer()};
 no.onclick=()=>d.close();actions.append(ok,no);d.panel.append(field,actions);
}
function openSpiceMixMadeDate(mix){
 const s=mix.spiceMix?.stock;if(!s)return;const d=recipeBulkDialog('Made it on');
 const field=document.createElement('input');field.type='date';field.className='manual-grocery-field';field.setAttribute('aria-label','Date you made it');field.max=cookingLocalDate(new Date());field.value=s.made;
 const actions=document.createElement('div');actions.className='meal-unified-actions';const ok=document.createElement('button'),no=document.createElement('button');ok.type=no.type='button';setIconButton(ok,'save','Save date');setIconButton(no,'cancel','Cancel');
 ok.onclick=()=>{const v=field.value;if(!v||v>field.max)return;if(v!==s.made){const before=captureState();mix.spiceMix={...mix.spiceMix,stock:{...s,made:v,lowAsked:false}};snapshot(before);persist()}d.close();renderRecipeViewer()};
 no.onclick=()=>d.close();actions.append(ok,no);d.panel.append(field,actions);
}
function spiceMixViewerParts(v,realMeal,meal,items,session,multiplier,tapItem){
 let before=null,top=null,after=null,headSlot=null,headReady=null,status=null;
 if(realMeal.spiceMix){before=document.createElement('div');before.className='spice-mix-batch';
  const n=Math.max(1,Math.round(multiplier)),row=document.createElement('div');row.className='spice-mix-stepper';
  const lead=document.createElement('span');lead.textContent='Make enough for';const minus=document.createElement('button'),plus=document.createElement('button');minus.type=plus.type='button';minus.className=plus.className='spice-mix-step-btn';minus.textContent='−';plus.textContent='+';minus.setAttribute('aria-label','Fewer batches');plus.setAttribute('aria-label','More batches');minus.disabled=n<=1;plus.disabled=n>=99;
  const count=document.createElement('output');count.className='spice-mix-count';count.textContent=String(n);count.setAttribute('aria-label',n+(n===1?' batch':' batches'));const tail=document.createElement('span');tail.textContent=n===1?'batch':'batches';
  minus.onclick=()=>setViewedRecipeScale(Math.max(1,n-1),{remember:true});plus.onclick=()=>setViewedRecipeScale(Math.min(99,n+1),{remember:true});
  row.append(lead,minus,count,plus,tail);const total=spiceMixAmountText(spiceMixLinesTsp(Array.isArray(meal.ingredients)?meal.ingredients:[])*multiplier);
  const sum=document.createElement('p');sum.className='spice-mix-total';sum.textContent=total?'About '+total+' in all':'';before.append(row,sum);
  const stock=spiceMixStockBlock(realMeal,multiplier);after=stock.box;headSlot=document.createElement('span');headSlot.className='spice-mix-head-slot';
  headReady=()=>dismissibleTip(headSlot.parentElement,stock.note,'spice-mix-made-it');status=spiceMixStockStatus(realMeal);

  }
 const otherVersion=typeof viewingOtherVersion==='function'&&viewingOtherVersion(realMeal);/* v803 (S145): a saved mix shows in any version whose spices match; new mixes and offers only from the default */
 const fold=spiceMixFold(realMeal,items);
 let tip=null;
 const useMatch=!otherVersion&&!fold&&!v.context&&!realMeal.spiceMix&&!spiceMixUseDismissed().has(sharedRecipeIdentity(realMeal))?spiceMixMatch(realMeal):null;
 if(useMatch){/* v794 (O6 stage 2): a saved mix fits this recipe: offer it (same slim tip as Make mix) */const mix=useMatch.mix,amt=spiceMixAmountText(useMatch.tsp*multiplier);
  top=document.createElement('div');top.className='spice-mix-tip spice-mix-use-tip';const p=document.createElement('span');p.className='spice-mix-tip-text';p.textContent='Use '+mix.name+(amt?' (about '+amt+')':'')+(useMatch.extra?' plus the '+spiceMixShortName(useMatch.extra):'')+'?';
  const use=document.createElement('button');use.type='button';use.className='tidy-set-btn spice-mix-make spice-mix-use';use.textContent='Use';use.onclick=()=>{let offer=false;try{offer=useSpiceMix(realMeal,mix)}catch(e){showAppMessage('The mix could not be used: '+e.message);return}renderRecipeViewer();if(offer)offerSpiceMixRename(mix);else aiToast('Using '+mix.name+'.')};
  const x=document.createElement('button');x.type='button';x.className='iconbtn spice-mix-tip-close';setIconButton(x,'cancel','Close: don’t use '+mix.name+' here');x.onclick=()=>{const all=spiceMixUseDismissed();all.add(sharedRecipeIdentity(realMeal));try{localStorage.setItem(SPICE_MIX_USE_DISMISS_KEY,JSON.stringify([...all]))}catch(e){}top.remove()};
  const acts=document.createElement('div');acts.className='spice-mix-tip-actions';acts.append(use,x);top.append(p,acts)}
 else if(!otherVersion&&!fold&&!v.context&&!realMeal.spiceMix&&!spiceMixTipDone()&&!spiceMixDismissed().has(sharedRecipeIdentity(realMeal))){const cand=spiceMixCandidate(realMeal);if(cand){tip=cand;
  top=document.createElement('div');top.className='spice-mix-tip';const p=document.createElement('span');p.className='spice-mix-tip-text';p.textContent='Mix these spices ahead? Save them as a bulk mix.';
  const make=document.createElement('button');make.type='button';make.className='tidy-set-btn spice-mix-make';make.textContent='Make mix';make.onclick=()=>{finishSpiceMixTip();const el=top;openSpiceMixReview([cand]);el.remove()};
  const x=document.createElement('button');x.type='button';x.className='iconbtn spice-mix-tip-close';setIconButton(x,'cancel','Close spice mix tip');x.onclick=()=>{finishSpiceMixTip();top.remove()};
  const acts=document.createElement('div');acts.className='spice-mix-tip-actions';acts.append(make,x);top.append(p,acts)}}
 const claim=(item,ul)=>{
  if(fold&&fold.tokens.has(item.token)){if(fold.placed)return true;fold.placed=true;const mix=fold.mix,key=sharedRecipeIdentity(realMeal);let open=spiceMixOpenState()[key]===true;
   const li=document.createElement('li');li.className='spice-mix-fold';const head=document.createElement('div');head.className='spice-mix-head-row';
   const tokens=fold.items.map(i=>i.token),done=tokens.every(t=>session?.ingredients?.includes(t)),wasDone=(v.spiceMixDone||={})[key];v.spiceMixDone[key]=done;if(open&&done&&wasDone===false){/* v796: an open mix closes once all its spices are checked */open=false;const all=spiceMixOpenState();delete all[key];try{localStorage.setItem(SPICE_MIX_OPEN_KEY,JSON.stringify(all))}catch(e){}}const per=spiceMixAmountText(spiceMixLinesTsp(fold.items.map(i=>i.text))*multiplier);
   const main=document.createElement('button');main.type='button';main.className='cooking-item spice-mix-head';main.textContent=(per?per+' ':'')+mix.name;main.classList.toggle('cooking-complete',done);main.setAttribute('aria-pressed',String(done));main.onclick=()=>toggleSpiceMixIngredients(tokens);
   const go=document.createElement('button');go.type='button';go.className='spice-mix-open';go.setAttribute('aria-label','Open '+mix.name);go.innerHTML='<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M14 4h6v6M20 4l-9 9"/><path d="M18 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5"/></svg>';go.onclick=()=>openLinkedRecipeTab(mix);
   const chev=document.createElement('button');chev.type='button';chev.className='iconbtn right-chevron spice-mix-chevron';setIconButton(chev,'down','Show the spices in '+mix.name);chev.classList.add('right-chevron');chev.setAttribute('aria-expanded',String(open));
   const sub=document.createElement('ul');sub.className='recipe-viewer-ingredients spice-mix-lines';sub.hidden=!open;
   for(const i of fold.items){const s=document.createElement('li');s.append(tapItem(i,'ingredients'));sub.append(s)}
   const label=()=>chev.setAttribute('aria-label',(sub.hidden?'Show':'Hide')+' the spices in '+mix.name);label();
   chev.onclick=()=>{const now=sub.hidden;sub.hidden=!now;chev.setAttribute('aria-expanded',String(now));label();const all=spiceMixOpenState();if(now)all[key]=true;else delete all[key];try{localStorage.setItem(SPICE_MIX_OPEN_KEY,JSON.stringify(all))}catch(e){}};
   head.append(main,go,chev);li.append(head,sub);ul.append(li);return true}
  return false};
 const stepText=fold?(text=>spiceMixStepText(text,fold.items.map(i=>i.text),fold.mix.name)):null;
 return {before,top,claim,stepText,after,headSlot,headReady,status};
}
