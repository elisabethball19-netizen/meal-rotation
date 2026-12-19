"""v867 (her ask 2026-12-19): the task app's Groups search bar at the top of Meal Groups. Typing shows only matching
groups, opened, with just the matching meals; group-name matches show the whole group; keyboard focus stays in the bar;
clearing restores the page; the header search icon is gone and Search meals stays in the menu. Shots in /tmp/v867."""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402
OUT = Path('/tmp/v867'); OUT.mkdir(parents=True, exist_ok=True)
sb.fixture.HOOK += "window.v867={groups:()=>{showTop=false;groceryTabActive=false;aiTabActive=false;allMealsActive=false;render()},names:()=>meals.filter(m=>m.cat).map(m=>[m.cat,m.name]),cats:()=>[...cats]};"


def visible(p):
    return p.evaluate("""[...document.querySelectorAll('.master-category-card')].filter(c=>c.offsetParent).map(c=>[c.dataset.category,[...c.querySelectorAll('.master-category-meal')].filter(r=>r.offsetParent).map(r=>r.querySelector('.master-category-meal-name').textContent)])""")


def run(browser, name):
    c, p, errors, prefix = sb.open_page(browser, name); p.set_viewport_size({'width': 360, 'height': 740})
    p.evaluate('v867.groups()'); p.wait_for_timeout(600)
    h = p.locator('.master-categories-heading')
    assert h.get_by_label('Search meals').count() == 0, 'header icon gone'
    bar = p.locator('.groups-page-search'); assert bar.count() == 1 and bar.is_visible()
    hb, bb = h.bounding_box(), bar.bounding_box()
    assert bb['y'] >= hb['y'] + hb['height'] and bb['height'] >= 44 and bb['width'] > 300, (hb, bb)
    st = bar.evaluate("e=>{const s=getComputedStyle(e);return [s.borderRadius,s.borderTopColor,s.fontSize]}")
    assert st == ['7px', 'rgb(207, 213, 221)', '16px'], st
    p.screenshot(path=str(OUT / (name.split('.')[0] + '-1-bar.png')))
    names = p.evaluate('v867.names()')
    cat0, meal0 = names[0]
    word = meal0.split()[-1].lower()
    bar.click(); p.keyboard.type(word[:4]); p.wait_for_timeout(400)
    assert p.evaluate("document.activeElement.classList.contains('groups-page-search')"), 'focus stays'
    assert bar.input_value() == word[:4]
    v = visible(p); want = {}
    for cat, n in names:
        if word[:4] in cat.lower() or word[:4] in n.lower(): want.setdefault(cat, set()).add(n)
    assert v and all(cat in want for cat, _ in v), (v, want)
    for cat, rows in v:
        assert rows, ('opened with meals', cat)
        if word[:4] not in cat.lower(): assert all(word[:4] in r.lower() for r in rows), (cat, rows)
    p.screenshot(path=str(OUT / (name.split('.')[0] + '-2-typed.png')))
    # group name match shows the whole group
    bar.fill(''); bar.type(cat0[:5]); p.wait_for_timeout(400)
    rows = dict(visible(p)).get(cat0)
    assert rows is not None and len(rows) == len([1 for c2, _ in names if c2 == cat0]), (rows, cat0)
    bar.fill(''); bar.type('zzqx'); p.wait_for_timeout(300)
    assert visible(p) == [] and p.locator('.groups-search-empty').is_visible(), 'none'
    p.screenshot(path=str(OUT / (name.split('.')[0] + '-3-none.png')))
    bar.fill(''); p.wait_for_timeout(300)
    assert p.locator('.groups-search-empty').count() == 0 and p.locator('.master-group-section').count() >= 1
    # menu still has Search meals
    p.get_by_label('More options for Meal Groups').click(); p.wait_for_timeout(300)
    assert p.get_by_role('button', name='Search meals').count() == 1
    assert not errors, errors
    c.close(); print('PASS', name)


with sync_playwright() as pw:
    b = pw.chromium.launch()
    for n in ('index.html', 'meal-rotation-test.html'):
        run(b, n)
    b.close()
