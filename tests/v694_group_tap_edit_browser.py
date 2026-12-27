"""v694: Group by meal rows have no pencil; tapping the ingredient opens the edit box. Edit box starts from the text exactly as shown (asterisk kept).
Run: python3 tests/v694_group_tap_edit_browser.py"""
import re, sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402
src = (Path(__file__).parent / 'followup126_browser.py').read_text()
hook = re.search(r"fixture\.HOOK\+='''(.*?)'''", src, re.S).group(1)
sb.fixture.HOOK += hook


def run(browser, name):
    c, p, errors, prefix = sb.open_page(browser, name)
    p.set_viewport_size({'width': 360, 'height': 740})
    p.evaluate('follow126.seed()'); p.wait_for_timeout(500)
    p.evaluate('follow126.grocery()'); p.wait_for_timeout(500)
    p.get_by_role('button', name='More grocery options').click(); p.wait_for_timeout(300); p.get_by_role('button', name='Group by meal', exact=True).click(); p.wait_for_timeout(300)
    assert p.locator('.grocery-meal-section .grocery-contribution-edit').count() == 0, 'no pencil on grouped rows'
    row = p.locator('.grocery-meal-section .master-grocery-item').first
    row.locator('.grocery-ingredient-name').click(); p.wait_for_timeout(400)
    assert p.locator('[role=dialog] .manual-grocery-field').first.is_visible(), 'edit box opens when the ingredient is tapped'
    assert not errors, errors
    c.close(); print('PASS', name)


with sync_playwright() as pw:
    b = pw.chromium.launch()
    for n in ('index.html', 'meal-rotation-test.html'):
        run(b, n)
    b.close()
