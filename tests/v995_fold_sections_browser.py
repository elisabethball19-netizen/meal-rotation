"""S290 (v995): every Shopping List section heading (store sections, Additional items, Restock) opens and closes its items, open by default. A closed one says how
many are left; adding or rewording an item opens its section; Expand / Collapse all do them all. Both app files. Run: python3 tests/v995_fold_sections_browser.py"""
import json, sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
sb.fixture.HOOK += "window.h995={x:src=>eval(src)};"
OUT = Path('/tmp/v995'); OUT.mkdir(exist_ok=True)


def run(browser, name):
    app = name.split('.')[0]; st = 'testStorage' if 'test' in name else 'localStorage'
    c, p, errors, _ = sb.open_page(browser, name)
    ev = lambda code: p.evaluate('h995.x(%s)' % json.dumps(code))
    def draw(): ev("showTop=true;allMealsActive=false;aiTabActive=false;groceryTabActive=true;editId=null;renderList({readOnly:true})"); p.wait_for_timeout(100)
    def leave(): ev("groceryTabActive=false;renderList({readOnly:true})"); p.wait_for_timeout(100)
    item = lambda i, text, **k: dict({'id': i, 'text': text, 'checked': False}, **k)
    fold = lambda key: p.locator('.grocery-fold[data-fold-key="section:%s"]' % key)
    toggle = lambda key: fold(key).locator('.grocery-fold-toggle')
    def tap(key): toggle(key).click(); p.wait_for_timeout(100)
    opened = lambda key: (toggle(key).get_attribute('aria-expanded') == 'true', fold(key).locator('.grocery-fold-items').is_visible())
    left = lambda key: fold(key).locator('.grocery-fold-left').inner_text() if fold(key).locator('.grocery-fold-left').is_visible() else None
    def menu(label=None):
        p.get_by_role('button', name='More grocery options').click(); p.wait_for_timeout(250)
        off = {x: p.get_by_role('button', name=x, exact=True).is_disabled() for x in ('Expand all', 'Collapse all')}
        if label: p.get_by_role('button', name=label, exact=True).click()
        else: p.get_by_role('button', name='Close grocery options').click()
        p.wait_for_timeout(300); return off
    ev("%s.setItem('mealRotationShoppingLinksV1','walmart');%s.setItem('mealRotationGroceryViewV1','combined');%s.setItem('sharedHandoffV1:restock',JSON.stringify({app:'task-planner',version:1,writtenAt:'2026-11-01T00:00:00Z',items:[{id:'s1',name:'Dish soap',since:5,bought:false,at:0}]}))" % (st, st, st))
    ev("saveIngredientMaster({...readIngredientMaster(),catNames:{pantry:'Pantry shelves along the far back wall of the big store'}})")
    ev('saveManualGroceryItems(%s)' % json.dumps([item('a', 'Milk'), item('b', 'Bananas'), item('c', 'Cilantro')])); draw()
    keys = p.locator('.grocery-fold').evaluate_all('x=>x.map(e=>e.dataset.foldKey.slice(8))')
    assert keys[:4] == ['produce', 'meat', 'dairy', 'pantry'] and keys[-1] == 'restock', keys
    for k in keys: assert opened(k) == (True, True) and left(k) is None, k
    assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
    p.screenshot(path=str(OUT / (app + '-open.png')))
    # one 44px heading each; the heading stays put when it closes; chevron ends where the page's right-hand icons do
    boxes = p.locator('.grocery-fold-toggle').evaluate_all('x=>x.map(e=>e.getBoundingClientRect().height)'); assert min(boxes) >= 44, boxes
    at = toggle('produce').bounding_box(); tap('produce'); assert toggle('produce').bounding_box() == at
    assert opened('produce') == (False, False) and left('produce') == '2 left' and opened('dairy') == (True, True)
    p.screenshot(path=str(OUT / (app + '-closed.png')))
    # stays closed after ticking elsewhere, leaving the page, and swapping views; ticks inside count
    p.locator('[data-manual-id=a] input').click(); p.wait_for_timeout(150); assert opened('produce') == (False, False)
    leave(); draw(); assert opened('produce') == (False, False)
    tap('dairy'); assert left('dairy') == 'All ticked'; tap('dairy')
    tap('produce'); p.locator('[data-manual-id=b] input').click(); p.wait_for_timeout(150); tap('produce'); assert left('produce') == '1 left'
    # the eye with a closed section, and back
    p.get_by_role('button', name='Hide checked groceries').click(); p.wait_for_timeout(300); assert left('produce') == '1 left' and not fold('dairy').count()
    p.get_by_role('button', name='Show checked groceries').click(); p.wait_for_timeout(300); assert fold('dairy').count() and opened('produce') == (False, False)
    # a recipe item keeps its own open recipe names inside a section that closes and opens
    p.locator('.grocery-ingredient-name').first.click(); p.wait_for_timeout(100); shown = p.locator('.grocery-recipe-source:visible').count(); assert shown
    tap('meat'); tap('meat'); assert p.locator('.grocery-recipe-source:visible').count() == shown; p.locator('.grocery-ingredient-name').first.click()
    # adding opens the section it lands in; so does rewording into it; others stay as they are
    tap('dairy'); p.get_by_role('button', name='Add grocery item').click(); p.locator('[role=dialog] .manual-grocery-field').fill('Strawberries'); p.get_by_role('button', name='Save grocery item').click(); p.wait_for_timeout(400)
    assert opened('produce') == (True, True) and fold('produce').get_by_text('Strawberries').is_visible() and opened('dairy') == (False, False)
    p.locator('[data-manual-id=c] .manual-grocery-text > span').first.click(); p.locator('[role=dialog] .manual-grocery-field').fill('Sour cream'); p.get_by_role('button', name='Save grocery item').click(); p.wait_for_timeout(400)
    assert opened('dairy') == (True, True) and fold('dairy').get_by_text('Sour cream').is_visible()
    # keyboard
    toggle('restock').focus(); p.keyboard.press('Enter'); assert opened('restock') == (False, False) and left('restock') == '1 left'; p.keyboard.press('Enter'); assert opened('restock') == (True, True)
    # Collapse all / Expand all: sections first, then the recipe names
    menu('Collapse all'); assert not p.locator('.grocery-fold-items:visible').count(); p.screenshot(path=str(OUT / (app + '-all-closed.png')))
    assert menu('Expand all') == {'Expand all': False, 'Collapse all': True}
    assert p.locator('.grocery-fold-items:visible').count() == p.locator('.grocery-fold').count() and not p.locator('.grocery-recipe-source:visible').count()
    assert menu('Expand all') == {'Expand all': False, 'Collapse all': False}; assert p.locator('.grocery-recipe-source:visible').count()
    assert menu()['Expand all']; menu('Collapse all'); menu('Expand all'); assert not p.locator('.grocery-recipe-source:visible').count()
    # by meal: Additional items and Restock fold the same way, with the meals
    p.get_by_role('button', name='More grocery options').click(); p.wait_for_timeout(300); p.get_by_role('button', name='Group by meal', exact=True).click(); p.wait_for_timeout(300)
    assert not p.locator('.grocery-aisle').count() and opened('additional') == (True, True) and opened('restock') == (True, True)
    p.screenshot(path=str(OUT / (app + '-by-meal.png')), full_page=True)
    tap('additional'); assert opened('additional') == (False, False)
    p.get_by_role('button', name='Add grocery item').click(); p.locator('[role=dialog] .manual-grocery-field').fill('Napkins'); p.get_by_role('button', name='Save grocery item').click(); p.wait_for_timeout(400); assert opened('additional') == (True, True)
    menu('Collapse all'); assert not p.locator('.grocery-fold-items:visible,.grocery-meal-section .master-grocery-item:visible').count()
    menu('Expand all'); assert opened('restock') == (True, True) and p.locator('.grocery-meal-section .master-grocery-item:visible').count() and menu()['Expand all']
    # typed items only, and everything closed: a fresh start opens all again
    p.get_by_role('button', name='More grocery options').click(); p.wait_for_timeout(300); p.get_by_role('button', name='Show as one list', exact=True).click(); p.wait_for_timeout(300); menu('Collapse all')
    ev("saveGroceryPeriod('none')"); draw(); assert left('dairy') and not p.locator('.grocery-fold-items:visible').count()
    assert not errors, errors
    c.close(); print('PASS', name)


with sync_playwright() as pw:
    b = pw.chromium.launch()
    for n in ('index.html', 'meal-rotation-test.html'):
        run(b, n)
    b.close()
