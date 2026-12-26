"""O47: a Shopping List for each store: Stores (three dots, Settings), All / store buttons, whole sections, both stores, just this week, each store's own order and links, Undo, one store = no change.
Both app files. Run: python3 tests/v1035_store_lists_browser.py"""
import json, sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
sb.fixture.HOOK += "window.h1035={x:src=>eval(src)};"
OUT = Path('/tmp/v1035'); OUT.mkdir(exist_ok=True)
LONG = 'Boneless skinless chicken thighs from the family pack, about 3 lbs'
A = ['2–4 tsp lime juice', '2 medium onions', '1 can diced tomatoes', '1 lb ground pork', '1 cup sour cream']
B = ['Lime wedges', '1 lb ground pork', '2 tomatoes', '1 cup rice']
TYPED = ['Baby spinach', LONG, 'Milk', 'Paper towels', 'Frozen peas']


def run(browser, name):
    app = name.split('.')[0]; st = 'testStorage' if 'test' in name else 'localStorage'
    c, p, errors, _ = sb.open_page(browser, name, height=740)
    ev = lambda code: p.evaluate('h1035.x(%s)' % json.dumps(code)); wait = lambda ms=250: p.wait_for_timeout(ms)
    shot = lambda n: (wait(250), p.screenshot(path=str(OUT / ('%s-%s.png' % (app, n)))))
    def draw(): ev("showTop=true;allMealsActive=false;aiTabActive=false;groceryTabActive=true;editId=null;renderList({readOnly:true})"); wait(100)
    ev("""(()=>{const rows=[];for(const plan of mealPlans)for(const e of getDisplayedWeekdayMealsForPlan(plan))if(e.meal&&!rows.includes(e.meal))rows.push(e.meal);const sel={};
      meals.forEach(m=>{m.ingredients=[];sel[String(m.id)]=[]});const [a,b]=rows;a.ingredients=%s;b.ingredients=%s;for(const m of [a,b])sel[String(m.id)]=[...m.ingredients];%s.setItem('mealRotationSelectedIngredientsV1',JSON.stringify(sel));
      %s.setItem('mealRotationGroceryViewV1','combined');showMealPlanTabs=true;masterGroceryExcludedPlanIds=new Set();masterGroceryExcludedMealKeys=new Set();syncIngredientMaster()})()""" % (json.dumps(A), json.dumps(B), st, st))
    ev('saveManualGroceryItems(%s)' % json.dumps([{'id': 't%d' % i, 'text': t, 'checked': False} for i, t in enumerate(TYPED)])); draw()
    names = lambda: [t.split('\n')[0] for t in p.evaluate("[...document.querySelectorAll('.grocery-aisle .grocery-fold-items>*')].map(e=>e.dataset.shopText&&e.classList.contains('grocery-merged')?e.dataset.shopName:e.dataset.shopText)")]
    heads = lambda: p.locator('.grocery-aisle').evaluate_all('x=>x.map(e=>e.dataset.aisle)')
    tags = lambda: dict(p.evaluate("[...document.querySelectorAll('.grocery-store-tag')].map(e=>[(e.closest('.grocery-merged')||e.closest('.master-grocery-item')).dataset.shopName||e.closest('.master-grocery-item').innerText.split('\\n')[0],e.textContent])"))
    tab = lambda n: (p.locator('.grocery-store-tabs button', has_text=n).click(), wait())
    dlg = p.locator('.grocery-store-pop'); undo = lambda: (ev("document.getElementById('undo').click()"), wait()); redo = lambda: (ev("document.getElementById('redo').click()"), wait())
    stores = lambda: ev('groceryShop().stores')
    def menu(row='Stores'): p.get_by_role('button', name='More grocery options').click(); wait(); p.get_by_role('button', name=row, exact=True).click(); wait()
    def closesheet(): p.locator('.store-order-dialog').get_by_role('button', name='Close').first.click() if p.locator('.store-order-dialog').get_by_role('button', name='Close').count() else p.go_back(); wait()
    save = lambda: (dlg.get_by_role('button', name='Save store').click(), wait())
    item = lambda t: dlg.locator('.grocery-section-item').filter(has_text=t).first.locator('input')
    head = lambda t: dlg.get_by_label('All of ' + t, exact=True)
    wide = lambda: p.evaluate('document.documentElement.scrollWidth<=innerWidth')
    ALL = names(); assert len(ALL) >= 11, ALL
    # one store: nothing on the page changes
    menu(); shot('stores-empty'); p.get_by_role('button', name='Add a store').click(); wait(); shot('add-first'); save(); assert 'Type the store' in dlg.locator('.ingredient-master-error').inner_text()
    dlg.get_by_label('Store name').fill('WinCo'); save(); assert not dlg.count() and [s['name'] for s in stores()['list']] == ['WinCo']
    assert not p.locator('.grocery-store-tabs,.grocery-store-tag').count() and names() == ALL
    # the second store: a whole section, single items, search, an item the app does not know
    p.get_by_role('button', name='Add a store').click(); wait(); dlg.get_by_label('Store name').fill('winco'); save(); assert 'already' in dlg.locator('.ingredient-master-error').inner_text()
    dlg.get_by_label('Store name').fill('Costco'); assert 'What do you buy at Costco?' in dlg.inner_text(); head('Meat & seafood').click(); assert item('ground pork').is_checked() and item('Boneless').is_checked()
    item('Baby spinach').click(); assert head('Produce').evaluate('e=>e.indeterminate'); item('diced tomatoes').click(); shot('add-second')
    s = dlg.get_by_label('Search or add an item'); s.fill('kirkland coffee'); wait(); dlg.locator('.grocery-section-new').click(); assert s.input_value() == '' and item('Kirkland coffee').is_checked()
    s.fill('zzz'); wait(); s.fill(''); save(); shot('stores-two'); assert [x['name'] for x in stores()['list']] == ['WinCo', 'Costco'], stores()
    closesheet(); assert p.locator('.grocery-store-tabs button').all_inner_texts() == ['All', 'WinCo', 'Costco'] and sorted(names()) == sorted(ALL)
    t = tags(); assert all(v == 'Costco' for v in t.values()) and len(t) == 4 and wide(), t; a = p.evaluate("[...document.querySelectorAll('.grocery-store-tag')].map(e=>Math.round(e.getBoundingClientRect().right))"); assert max(a) - min(a) <= 1, a; m = p.evaluate("[...document.querySelectorAll('.grocery-store-tag')].map(e=>{const mid=(n)=>{const r=document.createRange();r.selectNodeContents(n);const b=r.getClientRects()[0];return b.top+b.height/2};return Math.abs(mid(e)-mid(e.parentElement.querySelector('.grocery-ingredient-name,.manual-grocery-text>span')))})"); assert max(m) <= 2, m; shot('all')
    tab('Costco'); COST = names(); assert sorted(COST) == sorted(['1 can diced tomatoes', LONG, 'Baby spinach', next(x for x in ALL if 'pork' in x)]), COST; assert not tags(); shot('costco')
    tab('WinCo'); WIN = names(); assert sorted(WIN + COST) == sorted(ALL) and 'meat' not in heads(), WIN; assert any('tomato' in x.lower() for x in WIN)
    draw(); assert names() == WIN  # remembered
    # a new meat item joins the whole section's store; a new pantry item stays at the main one
    ev("saveManualGroceryItems([...manualGroceryItems(),{id:'n1',text:'2 lb bacon',checked:false},{id:'n2',text:'Quinoa',checked:false}])"); draw(); assert 'Quinoa' in names() and '2 lb bacon' not in names(); tab('Costco'); assert '2 lb bacon' in names()
    # Select all ticks only this store; the eye; empty note
    menu('Select all'); assert ev("manualGroceryItems().filter(i=>i.checked).map(i=>i.text)") == ['Baby spinach', LONG, '2 lb bacon'], ev("manualGroceryItems()")
    p.get_by_role('button', name='Hide checked groceries').click(); wait(); assert 'Everything on your Costco list is ticked.' in p.locator('.meal-plan-grocery').inner_text(); shot('all-ticked')
    tab('WinCo'); assert not p.get_by_role('button', name='Show checked groceries').is_visible(); tab('Costco'); p.get_by_role('button', name='Show checked groceries').click(); wait(); menu('Deselect all'); assert not ev("manualGroceryItems().some(i=>i.checked)")
    # Edit: just this week, back, for good, both; typed item
    def edit(text): ev("[...document.querySelectorAll('.master-grocery-item')].find(e=>(e.dataset.shopText||'')===%s).groceryEdit()" % json.dumps(text)); wait()
    pick = lambda n: p.locator('.grocery-store-pick').get_by_role('button', name=n, exact=True).click(); wk = p.locator('.grocery-store-week'); ok = lambda: (p.get_by_role('button', name='Save grocery item').click(), wait())
    edit('Baby spinach'); assert not wk.is_visible(); pick('WinCo'); assert wk.is_visible(); wk.locator('input').click(); shot('edit'); ok()
    assert 'Baby spinach' not in names() and 'WinCo list this week' in p.locator('.serving-undo-toast').inner_text(), p.locator('.serving-undo-toast').inner_text(); shot('moved')
    p.locator('.serving-undo-toast button', has_text='Undo').click(); wait(); assert 'Baby spinach' in names(); redo(); assert 'Baby spinach' not in names()
    ev("saveGroceryPeriod('next')"); draw(); assert 'Baby spinach' in names(); ev("saveGroceryPeriod('current')"); draw(); assert 'Baby spinach' not in names()
    tab('WinCo'); edit('Baby spinach'); assert wk.locator('input').is_checked(); pick('Costco'); ok(); tab('Costco'); assert 'Baby spinach' in names() and not stores()['week']
    tab('WinCo'); edit('Milk'); pick('Both'); ok(); assert 'Milk' in names() and 'both lists' in p.locator('.serving-undo-toast').inner_text(); tab('Costco'); assert 'Milk' in names()
    p.locator('.manual-grocery-item', has_text='Milk').locator('input').click(); wait(); tab('WinCo'); assert p.locator('.manual-grocery-item', has_text='Milk').locator('input').is_checked(); p.locator('.manual-grocery-item', has_text='Milk').locator('input').click(); wait()
    tab('All'); assert tags()['Milk'] == 'Both'; shot('all-both')
    # a recipe line: the store alone changes no wording and is one Undo step; wording and store together are one too
    ov = lambda: ev("%s.getItem('mealRotationGroceryTextOverridesV1')" % st); before = ov(); edit('1 cup rice'); shot('edit-recipe'); pick('Costco'); ok(); assert ov() == before and tags().get('Rice') == 'Costco', tags(); undo(); assert 'Rice' not in tags()
    edit('1 cup rice'); p.locator('.manual-grocery-field').fill('1 bag rice'); pick('Costco'); ok(); assert '1 bag rice' in names() and 'Costco' in tags().values(); undo(); assert '1 cup rice' in names() and 'Rice' not in tags(); redo(); assert '1 bag rice' in names() and tags().get('Rice') == 'Costco'; undo()
    # a merged row goes as a whole, from one of its lines
    edit('Lime wedges'); pick('Costco'); ok(); tab('Costco'); assert 'Limes' in names(); tab('WinCo'); assert not any('ime' in x for x in names()); undo(); tab('All')
    # one with several recipes
    pork = p.evaluate("[...document.querySelectorAll('.master-grocery-item')].map(e=>e.dataset.shopText).find(t=>/pork/.test(t||''))"); edit(pork); shot('edit-several'); pick('WinCo'); ok(); assert not any('pork' in k.lower() for k in tags()), tags(); undo(); assert any('pork' in k.lower() for k in tags())
    # Add: from a store's list it goes there; from All to where it usually goes; cancel changes nothing
    tab('Costco'); p.get_by_role('button', name='Add grocery item').click(); wait(); f = p.locator('.manual-grocery-field'); f.fill('Batteries'); shot('add-item'); ok(); assert 'Batteries' in names(); tab('All')
    p.get_by_role('button', name='Add grocery item').click(); wait(); f.fill('1 lb turkey bacon'); assert p.locator('.grocery-store-pick [aria-pressed=true]').inner_text() == 'Costco'; f.fill('Salsa'); assert p.locator('.grocery-store-pick [aria-pressed=true]').inner_text() == 'WinCo'; ok(); assert 'Salsa' in names() and 'Salsa' not in tags()
    was = stores(); edit('Salsa'); pick('Costco'); p.get_by_role('button', name='Cancel', exact=True).click(); wait(); assert stores() == was; edit('Salsa'); pick('Costco'); p.go_back(); wait(); assert stores() == was and p.locator('.meal-plan-grocery').count()
    # by meal: the same split
    p.get_by_role('button', name='Group by meal').click(); wait(); shot('by-meal'); n = lambda: p.locator('.grocery-ingredient-name, .manual-grocery-text > span:first-child').all_inner_texts(); every = n(); assert p.locator('.grocery-store-tag').count(); tab('Costco'); cost = n(); shot('by-meal-costco'); tab('WinCo'); win = n(); assert '1 can diced tomatoes' in cost and 'Milk' in cost and 'Milk' in win and len(cost) + len(win) == len(every) + 1, (cost, win, every); assert wide()
    p.get_by_role('button', name='Show as one list').click(); wait()
    # each store has its own order; the main store's is the one All uses
    order0 = ev('groceryShop().sections'); tab('Costco'); menu('Store sections'); assert 'walk Costco' in p.locator('.store-order-note').inner_text(); h = p.get_by_role('button', name='Move Pantry', exact=True)
    for _ in range(8): p.get_by_role('button', name='Move Pantry', exact=True).press('Alt+ArrowUp'); wait(80)
    closesheet(); assert heads()[0] == 'pantry', heads(); assert ev('groceryShop().sections') == order0; tab('WinCo'); assert heads()[0] == 'produce'; tab('All'); assert heads()[0] == 'produce'
    ev("saveGroceryShop({...groceryShop(),own:[{id:'own-x',name:'Bulk bins'}],sections:[...groceryShop().sections.slice(0,-1),'own-x','other'],shown:['own-x']})"); s2 = stores(); cid = s2['list'][1]['id']; assert s2['sections'][cid][-2:] == ['own-x', 'other'] and s2['sections'][cid][0] == 'pantry', s2['sections']
    # dragging into another section on a store's list keeps it on that list
    tab('Costco'); cdp = c.new_cdp_session(p); fin = lambda k, x=0, y=0: cdp.send('Input.dispatchTouchEvent', {'type': k, 'touchPoints': [] if k == 'touchEnd' else [{'x': x, 'y': y}]})
    r = p.locator('.manual-grocery-item', has_text='2 lb bacon'); r.evaluate("e=>e.scrollIntoView({block:'center',behavior:'instant'})"); wait(80); b = r.bounding_box(); g = p.locator('.grocery-aisle[data-aisle=produce] .master-grocery-item').first.bounding_box()
    fin('touchStart', 120, b['y'] + 20); wait(650); [(fin('touchMove', 120, b['y'] + 20 + (g['y'] + 4 - b['y'] - 20) * i / 8), wait(40)) for i in range(1, 9)]; wait(80); fin('touchEnd'); wait(300)
    assert ev("groceryAisle('2 lb bacon')") == 'produce' and '2 lb bacon' in names(), (ev("groceryAisle('2 lb bacon')"), names())
    # store links follow the item
    ev("%s.setItem('mealRotationShoppingLinksV1','walmart')" % st); draw(); href = lambda t: p.locator('.manual-grocery-item', has_text=t).locator('.grocery-shopping-link').get_attribute('href')
    assert 'costco.com' in href('Milk'); tab('WinCo'); assert 'google.com' in href('Milk') and 'WinCo' in href('Milk'); tab('All'); assert 'costco.com' in href('Baby spinach') and 'WinCo' in href('Salsa'); shot('all-links'); assert wide()
    # restock from Task Planner
    ev("%s.setItem('sharedHandoffV1:restock',JSON.stringify({app:'task-planner',version:1,writtenAt:'x',items:[{id:'r1',name:'Dish soap',since:5,bought:false,at:0}]}))" % st); draw(); assert p.locator('[data-restock-id=r1]').count()
    tab('Costco'); assert not p.locator('[data-restock-id=r1]').count(); menu(); p.get_by_role('button', name='Edit Costco').click(); wait(); shot('edit-store'); assert head('Meat & seafood').is_checked() and 'also WinCo' in dlg.inner_text(); item('Dish soap').click(); save(); closesheet(); assert p.locator('[data-restock-id=r1]').count()
    # unticking one of a whole section keeps the section; unticking the section sends the rest back; opening and saving changes nothing
    was = stores(); menu(); p.get_by_role('button', name='Edit Costco').click(); wait(); save(); assert stores() == was
    p.get_by_role('button', name='Edit Costco').click(); wait(); item('ground pork').click(); assert head('Meat & seafood').is_checked(); save(); assert ev("groceryStoresFor([{text:'1 lb ground pork'}])") == [was['list'][0]['id']] and ev("groceryStoresFor([{text:'3 lb pork chops'}])") == [cid]
    p.get_by_role('button', name='Edit Costco').click(); wait(); head('Meat & seafood').click(); assert not head('Meat & seafood').is_checked() and not item('Boneless').is_checked() and item('Baby spinach').is_checked()
    p.go_back(); wait(); assert not dlg.count() and p.locator('.store-order-dialog').count()
    # the main store's window: what is bought at both
    p.get_by_role('button', name='Edit WinCo').click(); wait(); shot('edit-main'); assert 'What do you also buy at WinCo?' in dlg.inner_text(); item('Baby spinach').click(); save(); assert len(ev("groceryStoresFor([{text:'Baby spinach'}])")) == 2
    undo_btn = p.locator('.serving-undo-toast button', has_text='Undo'); undo_btn.click(); wait(); assert ev("groceryStoresFor([{text:'Baby spinach'}])") == [cid]
    # main store swaps, with the walking orders; a third, long name; delete; back to one store
    p.get_by_role('button', name='Edit Costco').click(); wait(); dlg.locator('.grocery-section-keep input').click(); shot('make-main'); save(); assert stores()['list'][0]['name'] == 'Costco' and ev('groceryShop().sections[0]') == 'pantry'; undo_btn.click(); wait(); assert stores()['list'][0]['name'] == 'WinCo'
    p.get_by_role('button', name='Add a store').click(); wait(); dlg.get_by_label('Store name').fill('Natural Grocers by Vitamin Cottage'); item('Milk').click(); shot('third'); save(); closesheet(); tab('All'); shot('three-stores'); assert wide() and tags()['Milk'] == 'All stores', tags(); edit('Milk'); shot('edit-three'); p.get_by_role('button', name='Cancel', exact=True).click(); wait()
    tab('Natural'); assert names() == ['Milk'], names(); assert p.evaluate("(()=>{const a=document.querySelector('.grocery-store-tabs [aria-pressed=true]').getBoundingClientRect();return a.right<=innerWidth&&a.left>=0})()"); shot('third-tab'); menu(); p.get_by_role('button', name='Edit Natural Grocers').click(); wait(); dlg.get_by_role('button', name='Delete store').click(); wait(); closesheet(); assert p.locator('.grocery-store-tabs [aria-pressed=true]').inner_text() == 'All'
    # saved with the master grocery list, so a reload and a backup keep it; Settings has the window too
    raw = ev("%s.getItem('mealRotationIngredientMasterV1')" % st); assert '"stores"' in raw
    menu(); p.get_by_role('button', name='Edit Costco').click(); wait(); dlg.get_by_role('button', name='Delete store').click(); wait(); closesheet(); assert not p.locator('.grocery-store-tabs,.grocery-store-tag').count() and any('pork' in x for x in names()); undo(); assert p.locator('.grocery-store-tabs').count()
    assert not errors, errors
    print(name, 'ok'); c.close()


with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path='/opt/pw-browsers/chromium')
    for f in (sys.argv[1:] or ['index.html', 'meal-rotation-test.html']): run(b, f)
    b.close()
