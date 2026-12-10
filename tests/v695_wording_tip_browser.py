"""v695: Edit grocery item note has an X (hide/restore); the 'also update the recipe' message has none."""
import re, sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402
src = (Path(__file__).parent / 'followup126_browser.py').read_text()
sb.fixture.HOOK += re.search(r"fixture\.HOOK\+='''(.*?)'''", src, re.S).group(1)
sb.fixture.HOOK += '''window.h95={open:()=>{const line=[...getMasterGroceryItems().values()][0];openGroceryTextEditor({...line,contributions:[line.contributions[0]]},()=>{})},hidden:()=>JSON.stringify(readHiddenTips())};'''


def run(b, name):
    c, p, errors, prefix = sb.open_page(b, name)
    p.set_viewport_size({'width': 360, 'height': 740})
    p.evaluate('follow126.seed()'); p.wait_for_timeout(500); p.evaluate('follow126.grocery()'); p.wait_for_timeout(400)
    p.evaluate('h95.open()'); p.wait_for_timeout(400)
    note = p.locator('.recipe-bulk-dialog p.muted, [role=dialog] p.muted').filter(has_text='Changes apply only').first
    assert note.is_visible() and note.locator('.tip-x').is_visible()
    note.locator('.tip-x').click(); p.wait_for_timeout(200)
    assert note.is_hidden() and p.locator('.tip-restore').is_visible()
    assert 'grocery-wording-note' in p.evaluate('h95.hidden()')
    p.locator('.tip-restore').click(); p.wait_for_timeout(200)
    assert note.is_visible()
    sw = p.locator('[role=dialog] input[role=switch], [role=dialog] .preference-switch').first
    if sw.count():
        sw.evaluate("e=>{e.checked=true;e.dispatchEvent(new Event('change'))}"); p.wait_for_timeout(200)
        n2 = p.locator('[role=dialog] p.muted').filter(has_text='Also changes').first
        assert n2.is_visible() and n2.locator('.tip-x').is_visible(), 'recipe message has an X'
        n2.locator('.tip-x').click(); p.wait_for_timeout(200)
        assert n2.is_hidden() and p.locator('.tip-restore').is_visible()
        p.locator('.tip-restore').click(); p.wait_for_timeout(200)
        assert n2.is_visible()
    assert not errors, errors
    c.close(); print('PASS', name)


with sync_playwright() as pw:
    br = pw.chromium.launch()
    for n in ('index.html', 'meal-rotation-test.html'):
        run(br, n)
    br.close()
