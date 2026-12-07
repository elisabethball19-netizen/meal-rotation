"""v616: a magnifier sits in the Meal Groups header (next to the menu and +) and opens Search meals. Screenshot in /tmp/v616."""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402
OUT = Path('/tmp/v616'); OUT.mkdir(parents=True, exist_ok=True)
sb.fixture.HOOK += "window.v16={groups:()=>{showTop=false;groceryTabActive=false;aiTabActive=false;allMealsActive=false;render()}};"


def run(browser, name):
    c, p, errors, prefix = sb.open_page(browser, name)
    p.evaluate('v16.groups()'); p.wait_for_timeout(600)
    h = p.locator('.master-categories-heading')
    btn = h.get_by_label('Search meals')
    assert btn.count() == 1 and btn.is_visible()
    b = [h.get_by_label(l).bounding_box() for l in ('Search meals', 'More options for Meal Groups', 'Add group')]
    assert b[0]['x'] < b[1]['x'] < b[2]['x'] and abs(b[0]['y'] - b[2]['y']) < 6, ('same row, search first', b)
    assert b[0]['width'] >= 40 and b[0]['height'] >= 40, 'tap target size'
    p.screenshot(path=str(OUT / (name.split('.')[0] + '-header.png')))
    btn.click(); p.wait_for_timeout(500)
    assert p.get_by_role('dialog', name='Search meals').count() == 1 or p.locator('input[type=search]').count() >= 1, 'search opens'
    assert not errors, errors
    c.close(); print('PASS', name, 'v616 search icon in Meal Groups header')


with sync_playwright() as pw:
    b = pw.chromium.launch()
    for n in ('index.html', 'meal-rotation-test.html'):
        run(b, n)
    b.close()
