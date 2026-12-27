"""v668 Master grocery list: item names (minced garlic rule), staple defaults, recipes with no saved choices follow the list,
no grocery pop-up on resume, New marker + note with Review, flips update saved choices in every recipe (one Undo / Redo),
Groceries ... menu entry, One-time add starts from the list (a mix keeps its spices off), survives reload.
Run: python3 tests/v668_master_grocery_browser.py  (screenshots in /tmp/v668)"""
import os
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402

OUT = Path(os.environ.get('V668_OUT', '/tmp/v668'))
OUT.mkdir(parents=True, exist_ok=True)
sb.fixture.HOOK += r'''window.mg={
 add:o=>{const m={id:id++,cat:o.cat||cats[0],rotation:false,recipeStatus:'up-next',ingredients:[],instructions:[],url:'',...o};meals.push(m);persist();return m.id},
 setStore:v=>localStorage.setItem('mealRotationIngredientMasterV1',v),
 dflt:l=>ingredientMasterDefaultOn(ingredientMasterKey(l),ingredientMasterLabel(l)),
 reset:()=>{localStorage.removeItem('mealRotationIngredientMasterV1');return syncIngredientMaster()},
 key:l=>ingredientMasterKey(l),
 items:()=>JSON.parse(localStorage.getItem('mealRotationIngredientMasterV1')||'null')?.items||null,
 sel:(n,saved)=>grocerySelectionsForMeal(meals.find(m=>m.name===n),saved||JSON.parse(localStorage.getItem('mealRotationSelectedIngredientsV1')||'{}')),
 saved:id=>JSON.parse(localStorage.getItem('mealRotationSelectedIngredientsV1')||'{}')[String(id)]||null,
 setSaved:(id,v)=>{const s=JSON.parse(localStorage.getItem('mealRotationSelectedIngredientsV1')||'{}');s[String(id)]=v;localStorage.setItem('mealRotationSelectedIngredientsV1',JSON.stringify(s))},
 resume:n=>confirmRegularsMove([meals.find(m=>m.name===n)]),
 uses:id=>grocerySelectionsForMeal(meals.find(m=>m.id===id),JSON.parse(localStorage.getItem('mealRotationSelectedIngredientsV1')||'{}')),
 open:()=>openIngredientMaster(),
 oneTime:n=>openAddRecipeToGroceries(meals.find(m=>m.name===n)),
 groceries:()=>{showTop=true;allMealsActive=false;groceryTabActive=true;renderList({readOnly:true})},
 undo:()=>document.querySelector('button[aria-label="Undo"]:not([disabled])')?.click(),
 addLine:(id,l)=>{const m=meals.find(x=>x.id===id);m.ingredients=[...m.ingredients,l];persist()},
 redo:()=>document.querySelector('button[aria-label="Redo"]:not([disabled])')?.click()
};'''


def shot(p, name, label):
    p.screenshot(path=str(OUT / (name.split('.')[0] + '-' + label + '.png')))


def run(browser, name):
    c, p, errors, prefix = sb.open_page(browser, name)
    ev = p.evaluate
    # item names
    keys = {l: ev('l=>mg.key(l)', l) for l in ['2 cloves garlic, minced', '1 tbsp minced garlic', '1 tsp jarred minced garlic', '3 garlic cloves', '2 cloves garlic',
                                               '2 tomatoes', '1 tomato, diced', '2 tbsp extra-virgin olive oil', 'Fresh basil', '1 tsp dried basil', 'SAUCE', '']}
    assert keys['2 cloves garlic, minced'] == keys['1 tbsp minced garlic'] == keys['1 tsp jarred minced garlic'] == 'minced garlic', keys
    assert keys['3 garlic cloves'] == keys['2 cloves garlic'] == 'garlic', keys
    assert keys['2 tomatoes'] == keys['1 tomato, diced'] == 'tomato', keys
    assert keys['2 tbsp extra-virgin olive oil'] == 'olive oil' and keys['Fresh basil'] == 'basil' and keys['1 tsp dried basil'] == 'dried basil', keys
    assert keys['SAUCE'] == '' and keys[''] == '', keys
    web = {l: ev('l=>mg.key(l)', l) for l in ['4 teaspoon garlic powder', '\u25a2 4 tsp garlic powder', '8 tsp garlic powder', '1\u20442 cup frozen peas', '\u00bd cup heavy cream',
                                              '1&nbsp;\u2044 2 pound unsalted butter', '&nbsp;the spice hunter whole penang', '2 medium-sized chicken thighs', '1 bulb garlic', '5 cloves garlic',
                                              '3 cups high-protein bread flour', '1 1/4 cup ground flax']}
    assert web['4 teaspoon garlic powder'] == web['\u25a2 4 tsp garlic powder'] == web['8 tsp garlic powder'] == 'garlic powder', web
    assert web['1\u20442 cup frozen peas'] == 'frozen pea' and web['\u00bd cup heavy cream'] == 'heavy cream' and web['1&nbsp;\u2044 2 pound unsalted butter'] == 'unsalted butter', web
    assert web['&nbsp;the spice hunter whole penang'] == 'the spice hunter whole penang' and web['2 medium-sized chicken thighs'] == 'chicken thigh', web
    assert web['1 bulb garlic'] == web['5 cloves garlic'] == 'garlic' and web['3 cups high-protein bread flour'] == 'high protein bread flour' and web['1 1/4 cup ground flax'] == 'ground flax', web
    more = {l: ev('l=>mg.key(l)', l) for l in ['About 3 heirloom tomatoes', 'about 3 lbs beef short ribs', 'About 6-10 count tilapia fillets', 'Approximately 1\u00bc cup of water',
                                               '1 and \u00bd cups diced yellow onion', '1 Aj\u00ed amarillo paste', 'Aji amarillo paste', '2 cups all-purpose', '1 cup All purpose flour', '3 cups all-purpose flour', 'Additional flour for rolling']}
    assert more['About 3 heirloom tomatoes'] == 'heirloom tomato' and more['about 3 lbs beef short ribs'] == 'beef short rib' and more['About 6-10 count tilapia fillets'] == 'tilapia fillet', more
    assert more['Approximately 1\u00bc cup of water'] == 'water' and more['1 and \u00bd cups diced yellow onion'] == 'diced yellow onion', more
    assert more['1 Aj\u00ed amarillo paste'] == more['Aji amarillo paste'] == 'aji amarillo paste', more
    assert more['2 cups all-purpose'] == more['1 cup All purpose flour'] == more['3 cups all-purpose flour'] == 'all purpose flour' and more['Additional flour for rolling'] == 'flour', more
    r3 = {l: ev('l=>mg.key(l)', l) for l in ['2 blocks of 8 oz cream cheese', '1 dozen eggs', 'Blueberries on top', 'Coarse sugar for bakery style tops', 'Enough heavy whipping cream to cover the chocolate chips',
                                             '2 tbsp coconut aminos use a little less', '1 cup dairy free chocolate chips or', '1 tsp chilli powder', '1 cup basil leaves', '3 bay leaves', '1 bay leaf', 'Drizzle of oil', '2 envelopes of chicken gravy mix', 'Each dried parsley']}
    assert r3['2 blocks of 8 oz cream cheese'] == 'cream cheese' and r3['1 dozen eggs'] == 'egg' and r3['Blueberries on top'] == 'blueberry', r3
    assert r3['Coarse sugar for bakery style tops'] == 'coarse sugar' and r3['Enough heavy whipping cream to cover the chocolate chips'] == 'heavy whipping cream', r3
    assert r3['2 tbsp coconut aminos use a little less'] == 'coconut amino' and r3['1 cup dairy free chocolate chips or'] == 'dairy free chocolate chip', r3
    assert r3['1 tsp chilli powder'] == 'chili powder' and r3['1 cup basil leaves'] == 'basil' and r3['3 bay leaves'] == r3['1 bay leaf'] == 'bay leaf', r3
    assert r3['Drizzle of oil'] == 'oil' and r3['2 envelopes of chicken gravy mix'] == 'chicken gravy mix' and r3['Each dried parsley'] == 'dried parsley', r3
    for l in ['cracked pepper', 'crushed red pepper', 'dry mustard', 'dry ginger', 'oil']:
        assert ev('l=>mg.dflt(l)', l) is False, l
    # a list built by the first rules is rebuilt, keeping a flipped item
    ev("mg.setStore(JSON.stringify({version:1,items:{'4 teaspoon garlic powder':{on:true,label:'4 teaspoon garlic powder'},'1 2 cup heavy cream':{on:true,label:'1 2 cup heavy cream'}}}))")
    ev("mg.add({name:'Old Rules',ingredients:['4 teaspoon garlic powder','\u00bd cup heavy cream']})"); p.wait_for_timeout(1300)
    old = ev('mg.items()')
    assert old['garlic powder']['on'] is True and old['heavy cream']['on'] is True and '4 teaspoon garlic powder' not in old, old
    ev("mg.add({name:'Garlic Shrimp Pasta with Roasted Red Peppers and a Very Long Name',ingredients:['2 cloves garlic, minced','3 garlic cloves','1 lb shrimp','1 tsp salt','2 tbsp olive oil','Fresh basil','1 tsp dried basil','2 tomatoes','1 jar roasted red peppers packed in oil, drained and thinly sliced into strips']})")
    p.wait_for_timeout(1300)
    assert ev('mg.reset()') == 0, 'first build is quiet'
    items = ev('mg.items()')
    on = {k: v['on'] for k, v in items.items()}
    assert on['minced garlic'] is False and on['garlic'] is True and on['shrimp'] is True and on['salt'] is False, on
    assert on['olive oil'] is False and on['basil'] is True and on['dried basil'] is False and on['tomato'] is True, on
    assert not any(v.get('isNew') for v in items.values())
    # no saved choice: the list decides
    sel = ev("mg.sel('Garlic Shrimp Pasta with Roasted Red Peppers and a Very Long Name',{})")
    assert sel == ['3 garlic cloves', '1 lb shrimp', 'Fresh basil', '2 tomatoes', '1 jar roasted red peppers packed in oil, drained and thinly sliced into strips'], sel
    # resume: no Edit groceries pop-up
    ev("mg.resume('Garlic Shrimp Pasta with Roasted Red Peppers and a Very Long Name')"); p.wait_for_timeout(400)
    assert p.locator('[role=dialog][aria-label="Edit groceries"]').count() == 0, 'no grocery pop-up on resume'
    # a new recipe with a new ingredient: New marker + note with Review
    ev("mg.add({name:'Herby Rice',ingredients:['1 cup rice','1 bunch cilantro, chopped']})")
    p.wait_for_timeout(1400)
    items = ev('mg.items()')
    assert items['cilantro']['isNew'] is True and items['cilantro']['on'] is True, items.get('cilantro')
    toast = p.locator('#aiToast')
    assert 'new ingredient' in toast.inner_text() and 'master grocery list' in toast.inner_text(), toast.inner_text()
    shot(p, name, '1-note')
    toast.get_by_role('button', name='Review').click(); p.wait_for_timeout(400)
    dlg = p.locator('.ingredient-master-dialog')
    assert dlg.count() == 1
    assert dlg.locator('.ingredient-master-heading').first.inner_text().strip().lower() == 'new'
    assert dlg.locator('.ingredient-master-new .ingredient-master-name').first.inner_text() == 'Cilantro'
    names = dlg.locator('.ingredient-master-name').all_inner_texts()
    assert names.count('Cilantro') == 1, ('new item only under New', names)
    assert not dlg.locator('.ingredient-master-save').is_disabled(), 'v675: the check always works'
    shot(p, name, '2-list-top')
    # v675: X keeps the New marker for later; the check accepts the new items
    dlg.get_by_role('button', name='Cancel').click(); p.wait_for_timeout(300)
    assert ev('mg.items()')['cilantro'].get('isNew') is True, 'X keeps New'
    ev('mg.open()'); p.wait_for_timeout(300)
    assert dlg.locator('.ingredient-master-new').count() == 1
    dlg.locator('.ingredient-master-save').click(); p.wait_for_timeout(300)
    assert 'isNew' not in ev('mg.items()')['cilantro'], 'check accepts'
    # a recipe with a saved choice changes when an item is flipped (one Undo / Redo)
    ev("mg.setSaved(1,['1 cup rice','1 lb chicken'])")
    ev('mg.open()'); p.wait_for_timeout(300)
    dlg.locator('.ingredient-master-search').fill('chick')
    rows = dlg.locator('.ingredient-master-row')
    assert rows.count() == 1 and rows.first.inner_text().strip() == 'Chicken', rows.count()
    rows.first.locator('input').evaluate('x=>x.click()')
    shot(p, name, '3-search')
    assert dlg.locator('.ingredient-master-save').get_attribute('aria-label') == 'Save master grocery list'
    dlg.locator('.ingredient-master-save').click(); p.wait_for_timeout(500)
    assert ev('mg.saved(1)') == ['1 cup rice'], ev('mg.saved(1)')
    assert ev('mg.items()')['chicken']['on'] is False
    ev('mg.undo()'); p.wait_for_timeout(500)
    assert ev('mg.saved(1)') == ['1 cup rice', '1 lb chicken'], ('undo', ev('mg.saved(1)'))
    assert ev('mg.items()')['chicken']['on'] is True
    ev('mg.redo()'); p.wait_for_timeout(500)
    assert ev('mg.saved(1)') == ['1 cup rice'], ('redo', ev('mg.saved(1)'))
    assert ev('mg.items()')['chicken']['on'] is False
    # v765 (O17): the master list decides, so an added ingredient is on that recipe's groceries at once; the old saved choice is ignored
    p.wait_for_timeout(1500); ev("document.getElementById('aiToast')?.remove()")
    ev("mg.addLine(1,'2 limes')"); p.wait_for_timeout(1500)
    t = p.locator('#aiToast').inner_text()
    assert 'Chicken Curry' not in t and 'added to your master grocery list' in t, t
    assert ev('mg.uses(1)') == ['1 cup rice', '2 limes'], ev('mg.uses(1)')
    # an added line the master list has off is not added
    p.wait_for_timeout(500); ev("document.getElementById('aiToast')?.remove()")
    ev("mg.addLine(1,'1 tsp salt')"); p.wait_for_timeout(1500)
    assert ev('mg.uses(1)') == ['1 cup rice', '2 limes'] and p.locator('#aiToast').count() == 0, ev('mg.uses(1)')
    # a scheduled meal gets it on its groceries too, without a second note (the item is already on the master list)
    ev("mg.setSaved(2,['1 cup rice','1 lb chicken'])"); ev("mg.addLine(2,'2 limes')"); p.wait_for_timeout(1500)
    assert '2 limes' in ev('mg.uses(2)') and p.locator('#aiToast').count() == 0, ev('mg.uses(2)')
    # it is in Settings > Groceries, no longer in the Groceries ... menu
    ev('mg.groceries()'); p.wait_for_timeout(400)
    p.get_by_role('button', name='More grocery options').first.click(); p.wait_for_timeout(300)
    entry = p.get_by_role('button', name='Master grocery list'); assert entry.count() == 0
    p.go_back(); p.wait_for_timeout(700); p.click('#settings'); p.wait_for_timeout(300); p.locator('[data-settings-group=groceries] > summary').click(); p.wait_for_timeout(200)
    assert entry.count() == 1
    shot(p, name, '4-menu')
    entry.click(); p.wait_for_timeout(400)
    assert p.locator('.ingredient-master-dialog').count() == 1
    p.locator('.ingredient-master-dialog').get_by_role('button', name='Cancel').click(); p.wait_for_timeout(300)
    # One-time add starts from the list
    ev("mg.oneTime('Garlic Shrimp Pasta with Roasted Red Peppers and a Very Long Name')"); p.wait_for_timeout(400)
    states = p.locator('.add-to-groceries-list .recipe-bulk-choice').evaluate_all('xs=>xs.map(x=>[x.querySelector(".add-to-groceries-text").textContent,x.querySelector("input").checked])')
    st = dict(states)
    assert st['2 cloves garlic, minced'] is False and st['3 garlic cloves'] is True and st['1 tsp salt'] is False and st['Fresh basil'] is True, st
    p.locator('.add-to-groceries-dialog').get_by_role('button', name='Cancel').click(); p.wait_for_timeout(300)
    # long-name screenshot of the list
    ev('mg.open()'); p.wait_for_timeout(300)
    dlg.locator('.ingredient-master-search').fill('pepper')
    shot(p, name, '5-long-name')
    box = dlg.locator('.ingredient-master-row').first.bounding_box()
    assert box and box['x'] >= 0 and box['x'] + box['width'] <= 360, box
    dlg.get_by_role('button', name='Cancel').click(); p.wait_for_timeout(300)
    # v674 categories: closed headers with counts; turn off a whole aisle; Spices start off; a saved flip is remembered (set)
    ev('mg.open()'); p.wait_for_timeout(300)
    heads = dlg.locator('.ingredient-master-cat-name').all_inner_texts()
    assert 'Produce' in heads and 'Meat & seafood' in heads and dlg.locator('.ingredient-master-cat-items').count() == 0, heads
    prod = dlg.locator('.ingredient-master-cat').filter(has_text='Produce')
    assert ' on' in prod.locator('.ingredient-master-cat-count').inner_text()
    assert dlg.locator('.ingredient-master-cat-all').count() == 0, 'no switches while closed'
    prod.locator('.ingredient-master-cat-toggle').click(); p.wait_for_timeout(200)
    assert dlg.locator('.ingredient-master-cat-all').count() == 1, 'one three-position toggle per open section (v697)'
    assert prod.evaluate('h=>getComputedStyle(h).position') == 'sticky', 'open header stays in view'
    # v676: opening a lower section scrolls its header to the top of the list
    oth = dlg.locator('.ingredient-master-cat').filter(has_text='Meat & seafood')
    oth.locator('.ingredient-master-cat-toggle').click(); p.wait_for_timeout(900)
    gap = dlg.locator('.ingredient-master-cat').filter(has_text='Meat & seafood').evaluate('h=>h.getBoundingClientRect().top-h.closest(".ingredient-master-list").getBoundingClientRect().top')
    atEnd = dlg.locator('.ingredient-master-list').evaluate('l=>l.scrollTop>=l.scrollHeight-l.clientHeight-1')
    assert abs(gap) <= 2 or atEnd, gap
    dlg.locator('.ingredient-master-cat').filter(has_text='Meat & seafood').locator('.ingredient-master-cat-toggle').click(); p.wait_for_timeout(200)
    for _ in range(2):
        if not prod.locator('.ingredient-master-cat-count').inner_text().startswith('0 of'):
            dlg.get_by_role('button', name='Turn all Produce on or off').click(); p.wait_for_timeout(200)
    assert prod.locator('.ingredient-master-cat-count').inner_text().startswith('0 of'), prod.inner_text()
    assert dlg.locator('.ingredient-master-cat-items').count() == 1
    shot(p, name, '7-categories')
    dlg.locator('.ingredient-master-save').click(); p.wait_for_timeout(400)
    it = ev('mg.items()')
    assert it['tomato']['on'] is False and it['tomato'].get('set') is True and it['basil']['on'] is False, it['tomato']
    assert ev('mg.dflt("1 tsp gochugaru")') is True and ev('mg.dflt("1 tsp ground cumin")') is False and ev('mg.dflt("2 tbsp sesame oil")') is False and ev('mg.dflt("1 cup flour")') is False and ev('mg.dflt("1 tsp cream of tartar")') is True
    ev('mg.undo()'); p.wait_for_timeout(400)
    assert ev('mg.items()')['tomato']['on'] is True
    # v675: the check closes when nothing changed; an open section header stays pinned; spices on only by a guessed flag go off
    ev('mg.open()'); p.wait_for_timeout(300)
    dlg.locator('.ingredient-master-save').click(); p.wait_for_timeout(300)
    assert p.locator('.ingredient-master-dialog').count() == 0, 'check closes'
    # survives a reload, no note when nothing is new
    p.reload(); p.wait_for_timeout(2500)
    assert ev('mg.items()')['chicken']['on'] is False
    assert p.locator('#aiToast').count() == 0 or 'new ingredient' not in p.locator('#aiToast').inner_text()
    p.wait_for_timeout(1000)
    ev('''mg.setStore(JSON.stringify({version:1,rules:6,items:{'cracked pepper':{on:true,label:'cracked pepper',set:true},'tomato':{on:false,label:'tomatoes',set:true}}}))''')
    ev("mg.add({name:'Rules Six',ingredients:['1 tsp cracked pepper','2 tomatoes']})"); p.wait_for_timeout(1400)
    it = ev('mg.items()')
    assert it['cracked pepper']['on'] is False and it['tomato']['on'] is False and it['tomato'].get('mine') is True, (it.get('cracked pepper'), it.get('tomato'))
    assert not errors, errors
    c.close()
    print('PASS', name, 'v668 master grocery list', flush=True)


if __name__ == '__main__':
    with sync_playwright() as pw:
        exe = '/usr/bin/chromium' if os.path.exists('/usr/bin/chromium') else None
        b = pw.chromium.launch(executable_path=exe, args=['--no-sandbox'])
        for n in ['index.html', 'meal-rotation-test.html']:
            run(b, n)
        b.close()
