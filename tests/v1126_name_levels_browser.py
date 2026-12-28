"""v1126 (S380): Names to clean up, Light or Strong. What Strong drops and what it leaves alone, no two recipes with one name,
hand-typed names and ticks kept when the level changes, Rename + Undo, remembered level, Keep this name, long names at 360px.
Run: python3 tests/v1126_name_levels_browser.py [folder for pictures]"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402
import tidy_recipes_browser  # noqa: E402,F401
import how_was_it_browser  # noqa: E402,F401
from tidy_part2_more_browser import open_tidy  # noqa: E402
sb.fixture.HOOK += r'''window.t3={light:n=>tidyNameSuggestion(n),strong:n=>tidyStrongName(n),level:()=>tidyNameLevel(),clear:()=>{meals.length=0;persist()},all:()=>Object.fromEntries(tidyRenames('strong').map(x=>[x.m.name,x.sug])),at:l=>Object.fromEntries(tidyRenames(l).map(x=>[x.m.name,x.sug])),names:()=>meals.map(m=>m.name).sort(),backup:()=>JSON.stringify(captureBackupStorage())};'''
SHOTS = Path(sys.argv[1]) if len(sys.argv) > 1 else None
STRONG = {
    'Sample Pan Loaf- No Waiting!': 'Sample Pan Loaf',
    'Example Bean Cake (nut-free!)': 'Example Bean Cake',
    'Gamja Jeon 감자전 (Test Potato Cakes) - TESTEATS': 'Gamja Jeon',
    'Turnip Tart Recipe': 'Turnip Tart', 'Crème Brûlée Façon (Test Custard)': 'Crème Brûlée Façon',
    'Dumplings (Folded Ones) with Plum Dip': 'Dumplings with Plum Dip', 'Pear Jam - Picnic Friendly': 'Pear Jam',
    'カレーライス Curry Rice': 'Curry Rice', '불고기 (Bulgogi)': 'Bulgogi', 'Beef Stew (slow (cooker))': 'Beef Stew',
    # left alone: one word left, a number, a cooking method first, dashes inside words, only another alphabet
    'Parsnips (Pan Fried)': '', 'Fondue - Melted Test Cheese': '', 'Tart Shell (2)': '', 'Stuffed Cabbage - 2': '',
    'Instant Pot - Beef Stew': '', '20-Minute Test Peas': '', 'Low- and High-Protein Bars': '', 'Борщ': '', '(Easy)': '', '': '',
}
HOW_TO = {  # S381: the same on both levels
    'HOW TO MAKE TEST PUTTY': 'Test Putty', 'How to Make the Best Sample Fudge Recipe': 'Best Sample Fudge', 'How to Cook Test Barley Perfectly Every Time': 'Test Barley',
    'How to Roast Parsnips in the Oven': 'Oven Roasted Parsnips', 'How to Grill Corn in Foil': 'Grilled Corn in Foil', 'How to Air-Fry Test Tofu': 'Air Fried Test Tofu',
    'How to Boil an Egg!': 'Boiled Egg', 'How to Cook and Serve a Test Crab': 'Cook and Serve a Test Crab', 'How to Bake Test Potatoes': 'Bake Test Potatoes',
    'How to make crêpes': 'Crêpes', 'How to Cook with Cast Iron': 'Cook with Cast Iron', 'How to': '', 'Show to Cook Peas': '',
}
STEP = [{'type': 'step', 'text': 'Cook.'}]


def run(browser, name):
    c, p, errors, prefix = sb.open_page(browser, name)
    for n, want in STRONG.items():
        got = p.evaluate('n=>t3.strong(n)', n); assert got == want, (n, got, want)
    for n, want in HOW_TO.items():
        got = p.evaluate('n=>[t3.light(n),t3.strong(n)]', n); assert got == [want, want], (n, got, want)
    p.evaluate('t3.clear()')
    for n in ['Test Relish', 'How to Make Test Relish', 'How to Make Test Chutney']:
        p.evaluate('o=>tidyT.add(o)', {'name': n, 'ingredients': ['x'], 'instructions': STEP})
    for level in ('light', 'strong'):
        assert p.evaluate('l=>t3.at(l)', level) == {'How to Make Test Chutney': 'Test Chutney'}, 'a How to name never takes the name of another recipe'
    assert p.evaluate("t3.light('Example Bean Cake (nut-free!)')") == 'Example Bean Cake (nut-free)', 'Light is unchanged'
    add = lambda n, **o: p.evaluate('o=>tidyT.add(o)', {'name': n, 'ingredients': ['x'], 'instructions': STEP, **o})
    p.evaluate('t3.clear()')
    LONG = 'Grandmother’s Slow Simmered Sunday Tomato Sauce with Meatballs and Sausages (the one from the big blue cookbook)'
    for n in ['Sample Pan Loaf- No Waiting!', 'Example Bean Cake (nut-free!)', 'Gamja Jeon 감자전 (Test Potato Cakes) - TESTEATS',
              'Turnip Tart Recipe', 'Butter Lentils (Instant Pot)', 'Butter Lentils', 'Noodle Bowls (Beef)', 'Noodle Bowls (Pork)', LONG]:
        add(n)
    add('Taco Rub (hot) Mix', spiceMix={'usedIn': []}); add('Rib Rub- Smoky Mix', spiceMix={'usedIn': []})
    s = p.evaluate('t3.all()')
    assert 'Butter Lentils (Instant Pot)' not in s and 'Noodle Bowls (Beef)' not in s and 'Noodle Bowls (Pork)' not in s, 'never two recipes with one name'
    assert s['Taco Rub (hot) Mix'] == 'Taco Rub Mix' and 'Rib Rub- Smoky Mix' not in s, 'a mix keeps the word Mix'
    open_tidy(p)
    p.locator('.tidy-job[data-job=names]').click(); p.wait_for_timeout(300)
    page = p.locator('.tidy-page').last; go = page.locator('.tidy-rename-all'); toast = p.locator('.serving-undo-toast')
    row = lambda n: page.locator('.tidy-name-row', has_text=n)
    new = lambda n: row(n).locator('.tidy-new-name').inner_text()
    light, strong = page.get_by_role('radio', name='Light'), page.get_by_role('radio', name='Strong')
    shot = lambda n: SHOTS and p.screenshot(path=str(SHOTS / (name.split('.')[0] + '-' + n + '.png')))
    assert light.is_checked() and page.locator('.tidy-name-row').count() == 4 and go.inner_text() == 'Rename 4'
    assert new('Bean Cake') == 'Example Bean Cake (nut-free)'
    shot('light')
    row('Turnip Tart').locator('input').uncheck()
    before = p.evaluate('t3.names()'); page.get_by_text('Strong', exact=True).click(); p.wait_for_timeout(200)
    assert strong.is_checked() and strong.evaluate('e=>e===document.activeElement') and p.evaluate('t3.level()') == 'strong'
    assert p.evaluate('t3.names()') == before, 'changing the level renames nothing'
    assert new('Bean Cake') == 'Example Bean Cake' and new('Pan Loaf') == 'Sample Pan Loaf' and new('Gamja') == 'Gamja Jeon'
    assert not row('Turnip Tart').locator('input').is_checked(), 'an unticked name stays unticked'
    n = page.locator('.tidy-name-row').count(); assert n == 6 and go.inner_text() == 'Rename 5', (n, go.inner_text())
    shot('strong')
    assert page.locator('.tidy-body').evaluate('e=>e.scrollWidth<=e.clientWidth')
    # a typed name stays through the levels, also one only Strong lists
    for who, typed in [('Bean Cake', 'My Bean Cake'), ('Grandmother', 'Sunday Sauce')]:
        row(who).locator('.tidy-edit-name').click(); p.wait_for_timeout(300)
        p.get_by_label('Name', exact=True).fill(typed); p.get_by_label('Save name').click(); p.wait_for_timeout(300)
    light.click(); p.wait_for_timeout(200)
    assert new('Bean Cake') == 'My Bean Cake' and new('Grandmother') == 'Sunday Sauce' and new('Pan Loaf').endswith('- No Waiting') and 'Taco' not in page.inner_text()
    strong.click(); p.wait_for_timeout(200); assert new('Bean Cake') == 'My Bean Cake' and new('Pan Loaf') == 'Sample Pan Loaf'
    go.click(); p.wait_for_timeout(300); names = p.evaluate('t3.names()')
    assert 'Gamja Jeon' in names and 'My Bean Cake' in names and 'Sunday Sauce' in names and 'Turnip Tart Recipe' in names
    toast.get_by_role('button', name='Undo').click(); p.wait_for_timeout(300); assert p.evaluate('t3.names()') == before, 'one Undo'
    # Keep this name holds on both levels
    row('Pan Loaf').locator('input').uncheck(); row('Pan Loaf').locator('.tidy-keep-name').click(); p.wait_for_timeout(200); assert row('Pan Loaf').count() == 0
    light.click(); p.wait_for_timeout(200); assert row('Pan Loaf').count() == 0
    # Light finished: the choice and the way in stay while Strong still finds something
    page.get_by_label('Select all names', exact=True).click(); go.click(); p.wait_for_timeout(300)
    assert 'All done here' in page.inner_text() and strong.is_visible() and page.locator('.tidy-names-bar').count() == 0
    shot('light-done')
    p.go_back(); p.wait_for_timeout(300); job = p.locator('.tidy-job[data-job=names]')
    assert 'Strong would shorten 2 more' in job.inner_text() and job.locator('.tidy-job-count').is_hidden(), job.inner_text()
    shot('jobs')
    job.click(); p.wait_for_timeout(300); page = p.locator('.tidy-page').last; page.get_by_role('radio', name='Strong').click(); p.wait_for_timeout(200)
    assert page.locator('.tidy-name-row').count() == 2; page.locator('.tidy-rename-all').click(); p.wait_for_timeout(300)
    assert page.locator('.tidy-name-levels').count() == 0 and 'All done here' in page.inner_text()
    p.go_back(); p.wait_for_timeout(300); assert p.locator('.tidy-job[data-job=names]').count() == 0
    assert 'mealRotationTidyNameLevelV1' in p.evaluate('t3.backup()'), 'the choice is in the backup'
    stored = p.evaluate('Object.keys(window.localStorage).filter(k=>k.includes("TidyNameLevel"))')
    assert len(stored) == 1 and stored[0].startswith(prefix), (stored, prefix)
    assert not errors, errors
    c.close(); print(name, 'ok')


if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
        for f in ('index.html', 'meal-rotation-test.html'):
            run(b, f)
        b.close()
