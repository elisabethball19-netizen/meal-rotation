"""O62 (Elisabeth 2026-12-31): freezer meals and spice mixes shared with Smorgas Chored. Both app files: Find freezer meals (three kinds, in rotation first, what is left out), one
Undo and Redo, unticking, steps the person edited, the freezer steps above Notes (first when opened from the task), 'Mark as made in Smorgas Chored' and when it is gone, a mix as
Made it and back, the Shopping List's offer with its X and Undo, Settings > Groceries > Shopping day, the hand-off itself. Made-up recipes only.
Run: python3 tests/o62_freezer_meals_browser.py [index.html|meal-rotation-test.html]  (360px shots in /tmp/o62)"""
import sys, json; from pathlib import Path; sys.path.insert(0, str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
sb.fixture.HOOK += r'''window.o62={run:code=>eval(code)};'''
OUT = Path('/tmp/o62'); OUT.mkdir(parents=True, exist_ok=True)
SEED = r'''(()=>{const base=JSON.parse(JSON.stringify(meals[0]));let n=9000;const mk=(name,cat,rot,ing,steps,x={})=>({...JSON.parse(JSON.stringify(base)),id:++n,name,cat,rotation:!!rot,recipeStatus:rot?'rotation':'up-next',labels:[],ingredients:ing,instructions:steps.map(text=>({type:'step',text})),linkGroup:'',linkedMealIds:[],serveWithEntriesV1:[],simpleSides:[],makeAheadTasks:[],notes:'',...x});
const mix=(name,tsp,stock)=>mk(name,'Mixes',0,['2 tbsp chili powder','1 tbsp cumin','1 tbsp paprika'],['Use about 1 tbsp.'],{spiceMix:{version:1,source:'recipe:9001',sourceName:'Turkey chili',lines:['2 tbsp chili powder','1 tbsp cumin','1 tbsp paprika'],...(stock?{stock}:{})}});
cats=['Soup','Easy','Tacos','Sides','Mixes'];for(const c of cats)groupIdentity(c,true);const v=JSON.parse(localStorage.getItem(GROUP_ROTATION_KEY)||'{}');for(const c of ['Sides','Mixes'])v[groupIdentity(c)]=false;localStorage.setItem(GROUP_ROTATION_KEY,JSON.stringify(v));
meals=[mk('Turkey chili','Soup',1,['1 lb ground turkey','2 cans beans','1 tbsp chili powder'],['Brown the turkey.','Simmer 40 minutes.']),
mk('Beef stew with potatoes and carrots for the whole hungry family','Easy',1,['2 lb beef chuck','1 lb potatoes, cubed','4 carrots','salt','1/4 cup fresh parsley'],['Brown the beef.','Simmer 90 minutes.','Add the potatoes and simmer 25 minutes.'],{notes:'Good with bread.'}),
mk('Chicken noodle soup','Soup',0,['1 lb chicken thighs','8 oz egg noodles','6 cups chicken broth'],['Simmer 30 minutes.','Add the noodles.']),
mk('Lemon garlic chicken thighs','Easy',1,['2 lb chicken thighs','2 lemons','4 cloves garlic'],['Marinate overnight in the fridge.','Roast 35 minutes.']),
mk('Creamy tomato soup','Soup',1,['2 cans tomatoes','1 cup heavy cream'],['Simmer 20 minutes.']),mk('Shrimp curry','Easy',1,['1 lb shrimp','1 can coconut milk'],['Simmer 20 minutes.']),mk('Crispy pork tacos','Tacos',1,['1 lb pork shoulder'],['Simmer 2 hours.','Fry until crispy.']),
mk('Baked beans','Sides',0,['3 cans beans'],['Bake 40 minutes.']),mk('No steps stew','Soup',1,['1 lb beef chuck'],[]),mk('Sunday pasta bake','Easy',1,['1 lb pasta'],['Bake it.'],{labels:['Freezer meal']}),
mix('Taco seasoning',0,{made:'2026-10-01',tsp:2,uses:[]}),mix('Everyday rub')];
const a=meals.find(m=>m.name==='Turkey chili'),b={...JSON.parse(JSON.stringify(a)),id:++n,cat:'Easy'};a.linkGroup=b.linkGroup='lg1';meals.push(b);
weekdayMealOverrides={};persist();saveActiveMealPlan();history.length=0;cookShareLast=null;localStorage.removeItem(COOK_TASKS_KEY);localStorage.removeItem(COOK_PICKS_KEY);openMasterCategories();renderList()})()'''


def run(b, name):
    c, p, errors, prefix = sb.open_page(b, name, 360, 740); wait = p.wait_for_timeout; test = 'test' in name
    ev = lambda code: p.evaluate('c=>o62.run(c)', code.replace('localStorage', 'testStorage') if test else code)
    shot = lambda label: p.screenshot(path=str(OUT / (name.split('.')[0] + '-' + label + '.png')))
    meal = lambda n: ev("(m=>m&&({id:String(m.id),labels:m.labels,notes:m.freezerNotes||'',own:m.notes||'',line:m.freezerLine||'',stock:m.spiceMix?.stock||null}))(meals.find(m=>m.name===%s))" % json.dumps(n))
    share = lambda: ev("(()=>{cookShareLast=null;writeCookShare();return JSON.parse(localStorage.getItem(COOK_SHARE_KEY))})()")
    picks = lambda turns: ev("(()=>{localStorage.setItem(COOK_PICKS_KEY,%s);refreshCookTasks()})()" % json.dumps(json.dumps({'app': 'task-planner', 'version': 1, 'writtenAt': 'x', 'turns': turns})))
    undo = lambda which='undo': (p.locator('#' + which).evaluate('b=>b.click()'), wait(350))
    ev(SEED); wait(300); STEW = 'Beef stew with potatoes and carrots for the whole hungry family'
    # ---- Find freezer meals, from the three dots
    p.locator('.master-layout-toggle').first.click(); wait(300); shot('1-menu'); labels = p.locator('.more-option-label').all_inner_texts(); assert labels.index('Find freezer meals') == labels.index('Find spice mixes') + 1, labels
    p.get_by_text('Find freezer meals', exact=True).click(); wait(450); d = p.locator('.freezer-dialog'); rows = d.locator('.spice-mix-body > *').evaluate_all("x=>x.map(e=>[...(e.querySelector('span')?.children||[e])].map(c=>c.textContent).join(' / '))")
    assert rows == ['Freeze the whole dish', 'Turkey chili', 'Freeze most of it', STEW + ' / Add the potatoes on the day', 'Paused', 'Chicken noodle soup / Add the noodles on the day', 'Freeze the raw meat in its marinade', 'Lemon garlic chicken thighs', 'Others you tagged', 'Sunday pasta bake'], rows
    save = d.get_by_role('button', name='Save freezer meals'); assert d.locator('input:checked').count() == 1
    box = d.locator('input').first.bounding_box(); assert round(box['width']) == 20 and d.locator('input').first.evaluate("e=>getComputedStyle(e).borderRadius") == '50%'
    for n in ['Turkey chili', STEW, 'Chicken noodle soup', 'Lemon garlic']: d.locator('.freezer-row', has_text=n).click()
    wait(100); shot('2-find'); assert d.evaluate("e=>[...e.querySelectorAll('*')].every(x=>x.getBoundingClientRect().right<=innerWidth)")
    d.get_by_role('button', name='Close Find freezer meals').click(); wait(300); assert meal(STEW)['labels'] == [] and ev('history.length') == 0
    ev('openFreezerMeals()'); wait(200); assert d.locator('input:checked').count() == 1
    for n in ['Turkey chili', STEW, 'Lemon garlic']: d.locator('.freezer-row', has_text=n).click()
    save.click(); wait(600); F = lambda n: 'Freezer ' + (n if n[:6] == 'Sunday' else n[0].lower() + n[1:]); FS = F(STEW); stew = meal(FS); assert stew and stew['labels'] == ['Freezer-friendly'] and '2–3 months' in stew['own'] and stew['line'] == 'Add the potatoes on the day' and meal(STEW)['labels'] == [] and not meal(STEW)['notes'], stew
    assert ev("meals.filter(m=>m.freezerOf).map(m=>m.cat+'|'+m.name).sort()") == sorted('Freezer meals|' + F(n) for n in [STEW, 'Turkey chili', 'Lemon garlic chicken thighs', 'Sunday pasta bake']) and ev("groupHasStatuses('Freezer meals')") is False
    raw = ev("meals.find(m=>m.name==='Freezer lemon garlic chicken thighs')"); assert '9 months' in raw['notes'] and 'freezer bag' in json.dumps(raw['instructions']) and raw['instructions'][-1]['text'] == 'Roast 35 minutes.', raw
    assert '4 freezer recipes are in Freezer meals' in p.locator('body').inner_text(); shot('2b-group'); undo(); assert not ev("meals.some(m=>m.freezerOf)||cats.includes('Freezer meals')") and ev('history.length') == 0; undo('redo'); assert meal(FS)
    # ---- unticking: its recipe goes to Deleted recipes, in the same Undo
    ev("openFreezerMeals()"); wait(200); assert save.is_disabled() and d.locator('input:checked').count() == 4
    for n in ['Turkey chili', 'Chicken noodle soup']: d.locator('.freezer-row', has_text=n).click()
    save.click(); wait(500); assert not meal('Freezer turkey chili') and meal('Freezer chicken noodle soup') and ev("deletedRecipes()[0].name") == 'Freezer turkey chili'; undo(); assert meal('Freezer turkey chili') and not meal('Freezer chicken noodle soup'); ev('history.length=0')
    # ---- on the recipe: the link right above Notes
    ev("openRecipeViewer(meals.find(m=>m.name.startsWith('Beef stew')))"); wait(400); v = p.locator('#recipeViewer'); heads = lambda: v.locator('.recipe-panes h2').all_inner_texts(); assert heads() == ['Ingredients', 'Steps', 'Notes', 'Tags'], heads()
    assert not v.locator('.cook-done-line').count(); card = v.locator('.freezer-link'); assert card.inner_text() == 'Freezer recipe\n' + FS; card.scroll_into_view_if_needed(); shot('3-recipe'); card.click(); wait(500); assert card.inner_text() == 'Made from\n' + STEW; shot('4-freezer-recipe')
    above = lambda: v.evaluate("v=>{const y=e=>e.getBoundingClientRect().top,h=[...v.querySelectorAll('h2')].find(h=>h.textContent==='Notes');const last=[...v.querySelectorAll('.recipe-viewer-steps li')].at(-1);return y(last)<y(v.querySelector('.freezer-link'))&&y(v.querySelector('.freezer-link'))<y(h)}"); assert above(); card.scroll_into_view_if_needed(); shot('4b-made-from'); ev('closeRecipeViewer()'); wait(500)
    # ---- what Smorgas Chored is told
    s = share(); assert [(m['name'], m['on'], m['line']) for m in s['meals']] == [(FS, True, 'Add the potatoes on the day'), ('Freezer lemon garlic chicken thighs', True, 'Freeze the raw meat in its marinade'), ('Freezer Sunday pasta bake', True, ''), ('Freezer turkey chili', True, '')], s['meals']
    assert len(s['meals'][3]['ids']) == 3 and {m['name']: m['state'] for m in s['mixes']} == {'Taco seasoning': 'low', 'Everyday rub': 'new'} and 'left' in s['mixes'][1]['line'] and s['shopDay'] == '', s['mixes']
    # S509: a mix is 'on' while a meal that uses it is in rotation; someone who picks their own meals has no rotation, so there every mix is
    on = lambda: {m['name']: m['on'] for m in ev('cookShare()')['mixes']}; before = on(); assert before['Everyday rub']
    ev("(()=>{const mix=meals.find(m=>m.name==='Everyday rub'),r=meals.find(m=>m.name==='Sunday pasta bake');window.s509={mix,r,was:mix.spiceMix,rot:r.rotation};mix.spiceMix={...mix.spiceMix,source:sharedRecipeIdentity(r),usedIn:[]};r.rotation=false})()"); assert ev('appPlansMeals()') and not on()['Everyday rub'], on()
    ev("mealPlans[0].ownMealsV1={}"); assert on()['Everyday rub']; ev("delete mealPlans[0].ownMealsV1;s509.r.rotation=true"); assert on()['Everyday rub']; ev("s509.mix.spiceMix=s509.was;s509.r.rotation=s509.rot"); assert on() == before
    # O64: prep and total for the task's time
    ev("(()=>{const t=meals.find(m=>m.name.startsWith('Beef stew'));t.prep='25';t.cook='120';t.total='';const c=meals.find(m=>m.name.startsWith('Lemon'));c.prep='';c.cook='';c.total='';const k=meals.find(m=>m.name==='Sunday pasta bake');k.prep=15;k.total=60;persist()})()"); got = {m['name']: (m['prep'], m['total']) for m in share()['meals']}
    assert got[FS] == (25, 145) and got['Freezer lemon garlic chicken thighs'] == (None, None) and got['Freezer Sunday pasta bake'] == (15, 60), got
    # ---- opened from the task
    chili, stewid, rub, taco = [meal(n)['id'] for n in ['Turkey chili', STEW, 'Everyday rub', 'Taco seasoning']]; P = lambda i, done=False, at='': {'id': i, 'done': done, 'at': at}
    turns = [{'id': 't1', 'kind': 'meals', 'date': '2026-11-21', 'picks': [P(stewid), P(chili), P('424242')]}, {'id': 't2', 'kind': 'mixes', 'date': '2026-11-21', 'picks': [P(rub), P(taco)]}]; picks(turns)
    link = lambda q: (ev("window.history.replaceState(window.history.state,'',location.pathname+'%s');openRecipeFromLink()" % q), wait(450))
    link('?recipe=%s&task=t1' % stewid); assert 'task=' not in p.url and heads() == ['Ingredients', 'Steps', 'Notes', 'Tags'] and 'Make ahead' in v.inner_text() and v.locator('.freezer-link').inner_text().startswith('Made from'), 'picked as the original: its freezer recipe opens'; shot('5-from-task'); line = v.locator('.cook-done-line'); line.scroll_into_view_if_needed(); shot('6-line'); cb = line.locator('input'); assert cb.evaluate("e=>getComputedStyle(e).borderRadius") == '4px' and not cb.is_checked()
    cb.click(); wait(300); assert v.locator('.cook-done-line.done input').is_checked(); shot('7-made'); t = share()['ticks']; assert [(x['turn'], x['id'], x['done']) for x in t] == [('t1', stewid, True)], t
    v.locator('.cook-done-line input').click(); wait(300); assert share()['ticks'][0]['done'] is False
    turns[0]['picks'][0] = P(stewid, True, '2026-11-17T20:00:00.000Z'); picks(turns); wait(200); assert v.locator('.cook-done-line input').is_checked(), 'a later tap in Smorgas Chored shows here'
    ev("recipeViewer.cookTurn.day='2026-11-15';renderRecipeViewer()"); wait(200); assert not v.locator('.cook-done-line').count() and heads()[-2:] == ['Notes', 'Tags'], 'gone the next day'
    ev("recipeViewer.cookTurn.day='2026-11-16';renderRecipeViewer()"); picks([]); wait(200); assert not v.locator('.cook-done-line').count(), 'gone with its turn'; ev('closeRecipeViewer()'); wait(400); picks(turns)
    link('?recipe=424242&task=t1'); assert not v.count() or not v.is_visible(); link('?recipe=%s' % stewid); assert not v.locator('.cook-done-line').count(); ev('closeRecipeViewer()'); wait(400)
    # ---- a mix: made here, made there, and back
    link('?recipe=%s&task=t2' % rub); v.locator('.cook-done-line').scroll_into_view_if_needed(); shot('8-mix'); v.locator('.cook-done-line input').click(); wait(300); assert meal('Everyday rub')['stock']['made'] == '2026-11-16' and {m['name']: m['state'] for m in share()['mixes']}['Everyday rub'] == 'ok'; shot('9-mix-made')
    v.locator('.cook-done-line input').click(); wait(300); assert meal('Everyday rub')['stock'] is None; ev('closeRecipeViewer()'); wait(400)
    turns[1]['picks'][1] = P(taco, True, '2026-11-16T19:00:00.000Z'); picks(turns); assert meal('Taco seasoning')['stock']['made'] == '2026-11-16' and meal('Taco seasoning')['stock']['tsp'] > 2
    turns[1]['picks'][1] = P(taco, False, '2026-11-16T19:30:00.000Z'); picks(turns); assert meal('Taco seasoning')['stock']['made'] == '2026-10-01' and meal('Taco seasoning')['stock']['tsp'] == 2, meal('Taco seasoning')
    # ---- the Shopping List
    turns[0]['picks'][0] = P(stewid); picks(turns); ev("(()=>{const t=cookTasks();t.ticks={};saveCookTasks(t);showTop=true;groceryTabActive=true;render()})()"); wait(400); n = p.locator('.cook-notice'); assert n.count() == 2
    assert n.nth(0).inner_text().startswith('Add the ingredients for Saturday’s freezer meals, %s and Freezer turkey chili, to your shopping list?' % FS), n.nth(0).inner_text(); n.nth(0).scroll_into_view_if_needed(); shot('10-offer')
    n.nth(0).get_by_role('button', name='Choose ingredients').click(); wait(400); g = p.locator('.add-to-groceries-dialog'); t = g.inner_text(); assert 'Groceries for freezer meals' in t and 'Add on the day' in t and STEW.lower() in t.lower() and 'turkey chili' in t.lower(), t; shot('11-choose')
    on = g.locator('.recipe-bulk-choice').evaluate_all("x=>x.filter(r=>r.querySelector('input').checked).map(r=>r.innerText.split('\\n')[0])"); assert '2 lb beef chuck' in ' '.join(on) and not [x for x in on if 'potato' in x or x == 'salt'], on
    before = ev('manualGroceryItems().length'); g.get_by_role('button', name='Add to shopping list').click(); wait(500); items = ev('manualGroceryItems()'); assert len(items) == before + len(on) and {i.get('recipeName') for i in items[before:]} == {FS, 'Freezer turkey chili'}, items; assert n.count() == 1; shot('12-added')
    undo(); assert ev('manualGroceryItems().length') == before and n.count() == 2; undo('redo'); assert ev('manualGroceryItems().length') == before + len(on) and n.count() == 1
    n.get_by_role('button', name='Close the spice mixes reminder').click(); wait(200); assert not n.count(); undo(); assert n.count() == 1
    turns[0]['picks'].append(P(meal('Lemon garlic chicken thighs')['id'])); picks(turns); wait(300); assert n.count() == 2 and 'lemon garlic' in n.nth(0).inner_text() + n.nth(1).inner_text() and 'turkey chili' not in n.nth(0).inner_text(), 'only what was added since'
    for t in turns: t['date'] = '2026-11-15'
    picks(turns); wait(200); ev("renderList({readOnly:true})"); assert not n.count(), 'not after the day'
    # ---- Shopping day, with Smorgas Chored in use or a spice mix (S514)
    assert ev("(()=>{const mixes=meals.filter(m=>m.spiceMix).map(m=>[m,m.spiceMix]);for(const [m]of mixes)delete m.spiceMix;const own=[TASK_CALENDAR_KEY,COOK_PICKS_KEY].map(k=>[k,localStorage.getItem(k)]);own.forEach(([k])=>localStorage.removeItem(k));const n=()=>{const d=document.createElement('div');populateShopDaySetting(d);return d.children.length},off=n();localStorage.setItem(TASK_CALENDAR_KEY,'{}');const on=n();localStorage.removeItem(TASK_CALENDAR_KEY);own.forEach(([k,v])=>v!==null&&localStorage.setItem(k,v));for(const [m,v]of mixes)m.spiceMix=v;return [off,on]})()") == [0, 1], 'hidden without Smorgas Chored and mixes'
    ev("(()=>{const g=groceriesSettingsGroup();g.open=true;g.id='o62set';document.body.append(g)})()"); r = p.locator('#o62set .settings-shop-day'); r.scroll_into_view_if_needed(); assert 'First day of my week' in r.inner_text(); r.evaluate('e=>e.click()'); wait(300); p.locator('.setup-pick', has_text='Saturday').click(); wait(300); assert 'Saturday' in r.inner_text() and share()['shopDay'] == 'Saturday'; ev("document.getElementById('o62set').remove()")
    # ---- kept through a backup, and erased with everything
    assert ev("JSON.parse(captureState()).meals.find(m=>m.freezerOf).freezerOf.version") == 1
    ev("meals=meals.filter(m=>m.spiceMix);renderList();openFreezerMeals()"); wait(200); assert 'No freezer meals found' in d.inner_text() and not save.count(); p.go_back(); wait(300); assert not d.count()
    assert not errors, errors; print(name, 'passed'); c.close()


with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path='/opt/pw-browsers/chromium')
    for name in sys.argv[1:] or ['index.html', 'meal-rotation-test.html']: run(b, name)
    b.close()
