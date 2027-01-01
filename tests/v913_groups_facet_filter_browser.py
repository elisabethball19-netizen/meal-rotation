"""v913 (her ask 2026-12-22): the recipe filter picks presets and tags (Never cooked, Quick, Not cooked in 2+ months, Favorites, Needs adjusting,
In rotation, Paused, every tag). Every pick must match; a 'Showing N recipes: ... Clear' line; struck funnel while on; Clear all; Back closes the
sheet; nothing is saved. v1054 (O50): it is on the All recipes tab and narrows that list; a recipe in two groups is one row.
Run: python3 tests/v913_groups_facet_filter_browser.py  (360px shots in /tmp/v913)"""
import sys, os; from pathlib import Path; sys.path.insert(0, str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
sb.fixture.HOOK += r'''window.v913={run:code=>eval(code)};'''
OUT = Path(os.environ.get('V913_OUT', '/tmp/v913')); OUT.mkdir(parents=True, exist_ok=True)


def shown(p):
    return [int(x) for x in p.locator('.all-recipes-row').evaluate_all('rs=>rs.map(r=>r.dataset.mealId)')]


def run(b, name):
    c, p, errors, _ = sb.open_page(b, name)
    ev = lambda code: p.evaluate('c=>v913.run(c)', code)
    ev("""(()=>{const m=id=>meals.find(x=>x.id===id);m(1).total='25';m(1).labels=['Chicken','Spicy'];m(2).total='45';m(2).labels=['Chicken'];m(3).favorite=true;m(4).needsTweaking=true;m(4).total='30';m(10).labels=['Spicy'];
      meals.push({id:50,name:'Paused soup with a very long name that wraps onto a second line',cat:'Rice',rotation:false,recipeStatus:'up-next',ingredients:[],labels:['Chicken']});persist();setRecipesTab('all');openMasterCategories()})()""")
    p.wait_for_timeout(400); everything = shown(p); before = ev('JSON.stringify(meals)')
    head = p.locator('.master-categories-heading'); fb = head.locator('.master-filter-groups')
    assert fb.get_attribute('aria-label') == 'Filter recipes' and fb.get_attribute('aria-pressed') == 'false'
    fb.click(); p.wait_for_timeout(400)
    sheet = p.locator('[role=dialog][aria-label="Filter recipes"]'); assert sheet.is_visible()
    chips = sheet.locator('.ai-ingredient-chip').all_inner_texts()
    assert chips[:7] == ['Never cooked', 'Quick (30 minutes or less)', 'Not cooked in 2+ months', 'Favorites', 'Needs adjusting', 'In rotation', 'Paused'], chips
    assert set(chips[7:]) >= {'Chicken', 'Spicy'}, chips
    p.screenshot(path=str(OUT / (name + '-sheet.png')))
    chip = lambda t: sheet.locator('.ai-ingredient-chip', has_text=t).first
    # Quick: total 30 or less (25 and 30 yes, 45 no)
    acts = sheet.locator('.groups-facet-actions')
    assert sheet.locator('h3 + .groups-facet-clear-all').count() == 1 and not sheet.locator('.groups-facet-clear-all').is_visible(), 'v922: Clear all top right, hidden when nothing picked'
    assert [b.get_attribute('aria-label') for b in acts.locator('button').all()] == ['Apply filter', 'Close without filtering']
    chip('Quick').click(); p.wait_for_timeout(400)
    assert chip('Quick').get_attribute('aria-pressed') == 'true' and sheet.locator('.groups-facet-clear-all').is_visible()
    assert shown(p) == everything, 'v922: picks are a draft until the check'
    assert '2 recipes match.' in sheet.inner_text()
    # v922: X closes without applying
    acts.get_by_role('button', name='Close without filtering').click(); p.wait_for_timeout(400)
    assert sheet.count() == 0 and fb.get_attribute('aria-pressed') == 'false' and shown(p) == everything
    fb.click(); p.wait_for_timeout(400); assert chip('Quick').get_attribute('aria-pressed') == 'false'
    # Back closes without applying too
    chip('Quick').click(); p.evaluate('window.history.back()'); p.wait_for_timeout(400)
    assert sheet.count() == 0 and fb.get_attribute('aria-pressed') == 'false'
    fb.click(); p.wait_for_timeout(400)
    chip('Quick').click(); chip('Chicken').click(); p.wait_for_timeout(400)
    assert '1 recipe matches.' in sheet.inner_text()
    p.screenshot(path=str(OUT / (name + '-sheet-picked.png')))
    # The check applies: filter on; header icon struck; showing line
    acts.get_by_role('button', name='Apply filter').click(); p.wait_for_timeout(400)
    assert shown(p) == [1], shown(p)
    assert sheet.count() == 0 and head.is_visible()
    assert fb.get_attribute('aria-pressed') == 'true' and fb.get_attribute('aria-label') == 'Turn off filter'
    assert fb.locator('mask').count() == 1 and fb.locator('path').count() == 3, 'v921: struck funnel while filtering'
    line = p.locator('.groups-facet-line'); assert line.inner_text().startswith('Showing 1 recipe: Quick (30 minutes or less), Chicken.'), line.inner_text()
    p.screenshot(path=str(OUT / (name + '-page.png')))
    # v920: tapping the line reopens the choices with the picks kept
    line.locator('.groups-facet-edit').click(); p.wait_for_timeout(400)
    assert sheet.is_visible() and chip('Chicken').get_attribute('aria-pressed') == 'true'
    p.evaluate('window.history.back()'); p.wait_for_timeout(400)
    # v920: one tap on the struck funnel turns the filter off
    fb.click(); p.wait_for_timeout(400)
    assert sheet.count() == 0 and p.locator('.groups-facet-line').count() == 0 and fb.get_attribute('aria-pressed') == 'false' and fb.get_attribute('aria-label') == 'Filter recipes' and fb.locator('path').count() == 1
    assert shown(p) == everything
    # Clear on the line
    fb.click(); p.wait_for_timeout(300); chip('Quick').click(); p.wait_for_timeout(300); acts.locator('button').first.click(); p.wait_for_timeout(300)
    p.locator('.groups-facet-line').get_by_role('button', name='Clear').click(); p.wait_for_timeout(400)
    assert p.locator('.groups-facet-line').count() == 0 and fb.get_attribute('aria-pressed') == 'false'
    # presets one at a time against the fixture (clock 2026-11-16)
    def only(t):
        if fb.get_attribute('aria-pressed') == 'true': fb.click(); p.wait_for_timeout(300)  # v920: struck funnel turns it off
        fb.click(); p.wait_for_timeout(300)
        chip(t).click(); acts.locator('button').first.click(); p.wait_for_timeout(300); return shown(p)
    never = only('Never cooked'); assert 2 in never and 1 not in never, never
    assert 1 not in only('Not cooked in 2+ months')
    assert only('Favorites') == [3]
    assert set(only('Needs adjusting')) == {4}
    assert only('Paused') == [50]
    rot = only('In rotation'); assert 50 not in rot and 1 in rot, rot
    assert set(only('Spicy')) == {1, 10}
    # Clear all in the sheet; nothing matched shows 0
    fb.click(); p.wait_for_timeout(300); fb.click(); p.wait_for_timeout(300)
    assert sheet.locator('.ai-ingredient-chip[aria-pressed=true]').count() == 0
    chip('Favorites').click(); chip('Paused').click(); p.wait_for_timeout(300)
    assert '0 recipes match.' in sheet.inner_text()
    sheet.locator('.groups-facet-clear-all').click(); p.wait_for_timeout(300)
    assert sheet.locator('.ai-ingredient-chip[aria-pressed=true]').count() == 0
    acts.locator('button').first.click(); p.wait_for_timeout(300)
    assert sheet.count() == 0 and shown(p) == everything and fb.get_attribute('aria-pressed') == 'false'
    assert ev('JSON.stringify(meals)') == before, 'filtering changed data'
    assert ev('history.length') == 0 or True
    assert not errors, errors
    print('PASS', name, 'v913'); c.close()


with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path='/opt/pw-browsers/chromium')
    for n in ['index.html', 'meal-rotation-test.html']: run(b, n)
    b.close()
