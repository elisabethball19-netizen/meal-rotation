/* First-run UI and compact sample data. Classic script; no dependency or build step. */
const ONBOARDING_SAMPLE_KEY='mealRotationSampleWeekLoadedV1';
const ONBOARDING_DISMISSED_KEY='mealRotationOnboardingHintDismissedV1';
let onboardingStarting=false,onboardingHintDismissed=false;
try{onboardingHintDismissed=window.localStorage.getItem(ONBOARDING_DISMISSED_KEY)==='true'}catch(_){}

function onboardingHasAssignments(value){
 return !!value&&typeof value==='object'&&Object.values(value).some(items=>
  (Array.isArray(items)?items:[items]).some(item=>typeof item==='string'&&item.trim()&&item!==EMPTY_DAY_ASSIGNMENT));
}
function isOnboardingZeroState(){
 if(mealPersistence.paused||cats.some(c=>c!=='Sides')||meals.length||onboardingHasAssignments(weekdayCategories))return false;
 if(setupStage())return false; // v540: setup already run
 try{
  // Re-read persisted data as well as memory: a second tab may have added recipes.
  const raw=window.localStorage.getItem('mealRotationDataV1');
  if(raw!==null){
   const core=JSON.parse(raw);
   if(!Array.isArray(core.cats)||!Array.isArray(core.meals)||core.cats.some(c=>c!=='Sides')||core.meals.length)return false;
  }
  const assignments=JSON.parse(window.localStorage.getItem('mealRotationWeekdayCategoriesV1')||'null');
  const plans=JSON.parse(window.localStorage.getItem('mealRotationPlansV1')||'null');
  if(onboardingHasAssignments(assignments))return false;
  if(plans!==null&&!Array.isArray(plans.plans))return false;
  return !(plans?.plans||mealPlans).some(plan=>
   onboardingHasAssignments(plan.weekdayCategories)||
   Object.keys(plan.weekdayMealOverrides||{}).length||
   Object.keys(plan.occasionalMeals||{}).length||
   Object.values(plan.weekSchedule?.slots||{}).some(slot=>slot?.kind==='once'));
 }catch(_){return false} // Unreadable storage is recovery, never permission to seed.
}
function sampleWeekBackup(){
 const groups=['Quick Pasta','Sheet Pan','Tacos & Bowls','Stir-Fry','Slow Cooker / Soup','Leftovers / Takeout','Grill / Skillet'];
 const rows=[
  ['Quick Pasta','Tomato & chickpea pasta',['200 g pasta','1 can chickpeas, drained','1 can chopped tomatoes','1 tbsp olive oil'],
   ['Boil pasta until tender.','Warm oil, tomatoes and chickpeas for 10 minutes. Toss with drained pasta.']],
  ['Quick Pasta','Lemon pea pasta',['200 g pasta','1 cup frozen peas','1 lemon','2 tbsp olive oil'],
   ['Boil pasta; add peas for the final 2 minutes.','Drain, reserving a little water. Toss with oil, lemon zest and juice.']],
  ['Sheet Pan','Sheet-pan chicken & potatoes',['2 chicken thighs','2 potatoes, diced small','2 carrots, sliced','1 tbsp olive oil','1 tsp paprika'],
   ['Heat oven to 220°C / 425°F. Toss everything with oil and paprika on a sheet pan.','Roast for 30–40 minutes, until potatoes are tender and chicken reaches 74°C / 165°F.']],
  ['Tacos & Bowls','Black bean taco bowls',['1 can black beans, drained','1 cup dry rice','1 cup salsa','1 avocado'],
   ['Cook rice according to the package.','Heat beans with salsa. Serve over rice with sliced avocado.']],
  ['Tacos & Bowls','Easy turkey tacos',['250 g ground turkey','1 tsp ground cumin','6 small tortillas','1 cup shredded cabbage','1/2 cup salsa'],
   ['Cook turkey with cumin in a skillet until it reaches 74°C / 165°F.','Fill warm tortillas with turkey, cabbage and salsa.']],
  ['Stir-Fry','Ginger tofu & broccoli',['250 g firm tofu, cubed','2 cups broccoli florets','1 tbsp oil','2 tbsp soy sauce','1 tsp grated ginger','1 cup dry rice'],
   ['Cook rice according to the package.','Brown tofu in oil. Add broccoli and a splash of water; cover for 4 minutes. Stir in soy sauce and ginger; serve with rice.']],
  ['Slow Cooker / Soup','One-pot lentil & tomato soup',['1 can lentils, drained','1 can chopped tomatoes','2 cups vegetable stock','2 carrots, diced','1 tsp dried herbs'],
   ['Put all ingredients in a pot and bring to a boil.','Simmer for 20 minutes, until carrots are tender. Serve with bread if you like.']],
  ['Leftovers / Takeout','Leftover veggie rice & eggs',['2 cups cooked rice, promptly chilled','2 eggs','1 cup frozen mixed vegetables','1 tbsp oil','1 tbsp soy sauce'],
   ['Use refrigerated rice within 24 hours. Heat oil and cook vegetables in a skillet.','Add rice and stir until steaming hot throughout. Push aside, scramble eggs until set, then mix with soy sauce.']],
  ['Grill / Skillet','Skillet lemon chicken',['2 chicken breasts, sliced thin','1 lemon','1 tbsp olive oil','2 cups green beans'],
   ['Brown chicken in oil, turning until it reaches 74°C / 165°F. Remove to a plate.','Add green beans and a splash of water. Cover for 5 minutes, then return chicken and finish with lemon juice.']]
 ];
 const sampleMeals=rows.map(([cat,name,ingredients,steps],index)=>({
  id:index+1,cat,name,rotation:true,ingredients,
  instructions:steps.map(text=>({type:'step',text}))
 }));
 const dayGroups=[groups[0],groups[2],groups[1],groups[3],groups[6],groups[4],groups[5]];
 const assignments=Object.fromEntries(weekdays.map((day,index)=>[day,[dayGroups[index]]]));
 // Preserve plan names, other tabs, settings and opaque extension records.
 const plans=JSON.parse(JSON.stringify(mealPlans));
 const plan=plans.find(item=>item.id===activePlanId);
 if(!plan)throw Error('The active meal plan could not be found.');
 plan.weekdayCategories=assignments;plan.weekdayMealOverrides={};plan.weekdayRecipeFilters={};
 /* v840 (S206): keep the app's Sides group, so a reload does not warn that the saved Sides group is missing */
 const sidesGroup=typeof builtinSidesGroup==='function'?builtinSidesGroup():null,sampleCats=sidesGroup&&!groups.includes(sidesGroup)?[...groups,sidesGroup]:groups;
 const storage={...captureBackupStorage(),
  mealRotationDataV1:JSON.stringify({cats:sampleCats,active:groups[0],meals:sampleMeals}),
  mealRotationWeekdayCategoriesV1:JSON.stringify(assignments),
  mealRotationWeekdayMealOverridesV1:'{}',
  mealRotationWeekdayRecipeFiltersV1:'{}',
  mealRotationPlansV1:JSON.stringify({plans,activeId:activePlanId}),
  [ONBOARDING_SAMPLE_KEY]:'true'
 };
 return {version:2,cats:sampleCats,active:groups[0],meals:sampleMeals,
  weekdayCategories:assignments,weekdayMealOverrides:{},
  mealPlans:{plans,activeId:activePlanId},storage};
}
function quickStartSampleWeek(){
 if(onboardingStarting)return false;
 const status=document.getElementById('onboardingStatus');
 if(!isOnboardingZeroState()){
  if(status)status.textContent='Your library already has data. Nothing was changed.';
  return false;
 }
 onboardingStarting=true;
 try{
  const backup=sampleWeekBackup();
  validateBackupCore(backup);validateBackupStorage(backup.storage);
  if(!isOnboardingZeroState())throw Error('Your library changed. Nothing was added.');
  restoreBackupStorage(backup.storage,{id:'onboarding-sample-week',kind:'onboarding',ownerId:null,retry:quickStartSampleWeek});
  cats=backup.cats;active=backup.active;meals=backup.meals;id=meals.length+1;
  mealPlans=backup.mealPlans.plans;weekdayCategories=backup.weekdayCategories;
  weekdayMealOverrides={};weekdayRecipeFilters={};
  showTop=true;allMealsActive=false;groceryTabActive=false,aiTabActive=false;editId=null;menuCat=null;
  render();
  const heading=document.querySelector('#list .view-page-title');if(heading){heading.tabIndex=-1;heading.focus({preventScroll:true})}
  return true;
 }catch(error){
  if(status)status.textContent='The sample week was not loaded. '+error.message+' Free some storage and try again.';
  return false;
 }finally{onboardingStarting=false}
}
// v540 (onboarding plan A/B, her go 2026-12-01): first-run setup. Welcome -> which nights -> any regular nights (theme nights)
// -> which night -> groups are created (themes + "Dinners" for the other cooking nights) -> Add your recipes. Imports go to
// Dinners until setup is done; a Meals banner finishes it ("Here's your week" -> See groceries).
const SETUP_KEY='mealRotationSetupV1',SETUP_THEMES=['Tacos','Pasta','Soup','Slow cooker','Stir-fry','Pizza','Breakfast for dinner','Leftovers','Asian','Curry','Casserole','Burgers','Sandwiches','Salads','Grill','Sheet pan','Rice bowls','Fish','Meatless'];
function setupStage(){try{return JSON.parse(window.localStorage.getItem(SETUP_KEY)||'{}').stage||''}catch(_){return ''}}
function setSetupStage(stage){try{const old=JSON.parse(window.localStorage.getItem(SETUP_KEY)||'{}');window.localStorage.setItem(SETUP_KEY,JSON.stringify({...old,stage,...(old.at?{}:{at:cookingLocalDate(new Date())})}))}catch(_){}}
// v547: the week setup ran in shows full cards for its earlier days (no compact past days until the second week).
function setupWeekHas(date){let at='';try{at=JSON.parse(window.localStorage.getItem(SETUP_KEY)||'{}').at||''}catch(_){}if(!at||!date)return false;const d=new Date(at+'T12:00:00');while(weekdays[(d.getDay()+6)%7]!==startWeekday)d.setDate(d.getDate()-1);const start=cookingLocalDate(d);d.setDate(d.getDate()+7);return date>=start&&date<cookingLocalDate(d)}
// v567: the first grocery list covers only the setup week's days from the setup date on.
function setupGroceryFrom(){try{return JSON.parse(window.localStorage.getItem(SETUP_KEY)||'{}').at||''}catch(_){return ''}}
function onboardingImportGroup(){return setupStage()==='recipes'&&cats.includes('Dinners')?'Dinners':''}
let obFlow=null;
function resetObFlow(){obFlow={step:'welcome',nights:new Set(orderedDays()),themes:new Set(),own:[],picks:new Map(),autoSeen:new Set(),tags:new Set(),imported:null,withDinners:new Set()}}
function obButton(text,cls,onclick,disabled=false){const b=document.createElement('button');b.type='button';b.className=cls;b.textContent=text;b.disabled=disabled;b.onclick=onclick;return b}
function obNav(card,nextText,next,{back=null,disabled=false,extra=null}={}){const nav=document.createElement('div');nav.className='onboarding-nav';if(back)nav.append(obButton('Back','onboarding-back',back));if(extra)nav.append(extra);nav.append(obButton(nextText,'onboarding-primary onboarding-next',next,disabled));card.append(nav)}
function obGo(step){obFlow.step=step;renderOnboardingWelcome();document.getElementById('onboardingTitle')?.focus({preventScroll:true});window.scrollTo(0,0)}
function obDayRow(days,isOn,toggle,isOff=()=>false,label=day=>day){const row=document.createElement('div');row.className='example-night-days onboarding-days';for(const day of days){const b=document.createElement('button');b.type='button';b.className='example-night-chip';b.textContent=day.slice(0,3);b.setAttribute('aria-label',label(day));b.setAttribute('aria-pressed',String(isOn(day)));b.disabled=isOff(day);b.onclick=()=>toggle(day);row.append(b)}return row}
function obPick(title,value,options,onSelect){
 // v546: one-tap picker; tapping the current choice just closes it.
 const d=recipeBulkDialog(title,null,true),list=document.createElement('div');list.className='recipe-bulk-choice-list';
 for(const [key,text]of options){const b=document.createElement('button');b.type='button';b.className='recipe-bulk-choice setup-pick'+(key===value?' is-current':'');b.setAttribute('aria-pressed',String(key===value));const dot=document.createElement('span');dot.className='setup-pick-dot';const t=document.createElement('span');t.textContent=text;b.append(dot,t);b.onclick=()=>{d.close();if(key!==value)onSelect(key)};list.append(b)}
 d.panel.append(list);
}
// v556 (her 2026-12-01 design): import comes before choosing groups. Her own tags/lists drive the groups: ticked tags become
// weekly groups; Breakfast and Lunch always exist (weekly, no night); non-dinner tags with 3+ recipes become Other groups
// (never on a night); untagged-for-a-group dinner recipes go into Dinners (their tags stay as labels); 'To Try' -> Not in
// rotation; meal-plan workflow lists are not groups; only recipes with no tags at all go to Unassigned.
const SETUP_WORKFLOW=/(?:^|\b)(?:this|next|last)\s+week'?s?\s+meal\s*plan|^meal\s*plans?$|^(?:want\s+)?to\s+(?:try|make|cook)$|^try(?:\s+(?:soon|next))?$|^wish\s*list$|^someday$/i;
const SETUP_TRY=/^(?:want\s+)?to\s+(?:try|make|cook)$|^try(?:\s+(?:soon|next))?$/i;
const SETUP_AUTO=[['Breakfast',/breakfast|brunch/i],['Lunch',/lunch/i],['Holiday',/holiday|christmas|thanksgiving|easter|hanukkah|halloween/i],['Desserts',/dessert|sweets?\b|cookie|cake|treat/i],['Sauces',/sauce|dressing|condiment|\bdips?\b|marinade|seasoning|accompaniment/i],['Sides',/\bsides?\b|side dish/i],['Breads',/bread|\brolls?\b|biscuit|muffin/i],['Snacks',/snack/i],['Appetizers',/appetizer|starter/i],['Drinks',/drink|beverage|smoothie|cocktail/i]];
const SETUP_ATTR=/allerg|friendly|quick|easy|healthy|cheat|splurge|favou?rite|kid|meatless|budget|freezer/i;
// v558 (her 2026-12-01 note): recipes not placed by a ticked or meal-type tag are sorted by their NAME (salads and baked potatoes
// to Sides, pancakes to Breakfast, cookies to Desserts...) before falling back to Dinners. A main-dish word keeps it a dinner.
const SETUP_MAIN=/\b(?:chicken|beef|steak|pork|ham|sausage|turkey|shrimp|salmon|fish|tuna|tofu|meatballs?|lamb|chili|tacos?|burritos?|enchiladas?|lasagna|pasta|spaghetti|casserole|soup|stew|curry|pizza)\b/i;
const SETUP_NAME=[['Breakfast',/\b(?:breakfast|brunch|pancakes?|waffles?|french toast|omelett?es?|frittatas?|quiche|granola|oatmeal|overnight oats|crepes?|cinnamon rolls?|scones?|hash browns?|egg (?:bake|muffins?|cups?)|scrambled eggs|biscuits and gravy)\b/i],
 ['Desserts',/\b(?:cookies?|brownies?|blondies?|cupcakes?|cheesecakes?|cakes?|cobbler|crisp|crumble|pudding|fudge|ice cream|frosting|truffles?|pies?|tarts?|dessert)\b/i,/\b(?:crab|fish|potato|rice|pot|shepherd'?s|cottage|pizza|tamale|chicken|beef|salmon)\s+(?:cakes?|pies?)\b/i],
 ['Sauces',/\b(?:sauce|dressing|vinaigrette|dip|salsa|gravy|pesto|marinade|seasoning|rub|aioli)s?$/i],
 ['Breads',/\b(?:bread|rolls?|biscuits?|cornbread|focaccia|buns?)$/i],
 ['Drinks',/\b(?:smoothies?|lemonade|punch|cocktails?|latte|iced tea|hot chocolate)\b/i],
 ['Sides',/\b(?:salads?|slaw|coleslaw|potato(?:es)?|fries|rice|pilaf|vegetables|veggies|broccoli|green beans|asparagus|brussels sprouts|carrots|zucchini|squash|corn|cauliflower|beans|mac(?:aroni)? (?:and|&|n) cheese|side)\b/i,SETUP_MAIN]];
function setupNameGroup(name){const n=String(name||'');for(const [cat,re,not]of SETUP_NAME)if(re.test(n)&&!(not&&not.test(n)))return cat;return ''}
function setupAuto(tag){const hit=SETUP_AUTO.find(([,re])=>re.test(tag));return hit?hit[0]:''}
function setupWorkTags(r){return recipeImportTags(r).map(t=>String(t).trim()).filter(t=>t&&!SETUP_WORKFLOW.test(t))}
function setupTagCandidates(){const counts=new Map();for(const r of obFlow.imported||[])for(const t of new Set(setupWorkTags(r)))if(!setupAuto(t))counts.set(t,(counts.get(t)||0)+1);return [...counts].sort((a,b)=>b[1]-a[1]||a[0].localeCompare(b[0])).map(([tag,count])=>({tag,count}))}
function obSetupThemes(){const order=setupTagCandidates().map(x=>x.tag);return [...order.filter(t=>obFlow.tags.has(t)),...SETUP_THEMES.filter(t=>obFlow.themes.has(t)&&!obFlow.tags.has(t)),...obFlow.own]}
function setupSetWeekly(name,use){const v=JSON.parse(window.localStorage.getItem(GROUP_ROTATION_KEY)||'{}');v[groupIdentity(name,true)]=use;window.localStorage.setItem(GROUP_ROTATION_KEY,JSON.stringify(v))}
function setupTakesImport(items){if(!obFlow||obFlow.step!=='import'||!isOnboardingZeroState())return false;obFlow.imported=[...(obFlow.imported||[]),...items];renderOnboardingWelcome();return true}
function setupImportPlan(){
 const items=obFlow.imported||[],ticked=new Map([...obFlow.tags].map(t=>[t.toLowerCase(),t])),themes=[...SETUP_THEMES.filter(t=>obFlow.themes.has(t)),...obFlow.own];
 const side=typeof builtinSidesGroup==='function'&&builtinSidesGroup()||'Sides';
 const first=r=>{const work=setupWorkTags(r),tick=work.find(t=>ticked.has(t.toLowerCase()));if(tick)return {kind:'tick',cat:ticked.get(tick.toLowerCase())};const auto=work.map(setupAuto).find(Boolean);if(auto)return {kind:'auto',cat:auto==='Sides'?side:auto};
  const theme=themes.find(t=>groupMatchScore({name:r.name,ingredients:[]},groupMatchWords(t))>=3);if(theme)return {kind:'tick',cat:theme};const named=setupNameGroup(r.name);return named?{kind:'name',cat:named==='Sides'?side:named}:{kind:'none'}};
 const counts=new Map();for(const r of items){const f=first(r);if(f.kind==='auto'||f.kind==='name')counts.set(f.cat,(counts.get(f.cat)||0)+1)}
 // v558: Sides always exists (built in) and takes sides found by tag or name, like Breakfast and Lunch.
 const autoUse=new Set(['Breakfast','Lunch',side,...[...counts].filter(([,n])=>n>=3).map(([c])=>c)]);
 const groupFor=r=>{const tags=recipeImportTags(r).map(t=>String(t).trim()).filter(Boolean),isTry=tags.some(t=>SETUP_TRY.test(t)),f=first(r);
  if(f.kind==='tick')return {cat:f.cat,notInRotation:isTry};
  if(f.kind==='auto')return {cat:autoUse.has(f.cat)?f.cat:'',notInRotation:isTry};
  if(f.kind==='name'&&autoUse.has(f.cat))return {cat:f.cat,notInRotation:isTry};
  return {cat:tags.length||f.kind==='name'?'Dinners':'',notInRotation:isTry}};
 const uses=new Set(items.map(r=>groupFor(r).cat).filter(Boolean));
 return {groupFor,autoUse:[...autoUse].filter(c=>c==='Breakfast'||c==='Lunch'||c===side||uses.has(c)),needDinners:uses.has('Dinners'),side};
}
function setupDupKey(m){const norm=t=>String(t||'').toLowerCase().replace(/[^a-z0-9]+/g,' ').trim();return norm(m.name)+'|'+(m.ingredients||[]).map(x=>norm(typeof x==='string'?x:x?.name||x?.text)).filter(Boolean).sort().join(';')}
function setupCommitImport(groupFor){
 const dups=new Map(),canonicalLabels=new Map(allRecipeLabels().map(n=>[labelKey(n),n])),seen=new Set(meals.map(m=>String(m.importSourceId||'')).filter(Boolean)),ids=[];
 for(const r of obFlow.imported||[]){const sourceId=recipeImportIdentity(r);if(sourceId&&seen.has(sourceId))continue;const base=recipeImportMealBase(r,sourceId,canonicalLabels,true),g=groupFor(r);
  // v559: an exact duplicate (same name and ingredients) is one recipe: same group -> skipped (its tags added); another group -> a shared copy there.
  const dupKey=setupDupKey(base),twin=dups.get(dupKey);
  if(twin){const merge=t=>{for(const l of base.labels||[])if(!(t.labels||[]).includes(l))t.labels=[...(t.labels||[]),l]};const copies=twin.linkGroup?meals.filter(x=>x.linkGroup===twin.linkGroup):[twin];copies.forEach(merge);if(sourceId)seen.add(sourceId);
   if(!g.cat||copies.some(x=>x.cat===g.cat))continue;const link=twin.linkGroup||'linked-'+twin.id+'-'+Date.now();copies.forEach(x=>x.linkGroup=link);const copy={...twin,id:id++,cat:g.cat,linkGroup:link,ingredients:[...twin.ingredients],labels:[...(twin.labels||[])]};if(g.notInRotation){copy.rotation=false;copy.keepAsIdea=true}else{copy.rotation=twin.rotation;delete copy.keepAsIdea}meals.push(copy);ids.push(copy.id);continue}
  const meal={...base,id:id++,cat:g.cat,linkGroup:'',ingredients:[...base.ingredients]};if(!g.cat||g.notInRotation){meal.rotation=false;meal.keepAsIdea=true}meals.push(meal);ids.push(meal.id);if(sourceId)seen.add(sourceId);dups.set(dupKey,meal)}
 recipeLabelCatalog=[...canonicalLabels.values()];saveRecipeLabelCatalog();return ids;
}
function renderOnboardingWelcome(){
 if(!obFlow)resetObFlow();
 const list=document.getElementById('list');
 list.classList.remove('top-summary');list.replaceChildren();
 document.querySelectorAll('.add-meal-floating').forEach(button=>button.remove());
 topPanel.classList.add('hidden');
 const card=document.createElement('section');card.id='onboardingWelcome';card.className='onboarding-welcome onboarding-setup';
 card.setAttribute('aria-labelledby','onboardingTitle');
 const title=document.createElement('h1');title.id='onboardingTitle';title.className='onboarding-title';title.tabIndex=-1;card.append(title);
 const days=orderedDays(),cook=days.filter(d=>obFlow.nights.has(d)),themes=obSetupThemes;
 if(obFlow.step==='welcome'){
  title.textContent='Dinner, planned for you.';
  const copy=document.createElement('p');copy.className='onboarding-copy';copy.textContent='Tell us about your week. The app plans your dinners and grocery list.';
  const actions=document.createElement('div');actions.className='onboarding-actions';
  const status=document.createElement('p');status.id='onboardingStatus';status.className='onboarding-status';status.setAttribute('role','status');
  const restore=obButton('Restore a backup','onboarding-link',()=>openBackupRestorePicker(error=>{status.textContent=error.message},isOnboardingZeroState));
  actions.append(obButton('Get started','onboarding-primary',()=>obGo('nights')),obButton('Try it with example recipes','onboarding-secondary',quickStartSampleWeek));
  card.append(copy,actions,restore,status);
 }else if(obFlow.step==='nights'){
  title.textContent='Which nights do you cook?';
  {const r=obDayRow(days,d=>obFlow.nights.has(d),d=>{obFlow.nights.has(d)?obFlow.nights.delete(d):obFlow.nights.add(d);renderOnboardingWelcome()},()=>false,d=>d);r.classList.add('onboarding-cook-days');r.querySelectorAll('.example-night-chip').forEach((b,i)=>{if(b.getAttribute('aria-pressed')==='true')b.style.background=colorForDay(days[i])});card.append(r)}
  obNav(card,'Next',()=>obGo('import'),{back:()=>obGo('welcome'),disabled:!cook.length});
 }else if(obFlow.step==='import'){
  title.textContent='Bring in your recipes';
  const n=(obFlow.imported||[]).length,copy=document.createElement('p');copy.className='onboarding-copy';
  copy.textContent=n?n+(n===1?' recipe':' recipes')+' ready. Next, pick the kinds of meals you cook.':'Import a file of your recipes, like a Trello board or a recipe app export.';
  const actions=document.createElement('div');actions.className='onboarding-actions';
  actions.append(obButton(n?'Import another file':'Import a file',n?'onboarding-secondary':'onboarding-primary',()=>openRecipeImportSourcePicker('file')));
  card.append(copy,actions);
  obNav(card,n?'Next':'Skip',()=>{if(n&&!obFlow.preset){obFlow.preset=true;const k=Math.min(6,Math.max(1,cook.length-1));for(const {tag}of setupTagCandidates().filter(x=>x.count>=3&&!SETUP_ATTR.test(x.tag)).slice(0,k))obFlow.tags.add(tag)}obGo('themes')},{back:()=>obGo('nights')});/* v558: with an import, the biggest dinner tags come pre-ticked */
 }else if(obFlow.step==='themes'){
  title.textContent='What kinds of meals do you cook?';
  const add=document.createElement('div');add.className='group-keep-add onboarding-own';const field=document.createElement('input');field.type='text';field.placeholder='Add your own…';field.setAttribute('aria-label','Add your own regular night');const plus=document.createElement('button');plus.type='button';plus.className='iconbtn';setIconButton(plus,'add','Add this night');
  const addOwn=()=>{const name=field.value.trim();const known=SETUP_THEMES.find(x=>x.toLocaleLowerCase()===name.toLocaleLowerCase());if(known){obFlow.themes.add(known);renderOnboardingWelcome();return}/* v549: typing a listed theme just ticks it */if(!name||[...obFlow.own,'Dinners'].some(x=>x.toLocaleLowerCase()===name.toLocaleLowerCase())){field.value='';return}obFlow.own.push(name);renderOnboardingWelcome()};
  plus.onclick=addOwn;field.onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();addOwn()}};add.append(field,plus);
  const list2=document.createElement('div');list2.className='recipe-bulk-choice-list onboarding-themes';
  const row=(name,checked,onchange)=>{const label=document.createElement('label');label.className='recipe-bulk-choice';const check=document.createElement('input');check.type='checkbox';check.className='check';check.checked=checked;check.onchange=()=>onchange(check.checked);const t=document.createElement('span');t.textContent=name;label.append(check,t);list2.append(label)};
  for(const name of obFlow.own)row(name,true,on=>{if(!on){obFlow.own=obFlow.own.filter(x=>x!==name);obFlow.picks.delete(name);obFlow.autoSeen.delete(name);renderOnboardingWelcome()}});
  const cands=setupTagCandidates(),head=text=>{const h=document.createElement('p');h.className='group-ideas-kind';h.textContent=text;list2.append(h)};
  if(cands.length){head('From your recipes');for(const {tag,count}of cands){row(tag,obFlow.tags.has(tag),on=>{on?obFlow.tags.add(tag):(obFlow.tags.delete(tag),obFlow.picks.delete(tag),obFlow.autoSeen.delete(tag));renderOnboardingWelcome()});const c=document.createElement('span');c.className='setup-tag-count';c.textContent=count;list2.lastElementChild.append(c)}head('More ideas')}
  for(const name of SETUP_THEMES.filter(t=>!cands.some(c=>c.tag.toLowerCase().startsWith(t.toLowerCase()))))row(name,obFlow.themes.has(name),on=>{on?obFlow.themes.add(name):(obFlow.themes.delete(name),obFlow.picks.delete(name),obFlow.autoSeen.delete(name));renderOnboardingWelcome()});
  // v558: 'Choose for me' removed; with an import the biggest groups come ticked, with one line saying nothing is lost.
  if(cands.length){const note=document.createElement('p');note.className='onboarding-copy setup-picked-note';note.textContent='We picked your biggest groups. Nothing is lost: everything else goes into Dinners and keeps its tags.';card.append(note)}
  card.append(add,list2);
  obNav(card,'Next',()=>{obChooseNights();obGo('which')},{back:()=>obGo('import')});
 }else if(obFlow.step==='which'){
  // v546 (her design): the week as small day cards in the Meals page colors; tap a card to choose its group. One group per night;
  // a theme moved onto a taken night replaces it there, and a theme left without a night is listed above the cards.
  title.textContent='Schedule your groups';
  for(const [name,day]of [...obFlow.picks])if(!cook.includes(day)||!themes().includes(name))obFlow.picks.delete(name);
  obFlow.withDinners??=new Set();const onDay=day=>{const ts=themes().filter(t=>obFlow.picks.get(t)===day);return ts.length&&obFlow.withDinners.has(day)?[...ts,'Dinners']:ts};
  const loose=themes().filter(t=>!obFlow.picks.has(t));
  if(loose.length){const line=document.createElement('div');line.className='setup-loose';line.setAttribute('role','status');const lead=document.createElement('strong');lead.textContent='Not scheduled';line.append(lead);loose.forEach((name,i)=>{const b=obButton(name,'setup-loose-name',()=>obPick(name,null,orderedDays().map(d=>[d,d]),day=>{obFlow.nights.add(day);obFlow.picks.set(name,day);renderOnboardingWelcome()}));line.append(b)});card.append(line)}
  const week=document.createElement('div');week.className='setup-week';
  for(const day of days){const cooks=obFlow.nights.has(day),group=cooks?(onDay(day).join(' · ')||'Dinners'):'No dinner';
   const c=document.createElement('button');c.type='button';c.className='setup-day-card'+(cooks?'':' is-off');c.style.background=colorForDay(day);c.setAttribute('aria-label',day+': '+group);
   const dn=document.createElement('span');dn.className='setup-day-name';dn.textContent=day.slice(0,3).toUpperCase();const g=document.createElement('span');g.className='setup-day-group';g.textContent=group;c.append(dn,g);c.insertAdjacentHTML('beforeend','<svg class="setup-day-chevron" viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m6 9 6 6 6-6"/></svg>');
   c.onclick=()=>obPickDay(day);
   week.append(c)}
  card.append(week);
  obNav(card,'Next',finishOnboardingSetup,{back:()=>obGo('themes')});
 }
 list.append(card);
}
function obPickDay(day){
 // v558: a night can hold several groups (they take turns). Groups toggle (square boxes); Dinners, No dinner and Add a group… act and close.
 const d=recipeBulkDialog(day,null,true),list=document.createElement('div');list.className='recipe-bulk-choice-list';
 const draw=()=>{list.replaceChildren();const cooks=obFlow.nights.has(day),names=obSetupThemes(),here=names.filter(t=>obFlow.picks.get(t)===day);
  const opt=(text,on,click,{multi=false,trail=''}={})=>{const b=document.createElement('button');b.type='button';b.className='recipe-bulk-choice setup-pick'+(multi?' setup-pick-multi':'')+(on?' is-current':'');b.setAttribute('aria-pressed',String(on));const dot=document.createElement('span');dot.className='setup-pick-dot';const t=document.createElement('span');t.textContent=text;b.append(dot,t);if(trail){const s=document.createElement('span');s.className='setup-pick-day';s.textContent=trail;b.append(s)}b.onclick=click;list.append(b)};
  for(const name of names){const at=obFlow.picks.get(name),mine=cooks&&at===day;opt(name,mine,()=>{if(mine)obFlow.picks.delete(name);else{obFlow.nights.add(day);obFlow.picks.set(name,day)}renderOnboardingWelcome();draw()},{multi:true,trail:!mine&&at&&obFlow.nights.has(at)?at.slice(0,3):''})}
  // v559: Dinners is a box like the others, so it can share a night (e.g. Soups · Dinners). With nothing else ticked the night is Dinners.
  obFlow.withDinners??=new Set();if(!here.length)obFlow.withDinners.delete(day);
  opt('Dinners',cooks&&(!here.length||obFlow.withDinners.has(day)),()=>{obFlow.nights.add(day);if(here.length){obFlow.withDinners.has(day)?obFlow.withDinners.delete(day):obFlow.withDinners.add(day)}renderOnboardingWelcome();draw()},{multi:true});
  opt('No dinner',!cooks,()=>{for(const n of here)obFlow.picks.delete(n);obFlow.withDinners.delete(day);obFlow.nights.delete(day);d.close();renderOnboardingWelcome()});
  opt('Add a group…',false,()=>{d.close();obFlow.returnDay=day;obGo('themes')})};
 draw();d.panel.append(list,obButton('Done','onboarding-primary setup-pick-done',()=>d.close()));
}
function obChooseNights(){
 // v545: nights come pre-chosen (her design): only themes not seen before get one; keep nights already picked; Pizza on Friday and Leftovers on the last cooking night when free; spread the rest evenly.
 const cook0=orderedDays().filter(d=>obFlow.nights.has(d)),fresh=obSetupThemes().filter(t=>!obFlow.autoSeen.has(t));
 // v554: came here from a day card's 'Add a group…': the first new group goes onto that day.
 const back=obFlow.returnDay;obFlow.returnDay=null;if(back&&fresh.length){obFlow.nights.add(back);obFlow.picks.set(fresh[0],back)}
 const cook=orderedDays().filter(d=>obFlow.nights.has(d)),themes=fresh;for(const t of themes)obFlow.autoSeen.add(t);
 const used=()=>new Set(obFlow.picks.values()),give=(name,day)=>{if(day&&cook.includes(day)&&!used().has(day)&&!obFlow.picks.has(name))obFlow.picks.set(name,day)};
 if(themes.includes('Pizza'))give('Pizza','Friday');if(themes.includes('Leftovers'))give('Leftovers',cook[cook.length-1]);
 const rest=themes.filter(t=>!obFlow.picks.has(t)),free=cook.filter(d=>!used().has(d));
  // v559 (her note): with an import, the biggest groups get their own nights and the smallest pair up with each other.
  let units=rest.map(t=>[t]);const sizes=new Map(obFlow.imported?.length?setupTagCandidates().map(x=>[x.tag,x.count]):[]);
  if(sizes.size&&units.length>free.length&&free.length){const by=[...rest].sort((a,b)=>(sizes.get(b)||0)-(sizes.get(a)||0)),p=Math.min(units.length-free.length,Math.floor(by.length/2)),small=by.slice(by.length-2*p).reverse(),solo=by.slice(0,by.length-2*p),pairs=[];for(let i=0,j=small.length-1;i<j;i++,j--)pairs.push([small[j],small[i]]);/* v560: outside-in (8+5, 7+6) */units=[...rest.filter(t=>solo.includes(t)).map(t=>[t]),...pairs]}
  units.slice(0,free.length).forEach((unit,i,a)=>{const at=Math.min(free.length-1,Math.round((i+0.5)*free.length/a.length-0.5));const day=free.slice(at).find(d=>!used().has(d))||free.find(d=>!used().has(d));if(day)for(const name of unit)obFlow.picks.set(name,day)});
 // v558: more groups than nights: the extras share nights (taking turns), on the nights with the fewest groups (not Leftovers night).
 const share=cook.filter(d=>obFlow.picks.get('Leftovers')!==d);
 for(const name of rest.filter(t=>!obFlow.picks.has(t))){const load=d=>[...obFlow.picks.values()].filter(x=>x===d).length,day=[...share].sort((a,b)=>load(a)-load(b))[0];if(day)obFlow.picks.set(name,day)}
}
function finishOnboardingSetup(){
 const cook=orderedDays().filter(d=>obFlow.nights.has(d)),themes=obSetupThemes(),picks=new Map([...obFlow.picks].filter(([,d])=>cook.includes(d)));
 const plan=obFlow.imported?.length?setupImportPlan():null,autos=plan?plan.autoUse:['Breakfast','Lunch'];
 const withD=obFlow.withDinners||new Set(),taken=new Set(picks.values()),needDinners=cook.some(d=>!taken.has(d)||withD.has(d))||!!plan?.needDinners,names=[...themes,...(needDinners?['Dinners']:[]),...autos].filter((n,i,a)=>a.indexOf(n)===i);let importedIds=[];
 try{
  const before=captureState();cats=[...cats,...names.filter(n=>!cats.includes(n))];for(const n of names)groupIdentity(n,true);
  const plan0=mealPlans.find(p=>p.id===activePlanId);
  for(const d of cook){const ts=themes.filter(t=>picks.get(t)===d);if(ts.length&&withD.has(d))ts.push('Dinners');weekdayCategories[d]=[ts[0]||'Dinners'];if(plan0){plan0.alternatingGroupsV1??={};for(const [k,s]of Object.entries(plan0.alternatingGroupsV1))if(s.day===d)delete plan0.alternatingGroupsV1[k];if(ts.length>1)plan0.alternatingGroupsV1[d]={day:d,groups:ts.map(t=>groupIdentity(t,true)),position:0}}}/* v558: shared nights take turns */
  for(const c of autos)if(c!=='Breakfast'&&c!=='Lunch'&&c!==plan.side)setupSetWeekly(c,false);
  if(plan)importedIds=setupCommitImport(plan.groupFor);
  saveActiveMealPlan();persist();snapshot(before);setSetupStage('recipes');
 }catch(e){const s=document.getElementById('onboardingStatus');showAppMessage('Setup could not be saved. '+e.message);return}
 resetObFlow();showTop=true;allMealsActive=false;groceryTabActive=false;aiTabActive=false;editId=null;render();
 if(importedIds.length){try{const o=JSON.parse(window.localStorage.getItem(SETUP_KEY)||'{}');o.groceryNote='pending';window.localStorage.setItem(SETUP_KEY,JSON.stringify(o))}catch(_){}enrichImportedRecipes(importedIds);const loose=meals.filter(m=>importedIds.includes(m.id)&&!m.cat).length;aiToast('Imported '+importedIds.length+' recipes.'+(loose?' '+loose+(loose===1?' is':' are')+' in Unassigned meals.':''))}
 else requestAnimationFrame(()=>openSetupRecipes(names.includes('Dinners')?'Dinners':names[0]));
}
function openSetupRecipes(fallbackGroup){
 const d=recipeBulkDialog('Add your recipes',null,true);d.overlay.classList.add('setup-recipes-dialog');
 const actions=document.createElement('div');actions.className='onboarding-actions';
 actions.append(obButton('Import recipes','onboarding-primary',()=>{d.close();openRecipeImportSourcePicker()}),obButton('Create a recipe','onboarding-secondary',()=>{d.close();addRecipeToGroup(onboardingImportGroup()||fallbackGroup||'')}),obButton('Later','onboarding-link',()=>d.close()));
 d.panel.append(actions);
}
// v569: after a setup import, Groceries explains that staples were left off, until closed with × (then never again).
function appendSetupGroceryNote(parent){let v={};try{v=JSON.parse(window.localStorage.getItem(SETUP_KEY)||'{}')}catch(_){return}if(v.groceryNote!=='pending')return;
 const hint=document.createElement('aside');hint.className='onboarding-hint setup-grocery-note';const text=document.createElement('p');text.className='onboarding-hint-copy';text.setAttribute('role','status');text.textContent='Pantry staples like salt, oil and spices weren\u2019t added to your shopping list. To change which ingredients are added, tap a meal and choose Edit groceries.';
 const close=document.createElement('button');close.type='button';close.className='onboarding-dismiss';close.setAttribute('aria-label','Dismiss');close.textContent='\u00d7';close.onclick=()=>{try{const o=JSON.parse(window.localStorage.getItem(SETUP_KEY)||'{}');o.groceryNote='done';window.localStorage.setItem(SETUP_KEY,JSON.stringify(o))}catch(_){}hint.remove()};
 hint.append(text,close);parent.append(hint);
}
// v578: a Breakfast or Lunch group with 3+ recipes and no tab of that name offers the tab once (gone after used or closed).
function appendMealTabTip(parent,category,groupMeals){const name=String(category||'').trim(),key=name.toLowerCase();if(!/^(?:breakfast|lunch)$/.test(key)||!Array.isArray(groupMeals)||groupMeals.length<3)return;if(mealPlans.some(p=>String(p.name||'').trim().toLowerCase()===key))return;
 let seen={};try{seen=JSON.parse(window.localStorage.getItem('mealRotationTabTipsV1')||'{}')||{}}catch(_){}if(seen[key])return;const done=()=>{try{seen[key]=true;window.localStorage.setItem('mealRotationTabTipsV1',JSON.stringify(seen))}catch(_){}};
 const hint=document.createElement('aside');hint.className='onboarding-hint meal-tab-tip';const text=document.createElement('p');text.className='onboarding-hint-copy';text.textContent='Plan your '+(key==='lunch'?'lunches':'breakfasts')+' too?';
 const add=document.createElement('button');add.type='button';add.className='smallbtn meal-tab-tip-add';add.textContent='Add '+name+' tab';add.onclick=()=>{done();createMealPlan(name);{/* v579: tabs added here sit in meal order: Breakfast, Lunch, Dinner */const rank=p=>({breakfast:0,lunch:1,dinner:2})[String(p.name||'').trim().toLowerCase()],created=mealPlans.pop(),mine=rank(created),at=mealPlans.findIndex(p=>rank(p)!==undefined&&rank(p)>mine);mealPlans.splice(at<0?mealPlans.length:at,0,created)}for(const day of weekdays)weekdayCategories[day]=[category];saveActiveMealPlan();showTop=true;groceryTabActive=false;aiTabActive=false;allMealsActive=false;render()};
 const close=document.createElement('button');close.type='button';close.className='onboarding-dismiss';close.setAttribute('aria-label','Dismiss');close.textContent='\u00d7';close.onclick=()=>{done();hint.remove()};
 text.append(document.createElement('br'),add);hint.append(text,close);parent.append(hint);
}
function appendSetupBanner(parent){
 if(setupStage()!=='recipes'||allMealsActive||groceryTabActive||!showTop)return false;
 const hint=document.createElement('aside');hint.id='setupBanner';hint.className='onboarding-hint setup-banner';
 const text=document.createElement('p');text.className='onboarding-hint-copy';text.setAttribute('role','status');
 const ready=meals.some(m=>m.cat&&m.cat!=='Sides');
 text.textContent=ready?'Here’s your week. Your shopping list is ready.':'Add recipes to fill your week.';
 const go=obButton(ready?'See shopping list':'Import recipes','setup-banner-action',()=>{if(ready){setSetupStage('done');showTop=true;allMealsActive=false;aiTabActive=false;groceryTabActive=true;editId=null;render();window.scrollTo(0,0)}else openRecipeImportSourcePicker()});
 const close=document.createElement('button');close.type='button';close.className='onboarding-dismiss';close.setAttribute('aria-label','Dismiss');close.textContent='×';close.onclick=()=>{setSetupStage('done');hint.remove()};
 const body=document.createElement('div');body.className='setup-banner-body';body.append(text,go);hint.append(body,close);parent.append(hint);return true;
}
// v839 (O27): page tips. The x hides a tip everywhere at once; the page title's tips icon brings that page's tips back.
const PAGE_TIP_IDS={meals:['meals-rotation-tip','meals-adjust-tip','side-mix-tip'],groups:['groups-sections-tip','groups-paused-tip'],groceries:['grocery-shop-ahead-tip','grocery-import-tip']};
function pageTipHidden(id){return !!readHiddenTips()[id]}
function pageTipsAnyHidden(page){return (PAGE_TIP_IDS[page]||[]).some(pageTipHidden)}
function syncPageTipRestore(page){const any=pageTipsAnyHidden(page)||(page==='meals'&&typeof sideTipsAnyHidden==='function'&&sideTipsAnyHidden());document.querySelectorAll('[data-tips-page="'+page+'"]').forEach(b=>{b.hidden=!any})}
function pageTip(id,page,lines,inCard=false){
 if(pageTipHidden(id))return null;
 const tip=document.createElement(inCard?'div':'aside');tip.className=inCard?'side-state-note page-tip':'onboarding-hint page-tip';tip.dataset.pageTip=id;
 const text=document.createElement(inCard?'span':'p');if(!inCard)text.className='onboarding-hint-copy';
 lines.forEach((line,i)=>{if(i)text.append(document.createElement('br'));for(const part of [].concat(line)){if(typeof part==='string')text.append(part);else{/* v842: a section name looks like its heading */const s=document.createElement('span');s.className='tip-section-name';s.textContent=part.section;text.append(s)}}});
 const close=document.createElement('button');close.type='button';close.className=inCard?'side-state-note-close':'onboarding-dismiss';close.setAttribute('aria-label','Hide this tip');close.textContent='\u00d7';
 close.onclick=e=>{e.preventDefault();e.stopPropagation();const map=readHiddenTips();map[id]=true;writeHiddenTips(map);document.querySelectorAll('[data-page-tip="'+id+'"]').forEach(x=>x.remove());syncPageTipRestore(page)};
 tip.append(text,close);return tip;
}
function pageTipsRestoreButton(page){const b=document.createElement('button');b.type='button';b.className='iconbtn page-tips-restore';setIconButton(b,'tip','Show tips');b.dataset.tipsPage=page;b.hidden=!pageTipsAnyHidden(page);b.onclick=()=>showPageTips(page);return b}
function showPageTips(page){const map=readHiddenTips();for(const id of PAGE_TIP_IDS[page]||[])delete map[id];writeHiddenTips(map);if(page==='meals'&&typeof setSideTipsHidden==='function')setSideTipsHidden(false);render()}
function appendMealsTip(list){if(!meals.some(m=>m.cat&&m.cat!=='Sides'))return;const tip=pageTip('meals-rotation-tip','meals',['Each day selects its next meal from the group assigned to it. Meals are rotated in their groups based on how long ago they were cooked.','Tap a weekday on the left to change its groups.']);if(tip)list.append(tip)}
// v839 (O27): one tip under a recipe's Steps heading.
function appendRecipeStepsTip(dest){
 const head=dest.lastElementChild;if(!head||!head.classList.contains('recipe-section-head'))return;
 const p=document.createElement('p');p.className='recipe-steps-tip';p.textContent='Tap a step to check it off, or its timer to start it. Hold a step to change which ingredients are linked to it. The lightbulb in the recipe tools keeps your screen on.';
 // v925 (her mark-up 2026-12-22): the restore icon sits in the recipe top bar, between Reset and Settings; tapping it also scrolls to the tip when it is out of sight.
 const button=recipeViewer?.tipsButton,sync=()=>{if(button)button.hidden=!pageTipHidden('recipe-steps-tip')};
 dest.append(p);dismissibleTip(head,p,'recipe-steps-tip',[],sync);
 const restore=head.querySelector(':scope>.tip-restore');if(!restore||!button)return;
 restore.remove();sync();
 button.onclick=()=>{restore.click();const r=p.getBoundingClientRect(),top=Math.max(button.parentElement.parentElement.getBoundingClientRect().bottom,dest.getBoundingClientRect().top),bottom=Math.min(innerHeight,dest.getBoundingClientRect().bottom);if(r.top<top||r.bottom>bottom)p.scrollIntoView({block:'center',behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth'})};
}
// v839 (O27): about a week after first use, one reminder to save a backup. Shown once; never on top of another pop-up.
const BACKUP_NUDGE_KEY='mealRotationBackupNudgeV1';
function maybePromptBackup(now=new Date()){
 if(!showTop||editId!==null||recipeViewer||groceryTabActive||document.hidden||document.querySelector('[role="dialog"],.modal-overlay,.recipe-timer-dialog'))return false;
 let v;try{v=JSON.parse(window.localStorage.getItem(BACKUP_NUDGE_KEY)||'{}')||{}}catch(_){return false}
 const today=cookingLocalDate(now),save=()=>{try{window.localStorage.setItem(BACKUP_NUDGE_KEY,JSON.stringify(v));return true}catch(_){return false}};
 if(!v.first){v.first=today;save();return false}
 if(v.shown||!meals.some(m=>m.cat))return false;
 if(Math.round((new Date(today+'T12:00:00')-new Date(v.first+'T12:00:00'))/864e5)<7)return false;
 v.shown=today;if(!save())return false;
 const d=recipeBulkDialog('Save a backup',null,true);d.overlay.classList.add('backup-nudge-dialog');
 const copy=document.createElement('p');copy.className='onboarding-copy';copy.textContent='Your recipes are saved only on this phone. Save a backup now and then, so you don\u2019t lose them.';
 const actions=document.createElement('div');actions.className='onboarding-actions';
 actions.append(obButton('Save backup','onboarding-primary',()=>{d.close();document.getElementById('saveBackupButton')?.click()}),obButton('Not now','onboarding-link',()=>d.close()));
 d.panel.append(copy,actions);return true;
}
function dismissOnboardingHint(){
 if(onboardingHintDismissed)return;
 try{if(window.localStorage.getItem(ONBOARDING_SAMPLE_KEY)!=='true')return}catch(_){return}
 onboardingHintDismissed=true;
 try{window.localStorage.setItem(ONBOARDING_DISMISSED_KEY,'true')}catch(_){/* Keep it dismissed in this tab if storage is unavailable. */}
 document.getElementById('onboardingHint')?.remove();
}
function appendOnboardingHint(parent){
 if(onboardingHintDismissed||!meals.length||allMealsActive||groceryTabActive)return;
 try{
  if(window.localStorage.getItem(ONBOARDING_DISMISSED_KEY)==='true'){onboardingHintDismissed=true;return}
  if(window.localStorage.getItem(ONBOARDING_SAMPLE_KEY)!=='true')return;
 }catch(_){return}
 const hint=document.createElement('aside');hint.id='onboardingHint';hint.className='onboarding-hint';
 const text=document.createElement('p');text.className='onboarding-hint-copy';text.setAttribute('role','status');text.textContent='Sample week loaded! Tap any day to swap meals, or customize your weekday categories anytime.';
 const close=document.createElement('button');close.type='button';close.className='onboarding-dismiss';close.setAttribute('aria-label','Dismiss sample week tip');close.textContent='×';
 close.onclick=dismissOnboardingHint;hint.append(text,close);parent.append(hint);
}
