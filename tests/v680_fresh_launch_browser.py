"""v680: fresh launch opens the Meals tab; the remembered screen is ignored on a fresh launch (a reload still restores it).
Run: python3 tests/v680_fresh_launch_browser.py
"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402

sb.fixture.HOOK += '''window.h80={v:()=>[showTop,groceryTabActive,allMealsActive],last:()=>savedLastView().view};'''


def run(browser, name):
    c, p, errors, prefix = sb.open_page(browser, name)
    p.wait_for_timeout(400)
    p.get_by_role('button', name='Groceries').last.click(); p.wait_for_timeout(500)
    assert p.evaluate("h80.v()[1]")
    assert p.evaluate("h80.last()") == 'grocery'  # the screen is still remembered; only a fresh launch ignores it
    url = p.url
    p.evaluate("sessionStorage.clear()")
    p.goto(url); p.wait_for_timeout(1000)
    assert p.evaluate("h80.v()") == [True, False, False], 'fresh launch should open Meals'
    assert not errors, errors
    c.close(); print('PASS', name)


with sync_playwright() as pw:
    b = pw.chromium.launch()
    for n in ('index.html', 'meal-rotation-test.html'):
        run(b, n)
    b.close()
