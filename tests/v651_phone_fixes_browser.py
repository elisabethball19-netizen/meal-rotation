"""v651: one-time meal Edit groceries drops the 'whenever X is scheduled' line; One-time add edit pop-up has a trash:
active for lines she typed there, greyed (toast) for the recipe's own lines.
Run: python3 tests/v651_phone_fixes_browser.py [shots-dir]"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import importlib.util
_argv = sys.argv[:]; sys.argv = sys.argv[:1] + ['/tmp/v650-unused']
_spec = importlib.util.spec_from_file_location('v650t', str(Path(__file__).parent / 'v650_phone_fixes_browser.py'))
v650 = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(v650); sys.argv = _argv
sb = v650.sb
SHOTS = Path(sys.argv[1] if len(sys.argv) > 1 else '/tmp/v651'); SHOTS.mkdir(parents=True, exist_ok=True)
sb.fixture.HOOK += r'''window.v19={oneTimeAdd:()=>{openAddRecipeToGroceries(meals.find(x=>x.name==='Shrimp Tacos'));return 0},setup:()=>{const m=meals.find(x=>x.cat===cats[0]&&x.rotation);m.name='Shrimp Tacos';m.ingredients=['White corn tortillas','1 lb shrimp (medium or large)','1/2 tsp sea salt'];persist();openMasterCategories(m.cat);return m.id}};'''

def run(browser, name):
    c, p, errors, prefix = sb.open_page(browser, name, width=360)
    ev = p.evaluate; tag = 'test' if 'test' in name else 'app'
    ev('v13.left()'); ev('v19.setup()'); p.wait_for_timeout(900)
    row = p.locator('.master-category-meal', has_text='Shrimp Tacos').first
    row.locator('.group-recipe-toggle').click(); p.wait_for_timeout(700)
    ev("v19.oneTimeAdd()"); p.wait_for_timeout(600)  # v823: the row button is gone; the window remains for spice mixes
    d = p.locator('.add-to-groceries-dialog')
    d.locator('.add-to-groceries-new input').fill('Limes'); d.locator('.add-to-groceries-new button').click(); p.wait_for_timeout(300)
    rows = d.locator('.recipe-bulk-choice')
    # recipe line: greyed trash + toast, pop-up stays
    rows.first.locator('.add-to-groceries-text').click(); p.wait_for_timeout(300)
    ed = p.locator('[role=dialog][aria-label="Edit ingredient"]')
    assert ed.locator('.grocery-delete-locked').count() == 1 and ed.locator('[aria-label="Save ingredient"]').count() == 1
    ed.locator('.grocery-delete-locked').click(force=True); p.wait_for_timeout(300)
    assert 'Delete this ingredient in your recipe editor.' in p.locator('#aiToast').inner_text() and ed.count() == 1
    p.screenshot(path=str(SHOTS / (tag + '-1-recipe-line.png')))
    ed.locator('[aria-label="Cancel"]').click(); p.wait_for_timeout(200)
    # typed line: active trash removes it
    n = rows.count(); rows.last.locator('.add-to-groceries-text').click(); p.wait_for_timeout(300)
    ed = p.locator('[role=dialog][aria-label="Edit ingredient"]')
    assert ed.locator('.grocery-delete-locked').count() == 0 and ed.locator('[aria-label="Delete ingredient"]').count() == 1
    p.screenshot(path=str(SHOTS / (tag + '-2-typed-line.png')))
    ed.locator('[aria-label="Delete ingredient"]').click(); p.wait_for_timeout(300)
    assert d.locator('.recipe-bulk-choice').count() == n - 1
    p.screenshot(path=str(SHOTS / (tag + '-3-after.png')))
    assert not errors, errors
    c.close(); print('PASS', name, 'v651')

if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for nm in ('index.html', 'meal-rotation-test.html'):
            run(b, nm)
