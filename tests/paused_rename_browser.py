"""v597: 'Not in rotation' is now 'Paused'; Pause/Resume in select mode; + on the In rotation / Paused bars.
Run: python3 tests/paused_rename_browser.py
"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402

sb.fixture.HOOK += '''window.gp={pauseOne:()=>{const m=meals.find(x=>x.cat==='Rice'&&x.rotation);m.rotation=false;persist();render()},open:()=>{showTop=false;masterCategoriesView=true;render()},names:()=>meals.filter(m=>m.cat==='Rice').map(m=>[String(m.id),m.name,recipeStatus(m)]),draft:()=>{const m=meals.find(x=>x.id===newRecipeDraftId);return m&&{cat:m.cat,rotation:m.rotation,checked:document.getElementById('rotation')?.checked}}};'''


def run(browser, name):
    c, p, errors, prefix = sb.open_page(browser, name)
    p.evaluate('gp.open()'); p.wait_for_timeout(400)
    p.locator('.master-category-header').first.click(); p.wait_for_timeout(500)
    header = p.locator('.master-category-card').first.locator('.master-category-header')
    assert header.get_by_role('button', name='Add meal').count() == 0, 'no + on a group with In rotation / Paused bars'
    names = p.locator('.master-category-group-label .master-recipe-section-name').all_inner_texts()
    assert names[0] == 'In rotation' and (len(names) == 1 or names[1] == 'Paused'), names
    # + on the In rotation bar: new recipe starts with Add to rotation on
    p.locator('.master-recipe-section[data-recipe-section="rotation"] .group-section-add').click(); p.wait_for_timeout(700)
    d = p.evaluate('gp.draft()'); assert d and d['checked'] is True and d['rotation'] is True, d
    c.close()
    c, p, errors, prefix = sb.open_page(browser, name)
    p.evaluate('gp.open()'); p.wait_for_timeout(400)
    p.locator('.master-category-header').first.click(); p.wait_for_timeout(500)
    # select mode: Pause moves the selected meals, Resume brings them back
    before = p.evaluate('gp.names()'); rot = [n for n in before if n[2] == 'rotation']
    p.locator('.master-recipe-section[data-recipe-section="rotation"] .group-section-organize:not(.group-section-add)').click(); p.get_by_role('button', name='Move or copy meals').click(); p.wait_for_timeout(400)
    bar = p.locator('.recipe-bulk-actions')
    assert [t.strip() for t in bar.locator('button').all_inner_texts()] == ['Move', 'Pause', 'Delete', 'Done']
    assert bar.get_by_role('button', name='Pause').is_disabled()
    p.locator('.recipe-bulk-check input').nth(0).check(); p.wait_for_timeout(200)
    bar.get_by_role('button', name='Pause').click(); p.wait_for_timeout(600)
    after = p.evaluate('gp.names()')
    assert sum(1 for n in after if n[2] == 'up-next') == sum(1 for n in before if n[2] == 'up-next') + 1, (before, after)
    p.locator('.recipe-bulk-actions button:has-text("Done")').click(); p.wait_for_timeout(300)
    names = p.locator('.master-category-group-label .master-recipe-section-name').all_inner_texts()
    assert 'Paused' in names, names
    p.locator('.master-recipe-section[data-recipe-section="up-next"] .group-section-organize:not(.group-section-add)').click()
    assert 'Resume meals' in p.locator('.compact-meal-dialog button.meal-option-row').all_inner_texts()
    p.get_by_role('button', name='Move or copy meals').click(); p.wait_for_timeout(400)
    p.locator('.recipe-bulk-check input').nth(0).check(); p.wait_for_timeout(200)
    bar = p.locator('.recipe-bulk-actions')
    assert [t.strip() for t in bar.locator('button').all_inner_texts()] == ['Move', 'Resume', 'Delete', 'Done']
    bar.get_by_role('button', name='Resume').click(); p.wait_for_timeout(600)
    back = p.evaluate('gp.names()')
    assert sum(1 for n in back if n[2] == 'up-next') == sum(1 for n in before if n[2] == 'up-next'), back
    assert not errors, errors
    c.close()
    # v599: opening the other subgroup ends the action; checked meals ask first
    c, p, errors, prefix = sb.open_page(browser, name)
    p.evaluate('gp.pauseOne()'); p.evaluate('gp.open()'); p.wait_for_timeout(300)
    p.locator('.master-category-header').first.click(); p.wait_for_timeout(500)
    sec_r = p.locator('.master-recipe-section[data-recipe-section="rotation"]'); sec_p = p.locator('.master-recipe-section[data-recipe-section="up-next"]')
    assert sec_p.count() == 1
    if True:
        p.locator('.master-recipe-section[data-recipe-section="rotation"] .group-section-organize:not(.group-section-add)').click(); p.get_by_role('button', name='Move or copy meals').click(); p.wait_for_timeout(400)
        p.locator('.recipe-bulk-check input').nth(0).check(); p.wait_for_timeout(200)
        p.locator('.master-recipe-section[data-recipe-section="up-next"] .master-category-group-label').first.click(); p.wait_for_timeout(400)
        assert p.locator('[role=dialog]:has-text("Clear your selection?")').count() == 1
        p.get_by_role('button', name='No').click(); p.wait_for_timeout(300)
        assert p.locator('#recipeBulkToolbar').count() == 1, 'No keeps selecting'
        p.locator('.master-recipe-section[data-recipe-section="up-next"] .master-category-group-label').first.click(); p.wait_for_timeout(400)
        p.get_by_role('button', name='Yes').click(); p.wait_for_timeout(500)
        assert p.locator('#recipeBulkToolbar').count() == 0, 'Yes ends the mode'
    assert not errors, errors
    c.close()
    print('PASS', name, 'v597 Paused rename, + on bars, Pause/Resume in select mode')


with sync_playwright() as pw:
    b = pw.chromium.launch()
    for n in ('index.html', 'meal-rotation-test.html'):
        run(b, n)
    b.close()
