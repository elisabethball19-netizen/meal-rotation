"""v659: always asks "Clear your selection?" (title icons, +, heart/pin/adjust, Explore); the + editor stays open after Yes; name taps open the recipe and keep the ticks; Explore scrolls into view.
Run: python3 tests/v659_selection_actions_browser.py"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import importlib.util
_argv = sys.argv[:]; sys.argv = sys.argv[:1] + ['/tmp/v659-unused']
_spec = importlib.util.spec_from_file_location('v653t', str(Path(__file__).parent / 'v653_fix_pass_browser.py'))
v653 = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(v653); sys.argv = _argv
sb = v653.sb


def run(browser, name):
    c, p, errors, prefix = sb.open_page(browser, name, width=360)
    ev = p.evaluate
    cat = ev('v16.setup2()'); ev('(c)=>v20.open(c)', cat); p.wait_for_timeout(700)
    card = p.locator('.master-category-card[data-category="%s"]' % cat)
    rows = lambda: card.locator('[data-recipe-section="up-next"] .master-category-meal')
    ticks = lambda: p.locator('.recipe-bulk-check input:checked').count()
    def tick(i):
        rows().nth(i).locator('.recipe-bulk-check .check').check(force=True); p.wait_for_timeout(500)
    tick(1)
    for sel_ in ('#settings', '#undo', '#help'):
        ev('scrollTo(0,0)'); p.locator(sel_).click(force=True); p.wait_for_timeout(400)
        assert 'Clear your selection' in p.locator('[role=dialog]').last.inner_text(), ('prompt', sel_)
        p.locator('[role=dialog]').last.locator('button').last.click(); p.wait_for_timeout(300)
        assert ticks() == 1, ('No keeps ticks', sel_)
    # + on In rotation: Yes -> editor stays open
    card.locator('[data-recipe-section="rotation"] .group-section-add').first.click(); p.wait_for_timeout(400)
    assert 'Clear your selection' in p.locator('[role=dialog]').last.inner_text(), 'prompt for +'
    p.locator('[role=dialog]').last.locator('button').first.click(); p.wait_for_timeout(1500)
    assert p.locator('#save').count() == 1 and p.locator('#save').is_visible(), 'new-meal editor stays open'
    p.close(); c.close()
    # name tap keeps ticks
    c, p, errors, prefix = sb.open_page(browser, name, width=360); ev = p.evaluate
    cat = ev('v16.setup2()'); ev('(c)=>v20.open(c)', cat); p.wait_for_timeout(700)
    card = p.locator('.master-category-card[data-category="%s"]' % cat)
    rows = lambda: card.locator('[data-recipe-section="up-next"] .master-category-meal')
    tick(1)
    rows().nth(3).locator('.master-category-meal-name').click(); p.wait_for_timeout(900)
    assert p.locator('#recipeViewer').count() == 1 and ev("document.body.classList.contains('recipe-bulk-select')"), 'name opens the recipe, selection stays'
    p.locator('#recipeViewer .recipe-viewer-bar button').first.click(); p.wait_for_timeout(1000)
    assert ticks() == 1, 'ticks survive closing the recipe'
    # heart/pin prompt
    rows().nth(2).locator('.group-recipe-toggle').click(); p.wait_for_timeout(500)
    card.locator('.group-recipe-expanded .group-row-actions .recipe-up-next-star').click(); p.wait_for_timeout(400)
    assert 'Clear your selection' in p.locator('[role=dialog]').last.inner_text(), 'pin asks first'
    p.locator('[role=dialog]').last.locator('button').first.click(); p.wait_for_timeout(800)
    assert ticks() == 0, 'Yes clears'
    assert not errors, errors
    c.close(); print('PASS', name, 'v659 selection actions')


if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for nm in ('index.html', 'meal-rotation-test.html'):
            run(b, nm)
