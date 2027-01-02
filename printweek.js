/* Print this week (O49, her ask 2026-12-26): the printer beside the week's title opens a small window (which week, one of three layouts,
   the shopping list) and the phone's own print screen prints it, or saves it as a PDF. For people who keep a paper planner.
   Nothing in the plan changes; only the choices are remembered. Task Planner can print the meals with its tasks: it reads the hand-off's
   'print' field ({from,to,meals,todos}: this week and next week, printWeekMeals). */
const PRINT_CHOICES_KEY='mealRotationPrintV1';
function printWeekMeals(from,to){
 const todos=[],seen=new Set();for(const item of scheduledMakeAheadTasks(true)){if(!showMealPlanTabs&&item.plan.id!==activePlanId)continue;const due=realPreparationDue(item),text=String(item.task?.description||'').trim(),id=JSON.stringify([item.plan.id,item.key]);if(!text||!due||due<from||due>to||seen.has(id))continue;seen.add(id);todos.push({due,text:text+(item.scheduled&&item.scheduled!==due&&item.task.leftover!=='freeze'?' (for '+planWeekday(item.scheduled).slice(0,3)+')':''),done:!!item.complete})}
 return {from,to,meals:mealHandoffMeals(from,to),todos};
}
/* This week's first day through next week's last, for the tab on screen. */
function printHandoff(){const from=cookingLocalDate(mealPlanWeekStart(mealPlans.find(p=>p.id===activePlanId)));return printWeekMeals(from,shiftPlanDate(from,13))}
/* The Shopping List as it stands by store section, without what is already ticked: one list per store. It is drawn off screen on a copy of the
   saved data, so the week, store and view picked on the page stay as they are. S469 (her ask 2027-01-01): amounts off = only what to buy;
   forWhat = the meals, trips or visits each item is for, as its note; storeIds = only these stores. A line that is already ticked inside a row is left out. */
function printShopRow(row,amounts,forWhat){
 const lines=row.classList.contains('grocery-merged')?[...row.querySelectorAll('.grocery-merged-items>.master-grocery-item')].filter(x=>!x.querySelector('input[type=checkbox]')?.checked):[row],uses=new Map();
 const words=lines.map(line=>{const from=[...line.querySelectorAll('.grocery-contribution')].filter(x=>!x.querySelector('input[type=checkbox]')?.checked).map(x=>x.querySelector('.grocery-recipe-link')?.textContent.trim()).filter(Boolean);for(const name of from)uses.set(name.toLowerCase(),name);return (line.dataset.shopText||line.querySelector('input[type=checkbox]')?.getAttribute('aria-label')||'')+(from.length>1&&!groceryQuantityParts(line.dataset.shopText||'')?' ('+from.length+')':'')/* an amount is the total already */}).filter(Boolean);
 if(!words.length)return '';
 const merged=row.classList.contains('grocery-merged'),name=merged||!row.groceryManual?row.dataset.shopName:(groceryQuantityParts(words[0])?.name.match(/^\p{L}.*/su)||words)[0];/* a typed item keeps its own words, and '1/2 & 1/2' stays whole */const text=!amounts&&name?name:merged?name+': '+words.join(' + '):words[0];
 return forWhat&&uses.size?{text,note:'\u2013 '+[...uses.values()].join(', ')}:text;
}
function printShopLists(period,{storeIds=null,amounts=true,forWhat=false}={}){
 const saved=bulkRecipeStorageDraft,was=[groceryPeriod,groceryAddItem,restockShownRaw,grocerySearch],lists=[];grocerySearch='';
 try{
  bulkRecipeStorageDraft=new Map(Array.from({length:localStorage.length},(_,i)=>{const key=localStorage.key(i);return [key,localStorage.getItem(key)]}));
  localStorage.setItem(GROCERY_PERIOD_KEY,period);localStorage.setItem(GROCERY_PERIOD_WEEK_KEY,groceryWeekStart());localStorage.setItem('mealRotationHideCheckedGroceriesV1','true');localStorage.removeItem('mealRotationGroceryViewV1');groceryPeriod=period;
  const stores=groceryStores().length?groceryTabStores():[null];
  for(const store of stores){
   if(store&&storeIds&&!storeIds.includes(store.id))continue;if(store)localStorage.setItem(GROCERY_STORE_VIEW_KEY,store.id);
   const box=document.createElement('div');renderMasterGroceryTab(box);const sections=[];
   for(const fold of box.querySelectorAll('.grocery-fold')){
    const items=[...fold.querySelector('.grocery-fold-items').children].map(row=>printShopRow(row,amounts,forWhat)).filter(Boolean);
    if(items.length)sections.push({name:fold.querySelector('.grocery-fold-name').textContent,items});
   }
   if(sections.length)lists.push({store:store?.id||'',title:store?store.name+' list':'Shopping list',sections});
  }
 }finally{bulkRecipeStorageDraft=saved;[groceryPeriod,groceryAddItem,restockShownRaw,grocerySearch]=was}
 return lists;
}
function printWeekData(offset,{layout='list',shop=true,storeIds=null,amounts=true,forWhat=false}={}){
 const plan=mealPlans.find(p=>p.id===activePlanId),start=shiftPlanDate(cookingLocalDate(mealPlanWeekStart(plan)),offset*7),dates=[0,1,2,3,4,5,6].map(n=>shiftPlanDate(start,n)),short=date=>parseCookingLocalDate(date).toLocaleDateString(undefined,{month:'short',day:'numeric'});
 const {meals:list,todos}=printWeekMeals(start,dates[6]),tabs=new Set(list.map(m=>m.planId)).size>1,plans=showMealPlanTabs?mealPlans:[plan],calendar=readTaskCalendar(),names=plans.map(p=>planNamesFor(p.id,true));
 const days=dates.map(date=>{const day=taskCalendarDay(date,calendar),events=[];if(day?.trip)events.push('Away: '+String(day.trip.name||'Trip'));else{if(day?.company)events.push('Company: '+String(day.company.name||'Visit'));const own=Array.isArray(day?.plans)?day.plans:day?.busy;if(Array.isArray(own))events.push(...own.map(String))/* S378: plans also has the short appointments that don't make dinner busy */}
  for(const own of names)if(own[date]&&!events.some(e=>e.toLowerCase().includes(own[date].toLowerCase())))events.push(own[date]);
  return {name:planWeekday(date),date:short(date),meals:list.filter(m=>m.date===date).map(m=>({label:tabs?m.plan:'',name:m.name,sides:m.sides})),events,tasks:todos.filter(t=>t.due===date).map(({text,done})=>({text,done}))}});
 return {layout,title:(offset?'Next':'This')+' week’s '+(tabs?'meals':mealPlanTitleNoun().toLowerCase()),range:short(dates[0])+' – '+short(dates[6]),days,withMeals:true,withTasks:false,
  also:[...new Set(plans.flatMap(p=>(offset?nextWeekExtras(p):extraMeals(p)).filter(x=>!x.skipped&&!(x.groupIds&&!x.mealId)).map(extraMealName)))],shop:shop?printShopLists(offset?'next':'current',{storeIds,amounts,forWhat}):[]};
}
/* S474 (her yes 2027-01-01): the list by itself, without the week's meals */
function printShopData(period,choice){return {title:'Shopping list',range:groceryWeekDates(period),withTasks:false,shop:printShopLists(period,choice)}}
/* S476 (her ask 2027-01-01 1:49 PM Pacific: every choice from any page): one window for Meals and the Shopping List. The page only decides what is on to start with and comes first:
   the meals on Meals (and the list as last time), only the list on Groceries, and the week that page shows. */
function openPrintWeek(fromList=false){
 let saved={};try{const v=JSON.parse(localStorage.getItem(PRINT_CHOICES_KEY)||'{}');if(v&&typeof v==='object')saved=v}catch(_){}
 const d=recipeBulkDialog('Print'),body=document.createElement('div');d.panel.classList.add('schedule-multiple-panel','print-week-panel');d.panel.firstElementChild.setAttribute('role','heading');d.panel.firstElementChild.setAttribute('aria-level','2');body.className='schedule-multiple-body';
 let week=fromList?['next','both'].includes(groceryPeriod)?groceryPeriod:'current':rotationWeekOffset?'next':'current',layout=PRINT_LAYOUTS.some(([id])=>id===saved.layout)?saved.layout:'list';
 const group=(name,label,rows,now,pick)=>{const set=document.createElement('div');set.setAttribute('role','radiogroup');set.setAttribute('aria-label',label);for(const [value,text,small,icon]of rows){const row=document.createElement('label'),radio=document.createElement('input'),words=document.createElement('span');row.className='recipe-bulk-choice';radio.type='radio';radio.name=name;radio.value=value;radio.checked=value===now;radio.onchange=()=>pick(value);words.textContent=text;if(small){const s=document.createElement('small');s.textContent=small;words.append(s)}row.append(radio,words);if(icon)row.insertAdjacentHTML('beforeend','<svg class="print-layout-icon" viewBox="0 0 24 24" aria-hidden="true">'+icon+'</svg>');set.append(row)}return set};
 const toggle=(words,on)=>{const row=document.createElement('label'),box=document.createElement('input');row.className='settings-display-option print-shop';box.type='checkbox';box.className='preference-switch';box.setAttribute('role','switch');box.checked=on;row.append(box,document.createTextNode(words));decoratePreferenceSwitches(row);return [row,box]};
 const [mealsRow,withMeals]=toggle('Meals',!fromList),[shopRow,shop]=toggle('Shopping list',fromList||saved.shop!==false),[amountsRow,amounts]=toggle('Amounts',saved.amounts!==false),[forRow,forWhat]=toggle('What it\u2019s for',saved.forWhat===true);
 /* S469: every store is on each time, so a list is never left out by something picked another week; each says how much is left to buy */
 const more=document.createElement('div'),stores=groceryStores().length?groceryTabStores():[],picks=new Map();more.className='print-shop-more';
 if(stores.length){const set=document.createElement('div');set.setAttribute('role','group');set.setAttribute('aria-label','Stores');for(const store of stores){const row=document.createElement('label'),box=document.createElement('input'),words=document.createElement('span'),left=document.createElement('small');row.className='recipe-bulk-choice';box.type='checkbox';box.checked=true;box.value=store.id;words.append(store.name,left);row.append(box,words);set.append(row);picks.set(store.id,{box,left})}more.append(set)}
 more.append(amountsRow,forRow);
 const count=()=>{if(!stores.length)return;const lists=printShopLists(week);for(const [id,{left}]of picks){const n=(lists.find(l=>l.store===id)?.sections||[]).reduce((sum,s)=>sum+s.items.length,0);left.textContent=n?n+(n===1?' item':' items'):'Nothing to buy'}};
 const error=document.createElement('p');error.className='recipe-bulk-error';error.setAttribute('role','status');body.addEventListener('change',()=>{error.textContent=''});
 const layouts=group('print-layout','Layout',PRINT_LAYOUTS.map(([id,name,text])=>[id,name,text,PRINT_ICONS[id]]),layout,v=>{layout=v});layouts.classList.add('print-shop-more');
 const mute=(part,on)=>{part.classList.toggle('is-off',!on);for(const box of part.querySelectorAll('input'))box.disabled=!on};withMeals.onchange=()=>mute(layouts,withMeals.checked);shop.onchange=()=>mute(more,shop.checked);count();mute(layouts,withMeals.checked);mute(more,shop.checked);
 const mealPart=[mealsRow,layouts],shopPart=[shopRow,more];body.append(group('print-week','Week',[['current','This week'],['next','Next week'],['both','Both weeks']],week,v=>{week=v;count()}),...(fromList?[...shopPart,...mealPart]:[...mealPart,...shopPart]));
 const actions=document.createElement('div'),go=document.createElement('button'),cancel=document.createElement('button');actions.className='meal-unified-actions';go.type=cancel.type='button';setIconButton(go,'print','Print');setIconButton(cancel,'cancel','Cancel');cancel.onclick=()=>d.close();
 go.onclick=()=>{try{const choice={layout,...(fromList?{}:{shop:shop.checked}),amounts:amounts.checked,forWhat:forWhat.checked},storeIds=stores.length?[...picks].filter(([,pick])=>pick.box.checked).map(([id])=>id):null;
  if(!withMeals.checked&&!shop.checked){error.textContent='Turn on Meals or Shopping list.';return}
  const list=shop.checked?printShopData(week,{storeIds,amounts:choice.amounts,forWhat:choice.forWhat}):null;
  if(!withMeals.checked&&!list.shop.length){error.textContent=storeIds&&!storeIds.length?'Pick a store to print.':'Nothing to buy, so there is nothing to print.';return}
  const weeks=withMeals.checked?(week==='both'?[0,1]:[week==='next'?1:0]).map(offset=>printWeekData(offset,{layout,shop:false})):[];
  if(list)if(weeks.length===1)weeks[0].shop=list.shop;else if(list.shop.length)weeks.push(list);/* both weeks: each week's meals, then one list for the two */
  if(Object.keys(choice).some(key=>choice[key]!==saved[key]))try{localStorage.setItem(PRINT_CHOICES_KEY,JSON.stringify({...saved,...choice}))}catch(_){}
  d.close();setTimeout(()=>printWeek({...weeks[0],then:weeks.slice(1)},printHelp),120)/* after the window and its Back step are gone */}catch(e){error.textContent='The pages could not be made. '+(e?.message||e)}};
 actions.append(go,cancel);d.panel.append(body,error,actions);
}
/* S489 (her ask 2027-01-01 4:41 PM Pacific): Print in a recipe's three dots. It prints what the recipe page shows: the size it is scaled to, the units picked, a made spice mix as one line
   (with its spices), the version on screen and the notes; not the tags, links and buttons. No window, the phone's print screen opens at once. */
function printRecipeBlocks(view){
 const out=[],text=el=>(el?.textContent||'').trim().replace(/\s+/g,' '),lines=(el,kind)=>{for(const line of el.textContent.split('\n').map(x=>x.trim()).filter(Boolean))out.push({kind,text:line})};let skip=false,n=0;
 for(const el of view.content.querySelectorAll('.recipe-pane>*')){
  const head=el.matches('h2')?el:el.matches('.recipe-section-head')?el.querySelector('h2'):null;
  if(head){skip=['Tags','Linked recipes'].includes(text(head));n=0;if(!skip)out.push({kind:'head',text:text(head)});continue}
  if(skip)continue;
  if(el.matches('h3'))out.push({kind:'sub',text:text(el)}),n=0;
  else if(el.matches('ul.recipe-viewer-ingredients')){const items=[];for(const li of el.children){const name=text(li.querySelector('.cooking-item')),mix=[...li.querySelectorAll('.spice-mix-lines .cooking-item')].map(text);if(name)items.push({text:name,note:mix.length?'('+mix.join(', ')+')':''})}out.push({kind:'items',items})}
  else if(el.matches('ol.recipe-viewer-steps'))for(const li of el.children)out.push({kind:'step',n:++n,text:text(li.querySelector('.cooking-item'))});
  else if(el.matches('.spice-mix-use-list'))for(const li of el.children)out.push({kind:'line',text:text(li.querySelector('.spice-mix-use-line'))});
  else if(el.matches('.recipe-viewer-notes'))lines(el,'line');
 }
 return out.filter((b,i)=>b.kind!=='head'||out[i+1]&&out[i+1].kind!=='head');/* a heading with nothing under it stays off the paper */
}
function printRecipeMeta(meal,multiplier){
 const num=v=>{const x=Number(v);return v!==''&&v!=null&&Number.isFinite(x)&&x>0?x:0},mins=x=>{const h=Math.floor(x/60),m=Math.round(x%60);return [h&&h+' hr',m&&m+' min'].filter(Boolean).join(' ')},prep=num(meal.prep),total=num(meal.total)||(num(meal.cook)?prep+num(meal.cook):0),times=num(multiplier)||1;let from='';
 try{from=new URL(recipeDisplaySourceUrl(meal)).hostname.replace(/^www\./,'')}catch(_){}
 return [recipeServingsLine(meal,multiplier)?.textContent,times!==1&&!meal.spiceMix&&formatRecipeQuantity(times)+'\u00d7 the recipe',prep&&'Prep '+mins(prep),total&&'Total '+mins(total),from&&'From '+from].filter(Boolean).join(' \u00b7 ');
}
function printRecipe(view,meal,multiplier){
 const shown=viewingOtherVersion(meal)?{...meal,...aiRecipeContent(meal.aiAltVersion)}:meal,blocks=printRecipeBlocks(view),title=String(shown.name||'Untitled meal').trim();
 printWeek({title,range:'',draw:root=>drawRecipePages(root,title,printRecipeMeta(shown,multiplier),blocks)},printHelp);
}
/* One page when the text can shrink a little to fit it; otherwise full-size text over as many pages as it takes, and no heading is left alone at the end of a page. */
function drawRecipePages(root,title,meta,blocks){
 const esc=printEsc,html=b=>b.kind==='items'?'<ul class="pw-ingredients'+(b.items.length>7?' is-two':'')+'">'+b.items.map(i=>'<li'+(/:$/.test(i.text)?' class="pw-for"':'')+'>'+esc(i.text)+(i.note?' <small>'+esc(i.note)+'</small>':'')+'</li>').join('')+'</ul>':b.kind==='head'?'<h2>'+esc(b.text)+'</h2>':b.kind==='sub'?'<h3>'+esc(b.text)+'</h3>':b.kind==='step'?'<div class="pw-step"><b>'+b.n+'.</b><span>'+esc(b.text)+'</span></div>':'<p>'+esc(b.text)+'</p>';
 const page=(part,k=1,first=true)=>{const el=document.createElement('div');el.className='pw-page';el.innerHTML='<div class="pw-in pw-recipe" style="--k:'+k.toFixed(2)+'"><div class="pw-top"><b>'+esc(title)+(first?'':' (continued)')+'</b></div>'+(first&&meta?'<div class="pw-meta">'+esc(meta)+'</div>':'')+part.reduce((all,b)=>{const last=all.at(-1);if(b.kind==='items'&&last?.kind==='items')last.items=last.items.concat(b.items);else all.push({...b});return all},[]).map(html).join('')+'</div>';root.append(el);return el},fits=el=>{const e=el.firstElementChild;return e.scrollHeight<=e.clientHeight+1&&e.scrollWidth<=e.clientWidth+1};
 for(let k=1.1;k>.819;k-=.04){const el=page(blocks,k);if(fits(el))return;el.remove()}
 /* over several pages an ingredient list can go on to the next page anywhere (page() puts the pieces back in one list), and a very long paragraph is cut at the end of a sentence */
 const pieces=blocks.flatMap(b=>b.kind==='items'?b.items.map(item=>({...b,items:[item]})):b.text?.length>1500?(b.text.match(/.{1,1200}(?:[.!?]\s|$)|.{1,1200}(?:\s|$)/gs)||[b.text]).map((text,i)=>({...b,kind:i&&b.kind==='step'?'line':b.kind,text:text.trim()})):[b]);
 let left=pieces,first=true;
 while(left.length){let n=left.length,lo=1,hi=left.length;while(lo<=hi){const mid=(lo+hi)>>1,el=page(left.slice(0,mid),1,first),ok=fits(el);el.remove();if(ok){n=mid;lo=mid+1}else{hi=mid-1;if(mid===1)n=1;else n=Math.min(n,mid-1)}}
  while(n>1&&n<left.length&&['head','sub'].includes(left[n-1].kind))n--;
  let k=1,el=page(left.slice(0,n),k,first);while(!fits(el)&&k>.4){el.remove();k-=.05;el=page(left.slice(0,n),k,first)}
  left=left.slice(n);first=false}
}
function printHelp(){
 const d=compactMealDialog('Print another way','Print another way');d.shade.dataset.printHelp='';const p=document.createElement('p'),list=document.createElement('ul');p.className=list.className='print-help-text';p.textContent=PRINT_HELP;for(const step of PRINT_HELP_STEPS){const li=document.createElement('li');li.textContent=step;list.append(li)}d.box.append(p,list);
}

/* ---------- the printed pages (the same code in Meal Rotation's and Task Planner's print file; change both) ----------
   printWeek({ layout: 'list' | 'grid' | 'half', title, range, days, also, daily, shop, withMeals })
   days: 7 × { name: 'Monday', date: 'Dec 28', meals: [{ label, name, sides: [] }], events: ['Trip'], tasks: [{ text, note, done }] }
   shop: [{ title, sections: [{ name, items: ['text' or a task] }], cols: 2, also: 'Also buy' }]; daily: [{ name, days: [true × 7] }]; also: ['Other meals this week']
   Without days only the lists are printed (packing lists).
   then: more sets of pages after these (only here, S476: two weeks at once). draw(root): makes its own pages instead (only here, S489: a recipe).
   The pages are put in #printWeek, hidden on screen, and the phone's own print screen prints them. They have no fixed paper size:
   each fills the page it gets (Letter or A4), and the text grows with the paper's width (--w is 1% of it), so lines break where they
   were measured. The text shrinks until a page fits; what still doesn't fit goes on another page.
   A half page is two sideways halves; paper turned sideways turns the upright layouts instead. */
const PRINT_CSS = `
#printWeek{display:none}
#printWeek.is-measuring{display:block;position:fixed;left:-9999px;top:0;visibility:hidden}
#printWeek,#printWeek *{box-sizing:border-box}
.pw-page{position:relative;overflow:hidden;background:#fff;color:#111;font-family:system-ui,-apple-system,sans-serif;line-height:1.32;text-align:left}
.is-measuring .pw-page,.is-measuring .pw-in{width:735px;height:936px}.is-measuring .pw-in{--w:7.35px}
.is-measuring .pw-side .pw-in{width:975px;height:680px;--w:9.75px}
.pw-in{display:flex;flex-direction:column;padding:calc(var(--w)*4.8) calc(var(--w)*5.2) calc(var(--w)*4.3);font-size:calc(var(--w)*2.04*var(--k,1))}
.pw-side .pw-in{flex-direction:row;padding:0;font-size:calc(var(--w)*1.28*var(--k,1))}
.pw-half{flex:1 1 0;min-width:0;display:flex;flex-direction:column;padding:calc(var(--w)*3) calc(var(--w)*2.9)}
.pw-half+.pw-half{border-left:1px dashed #999}
.pw-top{flex:none;display:flex;justify-content:space-between;align-items:baseline;gap:1em;padding-bottom:.45em;border-bottom:2px solid #222}
.pw-top b{font-size:1.6em;line-height:1.15}.pw-top span{flex:none;color:#444}
.pw-row{flex:1 1 0;min-height:min-content;display:grid;column-gap:1.2em;padding:.65em 0;border-bottom:1px solid #999}
.pw-row>div{min-width:0;display:flex;flex-direction:column}
.pw-day b{text-transform:uppercase;letter-spacing:.02em;font-size:.95em}.pw-day span{color:#444;font-size:.9em;white-space:nowrap}
.pw-meal+.pw-meal{margin-top:.4em}.pw-meal small{display:block;font-size:.78em;color:#444}.pw-meal b{display:block;font-size:1.12em;line-height:1.25;font-weight:650}.pw-meal span{display:block;font-size:.92em;color:#333}
.pw-event{font-weight:650;font-size:.93em;margin-bottom:.3em}
.pw-task{display:flex;gap:.6em;margin-bottom:.32em}.pw-task small{font-size:.84em;color:#555;white-space:nowrap}
.pw-box{flex:none;width:.95em;height:.95em;margin-top:.2em;border:1.3px solid #333;border-radius:2px;position:relative}
.pw-box.on::after{content:"";position:absolute;left:28%;top:2%;width:35%;height:68%;border:solid #111;border-width:0 1.6px 1.6px 0;transform:rotate(40deg)}
.pw-lines{flex:1 1 0;display:flex;flex-direction:column;min-height:0}.pw-lines i{flex:1 1 0;display:block;border-bottom:1px solid #bbb}.pw-row .pw-lines i:last-child{border:0}
.pw-head{font-weight:700;margin:0 0 .4em}
.pw-daily{flex:none;margin-top:.9em;display:grid;grid-template-columns:1fr repeat(7,2.5em);align-items:start;row-gap:.45em}
.pw-daily>span{justify-self:center;align-self:center;font-size:.78em;color:#444}.pw-daily>.pw-box{align-self:start;font-size:1em;margin:.2em 0 0}.pw-daily .pw-head{margin:0}
.pw-foot{flex:none;margin-top:.8em}
.pw-shop{flex:none;display:flex;gap:2.6em;margin-top:1em}.pw-shop.is-narrow{gap:1.6em;font-size:.88em}.pw-side .pw-shop{gap:1.5em}
.pw-shop>div{flex:1 1 0;min-width:0}.pw-shop section{margin-bottom:1em}.pw-shop section .pw-head{border-bottom:1px solid #999;padding-bottom:.25em}
.pw-notes{flex:1 1 0;min-height:0;display:flex;flex-direction:column;margin-top:1em}
.pw-grid{flex:1 1 0;min-height:0;display:grid;grid-template-columns:repeat(4,minmax(0,1fr));grid-template-rows:repeat(2,minmax(min-content,1fr));gap:1.3em 1.2em;margin-top:.9em;font-size:.78em}
.pw-cell{display:flex;flex-direction:column;min-width:0;min-height:min-content}
.pw-cell>.pw-name{flex:none;text-align:center;font-size:1.5em;font-weight:700;line-height:1.2}.pw-cell>.pw-date{flex:none;text-align:center;color:#444;font-size:.92em;margin-bottom:.35em}
.pw-rules{flex:1 1 auto;display:grid;grid-auto-rows:minmax(1.75em,1fr)}
.pw-rule{display:flex;align-items:flex-end;border-bottom:1px solid #bbb;padding:.2em 0 .12em}.pw-rule>div{min-width:0;display:flex;gap:.5em}.pw-rule .pw-box{width:.85em;height:.85em;margin-top:.22em}
.pw-rule .pw-box+span{min-width:0;min-height:1.32em;overflow-wrap:anywhere}
.pw-dinner{flex:none;display:flex;flex-direction:column;justify-content:center;min-height:3.6em;margin-top:.7em;padding:.4em .7em;border:1.4px solid #555;border-radius:.9em;text-align:center}
.pw-dinner .pw-meal b{font-size:1.04em}.pw-dinner .pw-meal span{font-size:.88em}
.pw-events{flex:none;min-height:2.9em;padding-top:.35em;text-align:center;font-weight:650;font-size:.95em}
.pw-in b,.pw-in span,.pw-in div{overflow-wrap:break-word}
@media print{
body.pw-printing,html{margin:0!important;padding:0!important;max-width:none!important;width:auto!important;height:auto!important;min-height:0!important;overflow:visible!important;background:#fff!important;display:block!important}
body.pw-printing>*:not(#printWeek){display:none!important}
body.pw-printing>#printWeek{display:block!important}
.pw-page{width:100vw;height:99.8vh;break-after:page;break-inside:avoid}.pw-page:last-child{break-after:auto}
.pw-in{position:absolute;left:0;top:0;width:100vw;height:99.8vh;--w:1vw}
}
@media print and (orientation:portrait){.pw-side .pw-in{width:99.8vh;height:100vw;--w:.998vh;transform-origin:0 0;transform:translateX(100vw) rotate(90deg)}}
@media print and (orientation:landscape){.pw-page:not(.pw-side) .pw-in{width:99.8vh;height:100vw;--w:.998vh;transform-origin:0 0;transform:translateX(100vw) rotate(90deg)}}`;

function printEsc(text) { return String(text ?? '').replace(/[&<>"]/g, ch => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[ch])); }
function printPages(data, root) {
  const esc = printEsc, days = data.days, withTasks = data.withTasks !== false;
  const top = title => `<div class="pw-top"><b>${esc(title)}</b><span>${esc(data.range)}</span></div>`;
  const meal = m => `<div class="pw-meal">${m.label ? `<small>${esc(m.label)}</small>` : ''}<b>${esc(m.name)}</b>${m.sides.length ? `<span>${m.sides.map(esc).join(', ')}</span>` : ''}</div>`;
  const box = done => `<span class="pw-box${done ? ' on' : ''}"></span>`;
  const task = t => `<div class="pw-task">${box(t.done)}<span>${esc(t.text)}${t.note ? ` <small>${esc(t.note)}</small>` : ''}</span></div>`;
  const events = d => d.events.map(e => `<div class="pw-event">${esc(e)}</div>`).join('');
  const lines = '<div class="pw-lines"></div>';
  const notes = '<div class="pw-notes"><p class="pw-head">Notes</p>' + lines + '</div>';
  const also = data.also?.length ? `<div class="pw-foot"><b>Also this week:</b> ${data.also.map(esc).join(', ')}</div>` : '';
  const daily = data.daily?.length ? `<div class="pw-daily"><p class="pw-head">Daily tasks</p>${days.map(d => `<span>${esc(d.name.slice(0, 3))}</span>`).join('')}${data.daily.map(t => `<div>${esc(t.name)}</div>${t.days.map(on => on ? '<span class="pw-box"></span>' : '<i></i>').join('')}`).join('')}</div>` : '';

  /* Adds one page, shrinks its text until it fits, and says whether it did. */
  const add = (html, side, smallest) => {
    const page = document.createElement('div'); page.className = 'pw-page' + (side ? ' pw-side' : ''); page.innerHTML = `<div class="pw-in">${html}</div>`; root.append(page);
    const inner = page.firstElementChild, spots = side ? [...inner.children] : [inner];
    const fits = () => spots.every(e => e.scrollHeight <= e.clientHeight + 1 && e.scrollWidth <= e.clientWidth + 1);
    let k = 1; while (!fits() && k > smallest + .001) { k -= .04; inner.style.setProperty('--k', k.toFixed(2)); }
    return { page, fits: fits() };
  };
  /* Splits what doesn't fit over more pages: build(part) makes one page's html from a list of parts. */
  const spread = (parts, build, side, smallest) => {
    const made = add(build(parts), side, smallest);
    if (made.fits || parts.length < 2) return;
    made.page.remove(); const half = Math.ceil(parts.length / 2);
    spread(parts.slice(0, half), build, side, smallest); spread(parts.slice(half), build, side, smallest);
  };
  const rows = (list, small) => list.map(d => {
    const day = `<div class="pw-day"><b>${esc(d.name.slice(0, 3))}</b><span>${esc(d.date)}</span></div>`, first = small ? '3.6em' : '4.4em';
    const meals = `<div>${d.meals.map(meal).join('')}${withTasks ? '' : events(d)}</div>`, tasks = d.tasks.map(task).join('');
    if (!data.withMeals) return `<div class="pw-row" style="grid-template-columns:${first} ${small ? '1fr' : '1fr 34%'}">${day}<div>${events(d)}${tasks}${small ? lines : ''}</div>${small ? '' : `<div>${lines}</div>`}</div>`;
    return `<div class="pw-row" style="grid-template-columns:${first} ${small ? '1fr 1fr' : '1fr 1.15fr'}">${day}${meals}<div>${withTasks ? events(d) : ''}${tasks}${lines}</div></div>`;
  }).join('');
  const cell = d => `<div class="pw-cell"><div class="pw-name">${esc(d.name)}</div><div class="pw-date">${esc(d.date)}</div>
    <div class="pw-rules">${[...d.tasks, ...(data.daily || []).filter(t => t.days[days.indexOf(d)]).map(t => ({ text: t.name }))].map(t => `<div class="pw-rule"><div>${box(t.done)}<span>${esc(t.text)}</span></div></div>`).join('')}</div>
    <div class="pw-dinner">${d.meals.map(meal).join('')}</div><div class="pw-events">${d.events.map(esc).join('<br>')}</div></div>`;

  /* The shopping list: whole sections in two columns, evened out by height; a long section goes on in the next column. */
  const chunks = list => list.sections.flatMap(s => s.items.map((item, i) => ({ head: s.name, first: !i, item: typeof item === 'string' ? { text: item } : item })));
  const shopHtml = (title, list, blank, cols = 2) => {
    const block = part => { let out = '', now = null; for (const x of part) { if (x.head !== now) { out += (now === null ? '' : '</section>') + `<section><p class="pw-head">${esc(x.head)}${x.first ? '' : ' (continued)'}</p>`; now = x.head; } out += task(x.item); } return out + (out ? '</section>' : ''); };
    return top(title) + `<div class="pw-shop${cols > 2 ? ' is-narrow' : ''}">${share(list, cols, cols).map(part => `<div>${block(part)}</div>`).join('')}</div>` + (blank ? `<div class="pw-notes"><p class="pw-head">${esc(blank)}</p>${lines}</div>` : '');
  };
  /* Shares a list out over n columns or pages of about the same height. A heading weighs about two lines; a break goes where the
     parts are closest to even, at a new section when one is near. */
  const share = (list, n, cols) => {
    const wide = cols > 2 ? 24 : 34, weight = list.map(x => 1 + (x.first ? 2 : 0) + Math.floor((x.item.text.length + (x.item.note || '').length) / wide)), total = weight.reduce((a, b) => a + b, 0), cuts = [0];
    for (let c = 1; c < n; c++) {
      let sum = 0, at = list.length, best = Infinity;
      for (let i = 0; i <= list.length; i++) { const off = Math.abs(total * c / n - sum) + (i < list.length && !list[i].first ? 5 : 0); if (i >= cuts[c - 1] && off < best) { best = off; at = i; } sum += weight[i] || 0; }
      cuts.push(at);
    }
    return cuts.map((from, i) => list.slice(from, cuts[i + 1] ?? list.length));
  };
  /* A list on as few whole pages as it needs, about evenly full, with room to write on the last one. */
  const addList = list => {
    const all = chunks(list), cols = list.cols || 2;
    for (let n = 1; n <= all.length; n++) {
      const parts = share(all, n, cols).filter(part => part.length), made = parts.map((part, i) => add(shopHtml(list.title, part, i === parts.length - 1 && (list.also || 'Also buy'), cols), false, .8));
      if (made.every(x => x.fits) || n === all.length) return;
      made.forEach(x => x.page.remove());
    }
  };
  const shops = data.shop || [];

  if (data.layout === 'half') {
    // Every half is tried on its own first, so the page can be filled two by two.
    const halves = [], tryHalf = (parts, build, smallest) => {
      const made = add(`<div class="pw-half">${build(parts)}</div><div class="pw-half"></div>`, true, smallest); made.page.remove();
      if (made.fits || parts.length < 2) { halves.push(build(parts)); return; }
      const mid = Math.ceil(parts.length / 2); tryHalf(parts.slice(0, mid), build, smallest); tryHalf(parts.slice(mid), build, smallest);
    };
    tryHalf(days, part => top(data.title) + rows(part, true) + (part.includes(days[6]) ? also : ''), .72);
    for (const list of shops) tryHalf(chunks(list), part => shopHtml(list.title, part, 'Also buy'), .76);
    if (daily) halves.push(top('Daily tasks') + daily.replace('>Daily tasks<', '><') + notes);
    if (halves.length % 2) halves.push(top('Notes') + `<div class="pw-notes" style="margin-top:0">${lines}</div>`);
    for (let i = 0; i < halves.length; i += 2) add(`<div class="pw-half">${halves[i]}</div><div class="pw-half">${halves[i + 1]}</div>`, true, .6);
  } else {
    if (data.layout === 'grid') {
      const made = add(top(data.title) + `<div class="pw-grid">${days.slice(0, 4).map(cell).join('')}<div class="pw-cell"><div class="pw-name">Notes</div>${also}</div>${days.slice(4).map(cell).join('')}</div>`, false, .68);
      if (!made.fits) { made.page.remove(); data = { ...data, layout: 'list' }; }
    }
    if (data.layout !== 'grid' && days) spread(days, part => top(data.title) + rows(part) + (part.includes(days[6]) ? also + daily : ''), false, .66);
    for (const list of shops) addList(list);
  }
  /* Blank lines to write on fill the room that is left. */
  for (const e of root.querySelectorAll('.pw-lines')) { const n = Math.floor(e.clientHeight / 24); e.innerHTML = '<i></i>'.repeat(Math.max(0, n)); }
  /* The grid's lines and dinner boxes are level across the page: the boxes in a row are as tall as the tallest, and every day has the
     same number of lines, where a task on two lines of text takes two. */
  const cells = [...root.querySelectorAll('.pw-cell')].filter(c => c.querySelector('.pw-rules'));
  for (const group of [cells.slice(0, 4), cells.slice(4)]) {
    for (const name of ['.pw-dinner', '.pw-events']) { const parts = group.map(c => c.querySelector(name)), tall = Math.max(...parts.map(e => e.offsetHeight)), size = parts[0] && parseFloat(getComputedStyle(parts[0]).fontSize); for (const e of parts) e.style.minHeight = (tall / size).toFixed(2) + 'em'; }
    const rules = group.map(c => c.querySelector('.pw-rules')); if (!rules.length) continue;
    const line = parseFloat(getComputedStyle(rules[0]).fontSize) * 1.75, used = rules.map(e => [...e.children].reduce((n, x) => { const size = Math.max(1, Math.ceil((x.lastElementChild.offsetHeight - 2) / line)); x.style.gridRow = 'span ' + size; return n + size; }, 0));
    const count = Math.max(...used, Math.floor(Math.min(...rules.map(e => e.clientHeight)) / line));
    rules.forEach((e, i) => { e.style.gridTemplateRows = `repeat(${count},minmax(0,1fr))`; e.insertAdjacentHTML('beforeend', '<div class="pw-rule"><div><span class="pw-box"></span><span></span></div></div>'.repeat(count - used[i])); });
  }
}
/* Opens the phone's print screen. The pages stay until the next tap in the app, because Android draws them again when the paper
   or the printer is changed. noScreen() runs when the phone never opened its print screen (some installed apps, Chrome on iPhone). */
function clearPrintedWeek() {
  document.getElementById('printWeek')?.remove(); document.getElementById('printWeekStyle')?.remove(); document.body.classList.remove('pw-printing');
  if (clearPrintedWeek.title) { document.title = clearPrintedWeek.title; clearPrintedWeek.title = ''; }
}
function printWeek(data, noScreen) {
  clearPrintedWeek();
  const style = document.createElement('style'); style.id = 'printWeekStyle'; style.textContent = PRINT_CSS + '@page{margin:0}';
  const root = document.createElement('div'); root.id = 'printWeek'; root.className = 'is-measuring'; root.setAttribute('aria-hidden', 'true');
  document.head.append(style); document.body.append(root);
  for (const part of [data, ...(data.then || [])]) { const box = document.createElement('div'); root.append(box); part.draw ? part.draw(box) : printPages(part, box); root.append(...box.children); box.remove(); }
  root.className = '';
  document.body.classList.add('pw-printing'); clearPrintedWeek.title = document.title; document.title = `${data.title} ${data.range}`.trim();
  let opened = false; const seen = () => { opened = true; };
  window.addEventListener('beforeprint', seen, { once: true });
  const done = event => { if (document.querySelector('[data-print-help]')) return; for (const type of ['pointerdown', 'keydown']) document.removeEventListener(type, done, true); clearPrintedWeek(); };
  setTimeout(() => { for (const type of ['pointerdown', 'keydown']) document.addEventListener(type, done, true); }, 600);
  try { window.print(); } catch (_) {}
  setTimeout(() => { window.removeEventListener('beforeprint', seen); if (!opened && !document.hidden) noScreen(); }, 1500);
}
const PRINT_ICONS = {
  list: '<path d="M5 3h14v18H5z"/><path d="M8 7.5h8M8 12h8M8 16.500h8"/>',
  grid: '<path d="M5 3h14v18H5zM5 12h14M9.700 3v18M14.300 3v18"/>',
  half: '<path d="M3 5h18v14H3z"/><path d="M12 5v14" stroke-dasharray="2 2.200"/><path d="M5.700 9h3.600M5.700 12h3.600M5.700 15h3.600"/>'
};
const PRINT_LAYOUTS = [['list', 'List', 'Days down the page'], ['grid', 'Grid', 'A box to write in for each day'], ['half', 'Half page', 'Two halves to cut apart']];
const PRINT_HELP = 'Your phone didn’t open its print screen. Your pages are ready, so try one of these:';
const PRINT_HELP_STEPS = ['In a browser, open its menu or Share button and tap Print.', 'In the installed app, open this app in Chrome (or Safari on an iPhone) and tap Print there.'];
/* ---------- end of the printed pages ---------- */
