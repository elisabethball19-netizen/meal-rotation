const MANUAL_GROCERIES_KEY='mealRotationManualGroceriesV1',GROCERY_PERIOD_KEY='mealRotationGroceryPeriodV1';
function readGroceryPeriod(){
 const raw=localStorage.getItem(GROCERY_PERIOD_KEY);if(raw===null)return 'current';let value=raw;try{value=JSON.parse(raw)}catch(_){}
 if(value&&typeof value==='object'&&typeof value.thisWeek==='boolean'&&typeof value.nextWeek==='boolean')return value.thisWeek?(value.nextWeek?'both':'current'):(value.nextWeek?'next':'none');
 return ({current:'current','this week':'current',next:'next','next week':'next',both:'both','both weeks':'both',none:'none'})[String(value).toLowerCase().trim()]||'current';
}
let groceryPeriod=readGroceryPeriod();
// v575: the week the list covers is shown as a dated banner, and a Next-week choice made in an earlier week becomes This week when that week starts.
const GROCERY_PERIOD_WEEK_KEY='mealRotationGroceryPeriodWeekV1';
function groceryWeekStart(){/* S249: the plan's own week, as the meals use; it read an old saved calendar that no longer moved on */const plan=mealPlans.find(p=>p.id===activePlanId)||mealPlans[0];return cookingLocalDate(plan?mealPlanWeekStart(plan):cookingPlanningWeekStart(new Date()))}
function saveGroceryPeriod(period){localStorage.setItem(GROCERY_PERIOD_KEY,period);try{localStorage.setItem(GROCERY_PERIOD_WEEK_KEY,groceryWeekStart())}catch(_){}}
function applyGroceryWeekRollover(){try{const period=readGroceryPeriod(),start=groceryWeekStart(),chosen=localStorage.getItem(GROCERY_PERIOD_WEEK_KEY);if(!chosen){localStorage.setItem(GROCERY_PERIOD_WEEK_KEY,start);return}if(chosen<start&&(period==='next'||period==='both'))localStorage.setItem(GROCERY_PERIOD_KEY,'current');if(chosen!==start)localStorage.setItem(GROCERY_PERIOD_WEEK_KEY,start)}catch(_){}}
/* v984 (her ask 2026-12-25): the dates are the days being shopped for. In the setup week the list starts on the setup day (getGroceryContributions), so 'This week' starts there too. */
function groceryWeekDates(period){const start=parseCookingLocalDate(groceryWeekStart()),add=(d,n)=>{const x=new Date(d);x.setDate(x.getDate()+n);return x},setup=typeof setupGroceryFrom==='function'?setupGroceryFrom():'',from=setup>cookingLocalDate(start)&&setup<=cookingLocalDate(add(start,6))?parseCookingLocalDate(setup):start,fmt=(a,b)=>{const m=d=>d.toLocaleDateString(undefined,{month:'short'});return m(a)+' '+a.getDate()+(+a===+b?'':' \u2013 '+(m(a)===m(b)?'':m(b)+' ')+b.getDate())};
 return period==='current'?fmt(from,add(start,6)):period==='next'?fmt(add(start,7),add(start,13)):period==='both'?fmt(from,add(start,13)):''}
function groceryWeekBannerText(period){const name={current:'this week',next:'next week',both:'2 weeks'}[period];return name?'Shopping for '+name+' \u00b7 '+groceryWeekDates(period):'No week selected'}
const collapsedGroceryMeals=new Set();
/* S388 (her pick 2026-12-28 5:08 PM Pacific): the search bar on the Shopping List. While it has text every section is open, checked items show too, and nothing can be dragged */
let grocerySearch='';
function grocerySearching(){return !!grocerySearch.trim()}
function groceryShut(key){return !grocerySearching()&&collapsedGroceryMeals.has(key)}
function groceryHideChecked(){return !grocerySearching()&&localStorage.getItem('mealRotationHideCheckedGroceriesV1')==='true'}
function manualGroceryItems(){const items=JSON.parse(localStorage.getItem(MANUAL_GROCERIES_KEY)||'[]');validateManualGroceryItems(items);return items}
function saveManualGroceryItems(items){validateManualGroceryItems(items);const before=collapsedGroceryMeals.size?new Map(manualGroceryItems().map(item=>[item.id,item.text])):null;localStorage.setItem(MANUAL_GROCERIES_KEY,JSON.stringify(items));if(before)for(const item of items)if(before.get(item.id)!==item.text){/* S290: something just added or reworded is never left out of sight in a closed section */collapsedGroceryMeals.delete('section:'+groceryAisle(item.text));collapsedGroceryMeals.delete(item.event?groceryEventKey(item.event):'section:additional')}}
function setAllManualGroceries(checked){saveManualGroceryItems(manualGroceryItems().map(item=>({...item,checked})))}
/* S457 (Elisabeth 2027-01-01 10:43 AM Pacific: 'add more than one item at a time from this view, maybe just separated by a ,'): a comma starts a new item in Add grocery item, except inside ( ) and between two digits (1,000) */
function groceryTypedItems(text){const parts=(String(text??'').match(/(?:\([^()]*\)|\d,\d|[^,])+/g)||[]).map(part=>part.trim()).filter(Boolean);return parts.length>1?parts.map((part,i)=>i===parts.length-1&&part.replace(/^(?:and|&)\s+/i,'')||part):parts}
function openManualGroceryEditor(item=null,refresh=()=>renderList()){
 const d=recipeBulkDialog(item?'Edit grocery item':'Add grocery item'),field=document.createElement('input');field.type='text';field.className='manual-grocery-field';field.setAttribute('aria-label','Grocery item');field.placeholder=item?'e.g. 2 cartons oat milk':'e.g. 2 cartons oat milk, bread';field.value=item?.text||'';
 const repeatLabel=document.createElement('label');repeatLabel.className='settings-display-option manual-grocery-repeat';const repeatSwitch=document.createElement('input');repeatSwitch.type='checkbox';repeatSwitch.className='preference-switch';repeatSwitch.setAttribute('role','switch');repeatSwitch.setAttribute('aria-label','Repeat weekly');
 const existingTemplate=item?.regularId?regularGroceryItems().find(template=>template.id===item.regularId):null;repeatSwitch.checked=!!existingTemplate?.repeat;repeatLabel.append(repeatSwitch,document.createTextNode('Repeat weekly'));decoratePreferenceSwitches(repeatLabel);
 const error=document.createElement('p');error.className='recipe-bulk-error';error.setAttribute('role','status');const actions=document.createElement('div');actions.className='meal-unified-actions';
 function action(kind,label,change){const button=document.createElement('button');button.type='button';setIconButton(button,kind,label);button.onclick=()=>{try{if(change()===false)return;d.close();refresh()}catch(e){error.textContent='Could not save grocery item: '+e.message}};actions.append(button);return button}
 /* S457: with a comma typed, a switch says how many items the check adds (Elisabeth 2027-01-01 11:36 AM Pacific: on to start with, the count is its name); off = all of it is one item */
 const splitLabel=document.createElement('label'),splitSwitch=document.createElement('input'),splitName=document.createElement('span');splitLabel.className='settings-display-option manual-grocery-repeat';splitSwitch.type='checkbox';splitSwitch.className='preference-switch';splitSwitch.setAttribute('role','switch');splitLabel.append(splitSwitch,splitName);decoratePreferenceSwitches(splitLabel);
 const typedItems=()=>{const text=field.value.trim(),items=item?[]:groceryTypedItems(text);return item?(text?[text]:[]):items.length>1&&!splitSwitch.checked?[text]:items};
 const at=groceryStorePicker(()=>(item?[item.text]:typedItems()).map(text=>({text})),!item);/* O47 */
 const syncTyped=()=>{const top=d.panel.getBoundingClientRect().top,count=item?0:groceryTypedItems(field.value).length;splitLabel.hidden=count<2;if(count<2)splitSwitch.checked=true;else{splitName.textContent='Add as '+count+' separate items';splitSwitch.setAttribute('aria-label',splitName.textContent)}if(!item)at?.sync();/* the window is centred: what opens under the box must not push the box up while typing */const now=d.panel.getBoundingClientRect(),shift=Math.min(top-now.top,d.overlay.getBoundingClientRect().bottom-18-now.bottom);if(d.panel.contains(field)&&shift)d.panel.style.marginTop=Math.max(0,(parseFloat(d.panel.style.marginTop)||0)+2*shift)+'px'};field.addEventListener('input',syncTyped);splitSwitch.onchange=syncTyped;syncTyped();
 const save=action('save','Save grocery item',()=>{const texts=typedItems(),text=texts[0];if(!text)return false;const current=manualGroceryItems(),shopNext=item?at?.next([{text}]):at?.nextEach();if(item&&!current.some(record=>record.id===item.id))throw Error('This item was removed.');
  // Repeat weekly keeps one small template; the item is re-added unchecked on each Start next week.
  let templates=regularGroceryItems().filter(template=>template.id!==item?.regularId);const undo=item?null:JSON.parse(captureState());if(undo){undo.manualGroceriesUndo=current;undo.regularGroceriesUndo=localStorage.getItem(REGULAR_GROCERIES_KEY)}
  const regularIds=texts.map(()=>repeatSwitch.checked?existingTemplate?.id||newGroceryId('regular'):null);if(repeatSwitch.checked)templates=[...templates,...texts.map((name,i)=>({id:regularIds[i],name,amount:'',repeat:true}))];
  localStorage.setItem(REGULAR_GROCERIES_KEY,JSON.stringify(templates));
  const withRepeat=(record,i=0)=>{const {regularId:_old,...rest}=record;return regularIds[i]?{...rest,text:texts[i],regularId:regularIds[i]}:{...rest,text:texts[i]}};
  saveManualGroceryItems(item?current.map(record=>record.id===item.id?withRepeat(record):record):[...current,...texts.map((_,i)=>withRepeat({id:newGroceryId('manual'),checked:false},i))]);
  if(item){if(shopNext)saveGroceryShop(shopNext)}else snapshot(groceryStoreUndo(JSON.stringify(undo),shopNext))/* S457: the Undo arrow takes back everything just added */});
 if(item)action('delete',"Remove from this week's list",()=>{/* S307: off this week's list, with Undo; one that repeats is back next week, and Repeat weekly is what stops it */const before=JSON.parse(captureState());before.manualGroceriesUndo=manualGroceryItems();saveManualGroceryItems(before.manualGroceriesUndo.filter(record=>record.id!==item.id));snapshot(JSON.stringify(before));showServingUndoToast(ingredientToastName(item.text)+" removed from this week's list."+(existingTemplate?.repeat?" It's back next week.":''))});
 action('cancel','Cancel',()=>{});actions.lastElementChild.onclick=d.close;
 field.onkeydown=event=>{if(event.key==='Enter'){event.preventDefault();save.click()}};if(!item)field.addEventListener('paste',event=>{/* S456: a list of several lines pasted here opens in Import a list */const text=event.clipboardData?.getData('text')||'';if(text.trim().split(/[\r\n]+/).length<2)return;event.preventDefault();d.close(false,true);openGroceryListImport(refresh,text)});const importRow=item?null:document.createElement('button');if(importRow){/* v864 (her note 2026-12-19 12:48 PM): Import a list lives in the + pop-up */importRow.type='button';importRow.className='iconbtn grocery-import-open';setIconButton(importRow,'import-list','Import a list');/* v866 (her note 12:59 PM): an icon level with the title, at the right */const heading=d.panel.querySelector(':scope > strong');if(heading){const head=document.createElement('div');head.className='grocery-add-head';heading.replaceWith(head);head.append(heading,importRow)}importRow.onclick=()=>{d.close(false,true);askAiForGroceryList()}/* v867: straight to her AI */}
 const tip=!item&&typeof pageTip==='function'?pageTip('grocery-import-tip',['Select the photo icon to have '+(typeof aiTargetName==='function'?aiTargetName():'Claude')+' read and import your grocery list.'],true):null;/* v867 (her words 2026-12-19 1:05 PM): closable; Show tips in the ⋯ menu brings it back */
 if(!item)d.panel.classList.add('grocery-add-panel');d.panel.append(...(tip?[tip]:[]),field,repeatLabel,...(item?[]:[splitLabel]),...(at?[at.node]:[]),error,actions);fitOneTimeMealViewport(d.overlay,d.panel);field.focus({preventScroll:true});
}
// "Sometimes" links (v623): a linked recipe whose groceries join the list only on the weeks it is switched on.
// Defaults: {parentKey:[childId]}; per week: {"plan|day|child|parent|date":true}. Saved apart from recipes; backups include both keys.
const SOMETIMES_LINKS_KEY='mealRotationSometimesLinksV1',SOMETIMES_LINKS_ON_KEY='mealRotationSometimesLinksOnV1';
function sometimesJson(key){try{const v=JSON.parse(localStorage.getItem(key)||'{}');return v&&typeof v==='object'&&!Array.isArray(v)?v:{}}catch(e){return {}}}
function linkParentKey(parentId){const parent=meals.find(m=>String(m.id)===String(parentId));return parent?.linkGroup?'g:'+parent.linkGroup:String(parentId)}
function linkIsSometimes(parentId,childId){const list=sometimesJson(SOMETIMES_LINKS_KEY)[linkParentKey(parentId)];return Array.isArray(list)&&list.some(id=>String(id)===String(childId))}
function setLinkSometimes(parentId,childId,on){const all=sometimesJson(SOMETIMES_LINKS_KEY),key=linkParentKey(parentId),list=(Array.isArray(all[key])?all[key]:[]).filter(id=>String(id)!==String(childId));if(on)list.push(String(childId));if(list.length)all[key]=list;else delete all[key];try{localStorage.setItem(SOMETIMES_LINKS_KEY,JSON.stringify(all))}catch(e){}}
/* v936: 'Just this week' on Skip side. {parentKey:{childId:[[from,to],...]}}, dates of the week it was chosen for; the side comes back by itself the week after. Kept apart from the until-restored list above. */
const SIDE_WEEK_SKIPS_KEY='mealRotationSideWeekSkipsV1';
function sideWeekSkips(parentId,childId){const list=sometimesJson(SIDE_WEEK_SKIPS_KEY)[linkParentKey(parentId)]?.[String(childId)];return Array.isArray(list)?list.filter(r=>Array.isArray(r)&&r.length===2):[]}
function sideWeekSkipped(parentId,childId,from,to=from){return parentId!=null&&!!from&&sideWeekSkips(parentId,childId).some(r=>r[0]<=to&&r[1]>=from)}
function setSideWeekSkips(parentId,childId,list){const all=sometimesJson(SIDE_WEEK_SKIPS_KEY),old=cookingLocalDate(new Date(Date.now()-35*864e5)),key=linkParentKey(parentId);all[key]={...all[key],[String(childId)]:list};for(const [p,kids]of Object.entries(all)){for(const [c,rows]of Object.entries(kids||{})){kids[c]=(Array.isArray(rows)?rows:[]).filter(r=>r?.[1]>=old);if(!kids[c].length)delete kids[c]}if(!Object.keys(kids||{}).length)delete all[p]}try{localStorage.setItem(SIDE_WEEK_SKIPS_KEY,JSON.stringify(all))}catch(e){}}
function sideSkippedOn(parentId,childId,date){return linkIsSometimes(parentId,childId)||sideWeekSkipped(parentId,childId,date)}
function planEntryDate(plan,entry){return cookingLocalDate(scheduledOccurrenceDate({...entry,planId:plan.id},plan.rotationCalendar))}
function sometimesWeekKey(planId,day,childId,parentId,date){return [planId,day,childId,parentId,date].map(String).join('|')}
function sometimesWeekKeyForTarget(target,parentId,childId){if(!target)return null;const source=target.week?previewMealPlanAdvance(null,null,target.planId):{plan:mealPlans.find(p=>p.id===target.planId),entries:recipePlanEntries(target.planId)};const entry=source?.entries?.find(e=>e.day===target.day&&String(e.meal.id)===String(childId));if(!source?.plan||!entry)return null;return sometimesWeekKey(source.plan.id,entry.day,childId,parentId,cookingLocalDate(scheduledOccurrenceDate({...entry,planId:source.plan.id},source.plan.rotationCalendar)))}
function sometimesWeekOn(key){const v=sometimesJson(SOMETIMES_LINKS_ON_KEY)[key];return v===true||Array.isArray(v)}
function sometimesWeekLines(key){const v=sometimesJson(SOMETIMES_LINKS_ON_KEY)[key];return Array.isArray(v)?v.map(String):null}
function setSometimesWeekOn(key,on){const all=sometimesJson(SOMETIMES_LINKS_ON_KEY),old=cookingLocalDate(new Date(Date.now()-35*864e5));for(const k of Object.keys(all))if(k.split('|').pop()<old)delete all[k];if(Array.isArray(on))all[key]=on.map(String);else if(on)all[key]=true;else delete all[key];try{localStorage.setItem(SOMETIMES_LINKS_ON_KEY,JSON.stringify(all))}catch(e){}}
/* v624: typed-but-not-added ingredient prompt: check = add it, trash = leave it out; back, Escape or a tap outside = keep editing */
/* v818 (S175): one smooth scroll to a new row, and a second only if something moved it out of sight */
function showNewGroceryRow(list,find){const go=()=>{const row=find();if(row&&row.isConnected)row.scrollIntoView({block:'nearest',behavior:'smooth'})};requestAnimationFrame(go);setTimeout(go,400)}
function askAddTypedIngredient(value){return new Promise(resolve=>{const shade=document.createElement('div');shade.className='typed-ingredient-prompt';shade.style.cssText='position:fixed;inset:0;z-index:37000;background:#0008;display:flex;align-items:center;justify-content:center;padding:18px';
 const panel=document.createElement('div');panel.setAttribute('role','dialog');panel.setAttribute('aria-modal','true');panel.style.cssText='background:#fff;color:#242424;border-radius:16px;padding:22px;width:100%;max-width:480px;box-shadow:0 12px 36px #0003';
 const heading=document.createElement('div');heading.textContent='Add "'+value+'" before closing?';heading.style.cssText='font-size:19px;font-weight:600;margin-bottom:18px';panel.setAttribute('aria-label',heading.textContent);
 const actions=document.createElement('div');actions.className='meal-unified-actions';let done=false;const finish=result=>{if(done)return;done=true;document.removeEventListener('keydown',key,true);shade.remove();resolve(result)};
 const key=e=>{if(e.key==='Escape'){e.preventDefault();e.stopPropagation();finish(null)}};document.addEventListener('keydown',key,true);
 for(const [icon,label,result] of [['save','Add it',true],['delete','Leave it out',false],['cancel','Keep editing',null]]){const b=document.createElement('button');b.type='button';setIconButton(b,icon,label);b.onclick=()=>finish(result);actions.append(b)}
 shade.onclick=e=>{if(e.target===shade)finish(null)};panel.append(heading,actions);shade.append(panel);document.body.append(shade)})}
const manualRecipeOpen=new Set();
/* S284 (her ask 2026-12-25): as one list, the Shopping List goes by store section: the master grocery list's sections, order and names.
   The recipe's own wording decides, as it does there; a reworded or typed item falls back to its text. What fits nowhere is under Other. */
function groceryAisleDefault(text,original='',shop=groceryShop()){
 const store=readIngredientMaster(),find=line=>{const raw=line?ingredientMasterKey(line):'';if(!raw)return 'other';const key=ingredientMasterKeys(line,store)[0]||raw,label=store?.items?.[key]?.label||(key===raw?ingredientMasterLabel(line):key),cat=ingredientMasterCategory(key,label);return cat==='other'?ingredientMasterCategory((key+'s').replace(/ys$/,'ies'),label+'s'):cat};
 const cat=find(original);return groceryKeptSection(cat==='other'?find(text):cat,store,shop);
}
/* S304: what belongs to one of the app's sections that was deleted is under Other */
function groceryKeptSection(id,store=readIngredientMaster(),shop=groceryShop(store)){return shop.gone.includes(id)?'other':id}
function groceryAisle(text,original='',shop=groceryShop()){return shop.moved[groceryShopKey(text,original)]||groceryAisleDefault(text,original,shop)}
/* O40 (her sister's idea, her go 2026-12-25): the Shopping List in the order of your own store. Kept with the master grocery list, so it is in backups and Undo:
   store.shop = {sections:[section ids in walking order], order:[item keys in shopping order], moved:{item key: section id}}. By ingredient, never by amount.
   An item with no place yet goes last in its usual section. S304: gone = the app's own sections that were deleted, shown = the sections that stay on the list while empty. */
const groceryShopMemo=new WeakMap();/* read for every row; the answer is never changed in place */
function groceryShop(store=readIngredientMaster()){
 const kept=store&&groceryShopMemo.get(store);if(kept&&kept.from===store.shop)return kept.shop;const shop=groceryShopRead(store);if(store)groceryShopMemo.set(store,{from:store.shop,shop});return shop;
}
function groceryShopRead(store){
 const shop=store?.shop,obj=v=>v&&typeof v==='object'&&!Array.isArray(v)?v:{},strings=v=>Array.isArray(v)?[...new Set(v.filter(x=>typeof x==='string'&&x))]:[],made=(Array.isArray(obj(shop).own)?shop.own:[]).filter((s,i,all)=>s&&typeof s.id==='string'&&s.id.startsWith('own-')&&typeof s.name==='string'&&s.name.trim()&&all.findIndex(x=>x?.id===s.id)===i).map(s=>({id:s.id,name:s.name.trim()})),known=groceryUsualSections(made);
 const gone=strings(obj(shop).gone).filter(id=>id!=='other'&&known.includes(id)),ids=groceryUsualSections(made,gone),first=strings(obj(shop).sections).filter(id=>ids.includes(id)),moved=Object.fromEntries(Object.entries(obj(obj(shop).moved)).filter(([,id])=>ids.includes(id)));
 const layout={sections:[...first,...ids.filter(id=>!first.includes(id))],order:strings(obj(shop).order),moved,gone,shown:Array.isArray(obj(shop).shown)?strings(shop.shown).filter(id=>ids.includes(id)):made.map(s=>s.id).filter(id=>ids.includes(id)&&!Object.values(moved).includes(id))/* saved before S304: her own ones with nothing in them yet */};
 const stores=groceryStoreRecord(obj(shop).stores,layout,known),lists=[layout,...Object.values(stores.at)];
 return {...layout,own:made.filter(s=>lists.some(l=>l.sections.includes(s.id))||stores.kept.some(k=>k.at?.sections.includes(s.id)))/* one that no list has any more is gone for good */,merge:groceryMergeRecord(obj(shop).merge),stores/* O47 */,
  names:Object.fromEntries(Object.entries(obj(obj(shop).names)).filter(([key,name])=>(stores.of[key]||lists.some(l=>l.moved[key]))&&!store?.items?.[key]&&typeof name==='string'&&name.trim()))/* S312: how to write a remembered item the master grocery list does not have */};
}
/* O47 (her sister shops at WinCo and Costco; Elisabeth's go 2026-12-26): a list for each store. store.shop.stores = {list:[{id,name}], the first is the main store,
   of:{item:[store id]}, rules:{section id:[store id]} for a whole section and what joins it later, week:{item:{week start:[store id]}} for one week only, noAll:true = no All tab,
   show = the Display store tabs switch (not saved yet: on once there is a store; off keeps everything here), kept:[stores she unticked, with what was theirs],
   tabs:[store ids] = the order of the tabs, which never changes which store is the main one,
   at:{store id:{sections,order,moved,gone,shown,titles}}}. Her words 3:40 PM: the sections of each store are its own (Poultry at Walmart, not at Costco), so every store has the fields
   shop itself has; shop's own are for All and the master grocery list, and rules go by those. A section a store does not have: its items are in their usual one there, or under Other.
   An item is at one store (her words 3:44 PM), and is its merge family (limes, lime juice and zest are one; canned and fresh are two), else its ingredient. What nobody picked is at the main store. With fewer than two stores nothing changes. */
function groceryStoreRecord(value,shared,known){
 const obj=v=>v&&typeof v==='object'&&!Array.isArray(v)?v:{},strings=l=>Array.isArray(l)?[...new Set(l.filter(x=>typeof x==='string'&&x))]:[],v=obj(value),list=(Array.isArray(v.list)?v.list:[]).filter((s,i,all)=>s&&typeof s.id==='string'&&s.id.startsWith('store-')&&typeof s.name==='string'&&s.name.trim()&&all.findIndex(x=>x?.id===s.id)===i).map(s=>({id:s.id,name:s.name.trim()})),ids=list.map(s=>s.id);
 const picks=map=>Object.fromEntries(Object.entries(obj(map)).map(([key,to])=>[key,ids.filter(id=>Array.isArray(to)&&to.includes(id)).slice(-1)/* v1035 could save two: its window started with the main store picked and a tap added the one she meant */]).filter(([,to])=>to.length));
 const walk=(l,all)=>{const own=l.filter(id=>all.includes(id)),missing=all.filter(id=>!own.includes(id));own.splice(own.at(-1)==='other'?own.length-1:own.length,0,...missing);return own};
 const layout=(id,i)=>{const own=obj(obj(v.at)[id]);/* not saved yet: a copy of the shared one, in the order v1035 kept, with the empty sections only at the main store */if(!Array.isArray(own.sections))return {...shared,sections:walk(strings(obj(v.sections)[id]),shared.sections),order:Array.isArray(obj(v.order)[id])?strings(v.order[id]):shared.order,shown:i?[]:shared.shown,titles:{}};
  const saved=strings(own.sections),away=strings(own.gone),sections=walk(saved,known.filter(s=>s==='other'||saved.includes(s)||!s.startsWith('own-')&&!away.includes(s))),here=s=>sections.includes(s);
  return {sections,order:strings(own.order),moved:Object.fromEntries(Object.entries(obj(own.moved)).filter(([,s])=>here(s))),gone:known.filter(s=>!here(s)),shown:strings(own.shown).filter(here),titles:Object.fromEntries(Object.entries(obj(own.titles)).filter(([s,t])=>here(s)&&typeof t==='string'&&t.trim()))}};
 const kept=(Array.isArray(v.kept)?v.kept:[]).filter((k,i,all)=>k&&typeof k.id==='string'&&k.id.startsWith('store-')&&!ids.includes(k.id)&&typeof k.name==='string'&&k.name.trim()&&!list.some(s=>s.name.toLowerCase()===k.name.trim().toLowerCase())&&all.findIndex(x=>x?.id===k.id)===i).map(k=>({id:k.id,name:k.name.trim(),main:k.main===true,tab:Number.isInteger(k.tab)&&k.tab>=0?k.tab:99,of:strings(k.of),rules:strings(k.rules),names:Object.fromEntries(Object.entries(obj(k.names)).filter(([,n])=>typeof n==='string'&&n.trim())),...(Array.isArray(obj(k.at).sections)?{at:k.at}:{})}));
 return {list,...(typeof v.show==='boolean'?{show:v.show}:{}),kept,tabs:walk(strings(v.tabs),ids),noAll:v.noAll===true,of:picks(v.of),rules:Object.fromEntries(Object.entries(picks(v.rules)).filter(([id])=>shared.sections.includes(id))),week:Object.fromEntries(Object.entries(obj(v.week)).map(([key,weeks])=>[key,picks(weeks)]).filter(([,weeks])=>Object.keys(weeks).length)),
  at:list.length>1?Object.fromEntries(list.map((s,i)=>[s.id,layout(s.id,i)])):{}};
}
const GROCERY_STORE_VIEW_KEY='mealRotationGroceryStoreViewV1';
function groceryStoreTabsOn({show,list}=groceryShop().stores){return show??list.length>0}
function groceryStores(){const {stores}=groceryShop();return stores.list.length>1&&groceryStoreTabsOn(stores)?stores.list:[]}
/* the same stores in the order of their tabs */
function groceryTabStores(){const {list,tabs}=groceryShop().stores;return tabs.map(id=>list.find(s=>s.id===id))}
/* the list on screen: '' = all stores; without an All tab the first tab stands in for it */
function groceryStoreView(stores=groceryStores()){let id='';try{id=localStorage.getItem(GROCERY_STORE_VIEW_KEY)||''}catch(e){}return stores.some(s=>s.id===id)?id:stores.length&&groceryShop().stores.noAll?groceryShop().stores.tabs[0]:''}
/* the shop record with one store's own sections in place of the shared ones, and saving into it; at '' = All and the master grocery list */
function groceryShopView(store=readIngredientMaster(),at=groceryStoreView()){const shop=groceryShop(store);return {...shop,...shop.stores.at[at]}}
function groceryShopPut(change,at=groceryStoreView()){
 const shop=groceryShop(),next={...shop},own={};for(const [key,value]of Object.entries(change))(shop.stores.at[at]&&['sections','order','moved','gone','shown','titles'].includes(key)?own:next)[key]=value;if(!shop.stores.at[at])return next;
 const made=next.own.filter(s=>!shop.own.some(x=>x.id===s.id)).map(s=>s.id);/* a new section is on this store's list only */
 return {...next,gone:[...shop.gone,...made],stores:{...next.stores,at:{...next.stores.at,[at]:{...next.stores.at[at],...own}}}};
}
function groceryShownWeeks(){const start=groceryWeekStart(),next=parseCookingLocalDate(start);next.setDate(next.getDate()+7);const after=cookingLocalDate(next);return groceryPeriod==='next'?[after]:groceryPeriod==='both'?[start,after]:[start]}
function groceryStoreItem(text,original='',store=readIngredientMaster()){return groceryMergeFamily(text,original,store)||groceryShopKey(text,original,store)}
let groceryStoreMemo=null;
/* where these lines (one row of the list) are bought. any = the lasting answer, without a change for just this week */
function groceryStoresFor(lines,{any=false}={}){
 const store=readIngredientMaster(),raw=ingredientMasterCache.raw;let m=groceryStoreMemo;
 if(!m||m.raw!==raw)m=groceryStoreMemo={raw,shop:groceryShop(store),items:new Map()};
 const {stores}=m.shop;if(stores.list.length<2)return [];const ids=[...new Set(lines.map(l=>{const k=l.text+'\n'+(l.original||'');if(!m.items.has(k))m.items.set(k,groceryStoreItem(l.text,l.original,store));return m.items.get(k)}))];
 if(!any&&ids.some(id=>stores.week[id]))for(const week of groceryShownWeeks())for(const id of ids)if(stores.week[id]?.[week])return stores.week[id][week];
 for(const id of ids)if(stores.of[id])return stores.of[id];
 return stores.rules[grocerySectionOf(lines.map(l=>({key:groceryShopKey(l.text,l.original,store),text:l.text,original:l.original})),m.shop)]||[stores.list[0].id];
}
function groceryInView(lines){const id=groceryStoreView();return !id||groceryStoresFor(lines).includes(id)}
function groceryLineInView(line){return groceryInView([{text:line.line,original:line.contributions?.[0]?.original||''}])}
function groceryRowLines(rows){return rows.map(row=>({text:row.dataset.shopText,original:row.dataset.shopOriginal||''}))}
/* All: a quiet store name beside what is not at the main store */
function groceryStoreTag(lines){
 const stores=groceryStores();if(!stores.length||groceryStoreView(stores))return null;const at=groceryStoresFor(lines);if(at[0]===stores[0].id)return null;
 const tag=document.createElement('span');tag.className='grocery-store-tag';tag.textContent=stores.find(s=>s.id===at[0]).name;return tag;
}
/* the store icon opens the store the row is on the list for; undefined = the one picked in Settings */
function groceryLinkStore(lines){const stores=groceryStores();if(!stores.length)return undefined;const id=groceryStoreView(stores)||groceryStoresFor(lines)[0];return shoppingStoreNamed(stores.find(s=>s.id===id).name)}
function groceryStoreTabs(refresh){
 const stores=groceryStores();if(!stores.length)return null;const now=groceryStoreView(stores),bar=document.createElement('div');bar.className='grocery-store-tabs';bar.setAttribute('role','tablist');bar.setAttribute('aria-label','Store to shop at');
 const show=id=>{groceryPicked.clear();try{if(id)localStorage.setItem(GROCERY_STORE_VIEW_KEY,id);else localStorage.removeItem(GROCERY_STORE_VIEW_KEY)}catch(e){}refresh()},order=ids=>saveGroceryShop({...groceryShop(),stores:{...groceryShop().stores,tabs:ids}});
 for(const s of [...(groceryShop().stores.noAll?[]:[{id:'',name:'All'}]),...groceryTabStores()]){const b=document.createElement('button');b.type='button';b.textContent=s.name;b.dataset.store=s.id;b.setAttribute('role','tab');b.setAttribute('aria-selected',String(s.id===now));b.onclick=()=>show(s.id);if(s.id){b.dataset.tab=s.id;bindTabGestures(b,s.id,bar,{ids:()=>groceryShop().stores.tabs,save:order,manage:()=>openGroceryStore(s.id,refresh),redraw:refresh})}bar.append(b)}
 /* her ask 4:13 PM: a + like the one beside the meal tabs; the new store's list opens */const add=document.createElement('button'),had=stores.map(s=>s.id);add.type='button';add.className='meal-plan-add';add.textContent='+';add.title='Add a store';add.setAttribute('aria-label','Add a store');add.onclick=()=>openGroceryStore(null,()=>{const fresh=groceryStores().find(s=>!had.includes(s.id));if(fresh)show(fresh.id);else refresh()});bar.append(add);
 requestAnimationFrame(()=>{const on=bar.querySelector('[aria-selected=true]');if(on)bar.scrollLeft=on.offsetLeft-bar.offsetLeft-(bar.clientWidth-on.offsetWidth)/2});/* with several stores the picked one stays in sight */
 return bar;
}
/* every line that shares a row with these, so the whole row goes to the store */
function groceryStoreItems(lines){const store=readIngredientMaster(),ids=new Set(lines.map(l=>groceryStoreItem(l.text,l.original,store)));for(const [,list]of groceryMergeEntries())for(const e of list){const own=e.keys.map(k=>groceryStoreItem(k.text,k.original,store));if(own.some(id=>ids.has(id)))own.forEach(id=>ids.add(id))}return [...ids]}
/* Store in Edit grocery item and Add grocery item, one per item. Adding from All starts at the store the item was given last time. lines() = what is being edited; next(more) = the record to save, or null when nothing changed */
let groceryStoreRadios=0;
function groceryStorePicker(lines,adding=false){
 const stores=groceryStores();if(!stores.length)return null;const view=groceryStoreView(stores),node=document.createElement('div'),label=document.createElement('p'),choice=document.createElement('div'),weekRow=document.createElement('label'),always=document.createElement('input'),alwaysText=document.createElement('span'),group='grocery-store-'+(++groceryStoreRadios);node.className='grocery-store-pick';
 const usual=()=>{const now=lines();return now.length?groceryStoresFor(now,{any:true})[0]:stores[0].id},had=!adding&&groceryStoresFor(lines())[0]!==usual();let touched=false,picked=adding?view||usual():groceryStoresFor(lines())[0];const usualOf=line=>groceryStoresFor([line],{any:true})[0],mixed=()=>adding&&!touched&&!view&&new Set(lines().map(usualOf)).size>1/* S457 */;
 label.className='grocery-section-label';label.textContent='Store';choice.className='grocery-store-choice';choice.setAttribute('role','radiogroup');choice.setAttribute('aria-label','Store');
 weekRow.className='settings-display-option grocery-store-week';always.type='checkbox';always.className='preference-switch';always.setAttribute('role','switch');always.checked=!had;/* S339 (her note 2026-12-27 9:03 AM): off = only for the week on screen */weekRow.append(always,alwaysText);decoratePreferenceSwitches(weekRow);
 const radios=groceryTabStores().map(s=>{const row=document.createElement('label'),radio=document.createElement('input'),name=document.createElement('span');radio.type='radio';radio.name=group;radio.value=s.id;name.textContent=s.name;radio.onchange=()=>{if(!radio.checked)return;touched=true;picked=s.id;sync()};row.append(radio,name);choice.append(row);return radio});
 const sync=()=>{if(adding&&!touched&&!view)picked=usual();const each=mixed();for(const radio of radios)radio.checked=!each&&radio.value===picked;weekRow.hidden=each||!lines().length||(adding?lines().every(line=>usualOf(line)===picked):picked===usual());alwaysText.textContent='Always at '+stores.find(s=>s.id===picked).name};
 node.append(label,choice,weekRow);sync();
 return {node,sync,nextEach(){/* S457: several items added at once; without a pick each one goes to its usual store */if(mixed())return null;let shop=null;for(const line of lines())shop=this.next([],[line],shop||groceryShop())||shop;return shop},next(more=[],own=lines(),shop=groceryShop()){
  if(!own.length)return null;const lasting=groceryStoresFor(own,{any:true})[0],only=!always.checked&&picked!==lasting;const now=groceryStoresFor(own)[0];if(picked===now&&only===(now!==lasting))return null;
  const items=[...new Set([...groceryStoreItems(own),...more.map(l=>groceryStoreItem(l.text,l.original))])],of={...shop.stores.of},weeks={...shop.stores.week},shown=groceryShownWeeks(),old=cookingLocalDate(new Date(Date.now()-35*864e5));
  for(const item of items){const kept=Object.fromEntries(Object.entries(weeks[item]||{}).filter(([w])=>w>=old&&!shown.includes(w)));if(only)for(const w of shown)kept[w]=[picked];else of[item]=[picked];if(Object.keys(kept).length)weeks[item]=kept;else delete weeks[item]}
  return {...shop,stores:{...shop.stores,of,week:weeks}}}};
}
/* Her ask 2026-12-26 4:12 PM: with store tabs, All is for sorting, not for shopping. A tick there picks the row and never marks it bought (what is bought on a store's tab stays crossed out);
   the bar at the bottom moves the picked ones to a store or takes them off this week's list. Without store tabs the list ticks as always. */
const groceryPicked=new Set();let groceryPickMenu=null;
function groceryPicking(){const stores=groceryStores();return !!stores.length&&!groceryStoreView(stores)}
function groceryPickBar(rows,refresh){
 const bar=document.createElement('div'),count=document.createElement('span'),actions=document.createElement('div');let units=[];bar.className='unassigned-bulk-bar unassigned-float grocery-pick-bar';bar.hidden=true;count.className='unassigned-bulk-count';count.setAttribute('role','status');actions.className='unassigned-bulk-actions';
 const button=(kind,label,run)=>{const b=document.createElement('button');b.type='button';b.className='recipe-bulk-labeled-action';setIconButton(b,kind,label);const t=document.createElement('span');t.textContent=label;b.append(t);b.onclick=run;actions.append(b);return b};
 const chosen=()=>units.filter(u=>groceryPicked.has(u.id)),parts=picks=>picks.flatMap(u=>u.parts),clear=()=>{groceryPicked.clear();for(const u of units)u.check.checked=false;sync()};
 button('move','Move',()=>openGroceryMove(parts(chosen()).map(p=>p.own),refresh));const remove=button('delete','Remove',()=>removeGroceryPicks(chosen(),refresh));button('cancel','Close',clear);bar.append(count,actions);
 const sync=()=>{const picks=chosen();bar.hidden=!picks.length;count.textContent=picks.length+' selected';remove.disabled=!parts(picks).some(p=>!p.restock)};
 return {bar,show(){
  const on=groceryPicking();units=[];rows.classList.toggle('grocery-picking',on);groceryPickMenu=null;if(!on){groceryPicked.clear();bar.hidden=true;return}
  for(const head of rows.querySelectorAll('.master-grocery-item')){
   const check=head.querySelector(':scope>input[type=checkbox],:scope>.grocery-checkbox-target>input');if(!check)continue;const merged=head.parentElement.classList.contains('grocery-merged'),row=merged?head.parentElement:head;
   row.dataset.bought=check.checked?'1':'0';head.classList.toggle('grocery-bought',check.checked);head.querySelectorAll('.grocery-contribution>input').forEach(x=>x.remove());
   if(!merged&&head.closest('.grocery-merged-items')){check.remove();continue}/* the row moves as a whole */
   const part=r=>r.groceryLine?{own:{text:r.groceryLine[1].line,original:r.groceryLine[1].contributions?.[0]?.original||''},sources:r.groceryLine[1].contributions||[],name:r.groceryLine[1].line}:r.groceryManual?{own:{text:r.groceryManual.text},typed:r.groceryManual.id,name:r.groceryManual.text}:{own:{text:r.groceryRestock.name},restock:true};
   const id=merged?row.dataset.mergeKey:row.groceryLine?JSON.stringify([row.groceryLine[1].section||'',row.groceryLine[0]]):row.groceryManual?'typed|'+row.groceryManual.id:'restock|'+row.groceryRestock.id;units.push({id,check,parts:(merged?row.shopRows:[row]).map(part)});
   check.classList.add('grocery-pick');check.indeterminate=false;check.checked=groceryPicked.has(id);check.setAttribute('aria-label','Select '+check.getAttribute('aria-label'));check.onchange=()=>{if(check.checked)groceryPicked.add(id);else groceryPicked.delete(id);sync()};
  }
  const ids=new Set(units.map(u=>u.id));for(const id of [...groceryPicked])if(!ids.has(id))groceryPicked.delete(id);sync();
  groceryPickMenu=()=>({tickAll:pick=>{for(const u of units){u.check.checked=pick;if(pick)groceryPicked.add(u.id)}if(!pick)groceryPicked.clear();sync()},selectOff:groceryPicked.size===units.length,deselectOff:!groceryPicked.size});
 }};
}
function openGroceryMove(lines,refresh){
 const count=groceryPicked.size,title='Move '+count+(count===1?' item':' items')+' to',dialog=compactMealDialog(title,title,{sheet:true}),list=document.createElement('div'),at=new Set(lines.map(l=>groceryStoresFor([l])[0]));list.className='keep-meal-choices';list.setAttribute('role','radiogroup');list.setAttribute('aria-label',title);
 for(const s of groceryTabStores()){const row=document.createElement('label'),radio=document.createElement('input'),name=document.createElement('span');row.className='keep-meal-choice';radio.type='radio';radio.name='grocery-move';radio.value=s.id;radio.checked=at.size===1&&at.has(s.id);name.textContent=s.name;name.className='grocery-move-name';radio.onclick=()=>dialog.run(()=>moveGroceriesTo(lines,s,count,refresh));row.append(radio,name);list.append(row)}
 dialog.box.append(list);
}
function moveGroceriesTo(lines,to,count,refresh){
 const shop=groceryShop(),of={...shop.stores.of},week={...shop.stores.week},shown=groceryShownWeeks();
 for(const item of groceryStoreItems(lines)){of[item]=[to.id];const kept=Object.fromEntries(Object.entries(week[item]||{}).filter(([w])=>!shown.includes(w)));if(Object.keys(kept).length)week[item]=kept;else delete week[item]}
 if(!saveGroceryShop({...shop,stores:{...shop.stores,of,week}}))return;groceryPicked.clear();refresh();
}
function removeGroceryPicks(picks,refresh){
 const parts=picks.flatMap(u=>u.parts),sources=parts.flatMap(p=>p.sources||[]),typed=new Set(parts.map(p=>p.typed).filter(Boolean)),gone=picks.filter(u=>u.parts.some(p=>!p.restock)).length;if(!gone)return;
 try{const before=JSON.parse(captureState());if(typed.size)before.manualGroceriesUndo=manualGroceryItems();if(sources.length)addGroceryRemovals(sources);if(typed.size)saveManualGroceryItems(manualGroceryItems().filter(item=>!typed.has(item.id)));snapshot(JSON.stringify(before))}catch(e){showAppMessage(e.message);return}
 groceryPicked.clear();refresh();showServingUndoToast(gone+(gone===1?' item':' items')+' removed from '+(sources.length?groceryWeekWords(sources):"this week's list")+'.'+(gone<picks.length?' Restock items stay until you buy them.':''));
}
/* Stores, in Settings > Groceries */
const GROCERY_STORES_ICON='<path d="M3.5 9 5 4h14l1.5 5"/><path d="M3.5 9a2.8 2.8 0 0 0 5.6 0 2.8 2.8 0 0 0 5.8 0 2.8 2.8 0 0 0 5.6 0"/><path d="M5 11.6V20h14v-8.4"/><path d="M10 20v-4.5h4V20"/>';
/* S332 (her ask 2026-12-27 7:59 AM): the Display store tabs switch, and under it a short list of common stores to tick, her own ones and Add a store. The rows never change places. */
const COMMON_GROCERY_STORES=['Walmart','Costco','WinCo','Target','Kroger','Fred Meyer','Albertsons','Safeway'];
let groceryStoresRedraw=null;/* a store added or moved on the Shopping List shows here too */
function groceryStoresSetting(refresh){
 const label=document.createElement('label'),check=document.createElement('input'),box=document.createElement('div'),note=document.createElement('p'),list=document.createElement('div'),add=document.createElement('button'),allRow=document.createElement('label'),all=document.createElement('input'),plain=name=>name.toLowerCase().replace(/[^a-z0-9]/g,'');
 label.className='settings-display-option';label.dataset.storeTabs='';check.type=all.type='checkbox';check.className=all.className='preference-switch';check.setAttribute('role','switch');all.setAttribute('role','switch');label.append(check,document.createTextNode('Display store tabs'));
 box.className='grocery-store-settings';note.className='settings-display-option-help';list.setAttribute('role','group');list.setAttribute('aria-label','Stores you shop at');add.type='button';add.className='store-order-reset store-section-add';add.innerHTML=grocerySectionPlus+'Add a store';allRow.className='settings-display-option';allRow.append(all,document.createTextNode('Show an All tab with everything'));box.append(note,list,add,allRow);
 const changed=()=>{groceryStoresRedraw?.();refresh()},put=(stores,shop=groceryShop(),more={})=>{saveGroceryShop({...shop,stores:{show:true,...stores}},'',null,more);changed()};
 check.onchange=()=>put({...groceryShop().stores,show:check.checked});all.onchange=()=>put({...groceryShop().stores,noAll:!all.checked});add.onclick=()=>openGroceryStore(null,changed);
 const row=(name,s,was,i)=>{const line=document.createElement('div'),pick=document.createElement('label'),tick=document.createElement('input'),text=document.createElement('span'),{stores}=groceryShop();line.className='grocery-store-row';line.dataset.store=s?.id||'';tick.type='checkbox';tick.className='check';tick.checked=!!s;text.textContent=name;pick.append(tick,text);line.append(pick);
  if(s){if(s.id===stores.list[0].id){const sub=document.createElement('small');sub.textContent='Main store';text.append(sub)}
   const b=document.createElement('button');b.type='button';b.className='ingredient-master-cat-rename';b.title='Edit '+name;b.setAttribute('aria-label','Edit '+name);b.innerHTML='<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'+appIconSvg.rename+'</svg>';b.onclick=()=>openGroceryStore(s.id,changed);line.append(b);holdToEdit(line,b.onclick)}
  tick.onchange=()=>{const shop=groceryShop();if(tick.checked){const next=groceryStoreBack(shop,name,was);put(next.stores,next)}else{const {next,more}=groceryStoreDropped(shop,s.id,true);put(next.stores,next,more)/* no note: ticking it again brings all of it back */}
   list.children[i]?.querySelector('input').focus({preventScroll:true})};return line};
 function draw(){const {stores}=groceryShop(),on=groceryStoreTabsOn(stores);check.checked=on;box.hidden=!on;if(!on)return;
  const named=(l,n)=>l.find(s=>plain(s.name)===plain(n)),common=COMMON_GROCERY_STORES.map(n=>{const s=named(stores.list,n),k=s?null:named(stores.kept,n);return [(s||k)?.name||n,s,k]}),others=[...stores.list.map(s=>[s.name,s]),...stores.kept.map(k=>[k.name,null,k])].filter(([n])=>!COMMON_GROCERY_STORES.some(c=>plain(c)===plain(n))).sort((a,b)=>a[0].localeCompare(b[0]));
  note.textContent=stores.list.length>1?'Tap a pencil to pick what you buy at that store. The rest is on your main store\u2019s list.':'Tick two or more stores to get a tab for each.';list.replaceChildren(...[...common,...others].map(([n,s,k],i)=>row(n,s,k,i)));allRow.hidden=stores.list.length<2;all.checked=!stores.noAll}
 draw();groceryStoresRedraw=()=>{if(box.isConnected)draw()};return [label,box];
}
/* a store off the list. keep = its name, items, sections and place wait in stores.kept until it is ticked again */
function groceryStoreDropped(shop,id,keep=false){
 const {stores}=shop,store=readIngredientMaster(),at=stores.list.findIndex(s=>s.id===id),list=stores.list.filter(s=>s.id!==id),next={...shop,stores:{...stores,list}},more={},left=list.length===1&&stores.at[list[0].id],its=map=>Object.keys(map).filter(k=>map[k][0]===id);
 if(keep)next.stores.kept=[...stores.kept,{...stores.list[at],main:!at,tab:stores.tabs.indexOf(id),of:its(stores.of),rules:its(stores.rules),names:Object.fromEntries(its(stores.of).filter(k=>shop.names[k]).map(k=>[k,shop.names[k]])),...(stores.at[id]?{at:stores.at[id]}:{})}];
 if(left){/* one list again: it keeps the last store's sections, and her own ones from All */const extra=shop.own.map(s=>s.id).filter(s=>shop.sections.includes(s)&&!left.sections.includes(s)),{titles,...rest}=left;Object.assign(next,rest,{sections:[...left.sections.filter(s=>s!=='other'),...extra,'other'],gone:left.gone.filter(s=>!extra.includes(s)),shown:[...left.shown,...shop.shown.filter(s=>extra.includes(s))],moved:{...Object.fromEntries(Object.entries(shop.moved).filter(([,s])=>extra.includes(s))),...left.moved},own:shop.own.map(s=>titles[s.id]?{...s,name:titles[s.id]}:s)});
  if(left.sections.at(-1)!=='other'&&!extra.length)next.sections=left.sections;more.catNames={...(store?.catNames||{}),...Object.fromEntries(Object.entries(titles).filter(([s])=>!s.startsWith('own-')))}}
 return {next,more};
}
/* ticked: as it was before it was unticked, or new. What went to another store meanwhile stays there. */
function groceryStoreBack(shop,name,was=null){
 const {stores}=shop,id=was?.id||'store-'+(crypto.randomUUID?.()||Date.now().toString(36)+Math.random().toString(36).slice(2)),one={id,name};
 if(!was)return {...shop,stores:{...stores,list:[...stores.list,one]}};
 const of={...stores.of},rules={...stores.rules},tabs=[...stores.tabs];for(const k of was.of)if(!of[k])of[k]=[id];for(const s of was.rules)if(!rules[s])rules[s]=[id];tabs.splice(was.tab,0,id);
 return {...shop,names:{...was.names,...shop.names},stores:{...stores,list:was.main?[one,...stores.list]:[...stores.list,one],tabs,of,rules,kept:stores.kept.filter(k=>k.id!==id),at:was.at?{...stores.at,[id]:was.at}:stores.at}};
}
/* one store: its name, and what is bought there. An item is at one store, so ticking it here takes it off the other. The main store has no list: it gets whatever is not picked for another store. */
function openGroceryStore(id,after){
 const store=readIngredientMaster(),shop=groceryShop(store),{stores}=shop,at=stores.list.findIndex(s=>s.id===id),first=!stores.list.length,isMain=id?at===0:first,self=id||'store-'+(crypto.randomUUID?.()||Date.now().toString(36)+Math.random().toString(36).slice(2)),mainId=stores.list[0]?.id||self;
 const d=recipeBulkDialog(id?'Edit store':'Add a store',null,true);d.overlay.classList.add('ingredient-master-pop','ingredient-master-rename-pop','grocery-section-pop','grocery-store-pop');
 const field=document.createElement('input');field.type='text';field.maxLength=40;field.className='manual-grocery-field ingredient-master-name-field';field.value=id?stores.list[at].name:'';field.placeholder='Store name';field.setAttribute('aria-label','Store name');const error=document.createElement('p');error.className='ingredient-master-error';error.setAttribute('role','alert');error.hidden=true;d.panel.append(field,error);const say=text=>{error.textContent=text;error.hidden=false};field.oninput=()=>{error.hidden=true;ask()};
 let ask=()=>{},entries=[],heads=new Map(),main=null;
 const names={...shop.names};let to=(was,on)=>on?self:was===self?mainId:was;/* unticked: back where it was, or at the main store */
 if(first){const p=document.createElement('p');p.className='muted';p.textContent='This is your main store. Next, add the other store and tick what you buy there.';d.panel.append(p)}
 else if(isMain){const p=document.createElement('p');p.className='muted';p.textContent='This is your main store: everything you don\u2019t pick for another store is on its list.';d.panel.append(p)}
 else{
  const found=new Map(),add=(ids,name,sub,section,week,line)=>{ids=ids.filter(x=>!found.has(x));if(!ids.length)return;const now=ids.map(x=>stores.of[x]).find(Boolean),entry={ids,name,sub,section,week,was:(now||stores.rules[section]||[mainId])[0],own:!!now};for(const x of ids)found.set(x,entry);entry.on=entry.start=entry.was===self;entries.push(entry)};
  for(const [section,rows]of groceryMergeEntries())for(const e of rows)add([...new Set(e.keys.map(k=>groceryStoreItem(k.text,k.original,store)))],e.texts.length>1?e.name:e.texts[0],e.texts.length>1?e.texts.join(' + '):'',section,true);
  for(const item of restockGroceries())add([groceryStoreItem(item.name,'',store)],item.name,'',groceryAisle(item.name),true);
  for(const key of Object.keys(stores.of))if(!found.has(key))add([key],names[key]||(key.endsWith('|packed')?'Canned '+groceryFamilyName(store,key).toLowerCase():groceryFamilyName(store,key.replace(/^text:/,''))),'',shop.moved[key]||(key.endsWith('|packed')?groceryKeptSection('pantry'):groceryAisle(key.split('|')[0].replace(/^text:/,''))),false);
  for(const [key,item]of Object.entries(store?.items||{}))add([groceryStoreItem(key,'',store)],ingredientMasterItemName(store,key),'',groceryMasterSection(store,key,item.label||key),false);
  const place=new Map(shop.sections.map((s,i)=>[s,i]));for(const s of shop.sections){const was=stores.rules[s]?.[0]||mainId;heads.set(s,{on:was===self,start:was===self,was})}
  const label=document.createElement('p');label.className='grocery-section-label';ask=()=>{const n=field.value.trim().replace(/\s+/g,' ');label.textContent='What do you buy at '+(n||'this store')+'?'};ask();
  const note=document.createElement('p');note.className='muted grocery-store-note';note.textContent='Tick a whole section or single items. The app remembers them.';
  const search=document.createElement('input');search.type='search';search.className='manual-grocery-field';search.maxLength=80;search.placeholder='Search or add an item';search.setAttribute('aria-label',search.placeholder);const list=document.createElement('div');list.className='recipe-bulk-choice-list grocery-section-items grocery-store-items';
  const typed=()=>{const text=search.value.trim().replace(/\s+/g,' ');if(!text)return null;return {id:groceryStoreItem(text,'',store),name:text.charAt(0).toUpperCase()+text.slice(1),known:entries.some(e=>e.name.toLowerCase()===text.toLowerCase())||found.has(groceryStoreItem(text,'',store))}};
  const sectionNamed=()=>shop.sections.some(s=>grocerySectionHit(groceryShopTitle(store,s),search.value))/* Enter after a section's name only searches; the Add button still adds */;
  const addTyped=()=>{const one=typed();if(!one||one.known)return;names[one.id]=one.name;add([one.id],one.name,'',groceryAisle(one.name),false);found.get(one.id).on=true;search.value='';draw();search.focus()};
  const draw=()=>{const q=search.value.trim().toLowerCase(),one=typed(),top=list.scrollTop;list.replaceChildren();let count=0;
   if(one&&!one.known){const b=document.createElement('button');b.type='button';b.className='store-order-reset store-section-add grocery-section-new';b.innerHTML=grocerySectionPlus;const words=document.createElement('span');words.textContent='Add \u201c'+one.name+'\u201d';b.append(words);b.onclick=addTyped;list.append(b)}
   const sections=[...shop.sections].sort((a,b)=>place.get(a)-place.get(b)).map(s=>({s,title:groceryShopTitle(store,s),items:entries.filter(e=>e.section===s).sort((a,b)=>Number(b.week)-Number(a.week)||(a.week?0:a.name.localeCompare(b.name)))}));
   for(const {s,title,items,named}of grocerySearchSections(sections,q,e=>(e.name+' '+e.sub).toLowerCase().includes(q)||!!one&&e.ids.includes(one.id))){
    const head=heads.get(s),mine=entries.filter(e=>e.section===s),shown=named?items:items.filter(e=>q||e.week||e.start||e.on).slice(0,80),whole=head&&(!q||named)/* the whole section is on screen, so its box is too */;
    if(!shown.length&&!whole)continue;const h=document.createElement(whole?'label':'div');h.className='ingredient-master-heading grocery-store-head';
    if(whole){const c=document.createElement('input');c.type='checkbox';c.className='check';c.checked=head.on;c.indeterminate=!head.on&&mine.some(e=>e.on);c.setAttribute('aria-label','All of '+title);c.onchange=()=>{head.on=c.checked;for(const e of mine)e.on=c.checked;draw()};h.append(c)}
    const t=document.createElement('span');t.textContent=title;h.append(t);if(whole&&head.on){const more=document.createElement('small');more.textContent='New ones too';h.append(more)}list.append(h);
    for(const e of shown){count++;const row=document.createElement('label'),c=document.createElement('input'),text=document.createElement('span');row.className='recipe-bulk-choice grocery-section-item';c.type='checkbox';c.className='check';c.checked=e.on;c.onchange=()=>{e.on=c.checked;draw()};text.className='grocery-section-item-name';text.textContent=e.name;if(e.sub){const sub=document.createElement('span');sub.className='grocery-merged-amounts';sub.textContent=e.sub;text.append(sub)}row.append(c,text);
     if(!e.on&&e.was!==self&&e.was!==mainId){const from=document.createElement('span');from.className='grocery-section-item-from';from.textContent='at '+stores.list.find(x=>x.id===e.was).name;row.append(from)}list.append(row)}}
   if(!count&&q&&!list.children.length){const none=document.createElement('p');none.className='muted';none.textContent='No items match.';list.append(none)}list.scrollTop=top};
  search.onkeydown=e=>{if(e.key==='Enter'&&!e.isComposing){e.preventDefault();if(!sectionNamed())addTyped()}};search.oninput=()=>{list.scrollTop=0;draw()};draw();
  const body=[label,note,search,list];
  if(id){const row=document.createElement('label'),text=document.createElement('span');main=document.createElement('input');row.className='settings-display-option grocery-section-keep';main.type='checkbox';main.className='preference-switch';main.setAttribute('role','switch');text.textContent='Main store (everything you don\u2019t pick for another store)';row.append(main,text);d.panel.append(row);decoratePreferenceSwitches(row);main.onchange=()=>{for(const el of body)el.hidden=main.checked}}
  d.panel.append(...body);dismissibleTip(d.panel,note,'grocery-store-note');
 }
 const done=(next,message,more={})=>{d.close(false,true);if(saveGroceryShop(next,message,after,more)){document.querySelector('.serving-undo-toast')?.classList.add('staged-undo-toast');after()}};
 const save=()=>{const name=field.value.trim().replace(/\s+/g,' '),low=name.toLowerCase();if(!name){say('Type the store\u2019s name.');field.focus();return}
  if(low==='all'){say('Pick another name.');field.focus();return}if(stores.list.some(s=>s.id!==id&&s.name.toLowerCase()===low)){say(name+' is already a store.');field.focus();return}
  let list=id?stores.list.map(s=>s.id===id?{id,name}:s):[...stores.list,{id:self,name}];
  if(main?.checked){done({...shop,stores:{...stores,list:[list.find(s=>s.id===id),...list.filter(s=>s.id!==id)]}},'');return}
  const of={...stores.of},rules={...stores.rules},week={...stores.week};let changed=!id||name!==stores.list[at].name;
  for(const [s,h]of heads)if(h.on!==h.start){changed=true;const store=to(h.was,h.on);if(store===mainId)delete rules[s];else rules[s]=[store]}
  for(const e of entries){const rule=rules[e.section]?.[0]||mainId,store=to(e.was,e.on);if(e.on!==e.start){changed=true;for(const x of e.ids)delete week[x]/* a choice for one week gives way */}
   if(e.on===e.start&&!e.own&&store===rule)continue;if(e.on===e.start&&e.own&&!heads.get(e.section))continue;for(const x of e.ids)if(store===rule)delete of[x];else{of[x]=[store];names[x]=names[x]||e.name}}
  if(!changed){d.close();return}done({...shop,names,stores:{...stores,list,of,rules,week}},'')};
 const bar=document.createElement('div');bar.className='meal-unified-actions ingredient-master-actions';const button=(kind,label,run,cls='')=>{const b=document.createElement('button');b.type='button';b.className=cls;setIconButton(b,kind,label);b.onclick=run;bar.append(b)};
 button('save','Save store',save,'example-groups-add ingredient-master-save');
 if(id)button('delete','Delete store',()=>{const {next,more}=groceryStoreDropped(shop,id),list=next.stores.list;done(next,stores.list[at].name+' deleted.'+(list.length?' Its items are on your '+list[0].name+' list now.':''),more)});
 button('cancel','Cancel',()=>d.close());d.panel.append(bar);field.onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();save()}};if(!id)field.focus();
}
/* S310 (her ask 2026-12-26 1:36 PM Boise): similar items share one row on the one-list Shopping List. The row shows every amount as written and never a made-up total.
   What merges by itself: lines of one master-list item, and a produce item under another form (lime juice, zest or wedges are limes; grated ginger is ginger).
   Not: canned beside fresh, a dried herb beside a fresh one, or a line that names several foods. Remembered with the store order, so it is in backups and Undo:
   store.shop.merge = {apart:[families she unmerged], groups:[{id,name,keys}] she merged}; a key is 'item:'+family or 'line:'+wording.
   out = lines dragged out of a merged row on their own (their wording, or groceryLineExact). */
function groceryMergeRecord(value){const m=value&&typeof value==='object'&&!Array.isArray(value)?value:{},strings=v=>Array.isArray(v)?[...new Set(v.filter(x=>typeof x==='string'&&x))]:[];return {apart:strings(m.apart),out:strings(m.out),groups:(Array.isArray(m.groups)?m.groups:[]).filter((x,i,all)=>x&&typeof x.id==='string'&&x.id&&typeof x.name==='string'&&x.name.trim()&&all.findIndex(y=>y?.id===x.id)===i).map(x=>({id:x.id,name:x.name.trim(),keys:strings(x.keys)})).filter(x=>x.keys.length)}}
const GROCERY_DRIED_TOO=/^(?:oregano|thyme|rosemary|sage|dill|basil|marjoram|tarragon|parsley|coriander|ginger)$/,GROCERY_SAME_FOOD={'scallion':'green onion','spring onion':'green onion','italian parsley':'flat leaf parsley','egg yolk':'egg','grape tomato':'cherry tomato','jalapeno pepper':'jalapeno','crimini mushroom':'cremini mushroom','parmesan cheese':'parmesan','grated parmesan cheese':'grated parmesan','feta cheese':'feta','provolone cheese':'provolone','sharp cheddar cheese':'sharp cheddar','fettuccine noodle':'fettuccine','fettuccine pasta':'fettuccine','spaghetti noodle':'spaghetti','spaghetti pasta':'spaghetti','tilapia fillet':'tilapia','sriracha sauce':'sriracha','white long grain rice':'long grain white rice','chicken breast halve':'chicken breast','beef brisket':'brisket','green onion scallion':'green onion','lime juice from lime':'lime','lemon juice from lemon':'lemon'};
/* the same thing to buy, worded longer: 'cherry or grape tomatoes' is cherry tomatoes, 'kidney beans with liquid' is kidney beans */
function groceryPlainFood(key,words,store){
 const either=words.replace(/\([^()]*\)/g,' ').match(/\bor ([a-z][a-z' -]*?)([a-z]+)\s*(?:,.*)?$/);
 if(either&&!key.includes(' ')&&new RegExp('\\b'+key+'(?: or|,)').test(words)&&!either[1].split(/[ -]/).includes(key)){const noun=ingredientMasterKey(either[2]),full=key+' '+noun;if(noun&&noun!==key&&(store?.items?.[full]||full==='cherry tomato'))key=full}
 const wet=/,? (?:with|in|and) (?:(?:its|their|the|it) )?(?:own )?(?:liquid|juice)$/,plain=(wet.test(key)?ingredientMasterKey(key.replace(wet,''))||key:key).replace(/ (?:un)?drained(?: and rinsed)?$/,'').replace(/^(?:undrained|drained|rinsed|uncooked|trimmed|knob of|whole(?= (?:egg|lemon|lime|chicken (?:breast|thigh|wing|leg))$)) /,'');
 return GROCERY_SAME_FOOD[plain]||plain;
}
function groceryMergeFamily(text,original='',store=readIngredientMaster()){
 const raw=ingredientMasterKey(text),line=original&&(!raw||ingredientMasterKey(original)===raw)?original:text,keys=ingredientMasterKeys(line,store);if(keys.length!==1)return '';
 const known=part=>{const key=ingredientMasterKey(part);return !!key&&key.split(' ').length<4&&!/\b(?:leaf|leaves|stems?|seeds?|ribs?|peel|pith|skin|tops?|ends?|bones?|removed|on|off)\b/.test(key)&&ingredientMasterCategory(key,key)!=='other'},words=String(text||'').toLowerCase(),parts=words.replace(/\([^()]*\)/g,' ').split(/\s*(?:[,;]|\band\b|&)\s*/).filter(Boolean);
 if(/;|\b(?:toppings?|enhancers?|garnish(?:es)?)\s*:/.test(words)||!/ or /.test(words)&&parts.length>1&&parts.slice(1).some(part=>known(part)&&ingredientMasterKey(part)!==raw&&!keys[0].split(' ').includes(ingredientMasterKey(part))))return '';/* 'fresh mint, basil and parsley' is a list, not mint */
 let key=GROCERY_SAME_FOOD[keys[0]]||keys[0];const produce=k=>ingredientMasterCategory(k,k)==='produce';
 if(!store?.items?.[key]?.combine){
  key=groceryPlainFood(key,words,store);
  const cut=key.match(/^(?:thinly |freshly )?(?:sliced|diced|cubed|grated|squeezed|ripe) (.+)$/);if(cut&&produce(cut[1])&&!/tomato|chile|peach|olive|beet|pineapple|apple/.test(cut[1]))key=GROCERY_SAME_FOOD[cut[1]]||cut[1];
  const fruit=key.match(/^(lemon|lime|orange|grapefruit) (juice|zest|peel|rind|wedge|slice)$/);if(fruit&&(fruit[2]!=='juice'||/^l/.test(fruit[1])))key=fruit[1];/* orange juice is mostly bought as juice */
 }
 key=ingredientMasterAliasOf(ingredientMasterMergeOf(store),key);
 if(/\b(?:cans?|canned|tins?|jars?|cartons?|bottles?|bottled)\b/.test(words)&&/^(?:produce|meat)$/.test(ingredientMasterCategory(key,key)))return key+'|packed';
 if(GROCERY_DRIED_TOO.test(key)&&/\b(?:tsps?|teaspoons?|tbsps?|tablespoons?)\b/.test(words)&&!/\b(?:fresh(?:ly)?|leaves|leaf|sprigs?|chopped|minced|grated|sliced|peeled|torn|packed|root|or)\b/.test(words))return key+'|dried';
 return key;
}
function groceryMergeWording(text){return 'line:'+(ingredientMasterWording(text)||String(text||'').trim().toLowerCase())}
/* where a line goes: {key: rows with the same key share one row, group: hers, family, own: its wording} */
function groceryMergePlace(text,original,merge,store){const own=groceryMergeWording(text),family=groceryMergeFamily(text,original,store),out=groceryLineOut(text,merge),free=!!family&&!out&&!merge.apart.includes(family),group=out?null:merge.groups.find(g=>g.keys.includes(groceryLineExact(text)))||merge.groups.find(g=>g.keys.includes(own))||free&&merge.groups.find(g=>g.keys.includes('item:'+family))||null;return {own,family,free,group,apart:out||!!family&&!free&&!group,key:group?'group:'+group.id:free?'item:'+family:''}}
/* S338 (her phone 2026-12-27): an unmerged line has a place of its own, so '1 onion' can be dragged away from '2 onions'. Its key is its wording, or the whole line where two on the list share a wording. Without a place of its own it stands where its item does. */
function groceryLineExact(text){return 'line:='+String(text||'').normalize('NFKC').trim().toLowerCase().replace(/\s+/g,' ')}
function groceryLineOut(text,merge){return !!merge.out.length&&(merge.out.includes(groceryMergeWording(text))||merge.out.includes(groceryLineExact(text)))}
function groceryLineMoved(line,shop){if(!Object.keys(shop.moved).some(key=>key.startsWith('line:')))return '';const own=shop.moved[groceryLineExact(line.text)]||shop.moved[groceryMergeWording(line.text)];return own&&groceryMergePlace(line.text,line.original||'',shop.merge,readIngredientMaster()).apart?own:''}
function groceryFamilyName(store,family){const key=family.split('|')[0],item=store?.items?.[key];if(item?.name)return ingredientMasterItemName(store,key);const name=groceryCountName({unit:'',name:key==='garlic'?'garlic':key,hi:2}).replace(/\b(bean|chickpea|pea|lentil|mushroom|noodle|olive|chive|skewer)$/,'$1s');return name.charAt(0).toUpperCase()+name.slice(1)}
/* similar items that are not merged stay next to each other: a line with no place of its own goes after the last one of its kind ('yellow onion' after 'onion') */
function groceryNearSimilar(list,spot,kind){const out=[];for(const x of [...list].sort((a,b)=>spot(a)===spot(b)?0:spot(a)-spot(b))){let at=-1;const mine=kind(x);if(spot(x)===Infinity&&mine)out.forEach((y,i)=>{if(kind(y)===mine)at=i});if(at<0)out.push(x);else out.splice(at+1,0,x)}return out}
function groceryKind(family,key){return String(family||key||'').split('|')[0].replace(/^text:/,'').split(' ').pop()}
function unmergeGroceries(place,name,refresh){const shop=groceryShop(),merge=shop.merge,next=place.group?{...merge,groups:merge.groups.filter(g=>g.id!==place.group.id)}:{...merge,apart:[...merge.apart,place.family]};if(saveGroceryShop({...shop,merge:next},'',refresh))refresh()}
/* S319 (her ask 2026-12-26 7:12 PM Boise): lines from the same recipe stand together, and only the last of them names it. A line for several recipes keeps its own names, they have ticks. */
function groceryRecipesTogether(members){
 const from=new Map(),blocks=new Map();for(const row of members){const links=[...row.querySelectorAll('.grocery-recipe-link')],id=links.length===1?(links[0].dataset.mealId||row.groceryManual?.recipeId||'')+'|'+links[0].textContent:row;from.set(row,id);if(!blocks.has(id))blocks.set(id,[]);blocks.get(id).push(row)}
 const order=[...blocks.values()].flat();order.forEach((row,i)=>row.classList.toggle('grocery-same-recipe',i+1<order.length&&from.get(row)===from.get(order[i+1])));return order;
}
/* one row for several: a head that ticks them all, and under it, once opened, each line with its own tick, recipe and pencil, and Unmerge across from the name (her picture 2026-12-27) */
function groceryMergedRow(place,members,store,refresh){
 const name=place.group?place.group.name:groceryFamilyName(store,place.family),wrap=document.createElement('div'),head=document.createElement('div'),check=document.createElement('input'),target=document.createElement('label'),details=document.createElement('span'),title=document.createElement('button'),amounts=document.createElement('span'),body=document.createElement('div'),openKey='merged|'+place.key;
 const ticked=row=>row.groceryManual?row.groceryManual.checked:groceryItemChecked(...row.groceryLine),some=row=>ticked(row)||!!row.querySelector('input[type=checkbox]')?.indeterminate;
 wrap.className='grocery-merged';wrap.dataset.mergeKey=openKey;head.className='master-grocery-item';check.type='checkbox';check.checked=members.every(ticked);check.indeterminate=!check.checked&&members.some(some);check.setAttribute('aria-label',name);check.onchange=()=>tickGroceryRows(members,check.checked,refresh);
 target.className='grocery-checkbox-target';target.append(check);details.className='grocery-item-details';title.type='button';title.className='grocery-ingredient-name';title.textContent=name;amounts.className='grocery-merged-amounts';
 const order=groceryRecipesTogether(members);order.forEach((row,i)=>{if(i)amounts.append(' + ');const part=document.createElement('span');part.textContent=row.dataset.shopText;if(ticked(row)&&!check.checked)part.className='grocery-merged-got';amounts.append(part)});
 const at=groceryLinkStore(groceryRowLines(members)),saved=members.find(row=>shoppingProducts()[shoppingProductKey(shoppingSearchName(row.dataset.shopText),at)]),shop=shoppingLinkNode(shoppingProducts()[shoppingProductKey(shoppingSearchName(name),at)]||!saved?name:saved.dataset.shopText,refresh,at),actions=document.createElement('span');actions.className='grocery-row-actions';if(shop)actions.append(shop);
 body.className='grocery-merged-items';for(const row of order){row.querySelector('.grocery-shopping-link')?.remove();row.groceryShowSource?.();body.append(row)}
 const undo=document.createElement('button');undo.type='button';undo.className='grocery-unmerge';undo.setAttribute('aria-label','Unmerge '+name);undo.innerHTML='<svg viewBox="0 0 24 24" aria-hidden="true">'+GROCERY_SPLIT_ICON+'</svg>Unmerge';undo.onclick=()=>unmergeGroceries(place,name,refresh);
 const draw=()=>{const open=expandedGrocerySources.has(openKey);body.hidden=undo.hidden=!open;amounts.hidden=open;title.setAttribute('aria-expanded',String(open))};title.onclick=()=>{if(!expandedGrocerySources.delete(openKey))expandedGrocerySources.add(openKey);draw()};draw();
 details.append(title,amounts);head.append(target,details,undo,actions);wrap.append(head,body);wrap.groceryEdit=()=>{expandedGrocerySources.add(openKey);draw()};/* a hold opens it: each line has its own pencil */
 const lead=members.find(row=>row.dataset.shopKey===place.family)||members[0];Object.assign(wrap.dataset,{shopKey:lead.dataset.shopKey,shopText:lead.dataset.shopText,shopOriginal:lead.dataset.shopOriginal,shopName:name});wrap.shopRows=[lead,...members.filter(row=>row!==lead)];return wrap;
}
function tickGroceryRows(rows,checked,refresh){withGroceryCheckSchedules(()=>{try{
 const typed=rows.filter(row=>row.groceryManual).map(row=>row.groceryManual),before=JSON.parse(captureState());if(typed.length){before.manualGroceriesUndo=manualGroceryItems();before.restockTicksUndo=restockTicks()}snapshot(JSON.stringify(before));
 setGroceryItemsChecked(new Map(rows.filter(row=>row.groceryLine).map(row=>row.groceryLine)),checked);localStorage.setItem('mealRotationCheckedIngredientsV1',JSON.stringify([...checkedIngredients]));
 if(typed.length){const ids=new Set(typed.map(item=>item.id));saveManualGroceryItems(manualGroceryItems().map(item=>ids.has(item.id)?{...item,checked}:item));for(const item of typed)tickRestockTwin(item.text,checked)}
 }catch(e){showAppMessage(e.message)}refresh()})}
const GROCERY_MERGE_ICON='<path d="m8 6 4-4 4 4"/><path d="M12 2v10.3a4 4 0 0 1-1.17 2.87L4 22"/><path d="m20 22-5-5"/>',GROCERY_SPLIT_ICON='<path d="M16 3h5v5"/><path d="M8 3H3v5"/><path d="M12 22v-8.3a4 4 0 0 0-1.17-2.87L3 3"/><path d="m15 9 6-6"/>';/* the master list's Combine and Split */
/* what the one-list view shows now, a merged row as one entry, in the same order */
/* the lines of a row she merged by hand, in the order of its keys: the item the others were dropped on leads */
function groceryGroupOrder(group,list,read,store){const spot=x=>{const [text,original]=read(x),at=[groceryLineExact(text),groceryMergeWording(text),'item:'+groceryMergeFamily(text,original||'',store)].map(key=>group.keys.indexOf(key)).find(i=>i>=0);return at??Infinity};return list.map(x=>[spot(x),x]).sort((a,b)=>a[0]===b[0]?0:a[0]-b[0]).map(([,x])=>x)}
function groceryMergeEntries(shop=groceryShop()){
 const store=readIngredientMaster(),found=new Map(),add=(text,original='')=>{const place=groceryMergePlace(text,original,shop.merge,store),id=place.key||place.own;if(!found.has(id))found.set(id,{id,place,texts:[],keys:[],original,text});const entry=found.get(id);entry.texts.push(text);entry.keys.push({key:groceryShopKey(text,original,store),text,original})};
 for(const [,line]of groceryAdjacentOrder(getMasterGroceryItems()))add(line.line,line.contributions[0]?.original||'');for(const item of manualGroceryItems())add(item.text);
 for(const e of found.values()){if(e.place.group)e.keys=groceryGroupOrder(e.place.group,e.keys,k=>[k.text,k.original],store);const lead=e.keys.find(k=>k.key===e.place.family)||e.keys[0];e.shopKey=lead.key;e.section=grocerySectionOf([lead,...e.keys],shop);e.name=e.place.group?e.place.group.name:e.texts.length>1&&e.place.free?groceryFamilyName(store,e.place.family):groceryShopName(store,lead.key,lead.text)}
 const at=new Map(shop.order.map((key,i)=>[key,i])),spot=e=>at.get(e.shopKey)??Infinity;return shop.sections.map(id=>[id,groceryNearSimilar([...found.values()].filter(e=>e.section===id),spot,e=>groceryKind(e.place.family,e.shopKey))]).filter(([,list])=>list.length);
}
function grocerySectionOf(lines,shop){if(lines.length>1&&shop.merge?.groups.length&&groceryMergePlace(lines[0].text,lines[0].original||'',shop.merge,readIngredientMaster()).group)lines=lines.slice(0,1);/* S343: what she merged by hand stands where its first item does */for(const line of lines){const own=groceryLineMoved(line,shop);if(own)return own}for(const line of lines)if(shop.moved[line.key])return shop.moved[line.key];return groceryAisleDefault(lines[0].text,lines[0].original,shop)}
/* S364 (her yes 2026-12-27): search finds sections by name too, the same rule as Task Planner's searchSections: every typed word starts a word of the name, two letters or more.
   A section found by name shows all its items and comes first. Its items that match themselves lead ('eggs' still shows Eggs at the top of Dairy & eggs). */
function grocerySectionHit(name,query){const words=s=>String(s).toLowerCase().split(/[^\p{L}\p{N}]+/u).filter(Boolean),q=words(query),own=words(name);return q.join('').length>1&&q.every(w=>own.some(o=>o.startsWith(w)))}
/* sections: [{title, items, ...}]; hit(item) = the item itself matches. Adds named to the ones found by name. */
function grocerySearchSections(sections,query,hit){
 if(!query.trim())return sections;
 const found=sections.map(s=>{const own=s.items.filter(hit),named=grocerySectionHit(s.title,query);return {...s,named,items:named?[...own,...s.items.filter(e=>!own.includes(e))]:own}}).filter(s=>s.named||s.items.length);
 return [...found.filter(s=>s.named),...found.filter(s=>!s.named)];
}
function openGroceryMerge(refresh){
 const store=readIngredientMaster(),shop=groceryShopView(store),sections=groceryMergeEntries(shop),all=sections.flatMap(([,list])=>list),picked=new Set(),d=recipeBulkDialog('Merge items',null,true);d.overlay.classList.add('grocery-merge-dialog');const titleEl=d.panel.querySelector(':scope > strong');titleEl.setAttribute('role','status');
 const note=document.createElement('p');note.className='muted';note.textContent='Tick the items that belong together. They stay merged in later weeks too.';const search=document.createElement('input');search.type='search';search.className='manual-grocery-field';search.placeholder='Search your list';search.setAttribute('aria-label','Search your list');const list=document.createElement('div');list.className='recipe-bulk-choice-list grocery-section-items grocery-merge-items';
 const go=document.createElement('button'),no=document.createElement('button'),bar=document.createElement('div');bar.className='meal-unified-actions ingredient-master-actions';go.type=no.type='button';go.className='example-groups-add ingredient-master-save';setIconButton(go,'save','Merge the ticked items');setIconButton(no,'cancel','Cancel');no.onclick=()=>d.close();bar.append(go,no);
 const sync=()=>{titleEl.textContent=picked.size?picked.size+' selected':'Merge items';go.disabled=picked.size<2};
 const draw=()=>{const q=search.value.trim().toLowerCase();list.replaceChildren();for(const {title,items:shown}of grocerySearchSections(sections.map(([id,items])=>({title:groceryShopTitle(store,id,shop),items})),q,e=>e.name.toLowerCase().includes(q)||e.texts.some(t=>t.toLowerCase().includes(q)))){const h=document.createElement('div');h.className='ingredient-master-heading';h.textContent=title;list.append(h);
   for(const e of shown){const row=document.createElement('label'),check=document.createElement('input'),text=document.createElement('span');row.className='recipe-bulk-choice grocery-section-item';check.type='checkbox';check.className='check';check.checked=picked.has(e);check.onchange=()=>{if(check.checked)picked.add(e);else picked.delete(e);sync()};text.className='grocery-section-item-name';text.textContent=e.texts.length>1?e.name:e.texts[0];if(e.texts.length>1){const sub=document.createElement('span');sub.className='grocery-merged-amounts';sub.textContent=e.texts.join(' + ');text.append(sub)}row.append(check,text);list.append(row)}}
  if(!list.children.length){const none=document.createElement('p');none.className='muted';none.textContent=q?'No items match.':'Your shopping list is empty.';list.append(none)}list.scrollTop=0};
 search.oninput=draw;go.onclick=()=>{if(picked.size>1)name(all.filter(e=>picked.has(e)))};
 const name=picks=>{const pd=recipeBulkDialog('Name the merged item',null,true);pd.overlay.classList.add('ingredient-master-pop');const names=[...new Map(picks.map(e=>[e.name.toLowerCase(),e.name])).values()];let choice=names[0];const box=document.createElement('div');box.className='recipe-bulk-choice-list ingredient-master-pop-list';
  const radio=()=>{const r=document.createElement('input');r.type='radio';r.name='grocery-merge-name';return r};
  for(const n of names){const l=document.createElement('label'),r=radio(),s=document.createElement('span');l.className='recipe-bulk-choice';r.checked=n===choice;r.onchange=()=>{if(r.checked)choice=n};s.textContent=n;l.append(r,s);box.append(l)}
  const own=document.createElement('label'),ownRadio=radio(),typed=document.createElement('input');own.className='recipe-bulk-choice ingredient-master-own';ownRadio.setAttribute('aria-label','Type a name');typed.type='text';typed.maxLength=60;typed.className='manual-grocery-field';typed.placeholder='Type a name';typed.setAttribute('aria-label','Type a name');ownRadio.onchange=()=>{if(ownRadio.checked){choice='';typed.focus()}};typed.onfocus=()=>{ownRadio.checked=true;choice=''};own.append(ownRadio,typed);box.append(own);
  const error=document.createElement('p');error.className='ingredient-master-error';error.setAttribute('role','alert');error.hidden=true;typed.oninput=()=>{error.hidden=true};
  const save=()=>{const chosen=choice||typed.value.trim().replace(/\s+/g,' ');if(!chosen){error.textContent='Type a name, or pick one of the names.';error.hidden=false;typed.focus();return}const next=groceryMergePicks(picks,all,chosen);pd.close(false,true);groupHistorySettled.then(()=>{d.close(false,true);return groupHistorySettled}).then(()=>{if(saveGroceryShop({...groceryShop(),merge:next},'',refresh))refresh()})/* one Back step at a time */};
  typed.onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();save()}};const yes=document.createElement('button'),back=document.createElement('button'),actions=document.createElement('div');yes.type=back.type='button';yes.className='example-groups-add ingredient-master-save';setIconButton(yes,'save','Merge');setIconButton(back,'cancel','Cancel');back.onclick=()=>pd.close();yes.onclick=save;actions.className='meal-unified-actions ingredient-master-actions';actions.append(yes,back);pd.panel.append(box,error,actions)};
 draw();sync();d.panel.append(note,search,list,bar);dismissibleTip(d.panel,note,'grocery-merge-note');
}
/* the record with these entries merged. Every line of an item she once unmerged, picked again: that item simply merges by itself again. */
function groceryMergePicks(picks,all,name){
 const merge=groceryShop().merge,store=readIngredientMaster(),keys=new Set(),gone=new Set(),back=new Set(),here=new Set(),left=new Set(),texts=new Set(picks.flatMap(e=>e.texts)),whole=x=>picks.includes(x)||x.texts.every(text=>texts.has(text));
 for(const e of picks){const {group,family,free,own}=e.place;for(const text of e.texts){here.add(groceryMergeWording(text));here.add(groceryLineExact(text))}if(e.line){/* one line dragged out of a merged row */keys.add(e.line);left.add(e.line);continue}if(group){gone.add(group.id);for(const key of group.keys)keys.add(key);continue}if(free){keys.add('item:'+family);continue}
  if(family&&all.every(x=>x.place.group||x.place.family!==family||whole(x))){back.add(family);keys.add('item:'+family)}else keys.add(own)}
 const groups=merge.groups.filter(g=>!gone.has(g.id)).map(g=>({...g,keys:g.keys.filter(key=>!left.has(key))})).filter(g=>g.keys.length),apart=merge.apart.filter(f=>!back.has(f)),out=merge.out.filter(key=>!here.has(key)),only=[...keys];
 if(only.length===1&&only[0].startsWith('item:')&&groceryFamilyName(store,only[0].slice(5))===name)return {apart,out,groups};
 return {apart,out,groups:[...groups,{id:newGroceryId('merge'),name,keys:only}]};
}
/* the usual order: the app's sections with her own just before Other */
function groceryUsualSections(own,gone=[]){const ids=INGREDIENT_MASTER_CATEGORIES.map(([id])=>id);return [...ids.slice(0,-1),...own.map(s=>s.id),ids.at(-1)].filter(id=>!gone.includes(id))}
function groceryShopTitle(store,id,shop=groceryShop(store)){const own=shop.own.find(s=>s.id===id);return shop.titles?.[id]||(own?own.name:ingredientMasterCatTitle(store,id,INGREDIENT_MASTER_CATEGORIES.find(c=>c[0]===id)?.[1]||''))}
function groceryShopName(store,key,text){return store?.items?.[key]?ingredientMasterItemName(store,key):groceryShop(store).names[key]||ingredientMasterDisplayName('',ingredientMasterLabel(text)||text)}
function groceryShopSections(store){const shop=groceryShop(store);return shop.sections.map(id=>{const own=shop.own.find(s=>s.id===id);return own?[id,own.name,true]:INGREDIENT_MASTER_CATEGORIES.find(c=>c[0]===id)})}
function groceryShopKey(text,original='',store=readIngredientMaster()){for(const line of [original,text]){const raw=line?ingredientMasterKey(line):'';if(raw)return ingredientMasterKeys(line,store)[0]||raw}return 'text:'+String(text||original||'').normalize('NFKC').trim().toLowerCase().replace(/\s+/g,' ')}
function groceryMasterSection(store,key,label,shop=groceryShop(store)){return shop.moved[key]||groceryKeptSection(ingredientMasterCategory(key,label),store,shop)}
/* puts one entry of a remembered list right after what now stands before it; entries not on screen keep their places */
function groceryPlace(list,shown,moved){const next=list.filter(x=>x!==moved),others=shown.filter(x=>x!==moved);others.forEach((x,i)=>{if(next.includes(x))return;const before=others[i-1],after=others.slice(i+1).find(y=>next.includes(y));if(before!==undefined)next.splice(next.indexOf(before)+1,0,x);else if(after!==undefined)next.splice(next.indexOf(after),0,x);else next.push(x)});
 const at=shown.indexOf(moved);if(at>0)next.splice(next.indexOf(shown[at-1])+1,0,moved);else if(shown.length>1)next.splice(next.indexOf(shown[1]),0,moved);else next.push(moved);return next}
function saveGroceryShop(shop,message='',afterUndo=null,more={}){if(!readIngredientMaster())saveIngredientMaster({version:1,rules:10,items:{}});if(!message)document.querySelector('.serving-undo-toast')?.remove();/* an older note's Undo no longer fits */const ok=commitIngredientMasterChange({...readIngredientMaster(),...more,shop},message,afterUndo);groceryStoresRedraw?.();return ok}
/* Hold and drag, with the same hold, lift and edge scrolling as the Meal Groups lists. A swipe still scrolls and a tap still taps.
   pick(target) gives {row, now?} or null; start, place(y) and drop follow the finger; hold = let go without moving; cancel puts things back. */
function installGroceryDragging(root,{pick,start,place,drop,cancel,hold=()=>{},scroller=null}){
 let g=null,quiet=0;const stop=new AbortController();
 const finish=ok=>{if(!g)return;const d=g;g=null;clearTimeout(d.timer);cancelAnimationFrame(d.frame);d.events.abort();d.row.classList.remove('grocery-drag-held');if(d.id==='mouse'&&d.phase!=='wait')quiet=Date.now()+400;
  if(d.phase==='drag'){d.ghost.remove();d.row.classList.remove('master-group-dragging');if(ok)drop(d);else cancel(d)}else if(d.phase==='held'&&ok)hold(d)};
 const lift=()=>{const d=g;d.phase='drag';const box=d.row.getBoundingClientRect();d.offset=Math.max(8,Math.min(box.height-8,d.startY-box.top));d.height=box.height;const ghost=d.row.cloneNode(true);ghost.classList.remove('grocery-drag-held');ghost.classList.add('master-group-drag-ghost','grocery-drag-ghost');ghost.setAttribute('aria-hidden','true');ghost.inert=true;for(const node of [ghost,...ghost.querySelectorAll('[id]')])node.removeAttribute('id');
  ghost.style.cssText='position:fixed;left:'+(box.left-6)+'px;top:'+box.top+'px;width:'+(box.width+12)+'px;height:'+box.height+'px';d.ghost=ghost;d.row.classList.remove('grocery-drag-held');d.row.classList.add('master-group-dragging');document.body.append(ghost);start?.(d);
  let last=0;const frame=now=>{if(g!==d)return;const part=Math.min(40,last?now-last:16.7)/16.7;last=now;const area=scroller?.getBoundingClientRect()||{top:0,bottom:innerHeight},speed=d.y<area.top+65?-Math.min(14,(area.top+65-d.y)/3):d.y>area.bottom-65?Math.min(14,(d.y-area.bottom+65)/3):0;if(speed)(scroller||window).scrollBy({top:speed*part,behavior:'instant'});ghost.style.top=Math.max(4,Math.min(innerHeight-d.height-4,d.y-d.offset))+'px';place(d);d.frame=requestAnimationFrame(frame)};d.frame=requestAnimationFrame(frame)};
 const begin=(target,x,y,id)=>{if(g)finish(false);const found=pick(target);if(!found)return;const d=g={...found,x,startY:y,y,id,phase:'wait',events:new AbortController()};const signal=d.events.signal,held=()=>{if(g!==d)return;d.phase='held';if(d.nowX!==undefined){d.x=d.nowX;d.startY=d.y=d.nowY}d.row.classList.add('grocery-drag-held');if(!d.now)navigator.vibrate?.(15)};
  if(d.now)held();else{const from=scrollY;d.timer=setTimeout(()=>{if(g===d&&d.phase==='wait'){if(Math.abs(scrollY-from)>3)finish(false);else held()}},holdMs())}
  window.addEventListener('blur',()=>finish(false),{signal});window.addEventListener('resize',()=>finish(false),{signal});document.addEventListener('visibilitychange',()=>finish(false),{signal});document.addEventListener('keydown',e=>{if(e.key==='Escape'){e.preventDefault();e.stopPropagation();finish(false)}},{capture:true,signal});
  if(id==='mouse'){document.addEventListener('pointermove',e=>move(e.clientX,e.clientY,e),{capture:true,signal});document.addEventListener('pointerup',()=>finish(true),{capture:true,signal});document.addEventListener('pointercancel',()=>finish(false),{capture:true,signal})}};
 const move=(x,y,e)=>{const d=g;if(!d)return;const far=Math.hypot(x-d.x,y-d.startY)>8;if(far&&d.still&&d.phase==='held'){finish(false);return}/* S388: among search results a hold only edits */if(d.phase==='wait'){d.nowX=x;d.nowY=y;/* S344: a resting finger drifts */if(Math.hypot(x-d.x,y-d.startY)>16)finish(false);return}if(e.cancelable===false&&d.id!=='mouse'){finish(false);return}e.preventDefault();d.y=y;if(d.phase==='held'&&far)lift()};
 const touch=e=>[...e.changedTouches].find(t=>t.identifier===g?.id),signal=stop.signal;
 root.addEventListener('touchstart',e=>{if(e.touches.length!==1){finish(false);return}const t=e.changedTouches[0];begin(e.target,t.clientX,t.clientY,t.identifier)},{passive:true,signal});
 root.addEventListener('touchmove',e=>{const t=touch(e);if(t)move(t.clientX,t.clientY,e)},{passive:false,signal});
 root.addEventListener('touchend',e=>{if(!touch(e))return;if(g.phase!=='wait'&&e.cancelable)e.preventDefault();finish(true)},{passive:false,signal});root.addEventListener('touchcancel',()=>finish(false),{signal});
 root.addEventListener('pointerdown',e=>{if(e.pointerType==='touch'||e.button!==0)return;begin(e.target,e.clientX,e.clientY,'mouse')},{signal});
 root.addEventListener('click',e=>{if(Date.now()<quiet){quiet=0;e.preventDefault();e.stopImmediatePropagation()}},{capture:true,signal});
 root.addEventListener('contextmenu',e=>{if(g)e.preventDefault()},{signal});
}
/* S343 (her ask 2026-12-27 9:01 AM Boise): a row let go on another one is merged with it, the same as Merge items. The row it was dropped on gives the name, the section and the place;
   two of one food are named after it ('Onions'). from = the opened merged row a single line was dragged out of. */
function mergeGroceryRows(row,target,from,section,shown,refresh){
 const store=readIngredientMaster(),shop=groceryShopView(store),rowsOf=r=>r.shopRows||[r],mine=rowsOf(row),theirs=rowsOf(target),item=r=>r.shopItem||r.dataset.shopKey,own=r=>r.mergePlace,called=r=>r.shopRows?r.dataset.shopName:own(r).group?.name||'';
 const pick=(r,line)=>({place:{...own(rowsOf(r)[0]),...(r.shopRows?{}:{own:r.lineKey})},texts:rowsOf(r).map(x=>x.dataset.shopText),...(line?{line:r.lineKey}:{})}),families=new Set([...theirs,...mine].map(r=>own(r).family)),family=families.size===1?[...families][0]:'';
 const name=called(target)||family&&groceryFamilyName(store,family)||!from&&called(row)||groceryShopName(store,item(target),target.dataset.shopText),all=groceryMergeEntries().flatMap(([,list])=>list),merge=groceryMergePicks([pick(target),pick(row,!!from)],all,name),next={...shop,merge};
 const lines=[...theirs,...mine],first=groceryMergePlace(lines[0].dataset.shopText,lines[0].dataset.shopOriginal,merge,store),lead=!first.group&&lines.find(r=>item(r)===first.family)||lines[0],key=item(lead),change={merge},line=r=>({key:item(r),text:r.dataset.shopText,original:r.dataset.shopOriginal});
 if(grocerySectionOf([lead,...lines.filter(r=>r!==lead)].map(line),next)!==section){const moved={...shop.moved},names={...shop.names};for(const r of first.group?[lead]:lines){delete moved[item(r)];if(groceryAisleDefault(lead.dataset.shopText,lead.dataset.shopOriginal,shop)!==section){moved[item(r)]=section;names[item(r)]=groceryShopName(store,item(r),r.dataset.shopText)}}Object.assign(change,{moved,names})}
 if(target.dataset.shopKey!==key)change.order=groceryPlace(shop.order,shown.map(r=>r===target?key:r.dataset.shopKey).filter((k,i,list)=>list.indexOf(k)===i),key);
 return saveGroceryShop(groceryShopPut(change),'Merged into '+name+'.',refresh);
}
/* how long to rest on a row before it lights up: shorter than a hold, and it follows the hold time from Settings */
function mergePauseMs(){return typeof holdMs==='function'?Math.round(holdMs()*.45):250}
function installShoppingListDragging(rows,refresh){
 /* a pause on a row lights it up; the finger still moves things in between as before */
 const light=(d,row)=>{if(d.merge===row)return;d.merge?.classList.remove('grocery-merge-into');d.merge=row;d.ghost.classList.toggle('grocery-ghost-merging',!!row);if(row){row.classList.add('grocery-merge-into');d.ghost.dataset.merge='Merge with '+(row.dataset.shopName||row.dataset.shopText);navigator.vibrate?.(15)}else delete d.ghost.dataset.merge},unlight=d=>{light(d,null);d.over=null};
 const aisles=()=>[...rows.querySelectorAll(':scope>.grocery-aisle')],head=s=>s.querySelector('.grocery-fold-toggle'),items=s=>s.querySelector('.grocery-fold-items');
 const settle=()=>{rows.classList.remove('grocery-sections-moving');rows.style.minHeight=rows.style.paddingTop='';refresh()};
 const before=(list,y)=>list.find(el=>{const box=el.getBoundingClientRect();return y<box.top+box.height/2})||null;
 installGroceryDragging(rows,{
  pick:target=>{const section=target.closest('.grocery-aisle'),still=grocerySearching();if(!section||still&&target.closest('.grocery-fold-toggle')||target.closest('.grocery-shopping-link,.grocery-recipe-source,.grocery-item-edit,.grocery-unmerge'))return null;const inside=target.closest('.grocery-merged-items'),row=inside?target.closest('.master-grocery-item'):target.closest('.grocery-merged')||target.closest('.master-grocery-item');if(inside)return row?{row,section,still,from:row.closest('.grocery-merged'),next:row.nextSibling}:null;/* one line of an opened merged row: dragged out of it, it is on its own */return row?{row,section,still}:target.closest('.grocery-fold-toggle')?{row:head(section),section,whole:true}:null},
  start:d=>{rows.style.minHeight=rows.offsetHeight+'px';/* the page keeps its height, so nothing slides under the finger near the bottom */if(!d.whole)return;/* every section closes while one is moved, and the moved name stays under the finger */rows.classList.add('grocery-sections-moving');for(const s of aisles())s.foldDraw(true);d.ghost.replaceChildren(...head(d.section).cloneNode(true).childNodes);
   const gap=()=>head(d.section).getBoundingClientRect().top-(d.startY-d.offset);window.scrollBy({top:gap(),behavior:'instant'});const left=gap();if(left<0)rows.style.paddingTop=-left+'px'},
  place:d=>{const y=d.whole||d.height<=70?d.y-d.offset+d.height/2:d.y/* a tall row goes by the finger */;d.late=null;if(d.whole){const next=before(aisles().filter(s=>s!==d.section).map(head),y)?.closest('.grocery-aisle')||null,at=next||rows.querySelector(':scope>.restock-groceries');if(d.section.nextElementSibling!==at)rows.insertBefore(d.section,at);return}
   if(d.from){const box=d.from.getBoundingClientRect();if(y>=box.top&&y<box.bottom){unlight(d);d.closed=null;for(const s of aisles())s.classList.remove('grocery-drop-into');const body=d.from.querySelector('.grocery-merged-items');if(d.row.parentElement!==body)body.insertBefore(d.row,d.next);return}}
   const all=aisles();let into=all[0];for(const s of all){const box=head(s).getBoundingClientRect();if(y>=box.top+(items(s).hidden?0:box.height/2))into=s}
   /* a closed section lights up and takes the item when let go; until then nothing shifts under the finger */d.closed=into!==d.row.closest('.grocery-aisle')&&items(into).hidden?into:null;for(const s of all)s.classList.toggle('grocery-drop-into',s===d.closed);if(d.closed){unlight(d);return}
   /* S345 (her phone 2026-12-27: no green outline): the row under the finger stays where it is, so it can be aimed at. Resting on it lights it up; resting between two rows opens the gap there */
   const body=items(into),next=before([...body.children].filter(r=>r!==d.row),y),put=at=>{if(d.row.parentElement!==body||d.row.nextElementSibling!==at)body.insertBefore(d.row,at)},now=performance.now();
   if(d.merge){const box=d.merge.getBoundingClientRect();if(d.merge.isConnected&&y>box.top-8&&y<box.bottom+8)return;unlight(d)}
   const over=[...body.children].find(r=>{if(r===d.row)return false;const box=r.getBoundingClientRect();return y>=box.top&&y<box.bottom});if(!over){d.over=null;d.slot=undefined;put(next);return}
   const box=over.getBoundingClientRect(),band=Math.abs(d.y-box.top-box.height/2)<box.height/4?0/* the finger is on the middle of it, wherever the lifted row was held */:Math.min(box.height/4,10),above=y<box.top+band&&over.previousElementSibling!==d.row,below=y>box.bottom-band&&over.nextElementSibling!==d.row;
   if(above||below){d.over=null;const slot=above?over:over.nextElementSibling;d.late=[body,slot];if(d.slot!==slot){d.slot=slot;d.slotAt=now}else if(now-d.slotAt>100)put(slot);return}
   d.slot=undefined;d.late=[body,next];/* let go before it lights up, it goes before or after */if(d.over!==over||Math.abs(y-d.overY)>16){d.over=over;d.overY=y;d.since=now}else if(now-d.since>mergePauseMs())light(d,over)},
  drop:d=>{const shop=groceryShopView();
   if(d.merge){const into=d.merge.closest('.grocery-aisle');mergeGroceryRows(d.row,d.merge,d.from,into.dataset.aisle,[...items(into).children].filter(r=>r!==d.row),refresh);settle();return}
   if(d.late)d.late[0].insertBefore(d.row,d.late[1]);
   if(d.whole){const shown=aisles().map(s=>s.dataset.aisle),id=d.section.dataset.aisle,sections=groceryPlace(shop.sections,shown,id),top=d.ghost.style.top?parseFloat(d.ghost.style.top):0;if(sections.join()!==shop.sections.join())saveGroceryShop(groceryShopPut({sections}));settle();const now=rows.querySelector('[data-aisle="'+id+'"] .grocery-fold-toggle');if(now)window.scrollBy({top:now.getBoundingClientRect().top-top,behavior:'instant'});return}
   if(d.closed)items(d.closed).append(d.row);if(d.from){if(d.from.contains(d.row)){settle();return}const rest=d.from.shopRows.filter(row=>row!==d.row),lead=rest.find(row=>row.dataset.shopKey===rest[0].mergePlace.family)||rest[0];d.from.dataset.shopKey=lead.dataset.shopKey;d.row.shopItem=d.row.dataset.shopKey;d.row.dataset.shopKey=d.row.lineKey;d.row.dataset.shopName=d.row.dataset.shopText}
   const into=d.row.closest('.grocery-aisle'),to=into.dataset.aisle,from=d.section.dataset.aisle,key=d.row.dataset.shopKey,shown=[...items(into).children].filter(r=>r===d.row||r.dataset.shopKey!==key).map(r=>r.dataset.shopKey).filter((k,i,all)=>all.indexOf(k)===i),was=d.section.dataset.shownKeys;
   if(!d.from&&to===from&&shown.join('\n')===was){settle();return}
   const moved={...shop.moved},names={...shop.names},own=d.row.shopRows||[d.row],home=d.row.shopItem&&shop.moved[d.row.shopItem]||groceryAisleDefault(d.row.dataset.shopText,d.row.dataset.shopOriginal,shop);if(to!==from||d.from&&to!==home)for(const row of own){delete moved[row.dataset.shopKey];if(home!==to){moved[row.dataset.shopKey]=to;names[row.dataset.shopKey]=row.dataset.shopName}}/* S310: a merged row moves with all its items */
   const order=groceryPlace(shop.order,shown,key).filter(k=>k===key||!own.some(row=>row.dataset.shopKey===k));order.splice(order.indexOf(key)+1,0,...new Set(own.map(row=>row.dataset.shopKey).filter(k=>k!==key)));
   saveGroceryShop(groceryShopPut({order,moved,names,...(d.from?{merge:{...shop.merge,out:[...new Set([...shop.merge.out,key])]}}:{})}));settle()},
  cancel:settle,
  hold:d=>{if(d.whole)openGrocerySection(d.section.dataset.aisle,refresh,groceryStoreView());/* S340 */else d.row.groceryEdit?.()}
 });
}
/* S303 (her ask 2026-12-26 1:21 PM Boise): her own sections. store.shop.own = [{id:'own-...',name}]; what goes in one is store.shop.moved, as for dragged items, so
   deleting a section sends its items back to their usual ones. S304 (her ask 1:42 PM): the same window for the app's sections, without the item list; every section but Other can be
   deleted (the app's own come back under Add a section), and a switch keeps a section on the list while it is empty. after(id) runs once something changed, also by Undo.
   O47: at = the store whose sections these are, '' = All and the master grocery list; nothing here changes another list. */
function openGrocerySection(id=null,after=()=>{},at=''){
 const store=readIngredientMaster(),shop=groceryShopView(store,at),own=shop.own.find(s=>s.id===id),mine=!id||!!own,titleOf=s=>groceryShopTitle(store,s,shop),title=id?titleOf(id):'',place=shop.stores.at[at]&&shop.stores.list.find(s=>s.id===at),storeOf=e=>groceryStoresFor([e])[0],here=e=>!place||storeOf(e)===at;
 const d=recipeBulkDialog(id?'Edit section':'Add a section',null,true);d.overlay.classList.add('ingredient-master-pop','ingredient-master-rename-pop','grocery-section-pop');
 const field=document.createElement('input');field.type='text';field.maxLength=60;field.className='manual-grocery-field ingredient-master-name-field';field.value=title;field.setAttribute('aria-label','Section name');field.placeholder='Section name';const error=document.createElement('p');error.className='ingredient-master-error';error.setAttribute('role','alert');error.hidden=true;d.panel.append(field,error);
 const lower=text=>text.toLowerCase(),used=(name,not=id)=>lower(name)==='restock'||shop.sections.some(other=>other!==not&&lower(titleOf(other))===lower(name));
 const beforeOther=next=>{const sections=[...shop.sections];sections.splice(sections.at(-1)==='other'?sections.length-1:sections.length,0,next);return sections};
 const keepRow=document.createElement('label'),keep=document.createElement('input'),keepText=document.createElement('span');keepRow.className='settings-display-option grocery-section-keep';keep.type='checkbox';keep.className='preference-switch';keep.setAttribute('role','switch');keep.checked=!id||shop.shown.includes(id);keepText.textContent=place?'Show on my '+place.name+' list even when empty':'Show on my Shopping List even when empty';keepRow.append(keep,keepText);keepRow.hidden=!id;/* a new one is on the list from the start */d.panel.append(keepRow);decoratePreferenceSwitches(d.panel);
 const say=text=>{error.textContent=text;error.hidden=false};field.oninput=()=>{error.hidden=true};
 const was=new Set(id?Object.keys(shop.moved).filter(key=>shop.moved[key]===id):[]),picked=new Set(was);let nameOf=new Map();
 if(mine){
  const found=nameOf=new Map(),add=(key,name,cat,week,text=key,original='')=>{const e={key,name,cat,text,original};e.week=week&&here(e);if(!found.has(key))found.set(key,e);else if(e.week&&!found.get(key).week)Object.assign(found.get(key),e)};
  for(const line of getMasterGroceryItems().values()){const original=line.contributions[0]?.original||'',key=groceryShopKey(line.line,original,store);add(key,groceryShopName(store,key,line.line),groceryAisle(line.line,original,shop),true,line.line,original)}
  for(const item of manualGroceryItems()){const key=groceryShopKey(item.text,'',store);add(key,groceryShopName(store,key,item.text),groceryAisle(item.text,'',shop),true,item.text)}
  for(const [key,item]of Object.entries(store?.items||{}))add(key,ingredientMasterItemName(store,key),groceryMasterSection(store,key,item.label||key,shop),false);
  for(const key of was)add(key,groceryShopName(store,key,key.replace(/^text:/,'')),id,false);
  /* adding: the sections that are not on the list now, also the app's own that were deleted, go on it with one tap */
  const onList=new Set([...shop.shown,...[...found.values()].filter(e=>e.week).map(e=>e.cat)]),away=id?[]:[...groceryUsualSections(shop.own)].filter(s=>!onList.has(s)&&!(shop.gone.includes(s)&&used(titleOf(s))&&s.startsWith('own-')));
  if(away.length){const label=document.createElement('p'),back=document.createElement('div');label.className='grocery-section-label';label.textContent='Or put one of these on your list';back.className='grocery-section-back';
   for(const one of away){const name=titleOf(one),b=document.createElement('button');b.type='button';b.className='store-order-reset store-section-add';b.innerHTML=grocerySectionPlus;b.append(name);b.setAttribute('aria-label','Put '+name+' on my list');b.onclick=()=>{const gone=shop.gone.includes(one);if(gone&&used(name)){say(name+' is already a section.');return}collapsedGroceryMeals.delete('section:'+one);const moved={...shop.moved},from=gone&&[groceryShop(store),...Object.values(shop.stores.at)].find(l=>l.sections.includes(one));/* another list's section comes with what she put in it there */if(from)for(const [key,s]of Object.entries(from.moved))if(s===one&&!moved[key])moved[key]=one;done({gone:shop.gone.filter(s=>s!==one),sections:gone?beforeOther(one):shop.sections,shown:[...shop.shown,one],moved},'',one)};back.append(b)}
   keepRow.before(label,back);field.addEventListener('input',()=>{label.hidden=back.hidden=!!field.value.trim()})/* a name of their own: these make room */}
  const spot=new Map(shop.sections.map((s,i)=>[s,i])),all=[...found.values()].sort((a,b)=>Number(was.has(b.key))-Number(was.has(a.key))||spot.get(a.cat)-spot.get(b.cat)||a.name.localeCompare(b.name));
  const label=document.createElement('p');label.className='grocery-section-label';label.textContent='What goes in it?';const search=document.createElement('input');search.type='search';search.className='manual-grocery-field';search.maxLength=80;search.placeholder='Search or add an ingredient';search.setAttribute('aria-label','Search or add an ingredient');const list=document.createElement('div');list.className='recipe-bulk-choice-list grocery-section-items';
  /* S312 (her ask 2:41 PM): an ingredient the app does not know yet can be added here too. It is only remembered for this section: it goes on no list, and into the master
     grocery list once a recipe uses it. 'Sliced almond' or '2 cups sliced almonds' finds it again, as everywhere on the list. */
  const typed=()=>{const text=search.value.trim().replace(/\s+/g,' ');if(!text)return null;const key=groceryShopKey(text,'',store),name=/\d/.test(text)?groceryShopName(store,key,text):text.charAt(0).toUpperCase()+text.slice(1);return {key,name,known:found.has(key)||all.some(e=>e.name.toLowerCase()===text.toLowerCase())}};
  const addTyped=()=>{const one=typed();if(!one||one.known)return;const entry={key:one.key,name:one.name,cat:id,week:false,text:one.name,original:''};found.set(one.key,entry);all.unshift(entry);picked.add(one.key);search.value='';draw();search.focus()};
  const draw=()=>{const q=search.value.trim().toLowerCase(),one=typed(),shown=q?grocerySearchSections([...new Set(all.map(e=>e.cat))].map(cat=>({title:titleOf(cat),items:all.filter(e=>e.cat===cat)})),q,e=>e.name.toLowerCase().includes(q)||e.key===one?.key).flatMap(s=>s.items):all.filter(e=>e.week||was.has(e.key)||picked.has(e.key));
   list.replaceChildren(...shown.slice(0,120).map(e=>{const row=document.createElement('label'),check=document.createElement('input'),name=document.createElement('span'),from=document.createElement('span');row.className='recipe-bulk-choice grocery-section-item';check.type='checkbox';check.className='check';check.checked=picked.has(e.key);check.onchange=()=>{if(check.checked)picked.add(e.key);else picked.delete(e.key)};name.className='grocery-section-item-name';name.textContent=e.name;from.className='grocery-section-item-from';from.textContent=!here(e)&&storeOf(e)!==shop.stores.list[0].id?'at '+shop.stores.list.find(s=>s.id===storeOf(e)).name:e.cat===id?'':titleOf(e.cat);row.append(check,name,from);return row}));
   if(one&&!one.known){const b=document.createElement('button');b.type='button';b.className='store-order-reset store-section-add grocery-section-new';b.innerHTML=grocerySectionPlus;const words=document.createElement('span');words.textContent='Add \u201c'+one.name+'\u201d';b.append(words);b.onclick=addTyped;list.prepend(b)}
   else if(!shown.length){const none=document.createElement('p');none.className='muted';none.textContent='Nothing on your shopping list yet. You can drag items here later.';list.append(none)}list.scrollTop=0};
  search.onkeydown=e=>{if(e.key==='Enter'&&!e.isComposing){e.preventDefault();if(!shop.sections.some(s=>grocerySectionHit(titleOf(s),search.value)))addTyped()/* a section's name only searches */}};search.oninput=draw;draw();d.panel.append(label,search,list)}
 const done=(change,message,next=id,more={})=>{d.close(false,true);if(saveGroceryShop(groceryShopPut(change,at),message,()=>after(null),more)){document.querySelector('.serving-undo-toast')?.classList.add('staged-undo-toast');after(next)}};
 /* a new name is for this list only: the others keep the one they show */
 const rename=name=>{if(name===title)return {};if(place){const titles={...shop.titles};if(name===groceryShopTitle(store,id))delete titles[id];else titles[id]=name;return {titles}}
  const stores=Object.fromEntries(Object.entries(shop.stores.at).map(([s,l])=>[s,l.sections.includes(id)&&!l.titles[id]?{...l,titles:{...l.titles,[id]:title}}:l]));return {stores:{...shop.stores,at:stores},own:shop.own.map(s=>s.id===id?{id,name}:s)}};
 const save=()=>{const name=field.value.trim().replace(/\s+/g,' ');if(!name){say('Type a name.');field.focus();return}
  if(used(name)){say(name+' is already a section.');field.focus();return}
  const kept=id?shop.shown.includes(id):false,shownNext=next=>keep.checked?[...new Set([...shop.shown,next])]:shop.shown.filter(s=>s!==next);
  if(!mine){if(name===title&&keep.checked===kept){d.close();return}const base=INGREDIENT_MASTER_CATEGORIES.find(c=>c[0]===id)[1],catNames={...(store?.catNames||{})};if(!place){if(name===base)delete catNames[id];else catNames[id]=name}if(keep.checked&&!kept)collapsedGroceryMeals.delete('section:'+id);
   done({shown:shownNext(id),...rename(name)},'',id,{catNames});return}
  if(own&&name===title&&keep.checked===kept&&picked.size===was.size&&[...was].every(key=>picked.has(key))){d.close();return}
  const again=id?null:shop.gone.find(s=>lower(titleOf(s))===lower(name))/* typing the name of a deleted section brings that one back */,next=id||again||'own-'+(crypto.randomUUID?.()||Date.now().toString(36)+Math.random().toString(36).slice(2)),moved={...shop.moved},names={...shop.names};for(const key of was)if(!picked.has(key))delete moved[key];for(const key of picked){moved[key]=next;names[key]=nameOf.get(key)?.name}
  collapsedGroceryMeals.delete('section:'+next);
  /* what she puts in a store's section is bought at that store */const of={...shop.stores.of},week={...shop.stores.week};if(place)for(const key of picked){const e=nameOf.get(key);if(!was.has(key)&&e&&!here(e))for(const item of groceryStoreItems([e])){of[item]=[at];delete week[item];names[item]=names[item]||e.name}}
  done({sections:id?shop.sections:beforeOther(next),moved,names,shown:shownNext(next),gone:shop.gone.filter(s=>s!==next),own:id||again?shop.own:[...shop.own,{id:next,name}],...(id?rename(name):{}),stores:{...(id&&rename(name).stores||shop.stores),of,week}},'',next)};
 const bar=document.createElement('div');bar.className='meal-unified-actions ingredient-master-actions';const button=(kind,label,run,cls='')=>{const b=document.createElement('button');b.type='button';b.className=cls;setIconButton(b,kind,label);b.onclick=run;bar.append(b)};
 button('save','Save section',save,'example-groups-add ingredient-master-save');
 if(id&&id!=='other')button('delete','Delete section',()=>done({gone:[...shop.gone,id],shown:shop.shown.filter(s=>s!==id),sections:shop.sections.filter(s=>s!==id),moved:Object.fromEntries(Object.entries(shop.moved).filter(([,s])=>s!==id))},title+' deleted.'+(!own?' Its items are under Other now.':was.size?' Its items are back in their usual sections.':''),null));
 button('cancel','Cancel',()=>d.close());d.panel.append(bar);field.onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();save()}};if(!id&&!d.panel.querySelector('.grocery-section-back'))field.focus();/* the keyboard would cover the sections to pick from */
}
function grocerySectionPencil(id,title,after,at=''){const b=document.createElement('button');b.type='button';b.className='ingredient-master-cat-rename';b.title='Edit '+title;b.setAttribute('aria-label','Edit '+title);b.innerHTML='<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'+appIconSvg.rename+'</svg>';b.onclick=()=>openGrocerySection(id,after,at);return b}
const grocerySectionPlus='<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M12 5v14M5 12h14"/></svg>';
function grocerySectionAdd(after,at=''){const b=document.createElement('button');b.type='button';b.className='store-order-reset store-section-add';b.innerHTML=grocerySectionPlus+'Add a section';b.onclick=()=>openGrocerySection(null,after,at);return b}
/* Store sections (three dots; Store order before S303): every section, also the ones with nothing to buy this week */
function openStoreOrder(refresh){
 const atStore=groceryStores(),at=groceryStoreView(atStore),here=atStore.find(s=>s.id===at),heading=here?here.name+' sections':'Store sections',dialog=compactMealDialog(heading,heading,{sheet:true});dialog.box.classList.add('store-order-dialog');const note=document.createElement('p');note.className='store-order-note';note.textContent=here?'These sections are only for your '+here.name+' list. Drag them into the order you walk '+here.name+'.':atStore.length?'These sections are for your All list. Each store has its own: open its tab first.':'Drag the sections into the order you walk your store.';const list=document.createElement('div');list.className='store-order-list';list.setAttribute('role','list');const reset=document.createElement('button');reset.type='button';reset.className='store-order-reset';reset.textContent='Back to the usual order';dialog.box.append(note,list,grocerySectionAdd(changed,at),reset);
 function changed(id){draw();refresh();if(id){list.querySelector('[data-section="'+id+'"]')?.scrollIntoView({block:'nearest'});latest=id}}
 let latest=null;const closed=new MutationObserver(()=>{if(dialog.box.isConnected)return;closed.disconnect();if(latest)setTimeout(()=>document.querySelector('.grocery-aisle[data-aisle="'+latest+'"]')?.scrollIntoView({block:'center',behavior:'smooth'}),60)});closed.observe(document.body,{childList:true});/* a section just added or edited is in view once this window closes */
 const rows=()=>[...list.children].map(r=>r.dataset.section),redraw=()=>{draw();refresh()},save=(sections,focus)=>{const shop=groceryShopView();if(sections.join()!==shop.sections.join())saveGroceryShop(groceryShopPut({sections}));redraw();if(focus)list.querySelector('[data-section="'+focus+'"] button')?.focus()};
 const draw=()=>{const store=readIngredientMaster(),shop=groceryShopView(store);list.replaceChildren(...shop.sections.map(id=>{const row=document.createElement('div'),name=document.createElement('span'),title=groceryShopTitle(store,id,shop);row.className='store-order-row';row.setAttribute('role','listitem');row.dataset.section=id;name.textContent=title;row.append(organizeDragHandle('Move '+title,by=>{const all=rows(),at=all.indexOf(id),to=at+by;if(to<0||to>=all.length)return;all.splice(at,1);all.splice(to,0,id);save(all,id)}),name,grocerySectionPencil(id,title,changed,at));holdToEdit(row,()=>openGrocerySection(id,changed,at));return row}));
  reset.disabled=!shop.order.length&&shop.sections.join()===groceryUsualSections(shop.own,shop.gone).join()};
 reset.onclick=()=>{if(saveGroceryShop(groceryShopPut({sections:groceryUsualSections(groceryShop().own,groceryShopView().gone),order:[]}),'Back to the usual order.',redraw)){document.querySelector('.serving-undo-toast')?.classList.add('staged-undo-toast');/* above this window */redraw()}};
 installGroceryDragging(list,{scroller:dialog.box,pick:target=>{const row=target.closest('.store-order-row');return row&&!target.closest('.ingredient-master-cat-rename')?{row,now:!!target.closest('.organize-drag-handle')}:null},
  place:d=>{const y=d.y-d.offset+d.height/2,next=[...list.children].filter(r=>r!==d.row).find(r=>{const box=r.getBoundingClientRect();return y<box.top+box.height/2})||null;if(d.row.nextElementSibling!==next)list.insertBefore(d.row,next)},drop:()=>save(rows()),cancel:draw});
 draw();
}
/* S290 (her ask 2026-12-25): every section heading opens and closes its items, open by default. Closed ones stay closed while the app is open, like the meals
   in the by-meal view; a closed one says how many items are still to get, so nothing is forgotten in the store. */
function groceryFoldSection(id,title,className){
 const key='section:'+id,section=document.createElement('section'),heading=document.createElement('h3'),toggle=document.createElement('button'),name=document.createElement('span'),left=document.createElement('span'),chevron=document.createElement('span'),body=document.createElement('div');
 section.className='manual-groceries grocery-fold '+className;section.dataset.foldKey=key;toggle.type='button';toggle.className='grocery-fold-toggle';name.className='grocery-fold-name';name.textContent=title;left.className='grocery-fold-left';chevron.className='grocery-fold-chevron';body.className='grocery-fold-items';body.id='grocery-fold-'+id;toggle.setAttribute('aria-controls',body.id);
 const draw=(shut=false)=>{const closed=shut||groceryShut(key);body.hidden=closed;toggle.setAttribute('aria-expanded',String(!closed));chevron.innerHTML='<svg viewBox="0 0 24 24" aria-hidden="true">'+appIconSvg[closed?'down':'up']+'</svg>';left.hidden=!closed;if(closed){const count=[...body.children].filter(row=>row.dataset.bought?row.dataset.bought==='0':!row.querySelector('input[type=checkbox]')?.checked).length;left.textContent=count?count+' left':body.children.length?'All ticked':''}};
 toggle.onclick=()=>{if(grocerySearching())return;if(!collapsedGroceryMeals.delete(key))collapsedGroceryMeals.add(key);draw()};
 toggle.append(name,left,chevron);heading.append(toggle);section.append(heading,body);section.foldDraw=draw;return {section,body,draw};
}
function groceryAisleSections(){
 const sections=new Map(),added=[],store=readIngredientMaster(),shop=groceryShopView(store),kept=shop.shown,open=id=>{const fold=groceryFoldSection(id,groceryShopTitle(store,id,shop),'grocery-aisle'+(kept.includes(id)?' grocery-kept-section':''));fold.section.dataset.aisle=id;sections.set(id,fold)};
 return {add(row,text,original=''){Object.assign(row.dataset,{shopKey:groceryShopKey(text,original,store),shopText:text,shopOriginal:original,shopName:groceryShopName(store,groceryShopKey(text,original,store),text)});added.push(row)},
  inOrder:refresh=>{const line=row=>({key:row.shopItem||row.dataset.shopKey,text:row.dataset.shopText,original:row.dataset.shopOriginal}),same=new Map();
   for(const row of added){row.mergePlace=groceryMergePlace(row.dataset.shopText,row.dataset.shopOriginal,shop.merge,store);const key=row.mergePlace.key||row;if(!same.has(key))same.set(key,[]);same.get(key).push(row)}
   for(const row of added){const own=row.mergePlace.own;row.lineKey=added.filter(r=>r.mergePlace.own===own).length>1?groceryLineExact(row.dataset.shopText):own;if(row.mergePlace.apart){row.shopItem=row.dataset.shopKey;row.dataset.shopKey=row.lineKey;row.dataset.shopName=row.dataset.shopText}}/* S338 */
   for(let members of same.values()){const group=members[0].mergePlace.group;if(group)members=groceryGroupOrder(group,members,r=>[r.dataset.shopText,r.dataset.shopOriginal],store);const row=members.length>1?groceryMergedRow(members[0].mergePlace,members,store,refresh):members[0],id=grocerySectionOf((row.shopRows||[row]).map(line),shop);row.shopKind=groceryKind(members[0].mergePlace.family,row.dataset.shopKey);/* O47 */const lines=groceryRowLines(row.shopRows||[row]);if(!groceryInView(lines))continue;const tag=groceryStoreTag(lines);if(tag)(row.shopRows?row.firstElementChild:row).querySelector(':scope>.grocery-row-actions').before(tag);if(!sections.has(id))open(id);sections.get(id).body.append(row)}
   for(const id of shop.shown)if(!sections.has(id))open(id);/* S303, S304: these show while they are empty, so items can be dragged into them */const at=new Map(shop.order.map((key,i)=>[key,i])),spot=row=>at.get(row.dataset.shopKey)??at.get(row.shopItem)??Infinity;return shop.sections.map(id=>sections.get(id)).filter(Boolean).map(fold=>{const rows=groceryNearSimilar([...fold.body.children],spot,row=>row.shopKind);fold.body.append(...rows);fold.section.dataset.shownKeys=[...new Set(rows.map(row=>row.dataset.shopKey))].join('\n');fold.draw();return fold.section})}};
}
function appendManualGroceries(rows,refresh,aisles=null){
 const items=shownManualGroceries(),own=items.filter(item=>!item.event),grouped=localStorage.getItem('mealRotationGroceryViewV1')==='meal';
 if(!grouped&&aisles){for(const item of [...own,...items.filter(item=>item.event)])aisles.add(manualGroceryRow(item,refresh,!item.event&&!(item.recipeId&&item.recipeName)),item.text)/* no pencil beside recipe rows that have none: tap the name to edit */;rows.append(...aisles.inOrder(refresh));return}
 if(!own.length)return;
 const fold=groceryFoldSection('additional','Additional items','grocery-additional');
 for(const item of own)fold.body.append(manualGroceryRow(item,refresh));fold.draw();rows.append(fold.section);
}
/* S246 (her ask 2026-12-22 2:36 PM): food added for a trip or visit carries item.event {kind,id,name}. Grouped by meal it is a folding
   section under its own header, like a meal; otherwise its rows merge into the list and the name shows what it is for. */
function shownManualGroceries(){const byStore=localStorage.getItem('mealRotationGroceryViewV1')==='meal'&&groceryStoreView();/* O47: as one list, a merged row decides as a whole */return manualGroceryItems().filter(item=>(!groceryHideChecked()||!item.checked)&&(!byStore||groceryInView([item])))}
function groceryEventKey(event){return 'event|'+event.kind+'|'+event.id}
function groceryEventTitle(event){return (event.kind==='trip'?'Food for ':'Snacks for ')+event.name}
function openGroceryEvent(event){openEventGroceries(event.kind,!event.id?{}:event.kind==='trip'?{tripId:event.id}:{visitId:event.id})}
function eventGrocerySections(refresh){
 const sections=new Map();
 for(const item of shownManualGroceries()){if(!item.event)continue;const key=groceryEventKey(item.event);
  if(!sections.has(key)){const section=document.createElement('section');section.className='grocery-meal-section grocery-extra-section grocery-event-section';section.dataset.eventKey=key;const header=document.createElement('div');header.className='grocery-meal-heading';const title=document.createElement('button'),toggle=document.createElement('button'),body=document.createElement('div'),name=groceryEventTitle(item.event);title.type=toggle.type='button';title.className='grocery-meal-title';title.textContent=name;title.onclick=()=>openGroceryEvent(item.event);toggle.className='iconbtn';
   const draw=section.foldDraw=()=>{const closed=groceryShut(key);body.hidden=closed;setIconButton(toggle,closed?'down':'up','Items: '+name);toggle.setAttribute('aria-expanded',String(!closed))};toggle.onclick=()=>{if(!collapsedGroceryMeals.delete(key))collapsedGroceryMeals.add(key);draw()};draw();header.append(title,toggle);section.append(header,body);sections.set(key,section)}
  sections.get(key).lastElementChild.append(manualGroceryRow(item,refresh,true))}
 return sections;
}
function manualGroceryRow(item,refresh,inSection=false){
  const row=document.createElement('label');row.className='master-grocery-item manual-grocery-item';row.dataset.manualId=item.id;row.groceryManual=item;row.groceryEdit=()=>openManualGroceryEditor(item,refresh);
  const check=document.createElement('input');check.type='checkbox';check.checked=item.checked;check.setAttribute('aria-label',item.text);check.onchange=()=>{try{saveManualGroceryItems(manualGroceryItems().map(record=>record.id===item.id?{...record,checked:check.checked}:record));tickRestockTwin(item.text,check.checked);/* S254 */refresh()}catch(e){check.checked=item.checked;showAppMessage(e.message)}};
  row.addEventListener('pointerdown',()=>{held=false},true);row.addEventListener('keydown',()=>{held=false},true);
  const text=document.createElement('span');text.className='grocery-item-details manual-grocery-text';const words=document.createElement('span');words.textContent=item.text;text.append(words);let timer=null,start=null,held=false;
  text.addEventListener('pointerdown',event=>{if(event.button!==0)return;held=false;start={x:event.clientX,y:event.clientY};clearTimeout(timer);timer=setTimeout(()=>{if(row.closest('.grocery-aisle'))return;/* O40: there a hold lifts the row; let go without moving to edit */held=true;row.classList.add('hold-edit-held');navigator.vibrate?.(15)},holdMs())});
  const letGo=()=>{clearTimeout(timer);start=null;row.classList.remove('hold-edit-held')};text.addEventListener('pointerup',()=>{const open=held&&start;letGo();if(open)setTimeout(()=>openManualGroceryEditor(item,refresh),0)});/* S346: opens on letting go */
  text.addEventListener('pointermove',event=>{if(start&&Math.hypot(event.clientX-start.x,event.clientY-start.y)>16)letGo()});for(const event of ['pointercancel','pointerleave'])text.addEventListener(event,letGo);
  text.addEventListener('contextmenu',event=>event.preventDefault());row.addEventListener('click',event=>{if(held){event.preventDefault();event.stopImmediatePropagation();held=false}},true);
  const shop=typeof shoppingLinkNode==='function'?shoppingLinkNode(item.text,refresh,groceryLinkStore([item])):null;
  const pencil=document.createElement('button');pencil.type='button';pencil.className='iconbtn grocery-item-edit manual-grocery-edit';setIconButton(pencil,'rename','Edit '+item.text);pencil.onclick=event=>{event.preventDefault();event.stopPropagation();openManualGroceryEditor(item,refresh)};
  let chevron=null;
  if(inSection){/* like a meal's own rows: no pencil, tapping the name edits; in an opened merged row it has one, like the lines from recipes */pencil.hidden=true;pencil.classList.add('grocery-source-edit');row.groceryShowSource=()=>{pencil.hidden=false};words.addEventListener('click',event=>{event.preventDefault();event.stopPropagation();if(held){held=false;return}openManualGroceryEditor(item,refresh)})}
  else if(item.event||item.recipeId&&item.recipeName){
   const source=document.createElement('span');source.className='grocery-recipe-source';const detail=document.createElement('span');detail.className='grocery-contribution';const link=document.createElement('button');link.type='button';link.className='grocery-recipe-link';link.textContent=item.event?groceryEventTitle(item.event):item.recipeName;
   link.onclick=event=>{event.preventDefault();event.stopPropagation();if(item.event){openGroceryEvent(item.event);return}const meal=meals.find(m=>String(m.id)===String(item.recipeId));if(!meal){showAppMessage('This recipe is no longer saved.');return}openRecipeViewer(meal)};
   detail.append(link);source.append(detail);source.hidden=!manualRecipeOpen.has(item.id);text.append(source);
   /* v681 (her design): no chevron; tapping the item name opens the recipe link and the edit pencil */
   words.setAttribute('aria-expanded',String(!source.hidden));pencil.classList.add('grocery-source-edit');pencil.hidden=source.hidden;chevron=true;row.groceryShowSource=()=>{source.hidden=pencil.hidden=false};
   words.addEventListener('click',event=>{event.preventDefault();event.stopPropagation();if(row.closest('.grocery-merged-items'))return;source.hidden=!source.hidden;if(source.hidden)manualRecipeOpen.delete(item.id);else manualRecipeOpen.add(item.id);words.setAttribute('aria-expanded',String(!source.hidden));pencil.hidden=source.hidden});
  }
  {const actions=document.createElement('span');actions.className='grocery-row-actions';actions.append(...[shop,pencil].filter(Boolean));row.append(check,text,actions);const tag=localStorage.getItem('mealRotationGroceryViewV1')==='meal'?groceryStoreTag([item]):null;if(tag)actions.before(tag)}return row;
}
/* S254 (Task Planner D9; her go 2026-12-23): a supply marked Running low in Task Planner shows here under its own Restock heading, after
   Additional items. Task Planner writes 'sharedHandoffV1:restock' {app:'task-planner',version:1,writtenAt,items:[{id,name,since,bought,at}]}:
   bought = ticked there (it stays listed, ticked, until the new week there), at = the last tap there. The latest tap in either app wins.
   S257 (her pick 2026-12-23 12:18 PM): a tick here also ticks it on Restock there, and unticking puts it back. Meal Rotation writes
   'sharedHandoffV1:restockTicks' {app:'meal-rotation',version:1,ticks:[{id,since,done,at}]}: the last state of each, not a log.
   Kept here: {id:{since,name,at,off:true = unticked again (back:true once Restock lists it again: from
   then on Restock decides whether it shows),done:true = put away}}. A tick belongs to one time of running low (since), so a
   supply marked low again comes back unticked. A ticked row stays ticked here until Start next week puts it away, though Task Planner has
   cleared it. An item also under Additional items shows once, there, and ticking it there ticks it here; one already ticked there before
   the supply ran low does not hide it. */
const RESTOCK_HANDOFF_KEY='sharedHandoffV1:restock',RESTOCK_TICKS_KEY='mealRotationRestockTicksV1',RESTOCK_TICKS_OUT_KEY='sharedHandoffV1:restockTicks';let restockShownRaw=null;
function readRestockHandoff(){try{const h=JSON.parse(localStorage.getItem(RESTOCK_HANDOFF_KEY)||'null');return h&&h.app==='task-planner'&&h.version===1&&Array.isArray(h.items)?h.items.filter(i=>i&&typeof i.id==='string'&&i.id&&typeof i.name==='string'&&i.name.trim()).map(i=>({id:i.id,name:i.name.trim(),since:Number(i.since)||0,bought:i.bought===true,at:Number(i.at)||0})):[]}catch(e){return []}}
function restockTicks(){try{const v=JSON.parse(localStorage.getItem(RESTOCK_TICKS_KEY)||'{}');return v&&typeof v==='object'&&!Array.isArray(v)?v:{}}catch(e){return {}}}
/* Every way ticks change goes through here (also Undo and Redo): one that is no longer ticked is kept as off, so Task Planner hears of it. */
function saveRestockTicks(next){
 const old=restockTicks(),handoff=new Map(readRestockHandoff().map(i=>[i.id,i.since])),now=new Date().toISOString(),cutoff=new Date(Date.now()-60*864e5).toISOString(),ticks={...next};
 for(const [id,t]of Object.entries(old))if(!ticks[id]&&t&&!t.off)ticks[id]={since:t.since,name:t.name,off:true,at:now};
 for(const [id,t]of Object.entries(ticks)){if(!t||typeof t!=='object'){delete ticks[id];continue}const o=old[id];if(!t.at||o&&(o.since!==t.since||!!o.off!==!!t.off)){ticks[id]={...t,at:now};delete ticks[id].back}if(t.off&&handoff.get(id)===t.since)ticks[id]={...ticks[id],back:true};if(!handoff.has(id)&&ticks[id].at<cutoff)delete ticks[id]}
 localStorage.setItem(RESTOCK_TICKS_KEY,JSON.stringify(ticks));shareRestockTicks();
}
function shareRestockTicks(){try{const ticks=Object.entries(restockTicks()).filter(([,t])=>t&&t.at).map(([id,t])=>({id,since:t.since,done:!t.off,at:t.at})),raw=localStorage.getItem(RESTOCK_TICKS_OUT_KEY),old=raw?JSON.parse(raw):null;if(JSON.stringify(old?.ticks||[])!==JSON.stringify(ticks))localStorage.setItem(RESTOCK_TICKS_OUT_KEY,JSON.stringify({app:'meal-rotation',version:1,writtenAt:new Date().toISOString(),ticks}))}catch(e){}}
setTimeout(()=>{try{const ticks=restockTicks();if(Object.values(ticks).some(t=>t&&!t.at))saveRestockTicks(ticks);else shareRestockTicks()}catch(e){}},1200);/* ticks made before v932 are sent too */
const restockNameKey=text=>groceryExtraCore(text)||String(text).trim().toLowerCase();
function restockGroceries(withTwins=false){
 const ticks=restockTicks(),own=new Map();try{for(const i of manualGroceryItems())own.set(restockNameKey(i.text),!!own.get(restockNameKey(i.text))||!i.checked)}catch(e){}/* name -> still to buy */
 const listed=readRestockHandoff(),ids=new Set(listed.map(i=>i.id)),left=Object.entries(ticks).filter(([id,t])=>!ids.has(id)&&t?.name&&!(t.off&&t.back)).map(([id,t])=>({id,name:t.name,since:t.since}));/* ticked here, no longer listed there (its week is over, or Reset all) */
 return [...listed,...left].sort((a,b)=>a.since-b.since).map(i=>{const t=ticks[i.id],mine=t&&t.since===i.since&&!(i.at>Date.parse(t.at));return {...i,checked:mine?!t.off:!!i.bought,done:!!mine&&t.done===true}}).filter(i=>{const key=restockNameKey(i.name);return !i.done&&(withTwins||!own.has(key)||!own.get(key)&&!i.checked)});
}
function tickRestockTwin(text,checked){const key=restockNameKey(text),twins=restockGroceries(true).filter(i=>restockNameKey(i.name)===key);if(twins.length)setRestockTicks(twins,checked)}
function setRestockTicks(items,checked){const ticks=restockTicks(),was=new Map(restockGroceries(true).map(i=>[i.id,i.checked]));items=items.filter(i=>was.get(i.id)!==checked);if(!items.length)return;const at=new Date().toISOString();for(const i of items)if(checked)ticks[i.id]={since:i.since,name:i.name,at};else if(ticks[i.id]||i.bought)ticks[i.id]={since:i.since,name:i.name,off:true,at};saveRestockTicks(ticks)}
// Start next week: what was bought is put away, and so is one unticked here that Restock no longer lists (it comes back once Task Planner has it).
function putAwayRestockTicks(){const ticks=restockTicks(),listed=new Set(readRestockHandoff().map(i=>i.id)),away=restockGroceries(true).filter(i=>i.checked||!listed.has(i.id));if(!away.length)return;for(const i of away){const t=ticks[i.id],mine=t&&t.since===i.since&&!!t.off!==i.checked;ticks[i.id]={...(mine?t:{at:new Date().toISOString()}),since:i.since,name:i.name,...(i.checked?{}:{off:true}),done:true}};saveRestockTicks(ticks)}
function appendRestockGroceries(rows,refresh){
 try{restockShownRaw=localStorage.getItem(RESTOCK_HANDOFF_KEY);/* low again since a tick: that old tick's row must not come back later */const ticks=restockTicks(),listed=readRestockHandoff().filter(i=>ticks[i.id]),stale=listed.filter(i=>ticks[i.id].since!==i.since&&!ticks[i.id].done);for(const i of stale)ticks[i.id].done=true;if(stale.length||listed.some(i=>ticks[i.id].since===i.since&&ticks[i.id].off&&!ticks[i.id].back))saveRestockTicks(ticks)}catch(e){}
 const items=restockGroceries().filter(i=>(!i.checked||!groceryHideChecked())&&groceryInView([{text:i.name}]));if(!items.length)return;
 const fold=groceryFoldSection('restock','Restock','restock-groceries');
 for(const item of items){
  const row=document.createElement('label');row.className='master-grocery-item manual-grocery-item';row.dataset.restockId=item.id;row.groceryRestock=item;
  const check=document.createElement('input');check.type='checkbox';check.checked=item.checked;check.setAttribute('aria-label',item.name);check.onchange=()=>{try{setRestockTicks([item],check.checked);refresh()}catch(e){check.checked=item.checked;showAppMessage(e.message)}};
  const text=document.createElement('span');text.className='grocery-item-details manual-grocery-text';const words=document.createElement('span');words.textContent=item.name;text.append(words);
  const actions=document.createElement('span');actions.className='grocery-row-actions';const shop=typeof shoppingLinkNode==='function'?shoppingLinkNode(item.name,refresh,groceryLinkStore([{text:item.name}])):null;if(shop)actions.append(shop);
  const tag=groceryStoreTag([{text:item.name}]);row.append(check,text,...(tag?[tag]:[]),actions);holdToEdit(row,()=>aiToast('This one comes from Smorgas Chored. Edit it there.',{plain:true}));/* S344 */fold.body.append(row);
 }
 fold.draw();rows.append(fold.section);
}
// Coming back from Task Planner (or having both open): an open Shopping List shows what changed there.
function refreshRestockGroceries(){try{if(document.hidden||!groceryTabActive||!showTop||localStorage.getItem(RESTOCK_HANDOFF_KEY)===restockShownRaw||document.querySelector('[role="dialog"],.modal-overlay'))return;renderList({readOnly:true})}catch(e){}}
window.addEventListener('storage',e=>{if(e.key===null||String(e.key).endsWith(RESTOCK_HANDOFF_KEY))refreshRestockGroceries()});
document.addEventListener('visibilitychange',refreshRestockGroceries);window.addEventListener('focus',refreshRestockGroceries);
// Regular items: reusable grocery templates (name, optional amount, Repeat weekly). Templates never change
// recipes. "This week" adds an unchecked Additional item linked by regularId; Repeat weekly adds a fresh unchecked
// entry on each successful Start next week (no calendar-only resets). Buying/removing an entry keeps the template.
const REGULAR_GROCERIES_KEY='mealRotationRegularGroceriesV1';
function regularGroceryItems(){try{const v=JSON.parse(localStorage.getItem(REGULAR_GROCERIES_KEY)||'[]');return Array.isArray(v)?v.filter(x=>x&&typeof x.id==='string'&&x.id&&typeof x.name==='string'&&x.name.trim()).map(x=>({id:x.id,name:x.name.trim(),amount:typeof x.amount==='string'?x.amount.trim():'',repeat:x.repeat===true})):[]}catch(e){return []}}
function regularGroceryText(item){return (item.amount?item.amount+' ':'')+item.name}
/* O25 (her idea 2026-12-18, her go 2026-12-18 17:39): per-group grocery extras. A meal group can list items (charcoal for Grill) that join the
   shopping list while a meal from that group is on the weekly menu: once per week, however many of the group's meals are on it, and
   not at all when the list already has that item (a recipe line or an Additional item). Keyed by group identity so a rename keeps them. */
const GROUP_GROCERY_EXTRAS_KEY='mealRotationGroupGroceryExtrasV1';
function groupGroceryExtrasAll(){try{const v=JSON.parse(localStorage.getItem(GROUP_GROCERY_EXTRAS_KEY)||'{}');return v&&typeof v==='object'&&!Array.isArray(v)?v:{}}catch(e){return {}}}
function cleanGroupGroceryExtras(list){const seen=new Set();return (Array.isArray(list)?list:[]).map(x=>{const text=String(typeof x==='string'?x:x?.text??'').trim().replace(/\s+/g,' ');return text?{text,...(x&&typeof x==='object'&&x.off===true?{off:true}:{})}:null}).filter(x=>{if(!x)return false;const k=ingredientKey(x.text);if(seen.has(k))return false;seen.add(k);return true})}/* items are {text, off}: a switched-off item stays listed but is not added */
function groupGroceryExtras(category){const id=groupIdentity(category);return id?cleanGroupGroceryExtras(groupGroceryExtrasAll()[id]):[]}
function setGroupGroceryExtras(category,list){const all=groupGroceryExtrasAll(),id=groupIdentity(category,true),clean=cleanGroupGroceryExtras(list);if(clean.length)all[id]=clean;else delete all[id];if(Object.keys(all).length)localStorage.setItem(GROUP_GROCERY_EXTRAS_KEY,JSON.stringify(all));else localStorage.removeItem(GROUP_GROCERY_EXTRAS_KEY)}
function groceryExtraCats(meal){return [...new Set(sharedRecipeMembers(meal).map(m=>m.cat).filter(cat=>typeof cat==='string'&&cat))]}/* a shared recipe counts for each of its groups */
function groceryExtraCore(text){const q=groceryQuantityParts(text);return groceryMergeName(q?q.name:text)}
function groupGroceryExtraSources(triggers,others){
 const all=groupGroceryExtrasAll();if(!triggers.length||!Object.keys(all).length)return [];
 let manual=[];try{manual=manualGroceryItems()}catch(_){}
 const cores=[...others.map(s=>s.line),...manual.map(i=>i.text),...restockGroceries().map(i=>i.name)].map(groceryExtraCore).filter(Boolean).map(c=>new Set(c.split(' ')));
 const onList=(core,added=[])=>{const words=core.split(' ');return [...cores,...added].some(have=>words.every(w=>have.has(w)))};
 const out=[],seen=new Set(),weekCores=new Map();
 for(const {plan,cats:groups,scheduledDate,preview}of triggers)for(const cat of groups){
  const id=cats.includes(cat)?groupIdentity(cat):null,items=id?cleanGroupGroceryExtras(all[id]).filter(x=>x.off!==true).map(x=>x.text):[];if(!items.length)continue;
  const start=mealPlanWeekStart(actualPlanFor(plan)),when=parseCookingLocalDate(scheduledDate);if(!when)continue;
  const week=Math.floor(Math.round((when-start)/864e5)/7),weekStart=cookingLocalDate(new Date(start.getFullYear(),start.getMonth(),start.getDate()+7*week)),weekEnd=cookingLocalDate(new Date(start.getFullYear(),start.getMonth(),start.getDate()+7*week+6));
  const occurrence=JSON.stringify(['group-extra',id,weekStart,weekEnd]);
  for(const text of items){
   const key=ingredientKey(text),once=weekStart+'|'+key;if(seen.has(once))continue;seen.add(once);
   const core=groceryExtraCore(text);if(!weekCores.has(weekStart))weekCores.set(weekStart,[]);const added=weekCores.get(weekStart);if(core&&onList(core,added))continue;if(core)added.push(new Set(core.split(' ')));/* another group's extra counts only in its own week */
   const quantity=groceryQuantityParts(text);
   out.push({id:JSON.stringify([occurrence,key,0]),occurrence,scheduledDate:weekEnd,preview:!!preview,groupExtra:true,groupExtraId:id,legacyOwner:false,legacyIds:[],parentId:null,planId:plan.id,day:'',cat,mealId:'group-extra:'+id,mealName:cat+' extras',original:text,multiplier:1,line:text,quantity,baseKey:quantity?.key||'unmeasured:'+key,checkKeys:[key]});
  }
 }
 return out;
}
function newGroceryId(prefix){return crypto.randomUUID?.()||prefix+'-'+Date.now()+'-'+Math.random().toString(36).slice(2)}
// v617 (her design 2026-12-07): "Add to groceries" for ANY recipe (a drink, a mix, anything not on the plan). A short checklist of the
// recipe's ingredients at the viewer's current scale; pantry staples start unticked, everything else ticked; she changes it by hand.
// The ticked lines join the shopping list as Additional items (unticked), so nothing here touches the weekly plan.
/* v824 (S182, her design 2026-12-17 22:19): a mix keeps its own grocery switches (and renamed or added lines), saved by the check and never reset by the master grocery list or the rotation */
/* O31 (her request 2026-12-19): Import a list (Groceries, More options). The app's photo reader cannot read her handwritten fridge list,
   so the AI she uses for Ask AI reads the photo; its answer, or any copied list, is pasted here. Each line is kept exactly as written and
   checked on the Edit groceries list before it is added; a line already on this week's list (and not ticked yet) starts switched off. */
const GROCERY_IMPORT_REQUEST='Read the grocery list in the photo I am attaching. Write each item on its own line, exactly as it is written: keep my shorthand and spelling, and do not correct, expand or explain anything. Leave out any item that is crossed out. Reply with only the items: no numbers, bullets, headings or other text.';
function groceryImportLines(text){let lines=String(text??'').replace(/\r/g,'').split('\n').map(l=>l.trim()).filter(Boolean);
 if(lines.length===1&&lines[0].includes(','))lines=lines[0].split(',');/* one pasted line 'milk, eggs, bread' */
 const seen=new Set(),out=[];for(let line of lines){line=line.replace(/^(?:[-*•·▪◦‣–—]+|\d{1,2}[.)])\s*/,'').replace(/\*\*/g,'').trim();if(!line||/:$/.test(line))continue;/* 'Here is the list:' */const key=line.toLowerCase();if(seen.has(key))continue;seen.add(key);out.push(line)}
 return out}
function groceryImportOnList(){const cores=new Set();try{for(const [key,item]of getMasterGroceryItems())if(!groceryItemChecked(key,item))cores.add(groceryExtraCore(item.line))}catch(_){}try{for(const item of manualGroceryItems())if(!item.checked)cores.add(groceryExtraCore(item.text))}catch(_){}for(const item of restockGroceries())if(!item.checked)cores.add(groceryExtraCore(item.name));cores.delete('');return cores}
/* v867 (her design 2026-12-19 1:05 PM): the photo icon goes straight to her AI with the request; when she comes back to the app, Import a list
   opens with only the paste box. The wait is saved (mealRotationGroceryImportPendingV1) so it also survives the app being closed, for 3 hours. */
const GROCERY_IMPORT_PENDING_KEY='mealRotationGroceryImportPendingV1';
function groceryImportPending(){try{const v=JSON.parse(localStorage.getItem(GROCERY_IMPORT_PENDING_KEY)||'null');return v&&Number.isFinite(v.at)&&Date.now()-v.at>=0&&Date.now()-v.at<3*36e5?v:null}catch(_){return null}}
/* S456: the wait (and what is pasted so far) stays saved while the paste box is open, until she closes it or adds the list: the phone can close the app behind her AI, also after the box has shown */
function setGroceryImportPending(on,text=''){try{if(on)localStorage.setItem(GROCERY_IMPORT_PENDING_KEY,JSON.stringify({at:Date.now(),...(text?{text}:{})}));else localStorage.removeItem(GROCERY_IMPORT_PENDING_KEY)}catch(_){}}
async function askAiForGroceryList(){setGroceryImportPending(true);const mine=groceryImportPending()?.at;let note='';try{note=await sendAiRequest(GROCERY_IMPORT_REQUEST)}catch(_){note='Could not open '+(typeof aiTargetName==='function'?aiTargetName():'your AI')+'.'}if(note&&typeof aiToast==='function')aiToast(note);
 setTimeout(()=>{if(!document.hidden&&groceryImportPending()?.at===mine)resumeGroceryImport()},4000)/* the AI did not open (blocked): show the paste box here; only for this same request */}
function resumeGroceryImport(){if(document.hidden||!groceryImportPending()||document.querySelector('.grocery-import-dialog'))return;if(typeof mealPersistence!=='undefined'&&(mealPersistence.recovery||mealPersistence.paused))return;
 const text=String(groceryImportPending().text||'');if(typeof groceryTabActive!=='undefined'&&!groceryTabActive){showTop=true;groceryTabActive=true;allMealsActive=false;aiTabActive=false;editId=null;render()}openGroceryListImport(()=>renderList({readOnly:true}),text)}
document.addEventListener('visibilitychange',()=>{if(!document.hidden)setTimeout(resumeGroceryImport,250)});window.addEventListener('pageshow',()=>setTimeout(resumeGroceryImport,1200));
function openGroceryListImport(refresh=()=>renderList(),text=''){
 const d=recipeBulkDialog('Import a list',null,true);d.overlay.classList.add('grocery-import-dialog');
 const status=document.createElement('p');status.className='grocery-import-status';status.setAttribute('role','status');
 const field=document.createElement('textarea');field.className='grocery-import-text';field.rows=7;field.setAttribute('aria-label','Grocery list');field.placeholder='Paste or type the list here, one item per line';field.value=text;setGroceryImportPending(true,text);field.addEventListener('input',()=>setGroceryImportPending(true,field.value));d.layer.guard=()=>{setGroceryImportPending(false)};/* Cancel, Back or a tap outside ends the wait */
 const actions=document.createElement('div');actions.className='meal-unified-actions';
 const review=document.createElement('button');review.type='button';setIconButton(review,'save','Review list');
 const cancel=document.createElement('button');cancel.type='button';setIconButton(cancel,'cancel','Cancel');cancel.onclick=()=>d.close();
 review.onclick=()=>{const lines=groceryImportLines(field.value);if(!lines.length){status.textContent='Paste a list first.';field.focus({preventScroll:true});return}
  const onList=groceryImportOnList(),notes=new Map(),preset=new Set();for(const line of lines){if(onList.has(groceryExtraCore(line)))notes.set(line,'Already on your list');else preset.add(ingredientKey(line))}
  openAddRecipeToGroceries({id:'grocery-import',name:''},1,{title:'Edit groceries',lines,preset,notes,onConfirm:chosen=>{
   const added=chosen.map(r=>({id:newGroceryId('manual'),text:r.text,checked:false}));
   try{saveManualGroceryItems([...manualGroceryItems(),...added])}catch(e){showAppMessage('Could not add to your shopping list. '+e.message);return}
   /* the Edit groceries window has just stepped history back: close this one once that step lands, or Back goes one page too far */
   setGroceryImportPending(false);const closeImport=()=>d.close(false,true);if(typeof groupHistoryClosing!=='undefined'&&groupHistoryClosing&&groupHistorySettled)groupHistorySettled.then(closeImport);else closeImport();refresh();const ids=new Set(added.map(x=>x.id));
   if(typeof aiToast==='function')aiToast(added.length+(added.length===1?' item was':' items were')+" added to this week's shopping list.",{action:{label:'Undo',run:()=>{try{saveManualGroceryItems(manualGroceryItems().filter(x=>!ids.has(x.id)))}catch(e){}refresh()}}})}})};
 actions.append(review,cancel);d.panel.append(field,status,actions);fitOneTimeMealViewport(d.overlay,d.panel);
}
const MIX_GROCERY_KEY='mealRotationMixGroceryChoicesV1';
function mixGroceryChoices(meal){try{const r=JSON.parse(localStorage.getItem(MIX_GROCERY_KEY)||'{}')[sharedRecipeIdentity(meal)];return r&&typeof r==='object'&&Array.isArray(r.on)?r:null}catch(e){return null}}
function saveMixGroceryChoices(meal,record){let all={};try{all=JSON.parse(localStorage.getItem(MIX_GROCERY_KEY)||'{}')||{}}catch(e){}all[sharedRecipeIdentity(meal)]=record;localStorage.setItem(MIX_GROCERY_KEY,JSON.stringify(all))}
function openAddRecipeToGroceries(meal,multiplier=1,options={}){
 const factor=Number(multiplier)>0?Number(multiplier):1,multiplierFor=factor;
 if(meal?.spiceMix&&typeof spiceMixSpellOut==='function')spiceMixSpellOut(meal);
 /* v623: skip headings the same way Edit groceries does */
 const hidden=hiddenShoppingLines();const lines=Array.isArray(options.lines)?options.lines.map(line=>String(line||'').trim()).filter(Boolean)/* O31: an imported list keeps every line exactly as written */:(Array.isArray(meal?.ingredients)?meal.ingredients:[]).map(line=>String(line||'').trim()).filter(line=>line&&!syncIngredientHeading(line)&&!(typeof groceryNonIngredientLine==='function'&&groceryNonIngredientLine(line))&&!hidden[pendingShoppingNameKey(meal,line)]);
 if(!lines.length){showAppMessage('This recipe has no ingredients to add.');return}
 const d=recipeBulkDialog(options.title||'Edit groceries',null,true);d.overlay.classList.add('add-to-groceries-dialog');/* v824 (S182): the same name as the other grocery windows, no explanation line */
 const saved=options.preset||options.onConfirm?null:mixGroceryChoices(meal);
 const rows=lines.map((line,i)=>{const source=options.sources?.[i],factor=source?.factor||multiplierFor;return {line,text:scaleSecondAmount(line,scaleRecipeIngredient(line,factor),factor),...(source?{source}:{}),staple:(!options.lines||!!source)&&typeof groceryStapleLine==='function'&&groceryStapleLine(line),note:source?(source.onDay?'Add on the day':''):options.notes?.get(line)||''}});/* O62: options.sources says which recipe each line is from */
 if(saved){const names=saved.names&&typeof saved.names==='object'?saved.names:{};for(const r of rows){r.checked=saved.on.includes(r.line);if(typeof names[r.line]==='string'&&names[r.line].trim()){r.text=names[r.line];r.edited=true;r.savedName=true}}for(const x of Array.isArray(saved.extras)?saved.extras:[])if(x&&String(x.text||'').trim()&&!rows.some(r=>r.text.toLowerCase()===String(x.text).trim().toLowerCase()))rows.push({line:String(x.text).trim(),text:String(x.text).trim(),staple:false,checked:x.on!==false,extra:true})}
 else for(const r of rows)r.checked=r.source?.onDay||r.source?.meal.spiceMix?false:options.preset?options.preset.has(ingredientKey(r.line)):!meal?.spiceMix&&typeof ingredientMasterActive==='function'&&ingredientMasterActive()?ingredientMasterLineOn(r.line):!r.staple;/* v668: master grocery list; a mix keeps its spices off */
 const list=document.createElement('div');list.className='recipe-bulk-choice-list add-to-groceries-list';
 const ok=document.createElement('button'),no=document.createElement('button');ok.type=no.type='button';ok.className='example-groups-add add-to-groceries-save';setIconButton(no,'cancel','Cancel');no.onclick=()=>d.close();setIconButton(ok,'save',options.onConfirm?'Add to shopping list':'Save');
 const addNow=document.createElement('button');addNow.type='button';addNow.className='example-groups-add add-to-groceries-add';setIconButton(addNow,'grocery-add','Add to shopping list now');
 let typed=()=>'';const sync=()=>{const n=rows.filter(r=>r.checked).length,none=!n&&!typed()&&!options.emptyOk;if(options.onConfirm){ok.disabled=none;return}addNow.disabled=none;addNow.style.opacity=none?'.4':''};
 let boxes=[];
 const renderRows=()=>{list.replaceChildren();boxes=[];let from=null;for(const r of rows){if(r.source&&r.source.meal!==from){from=r.source.meal;const head=document.createElement('p');head.className='group-ideas-kind';head.textContent=from.name;list.append(head)}const label=document.createElement('label');label.className='recipe-bulk-choice'+(r.staple?' add-to-groceries-staple':'');const check=document.createElement('input');check.type='checkbox';check.setAttribute('role','switch');check.className='preference-switch';check.checked=r.checked;const t=document.createElement('span');t.className='add-to-groceries-text';t.textContent=r.text;check.onchange=()=>{r.checked=check.checked;sync();list.dispatchEvent(new Event('change'))};
      /* v699 (her design): no pencil; tapping the ingredient opens the edit box, like the regular grocery list */
   t.style.cursor='pointer';t.setAttribute('role','button');t.setAttribute('aria-label','Change '+r.text);t.tabIndex=0;
   const editThis=async event=>{event.preventDefault();event.stopPropagation();/* v625: same Edit ingredient pop-up as Edit groceries, without the hide button */if(typeof editGroceryIngredientDialog!=='function')return;const choice=await editGroceryIngredientDialog(r.text,{bare:true,withDelete:true,lockedDelete:!r.extra,parent:d.overlay});/* v651: delete only what she typed here; recipe lines get the greyed trash */if(choice.action==='delete'&&r.extra){const at=rows.indexOf(r);rows.splice(at,1);renderRows();showStagedUndoToast(ingredientToastName(r.text)+' deleted',d.overlay,()=>{rows.splice(Math.min(at,rows.length),0,r);renderRows()});return}const value=String(choice.value||'').trim();if(choice.action==='save'&&value&&value!==r.text){r.text=value;r.edited=true}renderRows()};
   t.onclick=editThis;t.onkeydown=event=>{if(event.key==='Enter'||event.key===' ')editThis(event)};
   if(r.note&&!r.edited){const note=document.createElement('span');note.className='add-to-groceries-note';note.textContent=r.note;t.append(note)}label.append(check,t);list.append(label);boxes.push(check)}if(typeof decoratePreferenceSwitches==='function')decoratePreferenceSwitches(list);sync()};
 renderRows();
 // Add an ingredient: for this one time only, never saved to the recipe.
 const addRow=document.createElement('div');addRow.className='add-to-groceries-new';const input=document.createElement('input');input.type='text';input.placeholder='Add an ingredient';input.setAttribute('aria-label','Add an ingredient');const addBtn=document.createElement('button');addBtn.type='button';addBtn.className='smallbtn';addBtn.textContent='Add';
 const addOne=()=>{const value=input.value.trim();if(!value)return;if(!rows.some(r=>r.text.toLowerCase()===value.toLowerCase()))rows.push({line:value,text:value,staple:false,checked:true,extra:true});input.value='';renderRows();showNewGroceryRow(list,()=>list.lastElementChild)};
 typed=()=>input.value.trim();input.oninput=sync;addBtn.onclick=addOne;input.onkeydown=event=>{if(event.key==='Enter'){event.preventDefault();addOne()}};addRow.append(input,addBtn);
 const triAll=createTriToggle({className:'smallbtn add-to-groceries-all',scope:list,get:()=>rows.map(r=>r.checked),apply:states=>{rows.forEach((r,i)=>{r.checked=states[i]});renderRows();list.dispatchEvent(new Event('change'))}});
 const redraw=()=>{if(typeof groceryTabActive!=='undefined'&&groceryTabActive&&typeof renderList==='function')renderList({readOnly:true})};
 ok.onclick=async()=>{if(input.value.trim())addOne();/* v818 (S176): the check adds a typed ingredient without asking */if(options.onConfirm){const chosen=rows.filter(r=>r.checked);if(!chosen.length&&!options.emptyOk)return;d.close();options.onConfirm(chosen);return}
  /* v824 (S182): the check saves the switches, renamed lines and added lines for next time */const names={};for(const r of rows)if(!r.extra&&r.edited&&r.text!==scaleRecipeIngredient(r.line,1))names[r.line]=r.text;
  try{saveMixGroceryChoices(meal,{on:rows.filter(r=>!r.extra&&r.checked).map(r=>r.line),names,extras:rows.filter(r=>r.extra).map(r=>({text:r.text,on:r.checked}))})}catch(e){showAppMessage('Could not save. '+e.message);return}d.close(false,true);if(!rows.some(r=>r.checked))options.onNone?.()};
 addNow.onclick=()=>{if(input.value.trim())addOne();const chosen=rows.filter(r=>r.checked);if(!chosen.length)return;const added=chosen.map(r=>({id:newGroceryId('manual'),text:r.text,checked:false,recipeId:String(meal.id),recipeName:meal.name||''}));
  try{saveManualGroceryItems([...manualGroceryItems(),...added])}catch(e){showAppMessage('Could not add to your shopping list. '+e.message);return}
  d.close(false,true);const ids=new Set(added.map(x=>x.id));options.onAdded?.();redraw();/* v824 (S182): same message and Undo as Edit groceries; switch changes are saved only by the check */
  if(typeof aiToast==='function')aiToast(added.length+(added.length===1?' ingredient was':' ingredients were')+" added to this week's shopping list."+(options.addedNote||''),{action:{label:'Undo',run:()=>{try{saveManualGroceryItems(manualGroceryItems().filter(x=>!ids.has(x.id)))}catch(e){}options.onUndo?.();redraw()}}})};
 const actions=document.createElement('div');actions.className='meal-unified-actions add-to-groceries-actions';const left=document.createElement('div');left.className='add-to-groceries-switches';left.append(triAll);actions.append(left);if(!options.onConfirm)actions.append(addNow);actions.append(ok);
 if(options.onRemove){const remove=document.createElement('button');remove.type='button';remove.className='add-to-groceries-remove';setIconButton(remove,'delete','Not making it this week');remove.onclick=()=>{d.close(false,true);options.onRemove()};actions.append(remove)}
 actions.append(no);d.panel.append(list,addRow,actions);
 d.layer.guard=()=>{/* v818 (S176): X, Back or a tap outside asks only when a typed ingredient is not added */if(!input.value.trim()||!d.overlay.isConnected)return true;if(d.typedAsking)return false;d.typedAsking=true;askAddTypedIngredient(input.value.trim()).then(keep=>{d.typedAsking=false;if(keep===null||!d.overlay.isConnected)return;if(keep)ok.onclick();else{input.value='';d.close(false,true)}});return false};
 if(meal?.spiceMix&&!options.onConfirm){/* v801 (S134): the mix page's batch stepper here too */let n=Math.max(1,Math.round(factor));const row=document.createElement('div');row.className='spice-mix-stepper';
  const lead=document.createElement('span');lead.textContent='Make';const minus=document.createElement('button'),plus=document.createElement('button'),count=document.createElement('output'),tail=document.createElement('span');minus.type=plus.type='button';minus.className=plus.className='spice-mix-step-btn';minus.textContent='−';plus.textContent='+';minus.setAttribute('aria-label','Fewer batches');plus.setAttribute('aria-label','More batches');count.className='spice-mix-count';
  const show=()=>{count.textContent=String(n);tail.textContent=n===1?'batch':'batches';minus.disabled=n<=1;plus.disabled=n>=99};
  const change=step=>{n=Math.min(99,Math.max(1,n+step));for(const r of rows)if(!r.edited&&!r.extra)r.text=scaleSecondAmount(r.line,scaleRecipeIngredient(r.line,n),n);show();renderRows()};
  minus.onclick=()=>change(-1);plus.onclick=()=>change(1);show();row.append(lead,minus,count,plus,tail);list.before(row)}sync();
}function refreshRepeatingRegularItems(){
 const repeating=regularGroceryItems().filter(item=>item.repeat);if(!repeating.length)return;const ids=new Set(repeating.map(item=>item.id));
 saveManualGroceryItems([...manualGroceryItems().filter(entry=>!ids.has(entry.regularId)),...repeating.map(item=>({id:newGroceryId('manual'),text:regularGroceryText(item),checked:false,regularId:item.id}))]);
}
const GROCERY_TEXT_OVERRIDES_KEY='mealRotationGroceryTextOverridesV1';
function groceryTextOverrides(){const records=JSON.parse(localStorage.getItem(GROCERY_TEXT_OVERRIDES_KEY)||'{}');validateGroceryTextOverrides(records);return records}
function groceryTextKey(line){return JSON.stringify([...new Set((line.contributions||[]).map(source=>source.id))].sort())}
function groceryTextSourceIdentity(id){try{const token=JSON.parse(id),dated=JSON.parse(token[0]);if(dated.length===6)dated.pop();return JSON.stringify([dated,token[1],token[2]])}catch(e){return id}}
function groceryTextSourceMatches(a,b){if(a===b)return true;try{const x=JSON.parse(JSON.parse(a)[0]),y=JSON.parse(JSON.parse(b)[0]);if(x.length===6&&y.length===6)return false}catch(_){}return groceryTextSourceIdentity(a)===groceryTextSourceIdentity(b)}
function groceryDisplayText(line){return line.line}
// Shopping names typed for ingredients that are switched off (no shopping line yet); they apply as soon as the ingredient is included.
const PENDING_SHOPPING_NAMES_KEY='mealRotationPendingShoppingNamesV1';
function pendingShoppingNames(){try{const value=JSON.parse(localStorage.getItem(PENDING_SHOPPING_NAMES_KEY)||'{}');return value&&typeof value==='object'&&!Array.isArray(value)?value:{}}catch(e){return {}}}
function savePendingShoppingNames(value){try{localStorage.setItem(PENDING_SHOPPING_NAMES_KEY,JSON.stringify(value))}catch(e){}}
// Ingredient rows removed from a recipe's shopping selector (recipe text is untouched); key = mealId|ingredient token.
const HIDDEN_SHOPPING_LINES_KEY='mealRotationHiddenShoppingLinesV1';
function hiddenShoppingLines(){try{const value=JSON.parse(localStorage.getItem(HIDDEN_SHOPPING_LINES_KEY)||'{}');return value&&typeof value==='object'&&!Array.isArray(value)?value:{}}catch(e){return {}}}
function saveHiddenShoppingLines(value){try{localStorage.setItem(HIDDEN_SHOPPING_LINES_KEY,JSON.stringify(value))}catch(e){}}
/* v650 (her decision): no more hiding in Edit groceries. Lines hidden before show again as normal rows; they were already switched off, so they stay off the shopping list. */
try{localStorage.removeItem(HIDDEN_SHOPPING_LINES_KEY)}catch(e){}
function pendingShoppingNameKey(meal,line){const token=cookingItemTokens(meal).ingredients.find(i=>i.text===line)?.token;return token?String(meal.id)+'|'+token:''}
function groceryContributionText(source,overrides=groceryTextOverrides()){
 for(const [key,record]of Object.entries(overrides).reverse()){
  let ids;try{ids=JSON.parse(key)}catch(_){continue}
  if(!Array.isArray(ids)||!ids.some(id=>groceryTextSourceMatches(id,source.id)))continue;
  // Old multi-source wording has no per-source quantity provenance. Keep it intact.
  if(typeof record==='string'){
   if(ids.length>1)return source.line;
   const q=parseRecipeQuantity(record),original=parseRecipeQuantity(source.original);
   return ids.length===1&&q&&original&&q.lo===original.lo&&q.hi===original.hi?scaleRecipeIngredient(record,source.multiplier):record;
  }
  return scaleRecipeIngredient(record.text,source.multiplier/record.multiplier);
 }
 {const pending=pendingShoppingNames()[String(source.mealId)+'|'+source.ingredientToken];if(pending&&typeof pending.text==='string'&&pending.text.trim())return scaleRecipeIngredient(pending.text,(source.multiplier||1)/(pending.multiplier||1))}
 return groceryShoppingText(source.line);
}
// Split recipe lines ("2 tsp curry" + "1 tsp curry, remaining") from one meal occurrence count as one source.
function groceryOccurrenceGroups(line){const groups=new Map();for(const c of line.contributions||[]){const k=[c.mealId,c.planId,c.day].join('|');if(!groups.has(k))groups.set(k,[]);groups.get(k).push(c)}return [...groups.values()]}
// Update the recipe too (2026-11-23): an edit can also rewrite the ingredient line in the recipe itself.
// Only the version being viewed changes (the saved AI other version is untouched); sides are never rewritten here.
function groceryRecipeUpdatable(source){return !!source&&source.simpleSideName===undefined&&typeof source.original==='string'&&meals.some(m=>String(m.id)===String(source.mealId)&&Array.isArray(m.ingredients))}
function groceryRecipeWording(source,text){
 const entered=groceryQuantityParts(text),m=Number(source.multiplier)||1;
 if(!entered||m===1||!(entered.lo>0))return text;
 return formatRecipeQuantity(entered.lo/m)+(entered.hi!==entered.lo?'–'+formatRecipeQuantity(entered.hi/m):'')+' '+(entered.unit?entered.unit+' ':'')+entered.name;
}
function applyGroceryRecipeUpdates(updates){
 const plan=new Map();let skipped=0;
 for(const {source,text} of updates){
  const meal=meals.find(m=>String(m.id)===String(source.mealId));if(!meal||!groceryRecipeUpdatable(source)){skipped++;continue}
  let normalized,index;try{[,normalized,index]=JSON.parse(source.id)}catch(e){skipped++;continue}
  let seen=0,at=-1;(meal.ingredients||[]).forEach((raw,i)=>{if(at<0&&ingredientKey(compactIngredientFractions(String(raw??'').trim()))===normalized){if(seen===index)at=i;seen++}});
  if(at<0){skipped++;continue}
  const key=meal.id+'|'+at;if(!plan.has(key))plan.set(key,{meal,at,text:groceryRecipeWording(source,text).trim()})
 }
 const byMeal=new Map();for(const item of plan.values()){if(!byMeal.has(item.meal))byMeal.set(item.meal,[]);byMeal.get(item.meal).push(item)}
 for(const [meal,items] of byMeal){
  const oldLines=[...meal.ingredients],next=[...oldLines],pairs=[];
  for(const {at,text} of items){if(!text){skipped++;continue}pairs.push([String(oldLines[at]),text]);next[at]=text}
  assignSharedRecipeFields(meal,{ingredients:next});
  try{const key='mealRotationSelectedIngredientsV1',sel=JSON.parse(localStorage.getItem(key)||'{}');let changed=false;
   for(const pick of groceryPickKeys(sel,mealLinkedCopies(meal))){sel[pick]=sel[pick].map(l=>{const hit=pairs.find(([o])=>o===String(l));return hit?hit[1]:l});changed=true}
   if(changed)localStorage.setItem(key,JSON.stringify(sel))}catch(e){}
 }
 return {updated:[...byMeal.keys()].length,skipped};
}
function groceryRecipeSnapshot(){try{return JSON.parse(localStorage.getItem('mealRotationSelectedIngredientsV1')||'{}')}catch(e){return {}}}
function groceryRecipeUndoState(before,selBefore){const now=groceryRecipeSnapshot(),state=JSON.parse(before);state.groupUndoIngredientSelections={};for(const key of new Set([...Object.keys(selBefore),...Object.keys(now)]))if(JSON.stringify(selBefore[key])!==JSON.stringify(now[key]))state.groupUndoIngredientSelections[key]=Object.hasOwn(selBefore,key)?selBefore[key]:null;return JSON.stringify(state)}
function groceryRecipeSwitch(text){
 const label=document.createElement('label');label.className='grocery-recipe-switch';const input=document.createElement('input');input.type='checkbox';input.setAttribute('role','switch');input.className='preference-switch';label.append(input,document.createTextNode(text));if(typeof decoratePreferenceSwitches==='function')decoratePreferenceSwitches(label);return {label,input};
}
/* S307 (her ask 2026-12-26 1:38 PM): the trash in Edit grocery item takes a line off the Shopping List for the week shown, nothing else: the recipe, its
   grocery switches, the master grocery list and other weeks keep it. Kept here: [{id: the source taken off, key: the same line of the same meal whatever day
   it is on, week, date, all?}]. A meal moved to another day of its week keeps its removal; all = every cooking of that meal in the week was taken off, so
   taking one of two off never hides the other. Another meal that needs the item still brings it. */
const GROCERY_REMOVED_KEY='mealRotationGroceryRemovedV1';
function groceryRemovals(){try{const list=JSON.parse(localStorage.getItem(GROCERY_REMOVED_KEY)||'[]');return Array.isArray(list)?list.filter(r=>r&&typeof r==='object'&&typeof r.id==='string'&&typeof r.key==='string'&&typeof r.week==='string'&&typeof r.date==='string'):[]}catch(e){return []}}
function saveGroceryRemovals(list){const old=cookingLocalDate(new Date(Date.now()-35*864e5)),keep=list.filter(r=>r.date>=old);if(keep.length)localStorage.setItem(GROCERY_REMOVED_KEY,JSON.stringify(keep));else localStorage.removeItem(GROCERY_REMOVED_KEY)}
function grocerySourceWeek(source){return groceryWeekKey(mealPlans.find(plan=>String(plan.id)===String(source.planId))||null,source.scheduledDate)}
function groceryRemovalKey(source){let token=[];try{token=JSON.parse(source.id).slice(1)}catch(e){}return JSON.stringify([String(source.planId),String(source.mealId),source.extraMealId||'',...token,grocerySourceWeek(source)])}
function removedGrocerySources(sources,list=groceryRemovals()){
 const gone=new Map();if(!list.length)return gone;const ids=new Set(sources.map(source=>source.id)),loose=[];
 for(const record of list)if(ids.has(record.id))gone.set(record.id,record);else if(record.all===true)loose.push(record);
 if(loose.length){const keys=sources.map(source=>[source.id,groceryRemovalKey(source)]);for(const record of loose){const match=keys.find(([id,key])=>key===record.key&&!gone.has(id));if(match)gone.set(match[0],record)}}
 return gone;
}
function withoutRemovedGroceries(sources){const gone=removedGrocerySources(sources);return gone.size?sources.filter(source=>!gone.has(source.id)):sources}
function groceryWeekWords(sources){const weeks=new Set(sources.map(grocerySourceWeek));return groceryPeriod==='both'&&weeks.size>1?"both weeks' lists":groceryPeriod==='next'||groceryPeriod==='both'&&sources.every(source=>grocerySourceWeek(source)>groceryWeekKey(mealPlans.find(plan=>String(plan.id)===String(source.planId))||null))?"next week's list":"this week's list"}
function addGroceryRemovals(sources){const ids=new Set(sources.map(source=>source.id)),left=new Set(getGroceryContributions(false,groceryPeriod).filter(source=>!ids.has(source.id)).map(groceryRemovalKey));
 saveGroceryRemovals([...groceryRemovals().filter(record=>!ids.has(record.id)),...sources.map(source=>{const key=groceryRemovalKey(source);return {id:source.id,key,week:grocerySourceWeek(source),date:source.scheduledDate,...(left.has(key)?{}:{all:true})}})])}
function removeGroceryLineFromWeek(line,refresh){
 const sources=line.contributions||[];if(!sources.length)return;const before=captureState();addGroceryRemovals(sources);
 snapshot(before);refresh();showServingUndoToast(ingredientToastName(line.line)+' removed from '+groceryWeekWords(sources)+'.');
}
/* once the Undo note is gone: three dots > Put back removed items, for the week shown */
function removedGroceriesShown(){const sources=getGroceryContributions(false,groceryPeriod,true),gone=removedGrocerySources(sources);return sources.filter(source=>gone.has(source.id))}
function putBackRemovedGroceries(refresh){
 const sources=removedGroceriesShown();if(!sources.length)return;const before=captureState(),list=groceryRemovals(),records=new Set(removedGrocerySources(getGroceryContributions(false,groceryPeriod,true),list).values());
 try{saveGroceryRemovals(list.filter(record=>!records.has(record)))}catch(e){showAppMessage(e.message);return}snapshot(before);const count=getMasterGroceryItems(sources).size;refresh();clearUndoNote();
}
function groceryRemoveButton(line,dialog,error,refresh){const button=document.createElement('button');button.type='button';setIconButton(button,'delete',"Remove from "+groceryWeekWords(line.contributions||[]));button.onclick=()=>{try{const run=()=>{dialog.close();refresh()};removeGroceryLineFromWeek(line,run)}catch(e){error.textContent='Could not remove this item: '+e.message}};return button}
/* O47: wording and store changed together are one Undo step */
function groceryStoreUndo(before,shopNext){if(!shopNext)return before;const state=JSON.parse(before);state.ingredientMasterUndo=localStorage.getItem(INGREDIENT_MASTER_KEY);if(!readIngredientMaster())saveIngredientMaster({version:1,rules:10,items:{}});saveIngredientMaster({...readIngredientMaster(),shop:shopNext});return JSON.stringify(state)}
function openGroceryTextEditor(line,refresh){
 if(groceryOccurrenceGroups(line).length>1){openGroceryContributionEditor(line,refresh);return}
 const d=recipeBulkDialog('Edit grocery item'),field=document.createElement('input');field.type='text';field.className='manual-grocery-field';field.setAttribute('aria-label','Grocery item');field.value=line.line;
 const note=document.createElement('p');note.className='muted';const GROCERY_ONLY='Changes apply only to your grocery list. Quantities still update when you scale the recipe.';const noteText=document.createElement('span');noteText.textContent=GROCERY_ONLY;note.append(noteText);
 const recipeSources=(line.contributions||[]).filter(groceryRecipeUpdatable),recipeNames=[...new Set(recipeSources.map(source=>source.mealName))],toggle=recipeSources.length?groceryRecipeSwitch('Also update the recipe'):null;
 const note2=document.createElement('p');note2.className='muted';note2.textContent='Also changes this ingredient in '+recipeNames.join(' and ')+'. Undo reverses both.';note2.hidden=true;const syncNote=()=>{const on=!!toggle?.input.checked,hid=readHiddenTips();note.hidden=on||!!hid['grocery-wording-note'];note2.hidden=!on||!!hid['grocery-wording-recipe-note']};/* v696: each message is its own tip with an X */if(toggle)toggle.input.onchange=syncNote;
 const actions=document.createElement('div');actions.className='meal-unified-actions';const save=document.createElement('button'),cancel=document.createElement('button');save.type=cancel.type='button';setIconButton(save,'save','Save grocery item');setIconButton(cancel,'cancel','Cancel');
 const error=document.createElement('p');error.className='recipe-bulk-error';error.setAttribute('role','status');
 const own={text:line.line,original:line.contributions?.[0]?.original||''},at=groceryStorePicker(()=>[own]);/* O47 */
 save.onclick=()=>{const text=field.value.trim();if(!text){error.textContent='Enter a grocery item.';field.focus();return}try{const shopNext=at?.next([{text,original:own.original}]);if(shopNext&&text===line.line&&!toggle?.input.checked){d.close();if(saveGroceryShop(shopNext))refresh();return}const records=groceryTextOverrides(),updates=[];delete records[groceryTextKey(line)];const entered=groceryQuantityParts(text),total=groceryQuantityParts(line.line);
 for(const source of line.contributions||[]){const original=groceryQuantityParts(groceryContributionText(source));let wording=text;
 if(entered&&total&&original&&total.lo>0){const ratio=entered.lo/total.lo,amount=formatRecipeQuantity(original.lo*ratio)+(original.hi!==original.lo?'–'+formatRecipeQuantity(original.hi*ratio):'');wording=amount+' '+(entered.unit?entered.unit+' ':'')+entered.name}
 if(toggle?.input.checked&&groceryRecipeUpdatable(source)){updates.push({source,text:wording});delete records[JSON.stringify([source.id])]}else records[JSON.stringify([source.id])]={text:wording,multiplier:source.multiplier||1};}const before0=captureState(),selBefore=groceryRecipeSnapshot();if(updates.length)applyGroceryRecipeUpdates(updates);localStorage.setItem(GROCERY_TEXT_OVERRIDES_KEY,JSON.stringify(records));if(updates.length)persist();const before=groceryStoreUndo(updates.length?groceryRecipeUndoState(before0,selBefore):before0,shopNext);snapshot(before);d.close();refresh()}catch(e){error.textContent=e.message}};
 cancel.onclick=d.close;field.onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();save.click()}};actions.append(save,groceryRemoveButton(line,d,error,refresh),cancel);d.panel.append(field,...(toggle?[toggle.label]:[]),note,note2,...(at?[at.node]:[]),error,actions);dismissibleTip(d.panel,note,'grocery-wording-note',[],syncNote);dismissibleTip(d.panel,note2,'grocery-wording-recipe-note',[],syncNote);syncNote();fitOneTimeMealViewport(d.overlay,d.panel);field.focus({preventScroll:true});
}
// Batch 2: a multi-recipe item lists each recipe's own amount; each saves as that recipe's shopping wording only.
function openGroceryContributionEditor(line,refresh){
 const d=recipeBulkDialog('Edit grocery item'),fields=[];
 const note=document.createElement('p');note.className='muted';note.textContent='Changes apply only to your grocery list. Quantities still update when you scale the recipe. Turn on "Also update this recipe" under a recipe to change its ingredient too.';
 const list=document.createElement('div');list.className='grocery-contribution-fields';
 for(const source of line.contributions){const label=document.createElement('label');label.className='grocery-contribution-field';const name=document.createElement('span');name.className='grocery-contribution-recipe';name.textContent=source.mealName;const field=document.createElement('input');field.type='text';field.className='manual-grocery-field';field.setAttribute('aria-label','Grocery item for '+source.mealName);field.value=groceryContributionText(source);const toggle=groceryRecipeUpdatable(source)?groceryRecipeSwitch('Also update this recipe'):null;label.append(name,field);list.append(label);if(toggle)list.append(toggle.label);fields.push([source,field,toggle])}
 const actions=document.createElement('div');actions.className='meal-unified-actions';const save=document.createElement('button'),cancel=document.createElement('button');save.type=cancel.type='button';setIconButton(save,'save','Save grocery item');setIconButton(cancel,'cancel','Cancel');
 const error=document.createElement('p');error.className='recipe-bulk-error';error.setAttribute('role','status');
 const own={text:line.line,original:line.contributions?.[0]?.original||''},at=groceryStorePicker(()=>[own]);/* O47 */
 save.onclick=()=>{const empty=fields.find(([,field])=>!field.value.trim());if(empty){error.textContent='Enter a grocery item.';empty[1].focus();return}try{const shopNext=at?.next();if(shopNext&&fields.every(([source,field,toggle])=>!toggle?.input.checked&&field.value.trim()===groceryContributionText(source))){d.close();if(saveGroceryShop(shopNext))refresh();return}const records=groceryTextOverrides();delete records[groceryTextKey(line)];
  const updates=[];for(const [source,field,toggle]of fields){const text=field.value.trim();if(toggle?.input.checked){updates.push({source,text});delete records[JSON.stringify([source.id])];continue}if(text===groceryContributionText(source))continue;records[JSON.stringify([source.id])]={text,multiplier:source.multiplier||1}}
  const before0=captureState(),selBefore=groceryRecipeSnapshot();if(updates.length)applyGroceryRecipeUpdates(updates);localStorage.setItem(GROCERY_TEXT_OVERRIDES_KEY,JSON.stringify(records));if(updates.length)persist();const before=groceryStoreUndo(updates.length?groceryRecipeUndoState(before0,selBefore):before0,shopNext);snapshot(before);d.close();refresh()}catch(e){error.textContent=e.message}};
 cancel.onclick=d.close;actions.append(save,groceryRemoveButton(line,d,error,refresh),cancel);d.panel.append(list,note,...(at?[at.node]:[]),error,actions);dismissibleTip(d.panel,note,'grocery-wording-note');fitOneTimeMealViewport(d.overlay,d.panel);fields[0]?.[1].focus({preventScroll:true});
}
function bindGroceryTextPress(name,line,refresh){
 let timer=null,start=null,held=false;name.style.touchAction='pan-y';name.style.userSelect='none';
 name.addEventListener('pointerdown',e=>{if(e.button!==0)return;held=false;start={x:e.clientX,y:e.clientY,scroll:scrollY};timer=setTimeout(()=>{if(start&&Math.abs(scrollY-start.scroll)<3)held=true},holdMs())});
 name.addEventListener('pointermove',e=>{if(start&&Math.hypot(e.clientX-start.x,e.clientY-start.y)>16){clearTimeout(timer);start=null;held=false}});
 name.addEventListener('pointerup',e=>{clearTimeout(timer);if(start&&held){e.preventDefault();e.stopPropagation();openGroceryTextEditor(line,refresh)}start=null});
 for(const type of ['pointercancel','pointerleave'])name.addEventListener(type,()=>{clearTimeout(timer);start=null;held=false});
 name.addEventListener('click',e=>{if(held){held=false;e.preventDefault();e.stopImmediatePropagation()}},true);name.oncontextmenu=e=>e.preventDefault();
}
// A checkbox operation changes checks, not schedules. Never retain this snapshot across events.
let groceryCheckSchedules=null;
function withGroceryCheckSchedules(action){
 if(groceryCheckSchedules)return action();groceryCheckSchedules=new Map();try{return action()}finally{groceryCheckSchedules=null}
}
function groceryPeriodSchedules(period=groceryPeriod){
 if(period==='none')return [];
 const cacheable=period==='both'||period==='next';if(cacheable&&groceryCheckSchedules?.has(period))return groceryCheckSchedules.get(period);
 const current=mealPlans.map(saved=>{const plan=saved.id===activePlanId?{...saved,weekdayCategories,weekdayMealOverrides,weekdayRecipeFilters}:saved;return {plan,entries:getDisplayedWeekdayMealsForPlan(plan),preview:false}});if(period==='rotation')return current;
 const upcoming=period==='next'||period==='both'?previewNextWeekPlans():[];
 const result=(period==='next'?[]:current).concat(upcoming);if(cacheable&&groceryCheckSchedules)groceryCheckSchedules.set(period,result);return result;
}
function actualPlanFor(plan){return mealPlans.find(item=>item.id===plan.id)||plan}/* O17: preview plans carry the real plan's id */
function getGroceryContributions(allPlans=false,period='rotation',withRemoved=false){
 let selected={};try{selected=JSON.parse(localStorage.getItem('mealRotationSelectedIngredientsV1')||'{}')}catch(e){}
 const result=[],extraTriggers=[],observed=new Set(),legacyOwners=new Map(),ingredientTokens=new Map(),setupFrom=typeof setupGroceryFrom==='function'?setupGroceryFrom():'';
 for(const {plan,entries,preview,retainedKeys}of groceryPeriodSchedules(period)){
  if(!allPlans&&!(showMealPlanTabs&&mealPlans.length>1)&&plan.id!==activePlanId)continue;
  if(!allPlans&&showMealPlanTabs&&mealPlans.length>1&&masterGroceryExcludedPlanIds.has(String(plan.id)))continue;
  const groupRank=entry=>{const raw=plan.weekdayCategories?.[entry.day],groups=Array.isArray(raw)?raw:[raw],index=groups.indexOf(entry.cat);return index<0?groups.length:index};
  for(const entry of [...entries].sort((a,b)=>weekdays.indexOf(a.day)-weekdays.indexOf(b.day)||groupRank(a)-groupRank(b))){const occurrence=groceryOccurrenceIdentity(plan,entry),legacy=JSON.stringify(JSON.parse(occurrence).slice(0,4));if(!legacyOwners.has(legacy))legacyOwners.set(legacy,occurrence)}
  for(const entry of entries){
   const {meal,day,linkedTo}=entry;if(!allPlans&&masterGroceryExcludedMealKeys.has(groceryMealKey(plan,meal)))continue;
   const context=preview?pendingContext(plan,entry):cookingContext(plan.id,day,entry.cat,meal,linkedTo),occurrence=groceryOccurrenceIdentity(plan,entry),scheduledDate=cookingLocalDate(scheduledOccurrenceDate({...entry,planId:plan.id},plan.rotationCalendar)),dated=JSON.stringify([...JSON.parse(occurrence),scheduledDate]);if(observed.has(dated))continue;observed.add(dated);if(!preview&&setupFrom&&scheduledDate<setupFrom)continue;/* v567: days of the setup week before setup aren't shopped for */
   const legacyOccurrence=JSON.stringify(JSON.parse(occurrence).slice(0,4));if(!legacyOwners.has(legacyOccurrence))legacyOwners.set(legacyOccurrence,occurrence);const legacyOwner=!preview&&legacyOwners.get(legacyOccurrence)===occurrence;
   const linkedParent=linkedTo??entries.find(parent=>parent.day===day&&parent.cat!==entry.cat&&(parent.meal.linkedMealIds||[]).some(id=>String(id)===String(meal.id)))?.meal.id;
   const sometimesKey=linkedParent!=null&&linkIsSometimes(linkedParent,meal.id)?sometimesWeekKey(plan.id,day,meal.id,linkedParent,scheduledDate):null;
   if(sometimesKey&&!sometimesWeekOn(sometimesKey)||linkedParent!=null&&sideWeekSkipped(linkedParent,meal.id,scheduledDate))continue;/* v623: not making this side this week */
   extraTriggers.push({plan,cats:[entry.cat],scheduledDate,preview});/* O25 */
   const selectedKeys=new Set((sometimesKey&&sometimesWeekLines(sometimesKey)||grocerySelectionsForMeal(meal,selected,groceryWeekKey(actualPlanFor(plan),scheduledDate))).map(ingredientKey)),actualPlan=mealPlans.find(item=>item.id===plan.id),sameDate=actualPlan&&cookingLocalDate(scheduledOccurrenceDate({...entry,planId:plan.id},actualPlan.rotationCalendar))===scheduledDate,multiplier=preview?projectedOccurrenceMultiplier(plan,entry,retainedKeys):occurrenceMultiplier(context),counts=new Map();
   if(!ingredientTokens.has(meal))ingredientTokens.set(meal,cookingItemTokens(meal).ingredients);
   for(const [ingredientIndex,raw]of (Array.isArray(meal.ingredients)?meal.ingredients:[]).entries()){
    const original=String(raw??'').trim(),oldKey=ingredientKey(original);if(!oldKey||!selectedKeys.has(oldKey)||syncIngredientHeading(original)||groceryNonIngredientLine(original))continue;
    const normalized=ingredientKey(compactIngredientFractions(original)),index=counts.get(normalized)||0;counts.set(normalized,index+1);
    const line=scaleRecipeIngredient(original,multiplier),quantity=groceryQuantityParts(line),baseKey=quantity?.key||'unmeasured:'+oldKey;
    result.push({id:JSON.stringify([dated,normalized,index]),occurrence,scheduledDate,preview:!!preview,legacyId:JSON.stringify([occurrence,normalized,index]),legacyIds:[JSON.stringify([occurrence,normalized,index]),JSON.stringify([legacyOccurrence,normalized,index])],legacyOwner,parentId:linkedParent==null?null:String(linkedParent),planId:plan.id,day,cat:entry.cat,mealId:meal.id,mealName:meal.name,original,ingredientToken:ingredientTokens.get(meal)[ingredientIndex]?.token,multiplier,line,quantity,baseKey,checkKeys:[...new Set([oldKey,original.toLowerCase().replace(/\s+/g,' ').trim()])]});
   }
   for(const side of simpleSidesForEntry(plan,entry))for(const ingredient of side.ingredients){if(ingredient.off===true||simpleSideSkipped(entry.meal.id,side,scheduledDate))continue;/* v647: switched off in Edit groceries */
    const original=ingredient.text,line=scaleRecipeIngredient(original,multiplier),quantity=groceryQuantityParts(line),baseKey=quantity?.key||'unmeasured:'+ingredientKey(original),token='simple-side:'+JSON.stringify([side.id,ingredient.id]);
    result.push({id:JSON.stringify([dated,token,0]),occurrence,scheduledDate,preview:!!preview,legacyOwner:false,legacyIds:[],parentId:linkedParent==null?null:String(linkedParent),planId:plan.id,day,cat:entry.cat,mealId:meal.id,mealName:(meal.name||'Meal')+' — '+side.name,simpleSideId:side.id,simpleSideName:side.name,multiplier,original,line,quantity,baseKey,checkKeys:[ingredientKey(original)]});
   }
  }
 }
 if(typeof extraMealGrocerySources==='function'&&period!=='none')for(const week of period==='next'?[1]:period==='both'?[0,1]:[0]){/* O55, S421: next week has what stays in Other meals */migrateExtraMealGroceries();for(const plan of mealPlans){if(!allPlans&&!(showMealPlanTabs&&mealPlans.length>1)&&plan.id!==activePlanId)continue;if(!allPlans&&showMealPlanTabs&&mealPlans.length>1&&masterGroceryExcludedPlanIds.has(String(plan.id)))continue;result.push(...extraMealGrocerySources(plan,selected,week));const start=mealPlanWeekStart(plan),end=cookingLocalDate(new Date(start.getFullYear(),start.getMonth(),start.getDate()+6+7*week));for(const item of week?nextWeekExtras(plan):extraMeals(plan)){if(item.skipped)continue;/* S393 */const recipe=extraMealRecipe(item);if(recipe&&!masterGroceryExcludedMealKeys.has(groceryMealKey(plan,recipe)))extraTriggers.push({plan,cats:groceryExtraCats(recipe),scheduledDate:end,preview:week>0})}/* O25: an Other meal's groups count for its week */}}/* v762 (S109): Other meals */
 // Plan ahead "Shop early": from its chosen date, a planned meal's groceries join the list until its week is covered.
 if(typeof plannedMealsFor==='function'){const today=cookingLocalDate(new Date()),covered=new Set(result.map(s=>s.scheduledDate));
  const seenPlans=new Set();for(const {plan:shown}of groceryPeriodSchedules(period)){const plan=mealPlans.find(p=>p.id===shown.id)||shown;if(seenPlans.has(plan.id))continue;seenPlans.add(plan.id);if(!allPlans&&!(showMealPlanTabs&&mealPlans.length>1)&&plan.id!==activePlanId)continue;
   const start=mealPlanWeekStart(plan),weeks=period==='rotation'?1:period==='next'?2:2,from=cookingLocalDate(period==='next'?new Date(start.getFullYear(),start.getMonth(),start.getDate()+7):start),to=cookingLocalDate(new Date(start.getFullYear(),start.getMonth(),start.getDate()+7*weeks-1));
   for(const item of plannedMealsFor(plan.id)){
    if(!item.shopEarly||(item.mealId==null&&!item.ingredients?.length)||item.date<today||(item.date>=from&&item.date<=to)||covered.has(item.date))continue;
    const shopFrom=item.shopFrom||cookingLocalDate(new Date(parseCookingLocalDate(item.date).getTime()-7*864e5));if(today<shopFrom)continue;
    // A one-time (typed) plan carries its own grocery lines.
    const meal=item.mealId==null?{id:'planned:'+item.id,name:item.name,ingredients:item.ingredients,temporaryMeal:true}:meals.find(m=>String(m.id)===String(item.mealId));if(!meal)continue;if(item.mealId!=null)extraTriggers.push({plan,cats:groceryExtraCats(meal),scheduledDate:item.date,preview:true});/* O25: Plan ahead Shop early brings its groups' extras for that meal's week */
    const keys=new Set((item.mealId==null?meal.ingredients:grocerySelectionsForMeal(meal,selected,groceryWeekKey(plan,item.date))).map(ingredientKey)),early=item.mealId==null?1:visitMultiplier({planId:String(plan.id),mealId:String(meal.id),scaleDate:item.date})?.multiplier||1/* O67 */,tokens=cookingItemTokens(meal).ingredients,counts=new Map(),occurrence=JSON.stringify(['planned',String(plan.id),item.date,String(meal.id)]),when=parseCookingLocalDate(item.date);
    for(const [ingredientIndex,raw]of (Array.isArray(meal.ingredients)?meal.ingredients:[]).entries()){
     const original=String(raw??'').trim(),oldKey=ingredientKey(original);if(!oldKey||!keys.has(oldKey)||syncIngredientHeading(original)||groceryNonIngredientLine(original))continue;
     const normalized=ingredientKey(compactIngredientFractions(original)),index=counts.get(normalized)||0;counts.set(normalized,index+1);
     const line=early===1?original:scaleRecipeIngredient(original,early),quantity=groceryQuantityParts(line);
     result.push({id:JSON.stringify([occurrence,normalized,index]),occurrence,scheduledDate:item.date,preview:true,plannedEarly:true,legacyOwner:false,legacyIds:[],parentId:null,planId:plan.id,day:weekdays[(when.getDay()+6)%7],cat:'',mealId:meal.id,mealName:meal.name+' · '+when.toLocaleDateString(undefined,{weekday:'short',month:'short',day:'numeric'}),original,ingredientToken:tokens[ingredientIndex]?.token,multiplier:early,line,quantity,baseKey:quantity?.key||'unmeasured:'+oldKey,checkKeys:[...new Set([oldKey,original.toLowerCase().replace(/\s+/g,' ').trim()])]});
    }
   }
  }
 }
 result.push(...groupGroceryExtraSources(extraTriggers,result));/* O25: after every other source, so an item already on the list is not added again */
 return allPlans||withRemoved?result:withoutRemovedGroceries(result);/* S307: last, so a group extra does not step in for a line she took off */
}
function openGroceryRecipeSource(source){
 if(source.groupExtra){const group=cats.find(cat=>groupIdentity(cat)===source.groupExtraId);if(group)openMasterCategoryEditMenu(group);else showAppMessage('This group is no longer saved.');return}/* O25: an extra opens its group's settings */
 const meal=meals.find(meal=>String(meal.id)===String(source.mealId));if(!meal||meal.temporaryMeal){showAppMessage('This one-time meal has no saved recipe.');return}
 const plan=mealPlans.find(plan=>String(plan.id)===String(source.planId));
 const matches=(plan,entry)=>entry.day===source.day&&String(entry.meal.id)===String(source.mealId)&&groceryOccurrenceIdentity(plan,entry)===source.occurrence&&cookingLocalDate(scheduledOccurrenceDate({...entry,planId:plan.id},plan.rotationCalendar))===source.scheduledDate;
 const current=plan?recipePlanEntries(plan.id).filter(entry=>matches(plan,entry)):[];
 let context=current.length===1?cookingContext(plan.id,current[0].day,current[0].cat,meal,current[0].linkedTo):null;
 // Future sources own their dated pending occurrence, never this week's progress.
 const future=!context&&source.preview&&groceryPeriodSchedules('next').find(item=>String(item.plan.id)===String(source.planId)&&item.entries.some(entry=>matches(item.plan,entry)));if(future){const entry=future.entries.find(entry=>matches(future.plan,entry));context=pendingContext(future.plan,entry)}
 const target=context||future?groceryRecipeNavigation(meal,source):null;
 openSavedMealRecipe(meal,context,null,target);
}
// Shopping-list adjacency (2026-11-24): lines for the same ingredient that differ only in prep wording ("Cilantro" /
// "Chopped cilantro", "1 medium onion" / "diced onion") stay separate, with their own wording, quantities and checks, but
// are listed next to each other. Only the order changes; every other line keeps its place. Words that change the product
// (ground, dried, canned, frozen, cooked...) are kept apart.
const groceryMergePrep=new Set(syncIngredientWords('a an the of chopped diced sliced minced grated shredded crushed peeled seeded deseeded thinly finely roughly thickly lightly fresh freshly medium large small packed rinsed drained trimmed halved quartered smashed squeezed torn'));
function groceryMergeName(text){
 const raw=String(text??''),cut=raw.split(/[,(]/)[0],words=syncIngredientWords(cut).filter(w=>!groceryMergePrep.has(w));
 return (words.length?words:syncIngredientWords(raw)).join(' ');
}
/* O2 (her answer 2026-12-19 4:07 PM): lines of one combined master-list item sit next to each other */
function groceryMasterCore(item){const combined=typeof ingredientMasterCombinedKey==='function'?ingredientMasterCombinedKey(item.line):'';return combined?'master:'+combined:groceryMergeName(item.quantity?item.quantity.name:item.line)}
function groceryAdjacentOrder(groceries){
 const groups=new Map();
 for(const entry of groceries){const [,item]=entry,core=groceryMasterCore(item);if(!core)continue;if(!groups.has(core))groups.set(core,[]);groups.get(core).push(entry)}
 // Each group sits where its first line was.
 const order=[],placed=new Set();
 for(const entry of groceries){const [,item]=entry,core=groceryMasterCore(item);if(!core){order.push(entry);continue}if(placed.has(core))continue;placed.add(core);order.push(...groups.get(core))}
 return new Map(order);
}
/* S269: '1 onion' five times reads '5 onions' (common whole foods only; other names stay as written). */
function groceryCountName(q){if(q.unit)return q.name;const name=recipeCountText(q.name,q.hi);return q.hi<=1||name!==q.name||recipeCountWord.test(name)?name:name.replace(/\b(onion|shallot|leek|carrot|cucumber|bell pepper|jalapeño|jalapeno|avocado|lemon|lime|orange|apple|pear|banana|egg|tortilla|bun)$/i,'$1s').replace(/\b(potato|tomato)$/i,'$1es')}
function getMasterGroceryItems(sources=getGroceryContributions(false,groceryPeriod)){
 const groceries=new Map(),overrides=groceryTextOverrides(),masterStore=readIngredientMaster(),apart=groceryShop(masterStore).merge.apart;
 for(const source of sources){
  const line=groceryContributionText(source,overrides),quantity=groceryQuantityParts(line),baseKey=source.baseKey;
  // Combining follows shopping wording; checks retain their canonical source quantities.
  const joined=quantity&&typeof ingredientMasterCombinedKey==='function'?ingredientMasterCombinedKey(line):'',combined=joined&&apart.length&&apart.includes(groceryMergeFamily(line,source.original,masterStore))?'':joined/* S310: unmerged here, so each wording keeps its own amount */,key=combined?'quantity:'+JSON.stringify([quantity.unit,'master:'+combined]):quantity?.key||'unmeasured:'+ingredientKey(line);/* O2: amounts of one combined item in the same unit add up */
  if(!groceries.has(key))groceries.set(key,{line,recipes:[],checkKeys:[],checkGroups:[],quantity:quantity?{...quantity,lo:0,hi:0}:null,baseKey,contributions:[]});
  const item=groceries.get(key);item.contributions.push(source);if(combined&&item.quantity&&!item.combinedName&&groceryMergeName(quantity.name)!==groceryMergeName(item.quantity.name)){const name=ingredientMasterItemName(readIngredientMaster(),combined);item.combinedName=true;item.quantity.name=name.charAt(0).toLowerCase()+name.slice(1)}/* two wordings: the combined item's name */
  if(!item.recipes.includes(source.mealName))item.recipes.push(source.mealName);
  if(!item.checkGroups.some(group=>group[0]===source.checkKeys[0]))item.checkGroups.push(source.checkKeys);
  for(const checkKey of source.checkKeys)if(!item.checkKeys.includes(checkKey))item.checkKeys.push(checkKey);
  if(quantity){item.quantity.lo+=quantity.lo;item.quantity.hi+=quantity.hi;const q=item.quantity;const amount=formatRecipeQuantity(q.lo)+(Math.abs(q.hi-q.lo)>1e-8?'–'+formatRecipeQuantity(q.hi):'');const unit=['cup','clove','piece','sprig'].includes(q.unit)&&q.hi>1?q.unit+'s':q.unit;item.line=amount+' '+(unit?unit+' ':'')+groceryCountName(q)}
 }
 for(const item of groceries.values()){
  const ids=item.contributions.map(source=>source.id);
  for(const [key,record]of Object.entries(overrides).reverse()){
   let saved;try{saved=JSON.parse(key)}catch(_){continue}
   if(!Array.isArray(saved))continue;
   const matches=ids.some(id=>saved.some(old=>groceryTextSourceMatches(old,id)));
   if(matches&&typeof record!=='string')break;
   if(typeof record==='string'&&saved.length>1&&ids.every(id=>saved.some(old=>groceryTextSourceMatches(old,id)))){item.line=record;break}
  }
 }
 return groceries;
}
 function addMasterGroceryFloatingButton(){
  if(!(showMealPlanTabs&&mealPlans.length>1))return;
  const button=document.createElement('button');button.type='button';
  button.className='smallbtn add-meal-floating master-grocery-fab'+(groceryTabActive?' active':'');
  button.title=groceryTabActive?'Close master grocery list':'Open master grocery list';
  button.setAttribute('aria-label',button.title);
  button.setAttribute('aria-pressed',String(groceryTabActive));
  button.innerHTML='<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="9" cy="20" r="1"/><circle cx="19" cy="20" r="1"/><path d="M2 3h2l2.5 12h12L22 7H5"/></svg>';
  button.onclick=()=>navigateAfterSettings(toggleMasterGroceryTab);
  document.body.append(button);
 }
 function addAllMealsFloatingButton(){
  if(!(showMealPlanTabs&&mealPlans.length>1))return;
  const button=document.createElement('button');button.type='button';
  button.className='smallbtn add-meal-floating all-meals-fab'+(allMealsActive?' active':'');
  button.title=allMealsActive?'Close Weekly Overview overview':'Show Weekly Overview across plans';
  button.setAttribute('aria-label',button.title);
  button.setAttribute('aria-pressed',String(allMealsActive));
  // A calendar-grid icon visually distinct from the shopping cart.
  button.innerHTML='<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="5" width="18" height="16" rx="2"/><path d="M7 3v4M17 3v4M3 10h18M8 14h3M14 14h3M8 18h3M14 18h3"/></svg>';
  button.onclick=()=>navigateAfterSettings(()=>{if(!showTop){showTop=true;setMasterCategoriesView(false)}allMealsActive=!allMealsActive;if(allMealsActive)groceryTabActive=false,aiTabActive=false;editId=null;renderList()});
  document.body.append(button);
 }
 function addFloatingViewButtons(){
  // Show all four destinations, highlighting the active view.
  const current=!showTop?'groups':groceryTabActive?'grocery':allMealsActive?'all':aiTabActive?'ai':'top';
  const destinations=[
   ['top','Meals','<path d="M2.07 12.54C2.25 12.61 2.79 12.85 3.14 12.95 3.5 13.06 3.84 13.12 4.2 13.18 4.56 13.23 4.94 13.26 5.31 13.28 5.68 13.3 6.04 13.3 6.41 13.29 6.77 13.29 7.15 13.27 7.52 13.25 7.89 13.23 8.25 13.2 8.61 13.18 8.98 13.15 9.36 13.14 9.73 13.12 10.09 13.1 10.45 13.12 10.82 13.07 11.18 13.02 11.55 12.94 11.89 12.81 12.23 12.67 12.58 12.49 12.86 12.27 13.15 12.04 13.41 11.74 13.61 11.45 13.82 11.15 13.96 10.82 14.09 10.48 14.21 10.13 14.29 9.75 14.35 9.38 14.4 9.01 14.43 8.64 14.44 8.27 14.45 7.9 14.43 7.53 14.42 7.17 14.42 6.8 14.39 6.44 14.4 6.07 14.4 5.7 14.41 5.33 14.44 4.96 14.47 4.59 14.51 4.22 14.58 3.87 14.66 3.51 14.73 3.14 14.89 2.82 15.04 2.49 15.23 2.13 15.5 1.9 15.77 1.68 16.16 1.53 16.51 1.47 16.86 1.41 17.27 1.44 17.6 1.54 17.94 1.64 18.31 1.82 18.54 2.07 18.77 2.33 18.94 2.72 18.98 3.07 19.01 3.41 18.91 3.82 18.76 4.14 18.6 4.46 18.3 4.72 18.07 5.01 17.84 5.3 17.57 5.57 17.39 5.88 17.21 6.2 17.07 6.55 17 6.9 16.93 7.26 16.94 7.66 16.95 8.03 16.96 8.4 17.01 8.74 17.07 9.1 17.12 9.46 17.2 9.84 17.28 10.2 17.36 10.57 17.45 10.94 17.54 11.29 17.62 11.65 17.71 11.99 17.79 12.35 17.87 12.7 17.96 13.06 18.03 13.42 18.09 13.79 18.17 14.18 18.2 14.55 18.22 14.92 18.22 15.29 18.17 15.65 18.12 16.01 18.03 16.38 17.89 16.72 17.76 17.05 17.57 17.39 17.36 17.68 17.14 17.97 16.9 18.23 16.62 18.47 16.34 18.71 16 18.94 15.68 19.13 15.36 19.32 15.04 19.46 14.7 19.59 14.36 19.72 14.01 19.82 13.65 19.91 13.3 20 12.93 20.07 12.57 20.12 12.2 20.17 11.84 20.2 11.47 20.22 11.1 20.23 10.73 20.23 10.36 20.21 9.99 20.19 9.62 20.15 9.25 20.09 8.88 20.02 8.5 19.93 8.14 19.82 7.78 19.7 7.44 19.57 7.1 19.41 6.77 19.26 6.45 19.08 6.14 18.89 5.84 18.69 5.54 18.48 5.27 18.25 4.99 18.02 4.72 17.77 4.47 17.5 4.23 17.23 3.99 16.95 3.78 16.65 3.56 16.35 3.36 16.03 3.18 15.7 3 15.37 2.83 15.02 2.68 14.67 2.54 14.33 2.42 13.98 2.32 13.63 2.22 13.29 2.12 12.78 2.08 12.61Z" stroke-width="1.5" stroke-linejoin="miter"/><path d="M19.51 2.29Q21.77 2.74 22.68 3.87Q21.32 4.78 19.17 4.78Z" fill="currentColor" stroke-width=".34" stroke-linejoin="round"/><path d="M6.25 15.54C7.61 17.58 10.56 17.81 12.48 15.99" stroke-width="1.1" stroke-linecap="round"/><path d="M9.2 20.64L9.2 22.9L10.67 22.9M12.93 20.64L12.93 22.9L14.41 22.9" stroke-width="1.3" stroke-linecap="round" stroke-linejoin="round"/><circle cx="17.01" cy="3.53" r=".62" fill="currentColor" stroke="none"/>',()=>{if(current!=='top'){expandedPlanCards.clear();if(typeof extraMealOpen!=='undefined')extraMealOpen=null}/* v764 (S115): back on the weekly page every card starts collapsed */showTop=true;groceryTabActive=false,aiTabActive=false;allMealsActive=false;render()}],
   ['groups','Recipes',appIconSvg.book,()=>openMasterCategories()],
   ['all','Menu',weekCalendarArtwork,()=>{showTop=true;groceryTabActive=false,aiTabActive=false;allMealsActive=true;render()}],
   ['grocery','Groceries','<circle cx="9" cy="20" r="1"/><circle cx="19" cy="20" r="1"/><path d="M2 3h2l2.5 12h12L22 7H5"/>',()=>{showTop=true;allMealsActive=false;groceryTabActive=true,aiTabActive=false;render()}],
   ['ai','Ask AI',appIconSvg.sparkle,()=>{showTop=true;allMealsActive=false;groceryTabActive=false;aiTabActive=true;editId=null;render()}]
  ];
  document.getElementById('mealBottomNav')?.remove();const nav=document.createElement('nav');nav.id='mealBottomNav';nav.setAttribute('aria-label','Main navigation');document.body.append(nav);
  if(current==='groups'&&!recipeBulkMode&&!groupReorderState&&(meals.length||cats.some(c=>c!=='Sides'))){/* v1002 (O39): the same + as Task Planner's Quick add, on Recipes only (S318, her ask 2026-12-26 6:51 PM: not on Meals); it stays put, and lives in the bar so it steps aside whenever the bar does. On the Kitchen notes tab it adds a note (O48) */const add=document.createElement('button'),note=recipesTab()==='notes';add.type='button';add.className='iconbtn add-recipe-fab'+(note?' kitchen-note-fab':'');setIconButton(add,'add',note?'Add a note':'Add a recipe');add.onclick=note?()=>openKitchenNoteEditor(null):openAddRecipeMenu;nav.append(add)}
  if(current==='grocery'){/* v1042 (her ask 2026-12-26 5:39 PM): the same + here, for a grocery item; the page's top no longer has one */const add=document.createElement('button');add.type='button';add.className='iconbtn add-recipe-fab grocery-add-manual';setIconButton(add,'add','Add grocery item');add.onclick=()=>groceryAddItem?.();nav.append(add)}
  const order=['top','all','groups','grocery','ai'];const visibleDestinations=destinations.filter(d=>(d[0]!=='all'||weekMenuOn())&&(d[0]!=='ai'||typeof aiFeaturesOn!=='function'||aiFeaturesOn())).sort((a,b)=>order.indexOf(a[0])-order.indexOf(b[0]));
  visibleDestinations.forEach(([key,title,art,action])=>{
   const b=document.createElement('button');b.type='button';b.className='smallbtn unified-nav-fab';
   b.title=title;b.setAttribute('aria-label',title);b.dataset.destination=key;
   if(key===current){b.classList.add('current-view');b.setAttribute('aria-current','page');}
   b.innerHTML='<svg viewBox="0 0 24 24" aria-hidden="true">'+art+'</svg>';
   // v438: a dot on Ask AI when a new recipe idea is waiting.
   if(key==='ai'&&typeof aiSuggestDot==='function'&&aiSuggestDot()){const dot=document.createElement('span');dot.className='ai-suggest-dot';dot.setAttribute('aria-hidden','true');b.append(dot);b.setAttribute('aria-label',title+', new recipe idea')}
   const label=document.createElement('span');label.textContent=title;b.append(label);
   b.onclick=()=>navigateAfterSettings(()=>{grocerySearch='';action();window.scrollTo(0,0);requestAnimationFrame(()=>{window.scrollTo(0,0);document.documentElement.scrollTop=0;document.body.scrollTop=0})});nav.append(b);
  });
 }
 let groceryAddItem=null;/* v1042: what the floating + does on the Shopping List now shown */
 const expandedGrocerySources=new Set();
 function renderMasterGroceryTab(list){
  applyGroceryWeekRollover();groceryPeriod=readGroceryPeriod();if(typeof followMovedEvents==='function')followMovedEvents();/* S465 */
  const panel=document.createElement('section');panel.className='meal-plan-grocery';panel.setAttribute('aria-label','Master grocery list');
  const heading=document.createElement('h2');heading.textContent='Shopping List';/* v585: page title (the bottom-bar button stays Groceries) */
  const groceryHeader=document.createElement('div');groceryHeader.className='grocery-compact-header';groceryHeader.append(heading);groceryAddItem=()=>{if(grocerySearching()){setSearch('');updateRows()}/* so the new item shows */openManualGroceryEditor(null,updateRows)};panel.append(groceryHeader);if(typeof appendSetupGroceryNote==='function')appendSetupGroceryNote(panel);
  const weekSummary=document.createElement('button');weekSummary.type='button';weekSummary.className='grocery-week-line';weekSummary.setAttribute('aria-haspopup','dialog');/* S265: one line beside the filter and the eye; tapping it offers the weeks */let weekTip=null;if(typeof pageTip==='function'){/* v839 (O27) */const tip=groceryPicking()?pageTip('grocery-all-tip',['Tick items here to move them to a store. To shop, open the store\u2019s own tab.']):pageTip('grocery-shop-ahead-tip',['Hold an item to edit it. Tap the week to shop ahead. Hold and drag an item or a store section to move it. Pause on another item to merge them.']);weekTip=tip}const setGroceryPeriodFromBanner=next=>{try{saveGroceryPeriod(next);groceryPeriod=next;updateRows()}catch(error){showAppMessage(error.message)}};weekSummary.onclick=()=>openGroceryWeekMenu(setGroceryPeriodFromBanner);
  const byMeal=()=>localStorage.getItem('mealRotationGroceryViewV1')==='meal';/* switched in the three dots menu (S316) */
  const rows=document.createElement('div');rows.className='master-grocery-list';const pickBar=groceryPickBar(rows,updateRows);
  const expanded=expandedGrocerySources;
  /* S388: the same bar as on Recipes. It only leaves out rows that are already drawn, and a section found by name shows all its items (S364) */
  const searchLine=document.createElement('div'),search=document.createElement('input'),clearSearch=document.createElement('button');searchLine.className='groups-page-filter-row groups-search-line grocery-search-line';search.type='search';search.className='groups-page-search';search.placeholder='Search groceries';search.setAttribute('aria-label',search.placeholder);search.autocomplete='off';search.enterKeyHint='search';
  clearSearch.type='button';clearSearch.className='iconbtn groups-search-clear';setIconButton(clearSearch,'cancel','Clear search');clearSearch.addEventListener('pointerdown',e=>e.preventDefault());searchLine.append(search,clearSearch);
  const setSearch=text=>{grocerySearch=text;if(search.value!==text)search.value=text;clearSearch.hidden=!text};setSearch(grocerySearch);let drawn=[];
  const typeSearch=text=>{const was=grocerySearching();setSearch(text);if(was!==grocerySearching())updateRows();else if(was)showFound()};
  search.oninput=()=>typeSearch(search.value);clearSearch.onclick=()=>typeSearch('');search.onkeydown=e=>{if(e.key==='Enter'&&!e.isComposing){e.preventDefault();search.blur()}else if(e.key==='Escape'){e.preventDefault();typeSearch('')}};
  const rowWords=row=>[row.dataset.shopName,...(row.shopRows||[row]).map(r=>r.groceryLine?.[1].line||r.groceryManual?.text||r.groceryRestock?.name)].filter(Boolean).join(' ').toLowerCase();
  function showFound(){
   const words=grocerySearch.toLowerCase().split(/\s+/).filter(Boolean),found=grocerySearchSections(drawn,grocerySearch,row=>{const own=rowWords(row);return words.every(w=>own.includes(w))}).filter(s=>s.items.length);
   for(const s of found)s.body.replaceChildren(...s.items);rows.replaceChildren(...found.map(s=>s.section));
   if(!found.length){const none=document.createElement('p');none.className='muted groups-search-empty';none.textContent='No groceries match.';rows.append(none)}
  }
  /* S388: Filter meals is in the three dots, so a line says when some meals are left out */
  const filterLine=document.createElement('p');filterLine.className='muted groups-facet-line grocery-filter-line';
  function drawFilterLine(){
   const several=showMealPlanTabs&&mealPlans.length>1,all=new Set(),left=new Set();
   for(const {plan,entries}of groceryPeriodSchedules()){if(!several&&plan.id!==activePlanId)continue;for(const {meal}of entries){const key=groceryMealKey(plan,meal);all.add(key);if(several&&masterGroceryExcludedPlanIds.has(String(plan.id))||masterGroceryExcludedMealKeys.has(key))left.add(key)}}
   filterLine.hidden=!left.size;if(!left.size){filterLine.replaceChildren();return}
   const edit=document.createElement('button');edit.type='button';edit.className='groups-facet-edit';edit.textContent='Showing '+(all.size-left.size)+' of '+all.size+(all.size===1?' meal.':' meals.');edit.setAttribute('aria-label','Change filter: '+edit.textContent);edit.onclick=()=>filterMeals();
   const clear=document.createElement('button');clear.type='button';clear.className='text-link groups-facet-clear';clear.textContent='Clear';clear.onclick=()=>{masterGroceryExcludedPlanIds=new Set();masterGroceryExcludedMealKeys=new Set();saveMasterGroceryPlanExclusions();saveMasterGroceryMealExclusions();updateRows()};
   filterLine.replaceChildren(edit,document.createTextNode(' '),clear);
  }
  function changeCheck(item,value){withGroceryCheckSchedules(()=>{snapshot();setGroceryItemChecked(item.baseKey,item,value);localStorage.setItem('mealRotationCheckedIngredientsV1',JSON.stringify([...checkedIngredients]));updateRows()})}
  function updateRows(){
   rows.replaceChildren();{const text=document.createElement('span'),dates=groceryWeekDates(groceryPeriod);text.textContent=({current:'This week',next:'Next week',both:'Both weeks'})[groceryPeriod]||'No week selected';if(dates)text.textContent+=' \u00b7 '+dates;const chevron=document.createElement('span');chevron.className='grocery-week-chevron';chevron.innerHTML='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m6 9 6 6 6-6"/></svg>';weekSummary.replaceChildren(text,chevron);weekSummary.classList.toggle('grocery-week-other',groceryPeriod!=='current');weekSummary.setAttribute('aria-label',groceryWeekBannerText(groceryPeriod)+'. Change week')}
   const groceries=groceryAdjacentOrder(getMasterGroceryItems());
   const atStore=groceryStores().find(s=>s.id===groceryStoreView());if(!groceries.size&&!atStore){
    const msg=document.createElement('p');msg.className='muted';
    msg.textContent=groceryPeriod==='none'?'Select a week to show recipe groceries.':mealPlans.every(plan=>masterGroceryExcludedPlanIds.has(String(plan.id)))?'Select a meal plan to show groceries.':'No selected recipe groceries.';
    rows.append(msg);
   }
   const grouped=localStorage.getItem('mealRotationGroceryViewV1')==='meal',sections=new Map(),aisles=grouped?null:groceryAisleSections();let ticked=[...manualGroceryItems(),...restockGroceries()].some(item=>item.checked&&groceryInView([{text:item.text||item.name}]));
   const displayed=grouped?[...getGroceryContributions(false,groceryPeriod).reduce((map,s)=>{const key=JSON.stringify([s.occurrence,s.scheduledDate]);if(!map.has(key))map.set(key,[]);map.get(key).push(s);return map},new Map()).entries()].flatMap(([occurrence,sources])=>[...getMasterGroceryItems(sources)].map(([key,line])=>[key,{...line,section:occurrence}])):[...groceries];
   const groupedPlanCount=grouped?new Set(displayed.flatMap(([,line])=>line.contributions.map(s=>String(s.planId)))).size:0;
   /* O40: by store section a ticked item keeps its place, so the list stays in walking order */if(grouped)displayed.sort((a,b)=>Number(groceryItemChecked(b[0],b[1]))-Number(groceryItemChecked(a[0],a[1])));displayed.forEach(([key,line])=>{if(grouped&&!groceryLineInView(line))return;/* O47 */
    if(groceryItemChecked(key,line)){if(groceryLineInView(line))ticked=true;if(groceryHideChecked())return}
    let container=rows;if(grouped){if(!sections.has(line.section)){const section=document.createElement('section');section.className='grocery-meal-section';const header=document.createElement('div');header.className='grocery-meal-heading';const title=document.createElement('button'),toggle=document.createElement('button'),body=document.createElement('div'),contribution=line.contributions[0];title.type=toggle.type='button';if(contribution.extraMeal)section.classList.add('grocery-extra-section');/* v762: Other meals keep their sage tint */title.className='grocery-meal-title';title.textContent=contribution.mealName;section.dataset.mealId=String(contribution.mealId);title.onclick=()=>openGroceryRecipeSource({...contribution,ingredientToken:null});/* v576: the meal name opens the recipe at the top, not at an ingredient *//* v574: the header takes its day card's colour and shows the day (and the meal tab when several are in use) */if(contribution.day&&contribution.scheduledDate){header.classList.add('grocery-meal-heading-day');header.style.background=typeof colorForDay==='function'?colorForDay(contribution.day):'';const dayLabel=document.createElement('span');dayLabel.className='grocery-day-label';const abbr=document.createElement('b');abbr.textContent=String(contribution.day).slice(0,3).toUpperCase();const num=document.createElement('span');num.textContent=String(Number(String(contribution.scheduledDate).slice(8,10)));dayLabel.append(abbr,num);header.append(dayLabel);if(groupedPlanCount>1){const plan=mealPlans.find(p=>String(p.id)===String(contribution.planId));if(plan?.name){const tab=document.createElement('span');tab.className='grocery-meal-tab';tab.textContent=plan.name;title.prepend(tab)}}section.dataset.sortDate=contribution.scheduledDate;section.dataset.sortPlan=String(mealPlans.findIndex(p=>String(p.id)===String(contribution.planId)))}else section.dataset.sortDate='9999';toggle.className='iconbtn';toggle.setAttribute('aria-label','Ingredients for '+contribution.mealName);const disclosure=()=>{const closed=groceryShut(line.section);body.hidden=closed;setIconButton(toggle,closed?'down':'up','Ingredients for '+contribution.mealName);toggle.setAttribute('aria-expanded',String(!closed))};toggle.onclick=()=>{if(collapsedGroceryMeals.has(line.section))collapsedGroceryMeals.delete(line.section);else collapsedGroceryMeals.add(line.section);disclosure()};disclosure();header.append(title,toggle);holdToEditRecipe(header,meals.find(m=>String(m.id)===String(contribution.mealId)));section.append(header,body);sections.set(line.section,body);rows.append(section)}container=sections.get(line.section)}
    const row=document.createElement('div');row.className='master-grocery-item';row.groceryLine=[key,line];row.groceryEdit=()=>openGroceryTextEditor(line,updateRows);/* S307: hold and let go without moving, like a typed item; by store section, hold and move still drags */
    const check=document.createElement('input');check.type='checkbox';check.checked=groceryItemChecked(key,line);
    check.indeterminate=!check.checked&&line.contributions.some(source=>grocerySourceChecked(source)||groceryCheckedAmount(source)?.lo>0);
    check.setAttribute('aria-label',line.line);check.onchange=()=>changeCheck(line,check.checked);
    const details=document.createElement('span');details.className='grocery-item-details';
    const name=document.createElement('button');name.type='button';name.className='grocery-ingredient-name';
    name.textContent=line.line;
    if(grouped){/* v694 (her design): no pencil; tapping the ingredient opens the edit box */name.setAttribute('aria-label','Edit shopping wording for '+line.line);name.onclick=row.groceryEdit;bindGroceryTextPress(name,line,updateRows);details.append(name);const target=document.createElement('label');target.className='grocery-checkbox-target';target.append(check);const own=[{text:line.line,original:line.contributions[0]?.original||''}],shop=typeof shoppingLinkNode==='function'?shoppingLinkNode(line.line,updateRows,groceryLinkStore(own)):null;/* v624: store link on grouped rows too */row.append(...[target,details,groceryStoreTag(own),shop].filter(Boolean));container.append(row);return}
    const source=document.createElement('span');source.className='grocery-recipe-source';
    const occurrences=groceryOccurrenceGroups(line);
    for(const parts of occurrences){const contribution=parts[0];
     const detail=document.createElement('span');detail.className='grocery-contribution';
     if(occurrences.length>1){const cb=document.createElement('input');cb.type='checkbox';cb.checked=parts.every(x=>grocerySourceChecked(x));cb.indeterminate=!cb.checked&&parts.some(x=>grocerySourceChecked(x)||groceryCheckedAmount(x)?.lo>0);cb.setAttribute('aria-label','Check '+contribution.mealName);cb.onchange=()=>changeCheck({contributions:parts,baseKey:contribution.baseKey,checkKeys:parts.flatMap(x=>x.checkKeys||[])},cb.checked);detail.append(cb)}
     const link=document.createElement('button');link.type='button';link.className='grocery-recipe-link';link.dataset.mealId=String(contribution.mealId);link.dataset.planId=contribution.planId;link.dataset.day=contribution.day;link.dataset.grocerySourceId=contribution.id;link.textContent=contribution.mealName+(typeof scaleBadgeText==='function'&&scaleBadgeText(contribution.multiplier)?' '+scaleBadgeText(contribution.multiplier):'');
     link.onclick=()=>openGroceryRecipeSource(contribution);holdToEditRecipe(link,meals.find(m=>String(m.id)===String(contribution.mealId)));/* S344 */detail.append(link);source.append(detail);
    }
    const expandedKey=groceryTextKey(line);source.hidden=!expanded.has(expandedKey);
    /* v681 (her design): no chevron; tapping the name opens the recipe links and the edit pencil */
    function disclosure(){name.setAttribute('aria-expanded',String(!source.hidden))}
    name.onclick=()=>{source.hidden=!source.hidden;if(source.hidden)expanded.delete(expandedKey);else expanded.add(expandedKey);disclosure()};disclosure();
    if(occurrences.length>1){const count=document.createElement('span');count.className='muted grocery-source-count';count.textContent=' ('+occurrences.length+')';name.append(count)}
    details.append(name,source);
    const pencil=document.createElement('button');pencil.type='button';pencil.className='iconbtn grocery-contribution-edit grocery-item-edit grocery-source-edit';setIconButton(pencil,'rename','Edit shopping wording for '+line.line);pencil.onclick=()=>openGroceryTextEditor(line,updateRows);pencil.hidden=source.hidden;{const toggle=name.onclick;name.onclick=()=>{toggle();pencil.hidden=source.hidden}}
    const target=document.createElement('label');target.className='grocery-checkbox-target';target.append(check);const shop=typeof shoppingLinkNode==='function'?shoppingLinkNode(line.line,updateRows,groceryLinkStore([{text:line.line,original:line.contributions[0]?.original||''}])):null;const actions=document.createElement('span');actions.className='grocery-row-actions';actions.append(...[shop,pencil].filter(Boolean));row.replaceChildren(target,details,actions);row.groceryShowSource=()=>{source.hidden=pencil.hidden=false;name.onclick=null;name.removeAttribute('aria-expanded')};aisles.add(row,line.line,line.contributions[0]?.original);
   });
   if(grouped)[...rows.querySelectorAll(':scope>.grocery-meal-section')].sort((x,y)=>String(x.dataset.sortDate).localeCompare(String(y.dataset.sortDate))||Number(x.dataset.sortPlan||0)-Number(y.dataset.sortPlan||0)).forEach(section=>rows.append(section));/* v574: sections follow the week, Breakfast before Lunch before Dinner */
   appendSpiceMixNotices(rows,updateRows);appendCookNotices(rows,updateRows);/* O62 */
   if(typeof appendEventNotices==='function')appendEventNotices(rows,updateRows);/* S245: above everything else */
   appendManualGroceries(rows,updateRows,aisles);appendRestockGroceries(rows,updateRows);/* S254 */
   if(atStore&&!rows.querySelector('.master-grocery-item')){const msg=document.createElement('p');msg.className='muted grocery-store-empty';msg.textContent=ticked?'Everything on your '+atStore.name+' list is ticked.':'Nothing on your '+atStore.name+' list.';rows.append(msg)}
   pickBar.show();
   const hideSwitch=panel.querySelector('.grocery-hide-checked');if(hideSwitch)hideSwitch.hidden=!ticked;/* S285 (her tester, 2026-12-25): S384: the Hide checked switch (an eye before) shows only while something is ticked, so a tap always does something and hidden items can always come back */
   drawFilterLine();rows.classList.toggle('grocery-searching',grocerySearching());
   if(grocerySearching()){drawn=[...rows.querySelectorAll(':scope>.grocery-fold,:scope>.grocery-meal-section')].map(section=>{const body=section.lastElementChild;return {section,body,title:section.querySelector('.grocery-fold-name,.grocery-meal-title').textContent,items:[...body.children]}});showFound()}
  }
  const filterMeals=()=>{
   saveActiveMealPlan();
   const overlay=document.createElement('div');overlay.className='grocery-meal-dialog-overlay';
   overlay.style.cssText='position:fixed;inset:0;background:#0008;z-index:10020;display:flex;align-items:center;justify-content:center;padding:16px';
   const box=document.createElement('div');box.setAttribute('role','dialog');box.setAttribute('aria-modal','true');box.setAttribute('aria-label','Filter meals');
   box.style.cssText='background:#fff;color:#222;border-radius:14px;padding:18px;max-width:520px;width:100%;max-height:82vh;display:flex;flex-direction:column;box-shadow:0 8px 30px #0004';
   const title=document.createElement('h3');title.textContent='Meals to include in your weekly shopping list';title.style.margin='0 0 6px';box.append(title);
   const hint=document.createElement('p');hint.textContent='';hint.hidden=true;hint.style.cssText='font-size:14px;color:#666;margin:0 0 12px';box.append(hint);
   const body=document.createElement('div');body.style.cssText='overflow-y:auto;min-height:0;flex:1';
   const excludedPlans=new Set(masterGroceryExcludedPlanIds),excludedMeals=new Set(masterGroceryExcludedMealKeys);
   const weeks=document.createElement('fieldset');weeks.className='grocery-filter-weeks';const legend=document.createElement('legend');legend.textContent='Weeks';weeks.append(legend);const weekChecks={};
   for(const [value,text]of [['current','This week'],['next','Next week']]){const label=document.createElement('label'),check=document.createElement('input');check.type='checkbox';check.checked=groceryPeriod===value||groceryPeriod==='both';weekChecks[value]=check;label.append(check,document.createTextNode(text));weeks.append(label);check.onchange=()=>{const previous=groceryPeriod,next=weekChecks.current.checked?(weekChecks.next.checked?'both':'current'):(weekChecks.next.checked?'next':'none');try{saveGroceryPeriod(next);groceryPeriod=next;updateRows();renderMealChoices()}catch(error){weekChecks.current.checked=previous==='current'||previous==='both';weekChecks.next.checked=previous==='next'||previous==='both';showAppMessage(error.message)}}}
   const mealsHeading=document.createElement('h4');mealsHeading.textContent='Meals';box.append(weeks,mealsHeading);
   function renderMealChoices(){body.replaceChildren();const schedules=groceryPeriodSchedules();
   for(const plan of (showMealPlanTabs&&mealPlans.length>1?mealPlans:mealPlans.filter(p=>p.id===activePlanId))){
    const section=document.createElement('section');section.style.cssText='border-top:1px solid #ddd;padding:12px 0';
    const header=document.createElement('label');header.style.cssText='display:flex;align-items:center;gap:10px;font-weight:700;margin-bottom:8px';
    const planCheck=document.createElement('input');planCheck.type='checkbox';planCheck.checked=!excludedPlans.has(String(plan.id));planCheck.style.cssText='width:20px;height:20px';
    header.append(planCheck,document.createTextNode(plan.name));if(showMealPlanTabs&&mealPlans.length>1)section.append(header);
    const entries=new Map();for(const source of schedules.filter(source=>source.plan.id===plan.id))for(const entry of source.entries){entries.set(String(entry.meal.id),entry.meal)}
    const mealChecks=[];
    for(const meal of entries.values()){
     const label=document.createElement('label');label.style.cssText='display:flex;align-items:center;gap:10px;padding:7px 0;align-items:flex-start';
     const cb=document.createElement('input');cb.type='checkbox';cb.style.cssText='width:20px;height:20px;flex:0 0 20px';
     const key=groceryMealKey(plan,meal);cb.checked=!excludedMeals.has(key);cb.disabled=(showMealPlanTabs&&mealPlans.length>1)&&!planCheck.checked;
     cb.onchange=()=>{if(cb.checked)excludedMeals.delete(key);else excludedMeals.add(key)};
     mealChecks.push(cb);label.append(cb,document.createTextNode(meal.name));section.append(label);
    }
    if(!entries.size){const empty=document.createElement('p');empty.textContent=appPlansMeals()?'No meals in rotation':'No meals planned';empty.className='muted';empty.style.margin='6px 0 6px 22px';section.append(empty)}
    planCheck.onchange=()=>{if(planCheck.checked)excludedPlans.delete(String(plan.id));else excludedPlans.add(String(plan.id));mealChecks.forEach(cb=>cb.disabled=!planCheck.checked)};
    body.append(section);
   }
   }renderMealChoices();
   box.append(body);
   const footer=document.createElement('div');footer.style.cssText='display:flex;align-items:center;justify-content:center;gap:18px;padding-top:12px';
   const save=document.createElement('button');save.type='button';setIconButton(save,'save','Save meal selections');
   save.onclick=()=>{masterGroceryExcludedPlanIds=excludedPlans;masterGroceryExcludedMealKeys=excludedMeals;saveMasterGroceryPlanExclusions();saveMasterGroceryMealExclusions();overlay.remove();updateRows()};
   const cancel=document.createElement('button');cancel.type='button';setIconButton(cancel,'cancel','Cancel');cancel.onclick=()=>overlay.remove();
   footer.append(save,cancel);box.append(footer);overlay.append(box);overlay.addEventListener('click',e=>{if(e.target===overlay)overlay.remove()});document.body.append(overlay);
  };
  const toolbar=list.querySelector(':scope > .top-controls');
  const icons=document.createElement('div');icons.className='grocery-header-icons';const titleActions=document.createElement('div');titleActions.className='grocery-title-actions';/* S384 (her pictures 2026-12-28): Hide checked sits in the title row; the filter and the three dots are on the week's row */if(toolbar){groceryHeader.append(...toolbar.children);toolbar.remove()}/* S290: Collapse all closes every section; Expand all opens them, and once all are open it opens the recipe names, as before */const foldKeys=()=>[...rows.querySelectorAll('.grocery-fold')].map(x=>x.dataset.foldKey),expandAll=expand=>{const keys=foldKeys(),namesToo=!expand||keys.every(key=>!collapsedGroceryMeals.has(key));for(const key of keys)if(expand)collapsedGroceryMeals.delete(key);else collapsedGroceryMeals.add(key);if(byMeal()){for(const source of getGroceryContributions(false,groceryPeriod)){const key=JSON.stringify([source.occurrence,source.scheduledDate]);if(expand)collapsedGroceryMeals.delete(key);else collapsedGroceryMeals.add(key)}for(const key of eventGrocerySections(()=>{}).keys())if(expand)collapsedGroceryMeals.delete(key);else collapsedGroceryMeals.add(key)}else if(namesToo)for(const line of getMasterGroceryItems().values()){const key=groceryTextKey(line);if(expand)expandedGrocerySources.add(key);else expandedGrocerySources.delete(key)}if(!byMeal()&&namesToo)for(const row of rows.querySelectorAll('.grocery-merged'))if(expand)expandedGrocerySources.add(row.dataset.mergeKey);else expandedGrocerySources.delete(row.dataset.mergeKey);updateRows()};const expandState=()=>{const keys=foldKeys();let total=keys.length,open=keys.filter(key=>!collapsedGroceryMeals.has(key)).length;const allClosed=open===0;if(byMeal()){for(const source of getGroceryContributions(false,groceryPeriod)){total++;if(!collapsedGroceryMeals.has(JSON.stringify([source.occurrence,source.scheduledDate])))open++}for(const key of eventGrocerySections(()=>{}).keys()){total++;if(!collapsedGroceryMeals.has(key))open++}}else for(const line of getMasterGroceryItems().values()){total++;if(expandedGrocerySources.has(groceryTextKey(line)))open++}if(!byMeal())for(const row of rows.querySelectorAll('.grocery-merged')){total++;if(expandedGrocerySources.has(row.dataset.mergeKey))open++}return{allOpen:!total||open===total,allClosed:!total||(byMeal()?open===0:allClosed)}};const moreGroceries=document.createElement('button');moreGroceries.type='button';moreGroceries.className='iconbtn';setIconButton(moreGroceries,'more','More grocery options');moreGroceries.onclick=()=>openGroceryMoreMenu(expandAll,expandState,filterMeals);titleActions.append(moreGroceries);/* v1042 (her ask 2026-12-26): the + floats, see addFloatingViewButtons *//* v864 (her note 2026-12-19 12:48 PM, a busy row): Show tips moved into the ⋯ menu, Import a list into the + pop-up */icons.append(weekSummary,titleActions);panel.append(icons);const storeTabs=groceryStoreTabs(()=>renderList({readOnly:true}));if(storeTabs)panel.append(storeTabs);panel.append(searchLine,filterLine);if(weekTip)panel.append(weekTip);
  panel.append(rows,pickBar.bar);list.append(panel);updateRows();installShoppingListDragging(rows,updateRows);
 }
 function toggleMasterGroceryTab(){
  if(!showTop){showTop=true;setMasterCategoriesView(false);}
  groceryTabActive=!groceryTabActive,aiTabActive=false;groceryTabOpen=groceryTabActive;if(groceryTabActive)allMealsActive=false;
  editId=null;renderList();
 }
let mealKbBaseline=0,mealKbShrunk=false;/* v736 (S63): Android's Back button hides the keyboard but leaves the field focused, which kept the bottom bar hidden */
function updateMealNavigationKeyboard(e){
 const vv=window.visualViewport;if(vv){mealKbBaseline=Math.max(mealKbBaseline,window.innerHeight,vv.height);if(vv.height<mealKbBaseline*.8){mealKbShrunk=true;kbTrackView();kbPreSpacer()}else if(mealKbShrunk&&e?.type==='resize'){mealKbShrunk=false;kbKeepView();const a=document.activeElement;if(a?.matches?.('textarea,input:not([type=checkbox]):not([type=radio]):not([type=button])'))a.blur()}}
 const target=document.activeElement,editing=target?.matches('textarea,input:not([type=checkbox]):not([type=radio]):not([type=button]),[contenteditable=true]');
 document.body.classList.toggle('meal-keyboard-open',!!editing||!!(window.visualViewport&&window.visualViewport.height<window.innerHeight*.75));
}
// v739 (F1): closing the keyboard near the bottom of a short page made the page jump down (the browser shortened the scroll).
// Keep the same view: a bottom spacer makes up the difference and shrinks away as she scrolls up.
/* v1047 (S320): a keyboard opened in a window over the page (Edit recipe, a delete note) pushed that window up, not the page: that push doesn't count */
let kbViewTop=null,kbOverPage=false;const kbSpacer=document.createElement('div');kbSpacer.className='keyboard-return-spacer';kbSpacer.setAttribute('aria-hidden','true');
function kbTrackView(){const vv=window.visualViewport;if(!vv||!mealKbBaseline||vv.height>=mealKbBaseline*.8)return;if(document.querySelector('#recipeViewer,.editor,[role=dialog]')){kbOverPage=true;return}kbViewTop=scrollY+(kbOverPage?0:vv.offsetTop||0)}
/* v741 (G1): the spacer goes in while the keyboard is still open, so closing it never lets the browser shorten the scroll (that made the page blink) */
function kbPreSpacer(){const vv=window.visualViewport;if(!vv||!mealKbBaseline||document.querySelector('#recipeViewer,.editor,[role=dialog]'))return;const need=Math.ceil(mealKbBaseline-vv.height);if(need>0&&(!kbSpacer.isConnected||kbSpacer.offsetHeight<need)){kbSpacer.style.height=need+'px';if(!kbSpacer.isConnected)document.body.append(kbSpacer)}}
function kbKeepView(){const top=kbViewTop;kbViewTop=null;kbOverPage=false;if(top==null||document.querySelector('#recipeViewer,.editor,[role=dialog]'))return;requestAnimationFrame(()=>requestAnimationFrame(()=>{if(Math.abs(scrollY-top)<4){kbSpacerFit();return}kbSpacer.remove();const max=document.documentElement.scrollHeight-innerHeight;if(top>max+1){kbSpacer.style.height=Math.ceil(top-max)+'px';document.body.append(kbSpacer)}scrollTo({top,behavior:'instant'})}))}
function kbSpacerFit(){if(!kbSpacer.isConnected||mealKbShrunk)return;const h=kbSpacer.offsetHeight,need=Math.max(0,Math.ceil(scrollY+innerHeight-(document.documentElement.scrollHeight-h)));if(need<h){if(need)kbSpacer.style.height=need+'px';else kbSpacer.remove()}}
addEventListener('scroll',()=>{kbTrackView();kbSpacerFit()},{passive:true});window.visualViewport?.addEventListener('scroll',kbTrackView);
document.addEventListener('focusin',updateMealNavigationKeyboard);document.addEventListener('focusout',()=>requestAnimationFrame(updateMealNavigationKeyboard));window.visualViewport?.addEventListener('resize',updateMealNavigationKeyboard);
// v668 MASTER GROCERY LIST (her design 2026-12-09): one list of every ingredient across all recipes. Each item is on (goes on the
// shopping list when a meal uses it) or off (always on hand). Defaults follow the existing staple rules; her flips change every
// recipe's saved grocery choices (one Undo step). Recipes with no saved choices simply follow the list, so resuming or scheduling a
// paused meal no longer opens the grocery pop-up. Stored in mealRotationIngredientMasterV1 = {version:1,items:{key:{on,label,isNew?}}}.
const INGREDIENT_MASTER_KEY='mealRotationIngredientMasterV1';
let ingredientMasterCache={raw:undefined,value:null};const ingredientMasterKeyCache=new Map();
function readIngredientMaster(){let raw=null;try{raw=localStorage.getItem(INGREDIENT_MASTER_KEY)}catch(e){}if(raw===ingredientMasterCache.raw)return ingredientMasterCache.value;let value=null;try{const parsed=raw?JSON.parse(raw):null;if(parsed&&parsed.version===1&&parsed.items&&typeof parsed.items==='object'&&!Array.isArray(parsed.items))value=parsed}catch(e){}ingredientMasterCache={raw,value};return value}
function saveIngredientMaster(value){/* O2/O12: a save that does not name the combine/split records keeps them */if(value&&!Object.hasOwn(value,'merge')){const old=readIngredientMaster();if(old&&old.merge)value={...value,merge:old.merge}}/* O40: and the order of her store */if(value&&!Object.hasOwn(value,'shop')){const old=readIngredientMaster();if(old&&old.shop)value={...value,shop:old.shop}}/* S230: and the section names she gave */if(value&&!Object.hasOwn(value,'catNames')){const old=readIngredientMaster();if(old&&old.catNames)value={...value,catNames:old.catNames}}const raw=JSON.stringify(value);localStorage.setItem(INGREDIENT_MASTER_KEY,raw);ingredientMasterCache={raw,value}}
function ingredientMasterActive(){return !!readIngredientMaster()}
// Item name: amounts, units, sizes and prep words go; 'minced' + 'garlic' is always minced garlic (her rule), and fresh garlic is its own item.
const INGREDIENT_MASTER_DROP=/\b(?:fresh(?:ly)?|chopped|finely|thinly|roughly|coarsely|large|small|medium|extra[- ]virgin|packed|heaping|peeled|softened|melted|room temperature|to taste|divided|optional|plus more|for (?:serving|garnish(?:ing)?|topping|rolling|dusting|frying|brushing|greasing|the pan)|minced|lightly|firmly|opened|very)\b/g;
// v673 (her ingredient lines, 3,467 lines): headings, written numbers, "X or Y noun", juice/zest of citrus, typos, mid-line amounts.
const INGREDIENT_MASTER_UNITS='cups?|c|tbsps?|tbs|tablespoons?|tsps?|teaspoons?|t(?!\\s*bone)|lbs?|ib|pounds?|oz|ounces?|kg|kilos?|g|gr|grams?|ml|l|liters?|litres?|pints?|quarts?|gallons?|cans?|jars?|bottles?|cartons?|containers?|packages?|pkgs?|pkg|bags?|boxes|box|sleeves?|sheets?|strips?|racks?|scoops?|bunch(?:es)?|heads?|bulbs?|cloves?(?=\\s+(?:of\\s+)?(?:fresh\\s+)?garlic)|pods?|stalks?|stems?|sprigs?|leaves|pinch(?:es)?|dash(?:es)?|splash|sprinkle|squeeze|handfuls?|slices?|pieces?|piece|sticks?|blocks?|envelopes?|packets?|cubes?|batch(?:es)?|parts?|inch(?:es)?|fingernail|dozens?|x';
const INGREDIENT_MASTER_LEAD=new RegExp('^(?:[\\d\\s\\/.,&~%\\u2013\\u2014-]+|(?:'+INGREDIENT_MASTER_UNITS+'|of|a|an|about|approximately|approx|roughly|around|and|or|to|plus|additional|extra(?![- ]virgin)|more|count|enough|each|drizzle|one|two|three|four|five|six|eight|ten|twelve|half|quarter|big|small|generous|tiny|lots|some|few|ish|so|by|size|sized|medium|large)\\b\\.?\\s*)');
const INGREDIENT_MASTER_TYPOS={tumeric:'turmeric',jalapefio:'jalapeno',juic:'juice',sod:'soda',heaving:'heavy',ozsharp:'sharp',chilli:'chili',spriggs:'sprigs',springs:'sprigs',socks:'stalks'};
const INGREDIENT_MASTER_OR_WORDS=/^(?:red|green|yellow|white|orange|purple|black|brown|dark|light|golden|kosher|sea|palm|vidalia|flank|sirloin|russet|gold|sharp|mild|hot|sweet|desiccated|sweetened|unsweetened|corn|beef|chicken|pork|turkey|baby|fresh|jasmine|basmati|low|reduced|frozen|canned)$/;
const INGREDIENT_MASTER_LONE_ADJ=/^(?:cooked|sweetened|unsweetened|unsalted|salted|frozen|desiccated|whole|ground|light|dark|white|sharp|sliced|shredded|dried|raw|kosher|organic|dairy free|soy free|gluten free|fresh)$/;
function ingredientMasterLabel(line){
 const raw=String(line??'').trim();if(!raw||raw.length>160)return '';
 if(typeof syncIngredientHeading==='function'&&syncIngredientHeading(raw))return '';if(typeof groceryNonIngredientLine==='function'&&groceryNonIngredientLine(raw))return '';if(/:\s*$/.test(raw))return '';
 /* headings written in the list: '*Korean marinades', 'SAUCE 1', 'RICE &amp; SEASONING', 'Boil' */
 if(/^\s*\*/.test(raw)||/^[^a-z]*[A-Z]{3,}[^a-z]*$/.test(raw)||/^(?:boil|combine|cool|proof|finish|mix|bake|rest|assemble|serve|dough|salad|chunks|toppings?|garnish(?:es)?|optional)\s*\*?$/i.test(raw))return '';
 /* web text (&nbsp;, a box or bullet before the amount, ½ written as 1⁄2) and accents (Ají = Aji) */
 let t=raw.normalize('NFKC').normalize('NFD').replace(/[̀-ͯ]/g,'').replace(/&(?:nbsp|#160);?/gi,' ').replace(/&amp;?/gi,'&').replace(/&#?[a-z0-9]+;/gi,' ').replace(/⁄/g,'/').toLowerCase().replace(/[*_#]+/g,' ').replace(/^[^a-z0-9¼-¾⅐-⅞]+/,'');
 if(/\bminced\b/.test(t)&&/\bgarlic\b/.test(t))return 'minced garlic';
 t=t.replace(/^[a-z][a-z ]{0,30}:\s*(?=\S)/,'');/* 'Optional: 1 tsp ...', 'Top with: banana' */
 const citrus=t.match(/^(?:[\d\s\/]+)?(?:(?:the\s+)?(?:juice|zest|wedges?)(?:\s+and\s+(?:juice|zest))?\s+(?:of|from)\b|(?:generous\s+)?squeeze\s+of\b)[^a-z]*(?:(?:one|two|half|a|an|small|large|medium|whole|fresh|to|\d+)[\s\/]+)*(lemon|lime|orange|grapefruit)/);if(citrus)return citrus[1];
 t=t.replace(/\(([^()]*)\)\s+(?=garlic)/g,' ').replace(/\bcloves\b(?!\s+(?:of\s+)?(?:fresh\s+)?garlic)/g,'zzcloves')/* the spice */.replace(/\d+\s*%/g,' ').replace(/\b[a-z]+-sized\b/g,' ');
 /* 'kosher or sea salt' -> kosher salt, 'flank or sirloin steak' -> flank steak */
 t=t.replace(/(^|[^a-z])([a-z]+(?: [a-z]+)?) or ([a-z-]+)((?: [a-z-]+){1,2})(?=\s*(?:$|[,(]))/,(m,pre,a,b,rest)=>!INGREDIENT_MASTER_OR_WORDS.test(a.split(' ').pop())||a.split(' ').pop()===rest.trim().split(' ').pop()?m:pre+a+rest);
 const clean=s=>{for(let before;before!==s;){before=s;s=s.replace(INGREDIENT_MASTER_LEAD,'').trim()}/* '125 g or 1 cup flour' */s=(typeof shoppingSearchName==='function'?shoppingSearchName(s.replace(/\bhalf(?: and |-and-| & )half\b/g,'halfnhalf')):s).toLowerCase().replace(INGREDIENT_MASTER_DROP,' ').replace(/[^a-z0-9&'\s\/.%–—~-]+/g,' ').replace(/\s+/g,' ').trim();for(let before;before!==s;){before=s;s=s.replace(INGREDIENT_MASTER_LEAD,'').trim()}return s};
 let s=clean(t);if(INGREDIENT_MASTER_LONE_ADJ.test(s.replace(/-/g,' '))){const alt=/ or ([a-z][a-z -]+)/.exec(t);s=clean(alt&&!t.includes(',')?alt[1]:t.replace(/,/,' '))}
 s=s.replace(/[\/.+–—~-]+/g,' ').replace(/\s+\d.*$/,'').replace(/\s+/g,' ').trim().split(' ').map(w=>INGREDIENT_MASTER_TYPOS[w]??w).filter(Boolean).join(' ');
 s=s.replace(/^all purpose$/,'all purpose flour').replace(/\s+(?:to|for|on top|use|pressed into|dissolved?|cut in(?:to)?|bone in|skin on|with seeds|trimmed from|in their juices?)\b.*$/,'').replace(/\s+(?:cut|sliced|diced|chopped|shredded|grated|thawed|drained|cored|trimmed|halved|quartered|cubed|rinsed)(?:\s+(?:very|into|in|thin|thick|small|large|pieces?|chunks|halves|wedges|rings|strips|cubes|bite|sized)\b.*)?$/,'').replace(/\s+(?:thin|thick)$/,'');
 for(let before;before!==s;){before=s;s=s.replace(/\s+(?:or|and|&|plus|more|in|with|stalks|sprigs)$/,'').trim()}
 s=s.replace(/\b(basil|cilantro|mint|parsley|spinach|thyme|oregano|sage|dill|tarragon|rosemary|coriander|shiso)\s+leaves?$/,'$1').replace(/\bbay leaves$/,'bay leaf').replace(/^(?:whole\s+|cloves?\s+(?:of\s+)?)?garlic(?:\s+(?:cloves?|bulbs?|heads?))?$/,'garlic').replace(/^olive olive$/,'olive oil').replace(/^(?:ribs?|stocks?|stalks?)\s+(celery)$/,'$1').replace(/\s+(?:stalks?|sprigs?|heads?|bulbs?)$/,'').trim();
 s=s.replace(/\bhalfnhalf\b/g,'half and half');s=s.replace(/\bzzcloves\b/g,'cloves').replace(/^(?:whole\s+)?garlic\s+cloves$/,'garlic');return /[a-z]{2,}/.test(s)?s:'';
}
function ingredientMasterSingular(word){if(/^(?:molasses|hummus|asparagus|couscous|swiss|grits|lemongrass|bass|watercress)$/.test(word)||word.length<4)return word;if(/ies$/.test(word))return word.slice(0,-3)+'y';if(/(?:ch|sh|x|ss|[^aeiou]o)es$/.test(word))return word.slice(0,-2);if(/[^su]s$/.test(word))return word.slice(0,-1);return word}
function ingredientMasterKeyFromLabel(label){const words=label.split(' ');words[words.length-1]=ingredientMasterSingular(words[words.length-1]);return words.join(' ')}
function ingredientMasterKey(line){const cacheKey=String(line??'');if(ingredientMasterKeyCache.has(cacheKey))return ingredientMasterKeyCache.get(cacheKey);const label=ingredientMasterLabel(line),key=label?ingredientMasterKeyFromLabel(label):'';if(ingredientMasterKeyCache.size>20000)ingredientMasterKeyCache.clear();ingredientMasterKeyCache.set(cacheKey,key);return key}
function ingredientMasterDisplayName(key,label){const text=key==='garlic'?'garlic cloves':label||key;return text.charAt(0).toUpperCase()+text.slice(1)}
// O2 + O12 (her design 2026-12-19 4:04-4:11 PM): Combine and Split items of the master grocery list. store.merge holds
// aliases {key: the item it was combined into}, wordings {recipe wording: the item it was moved to}, splits {key: {parts, item,
// created}} and moves {key: {from, wordings, created}}. Recipes never change; a line goes on the shopping list when any item it
// belongs to is on, and lines with a combined wording join the combined item by themselves. Each change is one Undo step.
function ingredientMasterMergeOf(store){const m=store&&store.merge&&typeof store.merge==='object'&&!Array.isArray(store.merge)?store.merge:{},obj=v=>v&&typeof v==='object'&&!Array.isArray(v)?v:{};return {aliases:obj(m.aliases),wordings:obj(m.wordings),splits:obj(m.splits),moves:obj(m.moves)}}
function ingredientMasterWording(line){let s=String(line??'').normalize('NFKC').toLowerCase().replace(/&(?:nbsp|#160);?/gi,' ').replace(/⁄/g,'/').replace(/[*_#]+/g,' ').replace(/^[^a-z0-9¼-¾⅐-⅞]+/,'');for(let before;before!==s;){before=s;s=s.replace(INGREDIENT_MASTER_LEAD,'').trim()}return s.replace(/\s+/g,' ').replace(/[\s,;:.]+$/,'')}
function ingredientMasterAliasOf(merge,key){for(let i=0;i<30&&typeof merge.aliases[key]==='string'&&merge.aliases[key]&&merge.aliases[key]!==key;i++)key=merge.aliases[key];return key}
function ingredientMasterResolve(merge,key,depth=0){key=ingredientMasterAliasOf(merge,key);const split=merge.splits[key];if(split&&Array.isArray(split.parts)&&split.parts.length&&depth<6)return [...new Set(split.parts.flatMap(part=>ingredientMasterResolve(merge,part,depth+1)))];return [key]}
function ingredientMasterKeys(line,store=readIngredientMaster()){const raw=ingredientMasterKey(line);if(!raw)return [];if(!store||!store.merge)return [raw];const merge=ingredientMasterMergeOf(store),moved=Object.keys(merge.wordings).length?merge.wordings[ingredientMasterWording(line)]:null;return ingredientMasterResolve(merge,typeof moved==='string'&&moved?moved:raw)}
function ingredientMasterLineOnIn(store,line){const keys=ingredientMasterKeys(line,store);if(!keys.length)return false;const raw=ingredientMasterKey(line);return keys.some(key=>{const item=store?.items?.[key];return item?item.on===true:ingredientMasterDefaultOn(key,key===raw?ingredientMasterLabel(line):key)})}
function ingredientMasterItemName(store,key){const item=store?.items?.[key];return item&&typeof item.name==='string'&&item.name.trim()?item.name.trim():ingredientMasterDisplayName(key,item?.label)}
function ingredientMasterNameKey(name){/* a typed name is taken as written (no words dropped); a name already on the list joins that item */const text=String(name||'').normalize('NFKC').trim().toLowerCase().replace(/\s+/g,' ');return text?ingredientMasterKeyFromLabel(text):''}
/* the item a shopping line adds up under when it belongs to one combined item (Q4: same units add into one line) */
function ingredientMasterCombinedKey(line,store=readIngredientMaster()){if(!store||!store.merge)return '';const keys=ingredientMasterKeys(line,store);return keys.length===1&&store.items?.[keys[0]]?.combine?keys[0]:''}
/* 'Cheddar and mozzarella cheese' -> Cheddar cheese, Mozzarella cheese; null when the name is not two ingredients */
function ingredientMasterSplitGuess(name){const text=String(name||'').trim(),parts=text.split(/\s*(?:,?\s+and\/or\s+|,?\s+and\s+or\s+|,?\s+and\s+|\s*&\s*|\s+or\s+|\s+plus\s+|\s+with\s+)\s*/i).map(s=>s.trim()).filter(Boolean);if(parts.length!==2)return null;let [a,b]=parts;const words=b.split(' '),last=words[words.length-1];if(!a.includes(' ')&&words.length>1&&/^(?:cheeses?|sauces?|oils?|flours?|beans?|peppers?|seeds?|juices?|vinegars?|sugars?|broth|stock|rice|onions?|leaves|powders?|extracts?|chil(?:e|i|ie)s?)$/i.test(last))a+=' '+last;const cap=s=>s.charAt(0).toUpperCase()+s.slice(1);return [cap(a),cap(b)]}
function ingredientMasterClone(store){return {items:JSON.parse(JSON.stringify(store.items||{})),merge:JSON.parse(JSON.stringify(ingredientMasterMergeOf(store)))}}
function ingredientMasterCombine(store,keys,target,name,on){const {items,merge}=ingredientMasterClone(store),before=JSON.parse(JSON.stringify(items[target]||{on,label:target})),members={};for(const key of keys){if(key===target)continue;members[key]=JSON.parse(JSON.stringify(items[key]||{on:false,label:key}));delete items[key];merge.aliases[key]=target}items[target]={...before,on,set:true,mine:true,combine:{members,before}};delete items[target].isNew;if(name)items[target].name=name;return {...store,items,merge}}
function ingredientMasterSeparate(store,key){const {items,merge}=ingredientMasterClone(store),item=items[key];if(!item?.combine)return null;for(const [member,old]of Object.entries(item.combine.members||{})){items[member]=old;if(merge.aliases[member]===key)delete merge.aliases[member]}if(item.combine.before&&typeof item.combine.before==='object')items[key]=item.combine.before;else{items[key]={...item};delete items[key].combine}return {...store,items,merge}}
function ingredientMasterSplitTwo(store,key,parts){const {items,merge}=ingredientMasterClone(store),keys=[],created=[];for(const part of parts){const own=ingredientMasterNameKey(part.name),target=ingredientMasterAliasOf(merge,own);if(items[target])items[target]={...items[target],on:part.on,set:true,mine:true};else{items[target]={on:part.on,label:part.name.trim().toLowerCase(),name:part.name.trim(),set:true,mine:true};created.push(target)}keys.push(own)}merge.splits[key]={parts:keys,item:JSON.parse(JSON.stringify(items[key]||{on:false,label:key})),created};delete items[key];return {...store,items,merge}}
function ingredientMasterJoin(store,from){const {items,merge}=ingredientMasterClone(store),split=merge.splits[from];if(!split)return null;const aimed=new Set(Object.values(merge.aliases));for(const key of split.created||[])if(!items[key]?.combine&&!aimed.has(key)&&!merge.moves[key])delete items[key];items[from]=split.item||{on:false,label:from};delete merge.splits[from];return {...store,items,merge}}
function ingredientMasterMoveWordings(store,from,wordings,name,on){const {items,merge}=ingredientMasterClone(store),target=ingredientMasterAliasOf(merge,ingredientMasterNameKey(name));let created=false;if(items[target])items[target]={...items[target],on,set:true,mine:true};else{items[target]={on,label:name.trim().toLowerCase(),name:name.trim(),set:true,mine:true};created=true}for(const w of wordings)merge.wordings[w]=target;const prev=merge.moves[target];merge.moves[target]={from:prev?.from||from,wordings:[...new Set([...(prev?.wordings||[]),...wordings])],created:prev?prev.created===true:created};return {...store,items,merge}}
function ingredientMasterUnmove(store,key){const {items,merge}=ingredientMasterClone(store),move=merge.moves[key];if(!move)return null;for(const w of move.wordings||[])if(merge.wordings[w]===key)delete merge.wordings[w];const aimed=new Set(Object.values(merge.aliases));if(move.created&&!items[key]?.combine&&!aimed.has(key))delete items[key];delete merge.moves[key];return {...store,items,merge}}
/* the small note under a combined or split row, and what its undo arrow does */
function ingredientMasterRowNote(store,key){const item=store?.items?.[key],merge=ingredientMasterMergeOf(store);if(item?.combine){const n=Object.keys(item.combine.members||{}).length+1;return {kind:'combine',text:'Combined from '+n+' items'}}
 for(const [from,split]of Object.entries(merge.splits))if(Array.isArray(split?.parts)&&split.parts.some(part=>ingredientMasterResolve(merge,part).includes(key))){const name=split.item&&typeof split.item.name==='string'&&split.item.name.trim()?split.item.name.trim():ingredientMasterDisplayName(from,split.item?.label);return {kind:'split',from,name,text:'Split from '+name}}
 const move=merge.moves[key];if(move){const from=ingredientMasterResolve(merge,move.from)[0]||move.from,name=ingredientMasterItemName(store,from);return {kind:'move',from,name,text:'Split from '+name}}return null}
function ingredientMasterUndoNote(store,key,note){return note.kind==='combine'?ingredientMasterSeparate(store,key):note.kind==='split'?ingredientMasterJoin(store,note.from):ingredientMasterUnmove(store,key)}
// v674 categories (her request 17:13): store-aisle groups so the master list can be reviewed a header at a time.
/* S230: a section's name: hers when she renamed it (store.catNames, kept with the list and in backups), else the default */
function ingredientMasterCatTitle(store,id,base){const own=store&&store.catNames&&store.catNames[id];return typeof own==='string'&&own.trim()?own:base}
const INGREDIENT_MASTER_CATEGORIES=[['produce','Produce'],['meat','Meat & seafood'],['dairy','Dairy & eggs'],['frozen','Frozen'],['pantry','Pantry'],['sauces','Sauces & condiments'],['drinks','Drinks & alcohol'],['spices','Spices & seasonings'],['baking','Baking'],['oils','Oils & vinegars'],['other','Other']];
function ingredientMasterCategory(key,label=''){
 const k=' '+String(key||'')+' | '+String(label||'')+' ',has=re=>re.test(k);
 if(has(/ frozen | ice cream | tater tots | ice | ice cubes | cool whip /))return 'frozen';
 /* checked first: words that would otherwise land in the wrong aisle */
 for(const [re,cat]of [[/ shaving cream | washing soda | dish soap | borax | glue | hydrogen peroxide | contact lens | skewers? /,'other'],[/ vinegar /,'oils'],[/ goat cheese | chevre /,'dairy'],[/ tuna steaks? /,'meat'],[/ cut green beans | beans? (?!sprouts?)| sun ?dried tomatoes | coconut flakes | bouillon | broth | stock | soup | ravioli | tortellini | cream of (?!tartar)| roasted red peppers | mushroom powder | pomegranate powder /,'pantry'],[/ dehydrated onion | dry ginger | dry mustard | pepper ?corns? | flakes | crushed red pepper | (?:black|white|ground|cracked|cayenne|garlic|lemon|mixed) pepper | salt (?:&|and) pepper |^ pepper \| /,'spices'],[/ green beans | butter lettuce | cauliflower rice | burdock | cloves garlic | bell peppers? | red peppers? | green peppers? | scotch bonnet /,'produce'],[/ coffee | matcha | espresso | dr pepper | apple cider /,'drinks'],[/ paste | maraschino /,'sauces'],[/ sprouted wheat | cinnamon rolls /,'baking']])if(re.test(k))return cat;
 if(has(/ (?:lemon|lime|orange|grapefruit) juice | (?:lemon|lime|orange|grapefruit) zest /))return 'produce';
 if(has(/ (?:dried|ground|crushed red|cracked) (?!beef|pork|chicken|turkey|lamb|meat|sausage|cranberr|elderberr|red beans|beans|wakame|whole wheat)| powder | seasoning(?! mix)| salt | salt$| peppercorns? | flakes | (?:cumin|paprika|turmeric|cinnamon|nutmeg|cayenne|cardamom|allspice|star anise|cloves|bay leaf|garam masala|sumac|msg|sazon|adobo|asafoetida|saffron|marjoram|gochugaru|achiote|curry|fennel seed|cumin seeds|coriander seeds?|mustard seeds?|rub|five spice) /)&&!has(/ (?:protein|cocoa|espresso|baking|matcha|mushroom|rice|pomegranate) powder | baking /))return 'spices';
 if(has(/ salt /)&&!has(/ salted butter /))return 'spices';
 if(has(/ flour | sugar | baking (?:soda|powder) | yeast | corn ?starch | starch | vanilla | extract | cocoa | chocolate chips | chocolate | cream of tartar | sweetener | xylitol | cake mix | brownie mix | pudding | food coloring | sprinkles | icing | starter | levain | leaven | sponge | psyllium | graham crackers | unbleached all purpose | whole wheat | marshmallows? /))return 'baking';
 if(has(/ oil | oil spray | cooking spray | vinegar | lard | schmaltz | shortening | ghee /)&&!has(/ chili oil | chili pepper oil | garlic oil /))return 'oils';
 if(has(/ broth | stock | bouillon | consomme | soup | gravy mix | soup mix | dressing mix | seasoning mix | stuffing mix /))return 'pantry';
 if(has(/ wine | beer | vodka | gin | tequila | rum | cognac | brandy | champagne | prosecco | liqueur | cointreau | triple sec | citronge | vermouth | sherry | grenadine | soda | club soda | dr pepper | coca cola | sprite | coffee | espresso | tea | matcha | juice | juice cocktail | simple syrup | bitters | coconut water /))return 'drinks';
 if(has(/ sauce | ketchup | mustard | mayo | mayonnaise | aminos | sriracha | worcestershire | hoisin | gochujang | doenjang | miso | paste | salsa | dressing | honey | maple syrup | syrup | jam | jelly | chutney | relish | pickles? | pickled | capers | olives | glaze | marinade | chili crisp | chili oil | chili pepper oil | tahini | peanut butter | almond butter | apple butter | sunbutter | nut butter | liquid smoke | brine | mirin | dashi | pepperoncini | sofrito | horseradish | pico de gallo | agave | molasses | chili paste | fried garlic | garlic oil | fried onions /))return 'sauces';
 if(has(/ chips | pretzels? | popcorn | bagels? | coconut milk | coconut cream | evaporated milk | condensed milk | canned | cans? | rice | pasta | noodles | macaroni | spaghetti | penne | fettuccine | linguine | rigatoni | orzo | shells | lasagna | ramen | vermicelli | quinoa | oats | cereal | granola | beans | lentils | chickpeas | gandules | crackers | breadcrumbs | panko | tortillas | bread | buns | rolls | pita | biscuit | puff pastry | phyllo | dough | nuts | almonds | walnuts | pecans | cashews | peanuts | pine nuts | pepitas | seeds | flax(?:seed)? | chia | raisins | craisins | dried cranberries | dates | coconut flakes | shredded coconut | tuna | artichoke hearts | water | waters | jasmine | bomba | brown gravy | applesauce | cookies | oreo | flaked coconut | elderberry | nut & seed mix | tofu | sun dried tomatoes | sundried tomatoes | crushed tomato | diced tomato | tomato sauce | tomato paste | tomatoes in their juices | fire roasted | ro tel | green chiles | bisquick | pancake mix | protein powder | collagen | nutritional yeast | seaweed | nori | water chestnuts | masa harina | tater /))return 'pantry';
 if(has(/ chicken | beef | pork | turkey | lamb | bacon | ham | sausage | kielbasa | pancetta | steak | ribs? | brisket | roast | chuck | sirloin | tenderloin | ribeye | prime rib | flank | shrimp | fish | salmon | tilapia | cod | snapper | crab | clams | scallops | liver | livers | drumsticks | wings | thighs | breasts? | patties | meatballs | bones | feet | necks | carnitas | pernil | burdock /))return 'meat';
 if(has(/ milk | cheese | cheddar | mozzarella | parmesan | feta | cotija | ricotta | brie | gouda | provolone | gruyere | queso | chevre | colby | monterey jack | cream | sour cream | half and half | buttermilk | yogurt | yoghurt | butter | buttery | eggs? | egg whites | egg yolks? | creme fraiche /)&&!has(/ egg noodles /))return 'dairy';
 if(has(/ onions? | garlic | shallots? | scallions? | ginger | galangal | lemongrass | lemons? | limes? | oranges? | grapefruit | apples? | bananas? | berries | strawberries | blueberries | raspberries | cranberries | avocados? | tomato(?:es)? | tomatillos | potato(?:es)? | yams? | carrots? | celery | cucumbers? | zucchinis? | squash | peppers? | jalapenos? | serranos? | poblanos? | chiles? | chilis? | chilies | lettuce | cabbage | spinach | kale | arugula | broccoli | cauliflower | mushrooms? | asparagus | green beans | bok choy | sprouts | radish | daikon | beets? | kiwi | mangos? | pineapple | pears? | peach(?:es)? | cherries | pomegranate | watermelon | melon | grapes | cilantro | parsley | basil | mint | dill | thyme | rosemary | sage | chives | oregano | tarragon | coriander | shiso | perilla | leaves | leaf | herbs | corn | peas | artichokes | edamame | eggplant | fennel | leeks? | okra | plantains? | jicama | coleslaw | salad | greens | produce | fruit /))return 'produce';
 return 'other';
}
function ingredientMasterRecipes(){return (typeof meals!=='undefined'?meals:[]).filter(m=>m&&!m.temporaryMeal&&!m._scheduledEditorDraft&&Array.isArray(m.ingredients))}
// Every item used by the recipes: key -> {label, recipes (distinct recipe count)}.
function ingredientMasterScan(){const store=readIngredientMaster(),found=new Map();for(const meal of ingredientMasterRecipes()){const id=typeof sharedRecipeIdentity==='function'?sharedRecipeIdentity(meal):String(meal.id);for(const line of meal.ingredients){const raw=ingredientMasterKey(line);if(!raw)continue;/* O2/O12: combined and split items */for(const key of ingredientMasterKeys(line,store)){let item=found.get(key);if(!item){item={label:key===raw?ingredientMasterLabel(line):store?.items?.[key]?.label||key,recipes:new Set(),lines:new Map()};found.set(key,item)}item.recipes.add(id);const w=ingredientMasterWording(line);if(w&&!item.lines.has(w))item.lines.set(w,String(line))}}}return found}
/* v674: Spices & seasonings, Baking and Oils & vinegars start off (her choice); flips she saved are marked set:true */
/* v675 (her 18:14): everyday spices start off; less common ones start on so they reach the shopping list */
const INGREDIENT_MASTER_COMMON_SPICES=/\bsalt\b|\b(?:black|white|ground|cracked|mixed)\s+pepper|peppercorns?|^pepper$|pepper corns|garlic powder|onion powder|garlic pepper|\bpaprika\b|\bcumin\b|^(?:mild\s+|red\s+)?chil[ie] powder|cayenne|red pepper|pepper flakes|chili flakes|cinnamon|nutmeg|ginger|turmeric|^(?:dried\s+)?(?:oregano|basil|thyme|rosemary|parsley(?: flakes)?|dill(?: weed)?|sage|marjoram|italian seasoning)$|italian seasoning|bay leaf|^(?:whole\s+|ground\s+)?cloves$|curry powder|mustard|dried onion|dehydrated onion|seasoning salt|seasoned salt/;
const INGREDIENT_MASTER_COMMON_BAKING=/^(?:(?:white |unbleached |all purpose |bread |whole wheat |self rising |protein )*(?:all purpose |bread )?flour|all purpose flour|unbleached all purpose(?: flour)?|white all purpose flour|white bread flour|whole wheat(?: bread)? flour|ground whole wheat|self rising flour|protein bread flour|(?:white |granulated |fine granulated |brown |light brown |dark brown |powdered )?sugar|baking (?:soda|powder)|corn ?starch|(?:pure )?vanilla(?: extract)?|(?:active dry )?yeast|cocoa(?: powder)?|unsweetened cocoa powder|(?:ripe |mature |active |fed active |unfed |active and bubbly |whole wheat )?(?:sourdough )?starter(?: discard)?|(?:ripe )?levain|leaven|overnight sponge)$/;
const INGREDIENT_MASTER_COMMON_OILS=/^(?:(?:extra virgin |good quality |light )?olive oil(?: spray)?|vegetable oil|canola oil|neutral oil|cooking oil(?: spray)?|oil(?: spray)?|cooking spray|non stick cooking spray|avocado oil|coconut oil|(?:distilled )?white vinegar|vinegar|(?:raw )?apple cider vinegar|balsamic vinegar|red wine vinegar|rice vinegar|sesame(?: seed)? oil|toasted sesame oil)$/;
function ingredientMasterDefaultOn(key,label,recipeCount=0){const cat=ingredientMasterCategory(key,label);if(cat==='spices'){const text=String(label||key);return /sichuan|thai chili flakes|margarita salt|smoked salt|johnny/.test(text)||!INGREDIENT_MASTER_COMMON_SPICES.test(text)}/* v678 (her 18:38): Baking and Oils & vinegars follow the same rule as spices: everyday items off, less common on */if(cat==='baking')return !INGREDIENT_MASTER_COMMON_BAKING.test(String(label||key));if(cat==='oils')return !INGREDIENT_MASTER_COMMON_OILS.test(String(label||key));return ingredientMasterBaseDefaultOn(key,label,recipeCount)}
function ingredientMasterBaseDefaultOn(key,label,recipeCount=0){if(key==='minced garlic')return false;if(/\b(?:cracked|crushed red)\s+(?:black\s+)?pepper\b|^dry\s+(?:mustard|ginger|oregano|basil|thyme|rosemary|sage|parsley|dill|herbs?)\b|^(?:whole\s+|ground\s+)?cloves$/.test(label||key))return false;/* v671 */if(typeof groceryStapleLine==='function'&&groceryStapleLine(label||key))return false;const condiment=typeof GROCERY_CONDIMENTS!=='undefined'&&GROCERY_CONDIMENTS.find(c=>(label||key).includes(c));return !(condiment&&recipeCount>=3)}
function ingredientMasterLineOn(line){return ingredientMasterLineOnIn(readIngredientMaster(),line)}
// Adds items that are not on the list yet. The first build (or an empty list) adds everything quietly; later additions are marked New.
function syncIngredientMaster(){
 let store=readIngredientMaster();const scan=ingredientMasterScan();
 if(store&&store.rules!==10){/* v668 fix: rebuild items named by the first rules; an item she flipped keeps her choice */const items={};for(const [key,item]of scan)items[key]={on:ingredientMasterDefaultOn(key,item.label,item.recipes.size),label:item.label};for(const [oldKey,old]of Object.entries(store.items)){const label=old.label||oldKey,key=ingredientMasterKey(label);if(!key||!items[key])continue;/* v675: only her own saves count (mine); a flag the 5->6 rebuild guessed does not keep a spice/baking/oil item on */const offCat=['spices','baking','oils'].includes(ingredientMasterCategory(key,label)),guessed=old.set===true&&old.mine!==true&&offCat&&old.on===true,preFlags=!(store.rules>=6);if(old.mine===true||old.set===true&&!guessed||preFlags&&old.on!==ingredientMasterBaseDefaultOn(oldKey,label)){items[key].on=old.on===true;items[key].set=true;if(old.mine===true||old.set===true&&!guessed&&!preFlags)items[key].mine=true}}try{saveIngredientMaster({version:1,rules:10,items})}catch(e){}return 0}
 const fresh=!store||!Object.keys(store.items).length,items=store?{...store.items}:{};let added=0;
 for(const [key,item]of scan){if(items[key])continue;items[key]={on:ingredientMasterDefaultOn(key,item.label,item.recipes.size),label:item.label};if(!fresh){items[key].isNew=true;added++}}
 if(!store||Object.keys(items).length!==Object.keys(store.items).length){try{saveIngredientMaster({version:1,rules:10,items})}catch(e){return 0}}
 return added;
}
let ingredientMasterSyncTimer=null;
function ingredientMasterBusy(){return (typeof editId!=='undefined'&&editId!==null)||!!document.querySelector('[data-recipe-edit-draft="true"],.ingredient-master-dialog')||(typeof mealPersistence!=='undefined'&&(mealPersistence.paused||mealPersistence.recovery))}
// v668 (her choice 16:16): a recipe that already has saved grocery items picks up an added line automatically when the
// master list has it on, and a note names what was added (shopping list = what she shops from; grocery items = one recipe's).
let ingredientMasterLineSnapshot=null;
function ingredientMasterSavedChoiceGaps(){
 let saved={};try{saved=JSON.parse(localStorage.getItem('mealRotationSelectedIngredientsV1')||'{}')}catch(e){}
 const next=new Map(),added=[];let changed=false;
 for(const meal of ingredientMasterRecipes()){const lines=meal.ingredients.map(String);next.set(String(meal.id),new Set(lines.map(ingredientKey)));const before=ingredientMasterLineSnapshot?.get(String(meal.id));if(!before||meal.spiceMix)continue;
  const picks=groceryPickKeys(saved,mealLinkedCopies(meal));if(!picks.length)continue;const weeks=picks.filter(key=>groceryPickKey(key).week),chosen=new Set(grocerySelectionsForMeal(meal,saved).map(ingredientKey));
  const fresh=lines.filter(line=>!before.has(ingredientKey(line))&&(!chosen.has(ingredientKey(line))||weeks.some(key=>!saved[key].some(item=>ingredientKey(item)===ingredientKey(line)))/* S477 */)&&ingredientMasterLineOn(line));if(!fresh.length)continue;
  for(const key of picks){const list=saved[key];for(const line of fresh)if(!list.some(item=>ingredientKey(item)===ingredientKey(line)))list.push(line)}changed=true;
  if(!added.some(item=>item.id===(typeof sharedRecipeIdentity==='function'?sharedRecipeIdentity(meal):String(meal.id))))added.push({id:typeof sharedRecipeIdentity==='function'?sharedRecipeIdentity(meal):String(meal.id),meal,lines:fresh})}
 if(changed)try{localStorage.setItem('mealRotationSelectedIngredientsV1',JSON.stringify(saved))}catch(e){return []}
 ingredientMasterLineSnapshot=next;return added;
}
function ingredientMasterScheduled(meal){try{const ids=new Set(mealLinkedCopies(meal).map(copy=>String(copy.id)));return mealPlans.some(plan=>getDisplayedWeekdayMealsForPlan(plan).some(entry=>ids.has(String(entry.meal?.id))))}catch(e){return false}}
function ingredientMasterAddedText(item){const list=item.lines.length===1?item.lines[0]:item.lines.length===2?item.lines[0]+' and '+item.lines[1]:item.lines.length+' new ingredients from '+(item.meal.name||'this recipe');return ingredientMasterScheduled(item.meal)?'Added '+list+' to your shopping list.':'Added '+list+' to the grocery items for '+(item.meal.name||'this recipe')+'.'}
function scheduleIngredientMasterSync(delay=900){clearTimeout(ingredientMasterSyncTimer);ingredientMasterSyncTimer=setTimeout(()=>{if(ingredientMasterBusy()){scheduleIngredientMasterSync(2000);return}const added=syncIngredientMaster();let gaps=[];try{gaps=ingredientMasterSavedChoiceGaps()}catch(e){}if(added>0||gaps.length){showIngredientMasterNote(added,gaps);if(gaps.length&&typeof groceryTabActive!=='undefined'&&groceryTabActive&&typeof renderList==='function')renderList({readOnly:true})}},delay)}
function showIngredientMasterNote(count,gaps=[]){if(typeof aiToast!=='function')return;const parts=[];if(count>0)parts.push(count+(count===1?' new ingredient was':' new ingredients were')+' added to your master grocery list.');/* v668: only a scheduled meal gets a note */const shown=gaps.filter(item=>ingredientMasterScheduled(item.meal));for(const item of shown.slice(0,2))parts.push(ingredientMasterAddedText(item));if(shown.length>2)parts.push((shown.length-2)+' more scheduled meals got new items on your shopping list too.');if(!parts.length)return;const show=()=>aiToast(parts.join(' '),{width:'min(88vw,400px)',...(count>0?{action:{label:'Review',run:()=>openIngredientMaster({focusNew:true})}}:{})});/* v855 (S211): with a pop-up open (such as Start next week) the note waits until it closes, so it never covers the pop-up's buttons */const popupOpen=()=>[...document.querySelectorAll('[role=dialog],[role=alertdialog],[aria-modal=true]')].some(d=>d.isConnected&&d.getClientRects().length&&!d.closest('#topSettingsPanel'));if(!popupOpen()){show();return}const started=Date.now(),obs=new MutationObserver(()=>{if(Date.now()-started>600000){obs.disconnect();return}if(!popupOpen()){obs.disconnect();setTimeout(show,250)}});obs.observe(document.body,{childList:true,subtree:true,attributes:true,attributeFilter:['hidden','style','class']})}
// Turning an item on or off (or combining and splitting items) changes it in every recipe's saved choices: each line whose
// on/off changes between the two lists is added or removed. Returns the old lists of the recipes it changed.
function ingredientMasterSelectionDiff(oldStore,newStore,selections){
 const before={};
 for(const [id,list]of Object.entries(selections)){
  if(!Array.isArray(list))continue;const own=groceryPickKey(id).id,meal=meals.find(m=>String(m.id)===own);if(!meal||meal.temporaryMeal||!Array.isArray(meal.ingredients))continue;
  let next=[...list];
  for(const line of meal.ingredients){const was=ingredientMasterLineOnIn(oldStore,line),now=ingredientMasterLineOnIn(newStore,line);if(was===now)continue;const present=next.some(item=>ingredientKey(item)===ingredientKey(line));if(now&&!present)next.push(String(line));if(!now&&present)next=next.filter(item=>ingredientKey(item)!==ingredientKey(line))}
  if(JSON.stringify(next)!==JSON.stringify(list)){before[id]=list;selections[id]=next}
 }
 return before;
}
function applyIngredientMasterFlips(changes,selections,base=readIngredientMaster()){const items={...(base?.items||{})};for(const [key,on]of changes)items[key]={...(items[key]||{}),on};return ingredientMasterSelectionDiff(base,{...(base||{}),items},selections)}
/* O2/O12: saves a combine or split as one Undo step, with an Undo toast */
function commitIngredientMasterChange(next,message,afterUndo=null){
 const store=readIngredientMaster();if(!store||!next)return false;
 try{
  const before=JSON.parse(captureState());before.ingredientMasterUndo=localStorage.getItem(INGREDIENT_MASTER_KEY);
  const selections=JSON.parse(localStorage.getItem('mealRotationSelectedIngredientsV1')||'{}'),changed=ingredientMasterSelectionDiff(store,next,selections);
  before.groupUndoIngredientSelections=changed;snapshot(JSON.stringify(before));
  saveIngredientMaster(next);if(Object.keys(changed).length)localStorage.setItem('mealRotationSelectedIngredientsV1',JSON.stringify(selections));
 }catch(e){showAppMessage('The master grocery list could not be changed. '+e.message);return false}
 if(message&&typeof showServingUndoToast==='function')showServingUndoToast(message,afterUndo);
 return true;
}
function clearIngredientMasterNew(){const store=readIngredientMaster();if(!store||!Object.values(store.items).some(item=>item.isNew))return;const items={};for(const [key,item]of Object.entries(store.items)){items[key]={...item};delete items[key].isNew}try{saveIngredientMaster({version:1,rules:10,items})}catch(e){}}
/* v682: helpers for the Edit groceries pop-up master-list button */
function ingredientMasterState(line){const store=readIngredientMaster();if(!store)return null;const keys=ingredientMasterKeys(line,store).filter(key=>store.items[key]);if(!keys.length)return null;/* O12: a line split into two items is on when either is */return {key:keys[0],keys,on:keys.some(key=>store.items[key].on===true),name:keys.length===1&&(store.items[keys[0]].name||store.items[keys[0]].combine)?ingredientMasterItemName(store,keys[0]):ingredientMasterDisplayName(keys.length===1?keys[0]:'',ingredientMasterLabel(line))}}
function setIngredientMasterFromEdit(line,on,inMemorySelections){
 const store=readIngredientMaster(),keys=store?ingredientMasterKeys(line,store).filter(key=>store.items[key]):[];if(!keys.length)return false;
 try{
  const changes=new Map(keys.map(key=>[key,on])),before=JSON.parse(captureState());before.ingredientMasterUndo=localStorage.getItem(INGREDIENT_MASTER_KEY);
  const selections=JSON.parse(localStorage.getItem('mealRotationSelectedIngredientsV1')||'{}'),changed=applyIngredientMasterFlips(changes,selections);
  const items={};for(const [k,item]of Object.entries(store.items))items[k]=changes.has(k)?{...item,on,set:true,mine:true}:{...item};
  before.groupUndoIngredientSelections=Object.fromEntries(Object.entries(changed));
  snapshot(JSON.stringify(before));
  saveIngredientMaster({version:1,rules:10,items});if(Object.keys(changed).length)localStorage.setItem('mealRotationSelectedIngredientsV1',JSON.stringify(selections));
  if(inMemorySelections)applyIngredientMasterFlips(changes,inMemorySelections,store);/* keeps the open pop-up's copy in step so its Save does not undo other recipes */
  return true;
 }catch(e){if(typeof showAppMessage==='function')showAppMessage('The master grocery list could not be changed. '+e.message);return false}
}
function openIngredientMaster(options={}){
 syncIngredientMaster();let store=readIngredientMaster();if(!store){showAppMessage('The master grocery list could not be opened.');return}
 let scan=ingredientMasterScan();const staged=new Map(),current=key=>staged.has(key)?staged.get(key):store.items[key]?.on===true;
 let entries=[];const buildEntries=()=>{entries=[...scan.keys()].filter(key=>store.items[key]).map(key=>{const label=store.items[key].label||scan.get(key).label;return {key,name:ingredientMasterItemName(store,key),isNew:store.items[key].isNew===true,cat:groceryMasterSection(store,key,label),recipes:scan.get(key).recipes.size,lines:scan.get(key).lines,note:ingredientMasterRowNote(store,key)}}).sort((a,b)=>a.name.localeCompare(b.name))};buildEntries();
 /* O2 + O12 (her design 2026-12-19 4:04-4:11 PM): a Select icon at the top; picked rows get Combine (2 or more) and Split (1) */
 let selecting=false;const picked=new Set();
 const openCats=new Set(),triStores={};/* v674: categories start closed */
 const d=recipeBulkDialog('Master grocery list',null,true);d.overlay.classList.add('ingredient-master-dialog');
 const selectBtn=document.createElement('button');selectBtn.type='button';selectBtn.className='ingredient-master-select';const selectWord=document.createElement('span');selectWord.textContent='Select';selectBtn.append(selectWord);selectBtn.setAttribute('aria-label','Select items to combine or split');/* S358 (her note 2026-12-27): words, because a green check read as 'select all' */
 {const title=d.panel.querySelector(':scope > strong');if(title){const head=document.createElement('div');head.className='grocery-add-head ingredient-master-head';title.replaceWith(head);head.append(title,selectBtn)}}
 const intro=document.createElement('p');intro.className='muted ingredient-master-intro';intro.textContent='Turn on the ingredients you want on your shopping list when a scheduled meal uses them. Turn off what you always keep on hand.';
 const search=document.createElement('input');search.type='search';search.className='manual-grocery-field ingredient-master-search';search.placeholder='Search ingredients';search.setAttribute('aria-label','Search ingredients');
 const list=document.createElement('div');list.className='recipe-bulk-choice-list ingredient-master-list';
 const row=entry=>{const label=document.createElement('label');label.className='recipe-bulk-choice ingredient-master-row'+(entry.isNew?' ingredient-master-new':'');label.dataset.key=entry.key;const check=document.createElement('input');check.type='checkbox';if(selecting){label.classList.add('ingredient-master-picking');check.className='check ingredient-master-pick';check.setAttribute('aria-label','Select '+entry.name);check.checked=picked.has(entry.key);check.onchange=()=>{if(check.checked)picked.add(entry.key);else picked.delete(entry.key);for(const other of list.querySelectorAll('.ingredient-master-row'))if(other!==label&&other.dataset.key===entry.key)other.querySelector('input').checked=check.checked;syncSelect()}}else{check.setAttribute('role','switch');check.className='preference-switch';check.checked=current(entry.key);check.onchange=()=>{if(check.checked===(store.items[entry.key]?.on===true))staged.delete(entry.key);else staged.set(entry.key,check.checked);for(const other of list.querySelectorAll('.ingredient-master-row'))if(other!==label&&other.dataset.key===entry.key)other.querySelector('input').checked=check.checked;syncSave();if(!search.value.trim())renderRows()};}const text=document.createElement('span');text.className='ingredient-master-name';text.textContent=entry.name;let body=text;if(entry.note){/* her ask 4:10 PM: a small note says it was combined or split; tapping it shows the wordings */body=document.createElement('span');body.className='ingredient-master-text';const note=document.createElement('button');note.type='button';note.className='ingredient-master-note';note.textContent=entry.note.text;note.onclick=e=>{e.preventDefault();e.stopPropagation();showWordings(entry)};body.append(text,note)}label.append(check,body);if(entry.isNew){const tag=document.createElement('span');tag.className='ingredient-master-tag';tag.textContent='New';label.append(tag)}if(entry.note&&!selecting){/* and a small undo arrow at the right separates just this one, with an Undo toast */const undo=document.createElement('button');undo.type='button';undo.className='iconbtn ingredient-master-undo';const what=entry.note.kind==='combine'?'Separate '+entry.name:entry.note.kind==='split'?'Put '+entry.note.name+' back together':'Put '+entry.name+' back into '+entry.note.name;undo.title=what;undo.setAttribute('aria-label',what);undo.innerHTML='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 14 4 9l5-5"/><path d="M4 9h9a6 6 0 0 1 0 12h-2"/></svg>';undo.onclick=e=>{e.preventDefault();e.stopPropagation();undoRow(entry)};label.append(undo)}return label};
 const heading=text=>{const h=document.createElement('div');h.className='ingredient-master-heading';h.textContent=text;return h};
 const switchSvg=on=>'<svg viewBox="-1 0 34 19" width="34" height="19" aria-hidden="true"><rect x=".5" y=".5" width="31" height="18" rx="9" fill="'+(on?'#3f7a5c" stroke="#33634a':'#c4cbd1" stroke="#8c969f')+'"/><circle cx="'+(on?22.5:9.5)+'" cy="9.5" r="6.5" fill="#fff"/></svg>';
 const catHeader=(id,title,group)=>{const head=document.createElement('div');head.className='ingredient-master-cat';const open=openCats.has(id);head.setAttribute('aria-expanded',String(open));
  const onCount=group.filter(e=>current(e.key)).length;const toggle=document.createElement('button');toggle.type='button';toggle.className='ingredient-master-cat-toggle';toggle.setAttribute('aria-expanded',String(open));toggle.setAttribute('aria-label',(open?'Close ':'Open ')+title);
  const name=document.createElement('span');name.className='ingredient-master-cat-name';name.textContent=title;const count=document.createElement('span');count.className='ingredient-master-cat-count';count.textContent=onCount+' of '+group.length+' on';const text=document.createElement('span');text.className='ingredient-master-cat-text';text.append(name,count);
  const chev=document.createElement('span');chev.className='ingredient-master-cat-chevron';chev.innerHTML='<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m9 6 6 6-6 6"/></svg>';/* left-side toggle: right arrow, turns down when open */
  toggle.append(text);const chevBtn=document.createElement('button');chevBtn.type='button';chevBtn.className='ingredient-master-cat-chevbtn';chevBtn.setAttribute('aria-expanded',String(open));chevBtn.setAttribute('aria-label',(open?'Close ':'Open ')+title);chevBtn.tabIndex=-1;chevBtn.append(chev);head.dataset.cat=id;toggle.onclick=chevBtn.onclick=()=>{/* v677 (her 18:30): opening glides the section to the top; closing keeps the header in place and glides instead of jumping */
   const listTop=()=>list.getBoundingClientRect().top,find=()=>list.querySelector('.ingredient-master-cat[data-cat="'+id+'"]');
   if(open){const before=find(),y0=before?before.getBoundingClientRect().top-listTop():0,pad=list.clientHeight;list.style.paddingBottom=pad+'px';openCats.delete(id);renderRows();const h=find();if(h){const natural=Math.max(0,list.scrollHeight-pad-list.clientHeight),target=Math.max(0,Math.min(natural,list.scrollTop+(h.getBoundingClientRect().top-listTop())-Math.max(0,y0)));list.scrollTo({top:target,behavior:'smooth'})}clearTimeout(list._padTimer);list._padTimer=setTimeout(()=>{list.style.paddingBottom=''},650);return}
   openCats.add(id);renderRows();const h=find();if(h)list.scrollTo({top:list.scrollTop+h.getBoundingClientRect().top-listTop(),behavior:'smooth'})};
  const setAll=on=>{for(const e of group){if(on===(store.items[e.key]?.on===true))staged.delete(e.key);else staged.set(e.key,on)}syncSave();renderRows()};
  const triStore=(triStores[id]=triStores[id]||{v:null,after:''}),all=createTriToggle({className:'ingredient-master-cat-all',store:triStore,label:'Turn all '+title+' on or off',get:()=>group.map(e=>current(e.key)),apply:states=>{group.forEach((e,i)=>{const on=states[i];if(on===(store.items[e.key]?.on===true))staged.delete(e.key);else staged.set(e.key,on)});syncSave();renderRows()}});
  /* v674 (her 17:31-17:32): name first; the on/off pair shows only while the section is open; chevron last */const pair=document.createElement('span');pair.className='ingredient-master-cat-pair';pair.append(all);/* S230 (her ask 2026-12-20 4:43 PM): an open section's name can be renamed with the pencil before the on/off pair */const rename=document.createElement('button');rename.type='button';rename.className='ingredient-master-cat-rename';rename.title='Edit '+title;rename.setAttribute('aria-label','Edit '+title);rename.innerHTML='<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'+appIconSvg.rename+'</svg>';holdToEdit(head,()=>openGrocerySection(id,reload));rename.onclick=()=>{openGrocerySection(id,reload)/* S303, S304: the same window as Store sections */};pair.prepend(rename);head.append(chevBtn,toggle);if(open&&!selecting)head.append(pair);return head};/* v674 (her 17:32): arrow, name, then the on/off pair at the far right while open */
 const renderRows=()=>{const q=search.value.trim().toLowerCase(),keep=list.scrollTop;list.replaceChildren();const fresh=q?[]:entries.filter(e=>e.isNew);if(fresh.length){list.append(heading('New'));fresh.forEach(e=>list.append(row(e)))}
  /* v674: store-aisle categories; closed headers with a count and an on/off pair; a search shows the matches under each category */
  const sections=groceryShopSections(store).map(([id,base,own])=>({id,own,title:ingredientMasterCatTitle(store,id,base),items:entries.filter(e=>e.cat===id&&!fresh.includes(e))}));
  for(const {id,own,title,items:group}of grocerySearchSections(sections,q,e=>e.name.toLowerCase().includes(q))){if(!group.length&&(!own||q||selecting))continue;if(q){list.append(heading(title));group.forEach(e=>list.append(row(e)));continue}list.append(catHeader(id,title,group));if(openCats.has(id)){const box=document.createElement('div');box.className='ingredient-master-cat-items';group.forEach(e=>box.append(row(e)));if(!group.length){const none=document.createElement('p');none.className='muted ingredient-master-empty';none.textContent='Tap the pencil to choose what goes here.';box.append(none)}list.append(box)}}if(!q&&!selecting)list.append(grocerySectionAdd(id=>{reload();if(id)list.querySelector('.ingredient-master-cat[data-cat="'+id+'"]')?.scrollIntoView({block:'nearest'})}));
  if(!entries.length||!list.children.length){const empty=document.createElement('p');empty.className='muted ingredient-master-empty';empty.textContent=entries.length?'No ingredients match.':'Your recipes have no ingredients yet.';list.append(empty)}if(typeof decoratePreferenceSwitches==='function')decoratePreferenceSwitches(list);list.scrollTop=keep};
 search.oninput=renderRows;
 const ok=document.createElement('button'),no=document.createElement('button');ok.type=no.type='button';ok.className='example-groups-add ingredient-master-save';setIconButton(ok,'save','Save master grocery list');setIconButton(no,'cancel','Cancel');
 const syncSave=()=>{ok.disabled=false;ok.setAttribute('aria-label',staged.size?'Save master grocery list':'Close master grocery list')};/* v675 (her 18:08): the check always works; with no changes it just closes */
 const finish=()=>{clearIngredientMasterNew();d.close()};
 no.onclick=()=>d.close();/* v675 (her 18:09): X keeps new items under New for a later review; the check accepts them */
 ok.onclick=()=>{
  if(!staged.size){finish();return}
  try{
   const before=JSON.parse(captureState());before.ingredientMasterUndo=localStorage.getItem(INGREDIENT_MASTER_KEY);
   const selections=JSON.parse(localStorage.getItem('mealRotationSelectedIngredientsV1')||'{}'),changedSelections=applyIngredientMasterFlips(staged,selections);
   const items={};for(const [key,item]of Object.entries(store.items)){items[key]={...item,on:staged.has(key)?staged.get(key):item.on,...(staged.has(key)?{set:true,mine:true}:{})};delete items[key].isNew}
   before.groupUndoIngredientSelections=Object.fromEntries(Object.entries(changedSelections).map(([id,list])=>[id,list]));
   snapshot(JSON.stringify(before));
   saveIngredientMaster({version:1,rules:10,items});if(Object.keys(changedSelections).length)localStorage.setItem('mealRotationSelectedIngredientsV1',JSON.stringify(selections));
  }catch(e){showAppMessage('The master grocery list could not be saved. '+e.message);return}
  d.close();if(typeof renderList==='function'&&typeof groceryTabActive!=='undefined'&&groceryTabActive)renderList({readOnly:true});else if(options.fromSettings&&typeof renderList==='function')renderList();/* opened from Settings: a full render would hide the open Settings panel; closing Settings renders */else if(typeof render==='function')render();
 };
 /* closing by back or tapping outside works like X: new items stay New */
 const actions=document.createElement('div');actions.className='meal-unified-actions ingredient-master-actions';actions.append(ok,no);
 /* O2/O12: the selection bar (same pill as Meal Groups' Select), the Combine and Split pop-ups, and the row undo arrow */
 const reload=()=>{store=readIngredientMaster()||store;scan=ingredientMasterScan();buildEntries();for(const [key,on]of [...staged])if(!store.items[key]||on===(store.items[key].on===true))staged.delete(key);for(const key of [...picked])if(!store.items[key])picked.delete(key);if(d.overlay.isConnected){renderRows();syncSave();if(selecting)syncSelect()}if(typeof renderList==='function'&&typeof groceryTabActive!=='undefined'&&groceryTabActive)renderList({readOnly:true})};
 const selbar=document.createElement('div');selbar.className='ingredient-master-selbar';selbar.hidden=true;const selCount=document.createElement('span');selCount.className='ingredient-master-selcount';selCount.setAttribute('role','status');
 const selAction=(label,svg,run)=>{const b=document.createElement('button');b.type='button';b.className='ingredient-master-selaction';b.setAttribute('aria-label',label);b.innerHTML='<svg viewBox="0 0 24 24" aria-hidden="true">'+svg+'</svg><span>'+label+'</span>';b.onclick=run;return b};
 const combineBtn=selAction('Combine','<path d="m8 6 4-4 4 4"/><path d="M12 2v10.3a4 4 0 0 1-1.17 2.87L4 22"/><path d="m20 22-5-5"/>',()=>openCombine()),splitBtn=selAction('Split','<path d="M16 3h5v5"/><path d="M8 3H3v5"/><path d="M12 22v-8.3a4 4 0 0 0-1.17-2.87L3 3"/><path d="m15 9 6-6"/>',()=>openSplit());
 selbar.append(combineBtn,splitBtn);/* S357 (her ask 2026-12-27): the button at the top that started picking also ends it, so no X here *//* her note 8:05 PM (cramped): the count moved to the title */
 const titleEl=d.panel.querySelector('.ingredient-master-head > strong');const syncSelect=()=>{selCount.textContent=picked.size+' selected';if(titleEl)titleEl.textContent=selecting?selCount.textContent:'Master grocery list';combineBtn.disabled=picked.size<2;splitBtn.disabled=picked.size!==1};
 let selMark=null;const setSelecting=on=>{if(on&&!selMark){/* Back leaves Select first: its own history step, added by the tap (never pushed back inside a Back) */selMark=document.createElement('span');selMark.hidden=true;d.panel.append(selMark);trackGroupPopup(selMark,()=>setSelecting(false),true)}else if(!on&&selMark){const mark=selMark;selMark=null;mark.remove()}selecting=on;picked.clear();selectWord.textContent=on?'Done':'Select';selectBtn.classList.toggle('is-on',on);selectBtn.setAttribute('aria-label',on?'Done selecting':'Select items to combine or split');actions.hidden=on;selbar.hidden=!on;d.overlay.classList.toggle('ingredient-master-selecting',on);if(titleEl){if(on)titleEl.setAttribute('role','status');else titleEl.removeAttribute('role')}syncSelect();renderRows()};
 selectBtn.onclick=()=>setSelecting(!selecting);
 d.layer.guard=fromHistory=>{if(selecting&&fromHistory!==true){setSelecting(false);return false}return true};/* a tap outside leaves Select first */
 const popActions=(pd,run)=>{const yes=document.createElement('button'),cancel=document.createElement('button');yes.type=cancel.type='button';yes.className='example-groups-add ingredient-master-save';setIconButton(yes,'save','Save');setIconButton(cancel,'cancel','Cancel');cancel.onclick=()=>pd.close();yes.onclick=run;const bar=document.createElement('div');bar.className='meal-unified-actions ingredient-master-actions';bar.append(yes,cancel);return bar};
 const switchRow=on=>{const label=document.createElement('label');label.className='recipe-bulk-choice ingredient-master-switch-row';const cb=document.createElement('input');cb.type='checkbox';cb.setAttribute('role','switch');cb.className='preference-switch';cb.checked=on;const text=document.createElement('span');text.textContent='Turn on in master list';label.append(cb,text);return {label,cb}};
 const nameRow=(value,on,aria)=>{const label=document.createElement('label');label.className='recipe-bulk-choice ingredient-master-name-row';const cb=document.createElement('input');cb.type='checkbox';cb.setAttribute('role','switch');cb.className='preference-switch';cb.checked=on;cb.setAttribute('aria-label','Turn on in master list');const input=document.createElement('input');input.type='text';input.className='manual-grocery-field ingredient-master-name-field';input.value=value;input.setAttribute('aria-label',aria);input.placeholder='Name';label.append(cb,input);return {label,cb,input}};
 const errorLine=()=>{const p=document.createElement('p');p.className='ingredient-master-error';p.setAttribute('role','alert');p.hidden=true;queueMicrotask(()=>{const panel=p.closest('.ingredient-master-pop > div');if(panel)for(const type of ['input','change'])panel.addEventListener(type,e=>{if(type==='change'&&e.target.type==='text')return;/* S232: a text box's change comes on blur, the press of Cancel or Save: hiding the note then moved the buttons away from the finger */p.hidden=true})});return p};const fail=(p,text,focus)=>{p.textContent=text;p.hidden=false;focus?.focus()};
 const takenBy=(key,skip)=>{const found=ingredientMasterAliasOf(ingredientMasterMergeOf(store),key);return store.items[found]&&!skip.includes(found)&&scan.has(found)?entries.find(e=>e.key===found):null};
 const finishPop=(pd,next,message,keys)=>{for(const key of keys)staged.delete(key);pd.close(false,true);if(commitIngredientMasterChange(next,message,reload)){picked.clear();reload()}/* S225 (her note 2026-12-19 7:10 PM): Select stays on for the next clean-up */};
 const openCombine=()=>{const picks=entries.filter(e=>picked.has(e.key)).sort((a,b)=>b.recipes-a.recipes||a.name.localeCompare(b.name));if(picks.length<2)return;
  const pd=recipeBulkDialog('Combine items',null,true);pd.overlay.classList.add('ingredient-master-pop');let choice=picks[0].key;
  const names=document.createElement('div');names.className='recipe-bulk-choice-list ingredient-master-pop-list';
  for(const e of picks){const l=document.createElement('label');l.className='recipe-bulk-choice';const r=document.createElement('input');r.type='radio';r.name='ingredient-master-combine-name';r.checked=choice===e.key;r.onchange=()=>{if(r.checked)choice=e.key};const s=document.createElement('span');s.textContent=e.name;l.append(r,s);names.append(l)}
  const own=document.createElement('label');own.className='recipe-bulk-choice ingredient-master-own';const ownRadio=document.createElement('input');ownRadio.type='radio';ownRadio.name='ingredient-master-combine-name';ownRadio.setAttribute('aria-label','Type a name');const typed=document.createElement('input');typed.type='text';typed.className='manual-grocery-field';typed.placeholder='Type a name';typed.setAttribute('aria-label','Type a name');ownRadio.onchange=()=>{if(ownRadio.checked){choice='';typed.focus()}};typed.onfocus=()=>{ownRadio.checked=true;choice=''};typed.onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();run()}};own.append(ownRadio,typed);names.append(own);
  const sw=switchRow(picks.some(e=>current(e.key))),err=errorLine();
  const run=()=>{const name=choice?'':typed.value.trim();if(!choice&&!name){fail(err,'Type a name, or pick one of the names.',typed);return}const keys=picks.map(e=>e.key);let target=choice||picks[0].key;if(name){const own=ingredientMasterAliasOf(ingredientMasterMergeOf(store),ingredientMasterNameKey(name));if(keys.includes(own))target=own;else{const other=takenBy(own,keys);if(other){fail(err,other.name+' is already on the list. Select it too to combine them.',typed);return}}}
   finishPop(pd,ingredientMasterCombine(store,keys,target,name,sw.cb.checked),'Combined into '+(name||picks.find(e=>e.key===target).name)+'.',keys)};
  pd.panel.append(heading('Name'),names,sw.label,err,popActions(pd,run));decoratePreferenceSwitches(pd.panel)};
 const openSplit=()=>{const entry=entries.find(e=>picked.has(e.key));if(!entry)return;const guess=ingredientMasterSplitGuess(entry.name),wordings=[...entry.lines.keys()];
  if(!guess&&wordings.length<2){showAppMessage('Your recipes write '+entry.name+' only one way, so there is nothing to split.');return}
  const pd=recipeBulkDialog('Split item',null,true);pd.overlay.classList.add('ingredient-master-pop');const what=document.createElement('p');what.className='ingredient-master-pop-name';what.textContent=entry.name;const err=errorLine();
  const onFor=name=>{const key=ingredientMasterAliasOf(ingredientMasterMergeOf(store),ingredientMasterNameKey(name));return store.items[key]&&key!==entry.key?store.items[key].on===true:current(entry.key)};
  if(guess){/* O12 (her answer 4:08 PM): two names, each with its own switch; the recipe line stays as written */const rows=guess.map((name,i)=>nameRow(name,onFor(name),(i?'Second':'First')+' item name'));
   const run=()=>{const parts=rows.map(r=>({name:r.input.value.trim(),on:r.cb.checked}));const empty=rows.find(r=>!r.input.value.trim());if(empty){fail(err,'Give both items a name.',empty.input);return}const merge=ingredientMasterMergeOf(store),keys=parts.map(p=>ingredientMasterAliasOf(merge,ingredientMasterNameKey(p.name)));if(keys[0]===keys[1]){fail(err,'Give the two items different names.',rows[1].input);return}const same=keys.findIndex(k=>k===entry.key);if(same>=0){fail(err,'Use a name that is different from '+entry.name+'.',rows[same].input);return}
    finishPop(pd,ingredientMasterSplitTwo(store,entry.key,parts),'Split into '+parts[0].name+' and '+parts[1].name+'.',[entry.key,...keys])};
   for(const r of rows)r.input.onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();run()}};
   pd.panel.append(what,...rows.map(r=>r.label),err,popActions(pd,run))}
  else{/* O12 (her answer 4:09 PM): pick the recipe wordings that move to a new item */const box=document.createElement('div');box.className='recipe-bulk-choice-list ingredient-master-pop-list';const chosen=new Set();
   for(const w of wordings){const l=document.createElement('label');l.className='recipe-bulk-choice';const c=document.createElement('input');c.type='checkbox';c.className='check';c.onchange=()=>{if(c.checked)chosen.add(w);else chosen.delete(w)};const s=document.createElement('span');s.textContent=w.charAt(0).toUpperCase()+w.slice(1);l.append(c,s);box.append(l)}
   const target=nameRow('',current(entry.key),'New item name');target.input.placeholder='New item name';
   const run=()=>{if(!chosen.size){fail(err,'Select the wordings to move.');return}if(chosen.size===wordings.length){fail(err,'Leave at least one wording in '+entry.name+'.');return}const name=target.input.value.trim();if(!name){fail(err,'Give the new item a name.',target.input);return}const key=ingredientMasterAliasOf(ingredientMasterMergeOf(store),ingredientMasterNameKey(name));if(key===entry.key){fail(err,'Use a name that is different from '+entry.name+'.',target.input);return}
    finishPop(pd,ingredientMasterMoveWordings(store,entry.key,[...chosen],name,target.cb.checked),'Moved to '+name+'.',[entry.key,key])};
   target.input.onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();run()}};
   pd.panel.append(what,heading('Move to a new item'),box,target.label,err,popActions(pd,run))}
  decoratePreferenceSwitches(pd.panel)};
 const undoRow=entry=>{const note=entry.note,next=note?ingredientMasterUndoNote(store,entry.key,note):null;if(!next)return;const message=note.kind==='combine'?'Separated '+entry.name+'.':note.kind==='split'?'Put '+note.name+' back together.':'Put '+entry.name+' back into '+note.name+'.';const involved=[entry.key,...(note.kind==='combine'?Object.keys(store.items[entry.key]?.combine?.members||{}):note.from?[note.from]:[])];for(const key of involved)staged.delete(key);if(commitIngredientMasterChange(next,message,reload))reload()};
 const showWordings=entry=>{const pd=recipeBulkDialog(entry.name,null,true);pd.overlay.classList.add('ingredient-master-pop');const what=document.createElement('p');what.className='ingredient-master-pop-name';const members=entry.note?.kind==='combine'?Object.entries(store.items[entry.key].combine.members||{}).map(([key,item])=>item&&typeof item.name==='string'&&item.name.trim()?item.name.trim():ingredientMasterDisplayName(key,item?.label)):[];const before=store.items[entry.key]?.combine?.before;if(members.length)members.unshift(before&&typeof before.name==='string'&&before.name.trim()?before.name.trim():ingredientMasterDisplayName(entry.key,before?.label));what.textContent=members.length?'Combined from '+members.join(', ')+'.':entry.note?entry.note.text+'.':'';
  const box=document.createElement('div');box.className='ingredient-master-wordings';for(const w of entry.lines.keys()){const li=document.createElement('div');li.className='ingredient-master-wording';li.textContent=w.charAt(0).toUpperCase()+w.slice(1);box.append(li)}
  const close=document.createElement('button');close.type='button';setIconButton(close,'cancel','Close');close.onclick=()=>pd.close();const bar=document.createElement('div');bar.className='meal-unified-actions ingredient-master-actions ingredient-master-actions-one';bar.append(close);
  pd.panel.append(what,heading('Recipe wordings'),box,bar)};

 d.panel.append(intro,search,list,actions,selbar);dismissibleTip(d.panel,intro,'master-list-intro');{const restore=d.panel.querySelector(':scope > .tip-restore'),head=d.panel.querySelector(':scope > .ingredient-master-head');if(restore&&head)head.insertBefore(restore,selectBtn)}/* O2: the tips (i) sits in the title row, left of Select *//* v676: temporary ingredient-lines download removed (names cleaned) */renderRows();syncSave();
 if(options.focusNew)list.querySelector('.ingredient-master-new')?.scrollIntoView({block:'nearest'});
}
