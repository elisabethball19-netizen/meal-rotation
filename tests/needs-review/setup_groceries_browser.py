"""v567: grocery list after setup/import. a) imported recipes start with pantry staples unticked; b) price notes like
'($0.27)' are dropped from imported ingredients; c) the first list covers only the setup week's days from the setup date on.
Run: python3 -m http.server 8765, then python3 tests/setup_groceries_browser.py"""
import os, json, tempfile, datetime
from playwright.sync_api import sync_playwright
BASE = os.environ.get('BASE', 'http://localhost:8765')
L = [{'id': 'l0', 'name': 'Chicken Main'}, {'id': 'l1', 'name': 'Desserts'}]
ING = {
    'Butter Chicken Bake': ['2 Tbsp butter ($0.27)', '1 lb chicken thighs ($3.50)', '1 tsp salt', '1/2 tsp black pepper', '2 Tbsp olive oil ($0.32*)', '1 tsp dried oregano', '1 cup fresh basil leaves'],
    'Chicken Satay': ['1/2 cup peanut butter ($0.60)', '1 lb chicken breast', '1 Tbsp soy sauce', '1 tsp sugar'],
    'Chicken Soup': ['1 lb chicken', '4 cups water', '2 carrots'],
    'Lemon Chicken': ['1 lb chicken', '1 lemon', '1 tsp garlic powder', '1 Tbsp sesame oil', 'Thinly sliced green onions and sesame seeds, optional', 'Salt and pepper to taste', '1 tsp salt, divided', 'olive oil or butter', '1/4 cup rice vinegar', '1 cup half and half', '2 Tbsp white vinegar', 'Cilantro and lime'],
    'Sundae Bar': ['1 pint ice cream', '1 tsp vanilla', '1 cup flour'],
    'Brownies': ['1 cup flour', '1/2 cup butter', '1 cup chocolate chips'],
    'Cookies': ['2 cups flour', '1 cup butter', '1 egg'],
}
C = []
for n, (name, lines) in enumerate(ING.items()):
    lst = 'l1' if name in ('Sundae Bar', 'Brownies', 'Cookies') else 'l0'
    C.append({'id': 'c%d' % n, 'name': name, 'idList': lst, 'closed': False, 'desc': '## Ingredients\n' + '\n'.join('- ' + l for l in lines) + '\n## Instructions\n1. Cook.'})
board = tempfile.NamedTemporaryFile('w', suffix='.json', delete=False); json.dump({'name': 'B', 'lists': L, 'labels': [], 'cards': C}, board); board.close()
WED = datetime.datetime(2026, 12, 2, 12, 0)
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=os.environ.get('CHROME','/usr/bin/chromium'), args=['--no-sandbox']); errs = []
    x = b.new_context(viewport={'width': 412, 'height': 860}).new_page(); x.on('pageerror', lambda e: errs.append(str(e)))
    x.clock.install(time=WED)
    x.goto(BASE + '/index.html'); x.wait_for_timeout(1500)
    x.get_by_role('button', name='Get started').click(); x.get_by_role('button', name='Every night').click()
    x.get_by_role('button', name='Next').click()
    x.get_by_role('button', name='Import a file').click(); x.wait_for_timeout(500)
    x.locator('[aria-modal=true] input[type=file]').first.set_input_files(board.name); x.locator('[aria-modal=true] button', has_text='Read recipe file').click(); x.wait_for_timeout(1500)
    for _ in range(3):
        x.get_by_role('button', name='Next').click(); x.wait_for_timeout(600)
    x.wait_for_timeout(1000)
    # b) price notes gone
    all_lines = x.evaluate("meals.flatMap(m=>m.ingredients||[])")
    assert all_lines and not any('$' in l for l in all_lines), all_lines
    assert '2 Tbsp butter' in all_lines and '2 Tbsp olive oil' in all_lines, all_lines
    # a) staples start unticked; everything else ticked; an explicit choice still wins
    sel = lambda name: x.evaluate("(()=>{const m=meals.find(m=>m.name===%r);return grocerySelectionsForMeal(m,{})})()" % name)
    bc = sel('Butter Chicken Bake')
    assert bc == ['1 lb chicken thighs', '1 cup fresh basil leaves'], bc
    assert sel('Chicken Satay') == ['½ cup peanut butter', '1 lb chicken breast', '1 Tbsp soy sauce'] or sel('Chicken Satay') == ['1/2 cup peanut butter', '1 lb chicken breast', '1 Tbsp soy sauce'], sel('Chicken Satay')
    assert sel('Sundae Bar') == ['1 pint ice cream'], sel('Sundae Bar')
    assert x.evaluate("(()=>{const m=meals.find(m=>m.name==='Brownies');return grocerySelectionsForMeal(m,{[m.id]:['1 cup flour']})})()") == ['1 cup flour']
    lc = sel('Lemon Chicken')
    assert lc == ['1 lb chicken', '1 lemon', '1 Tbsp sesame oil', 'Thinly sliced green onions', 'sesame seeds, optional', '¼ cup rice vinegar', '1 cup half and half', 'Cilantro', 'lime'], ('v568/v571', lc)
    lines = x.evaluate("meals.find(m=>m.name==='Lemon Chicken').ingredients")
    assert 'sesame seeds, optional' in lines and 'Salt and pepper to taste' in lines and 'olive oil or butter' in lines and '1 cup half and half' in lines, ('v570 split at import', lines)
    assert x.evaluate("meals.filter(m=>m.importSourceId).every(m=>m.groceryStaplesOff===true)")
    assert x.evaluate("(()=>{const m={id:999,name:'Typed',cat:'',ingredients:['1 tsp salt'],groceryDefaultAll:true};meals.push(m);const r=grocerySelectionsForMeal(m,{});meals.pop();return r})()") == ['1 tsp salt'], 'non-imported recipes keep all lines'
    # c) only the setup week's days from the setup date (Wednesday) on
    x.evaluate("()=>{for(const n of ['Tacos','Chili','Pizza','Curry','Stew','Ribs','Fish'])meals.push({id:id++,name:n,cat:'Dinners',rotation:true,groceryDefaultAll:true,ingredients:['1 lb '+n.toLowerCase()+' meat'],instructions:[{type:'step',text:'Cook.'}]});persist();render()}"); x.wait_for_timeout(500)
    dates = x.evaluate("[...new Set(getGroceryContributions(false,'current').map(s=>s.scheduledDate))].sort()")
    assert dates and min(dates) >= '2026-12-02', dates
    x.evaluate("()=>{const k='mealRotationSetupV1',v=JSON.parse(localStorage.getItem(k));v.at='2026-11-01';localStorage.setItem(k,JSON.stringify(v))}")
    before = x.evaluate("[...new Set(getGroceryContributions(false,'current').map(s=>s.scheduledDate))].sort()")
    assert min(before) < '2026-12-02', ('the filter is what removed earlier days', before)
    # v577: ingredients not found in any step keep their place beside the one above them
    order = x.evaluate("(()=>{const m={id:991,name:'Ribs test',cat:'',ingredients:['6 pounds pork baby back ribs','1 cup brown sugar','1 cup reduced-sodium soy sauce','1/4 cup cornstarch','1/4 cup cold water'],instructions:[{type:'step',text:'Place ribs in cooker. Combine the brown sugar, soy sauce.'},{type:'step',text:'Combine cornstarch and water.'}]};return recipeViewerIngredientOrder(m,cookingItemTokens(m)).map(i=>i.text)})()")
    assert order == ['6 pounds pork baby back ribs','1 cup brown sugar','1 cup reduced-sodium soy sauce','1/4 cup cornstarch','1/4 cup cold water'], order
    # v569: Groceries shows the staples note after a setup import until closed with x, then never again
    x.evaluate("()=>{showTop=true;allMealsActive=false;groceryTabActive=true;render()}"); x.wait_for_timeout(500)
    note = x.locator('.setup-grocery-note')
    assert note.count() == 1 and 'Edit groceries' in note.inner_text(), note.count()
    x.screenshot(path=os.environ.get('SHOT', '/tmp/v569_note.png'))
    note.get_by_role('button', name='Dismiss').click(); x.wait_for_timeout(200)
    # v574: grouped by meal, each section header has its day's colour and label, in day order
    x.evaluate("()=>{localStorage.setItem('mealRotationGroceryViewV1','meal');render()}"); x.wait_for_timeout(400)
    heads = x.evaluate("[...document.querySelectorAll('.grocery-meal-section')].map(s=>[s.dataset.sortDate,s.querySelector('.grocery-day-label')?.textContent,s.querySelector('.grocery-meal-heading').style.background])")
    assert heads and all(h[1] and h[2] for h in heads) and [h[0] for h in heads] == sorted(h[0] for h in heads), heads
    x.evaluate("()=>{localStorage.setItem('mealRotationGroceryViewV1','combined');render()}"); x.wait_for_timeout(300)
    x.evaluate("()=>{render()}"); x.wait_for_timeout(300)
    assert x.locator('.setup-grocery-note').count() == 0
    x.evaluate("()=>{groceryTabActive=false;render()}"); x.wait_for_timeout(300)
    # v568: a shared recipe is one search row listing all its groups
    x.evaluate("()=>{const m=meals.find(m=>m.name==='Lemon Chicken');m.linkGroup='linked-test';meals.push({...m,id:id++,cat:'Desserts',ingredients:[...m.ingredients]});persist();render()}"); x.wait_for_timeout(300)
    x.evaluate("openMealSearch()"); x.wait_for_timeout(300)
    x.locator('input[type=search]').first.fill('lemon'); x.wait_for_timeout(300)
    rows = x.locator('[aria-label="Search meals"] [data-meal-id]').all_inner_texts()
    assert len(rows) == 1 and 'Chicken Main, Desserts' in rows[0], rows
    x.keyboard.press('Escape')
    assert not errs, errs
    print('PASS index.html v577 viewer keeps unmatched ingredients beside their neighbours')
    print('PASS index.html v574 grouped grocery sections take their day colour and label, in day order')
    print('PASS index.html v571 sesame seeds not a staple; unquantified and-lines split, salt and pepper stays whole')
    print('PASS index.html v570 staple+non-staple lines split at import; rice vinegar not a staple')
    print('PASS index.html v569 staples note on Groceries after setup import, gone after x')
    print('PASS index.html v568 staple parts + sesame oil ticked; shared recipe is one search row')
    print('PASS index.html v567 setup groceries: staples unticked, price notes dropped, first list from setup day on')
    b.close()
