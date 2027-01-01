"""S457: several items at once in Add grocery item, separated by commas: what counts as a comma between items, the switch 'Add as 2 separate items' (on; off = one item), Repeat weekly for each, one Undo and Redo, X,
each item at its own store, a picked store for all, Edit grocery item untouched. Both app files at 360px. Run: python3 tests/v1214_several_items_browser.py (shots in /tmp/v1214)"""
import json, sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
sb.fixture.HOOK += "window.h1214={x:src=>eval(src)};"
OUT = Path('/tmp/v1214'); OUT.mkdir(exist_ok=True)
LONG = 'Boneless skinless chicken thighs from the family pack (about 3 lbs, frozen), 12 eggs, sourdough bread, 2 cartons unsweetened oat milk, paper towels'


def run(browser, name):
    app = name.split('.')[0]
    c, p, errors, _ = sb.open_page(browser, name, height=740); p.set_default_timeout(6000)
    ev = lambda code: p.evaluate('h1214.x(%s)' % json.dumps(code)); wait = lambda ms=250: p.wait_for_timeout(ms)
    shot = lambda n: (wait(), p.screenshot(path=str(OUT / f'{app}-{n}.png')))
    texts = lambda: ev('manualGroceryItems().map(i=>i.text)'); repeats = lambda: ev('regularGroceryItems().map(i=>i.name)')
    split = lambda t: ev('groceryTypedItems(%s)' % json.dumps(t))
    for text, want in {'milk': ['milk'], 'milk, eggs,bread': ['milk', 'eggs', 'bread'], ' milk ,, eggs, ': ['milk', 'eggs'], 'milk,': ['milk'], ',': [], '': [], '1,000 plates': ['1,000 plates'], '10,000 plates, cups': ['10,000 plates', 'cups'],
                       'cheese (brie, feta), ham': ['cheese (brie, feta)', 'ham'], 'cheese (brie, ham': ['cheese (brie', 'ham'], 'milk, eggs, and bread': ['milk', 'eggs', 'bread'], 'milk, and': ['milk', 'and'], 'half and half, eggs': ['half and half', 'eggs']}.items():
        assert split(text) == want, (text, split(text))
    ev("saveManualGroceryItems([]);groceryTabActive=true;showTop=true;allMealsActive=false;aiTabActive=false;editId=null;renderList({readOnly:true})"); wait()
    field = p.locator('.manual-grocery-field'); split_switch = p.get_by_role('switch', name='separate items'); repeat = p.get_by_role('switch', name='Repeat weekly')
    save = lambda: (p.get_by_role('button', name='Save grocery item').click(), wait(300)); cancel = lambda: (p.get_by_role('button', name='Cancel', exact=True).click(), wait(300))
    start = lambda text='': (ev('openManualGroceryEditor()'), wait(300), field.fill(text), wait(100))
    shut = lambda: not p.locator('[role=dialog]').count()
    start(); assert not split_switch.count(); shot('empty')
    field.press_sequentially('milk'); assert not split_switch.count(); y = repeat.bounding_box()['y']
    field.press_sequentially(', eggs'); assert 'Add as 2 separate items' in p.locator('[role=dialog]').inner_text() and split_switch.is_checked() and repeat.bounding_box()['y'] == y; shot('two')
    y = split_switch.bounding_box()['y']; split_switch.uncheck(force=True); assert split_switch.bounding_box()['y'] == y and 'Add as 2 separate items' in p.locator('[role=dialog]').inner_text(); field.press('End'); field.press_sequentially(', ham'); assert split_switch.get_attribute('aria-label') == 'Add as 3 separate items' and not split_switch.is_checked(); shot('off')
    field.fill('milk'); assert not split_switch.count(); field.fill('milk, eggs'); assert split_switch.is_checked(); cancel(); assert texts() == [] and shut()
    # X leaves nothing; the check adds each, one Undo takes all of them back, Redo brings them again
    steps = ev('history.length'); start(LONG); shot('long'); assert p.evaluate('document.documentElement.scrollWidth') <= 360; save(); assert len(texts()) == 5 and texts()[1] == '12 eggs' and shut() and repeats() == [] and ev('history.length') == steps + 1, texts()
    shot('list'); p.locator('#undo').click(); wait(); assert texts() == []; p.locator('#redo').click(); wait(); assert len(texts()) == 5; p.locator('#undo').click(); wait()
    # Repeat weekly for each, taken back too; Enter saves; kept as one
    start('milk, eggs'); repeat.check(force=True); field.press('Enter'); wait(300); assert texts() == repeats() == ['milk', 'eggs']
    assert ev('new Set(manualGroceryItems().map(i=>i.regularId)).size') == 2 and ev('manualGroceryItems().every(i=>regularGroceryItems().some(r=>r.id===i.regularId&&r.name===i.text))')
    p.locator('#undo').click(); wait(); assert texts() == repeats() == []; p.locator('#redo').click(); wait(); assert texts() == repeats() == ['milk', 'eggs']; p.locator('#undo').click(); wait()
    start('chicken, boneless'); split_switch.uncheck(force=True); save(); assert texts() == ['chicken, boneless']
    start(' , '); save(); assert not shut(); cancel()
    # Edit keeps its commas and has no such switch
    ev('openManualGroceryEditor(manualGroceryItems()[0])'); wait(300); assert field.input_value() == 'chicken, boneless' and not split_switch.count(); field.fill('chicken, skinless'); save(); assert texts() == ['chicken, skinless']
    # stores: each at its usual one; a picked one for all; on a store's own tab all go there
    at = lambda t: ev('groceryStoresFor([{text:%s}])[0]' % json.dumps(t))
    ev("(()=>{const s=groceryShop();saveGroceryShop({...s,stores:{...s.stores,list:[{id:'store-0',name:'WinCo'},{id:'store-1',name:'Costco'}]}});saveManualGroceryItems([]);renderList({readOnly:true})})()"); wait()
    costco = p.get_by_role('radio', name='Costco'); start('paper towels'); costco.check(force=True); save(); assert at('paper towels') == 'store-1' and at('milk') == 'store-0'
    start('milk, paper towels'); assert not costco.is_checked() and p.locator('.grocery-store-pick .grocery-section-label').inner_text() == 'Store'; shot('stores'); save(); assert at('paper towels') == 'store-1' and at('milk') == 'store-0'
    start('milk, paper towels, batteries'); costco.check(force=True); assert 'Always at Costco' in p.locator('.grocery-store-pick').inner_text(); save(); assert [at(t) for t in ('milk', 'batteries', 'paper towels')] == ['store-1'] * 3
    p.locator('#undo').click(); wait(); assert at('milk') == 'store-0' and at('paper towels') == 'store-1'
    p.locator('.grocery-store-tabs [role=tab]', has_text='Costco').click(); wait(); start('paper towels, soap, rice'); assert costco.is_checked(); save(); assert at('soap') == at('rice') == at('paper towels') == 'store-1'
    start('napkins, cups'); p.get_by_role('switch', name='Always at').uncheck(force=True) if p.get_by_role('switch', name='Always at').count() else p.locator('.grocery-store-week input').uncheck(force=True); save()
    assert at('napkins') == at('cups') == 'store-1' and ev("groceryStoresFor([{text:'cups'}],{any:true})[0]") == 'store-0'
    assert not errors, errors; c.close(); print('PASS', app)


if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path='/opt/pw-browsers/chromium')
        for name in ('index.html', 'meal-rotation-test.html'): run(b, name)
        b.close()
