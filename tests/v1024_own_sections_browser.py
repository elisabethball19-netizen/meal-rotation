"""S303: her own Shopping List sections. Store sections (three dots) and the Master grocery list add, rename and delete them; items picked or dragged in are remembered; deleting a
section sends its items back to their usual ones. Both app files. Run: python3 tests/v1024_own_sections_browser.py"""
import json, sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
sb.fixture.HOOK += "window.h1024={x:src=>eval(src)};"
OUT = Path('/tmp/v1024'); OUT.mkdir(exist_ok=True)
LONG = 'Snacks and lunchbox things from the aisle by the back wall'


def run(browser, name):
    app = name.split('.')[0]; st = 'testStorage' if 'test' in name else 'localStorage'
    c, p, errors, _ = sb.open_page(browser, name, height=740)
    ev = lambda code: p.evaluate('h1024.x(%s)' % json.dumps(code))
    shot = lambda n: (p.wait_for_timeout(250), p.screenshot(path=str(OUT / ('%s-%s.png' % (app, n)))))
    wait = lambda: p.wait_for_timeout(300)
    def draw(): ev("showTop=true;allMealsActive=false;aiTabActive=false;groceryTabActive=true;editId=null;renderList({readOnly:true})"); p.wait_for_timeout(100)
    heads = lambda: p.locator('.grocery-aisle .grocery-fold-name').all_inner_texts()
    def text(t): return [x.split('\n')[0] for x in p.locator('.grocery-aisle', has=p.locator('.grocery-fold-name', has_text=t)).first.locator('.grocery-ingredient-name, .manual-grocery-text > span:first-child').all_inner_texts()]
    shop = lambda: ev('groceryShop()')
    pop = p.locator('.grocery-section-pop'); sheet = p.locator('.store-order-dialog')
    btn = lambda where, n: where.get_by_role('button', name=n, exact=True)
    tick = lambda t: pop.locator('.grocery-section-item', has_text=t).first.locator('input').click()
    toast = lambda: p.locator('.serving-undo-toast').inner_text()
    none = lambda: p.locator('.serving-undo-toast').count()==0  # S396: no message; the Undo arrow
    def undo():  # a delete's message has its own Undo; the rest: close the window, the Undo arrow, open it again
        b = p.locator('.serving-undo-toast .toast-undo, .serving-undo-toast button', has_text='Undo')
        if b.count(): b.first.click(); wait(); return
        was_open = sheet.count()
        if was_open: p.locator('.store-order-dialog button').first.click(); wait()
        ev("document.getElementById('undo').click()"); wait()
        if was_open: store()
    def store(): p.get_by_role('button', name='More grocery options').click(); wait(); p.get_by_role('button', name='Store sections', exact=True).click(); wait()
    item = lambda i, t: {'id': i, 'text': t, 'checked': False}
    BASE = [item('a', 'Bananas'), item('b', 'Granola bars'), item('c', 'Paper towels'), item('d', 'Milk'), item('e', 'Frozen peas')]
    ev("%s.setItem('mealRotationGroceryViewV1','combined')" % st); ev('saveManualGroceryItems(%s)' % json.dumps(BASE)); draw(); usual = heads()
    # an empty section: shows with a hint, asks for a name, refuses a name in use
    store(); btn(sheet, 'Add a section').click(); wait(); shot('add')
    btn(pop, 'Save section').click(); assert 'Type a name.' in pop.inner_text()
    pop.get_by_label('Section name').fill(' produce '); btn(pop, 'Save section').click(); assert 'already a section' in pop.inner_text()
    pop.get_by_label('Section name').fill('Restock'); btn(pop, 'Save section').click(); assert 'already a section' in pop.inner_text(); btn(pop, 'Cancel').click(); wait(); assert sheet.count() and shop()['own'] == []
    btn(sheet, 'Add a section').click(); wait(); pop.get_by_label('Section name').fill('Bulk  bins'); p.keyboard.press('Enter'); wait()
    assert none(); names = sheet.locator('.store-order-row > span').all_inner_texts(); assert names[-2:] == ['Bulk bins', 'Other'], names; shot('sheet')
    p.locator('.store-order-dialog button').first.click(); p.wait_for_timeout(900); assert heads()[-2:] == ['Bulk bins', 'Other'], heads(); assert p.locator('.grocery-kept-section').evaluate('e=>{const b=e.getBoundingClientRect();return b.top>0&&b.bottom<innerHeight-60}'); assert p.locator('.grocery-kept-section .grocery-fold-items').is_visible(); shot('empty')
    p.locator('.grocery-kept-section .grocery-fold-toggle').click(); assert not p.locator('.grocery-kept-section .grocery-fold-left').inner_text(); p.locator('.grocery-kept-section .grocery-fold-toggle').click()
    # drag an item in with the mouse: remembered, and with nothing on the list this week it hides
    p.locator('.grocery-kept-section').scroll_into_view_if_needed(); a = p.locator('[data-manual-id=c]').bounding_box(); z = p.locator('.grocery-kept-section .grocery-fold-toggle').bounding_box()
    p.mouse.move(a['x'] + 90, a['y'] + 20); p.mouse.down(); p.wait_for_timeout(620); p.mouse.move(a['x'] + 90, a['y'] + 5, steps=3); p.mouse.move(z['x'] + 90, z['y'] + z['height'] + 6, steps=6); p.wait_for_timeout(120); p.mouse.up(); wait()
    shot('dropped'); assert shop()['names'] == {'paper towel': 'Paper towels'} and text('Bulk bins') == ['Paper towels'] and none(), (heads(), text('Bulk bins'))
    ev('saveManualGroceryItems(%s)' % json.dumps(BASE[:2])); draw(); assert text('Bulk bins') == []  # S304: kept while empty
    ev('saveManualGroceryItems(%s)' % json.dumps(BASE + [item('q', '3 rolls paper towels')])); draw(); assert 'Paper towels' in text('Bulk bins')
    # pick items while adding; a long name; the master grocery list has it too
    store(); btn(sheet, 'Add a section').click(); wait(); pop.get_by_label('Section name').fill(LONG); tick('Granola bar'); tick('Milk'); pop.get_by_label('Search or add an ingredient').fill('rice'); p.wait_for_timeout(100); tick('Rice'); shot('pick'); pop.get_by_label('Search or add an ingredient').fill('zzz'); assert 'Add \u201cZzz\u201d' in pop.inner_text()
    btn(pop, 'Save section').click(); wait(); shot('sheet-long'); assert p.evaluate('document.documentElement.scrollWidth<=innerWidth'); p.locator('.store-order-dialog button').first.click(); wait()
    assert sorted(text('Snacks')) == ['1 cup rice', 'Granola bars', 'Milk'], text('Snacks'); shot('list')
    ev('openIngredientMaster()'); wait(); cats = p.locator('.ingredient-master-cat-name').all_inner_texts(); assert LONG in cats and 'Bulk bins' in cats, cats
    p.locator('.ingredient-master-cat', has_text='Snacks').locator('.ingredient-master-cat-toggle').click(); wait(); p.wait_for_timeout(400); assert 'Rice' in p.locator('.ingredient-master-cat-items').inner_text(); shot('master')
    # rename and take one item out, from the master list; adding from there; Back closes only the top window
    p.get_by_role('button', name='Edit ' + LONG).click(); wait(); pop.get_by_label('Section name').fill('Snacks'); tick('Milk'); btn(pop, 'Save section').click(); wait()
    assert 'Snacks' in p.locator('.ingredient-master-cat-name').all_inner_texts()
    btn(p.locator('.ingredient-master-dialog'), 'Add a section').click(); wait(); p.go_back(); wait(); assert not pop.count() and p.locator('.ingredient-master-dialog').count()
    btn(p.locator('.ingredient-master-dialog'), 'Cancel').click(); wait(); assert sorted(text('Snacks')) == ['1 cup rice', 'Granola bars'] and 'Milk' in text('Dairy')
    # app sections are renamed with the same pencil
    store(); btn(sheet, 'Edit Pantry').click(); wait(); assert not pop.locator('.grocery-section-items').count() and btn(pop, 'Delete section').count(); shot('rename'); pop.get_by_label('Section name').fill('Snacks'); btn(pop, 'Save section').click(); assert 'already' in pop.inner_text()
    pop.get_by_label('Section name').fill('Dry goods'); btn(pop, 'Save section').click(); wait(); assert 'Dry goods' in sheet.inner_text(); undo(); assert 'Pantry' in heads()
    # drag order works on hers, and the usual order keeps them, before Other
    btn(sheet, 'Move Snacks').focus(); p.keyboard.press('Alt+ArrowUp'); p.wait_for_timeout(150); assert shop()['sections'][-2] != shop()['own'][1]['id']
    btn(sheet, 'Back to the usual order').click(); wait(); assert [s['id'] for s in shop()['own']] == shop()['sections'][-3:-1] and shop()['sections'][-1] == 'other'
    # delete: nothing is lost, and Undo brings it all back
    was = shop(); btn(sheet, 'Edit Snacks').click(); wait(); shot('edit'); btn(pop, 'Delete section').click(); wait(); assert 'back in their usual sections' in toast(); shot('deleted')
    rows = ev("[...document.querySelectorAll('.grocery-aisle .master-grocery-item')].length"); undo(); assert shop() == was, shop(); assert ev("[...document.querySelectorAll('.grocery-aisle .master-grocery-item')].length") == rows
    btn(sheet, 'Edit Snacks').click(); wait(); btn(pop, 'Delete section').click(); wait(); p.locator('.store-order-dialog button').first.click(); wait(); assert 'Snacks' not in heads() and 'Granola bars' in ''.join(p.locator('.grocery-aisle').all_inner_texts()), (heads(), p.locator('.grocery-aisle').all_inner_texts(), shop())
    # kept with the rest of the list on other saves; bad data ignored; by meal has none
    ev("saveIngredientMaster({version:1,rules:10,items:readIngredientMaster().items})"); assert len(shop()['own']) == 1
    ev("saveIngredientMaster({...readIngredientMaster(),shop:{own:[null,{id:'x',name:'A'},{id:'own-1',name:' '},{id:'own-2',name:'Deli'},{id:'own-2',name:'Again'}],moved:{milk:'own-9'}}})"); draw(); assert [s['name'] for s in shop()['own']] == ['Deli'] and shop()['moved'] == {} and 'Deli' in heads() and 'Milk' in text('Dairy')
    # S304: any app section can be deleted (not Other); its items go to Other, also in the master list and when dragged; Undo; it comes back with one tap or by typing its name
    ev("saveIngredientMaster({...readIngredientMaster(),shop:{},catNames:{}})"); ev('saveManualGroceryItems(%s)' % json.dumps(BASE)); draw(); assert 'Milk' in text('Dairy') and shop()['shown'] == [] and shop()['gone'] == []
    store(); btn(sheet, 'Edit Other').click(); wait(); assert not btn(pop, 'Delete section').count(); btn(pop, 'Cancel').click(); wait()
    was = shop(); btn(sheet, 'Edit Dairy & eggs').click(); wait(); assert 'Edit section' in pop.inner_text(); btn(pop, 'Delete section').click(); wait(); assert 'under Other now' in toast(); shot('gone'); assert 'Milk' in text('Other') and 'Dairy & eggs' not in heads() + sheet.locator('.store-order-row > span').all_inner_texts()
    assert btn(sheet, 'Back to the usual order').is_disabled(); undo(); assert shop() == was and 'Milk' in text('Dairy')
    btn(sheet, 'Edit Dairy & eggs').click(); wait(); btn(pop, 'Delete section').click(); wait(); assert ev("groceryMasterSection(readIngredientMaster(),'milk','Milk')") == 'other' and ev("ingredientMasterCategory('milk','Milk')") == 'dairy'
    ev("saveIngredientMaster({version:1,rules:10,items:readIngredientMaster().items})"); assert shop()['gone'] == ['dairy']
    btn(sheet, 'Add a section').click(); wait(); shot('add-back'); btn(pop, 'Put Dairy & eggs on my list').click(); wait(); assert none() and 'Milk' in text('Dairy') and shop()['shown'] == ['dairy']
    btn(sheet, 'Edit Dairy & eggs').click(); wait(); btn(pop, 'Delete section').click(); wait(); btn(sheet, 'Add a section').click(); wait(); pop.get_by_label('Section name').fill('dairy & EGGS'); btn(pop, 'Save section').click(); wait(); assert shop()['gone'] == [] and shop()['own'] == [] and 'Milk' in text('Dairy')
    # an empty app section on the list: from Add a section, or the switch in its window; stays until switched off; takes a dragged item
    btn(sheet, 'Add a section').click(); wait(); btn(pop, 'Put Drinks & alcohol on my list').click(); wait(); assert 'Drinks & alcohol' in heads()
    btn(sheet, 'Edit Oils & vinegars').click(); wait(); keep = pop.get_by_role('switch'); assert not keep.is_checked(); keep.click(force=True); shot('edit-app'); btn(pop, 'Save section').click(); wait(); assert none() and 'Oils & vinegars' in heads(); undo(); assert 'Oils & vinegars' not in heads()
    btn(sheet, 'Edit Drinks & alcohol').click(); wait(); keep = pop.get_by_role('switch'); assert keep.is_checked(); keep.click(force=True); btn(pop, 'Save section').click(); wait(); assert 'Drinks & alcohol' not in heads() and none(); undo(); assert 'Drinks & alcohol' in heads()
    btn(sheet, 'Edit Drinks & alcohol').click(); wait(); pop.get_by_label('Section name').fill('Drinks'); btn(pop, 'Save section').click(); wait(); assert none() and 'Drinks' in heads() and 'drinks' in shop()['shown']
    p.locator('.store-order-dialog button').first.click(); p.wait_for_timeout(900); sect = p.locator('.grocery-aisle[data-aisle=drinks]'); p.evaluate("document.querySelector('.grocery-aisle[data-aisle=drinks]').scrollIntoView({block:'center'})"); shot('empty-app')
    a = p.locator('[data-manual-id=d]').bounding_box(); z = sect.locator('.grocery-fold-toggle').bounding_box()
    p.mouse.move(a['x'] + 90, a['y'] + 20); p.mouse.down(); p.wait_for_timeout(620); p.mouse.move(a['x'] + 90, a['y'] + 30, steps=3); p.mouse.move(z['x'] + 90, z['y'] + z['height'] + 6, steps=6); p.wait_for_timeout(120); p.mouse.up(); wait()
    assert text('Drinks') == ['Milk'] and shop()['moved'] == {'milk': 'drinks'}, (heads(), shop()); shot('dropped-app')
    ev('saveManualGroceryItems([])'); draw(); assert 'Drinks' in heads(), heads()
    # the master grocery list's pencil opens the same window; bad data is ignored
    ev('openIngredientMaster()'); wait(); p.locator('.ingredient-master-cat .ingredient-master-cat-toggle').first.click(); p.wait_for_timeout(500); first = p.locator('.ingredient-master-cat-name').first.inner_text(); btn(p.locator('.ingredient-master-dialog'), 'Edit ' + first).click(); wait(); assert 'Edit section' in pop.inner_text(); btn(pop, 'Delete section').click(); wait(); assert first not in p.locator('.ingredient-master-cat-name').all_inner_texts() and 'Other' in p.locator('.ingredient-master-cat-name').all_inner_texts(); shot('master-gone'); undo(); assert first in p.locator('.ingredient-master-cat-name').all_inner_texts()
    btn(p.locator('.ingredient-master-dialog'), 'Cancel').click(); wait()
    ev("saveIngredientMaster({...readIngredientMaster(),shop:{gone:['other','zzz',3,'dairy'],shown:['dairy','nope','frozen']}})"); assert shop()['gone'] == ['dairy'] and shop()['shown'] == ['frozen']; ev("saveIngredientMaster({...readIngredientMaster(),shop:{gone:'x',shown:{}}})"); assert len(shop()['sections']) == 11 and shop()['shown'] == [], shop(); draw()
    # S312: an ingredient the app does not know can be added to a section; remembered for typed items and recipe wordings, on no list by itself
    ev("saveIngredientMaster({...readIngredientMaster(),shop:{},catNames:{}})"); ev('saveManualGroceryItems(%s)' % json.dumps(BASE)); draw(); master = ev('Object.keys(readIngredientMaster().items)'); find = pop.get_by_label('Search or add an ingredient'); new = pop.locator('.grocery-section-new'); names = lambda: pop.locator('.grocery-section-item-name').all_inner_texts()
    store(); btn(sheet, 'Add a section').click(); wait(); pop.get_by_label('Section name').fill('Bulk'); find.fill('Sliced almonds'); shot('new-word'); assert new.inner_text() == 'Add \u201cSliced almonds\u201d' and not names(); new.click(); assert names()[0] == 'Sliced almonds' and pop.locator('.grocery-section-item input').first.is_checked() and find.input_value() == '' and find.evaluate('e=>e===document.activeElement'); shot('new-added')
    find.fill('2 cups sliced almond'); assert names() == ['Sliced almonds'] and not new.count(); find.fill('alm'); assert names() == ['Sliced almonds'] and new.inner_text() == 'Add \u201cAlm\u201d'; find.fill('MILK'); assert 'Milk' in names() and not new.count(); find.fill('milk pow'); assert new.count()
    find.fill('1 lb  chia seeds'); p.keyboard.press('Enter'); assert set(names()[:2]) == {'Chia seeds', 'Sliced almonds'}, names(); find.fill(LONG + ' ' + LONG); shot('new-long'); assert p.evaluate('document.documentElement.scrollWidth<=innerWidth'); find.fill('chia'); pop.locator('.grocery-section-item input').first.click(); find.fill('')
    btn(pop, 'Save section').click(); wait(); assert list(shop()['moved']) == ['sliced almond'] and shop()['names'] == {'sliced almond': 'Sliced almonds'}, shop()
    assert ev('Object.keys(readIngredientMaster().items)') == master and ev('manualGroceryItems().length') == 5 and text('Bulk') == []
    btn(sheet, 'Edit Bulk').click(); wait(); assert names()[0] == 'Sliced almonds', names(); btn(pop, 'Cancel').click(); wait(); undo(); assert shop()['own'] == [] and shop()['names'] == {}
    btn(sheet, 'Add a section').click(); wait(); pop.get_by_label('Section name').fill('Bulk'); find.fill('Sliced almonds'); new.click(); btn(pop, 'Save section').click(); wait(); p.locator('.store-order-dialog button').first.click(); wait()
    for line in ('sliced almonds', '1/2 cup Sliced Almonds', 'Sliced almond'):
        ev('saveManualGroceryItems(%s)' % json.dumps(BASE + [item('z', line)])); draw(); assert text('Bulk') == [line], (line, heads())
    assert ev("groceryAisle('\u00bd cup sliced almonds, toasted','')") == shop()['own'][0]['id'] and ev("groceryMasterSection(readIngredientMaster(),'sliced almond','sliced almonds')") == shop()['own'][0]['id']; shot('new-list')
    ev("saveIngredientMaster({version:1,rules:10,items:readIngredientMaster().items})"); assert shop()['names'] == {'sliced almond': 'Sliced almonds'}
    p.get_by_role('button', name='More grocery options').click(); p.wait_for_timeout(300); p.get_by_role('button', name='Group by meal', exact=True).click(); wait(); assert not p.locator('.grocery-kept-section').count()
    assert not errors, errors
    c.close(); print('PASS', name)


with sync_playwright() as pw:
    b = pw.chromium.launch()
    for n in sys.argv[1:] or ('index.html', 'meal-rotation-test.html'):
        run(b, n)
    b.close()
