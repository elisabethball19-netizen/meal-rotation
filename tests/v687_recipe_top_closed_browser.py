"""v687: the recipe top always opens closed, even if it was left expanded.
Run: python3 tests/v687_recipe_top_closed_browser.py
"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402

sb.fixture.HOOK += '''window.h87={open:()=>{const m=meals.find(x=>(x.steps||x.instructions||[]).length||x.ingredients?.length);openRecipeViewer(m)},
 collapsed:()=>recipeViewer.cover.classList.contains('recipe-header-collapsed'),expand:()=>toggleRecipeHeaderCollapse(false),close:()=>closeRecipeViewer()};'''


def run(browser, name):
    c, p, errors, prefix = sb.open_page(browser, name)
    p.wait_for_timeout(500)
    p.evaluate("h87.open()"); p.wait_for_timeout(400)
    assert p.evaluate("h87.collapsed()"), 'opens closed'
    p.evaluate("h87.expand()"); assert not p.evaluate("h87.collapsed()")
    p.evaluate("h87.close()"); p.wait_for_timeout(400)
    p.evaluate("h87.open()"); p.wait_for_timeout(400)
    assert p.evaluate("h87.collapsed()"), 'opens closed again after being left expanded'
    assert not errors, errors
    c.close(); print('PASS', name)


with sync_playwright() as pw:
    b = pw.chromium.launch()
    for n in ('index.html', 'meal-rotation-test.html'):
        run(b, n)
    b.close()
