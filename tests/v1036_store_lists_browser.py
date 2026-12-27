"""O47: a Shopping List for each store: Stores (three dots, Settings), All / store tabs (All can be hidden), whole sections, one store per item, the store of last time, just this week, each store's own sections, order and links, v1035 records, Undo, one store = no change.
Both app files. Run: python3 tests/v1036_store_lists_browser.py"""
import json, sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
sb.fixture.HOOK += "window.h1036={x:src=>eval(src)};"
OUT = Path('/tmp/v1036'); OUT.mkdir(exist_ok=True)
LONG = 'Boneless skinless chicken thighs from the family pack, about 3 lbs'
A = ['2–4 tsp lime juice', '2 medium onions', '1 can diced tomatoes', '1 lb ground pork', '1 cup sour cream']
B = ['Lime wedges', '1 lb ground pork', '2 tomatoes', '1 cup rice']
TYPED = ['Baby spinach', LONG, 'Milk', 'Paper towels', 'Frozen peas']


def run(browser, name):
    app = name.split('.')[0]; st = 'testStorage' if 'test' in name else 'localStorage'
    c, p, errors, _ = sb.open_page(browser, name, height=740); p.set_default_timeout(6000)
    ev = lambda code: p.evaluate('h1036.x(%s)' % json.dumps(code)); wait = lambda ms=250: p.wait_for_timeout(ms)
    shot = lambda n: (wait(250), p.screenshot(path=str(OUT / ('%s-%s.png' % (app, n)))))
    def draw(): ev("showTop=true;allMealsActive=false;aiTabActive=false;groceryTabActive=true;editId=null;renderList({readOnly:true})"); wait(100)
    ev("""(()=>{const rows=[];for(const plan of mealPlans)for(const e of getDisplayedWeekdayMealsForPlan(plan))if(e.meal&&!rows.includes(e.meal))rows.push(e.meal);const sel={};
      meals.forEach(m=>{m.ingredients=[];sel[String(m.id)]=[]});const [a,b]=rows;a.ingredients=%s;b.ingredients=%s;for(const m of [a,b])sel[String(m.id)]=[...m.ingredients];%s.setItem('mealRotationSelectedIngredientsV1',JSON.stringify(sel));
      %s.setItem('mealRotationGroceryViewV1','combined');showMealPlanTabs=true;masterGroceryExcludedPlanIds=new Set();masterGroceryExcludedMealKeys=new Set();syncIngredientMaster()})()""" % (json.dumps(A), json.dumps(B), st, st))
    ev('saveManualGroceryItems(%s)' % json.dumps([{'id': 't%d' % i, 'text': t, 'checked': False} for i, t in enumerate(TYPED)])); draw()
    names = lambda: [t.split('\n')[0] for t in p.evaluate("[...document.querySelectorAll('.grocery-aisle .grocery-fold-items>*')].map(e=>e.dataset.shopText&&e.classList.contains('grocery-merged')?e.dataset.shopName:e.dataset.shopText)")]
    heads = lambda: p.locator('.grocery-aisle').evaluate_all('x=>x.map(e=>e.dataset.aisle)')
    tags = lambda: dict(p.evaluate("[...document.querySelectorAll('.grocery-store-tag')].map(e=>[(e.closest('.grocery-merged')||e.closest('.master-grocery-item')).dataset.shopName||e.closest('.master-grocery-item').innerText.split('\\n')[0],e.textContent])"))
    tab = lambda n: (p.locator('.grocery-store-tabs [role=tab]', has_text=n).click(), wait())
    dlg = p.locator('.grocery-store-pop'); undo = lambda: (ev("document.getElementById('undo').click()"), wait()); redo = lambda: (ev("document.getElementById('redo').click()"), wait())
    stores = lambda: ev('groceryShop().stores')
    def menu(row='Stores'):
        if row == 'Stores': ev('(()=>{document.getElementById("sg")?.remove();const w=document.createElement("div"),g=groceriesSettingsGroup();w.id="sg";w.style.cssText="position:fixed;inset:0;z-index:9000;background:#fff;overflow:auto;padding:12px";g.open=true;w.append(g);document.body.append(w);decoratePreferenceSwitches(w);const t=w.querySelector("[data-store-tabs] input");if(!t.checked)t.click()})()'); return wait()
        p.get_by_role('button', name='More grocery options').click(); wait(); p.get_by_role('button', name=row, exact=True).click(); wait()
    def closesheet(): ev('document.getElementById("sg")?.remove()') if p.locator('#sg').count() else p.locator('.store-order-dialog').get_by_role('button', name='Close').first.click() if p.locator('.store-order-dialog').get_by_role('button', name='Close').count() else p.go_back(); wait()
    save = lambda: (dlg.get_by_role('button', name='Save store').click(), wait())
    item = lambda t: dlg.locator('.grocery-section-item').filter(has_text=t).first.locator('input')
    head = lambda t: dlg.get_by_label('All of ' + t, exact=True)
    wide = lambda: p.evaluate('document.documentElement.scrollWidth<=innerWidth')
    ALL = names(); assert len(ALL) >= 11, ALL
    # one store: nothing on the page changes
    menu(); shot('stores-empty'); p.locator('#sg').get_by_role('button', name='Add a store').click(); wait(); shot('add-first'); save(); assert 'Type the store' in dlg.locator('.ingredient-master-error').inner_text()
    dlg.get_by_label('Store name').fill('WinCo'); save(); assert not dlg.count() and [s['name'] for s in stores()['list']] == ['WinCo']
    assert not p.locator('.grocery-store-tabs,.grocery-store-tag').count() and names() == ALL
    # the second store: a whole section, single items, search, an item the app does not know
    p.locator('#sg').get_by_role('button', name='Add a store').click(); wait(); dlg.get_by_label('Store name').fill('winco'); save(); assert 'already' in dlg.locator('.ingredient-master-error').inner_text()
    dlg.get_by_label('Store name').fill('Costco'); assert 'What do you buy at Costco?' in dlg.inner_text(); head('Meat & seafood').click(); assert item('ground pork').is_checked() and item('Boneless').is_checked()
    item('Baby spinach').click(); assert head('Produce').evaluate('e=>e.indeterminate'); item('diced tomatoes').click(); shot('add-second')
    s = dlg.get_by_label('Search or add an item'); s.fill('kirkland coffee'); wait(); dlg.locator('.grocery-section-new').click(); assert s.input_value() == '' and item('Kirkland coffee').is_checked()
    s.fill('zzz'); wait(); s.fill(''); save(); shot('stores-two'); assert [x['name'] for x in stores()['list']] == ['WinCo', 'Costco'], stores()
    closesheet(); assert p.locator('.grocery-store-tabs [role=tab]').all_inner_texts() == ['All', 'WinCo', 'Costco'] and sorted(names()) == sorted(ALL)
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
    pick = lambda n: p.locator('.grocery-store-pick').get_by_role('radio', name=n, exact=True).click(); on = lambda: p.locator('.grocery-store-pick label:has(input[type=radio]:checked)').inner_text(); wk = p.locator('.grocery-store-week'); ok = lambda: (p.get_by_role('button', name='Save grocery item').click(), wait())
    edit('Baby spinach'); assert not wk.is_visible(); pick('WinCo'); assert wk.inner_text().strip() == 'Always at WinCo' and wk.locator('input').is_checked(); wk.locator('input').click(); shot('edit'); ok()  # S339: on = remembered, off = this week
    assert 'Baby spinach' not in names() and 'WinCo list this week' in p.locator('.serving-undo-toast').inner_text(), p.locator('.serving-undo-toast').inner_text(); shot('moved')
    p.locator('.serving-undo-toast button', has_text='Undo').click(); wait(); assert 'Baby spinach' in names(); redo(); assert 'Baby spinach' not in names()
    ev("saveGroceryPeriod('next')"); draw(); assert 'Baby spinach' in names(); ev("saveGroceryPeriod('current')"); draw(); assert 'Baby spinach' not in names()
    tab('WinCo'); edit('Baby spinach'); assert wk.is_visible() and not wk.locator('input').is_checked(); ok(); assert 'Baby spinach' in names() and stores()['week']; edit('Baby spinach'); wk.locator('input').click(); ok(); assert not stores()['week'] and ev("groceryStoresFor([{text:'Baby spinach'}],{any:true})[0]") == stores()['list'][0]['id']; undo(); assert stores()['week']; edit('Baby spinach'); pick('Costco'); ok(); tab('Costco'); assert 'Baby spinach' in names() and not stores()['week']
    tab('WinCo'); edit('Milk'); assert p.locator('.grocery-store-pick input[type=radio]').count() == 2 and on() == 'WinCo'; pick('Costco'); ok(); assert 'Milk' not in names() and 'on your Costco list' in p.locator('.serving-undo-toast').inner_text(); tab('Costco'); assert 'Milk' in names()
    tab('All'); assert tags()['Milk'] == 'Costco'
    # a recipe line: the store alone changes no wording and is one Undo step; wording and store together are one too
    ov = lambda: ev("%s.getItem('mealRotationGroceryTextOverridesV1')" % st); before = ov(); edit('1 cup rice'); shot('edit-recipe'); pick('Costco'); ok(); assert ov() == before and tags().get('Rice') == 'Costco', tags(); undo(); assert 'Rice' not in tags()
    edit('1 cup rice'); p.locator('.manual-grocery-field').fill('1 bag rice'); pick('Costco'); ok(); assert '1 bag rice' in names() and 'Costco' in tags().values(); undo(); assert '1 cup rice' in names() and 'Rice' not in tags(); redo(); assert '1 bag rice' in names() and tags().get('Rice') == 'Costco'; undo()
    # a merged row goes as a whole, from one of its lines
    edit('Lime wedges'); pick('Costco'); ok(); tab('Costco'); assert 'Limes' in names(); tab('WinCo'); assert not any('ime' in x for x in names()); undo(); tab('All')
    # one with several recipes
    pork = p.evaluate("[...document.querySelectorAll('.master-grocery-item')].map(e=>e.dataset.shopText).find(t=>/pork/.test(t||''))"); edit(pork); shot('edit-several'); pick('WinCo'); ok(); assert not any('pork' in k.lower() for k in tags()), tags(); undo(); assert any('pork' in k.lower() for k in tags())
    # Add: from a store's list it goes there; from All to where it usually goes; cancel changes nothing
    tab('Costco'); p.get_by_role('button', name='Add grocery item').click(); wait(); f = p.locator('.manual-grocery-field'); f.fill('Batteries'); shot('add-item'); ok(); assert 'Batteries' in names(); tab('All')
    p.get_by_role('button', name='Add grocery item').click(); wait(); f.fill('1 lb turkey bacon'); assert on() == 'Costco'; f.fill('Salsa'); assert on() == 'WinCo'; ok(); assert 'Salsa' in names() and 'Salsa' not in tags()
    # her ask 3:42 PM: what she picked last time is picked again, however it is written, also once the item is off the list
    for first, later in (('Bananas', ['bananas', '6 bananas', '1 banana']), ('Kirkland trash bags', ['kirkland trash bags', '2 Kirkland trash bags'])):
        p.get_by_role('button', name='Add grocery item').click(); wait(); f.fill(first); assert on() == 'WinCo'; pick('Costco'); ok(); assert ev("groceryStoresFor([{text:%s}])" % json.dumps(first)) == [stores()['list'][1]['id']]
        ev("saveManualGroceryItems(manualGroceryItems().filter(i=>i.text!==%s))" % json.dumps(first)); draw(); assert first not in names()
        for text in later: p.get_by_role('button', name='Add grocery item').click(); wait(); f.fill(text); assert on() == 'Costco', (text, on()); shot('add-again'); p.get_by_role('button', name='Cancel', exact=True).click(); wait()
    was = stores(); edit('Salsa'); pick('Costco'); p.get_by_role('button', name='Cancel', exact=True).click(); wait(); assert stores() == was; edit('Salsa'); pick('Costco'); p.go_back(); wait(); assert stores() == was and p.locator('.meal-plan-grocery').count()
    # by meal: the same split
    p.get_by_role('button', name='More grocery options').click(); p.wait_for_timeout(300); p.get_by_role('button', name='Group by meal').click(); wait(); shot('by-meal'); n = lambda: p.locator('.grocery-ingredient-name, .manual-grocery-text > span:first-child').all_inner_texts(); every = n(); assert p.locator('.grocery-store-tag').count(); tab('Costco'); cost = n(); shot('by-meal-costco'); tab('WinCo'); win = n(); assert '1 can diced tomatoes' in cost and 'Milk' in cost and 'Milk' not in win and len(cost) + len(win) == len(every), (cost, win, every); assert wide()
    p.get_by_role('button', name='More grocery options').click(); p.wait_for_timeout(300); p.get_by_role('button', name='Show as one list').click(); wait()
    # each store has its own order and sections, and so does All
    sec = lambda at: ev("groceryShopView(undefined,%s)" % json.dumps(at)); wid, cid = [x['id'] for x in stores()['list']]; sp = p.locator('.grocery-section-pop'); spsave = lambda: (sp.get_by_role('button', name='Save section').click(), wait())
    order0 = ev('groceryShop().sections'); tab('Costco'); menu('Store sections'); assert p.locator('.store-order-dialog').get_by_text('Costco sections').count() and 'walk Costco' in p.locator('.store-order-note').inner_text(); shot('sections-costco')
    for _ in range(8): p.get_by_role('button', name='Move Pantry', exact=True).press('Alt+ArrowUp'); wait(80)
    closesheet(); assert heads()[0] == 'pantry', heads(); assert ev('groceryShop().sections') == order0; tab('WinCo'); assert heads()[0] == 'produce'; tab('All'); assert heads()[0] == 'produce'
    # Poultry at Costco only; what is ticked there and is not bought there yet comes along
    tab('Costco'); menu('Store sections'); p.get_by_role('button', name='Add a section').click(); wait(); sp.get_by_label('Section name').fill('Poultry'); ss = sp.get_by_label('Search or add an ingredient')
    sp.locator('.grocery-section-item', has_text='hicken thigh').locator('input').click(); ss.fill('Turkey burgers'); wait(); sp.locator('.grocery-section-new').click(); shot('add-poultry'); spsave(); assert 'Poultry' in p.locator('.store-order-list').inner_text(); closesheet()
    pid = ev('groceryShop().own')[0]['id']; assert pid in heads() and LONG in p.locator('.grocery-aisle[data-aisle=%s]' % pid).inner_text(); shot('costco-poultry')
    assert pid not in sec('')['sections'] and pid not in sec(wid)['sections']; tab('All'); assert pid not in heads() and LONG in p.locator('.grocery-aisle[data-aisle=meat]').inner_text() and ev("groceryStoresFor([{text:'Turkey burgers'}])") == [cid]
    tab('WinCo'); assert pid not in heads(); menu('Store sections'); assert 'Poultry' not in p.locator('.store-order-list').inner_text()
    # rename, delete and show-when-empty at WinCo leave the others alone
    def edsec(n): p.locator('.store-order-dialog').get_by_role('button', name='Edit ' + n, exact=True).click(); wait()
    edsec('Produce'); assert 'WinCo list even when empty' in sp.inner_text(); sp.get_by_label('Section name').fill('Fruit and veg'); spsave(); edsec('Baking'); sp.locator('.grocery-section-keep input').click(); spsave(); edsec('Pantry'); sp.get_by_role('button', name='Delete section').click(); wait(); shot('sections-winco'); closesheet()
    assert 'Fruit and veg' in p.locator('.grocery-aisle[data-aisle=produce]').inner_text() and 'baking' in heads() and 'pantry' not in heads() and '1 cup rice' in p.locator('.grocery-aisle[data-aisle=other]').inner_text(); shot('winco-sections'); every = sorted(names())
    tab('Costco'); assert 'Produce' in p.locator('.grocery-aisle[data-aisle=produce]').inner_text() and 'pantry' in heads() and 'baking' not in heads(); tab('All'); assert 'pantry' in heads() and 'baking' not in heads() and 'Fruit' not in p.locator('.meal-plan-grocery').inner_text()
    undo(); tab('WinCo'); assert 'pantry' in heads(); redo(); tab('WinCo'); assert 'pantry' not in heads() and sorted(names()) == every
    # a new name on All stays on All; Poultry can be put on another list with one tap, with what is in it
    tab('All'); menu('Store sections'); assert 'All list' in p.locator('.store-order-note').inner_text(); edsec('Dairy & eggs'); sp.get_by_label('Section name').fill('Milk aisle'); spsave(); p.get_by_role('button', name='Add a section').click(); wait(); shot('add-section-all'); sp.get_by_role('button', name='Put Poultry on my list').click(); wait(); closesheet()
    assert LONG in p.locator('.grocery-aisle[data-aisle=%s]' % pid).inner_text(); assert ev("groceryShopTitle(readIngredientMaster(),'dairy')") == 'Milk aisle' and sec(cid)['titles'] == {'dairy': 'Dairy & eggs'}
    menu('Store sections'); edsec('Poultry'); sp.get_by_role('button', name='Delete section').click(); wait(); closesheet(); assert pid not in heads(); tab('Costco'); assert pid in heads()
    # nothing at all on the list: no line about dragging, and no more rows than the page needs
    keep = ev('manualGroceryItems()'); hint = lambda: p.evaluate("[...document.querySelectorAll('.grocery-kept-section .grocery-fold-items')].map(e=>getComputedStyle(e,'::before').content)")
    tab('WinCo'); assert any('drag' in x for x in hint()), hint()
    # dragging into another section on a store's list: only there, and the item stays on that list
    tab('Costco'); cdp = c.new_cdp_session(p); fin = lambda k, x=0, y=0: cdp.send('Input.dispatchTouchEvent', {'type': k, 'touchPoints': [] if k == 'touchEnd' else [{'x': x, 'y': y}]})
    r = p.locator('.manual-grocery-item', has_text='2 lb bacon'); r.evaluate("e=>e.scrollIntoView({block:'center',behavior:'instant'})"); wait(80); b = r.bounding_box(); g = p.locator('.grocery-aisle[data-aisle=produce] .master-grocery-item').first.bounding_box()
    fin('touchStart', 120, b['y'] + 20); wait(650); [(fin('touchMove', 120, b['y'] + 20 + (g['y'] + 4 - b['y'] - 20) * i / 8), wait(40)) for i in range(1, 9)]; wait(80); fin('touchEnd'); wait(300)
    assert ev("groceryAisle('2 lb bacon','',groceryShopView())") == 'produce' and ev("groceryAisle('2 lb bacon')") == 'meat' and '2 lb bacon' in names(), names()
    # store links follow the item
    ev("%s.setItem('mealRotationShoppingLinksV1','walmart')" % st); draw(); href = lambda t: p.locator('.manual-grocery-item', has_text=t).locator('.grocery-shopping-link').get_attribute('href')
    assert 'costco.com' in href('Milk'); tab('WinCo'); assert 'WinCo' in href('Salsa'); tab('All'); assert 'costco.com' in href('Baby spinach') and 'WinCo' in href('Salsa'); shot('all-links'); assert wide()
    # restock from Task Planner
    ev("%s.setItem('sharedHandoffV1:restock',JSON.stringify({app:'task-planner',version:1,writtenAt:'x',items:[{id:'r1',name:'Dish soap',since:5,bought:false,at:0}]}))" % st); draw(); assert p.locator('[data-restock-id=r1]').count()
    tab('Costco'); assert not p.locator('[data-restock-id=r1]').count(); menu(); p.get_by_role('button', name='Edit Costco').click(); wait(); shot('edit-store'); assert head('Meat & seafood').is_checked() ; item('Dish soap').click(); save(); closesheet(); assert p.locator('[data-restock-id=r1]').count()
    # unticking one of a whole section keeps the section; unticking the section sends the rest back; opening and saving changes nothing
    was = stores(); menu(); p.get_by_role('button', name='Edit Costco').click(); wait(); save(); assert stores() == was
    p.get_by_role('button', name='Edit Costco').click(); wait(); item('ground pork').click(); assert head('Meat & seafood').is_checked(); save(); assert ev("groceryStoresFor([{text:'1 lb ground pork'}])") == [was['list'][0]['id']] and ev("groceryStoresFor([{text:'3 lb pork chops'}])") == [cid]
    p.get_by_role('button', name='Edit Costco').click(); wait(); head('Meat & seafood').click(); assert not head('Meat & seafood').is_checked() and not item('Boneless').is_checked() and item('Baby spinach').is_checked()
    p.go_back(); wait(); assert not dlg.count() and p.locator('#sg').count()
    # the main store's window: its name and nothing to tick
    p.get_by_role('button', name='Edit WinCo').click(); wait(); shot('edit-main'); assert 'main store' in dlg.inner_text() and not dlg.locator('input[type=checkbox]').count(); dlg.get_by_label('Store name').fill('WinCo Foods'); save(); undo_btn = p.locator('.serving-undo-toast button', has_text='Undo'); undo_btn.click(); wait(); assert stores()['list'][0]['name'] == 'WinCo'
    # main store swaps, with the walking orders; a third, long name; delete; back to one store
    p.get_by_role('button', name='Edit Costco').click(); wait(); dlg.locator('.grocery-section-keep input').click(); shot('make-main'); save(); assert stores()['list'][0]['name'] == 'Costco' and sec(cid)['sections'][0] == 'pantry'; undo_btn.click(); wait(); assert stores()['list'][0]['name'] == 'WinCo'
    p.locator('#sg').get_by_role('button', name='Add a store').click(); wait(); dlg.get_by_label('Store name').fill('Natural Grocers by Vitamin Cottage'); assert 'at Costco' in dlg.locator('.grocery-section-item', has_text='Milk').inner_text(); item('Milk').click(); shot('third'); save(); closesheet(); tab('All'); shot('three-stores'); assert wide() and tags()['Milk'].startswith('Natural'), tags(); edit('Milk'); shot('edit-three'); p.get_by_role('button', name='Cancel', exact=True).click(); wait()
    tab('Natural'); assert names() == ['Milk'], names(); assert p.evaluate("(()=>{const a=document.querySelector('.grocery-store-tabs [aria-selected=true]').getBoundingClientRect();return a.right<=innerWidth&&a.left>=0})()"); shot('third-tab'); menu(); p.get_by_role('button', name='Edit Natural Grocers').click(); wait(); dlg.get_by_role('button', name='Delete store').click(); wait(); closesheet(); assert p.locator('.grocery-store-tabs [aria-selected=true]').inner_text() == 'All'
    # no All tab: the main store's list takes its place; back on with the same switch
    menu(); sw = p.locator('#sg label', has_text='Show an All tab').locator('input'); assert sw.is_checked(); sw.click(); wait(); shot('stores-no-all'); closesheet(); assert p.locator('.grocery-store-tabs [role=tab]').all_inner_texts() == ['WinCo', 'Costco'] and p.locator('.grocery-store-tabs [aria-selected=true]').inner_text() == 'WinCo' and not tags(); shot('no-all')
    p.get_by_role('button', name='Add grocery item').click(); wait(); f.fill('Bananas'); assert on() == 'WinCo'; p.get_by_role('button', name='Cancel', exact=True).click(); wait(); undo(); assert p.locator('.grocery-store-tabs [role=tab]').count() == 3; redo(); menu(); sw.click(); wait(); closesheet(); tab('All')
    # a store with nothing on it, with empty sections kept: no words about dragging
    menu(); p.locator('#sg').get_by_role('button', name='Add a store').click(); wait(); dlg.get_by_label('Store name').fill('Fred Meyer'); save(); closesheet(); tab('Fred'); assert not heads() and 'Nothing on your Fred Meyer list.' in p.locator('.meal-plan-grocery').inner_text()
    menu('Store sections'); edsec('Baking'); sp.locator('.grocery-section-keep input').click(); spsave(); closesheet(); assert heads() == ['baking'] and hint() == ['none'], hint(); shot('empty-store'); menu(); p.get_by_role('button', name='Edit Fred Meyer').click(); wait(); dlg.get_by_role('button', name='Delete store').click(); wait(); closesheet()
    # adding: the words follow the store; next week only; a store it has for one week becomes the lasting one with Always on
    ws = lambda t: ev("(()=>{const l=[{text:%s}],n=id=>groceryShop().stores.list.find(s=>s.id===id).name;return [n(groceryStoresFor(l)[0]),n(groceryStoresFor(l,{any:true})[0])]})()" % json.dumps(t)); add = lambda t: (p.get_by_role('button', name='Add grocery item').click(), wait(), f.fill(t), wait()); keep = lambda: (p.get_by_role('button', name='Save grocery item').click(), wait())
    ev("saveGroceryPeriod('next')"); tab('WinCo'); add('Test'); assert not wk.is_visible(); pick('Costco'); assert wk.inner_text().strip() == 'Always at Costco' and wk.locator('input').is_checked(); shot('add-always'); wk.locator('input').click(); keep(); assert ws('Test') == ['Costco', 'WinCo'], ws('Test')
    tab('Costco'); add('Test'); assert on() == 'Costco' and wk.locator('input').is_checked(); keep(); assert ws('Test') == ['Costco', 'Costco'] and not stores()['week']; ev("saveGroceryPeriod('current')"); ev("saveManualGroceryItems(manualGroceryItems().filter(i=>i.text!=='Test'))"); draw(); tab('All')
    # saved with the master grocery list, so a reload and a backup keep it; deleting back to one store keeps its sections
    raw = ev("%s.getItem('mealRotationIngredientMasterV1')" % st); assert '"stores"' in raw
    menu(); p.get_by_role('button', name='Edit Costco').click(); wait(); dlg.get_by_role('button', name='Delete store').click(); wait(); closesheet(); assert not p.locator('.grocery-store-tabs,.grocery-store-tag').count() and any('pork' in x for x in names()) and 'Fruit and veg' in p.locator('.meal-plan-grocery').inner_text(); undo(); assert p.locator('.grocery-store-tabs').count()
    # a v1035 record: Both goes to one list, each store's order is kept, nothing is lost
    old = {'sections': order0, 'order': [], 'moved': {'bacon': 'own-p'}, 'names': {}, 'own': [{'id': 'own-p', 'name': 'Bacon bar'}], 'gone': [], 'shown': ['baking'], 'stores': {'list': [{'id': 'store-a', 'name': 'Alpha'}, {'id': 'store-b', 'name': 'Beta'}], 'of': {'milk': ['store-a', 'store-b'], 'salsa': ['store-b']}, 'rules': {'meat': ['store-b'], 'produce': ['store-a', 'store-b']}, 'week': {}, 'sections': {'store-b': ['pantry'] + [x for x in order0 if x != 'pantry']}, 'order': {'store-b': ['x']}}}
    ev("saveIngredientMaster({...readIngredientMaster(),shop:%s})" % json.dumps(old)); draw(); n = ev('groceryShop()'); assert n['stores']['of'] == {'milk': ['store-b'], 'salsa': ['store-b']} and n['stores']['rules'] == {'meat': ['store-b'], 'produce': ['store-b']}, n['stores']
    b = n['stores']['at']['store-b']; assert b['sections'][0] == 'pantry' and b['order'] == ['x'] and b['shown'] == [] and b['moved'] == {'bacon': 'own-p'} and n['stores']['at']['store-a']['shown'] == ['baking']
    tab('All'); every = sorted(names()); tab('Alpha'); a = names(); tab('Beta'); assert sorted(a + names()) == every, (a, names(), every)
    assert not errors, errors
    print(name, 'ok'); c.close()


with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path='/opt/pw-browsers/chromium')
    for f in (sys.argv[1:] or ['index.html', 'meal-rotation-test.html']): run(b, f)
    b.close()
