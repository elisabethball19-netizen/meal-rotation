"""v688: dismissible tips: X hides, ? restores that screen only, choice survives reopening, Settings/onboarding untouched.
Run: python3 tests/v688_dismissible_tips_browser.py
"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402

sb.fixture.HOOK += '''window.h88={open:()=>{const m=meals.find(x=>(x.ingredients||[]).length>1);openTopIngredientChooser(m)},hidden:()=>JSON.stringify(readHiddenTips()),master:()=>openIngredientMaster(),
 scale:()=>{const m=meals.find(x=>(x.ingredients||[]).length>1);openRecipeScaleDialog?openRecipeScaleDialog(m):0}};'''


def run(browser, name):
    c, p, errors, prefix = sb.open_page(browser, name)
    p.set_viewport_size({'width': 360, 'height': 740}); p.wait_for_timeout(500)
    p.evaluate("h88.open()"); p.wait_for_timeout(400)
    assert p.locator('.grocery-purpose-note').is_visible() and p.locator('.grocery-save-note').is_visible()
    assert p.locator('.tip-restore').is_hidden(), 'no ? before anything is hidden'
    p.screenshot(path='/tmp/v688-before-' + name.split('.')[0] + '.png')
    p.locator('.grocery-purpose-note .tip-x').click(); p.wait_for_timeout(200)
    assert p.locator('.grocery-purpose-note').is_hidden() and p.locator('.grocery-save-note').is_hidden(), 'both lines hide together'
    assert p.locator('.tip-restore').is_visible()
    p.screenshot(path='/tmp/v688-hidden-' + name.split('.')[0] + '.png')
    assert 'edit-groceries-purpose' in p.evaluate("h88.hidden()")
    # reopening keeps it hidden; the ? is there; tapping ? restores
    p.get_by_role('button', name='Cancel').last.click(); p.wait_for_timeout(500)
    p.evaluate("h88.open()"); p.wait_for_timeout(400)
    assert p.locator('.grocery-purpose-note').is_hidden() and p.locator('.tip-restore').is_visible(), 'stays hidden after reopening'
    p.locator('.tip-restore').click(); p.wait_for_timeout(200)
    assert p.locator('.grocery-purpose-note').is_visible() and p.locator('.grocery-save-note').is_visible() and p.locator('.tip-restore').is_hidden()
    assert p.evaluate("h88.hidden()") == '{}'
    # another screen is not affected by hiding this one
    p.locator('.grocery-purpose-note .tip-x').click(); p.get_by_role('button', name='Cancel').last.click(); p.wait_for_timeout(500)
    p.evaluate("h88.master()"); p.wait_for_timeout(500)
    assert p.locator('.ingredient-master-intro').is_visible() and p.locator('.tip-restore').is_hidden(), 'Master list tips untouched'
    assert not errors, errors
    c.close(); print('PASS', name)


with sync_playwright() as pw:
    b = pw.chromium.launch()
    for n in ('index.html', 'meal-rotation-test.html'):
        run(b, n)
    b.close()
