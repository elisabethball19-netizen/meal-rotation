"""S301: her own Shopping List sections. Store sections (three dots) and the Master grocery list add, rename and delete them; items picked or dragged in are remembered; deleting a
section sends its items back to their usual ones. Both app files. Run: python3 tests/v1022_own_sections_browser.py"""
import json, sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
sb.fixture.HOOK += "window.h1022={x:src=>eval(src)};"
OUT = Path('/tmp/v1022'); OUT.mkdir(exist_ok=True)
LONG = 'Snacks and lunchbox things from the aisle by the back wall'


def run(browser, name):
    app = name.split('.')[0]; st = 'testStorage' if 'test' in name else 'localStorage'
    c, p, errors, _ = sb.open_page(browser, name, height=740)
    ev = lambda code: p.evaluate('h1022.x(%s)' % json.dumps(code))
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
    def undo(): p.locator('.serving-undo-toast .toast-undo, .serving-undo-toast button', has_text='Undo').first.click(); wait()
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
    assert 'Bulk bins added.' in toast(); names = sheet.locator('.store-order-row > span').all_inner_texts(); assert names[-2:] == ['Bulk bins', 'Other'], names; shot('sheet')
    p.locator('.store-order-dialog button').first.click(); p.wait_for_timeout(900); assert heads()[-2:] == ['Bulk bins', 'Other'], heads(); assert p.locator('.grocery-own-section').evaluate('e=>{const b=e.getBoundingClientRect();return b.top>0&&b.bottom<innerHeight-60}'); assert p.locator('.grocery-own-section .grocery-fold-items').is_visible(); shot('empty')
    p.locator('.grocery-own-section .grocery-fold-toggle').click(); assert not p.locator('.grocery-own-section .grocery-fold-left').inner_text(); p.locator('.grocery-own-section .grocery-fold-toggle').click()
    # drag an item in with the mouse: remembered, and with nothing on the list this week it hides
    p.locator('.grocery-own-section').scroll_into_view_if_needed(); a = p.locator('[data-manual-id=c]').bounding_box(); z = p.locator('.grocery-own-section .grocery-fold-toggle').bounding_box()
    p.mouse.move(a['x'] + 90, a['y'] + 20); p.mouse.down(); p.wait_for_timeout(620); p.mouse.move(a['x'] + 90, a['y'] + 5, steps=3); p.mouse.move(z['x'] + 90, z['y'] + z['height'] + 6, steps=6); p.wait_for_timeout(120); p.mouse.up(); wait()
    shot('dropped'); assert text('Bulk bins') == ['Paper towels'] and 'now goes under Bulk bins.' in toast(), (heads(), text('Bulk bins'))
    ev('saveManualGroceryItems(%s)' % json.dumps(BASE[:2])); draw(); assert 'Bulk bins' not in heads()
    ev('saveManualGroceryItems(%s)' % json.dumps(BASE + [item('q', '3 rolls paper towels')])); draw(); assert 'Paper towels' in text('Bulk bins')
    # pick items while adding; a long name; the master grocery list has it too
    store(); btn(sheet, 'Add a section').click(); wait(); pop.get_by_label('Section name').fill(LONG); tick('Granola bar'); tick('Milk'); pop.get_by_label('Search all ingredients').fill('rice'); p.wait_for_timeout(100); tick('Rice'); shot('pick'); pop.get_by_label('Search all ingredients').fill('zzz'); assert 'No ingredients match' in pop.inner_text()
    btn(pop, 'Save section').click(); wait(); shot('sheet-long'); assert p.evaluate('document.documentElement.scrollWidth<=innerWidth'); p.locator('.store-order-dialog button').first.click(); wait()
    assert sorted(text('Snacks')) == ['1 cup rice', 'Granola bars', 'Milk'], text('Snacks'); shot('list')
    ev('openIngredientMaster()'); wait(); cats = p.locator('.ingredient-master-cat-name').all_inner_texts(); assert LONG in cats and 'Bulk bins' in cats, cats
    p.locator('.ingredient-master-cat', has_text='Snacks').locator('.ingredient-master-cat-toggle').click(); wait(); p.wait_for_timeout(400); assert 'Rice' in p.locator('.ingredient-master-cat-items').inner_text(); shot('master')
    # rename and take one item out, from the master list; adding from there; Back closes only the top window
    p.get_by_role('button', name='Rename ' + LONG).click(); wait(); pop.get_by_label('Section name').fill('Snacks'); tick('Milk'); btn(pop, 'Save section').click(); wait()
    assert 'Snacks' in p.locator('.ingredient-master-cat-name').all_inner_texts()
    btn(p.locator('.ingredient-master-dialog'), 'Add a section').click(); wait(); p.go_back(); wait(); assert not pop.count() and p.locator('.ingredient-master-dialog').count()
    btn(p.locator('.ingredient-master-dialog'), 'Cancel').click(); wait(); assert sorted(text('Snacks')) == ['1 cup rice', 'Granola bars'] and 'Milk' in text('Dairy')
    # app sections are renamed with the same pencil
    store(); btn(sheet, 'Edit Pantry').click(); wait(); assert not pop.locator('.grocery-section-items').count() and not btn(pop, 'Delete section').count(); shot('rename'); pop.get_by_label('Section name').fill('Snacks'); btn(pop, 'Save section').click(); assert 'already' in pop.inner_text()
    pop.get_by_label('Section name').fill('Dry goods'); btn(pop, 'Save section').click(); wait(); assert 'Dry goods' in sheet.inner_text(); undo(); assert 'Pantry' in sheet.inner_text()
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
    p.get_by_role('button', name='Group by meal', exact=True).click(); wait(); assert not p.locator('.grocery-own-section').count()
    assert not errors, errors
    c.close(); print('PASS', name)


with sync_playwright() as pw:
    b = pw.chromium.launch()
    for n in sys.argv[1:] or ('index.html', 'meal-rotation-test.html'):
        run(b, n)
    b.close()
