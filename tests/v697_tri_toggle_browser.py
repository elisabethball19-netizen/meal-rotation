"""v697: Edit groceries select-all/none pair is one three-position toggle (mixed in the middle)."""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402
sb.fixture.HOOK += '''window.h97={open:()=>{const m=meals.find(x=>(x.ingredients||[]).length>1);m.ingredients=['1 cup rice','1 lb chicken','2 tbsp olive oil','1 tsp paprika'];persist();openTopIngredientChooser(m)}};'''


def run(b, name):
    tag = name.split('.')[0]
    c, p, errors, prefix = sb.open_page(b, name)
    p.set_viewport_size({'width': 360, 'height': 740}); p.wait_for_timeout(400)
    p.evaluate('h97.open()'); p.wait_for_timeout(400)
    tri = p.locator('.grocery-tri-toggle')
    assert tri.count() == 1 and p.get_by_label('Select all', exact=True).count() == 0
    sw = lambda: p.locator('.grocery-include-row input[type=checkbox]')
    n = sw().count(); assert n >= 3
    # make it mixed on purpose
    sw().nth(0).evaluate("e=>{if(!e.checked)e.click()}"); sw().nth(1).evaluate("e=>{if(e.checked)e.click()}"); p.wait_for_timeout(200)
    st = lambda: tri.get_attribute('data-state')
    counts = lambda: sum(1 for i in range(sw().count()) if sw().nth(i).is_checked())
    assert st() == 'mixed', st()
    before = [sw().nth(i).is_checked() for i in range(n)]
    p.screenshot(path='/tmp/v697-mixed-' + tag + '.png')
    tri.click(); p.wait_for_timeout(250); assert st() == 'on' and counts() == n
    p.screenshot(path='/tmp/v697-on-' + tag + '.png')
    tri.click(); p.wait_for_timeout(250); assert st() == 'off' and counts() == 0
    p.screenshot(path='/tmp/v697-off-' + tag + '.png')
    tri.click(); p.wait_for_timeout(250); assert st() == 'mixed'
    assert [sw().nth(i).is_checked() for i in range(n)] == before, 'third tap restores the earlier selection'
    # flipping a row clears the saved selection: tap on, flip one off -> mixed
    tri.click(); p.wait_for_timeout(200); sw().nth(0).evaluate("e=>e.click()"); p.wait_for_timeout(250)
    assert st() == 'mixed'
    assert not errors, errors
    c.close(); print('PASS', name)


with sync_playwright() as pw:
    br = pw.chromium.launch()
    for n in ('index.html', 'meal-rotation-test.html'):
        run(br, n)
    br.close()
