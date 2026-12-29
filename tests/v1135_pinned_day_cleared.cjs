/* S389: a pinned meal on a day with no meal group is off for one week only, however its day is emptied, and Start next week says so.
   Both app files at 360px. Run: NODE_PATH=$(npm root -g) node tests/v1135_pinned_day_cleared.cjs [shots-dir]; ONLY=wholeTrip runs one kind */
const {chromium}=require('playwright'),http=require('http'),fs=require('fs'),path=require('path'),assert=require('assert');
const R=path.resolve(__dirname,'..'),shots=process.argv[2];
const TYPES={'.html':'text/html; charset=utf-8','.js':'text/javascript','.css':'text/css'};
const server=http.createServer((q,r)=>{const f=path.join(R,decodeURIComponent(q.url.split('?')[0]));fs.readFile(f,(e,d)=>{if(e){r.writeHead(404);return r.end()}
 if(f.endsWith('meal-rotation-test.html')){const a='function validateBackupCore(d){',s=d.toString();assert.equal(s.split(a).length,2);d=s.replace(a,()=>'window.inApp=src=>eval(src);'+a)}
 r.writeHead(200,{'Content-Type':TYPES[path.extname(f)]||'application/octet-stream'});r.end(d)})});
const CASES=[];for(const own of [false,true])for(const typed of [false,true])for(const how of ['emptyDay','wholeTrip','emptyThenTrip','tripThenRestore','nextWeek','emptyUndo','unpinnedEmpty'])CASES.push({own,typed,how});
async function open(b,base,file,sample){
 const c=await b.newContext({viewport:{width:360,height:740},serviceWorkers:'block',timezoneId:'America/Los_Angeles'}),p=await c.newPage(),errors=[];p.setDefaultTimeout(5000);p.on('pageerror',e=>errors.push(e.message));
 await p.clock.install({time:new Date('2026-12-23T19:00:00Z')});
 if(sample)await c.addInitScript(o=>{for(const [k,v]of Object.entries(o))if(localStorage.getItem('mealRotationTestSandboxV1:'+k)===null)localStorage.setItem('mealRotationTestSandboxV1:'+k,v)},sample);
 await p.goto(base+file);await p.waitForTimeout(700);
 const ev=(fn,arg)=>{const code='('+fn+')('+JSON.stringify(arg??null)+')';return file==='index.html'?p.evaluate(code):p.evaluate(s=>inApp(s),code)};
 return {c,p,ev,errors};
}
async function run(b,base,file,sample,x){
 const {c,p,ev,errors}=await open(b,base,file,sample),tag=[file.split('.')[0],x.own?'own':'app',x.typed?'typed':'card',x.how].join('-');
 if(file==='index.html'){await ev(()=>quickStartSampleWeek());await p.waitForTimeout(900)}
 await ev(({own,typed})=>{
  startWeekday='Tuesday';localStorage.setItem('mealRotationStartWeekdayV1','Tuesday');if(own)setAppPlansMeals(false);const P=()=>mealPlans.find(p=>p.id===activePlanId);P().mealPlanWeekStartV1='2026-12-22';
  if(!own){weekdayCategories={...weekdayCategories,Saturday:[]};P().weekdayCategories=JSON.parse(JSON.stringify(weekdayCategories))}
  if(P().occasionalMeals)delete P().occasionalMeals.Saturday;delete editableWeekSchedule(P()).slots[temporarySlotKey('Saturday',null)];saveActiveMealPlan();persist();ensureLeftoversCard();
  if(typed){editableWeekSchedule(P()).slots[temporarySlotKey('Saturday',null)]={kind:'once',meal:{id:'once-1',name:'Leftovers',cat:'@day',rotation:false,temporaryMeal:true,ingredients:[]}};saveActiveMealPlan();persist();renderList()}
  else applyManualWeekdayMeal('Saturday',null,leftoversCardMeal(),null,true);
  setSlotPin(P(),recipePlanEntries(activePlanId).find(e=>e.day==='Saturday'),true);persist();renderList()},x);
 const sat=()=>ev(()=>{const P=mealPlans.find(p=>p.id===activePlanId);return recipePlanEntries(activePlanId).filter(e=>e.day==='Saturday').map(e=>e.meal.name+(slotPinned(P,e)?' pinned':''))});
 const next=()=>ev(()=>previewMealPlanAdvance(null,null,activePlanId).entries.filter(e=>e.day==='Saturday').map(e=>e.meal.name));
 assert.deepEqual(await sat(),['Leftovers pinned'],tag+' set up');
 await ev(({how})=>{const P=()=>mealPlans.find(p=>p.id===activePlanId),trip=['Wednesday','Thursday','Friday','Saturday','Sunday'],empty=()=>{const e=recipePlanEntries(activePlanId).find(e=>e.day==='Saturday');skipMealOccurrence(activePlanId,e,simpleSideOccurrenceKey(P(),e))};
  if(how==='unpinnedEmpty')setSlotPin(P(),recipePlanEntries(activePlanId).find(e=>e.day==='Saturday'),false);
  if(how.startsWith('empty')||how==='unpinnedEmpty')empty();if(how==='wholeTrip'||how==='emptyThenTrip'||how==='tripThenRestore')leaveWeekEmpty(trip,null,true);if(how==='tripThenRestore')resumeWeekSlot(trip,null,true);
  if(how==='emptyUndo')document.getElementById('undo').click()},x);
 await p.waitForTimeout(200);
 const here=['tripThenRestore','nextWeek','emptyUndo'].includes(x.how);assert.deepEqual(await sat(),here?['Leftovers pinned']:[],tag+' this week');
 const back=x.how!=='unpinnedEmpty';assert.deepEqual(await next(),back?['Leftovers']:[],tag+' next week page');
 if(x.how==='nextWeek'){/* Empty day on the Next week page */
  await ev(()=>{const source=previewMealPlanAdvance(null,null,activePlanId),e=source.entries.find(e=>e.day==='Saturday'),real=mealPlans.find(p=>p.id===activePlanId);
   real.pendingNextWeekV1={version:1,week:source.plan.mealPlanWeekStartV1,choices:{[pendingChoiceKey('Saturday',null)]:{day:'Saturday',groupId:'@day',mealId:String(e.meal.id),provenance:'manual',empty:true}}};saveActiveMealPlan();persist();clearAllocationMemo()});
  assert.deepEqual(await next(),[],tag+' emptied ahead')}
 const start=async(when,label)=>{
  await p.clock.setFixedTime(new Date(when));await ev(()=>{renderList();document.querySelectorAll('[role=dialog]').forEach(d=>d.closest('.start-next-week-dialog')?.remove());openRotateOptions()});await p.waitForTimeout(200);
  const row=await ev(()=>{const l=[...document.querySelectorAll('.start-next-week-dialog .start-week-choice')].find(l=>/SAT/.test(l.textContent));return l&&[l.querySelector('span').textContent,!!l.querySelector('.plan-pin-mark,.start-week-pin[aria-pressed=true]'),l.querySelector('input').checked]});
  if(label&&shots)await p.screenshot({path:path.join(shots,tag+'.png')});
  await p.locator('.start-next-week-dialog button',{hasText:'Start next week →'}).last().click();await p.waitForTimeout(700);return row};
 const row=await start('2026-12-29T02:19:00Z',true);
 if(!x.own)assert.deepEqual(row,here?['Leftovers',true,false]:back?['Cleared this week',true,false]:x.typed?['Empty meal',false,true]:['—',false,false],tag+' row');
 if(x.how==='nextWeek'){assert.deepEqual(await sat(),[],tag+' new week emptied');const again=await start('2027-01-05T02:19:00Z');if(!x.own)assert.deepEqual(again,['Cleared this week',true,false],tag+' row 2')}
 assert.deepEqual(await sat(),back?['Leftovers pinned']:[],tag+' after Start next week');
 await start('2027-01-12T02:19:00Z');assert.deepEqual(await sat(),back?['Leftovers pinned']:[],tag+' the week after');
 await ev(()=>document.getElementById('undo').click());await p.waitForTimeout(200);assert.deepEqual(await sat(),back?['Leftovers pinned']:[],tag+' Undo');
 assert.deepEqual(errors,[],tag);await c.close();
}
(async()=>{
 await new Promise(r=>server.listen(0,r));const base='http://localhost:'+server.address().port+'/',b=await chromium.launch();
 const s=await open(b,base,'index.html');await s.ev(()=>quickStartSampleWeek());await s.p.waitForTimeout(900);const sample=await s.ev(()=>captureBackupStorage());await s.c.close();
 const jobs=['index.html','meal-rotation-test.html'].flatMap(f=>CASES.map(x=>[f,x])).filter(j=>!process.env.ONLY||j[1].how===process.env.ONLY),bad=[],total=jobs.length;
 await Promise.all(Array.from({length:4},async()=>{for(let j;j=jobs.shift();)try{await run(b,base,j[0],sample,j[1])}catch(e){bad.push(j[0]+' '+JSON.stringify(j[1])+' '+e.message.slice(0,400))}}));
 await b.close();server.close();console.log(bad.length?bad.join('\n'):'PASS '+total+' cases');process.exitCode=bad.length?1:0;
})();
