"""Expanded week card: heart, Needs adjusting and Scale sit under More until used once, then stay visible.
Run: python3 tests/card_more_menu_browser.py
"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402

sb.fixture.HOOK += '''window.cm={home:()=>{showMealPlanTabs=true;showTop=true;allMealsActive=false;groceryTabActive=false;render()}};'''


def run(browser, name):
    c, p, errors, prefix = sb.open_page(browser, name)
    p.evaluate("localStorage.removeItem('mealRotationCardControlsUsedV1')")
    p.evaluate('cm.home()'); p.wait_for_timeout(300)
    p.locator('#list .plan-card-disclosure, #list [aria-label^="Meal actions for"]').first.click(); p.wait_for_timeout(400)
    card = p.locator('#list .week-meal-card, #list .plan-card').first
    labels = lambda: p.locator('.shared-meal-action-grid:visible button').all_inner_texts()
    assert 'Scale' not in labels() and 'More' in ' '.join(labels()), labels()
    # v666: Favorite and Adjust are labeled buttons in the grid (never beside the name); More holds only Scale until used
    assert any(l.strip().endswith('Favorite') for l in labels()) and 'Adjust' in labels(), labels()
    assert p.locator('.expanded-name-heart').count() == 0 and p.locator('.expanded-name-needs').count() == 0
    sb.shot(p, name, 'more-closed')
    p.get_by_role('button', name='More', exact=True).first.click(); p.wait_for_timeout(300)
    opts = p.locator('.compact-meal-dialog button.meal-option-row').all_inner_texts()
    assert [o.split(chr(10))[0] for o in opts] == ['Scale'], opts
    sb.shot(p, name, 'more-open')
    p.get_by_role('button', name='Close more options').click(); p.wait_for_timeout(300)
    p.locator('.shared-meal-action-grid:visible button').filter(has_text=__import__('re').compile(r'^\s*Favorite\s*$')).first.click(); p.wait_for_timeout(500)
    assert 'Unfavorite' in p.locator('.shared-meal-action-grid:visible button').all_inner_texts(), 'favorite toggled from the grid'
    assert not errors, errors
    c.close()
    print('PASS', name, 'Favorite and Adjust in the grid; More holds Scale')


with sync_playwright() as pw:
    b = pw.chromium.launch()
    for n in ('index.html', 'meal-rotation-test.html'):
        run(b, n)
    b.close()
