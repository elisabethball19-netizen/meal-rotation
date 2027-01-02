/* Shared inline in both apps: recovery must run before migrations or autosave. */
// These migration helpers must be defined before rotation.js initializes saved meals.
function compactIngredientFractions(value){
  const glyphs={'1/2':'½','1/3':'⅓','2/3':'⅔','1/4':'¼','3/4':'¾','1/8':'⅛','3/8':'⅜','5/8':'⅝','7/8':'⅞'};
  let result=String(value??'');
  // Some imported recipes lose the space in a mixed number: 11/2 = 1½.
  // Restrict this repair to quantities at the start of a line or after a range dash,
  // so fractions inside ingredient names, dates and URLs are not altered.
  result=result.replace(/(^|[–—-]\s*)([1-9])([1-7])\/(2|3|4|8)(?=$|[^\w/])/g,(all,prefix,whole,num,den)=>{
    const frac=num+'/'+den;
    return glyphs[frac]?prefix+whole+glyphs[frac]:all;
  });
  return result.replace(/(^|[^\w/])(\d+)\s+(1\/2|1\/3|2\/3|1\/4|3\/4|1\/8|3\/8|5\/8|7\/8)(?=$|[^\w/])/g,(all,pre,whole,frac)=>pre+whole+glyphs[frac])
    .replace(/(^|[^\w/])(1\/2|1\/3|2\/3|1\/4|3\/4|1\/8|3\/8|5\/8|7\/8)(?=$|[^\w/])/g,(all,pre,frac)=>pre+glyphs[frac]);
}
// One-time, non-destructive migration for ingredients saved before fraction formatting.
// Preserve grocery selection matches by migrating the associated stored strings too.
function migrateSavedIngredientFractions(){
 const flag='mealRotationCompactFractionsMigratedV2';
 if(localStorage.getItem(flag)==='true')return;
 const updates={};
 try{
  const raw=localStorage.getItem('mealRotationDataV1');
  if(!raw)return;
  const data=JSON.parse(raw);
  if(!Array.isArray(data.meals))return;
  let changed=false;
  for(const meal of data.meals){
   if(!Array.isArray(meal.ingredients))continue;
   meal.ingredients=meal.ingredients.map(item=>{
    if(typeof item!=='string')return item;
    const next=compactIngredientFractions(item);
    if(next!==item)changed=true;
    return next;
   });
  }
  if(changed)updates.mealRotationDataV1=JSON.stringify(data);
  const selectedRaw=localStorage.getItem('mealRotationSelectedIngredientsV1');
  if(selectedRaw){
   const selected=JSON.parse(selectedRaw);
   if(selected&&typeof selected==='object'&&!Array.isArray(selected)){
    let selectedChanged=false;
    for(const [key,items] of Object.entries(selected)){
     if(!Array.isArray(items))continue;
     selected[key]=items.map(item=>{
      if(typeof item!=='string')return item;
      const next=compactIngredientFractions(item);
      if(next!==item)selectedChanged=true;
      return next;
     });
    }
    if(selectedChanged)updates.mealRotationSelectedIngredientsV1=JSON.stringify(selected);
   }
  }
  const checksRaw=localStorage.getItem('mealRotationCheckedIngredientsV1');
  if(checksRaw){
   const checks=JSON.parse(checksRaw);
   if(Array.isArray(checks)){
    const normalized=[...new Set(checks.map(x=>typeof x==='string'?compactIngredientFractions(x):x))];
    if(JSON.stringify(normalized)!==JSON.stringify(checks))updates.mealRotationCheckedIngredientsV1=JSON.stringify(normalized);
   }
  }
  // Save a rollback copy before changing existing records.
  if(Object.keys(updates).length){
   const originals={};for(const key of Object.keys(updates))originals[key]=localStorage.getItem(key);
   localStorage.setItem('mealRotationFractionMigrationBackupV2',JSON.stringify(originals));
   for(const [key,value] of Object.entries(updates))localStorage.setItem(key,value);
  }
  localStorage.setItem(flag,'true');
 }catch(e){ /* Leave the migration pending if storage is unavailable. */ }
}
// v790 (O6 stage 1) stamped cooked recipes to keep the earlier matching; v791 (her call 2026-12-16 14:08) retires that: no recipe is stamped any more.
// The signature stays for recipeLegacyLinker, which is false for every unstamped recipe.
function recipeContentSignature(meal){const s=JSON.stringify([meal?.ingredients||[],meal?.instructions??null]);let h=5381;for(let i=0;i<s.length;i++)h=(h*33+s.charCodeAt(i))|0;return (h>>>0).toString(36)+'.'+s.length}
// v791 (O6, her call 2026-12-16 14:08): one time, every saved step link (hand-set, imported or from Ask AI) is cleared so every recipe uses the
// new automatic linker; links set after this are never changed. Safety net: the cleared links are kept in mealRotationStepLinksBackupV1 (by recipe id).
function migrateClearSavedStepLinks(){
 const flag='mealRotationStepLinksResetV1';
 if(localStorage.getItem(flag)==='true')return;
 try{
  const raw=localStorage.getItem('mealRotationDataV1');
  if(raw){const data=JSON.parse(raw);if(Array.isArray(data.meals)){
   const kept={};let changed=false;
   for(const meal of data.meals){if(!meal)continue;if(Object.hasOwn(meal,'ingredientStepLinks')){if(Array.isArray(meal.ingredientStepLinks)&&meal.ingredientStepLinks.length)kept[String(meal.id)]=meal.ingredientStepLinks;delete meal.ingredientStepLinks;changed=true}if(Object.hasOwn(meal,'stepLinkerV1')){delete meal.stepLinkerV1;changed=true}}
   if(Object.keys(kept).length&&!localStorage.getItem('mealRotationStepLinksBackupV1'))localStorage.setItem('mealRotationStepLinksBackupV1',JSON.stringify({savedAt:new Date().toISOString(),links:kept}));
   if(changed)localStorage.setItem('mealRotationDataV1',JSON.stringify(data));
  }}
  localStorage.setItem(flag,'true');
 }catch(e){ /* Leave the migration pending if storage is unavailable. */ }
}
// v1012 (D25, her yes 2026-12-25 10:29 PM): the two one-time updates above each left a copy of what they changed, about a fifth of the saved size, and
// nothing reads them. Removed on a later opening than the one that ran the update; also after restoring an older backup that still carries them.
function dropOldSafetyCopies(){
 for(const [flag,copy]of [['mealRotationCompactFractionsMigratedV2','mealRotationFractionMigrationBackupV2'],['mealRotationStepLinksResetV1','mealRotationStepLinksBackupV1']])try{if(localStorage.getItem(flag)==='true'&&localStorage.getItem(copy)!==null)localStorage.removeItem(copy)}catch(e){}
}
// Optional immutable images. This layer never writes recipe/localStorage data.
const recipePhotoStorage=(()=>{
 // Legacy backup/restore compatibility only; no recipe-photo display, resizing or upload UI.
 const test=typeof TEST_PREFIX==='string'&&TEST_PREFIX==='mealRotationTestSandboxV1:',name=test?'mealRotationTestRecipePhotosV1':'mealRotationRecipePhotosV1',limit=256*1024,budget=40*1024*1024;
 const valid=id=>typeof id==='string'&&/^rp1-[a-f0-9]{64}$/.test(id);let connection=null;
 function deadline(work,message,ms=5000,abort=()=>{}){return new Promise((resolve,reject)=>{const timer=setTimeout(()=>{abort();reject(Error(message))},ms);Promise.resolve(work).then(value=>{clearTimeout(timer);resolve(value)},error=>{clearTimeout(timer);reject(error)})})}
 function open(){if(connection)return connection;connection=new Promise((resolve,reject)=>{let request,expired=false;const timer=setTimeout(()=>{expired=true;reject(Error('Photo storage did not respond.'))},3500);try{if(!window.indexedDB)throw Error('Photo storage is unavailable.');request=indexedDB.open(name,1);request.onupgradeneeded=()=>{if(!request.result.objectStoreNames.contains('photos'))request.result.createObjectStore('photos')};request.onblocked=()=>{clearTimeout(timer);expired=true;reject(Error('Photo storage is busy. Close other copies of this app and try again.'))};request.onerror=()=>{clearTimeout(timer);reject(Error('Photo storage is unavailable.'))};request.onsuccess=()=>{clearTimeout(timer);if(expired){request.result.close();return}const db=request.result;db.onclose=()=>{connection=null};db.onversionchange=()=>{db.close();connection=null};resolve(db)}}catch(error){clearTimeout(timer);reject(error)}}).catch(error=>{connection=null;throw error});return connection}
 async function read(id){if(!valid(id))return null;const db=await open();let tx;const value=await deadline(new Promise((resolve,reject)=>{tx=db.transaction('photos','readonly');const r=tx.objectStore('photos').get(id);r.onsuccess=()=>resolve(r.result);r.onerror=()=>reject(Error('Photo could not be read.'));tx.onabort=()=>reject(Error('Photo read was interrupted.'))}),'Photo read did not complete.',5000,()=>{try{tx?.abort()}catch(e){}});return value instanceof Blob&&value.type==='image/jpeg'&&value.size<=limit&&await idFor(value)===id?value:null}
 // Portable SHA-256 keeps references usable on offline/non-HTTPS origins too.
 function sha256(bytes){const K=[0x428a2f98,0x71374491,0xb5c0fbcf,0xe9b5dba5,0x3956c25b,0x59f111f1,0x923f82a4,0xab1c5ed5,0xd807aa98,0x12835b01,0x243185be,0x550c7dc3,0x72be5d74,0x80deb1fe,0x9bdc06a7,0xc19bf174,0xe49b69c1,0xefbe4786,0x0fc19dc6,0x240ca1cc,0x2de92c6f,0x4a7484aa,0x5cb0a9dc,0x76f988da,0x983e5152,0xa831c66d,0xb00327c8,0xbf597fc7,0xc6e00bf3,0xd5a79147,0x06ca6351,0x14292967,0x27b70a85,0x2e1b2138,0x4d2c6dfc,0x53380d13,0x650a7354,0x766a0abb,0x81c2c92e,0x92722c85,0xa2bfe8a1,0xa81a664b,0xc24b8b70,0xc76c51a3,0xd192e819,0xd6990624,0xf40e3585,0x106aa070,0x19a4c116,0x1e376c08,0x2748774c,0x34b0bcb5,0x391c0cb3,0x4ed8aa4a,0x5b9cca4f,0x682e6ff3,0x748f82ee,0x78a5636f,0x84c87814,0x8cc70208,0x90befffa,0xa4506ceb,0xbef9a3f7,0xc67178f2],h=[0x6a09e667,0xbb67ae85,0x3c6ef372,0xa54ff53a,0x510e527f,0x9b05688c,0x1f83d9ab,0x5be0cd19];const data=new Uint8Array(Math.ceil((bytes.length+9)/64)*64);data.set(bytes);data[bytes.length]=128;const view=new DataView(data.buffer);view.setUint32(data.length-8,Math.floor(bytes.length/0x20000000));view.setUint32(data.length-4,(bytes.length*8)>>>0);const r=(v,n)=>(v>>>n)|(v<<(32-n)),w=new Int32Array(64);for(let offset=0;offset<data.length;offset+=64){for(let i=0;i<16;i++)w[i]=view.getInt32(offset+i*4);for(let i=16;i<64;i++){const a=w[i-15],b=w[i-2];w[i]=(w[i-16]+(r(a,7)^r(a,18)^(a>>>3))+w[i-7]+(r(b,17)^r(b,19)^(b>>>10)))|0}let[a,b,c,d,e,f,g,z]=h;for(let i=0;i<64;i++){const t=(z+(r(e,6)^r(e,11)^r(e,25))+((e&f)^(~e&g))+K[i]+w[i])|0,u=((r(a,2)^r(a,13)^r(a,22))+((a&b)^(a&c)^(b&c)))|0;z=g;g=f;f=e;e=(d+t)|0;d=c;c=b;b=a;a=(t+u)|0}for(const [i,v]of [a,b,c,d,e,f,g,z].entries())h[i]=(h[i]+v)|0}return h.map(v=>(v>>>0).toString(16).padStart(8,'0')).join('')}
 async function idFor(blob){const bytes=new Uint8Array(await deadline(blob.arrayBuffer(),'Photo bytes could not be read.'));return 'rp1-'+(globalThis.crypto?.subtle?Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),v=>v.toString(16).padStart(2,'0')).join(''):sha256(bytes))}
 async function put(items){for(const item of items)if(!valid(item.id)||!(item.blob instanceof Blob)||item.blob.type!=='image/jpeg'||item.blob.size>limit||await idFor(item.blob)!==item.id)throw Error('Photo could not be verified.');const db=await open();let tx;await deadline(new Promise((resolve,reject)=>{tx=db.transaction('photos','readwrite');tx.oncomplete=resolve;tx.onabort=()=>reject(Error('Photo write was interrupted or storage is full.'));tx.onerror=()=>{try{tx.abort()}catch(e){}};try{for(const item of items)tx.objectStore('photos').put(item.blob,item.id)}catch(error){try{tx.abort()}catch(e){}reject(error)}}),'Photo write did not complete.',5000,()=>{try{tx?.abort()}catch(e){}})}
 async function image(blob){const url=URL.createObjectURL(blob),img=new Image();try{await deadline(new Promise((resolve,reject)=>{img.onload=resolve;img.onerror=()=>reject(Error('This image could not be decoded.'));img.src=url}),'Image decoding timed out.',8000);if(!img.naturalWidth||!img.naturalHeight)throw Error('This image has no usable dimensions.');return {img,close:()=>URL.revokeObjectURL(url)}}catch(e){URL.revokeObjectURL(url);throw e}}
 function refs(data){const ids=new Set(),seen=new Set();function root(value,depth=0){if(!value||depth>64)return;if(typeof value==='string'){if(seen.has(value))return;seen.add(value);try{value=JSON.parse(value)}catch(e){return}}if(!value||typeof value!=='object')return;for(const m of Array.isArray(value.meals)?value.meals:[])if(valid(m?.recipePhotoId))ids.add(m.recipePhotoId);if(value.lastRotationBefore)root(value.lastRotationBefore,depth+1)}function storage(values){if(!values||typeof values!=='object')return;root(values.mealRotationDataV1);root(values.mealRotationLastRotationBeforeV1)}root(data);for(const key of ['storage','originalStorage','unsaved'])storage(data?.[key]);for(const tx of Array.isArray(data?.failedTransactions)?data.failedTransactions:[]){storage(tx?.baseStorage);for(const p of Array.isArray(tx?.proposals)?tx.proposals:[])storage(p?.storage)}return ids}
 function base64(bytes){let text='';for(let i=0;i<bytes.length;i+=8192)text+=String.fromCharCode(...bytes.subarray(i,i+8192));return btoa(text)}
 async function appendBackup(data){const ids=[...refs(data)];if(!ids.length)return data;const photos={version:1,items:[],missing:[],warnings:[]};let size=0,unavailable=false;for(const id of ids){try{if(unavailable)throw Error('Photo storage is unavailable.');if(photos.items.length>=4096)throw Error('Photo bundle limit reached.');const blob=await read(id);if(!blob)throw Error('An image is missing.');if(size+blob.size>budget)throw Error('Photo bundle size limit reached.');if(await idFor(blob)!==id)throw Error('An image could not be verified.');photos.items.push({id,type:'image/jpeg',data:base64(new Uint8Array(await blob.arrayBuffer()))});size+=blob.size}catch(e){photos.missing.push(id);if(!photos.warnings.includes(e.message))photos.warnings.push(e.message);if(/storage|respond|busy|read|complete/i.test(e.message))unavailable=true}}return {...data,photos}}
 async function restore(data){const used=refs(data),warnings=[],manifest=data?.photos;if(!manifest){if(used.size)warnings.push('This backup has photo references without image files. Recipe photo display is no longer used.');return warnings}if(manifest.version!==1||!Array.isArray(manifest.items)){return ['Optional photo data was not recognized. Recipes can still be restored.']}if(manifest.items.some(item=>valid(item?.id)&&used.has(item.id)))try{await open()}catch(e){return ['Optional photo storage is unavailable. Recipe content remains usable.']}const items=[],seen=new Set();let total=0;for(const item of manifest.items.slice(0,4096)){try{if(!item||!valid(item.id)||!used.has(item.id)||seen.has(item.id))continue;if(item.type!=='image/jpeg'||typeof item.data!=='string'||item.data.length>Math.ceil(limit/3)*4||!/^[A-Za-z0-9+/]*={0,2}$/.test(item.data))throw Error('Invalid optional photo data.');const raw=atob(item.data),bytes=Uint8Array.from(raw,c=>c.charCodeAt(0));if(bytes.length>limit||total+bytes.length>budget)throw Error('Optional photo bundle exceeds its size limit.');if(bytes[0]!==255||bytes[1]!==216||bytes[2]!==255||bytes.at(-2)!==255||bytes.at(-1)!==217)throw Error('Optional photo is not a JPEG.');const blob=new Blob([bytes],{type:'image/jpeg'});if(await idFor(blob)!==item.id)throw Error('Optional photo checksum did not match.');const decoded=await image(blob);try{if(Math.max(decoded.img.naturalWidth,decoded.img.naturalHeight)>1024)throw Error('Optional photo dimensions exceed their limit.')}finally{decoded.close()}items.push({id:item.id,blob});seen.add(item.id);total+=blob.size}catch(e){if(!warnings.includes(e.message))warnings.push(e.message)}}if(manifest.items.length>4096)warnings.push('Some optional photos exceeded the entry limit.');if(items.length)try{await put(items)}catch(e){warnings.push('Photo storage was not available: '+e.message)}if([...used].some(id=>!seen.has(id)))warnings.push('Some photo files are missing. Recipe content remains usable.');return warnings}
 async function clear(){const db=await open();let tx;await deadline(new Promise((resolve,reject)=>{tx=db.transaction('photos','readwrite');tx.objectStore('photos').clear();tx.oncomplete=resolve;tx.onabort=tx.onerror=()=>reject(Error('Test photos could not be cleared.'))}),'Test photo reset timed out.',5000,()=>{try{tx?.abort()}catch(e){}})}
 if(test)window.mealRotationClearTestPhotos=clear;
 /* S279: pictures and safety copies kept by earlier versions; nothing in the app shows them, so a failure here never stops the erase */
 async function erase(){try{indexedDB.deleteDatabase(test?'meal-rotation-recipesage-safety-test':'meal-rotation-recipesage-safety')}catch(e){}try{await clear()}catch(e){}}
 return {erase,valid,name,limit,idFor,sha256,read,put,refs,appendBackup,restore:async data=>{try{return await restore(data)}catch(e){return ['Optional photo restoration failed. Recipe content remains usable.']}},test};
})();
function recipePhotoNotice(warnings){if(!warnings?.length)return;try{sessionStorage.setItem(recipePhotoStorage.test?'mealRotationTestPhotoNotice':'mealRotationPhotoNotice','Recipes restored. '+warnings.join(' '))}catch(e){}}

function createMealPersistence(provider){
 const JOURNAL_KEY='mealRotationRecoveryJournalV1';
 let base,readError=null,recovery=false,strict=false,suspended=false,recoveryActions=null,startupValidator=null;
 let full=false,original=new Map(),pending=new Map(),failures=new Map(),warning=null,retrying=false,journal=null,journalRaw=null,journalCleanupPending=false,journalReplacementVerified=false;
 const owned=key=>typeof key==='string'&&key.startsWith('mealRotation')&&!key.startsWith('mealRotationTestSandboxV1:')&&!key.startsWith('mealRotationTESTONLY__')&&key!==JOURNAL_KEY;
 const copy=value=>JSON.parse(JSON.stringify(value));
 function readRaw(){
  const result=new Map(),unreadable=[];let firstError=null;
  try{for(let i=0;i<base.length;i++){const key=base.key(i);if(!owned(key))continue;try{const value=base.getItem(key);if(value!==null)result.set(key,value)}catch(error){unreadable.push(key);firstError||=error}}}catch(error){unreadable.push('*');firstError||=error}
  if(firstError){const error=Error(firstError.message||'Saved data could not be read');error.readableRecords=result;error.unreadableKeys=unreadable;throw error}return result;
 }
 function parseJournal(raw){const value=JSON.parse(raw);if(value?.version!==1||!value.originalStorage||Array.isArray(value.originalStorage)||typeof value.originalStorage!=='object'||Object.values(value.originalStorage).some(v=>typeof v!=='string'))throw Error('Unreadable recovery journal');return value}
 // Journaling is optional: never trim the current rollback snapshot to make it fit.
 // Keep the complete current attempt in memory even when durable storage is full.
 function saveJournal(value){
  journal=value;
  value.previousAttempts=Array.isArray(value.previousAttempts)?value.previousAttempts.slice(-6):[];
  const encode=()=>JSON.stringify(value),fits=text=>new Blob([text]).size<=50*1024;
  try{
   let encoded=encode();
   while(!fits(encoded)&&value.previousAttempts.length){value.previousAttempts.shift();encoded=encode()}
   if(!fits(encoded))return false;
   try{base.setItem(JOURNAL_KEY,encoded)}
   catch(error){
    if(error.name!=='QuotaExceededError'&&error.code!==22&&error.code!==1014)return false;
    // Retry once with the oldest half discarded (all when only one remains).
    value.previousAttempts.splice(0,Math.ceil(value.previousAttempts.length/2));
    encoded=encode();base.setItem(JOURNAL_KEY,encoded);
   }
   if(base.getItem(JOURNAL_KEY)!==encoded)return false;
   journalRaw=encoded;return true;
  }catch(error){return false}
 }
 function matchesRecords(actual,expected){return !!expected&&typeof expected==='object'&&!Array.isArray(expected)&&actual.size===Object.keys(expected).length&&Object.entries(expected).every(([key,value])=>typeof value==='string'&&actual.get(key)===value)}
 try{base=provider()}catch(e){readError=e;recovery=true}
 if(base){
  try{original=readRaw()}catch(e){if(e.readableRecords)original=e.readableRecords;readError=e;recovery=true}
  // Read the journal independently so denied app-record reads do not hide earlier recovery data.
  try{journalRaw=base.getItem(JOURNAL_KEY);if(journalRaw!==null)journal=parseJournal(journalRaw)}catch(e){readError||=e;recovery=true}
 }
 const button=(label,action)=>{const b=document.createElement('button');b.type='button';b.className='smallbtn';b.textContent=label;b.style.minHeight='44px';b.onclick=action;return b};
 function download(data,name){try{const a=document.createElement('a'),url=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}));a.href=url;a.download=name;a.hidden=true;document.body.append(a);a.click();setTimeout(()=>{URL.revokeObjectURL(url);a.remove()},120000);/* v672 */return true}catch(e){const message='The recovery export could not be downloaded. Keep this page open and try again.';if(recovery){const status=document.getElementById('mealRecoveryStatus');if(status)status.textContent=message}else notify(message);return false}}
 function capture(){try{return readRaw()}catch(e){readError=e;recovery=true;showRecovery();return e.readableRecords||new Map()}}
 function controls(root){return [...root.querySelectorAll('input,textarea,select')].map(el=>({id:el.id,name:el.name,label:el.getAttribute('aria-label')||el.closest('label')?.textContent||'',type:el.type,value:el.type==='file'?'':el.value,checked:el.checked,selected:el.multiple?[...el.selectedOptions].map(o=>o.value):undefined,files:el.type==='file'?[...el.files].map(f=>({name:f.name,type:f.type,size:f.size})):undefined}))}
 function editorDrafts(){return [...document.querySelectorAll('#editor .editor,[data-recipe-edit-draft],[data-recovery-draft],[role="dialog"]:not(#mealDataRecovery)')].map((root,index)=>{const provider=root.mealRecoveryDraft;try{return {ownerId:provider?.ownerId||root.id||'dialog-'+index,kind:provider?.kind||'form',data:provider?.capture?copy(provider.capture()):null,controls:controls(root)}}catch(e){return {ownerId:provider?.ownerId||root.id||'dialog-'+index,controls:controls(root),captureError:String(e.message||e)}}})}
 function liveEditor(ownerId){return [...document.querySelectorAll('#editor .editor,[data-scheduled-recipe-draft],[data-viewer-recipe-draft]')].map(el=>el.mealRecoveryDraft).find(p=>p?.ownerId===ownerId)}
 function hasDrafts(){return [...document.querySelectorAll('#editor .editor,[data-recipe-edit-draft],[data-recovery-draft]')].some(root=>root.mealRecoveryDraft?.dirty?root.mealRecoveryDraft.dirty():true)}
 function exportRecovery(){
  const drafts=editorDrafts(),incomplete=drafts.some(d=>d.captureError);
  const data={format:'meal-rotation-recovery-v2',exportedAt:new Date().toISOString(),readError:readError?String(readError.message||readError):null,unreadableKeys:readError?.unreadableKeys||[],storage:Object.fromEntries(capture()),originalStorage:journal?.originalStorage||Object.fromEntries(original),unsaved:Object.fromEntries(pending),failedTransactions:[...failures.values()].map(f=>copy(f.record)),editorDrafts:drafts,recoveryJournal:journal||journalRaw,notes:'storage contains readable persisted records; originalStorage contains the pre-recovery journal snapshot or last known saved snapshot; failedTransactions also retain their own pre-operation baseStorage; unsaved contains pending writes/removals (null means remove); failedTransactions contains rolled-back proposals; editorDrafts contains current raw text, selections and supported draft metadata. Files themselves are not embedded.'};
  const finish=value=>{let ok=download(value,'meal-rotation-recovery.json');if(!ok&&value!==data)ok=download(data,'meal-rotation-recovery.json');if(ok&&incomplete){const message='Some draft metadata could not be exported. Raw form controls were included, but keep this page open; the export may be incomplete.';if(recovery)document.getElementById('mealRecoveryStatus').textContent=message;else notify(message)}};
  if(recipePhotoStorage.refs(data).size)recipePhotoStorage.appendBackup(data).then(value=>{if(value.photos)value.notes+=' Optional recipe photos are included when available.';finish(value)},()=>finish(data));else finish(data);
 }
 function unresolved(){return pending.size>0||failures.size>0||journalCleanupPending}
 /* v1006 (her note 2026-12-25 9:41 PM): what happened, what is safe, what to tap */
 const isFull=e=>e?.name==='QuotaExceededError'||e?.code===22||e?.code===1014;
 const unsavedWords=()=>(full?'This device has no room left to save. ':'')+'Your latest changes aren’t saved yet. Everything you saved before is safe. Keep the app open and tap Try again.'+(full?' If this message stays, tap Save a copy to keep your changes in a file.':'');
 function notify(message=unsavedWords()){
  if(recovery||suspended)return;
  if(!warning){warning=document.createElement('section');warning.id='mealSaveWarning';warning.setAttribute('role','alert');warning.style.cssText='position:sticky;top:0;z-index:40000;background:#fff3d6;color:#422d00;border:1px solid #c69b44;border-radius:10px;padding:12px;margin:0 0 12px;';const text=document.createElement('p');text.style.margin='0 0 8px';const actions=document.createElement('div');actions.style.cssText='display:flex;gap:8px;flex-wrap:wrap';actions.append(button('Try again',retry),button('Save a copy',exportRecovery));warning.append(text,actions);document.body.prepend(warning)}
  warning.firstElementChild.textContent=message;
 }
 function clearWarning(){if(!unresolved()){warning?.remove();warning=null}}
 function write(key,value){
  if(recovery||suspended)return;
  key=String(key);value=value===null?null:String(value);
  if(strict){try{if(value===null)base.removeItem(key);else base.setItem(key,value);if(value===null)original.delete(key);else original.set(key,value)}catch(e){full=isFull(e);notify();throw e}return}
  const deferred=pending.size>0;pending.set(key,value);
  if(deferred){notify();return}
  try{if(value===null)base.removeItem(key);else base.setItem(key,value);pending.delete(key);if(value===null)original.delete(key);else original.set(key,value);clearWarning()}catch(e){full=isFull(e);notify()}
 }
 const storage={
  getItem(key){if(recovery)return null;key=String(key);if(pending.has(key))return pending.get(key);try{return base.getItem(key)}catch(e){readError=e;recovery=true;showRecovery();return null}},
  setItem(key,value){write(key,String(value))},removeItem(key){write(key,null)},
  get length(){return keys().length},key(index){return keys()[index]??null}
 };
 function keys(){if(recovery)return [];const result=new Set();try{for(let i=0;i<base.length;i++){const key=base.key(i);if(owned(key))result.add(key)}}catch(e){readError=e;recovery=true;showRecovery();return []}for(const [key,value]of pending)if(owned(key)){if(value===null)result.delete(key);else result.add(key)}return [...result]}
 function inspect(check){startupValidator=check;if(recovery)return;try{
  check(Object.fromEntries(original));
  // Verify the whole replacement before any migration, normalization, or automatic app write.
  if(journalRaw!==null){
   if(journal.replacementCommitted!==true){
    if(!matchesRecords(original,journal.replacement))throw Error('Recovery replacement is incomplete. Original records and earlier recovery information remain available for export or another restore.');
    // Durable proof permits a later startup after normalization or cleanup was interrupted.
    if(!saveJournal({...journal,replacementCommitted:true})){
     // Retire stale completion metadata before migrations can change the verified records.
     base.removeItem(JOURNAL_KEY);
     if(base.getItem(JOURNAL_KEY)!==null)throw Error('The old recovery journal could not be retired. Saving remains paused.');
     journalRaw=null;
    }
   }
   journalReplacementVerified=true;
  }
 }catch(e){readError=e;recovery=true}}
 function transaction(action){
  if(recovery)throw Error('Saved data is unreadable. Use the recovery interface first.');
  if(pending.size)throw Error('Some changes aren’t saved yet. Tap Try again at the top first.');
  const before=capture(),wasStrict=strict;if(recovery)throw Error('Saved data became unreadable. Use recovery before making further changes.');strict=true;
  try{const result=action();clearWarning();return result}
  catch(e){const after=capture();original=new Map(before);pending=new Map();for(const key of new Set([...before.keys(),...after.keys()]))if((before.get(key)??null)!==(after.get(key)??null))pending.set(key,before.get(key)??null);full=isFull(e);notify((full?'This device has no room left to save. ':'')+'That change wasn’t saved. Everything you saved before is safe. Keep the app open and tap Try again.');throw e}
  finally{strict=wasStrict}
 }
 function offerRetry(action,details){
  const id=details.id,prior=failures.get(id),proposal=copy(details.proposal),record={id,kind:details.kind,ownerId:details.ownerId||null,status:'failed',baseStorage:Object.fromEntries(original),proposals:[...(prior?.record.proposals||[]),{createdAt:new Date().toISOString(),storage:proposal,editorDrafts:editorDrafts()}]};
  failures.set(id,{record,action});notify();
 }
 function resolve(id){failures.delete(id);clearWarning()}
 function cancelOwner(ownerId){for(const [id,failure]of failures)if(failure.record.ownerId===ownerId)failures.delete(id);clearWarning()}
 function matchesBase(record){const current=capture();return ['mealRotationDataV1','mealRotationPlansV1','mealRotationSelectedIngredientsV1'].every(key=>(current.get(key)??null)===(record.baseStorage[key]??null))}
 async function retry(){
  if(retrying)return;retrying=true;
  try{
   if(pending.size){const writes=[...pending].sort(([a],[b])=>(a==='mealRotationDataV1')-(b==='mealRotationDataV1'));for(const [key,value]of writes){if(value===null)base.removeItem(key);else base.setItem(key,value);if(base.getItem(key)!==value)throw Error('Storage did not retain the saved value.')}for(const [key,value]of pending)if(value===null)original.delete(key);else original.set(key,value);pending.clear()}
   for(const [id,failure]of [...failures].sort((a,b)=>Number(!!liveEditor(b[1].record.ownerId))-Number(!!liveEditor(a[1].record.ownerId)))){
    if(failures.get(id)!==failure)continue;
    if(failure.record.ownerId){const editor=liveEditor(failure.record.ownerId);if(!editor)throw Error('The failed editor is no longer open. Export its proposal for recovery, or repeat the original action.');if([...document.querySelectorAll('[role="dialog"]:not(#recipeViewer),[role="alertdialog"]')].some(dialog=>dialog.mealRecoveryDraft!==editor))throw Error('Finish or cancel the open dialog before retrying the editor save.');await editor.save();}
    else{if(hasDrafts())throw Error('Save or explicitly cancel the open editor before retrying this operation.');if(!matchesBase(failure.record))throw Error('Data changed after this failed operation. Its proposal has been kept for export; repeat the original action against the current data.');await failure.action();}
   }
   if(journalCleanupPending){base.removeItem(JOURNAL_KEY);journal=null;journalRaw=null;journalCleanupPending=false}
   clearWarning();
  }catch(e){full=isFull(e);notify('Still not saved. '+(full?'This device has no room left. ':(e.message||'Saving isn’t working right now.')+' ')+'Keep the app open. Tap Save a copy to keep your changes in a file.')}
  finally{retrying=false}
 }
 function reload(){if(hasDrafts())throw Error('Unsaved editor changes are still open. Save or cancel them before reloading.');suspended=true;window.dispatchEvent(new Event('mealRotationBeforeStorageReset'));location.reload()}
 /* S279: also ours, saved without the usual name: older view settings, and the meals handed to Today and Task Planner (they would keep showing
    the old ones). Task Planner's own hand-offs, and what is on its way to it (trip food, bought supplies), stay. */
 const erasable=key=>owned(key)||key==='sharedHandoffV1:mealTodos'||key==='sharedHandoffV1:mealEvents'||key==='sharedHandoffV1:freezerAndMixes'||/^mr(LastActive|DisplaySection|MasterButtonHint)V1$/.test(key);
 function startFresh(){
  // Explicitly confirmed destruction is deletion-only, even at quota or with a bad journal.
  suspended=true;
  window.dispatchEvent(new Event('mealRotationBeforeStorageReset'));
  try{
   const remove=new Set([JOURNAL_KEY]);
   for(let i=0;i<base.length;i++){const key=base.key(i);if(erasable(key))remove.add(key)}
   // The recipes go last: other open copies of the app reload when they see them go (S279).
   if(remove.delete('mealRotationDataV1'))remove.add('mealRotationDataV1');
   for(const key of remove)base.removeItem(key);
   for(const key of remove)if(base.getItem(key)!==null)throw Error('Browser storage did not delete '+key);
   for(let i=0;i<base.length;i++)if(erasable(base.key(i)))throw Error('Some app records could not be deleted.');
   try{for(const key of Object.keys(sessionStorage))if(key.startsWith('mealRotation'))sessionStorage.removeItem(key)}catch(e){}
   original.clear();pending.clear();failures.clear();journal=null;journalRaw=null;
   journalCleanupPending=false;journalReplacementVerified=false;readError=null;recovery=false;strict=false;
   warning?.remove();warning=null;location.reload();
  }catch(error){recovery=true;readError=error;throw Error('Start Fresh could not finish deleting saved data. Automatic saving remains paused. '+error.message)}
 }
 // S279: erased in another open copy (the installed app and a browser tab): this one still holds the old recipes and would save them back.
 function erasedElsewhere(){suspended=true;pending.clear();failures.clear();journalCleanupPending=false;window.dispatchEvent(new Event('mealRotationBeforeStorageReset'));location.reload()}
 function replace(data){
  startupValidator(data);
  if(hasDrafts())throw Error('An unsaved editor is still open. Export its draft and explicitly cancel it before replacing saved data.');
  let before,priorJournalRaw;
  // Export may use a partial snapshot; replacement and rollback must never do so.
  try{before=readRaw();priorJournalRaw=base.getItem(JOURNAL_KEY)}catch(error){readError=error;recovery=true;showRecovery();throw Error('Original saved data could not be completely read. No replacement was attempted. '+error.message)}
  let priorJournal=journal;if(!priorJournal&&priorJournalRaw!==null)try{priorJournal=parseJournal(priorJournalRaw)}catch(_){}
  // Keep earlier attempts flat and intact, including pending writes, proposals, and drafts.
  const previousAttempts=Array.isArray(priorJournal?.previousAttempts)?[...priorJournal.previousAttempts]:[];
  if(priorJournal){const previous={...priorJournal};if(Array.isArray(previous.previousAttempts))delete previous.previousAttempts;previousAttempts.push(previous)}
  const nextJournal={version:1,replacementCommitted:false,previousJournalRaw:priorJournal?undefined:priorJournalRaw,previousAttempts,createdAt:new Date().toISOString(),originalStorage:priorJournal?.originalStorage||Object.fromEntries(before),beforeReplacement:Object.fromEntries(before),replacement:data,pendingWrites:Object.fromEntries(pending),failedTransactions:[...failures.values()].map(f=>copy(f.record)),editorDrafts:editorDrafts()};
  if(!saveJournal(nextJournal)){
   // An older journal must not describe this new replacement after a reload.
   try{base.removeItem(JOURNAL_KEY);if(base.getItem(JOURNAL_KEY)!==null)throw Error('Journal was not removed');journalRaw=null}
   catch(error){throw Error('The previous recovery journal could not be retired. No replacement was attempted. '+error.message)}
  }
  try{
   for(const [key,value]of Object.entries(data).sort(([a],[b])=>(a==='mealRotationDataV1')-(b==='mealRotationDataV1')))base.setItem(key,value);
   for(const key of before.keys())if(!Object.hasOwn(data,key))base.removeItem(key);
   const actual=Object.fromEntries(readRaw());if(Object.keys(actual).length!==Object.keys(data).length||Object.entries(data).some(([key,value])=>actual[key]!==value))throw Error('Replacement could not be verified.');startupValidator(actual);
  }catch(e){let failed=false;for(const key of new Set([...before.keys(),...Object.keys(data)]))try{if(before.has(key))base.setItem(key,before.get(key));else base.removeItem(key)}catch(_){failed=true}throw Error('Recovery could not be saved. '+(failed?'Storage prevented complete rollback.':'Original records were restored.')+' The original snapshot is retained '+(journalRaw?'in the recovery journal.':'in memory; keep this page open and export recovery data.'))}
  saveJournal({...nextJournal,replacementCommitted:true});
  original=new Map(Object.entries(data));pending.clear();failures.clear();
  reload();
 }
 function finishStartup(){
  if(!journalRaw||recovery)return;
  if(!journalReplacementVerified){failStartup(Error('Recovery replacement has not been verified. Original recovery information is retained.'));return}
  try{startupValidator(Object.fromEntries(readRaw()))}catch(error){failStartup(error);return}
  try{base.removeItem(JOURNAL_KEY);journal=null;journalRaw=null;journalCleanupPending=false}
  catch(e){journalCleanupPending=true;notify('Your recipes are restored. One last cleanup step didn’t finish. Tap Try again.')}
 }
 function failStartup(error){readError=error;recovery=true;showRecovery()}
 function showRecovery(actions=recoveryActions){
  if(actions)recoveryActions=actions;if(!recovery||!recoveryActions)return;
  let cover=document.getElementById('mealDataRecovery');if(cover)return;
  cover=document.createElement('section');cover.id='mealDataRecovery';cover.setAttribute('role','alertdialog');cover.setAttribute('aria-modal','true');cover.setAttribute('aria-labelledby','mealRecoveryTitle');cover.style.cssText='position:fixed;inset:0;z-index:50000;background:#fff;color:#242424;overflow:auto;padding:24px;display:flex;flex-direction:column;align-items:center;justify-content:flex-start';
  const panel=document.createElement('div');panel.style.cssText='width:100%;max-width:520px;margin-block:auto;flex-shrink:0';const title=document.createElement('h1');title.id='mealRecoveryTitle';title.textContent='Saved data needs recovery';title.style.fontSize='24px';const detail=document.createElement('p');detail.textContent='Smorgas Board could not read its saved data. Automatic saving is paused to protect recoverable information. Export your data before restoring a backup or starting fresh.';const status=document.createElement('p');status.id='mealRecoveryStatus';status.setAttribute('role','status');status.style.overflowWrap='anywhere';status.textContent=readError?.message||'';
  const controls=document.createElement('div');controls.style.cssText='display:flex;gap:10px;flex-wrap:wrap';
  const restore=button('Restore Backup',()=>{const input=document.createElement('input');input.type='file';input.accept='.json,application/json,*/*';input.onchange=async()=>{const file=input.files?.[0];if(!file)return;restore.disabled=fresh.disabled=true;try{const backup=JSON.parse(await file.text()),data=recoveryActions.normalize(backup);recoveryActions.validateCore(backup);recoveryActions.validate(data);const photoWarnings=await recipePhotoStorage.restore(backup);replace(data);recipePhotoNotice(photoWarnings)}catch(e){status.textContent='Backup was not restored: '+e.message}finally{restore.disabled=fresh.disabled=false}};input.click()});
  const fresh=button('Start Fresh',()=>{if(panel.querySelector('[data-start-fresh-confirm]'))return;const confirmation=document.createElement('div');confirmation.dataset.startFreshConfirm='true';const text=document.createElement('p');text.textContent='Starting fresh will delete this app’s saved recipes, plans, and settings in this browser. Export Data for Recovery first if you may need them.';confirmation.append(text,button('Confirm Start Fresh',()=>{try{startFresh()}catch(e){status.textContent=e.message}}),button('Cancel Start Fresh',()=>confirmation.remove()));panel.append(confirmation)});
  controls.append(restore,button('Export Data for Recovery',exportRecovery),fresh);
  if(hasDrafts())controls.append(button('Cancel Open Drafts',()=>{
   if(panel.querySelector('[data-cancel-drafts-confirm]'))return;
   const confirmation=document.createElement('div');confirmation.dataset.cancelDraftsConfirm='true';const text=document.createElement('p');text.textContent='This discards unsaved editor text and selections. Export Data for Recovery first if you need to keep them. Saved records will not be replaced.';
   confirmation.append(text,button('Confirm Cancel Drafts',()=>{for(const root of [...document.querySelectorAll('#editor .editor,[data-recipe-edit-draft],[data-recovery-draft]')]){if(!root.isConnected)continue;if(root.mealRecoveryDraft?.discard)root.mealRecoveryDraft.discard();else root.remove()}for(const dialog of [...document.querySelectorAll('[role="dialog"]:not(#recipeViewer)')])if(dialog!==cover&&!cover.contains(dialog))dialog.remove();confirmation.remove();for(const el of document.body.children)if(el!==cover)el.inert=true;status.textContent='Open drafts were explicitly cancelled. Original saved records remain protected.'}),button('Keep Open Drafts',()=>confirmation.remove()));panel.append(confirmation);
  }));panel.append(title,detail,status,controls);cover.append(panel);document.body.append(cover);for(const el of document.body.children)if(el!==cover)el.inert=true;restore.focus();
 }
 window.addEventListener('beforeunload',event=>{if(unresolved()){event.preventDefault();event.returnValue=''}});
 return {storage,inspect,transaction,offerRetry,resolve,cancelOwner,notify,showRecovery,finishStartup,failStartup,reload,startFresh,erasedElsewhere,editorDrafts,get recovery(){return recovery},get unsaved(){return unresolved()},get paused(){return suspended||recovery}};
}

const mealPersistence=createMealPersistence(()=>window.localStorage);
window.addEventListener('storage',e=>{if(e.newValue===null&&e.oldValue!==null&&e.key===(typeof TEST_PREFIX==='string'?TEST_PREFIX:'')+'mealRotationDataV1')mealPersistence.erasedElsewhere()});
const mealBulkStorageBase=mealPersistence.storage;
let rotationCalendarTrackingReady=false,restoringRotationCalendars=false;
function bulkRecipeStorageBridge(base){return new Proxy(base,{get(target,key){
 if(bulkRecipeStorageDraft){const draft=bulkRecipeStorageDraft;if(key==='getItem')return k=>draft.get(String(k))??null;if(key==='setItem')return (k,v)=>{draft.set(String(k),String(v))};if(key==='removeItem')return k=>{draft.delete(String(k))};if(key==='key')return i=>[...draft.keys()][Number(i)]??null;if(key==='length')return draft.size;if(key==='clear')return ()=>draft.clear()}
 const value=Reflect.get(target,key,target);return typeof value==='function'?value.bind(target):value;
}})}
function validateSimpleSides(sides){
 if(!Array.isArray(sides))throw Error('Invalid simple sides');
 const ids=new Set();for(const side of sides){if(!side||typeof side.id!=='string'||!side.id||ids.has(side.id)||typeof side.name!=='string'||!side.name.trim()||!Array.isArray(side.ingredients))throw Error('Invalid simple side');ids.add(side.id);const ingredients=new Set();for(const item of side.ingredients){if(!item||typeof item.id!=='string'||!item.id||ingredients.has(item.id)||typeof item.text!=='string'||!item.text.trim())throw Error('Invalid simple-side ingredient');ingredients.add(item.id)}}
}
function validateWeekSchedule(value){
 const object=x=>x!==null&&typeof x==='object'&&!Array.isArray(x);
 if(!object(value)||value.version!==1||!object(value.slots)||!object(value.order))throw Error('Invalid temporary week schedule');
 const validKey=key=>typeof key==='string'&&['Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday'].some(day=>key.startsWith(day+'::')&&key.length>day.length+2);
 for(const [key,item] of Object.entries(value.slots)){
  if(!validKey(key)||!object(item)||!['empty','once'].includes(item.kind))throw Error('Invalid temporary meal slot');
  if('occurrences'in item&&(!Array.isArray(item.occurrences)||item.occurrences.some(key=>typeof key!=='string')||new Set(item.occurrences).size!==item.occurrences.length))throw Error('Invalid skipped meal occurrences');
  if('groceryChecks'in item)validateGroceryOccurrenceChecks({version:1,checks:item.groceryChecks,quantities:item.groceryQuantities});
  if(item.kind==='once'&&(!object(item.meal)||typeof item.meal.id!=='string'||!item.meal.id.startsWith('once-')||typeof item.meal.name!=='string'||!item.meal.name.trim()||!Array.isArray(item.meal.ingredients)||item.meal.ingredients.some(line=>typeof line!=='string')||item.meal.temporaryMeal!==true))throw Error('Invalid temporary meal');
 }
 if(value.linkedGroceryChecks)validateGroceryOccurrenceChecks({version:1,checks:value.linkedGroceryChecks,quantities:value.linkedGroceryQuantities});
 const ids=Object.values(value.slots).filter(item=>item.kind==='once').map(item=>item.meal.id);if(new Set(ids).size!==ids.length)throw Error('Duplicate temporary meal IDs');
 for(const [day,order] of Object.entries(value.order))if(!validKey(day+'::order')||!Array.isArray(order)||order.some(id=>typeof id!=='string')||new Set(order).size!==order.length)throw Error('Invalid weekday display order');
}
mealPersistence.inspect(validateStartupStorage);
function startupCore(core){return core&&Array.isArray(core.cats)&&!core.cats.length&&Array.isArray(core.meals)&&!core.meals.length?{...core,cats:['__empty_library__']}:core}
function validateStartupStorage(data){validateSavedRecords(data,false)}
// Startup and every replacement share this registry; unknown extension values remain opaque.
/* O48: Kitchen notes (ui.js) */
function validateKitchenNotes(list){
 const strings=v=>Array.isArray(v)&&v.every(x=>typeof x==='string');
 if(!Array.isArray(list)||list.some(n=>!n||typeof n!=='object'||Array.isArray(n)||typeof n.id!=='string'||!n.id||typeof n.title!=='string'||typeof n.text!=='string'||n.table!=null&&(typeof n.table!=='object'||!strings(n.table.head)||!Array.isArray(n.table.rows)||n.table.rows.some(r=>!strings(r)||r.length!==n.table.head.length)))||new Set(list.map(n=>n.id)).size!==list.length)throw Error('Invalid kitchen notes');
}
function validateSavedRecords(data,requireCore=false){
 const object=v=>v!==null&&typeof v==='object'&&!Array.isArray(v),strings=v=>Array.isArray(v)&&v.every(x=>typeof x==='string'),id=v=>typeof v==='string'||Number.isSafeInteger(v),days=['Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday'];
 const parsed={};
 const objectKeys=['mealRotationMixGroceryChoicesV1','mealRotationWeekdayCategoriesV1','mealRotationWeekdayMealOverridesV1','mealRotationWeekdayRecipeFiltersV1','mealRotationSelectedIngredientsV1','mealRotationTopCountsV1','mealRotationGroupIdentitiesV1','mealRotationWeekdayColorsV1','mealRotationCategoryColorsV1','mealRotationFractionMigrationBackupV2'];
 const nullableObjects=['mealRotationTimeVisibilityV1','mealRotationRecipeViewPrefsV1','mealRotationMakeAheadDisplayV1','mealRotationEditorSectionsV1','mealRotationGroupSectionExpansionV1','mealRotationIngredientMasterV1','mealRotationHiddenTipsV1'];
 const arrayKeys=['mealRotationCheckedIngredientsV1','mealRotationPinnedCategoriesV1','mealRotationExpandedCategoriesV1','mealRotationRecipeLabelCatalogV1','mealRotationGroupDisplayOrderV1','mealRotationMasterGroceryExcludedPlansV1','mealRotationMasterGroceryExcludedMealsV1'];
 const otherKeys=['mealRotationBuiltinSidesGroupV1','mealRotationUpNextOrderV1','mealRotationGroupRotationV1','mealRotationSideGroupsV1','mealRotationDataV1','mealRotationPlansV1','mealRotationCookingSessionsV1','mealRotationOccurrenceScalesV1','mealRotationGroceryOccurrenceChecksV1','mealRotationCookingTimerV1','mealRotationLastRotationBeforeV1','mealRotationManualGroceriesV1','mealRotationGroceryTextOverridesV1'];
 for(const [key,value]of Object.entries(data)){
  if(typeof value!=='string')throw Error('Invalid saved value: '+key);
  const structured=objectKeys.includes(key)||nullableObjects.includes(key)||arrayKeys.includes(key)||otherKeys.includes(key)||key.startsWith('mealRotationLastTopMealIdsV1:');
  if(!structured)continue;
  try{parsed[key]=JSON.parse(value)}catch(e){throw Error('Unreadable saved JSON: '+key)}
  const v=parsed[key];if(objectKeys.includes(key)&&!object(v)||nullableObjects.includes(key)&&v!==null&&!object(v)||arrayKeys.includes(key)&&!(key==='mealRotationMasterGroceryExcludedPlansV1'||key==='mealRotationMasterGroceryExcludedMealsV1'?Array.isArray(v)&&v.every(id):strings(v))||key.startsWith('mealRotationLastTopMealIdsV1:')&&(!Array.isArray(v)||v.some(x=>!id(x))))throw Error('Invalid saved record type: '+key);
 }
 if(Object.hasOwn(parsed,'mealRotationBuiltinSidesGroupV1')&&(typeof parsed.mealRotationBuiltinSidesGroupV1!=='string'||!parsed.mealRotationBuiltinSidesGroupV1))throw Error('Invalid built-in Sides identity');
 if(Object.hasOwn(parsed,'mealRotationUpNextOrderV1')&&(!Array.isArray(parsed.mealRotationUpNextOrderV1)||parsed.mealRotationUpNextOrderV1.some(v=>typeof v!=='string')||new Set(parsed.mealRotationUpNextOrderV1).size!==parsed.mealRotationUpNextOrderV1.length))throw Error('Invalid Ideas order');
 if(Object.hasOwn(parsed,'mealRotationGroupRotationV1')&&(!object(parsed.mealRotationGroupRotationV1)||Object.values(parsed.mealRotationGroupRotationV1).some(v=>typeof v!=='boolean')))throw Error('Invalid group rotation settings');
 if(Object.hasOwn(parsed,'mealRotationSideGroupsV1')&&(!object(parsed.mealRotationSideGroupsV1)||Object.values(parsed.mealRotationSideGroupsV1).some(v=>typeof v!=='boolean')))throw Error('Invalid side group settings');
 if(Object.hasOwn(parsed,'mealRotationGroceryTextOverridesV1'))validateGroceryTextOverrides(parsed.mealRotationGroceryTextOverridesV1);
 if(Object.hasOwn(parsed,'mealRotationManualGroceriesV1'))validateManualGroceryItems(parsed.mealRotationManualGroceriesV1);
 for(const key of ['mealRotationDeletedRecipesV1','mealRotationRecipeDislikesV1'])if(Object.hasOwn(data,key)){let list;try{list=JSON.parse(data[key])}catch(e){throw Error('Unreadable saved JSON: '+key)}if(!Array.isArray(list)||list.some(x=>!object(x)||typeof x.id!=='string'||typeof x.name!=='string'||key==='mealRotationDeletedRecipesV1'&&(!Array.isArray(x.records)||x.records.some(r=>!object(r)||!object(r.meal)))))throw Error('Invalid saved list: '+key)}
 if(Object.hasOwn(data,'mealRotationKitchenNotesV1')){let list;try{list=JSON.parse(data.mealRotationKitchenNotesV1)}catch(e){throw Error('Unreadable saved JSON: mealRotationKitchenNotesV1')}validateKitchenNotes(list)}
 if(requireCore&&!Object.hasOwn(data,'mealRotationDataV1'))throw Error('Missing recipe collection');
 if(Object.hasOwn(data,'mealRotationDataV1'))validateBackupCore(startupCore(parsed.mealRotationDataV1));
 if(Object.hasOwn(data,'mealRotationPlansV1'))validateBackupCore({...startupCore(parsed.mealRotationDataV1),mealPlans:parsed.mealRotationPlansV1});
 const assignments=[parsed.mealRotationWeekdayCategoriesV1,...(parsed.mealRotationPlansV1?.plans||[]).map(p=>p.weekdayCategories)].filter(Boolean);for(const map of assignments)if(Object.values(map).some(v=>typeof v!=='string'&&!strings(v)))throw Error('Invalid weekday assignments');
 const selected=parsed.mealRotationSelectedIngredientsV1;if(selected&&Object.values(selected).some(v=>!strings(v)))throw Error('Invalid grocery selections');
 const identities=parsed.mealRotationGroupIdentitiesV1;if(identities&&(Object.values(identities).some(v=>typeof v!=='string'||!v)||new Set(Object.values(identities)).size!==Object.values(identities).length))throw Error('Invalid group identities');
 for(const key of ['mealRotationWeekdayColorsV1','mealRotationCategoryColorsV1'])if(parsed[key]&&Object.values(parsed[key]).some(v=>typeof v!=='string'||!/^#[0-9a-fA-F]{6}$/.test(v)))throw Error('Invalid saved colors: '+key);
 for(const key of ['mealRotationWeekdayMealOverridesV1'])if(parsed[key]&&Object.values(parsed[key]).some(v=>!id(v)))throw Error('Invalid saved meal choice');
 if(parsed.mealRotationWeekdayRecipeFiltersV1&&Object.values(parsed.mealRotationWeekdayRecipeFiltersV1).some(v=>!strings(v)))throw Error('Invalid legacy weekday filters');
 if(parsed.mealRotationTopCountsV1&&Object.values(parsed.mealRotationTopCountsV1).some(v=>!['number','string'].includes(typeof v)||!Number.isFinite(Number(v))))throw Error('Invalid group counts');
 if(parsed.mealRotationGroupDisplayOrderV1&&new Set(parsed.mealRotationGroupDisplayOrderV1).size!==parsed.mealRotationGroupDisplayOrderV1.length)throw Error('Invalid meal-group display order');
 for(const [key,fields]of [['mealRotationMakeAheadDisplayV1',['showMakeAheadReminders','showCompletedToday','autoCloseTodo','automaticMarinating','automaticDefrost','automaticSourdough']],['mealRotationEditorSectionsV1',['ingredients','instructions']]])if(parsed[key]&&fields.some(field=>field in parsed[key]&&typeof parsed[key][field]!=='boolean'))throw Error('Invalid display preferences: '+key);
 const prepDays=parsed.mealRotationMakeAheadDisplayV1;if(prepDays&&['sourdoughFeedDays','sourdoughBreadDays'].some(field=>field in prepDays&&!(Number.isInteger(prepDays[field])&&prepDays[field]>=0&&prepDays[field]<=7)))throw Error('Invalid display preferences: mealRotationMakeAheadDisplayV1');
 const times=parsed.mealRotationTimeVisibilityV1;if(times&&['top','category','all'].some(view=>view in times&&(!object(times[view])||['cooking','marinate'].some(field=>field in times[view]&&typeof times[view][field]!=='boolean'))))throw Error('Invalid time display preferences');
 const expansion=parsed.mealRotationGroupSectionExpansionV1;if(expansion&&(expansion.version!==1||!object(expansion.groups)||Object.values(expansion.groups).some(v=>!object(v)||['rotation','ideas'].some(k=>k in v&&typeof v[k]!=='boolean'))))throw Error('Invalid group section expansion');
 const prefs=parsed.mealRotationRecipeViewPrefsV1;if(prefs){if('mode'in prefs&&!['full','split'].includes(prefs.mode))throw Error('Invalid recipe view mode');for(const k of ['ratio','landscapeRatio','timerAlarmVolume'])if(k in prefs&&!Number.isFinite(prefs[k]))throw Error('Invalid recipe view preference');for(const k of ['syncIngredients','autoCompleteIngredients','keepScreenAwake','autoOpenLinkedRecipes'])if(k in prefs&&typeof prefs[k]!=='boolean')throw Error('Invalid recipe view preference')}
 const fractions=parsed.mealRotationFractionMigrationBackupV2;if(fractions&&Object.values(fractions).some(v=>v!==null&&typeof v!=='string'))throw Error('Invalid fraction migration backup');
 if(Object.hasOwn(data,'mealRotationCookingSessionsV1'))validateCookingSessions(parsed.mealRotationCookingSessionsV1);
 if(Object.hasOwn(data,'mealRotationOccurrenceScalesV1'))validateOccurrenceScales(parsed.mealRotationOccurrenceScalesV1,parsed.mealRotationGroupIdentitiesV1||{});
 if(Object.hasOwn(data,'mealRotationGroceryOccurrenceChecksV1'))validateGroceryOccurrenceChecks(parsed.mealRotationGroceryOccurrenceChecksV1);
 const timer=parsed.mealRotationCookingTimerV1;if(timer!==undefined&&timer!==null){if(!object(timer)||timer.version!==1||!['running','paused','complete'].includes(timer.status)||['id','recipeId','recipeName','stepToken','stepText'].some(k=>typeof timer[k]!=='string')||timer.status==='running'&&!Number.isFinite(timer.deadline)||timer.status==='paused'&&(!Number.isFinite(timer.remaining)||timer.remaining<=0))throw Error('Invalid cooking timer')}
 const history=parsed.mealRotationLastRotationBeforeV1;if(history!==undefined&&history!==null){if(!object(history)||!Array.isArray(history.meals)||!Array.isArray(history.mealPlans))throw Error('Invalid rotation history');validateBackupCore(startupCore({...history,mealPlans:{plans:history.mealPlans,...(typeof history.activePlanId==='string'?{activeId:history.activePlanId}:{})}}))}
 return parsed;
}
// S302 (her rule 2026-12-26): a meal is in Unassigned only while it has no group. Copying from Unassigned used to leave the original there; each time the
// app opens (also after a backup is restored) such a leftover goes and everything that pointed at it (planned days, sides, ticks, progress) points at the
// same recipe's copy in a group. Runs on the saved data before anything else reads it; if any part can't be read or checked, nothing is changed.
function dropGroupedUnassignedCopies(){
 if(mealPersistence.recovery)return 0;
 const before=new Map();
 try{
  const raw=localStorage.getItem('mealRotationDataV1');if(!raw)return 0;const data=JSON.parse(raw);if(!Array.isArray(data?.meals)||!Array.isArray(data.cats))return 0;
  const swap=new Map();for(const meal of data.meals){if(!meal||meal.cat!==''||!meal.linkGroup)continue;const peers=data.meals.filter(m=>m&&m.linkGroup===meal.linkGroup&&m.cat&&data.cats.includes(m.cat)),keep=peers.find(m=>m.rotation===true)||peers[0];if(keep)swap.set(String(meal.id),String(keep.id))}
  if(!swap.size)return 0;
  const words=/(text|name|amount|quantity|quantities|ingredients|steps|lines|notes|labels?|title|scale|size|multiplier|servings|hours|minutes|day|date|version|status)$/i,ids=/(meal|recipe|parent)ids?$/i,maps=/^(occasionalMeals|weekdayMealOverrides|cycleRetainedSlots|pinnedMealsV1|mealRotation(WeekdayMealOverrides|LastTopMealIds|MasterGroceryExcludedMeals|UpNextOrder).*)$/;
  const string=text=>{if(swap.has(text))return swap.get(text);if(text[0]==='['||text[0]==='{')try{return JSON.stringify(follow(JSON.parse(text)))}catch(e){return text}const at=/^(.*(?:linked:|recipe:|meal:|::))(\d+)$/.exec(text);return at&&swap.has(at[2])?at[1]+swap.get(at[2]):text};
  const follow=(value,key='')=>{
   if(typeof value==='string')return words.test(key)?value:string(value);
   if(typeof value==='number')return (ids.test(key)||maps.test(key))&&swap.has(String(value))?Number(swap.get(String(value))):value;
   if(Array.isArray(value)){const next=value.map(item=>follow(item,key)),seen=new Set();return next.some((item,i)=>typeof item==='string'&&item!==value[i])?next.filter(item=>typeof item!=='string'||!seen.has(item)&&!!seen.add(item)):next}
   if(!value||typeof value!=='object'||key==='ingredientOverrides')return value;
   const next={};for(const [k,v]of Object.entries(value)){const name=string(k);if(name!==k&&Object.hasOwn(value,name))continue;next[name]=follow(v,maps.test(key)?key:k)}return next};
  const recipes=list=>list.filter(m=>!swap.has(String(m?.id))).map(m=>{const next={...m};for(const key of ['linkedMealIds','serveWithEntriesV1'])if(next[key])next[key]=follow(next[key],key);return next});
  const past=record=>{if(!record||!Array.isArray(record.meals))return record;const {meals:list,lastRotationBefore,...rest}=record,next={...follow(rest),meals:recipes(list)};if(lastRotationBefore!==undefined)next.lastRotationBefore=typeof lastRotationBefore==='string'?JSON.stringify(past(JSON.parse(lastRotationBefore))):past(lastRotationBefore);return next};
  const updates={mealRotationDataV1:JSON.stringify({...data,meals:recipes(data.meals)})},keys=['mealRotationPlansV1','mealRotationWeekdayMealOverridesV1','mealRotationSelectedIngredientsV1','mealRotationCookingSessionsV1','mealRotationOccurrenceScalesV1','mealRotationGroceryOccurrenceChecksV1','mealRotationMasterGroceryExcludedMealsV1','mealRotationUpNextOrderV1','mealRotationPlannedMealsV1','mealRotationCookingTimerV1','mealRotationCookingTimersV1','mealRotationSideWeekSkipsV1','mealRotationSometimesLinksV1','mealRotationMixGroceryChoicesV1','mealRotationLastRotationBeforeV1'];
  for(let i=0;i<localStorage.length;i++){const key=localStorage.key(i);if(key?.startsWith('mealRotationLastTopMealIdsV1:'))keys.push(key)}
  for(const key of keys){const saved=localStorage.getItem(key);if(!saved)continue;let value;try{value=JSON.parse(saved)}catch(e){continue}const next=JSON.stringify(key==='mealRotationLastRotationBeforeV1'?past(value):follow(value,key));if(next!==JSON.stringify(value))updates[key]=next}
  const all={};for(let i=0;i<localStorage.length;i++){const key=localStorage.key(i);if(/^mealRotation(?!Test)/.test(key))all[key]=localStorage.getItem(key)}validateSavedRecords({...all,...updates});
  for(const key of Object.keys(updates))before.set(key,localStorage.getItem(key));
  for(const [key,value]of Object.entries(updates))localStorage.setItem(key,value);
  return swap.size;
 }catch(e){for(const [key,value]of before)try{value===null?localStorage.removeItem(key):localStorage.setItem(key,value)}catch(_){}return 0}
}
let bulkRecipeStorageDraft=null;const localStorage=bulkRecipeStorageBridge(mealBulkStorageBase);dropGroupedUnassignedCopies();let cats=[],active='',menuCat=null,editId=null,showTop=true,checkedIngredients=new Set(),id=1,history=[],redoHistory=[];try{const savedChecks=JSON.parse(localStorage.getItem('mealRotationCheckedIngredientsV1')||'[]');if(Array.isArray(savedChecks))checkedIngredients=new Set(savedChecks)}catch(e){}// Cooking and marinating time visibility is independent in My Rotation and category pages.
// Version 2 backups capture every app-owned persistent key, including grocery selections.
// Preserve the original fields for compatibility with older backup readers.
// S405: which day this phone saved a backup is about the phone, so it stays out of backups, and restoring one leaves it alone.
const BACKUP_NUDGE_KEY='mealRotationBackupNudgeV1';
function captureBackupStorage(){
 const data={};
 for(let i=0;i<localStorage.length;i++){
  const key=localStorage.key(i);
  if(key&&key.startsWith('mealRotation')&&!key.startsWith('mealRotationTestSandboxV1:')&&!key.startsWith('mealRotationTESTONLY__')&&key!==BACKUP_NUDGE_KEY)data[key]=localStorage.getItem(key);
 }
 return data;
}
function validateServingRecords(records){
 const object=x=>x!==null&&typeof x==='object'&&!Array.isArray(x);if(!Array.isArray(records))throw Error('Invalid Serve with entries');const seen=new Set();
 for(const side of records){if(!object(side)||typeof side.id!=='string'||!side.id||seen.has(side.id)||!['fixed','rotating','simple'].includes(side.type)||side.always!==undefined&&typeof side.always!=='boolean')throw Error('Invalid Serve with entry');seen.add(side.id);
  if(side.type==='simple')validateSimpleSides([{id:side.id,name:side.name,ingredients:side.ingredients||[]}]);
  else if(side.type==='rotating'){if(!Array.isArray(side.groupIds)||!side.groupIds.length||side.groupIds.some(id=>typeof id!=='string'||!id))throw Error('Invalid rotating side groups');for(const k of ['excludeIds','knownIds'])if(side[k]!==undefined&&(!Array.isArray(side[k])||side[k].some(id=>typeof id!=='string')))throw Error('Invalid side mix')/* v860 (D21) */}
  else if(typeof (side.recipeId||side.mealId)!=='string'||!(side.recipeId||side.mealId))throw Error('Invalid fixed side recipe');
  for(const key of ['mealId','recipeId','sourceCat','sourceParentId','chosenGroupId','sourceOccurrence'])if(side[key]!==undefined&&typeof side[key]!=='string')throw Error('Invalid side source');
 }
}
// Validate the complete backup before changing any saved data.
function validateBackupCore(d){
 const weekdays=['Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday'];
 const object=x=>x!==null&&typeof x==='object'&&!Array.isArray(x);
 if(!object(d)||!Array.isArray(d.cats)||d.cats.some(c=>typeof c!=='string'||!c.trim())||new Set(d.cats).size!==d.cats.length)throw new Error('Invalid groups');
 if(!Array.isArray(d.meals))throw new Error('Invalid recipes: recipe list is missing');const invalidRecipe=d.meals.find(m=>!object(m)||!Number.isSafeInteger(Number(m.id))||Number(m.id)<1||typeof m.name!=='string'||(m.cat!==''&&!d.cats.includes(m.cat))||('ingredients'in m&&!Array.isArray(m.ingredients))||('labels'in m&&(!Array.isArray(m.labels)||m.labels.some(x=>typeof x!=='string'))));if(invalidRecipe!==undefined)throw new Error('Invalid recipes: '+(object(invalidRecipe)?String(invalidRecipe.name||'unnamed recipe')+' (ID '+String(invalidRecipe.id??'missing')+')':'invalid recipe entry'));
 for(const m of d.meals){if('serveWithEntriesV1'in m)validateServingRecords(m.serveWithEntriesV1);if('simpleSides'in m)validateSimpleSides(m.simpleSides);if('upNextStar'in m&&typeof m.upNextStar!=='boolean')throw Error('Invalid Ideas star');if('aiRecipe'in m&&typeof m.aiRecipe!=='boolean')throw Error('Invalid AI recipe marker');if('clippedRecipe'in m&&typeof m.clippedRecipe!=='boolean')throw Error('Invalid clipped recipe marker');if('serveWith'in m&&(!Array.isArray(m.serveWith)||m.serveWith.some(v=>typeof v!=='string'||!v.trim())))throw Error('Invalid Serve with preferences');if('preferredSideGroupIds'in m&&(!Array.isArray(m.preferredSideGroupIds)||m.preferredSideGroupIds.some(id=>typeof id!=='string'||!id)))throw Error('Invalid preferred side groups');if('instructions'in m&&m.instructions!=null&&typeof m.instructions!=='string'&&(!Array.isArray(m.instructions)||m.instructions.some(b=>typeof b!=='string'&&(!b||typeof b!=='object'||!['step','section'].includes(b.type)||typeof b.text!=='string'))))throw Error('Invalid recipe instructions');if('notes'in m&&typeof m.notes!=='string')throw Error('Invalid recipe notes');if('servings'in m&&(!Number.isInteger(m.servings)||m.servings<1||m.servings>999))throw Error('Invalid servings');}
 if(new Set(d.meals.map(m=>String(m.id))).size!==d.meals.length)throw new Error('Duplicate recipe IDs');
 if('active'in d&&typeof d.active!=='string')throw new Error('Invalid active group');
 if('mealPlans'in d){const plans=d.mealPlans;if(!object(plans)||!Array.isArray(plans.plans)||!plans.plans.length||plans.plans.some(p=>!object(p)||typeof p.id!=='string'||!p.id||typeof p.name!=='string'||!object(p.weekdayCategories)||('weekdayMealOverrides'in p&&!object(p.weekdayMealOverrides))||('weekdayRecipeFilters'in p&&!object(p.weekdayRecipeFilters))||('pinnedCats'in p&&!Array.isArray(p.pinnedCats)))||new Set(plans.plans.map(p=>p.id)).size!==plans.plans.length||('activeId'in plans&&!plans.plans.some(p=>p.id===plans.activeId)))throw new Error('Invalid meal plans');}
 if(d.mealPlans)for(const plan of d.mealPlans.plans)if('sideGroupPairs'in plan&&(!object(plan.sideGroupPairs)||Object.entries(plan.sideGroupPairs).some(([day,pairs])=>!weekdays.includes(day)||!object(pairs)||Object.values(pairs).some(id=>typeof id!=='string'||!id))))throw Error('Invalid side-group pairing');
 if(d.mealPlans)for(const plan of d.mealPlans.plans)if('dependentSideState'in plan&&(!object(plan.dependentSideState)||Object.entries(plan.dependentSideState).some(([key,value])=>{let parts;try{parts=JSON.parse(key)}catch(e){return true}return !Array.isArray(parts)||parts.length!==2||!weekdays.includes(parts[0])||typeof parts[1]!=='string'||!object(value)||typeof value.mainId!=='string'||typeof value.mealId!=='string'||typeof value.automatic!=='boolean'})))throw Error('Invalid dependent side state');
 if(d.mealPlans)for(const plan of d.mealPlans.plans){
  if(plan.servingSidesV1!==undefined){if(!object(plan.servingSidesV1))throw Error('Invalid serving snapshots');for(const [key,sides]of Object.entries(plan.servingSidesV1)){let parts;try{parts=JSON.parse(key)}catch(_){throw Error('Invalid serving identity')}if(!Array.isArray(parts)||parts.length!==6||parts.some(p=>typeof p!=='string')||parts[0]!==plan.id)throw Error('Invalid serving identity');validateServingRecords(sides);for(const side of sides)if(side.sourceOccurrence!==undefined){let source;try{source=JSON.parse(side.sourceOccurrence)}catch(_){throw Error('Invalid side source identity')}if(!Array.isArray(source)||source.length!==5||source.some(p=>typeof p!=='string')||source[0]!==plan.id||source[1]!==parts[1]||source[2]!==String(side.mealId||side.recipeId))throw Error('Invalid side source identity')}}}
  if(plan.extraMealsV1!==undefined&&(!Array.isArray(plan.extraMealsV1)||plan.extraMealsV1.some(x=>!object(x)||typeof x.id!=='string'||!x.id||x.mealId!==undefined&&(typeof x.mealId!=='string'||!x.mealId)||x.name!==undefined&&typeof x.name!=='string'||!x.mealId&&!String(x.name||'').trim()||x.pinned!==undefined&&x.pinned!==true||x.ahead!==undefined&&x.ahead!==true||x.groupId!==undefined&&(typeof x.groupId!=='string'||!x.groupId)||[x.groupIds,x.mealIds].some(l=>l!==undefined&&(!Array.isArray(l)||l.some(id=>typeof id!=='string'||!id)))||x.turns!==undefined&&(!object(x.turns)||Object.values(x.turns).some(t=>typeof t!=='string'))||x.next!==undefined&&!object(x.next)/* O55 */||x.skipped!==undefined&&!['week','until'].includes(x.skipped)||x.groceries!==undefined&&(!Array.isArray(x.groceries)||x.groceries.some(t=>typeof t!=='string'))||x.groceryLines!==undefined&&(!Array.isArray(x.groceryLines)||x.groceryLines.some(t=>typeof t!=='string'))||x.scale!==undefined&&!(Number(x.scale)>0)||x.ingredients!==undefined&&(!Array.isArray(x.ingredients)||x.ingredients.some(i=>!object(i)||typeof i.id!=='string'||typeof i.text!=='string')))))throw Error('Invalid other meals');/* O4 */
  if(plan.pinnedMealsV1!==undefined&&(!object(plan.pinnedMealsV1)||Object.values(plan.pinnedMealsV1).some(id=>typeof id!=='string'||!id)))throw Error('Invalid pinned meals');
  if(plan.pinnedSwapsV1!==undefined&&(!object(plan.pinnedSwapsV1)||Object.values(plan.pinnedSwapsV1).some(rec=>!object(rec)||typeof rec.mealId!=='string'||!rec.mealId||rec.meal!==undefined&&(!object(rec.meal)||typeof rec.meal.id!=='string'||!rec.meal.id.startsWith('once-')||typeof rec.meal.name!=='string'||!Array.isArray(rec.meal.ingredients)||rec.meal.temporaryMeal!==true))))throw Error('Invalid pinned swaps');/* v647 */
  if(plan.sideRuleStateV1!==undefined&&(!object(plan.sideRuleStateV1)||Object.values(plan.sideRuleStateV1).some(state=>!object(state)||!Number.isSafeInteger(state.turn)||state.turn<0||!object(state.used)||Object.values(state.used).some(ids=>!Array.isArray(ids)||ids.some(id=>typeof id!=='string')))))throw Error('Invalid side rotation state');
  if(plan.alternatingGroupsV1!==undefined&&(!object(plan.alternatingGroupsV1)||Object.values(plan.alternatingGroupsV1).some(seq=>!object(seq)||!weekdays.includes(seq.day)||!Array.isArray(seq.groups)||seq.groups.length<2||seq.groups.some(id=>typeof id!=='string'||!id)||!Number.isSafeInteger(seq.position)||seq.position<0||seq.position>=seq.groups.length||seq.credits!==undefined&&(!object(seq.credits)||Object.values(seq.credits).some(v=>!Number.isFinite(v)))||seq.forceNext!==undefined&&!seq.groups.includes(seq.forceNext))))throw Error('Invalid alternating assignments');
  if(plan.ownMealsV1!==undefined){const s=plan.ownMealsV1?.schedule,list=x=>Array.isArray(x)&&x.every(y=>typeof y==='string');if(!object(plan.ownMealsV1)||!object(s)||!object(s.days)||Object.entries(s.days).some(([day,ids])=>!weekdays.includes(day)||!list(ids))||!object(s.turns)||Object.values(s.turns).some(seq=>!object(seq)||!weekdays.includes(seq.day)||!list(seq.groups)||seq.groups.length<2||!Number.isSafeInteger(seq.position)||seq.position<0||seq.position>=seq.groups.length)||!list(s.leftovers)||plan.ownMealsV1.since!==undefined&&!Number.isFinite(plan.ownMealsV1.since))throw Error('Invalid saved schedule')}/* O38 */
  const pending=plan.pendingNextWeekV1;if(pending!==undefined&&(!object(pending)||pending.version!==1||!/^\d{4}-\d{2}-\d{2}$/.test(pending.week)||!object(pending.choices)||Object.values(pending.choices).some(choice=>!object(choice)||!weekdays.includes(choice.day)||typeof choice.groupId!=='string'||typeof choice.mealId!=='string'||choice.empty!==undefined&&typeof choice.empty!=='boolean'||choice.provenance!==undefined&&!['manual','automatic','unknown'].includes(choice.provenance))||pending.emptyDaysV1!==undefined&&(!Array.isArray(pending.emptyDaysV1)||pending.emptyDaysV1.some(day=>!weekdays.includes(day)))))throw Error('Invalid pending next week');
 }
 if(d.mealPlans)for(const plan of d.mealPlans.plans)if('weekSchedule'in plan)validateWeekSchedule(plan.weekSchedule);
 if(d.mealPlans)for(const plan of d.mealPlans.plans)if('simpleSideOccurrences'in plan){if(!object(plan.simpleSideOccurrences))throw Error('Invalid occurrence sides');for(const [key,sides]of Object.entries(plan.simpleSideOccurrences)){let parts;try{parts=JSON.parse(key)}catch(e){throw Error('Invalid side occurrence')}if(!Array.isArray(parts)||parts.length!==6||parts.some(part=>typeof part!=='string'))throw Error('Invalid side occurrence');validateSimpleSides(sides)}}
 if(d.mealPlans)for(const plan of d.mealPlans.plans)if('occasionalMeals'in plan&&(!object(plan.occasionalMeals)||Object.entries(plan.occasionalMeals).some(([day,id])=>!weekdays.includes(day)||!['string','number'].includes(typeof id)||!String(id).trim())))throw Error('Invalid one-time meals');
 for(const key of ['weekdayCategories','weekdayMealOverrides','weekdayColors','categoryColors','timeDisplayPrefs'])if(key in d&&!object(d[key]))throw new Error('Invalid '+key);
 for(const key of ['pinnedCats','expandedCats'])if(key in d&&(!Array.isArray(d[key])||d[key].some(x=>typeof x!=='string')))throw new Error('Invalid '+key);
}
function validateBackupStorage(data){
 if(!data||typeof data!=='object'||Array.isArray(data))throw Error('Invalid backup storage');
 if(Object.keys(data).some(key=>!key.startsWith('mealRotation')||key==='mealRotationRecoveryJournalV1'))throw Error('Invalid backup storage key');
 validateSavedRecords(data,true);
}
function normalizeImportedBackup(d){
 if(!d||typeof d!=='object'||Array.isArray(d))throw Error('Invalid backup');
 if(d.storage!==undefined&&(!d.storage||typeof d.storage!=='object'||Array.isArray(d.storage)))throw Error('Invalid backup storage');
 if('cats'in d||'meals'in d)validateBackupCore(startupCore(d));
 // Test-only records can be present in older exports. Never import them as app data.
 const cleaned={};
 for(const [key,value] of Object.entries(d.storage||{})){
  if(key==='mealRotationRecoveryJournalV1'||key.startsWith('mealRotationTestSandboxV1:')||key.startsWith('mealRotationTESTONLY__'))continue;
  cleaned[key]=value;
 }
 // The top-level recipe collection is authoritative for this backup format.
 if('cats'in d||'meals'in d)cleaned.mealRotationDataV1=JSON.stringify({cats:d.cats,active:d.active,meals:d.meals});
 if(d.mealPlans)cleaned.mealRotationPlansV1=JSON.stringify(d.mealPlans);
 if(d.weekdayCategories)cleaned.mealRotationWeekdayCategoriesV1=JSON.stringify(d.weekdayCategories);
 if(d.weekdayMealOverrides)cleaned.mealRotationWeekdayMealOverridesV1=JSON.stringify(d.weekdayMealOverrides);
 if(d.weekdayColors)cleaned.mealRotationWeekdayColorsV1=JSON.stringify(d.weekdayColors);
 if(d.categoryColors)cleaned.mealRotationCategoryColorsV1=JSON.stringify(d.categoryColors);
 if(d.pinnedCats)cleaned.mealRotationPinnedCategoriesV1=JSON.stringify(d.pinnedCats);
 if(d.expandedCats)cleaned.mealRotationExpandedCategoriesV1=JSON.stringify(d.expandedCats);
 if(typeof d.showMealPlanTabs==='boolean')cleaned.mealRotationShowPlanTabsV1=String(d.showMealPlanTabs);
 // Explicit top-level fields override storage; absent fields preserve storage verbatim.
 for(const [field,key]of Object.entries({cookSessions:'mealRotationCookingSessionsV1',checkedIngredients:'mealRotationCheckedIngredientsV1',timeDisplayPrefs:'mealRotationTimeVisibilityV1'}))if(Object.hasOwn(d,field))cleaned[key]=JSON.stringify(d[field]);
 for(const [field,key]of Object.entries({masterOpenMode:'mealRotationMasterOpenModeV1',masterPinsOverride:'mealRotationMasterPinsOverrideV1',autoPinTopCategories:'mealRotationAutoPinTopCategoriesV1',applyPinsToAllTabs:'mealRotationApplyPinsAllTabsV1'}))if(Object.hasOwn(d,field))cleaned[key]=String(d[field]);
 /* v674: an older backup's Rotate back copy is slimmed on restore (recipe content left out) so it fits */if(typeof cleaned.mealRotationLastRotationBeforeV1==='string'&&typeof slimRotationRecord==='function')try{cleaned.mealRotationLastRotationBeforeV1=JSON.stringify(slimRotationRecord(JSON.parse(cleaned.mealRotationLastRotationBeforeV1)))}catch(e){}
 return cleaned;
}
function restoreBackupStorage(data,operation=null){
 validateBackupStorage(data);
 const descriptor=operation||{id:'backup-restore',kind:'backup-restore',ownerId:null};
 try{const result=mealPersistence.transaction(()=>restoreBackupStorageWrites(data));mealPersistence.resolve(descriptor.id);if(descriptor.kind==='backup-restore')try{localStorage.removeItem('sharedHandoffV1:mealEvents')/* O63: events from Smorgas Chored added since that backup come back */}catch(e){}if(descriptor.kind==='backup-restore')noteBackup({asked:cookingLocalDate(new Date())});return result}
 catch(error){mealPersistence.offerRetry(operation?.retry||(()=>{restoreBackupStorage(data);mealPersistence.reload()}),{...descriptor,proposal:data});throw error}
}
function restoreBackupStorageWrites(data){
 if(!data||typeof data!=='object'||Array.isArray(data))throw new Error('Invalid backup storage');
 const entries=Object.entries(data);
 if(!entries.length||entries.some(([key,value])=>!key.startsWith('mealRotation')||typeof value!=='string'))throw new Error('Invalid backup storage');
 validateBackupStorage(data);
 // Never delete the existing records before the replacement has been written.
 // A persistent storage failure may prevent rollback, so preserve the original
 // recipe data until every other replacement has succeeded.
 const before=captureBackupStorage();
 const primary='mealRotationDataV1';
 const changed=[];
 try{
  for(const [key,value] of entries){
   if(key===primary||key===BACKUP_NUDGE_KEY||before[key]===value)continue;
   localStorage.setItem(key,value);
   changed.push(key);
  }
  // Commit the main recipe record last, after all other writes succeed.
  if(before[primary]!==data[primary]){
   localStorage.setItem(primary,data[primary]);
   changed.push(primary);
  }
  // Remove obsolete keys only after all replacement writes succeed.
  for(const key of Object.keys(before))if(!(key in data)){
   localStorage.removeItem(key);
   changed.push(key);
  }
 }catch(error){
  const rollbackFailures=[];
  for(const key of changed.reverse()){
   try{
    if(Object.prototype.hasOwnProperty.call(before,key))localStorage.setItem(key,before[key]);
    else localStorage.removeItem(key);
   }catch(e){rollbackFailures.push(key)}
  }
  if(rollbackFailures.length)throw new Error('Restore failed; some settings could not be rolled back ('+rollbackFailures.join(', ')+'). Your original backup file is unchanged. '+error.message);
  throw error;
 }
}

// Recipe content remains on existing meal records; cooking progress is separate.
const COOKING_SESSIONS_KEY='mealRotationCookingSessionsV1';
let cookingSessions={version:1,occurrences:{}},cookingStorageInvalid=false;
try{const saved=localStorage.getItem(COOKING_SESSIONS_KEY);if(saved){const parsed=JSON.parse(saved);validateCookingSessions(parsed);cookingSessions=parsed}}catch(e){cookingStorageInvalid=true}
function validateCookingSessions(value){
 const obj=x=>x!==null&&typeof x==='object'&&!Array.isArray(x);
 if(!obj(value)||value.version!==1||!obj(value.occurrences))throw Error('Invalid cooking progress');
 for(const [key,s] of Object.entries(value.occurrences)){
  if(!obj(s)||typeof s.id!=='string'||!s.id||!obj(s.context)||!['planId','day','cat','mealId','parentId'].every(k=>typeof s.context[k]==='string')||
   !['ingredients','steps'].every(k=>Array.isArray(s[k])&&s[k].every(v=>typeof v==='string'))||key!==cookingOccurrenceKey(s.context))throw Error('Invalid cooking occurrence');
  if(s.autoIngredients!==undefined&&(!Array.isArray(s.autoIngredients)||!s.autoIngredients.every(t=>typeof t==='string')))throw Error('Invalid automatic ingredient progress');
  if(s.ingredientOverrides!==undefined&&(!obj(s.ingredientOverrides)||!Object.values(s.ingredientOverrides).every(v=>typeof v==='boolean')))throw Error('Invalid manual ingredient choices');
 }
}
function writeCookingSessions(next){
 if(cookingStorageInvalid){showAppMessage('Saved cooking progress could not be read. Export a backup before repairing this browser’s saved data.');return false}
 try{localStorage.setItem(COOKING_SESSIONS_KEY,JSON.stringify(next));cookingSessions=next;return true}
 catch(e){showAppMessage('Cooking progress could not be saved. Your browser may be low on storage. Existing recipes and saved progress have not been replaced.');return false}
}
function cookingOccurrenceKey(c){return JSON.stringify([c.planId,c.day,c.mealId,c.parentId||'',...(c.scaleDate?[c.scaleDate]:[])])}
function cookingContext(planId,day,cat,meal,parentId=''){return {planId:String(planId),day:String(day),cat:String(cat),mealId:String(meal.id),parentId:parentId==null?'':String(parentId)}}
function cookingSession(context,create=false){
 if(!context)return null;const key=cookingOccurrenceKey(context);if(cookingSessions.occurrences[key])return cookingSessions.occurrences[key];
 if(!create)return null;
 const next=JSON.parse(JSON.stringify(cookingSessions));
 next.occurrences[key]={id:typeof crypto.randomUUID==='function'?crypto.randomUUID():'cook-'+Date.now()+'-'+Math.random().toString(36).slice(2),context:{...context},ingredients:[],steps:[]};
 return writeCookingSessions(next)?cookingSessions.occurrences[key]:null;
}
// Materialized ingredients remain compatible with older backups. Explicit choices win.
function prepareIngredientChoices(session){
 if(!session.autoIngredients)session.autoIngredients=[];
 if(!session.ingredientOverrides)session.ingredientOverrides=Object.fromEntries(session.ingredients.filter(t=>!session.autoIngredients.includes(t)).map(t=>[t,true]));
}
function materializeIngredientChoices(session){
 const manual=session.ingredientOverrides||{},automatic=session.autoIngredients||[];
 session.ingredients=[...new Set([...Object.entries(manual).filter(([,done])=>done).map(([token])=>token),...automatic.filter(token=>manual[token]!==false)])];
}
function updateAutomaticCookingIngredients(session,meal,newlyCompletedStep=null){
 prepareIngredientChoices(session);
 const matches=recipeIngredientMatches(meal),requirements=new Map();
 // Repeated indistinguishable steps cannot safely establish that an ingredient is finished.
 const steps=cookingItemTokens(meal).steps.filter(s=>s.type==='step'&&cleanInstructionBlock(s).type==='step');
 if(steps.every(s=>matches.has(s.token)))for(const [step,ingredients] of matches)for(const ingredient of ingredients){if(!requirements.has(ingredient))requirements.set(ingredient,[]);requirements.get(ingredient).push(step)}
 const candidates=new Set(session.autoIngredients);
 for(const step of Array.isArray(newlyCompletedStep)?newlyCompletedStep:[newlyCompletedStep])for(const token of matches.get(step)||[])candidates.add(token);
 session.autoIngredients=[...candidates].filter(token=>requirements.has(token)&&requirements.get(token).every(step=>session.steps.includes(step)));
 materializeIngredientChoices(session);
}

const OCCURRENCE_SCALES_KEY='mealRotationOccurrenceScalesV1',RECIPE_SCALES=[.5,1,1.5,2,3];
let occurrenceScales={version:1,occurrences:{}},scaleStorageInvalid=false;
function validateOccurrenceScales(value,groupIdentities=null){
 if(!value||value.version!==1||!value.occurrences||typeof value.occurrences!=='object'||Array.isArray(value.occurrences))throw Error('Invalid recipe scaling');
 if(value.defaults!==undefined&&(!value.defaults||Array.isArray(value.defaults)||typeof value.defaults!=='object'||Object.values(value.defaults).some(n=>!validRecipeMultiplier(n))))throw Error('Invalid recipe default multipliers');
 if(value.weekly!==undefined&&(!value.weekly||Array.isArray(value.weekly)||typeof value.weekly!=='object'||Object.values(value.weekly).some(w=>!w||!validRecipeMultiplier(w.multiplier)||!/^\d{4}-\d{2}-\d{2}$/.test(String(w.until)))))throw Error('Invalid weekly recipe multipliers');/* v826 (S187) */
 for(const [key,entry] of Object.entries(value.occurrences))if(!entry||!validRecipeMultiplier(entry.multiplier)||!entry.context||entry.context.scaleGroupId!==undefined&&typeof entry.context.scaleGroupId!=='string'||!['planId','day','cat','mealId','parentId'].every(k=>typeof entry.context[k]==='string')||(key!==cookingOccurrenceKey(entry.context)&&key!==scaleOccurrenceKey(entry.context,groupIdentities)))throw Error('Invalid recipe scale occurrence');
}
try{const raw=localStorage.getItem(OCCURRENCE_SCALES_KEY);if(raw){const parsed=JSON.parse(raw);validateOccurrenceScales(parsed);occurrenceScales=parsed}}catch(e){scaleStorageInvalid=true}
function writeOccurrenceScales(next){
 if(scaleStorageInvalid){showAppMessage('Saved recipe multipliers could not be read. Export a backup before repairing this browser’s data.');return false}
 try{localStorage.setItem(OCCURRENCE_SCALES_KEY,JSON.stringify(next));occurrenceScales=next;return true}catch(e){showAppMessage('The recipe multiplier could not be saved. Existing data has been kept.');return false}
}
function validRecipeMultiplier(value){return typeof value==='number'&&Number.isFinite(value)&&value>0}
// Keep cooking-progress identities unchanged. Scales distinguish independent group slots.
function scaleOccurrenceKey(c,groupIdentities=null){
 // Startup validates scales before rotation.js defines groupIdentity. Resolve the
 // same saved identity here without depending on later scripts or creating IDs.
 let identity=c.scaleGroupId;if(!identity){try{identity=(groupIdentities||JSON.parse(localStorage.getItem('mealRotationGroupIdentitiesV1')||'{}'))[c.cat]}catch(_){}}
 return JSON.stringify([c.planId,c.day,c.mealId,c.parentId||'',identity||c.cat,...(c.scaleDate?[c.scaleDate]:[])]);
}
/* v826 (S187/S188): one resolver for every scale. Order: a scale set on this one meal; then, for a side, its pairing with the main recipe
   (a fixed size saved on the main recipe's sideScaleV1, otherwise it follows the main recipe's size); otherwise the recipe's this-week scale
   (occurrenceScales.weekly, until its week rolls over) and then its remembered scale (defaults). Scales never multiply. */
function scaleRefDate(context){if(context?.scaleDate)return context.scaleDate;const plan=typeof mealPlans!=='undefined'?mealPlans.find(p=>String(p.id)===String(context?.planId))||mealPlans.find(p=>p.id===activePlanId)||mealPlans[0]:null;return cookingLocalDate(plan&&typeof mealPlanWeekStart==='function'?mealPlanWeekStart(plan):new Date())}
function scaleWeekEnd(){const plan=mealPlans.find(p=>p.id===activePlanId)||mealPlans[0],d=new Date(plan&&typeof mealPlanWeekStart==='function'?mealPlanWeekStart(plan):new Date());d.setDate(d.getDate()+6);return cookingLocalDate(d)}
function recipeWeekMultiplier(id,ref){const w=occurrenceScales.weekly?.[String(id)];return w&&validRecipeMultiplier(w.multiplier)&&String(ref)<=String(w.until)?w.multiplier:null}
function recipeBaseMultiplier(id,ref=scaleRefDate(null)){return recipeWeekMultiplier(id,ref)??recipeDefaultMultiplier(id)}
function sideParentFor(context){if(!context?.parentId||typeof meals==='undefined')return null;const parent=meals.find(m=>String(m.id)===String(context.parentId));return parent&&String(parent.id)!==String(context.mealId)&&!parent.spiceMix?parent:null}
function exactOccurrenceScale(context){const exact=occurrenceScales.occurrences[scaleOccurrenceKey(context)];if(exact)return exact.multiplier;const legacy=occurrenceScales.occurrences[cookingOccurrenceKey(context)];return legacy&&legacy.context.cat===context.cat&&!context.scaleDate?legacy.multiplier:null}
function parentScaleFor(context,parent){const pid=String(parent.id),date=context.scaleDate||'';for(const e of Object.values(occurrenceScales.occurrences)){const c=e.context;if(c.planId===context.planId&&c.day===context.day&&c.mealId===pid&&!c.parentId&&(c.scaleDate||'')===date)return e.multiplier}return contextBaseMultiplier({...context,mealId:pid,parentId:''})*leftoverDinners({...context,mealId:pid,parentId:''})/* v956 (O33) */}
// O67: on the days of a visit whose recipes are scaled for the guests, that amount; never less than the recipe's own.
function contextBaseMultiplier(context){const base=recipeBaseMultiplier(context.mealId,scaleRefDate(context)),visit=typeof visitMultiplier==='function'?visitMultiplier(context):null;return visit?visit.own?visit.multiplier:Math.max(base,visit.multiplier):base}
function scaleFallbackMultiplier(context){const parent=sideParentFor(context);if(parent){const fixed=parent.sideScaleV1?.[String(context.mealId)];return validRecipeMultiplier(fixed)?fixed:parentScaleFor(context,parent)}return contextBaseMultiplier(context)*leftoverDinners(context)/* v956 (O33): enough for every night that eats it */}
function occurrenceMultiplier(context){
 if(!context)return 1;
 return exactOccurrenceScale(context)??scaleFallbackMultiplier(context);
}
function clearOccurrenceScales(predicate){const next=JSON.parse(JSON.stringify(occurrenceScales));let changed=false;for(const [key,entry] of Object.entries(next.occurrences))if(predicate(entry.context)){delete next.occurrences[key];changed=true}if(changed)writeOccurrenceScales(next)}
function recipeDefaultMultiplier(id){return occurrenceScales.defaults?.[String(id)]||1}
function setViewedRecipeScale(value,{remember=false,linked=false}={}){
 const view=recipeViewer,meal=meals.find(m=>String(m.id)===view?.mealId);if(!view||!meal||!validRecipeMultiplier(value)||scaleStorageInvalid||groceryCheckStorageInvalid)return false;
 const before=JSON.parse(captureState());before.scaleUndo=JSON.parse(JSON.stringify(occurrenceScales));const checks=captureGroceryCheckStates(),next=JSON.parse(JSON.stringify(occurrenceScales));next.defaults??={};
 const targets=[meal,...(linked?directServingRecipes(meal,view.context):[])];
 if(!view.context&&!remember){for(const tab of view.tabCache.values())if(!tab.context&&targets.some(m=>String(m.id)===tab.mealId))tab.previewScale=value;view.previewScale=value;renderRecipeViewer();return true}
 // Freeze only already scheduled occurrences before changing a future default.
 if(remember)for(const plan of mealPlans)for(const entry of getDisplayedWeekdayMealsForPlan(plan))if(targets.some(m=>String(m.id)===String(entry.meal.id))){const context=cookingContext(plan.id,entry.day,entry.cat,entry.meal,entry.linkedTo),key=scaleOccurrenceKey(context);next.occurrences[key]={context,multiplier:occurrenceMultiplier(context)}}
 for(const plan of mealPlans)if(remember&&plan.pendingNextWeekV1){const source=previewMealPlanAdvance(null,null,plan.id);for(const entry of source.entries)if(targets.some(m=>String(m.id)===String(entry.meal.id))&&Object.values(plan.pendingNextWeekV1.choices||{}).some(choice=>choice.mealId===String(entry.meal.id))){const context=pendingContext(source.plan,entry);next.occurrences[scaleOccurrenceKey(context)]={context,multiplier:occurrenceMultiplier(context)}}}
 for(const target of targets){
  if(remember)next.defaults[String(target.id)]=value;
  if(view.context){let context;if(target===meal)context={...view.context};else{context=linkedRecipeContext({context:view.context,mealId:String(meal.id)},target)||cookingContext(view.context.planId,view.context.day,target.cat,target,meal.id);if(view.context.scaleDate)context.scaleDate=view.context.scaleDate}
   context.scaleGroupId=groupIdentity(context.cat,true)||context.cat;next.occurrences[scaleOccurrenceKey(context)]={context,multiplier:value};
   const legacy=cookingOccurrenceKey(context);if(!context.scaleDate&&next.occurrences[legacy]?.context.cat===context.cat)delete next.occurrences[legacy];
  }
 }
 if(!writeOccurrenceScales(next))return false;snapshot(JSON.stringify(before));if(!view.context){view.previewScale=value;for(const tab of view.tabCache.values())if(!tab.context&&targets.some(m=>String(m.id)===tab.mealId))tab.previewScale=value;}
 preserveGroceryCheckStates(checks);saveGroceryOccurrenceChecks();view.contentChanged=true;renderRecipeViewer();return true;
}

/* v826 (S187/S188): every Scale window saves through here (one Undo). weekOnly with a meal: that one meal; weekOnly without a meal: the recipe
   until the week rolls over; off: remembered for every later scheduling (meals already planned keep their size). For a side (parent given):
   follow = scale to the main recipe; weekOnly with a meal = that one side; off = a fixed size saved with this main recipe. */
function applyRecipeScale({meal,value,weekOnly=true,context=null,parent=null,follow=false}){
 if(!meal||scaleStorageInvalid||groceryCheckStorageInvalid)return false;if(!follow&&!validRecipeMultiplier(value))return false;
 const id=String(meal.id),before=JSON.parse(captureState());before.scaleUndo=JSON.parse(JSON.stringify(occurrenceScales));const checks=captureGroceryCheckStates(),next=JSON.parse(JSON.stringify(occurrenceScales));next.defaults??={};
 const keyed=c=>({...c,scaleGroupId:c.scaleGroupId||groupIdentity(c.cat,true)||c.cat}),drop=c=>{const s=keyed(c);delete next.occurrences[scaleOccurrenceKey(s)];const legacy=cookingOccurrenceKey(s);if(!s.scaleDate&&next.occurrences[legacy]?.context.cat===s.cat)delete next.occurrences[legacy]},put=(c,v)=>{drop(c);const s=keyed(c);next.occurrences[scaleOccurrenceKey(s)]={context:s,multiplier:v}};
 let side=null;const dinners=parent?1:leftoverDinners(context),usual=dinners>1&&validRecipeMultiplier(value)&&Math.abs(value-scaleFallbackMultiplier(context))<1e-9;/* v956 (O33): the size leftovers ask for is not saved as a fixed one, so it follows the nights */
 if(parent){side={...(parent.sideScaleV1||{})};if(follow){delete side[id];if(context)drop(context)}else if(weekOnly&&context)put(context,value);else{side[id]=value;if(context)drop(context)}}
 else if(weekOnly){if(context&&usual)drop(context);else if(context)put(context,value);else{next.weekly={...(next.weekly||{})};if(value===recipeDefaultMultiplier(id))delete next.weekly[id];else next.weekly[id]={multiplier:value,until:scaleWeekEnd()}}}
 else{
  const own=value/dinners,same=own===recipeDefaultMultiplier(id)&&!next.weekly?.[id],freeze=c=>{if(!same&&!sideParentFor(c)&&exactOccurrenceScale(c)==null)put(c,occurrenceMultiplier(c))};/* the same remembered size changes nothing else */
  for(const plan of mealPlans)for(const entry of getDisplayedWeekdayMealsForPlan(plan))if(String(entry.meal.id)===id)freeze(cookingContext(plan.id,entry.day,entry.cat,entry.meal,entry.linkedTo));
  for(const plan of mealPlans)if(plan.pendingNextWeekV1){const source=previewMealPlanAdvance(null,null,plan.id);for(const entry of source.entries)if(String(entry.meal.id)===id&&Object.values(plan.pendingNextWeekV1.choices||{}).some(choice=>choice.mealId===id))freeze(pendingContext(source.plan,entry))}
  if(own===1)delete next.defaults[id];else next.defaults[id]=own;if(next.weekly)delete next.weekly[id];if(context){if(dinners>1)drop(context);else put(context,value)}
 }
 if(next.weekly){const ref=mealPlans.map(p=>scaleRefDate({planId:p.id})).sort()[0]||scaleRefDate(null);for(const [k,w]of Object.entries(next.weekly))if(String(w.until)<ref)delete next.weekly[k];if(!Object.keys(next.weekly).length)delete next.weekly}
 if(!Object.keys(next.defaults).length&&occurrenceScales.defaults===undefined)delete next.defaults;
 const sideChanged=!!side&&JSON.stringify(side)!==JSON.stringify(parent.sideScaleV1||{});
 if(!sideChanged&&JSON.stringify(next)===JSON.stringify(occurrenceScales))return true;
 if(!writeOccurrenceScales(next))return false;
 if(sideChanged){if(Object.keys(side).length)parent.sideScaleV1=side;else delete parent.sideScaleV1}
 snapshot(JSON.stringify(before));if(sideChanged)persist();preserveGroceryCheckStates(checks);saveGroceryOccurrenceChecks();return true;
}

const recipeFractionValues={'¼':.25,'½':.5,'¾':.75,'⅓':1/3,'⅔':2/3,'⅛':.125,'⅜':.375,'⅝':.625,'⅞':.875};
const recipeAllFractionValues={...recipeFractionValues,'⅐':1/7,'⅑':1/9,'⅒':.1,'⅕':.2,'⅖':.4,'⅗':.6,'⅘':.8,'⅙':1/6,'⅚':5/6};
function recipeQuantityNumber(text){
 const clean=String(text).replace(/\u2044/g,'/').replace(/[¼½¾⅓⅔⅛⅜⅝⅞⅐⅑⅒⅕⅖⅗⅘⅙⅚]/g,c=>' '+Object.entries(recipeAllFractionValues).find(([k])=>k===c)[1]).trim();
 const parts=clean.split(/\s+/);let sum=0;for(const part of parts){if(part.includes('/')){const [n,d]=part.split('/').map(Number);if(!Number.isFinite(n)||!Number.isFinite(d)||d===0)return null;sum+=n/d}else{if(!/^\d*(?:\.\d+)?$/.test(part)&&!/^\d+$/.test(part))return null;sum+=Number(part)}}return Number.isFinite(sum)?sum:null;
}
function formatRecipeQuantity(value){
 const rounded=Math.round(value*1e6)/1e6,whole=Math.floor(value+1e-9),fraction=value-whole;
 if(Math.abs(fraction)<1e-8)return String(whole);
 for(const [glyph,amount] of Object.entries(recipeFractionValues))if(Math.abs(fraction-amount)<1e-8)return (whole?String(whole):'')+glyph;
 for(const d of [16]){const n=Math.round(fraction*d);if(n&&Math.abs(fraction-n/d)<1e-8)return (whole?whole+' ':'')+n+'/'+d}
 return String(rounded);
}
function parseRecipeQuantity(line){
 const number='(?:\\d+\\s+\\d+[/⁄]\\d+|\\d+\\s*[¼½¾⅓⅔⅛⅜⅝⅞⅐⅑⅒⅕⅖⅗⅘⅙⅚]|\\d+[/⁄]\\d+|\\d*\\.\\d+|\\d+|[¼½¾⅓⅔⅛⅜⅝⅞⅐⅑⅒⅕⅖⅗⅘⅙⅚])';
 const match=String(line).match(new RegExp('^(\\s*)('+number+')(?:\\s*(?:[-–—]|to)\\s*('+number+'))?\\s+(.+)$','i'));if(!match)return null;
 const lo=recipeQuantityNumber(match[2]),hi=match[3]?recipeQuantityNumber(match[3]):lo,rest=match[4];
 if(lo===null||hi===null||hi<lo||/^(?:[x×/]|\d)/i.test(rest)||/(?:\b(?:and|or|plus)\b|\+)\s*\d/.test(rest))return null;
 return {lo,hi,rest,leading:match[1]};
}
function friendlyScaledAmount(value,rest,single){
 const m=String(rest).match(/^(tsp|teaspoons?|tbsp|tablespoons?|cups?)\b(\.?)(.*)$/i);if(!m)return null;
 const unit=/^t(?:sp|easp)/i.test(m[1])?'tsp':/^t(?:bsp|able)/i.test(m[1])?'tbsp':'cup',tail=m[3],gentle=/\b(salt|baking\s+(?:powder|soda)|yeast|cayenne|nutmeg|cloves?)\b/i.test(tail);
 const nearest=(x,steps)=>steps.reduce((best,s)=>Math.abs(s-x)<Math.abs(best-x)-1e-9?s:best,steps[0]);
 const quarter=x=>Math.max(1/8,Math.round(x*4)/4),eighth=x=>Math.max(1/8,Math.round(x*8)/8);
 let v=value,u=unit;
 if(u==='tsp'){if(v>=3){v=v/3;u='tbsp'}else v=gentle?eighth(v):quarter(v)}
 if(u==='tbsp'){v=Math.round(v*2)/2||.5;if(v>=4&&v%4===0){v=v/16;u='cup'}else if(v>=3&&unit==='tsp'){v=Math.round(v*2)/2}}
 if(u==='cup'&&unit==='cup'){const whole=Math.floor(v),frac=v-whole;v=whole+nearest(frac,[0,.25,1/3,.5,2/3,.75,1]);if(v<.125)v=.125}
 const name=u==='cup'?(v>1?'cups':'cup'):u;return {value:v,text:name+m[2]+tail};
}
/* S275: '1 bag rolls' three times reads '3 bags rolls'; halved, '2 cans' reads '1 can'. Only a container or count word right after the amount (or after its size in brackets). */
const recipeCountWord=/^((?:\([^()]*\)\s*)?)(bag|can|jar|box|package|packet|pkg|bottle|carton|container|tub|tube|bunch|head|slice|stick|stalk|clove|piece|sprig|loaf)(e?s)?(?=\s|$|,)/i,recipeLoaves=/^((?:\([^()]*\)\s*)?)loaves(?=\s|$|,)/i;
function recipeCountText(rest,amount){
 return String(rest).replace(recipeLoaves,'$1loafs').replace(recipeCountWord,(all,size,word,plural)=>amount>1===!!plural?all:size+(plural?word:word+(/(?:x|ch)$/i.test(word)?'es':'s'))).replace(/^((?:\([^()]*\)\s*)?)loafs\b/i,'$1loaves');
}
/* v984: recipe sites write a package size without brackets ('1 8 oz pkg mushrooms', '8 4 oz each chicken thighs') or leave a dash behind ('9- oz slaw mix'). Shown as '1 (8 oz) pkg mushrooms' and '9 oz slaw mix'; the saved recipe is never changed. */
const recipeLooseSize=/^(\s*(?:\d+[¼½¾⅓⅔⅛⅜⅝⅞]?|[¼½¾⅓⅔⅛⅜⅝⅞]))\s+(\d+(?:\.\d+)?(?:\s+|-)?(?:oz|ounces?|lbs?|pounds?|g|grams?|kg|ml)\b\.?(?:\s+each\b)?)\s+(?=[a-z])/i;
function ingredientSizeText(line){return String(line).replace(/^(\s*\d+)\s+(?:(?:and|&|\+)\s*)?(?=[¼½¾⅓⅔⅛⅜⅝⅞](?:\s|$))/i,'$1').replace(/^(\s*(?:\d+[¼½¾⅓⅔⅛⅜⅝⅞]?|[¼½¾⅓⅔⅛⅜⅝⅞]|\d*\.\d+|\d+\s+\d+\/\d+|\d+\/\d+)(?:\s*[-–—]\s*[\d¼½¾⅓⅔⅛⅜⅝⅞.\/]+)?)(?=(?:oz|ounces?|lbs?|pounds?|g|grams?|kg|ml|cups?|tbsps?|tsps?)\b(?!\s*\/))/i,'$1 ')/* S282: '13g salt' and '1 and ½ cups zucchini' scale like '13 g salt' and '1½ cups zucchini'; '1 ½ lb beef' doubled is 3 lb, not '2 ½ lb' */.replace(/^(\s*[\d¼½¾⅓⅔⅛⅜⅝⅞.]+)\s*[-–]\s+(?=(?:oz|ounces?|lbs?|pounds?|g|grams?|kg|ml|cups?|tbsps?|tablespoons?|tsps?|teaspoons?)\b)/i,'$1 ').replace(recipeLooseSize,'$1 ($2) ')}
function scaleRecipeIngredient(line,multiplier){
 if(multiplier===1||syncIngredientHeading(line))return String(line);
 {const sized=ingredientSizeText(line);if(sized!==String(line)){const scaled=scaleRecipeIngredient(sized,multiplier);return recipeLooseSize.test(line)?scaled.replace(/^(\s*\S+(?:\s\d+\/\d+)?) \(([^()]*)\)/,'$1 $2'):scaled}}/* v984: the count is scaled, not the size; the brackets come back when it is shown */
 /* v802 (S142): '2 tsp Maggi or ½ tsp MSG' scales both amounts */
 const alt=String(line).match(/^(.+?)(\s+or\s+)((?:\d+\s+\d+\/\d+|\d+\/\d+|\d*\.?\d+[¼½¾⅓⅔⅛⅜⅝⅞]?|[¼½¾⅓⅔⅛⅜⅝⅞])(?:\s*(?:[-–—]|to)\s*[\d¼½¾⅓⅔⅛⅜⅝⅞\/.]+)?\s+(?:tsp|teaspoons?|tbsp|tablespoons?|cups?|oz|ounces?|g|grams?|ml|lbs?|pounds?)\b.*)$/i);
 if(alt&&parseRecipeQuantity(alt[1]))return scaleRecipeIngredient(alt[1],multiplier)+alt[2]+scaleRecipeIngredient(alt[3],multiplier);
 const quantity=parseRecipeQuantity(line);if(!quantity||!Number.isFinite(quantity.lo*multiplier)||!Number.isFinite(quantity.hi*multiplier))return String(line);
 if(quantity.hi===quantity.lo){const friendly=friendlyScaledAmount(quantity.lo*multiplier,quantity.rest);if(friendly)return quantity.leading+formatRecipeQuantity(friendly.value)+' '+friendly.text}
 return quantity.leading+formatRecipeQuantity(quantity.lo*multiplier)+(quantity.hi!==quantity.lo?'–'+formatRecipeQuantity(quantity.hi*multiplier):'')+' '+recipeCountText(quantity.rest,quantity.hi*multiplier);
}
// Display only: decimal amounts read as fractions ("1.5 tsp" -> "1½ tsp"); saved recipe text is never changed.
function ingredientDisplayText(line,multiplier=1){line=ingredientSizeText(multiplier!==1?scaleSecondAmount(line,scaleRecipeIngredient(line,multiplier),multiplier):line);if(multiplier!==1)return line;if(!/^\s*\d*\.\d/.test(String(line))||syncIngredientHeading(line))return String(line);const q=parseRecipeQuantity(line);if(!q)return String(line);return q.leading+formatRecipeQuantity(q.lo)+(q.hi!==q.lo?'–'+formatRecipeQuantity(q.hi):'')+' '+q.rest}
/* S282: amounts shown in the other units (recipe view only; the saved recipe and the Shopping List never change). Weight to weight and
   volume to volume are exact. Cups to grams needs the ingredient's own weight: grams in one US cup, from King Arthur Baking's ingredient
   weight chart (water and milk by their real weight). The whole name has to match, so 'sugar snap peas' is never sugar; anything
   not listed keeps its cups, or turns from grams into ounces. */
const ingredientCupGrams=new Map(Object.entries({
 120:'flour|all purpose flour|plain flour|ap flour|bread flour|strong flour|unbleached all purpose|cake flour',113:'whole wheat flour|wholemeal flour|self rising flour|self raising flour|tapioca flour|tapioca starch|powdered sugar|icing sugar|confectioners sugar|confectioner sugar|grated cheddar|grated cheddar cheese|grated mozzarella|grated mozzarella cheese|grated monterey jack|grated monterey jack cheese|grated swiss cheese|chopped walnuts|walnuts chopped|chopped pecans|pecans chopped|crumbled feta|crumbled feta cheese',
 106:'pastry flour',96:'almond flour',128:'coconut flour',92:'oat flour',112:'cornstarch|corn starch|breadcrumbs|bread crumbs|dry breadcrumbs|dried breadcrumbs',152:'potato starch',84:'cocoa|cocoa powder',50:'panko|panko breadcrumbs|panko bread crumbs',
 198:'sugar|granulated sugar|white sugar|caster sugar|superfine sugar|cane sugar|oil|olive oil|vegetable oil|canola oil|avocado oil|neutral oil|sunflower oil|extra virgin olive oil|rice|white rice|jasmine rice|basmati rice|long grain rice|long grain white rice',
 213:'brown sugar|light brown sugar|dark brown sugar',154:'coconut sugar',227:'butter|cream cheese|sour cream|yogurt|yoghurt|greek yogurt|greek yoghurt|ricotta|ricotta cheese|heavy cream|whipping cream|heavy whipping cream|half and half',226:'mayonnaise|cottage cheese',
 184:'shortening|vegetable shortening',336:'honey',312:'maple syrup|corn syrup',340:'molasses',270:'peanut butter',89:'oats|rolled oats|old fashioned oats|quick oats|quick cooking oats',170:'chocolate chips|semisweet chocolate chips|dark chocolate chips',149:'raisins',100:'grated parmesan|grated parmesan cheese|grated parmigiano reggiano',237:'water',242:'milk|whole milk|buttermilk'
}).flatMap(([grams,names])=>names.split('|').map(name=>[name,Number(grams)])));
const ingredientUnitWords={g:['g',1],kg:['g',1000],oz:['g',28.35],lb:['g',453.6],tsp:['tbsp',1/3],tbsp:['tbsp',1],cup:['tbsp',16],floz:['tbsp',2],quart:['tbsp',64],ml:['tbsp',1/14.787],l:['tbsp',1000/14.787]};
const ingredientUnitPattern='(fl\\.?\\s*oz|fluid\\s+ounces?|cups?|tbsps?|tablespoons?|tsps?|teaspoons?|quarts?|grams?|kg|kilograms?|kilos?|g|ounces?|oz|pounds?|lbs?|ml|milliliters?|millilitres?|liters?|litres?|l)\\b\\.?',ingredientAmountPattern='((?:\\d+\\s+\\d+\\/\\d+|\\d+\\/\\d+|\\d+[¼½¾⅓⅔⅛⅜⅝⅞]|\\d*\\.\\d+|\\d+|[¼½¾⅓⅔⅛⅜⅝⅞]))';
function ingredientUnitKey(word){const w=String(word).toLowerCase().replace(/\.$/,'');return /^fl/.test(w)?'floz':/^c/.test(w)?'cup':/^(tb|table)/.test(w)?'tbsp':/^t/.test(w)?'tsp':/^q/.test(w)?'quart':/^k/.test(w)?'kg':/^g/.test(w)?'g':/^o/.test(w)?'oz':/^(p|lb)/.test(w)?'lb':/^m/.test(w)?'ml':'l'}
const ingredientUnitIsMetric=key=>['g','kg','ml','l'].includes(key);
/* 'unsalted butter, melted' and 'packed brown sugar (light)' are looked up as 'butter' and 'brown sugar' */
function ingredientWeightName(text){
 let t=String(text).normalize('NFKC').toLowerCase().replace(/\([^()]*(?:\([^()]*\)[^()]*)*\)?/g,' ').replace(/\*/g,' ').split(/[,;]|\s[-–]\s|\s+(?:or|plus|for|at|to|see)\s/)[0].replace(/[’']s?\b/g,'').replace(/-/g,' ').replace(/\bshredded\b/g,'grated').replace(/\s+/g,' ').trim();
 let prev;do{prev=t;t=t.replace(/^(?:of|unsalted|salted|sweet|cold|warm|hot|cool|lukewarm|boiling|ice|iced|tap|filtered|room temperature|fresh|freshly|finely|roughly|coarsely|packed|firmly|lightly|loosely|heaping|sifted|sieved|melted|softened|soft|organic|natural|raw|uncooked|dry|unsweetened|dutch process|unbleached|full fat|low fat|2%|plain(?= (?:greek )?yog)|creamy|smooth|crunchy|light(?= (?:olive|coconut) )|sharp|mild|extra sharp|low moisture|part skim|(?:medium|high) protein|white(?= (?:all purpose|bread) ))\s+(?=\S)/,'').replace(/\s+(?:melted|softened|divided|packed|sifted|grated|cooled|chilled|cubed|diced|uncooked|rinsed|drained|optional)$/,(all)=>/grated/.test(all)?all:'')}while(t!==prev);
 return t.replace(/^(.+?) (grated|crumbled)$/,'$2 $1');
}
function ingredientCupWeight(name){const key=ingredientWeightName(name);return ingredientCupGrams.get(key)||(/^all purpose$/.test(key)?120:null)}
const ingredientIsLiquid=name=>[name,ingredientCupWeight(name)?name:String(name).replace(/^[\w-]+ or /i,'')/* chicken or vegetable broth */].some(n=>/(?:^|\s)(?:water|milk|buttermilk|broth|stock|juice|vinegar|wine|beer|cider|sherry|mirin|sake|coffee|espresso|cream|half and half|oil|syrup|honey|sauce|aminos|marinade|brine|soda|kombucha)$/.test(ingredientWeightName(n).replace(/\s*\/.*$/,''))&&!/\b(?:(?:sour|ice|shaving) cream|(?:baking|washing) soda)$/.test(ingredientWeightName(n)));
const roundUnit=(value,step)=>Math.max(step,Math.round(value/step)*step),closeUnit=(value,steps)=>steps.find(s=>Math.abs(roundUnit(value,s)-value)<=value*.03)||steps.at(-1);
/* Cups and spoons a kitchen has: a plain cup measure when it is within 3%, otherwise the one below plus tablespoons */
function cupsAndSpoons(tbsp){
 const f=formatRecipeQuantity;if(!(tbsp>=1/24))return null;
 if(tbsp<.96)return f(roundUnit(tbsp*3,closeUnit(tbsp*3,tbsp*3<1?[.5,.25,.125]:[.5,.25])))+' tsp';
 if(tbsp<3.9){const half=roundUnit(tbsp,.5);if(Math.abs(half-tbsp)<=tbsp*.04)return f(half)+' tbsp';const tsp=Math.round(tbsp*3),whole=Math.floor(tsp/3);return tsp%3?whole+' tbsp + '+tsp%3+' tsp':whole+' tbsp'}
 const cups=tbsp/16,marks=[];for(let w=Math.floor(cups);w<=Math.floor(cups)+1;w++)for(const part of [0,.25,1/3,.5,2/3,.75])if(w+part)marks.push(w+part);
 const best=marks.reduce((a,b)=>Math.abs(b-cups)<Math.abs(a-cups)?b:a),name=v=>f(v)+(v>1?' cups':' cup');if(Math.abs(best-cups)<=cups*.03)return name(best);
 const below=Math.max(...marks.filter(m=>m<=cups)),rest=roundUnit((cups-below)*16,cups<1?.5:1);return name(below)+' + '+f(rest)+' tbsp';
}
function ouncesAndPounds(grams){
 const oz=grams/28.35,f=formatRecipeQuantity;if(oz<15.75)return f(roundUnit(oz,closeUnit(oz,oz<4?[.5,.25,.125]:[1,.5,.25])))+' oz';
 const lb=oz/16,near=roundUnit(lb,.25);if(Math.abs(near-lb)<=lb*.02)return f(near)+' lb';let whole=Math.floor(lb),rest=Math.round(oz-whole*16);if(rest===16){whole++;rest=0}return whole+' lb'+(rest?' '+rest+' oz':'');
}
const metricAmount=(value,small,big)=>value>=1000?Math.round(value/50)/20+' '+big:(value<20?Math.max(1,Math.round(value)):Math.round(value/5)*5)+' '+small;
function unitAmount(amount,key,name,mode){
 const [kind,size]=ingredientUnitWords[key],value=amount*size,cup=ingredientCupWeight(name);
 if(mode==='us'){
  if(kind==='tbsp')return cupsAndSpoons(value);
  return cup?cupsAndSpoons(value/cup*16):value<28?null:ouncesAndPounds(value);/* a few grams of something not listed stays in grams */
 }
 if(kind==='g')return key==='oz'&&/(?:^|\s)(?:water|milk|broth|stock|juice|wine|beer|coffee|cider|soda|syrup|vodka|gin|rum|tequila|bourbon|whiskey|whisky|liqueur|brandy|vermouth|champagne|tequila blanco|cointreau|grenadine|triple sec)$/.test(ingredientWeightName(name))?metricAmount(value/28.35*29.57,'ml','L'):metricAmount(value,'g','kg');
 if(cup&&/(?:honey|syrup)$/.test(ingredientWeightName(name)))return metricAmount(value/16*cup,'g','kg');
 if(ingredientIsLiquid(name)||key==='floz'||key==='quart')return metricAmount(value*14.787,'ml','L');
 return cup?metricAmount(value/16*cup,'g','kg'):null;
}
/* The same amount given twice: '1 cup (200 g) sugar', '125 g or 1 cup flour', 'sugar (½ cup)', 'flour, about 2 cups'. [1] what comes before it, [2] number, [3] unit */
function ingredientSecondAmount(name){
 const amount='(?:(?:about|approx\\.?|approximately|around|~|a|scant|heaping)\\s*)*'+ingredientAmountPattern+'\\s*(?:(?:scant|generous|heaping|packed|full)\\s+)?'+ingredientUnitPattern+'(?:\\s*(?:scant|heaping|packed))?';
 return name.match(new RegExp('^(\\(+\\s*)'+amount+'\\s*\\)+\\s*','i'))||name.match(new RegExp('^(or\\s+|/\\s*)'+amount+'\\s+','i'))||name.match(new RegExp('\\s*(\\(+\\s*)'+amount+'\\s*\\)+','i'))||name.match(new RegExp(',\\s*(about\\s+)'+amount+'\\s*$','i'));
}
/* Only when the two really are the same amount: '2 lb chicken (8 oz)' names a piece, not the whole */
function sameIngredientAmount(first,firstUnit,second,secondUnit){
 const [kindA,sizeA]=ingredientUnitWords[firstUnit],[kindB,sizeB]=ingredientUnitWords[secondUnit],a=first*sizeA,b=second*sizeB;if(!(a>0&&b>0))return false;
 if(kindA===kindB)return Math.abs(a-b)<=a*.15;const perCup=(kindA==='g'?a:b)/((kindA==='g'?b:a)/16);return perCup>=15&&perCup<=400;
}
/* S286: '1 cup (200g) sugar' doubled reads '2 cups (400 g) sugar', and '½ cup (1 stick) butter' reads '1 cup (2 sticks) butter'. A package size ('2 (8 oz) pkgs') has no
   unit of its own in front, so it never changes. For showing a line; the Shopping List's own rows leave brackets out. */
function scaleSecondAmount(line,scaled,multiplier){
 if(multiplier===1||syncIngredientHeading(line))return scaled;
 const base=ingredientSizeText(line),q=parseRecipeQuantity(base),m=q?.rest.match(new RegExp('^'+ingredientUnitPattern+'\\s*(.+)$','i'));if(!m)return scaled;
 const key=ingredientUnitKey(m[1]),swap=(piece,number,text)=>{const at=scaled.indexOf(piece);if(at<0)return scaled;const from=scaled.indexOf(number,at);return from<0?scaled:scaled.slice(0,from)+text+scaled.slice(from+number.length)};
 const stick=m[2].match(new RegExp('\\((?:about\\s+)?('+ingredientAmountPattern.slice(1,-1)+'\\s*sticks?)\\)','i'));
 if(stick){const n=recipeQuantityNumber(stick[1].replace(/\s*sticks?$/i,''));if(n&&(sameIngredientAmount(q.lo,key,n*8,'tbsp')&&ingredientUnitWords[key][0]==='tbsp'||ingredientUnitWords[key][0]==='g'&&sameIngredientAmount(q.lo,key,n*113,'g')))scaled=swap(stick[0],stick[1],formatRecipeQuantity(n*multiplier)+(n*multiplier>1?' sticks':' stick'))}
 const said=ingredientSecondAmount(m[2]);if(!said||/^or/i.test(said[1]))return scaled;/* 'or 1 cup' is scaled with the line */
 const value=recipeQuantityNumber(said[2]),unit=ingredientUnitKey(said[3]);if(![q.lo,q.hi].some(amount=>sameIngredientAmount(amount,key,value,unit)))return scaled;
 const next=value*multiplier,friendly=friendlyScaledAmount(next,said[3]),from=said[0].indexOf(said[2],said[0].indexOf(said[1])+said[1].length),number=said[0].slice(from,said[0].indexOf(said[3],from)+said[3].length);
 return swap(said[0].trim(),number,friendly?formatRecipeQuantity(friendly.value)+' '+friendly.text:(['g','ml'].includes(unit)&&next>=20?String(Math.round(next)):formatRecipeQuantity(next))+' '+said[3]);
}
/* {amount,name,was} when the line can be shown in cups/ounces ('us') or grams/ml ('metric', or 'cups': only what the recipe gives in cups and spoons); null leaves it as written. Scaled first, rounded once. */
function ingredientUnitText(line,multiplier,mode){
 const cupsOnly=mode==='cups';if(cupsOnly)mode='metric';if(!['us','metric'].includes(mode)||syncIngredientHeading(line))return null;
 const base=ingredientSizeText(line),q=parseRecipeQuantity(base)||parseRecipeQuantity(base.replace(/([+/]|\b(?:and|or|plus)\b)\s*(?=\d)/g,'$1 @'));if(!q)return null;
 const m=q.rest.match(new RegExp('^'+ingredientUnitPattern+'\\s*(.+)$','i'));if(!m)return null;
 const key=ingredientUnitKey(m[1]);if(ingredientUnitIsMetric(key)===(mode==='metric')||cupsOnly&&!['cup','tbsp','tsp'].includes(key))return null;
 if(mode==='metric'&&ingredientUnitWords[key][0]==='tbsp'&&q.lo*multiplier*ingredientUnitWords[key][1]<.334)return null;/* a teaspoon or less stays a spoon: kitchen scales miss a few grams (S295) */
 const name=m[2].replace(/@/g,'').replace(/^of\s+/i,'').replace(/\(\s*[\d¼½¾⅓⅔ ./]+sticks?\)\s*/i,'');const own=ingredientDisplayText(base,multiplier).match(new RegExp('^\\s*([\\d¼½¾⅓⅔⅛⅜⅝⅞/.\\s–—-]+?(?:to\\s*[\\d¼½¾⅓⅔⅛⅜⅝⅞/.\\s]+)?'+ingredientUnitPattern+')','i'));
 const was=own?own[1].replace(/\s+/g,' ').replace(/\.$/,''):formatRecipeQuantity(q.lo*multiplier)+(q.hi!==q.lo?'–'+formatRecipeQuantity(q.hi*multiplier):'')+' '+m[1];
 /* The recipe may already give the other amount: '1 cup (200 g) sugar', '125 g or 1 cup flour', 'sugar (½ cup)', 'flour, about 2 cups' */
 const said=q.lo===q.hi&&ingredientSecondAmount(name);
 if(said){
  const value=recipeQuantityNumber(said[2]),other=ingredientUnitKey(said[3]),[kindB,sizeB]=ingredientUnitWords[other];
  if(value>0&&ingredientUnitIsMetric(other)===(mode==='metric')){
   const b=value*sizeB,fits=sameIngredientAmount(q.lo,key,value,other),rest=name.replace(said[0],said.index?' ':'').replace(/\s+([,;)])/g,'$1').replace(/^of\s+/i,'').replace(/\s{2,}/g,' ').trim()+(name.split('(').length===name.split(')').length&&said[0].split('(').length<said[0].split(')').length?')':'');
   if(fits&&rest){const text=mode==='us'?kindB==='tbsp'?cupsAndSpoons(b*multiplier):ouncesAndPounds(b*multiplier):kindB==='g'?metricAmount(b*multiplier,'g','kg'):metricAmount(b*multiplier*14.787,'ml','L');if(text)return {amount:text,name:rest,was}}
  }
 }
 if(/^(?:\(|\/|[-–+]|(?:or|and|plus)\b)/i.test(name)||new RegExp('^'+ingredientAmountPattern+'\\s*'+ingredientUnitPattern,'i').test(name)||/(?:\b(?:and|or|plus)\b|[+/&])\s*(?:about\s+)?[\d¼½¾⅓⅔⅛⅜⅝⅞]/i.test(name.replace(/\([^()]*\)/g,'')))return null;/* a second amount in the line: left as written */
 const lo=unitAmount(q.lo*multiplier,key,name,mode),hi=q.hi===q.lo?lo:unitAmount(q.hi*multiplier,key,name,mode);if(!lo||!hi)return null;
 const loUnit=lo.match(/^(\S+) (\D+)$/),hiUnit=hi.match(/^(\S+) (\D+)$/);
 return {amount:lo===hi?lo:loUnit&&hiUnit&&loUnit[2].replace(/s$/,'')===hiUnit[2].replace(/s$/,'')?loUnit[1]+'–'+hi:lo+' to '+hi,name,was};
}
function recipeUnitsMode(meal){return ['us','metric','cups'].includes(meal?.amountUnitsV1)?meal.amountUnitsV1:''}
function setRecipeUnitsMode(meal,mode,sameStep=false){if(!sameStep)snapshot();if(mode)meal.amountUnitsV1=mode;else delete meal.amountUnitsV1;persist()}
function fillIngredientText(el,line,multiplier,meal){
 const units=ingredientUnitText(line,multiplier,recipeUnitsMode(meal));if(!units){el.textContent=ingredientDisplayText(line,multiplier);return}
 const was=document.createElement('span');was.className='ingredient-as-written';was.textContent='('+units.was+')';el.replaceChildren(units.amount+' '+units.name+' ',was);
}
const groceryQuantityUnits={cup:'cup',cups:'cup',tbsp:'tbsp',tablespoon:'tbsp',tablespoons:'tbsp',tsp:'tsp',teaspoon:'tsp',teaspoons:'tsp',g:'g',gram:'g',grams:'g',kg:'kg',oz:'oz',ounce:'oz',ounces:'oz',lb:'lb',lbs:'lb',pound:'lb',pounds:'lb',ml:'ml',l:'l',liter:'l',litre:'l',clove:'clove',cloves:'clove',piece:'piece',pieces:'piece',sprig:'sprig',sprigs:'sprig'};
// Batch 2: shopping-list wording only (recipes are never changed; user-edited grocery names win).
// Drops parentheticals and non-shopping phrases; keeps prep words such as minced, frozen, shredded.
/* '1 cup cooked, chopped bacon': before the comma there is an amount and how it is prepared, but no food yet, so nothing may be cut there */
function groceryOnlyDescribes(text){return !text.toLowerCase().replace(/[\d\s\u00bc-\u00be\u2150-\u215e\u2013\/.~-]+/g,' ').replace(/\b(?:cups?|c|tbsps?|tablespoons?|tsps?|teaspoons?|lbs?|pounds?|oz|ounces?|g|grams?|kg|ml|l|to|or|and|about|of|a|an|heaping|small|medium|large|extra|thick|thin|whole|raw|ripe|dry|dried|fresh|freshly|frozen|cooked|uncooked|precooked|pre|finely|roughly|thinly|coarsely|lightly|very|cut|chopped|diced|minced|sliced|grated|shredded|crushed|peeled|trimmed|halved|quartered|cubed|torn|julienned|mashed|melted|softened|beaten|drained|rinsed|thawed|cored|seeded|deveined|toasted|roasted|boneless|skinless|bone in|skin on|lean)\b/g,' ').replace(/\./g,' ').trim()}
function groceryShoppingText(line){
 const original=String(line??'');
 let t=original.replace(/\*+/g,''),prevT;do{prevT=t;t=t.replace(/\s*\([^()]*\)/g,'').replace(/\s*\[[^\[\]]*\]/g,'')}while(t!==prevT);
 t=t.replace(/(?:\s*[,;]|\s+-)?\s*\b(?:see\s+(?:the\s+)?(?:recipe\s+)?notes?(?:\s+below)?|divided|to\s+taste|(?:for|as)\s+(?:a\s+|the\s+)?garnish(?:ing)?|(?:for|to)\s+serv(?:e|ing)|as\s+needed|plus\s+(?:more|extra)(?:\s+(?:for|to|as)\s+[a-z ]+)?)\b\.?/gi,'');
 t=t.replace(/\s*,(?:\s*,)+/g,',').replace(/^[\s,;:-]+|[\s,;:-]+$/g,'').replace(/\s{2,}/g,' ').trim();
 if(groceryAutoCleanOn()){const comma=t.indexOf(',');if(comma>0&&!groceryOnlyDescribes(t.slice(0,comma))&&/^(?:(?:finely|roughly|thinly|coarsely|freshly|lightly|very)\s+)?(?:cut|chopped|diced|minced|sliced|grated|shredded|crushed|peeled|trimmed|halved|quartered|cubed|torn|julienned|mashed|melted|softened|beaten|drained|rinsed|thawed|cored|seeded|deveined|patted\s+dry|at\s+room\s+temperature|room\s+temperature)\b/i.test(t.slice(comma+1).trim()))t=t.slice(0,comma).trim()}
 return ingredientSizeText(t||original.trim());
}
const GROCERY_AUTO_CLEAN_KEY='mealRotationAutoCleanGroceryV1';
function groceryAutoCleanOn(){try{return localStorage.getItem(GROCERY_AUTO_CLEAN_KEY)!=='off'}catch(e){return true}}
// Lines that name no ingredient (e.g. "SERVE WITH", "Serve with rice") never go on the grocery list.
function groceryNonIngredientLine(line){
 const t=String(line??'').trim();if(!t)return true;
 if(/^(?:to\s+)?serv(?:e|ing)\s+(?:with|suggestions?|ideas?)\b/i.test(t)||/^(?:optional\s+)?(?:garnish(?:es)?|toppings?)\s*:?$/i.test(t))return true;
 if(groceryAutoCleanOn()&&/^[^\d\u00bc-\u00be\u2150-\u215e]{1,40}:$/.test(t)&&t.split(/\s+/).length<=5)return true;
 if(syncIngredientHeading(t)||/^for\s+the(?:\s+[a-z&'-]+){1,4}\s*:?$/i.test(t)||/^for\s+(?:serving|garnish(?:ing)?|topping)\s*:?$/i.test(t))return true;/* S395: a recipe's own part heading ('For the topping', 'Sauce') */
 if(/^[A-Z][A-Z&'-]{3,}$/.test(t))return true;/* v623: a one-word all-caps line (SHRIMP) is a section heading */
 return /^[^a-z\d]+$/.test(t)&&/[A-Z]/.test(t)&&/\s|:$/.test(t.trim());
}
function groceryQuantityParts(line){
 const quantity=parseRecipeQuantity(line);if(!quantity)return null;
 const unitMatch=quantity.rest.match(/^([a-z]+)\.?\s+(.+)$/i),unit=unitMatch?groceryQuantityUnits[unitMatch[1].toLowerCase()]||'':'';
 const name=unit?unitMatch[2]:quantity.rest;
 return {...quantity,unit,name,key:'quantity:'+JSON.stringify([unit,(unit?name:recipeCountText(name,1)/* S275: '2 boxes' and '1 box' are one row */).replace(/,\s*remaining\s*$/i,'').normalize('NFKC').toLowerCase().replace(/[a-z]+/g,w=>syncIngredientWords(w).join(' ')).replace(/\s+/g,' ').trim()])};
}
// Optional per-occurrence check states supplement legacy ingredient/quantity keys.
// Membership and recipe ingredients continue to use their existing saved records.
const GROCERY_OCCURRENCE_CHECKS_KEY='mealRotationGroceryOccurrenceChecksV1';
let groceryOccurrenceChecks={version:1,checks:{}},groceryCheckStorageInvalid=false;
function validateGroceryTextOverrides(records){if(!records||typeof records!=='object'||Array.isArray(records)||Object.values(records).some(text=>typeof text==='string'?!text.trim():!text||typeof text.text!=='string'||!text.text.trim()||!Number.isFinite(text.multiplier)||text.multiplier<=0))throw Error('Invalid grocery text overrides')}
function validateManualGroceryItems(items){
 const ids=new Set();if(!Array.isArray(items))throw Error('Invalid additional grocery items');for(const item of items){if(!item||typeof item.id!=='string'||!item.id||ids.has(item.id)||typeof item.text!=='string'||!item.text.trim()||typeof item.checked!=='boolean')throw Error('Invalid additional grocery item');ids.add(item.id)}
}
function validateGroceryOccurrenceChecks(value){
 if(!value||value.version!==1||!value.checks||typeof value.checks!=='object'||Array.isArray(value.checks)||value.quantities!==undefined&&(!value.quantities||typeof value.quantities!=='object'||Array.isArray(value.quantities)))throw Error('Invalid grocery occurrence checks');
 for(const amount of Object.values(value.quantities||{}))if(!amount||!Number.isFinite(amount.lo)||!Number.isFinite(amount.hi)||amount.lo<0||amount.hi<amount.lo)throw Error('Invalid checked grocery quantity');
 for(const [key,checked] of Object.entries(value.checks)){
  let source;try{source=JSON.parse(key)}catch(e){throw Error('Invalid grocery source')}
  if(!Array.isArray(source)||source.length!==3||typeof source[0]!=='string'||typeof source[1]!=='string'||!Number.isSafeInteger(source[2])||source[2]<0||typeof checked!=='boolean')throw Error('Invalid grocery source check');
  let occurrence;try{occurrence=JSON.parse(source[0])}catch(e){throw Error('Invalid grocery occurrence')}
  // Shop-early checks are keyed ['planned',plan,date(,meal)]; the 3-item form came from a short-lived earlier build.
  if(!Array.isArray(occurrence)||!(occurrence[0]==='planned'?[3,4].includes(occurrence.length):[4,5,6].includes(occurrence.length))||occurrence.some(value=>typeof value!=='string'))throw Error('Invalid grocery occurrence');
 }
}
try{const raw=localStorage.getItem(GROCERY_OCCURRENCE_CHECKS_KEY);if(raw){const value=JSON.parse(raw);validateGroceryOccurrenceChecks(value);groceryOccurrenceChecks=value}}catch(e){groceryCheckStorageInvalid=true}
function saveGroceryOccurrenceChecks(){
 if(groceryCheckStorageInvalid)return false;
 try{localStorage.setItem(GROCERY_OCCURRENCE_CHECKS_KEY,JSON.stringify(groceryOccurrenceChecks));return true}catch(e){return false}
}
function groceryOccurrenceIdentity(plan,entry){
 if(typeof entry.sourceOccurrenceIdentity==='string')return entry.sourceOccurrenceIdentity;
 const slot=rotationGroupScheduled(plan,entry.day,entry.cat);
 return JSON.stringify([String(plan.id),entry.day,String(entry.meal.id),(slot||entry.occasional&&!(entry.linkedTo??entry.parentId))?'slot':'linked:'+String(entry.linkedTo??entry.parentId??''),cats.includes(entry.cat)?groupIdentity(entry.cat,true):String(entry.cat||'@day')]);
}
function groceryStoredAmount(source,ledger){
 for(const key of [source.id,...(source.legacyOwner===false?[]:source.legacyIds||[source.legacyId])]){if(ledger.quantities?.[key])return ledger.quantities[key];if(typeof ledger.checks?.[key]==='boolean')return null}return null;
}
function groceryCheckedAmount(source,ledger=groceryOccurrenceChecks,legacy=checkedIngredients){
 const saved=groceryStoredAmount(source,ledger);if(saved&&source.quantity)return {lo:Math.min(saved.lo,source.quantity.lo),hi:Math.min(saved.hi,source.quantity.hi)};
 return source.quantity&&(grocerySourceChecked(source,ledger,legacy)?{lo:source.quantity.lo,hi:source.quantity.hi}:{lo:0,hi:0});
}
function grocerySourceChecked(source,ledger=groceryOccurrenceChecks,legacy=checkedIngredients){
 if(typeof source.segmentChecked==='boolean')return source.segmentChecked;
 const amount=groceryStoredAmount(source,ledger);if(amount&&source.quantity)return amount.lo>=source.quantity.lo-1e-8&&amount.hi>=source.quantity.hi-1e-8;
 const stored=ledger?.checks?.[source.id];
 if(typeof stored==='boolean')return stored;if(source.simpleSideId)return false;if(source.legacyOwner===false)return false;const old=(source.legacyIds||[source.legacyId]).map(key=>ledger.checks[key]).find(value=>typeof value==='boolean');return typeof old==='boolean'?old:legacy.has(source.baseKey)||source.checkKeys.some(key=>legacy.has(key));
}
function captureGroceryCheckStates(includeUpcoming=false){return new Map(getGroceryContributions(true,includeUpcoming?'both':'rotation').map(source=>[source.id,{source,checked:grocerySourceChecked(source),amount:groceryCheckedAmount(source)}]))}
function preserveGroceryCheckStates(states){for(const [id,item] of states){groceryOccurrenceChecks.checks[id]=item.checked;if(item.amount)(groceryOccurrenceChecks.quantities??={})[id]={...item.amount}}}
function groceryItemChecked(key,item){
 if(item.contributions)return item.contributions.every(source=>grocerySourceChecked(source));
 return checkedIngredients.has(key)||(item.checkGroups?.length?item.checkGroups.every(group=>group.some(k=>checkedIngredients.has(k))):!!item.checkKeys?.length&&item.checkKeys.every(k=>checkedIngredients.has(k)));
}
function setGroceryItemChecked(key,item,checked,batch=null){
 if(item.contributions){
  // Materialize legacy states before changing a global key shared with other rows.
  const states=batch?.states||captureGroceryCheckStates(true);if(!batch)preserveGroceryCheckStates(states);
  for(const source of item.contributions){
   groceryOccurrenceChecks.checks[source.id]=checked;
   if(source.quantity){const full=states.get(source.id)?.source,prior=(batch&&full?groceryCheckedAmount(full):states.get(source.id)?.amount)||{lo:0,hi:0},q=source.quantity;
    (groceryOccurrenceChecks.quantities??={})[source.id]=source.segmentChecked===undefined?{lo:checked?q.lo:0,hi:checked?q.hi:0}:{lo:Math.max(0,Math.min(full.quantity.lo,prior.lo+(checked?1:-1)*q.lo)),hi:Math.max(0,Math.min(full.quantity.hi,prior.hi+(checked?1:-1)*q.hi))};
   }
  }
  if(batch)batch.bases.add(item.baseKey);else{const all=[...states.values()].map(item=>item.source).filter(source=>source.baseKey===item.baseKey);
  if(all.every(source=>grocerySourceChecked(source)))checkedIngredients.add(item.baseKey);else checkedIngredients.delete(item.baseKey)}
  if(!checked){checkedIngredients.delete(key);for(const old of item.checkKeys||[])checkedIngredients.delete(old)}
  if(!batch)saveGroceryOccurrenceChecks();return;
 }
 if(checked)checkedIngredients.add(key);else{checkedIngredients.delete(key);for(const old of item.checkKeys||[])checkedIngredients.delete(old)}
}
// Bulk actions share one immutable source universe; only check amounts change during the batch.
function setGroceryItemsChecked(items,checked){
 if(!items.size)return;
 const states=captureGroceryCheckStates(true),byBase=new Map(),batch={states,bases:new Set()};
 preserveGroceryCheckStates(states);
 for(const {source}of states.values()){if(!byBase.has(source.baseKey))byBase.set(source.baseKey,[]);byBase.get(source.baseKey).push(source)}
 for(const [key,item]of items)setGroceryItemChecked(key,item,checked,batch);
 for(const key of batch.bases){if((byBase.get(key)||[]).every(source=>grocerySourceChecked(source)))checkedIngredients.add(key);else checkedIngredients.delete(key)}
 saveGroceryOccurrenceChecks();
}
function reconcileRotatedGroceryChecks(before,affected,restore=null){
 if(hasDependentSideSlots()){coordinateDependentSides(!!restore);saveActiveMealPlan();}
 const reset=new Set(affected.map(item=>{const plan=mealPlans.find(plan=>plan.id===item.planId);return plan?groceryOccurrenceIdentity(plan,{...item,meal:item.meal||{id:item.mealId},linkedTo:item.linkedTo??item.parentId}):''}));
 const restoredLegacy=restore?new Set(restore.checkedIngredients||[]):null;
 const savedLedger=groceryOccurrenceChecks,next={version:1,checks:{},quantities:{}};for(const [id,checked]of Object.entries(savedLedger.checks)){const occurrence=JSON.parse(JSON.parse(id)[0]);if(occurrence.length===6&&occurrence[5]>=cookingLocalDate(new Date())&&meals.some(meal=>String(meal.id)===occurrence[2])&&mealPlans.some(plan=>String(plan.id)===occurrence[0])){next.checks[id]=checked;if(savedLedger.quantities?.[id])next.quantities[id]={...savedLedger.quantities[id]}}}const currentSources=getGroceryContributions(true),visible=new Set(currentSources.map(source=>source.id));
 for(const plan of mealPlans)if(plan.weekSchedule?.linkedGroceryChecks)for(const id of Object.keys(plan.weekSchedule.linkedGroceryChecks)){const occurrence=JSON.parse(JSON.parse(id)[0]);if(affected.some(item=>item.planId===plan.id&&item.day===occurrence[1]&&(item.meal?.linkedMealIds||[]).some(side=>String(side)===occurrence[2]))){delete plan.weekSchedule.linkedGroceryChecks[id];delete plan.weekSchedule.linkedGroceryQuantities?.[id]}}
 for(const [id,item]of before){const source=item.source;if(visible.has(id)||!source?.parentId||[...reset].some(key=>{if(!key)return false;const parts=JSON.parse(key);return parts[0]===String(source.planId)&&parts[1]===source.day&&parts[2]===source.parentId}))continue;const plan=mealPlans.find(p=>p.id===source.planId);if(plan&&getDisplayedWeekdayMealsForPlan(plan).some(entry=>entry.day===source.day&&String(entry.meal.id)===source.parentId)){const state=editableWeekSchedule(plan);state.linkedGroceryChecks={...state.linkedGroceryChecks,[id]:item.checked};if(item.amount)state.linkedGroceryQuantities={...state.linkedGroceryQuantities,[id]:{...item.amount}}}}
 for(const source of currentSources){
  const was=before.get(source.id)||(source.legacyOwner?before.get(source.legacyId):null);
  const incoming=!before.has(source.id)&&typeof savedLedger.checks[source.id]==='boolean';
  if(incoming&&!restore)next.checks[source.id]=savedLedger.checks[source.id];
  else if(restore&&reset.has(source.occurrence))next.checks[source.id]=grocerySourceChecked(source,restore.groceryOccurrenceChecks||{version:1,checks:{}},restoredLegacy);
  else next.checks[source.id]=!reset.has(source.occurrence)&&was?was.checked:false;
  const amount=incoming&&!restore?savedLedger.quantities?.[source.id]:restore&&reset.has(source.occurrence)?restore.groceryOccurrenceChecks?.quantities?.[source.id]:!reset.has(source.occurrence)&&was?.amount;
  if(amount&&source.quantity)next.quantities[source.id]={lo:Math.min(amount.lo,source.quantity.lo),hi:Math.min(amount.hi,source.quantity.hi)};
 }
 groceryOccurrenceChecks=next;saveGroceryOccurrenceChecks();saveActiveMealPlan();
}
function renameGrocerySourceChecks(meal,from,to){
 const oldKey=ingredientKey(compactIngredientFractions(from)),newKey=ingredientKey(compactIngredientFractions(to));
 for(const [id,checked] of Object.entries(groceryOccurrenceChecks.checks)){
  const source=JSON.parse(id),occurrence=JSON.parse(source[0]);
  if(occurrence[2]===String(meal.id)&&source[1]===oldKey){const key=JSON.stringify([source[0],newKey,source[2]]);groceryOccurrenceChecks.checks[key]=checked;const amount=groceryOccurrenceChecks.quantities?.[id];if(amount)(groceryOccurrenceChecks.quantities??={})[key]={...amount}}
 }
}
function uncheckGrocerySourceLines(meal,lines,week=null){/* S477: week = only that week's lines */
 const keys=new Set(lines.map(ingredientKey)),ids=new Set(mealLinkedCopies(meal).map(m=>String(m.id)));
 for(const source of getGroceryContributions(true,week?'both':'rotation'))if(ids.has(String(source.mealId))&&(!week||grocerySourceWeek(source)===week)&&keys.has(ingredientKey(source.original))){groceryOccurrenceChecks.checks[source.id]=false;delete groceryOccurrenceChecks.quantities?.[source.id]}
}

function normalizeRecipeText(value){
 if(value===undefined||value===null)return '';
 const text=String(value);if(!/<\/?[a-z][^>]*>/i.test(text))return text.trim();
 const doc=new DOMParser().parseFromString(text,'text/html');doc.querySelectorAll('script,style,iframe,object').forEach(e=>e.remove());
 doc.querySelectorAll('br').forEach(e=>e.replaceWith('\n'));doc.querySelectorAll('p,div,li,h1,h2,h3,h4,h5,h6').forEach(e=>e.append('\n'));
 return doc.body.textContent.replace(/\n[ \t]+/g,'\n').replace(/\n{3,}/g,'\n\n').trim();
}
function instructionBlocks(value){
 const result=[];
 const add=(type,text)=>{text=normalizeRecipeText(text);if(text)result.push({type,text})};
 function visit(x,depth=0){
  if(depth>30||x==null)return;if(Array.isArray(x)){x.forEach(v=>visit(v,depth+1));return}
  if(typeof x==='string'){
   if(/<(?:ol|ul|li|h[1-6]|p|div)\b/i.test(x)){
    const doc=new DOMParser().parseFromString(x,'text/html');doc.querySelectorAll('script,style,iframe,object').forEach(e=>e.remove());
    const walk=node=>{if(node.nodeType===3){if(node.textContent.trim())add('step',node.textContent);return}if(node.nodeType!==1)return;
     if(/^H[1-6]$/.test(node.tagName)){add('section',node.textContent);return}
     if(node.tagName==='LI'||node.tagName==='P'){add('step',node.innerHTML);return}
     [...node.childNodes].forEach(walk)};
    [...doc.body.childNodes].forEach(walk);return;
   }
   x.split(/\r?\n/).forEach(line=>{const t=line.trim();if(!t)return;const heading=t.match(/^#{1,6}\s+(.+)$/)||t.match(/^\*\*(.+?)\*\*:?$/);add(heading||(/^[^\n]{1,100}:$/.test(t)&&!/^\d+[.)]/.test(t))?'section':'step',heading?heading[1]:t)});return;
  }
  if(typeof x!=='object')return;
  const type=String(x['@type']||x.type||'').toLowerCase();
  if(type.includes('section')||Array.isArray(x.itemListElement)||Array.isArray(x.steps)){
   add('section',x.name||x.title||(type==='section'?x.text:''));visit(x.itemListElement||x.steps,depth+1);
  }else add(type==='heading'?'section':'step',x.name&&x.text&&normalizeRecipeText(x.name)!==normalizeRecipeText(x.text)?normalizeRecipeText(x.name)+'\n'+normalizeRecipeText(x.text):x.text??x.description??x.name??'');
 }
 visit(value);return result;
}
function instructionEditorText(value){return instructionBlocks(value).map(b=>b.type==='section'?'## '+b.text:b.text).join('\n\n')}
function cookingItemTokens(meal){
 const normalize=x=>String(x).normalize('NFKC').replace(/\u2044/g,'/').replace(/\s+/g,' ').trim();
 const counts=new Map();const token=(kind,text,section='')=>{const stableText=kind==='step'?normalize(text).replace(/^(?:step\s*\d+[:.)]?|\d+[.)])\s+/i,''):normalize(ingredientLine(text));const base=JSON.stringify([kind,section,stableText]);const n=counts.get(base)||0;counts.set(base,n+1);return base+'#'+n};
 const ingredients=(Array.isArray(meal.ingredients)?meal.ingredients:[]).map(text=>({text:String(text),token:token('ingredient',text)}));
 let section='';const steps=instructionBlocks(meal.instructions).map(b=>{if(b.type==='section'){section=normalize(b.text);return {...b}}return {...b,token:token('step',b.text,section)}});
 return {ingredients,steps};
}
function reconcileCookingItems(oldMeal,newMeal){
 const old=cookingItemTokens(oldMeal),next=cookingItemTokens(newMeal);
 const ingredientChanged=JSON.stringify(oldMeal.ingredients)!==JSON.stringify(newMeal.ingredients),stepChanged=JSON.stringify(instructionBlocks(oldMeal.instructions))!==JSON.stringify(instructionBlocks(newMeal.instructions));
 const allowed=(items,changed)=>{const counts=new Map();for(const x of items)if(x.token){const base=x.token.slice(0,x.token.lastIndexOf('#'));counts.set(base,(counts.get(base)||0)+1)}return new Set(items.filter(x=>x.token&&(!changed||counts.get(x.token.slice(0,x.token.lastIndexOf('#')))===1)).map(x=>x.token))};
 const ing=allowed(next.ingredients,ingredientChanged),steps=allowed(next.steps,stepChanged);let dirty=false;const copy=JSON.parse(JSON.stringify(cookingSessions));
 for(const entry of Object.values(copy.occurrences))if(entry.context.mealId===String(newMeal.id)){
  const before=JSON.stringify(entry);
  const a=entry.ingredients.filter(k=>ing.has(k)),b=entry.steps.filter(k=>steps.has(k));if(a.length!==entry.ingredients.length||b.length!==entry.steps.length){entry.ingredients=a;entry.steps=b;dirty=true}
  if(entry.autoIngredients||entry.ingredientOverrides){entry.autoIngredients=(entry.autoIngredients||[]).filter(t=>ing.has(t));if(entry.ingredientOverrides)entry.ingredientOverrides=Object.fromEntries(Object.entries(entry.ingredientOverrides).filter(([t])=>ing.has(t)));if(ingredientChanged||stepChanged)updateAutomaticCookingIngredients(entry,newMeal);if(JSON.stringify(entry)!==before)dirty=true}
 }
 if(dirty)writeCookingSessions(copy);
}
function resetCookingContexts(predicate){
 const next=JSON.parse(JSON.stringify(cookingSessions));let dirty=false;
 for(const [key,s] of Object.entries(next.occurrences))if(predicate(s.context)){delete next.occurrences[key];dirty=true}
 if(dirty)writeCookingSessions(next);
}
// Compare real recipe/group/plan changes, never view changes (including hiding tabs).
let cookingScheduleSignature='';
function reconcileCookingSchedule(){
 const signature=JSON.stringify([meals.map(m=>[m.id,m.cat,m.rotation,m.linkGroup,m.linkedMealIds,m.labels]),cats,mealPlans.map(p=>[p.id,p.weekdayCategories,p.weekdayMealOverrides,p.weekdayRecipeFilters,p.weekSchedule]),activePlanId,weekdayCategories,weekdayMealOverrides,weekdayRecipeFilters]);
 if(signature===cookingScheduleSignature)return;cookingScheduleSignature=signature;
 const valid=new Set(),validScales=new Set(),visible=showMealPlanTabs;
 try{for(const mode of [true,false]){showMealPlanTabs=mode;for(const plan of mealPlans){const current=plan.id===activePlanId?{...plan,weekdayCategories,weekdayMealOverrides,weekdayRecipeFilters}:plan;
  const entries=getDisplayedWeekdayMealsForPlan(current).concat(hiddenWeekEntries(current));for(const {day,cat,meal,linkedTo} of entries){valid.add(cookingOccurrenceKey(cookingContext(plan.id,day,cat,meal,linkedTo)));validScales.add(scaleOccurrenceKey(cookingContext(plan.id,day,cat,meal,linkedTo)));
   for(const linkedId of meal.linkedMealIds||[]){const child=meals.find(m=>String(m.id)===String(linkedId));if(child){valid.add(cookingOccurrenceKey(cookingContext(plan.id,day,child.cat,child,meal.id)));validScales.add(scaleOccurrenceKey(cookingContext(plan.id,day,child.cat,child,meal.id)))}}
  }
 }}}finally{showMealPlanTabs=visible}
 resetCookingContexts(c=>!c.scaleDate&&!valid.has(cookingOccurrenceKey(c)));clearOccurrenceScales(c=>!c.scaleDate&&!validScales.has(scaleOccurrenceKey(c)));
}

// Presentation cleanup leaves stored source text and progress tokens intact.
function cleanInstructionText(value){
 let text=normalizeRecipeText(value).replace(/&(?:nbsp|amp|lt|gt|quot|#39);/g,s=>({'&nbsp;':' ','&amp;':'&','&lt;':'<','&gt;':'>','&quot;':'"','&#39;':"'"}[s]));
 text=text.replace(/\*\*|__/g,'').replace(/^\s*(?:[•●▪◦]|[-*]\s+)\s*/,'');
 // Only explicit list syntax is removed: bare temperatures, quantities and durations survive.
 text=text.replace(/^\s*step\s+\d+\s*[:.)-]?\s*/i,'').replace(/^\s*\d+\s*[.)]\s*(?=[A-Za-z])/,'');
 return text.trim();
}
function cleanInstructionBlock(block){
 const raw=String(block.text||'');
 const numberedBold=raw.match(/^\s*\*\*\d+\*\*\s*(.*)$/s);
 const text=cleanInstructionText(numberedBold?numberedBold[1]:raw);
 // Conservatively recognize short, title-cased headings from malformed Markdown exports.
 const heading=numberedBold&&text.length<80&&!/[.!?]$/.test(text)&&/^(?:[A-Z][a-z]+)(?:\s+(?:[A-Z][a-z]+|the|and|for|of|to|a|an)){1,8}:?$/.test(text);
 return {...block,text,type:heading?'section':block.type};
}
// Batch 1: optional status metadata preserves legacy rotation booleans and unknown fields.
function recipeStatus(meal){return meal?.rotation?'rotation':'up-next'}
function normalizeRecipeStatus(meal){
 // The per-record boolean is also the migration marker: an explicit false never re-stars.
 if(typeof meal.upNextStar!=='boolean')meal.upNextStar=meal.recipeStatus==='up-next';
 if(['up-next','back-burner','Ideas','ideas'].includes(meal.recipeStatus))meal.rotation=false;
 meal.recipeStatus=recipeStatus(meal);return meal;
}
// Display names only (approved rename); saved status values are unchanged.
function recipeStatusLabel(status){return status==='rotation'?'In rotation':'Paused'}
function recipeStatusChoices(){return [['rotation','In rotation'],['up-next','Paused']]}

/* v688 (her request): instruction text gets a small X; hidden tips are remembered, and a small circled ? at the corner of that screen brings back just that screen's tips. Warnings, errors, results, onboarding and Settings text are never dismissible. */
const HIDDEN_TIPS_KEY='mealRotationHiddenTipsV1',tipGroups=new WeakMap();
function tipStorage(){return typeof testStorage!=='undefined'?testStorage:localStorage}
function readHiddenTips(){try{const v=JSON.parse(tipStorage().getItem(HIDDEN_TIPS_KEY)||'null');return v&&typeof v==='object'&&!Array.isArray(v)?v:{}}catch(_){return{}}}
function writeHiddenTips(map){try{if(Object.keys(map).length)tipStorage().setItem(HIDDEN_TIPS_KEY,JSON.stringify(map));else tipStorage().removeItem(HIDDEN_TIPS_KEY)}catch(_){}}
function keepTipScroll(host,change){
 /* v691: hiding or restoring a tip resizes the list below it; the row she was working on stays where it was instead of jumping */
 const box=[...host.children].find(c=>c.nodeType===1&&['auto','scroll'].includes(getComputedStyle(c).overflowY));
 if(!box){change();return}
 const top=box.getBoundingClientRect().top,row=[...box.querySelectorAll(':scope > *, :scope > * > *')].find(r=>r.getBoundingClientRect().bottom>top+1);
 const screenTop=row?row.getBoundingClientRect().top:0,before=box.scrollTop;
 change();
 if(row&&row.isConnected)box.scrollTop=before+(row.getBoundingClientRect().top-screenTop);
 if(row&&row.isConnected){/* v693: when there is no room left to scroll (near the top), the rows slide into place instead of jumping */const gap=row.getBoundingClientRect().top-screenTop;if(Math.abs(gap)>1&&box.animate&&!(window.matchMedia&&matchMedia('(prefers-reduced-motion: reduce)').matches))for(const child of box.children)child.animate([{transform:'translateY('+(-gap)+'px)'},{transform:'translateY(0)'}],{duration:220,easing:'ease-out'})}/* keeps the row at the same place on the screen, not the same place in the list */
}
function dismissibleTip(host,el,id,companions=[],onChange=null){
 if(!host||!el)return el;
 let group=tipGroups.get(host);
 if(!group){
  group={tips:[]};tipGroups.set(host,group);
  {const pos=host.isConnected?getComputedStyle(host).position:host.style.position;if(!pos||pos==='static')host.style.position='relative'}
  const restore=document.createElement('button');restore.type='button';restore.className='tip-restore';restore.title='Show tips for this screen';restore.setAttribute('aria-label','Show tips for this screen');restore.hidden=true;
  restore.innerHTML='<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 11v5M12 8h.01"/></svg>';
  group.restore=restore;
  group.sync=()=>{const hidden=readHiddenTips(),any=group.tips.some(t=>hidden[t.id]);restore.hidden=!any;host.classList.toggle('tip-has-restore',any)};
  restore.onclick=e=>{e.preventDefault();e.stopPropagation();keepTipScroll(host,()=>{const hidden=readHiddenTips();for(const t of group.tips){delete hidden[t.id];t.els.forEach(x=>{x.hidden=false})}writeHiddenTips(hidden);group.sync();for(const t of group.tips)t.onChange&&t.onChange()})};
  host.append(restore);
 }
 const els=[el,...companions.filter(Boolean)],hidden=readHiddenTips();
 el.classList.add('tip-line');
 els.slice(1).forEach(item=>item.classList.add('tip-companion'));
 const x=document.createElement('button');x.type='button';x.className='tip-x';x.title='Hide this tip';x.setAttribute('aria-label','Hide this tip');
 x.innerHTML='<svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" aria-hidden="true"><path d="M6 6l12 12M18 6 6 18"/></svg>';
 x.onclick=e=>{e.preventDefault();e.stopPropagation();keepTipScroll(host,()=>{const map=readHiddenTips();map[id]=true;writeHiddenTips(map);els.forEach(item=>{item.hidden=true});group.sync();onChange&&onChange()})};
 el.append(x);
 group.tips.push({id,els,onChange});
 if(hidden[id])els.forEach(item=>{item.hidden=true});
 group.sync();
 return el;
}

/* v697: shared three-position toggle (grey track + green dot = mixed; tap: all on, all off, then back to how it was). Used wherever a Select all / Deselect all pair used to be. get() returns the on/off of every item; apply(states) sets them all and redraws the list. */
function createTriToggle({get,apply,scope=null,store={v:null,after:''},className='smallbtn',width=34,height=19,label='Turn all ingredients on or off'}){
 const btn=document.createElement('button');btn.type='button';btn.className=className;btn.title=label;btn.setAttribute('aria-label',label);
 const info=()=>{const st=get().map(Boolean),on=st.filter(Boolean).length;return {st,pos:st.length&&on===st.length?'on':on===0?'off':'mixed'}};
 const draw=()=>{const {st,pos}=info();btn.dataset.state=pos;btn.setAttribute('aria-checked',pos==='on'?'true':pos==='off'?'false':'mixed');btn.style.opacity=st.length<2?'.4':'';btn.style.pointerEvents=st.length<2?'none':'';
  const body=pos==='on'?'<rect x=".5" y=".5" width="31" height="18" rx="9" fill="#3f7a5c" stroke="#33634a"/><circle cx="22.5" cy="9.5" r="6.5" fill="#fff"/>':pos==='off'?'<rect x=".5" y=".5" width="31" height="18" rx="9" fill="#c4cbd1" stroke="#8c969f"/><circle cx="9.5" cy="9.5" r="6.5" fill="#fff"/>':'<rect x=".5" y=".5" width="31" height="18" rx="9" fill="#c4cbd1" stroke="#8c969f"/><circle cx="16" cy="9.5" r="6.5" fill="#3f7a5c" stroke="#fff" stroke-width="1.5"/>';
  btn.innerHTML='<svg viewBox="-1 0 34 19" width="'+width+'" height="'+height+'" aria-hidden="true">'+body+'</svg>'};
 btn.onclick=()=>{const {st,pos}=info();if(store.v&&store.after!==JSON.stringify(st))store.v=null;let next;
  if(pos==='mixed'){store.v=st.slice();next=st.map(()=>true)}
  else if(pos==='on'){if(!store.v)store.v=st.slice();next=st.map(()=>false)}
  else{next=store.v&&store.v.length===st.length&&store.v.some(Boolean)&&store.v.some(v=>!v)?store.v.slice():st.map(()=>true);store.v=null}
  apply(next);store.after=JSON.stringify(next);draw()};
 if(scope){scope.addEventListener('change',draw);try{new MutationObserver(draw).observe(scope,{childList:true,subtree:true})}catch(_){}}
 draw();return btn;
}
