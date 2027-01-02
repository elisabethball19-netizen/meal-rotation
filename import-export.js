function recipeNotesText(value){return (Array.isArray(value)?value:[value]).filter(x=>x!=null).map(x=>normalizeRecipeText(typeof x==='object'?(x.text||x.description||x.name||''):x)).filter(Boolean).join('\n\n')}
// Parse only explicit instruction fields; never infer cooking directions from ingredients or notes.
function importedInstructionBlocks(value,depth=0){
 if(depth>24||value==null)return [];
 if(Array.isArray(value))return value.flatMap(v=>importedInstructionBlocks(v,depth+1));
 if(typeof value==='string'){
  const text=value.trim();if(!text)return [];
  if(/^[\[{]/.test(text)){try{const parsed=JSON.parse(text);if(parsed&&typeof parsed==='object')return importedInstructionBlocks(parsed,depth+1)}catch(e){}}
  // A fully bold sentence is still a cooking step, not an empty sequence of headings.
  return instructionBlocks(text.replace(/^\s*\*\*(\d+)\*\*\s*(?=\S)/gm,'$1. ').replace(/^\s*\*\*(.+[.!?])\*\*\s*$/gm,'$1'));
 }
 if(typeof value!=='object')return [];
 const type=String(value['@type']||value.type||'').toLowerCase();
 if(value.item!=null)return importedInstructionBlocks(value.item,depth+1);
 if(value.text&&typeof value.text==='object')return importedInstructionBlocks(value.text,depth+1);
 const children=value.itemListElement??value.steps??value.sections??value.instructions;
 if(children!=null){const parsed=importedInstructionBlocks(children,depth+1),heading=value.name||value.title||(type.includes('section')?value.text:'');if(parsed.length||type.includes('section'))return [...(heading?[{type:'section',text:normalizeRecipeText(heading)}]:[]),...parsed];return importedInstructionBlocks(value.text??value.description??value.name??'',depth+1)}
 for(const key of ['@value','value','html','markdown'])if(typeof value[key]==='string'&&value[key].trim())return importedInstructionBlocks(value[key],depth+1);
 const keys=Object.keys(value);if(keys.length&&keys.every(k=>/^\d+$/.test(k)))return keys.sort((a,b)=>Number(a)-Number(b)).flatMap(k=>importedInstructionBlocks(value[k],depth+1));
 return instructionBlocks(value);
}
function recipeImportInstructionValue(record){
 const values=['recipeInstructions','instructions','directions','method','steps'].map(key=>record?.[key]).filter(value=>value!=null);
 return values.find(value=>cleanupRecipeInstructions(value).instructions.some(block=>block.type==='step'&&block.text.trim()))??values.find(value=>importedInstructionBlocks(value).length)??values[0]??[];
}
function recipeInstructionReferenceResolver(root){
 const nodes=new Map(),visited=new WeakSet();
 function collect(value,depth=0){if(!value||typeof value!=='object'||depth>30||visited.has(value))return;visited.add(value);if(typeof value['@id']==='string'&&(!nodes.has(value['@id'])||Object.keys(value).length>Object.keys(nodes.get(value['@id'])).length))nodes.set(value['@id'],value);Object.values(value).forEach(child=>collect(child,depth+1))}collect(root);
 function resolve(value,seen=new Set(),depth=0){
  if(depth>24||value==null)return null;if(Array.isArray(value))return value.map(item=>resolve(item,new Set(seen),depth+1)).filter(item=>item!=null);
  if(typeof value!=='object')return value;
  const id=value['@id'];if(id&&nodes.has(id)){if(seen.has(id))return null;seen.add(id);value={...nodes.get(id),...value}}
  const copy={...value};for(const key of ['item','itemListElement','steps','sections','instructions','text','description'])if(copy[key]&&typeof copy[key]==='object')copy[key]=resolve(copy[key],new Set(seen),depth+1);return copy;
 }return resolve;
}
function recipeInstructionContainerHtml(node){
 const copy=node.cloneNode(true);copy.querySelectorAll('script,style,nav,footer,[role="navigation"],.advertisement,.adsbygoogle,[data-ad-slot]').forEach(el=>el.remove());
 return copy.getAttribute('content')||copy.innerHTML;
}
// Serving size shown in a recipe card's own markup (v431). WP Recipe Maker keeps the number and the unit
// apart ('8' + 'servings' / 'cookies'), so join them and let recipeImportServings decide.
function recipeCardServingsText(node){
 const wprm=node.querySelector('.wprm-recipe-servings');
 if(wprm){const number=(wprm.getAttribute('data-servings')||wprm.textContent||'').trim(),unit=node.querySelector('.wprm-recipe-servings-unit')?.textContent?.trim()||'';if(number)return unit?number+' '+unit:number}
 for(const selector of ['.tasty-recipes-yield','.mv-create-yield','.recipe-yield','.recipe-servings']){const text=node.querySelector(selector)?.textContent?.trim();if(text)return /serv|yield|people|person|portion/i.test(text)||/^\d/.test(text)?text:''}
 return '';
}
function recipeCardRecords(doc){
 const scopes=[...doc.querySelectorAll('[itemscope][itemtype*="Recipe"],.h-recipe,.hrecipe,.wprm-recipe-container,.tasty-recipes,.recipe-card')];
 const nodes=scopes.filter(node=>!scopes.some(parent=>parent!==node&&parent.contains(node)));
 if(!nodes.length&&doc.querySelector('[itemprop~="recipeInstructions"],.wprm-recipe-instructions-container,.tasty-recipes-instructions,.recipe-instructions'))nodes.push(doc.body);
 return nodes.flatMap(node=>{
  const get=selector=>{const el=node.querySelector(selector);return el?.getAttribute('content')||el?.getAttribute('datetime')||el?.textContent?.trim()||''};
  const name=get('[itemprop~="name"],.wprm-recipe-name,.tasty-recipes-title,.p-name,.fn,h1')||(nodes.length===1?doc.querySelector('h1')?.textContent?.trim():'');if(!name)return [];
  const all=[...node.querySelectorAll('[itemprop~="recipeInstructions"],.wprm-recipe-instructions-container,.tasty-recipes-instructions,.recipe-instructions,.e-instructions,.instructions')];
  const instructionNodes=all.filter(el=>!all.some(parent=>parent!==el&&parent.contains(el)));
  const recipeInstructions=instructionNodes.map(recipeInstructionContainerHtml).join('\n');
  const ingredients=[...node.querySelectorAll('[itemprop~="recipeIngredient"],.p-ingredient,.ingredient,.wprm-recipe-ingredient,.tasty-recipes-ingredients li')].map(el=>el.getAttribute('content')||el.textContent.trim());
  return [{name,recipeInstructions,recipeIngredient:ingredients,recipeCategory:[...node.querySelectorAll('[itemprop~="recipeCategory"]')].map(el=>el.textContent.trim()),notes:get('[itemprop~="recipeNotes"],.wprm-recipe-notes,.tasty-recipes-notes,.notes'),prepTime:get('[itemprop~="prepTime"]'),cookTime:get('[itemprop~="cookTime"]'),totalTime:get('[itemprop~="totalTime"]'),recipeYield:get('[itemprop~="recipeYield"]')||recipeCardServingsText(node),url:node.querySelector('[itemprop~="url"]')?.getAttribute('href')||doc.querySelector('link[rel="canonical"]')?.getAttribute('href')||''}];
 });
}
function mergeRecipeCardInstructions(records,cards){
 const result=records.map(record=>({...record}));
 for(const card of cards){
  const matches=result.filter(record=>recipeReferenceTitle(record.name||record.title)===recipeReferenceTitle(card.name)||recipeReferenceUrl(record.url||record['@id'])&&recipeReferenceUrl(record.url||record['@id'])===recipeReferenceUrl(card.url));
  // Merge only corroborated recipe identities; related cards remain separate.
  const target=matches.length===1?matches[0]:null;
  if(target){
   if(!cleanupRecipeInstructions(recipeImportInstructionValue(target)).instructions.some(block=>block.type==='step'))target.recipeInstructions=card.recipeInstructions;
   if(!recipeImportIngredients(target).length&&recipeImportIngredients(card).length)target.recipeIngredient=card.recipeIngredient;
   for(const key of ['prepTime','cookTime','totalTime'])if(recipeImportMinutes(target[key])===''&&recipeImportMinutes(card[key])!=='')target[key]=card[key];
   if(recipeImportServings(target.recipeYield)===''&&recipeImportServings(card.recipeYield)!=='')target.recipeYield=card.recipeYield;
  }
  else if(!matches.length)result.push(card);
 }return result;
}
// Import-only cleanup. Viewing or restoring an existing recipe never invokes this.
function recipeReferenceTitle(value){return normalizeRecipeText(value).normalize('NFKC').toLowerCase().replace(/\s+/g,' ').trim()}
function recipeReferenceUrl(value){
 try{const u=new URL(String(value||''));if(!['http:','https:'].includes(u.protocol))return '';
  if(/^(?:www\.|android\.)?recipesage\.com$/i.test(u.hostname)){const uuid=u.href.match(/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}/i);if(uuid)return recipeSageShareUrl(uuid[0].toLowerCase())}
  u.hash='';for(const key of [...u.searchParams.keys()])if(/^(?:utm_.+|fbclid|gclid)$/i.test(key))u.searchParams.delete(key);u.searchParams.sort();return u.href;
 }catch(e){return ''}
}
function recipeImportReference(value){
 if(value==null)return null;
 let name='',url='',sourceId='';
 if(typeof value==='object'){name=String(value.name||value.title||'');url=recipeReferenceUrl(value.url||value.recipeUrl||value.sourceUrl||value['@id']);sourceId=String(value.sourceId||value.importSourceId||value.recipeSageId||value.identifier||value.recipeId||value.id||value.uuid||'').trim()}
 else{const text=String(value).trim(),link=text.match(/^\[([^\]]+)\]\((https?:\/\/[^\s]+)(?:\s+"[^"]*")?\)$/i);if(link){name=link[1];url=recipeReferenceUrl(link[2])}else if(recipeReferenceUrl(text))url=recipeReferenceUrl(text);else if(recipeSageUuidPattern.test(text)||/^\d+$/.test(text))sourceId=text;else name=text}
 if(!sourceId&&/^https:\/\/android\.recipesage\.com\/api\/share\/recipe\//i.test(url))sourceId=url.split('/').at(-1);
 if(recipeSageUuidPattern.test(sourceId)){sourceId=sourceId.toLowerCase();if(!url)url=recipeSageShareUrl(sourceId)}
 name=normalizeRecipeText(name).replace(/^[-*•]\s+/,'').trim();return name||url||sourceId?{name,url,sourceId}:null;
}
function mergeRecipeImportReferences(...lists){
 const result=[],seen=new Set();for(const value of lists.flat()){const ref=recipeImportReference(value);if(!ref)continue;const key=ref.url?'url:'+ref.url:ref.sourceId?'id:'+ref.sourceId:'title:'+recipeReferenceTitle(ref.name);if(seen.has(key))continue;seen.add(key);result.push(ref)}return result;
}
function recipeImportLinkedReferences(r){
 const raw=r.linkedRecipes??r.linkedMeals??r.linkedRecipeIds??r.linkedMealIds??r.relatedRecipes??r.relatedMeals??[];
 return mergeRecipeImportReferences(Array.isArray(raw)?raw:typeof raw==='string'?raw.split(/[,\n;|]+/):[raw],Array.isArray(r.recipeImportReferences)?r.recipeImportReferences:[]);
}
function cleanupRecipeInstructions(value,{conservative=false}={}){
 const removed=[],related=[],imageRefs=new Set();
 // Keep link destinations until related-recipe extraction has finished.
 const prepare=(v,depth=0)=>{
  if(depth>24||v==null)return v;
  if(Array.isArray(v))return v.map(x=>prepare(x,depth+1));
  if(typeof v==='object'){const copy={...v};for(const key of ['text','description','name','title','@value','value','html','markdown','itemListElement','steps','sections','instructions'])if(key in copy)copy[key]=prepare(copy[key],depth+1);return copy}
  if(typeof v!=='string')return v;
  if(/^[\[{]/.test(v.trim())){try{const parsed=JSON.parse(v);if(parsed&&typeof parsed==='object')return prepare(parsed,depth+1)}catch(e){}}
  for(const match of v.matchAll(/!\[[^\]]*\]\[([^\]]+)\]/g))imageRefs.add(match[1].toLowerCase());
  v=v.replace(/<(https?:\/\/[^>]+)>/g,'$1');
  if(!/<\/?[a-z][^>]*>/i.test(v))return v;
  const doc=new DOMParser().parseFromString(v,'text/html');
  doc.querySelectorAll(conservative?'nav,script,style':'nav,footer,form,script,style').forEach(el=>{removed.push({text:el.textContent||el.tagName,reason:'Website navigation or metadata'});el.remove()});
  doc.querySelectorAll('img').forEach(el=>el.replaceWith('!['+(el.getAttribute('alt')||'')+']('+(el.getAttribute('src')||'')+')'));
  doc.querySelectorAll('a[href]').forEach(el=>el.replaceWith('['+el.textContent+']('+el.getAttribute('href')+')'));
  doc.querySelectorAll('h1,h2,h3,h4,h5,h6').forEach(el=>el.replaceWith('\n## '+el.textContent+'\n'));
  if(conservative)doc.querySelectorAll('footer,form').forEach(el=>el.append('\n'));
  return normalizeRecipeText(conservative?'<div>'+doc.body.innerHTML+'</div>':doc.body.innerHTML);
 };
 const blocks=importedInstructionBlocks(prepare(value));let inRelated=false,relatedLogo=false;const instructions=[];
 const cooking=/\b(?:allow|arrange|beat|blend|bring|brush|discard|divide|fold|garnish|grease|keep|leave|let|line|measure|overmix|prepare|pulse|return|rub|set|spread|sprinkle|start|strain|take|taste|toss|turn|use|wait|wash|wrap|add|bake|boil|braise|broil|chill|chop|combine|cook|cool|cover|cut|drain|fry|grill|heat|knead|marinate|mix|place|pour|preheat|reduce|refrigerate|remove|rest|roast|season|serve|simmer|slice|stir|transfer|whisk)\b/i;
 const imageUrl=text=>/^<?https?:\/\/[^\s<>]+\.(?:avif|gif|jpe?g|png|svg|webp)(?:[?#][^\s<>]*)?>?$/i.test(text);
 const metadata=text=>/^(?:(?:log|sign)\s*in|sign\s*up|create (?:an? |your )?(?:free )?account)(?:(?:\s+(?:or|and)\s+)(?:(?:log|sign)\s*in|sign\s*up|create (?:an? |your )?(?:free )?account))?(?:\s+(?:to (?:save|share|edit|view|rate|comment on) (?:this |the |your )?recipe|to RecipeSage|for free))?[.!]?$/i.test(text)||/^(?:(?:download|install|get|try) (?:the )?RecipeSage(?: app)?(?: for (?:Android|iOS))?[.!]?|forgot (?:your )?password\??|privacy policy|terms (?:of service|and conditions)|all rights reserved[.]?|powered by RecipeSage[.]?|RecipeSage|home\s*[|·]\s*recipes(?:\s*[|·]\s*(?:about|contact|log in|sign up))*)$/i.test(text)||/^(?:URL Source:\s*https?:\/\/\S+|Markdown Content:|(?:Recipe ID|Recipe UUID):\s*[0-9a-f-]{36}|Copyright\s+(?:©\s*)?\d{4}(?:[-–]\d{4})?\s+[^.!?]{1,100})$/i.test(text)||/^(?:(?:recipe\s+)?(?:created(?:\s+(?:on|at))?|date created|last[ -]*(?:edited|updated|modified)(?:\s+(?:on|at))?|updated(?:\s+(?:on|at))?|published(?:\s+(?:on|at))?|datePublished|dateModified|Published Time))\s*:?\s*(?:\d{4}[-/]\d{1,2}[-/]\d{1,2}(?:[T ,][\d: .+ZUTC-]+)?|(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\s+\d{1,2},?\s+\d{4}(?:\s+(?:at\s+)?[\d: APMapmTZ+-]+)?)\s*[.]?$/i.test(text);
 for(const block of blocks){
  let kept=[];
  const flush=()=>{if(kept.length){const next={...block,text:kept.join('\n')};instructions.push(next);kept=[]}};
  for(const line of String(block.text||'').split(/\r?\n/)){
   const plain=line.trim().replace(/^\s*(?:(?:step\s+)?\d+[.)]\s*|[-*•]\s+)/i,'').replace(/\*\*|__/g,'').trim();
   const heading=plain.replace(/^\d+\s+(?=(?:linked|related)\s+(?:recipes?|meals?))/i,'').replace(/\[([^\]]+)\]\([^)]*\)/g,'$1').replace(/^#{1,6}\s*/,'').replace(/:\s*$/,'').trim();
   const drop=reason=>removed.push({text:line,reason});
   // v437: blog sign-offs that are not cooking steps ('Please take a moment to leave a comment & rating').
   if(!conservative&&/\b(?:leave|drop|add|write)\s+(?:a\s+|me\s+a\s+|us\s+a\s+)?(?:comment|review|rating|star rating)s?\b|\b(?:rate|review)\s+(?:this|the)\s+recipe\b|\b(?:tag|follow)\s+(?:me|us)\b.{0,60}\b(?:instagram|pinterest|facebook|tiktok|youtube)\b|\bdid\s+you\s+(?:make|try)\s+(?:this|it)\b|\bpin\s+(?:this|it)\b.{0,40}\b(?:later|pinterest)\b|\bsubscribe\b.{0,60}\b(?:newsletter|email|inbox|youtube|channel)\b|\b(?:it'?s|it\s+is)\s+(?:much\s+|so\s+|greatly\s+)?appreciated\b/i.test(plain)){drop('Website sign-off');continue}
   if(!conservative&&(/^(?:linked|related)\s+(?:recipes?|meals?)$|^(?:see also|more recipes)$/i.test(heading))){flush();inRelated=true;drop('Related recipe section');continue}
   const uncertainImage=conservative&&(/\[!\[/.test(line)||[...line.matchAll(/!\[([^\]]*)\]/g)].some(m=>m[1].trim()&&!/^(?:image|photo|picture|thumbnail|img)(?:\s*\d+)?$|^recipe (?:image|photo)$/i.test(m[1].trim())));
   const withoutImages=uncertainImage?line.trim():line.replace(/\[(!\[[^\]]*\]\([^\n]*?\))\]\([^\n]*?\)/g,'$1').replace(/!\[[^\]]*\]\((?:<[^>]*>|[^)\n]*)\)|!\[[^\]]*\]\[[^\]]*\]/g,'').trim();
   const remainder=withoutImages.replace(/\*\*|__/g,'').replace(/^\s*(?:\d+(?:[.)]|\s*$)\s*|[-*•]\s+)/,'').trim();
   const definition=plain.match(/^\[([^\]]+)\]:\s*(\S+)(?:\s+.*)?$/);
   if((withoutImages!==line.trim()&&!remainder)||imageUrl(plain)||/^data:image\//i.test(plain)||(definition&&(imageRefs.has(definition[1].toLowerCase())||imageUrl(definition[2])))){if(inRelated&&/https:\/\/recipesage\.com\/app\/assets\/imgs\/logo_green_padded\.png/.test(line))relatedLogo=true;drop('Image reference');continue}
   const content=withoutImages.replace(/^\s*(?:(?:step\s+)?\d+[.)]\s*|[-*•]\s+)/i,'').replace(/\*\*|__/g,'').trim();
   const metadataText=content.replace(/\[([^\]]+)\]\([^)]*\)/g,'$1');
   if(metadata(metadataText)||recipeRepairBoilerplate(recipeRepairLegacyLine(metadataText).text,recipeRepairLegacyLine(content).links)){drop('Website metadata or account prompt');continue}
   if(inRelated){
    const ref=recipeImportReference(content),pureLink=/^(?:\[[^\]]+\]\(https?:\/\/[^\s]+\)|https?:\/\/\S+)$/i.test(content);
    if(/^(?:instructions|directions|method|preparation|cooking instructions)$/i.test(heading))inRelated=false;
    const titleOnly=inRelated&&block.type!=='section'&&content.length<=100&&/^[\p{L}][\p{L}\p{N} &'’(),/-]*$/u.test(content)&&!cooking.test(content)&&(!/[0-9]/.test(content))&&content.split(/\s+/).every(word=>/^[A-Z\p{Lu}]/u.test(word)||/^(?:a|an|and|the|with|of|for|in|or|to)$/i.test(word))&&! /\b(?:minutes?|hours?|degrees?|cups?|tbsp|tsp)\b/i.test(content);
    if(inRelated&&ref&&relatedLogo&&block.type==='section'&&content.length<=100&&content.split(/\s+/).length>1&&!cooking.test(content)){related.push(ref);drop('RecipeSage related recipe heading');relatedLogo=false;continue}
    if(inRelated&&ref&&(pureLink||titleOnly)){related.push(ref);drop('Related recipe reference');continue}
    // Any new section or uncertain prose ends the reference list, rather than eating a cooking step.
    inRelated=false;
   }
   if(!withoutImages)continue;
   if(withoutImages!==line.trim())removed.push({text:line,reason:'Inline image removed; cooking text retained'});
   kept.push(withoutImages);
  }
  flush();
 }
 return {instructions,related:mergeRecipeImportReferences(related),removed};
}
function findRelatedImportedMeal(ref,library=meals,parent=null){
 ref=recipeImportReference(ref);if(!ref)return null;
 const candidates=library.filter(m=>m!==parent&&String(m.id)!==String(parent?.id)&&!(parent?.linkGroup&&m.linkGroup===parent.linkGroup));
 const urls=m=>[m.url,m.originalRecipeUrl,m.ingredientImportUrl,m.sourceUrl].map(recipeReferenceUrl).filter(Boolean);
 let found=ref.sourceId?candidates.filter(m=>[m.importSourceId,m.recipeSageId].some(v=>String(v||'')===ref.sourceId)):[];
 if(!found.length&&ref.url)found=candidates.filter(m=>urls(m).includes(ref.url));
 if(!found.length&&ref.name)found=candidates.filter(m=>recipeReferenceTitle(m.name)===recipeReferenceTitle(ref.name)&&((!ref.sourceId&&!ref.url)||(!m.importSourceId&&!m.recipeSageId&&!urls(m).length)));
 if(found.length>1){const saved=found.filter(m=>(parent?.linkedMealIds||[]).some(id=>String(id)===String(m.id)));if(saved.length===1)return saved[0];if(found.every(m=>m.linkGroup&&m.linkGroup===found[0].linkGroup))return found[0];return null}
 return found[0]||null;
}

// References are import metadata only. Confirmed relationships use linkedMealIds.
function openRecipeImportReview(targets,previewCleanup=true){
 const rows=targets.map(m=>meals.find(x=>String(x.id)===String(m.id))).filter(Boolean).map(meal=>{
  const cleanup=cleanupRecipeInstructions(meal.instructions),references=mergeRecipeImportReferences(meal.recipeImportReferences||[],cleanup.related);
  return {meal,cleanup,references,checks:[]};
 });if(!rows.length)return;
 const originalData=JSON.stringify({cats,active,meals}),controller=new AbortController(),focus=document.activeElement;
 const overlay=document.createElement('div');overlay.id='recipeImportReview';overlay.className='recipe-import-review';overlay.setAttribute('role','dialog');overlay.setAttribute('aria-modal','true');overlay.setAttribute('aria-labelledby','recipeImportReviewTitle');
 const panel=document.createElement('section'),title=document.createElement('h2');title.id='recipeImportReviewTitle';title.textContent=previewCleanup?'Review instruction cleanup':'Review related recipes';panel.append(title);
 const help=document.createElement('p');help.textContent='Only clearly identified clutter is removed. Review the preview before saving. Related recipes are optional; only checked links will be added. Linked meals follow this recipe when it is scheduled.';panel.append(help);dismissibleTip(panel,help,'tidy-recipes-help');
 const content=document.createElement('div');content.className='recipe-import-review-content';panel.append(content);
 for(const row of rows){
  const section=document.createElement('section'),heading=document.createElement('h3');heading.textContent=row.meal.name;section.append(heading);
  if(previewCleanup){
   const info=document.createElement('p');info.textContent=row.cleanup.removed.length?row.cleanup.removed.length+' identified clutter entries or fragments removed. You can edit the proposed instructions.':'No clearly identifiable instruction clutter found. Uncertain content is preserved.';section.append(info);
   const before=document.createElement('details'),summary=document.createElement('summary');summary.textContent='Original instructions';const text=document.createElement('pre');text.textContent=instructionEditorText(row.meal.instructions);before.append(summary,text);section.append(before);
   const label=document.createElement('label');label.textContent='Proposed instructions';const area=document.createElement('textarea');area.className='ingredients-input';area.value=instructionEditorText(row.cleanup.instructions);area.setAttribute('aria-label','Proposed instructions for '+row.meal.name);label.append(area);section.append(label);row.area=area;
   if(row.cleanup.removed.length){const details=document.createElement('details'),summary=document.createElement('summary');summary.textContent='Removed content';const list=document.createElement('pre');list.textContent=row.cleanup.removed.map(item=>item.reason+': '+item.text).join('\n\n');details.append(summary,list);section.append(details)}
  }
  const linksHeading=document.createElement('h4');linksHeading.textContent='Related recipes';section.append(linksHeading);
  if(!row.references.length){const none=document.createElement('p');none.textContent='No related recipe references found.';section.append(none)}
  const shownTargets=new Set();
  for(const ref of row.references){
   const match=findRelatedImportedMeal(ref,meals,row.meal),label=document.createElement('label');label.className='recipe-import-reference';
   if(match&&shownTargets.has(String(match.id)))continue;if(match)shownTargets.add(String(match.id));
   const self=!!findRelatedImportedMeal(ref,[row.meal]);
   const cb=document.createElement('input');cb.type='checkbox';cb.checked=!!match&&(row.meal.linkedMealIds||[]).some(id=>String(id)===String(match.id));
   const ambiguous=!match&&!ref.url&&!ref.sourceId&&meals.some(m=>m!==row.meal&&recipeReferenceTitle(m.name)===recipeReferenceTitle(ref.name));
   cb.disabled=self||(!match&&(!ref.url||ambiguous));
   const text=document.createElement('span'),name=ref.name||match?.name||ref.url||ref.sourceId;
   text.textContent=name+' — '+(self?'This is the current recipe':match?'Use existing meal':ambiguous?'Existing title needs review in Linked Meals':ref.url?'Import and link':'No usable source; choose manually in Linked Meals');
   cb.setAttribute('aria-label','Link '+name);label.append(cb,text);section.append(label);row.checks.push({ref,match,cb});
  }
  content.append(section);
 }
 const status=document.createElement('p');status.setAttribute('role','status');panel.append(status);
 const relatedRotation=document.createElement('input');relatedRotation.type='checkbox';relatedRotation.checked=true;stage2FormField(panel,'Add newly imported related recipes to rotation',relatedRotation);
 const actions=document.createElement('div');actions.className='meal-unified-actions';const save=document.createElement('button'),cancel=document.createElement('button');save.type=cancel.type='button';setIconButton(save,'save','Save reviewed recipe changes');setIconButton(cancel,'cancel','Cancel recipe review');actions.append(save,cancel);panel.append(actions);overlay.append(panel);
 const inert=[...document.body.children].map(el=>[el,el.inert]);inert.forEach(([el])=>el.inert=true);document.body.append(overlay);
 const close=()=>{controller.abort();overlay.remove();for(const [el,was] of inert)if(el.isConnected)el.inert=was;focus?.isConnected&&focus.focus({preventScroll:true})};cancel.onclick=close;
 overlay.addEventListener('keydown',e=>{if(e.key==='Escape'){e.preventDefault();e.stopPropagation();close()}if(e.key==='Tab'){const items=[...overlay.querySelectorAll('button:not([disabled]),input:not([disabled]),textarea,summary')].filter(e=>e.getClientRects().length),first=items[0],last=items.at(-1);if(e.shiftKey&&document.activeElement===first){e.preventDefault();last?.focus()}else if(!e.shiftKey&&document.activeElement===last){e.preventDefault();first?.focus()}}});
 save.onclick=async()=>{
  save.disabled=true;const next=meals.map(m=>({...m}));let nextId=id;
  try{
   if(originalData!==JSON.stringify({cats,active,meals}))throw Error('The recipes changed while this review was open. Cancel and reopen the review.');
   for(const row of rows){
    const target=next.find(m=>String(m.id)===String(row.meal.id));
    if(row.area&&row.area.value!==instructionEditorText(row.meal.instructions))target.instructions=instructionBlocks(row.area.value);
    target.recipeImportReferences=row.references;
    let linked=[...(target.linkedMealIds||[])];
    for(const choice of row.checks){
     if(choice.cb.disabled)continue;
     let match=findRelatedImportedMeal(choice.ref,next,target);
     if(!choice.cb.checked){if(match)linked=linked.filter(id=>String(id)!==String(match.id));continue}
     if(!match){
      status.textContent='Importing '+(choice.ref.name||choice.ref.url)+'…';
      const lines=await importIngredientsFromWebsite(choice.ref.url,controller.signal,choice.ref.name),details=lines.recipeDetails;
      if(controller.signal.aborted||!overlay.isConnected)return;
      if(!details||(!details.ingredients?.length&&!details.instructions?.some(b=>b.type==='step'))||!(details.name||choice.ref.name))throw Error('This source did not provide a usable recipe. No changes were saved.');
      if(details.name&&choice.ref.name&&recipeReferenceTitle(details.name)!==recipeReferenceTitle(choice.ref.name))throw Error('The source returned a different recipe title. Import it separately for review. No changes were saved.');
      if(findRelatedImportedMeal({url:details.originalRecipeUrl},[target]))throw Error('The source points to the current recipe, so no self-link was added. No changes were saved.');
      // Check identifiers again against staged imports, so multiple parents reuse one recipe.
      match=findRelatedImportedMeal({name:details.name,url:choice.ref.url,sourceId:choice.ref.sourceId},next,target)||findRelatedImportedMeal({url:details.originalRecipeUrl},next,target);
      if(!match){match={...details,id:nextId++,cat:target.cat,name:details.name||choice.ref.name,url:choice.ref.url,importSourceId:choice.ref.sourceId||undefined,recipeSageId:recipeSageUuidPattern.test(choice.ref.sourceId)?choice.ref.sourceId:'',rotation:relatedRotation.checked,groceryDefaultAll:true,groceryStaplesOff:true,keepAsIdea:!relatedRotation.checked,labels:[],recipeImportPending:false};next.push(match)}
     }
     linked.push(match.id);
    }
    target.linkedMealIds=[...new Set(linked)].filter(id=>String(id)!==String(target.id));
    if(target.instructions!==row.meal.instructions&&Array.isArray(target.ingredientStepLinks))target.ingredientStepLinks=remapRecipeIngredientLinks(row.meal,target,target.ingredientStepLinks);
    assignSharedRecipeFields(target,sharedRecipeChanges(row.meal,target),next);
   }
   if(controller.signal.aborted||!overlay.isConnected)return;
   if(originalData!==JSON.stringify({cats,active,meals}))throw Error('The recipes changed while sources were loading. Cancel and reopen the review.');
   try{localStorage.setItem('mealRotationDataV1',JSON.stringify({cats,active,meals:next}))}catch(e){throw Error('Changes could not be saved. Your previous recipes are unchanged; free some browser storage and try again.')}
   snapshot();meals=next;id=nextId;close();reconcileAllCookingData();
   if(recipeViewer){recipeViewer.contentChanged=true;renderRecipeViewer()}else render();
  }catch(e){if(!controller.signal.aborted&&overlay.isConnected){status.textContent=e.message||'The recipe could not be imported. No changes were saved.';save.disabled=false}}
 };
 cancel.focus({preventScroll:true});
}

function cleanImportedRecipeNotes(value,source=''){
 const notes=recipeNotesText(value),legacy=recipeRepairLegacyNotes({notes,url:source},[]);if(legacy.notes===null)return {notes,related:[]};
 const marker=notes.search(/^(?:#{1,6}\s*)?(?:linked|related) recipes\s*:?\s*$/im);
 if(marker>=0&&/https:\/\/recipesage\.com\/app\/assets\/imgs\/logo_green_padded\.png/.test(notes.slice(marker))){const tail=cleanupRecipeInstructions(notes.slice(marker));return {notes:(notes.slice(0,marker)+instructionEditorText(tail.instructions)).trim(),related:tail.related}}
 return {notes:legacy.notes,related:[]};
}
function recipeInstructionAudit(meal){
 const blocks=importedInstructionBlocks(meal.instructions),steps=blocks.filter(block=>block.type==='step'&&block.text.trim());
 const suspicious=blocks.some(block=>String(block.text).split(/\r?\n/).some(line=>{const parsed=recipeRepairLegacyLine(line);return !!recipeRepairBoilerplate(parsed.text,parsed.links)||/^(?:linked|related) recipes\s*:?$/i.test(parsed.text)}));
 return {missing:recipeRepairEmpty(meal.instructions),headingOnly:!steps.length&&!recipeRepairEmpty(meal.instructions),suspicious};
}
function recipeUrlRepairPlan(items,library=meals,urlRepairs=new Map(),allowWeb=false){
 const plan=recipeRepairPlan(items,library,allowWeb);
 for(const row of plan.rows){
  const result=urlRepairs.get(String(row.meal.id)),audit=recipeInstructionAudit(row.meal);
  if(audit.headingOnly)row.uncertain.push('No cooking steps found, but saved headings/other text were preserved. Review in Edit meal.');
  if(audit.suspicious&&row.instructions===null&&!row.removedSaved.length)row.uncertain.push('Possible website text retained for manual review; safe removal could not be verified.');
  if(!result)continue;
  if(result.error){row.reason+=' Source retry: '+result.error+' Saved content preserved; manual correction is available in Edit meal.';continue}
  const empty=recipeRepairEmpty(row.cleanup.instructions??row.meal.instructions);
  if(!empty){row.reason+=' Existing instructions preserved; source instructions not substituted.';continue}
  if(row.meal.ingredientStepLinks!=null&&(!Array.isArray(row.meal.ingredientStepLinks)||row.meal.ingredientStepLinks.length)||Object.values(cookingSessions.occurrences).some(session=>session.context.mealId===String(row.meal.id)&&session.steps.length)){row.reason+=' Saved step associations/progress require manual review; source instructions not applied.';continue}
  if(!result.instructions?.some(block=>block.type==='step')){row.reason+=' Source provided no reliable instructions; saved content preserved.';continue}
  row.instructions=JSON.parse(JSON.stringify(result.instructions));row.kind=row.kind.includes('cleanup')?'restore+cleanup':'restore';row.reason='Preview missing instructions retrieved from the saved recipe URL.';row.method='Saved source: '+result.url+'; only instructions will change. Existing titles, ingredients, notes, links and cooking data are retained.';row.match=true;
 }
 plan.ready=plan.rows.filter(row=>row.instructions!==null||row.notes!==null);plan.restoring=plan.ready.filter(row=>row.kind.includes('restore')).length;plan.cleaning=plan.ready.filter(row=>row.kind.includes('cleanup')).length;plan.matched=plan.rows.filter(row=>row.match).length;plan.uncertain=plan.rows.filter(row=>row.uncertain.length||row.cleanup.reason).length;return plan;
}
// Serving size from a recipe's yield (v430): a bare number ('4', '4-6') or text about servings/people
// ('4 servings', 'Serves 4'). 'Makes 12 cookies' is not a serving count, so it is left empty.
function recipeImportServings(value){
 for(const item of Array.isArray(value)?value:[value]){
  if(typeof item==='number'&&Number.isFinite(item)){const n=Math.round(item);if(n>=1&&n<=999)return n;continue}
  if(typeof item!=='string')continue;const text=item.trim();
  const match=/^(\d{1,3})(?:\s*(?:-|–|to)\s*\d{1,3})?$/i.exec(text)||(/serv|people|person|portion/i.test(text)?/(\d{1,3})/.exec(text):null);
  if(match){const n=Number(match[1]);if(n>=1&&n<=999)return n}
 }
 return '';
}
/* v875 (her screenshot 2026-12-19 2:15 PM: notes read 'It&#039;s'): websites put HTML codes like &#039; and &amp; in their recipe data; turn them into the real characters */
function decodeImportedEntities(value){let out=String(value??'');for(let i=0;i<2&&/&(?:#\d{1,7}|#x[0-9a-f]{1,6}|[a-z][a-z0-9]{1,31});/i.test(out);i++){const t=document.createElement('textarea');t.innerHTML=out;if(t.value===out)break;out=t.value}return out}
function completeRecipeFields(r,source=''){const d=completeRecipeFieldsRaw(r,source);if(typeof d.name==='string')d.name=decodeImportedEntities(d.name);if(typeof d.notes==='string')d.notes=decodeImportedEntities(d.notes);if(Array.isArray(d.ingredients))d.ingredients=d.ingredients.map(x=>typeof x==='string'?decodeImportedEntities(x):x);if(Array.isArray(d.instructions))d.instructions=d.instructions.map(b=>b&&typeof b.text==='string'?{...b,text:decodeImportedEntities(b.text)}:b);return d}
function completeRecipeFieldsRaw(r,source=''){
 const props=Array.isArray(r.additionalProperty)?r.additionalProperty:[];
 const rawMarinate=r.marinateTime??r.marinatingTime??r.marinate_time??r.marinate??props.find(p=>/marinat/i.test(p.name||''))?.value??'';
 const marinate=typeof rawMarinate==='string'&&/[-–]/.test(rawMarinate)?rawMarinate:(recipeImportMinutes(rawMarinate)!==''?recipeImportMinutes(rawMarinate):String(rawMarinate||''));
 const original=r.originalRecipeUrl||r.sourceUrl||r.source_url||(typeof r.isBasedOn==='object'?r.isBasedOn?.url:r.isBasedOn)||(typeof r.url==='object'?r.url?.url:r.url)||source;
 let originalRecipeUrl='';try{if(original){const u=new URL(original,source||undefined);if(['http:','https:'].includes(u.protocol))originalRecipeUrl=u.href}}catch(e){}
 const cleanup=cleanupRecipeInstructions(recipeImportInstructionValue(r)),noteParts=cleanImportedRecipeNotes(r.recipeNotes??r.notes??r.note??r.description??'',typeof r.url==='string'?r.url:source||originalRecipeUrl);
 return {recipeImportReferences:mergeRecipeImportReferences(recipeImportLinkedReferences(r),cleanup.related,noteParts.related),name:normalizeRecipeText(r.name||r.title||''),ingredients:recipeImportIngredients(r).flatMap(value=>splitImportedIngredientLine(stripIngredientPriceNote(ingredientLine(value)))),instructions:cleanup.instructions.map(cleanInstructionBlock),notes:noteParts.notes,prep:recipeImportMinutes(r.prepTime??r.prep_time??r.activeTime??r.prep),cook:recipeImportMinutes(r.cookTime??r.cook_time??r.cook),total:recipeImportMinutes(r.totalTime??r.total_time??r.total),marinate,originalRecipeUrl,servings:recipeImportServings(r.recipeYield??r.yield??r.servings??r.serves)};
}
// Lines a reader service copies from ads, image placeholders and link-only widgets (v431).
function recipeTextJunkLine(line){
 const value=String(line||'').replace(/!\[[^\]]*\]\([^)]*\)/g,'').trim();
 if(!value)return String(line||'').trim()!=='';
 return /^\[[^\]]*\]\([^)]*\)$/.test(value)||/^(?:report ad|advertisement|sponsored(?: content)?|ad)$/i.test(value);
}
// v563: some recipe cards reach the reader as a checkbox list ('* ▢ 2 Tbsp butter') followed straight by a bullet list of
// steps, with no Ingredients/Instructions headings (e.g. Budget Bytes via r.jina.ai). Add the headings so the usual parser reads it.
function recipeReaderTidy(raw){
 const text=String(raw||'');if(!/[▢☐□]/.test(text)||/^\s*#{1,6}\s*\**\s*ingredients\b/im.test(text))return text;
 const lines=text.split(/\r?\n/),box=/^\s*[*\-+•]\s+[▢☐□]\s*/,bullet=/^\s*(?:[*\-+•]|\d+[.)])\s+\S/,first=lines.findIndex(l=>box.test(l));if(first<0)return text;
 let i=first,last=first;while(i<lines.length&&(box.test(lines[i])||!lines[i].trim()||!bullet.test(lines[i])&&lines[i].trim().length<40&&!/[.!?]$/.test(lines[i].trim())&&!/^#|^!?\[/.test(lines[i].trim()))){if(box.test(lines[i]))last=i;i++}
 let s=last+1;while(s<lines.length&&!lines[s].trim())s++;
 let e=-1;if(s<lines.length&&bullet.test(lines[s])&&!box.test(lines[s])){e=s;let k=s;while(k<lines.length&&(bullet.test(lines[k])||!lines[k].trim())){if(bullet.test(lines[k]))e=k;k++}}
 const out=lines.map(l=>box.test(l)?l.replace(/[▢☐□]\s*/,''):l);
 if(e>=0){out.splice(e+1,0,'','## Recipe end');out.splice(s,0,'## Instructions','')}
 out.splice(first,0,'## Ingredients','');return out.join('\n');
}
function recipeTextSections(text,loose=false){
 const lines=String(text||'').split(/\r?\n/);let mode='',modeLevel=0,section=null,notes=[];const instructionSections=[];
 for(const line of lines){const heading=line.trim().replace(/^#{1,6}\s*/, '').replace(/\*\*/g,'').replace(/:$/,''),level=(line.trim().match(/^(#{1,6})\s/)||[,''])[1].length;
  if(/^(?:instructions|directions|method|preparation|cooking instructions)$/i.test(heading)){mode='instructions';modeLevel=level||7;section=[];instructionSections.push(section);continue}
  if(/^(?:notes|recipe notes|tips)$/i.test(heading)){mode='notes';modeLevel=level||7;continue}
  if(/^(?:nutrition|nutrition facts|comments|reviews|equipment|ingredients)$/i.test(heading)){mode='';continue}
  // Any other Markdown heading at the same or a higher level starts a new part of the page (v431).
  if(!loose&&mode&&level&&level<=modeLevel){mode='';continue}
  if(/^\s*[-=]{3,}\s*$/.test(line)||recipeTextJunkLine(line))continue;
  if(mode==='instructions')section.push(line);else if(mode==='notes')notes.push(line);
 }
 // A page can have a short method in the article and the full one in the recipe card: keep the fuller one.
 const stepCount=part=>part.filter(line=>line.trim()&&!/^#{1,6}\s/.test(line.trim())).length;
 const instructions=loose?instructionSections.flat():instructionSections.reduce((best,part)=>stepCount(part)>stepCount(best)?part:best,[]);
 if(!instructions.length&&/URL Source:\s*https?:\/\/(?:android\.)?recipesage\.com\//i.test(String(text))&&/Markdown Content:/i.test(String(text))){
  const body=String(text).split(/Markdown Content:\s*\n/i).slice(1).join('\n').trim();
  const numbered=[...body.matchAll(/^\s*(?:\*\*(\d+)\*\*|(\d+)[.)])\s*(\S.*)$/gm)];
  const cooking=/\b(?:brown|add|cook|heat|preheat|mix|stir|pour|bake|remove|put|place|serve|simmer|roast|marinate|refrigerate|whisk|chop|bring|rest|drain)\b/i;
  if(numbered.length>=2&&Number(numbered[0][1]||numbered[0][2])===1&&numbered.every((match,index)=>Number(match[1]||match[2])===index+1)&&numbered.filter(match=>cooking.test(match[3])&&match[3].split(/\s+/).length>=6).length>=2&&/^\s*(?:\*\*1\*\*|1[.)])/.test(body))instructions.push(body);
 }
 const cleanup=cleanupRecipeInstructions(instructions.join('\n'));const name=(String(text).match(/^Title:\s*(.+)$/m)||[])[1]||'';
 const noteText=notes.join('\n').trim(),source=(String(text).match(/^URL Source:\s*(https?:\/\/\S+)/m)||[])[1]||'';
 const cleanedNotes=cleanImportedRecipeNotes(noteText,source);
 return {name,instructions:cleanup.instructions.map(cleanInstructionBlock),recipeImportReferences:mergeRecipeImportReferences(cleanup.related,cleanedNotes.related),notes:cleanedNotes.notes};
}
function extractCompleteRecipe(payload,source='',expectedName=''){
 const raw=String(payload||'').trim();let candidates=[];
 function collect(value,depth=0,resolve=recipeInstructionReferenceResolver(value)){
  if(!value||typeof value!=='object'||depth>16)return;if(Array.isArray(value)){value.forEach(item=>collect(item,depth+1,resolve));return}
  const type=String(value['@type']||'');
  if((/recipe/i.test(type)||((value.name||value.title)&&(value.recipeIngredient||value.ingredients||value.instructions||value.recipeInstructions||value.directions)))&&!/ItemList/i.test(type))candidates.push({...value,recipeInstructions:resolve(recipeImportInstructionValue(value))});
  for(const key of ['@graph','@included','recipes','recipe','data','items','mainEntity','mainEntityOfPage','itemListElement','item','result'])if(value[key]&&typeof value[key]==='object')collect(value[key],depth+1,resolve);
  for(const key of ['contents','content'])if(typeof value[key]==='string'&&value[key].trim()){const nested=extractCompleteRecipe(value[key],source,expectedName);if(nested)candidates.push({name:nested.name,recipeIngredient:nested.ingredients,recipeInstructions:nested.instructions,notes:nested.notes,prepTime:nested.prep,cookTime:nested.cook,totalTime:nested.total,marinate:nested.marinate,recipeYield:nested.servings,originalRecipeUrl:nested.originalRecipeUrl,recipeImportReferences:nested.recipeImportReferences})}
 }
 if(raw[0]==='{'||raw[0]==='['){try{collect(JSON.parse(raw))}catch(e){}}
 if(/<\w|<!doctype/i.test(raw)){
  const doc=new DOMParser().parseFromString(raw,'text/html');doc.querySelectorAll('script[type="application/ld+json"]').forEach(node=>{try{collect(JSON.parse(node.textContent))}catch(e){}});
  candidates=mergeRecipeCardInstructions(candidates,recipeCardRecords(doc));
 }
 const exact=candidates.filter(record=>expectedName&&recipeReferenceTitle(record.name||record.title)===recipeReferenceTitle(expectedName));
 const byUrl=candidates.filter(record=>[record.url,record['@id'],record.mainEntityOfPage?.['@id'],record.mainEntityOfPage,record.originalRecipeUrl].some(value=>typeof value==='string'&&recipeReferenceUrl(value)===recipeReferenceUrl(source)));
 const pool=byUrl.length?byUrl:exact.length?exact:candidates;
 const usable=pool.filter(record=>cleanupRecipeInstructions(recipeImportInstructionValue(record)).instructions.some(block=>block.type==='step'));
 const best=usable.length===1?usable[0]:pool[0];
 if(best){const fields=completeRecipeFields(best,source);if(!exact.length&&!byUrl.length&&usable.length>1){fields.instructions=[];fields.instructionWarning='Several recipes were found; instructions need manual review.'}if(fields.ingredients.length||fields.instructions.some(block=>block.type==='step'))return fields}
 const readerSource=(raw.match(/^URL Source:\s*(https?:\/\/\S+)/m)||[])[1];if(readerSource&&source&&recipeReferenceUrl(readerSource)!==recipeReferenceUrl(source))return null;
 let parts=recipeTextSections(raw),loose=false;const ingredients=extractRecipeIngredients(raw),hasSteps=p=>p.instructions.some(block=>block.type==='step');
 if(ingredients.loose)loose=true;
 // v432: if the strict reading finds no steps, try the pre-v431 looser reading and mark the result doubtful.
 if(!hasSteps(parts)){const fallback=recipeTextSections(raw,true);if(hasSteps(fallback)){parts=fallback;loose=true}}
 const withAmounts=ingredients.filter(x=>/^(?:[\d¼½¾⅓⅔⅛⅜⅝⅞]|(?:a|an|one|two|three|half)\s)/i.test(String(x).trim())).length;
 const doubtful=loose||!hasSteps(parts)||!ingredients.length||withAmounts*2<ingredients.length;
 // textOnly (v431): read from a plain-text version of the page; doubtful (v432) decides whether to warn.
 if(hasSteps(parts)||ingredients.length)return {...parts,name:parts.name||'',ingredients,...recipeTextTimes(raw),originalRecipeUrl:source,servings:recipeTextServings(raw),textOnly:!/<(?:!doctype|html|body)\b/i.test(raw.slice(0,20000)),doubtful};
 return null;
}
// 'Servings 8', 'Serves: 4', 'Yield: 6 servings' lines in a plain-text page (v431).
// O10 (v831): 'Prep: 10 minutes', 'Cook Time: 1 hr', 'Total: 45 min', 'Marinate: 2-4 hours' lines in pasted text.
function recipeTextTimes(text){
 const out={prep:'',cook:'',total:'',marinate:''};
 for(const raw of String(text||'').split(/\r?\n/).slice(0,6000)){
  const line=raw.replace(/\[([^\]]*)\]\([^)]*\)/g,'$1').replace(/[*_#]/g,'').replace(/^\s*(?:[-•]\s+)/,'').trim(),match=/^(prep(?:aration)?|cook(?:ing)?|total|marinat(?:e|ing|ion))(?:\s*time)?\s*:\s*(.{1,40})$/i.exec(line);
  if(!match)continue;const key=/^prep/i.test(match[1])?'prep':/^cook/i.test(match[1])?'cook':/^total/i.test(match[1])?'total':'marinate';
  if(out[key]!=='')continue;
  if(key==='marinate'){const t=match[2].trim();if(/^overnight$/i.test(t)||/[-–]/.test(t)||/\bto\b/i.test(t)){if(typeof parseMarinateInput==='function'&&parseMarinateInput(t)&&typeof parseMarinateInput(t)==='object')out.marinate=t;continue}}
  const minutes=typeof parseDurationInput==='function'?parseDurationInput(match[2].trim()):recipeImportMinutes(match[2]);
  if(Number.isFinite(minutes)&&minutes>0)out[key]=minutes;
 }
 if(out.total===''&&out.prep!==''&&out.cook!=='')out.total=out.prep+out.cook;
 return out;
}
function recipeTextServings(text){
 for(const raw of String(text||'').split(/\r?\n/).slice(0,6000)){
  const line=raw.replace(/\[([^\]]*)\]\([^)]*\)/g,'$1').replace(/[*_#]/g,'').trim(),match=/^(servings?|serves|yields?)\b\s*:?\s*(.{1,40})$/i.exec(line);
  if(!match)continue;const value=recipeImportServings(/^serv/i.test(match[1])?'servings '+match[2]:match[2]);if(value!=='')return value;
 }
 return '';
}
function fillMissingRecipeContent(target,details){
 if(!details)return false;let changed=false;
 const refs=mergeRecipeImportReferences(target.recipeImportReferences||[],details.recipeImportReferences||[]);if(refs.length&&JSON.stringify(refs)!==JSON.stringify(target.recipeImportReferences||[])){target.recipeImportReferences=refs;changed=true}
 if((!target.name||target.name==='Untitled meal')&&details.name){target.name=details.name;changed=true}
 const set=(key,value)=>{if(value!==''&&value!=null&&(!(key in target)||target[key]===''||target[key]==null)){target[key]=value;changed=true}};
 if(recipeRepairEmpty(target.instructions)&&(!target.ingredientStepLinks||Array.isArray(target.ingredientStepLinks)&&!target.ingredientStepLinks.length)&&!Object.values(cookingSessions.occurrences).some(session=>session.context.mealId===String(target.id)&&session.steps.length)&&details.instructions?.some(b=>b.type==='step')){target.instructions=JSON.parse(JSON.stringify(details.instructions));changed=true}
 if(!target.notes&&details.notes){target.notes=details.notes;changed=true}
 if((!Array.isArray(target.ingredients)||!target.ingredients.length)&&details.ingredients?.length){target.ingredients=[...details.ingredients];changed=true}
 for(const key of ['prep','cook','total','marinate','originalRecipeUrl','servings'])set(key,details[key]);return changed;
}
function recipeImportTargetSignature(meal){return JSON.stringify([String(meal.id),String(meal.importSourceId||''),String(meal.url||''),String(meal.ingredientImportUrl||''),String(meal.sourceUrl||'')])}
function saveEnrichedRecipe(mealId,details){
 const meal=meals.find(m=>String(m.id)===String(mealId));if(!meal||backupRestoreReloadPending||recipePageLeaving||(details?.importTargetSignature&&details.importTargetSignature!==recipeImportTargetSignature(meal)))return false;
 const affected=meals.filter(m=>m===meal||(meal.linkGroup&&m.linkGroup===meal.linkGroup));if(recipeBackgroundWritesBlocked())return false;
 const replacements=new Map();for(const m of affected){const copy={...m};if(fillMissingRecipeContent(copy,details))replacements.set(m,copy)}
 if(!replacements.size)return false;
 const next=meals.map(m=>replacements.get(m)||m);
 try{localStorage.setItem('mealRotationDataV1',JSON.stringify({cats,active,meals:next}))}catch(e){return false}
 for(const [m,copy] of replacements)Object.assign(m,copy);if(recipeViewer)recipeViewer.contentChanged=true;reconcileAllCookingData();return true;
}
/* v851 (her question 2026-12-18 11:30 PM: why so many imported recipes have ingredients but no steps): a Trello card or a search
   page never holds the steps, so such a link is not fetched in the background (it used to be retried every 5 minutes and held up the
   recipes whose website does have them). */
function recipeFetchableUrl(value){try{const u=new URL(String(value||''));if(!['http:','https:'].includes(u.protocol))return false;const host=u.hostname.replace(/^www\./,'');return !/(^|\.)trello\.com$/.test(host)&&!(/(^|\.)google\.[a-z.]+$/.test(host)&&/^\/(search|url)\b/.test(u.pathname))}catch(_){return false}}
const recipeImportFailures=new Map();
async function fetchInternalRecipe(meal,signal){
 const url=String(recipeOriginalUrl(meal)||meal.url||'');if(!url)throw Error('No recipe URL is saved.');
 if(Date.now()-(recipeImportFailures.get(url)||0)<30000)throw Error('The source could not be read recently. Try again later.');
 const targetSignature=recipeImportTargetSignature(meal);
 try{const lines=await importIngredientsFromWebsite(url,signal,meal.name);const details=lines.recipeDetails||{ingredients:lines,instructions:[],notes:'',originalRecipeUrl:recipeOriginalUrl(meal)};details.importTargetSignature=targetSignature;return details}
 catch(e){if(!signal?.aborted)recipeImportFailures.set(url,Date.now());throw e}
}
async function enrichViewedRecipe(meal){
 if(tourStaging)return;/* O36 */
 if(instructionBlocks(meal.instructions).some(x=>x.type==='step')||!recipeOriginalUrl(meal))return;
 const view=recipeViewer;if(!meal.recipeImportPending||!recipeFetchableUrl(recipeOriginalUrl(meal))){view.importMessage='Instructions are missing. Add them in Edit recipe, or import a complete recipe file from Settings → Recipes.';renderRecipeViewer();return}const tab=view.activeTab,controller=new AbortController();view.importController=controller;view.importMessage='Importing recipe details…';renderRecipeViewer();
 try{const details=await fetchInternalRecipe(meal,controller.signal);if(recipeViewer!==view||view.activeTab!==tab||controller.signal.aborted)return;
  const changed=saveEnrichedRecipe(meal.id,details);view.importMessage=instructionBlocks(meal.instructions).some(x=>x.type==='step')?'':(changed?'Available recipe details were imported, but this source did not provide instructions. Add instructions in Edit meal or view the original recipe.':'Instructions could not be saved or were unavailable. Existing recipe content has been kept.');renderRecipeViewer();
 }catch(e){if(recipeViewer!==view||view.activeTab!==tab||controller.signal.aborted)return;const why=(String(e?.message||'').match(/\(Website:[^)]*\)/)||[])[0]||(/recently/.test(String(e?.message||''))?'(Tried a moment ago; try again in a minute.)':'');view.importMessage='Instructions could not be imported from this source. Your saved ingredients and details are still available; add instructions in Edit meal or view the original recipe.'+(why?' '+why:'');renderRecipeViewer()}/* v562: the reason is shown so a failing source can be diagnosed */
}
// v563: menus that live inside the open recipe (e.g. the hidden scaling menu) never block saving fetched steps.
function recipeBackgroundWritesBlocked(){return editId!==null||!!document.querySelector('[data-recipe-edit-draft]')||[...document.querySelectorAll('[role="dialog"]:not(#recipeViewer)')].some(el=>!el.closest('#recipeViewer'))}
const recipeImportJobs=new Set(),recipeImportInFlight=new Set();let recipeImportWorkersActive=false,recipeImportResumeTimer=null,recipePageLeaving=false;
function recordRecipeImportAttempt(id,pending,retryAt=0,signature=null){
 const meal=meals.find(m=>m.id===id);if(!meal||backupRestoreReloadPending||recipePageLeaving||recipeBackgroundWritesBlocked()||(signature&&recipeImportTargetSignature(meal)!==signature))return;
 const replacement={...meal,recipeImportPending:pending,recipeImportRetryAt:retryAt};
 try{localStorage.setItem('mealRotationDataV1',JSON.stringify({cats,active,meals:meals.map(m=>m===meal?replacement:m)}));Object.assign(meal,replacement)}catch(e){/* Keep the previously saved record and pending job. */}
}
async function enrichImportedRecipes(ids){
 for(const id of ids)if(!recipeImportInFlight.has(id))recipeImportJobs.add(id);if(recipeImportWorkersActive||recipePageLeaving||recipeBackgroundWritesBlocked())return;recipeImportWorkersActive=true;
 async function worker(){while(recipeImportJobs.size){if(recipePageLeaving||recipeBackgroundWritesBlocked())break;const id=recipeImportJobs.values().next().value;recipeImportJobs.delete(id);const meal=meals.find(m=>m.id===id);
  if(!meal||instructionBlocks(meal.instructions).some(b=>b.type==='step')||!recipeOriginalUrl(meal))continue;if(!recipeFetchableUrl(recipeOriginalUrl(meal))){recordRecipeImportAttempt(id,false,0);continue}const signature=recipeImportTargetSignature(meal);recipeImportInFlight.add(id);
  try{const details=await fetchInternalRecipe(meal);saveEnrichedRecipe(id,details);const needsSave=details.instructions?.some(b=>b.type==='step')&&!instructionBlocks(meals.find(m=>m.id===id)?.instructions).some(b=>b.type==='step');recordRecipeImportAttempt(id,!!needsSave,needsSave?(editId!==null?0:Date.now()+300000):0,signature)}
  catch(e){recordRecipeImportAttempt(id,true,Date.now()+300000,signature)}finally{recipeImportInFlight.delete(id)}
 }}
 try{await Promise.all([worker(),worker()])}finally{recipeImportWorkersActive=false;if(recipeImportJobs.size&&!recipePageLeaving&&!recipeBackgroundWritesBlocked())enrichImportedRecipes([])}
}
function requestRecipeImportResume(){if(recipeImportResumeTimer!==null)return;recipeImportResumeTimer=setTimeout(()=>{recipeImportResumeTimer=null;resumeRecipeImports()},0)}
function resumeRecipeImports(){
 if(document.readyState==='loading'||mealPersistence.paused||recipePageLeaving||navigator.onLine===false||recipeBackgroundWritesBlocked())return;
 enrichImportedRecipes(meals.filter(m=>m.recipeImportPending&&(!m.recipeImportRetryAt||m.recipeImportRetryAt<=Date.now())).map(m=>m.id));
}
window.addEventListener('online',resumeRecipeImports);
window.addEventListener('DOMContentLoaded',resumeRecipeImports,{once:true});
new MutationObserver(requestRecipeImportResume).observe(document.body,{childList:true});

function restoreState(state){if(Object.hasOwn(state,'ingredientMasterUndo')){/* v668 */if(state.ingredientMasterUndo===null)localStorage.removeItem('mealRotationIngredientMasterV1');else localStorage.setItem('mealRotationIngredientMasterV1',state.ingredientMasterUndo)}if(Object.hasOwn(state,'autoMoveUndo')&&typeof restoreAutoMoveState==='function')restoreAutoMoveState(state.autoMoveUndo);if(state.scaleUndo)writeOccurrenceScales(JSON.parse(JSON.stringify(state.scaleUndo)));if(Object.hasOwn(state,'groceryTextUndo')){if(state.groceryTextUndo===null)localStorage.removeItem('mealRotationGroceryTextOverridesV1');else localStorage.setItem('mealRotationGroceryTextOverridesV1',state.groceryTextUndo)}if(Object.hasOwn(state,'groceryRemovedUndo')){/* S307 */if(state.groceryRemovedUndo===null)localStorage.removeItem('mealRotationGroceryRemovedV1');else localStorage.setItem('mealRotationGroceryRemovedV1',state.groceryRemovedUndo)}if(Object.hasOwn(state,'sideGroups')){if(state.sideGroups===null)localStorage.removeItem(SIDE_GROUPS_KEY);else localStorage.setItem(SIDE_GROUPS_KEY,state.sideGroups)}if(Object.hasOwn(state,'groupGroceryExtras')){/* O25 */if(state.groupGroceryExtras===null)localStorage.removeItem('mealRotationGroupGroceryExtrasV1');else localStorage.setItem('mealRotationGroupGroceryExtrasV1',state.groupGroceryExtras)}if(Object.hasOwn(state,'groupRotation')){if(state.groupRotation===null)localStorage.removeItem(GROUP_ROTATION_KEY);else localStorage.setItem(GROUP_ROTATION_KEY,state.groupRotation)}for(const [field,key]of [['deletedRecipes','mealRotationDeletedRecipesV1'],['recipeDislikes','mealRotationRecipeDislikesV1'],['kitchenNotes','mealRotationKitchenNotesV1']/* O48 */])if(Object.hasOwn(state,field)){if(state[field]===null)localStorage.removeItem(key);else localStorage.setItem(key,state[field])}if(Array.isArray(state.upNextOrder))localStorage.setItem(UP_NEXT_ORDER_KEY,JSON.stringify(state.upNextOrder));if(state.manualGroceriesUndo)saveManualGroceryItems(state.manualGroceriesUndo);if(state.restockTicksUndo)saveRestockTicks(state.restockTicksUndo);/* S254 */if(state.tripFoodAddsUndo)saveTripFoodAdds(state.tripFoodAddsUndo);/* S244 */if(state.eventNoticesUndo)saveEventNoticeAnswers(state.eventNoticesUndo);if(state.cookShopUndo)saveCookTasks({...cookTasks(),shop:state.cookShopUndo});/* O62 */if(Object.hasOwn(state,'plannedMealsUndo')){const sharedWas=readPlannedMeals().shared;/* S466 */if(state.plannedMealsUndo===null)localStorage.removeItem('mealRotationPlannedMealsV1');else localStorage.setItem('mealRotationPlannedMealsV1',state.plannedMealsUndo);if(sharedWas?.length)trackSharedUndo(sharedWas)}if(Object.hasOwn(state,'regularGroceriesUndo')){if(state.regularGroceriesUndo===null)localStorage.removeItem('mealRotationRegularGroceriesV1');else localStorage.setItem('mealRotationRegularGroceriesV1',state.regularGroceriesUndo)}if(state.recipePhotoUndo){try{restoreRecipePhotoReferences(state.recipePhotoUndo.refs)}catch(e){}return}if(state.scheduleChangeUndo)state=restoreScheduleUndoState(state);if(state.groupUndoGrocery)state=restoreGroupGroceryUndo(state);const wasRestoring=restoringRotationCalendars;restoringRotationCalendars=true;try{if(Object.hasOwn(state,'groupIdentities')){if(state.groupIdentities===null)localStorage.removeItem(GROUP_IDENTITIES_KEY);else localStorage.setItem(GROUP_IDENTITIES_KEY,state.groupIdentities)}if(Object.prototype.hasOwnProperty.call(state,'lastRotationBefore')){try{if(state.lastRotationBefore===null)localStorage.removeItem('mealRotationLastRotationBeforeV1');else if(typeof state.lastRotationBefore==='string')localStorage.setItem('mealRotationLastRotationBeforeV1',state.lastRotationBefore)}catch(e){}}if(!restoreMasterGroupOrder(state.masterGroupOrder))return;cats=state.cats;active=state.active;meals=state.meals;if(Array.isArray(state.mealPlans)&&state.mealPlans.length){mealPlans=JSON.parse(JSON.stringify(state.mealPlans));activePlanId=state.activePlanId||mealPlans[0].id;showMealPlanTabs=!!state.showMealPlanTabs;autoPinTopCategories=true;}else saveActiveMealPlan();checkedIngredients=new Set(state.checkedIngredients||[]);groceryOccurrenceChecks=state.groceryOccurrenceChecks?JSON.parse(JSON.stringify(state.groceryOccurrenceChecks)):{version:1,checks:{}};groceryCheckStorageInvalid=false;saveGroceryOccurrenceChecks();if(state.weekdayCategories)weekdayCategories=state.weekdayCategories;if(state.weekdayMealOverrides)weekdayMealOverrides=state.weekdayMealOverrides;if(state.weekdayRecipeFilters){weekdayRecipeFilters=state.weekdayRecipeFilters;saveWeekdayRecipeFilters();}if(state.pinnedCats)pinnedCats=state.pinnedCats;if(state.expandedCats)expandedCats=state.expandedCats;if(typeof state.autoPinTopCategories==='boolean')autoPinTopCategories=true;if(typeof state.applyPinsToAllTabs==='boolean'){applyPinsToAllTabs=state.applyPinsToAllTabs;localStorage.setItem('mealRotationApplyPinsAllTabsV1',String(applyPinsToAllTabs))}if(['all','current','across','none'].includes(state.masterOpenMode))masterOpenMode=state.masterOpenMode;if(typeof state.masterPinsOverride==='boolean')masterPinsOverride=state.masterPinsOverride;saveMasterOpeningPrefs();if(state.startWeekday)startWeekday=state.startWeekday;if(state.topCounts)topCounts=state.topCounts;categoryColors=state.categoryColors&&typeof state.categoryColors==='object'?{...state.categoryColors}:{};saveCategoryColors();weekdayColors=state.weekdayColors&&typeof state.weekdayColors==='object'?{...state.weekdayColors}:deriveWeekdayColors(categoryColors);saveWeekdayColors();id=Math.max(0,...meals.map(m=>Number(m.id)||0))+1;editId=null;newRecipeDraftId=null;editorCategoryBaseline=null;editorDraftCategories=null;stopMealEditorPositioning();menuCat=null;if(state.skippedCookingState)restoreSkippedCookingState(state.skippedCookingState);if(state.bulkRecipeUndoLabels){recipeLabelCatalog=[...state.bulkRecipeUndoLabels];saveRecipeLabelCatalog()}if(state.bulkRecipeUndoSelections)restoreBulkRecipeSelections(state.bulkRecipeUndoSelections);if(state.groupUndoIngredientSelections){const selected=JSON.parse(localStorage.getItem('mealRotationSelectedIngredientsV1')||'{}');for(const [key,value]of Object.entries(state.groupUndoIngredientSelections)){if(value===null)delete selected[key];else selected[key]=value}localStorage.setItem('mealRotationSelectedIngredientsV1',JSON.stringify(selected))}if(state.bulkRecipeUndoNewSelections?.length){const values=JSON.parse(localStorage.getItem('mealRotationSelectedIngredientsV1')||'{}');for(const key of state.bulkRecipeUndoNewSelections)if(!meals.some(m=>String(m.id)===key))delete values[key];localStorage.setItem('mealRotationSelectedIngredientsV1',JSON.stringify(values))}if(state.bulkRecipeUndoExclusions){for(const key of state.bulkRecipeUndoExclusions)masterGroceryExcludedMealKeys.add(key);saveMasterGroceryMealExclusions()}persist();try{localStorage.setItem('mealRotationCheckedIngredientsV1',JSON.stringify([...checkedIngredients]));saveWeekdayCategories();saveWeekdayMealOverrides();saveTopCounts();localStorage.setItem('mealRotationPinnedCategoriesV1',JSON.stringify(pinnedCats));localStorage.setItem('mealRotationApplyPinsAllTabsV1',String(applyPinsToAllTabs));localStorage.setItem('mealRotationExpandedCategoriesV1',JSON.stringify(expandedCats));localStorage.setItem('mealRotationStartWeekdayV1',startWeekday);localStorage.setItem('mealRotationAutoPinTopCategoriesV1',String(autoPinTopCategories))}catch(e){}resetGroceriesForNewTopMeals(new Set(getDisplayedWeekdayMeals().map(({meal})=>String(meal.id))));render()}finally{restoringRotationCalendars=wasRestoring}}
// Photos are optional presentation data; recipe and scheduling saves never await reads.
function recipePhotoReferences(ids){return Object.fromEntries(meals.filter(m=>ids.includes(String(m.id))).map(m=>[String(m.id),Object.hasOwn(m,'recipePhotoId')?{present:true,value:m.recipePhotoId}:{present:false}]))}
function restoreRecipePhotoReferences(refs,recordUndo=false,expected=null){
 const ids=Object.keys(refs),prior=recipePhotoReferences(ids);if(expected&&JSON.stringify(prior)!==JSON.stringify(expected))throw Error('The recipe photo changed. Repeat this action with the current recipe.');
 const next=JSON.parse(JSON.stringify(meals));for(const meal of next)if(Object.hasOwn(refs,String(meal.id))){const ref=refs[String(meal.id)];if(ref.present)meal.recipePhotoId=ref.value;else delete meal.recipePhotoId}
 if(JSON.stringify(next)===JSON.stringify(meals))return true;
 const before=JSON.parse(captureState()),storage=recipeBulkBackupAPI.capture();recipeBulkBackupAPI.validate(storage);const core=JSON.parse(storage.mealRotationDataV1);const proposed={...storage,mealRotationDataV1:JSON.stringify({...core,cats,active,meals:next})};recipeBulkBackupAPI.validate(proposed);
 recipeBulkBackupAPI.restore(proposed,{id:'recipe-photo:'+JSON.stringify(ids.sort()),kind:'recipe-photo',ownerId:null,retry:()=>restoreRecipePhotoReferences(refs,recordUndo,expected)});meals=next;
 if(recordUndo){before.recipePhotoUndo={refs:prior};snapshot(JSON.stringify(before))}return true;
}
async function prepareOptionalBackupPhotos(data){let dialog=null;if(data.photos||recipePhotoStorage.refs(data).size){dialog=recipeBulkDialog('Restoring backup');const text=document.createElement('p'),cancel=document.createElement('button');text.textContent='Preparing your backup. Canceling keeps your current recipes.';cancel.type='button';cancel.className='smallbtn';cancel.style.minHeight='44px';cancel.textContent='Cancel backup restore';cancel.onclick=dialog.close;dialog.panel.append(text,cancel);cancel.focus({preventScroll:true})}try{const warnings=await recipePhotoStorage.restore(data);return {warnings,cancelled:!!dialog&&!dialog.overlay.isConnected}}finally{dialog?.close()}}
async function exportRecipeBackup(data,filename='meal-rotation-backup.json'){/* v672: dated names, newest easy to find, no '(12)' */if(/^meal-rotation-(?:backup|recipes)\.json$/.test(filename)){const d=new Date(),h=d.getHours(),pad=v=>String(v).padStart(2,'0');filename=filename.replace(/\.json$/,' '+d.getFullYear()+'-'+pad(d.getMonth()+1)+'-'+pad(d.getDate())+' '+((h%12)||12)+'-'+pad(d.getMinutes())+(h<12?'am':'pm')+'.json')}data=JSON.parse(JSON.stringify(data));let result=data;try{result=await recipePhotoStorage.appendBackup(data)}catch(e){result={...data,photos:{version:1,items:[],missing:[...recipePhotoStorage.refs(data)],warnings:['Photo export failed. Recipes are still backed up.']}}}let blob;try{blob=new Blob([JSON.stringify(result,null,2)],{type:'application/json'})}catch(e){result={...data,photos:{version:1,items:[],missing:[...recipePhotoStorage.refs(data)],warnings:['Photo encoding failed; recipe data is still backed up.']}};blob=new Blob([JSON.stringify(result,null,2)],{type:'application/json'})}const url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download=filename;a.hidden=true;document.body.append(a);a.click();/* v672: a large backup on a phone can still be saving after 1s; revoking then left it as a hidden .pending file */setTimeout(()=>{URL.revokeObjectURL(url);a.remove()},120000);if(result.photos?.warnings?.length)showAppMessage('Recipe backup downloaded. Some optional photos were unavailable: '+result.photos.warnings.join(' '))}


function recipeImportNotice(message,reviewMeals=[]){
 if(mealPersistence.unsaved)message='Your latest changes aren’t saved yet. Tap Try again at the top before closing the app. '+message;
 const overlay=document.createElement('div');overlay.style.cssText='position:fixed;inset:0;background:#0008;z-index:16500;display:flex;align-items:center;justify-content:center;padding:18px';
 const panel=document.createElement('div');panel.setAttribute('role','alertdialog');panel.setAttribute('aria-modal','true');panel.style.cssText='width:100%;max-width:450px;padding:22px;background:white;color:#242424;border-radius:14px;box-shadow:0 12px 35px #0003';
 const msg=document.createElement('p');msg.textContent=message;msg.style.cssText='font-size:17px;margin:0 0 22px';
 const ok=document.createElement('button');ok.type='button';ok.className='smallbtn';ok.textContent='OK';ok.style.cssText='display:block;margin-left:auto;min-width:90px;padding:10px 18px';ok.onclick=()=>overlay.remove();
 panel.append(msg);if(reviewMeals.length){const review=document.createElement('button');review.type='button';review.className='smallbtn';review.textContent='Review related recipes';review.onclick=()=>{overlay.remove();openRecipeImportReview(reviewMeals,false)};panel.append(review)}panel.append(ok);overlay.append(panel);if(recipeViewer)overlay.style.zIndex='31001';document.body.append(overlay);
}
/* Multi-source recipe importer. All files are parsed locally; imports require review. */
function recipeImportCsvRows(text){
 const rows=[];let row=[],cell='',quoted=false;
 text=String(text||'').replace(/^\ufeff/,'');
 for(let i=0;i<text.length;i++){const ch=text[i];if(quoted){if(ch==='"'&&text[i+1]==='"'){cell+='"';i++}else if(ch==='"')quoted=false;else cell+=ch}
 else if(ch==='"')quoted=true;else if(ch===','){row.push(cell);cell=''}else if(ch==='\n'||ch==='\r'){if(ch==='\r'&&text[i+1]==='\n')i++;row.push(cell);if(row.some(x=>x.trim()))rows.push(row);row=[];cell=''}else cell+=ch}
 row.push(cell);if(row.some(x=>x.trim()))rows.push(row);return rows;
}
function recipeImportCsv(text){
 const rows=recipeImportCsvRows(text);if(rows.length<2)return [];
 const headers=rows.shift().map(x=>x.toLowerCase().replace(/[^a-z0-9]/g,''));
 const get=(cells,...keys)=>{for(const k of keys){const i=headers.indexOf(k);if(i>=0&&String(cells[i]??'').trim())return String(cells[i]).trim()}return ''};
 if(!headers.some(x=>['name','title','recipename','recipe'].includes(x)))return [];
 return rows.map(cells=>({name:get(cells,'name','title','recipename','recipe'),recipeCategory:get(cells,'groups','category','tags','labels','recipecategory'),recipeIngredient:get(cells,'ingredients','recipeingredient','ingredientlist','ingredient'),prepTime:get(cells,'preptime','preparationtime','prepminutes'),cookTime:get(cells,'cooktime','cookingtime','cookminutes'),totalTime:get(cells,'totaltime','duration','totalminutes'),url:get(cells,'url','recipeurl','link','sourceurl','source','website'),identifier:get(cells,'id','recipeid','uuid'),linkedRecipes:get(cells,'linkedrecipes','linkedmeals','relatedrecipes','relatedmeals'),recipeInstructions:get(cells,'instructions','directions','method','steps','recipeinstructions'),notes:get(cells,'notes','recipenotes'),marinateTime:get(cells,'marinatetime','marinatingtime','marinate')})).filter(x=>x.name);
}
function recipeImportHtml(text){
 const doc=new DOMParser().parseFromString(text,'text/html'),found=[];
 doc.querySelectorAll('script[type="application/ld+json"]').forEach(script=>{try{found.push(...recipeImportItems(JSON.parse(script.textContent)))}catch(e){}});
 return mergeRecipeCardInstructions(found,recipeCardRecords(doc));
}
function recipeImportTrelloBoard(board){
 const lists=new Map((board.lists||[]).map(x=>[x.id,x.name]));
 const labels=new Map((board.labels||[]).map(x=>[x.id,x.name]));
 // v560: a checklist named Instructions/Directions/Steps/Method holds the steps (it used to be added to the ingredients). Checklists and items keep their board order.
 const checks=new Map(),stepChecks=new Map(),stepList=/^\s*(?:instructions?|directions?|steps?|method|preparation|how to make it)\s*:?\s*$/i,byPos=(a,b)=>(Number(a.pos)||0)-(Number(b.pos)||0);
 for(const cl of [...(board.checklists||[])].sort(byPos)){const into=stepList.test(String(cl.name||''))?stepChecks:checks;if(!into.has(cl.idCard))into.set(cl.idCard,[]);into.get(cl.idCard).push(...[...(cl.checkItems||[])].sort(byPos).map(x=>x.name).filter(Boolean))}
 return (board.cards||[]).filter(c=>!c.closed&&c.name&&c.name.trim()).map(c=>{
  const tags=[...(c.labels||[]).map(x=>typeof x==='string'?labels.get(x):x.name).filter(Boolean),...(c.idLabels||[]).map(x=>labels.get(x)).filter(Boolean)];
  const list=lists.get(c.idList);if(list&&!tags.some(t=>t.toLowerCase()===String(list).trim().toLowerCase()))tags.push(String(list).trim());/* v555: the list name is the group name as-is (no 'Trello list:' prefix) */
  const desc=String(c.desc||'');
  const descItems=[];let reading=false;
  for(const line of desc.split(/\r?\n/)){const t=line.trim();if(/^#{0,3}\s*(?:ingredients|ingredient list)\s*:?\s*$/i.test(t)){reading=true;continue}if(reading&&/^(?:#{1,3}\s*)?(?:instructions|directions|steps|method)\s*:?\s*$/i.test(t))break;
   if(reading&&/^[-*•]\s+(?:\[[ xX]\]\s*)?\S/.test(t))descItems.push(t.replace(/^[-*•]\s+(?:\[[ xX]\]\s*)?/,''));}
  const allIngredients=checks.get(c.id)||descItems;
  // v560: a recipe link attached to the card (not an image, not Trello itself) is the original recipe, so its steps can be fetched.
  const attached=(c.attachments||[]).filter(a=>!/^image\//i.test(String(a?.mimeType||''))).map(a=>String(a?.url||'')).find(u=>/^https?:\/\//i.test(u)&&!/^https?:\/\/([^/]*\.)?trello\.com\//i.test(u))||'';
  const website=(desc.match(/https?:\/\/[^\s)\]>]+/i)||[])[0]||attached;
  const url=(c.shortUrl||c.url||website||'');
  const recipeSections=recipeTextSections(desc);
  return {recipeImportReferences:recipeSections.recipeImportReferences,recipeInstructions:recipeSections.instructions.some(l=>String(l).trim())?recipeSections.instructions:(stepChecks.get(c.id)||[]),notes:recipeSections.notes,name:c.name,recipeCategory:[...new Set(tags)],recipeIngredient:allIngredients,identifier:'trello:'+String(c.id),url,sourceUrl:website,importSourceId:'trello:'+String(c.id)};
 });
}
function recipeImportItems(json){
 if(!json||typeof json!=='object')return [];
 if(!json.name&&!json.title){if(json.recipe&&typeof json.recipe==='object')return recipeImportItems(json.recipe);if(json.data&&typeof json.data==='object')return recipeImportItems(json.data);if(json.recipes&&!Array.isArray(json.recipes)&&typeof json.recipes==='object')return recipeImportItems(Object.values(json.recipes));}
 if(Array.isArray(json.cards)&&Array.isArray(json.lists))return recipeImportTrelloBoard(json);
 const resolveInstructions=recipeInstructionReferenceResolver(json);
 const raw=Array.isArray(json)?json:json.version===2&&Array.isArray(json.meals)?json.meals:Array.isArray(json.recipes)?json.recipes:json.recipes===undefined&&Array.isArray(json.meals)?json.meals:Array.isArray(json['@graph'])?json['@graph']:Array.isArray(json.items)?json.items:[json];
 return raw.filter(x=>x&&typeof x==='object'&&!Array.isArray(x)).flatMap(r=>{
  if(r['@graph'])return recipeImportItems(r);
  const name=String(r.name||r.title||r.recipeName||'').trim();if(!name)return [];
  if(r['@type']&&!String(Array.isArray(r['@type'])?r['@type'].join(' '):r['@type']).toLowerCase().includes('recipe'))return [];
  return [{...r,name,recipeInstructions:resolveInstructions(recipeImportInstructionValue(r)),recipeCategory:recipeImportTags(r),recipeIngredient:r.recipeIngredient??r.ingredients??[],prepTime:r.prepTime??r.prep_time??r.preparationTime??'',cookTime:r.cookTime??r.cook_time??'',totalTime:r.totalTime??r.total_time??'',url:r.url||r.recipeUrl||r.link||r.source_url||r.sourceUrl||'',identifier:r.identifier||r.id||r.uid||r.uuid||'',linkedRecipes:r.linkedRecipes??r.linkedMeals??r.linkedRecipeIds??r.linkedMealIds??r.relatedRecipes??r.relatedMeals??[],importSourceId:r.importSourceId||(r.uid?'paprika:'+r.uid:r.title&&r.id?'mela:'+r.id:'')}];
 });
}
function recipeImportTags(r){
 return [...new Set([r.recipeCategory,r.categories,r.cat,r.tags,r.labels,r.keywords].flatMap(values=>Array.isArray(values)?values:typeof values==='string'?values.split(/[,;|]/):[])
  .map(x=>typeof x==='string'?x.trim():x&&typeof x==='object'?String(x.name||x.label||'').trim():'').filter(Boolean))];
}
function recipeImportMinutes(value){
 if(value===undefined||value===null||value==='')return '';
 if(typeof value==='number')return Number.isFinite(value)&&value>=0?Math.round(value):'';
 const s=String(value).trim().toUpperCase();
 const iso=s.match(/^P(?:(\d+(?:\.\d+)?)D)?(?:T(?:(\d+(?:\.\d+)?)H)?(?:(\d+(?:\.\d+)?)M)?(?:(\d+(?:\.\d+)?)S)?)?$/);
 if(iso){const minutes=(Number(iso[1]||0)*1440)+(Number(iso[2]||0)*60)+Number(iso[3]||0)+Number(iso[4]||0)/60;return minutes>0?Math.round(minutes):'';}
 const hrs=s.match(/(\d+(?:\.\d+)?)\s*(?:HOURS?|HRS?|HR|H)\b/),mins=s.match(/(\d+(?:\.\d+)?)\s*(?:MINUTES?|MINS?|MIN|M)\b/);
 if(hrs||mins)return Math.round(Number(hrs?.[1]||0)*60+Number(mins?.[1]||0));
 return /^\d+$/.test(s)?Number(s):'';
}
// Use the RecipeSage share URL format, including for previously imported legacy links.
const recipeSageUuidPattern=/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
function recipeSageShareUrl(recipeId){return 'https://android.recipesage.com/api/share/recipe/'+encodeURIComponent(recipeId)}
function correctedRecipeSageUrl(meal){
 const old=String(meal.url||'').trim();
 const legacy=old.match(/^https?:\/\/(?:www\.)?recipesage\.com\/app\/recipes\/([0-9a-f-]{36})(?:[/?#].*)?$/i);
 if(legacy&&recipeSageUuidPattern.test(legacy[1]))return recipeSageShareUrl(legacy[1]);
 // An existing, unrelated recipe URL should not be replaced.
 if(old)return old;
 const recipeId=String(meal.recipeSageId||meal.importSourceId||'').trim();
 return recipeSageUuidPattern.test(recipeId)?recipeSageShareUrl(recipeId):old;
}
function repairImportedRecipeSageLinks(){
 for(const meal of meals){const corrected=correctedRecipeSageUrl(meal);if(corrected!==meal.url)meal.url=corrected;}
}
function recipeImportUrl(r){
 const safe=v=>typeof v==='string'&&/^https?:\/\//i.test(v.trim())?v.trim():'';
 const direct=safe(r.url)||safe(r.mainEntityOfPage)||safe(r.recipeUrl);
 if(direct)return correctedRecipeSageUrl({url:direct});
 const sourceId=String(r.identifier||'').trim();
 if(recipeSageUuidPattern.test(sourceId))return recipeSageShareUrl(sourceId);
 return safe(r.isBasedOn)||safe(r.sourceUrl)||'';
}
function recipeImportSourceUrl(r){const u=r.isBasedOn||r.sourceUrl||'';return typeof u==='string'&&/^https?:\/\//i.test(u.trim())?u.trim():''}
function recipeImportIngredients(r){
 const raw=r.recipeIngredient??r.ingredients??[];
 return (Array.isArray(raw)?raw:typeof raw==='string'?raw.split(/\r?\n/):[])
  .map(x=>typeof x==='string'?x:typeof x==='object'&&x?String(x.text||[x.quantity??x.amount??x.value,x.unit||x.unitText||x.unitCode,x.name||x.ingredient].filter(v=>v!==undefined&&v!==null&&String(v).trim()).join(' ')||''):'')
  .map(x=>x.replace(/^\s*[-*•]\s*(?:\[[ xX]\]\s*)?/,'').replace(/\s+/g,' ').trim()).filter(Boolean);
}
function recipeImportIdentity(r){
 const original=String(r.importSourceId||r.identifier||r['@id']||'').trim();if(original)return original;
 const stable=(r.name||'').trim().toLowerCase()+'|'+recipeImportUrl(r).toLowerCase()+'|'+recipeImportIngredients(r).join(';').toLowerCase();
 let h=2166136261;for(let i=0;i<stable.length;i++)h=Math.imul(h^stable.charCodeAt(i),16777619);return 'recipe-file:'+String(h>>>0);
}
async function recipeImportZip(file){
 const bytes=new Uint8Array(await file.arrayBuffer());const view=new DataView(bytes.buffer);
 const u16=i=>view.getUint16(i,true),u32=i=>view.getUint32(i,true);
 let eocd=-1;for(let i=bytes.length-22;i>=Math.max(0,bytes.length-65557);i--){if(u32(i)===0x06054b50){eocd=i;break}}
 if(eocd<0)throw new Error('Invalid ZIP export.');
 const count=u16(eocd+10),directory=u32(eocd+16);
 if(count>2500)throw new Error('Archive has too many files. Split it into smaller exports.');
 let cursor=directory,recipes=[],processed=0,totalSize=0;
 async function decompress(data,format){
  if(typeof DecompressionStream!=='function')throw new Error('This browser cannot decompress recipe archives.');
  const stream=new Blob([data]).stream().pipeThrough(new DecompressionStream(format));return new Uint8Array(await new Response(stream).arrayBuffer());
 }
 const decoder=new TextDecoder();
 for(let n=0;n<count;n++){
  if(cursor+46>bytes.length||u32(cursor)!==0x02014b50)throw new Error('Damaged ZIP export.');
  const method=u16(cursor+10),packed=u32(cursor+20),unpacked=u32(cursor+24),nameLen=u16(cursor+28),extraLen=u16(cursor+30),commentLen=u16(cursor+32),local=u32(cursor+42);
  const name=decoder.decode(bytes.subarray(cursor+46,cursor+46+nameLen));cursor+=46+nameLen+extraLen+commentLen;
  const lower=name.toLowerCase();
  if(name.endsWith('/')||/(^|\/)__macosx\//i.test(name)||/(^|\/)\._/.test(name)||! /\.(?:json|jsonld|melarecipe|paprikarecipe|html|htm|csv|xml)$/.test(lower))continue;
  if(++processed>2000||unpacked>12000000||(totalSize+=unpacked)>60000000)throw new Error('Archive is too large to import safely.');
  if(local+30>bytes.length||u32(local)!==0x04034b50)throw new Error('Damaged ZIP recipe entry.');
  const dataOffset=local+30+u16(local+26)+u16(local+28);
  if(dataOffset+packed>bytes.length)throw new Error('Incomplete ZIP export.');
  const packedBytes=bytes.slice(dataOffset,dataOffset+packed);
  let contentBytes;
  try{contentBytes=method===0?packedBytes:method===8?await decompress(packedBytes,'deflate-raw'):null;
   if(!contentBytes)continue;
   if(lower.endsWith('.paprikarecipe')&&contentBytes[0]===0x1f&&contentBytes[1]===0x8b)contentBytes=await decompress(contentBytes,'gzip');
   const content=decoder.decode(contentBytes);
   if(/\.(?:json|jsonld|melarecipe|paprikarecipe)$/.test(lower))recipes.push(...recipeImportItems(JSON.parse(content)));
   else if(/\.xml$/.test(lower))recipes.push(...recipeImportMyCookBook(content));
   else if(/\.csv$/.test(lower))recipes.push(...recipeImportCsv(content));
   else recipes.push(...recipeImportHtml(content));
  }catch(e){if(String(e.message||'').includes('decompress'))throw e;/* Non-recipe metadata can share these extensions. */}
 }
 return recipes;
}
// v590: MyCookBook export (.mcb = a ZIP holding one XML file plus photos; a bare .xml works too). Photos are not imported.
function recipeImportMyCookBook(text){
 const doc=new DOMParser().parseFromString(String(text||'').replace(/^\uFEFF/,''),'text/xml');if(doc.getElementsByTagName('parsererror').length||!doc.getElementsByTagName('recipe').length)return [];
 const one=(r,tag)=>(r.getElementsByTagName(tag)[0]?.textContent||'').trim(),list=(r,tag)=>{const el=r.getElementsByTagName(tag)[0];if(!el)return [];const items=[...el.getElementsByTagName('li')].map(li=>li.textContent.trim()).filter(Boolean);return items.length?items:el.textContent.split(/\n+/).map(line=>line.trim()).filter(Boolean)};
 return [...doc.getElementsByTagName('recipe')].map(r=>{const name=one(r,'title');if(!name)return null;const source=one(r,'source'),notes=[one(r,'description'),one(r,'comments'),source?'Source: '+source:''].filter(Boolean).join('\n\n');
  return {name,recipeIngredient:list(r,'ingredient'),recipeInstructions:list(r,'recipetext'),url:one(r,'url')||undefined,prepTime:one(r,'preptime'),cookTime:one(r,'cooktime'),totalTime:one(r,'totaltime'),recipeYield:one(r,'quantity')||undefined,recipeCategory:[...r.getElementsByTagName('category')].map(c=>c.textContent.trim()).filter(Boolean),notes:notes||undefined}}).filter(Boolean);
}
async function recipeImportReadFile(file){
 const name=file.name.toLowerCase();
 if(/\.(?:zip|paprikarecipes|melarecipes|mcb)$/.test(name))return recipeImportZip(file);
 let text;
 if(/\.paprikarecipe$/.test(name)){const bytes=new Uint8Array(await file.arrayBuffer());if(bytes[0]===0x1f&&bytes[1]===0x8b){if(typeof DecompressionStream!=='function')throw Error('This browser cannot decompress Paprika recipes.');text=await new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'))).text()}else text=new TextDecoder().decode(bytes)}else text=await file.text();
 if(/\.xml$/.test(name))return recipeImportMyCookBook(text);
 if(/\.csv$/.test(name))return recipeImportCsv(text);
 if(/\.html?$/.test(name))return recipeImportHtml(text);
 if(/\.(?:json|jsonld|melarecipe|paprikarecipe)$/.test(name))return recipeImportItems(JSON.parse(text));
 throw new Error('Unsupported file type. Use JSON-LD, JSON, CSV, HTML, ZIP, Paprika, Mela or MyCookBook export.');
}
// Existing app exports retain saved status; other sources keep the importer's default.
function recipeImportStatus(record,defaultRotation){
 const legacy=String(record.recipeStatus??record.status??'').trim().toLowerCase();
 const named={'ideas':'back-burner','back burner':'back-burner','back-burner':'back-burner','up next':'up-next','up-next':'up-next','in rotation':'rotation','rotation':'rotation','regulars':'rotation','regular':'rotation','off menu':'back-burner','not in rotation':'back-burner','off-menu':'back-burner'}[legacy];
 const status=named||(typeof record.rotation==='boolean'?(record.rotation?'rotation':'back-burner'):null);
 return status?{recipeStatus:status==='rotation'?'rotation':'up-next',upNextStar:typeof record.upNextStar==='boolean'?record.upNextStar:status==='up-next',rotation:status==='rotation',keepAsIdea:status!=='rotation'}:{rotation:defaultRotation,upNextStar:false,keepAsIdea:!defaultRotation};
}
// v556: one place builds an imported recipe (bulk import and first-run setup).
function recipeImportMealBase(r,sourceId,canonicalLabels,defaultRotation){
  const prep=recipeImportMinutes(r.prepTime??r.activeTime);
  const total=recipeImportMinutes(r.totalTime);
  const cook=recipeImportMinutes(r.cookTime);
  const importedLabels=[...new Set(recipeImportTags(r).filter(tag=>typeof SETUP_WORKFLOW==='undefined'||!SETUP_WORKFLOW.test(String(tag).trim().replace(/\u2019/g,"'"))).map(tag=>{/* v561: planning lists (this/next week's meal plan, to try…) are not kept as tags */const key=labelKey(tag);if(!canonicalLabels.has(key))canonicalLabels.set(key,tag.trim().replace(/\s+/g,' '));return canonicalLabels.get(key)}))];
  const importedDetails=completeRecipeFields(r);
  return {recipeImportReferences:importedDetails.recipeImportReferences,recipeImportPending:!importedDetails.instructions.some(b=>b.type==='step')&&(recipeFetchableUrl(recipeImportUrl(r))||recipeFetchableUrl(importedDetails.originalRecipeUrl)),instructions:importedDetails.instructions,notes:importedDetails.notes,originalRecipeUrl:importedDetails.originalRecipeUrl,name:r.name.trim(),labels:importedLabels,...recipeImportStatus(r,defaultRotation),groceryDefaultAll:true,groceryStaplesOff:true,prep,cook,total:total!==''?total:(prep!==''&&cook!==''?Number(prep)+Number(cook):''),marinate:importedDetails.marinate,...(importedDetails.servings?{servings:importedDetails.servings}:{}),url:recipeImportUrl(r),sourceUrl:recipeImportSourceUrl(r),recipeSageId:/^[0-9a-f]{8}-/.test(sourceId)?sourceId:'',importSourceId:sourceId,ingredients:importedDetails.ingredients};
}
function showRecipeImportSelection(items,filename){
 const sideChoices=new Set(),side=builtinSidesGroup();
 const tags=[...new Set(items.flatMap(recipeImportTags))].sort((a,b)=>a.localeCompare(b,undefined,{sensitivity:'base'}));
 const dialog=recipeImportDialog('Choose meal groups'),overlay=dialog.overlay,box=dialog.panel;overlay.id='recipeImportDialog';box.replaceChildren();
 const title=document.createElement('h2');title.id='recipeImportTitle';title.textContent='Choose meal groups';title.style.cssText='font-size:21px;margin:0;display:flex;justify-content:space-between;align-items:center';const close=document.createElement('button');close.type='button';close.className='iconbtn';setIconButton(close,'cancel','Close import review');close.onclick=()=>dialog.close();title.append(close);box.append(title);
 const subtitle=document.createElement('p');subtitle.textContent=testImportNote+items.length+' recipes found. Choose which groups to import.';subtitle.style.cssText='font-size:14px;color:#666;margin:0';box.append(subtitle);
 const summary=document.createElement('p');summary.style.cssText='font-size:13px;color:#666;margin:0';box.append(summary);
 const toolbar=document.createElement('div');toolbar.className='bulk-import-selection';toolbar.style.cssText='display:flex;gap:8px;align-items:center';
 const all=document.createElement('button');all.type='button';all.className='iconbtn';all.innerHTML=grocerySelectionIcon(true);all.title='Select all groups';all.setAttribute('aria-label',all.title);
 const none=document.createElement('button');none.type='button';none.className='iconbtn';none.innerHTML=grocerySelectionIcon(false);none.title='Deselect all groups';none.setAttribute('aria-label',none.title);
 toolbar.append(all,none);box.append(toolbar);
 const list=document.createElement('div');list.style.cssText='padding:6px 2px;border-top:1px solid #e5e5e5;border-bottom:1px solid #e5e5e5';const checks=[];
 for(const tag of tags){const row=document.createElement('label');row.style.cssText='display:flex;align-items:center;gap:10px;padding:9px 4px;font-size:16px';const cb=document.createElement('input');cb.type='checkbox';cb.checked=false;cb.style.cssText='width:21px;height:21px;flex:0 0 21px';const name=document.createElement('span');name.textContent=tag;name.style.flex='1';const count=document.createElement('span');count.textContent=String(items.filter(x=>recipeImportTags(x).includes(tag)).length);count.style.cssText='font-size:12px;color:#888';row.append(cb,name,count);list.append(row);checks.push({tag,cb});cb.onchange=updateSummary;}
 if(!tags.length){list.textContent='This file has no recipe tags. All imported meals will go into Unassigned meals.';list.style.fontSize='14px';all.disabled=true;none.disabled=true;}
 box.append(list);bindSelectAllState(all,none,()=>checks.map(c=>c.cb));
 const sideReview=document.createElement('fieldset');sideReview.className='import-side-review';const sideLegend=document.createElement('legend');sideLegend.textContent='Likely side recipes — add to Sides?';sideReview.append(sideLegend);
 for(const recipe of items.filter(recipeImportLikelySide)){const label=document.createElement('label'),check=document.createElement('input');check.type='checkbox';check.onchange=()=>{if(check.checked)sideChoices.add(recipe);else sideChoices.delete(recipe);updateSummary()};label.append(check,document.createTextNode(recipe.name));sideReview.append(label)}
 if(side&&sideReview.querySelector('input'))box.append(sideReview);

 const notes=document.createElement('p');notes.style.cssText='font-size:13px;color:#666;margin:0';notes.textContent='Checked source tags become meal groups. Meals without a checked group or Sides selection go to Unassigned meals.';box.append(notes);const importRotation=document.createElement('input');importRotation.type='checkbox';importRotation.checked=true;stage2FormField(box,'Add grouped imports to rotation',importRotation);
 const footer=document.createElement('div');footer.style.cssText='display:flex;justify-content:flex-end;gap:10px;margin-top:6px';
 const cancel=document.createElement('button');cancel.type='button';cancel.className='smallbtn';cancel.textContent='Cancel';
 const apply=document.createElement('button');apply.type='button';apply.className='smallbtn';apply.textContent='Import recipes';apply.style.cssText='background:#ecf7f2;border-color:#b6d3c4;font-weight:600';
 footer.append(cancel,apply);box.append(footer);
 overlay.classList.add('bulk-recipe-import');const viewportLimit=box.style.maxHeight;box.style.cssText='display:flex;flex-direction:column;overflow:hidden;gap:10px';box.style.maxHeight=viewportLimit||'calc(100dvh - 36px)';
 const content=document.createElement('div');content.className='bulk-import-body';for(const child of [...box.children])if(child!==title&&child!==footer)content.append(child);box.replaceChildren(title,content,footer);footer.className='bulk-import-footer';
 function updateSummary(){const chosen=new Set(checks.filter(x=>x.cb.checked).map(x=>x.tag));const unassigned=items.filter(x=>!sideChoices.has(x)&&!recipeImportTags(x).some(t=>chosen.has(t))).length;summary.textContent=chosen.size+' groups selected · '+unassigned+' recipe'+(unassigned===1?'':'s')+' will go into Unassigned meals';}
 all.onclick=()=>{checks.forEach(x=>x.cb.checked=true);updateSummary()};none.onclick=()=>{checks.forEach(x=>x.cb.checked=false);updateSummary()};cancel.onclick=()=>dialog.close();overlay.onclick=e=>{if(e.target===overlay)dialog.close()};
 apply.onclick=()=>{
  const chosen=new Set(checks.filter(x=>x.cb.checked).map(x=>x.tag));
  const normalize=x=>String(x||'').trim().toLocaleLowerCase();
  const nextCats=[...cats],newMeals=meals.map(m=>({...m})),addedCats=[];const enrichIds=[];
  const canonicalLabels=new Map(allRecipeLabels().map(name=>[labelKey(name),name]));
  const existingIds=new Set(meals.map(m=>String(m.importSourceId||'')).filter(Boolean));
  let nextId=id,added=0,skipped=0,enriched=0,unassigned=0,firstCategory='';
  const catFor=tag=>{const key=normalize(tag);let cat=nextCats.find(c=>normalize(c)===key);if(!cat){cat=tag.charAt(0).toUpperCase()+tag.slice(1);nextCats.push(cat);addedCats.push(cat)}return cat};
  for(const r of items){
   const sourceId=recipeImportIdentity(r);
   if(sourceId&&existingIds.has(sourceId)){const details=completeRecipeFields(r);for(const m of newMeals.filter(m=>m.importSourceId===sourceId))if(fillMissingRecipeContent(m,details))enriched++;skipped++;continue;}
   const matching=recipeImportTags(r).filter(t=>chosen.has(t));
   const categories=[...new Set([...matching.map(catFor),...(side&&sideChoices.has(r)?[side]:[])])];
   if(!categories.length){const setupGroup=typeof onboardingImportGroup==='function'?onboardingImportGroup():'';if(setupGroup)categories.push(setupGroup);else{categories.push('');unassigned++}}
   if(!firstCategory)firstCategory=categories[0];
   const base=recipeImportMealBase(r,sourceId,canonicalLabels,importRotation.checked);
   const group=categories.length>1?'imported-'+(sourceId||nextId):'';
   categories.forEach(cat=>{const meal={...base,id:nextId++,cat,linkGroup:group,ingredients:[...base.ingredients]};if(!cat){meal.rotation=false;meal.keepAsIdea=true}newMeals.push(meal);enrichIds.push(meal.id)});
   if(sourceId)existingIds.add(sourceId);
   added++;
  }
  if(!added&&!enriched){dialog.close();recipeImportNotice('All recipes in this file have already been imported.');return}
  const nextActive=firstCategory||active;
  const encoded=JSON.stringify({cats:nextCats,active:nextActive,meals:newMeals});
  try{localStorage.setItem('mealRotationDataV1',encoded)}catch(err){
   recipeImportNotice('Import could not be saved. Your browser may be low on storage. No existing meals were changed.');return;
  }
  snapshot();cats=nextCats;meals=newMeals;id=nextId;recipeLabelCatalog=[...canonicalLabels.values()];saveRecipeLabelCatalog();active=nextActive;showTop=false;editId=null;menuCat=null;
  expandedCats=[...new Set([...expandedCats,...addedCats])];
  try{localStorage.setItem('mealRotationExpandedCategoriesV1',JSON.stringify(expandedCats))}catch(e){}
  if(unassigned){setRecipesTab('groups');masterExpansionInitialized=true;masterExpandedCategories.add('')}
  dialog.navigate=true;dialog.close();render();
  recipeImportNotice('Imported '+added+' recipes across '+addedCats.length+' new groups.'+(unassigned?' '+unassigned+' saved in Unassigned meals.':'')+(enriched?' Added missing details to '+enriched+' existing recipe records.':'')+(skipped?' Skipped '+skipped+' duplicate recipes.':'')+(enrichIds.some(id=>!instructionBlocks(meals.find(m=>m.id===id)?.instructions).some(b=>b.type==='step'))?' Some imports have no reliable cooking instructions yet. Available ingredients were preserved. Supported source URLs will be checked in the background; review any still incomplete recipes before using them.':''),meals.filter(m=>m.recipeImportReferences?.length&&(enrichIds.includes(m.id)||items.some(r=>recipeImportIdentity(r)===m.importSourceId))));
  enrichImportedRecipes(enrichIds);
 };
 updateSummary();
}
// Explicit, previewed instructions/notes repair. No imports, inferred meals or background writes.
function recipeRepairEmpty(value){
 if(value==null)return true;
 if(typeof value==='string')return !value.trim();
 if(Array.isArray(value))return value.every(recipeRepairEmpty);
 // Preserve unknown objects, headings, placeholders and deliberately written text.
 return !!value&&['step','section'].includes(value.type)&&typeof value.text==='string'&&!value.text.trim()&&Object.keys(value).every(k=>['type','text'].includes(k));
}
function recipeRepairIds(record,source=false){
 const ids=[record.importSourceId,record.recipeSageId,...(source?[record.identifier,record['@id'],recipeImportIdentity(record)]:[])].filter(v=>typeof v==='string'&&v.trim()).map(v=>recipeSageUuidPattern.test(v.trim())?v.trim().toLowerCase():v.trim());
 for(const value of [record.url,record.originalRecipeUrl,record.sourceUrl,record.ingredientImportUrl]){
  const url=correctedRecipeSageUrl({url:String(value||'')}),match=url.match(/^https?:\/\/android\.recipesage\.com\/api\/share\/recipe\/([^/?#]+)(?:[/?#]|$)/i);if(match&&recipeSageUuidPattern.test(match[1]))ids.push(match[1].toLowerCase());
 }
 return [...new Set(ids)];
}
function recipeRepairUrls(record){
 return [record.url,record.originalRecipeUrl,record.sourceUrl,record.source_url,record.ingredientImportUrl,record.isBasedOn].filter(v=>typeof v==='string').map(v=>{try{const u=new URL(v);return ['http:','https:'].includes(u.protocol)?u.href:''}catch(e){return ''}}).filter(Boolean);
}
function recipeMissingInstructionPlan(items,library=meals){
 const equalIngredients=(a,b)=>{const normalize=xs=>recipeImportIngredients(xs).map(x=>recipeReferenceTitle(x)).filter(Boolean);const x=normalize(a),y=normalize(b);return x.length>0&&JSON.stringify(x)===JSON.stringify(y)};
 const sources=items.map(r=>({raw:r,ids:recipeRepairIds(r,true),urls:recipeRepairUrls(r),title:recipeReferenceTitle(r.name||r.title)}));
 const rows=library.map(meal=>{
  const row={meal,reason:'',instructions:null,match:false};
  if(!recipeRepairEmpty(meal.instructions)){row.reason='Already has instructions or other instruction text; preserved.';return row}
  const ids=recipeRepairIds(meal),urls=recipeRepairUrls(meal),title=recipeReferenceTitle(meal.name);
  if(!ids.length&&!meal.sourceUrl&&!meal.ingredientImportUrl&&meal.recipeImportPending===undefined&&meal.recipeImportReferences===undefined){row.reason='No saved import provenance; blank instructions left unchanged.';return row}
  const byId=sources.filter(s=>s.ids.some(id=>ids.includes(id)));
  const matches=byId.length?byId:sources.filter(s=>s.urls.some(url=>urls.includes(url))&&s.title===title&&equalIngredients(meal,s.raw)&&(!ids.length||!s.ids.length));
  if(matches.length!==1){row.reason=matches.length?'Ambiguous file matches; skipped.':'No confident file match; skipped.';return row}
  const source=matches[0];
  const derivedOnly=byId.length&&ids.filter(x=>source.ids.includes(x)).every(x=>x.startsWith('recipe-file:'));
  if(derivedOnly?!(source.title===title&&equalIngredients(meal,source.raw)):!(source.title===title||equalIngredients(meal,source.raw))){row.reason='Identifier matched but recipe details disagree; skipped.';return row}
  const realIds=ids.filter(x=>!x.startsWith('recipe-file:')),otherIds=source.ids.filter(x=>!x.startsWith('recipe-file:'));
  if(realIds.length&&otherIds.length&&realIds.some(x=>!otherIds.includes(x))){row.reason='Conflicting source identifiers; skipped.';return row}
  row.match=true;row.source=source.raw;row.method=byId.length?'Saved source identifier + corroborating recipe details':'Exact source URL + title + ingredients';
  const same=library.filter(m=>m!==meal&&(ids.length?recipeRepairIds(m).some(x=>ids.includes(x)):recipeRepairUrls(m).some(x=>urls.includes(x))&&recipeReferenceTitle(m.name)===title));
  if(same.some(m=>!meal.linkGroup||m.linkGroup!==meal.linkGroup)){row.match=false;row.reason='Several unrelated saved records share this identity; skipped.';return row}
  if(meal.ingredientStepLinks!=null&&(!Array.isArray(meal.ingredientStepLinks)||meal.ingredientStepLinks.length)){row.reason='Existing instruction associations need manual review; preserved.';return row}
  if(Object.values(cookingSessions.occurrences).some(s=>s.context.mealId===String(meal.id)&&s.steps.length)){row.reason='Saved instruction progress needs manual review; preserved.';return row}
  const raw=source.raw.recipeInstructions??source.raw.instructions??source.raw.directions??source.raw.method??source.raw.steps;
  const cleaned=cleanupRecipeInstructions(raw,{conservative:true});
  if(!cleaned.instructions.some(b=>b.type==='step'&&b.text.trim())){row.reason='The file has no usable cooking instructions; skipped.';return row}
  row.instructions=cleaned.instructions;row.removed=cleaned.removed;row.reason='Ready to restore missing instructions only.';return row;
 });
 return {rows,ready:rows.filter(r=>r.instructions),matched:rows.filter(r=>r.match).length,ambiguous:rows.filter(r=>/^(?:Ambiguous|Several unrelated)/.test(r.reason)).length};
}
// Legacy-only recognition: never run the broad import cleaner over saved edits.
function recipeRepairImported(meal){return recipeRepairIds(meal).length>0||!!meal.sourceUrl||!!meal.ingredientImportUrl||meal.recipeImportPending!==undefined||meal.recipeImportReferences!==undefined}
function recipeRepairLegacyLine(raw){
  let text=normalizeRecipeText(raw),links=[];
  if(/<a\b/i.test(raw)){const doc=new DOMParser().parseFromString(raw,'text/html');links=[...doc.querySelectorAll('a[href]')].map(a=>a.getAttribute('href'))}
  text=text.replace(/\[([^\]]+)\]\(<?([^\s)>]+)>?\)/g,(_,label,url)=>{links.push(url);return label});
  text=text.trim().replace(/^(?:(?:step\s+)?\d+[.)]\s+|\*\*\d+\*\*\s*|[-*•]\s+)/i,'').replace(/^[*_]+|[*_]+$/g,'').replace(/^#{1,6}\s+/,'').trim();
  return {text,links};
}
function recipeRepairAccountUrl(url){
  try{const absolute=new URL(url);if(!['http:','https:'].includes(absolute.protocol)||!/^(?:www\.|android\.)?recipesage\.com$/i.test(absolute.hostname))return false;return /^\/(?:app\/)?(?:login|register|sign[-_]?up|sign[-_]?in|auth|account)(?:[/?#]|$)/i.test(absolute.pathname)||/^#\/?(?:login|register|sign[-_]?up|sign[-_]?in|auth|account)(?:[/?#]|$)/i.test(absolute.hash)}catch(e){return /^(?:#\/|\/)(?:login|register|sign[-_]?up|sign[-_]?in|auth|account)(?:[/?#]|$)/i.test(url)}
}
function recipeRepairBoilerplate(text,links=[]){
  if(links.length&&!links.every(recipeRepairAccountUrl))return '';
  const prompt=/^(?:create (?:an? |your )?(?:free )?account(?:\s+or\s+(?:login|log in|sign in))?|register(?:\s*(?:\/|or)\s*(?:login|log in|sign in))?|sign up|login|log in|sign in)(?:\s+to\s+(?:(?:save|share|view|edit|rate)\s+(?:this |the |your )?recipe(?:\s+to\s+your\s+collection)?|save))?[.!]?$/i;
  if(prompt.test(text)||(recipeRepairAccountUrl(text)&&!links.length))return 'account';
  if(/^(?:created(?: on| at)?|(?:(?:last[ -]*)?(?:edited|updated|modified)|last[ -]*made)(?: on| at)?|date created|datePublished|dateModified)\s*:?\s*(?:\d{1,2}[/-]\d{1,2}[/-]\d{4}|\d{4}[/-]\d{1,2}[/-]\d{1,2})(?:[T, ]+(?:at\s+)?\d{1,2}:\d{2}(?::\d{2}(?:\.\d+)?)?(?:\s*(?:AM|PM))?(?:\s*(?:Z|UTC|[+-]\d{2}:?\d{2}))?)?[.]?$/i.test(text))return 'timestamp';
  if(/^(?:advertisement|sponsored|jump to recipe|print recipe|pin recipe|subscribe to our newsletter|all rights reserved|privacy policy|terms of service|leave a reply|rate this recipe|share on (?:facebook|pinterest|twitter))$/i.test(text))return 'website';
  return '';
}
function recipeRepairLegacyCleanup(meal,library=meals,allowWeb=false){
 const result={instructions:null,removed:[],uncertain:[],reason:''};if(recipeRepairEmpty(meal.instructions))return result;
 if(!recipeRepairImported(meal)&&!(allowWeb&&recipeRepairUrls(meal).length&&importedInstructionBlocks(meal.instructions).some(block=>String(block.text).split(/\r?\n/).some(line=>{const parsed=recipeRepairLegacyLine(line);return recipeRepairBoilerplate(parsed.text,parsed.links)==='account'}))))return result;
 const units=[],DROP=Symbol('removed instruction');
 const visit=(value,section=false)=>{
  if(typeof value==='string'){
   const entries=(value.match(/[^\r\n]*(?:\r\n|\r|\n|$)/g)||[]).filter(Boolean).map(raw=>{
    const line=raw.replace(/(?:\r\n|\r|\n)$/,''),plain=recipeRepairLegacyLine(line),unit={raw,line,text:plain.text,links:plain.links,kind:section?'section':instructionBlocks(line)[0]?.type||'step',remove:recipeRepairBoilerplate(plain.text,plain.links)};units.push(unit);return unit;
   });
   return ()=>{const kept=entries.filter(u=>!u.remove).map(u=>u.raw).join('');return value.trim()&&!kept.trim()?DROP:kept};
  }
  if(Array.isArray(value)){const children=value.map(v=>visit(v));return ()=>children.map(fn=>fn()).filter(v=>v!==DROP)}
  if(value&&typeof value==='object'&&['step','section'].includes(value.type)&&typeof value.text==='string'&&Object.keys(value).every(k=>['type','text'].includes(k))){const text=visit(value.text,value.type==='section');return ()=>{const next=text();return next===DROP?DROP:{...value,text:next}}}
  if(value!=null)result.uncertain.push('Unsupported instruction structure retained without modification.');return ()=>value;
 };
 const rebuild=visit(meal.instructions);
 // Reuse the same proven website-section/image recognition for legacy instruction
 // lines, then apply the existing cooking-token, association and progress guards.
 const footer=recipeRepairLegacyNotes({...meal,notes:units.map(u=>u.line).join('\n')},library);
 for(const index of footer.removedIndices)if(!units[index].remove)units[index].remove='Confirmed RecipeSage footer/image clutter (instructions)';
 const linked=new Set((meal.linkedMealIds||[]).map(id=>library.find(m=>String(m.id)===String(id))).filter(Boolean).map(m=>recipeReferenceTitle(m.name)));
 for(let i=0;i<units.length;i++){
  const unit=units[i];if(unit.remove||!unit.text)continue;
  const isLinked=linked.has(recipeReferenceTitle(unit.text));if(unit.kind!=='section'&&!isLinked)continue;
  let end=i+1;while(end<units.length&&units[end].kind!=='section')end++;
  const body=units.slice(i+1,end).filter(u=>u.text),onlyMetadata=body.length>0&&body.every(u=>u.remove),families=new Set(body.map(u=>u.remove));
  if(isLinked&&!unit.links.length&&!/https?:\/\/|<a\b/i.test(unit.line)&&onlyMetadata&&families.has('account')&&families.has('timestamp'))unit.remove='stray linked heading';
  else if(isLinked||onlyMetadata)result.uncertain.push('Heading retained for review: '+unit.text+(isLinked?' (linked recipe; structure does not prove it is stray boilerplate).':'.'));
 }
 for(const unit of units){if(unit.remove)result.removed.push({text:unit.line,reason:unit.remove});else if(/(?:create (?:an? |your )?account|register\s*\/\s*login|^(?:created|last edited)\s*:?\s*\d)/i.test(unit.text))result.uncertain.push('Uncertain content retained: '+unit.line)}
 if(!result.removed.length)return result;
 let instructions=rebuild();if(instructions===DROP)instructions=typeof meal.instructions==='string'?'':[];
 const replacement={...meal,instructions},old=cookingItemTokens(meal),next=cookingItemTokens(replacement),oldTokens=new Set(old.steps.filter(s=>s.token).map(s=>s.token)),nextTokens=new Set(next.steps.filter(s=>s.token).map(s=>s.token));
 if(next.steps.some(s=>s.token&&!oldTokens.has(s.token))){result.reason='Cleanup would change retained cooking-step identity or section context; skipped for review.';return result}
 if(JSON.stringify(validRecipeIngredientLinks(meal))!==JSON.stringify(validRecipeIngredientLinks(replacement))){result.reason='Cleanup would change ingredient associations; skipped for review.';return result}
 if(Object.values(cookingSessions.occurrences).some(s=>s.context.mealId===String(meal.id)&&s.steps.some(token=>!nextTokens.has(token)))){result.reason='Cleanup would remove a step with saved progress; skipped for review.';return result}
 result.instructions=instructions;return result;
}
// Notes are displayed separately by the viewer; instruction cleanup cannot repair them.
function recipeRepairLegacyNotes(meal,library=meals){
 const result={notes:null,removed:[],uncertain:[],removedIndices:[]};
 const sage=recipeSageUuidPattern.test(String(meal.recipeSageId||''))||[meal.url,meal.originalRecipeUrl,meal.sourceUrl,meal.ingredientImportUrl].some(value=>{try{const u=new URL(value);return /^(?:www\.|android\.)?recipesage\.com$/i.test(u.hostname)&&recipeRepairIds(meal).some(id=>recipeSageUuidPattern.test(id))}catch(e){return false}});
 if(!sage||meal.notes==null||meal.notes==='')return result;
 if(typeof meal.notes!=='string'){result.uncertain.push('Unsupported notes structure retained without modification.');return result}
 const units=(meal.notes.match(/[^\r\n]*(?:\r\n|\r|\n|$)/g)||[]).filter(Boolean).map(raw=>{const line=raw.replace(/(?:\r\n|\r|\n)$/,''),plain=recipeRepairLegacyLine(line);return {raw,line,...plain,metadata:recipeRepairBoilerplate(plain.text,plain.links),remove:''}});
 // A pair of standalone account/date lines in the terminal footer is evidence;
 // a heading, a date, or an image by itself never justifies changing saved notes.
 let footer=units.length;while(footer>0&&(!units[footer-1].text||units[footer-1].metadata))footer--;
 const trailer=units.slice(footer),types=new Set(trailer.map(u=>u.metadata));
 if(!types.has('account')||!types.has('timestamp')){
  if(units.some(u=>u.metadata||/linked recipes|!\[/i.test(u.line)))result.uncertain.push('Notes retained: no confirmed terminal RecipeSage account-and-timestamp footer.');
  return result;
 }
 trailer.forEach(u=>{if(u.metadata)u.remove='RecipeSage '+u.metadata+' footer (notes)'});
 const related=unit=>!unit.links.length&&/^(?:linked|related) recipes:?$/i.test(unit.text);
 const genericAlt=alt=>/^(?:image|photo|picture)(?:\s+\d+)?$/i.test(alt.trim());
 const logoUrl=value=>{try{const u=new URL(value);return ['https:','http:'].includes(u.protocol)&&/^(?:www\.)?recipesage\.com$/i.test(u.hostname)&&u.pathname==='/app/assets/imgs/logo_green_padded.png'&&!u.search&&!u.hash}catch(e){return false}};
 const image=unit=>{const md=unit.line.trim().match(/^!\[([^\]]*)\](?:\((<?[^\s)>]+>?)\))?$/);if(md&&genericAlt(md[1]))return md[2]?(logoUrl(md[2].replace(/^<|>$/g,''))?'logo':''):'placeholder';return ''};
 for(let i=footer-1;i>=0;i--){if(!units[i].text)continue;if(!image(units[i]))break;units[i].remove='RecipeSage footer image placeholder (notes)'}
 let marker=-1;for(let i=0;i<footer;i++)if(related(units[i]))marker=i;
 const titles=new Set(library.map(m=>recipeReferenceTitle(m.name))),savedLinks=new Set((meal.linkedMealIds||[]).map(id=>library.find(m=>String(m.id)===String(id))).filter(Boolean).map(m=>recipeReferenceTitle(m.name)));
 if(marker>=0){
  const body=units.slice(marker+1,footer),nonblank=body.filter(u=>u.text),hasLogo=nonblank.some(u=>image(u)==='logo');
  const plainTitles=new Set();let previous='';
  for(const u of nonblank){const img=image(u);if(img){previous=img;continue}if(previous==='logo'&&!u.links.length&&!/https?:\/\/|<a\b/i.test(u.line)&&titles.has(recipeReferenceTitle(u.text))&&!savedLinks.has(recipeReferenceTitle(u.text)))plainTitles.add(u);previous=''}
  const proven=hasLogo&&nonblank.every(u=>image(u)||plainTitles.has(u));
  // Never delete an actual linked-recipe URL, saved-link title, meaningful image,
  // unknown suggestion or surrounding user text. Preserve uncertain sections.
  if(proven){units[marker].remove='Confirmed RecipeSage related-section heading (notes)';for(const u of nonblank)u.remove=image(u)?'RecipeSage logo/image placeholder (notes)':'RecipeSage logo-associated suggestion heading (notes)'}
  else{
   for(const u of body)if(image(u))u.remove='RecipeSage footer image placeholder (notes)';
   result.uncertain.push('Related-recipe heading/content retained in notes: the section contains a saved link, URL, meaningful image or unconfirmed user content.');
  }
 }
 units.forEach((u,i)=>{if(u.remove){result.removed.push({text:u.line,reason:u.remove});result.removedIndices.push(i)}});
 const kept=units.filter(u=>!u.remove).map(u=>u.raw).join('');result.notes=kept.trim()?kept:'';return result;
}
function recipeRepairPlan(items,library=meals,allowWeb=false){
 const cleanups=library.map(meal=>recipeRepairLegacyCleanup(meal,library,allowWeb));
 const projected=library.map((meal,i)=>cleanups[i].instructions!==null?{...meal,instructions:cleanups[i].instructions}:meal);
 const missing=recipeMissingInstructionPlan(items,projected);
 const rows=missing.rows.map((row,i)=>{
  const cleanup=cleanups[i],restoring=row.instructions!==null;row={...row,meal:library[i],cleanup,uncertain:cleanup.uncertain,removedSaved:cleanup.removed};
  if(cleanup.reason){row.instructions=null;row.reason=cleanup.reason;row.kind='';return row}
  if(cleanup.instructions!==null){if(!restoring)row.instructions=cleanup.instructions;row.kind=restoring?'restore+cleanup':'cleanup';row.reason=restoring?'Restore missing instructions and remove confirmed legacy boilerplate.':'Remove confirmed legacy boilerplate only; retain cooking content.';row.method=restoring?row.method:'Recognized saved RecipeSage boilerplate; retained cooking tokens/associations verified.'}
  else row.kind=restoring?'restore':'';
  return row;
 });
 for(const row of rows){
  const notes=recipeRepairLegacyNotes(row.meal,library);row.notes=notes.notes;row.notesCleanup=notes;row.uncertain=[...row.uncertain,...notes.uncertain];
  if(row.notes!==null&&row.cleanup.reason){row.blockedSaved=row.removedSaved;row.removedSaved=[];row.uncertain.push('Instruction cleanup skipped; '+row.blockedSaved.length+' recognized instruction lines retained: '+row.cleanup.reason)}
  if(row.notes!==null){row.removedSaved=[...row.removedSaved,...notes.removed];if(!row.kind.includes('cleanup'))row.kind+=(row.kind?'+':'')+'cleanup';row.reason+=' Clean confirmed RecipeSage clutter from notes; preserve remaining notes verbatim.';row.method=(row.method?row.method+' ':'')+'Notes: RecipeSage provenance + terminal account/date footer; related headings require a confirmed logo-only website section.'}
 }
 const ready=rows.filter(r=>r.instructions!==null||r.notes!==null);
 return {rows,ready,matched:missing.matched,ambiguous:missing.ambiguous,restoring:ready.filter(r=>r.kind.includes('restore')).length,cleaning:ready.filter(r=>r.kind.includes('cleanup')).length,lines:ready.reduce((n,r)=>n+(r.kind.includes('cleanup')?r.removedSaved.length:0),0),uncertain:rows.filter(r=>r.uncertain.length||r.cleanup.reason).length,skippedLines:rows.reduce((n,r)=>n+(r.blockedSaved?.length||0)+(r.instructions===null&&r.notes===null?r.removedSaved.length:0),0)};
}
function recipeRepairPreviewText(value){return typeof value==='string'?value:Array.isArray(value)?value.map(block=>typeof block==='string'?block:block&&typeof block.text==='string'?(block.type==='section'?'## ':'')+block.text:JSON.stringify(block)).join('\n\n'):JSON.stringify(value??'',null,2)}

function openBackupRestorePicker(onError=error=>showAppMessage(error.message),canRestore=null){
 const input=document.createElement('input');input.type='file';input.accept='.json,application/json,*/*';
 input.onchange=async()=>{
  const file=input.files?.[0];if(!file)return;
  try{const backup=JSON.parse(await file.text());await restoreVersion2Backup(backup,canRestore)}
  catch(error){onError(error)}
 };
 input.click();
}
async function restoreVersion2Backup(backup,canRestore=null){
 const replacement=normalizeImportedBackup(backup);validateBackupStorage(replacement);
 const preparation=await prepareOptionalBackupPhotos(backup);if(preparation.cancelled)return;
 if(canRestore&&!canRestore())throw Error('Your library changed while the backup was being read. Nothing was restored.');
 const finish=()=>{restoreBackupStorage(replacement);recipePhotoNotice(preparation.warnings);mealPersistence.reload()};
 restoreBackupStorage(replacement,{id:'backup-restore',kind:'backup-restore',ownerId:null,retry:finish});
 recipePhotoNotice(preparation.warnings);mealPersistence.reload();
}
// Shared popup shell: the existing dialog owns focus, viewport and Android Back.
function recipeImportDialog(title){
 const origin={scroll:scrollY,planId:activePlanId,view:appViewSnapshot().view},d=recipeBulkDialog(title,null,true);d.overlay.classList.add('recipe-import-popup');
 const returned=new MutationObserver(()=>{if(d.overlay.isConnected)return;returned.disconnect();if(d.navigate)return;groupHistorySettled.then(()=>requestAnimationFrame(()=>requestAnimationFrame(()=>{if(!d.navigate&&activePlanId===origin.planId&&appViewSnapshot().view===origin.view&&editId===null)scrollTo({top:origin.scroll,behavior:'instant'})}))) });returned.observe(document.body,{childList:true});
 const heading=d.panel.firstElementChild;heading.className='recipe-import-heading';
 const text=document.createElement('span');text.textContent=title;heading.replaceChildren(text);
 const close=document.createElement('button');close.type='button';close.className='iconbtn';setIconButton(close,'cancel','Close '+title.toLowerCase());close.onclick=()=>d.close();heading.append(close);return d;
}
function recipeImportLikelySide(record){
 const tags=recipeImportTags(record).map(tag=>tag.toLowerCase().trim());
 if(tags.some(tag=>/^(?:side(?: dish)?s?|accompaniments?|vegetable sides?)$/.test(tag)))return true;
 if(tags.length)return false; // Explicit metadata is stronger than a name guess.
 return /^(?:(?:easy|simple|crispy|garlic|herbed|buttery)\s+)*(?:roasted|steamed|mashed|sauteed|sautéed)\s+(?:potatoes|carrots|broccoli|asparagus|vegetables)\b/i.test(record.name||'');
}
/* v1006 (her ask 2026-12-25 9:50 PM): the test app is only for trying the steps, and it shares its room with the regular app, so a big import is cut to 30: a few
   sides, then up to four from each of the largest groups (setup needs three or more of a kind to suggest a group). */
let testImportNote='';
function testImportSample(items){
 testImportNote='';if(typeof TEST_PREFIX!=='string'||items.length<=30||window.sessionStorage.getItem('mealRotationTestImportAll'))return items;
 const keep=new Set(items.filter(r=>setupRole(r)==='side').slice(0,4)),groups=new Map();
 for(const r of items)if(!keep.has(r)){const key=recipeImportTags(r)[0]||'';groups.set(key,[...(groups.get(key)||[]),r])}
 const order=[...groups.values()].sort((a,b)=>b.length-a.length);
 for(let from=0;keep.size<30;from+=4)for(const group of order)for(const r of group.slice(from,from+4))if(keep.size<30)keep.add(r);
 testImportNote='Test app: kept 30 of '+items.length+' recipes. ';return items.filter(r=>keep.has(r));
}
async function reviewRecipeImportItems(items,filename,fromAdd=false){
 items=testImportSample(items);
 if(typeof setupTakesImport==='function'&&setupTakesImport(items))return; // v556: first-run setup sorts the import itself
 await groupStepsSettled();
 if(items.length!==1||meals.some(m=>m.importSourceId===recipeImportIdentity(items[0]))){showRecipeImportSelection(items,filename);return}
 const raw=items[0],details=completeRecipeFields(raw),sourceId=recipeImportIdentity(raw);
 const record={...details,name:details.name||raw.name||'Imported recipe',labels:recipeImportTags(raw),...recipeImportStatus(raw,false),groceryDefaultAll:true,groceryStaplesOff:true,url:recipeImportUrl(raw),sourceUrl:recipeImportSourceUrl(raw),importSourceId:sourceId,recipeSageId:recipeSageUuidPattern.test(sourceId)?sourceId:'',recipeImportPending:false};
 if(!record.servings)delete record.servings;/* v1002: a source without servings could not be saved */
 /* O24: the app's linker sets the steps, not the AI */
 if(raw.aiReplacesRecipeId){record.aiReplacesRecipeId=raw.aiReplacesRecipeId;record.aiReplaceMode=raw.aiReplaceMode==='replace'?'replace':'update';if(raw.aiDescription)record.aiDescription=raw.aiDescription}if(raw.aiReturnToGroups)record.aiReturnToGroups=true;if(raw.aiRecipe)record.aiRecipe=true;if(raw.clippedRecipe)record.clippedRecipe=true;/* S311 */
 // Creation, membership changes, Save, Cancel and Undo all use the ordinary editor.
 await navigateAfterSettings(()=>addRecipeToGroup(raw.aiTargetGroup&&cats.includes(raw.aiTargetGroup)?raw.aiTargetGroup:(typeof onboardingImportGroup==='function'?onboardingImportGroup():''),record,fromAdd));if(fromAdd&&editId!==null)addRecipeMenuDraft=newRecipeDraftId;/* v1002 (O39) */
 if(editId!==null){const missing=[];if(!record.ingredients?.length)missing.push('ingredients');if(!record.prep&&!record.cook&&!record.total)missing.push('cooking times');if(missing.length){const note=document.createElement('p');note.className='muted import-missing-fields';note.textContent='The source did not provide readable '+missing.join(' or ')+'. Review and add them before saving.';document.querySelector('#editor .meal-editor-fields')?.prepend(note)}}
 if(editId!==null){const recipe=document.querySelector('[data-editor-section=recipe]');if(recipe)recipe.open=true}
}
function openRecipeImportFilePicker(){openRecipeImportSourcePicker('file')}
function openRecipeImportTrelloLink(){openRecipeImportSourcePicker('trello')}
const RECIPE_FILE_ACCEPT='.jsonld,.json,.csv,.html,.htm,.zip,.mcb,.xml,.paprikarecipes,.melarecipe,.melarecipes,.paprikarecipe,application/json,text/csv,application/zip,*/*';
// v952: with only=true (first-time setup, where the method is already picked) the window is titled with that method and has no choices.
// S311: find = a recipe the AI found on a website ({url,name,group}): its link is filled in and read at once; if that fails, the page can be opened and its text pasted.
/* S505: her AI reads a photo of a recipe (a curved cookbook page, handwriting, a screen). The wait is saved, like Import a list on Groceries (O31, S456),
   because the phone can close the app behind the AI: the window is back with its paste box for 3 hours, until it is closed or the recipe is read. */
const PHOTO_RECIPE_REQUEST=['Read the recipe in the photo I am attaching (there may be more than one photo of the same recipe). Copy it as it is written: every ingredient with its amount, and every step in full. Do not add, change or guess anything. Leave out ads, page numbers and website buttons. If something is not in the photo (a time, the servings, the steps), leave that line out. If there is no title, give it a short, plain one. Reply with only the recipe, in exactly this format:','','Title: Recipe name','Prep time: 15 minutes','Cook time: 30 minutes','Servings: 4','Ingredients','1 lb chicken thighs','For the sauce:','3 cloves garlic, minced','Instructions','1. First step.','2. Second step.','Notes','Any tips written on the page.'].join('\n');
const PHOTO_RECIPE_PENDING_KEY='mealRotationPhotoRecipePendingV1';
function photoRecipePending(){try{const v=JSON.parse(localStorage.getItem(PHOTO_RECIPE_PENDING_KEY)||'null');return v&&Number.isFinite(v.at)&&Date.now()-v.at>=0&&Date.now()-v.at<3*36e5?v:null}catch(_){return null}}
function setPhotoRecipePending(on,text=''){try{if(on)localStorage.setItem(PHOTO_RECIPE_PENDING_KEY,JSON.stringify({at:Date.now(),...(text?{text}:{})}));else localStorage.removeItem(PHOTO_RECIPE_PENDING_KEY)}catch(_){}}
function photoRecipeAskNote(){return 'In '+aiTargetName()+', attach the photo and send. Then copy the answer and paste it here.'}
function photoRecipeFromAnswer(text){try{return askAiItemFromAnswer(text)}catch(error){/* a photo of only the steps */const details=recipeTextSections(text);if(!/^\s*(?:\*\*)?Title:/im.test(text)||!details.instructions?.some(step=>step.type==='step'))throw error;return {...details,name:((text.match(/^\s*(?:\*\*)?Title:\s*(.+)$/im)||[])[1]||'').replace(/\*\*/g,'').trim()||'Imported recipe',ingredients:[]}}}
/* S505: text in the shape photoRecipeText writes: every line under Ingredients counts, with its part headings, also where a line has no amount */
function photoRecipeFromText(text){if(!/^Ingredients$/im.test(text))return null;const lines=text.split(/\r?\n/).map(line=>line.trim()).filter(Boolean),named=!/^(?:ingredients|makes|serves|servings|yield|prep|cook|total)\b/i.test(lines[0]),name=named?lines.shift().replace(/^Title:\s*/i,''):'';return photoRecipeFromAnswer('Title: '+(name||'Imported recipe')+'\n'+lines.join('\n'))}
function resumePhotoRecipe(){const wait=photoRecipePending();if(!wait||document.hidden||editId!==null||document.querySelector('.recipe-import-popup,#onboardingWelcome'))return;if(mealPersistence.recovery||mealPersistence.paused)return;openRecipeImportSourcePicker('photo',true,true,null,wait)}
window.addEventListener('pageshow',()=>setTimeout(resumePhotoRecipe,1200));
function openRecipeImportSourcePicker(initial='website',only=false,fromAdd=false,find=null,photoWait=null){
 const d=recipeImportDialog(find?'Import recipe':only===true?{website:'Website link',photo:'Photo',text:'Paste text',file:'Recipe file',trello:'Trello board'}[initial]:'Import recipes'),methods=document.createElement('fieldset'),legend=document.createElement('legend');legend.textContent='Import from';methods.className='recipe-import-methods';methods.append(legend);
 const body=document.createElement('div');body.className='recipe-import-method-body';const status=document.createElement('p');status.className='muted';status.setAttribute('role','status');
 const actions=document.createElement('div');actions.className='meal-unified-actions';const review=document.createElement('button');review.type='button';review.className='smallbtn recipe-review-action';review.textContent='Review recipe';actions.append(review);
 let method=initial,controller=null,generation=0,selectedPhoto=null,photoAsked=false;
 const originalClose=d.close;d.close=(...args)=>{generation++;controller?.abort();originalClose(...args)};
 // The shell's Back/X/Escape can remove it directly; invalidate all pending work too.
 const watch=new MutationObserver(()=>{if(!d.overlay.isConnected){generation++;controller?.abort();watch.disconnect()}});watch.observe(document.body,{childList:true});
 const fields={};
 function field(label,element){const wrap=document.createElement('label');wrap.className='recipe-import-field';const text=document.createElement('span');text.textContent=label;element.setAttribute('aria-label',label);wrap.append(text,element);body.append(wrap);return element}
 function hint(text){const p=document.createElement('p');p.className='muted';p.textContent=text;body.append(p)}
 function findActions(paste){
  const row=document.createElement('div');row.className='ai-send-actions ai-find-fallback';
  const add=(label,run)=>{const b=document.createElement('button');b.type='button';b.className='smallbtn';b.textContent=label;b.onclick=run;row.append(b)};
  add('Open page',()=>window.open(find.url,'_blank','noopener'));if(paste){add('Paste the text',()=>{show('text');fields.text.focus({preventScroll:true})});status.after(row)}else body.append(row);
 }
 function show(next){
  d.panel.querySelector('.ai-find-fallback')?.remove();generation++;controller?.abort();method=next;body.replaceChildren();status.textContent='';review.disabled=false;selectedPhoto=null;if(photoAsked){photoAsked=false;setPhotoRecipePending(false)}actions.hidden=next==='photo';
  review.textContent=next==='file'?'Read recipe file':next==='trello'?'Read board':only===true&&!fromAdd&&!find?'Add recipe':'Review recipe';
  if(next==='website'){fields.url=field('Website link',document.createElement('input'));fields.url.type='url';fields.url.placeholder='https://…';fields.url.enterKeyHint='go';fields.url.addEventListener('keydown',e=>{if(e.key==='Enter'&&!e.isComposing){e.preventDefault();if(!review.disabled)review.click()}})}
  if(next==='text'){if(find){hint('Open the page, copy the recipe there, and paste it here.');findActions(false)}fields.text=field('Recipe text',document.createElement('textarea'));fields.text.rows=8;fields.text.placeholder='Title: Recipe name\nIngredients\n1 cup rice\nInstructions\nCook the rice.'}
  if(next==='photo'){
   /* S505: her AI can read the photo, also with Ask AI off in Settings (S510), like Import a list on Groceries; the text box and Review recipe come once there is something to put in them */
   /* S514: two steps. First the two choices; then only what belongs to the one picked, with 'Try another way' back to them */
   const intro=document.createElement('p'),choices=document.createElement('div'),again=document.createElement('button');intro.className='muted';choices.className='recipe-photo-choices';again.type='button';again.className='onboarding-link recipe-photo-again';again.textContent='Try another way';again.onclick=()=>show('photo');intro.textContent=aiTargetName()[0].toUpperCase()+aiTargetName().slice(1)+' is best at cookbook pages, screens and handwriting. Your phone can read flat, clear print.';body.append(intro);
   fields.text=field('Recipe text',document.createElement('textarea'));fields.text.rows=6;fields.text.parentElement.hidden=true;fields.text.addEventListener('input',()=>{if(photoAsked)setPhotoRecipePending(true,fields.text.value)});
   fields.photoStep=(words,ready)=>{intro.textContent=words;intro.hidden=!words;choices.hidden=true;again.hidden=false;fields.text.parentElement.hidden=!ready;actions.hidden=!ready};
   fields.photoFailed=message=>{show('photo');status.textContent=message;body.querySelector('p').hidden=true};
   fields.photoAsk=text=>{generation++;controller?.abort();review.disabled=false;status.textContent='';photoAsked=true;setPhotoRecipePending(true,text);fields.text.value=text;fields.text.placeholder='Paste the answer here';fields.photoStep(photoRecipeAskNote(),true)};
   {const ask=document.createElement('button');ask.type='button';ask.className='smallbtn recipe-photo-ask';ask.textContent='Ask '+aiTargetName()+' to read it';ask.onclick=async()=>{fields.photoAsk('');let note='';try{note=await sendAiRequest(PHOTO_RECIPE_REQUEST)}catch(_){note='Could not open '+aiTargetName()+'.'}if(note)aiToast(note)};choices.append(ask)}
   for(const [label,camera]of [['Read it on this phone',false]]/* v810 (S154): one photo button; the phone offers the camera */){const input=document.createElement('input');input.type='file';input.accept='image/*';if(camera)input.capture='environment';input.hidden=true;const button=document.createElement('button');button.type='button';button.className='smallbtn';button.textContent=label;button.onclick=()=>input.click();choices.append(button,input);input.onchange=()=>{selectedPhoto=input.files?.[0]||null;input.value='';if(selectedPhoto)readPhoto()}}again.hidden=true;body.append(choices,again);
  }
  if(next==='file'){hint('Supported exports: RecipeSage, Paprika, Mela, MyCookBook, Trello, CSV, JSON / JSON-LD, HTML and ZIP.');fields.file=field('Recipe file',document.createElement('input'));fields.file.type='file';fields.file.accept=RECIPE_FILE_ACCEPT}
  if(next==='trello'){fields.board=field('Trello board link',document.createElement('input'));fields.board.type='url';fields.board.placeholder='https://trello.com/b/…';hint('Public boards may be readable directly. For private or blocked boards, select Recipe file and use Trello’s JSON export.')}
 }
 async function readPhoto(){const current=++generation;controller?.abort();controller=new AbortController();review.disabled=true;if(photoAsked){photoAsked=false;setPhotoRecipePending(false)}fields.text.value='';fields.photoStep('',false);status.textContent='Reading photo…';let timer=0;try{if(await ingredientPhotoIsBlank(selectedPhoto))throw Error('No readable text found. Choose a clearer photo.');const reading=controller;timer=setTimeout(()=>{if(current!==generation)return;reading.abort();fields.photoFailed(photoUnreadableMessage())},90000);/* S505: it could stay on 'Reading photo…' for good */const text=await recognizeIngredientPhoto(selectedPhoto,controller.signal);if(current!==generation||!d.overlay.isConnected)return;if(!text.trim())throw Error(photoUnreadableMessage());fields.text.value=photoRecipeText(text);fields.photoStep('Some words may be wrong.'+(/^\? /m.test(fields.text.value)?' A ? is an amount your phone could not read.':''),true);status.textContent=''}catch(e){if(current===generation&&d.overlay.isConnected)fields.photoFailed(e.message)}finally{clearTimeout(timer);if(current===generation)review.disabled=false}}
 for(const [value,label]of [['website','Website link'],['photo','Photo'],['text','Paste text'],['file','Recipe file'],['trello','Trello board link']]){const row=document.createElement('label'),radio=document.createElement('input');radio.type='radio';radio.name='recipeImportMethod';radio.value=value;radio.checked=value===initial;radio.onchange=()=>{if(radio.checked)show(value)};row.append(radio,document.createTextNode(label));methods.append(row)}
 review.onclick=async()=>{
  const current=++generation;controller?.abort();controller=new AbortController();review.disabled=true;status.textContent='Reading recipe…';
  try{
   {const link=method==='text'||method==='photo'?fields.text?.value:method==='website'?fields.url?.value:'';if(hasSharedLink(link)){/* v1063 (O51): a recipe link from another Meal Rotation user */const item=await readSharedLink(link);if(current!==generation||!d.overlay.isConnected)return;d.navigate=true;d.close();await groupHistorySettled;await editorHistorySettled;showSharedRecipe(item);return}}
   let items=[],filename='import',websiteNotice='';
   if(method==='file'){const file=fields.file.files?.[0];if(!file)throw Error('Choose a recipe file.');items=await recipeImportReadFile(file);filename=file.name}
   else if(method==='trello'){let url;try{url=new URL(fields.board.value.trim())}catch(_){throw Error('Enter a complete Trello board URL.')};if(url.protocol!=='https:'||!['trello.com','www.trello.com'].includes(url.hostname)||!/^\/b\/[a-z0-9]{6,}/i.test(url.pathname))throw Error('Enter a link beginning with https://trello.com/b/');const response=await fetch('https://trello.com/b/'+encodeURIComponent(url.pathname.split('/')[2])+'.json',{credentials:'omit',signal:controller.signal});if(!response.ok)throw Error('Trello blocked access. Export the board as JSON and use Recipe file.');items=recipeImportItems(await response.json());filename='Trello board'}
   else if(method==='website'){
    // v432: the same progress pop-up (with X to cancel) as the Meal Groups + flow.
    fields.url.value=cleanRecipeLink(fields.url.value);const progress=showImportProgressDialog('Importing recipe from website…'),stop=()=>progress.abort();controller.signal.addEventListener('abort',stop,{once:true});let result;
    try{const ready=find&&fields.url.value.trim()===find.url?aiFindPages.get(find.url):null;result=ready?{lines:ready}:await Promise.race([importIngredientsFromWebsite(fields.url.value.trim(),progress.signal).then(lines=>({lines})),progress.cancelled])}
    finally{controller.signal.removeEventListener('abort',stop);progress.close()}
    if(result.cancelled){if(current===generation)status.textContent='';return}
    const lines=result.lines;const details=lines.recipeDetails||{};websiteNotice=websiteImportWarning(lines);items=[{...details,ingredients:lines.length?[...lines]:(details.ingredients||[]),name:details.name||find?.name||'Imported recipe',url:fields.url.value.trim()}]}
   else if(method==='photo'&&photoAsked){const text=fields.text.value.trim();if(!text)throw Error('Paste the answer first.');items=[photoRecipeFromAnswer(text)]}
   else if(method==='photo'&&photoRecipeFromText(fields.text.value.trim()))items=[photoRecipeFromText(fields.text.value.trim())];
   else{const text=fields.text.value.trim();if(!text)throw Error('Enter recipe text first.');const details=extractCompleteRecipe(text)||recipeTextSections(text);if(!details.ingredients?.length&&!details.instructions?.some(step=>step.type==='step'))details.notes=details.notes||text;items=[{...details,name:details.name||find?.name||text.split(/\r?\n/)[0].replace(/^Title:\s*/i,'').trim()||'Imported recipe',ingredients:details.ingredients||extractRecipeIngredients(text),...(find?{url:find.url}:{})}]}
   if(find)for(const item of items){item.importSourceId='ai-find:'+Date.now().toString(36)+Math.random().toString(36).slice(2,6);/* always the one-recipe review */item.aiTargetGroup=cats.includes(find.group)?find.group:'';if(!item.aiTargetGroup)item.clippedRecipe=true}
   if(current!==generation||!d.overlay.isConnected)return;if(!items.length)throw Error('No recipes were found. Check the selected source.');if(photoAsked){photoAsked=false;setPhotoRecipePending(false)}d.navigate=true;d.close();await groupHistorySettled;await editorHistorySettled;if(websiteNotice)await showAppMessage(websiteNotice);await reviewRecipeImportItems(items,filename,fromAdd);if(find&&editId!==null){aiFindReview=true;showAiFindRestrictions(items[0])}
  }catch(e){if(current===generation&&d.overlay.isConnected){status.textContent=e.message||'Import could not be read. No recipes changed.';if(find&&method==='website'){status.textContent=(/does not exist/.test(e.message)?'The website says this page doesn’t exist. The AI may have given a wrong link.':'This page couldn’t be read. Some websites don’t allow it, or the link may be wrong.')+' Nothing was added.';d.panel.querySelector('.ai-find-fallback')?.remove();findActions(true);review.textContent='Try again'}}}finally{if(current===generation)review.disabled=false}
 };
 if(only===true)d.overlay.classList.toggle('recipe-import-one',initial!=='photo');else d.panel.append(methods);
 d.layer.guard=()=>{if(photoAsked){photoAsked=false;setPhotoRecipePending(false)}};/* closing the window ends the wait for the AI */
 d.panel.append(body,status,actions);show(initial);if(photoWait&&initial==='photo')fields.photoAsk(String(photoWait.text||''));if(find){fields.url.value=find.url;review.click()}
}

// Ask AI (2026-11-19, copy-and-paste version): builds a request from Family tastes, favorites and Regulars,
// opens Claude or copies it, then reads the pasted answer through the normal import review (Off menu).
const FAMILY_TASTES_KEY='mealRotationFamilyTastesV1';
let familyTastes=(()=>{try{const v=JSON.parse(localStorage.getItem(FAMILY_TASTES_KEY)||'null'),text=k=>typeof v?.[k]==='string'?v[k]:'';const links={};if(v&&typeof v.links==='object'&&v.links&&!Array.isArray(v.links))for(const [k,x] of Object.entries(v.links))if(typeof x==='string')links[k]=x;return {likes:text('likes'),restrictions:text('restrictions'),claudeLink:text('claudeLink'),links}}catch(e){return {likes:'',restrictions:'',claudeLink:'',links:{}}}})();
function saveFamilyTastes(next=familyTastes){const links={};for(const [k,x] of Object.entries(next.links||{}))if(typeof x==='string'&&x.trim())links[k]=x;familyTastes={likes:String(next.likes||''),restrictions:String(next.restrictions||''),claudeLink:String(next.claudeLink||''),links};try{if(familyTastes.likes.trim()||familyTastes.restrictions.trim()||familyTastes.claudeLink.trim()||Object.keys(links).length)localStorage.setItem(FAMILY_TASTES_KEY,JSON.stringify(familyTastes));else localStorage.removeItem(FAMILY_TASTES_KEY)}catch(e){}}
const AI_RESTRICTION_WORDS={
 dairy:{words:['milk','butter','cream','cheese','yogurt','yoghurt','ghee','whey','casein','buttermilk','parmesan','mozzarella','cheddar','ricotta','feta','half-and-half','creme fraiche','crème fraîche','lactose'],ok:['coconut milk','coconut cream','oat milk','almond milk','soy milk','rice milk','cashew milk','peanut butter','almond butter','cashew butter','sunflower butter','nut butter','apple butter','vegan butter','dairy-free','dairy free','non-dairy','cream of tartar','butternut','butter lettuce','butter beans','coconut yogurt']},
 soy:{words:['soy','soya','tamari','miso','hoisin','oyster sauce','edamame','tofu','tempeh','shoyu','teriyaki','ponzu','black bean sauce','doubanjiang','gochujang','kecap manis','natto'],ok:['soy-free','soy free','coconut aminos']},
 gluten:{words:['flour','wheat','bread','breadcrumbs','panko','pasta','spaghetti','barley','rye','couscous','seitan','beer','soy sauce','hoisin','udon','ramen','orzo','croutons','tortilla'],ok:['gluten-free','gluten free','rice flour','almond flour','coconut flour','tapioca flour','cassava flour','corn tortilla','rice noodles','rice paper','cornstarch','corn starch','buckwheat']},
 nuts:{words:['peanut','peanuts','almond','almonds','cashew','cashews','walnut','walnuts','pecan','pecans','pistachio','pistachios','hazelnut','hazelnuts','macadamia','pine nut','pine nuts','nut butter'],ok:['nut-free','nut free','coconut','nutmeg','water chestnut','butternut']},
 eggs:{words:['egg','eggs','yolk','yolks','mayonnaise','mayo','meringue'],ok:['eggplant','egg-free','egg free','vegan mayo']},
 shellfish:{words:['shrimp','prawn','prawns','crab','lobster','scallop','scallops','clam','clams','mussel','mussels','oyster','oysters','crawfish','crayfish','oyster sauce'],ok:[]},
 pork:{words:['pork','bacon','ham','prosciutto','pancetta','lard','chorizo','salami','pepperoni','guanciale'],ok:['hamburger']}
};
function familyRestrictionRules(text=familyTastes.restrictions){
 const rules=[],seen=new Set();
 for(let part of String(text||'').toLowerCase().split(/[,;\n]|\band\b|\bor\b/)){part=part.replace(/\b(?:no|without|avoid|free|allergic|allergy|to|of|any)\b/g,' ').replace(/-free\b/g,' ').replace(/[.!]/g,' ').replace(/\s+/g,' ').trim();if(!part)continue;
  const key=/dairy|lactose|milk/.test(part)?'dairy':/\bsoy/.test(part)?'soy':/gluten|wheat|celiac/.test(part)?'gluten':/\bnut|peanut/.test(part)?'nuts':/\beggs?\b/.test(part)?'eggs':/shellfish|shrimp/.test(part)?'shellfish':/\bpork\b/.test(part)?'pork':null;
  const id=key||part;if(seen.has(id))continue;seen.add(id);rules.push(key?{label:key==='nuts'?'nuts':key,...AI_RESTRICTION_WORDS[key]}:{label:part,words:[part],ok:[]});
 }return rules;
}
function restrictionConflicts(lines,rules=familyRestrictionRules()){
 const found=[];const escape=w=>w.replace(/[.*+?^${}()|[\]\\]/g,'\\$&');
 for(const raw of lines||[]){const line=String(typeof raw==='string'?raw:raw?.text||'');let text=' '+line.toLowerCase()+' ';
  for(const rule of rules){let t=text;for(const ok of rule.ok)t=t.split(ok).join(' ');if(rule.words.some(w=>new RegExp('(^|[^a-z])'+escape(w)+'(?:e?s)?(?![a-z])').test(t))){found.push({line:line.trim(),label:rule.label});break}}
 }return found;
}
function recipeMainIngredients(meal,limit=8){
 const lines=(meal.ingredients||[]).map(i=>String(typeof i==='string'?i:i?.text||'')).filter(l=>l.trim()&&!/^[A-Z\s&]+:?$/.test(l.trim()));
 return lines.slice(0,limit).map(l=>l.replace(/\([^)]*\)/g,'').replace(/^[\d\s\/½⅓⅔¼¾⅛.,-]+/,'').replace(/^(?:cups?|tbsp|tablespoons?|tsp|teaspoons?|lbs?|pounds?|oz|ounces?|g|grams?|kg|ml|cloves?|cans?|large|medium|small|bunch)\b\.?\s*/i,'').replace(/^of\s+/i,'').split(',')[0].trim()).filter(Boolean);
}
// Ask AI page (2026-11-19): one request builder for every job. The profile (tastes, restrictions,
// favorites, Regulars) goes with ideas and recipe jobs; recipes from the app are sent as plain text.
function aiProfileLines(options={}){
 const seen=new Set(),unique=list=>list.filter(m=>{const k=String(m.name||'').trim().toLowerCase();if(!k||seen.has(k))return false;seen.add(k);return true});
 const usable=meals.filter(m=>!m._scheduledEditorDraft&&!m.temporaryMeal&&m.name);
 const favorites=unique([...usable.filter(recipeIsFavorite),...usable.filter(recipeIsLoved)]/* hearts first: only 20 are sent */).slice(0,20),regulars=unique(usable.filter(m=>recipeStatus(m)==='rotation')).slice(0,60),out=[];
 if(familyTastes.likes.trim())out.push('Our tastes: '+familyTastes.likes.trim());
 if(familyTastes.restrictions.trim())out.push(options.web?'Our restrictions: '+familyTastes.restrictions.trim()+'. Check each recipe\'s ingredients, including hidden sources in sauces, broths and seasonings. Only pick recipes that already follow them or need one easy swap, and name that swap in the About line.':options.strict?'Our restrictions: '+familyTastes.restrictions.trim()+'. Follow them silently, including hidden sources in sauces, broths and seasonings. Don\'t remind me of them or mention them in your replies, and don\'t label ingredient lines with them. Speak up only if a recipe truly can\'t follow them.':'Our usual restrictions: '+familyTastes.restrictions.trim()+'. Follow them silently, including hidden sources in sauces, broths and seasonings. Don\'t remind me of them or mention them in your replies, and don\'t label ingredient lines with them. But if my request asks for something that conflicts with them, don\'t assume: first ask me whether to keep it as asked (I may be cooking for someone else) or use substitutes.');
 if(favorites.length){out.push('','Our family favorites, the meals we love most (main ingredients in parentheses):');for(const m of favorites){const main=recipeMainIngredients(m);out.push('- '+m.name+(main.length?' ('+main.join(', ')+')':''))}}
 {const tried=typeof howWasItAiLines==='function'?howWasItAiLines():[];if(tried.length)out.push('','How new recipes we tried went (use this to judge new ideas):',...tried)}{const disliked=(typeof recipeDislikes==='function'?recipeDislikes():[]).slice(0,30);if(disliked.length)out.push('','Meals we tried and didn\'t like (don\'t suggest these or close variations):',...disliked.map(item=>'- '+item.name+(item.note?' ('+item.note+')':'')))}if(regulars.length&&!options.noRegulars)out.push('','Other meals we already cook'+(options.avoidRepeats?' (for style only; please don\'t suggest these)':'')+': '+regulars.map(m=>m.name).join('; '));
 return out;
}
// S411 (her ask 2026-12-30): food that is always at home = the items turned off in the Master grocery list, most used first. What's in my fridge sends them along.
// The kitchen's own water, ice and pan juices are left out, and names for the same thing (Pepper, Ground pepper) are sent once.
const AI_ON_HAND_NOT_FOOD=/\b(?:water|ice|ice cubes)$|\b(?:drippings|juices from|reserved|pan juices)\b/,AI_ON_HAND_SAME=/\b(?:ground|dried|dry|dehydrated|whole|cracked|crushed|pure|fine|finely|plain|raw|good quality|of choice|extract|flakes|mature|active|ripe|fed|unfed|and bubbly|discard|filtered|non stick|soft|softened|salted|unsalted|mild|cooking)\b/g;
function aiOnHandSame(name){const low=String(name||'').toLowerCase().trim();return low.replace(/\bcorn starch\b/,'cornstarch').replace(AI_ON_HAND_SAME,' ').replace(/\s+/g,' ').trim()||low}
/* gone: lines of what she is out of (S412); those items, under any name, are not at home */
function aiOnHandItems(gone=[]){
 const store=readIngredientMaster();if(!store)return [];const goneKeys=new Set(gone.flatMap(line=>ingredientMasterKeys(line,store))),seen=new Set([...goneKeys].flatMap(key=>[aiOnHandSame(key),aiOnHandSame(ingredientMasterItemName(store,key))])),out=[];
 const items=[...ingredientMasterScan()].filter(([key])=>store.items[key]&&store.items[key].on!==true&&!goneKeys.has(key)).map(([key,found])=>({name:ingredientMasterItemName(store,key),count:found.recipes.size})).sort((a,b)=>b.count-a.count||a.name.localeCompare(b.name));
 for(const {name}of items){const low=name.toLowerCase().trim();if(!low||AI_ON_HAND_NOT_FOOD.test(low)&&low!=='coconut water')continue;const same=aiOnHandSame(low);if(seen.has(same))continue;seen.add(same);out.push(low)}
 return out;
}
function aiAtHomeLines(home){return home.length?['','What I have at home, besides the other ingredients in this recipe: '+home.join(', ')+'.']:[]}
function aiOnHandLines(home){return home.length?['','Always at home, so use any of these freely (no need to use them all): '+home.join(', ')+'.']:[]}
const AI_RECIPE_FORMAT=['Title: Recipe name','Description: One or two sentences about the dish.','Prep time: 15 minutes','Cook time: 30 minutes','Servings: 4','Ingredients','1 lb chicken thighs [2]','3 cloves garlic, minced [3, 5]','...','Instructions','1. First step.','...','Notes','Any tips (optional), plus any brand notes marked with *.'];
const AI_TAG_RULE='Important: end EVERY ingredient line with the number(s) of the instruction steps that use it, in square brackets, like [2] or [3, 5]. Section labels (like "For the sauce:") get no brackets. Keep ingredient lines clean: no restriction labels (like "soy-free") and no brand names. If a specific brand matters for a restricted ingredient, put it in Notes, one per line, like "* Worcestershire: US Lea & Perrins is soy-free", and add a * right after that ingredient on its line, before the brackets, like "1 tsp Worcestershire* [3]". Only add a * when you wrote a note for it.';
function aiRecipeText(meal){
 const lines=['Recipe: '+(meal.name||'Untitled'),'Ingredients:'];for(const l of meal.ingredients||[]){const t=String(typeof l==='string'?l:l?.text||'').trim();if(t)lines.push(t)}
 const steps=(meal.instructions||[]).map(x=>typeof x==='string'?{type:'step',text:x}:x).filter(x=>x&&String(x.text||'').trim());if(steps.length){lines.push('Instructions:');let n=0;for(const x of steps)lines.push(x.type==='section'?String(x.text):(++n)+'. '+x.text)}
 return lines.join('\n');
}
/* S331: websites that refused this device. Only real imports here teach it (v1073 started with ten sites tried from another computer; Allrecipes works on her phone).
   A site is left out for 30 days, or until any import from it works. */
const UNREADABLE_SITES_KEY='mealRotationUnreadableSitesV2';
function readUnreadableSites(){try{const v=JSON.parse(localStorage.getItem(UNREADABLE_SITES_KEY)||'{}'),since=Date.now()-30*864e5;return Object.fromEntries(Object.entries(v&&typeof v==='object'&&!Array.isArray(v)?v:{}).filter(([host,at])=>/^[a-z0-9.-]+$/.test(host)&&Number(at)>since))}catch(e){return {}}}
function unreadableSites(){return Object.keys(readUnreadableSites())}
function noteSiteReadable(url,ok){try{const host=new URL(url).hostname.replace(/^www\./,'').toLowerCase(),sites=readUnreadableSites();if(ok&&!sites[host])return;if(ok)delete sites[host];else sites[host]=Date.now();const keep=Object.entries(sites).sort((a,b)=>b[1]-a[1]).slice(0,30);if(keep.length)localStorage.setItem(UNREADABLE_SITES_KEY,JSON.stringify(Object.fromEntries(keep)));else localStorage.removeItem(UNREADABLE_SITES_KEY)}catch(e){}}
/* every way of reading the page got an answer, and it was no: not a time-out, a busy reader or no connection */
function siteRefused(reasons){const no=r=>/^error 4(?:01|02|03|51)$/.test(r);return (reasons||[]).some(no)&&reasons.every(r=>no(r)||r==='no recipe found')}
/* the average rating a page gives for its recipe, out of 5: {value,count} or null */
function pageRecipeRating(raw){
 const read=r=>{const best=Number(r?.bestRating)||5,value=parseFloat(String(r?.ratingValue??'').replace(',','.'))*5/best,count=parseInt(String(r?.ratingCount??r?.reviewCount??'').replace(/\D/g,''),10)||0;return value>0&&value<=5?{value,count}:null};let found=null;
 const walk=(v,depth=0)=>{if(found||!v||typeof v!=='object'||depth>12)return;if(!Array.isArray(v)&&/recipe/i.test(String(v['@type']||''))&&v.aggregateRating)found=read([].concat(v.aggregateRating)[0]);for(const x of Object.values(v))walk(x,depth+1)};
 if(/<\w/.test(raw)){const doc=new DOMParser().parseFromString(raw,'text/html');doc.querySelectorAll('script[type="application/ld+json"]').forEach(n=>{try{walk(JSON.parse(n.textContent))}catch(e){}})}
 if(!found&&!/<(?:html|body)\b/i.test(raw.slice(0,20000))){const m=raw.match(/\b([1-5](?:\.\d+)?)\s*(?:stars?\s*)?(?:from|out of 5(?: stars)?,?(?: from)?)\s*\(?([\d,]+)\s*(?:votes?|ratings?|reviews?)/i);if(m)found=read({ratingValue:m[1],ratingCount:m[2]})}
 return found;
}
// S311 (v1032): the same four new-recipe jobs, but the AI looks for real recipes on websites and sends back names and links.
function aiIdeaHistoryLines(){const state=aiSuggestState(),past=[...state.suggested,...state.queue.map(x=>x.name),...(state.current?[state.current.name]:[])].filter(Boolean).slice(-80),out=[];if(past.length)out.push('','Already suggested to us (don\'t repeat these or close variations): '+past.join('; '));if(state.rejected.length)out.push('','We said "not for us" to these, so avoid anything close to them: '+state.rejected.slice(-60).join('; '));return out}
function buildAiWebRequest(job,data={}){
 const out=[],input=String(data.input||'').trim(),groups=(data.groups||[]).filter(g=>g&&g.name),n=job==='suggest'?groups.length||Number(data.count)||10:5,home=job==='fridge'?aiOnHandItems():[];
 if(job==='fridge')out.push('Search the web for up to 5 real dinner recipes that mainly use what I have'+(home.length?'.':' (pantry staples are fine).'),'','What I have: '+input,...aiOnHandLines(home));
 else if(job==='write')out.push('Search the web for up to 5 real recipes for my family that fit this: '+input);
 else if(job==='group'){const have=(data.examples||[]).filter(Boolean);out.push('Search the web for up to 5 real recipes for my "'+String(data.group||'').trim()+'" meal group for my family to try. Make them varied.');if(have.length)out.push('','Recipes I already have in this group (don\'t repeat them or close variations): '+have.join('; '))}
 else out.push(...(groups.length?['Search the web for ONE real recipe for EACH of my meal groups below (up to '+n+' in all, in this order) for my family to try over the next few months:',...groups.map(g=>'- '+g.name+(g.examples?' (like '+g.examples+')':''))]:['Search the web for up to '+n+' real dinner recipes for my family to try over the next few months. Make them varied (different proteins, cuisines and cooking methods).']));
 out.push('',...aiProfileLines({avoidRepeats:true,web:true}));if(job==='suggest')out.push(...aiIdeaHistoryLines());
 out.push('','Rules for the links:','- Use web search now. Only list recipes whose own page you found in this search.','- Give the full address of the recipe\'s own page, copied exactly. Never guess a link or write one from memory. No search results, home pages, videos or lists of many recipes.','- Leave out any recipe you can\'t give a working link for. Fewer recipes is fine.','- Prefer pages that show the whole recipe without signing in or paying.','- Only recipes whose own page shows an average rating of 4.5 out of 5 stars or more. Leave out a recipe with a lower rating, or with no rating you can see. Never guess a rating.',...(unreadableSites().length?['- My app can\'t read these websites, so don\'t use them: '+unreadableSites().join(', ')+'.']:[]),...(home.length?['- Choose recipes that need little or nothing beyond what I have and what is always at home. In the About line, name anything I would still have to buy.']:[]),'- If you can\'t search the web, say so and list nothing.','','Do NOT write out the recipes. Answer in exactly this format for each one, with nothing before or after, and write each link out as plain text:','','Title: Recipe name as written on the page',...(groups.length?['Group: the group name exactly as written above']:[]),'About: One or two sentences on the dish and why it suits us.','Rating: the average and the number of ratings on the page, like 4.8 (212 ratings)','Link: https://...');
 return out.join('\n');
}
function buildAiJobRequest(job,data={}){
 if(data.web&&['fridge','write','group','suggest'].includes(job))return buildAiWebRequest(job,data);
 const out=[],source=data.recipe?aiRecipeText(data.recipe):String(data.source||'').trim(),format=()=>out.push('',...AI_RECIPE_FORMAT);
 if(job==='fridge'){const home=aiOnHandItems();out.push('Help me plan a dinner for my family using what I have.','','What I have: '+String(data.input||'').trim(),...aiOnHandLines(home),'',...aiProfileLines({avoidRepeats:true}),'','This is a two-step conversation.','','Step 1 (your reply now): suggest 3 different meals that mainly use what I have'+(home.length?', plus anything that is always at home. Choose meals that need little or nothing else':' (pantry staples are fine)')+'. For each, give only a number, the name and one line on why it fits us'+(home.length?', and name anything I would still have to buy':'')+'. Then stop and ask which ones I want. Do NOT write any full recipe yet.','','Step 2 (after I answer with a number, several numbers, or "all"): write each recipe I chose in exactly the format below, one after another, with nothing before or after. '+AI_TAG_RULE);format()}
 else if(job==='write'){out.push('I\'d like a recipe for my family: '+String(data.input||'').trim(),'',...aiProfileLines({avoidRepeats:true}),'','This is a two-step conversation.','','Step 1 (your reply now): suggest 3 different recipes that fit what I asked. For each, give only a number, the name and one line on why it fits us. Then stop and ask which ones I want. Do NOT write any full recipe yet.','','Step 2 (after I answer with a number, several numbers, or "all"): write each recipe I chose in exactly the format below, one after another, with nothing before or after. '+AI_TAG_RULE);format()}
 else if(job==='convert'){out.push('Convert this recipe so it follows our restrictions and suits our tastes. Keep it as close to the original as you can.'+(String(data.extra||'').trim()?' Also: '+String(data.extra).trim():''),'',source,'',...aiProfileLines({strict:true,noRegulars:true}),'','First list what you changed in a few short lines. Then give the full converted recipe in exactly this format. '+AI_TAG_RULE);format()}
 else if(job==='ask'){/* v700 (S2): a free-text question about one recipe; the answer is read in the AI app, same follow-up choices as Would my family like it? */out.push('I have a question about this recipe. Please answer it plainly in a few sentences, using the recipe and our family details below.','','My question: '+String(data.question||'').trim(),'',source,'',...aiProfileLines({strict:true}),'','Do NOT write out a full recipe unless I ask. If your answer suggests changing the recipe, end by asking: "Would you like me to tweak your '+(data.recipe?.name||'this')+' recipe?" Only if I answer yes, give the tweaked recipe in exactly this format so I can save it. '+AI_TAG_RULE);format()}
 else if(job==='like'){out.push('Would my family like this recipe? Give your honest opinion in a few sentences, based on our tastes, restrictions and favorites below. If tweaks would make it a better fit, say briefly what they are.','',source,'',...aiProfileLines({strict:true}),'','Do NOT write out a recipe yet. End your answer by asking: "Would you like me to tweak your '+(data.recipe?.name||'this')+' recipe?" Only if I answer yes, give the tweaked recipe in exactly this format so I can save it. '+AI_TAG_RULE);format()}
 else if(job==='compare'){/* v943: from Tidy up recipes > Possible duplicates; the answer is read in the AI app */const list=data.recipes||[];out.push('I have '+list.length+' similar recipes. Which one would my family like best? Judge by our tastes, restrictions, favorites and what we already cook, all below.','',...list.flatMap((m,i)=>['Option '+(i+1)+(recipeIsLoved(m)?' (a favorite of ours)':'')+(typeof lastCookedLabel==='function'&&lastCookedLabel(m)?' ('+lastCookedLabel(m).toLowerCase()+')':''),aiRecipeText(m),'']),...aiProfileLines({strict:true}),'','Start with your pick, by name, and one short reason. Then say in a sentence or two how the recipes really differ. If they are different enough to keep both, say so. Do NOT write out a recipe.')}
 else if(job==='regroup'){const groups=data.groups||[],recipes=data.recipes||[],keep=(data.keep||[]).filter(Boolean),wanted=(data.wanted||[]).filter(Boolean);out.push('Help me rethink how my recipes are grouped. I plan dinners with a weekly rotation: each day of the week (7 days) is assigned one or more meal groups, and the app picks the next recipe from that group. I have too many groups to rotate through in 7 days, so I would like a simpler set of groups.','','My current groups (days they are assigned to, number of recipes):',...groups.map(g=>'- '+g.name+(g.days?' ('+g.days+')':'')+' - '+g.count+' recipes'),'','All my recipes, by current group:',...(()=>{const by=new Map();for(const r of recipes){const g=r.group||'Unassigned';if(!by.has(g))by.set(g,[]);by.get(g).push(r.name)}return [...by].map(([g,names])=>g+': '+names.join('; '))})(),'',...aiProfileLines({}),'',...(keep.length?['Keep these groups exactly as they are (same name, same recipes) and build the rest of each plan around them: '+keep.join(', ')+'.','']:[]),...(wanted.length?['I also want these NEW groups in every plan; fill them with my recipes that fit: '+wanted.join(', ')+'.','']:[]),'Suggest 3 DIFFERENT ways to regroup them (for example by cooking style, by main ingredient, by effort). In each plan, give about 5 to 8 weekly groups that can share 7 days, plus a few other groups for things that are not dinners (sides, breakfast, desserts, drinks...). Use exactly this format, one line per group, with nothing before or after:','Plan 1: short title','Idea: one sentence on how this plan works','Weekly: Group name | what goes in it | 3 or 4 example recipe names from my list, separated by commas','Other: Group name | what goes in it | 3 or 4 example recipe names','(then Plan 2 and Plan 3 the same way)')}
 else if(job==='groups'){out.push('Sort my unassigned recipes into my meal groups.','','My meal groups:',...(data.groups||[]).map(g=>'- '+g),'','Recipes to sort:',...(data.names||[]).map(n=>'- '+n),'','Reply with one line per recipe, in exactly this form, and nothing else:','Recipe name => Group name','Copy each recipe name and group name exactly as written above. If no group fits a recipe, write: Recipe name => none')}
 else if(job==='fill'){const r=data.recipe||{},have=(Array.isArray(r.ingredients)?r.ingredients:[]).map(x=>String(typeof x==='string'?x:x?.name||x?.text||'').trim()).filter(Boolean);out.push('Write the full recipe for "'+(r.name||'this dish')+'" for my family.'+(have.length?' I already have these ingredients listed for it; keep them, fill in any missing amounts, and add whatever else it needs:':''),...(have.length?['',...have.map(x=>'- '+x)]:[]),'',...aiProfileLines({strict:true}),'','Keep the title exactly as "'+(r.name||'')+'". Give the recipe in exactly this format, with nothing before or after. '+AI_TAG_RULE);format()}
 else if(job==='scale'){const x=String(data.multiplier||1).replace(/\.0+$/,'');out.push('Rewrite this recipe to make '+x+' times the amount.','','Change only the ingredient amounts. Use kitchen-friendly measures (for example round to the nearest 1/4 tsp, 1/2 tbsp, or 1/4 or 1/3 cup; 3 tsp becomes 1 tbsp; 4 tbsp becomes 1/4 cup). Keep lines like "to taste" or "a pinch" sensible. Keep each ingredient\'s wording, and keep the title, times and steps word for word. Update the servings if the recipe lists them.','',source,'','Give the full recipe in exactly this format, with nothing before or after. '+AI_TAG_RULE);format()}
 else if(job==='suggest'){
  // v438: a batch of recipe ideas for the suggestion queue (shown one at a time on the Ask AI page).
  const byGroup=(data.groups||[]).filter(g=>g&&g.name),n=byGroup.length||Number(data.count)||10;
  out.push(...(byGroup.length?['Suggest ONE new dinner recipe for EACH of my meal groups below ('+n+' recipes in all, in this order) for my family to try over the next few months:',...byGroup.map(g=>'- '+g.name+(g.examples?' (like '+g.examples+')':''))]:['Suggest '+n+' new dinner recipes for my family to try over the next few months.']),'',...aiProfileLines({avoidRepeats:true}));
  out.push(...aiIdeaHistoryLines());
  out.push('','Make them varied (different proteins, cuisines and cooking methods) and realistic for a weeknight unless they are clearly a weekend project. Write ALL '+n+' recipes in exactly the format below, one after another, with nothing before or after. Right under each Title line add '+(byGroup.length?'one line starting "Group: " with the group name exactly as written above, then ':'')+'one line starting "Why: " that says in a few words why it suits us. '+AI_TAG_RULE);format()}
 else if(job==='group'){const g=String(data.group||'').trim(),have=(data.examples||[]).filter(Boolean);out.push('I\'d like new dinner recipes for my "'+g+'" meal group for my family to try.',...(have.length?['','Recipes I already have in this group (don\'t repeat them or close variations): '+have.join('; ')]:[]),'',...aiProfileLines({avoidRepeats:true}),'','This is a two-step conversation.','','Step 1 (your reply now): suggest 3 different recipes that fit this group, varied (different proteins and cooking methods) and realistic for a weeknight unless they are clearly a weekend project. For each, give only a number, the name and one line on why it fits us. Then stop and ask which ones I want. Do NOT write any full recipe yet.','','Step 2 (after I answer with a number, several numbers, or "all"): write each recipe I chose in exactly the format below, one after another, with nothing before or after. '+AI_TAG_RULE);format()}
 else if(job==='out'){/* S412: at-home food first; the least used names are dropped when the request would get too long for the AI's link (sendAiRequest: 6000) */const home=aiOnHandItems(data.gone||[String(data.missing||'')]);const base=[];{const several=/ and /.test(String(data.missing||''));base.push('I\'m cooking this right now and I\'m out of '+String(data.missing||'an ingredient').trim()+'. What\'s the best substitute'+(several?' for each':'')+(home.length?' from what I have at home (listed at the end)':' I\'m likely to have at home')+', and how much should I use? '+(home.length?'If nothing on the list works well, say so and name the best one to buy. ':'')+'Keep it short.','',source)}if(familyTastes.restrictions.trim())base.push('','Our restrictions: '+familyTastes.restrictions.trim()+'.');const fits=()=>encodeURIComponent([...base,...aiAtHomeLines(home)].join('\n')).length<=5900;if(encodeURIComponent(base.join('\n')).length<=5000)while(home.length>20&&!fits())home.pop();out.push(...base,...aiAtHomeLines(home))}
 return out.join('\n');
}
function buildAskAiRequest(mode,input){return buildAiJobRequest(mode==='fridge'?'fridge':'write',{input})}
function askAiDurationMinutes(text){const t=String(text||'').toLowerCase();let total=0,found=false;const h=t.match(/(\d+(?:\.\d+)?)\s*(?:h|hr|hrs|hour|hours)\b/),m=t.match(/(\d+)\s*(?:m|min|mins|minute|minutes)\b/);if(h){total+=Math.round(parseFloat(h[1])*60);found=true}if(m){total+=parseInt(m[1],10);found=true}if(!found){const n=t.match(/^\s*(\d+)\s*$/);if(n){total=parseInt(n[1],10);found=true}}return found&&total>0?total:null}
// S200 (v837, her request 2026-12-18): the AI's short description of the dish (an explicit Description line, or the
// sentences it writes between the Title and the Ingredients) goes at the top of the recipe's Notes.
function aiAnswerDescription(text){
 const lines=String(text||'').split('\n'),clean=l=>l.trim().replace(/^#{1,6}\s*/,'').replace(/\*\*/g,'').replace(/^[*_]+(?=\S)|(?<=\S)[*_]+$/g,'').trim();
 const start=lines.findIndex(l=>/^title\s*:/i.test(clean(l)));if(start<0)return '';
 const out=[];
 for(const raw of lines.slice(start+1)){const line=clean(raw);if(!line)continue;
  if(/^(?:ingredients|instructions|directions|method|steps|notes)\s*:?$/i.test(line)||/^(?:[-*•▢☐□]|\d+[.)]?)\s/.test(raw.trim()))break;
  const labelled=line.match(/^(?:description|about(?: this dish)?|summary)\s*:\s*(.*)$/i);if(labelled){if(labelled[1].trim())out.push(labelled[1].trim());continue}
  if(/^[\w ()]{1,25}:(?:\s|$)/.test(line))continue;/* Prep time:, Servings:, Group:, Why: ... */
  out.push(line)}
 return normalizeRecipeText(out.join(' '));
}
function askAiItemFromAnswer(answer){
 let text=String(answer||'').replace(/\r/g,'').replace(/^```[a-z]*\n?|```$/gm,'').trim();const start=text.search(/^\s*(?:\*\*)?Title:/im);if(start>0)text=text.slice(start);
 text=text.replace(/(?:\n[ \t]*(?:enjoy|hope (?:this|that|you)|let me know|feel free|happy cooking|bon app|i can also|would you like|want me to)[^\n]*)+\s*$/i,'').trim();
 if(!text)throw Error('Paste the AI\'s answer first.');
 const details=extractCompleteRecipe(text)||recipeTextSections(text);if(!details.ingredients?.length&&!details.instructions?.some(step=>step.type==='step'))details.notes=details.notes||text;
 const field=name=>(text.match(new RegExp('^\\s*(?:\\*\\*)?'+name+'(?:\\*\\*)?\\s*:\\s*(?:\\*\\*)?\\s*(.+)$','im'))||[])[1]||'';
 // The requested format has an "Ingredients" heading; read that block directly (generic extraction can take steps).
 const block=[],stepTags={},lines=text.split('\n');let inside=false;for(const line of lines){const head=line.trim().replace(/^#{1,6}\s*/,'').replace(/\*\*/g,'').replace(/:$/,'').trim();if(/^ingredients$/i.test(head)){inside=true;continue}if(inside&&/^(?:instructions|directions|method|steps|notes)$/i.test(head))break;if(inside&&line.trim()){const clean=line.trim().replace(/^(?:[-*•]|\d+[.)])\s+/,''),tag=clean.match(/\s*\[\s*(?:steps?\s*)?(\d+(?:\s*(?:,|&|and)\s*\d+)*)\s*\]\s*$/i),text=tag?clean.slice(0,tag.index).trim():clean;block.push(text);if(tag)stepTags[ingredientLine(text)]=tag[1].split(/\s*(?:,|&|and)\s*/).map(Number)}}
 const item={...details,name:(details.name||field('Title')||text.split('\n')[0]).replace(/\*\*/g,'').replace(/^["“”‘’'\s]+|["“”‘’'\s]+$/g,'').trim()||'AI recipe',ingredients:block.length?block:details.ingredients?.length?details.ingredients:extractRecipeIngredients(text)};
 const prep=askAiDurationMinutes(field('Prep time')),cook=askAiDurationMinutes(field('Cook time'));if(prep&&!item.prep)item.prep=prep;if(cook&&!item.cook)item.cook=cook;if(Object.keys(stepTags).length)item.aiStepTags=stepTags;
 {const description=aiAnswerDescription(text),rest=String(item.notes||'').trim();if(description&&!rest.includes(description)){item.notes=rest?description+'\n\n'+rest:description;item.aiDescription=description}}
 // Its own identity, so a repeat paste always opens the single-recipe review (not the bulk file importer).
 item.importSourceId='ask-ai:'+Date.now().toString(36)+Math.random().toString(36).slice(2,6);
 if(!item.ingredients?.length)throw Error('No ingredients were found. Paste the full recipe (Title, Ingredients, Instructions).');
 return item;
}
// Ask AI step tags -> saved step links (same as links set with the step chips). Every step gets an entry so
// the tags fully decide; untagged recipes keep automatic matching. Called by the import review.
function askAiStepLinks(record,tags){
 const items=recipeAssociationItems(record),byLine=new Map(items.ingredients.map(i=>[ingredientLine(i.text),i.token])),steps=items.steps,links=steps.map(s=>({step:s.token,ingredients:[]}));
 for(const [line,numbers]of Object.entries(tags||{})){const token=byLine.get(line);if(!token)continue;for(const n of numbers)if(links[n-1]&&!links[n-1].ingredients.includes(token))links[n-1].ingredients.push(token)}
 return links.some(l=>l.ingredients.length)?validRecipeIngredientLinks(record,links):undefined;
}
async function copyAskAiText(text){try{await navigator.clipboard.writeText(text);return true}catch(e){const area=document.createElement('textarea');area.value=text;area.style.cssText='position:fixed;opacity:0;top:0;left:0';document.body.append(area);area.select();let ok=false;try{ok=document.execCommand('copy')}catch(_){}area.remove();return ok}}
/* S292 (v998): the copy link icon, her ask 2026-12-25: one tap copies this app's own link, to give to someone. Only for her: off until the
   version number at the top right is tapped seven times quickly (the same again turns it off); nothing in the app mentions it. One key,
   shared by Meal Rotation, Task Planner, Today and their test versions, so turning it on in one does it for all of them on that phone. No
   mealRotation prefix on purpose: never in a backup, and Erase everything and Reset Test App leave it. Task Planner's copy: js/copylink.js. */
const COPY_LINK_KEY='ownerCopyLinkV1';
function copyLinkOn(){try{return window.localStorage.getItem(COPY_LINK_KEY)==='on'}catch(_){return false}}
function appLink(){return new URL(/meal-rotation-test\.html$/.test(window.location.pathname)?'./meal-rotation-test.html':'./index.html',window.location.origin+window.location.pathname).href}
function syncCopyLink(version=document.querySelector('.tab-actions .app-version')){/* the top bar passes its own while it is being built */
 const old=version?.parentNode.querySelector('#copyLink');
 if(!copyLinkOn()){old?.remove();return}if(old||!version)return;
 const b=document.createElement('button');b.type='button';b.id='copyLink';b.className='iconbtn';b.title='Copy app link';b.setAttribute('aria-label','Copy app link');
 b.innerHTML='<svg viewBox="0 0 24 24" aria-hidden="true" stroke-linecap="round" stroke-linejoin="round"><path d="M10 13a5 5 0 0 0 7.1 0l3-3a5 5 0 0 0-7.1-7.1l-1.7 1.7"/><path d="M14 11a5 5 0 0 0-7.1 0l-3 3a5 5 0 0 0 7.1 7.1l1.7-1.7"/></svg>';
 b.onclick=async()=>aiToast(await copyAskAiText(appLink())?'Link copied':'Could not copy the link.');version.before(b);
}
{let taps=0,last=0;document.addEventListener('click',event=>{
 if(!event.target.closest?.('.tab-actions .app-version')){taps=0;return}
 taps=event.timeStamp-last>800?1:taps+1;last=event.timeStamp;if(taps<7)return;
 taps=0;const on=!copyLinkOn();try{if(on)window.localStorage.setItem(COPY_LINK_KEY,'on');else window.localStorage.removeItem(COPY_LINK_KEY)}catch(_){aiToast('Could not save that.');return}
 syncCopyLink();aiToast(on?'Copy link icon is on':'Copy link icon is off');
});
window.addEventListener('storage',event=>{if(event.key===COPY_LINK_KEY||event.key===null)syncCopyLink()})}
/* S311: who the new recipes come from, remembered for every new-recipe job */
const AI_SOURCE_KEY='mealRotationAiRecipeSourceV1';
function aiFromWeb(){try{return localStorage.getItem(AI_SOURCE_KEY)==='web'}catch(e){return false}}
function setAiFromWeb(on){try{if(on)localStorage.setItem(AI_SOURCE_KEY,'web');else localStorage.removeItem(AI_SOURCE_KEY)}catch(e){}}
function aiSourceTabs(){
 const tabs=document.createElement('div');tabs.className='serving-add-modes ask-ai-modes ai-source-modes';tabs.setAttribute('role','tablist');tabs.setAttribute('aria-label','Where the recipes come from');
 for(const [web,label]of [[false,'Written by AI'],[true,'From websites']]){const tab=document.createElement('button');tab.type='button';tab.setAttribute('role','tab');tab.setAttribute('aria-selected',String(aiFromWeb()===web));tab.textContent=label;tab.onclick=()=>{setAiFromWeb(web);[...tabs.children].forEach(b=>b.setAttribute('aria-selected',String(b===tab)))};tabs.append(tab)}
 return tabs;
}
const AI_PENDING_KEY='mealRotationAskAiPendingV1';
const AI_JOBS={suggest:'Recipe ideas',group:'New recipes',fridge:'What’s in my fridge',write:'Get a recipe',convert:'Change a recipe',like:'Would I like it?',ask:'Ask a question',out:'Out of an ingredient',scale:'Scale a recipe',fill:'Fill in a recipe',groups:'Sort unassigned recipes',regroup:'Group ideas'};
function aiPending(){try{const v=JSON.parse(localStorage.getItem(AI_PENDING_KEY)||'null');return v&&AI_JOBS[v.job]?v:null}catch(e){return null}}
// Scale menu third option: send a "make N times" request for this recipe through Ask AI; the answer saves as the updated version.
/* v826 (S186): Ask AI 'Scale this recipe' picks a size in the Scale window, then sends the rewrite request */
function openAiScaleDialog(recipe){if(!recipe)return;openRecipeScaleWindow({meal:recipe,title:'Scale '+(recipe.name||'recipe')+' with AI',current:2,noSwitches:true,note:'The AI rewrites the recipe at this size. You review the answer before it replaces the recipe.',onApply:value=>{if(value===1)throw Error('Choose a size other than 1×.');sendRecipeScaleToAi(recipe,value);return true},onDone:()=>{}})}
async function sendRecipeScaleToAi(meal,multiplier){const text=buildAiJobRequest('scale',{recipe:meal,multiplier});setAiPending({job:'scale',recipeId:String(meal.id),recipeName:meal.name+' ×'+multiplier,multiplier,at:Date.now()});const note=await sendAiRequest(text);aiToast(note);setTimeout(()=>{if(recipeViewer){recipeViewer.scroll=0;if(window.history.state?.mealRotationRecipeViewer)window.addEventListener('popstate',()=>setTimeout(()=>window.scrollTo(0,0),0),{once:true});closeRecipeViewer()}showTop=true;groceryTabActive=false;allMealsActive=false;aiTabActive=true;editId=null;render();const top=()=>window.scrollTo(0,0);top();requestAnimationFrame(()=>{top();requestAnimationFrame(top)});setTimeout(top,350)},0)}
// Tidy Part 2 option 2 (2026-11-30): ask the AI which group each unassigned recipe belongs in; the answer comes back as a checklist.
// Tidy: Group ideas (2026-11-30, view only): the AI looks at every recipe and current group and suggests 3 different regroupings.
async function sendRegroupIdeasToAi(keep=[],wanted=[]){const plan=mealPlans.find(p=>p.id===activePlanId),days={};for(const [day,v]of Object.entries(weekdayCategories||{}))for(const c of [].concat(v||[]))if(cats.includes(c))(days[c]=days[c]||[]).push(day.slice(0,3));const groups=cats.map(c=>({name:c,days:(days[c]||[]).join(', '),count:meals.filter(m=>m.cat===c&&!m.temporaryMeal).length}));const seen=new Set(),recipes=[];for(const m of meals){if(m.temporaryMeal||m._scheduledEditorDraft)continue;const k=sharedRecipeIdentity(m);if(seen.has(k))continue;seen.add(k);recipes.push({name:m.name||'Untitled meal',group:m.cat||''})}const text=buildAiJobRequest('regroup',{groups,recipes,keep,wanted});setAiPending({job:'regroup',at:Date.now()});const note=await sendAiRequest(text);aiToast(note);setTimeout(()=>{showTop=true;groceryTabActive=false;allMealsActive=false;aiTabActive=true;editId=null;render();window.scrollTo(0,0)},0)} // v521: paste the answer back to save the ideas
async function sendRecipeCompareToAi(recipes){aiToast(await sendAiRequest(buildAiJobRequest('compare',{recipes})))}
async function sendUnassignedGroupsToAi(recipes,kind='unassigned'){const names=recipes.map(m=>m.name||'Untitled meal');const text=buildAiJobRequest('groups',{groups:[...cats],names});setAiPending({job:'groups',kind,recipeIds:recipes.map(m=>String(m.id)),recipeName:recipes.length+' recipes',at:Date.now()});const note=await sendAiRequest(text);aiToast(note);setTimeout(()=>{showTop=true;groceryTabActive=false;allMealsActive=false;aiTabActive=true;editId=null;render();window.scrollTo(0,0)},0)}
// Tidy up recipes Part 2 (2026-11-30): ask the AI to write a placeholder recipe; the pasted answer fills that same recipe.
async function sendRecipeFillToAi(meal){const text=buildAiJobRequest('fill',{recipe:meal});setAiPending({job:'fill',recipeId:String(meal.id),recipeName:meal.name,at:Date.now()});const note=await sendAiRequest(text);aiToast(note);setTimeout(()=>{showTop=true;groceryTabActive=false;allMealsActive=false;aiTabActive=true;editId=null;render();window.scrollTo(0,0)},0)}
function setAiPending(value){aiLikePasteOpen=false;try{if(value)localStorage.setItem(AI_PENDING_KEY,JSON.stringify(value));else localStorage.removeItem(AI_PENDING_KEY)}catch(e){}}
function aiFindRecipe(id){return id==null?null:meals.find(m=>String(m.id)===String(id)&&!m._scheduledEditorDraft)||null}
// Which AI the Ask AI flow opens (2026-11-23): Claude by default. The request is ALWAYS copied first; links that
// prefill the question are used only when short enough, otherwise the AI's site opens and the person pastes.
const AI_TARGET_KEY='mealRotationAiTargetV1';
const AI_TARGETS={claude:{name:'Claude',url:t=>'https://claude.ai/new?q='+encodeURIComponent(t),home:'https://claude.ai/new'},chatgpt:{name:'ChatGPT',url:null,home:'https://chatgpt.com/'},copilot:{name:'Copilot',url:t=>'https://copilot.microsoft.com/?q='+encodeURIComponent(t),home:'https://copilot.microsoft.com/'},perplexity:{name:'Perplexity',url:t=>'https://www.perplexity.ai/search?q='+encodeURIComponent(t),home:'https://www.perplexity.ai/'},gemini:{name:'Gemini',url:null,home:'https://gemini.google.com/app'},copy:{name:'your AI',url:null,home:null}};
function aiTargetKey(){try{const v=localStorage.getItem(AI_TARGET_KEY);return AI_TARGETS[v]?v:'claude'}catch(e){return 'claude'}}
function aiTargetName(){return AI_TARGETS[aiTargetKey()].name}
// Short self-removing message (used after sending an Ask AI request, since the dialog closes right away).
// v739: a note (such as 'new ingredient added to your master grocery list') sits just under an Undo toast instead of covering it.
function stackAppToasts(){requestAnimationFrame(()=>{const a=document.getElementById('aiToast'),u=document.querySelector('.serving-undo-toast');if(a&&u)a.style.setProperty('top',Math.ceil(u.offsetTop+u.offsetHeight+8)+'px')})}
function aiToast(message,options={}){
 if(!message)return;document.getElementById('aiToast')?.remove();const t=document.createElement('div');t.id='aiToast';t.setAttribute('role','status');t.setAttribute('aria-live','polite');t.textContent=message;
 t.style.cssText='position:fixed;left:50%;transform:translateX(-50%);top:calc(10px + env(safe-area-inset-top,0px));max-width:min(92vw,420px);background:#2f3439;color:#fff;padding:11px 16px;border-radius:10px;font-size:15px;line-height:1.35;z-index:36000;box-shadow:0 6px 20px #0004;text-align:center';
 if(options.wide){t.style.maxWidth='78vw';t.style.width='max-content'}if(options.width){t.style.width=options.width;t.style.maxWidth=options.width}/* v668 *//* v625: a centered fixed note otherwise gets only half the screen */if(options.action){/* v668: a note can carry one button (Review) */t.classList.add('app-toast-with-action');const b=document.createElement('button');b.type='button';b.className='app-toast-action';b.textContent=options.action.label;b.onclick=()=>{t.remove();options.action.run()};t.append(' ',b)}if(!options.plain){const text=document.createElement('span');text.append(...t.childNodes);t.append(text);t.classList.add('app-toast');dismissibleToast(t)}/* the name shown while an icon is held goes by itself */document.body.append(t);t.inert=false;stackAppToasts();setTimeout(()=>t.remove(),options.action?9000:6000);
}
// Send: copy the request, then open the chosen AI (Claude: the saved project/chat link, or a new prefilled chat).
async function sendAiRequest(text){
 const key=aiTargetKey(),target=AI_TARGETS[key],copied=await copyAskAiText(text),link=String((key==='claude'?familyTastes.claudeLink:familyTastes.links?.[key])||'').trim();
 if(key==='copy')return copied?'Request copied. Paste it into your AI.':'Could not copy the request.';
 if(/^https:\/\/\S+$/i.test(link)){window.open(link,'_blank','noopener');return copied?'Request copied. Paste it into '+target.name+'.':'Could not copy the request.'}
 const prefilled=target.url?target.url(text):'';
 // v518: a very long request gets cut off inside the link, so it opens the AI empty and relies on the copied text.
 if(prefilled&&prefilled.length<=(key==='claude'?6000:1800)){window.open(prefilled,'_blank','noopener');return key==='claude'?'':copied?'Request copied. If it is not filled in, paste it.':''}
 window.open(target.home,'_blank','noopener');return copied?'Request copied. Paste it into '+target.name+'.':'Could not copy the request.';
}
// Recipe chooser used by Convert / Would they like it / Out of an ingredient (search by name, Regulars first).
function aiRecipePicker(onChange){
 const box=document.createElement('div');box.className='ai-recipe-picker';const input=document.createElement('input');input.type='search';input.placeholder='Search your recipes';input.setAttribute('aria-label','Search your recipes');const results=document.createElement('div');results.className='ai-recipe-results';box.append(input,results);
 const draw=()=>{results.replaceChildren();const q=input.value.trim().toLowerCase();if(!q)return;const seen=new Set();
  const found=meals.filter(m=>m.name&&!m._scheduledEditorDraft&&!m.temporaryMeal&&m.name.toLowerCase().includes(q)).sort((a,b)=>(recipeStatus(b)==='rotation')-(recipeStatus(a)==='rotation')||a.name.localeCompare(b.name)).filter(m=>{const k=sharedRecipeIdentity(m);if(seen.has(k))return false;seen.add(k);return true}).slice(0,6);
  if(!found.length){const none=document.createElement('p');none.className='muted ai-recipe-none';none.textContent='No recipes match.';results.append(none);return}
  for(const m of found){const b=document.createElement('button');b.type='button';b.className='ai-recipe-result';b.textContent=m.name;b.onclick=()=>onChange(m);results.append(b)}};
 input.oninput=draw;return {box,focus:()=>input.focus({preventScroll:true})};
}
// v440: host = {panel, close} renders the same form inside an Ask AI card; typed text survives page redraws.
const aiJobDrafts={};
function openAiJobDialog(job,recipe=null,host=null){
 const d=host||recipeImportDialog(recipe?AI_JOBS[job].replace(' a recipe','')+': '+recipe.name:AI_JOBS[job]);d.panel.classList.add('ask-ai-dialog');d.panel.dataset.aiJob=job;
 if(recipe&&!host)d.panel.querySelector('h3,h2,strong')?.classList.add('ai-dialog-title');
 const draft=host?(aiJobDrafts[job]||(aiJobDrafts[job]={})):{};
 const fromRecipe=!!recipe,onRecipePage=!!recipe&&!host&&!!recipeViewer&&String(recipeViewer.mealId)===String(recipe.id),needsSource=['convert','like','ask','out'].includes(job);let chosen=recipe||(host&&draft.chosenId?aiFindRecipe(draft.chosenId):null),sourceMode=host&&draft.sourceMode||'mine';
 const body=document.createElement('div');body.className='ai-job-body';
 const input=document.createElement('textarea');input.className='ask-ai-input';input.rows=3;
 const sourceTabs=document.createElement('div');sourceTabs.className='serving-add-modes ask-ai-modes';sourceTabs.setAttribute('role','tablist');
 const chosenRow=document.createElement('div');chosenRow.className='ai-chosen-recipe';
 const sourceText=document.createElement('textarea');sourceText.className='ask-ai-input';sourceText.rows=4;sourceText.placeholder='Paste a recipe link or the recipe text';sourceText.setAttribute('aria-label','Recipe link or text');
 const extra=document.createElement('input');extra.type='text';extra.className='ai-extra';extra.placeholder='What should change? e.g. less spicy, quicker, no dairy';extra.setAttribute('aria-label','What should change');extra.setAttribute('aria-describedby','aiExtraHint');
 const missing=document.createElement('input');missing.type='text';missing.className='ai-extra';missing.placeholder='What are you out of?';missing.setAttribute('aria-label','What are you out of?');
 const chips=document.createElement('div');chips.className='ai-ingredient-chips';const outTicked=new Set();const outMissing=()=>{const all=[...outTicked,missing.value.trim()].filter(Boolean);return all.length<2?all.join(''):all.slice(0,-1).join(', ')+' and '+all.at(-1)};
 const picker=aiRecipePicker(m=>{chosen=m;draft.chosenId=String(m.id);draw()});
 if(host){input.value=draft.input||'';sourceText.value=draft.sourceText||'';extra.value=draft.extra||'';missing.value=draft.missing||''}
 const error=document.createElement('p');error.className='recipe-bulk-error';error.setAttribute('role','status');
 const status=document.createElement('p');status.className='muted ask-ai-status';status.setAttribute('role','status');
 const actions=document.createElement('div');actions.className='ai-send-actions';const open=document.createElement('button'),copy=document.createElement('button');open.type=copy.type='button';open.className='smallbtn ai-primary';open.textContent='Open in '+aiTargetName();copy.className='smallbtn';copy.textContent='Copy request';actions.append(...(aiTargetKey()==='copy'?[copy]:[open,copy]));
 function draw(){
  body.replaceChildren();error.textContent='';
  if(job==='fridge'||job==='write'){input.placeholder=job==='fridge'?'What do you have? e.g. chicken thighs, bok choy, rice, limes':'What would you like? e.g. crispy pork, quick weeknight';input.setAttribute('aria-label',AI_JOBS[job]);body.append(aiSourceTabs(),input);return}
  if(!fromRecipe&&job!=='out'){sourceTabs.replaceChildren();for(const [value,label]of [['mine','My recipe'],['found','Link or text']]){const tab=document.createElement('button');tab.type='button';tab.setAttribute('role','tab');tab.setAttribute('aria-selected',String(sourceMode===value));tab.textContent=label;tab.onclick=()=>{sourceMode=value;draft.sourceMode=value;draw()};sourceTabs.append(tab)}body.append(sourceTabs)}
  if(sourceMode==='found'&&!fromRecipe&&job!=='out')body.append(sourceText);
  else if(chosen){chosenRow.replaceChildren();const name=document.createElement('strong');name.textContent=chosen.name;chosenRow.append(name);if(!fromRecipe){const change=document.createElement('button');change.type='button';change.className='ai-change-recipe';change.textContent='Change';change.onclick=()=>{chosen=null;delete draft.chosenId;draw();picker.focus()};chosenRow.append(change)}if(!fromRecipe||host)body.append(chosenRow)}
  else body.append(picker.box);
  if(job==='convert'){const hint=document.createElement('div');hint.id='aiExtraHint';hint.className='ai-extra-hint';hint.textContent='Leave blank to match your family’s restrictions and tastes.';body.append(extra,hint);dismissibleTip(body.closest('[role=dialog]')||body,hint,'ai-change-blank-hint')}
  if(job==='ask'&&(chosen||(sourceMode==='found'&&!fromRecipe))){input.placeholder='e.g. Would this be okay served with rice?';input.setAttribute('aria-label','Your question about the recipe');body.append(input)}
  // v739 (F4, her request): checklist rows (same rows as the AI multi review), one ingredient per line; several can be ticked; the box is for anything not listed.
  if(job==='out'&&chosen){body.append(missing);missing.placeholder='Or type what you’re out of';chips.className='ai-multi-list ai-out-list';chips.replaceChildren();outTicked.clear();for(const line of (chosen.ingredients||[]).map(l=>String(typeof l==='string'?l:l?.text||'').trim()).filter(l=>l&&!/:\s*$/.test(l))){const row=document.createElement('label');row.className='ai-multi-row ai-out-row';const check=document.createElement('input');check.type='checkbox';check.onchange=()=>{if(check.checked)outTicked.add(line);else outTicked.delete(line)};const text=document.createElement('span');text.className='ai-multi-text';text.textContent=line;row.append(check,text);chips.append(row)}body.append(chips)}
 }
 const request=()=>{
  if(job==='ask'&&!input.value.trim())throw Error('Type your question first.');
  if(job==='fridge'||job==='write'){if(!input.value.trim())throw Error(job==='fridge'?'List what you have first.':'Describe the recipe first.');return buildAiJobRequest(job,{input:input.value,web:aiFromWeb()})}
  if(sourceMode==='found'&&!fromRecipe&&job!=='out'){if(!sourceText.value.trim())throw Error('Paste a recipe link or text first.');return buildAiJobRequest(job,{source:sourceText.value,extra:extra.value,question:input.value})}
  if(!chosen)throw Error('Choose a recipe first.');if(job==='out'&&!outMissing())throw Error('Tick or type what you’re out of first.');
  return buildAiJobRequest(job,{recipe:chosen,extra:extra.value,missing:job==='out'?outMissing():missing.value,...(job==='out'?{gone:[...outTicked,...missing.value.split(/,|\n|;|\band\b/i).map(x=>x.trim()).filter(Boolean)]}:{}),question:input.value});
 };
 const send=async viaLink=>{error.textContent='';let text;try{text=request()}catch(e){error.textContent=e.message;return}
  if(job!=='out')setAiPending({job,...((job==='fridge'||job==='write')&&aiFromWeb()?{web:true}:{}),recipeId:chosen&&!(sourceMode==='found'&&!fromRecipe)?String(chosen.id):null,recipeName:chosen&&!(sourceMode==='found'&&!fromRecipe)?chosen.name:'',at:Date.now()});
  let ok=true,note='';if(viaLink)note=await sendAiRequest(text);else ok=await copyAskAiText(text);
  if(!ok){status.textContent='Could not copy the request.';return}
  // Close once sent, so coming back shows the page with its waiting-answer card.
  if(host)delete aiJobDrafts[job];
  d.navigate=true;if(host)d.close({sent:true});else d.close();aiToast(note);
  if(host)return;
  // v738 (O13): started from a recipe page: stay on the recipe; its waiting-answer bar shows the next step.
  if(job!=='out'&&fromRecipe&&onRecipePage)setTimeout(()=>renderRecipeViewer(),0);
  // Sent from a week card (no recipe open): go to Ask AI so the waiting-answer card is there when you come back.
  else if(job!=='out'&&fromRecipe)setTimeout(()=>{if(recipeViewer){recipeViewer.scroll=0;if(window.history.state?.mealRotationRecipeViewer)window.addEventListener('popstate',()=>setTimeout(()=>window.scrollTo(0,0),0),{once:true});closeRecipeViewer()}showTop=true;groceryTabActive=false;allMealsActive=false;aiTabActive=true;editId=null;render();const top=()=>window.scrollTo(0,0);top();requestAnimationFrame(()=>{top();requestAnimationFrame(top)});setTimeout(top,350)},0);
  else if(job!=='out'&&aiTabActive)setTimeout(()=>renderList({readOnly:true}),0);
  /* v763: sent from a pop-up over the week (an Other meals item): go to Ask AI, where the paste box is */
  else if(job!=='out')setTimeout(()=>{showTop=true;groceryTabActive=false;allMealsActive=false;aiTabActive=true;editId=null;render();window.scrollTo(0,0)},0);
 };
 open.onclick=()=>send(true);copy.onclick=()=>send(false);for(const [field,key] of [[input,'input'],[sourceText,'sourceText'],[extra,'extra'],[missing,'missing']])field.addEventListener('input',()=>{error.textContent='';draft[key]=field.value});
 draw();d.panel.append(body,error,status,actions);setTimeout(()=>(job==='fridge'||job==='write'||(job==='ask'&&(fromRecipe||chosen))?input:fromRecipe?(job==='out'?missing:extra):picker).focus?.({preventScroll:true}),60);
 return d;
}
function openAskAiDialog(){openAiJobDialog('fridge')}
// From a recipe page: the three recipe jobs, with the recipe already chosen.
/* v782: the five recipe jobs share these icons on the Ask AI sheet and the Ask AI page */
function aiJobIcon(job){const name={scale:'scale',convert:'rename',like:'thumb',ask:'bubble',out:'cartx',feedback:'star',idea:'chef',regroup:'groupgrid',fridge:'fridge',write:'linespen',finds:'link'}[job];if(!name)return null;const span=document.createElement('span');span.className='ai-job-icon';span.dataset.job=job;span.setAttribute('aria-hidden','true');span.innerHTML='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round">'+appIconSvg[name]+'</svg>';return span}
function openAiRecipeMenu(recipe){
 /* S129 (her idea 2026-12-16 10:38): the Ask AI menu is a bottom-up sheet like the other action menus */
 const d=compactMealDialog('Ask AI about '+recipe.name,'Ask AI about '+recipe.name,{sheet:true});d.box.classList.add('ai-recipe-menu');const list=document.createElement('div');list.className='ai-choice-list';
 for(const job of ['convert','scale','like','ask','out','feedback']){const b=document.createElement('button');b.type='button';b.className='ai-choice';const [choiceLabel,choiceLine]={convert:['Change this recipe','Less spicy, dairy-free, quicker…'],scale:['Scale this recipe','Rewrite it at a new size'],like:['Would I like it?','A quick check against my tastes'],ask:['Ask a question','Anything about this recipe'],out:['I’m out of an ingredient','Get a swap for what’s missing'],feedback:['Give feedback','How was it? Tell the app how it went']}[job],choiceTitle=document.createElement('span');choiceTitle.className='ai-choice-title';choiceTitle.textContent=choiceLabel;const choiceText=document.createElement('span');choiceText.className='ai-choice-text';choiceText.append(choiceTitle);{const sub=document.createElement('span');sub.className='ai-choice-line';sub.textContent=choiceLine;choiceText.append(sub)}{const ic=aiJobIcon(job);if(ic)b.append(ic)}b.append(choiceText);b.setAttribute('aria-label',choiceLabel);b.onclick=()=>{d.close();if(job==='feedback'){setTimeout(()=>openHowWasItDialog(recipe),0);return}if(job==='scale'){setTimeout(()=>openAiScaleDialog(recipe),0);return}setTimeout(()=>{const onRecipe=!!recipeViewer&&String(recipeViewer.mealId)===String(recipe.id);if(job==='like'){if(onRecipe)sendAiFromRecipe('like',recipe);else openAiCardFromRecipe('like',recipe,{autoSend:true})}else openAiJobDialog(job,recipe)},0)};list.append(b)}
 d.box.append(list);
}
// v738 (O13): one-tap send from a recipe (Would my family like it?); the recipe page shows the waiting bar.
async function sendAiFromRecipe(job,recipe){
 const text=buildAiJobRequest(job,{recipe});setAiPending({job,recipeId:String(recipe.id),recipeName:recipe.name||'',at:Date.now()});
 let note='';if(aiTargetKey()==='copy'){note=await copyAskAiText(text)?'Request copied. Paste it into your AI.':'Could not copy the request.'}else note=await sendAiRequest(text);
 aiToast(note);if(recipeViewer)renderRecipeViewer();
}
// v739 (F2, her design 2026-12-14): the answer step for a request sent from a recipe is a pop-up over that recipe,
// straight to the paste box. It opens when she comes back from the AI app, and once when she next opens that recipe;
// X (or Back) closes it and clears the waiting request. The Ask AI tab still shows the same waiting card.
function maybeOpenRecipeAiPopup(meal,returning){
 if(tourStaging)return;/* O36: only being copied into a tutorial */
 const view=recipeViewer,pending=aiPending();if(!view||view.linkEdit||!pending||!['convert','like','ask'].includes(pending.job))return;
 const target=meal||meals.find(m=>String(m.id)===String(view.mealId));if(!target||String(pending.recipeId)!==String(target.id)||viewingOtherVersion(target))return;
 if(!returning&&(pending.recipePopupShown||pending.recipeDismissed))return;if(document.querySelector('.recipe-import-popup'))return;/* v744 (S87): once she has closed the pop-up it stays closed; the recipe shows a 'Waiting for Claude's answer' line instead */
 setAiPending({...pending,recipePopupShown:true,recipeDismissed:false});setTimeout(()=>openRecipeAiPopup(target),0);
}
function recipeWaitingLine(meal){
 const pending=aiPending();if(!pending||!['convert','like','ask'].includes(pending.job)||!pending.recipeDismissed||String(pending.recipeId)!==String(meal.id)||viewingOtherVersion(meal))return null;
 const line=document.createElement('div');line.className='recipe-waiting-line';const open=document.createElement('button');open.type='button';open.className='recipe-waiting-text';open.textContent=aiTargetKey()==='claude'?'Waiting for Claude’s answer':'Waiting for the AI’s answer';open.onclick=()=>openRecipeAiPopup(meal);
 const x=document.createElement('button');x.type='button';x.className='iconbtn recipe-waiting-x';setIconButton(x,'cancel','Discard the waiting request');x.onclick=()=>{setAiPending(null);line.remove()};line.append(open,x);return line;
}
function openRecipeAiPopup(meal,text=''){
 const pending=aiPending();if(!recipeViewer||!pending||document.querySelector('.recipe-ai-popup'))return;document.querySelectorAll('.recipe-waiting-line').forEach(x=>x.remove());if(!text&&pending.recipeDraft)text=pending.recipeDraft;
 const d=recipeImportDialog(aiTargetKey()==='claude'?'Waiting for Claude’s answer':'Waiting for the AI’s answer');d.overlay.classList.add('recipe-ai-popup');
 const job=document.createElement('p');job.className='ai-paste-job';job.textContent=AI_JOBS[pending.job];
 const answer=document.createElement('textarea');answer.rows=6;answer.className='recipe-ai-popup-answer';answer.placeholder='If '+aiTargetName()+' gave you a recipe, paste the whole answer here';answer.setAttribute('aria-label','Paste the answer');answer.value=text;
 const err=document.createElement('p');err.className='recipe-bulk-error';err.setAttribute('role','status');
 const update=document.createElement('button');update.type='button';update.className='smallbtn recipe-review-action ai-review';update.textContent='Update recipe';
 const row=document.createElement('div');row.className='ai-review-row';row.append(update);
 const watch=new MutationObserver(()=>{if(d.overlay.isConnected)return;watch.disconnect();if(!d.navigate){const now=aiPending();/* v744 (S87): closing keeps the request and her paste; the recipe page shows the waiting line */if(now){setAiPending({...now,recipeDismissed:true,recipePopupShown:true,recipeDraft:answer.value||''});if(recipeViewer&&String(recipeViewer.mealId)===String(meal.id)){rememberRecipeVersionScroll(meal);renderRecipeViewer()}}}});watch.observe(document.body,{childList:true});
 update.onclick=async()=>{err.textContent='';let items;try{items=splitAiAnswer(answer.value).map(askAiItemFromAnswer)}catch(e){err.textContent=e.message;return}
  const keep=answer.value;d.navigate=true;d.close();if(!await saveAiAnswerFromRecipe(meal,items)&&recipeViewer)openRecipeAiPopup(meal,keep)};
 d.panel.append(job,answer,err,row);
}
// v739 (F3, her call 2026-12-14): Update recipe keeps the save-mode choice, then saves straight away (no review editor)
// and opens the new recipe. Same saves as the editor path: a second version or Replace go through mergeAiReplacement
// (shared copies, grocery choices, kept times/notes/link); a new recipe goes to AI recipes. One Undo step.
async function saveAiAnswerFromRecipe(meal,items){
 const original=aiFindRecipe(aiPending()?.recipeId)||meal;if(!original)return false;
 if(items.length>1){setAiPending(null);openAiMultiReview(items);return true}
 const mode=await chooseAiSaveMode(original);if(!mode)return false;
 const view=recipeViewer,context=view&&String(view.mealId)===String(original.id)?view.context:null,origin=view?.navigationOrigin||null;
 const record=aiImportRecord(items[0]),undoBase=history.length;snapshot();let open,note;
 if(mode==='copy'){open={...record,id:id++,cat:'',aiRecipe:true,aiAdded:true,rotation:false};meals.push(open);persist();note='Saved '+open.name+' to AI recipes'}
 else{const draft={...record,id:id++,name:original.name,cat:original.cat||'',rotation:original.rotation===true,aiReplacesRecipeId:String(original.id),aiReplaceMode:mode,aiDescription:items[0].aiDescription};meals.push(draft);if(!mergeAiReplacement(draft)){meals=meals.filter(m=>m!==draft);persist();return false}open=original;setViewingOtherVersion(original,false);note=(mode==='replace'?'Replaced ':'Updated ')+original.name}
 setAiPending(null);openSavedMealRecipe(open,mode==='copy'?null:context,origin);showServingUndoToast(note,null,null,undoBase);stackAppToasts();/* after the recipe opens, so the toast stays tappable */return true;
}
// One record per pasted recipe, built like the import review, Off menu, with step tags as links.
// New AI recipes have no group: they carry an aiRecipe marker and appear in Meal Groups' AI recipes section (2026-11-24).
function aiImportRecord(raw){
 const details=completeRecipeFields(raw),record={...details,name:details.name||raw.name||'AI recipe',labels:recipeImportTags(raw),...recipeImportStatus(raw,false),groceryDefaultAll:true,url:recipeImportUrl(raw),sourceUrl:recipeImportSourceUrl(raw),importSourceId:raw.importSourceId,recipeSageId:'',recipeImportPending:false};
 if(!record.servings)delete record.servings;/* O24: the app's linker sets the steps, not the AI */return record;
}
function splitAiAnswer(text){
 const clean=String(text||'').replace(/\r/g,'');const starts=[...clean.matchAll(/^\s*(?:#{1,6}\s*)?(?:\*\*)?Title:/gim)].map(m=>m.index);
 if(starts.length<2)return [clean];return starts.map((at,i)=>clean.slice(at,starts[i+1]??clean.length));
}
function restrictionNote(flags){const note=document.createElement('div');note.className='import-restriction-flags';note.setAttribute('role','note');const title=document.createElement('strong');title.textContent='Check for your restrictions';const list=document.createElement('ul');for(const f of flags){const li=document.createElement('li');li.textContent=f.line+' ('+f.label+')';list.append(li)}note.append(title,list);return note}
async function reviewAiAnswer(answer,options={}){
 if(aiPending()?.job==='suggest'){addAiSuggestionsFromAnswer(answer);return} // v438: ideas go to the queue, not the checklist
 const parts=splitAiAnswer(answer),items=[];for(const part of parts)items.push(askAiItemFromAnswer(part));
 const pending=aiPending(),original=items.length===1&&['convert','like','ask','scale','fill'].includes(pending?.job)?aiFindRecipe(pending.recipeId):null;
 if(items.length>1){openAiMultiReview(items);return}
 let replace=false,mode='copy';if(original&&pending.job==='scale'){mode='update';replace=true}else if(original&&pending.job==='fill'){mode='replace';replace=true}else if(original){mode=await chooseAiSaveMode(original);if(!mode)return;replace=mode!=='copy'}
 const item=items[0];if(replace){item.aiReplacesRecipeId=String(original.id);item.aiReplaceMode=mode;item.name=original.name;item.aiTargetGroup=original.cat||'';item.rotation=original.rotation===true/* v660: the new version starts In rotation or Paused like the original */}else{item.aiTargetGroup='';item.aiRecipe=true;item.aiAdded=true}item.aiReturnToGroups=true;
 options.beforeEdit?.();
 await groupHistorySettled;await editorHistorySettled;
 // v440: the request came from a recipe page - saving or cancelling this review returns to that recipe view.
 const aiReturn=aiRecipeReturn&&original&&String(original.id)===String(aiRecipeReturn.mealId)?aiRecipeReturn:null;if(aiReturn){aiRecipeReturn=null;aiOpenCard=null}
 const tidyBack=pending?.job==='fill'?(()=>{try{return JSON.parse(localStorage.getItem('mealRotationTidyReturnV1')||'null')}catch(e){return null}})():null;
 await reviewRecipeImportItems([item],'Ask AI');setAiPending(null);
 // Tidy Part 2: once the filled recipe is saved (or the review is closed), go back to Tidy up recipes where she left it.
 if(tidyBack&&typeof openTidyRecipes==='function'){tidyFillReturnPending=true;try{localStorage.removeItem('mealRotationTidyReturnV1')}catch(e){}const started=Date.now();const tick=()=>{if(Date.now()-started>600000){tidyFillReturnPending=false;return}if(editId!==null||recipeViewer||document.querySelector('.tidy-recipes-dialog')){setTimeout(tick,300);return}setTimeout(async()=>{if(editId!==null)return tick();if(showTop||groceryTabActive||aiTabActive||allMealsActive){showTop=false;groceryTabActive=false;aiTabActive=false;allMealsActive=false;render()}await groupHistorySettled;tidyFillReturnPending=false;openTidyRecipes({job:tidyBack.job||null,scroll:tidyBack.scroll||0})},120)};setTimeout(tick,300)}
 // The review editor opens a moment later; when it closes (save or cancel) restoreMealEditorScroll returns to the recipe.
 if(aiReturn){aiReturnAfterEditor=aiReturn;setTimeout(()=>{if(aiReturnAfterEditor===aiReturn&&editId===null){aiReturnAfterEditor=null;aiRecipeReturn=aiReturn}},4000)}
 const flags=restrictionConflicts(item.ingredients);
 const place=()=>{const card=document.querySelector('#editor .meal-card-edit-mode'),fields=document.querySelector('#editor .meal-editor-fields');if(!card&&!fields)return;
  let anchor=card;
  if(replace){let note=document.querySelector('#editor .ai-replace-note');if(!note){note=document.createElement('p');note.className='ai-replace-note';note.textContent=mode==='replace'?'Saving replaces '+original.name+'. Your current recipe isn’t kept.':(original.aiAltVersion?'Saving replaces version 2 of '+original.name+' and makes this the default. Your original stays as version 1.':'Saving makes this version 2 of '+original.name+' and the default. Your original stays as version 1.');if(pending?.job==='scale')note.textContent+=' The steps weren’t rewritten, so check any amounts they mention.'}if(card){if(card.nextElementSibling!==note)card.after(note);anchor=note}else if(!note.isConnected)fields.prepend(note)}
  if(flags.length){let n=document.querySelector('#editor .import-restriction-flags');if(!n)n=restrictionNote(flags);if(anchor){if(anchor.nextElementSibling!==n)anchor.after(n)}else if(!n.isConnected)fields.prepend(n)}};
 place();requestAnimationFrame(()=>requestAnimationFrame(place));setTimeout(place,300);
}
function chooseAiSaveMode(original){return new Promise(resolve=>{
 const d=recipeImportDialog('Save the new '+(original.name||'recipe'));d.panel.classList.add('ai-save-mode');let done=false;const finish=v=>{if(done)return;done=true;d.close();resolve(v)};
 const list=document.createElement('div');list.className='ai-choice-list';
 for(const [value,label,line]of [['update',original.aiAltVersion?'Replace version 2 (Recommended)':'Save as a second version (Recommended)',original.aiAltVersion?'Your original stays as version 1.':''],['replace','Replace the original recipe',''],['copy','Save as a new recipe','']]){const b=document.createElement('button');b.type='button';b.className='ai-choice'+(value==='update'?' ai-choice-recommended':'');const t=document.createElement('span');t.className='ai-choice-title';t.textContent=label;b.append(t);if(line){const sub=document.createElement('span');sub.className='ai-choice-line';sub.textContent=line;b.append(sub)}b.setAttribute('aria-label',label);b.onclick=()=>{d.navigate=true;finish(value)};list.append(b)}
 d.panel.append(list);const watch=new MutationObserver(()=>{if(!d.panel.isConnected){watch.disconnect();finish(null)}});watch.observe(document.body,{childList:true,subtree:true});
})}
function openAiMultiReview(items){
 const d=recipeImportDialog(items.length+' recipes');d.panel.classList.add('ai-multi-review');const chosen=new Set(items.map((_,i)=>i));
 const list=document.createElement('div');list.className='ai-multi-list';
 items.forEach((item,i)=>{const row=document.createElement('label');row.className='ai-multi-row';const check=document.createElement('input');check.type='checkbox';check.checked=true;check.setAttribute('aria-label','Add '+item.name);check.onchange=()=>{if(check.checked)chosen.add(i);else chosen.delete(i);add.disabled=!chosen.size;add.textContent=chosen.size===1?'Save 1 recipe':'Save '+chosen.size+' recipes'};
  const text=document.createElement('span');text.className='ai-multi-text';const name=document.createElement('strong');name.textContent=item.name;text.append(name);const flags=restrictionConflicts(item.ingredients);if(flags.length){const warn=document.createElement('span');warn.className='ai-multi-flag';warn.textContent='Check: '+flags.map(f=>f.line).join(', ');text.append(warn)}
  row.append(check,text);list.append(row)});
 const actions=document.createElement('div');actions.className='ai-send-actions';const add=document.createElement('button');add.type='button';add.className='smallbtn ai-primary';add.textContent='Save '+items.length+' recipes';actions.append(add);
 add.onclick=()=>{const picked=items.filter((_,i)=>chosen.has(i));if(!picked.length)return;snapshot();for(const raw of picked){const record=aiImportRecord(raw);meals.push({...record,id:id++,cat:'',aiRecipe:true,aiAdded:true,rotation:false})}persist();setAiPending(null);d.navigate=true;d.close();renderList();showServingUndoToast((picked.length===1?'Saved 1 recipe':'Saved '+picked.length+' recipes')+' to AI recipes')};
 d.panel.append(list,actions);
}
// Editor save of an "Update <recipe>" draft: copy the reviewed content into the original (and its shared
// copies), keep its groups/status/favorites, keep grocery choices for unchanged lines, drop the draft.
// Recipe versions (2026-11-19): "Update" keeps the replaced content as meal.aiAltVersion (kind 'original'),
// so the recipe page can switch back or discard it; "Replace" keeps no copy. Content fields only.
const AI_VERSION_FIELDS=['ingredients','instructions','prep','cook','total','marinate','notes','recipeNotes','ingredientStepLinks','url','sourceUrl'];
// Needs Adjusting is PER VERSION (2026-11-23): each version keeps its own flag + note; a new converted version starts without one.
const AI_VERSION_FLAG_FIELDS=['needsTweaking','needsTweakingNote'];
function aiRecipeContent(meal){const out={};for(const key of [...AI_VERSION_FIELDS,...AI_VERSION_FLAG_FIELDS])if(Object.hasOwn(meal,key)&&meal[key]!==undefined)out[key]=JSON.parse(JSON.stringify(meal[key]));return out}
function clearedVersionFlags(){return Object.fromEntries(AI_VERSION_FLAG_FIELDS.map(key=>[key,undefined]))}
function versionFlagPatch(alt){return Object.fromEntries(AI_VERSION_FLAG_FIELDS.map(key=>[key,Object.hasOwn(alt,key)?alt[key]:undefined]))}
// Older converted recipes: while viewing the converted version the stored flag still belonged to the original.
// Move it into the saved original once, so the converted version starts clean and switching back shows it again.
function migrateVersionFlags(meal){
 const alt=meal?.aiAltVersion;if(!alt||alt.kind!=='original'||alt.flagsV1===true)return false;
 for(const key of AI_VERSION_FLAG_FIELDS){if(Object.hasOwn(meal,key)&&meal[key]!==undefined)alt[key]=meal[key];delete meal[key]}alt.flagsV1=true;return true;
}
// One time (2026-11-23): "removed" automatic reminders recorded before suppressions were time-stamped come back.
// Several recipes had them switched off without the person choosing it; a reminder can be removed again from the editor.
function releaseLegacyAutoSuppressions(){
 const key='mealRotationAutoSuppressReleasedV1';try{if(localStorage.getItem(key)==='1')return false}catch(e){return false}
 let changed=false;for(const meal of meals){if(!Array.isArray(meal.makeAheadTasks))continue;const kept=meal.makeAheadTasks.filter(task=>!(task&&task.autoSuppressed===true&&!task.autoSuppressedAt));if(kept.length!==meal.makeAheadTasks.length){changed=true;if(kept.length)meal.makeAheadTasks=kept;else delete meal.makeAheadTasks}}
 try{localStorage.setItem(key,'1')}catch(e){}if(changed)try{persist()}catch(e){}return changed;
}
function migrateAllVersionFlags(){releaseLegacyAutoSuppressions();let changed=false;for(const meal of meals)if(migrateVersionFlags(meal))changed=true;if(changed)try{persist()}catch(e){}return changed}
// Saved grocery choices are never rewritten: lines that existed keep their state; only new lines get a suggestion.
function remapSelectionsAfterContentChange(meal,oldLines=[],dropId=null){
 try{const key='mealRotationSelectedIngredientsV1',sel=JSON.parse(localStorage.getItem(key)||'{}'),lines=(meal.ingredients||[]).map(l=>String(l)),before=new Set(oldLines.map(String)),suggested=new Set(suggestedGroceryLines(meal));let changed=false;
  for(const pick of groceryPickKeys(sel,mealLinkedCopies(meal))){const kept=new Set(sel[pick]);sel[pick]=lines.filter(l=>before.has(l)?kept.has(l):suggested.has(l));changed=true}
  if(dropId!=null)for(const pick of groceryPickKeys(sel,[{id:dropId}])){delete sel[pick];changed=true}if(changed)localStorage.setItem(key,JSON.stringify(sel))}catch(e){}
}
function mergeAiReplacement(saved){
 const original=aiFindRecipe(saved?.aiReplacesRecipeId);if(!saved)return false;const mode=saved.aiReplaceMode==='replace'?'replace':'update';delete saved.aiReplacesRecipeId;delete saved.aiReplaceMode;if(!original){persist();return false}
 migrateVersionFlags(original);const patch={...clearedVersionFlags()};if(!original.aiAltVersion)patch.versionNamesV1=undefined;/* a new pair of versions starts unnamed */for(const key of AI_VERSION_FIELDS)patch[key]=Object.hasOwn(saved,key)?saved[key]:undefined;
 for(const key of ['prep','cook','total','marinate'])if(!String(patch[key]??'').trim()&&String(original[key]??'').trim())patch[key]=original[key];/* v662: an AI version with no time of its own keeps the original's (marinate time feeds the to-do reminders) */
 for(const key of ['url','sourceUrl'])if(!String(patch[key]??'').trim()&&String(original[key]??'').trim())patch[key]=original[key];/* v701 (S6): the AI's version has no source link, keep the original's */
 if(saved.aiDescription&&String(patch.notes??'').trim()===String(saved.aiDescription).trim()&&String(original.notes??original.recipeNotes??'').trim())patch.notes=undefined;/* S200: the AI's description alone never replaces notes the recipe already has */delete saved.aiDescription;
 {let keptNotes=false;for(const key of ['notes','recipeNotes'])if(!String(patch[key]??'').trim()&&String(original[key]??'').trim()){patch[key]=original[key];keptNotes=true}patch.notesFromOriginal=keptNotes?true:undefined}/* v701 (S6): keep the original's notes and show a small tip */
 // Keep the true original: converting again replaces the converted text, never the saved original.
 if(mode==='update'&&original.aiAltVersion?.kind!=='original')patch.aiAltVersion={kind:'original',flagsV1:true,savedAt:new Date().toISOString(),...aiRecipeContent(original)};
 const oldLines=[...(original.ingredients||[])];const replacedMembers=assignSharedRecipeFields(original,patch);if(patch.notesFromOriginal&&typeof readHiddenTips==='function'){const hiddenTips=readHiddenTips();let tipChanged=false;for(const member of replacedMembers)if(hiddenTips['notes-for-original-recipe:'+member.id]){delete hiddenTips['notes-for-original-recipe:'+member.id];tipChanged=true}if(tipChanged)writeHiddenTips(hiddenTips)}/* v702: the note is hidden per recipe and returns after the next Replace */remapSelectionsAfterContentChange(original,oldLines,saved.id);
 if(typeof howWasItAfterAiAdjust==='function')howWasItAfterAiAdjust(original);meals=meals.filter(m=>m!==saved);persist();showServingUndoToast((mode==='replace'?'Replaced ':'Updated ')+original.name,null,()=>openSavedMealRecipe(original));return true;
}
// Opening the version dialog resets the viewer's scroll, so the spot is remembered when the link is tapped.
let recipeVersionScrollMemo=null;
function rememberRecipeVersionScroll(meal){try{const v=recipeViewer;recipeVersionScrollMemo=v&&String(v.mealId)===String(meal.id)?{mealId:String(meal.id),cover:v.cover.scrollTop,panes:[...v.content.querySelectorAll('.recipe-pane')].map(p=>p.scrollTop)}:null}catch(e){recipeVersionScrollMemo=null}}
function switchRecipeVersion(meal){
 migrateVersionFlags(meal);const alt=meal?.aiAltVersion;if(!alt)return;snapshot();const current={kind:alt.kind==='original'?'converted':'original',flagsV1:true,savedAt:new Date().toISOString(),...aiRecipeContent(meal)},patch={...versionFlagPatch(alt)};if(alt.merged===true){current.merged=true;if(alt.mergedName)current.mergedName=alt.mergedName}else if(alt.fromMerge===true)current.fromMerge=true;
 for(const key of AI_VERSION_FIELDS)patch[key]=Object.hasOwn(alt,key)?alt[key]:undefined;patch.aiAltVersion=current;
 // Cooking progress belongs to a version: stash this version's progress with it, bring back the other version's.
 const mealKeys=new Set(sharedRecipeMembers(meal,meals).map(r=>String(r.id)));mealKeys.add(String(meal.id));const mine=Object.values(cookingSessions.occurrences).filter(e=>mealKeys.has(e.context.mealId)).map(e=>JSON.parse(JSON.stringify(e))),theirs=Array.isArray(alt.cookingStashV1)?alt.cookingStashV1:[];
 if(mine.length)current.cookingStashV1=mine;
 // Opened from Meal Groups there is no scheduled occurrence: progress lives in the open viewer, so keep that per version too.
 const viewer=typeof recipeViewer!=='undefined'&&recipeViewer&&!recipeViewer.context&&String(recipeViewer.mealId)===String(meal.id)?recipeViewer:null;
 if(viewer)current.previewStashV1=JSON.parse(JSON.stringify(viewer.previewProgress));
 // Where the person was in this version (scroll), so switching back returns to the same spot.
 const anyViewer=typeof recipeViewer!=='undefined'&&recipeViewer&&String(recipeViewer.mealId)===String(meal.id)?recipeViewer:null;
 if(anyViewer&&recipeVersionScrollMemo&&recipeVersionScrollMemo.mealId===String(meal.id))current.viewScrollV1={cover:recipeVersionScrollMemo.cover,panes:recipeVersionScrollMemo.panes};
 const oldLines=[...(meal.ingredients||[])];assignSharedRecipeFields(meal,patch);remapSelectionsAfterContentChange(meal,oldLines);persist();
 try{const next=JSON.parse(JSON.stringify(cookingSessions));let dirty=false;
  for(const [key,e] of Object.entries(next.occurrences))if(mealKeys.has(e.context.mealId)){delete next.occurrences[key];dirty=true}
  for(const e of theirs){const key=cookingOccurrenceKey(e.context);next.occurrences[key]=e;dirty=true}
  if(dirty)writeCookingSessions(next)}catch(e){}
 if(viewer){const restored=alt.previewStashV1?JSON.parse(JSON.stringify(alt.previewStashV1)):{ingredients:[],steps:[]};viewer.previewProgress=restored;pendingRecipeViewProgress={mealId:String(meal.id),progress:restored,scroll:alt.viewScrollV1||null}}else if(anyViewer)pendingRecipeViewProgress={mealId:String(meal.id),progress:null,scroll:alt.viewScrollV1||null}
}
// Discard the version being viewed: the saved other version becomes the recipe.
function discardRecipeVersion(meal){migrateVersionFlags(meal);const alt=meal?.aiAltVersion;if(!alt)return;snapshot();const patch={...versionFlagPatch(alt)};for(const key of AI_VERSION_FIELDS)patch[key]=Object.hasOwn(alt,key)?alt[key]:undefined;patch.aiAltVersion=undefined;patch.versionNamesV1=undefined;const oldLines=[...(meal.ingredients||[])];assignSharedRecipeFields(meal,patch);remapSelectionsAfterContentChange(meal,oldLines);persist()}
const refreshViewerAfterUndo=()=>{if(typeof recipeViewer!=='undefined'&&recipeViewer)renderRecipeViewer()};
function unmergeRecipeVersion(meal){
 const alt=meal?.aiAltVersion;if(!alt||alt.merged!==true)return false;
 const before=captureState(),copy=JSON.parse(JSON.stringify(meal));
 for(const key of ['linkGroup','linkedMealIds','aiAltVersion','id','_scheduledEditorDraft'])delete copy[key];
 // v530: after a swap the default is Version 2; Version 1 (the kept recipe) goes back on this recipe, Version 2 leaves as its own.
 const swapped=alt.kind==='converted';const content=swapped?aiRecipeContent(meal):aiRecipeContent(alt);Object.assign(copy,content);delete copy.aiAltVersion;
 if(swapped){const patch={...versionFlagPatch(alt)};for(const key of AI_VERSION_FIELDS)patch[key]=Object.hasOwn(alt,key)?alt[key]:undefined;patch.aiAltVersion=undefined;patch.versionNamesV1=undefined;const oldLines=[...(meal.ingredients||[])];assignSharedRecipeFields(meal,patch);remapSelectionsAfterContentChange(meal,oldLines)}else assignSharedRecipeFields(meal,{aiAltVersion:undefined});
 const created={...copy,name:alt.mergedName||(meal.name+' (other version)'),id:id++,cat:meal.cat,rotation:meal.rotation,status:meal.status};meals.push(created);
 // Alphabetical place among its group's other recipes (not the bottom of the list).
 try{const order=normalizedUpNextOrder().filter(x=>x!==String(created.id)),at=order.map((x,i)=>[i,meals.find(m=>String(m.id)===x)]).filter(([,m])=>m&&m.cat===created.cat),cmp=(a,b)=>String(a||'').localeCompare(String(b||''),undefined,{sensitivity:'base'}),next=at.find(([,m])=>cmp(m.name,created.name)>0);order.splice(next?next[0]:at.length?at.at(-1)[0]+1:order.length,0,String(created.id));localStorage.setItem(UP_NEXT_ORDER_KEY,JSON.stringify(order))}catch(e){}
 // One Undo puts the merged recipe back.
 snapshot(before);persist();if(typeof renderList==='function')renderList({readOnly:true});return true;
}
// v530 (her 2026-12-01 design): versions are Version 1 (the original; for merges the recipe merged into) and Version 2, names never change.
// The recipe always opens on (and groceries/reminders use) the default; 'View version N' only changes the screen, remembered for the rest of the day.
const VERSION_VIEW_KEY='mealRotationVersionViewV1';
function recipeVersionNumbers(meal){const alt=meal?.aiAltVersion;if(!alt)return null;const merge=alt.merged===true||alt.fromMerge===true,defaultIsV1=merge?alt.kind==='original':alt.kind==='converted';return {def:defaultIsV1?1:2,other:defaultIsV1?2:1}}
function versionViewState(){let v=null;try{v=JSON.parse(localStorage.getItem(VERSION_VIEW_KEY)||'null')}catch(e){}return v&&v.day===cookingLocalDate(new Date())&&Array.isArray(v.ids)?v:{day:cookingLocalDate(new Date()),ids:[]}}
function viewingOtherVersion(meal){return !!meal?.aiAltVersion&&versionViewState().ids.includes(String(meal.id))}
function setViewingOtherVersion(meal,on){const v=versionViewState(),id=String(meal.id);v.ids=v.ids.filter(x=>x!==id);if(on)v.ids.push(id);try{localStorage.setItem(VERSION_VIEW_KEY,JSON.stringify(v))}catch(e){}}
/* v741 (S77): optional names for the two versions ('Stovetop', 'Grill'), kept by version number so they stay with their content when the default changes. Shown on the recipe page and in the version dialog only. */
function recipeVersionName(meal,n){const v=meal?.versionNamesV1;return v&&typeof v==='object'?String(v[n]||'').trim():''}
function recipeVersionLabel(meal,n,lower=false){const name=recipeVersionName(meal,n);return name||(lower?'version ':'Version ')+n}
function renameRecipeVersion(meal,n,name){const clean=String(name||'').trim().replace(/\s+/g,' ').slice(0,40),other=recipeVersionName(meal,n===1?2:1);if(clean&&clean.toLocaleLowerCase()===other.toLocaleLowerCase())throw Error('The other version is already called that.');snapshot();const next={...(meal.versionNamesV1||{})};if(clean)next[n]=clean;else delete next[n];assignSharedRecipeFields(meal,{versionNamesV1:Object.keys(next).length?next:undefined});persist()}
function deleteOtherRecipeVersion(meal){if(!meal?.aiAltVersion)return;snapshot();assignSharedRecipeFields(meal,{aiAltVersion:undefined,versionNamesV1:undefined});persist()}
function openRecipeVersionDialog(meal,onDone){
 /* v742 (S77, her layout): 'Default' with a radio row per version (tap = make it the default), then a pencil (rename in the row) and a trash (delete) beside each */
 const nums=recipeVersionNumbers(meal);if(!nums)return;const d=recipeImportDialog('Recipe versions');d.panel.classList.add('ai-version-dialog');
 const heading=document.createElement('strong');heading.className='ai-version-heading';heading.textContent='Select default';
 const list=document.createElement('div');list.className='recipe-bulk-choice-list ai-version-list';
 const error=document.createElement('p');error.className='recipe-bulk-error';error.setAttribute('role','status');
 const leave=action=>{d.navigate=true;d.close();setViewingOtherVersion(meal,false);action();onDone?.()};
 let editing=null;
 const icon=(kind,title,run)=>{const b=document.createElement('button');b.type='button';b.className='iconbtn ai-version-icon';setIconButton(b,kind,title);b.onclick=e=>{e.preventDefault();run()};return b};
 const draw=()=>{list.replaceChildren();error.textContent='';
  for(const n of [1,2]){const row=document.createElement('div');row.className='recipe-bulk-choice ai-version-row';
   if(editing===n){const input=document.createElement('input');input.type='text';input.className='ai-extra ai-version-input';input.maxLength=40;input.value=recipeVersionName(meal,n);input.placeholder='e.g. Stovetop or Grill';input.setAttribute('aria-label','Version name');
    const save=()=>{try{renameRecipeVersion(meal,n,input.value);editing=null;draw();onDone?.()}catch(e){error.textContent=e.message}};
    input.onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();save()}};row.append(input,icon('save','Save name',save),icon('cancel','Cancel',()=>{editing=null;draw()}));list.append(row);setTimeout(()=>input.focus({preventScroll:true}),0);continue}
   const label=document.createElement('label');label.className='ai-version-pick';const radio=document.createElement('input');radio.type='radio';radio.name='recipe-version-default';radio.checked=n===nums.def;
   radio.onchange=()=>{if(n===nums.def)return;const was=recipeVersionLabel(meal,n);leave(()=>{switchRecipeVersion(meal);clearUndoNote()})};
   const name=document.createElement('span');name.className='ai-version-name';name.textContent=recipeVersionLabel(meal,n);label.append(radio,name);
   row.append(label,icon('rename','Rename '+recipeVersionLabel(meal,n,true),()=>{editing=n;draw()}),icon('delete','Delete '+recipeVersionLabel(meal,n,true),()=>{const was=recipeVersionLabel(meal,n);leave(()=>{if(n===nums.def)discardRecipeVersion(meal);else deleteOtherRecipeVersion(meal);showServingUndoToast(was+' deleted',refreshViewerAfterUndo)})}));list.append(row)}};
 draw();d.panel.append(heading,list,error);
 if(meal.aiAltVersion?.merged===true){const b=document.createElement('button');b.type='button';b.className='ai-choice';const t=document.createElement('span');t.className='ai-choice-title';t.textContent='Unmerge into two recipes';b.append(t);b.onclick=()=>leave(()=>{if(unmergeRecipeVersion(meal))showServingUndoToast('Recipes unmerged',refreshViewerAfterUndo)});d.panel.append(b)}
}
let aiTastesOpen=false,aiPasteOpen=false,aiLikePasteOpen=false,tidyFillReturnPending=false;
// ---- v438: Ask AI part 2 - recipe ideas, one at a time ----
// A refill asks the AI for ~10 recipes (one paste); they wait in a hidden queue and one is shown per period
// (every week / 2 weeks / 4 weeks, or paused). Save -> AI recipes; Pin -> top of a group's Not in rotation;
// Try this week -> AI recipes + the Schedule dialog; Not for us -> remembered and sent with later refills.
// Doing nothing is neutral: the next idea simply takes its place when it is due. Kept on this device only.
const AI_SUGGEST_KEY='mealRotationAiSuggestionsV1',AI_SUGGEST_PACES={week:7,'2weeks':14,month:28},AI_SUGGEST_DAY=864e5;
function aiSuggestState(){
 let v=null;try{v=JSON.parse(localStorage.getItem(AI_SUGGEST_KEY)||'null')}catch(e){}v=v&&typeof v==='object'?v:{};
 const names=list=>Array.isArray(list)?list.filter(x=>typeof x==='string'&&x.trim()).slice(-80):[];
 return {queue:Array.isArray(v.queue)?v.queue.filter(x=>x&&typeof x==='object'&&x.name):[],current:v.current&&typeof v.current==='object'&&v.current.name?v.current:null,shownAt:Number(v.shownAt)||0,pace:AI_SUGGEST_PACES[v.pace]?v.pace:'week',paused:v.paused===true,seen:v.seen!==false,suggested:names(v.suggested),rejected:names(v.rejected),lastGroup:typeof v.lastGroup==='string'?v.lastGroup:''};
}
function saveAiSuggestState(state){try{localStorage.setItem(AI_SUGGEST_KEY,JSON.stringify(state))}catch(e){}}
function aiSuggestNextAt(state){return state.shownAt?state.shownAt+AI_SUGGEST_PACES[state.pace]*AI_SUGGEST_DAY:0}
// Bring in the next idea when one is due (first ever, or the period since the last one has passed).
// v443: no schedule (her call 2026-11-25): an idea waits until it is used; the next one comes in right after.
function aiSuggestTick(now=Date.now()){
 const state=aiSuggestState();if(state.current||!state.queue.length)return state;
 aiSuggestShowNext(state,now);return state;
}
// v439: an idea that was shown but not acted on goes to the back of the queue (it circles back later).
// v521: ideas go around the weekly groups of the current plan in page order (one group after another).
function aiWeeklyGroups(){const weekly=new Set(Object.values(weekdayCategories||{}).flatMap(v=>[].concat(v||[])));return masterOrderedGroups([...cats]).filter(c=>weekly.has(c))}
// v522: she picks which groups get ideas (remembered; first time = the weekly groups). Change any time.
const AI_IDEA_GROUPS_KEY='mealRotationAiIdeaGroupsV1';
function aiIdeaGroups(){let v=null;try{v=JSON.parse(localStorage.getItem(AI_IDEA_GROUPS_KEY)||'null')}catch(e){}if(Array.isArray(v)){const set=new Set(v);const list=masterOrderedGroups([...cats]).filter(c=>set.has(c));if(list.length)return list}return aiWeeklyGroups()}
function openAiIdeaGroups(onSend){
 const chosen=new Set(aiIdeaGroups()),weekly=new Set(aiWeeklyGroups()),order=masterOrderedGroups([...cats]);
 const d=recipeBulkDialog('Groups for ideas',null,true);d.overlay.classList.add('ai-idea-groups-dialog');const help=document.createElement('p');help.className='muted';help.textContent=onSend?'Tick the groups you want ideas for. You get one idea per group.':'Tick the groups you want ideas for. Ideas you already have come up for these groups first.';
 const list=document.createElement('div');list.className='recipe-bulk-choice-list ai-idea-group-list';const err=document.createElement('p');err.className='recipe-bulk-error';err.setAttribute('role','status');
 for(const [title,names]of [['Weekly meal groups',order.filter(c=>weekly.has(c))],['Other meal groups',order.filter(c=>!weekly.has(c))]]){if(!names.length)continue;const h=document.createElement('p');h.className='group-ideas-kind';h.textContent=title;list.append(h);for(const c of names){const label=document.createElement('label');label.className='recipe-bulk-choice';const check=document.createElement('input');check.type='checkbox';check.className='check';check.checked=chosen.has(c);check.onchange=()=>{check.checked?chosen.add(c):chosen.delete(c);err.textContent=''};const t=document.createElement('span');t.textContent=c;label.append(check,t);list.append(label)}}
 const actions=document.createElement('div');actions.className='meal-unified-actions';const ok=document.createElement('button'),no=document.createElement('button');ok.type=no.type='button';setIconButton(ok,'save',onSend?'Send to AI':'Save groups for ideas');setIconButton(no,'cancel','Cancel');no.onclick=()=>d.close();
 ok.onclick=()=>{const picked=order.filter(c=>chosen.has(c));if(!picked.length){err.textContent='Tick at least one group.';return}try{localStorage.setItem(AI_IDEA_GROUPS_KEY,JSON.stringify(picked))}catch(e){}d.close();if(onSend)onSend(picked);else renderList({readOnly:true})};
 actions.append(ok,no);d.panel.append(...(onSend?[aiSourceTabs()]:[]),help,list,err,actions);
}
function aiIdeaGroupsLine(){const g=aiIdeaGroups();if(!g.length)return null;const row=document.createElement('p');row.className='muted ai-idea-groups-line';row.append('Ideas for: '+g.join(', ')+' · ');const b=document.createElement('button');b.type='button';b.className='ai-suggest-link ai-idea-groups-change';b.textContent='Change';b.onclick=()=>openAiIdeaGroups(null);row.append(b);return row}
function aiSuggestPickIndex(state){const order=aiIdeaGroups();if(order.length){const start=order.indexOf(state.lastGroup)+1;for(let i=0;i<order.length;i++){const g=order[(start+i)%order.length],at=state.queue.findIndex(x=>x.aiGroup===g);if(at>=0)return at}}return 0}
function aiSuggestShowNext(state,now=Date.now()){if(state.current)state.queue.push(state.current);state.current=state.queue.splice(aiSuggestPickIndex(state),1)[0]||null;if(state.current?.aiGroup)state.lastGroup=state.current.aiGroup;state.shownAt=now;state.seen=!state.current;if(state.current)state.suggested=[...state.suggested.filter(n=>n!==state.current.name),state.current.name].slice(-80);saveAiSuggestState(state)}
function aiSuggestDot(){return false} // v443: no dot on the Ask AI tab (an idea is always waiting)
function aiSuggestDotV440(){try{if(typeof aiFeaturesOn==='function'&&!aiFeaturesOn())return false;const state=aiSuggestTick();return !!state.current&&!state.seen}catch(e){return false}}
function addAiSuggestionsFromAnswer(answer){
 const state=aiSuggestState(),known=new Set([...state.queue.map(x=>x.name),...(state.current?[state.current.name]:[]),...state.rejected,...meals.filter(m=>m.name&&!m._scheduledEditorDraft).map(m=>m.name)].map(x=>String(x).trim().toLowerCase()));
 let added=0;
 for(const part of splitAiAnswer(answer)){
  let item;try{item=askAiItemFromAnswer(part)}catch(e){continue}
  const key=String(item.name||'').trim().toLowerCase();if(!key||known.has(key))continue;known.add(key);
  item.aiWhy=((part.match(/^\s*(?:\*\*)?Why(?:\*\*)?\s*:\s*(?:\*\*)?\s*(.+)$/im)||[])[1]||'').replace(/\*\*/g,'').trim();
  {const g=((part.match(/^\s*(?:\*\*)?Group(?:\*\*)?\s*:\s*(?:\*\*)?\s*(.+)$/im)||[])[1]||'').replace(/\*\*/g,'').trim().toLowerCase();const hit=g&&cats.find(c=>c.toLowerCase()===g);if(hit)item.aiGroup=hit;else delete item.aiGroup}
  state.queue.push(JSON.parse(JSON.stringify(item)));added++;
 }
 if(!added){aiToast('No new recipes were found in that answer.');return}
 saveAiSuggestState(state);setAiPending(null);aiPasteOpen=false;aiSuggestTick();renderList({readOnly:true});
 aiToast(added===1?'1 recipe idea added.':added+' recipe ideas added. You’ll see one at a time.');
}
async function refillAiSuggestions(){if(cats.length&&!refillAiSuggestions.picked){openAiIdeaGroups(()=>{refillAiSuggestions.picked=true;refillAiSuggestions().finally(()=>{refillAiSuggestions.picked=false})});return}
 const groups=aiIdeaGroups().map(c=>({name:c,examples:meals.filter(m=>m.cat===c&&m.rotation&&!m.temporaryMeal).slice(0,3).map(m=>m.name).join(', ')}));const web=aiFromWeb(),text=buildAiJobRequest('suggest',{...(groups.length?{groups}:{count:10}),web});setAiPending({job:'suggest',...(web?{web:true}:{}),at:Date.now()});const note=await sendAiRequest(text);aiToast(note);renderList({readOnly:true});
}
// v633: on an open Meal Groups card, asks AI for new recipes for that group. v1032 (S311): first written by the AI or found on websites.
// The answer is pasted on the Ask AI tab and added straight into the group's Paused meals (see addGroupRecipesFromAnswer).
function aiGroupIdeasNode(category){
 if(!category||typeof aiFeaturesOn==='function'&&!aiFeaturesOn())return null;
 const box=document.createElement('div');box.className='group-ai-ideas';
 const button=document.createElement('button');button.type='button';button.className='group-ai-ideas-toggle';
 button.innerHTML='<svg viewBox="0 0 24 24" aria-hidden="true" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3l1.8 4.7L18.5 9.5l-4.7 1.8L12 16l-1.8-4.7L5.5 9.5l4.7-1.8z"/><path d="M19 15l.8 2.2L22 18l-2.2.8L19 21l-.8-2.2L16 18l2.2-.8z"/></svg>';
 const label=document.createElement('span');label.textContent='Ask AI for recipes for '+category;button.append(label);
 button.onclick=e=>{e.preventDefault();e.stopPropagation();openAiGroupSource(category)};box.append(button);return box;
}
function openAiGroupSource(category){
 const d=compactMealDialog('New recipes for '+category,'New recipes for '+category,{sheet:true});d.box.classList.add('ai-recipe-menu');const list=document.createElement('div');list.className='ai-choice-list';
 for(const [web,icon,title,line]of [[false,'write','Written by AI','New recipes, made for your tastes'],[true,'finds','From websites','Real recipes, with links to look at first']]){const b=document.createElement('button');b.type='button';b.className='ai-choice';const text=document.createElement('span');text.className='ai-choice-text';for(const [cls,value]of [['ai-choice-title',title],['ai-choice-line',line]]){const s=document.createElement('span');s.className=cls;s.textContent=value;text.append(s)}b.append(aiJobIcon(icon),text);b.setAttribute('aria-label',title);b.onclick=()=>{d.close();setTimeout(()=>sendAiGroupRecipes(category,web),0)};list.append(b)}
 d.box.append(list);
}
// Same as the other Ask AI buttons: send, then wait for the answer on the Ask AI tab.
async function sendAiGroupRecipes(category,web=false){const text=buildAiJobRequest('group',{web,group:category,examples:meals.filter(m=>m.cat===category&&!m.temporaryMeal&&!m.spiceMix).slice(0,40).map(m=>m.name)});setAiPending({job:'group',group:category,...(web?{web:true}:{}),at:Date.now()});const note=await sendAiRequest(text);aiToast(note);setTimeout(()=>{showTop=true;groceryTabActive=false;allMealsActive=false;aiTabActive=true;editId=null;render();window.scrollTo(0,0)},0)}
// The pasted answer becomes recipes in the group's Paused meals; then she lands on the group with them highlighted.
function addGroupRecipesFromAnswer(answer,group,showError){
 let items=[];try{for(const part of splitAiAnswer(answer))items.push(askAiItemFromAnswer(part))}catch(err){showError(err.message);return}
 if(!items.length){showError('No recipes were found in that answer.');return}
 if(!cats.includes(group)){showError('The group '+group+' no longer exists.');return}
 let ids=[];try{snapshot();for(const item of items){const record=aiImportRecord(item),meal={...record,id:id++,cat:'',aiRecipe:true,aiAdded:true,rotation:false};meals.push(meal);ids.push(String(meal.id))}persist();
  applyRecipeBulk(ids,{status:'up-next'},{bulkGroups:{sourceGroup:'',changes:{[group]:true},groups:[],add:false,remove:false,newGroups:[]}})}
 catch(err){showError('Could not add the recipes to '+group+': '+(err.message||'unknown problem')+(ids.length?' They are saved under AI recipes.':''));return}
 setAiPending(null);aiPasteOpen=false;const names=ids.map(x=>meals.find(m=>String(m.id)===x)?.name).filter(Boolean);
 openMasterCategories(group);setMasterRecipeSectionOpen(group,false,true);render();
 requestAnimationFrame(()=>requestAnimationFrame(()=>{const rows=ids.map(x=>document.querySelector('.master-category-meal[data-meal-id="'+x+'"]')).filter(Boolean);rows.forEach(r=>r.classList.add('search-locate-flash'));if(rows[0])rows[0].scrollIntoView({behavior:'smooth',block:'center'});setTimeout(()=>rows.forEach(r=>r.classList.remove('search-locate-flash')),1700)}));
 showServingUndoToast(names.length===1?'Added '+names[0]+' to '+group+(appPlansMeals()?' (Paused).':'.'):'Added '+names.length+' recipes to '+group+(appPlansMeals()?' (Paused).':'.'),()=>{/* adding is two history steps (save, then move): undo both */if(ids.some(x=>meals.some(m=>String(m.id)===x)))document.getElementById('undo')?.click()});
}
/* ---- S311 (v1032): recipes the AI found on websites. The pasted answer (Title / Group / About / Link) becomes a list on the Ask AI page, kept on this
   device until its x; nothing is a recipe yet. Open page shows the site, Import runs the ordinary website import and its review. ---- */
const AI_FINDS_KEY='mealRotationAiWebFindsV1';
let aiFindReview=false;/* the open review came from a find: afterwards back to the list */
function aiFindUrl(value,bare=false){
 const text=String(value||''),pattern=/https?:\/\/(?:[^\s()<>\[\]"]|\([^\s()<>]*\))+/i,md=text.match(/\]\(\s*<?(https?:\/\/(?:[^\s()<>]|\([^\s()<>]*\))+)/i);let raw=md?md[1]:(text.match(pattern)||[])[0]||'';
 if(!raw&&bare){const word=text.replace(/[*_`<>]/g,'').trim().split(/\s/)[0];if(/^(?:[a-z0-9-]+\.)+[a-z]{2,}\/\S+$/i.test(word))raw='https://'+word}
 raw=raw.replace(/[.,;:!?'"*_`\\]+$/,'');
 try{let u=new URL(raw);const inner=/(^|\.)google\.[a-z.]+$/i.test(u.hostname)&&u.pathname==='/url'&&(u.searchParams.get('q')||u.searchParams.get('url'));if(inner)u=new URL(inner);
  if(!['http:','https:'].includes(u.protocol)||!u.hostname.includes('.')||u.username||u.password)return '';for(const key of [...u.searchParams.keys()])if(/^(?:utm_|srsltid$|gclid$|fbclid$)/i.test(key))u.searchParams.delete(key);u.hash='';
  if(u.pathname==='/'&&!u.search||/^\/search\/?$/i.test(u.pathname))return '';/* a home page or a search is not a recipe */return u.href}catch(e){return ''}
}
function aiFindText(value){return String(value||'').replace(/!?\[([^\]]*)\]\([^)]*\)/g,'$1').replace(/【[^】]*】|[\uE000-\uF8FF]+/g,'').replace(/\s*\[\d+(?:\s*,\s*\d+)*\]/g,'').replace(/\*\*|__|`/g,'').replace(/^[\s>#*•-]+|[\s*]+$/g,'').replace(/^\d+[.)]\s+/,'').replace(/\s+/g,' ').trim()}
// asked=false (not sent as a website request): only an answer that has the Link lines counts.
function parseAiFinds(answer,asked=true){
 const text=String(answer||'').replace(/\r/g,'').replace(/^```[a-z]*$/gim,''),lead='^[\\s>*_#•-]*(?:\\d+[.)]\\s*)?[*_]*',starts=[...text.matchAll(new RegExp(lead+'Title[*_]*\\s*:','gim'))].map(m=>m.index),items=[];let skipped=0;
 const field=(block,name)=>(block.match(new RegExp(lead+'(?:'+name+')[*_]*\\s*:[*_]*[ \\t]*(.*(?:\\n(?=[ \\t]*(?:https?:|\\[)).*)?)$','im'))||[])[1]||'';
 const stars=t=>{const m=aiFindText(t).match(/([0-5](?:[.,]\d+)?)(?!\d)/);if(!m)return null;const n=aiFindText(t).slice(m.index+m[0].length).replace(/^\s*(?:\/|out of)\s*5(?:\.0)?/i,'').match(/\d[\d,]*/);return {value:parseFloat(m[1].replace(',','.')),count:n?parseInt(n[0].replace(/,/g,''),10):0}};
 const add=(name,url,about='',group='',rating='')=>{const key=clippedRecipeUrlKey(url);if(!url||!key){skipped++;return}if(items.some(x=>clippedRecipeUrlKey(x.url)===key))return;items.push({name:(aiFindText(name).replace(/^["“”]+|["“”]+$/g,'')||new URL(url).hostname).slice(0,160),url,about:aiFindText(about).slice(0,400),group:cats.find(c=>c.toLowerCase()===aiFindText(group).toLowerCase())||'',...(stars(rating)?{rating:stars(rating)}:{})})};
 if(starts.length)starts.forEach((at,i)=>{const block=text.slice(at,starts[i+1]??text.length),link=field(block,'Link|URL|Source|Website');if(!asked&&!link)return;add(field(block,'Title'),aiFindUrl(link,true)||(asked?aiFindUrl(block):''),field(block,'About|Description|Why'),field(block,'Group'),field(block,'Rating|Stars'))});
 else if(asked){let last='';for(const line of text.split('\n')){const url=aiFindUrl(line);if(!url){if(line.trim())last=line;continue}const label=(line.match(/\[([^\]]+)\]\(/)||[])[1]||'',plain=aiFindText(line.replace(/https?:\/\/\S+/g,'').replace(/\b(?:link|url|source)\s*:/i,'')).replace(/[\s:–—-]+$/,'');
  add(label&&!/^https?:|\.[a-z]{2,}(?:\/|$)|^(?:link|here|recipe|source|view|see)\b/i.test(label)?label:!label&&plain?plain:last||plain,url);last=''}}
 return {items,skipped};
}
function aiFinds(){try{const v=JSON.parse(localStorage.getItem(AI_FINDS_KEY)||'[]');return Array.isArray(v)?v.filter(x=>x&&typeof x==='object'&&typeof x.name==='string'&&/^https?:\/\//i.test(x.url||'')):[]}catch(e){return []}}
function saveAiFinds(list){try{if(list.length)localStorage.setItem(AI_FINDS_KEY,JSON.stringify(list.slice(0,40)));else localStorage.removeItem(AI_FINDS_KEY);return true}catch(e){return false}}
// True when the pasted answer was website finds (or should have been); false leaves it to the written-recipe path.
function takeAiFindsAnswer(answer,showError){
 const pending=aiPending(),web=pending?.web===true;if(pending&&!['fridge','write','group','suggest'].includes(pending.job))return false;if(!String(answer||'').trim())return false;
 const written=/^[\s#*]*ingredients[\s*:]*$/im.test(answer);if(!web&&written)return false;
 const {items,skipped}=parseAiFinds(answer,web);
 if(!items.length){if(!web||written)return false;/* the AI wrote recipes after all: use them */showError('No recipe links were found in that answer. If your AI can’t search the web, turn its web search on or choose another AI in Settings.');return true}
 for(const x of items)if(pending?.group)x.group=pending.group;const fresh=new Set(items.map(x=>clippedRecipeUrlKey(x.url)));
 if(!saveAiFinds([...items,...aiFinds().filter(x=>!fresh.has(clippedRecipeUrlKey(x.url)))])){showError('The recipes could not be saved on this device.');return true}
 if(pending?.job==='suggest'){const state=aiSuggestState(),names=new Set(items.map(x=>x.name));state.suggested=[...state.suggested.filter(n=>!names.has(n)),...names].slice(-80);saveAiSuggestState(state)}
 setAiPending(null);aiPasteOpen=false;aiOpenCard='finds';aiOpenCardTouched=true;aiFindsOutOpen=false;renderList({readOnly:true});aiRevealOpenCard();
 checkAiFinds(items).then(()=>{if(aiTabActive&&editId===null&&!recipeViewer)renderList({readOnly:true});const now=aiFinds(),mine=now.filter(x=>fresh.has(clippedRecipeUrlKey(x.url))),out=mine.filter(x=>x.out).length,kept=mine.length-out;
  aiToast((kept===1?'1 recipe found.':(kept||'No')+' recipes found.')+(out?' '+out+' left out: see the end of the list.':'')+(skipped?' '+skipped+' had no usable link.':''))});return true;
}
/* S331 (her notes 2026-12-27 8:08 AM): each page is read as soon as the answer is pasted, so what is offered is rated 4.5 or more and can be imported. What was left out
   waits, with the reason, at the end of the list. A page that could not be reached at all (offline, too slow) stays in the list unchecked. */
const aiFindPages=new Map();/* pages read in this session: url -> what the website import read */
let aiFindsOutOpen=false;
async function readAiFindPages(items,message,done){
 const progress=showImportProgressDialog(message),queue=[...items];let stopped=false;progress.cancelled.then(()=>{stopped=true});
 const worker=async()=>{while(queue.length&&!stopped){const item=queue.shift();let lines=aiFindPages.get(item.url)||null,error=null;if(!lines)try{lines=await importIngredientsFromWebsite(item.url,progress.signal);aiFindPages.set(item.url,lines)}catch(e){error=e}if(!stopped)done(item,lines,error)}};
 try{await Promise.race([Promise.all(Array.from({length:Math.min(5,items.length)},worker)),progress.cancelled])}finally{progress.close()}return !stopped;
}
function aiFindFailure(error){const reasons=error?.importReasons||[];return reasons.includes('error 404')?'The page doesn’t exist':siteRefused(reasons)||reasons.length&&reasons.every(r=>r==='no recipe found')?'Can’t be imported':''}
function aiFindUnclear(lines){return !lines.length||!!websiteImportWarning(lines)||!lines.recipeDetails?.instructions?.some(b=>b.type==='step')}
async function checkAiFinds(items){
 const results=new Map(),todo=items.filter(x=>!savedRecipeWithUrl(x.url));if(!todo.length)return;
 await readAiFindPages(todo,todo.length===1?'Checking the recipe’s page…':'Checking '+todo.length+' recipe pages…',(item,lines,error)=>{
  if(!lines){results.set(item.url,{out:aiFindFailure(error)});return}
  const rating=lines.rating||item.rating||null;results.set(item.url,{rating,flags:restrictionConflicts(lines).map(f=>f.line).slice(0,6),out:!rating?'No rating on its page':Math.round(rating.value*10)<45?'Rated '+aiFindStars(rating):''})});
 saveAiFinds(aiFinds().map(x=>results.has(x.url)?{...x,...results.get(x.url)}:x));
}
/* S331 (her note 2026-12-27 8:11 AM): once everything offered is imported, the list is gone when she leaves the Ask AI page (not while a recipe from it is open) */
function closeFinishedAiFinds(){if(showTop&&aiTabActive||editId!==null||recipeViewer||aiFindReview||tourStaging)return;const all=aiFinds(),offered=all.filter(x=>!x.out);if(offered.length&&offered.every(x=>savedRecipeWithUrl(x.url))){saveAiFinds([]);if(aiOpenCard==='finds')aiOpenCard=null}}
function aiFindStars(rating){return (Math.round(rating.value*10)/10)+' stars'+(rating.count?' ('+rating.count.toLocaleString()+')':'')}
async function importAllAiFinds(){
 const todo=aiFinds().filter(x=>!x.out&&!savedRecipeWithUrl(x.url)),read=new Map();if(!todo.length)return;
 if(!await readAiFindPages(todo,'Importing '+todo.length+' recipes…',(item,lines)=>read.set(item.url,lines)))return;/* X: nothing was added */
 const good=todo.filter(x=>read.get(x.url)&&!aiFindUnclear(read.get(x.url))),failed=todo.filter(x=>!good.includes(x));
 if(good.length){snapshot();for(const item of good){const lines=read.get(item.url),details=lines.recipeDetails||{},group=cats.includes(item.group)?item.group:'';
  meals.push({...aiImportRecord({...details,ingredients:[...lines],name:details.name||item.name,url:item.url,importSourceId:'ai-find:'+Date.now().toString(36)+Math.random().toString(36).slice(2,6)}),groceryStaplesOff:true,id:id++,cat:group,rotation:false,...(group?{}:{clippedRecipe:true})})}persist()}
 const notes=new Map(failed.map(x=>[x.url,read.get(x.url)?'Only partly readable. Import it by itself to check it.':'Couldn’t be imported']));saveAiFinds(aiFinds().map(x=>notes.has(x.url)?{...x,note:notes.get(x.url)}:x));
 renderList({readOnly:true});const missed=failed.length?(failed.length===1?failed[0].name+' wasn’t imported.':failed.length+' weren’t imported and are still in the list.'):'';
 if(good.length)showServingUndoToast('Imported '+good.length+(good.length===1?' recipe':' recipes')+(missed?'. '+missed:''));else aiToast(missed);
}
function renderAiFinds(body){
 const list=document.createElement('div');list.className='ai-finds';
 const tip=document.createElement('p');tip.className='muted ai-finds-tip';tip.textContent='An AI can get a link wrong, and some websites can’t be read. If Import doesn’t work, you can paste the recipe’s text instead.';body.append(tip);
 const drop=(gone,note)=>{const before=aiFinds();saveAiFinds(before.filter(x=>!gone(x)));if(!aiFinds().length)aiOpenCard=null;renderList({readOnly:true});aiToast(note,{action:{label:'Undo',run:()=>{const now=aiFinds(),have=new Set(now.map(x=>x.url)),was=new Set(before.map(x=>x.url));saveAiFinds([...now.filter(x=>!was.has(x.url)),...before.filter(x=>have.has(x.url)||gone(x))]);if(aiTabActive&&editId===null&&!recipeViewer){aiOpenCard='finds';renderList({readOnly:true})}}}})};
 const all=aiFinds(),finds=all.filter(x=>!x.out),out=all.filter(x=>x.out),todo=finds.filter(x=>!savedRecipeWithUrl(x.url));
 if(todo.length>1){const every=document.createElement('button');every.type='button';every.className='smallbtn ai-primary ai-finds-all';every.textContent='Import all ('+todo.length+')';every.onclick=importAllAiFinds;tip.before(every)}
 for(const item of finds){
  const row=document.createElement('div');row.className='ai-find';const saved=savedRecipeWithUrl(item.url);
  if(saved){/* S331: only its title and 'Imported'; a tap opens the recipe */row.classList.add('is-imported');const open=document.createElement('button');open.type='button';open.className='ai-find-done';const title=document.createElement('strong'),state=document.createElement('span');title.textContent=item.name;state.className='muted';state.textContent='Imported';open.append(title,state);open.onclick=()=>openSavedMealRecipe(saved,null,captureMealEditorOrigin());row.append(open);list.append(row);continue}
  const head=document.createElement('div');head.className='ai-find-head';const name=document.createElement('strong');name.textContent=item.name;
  const x=document.createElement('button');x.type='button';x.className='iconbtn ai-find-x';setIconButton(x,'cancel','Remove '+item.name);x.onclick=()=>drop(y=>y.url===item.url,'Removed '+item.name);head.append(name,x);row.append(head);
  if(item.about){const p=document.createElement('p');p.className='ai-find-about';p.textContent=item.about;row.append(p)}
  const site=document.createElement('p');site.className='muted ai-find-site';site.textContent=[item.rating?aiFindStars(item.rating):'',new URL(item.url).hostname.replace(/^www\./,''),item.group&&cats.includes(item.group)?'For '+item.group:''].filter(Boolean).join(' · ');row.append(site);for(const text of [item.flags?.length?'Check: '+item.flags.join(', '):'',item.note])if(text){const warn=document.createElement('p');warn.className='ai-multi-flag ai-find-site';warn.textContent=text;row.append(warn)}
  const acts=document.createElement('div');acts.className='ai-send-actions';const open=document.createElement('button'),add=document.createElement('button');open.type=add.type='button';open.className='smallbtn';open.textContent='Open page';open.setAttribute('aria-label','Open the page for '+item.name);open.onclick=()=>window.open(item.url,'_blank','noopener');
  add.className='smallbtn ai-primary';add.textContent='Import';add.setAttribute('aria-label','Import '+item.name);add.onclick=()=>importAiFind(item);acts.append(open,add);row.append(acts);list.append(row)}
 body.append(list);if(todo.length)dismissibleTip(body,tip,'ai-finds-tip');else tip.remove();
 if(out.length){const more=document.createElement('button');more.type='button';more.className='ai-suggest-link ai-finds-out';more.setAttribute('aria-expanded',String(aiFindsOutOpen));more.textContent=(aiFindsOutOpen?'Hide left out':'Left out')+' ('+out.length+')';more.onclick=()=>{aiFindsOutOpen=!aiFindsOutOpen;renderList({readOnly:true})};body.append(more);
  if(aiFindsOutOpen){const box=document.createElement('div');box.className='ai-finds';for(const item of out){const open=document.createElement('button');open.type='button';open.className='ai-find ai-find-done';open.setAttribute('aria-label','Open the page for '+item.name);const title=document.createElement('strong'),why=document.createElement('span');title.textContent=item.name;why.className='muted';why.textContent=item.out+' · '+new URL(item.url).hostname.replace(/^www\./,'');open.append(title,why);open.onclick=()=>window.open(item.url,'_blank','noopener');box.append(open)}body.append(box)}}
 if(all.length>1||finds.length>todo.length||out.length){const clear=document.createElement('button');clear.type='button';clear.className='ai-suggest-link ai-finds-clear';clear.textContent='Clear the list';clear.onclick=()=>drop(()=>true,'List cleared');body.append(clear)}
}
async function importAiFind(item){
 const saved=savedRecipeWithUrl(item.url);if(saved){const choice=await askSharedRecipeDuplicate(saved);if(choice==='open'){openSavedMealRecipe(saved,null,captureMealEditorOrigin());return}if(choice!=='again')return}
 openRecipeImportSourcePicker('website',true,false,item);
}
function showAiFindRestrictions(item){
 const flags=restrictionConflicts(item?.ingredients);if(!flags.length)return;
 const place=()=>{const card=document.querySelector('#editor .meal-card-edit-mode'),fields=document.querySelector('#editor .meal-editor-fields');if(!card&&!fields)return;const note=document.querySelector('#editor .import-restriction-flags')||restrictionNote(flags);if(card){if(card.nextElementSibling!==note)card.after(note)}else if(!note.isConnected)fields.prepend(note)};
 place();requestAnimationFrame(()=>requestAnimationFrame(place));setTimeout(place,300);
}
function saveAiSuggestionMeal(item){
 snapshot();const record=aiImportRecord(item),meal={...record,id:id++,cat:'',aiRecipe:true,aiAdded:true,rotation:false};meals.push(meal);persist();return meal;
}
// Same as Move from AI recipes: the chosen group's Not in rotation list, pinned at the top.
function pinAiSuggestionMeal(meal,anchor,done){
 const picked=[String(meal.id)];if(recipeBulkMode){done(false);return}
 const saved=[recipeBulkSourceGroup,new Set(recipeBulkIds)];recipeBulkSourceGroup='';recipeBulkIds=new Set(picked);
 try{chooseBulkGroups(null,change=>{if(bulkGroupChangePending(picked,change)){applyRecipeBulk(picked,{status:'up-next',upNextStar:true},{bulkGroups:change});placeUpNextFirst(meals.find(m=>String(m.id)===picked[0]));done(true)}},anchor)}finally{[recipeBulkSourceGroup,recipeBulkIds]=saved}
}
// v521: an idea made for a group goes into that group's Not in rotation (pinned to the top for Pin).
function placeAiSuggestionInGroup(meal,group,pin){applyRecipeBulk([String(meal.id)],pin?{status:'up-next',upNextStar:true}:{status:'up-next'},{bulkGroups:{sourceGroup:'',changes:{[group]:true},groups:[],add:false,remove:false,newGroups:[]}});if(pin){const m=meals.find(x=>String(x.id)===String(meal.id));if(m)placeUpNextFirst(m)}}
function aiSuggestTimes(item){
 const parts=[];const t=v=>{const n=Number(v);return Number.isFinite(n)&&n>0?(n>=60?Math.floor(n/60)+'h'+(n%60?' '+n%60+'m':''):n+'m'):''};
 if(t(item.prep))parts.push(t(item.prep)+' prep');if(t(item.cook))parts.push(t(item.cook)+' cook');if(Number(item.servings)>0)parts.push('serves '+item.servings);return parts.join(' · ');
}
let aiSuggestChoice='',aiSuggestRecipeOpen=false;
function renderAiSuggestionCard(inline=false){
 const state=aiSuggestTick(),card=document.createElement(inline?'div':'section');card.className=inline?'ai-suggest-card ai-suggest-inline':'ai-suggest-card master-category-card';
 if(!inline){const head=document.createElement('div');head.className='ai-suggest-head';const label=document.createElement('span');label.className='ai-suggest-label';label.textContent='Recipe idea';head.append(label);card.append(head)}
 const pending=aiPending()?.job==='suggest';
 const refill=(text,primary)=>{const b=document.createElement('button');b.type='button';b.className=primary?'smallbtn ai-primary ai-suggest-refill':'ai-suggest-link ai-suggest-refill';b.textContent=text;b.onclick=refillAiSuggestions;return b};
 const item=state.current;
 if(!item){
  const p=document.createElement('p');p.className='ai-suggest-why';p.textContent=pending?'Waiting for new ideas. Paste the AI’s answer in Paste an answer.':'No ideas waiting.';card.append(p);
  if(!pending&&!cats.length)card.append(aiSourceTabs());if(!pending)card.append(refill(cats.length?'Get more recipes':'Get 10 more ideas',true));{const line=aiIdeaGroupsLine();if(line)card.append(line)}
  return card;
 }
 if(!state.seen){state.seen=true;saveAiSuggestState(state)}
 const home=item.aiGroup&&cats.includes(item.aiGroup)?item.aiGroup:'';if(home){const g=document.createElement('p');g.className='ai-suggest-group';g.textContent='For '+home;card.append(g)}
 const name=document.createElement('h3');name.className='ai-suggest-name';name.textContent=item.name;card.append(name);
 if(item.aiWhy){const why=document.createElement('p');why.className='ai-suggest-why';why.textContent=item.aiWhy;card.append(why)}
 const times=aiSuggestTimes(item);if(times){const meta=document.createElement('p');meta.className='muted ai-suggest-meta';meta.textContent=times;card.append(meta)}
 // v444: the recipe stays behind 'See recipe' (only name, why and times show).
 const see=document.createElement('button');see.type='button';see.className='ai-suggest-link ai-suggest-see';see.setAttribute('aria-expanded',String(aiSuggestRecipeOpen));see.textContent=aiSuggestRecipeOpen?'Hide recipe':'See recipe';see.onclick=()=>{aiSuggestRecipeOpen=!aiSuggestRecipeOpen;renderList({readOnly:true})};card.append(see);
 if(aiSuggestRecipeOpen){const body=document.createElement('div');body.className='ai-suggest-recipe';const ing=document.createElement('ul');for(const line of item.ingredients||[]){const li=document.createElement('li');li.textContent=String(typeof line==='string'?line:line?.text||'');ing.append(li)}const steps=document.createElement('ol');for(const block of item.instructions||[]){if(block?.type!=='step'||!String(block.text||'').trim())continue;const li=document.createElement('li');li.textContent=block.text;steps.append(li)}const h1=document.createElement('strong');h1.textContent='Ingredients';const h2=document.createElement('strong');h2.textContent='Steps';if(ing.children.length)body.append(h1,ing);if(steps.children.length)body.append(h2,steps);if(body.children.length)card.append(body)}
 const closeCard=()=>{aiSuggestChoice='';aiSuggestRecipeOpen=false;if(typeof aiOpenCard!=='undefined'&&aiOpenCard==='idea')aiOpenCard=null;renderList({readOnly:true})};
 const used=()=>{const s=aiSuggestState();s.current=null;saveAiSuggestState(s);aiSuggestChoice=''};
 const choices=document.createElement('fieldset');choices.className='ai-suggest-choices';const legend=document.createElement('legend');legend.textContent='What would you like to do?';choices.append(legend);
 const ok=document.createElement('button');ok.type='button';ok.className='iconbtn ai-suggest-ok';setIconButton(ok,'save','Do it');ok.disabled=!aiSuggestChoice;
 for(const [value,text,cls]of [['save',home?'Save to '+home:'Save to AI recipes',''],['pin',home?'Pin to the top of '+home:'Pin to a group',''],['try','Try this week',''],['later','Show me later',''],['no','Not for us','ai-suggest-no']]){
  const label=document.createElement('label');label.className='recipe-bulk-choice ai-suggest-option '+cls;const radio=document.createElement('input');radio.type='radio';radio.name='ai-suggest-choice';radio.value=value;radio.checked=aiSuggestChoice===value;
  radio.onchange=()=>{if(radio.checked){aiSuggestChoice=value;ok.disabled=false}};label.append(radio,document.createTextNode(text));choices.append(label)}
 card.append(choices);
 ok.onclick=()=>{const value=aiSuggestChoice;if(!value)return;
  if(home&&value!=='later'&&value!=='no'){const meal=saveAiSuggestionMeal(item);let placeError='';try{placeAiSuggestionInGroup(meal,home,value==='pin')}catch(e){placeError=e.message||'unknown problem'}used();closeCard();if(placeError){/* v631: say so instead of claiming it went to the group */showAppMessage('Saved to AI recipes, but it could not be moved to '+home+': '+placeError)}else if(value==='try')openScheduleMealDialog(meals.find(m=>String(m.id)===String(meal.id))||meal);else showServingUndoToast(value==='pin'?'Pinned to the top of '+home:'Saved to '+home+' (Paused)')}
  else if(value==='save'){saveAiSuggestionMeal(item);used();closeCard();showServingUndoToast('Saved to AI recipes')}
  else if(value==='pin'){const meal=saveAiSuggestionMeal(item);used();pinAiSuggestionMeal(meal,ok,done=>{closeCard();showServingUndoToast(done?(appPlansMeals()?'Pinned to the top of Paused':'Pinned'):'Saved to AI recipes')})}
  else if(value==='try'){const meal=saveAiSuggestionMeal(item);used();closeCard();openScheduleMealDialog(meal)}
  else if(value==='later'){const s=aiSuggestState(),last=!s.queue.length;if(s.current)s.queue.push(s.current);s.current=null;saveAiSuggestState(s);aiSuggestChoice='';aiSuggestRecipeOpen=false;renderList({readOnly:true});if(last)aiToast('This is your last idea, so it stays.')}
  else if(value==='no'){const s=aiSuggestState();s.rejected=[...s.rejected,item.name].slice(-80);s.current=null;saveAiSuggestState(s);closeCard();aiToast('Got it. Ideas like this won’t come again.')}};
 const cancel=document.createElement('button');cancel.type='button';cancel.className='iconbtn ai-suggest-cancel';setIconButton(cancel,'cancel','Close');cancel.onclick=closeCard;
 const row=document.createElement('div');row.className='ai-suggest-confirm meal-unified-actions';row.append(ok,cancel);card.append(row);{const line=aiIdeaGroupsLine();if(line)card.append(line)}
 // Last idea: one quiet line to fetch more before running out.
 if(!state.queue.length){const last=document.createElement('p');last.className='muted ai-suggest-last';if(pending)last.textContent='Last idea · Waiting for more (Paste an answer)';else{last.append('Last idea · ');last.append(refill('Get more',false))}card.append(last)}
 return card;
}
// v440: which Ask AI card is open (one at a time), the recipe a card was opened for, and the recipe view to
// return to when the AI flow was started from a recipe page.
// v443: keep the card just opened (and its typing box) above the keyboard: scroll its top up, and again when
// the keyboard opens (the visual viewport shrinks) during the next moment.
function aiRevealOpenCard(){
 const go=()=>{const c=document.querySelector('.ai-job-card.open');if(!c)return;c.scrollIntoView({block:'start'});const field=c.querySelector('textarea:focus,input:focus'),h=window.visualViewport?.height||innerHeight;if(field&&field.getBoundingClientRect().bottom>h-8)field.scrollIntoView({block:'start'})};
 requestAnimationFrame(go);setTimeout(go,140);const vv=window.visualViewport;if(vv){const on=()=>go();vv.addEventListener('resize',on);setTimeout(()=>vv.removeEventListener('resize',on),1500)}
}
let aiOpenCard=null,aiOpenCardTouched=false,aiCardRecipe=null,aiRecipeReturn=null,aiReturnAfterEditor=null;
function openAiCardFromRecipe(job,recipe,prefill=null){
 const view=recipeViewer;aiRecipeReturn=null;
 if(view&&String(view.mealId)===String(recipe.id)){cancelRecipeAdvance(view);view.importController?.abort();aiRecipeReturn={mealId:view.mealId,context:view.context,viewerTabs:snapshotRecipeTabs(view),navigationOrigin:view.navigationOrigin,appScroll:view.scroll,page:appViewSnapshot()};finishRecipeViewerClose(false);
  // Drop the recipe view from this history entry: Back on Ask AI is handled by returnFromAiToRecipe, and a stale
  // viewer entry would reopen the recipe in the middle of reviewing the AI's answer.
  if(window.history.state?.mealRotationRecipeViewer||window.history.state?.mealRotationAiFromRecipe){const state={...window.history.state};delete state.mealRotationRecipeViewer;delete state.mealRotationAiFromRecipe;window.history.replaceState(state,'')}}
 aiOpenCard=job;aiOpenCardTouched=true;aiCardRecipe={job,id:String(recipe.id)};delete aiJobDrafts[job];if(prefill){aiJobDrafts[job]={...prefill};delete aiJobDrafts[job].autoSend}
 showTop=true;groceryTabActive=false;allMealsActive=false;aiTabActive=true;editId=null;render();window.scrollTo(0,0);
 // Our own history entry: only a real Back (leaving it) returns to the recipe, not pop-ups closing on top of it.
 if(aiRecipeReturn){const base={...(window.history.state||{})};delete base.mealRotationRecipeViewer;window.history.pushState({...base,mealRotationAiFromRecipe:true},'')}
 // One tap: Adjust with AI sends the request straight away; the waiting-answer card is there when you come back.
 if(prefill?.autoSend){const go=document.querySelector('[data-ai-card="'+job+'"] .ai-send-actions .ai-primary')||document.querySelector('[data-ai-card="'+job+'"] .ai-send-actions button');if(go){go.click();return}}
 requestAnimationFrame(()=>document.querySelector('[data-ai-card="'+job+'"]')?.scrollIntoView({block:'nearest'}));
}
// Coming back from the AI app with a request waiting: scroll to the paste box and focus it (2026-11-30).
document.addEventListener('visibilitychange',()=>{if(!document.hidden&&typeof recipeViewer!=='undefined'&&recipeViewer&&aiPending()){setTimeout(()=>maybeOpenRecipeAiPopup(null,true),250);return}if(document.hidden||typeof aiTabActive==='undefined'||!aiTabActive||!aiPending())return;setTimeout(()=>{const box=document.querySelector('.ai-paste-card textarea')||document.querySelector('.ai-paste-card');if(!box)return;box.scrollIntoView({block:'center'});if(box.tagName==='TEXTAREA')box.focus({preventScroll:true})},250)});
// Ask AI inputs stay above the on-screen keyboard (item 18, 2026-11-30).
(()=>{const lift=el=>{const vv=window.visualViewport;if(!el||!el.closest||!el.closest('[data-ai-card],.ai-paste-card'))return;const r=el.getBoundingClientRect(),h=vv?vv.height:window.innerHeight;if(r.bottom>h-12||r.top<0)el.scrollIntoView({block:'center'})};document.addEventListener('focusin',e=>{if(/^(TEXTAREA|INPUT)$/.test(e.target.tagName)){setTimeout(()=>lift(e.target),350)}});if(window.visualViewport)window.visualViewport.addEventListener('resize',()=>{const el=document.activeElement;if(el&&/^(TEXTAREA|INPUT)$/.test(el.tagName))setTimeout(()=>{if(typeof mealKbShrunk!=='undefined'&&!mealKbShrunk)return;/* v739 (F1): only while the keyboard is open; re-centring as it closed made the page jump */lift(el)},100)})})();
/* v679: keep pop-up dialogs (Ask AI "Change this recipe" etc.) above the phone keyboard: fit the dialog to the visible area while the keyboard is open */
(()=>{const vv=window.visualViewport;if(!vv)return;const fit=()=>{const overlay=document.querySelector('.recipe-import-popup');if(!overlay)return;const panel=overlay.firstElementChild,keyboard=innerHeight-vv.height>120;if(keyboard){overlay.style.top=vv.offsetTop+'px';overlay.style.bottom='auto';overlay.style.height=vv.height+'px';if(panel)panel.style.maxHeight=(vv.height-16)+'px';const el=document.activeElement;if(el&&overlay.contains(el)&&/^(TEXTAREA|INPUT)$/.test(el.tagName))setTimeout(()=>el.scrollIntoView({block:'nearest'}),50)}else{overlay.style.top=overlay.style.bottom=overlay.style.height='';if(panel)panel.style.maxHeight=''}};vv.addEventListener('resize',fit);vv.addEventListener('scroll',fit);document.addEventListener('focusin',()=>setTimeout(fit,300))})();
function returnFromAiToRecipe(){
 const saved=aiRecipeReturn;if(!saved)return false;aiRecipeReturn=null;aiOpenCard=null;aiCardRecipe=null;
 if(window.history.state?.mealRotationAiFromRecipe){const state={...window.history.state};delete state.mealRotationAiFromRecipe;window.history.replaceState(state,'')}
 const page=saved.page;if(page){showTop=page.view!=='groups';groceryTabActive=page.view==='grocery';aiTabActive=page.view==='ai';allMealsActive=page.view==='all';if(!showTop)initializeMasterCategoryExpansion()}
 editId=null;render();returnToSavedViewer(saved);return true;
}
function renderAskAiPage(list){
 const page=document.createElement('section');page.className='ask-ai-page';
 const title=document.createElement('h2');title.className='view-page-title';title.textContent='Ask AI';page.append(title);
 const pending=aiPending();
 // Waiting answer card first, when a request was sent; otherwise a quiet "Paste an answer" row at the end.
 const paste=document.createElement('div');paste.className='ai-paste-card';
 const pasteHead=document.createElement('div');pasteHead.className='ai-paste-head';const pasteTitle=document.createElement('strong');pasteTitle.textContent=pending?(aiTargetKey()==='claude'?'Paste Claude’s answer':'Paste the AI’s answer'):'Paste an answer';pasteHead.append(pasteTitle);
 let pasteJob=null;if(pending){const clear=document.createElement('button');clear.type='button';clear.className='iconbtn ai-paste-clear';setIconButton(clear,'cancel','Clear waiting request');clear.onclick=()=>{setAiPending(null);aiPasteOpen=false;if(aiRecipeReturn){returnFromAiToRecipe();return}renderList({readOnly:true})};pasteHead.append(clear);pasteJob=document.createElement('p');pasteJob.className='ai-paste-job';pasteJob.textContent=pending.web?(pending.job==='group'?'Website recipes for '+pending.group:AI_JOBS[pending.job]+' · From websites'):pending.job==='group'?'New recipes to add to '+pending.group+'\u2019s paused meals':AI_JOBS[pending.job]+(pending.recipeName?' · '+pending.recipeName:'')}
 const answer=document.createElement('textarea');answer.rows=5;answer.placeholder='Paste the whole answer from '+aiTargetName();answer.setAttribute('aria-label','Paste the answer');
 const err=document.createElement('p');err.className='recipe-bulk-error';err.setAttribute('role','status');
 const review=document.createElement('button');review.type='button';review.className='smallbtn recipe-review-action ai-review';review.textContent=aiPending()?.web?'Show recipes':aiPending()?.job==='group'?'Add recipe(s)':aiPending()?.job==='groups'?'Review groups':aiPending()?.job==='regroup'?'Save group ideas':'Review recipe';
 review.onclick=async()=>{err.textContent='';if(takeAiFindsAnswer(answer.value,msg=>{err.textContent=msg}))return;if(aiPending()?.job==='group'){addGroupRecipesFromAnswer(answer.value,aiPending().group,msg=>{err.textContent=msg});return}if(aiPending()?.job==='regroup'&&typeof openGroupIdeasFromAnswer==='function'){openGroupIdeasFromAnswer(answer.value,msg=>{err.textContent=msg});return}if(aiPending()?.job==='groups'&&typeof openAiGroupReview==='function'){openAiGroupReview(answer.value,msg=>{err.textContent=msg});return}try{splitAiAnswer(answer.value).forEach(askAiItemFromAnswer)}catch(e){err.textContent=e.message;return}await reviewAiAnswer(answer.value)};
 const pasteBody=document.createElement('div');pasteBody.className='ai-paste-body';const reviewRow=document.createElement('div');reviewRow.className='ai-review-row';reviewRow.append(review);pasteBody.append(answer,err,reviewRow);
 if((pending?.job==='like'||pending?.job==='ask')&&!aiLikePasteOpen){paste.append(pasteHead);if(pasteJob)paste.append(pasteJob);
  // Item 20 (2026-11-30): the AI gave its opinion; the app cannot know whether she asked for a tweak, so offer both.
  const choices=document.createElement('div');choices.className='ai-like-choices';const pasteNew=document.createElement('button'),back=document.createElement('button');pasteNew.type=back.type='button';pasteNew.className='smallbtn ai-like-paste';back.className='smallbtn ai-like-back';pasteNew.textContent='Paste the new recipe';back.textContent='Back to my recipe';
  pasteNew.onclick=()=>{aiLikePasteOpen=true;renderList({readOnly:true});requestAnimationFrame(()=>{const box=document.querySelector('.ai-paste-card textarea');if(box){box.scrollIntoView({block:'center'});box.focus({preventScroll:true})}})};
  back.onclick=async()=>{const recipeId=pending.recipeId;setAiPending(null);aiPasteOpen=false;aiLikePasteOpen=false;if(aiRecipeReturn){returnFromAiToRecipe();return}const meal=aiFindRecipe(recipeId);if(!meal){renderList({readOnly:true});return}aiOpenCard=null;aiCardRecipe=null;aiTabActive=false;showTop=false;render();await groupHistorySettled;openSavedMealRecipe(meal,null,captureMealEditorOrigin())};
  choices.append(pasteNew,back);paste.append(choices)}
 else if(pending||aiPasteOpen){paste.append(pasteHead);if(pasteJob)paste.append(pasteJob);paste.append(pasteBody)}else{const row=document.createElement('button');row.type='button';row.className='ai-paste-open';row.textContent='Paste an answer';row.onclick=()=>{aiPasteOpen=true;renderList({readOnly:true});requestAnimationFrame(()=>document.querySelector('.ai-paste-card textarea')?.focus({preventScroll:true}))};paste.append(row)}
 if(pending)page.append(paste);
 // v440: every job is a card that opens in place; one open at a time. 'New recipe idea' leads New ideas and
 // opens by itself when a new idea has arrived.
 const when=at=>new Date(at).toLocaleDateString(undefined,{weekday:'short',month:'short',day:'numeric'});
 const card=(key,title,summary,build)=>{const open=aiOpenCard===key,box=document.createElement('section');box.className='ai-job-card master-category-card'+(open?' open':'');box.dataset.aiCard=key;
  const head=document.createElement('button');head.type='button';head.className='ai-job-card-head';head.setAttribute('aria-expanded',String(open));const t=document.createElement('span');t.className='ai-job-card-title';t.textContent=title;{const ic=aiJobIcon(key);if(ic)head.append(ic)}head.append(t);
  if(summary&&!(open&&key==='idea')){const sum=document.createElement('span');sum.className='ai-job-card-summary';sum.textContent=summary;head.append(sum)}
  const chev=document.createElement('span');chev.className='ai-chevron';chev.setAttribute('aria-hidden','true');chev.innerHTML='<svg viewBox="0 0 24 24"><path d="m6 9 6 6 6-6"/></svg>';head.append(chev);
  head.onclick=()=>{aiOpenCardTouched=true;if(open){aiOpenCard=null;if(aiRecipeReturn&&aiCardRecipe?.job===key&&returnFromAiToRecipe())return;aiCardRecipe=null}else{aiOpenCard=key;aiTastesOpen=false;aiSuggestChoice='';if(aiCardRecipe?.job!==key)aiCardRecipe=null}renderList({readOnly:true});if(!open)aiRevealOpenCard()};
  box.append(head);if(open){const body=document.createElement('div');body.className='ai-job-card-body';build(body);box.append(body)}return box};
 const section=(label,cards)=>{const box=document.createElement('section');box.className='ai-section';const head=document.createElement('div');head.className='master-group-section-toggle ai-section-head';const name=document.createElement('span');name.className='master-group-section-name';name.textContent=label;head.append(name);box.append(head);
  const rows=document.createElement('div');rows.className='ai-job-list';rows.append(...cards);box.append(rows);page.append(box)};
 const jobCard=job=>{const recipe=aiCardRecipe?.job===job?aiFindRecipe(aiCardRecipe.id):null;return card(job,AI_JOBS[job],recipe?recipe.name:'',body=>openAiJobDialog(job,recipe,{panel:body,navigate:false,close:({sent}={})=>{aiOpenCard=null;aiCardRecipe=null;if(sent&&job==='out'&&aiRecipeReturn){returnFromAiToRecipe();return}renderList({readOnly:true})}}))};
 const ideaState=aiSuggestTick(),ideaSummary=(ideaState.current||ideaState.queue[0])?.name||'';
 const findCount=aiFinds().length,findTodo=aiFinds().filter(x=>!x.out&&!savedRecipeWithUrl(x.url)).length;section('New ideas',[...(findCount?[card('finds','Recipes from websites',findTodo?String(findTodo):'',renderAiFinds)]:[]),card('idea','New recipe idea',ideaSummary,body=>body.append(renderAiSuggestionCard(true))),jobCard('fridge'),jobCard('write')]);
 section('About a recipe',[jobCard('convert'),card('scale',AI_JOBS.scale,'',body=>{const pick=aiRecipePicker(m=>{aiOpenCard=null;renderList({readOnly:true});openAiScaleDialog(m)});body.append(pick.box)}),/* v826 (S186) */jobCard('like'),jobCard('ask'),jobCard('out'),card('feedback','Give feedback','',body=>{const pick=aiRecipePicker(m=>{aiOpenCard=null;renderList({readOnly:true});openHowWasItDialog(m)});body.append(pick.box)})]);/* v735: Give feedback on the Ask AI page */
/* v940 (her go 2026-12-23): Group ideas moved here from Tidy up recipes */
 if(cats.length&&typeof openGroupIdeasKeep==='function'){const saved=savedGroupIdeas(),count=saved?parseGroupIdeas(saved.text).length:0;section('Meal groups',[card('regroup',AI_JOBS.regroup,'',body=>{const help=document.createElement('p');help.className='muted tidy-help';help.textContent='Too many groups for 7 days? Your AI looks at all your recipes and suggests simpler ways to group them. Nothing changes in your groups.';const ask=document.createElement('button');ask.type='button';ask.className='tidy-set-btn tidy-sort-ai';ask.textContent='Suggest new groups with AI';ask.onclick=()=>openGroupIdeasKeep();const acts=document.createElement('div');acts.className='tidy-set-actions';acts.append(ask);if(saved){const view=document.createElement('button');view.type='button';view.className='tidy-set-btn group-ideas-view';view.textContent='See saved ideas'+(count?' ('+count+(count===1?' plan)':' plans)'):'');view.onclick=()=>openGroupIdeas();acts.append(view)}body.append(help,acts)})])}
 if(!pending)page.append(paste);
 // Family tastes: collapsed by default (right-side chevron, like other cards).
 const tastes=document.createElement('section');tastes.className='ai-tastes master-category-card';const toggle=document.createElement('button');toggle.type='button';toggle.className='ai-tastes-toggle';toggle.setAttribute('aria-expanded',String(aiTastesOpen));const tName=document.createElement('span');tName.textContent='Family tastes';const restrictionSummary=familyTastes.restrictions.trim().replace(/\s*[\n;]+\s*/g,', ');const tSummary=document.createElement('span');tSummary.className='ai-tastes-summary';tSummary.textContent=aiTastesOpen||!restrictionSummary?'':restrictionSummary.charAt(0).toUpperCase()+restrictionSummary.slice(1);const chev=document.createElement('span');chev.className='ai-chevron';chev.setAttribute('aria-hidden','true');chev.innerHTML='<svg viewBox="0 0 24 24"><path d="m6 9 6 6 6-6"/></svg>';toggle.append(tName,tSummary,chev);toggle.onclick=()=>{aiTastesOpen=!aiTastesOpen;if(aiTastesOpen&&aiOpenCard!==null){aiOpenCard=null;aiOpenCardTouched=true;if(!aiRecipeReturn)aiCardRecipe=null}renderList({readOnly:true})};tastes.append(toggle);
 if(aiTastesOpen){const body=document.createElement('div');body.className='ai-tastes-body';
  for(const [key,label,placeholder,rows]of [['likes','What we like','e.g. Asian flavors, very savory, not too sweet, weeknight-friendly',3],['restrictions','Restrictions','e.g. no dairy, no soy',2],...(aiTargetKey()==='copy'?[]:[['link',aiTargetName()+' project link','Optional: opens this instead of the home page',1]])]){const wrap=document.createElement('label');wrap.className='recipe-import-field family-tastes-field';const text=document.createElement('span');text.textContent=label;const field=rows>1?document.createElement('textarea'):document.createElement('input');if(rows>1)field.rows=rows;else{field.type='url';field.inputMode='url'}field.placeholder=placeholder;const tk=aiTargetKey();field.value=key==='link'?(tk==='claude'?familyTastes.claudeLink:familyTastes.links?.[tk])||'':familyTastes[key]||'';field.setAttribute('aria-label',label);field.oninput=()=>saveFamilyTastes(key==='link'?(tk==='claude'?{...familyTastes,claudeLink:field.value}:{...familyTastes,links:{...familyTastes.links,[tk]:field.value}}):{...familyTastes,[key]:field.value});wrap.append(text,field);body.append(wrap)}
  tastes.append(body)}
 page.append(tastes);list.append(page);
}

// Settings edits remain reversible until Save is selected.