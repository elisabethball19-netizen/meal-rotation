/* O62 (Elisabeth 2026-12-31): freezer meals and spice mixes across Smorgas Board and Smorgas Chored.
   1. Recipes > three dots > Find freezer meals: looks through the saved recipes on the phone (no AI) for what freezes well, in three kinds. Since S460 a ticked one gets
      a recipe of its own, 'Freezer beef stew', in the group Freezer meals under Other groups: meal.freezerOf {version,source (the original's key, like a mix's), sourceName,
      kind, from, own (signatures), prep, total}. Its steps and ingredients are in two parts, 'Make ahead' and 'On the day'; planned on a day it shows, and asks groceries for,
      only the second (freezerDayMeal, freezerShopKeys). Until the person changes it, it follows the original (freezerRelink, run before every save).
      meal.freezerLine: the few words under its name in Smorgas Chored. meal.freezerNotes: the steps older versions kept on the original; freezerMoveOver turns them into a recipe.
   2. Smorgas Chored's 'Make freezer meals' or 'Make spice mixes' task lets the person choose from them. This app writes 'sharedHandoffV1:freezerAndMixes'
      {app:'meal-rotation',version:1,writtenAt,shopDay,meals:[{id,ids,name,on,line,kept,prep,total}],mixes:[{id,ids,name,on,line,state,kept,prep,total,again}],ticks:[{turn,id,done,at}]}.
      kept:false = only there because it is picked (no longer tagged); state 'low', 'new' (not made yet) or 'ok'; a mix's on: a meal that uses it is in rotation (S509: always true for someone who picks their own meals); shopDay a weekday, or '' for the first day of the week;
      prep and total the recipe's minutes, null when it has none (O64: Smorgas Chored's task takes the prep times).
      again {at,need,meal} (S512): the person chose to make it at that time (mixes chosen together have the same one); need: the day of the first planned meal the jar can't cover, '' when none is
      planned this week or next. Smorgas Chored then plans making it (planMixes in its js/cook.js). Gone once a new jar is made, or after that message's Undo.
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
 const marinated=/\bmarinat|\bmarinad/.test(steps)||/\bmarinade\b/.test(all)/* not 'marinated artichokes' */||/\b(?:refrigerate|fridge)\b[^.]{0,60}\b(overnight|up to (?:12|24) hours)/.test(steps)||/\b(overnight|up to (?:12|24) hours ahead|night before)\b/.test(steps);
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
  if(!meal.name||meal.spiceMix||meal._scheduledEditorDraft||meal.temporaryMeal||meal.leftoversCard||meal.deletedRecipe||meal.freezerOf||meal.cat&&meal.cat===freezerGroupName())continue;
  const key=sharedRecipeIdentity(meal);if(seen.has(key))continue;seen.add(key);
  const members=sharedRecipeMembers(meal).filter(m=>!m._scheduledEditorDraft),tagged=freezerKept(meal);
  /* dinners only: a recipe in no group counts when its name says it is one; sides, breads and other groups without turns don't */
  const dinner=members.some(m=>m.cat?(weekly?groupHasStatuses(m.cat):!mealInSideGroup(m)&&!spiceMixNamed(m)&&suggestMealRole(m)!=='side'):suggestMealRole(m)==='main');
  if(!tagged&&(!dinner||spiceMixNamed(meal)))continue;
  const check=freezerCheck(meal);if(!check.kind&&!tagged)continue;
  found.push({key,meal,check,tagged,part:spiceMixPart(meal),kind:!check.kind?'tagged':check.kind==='raw'?'raw':check.out.length?'most':'whole'});
 }
 return found.sort((a,b)=>a.part-b.part||String(a.meal.name).localeCompare(String(b.meal.name)));
}
/* ---- a freezer meal's own recipe (S460, Elisabeth 2026-12-31 and 2027-01-01) ---- */
const FREEZER_GROUP='Freezer meals',FREEZER_DAY=/^on the day\b/i,FREEZER_HEADS={make:'Make ahead',day:'On the day you eat it',items:'On the day:'};
function freezerSource(meal){const key=meal?.freezerOf?.source;return key&&meals.find(m=>!m.freezerOf&&!m.spiceMix&&!m._scheduledEditorDraft&&sharedRecipeIdentity(m)===key)||null}
function freezerRecipeOf(meal){if(!meal||meal.freezerOf)return null;const key=sharedRecipeIdentity(meal);return meals.find(m=>m.freezerOf?.source===key&&!m._scheduledEditorDraft)||null}
function freezerStatus(meal){const source=freezerSource(meal);return source&&sharedRecipeMembers(source).every(m=>recipeStatus(m)==='up-next')&&groupHasStatuses(source.cat)?'up-next':'rotation'}/* paused with the original */
function freezerSign(meal){return recipeContentSignature(meal)}
function freezerRecipeName(name){const text=String(name||'').trim(),words=text.split(/\s+/);if(/^freezer\b/i.test(text))return text+' (freezer)';
 /* 'Beef stew' becomes 'Freezer beef stew'; 'Beef Stew' and 'Korean beef' keep their capitals */
 const plain=/^[A-Z][a-z]+$/.test(words[0])&&words.slice(1).every(w=>!/^[A-Z]/.test(w))&&!/(?:ish|ese|ian|ican|ean|ench|eek|hai|ban|day)$/.test(words[0]);return 'Freezer '+(plain?text[0].toLowerCase()+text.slice(1):text)}
function freezerNameWords(line){const stop=/^(?:fresh|large|small|medium|whole|ground|dried|chopped|sliced|diced|minced|lean|boneless|skinless|optional|garnish|serving|taste|more|plus|with|from|cups?|cans?|cloves?|pounds?|ounces?|black|white|green|yellow|sweet|extra|virgin|kosher|sauce|chicken|beef|pork)$/;
 const words=spiceMixShortName(line).toLowerCase().replace(/[^a-z' -]/g,' ').split(/[\s-]+/).filter(w=>w.length>2&&!/^(?:the|and|for)$/.test(w)),main=words.filter(w=>!stop.test(w));return (main.length?main:words).map(w=>w.replace(/(?:es|s)$/,''))}
/* The recipe's own steps and ingredients in two parts. Everything stays cooked through before it is frozen: only sentences that add what is left out are changed. */
function freezerParts(meal,check){
 const lines=(Array.isArray(meal.ingredients)?meal.ingredients:[]).map(x=>String(typeof x==='string'?x:x?.text||'')),blocks=instructionBlocks(meal.instructions),split=t=>String(t||'').split(/(?<=[.!?])\s+(?=[A-Z\d¼½¾])/).map(x=>x.trim()).filter(Boolean);
 const raw=check.kind==='raw',outs=raw?[]:check.out||[],pasta='noodles|orzo|macaroni|penne|spaghetti|linguine|fettuccine|rigatoni|pasta',named=o=>o==='noodles'&&new RegExp('\\b('+pasta+')\\b','i').exec(lines.join('\n'))?.[1].toLowerCase()||o/* 'orzo', not 'noodles' */,left=freezerWords(outs.map(named)),them=outs.length>1||/s$/.test(left)?'them':'it',rx={potatoes:/\bpotato(?:es)?\b/i,noodles:new RegExp('\\b(?:'+pasta+')\\b','i')},isOut=t=>outs.some(o=>rx[o].test(t));
 const serve=/\bjust before serving\b|^(?:to serve|serve|enjoy|garnish|top (?:with|each)|sprinkle|ladle|divide|spoon)\b/i,make=[],day=[];let cooked=false,long=false,told=false;
 const all=blocks.flatMap(b=>b.type==='section'?[{head:b.text}]:split(b.text).map((text,i)=>({text,first:i===0}))),said=all.filter(x=>x.text);
 const soak=raw?all.findIndex(x=>x.text&&/\bmarinate\b|\bmarinating\b|\brefrigerate\b|\bovernight\b/i.test(x.text)):-1;let step=null,dayStep=null;
 all.forEach((x,i)=>{
  if(x.head){step=dayStep=null;(raw&&i>soak?day:make).push({type:'section',text:x.head});return}if(x.first)step=dayStep=null;let text=x.text;
  const later=raw?i>soak/* no step that marinates: freeze it first, then cook it as written */:serve.test(text)&&said.slice(said.indexOf(x)).every(y=>serve.test(y.text)||/^(?:enjoy|taste|season)\b/i.test(y.text));
  if(later){if(dayStep)dayStep.text+=' '+text;else day.push(dayStep={type:'step',text});return}
  if(isOut(text)){const rest=text.replace(/^(?:then )?(?:add|stir in|toss in|drop in|mix in|put in)\s+(?:the\s+)?[\w\s-]{0,30}?(?:potato(?:es)?|noodles|orzo|pasta|macaroni|penne|spaghetti|linguine|fettuccine|rigatoni)\b(?:\s*(?:,|and|then)\s*)*/i,'');
   if(rest!==text&&/^(?:\W*$|(?:simmer|cook|boil|bring|stir|bake|continue|reduce|let|cover|return|heat)\b)/i.test(rest)){const brief=/\b(\d+)\s*(?:minutes?|mins?)\b/i.exec(rest);if(long||!/[a-z]{3}/i.test(rest)||cooked&&brief&&Number(brief[1])<=15)return;text=rest[0].toUpperCase()+rest.slice(1)}else{text+=' Leave out the '+left+'.';told=true}}
  const time=/\b(\d+)[½¼¾]?(?:\s*(?:-|–|to)\s*\d+)?\s*(minutes?|mins?|hours?|hrs?)\b/i.exec(text);if(/\b(?:simmer|cook|bake|braise|roast)\b/i.test(text)&&time&&(/^h/i.test(time[2])||Number(time[1])>=45))long=true;if(/\b(?:simmer|cook|bake|braise|roast)\b/i.test(text)&&time&&(/^h/i.test(time[2])||Number(time[1])>=20))cooked=true;
  if(step)step.text+=' '+text;else make.push(step={type:'step',text})});
 const heads=list=>list.filter((x,i)=>x.type!=='section'||list[i+1]&&list[i+1].type!=='section'),box='write the date on ';
 if(raw)make.push({type:'step',text:'No need to wait: put the raw meat and its marinade in a freezer bag, press out the air, '+box+'it and freeze it flat.'});
 else if(check.kind==='whole')make.push({type:'step',text:(left&&!told?'Leave out the '+left+'. ':'')+'Cool it quickly in shallow containers, '+box+'them and freeze.'});
 else make.push({type:'step',text:'Freeze it the way the recipe says, with the date on it.'});
 const kept=make.filter(x=>x.type==='step').map(x=>x.text).join(' ').toLowerCase(),after=day.filter(x=>x.type==='step').map(x=>x.text).join(' ').toLowerCase(),has=(t,w)=>w.some(x=>new RegExp('\\b'+x.replace(/[^a-z]/g,'.')+'(?:es|s)?\\b').test(t));
 const today=line=>!syncIngredientHeading(line)&&(isOut(line)&&!/potato starch|sweet potato noodles/i.test(line)||/\b(?:for serving|to serve|garnish|for topping)\b/i.test(line)||(w=>w.length>0&&!has(kept,w)&&(has(after,w)||!raw&&/\b(?:parsley|cilantro|basil|dill|chives|scallions?|green onions?)\b/i.test(line)&&!/\bdried\b/i.test(line)))(freezerNameWords(line)));
 const fresh=lines.filter(today),ahead=lines.filter(l=>!today(l)).filter((l,i,list)=>!syncIngredientHeading(l)||list[i+1]&&!syncIngredientHeading(list[i+1]));
 const thaw={type:'step',text:'Thaw it in the fridge, starting the day before.'},first=raw?[{type:'step',text:thaw.text+(check.slow?' Never put it in the slow cooker frozen.':'')}]
  :[thaw,...(left?[{type:'step',text:'Cook the '+left+'.'},{type:'step',text:'Add '+them+' and heat everything to 165°F.'}]:[{type:'step',text:check.kind==='whole'?'Heat it to 165°F.':'Heat anything already cooked to 165°F.'}])];
 return {ingredients:[...ahead,...(fresh.length?[FREEZER_HEADS.items,...fresh]:[])],instructions:[{type:'section',text:FREEZER_HEADS.make},...heads(make),{type:'section',text:FREEZER_HEADS.day},...first,...heads(day)]};
}
function freezerBest(check){return check.kind==='raw'?freezerText(check).split('\n').at(-1):check.kind==='whole'?'Best within 2–3 months (FoodSafety.gov).':''}
function freezerGroupName(){return meals.find(m=>m.freezerOf&&m.cat)?.cat||cats.find(c=>String(c).trim().toLowerCase()===FREEZER_GROUP.toLowerCase())||''}
function freezerGroupReady(){let group=freezerGroupName();if(group)return group;group=FREEZER_GROUP;cats.push(group);const gid=groupIdentity(group,true),values=JSON.parse(localStorage.getItem(GROUP_ROTATION_KEY)||'{}');values[gid]=false;localStorage.setItem(GROUP_ROTATION_KEY,JSON.stringify(values));return group}
function makeFreezerRecipe(source,check=freezerCheck(source)){/* no Undo step or save of its own */
 const parts=freezerParts(source,check),own=source.freezerNotes&&source.freezerNotes!==freezerText(check)?String(source.freezerNotes).trim():'',name=freezerRecipeName(source.name);
 const thaw=String(name),meal={id:id++,cat:freezerGroupReady(),name,rotation:false,recipeStatus:'up-next',prep:'',cook:'',total:'',url:'',...parts,notes:own||freezerBest(check)||undefined,labels:[allRecipeLabels().find(t=>labelKey(t)===labelKey(FREEZER_TAG))||FREEZER_TAG],groceryDefaultAll:true,freezerLine:freezerLine(check)||undefined,
  /* its own thaw reminder; a raw one is already in its marinade, so no reminder to marinate */
  makeAheadTasks:[{id:'freezer-thaw',description:'Thaw '+thaw,daysBefore:1},...['marinating','sourdough-feed','sourdough-bread'].map(kind=>({id:'automatic-prep:'+kind+':v1',autoPrep:kind,autoSuppressed:true,autoSuppressedAt:new Date().toISOString(),description:'',daysBefore:0}))]};
 meal.freezerOf={version:1,source:sharedRecipeIdentity(source),sourceName:String(source.name||''),kind:check.kind||'own',count:meal.ingredients.length,from:freezerSign(source),own:freezerSign(meal),prep:cookMinutes(source.prep),total:cookMinutes(mealTotalMinutes(source))};
 meals.push(meal);assignSharedRecipeFields(source,{freezerMade:true,freezerNotes:undefined,freezerLine:undefined});return meal;
}
/* Before every save: the link follows a recipe whose key changed, and an untouched freezer recipe follows its original. */
function freezerRelink(now=k=>k){
 for(const m of meals){const f=m.freezerOf;if(!f||m._scheduledEditorDraft)continue;if(!f.source)continue;const key=now(f.source);if(key!==f.source)m.freezerOf={...m.freezerOf,source:key};
  const source=freezerSource(m);if(!source||typeof editId!=='undefined'&&editId!==null)continue;const o=m.freezerOf,next={...o,prep:cookMinutes(source.prep),total:cookMinutes(mealTotalMinutes(source))};
  if(source.name!==o.sourceName){if(m.name===freezerRecipeName(o.sourceName)){const was=m.name;m.name=freezerRecipeName(source.name);m.makeAheadTasks=(m.makeAheadTasks||[]).map(t=>t?.description==='Thaw '+was?{...t,description:'Thaw '+m.name}:t)}next.sourceName=String(source.name||'')}
  const sign=freezerSign(source);if(sign!==o.from){next.from=sign;if(freezerSign(m)===o.own){const check=freezerCheck(source);if(check.kind){Object.assign(m,freezerParts(source,check));next.kind=check.kind;if(freezerLine(check))m.freezerLine=freezerLine(check);else delete m.freezerLine;next.count=m.ingredients.length;next.own=freezerSign(m)}}}
  if(JSON.stringify(next)!==JSON.stringify(o))m.freezerOf=next}
}
/* Once: freezer steps that older versions kept on the original become its freezer recipe. */
function freezerMoveOver(){
 if(typeof mealPersistence!=='undefined'&&(mealPersistence.paused||mealPersistence.recovery)||editId!==null)return;const seen=new Set();let n=0;
 for(const meal of [...meals]){if(!meal.freezerNotes||meal.freezerOf||meal.spiceMix||meal._scheduledEditorDraft||meal.temporaryMeal||meal.deletedRecipe)continue;const key=sharedRecipeIdentity(meal);if(seen.has(key))continue;seen.add(key);if(freezerRecipeOf(meal))continue;makeFreezerRecipe(meal);n++}
 if(n){persist();if(typeof masterCategoriesView!=='undefined'&&masterCategoriesView&&!recipeViewer&&!document.querySelector('[role="dialog"]'))renderList({readOnly:true})}
}
/* What a freezer recipe is on the day it is planned: the frozen meal itself, the fresh things and the second part of its steps. */
/* where the fresh things begin; without the heading, what was added after the recipe was made */
function freezerDayStart(meal){const lines=(Array.isArray(meal.ingredients)?meal.ingredients:[]).map(String),at=lines.findIndex(l=>FREEZER_DAY.test(syncIngredientHeading(l)||''));return at<0?meal.freezerOf?.count??lines.length:at+1}
function freezerDayLines(meal){return (Array.isArray(meal.ingredients)?meal.ingredients:[]).map(String).slice(freezerDayStart(meal))}
function freezerDayMeal(meal){const blocks=instructionBlocks(meal.instructions),at=blocks.findIndex(b=>b.type==='section'&&FREEZER_DAY.test(b.text));return {...meal,ingredients:[meal.name+', thawed',...freezerDayLines(meal)],instructions:at<0?meal.instructions:blocks.slice(at)}}
function freezerShopKeys(meal,keys){const fresh=new Set(freezerDayLines(meal).map(ingredientKey));return keys.filter(line=>fresh.has(ingredientKey(line)))}
function freezerLinkCard(kicker,meal,icon){
 const go=document.createElement('button'),words=document.createElement('span'),small=document.createElement('small');go.type='button';go.className='freezer-link';small.textContent=kicker;words.append(small,meal.name||'Untitled meal');
 go.innerHTML='<svg viewBox="0 0 24 24" aria-hidden="true">'+icon+'</svg><svg viewBox="0 0 24 24" aria-hidden="true"><path d="m9 6 6 6-6 6"/></svg>';go.insertBefore(words,go.lastChild);go.onclick=()=>openLinkedRecipeTab(meal);return go;
}
const FREEZER_BOOK='<path d="M12 6c-2-1.500-5-2-8-1.500V18c3-.5 6 0 8 1.500 2-1.500 5-2 8-1.500V4.500C17 4 14 4.500 12 6zM12 6v13.500"/>';
function appendFreezerLink(destination,meal){/* right above Notes, on both (her marked picture, 2027-01-01) */
 const source=freezerSource(meal),own=source?null:freezerRecipeOf(meal);if(source)destination.append(freezerLinkCard('Made from',source,FREEZER_BOOK));else if(own)destination.append(freezerLinkCard('Freezer recipe',own,FREEZER_ICON));
}
function saveFreezerMeals(rows){/* rows: [{meal,check,on}], all changes in one Undo step */
 const has=r=>!!freezerRecipeOf(r.meal),add=rows.filter(r=>r.on&&!has(r)),drop=rows.filter(r=>!r.on&&freezerKept(r.meal));if(!add.length&&!drop.length)return 0;
 const before=captureState(),state=JSON.parse(before);state.scaleUndo=JSON.parse(JSON.stringify(occurrenceScales));
 try{const gone=drop.map(r=>freezerRecipeOf(r.meal)).filter(Boolean).map(m=>String(m.id)),top=history.at(-1);if(gone.length&&deleteRecipesToBin({ids:gone,reason:'cleanup'})===false)throw Error('A freezer recipe could not be removed.');
  for(const {meal}of drop)assignSharedRecipeFields(meal,{labels:recipeLabels(meal).filter(t=>!/^freez(?:er|able)\b/i.test(t)),freezerMade:undefined,freezerNotes:undefined,freezerLine:undefined});
  for(const {meal,check}of add)makeFreezerRecipe(meal,check);
  if(history.at(-1)!==top)history[history.length-1]=JSON.stringify(state);else snapshot(JSON.stringify(state));persist()}catch(e){restoreState(JSON.parse(before));persist();throw e}
 return add.length+drop.length;
}
/* Counts as a freezer meal: it has a freezer recipe, or only the tag so far. */
function freezerKept(meal){return !!freezerRecipeOf(meal)||freezerTagged(meal)&&!meal.freezerMade}
function openFreezerMeals(){
 const d=recipeBulkDialog('Find freezer meals',null,true);d.overlay.classList.add('spice-mix-dialog','freezer-dialog');
 const intro=document.createElement('p'),body=document.createElement('div');intro.className='muted spice-mix-intro';intro.textContent='Each one you pick gets its own freezer recipe, in the Freezer meals group.';body.className='spice-mix-body';d.panel.append(intro,body);
 const found=freezerFindings(),rows=found.map(f=>({...f,on:f.tagged})),save=document.createElement('button'),x=document.createElement('button');
 const line=(cls,text)=>{const p=document.createElement('p');p.className=cls;p.textContent=text;return p},dirty=()=>rows.some(r=>r.on!==r.tagged||r.on&&!freezerRecipeOf(r.meal)),sync=()=>{save.disabled=!dirty()};
 for(const [kind,title]of FREEZER_KINDS){const list=rows.filter(r=>r.kind===kind);if(!list.length)continue;body.append(line('group-ideas-kind',title));let paused=false;
  for(const r of list){if(r.part===1&&!paused){paused=true;body.append(line('freezer-part muted','Paused'))}
   const label=document.createElement('label'),check=document.createElement('input'),words=document.createElement('span'),name=document.createElement('span');label.className='recipe-bulk-choice freezer-row';label.dataset.mealId=String(r.meal.id);check.type='checkbox';check.checked=r.on;check.onchange=()=>{r.on=check.checked;sync()};name.textContent=r.meal.name;words.append(name);
   const more=kind==='most'?freezerLine(r.check):r.check.kind==='own'?'The recipe says how':'';if(more){const small=document.createElement('small');small.className='muted';small.textContent=more;words.append(small)}
   label.append(check,words);body.append(label)}}
 if(!rows.length)body.append(line('tidy-none','No freezer meals found. They come from recipes with steps, like soups, stews, casseroles and marinated meat.'));
 const actions=document.createElement('div');actions.className='meal-unified-actions';save.type=x.type='button';save.className='spice-mix-save';setIconButton(save,'save','Save freezer meals');setIconButton(x,'cancel','Close Find freezer meals');x.onclick=()=>d.close();
 save.onclick=()=>{try{saveFreezerMeals(rows)}catch(e){showAppMessage('The freezer meals could not be saved: '+e.message);return}const n=rows.filter(r=>r.on).length,group=freezerGroupName();d.close();
  /* like the mixes: show where they went */if(n&&group&&masterCategoriesView){setRecipesTab('groups');masterExpansionInitialized=true;masterExpandedCategories.add(group)}renderList({readOnly:true});
  if(n&&group&&masterCategoriesView){const reveal=()=>[...document.querySelectorAll('.master-category-card')].find(c=>c.dataset.category===group)?.scrollIntoView({block:'start'});requestAnimationFrame(()=>requestAnimationFrame(reveal));setTimeout(reveal,350)}
  aiToast(n?n+(n===1?' freezer recipe is':' freezer recipes are')+' in '+(group||FREEZER_GROUP)+'.':'No freezer meals now.')};
 actions.append(...(rows.length?[save]:[]),x);d.panel.append(actions);sync();
}
/* ---- what the two apps tell each other ---- */
/* Kept here: {ticks:{'turn|id':{done,at}} taps in this app, made:{'turn|id':{day,prev}} mixes counted as made, shop:{turn:[ids]} Shopping List offers already answered} */
function cookTasks(){try{const v=JSON.parse(localStorage.getItem(COOK_TASKS_KEY)||'{}'),o=x=>x&&typeof x==='object'&&!Array.isArray(x)?x:{};return {ticks:o(v.ticks),made:o(v.made),shop:o(v.shop)}}catch(e){return {ticks:{},made:{},shop:{}}}}
function saveCookTasks(next){localStorage.setItem(COOK_TASKS_KEY,JSON.stringify(next))}
function readCookPicks(){try{const h=JSON.parse(localStorage.getItem(COOK_PICKS_KEY)||'null');if(!h||h.app!=='task-planner'||h.version!==1||!Array.isArray(h.turns))return [];
 return h.turns.filter(t=>t&&typeof t.id==='string'&&t.id&&Array.isArray(t.picks)).map(t=>({id:t.id,kind:t.kind==='mixes'?'mixes':'meals',date:/^\d{4}-\d{2}-\d{2}$/.test(t.date)?t.date:'',picks:t.picks.filter(p=>p&&typeof p.id==='string'&&p.id).map(p=>({id:p.id,done:p.done===true,at:typeof p.at==='string'?p.at:''}))}))}catch(e){return []}}
function cookPickRecipe(id){const m=meals.find(m=>String(m.id)===String(id)&&!m._scheduledEditorDraft&&!m.deletedRecipe);return m&&freezerRecipeOf(m)||m||null}/* picked before S460: the original, now its freezer recipe */
function cookPickDone(turn,pick,tasks=cookTasks()){const own=tasks.ticks[turn.id+'|'+pick.id];return own&&own.at>=pick.at?own.done===true:pick.done}
function cookMixStock(mix){
 if(!mix.spiceMix?.stock)return {state:'new',line:''};const left=spiceMixLeftTsp(mix),one=spiceMixOneUseTsp(mix),low=!mix.spiceMix.stock.unknown&&(left<=0||one>0&&left-spiceMixPlannedTsp(mix)<one-.001);
 return low?{state:'low',line:left>0?'About '+spiceMixAmountText(left)+' left':'None left'}:{state:'ok',line:'Made '+new Date(mix.spiceMix.stock.made+'T12:00:00').toLocaleDateString(undefined,{month:'short',day:'numeric'})};
}
/* A recipe's minutes as a whole number, or null when it has none. */
function cookMinutes(v){const n=Math.round(Number(v));return n>0?n:null}
function cookShare(){
 const picked=new Set(readCookPicks().flatMap(t=>t.picks.map(p=>p.id))),seen=new Set(),out={meals:[],mixes:[]};
 for(const meal of meals){if(!meal.name||meal._scheduledEditorDraft||meal.temporaryMeal||meal.leftoversCard||meal.deletedRecipe)continue;const key=sharedRecipeIdentity(meal);if(seen.has(key))continue;if(freezerRecipeOf(meal))continue;const source=freezerSource(meal);
  const ids=[...sharedRecipeMembers(meal),...(source?sharedRecipeMembers(source):[])].map(m=>String(m.id)),kept=!!meal.spiceMix||!!meal.freezerOf||!!meal.cat&&meal.cat===freezerGroupName()||freezerKept(meal);if(!kept&&!ids.some(id=>picked.has(id)))continue;seen.add(key);
  const row={id:ids[0],ids,name:String(meal.name),on:meal.spiceMix?!appPlansMeals()||spiceMixStatus(meal)==='rotation':meal.freezerOf?freezerStatus(meal)==='rotation':spiceMixPart(meal)!==1,kept,prep:cookMinutes(meal.prep)??meal.freezerOf?.prep??null,total:cookMinutes(mealTotalMinutes(meal))??meal.freezerOf?.total??null};
  if(meal.spiceMix){let stock={state:'ok',line:''};try{stock=cookMixStock(meal)}catch(e){}const at=meal.spiceMix.again;let need=null;if(at)try{need=spiceMixNeed(meal)}catch(e){}out.mixes.push({...row,...stock,...(at?{again:{at,need:need?.date||'',meal:need?.name||''}}:{})})}else out.meals.push({...row,line:String(meal.freezerLine||'')})}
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
  if(done){const at=tasks.ticks[key]?.at>pick.at?tasks.ticks[key].at:pick.at,day=cookingLocalDate(at?new Date(at):new Date());
   const prev=JSON.parse(JSON.stringify(mix.spiceMix));if(!(prev.stock?.made>day))mix.spiceMix={...mix.spiceMix,buyAsked:true,again:undefined,stock:spiceMixJar(mix,recipeDefaultMultiplier(mix.id),day)};tasks.made[key]={day,prev}}
  else{const s=mix.spiceMix.stock;if(s&&s.made===made.day&&!(s.uses||[]).length){const {stock,buyAsked,again}=made.prev||{};const next={...mix.spiceMix};if(stock)next.stock=stock;else delete next.stock;if(buyAsked)next.buyAsked=buyAsked;else delete next.buyAsked;if(again)next.again=again;else delete next.again;mix.spiceMix=next}delete tasks.made[key]}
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
setTimeout(()=>{try{freezerMoveOver()}catch(e){}try{tidyCookTasks()}catch(e){}refreshCookTasks()},1300);
/* ---- a recipe opened from the task ---- */
/* The turn a recipe was opened for, or null: only on the day it was opened, and while Smorgas Chored still has that pick. */
function viewedCookPick(v,meal){const open=v?.cookTurn;if(!open||open.day!==cookingLocalDate(new Date())||![...sharedRecipeMembers(meal),...(freezerSource(meal)?sharedRecipeMembers(freezerSource(meal)):[])].some(m=>String(m.id)===open.recipe))return null;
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
  return {turn,recipes:turn.picks.filter(p=>!answered.has(p.id)&&!cookPickDone(turn,p,tasks)).map(p=>({id:p.id,meal:cookPickRecipe(p.id)})).filter(r=>r.meal&&!r.meal.spiceMix?.again/* S512: its ingredients were just added */&&cookShopLines(r.meal).length)}}).filter(x=>x.recipes.length);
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
/* recipes: [{meal}]; each ingredient line with the recipe it is from */
function cookGrocerySources(recipes){
 return recipes.flatMap(({meal})=>{const fresh=new Set(meal.freezerOf?freezerDayLines(meal).map(l=>String(l).trim()):[]),later=freezerCheck(meal),factor=meal.spiceMix?recipeDefaultMultiplier(meal.id):recipeBaseMultiplier(meal.id);return cookShopLines(meal).map(line=>({meal,line,factor,
  onDay:fresh.has(line)||!meal.spiceMix&&!meal.freezerOf&&!!meal.freezerLine&&/^Add the /.test(meal.freezerLine)&&(later.out.includes('potatoes')&&/\bpotato(?:es)?\b/i.test(line)||later.out.includes('noodles')&&/\b(?:noodles|pasta|macaroni|penne|spaghetti|linguine|fettuccine|rigatoni)\b/i.test(line))}))});
}
function openCookGroceries(turn,recipes,refresh){
 const sources=cookGrocerySources(recipes);
 openAddRecipeToGroceries(null,1,{title:turn.kind==='mixes'?'Groceries for spice mixes':'Groceries for freezer meals',lines:sources.map(s=>s.line),sources,onConfirm:chosen=>{
  const before=manualGroceryItems(),added=chosen.map(r=>({id:newGroceryId('manual'),text:r.text,checked:false,...(r.source?{recipeId:String(r.source.meal.id),recipeName:r.source.meal.name||''}:{})})),undo=JSON.parse(captureState());undo.manualGroceriesUndo=before;undo.cookShopUndo=cookTasks().shop;
  try{saveManualGroceryItems([...before,...added]);answerCookShop(turn,recipes.map(r=>r.id))}catch(e){showAppMessage('Could not add to your shopping list. '+e.message);return}
  snapshot(JSON.stringify(undo));refresh();renderList({readOnly:true});aiToast(added.length+(added.length===1?' ingredient was':' ingredients were')+' added to your shopping list.')}});
}
/* S514: the mixes picked in Make spice mixes (ui.js): one list of ingredients. Its check is the yes to all of them, also with none switched on (everything is at home). They share one
   time (again), which Smorgas Chored puts in one task. The ones left out are not asked again for meals up to that day. */
function openMixGroceries(mixes,left,to){
 const sources=cookGrocerySources(mixes.map(meal=>({meal}))),finish=chosen=>{
  const before=manualGroceryItems(),undo=JSON.parse(captureState()),at=new Date().toISOString(),added=chosen.map(r=>({id:newGroceryId('manual'),text:r.text,checked:false,...(r.source?{recipeId:String(r.source.meal.id),recipeName:r.source.meal.name||''}:{})}));undo.manualGroceriesUndo=before;
  if(added.length)try{saveManualGroceryItems([...before,...added])}catch(e){showAppMessage('Could not add to your shopping list. '+e.message);return}
  for(const mix of mixes)mix.spiceMix={...mix.spiceMix,again:at,...(mix.spiceMix.stock?{stock:{...mix.spiceMix.stock,lowAsked:true}}:{})};for(const mix of left)spiceMixSkip(mix,to);
  snapshot(JSON.stringify(undo));persist();renderList({readOnly:true});
  const words=[added.length?added.length+(added.length===1?' ingredient was':' ingredients were')+' added to your shopping list.':'',choredInUse()?'Smorgas Chored will plan a day to make '+(mixes.length===1?'the mix.':'the mixes.'):''].filter(Boolean).join(' ');if(words)aiToast(words)};
 if(!sources.length){finish([]);return}
 openAddRecipeToGroceries(null,1,{title:'Groceries for spice mixes',lines:sources.map(s=>s.line),sources,emptyOk:true,onConfirm:finish});
}
/* ---- Settings > Groceries > Shopping day ---- */
function shopDay(){try{const day=localStorage.getItem(SHOP_DAY_KEY);return weekdays.includes(day)?day:''}catch(e){return ''}}

function choredInUse(){try{return [TASK_CALENDAR_KEY,COOK_PICKS_KEY].some(k=>localStorage.getItem(k)!==null)}catch(e){return false}}
function populateShopDaySetting(parent){
 const chored=choredInUse();if(!chored&&!meals.some(m=>m.spiceMix&&!m._scheduledEditorDraft))return;/* without either it would do nothing */
 const row=document.createElement('button'),copy=document.createElement('span'),text=document.createElement('span'),help=document.createElement('small'),note=document.createElement('small');row.type='button';row.className='settings-display-option settings-swipe-option settings-shop-day';copy.className='settings-display-option-copy';text.textContent='Shopping day';help.className=note.className='settings-display-option-help';
 const choices=[['','First day of my week'],...orderedDays().map(d=>[d,d])],draw=()=>{help.textContent=choices.find(([k])=>k===shopDay())[1];help.insertAdjacentHTML('beforeend','<svg class="settings-swipe-chevron" viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m6 9 6 6 6-6"/></svg>')};
 note.textContent=!chored?'Your to-do list shows spice mixes to make from the day before.':'Smorgas Chored asks about freezer meals and spice mixes the day before. In a week with a groceries task there, that task’s day counts.';draw();copy.append(text,help,note);row.append(copy);
 row.onclick=()=>obPick('Shopping day',shopDay(),choices,day=>{try{if(day)localStorage.setItem(SHOP_DAY_KEY,day);else localStorage.removeItem(SHOP_DAY_KEY)}catch(e){}draw();writeCookShare();renderTodayTodo()});parent.append(row);
}
/* end of freezer.js */
