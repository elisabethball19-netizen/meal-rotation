"""v652 (item 22): section three-dot menus gone; always-visible checkboxes; bar on 1+ ticked, gone at 0; select-all in the
section head (and group header for groups without In rotation / Paused); sort icon on Paused; rows keep their size when a box is
ticked; checkbox hidden on an expanded card; long-press drag still reorders; dragging a sorted Paused list switches to manual.
Run: python3 tests/v652_select_redesign_browser.py [shots-dir]"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import importlib.util
_argv = sys.argv[:]; sys.argv = sys.argv[:1] + ['/tmp/v651-unused']
_spec = importlib.util.spec_from_file_location('v651t', str(Path(__file__).parent / 'v651_phone_fixes_browser.py'))
v651 = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(v651); sys.argv = _argv
sb = v651.sb
SHOTS = Path(sys.argv[1] if len(sys.argv) > 1 else '/tmp/v652'); SHOTS.mkdir(parents=True, exist_ok=True)
sb.fixture.HOOK += r'''window.v20={
 open:c=>{setMasterRecipeSectionOpen(c,'up-next',true);setMasterRecipeSectionOpen(c,'rotation',true);const r=meals.filter(m=>m.cat===c&&m.recipeStatus==='up-next');r[2].name='Slow-Cooker Garlic-Herb Pork Loin With Roasted Root Vegetables';renderList();scrollTo(0,document.querySelector('.master-category-open').getBoundingClientRect().top+scrollY-60)},
 sizes:()=>[...document.querySelectorAll('[data-recipe-section] .master-category-meal')].map(r=>[Math.round(r.getBoundingClientRect().height),Math.round(r.querySelector('.master-category-meal-name').getBoundingClientRect().left)]),
 paused:()=>[...document.querySelectorAll('[data-recipe-section="up-next"] .master-category-meal')].map(r=>r.querySelector('.master-category-meal-name').textContent),
 sortKey:()=>pausedSortKey(),bulk:()=>[recipeBulkMode,recipeBulkIds.size],
 plain:()=>{const st=typeof testStorage!=='undefined'?testStorage:localStorage;const c=cats.find(x=>masterExpandedCategories.has(x));const v=JSON.parse(st.getItem(GROUP_ROTATION_KEY)||'{}');v[groupIdentity(c)]=false;st.setItem(GROUP_ROTATION_KEY,JSON.stringify(v));showTop=false;editId=null;masterExpandedCategories.clear();masterExpandedCategories.add(c);renderList();scrollTo(0,document.querySelector('.master-category-open').getBoundingClientRect().top+scrollY-60);return c}};'''


def run(browser, name):
    c, p, errors, prefix = sb.open_page(browser, name, width=360)
    ev = p.evaluate; tag = 'test' if 'test' in name else 'app'
    cat = ev('v16.setup2()'); ev('(c)=>v20.open(c)', cat); p.wait_for_timeout(700)
    card = p.locator('.master-category-card[data-category="%s"]' % cat)
    # 1. no section menus; select-all on both sections, sort on Paused only; light boxes on every row
    assert card.locator('.group-section-organize[aria-label^="More options"]').count() == 0
    assert card.locator('.group-section-select').count() == 0 and card.locator('.group-section-sort').count() == 1  # v653: no select-all
    assert card.locator('.master-category-meal .row-select-check').count() == card.locator('.master-category-meal').count()
    assert p.locator('#aiToast').count()==0 or 'touch and hold' not in p.locator('#aiToast').inner_text().lower(), 'v654: no hint'
    p.screenshot(path=str(SHOTS / (tag + '-1-normal.png')))
    before = ev('v20.sizes()')
    rowtop = lambda i: round(card.locator('[data-recipe-section="up-next"] .master-category-meal').nth(i).bounding_box()['y'])
    t0 = rowtop(1)
    # 2. tick one: bar appears, rows do not move or resize
    card.locator('[data-recipe-section="up-next"] .row-select-check').nth(1).click(); p.wait_for_timeout(500)
    assert ev('v20.bulk()') == [True, 1] and p.locator('#recipeBulkToolbar').count() == 1
    assert ev('v20.sizes()') == before, (before, ev('v20.sizes()'))
    assert abs(rowtop(1) - t0) <= 1, ('ticked row stays put', t0, rowtop(1))
    p.screenshot(path=str(SHOTS / (tag + '-2-ticked.png')))
    # 3. untick: bar goes away
    card.locator('[data-recipe-section="up-next"] .recipe-bulk-check input').nth(1).click(); p.wait_for_timeout(500)
    assert ev('v20.bulk()') == [False, 0] and p.locator('#recipeBulkToolbar').count() == 0
    assert abs(rowtop(1) - t0) <= 1, ('unticked row stays put', t0, rowtop(1))
    # 4. v653: no select-all / deselect-all; two ticked, Done clears; Weekly groups header and pencil stay
    card.locator('[data-recipe-section="up-next"] .row-select-check').nth(0).click(); p.wait_for_timeout(400)
    card.locator('[data-recipe-section="up-next"] .recipe-bulk-check').nth(1).click(); p.wait_for_timeout(400)
    assert ev('v20.bulk()') == [True, 2] and card.get_by_label('Deselect all', exact=True).count() == 0
    assert p.locator('.master-categories-heading .master-edit-groups').is_visible()  # v904: the group pencil is in the page header
    p.screenshot(path=str(SHOTS / (tag + '-3-two.png')))
    p.locator('#recipeBulkToolbar [aria-label="Close"]').click(); p.wait_for_timeout(500)
    assert ev('v20.bulk()') == [False, 0] and p.locator('#recipeBulkToolbar').count() == 0
    # 5. Pause from the bar: selection ends after the action
    card.locator('[data-recipe-section="rotation"] .row-select-check').first.click(); p.wait_for_timeout(400)
    p.locator('#recipeBulkToolbar [aria-label="Pause"]').click(); p.wait_for_timeout(600)
    assert ev('v20.bulk()') == [False, 0]
    ev('document.getElementById("undo")?.click()'); p.wait_for_timeout(500)
    # 6. expanded card hides its box
    row = card.locator('[data-recipe-section="up-next"] .master-category-meal').nth(1)
    left = row.locator('.master-category-meal-name').bounding_box()['x']
    row.locator('.group-recipe-toggle').click(); p.wait_for_timeout(500)
    row = card.locator('[data-recipe-section="up-next"] .master-category-meal.group-recipe-expanded')
    assert row.count() == 1 and row.locator('.row-select-check').is_visible() and row.locator('.master-category-meal-name').bounding_box()['x'] == left
    p.screenshot(path=str(SHOTS / (tag + '-4-expanded.png')))
    row.locator('.row-select-check').click(); p.wait_for_timeout(500)  # v653: an open card can be ticked and stays open
    assert ev('v20.bulk()') == [True, 1] and card.locator('.group-recipe-expanded').count() == 1
    p.locator('#recipeBulkToolbar [aria-label="Close"]').click(); p.wait_for_timeout(500)
    card.locator('.group-recipe-expanded .group-recipe-toggle').click(); p.wait_for_timeout(400)
    # 7. sort sheet opens from the icon
    card.locator('.group-section-sort').click(); p.wait_for_timeout(400)
    assert p.locator('[role=dialog]').last.get_by_text('Recently added').count() == 1
    p.screenshot(path=str(SHOTS / (tag + '-5-sort.png')))
    p.locator('[role=dialog]').last.get_by_label('Close sort options').click(); p.wait_for_timeout(300)
    # 8. long-press drag on an unpinned paused row (alpha sort) reorders it and switches to manual
    assert ev('v20.sortKey()') == 'alpha'
    ev('scrollTo(0,document.querySelector("[data-recipe-section=up-next]").getBoundingClientRect().top+scrollY-90)'); p.wait_for_timeout(300)
    order = ev('v20.paused()')
    rows = card.locator('[data-recipe-section="up-next"] .master-category-meal')
    rows.nth(2).evaluate("e=>e.scrollIntoView({block:'center'})"); p.wait_for_timeout(200)
    src, dst = rows.nth(3).locator('.master-category-meal-name').bounding_box(), rows.nth(1).locator('.master-category-meal-name').bounding_box()
    p.mouse.move(src['x'] + 20, src['y'] + 8); p.mouse.down(); p.wait_for_timeout(700)
    for i in range(1, 20):
        p.mouse.move(src['x'] + 20, src['y'] + 8 + (dst['y'] - src['y'] - 10) * i / 19); p.wait_for_timeout(30)
    p.wait_for_timeout(200); p.mouse.up(); p.wait_for_timeout(600)
    after = ev('v20.paused()')
    assert after != order and after[1] == order[3] and ev('v20.sortKey()') == 'manual', (order, after)
    assert ev('v20.bulk()')[0] is False
    # 9. group without In rotation / Paused: header select-all replaces the three dots
    g = ev('v20.plain()'); p.wait_for_timeout(500)
    gc = p.locator('.master-category-card[data-category="%s"]' % g)
    assert gc.locator('.master-category-header .group-organize[aria-label="More options for meals"]').count() == 0
    assert gc.locator('.group-header-select').count() == 0
    gc.locator('.row-select-check').first.click(); p.wait_for_timeout(500)
    assert ev('v20.bulk()') == [True, 1]
    p.screenshot(path=str(SHOTS / (tag + '-6-plain-all.png')))
    p.locator('#recipeBulkToolbar [aria-label="Close"]').click(); p.wait_for_timeout(400)
    assert ev('v20.bulk()') == [False, 0]
    p.screenshot(path=str(SHOTS / (tag + '-7-plain.png')))
    assert not errors, errors
    c.close(); print('PASS', name, 'v652 select redesign')


if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for nm in ('index.html', 'meal-rotation-test.html'):
            run(b, nm)
