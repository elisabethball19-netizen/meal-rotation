"""v657: selecting a meal changes nothing on screen except the tick: chevrons stay on every row and still expand/collapse,
Explore bar / sort / + buttons stay (muted, inert); page height is unchanged by a tick.
Run: python3 tests/v657_stable_selection_browser.py"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import importlib.util
_argv = sys.argv[:]; sys.argv = sys.argv[:1] + ['/tmp/v657-unused']
_spec = importlib.util.spec_from_file_location('v653t', str(Path(__file__).parent / 'v653_fix_pass_browser.py'))
v653 = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(v653); sys.argv = _argv
sb = v653.sb


def run(browser, name):
    c, p, errors, prefix = sb.open_page(browser, name, width=360)
    ev = p.evaluate
    cat = ev('v16.setup2()'); ev('(c)=>v20.open(c)', cat); p.wait_for_timeout(700)
    card = p.locator('.master-category-card[data-category="%s"]' % cat)
    rows = card.locator('[data-recipe-section="up-next"] .master-category-meal')
    h0 = ev('()=>Math.round(document.querySelector(".master-category-card").getBoundingClientRect().height)')
    sec = lambda: ev('''()=>({explore:!!document.querySelector('.master-explore-section'),plus:document.querySelectorAll('.group-section-add').length,sort:document.querySelectorAll('.group-section-sort').length})''')
    before = sec()
    rows.nth(1).locator('.recipe-bulk-check .check').check(force=True); p.wait_for_timeout(700)
    after = sec(); h1 = ev('()=>Math.round(document.querySelector(".master-category-card").getBoundingClientRect().height)')
    assert before == after, ('nothing comes or goes on tick', before, after)
    assert abs(h0 - h1) <= 2, ('card height unchanged', h0, h1)
    # v658: muted, but tapping asks to clear the selection (No keeps it, Yes clears and carries on)
    ticks = lambda: p.locator('.recipe-bulk-check input:checked').count()
    for sel_ in ('.group-section-sort', '.master-search-meals'):
        card.locator(sel_).first.click(force=True) if sel_ == '.group-section-sort' else p.locator(sel_).first.click(force=True)
        p.wait_for_timeout(400)
        dlg = p.locator('[role=dialog]').last
        assert 'Clear your selection' in dlg.inner_text(), ('prompt for ' + sel_)
        dlg.locator('button').last.click(); p.wait_for_timeout(400)
        assert ticks() == 1, ('No keeps the selection', sel_)
    for i in range(rows.count()):
        assert rows.nth(i).locator('.group-recipe-toggle').first.is_visible(), ('chevron on every row while selecting', i)
    rows.nth(2).locator('.group-recipe-toggle').click(); p.wait_for_timeout(600)
    assert card.locator('.group-recipe-expanded').count() == 1 and p.locator('.recipe-bulk-check input:checked').count() == 1, 'expand keeps the tick'
    card.locator('.group-recipe-expanded .group-recipe-toggle').first.click(); p.wait_for_timeout(600)
    assert card.locator('.group-recipe-expanded').count() == 0 and p.locator('.recipe-bulk-check input:checked').count() == 1, 'collapse keeps the tick'
    card.locator('.group-section-sort').first.click(force=True); p.wait_for_timeout(400)
    p.locator('[role=dialog]').last.locator('button').first.click(); p.wait_for_timeout(900)
    assert ticks() == 0 and p.locator('#recipeBulkToolbar').count() == 0, 'Yes clears the selection and carries on'
    assert p.locator('[role=dialog],.sheet-overlay,.modal-overlay').count() >= 1, 'the tapped action ran (sort menu opened)'
    assert not errors, errors
    c.close(); print('PASS', name, 'v657 stable selection')


if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for nm in ('index.html', 'meal-rotation-test.html'):
            run(b, nm)
