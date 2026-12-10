"""v694: Edit groceries edit box starts from the row text, asterisk included, so it can be removed."""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402
sb.fixture.HOOK += '''window.h94={open:()=>{const m=meals.find(x=>(x.ingredients||[]).length>1);m.ingredients=[...m.ingredients,'1 tsp chicken stock powder*'];persist();openTopIngredientChooser(m)}};'''


def run(b, name):
    c, p, errors, prefix = sb.open_page(b, name)
    p.set_viewport_size({'width': 360, 'height': 740}); p.wait_for_timeout(400)
    p.evaluate('h94.open()'); p.wait_for_timeout(400)
    row = p.locator('.grocery-include-row', has_text='chicken stock powder')
    row.locator('span', has_text='chicken stock powder').last.click(); p.wait_for_timeout(400)
    field = p.locator('[aria-label="Edit ingredient"] input, [aria-label="Edit ingredient"] textarea').first
    assert field.input_value() == '1 tsp chicken stock powder*', field.input_value()
    field.fill('1 tsp chicken stock powder')
    p.locator('[aria-label="Edit ingredient"] button').first.click(); p.wait_for_timeout(400)
    assert p.locator('.grocery-include-row', has_text='chicken stock powder').first.inner_text().strip().endswith('powder'), 'asterisk gone from the row'
    assert not errors, errors
    c.close(); print('PASS', name)


with sync_playwright() as pw:
    br = pw.chromium.launch()
    for n in ('index.html', 'meal-rotation-test.html'):
        run(br, n)
    br.close()
