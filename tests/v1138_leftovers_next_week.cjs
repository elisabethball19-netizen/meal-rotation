/* S392: Leftovers on a day with no meal group, on the Next week page: no marker group in Choose meal, Back to Leftovers after a lost pin, a Leftovers added by hand stays,
   and it swaps with another day for that week only. Both app files at 360px. Run: NODE_PATH=$(npm root -g) node tests/v1138_leftovers_next_week.cjs [shots-dir] */
const {chromium}=require('playwright'),http=require('http'),fs=require('fs'),path=require('path'),assert=require('assert');
const R=path.resolve(__dirname,'..'),shots=process.argv[2],TYPES={'.html':'text/html; charset=utf-8','.js':'text/javascript','.css':'text/css'};
const server=http.createServer((q,r)=>{const f=path.join(R,decodeURIComponent(q.url.split('?')[0]));fs.readFile(f,(e,d)=>{if(e){r.writeHead(404);return r.end()}
 if(f.endsWith('meal-rotation-test.html')){const a='function validateBackupCore(d){',s=d.toString();assert.equal(s.split(a).length,2);d=s.replace(a,()=>'window.inApp=src=>eval(src);'+a)}
 r.writeHead(200,{'Content-Type':TYPES[path.extname(f)]||'application/octet-stream'});r.end(d)})});
async function open(b,base,file,sample){
 const c=await b.newContext({viewport:{width:360,height:740},serviceWorkers:'block',timezoneId:'America/Los_Angeles'}),p=await c.newPage(),errors=[];p.setDefaultTimeout(5000);p.on('pageerror',e=>errors.push(e.message));
 await p.clock.install({time:new Date('2026-12-30T19:00:00Z')});
 if(sample)await c.addInitScript(o=>{for(const [k,v]of Object.entries(o))if(localStorage.getItem('mealRotationTestSandboxV1:'+k)===null)localStorage.setItem('mealRotationTestSandboxV1:'+k,v)},sample);
 await p.goto(base+file);await p.waitForTimeout(700);
 const ev=(fn,arg)=>{const code='('+fn+')('+JSON.stringify(arg??null)+')';return file==='index.html'?p.evaluate(code):p.evaluate(s=>inApp(s),code)};return {c,p,ev,errors};
}
async function run(b,base,file,sample,how){
 const {c,p,ev,errors}=await open(b,base,file,sample),tag=file.split('.')[0]+'-'+how;if(file==='index.html'){await ev(()=>quickStartSampleWeek());await p.waitForTimeout(900)}
 const own=how.startsWith('own');
 await ev(({how,own})=>{const P=()=>mealPlans.find(p=>p.id===activePlanId);startWeekday='Tuesday';localStorage.setItem('mealRotationStartWeekdayV1','Tuesday');if(own)setAppPlansMeals(false);P().mealPlanWeekStartV1='2026-12-29';
  const cat=[].concat(weekdayCategories.Friday)[0],from=meals.find(m=>m.cat===cat)||meals.find(m=>m.cat!=='Sides'&&!m.leftoversCard);for(let i=0;i<4;i++)meals.push({...JSON.parse(JSON.stringify(from)),id:900+i,name:'Taco '+i,rotation:true,recipeStatus:'rotation'});
  weekdayCategories={...weekdayCategories,Saturday:[EMPTY_DAY_ASSIGNMENT]};P().weekdayCategories=JSON.parse(JSON.stringify(weekdayCategories));if(P().occasionalMeals)delete P().occasionalMeals.Saturday;saveActiveMealPlan();persist();ensureLeftoversCard();
  applyManualWeekdayMeal('Saturday',null,leftoversCardMeal(),null,true);if(how!=='handNoPin')setSlotPin(P(),recipePlanEntries(activePlanId).find(e=>e.day==='Saturday'),true);
  if(/lost|hand/.test(how)){delete P().occasionalMeals.Saturday;/* what Empty day did before v1137: the meal gone, the pin still saved */saveActiveMealPlan()}
  if(own)savePendingSelection({planId:activePlanId,day:'Friday',category:null,occasional:true,mealId:'900'});
  persist();history.length=0;rotationWeekOffset=1;renderList()},{how,own});
 const no=p.getByText('Not now',{exact:true});if(await no.count())await no.first().click();
 const week=w=>ev(w=>{const f=x=>x.filter(e=>/Fri|Sat/.test(e.day)&&!e.linkedTo).map(e=>e.day.slice(0,3)+':'+e.meal.name).join();clearAllocationMemo();return f(w?previewMealPlanAdvance(null,null,activePlanId).entries:recipePlanEntries(activePlanId))},w);
 const card=p.locator('.plan-meal-card[data-schedule-day=Saturday]'),choose=async()=>{await ev(()=>document.querySelectorAll('.page-tip,#aiToast,.serving-undo-toast').forEach(x=>x.remove()));await card.locator('.meal-actions-toggle').click();await p.waitForTimeout(350);await card.getByLabel(/^(Choose|Change) meal$/).click();await p.waitForTimeout(400);
  assert(!(await p.locator('.weekday-meal-picker').innerText()).includes('__'),tag+' marker shows')};
 const before=await week(1),friday=before.split(',')[0].slice(4);await choose();if(shots)await p.screenshot({path:path.join(shots,tag+'.png')});
 const back=p.locator('.weekday-back-to-pinned'),lost=/lost|hand/.test(how);assert.equal(await back.count(),lost&&how!=='handNoPin'?1:0,tag+' Back to Leftovers');
 if(how==='lost'){await back.click()}
 else if(lost){await p.locator('.weekday-meal-picker input[type=search]').fill('Leftovers');await p.waitForTimeout(300);await p.locator('.weekday-meal-choice').filter({hasText:/^Leftovers/}).first().click();await p.locator('.weekday-meal-picker button[aria-label*="Save" i]').last().click()}
 else if(how==='replace'){await ev(()=>document.querySelector('.weekday-meal-picker').getRootNode()&&0);await p.locator('.weekday-meal-picker input[type=search]').fill('Taco 3');await p.waitForTimeout(300);await p.locator('.weekday-meal-choice').filter({hasText:'Taco 3'}).first().click();await p.locator('.weekday-meal-picker button[aria-label*="Save" i]').last().click()}
 else{await p.locator('.weekday-swap-open').first().click();await p.waitForTimeout(300);if(shots)await p.screenshot({path:path.join(shots,tag+'-sheet.png')});await p.locator('.week-swap-pick-dialog .week-swap-row').filter({hasText:'Friday'}).click();await p.locator('.week-swap-pick-dialog').getByRole('button',{name:'Save'}).click()}
 await p.waitForTimeout(500);
 const swapped='Fri:Leftovers,Sat:'+friday,want=lost?'Fri:'+friday+',Sat:Leftovers':how==='replace'?'Fri:'+friday+',Sat:Taco 3':swapped;assert.equal(await week(1),want,tag+' next week');if(shots)await p.screenshot({path:path.join(shots,tag+'-after.png')});
 await ev(()=>document.getElementById('undo').click());assert.equal(await week(1),before,tag+' Undo');await ev(()=>document.getElementById('redo').click());assert.equal(await week(1),want,tag+' Redo');
 await ev(()=>{validateBackupCore;recipeBulkBackupAPI.validate(recipeBulkBackupAPI.capture())});
 const start=async d=>{await p.clock.setFixedTime(new Date(d));await ev(()=>{rotationWeekOffset=0;renderList();document.querySelectorAll('.start-next-week-dialog').forEach(x=>x.remove());openRotateOptions()});if(own)for(const x of await p.locator('.start-week-choice input:enabled').all())await x.check();/* picking your own: meals not cooked would be asked about */await p.locator('.start-next-week-dialog button',{hasText:'Start next week →'}).last().click();await p.waitForTimeout(600);
  if(own&&await p.getByText('(picked for next week)').count()){await p.getByText('(picked for next week)').click();await p.getByRole('button',{name:/save|done|ok|use|confirm|continue/i}).last().click();await p.waitForTimeout(600)}/* S393: asked for a pinned Leftovers, which can't be ticked */};
 await start('2027-01-05T19:00:00Z');{const now=await week(0);assert.equal(now,want,tag+' started '+now)}
 if(!own/* S393 */)for(const d of ['2027-01-12T19:00:00Z','2027-01-19T19:00:00Z']){await start(d);assert((await week(0)).includes('Sat:Leftovers'),tag+' later: '+await week(0));
  assert(!/Fri:Leftovers/.test(await week(0)),tag+' Friday is its own again');
  assert.equal(await ev(()=>{const P=mealPlans.find(p=>p.id===activePlanId);return slotPinned(P,recipePlanEntries(activePlanId).find(e=>e.day==='Saturday'))}),how!=='handNoPin',tag+' pin')}
 assert.deepEqual(errors,[],tag);await c.close();
}
(async()=>{
 await new Promise(r=>server.listen(0,r));const base='http://localhost:'+server.address().port+'/',b=await chromium.launch();
 const s=await open(b,base,'index.html');await s.ev(()=>quickStartSampleWeek());await s.p.waitForTimeout(900);const sample=await s.ev(()=>captureBackupStorage());await s.c.close();
 const jobs=['index.html','meal-rotation-test.html'].flatMap(f=>['lost','hand','handNoPin','replace','swap','ownSwap'].filter(h=>!process.env.ONLY||process.env.ONLY.split(',').includes(h)).map(h=>[f,h])),total=jobs.length,bad=[];
 await Promise.all(Array.from({length:4},async()=>{for(let j;j=jobs.shift();)try{await run(b,base,j[0],sample,j[1])}catch(e){bad.push(j.join()+' '+e.message.slice(0,500))}}));
 await b.close();server.close();console.log(bad.length?bad.join('\n'):'PASS '+total+' cases');process.exitCode=bad.length?1:0;
})();
