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
    dlg = p.get_by_role('dialog', name='Edit groceries')
    assert dlg.count() == 1 and 'Choose which ingredients' in dlg.inner_text()
    before = p.evaluate('hwi.tempIngredients()'); assert before and len(before) >= 2, before
    assert p.evaluate('hwi.tempSel()') == before
    dlg.get_by_placeholder('Add an ingredient').fill('fresh basil'); dlg.get_by_role('button', name='Add', exact=True).click(); p.wait_for_timeout(200)
    before = before + ['fresh basil']
    first = dlg.locator('input.grocery-include-switch').first
    first.click(); dlg.get_by_label('Save', exact=True).click(); p.wait_for_timeout(600)
    assert p.evaluate('hwi.tempIngredients()') == before, 'ingredient list unchanged'
    sel = p.evaluate('hwi.tempSel()'); assert sel is not None and 'fresh basil' in sel and len(sel) == len(before) - 1, (sel, before)
    assert not errors, errors
    c.close()
    print('PASS', name, 'v465/v466 one-time card Edit recipe + groceries only', flush=True)


if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
        for n in ['index.html', 'meal-rotation-test.html']:
            run(b, n)
        b.close()
