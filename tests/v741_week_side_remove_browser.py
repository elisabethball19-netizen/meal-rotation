"""v741 (S72): no 'Always serve' switch on the week card; X removes the side from the recipe (this week and later), Undo brings it back.
Run: python3 tests/v741_week_side_remove_browser.py"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import v731_side_scroll_browser as base  # noqa: E402,F401  (reuses its fixture hook; its run() is not called on import)
sb = base.sb
with sync_playwright() as pw:
    b = pw.chromium.launch()
    for name in ['index.html', 'meal-rotation-test.html']:
        c, p, errors, prefix = sb.open_page(b, name); p.set_viewport_size({'width': 360, 'height': 740})
        base_ev = p.evaluate; base_ev('ia.setup()'); p.wait_for_timeout(700)
        card = p.locator('.plan-meal-card').filter(has_text='Salsa Roja').first
        card.locator('.plan-card-toggle, .plan-expand, button[aria-expanded]').first.evaluate('e=>e.click()'); p.wait_for_timeout(500)
        card.locator('.side-arrow-toggle').first.evaluate('e=>e.click()'); p.wait_for_timeout(500)
        assert p.locator('.side-always-toggle').count() == 0, 'no Always switch'
        p.locator('.inline-side-trash').first.evaluate('e=>e.click()'); p.wait_for_timeout(700)
        assert p.locator('.plan-meal-card').filter(has_text='Salsa Roja').count() == 0 or p.locator('.inline-side-row').count() == 0, 'side removed'
        undo = p.locator('.serving-undo-toast .toast-undo')
        assert undo.count() == 1, 'Undo offered'; undo.first.evaluate('e=>e.click()'); p.wait_for_timeout(700)
        assert p.locator('.plan-meal-card').filter(has_text='Salsa Roja').count() >= 1, 'Undo restores the side'
        assert not [e for e in errors if 'Failed to load resource' not in e], errors
        c.close(); print('PASS', name, flush=True)
