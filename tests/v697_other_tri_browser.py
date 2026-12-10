"""v697: Add to groceries uses the three-position toggle too."""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402
sb.fixture.HOOK += '''window.h98={open:()=>{const m=meals.find(x=>(x.ingredients||[]).length>1);m.ingredients=['1 cup rice','1 lb chicken','2 tbsp olive oil','1 tsp paprika'];persist();openAddRecipeToGroceries(m,1)}};'''


def run(b, name):
    c, p, errors, prefix = sb.open_page(b, name)
    p.set_viewport_size({'width': 360, 'height': 740}); p.wait_for_timeout(400)
    p.evaluate('h98.open()'); p.wait_for_timeout(400)
    tri = p.locator('.add-to-groceries-all')
    assert tri.count() == 1 and p.locator('.add-to-groceries-edit').count() == 0, 'no pencil in One-time add'
    p.locator('.add-to-groceries-text').first.click(); p.wait_for_timeout(300)
    assert p.locator('[aria-label="Edit ingredient"]').count() == 1, 'tapping the name opens the edit box'
    p.locator('[aria-label="Edit ingredient"]').get_by_role('button', name='Cancel').click(); p.wait_for_timeout(300)
    sw = p.locator('.add-to-groceries-list input[type=checkbox]')
    n = sw.count(); st = lambda: tri.get_attribute('data-state')
    sw.nth(0).evaluate("e=>{if(!e.checked)e.click()}"); sw.nth(1).evaluate("e=>{if(e.checked)e.click()}"); p.wait_for_timeout(200)
    assert st() == 'mixed', st()
    before = [p.locator('.add-to-groceries-list input[type=checkbox]').nth(i).is_checked() for i in range(n)]
    tri.click(); p.wait_for_timeout(250); assert st() == 'on'
    tri.click(); p.wait_for_timeout(250); assert st() == 'off'
    tri.click(); p.wait_for_timeout(250); assert st() == 'mixed'
    assert [p.locator('.add-to-groceries-list input[type=checkbox]').nth(i).is_checked() for i in range(n)] == before
    p.screenshot(path='/tmp/v697-add-' + name.split('.')[0] + '.png')
    assert not errors, errors
    c.close(); print('PASS', name)


with sync_playwright() as pw:
    br = pw.chromium.launch()
    for n in ('index.html', 'meal-rotation-test.html'):
        run(br, n)
    br.close()

# the sides Edit groceries pop-up
sb.fixture.HOOK += '''window.h99={open:()=>openSimpleSideGroceries({name:'Garlic bread',ingredients:[{text:'1 loaf bread'},{text:'4 tbsp butter'},{text:'2 cloves garlic',off:true}]},()=>{})};'''


def run_side(b, name):
    c, p, errors, prefix = sb.open_page(b, name)
    p.set_viewport_size({'width': 360, 'height': 740}); p.wait_for_timeout(400)
    p.evaluate('h99.open()'); p.wait_for_timeout(400)
    tri = p.locator('[aria-label="Edit groceries"] button[aria-label="Turn all ingredients on or off"]')
    assert tri.count() == 1 and tri.get_attribute('data-state') == 'mixed'
    tri.click(); p.wait_for_timeout(250); assert tri.get_attribute('data-state') == 'on'
    tri.click(); p.wait_for_timeout(250); assert tri.get_attribute('data-state') == 'off'
    tri.click(); p.wait_for_timeout(250); assert tri.get_attribute('data-state') == 'mixed'
    p.screenshot(path='/tmp/v697-side-' + name.split('.')[0] + '.png')
    assert not errors, errors
    c.close(); print('PASS side', name)


with sync_playwright() as pw:
    br = pw.chromium.launch()
    for n in ('index.html', 'meal-rotation-test.html'):
        run_side(br, n)
    br.close()
