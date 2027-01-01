/* O62 (Elisabeth 2026-12-31): freezer meals and spice mixes across Smorgas Board and Smorgas Chored.
   1. Recipes > three dots > Find freezer meals: looks through the saved recipes on the phone (no AI) for what freezes well, in three kinds. A ticked one gets the tag
      Freezer-friendly and short freezer steps (meal.freezerNotes, plain text, above Notes; meal.freezerLine, the few words shown under its name in Smorgas Chored).
   2. Smorgas Chored's 'Make freezer meals' or 'Make spice mixes' task lets the person choose from them. This app writes 'sharedHandoffV1:freezerAndMixes'
      {app:'meal-rotation',version:1,writtenAt,shopDay,meals:[{id,ids,name,on,line,kept,prep,total}],mixes:[{id,ids,name,on,line,state,kept,prep,total}],ticks:[{turn,id,done,at}]}.
      kept:false = only there because it is picked (no longer tagged); state 'low', 'new' (not made yet) or 'ok'; shopDay a weekday, or '' for the first day of the week;
      prep and total the recipe's minutes, null when it has none (O64: Smorgas Chored's task takes the prep times).
   3. Smorgas Chored writes 'sharedHandoffV1:cookPicks' {app:'task-planner',version:1,writtenAt,turns:[{id,kind:'meals'|'mixes',date,picks:[{id,done,at}]}]}: the
      Shopping List offers their ingredients, a recipe opened from the task has 'Mark as made in Smorgas Chored' under its steps, and a finished mix counts as Made it here.
      The latest tap in either app wins.
   Storage times and safety words only from FoodSafety.gov and university extension pages (docs/handoff/03, FREEZER MEALS). Never guess one.
   After a change here: python3 scripts/copy_freezer.py copies it into meal-rotation-test.html. */
const FREEZER_TAG='Freezer-friendly',COOK_SHARE_KEY='sharedHandoffV1:freezerAndMixes',COOK_PICKS_KEY='sharedHandoffV1:cookPicks',COOK_TASKS_KEY='mealRotationCookTasksV1',SHOP_DAY_KEY='mealRotationShopDayV1';
const FREEZER_ICON='<path d="M12 2.5v19M3.8 7.2l16.4 9.6M20.2 7.2 3.8 16.8M9.500 4 12 6.200 14.500 4M9.500 20l2.500-2.200 2.500 2.200M3.600 10.600l3.200-1.300-.6-3.300M20.400 13.400l-3.200 1.300.6 3.300M20.400 10.600l-3.200-1.300.6-3.300M3.600 13.400l3.200 1.300-.6 3.300"/>';
function freezerTagged(meal){return recipeLabels(meal).some(t=>/^freez(?:er|able)\b/i.test(t))}
function freezerWords(list){return list.length<2?list.join(''):list.slice(0,-1).join(', ')+' and '+list.at(-1)}
/* What freezes well. {kind:'whole'|'raw'|'own'|'', out:[what to add on the day]}. Seafood, dishes built on cream or milk and fried or crispy ones are left out. */
function freezerCheck(meal){
 const lines=(Array.isArray(meal.ingredients)?meal.ingredients:[]).map(x=>String(typeof x==='string'?x:x?.text||'')).filter(x=>x.trim()),all=lines.join('\n').toLowerCase();
 const steps=instructionBlocks(meal.instructions).filter(b=>b.type!=='section').map(b=>String(b.text||'')).join(' ').toLowerCase(),name=String(meal.name||'').toLowerCase();
 if(!lines.length||!steps.trim())return {kind:'',out:[]};
 const own=/\b(freeze option|freezes? (?:well|beautifully)|freezer meal|these freeze|(?:can|may) (?:also )?(?:be frozen|freeze)|(?:frozen|freezer|freeze) (?:for )?(?:up to|for months)|freeze (?:it |them )?(?:for )?(?:up to )?\d+ months?)\b/.test(steps+' '+String(meal.notes||'').toLowerCase());
 const sea=/\b(shrimp|prawns?|fish fillets?|tilapia|cod|salmon|tuna|clams?|mussels?|scallops?|crab|snapper|halibut)\b/.test(all.replace(/fish sauce/g,''));
 const meat=/\b(chicken|beef|pork|lamb|turkey|steaks?|ribs|chuck|brisket|sirloin|flank|sausages?|thighs?|drumsticks?)\b/.test(all.replace(/(chicken|beef|pork|turkey)\s+(stock|broth|bouillon|consomme)/g,''));
 const main=lines.filter(l=>!/topping|garnish|optional|to serve|for serving/i.test(l)).join('\n').toLowerCase();
 const dairy=/\b(heavy cream|half (?:and|&) half|sour cream|alfredo|cream cheese|oat cream|mayonnaise|cups? (?:whole |2% )?milk)\b|\d+% milk\b/.test(main);
 const fried=/\b(crispy|fried|fritters?|stir[- ]?fry|saltado)\b/.test(name),spuds=/\b(tater tots?|hash ?browns?)\b/.test(all);
 const slow=/\b(slow[- ]cook\w*|crock[- ]?pot|instant pot|pressure cook\w*|dutch oven|brais\w+|kho)\b/.test(name+' '+steps),cooker=/\b(slow[- ]cook|crock[- ]?pot|instant pot|pressure cook)/.test(name+' '+steps);
 const simmer=/\bsimmer\w*\b[^.]{0,80}?\b(\d+)[^.]{0,8}?\s*(min|hour|hr)/.exec(steps),long=!!simmer&&(simmer[2]!=='min'||Number(simmer[1])>=15);
 const tough=/\b(chuck|shoulder|butt|brisket|short ribs|stew(?:ing)? (?:beef|meat)|shank)\b/.test(all),ground=/\bground (?:beef|turkey|pork|chicken|lamb)\b/.test(all);
 const soup=/\b(soup|stew|chili(?!-)|curry|thukpa|khao soi|soto|meat sauce|spaghetti sauce)\b/.test(name)&&!/noodle bowls/.test(name);
 const dish=soup||/\b(sauce|meatloaf|meatballs?|casserole|lasagna|enchiladas?|shepherd|turnovers?|peroshkis?|stuffed shells|ziti|beans|lentils?|rendang|birria|carnitas|pot roast|pulled|braised|broth|sopa|congee)\b/.test(name);
 const marinated=/\bmarinat|\bmarinad/.test(steps+' '+all)||/\b(?:refrigerate|fridge)\b[^.]{0,60}\b(overnight|up to (?:12|24) hours)/.test(steps)||/\b(overnight|up to (?:12|24) hours ahead|night before)\b/.test(steps);
 const brief=/\(max\)/.test(steps)||/baking (?:soda|powder)/.test(all)||/marinat\w*[^.]{0,40}\b(?:5|10|15) min/.test(steps);/* marinades that spoil the meat when left long */
 let kind='';
 if(!spuds){
  if(!sea&&!dairy&&!fried&&(slow&&(tough||dish||long)||cooker&&meat||soup||tough&&long||ground&&(dish||long)||dish&&(slow||long||/\bbake\b/.test(steps))))kind='whole';
  else if(own)kind='own';
  else if(meat&&!sea&&marinated&&!brief)kind='raw';
  if(kind==='whole'&&marinated&&/casserole/.test(name)&&/\brice\b/.test(name))kind='raw';
 }
 const out=[];
 if(kind==='whole'){
  if(/\bpotato(?:es)?\b/.test(all.replace(/potato starch|sweet potato noodles/g,''))&&!/pur[ée]e|blend/.test(steps))out.push('potatoes');
  if(/\b(noodles|pasta|macaroni|penne|spaghetti|linguine|fettuccine|rigatoni)\b/.test(all)&&!/shells|lasagna|ziti/.test(name))out.push('noodles');
 }
 const herbs=kind==='whole'?['cilantro','parsley','green onions'].filter(h=>new RegExp('\\b(?:fresh |chopped )*'+(h==='green onions'?'(?:green onions?|scallions?)':h)+'\\b').test(all.replace(/dried (?:parsley|cilantro)/g,''))):[];
 return {kind,out,herbs,slow:cooker,meat:/\b(chicken|turkey)\b/.test(name+' '+main)?'poultry':'meat',ground,sausage:/\bsausages?\b/.test(main)};
}
/* The steps saved with a recipe; the person can edit them like its notes. Times: FoodSafety.gov's cold food storage chart. */
function freezerText(check){
 if(check.kind==='raw'){const time=check.sausage?'1–2 months':check.ground?'3–4 months':check.meat==='poultry'?'9 months':'4 months';
  return ['Put the raw meat and its marinade in a freezer bag. Press out the air, write the date on it and freeze it flat.','Thaw it in the fridge, starting the day before, then cook it as written.'+(check.slow?' Never put it in the slow cooker frozen.':''),'Best within '+time+' (FoodSafety.gov).'].join('\n')}
 if(check.kind==='own')return ['The recipe says how to freeze it, in its steps or notes.','Thaw it in the fridge, and heat anything already cooked to 165°F.'].join('\n');
 const out=freezerWords(check.out),herbs=freezerWords(check.herbs);
 return ['Cook it as written'+(out?', but leave out the '+out:'')+'.','Cool it quickly in shallow containers, then freeze it with the date on it.','On the day: thaw it in the fridge, starting the day before, and heat it to 165°F.'+(out?' Cook the '+out+' and add them.':'')+(herbs?' Add the '+herbs+' last.':''),'Best within 2–3 months (FoodSafety.gov).'].join('\n');
}
function freezerLine(check){return check.kind==='raw'?'Freeze the raw meat in its marinade':check.out.length?'Add the '+freezerWords(check.out)+' on the day':''}
const FREEZER_KINDS=[['whole','Freeze the whole dish'],['most','Freeze most of it'],['raw','Freeze the raw meat in its marinade'],['tagged','Others you tagged']];
function freezerFindings(){
 const seen=new Set(),found=[],weekly=cats.some(groupHasStatuses);
 for(const meal of meals){
  if(!meal.name||meal.spiceMix||meal._scheduledEditorDraft||meal.temporaryMeal||meal.leftoversCard||meal.deletedRecipe)continue;
  const key=sharedRecipeIdentity(meal);if(seen.has(key))continue;seen.add(key);
  const members=sharedRecipeMembers(meal).filter(m=>!m._scheduledEditorDraft),tagged=freezerTagged(meal);
  /* dinners only: a recipe in no group counts when its name says it is one; sides, breads and other groups without turns don't */
  const dinner=members.some(m=>m.cat?(weekly?groupHasStatuses(m.cat):!mealInSideGroup(m)&&!spiceMixNamed(m)&&suggestMealRole(m)!=='side'):suggestMealRole(m)==='main');
  if(!tagged&&(!dinner||spiceMixNamed(meal)))continue;
  const check=freezerCheck(meal);if(!check.kind&&!tagged)continue;
  found.push({key,meal,check,tagged,part:spiceMixPart(meal),kind:!check.kind?'tagged':check.kind==='raw'?'raw':check.out.length?'most':'whole'});
 }
 return found.sort((a,b)=>a.part-b.part||String(a.meal.name).localeCompare(String(b.meal.name)));
}
function saveFreezerMeals(rows){/* rows: [{meal,check,on}], all changes in one Undo step */
 const changes=rows.filter(r=>r.on!==freezerTagged(r.meal)||r.on&&r.check.kind&&!r.meal.freezerNotes);if(!changes.length)return 0;
 const before=captureState();
 try{for(const {meal,check,on}of changes){const labels=recipeLabels(meal),own=meal.freezerNotes&&meal.freezerNotes!==freezerText(check);
   if(on){const known=allRecipeLabels().find(t=>labelKey(t)===labelKey(FREEZER_TAG))||FREEZER_TAG;assignSharedRecipeFields(meal,{labels:freezerTagged(meal)?labels:[...labels,known],...(check.kind&&!meal.freezerNotes?{freezerNotes:freezerText(check),freezerLine:freezerLine(check)||undefined}:{})})}
   else assignSharedRecipeFields(meal,{labels:labels.filter(t=>!/^freez(?:er|able)\b/i.test(t)),...(own?{}:{freezerNotes:undefined,freezerLine:undefined})})/* steps the person wrote themselves stay */}
  snapshot(before);persist()}catch(e){restoreState(JSON.parse(before));persist();throw e}
 return changes.length;
}
function openFreezerMeals(){
 const d=recipeBulkDialog('Find freezer meals',null,true);d.overlay.classList.add('spice-mix-dialog','freezer-dialog');
 const intro=document.createElement('p'),body=document.createElement('div');intro.className='muted spice-mix-intro';intro.textContent='Tick the ones to keep as freezer meals.';body.className='spice-mix-body';d.panel.append(intro,body);
 const found=freezerFindings(),rows=found.map(f=>({...f,on:f.tagged})),save=document.createElement('button'),x=document.createElement('button');
 const line=(cls,text)=>{const p=document.createElement('p');p.className=cls;p.textContent=text;return p},dirty=()=>rows.some(r=>r.on!==r.tagged||r.on&&r.check.kind&&!r.meal.freezerNotes),sync=()=>{save.disabled=!dirty()};
 for(const [kind,title]of FREEZER_KINDS){const list=rows.filter(r=>r.kind===kind);if(!list.length)continue;body.append(line('group-ideas-kind',title));let paused=false;
  for(const r of list){if(r.part===1&&!paused){paused=true;body.append(line('freezer-part muted','Paused'))}
   const label=document.createElement('label'),check=document.createElement('input'),words=document.createElement('span'),name=document.createElement('span');label.className='recipe-bulk-choice freezer-row';label.dataset.mealId=String(r.meal.id);check.type='checkbox';check.checked=r.on;check.onchange=()=>{r.on=check.checked;sync()};name.textContent=r.meal.name;words.append(name);
   const more=kind==='most'?freezerLine(r.check):r.check.kind==='own'?'The recipe says how':'';if(more){const small=document.createElement('small');small.className='muted';small.textContent=more;words.append(small)}
   label.append(check,words);body.append(label)}}
 if(!rows.length)body.append(line('tidy-none','No freezer meals found. They come from recipes with steps, like soups, stews, casseroles and marinated meat.'));
 const actions=document.createElement('div');actions.className='meal-unified-actions';save.type=x.type='button';save.className='spice-mix-save';setIconButton(save,'save','Save freezer meals');setIconButton(x,'cancel','Close Find freezer meals');x.onclick=()=>d.close();
 save.onclick=()=>{try{saveFreezerMeals(rows)}catch(e){showAppMessage('The freezer meals could not be saved: '+e.message);return}const n=rows.filter(r=>r.on).length;d.close();renderList({readOnly:true});
  aiToast(n?n+(n===1?' freezer meal. Its':' freezer meals. Their')+' freezer steps are above the recipe’s notes.':'No freezer meals now.')};
 actions.append(...(rows.length?[save]:[]),x);d.panel.append(actions);sync();
}
/* ---- what the two apps tell each other ---- */
/* Kept here: {ticks:{'turn|id':{done,at}} taps in this app, made:{'turn|id':{day,prev}} mixes counted as made, shop:{turn:[ids]} Shopping List offers already answered} */
function cookTasks(){try{const v=JSON.parse(localStorage.getItem(COOK_TASKS_KEY)||'{}'),o=x=>x&&typeof x==='object'&&!Array.isArray(x)?x:{};return {ticks:o(v.ticks),made:o(v.made),shop:o(v.shop)}}catch(e){return {ticks:{},made:{},shop:{}}}}
function saveCookTasks(next){localStorage.setItem(COOK_TASKS_KEY,JSON.stringify(next))}
function readCookPicks(){try{const h=JSON.parse(localStorage.getItem(COOK_PICKS_KEY)||'null');if(!h||h.app!=='task-planner'||h.version!==1||!Array.isArray(h.turns))return [];
 return h.turns.filter(t=>t&&typeof t.id==='string'&&t.id&&Array.isArray(t.picks)).map(t=>({id:t.id,kind:t.kind==='mixes'?'mixes':'meals',date:/^\d{4}-\d{2}-\d{2}$/.test(t.date)?t.date:'',picks:t.picks.filter(p=>p&&typeof p.id==='string'&&p.id).map(p=>({id:p.id,done:p.done===true,at:typeof p.at==='string'?p.at:''}))}))}catch(e){return []}}
function cookPickRecipe(id){return meals.find(m=>String(m.id)===String(id)&&!m._scheduledEditorDraft&&!m.deletedRecipe)||null}
function cookPickDone(turn,pick,tasks=cookTasks()){const own=tasks.ticks[turn.id+'|'+pick.id];return own&&own.at>=pick.at?own.done===true:pick.done}
function cookMixStock(mix){
 if(!mix.spiceMix?.stock)return {state:'new',line:''};const left=spiceMixLeftTsp(mix),one=spiceMixOneUseTsp(mix),low=left<=0||one>0&&left-spiceMixPlannedTsp(mix)<one-.001;
 return low?{state:'low',line:left>0?'About '+spiceMixAmountText(left)+' left':'None left'}:{state:'ok',line:'Made '+new Date(mix.spiceMix.stock.made+'T12:00:00').toLocaleDateString(undefined,{month:'short',day:'numeric'})};
}
/* A recipe's minutes as a whole number, or null when it has none. */
function cookMinutes(v){const n=Math.round(Number(v));return n>0?n:null}
function cookShare(){
 const picked=new Set(readCookPicks().flatMap(t=>t.picks.map(p=>p.id))),seen=new Set(),out={meals:[],mixes:[]};
 for(const meal of meals){if(!meal.name||meal._scheduledEditorDraft||meal.temporaryMeal||meal.leftoversCard||meal.deletedRecipe)continue;const key=sharedRecipeIdentity(meal);if(seen.has(key))continue;
  const ids=sharedRecipeMembers(meal).map(m=>String(m.id)),kept=!!meal.spiceMix||freezerTagged(meal);if(!kept&&!ids.some(id=>picked.has(id)))continue;seen.add(key);
  const row={id:ids[0],ids,name:String(meal.name),on:meal.spiceMix?spiceMixStatus(meal)==='rotation':spiceMixPart(meal)!==1,kept,prep:cookMinutes(meal.prep),total:cookMinutes(mealTotalMinutes(meal))};
  if(meal.spiceMix){let stock={state:'ok',line:''};try{stock=cookMixStock(meal)}catch(e){}out.mixes.push({...row,...stock})}else out.meals.push({...row,line:String(meal.freezerLine||'')})}
 for(const list of [out.meals,out.mixes])list.sort((a,b)=>a.name.localeCompare(b.name));
 const ticks=Object.entries(cookTasks().ticks).map(([key,t])=>{const cut=key.lastIndexOf('|');return {turn:key.slice(0,cut),id:key.slice(cut+1),done:t.done===true,at:t.at}});
 return {app:'meal-rotation',version:1,writtenAt:new Date().toISOString(),shopDay:shopDay(),...out,ticks};
}
let cookShareLast=null;
function writeCookShare(){try{if(typeof mealPersistence!=='undefined'&&mealPersistence.paused)return;if(typeof editId!=='undefined'&&editId!==null)return;/* a half-edited recipe is not shared */const value=cookShare(),body=JSON.stringify({...value,writtenAt:''});if(body===cookShareLast&&localStorage.getItem(COOK_SHARE_KEY))return;localStorage.setItem(COOK_SHARE_KEY,JSON.stringify(value));cookShareLast=body}catch(e){/* sharing never blocks this app */}}
/* A mix finished in either app counts as Made it here; taking the check off puts back what was there, unless the mix was changed since. */
function settleCookMixes(){try{
 if(typeof mealPersistence!=='undefined'&&mealPersistence.paused||editId!==null)return false;const turns=readCookPicks().filter(t=>t.kind==='mixes');if(!turns.length)return false;
 const tasks=cookTasks();let changed=false;
 for(const turn of turns)for(const pick of turn.picks){const key=turn.id+'|'+pick.id,mix=cookPickRecipe(pick.id),made=tasks.made[key],done=cookPickDone(turn,pick,tasks);if(!mix?.spiceMix||done===!!made)continue;
  if(done){const at=tasks.ticks[key]?.at>pick.at?tasks.ticks[key].at:pick.at,day=cookingLocalDate(at?new Date(at):new Date()),tsp=spiceMixLinesTsp(spiceMixLines(mix))*recipeDefaultMultiplier(mix.id);
   if(!(tsp>0))continue;const prev=JSON.parse(JSON.stringify(mix.spiceMix));if(!(prev.stock?.made>day))mix.spiceMix={...mix.spiceMix,buyAsked:true,stock:{made:day,tsp,uses:[]}};tasks.made[key]={day,prev}}
  else{const s=mix.spiceMix.stock;if(s&&s.made===made.day&&!(s.uses||[]).length){const {stock,buyAsked}=made.prev||{};const next={...mix.spiceMix};if(stock)next.stock=stock;else delete next.stock;if(buyAsked)next.buyAsked=true;else delete next.buyAsked;mix.spiceMix=next}delete tasks.made[key]}
  changed=true}
 if(!changed)return false;saveCookTasks(tasks);persist();return true}catch(e){return false}}
function tidyCookTasks(){/* what belongs to turns Smorgas Chored no longer lists goes after 60 days */
 const tasks=cookTasks(),live=new Set(readCookPicks().map(t=>t.id)),old=new Date(Date.now()-60*864e5).toISOString();let n=0;
 for(const [key,t]of Object.entries(tasks.ticks))if(!live.has(key.slice(0,key.lastIndexOf('|')))&&!(t?.at>old)){delete tasks.ticks[key];delete tasks.made[key];n++}
 for(const [key,t]of Object.entries(tasks.made))if(!live.has(key.slice(0,key.lastIndexOf('|')))&&!(t?.day>old.slice(0,10))){delete tasks.made[key];n++}
 if(live.size)for(const turn of Object.keys(tasks.shop))if(!live.has(turn)){delete tasks.shop[turn];n++}
 if(n)saveCookTasks(tasks);
}
let cookPicksSeen=null;
function refreshCookTasks(){/* coming back from Smorgas Chored, or both open */
 if(document.hidden)return;const raw=localStorage.getItem(COOK_PICKS_KEY),news=raw!==cookPicksSeen;cookPicksSeen=raw;const made=settleCookMixes();writeCookShare();if(!news&&!made)return;
 if(recipeViewer?.cookTurn){if(!recipeViewer.linkEdit&&!document.getElementById('recipeSectionDialog')&&!groupDialogStack.length)renderRecipeViewer()}
 else if(groceryTabActive&&showTop&&!recipeViewer&&!document.querySelector('[role="dialog"],.modal-overlay'))renderList({readOnly:true});
}
window.addEventListener('storage',e=>{if(e.key===null||String(e.key).endsWith(COOK_PICKS_KEY))refreshCookTasks()});
document.addEventListener('visibilitychange',()=>refreshCookTasks());window.addEventListener('focus',()=>refreshCookTasks());
setTimeout(()=>{try{tidyCookTasks()}catch(e){}refreshCookTasks()},1300);
/* ---- a recipe opened from the task ---- */
/* The turn a recipe was opened for, or null: only on the day it was opened, and while Smorgas Chored still has that pick. */
function viewedCookPick(v,meal){const open=v?.cookTurn;if(!open||open.day!==cookingLocalDate(new Date())||!sharedRecipeMembers(meal).some(m=>String(m.id)===open.recipe))return null;
 const turn=readCookPicks().find(t=>t.id===open.id),pick=turn?.picks.find(p=>p.id===open.recipe);return pick?{turn,pick}:null}
function appendCookDoneLine(destination,v,meal){
 const found=viewedCookPick(v,meal);if(!found)return;const {turn,pick}=found,row=document.createElement('label'),box=document.createElement('input'),words=document.createElement('span');
 row.className='cook-done-line';box.type='checkbox';box.checked=cookPickDone(turn,pick);words.textContent='Mark as made in Smorgas Chored';row.classList.toggle('done',box.checked);
 box.onchange=()=>{const tasks=cookTasks();tasks.ticks[turn.id+'|'+pick.id]={done:box.checked,at:new Date().toISOString()};try{saveCookTasks(tasks)}catch(e){box.checked=!box.checked;showAppMessage('Could not save. '+e.message);return}settleCookMixes();writeCookShare();renderRecipeViewer()};
 row.append(box,words);destination.append(row);
}
function freezerStepsNode(text){const p=document.createElement('div');p.className='recipe-viewer-notes freezer-steps';for(const line of normalizeRecipeText(text).split('\n').filter(x=>x.trim())){const step=document.createElement('p');step.textContent=line;p.append(step)}return p}
/* ---- the Shopping List's offer ---- */
function cookShopWaiting(){
 const tasks=cookTasks(),today=cookingLocalDate(new Date());
 return readCookPicks().filter(t=>t.date&&t.date>=today).map(turn=>{const answered=new Set(Array.isArray(tasks.shop[turn.id])?tasks.shop[turn.id]:[]);
  return {turn,recipes:turn.picks.filter(p=>!answered.has(p.id)&&!cookPickDone(turn,p,tasks)).map(p=>({id:p.id,meal:cookPickRecipe(p.id)})).filter(r=>r.meal&&cookShopLines(r.meal).length)}}).filter(x=>x.recipes.length);
}
function cookShopLines(meal){if(meal.spiceMix)spiceMixSpellOut(meal);const hidden=hiddenShoppingLines();return (Array.isArray(meal.ingredients)?meal.ingredients:[]).map(line=>String(line||'').trim()).filter(line=>line&&!syncIngredientHeading(line)&&!groceryNonIngredientLine(line)&&!hidden[pendingShoppingNameKey(meal,line)])}
function answerCookShop(turn,ids){const tasks=cookTasks();tasks.shop[turn.id]=[...new Set([...(tasks.shop[turn.id]||[]),...ids])];saveCookTasks(tasks)}
function cookTurnDay(date){const d=new Date(date+'T12:00:00'),days=Math.round((d-new Date(cookingLocalDate(new Date())+'T12:00:00'))/864e5);return days===0?'today’s':days<7?d.toLocaleDateString(undefined,{weekday:'long'})+'’s':'the '+d.toLocaleDateString(undefined,{month:'short',day:'numeric'})}
function appendCookNotices(rows,refresh){
 if(groceryPeriod==='none')return;let waiting=[];try{waiting=cookShopWaiting()}catch(e){}
 rows.prepend(...waiting.map(({turn,recipes})=>{
  const box=document.createElement('div'),p=document.createElement('span'),what=turn.kind==='mixes'?'spice mixes':'freezer meals',ids=recipes.map(r=>r.id);box.className='spice-mix-tip spice-mix-notice cook-notice';box.dataset.turn=turn.id;p.className='spice-mix-tip-text';p.append('Add the ingredients for '+cookTurnDay(turn.date)+' '+what+', ');
  recipes.forEach((r,i)=>{const name=document.createElement('span');name.className='spice-mix-notice-name';name.setAttribute('role','button');name.tabIndex=0;name.textContent=r.meal.name;name.onclick=()=>openRecipeViewer(r.meal);name.onkeydown=e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();name.onclick()}};p.append(name,i===recipes.length-1?'':i===recipes.length-2?' and ':', ')});p.append(', to your shopping list?');
  const ok=document.createElement('button'),x=document.createElement('button'),acts=document.createElement('div');ok.type=x.type='button';ok.className='iconbtn spice-mix-notice-yes';x.className='iconbtn spice-mix-tip-close';setIconButton(ok,'save','Choose ingredients for these '+what);setIconButton(x,'cancel','Close the '+what+' reminder');
  ok.onclick=()=>openCookGroceries(turn,recipes,refresh);x.onclick=()=>{const undo=JSON.parse(captureState());undo.cookShopUndo=cookTasks().shop;snapshot(JSON.stringify(undo));answerCookShop(turn,ids);refresh()};
  acts.className='spice-mix-tip-actions';acts.append(ok,x);box.append(p,acts);return box}));
}
function openCookGroceries(turn,recipes,refresh){
 const sources=recipes.flatMap(({meal})=>{const later=freezerCheck(meal),factor=meal.spiceMix?recipeDefaultMultiplier(meal.id):recipeBaseMultiplier(meal.id);return cookShopLines(meal).map(line=>({meal,line,factor,
  onDay:!meal.spiceMix&&!!meal.freezerLine&&/^Add the /.test(meal.freezerLine)&&(later.out.includes('potatoes')&&/\bpotato(?:es)?\b/i.test(line)||later.out.includes('noodles')&&/\b(?:noodles|pasta|macaroni|penne|spaghetti|linguine|fettuccine|rigatoni)\b/i.test(line))}))});
 openAddRecipeToGroceries(null,1,{title:turn.kind==='mixes'?'Groceries for spice mixes':'Groceries for freezer meals',lines:sources.map(s=>s.line),sources,onConfirm:chosen=>{
  const before=manualGroceryItems(),added=chosen.map(r=>({id:newGroceryId('manual'),text:r.text,checked:false,...(r.source?{recipeId:String(r.source.meal.id),recipeName:r.source.meal.name||''}:{})})),undo=JSON.parse(captureState());undo.manualGroceriesUndo=before;undo.cookShopUndo=cookTasks().shop;
  try{saveManualGroceryItems([...before,...added]);answerCookShop(turn,recipes.map(r=>r.id))}catch(e){showAppMessage('Could not add to your shopping list. '+e.message);return}
  snapshot(JSON.stringify(undo));refresh();renderList({readOnly:true});aiToast(added.length+(added.length===1?' ingredient was':' ingredients were')+' added to your shopping list.')}});
}
/* ---- Settings > Groceries > Shopping day ---- */
function shopDay(){try{const day=localStorage.getItem(SHOP_DAY_KEY);return weekdays.includes(day)?day:''}catch(e){return ''}}
/* Only once Smorgas Chored has been opened on this phone: alone here the setting would do nothing. */
function choredInUse(){try{return [TASK_CALENDAR_KEY,COOK_PICKS_KEY].some(k=>localStorage.getItem(k)!==null)}catch(e){return false}}
function populateShopDaySetting(parent){
 if(!choredInUse())return;
 const row=document.createElement('button'),copy=document.createElement('span'),text=document.createElement('span'),help=document.createElement('small'),note=document.createElement('small');row.type='button';row.className='settings-display-option settings-swipe-option settings-shop-day';copy.className='settings-display-option-copy';text.textContent='Shopping day';help.className=note.className='settings-display-option-help';
 const choices=[['','First day of my week'],...orderedDays().map(d=>[d,d])],draw=()=>{help.textContent=choices.find(([k])=>k===shopDay())[1];help.insertAdjacentHTML('beforeend','<svg class="settings-swipe-chevron" viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m6 9 6 6 6-6"/></svg>')};
 note.textContent='Smorgas Chored asks about freezer meals and spice mixes the day before. In a week with a groceries task there, that task’s day counts.';draw();copy.append(text,help,note);row.append(copy);
 row.onclick=()=>obPick('Shopping day',shopDay(),choices,day=>{try{if(day)localStorage.setItem(SHOP_DAY_KEY,day);else localStorage.removeItem(SHOP_DAY_KEY)}catch(e){}draw();writeCookShare()});parent.append(row);
}
/* end of freezer.js */
