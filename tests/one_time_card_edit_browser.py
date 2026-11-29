"""v465: Edit recipe on an expanded one-time meal card opens the one-time meal editor.
Run: python3 tests/one_time_card_edit_browser.py"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402
import how_was_it_browser  # noqa: E402,F401


def run(browser, name):
    c, p, errors, prefix = sb.open_page(browser, name)
    p.evaluate('hwi.on()')
    # Turn the first scheduled meal into a one-time meal, then open its card and tap Edit recipe
    p.evaluate('hwi.makeTemp()')
    p.evaluate("()=>{const b=[...document.querySelectorAll('.shared-meal-action-grid button')].find(x=>/Edit recipe/.test(x.getAttribute('aria-label')||x.textContent));b.click()}"); p.wait_for_timeout(500)
    dlg = p.get_by_role('dialog')
    assert p.get_by_role('dialog', name='Edit one-time meal').count() == 1, 'one-time editor dialog expected'
    c.close()
    c, p, errors, prefix = sb.open_page(browser, name)
    p.evaluate('hwi.on()'); p.evaluate('hwi.makeTemp()')
    # Edit groceries: groceries-only dialog, saves the ingredient lines to the one-time meal
    p.evaluate("()=>{const b=[...document.querySelectorAll('.shared-meal-action-grid button')].find(x=>/Edit groceries/.test(x.getAttribute('aria-label')||x.textContent));b.click()}"); p.wait_for_timeout(500)
    assert p.locator('.recipe-bulk-dialog, [role=dialog]').filter(has_text='one ingredient per line').count() >= 1
    ta = p.get_by_label('Ingredients'); ta.fill('2 cups rice\n1 lb pork\n\n  salt  ')
    p.get_by_label('Save groceries').click(); p.wait_for_timeout(500)
    assert p.evaluate('hwi.tempIngredients()') == ['2 cups rice', '1 lb pork', 'salt'], p.evaluate('hwi.tempIngredients()')
    assert not errors, errors
    c.close()
    print('PASS', name, 'v465/v466 one-time card Edit recipe + groceries only', flush=True)


if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
        for n in ['index.html', 'meal-rotation-test.html']:
            run(b, n)
        b.close()
