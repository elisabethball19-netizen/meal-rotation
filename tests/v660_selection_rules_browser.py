"""v660: always asks "Clear your selection?" (title icons, +, heart/pin/adjust, Explore); the + editor stays open after Yes; name taps open the recipe and keep the ticks; Explore scrolls into view.
Run: python3 tests/v660_selection_actions_browser.py"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import importlib.util
_argv = sys.argv[:]; sys.argv = sys.argv[:1] + ['/tmp/v660-unused']
_spec = importlib.util.spec_from_file_location('v653t', str(Path(__file__).parent / 'v653_fix_pass_browser.py'))
v653 = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(v653); sys.argv = _argv
sb = v653.sb


def run(browser, name):
    c, p, errors, prefix = sb.open_page(browser, name, width=360)
    ev = p.evaluate
    cat = ev('v16.setup2()'); ev('(c)=>v20.open(c)', cat); p.wait_for_timeout(700)
    card = p.locator('.master-category-card[data-category="%s"]' % cat)
    paused = lambda: card.locator('[data-recipe-section="up-next"] .master-category-meal')
    ticks = lambda: p.locator('.recipe-bulk-check input:checked').count()
    dlg = lambda: p.locator('[role=dialog]:visible').count()
    center = lambda: ev("document.querySelector('.master-explore-section').scrollIntoView({block:'center'})")
    def tick(i):
        paused().nth(i).locator('.recipe-bulk-check .check').evaluate("e=>e.scrollIntoView({block:'center'})"); p.wait_for_timeout(300)
        ev("document.getElementById('topQuickBar')?.classList.remove('show')")  # v663 quick bar can cover rows after a scroll-up
        paused().nth(i).locator('.recipe-bulk-check .check').click(force=True); p.wait_for_timeout(450)
    tick(1)
    # heart/pin/chevron keep ticks and run; (pin on a paused row)
    paused().nth(2).locator('.group-recipe-toggle').click(); p.wait_for_timeout(500)
    card.locator('.group-recipe-expanded .group-inline-actions .inline-personal-action[aria-label$="in recipe"]').click(); p.wait_for_timeout(700)
    # v664: Favorite/Pin/Adjust are card actions now: below the line they only end the selection (no dialog under 3 ticks, action not run)
    assert ticks() == 0 and dlg() == 0, ('pin in the card only clears the selection', ticks(), dlg())
    assert card.locator('.group-recipe-expanded .group-inline-actions .inline-personal-action[aria-label$="in recipe"]').first.get_attribute('aria-label') == 'Pin recipe', 'pin action was not run'
    tick(1)
    # BELOW the line, 1 tick: only clears (Explore does not open)
    open_before = ev("!!document.querySelector('[data-recipe-section=explore] .master-explore-body:not([hidden])')")
    center(); card.locator('.master-explore-section .master-category-group-label').first.click(force=True); p.wait_for_timeout(700)
    assert ticks() == 0 and dlg() == 0 and p.locator('#recipeBulkToolbar').count() == 0, 'below-line tap clears silently'
    assert ev("!!document.querySelector('[data-recipe-section=explore] .master-explore-body:not([hidden])')") == open_before, 'below-line tap does not run the action'
    # ABOVE the line, 1 tick: clears and runs (Settings opens)
    ev("document.querySelector('.group-recipe-expanded .group-recipe-toggle')?.click()"); p.wait_for_timeout(500)
    tick(1); ev('scrollTo(0,500)'); p.wait_for_timeout(300); p.locator('#settings').click(force=True); p.wait_for_timeout(1500)
    assert ev("document.querySelector('.settings-panel,#settingsPanel,[aria-label*=Settings]')?.getBoundingClientRect().top") is None or ev("scrollY") < 250, ('Settings scrolled into view', ev('scrollY'))
    assert ticks() == 0 and ev("document.getElementById('settings')!==null") and p.locator('#settingsPanel,.settings-panel,[aria-label*=Settings]').count() >= 1, 'above-line tap runs the action'
    p.keyboard.press('Escape'); p.wait_for_timeout(500)
    assert p.locator('.recipe-bulk-check').count() > 0, 'unticked boxes are back after the action closes'
    c.close()
    # 3 ticks: dialog; No keeps; Yes below-line only clears
    c, p, errors, prefix = sb.open_page(browser, name, width=360); ev = p.evaluate
    cat = ev('v16.setup2()'); ev('(c)=>v20.open(c)', cat); p.wait_for_timeout(700)
    card = p.locator('.master-category-card[data-category="%s"]' % cat)
    paused = lambda: card.locator('[data-recipe-section="up-next"] .master-category-meal')
    paused().nth(0).locator('.group-recipe-toggle').count()
    for i in range(3): tick(i)
    assert ticks() == 3
    center(); card.locator('.master-explore-section .master-category-group-label').first.click(force=True); p.wait_for_timeout(500)
    assert 'Clear your selection' in p.locator('[role=dialog]').last.inner_text(), '3+ asks'
    p.locator('[role=dialog]').last.locator('button').last.click(); p.wait_for_timeout(400)
    assert ticks() == 3, 'No keeps all three'
    # collapse keeps ticks, no jump
    ev('scrollTo(0,40)'); y0 = ev('scrollY')
    card.locator('[data-recipe-section="up-next"] .master-category-group-label').first.click(); p.wait_for_timeout(700)
    assert ev('document.body.classList.contains("recipe-bulk-select")') and abs(ev('scrollY') - y0) < 4, ('collapse keeps selection, no jump', y0, ev('scrollY'))
    card.locator('[data-recipe-section="up-next"] .master-category-group-label').first.click(); p.wait_for_timeout(700)
    assert ticks() == 3, 'expand shows the same ticks'
    # bulk bar hidden while the recipe is open
    paused().nth(3).locator('.master-category-meal-name').click(); p.wait_for_timeout(800)
    assert ev("getComputedStyle(document.getElementById('recipeBulkToolbar')).visibility") == 'hidden', 'bar hidden behind viewer'
    p.locator('#recipeViewer .recipe-viewer-bar button').first.click(); p.wait_for_timeout(900)
    assert ticks() == 3 and ev("getComputedStyle(document.getElementById('recipeBulkToolbar')).visibility") == 'visible', 'bar back, ticks kept'
    assert not errors, errors
    c.close()
    # Explore opens near mid-screen
    c, p, errors, prefix = sb.open_page(browser, name, width=360); ev = p.evaluate
    cat = ev('v16.setup2()'); ev('(c)=>v20.open(c)', cat); p.wait_for_timeout(700)
    card = p.locator('.master-category-card[data-category="%s"]' % cat)
    card.locator('.master-explore-section .master-category-group-label').first.click(); p.wait_for_timeout(1500)
    top = ev("document.querySelector('.master-explore-section').getBoundingClientRect().top")
    assert 100 < top < 450, ('Explore mid-screen', top)
    # v661: flat group shows the pinned line + caption (index.html only: the single-file test page keeps groupIdentity private)
    if name == 'index.html':
        c, p, errors, prefix = sb.open_page(browser, name, width=360); ev = p.evaluate
        cat = ev('v16.setup2()')
        ev("(c)=>{const v=JSON.parse(localStorage.getItem('mealRotationGroupRotationV1')||'{}');v[groupIdentity(c)]=false;localStorage.setItem('mealRotationGroupRotationV1',JSON.stringify(v))}", cat)
        ev('(c)=>v20.open(c)', cat); p.wait_for_timeout(900)
        assert p.locator('.pin-reorder-caption').count() == 1 and p.locator('.pin-divider-above').count() == 1, 'pinned line + caption in a flat group'
        c.close()
    # v662: the group-header + / pencil / more are tappable while selecting and only end the selection (flat group)
    if name == 'index.html':
        c, p, errors, prefix = sb.open_page(browser, name, width=360); ev = p.evaluate
        cat = ev('v16.setup2()')
        ev("(c)=>{const v=JSON.parse(localStorage.getItem('mealRotationGroupRotationV1')||'{}');v[groupIdentity(c)]=false;localStorage.setItem('mealRotationGroupRotationV1',JSON.stringify(v))}", cat)
        ev('(c)=>v20.open(c)', cat); p.wait_for_timeout(900)
        card = p.locator('.master-category-card[data-category="%s"]' % cat)
        for label in ('Add meal', 'Edit a group'):  # v904: the group pencil moved to the Meal Groups header (ends the selection, then asks which group)
            card.locator('.master-category-meal .recipe-bulk-check .check').first.click(force=True); p.wait_for_timeout(450)
            (card.locator('.master-category-header button[aria-label="Add meal"]') if label == 'Add meal' else p.locator('.master-categories-heading button[aria-label="Edit a group"]')).first.click(); p.wait_for_timeout(800)
            if label != 'Add meal':
                assert p.locator('[aria-label="Edit which group?"]').count() == 1, 'the picker opens once the selection ends'
                p.keyboard.press('Escape'); p.wait_for_timeout(300)
            assert p.locator('.recipe-bulk-check input:checked').count() == 0 and p.locator('#recipeBulkToolbar').count() == 0 and p.locator('#save').count() == 0, ('header icon only ends the selection', label)
            assert p.locator('.recipe-bulk-check').count() > 0, 'boxes are back'
        c.close()
    c.close(); print('PASS', name, 'v660 selection rules')


if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for nm in ('index.html', 'meal-rotation-test.html'):
            run(b, nm)
