"""v682: Edit groceries pop-up: no pencil, tap name edits, master-list button after a flip.
Run: python3 tests/v682_edit_groceries_master_browser.py
"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402

sb.fixture.HOOK += '''window.h82={open:()=>{const m=meals.find(x=>(x.ingredients||[]).length>1);openTopIngredientChooser(m);return m.name},
 force:(l,on)=>{const st=readIngredientMaster(),k=ingredientMasterKey(l);st.items[k]={...(st.items[k]||{label:l}),on};saveIngredientMaster(st)},
 master:l=>readIngredientMaster().items[ingredientMasterKey(l)]?.on,hint:()=>(typeof testStorage!=='undefined'?testStorage:localStorage).getItem('mrMasterButtonHintV1')};'''


def run(browser, name):
    c, p, errors, prefix = sb.open_page(browser, name)
    p.set_viewport_size({'width': 360, 'height': 740}); p.wait_for_timeout(500)
    p.evaluate("h82.open()"); p.wait_for_timeout(500)
    assert p.locator('.grocery-include-edit').count() == 0, 'no pencils'
    assert p.locator('.grocery-include-master').count() == 0
    row = p.locator('.grocery-include-row').nth(1)
    text = row.locator(':scope > span').last.inner_text()
    sw = row.locator('input.grocery-include-switch')
    was = sw.is_checked()
    p.evaluate("h82.force(%r,%s)" % (text, 'true' if was else 'false'))  # master matches the row before the flip
    sw.click(); p.wait_for_timeout(300)
    master_before = p.evaluate("h82.master(%r)" % text)
    btn = p.locator('.grocery-include-row').nth(1).locator('.grocery-include-master')
    differs = (master_before is not None) and (master_before != (not was))
    assert differs and btn.count() == 1, (text, master_before, was, btn.count())
    if differs:
        assert not p.locator('.grocery-master-hint').is_hidden(), 'tip shows while the master button shows'
        # v689: the bottom tip has its own X; hiding it keeps it hidden, the ? brings it back
        p.locator('.grocery-master-hint .tip-x').click(); p.wait_for_timeout(150)
        assert p.locator('.grocery-master-hint').is_hidden() and p.locator('.tip-restore').is_visible()
        p.locator('.tip-restore').click(); p.wait_for_timeout(150)
        assert p.locator('.grocery-master-hint').is_visible(), 'tip returns with the ?'
        rb = p.locator('.grocery-include-row').nth(1).bounding_box(); hb = p.locator('.grocery-master-hint').bounding_box()
        assert rb['y'] + rb['height'] <= hb['y'] + 1, 'the flipped row is not covered by the tip'
        p.screenshot(path='/tmp/v682-' + name.split('.')[0] + '.png')
        btn.click(); p.wait_for_timeout(400)
        assert p.evaluate("h82.master(%r)" % text) == (not was), 'master follows this choice'
        assert p.locator('.grocery-include-master').count() == 0
        assert p.locator('.grocery-master-hint .tip-x').is_hidden(), 'the confirmation has no X'
        msg = p.locator('.grocery-master-hint').inner_text()
        assert not p.locator('.grocery-master-hint').is_hidden() and 'is now turned ' + ('on' if not was else 'off') in msg and not any(ch.isdigit() for ch in msg), msg
        assert p.locator('.app-toast').count() == 0
        assert p.evaluate("h82.hint()") == '1'
    # tapping the name opens the edit box, and does not flip the switch
    now = p.locator('.grocery-include-row').nth(1).locator('input.grocery-include-switch').is_checked()
    p.locator('.grocery-include-row').nth(1).locator(':scope > span').last.click(); p.wait_for_timeout(400)
    print(p.evaluate("[...document.body.children].filter(e=>e.getClientRects().length).map(e=>e.tagName+'.'+e.className)"))
    assert p.locator('[role=dialog]').count() >= 2, 'edit box opened'
    assert p.locator('.grocery-include-row').nth(1).locator('input.grocery-include-switch').is_checked() == now
    assert not errors, errors
    c.close(); print('PASS', name, 'master button' if differs else '(no master difference for this row)')


with sync_playwright() as pw:
    b = pw.chromium.launch()
    for n in ('index.html', 'meal-rotation-test.html'):
        run(b, n)
    b.close()
