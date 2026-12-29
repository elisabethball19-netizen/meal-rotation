/* S390: a recipe scheduled by hand and taken off with Empty day does not come back next week; the day's usual meal does. Meals from the rotation, swapped and pinned ones still return.
   Both app files. Run: NODE_PATH=$(npm root -g) node tests/v1135_scheduled_day_emptied.cjs */
const {chromium}=require('playwright'),http=require('http'),fs=require('fs'),path=require('path'),assert=require('assert');
const R=path.resolve(__dirname,'..'),TYPES={'.html':'text/html; charset=utf-8','.js':'text/javascript','.css':'text/css'};
const server=http.createServer((q,r)=>{const f=path.join(R,decodeURIComponent(q.url.split('?')[0]));fs.readFile(f,(e,d)=>{if(e){r.writeHead(404);return r.end()}
 if(f.endsWith('meal-rotation-test.html')){const a='function validateBackupCore(d){',s=d.toString();assert.equal(s.split(a).length,2);d=s.replace(a,()=>'window.inApp=src=>eval(src);'+a)}
 r.writeHead(200,{'Content-Type':TYPES[path.extname(f)]||'application/octet-stream'});r.end(d)})});
const USUAL='Leftover veggie rice & eggs',BANANA='BANANA';
async function open(b,base,file,sample){
 const c=await b.newContext({viewport:{width:360,height:740},serviceWorkers:'block',timezoneId:'America/Los_Angeles'}),p=await c.newPage(),errors=[];p.setDefaultTimeout(5000);p.on('pageerror',e=>errors.push(e.message));
 await p.clock.install({time:new Date('2026-12-27T19:00:00Z')});
 if(sample)await c.addInitScript(o=>{for(const [k,v]of Object.entries(o))if(localStorage.getItem('mealRotationTestSandboxV1:'+k)===null)localStorage.setItem('mealRotationTestSandboxV1:'+k,v)},sample);
 await p.goto(base+file);await p.waitForTimeout(700);
 const ev=(fn,arg)=>{const code='('+fn+')('+JSON.stringify(arg??null)+')';return file==='index.html'?p.evaluate(code):p.evaluate(s=>inApp(s),code)};return {c,p,ev,errors};
}
async function run(b,base,file,sample,status,how){
 const {c,p,ev,errors}=await open(b,base,file,sample),tag=[file.split('.')[0],status,how].join('-');if(file==='index.html'){await ev(()=>quickStartSampleWeek());await p.waitForTimeout(900)}
 await ev(({status,how})=>{const P=()=>mealPlans.find(p=>p.id===activePlanId);startWeekday='Tuesday';localStorage.setItem('mealRotationStartWeekdayV1','Tuesday');P().mealPlanWeekStartV1='2026-12-22';const cat=[].concat(weekdayCategories.Sunday)[0];
  for(let i=0;i<4;i++)meals.push({...JSON.parse(JSON.stringify(meals.find(m=>m.cat===cat))),id:900+i,name:'Easy '+i,rotation:true,recipeStatus:'rotation'});meals.push({...JSON.parse(JSON.stringify(meals.find(m=>m.cat===cat))),id:950,name:'BANANA',rotation:status==='rotation',recipeStatus:status});saveActiveMealPlan();persist();renderList();
  const cur=()=>recipePlanEntries(activePlanId).find(e=>e.day==='Sunday');
  if(how==='schedule'||how==='pinned')applyRecipeBulk(['950'],{},{scheduleMeals:{targets:[{planId:activePlanId,day:'Sunday',category:cat,occasional:false}],replaceFuture:[],replacement:null,week:0}});
  if(how==='picker')applyRecipeBulk(['950'],{},{mealSelection:{planId:activePlanId,week:0,day:'Sunday',category:cat,replaceFuture:[],mealId:'950',occasional:false,sourceKey:null,destinationKey:simpleSideOccurrenceKey(P(),cur())}});
  if(how==='planned')scheduleRecipeOn(meals.find(m=>m.id===950),activePlanId,['2026-12-27']);
  if(how==='pinned')setSlotPin(P(),cur(),true);
  if(how==='swapped'){const e=recipePlanEntries(activePlanId).find(e=>e.day==='Friday');swapWeekMeals(activePlanId,{day:'Sunday',cat:cur().cat,entry:cur()},{day:'Friday',cat:e.cat,entry:e})}},{status,how});
 const names=()=>ev(()=>{const f=x=>x.filter(e=>e.day==='Sunday'&&!e.linkedTo).map(e=>e.meal.name).join();renderList();return [f(recipePlanEntries(activePlanId)),f(previewMealPlanAdvance(null,null,activePlanId).entries)]});
 const before=(await names())[0],mine=['schedule','picker','planned','pinned'].includes(how);assert.equal(before===BANANA,mine,tag+' on the day: '+before);
 const others=()=>ev(()=>recipePlanEntries(activePlanId).filter(e=>e.day!=='Sunday').map(e=>e.day+e.meal.name)),rest=await others();
 await ev(()=>{const P=mealPlans.find(p=>p.id===activePlanId),e=recipePlanEntries(activePlanId).find(e=>e.day==='Sunday');skipMealOccurrence(activePlanId,e,simpleSideOccurrenceKey(P,e))});
 assert.equal((await names())[0],'',tag+' emptied');assert.deepEqual(await others(),rest,tag+' other days');
 await ev(()=>document.getElementById('undo').click());assert.equal((await names())[0],before,tag+' Undo');
 await ev(()=>document.getElementById('redo').click());const [now,next]=await names();assert.equal(now,'',tag+' Redo');
 const want=how==='pinned'?BANANA:how==='swapped'?null:USUAL;if(want)assert.equal(next,want,tag+' Next week page');
 await p.clock.setFixedTime(new Date('2026-12-29T02:19:00Z'));await ev(()=>{renderList();openRotateOptions()});await p.waitForTimeout(200);
 const row=await ev(()=>[...document.querySelectorAll('.start-week-choice')].find(l=>/SUN/.test(l.textContent)).querySelector('span').textContent);assert.equal(row,'Cleared this week',tag+' row');
 await p.locator('.start-next-week-dialog button',{hasText:'Start next week →'}).last().click();await p.waitForTimeout(700);
 const after=(await names())[0];if(want)assert.equal(after,want,tag+' started');else assert.equal(after,before,tag+' started');
 assert.deepEqual(errors,[],tag);await c.close();
}
(async()=>{
 await new Promise(r=>server.listen(0,r));const base='http://localhost:'+server.address().port+'/',b=await chromium.launch();
 const s=await open(b,base,'index.html');await s.ev(()=>quickStartSampleWeek());await s.p.waitForTimeout(900);const sample=await s.ev(()=>captureBackupStorage());await s.c.close();
 const jobs=[],bad=[];for(const f of ['index.html','meal-rotation-test.html'])for(const st of ['rotation','up-next'])for(const how of ['schedule','picker','planned','pinned','natural','swapped'])jobs.push([f,st,how]);const total=jobs.length;
 await Promise.all(Array.from({length:4},async()=>{for(let j;j=jobs.shift();)try{await run(b,base,j[0],sample,j[1],j[2])}catch(e){bad.push(j.join()+' '+e.message.slice(0,400))}}));
 await b.close();server.close();console.log(bad.length?bad.join('\n'):'PASS '+total+' cases');process.exitCode=bad.length?1:0;
})();
