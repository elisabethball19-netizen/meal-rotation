/* S395: Edit groceries leaves out a recipe's own headings ('For the topping'), a line typed there stays, the shopping list has neither heading, X closes
   without asking, and the lines between rows are straight. Both app files at 360px. Run: NODE_PATH=$(npm root -g) node tests/v1141_grocery_headings.cjs [shots-dir] */
const {chromium}=require('playwright'),http=require('http'),fs=require('fs'),path=require('path'),assert=require('assert');
const R=path.resolve(__dirname,'..'),shots=process.argv[2],TYPES={'.html':'text/html; charset=utf-8','.js':'text/javascript','.css':'text/css'};
const server=http.createServer((q,r)=>{const f=path.join(R,decodeURIComponent(q.url.split('?')[0]));fs.readFile(f,(e,d)=>{if(e){r.writeHead(404);return r.end()}
 if(f.endsWith('meal-rotation-test.html')){const a='function validateBackupCore(d){',s=d.toString();assert.equal(s.split(a).length,2);d=s.replace(a,()=>'window.inApp=src=>eval(src);'+a)}
 r.writeHead(200,{'Content-Type':TYPES[path.extname(f)]||'application/octet-stream'});r.end(d)})});
const HEADS=['For the pork','For the topping','For the pickled red onions:','Sauce','For serving','**Marinade**','TO FINISH'];
const FOOD=['2 lb boneless pork shoulder, sliced ¼ inch thick','2 tbsp fresh lime juice','½ medium white onion, finely diced','½ cup chopped fresh cilantro','12 small corn tortillas','Lime wedges, for serving','For the topping: 2 cups grated cheese','Hot sauce','Topping cream','Formaggio'];
(async()=>{await new Promise(r=>server.listen(0,'127.0.0.1',r));const base='http://127.0.0.1:'+server.address().port+'/',b=await chromium.launch();let sample=null;
 for(const file of ['index.html','meal-rotation-test.html']){
  const c=await b.newContext({viewport:{width:360,height:780},deviceScaleFactor:shots?2:1,serviceWorkers:'block'}),p=await c.newPage(),errors=[];p.setDefaultTimeout(6000);p.on('pageerror',e=>errors.push(e.message));
  if(sample)await c.addInitScript(o=>{for(const [k,v]of Object.entries(o))if(localStorage.getItem('mealRotationTestSandboxV1:'+k)===null)localStorage.setItem('mealRotationTestSandboxV1:'+k,v)},sample);
  await p.goto(base+file);await p.waitForTimeout(700);
  const ev=(fn,arg)=>{const code='('+fn+')('+JSON.stringify(arg??null)+')';return file==='index.html'?p.evaluate(code):p.evaluate(s=>inApp(s),code)};
  if(file==='index.html'){await ev(()=>quickStartSampleWeek());await p.waitForTimeout(900);sample=await ev(()=>captureBackupStorage())}
  const no=p.getByText('Not now',{exact:true});if(await no.count())await no.first().click();await p.waitForTimeout(300);
  const lines=[HEADS[0],...FOOD.slice(0,2),HEADS[1],...FOOD.slice(2),...HEADS.slice(2)];
  const id=await ev(lines=>{const e=recipePlanEntries(activePlanId).find(e=>!e.linkedTo&&!e.meal.temporaryMeal&&!e.meal.leftoversCard),m=meals.find(m=>String(m.id)===String(e.meal.id));m.ingredients=lines;
   const all=JSON.parse(localStorage.getItem('mealRotationSelectedIngredientsV1')||'{}');all[String(m.id)]=[...lines];localStorage.setItem('mealRotationSelectedIngredientsV1',JSON.stringify(all));stampGroceryWeekChoice(m);persist();renderList();return m.id},lines);
  const open=()=>ev(id=>{openTopIngredientChooser(meals.find(m=>m.id===id))},id),dlg=p.locator('[role=dialog][aria-label="Edit groceries"]'),rows=()=>dlg.locator('.grocery-include-row').allInnerTexts();
  const saved=()=>ev(id=>JSON.stringify([meals.find(m=>m.id===id).ingredients,JSON.parse(localStorage.getItem('mealRotationSelectedIngredientsV1'))[id]]),id),before=await saved();
  await open();const shown=await rows();assert.equal(shown.length,FOOD.length,file+' '+shown);for(const h of HEADS)assert(!shown.includes(h),h);
  assert((await dlg.locator('.grocery-include-row').first().evaluate(e=>getComputedStyle(e).borderImageSource)).startsWith('linear-gradient'));
  if(shots)await p.screenshot({path:path.join(shots,file.split('.')[0]+'.png')});
  await dlg.getByRole('button',{name:'Cancel',exact:true}).click();await p.waitForTimeout(300);assert.equal(await dlg.count(),0,'X closes without asking');assert.equal(await saved(),before,'X changes nothing');
  await open();await dlg.getByPlaceholder('Add an ingredient').fill('Dressing');await dlg.getByRole('button',{name:'Add',exact:true}).click();assert((await rows()).includes('Dressing'),'typed line stays');
  await dlg.getByRole('button',{name:'Save',exact:true}).click();await p.waitForTimeout(400);
  assert.deepEqual(JSON.parse(await saved())[0],[...lines,'Dressing'],'the recipe keeps its headings');
  await open();assert.equal((await rows()).length,FOOD.length+1);await dlg.getByRole('button',{name:'Cancel',exact:true}).click();await p.waitForTimeout(300);assert.equal(await dlg.count(),0);
  const list=await ev(id=>getGroceryContributions(true,'both').filter(s=>String(s.mealId)===String(id)).map(s=>s.original),id);
  for(const f of FOOD)assert(list.includes(f),'on the list: '+f);for(const h of HEADS)assert(!list.includes(h),'not on the list: '+h);
  await ev(()=>document.getElementById('undo').click());assert.deepEqual(JSON.parse(await saved())[0],lines,'Undo');
  assert.deepEqual(errors,[]);console.log('PASS',file);await c.close()}
 await b.close();server.close()})().catch(e=>{console.error(e);process.exit(1)});
