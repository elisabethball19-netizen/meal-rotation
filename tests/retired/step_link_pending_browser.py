"""v476: step-link picker. Save/Cancel stay reachable; editor check applies pending picks; editor X asks first.
Run: python3 tests/step_link_pending_browser.py"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402
import recipe_sync_matching_browser as rs  # noqa: E402,F401
import part3a_step_chips_browser as pc  # noqa: E402

sb.fixture.HOOK += '''window.splT={links:()=>JSON.stringify(meals.find(m=>m.id===2).ingredientStepLinks||[]),editing:()=>editId!==null,dirty:()=>editorHasPendingChanges()};'''


def open_picker(p):
    p.evaluate('([i,s])=>sync6.fixture(i,s)', [pc.ING, pc.STEPS])
    p.evaluate('sync6.pick()'); p.evaluate('sync6.editor()')
    p.get_by_role('button', name='Show ingredients by step').click(); p.wait_for_timeout(300)  # v808: the full-page editor opens on the text box
    pc.chip(p, 'Cilantro').click()
    pick = p.locator('.step-chip-picker'); assert pick.is_visible()
    return pick


def run(browser, name):
    c, p, errors, prefix = sb.open_page(browser, name)
    p.set_viewport_size({'width': 390, 'height': 640})
    before = p.evaluate('1')
    pick = open_picker(p)
    # Save/Cancel inside the picker are visible without scrolling to the bottom
    box = pick.locator('.step-chip-actions .iconbtn').first.bounding_box()
    assert box and box['y'] + box['height'] <= 640, box
    # Pick step 3 too, then tap the EDITOR's check instead of the picker's: links must be saved
    pick.locator('input[type=checkbox]').nth(0).check()
    links_before = p.evaluate('splT.links()')
    p.locator('#save').click(); p.wait_for_timeout(800)
    assert p.evaluate('splT.links()') != links_before, 'pending picker choice was applied on save'
    assert '"' in p.evaluate('splT.links()')
    # An unsaved pick counts as a pending change (outside tap / Back show the unsaved-changes prompt)
    pick = open_picker(p)
    assert not p.evaluate('splT.dirty()')
    pick.locator('input[type=checkbox]').nth(1).check()
    assert p.evaluate('splT.dirty()'), 'pending picker choice counts as unsaved'
    assert not errors, errors
    c.close()
    print('PASS', name, 'v476 step-link pending picks', flush=True)


if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
        for n in ['index.html', 'meal-rotation-test.html']:
            run(b, n)
        b.close()
