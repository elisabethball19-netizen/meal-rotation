"""S284 (v987): as one list, the Shopping List goes by store section (the master grocery list's sections, order and names). Typed items, trip food and guest snacks
join their sections; Restock keeps its own heading at the end; grouped by meal is unchanged. Both app files. Run: python3 tests/v987_store_sections_browser.py"""
import json, sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
sb.fixture.HOOK += "window.h987={x:src=>eval(src)};"
OUT = Path('/tmp/v987'); OUT.mkdir(exist_ok=True)
LONG = 'Boneless skinless chicken thighs from the family pack, about 3 lbs'


def run(browser, name):
    app = name.split('.')[0]; st = 'testStorage' if 'test' in name else 'localStorage'
    c, p, errors, _ = sb.open_page(browser, name)
    ev = lambda code: p.evaluate('h987.x(%s)' % json.dumps(code))
    put = lambda k, v: ev("%s.setItem('%s','%s')" % (st, k, v))
    def draw(): ev("showTop=true;allMealsActive=false;aiTabActive=false;groceryTabActive=true;editId=null;renderList({readOnly:true})"); p.wait_for_timeout(100)
    heads = lambda: p.locator('.grocery-aisle > h3').all_inner_texts()
    def rows(cat): return [t.split('\n')[0].strip() for t in p.locator('.grocery-aisle[data-aisle=%s] .grocery-ingredient-name, .grocery-aisle[data-aisle=%s] .manual-grocery-text > span:first-child' % (cat, cat)).all_inner_texts()]
    item = lambda i, text, **k: dict({'id': i, 'text': text, 'checked': False}, **k)
    def typed(*items): ev('saveManualGroceryItems(%s)' % json.dumps(list(items))); draw()
    put('mealRotationShoppingLinksV1', 'walmart'); put('mealRotationGroceryViewV1', 'combined'); draw()
    assert heads() == ['Meat & seafood', 'Pantry'] and rows('meat') == ['1 lb chicken'] and rows('pantry') == ['1 cup rice'], (heads(), rows('meat'))
    typed(item('a', 'Paper towels'), item('b', 'Milk'), item('c', 'Strawberry'), item('d', LONG), item('e', 'Cracker', event={'kind': 'company', 'id': 'v', 'name': 'People'}), item('f', 'Tortilla chips', event={'kind': 'trip', 'id': 't', 'name': 'Lake Tahoe'}))
    assert heads() == ['Produce', 'Meat & seafood', 'Dairy & eggs', 'Pantry', 'Other'], heads()
    assert rows('produce') == ['Strawberry'] and rows('meat') == ['1 lb chicken', LONG] and rows('pantry') == ['1 cup rice', 'Cracker', 'Tortilla chips'] and rows('other') == ['Paper towels']
    assert not p.get_by_text('Additional items', exact=True).count() and not p.locator('.manual-grocery-edit:visible').count()
    assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
    p.screenshot(path=str(OUT / (app + '.png')), full_page=True)
    # every row's tick box and store icon stand in one column
    cols = p.evaluate("()=>['input[type=checkbox]','.grocery-shopping-link'].map(q=>new Set([...document.querySelectorAll('.grocery-aisle .master-grocery-item')].map(r=>Math.round(r.querySelector(q).getBoundingClientRect().left))).size)")
    assert cols == [1, 1], cols
    # tapping a typed name edits it, and its new words choose the section
    p.locator('[data-manual-id=a] .manual-grocery-text > span').first.click(); p.locator('[role=dialog] .manual-grocery-field').fill('Frozen peas'); p.get_by_role('button', name='Save grocery item').click(); p.wait_for_timeout(300)
    assert rows('frozen') == ['Frozen peas'] and 'Other' not in heads()
    # hiding checked items takes an emptied section's heading away
    p.locator('[data-manual-id=a] input').click(); p.wait_for_timeout(150); assert rows('frozen') == ['Frozen peas']
    p.get_by_role('button', name='Hide checked groceries').click(); p.wait_for_timeout(300); assert 'Frozen' not in heads()
    p.get_by_role('button', name='Show checked groceries').click(); p.wait_for_timeout(300); assert 'Frozen' in heads()
    # S285: the eye shows only while something is ticked, live, without moving the filter; what is hidden can always come back
    eye, funnel = p.locator('.grocery-title-actions > .top-action-icon'), p.locator('.grocery-choose-meals')
    for view in ('Group by meal', 'Show as one list'):
        assert eye.is_visible(); at = funnel.bounding_box()['x']
        p.locator('[data-manual-id=a] input').click(); p.wait_for_timeout(150); assert eye.is_hidden() and funnel.bounding_box()['x'] == at, view
        p.locator('.master-grocery-item:not(.manual-grocery-item) input').first.click(); p.wait_for_timeout(150); assert eye.is_visible(), view
        eye.click(); p.wait_for_timeout(300); assert eye.get_attribute('aria-label') == 'Show checked groceries' and eye.is_visible()
        draw(); assert eye.is_visible(), 'still there after coming back to the page'
        eye.click(); p.wait_for_timeout(300); p.locator('.master-grocery-item:not(.manual-grocery-item) input:checked').first.click(); p.wait_for_timeout(150); assert eye.is_hidden()
        p.locator('[data-manual-id=a] input').click(); p.wait_for_timeout(150); assert eye.is_visible()
        p.get_by_role('button', name='More grocery options').click(); p.wait_for_timeout(300); p.get_by_role('button', name=view, exact=True).click(); p.wait_for_timeout(300)
    # everything ticked and hidden: the eye stays to bring it back
    ev('groceryMenuState.tickAll(true)'); p.wait_for_timeout(200); eye.click(); p.wait_for_timeout(300); assert not heads() and eye.is_visible(); p.screenshot(path=str(OUT / (app + '-all-hidden.png')))
    eye.click(); p.wait_for_timeout(300); assert heads(); ev('groceryMenuState.tickAll(false)'); p.wait_for_timeout(200); assert eye.is_hidden()
    # her own section name, from the master grocery list
    ev("saveIngredientMaster({...readIngredientMaster(),catNames:{dairy:'Fridge'}})"); draw(); assert heads()[2] == 'Fridge', heads()
    ev("saveIngredientMaster({...readIngredientMaster(),catNames:{}})")
    # rewording a recipe item keeps it in its section
    p.locator('.grocery-ingredient-name', has_text='1 lb chicken').click(); p.wait_for_timeout(150)
    p.locator('.grocery-source-edit:visible').click(); p.locator('[role=dialog] .manual-grocery-field').fill('1 lb the good stuff'); p.locator('[role=dialog]').get_by_role('button', name='Save').first.click(); p.wait_for_timeout(300)
    assert rows('meat')[0].endswith('the good stuff'), rows('meat')
    # grouped by meal: no store sections, typed items under Additional items
    p.get_by_role('button', name='More grocery options').click(); p.wait_for_timeout(300); p.get_by_role('button', name='Group by meal', exact=True).click(); p.wait_for_timeout(300)
    assert not p.locator('.grocery-aisle').count() and p.get_by_text('Additional items', exact=True).is_visible() and p.locator('.grocery-meal-section').count() > 0
    p.get_by_role('button', name='More grocery options').click(); p.wait_for_timeout(300); p.get_by_role('button', name='Show as one list', exact=True).click(); p.wait_for_timeout(300); assert p.locator('.grocery-aisle').count()
    # nothing at all, or typed items only
    typed(); ev("saveGroceryPeriod('none')"); draw(); assert not heads()
    typed(item('z', 'Bananas')); assert heads() == ['Produce']
    assert not errors, errors
    c.close(); print('PASS', name)


with sync_playwright() as pw:
    b = pw.chromium.launch()
    for n in ('index.html', 'meal-rotation-test.html'):
        run(b, n)
    b.close()
