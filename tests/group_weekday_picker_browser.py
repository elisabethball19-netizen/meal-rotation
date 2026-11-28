"""v458: tapping a group's weekday pill opens a weekday picker; save changes the days; Undo restores.
Run: python3 tests/group_weekday_picker_browser.py"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402


def pills(p):
    return p.evaluate("[...document.querySelectorAll('.master-category-card')].find(c=>c.dataset.category==='Rice').querySelector('.master-category-days')?.textContent.trim().split(/\\s+/)||[]")


def run(browser, name):
    c, p, errors, prefix = sb.open_page(browser, name)
    p.set_viewport_size({'width': 390, 'height': 800})
    p.get_by_text('Meal Groups', exact=True).last.click()
    p.wait_for_timeout(500)
    assert pills(p) == ['Tue'], pills(p)
    p.locator('.master-category-card[data-category="Rice"] .master-category-count').tap()
    p.wait_for_timeout(300)
    assert p.locator('.master-category-card[data-category="Rice"] .master-category-title[aria-expanded="true"]').count() == 0, 'card opened'
    assert p.get_by_role('dialog').count() or p.locator('.recurring-group-choices').count()
    assert p.get_by_label('Tuesday', exact=True).is_checked()
    p.get_by_label('Saturday', exact=True).check()
    p.get_by_label('Save weekdays').click()
    p.wait_for_timeout(400)
    assert pills(p) == ['Tue', 'Sat'], pills(p)
    p.evaluate("typeof window.__t==='function'&&0")
    p.locator('[aria-label="Undo"]').first.click()
    p.wait_for_timeout(400)
    assert pills(p) == ['Tue'], pills(p)
    assert not errors, errors
    c.close()
    print('PASS', name, 'v458 weekday pill picker + Undo', flush=True)


if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
        for n in ['index.html', 'meal-rotation-test.html']:
            run(b, n)
        b.close()
