"""v870 (her 1:25 PM): Meal Groups: the tip sits above the search bar; the bar searches (a drop-down lists matching recipes,
'Search ingredients too' checkbox, tapping a result opens the recipe) and does not filter the page; Meal Groups ⋯ > Filter groups
opens the v867 filter bar (only matching groups, opened, with matching meals; X stops). Also D15 fix: a rounded press shade.
Shots in /tmp/v870."""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402
OUT = Path('/tmp/v870'); OUT.mkdir(parents=True, exist_ok=True)
sb.fixture.HOOK += "window.v870={groups:()=>{showTop=false;groceryTabActive=false;aiTabActive=false;allMealsActive=false;render()},names:()=>meals.filter(m=>m.cat).map(m=>[m.cat,m.name,(m.ingredients||[]).map(i=>typeof i==='string'?i:i.text||'')]),ing:(id,t)=>{const m=meals.filter(m=>m.cat)[0];m.ingredients=[...(m.ingredients||[]),t];persist();return m.name}};"


def visible(p):
    return p.evaluate("""[...document.querySelectorAll('.master-category-card')].filter(c=>c.offsetParent).map(c=>[c.dataset.category,[...c.querySelectorAll('.master-category-meal')].filter(r=>r.offsetParent).map(r=>r.querySelector('.master-category-meal-name').textContent)])""")


def run(browser, name):
    tag = name.split('.')[0]
    c, p, errors, prefix = sb.open_page(browser, name); p.set_viewport_size({'width': 360, 'height': 740})
    p.evaluate('v870.groups()'); p.wait_for_timeout(600)
    bar = p.locator('.groups-page-search'); assert bar.count() == 1
    tip = p.locator('.master-categories > .page-tip').first
    if tip.count():
        assert tip.bounding_box()['y'] < bar.bounding_box()['y'], 'tip above the bar'
    before = visible(p)
    names = p.evaluate('v870.names()'); meal0 = names[0][1]; word = meal0.split()[-1][:4].lower()
    bar.click(); p.wait_for_timeout(200)
    panel = p.locator('.groups-search-panel'); assert panel.is_visible(), 'drop-down opens on focus'
    assert p.get_by_label('Search ingredients too').count() == 1
    p.keyboard.type(word); p.wait_for_timeout(300)
    assert p.evaluate("document.activeElement.classList.contains('groups-page-search')")
    res = p.locator('.groups-search-result .groups-search-name').all_inner_texts()
    assert meal0 in res and all(word in r.lower() for r in res), (res, word)
    assert visible(p) == before, 'the page is not filtered'
    pb = panel.bounding_box(); assert pb['y'] >= bar.bounding_box()['y'] + bar.bounding_box()['height'] and pb['width'] > 300
    p.screenshot(path=str(OUT / (tag + '-1-dropdown.png')))
    # ingredients
    marker = p.evaluate('v870.ing(0,"1 tsp zzqvanilla")')
    bar.fill('zzqvanilla'); p.wait_for_timeout(300)
    assert p.locator('.groups-search-result').count() == 0 and p.locator('.groups-search-none').is_visible()
    p.get_by_label('Search ingredients too').click(); p.wait_for_timeout(300)
    assert p.evaluate("document.activeElement.classList.contains('groups-page-search')"), 'keyboard stays after ticking'
    r = p.locator('.groups-search-result'); assert r.count() == 1 and marker in r.inner_text() and 'Ingredient: 1 tsp zzqvanilla' in r.inner_text(), r.all_inner_texts()
    p.screenshot(path=str(OUT / (tag + '-2-ingredients.png')))
    # v887 (her note 2026-12-19 8:44 PM): the clear X sits inside the box at the right, medium (22px glyph), shown while there is text
    assert p.get_by_label('Clear search').is_visible()
    geo = p.evaluate("(()=>{const i=document.querySelector('.groups-page-search').getBoundingClientRect(),x=document.querySelector('.groups-search-clear').getBoundingClientRect(),g=document.querySelector('.groups-search-clear svg').getBoundingClientRect();return [x.left>i.left&&x.right<=i.right-2&&x.top>=i.top&&x.bottom<=i.bottom+1,Math.round(g.width)]})()")
    assert geo == [True, 22], geo
    # S228: open but empty, the X still shows and closes the search
    bar.fill(''); p.wait_for_timeout(150)
    assert p.get_by_label('Clear search').is_visible(), 'X shows while the search is open'
    p.get_by_label('Clear search').click(); p.wait_for_timeout(300)
    assert p.locator('.groups-search-panel').is_hidden() and not p.get_by_label('Clear search').is_visible()
    bar.click(); p.keyboard.type('zzqvanilla'); p.wait_for_timeout(300)
    p.screenshot(path=str(OUT / (tag + '-5-clear-x.png'))); p.get_by_label('Clear search').click(); p.wait_for_timeout(300)
    assert bar.input_value() == '' and p.locator('.groups-search-panel').is_hidden() and bar.is_visible() and not p.get_by_label('Clear search').is_visible()
    bar.click(); p.keyboard.type('zzqvanilla'); p.wait_for_timeout(300); r = p.locator('.groups-search-result')
    r.click(); p.wait_for_timeout(1000)
    assert p.locator('#recipeViewer').is_visible() and marker in p.locator('#recipeViewer h1').inner_text()
    p.go_back(); p.wait_for_timeout(600); assert p.locator('#recipeViewer').is_hidden() or p.locator('#recipeViewer').count() == 0
    # tapping outside closes the drop-down
    p.evaluate('v870.groups()'); p.wait_for_timeout(400)
    p.locator('.groups-page-search').click(); p.wait_for_timeout(200); p.mouse.click(180, 700); p.wait_for_timeout(200)
    assert p.locator('.groups-search-panel').is_hidden()
    # Filter groups: the header's filter icon (v912; was in the ⋯ menu)
    p.get_by_label('More options for Meal Groups').click(); p.wait_for_timeout(300)
    assert p.get_by_role('button', name='Search meals').count() == 0 and p.locator('.compact-meal-dialog').get_by_role('button', name='Filter groups').count() == 0
    p.keyboard.press('Escape'); p.wait_for_timeout(300)
    if p.locator('.compact-meal-dialog').count(): p.mouse.click(180, 20); p.wait_for_timeout(300)
    hb = p.locator('.master-categories-heading .master-filter-groups'); assert hb.get_attribute('aria-pressed') == 'false'
    hb.click(); p.wait_for_timeout(500)
    assert p.locator('.master-categories-heading .master-filter-groups').get_attribute('aria-pressed') == 'true'
    f = p.locator('.groups-page-filter'); assert f.is_visible()
    assert p.locator('.groups-page-search:not(.groups-page-filter)').count() == 0, 'v872: no search bar while filtering'
    assert p.evaluate("document.activeElement.classList.contains('groups-page-filter')")
    f.type(word); p.wait_for_timeout(400)
    assert p.evaluate("document.activeElement.classList.contains('groups-page-filter')"), 'focus stays while filtering'
    v = visible(p); assert v and all(rows for _, rows in v), v
    for cat, rows in v:
        if word not in cat.lower(): assert all(word in x.lower() for x in rows), (cat, rows)
    p.screenshot(path=str(OUT / (tag + '-3-filter.png')))
    p.get_by_label('Stop filtering').click(); p.wait_for_timeout(400)
    assert p.locator('.groups-page-filter').count() == 0 and visible(p) == before and p.locator('.groups-page-search').count() == 1
    # the header icon also closes the filter bar
    p.locator('.master-categories-heading .master-filter-groups').click(); p.wait_for_timeout(400); f = p.locator('.groups-page-filter'); f.type(word); p.wait_for_timeout(300)
    p.locator('.master-categories-heading .master-filter-groups').click(); p.wait_for_timeout(400)
    assert p.locator('.groups-page-filter').count() == 0 and visible(p) == before
    # v873: no (i) in the header; Show tips is in ⋯ once a tip is hidden, and brings it back
    assert p.locator('.master-categories-heading .page-tips-restore').count() == 0
    p.get_by_label('More options for Meal Groups').click(); p.wait_for_timeout(300)
    assert p.get_by_role('button', name='Show tips').count() == 0, 'nothing hidden yet'
    p.keyboard.press('Escape'); p.wait_for_timeout(300)
    if p.locator('.bottom-sheet').count(): p.go_back(); p.wait_for_timeout(300)
    t = p.locator('.master-categories > .page-tip')
    if t.count():
        t.get_by_role('button').first.click(); p.wait_for_timeout(300); assert p.locator('.master-categories > .page-tip').count() == 0
        assert p.locator('.master-categories-heading .page-tips-restore').count() == 0
        p.get_by_label('More options for Meal Groups').click(); p.wait_for_timeout(300)
        p.get_by_role('button', name='Show tips').click(); p.wait_for_timeout(500)
        assert p.locator('.master-categories > .page-tip').count() == 1, 'tip restored'
    # D15: rounded press shade
    btn = p.locator('.master-category-title').first; bb = btn.bounding_box()
    p.mouse.move(bb['x'] + 20, bb['y'] + bb['height'] / 2); p.mouse.down(); p.wait_for_timeout(100)
    st = btn.evaluate("e=>[getComputedStyle(e).boxShadow,getComputedStyle(e).borderTopLeftRadius,getComputedStyle(document.documentElement).webkitTapHighlightColor]")
    p.screenshot(path=str(OUT / (tag + '-4-press.png'))); p.mouse.up()
    assert 'inset' in st[0] and st[1] != '0px' and st[2] == 'rgba(0, 0, 0, 0)', st
    assert not errors, errors
    c.close(); print('PASS', name)


with sync_playwright() as pw:
    b = pw.chromium.launch()
    for n in ('index.html', 'meal-rotation-test.html'):
        run(b, n)
    b.close()
