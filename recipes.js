const RECIPE_VIEW_PREFS_KEY='mealRotationRecipeViewPrefsV1';
let recipeViewPrefs={mode:'full',ratio:.4,landscapeRatio:.5,syncIngredients:true,autoCompleteIngredients:true,keepScreenAwake:true,autoOpenLinkedRecipes:true,timerAlarmVolume:.8};
try{const p=JSON.parse(localStorage.getItem(RECIPE_VIEW_PREFS_KEY)||'null');if(p&&typeof p.keepScreenAwake==='boolean')recipeViewPrefs.keepScreenAwake=p.keepScreenAwake;if(p&&['full','split'].includes(p.mode)&&Number.isFinite(p.ratio))recipeViewPrefs={mode:p.mode,ratio:Math.max(.1,Math.min(.9,p.ratio)),landscapeRatio:Number.isFinite(p.landscapeRatio)?Math.max(.1,Math.min(.9,p.landscapeRatio)):.5,syncIngredients:p.syncIngredients!==false,autoCompleteIngredients:p.autoCompleteIngredients!==false,keepScreenAwake:p.keepScreenAwake!==false,autoOpenLinkedRecipes:true,timerAlarmVolume:Number.isFinite(p.timerAlarmVolume)?Math.max(0,Math.min(1,p.timerAlarmVolume)):.8}}catch(e){}
try{const saved=JSON.parse(localStorage.getItem(RECIPE_VIEW_PREFS_KEY)||'null');for(const key of ['syncIngredients','autoCompleteIngredients'])if(typeof saved?.[key]==='boolean')recipeViewPrefs[key]=saved[key]}catch(_){}
try{const hs=JSON.parse(localStorage.getItem(RECIPE_VIEW_PREFS_KEY)||'null');if(hs&&hs.headerCollapsed===true)recipeViewPrefs.headerCollapsed=true}catch(_){}
recipeViewPrefs.needsAdjustingCollapsed={};try{const saved=JSON.parse(localStorage.getItem(RECIPE_VIEW_PREFS_KEY)||'null')?.needsAdjustingCollapsed;if(saved&&typeof saved==='object'&&!Array.isArray(saved))recipeViewPrefs.needsAdjustingCollapsed=Object.fromEntries(Object.entries(saved).filter(([,value])=>typeof value==='boolean'))}catch(e){}
function saveRecipeViewPrefs(){recipeViewPrefs.autoOpenLinkedRecipes=true;try{localStorage.setItem(RECIPE_VIEW_PREFS_KEY,JSON.stringify(recipeViewPrefs))}catch(e){/* Keep viewing available when preferences cannot be saved. */}}
// Recipe associations use existing content tokens, never schedule positions or progress state.
function syncIngredientHeading(text){
 const t=normalizeRecipeText(text).replace(/^#{1,6}\s+|\*\*/g,'').trim();
 if(/^\[[^\]\n]+\]$/.test(t))return t.slice(1,-1).replace(/^for\s+(?:the\s+)?/i,'').toLowerCase();
 if(/^(?:for\s+(?:the\s+)?)?(?:sauce|marinade|dressing|filling|topping)(?:\s+ingredients)?\s*:?$/i.test(t))return t.replace(/^for\s+(?:the\s+)?/i,'').replace(/\s+ingredients\s*:?$/i,'').replace(/:$/,'').toLowerCase();
 if(/^[A-Z][A-Z &'\/,()-]{1,45}(?:\.\.\.|\u2026)?:?$/.test(t)&&/[A-Z]{3}/.test(t))return t.replace(/(?:\.\.\.|\u2026)?:?$/,'').trim().toLowerCase();/* v819 (O20): an ALL-CAPS line ('PAN SAUCE', 'SERVE WITH...') is a section heading */
 if(/^(?:#{1,6}\s+|\*\*)/.test(String(text))||(/^[A-Za-z][A-Za-z -]{1,55}:$/.test(t)))return t.replace(/:$/,'').toLowerCase();
 return '';
}
function recipeAssociationItems(meal){
 const items=cookingItemTokens(meal),counts=new Map();
 for(const item of [...items.ingredients,...items.steps])if(item.token){const base=item.token.replace(/#\d+$/,'');counts.set(base,(counts.get(base)||0)+1)}
 const unique=item=>item.token&&counts.get(item.token.replace(/#\d+$/,''))===1;
 /* v741 (S68/S70): identical ingredient lines are interchangeable, so each copy can be linked on its own (identical steps still cannot) */
 return {ingredients:items.ingredients.filter(i=>!syncIngredientHeading(i.text)&&i.token),steps:items.steps.filter(i=>i.type==='step'&&cleanInstructionBlock(i).type!=='section'&&unique(i))};
}
// Viewer-only ordering: keep stored ingredient arrays and cooking tokens unchanged.
// Keep ingredient section headings attached to their original ingredients.
function recipeViewerIngredientOrder(meal,items){
 // Use the same effective associations as ingredient synchronization:
 // explicitly saved links override inferred links for each instruction step.
 const matches=recipeIngredientMatches(meal);
 const firstUse=new Map();
 let stepIndex=0;
 for(const item of items.steps){
  if(!item.token||cleanInstructionBlock(item).type==='section')continue;
  for(const token of matches.get(item.token)||[]){
   if(!firstUse.has(token))firstUse.set(token,stepIndex);
  }
  stepIndex++;
 }
 if(!firstUse.size)return items.ingredients;
 const sections=[{heading:null,entries:[]}];
 for(const item of items.ingredients){
  if(syncIngredientHeading(item.text))sections.push({heading:item,entries:[]});
  else sections[sections.length-1].entries.push(item);
 }
 // v577: an ingredient not found in any step keeps its place next to the ingredient listed above it (it used to drop below every matched one, e.g. Asian Ribs' ribs ending up 4th).
 const effective=new Map();let last=-1;for(const section of sections)for(const item of section.entries){const use=firstUse.get(item.token);last=use??last;effective.set(item.token,last)}
 const rank=section=>Math.min(Infinity,...section.entries.map(item=>effective.get(item.token)??Infinity));
 sections.forEach(section=>section.entries.sort((a,b)=>(effective.get(a.token)??Infinity)-(effective.get(b.token)??Infinity)));
 sections.sort((a,b)=>rank(a)-rank(b));
 return sections.flatMap(section=>section.heading?[section.heading,...section.entries]:section.entries);
}
function validRecipeIngredientLinks(meal,links=meal.ingredientStepLinks){
 const items=recipeAssociationItems(meal),ingredients=new Set(items.ingredients.map(i=>i.token)),steps=new Set(items.steps.map(i=>i.token));
 if(!Array.isArray(links))return [];
 // v790 (O6): an ingredient that no longer exists drops out on its own; the step keeps its other links. A step that loses every linked ingredient goes back to automatic matching.
 const seen=new Set(),out=[];for(const link of links){
  if(!link||!steps.has(link.step)||seen.has(link.step)||!Array.isArray(link.ingredients))continue;
  const kept=[...new Set(link.ingredients.filter(t=>typeof t==='string'&&ingredients.has(t)))];
  if(link.ingredients.length&&!kept.length)continue;
  seen.add(link.step);out.push({step:link.step,ingredients:kept});
 }
 return out;
}
// v790 (O6): saved links name an ingredient or step by its exact text, so editing a line (adding '1/4 tsp') used to drop the step's links.
// An edited line or step keeps its links when it stays between the same unchanged neighbours and still names the same food (half the words or more).
function recipeLinkItemMap(oldItems,newItems,words,min){
 const index=new Map(newItems.map((x,i)=>[x.token,i])),map=new Map(),anchor=oldItems.map(x=>index.has(x.token)?index.get(x.token):-1),used=new Set(anchor.filter(i=>i>=0));let last=-1;
 oldItems.forEach((item,i)=>{
  if(anchor[i]>=0){map.set(item.token,item.token);last=Math.max(last,anchor[i]);return}
  let stop=newItems.length;for(let k=i+1;k<oldItems.length;k++)if(anchor[k]>=0){stop=anchor[k];break}
  const a=new Set(words(item));if(!a.size)return;let best=-1,score=0;
  for(let j=last+1;j<stop;j++){if(used.has(j))continue;const b=new Set(words(newItems[j]));if(!b.size)continue;let both=0;for(const w of a)if(b.has(w))both++;const s=both/(a.size+b.size-both);if(s>=min&&s>score){score=s;best=j}}
  if(best>=0){map.set(item.token,newItems[best].token);used.add(best);last=best}
 });
 return map;
}
function remapRecipeIngredientLinks(oldMeal,newMeal,links=oldMeal?.ingredientStepLinks){
 if(!Array.isArray(links)||!oldMeal)return validRecipeIngredientLinks(newMeal,links);
 const a=cookingItemTokens(oldMeal),b=cookingItemTokens(newMeal);
 const ing=recipeLinkItemMap(a.ingredients,b.ingredients,i=>syncIngredientHeading(i.text)?[]:syncIngredientNameWords(i.text),.5);
 const steps=recipeLinkItemMap(a.steps.filter(s=>s.token),b.steps.filter(s=>s.token),s=>syncIngredientMatchWords(cleanInstructionBlock(s).text),.5);
 return validRecipeIngredientLinks(newMeal,links.map(l=>l&&{step:steps.get(l.step)??l.step,ingredients:Array.isArray(l.ingredients)?l.ingredients.map(t=>ing.get(t)??t):l.ingredients}));
}
// v790 (O6): dry seasonings, for 'seasonings'/'spices' in a step and for spice-mix detection.
function recipeSeasoningText(line){return ' '+String(ingredientLine(line)).normalize('NFKD').replace(/[\u0300-\u036f]/g,'').toLowerCase().replace(/[^a-z]+/g,' ').trim()+' '}
function recipeDrySeasoning(line){
 const t=recipeSeasoningText(line);
 if(/ (fresh|sauce|oil|paste|juice|vinegar|water|broth|stock|butter|milk|cream|puree|syrup|honey|zest|peppers|bell|jalapeno|serrano|poblano|habanero|pork|beef|chicken|fish|leaves of) /.test(t)&&!/ bay leaves /.test(t))return false;
 if(/ garlic /.test(t)&&!/ garlic (powder|salt|granules) | granulated garlic /.test(t))return false;
 if(/ ginger /.test(t)&&!/ ground ginger | ginger powder /.test(t))return false;
 if(/ (red|green|yellow|orange) pepper /.test(t)&&!/ (flakes|crushed|ground|powder) /.test(t))return false;
 if(/ (parsley|cilantro|basil|dill|mint|chives?|onion) /.test(t)&&!/ (dried|powder|flakes) /.test(t))return false;
 return / (salt|pepper|peppercorns?|cumin|coriander|paprika|oregano|thyme|rosemary|sage|marjoram|tarragon|cinnamon|nutmeg|allspice|cardamom|turmeric|cayenne|powder|flakes|seasoning|spice|spices|msg|saffron|anise|mace|fenugreek|bay|cloves|caraway|sumac|masala|herbes|seeds?|parsley|basil|dill|mint|chives?|onion) /.test(t)&&!/ (baking|cocoa|protein|rice|coconut|oat|oats) /.test(t);
}
// Salt, black/white pepper and sugar never count as the 'real spices' of a mix.
function recipeBasicSeasoning(line){const words=syncIngredientNameWords(line);return words.length>0&&words.every(w=>['salt','kosher','sea','table','fine','flaky','coarse','black','white','pepper','peppercorn','cracked','and','sugar','brown','granulated','light','dark'].includes(w))}
function recipeSugarLine(line){const t=recipeSeasoningText(line);return / sugar /.test(t)&&!/ (syrup|water|juice) /.test(t)}
// Collective words in a step: 'all' = every ingredient still unlinked; 'dry' = unlinked dry seasonings only.
function recipeCollectiveKind(text){const t=' '+String(text).toLowerCase().replace(/[^a-z]+/g,' ')+' ';if(/ (remaining|rest of the|all the other|all other|any other) ingredients /.test(t))return 'all';if(/ (seasonings|spices) /.test(t))return 'dry';return ''}
// v790 (O6 stage 1): recipes already cooked when this linker arrived keep the earlier automatic matching until their ingredients or steps change.
function recipeLegacyLinker(meal){return !!meal?.stepLinkerV1&&typeof recipeContentSignature==='function'&&meal.stepLinkerV1===recipeContentSignature(meal)}
function syncIngredientWords(text){
 const plural={onions:'onion',tomatoes:'tomato',potatoes:'potato',leaves:'leaf',chillies:'chili',chilies:'chili',chilli:'chili',chile:'chili',chiles:'chili',berries:'berry',inches:'inch',bunches:'bunch',halves:'half',radishes:'radish',cloves:'clove'};
 return (String(text).normalize('NFKD').replace(/[\u0300-\u036f]/g,'').toLowerCase().match(/[a-z]+/g)||[]).map(w=>plural[w]||(w.length>3&&w.endsWith('s')&&!/(ss|us|ous|is)$/.test(w)?w.slice(0,-1):w));
}
// Only matching text is normalized. Stored recipe text and cooking tokens are untouched.
const syncIngredientUnits=new Set(syncIngredientWords('cup tbsp tbs tsp tablespoon teaspoon gram kilogram kg g mg oz ounce lb lbs pound ml milliliter millilitre liter litre l fl fluid inch cm millimeter mm clove piece pinch dash sprig stalk bunch packet can jar x'));
const syncIngredientPrep=new Set(syncIngredientWords('a an the of about approximately optional divided medium large small fresh freshly finely roughly thinly thickly lightly gently chopped diced sliced minced grated crushed ground peeled seeded deseeded drained rinsed softened melted packed heaped level boneless skinless dried canned frozen whole halved quartered bruised trimmed smashed squeezed thick thin only cooked uncooked raw'));
function syncIngredientMatchWords(value){
 const words=syncIngredientWords(value),typed=words.some(w=>['oil','sauce','pepper','sugar'].includes(w));
 return words.filter(w=>!syncIngredientPrep.has(w)||(typed&&['thin','thick'].includes(w)));
}
function syncIngredientNameWords(value){
 let text=normalizeRecipeText(ingredientLine(value)).replace(/\(s\)/gi,'s').replace(/^\s*[\d\s.\/\u2044\u00bc-\u00be\u2150-\u215e]+(?:to|or|and|&)\s+(?=[\d\u00bc-\u00be\u2150-\u215e])/i,'').replace(/^\s*enough\s+/i,'').replace(/\(\s*(?:cold|chilled|warm|hot|(?:at\s+)?room temperature)\s*\)/gi,' ').replace(/^(\s*(?:[\d\s.\/\u2044\u00bc-\u00be\u2150-\u215e]+\s+)?)(?:the\s+)?(juice|zest)\s+(?:of|from)\s+(?:(?:[\d\u00bc-\u00be\u2150-\u215e][\d\s.\/\u2044\u00bc-\u00be\u2150-\u215e]*|an?|one|two|half)\s+)?(?:an?\s+)?(lemon|lime|orange|grapefruit)s?\b/i,'$1$3 $2');/* v990 (O20): 'Juice of \u00bd lime' is lime juice; '4 to 6 green onions' is green onions, not 'to green onions' */
 // Dietary/fat descriptors ("dairy-free, soy-free", "full-fat", "unsweetened") don't change which food a step means.
 text=text.replace(/\([^()]*\b(?:bone|skin)[- ]?(?:in|on|off|less)\b[^()]*\)/gi,' ').replace(/\b(?:bone|skin)[- ](?:in|on|off)\b/gi,' ').replace(/\b(?:boneless|skinless)\b/gi,' ');/* v818/v819 (O20): 'bone-in, skin-on chicken thighs' is chicken thighs; the commas stay, and the name is the first part with a food word */
 text=text.replace(/\b[a-z]+[- ]free\b\s*,?/gi,' ').replace(/\b(?:full|low|reduced|non)[- ]fat\b\s*,?/gi,' ').replace(/\b(?:unsweetened|sweetened|unsalted|salted)\b/gi,' ').split(/[,;]/).find(part=>/[a-z]{2,}/i.test(part.replace(/\b(?:\d\S*|lbs?|pounds?|oz|ounces?|kg|grams?|cups?|tbsp|tsp|pieces?|large|small|medium|big|extra)\b/gi,' ')))??'';/* v852 (O20 checker): '1/3 cup large, unsweetened coconut flakes' is coconut flakes, not 'large' */
 // Trailing usage/quantity notes aren't part of a name (e.g. "salt to start").
 text=text.replace(/\b(?:to\s+(?:taste|start|finish|serve|sprinkle|reach|cover|drizzle)|as\s+(?:needed|required|desired)|plus\b|for\s+(?:serving|garnish|garnishing|topping)|or\s+(?:more|less)|cut\s+(?:into|in)|(?:sliced|diced|chopped|crushed)\s+into)\b.*$/i,'');
 const words=syncIngredientMatchWords(text);
 // Units are stripped from the quantity prefix, not from food names such as cloves.
 while(words.length>1&&syncIngredientUnits.has(words[0]))words.shift();
 return words;
}
function syncIngredientStepText(value){
 // Keep clause/conjunction boundaries so "rice, noodles" cannot become "rice noodles".
 value=String(value).replace(/\b(lemon|lime|orange|grapefruit|apple|pineapple)\s+and\s+(lemon|lime|orange|grapefruit|apple|pineapple)\s+(juice|zest)\b/gi,'$1 $3 and $2 $3').replace(/\b(garlic|onion)\s+and\s+(garlic|onion)\s+powder\b/gi,'$1 powder and $2 powder');/* v818 (O20): 'the orange and lime juice' names both juices */
 return ' '+String(value).split(/[,;.!?\n]+/).map(part=>syncIngredientMatchWords(part).join(' ')).join(' | ')+' ';
}
function syncIngredientSpecificity(alias,text,index){
 const family=alias.split(' ').at(-1),after=text.slice(index+1+alias.length).trim().split(/\s+/)[0];
 if(alias==='ice'&&/^(?:bath|water|cream|pack)$/.test(after))return false;
 if(after==='sauce'&&/^(?:worcestershire|sriracha|tabasco|hoisin|teriyaki)$/.test(alias))return true;/* v852 (O20 checker): '1/4 cup Worcestershire' is 'the Worcestershire sauce' in a step */
 if(after==='flake'&&/(?:^| )chili(?: pepper)?$/.test(alias))return false;/* v1187: 'red chili pepper flakes' is neither the powder nor a pepper */
 if(['free','substitute','oil','sauce','powder','paste','extract','puree','salt','sugar','pepper','milk','broth','stock'].includes(after))return false;
 const qualifiers={oil:new Set(['olive','extra','virgin','neutral','sesame','toasted','annatto','chili','coconut','sunflower','peanut','vegetable','canola','avocado']),sauce:new Set(['thin','thick','light','dark','sweet','hot','chili','fish','soy','oyster','hoisin','tomato','barbecue','bbq']),sugar:new Set(['white','brown','light','dark','coconut','palm','rock','powdered','icing','caster','cane','granulated','raw','turbinado','demerara']),pepper:new Set(['black','white','red','green','yellow','orange','pink','bell','cayenne','chili','sichuan','szechuan']),broth:new Set(['beef','chicken','pork','turkey','duck','fish','seafood','vegetable','mushroom','bone']),stock:new Set(['beef','chicken','pork','turkey','duck','fish','seafood','vegetable','mushroom','bone']),noodle:new Set(['rice','egg','wheat','glass','soba','udon']),milk:new Set(['coconut','almond','oat','soy','rice','cashew','goat','evaporated','condensed'])};
 if(!qualifiers[family])return true;
 const before=text.slice(0,index).trim().split(/\s+/).at(-1);
 return !qualifiers[family].has(before);
}
// v990 (O20): two lines one name can mean in the same section ('4 tbsp butter' and '1 tbsp butter'). In order: the amount the step states picks the line
// (within 15%, recipes round; an amount that fits no line links nothing); 'cold'/'melted' picks the line that says so; differently named lines are all
// meant by a plural ('the chiles' = guajillo and ancho), never guessed at otherwise; else the line nearest the step's other ingredients, else the first unused.
function recipeSameNamePick(tokens,lineOf,stepText,used,alias,anchors){
 const loose=s=>String(s).replace(/(\d)(g|kg|ml|l|oz|lbs?)\b/gi,'$1 $2'),said=loose(stepText),last=alias.split(' ').at(-1),order=[...lineOf.keys()],name=t=>syncIngredientNameWords(lineOf.get(t).replace(/\([^)]*\)?/g,' ')).join(' ');
 /* 'salt for shrimp' is not the shrimp; plain 'oil' is the cooking oil, not sesame or chili oil */{const named=tokens.filter(t=>(' '+name(t).replace(/ for .*$/,'')).endsWith(' '+alias));if(named.length)tokens=named}
 if(alias==='oil'){const plain=tokens.filter(t=>!/\b(?:sesame|chil[ie]|truffle)\b/i.test(lineOf.get(t)));if(plain.length)tokens=plain}
 if(tokens.length===1)return tokens;
 let stated=false;const fits=[];
 for(const token of tokens){const line=loose(lineOf.get(token)),amount=stepIngredientAmount(said,line);if(!amount||amount.remaining)continue;stated=true;
  const q=parseRecipeQuantity(line);if(!q||(groceryQuantityUnits[ingredientUnitWord(line).toLowerCase()]||'')!==amount.unit)continue;
  const off=amount.amount<q.lo?1-amount.amount/q.lo:amount.amount>q.hi?1-q.hi/amount.amount:0;if(off<=.15)fits.push({token,off})}
 if(stated){if(!fits.length)return [];const best=Math.min(...fits.map(f=>f.off));tokens=fits.filter(f=>f.off===best).map(f=>f.token)}
 else{
  const state=said.toLowerCase().match(new RegExp('\\b(cold|melted|softened|toasted|cooked)\\s+(?:[a-z-]+\\s+)?'+last));
  if(state){const same=tokens.filter(t=>new RegExp('\\b'+state[1]+'\\b','i').test(lineOf.get(t)));if(same.length)tokens=same}
  if(tokens.length>1&&new Set(tokens.map(name)).size>1){const plural=(said.toLowerCase().match(/[a-z]+/g)||[]).some(w=>w.endsWith('s')&&w!==last&&syncIngredientWords(w)[0]===last);return plural?tokens:[]}
 }
 if(tokens.length===1)return tokens;
 const at=anchors.map(t=>order.indexOf(t)),near=t=>at.reduce((sum,i)=>sum+Math.abs(i-order.indexOf(t)),0);
 return [[...tokens].sort((a,b)=>near(a)-near(b)||used.has(a)-used.has(b)||order.indexOf(a)-order.indexOf(b)).find(t=>at.length||!used.has(t))].filter(Boolean);
}
// v1148 (O20, S402): 'all the pan sauce ingredients except the minced garlic': the foods named after 'except' are left out of the step, not linked to it.
// Returns the step without those words, and the words. The list ends at the sentence, a bracket, or the next thing to do ('and set aside', ', combine').
function recipeStepExceptions(text){
 const left=[],kept=String(text).replace(/\b(?:except(?:ing)?(?!ion)|excluding|apart from|aside from|other than|with the exception of|all but(?=\s+the\b))(?:\s+for)?\s+([^.;:!?()\n]+)/gi,(whole,list)=>{
  const end=list.search(/(?:,\s*|\s+)(?:(?:and|then|and then)\s+)?(?:set|whisk|stir|mix|combine|toss|blend|add|pour|place|put|bring|cook|simmer|boil|heat|fold|beat|rub|coat|marinate|let|leave|refrigerate|chill|cover|season|reserve|keep|taste|serve|sprinkle|spread|spoon|transfer|process|pulse|shake|mash|knead)\b|\s+(?:in|into|to|over|with|until|together|for|on|at|before|while|which|then)\s/i);
  const names=end<0?list:list.slice(0,end);left.push(names);return ' , '+(end<0?'':list.slice(end))});
 return {text:left.length?kept:String(text),left};
}
// v1167 (S418, her marked Thukpa pictures): a step can mention a food without using it: 'when the oil seems to separate', 'once the butter has melted' (how the pan looks),
// or 'you may have to add 1 to 2 cups extra stock' (an extra that is not in the list). Such a mention never links a food an earlier step already used.
// An extra does count when the line itself leaves room for it ('to taste', 'divided', 'plus more').
function recipeOnlyMentioned(text,start,end){
 const before=text.slice(0,start).split('|').at(-1),after=text.slice(end);
 if(/ (?:when|once|until|till|as soon|after|while|if) /.test(before+' ')&&/^ (?:is|are|has|have|begin|start|seem|look|separate|melt|thicken|turn|brown|bubble|shimmer|smell|evaporate|soften|boil|simmer|come|reach|release|rise|foam|sizzle|get|become|char|wilt) /.test(after)&&!/^[^|]*\| (?:then )?(?:remove|use|measure|weigh|take) (?:it |out )?\d* ?/.test(after))return 'state';/* 'once your levain is bubbly, remove 105 grams' does use it */
 const clause=before+text.slice(start).split('|')[0]+' ';
 return (/ (?:may|might|if needed|if necessary|as needed|if you need|if you want|if desired) /.test(clause+(text.slice(start).split('|')[1]||'')+' ')&&/ (?:extra|more|additional|another|splash) (?:[a-z]+ ){0,3}$/.test(before))?'extra':'';
}
// v1167: 'the veggies' are the vegetables no step names.
const recipeVegetables=new Set(['carrot','spinach','choy','choi','broccoli','cauliflower','zucchini','courgette','squash','celery','cabbage','kale','mushroom','asparagus','eggplant','potato','tomato','cucumber','lettuce','radish','beet','turnip','parsnip','leek','sprout','pea','corn','onion','chard','okra','fennel','daikon','jicama']);
function recipeVegetableLine(line){const w=syncIngredientNameWords(String(line).replace(/\([^)]*\)?/g,' '));return !w.some(x=>['powder','sauce','paste','oil','broth','stock','flake','salt','soup','juice','starch','syrup','chip','flour','meal','bread','seasoning','cornbread','tortilla'].includes(x))&&(w.some(x=>recipeVegetables.has(x))||/ (?:bell pepper|green bean|bamboo shoot|snap pea|snow pea) /.test(' '+w.join(' ')+' '))}
// v1164 (S415): different names for one food, as a step and an ingredient line may write them (words as syncIngredientWords gives them).
// Only true other names: no substitutes. Coriander is apart: its leaves are cilantro, its powder and seeds are not.
const recipeFoodNames=[['green onion','scallion','spring onion'],['cornstarch','corn starch','cornflour'],['chickpea','garbanzo bean','garbanzo'],['eggplant','aubergine'],['zucchini','courgette'],['shrimp','prawn'],['arugula','rocket'],['bell pepper','capsicum'],
 ['powdered sugar','confectioner sugar','confectioner s sugar','icing sugar'],['heavy cream','heavy whipping cream','whipping cream'],['mayonnaise','mayo'],['ketchup','catsup'],['yogurt','yoghurt'],['baking soda','bicarbonate soda','bicarbonate of soda'],
 ['red pepper flake','chili flake','red chili flake'],...[['sichuan','szechuan','szechwan'],['black'],['white'],['pink']].map(spellings=>spellings.flatMap(k=>[k+' pepper',k+' peppercorn',k+' pepper corn'])),['bok choy','pak choi','bok choi','pak choy'],['beet','beetroot'],['parmesan','parmigiano reggiano','parmigiano'],...['chicken','beef','vegetable','turkey','fish','pork','bone','seafood','mushroom'].map(k=>[k+' broth',k+' stock'])];
// Every other way to write a name: 'scallion' -> 'green onion', 'spring onion'.
function recipeOtherFoodNames(alias){
 const padded=' '+alias+' ',out=[];for(const names of recipeFoodNames){const own=names.filter(n=>padded.includes(' '+n+' ')).sort((a,b)=>b.length-a.length)[0];if(own)for(const n of names)if(n!==own)out.push(padded.replace(' '+own+' ',' '+n+' ').trim())}
 return out;
}
function recipeCilantroLine(line){const t=String(line).toLowerCase();return /\bcilantro\b/.test(t)&&!/\bdried\b/.test(t)||/\bcoriander\b/.test(t.replace(/\([^)]*\)?/g,' '))&&/\b(?:leaf|leaves|fresh|chopped|bunch|sprigs?|handful|stems?)\b/.test(t)&&!/\b(?:ground|powder|powdered|seeds?|dried)\b/.test(t)}
// v1188 (S435): a food no step links yet, by any word of its name that no other ingredient line has. These words say how, how much or what kind, never which food.
const recipeLooseWords=new Set(syncIngredientWords('and or with in to for from of the a an at if like you your any choice more less extra plus pure plain hot cold warm chilled soft ripe firm sweet sour dark light mild spicy white black red green yellow brown orange purple golden heavy low high sodium quality good best about each size sized inch baby new old fashioned style store bought homemade favorite natural kosher fine coarse flaky purpose all top bottom piece slice wedge strip cube half quarter part chunk ring head bag box package container bottle handful top topping garnish serving optional use used using see note prepared leftover baking active dry instant quick blend seasoning mix mixture powder sauce paste oil water ice salt pepper juice zest season taste needed room temperature pan dish bowl cooking spray bread cheese fat meat bone skin stick sheet cover dough crust filling batter liquid broth stock raw reserve reserved remaining fire roasted roast toasted smoked grilled one two three four five six eight ten half dozen tiny leaf than stuffing marinade dressing glaze topping frosting filling'));
// The word is part of another food or thing: 'sour cream', 'cream cheese', 'sugar mixture'.
function recipeLooseWordAt(text,word,at,own){
 const before=text.slice(0,at).trim().split(/\s+/).at(-1),after=text.slice(at+1+word.length).trim().split(/\s+/)[0];
 if(['powder','sauce','paste','oil','juice','zest','peel','mixture','mix','cheese','milk','broth','stock','cream','syrup','vinegar','flour','sugar','butter','bread','seed','water','salt','extract','chip','seasoning','dough','batter','filling','topping','glaze','dressing','marinade','pan','sheet','bowl','liqueur','rub','crust','layer','side','skin','fat','bone','wrapper','cutter'].includes(after)&&!own.has(after))return false;
 if(['cream','butter','milk','sugar','flour','cheese','vinegar','bean','seed'].includes(word)&&before&&!own.has(before)&&!/^(?:the|and|or|with|add|in|of|a|your|half|all|remaining|warm|cold|melted|softened|soft|stir|whisk|combine|mix|beat|pour|cup|tablespoon|tbsp|teaspoon|tsp|stick|gram|g|room|cream|melt|brush|sprinkle|then|to|more|some|both|extra|sift|together|heat|bring|into|by|until)$/.test(before))return false;
 return true;
}
// Things a recipe makes from a section of its own: 'Spice paste', 'For the pan sauce:'.
const recipePartTypes=new Set(['sauce','marinade','dressing','glaze','mixture','mix','rub','filling','topping','seasoning','batter','dough','crust','broth','salsa','frosting','paste','vinaigrette','gravy','syrup','icing','slaw','relish','crumble','streusel','pesto','aioli']);
// v1163 (S414): 'Add the ground paste to the oil' uses the section 'Spice paste': its whole name, or 'the ... paste' when it is the only paste section.
// 'tomato paste' or 'the soy sauce' is another food, so only plain words may stand between.
function recipeUsesSection(stepText,heading,headings){
 const core=h=>{const w=syncIngredientWords(h);while(w.length>1&&['for','the','to','make','a'].includes(w[0]))w.shift();if(w.length>1&&w.at(-1)==='ingredient')w.pop();return w},w=core(heading),type=w.at(-1);if(!recipePartTypes.has(type))return false;
 const words=String(stepText).split(/[,;:.!?()\n]+/).map(part=>syncIngredientWords(part).join(' ')).join(' | '),raw=' '+words+' ';
 if(w.length>1&&raw.includes(' '+w.join(' ')+' '))return true;
 if(headings.filter(h=>core(h).at(-1)===type).length!==1)return false;
 return new RegExp(' (?:the|your|this|that|all|half|its|prepared|reserved|remaining)(?: (?:of|the|all|ground|prepared|reserved|remaining|blended|fresh|homemade|mixed|whisked|smooth|finished|cooled|warm|hot|cold|chilled|entire|whole|rest))* '+type+' ').test(raw);
}
// v1148 (O20, S402): the ingredient sections a step names: 'the pan sauce ingredients' is the section 'For the pan sauce:'. The fullest name wins
// ('dipping sauce ingredients' is not the plain 'Sauce' section); a bare 'the sauce ingredients' finds 'Pan sauce' when it is the only sauce section.
function recipeNamedSections(stepText,headings,groupCounts){
 const raw=' '+syncIngredientWords(stepText).join(' ')+' ',types=[...recipePartTypes],hits=[];
 const said=name=>raw.includes(' '+name+' ingredient ')||new RegExp(' ingredient (?:for|of|in) (?:the |your )?'+name+' ').test(raw);
 const cores=headings.map(heading=>{const w=syncIngredientWords(heading);while(w.length>1&&['for','the','to','make','a'].includes(w[0]))w.shift();if(w.length>1&&w.at(-1)==='ingredient')w.pop();return w});
 headings.forEach((heading,i)=>{
  if(groupCounts.get(heading)!==1)return;const w=cores[i],type=w.at(-1),names=[syncIngredientWords(heading).join(' '),w.join(' ')];
  if(w.length>1&&types.includes(type))names.push(w.slice(0,-1).join(' '));/* v792: 'Nam Jim Jaew sauce:' is named 'the Nam Jim Jaew ingredients' */
  const name=names.filter(Boolean).find(said);if(name){hits.push({heading,name});return}
  if(w.length>1&&types.includes(type)&&cores.filter(c=>c.at(-1)===type).length===1&&new RegExp(' (?:the|all|together|combine|mix|whisk|stir|blend|add) '+type+' ingredient | ingredient for (?:the )?'+type+' ').test(raw))hits.push({heading,name:type});
 });
 return hits.filter(h=>!hits.some(o=>o!==h&&o.name.endsWith(' '+h.name)&&!raw.replaceAll(' '+o.name+' ',' ').includes(' '+h.name+' '))).map(h=>h.heading);
}
// v1149 (O20, S403): 'Mix all ingredients' in a recipe without sections. 'all' = the step says all; 'plain' = 'Place ingredients in a blender', 'Mix everything'.
function recipeAllIngredientsKind(text){
 if(/^\s*for the [a-z ]+:|\bingredients (?:for|of) (?:the|your)\b/i.test(text))return '';/* 'For the sauce: whisk all ingredients' is only a part of the recipe */
 const t=' '+String(text).toLowerCase().replace(/[^a-z]+/g,' ')+' ',verb='(?:mix|mixing|mixed|combine|combining|blend|whisk|stir|toss|place|put|add|pour in|pour|dump|throw|boil|simmer|cook|process|puree|pulse|shake|build)(?: up| together| in)?';
 if(new RegExp(' '+verb+' all (?:of )?(?:the |your )?ingredients | (?:in|with) all (?:of )?(?:the |your )?ingredients ').test(t))return 'all';
 return new RegExp(' '+verb+' (?:the |your )?ingredients | '+verb+' everything ').test(t)?'plain':'';
}
// v1153 (S408): 'the minced garlic for the sauce': the words right after the food name its section ('For the pan sauce:').
function recipeStepPurposeSection(after,sections){
 const m=after.match(/^\s*for ([a-z]+(?: [a-z]+)?)(?= |$)/);if(!m)return undefined;
 const core=s=>{const w=syncIngredientWords(s);while(w.length>1&&['for','the','to','make','a'].includes(w[0]))w.shift();return w};
 const said=m[1].split(' '),hits=sections.filter(s=>{if(!s)return false;const w=core(s).join(' ');return w===said.join(' ')||w===said[0]});if(hits.length===1)return hits[0];
 const ends=sections.filter(s=>s&&core(s).at(-1)===said[0]);return ends.length===1?ends[0]:undefined;
}
// v1153 (S408): 'the minced garlic' is '1 clove garlic, minced', not '10 cloves garlic, mashed': only when one line alone says the same preparation.
function recipePreparedPick(tokens,lineOf,stepText,alias){
 const how=String(stepText).toLowerCase().match(new RegExp('\\b(minced|mashed|sliced|chopped|diced|grated|crushed|toasted|melted|softened|shredded|cubed|peeled|dried|fresh)\\s+(?:[a-z-]+\\s+)?'+alias.split(' ')[0]))?.[1];
 const same=how?tokens.filter(t=>new RegExp('\\b'+how+'\\b','i').test(lineOf.get(t))):[];return same.length===1?same:[];
}
// S506 (Elisabeth's Crispy Fish Tacos, 2027-01-01): a step's general word for a kind of food: 'the fish' is the tilapia or cod, 'the pasta' the linguine. line = ingredient lines of that kind, said = the word in a step.
// Each links only ingredients no step names, to the first step that uses the word; fish sauce, pasta water or the cheese mixture are other things.
const recipeFoodKinds=[
 {said:'fish|fillets?|filets?',line:/\b(?:fish|tilapia|cod|salmon|halibut|haddock|trout|tuna|snapper|mahi|flounder|sole|catfish|sea ?bass|branzino|swordfish|pollock|barramundi|grouper|rockfish|perch|walleye|basa|swai|monkfish|mackerel|sardines?|hake|whiting|arctic char)\b/,first:true},
 {said:'seafood|shellfish',line:/\b(?:fish|tilapia|cod|salmon|halibut|haddock|snapper|mahi|shrimps?|prawns?|scallops?|clams?|mussels?|crab|crabmeat|lobster|squid|calamari|octopus|oysters?|crawfish|crayfish)\b/},
 {said:'meats?',line:/\b(?:beef|pork|lamb|veal|venison|chicken|turkey|duck|sausages?|chorizo|bacon|ham|steaks?|brisket|roast)\b/},
 {said:'cheeses?',line:/\b(?:cheese|cheddar|mozzarella|parmesan|parmigiano|provolone|gouda|gruy[eè]re|feta|cotija|monterey jack|pepper jack|colby|swiss|pecorino|asiago|fontina|havarti|queso fresco|velveeta)\b/,not:/\b(?:cream cheese|cottage|ricotta|mascarpone)\b/,first:true},
 {said:'pasta|noodles',line:/\b(?:pasta|noodles?|spaghetti|linguin[ei]|fettuc+in[ei]|penne|rigatoni|macaroni|farfalle|fusilli|rotini|ziti|tagliatelle|pappardelle|bucatini|orzo|ravioli|tortellini|gnocchi|cavatappi|gemelli|angel hair|vermicelli|(?:jumbo|medium|small|pasta) shells|udon|soba|ramen)\b/,first:true},
 {said:'herbs',line:/\b(?:parsley|cilantro|basil|mint|dill|chives?|tarragon|thyme|rosemary|sage|oregano)\b/,not:/\b(?:dried|ground|teaspoons?|tsp)\b/},
 {said:'greens',line:/\b(?:spinach|kale|chard|arugula|collards?|mustard greens|lettuce|romaine|mesclun|spring mix|watercress)\b/},
 {said:'nuts',line:/\b(?:walnuts?|pecans?|almonds?|cashews?|pistachios?|hazelnuts?|macadamias?|peanuts?|pine nuts?)\b/,not:/\b(?:butter|milk)\b/,first:true},
 {said:'berries',line:/\b(?:strawberr|blueberr|raspberr|blackberr|cranberr|elderberr|cherr)(?:y|ies)\b/,first:true},
 {said:'fruit',line:/\b(?:(?:straw|blue|rasp|black|cran)berr(?:y|ies)|cherr(?:y|ies)|peach(?:es)?|apples?|pears?|mango(?:es)?|plums?|apricots?|nectarines?|pineapple|rhubarb)\b/},
 {said:'beans',line:/\b(?:beans?|cannellini|chickpeas?|garbanzos?)\b/,not:/\b(?:green|vanilla|coffee|espresso|cocoa) beans?\b|\bbean (?:sprouts?|curd)\b/},
 {said:'milk',line:/\bmilk\b/,not:/\b(?:butter|condensed|evaporated|powdered|dry) ?milk\b|\bmilk (?:powder|chocolate)\b/,one:true}];
const recipeKindBefore=new Set('the your all any and or with add in of to on into over top a some both half more remaining rest reserved shredded grated crumbled sliced chopped cubed diced cooked uncooked raw drained rinsed fresh dry dried marinated seasoned prepared browned coated thawed cut whole boil place put season pat cook sprinkle stir fold toss combine mix rinse drain wash grill fry sear bake flip rub brush lay arrange dredge dip remove transfer slice chop mash tender soaked toasted then pour whisk cooled boiled each extra melt layer spread mince soak'.split(' '));
const recipeKindAfter=new Set('sauce oil stock broth mixture mix water powder paste seasoning rub marinade filling taco tacos sandwich soup stew salad cake cakes sticks stick spatula basket fingers skin bones bone side dough ball balls loaf crust juice juices dressing layer thermometer pounder grinder grater cutter package packet roll rolls shake syrup pan dish bath butter flour crumbs crisps chips topping blend cleaver tenderizer free roux toast bag compote pie jam cobbler spread'.split(' '));
function recipeKindLine(line,kind){const t=String(line).toLowerCase().replace(/\([^)]*\)?/g,' ').split(/[,;]|\bfor (?:the|serving|garnish)\b/).find(p=>/[a-z]{3,}/.test(p.replace(/\b(?:\d\S*|lbs?|pounds?|ounces?|cups?|large|small|medium)\b/g,' ')))||'';
 return kind.line.test(t)&&!kind.not?.test(t)&&!/\b(?:sauces?|oil|broth|stock|paste|powder|seasonings?|soup|juice|dressing|bouillon|base|rub|flavou?r(?:ed|ing)?|extract|vinegar|jam|jelly|syrup|flour|crackers?|bread|rolls?|tortillas?|cider|liqueur)\b/.test(t)}
// The step uses the word for the food itself: not 'until the cheese melts', 'do not add cheese yet' or 'goat cheese' (a name of its own).
function recipeSaysKind(text,kind){
 const t=String(text).toLowerCase(),find=new RegExp('\\b('+kind.said+')\\b(?![-\u2019\'])','g');let m;
 while((m=find.exec(t))){const clause=t.slice(0,m.index).split(/[.;:!?()\n]/).at(-1),before=clause.match(/([a-z]+)[\s-]*$/)?.[1],after=t.slice(m.index+m[0].length).match(/^\s+([a-z]+)/)?.[1];
  if(before&&!recipeKindBefore.has(before)||after&&recipeKindAfter.has(after)||/\b(?:until|till|when|while|whilst|once|after|before|if|not|don.t|without|because|so)\b[^,]*$/.test(clause)||/^\s+(?:is|are|has|have|was|were|should|will)\b/.test(t.slice(m.index+m[0].length)))continue;return true}
 return false;
}
function recipeIngredientMatches(meal){
 const legacy=recipeLegacyLinker(meal),sectionOf=new Map(),serving=new Set(),cutAliases=new Set(),meatTokens=new Set(),toolTokens=new Set(),tailAliases=new Set();let servingPart=false;
 const all=cookingItemTokens(meal),items=recipeAssociationItems(meal),allowed=new Set(items.ingredients.map(i=>i.token));
 const ambiguous=new Set(['sauce','oil','mixture','ingredient','filling','topping','dressing','marinade','powder','fresh','ground']);
 const aliases=new Map(),groups=new Map(),groupCounts=new Map();let group='';
 const add=(alias,token,derived=false)=>{if(!aliases.has(alias))aliases.set(alias,{exact:new Set(),derived:new Set()});aliases.get(alias)[derived?'derived':'exact'].add(token)};
 for(const ingredient of all.ingredients){
  const heading=syncIngredientHeading(ingredient.text);if(heading)servingPart=/serv|garnish|topping/i.test(heading);else if(/^(?:to serve|serve with|for serving|for (?:the )?garnish|garnish(?:es)?|toppings?)\s*:?$/i.test(ingredient.text.trim()))servingPart=true;if(servingPart||/\b(?:to garnish|for garnish|garnish|for serving|to serve)\b/i.test(ingredient.text))serving.add(ingredient.token);if(heading){group=heading;groupCounts.set(group,(groupCounts.get(group)||0)+1);if(!groups.has(group))groups.set(group,[]);continue}
  if(!allowed.has(ingredient.token))continue;
  sectionOf.set(ingredient.token,group);
  if(group)groups.get(group).push(ingredient.token);
  const words=syncIngredientNameWords(ingredient.text);
  if(!words.length)continue;
  if(['skewer','toothpick','twine'].includes(words.at(-1)))toolTokens.add(ingredient.token);/* v836 (O20, her rule 2026-12-18): skewers link only to the first step that names them, like meat */
  const phrase=words.join(' ');if(phrase.length>=4&&!ambiguous.has(phrase))add(phrase,ingredient.token);
  /* v852 (O20 checker on her backups): a step names the food without the descriptors in front ('old-fashioned oats' -> 'the oats', 'slivered almonds' -> 'almonds',
     'reduced-sodium beef broth' -> 'the beef broth'). Each shorter ending of the name is a derived name (used when one ingredient has it, or by section);
     a bare type word that needs its qualifier ('oil', 'pepper', 'sugar', 'salt', 'broth'...) is never one on its own. */
  const noBrackets=syncIngredientNameWords(String(ingredient.text).replace(/\([^)]*\)?/g,' ')),joining=w=>['or','and','of','with','in','to','for','from','see','note','use'].includes(w);/* v990: words in a bracket note ('linguine (reserve 1 cup cooking liquid)') neither spoil the name nor block its shorter forms */
  if(!legacy&&words.length>1&&!(noBrackets.length?noBrackets:words).some(joining)){const typed=new Set(['pepper','oil','sauce','sugar','salt','broth','stock','milk','powder','paste','vinegar','juice','zest','seasoning','extract','flake','seed','water','cream','butter','syrup','mix','leaf','or','and','cube','piece','meat','onion','wedge','slice','quarter','half','chunk','strip','clove','sprig','stick','can','bag','jar','box','tin','pkg','crisp','chicken','beef','pork','lamb','turkey','duck']),herbs=/^(?:parsley|cilantro|basil|mint|dill|chive)$/,base=(noBrackets.length?noBrackets:words).filter(w=>!/^(?:each|ounce|oz|lb|pound|gram|g|approx|about|inch|cup)$/.test(w));/* her lines carry notes in brackets ('(6 ounces each)'): those words are never the food */{const whole=base.join(' ');if(whole!==phrase&&whole.length>=4&&!ambiguous.has(whole)&&!(base.length===1&&(typed.has(whole)||herbs.test(whole)&&/\bdried\b/i.test(ingredient.text))))add(whole,ingredient.token,true)}for(let k=1;k<base.length;k++){const tail=base.slice(k);if(tail[0].length<3||tail.some(w=>['or','and','of','with','in','to','for','from'].includes(w))||tail.length===1&&(typed.has(tail[0])||herbs.test(tail[0])&&/\bdried\b/i.test(ingredient.text)))continue;const t=tail.join(' ');if(t.length>=(tail.length===1?3:4)&&!ambiguous.has(t)){add(t,ingredient.token,true);if(tail.length===1)tailAliases.add(t)}}}
  if(!legacy&&words.length===2&&words[1]==='sauce'&&/^(?:worcestershire|sriracha|tabasco|hoisin|teriyaki)$/.test(words[0]))add(words[0],ingredient.token,true);
  // Prepared forms can share an unambiguous food name, but never erase oil/sauce/spice/sugar types.
  if(words.length>1&&['paste','puree','powder','extract'].includes(words.at(-1))&&!words.some(w=>['oil','sauce','pepper','sugar','chili','curry','baking'].includes(w))){/* v796: 'baking powder' is never 'baking' ('a baking sheet') */const base=words.slice(0,-1).join(' ');if(base.length>=4&&!ambiguous.has(base))add(base,ingredient.token,true)}
  // Spice/paste names with leading descriptors ("mild yellow curry powder") are often written shorter in steps ("curry powder").
  if(words.length>2&&['paste','powder'].includes(words.at(-1))){const tail=words.slice(-2).join(' ');if(tail.length>=4&&!ambiguous.has(tail))add(tail,ingredient.token,true)}
  // Generic food references are allowed only for constrained forms/cuts and a unique candidate.
  const meat=new Set(['beef','pork','chicken','lamb','turkey','duck']),cuts=new Set(['chuck','roast','steak','shank','brisket','rib','loin','tenderloin','breast','thigh','fillet','mince','bone','in','out','cubed','drumstick','wing','leg','tender','chop','cutlet','shoulder','belly']);/* v836 (O20): 'pork chops', 'pork shoulder' are found by 'pork' */
  if(!legacy){const bw=syncIngredientNameWords(String(ingredient.text).replace(/\([^)]*\)?/g,' '));if(bw.some((w,i)=>meat.has(w)&&i<bw.length-1&&(cuts.has(bw.at(-1))||['liver','bone','rib','roast','steak','tenderloin'].includes(bw.at(-1))))||bw.length>1&&['steak','tenderloin','brisket','roast','rib'].includes(bw.at(-1))&&!bw.includes('celery'))meatTokens.add(ingredient.token)}/* v852 (O20 checker): 'boneless skinless chicken thighs', 'chicken livers' are meat too: they link only to their first step */
  if(words.length>1&&meat.has(words[0])&&words.slice(1).every(w=>cuts.has(w)))add(words[0],ingredient.token,true);
  if(words.length>1&&['broth','stock','noodle','pasta'].includes(words.at(-1)))add(words.at(-1),ingredient.token,true);
  if(words.length>1&&['chili','vinegar','paprika','avocado','tomato','potato','mushroom'].includes(words.at(-1)))add(words.at(-1),ingredient.token,true);/* v818 (O20): 'white vinegar', 'smoked paprika', 'ripe avocados' are found by the plain food word too (derived: one candidate or the step's section) *//* v817 (O20): a step that says just 'chili' finds '1 Thai chili' (derived: needs one candidate) */
  // Short names must be explicit, familiar food names rather than measurement fragments.
  if(words.length===1&&['egg','ham','tea'].includes(phrase))add(phrase,ingredient.token);
  if(!legacy){const short=(noBrackets.length?noBrackets:words).join(' ');if(['oil','pea','ice','rum','gin','oat'].includes(short))add(short,ingredient.token)}/* v990 (O20): a line that is only '2 tbsp oil', '1 cup frozen peas' or 'ice' */
  // v791: '1/2 cup pepperoncini plus 2 tbsp brine' also names the brine.
  {const plus=String(ingredientLine(ingredient.text)).match(/\bplus\s+(?:\d[\d\s\/.\u00bc-\u00be\u2150-\u215e-]*|a\s+|some\s+)(.+)$/i);if(plus&&!/^(?:more|extra)\b/i.test(plus[1])){const extra=syncIngredientNameWords(plus[1]).join(' ');if(extra.length>=4&&!ambiguous.has(extra))add(extra,ingredient.token)}}
  // v790 (O6): steps usually say just 'pepper', 'salt' or 'steak'.
  if(!legacy){
   if(words.length===2&&words[1]==='pepper'&&['black','white'].includes(words[0]))add('pepper',ingredient.token,true);
   if(words.length===2&&words[1]==='salt'&&['kosher','sea','table','fine','flaky','coarse','pink'].includes(words[0]))add('salt',ingredient.token,true);
   if(words.length>1&&words.length<=3&&['steak','roast','brisket','tenderloin'].includes(words.at(-1))){add(words.at(-1),ingredient.token,true);cutAliases.add(words.at(-1))}
   /* v797 (O20 miss, Drummies step 1): 'Pat the drumsticks dry' names '12 chicken drumsticks' */if(words.length>1&&words.length<=3&&meat.has(words[0])&&['drumstick','thigh','breast','wing','leg','tender','chop','cutlet','shoulder'].includes(words.at(-1))){/* v836 (O20): 'Pat the chops dry' names '4 bone-in pork chops' */add(words.at(-1),ingredient.token,true);cutAliases.add(words.at(-1))}
   if(words.length===2&&words[0]==='garlic'&&words[1]==='clove')add('garlic',ingredient.token);
   if(words.length>1&&words.length<=3&&['potato','carrot','tomato','rice','bean','pea','cauliflower','broccoli','zucchini','mushroom','shrimp','cabbage','spinach'].includes(words.at(-1)))add(words.at(-1),ingredient.token,true);
   if(words.length>1&&words.length<=3&&['parsley','cilantro','basil','mint','dill','thyme','rosemary','chive'].includes(words.at(-1))&&!/\bdried\b/i.test(ingredient.text))add(words.at(-1),ingredient.token,true);/* v836 (O20): 'the parsley' finds 'flat-leaf parsley'; dried herbs stay with 'seasonings' */
   if(words.length===2&&words[1]==='onion'&&['white','yellow','red','sweet','brown','spanish','vidalia'].includes(words[0]))add('onion',ingredient.token,true);
   if(['beef','pork','lamb','roast','steak','brisket','shank','chuck','shoulder','tenderloin','loin','rib'].includes(words.at(-1))||words.length>1&&meat.has(words[0])&&words.slice(1).every(w=>cuts.has(w))||words.length===1&&meat.has(words[0])){add('meat',ingredient.token,true);cutAliases.add('meat');meatTokens.add(ingredient.token)}
   // v792: 'the oil' finds the oil line (several oils go by section); 'lime' finds lime wedges; 'rolls' finds hoagie rolls.
   if(words.length>1&&words.length<=3&&words.at(-1)==='oil')add('oil',ingredient.token,true);
   if(words.length>1&&words.slice(1).every((w,i,a)=>['wedge','slice','quarter'].includes(w)||w==='or'&&i>0&&i<a.length-1))add(words[0],ingredient.token,true);/* v1164: also 'Lemon wedges/slices' */
   if(words.length>1&&words.length<=3&&['roll','bun','tortilla','bread','pita','naan','bagel','baguette'].includes(words.at(-1)))add(words.at(-1),ingredient.token,true);
   // v792: 'ginger paste or freshly grated ginger' / 'palm sugar or brown sugar': each choice is a name.
   {const line=String(ingredientLine(ingredient.text)).split(/[,;(]/)[0];if(/\s+or\s+/i.test(line))for(const part of line.split(/\s+or\s+/i)){const altWords=syncIngredientNameWords(part),alt=altWords.join(' ');if(altWords.length&&meat.has(altWords[0])&&altWords.slice(1).every(w=>cuts.has(w))){meatTokens.add(ingredient.token);add(altWords[0],ingredient.token,true);add('meat',ingredient.token,true);cutAliases.add('meat')/* v1153 (S408): 'pork shoulder or pork loin' is 'the pork' in a step */}if(alt.length>=4&&!ambiguous.has(alt)&&alt!==phrase)add(alt,ingredient.token)}{const lasts=line.split(/\s+or\s+/i).map(part=>syncIngredientNameWords(part).at(-1));const shared=lasts[0];if(lasts.length>1&&shared&&shared.length>=4&&!ambiguous.has(shared)&&lasts.every(w=>w===shared))add(shared,ingredient.token,true)/* v816: 'cane vinegar or white vinegar' is just 'vinegar' in a step */}}
   // v793: a brand before the food ('Johnny's seasoning salt') is not needed in a step ('seasoning salt').
   if(words.length>3&&words[1]==='s'){const rest=words.slice(2).join(' ');if(rest.length>=4&&!ambiguous.has(rest))add(rest,ingredient.token,true)}
   // v792: 'Resting juices from the steak' is 'the steak juices' in a step.
   {const from=String(ingredientLine(ingredient.text)).match(/^(?:resting\s+|reserved\s+)?([a-z ]+?)\s+from\s+the\s+([a-z]+)\s*$/i);if(from){const w=syncIngredientWords(from[2]+' '+from[1]).join(' ');if(w.length>=4)add(w,ingredient.token)}}
   // v792: 'Neutral oil, for the grates' belongs to the step that oils the grate.
   {const use=String(ingredient.text).match(/\bfor\s+(?:the\s+)?([a-z][a-z ]{2,20}?)\s*(?:$|[,;(])/i);if(use){const w=syncIngredientWords(use[1]).join(' ');if(w.length>=4&&!ambiguous.has(w)&&!/\b(?:serving|garnish|sauce|marinade|dressing|glaze|topping|filling|dipping|later|brushing)\b/.test(w))add(w,ingredient.token,true)}}
  }
 }
 /* v1188 (S435): a step may leave out a word in the middle: 'hot chili oil' is 'Hot chili pepper oil', 'rice vinegar' is 'rice wine vinegar'. Only when one line fits and no line has that name itself. */
 if(!legacy){const own=new Set(aliases.keys()),short=new Map();for(const i of items.ingredients){if(syncIngredientHeading(i.text))continue;const w=syncIngredientNameWords(String(i.text).replace(/\([^)]*\)?/g,' '));if(w.length<3||w.length>6||['cube','piece','slice','wedge','strip','stick','half','chunk'].includes(w.at(-1))||w.some(x=>['or','and','of','with','in','to','for','from'].includes(x)))continue;
   for(let mask=1;mask<1<<(w.length-1);mask++){const kept=w.filter((x,k)=>k===w.length-1||mask&1<<k),name=kept.join(' ');if(kept.length<2||kept.length===w.length||own.has(name)||recipePartTypes.has(w.at(-1))&&kept.length<3)continue;if(!short.has(name))short.set(name,new Set());short.get(name).add(i.token)}}
  for(const [name,tokens] of short)if(tokens.size===1)add(name,[...tokens][0],true)}
 // v1164 (S415): other names for the same food, only for a name no ingredient line has itself.
 const herbAliases=new Set();
 if(!legacy){const own=new Set(aliases.keys());for(const [alias,choices] of [...aliases])for(const other of recipeOtherFoodNames(alias))if(!own.has(other)){const exact=choices.exact.size>0;(exact?choices.exact:choices.derived).forEach(t=>add(other,t,!exact))}
  /* v1166 (S417, her yes 2026-12-30): the one substitute: 'soy sauce' in a step is the coconut aminos, only when no other line lists soy sauce */
  if(!own.has('soy sauce')){const aminos=items.ingredients.filter(i=>/\bcoconut aminos\b/i.test(i.text));if(aminos.length&&!items.ingredients.some(i=>!aminos.includes(i)&&/\b(?:soy sauce|soya sauce|shoyu|tamari)\b/i.test(i.text)))aminos.forEach(i=>add('soy sauce',i.token,true))}
  /* v1187 (S434): 'red chili pepper' in a step is the chili powder, only when no other line is a chili (a chili oil or sauce is its own food) */
  const chilis=items.ingredients.filter(i=>/\b(?:chill?i(?:e?s)?|chiles?|cayenne|jalape[nñ]os?|serranos?|habaneros?|pepper flakes)\b/i.test(i.text)&&!/\b(?:oil|sauce|crisp)\b/i.test(i.text));
  if(chilis.length===1&&/\b(?:chill?i|chile)(?: pepper)? powder\b/i.test(chilis[0].text))for(const name of ['red chili pepper','chili pepper','red chili'])if(!own.has(name))add(name,chilis[0].token,true);
  for(const i of items.ingredients)if(recipeCilantroLine(i.text))for(const name of ['cilantro','coriander leaf','coriander'])if(!own.has(name)){add(name,i.token,true);if(name==='coriander')herbAliases.add(name)}}
 const sectionOrder=[...new Set(items.ingredients.map(i=>sectionOf.get(i.token)??''))];let context;
 const topSection=tokens=>{const c=new Map();for(const t of tokens){const s=sectionOf.get(t)??'';c.set(s,(c.get(s)||0)+1)}let best,n=0;for(const [s,k]of c)if(k>n){best=s;n=k}return best};
 const manual=new Map(validRecipeIngredientLinks(meal).map(l=>[l.step,l.ingredients]));const matches=new Map(),leftOut=new Map(),onlySeen=new Map(),namedAt=new Map();
 for(const step of items.steps){
  if(manual.has(step.token)){matches.set(step.token,manual.get(step.token));if(!legacy){const s=topSection(manual.get(step.token));if(s!==undefined)context=s}continue}
  const full=cleanInstructionBlock(step).text,except=legacy?{text:full,left:[]}:recipeStepExceptions(full),text=syncIngredientStepText(except.text),found=new Set();
  const spans=[],repeated=[],spice=/\b(?:ground|dried)\s+coriander\b|\bcoriander\s+(?:seeds?|powder)\b/i.test(full);for(const [alias,choices] of aliases){if(spice&&herbAliases.has(alias))continue;/* 'ground coriander' is not the cilantro */const tokens=choices.exact.size?choices.exact:choices.derived;if(tokens.size!==1&&legacy)continue;let from=0,index;while((index=text.indexOf(' '+alias+' ',from))!==-1){if(syncIngredientSpecificity(alias,text,index)&&(legacy||!/ (?:aside|reserve|save) (?:it |them )?for $/.test(text.slice(0,index+1)))/* v819 (O20): 'set it aside for the rice' */&&!(cutAliases.has(alias)&&['juice','marinade','sauce','rub','seasoning','dripping','fat'].includes(text.slice(index+1+alias.length).trim().split(/\s+/)[0]))&&!(tailAliases.has(alias)&&!choices.exact.size&&['juice','zest','peel','setting','water','powder','sauce','oil','starter'].includes(text.slice(index+1+alias.length).trim().split(/\s+/)[0]))/* v852: 'a slice of lime' is not the 'lime juice' in a step */)(tokens.size===1?spans:repeated).push({start:index+1,end:index+1+alias.length,tokens:[...tokens],seen:!legacy&&recipeOnlyMentioned(text,index+1,index+1+alias.length)});from=index+1}}
  // v790 (O6): a name listed in several sections (fish sauce in the marinade and in the sauce) goes to the section this step works on:
  // a section heading the step names, else the section most of its other ingredients come from, else the previous step's, else the first.
  if(repeated.length){
   const words=' '+syncIngredientWords(cleanInstructionBlock(step).text).join(' ')+' ';let here,hereWeak=false;
   const names=(w,n)=>{if(legacy)return n.some(x=>words.includes(' '+x+' '));return n.some(x=>{let i=-1;while((i=words.indexOf(' '+x+' ',i+1))!==-1){const before=words.slice(0,i).trim().split(/\s+/),after=words.slice(i+x.length+2).trim().split(/\s+/)[0];if(before.at(-1)==='for'||before.at(-1)==='the'&&before.at(-2)==='for'||x.startsWith('the ')&&before.at(-1)==='for')continue;if(['fat','broth','stock','skin','bone','juice','dripping','water','liquid','sauce','marinade'].includes(after)&&after!==w.at(-1))continue;return true}return false})};/* v819 (O20): 'render the chicken fat' and 'set it aside for the rice' do not name a section */
   for(const s of sectionOrder){if(!s)continue;const w0=syncIngredientWords(s),lead=w0.findIndex(x=>!['for','the','to','make','a'].includes(x)),w=legacy||lead<=0?w0:w0.slice(lead);/* v819 (O20): 'For the chicken:' is named by 'the chicken' */if(w.length>1&&names(w,[w.join(' ')])||w.length===1&&names(w,['the '+w[0]])||w.length>2&&names(w,['the '+w.slice(-2).join(' ')])){here=s;hereWeak=w.length===1;break}}
   if(!legacy&&here!==undefined&&hereWeak){const c=new Map();for(const t of spans.flatMap(s=>s.tokens))if(!meatTokens.has(t)){const k=sectionOf.get(t)??'';c.set(k,(c.get(k)||0)+1)}let top,n=0;for(const [k,v]of c)if(v>n){top=k;n=v}if(top!==undefined&&top!==here&&n>(c.get(here)||0))here=top}/* v819 (O20): a one-word section name ('While the chicken cooks') gives way to the section the step's own ingredients come from */
   if(here===undefined)here=topSection(spans.flatMap(s=>s.tokens));const carried=here===undefined;if(carried)here=context;
   const lineOf=new Map(all.ingredients.map(i=>[i.token,i.text])),anchors=spans.filter(s=>!repeated.some(r=>r.start<s.end&&r.end>s.start&&r.end-r.start>s.end-s.start)).flatMap(s=>s.tokens);
   for(const span of repeated){if(text.slice(0,span.start).trim().split(/\s+/).at(-1)==='remaining'){const held=span.tokens.filter(t=>/\bdivided\b/i.test(lineOf.get(t)));if(held.length===1){spans.push({...span,tokens:held});continue}}if(span.tokens.some(t=>!serving.has(t)))span.tokens=span.tokens.filter(t=>!serving.has(t));if(span.tokens.length===1){spans.push(span);continue}const purpose=legacy?undefined:recipeStepPurposeSection(text.slice(span.end),sectionOrder);
    let pick=here===undefined?[]:span.tokens.filter(t=>(sectionOf.get(t)??'')===(purpose??here));if(purpose!==undefined&&!pick.length)pick=span.tokens.filter(t=>(sectionOf.get(t)??'')===purpose);
    if(!legacy&&here!==undefined&&purpose===undefined&&(carried||!pick.length)){const same=recipePreparedPick(span.tokens,lineOf,full,text.slice(span.start,span.end));if(same.length)pick=same}/* v1153 (S408): the step names no section of its own, or that section has no such line: 'minced' decides */
    if(here===undefined)for(const s of sectionOrder){const p=span.tokens.filter(t=>(sectionOf.get(t)??'')===s);if(p.length){pick=p;break}}if(!legacy&&pick.length>1)pick=recipeSameNamePick(pick,lineOf,cleanInstructionBlock(step).text,new Set([...manual.values(),...matches.values()].flat()),text.slice(span.start,span.end),anchors);if(pick.length===1||!legacy&&pick.length>1)spans.push({...span,tokens:pick})}
  }
  const selected=[];for(const span of spans.sort((a,b)=>(b.end-b.start)-(a.end-a.start)))if(!selected.some(s=>span.start<s.end&&span.end>s.start)){selected.push(span);span.tokens.forEach(t=>found.add(t))}
  namedAt.set(step.token,{text,spans:selected});
  const used=new Set(selected.filter(s=>!s.seen).flatMap(s=>s.tokens)),roomy=t=>/\b(?:to taste|divided|as needed|plus (?:more|extra))\b/i.test(items.ingredients.find(i=>i.token===t)?.text||''),weak=new Set(selected.filter(s=>s.seen).flatMap(s=>s.tokens.filter(t=>!used.has(t)&&!(s.seen==='extra'&&roomy(t)))));if(weak.size)onlySeen.set(step.token,weak);
  const raw=' '+syncIngredientWords(cleanInstructionBlock(step).text).join(' ')+' ';
  if(legacy){for(const [heading,tokens] of groups){const name=syncIngredientWords(heading).join(' ');if(groupCounts.get(heading)===1&&(raw.includes(' '+name+' ingredient ')||raw.includes(' ingredient for '+name+' ')||raw.includes(' ingredient for the '+name+' ')))tokens.forEach(t=>found.add(t))}}
  else{
   const named=new Set(recipeNamedSections(full,[...groups.keys()],groupCounts)),own=new Set(found);
   for(const [heading,tokens] of groups){const last=syncIngredientWords(heading).at(-1);if(named.has(heading)||groupCounts.get(heading)===1&&['topping','garnish'].includes(last)&&raw.includes(' '+last+' '))tokens.forEach(t=>found.add(t))}/* v818 (O20): 'Serve with taco toppings' links the Toppings section */
   if(except.left.length){const out=new Set();for(const list of except.left){const words=syncIngredientStepText(list),taken=[];for(const alias of [...aliases.keys()].sort((a,b)=>b.length-a.length)){const at=words.indexOf(' '+alias+' ');if(at<0||taken.some(([from,to])=>at<to&&at+alias.length>from))continue;taken.push([at,at+alias.length]);const c=aliases.get(alias);[...c.exact,...c.derived].forEach(t=>out.add(t))}}out.forEach(t=>{if(!own.has(t))found.delete(t)});if(out.size)leftOut.set(step.token,out)}
  }
  matches.set(step.token,[...found]);
  if(!legacy){const s=topSection(found);if(s!==undefined)context=s}
 }
 // v790 (O6): 'remaining ingredients' / 'rest of the ingredients' links every ingredient no step uses yet (not serving or garnish items); 'seasonings' / 'spices' links the unlinked dry seasonings. Steps with saved links are never changed.
 if(!legacy){
  // v1167: a food a step only mentions goes, when an earlier step already links it.
  {const seen=new Set();for(const step of items.steps){const list=matches.get(step.token)||[],weak=onlySeen.get(step.token);if(weak&&!manual.has(step.token)&&list.some(t=>weak.has(t)&&seen.has(t)))matches.set(step.token,list.filter(t=>!(weak.has(t)&&seen.has(t))));(matches.get(step.token)||[]).forEach(t=>seen.add(t))}}
  // v792 (her rule 2026-12-16 14:15): meat links only to the first step that mentions it.
  {const seen=new Set();for(const step of items.steps){const list=matches.get(step.token)||[];if(!manual.has(step.token)){const kept=list.filter(t=>!((meatTokens.has(t)||toolTokens.has(t))&&seen.has(t)));if(kept.length!==list.length)matches.set(step.token,kept)}list.forEach(t=>{if(meatTokens.has(t)||toolTokens.has(t))seen.add(t)})}}
  /* v1149 (S403): 'Mix all ingredients' links every ingredient but the serving items, only when the recipe has no sections the step does not list its own foods, and the other steps name at most half of the ingredients (else it mixes only what is in the bowl, or a dressing). */
  if(items.ingredients.every(i=>serving.has(i.token)||!sectionOf.get(i.token))){const before=new Set();for(const step of items.steps){const kind=manual.has(step.token)?'':recipeAllIngredientsKind(cleanInstructionBlock(step).text),own=matches.get(step.token)||[],others=kind?new Set(items.steps.filter(s=>s!==step).flatMap(s=>matches.get(s.token)||[])).size:0;
   if(kind&&own.length<2&&others*2<=items.ingredients.length&&(kind==='all'||!before.size&&!own.length))matches.set(step.token,items.ingredients.filter(i=>own.includes(i.token)||!serving.has(i.token)&&!leftOut.get(step.token)?.has(i.token)&&!(before.has(i.token)&&(meatTokens.has(i.token)||toolTokens.has(i.token)))).map(i=>i.token));
   (matches.get(step.token)||[]).forEach(t=>before.add(t))}}
  /* v1163 (S414, her Thukpa): a section no step makes ('Spice paste', only used as 'the ground paste') links to the first step that uses it. When another step already
     links a third or more of it, that step made it, and nothing is repeated. */
  {const headings=[...groups.keys()];for(const [heading,tokens] of groups){if(groupCounts.get(heading)!==1)continue;const own=tokens.filter(t=>!serving.has(t));if(own.length<2)continue;
   const used=new Set([...matches.values()].flat()),free=own.filter(t=>!used.has(t));if((own.length-free.length)*3>=own.length)continue;
   const step=items.steps.find(s=>recipeUsesSection(cleanInstructionBlock(s).text,heading,headings));if(!step||manual.has(step.token))continue;
   matches.set(step.token,[...(matches.get(step.token)||[]),...free.filter(t=>!leftOut.get(step.token)?.has(t))])}}
  /* v1188 (S435): an ingredient still linked nowhere goes to the first step that names it by a word no other ingredient has ('the vanilla' is 'pure vanilla extract'). */
  {const used=new Set([...matches.values()].flat()),nameOf=i=>syncIngredientNameWords(String(i.text).replace(/\([^)]*\)?/g,' ')),count=new Map(),ends=new Map();for(const i of items.ingredients){for(const w of new Set(syncIngredientWords(i.text)))count.set(w,(count.get(w)||0)+1);const end=nameOf(i).at(-1);ends.set(end,(ends.get(end)||0)+1)}
   for(const i of items.ingredients){if(used.has(i.token)||toolTokens.has(i.token)||syncIngredientHeading(i.text)||/:\s*$|^\W*serve with\b|\bjuices from\b/i.test(i.text))continue;const line=nameOf(i),own=new Set(line),form=['powder','flour','sauce','oil','paste','vinegar','milk','starch','broth','stock','base',...(line.length===2?['seasoning']:[])].includes(line.at(-1))&&!/^(?:cocoa|matcha|mustard)$/.test(line.at(-2))?line.at(-1):'',words=[...own].filter(w=>w.length>2&&(count.get(w)===1||w===line.at(-1)&&ends.get(w)===1)&&!recipeLooseWords.has(w)&&!(own.has('bouillon')&&/^(?:beef|chicken|pork|turkey|vegetable|fish)$/.test(w))&&!syncIngredientUnits.has(w));if(!words.length)continue;
    const step=items.steps.find(s=>{const at=namedAt.get(s.token);if(!at||manual.has(s.token)||leftOut.get(s.token)?.has(i.token))return false;return words.some(w=>{if(/^(?:parsley|cilantro|basil|mint|dill|chive)$/.test(w)&&/\bdried\b/i.test(i.text)&&!/\(or\b/i.test(i.text)&&!new RegExp('\\bdried '+w,'i').test(cleanInstructionBlock(s).text))return false;let k=-1;while((k=at.text.indexOf(' '+w+' ',k+1))!==-1)if((!form||w===form||at.text.slice(k+2+w.length).startsWith(form+' '))&&!at.spans.some(x=>k+1<x.end&&k+1+w.length>x.start)&&recipeLooseWordAt(at.text,w,k,own)&&!recipeOnlyMentioned(at.text,k+1,k+1+w.length))return true;return false})});
    if(step)matches.set(step.token,[...(matches.get(step.token)||[]),i.token])}}
  /* v1167: 'slide back into the soup, along with the veggies' */
  {const used=new Set([...matches.values()].flat()),free=items.ingredients.filter(i=>!used.has(i.token)&&!serving.has(i.token)&&recipeVegetableLine(i.text)).map(i=>i.token);
   const step=free.length&&items.steps.find(s=>/\b(?:the|all|remaining|your|with|add)\s+(?:of\s+the\s+|the\s+)?(?:(?:remaining|chopped|sliced|prepared|cut|diced|fresh|other)\s+)?(?:veggies|vegetables|veg)\b(?!\s+(?:oil|broth|stock|peeler|mixture))/i.test(cleanInstructionBlock(s).text.split(/[.!?]+/).filter(x=>!/\b(?:serve|alongside|remove|discard|until|while)\b/i.test(x)).join('. ')));
   if(step&&!manual.has(step.token)&&!items.ingredients.some(i=>/\bvegetables\b|\bveggies\b/i.test(i.text)))matches.set(step.token,[...(matches.get(step.token)||[]),...free.filter(t=>!leftOut.get(step.token)?.has(t))])}
  /* S506: 'Pat the fish dry' is the tilapia or cod no step names. A step that already links a food of that kind means that one. A single fish, cheese, pasta, nut or berry the step uses before a later step names it links there too. */
  {const firstAt=new Map();items.steps.forEach((s,i)=>(matches.get(s.token)||[]).forEach(t=>{if(!firstAt.has(t))firstAt.set(t,i)}));
   for(const kind of recipeFoodKinds){const all=items.ingredients.filter(i=>!syncIngredientHeading(i.text)&&!serving.has(i.token)&&recipeKindLine(i.text,kind));if(!all.length||kind.one&&all.length>1)continue;
    const at=items.steps.findIndex(s=>!manual.has(s.token)&&!(matches.get(s.token)||[]).some(t=>all.some(i=>i.token===t))&&recipeSaysKind(cleanInstructionBlock(s).text,kind));if(at<0)continue;
    const step=items.steps[at],add=all.filter(i=>!leftOut.get(step.token)?.has(i.token)&&(!firstAt.has(i.token)||kind.first&&all.length===1&&at<firstAt.get(i.token))).map(i=>i.token);if(!add.length)continue;
    matches.set(step.token,[...(matches.get(step.token)||[]),...add]);add.forEach(t=>firstAt.set(t,at))}}
  const linked=new Set([...matches.values()].flat());
  for(const step of items.steps){if(manual.has(step.token))continue;const kind=recipeCollectiveKind(cleanInstructionBlock(step).text);if(!kind)continue;
   const extra=items.ingredients.filter(i=>!linked.has(i.token)&&!serving.has(i.token)&&!leftOut.get(step.token)?.has(i.token)&&(kind==='all'||recipeDrySeasoning(i.text))).map(i=>i.token);
   if(!extra.length)continue;matches.set(step.token,[...new Set([...(matches.get(step.token)||[]),...extra])]);extra.forEach(t=>linked.add(t));
  }
 }
 return matches;
}
// v790 (O6 stage 1, background only; stage 2 adds the banner): steps that look like a spice mix: 3+ measured dry items, at least 2 of them real spices.
function recipeMixCandidates(meal){
 if(!meal||meal.spiceMix)return [];
 /* v794 (O6 stage 2): one detector. Find spice mixes, the tip and the Use banner all go by spiceMixCandidate (ui.js). */
 if(typeof spiceMixCandidate==='function'){const c=spiceMixCandidate(meal);return c?[{step:null,ingredients:c.tokens}]:[]}
 const items=recipeAssociationItems(meal),matches=recipeIngredientMatches(meal),text=new Map(items.ingredients.map(i=>[i.token,i.text])),out=[];
 for(const step of items.steps){
  const tokens=(matches.get(step.token)||[]).filter(t=>{const l=text.get(t);return l&&parseRecipeQuantity(l)&&(recipeDrySeasoning(l)||recipeSugarLine(l))});
  if(tokens.length>=3&&tokens.filter(t=>recipeDrySeasoning(text.get(t))&&!recipeBasicSeasoning(text.get(t))).length>=2)out.push({step:step.token,ingredients:tokens});
 }
 return out;
}
// Editor-only "Sort by steps". Step numbers are always worked out from links, never stored.
function recipeIngredientStepUse(meal){
 const items=recipeAssociationItems(meal),matches=recipeIngredientMatches(meal),all=new Map();
 items.steps.forEach((step,i)=>{for(const t of matches.get(step.token)||[]){if(!all.has(t))all.set(t,[]);if(!all.get(t).includes(i))all.get(t).push(i)}});
 return {items,matches,all};
}
const stepAmountFiller=new Set(['of','the','fresh','freshly','chopped','minced','diced','sliced','grated','ground','melted','softened','more','extra','additional','reserved','cold','warm','hot']);
// Amount a step uses: {amount,unit}, {remaining:true}, or null when the step doesn't say.
function stepIngredientAmount(stepText,line){
 const words=syncIngredientNameWords(line);if(!words.length)return null;
 const raw=normalizeRecipeText(stepText).toLowerCase(),name=new RegExp('(^|[^a-z])'+words.map(w=>w.replace(/[^a-z]/g,'')+'(?:e?s)?').join('\\s+')+'(?![a-z])','g');
 let m;while((m=name.exec(raw))){
  const before=raw.slice(0,m.index+m[1].length),clause=before.split(/[,;:!?]|\.(?!\d)/).pop().split(/\b(?:and|then|with|plus|into|over|in)\b/).pop().trim();
  const digit=clause.search(/[\d¼½¾⅓⅔⅛⅜⅝⅞]/);
  if(digit<0){if(/\b(?:remaining|rest of(?: the)?)\b(?:\s+[a-z]+){0,2}$/.test(clause)||/^(?:the\s+)?(?:remaining|rest of(?: the)?)$/.test(clause))return {remaining:true};continue}
  const q=parseRecipeQuantity(clause.slice(digit)+' x');if(!q||q.lo!==q.hi)continue;
  const rest=q.rest.replace(/\s*x$/,'').trim().split(/\s+/).filter(Boolean);let unit='';
  if(rest.length&&groceryQuantityUnits[rest[0].replace(/\.$/,'')]){unit=groceryQuantityUnits[rest[0].replace(/\.$/,'')];rest.shift()}
  if(rest.length>2||rest.some(w=>!stepAmountFiller.has(w)))continue;
  return {amount:q.lo,unit};
 }
 return null;
}
// Split one line across steps only when every step's amount is known (one "remaining" allowed) and adds up.
function splitIngredientForSteps(line,stepTexts){
 const total=groceryQuantityParts(line);if(!total||total.lo!==total.hi||!(total.lo>0))return null;
 const parts=stepTexts.map(t=>stepIngredientAmount(t,line));if(parts.some(p=>!p)||parts.filter(p=>p.remaining).length>1)return null;
 if(parts.some(p=>!p.remaining&&p.unit!==total.unit))return null;
 const known=parts.reduce((sum,p)=>sum+(p.remaining?0:p.amount),0),left=total.lo-known;
 if(parts.some(p=>p.remaining)?left<=total.lo*.001:Math.abs(left)>total.lo*.02)return null;
 const base=String(line).replace(/\s*\(\s*divided\s*\)/i,'').replace(/,\s*divided\b/i,'').trim();
 const texts=parts.map((p,i)=>scaleRecipeIngredient(base,(p.remaining?left:p.amount)/total.lo)+(i?', remaining':''));
 return new Set(texts.map(ingredientKey)).size===texts.length?texts:null;
}
function recipeStepSortPlan(meal){
 const {items,all}=recipeIngredientStepUse(meal),lines=(Array.isArray(meal.ingredients)?meal.ingredients:[]).map(String),tokens=cookingItemTokens(meal).ingredients;
 const stepText=i=>cleanInstructionBlock(items.steps[i]).text,existing=new Set(lines.map(ingredientKey));
 const sections=[];let current={heading:null,rows:[]};sections.push(current);
 lines.forEach((text,i)=>{
  if(syncIngredientHeading(text)){current={heading:text,rows:[]};sections.push(current);return}
  const steps=all.get(tokens[i]?.token)||[];
  if(steps.length>1){const split=splitIngredientForSteps(text,steps.map(stepText));if(split&&split.every(t=>!existing.has(ingredientKey(t))||ingredientKey(t)===ingredientKey(text))){split.forEach((t,k)=>current.rows.push({text:t,step:steps[k]+1,from:text,stepToken:items.steps[steps[k]].token,split:true}));return}
   current.rows.push({text,step:steps[0]+1,check:steps.map(s=>s+1)});return}
  current.rows.push({text,step:steps.length?steps[0]+1:Infinity});
 });
 for(const section of sections)section.rows=section.rows.map((r,i)=>({...r,i})).sort((a,b)=>a.step-b.step||a.i-b.i);
 const out=sections.flatMap(section=>[...(section.heading===null?[]:[section.heading]),...section.rows.map(r=>r.text)]);
 return {sections,lines:out,changed:JSON.stringify(out)!==JSON.stringify(lines)};
}
/* v990 (S288): in split view with Sync Ingredients on, the Ingredients heading stays in view and names the step the list follows
   ('For step 4', or 'None for step 5' when it has no ingredients), and that step is tinted like its ingredients, so the list never looks stuck. */
function markRecipeSyncStep(ingredientsPane,instructionsPane,token,hasIngredients){
 const steps=[...instructionsPane.querySelectorAll('.recipe-viewer-steps [data-cooking-token]')],step=token==null?null:steps.find(b=>b.dataset.cookingToken===token)||null;
 steps.forEach(b=>b.classList.toggle('recipe-sync-step',b===step));
 let head=ingredientsPane.querySelector('.recipe-section-head'),label=ingredientsPane.querySelector('.recipe-sync-label');
 if(!step){label?.remove();return}
 if(!head){const h=ingredientsPane.querySelector('h2');if(!h)return;head=document.createElement('div');head.className='recipe-section-head';h.replaceWith(head);head.append(h)}
 head.classList.add('recipe-sync-head');
 if(!label){label=document.createElement('span');label.className='recipe-sync-label';label.setAttribute('aria-live','polite');head.querySelector('h2').after(label)}
 const li=step.closest('li'),number=[...li.parentElement.children].indexOf(li)+1;
 label.textContent=(hasIngredients?'For step ':'None for step ')+number;label.classList.toggle('is-none',!hasIngredients);
}
/* v1150 (S404): while links are edited the same label says which step the boxes belong to and who picked them ('Step 6: automatic', 'Step 6: your picks').
   Opening a step or tapping Use Automatic Matching also brings its first ticked ingredient into view: it was often below the edge, so the tap looked like it did nothing. */
function markRecipeLinkStep(ingredientsPane,instructionsPane,token,automatic,reveal,all=false){
 const ticked=[...ingredientsPane.querySelectorAll('.recipe-link-ingredient input:checked')].map(i=>i.closest('.recipe-link-ingredient'));
 markRecipeSyncStep(ingredientsPane,instructionsPane,token,ticked.length>0);
 const label=ingredientsPane.querySelector('.recipe-sync-label');if(!label)return;
 instructionsPane.querySelector('.recipe-sync-step')?.classList.remove('recipe-sync-step');
 label.textContent=all?'All steps: automatic':'Step '+label.textContent.match(/\d+$/)[0]+': '+(!automatic?'your picks':ticked.length?'automatic':'none found');label.classList.toggle('is-none',automatic&&!all&&!ticked.length);
 if(!reveal||!ticked.length||ingredientsPane.scrollHeight<=ingredientsPane.clientHeight)return;
 const box=ingredientsPane.getBoundingClientRect(),top=box.top+ingredientsPane.querySelector('.recipe-section-head').offsetHeight,seen=ticked.some(el=>{const r=el.getBoundingClientRect();return r.top>=top-1&&r.bottom<=box.bottom+1});
 if(!seen)ingredientsPane.scrollTop+=ticked[0].getBoundingClientRect().top-top-4;
}
function configureRecipeIngredientSync(v,meal,ingredientsPane,instructionsPane){
 v.syncCleanup?.();
 const enabled=recipeViewingMode()==='split'&&recipeViewPrefs.syncIngredients===true;
 v.sync.disabled=recipeViewingMode()!=='split';v.sync.checked=recipeViewPrefs.syncIngredients===true;
 if(v.linkEdit){v.syncToInstruction=null;v.cancelIngredientSync=null;if(recipeViewingMode()==='split')markRecipeLinkStep(ingredientsPane,instructionsPane,v.linkEdit.step,v.linkEdit.automatic,v.linkEdit.reveal,v.linkEdit.all);v.linkEdit.reveal=false;return}
 const state=v.ingredientSyncState||(v.ingredientSyncState={suspended:false,lastStep:null,tokens:[]});
 const ingredientButtons=[...ingredientsPane.querySelectorAll('[data-cooking-token]')];
 const highlight=()=>{markRecipeSyncStep(ingredientsPane,instructionsPane,enabled&&!meal.spiceMix?state.lastStep:null,state.tokens.length>0);ingredientButtons.forEach(b=>b.classList.toggle('recipe-sync-relevant',enabled&&state.tokens.includes(b.dataset.cookingToken)));const grouped=enabled&&ingredientButtons.some(b=>state.tokens.includes(b.dataset.cookingToken));for(const list of new Set(ingredientButtons.map(b=>b.closest('ul,ol')).filter(Boolean))){list.classList.toggle('recipe-sync-grouped',grouped);[...list.children].forEach((k,i)=>{const t=k.dataset.cookingToken||k.querySelector('[data-cooking-token]')?.dataset.cookingToken;k.style.order=grouped?String(state.tokens.includes(t)?i-100000:i):''})}};
 highlight();v.syncToInstruction=null;if(!enabled){v.syncPinnedStep=null;state.tokens=[];state.lastStep=null;highlight();v.syncWasEnabled=false;return}
 const signature=JSON.stringify([meal.ingredients,meal.instructions,meal.ingredientStepLinks]);
 const matchesChanged=v.syncMatchSignature!==signature;if(matchesChanged){v.syncMatches=recipeIngredientMatches(meal);v.syncMatchSignature=signature;state.lastStep=null;state.tokens=[];highlight()}
 const steps=[...instructionsPane.querySelectorAll('[data-cooking-token]')];
 const events=new AbortController();let timer=null;
 const cancel=()=>{clearTimeout(timer);timer=null};v.cancelIngredientSync=cancel;
 const run=(force=false)=>{
  if(recipeViewer!==v||(!force&&state.suspended)||v.syncDividerDragging||v.syncGeometryHold)return;
  const box=instructionsPane.getBoundingClientRect(),anchor=box.top+box.height*.35;let active=steps.find(b=>b.dataset.cookingToken===v.syncPinnedStep)||null,distance=active?0:Infinity;const firstStep=steps[0]?.getBoundingClientRect();if(!active&&instructionsPane.scrollTop<2&&firstStep&&firstStep.top<box.bottom&&firstStep.bottom>box.top){active=steps[0];distance=0}
  for(const button of steps){if(v.syncPinnedStep&&active)break;const b=button.getBoundingClientRect();if(b.bottom<=box.top||b.top>=box.bottom)continue;const d=anchor<b.top?b.top-anchor:anchor>b.bottom?anchor-b.bottom:0;if(d<distance){distance=d;active=button}}
  const key=active?.dataset.cookingToken||null;if(key===state.lastStep)return;state.lastStep=key;state.tokens=v.syncMatches.get(key)||[];highlight();
  // v607: a spice hidden inside a closed mix row scrolls to that row instead.
 const relevant=[...new Set(ingredientButtons.filter(b=>state.tokens.includes(b.dataset.cookingToken)).map(b=>b.getClientRects().length?b:b.closest('.spice-mix-fold')?.querySelector('.spice-mix-head')).filter(Boolean))];if(!relevant.length||state.suspended)return;
  const paneBox=ingredientsPane.getBoundingClientRect(),head=ingredientsPane.querySelector('.recipe-section-head.recipe-sync-head'),pane={top:paneBox.top+(head?head.offsetHeight-8:0),bottom:paneBox.bottom}/* v990: the pinned heading covers the top of the list */,first=relevant[0].getBoundingClientRect(),last=relevant.at(-1).getBoundingClientRect();
  if(first.top>=pane.top+8&&last.bottom<=pane.bottom-8)return;
  const start=active===steps[0]&&ingredientsPane.querySelector('.spice-mix-made-line.in-recipe')?.parentElement===ingredientsPane;/* S508: at the first step the line about the spice mix stays in sight; the step's ingredients follow right under it */
  ingredientsPane.scrollTo({top:start?0:Math.max(0,ingredientsPane.scrollTop+first.top-pane.top-12),behavior:window.matchMedia?.('(prefers-reduced-motion: reduce)').matches?'instant':'smooth'});
 };
 v.syncToInstruction=token=>{v.syncPinnedStep=token;state.lastStep=null;run(true)};
 const schedule=()=>{cancel();if(!state.suspended&&!v.syncDividerDragging&&!v.syncGeometryHold)timer=setTimeout(run,180)};
 const suspend=()=>{state.suspended=true;cancel();ingredientsPane.scrollTo({top:ingredientsPane.scrollTop,behavior:'instant'})};
 const resume=()=>{v.syncPinnedStep=null;state.suspended=false;state.lastStep=null;v.syncGeometryHold=false;schedule()};
 const on=(element,event,handler,options={})=>element.addEventListener(event,handler,{...options,signal:events.signal});
 on(instructionsPane,'scroll',schedule,{passive:true});
 for(const event of ['wheel','touchmove']){on(ingredientsPane,event,suspend,{passive:true});on(instructionsPane,event,resume,{passive:true})}
 const scrollKeys=new Set(['ArrowUp','ArrowDown','PageUp','PageDown','Home','End',' ']);
 on(ingredientsPane,'keydown',e=>{if(scrollKeys.has(e.key)&&e.target===ingredientsPane)suspend()});
 on(instructionsPane,'keydown',e=>{if(scrollKeys.has(e.key)&&e.target===instructionsPane)resume()});
 let pointer=null;on(ingredientsPane,'pointerdown',e=>{pointer={x:e.clientX,y:e.clientY};if(e.target===ingredientsPane)suspend()});
 on(ingredientsPane,'pointermove',e=>{if(pointer&&Math.hypot(e.clientX-pointer.x,e.clientY-pointer.y)>8)suspend()},{passive:true});
 for(const event of ['pointerup','pointercancel'])on(ingredientsPane,event,()=>{pointer=null});
 // A scrollbar drag is also a deliberate instruction scroll; ordinary button taps aren't.
 on(instructionsPane,'pointerdown',e=>{if(e.target===instructionsPane)resume()});
 ingredientsPane.tabIndex=0;instructionsPane.tabIndex=0;
 v.syncCleanup=()=>{cancel();events.abort();v.syncToInstruction=null};
 if(v.restoreTabScroll){cancel();v.syncWasEnabled=true;v.syncRequested=false;if(state.lastStep===null&&!v.activeTab?.sourceNavigation){/* v992: no step named yet (the Split View button, a linked recipe, a reload): name it now instead of at the first scroll */state.suspended=false;v.syncGeometryHold=false;run();schedule()}return}
 if(!v.syncWasEnabled||v.syncRequested){state.suspended=false;state.lastStep=null;v.syncGeometryHold=false;run();schedule()/* v990: named at once; a layout change just after opening used to cancel the first sync */}else if(matchesChanged)schedule();
 v.syncWasEnabled=true;v.syncRequested=false;
}
// Part 3: step chips. Ingredients are listed in step order with a chip showing which steps use them (automatic
// matches first). Tapping a chip opens a step picker under the row; an ingredient used in several steps can be
// split into per-step amounts, which become separate lines (the grocery list adds them back into one item).
// The hidden #recipeIngredientLinks element keeps its save/recovery hooks; links stay in meal.ingredientStepLinks.
function ingredientUnitWord(line){const q=parseRecipeQuantity(line);if(!q)return '';const w=q.rest.match(/^([a-z]+)\.?\s/i);return w&&groceryQuantityUnits[w[1].toLowerCase()]?w[1]:''}
function ingredientNameOnly(line){const q=parseRecipeQuantity(line);if(!q)return String(line).trim();const unit=ingredientUnitWord(line);return (unit?q.rest.slice(q.rest.indexOf(unit)+unit.length).replace(/^\.?\s+/,''):q.rest).replace(/,\s*remaining\s*$/i,'').replace(/\s*\(\s*divided\s*\)/i,'').replace(/,\s*divided\b/i,'').trim()}
function ingredientAmountText(line){const q=parseRecipeQuantity(line);if(!q)return '';const unit=ingredientUnitWord(line);return formatRecipeQuantity(q.lo)+(q.hi!==q.lo?'–'+formatRecipeQuantity(q.hi):'')+(unit?' '+unit:'')}
function typedAmountLine(amount,base,later){
 let typed=String(amount||'').trim();if(!typed)return null;{const q=parseRecipeQuantity(typed+' qty');if(q){const rest=q.rest.replace(/\s*qty$/,'').trim();typed=formatRecipeQuantity(q.lo)+(q.hi!==q.lo?'–'+formatRecipeQuantity(q.hi):'')+(rest?' '+rest:'')}}const name=ingredientNameOnly(base),unit=ingredientUnitWord(base),parts=typed.split(/\s+/),hasUnit=parts.length>1&&groceryQuantityUnits[parts[1].replace(/\.$/,'').toLowerCase()];
 return typed+(hasUnit||!unit?'':' '+unit)+' '+name+(later?', remaining':'');
}
function installRecipeIngredientLinkEditor(meal){
 /* O24 (her go 2026-12-17 10:28): the editor's step chips are gone; "Link steps" on the Steps header opens the recipe view's
    link screen (split view, checkable ingredients on top, steps below, automatic picks preselected). Nothing is saved until the
    recipe's check. The hidden #recipeIngredientLinks element keeps its save/recovery hooks; links stay in meal.ingredientStepLinks. */
 const root=$('recipeIngredientLinks');if(!root)return;root.hidden=true;root.classList.add('hidden');
 const field=$('ingredients'),stepsField=$('recipeInstructions');if(!field||!stepsField)return;
 let draft=validRecipeIngredientLinks(meal),draftBase=meal;root.ingredientRemap=null;
 const draftMeal=()=>({...meal,ingredients:field.value.split(/\r?\n/).map(s=>s.trim()).filter(Boolean),instructions:stepsField.value===instructionEditorText(meal.instructions)?meal.instructions:stepsField.value});
 const follow=()=>{const current=draftMeal();draft=remapRecipeIngredientLinks(draftBase,current,draft);draftBase=current;return current};/* v790: links follow edited lines */
 root.captureRecoveryDraft=()=>({links:JSON.parse(JSON.stringify(draft)),selectedStep:''});root.getLinks=next=>remapRecipeIngredientLinks(draftBase,next||draftMeal(),draft);root.hasChanges=()=>JSON.stringify(root.getLinks())!==JSON.stringify(validRecipeIngredientLinks(meal));
 root.hasPendingPicker=()=>false;root.commitPendingPicker=()=>null;root.showIngredientText=()=>{};
 for(const el of [field,stepsField])el.addEventListener('change',follow);
 const summary=$('editorInstructionsSection')?.querySelector(':scope>summary');if(!summary||meal.spiceMix||meal.leftoversCard)return;
 const open=document.createElement('button');open.type='button';open.className='editor-linked-steps';open.textContent='Link steps';
 const refresh=()=>{const items=recipeAssociationItems(draftMeal()),ready=items.steps.length>0&&items.ingredients.length>0;open.setAttribute('aria-disabled',String(!ready));open.title=ready?'Choose the ingredients for each step':'Add ingredients and steps first'};
 for(const el of [field,stepsField])el.addEventListener('input',refresh);refresh();
 open.addEventListener('click',e=>{e.preventDefault();e.stopPropagation();refresh();if(open.getAttribute('aria-disabled')==='true'){showAppMessage('Add ingredients and steps first.');return}
  const current=follow();openEditorStepLinker(current,draft,next=>{draft=next;draftBase=current;root.dispatchEvent(new Event('change',{bubbles:true}))})});
 const tools=summary.querySelector('.ingredient-toolrow');if(tools){tools.before(open);tools.style.marginLeft='0'}else summary.append(open);
}
/* O24: the recipe view's link screen, over the editor, working on the editor's unsaved text */
function openEditorStepLinker(meal,links,onSave){
 if(document.querySelector('.editor-step-linker'))return;
 const items=recipeAssociationItems(meal),tokens=cookingItemTokens(meal),allowed=new Set(items.ingredients.map(i=>i.token)),linkable=new Set(items.steps.map(s=>s.token));
 const matches=list=>recipeIngredientMatches({...meal,ingredientStepLinks:list});
 const first=tokens.steps.find(s=>linkable.has(s.token))?.token;if(!first){showAppMessage('Add ingredients and steps first.');return}
 const pending={},state={step:first,automatic:!links.some(l=>l.step===first),selected:new Set(matches(links).get(first)||[]),message:''};
 const d=recipeBulkDialog('Link steps',null,true);d.overlay.classList.add('editor-step-linker');d.panel.id='editorStepLinker';
 const title=d.panel.querySelector('strong');title.textContent=meal.name||'Link steps';title.className='editor-step-linker-title';
 const panes=document.createElement('div');panes.className='recipe-panes';
 const top=document.createElement('section');top.className='recipe-pane recipe-ingredients-pane';top.setAttribute('aria-label','Ingredients');
 const divider=document.createElement('div');divider.className='recipe-divider';divider.setAttribute('role','separator');divider.setAttribute('aria-label','Resize ingredient and step sections');divider.setAttribute('aria-orientation','horizontal');
 const bottom=document.createElement('section');bottom.className='recipe-pane recipe-instructions-pane';bottom.setAttribute('aria-label','Steps');panes.append(top,divider,bottom);
 const bar=document.createElement('div');bar.className='recipe-link-edit-bar';bar.setAttribute('role','toolbar');bar.setAttribute('aria-label','Edit ingredient links');d.panel.append(panes,bar);
 {let ratio=.4;try{ratio=Number(recipeViewPrefs.ratio)||.4}catch(e){}panes.style.setProperty('--recipe-split-ratio',String(Math.min(.8,Math.max(.2,ratio))));
  let drag=null;divider.addEventListener('pointerdown',e=>{drag={y:e.clientY,h:top.getBoundingClientRect().height,total:panes.getBoundingClientRect().height-44};try{divider.setPointerCapture(e.pointerId)}catch(err){}});
  divider.addEventListener('pointermove',e=>{if(!drag)return;panes.style.setProperty('--recipe-split-ratio',String(Math.min(.8,Math.max(.15,(drag.h+e.clientY-drag.y)/drag.total))))});
  for(const type of ['pointerup','pointercancel'])divider.addEventListener(type,()=>{drag=null})}
 const pick=token=>{
  if(token===state.step)return;if(!linkable.has(token)){state.message='This step repeats identically. Make it distinct before adding links.';render();return}
  pending[state.step]=state.automatic?null:[...state.selected];
  const saved=pending[token],manual=links.some(l=>l.step===token);
  state.all=false;state.step=token;state.automatic=saved===null||saved===undefined&&!manual;state.message='';
  state.selected=new Set(saved===undefined?matches(links).get(token)||[]:saved===null?matches(links.filter(l=>l.step!==token&&pending[l.step]!==null)).get(token)||[]:saved);state.reveal=true;render();
 };
 const save=()=>{
  pending[state.step]=state.automatic?null:[...state.selected];
  const out=links.filter(l=>!Object.hasOwn(pending,l.step));for(const [step,list]of Object.entries(pending))if(list!==null)out.push({step,ingredients:list});
  const valid=validRecipeIngredientLinks(meal,out);if(valid.length!==out.length){state.message='These links are no longer valid. Cancel and open Link steps again.';render();return}
  d.close();onSave(valid);
 };
 const auto=()=>{for(const step of linkable)pending[step]=null;state.automatic=true;state.all=true;state.message='';state.selected=new Set(matches([]).get(state.step)||[]);state.reveal=true;render()};
 for(const [kind,label,action]of [['save','Save ingredient links',save],['close','Cancel ingredient links',()=>d.close()]]){
  const b=document.createElement('button');b.type='button';b.className='recipe-header-icon';setRecipeToolbarIcon(b,kind,label);b.onclick=action;bar.append(b);
  if(kind==='save'){const a=document.createElement('button');a.type='button';a.className='recipe-link-automatic';a.textContent='Use Automatic Matching';a.onclick=auto;bar.append(a)}
 }
 function render(){
  const keep=[top.scrollTop,bottom.scrollTop];top.replaceChildren();bottom.replaceChildren();
  bar.querySelector('.recipe-link-automatic').setAttribute('aria-pressed',String(state.automatic));
  const h=document.createElement('h2');h.textContent='Ingredients';top.append(h);const ul=document.createElement('ul');ul.className='recipe-viewer-ingredients';top.append(ul);
  for(const item of recipeViewerIngredientOrder(meal,tokens)){const li=document.createElement('li'),label=document.createElement('label');label.className='cooking-item recipe-link-ingredient';label.dataset.cookingToken=item.token;
   const text=document.createElement('span');text.textContent=ingredientDisplayText(item.text);
   if(!syncIngredientHeading(item.text)){const input=document.createElement('input');input.type='checkbox';input.checked=state.selected.has(item.token);input.disabled=!allowed.has(item.token);input.setAttribute('aria-label',text.textContent);if(input.disabled)input.title='Make repeated ingredient lines distinct before linking them.';
    input.onchange=()=>{if(input.checked)state.selected.add(item.token);else state.selected.delete(item.token);state.automatic=false;state.all=false;state.message='';bar.querySelector('.recipe-link-automatic').setAttribute('aria-pressed','false');bottom.querySelector('.recipe-link-message')?.remove();markRecipeLinkStep(top,bottom,state.step,false,false)};label.append(input)}
   label.append(text);li.append(label);ul.append(li)}
  const s=document.createElement('h2');s.textContent='Steps';bottom.append(s);
  if(state.message){const m=document.createElement('p');m.className='recipe-link-message';m.setAttribute('role','status');m.textContent=state.message;bottom.append(m)}
  let ol=null;for(const original of tokens.steps){const item=cleanInstructionBlock(original);if(item.type==='section'){const h3=document.createElement('h3');h3.textContent=item.text;bottom.append(h3);ol=null;continue}
   if(!ol){ol=document.createElement('ol');ol.className='recipe-viewer-steps';bottom.append(ol)}
   const li=document.createElement('li'),b=document.createElement('button');b.type='button';b.className='cooking-item'+(original.token===state.step?' recipe-link-selected':'');b.dataset.cookingToken=original.token;b.textContent=item.text;b.setAttribute('aria-pressed',String(original.token===state.step));b.onclick=()=>pick(original.token);li.append(b);ol.append(li)}
  top.scrollTop=keep[0];bottom.scrollTop=keep[1];markRecipeLinkStep(top,bottom,state.step,state.automatic,state.reveal,state.all);state.reveal=false;
 }
 state.reveal=true;render();bottom.querySelector('.recipe-link-selected')?.focus({preventScroll:true});return d;
}

function configureRecipeSplit(v,divider,panes){
 v.dividerGestureCleanup?.();v.resizeObserver?.disconnect();
 const events=new AbortController(),signal=events.signal,tab=v.activeTab;
 const landscape=()=>recipeViewingMode()==='split'&&matchMedia('(orientation: landscape) and (max-height: 600px) and (max-width: 1100px) and (pointer: coarse)').matches;
 const restoreSaved=v.restoreTabScroll,children=[...panes.querySelectorAll('.recipe-pane')];let drag=null,frame=0,settleFrame=0,pendingNavigation=null,changing=false,positions=tab.splitPlace||null,geometry='';
 const finishNavigation=()=>{const action=pendingNavigation;pendingNavigation=null;action?.()};
 v.afterSplitLayout=action=>{pendingNavigation=action;cancelAnimationFrame(settleFrame);settleFrame=requestAnimationFrame(()=>{if(!changing)finishNavigation()})};
 const axis=()=>v.cover.classList.contains('recipe-landscape');
 const extent=()=>Math.max(1,(axis()?panes.clientWidth-divider.offsetWidth:panes.clientHeight-divider.offsetHeight));
 const snapshot=()=>children.map(pane=>{
  const box=pane.getBoundingClientRect(),nodes=[...pane.querySelectorAll('[data-cooking-token],h2,h3,.recipe-linked-link,.recipe-viewer-notes,.recipe-original')];
  const index=nodes.findIndex(node=>node.getBoundingClientRect().bottom>box.top+1),node=nodes[index],rect=node?.getBoundingClientRect();
  return {scroll:pane.scrollTop,index,token:node?.dataset.cookingToken||'',fraction:rect&&rect.top<box.top?Math.min(1,(box.top-rect.top)/Math.max(1,rect.height)):0,offset:rect?Math.max(0,rect.top-box.top):0};
 });
 const restore=saved=>{if(!saved)return;children.forEach((pane,i)=>{
  const place=saved[i];if(!place)return;const nodes=[...pane.querySelectorAll('[data-cooking-token],h2,h3,.recipe-linked-link,.recipe-viewer-notes,.recipe-original')],node=(place.token&&nodes.find(node=>node.dataset.cookingToken===place.token))||nodes[place.index];
  const box=pane.getBoundingClientRect(),rect=node?.getBoundingClientRect();pane.scrollTo({top:rect?pane.scrollTop+rect.top-box.top+place.fraction*rect.height-place.offset:place.scroll,behavior:'instant'});
 })};
 const remember=()=>{if(!changing&&recipeViewingMode()==='split'){positions=snapshot();tab.splitPlace=positions;tab.paneScroll=children.map(p=>p.scrollTop)}};
 v.rememberSplitViewport=remember;
 const freeze=(keepAdvance=false)=>{v.syncGeometryHold=true;v.syncRequested=false;v.cancelIngredientSync?.();if(!keepAdvance)cancelRecipeAdvance(v)};
 const setRatio=(ratio,save=false)=>{
  const available=extent(),min=Math.min(axis()?180:96,available*(axis()?0.4:0.35));
  const clamped=Math.max(min/available,Math.min(1-min/available,ratio));
  const before=save?snapshot():null;if(save)freeze();
  v.cover.style.setProperty('--recipe-split-ratio',clamped);divider.setAttribute('aria-valuenow',String(Math.round(clamped*100)));
  if(save){const key=axis()?'landscapeRatio':'ratio';tab[key]=clamped;recipeViewPrefs[key]=clamped;saveRecipeViewPrefs();restore(before);remember()}
 };
 const end=()=>{const old=drag;drag=null;v.syncDividerDragging=false;if(old?.source==='pointer'&&divider.hasPointerCapture(old.id))divider.releasePointerCapture(old.id)};
 const layout=()=>{v.cover.classList.toggle('recipe-landscape',landscape());divider.setAttribute('aria-orientation',axis()?'vertical':'horizontal');setRatio(recipeSplitRatio())};
 const signature=()=>[landscape(),panes.clientWidth,panes.clientHeight,innerWidth,innerHeight].join(':');
 const reflow=()=>{
  if(recipeViewer!==v)return;const next=signature();if(next===geometry)return;
  // Tapping a step can show/hide the 'go to first unfinished step' bar, which resizes the panes; that must not cancel the scroll to the next step (2026-11-24). A real window resize still does.
  const windowSize=innerWidth+':'+innerHeight,sameWindow=v.reflowWindowSize===undefined||windowSize===v.reflowWindowSize;v.reflowWindowSize=windowSize;
  if(sameWindow&&Date.now()-(v.advanceStartedAt||0)<2000){geometry=next;return}
  end();v.cancelTabDrag?.();freeze(sameWindow&&v.advanceTimer!=null);const saved=positions||snapshot();changing=true;cancelAnimationFrame(frame);layout();geometry=signature();
  if(recipeViewingMode()!=='split'){changing=false;return}
  // Keep semantic anchors through wrapping and Android viewport-bar settling.
  frame=requestAnimationFrame(()=>{restore(saved);frame=requestAnimationFrame(()=>{restore(saved);changing=false;if(tab.pendingSourceNavigation)applyPendingGroceryRecipeNavigation(v,tab,children[0],children[1]);remember();finishNavigation()})});
 };
 layout();geometry=signature();
 frame=requestAnimationFrame(()=>{if(recipeViewer!==v||v.activeTab!==tab||!panes.isConnected)return;if(tab.pendingSourceNavigation)applyPendingGroceryRecipeNavigation(v,tab,children[0],children[1]);else if(restoreSaved&&positions&&recipeViewingMode()==='split')restore(positions);remember()});
 for(const pane of children)pane.addEventListener('scroll',remember,{signal,passive:true});
 window.addEventListener('resize',reflow,{signal});window.visualViewport?.addEventListener('resize',reflow,{signal});
 if(typeof ResizeObserver==='function'){v.resizeObserver=new ResizeObserver(reflow);v.resizeObserver.observe(panes)}
 const begin=(x,y,source,id)=>{freeze();v.syncDividerDragging=true;const box=divider.getBoundingClientRect();drag={source,id,offset:axis()?x-box.left:y-box.top,landscape:axis()}};
 const move=(x,y)=>{if(!drag)return;if(drag.landscape!==axis()){end();return}const box=panes.getBoundingClientRect();setRatio(((axis()?x-box.left:y-box.top)-drag.offset)/extent(),true)};
 v.dividerGestureCleanup=()=>{end();events.abort();cancelAnimationFrame(frame);v.rememberSplitViewport=null;cancelAnimationFrame(settleFrame);pendingNavigation=null;v.afterSplitLayout=null};
 divider.addEventListener('touchstart',e=>{if(e.cancelable)e.preventDefault();e.stopPropagation();if(e.touches.length!==1||drag){end();return}const t=e.changedTouches[0];begin(t.clientX,t.clientY,'touch',t.identifier)},{signal,passive:false});
 divider.addEventListener('touchmove',e=>{if(drag?.source!=='touch')return;const t=[...e.changedTouches].find(t=>t.identifier===drag.id);if(!t)return;if(e.cancelable)e.preventDefault();e.stopPropagation();move(t.clientX,t.clientY)},{signal,passive:false});
 divider.addEventListener('touchend',e=>{if(drag?.source!=='touch'||![...e.changedTouches].some(t=>t.identifier===drag.id))return;if(e.cancelable)e.preventDefault();e.stopPropagation();end();remember()},{signal,passive:false});
 divider.addEventListener('touchcancel',()=>{if(drag?.source==='touch')end()},{signal});
 divider.onpointerdown=e=>{if(e.pointerType==='touch'||e.button!==0)return;e.preventDefault();e.stopPropagation();begin(e.clientX,e.clientY,'pointer',e.pointerId);divider.setPointerCapture(e.pointerId)};
 divider.onpointermove=e=>{if(drag?.source!=='pointer'||drag.id!==e.pointerId)return;e.preventDefault();e.stopPropagation();move(e.clientX,e.clientY)};
 divider.onpointerup=divider.onpointercancel=e=>{if(drag?.source==='pointer'&&drag.id===e.pointerId){e.preventDefault();e.stopPropagation();end();remember()}};
 divider.onlostpointercapture=e=>{if(e.target===divider&&drag?.source==='pointer'&&drag.id===e.pointerId)end()};divider.onclick=e=>{e.preventDefault();e.stopPropagation()};
 window.addEventListener('blur',end,{signal});document.addEventListener('visibilitychange',()=>{if(document.hidden)end()},{signal});
 divider.onkeydown=e=>{const delta=(axis()?{ArrowLeft:-.05,ArrowRight:.05,Home:-1,End:1}:{ArrowUp:-.05,ArrowDown:.05,Home:-1,End:1})[e.key];if(delta!==undefined){e.preventDefault();setRatio(recipeSplitRatio()+delta,true)}};
}

let recipeViewer=null,recipeViewerHistoryClosing=false;
// Keep content identity separate from schedule identity. A viewer deck owns its
// temporary (unscheduled) states; persisted progress still uses the existing keys.
function recipeViewingMode(){return recipeViewer?.activeTab?.mode||recipeViewPrefs.mode}
function recipeSplitRatio(){return recipeViewer?.cover.classList.contains('recipe-landscape')?(recipeViewer.activeTab?.landscapeRatio??recipeViewPrefs.landscapeRatio??.5):(recipeViewer?.activeTab?.ratio??recipeViewPrefs.ratio)}
function recipePlanEntries(planId){
 const plan=mealPlans.find(p=>String(p.id)===String(planId));if(!plan)return [];
 return getDisplayedWeekdayMealsForPlan(String(plan.id)===String(activePlanId)?{...plan,weekdayCategories,weekdayMealOverrides,weekdayRecipeFilters}:plan);
}
// A verified day/plan origin is separate from a definite cooking occurrence.
function recipeScheduleOrigin(meal,context){
 if(!context||!recipePlanEntries(context.planId).some(e=>e.day===context.day&&String(e.meal.id)===String(meal.id)))return null;
 return {planId:String(context.planId),day:context.day};
}
function definiteRecipeContext(context){
 if(!context)return null;
 if(context.scaleDate){const source=previewMealPlanAdvance(null,null,context.planId),entry=source.entries.find(e=>e.day===context.day&&e.cat===context.cat&&String(e.meal.id)===context.mealId&&cookingLocalDate(scheduledOccurrenceDate({...e,planId:context.planId},source.plan.rotationCalendar))===context.scaleDate);return entry?{...context}:null}
 const matches=recipePlanEntries(context.planId).filter(e=>e.day===context.day&&String(e.meal.id)===String(context.mealId)&&String(e.linkedTo||'')===String(context.parentId||'')&&e.cat===context.cat);
 return matches.length===1?cookingContext(context.planId,context.day,matches[0].cat,matches[0].meal,matches[0].linkedTo):null;
}
function linkedRecipeContext(source,child){
 const context=definiteRecipeContext(source.context);if(!context)return null;
 const candidates=(context.scaleDate?previewMealPlanAdvance(null,null,context.planId).entries:recipePlanEntries(context.planId)).filter(e=>e.day===context.day&&String(e.meal.id)===String(child.id));
 // Prefer the exact linked parent. An independently scheduled recipe on this
 // same day is also definite; a different parent's linked occurrence is not.
 const owned=candidates.filter(e=>String(e.linkedTo||'')===String(source.mealId));
 const independent=candidates.filter(e=>!e.linkedTo||e.scheduledSlot),found=owned.length?owned:independent;
 return found.length===1?{...cookingContext(context.planId,context.day,found[0].cat,child,found[0].linkedTo),...(context.scaleDate?{scaleDate:context.scaleDate}:{})}:null;
}
function viewerRecipeContext(meal,context){
 const direct=definiteRecipeContext(context);if(direct||!context?.parentId)return direct;
 // Existing rotation-side actions can supply a parent even when the child was
 // already scheduled independently. Resolve that caller exactly like a tab link.
 const parents=recipePlanEntries(context.planId).filter(e=>e.day===context.day&&String(e.meal.id)===String(context.parentId)&&(e.meal.linkedMealIds||[]).some(id=>String(id)===String(meal.id)));
 if(parents.length!==1)return null;const parent=parents[0];
 return linkedRecipeContext({mealId:String(parent.meal.id),context:cookingContext(context.planId,context.day,parent.cat,parent.meal,parent.linkedTo)},meal);
}
function recipeTabKey(meal,context){return context?'occurrence:'+scaleOccurrenceKey(context):'preview:'+String(meal.id)}
function createRecipeTab(meal,context,mode=recipeViewPrefs.mode,ratio=recipeViewPrefs.ratio){
 return {key:recipeTabKey(meal,context),mealId:String(meal.id),context,mode,ratio,landscapeRatio:recipeViewPrefs.landscapeRatio??.5,previewProgress:{ingredients:[],steps:[]},previewScale:null,/* v826: null = the recipe's this-week or remembered scale */coverScroll:0,paneScroll:[0,0],recipeContent:{ingredients:meal.ingredients,instructions:meal.instructions}};
}
let pendingRecipeViewProgress=null;
/* v728 (S45, S46): linked recipes open with their parent, except a recipe she closed today (per parent) and a paused side. */
const CLOSED_LINKED_KEY='mealRotationClosedLinkedTabsV1';
function closedLinkedPairs(){try{const v=JSON.parse(localStorage.getItem(CLOSED_LINKED_KEY)||'{}');return v&&v.date===cookingLocalDate(new Date())&&Array.isArray(v.pairs)?v.pairs:[]}catch(e){return []}}
function rememberClosedLinked(parentId,childId){const pairs=new Set(closedLinkedPairs());pairs.add(String(parentId)+'>'+String(childId));try{localStorage.setItem(CLOSED_LINKED_KEY,JSON.stringify({date:cookingLocalDate(new Date()),pairs:[...pairs]}))}catch(e){}}
function viewerSideDate(context){/* v936 */if(!context)return null;if(context.scaleDate)return context.scaleDate;const plan=mealPlans.find(p=>String(p.id)===String(context.planId)),entry=plan&&recipePlanEntries(plan.id).find(e=>e.day===context.day&&(context.mealId==null||String(e.meal.id)===String(context.mealId)));return entry?planEntryDate(plan,entry):null}
function autoOpenLinkedMeals(parent,context=null){const date=viewerSideDate(context);const closed=new Set(closedLinkedPairs());return (parent.linkedMealIds||[]).map(id=>meals.find(m=>String(m.id)===String(id))).filter(child=>child&&!closed.has(String(parent.id)+'>'+String(child.id))&&!(typeof linkIsSometimes==='function'&&sideSkippedOn(parent.id,child.id,date)))}
function installRecipeViewerTabs(view,meal,context,saved=null){
 const initial=createRecipeTab(meal,viewerRecipeContext(meal,context));
 // A version switch rebuilds the viewer: hand the progress kept for the version now showing to the new viewer (2026-11-24).
 if(typeof pendingRecipeViewProgress!=='undefined'&&pendingRecipeViewProgress&&pendingRecipeViewProgress.mealId===String(meal.id)&&!initial.context&&pendingRecipeViewProgress.progress)initial.previewProgress=JSON.parse(JSON.stringify(pendingRecipeViewProgress.progress));
 if(typeof pendingRecipeViewProgress!=='undefined'&&pendingRecipeViewProgress&&pendingRecipeViewProgress.mealId===String(meal.id)&&pendingRecipeViewProgress.scroll){initial.coverScroll=pendingRecipeViewProgress.scroll.cover||0;initial.paneScroll=pendingRecipeViewProgress.scroll.panes||[];view.restoreTabScroll=true}
 if(typeof pendingRecipeViewProgress!=='undefined'&&pendingRecipeViewProgress&&pendingRecipeViewProgress.mealId===String(meal.id))view.returnToStepAfterRender=true;
 pendingRecipeViewProgress=null;
 view.tabs=[initial];view.anchorTab=initial;view.tabCache=new Map([[initial.key,initial]]);view.activeTab=initial;
 // Existing viewer logic continues to read/write these fields on the active tab.
 const fields=['mealId','context','previewProgress','previewScale','ingredientSyncState','syncMatches','syncMatchSignature','syncWasEnabled','syncRequested','syncPinnedStep','syncGeometryHold','advanceSpace','linkIngredientTailSpace','linkTailSpace','linkEdit','linkNotice','linkLayoutTransition','importMessage'];
 for(const field of fields){delete view[field];Object.defineProperty(view,field,{get:()=>view.activeTab[field],set:value=>{view.activeTab[field]=value},configurable:true})}
 const strip=document.createElement('div');strip.className='recipe-tab-strip';strip.setAttribute('role','tablist');strip.setAttribute('aria-label','Open recipes');{const bar0=view.close.parentElement,head=document.createElement('div');head.className='recipe-sticky-head';bar0.before(head);head.append(bar0,strip)}view.tabStrip=strip;installRecipeTabReordering(view);if(typeof ResizeObserver==='function'){let width=-1;view.tabResizeObserver=new ResizeObserver(()=>{view.cover.style.setProperty('--recipe-toolbar-height',view.close.parentElement.offsetHeight+'px');view.cover.style.setProperty('--recipe-head-height',view.close.parentElement.parentElement.getBoundingClientRect().height+'px');view.cover.style.setProperty('--recipe-tabs-height',strip.hidden?'0px':strip.offsetHeight+'px');const next=strip.clientWidth;if(next===width)return;width=next;layoutRecipeTabNames(view,true)});view.tabResizeObserver.observe(strip);view.tabResizeObserver.observe(view.close.parentElement);view.tabResizeObserver.observe(view.close.parentElement.parentElement)}view.content.id='recipeViewerPanel';view.content.setAttribute('role','tabpanel');
 if(saved){
  const remapped=new Map();for(const tab of saved.cache.values()){
   const current=meals.find(m=>String(m.id)===tab.mealId);if(!current)continue;
   tab.previewProgress=compatiblePreviewProgress(tab.previewProgress,tab.recipeContent,current);tab.recipeContent={ingredients:current.ingredients,instructions:current.instructions};
   tab.context=definiteRecipeContext(tab.context);tab.key=tab.context?recipeTabKey(current,tab.context):(tab.previewKey||recipeTabKey(current,null));remapped.set(tab.key,tab);
  }
  const anchor=remapped.get(saved.anchor.key)||initial;
  view.tabCache=remapped;view.tabCache.set(anchor.key,anchor);view.anchorTab=anchor;view.anchorClosed=!!saved.anchorClosed;view.tabs=saved.tabs.filter(t=>remapped.get(t.key)===t);if(!view.tabs.includes(anchor))view.tabs.unshift(anchor);view.activeTab=view.tabs.find(t=>t===saved.active)||anchor;view.restoreTabScroll=true;view.syncGeometryHold=true;
 }else{
  for(const child of autoOpenLinkedMeals(meal,initial.context))openLinkedRecipeTab(child,view.anchorTab,false)
 }
}
function captureRecipeTab(view){
 const tab=view.activeTab;if(!tab)return;
 if(recipeViewingMode()==='full')tab.coverScroll=view.cover.scrollTop;else{view.rememberSplitViewport?.();tab.paneScroll=[...view.content.querySelectorAll('.recipe-pane')].map(p=>p.scrollTop)}tab.focusToken=document.activeElement?.dataset.cookingToken;
 for(const pane of view.content.querySelectorAll('.recipe-pane'))pane.scrollTo({top:pane.scrollTop,behavior:'instant'});
}
function snapshotRecipeTabs(view){view.cancelTabDrag?.();captureRecipeTab(view);return {tabs:[...view.tabs],cache:new Map(view.tabCache),active:view.activeTab,anchor:view.anchorTab,anchorClosed:view.anchorClosed,scheduleOrigin:view.scheduleOrigin}}
function switchRecipeTab(tab){
 const view=recipeViewer;if(!view||tab===view.activeTab)return;view.cancelTabDrag?.();
 if(view.linkEdit){recipeLinkMessage(view,'Save or cancel the current ingredient links before switching recipe tabs.');return}
 captureRecipeTab(view);cancelRecipeAdvance(view);view.importController?.abort();view.resizeObserver?.disconnect();view.syncCleanup?.();view.guidedCleanup?.();view.scaleCleanup?.();clearRecipeLinkGestures(view);
 view.activeTab=tab;view.restoreTabScroll=true;view.syncGeometryHold=true;view.syncDividerDragging=false;view.suppressLinkGestureClick=false;
 view.cookingSettings.hidden=true;view.settings.setAttribute('aria-expanded','false');
 renderRecipeViewer();const meal=meals.find(m=>String(m.id)===tab.mealId);if(meal)enrichViewedRecipe(meal);
}
function openLinkedRecipeTab(child,source=recipeViewer?.activeTab,activate=true){
 const view=recipeViewer;if(!view||!source||!meals.some(m=>String(m.id)===String(child?.id)))return;view.cancelTabDrag?.();
 if(view.linkEdit){recipeLinkMessage(view,'Save or cancel the current ingredient links before opening another recipe tab.');return}
 // A link back to the anchor always selects the definite anchor of this deck.
 if(String(child.id)===view.anchorTab.mealId){if(activate){view.anchorClosed=false;if(view.anchorTab===view.activeTab)renderRecipeTabs(view);else switchRecipeTab(view.anchorTab)}return}
 const context=linkedRecipeContext(source,child),previewKey='preview:'+JSON.stringify([source.context?cookingOccurrenceKey(source.context):view.anchorTab.key,String(child.id)]),key=context?recipeTabKey(child,context):previewKey;
 let tab=view.tabCache.get(key);if(!tab){tab=createRecipeTab(child,context);tab.key=key;tab.previewKey=previewKey;view.tabCache.set(key,tab)}
 if(!view.tabs.includes(tab))view.tabs.push(tab);
 if(activate){if(tab===view.activeTab)renderRecipeTabs(view);else switchRecipeTab(tab)}
}
function addViewerRecipe(meal,context=null){
 const view=recipeViewer;if(!view||!meal)return null;
 const already=view.tabs.find(tab=>tab.mealId===String(meal.id));if(already)return already;
 const definite=viewerRecipeContext(meal,context),key=recipeTabKey(meal,definite);
 let tab=view.tabCache.get(key)||[...view.tabCache.values()].find(t=>t.mealId===String(meal.id)&&(definite?t.context&&cookingOccurrenceKey(t.context)===cookingOccurrenceKey(definite):!t.context));
 if(!tab){tab=createRecipeTab(meal,definite);view.tabCache.set(tab.key,tab)}view.tabs.push(tab);return tab;
}
// Add to the existing deck, retaining occurrence-specific state and closed-tab caches.
// A checklist selection limits automatic links to the explicitly confirmed deck.
function addViewerRecipes(entries,selection=null,linkedSources=new Map()){
 const view=recipeViewer;if(!view)return false;
 if(view.linkEdit){recipeLinkMessage(view,'Save or cancel the current ingredient links before opening another recipe tab.');return false}
 captureRecipeTab(view);const active=view.activeTab;
 if(selection)view.anchorClosed=false;
 if(selection)view.tabs=view.tabs.filter(tab=>tab===view.anchorTab||selection.has(tab.mealId));
 for(const {meal,context}of entries){
  const parent=linkedSources.get(String(meal.id)),sourceTab=parent&&view.tabs.find(tab=>tab.mealId===parent);
  if(sourceTab&&!view.tabs.some(tab=>tab.mealId===String(meal.id)))openLinkedRecipeTab(meal,sourceTab,false);
  const source=addViewerRecipe(meal,context);if(!source||selection)continue;
  for(const child of autoOpenLinkedMeals(meal,context)){if(view.tabs.some(t=>t.mealId===String(child.id)))continue;openLinkedRecipeTab(child,source,false)}
 }
 if(!view.tabs.includes(active))switchRecipeTab(view.anchorTab);else renderRecipeTabs(view);return true;
}
function openViewerRecipes(){
 const view=recipeViewer;if(!view||view.openRecipesDialog)return;
 if(view.linkEdit){recipeLinkMessage(view,'Save or cancel the current ingredient links before opening another recipe tab.');return}
 // Only a verified originating day/plan is used; collection previews never guess.
 const anchor=meals.find(m=>String(m.id)===view.anchorTab.mealId),origin=anchor&&recipeScheduleOrigin(anchor,view.scheduleOrigin);
 const scheduled=origin?recipePlanEntries(origin.planId).filter(e=>e.day===origin.day):[],unique=[...new Map(scheduled.map(e=>[String(e.meal.id),e.meal])).values()];
 function contextFor(meal){if(!origin)return null;const matches=scheduled.filter(e=>String(e.meal.id)===String(meal.id));if(matches.length!==1)return null;const item=matches[0];return cookingContext(origin.planId,item.day,item.cat,item.meal,item.linkedTo)}
 /* v806 (S149): a paused side stays listed but starts unchecked, unless it is on for this week */
 const originPlan=origin&&mealPlans.find(p=>String(p.id)===String(origin.planId)),all=origin?recipePlanEntries(origin.planId):[],ready=new Set(scheduled.filter(e=>!makeAheadSideOff(originPlan,all,e,cookingLocalDate(scheduledOccurrenceDate({...e,planId:originPlan.id},originPlan.rotationCalendar)))).map(e=>String(e.meal.id)));
 const primary=view.anchorTab.mealId,open=new Set(view.tabs.map(tab=>tab.mealId)),selected=new Set([...open,...ready]),listed=new Set([...unique.map(meal=>String(meal.id)),...open]),excluded=new Set(),linkedSources=new Map();
 // Reflect linked opening in the draft checkboxes, never in the live viewer.
 // Explicit unchecking wins over automatic linking for this confirmation.
 function selectRecipe(id,scope=null){selected.add(id);listed.add(id);const meal=meals.find(m=>String(m.id)===id);if(!meal)return;const autoKids=new Set(autoOpenLinkedMeals(meal,contextFor(meal)).map(c=>String(c.id)));for(const raw of meal.linkedMealIds||[]){const child=String(raw);if(!autoKids.has(child)||(scope&&!scope.has(child))||excluded.has(child)||selected.has(child)||!meals.some(m=>String(m.id)===child))continue;selected.add(child);listed.add(child);linkedSources.set(child,id)}}
 for(const id of ready)selectRecipe(id);
 const cover=document.createElement('div');cover.className='recipe-timer-dialog recipe-open-dialog';cover.setAttribute('role','dialog');cover.setAttribute('aria-modal','true');cover.setAttribute('aria-label','Open Recipes');
 const panel=document.createElement('div'),header=document.createElement('div');header.className='recipe-open-heading';const title=document.createElement('strong');title.textContent='Open Recipes';const close=document.createElement('button');close.type='button';close.className='recipe-timer-icon';setRecipeToolbarIcon(close,'close','Close open recipes');header.append(title,close);
 const search=document.createElement('input');search.type='search';search.placeholder='Search recipes';search.setAttribute('aria-label','Search all recipes');
 const controls=document.createElement('div');controls.className='recipe-open-selection';const list=document.createElement('div');list.className='recipe-open-list';let visible=[];
 const picked=new Set();/* v807 (S150): a recipe she checks opens in front */
 function toggle(id,checked){if(checked)picked.add(id);else picked.delete(id);if(checked){excluded.delete(id);selectRecipe(id)}else if(id!==primary){selected.delete(id);excluded.add(id)}display()}
 for(const [label,path,checked]of [['Select all','M7.8 12.4l2.9 2.9 5.6-6.1',true],['Deselect all','M8 12h8',false]]){const button=document.createElement('button');button.type='button';button.className='recipe-timer-icon';button.title=label;button.setAttribute('aria-label',label);button.innerHTML='<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="'+path+'"/></svg>';button.onclick=()=>{const scope=new Set(visible.map(meal=>String(meal.id)));for(const meal of visible){const id=String(meal.id);if(checked){excluded.delete(id);selectRecipe(id,scope)}else if(id!==primary){selected.delete(id);excluded.add(id)}}display()};controls.append(button)}
 function display(){
  const scroll=list.scrollTop,focusId=document.activeElement?.closest('.recipe-open-choice')?.dataset.mealId,query=search.value.trim(),collection=[...new Map([...cats.flatMap(cat=>masterRecipeOrder(cat)),...meals].map(m=>[String(m.id),m])).values()];
  visible=query?collection.filter(meal=>mealMatchesSearch(meal,query)):[...listed].map(id=>meals.find(meal=>String(meal.id)===id)).filter(Boolean);controls.hidden=visible.length<2;list.replaceChildren();queueMicrotask(()=>{const ids=visible.map(m=>String(m.id));for(const b of controls.querySelectorAll('button')){const all=b.getAttribute('aria-label')==='Select all';setSelectAllDisabled(b,all?ids.every(id=>selected.has(id)):ids.every(id=>id===primary||!selected.has(id)))}});
  for(const meal of visible){const id=String(meal.id),row=document.createElement('label');row.className='recipe-open-choice';row.dataset.mealId=id;const check=document.createElement('input');check.type='checkbox';check.className='check';check.checked=selected.has(id);check.disabled=id===primary;check.setAttribute('aria-label','Open '+(meal.name||'Untitled meal'));check.onchange=()=>toggle(id,check.checked);const text=document.createElement('span');text.textContent=meal.name||'Untitled meal';if(id===primary){const hint=document.createElement('small');hint.textContent='Primary recipe · stays open';text.append(hint)}row.append(check,text);list.append(row)}
  if(!visible.length){const empty=document.createElement('p');empty.className='muted';empty.textContent='No matching recipes.';list.append(empty)}list.scrollTop=scroll;if(focusId)[...list.querySelectorAll('.recipe-open-choice')].find(row=>row.dataset.mealId===focusId)?.querySelector('input')?.focus({preventScroll:true});
 }
 const actions=document.createElement('div');actions.className='meal-unified-actions';const confirm=document.createElement('button');confirm.type='button';setIconButton(confirm,'save','Open selected recipes');const cancel=document.createElement('button');cancel.type='button';setIconButton(cancel,'cancel','Cancel open recipes');actions.append(confirm,cancel);panel.append(header,search,controls,list,actions);cover.append(panel);
 const focused=document.activeElement,inert=[...document.body.children].map(el=>[el,el.inert]);for(const [el]of inert)el.inert=true;
 let closed=false;function dismiss(){if(closed)return;closed=true;if(view.openRecipesDialog===dismiss)view.openRecipesDialog=null;cover.remove();for(const [el,was]of inert)if(el.isConnected)el.inert=was;if(focused?.isConnected)focused.focus({preventScroll:true})}
 view.openRecipesDialog=dismiss;close.onclick=cancel.onclick=dismiss;confirm.onclick=()=>{if(recipeViewer!==view){dismiss();return}selected.add(primary);const entries=[...selected].map(id=>meals.find(meal=>String(meal.id)===id)).filter(Boolean).map(meal=>({meal,context:contextFor(meal)}));const before=new Set(shownRecipeTabs(view).map(tab=>tab.mealId)),front=[...picked].find(id=>!before.has(id));if(addViewerRecipes(entries,selected,linkedSources)){dismiss();const tab=front&&view.tabs.find(t=>t.mealId===front);if(tab){if(tab===view.anchorTab)view.anchorClosed=false;switchRecipeTab(tab);renderRecipeTabs(view)}}};search.oninput=()=>{list.scrollTop=0;display()};cover.onclick=e=>{if(e.target===cover)dismiss()};cover.onkeydown=e=>{if(e.key==='Escape'){e.preventDefault();dismiss()}if(e.key==='Tab'){const buttons=[...panel.querySelectorAll('button:not([disabled]),input:not([disabled])')].filter(el=>el.getClientRects().length),first=buttons[0],last=buttons.at(-1);if(e.shiftKey&&document.activeElement===first){e.preventDefault();last?.focus()}else if(!e.shiftKey&&document.activeElement===last){e.preventDefault();first?.focus()}}};document.body.append(cover);display();close.focus({preventScroll:true});
}

/* v804 (S147): the main recipe's tab can be closed too; it stays the deck's anchor, just not shown */
function shownRecipeTabs(view){return view.tabs.filter(t=>!(view.anchorClosed&&t===view.anchorTab))}
function closeLinkedRecipeTab(tab){
 const view=recipeViewer;if(!view||shownRecipeTabs(view).length<2&&tab===view.anchorTab)return;view.cancelTabDrag?.();
 if(view.linkEdit){settleRecipeLinkEditBeforeClose(view).then(ok=>{if(ok&&recipeViewer===view)closeLinkedRecipeTab(tab)});return}
 for(const t of view.tabs){const pm=meals.find(m=>String(m.id)===t.mealId);if(pm&&(pm.linkedMealIds||[]).some(id=>String(id)===tab.mealId))rememberClosedLinked(t.mealId,tab.mealId)}/* v728 (S45) */
 if(tab===view.activeTab)switchRecipeTab(shownRecipeTabs(view).find(t=>t!==tab)||view.anchorTab);
 if(tab===view.anchorTab)view.anchorClosed=true;else view.tabs=view.tabs.filter(t=>t!==tab);renderRecipeTabs(view);(view.tabStrip.hidden?view.close:view.tabStrip.querySelector('[role="tab"][aria-selected="true"]'))?.focus({preventScroll:true});
 // Cache the closed tab until the whole viewer closes, including its preview progress.
}
// Reordering changes this viewer's tab array/DOM only, never recipe relationships.
function installRecipeTabReordering(view){
 const strip=view.tabStrip,events=new AbortController(),signal=events.signal;let gesture=null;
 const listen=(target,name,fn,options={})=>target.addEventListener(name,fn,{...options,signal});
 const order=()=>{const left=strip.scrollLeft,focus=document.activeElement;view.tabs.forEach((tab,index)=>{const node=[...strip.children].find(el=>el.dataset.recipeTabKey===tab.key);if(!node)return;if(gesture?.phase==='drag')node.style.order=index;else{node.style.removeProperty('order');strip.append(node)}});strip.scrollLeft=left;if(strip.contains(focus))focus.focus({preventScroll:true})};
 const end=(cancel=false)=>{
  const drag=gesture;if(!drag)return;gesture=null;clearTimeout(drag.timer);cancelAnimationFrame(drag.frame);
  if(drag.phase==='drag'){
   if(cancel)view.tabs=drag.before;order();
   drag.item.classList.remove('recipe-tab-dragging');drag.ghost?.remove();view.tabDragging=false;layoutRecipeTabNames(view,false);
  }
  if(drag.phase!=='pending')view.suppressRecipeTabClick=true;
  if(drag.source==='pointer'&&strip.hasPointerCapture(drag.pointer))strip.releasePointerCapture(drag.pointer);
 };
 view.cancelTabDrag=()=>end(true);view.tabDragCleanup=()=>{end(true);events.abort()};
 const place=drag=>{
  const at=view.tabs.indexOf(drag.tab),direction=drag.direction;if(!direction)return;
  const next=view.tabs[at+(direction>0?1:-1)];if(!next)return;
  const neighbor=[...strip.children].find(el=>el.dataset.recipeTabKey===next.key);if(!neighbor)return;const box=neighbor.getBoundingClientRect();
  if(direction>0?drag.x>box.left+box.width/2:drag.x<box.left+box.width/2){view.tabs.splice(at,1);view.tabs.splice(at+(direction>0?1:-1),0,drag.tab);order()}
 };
 const frame=()=>{
  const drag=gesture;if(!drag||drag.phase!=='drag')return;
  const box=strip.getBoundingClientRect(),edge=28;
  const velocity=drag.x<box.left+edge?-Math.min(12,(box.left+edge-drag.x)/2):drag.x>box.right-edge?Math.min(12,(drag.x-box.right+edge)/2):0;
  if(velocity){strip.scrollLeft+=velocity;drag.direction=Math.sign(velocity)}
  drag.ghost.style.left=Math.max(box.left,Math.min(box.right-drag.width,drag.x-drag.offset))+'px';
  place(drag);drag.frame=requestAnimationFrame(frame);
 };
 const begin=(target,x,y,source,pointer)=>{
  view.suppressRecipeTabClick=false;
  const button=target.closest('button'),item=target.closest('.recipe-tab'),tab=view.tabs.find(t=>t.key===item?.dataset.recipeTabKey);
  const drag={tab,item,button,source,pointer,x,y,startX:x,startY:y,previousX:x,scroll:strip.scrollLeft,phase:'pending',before:[...view.tabs]};gesture=drag;
  if(!tab)return; // Empty strip/gaps still accept horizontal swipes.
  drag.timer=setTimeout(()=>{
   if(gesture!==drag||!item.isConnected)return;
   if(button?.classList.contains('recipe-tab-close')){drag.phase='held';view.suppressRecipeTabClick=true;return}
   if(view.linkEdit){drag.phase='held';end();recipeLinkMessage(view,'Save or cancel ingredient links before reordering recipe tabs.');return}
   cancelRecipeAdvance(view);drag.phase='drag';view.tabDragging=true;view.suppressRecipeTabClick=true;
   const box=item.getBoundingClientRect();drag.width=box.width;drag.offset=drag.startX-box.left;drag.ghost=item.cloneNode(true);drag.ghost.classList.add('recipe-tab-drag-preview');drag.ghost.setAttribute('aria-hidden','true');drag.ghost.inert=true;
   for(const node of drag.ghost.querySelectorAll('[id]'))node.removeAttribute('id');drag.ghost.removeAttribute('data-recipe-tab-key');
   drag.ghost.style.cssText='position:fixed;top:'+box.top+'px;left:'+box.left+'px;width:'+box.width+'px;height:'+box.height+'px;z-index:8;pointer-events:none';view.cover.append(drag.ghost);item.classList.add('recipe-tab-dragging');
   if(source==='pointer')strip.setPointerCapture(pointer);drag.frame=requestAnimationFrame(frame);
  },holdMs());
 };
 const move=(x,y)=>{
  const drag=gesture;if(!drag)return;const dx=x-drag.startX,dy=y-drag.startY;
  if(drag.phase==='pending'&&Math.hypot(dx,dy)>10){clearTimeout(drag.timer);drag.phase='scroll';if(drag.source==='pointer')strip.setPointerCapture(drag.pointer)}
  if(drag.phase==='scroll'){strip.scrollLeft=drag.scroll-dx;view.suppressRecipeTabClick=true}
  if(drag.phase==='drag'){const change=x-drag.previousX;if(change)drag.direction=Math.sign(change);drag.x=x;drag.y=y;view.suppressRecipeTabClick=true}
  drag.previousX=x;
 };
 // Own the whole touch stream from its start, including tab padding and X buttons.
 // Do not mix it with Android's implicit pointer capture or compatibility clicks.
 listen(strip,'touchstart',e=>{
  if(e.cancelable)e.preventDefault();
  if(e.touches.length!==1||gesture){end(true);return}
  const t=e.changedTouches[0];begin(e.target,t.clientX,t.clientY,'touch',t.identifier);
 },{passive:false});
 listen(strip,'touchmove',e=>{
  const drag=gesture;if(drag?.source!=='touch')return;
  const t=[...e.changedTouches].find(t=>t.identifier===drag.pointer);if(!t)return;
  if(e.cancelable)e.preventDefault();move(t.clientX,t.clientY);
 },{passive:false});
 listen(strip,'touchend',e=>{
  const drag=gesture;if(drag?.source!=='touch'||![...e.changedTouches].some(t=>t.identifier===drag.pointer))return;
  if(e.cancelable)e.preventDefault();const tap=drag.phase==='pending'?drag.button:null;end();
  if(tap?.isConnected){view.suppressRecipeTabClick=false;tap.focus({preventScroll:true});tap.click()}
 },{passive:false});
 listen(strip,'touchcancel',e=>{if(gesture?.source==='touch'){if(e.cancelable)e.preventDefault();end(true)}},{passive:false});
 // Mouse/pen keep pointer capture; touch is handled once by the listeners above.
 listen(strip,'pointerdown',e=>{if(e.pointerType==='touch'||e.button!==0)return;if(gesture){end(true);return}begin(e.target,e.clientX,e.clientY,'pointer',e.pointerId)});
 listen(document,'pointermove',e=>{if(gesture?.source!=='pointer'||e.pointerId!==gesture.pointer)return;move(e.clientX,e.clientY);if(gesture?.phase!=='pending'&&e.cancelable)e.preventDefault()},{passive:false});
 listen(document,'pointerup',e=>{if(gesture?.source==='pointer'&&e.pointerId===gesture.pointer)end()});
 listen(document,'pointercancel',e=>{if(gesture?.source==='pointer'&&e.pointerId===gesture.pointer)end(true)});
 listen(strip,'lostpointercapture',e=>{if(e.target===strip&&gesture?.source==='pointer'&&e.pointerId===gesture.pointer)end(true)});
 listen(window,'blur',()=>end(true));listen(document,'visibilitychange',()=>{if(document.hidden)end(true)});
 listen(strip,'click',e=>{if(view.suppressRecipeTabClick){view.suppressRecipeTabClick=false;e.preventDefault();e.stopImmediatePropagation()}},{capture:true});
 listen(strip,'contextmenu',e=>e.preventDefault());
 listen(strip,'keydown',e=>{view.suppressRecipeTabClick=false;if(e.key==='Escape'&&gesture){e.preventDefault();e.stopPropagation();end(true)}});
}

function layoutRecipeTabNames(view,reveal=false){
 const strip=view.tabStrip;if(!strip||strip.hidden||!strip.clientWidth||view.tabDragging)return;
 const left=strip.scrollLeft,buttons=[...strip.querySelectorAll('[role="tab"]')];
 // Measure full labels without truncation, so abbreviation is based on available
 // space rather than arbitrary title lengths or the already abbreviated row.
 strip.classList.remove('recipe-tabs-abbreviated');
 for(const button of buttons)button.textContent=button.dataset.fullName;
 const abbreviate=strip.scrollWidth>strip.clientWidth+1;
 strip.classList.toggle('recipe-tabs-abbreviated',abbreviate);
 strip.style.setProperty('--recipe-tabs-width',strip.clientWidth+'px');
 if(abbreviate)for(const button of buttons){const words=button.dataset.fullName.trim().split(/\s+/);button.textContent=words.length>1?words[0]+' '+Array.from(words[1])[0]+'…':button.dataset.fullName}
 strip.scrollLeft=left;
 const selected=strip.querySelector('.active');if(reveal&&selected){const box=selected.getBoundingClientRect(),pane=strip.getBoundingClientRect();if(box.left<pane.left)strip.scrollLeft+=box.left-pane.left;else if(box.right>pane.right)strip.scrollLeft+=box.right-pane.right}
}

function renderRecipeTabs(view){
 const strip=view.tabStrip;if(!strip)return;view.cancelTabDrag?.();const left=strip.scrollLeft,focusKey=document.activeElement?.dataset.recipeTab,wasHidden=strip.hidden,scroll=view.cover.scrollTop,panes=[...view.content.querySelectorAll('.recipe-pane')],paneScroll=panes.map(p=>p.scrollTop);
 const shown=shownRecipeTabs(view);strip.replaceChildren();strip.hidden=shown.length<2;
 shown.forEach((tab,index)=>{
  const meal=meals.find(m=>String(m.id)===tab.mealId),name=meal?.name||'Recipe unavailable',item=document.createElement('div');item.className='recipe-tab';item.dataset.recipeTabKey=tab.key;item.classList.toggle('recipe-tab-anchor',tab===view.anchorTab);item.classList.toggle('active',tab===view.activeTab);
  const select=document.createElement('button');select.type='button';select.setAttribute('role','tab');select.setAttribute('aria-selected',String(tab===view.activeTab));select.setAttribute('aria-controls','recipeViewerPanel');select.tabIndex=tab===view.activeTab?0:-1;select.id='recipeViewerTab'+index;select.dataset.recipeTab=tab.key;select.textContent=name;select.dataset.fullName=name;select.title=name;select.setAttribute('aria-label',name);
  select.onclick=()=>switchRecipeTab(tab);select.onkeydown=e=>{const index=shown.indexOf(tab),offset={ArrowLeft:-1,ArrowRight:1,Home:-index,End:shown.length-1-index}[e.key];if(offset===undefined)return;e.preventDefault();const next=shown[(index+offset+shown.length)%shown.length];switchRecipeTab(next);[...strip.querySelectorAll('[role="tab"]')].find(b=>b.dataset.recipeTab===next.key)?.focus({preventScroll:true})};item.append(select);
  {const close=document.createElement('button');close.type='button';close.className='recipe-tab-close';setRecipeToolbarIcon(close,'close','Close '+name+' tab');close.onclick=()=>closeLinkedRecipeTab(tab);item.append(close)}
  strip.append(item);if(tab===view.activeTab)view.content.setAttribute('aria-labelledby',select.id);
 });
 strip.scrollLeft=left;layoutRecipeTabNames(view,true);
 if(wasHidden!==strip.hidden&&!view.restoreTabScroll&&panes.length===2){view.linkLayoutTransition=true;restoreRecipeLinkViewport(view,panes[0],panes[1],scroll,paneScroll)}
 if(focusKey){if(strip.hidden)view.close.focus({preventScroll:true});else [...strip.querySelectorAll('[role="tab"]')].find(b=>b.dataset.recipeTab===view.activeTab.key)?.focus({preventScroll:true})}
 view.cover.style.setProperty('--recipe-toolbar-height',view.close.parentElement.offsetHeight+'px');view.cover.style.setProperty('--recipe-head-height',view.close.parentElement.parentElement.getBoundingClientRect().height+'px');view.cover.style.setProperty('--recipe-tabs-height',strip.hidden?'0px':strip.offsetHeight+'px');
}

function currentRecipeContext(day,category,meal){
 if(!day)return null;
 const entries=getDisplayedWeekdayMeals().filter(e=>e.day===day&&e.cat===category&&String(e.meal.id)===String(meal.id)),entry=entries.length===1?entries[0]:null;
 return entry?cookingContext(activePlanId,day,category,meal,entry.linkedTo):null;
}
function recipeOriginalUrl(meal){
 const value=String(meal.originalRecipeUrl||meal.sourceUrl||meal.url||meal.ingredientImportUrl||'').trim();
 try{const u=new URL(value);return ['http:','https:'].includes(u.protocol)?u.href:''}catch(e){return ''}
}
// A display-only clear keeps source/import provenance available to matching and refresh.
function recipeDisplaySourceUrl(meal){return meal.recipeSourceHidden===true?'':recipeOriginalUrl(meal)}
function setRecipeToolbarIcon(button,kind,label){
 const paths={notes:kitchenNoteIcon,mix:'<path d="M9 3h6v3H9z"/><path d="M8 6h8l1.5 3v10a2 2 0 0 1-2 2h-7a2 2 0 0 1-2-2V9z"/><path d="M9.5 13.5h5"/>',film:'<circle cx="12" cy="12" r="9"/><path d="M10 8.5v7l5.5-3.5z"/>',star:'<path d="m12 3 2.7 5.6 6.1.9-4.4 4.3 1 6.1L12 17l-5.4 2.9 1-6.1-4.4-4.3 6.1-.9z"/>',share:'<path d="M12 3v12M8 7l4-4 4 4M5 11v8a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2v-8"/>',grocery:'<path d="M3 3h2l3 12h11l3-9H6M9 20h1M18 20h1"/>',link:'<path d="M10 13a5 5 0 0 0 7 0l3-3a5 5 0 0 0-7-7l-2 2M14 11a5 5 0 0 0-7 0l-3 3a5 5 0 0 0 7 7l2-2"/>',current:'<path d="M12 3v18M7 8l5-5 5 5M5 21h14"/>',recipes:'<rect x="3" y="5" width="13" height="16" rx="2"/><path d="M8 2h11a2 2 0 0 1 2 2v12M7 10h5M7 14h5"/>',heart:'<path d="M20.8 4.6a5.5 5.5 0 0 0-7.8 0L12 5.7l-1.1-1.1a5.5 5.5 0 0 0-7.8 7.8L12 21l8.8-8.6a5.5 5.5 0 0 0 0-7.8z"/>',prep:'<path d="M4 5h16v16H4zM8 3v4M16 3v4M4 10h16M8 14h3M8 17h6"/>',delete:appIconSvg.delete,sparkle:appIconSvg.sparkle,tip:appIconSvg.tip,sound:'<path d="M11 5 6 9H3v6h3l5 4zM15 8a6 6 0 0 1 0 8M18 5a10 10 0 0 1 0 14"/>',stop:'<rect x="6" y="6" width="12" height="12" rx="1"/>',expand:'<path d="M6 9l6 6 6-6"/>',collapse:'<path d="M6 15l6-6 6 6"/>',timer:'<circle cx="12" cy="14" r="8"/><path d="M12 10v4l3 2M9 2h6M12 2v4M18 6l2-2"/>',pause:'<path d="M9 5v14M15 5v14"/>',play:'<path d="M8 4l12 8-12 8z"/>',bell:'<path d="M18 8a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9M10 21h4"/>',save:appIconSvg.save,edit:appIconSvg.rename,scale:'<rect x="3" y="13" width="8" height="8" rx="1"/><path d="M3 9V3h18v18h-6M13 11l7-7M14 4h6v6"/>',settings:appIconSvg.settings,close:appIconSvg.cancel,adjust:'<circle cx="12" cy="12" r="9"/><path d="M12 7.5v5.5M12 16.2v.3"/>',reset:'<path d="M3 12a9 9 0 1 0 9-9c-2.5 0-4.8 1-6.4 2.6L3 8"/><path d="M3 3v5h5"/>',split:'<rect x="4" y="3" width="16" height="18" rx="2"/><path d="M4 12h16"/>',full:'<rect x="4" y="3" width="16" height="18" rx="2"/>'};
 button.innerHTML='<svg viewBox="0 0 24 24" width="25" height="25" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">'+(paths[kind]??appIconSvg[kind])+'</svg>';
 button.setAttribute('aria-label',label);button.title=label;
}
function buildRecipeViewerSettings(bar,inner){
 const settings=document.createElement('button');settings.type='button';settings.className='recipe-toolbar-icon recipe-settings-toggle';setRecipeToolbarIcon(settings,'settings','Recipe settings');settings.setAttribute('aria-expanded','false');settings.setAttribute('aria-controls','recipeViewerSettings');bar.append(settings);
 const cookingSettings=document.createElement('section');cookingSettings.id='recipeViewerSettings';cookingSettings.className='recipe-cooking-settings';cookingSettings.hidden=true;cookingSettings.setAttribute('role','region');cookingSettings.setAttribute('aria-label','Recipe settings');cookingSettings.addEventListener('wheel',()=>cancelRecipeAdvance(),{passive:true});
 const option=(text)=>{const label=document.createElement('label');label.className='recipe-auto-complete';const input=document.createElement('input');input.type='checkbox';input.setAttribute('role','switch');input.className='preference-switch';label.append(input,document.createTextNode(text));cookingSettings.append(label);return input};
 const sync=option('Sync Ingredients'),autoComplete=option('Auto-complete Ingredients'),keepScreenAwake=document.createElement('button');keepScreenAwake.type='button';keepScreenAwake.className='recipe-toolbar-icon recipe-keep-awake';bar.append(keepScreenAwake);
 const support=document.createElement('p');support.className='muted';support.textContent='Keeping the screen awake is unavailable in this browser.';support.hidden=typeof navigator.wakeLock?.request==='function';cookingSettings.append(support);

 buildCookingTimerVolumeControl(cookingSettings);
 const closeSettings=document.createElement('button');closeSettings.type='button';closeSettings.className='recipe-settings-close recipe-toolbar-icon';setRecipeToolbarIcon(closeSettings,'close','Close settings');cookingSettings.append(closeSettings);const dismiss=document.createElement('div');dismiss.className='recipe-settings-dismiss';dismiss.setAttribute('aria-hidden','true');inner.append(cookingSettings,dismiss);
 const display=open=>{cancelRecipeAdvance();cookingSettings.hidden=!open;settings.setAttribute('aria-expanded',String(open));if(!open){stopCookingTimerSound('test');settings.focus({preventScroll:true})}};settings.onclick=()=>display(cookingSettings.hidden);closeSettings.onclick=()=>display(false);
 // The backdrop catches content taps/drags; the toolbar remains accessible,
 // but its other actions consume the first tap to dismiss settings as well.
 inner.closest('#recipeViewer').addEventListener('click',e=>{
  if(!cookingSettings.hidden&&!cookingSettings.contains(e.target)&&!settings.contains(e.target)){
   e.preventDefault();e.stopImmediatePropagation();display(false);
  }
 },true);
 sync.onchange=()=>{recipeViewPrefs.syncIngredients=sync.checked;saveRecipeViewPrefs();if(recipeViewer)recipeViewer.syncRequested=true;renderRecipeViewer()};
 autoComplete.onchange=()=>{recipeViewPrefs.autoCompleteIngredients=autoComplete.checked;saveRecipeViewPrefs();cancelRecipeAdvance()};
 keepScreenAwake.onclick=()=>{recipeViewPrefs.keepScreenAwake=recipeViewPrefs.keepScreenAwake===false;saveRecipeViewPrefs();const view=recipeViewer;if(!view)return;if(recipeViewPrefs.keepScreenAwake){view.wakeRetries=0;acquireRecipeWakeLock()}else releaseRecipeWakeLock(view);updateRecipeWakeControl(view)};
 decoratePreferenceSwitches(cookingSettings);return {settings,cookingSettings,sync,autoComplete,keepScreenAwake};
}
function mealEditorSubsection(key,title,id,meal){
 const group=makeSettingsGroup(key,title);delete group.details.dataset.settingsGroup;group.details.classList.add('meal-editor-subsection');group.details.dataset.editorSubsection=key;group.details.id=id;
 group.details.open=false;return group;
}
function buildRecipeNotesSection(meal){
 const links=$('recipeIngredientLinks');links.open=false;
 const notes=$('recipeNotes'),label=notes.previousElementSibling,group=mealEditorSubsection('notes','Notes','editorNotesSection',meal);notes.value=String(meal.notes||'');links.after(group.details);group.content.id='recipeNotesPanel';label.htmlFor='recipeNotes';label.remove();notes.setAttribute('aria-label','Notes');group.content.append(notes);
 buildRecipeTagsSection(meal,group.details);
}
// v558 (item 5): light-touch tags. Chips with a remove x, and an add field; saved with the recipe as meal.labels.
function buildRecipeTagsSection(meal,after){
 let tags=recipeLabels(meal);const group={details:document.createElement('div')};group.details.id='editorTagsSection';group.details.className='recipe-tags-editor';group.content=group.details;after.after(group.details);/* v559: organizeMealEditor moves this into its own 'Tags' section */
 const chips=document.createElement('div');chips.className='recipe-tag-chips';
 const add=document.createElement('div');add.className='group-keep-add recipe-tag-add';const field=document.createElement('input');field.type='text';field.id='recipeTagInput';field.placeholder='Add a tag…';field.setAttribute('aria-label','Add a tag');const plus=document.createElement('button');plus.type='button';plus.className='iconbtn';setIconButton(plus,'add','Add this tag');
 const draw=()=>{const sum=document.querySelector('[data-editor-summary="tags"]');if(sum)sum.textContent=tags.join(', ');chips.replaceChildren();for(const tag of tags){const c=document.createElement('span');c.className='recipe-tag-chip';c.append(tag);const x=document.createElement('button');x.type='button';x.className='recipe-tag-remove';x.textContent='×';x.setAttribute('aria-label','Remove tag '+tag);x.onclick=()=>{tags=tags.filter(t=>t!==tag);draw()};c.append(x);chips.append(c)}chips.hidden=!tags.length};
 const addTag=()=>{const v=field.value.trim().replace(/\s+/g,' ');field.value='';if(!v)return;const known=allRecipeLabels().find(n=>labelKey(n)===labelKey(v))||v;if(!tags.some(t=>labelKey(t)===labelKey(known)))tags=[...tags,known];draw()};
 plus.onclick=addTag;field.onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();addTag()}};add.append(field,plus);
 group.content.append(chips,add);draw();
 group.details.readTags=()=>{const v=field.value.trim().replace(/\s+/g,' ');return v&&!tags.some(t=>labelKey(t)===labelKey(v))?[...tags,v]:[...tags]};
 /* v878 (S221, her go 2026-12-19 3:36 PM): on the full-page editor Tags has a + on its heading (like To-dos) that opens a pop-up:
    your existing tags are suggested as you type, it stays open for several, the check keeps them and X drops them. The page keeps only the chips. */
 group.details.openTagPicker=()=>openRecipeTagWindow('Add tags',tags,now=>{tags=now;draw();group.details.dispatchEvent(new Event('change',{bubbles:true}))});
}
/* The tag window: one recipe's tags (the editor's +) or, since S446 (v1208), the tags several picked recipes share (note = what the others have). */
function openRecipeTagWindow(title,tags,onSave,note=''){
 if(document.querySelector('.recipe-tag-dialog'))return;
 let draft=[...tags];const d=recipeBulkDialog(title,null,true);d.overlay.classList.add('recipe-tag-dialog');
 const have=document.createElement('div');have.className='recipe-tag-chips recipe-tag-dialog-chips';
 const input=document.createElement('input');input.type='text';input.className='manual-grocery-field recipe-tag-dialog-field';input.placeholder='Type a tag';input.setAttribute('aria-label','Type a tag');input.autocomplete='off';
 const list=document.createElement('div');list.className='recipe-tag-chips recipe-tag-suggestions';list.setAttribute('aria-label','Your tags');
 const put=v=>{v=String(v||'').trim().replace(/\s+/g,' ');if(!v)return;const known=allRecipeLabels().find(x=>labelKey(x)===labelKey(v))||v;if(!draft.some(t=>labelKey(t)===labelKey(known)))draft=[...draft,known];input.value='';paint();input.focus({preventScroll:true})};
 const paint=()=>{have.replaceChildren();for(const tag of draft){const c=document.createElement('span');c.className='recipe-tag-chip';c.append(tag);const x=document.createElement('button');x.type='button';x.className='recipe-tag-remove';x.textContent='×';x.setAttribute('aria-label','Remove tag '+tag);x.onclick=()=>{draft=draft.filter(t=>t!==tag);paint()};c.append(x);have.append(c)}have.hidden=!draft.length;
  const q=labelKey(input.value.trim().replace(/\s+/g,' '));list.replaceChildren();
  const typed=input.value.trim().replace(/\s+/g,' '),exact=allRecipeLabels().some(x=>labelKey(x)===q);
  if(typed&&!exact&&!draft.some(t=>labelKey(t)===q)){const b=document.createElement('button');b.type='button';b.className='recipe-tag-chip recipe-tag-suggestion recipe-tag-new';b.textContent='+ Add “'+typed+'”';b.onclick=()=>put(typed);list.append(b)}
  for(const tag of allRecipeLabels().filter(x=>!draft.some(t=>labelKey(t)===labelKey(x))&&(!q||labelKey(x).includes(q)))){const b=document.createElement('button');b.type='button';b.className='recipe-tag-chip recipe-tag-suggestion';b.textContent='+ '+tag;b.setAttribute('aria-label','Add tag '+tag);b.onclick=()=>put(tag);list.append(b)}
  list.hidden=!list.childElementCount};
 input.oninput=paint;input.onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();put(input.value)}};
 for(const el of [list,have])el.addEventListener('pointerdown',e=>{if(e.target.closest('button'))e.preventDefault()});/* tapping a tag keeps the keyboard up (no blur and refocus) */
 for(const type of ['input','change'])d.panel.addEventListener(type,e=>e.stopPropagation());/* typing here must not mark the recipe changed until the check */
 const actions=document.createElement('div');actions.className='meal-unified-actions';
 const btn=(icon,label,action)=>{const b=document.createElement('button');b.type='button';setIconButton(b,icon,label);b.onclick=action;actions.append(b)};
 btn('save','Save tags',()=>{const left=input.value.trim();if(left)put(left);d.close();onSave(draft)});
 btn('cancel','Cancel tags',()=>d.close());
 const more=document.createElement('p');more.className='muted recipe-tag-note';more.textContent=note;more.hidden=!note;d.panel.append(have,more,input,list,actions);paint();fitOneTimeMealViewport(d.overlay,d.panel);input.focus({preventScroll:true});
}

// One deadline-based timer, independent of cooking progress and scheduled occurrences.
const COOKING_TIMERS_KEY='mealRotationCookingTimersV1',COOKING_TIMER_LIMIT=6,COOKING_TIMER_KEY='mealRotationCookingTimerV1',COOKING_TIMER_MAX=30*24*60*60*1000,COOKING_TIMER_ALARM_MS=6000;
// Multiple timers: cookingTimers holds every timer; cookingTimer is the most urgent one (kept for older call sites).
let cookingTimers=[],cookingTimer=null,cookingTimerInterval=null,cookingTimerAudio=null,cookingTimerStarting=false,cookingTimerDismissDialog=null,cookingTimerSound=null;
function recipeCookingDurations(text){
 const source=String(text||'').replace(/\u00a0/g,' '),found=[];
 const numbers='(?:\\d+(?:\\s+\\d+\\/\\d+|[.,]\\d+|[½¼¾])?|\\d+\\/\\d+|[½¼¾]|one and a half|(?:twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety)(?:[ -](?:one|two|three|four|five|six|seven|eight|nine))?|half(?: an?)?|quarter(?: of an?)?|an?|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen)';
 // Written numbers need a boundary before the unit: 'as' is not 'a' + 's'.
 const pattern=new RegExp('(?:(?<![\\w./:])|(?<=[hms])(?=\\d))('+numbers+')(?:\\s*(?:–|—|-|to)\\s*('+numbers+'))?\\s*-?\\s*(?<![a-z])(hours?|hrs?|h|minutes?|mins?|min|m|seconds?|secs?|sec|s)(?![a-z])','gi');
 const words={a:1,an:1,one:1,two:2,three:3,four:4,five:5,six:6,seven:7,eight:8,nine:9,ten:10,eleven:11,twelve:12,thirteen:13,fourteen:14,fifteen:15,sixteen:16,seventeen:17,eighteen:18,nineteen:19,twenty:20,thirty:30,forty:40,fifty:50,sixty:60,seventy:70,eighty:80,ninety:90,'one and a half':1.5};
 const value=raw=>{let s=raw.toLowerCase().trim();if(s.startsWith('half'))return .5;if(s.startsWith('quarter'))return .25;if(s in words)return words[s];const compound=s.split(/[ -]/);if(compound.length===2&&compound.every(w=>w in words))return words[compound[0]]+words[compound[1]];let extra=0;s=s.replace(/[½¼¾]/,c=>{extra={'½':.5,'¼':.25,'¾':.75}[c];return ''});const f=s.match(/^(?:(\d+)\s+)?(\d+)\/(\d+)$/);return (f?Number(f[1]||0)+Number(f[2])/Number(f[3]):Number(s.replace(',','.')))+extra};
 for(const match of source.matchAll(pattern)){
  if(source[match.index-1]==='-')continue;
  // A spaced 'm' can mean metres. Accept it only with a clear timing/cooking cue.
  if(match[3].toLowerCase()==='m'&&/\s+m$/i.test(match[0])&&!/\b(cook|bake|simmer|rest|wait|roast|boil|steam|fry|chill|marinat\w*|for|every)\b/i.test(source.slice(Math.max(0,match.index-35),match.index)))continue;
  const factor=/^h/i.test(match[3])?3600000:/^m/i.test(match[3])?60000:1000;
  /* v950: '1-1/2 hours' is one and a half hours, not a range from 1 to 1/2 */
  const one=value(match[1]),two=match[2]?value(match[2]):one,mixed=/^\d+$/.test(match[1])&&/^(?:\d+\/\d+|[½¼¾])$/.test(match[2]||'')&&two<1&&/^\d+-\S/.test(match[0]);
  const ms=Math.round((mixed?one+two:Math.min(one,two))*factor),high=mixed?ms:Math.round(Math.max(one,two)*factor),maxMs=high<=COOKING_TIMER_MAX?high:ms;
  if(!Number.isFinite(ms)||ms<1000||ms>COOKING_TIMER_MAX)continue;
  const part={ms,maxMs,factor,label:match[0],start:match.index,end:match.index+match[0].length};
  const previous=found[found.length-1],between=previous?source.slice(previous.end,part.start):'';
  if(previous&&/^\s*(?:–|—|-|to)\s*$/i.test(between)){const top=Math.max(previous.maxMs,part.maxMs);previous.ms=Math.min(previous.ms,part.ms);previous.maxMs=top;previous.end=part.end;previous.label=source.slice(previous.start,part.end)}
  else if(previous&&part.factor<previous.factor&&(/^[\s,]*(?:and\s*)?$/i.test(between)||(/^\.\s*$/.test(between)&&/\b(?:hrs?|h|mins?|m|secs?|s)$/i.test(previous.label)))&&previous.ms+part.ms<=COOKING_TIMER_MAX){previous.ms+=part.ms;previous.maxMs=Math.min(COOKING_TIMER_MAX,previous.maxMs+part.maxMs);previous.factor=part.factor;previous.end=part.end;previous.label=source.slice(previous.start,part.end)}
  else found.push(part);
 }
 return found;
}
function validCookingTimer(t){if(!t||t.version!==1||typeof t.id!=='string'||!['running','paused','complete'].includes(t.status)||typeof t.recipeId!=='string'||typeof t.recipeName!=='string'||typeof t.stepToken!=='string'||typeof t.stepText!=='string')return false;if(t.status==='running'&&(!Number.isFinite(t.deadline)||t.deadline>Date.now()+COOKING_TIMER_MAX))return false;if(t.status==='paused'&&(!Number.isFinite(t.remaining)||t.remaining<=0||t.remaining>COOKING_TIMER_MAX))return false;return true}
function readCookingTimer(){try{const t=JSON.parse(localStorage.getItem(COOKING_TIMER_KEY)||'null');return validCookingTimer(t)?t:null}catch(e){return null}}
// The list key is the source of truth; an older single-timer record (or backup) becomes a one-item list.
function readStoredCookingTimers(){
 try{const raw=localStorage.getItem(COOKING_TIMERS_KEY);if(raw!==null){const v=JSON.parse(raw);if(v&&v.version===1&&Array.isArray(v.timers)){const seen=new Set();return v.timers.filter(t=>validCookingTimer(t)&&!seen.has(t.id)&&seen.add(t.id)).slice(0,COOKING_TIMER_LIMIT)}}}catch(e){}
 const legacy=readCookingTimer();return legacy?[legacy]:[];
}
function cookingTimerUrgency(t){return t.status==='complete'?[0,t.completedAt||0]:t.status==='running'?[1,t.deadline]:[2,t.remaining]}
function primaryCookingTimer(list){return [...list].sort((a,b)=>{const x=cookingTimerUrgency(a),y=cookingTimerUrgency(b);return x[0]-y[0]||x[1]-y[1]})[0]||null}
function writeStoredCookingTimers(list){
 // The single-timer key mirrors the most urgent timer so older backups/versions still see one.
 if(list.length)localStorage.setItem(COOKING_TIMERS_KEY,JSON.stringify({version:1,timers:list}));else localStorage.removeItem(COOKING_TIMERS_KEY);
 const primary=primaryCookingTimer(list);if(primary)localStorage.setItem(COOKING_TIMER_KEY,JSON.stringify(primary));else localStorage.removeItem(COOKING_TIMER_KEY);
}
function loadCookingTimers(){cookingTimers=readStoredCookingTimers();cookingTimer=primaryCookingTimer(cookingTimers)}
function saveCookingTimer(){cookingTimer=primaryCookingTimer(cookingTimers);try{writeStoredCookingTimers(cookingTimers)}catch(e){/* In-memory timers still work when storage is unavailable. */}}
function updateCookingTimerRecord(next){cookingTimers=cookingTimers.map(t=>t.id===next.id?next:t);saveCookingTimer()}
function findCookingTimer(id){return id==null?cookingTimer:cookingTimers.find(t=>t.id===id)||null}
function cookingTimerRemaining(timer=cookingTimer){return !timer||timer.status==='complete'?0:timer.status==='paused'?timer.remaining:Math.max(0,timer.deadline-Date.now())}
function cookingTimerClock(ms){const s=Math.ceil(ms/1000),h=Math.floor(s/3600),m=Math.floor(s/60)%60;return h?h+':'+String(m).padStart(2,'0')+':'+String(s%60).padStart(2,'0'):m+':'+String(s%60).padStart(2,'0')}
function prepareCookingTimerAudio(){try{const Audio=window.AudioContext||window.webkitAudioContext;if(Audio){cookingTimerAudio||=new Audio();cookingTimerAudio.resume()?.catch(()=>{})}}catch(e){}}
function stopCookingTimerSound(kind=null){
 const sound=cookingTimerSound;if(!sound||kind&&sound.kind!==kind)return;
 cookingTimerSound=null;clearTimeout(sound.timeout);cookingTimerAudio?.removeEventListener?.('statechange',sound.stateChange);
 try{sound.gain.gain.setValueAtTime(0,cookingTimerAudio.currentTime)}catch(e){}
 try{sound.source.stop()}catch(e){}
 try{sound.source.disconnect();sound.gain.disconnect()}catch(e){}
 updateCookingTimerSoundControls();
}
function cookingTimerAlarmBuffer(ctx){
 // A bounded, alternating three-pulse tone is more noticeable than the old chime.
 const rate=ctx.sampleRate,buffer=ctx.createBuffer(1,Math.ceil(rate*2),rate),data=buffer.getChannelData(0);
 for(let i=0;i<data.length;i++){const time=i/rate,pulse=Math.floor(time/.32),within=time-pulse*.32;if(pulse>2||within>=.22)continue;const envelope=Math.min(1,within/.012,(.22-within)/.025),phase=2*Math.PI*(pulse===1?1100:880)*within;data[i]=.4*envelope*(.8*Math.sin(phase)+.2*Math.sin(phase*3))}
 return buffer;
}
function startCookingTimerSound(kind,timerId=null,endsAt=null){
 if(cookingTimerSound?.kind===kind&&cookingTimerSound.timerId===timerId)return;
 stopCookingTimerSound();if(kind==='test')prepareCookingTimerAudio();
 try{const ctx=cookingTimerAudio,stopAt=Math.min(endsAt||Infinity,Date.now()+(kind==='test'?3000:COOKING_TIMER_ALARM_MS)),duration=(stopAt-Date.now())/1000;
  if(!ctx||document.hidden||duration<=0||kind==='alarm'&&ctx.state!=='running')return;
  const source=ctx.createBufferSource(),gain=ctx.createGain();source.buffer=cookingTimerAlarmBuffer(ctx);source.loop=true;gain.gain.setValueAtTime(recipeViewPrefs.timerAlarmVolume,ctx.currentTime);source.connect(gain);gain.connect(ctx.destination);
  const sound={kind,timerId,source,gain,stopAt,timeout:null};cookingTimerSound=sound;
  sound.stateChange=()=>{if(cookingTimerSound===sound&&(Date.now()>=stopAt||kind==='alarm'&&ctx.state!=='running'))stopCookingTimerSound(kind)};ctx.addEventListener?.('statechange',sound.stateChange);
  source.onended=()=>{if(cookingTimerSound===sound){cookingTimerSound=null;clearTimeout(sound.timeout);ctx.removeEventListener?.('statechange',sound.stateChange);try{source.disconnect();gain.disconnect()}catch(e){}updateCookingTimerSoundControls()}};
  // Audio-renderer duration bounds playback even if JavaScript timers are delayed.
  source.start(0,0,duration);sound.timeout=setTimeout(()=>{if(cookingTimerSound===sound)stopCookingTimerSound(kind)},Math.max(0,stopAt-Date.now()));
 }catch(e){stopCookingTimerSound()}
 updateCookingTimerSoundControls();
}
function syncCookingTimerAlarm(){
 const sound=cookingTimerSound;
 if(sound?.kind==='alarm'&&(findCookingTimer(sound.timerId)?.status!=='complete'||document.hidden||Date.now()>=sound.stopAt||cookingTimerAudio?.state!=='running'))stopCookingTimerSound('alarm');
 updateCookingTimerSoundControls();
}
function updateCookingTimerSoundControls(){
 const settings=recipeViewer?.cookingSettings;if(!settings)return;
 const notify=settings.querySelector('.recipe-timer-notifications');if(notify)notify.hidden=!(cookingTimer&&cookingTimer.status!=='complete'&&typeof window.Notification==='function'&&Notification.permission==='default'&&typeof Notification.requestPermission==='function');
 const preview=settings.querySelector('.recipe-timer-test-sound');if(preview){const testing=cookingTimerSound?.kind==='test';setRecipeToolbarIcon(preview,testing?'stop':'sound',testing?'Stop test sound':'Test alarm sound');preview.disabled=cookingTimer?.status==='complete';if(preview.disabled)preview.title='Dismiss the finished timer before testing the sound'}
 const slider=settings.querySelector('[data-timer-alarm-volume]'),output=settings.querySelector('.recipe-timer-volume-output');if(slider){slider.value=String(Math.round(recipeViewPrefs.timerAlarmVolume*100));slider.setAttribute('aria-valuetext',slider.value+'%');output.textContent=slider.value+'%'}
}
function setCookingTimerAlarmVolume(value){
 const percent=Math.max(0,Math.min(100,Number(value)));if(!Number.isFinite(percent))return;
 recipeViewPrefs.timerAlarmVolume=percent/100;saveRecipeViewPrefs();
 try{cookingTimerSound?.gain.gain.setValueAtTime(recipeViewPrefs.timerAlarmVolume,cookingTimerAudio.currentTime)}catch(e){}
 updateCookingTimerSoundControls();
}
function buildCookingTimerVolumeControl(settings){
 const row=document.createElement('div');row.className='recipe-timer-volume';
 const label=document.createElement('label');label.htmlFor='recipeTimerAlarmVolume';label.textContent='Timer alarm volume';
 const output=document.createElement('output');output.className='recipe-timer-volume-output';output.htmlFor='recipeTimerAlarmVolume';output.textContent=Math.round(recipeViewPrefs.timerAlarmVolume*100)+'%';
 const slider=document.createElement('input');slider.type='range';slider.id='recipeTimerAlarmVolume';slider.min='0';slider.max='100';slider.step='1';slider.dataset.timerAlarmVolume='';slider.value=String(Math.round(recipeViewPrefs.timerAlarmVolume*100));slider.setAttribute('aria-valuetext',slider.value+'%');slider.oninput=()=>setCookingTimerAlarmVolume(slider.value);
 const preview=document.createElement('button');preview.type='button';preview.className='recipe-timer-icon recipe-timer-test-sound';setRecipeToolbarIcon(preview,'sound','Test alarm sound');preview.onclick=()=>{if(cookingTimer?.status==='complete')return;if(cookingTimerSound?.kind==='test')stopCookingTimerSound('test');else startCookingTimerSound('test')};
 row.append(label,output,slider,preview);settings.append(row);
 const notify=document.createElement('button');notify.type='button';notify.className='recipe-timer-icon recipe-timer-notifications';setRecipeToolbarIcon(notify,'bell','Enable timer notifications');notify.hidden=true;notify.onclick=async()=>{try{await Notification.requestPermission()}catch(e){}syncCookingTimer()};settings.append(notify);
}

async function alertCookingTimer(timer){
 try{if(typeof window.Notification!=='function'||Notification.permission!=='granted')return;const options={body:timer.recipeName+' — '+timer.stepText,tag:'meal-rotation-cooking-timer-'+timer.id};const registration=await navigator.serviceWorker?.getRegistration?.();if(registration?.showNotification)await registration.showNotification('Cooking timer finished',options);else new Notification('Cooking timer finished',options)}catch(e){/* Mobile browsers may refuse notifications or audio. The finished state remains visible. */}
}
// A completion is handled once. Audio is only attempted while visible and within
// the original five-second deadline window; returning to the app never replays it.
const cookingTimerObservedIds=new Set(),cookingTimerAudibleIds=new Set();let cookingTimerCompletionDialog=null,cookingTimerCompletionFrame=null;
function suspendCookingTimerAlert(){cookingTimerAudibleIds.clear();stopCookingTimerSound()}
function closeCookingTimerCompletion(){
 const dialog=cookingTimerCompletionDialog;if(!dialog)return;cookingTimerCompletionDialog=null;dialog.cover.remove();
 for(const [el,was]of dialog.inert)if(el.isConnected)el.inert=was;
 if(dialog.focus?.isConnected)dialog.focus.focus({preventScroll:true});
}
function requestCookingTimerCompletion(){
 const finished=cookingTimers.filter(t=>t.status==='complete').sort((a,b)=>(a.completedAt||0)-(b.completedAt||0))[0]||null;
 if(cookingTimerCompletionDialog&&(!finished||cookingTimerCompletionDialog.id!==finished.id))closeCookingTimerCompletion();
 if(document.hidden||!finished||cookingTimerCompletionFrame!==null)return;
 cookingTimerCompletionFrame=requestAnimationFrame(()=>{cookingTimerCompletionFrame=null;const timer=cookingTimers.filter(t=>t.status==='complete').sort((a,b)=>(a.completedAt||0)-(b.completedAt||0))[0];if(document.hidden||!timer)return;
  if(cookingTimerCompletionDialog){const dialog=cookingTimerCompletionDialog;for(const el of document.body.children)if(el!==dialog.cover){if(!dialog.inert.some(([prior])=>prior===el))dialog.inert.push([el,el.inert]);el.inert=true}dialog.cover.inert=false;dialog.cover.querySelector('button')?.focus({preventScroll:true});return}
  cookingTimerDismissDialog?.();recipeViewer?.openRecipesDialog?.();closeCookingTimerControls();
  const cover=document.createElement('div');cover.id='cookingTimerCompletion';cover.className='recipe-timer-dialog';cover.setAttribute('role','alertdialog');cover.setAttribute('aria-modal','true');cover.setAttribute('aria-labelledby','cookingTimerCompletionTitle');cover.setAttribute('aria-describedby','cookingTimerCompletionRecipe');
  const panel=document.createElement('div'),title=document.createElement('strong');title.id='cookingTimerCompletionTitle';title.textContent="Time's Up!";
  const name=document.createElement('p');name.id='cookingTimerCompletionRecipe';name.textContent=(meals.find(m=>String(m.id)===String(timer.recipeId))?.name||timer.recipeName)+(cookingTimers.length>1&&timer.stepNumber?' · '+timer.stepNumber:'');
  const acknowledge=document.createElement('button');acknowledge.type='button';acknowledge.className='recipe-timer-icon';setRecipeToolbarIcon(acknowledge,'save','Acknowledge completed timer');acknowledge.onclick=()=>cancelCookingTimer(timer.id);panel.append(title,name,acknowledge);cover.append(panel);
  const focus=document.activeElement,inert=[...document.body.children].map(el=>[el,el.inert]);for(const [el]of inert)el.inert=true;
  cookingTimerCompletionDialog={cover,inert,focus,id:timer.id};document.body.append(cover);acknowledge.focus({preventScroll:true});
  cover.onkeydown=e=>{if(e.key==='Escape'||e.key==='Tab'){e.preventDefault();e.stopPropagation();acknowledge.focus({preventScroll:true})}};
  cover.addEventListener('wheel',e=>e.preventDefault(),{passive:false});cover.addEventListener('touchmove',e=>e.preventDefault(),{passive:false});
 });
}
function syncCookingTimer(){
 const now=Date.now();let changed=false;
 cookingTimers=cookingTimers.map(timer=>{
  if(timer.status==='running'&&cookingTimerRemaining(timer)>0){cookingTimerObservedIds.add(timer.id);if(!document.hidden)cookingTimerAudibleIds.add(timer.id);return timer}
  if(timer.status==='running'){
   const endsAt=timer.deadline+COOKING_TIMER_ALARM_MS,audible=cookingTimerAudibleIds.has(timer.id)&&!document.hidden&&now<endsAt,done={...timer,status:'complete',remaining:0,completedAt:timer.deadline,alertHandled:true};changed=true;
   if(!timer.alertHandled&&cookingTimerObservedIds.has(timer.id))alertCookingTimer(done);
   if(!timer.alertHandled&&audible)startCookingTimerSound('alarm',timer.id,endsAt);
   return done;
  }
  if(timer.status==='complete'&&!timer.alertHandled){changed=true;return {...timer,alertHandled:true}}
  return timer;
 });
 if(changed)saveCookingTimer();else cookingTimer=primaryCookingTimer(cookingTimers);
 if(cookingTimers.some(t=>t.status==='running')){if(!cookingTimerInterval)cookingTimerInterval=setInterval(syncCookingTimer,500)}else{clearInterval(cookingTimerInterval);cookingTimerInterval=null}
 syncCookingTimerAlarm();renderCookingTimer();requestCookingTimerCompletion();
}
function cancelCookingTimer(id=cookingTimer?.id){if(cookingTimerSound?.timerId===id||!cookingTimers.length)stopCookingTimerSound();cookingTimers=cookingTimers.filter(t=>t.id!==id);recipeViewer?.hiddenTimerIds?.delete(id);saveCookingTimer();syncCookingTimer()}
function pauseCookingTimer(id=cookingTimer?.id){syncCookingTimer();const timer=findCookingTimer(id);if(timer?.status!=='running')return;updateCookingTimerRecord({...timer,status:'paused',remaining:cookingTimerRemaining(timer)});syncCookingTimer()}
function resumeCookingTimer(id=cookingTimer?.id){const timer=findCookingTimer(id);if(timer?.status!=='paused')return;prepareCookingTimerAudio();updateCookingTimerRecord({...timer,status:'running',deadline:Date.now()+timer.remaining});syncCookingTimer()}
function cookingTimerDialog(title,choices,compact=false){return new Promise(resolve=>{
 const view=recipeViewer,shade=document.createElement('div');shade.className='recipe-timer-dialog'+(compact?' recipe-timer-confirm':'');shade.setAttribute('role','dialog');shade.setAttribute('aria-modal','true');shade.setAttribute('aria-label',title);
 const panel=document.createElement('div'),heading=document.createElement('strong');heading.textContent=title;panel.append(heading);const focused=document.activeElement,inert=[...document.body.children].map(el=>[el,el.inert]);inert.forEach(([el])=>el.inert=true);
 let settled=false;cookingTimerDismissDialog=()=>done(null);
 function done(value){if(settled)return;settled=true;cookingTimerDismissDialog=null;shade.remove();for(const [el,was]of inert)if(el.isConnected)el.inert=was;if(focused?.isConnected)focused.focus({preventScroll:true});resolve(recipeViewer===view?value:null)}
 const actions=document.createElement('div');if(compact){actions.className='recipe-timer-confirm-actions';panel.append(actions)}
 for(const choice of choices){const b=document.createElement('button');b.type='button';if(compact){b.className='recipe-timer-icon';setRecipeToolbarIcon(b,choice.value===true?'save':'close',choice.label)}else{b.className='smallbtn';b.textContent=choice.label}b.onclick=()=>done(choice.value);(compact?actions:panel).append(b)}
 const close=document.createElement('button');close.type='button';setRecipeToolbarIcon(close,'close','Cancel timer selection');close.className='recipe-timer-icon';close.onclick=()=>done(null);if(!compact)panel.append(close);shade.append(panel);document.body.append(shade);(compact?actions.lastElementChild:close).focus({preventScroll:true});shade.onclick=e=>{if(e.target===shade)done(null)};shade.onkeydown=e=>{if(e.key==='Escape'){e.preventDefault();done(null)}if(e.key==='Tab'){const buttons=[...panel.querySelectorAll('button')],first=buttons[0],last=buttons[buttons.length-1];if(e.shiftKey&&document.activeElement===first){e.preventDefault();last.focus()}else if(!e.shiftKey&&document.activeElement===last){e.preventDefault();first.focus()}}};
 })}
/* v950 (S5): the part of the step that a time belongs to, in the step's own words */
function cookingDurationWords(text,d,all=[d]){
 const t=String(text||'');
 const at=all.indexOf(d),prev=all[at-1],next=all[at+1],stop=/[.!?;:\n]\s+|,?\s+(?:and\s+)?then\s+/gi;
 let from=prev?prev.end:0,to=next?next.start:t.length;
 let before=t.slice(from,d.start),after=t.slice(d.end,to),cut=0;
 for(const m of before.matchAll(stop))cut=m.index+m[0].length;
 if(cut)before=before.slice(cut);else if(prev){const join=before.match(/^.*?(?:,\s*(?:and\s+|or\s+)?|\s(?:and|or)\s+)/i);if(join)before=before.slice(join[0].length)}
 const end=after.search(/[.!?;\n](?:\s|$)|,?\s+(?:and\s+)?then\s/i);
 if(end>=0)after=after.slice(0,end);else if(next){const joins=[...after.matchAll(/,\s|\s(?:and|or)\s/gi)];if(joins.length)after=after.slice(0,joins.at(-1).index)}
 /* v951: the step's own words, time included (taking the time out left empty parentheses and cut-off sentences) */
 let words=(before+t.slice(d.start,d.end)+after).replace(/^[\s,]*(?:(?:and|or)\s+)?|[\s,]+$/gi,'').replace(/^\d+[.)]\s+/,'').replace(/\s+/g,' ');
 if(words.split('(').length!==words.split(')').length)words=words.replace(/[()]/g,'').trim();/* a sentence cut inside parentheses */
 return words?words.charAt(0).toUpperCase()+words.slice(1):'';
}
function cookingDurationLabel(ms){const s=Math.round(ms/1000),parts=[[Math.floor(s/3600),'hr'],[Math.floor(s%3600/60),'min'],[s%60,'sec']];return parts.filter(p=>p[0]).map(p=>p.join(' ')).join(' ')}
/* v950 (S5): the app's own bottom sheet (Back, the X, a drag or a tap outside cancels), like the other menus */
function chooseCookingDuration(text,durations){return new Promise(resolve=>{
 const view=recipeViewer,dialog=compactMealDialog('Start a timer','Choose cooking duration',{sheet:true});dialog.box.classList.add('meal-options-compact','cooking-duration-sheet');
 dialog.box.querySelector('h3,strong')?.classList.add('meal-options-recipe-title');dialog.box.querySelector('button')?.setAttribute('aria-label','Cancel timer selection');
 let settled=false;const done=value=>{if(settled)return;settled=true;closed.disconnect();cookingTimerDismissDialog=null;resolve(recipeViewer===view?value:null)};
 const closed=new MutationObserver(()=>{if(!dialog.box.isConnected)done(null)});closed.observe(dialog.shade,{childList:true});cookingTimerDismissDialog=()=>{dialog.close();done(null)};
 /* v951 (her notes 2026-12-24 11:10 AM): every time is a small button, a single one too; a range has one for each end. Tapping the words of a single time starts it as well */
 durations.forEach(d=>{const words=cookingDurationWords(text,d,durations),row=document.createElement('div'),lines=document.createElement('span'),ends=document.createElement('span'),note=document.createElement('span');
  setRecipeToolbarIcon(row,'timer',words);row.title='';row.setAttribute('role','group');row.className='more-option-row';lines.className='more-option-text';ends.className='cooking-duration-ends';note.className='more-option-note';note.textContent=words;
  const times=d.maxMs>d.ms?[d.ms,d.maxMs]:[d.ms],start=ms=>dialog.run(()=>done({...d,ms}));
  for(const ms of times){const b=document.createElement('button');b.type='button';b.className='cooking-duration-end';b.textContent=cookingDurationLabel(ms);b.setAttribute('aria-label','Start timer: '+b.textContent+', '+words);b.onclick=()=>start(ms);ends.append(b)}
  if(times.length===1)note.onclick=()=>start(d.ms);
  lines.append(ends,note);row.append(lines);dialog.box.append(row)});
 centerMoreRows(dialog.box);
 })}
async function startRecipeCookingTimer(meal,item,durations,stepNumber){
 if(cookingTimerStarting||!recipeViewer||recipeViewer.mealId!==String(meal.id))return;
 syncCookingTimer();const existing=cookingTimers.find(t=>String(t.recipeId)===String(meal.id)&&t.stepToken===item.token&&t.status!=='complete');if(existing){recipeViewer.hiddenTimerIds?.delete(existing.id);renderCookingTimer();return}
 cookingTimerStarting=true;prepareCookingTimerAudio();const view=recipeViewer;
 try{
  let duration=durations[0];
  if(durations.length>1||duration.maxMs>duration.ms){duration=await chooseCookingDuration(item.text,durations);if(!duration)return}
  if(recipeViewer!==view)return;
  syncCookingTimer();if(cookingTimers.length>=COOKING_TIMER_LIMIT){await showAppMessage('Up to '+COOKING_TIMER_LIMIT+' timers can run at once. Delete one to start another.');return}
  const timer={version:1,id:Date.now().toString(36)+'-'+Math.random().toString(36).slice(2),recipeId:String(meal.id),recipeName:meal.name||'Recipe',stepToken:item.token,stepText:item.text,stepNumber,context:view.context?{...view.context}:null,status:'running',deadline:Date.now()+duration.ms,remaining:duration.ms};cookingTimers=[...cookingTimers,timer];saveCookingTimer();syncCookingTimer();
 }finally{cookingTimerStarting=false}
}
// The timer dropdown closes on any tap outside it (or its chip) and on any scroll.
function watchTimerDropdown(view){
 view.timerDropdownWatch?.abort();const watch=new AbortController();view.timerDropdownWatch=watch;
 const close=()=>{watch.abort();if(view.timerDropdownOpen){view.timerDropdownOpen=false;renderCookingTimer()}};
 setTimeout(()=>{if(watch.signal.aborted)return;
  document.addEventListener('pointerdown',e=>{if(!e.target.closest?.('.recipe-timer-dropdown,.recipe-timer-more'))close()},{capture:true,signal:watch.signal});
  document.addEventListener('scroll',e=>{if(!e.target.closest?.('.recipe-timer-dropdown'))close()},{capture:true,passive:true,signal:watch.signal});
 },0);
}
function addRecipeCookingTimer(li,meal,item,stepNumber){
 const durations=recipeCookingDurations(item.text);if(!durations.length)return;
 li.classList.add('recipe-timed-step');const b=document.createElement('button');b.type='button';b.className='recipe-timer-icon recipe-step-timer';setRecipeToolbarIcon(b,'timer',durations.length===1&&!(durations[0].maxMs>durations[0].ms)?'Start timer: '+durations[0].label:'Choose timer duration');
 for(const event of ['pointerdown','pointerup','touchstart','touchend','dblclick'])b.addEventListener(event,e=>e.stopPropagation());
 b.onclick=e=>{e.preventDefault();e.stopPropagation();startRecipeCookingTimer(meal,item,durations,stepNumber)};li.append(b);
}
// List indicators consume the one existing timer record; names bind by stable recipe ID.
let cookingTimerControlsDialog=null;
function bindRecipeTimerName(name,meal,showFavorite=true){name.dataset.recipeTimerName=String(meal.id);updateRecipeTimerName(name);bindRecipePersonalName(name,meal,showFavorite)}
function updateRecipeTimerName(name){
 const mine=cookingTimers.filter(t=>String(t.recipeId)===name.dataset.recipeTimerName),timer=primaryCookingTimer(mine),timing=timer?null:recipeTimingOf(meals.find(m=>String(m.id)===name.dataset.recipeTimerName)),active=!!timer||!!timing;
 let wrap=name.parentElement?.classList.contains('recipe-name-with-timer')?name.parentElement:null;
 if(!active){if(wrap){wrap.replaceWith(name)}return}
 if(!wrap){wrap=document.createElement('span');wrap.className='recipe-name-with-timer';name.replaceWith(wrap);wrap.append(name);const icon=document.createElement('button');icon.type='button';icon.className='recipe-list-timer';
  for(const event of ['pointerdown','pointerup','touchstart','touchend','dblclick'])icon.addEventListener(event,e=>e.stopPropagation());
  icon.onclick=e=>{e.preventDefault();e.stopPropagation();if(cookingTimers.some(t=>String(t.recipeId)===name.dataset.recipeTimerName))openCookingTimerControls(name.dataset.recipeTimerName);else{/* O54 */const meal=meals.find(m=>String(m.id)===name.dataset.recipeTimerName);const timing=recipeTimingOf(meal);if(timing)openSavedMealRecipe(meal,definiteRecipeContext(timing.context))}};wrap.append(icon)}
 const icon=wrap.querySelector('.recipe-list-timer'),label=timing?'Timing this recipe: '+(meals.find(m=>String(m.id)===name.dataset.recipeTimerName)?.name||'Recipe'):(timer.status==='complete'?'Finished':timer.status==='paused'?'Paused':'Running')+' timer'+(mine.length>1?'s ('+mine.length+')':'')+': '+(meals.find(m=>String(m.id)===String(timer.recipeId))?.name||timer.recipeName);
 if(icon.getAttribute('aria-label')!==label)setRecipeToolbarIcon(icon,'timer',label);
 icon.dataset.timerStatus=timing?'timing':timer.status;
}
function refreshRecipeTimerIndicators(){document.querySelectorAll('#list [data-recipe-timer-name]').forEach(updateRecipeTimerName)}
function closeCookingTimerControls(){
 const dialog=cookingTimerControlsDialog;if(!dialog)return;cookingTimerControlsDialog=null;window.removeEventListener('popstate',closeCookingTimerControls);dialog.cover.remove();
 for(const [el,was]of dialog.inert)if(el.isConnected)el.inert=was;
 if(dialog.focus?.isConnected)dialog.focus.focus({preventScroll:true});else [...document.querySelectorAll('#list [data-recipe-timer-name]')].find(el=>el.dataset.recipeTimerName===dialog.recipeId)?.focus({preventScroll:true});
}
function openCookingTimerControls(recipeId=null){
 if(!cookingTimers.length||cookingTimerControlsDialog)return;
 const cover=document.createElement('div');cover.id='cookingTimerControlsDialog';cover.className='recipe-timer-dialog';cover.setAttribute('role','dialog');cover.setAttribute('aria-modal','true');cover.setAttribute('aria-label','Cooking timer');
 const panel=document.createElement('div');
 const focus=document.activeElement,inert=[...document.body.children].map(el=>[el,el.inert]);inert.forEach(([el])=>el.inert=true);
 cookingTimerControlsDialog={cover,panel,focus,inert,recipeId:String(recipeId??cookingTimer.recipeId)};cover.append(panel);document.body.append(cover);
 cover.onclick=e=>{if(e.target===cover)closeCookingTimerControls()};cover.onkeydown=e=>{if(e.key==='Escape'){e.preventDefault();closeCookingTimerControls()}if(e.key==='Tab'){const buttons=[...cover.querySelectorAll('button:not([disabled])')],first=buttons[0],last=buttons.at(-1);if(e.shiftKey&&document.activeElement===first){e.preventDefault();last?.focus()}else if(!e.shiftKey&&document.activeElement===last){e.preventDefault();first?.focus()}}};
 window.addEventListener('popstate',closeCookingTimerControls);syncCookingTimer();panel.querySelector('button:not([disabled])')?.focus({preventScroll:true});
}

function showRecipeCookingTimer(){if(!recipeViewer)return;recipeViewer.hiddenTimerIds=new Set();renderCookingTimer()}
function hideRecipeCookingTimer(id=cookingTimer?.id){if(!recipeViewer||id==null)return;(recipeViewer.hiddenTimerIds||=new Set()).add(id);renderCookingTimer()}
function updateRecipeTimerReopenControl(){
 const view=recipeViewer,actions=view?.cover.querySelector('.recipe-title-actions');if(!actions)return;
 let button=actions.querySelector('.recipe-timer-reopen');
 if(!cookingTimers.some(t=>view.hiddenTimerIds?.has(t.id))){button?.remove();return}
 if(!button){button=document.createElement('button');button.type='button';button.className='recipe-header-icon recipe-timer-reopen';setRecipeToolbarIcon(button,'timer','Show timer');button.onclick=showRecipeCookingTimer;actions.prepend(button)}
}
// Every timer reads "Recipe · step" when more than one is running, so labels never depend on which recipe is open.
function cookingTimerLabel(timer){return (meals.find(m=>String(m.id)===String(timer.recipeId))?.name||timer.recipeName)+(timer.stepNumber?' · '+timer.stepNumber:'')}
function cookingTimersByUrgency(list){return [...list].sort((a,b)=>{const x=cookingTimerUrgency(a),y=cookingTimerUrgency(b);return x[0]-y[0]||x[1]-y[1]})}
function renderCookingTimerSurface(bar,hide,timers=cookingTimers,viewMealId=null){
 const wanted=new Set(timers.map(t=>t.id+':'+t.status)),labelled=cookingTimers.length>1;
 for(const strip of [...bar.querySelectorAll(':scope>.recipe-timer-strip')])if(!wanted.has(strip.dataset.timerState)||strip.classList.contains('recipe-timer-labelled')!==labelled)strip.remove();
 let previous=null;
 for(const timer of timers){
  const key=timer.id+':'+timer.status;let strip=[...bar.querySelectorAll(':scope>.recipe-timer-strip')].find(el=>el.dataset.timerState===key);
  if(!strip){
   strip=document.createElement('div');strip.className='recipe-timer-strip';strip.dataset.timerState=key;strip.dataset.timerId=timer.id;
   if(labelled){strip.classList.add('recipe-timer-labelled');const label=document.createElement('span');label.className='recipe-timer-label';const nm=document.createElement('span');nm.className='recipe-timer-label-name';nm.textContent=meals.find(m=>String(m.id)===String(timer.recipeId))?.name||timer.recipeName;label.append(nm);if(timer.stepNumber){const st=document.createElement('span');st.className='recipe-timer-label-step';st.textContent='\u00a0· '+timer.stepNumber;label.append(st)}strip.append(label)}
   // Time first so every clock lines up on the left; the recipe · step label sits beneath it.
   const main=document.createElement('div');main.className='recipe-timer-main';const readout=document.createElement('div');readout.className='recipe-timer-readout';readout.setAttribute('role','timer');readout.setAttribute('aria-live','off');main.append(readout);if(labelled)main.append(strip.querySelector(':scope>.recipe-timer-label'));strip.append(main);
   const controls=document.createElement('div');controls.className='recipe-timer-controls';
   const control=(kind,label,action,disabled=false)=>{const b=document.createElement('button');b.type='button';b.className='recipe-timer-icon';setRecipeToolbarIcon(b,kind,label);b.disabled=disabled;b.onclick=action;controls.append(b)};
   const complete=timer.status==='complete',paused=timer.status==='paused',suffix=labelled?' ('+cookingTimerLabel(timer,viewMealId)+')':'';
   control(paused||complete?'play':'pause',(complete?'Timer finished':paused?'Resume timer':'Pause timer')+suffix,()=>paused?resumeCookingTimer(timer.id):pauseCookingTimer(timer.id),complete);
   control('delete','Delete timer'+suffix,()=>cancelCookingTimer(timer.id));
   strip.append(controls);
   if(complete){strip.classList.add('recipe-timer-finished');const notice=document.createElement('span');notice.className='recipe-timer-announcement';notice.setAttribute('role','status');notice.textContent='Cooking timer finished';strip.append(notice)}
  }
  if(previous?previous.nextElementSibling!==strip:false)previous.after(strip);else if(!strip.isConnected)bar.append(strip);previous=strip;
  const clock=cookingTimerClock(cookingTimerRemaining(timer)).padStart(5,'0'),readout=strip.querySelector('.recipe-timer-readout');readout.textContent=clock;readout.classList.toggle('recipe-timer-long',clock.length>5);readout.setAttribute('aria-label',(timer.status==='complete'?'Finished':timer.status==='paused'?'Paused':'Running')+' timer: '+clock);
 }
}
function renderCookingTimer(){
 refreshRecipeTimerIndicators();updateRecipeTimerReopenControl();
 const view=recipeViewer,bar=view?.cover.querySelector('.recipe-viewer-bar');
 if(bar){
  // One row (soonest first); the rest open in a dropdown from the "+N timers" chip.
  const sorted=cookingTimersByUrgency(cookingTimers),shown=sorted.slice(0,1),rest=sorted.slice(1);
  renderCookingTimerSurface(bar,()=>{},shown,view.mealId);
  let more=bar.querySelector('.recipe-timer-more'),drop=bar.querySelector(':scope>.recipe-timer-dropdown');
  if(rest.length){
   if(!more){more=document.createElement('button');more.type='button';more.className='recipe-timer-more';more.onclick=()=>{view.timerDropdownOpen=!view.timerDropdownOpen;renderCookingTimer();if(view.timerDropdownOpen)watchTimerDropdown(view)};}
   more.textContent='+'+rest.length;more.setAttribute('aria-label','+'+rest.length+' timer'+(rest.length===1?'':'s'));more.setAttribute('aria-expanded',String(!!view.timerDropdownOpen));(bar.querySelector(':scope>.recipe-timer-strip')||bar).append(more);
   bar.classList.toggle('recipe-timer-drop-open',!!view.timerDropdownOpen);if(view.timerDropdownOpen){if(!drop){drop=document.createElement('div');drop.className='recipe-timer-dropdown'}bar.append(drop);renderCookingTimerSurface(drop,()=>{},rest,view.mealId)}else drop?.remove();
  }else{more?.remove();drop?.remove();view.timerDropdownOpen=false;bar.classList.remove('recipe-timer-drop-open')}
 }
 if(cookingTimerControlsDialog){if(!cookingTimers.length)closeCookingTimerControls();else{const id=cookingTimerControlsDialog.recipeId;renderCookingTimerSurface(cookingTimerControlsDialog.panel,()=>closeCookingTimerControls(),cookingTimersByUrgency(cookingTimers),id)}}
}
loadCookingTimers();
window.addEventListener('focus',syncCookingTimer);window.addEventListener('pageshow',syncCookingTimer);document.addEventListener('visibilitychange',()=>{if(document.hidden)suspendCookingTimerAlert();else syncCookingTimer()});window.addEventListener('pagehide',suspendCookingTimerAlert);document.addEventListener('freeze',suspendCookingTimerAlert);
window.addEventListener('storage',e=>{if(e.key===null||e.key===COOKING_TIMERS_KEY||e.key===COOKING_TIMER_KEY&&localStorage.getItem(COOKING_TIMERS_KEY)===null){loadCookingTimers();syncCookingTimer()}});

/* O54 (her go 2026-12-30 3:55 PM Pacific): time a recipe whose prep or cook time is missing. An offer at the top of its page (Yes, Not now = a small timer icon for
   that recipe, Never = off for every recipe, back on in Settings > Display). Prep and cook are timed apart, for any number of recipes at once, and keep going when the
   recipe or the app closes, until Done. Nothing to do with the step timers above.
   {ask, later:{recipe key:1}, running:{recipe key:{id, context (the planned day it was opened from), parts, phase:'ready'|'prep'|'cook', at, held (ms so far, only while paused), prep (ms, once cooking starts)}},
   cook:{recipe key:1} (only its prep was timed, so an old total doesn't stand in for its cook time)} */
const RECIPE_TIMING_KEY='mealRotationRecipeTimingV1';let recipeTimingCache={raw:null,value:{ask:true,later:{},cook:{},running:{}}},recipeTimingTick=null;
function readRecipeTiming(){
 let raw=null;try{raw=localStorage.getItem(RECIPE_TIMING_KEY)}catch(e){}
 if(raw===recipeTimingCache.raw)return recipeTimingCache.value;
 const object=x=>x!==null&&typeof x==='object'&&!Array.isArray(x),value={ask:true,later:{},cook:{},running:{}};
 try{const v=JSON.parse(raw||'{}');value.ask=v?.ask!==false;if(object(v?.later))value.later=v.later;if(object(v?.cook))value.cook=v.cook;
  if(object(v?.running))for(const [key,t]of Object.entries(v.running))if(object(t)&&typeof t.id==='string'&&Array.isArray(t.parts)&&t.parts.length&&t.parts.every(p=>p==='prep'||p==='cook')&&(t.phase==='ready'||['prep','cook'].includes(t.phase)&&Number.isFinite(t.at)))value.running[key]=t}catch(e){}
 recipeTimingCache={raw,value};return value;
}
function changeRecipeTiming(change){
 const value=JSON.parse(JSON.stringify(readRecipeTiming()));change(value);const keys=new Set(meals.map(recipeTimingKey));for(const part of [value.later,value.cook,value.running])for(const key of Object.keys(part))if(!keys.has(key))delete part[key];
 const raw=JSON.stringify(value);try{localStorage.setItem(RECIPE_TIMING_KEY,raw);recipeTimingCache={raw,value}}catch(e){recipeTimingCache.value=value/* still works until the app closes */}
}
function recipeTimingKey(meal){return meal.linkGroup?'shared:'+meal.linkGroup:String(meal.id)}
function recipeTimingOf(meal){return meal?readRecipeTiming().running[recipeTimingKey(meal)]||null:null}
/* A saved prep and total already say how long it cooks. */
function recipeMissingTimes(meal){
 const known=v=>['string','number'].includes(typeof v)&&String(v).trim()!==''&&time(v)!=='—',prep=known(meal.prep);
 return [...(prep?[]:['prep']),...(known(meal.cook)||prep&&known(meal.total)&&!readRecipeTiming().cook[recipeTimingKey(meal)]?[]:['cook'])];
}
function recipeTimingSpent(timing){return Number.isFinite(timing.held)?timing.held:Math.max(0,Date.now()-timing.at)}
function recipeTimingClock(ms){const s=Math.max(0,Math.floor(ms/1000)),h=Math.floor(s/3600);return (h?h+':'+String(Math.floor(s/60)%60).padStart(2,'0'):String(Math.floor(s/60)))+':'+String(s%60).padStart(2,'0')}
function recipeTimingMinutes(ms){return Math.max(1,Math.round(ms/60000))}
function refreshRecipeTiming(){if(recipeViewer)renderRecipeViewer();refreshRecipeTimerIndicators()}
function recipeTimingButton(text,action,cls=''){const b=document.createElement('button');b.type='button';b.className='smallbtn '+cls;b.textContent=text;b.onclick=action;return b}
function renderRecipeTiming(view,meal){
 view.cover.querySelectorAll('.recipe-time-bar,.recipe-time-again').forEach(el=>el.remove());
 if(tourStaging)return;const key=recipeTimingKey(meal),state=readRecipeTiming(),timing=state.running[key];
 if(timing){renderRecipeTimeBar(view,meal,timing);return}
 if(!state.ask||view.linkEdit||!starsApply(meal)||viewingOtherVersion(meal)||meal.freezerOf)return;
 const missing=recipeMissingTimes(meal);if(!missing.length)return;
 if(state.later[key]){
  const again=cls=>{const b=document.createElement('button');b.type='button';b.className='recipe-time-again '+cls;setRecipeToolbarIcon(b,'timer','Time this recipe');b.onclick=()=>{changeRecipeTiming(s=>{delete s.later[key]});refreshRecipeTiming();view.cover.scrollTo({top:0,behavior:'smooth'})};return b};
  view.cover.querySelector('.recipe-collapsed-more')?.before(again('recipe-collapsed-more'));view.content.querySelector('.recipe-title-actions')?.prepend(again('recipe-header-icon'));return;
 }
 const offer=document.createElement('div'),text=document.createElement('p'),row=document.createElement('div');offer.className='recipe-time-offer';row.className='recipe-time-choices';
 text.textContent='No '+missing.join(' or ')+' time yet. Time it?';
 row.append(recipeTimingButton('Yes',()=>{changeRecipeTiming(s=>{s.running[key]={id:String(meal.id),context:view.context?{...view.context}:null,parts:missing,...(missing[0]==='prep'?{phase:'prep',at:Date.now()}:{phase:'ready'})}});refreshRecipeTiming()},'ai-primary'),
  recipeTimingButton('Not now',()=>{changeRecipeTiming(s=>{s.later[key]=1});refreshRecipeTiming()}),
  recipeTimingButton('Never',()=>{changeRecipeTiming(s=>{s.ask=false});refreshRecipeTiming();aiToast('Smorgas Board won’t offer this again. To turn it back on, go to Settings > Display > General.')}));
 offer.append(text,row);view.content.append(offer);
}
function renderRecipeTimeBar(view,meal,timing){
 const key=recipeTimingKey(meal),bar=document.createElement('div'),words=document.createElement('div'),label=document.createElement('span');bar.className='recipe-time-bar';words.className='recipe-time-words';label.className='recipe-time-label';words.append(label);bar.append(words);
 const cook=()=>{changeRecipeTiming(s=>{const t=s.running[key];if(!t)return;if(t.phase==='prep')t.prep=recipeTimingSpent(t);t.phase='cook';t.at=Date.now();delete t.held});refreshRecipeTiming()};
 if(timing.phase==='ready'){
  label.textContent='Tap when it starts cooking';const x=document.createElement('button');x.type='button';x.className='recipe-timer-icon';setRecipeToolbarIcon(x,'close','Don’t time it');x.onclick=()=>{changeRecipeTiming(s=>{delete s.running[key]});refreshRecipeTiming()};
  bar.append(recipeTimingButton('Start cooking',cook,'ai-primary'),x);
 }else{
  label.textContent=timing.phase==='prep'?'Prep':'Cook';const clock=document.createElement('span');const paused=Number.isFinite(timing.held),hold=document.createElement('button');clock.className='recipe-time-clock'+(paused?' is-paused':'');clock.recipeTiming=timing;clock.setAttribute('role','timer');clock.setAttribute('aria-live','off');words.append(clock);
  hold.type='button';hold.className='recipe-timer-icon recipe-time-hold';setRecipeToolbarIcon(hold,paused?'play':'pause',paused?'Resume timing':'Pause timing');bar.append(hold);
  hold.onclick=()=>{changeRecipeTiming(s=>{const t=s.running[key];if(!t)return;if(Number.isFinite(t.held)){t.at=Date.now()-t.held;delete t.held}else t.held=recipeTimingSpent(t)});refreshRecipeTiming()};
  if(timing.phase==='prep'&&timing.parts.includes('cook'))bar.append(recipeTimingButton('Start cooking',cook,'ai-primary'));
  bar.append(recipeTimingButton('Done',()=>finishRecipeTiming(meal),timing.phase==='prep'&&timing.parts.includes('cook')?'':'ai-primary'));
 }
 view.tabStrip.before(bar);tickRecipeTiming();if(!recipeTimingTick)recipeTimingTick=setInterval(tickRecipeTiming,500);
}
function tickRecipeTiming(){
 const clock=recipeViewer?.cover.querySelector('.recipe-time-clock');if(!clock){clearInterval(recipeTimingTick);recipeTimingTick=null;return}
 const text=recipeTimingClock(recipeTimingSpent(clock.recipeTiming));if(clock.textContent!==text){clock.textContent=text;clock.classList.toggle('is-long',text.length>5)}
}
function finishRecipeTiming(meal){
 const live=()=>meals.find(m=>String(m.id)===String(meal.id)),key=recipeTimingKey(meal),timing=recipeTimingOf(meal);if(!timing||timing.phase==='ready'||!live())return;
 const spent=recipeTimingSpent(timing),took={prep:timing.phase==='prep'?spent:timing.prep,cook:timing.phase==='cook'?spent:undefined},saved=v=>String(v??'').trim()===''?null:Number(v),known={prep:saved(meal.prep),cook:saved(meal.cook),total:saved(meal.total)};
 const d=compactMealDialog('How long it took','Save the times');d.shade.classList.add('recipe-time-dialog');d.box.querySelector('button').remove();/* its X sits beside the check and the trash */
 const name=document.createElement('p'),grid=document.createElement('div'),error=document.createElement('p'),fields={};name.className='recipe-time-name';name.textContent=meal.name||'Untitled meal';grid.className='recipe-time-fields';error.className='recipe-bulk-error';error.setAttribute('role','status');
 /* a plain number is minutes here: 5 means 5 minutes, not the 5 hours it would be in Edit recipe */
 const read=part=>{const text=fields[part].value.trim();return /^\d+$/.test(text)?Number(text):parseDurationInput(text)};
 let ownTotal=false;const setTotal=()=>{if(ownTotal)return;const prep=fields.prep?read('prep'):known.prep,cook=fields.cook?read('cook'):known.cook;
  fields.total.value=[prep,cook].every(Number.isFinite)?time(Math.max(prep+cook,known.total||0)):known.total===null?'':time(known.total)};/* a longer saved total may count resting time, so it stays */
 for(const [part,title]of [['prep','Prep time'],['cook','Cook time'],['total','Total time']]){if(part!=='total'&&!timing.parts.includes(part))continue;
  const label=document.createElement('label'),field=document.createElement('input');field.type='text';field.inputMode='decimal';field.dataset.time=part;field.autocomplete='off';label.append(title,field);grid.append(label);fields[part]=field;
  if(part!=='total')field.value=took[part]===undefined?'':time(recipeTimingMinutes(took[part]));
  field.onfocus=()=>field.select();field.oninput=()=>{error.textContent='';if(part==='total')ownTotal=true;else setTotal()};field.onblur=()=>{const value=read(part);if(Number.isFinite(value))field.value=time(value)};
 }
 setTotal();d.box.append(name,grid);
 if(timing.parts.includes('cook')&&timing.phase==='prep'){const note=document.createElement('p');note.className='muted recipe-time-note';note.textContent='No cooking? Enter 0. Leave it blank to time the cooking another day.';d.box.append(note)}
 const actions=document.createElement('div'),save=document.createElement('button'),trash=document.createElement('button'),keep=document.createElement('button');actions.className='meal-unified-actions';save.type=trash.type=keep.type='button';setIconButton(save,'save','Save times');setIconButton(trash,'delete','Delete this timing');setIconButton(keep,'cancel','Close and go back to timing');keep.onclick=d.close;
 save.onclick=()=>{
  const now=live(),values={};if(!now){d.close();return}
  for(const part of Object.keys(fields)){const value=read(part);if(Number.isNaN(value)){error.textContent='Enter a time such as 25, 25 min or 1 hr 10 min.';fields[part].focus();return}values[part]=value===null?'':String(Math.round(value))}
  d.run(()=>{const patch={};for(const [part,value]of Object.entries(values))if(value!==''||part!=='total'||known.total!==null)patch[part]=value;
   snapshot();assignSharedRecipeFields(now,patch);persist();changeRecipeTiming(s=>{delete s.running[key];if(values.cook==='')s.cook[key]=1;else delete s.cook[key]});changeRecipeTiming(s=>{if(recipeMissingTimes(now).length)s.later[key]=1;else delete s.later[key]});renderList();if(recipeViewer)recipeViewer.contentChanged=true;refreshRecipeTiming()});
 };
 trash.onclick=()=>d.run(()=>{changeRecipeTiming(s=>{delete s.running[key]});refreshRecipeTiming();aiToast('Timing deleted.',{action:{label:'Undo',run:()=>{changeRecipeTiming(s=>{s.running[key]=timing});refreshRecipeTiming()}}})});
 actions.append(save,trash,keep);d.box.append(error,actions);fitOneTimeMealViewport(d.shade,d.box);
}
function populateRecipeTimingSetting(parent){
 const label=document.createElement('label'),check=document.createElement('input');label.className='settings-display-option';check.type='checkbox';check.setAttribute('role','switch');check.className='preference-switch';check.checked=readRecipeTiming().ask;
 check.onchange=()=>changeRecipeTiming(s=>{s.ask=check.checked});label.append(check,document.createTextNode('Offer to time recipes with no prep or cook time'));parent.append(label);
}
window.addEventListener('storage',e=>{if(e.key===null||e.key===RECIPE_TIMING_KEY)refreshRecipeTiming()});
function revealRecipeAssociation(ingredientToken,stepToken){
 const view=recipeViewer;if(!view)return;cancelRecipeAdvance(view);view.cancelIngredientSync?.();
 if(stepToken){view.syncPinnedStep=stepToken;view.syncGeometryHold=true}
 requestAnimationFrame(()=>{if(recipeViewer!==view)return;
  for(const [pane,token]of [['.recipe-ingredients-pane',ingredientToken],['.recipe-instructions-pane',stepToken]]){
   const container=view.content.querySelector(pane),target=[...container.querySelectorAll('[data-cooking-token]')].find(el=>el.dataset.cookingToken===token);if(!target)continue;
   const scroller=recipeViewingMode()==='split'?container:view.cover;
   scroller.scrollTop+=target.getBoundingClientRect().top-scroller.getBoundingClientRect().top-(scroller===view.cover?view.close.parentElement.offsetHeight+12:12);
  }
 });
}
function groceryRecipeNavigation(meal,source){
 if(String(meal.id)!==String(source.mealId)||typeof source.ingredientToken!=='string')return null;
 const items=cookingItemTokens(meal),ingredient=items.ingredients.find(item=>item.token===source.ingredientToken);if(!ingredient||syncIngredientHeading(ingredient.text))return null;
 const linked=new Set(validRecipeIngredientLinks(meal).filter(link=>link.ingredients.includes(ingredient.token)).map(link=>link.step));
 let step=items.steps.find(item=>linked.has(item.token));
 // No manual link: fall back to the first step the automatic matching says uses this ingredient (2026-11-24).
 if(!step&&!linked.size)try{const matches=recipeIngredientMatches(meal);step=items.steps.find(item=>{const set=item.token&&matches.get(item.token);return set&&[...set].includes(ingredient.token)})}catch(e){}
 return {ingredientToken:ingredient.token,stepToken:step?.token||null,multiplier:source.multiplier||1,sourceId:source.id,planId:source.planId,day:source.day,scheduledDate:source.scheduledDate,preview:source.preview===true};
}
function applyPendingGroceryRecipeNavigation(view,tab,ingredientsPane,instructionsPane){
 const target=tab.pendingSourceNavigation;if(!target||recipeViewer!==view||view.activeTab!==tab)return;
 delete tab.pendingSourceNavigation;
 const find=(pane,token)=>token&&[...pane.querySelectorAll('[data-cooking-token]')].find(node=>node.dataset.cookingToken===token);
 const ingredient=find(ingredientsPane,target.ingredientToken),step=find(instructionsPane,target.stepToken);if(!ingredient)return;
 cancelRecipeAdvance(view);view.cancelIngredientSync?.();view.syncGeometryHold=true;view.syncPinnedStep=step?target.stepToken:null;
 const align=(pane,node,offset)=>{pane.scrollTo({top:Math.max(0,pane.scrollTop+node.getBoundingClientRect().top-pane.getBoundingClientRect().top-offset),behavior:'instant'})};
 if(recipeViewingMode()==='split'){align(ingredientsPane,ingredient,12);if(step)align(instructionsPane,step,12)}
 else{const top=Math.max(view.close.parentElement.getBoundingClientRect().bottom,view.tabStrip?.hidden?0:view.tabStrip?.getBoundingClientRect().bottom||0);align(view.cover,ingredient,Math.max(0,top-view.cover.getBoundingClientRect().top)+12)}
 tab.coverScroll=view.cover.scrollTop;tab.paneScroll=[ingredientsPane.scrollTop,instructionsPane.scrollTop];view.rememberSplitViewport?.();tab.sourceNavigationApplied=true;
}
function configureCurrentRecipeStep(view,meal,session){
 view.currentStepCleanup?.();const button=view.currentStepButton,pane=view.content.querySelector('.recipe-instructions-pane');
 const rail=view.stepReturnRail||document.createElement('div');rail.className='recipe-step-return';rail.append(button);view.content.parentElement.append(rail);view.stepReturnRail=rail;
 let frame=0;
 const update=()=>{cancelAnimationFrame(frame);frame=requestAnimationFrame(()=>{
  if(recipeViewer!==view)return;
  const step=cookingItemTokens(meal).steps.find(item=>item.token&&cleanInstructionBlock(item).type!=='section'&&!session?.steps.includes(item.token));
  const target=step&&[...pane.querySelectorAll('[data-cooking-token]')].find(el=>el.dataset.cookingToken===step.token);
  if(!target||view.linkEdit){button.hidden=true;rail.hidden=true;return;}
  const split=recipeViewingMode()==='split',bounds=(split?pane:view.cover).getBoundingClientRect(),rect=target.getBoundingClientRect();
  const top=split?bounds.top:Math.max(bounds.top,view.close.parentElement.getBoundingClientRect().bottom,view.tabStrip?.hidden?0:view.tabStrip?.getBoundingClientRect().bottom||0),bottom=Math.min(bounds.bottom,window.visualViewport?window.visualViewport.offsetTop+window.visualViewport.height:innerHeight)-(split||rail.hidden?0:rail.offsetHeight);
  if(rect.bottom>top&&rect.top<bottom){button.hidden=true;rail.hidden=true;return;}
  const direction=rect.bottom<=top?'up':'down';button.dataset.direction=direction;setRecipeToolbarIcon(button,direction==='up'?'collapse':'expand','Go to first unfinished step');button.hidden=false;rail.hidden=false;
 })};
 view.cover.addEventListener('scroll',update,{capture:true,passive:true});window.addEventListener('resize',update);window.visualViewport?.addEventListener('resize',update);
 const observer=new ResizeObserver(update);observer.observe(pane);observer.observe(view.content);
 view.currentStepCleanup=()=>{cancelAnimationFrame(frame);observer.disconnect();view.cover.removeEventListener('scroll',update,true);window.removeEventListener('resize',update);window.visualViewport?.removeEventListener('resize',update)};update();
}
function returnToCurrentRecipeStep(){
 const view=recipeViewer,meal=meals.find(m=>String(m.id)===view?.mealId);if(!meal||view.linkEdit)return;
 const session=view.context?cookingSession(view.context):view.previewProgress;
 const step=cookingItemTokens(meal).steps.find(item=>item.token&&cleanInstructionBlock(item).type!=='section'&&!session?.steps.includes(item.token));
 if(step){
  cancelRecipeAdvance(view);view.cancelIngredientSync?.();view.syncPinnedStep=step.token;view.syncGeometryHold=true;view.stepReturnRail.hidden=true;view.currentStepButton.hidden=true;
  const align=()=>{if(recipeViewer!==view||view.mealId!==String(meal.id))return;const pane=view.content.querySelector('.recipe-instructions-pane'),target=[...pane.querySelectorAll('[data-cooking-token]')].find(node=>node.dataset.cookingToken===step.token);if(!target)return;const scroller=recipeViewingMode()==='split'?pane:view.cover,top=recipeViewingMode()==='split'?pane.getBoundingClientRect().top:Math.max(view.close.parentElement.getBoundingClientRect().bottom,view.tabStrip?.hidden?0:view.tabStrip?.getBoundingClientRect().bottom||0);scroller.scrollTop+=target.getBoundingClientRect().top-top-8;view.rememberSplitViewport?.()};
  align();requestAnimationFrame(()=>{align();const sync=()=>{if(recipeViewer!==view||view.mealId!==String(meal.id))return;view.syncGeometryHold=false;if(view.ingredientSyncState)view.ingredientSyncState.suspended=false;view.syncToInstruction?.(step.token)};if(view.afterSplitLayout)view.afterSplitLayout(sync);else sync()});
 }
}
function openRecipeViewer(meal,context=null,pushHistory=true,savedTabs=null,navigationOrigin=null,initialNavigation=null){
 if(meal?.leftoversCard){if(!showTop&&!recipeViewer&&typeof openEditor==='function')openEditor(meal.id,false,navigationOrigin||captureMealEditorOrigin());return}/* v648: the Leftovers card has no recipe to show; on Meal Groups it opens its name-only editor */
 const origin=navigationOrigin||recipeViewer?.navigationOrigin||captureMealEditorOrigin();
 if(recipeViewer?.linkEdit){recipeLinkMessage(recipeViewer,'Save or cancel the current ingredient links before opening another recipe.');return}
 if(recipeViewer){if(pushHistory&&window.history.state?.mealRotationRecipeViewer)window.history.replaceState({...window.history.state,mealRotationRecipeViewer:{...window.history.state.mealRotationRecipeViewer,scrollTop:recipeViewer.cover.scrollTop}},'');finishRecipeViewerClose(false)}
 const returnFocus=document.activeElement,scroll=window.scrollY,overflow=document.body.style.overflow;
 const cover=document.createElement('section');cover.id='recipeViewer';cover.setAttribute('role','dialog');cover.setAttribute('aria-modal','true');cover.setAttribute('aria-label','Recipe: '+(meal.name||'Untitled meal'));
 const inner=document.createElement('div');inner.className='recipe-viewer-content';cover.append(inner);
 const bar=document.createElement('header');bar.className='recipe-viewer-bar';const close=document.createElement('button');close.type='button';close.className='recipe-toolbar-icon';setRecipeToolbarIcon(close,'close','Close recipe');close.onclick=closeRecipeViewer;bar.append(close);
 const reset=document.createElement('button');reset.type='button';reset.className='recipe-toolbar-icon recipe-reset';setRecipeToolbarIcon(reset,'reset','Reset Progress');reset.onclick=()=>{const view=recipeViewer;if(!view)return;cancelRecipeAdvance();if(view.context){const key=cookingOccurrenceKey(view.context);resetCookingContexts(c=>cookingOccurrenceKey(c)===key)}else view.previewProgress={ingredients:[],steps:[]};renderRecipeViewer()};bar.append(reset);const mode=document.createElement('button');mode.type='button';mode.className='recipe-toolbar-icon recipe-view-mode';mode.onclick=()=>{const view=recipeViewer;if(!view)return;captureRecipeTab(view);view.activeTab.mode=recipeViewingMode()==='split'?'full':'split';recipeViewPrefs.mode=view.activeTab.mode;saveRecipeViewPrefs();view.restoreTabScroll=true;view.syncRequested=true;renderRecipeViewer()};bar.append(mode);const current=document.createElement('button');current.type='button';current.className='recipe-toolbar-icon recipe-current-step';setRecipeToolbarIcon(current,'current','Return to current step');current.onclick=returnToCurrentRecipeStep;inner.append(bar);const {settings,cookingSettings,sync,autoComplete,keepScreenAwake}=buildRecipeViewerSettings(bar,inner);const openRecipes=document.createElement('button');openRecipes.type='button';openRecipes.className='recipe-toolbar-icon recipe-open-recipes';setRecipeToolbarIcon(openRecipes,'recipes','Open recipes');openRecipes.onclick=openViewerRecipes;const notesButton=document.createElement('button');notesButton.type='button';notesButton.className='recipe-toolbar-icon recipe-kitchen-notes';setRecipeToolbarIcon(notesButton,'notes','Kitchen notes');notesButton.hidden=!kitchenNotes().length;notesButton.onclick=()=>{cancelRecipeAdvance();openKitchenNotesList()};/* O48 */bar.append(openRecipes,notesButton,current);
 const content=document.createElement('article');inner.append(content);
 cover.classList.add('recipe-header-collapsed');/* v687 (her request): the recipe top always opens closed, whatever it was left at */
 {const slim=document.createElement('div');slim.className='recipe-collapsed-bar';const slimName=document.createElement('span');slimName.className='recipe-collapsed-name';slimName.textContent=meal.name||'Untitled meal';holdToEdit(slimName,()=>{const now=meals.find(m=>String(m.id)===String(recipeViewer?.mealId));if(now&&!viewingOtherVersion(now))openViewedRecipeEditor()});const dot=document.createElement('span');dot.className='recipe-collapse-dot';dot.setAttribute('aria-hidden','true');const slimToggle=document.createElement('button');slimToggle.type='button';slimToggle.className='recipe-collapse-toggle';slimToggle.innerHTML='<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m6 9 6 6 6-6"/></svg>';slimToggle.setAttribute('aria-label','Show recipe tools');slimToggle.setAttribute('aria-expanded','false');slimToggle.onclick=()=>toggleRecipeHeaderCollapse(false);const slimTweak=document.createElement('button');slimTweak.type='button';slimTweak.className='recipe-collapsed-tweak needs-tweaking-icon';slimTweak.hidden=meal.needsTweaking!==true;slimTweak.innerHTML=needsTweakingIconSvg();slimTweak.setAttribute('aria-label','Show Needs Adjusting note');slimTweak.onclick=()=>{const v=recipeViewer;if(!v)return;const current=meals.find(m=>String(m.id)===String(v.activeTab?.mealId||v.mealId));if(current)openNeedsTweaking(current,null,true)};const slimMore=document.createElement('button');slimMore.type='button';slimMore.className='recipe-collapsed-more';setRecipeToolbarIcon(slimMore,'more','Recipe options');slimMore.setAttribute('aria-haspopup','dialog');slimMore.onclick=()=>recipeViewer?.openOptions?.(slimMore);/* S329: one tap while the tools are closed */slim.append(slimName,slimTweak,dot,slimMore,slimToggle);bar.append(slim)}
 const inert=[...document.body.children].map(e=>[e,e.inert]);for(const [e] of inert)e.inert=true;
 recipeViewer={navigationOrigin:origin,scheduleOrigin:savedTabs?.scheduleOrigin||recipeScheduleOrigin(meal,context),mealId:String(meal.id),context,cover,content,close,reset,mode,settings,sync,cookingSettings,autoComplete,keepScreenAwake,inert,returnFocus,scroll,overflow,currentStepButton:current,wake:null,wakeRequest:0,importController:null,previewProgress:{ingredients:[],steps:[]}};
 cover.dataset.recoveryDraft='recipe-viewer';cover.mealRecoveryDraft={ownerId:'viewer:'+meal.id,kind:'recipe-viewer',capture:()=>{const view=recipeViewer;if(!view||view.cover!==cover)return null;return {recipeId:view.mealId,context:view.context,previewProgress:view.previewProgress,previewScale:view.previewScale,ingredientLinkDraft:view.linkEdit?{...view.linkEdit,selected:[...view.linkEdit.selected]}:null}},dirty:()=>recipeViewer?.cover===cover&&!!recipeViewer.linkEdit,discard:()=>{if(recipeViewer?.cover===cover&&recipeViewer.linkEdit)finishRecipeLinkEdit(false)}};
 installRecipeViewerTabs(recipeViewer,meal,context,savedTabs);context=recipeViewer.anchorTab.context;
 if(initialNavigation){const tab=recipeViewer.activeTab;tab.sourceNavigation=initialNavigation;tab.pendingSourceNavigation=initialNavigation;if(!tab.context)tab.previewScale=initialNavigation.multiplier;recipeViewer.restoreTabScroll=true;recipeViewer.syncGeometryHold=true;}
 document.body.append(cover);document.body.style.overflow='hidden';
 cover.addEventListener('pointerdown',()=>{recipeViewer&& (recipeViewer.suppressLinkGestureClick=false)},{capture:true});
 cover.addEventListener('click',e=>{if(recipeViewer?.suppressLinkGestureClick){recipeViewer.suppressLinkGestureClick=false;e.preventDefault();e.stopImmediatePropagation()}},{capture:true});
 cover.addEventListener('keydown',()=>{if(recipeViewer)recipeViewer.suppressLinkGestureClick=false},{capture:true});
 if(pushHistory)pushLayerStep({...window.history.state,mealRotationRecipeViewer:{mealId:String(meal.id),context}});
 renderRecipeViewer();syncCookingTimer();close.focus();cover.addEventListener('keydown',e=>{
  if(e.key==='Escape'){e.preventDefault();if(recipeViewer?.linkEdit&&cookingSettings.hidden){finishRecipeLinkEdit(false);return}if(!cookingSettings.hidden){cookingSettings.hidden=true;settings.setAttribute('aria-expanded','false');settings.focus({preventScroll:true})}else closeRecipeViewer()}
  if(e.key==='Tab'){const buttons=[...cover.querySelectorAll('button:not([disabled]):not([hidden]),a[href],input:not([disabled]),select:not([disabled]),summary')].filter(e=>e.getClientRects().length);const first=buttons[0],last=buttons[buttons.length-1];if(e.shiftKey&&document.activeElement===first){e.preventDefault();last?.focus()}else if(!e.shiftKey&&document.activeElement===last){e.preventDefault();first?.focus()}}
 });
 if(typeof acquireRecipeWakeLock==='function')acquireRecipeWakeLock();
 if(typeof enrichViewedRecipe==='function')enrichViewedRecipe(meal);
}
function finishRecipeViewerClose(resumeOrigin=true){
 cookingTimerDismissDialog?.();recipeViewer?.openRecipesDialog?.();stopCookingTimerSound('test');
 const view=recipeViewer;if(!view)return;closeCookingTimerCompletion();recipeViewer=null;if(typeof aiPending==='function'){const waiting=aiPending();if(waiting&&waiting.recipePopupShown&&String(waiting.recipeId)===String(view.mealId))setAiPending({...waiting,recipePopupShown:false})}/* v741 (S66): closing the recipe re-arms the pop-up, so opening it again while a request waits shows it once more */view.importController?.abort();view.resizeObserver?.disconnect();view.tabResizeObserver?.disconnect();view.tabDragCleanup?.();view.dividerGestureCleanup?.();view.syncCleanup?.();view.guidedCleanup?.();view.scaleCleanup?.();clearRecipeLinkGestures(view);cancelRecipeAdvance(view);

 if(typeof releaseRecipeWakeLock==='function')releaseRecipeWakeLock(view);
 view.currentStepCleanup?.();view.cover.remove();document.body.style.overflow=view.overflow;
 for(const [e,was] of view.inert)if(e.isConnected)e.inert=was;
 if(view.contentChanged)render();requestRecipeImportResume();
 view.returnFocus?.isConnected&&view.returnFocus.focus({preventScroll:true});window.scrollTo(0,view.scroll);
 if(resumeOrigin)view.navigationOrigin?.resumeDialog?.();requestCookingTimerCompletion();
}
function closeRecipeViewer(){
 if(recipeViewer?.contentEdit)return;
 if(recipeViewer?.linkEdit){const view=recipeViewer;settleRecipeLinkEditBeforeClose(view).then(ok=>{if(ok&&recipeViewer===view)closeRecipeViewer()});return}
 const state=window.history.state?.mealRotationRecipeViewer;finishRecipeViewerClose();
 if(state){recipeViewerHistoryClosing=true;/* S219: a pop-up that just closed is still taking back its own step; go back after it */if(typeof groupHistoryClosing!=='undefined'&&groupHistoryClosing)groupHistorySettled.then(()=>window.history.back());else window.history.back()}
}
window.addEventListener('popstate',e=>{
 // v476: a dialog opened over the viewer/editor owns this Back press; the group-dialog handler closes it.
 if(typeof groupDialogStack!=='undefined'&&groupDialogStack.length)return;
 // v526: the Back step that closes such a dialog belongs to the group-dialog handler too (else it stays 'closing' forever and search, locate, etc. hang).
 if(typeof groupHistoryClosing!=='undefined'&&groupHistoryClosing)return;
 /* S219 (found 2026-12-19): a pop-up over the recipe view (the Ask AI sheet, the cooking timer, a question) takes this Back press and
    the recipe stays; before, Back closed the recipe and left the pop-up showing. Same way as a pop-up over the meal editor (ui.js). */
 if(recipeViewer&&!recipeViewerHistoryClosing){const view=recipeViewer,over=[...document.querySelectorAll('[aria-modal=true]')].filter(el=>el!==view.cover&&!view.cover.contains(el)&&el.getClientRects().length&&!el.closest('[inert]')&&view.cover.compareDocumentPosition(el)&Node.DOCUMENT_POSITION_FOLLOWING).at(-1);
  if(over){window.history.pushState({...e.state,mealRotationRecipeViewer:{mealId:view.mealId,context:view.context}},'');const cancel=['button[aria-label^=Cancel]','button[aria-label^=Close]','button[aria-label=No]'].map(q=>over.querySelector(q)).find(Boolean);if(cancel)cancel.click();else over.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true}));e.stopImmediatePropagation();return}}
 if(recipeViewer?.cover.querySelector('#recipeScaleMenu:not([hidden])')){window.history.pushState({...e.state,mealRotationRecipeViewer:{mealId:recipeViewer.mealId,context:recipeViewer.context}},'');recipeViewer.cancelScaleDraft?.();e.stopImmediatePropagation();return}
 if(recipeViewer&&!recipeViewerHistoryClosing&&!recipeViewer.cookingSettings.hidden){/* S274: Back closes the recipe's settings first */const view=recipeViewer;window.history.pushState({...e.state,mealRotationRecipeViewer:{mealId:view.mealId,context:view.context}},'');view.cookingSettings.querySelector('.recipe-settings-close').click();e.stopImmediatePropagation();return}
 if(recipeViewer?.contentEdit){const view=recipeViewer;window.history.pushState({...e.state,mealRotationRecipeViewer:{mealId:view.mealId,context:view.context}},'');e.stopImmediatePropagation();return}
 if(recipeViewer?.linkEdit){const view=recipeViewer;window.history.pushState({...e.state,mealRotationRecipeViewer:{mealId:view.mealId,context:view.context}},'');recipeLinkMessage(view,'Save or cancel the current ingredient links before leaving the recipe.');e.stopImmediatePropagation();return}
 if(recipeEditorReturn&&!recipeViewer){
  // Back consumed the suspended viewer entry; restore it before returning to that dialog.
  window.history.pushState({...e.state,mealRotationRecipeViewer:{mealId:recipeEditorReturn.mealId,context:recipeEditorReturn.context}},'');
  rollbackEditorCategories();editId=null;restoreMealEditorScroll();e.stopImmediatePropagation();return;
 }
 if(typeof aiRecipeReturn!=='undefined'&&aiRecipeReturn&&!recipeViewer&&aiTabActive&&!e.state?.mealRotationAiFromRecipe){
  // v440: Back on Ask AI after starting from a recipe page goes back to that recipe view.
  window.history.pushState({...e.state,mealRotationRecipeViewer:{mealId:aiRecipeReturn.mealId,context:aiRecipeReturn.context}},'');returnFromAiToRecipe();e.stopImmediatePropagation();return;
 }
 if(recipeViewerHistoryClosing){recipeViewerHistoryClosing=false;restoreRecipeViewerHistory(e.state?.mealRotationRecipeViewer);e.stopImmediatePropagation();return}
 if(recipeViewer){finishRecipeViewerClose();restoreRecipeViewerHistory(e.state?.mealRotationRecipeViewer);e.stopImmediatePropagation();return}
 if(e.state?.mealRotationRecipeViewer){const m=meals.find(m=>String(m.id)===String(e.state.mealRotationRecipeViewer.mealId));if(m){openRecipeViewer(m,e.state.mealRotationRecipeViewer.context,false);e.stopImmediatePropagation()}}
},true);
function restoreRecipeViewerHistory(saved){
 if(!saved)return;const meal=meals.find(m=>String(m.id)===String(saved.mealId));if(meal){openRecipeViewer(meal,saved.context||null,false);recipeViewer.cover.scrollTop=saved.scrollTop||0}
}
/* v861 (S217, her go 2026-12-19 12:23 PM, for her Today app): a link opens one recipe the way tapping it in the app does.
   index.html?recipe=<mealId>&plan=<planId>&date=<YYYY-MM-DD> (plan and date optional: with them the recipe opens as that day's meal or side,
   at its scale). The parameters are removed at once, so a reload or Back never opens it again; an unknown or deleted recipe opens the app as usual. */
function openRecipeFromLink(){try{
 const params=new URLSearchParams(window.location.search),raw=params.get('recipe');if(raw===null)return false;const planId=params.get('plan'),date=params.get('date'),cookTurn=params.get('task');/* O62: &task=<turn> = opened from a freezer meals or spice mixes task in Smorgas Chored */
 for(const name of ['recipe','plan','date','task'])params.delete(name);const rest=params.toString();window.history.replaceState(window.history.state,'',window.location.pathname+(rest?'?'+rest:'')+window.location.hash);
 if(typeof mealPersistence!=='undefined'&&mealPersistence.recovery)return false;
 let meal=meals.find(m=>String(m.id)===String(raw).trim()&&!m.deletedRecipe&&!m._scheduledEditorDraft);if(!meal)return false;if(cookTurn)meal=freezerRecipeOf(meal)||meal;/* S460 */
 let context=null;const plan=planId&&mealPlans.find(p=>String(p.id)===String(planId));
 if(plan&&/^\d{4}-\d{2}-\d{2}$/.test(date||'')){const dated=(source,pending)=>{for(const entry of source?.entries||[])if(entry.meal&&String(entry.meal.id)===String(meal.id)&&cookingLocalDate(scheduledOccurrenceDate({...entry,planId:source.plan.id},source.plan.rotationCalendar))===date)return pending?pendingContext(source.plan,entry):cookingContext(source.plan.id,entry.day,entry.cat,entry.meal,entry.linkedTo);return null};
  context=dated({plan,entries:recipePlanEntries(plan.id)},false);if(!context)try{context=dated(previewMealPlanAdvance(null,null,plan.id),true)}catch(_){}}
 if(recipeViewer&&typeof closeRecipeViewer==='function')closeRecipeViewer();
 showTop=true;groceryTabActive=false;allMealsActive=false;aiTabActive=false;render();openSavedMealRecipe(meal,context);if(cookTurn&&recipeViewer?.mealId===String(meal.id)){recipeViewer.cookTurn={id:cookTurn,recipe:String(raw).trim(),day:cookingLocalDate(new Date())};renderRecipeViewer()}
 /* v863 (her note 2026-12-19 12:43 PM): opened by a link there was no tap first, so the X showed its focus ring; keep focus there without the ring, as after a tap */
 const focused=document.activeElement;if(focused&&focused.closest?.('#recipeViewer')){focused.blur();focused.focus({preventScroll:true,focusVisible:false})}return true}catch(_){return false}}
window.addEventListener('pageshow',event=>{if(event.persisted)openRecipeFromLink()});
/* v928 (S253, her ask 2026-12-23): the app icon's Groceries shortcut (press and hold the icon; "shortcuts" in the manifests) opens
   index.html?view=groceries on the Groceries tab. Back goes to Meals, as after a tap on the tab. The parameter is removed at once.
   Opening counts as using the app, so the hour-away return to Meals cannot take the page away again. */
function openViewFromLink(){try{
 const params=new URLSearchParams(window.location.search),view=params.get('view');if(view===null)return false;
 params.delete('view');const rest=params.toString();window.history.replaceState(window.history.state,'',window.location.pathname+(rest?'?'+rest:'')+window.location.hash);
 if(view!=='groceries'||typeof mealPersistence!=='undefined'&&mealPersistence.recovery)return false;
 markAppActive();showTop=true;allMealsActive=false;groceryTabActive=true;aiTabActive=false;render();window.scrollTo(0,0);pushAppViewHistory();return true}catch(_){return false}}
/* v874 (S220, her go 2026-12-19 1:30 PM): web clipping. The installed app is in the phone's Share menu (share_target in
   manifest.webmanifest): index.html?share-url=&share-text=&share-title=. A shared link opens a New recipe and imports it with the
   website reader; shared text without a link goes through Paste a whole recipe. She checks it and saves (nothing is saved before).
   It starts Paused and, with no group picked, is kept under Clipped recipes in Meal Groups (clippedRecipe marker, like AI recipes).
   A link already saved on a recipe asks first: Open it / Import again. The parameters are removed at once (reload does not repeat it). */
function sharedRecipeInput(params){
 const url=String(params.get('share-url')||'').trim(),text=String(params.get('share-text')||'').trim(),title=String(params.get('share-title')||'').trim();
 const found=(url.match(/https?:\/\/[^\s<>"]+/i)||text.match(/https?:\/\/[^\s<>"]+/i)||[])[0];
 if(found)try{const u=new URL(found.replace(/[).,;:!?'"\]]+$/,''));if(['http:','https:'].includes(u.protocol))return {url:u.href,title}}catch(_){}
 return text?{text,title}:null;
}
function clippedRecipeUrlKey(value){const ref=typeof recipeReferenceUrl==='function'?recipeReferenceUrl(String(value||'').trim()):'';if(!ref)return '';try{const u=new URL(ref);return u.hostname.replace(/^www\./i,'').toLowerCase()+u.pathname.replace(/\/+$/,'')+u.search}catch(_){return ''}}
function savedRecipeWithUrl(url){const key=clippedRecipeUrlKey(url);if(!key)return null;return meals.find(m=>!m.deletedRecipe&&!m._scheduledEditorDraft&&!m.temporaryMeal&&[m.url,m.originalRecipeUrl,m.sourceUrl,m.ingredientImportUrl].some(v=>v&&clippedRecipeUrlKey(v)===key))||null}
/* The 'Add a photo' pop-up's look (S198): two icon buttons with labels; X, Back or a tap outside does nothing */
function askSharedRecipeDuplicate(meal){return new Promise(resolve=>{let picked=null;
 const d=compactMealDialog('You already have this recipe','You already have this recipe');d.box.classList.add('photo-source-dialog','shared-duplicate-dialog');
 const name=document.createElement('p');name.className='muted shared-duplicate-name';name.textContent=meal.name||'Untitled meal';d.box.append(name);
 const row=document.createElement('div');row.className='photo-source-actions';
 for(const [label,path,value] of [['Open it','<path d="M2 4h6a4 4 0 0 1 4 4v13a3 3 0 0 0-3-3H2z"/><path d="M22 4h-6a4 4 0 0 0-4 4v13a3 3 0 0 1 3-3h7z"/>','open'],['Import again','<path d="M10 13a5 5 0 0 0 7.1 0l3-3a5 5 0 0 0-7.1-7.1l-1.7 1.7M14 11a5 5 0 0 0-7.1 0l-3 3a5 5 0 0 0 7.1 7.1l1.7-1.7"/>','again']]){
  const b=document.createElement('button');b.type='button';b.className='smallbtn photo-source-action';b.innerHTML='<svg viewBox="0 0 24 24" width="28" height="28" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'+path+'</svg><span>'+label+'</span>';b.onclick=()=>{picked=value;d.close()};row.append(b)}
 d.box.append(row);/* answer once the pop-up and its Back step are gone, so the New recipe never sees that Back */new MutationObserver((_,watch)=>{if(!d.shade.isConnected){watch.disconnect();Promise.resolve(typeof groupHistorySettled!=='undefined'?groupHistorySettled:null).then(()=>resolve(picked))}}).observe(document.body,{childList:true,subtree:true})})}
async function openSharedRecipe(){try{
 const names=['share-url','share-text','share-title'],params=new URLSearchParams(window.location.search);
 if(params.has('shared')){/* v1063 (O51): a link with a recipe inside */if(typeof mealPersistence!=='undefined'&&mealPersistence.recovery)return false;const link=window.location.href;params.delete('shared');const rest=params.toString();window.history.replaceState(window.history.state,'',window.location.pathname+(rest?'?'+rest:''));return openSharedLink(link)}
 if(!names.some(n=>params.has(n)))return false;
 const shared=sharedRecipeInput(params);for(const n of names)params.delete(n);const rest=params.toString();window.history.replaceState(window.history.state,'',window.location.pathname+(rest?'?'+rest:'')+window.location.hash);
 if(!shared||typeof mealPersistence!=='undefined'&&mealPersistence.recovery)return false;
 if(hasSharedLink(shared.url))return openSharedLink(shared.url);
 if(shared.url){const saved=savedRecipeWithUrl(shared.url);if(saved){
  const choice=await askSharedRecipeDuplicate(saved);
  if(choice==='open'){if(recipeViewer&&typeof closeRecipeViewer==='function')closeRecipeViewer();showTop=true;groceryTabActive=false;allMealsActive=false;aiTabActive=false;render();openSavedMealRecipe(saved,null);return true}
  if(choice!=='again')return false}}
 if(recipeViewer&&typeof closeRecipeViewer==='function')closeRecipeViewer();
 setMasterCategoriesView(true);showTop=false;groceryTabActive=false;aiTabActive=false;allMealsActive=false;render();
 addRecipeToGroup('',null,false,{clippedRecipe:true});
 const root=document.querySelector('#editor .editor'),draft=meals.find(m=>m.id===newRecipeDraftId);if(!root?.wholeRecipeImport||!draft?.clippedRecipe)return false;
 root.wholeRecipeImport(shared.url?'link':'paste',shared.url||shared.text);return true}catch(_){return false}}
window.addEventListener('pageshow',event=>{if(event.persisted)openSharedRecipe()});
function resumeRecipeViewer(){try{restoreRecipeViewerHistory(window.history.state?.mealRotationRecipeViewer);mealPersistence.finishStartup()}catch(error){mealPersistence.failStartup(error)}}
function recipeGuidanceEnabled(){return recipeViewingMode()==='split'&&recipeViewPrefs.syncIngredients===true}
function cancelRecipeAdvance(view=recipeViewer){if(!view)return;clearTimeout(view.advanceTimer);view.advanceTimer=null}
function configureGuidedCooking(view,ingredientsPane,instructionsPane){
 view.guidedCleanup?.();const events=new AbortController();
 const cancel=()=>cancelRecipeAdvance(view);
 const on=(el,event,fn,options={})=>el.addEventListener(event,fn,{...options,signal:events.signal});
 on(view.cover,'pointerdown',cancel,{capture:true});
 on(view.cover,'keydown',e=>{if(['ArrowUp','ArrowDown','PageUp','PageDown','Home','End',' ','Enter','Escape','Tab'].includes(e.key))cancel()},{capture:true});
 for(const pane of [ingredientsPane,instructionsPane])for(const event of ['wheel','touchmove'])on(pane,event,cancel,{passive:true});
 // Restoring a pane after a tap can emit a scroll event at the saved position; ignore that.
 on(instructionsPane,'scroll',()=>{if(view.advanceTimer!=null&&Math.abs(instructionsPane.scrollTop-view.advanceScrollTop)>.5)cancel()},{passive:true});
 on(window,'resize',cancel);on(document,'visibilitychange',()=>{if(document.visibilityState!=='visible')cancel()});
 view.guidedCleanup=()=>{cancel();events.abort()};
}
function recipeAdvanceSpacer(view,pane){
 let space=pane.querySelector('.recipe-advance-space');
 if(!space){space=document.createElement('div');space.className='recipe-advance-space';space.setAttribute('aria-hidden','true');pane.append(space)}
 space.style.height=(view.advanceSpace||0)+'px';return space;
}
function scheduleRecipeAdvance(view,token){
 if(view.linkEdit||!recipeGuidanceEnabled())return;
 const pane=view.content.querySelector('.recipe-instructions-pane'),buttons=[...pane.querySelectorAll('[data-cooking-token]')];
 const index=buttons.findIndex(b=>b.dataset.cookingToken===token);if(index<0)return;
 view.advanceScrollTop=pane.scrollTop;view.advanceStartedAt=Date.now();
 view.advanceTimer=setTimeout(()=>{
  view.advanceTimer=null;
  if(recipeViewer!==view||!recipeGuidanceEnabled()||!pane.isConnected||document.visibilityState!=='visible')return;
  const session=view.context?cookingSession(view.context):view.previewProgress;if(!session?.steps.includes(token))return;
  const completed=new Set(session.steps),incomplete=b=>!completed.has(b.dataset.cookingToken);
  const next=buttons.slice(index+1).find(incomplete)||buttons.slice(0,index).find(incomplete);
  if(!next?.isConnected)return;
  view.syncGeometryHold=false;view.syncToInstruction?.(next.dataset.cookingToken);
  const top=Math.max(0,pane.scrollTop+next.getBoundingClientRect().top-pane.getBoundingClientRect().top-12);
  if(top>pane.scrollHeight-pane.clientHeight){
   // Add only the trailing room needed to align a short final step. Retain it
   // across tap renders so undoing a step cannot clamp the reading position.
   const space=recipeAdvanceSpacer(view,pane),existing=view.advanceSpace||0,trial=Math.max(existing,pane.clientHeight);
   space.style.height=trial+'px';view.advanceSpace=Math.max(existing,Math.ceil(trial+top+pane.clientHeight-pane.scrollHeight));space.style.height=view.advanceSpace+'px';
  }
  pane.scrollTo({top,behavior:window.matchMedia?.('(prefers-reduced-motion: reduce)').matches?'instant':'smooth'});
 },350);
}
function toggleCookingItem(kind,token){
 const view=recipeViewer;if(!view||view.linkEdit)return;cancelRecipeAdvance(view);
 const meal=meals.find(m=>String(m.id)===view.mealId);if(!meal)return;
 let next,session;
 if(view.context){if(!cookingSession(view.context,true))return;next=JSON.parse(JSON.stringify(cookingSessions));session=next.occurrences[cookingOccurrenceKey(view.context)]}
 else session=JSON.parse(JSON.stringify(view.previewProgress));
 const completing=!session[kind].includes(token);
 if(kind==='ingredients'){prepareIngredientChoices(session);session.ingredientOverrides[token]=completing;materializeIngredientChoices(session)}
 else{
  let newlyCompleted=[token];
  if(completing){
   if(recipeGuidanceEnabled()){
    // Follow the displayed step order, excluding section headings, and retain
    // stable item tokens so each scheduled occurrence keeps its own progress.
    const steps=cookingItemTokens(meal).steps.filter(s=>s.type==='step'&&cleanInstructionBlock(s).type==='step');
    const index=steps.findIndex(s=>s.token===token);
    if(index>=0)newlyCompleted=steps.slice(0,index+1).map(s=>s.token).filter(t=>!session.steps.includes(t));
   }
   session.steps=[...new Set([...session.steps,...newlyCompleted])];
  }else{session.steps=session.steps.filter(t=>t!==token);/* v797 (her rule): unchecking a step unchecks the ingredients linked to it, also ones ticked by hand (a mix row) */prepareIngredientChoices(session);for(const t of recipeIngredientMatches(meal).get(token)||[])if(session.ingredientOverrides[t]===true)delete session.ingredientOverrides[t];materializeIngredientChoices(session)}
  const automatic=completing&&recipeViewPrefs.autoCompleteIngredients;
  if(automatic||session.autoIngredients?.length)updateAutomaticCookingIngredients(session,meal,automatic?newlyCompleted:null);
 }
 if(view.context){if(!writeCookingSessions(next))return}else view.previewProgress=session;
 renderRecipeViewer();
 if(kind==='steps'&&completing)scheduleRecipeAdvance(view,token);
}
function toggleRecipeHeaderCollapse(collapse){const view=recipeViewer;if(!view)return;view.headerCollapsed=!!collapse;recipeViewPrefs.headerCollapsed=!!collapse;saveRecipeViewPrefs();view.cover.classList.toggle('recipe-header-collapsed',!!collapse);const t=view.cover.querySelector('.recipe-collapsed-bar .recipe-collapse-toggle');if(t)t.setAttribute('aria-expanded',String(!collapse));(view.cover.querySelector(collapse?'.recipe-collapsed-bar .recipe-collapse-toggle':'.recipe-collapse-hide'))?.focus?.({preventScroll:true});view.syncGeometry?.()}
// Serving size (v430): 'Serves 4', following the Scale multiplier.
function recipeServingsLine(meal,multiplier){
 const base=Number(meal?.servings);if(!Number.isFinite(base)||base<=0)return null;
 const factor=Number(multiplier)>0?Number(multiplier):1,line=document.createElement('p');line.className='recipe-servings';
 line.textContent='Serves '+formatRecipeQuantity(Math.round(base*factor*100)/100);return line;
}
/* v835 (S202, her request 2026-12-19): Share recipe copies the recipe as plain text to paste anywhere; it reads back
   through Paste a whole recipe unchanged. v869 (S203): Send to an app (navigator.share) sits beside it. */
function shareRecipeText(meal){
 const shown=viewingOtherVersion(meal)?Object.assign({},meal,aiRecipeContent(meal.aiAltVersion)):meal,lines=[String(shown.name||'Untitled meal').trim()];
 const num=v=>{const n=Number(v);return v!==''&&v!==null&&v!==undefined&&Number.isFinite(n)&&n>0?n:null},mins=n=>n+(n===1?' minute':' minutes');
 const prep=num(shown.prep),total=num(shown.total),cook=num(shown.cook)??(prep!==null&&total!==null&&total>prep?total-prep:null),times=[];
 if(prep!==null)times.push('Prep time: '+mins(prep));if(cook!==null)times.push('Cook time: '+mins(cook));else if(total!==null)times.push('Total time: '+mins(total));
 const marinate=String(shown.marinate??'').trim();if(marinate)times.push('Marinate: '+(/^\d+(?:\.\d+)?$/.test(marinate)?mins(Number(marinate)):marinate));
 const serves=String(shown.servings??'').trim();if(serves)times.push('Servings: '+serves);
 if(times.length)lines.push('',...times);
 const ing=(shown.ingredients||[]).map(l=>String(typeof l==='string'?l:l?.text||'').trim()).filter(Boolean);if(ing.length)lines.push('','Ingredients',...ing);
 const steps=instructionBlocks(shown.instructions).filter(x=>String(x.text||'').trim());if(steps.length){lines.push('','Instructions');let n=0;for(const x of steps)lines.push(x.type==='section'?'## '+String(x.text).trim():(++n)+'. '+String(x.text).trim())/* '## ' like the editor, so a step section reads back unchanged */}
 const notes=String(shown.notes||'').trim();if(notes)lines.push('','Notes',notes);
 return lines.join('\n');
}
async function copyRecipeText(meal){const ok=await copyAskAiText(shareRecipeText(meal));aiToast(ok?'Recipe copied. Paste it anywhere.':'Could not copy the recipe.')}
/* v869 (S203, her go 2026-12-19 1:10 PM): Share recipe offers the phone's share sheet (messages, mail, notes) beside Copy recipe.
   The text sent to other apps shows step sections as plain lines (no '## '); Copy keeps '## ' so it pastes back into the app unchanged. */
function shareRecipeOutsideText(meal){return shareRecipeText(meal).split('\n').map(l=>l.startsWith('## ')?l.slice(3):l).join('\n')}
async function sendRecipeToApp(meal){const text=shareRecipeOutsideText(meal),title=String(meal.name||'Recipe').trim();try{await navigator.share({title,text})}catch(e){if(e&&e.name==='AbortError')return;await copyRecipeText(meal)}}
/* v1063 (O51, her go 2026-12-26 11:57 PM): Share recipe asks "Send a link" or "Send as text". The link carries the whole recipe, packed after the #
   (which browsers never send to the website), so nothing is stored online and nobody needs an account:
   index.html?shared=1#d<deflate, base64url>z ("p" instead of "d" = not packed, for old browsers; the closing z shows a link that was cut off).
   What goes along is what Send as text sends (notes too), plus the original link; never stars, dates, groups, tags or sides.
   Opening it shows the recipe first and saves nothing by itself (openSharedLink). Everything in a link is untrusted: checked, cut to size and only shown as text. */
const SHARE_LINK_MAX=400000,SHARE_LINK_LONG=2000;
function shareLinkRecipe(meal){
 const shown=viewingOtherVersion(meal)?Object.assign({},meal,aiRecipeContent(meal.aiAltVersion)):meal,out={v:1,n:String(shown.name||'Untitled meal').trim()},put=(key,value)=>{const text=String(value??'').trim();if(text)out[key]=text};
 put('s',shown.servings);put('p',shown.prep);put('c',shown.cook);put('t',shown.total);put('m',shown.marinate);
 out.i=(shown.ingredients||[]).map(l=>String(typeof l==='string'?l:l?.text||'').trim()).filter(Boolean);
 out.d=instructionBlocks(shown.instructions).filter(x=>String(x.text||'').trim()).map(x=>x.type==='section'?[String(x.text).trim()]:String(x.text).trim());/* a list of one = a section heading */
 put('o',shown.notes);put('u',recipeReferenceUrl(recipeDisplaySourceUrl(shown)));return out;
}
async function shareLinkBytes(stream,max=Infinity){const reader=stream.getReader(),parts=[];let size=0;for(;;){const {done,value}=await reader.read();if(done)break;size+=value.length;if(size>max){reader.cancel().catch(()=>{});throw Error('Too large')}parts.push(value)}const all=new Uint8Array(size);let at=0;for(const part of parts){all.set(part,at);at+=part.length}return all}
async function shareRecipeLink(meal){
 const text=JSON.stringify(shareLinkRecipe(meal));let kind='d',bytes;
 try{bytes=await shareLinkBytes(new Blob([text]).stream().pipeThrough(new CompressionStream('deflate-raw')))}catch(_){kind='p';bytes=new TextEncoder().encode(text)}
 let raw='';for(let i=0;i<bytes.length;i+=8192)raw+=String.fromCharCode(...bytes.subarray(i,i+8192));
 const page=window.location.pathname.replace(/\/$/,'/index.html');return window.location.origin+page+'?shared=1#'+kind+btoa(raw).replace(/\+/g,'-').replace(/\//g,'_').replace(/=+$/,'')+'z';
}
function hasSharedLink(text){return /[?&]shared=1(?:#|$|\s)/.test(String(text||''))}
/* The recipe inside a link (or a message with one in it), as an import item. Throws when the link is damaged. */
async function readSharedLink(text){
 try{
  const [,kind,data]=String(text||'').match(/[?&]shared=1#([dp])([A-Za-z0-9_-]+)z(?![A-Za-z0-9_-])/);if(data.length>SHARE_LINK_MAX)throw 0;
  let bytes=Uint8Array.from(atob(data.replace(/-/g,'+').replace(/_/g,'/')),c=>c.charCodeAt(0));if(kind==='d'){if(typeof DecompressionStream!=='function')throw Error('old');bytes=await shareLinkBytes(new Blob([bytes]).stream().pipeThrough(new DecompressionStream('deflate-raw')),SHARE_LINK_MAX)}
  const r=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(bytes)),str=(v,max)=>typeof v==='string'||typeof v==='number'?String(v).replace(/[\u0000-\u0008\u000b-\u001f\u202a-\u202e\u2066-\u2069]/g,'').trim().slice(0,max):'',list=v=>Array.isArray(v)?v.slice(0,500):[],mins=v=>{const n=recipeImportMinutes(str(v,40));return n>0&&n<=100000?n:''};
  const name=str(r?.n,300);if(r?.v!==1||!name)throw 0;const serves=Math.round(Number(str(r.s,10)));
  return {name,ingredients:list(r.i).map(x=>str(x,1000)).filter(Boolean),instructions:list(r.d).map(x=>Array.isArray(x)?{type:'section',text:str(x[0],500)}:{type:'step',text:str(x,8000)}).filter(x=>x.text),notes:str(r.o,30000),
   prep:mins(r.p),cook:mins(r.c),total:mins(r.t),marinate:str(r.m,60),servings:serves>=1&&serves<=999?serves:'',url:recipeReferenceUrl(str(r.u,3000))};
 }catch(error){throw Error(error?.message==='old'?'This browser is too old to open a shared recipe. Update it and try again.':'This recipe link is not complete. It may have been cut off on the way. Ask for it again, or for the recipe as text.')}
}
function sharedLinkMeal(item){
 const record={name:item.name,labels:[],groceryDefaultAll:true,groceryStaplesOff:true,url:item.url,originalRecipeUrl:item.url,ingredients:item.ingredients,instructions:item.instructions,notes:item.notes,prep:item.prep,cook:item.cook,total:item.total,marinate:item.marinate,cat:'',clippedRecipe:true,rotation:!appPlansMeals()};
 if(item.servings)record.servings=item.servings;return record;
}
/* An iPhone opens links in Safari, which keeps its own recipes apart from the app on the Home Screen */
function sharedLinkNeedsCopy(){return navigator.standalone===false&&navigator.maxTouchPoints>1}
function showSharedRecipe(item,link=''){
 const d=compactMealDialog(item.name,'Shared recipe: '+item.name);d.shade.classList.add('shared-recipe');const body=document.createElement('div');body.className='shared-recipe-body';body.tabIndex=0;body.setAttribute('role','group');body.setAttribute('aria-label','Recipe');
 const add=(tag,text,cls='',into=body)=>{const e=document.createElement(tag);if(cls)e.className=cls;e.textContent=text;into.append(e);return e},mins=n=>time(n);
 add('p','Someone shared this recipe with you.','muted');
 const same=savedRecipeWithUrl(item.url)||meals.find(m=>!m.deletedRecipe&&!m.temporaryMeal&&!m._scheduledEditorDraft&&String(m.name||'').trim().toLowerCase()===item.name.toLowerCase());
 if(same)add('p','You already have this recipe'+(String(same.name||'').trim().toLowerCase()===item.name.toLowerCase()||!same.name?'':', named '+same.name)+'. Saving adds a second copy.','shared-recipe-have');
 const facts=[item.servings&&'Serves '+item.servings,item.prep&&mins(item.prep)+' prep',item.cook&&mins(item.cook)+' cook',item.total&&mins(item.total)+' total',item.marinate&&(/^\d+$/.test(item.marinate)?mins(Number(item.marinate)):item.marinate)+' marinate'].filter(Boolean);if(facts.length)add('p',facts.join(' · '),'shared-recipe-facts');
 add('h2','Ingredients');if(item.ingredients.length){const ul=add('ul','');for(const line of item.ingredients)add('li',line,'',ul)}else add('p','No ingredients.','muted');
 add('h2','Steps');let ol=null;for(const step of item.instructions){if(step.type==='section'){add('h3',step.text);ol=null;continue}ol??=add('ol','');add('li',step.text,'',ol)}if(!item.instructions.length)add('p','No steps.','muted');
 if(item.notes){add('h2','Notes');add('p',item.notes,'shared-recipe-notes')}
 if(item.url){const a=add('a','View original recipe','recipe-original');a.href=item.url;a.target='_blank';a.rel='noopener noreferrer'}
 const foot=document.createElement('div');foot.className='shared-recipe-foot';const button=(label,cls,run)=>{const b=add('button',label,cls,foot);b.type='button';b.onclick=run};
 const save=async()=>{d.close();await groupHistorySettled;saveSharedRecipe(item)};
 if(link&&sharedLinkNeedsCopy()){
  add('p','Is Smorgas Board on your Home Screen? Tap Copy for the app. Then in the app, tap + on Recipes and Paste text.','muted',foot);
  button('Save here','onboarding-secondary',save);button('Copy for the app','onboarding-primary',async()=>aiToast(await copyAskAiText(link)?'Copied. Now open Smorgas Board from your Home Screen.':'Could not copy the recipe.'));
 }else{button('Not now','onboarding-secondary',()=>d.close());button('Save to my recipes','onboarding-primary',save)}
 d.box.append(body,foot);return d;
}
function saveSharedRecipe(item){
 if(isOnboardingZeroState()){/* a new person: the recipe waits in setup with the ones they bring in, so setup still runs */
  if(!obFlow){resetObFlow();loadObDraft()}const raw=setupSlimItem({...item,recipeIngredient:item.ingredients,recipeInstructions:item.instructions});obFlow.imported=[...(obFlow.imported||[]),raw];obFlow.singles.add(raw);saveObDraft();renderOnboardingWelcome();aiToast('Saved. It will be with your recipes when setup is done.');return}
 const undoBase=history.length;snapshot();const meal={...sharedLinkMeal(item),id:id++};meals.push(meal);persist();render();openSavedMealRecipe(meal,null);showServingUndoToast('Saved to Clipped recipes',()=>{if(recipeViewer?.mealId===String(meal.id)&&!meals.includes(meal))closeRecipeViewer()},null,undoBase);if(typeof stackAppToasts==='function')stackAppToasts();
}
async function openSharedLink(text){
 let item;try{item=await readSharedLink(text)}catch(error){showAppMessage(error.message);return false}
 if(recipeViewer&&typeof closeRecipeViewer==='function')closeRecipeViewer();showSharedRecipe(item,String(text).match(/https?:\/\/[^\s<>"]+/i)?.[0]||'');return true;
}
async function sendRecipeLink(meal,link){
 const url=await link,name=String(meal.name||'Recipe').trim(),copy=async()=>aiToast(await copyAskAiText(url)?'Link copied. Paste it into a message.':'Could not copy the link.');
 if(typeof navigator.share!=='function')return copy();
 try{await navigator.share({title:name,text:name+'\nOpen it in Smorgas Board:',url})}catch(e){if(e?.name!=='AbortError')await copy()}
}
function shareRecipe(meal){
 const from=document.activeElement,link=shareRecipeLink(meal),d=compactMealDialog('Share recipe','Share recipe',{sheet:true});d.box.classList.add('meal-options-compact','share-recipe-sheet');d.box.querySelector('h3,strong')?.classList.add('meal-options-recipe-title');d.box.querySelector('button')?.setAttribute('aria-label','Close share recipe');
 const row=(icon,label,note,action)=>{const b=document.createElement('button');b.type='button';b.className='smallbtn meal-full-action meal-option-row more-option-row';b.innerHTML='<svg viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'+icon+'</svg><span class="more-option-text"><span class="more-option-label"></span><span class="muted share-recipe-note"></span></span>';b.querySelector('.more-option-label').textContent=label;b.querySelector('.share-recipe-note').textContent=note;b.onclick=()=>d.run(()=>{from?.isConnected&&from.focus?.({preventScroll:true,focusVisible:false});return action()});d.box.append(b);return b};
 const send=row('<path d="M10 13a5 5 0 0 0 7.1 0l3-3a5 5 0 0 0-7.1-7.1l-1.7 1.7M14 11a5 5 0 0 0-7.1 0l-3 3a5 5 0 0 0 7.1 7.1l1.7-1.7"/>','Send a link','They tap it and save the recipe',()=>sendRecipeLink(meal,link));
 row('<path d="M5 6h14M5 12h14M5 18h9"/>','Send as text','To read or paste anywhere',()=>typeof navigator.share==='function'?sendRecipeToApp(meal):copyRecipeText(meal));
 link.then(url=>{if(url.length>SHARE_LINK_LONG)send.querySelector('.share-recipe-note').textContent='This recipe is long, so some apps may cut the link off'});
}
/* S432: Create spice mix for this recipe. Muted when it has too few spices; a recipe with a mix opens it, one with the same spices as a saved mix uses that */
function spiceMixOptionRow(meal,row){
 if(meal.temporaryMeal||meal.leftoversCard||meal.freezerOf||spiceMixNamed(meal))return;
 const real=meals.find(m=>String(m.id)===String(meal.id));if(!real)return;
 const mix=spiceMixesFor(real)[0];if(mix){row('mix','Open spice mix','recipe-spice-mix',()=>openLinkedRecipeTab(mix),[mix.name||'',spiceMixIsMade(mix)?'':'not made yet'].filter(Boolean).join(', '));return}
 const cand=spiceMixCandidate(real);if(cand)cand.match=spiceMixMatch(real,cand);
 if(cand?.match)row('mix','Use saved spice mix','recipe-spice-mix',()=>openSpiceMixReview([cand]),cand.match.mix.name||'');
 else row('mix','Create spice mix','recipe-spice-mix',cand&&(()=>openSpiceMixReview([cand])),cand?'':'Not enough dry spices in one step');
}
/* v1069 (S329): the recipe page's three dots. Same order as the icon row it replaces, the stars last */
function openRecipeOptions(view,meal,multiplier,more){
 cancelRecipeAdvance(view);const viewOther=viewingOtherVersion(meal),live=()=>meals.find(m=>String(m.id)===String(meal.id))||meal,mix=!!meal.spiceMix,d=compactMealDialog(meal.name||'Untitled meal','Recipe options',{sheet:true});
 d.box.classList.add('meal-options-compact','recipe-options-sheet');d.box.querySelector('h3,strong')?.classList.add('meal-options-recipe-title');d.box.querySelector('button')?.setAttribute('aria-label','Close recipe options');
 const fill=(el,kind,label,note)=>{setRecipeToolbarIcon(el,kind,label);el.title='';el.classList.add('more-option-row');const text=document.createElement('span'),name=document.createElement('span');text.className='more-option-text';name.className='more-option-label';name.textContent=label;text.append(name);if(note){const small=document.createElement('span');small.className='more-option-note';small.textContent=note;text.append(small);el.setAttribute('aria-label',label+', '+note)}el.append(text);d.box.append(el);return el};
 /* the menu's own Back step goes first, so the window a row opens is not closed with it */
 const row=(kind,label,cls,action,note='')=>{const b=document.createElement('button');b.type='button';b.className='smallbtn meal-full-action meal-option-row '+cls;fill(b,kind,label,note);b.disabled=!action;b.onclick=()=>d.run(async()=>{await groupHistorySettled;if(recipeViewer!==view)return;if(more.isConnected)more.focus({preventScroll:true,focusVisible:false});return action()});return b};
 if(!viewOther)row('edit','Edit recipe','recipe-edit',()=>openViewedRecipeEditor());
 if(!mix){
  const serves=recipeServingsLine(meal,multiplier)?.textContent||'',times=Number(multiplier)>0&&Number(multiplier)!==1?formatRecipeQuantity(multiplier)+'× the recipe':'';
  row('scale','Scale recipe','recipe-scale',()=>openViewerScale(view,meal,multiplier),[serves,times].filter(Boolean).join(' · '));
  if(!viewOther)spiceMixOptionRow(meal,row);/* S432 */
  if(favoriteApplies(meal)&&!favoriteOnCard(meal)){const on=live().favorite===true;row('heart',on?'Remove from favorites':'Add to favorites','recipe-favorite'+(on?' is-set':''),()=>toggleRecipeFavorite(live()))}/* S433: only where the recipe's own card has no Favorite */
  if(!viewOther&&(typeof aiFeaturesOn!=='function'||aiFeaturesOn()))row('sparkle','Ask AI about this recipe','recipe-ask-ai',()=>openAiRecipeMenu(meal));
  if(!viewOther&&live().needsTweaking!==true)row('adjust','Needs Adjusting','recipe-adjust-icon',()=>openNeedsTweaking(live(),null));/* S433: once marked, the note under the name (or the yellow icon in the top bar) opens it */
 }
 row('share','Share recipe','recipe-share',()=>shareRecipe(meal));
 if(!meal.leftoversCard)row('print','Print recipe','recipe-print',view.linkEdit?null:()=>printRecipe(view,meal,multiplier));/* S489 */
 if(!mix&&!viewOther&&!meal.temporaryMeal&&!meal.leftoversCard)row('calendar','Schedule recipe','recipe-schedule',()=>openScheduleMealDialog(meal,view.context?.planId));
 const stars=recipeViewStars(meal);if(stars){const rate=document.createElement('div');fill(rate,'star','Rating');rate.removeAttribute('aria-label');rate.classList.add('recipe-rating-row');rate.append(stars)}/* tapping a star keeps the menu open */
 row('film','See what this page does','recipe-video',()=>openPageVideo('recipe'));/* O58: the same row the other pages have under the ? */
 if(recipeTipsHidden(view))row('tip','Show tips','recipe-show-tips',()=>showRecipeTips());/* S387: a recipe covers the ?, so its tips come back from here; last of all (S433) */
 centerMoreRows(d.box);
 d.box.querySelector('button')?.focus({preventScroll:true,focusVisible:false});/* so Escape closes the menu, not the recipe */
}
function buildRecipeTitleHeader(view,meal,multiplier){
 const header=document.createElement('div');header.className='recipe-header';

 const collapse=document.createElement('button');collapse.type='button';collapse.className='recipe-collapse-toggle recipe-collapse-hide';collapse.innerHTML='<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m6 9 6 6 6-6"/></svg>';collapse.setAttribute('aria-label','Hide recipe tools');collapse.setAttribute('aria-expanded','true');collapse.onclick=()=>toggleRecipeHeaderCollapse(true);header.append(collapse);
 const title=document.createElement('h1');title.textContent=meal.name||'Untitled meal';if(!viewingOtherVersion(meal))holdToEdit(title,()=>openViewedRecipeEditor());
 const actions=document.createElement('div');actions.className='recipe-title-actions';
 /* v1069 (S329, her ask 2026-12-27 6:40 AM): the icons, Serves and the stars that sat under the name are in one labeled bottom menu */
 view.cancelScaleDraft=()=>{};view.scaleCleanup=()=>{};
 const more=document.createElement('button');more.type='button';more.className='recipe-header-icon recipe-more';setRecipeToolbarIcon(more,'more','Recipe options');more.setAttribute('aria-haspopup','dialog');view.openOptions=from=>openRecipeOptions(view,meal,multiplier,from);more.onclick=()=>view.openOptions(more);actions.append(more);
 header.append(title,actions);view.content.append(header);
 // A recipe updated by Ask AI keeps its other version (2026-11-19): one quiet line to switch or discard it.
 if(meal.aiAltVersion){const nums=recipeVersionNumbers(meal),other=viewingOtherVersion(meal),version=document.createElement('div');version.className='recipe-version-note'+(other?' is-other':'');
  const text=document.createElement('span');text.className='recipe-version-text';text.textContent=other?'Viewing '+recipeVersionLabel(meal,nums.other,true)+' (not your default)':recipeVersionLabel(meal,nums.def);
  const link=document.createElement('button');link.type='button';link.className='recipe-version-link';link.textContent=other?'Back to '+recipeVersionLabel(meal,nums.def,true):'View '+recipeVersionLabel(meal,nums.other,true);link.onclick=()=>{setViewingOtherVersion(meal,!other);if(recipeViewer)renderRecipeViewer()};
  const more=document.createElement('button');more.type='button';more.className='recipe-version-more';more.setAttribute('aria-label','Version options');more.innerHTML='<svg viewBox="0 0 24 24" width="22" height="22" fill="currentColor" aria-hidden="true"><circle cx="5" cy="12" r="1.9"/><circle cx="12" cy="12" r="1.9"/><circle cx="19" cy="12" r="1.9"/></svg>';more.onclick=()=>{rememberRecipeVersionScroll(meal);openRecipeVersionDialog(meal,()=>{if(recipeViewer)renderRecipeViewer()})};
  const sep=document.createElement('span');sep.className='recipe-version-sep';sep.textContent=' · ';if(other){const line2=document.createElement('span');line2.className='recipe-version-line2';line2.append(link,more);version.append(text,line2)}else version.append(text,sep,link,more);view.content.append(version)}
 {const waiting=typeof recipeWaitingLine==='function'?recipeWaitingLine(meal):null;if(waiting){view.content.append(waiting);const note=waiting.previousElementSibling;if(note?.classList.contains('recipe-version-note')&&typeof ResizeObserver==='function')new ResizeObserver(()=>waiting.style.setProperty('--waiting-note-height',note.offsetHeight+(note.classList.contains('is-other')?4:-7)+'px')).observe(note)}}/* v744 (S87), v748: pinned below the version note */
}

/* S282: above Ingredients while amounts are shown in other units; the button goes back to the recipe's own */
function recipeUnitsLine(view,meal,shown,multiplier){
 const mode=recipeUnitsMode(meal);if(!mode||view.linkEdit)return null;
 const any=(shown.ingredients||[]).some(line=>ingredientUnitText(line,multiplier,mode)),cups=mode==='cups',name=mode==='us'?'cups and ounces':'grams and ml';
 const p=document.createElement('p');p.className='recipe-units-line';const text=document.createElement('span');text.textContent=any?(cups?'Cups and spoons in ':'Shown in ')+name+'.':cups?'No cups or spoons here to change.':'No amounts here to show in '+name+'.';
 const back=document.createElement('button');back.type='button';back.className='recipe-version-link';back.textContent='Change back';back.onclick=()=>{const live=meals.find(m=>String(m.id)===String(meal.id));if(live)setRecipeUnitsMode(live,'');if(recipeViewer)renderRecipeViewer()};
 p.append(text,back);return p;
}
function previewViewedScale(view,value){for(const tab of view.tabCache?.values?.()||[])if(!tab.context&&tab.mealId===view.mealId)tab.previewScale=value;view.previewScale=value}
function openViewerScale(view,meal,current){
 const real=meals.find(m=>String(m.id)===String(view.mealId))||meal,context=view.context?{...view.context}:null,parent=context?sideParentFor(context):null;
 if(!context&&view.eventSize?.mealId===String(real.id)){/* O67: a meal planned on a day of an event keeps its own amount */openRecipeScaleWindow({meal:real,current,oneMeal:true,noSwitches:true,showUnits:true,onApply:value=>view.eventSize.apply(value),onDone:()=>{previewViewedScale(view,view.eventSize.size());view.contentChanged=true;renderRecipeViewer()}});return}
 openRecipeScaleWindow({meal:real,context,parent,current,weekDefault:true,onDone:()=>{for(const tab of view.tabCache?.values?.()||[])if(!tab.context&&tab.mealId===String(real.id))delete tab.previewScale;delete view.previewScale;view.contentChanged=true;renderRecipeViewer()}});
}
function recipeLinkMessage(view,message){
 if(view.linkEdit)view.linkEdit.message=message;else view.linkNotice=message;
 renderRecipeViewer();
}
function beginRecipeLinkEdit(view,token){
 if(recipeViewer!==view)return;
 if(view.linkEdit){
  const draft=view.linkEdit,meal=meals.find(m=>String(m.id)===view.mealId);if(draft.step===token)return;
  if(!meal||!recipeAssociationItems(meal).steps.some(step=>step.token===token))return;
  draft.pending[draft.step]=draft.automatic?null:[...draft.selected];
  const saved=draft.pending[token],manual=validRecipeIngredientLinks(meal).find(link=>link.step===token);
  draft.all=false;draft.step=token;draft.automatic=saved===null||saved===undefined&&!manual;
  draft.selected=new Set(saved===undefined?recipeIngredientMatches(meal).get(token)||[]:saved===null?recipeIngredientMatches({...meal,ingredientStepLinks:validRecipeIngredientLinks(meal).filter(link=>link.step!==token&&draft.pending[link.step]!==null)}).get(token)||[]:saved);
  draft.message='';draft.reveal=true;view.linkLayoutTransition=true;renderRecipeViewer();return;
 }
 const meal=meals.find(m=>String(m.id)===view.mealId);if(!meal)return;
 const items=recipeAssociationItems(meal);
 if(!items.steps.some(s=>s.token===token)){recipeLinkMessage(view,'This step repeats identically. Make it distinct in Edit Recipe before adding links.');return}
 cancelRecipeAdvance(view);view.cancelIngredientSync?.();
 for(const pane of view.content.querySelectorAll('.recipe-pane'))pane.scrollTo({top:pane.scrollTop,behavior:'instant'});
 const links=validRecipeIngredientLinks(meal),manual=links.find(l=>l.step===token);
 view.linkNotice='';view.linkEdit={pending:{},step:token,automatic:!manual,selected:new Set(recipeIngredientMatches(meal).get(token)||[]),originalLinks:JSON.stringify(links),content:JSON.stringify(cookingItemTokens(meal)),message:'',reveal:true};
 view.linkLayoutTransition=true;renderRecipeViewer();
}
function recipeLinkEditChanged(view){/* v818 (S178): would Save change the saved links? */const draft=view?.linkEdit;if(!draft)return false;const meal=meals.find(m=>String(m.id)===view.mealId);if(!meal)return false;const pending={...draft.pending,[draft.step]:draft.automatic?null:[...draft.selected]};const links=validRecipeIngredientLinks(meal).filter(link=>!Object.hasOwn(pending,link.step));for(const [step,ingredients]of Object.entries(pending))if(ingredients!==null)links.push({step,ingredients});return JSON.stringify(validRecipeIngredientLinks(meal,links))!==draft.originalLinks}
async function settleRecipeLinkEditBeforeClose(view){/* v818 (S178): no changes = just close; changes = ask (check saves, trash discards, X stays) */if(!view?.linkEdit)return true;if(view.linkCloseAsking)return false;if(!recipeLinkEditChanged(view)){finishRecipeLinkEdit(false);return true}view.linkCloseAsking=true;try{const ask=appDialog('Save changes before closing?',null,'yesnocancel');const shade=[...document.querySelectorAll('[role=dialog]')].filter(d=>d.textContent.startsWith('Save changes before closing?')).pop();(shade?.parentElement===document.body?shade:shade?.parentElement)?.style.setProperty('z-index','37000');/* above the recipe viewer */const answer=await ask;if(answer===null||recipeViewer!==view||!view.linkEdit)return false;finishRecipeLinkEdit(answer===true);return !view.linkEdit}finally{view.linkCloseAsking=false}}
function finishRecipeLinkEdit(save){
 const view=recipeViewer,draft=view?.linkEdit;if(!draft)return;
 const meal=meals.find(m=>String(m.id)===view.mealId);
 if(save){
  if(!meal||JSON.stringify(cookingItemTokens(meal))!==draft.content||JSON.stringify(validRecipeIngredientLinks(meal))!==draft.originalLinks){recipeLinkMessage(view,'The recipe changed while these links were being edited. Cancel and reopen the links to review the updated recipe.');return}
  draft.pending[draft.step]=draft.automatic?null:[...draft.selected];
  const links=validRecipeIngredientLinks(meal).filter(link=>!Object.hasOwn(draft.pending,link.step));
  for(const [step,ingredients]of Object.entries(draft.pending))if(ingredients!==null)links.push({step,ingredients});
  const validated=validRecipeIngredientLinks(meal,links);
  if(validated.length!==links.length){recipeLinkMessage(view,'These ingredient links are no longer valid. Cancel and reopen the links to review them.');return}
  if(JSON.stringify(validated)!==draft.originalLinks){
   const members=new Set(sharedRecipeMembers(meal));if([...members].some(copy=>JSON.stringify(validRecipeIngredientLinks(copy,validated))!==JSON.stringify(validated))){recipeLinkMessage(view,'Shared copies have different ingredients or instructions. Update their recipe content before saving shared step links.');return}
   try{localStorage.setItem('mealRotationDataV1',JSON.stringify({cats,active,meals:meals.map(m=>members.has(m)?{...m,ingredientStepLinks:validated}:m)}))}
   catch(e){recipeLinkMessage(view,'Ingredient links could not be saved. Your draft and previous saved recipe are unchanged. Free some browser storage and try again.');return}
   snapshot();assignSharedRecipeFields(meal,{ingredientStepLinks:validated});view.contentChanged=true;
  }
 }
 // Associations affect future instruction actions, never existing session marks.
 const matches=meal?recipeIngredientMatches(meal):new Map();
 view.syncMatches=matches;view.syncMatchSignature=meal?JSON.stringify([meal.ingredients,meal.instructions,meal.ingredientStepLinks]):'';
 const state=view.ingredientSyncState||(view.ingredientSyncState={suspended:false,lastStep:null,tokens:[]});
 state.lastStep=draft.step;state.tokens=matches.get(draft.step)||[];view.syncPinnedStep=draft.step;view.syncGeometryHold=true;view.syncWasEnabled=recipeGuidanceEnabled();view.syncRequested=false;
 view.linkEdit=null;view.linkLayoutTransition=true;renderRecipeViewer();
 const selected=[...view.content.querySelectorAll('.recipe-instructions-pane [data-cooking-token]')].find(el=>el.dataset.cookingToken===draft.step);selected?.focus({preventScroll:true});
}
/* v1153 (S408, her report): Use Automatic Matching puts EVERY step back to automatic, not only the open one: steps left with no ingredients by hand stayed
   'None for step 3' while she thought the whole recipe was redone. Nothing is saved before the check; X keeps the earlier links, and Undo brings them back. */
function useAutomaticRecipeLinks(){
 const view=recipeViewer,draft=view?.linkEdit,meal=meals.find(m=>String(m.id)===view?.mealId);if(!draft||!meal)return;
 draft.pending=Object.fromEntries(recipeAssociationItems(meal).steps.map(step=>[step.token,null]));draft.automatic=true;draft.all=true;draft.selected=new Set(recipeIngredientMatches({...meal,ingredientStepLinks:[]}).get(draft.step)||[]);draft.message='';draft.reveal=true;renderRecipeViewer();view.cover.querySelector('.recipe-link-automatic')?.focus({preventScroll:true});
}
function clearRecipeLinkGestures(view){
 view.linkGestureEvents?.abort();view.linkGestureEvents=null;
 for(const timer of view.linkGestureTimers||[])clearTimeout(timer);view.linkGestureTimers=new Set();
}
function bindRecipeStepLongPress(view,button,token){
 if(!view.linkGestureEvents)view.linkGestureEvents=new AbortController();
 const signal=view.linkGestureEvents.signal;let timer=null,start=null,held=false,moved=false;
 const stop=()=>{clearTimeout(timer);view.linkGestureTimers?.delete(timer);timer=null;button.classList.remove('hold-edit-held')};
 button.addEventListener('pointerdown',e=>{
  if(e.button!==0)return;stop();start={x:e.clientX,y:e.clientY};held=false;moved=false;
  timer=setTimeout(()=>{held=true;view.linkGestureTimers?.delete(timer);view.suppressLinkGestureClick=true;button.classList.add('hold-edit-held');navigator.vibrate?.(15);/* S346: opens on letting go */},holdMs());view.linkGestureTimers.add(timer);
 },{signal});
 button.addEventListener('pointermove',e=>{if(start&&Math.hypot(e.clientX-start.x,e.clientY-start.y)>16){moved=true;held=false;stop()}},{signal,passive:true});
 button.addEventListener('pointerup',e=>{
  stop();if(!start)return;start=null;
  if(held||moved){e.preventDefault();e.stopPropagation();view.suppressLinkGestureClick=true;if(held&&!moved)beginRecipeLinkEdit(view,token)}
  held=false;
 },{signal});
 button.addEventListener('pointerleave',()=>{stop();start=null;held=false},{signal});
 button.addEventListener('pointercancel',()=>{stop();if(held)view.suppressLinkGestureClick=false;start=null;held=false},{signal});
 button.addEventListener('contextmenu',e=>e.preventDefault(),{signal});
}
function buildRecipeLinkIngredient(view,item,meal,multiplier,session){
 const label=document.createElement('label');label.className='cooking-item recipe-link-ingredient';label.dataset.cookingToken=item.token;
 label.classList.toggle('cooking-complete',!!session?.ingredients.includes(item.token));
 const text=document.createElement('span');fillIngredientText(text,item.text,multiplier,meal);
 if(syncIngredientHeading(item.text)){label.append(text);return label}
 const allowed=view.linkIngredientTokens.has(item.token),input=document.createElement('input');input.type='checkbox';input.checked=view.linkEdit.selected.has(item.token);input.disabled=!allowed;
 input.setAttribute('aria-label',text.textContent);if(!allowed)input.title='Make repeated ingredient lines distinct in Edit Recipe before linking them.';
 input.onchange=()=>{if(input.checked)view.linkEdit.selected.add(item.token);else view.linkEdit.selected.delete(item.token);view.linkEdit.automatic=false;view.linkEdit.all=false;view.linkEdit.message='';view.cover.querySelector('.recipe-link-edit-bar [role="status"]')?.remove();const automatic=view.cover.querySelector('.recipe-link-automatic');automatic?.setAttribute('aria-pressed','false');const panes=view.content.querySelectorAll('.recipe-pane');if(recipeViewingMode()==='split')markRecipeLinkStep(panes[0],panes[1],view.linkEdit.step,false,false)};
 label.append(input,text);return label;
}
function renderRecipeLinkBar(view){
 view.cover.querySelector('.recipe-link-edit-bar')?.remove();if(!view.linkEdit)return;
 const bar=document.createElement('div');bar.className='recipe-link-edit-bar';bar.setAttribute('role','toolbar');bar.setAttribute('aria-label','Edit ingredient links');
 for(const [kind,label,save] of [['save','Save ingredient links',true],['close','Cancel ingredient links',false]]){
  const b=document.createElement('button');b.type='button';b.className='recipe-header-icon';setRecipeToolbarIcon(b,kind,label);b.onclick=()=>finishRecipeLinkEdit(save);bar.append(b);
  if(save){const automatic=document.createElement('button');automatic.type='button';automatic.className='recipe-link-automatic';automatic.textContent='Use Automatic Matching';automatic.setAttribute('aria-pressed',String(view.linkEdit.automatic));automatic.onclick=useAutomaticRecipeLinks;bar.append(automatic)}
 }
 if(view.linkEdit.message){const message=document.createElement('p');message.className='recipe-link-message';message.setAttribute('role','status');message.textContent=view.linkEdit.message;message.style.cssText='position:absolute;bottom:100%;left:0;right:0;margin:0;padding:8px 20px;background:#fff;border-top:1px solid #dce2e9';bar.append(message)}
 view.cover.append(bar);
}
function restoreRecipeLinkViewport(view,ingredientsPane,instructionsPane,coverScroll,paneScroll){
 if(!view.linkLayoutTransition)return;view.linkLayoutTransition=false;
 const split=view.cover.classList.contains('recipe-split');
 if(split&&(paneScroll[0]||0)>ingredientsPane.scrollHeight-ingredientsPane.clientHeight){
  let tail=ingredientsPane.querySelector('.recipe-link-ingredient-tail');if(!tail){tail=document.createElement('div');tail.className='recipe-link-ingredient-tail';tail.setAttribute('aria-hidden','true');ingredientsPane.append(tail)}
  const trial=Math.max(view.linkIngredientTailSpace||0,ingredientsPane.clientHeight);tail.style.height=trial+'px';view.linkIngredientTailSpace=Math.max(view.linkIngredientTailSpace||0,Math.ceil(trial+(paneScroll[0]||0)+ingredientsPane.clientHeight-ingredientsPane.scrollHeight));tail.style.height=view.linkIngredientTailSpace+'px';
 }
 const pane=split?instructionsPane:view.cover;
 const desired=pane===view.cover?coverScroll:paneScroll[1]||0;
 if(desired>pane.scrollHeight-pane.clientHeight){
  let tail=instructionsPane.querySelector('.recipe-link-scroll-tail');if(!tail){tail=document.createElement('div');tail.className='recipe-link-scroll-tail';tail.setAttribute('aria-hidden','true');instructionsPane.append(tail)}
  const trial=Math.max(view.linkTailSpace||0,pane.clientHeight);tail.style.height=trial+'px';view.linkTailSpace=Math.max(view.linkTailSpace||0,Math.ceil(trial+desired+pane.clientHeight-pane.scrollHeight));tail.style.height=view.linkTailSpace+'px';
 }
 ingredientsPane.scrollTop=paneScroll[0]||0;instructionsPane.scrollTop=paneScroll[1]||0;view.cover.scrollTop=coverScroll;
}

function needsTweakingIconSvg(){return '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 7v6m0 4h.01" stroke-linecap="round"/></svg>'}
function needsTweakingIndicator(meal,updated=null){
 if(meal.needsTweaking!==true)return null;
 const button=document.createElement('button');button.type='button';button.className='needs-tweaking-icon';button.innerHTML=needsTweakingIconSvg();button.title='Needs Adjusting: '+(meal.name||'Recipe');button.setAttribute('aria-label',button.title);
 // Keep taps and swipes entirely separate from the recipe-name/row gestures.
 for(const event of ['pointerdown','pointerup','touchstart','touchend','dblclick'])button.addEventListener(event,e=>e.stopPropagation());
 button.onclick=e=>{e.preventDefault();e.stopPropagation();const current=meals.find(m=>String(m.id)===String(meal.id));if(current?.needsTweaking===true)openNeedsTweaking(current,updated)};return button;
}
function appendNeedsTweakingIndicator(parent,meal,updated=null){const icon=needsTweakingIndicator(meal,updated);if(icon)parent.append(icon)}
function refreshNeedsTweakingViews(updated){
 renderList();updated?.();
 const view=recipeViewer;if(!view)return;
 // Tracking changes do not invalidate an occurrence, its progress, or its scale.
 view.contentChanged=true;renderRecipeViewer();
}
// Existing records are group memberships. Only linkGroup proves shared identity;
// linkedMealIds are serving relationships, and names/source URLs are not identity.
const RECIPE_MEMBERSHIP_FIELDS=new Set(['id','cat','rotation','recipeStatus','upNextStar','linkGroup','rotationPromotionPriority','rotationSectionPromotion']);
function sharedRecipeMembers(meal,library=meals){return meal?library.filter(m=>String(m.id)===String(meal.id)||!!meal.linkGroup&&m.linkGroup===meal.linkGroup):[]}
function sharedRecipeChanges(before,after){const patch={};for(const key of new Set([...Object.keys(before),...Object.keys(after)]))if(!RECIPE_MEMBERSHIP_FIELDS.has(key)&&JSON.stringify(before[key])!==JSON.stringify(after[key]))patch[key]=after[key];return patch}
function assignSharedRecipeFields(meal,patch,library=meals){
 const members=sharedRecipeMembers(meal,library);for(const record of members)for(const [key,value]of Object.entries(patch)){if(RECIPE_MEMBERSHIP_FIELDS.has(key))continue;if(value===undefined)delete record[key];else record[key]=JSON.parse(JSON.stringify(value))}return members;
}
function selectedSharedRecipeIds(ids,library=meals){const selected=new Set(ids.map(String));for(const record of library)if(selected.has(String(record.id)))for(const peer of sharedRecipeMembers(record,library))selected.add(String(peer.id));return [...selected]}
function recipeIdentityCount(ids){const selected=new Set(ids.map(String));return new Set(meals.filter(m=>selected.has(String(m.id))).map(m=>m.linkGroup?'shared:'+m.linkGroup:'recipe:'+String(m.id))).size}
// Shared group-name validation and the same append-to-cats operation as Add group.
function validateNewMealGroupName(value,groups=cats){
 const name=String(value||'').trim();if(!name)throw Error('Enter a group name.');if(groups.some(cat=>cat.toLocaleLowerCase()===name.toLocaleLowerCase()))throw Error('A group with this name already exists.');
 return name;
}
function createMealGroup(value){
 const name=validateNewMealGroupName(value);
 const before=captureState(),next=[...cats,name];localStorage.setItem('mealRotationDataV1',JSON.stringify({cats:next,active,meals}));cats=next;snapshot(before);return name;
}

function assignRecipeTweaking(meal,marked,note=''){
 assignSharedRecipeFields(meal,{needsTweaking:marked?true:undefined,needsTweakingNote:marked?String(note).trim():undefined})
}
function removeRecipeNeedsTweaking(meal,updated=null,onRemoved=null){
 if(recipeViewer?.linkEdit){recipeLinkMessage(recipeViewer,'Save or cancel ingredient links before removing Needs Adjusting.');return false}
 if(!meals.includes(meal))return false;
 snapshot();assignRecipeTweaking(meal,false);persist();onRemoved?.();refreshNeedsTweakingViews(updated);showServingUndoToast('Needs Adjusting removed');return true;/* v927: no question first */
}
function recipeTweakingAction(text,action){const button=document.createElement('button');button.type='button';button.className='recipe-tweaking-action';button.textContent=text;button.onclick=e=>{e.preventDefault();e.stopPropagation();action()};return button}
function recipeTweakingEditAction(action){const button=recipeTweakingAction('Edit note',action);button.classList.add('recipe-tweaking-edit');const svg=document.createElementNS('http://www.w3.org/2000/svg','svg');svg.setAttribute('viewBox','0 0 24 24');svg.setAttribute('aria-hidden','true');svg.innerHTML=appIconSvg.rename;button.prepend(svg);return button}
function recipeTweakingTrash(action){const button=document.createElement('button');button.type='button';button.className='recipe-tweaking-trash';setIconButton(button,'delete','Remove Needs Adjusting');button.onclick=e=>{e.preventDefault();e.stopPropagation();action()};return button}
function recipeTweakingHeading(meal,remove,id=null){
 const header=document.createElement('div');header.className='recipe-tweaking-header';
 const heading=document.createElement('div');heading.className='recipe-tweaking-heading';if(id)heading.id=id;
 if(meal.needsTweaking===true)heading.innerHTML=needsTweakingIconSvg();const title=document.createElement('span');title.textContent='Needs Adjusting';heading.append(title);header.append(heading);
 if(meal.needsTweaking===true)header.append(recipeTweakingTrash(remove));return header;
}
function renderRecipeTweakingStatus(view,meal){
 {const slimName=view.cover.querySelector('.recipe-collapsed-name'),slimTweak=view.cover.querySelector('.recipe-collapsed-tweak');if(slimName)slimName.textContent=meal.name||'Untitled meal';if(slimTweak)slimTweak.hidden=meal.needsTweaking!==true}
 if(meal.needsTweaking!==true)return;
 const tab=view.activeTab,status=document.createElement('section');status.className='recipe-tweaking-status';status.setAttribute('aria-label','Needs Adjusting');
 const header=recipeTweakingHeading(meal,()=>removeRecipeNeedsTweaking(meal));status.append(header);
 let note=null;if(typeof meal.needsTweakingNote==='string'&&meal.needsTweakingNote.trim()){note=document.createElement('p');note.className='recipe-tweaking-note';note.textContent=meal.needsTweakingNote;status.append(note)}
 const edit=()=>{if(!String(getSelection?.()||''))openNeedsTweaking(meal,null,true)};for(const part of [header.querySelector('.recipe-tweaking-heading'),note])if(part){part.classList.add('recipe-tweaking-tap');part.onclick=edit}/* S433: tapping the note opens it, like its pencil */
 const actions=document.createElement('div');actions.className='recipe-tweaking-actions';actions.append(recipeTweakingEditAction(()=>openNeedsTweaking(meal,null,true)));
 const toggle=document.createElement('button');toggle.type='button';toggle.className='recipe-tweaking-toggle';
 function display(){const collapsed=recipeViewPrefs.needsAdjustingCollapsed[String(meal.id)]===true;status.classList.toggle('recipe-tweaking-collapsed',collapsed);if(note)note.hidden=collapsed;header.querySelector('.recipe-tweaking-trash').hidden=collapsed;actions.hidden=collapsed;setRecipeToolbarIcon(toggle,collapsed?'expand':'collapse',collapsed?'Expand Needs Adjusting note':'Collapse Needs Adjusting note');toggle.setAttribute('aria-expanded',String(!collapsed));(collapsed?header:actions).append(toggle)}
 toggle.onclick=e=>{e.preventDefault();e.stopPropagation();recipeViewPrefs.needsAdjustingCollapsed[String(meal.id)]=recipeViewPrefs.needsAdjustingCollapsed[String(meal.id)]!==true;saveRecipeViewPrefs();display()};
 status.append(actions);display();view.content.append(status);
}
// Display preferences do not alter recipe tasks or dated occurrence completions.
const MAKE_AHEAD_DISPLAY_KEY='mealRotationMakeAheadDisplayV1';
let makeAheadDisplayPrefs={showMakeAheadReminders:true,showCompletedToday:false,autoCloseTodo:true,automaticMarinating:false,automaticDefrost:false,automaticSourdough:false,sourdoughFeedDays:2,sourdoughBreadDays:1};
const SOURDOUGH_DAYS_MAX=7,validSourdoughDays=days=>Number.isInteger(days)&&days>=0&&days<=SOURDOUGH_DAYS_MAX;/* S493 */
try{const saved=JSON.parse(localStorage.getItem(MAKE_AHEAD_DISPLAY_KEY)||'null');for(const key of Object.keys(makeAheadDisplayPrefs))if(typeof makeAheadDisplayPrefs[key]==='number'?validSourdoughDays(saved?.[key]):typeof saved?.[key]==='boolean')makeAheadDisplayPrefs[key]=saved[key]}catch(e){}
function saveMakeAheadDisplayPrefs(){try{localStorage.setItem(MAKE_AHEAD_DISPLAY_KEY,JSON.stringify(makeAheadDisplayPrefs))}catch(e){}}
function populateMakeAheadSetting(parent){
 const add=(key,text,container,flip=false)=>{const label=document.createElement('label');label.className='settings-display-option';const check=document.createElement('input');check.type='checkbox';check.setAttribute('role','switch');check.className='preference-switch';check.checked=makeAheadDisplayPrefs[key]!==flip;check.onchange=()=>{makeAheadDisplayPrefs[key]=check.checked!==flip;saveMakeAheadDisplayPrefs();children.hidden=!makeAheadDisplayPrefs.showMakeAheadReminders;drawDays();renderList()};label.append(check,document.createTextNode(text));container.append(label)};
 /* S493: how many days before the meal each sourdough to-do comes; muted while the switch above is off */
 const dayRows=[],drawDays=()=>{for(const row of dayRows)row.redraw()};
 const dayRow=(key,title)=>{const row=document.createElement('button'),copy=document.createElement('span'),text=document.createElement('span'),help=document.createElement('small');row.type='button';row.className='settings-display-option settings-swipe-option settings-prep-days';row.dataset.prepDays=key;copy.className='settings-display-option-copy';text.textContent=title;help.className='settings-display-option-help';
  row.redraw=()=>{help.textContent=makeAheadTiming(makeAheadDisplayPrefs[key]);help.insertAdjacentHTML('beforeend','<svg class="settings-swipe-chevron" viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m6 9 6 6 6-6"/></svg>');row.disabled=!makeAheadDisplayPrefs.automaticSourdough;row.classList.toggle('settings-option-disabled',row.disabled)};
  copy.append(text,help);row.append(copy);row.onclick=()=>obPick(title,makeAheadDisplayPrefs[key],Array.from({length:SOURDOUGH_DAYS_MAX+1},(_,days)=>[days,makeAheadTiming(days)]),days=>{makeAheadDisplayPrefs[key]=days;saveMakeAheadDisplayPrefs();row.redraw();renderList()});dayRows.push(row);children.append(row)};
 const children=document.createElement('div');children.className='automatic-prep-settings';children.hidden=!makeAheadDisplayPrefs.showMakeAheadReminders;
 add('showMakeAheadReminders','Show recipe to-dos',parent);add('showCompletedToday','Hide completed to-dos',children,true);add('autoCloseTodo','Auto close the to-do list when all tasks are completed',children);/* S385: these two were the eye and the X on Today's To-Do */add('automaticMarinating','Automatic marinating reminders',children);add('automaticDefrost','Automatic defrost reminders',children);
 const hint=document.createElement('p');hint.className='muted';hint.textContent='Defrost reminders default to the night before.';children.append(hint);add('automaticSourdough','Automatic sourdough reminders',children);dayRow('sourdoughFeedDays','Feed your starter');dayRow('sourdoughBreadDays','Start the bread');drawDays();populateSpiceMixAskSetting(children);/* S514 */parent.append(children);
}
function setMakeAheadComplete(item,checked){
 const plan=mealPlans.find(plan=>plan.id===item.plan.id);if(!plan)return;
 const tasks=scheduledMakeAheadTasks();if(!tasks.some(current=>current.plan.id===plan.id&&current.key===item.key)){renderTodayTodo();return}
 snapshot();plan.makeAheadChecks={...(plan.makeAheadChecks||{}),[item.key]:checked};saveActiveMealPlan(false);noteMealTodoTick(plan.id,item.key);
 for(const row of document.querySelectorAll('[data-make-ahead-key]')){const current=mealPlans.find(plan=>String(plan.id)===row.dataset.planId),complete=current?makeAheadTaskComplete(current,row.dataset.makeAheadKey):false;row.querySelector('input[type="checkbox"]').checked=complete;row.classList.toggle('make-ahead-complete',complete)}if(allMealsActive||rotationWeekOffset){if(checked&&document.querySelector('.days-prep [data-make-ahead-key]'))setTimeout(()=>renderList({readOnly:true}),450);else renderList({readOnly:true})}else renderTodayTodo(tasks.map(current=>({...current,complete:makeAheadTaskComplete(current.plan,current.key)})));
}
function realPreparationDue(item){const scheduled=parseCookingLocalDate(item.scheduled),task=item.task;if(scheduled&&task&&(Number.isFinite(task.daysBefore)||Number.isFinite(task.hoursBefore)))return cookingLocalDate(makeAheadDueDate(scheduled,task));const due=parseCookingLocalDate(item.due);return due?cookingLocalDate(due):null}
// To-Do collapse/expand is remembered across refresh/reopen (UI preference only).
const TODO_COLLAPSED_KEY='mealRotationTodoCollapsedV1',todoCollapsed=(()=>{try{const v=JSON.parse(localStorage.getItem(TODO_COLLAPSED_KEY)||'null');return {0:v?.[0]===true,1:v?.nextChosen===true?v?.[1]===true:true,nextChosen:v?.nextChosen===true}}catch(e){return {0:false,1:true,nextChosen:false}}})();
function saveTodoCollapsed(){try{localStorage.setItem(TODO_COLLAPSED_KEY,JSON.stringify(todoCollapsed))}catch(e){}}
// S385: once every task is ticked the list closes to its heading by itself (Settings > Recipe to-dos). This never touches the remembered collapse above, so the next list opens as usual.
let todoDone={key:'',view:''},todoDoneTimer=null;/* view: 'pending' = tasks left, 'closing' = last tick still showing, 'closed', 'open' = she opened the finished list */
function trackTodoDone(allDone,today){
 const key=[activePlanId,rotationWeekOffset,today].join('|');if(todoDone.key!==key){clearTimeout(todoDoneTimer);todoDone={key,view:''}}
 if(!allDone||!makeAheadDisplayPrefs.autoCloseTodo){clearTimeout(todoDoneTimer);todoDone.view=allDone?'':'pending';return}
 if(todoDone.view==='pending'&&!todoCollapsed[rotationWeekOffset]){todoDone.view='closing';clearTimeout(todoDoneTimer);todoDoneTimer=setTimeout(closeFinishedTodo,900)}
 else if(!todoDone.view||todoDone.view==='pending')todoDone.view='closed';
}
function closeFinishedTodo(){
 if(todoDone.view!=='closing')return;todoDone.view='closed';
 const body=document.getElementById('todoTaskItems');if(!body)return;
 if(!body.animate||window.matchMedia?.('(prefers-reduced-motion: reduce)').matches){renderTodayTodo();return}
 body.style.overflow='hidden';body.animate([{height:body.offsetHeight+'px',opacity:1},{height:'0px',opacity:0}],{duration:300,easing:'ease'}).onfinish=()=>{if(body.isConnected)renderTodayTodo()};
}
// Completing the final task while completed to-dos are hidden: keep the checked row briefly, then fade and collapse the section smoothly.
function fadeOutTodo(section){
 if(section.dataset.fading)return;section.dataset.fading='true';
 const reduce=window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;
 section._fadeTimer=setTimeout(()=>{if(!section.isConnected)return;if(reduce){section.remove();return}
  section.style.overflow='hidden';section.style.height=section.offsetHeight+'px';section.style.transition='opacity .25s ease, height .3s ease .1s, margin .3s ease .1s, padding .3s ease .1s';
  requestAnimationFrame(()=>{section.style.opacity='0';section.style.height='0px';section.style.marginTop=section.style.marginBottom='0px';section.style.paddingTop=section.style.paddingBottom='0px'});
  section._fadeTimer=setTimeout(()=>section.remove(),450)},reduce?150:650);
}
function cancelTodoFade(section){if(!section?.dataset.fading)return;clearTimeout(section._fadeTimer);delete section.dataset.fading;section.removeAttribute('style')}
// The rows of Today's To-Do (or Next Week's To-Do when offset is 1). Plain function: the Meals card and the task-planner hand-off (O29) share it.
function todayTodoRows(provided=null,offset=rotationWeekOffset){
 const today=cookingLocalDate(new Date()),upcoming=offset?previewNextWeekPlans().find(source=>source.plan.id===activePlanId):null;
 const upcomingOccurrences=new Set((upcoming?.entries||[]).map(entry=>JSON.stringify([rotationOccurrenceKey({...entry,planId:activePlanId}),cookingLocalDate(scheduledOccurrenceDate({...entry,planId:activePlanId},upcoming.plan.rotationCalendar))])));
 const tickedToday=new Set();if(!offset)try{for(const [id,at]of Object.entries(mealTodoTickTimes()))if(cookingLocalDate(new Date(at))===today)tickedToday.add(id)}catch(_){}
 const seen=new Set();return (provided||scheduledMakeAheadTasks(true)).map(item=>({...item,due:realPreparationDue(item)})).filter(item=>{
  const id=JSON.stringify([item.plan.id,item.key]);const pending=item.plan.makeAheadPending?.some(saved=>saved.key===item.key);if((!makeAheadTaskVisible(item,today)&&!pending)||stalePrepReminder(item,today)||(offset&&defrostPrepTask(item))||seen.has(id))return false;
  if(item.plan.id!==activePlanId)return false;
  const due=parseCookingLocalDate(item.due);if(!due||!offset&&cookingLocalDate(due)>today)return false;
  /* v849 (her ask 2026-12-18 11:22 PM): a to-do ticked on an earlier day is gone from Today's To-Do; only an unticked one carries forward. One ticked today stays (struck through) until tomorrow. */
  if(!offset&&item.complete&&item.due<today&&!tickedToday.has(String(item.plan.id)+'|'+item.key))return false;
  if(offset?!upcomingOccurrences.has(JSON.stringify([rotationOccurrenceKey({...item.entry,planId:item.plan.id}),item.scheduled])):item.due>today)return false;
  seen.add(id);return true;
 }).sort((a,b)=>Number(a.complete)-Number(b.complete)||a.due.localeCompare(b.due));
}
/* v842 (O29, her go 2026-12-18 9:49 PM; D10 in the task planner): one way, Meal Rotation publishes Today's To-Do (and the next 6 days'
   not-done tasks) to a same-site hand-off key that the Task Planner reads for its Today. Only this app writes it; not part of the backup
   (no mealRotation prefix); the test app writes inside its own sandbox. Nothing here is read back. */
const MEAL_TODO_HANDOFF_KEY='sharedHandoffV1:mealTodos';let mealTodoHandoffTimer=null,mealTodoHandoffLast=null;
function mealTodoHandoff(){
 const today=cookingLocalDate(new Date()),all=scheduledMakeAheadTasks(true),end=new Date();end.setDate(end.getDate()+6);const last=cookingLocalDate(end);
 const row=(item,text)=>({id:String(item.plan.id)+'|'+item.key,text,task:String(item.task?.description||''),meal:String(item.entry?.meal?.name||''),mealDate:item.scheduled,due:item.due,done:!!item.complete});
 const todos=todayTodoRows(all,0).map(item=>row(item,makeAheadTaskDescription(item,true))),ids=new Set(todos.map(t=>t.id)),upcoming=[];
 for(const raw of all){const item={...raw,due:realPreparationDue(raw)},id=String(item.plan.id)+'|'+item.key;if(item.plan.id!==activePlanId||item.complete||ids.has(id)||!item.due||item.due<=today||item.due>last||stalePrepReminder(item,today))continue;ids.add(id);upcoming.push(row(item,makeAheadTaskDescription(item,false)))}
 upcoming.sort((a,b)=>a.due.localeCompare(b.due)||a.mealDate.localeCompare(b.mealDate));
 let planned=[],print=null;try{planned=mealHandoffMeals(today,last)}catch(_){}try{print=printHandoff()}catch(_){}/* O49 */
 return {app:'meal-rotation',version:1,writtenAt:new Date().toISOString(),today,todos,upcoming,meals:planned,...(print?{print}:{})};
}
/* v858 (her Today app, her yes 2026-12-19 12:03 PM): the hand-off also carries the meals of today and the next 6 days, every meal tab in
   tab order, as the This Week cards show them: the main meal and its sides (recipe sides after swaps, simple sides; a 'sometimes' side
   switched off this week is left out), no group label. Days past the tab's week come from its next-week preview. Read only by other apps. */
function mealHandoffSides(plan,parent,linked){
 const names=[],ids=[],shown=new Set(),add=entry=>{const id=String(entry.meal.id);if(shown.has(id))return;shown.add(id);
  const off=sideWeekSkipped(parent.meal.id,entry.meal.id,planEntryDate(plan,parent))||typeof linkIsSometimes==='function'&&linkIsSometimes(parent.meal.id,entry.meal.id)&&!sometimesWeekOn(sometimesWeekKey(plan.id,entry.day,entry.meal.id,parent.meal.id,cookingLocalDate(scheduledOccurrenceDate({...entry,planId:plan.id},plan.rotationCalendar))));
  if(!off&&!entry.meal.deletedRecipe&&String(entry.meal.name||'').trim()){names.push(String(entry.meal.name).trim());ids.push(String(entry.meal.id))}};
 for(const side of servingSides(plan,parent,[parent,...linked])){if(side.type==='simple'){if(String(side.name||'').trim()&&!simpleSideSkipped(parent.meal.id,side,planEntryDate(plan,parent))){names.push(String(side.name).trim());ids.push(null)}continue}/* v861: a simple side has no recipe */const entry=linked.find(e=>String(e.meal.id)===String(side.mealId||side.recipeId));if(entry)add(entry)}
 for(const entry of linked)if(!entry.batchExtra)add(entry);
 for(const entry of linked)if(entry.batchExtra&&!entry.meal.deletedRecipe){names.push('Also cook: '+String(entry.meal.name||'').trim());ids.push(String(entry.meal.id))}/* v956 (O33) */
 return {names,ids};
}
function mealHandoffMeals(today,last){
 const out=[],plans=showMealPlanTabs?mealPlans:mealPlans.filter(p=>p.id===activePlanId);
 plans.forEach((plan,tab)=>{try{
  const sources=[{plan,entries:recipePlanEntries(plan.id)}],weekEnd=new Date(mealPlanWeekStart(plan));weekEnd.setDate(weekEnd.getDate()+6);
  if(cookingLocalDate(weekEnd)<last){const next=previewMealPlanAdvance(null,null,plan.id);if(next?.plan&&Array.isArray(next.entries))sources.push(next)}
  let order=0;for(const source of sources){const inline=planInlineAccompaniments(source.plan,source.entries);
   for(const night of leftoverWeek(source.plan,source.entries).nights.values()){/* v956 (O33) */order++;const date=cookingLocalDate(cookingDateInWeek(night.day,mealPlanWeekStart(source.plan)));if(!night.name||date<today||date>last||out.some(m=>m.planId===String(plan.id)&&m.date===date))continue;out.push({date,planId:String(plan.id),plan:String(plan.name||''),mealId:String(night.meal?.id??night.mealId),name:'Leftovers: '+night.name,sides:[],sideIds:[],_tab:tab,_order:order})}
   for(const entry of source.entries){order++;if(!entry.meal||inline.hidden.has(entry)||entry.meal.deletedRecipe)continue;
    const date=cookingLocalDate(scheduledOccurrenceDate({...entry,planId:source.plan.id},source.plan.rotationCalendar));if(!date||date<today||date>last)continue;
    if(out.some(m=>m.planId===String(plan.id)&&m.date===date&&m.mealId===String(entry.meal.id)))continue;
    out.push({date,planId:String(plan.id),plan:String(plan.name||''),mealId:String(entry.meal.id),name:String(entry.meal.name||''),...(({names,ids})=>({sides:names,sideIds:ids}))(mealHandoffSides(source.plan,entry,inline.byParent.get(entry.day+'|'+entry.meal.id)||[])),_tab:tab,_order:order})}}
 }catch(_){/* one tab that cannot be read never blocks the others */}});
 return out.sort((a,b)=>a.date.localeCompare(b.date)||a._tab-b._tab||a._order-b._order).map(({_tab,_order,...meal})=>meal);
}
function writeMealTodoHandoff(){clearTimeout(mealTodoHandoffTimer);mealTodoHandoffTimer=null;writeCookShare();/* O62 */try{if(typeof mealPersistence!=='undefined'&&mealPersistence.paused)return;if(typeof applyMealTodoTicks==='function'&&applyMealTodoTicks()){clearTimeout(mealTodoHandoffTimer);mealTodoHandoffTimer=null}const value=mealTodoHandoff(),body=JSON.stringify({...value,writtenAt:''});if(body===mealTodoHandoffLast&&localStorage.getItem(MEAL_TODO_HANDOFF_KEY))return;localStorage.setItem(MEAL_TODO_HANDOFF_KEY,JSON.stringify(value));mealTodoHandoffLast=body}catch(_){/* the hand-off never blocks the meal app */}}
function scheduleMealTodoHandoff(){if(typeof scheduleSharedEvents==='function')scheduleSharedEvents();/* O63 */clearTimeout(mealTodoHandoffTimer);mealTodoHandoffTimer=setTimeout(writeMealTodoHandoff,800)}
document.addEventListener('visibilitychange',()=>{if(document.hidden&&mealTodoHandoffTimer)writeMealTodoHandoff();else if(!document.hidden)scheduleMealTodoHandoff()});window.addEventListener('pagehide',()=>{if(mealTodoHandoffTimer)writeMealTodoHandoff()});
/* v845 (O29 two-way ticks; her choice 2026-12-19 'Yes, tick it in both apps'): a meal to-do ticked or unticked in the Task Planner
   ticks here too. The Task Planner writes 'sharedHandoffV1:mealTodoTicks' {app:'task-planner',version:1,ticks:[{id,done,at}]};
   Meal Rotation only reads it. A tick lands when its time is newer than this app's own last change to that to-do (kept per to-do id
   in mealRotationTodoTickTimesV1), so the latest tap in either app wins. No Undo step: tapping again is the undo. */
const MEAL_TODO_TICKS_KEY='sharedHandoffV1:mealTodoTicks',MEAL_TODO_TICK_TIMES_KEY='mealRotationTodoTickTimesV1';
function mealTodoTickTimes(){try{const v=JSON.parse(localStorage.getItem(MEAL_TODO_TICK_TIMES_KEY)||'{}');return v&&typeof v==='object'&&!Array.isArray(v)?v:{}}catch(e){return {}}}
function rememberMealTodoTickTimes(times){const cutoff=new Date(Date.now()-30*864e5).toISOString();for(const [id,at]of Object.entries(times))if(typeof at!=='string'||at<cutoff)delete times[id];try{localStorage.setItem(MEAL_TODO_TICK_TIMES_KEY,JSON.stringify(times))}catch(e){}}
function noteMealTodoTick(planId,key){const times=mealTodoTickTimes();times[String(planId)+'|'+key]=new Date().toISOString();rememberMealTodoTickTimes(times)}
/* v850: ticks wait while a recipe editor is open, and the latest tick is enforced again on every pass (closing an editor without saving
   restores the plans as they were, which undid a tick in v845). A tap in Meal Rotation records a newer time and wins. Ticks are applied
   before every new hand-off so the Task Planner never sees an older one. */
let mealTodoTicksRaw=null,mealTodoTicksUnscheduled=new Set();
function applyMealTodoTicks(){
 try{if(typeof mealPersistence!=='undefined'&&mealPersistence.paused)return false;if(typeof editId!=='undefined'&&editId!==null)return false;
  const raw=localStorage.getItem(MEAL_TODO_TICKS_KEY);if(raw!==mealTodoTicksRaw){mealTodoTicksRaw=raw;mealTodoTicksUnscheduled=new Set()}if(!raw)return false;const value=JSON.parse(raw);
  if(!value||value.app!=='task-planner'||value.version!==1||!Array.isArray(value.ticks))return false;
  const times=mealTodoTickTimes();let tasks=null,changed=false,timesChanged=false;
  for(const tick of value.ticks){
   if(!tick||typeof tick.id!=='string'||typeof tick.done!=='boolean'||typeof tick.at!=='string'||Number.isNaN(Date.parse(tick.at))||mealTodoTicksUnscheduled.has(tick.id))continue;
   if(times[tick.id]&&times[tick.id]>tick.at)continue;
   const cut=tick.id.indexOf('|'),planId=tick.id.slice(0,cut),key=tick.id.slice(cut+1),plan=cut>0&&mealPlans.find(p=>String(p.id)===planId);
   if(!plan)continue;if(times[tick.id]!==tick.at){times[tick.id]=tick.at;timesChanged=true}if(makeAheadTaskComplete(plan,key)===tick.done)continue;
   tasks=tasks||scheduledMakeAheadTasks(true);if(!tasks.some(item=>item.plan.id===plan.id&&item.key===key)){mealTodoTicksUnscheduled.add(tick.id);continue}
   plan.makeAheadChecks={...(plan.makeAheadChecks||{}),[key]:tick.done};changed=true;
  }
  if(timesChanged)rememberMealTodoTickTimes(times);if(!changed)return false;
  saveActiveMealPlan(false);scheduleMealTodoHandoff();
  if(showTop&&!groceryTabActive&&editId===null){if(allMealsActive||rotationWeekOffset)renderList({readOnly:true});else renderTodayTodo()}
  return true;
 }catch(_){return false/* a bad hand-off never blocks the meal app */}
}
window.addEventListener('storage',e=>{if(e.key===null||e.key===MEAL_TODO_TICKS_KEY)applyMealTodoTicks()});
document.addEventListener('visibilitychange',()=>{if(!document.hidden)applyMealTodoTicks()});window.addEventListener('focus',()=>applyMealTodoTicks());
setTimeout(()=>{applyMealTodoTicks();scheduleMealTodoHandoff()},1200);
function renderTodayTodo(provided=null){
 const old=document.getElementById('todaysTodo'),visibility=document.getElementById('todoVisibilityControl'),header=document.querySelector('#list>.meal-controls-sticky,#list>.rotation-compact-header');
 if(!header||!showTop||allMealsActive||groceryTabActive||mealsEventsOpen||!makeAheadDisplayPrefs.showMakeAheadReminders){old?.remove();visibility?.remove();return}
 if(typeof applyMealTodoTicks==='function'&&editId===null)setTimeout(applyMealTodoTicks,0);/* v850: a tick that waited for the editor lands when Meals shows again */
 const today=cookingLocalDate(new Date()),items=todayTodoRows(provided);
 const shopRows=rotationWeekOffset?[]:shopEarlyReminders(),mixTodos=spiceMixTodos(),mixRow=mixTodos.list.length>0;/* S514 */
 const allDone=items.length>0&&!items.some(item=>!item.complete)&&!shopRows.length&&!mixRow;
 trackTodoDone(allDone,today);
 if(!items.length&&!shopRows.length&&!mixRow){visibility?.remove();if(!old?.dataset.fading)old?.remove();return}
 /* S385: all ticked and completed to-dos hidden = nothing to show, so the whole box goes */
 if(allDone&&!makeAheadDisplayPrefs.showCompletedToday){visibility?.remove();if(old)fadeOutTodo(old);return}
 cancelTodoFade(old);
 const section=old||document.createElement('section');section.id='todaysTodo';section.setAttribute('aria-labelledby','todaysTodoHeading');
 const heading=section.querySelector('.today-todo-heading')||document.createElement('div');heading.className='today-todo-heading';
 const title=heading.querySelector('h3')||document.createElement('h3');title.id='todaysTodoHeading';title.textContent=rotationWeekOffset?'Next Week’s To-Do':"Today's To-Do";
 const shown=items.filter(item=>!item.complete||makeAheadDisplayPrefs.showCompletedToday);
 const body=document.createElement('div');body.id='todoTaskItems';
 const finished=()=>allDone&&makeAheadDisplayPrefs.autoCloseTodo,closed=()=>finished()?todoDone.view==='closed':todoCollapsed[rotationWeekOffset];
 const collapse=heading.querySelector('.todo-collapse-toggle')||document.createElement('button');collapse.type='button';collapse.className='iconbtn todo-collapse-toggle';collapse.setAttribute('aria-controls',body.id);
 const refresh=()=>{body.hidden=closed();collapse.setAttribute('aria-expanded',String(!body.hidden));setRecipeToolbarIcon(collapse,body.hidden?'expand':'collapse',body.hidden?'Expand to-do tasks':'Collapse to-do tasks')};
 collapse.onclick=()=>{const open=closed();if(finished())todoDone.view=open?'open':'closed';if(open||!finished()){todoCollapsed[rotationWeekOffset]=!open;if(rotationWeekOffset)todoCollapsed.nextChosen=true;saveTodoCollapsed()}refresh()};refresh();
 heading.replaceChildren(title,collapse);section.replaceChildren(heading,body);
 if(mixRow)body.append(spiceMixTodoRow(mixTodos));
 for(const item of shown)body.append(makeAheadReminderRow(item,true));
 for(const item of shopRows)body.append(shopEarlyReminderRow(item));
 visibility?.remove();if(!old)header.after(section);
}
let makeAheadDayTimer=null,makeAheadLocalDay=null;
function syncMakeAheadLocalDay(event=null){
 clearTimeout(makeAheadDayTimer);if(document.hidden)return;
 const now=new Date(),today=cookingLocalDate(now);if(today!==makeAheadLocalDay||['focus','pageshow','visibilitychange'].includes(event?.type)){makeAheadLocalDay=today;scheduleMealTodoHandoff();if(typeof catchUpEmptyMealPlans==='function')try{catchUpEmptyMealPlans()}catch(e){}/* v846 (O30) */if((allMealsActive||rotationWeekOffset)&&showTop&&!groceryTabActive&&editId===null)renderList();else renderTodayTodo();if(typeof maybePromptStartNextWeek==='function')setTimeout(maybePromptStartNextWeek,400)}
 const midnight=new Date(now);midnight.setHours(24,0,0,50);makeAheadDayTimer=setTimeout(syncMakeAheadLocalDay,Math.max(100,midnight-now));
}
window.addEventListener('focus',syncMakeAheadLocalDay);window.addEventListener('pageshow',syncMakeAheadLocalDay);window.addEventListener('pagehide',()=>clearTimeout(makeAheadDayTimer));document.addEventListener('visibilitychange',syncMakeAheadLocalDay);

// Explicit recipe tasks; completion belongs to a dated scheduled occurrence.
function validMakeAheadLead(task){return Number.isFinite(task.daysBefore)&&task.daysBefore>=0&&task.daysBefore<=36600&&(task.hoursBefore===undefined||Number.isFinite(task.hoursBefore)&&task.hoursBefore>=0&&task.hoursBefore<=878400)}
// Stable recipe-level sources; projection is read-only and occurrence amounts are never saved.
const automaticPrepCache=new Map();
let marinadeStepFound=null;
/* v820 (S180, her rule 2026-12-17 21:29): the longest time in the marinating sentence; 'at least ...' or more than 10 hours = the day before; never more than one day ahead */
function marinadeDayRule(lead,source,atLeast=false){if(!lead)return null;let hours=(lead.daysBefore||0)*24+(lead.hoursBefore||0);const seg=normalizeMarinadeDurationWords(String(source||'')).split(/[.!?\n]|\b(?:then|cook|bake|roast|grill|broil|fry|simmer|serve)\b/i)[0];for(const m of seg.matchAll(/(overnight|\d+(?:\.\d+)?(?:\s*[-–—]\s*\d+(?:\.\d+)?)?\s*(?:days?|hours?|hrs?|minutes?|mins?)\b)/gi)){const l=explicitMarinadeLead(m[1]);if(l){const h=(l.daysBefore||0)*24+(l.hoursBefore||0);if(h>hours)hours=h}}if(atLeast||/\bat\s+least\b/i.test(seg)||hours>10)return {daysBefore:1};return {daysBefore:0,hoursBefore:hours}}
function marinadeStepDuration(blocks){/* v662: a step that mentions the marinade and then says to refrigerate/chill/let it sit for a time counts as marinating */
 const dur=/(overnight|\d+(?:\.\d+)?(?:\s*[-–—]\s*\d+(?:\.\d+)?)?\s*(?:days?|hours?|hrs?|minutes?|mins?)\b)/;
 const lead=/\b(?:refrigerate|chill|cover|let\s+(?:(?:it|them|everything|the\s+\w+)\s+)?(?:sit|rest|marinate))\b[^.!?\n]{0,80}?(?:\bfor\s+|\b(?=\d|overnight))/;/* v822: 'Let rest in fridge at least 2 hours' (no 'it', no 'for') */
 marinadeStepFound=null;let afterMarinade=false;/* v822: the step right after one that mentions the marinade counts too ('Rub marinade over the chicken.' then 'Let rest in fridge 2 hours') */for(const raw of blocks){const t=normalizeMarinadeDurationWords(String(raw||'')).replace(/\bat\s+least\s+(\d+(?:\.\d+)?)\s*(hours?|hrs?)?\s*,?\s*(?:and|or|to)?\s*up\s+to\s+(\d+(?:\.\d+)?)(\s*(?:hours?|hrs?|days?)\b)?/gi,(all,a,u1,b,u2)=>a+'-'+b+(u2||' '+(u1||'hours')))/* v820: 'at least 2 hours, or up to 8' keeps its unit */.replace(/\bfor\s+(?:at\s+least|about|around|up\s+to|roughly)\s+/gi,'for ').replace(/\b(?:at\s+least|about|around|roughly)\s+(?=\d)/gi,'');/* v818 (S174): 'for at least 6 hours and up to 24 hours' = 6-24 hours */const named=/\bmarinad(?:e|es)\b/i.test(t),near=afterMarinade;afterMarinade=named;if(!named&&!near)continue;const m=t.match(new RegExp(lead.source+dur.source,'i'));if(m&&!/\b(?:grill|cook|bake|roast|fry|simmer|broil|sear)\b/i.test(m[0])){/* v820: 'cover, and grill for 15 minutes' is cooking, not marinating */marinadeStepFound={source:t.slice(m.index),atLeast:/\bat\s+least\b/i.test(String(raw||''))};return m[1]}}
 return '';
}
function explicitMarinadeLead(duration){
 const text=String(duration||'').trim();if(/^overnight$/i.test(text))return {daysBefore:1};
 const parsed=text&&parseMarinateInput(text),minutes=parsed&&(parsed.high??parsed.low);return Number.isFinite(minutes)&&minutes>0&&minutes<=878400*60?{daysBefore:0,hoursBefore:minutes/60}:null;
}
/* S410 (her report 2026-12-30: no defrost reminder for '6 ounces bacon or pancetta'): a line that offers a choice goes by the food named first; 'hot or mild sausage' names only one food, so all of it counts */
function prepFirstChoice(line){
 const text=String(line||'').replace(/\s*\([^()]*\)/g,''),or=text.match(/^(.*?)(?:^|[\s,]+)(?:and\/)?or\s+(.*)$/i);if(!or)return text;
 const kind=/\b(?:ground|hot|mild|sweet|spicy|italian|breakfast|white|dark|one|two|three|four|bone-in|skin-on|thick-cut|thin-cut)\b/gi;
 return groceryOnlyDescribes(or[1].replace(kind,' '))?or[2]:or[1];
}
function prepProteinName(line){
 let t=String(line||'');for(let before;before!==t;){before=t;t=t.replace(/\s*\([^()]*\)/g,'')}
 t=t.replace(/\s*\[[^\[\]]*\]/g,'').replace(/\b(?:small|medium|large|extra-large)-sized\b/gi,'').replace(/\b(?:boneless|skinless|bone-in|skin-on|fresh|frozen|lean|extra|thick-cut|thin-cut|thinly\s+sliced|trimmed|raw|large|small|medium|whole|good-quality|organic|free-range)\b[\s,-]*/gi,'');
 t=prepFirstChoice(t).split(',')[0].trim();
 t=t.replace(/^[\d\s\/.\u00bc-\u00be\u2150-\u215e-]+/,'').replace(/^(?:lbs?|\|b|ib|pounds?|oz|ounces?|kg|g|grams?|cups?|pieces?|cans?)\b\.?\s*(?:of\s+)?/i,'');
 t=t.replace(/[*]+/g,'').replace(/\s{2,}/g,' ').replace(/^[-\s]+|[-\s]+$/g,'');
 if(/\b(?:chuck|brisket|sirloin|flank|skirt|tri-?tip|short\s+ribs?|ribeye|rump|oxtail)\b/i.test(t))t=t.replace(/^beef\s+/i,'');
 return t.toLowerCase();
}

function prepMeatWords(line){return (/\b(chicken|beef|pork|lamb|turkey|duck|veal|venison|goat|rabbit|bison|bacon|sausages?|salmon|tuna|shrimp|prawns?|cod|haddock|tilapia|trout|fish)\b/i.test(line)||(/\b(chuck|roasts?|brisket|steaks?|short\s+ribs?|ribs|shanks?|sirloin|tenderloins?|loin|tri-?tip|flank|skirt|shoulder|butt|drumsticks?|thighs?|breasts?|wings?|ground\s+(?:meat|mince)|mince|fillets?|ribeye|rump|oxtail)\b/i.test(line)&&!/\b(celery|milk|cabbage|lettuce|romaine|rice|potato(?:es)?|onion|cheese|egg|butter)\b/i.test(line)))}
/* S468 (Elisabeth 2027-01-01: 'defrost two cans of tuna (which is ridiculous)'): meat or fish in a can, tin, jar or pouch never needs defrosting; drained tuna, tuna in water or oil and chunk light tuna are canned too.
   The container stands before the food ('2 (5-ounce) cans tuna') or closes the line or a part of it ('tuna, 2 cans'); 'can' as a verb ('can use turkey') and 'with 1 can beer' don't count. In a choice the food named first decides. */
function prepCannedMeat(line){
 const text=String(line||'').replace(/\(\s*(?:or|can)\b[^()]*\)/gi,' ').replace(/^(.*?\b(?:cans?|tins?|jars?|pouch(?:es)?|packets?))\s+or\s+(?:cans?|tins?|jars?|pouch(?:es)?|packets?)\b/i,'$1').split(/[\s,]+or\s+/i)[0].toLowerCase();
 const food='(?:chicken|beef|pork|lamb|turkey|duck|sausages?|salmon|tuna|shrimps?|prawns?|cod|trout|fish|roast)',box='(?:cans|tins?|jars?|pouch(?:es)?|(?:[\\d\\u00bc-\\u00be\\u2150-\\u215e)]|\\b(?:an?|one|half|oz|ounces?|g|grams?|small|medium|large|regular))\\.?[\\s-]*can)\\b';
 return new RegExp(box+'(?:(?!\\b(?:and|plus|with)\\b|[+]).)*\\b'+food+'\\b').test(text)||new RegExp('\\b'+food+'\\b.*'+box+'\\.?\\s*(?:[,;)]|drained|$)').test(text)
  ||/\bjarred\b/.test(text)||/\b(?:tuna|salmon)\b.*\bdrained\b|\bdrained\b.*\b(?:tuna|salmon)\b/.test(text)||/\btuna\b.*\b(?:packed\s+in|in\s+(?:spring\s+)?(?:water|(?:olive\s+|vegetable\s+)?oil))\b|\b(?:water|oil)[\s-]packed\b.*\btuna\b|\b(?:chunk|solid)\s+(?:light|white)\b.*\btuna\b|\btuna\s+packets?\b|\bpackets?\b.*\btuna\b/.test(text);
}
/* S496: which sourdough to-dos a recipe needs, or null. The words 'sourdough bread' bring both (her rule 2026-11-20), except in 'serve with' words. Otherwise the ingredients decide: a recipe made with
   starter gets Feed unless it takes discard (or has baking soda / powder and doesn't ask for a fed one), and Begin when its dough or batter rests overnight or 8 hours or more. */
function sourdoughPrep(meal){
 const steps=instructionBlocks(meal.instructions).map(block=>block.text).join('\n'),name=[meal.name,meal.title].filter(Boolean).join('\n'),lines=(meal.ingredients||[]).map(String),all=[name,...lines,steps,meal.notes].filter(Boolean).join('\n').split(/[.!?;\n]+/).filter(part=>!/\b(?:serv(?:e|ed|es|ing)|enjoy|pairs?|goes)\b.*\bsourdough\b|\bsourdough\b.*\b(?:for|to)\s+serv(?:e|ing)\b/i.test(part)).join('\n');/* S497: bread it is only served with is often bought */
 if(/\bsourdough\s+bread\b/i.test(all)||/\bsourdough\s+(?:[\w-]+\s+){1,2}(?:bread|loaf|boule|baguettes?)\b/i.test(name))return {feed:true,begin:'Begin the bread'};
 const starters=lines.filter(line=>/\blevain\b|\bsourdough\s+(?:discard|culture)\b/i.test(line)||/\bstarter\b/i.test(line)&&(/\b(?:sourdough|active|bubbly|ripe|mature|fed|unfed|discard)\b/i.test(line)||/\bsourdough\b/i.test(name)));if(!starters.length)return null;
 const discard=starters.some(line=>/\b(?:discard|unfed)\b/i.test(line)),active=!discard&&starters.some(line=>/\b(?:active|bubbly|ripe|mature|fed|levain)\b/i.test(line)),quick=lines.some(line=>/\bbaking\s+(?:soda|powder)\b/i.test(line)),feed=active||!discard&&!quick;
 const resting=steps.split(/[.!?;\n]+/).filter(part=>!/\b(?:feed|fed|store|stored|leftovers?|keeps?|freez\w*|up to)\b/i.test(part)).join('\n');
 const hours=[...resting.matchAll(/(\d+(?:\.\d+)?)(?:\s*(?:-|\u2013|\u2014|to|or)\s*(\d+(?:\.\d+)?))?\s*(?:hours?|hrs?)\b/gi)].map(m=>Number(m[2]||m[1]));
 const long=/\bovernight\b|\bnight before\b|\bday before\b|\bnext (?:day|morning)\b/i.test(resting)||hours.some(h=>h>=8),begin=long||feed&&!quick&&!hours.length;
 return feed||begin?{feed,begin:begin?/\b(?:bread|loaf|loaves)\b/i.test(name)?'Begin the bread':/\bbatter\b/i.test(steps)&&!/\bdough\b/i.test(steps)?'Begin the batter':'Begin the dough':null}:null;
}
function automaticPrepSources(meal){
 const signature=JSON.stringify([meal.ingredients,meal.marinate,meal.instructions,meal.name,meal.title,meal.notes]);const key=meal.id===undefined?meal:String(meal.id),cached=automaticPrepCache.get(key);if(cached?.signature===signature)return cached.sources;
 const meats=(meal.ingredients||[]).map(line=>removeIngredientListMarker(String(line).trim())).filter(line=>!/^##/.test(line)&&(!/:\s*$/.test(line))&&prepMeatWords(prepFirstChoice(line))&&!prepCannedMeat(line)&&!/\b(stock|broth|bouillon|soup|sauce|gravy|seasoning|rub|powder|paste|extract|fat|lard|suet|gelatin|eggs?|noodles|flavou?r|tofu|seitan|flavou?red?|cooked|canned|tinned|rotisserie|smoked|deli|jerky|ham|vegan|bacon\s+(?:grease|fat|bits|bit|drippings?)|bacon-?flavou?red|grease|drippings?|(?:resting|pan|cooking|meat)\s+juices?|juices?\s+(?:from|of|left)|vegetarian|plant[- ]based|substitute|imitation|base|granules)\b/i.test(line.replace(/\s+or\s+(?:(?:extra|firm|super|smoked|cooked|diced|cubed|sliced)[\s-]+)*(?:tofu|seitan|ham)\s*(?=$|[,;(])/i,''))&&!/\boptional\b/i.test(line.replace(/\(\s*or\b[^()]*\)/gi,'')));
 let marinade=null,marinadeSource='',marinadeAtLeast=false;{/* v822 (her rule 2026-12-17 21:49): the steps win over the recipe's Marinate time field */const text=normalizeMarinadeDurationWords(instructionBlocks(meal.instructions).map(block=>block.text).join('\n'));const match=text.match(/\bmarinat(?:e|es|ed|ing|ion)\b([^.!?\n]{0,150}?)\b(overnight|\d+(?:\.\d+)?(?:\s*[-–—]\s*\d+(?:\.\d+)?)?\s*(?:days?|hours?|hrs?|minutes?|mins?)\b(?:\s+\d+\s*(?:minutes?|mins?))?)/i);marinade=explicitMarinadeLead(match&&!/\b(cook|bake|roast|fry|simmer|rest|serve|then)\b/i.test(match[1])?match[2]:'');if(marinade)marinadeSource=text.slice(match.index);if(!marinade){/* v822: 'Marinade beef cubes in mixture overnight.' (marinade used as the verb, at the start of a sentence) */const verb=text.match(/(?:^|[.!?\n]\s*)marinade\s+(?!ingredients\b|mixture\b|is\b|will\b)([^.!?\n]{0,60}?)\b(overnight|\d+(?:\.\d+)?(?:\s*[-–—]\s*\d+(?:\.\d+)?)?\s*(?:days?|hours?|hrs?)\b)/i);if(verb&&!/\b(cook|bake|roast|fry|grill|simmer|serve|then)\b/i.test(verb[1])){marinade=explicitMarinadeLead(verb[2]);if(marinade)marinadeSource=text.slice(verb.index)}}if(!marinade){marinade=explicitMarinadeLead(marinadeStepDuration(instructionBlocks(meal.instructions).map(block=>block.text)))/* v662: "marinade ... refrigerate for 2-4 hours" */;if(marinade){marinadeSource=marinadeStepFound?.source||'';marinadeAtLeast=!!marinadeStepFound?.atLeast}}}
 if(!marinade){marinade=explicitMarinadeLead(meal.marinate);if(marinade)marinadeSource=String(meal.marinate)}
 marinade=marinadeDayRule(marinade,marinadeSource,marinadeAtLeast);
 const sourdough=sourdoughPrep(meal),sources={meats,sourdough,names:meats.map(prepProteinName).filter((name,i,all)=>name&&all.indexOf(name)===i),marinade};automaticPrepCache.set(key,{signature,sources});return sources;
}
function automaticPrepEnabled(kind){return makeAheadDisplayPrefs.showMakeAheadReminders&&makeAheadDisplayPrefs[kind==='defrost'?'automaticDefrost':/^sourdough/.test(kind)?'automaticSourdough':'automaticMarinating']===true}
function rawMakeAheadTasks(meal){return Array.isArray(meal.makeAheadTasks)?meal.makeAheadTasks:[]}
function validRecipePrepTask(task){return task&&typeof task.id==='string'&&typeof task.description==='string'&&task.description.trim()&&validMakeAheadLead(task)&&!task.autoSuppressed}
function recipeMakeAheadTasks(meal){
 const raw=rawMakeAheadTasks(meal),manual=raw.filter(task=>validRecipePrepTask(task)&&!task.autoPrep),sources=automaticPrepSources(meal),tasks=[...manual];
 for(const kind of ['marinating','defrost']){
  if(!automaticPrepEnabled(kind))continue;const id='automatic-prep:'+kind+':v1',saved=raw.find(task=>task?.id===id);
  if(saved?.autoSuppressed)continue;if(saved){if(validRecipePrepTask(saved))tasks.push(saved);continue}
  // Equivalent authored/legacy tasks keep their exact wording, IDs, timing and checks.
  if(manual.some(task=>(kind==='defrost'?/\b(defrost|thaw)\w*\b/i:/\b(?:marinat|marinad)\w*\b/i).test(task.description)))continue;
  if(kind==='marinating'&&sources.marinade)tasks.push({id,autoPrep:kind,description:'Marinate'+(sources.names.length?' '+sources.names.join(' and '):''),...sources.marinade});
  if(kind==='defrost'&&sources.meats.length)tasks.push({id,autoPrep:kind,description:'Defrost '+sources.names.join(' and '),daysBefore:1});
 }
 if(sources.sourdough)for(const [kind,description,daysBefore,pattern] of [['sourdough-feed','Feed the sourdough starter',makeAheadDisplayPrefs.sourdoughFeedDays,/\b(?:feed|refresh)\w*\b[^.]{0,30}\bstarter\b|\blevain\b/i],['sourdough-bread',sources.sourdough.begin,makeAheadDisplayPrefs.sourdoughBreadDays,/\b(?:begin|start?|make|bake|mix|prep(?:are)?|knead)\b[^.]{0,25}\b(?:bread|dough|batter|sponge|loaf|loaves)\b/i]]){
  if(!automaticPrepEnabled(kind))continue;const id='automatic-prep:'+kind+':v1',saved=raw.find(task=>task?.id===id);
  if(saved?.autoSuppressed)continue;if(saved){if(validRecipePrepTask(saved))tasks.push(saved.autoTimingEdited===false?{...saved,daysBefore}:saved);continue}/* only its words were changed: the days still follow Settings */
  if(!(kind==='sourdough-feed'?sources.sourdough.feed:description)||manual.some(task=>pattern.test(task.description)))continue;tasks.push({id,autoPrep:kind,description,daysBefore});
 }
 return tasks;
}
/* v730 (S51): the defrost reminder names the amount and cut from the recipe line, scaled and rounded exactly like the recipe's own ingredient (ingredientDisplayText), e.g. '1½ lb boneless chicken thighs'. */
function defrostItemsText(meal,multiplier=1){
 const sources=automaticPrepSources(meal),seen=new Set(),parts=[];
 for(const line of sources.meats){const name=prepProteinName(line);if(!name||seen.has(name))continue;seen.add(name);const text=groceryShoppingText(ingredientDisplayText(line,multiplier)).toLowerCase();if(text)parts.push(text)}
 return parts.join(' and ')||sources.names.join(' and ');
}
function projectedPreparationTasks(meal,scheduled,multiplier=1){
 const tasks=recipeMakeAheadTasks(meal),marinade=tasks.find(task=>task.autoPrep==='marinating'||/\b(?:marinat|marinad)\w*\b/i.test(task.description))||rawMakeAheadTasks(meal).find(task=>task?.autoPrep==='marinating'&&validRecipePrepTask(task))||automaticPrepSources(meal).marinade;
 return tasks.map(task=>{
  if(task.autoPrep!=='defrost'||task.autoEdited)return task;
  let daysBefore=1;if(marinade){const before=makeAheadDueDate(scheduled,marinade);before.setDate(before.getDate()-1);daysBefore=Math.max(1,Math.round((Date.UTC(scheduled.getFullYear(),scheduled.getMonth(),scheduled.getDate())-Date.UTC(before.getFullYear(),before.getMonth(),before.getDate()))/86400000))}
  return {...task,...(task.autoTimingEdited?{}:{daysBefore}),description:'Defrost '+defrostItemsText(meal,multiplier)};
 });
}
function editedAutomaticTask(initial,draft){return {...draft,autoEdited:initial.autoEdited===true||draft.description!==initial.description,autoTimingEdited:initial.autoTimingEdited===true||draft.daysBefore!==initial.daysBefore||draft.hoursBefore!==initial.hoursBefore}}
function preparationTaskDraft(meal,shown,drafts,removedAt=new Date().toISOString()){
 const raw=rawMakeAheadTasks(meal),visible=new Map(shown.map(task=>[task.id,task])),kept=new Set(drafts.map(task=>task.id)),changes=new Map();
 for(const draft of drafts){const initial=visible.get(draft.id),saved=raw.find(task=>task?.id===draft.id);if(!initial?.autoPrep){changes.set(draft.id,draft);continue}
  if(JSON.stringify(draft)===JSON.stringify(initial)){if(saved)changes.set(draft.id,saved)}else changes.set(draft.id,editedAutomaticTask(initial,draft));
 }
 for(const task of shown)if(!kept.has(task.id))changes.set(task.id,task.autoPrep?{id:task.id,autoPrep:task.autoPrep,autoSuppressed:true,autoSuppressedAt:removedAt,description:'',daysBefore:0}:null);
 const result=raw.map(task=>changes.has(task?.id)?changes.get(task.id):task).filter(task=>task!==null),existing=new Set(raw.map(task=>task?.id));
 for(const [id,task]of changes)if(task&&!existing.has(id))result.push(task);return result;
}
function makeAheadTiming(days,hours){return hours!==undefined?hours===0?'Same day':hours+' hour'+(hours===1?'':'s')+' before':days===0?'Same day':days===1?'1 day before':days+' days before'}
/* S160: add and edit a to-do in the small window; the editor rows only show it */
function openPreparationDraftDialog(meal,task,onSave,onDelete=null){
 if(document.querySelector('.preparation-task-dialog'))return;
 const d=recipeBulkDialog(task?'Edit to-do':'Add to-do',null,true),mount=document.createElement('div');d.overlay.classList.add('preparation-task-dialog');d.panel.append(mount);
 const editor=buildMakeAheadEditor({...meal,makeAheadTasks:task?[{...task}]:[]},mount,{single:true});editor.id='preparationTaskDraft';editor.open=true;editor.querySelector('summary').hidden=true;mount.remove();
 editor.querySelector('.prep-task-summary').remove();editor.querySelector('.prep-task-fields').hidden=false;
 /* typing here must not mark the recipe editor changed until the check is tapped */
 for(const type of ['input','change'])editor.addEventListener(type,event=>event.stopPropagation());
 const error=document.createElement('p');error.className='recipe-bulk-error';error.setAttribute('role','status');const actions=document.createElement('div');actions.className='meal-unified-actions';
 const button=(icon,label,action)=>{const b=document.createElement('button');b.type='button';setIconButton(b,icon,label);b.onclick=action;actions.append(b)};
 button('save','Save to-do',()=>{const draft=editor.readDraft()[0];if(!draft||!editor.validDraft()){error.textContent='Enter a task and a valid lead time.';return}d.close();onSave(draft)});
 if(onDelete)button('delete','Delete to-do',()=>{d.close();onDelete()});/* v927: no question first; the editor shows an Undo note */
 button('cancel','Cancel to-do',()=>d.close());
 d.panel.append(error,actions);const field=editor.querySelector('.make-ahead-description');field.style.overflowY='hidden';field.style.height=Math.min(220,Math.max(40,field.scrollHeight))+'px';if(field.scrollHeight>220)field.style.overflowY='auto';/* v819 (S179): the box gets its size before the window is placed and focused, so the window does not move once it is open */fitOneTimeMealViewport(d.overlay,d.panel);field.focus({preventScroll:true});
}
function buildMakeAheadEditor(meal,before=$('editorNotesSection'),options={}){
 /* S467: one time for every automatic to-do deleted here; a new time at each read made the draft look changed, and it could not be saved */const removedAt=new Date().toISOString();const group=mealEditorSubsection('ahead','To-dos','recipeMakeAhead',meal),box=group.details,body=group.content;body.classList.add('make-ahead-editor');
 const changed=()=>box.dispatchEvent(new Event('change',{bubbles:true}));
 function taskRow(task={},after=null){
  const row=document.createElement('div');row.className='make-ahead-task-editor prep-task-row';row.dataset.taskId=task.id||'prep-'+Date.now().toString(36)+'-'+Math.random().toString(36).slice(2,8);
  const description=document.createElement('textarea');description.rows=1;description.className='make-ahead-description';description.placeholder='What to prepare';description.setAttribute('aria-label','What to prepare');description.value=task.description||'';
  const timing=document.createElement('div');timing.className='make-ahead-lead';
  const number=document.createElement('input');number.type='number';number.inputMode='decimal';number.min='0';number.step='any';number.className='make-ahead-days';number.setAttribute('aria-label','Remind me this long ahead');number.value=String(task.hoursBefore??task.daysBefore??0);
  const unit=document.createElement('input');unit.type='hidden';unit.value=task.hoursBefore!==undefined?'hours':'days';
  const units=document.createElement('div');units.className='meal-editor-segmented';units.setAttribute('role','group');units.setAttribute('aria-label','Unit for the reminder time');
  for(const [value,text]of [['hours','Hours'],['days','Days']]){const option=document.createElement('button');option.type='button';option.textContent=text;option.dataset.leadUnit=value;option.setAttribute('aria-pressed',String(unit.value===value));option.onclick=()=>{unit.value=value;for(const button of units.querySelectorAll('button'))button.setAttribute('aria-pressed',String(button===option));changed()};units.append(option)}
  timing.append(number,unit,units);const hint=document.createElement('small');hint.className='muted make-ahead-timing-hint';hint.hidden=validMakeAheadLead(task)||task.id===undefined;hint.textContent=hint.hidden?'':'Saved lead time: '+String(task.hoursBefore??task.daysBefore)+' '+(task.hoursBefore!==undefined?'hours':'days')+' (retained until edited).';
  const initial={number:number.value,unit:unit.value},untouched=()=>number.value===initial.number&&unit.value===initial.unit;
  row.readDraft=()=>{const record={...task,id:row.dataset.taskId,description:description.value.trim()};if(!untouched()||task.id===undefined){delete record.hoursBefore;record.daysBefore=unit.value==='days'?Number(number.value):0;if(unit.value==='hours')record.hoursBefore=Number(number.value)}return record};
  row.validDraft=()=>!description.value.trim()||task.id!==undefined&&untouched()||number.value.trim()!==''&&validMakeAheadLead(row.readDraft())&&(unit.value!=='hours'||Number(number.value)>0);
  const remove=document.createElement('button');remove.type='button';remove.className='meal-editor-inline-icon';setIconButton(remove,'delete','Remove preparation task');remove.onclick=()=>{row.remove();changed()};
  const fields=document.createElement('div');fields.className='prep-task-fields';fields.hidden=!options.single;
  const summary=document.createElement('div');summary.className='prep-task-summary';const caption=document.createElement('span');const pencil=document.createElement('button');pencil.type='button';pencil.className='meal-editor-inline-icon';setIconButton(pencil,'rename','Edit preparation task');pencil.onclick=()=>{if(options.single){fields.hidden=!fields.hidden;if(!fields.hidden){resize();description.focus({preventScroll:true})}return}const current=row.readDraft();openPreparationDraftDialog(meal,current,next=>{if(JSON.stringify(next)===JSON.stringify(current))return;taskRow(next,row);row.remove();changed()},()=>{const next=row.nextSibling;row.remove();changed();showStagedUndoToast('To-do deleted',body,()=>{body.insertBefore(row,next?.parentNode===body?next:null);resize();changed()})})};
  const resize=()=>{if(!fields.hidden){description.style.height='auto';const h=Math.min(220,Math.max(40,description.scrollHeight));description.style.height=h+'px';description.style.overflowY=description.scrollHeight>220?'auto':'hidden'}};
  const refresh=()=>{resize();summary.classList.toggle('prep-task-long',description.value.length>55);caption.textContent=(description.value||'New preparation task')+' · '+makeAheadTiming(Number(number.value),unit.value==='hours'?Number(number.value):undefined);if(!options.single)summary.setAttribute('aria-label','Edit preparation task: '+caption.textContent)};description.addEventListener('input',refresh);number.addEventListener('input',refresh);units.addEventListener('click',refresh);refresh();if(options.single)summary.append(caption,pencil,remove);else{summary.append(caption);summary.classList.add('prep-task-tap');summary.tabIndex=0;summary.setAttribute('role','button');summary.onclick=()=>pencil.onclick();holdToEdit(summary,()=>pencil.onclick());summary.onkeydown=e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();pencil.onclick()}}}/* v816 (D19): tap the whole row to edit; no pencil */fields.append(description,timing,hint);row.append(summary,fields);if(after)after.after(row);else body.append(row);requestAnimationFrame(resize);return row;
 }
 const saved=options.single?rawMakeAheadTasks(meal):[...rawMakeAheadTasks(meal).filter(task=>task&&typeof task==='object'&&!task.autoPrep),...projectedPreparationTasks(meal,parseCookingLocalDate(cookingLocalDate(new Date()))).filter(task=>task.autoPrep)];saved.forEach(task=>taskRow(task));if(!saved.length&&options.single)taskRow();
 /* v812: one + beside the To-dos header adds a row (no + on each row) */
 {const head=box.querySelector(':scope>summary');if(head&&!options.single){const add=document.createElement('button');add.type='button';add.className='meal-editor-inline-icon todo-header-add';setIconButton(add,'add','Add preparation task');add.onclick=e=>{e.preventDefault();e.stopPropagation();openPreparationDraftDialog(meal,null,next=>{const rows=body.querySelectorAll('.make-ahead-task-editor');box.open=true;taskRow(next,rows[rows.length-1]||null);changed()})};head.append(add)}}
 before.before(box);
 box.readDraft=()=>{const drafts=[...body.querySelectorAll('.make-ahead-task-editor')].map(row=>row.readDraft()).filter(t=>t.description);return options.single?drafts:preparationTaskDraft(meal,saved,drafts,removedAt)};
 box.validDraft=()=>[...body.querySelectorAll('.make-ahead-task-editor')].every(row=>row.validDraft());return box;
}
function makeAheadWeekStart(){const plan=mealPlans.find(p=>p.id===activePlanId);return parseCookingLocalDate(plan?.rotationCalendar?.weekStart)||cookingPlanningWeekStart()}
function makeAheadTaskComplete(plan,key){
 if(Object.hasOwn(plan.makeAheadChecks||{},key))return plan.makeAheadChecks[key]===true;
 const target=JSON.parse(key);return Object.entries(plan.makeAheadChecks||{}).some(([saved,checked])=>{try{const parts=JSON.parse(saved);// A meal taken off this slot and put back on the SAME date keeps its checks (2026-11-24): only the assignment time
  // differs. A different date never matches, so prep for a moved meal shows again.
  return checked&&parts[0]===target[0]&&parts[1]===target[1]&&parts[3]===target[3]}catch(_){return false}});
}
function makeAheadSideOff(plan,entries,entry,date){if(typeof linkIsSometimes!=='function')return false;const parent=entry.linkedTo??entries.find(p=>p.day===entry.day&&p.cat!==entry.cat&&(p.meal.linkedMealIds||[]).some(id=>String(id)===String(entry.meal.id)))?.meal.id;return parent!=null&&(sideWeekSkipped(parent,entry.meal.id,date)||linkIsSometimes(parent,entry.meal.id)&&!sometimesWeekOn(sometimesWeekKey(plan.id,entry.day,entry.meal.id,parent,date)))}
function scheduledMakeAheadTasks(includeUpcoming=true,upcoming=null){
 const start=cookingPlanningWeekStart(),rows=[],seen=new Set(),current=mealPlans.map(plan=>({plan:plan.id===activePlanId?{...plan,weekdayCategories,weekdayMealOverrides,weekdayRecipeFilters}:plan,entries:null}));
 for(const source of current.concat(includeUpcoming?(upcoming||previewNextWeekPlans()):[])){
  const plan=source.plan,entries=source.entries||getDisplayedWeekdayMealsForPlan(plan),calendar=rotationCalendarForPlan(plan,entries),real=mealPlans.find(item=>item.id===plan.id)||plan;
  for(const item of leftoverTaskRows(real,plan,entries,source.preview)){const identity=JSON.stringify([plan.id,JSON.parse(item.key)[0],item.scheduled,item.task.id]);if(!seen.has(identity)){seen.add(identity);rows.push(item)}}/* v956 (O33) */
  for(const entry of entries){const occurrence=rotationOccurrenceKey({...entry,planId:plan.id}),scheduled=parseCookingLocalDate(calendar.occurrences?.[occurrence])||cookingDateInWeek(entry.day,parseCookingLocalDate(calendar.weekStart)||start);if(!scheduled)continue;
   if(makeAheadSideOff(plan,entries,entry,cookingLocalDate(scheduled)))continue;/* v774 (her report 08:39): a side not made this week brings no reminders, as with its groceries */
   const context=source.preview?pendingContext(plan,entry):cookingContext(plan.id,entry.day,entry.cat,entry.meal,entry.linkedTo),sameDate=cookingLocalDate(scheduledOccurrenceDate({...entry,planId:plan.id},real.rotationCalendar))===cookingLocalDate(scheduled),multiplier=source.preview?projectedOccurrenceMultiplier(plan,entry,source.retainedKeys):occurrenceMultiplier(context);
   for(const task of projectedPreparationTasks(entry.meal,scheduled,multiplier)){
    const due=makeAheadDueDate(scheduled,task);
    const key=JSON.stringify([occurrence,cookingLocalDate(scheduled),source.preview?'preview':calendar.assignedAt?.[occurrence]||'',task.id]),identity=JSON.stringify([plan.id,occurrence,cookingLocalDate(scheduled),task.id]);if(seen.has(identity))continue;seen.add(identity);
    rows.push({plan:real,entry,task,key,preview:source.preview===true,due:cookingLocalDate(due),scheduled:cookingLocalDate(scheduled),complete:makeAheadTaskComplete(real,key)});
   }
  }
 }
 /* 2026-12-14: a saved (carried) reminder whose meal now has a different date (paused / moved to next week) is dropped; the live row for the new date decides if and when it shows. */
 const liveDates=new Map();for(const row of rows){const id=JSON.stringify([row.plan.id,JSON.parse(row.key)[0],row.task.id]);if(!liveDates.has(id))liveDates.set(id,new Set());liveDates.get(id).add(row.scheduled)}
 const liveOccurrences=new Set(rows.map(row=>JSON.stringify([row.plan.id,JSON.parse(row.key)[0],row.scheduled])));
 for(const plan of mealPlans)for(const saved of plan.makeAheadPending||[]){
  if(!saved||typeof saved.key!=='string'||!saved.entry?.meal||!saved.task)continue;let item=saved;const parts=JSON.parse(item.key);
  {const dates=liveDates.get(JSON.stringify([plan.id,parts[0],item.task.id]));if(dates&&!dates.has(item.scheduled))continue;
   /* Inside the plan's displayed week the plan is the truth: a meal that was removed, replaced or moved to another day no longer has a row on this date, so its carried reminder goes too. Dates before the displayed week (rolled meals) keep theirs. */
   const weekStart=parseCookingLocalDate(plan.rotationCalendar?.weekStart||plan.mealPlanWeekStartV1);if(weekStart){const weekEnd=new Date(weekStart);weekEnd.setDate(weekEnd.getDate()+6);if(item.scheduled>=cookingLocalDate(weekStart)&&item.scheduled<=cookingLocalDate(weekEnd)&&!liveOccurrences.has(JSON.stringify([plan.id,parts[0],item.scheduled])))continue;
   /* v902 (her report 2026-12-20 10:57 PM): a week started early leaves today and the days before the new week off the plan, so a carried reminder for one of those meals goes too (it showed 'Defrost shrimp ... for tonight's dinner' with no meal planned). Meals already past keep theirs. */
   if(item.scheduled<cookingLocalDate(weekStart)&&item.scheduled>=cookingLocalDate(new Date()))continue}}
  if(item.task.autoPrep){const meal=meals.find(record=>String(record.id)===String(item.entry.meal.id));if(!automaticPrepEnabled(item.task.autoPrep)||!meal)continue;
   const context=cookingContext(plan.id,item.entry.day,item.entry.cat||meal.cat,meal,item.entry.linkedTo||JSON.parse(parts[0])[3]||null),task=projectedPreparationTasks(meal,parseCookingLocalDate(item.scheduled),occurrenceMultiplier(context)).find(task=>task.id===item.task.id);if(!task)continue;item={...item,task,due:cookingLocalDate(makeAheadDueDate(parseCookingLocalDate(item.scheduled),task))};
  }
  if(item.entry.linkedTo!=null&&makeAheadSideOff(plan,[],item.entry,item.scheduled))continue;
  const identity=JSON.stringify([plan.id,parts[0],item.scheduled,item.task.id]);if(seen.has(identity)||makeAheadTaskComplete(plan,item.key))continue;seen.add(identity);rows.push({...item,plan,preview:item.preview===true||parts[2]==='preview',complete:false});
 }
 return rows;
}
function retainDueMakeAheadTasks(){
 const today=cookingLocalDate(new Date());for(const item of scheduledMakeAheadTasks()){
  if(item.complete||item.due>today)continue;const plan=mealPlans.find(plan=>plan.id===item.plan.id);if(!plan)continue;
  const pending=(plan.makeAheadPending||[]).filter(saved=>!makeAheadTaskComplete(plan,saved.key));
  if(!pending.some(saved=>saved.key===item.key))pending.push({key:item.key,due:item.due,scheduled:item.scheduled,task:{...item.task},entry:{day:item.entry.day,cat:item.entry.cat,linkedTo:item.entry.linkedTo,meal:{id:item.entry.meal.id,name:item.entry.meal.name}}});plan.makeAheadPending=pending;
 }
}
function makeAheadDueDate(scheduled,task){
 const due=new Date(scheduled);if(task.hoursBefore!==undefined)due.setTime(due.getTime()-task.hoursBefore*3600000);else if(Number.isInteger(task.daysBefore))due.setDate(due.getDate()-task.daysBefore);else due.setTime(due.getTime()-task.daysBefore*86400000);return due;
}
function editPreparationTask(item){
 if(document.querySelector('.preparation-task-dialog'))return;
 const meal=meals.find(meal=>String(meal.id)===String(item.entry.meal.id)),original=meal&&recipeMakeAheadTasks(meal).find(task=>task.id===item.task.id);if(!original)return;const task={...item.task};
 const baseline=JSON.stringify(original),d=recipeBulkDialog('Edit preparation task',null,true),mount=document.createElement('div');d.overlay.classList.add('preparation-task-dialog');d.panel.append(mount);
 const editor=buildMakeAheadEditor({...meal,makeAheadTasks:[{...task}]},mount,{single:true});editor.id='preparationTaskDraft';editor.open=true;editor.querySelector('summary').hidden=true;mount.remove();
 editor.querySelectorAll('[aria-label="Remove preparation task"],[aria-label="Add preparation task"]').forEach(button=>button.hidden=true);
 const error=document.createElement('p');error.className='recipe-bulk-error';error.setAttribute('role','status');const actions=document.createElement('div');actions.className='meal-unified-actions';
 const save=document.createElement('button'),cancel=document.createElement('button');save.type=cancel.type='button';setIconButton(save,'save','Save preparation task');setIconButton(cancel,'cancel','Cancel preparation edit');cancel.onclick=d.close;let saving=false;
 save.onclick=()=>{if(saving)return;const draft=editor.readDraft()[0];if(!draft||!editor.validDraft()){error.textContent='Enter a task and a valid lead time.';return}
  const current=meals.find(record=>String(record.id)===String(meal.id)),existing=current&&recipeMakeAheadTasks(current).find(record=>record.id===task.id);
  if(!existing||JSON.stringify(existing)!==baseline){error.textContent='This reminder changed. Cancel and reopen it to edit the latest version.';return}
  saving=true;try{applyRecipeBulk([String(current.id)],{}, {render:false,viewerEdit:{sourceId:String(current.id),fields:{makeAheadTasks:[...rawMakeAheadTasks(current).filter(record=>record?.id!==task.id),task.autoPrep?editedAutomaticTask(task,{...draft,id:task.id}):{...draft,id:task.id}]},owner:'preparation:'+current.id+':'+task.id}});d.close();renderList();const parent=document.querySelector('[data-make-ahead-recipe]');if(parent){const record=meals.find(meal=>String(meal.id)===parent.dataset.makeAheadRecipe);parent.remove();if(record)openMakeAheadTasks(record)}}catch(e){error.textContent='Reminder could not be saved: '+e.message}finally{saving=false}
 };
 actions.append(save,cancel);d.panel.append(error,actions);fitOneTimeMealViewport(d.overlay,d.panel);editor.querySelector('.make-ahead-description')?.focus({preventScroll:true});
}
function bindPreparationTaskPress(row,item){
 let timer=null,start=null,held=false;const stop=()=>{clearTimeout(timer);timer=null};
 row.addEventListener('pointerdown',event=>{if(event.button!==0)return;stop();held=false;start=null;if(event.target.closest('input'))return;start={x:event.clientX,y:event.clientY};timer=setTimeout(()=>{held=true},holdMs())});
 row.addEventListener('pointermove',event=>{if(start&&Math.hypot(event.clientX-start.x,event.clientY-start.y)>16){stop();start=null}});
 row.addEventListener('pointerup',event=>{stop();if(start&&held){event.preventDefault();event.stopPropagation();editPreparationTask(item)}start=null});
 for(const event of ['pointercancel','pointerleave'])row.addEventListener(event,()=>{stop();start=null});
 row.addEventListener('click',event=>{if(held){event.preventDefault();event.stopImmediatePropagation();held=false}},true);
 row.addEventListener('touchend',event=>{if(held)event.preventDefault()},{passive:false});
 row.addEventListener('contextmenu',event=>event.preventDefault());
}
function makeAheadTaskDescription(item,todayContext=false){
 if(item.task.leftover==='freeze')return item.task.description;/* v956 (O33): it names its own days */
 const planName=String(item.plan.name||'meal'),name=/^(breakfast|lunch|dinner|supper|snacks?|soups?|salads?)$/i.test(planName)?planName.toLocaleLowerCase():planName;
 const tomorrow=new Date();tomorrow.setDate(tomorrow.getDate()+1);const useTomorrow=todayContext&&!rotationWeekOffset&&item.scheduled===cookingLocalDate(tomorrow),useToday=todayContext&&!rotationWeekOffset&&item.scheduled===cookingLocalDate(new Date()),group=String(item.entry.cat||'').trim(),slot=showMealPlanTabs&&/^(soups?|salads?|breakfast|lunch|dinner|supper|snacks?)$/i.test(group)?group.toLocaleLowerCase():name;
 const bareMarinate=/^marinate$/i.test(String(item.task.description).trim()),mealWord=showMealPlanTabs?slot:'dinner';
 let context=(bareMarinate?' ':' for ')+(useToday?(item.task.autoPrep==='defrost'&&mealWord==='dinner'?'tonight':'today'):useTomorrow?'tomorrow':item.entry.day)+(showMealPlanTabs?'’s '+slot:'');
 if(bareMarinate&&(useToday||useTomorrow))context=' '+(useToday?(mealWord==='dinner'?'tonight’s':'today’s'):'tomorrow’s')+' '+mealWord;/* v730 (S50): 'Marinate tonight’s dinner' */
 const displayedOffset=allMealsActive?overviewWeekOffset:rotationWeekOffset;
 if(item.preview&&!displayedOffset&&!useTomorrow&&!useToday)context+=' next week';
 return item.task.description+context;
}
// v788 (her 13:13): a card in the upper two thirds of the visible page stays put; otherwise the page scrolls so it sits near the middle, not at the very top.
// highlightPageCard then plays the tapped to-do's shadow once scrolling stops. Shared by to-dos and a group picked in search (S261, v939).
// at / keep: where its middle goes, and how low it may already be, as parts of the visible page (a group from search sits a little higher, v941).
function bringPageCardIntoView(el,at=1/2,keep=2/3){
 const r=el.getBoundingClientRect(),nav=document.getElementById('mealBottomNav'),bottom=nav?.offsetHeight?nav.getBoundingClientRect().top:innerHeight,inView=r.top>=0&&(r.top+r.bottom)/2<=bottom*keep;
 const top=Math.max(0,scrollY+r.top-Math.max(8,bottom*at-r.height/2)),moves=!inView&&Math.abs(Math.min(top,document.documentElement.scrollHeight-innerHeight)-scrollY)>2;
 if(moves)scrollTo({top,behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'instant':'smooth'});
 return moves;
}
// moving: a slide was just asked for, so give a slow phone time to start it (v941; the highlight could play before the page moved).
function highlightPageCard(card,moving=false){
 let quiet;const highlight=()=>{clearTimeout(quiet);window.removeEventListener('scroll',settle);if(!card.isConnected)return;card.classList.add('preparation-meal-target');setTimeout(()=>card.classList.remove('preparation-meal-target'),2200)},settle=()=>{clearTimeout(quiet);quiet=setTimeout(highlight,140)};
 window.addEventListener('scroll',settle,{passive:true});quiet=setTimeout(highlight,moving?800:140);
}
function navigateToPreparationMeal(item){
 const occurrence=rotationOccurrenceKey({...item.entry,planId:item.plan.id}),matches=(plan,entry)=>rotationOccurrenceKey({...entry,planId:plan.id})===occurrence&&cookingLocalDate(scheduledOccurrenceDate({...entry,planId:plan.id},plan.rotationCalendar))===item.scheduled;
 const locate=()=>{const plan=mealPlans.find(plan=>plan.id===item.plan.id);if(!plan)return null;if(item.task?.leftover==='thaw')return {plan,offset:item.scheduled>cookingLocalDate(new Date(new Date(mealPlanWeekStart(plan)).setDate(mealPlanWeekStart(plan).getDate()+6)))?1:0};
  if(!item.preview&&recipePlanEntries(plan.id).some(entry=>matches(plan,entry)))return {plan,offset:0};
  const source=previewNextWeekPlans().find(source=>source.plan.id===plan.id);
  return source?.entries.some(entry=>matches(source.plan,entry))?{plan,offset:1}:null;
 };
 if(!locate()){showAppMessage('This planned meal is no longer available.');return}
 document.querySelector('[data-make-ahead-recipe]')?.remove();
 if(recipeViewer)closeRecipeViewer();
 navigateAfterSettings(()=>{
  const target=locate();if(!target){showAppMessage('This planned meal is no longer available.');return}
  if(activePlanId!==target.plan.id)loadMealPlan(target.plan.id,false);
  showTop=true;groceryTabActive=false,aiTabActive=false;allMealsActive=false;mealsEventsOpen=false;rotationWeekOffset=target.offset;editId=null;render();
  requestAnimationFrame(()=>{const meal=[...document.querySelectorAll('#list [data-rotation-occurrence]')].find(node=>node.dataset.rotationOccurrence===occurrence);
   if(!meal)return;const card=meal.closest('.plan-meal-card,.top-recipe-wrap,.all-meals-day');const moving=bringPageCardIntoView(card||meal);
   meal.focus({preventScroll:true});if(card)highlightPageCard(card,moving);
  });
 });
}
function makeAheadReminderRow(item,today=false,options={}){
 const label=document.createElement('div');label.className='make-ahead-reminder'+(item.complete?' make-ahead-complete':'');label.dataset.makeAheadKey=item.key;label.dataset.planId=String(item.plan.id);const check=document.createElement('input');check.type='checkbox';check.className='check';check.checked=item.complete;
 const text=document.createElement('button');text.type='button';text.className='make-ahead-task-link';text.textContent=makeAheadTaskDescription(item,today);check.setAttribute('aria-label',text.textContent);
 // Week: task text does not open the meal (checkbox and long-press editing unchanged).
 text.onclick=event=>{event.preventDefault();event.stopPropagation();if(options.navigate!==false)navigateToPreparationMeal(item)};if(options.navigate===false)text.classList.add('make-ahead-task-plain');
 check.onchange=()=>setMakeAheadComplete(item,check.checked);label.append(check,text);bindPreparationTaskPress(label,item);return label;
}
// Plan ahead: "Shop early for X?" appears a week before a planned meal with Shop early on. Checking it only
// dismisses the reminder; nothing is added to groceries.
function shopEarlyReminders(){return [];/* Shop early now adds the meal's groceries from a chosen date (see getGroceryContributions). */if(typeof plannedMealsFor!=='function')return [];const today=cookingLocalDate(new Date());return plannedMealsFor().filter(p=>{if(!p.shopEarly||p.shopDismissed||p.date<=today)return false;const start=parseCookingLocalDate(p.date);start.setDate(start.getDate()-7);return cookingLocalDate(start)<=today}).sort((a,b)=>a.date.localeCompare(b.date))}
function shopEarlyReminderRow(item){
 const row=document.createElement('div');row.className='make-ahead-reminder shop-early-reminder';row.dataset.plannedId=item.id;
 const check=document.createElement('input');check.type='checkbox';check.className='check';
 const text=document.createElement('span');text.className='make-ahead-task-link make-ahead-task-plain';text.textContent='Shop early for '+(item.mealId==null?item.name:meals.find(m=>String(m.id)===String(item.mealId))?.name||'your planned meal')+' ('+parseCookingLocalDate(item.date).toLocaleDateString(undefined,{weekday:'short',month:'short',day:'numeric'})+')?';check.setAttribute('aria-label',text.textContent);
 check.onchange=()=>{if(!check.checked)return;const before=JSON.parse(captureState());before.plannedMealsUndo=localStorage.getItem(PLANNED_MEALS_KEY);const list=plannedMealsFor();const target=list.find(p=>p.id===item.id);if(!target)return;target.shopDismissed=true;writePlannedMeals(activePlanId,list);snapshot(JSON.stringify(before));setTimeout(()=>renderTodayTodo(scheduledMakeAheadTasks(true)),450)};
 row.append(check,text);return row;
}
// A carried-over sourdough reminder is dropped once the day it was for has passed (its planned meal is gone).
// Any reminder, automatic or manual, also goes once its meal is marked cooked: the meal's Last cooked date is on or after
// the day it was scheduled (2026-11-24: manual tasks work the same as automatic ones).
function prepMealCookedOnOrAfter(item){
 if(item.task?.leftover)return false;/* v956 (O33): cooking it is what brings the freezing and defrosting */
 if(typeof item.scheduled!=='string')return false;
 const when=item.entry?.meal?.lastCooked?new Date(item.entry.meal.lastCooked):null;return !!when&&!Number.isNaN(when.getTime())&&cookingLocalDate(when)>=item.scheduled;
}
function stalePrepReminder(item,today=cookingLocalDate(new Date())){if(prepMealCookedOnOrAfter(item))return true;/* v903 (her rule 2026-12-21 8:04 AM, widens v529): every reminder, her own ones too, carries forward only until its meal day has passed (or it is checked / the meal is cooked) */return typeof item.scheduled==='string'&&item.scheduled<today}
function defrostPrepTask(item){return item.task?.autoPrep==='defrost'||/\b(defrost|thaw)\w*\b/i.test(item.task?.description||'')}
function makeAheadTaskVisible(item,today=cookingLocalDate(new Date())){return typeof item.scheduled==='string'&&item.scheduled>=today&&!stalePrepReminder(item,today)}
function makeAheadCardDate(item){return item.due}
function appendMakeAheadDay(card,day,rows,start=makeAheadWeekStart()){
 const due=cookingLocalDate(cookingDateInWeek(day,start)),today=cookingLocalDate(new Date());for(const item of rows.filter(item=>makeAheadTaskVisible(item,today)&&makeAheadCardDate(item,today)===due))card.append(makeAheadReminderRow(item));
}
function makeAheadIndicator(meal){if(!makeAheadDisplayPrefs.showMakeAheadReminders||!recipeMakeAheadTasks(meal).length)return null;const b=document.createElement('button');b.type='button';b.className='recipe-personal-icon';setRecipeToolbarIcon(b,'prep','To-dos: '+(meal.name||'Recipe'));b.onclick=e=>{e.preventDefault();e.stopPropagation();openMakeAheadTasks(meal)};for(const event of ['pointerdown','pointerup','touchstart','touchend','dblclick'])b.addEventListener(event,e=>e.stopPropagation());return b}
function openMakeAheadTasks(meal){
 const shade=document.createElement('div');shade.className='recipe-timer-dialog';shade.setAttribute('role','dialog');shade.setAttribute('aria-label','To-dos: '+meal.name);shade.dataset.makeAheadRecipe=String(meal.id);const panel=document.createElement('div'),heading=document.createElement('strong');heading.textContent=meal.name||'To-dos';panel.append(heading);
 const rows=scheduledMakeAheadTasks().filter(item=>String(item.entry.meal.id)===String(meal.id)&&makeAheadTaskVisible(item));if(rows.length)for(const item of rows){const line=makeAheadReminderRow(item);panel.append(line)}else for(const task of recipeMakeAheadTasks(meal)){const p=document.createElement('p');p.textContent=task.description+' · '+makeAheadTiming(task.daysBefore,task.hoursBefore);panel.append(p)}
 const close=document.createElement('button');close.type='button';setIconButton(close,'cancel','Close to-dos');close.onclick=()=>shade.remove();panel.append(close);shade.append(panel);shade.onclick=e=>{if(e.target===shade)shade.remove()};shade.onkeydown=e=>{if(e.key==='Escape')shade.remove()};document.body.append(shade);close.focus({preventScroll:true});
}

function buildRecipeTweakingEditor(meal){
 const control=document.createElement('section');control.id='editorNeedsTweaking';control.className='meal-editor-adjusting';
 const row=document.createElement('div');row.className='meal-editor-adjusting-row';const label=document.createElement('label');label.className='meal-checkbox-option';
 const state=document.createElement('input');state.type='checkbox';state.id='editNeedsTweaking';state.checked=meal.needsTweaking===true;label.append(state,document.createTextNode('Needs Adjusting'));
 const note=document.createElement('textarea');note.id='editNeedsTweakingNote';note.className='editor-tweaking-note';note.value=typeof meal.needsTweakingNote==='string'?meal.needsTweakingNote:'';note.placeholder='What would you change? (optional)';note.setAttribute('aria-label','Needs Adjusting note');
 const toggle=document.createElement('button');toggle.type='button';toggle.className='meal-editor-note-toggle';toggle.setAttribute('aria-label','Expand or collapse adjustment note');toggle.setAttribute('aria-controls',note.id);toggle.innerHTML='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m6 9 6 6 6-6"/></svg>';
 let expanded=state.checked;
 const refresh=()=>{toggle.hidden=!state.checked;note.hidden=!state.checked||!expanded;toggle.setAttribute('aria-expanded',String(state.checked&&expanded));control.dispatchEvent(new Event('input',{bubbles:true}))};
 toggle.onclick=()=>{expanded=!expanded;refresh()};
 state.onchange=()=>{
  if(state.checked){expanded=true;refresh();return}
  if(!note.value.trim()){refresh();return}
  state.checked=true;refresh();const dialog=recipeBulkDialog('Uncheck Needs Adjusting?',()=>state);
  const text=document.createElement('p');text.textContent='Keep the adjustment note for later, or delete it?';dialog.panel.append(text);
  const actions=document.createElement('div');actions.className='meal-unified-actions';
  for(const [title,clear]of [['Keep note',false],['Delete note',true]]){const button=document.createElement('button');button.type='button';button.className='smallbtn'+(title==='Keep note'?' recommended-choice':'');button.textContent=title;button.onclick=()=>{state.checked=false;if(clear)note.value='';expanded=false;refresh();dialog.close()};actions.append(button)}
  const close=document.createElement('button');close.type='button';setIconButton(close,'cancel','Close adjustment confirmation');close.onclick=dialog.close;actions.append(close);dialog.panel.append(actions);actions.firstElementChild.focus({preventScroll:true});
 };
 row.append(label,toggle);control.append(row,note);refresh();$('rotation').closest('label').before(control);
}
function openNeedsTweaking(meal,updated=null,editing=false){
 if(document.getElementById('needsTweakingDialog'))return;
 markCardControlUsed('needs');
 // Closing an editor can restore cloned records before the original icon tap runs.
 meal=meals.find(current=>String(current.id)===String(meal?.id));if(!meal)return;
 if(recipeViewer?.linkEdit){recipeLinkMessage(recipeViewer,'Save or cancel ingredient links before editing Needs Adjusting.');return}
 const focus=document.activeElement,shade=document.createElement('div');shade.id='needsTweakingDialog';shade.style.cssText='position:fixed;inset:0;z-index:35000;background:#0008;display:flex;align-items:center;justify-content:center;padding:18px';
 const panel=document.createElement('section');panel.className='recipe-tweaking-popup';panel.setAttribute('role','dialog');panel.setAttribute('aria-modal','true');panel.setAttribute('aria-labelledby','needsTweakingTitle');panel.style.cssText='background:#fff;color:#242424;border-radius:16px;padding:18px;width:100%;max-width:480px;max-height:85dvh;overflow:auto;box-shadow:0 12px 36px #0003';
 const recipe=document.createElement('p');recipe.textContent=meal.name||'Recipe';recipe.style.cssText='margin:2px 0 8px;color:#65717e;overflow-wrap:anywhere;font-size:14px';
 const label=document.createElement('label');label.htmlFor='needsTweakingNote';label.textContent='What would you change? (optional)';
 const field=document.createElement('textarea');field.id='needsTweakingNote';field.rows=4;field.value=typeof meal.needsTweakingNote==='string'?meal.needsTweakingNote:'';field.placeholder='Needs Adjusting';field.style.cssText='display:block;width:100%;resize:vertical;min-height:100px;margin:6px 0 10px;border:1px solid #ccc;border-radius:9px;padding:10px;font:inherit;font-size:16px;background:#fff;color:#242424';
 const status=document.createElement('p');status.setAttribute('role','status');status.style.cssText='margin:0;color:#825a13;font-size:14px';
 const inert=[...document.body.children].map(el=>[el,el.inert]);for(const [el]of inert)el.inert=true;
 const close=()=>{shade.remove();for(const [el,was]of inert)if(el.isConnected)el.inert=was;if(focus?.isConnected)focus.focus({preventScroll:true})};
 const heading=recipeTweakingHeading(meal,()=>{},'needsTweakingTitle');heading.querySelector('.recipe-tweaking-trash')?.remove();
 const actions=document.createElement('div');actions.className='meal-unified-actions';
 const save=document.createElement('button'),trash=document.createElement('button'),cancel=document.createElement('button');for(const button of [save,trash,cancel])button.type='button';
 setIconButton(save,'save','Save Needs Adjusting');setIconButton(trash,'delete','Remove Needs Adjusting');setIconButton(cancel,'cancel','Cancel Needs Adjusting');trash.disabled=meal.needsTweaking!==true;if(meal.needsTweaking!==true)trash.style.setProperty('display','none','important');
 save.onclick=()=>{if(!meals.includes(meal)){status.textContent='This recipe changed. Close and reopen it.';return}snapshot();assignRecipeTweaking(meal,true,field.value);persist();close();refreshNeedsTweakingViews(updated)};
 trash.onclick=()=>removeRecipeNeedsTweaking(meal,updated,close);cancel.onclick=close;
 const aiOn=typeof aiFeaturesOn==='function'&&aiFeaturesOn()&&typeof openAiCardFromRecipe==='function';const adjustAi=document.createElement('button');adjustAi.type='button';
 if(aiOn){setIconButton(adjustAi,'sparkle','Adjust with AI');
  adjustAi.onclick=()=>{if(!meals.includes(meal)){status.textContent='This recipe changed. Close and reopen it.';return}const text=field.value.trim();snapshot();assignRecipeTweaking(meal,true,field.value);persist();close();refreshNeedsTweakingViews(updated);openAiCardFromRecipe('convert',meal,{extra:text,chosenId:String(meal.id),autoSend:true})}}
 actions.append(...(aiOn?[save,adjustAi,trash,cancel]:[save,trash,cancel]));panel.append(heading,recipe,label,field,status,actions);
 shade.append(panel);shade.addEventListener('click',e=>{if(e.target===shade)close()});
 shade.addEventListener('keydown',e=>{if(e.key==='Escape'){e.preventDefault();e.stopPropagation();close()}if(e.key==='Tab'){const controls=[...panel.querySelectorAll('textarea,button')],first=controls[0],last=controls.at(-1);if(e.shiftKey&&document.activeElement===first){e.preventDefault();last.focus()}else if(!e.shiftKey&&document.activeElement===last){e.preventDefault();first.focus()}}});
 document.body.append(shade);if(editId===null&&!recipeViewer)trackGroupPopup(shade,close,true);/* v840 (O26): Back closes it on the Meals tab too */fitOneTimeMealViewport(shade,panel);cancel.focus({preventScroll:true});
}
// v703 (S9): small edit window for one part of the recipe (notes or tags), opened from a pencil in the recipe view. Saves through the same shared-recipe path as the full editor.
function openRecipeSectionEditor(meal,kind){
 if(kind==='ingredients'||kind==='steps'){openViewedRecipeEditor(kind);return}/* v738 (O14): the normal editor, showing only that section */
 meal=meals.find(current=>String(current.id)===String(meal?.id));if(!meal)return;
 const noun=kind==='tags'?'tags':kind==='freezer'?'freezer steps':'notes',textKey=kind==='freezer'?'freezerNotes':'notes';
 if(recipeViewer?.linkEdit){recipeLinkMessage(recipeViewer,'Save or cancel ingredient links before editing '+noun+'.');return}
 const focus=document.activeElement,shade=document.createElement('div');shade.id='recipeSectionDialog';shade.style.cssText='position:fixed;inset:0;z-index:35000;background:#0008;display:flex;align-items:center;justify-content:center;padding:18px';
 const panel=document.createElement('section');panel.className='recipe-tweaking-popup';panel.setAttribute('role','dialog');panel.setAttribute('aria-modal','true');panel.setAttribute('aria-labelledby','recipeSectionTitle');panel.style.cssText='background:#fff;color:#242424;border-radius:16px;padding:18px;width:100%;max-width:480px;max-height:85dvh;overflow:auto;box-shadow:0 12px 36px #0003';
 const heading=document.createElement('h2');heading.id='recipeSectionTitle';heading.textContent='Edit '+noun;heading.style.cssText='margin:0 0 2px;font-size:20px';
 const recipe=document.createElement('p');recipe.textContent=meal.name||'Recipe';recipe.style.cssText='margin:2px 0 8px;color:#65717e;overflow-wrap:anywhere;font-size:14px';
 const status=document.createElement('p');status.setAttribute('role','status');status.style.cssText='margin:6px 0 0;color:#825a13;font-size:14px';
 let body,read,firstField;
 if(kind==='tags'){
  let tags=recipeLabels(meal);body=document.createElement('div');
  const chips=document.createElement('div');chips.className='recipe-tag-chips';
  const add=document.createElement('div');add.className='group-keep-add recipe-tag-add';const field=document.createElement('input');field.type='text';field.placeholder='Add a tag…';field.setAttribute('aria-label','Add a tag');field.style.cssText='font-size:16px;flex:1 1 auto;min-width:0;width:auto';add.style.cssText='display:flex;align-items:center;gap:8px;width:100%';const plus=document.createElement('button');plus.type='button';plus.className='iconbtn';setIconButton(plus,'add','Add this tag');
  const draw=()=>{chips.replaceChildren();for(const tag of tags){const c=document.createElement('span');c.className='recipe-tag-chip';c.append(tag);const x=document.createElement('button');x.type='button';x.className='recipe-tag-remove';x.textContent='×';x.setAttribute('aria-label','Remove tag '+tag);x.onclick=()=>{tags=tags.filter(t=>t!==tag);draw()};c.append(x);chips.append(c)}chips.hidden=!tags.length};
  const addTag=()=>{const v=field.value.trim().replace(/\s+/g,' ');field.value='';if(!v)return;const known=allRecipeLabels().find(n=>labelKey(n)===labelKey(v))||v;if(!tags.some(t=>labelKey(t)===labelKey(known)))tags=[...tags,known];draw()};
  plus.onclick=addTag;field.onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();addTag()}};add.append(field,plus);body.append(chips,add);draw();firstField=field;
  read=()=>{const v=field.value.trim().replace(/\s+/g,' ');return v&&!tags.some(t=>labelKey(t)===labelKey(v))?[...tags,v]:[...tags]};
 }else{
  const label=document.createElement('label');label.htmlFor='recipeSectionNotes';label.textContent=kind==='freezer'?'Freezer steps':'Notes';label.style.cssText='position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)';
  const field=document.createElement('textarea');field.id='recipeSectionNotes';field.rows=6;field.value=String(meal[textKey]||'');field.setAttribute('aria-label',kind==='freezer'?'Freezer steps':'Recipe notes');field.style.cssText='display:block;width:100%;resize:vertical;min-height:140px;margin:6px 0 4px;border:1px solid #ccc;border-radius:9px;padding:10px;font:inherit;font-size:16px;background:#fff;color:#242424';
  body=document.createElement('div');body.append(label,field);firstField=field;read=()=>field.value;
 }
 const inert=[...document.body.children].map(el=>[el,el.inert]);for(const [el]of inert)el.inert=true;
 const close=()=>{shade.remove();for(const [el,was]of inert)if(el.isConnected)el.inert=was;if(focus?.isConnected)focus.focus({preventScroll:true})};
 const actions=document.createElement('div');actions.className='meal-unified-actions';
 const save=document.createElement('button'),cancel=document.createElement('button');save.type=cancel.type='button';setIconButton(save,'save','Save '+noun);setIconButton(cancel,'cancel','Cancel');
 save.onclick=()=>{if(!meals.includes(meal)){status.textContent='This recipe changed. Close and reopen it.';return}
  if(kind==='tags'){const next=read();if(JSON.stringify(next)===JSON.stringify(recipeLabels(meal))){close();return}snapshot();assignSharedRecipeFields(meal,{labels:next})}
  else{const raw=read(),was=String(meal[textKey]||''),next=raw===was?was:raw.trim();if(next===was){close();return}snapshot();assignSharedRecipeFields(meal,kind==='freezer'?{freezerNotes:next||undefined}:{notes:next||undefined,notesFromOriginal:undefined})}
  persist();close();refreshNeedsTweakingViews()};
 cancel.onclick=close;actions.append(save,cancel);panel.append(heading,recipe,body,status,actions);
 shade.append(panel);shade.addEventListener('click',e=>{if(e.target===shade)close()});
 shade.addEventListener('keydown',e=>{if(e.key==='Escape'){e.preventDefault();e.stopPropagation();close()}if(e.key==='Tab'){const controls=[...panel.querySelectorAll('textarea,input,button')],first=controls[0],last=controls.at(-1);if(e.shiftKey&&document.activeElement===first){e.preventDefault();last.focus()}else if(!e.shiftKey&&document.activeElement===last){e.preventDefault();first.focus()}}});
 document.body.append(shade);fitOneTimeMealViewport(shade,panel);firstField.focus({preventScroll:true});
}
function renderRecipeViewer(){
 const v=recipeViewer;if(!v)return;let meal=meals.find(m=>String(m.id)===v.mealId);if(!meal){if(v.activeTab!==v.anchorTab){closeLinkedRecipeTab(v.activeTab);return}closeRecipeViewer();return}
 // v530: viewing the other version shows its content only (nothing saved); the header keeps the real recipe.
 const realMeal=meal;if(v.context&&meal.freezerOf)meal=freezerDayMeal(meal);/* S460 */else if(viewingOtherVersion(meal))meal=Object.assign({},meal,aiRecipeContent(meal.aiAltVersion));
 updateCookingTimerSoundControls();renderRecipeTabs(v);v.cover.setAttribute('aria-label','Recipe: '+(meal.name||'Untitled meal'));
 cancelRecipeAdvance(v);clearRecipeLinkGestures(v);v.guidedCleanup?.();v.syncCleanup?.();v.autoComplete.disabled=false;v.autoComplete.checked=recipeViewPrefs.autoCompleteIngredients===true;updateRecipeWakeControl(v);
 if(realMeal.spiceMix&&typeof spiceMixSpellOut==='function')spiceMixSpellOut(realMeal);
 const session=v.context?cookingSession(v.context):v.previewProgress,items=cookingItemTokens(meal),scroll=v.restoreTabScroll?v.activeTab.coverScroll:v.cover.scrollTop;const active=v.restoreTabScroll?v.activeTab.focusToken:document.activeElement?.dataset.cookingToken,scaleFocused=document.activeElement?.getAttribute('aria-label')==='Scale Recipe';const paneScroll=v.restoreTabScroll?v.activeTab.paneScroll:[...v.content.querySelectorAll('.recipe-pane')].map(p=>p.scrollTop);v.scaleCleanup?.();v.content.replaceChildren();v.cover.classList.toggle('recipe-split',recipeViewingMode()==='split');v.cover.classList.toggle('spice-mix-view',!!realMeal.spiceMix);v.cover.classList.toggle('recipe-link-editing',!!v.linkEdit);setRecipeToolbarIcon(v.mode,recipeViewingMode()==='split'?'full':'split',recipeViewingMode()==='split'?'Full View':'Split View');v.mode.setAttribute('aria-pressed',String(recipeViewingMode()==='split'));

 const multiplier=v.context?occurrenceMultiplier(v.context):v.previewScale||recipeBaseMultiplier(meal.id);buildRecipeTitleHeader(v,realMeal,multiplier);updateRecipeTimerReopenControl();renderRecipeTweakingStatus(v,realMeal);renderRecipeTiming(v,realMeal);if(typeof maybeOpenRecipeAiPopup==='function')maybeOpenRecipeAiPopup(realMeal,false);/* v739 (F2): waiting pop-up over the recipe */
 if(!v.context&&v.activeTab!==v.anchorTab&&!realMeal.spiceMix&&!(typeof spiceMixesFor==='function'&&spiceMixesFor(realMeal).some(m=>String(m.id)===v.anchorTab.mealId))){const notice=document.createElement('p');notice.className='recipe-occurrence-notice';notice.textContent='No definite scheduled occurrence for this link. Cooking progress and scaling stay in this viewer session.';v.content.append(notice)}
 if(v.linkEdit)v.linkIngredientTokens=new Set(recipeAssociationItems(meal).ingredients.map(i=>i.token));
 if(!realMeal.spiceMix&&!realMeal.leftoversCard&&typeof appendRecipeTopTip==='function')appendRecipeTopTip(v.content);/* O36 */
 const panes=document.createElement('div');panes.className='recipe-panes';v.content.append(panes);
 const ingredientsPane=document.createElement('section');ingredientsPane.className='recipe-pane recipe-ingredients-pane';ingredientsPane.setAttribute('aria-label','Ingredients');
 const divider=document.createElement('div');divider.className='recipe-divider';divider.tabIndex=0;divider.setAttribute('role','separator');divider.setAttribute('aria-label','Resize ingredient and instruction sections');divider.setAttribute('aria-orientation','horizontal');divider.setAttribute('aria-valuemin','0');divider.setAttribute('aria-valuemax','100');
 const instructionsPane=document.createElement('section');instructionsPane.className='recipe-pane recipe-instructions-pane';instructionsPane.setAttribute('aria-label','Steps');panes.append(ingredientsPane,divider,instructionsPane);
 let destination=ingredientsPane;
 const section=(name,pencil=null)=>{const h=document.createElement('h2');h.textContent=name;if(pencil){const row=document.createElement('div');row.className='recipe-section-head';row.append(h,pencil);destination.append(row)}else destination.append(h)};
 const canEditSections=!viewingOtherVersion(realMeal);
 const sectionPencil=(label,kind)=>{if(!canEditSections)return null;const b=document.createElement('button');b.type='button';b.className='recipe-section-pencil';setRecipeToolbarIcon(b,'edit',label);b.onclick=e=>{e.preventDefault();e.stopPropagation();openRecipeSectionEditor(realMeal,kind)};return b};/* v703 (S9): small pencils beside Notes and Tags */
 const tapItem=(item,kind)=>{
  const el=document.createElement('button');el.className='cooking-item';if(kind==='ingredients')fillIngredientText(el,item.text,multiplier,realMeal);else el.textContent=mixParts?.stepText?mixParts.stepText(item.text):item.text;/* v795: a step calls for the mix */
  {el.type='button';el.dataset.cookingToken=item.token;const marked=!!session?.[kind].includes(item.token);el.classList.toggle('cooking-complete',marked);el.setAttribute('aria-pressed',String(marked));el.onclick=()=>{if(v.linkEdit){if(kind==='steps')beginRecipeLinkEdit(v,item.token);return}toggleCookingItem(kind,item.token)}}
  if(kind==='steps'){el.classList.toggle('recipe-link-selected',v.linkEdit?.step===item.token||v.activeTab.sourceNavigation?.stepToken===item.token);bindRecipeStepLongPress(v,el,item.token)}else if(canEditSections&&!v.linkEdit&&!realMeal.leftoversCard)holdToEdit(el,()=>realMeal.spiceMix?openViewedRecipeEditor():openRecipeSectionEditor(realMeal,'ingredients'));/* S340; a held step edits its ingredient links */
  return el;
 };
 // v607/v608: spice mixes (the one-time tip above Ingredients, batch stepper on a mix, folded mix row in a source recipe; display only).
 const mixParts=!v.linkEdit&&typeof spiceMixViewerParts==='function'?spiceMixViewerParts(v,realMeal,meal,items,session,multiplier,tapItem):null;if(mixParts?.top)destination.append(mixParts.top);
 const cookPick=viewedCookPick(v,realMeal),freezerFirst=cookPick?.turn.kind==='meals'&&!!realMeal.freezerNotes,freezerSection=()=>{section('Freezer steps',sectionPencil('Edit freezer steps','freezer'));destination.append(freezerStepsNode(realMeal.freezerNotes))};if(freezerFirst)freezerSection();/* O62: first only when opened from the freezer task (her pick); otherwise right above Notes */
 section('Ingredients',realMeal.spiceMix?mixParts?.headSlot||null:realMeal.leftoversCard?null:sectionPencil('Edit ingredients','ingredients'));const ul=document.createElement('ul');ul.className='recipe-viewer-ingredients';{const line=recipeUnitsLine(v,realMeal,meal,multiplier);if(line)destination.append(line)}if(mixParts?.before)destination.append(mixParts.before);
 for(const item of recipeViewerIngredientOrder(meal,items)){if(mixParts?.claim(item,ul))continue;const li=document.createElement('li');li.append(v.linkEdit?buildRecipeLinkIngredient(v,item,meal,multiplier,session):tapItem(item,'ingredients'));ul.append(li)}
 if(ul.children.length)destination.append(ul);else{const p=document.createElement('p');p.className='muted';p.textContent='No ingredients saved yet.';destination.append(p)}
 if(mixParts?.after){destination.append(mixParts.after);mixParts.headReady();}
 destination=instructionsPane;const mixUses=realMeal.spiceMix&&typeof spiceMixUseRows==='function'?spiceMixUseRows(realMeal):null;/* v797: a mix page lists how much to use in each recipe */if(mixUses?.length){section('Use');destination.append(spiceMixUseList(mixUses))}else if(!realMeal.spiceMix||items.steps.length)section(realMeal.spiceMix?'Use':'Steps',realMeal.spiceMix||realMeal.leftoversCard?null:sectionPencil('Edit steps','steps'));if(!mixUses?.length&&!realMeal.spiceMix&&!realMeal.leftoversCard&&items.steps.length&&typeof appendRecipeStepsTip==='function')appendRecipeStepsTip(destination,items.steps.some(item=>recipeCookingDurations(item.text).length));/* v839 (O27) */if(v.linkNotice){const notice=document.createElement('p');notice.className='recipe-link-message';notice.textContent=v.linkNotice;destination.append(notice)}let ol=null,stepCount=0;
 for(const originalItem of mixUses?.length?[]:items.steps){const item=cleanInstructionBlock(originalItem);if(item.type==='section'){const h=document.createElement('h3');h.textContent=item.text;destination.append(h);ol=null;continue}
  if(!ol){ol=document.createElement('ol');ol.className='recipe-viewer-steps';destination.append(ol)}
  const li=document.createElement('li');li.append(tapItem(item,'steps'));addRecipeCookingTimer(li,meal,item,stepCount+1);
  ol.append(li);stepCount++;
 }
 if(realMeal.spiceMix&&!mixUses?.length&&typeof spiceMixOpenSourceButton==='function'){const go=spiceMixOpenSourceButton(realMeal);if(go){const last=ol?.lastElementChild;if(last)last.append(go);else destination.append(go)}}/* v609: the open-recipe icon sits after the steps text */
 if(!stepCount&&!realMeal.spiceMix){const p=document.createElement('p');p.className='muted recipe-import-status';p.setAttribute('role','status');p.textContent=v.importMessage||'Instructions have not been imported. You can add them in Edit meal or view the original recipe.';destination.append(p)}
 const linked=[...new Set((Array.isArray(meal.linkedMealIds)?meal.linkedMealIds:[]).map(String))].map(id=>meals.find(m=>String(m.id)===String(id))).filter(m=>m&&m.id!==meal.id);
 if(meal.recipeImportReferences?.length){const review=document.createElement('button');review.type='button';review.className='recipe-linked-link';review.textContent='Review related recipe references ('+meal.recipeImportReferences.length+')';review.onclick=()=>{if(v.linkEdit){recipeLinkMessage(v,'Save or cancel ingredient links before reviewing related recipes.');return}openRecipeImportReview([meal],false)};destination.append(review)}
 appendCookDoneLine(destination,v,realMeal);if(mixParts?.status)destination.append(mixParts.status);if(realMeal.freezerNotes&&!freezerFirst)freezerSection();appendFreezerLink(destination,realMeal);/* S460 */
 {const notesPencil=sectionPencil('Edit notes','notes');if(meal.notes||notesPencil){section('Notes',notesPencil);if(meal.notes){if(meal.notesFromOriginal&&typeof dismissibleTip==='function'){const host=document.createElement('div');host.className='notes-original-tip-host';const tip=document.createElement('p');tip.className='muted notes-original-tip';tip.textContent='These notes were for the original recipe.';host.append(tip);dismissibleTip(host,tip,'notes-for-original-recipe:'+meal.id);destination.append(host)}const p=document.createElement('div');p.className='recipe-viewer-notes';if(notesPencil)holdToEdit(p,()=>openRecipeSectionEditor(realMeal,'notes'));p.textContent=normalizeRecipeText(meal.notes);destination.append(p)}}}/* v706: Notes header and pencil show even with no notes */
 if(linked.length){section('Linked recipes');for(const child of linked){const link=document.createElement('button');link.type='button';link.className='recipe-linked-link recipe-footer-linked';link.textContent=child.name;link.insertAdjacentHTML('beforeend','<svg viewBox="0 0 24 24" aria-hidden="true"><path d="m9 6 6 6-6 6"/></svg>');link.onclick=()=>openLinkedRecipeTab(child);destination.append(link)}}/* v705 (S12): linked recipes sit below the notes */
 {const tags=recipeLabels(meal),tagPencil=sectionPencil('Edit tags','tags');if(tags.length||tagPencil){section('Tags',tagPencil);if(tags.length){const row=document.createElement('div');row.className='recipe-tag-chips recipe-viewer-tags';if(tagPencil)holdToEdit(row,()=>openRecipeSectionEditor(realMeal,'tags'));for(const t of tags){const c=document.createElement('span');c.className='recipe-tag-chip';c.textContent=t;row.append(c)}destination.append(row)}}}/* v558: tags shown as chips */

 const original=recipeDisplaySourceUrl(meal);if(original){const link=document.createElement('a');link.className='recipe-original';link.href=original;link.target='_blank';link.rel='noopener noreferrer';link.textContent='View original recipe';link.insertAdjacentHTML('beforeend','<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M14 3h7v7M21 3 10 14M10 4H4v16h16v-6"/></svg>');destination.append(link)}
 if(v.advanceSpace&&recipeViewingMode()==='split')recipeAdvanceSpacer(v,instructionsPane);
 if(v.linkIngredientTailSpace){const tail=document.createElement('div');tail.className='recipe-link-ingredient-tail';tail.setAttribute('aria-hidden','true');tail.style.height=v.linkIngredientTailSpace+'px';ingredientsPane.append(tail)}
 if(v.linkTailSpace){const tail=document.createElement('div');tail.className='recipe-link-scroll-tail';tail.setAttribute('aria-hidden','true');tail.style.height=v.linkTailSpace+'px';instructionsPane.append(tail)}
 configureRecipeSplit(v,divider,panes);[ingredientsPane,instructionsPane].forEach((p,i)=>p.scrollTop=paneScroll[i]||0);v.cover.scrollTop=scroll;if(active){const target=[...v.content.querySelectorAll('[data-cooking-token]')].find(e=>e.dataset.cookingToken===active);target?.focus({preventScroll:true})}else if(scaleFocused)scale.focus({preventScroll:true});
 renderRecipeLinkBar(v);restoreRecipeLinkViewport(v,ingredientsPane,instructionsPane,scroll,paneScroll);
 configureRecipeIngredientSync(v,meal,ingredientsPane,instructionsPane);configureGuidedCooking(v,ingredientsPane,instructionsPane);configureCurrentRecipeStep(v,meal,session);v.restoreTabScroll=false;
 // After a version switch the viewer is rebuilt at the top: go back to the first unfinished step (2026-11-24).
 if(v.returnToStepAfterRender){v.returnToStepAfterRender=false;if(session?.steps?.length)setTimeout(()=>{if(recipeViewer===v)returnToCurrentRecipeStep()},80)}
}

const cookingRecipeStates=new Map();
function reconcileAllCookingData(){
 for(const meal of meals){
  const next={id:meal.id,ingredients:meal.ingredients,instructions:meal.instructions,ingredientStepLinks:meal.ingredientStepLinks};const text=JSON.stringify(next),prior=cookingRecipeStates.get(String(meal.id));
  if(prior!==text){reconcileCookingItems(prior?JSON.parse(prior):next,next);cookingRecipeStates.set(String(meal.id),text)}
 }
 reconcileCookingSchedule();
}
function clearCycledCookingContexts(selected){
 const predicate=c=>selected.some(item=>{const parent=String(item.parentId??item.linkedTo??'');return c.planId===String(item.planId)&&c.day===item.day&&((c.mealId===String(item.meal.id)&&c.parentId===parent)||(!parent&&!item.exact&&c.parentId===String(item.meal.id)&&!rotationGroupScheduled(mealPlans.find(p=>String(p.id)===c.planId),c.day,c.cat)))});resetCookingContexts(c=>!c.scaleDate&&predicate(c));clearOccurrenceScales(c=>!c.scaleDate&&predicate(c)&&selected.some(item=>c.planId===String(item.planId)&&c.day===item.day&&(c.cat===item.cat||c.scaleGroupId===groupIdentity(item.cat)||c.parentId===String(item.meal.id)&&!rotationGroupScheduled(mealPlans.find(p=>String(p.id)===c.planId),c.day,c.cat))));
}
function clearCookingForSlots(records){
 const selected=[];
 for(const item of records){
  const id=item.mealId??item.meal?.id;if(id!=null)selected.push({planId:item.planId,day:item.day,cat:item.cat,meal:{id},parentId:item.parentId??item.linkedTo??'',exact:true});
  const plan=mealPlans.find(p=>p.id===item.planId);if(!plan||!rotationGroupScheduled(plan,item.day,item.cat))continue;
  const now=getDisplayedWeekdayMealsForPlan(plan.id===activePlanId?{...plan,weekdayCategories,weekdayMealOverrides,weekdayRecipeFilters}:plan).find(e=>e.day===item.day&&e.cat===item.cat);
  if(now)selected.push({...now,planId:item.planId,exact:true});
 }
 for(const plan of mealPlans){const entries=getDisplayedWeekdayMealsForPlan(plan.id===activePlanId?{...plan,weekdayCategories,weekdayMealOverrides,weekdayRecipeFilters}:plan).map(item=>({...item,planId:plan.id}));for(const item of cycleAffectedEntries(entries,selected.filter(x=>x.planId===plan.id),plan))selected.push({...item,exact:true})}
 clearCycledCookingContexts(selected);
}
function clearCookingForCycleBack(previous){
 const changed=previous.cookingCycledContexts||previousRotationSlots(previous).filter(old=>{
  const plan=mealPlans.find(p=>p.id===old.planId);const now=plan&&getDisplayedWeekdayMealsForPlan(plan).find(e=>e.day===old.day&&e.cat===old.cat);
  return !now||String(now.meal.id)!==String(old.meal.id);
 });
 clearCookingForSlots(changed);
}

function updateRecipeWakeControl(view){
 if(!view?.keepScreenAwake)return;const button=view.keepScreenAwake,enabled=recipeViewPrefs.keepScreenAwake!==false,active=!!view.wake&&!view.wake.released;
 const state=active?'active':!enabled?'off':view.wakePending?'requesting':typeof navigator.wakeLock?.request!=='function'||view.wakeUnavailable?'unavailable':'inactive';
 button.innerHTML='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M9 17v-2a6 6 0 1 1 6 0v2M9 17h6M10 20h4M11 23h2"/></svg>';
 button.setAttribute('aria-label','Keep screen awake');button.setAttribute('aria-description',state);button.title='Keep screen awake — '+state;button.setAttribute('aria-pressed',String(enabled));button.dataset.state=state;button.classList.toggle('active',active);
}
async function acquireRecipeWakeLock(){
 const view=recipeViewer;
 if(!view||recipeViewPrefs.keepScreenAwake===false||document.visibilityState!=='visible'||!navigator.wakeLock?.request||view.wake||view.wakePending)return;
 const generation=++view.wakeRequest;view.wakePending=true;view.wakeSuspended=false;view.wakeUnavailable=false;updateRecipeWakeControl(view);
 try{
  const lock=await navigator.wakeLock.request('screen');
  if(recipeViewer!==view||recipeViewPrefs.keepScreenAwake===false||generation!==view.wakeRequest||document.visibilityState!=='visible'){await lock.release();return}
  view.wake=lock;updateRecipeWakeControl(view);
  lock.addEventListener('release',()=>{
   if(view.wake===lock)view.wake=null;updateRecipeWakeControl(view);
   if(recipeViewer===view&&!view.wakeSuspended&&document.visibilityState==='visible'&&(view.wakeRetries||0)<2){view.wakeRetries=(view.wakeRetries||0)+1;clearTimeout(view.wakeRetry);view.wakeRetry=setTimeout(acquireRecipeWakeLock,1000)}
  },{once:true});
 }catch(e){view.wakeUnavailable=true;}
 finally{view.wakePending=false;updateRecipeWakeControl(view);if(recipeViewer===view&&generation!==view.wakeRequest&&document.visibilityState==='visible')acquireRecipeWakeLock()}
}
function releaseRecipeWakeLock(view){
 if(!view)return;view.wakeSuspended=true;view.wakeRequest++;clearTimeout(view.wakeRetry);const lock=view.wake;view.wake=null;updateRecipeWakeControl(view);
 if(lock&&!lock.released)Promise.resolve(lock.release()).catch(()=>{});
}
document.addEventListener('visibilitychange',()=>{

 const view=recipeViewer;if(!view)return;
 if(document.visibilityState==='visible'){view.wakeRetries=0;acquireRecipeWakeLock()}else releaseRecipeWakeLock(view);
});

window.addEventListener('beforeunload',()=>{recipePageLeaving=true});
window.addEventListener('pagehide',()=>{recipePageLeaving=true;if(recipeViewer)releaseRecipeWakeLock(recipeViewer)});
window.addEventListener('pageshow',()=>{recipePageLeaving=false;requestRecipeImportResume();if(recipeViewer){recipeViewer.wakeRetries=0;acquireRecipeWakeLock()}});