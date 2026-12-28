"""v1128 (S382): Names to clean up offers tags for useful words it takes out of a name; an existing tag in another spelling is reused,
one tap turns an offer down, Rename adds them with one Undo; 'Recipe' goes from the middle of a name too.
Run: python3 tests/v1128_name_tags_browser.py [folder for pictures]"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402
import tidy_recipes_browser  # noqa: E402,F401
import how_was_it_browser  # noqa: E402,F401
from tidy_part2_more_browser import open_tidy  # noqa: E402
sb.fixture.HOOK += r'''window.t4={light:n=>tidyNameSuggestion(n),tags:(n,to,labels)=>tidyNameTags({name:n,labels},to),clear:()=>{meals.length=0;persist()},labels:n=>meals.filter(m=>m.name===n).map(m=>m.labels||[]),link:(n,g)=>{const m=meals.find(x=>x.name===n);m.linkGroup=g;meals.push({...m,id:id++,cat:cats[1]});persist()}};'''
SHOTS = Path(sys.argv[1]) if len(sys.argv) > 1 else None
STEP = [{'type': 'step', 'text': 'Cook.'}]


def run(browser, name):
    c, p, errors, prefix = sb.open_page(browser, name)
    light = lambda n: p.evaluate('n=>t4.light(n)', n)
    assert light('Test Wraps Recipe with Best Dip!') == 'Test Wraps with Best Dip' and light('Test Loaf Recipe - Soft') == 'Test Loaf - Soft'
    assert light('Test Family Recipe with Love') == '' and light("Grandpa's Recipe with Plums") == '' and light('Recipe with Plums') == ''
    p.evaluate('t4.clear()')
    tags = lambda *a: p.evaluate('a=>t4.tags(...a)', list(a))
    assert tags('Test Buns (easy, gluten free)', 'Test Buns', []) == ['Gluten-free', 'Easy'] and tags('Easy Buns (soft)', 'Easy Buns', []) == []
    assert tags('Test Beans (InstaPot)', 'Test Beans', ['instant pot']) == [] and tags('Test Rice (uneasy)', 'Test Rice', []) == []
    add = lambda n, **o: p.evaluate('o=>tidyT.add(o)', {'name': n, 'ingredients': ['x'], 'instructions': STEP, **o})
    add('Tagged Already', labels=['dairy free', 'Crockpot', 'Company'])
    add('Test Beans (Instant Pot)', labels=['Company']); add('Test Muffins (no butter, dairy-free, easy!)'); add('Test Chili (Slow Cooker)')
    add('Test Dumplings Recipe'); add('Test Rub (easy) Mix', spiceMix={'usedIn': []})
    p.evaluate("t4.link('Test Beans (Instant Pot)','lg-tag')")
    open_tidy(p); p.locator('.tidy-job[data-job=names]').click(); p.wait_for_timeout(300)
    page = p.locator('.tidy-page').last; toast = p.locator('.serving-undo-toast')
    page.get_by_role('radio', name='Strong').click(); p.wait_for_timeout(200)
    row = lambda n: page.locator('.tidy-name-row', has_text=n)
    chips = lambda n: row(n).locator('.tidy-name-tag').all_inner_texts()
    assert chips('Test Beans') == ['Instant Pot'] and chips('Test Muffins') == ['dairy free', 'Easy'] and chips('Test Chili') == ['Crockpot'], 'her own spelling is reused'
    assert chips('Test Dumplings') == [] and row('Test Dumplings').locator('.tidy-name-tags').is_hidden() and chips('Test Rub') == []
    easy = row('Test Muffins').get_by_role('button', name='Add tag Easy'); assert easy.get_attribute('aria-pressed') == 'true'
    easy.click(); assert easy.get_attribute('aria-pressed') == 'false' and row('Test Muffins').locator('input').is_checked(), 'only the tag changes'
    # the name keeps its place in the row; an unticked name offers no tag
    row('Test Chili').locator('input').uncheck(); assert row('Test Chili').locator('.tidy-name-tags').is_hidden(); row('Test Chili').locator('input').check()
    assert row('Test Chili').locator('.tidy-name-tags').is_visible()
    left = row('Test Beans').evaluate("r=>[r.querySelector('.tidy-new-name').getBoundingClientRect().left,r.querySelector('.tidy-name-tags .tidy-meta').getBoundingClientRect().left]")
    assert abs(left[0] - left[1]) < 1.5, left
    assert row('Test Beans').locator('.tidy-name-tag').bounding_box()['height'] >= 40 and page.locator('.tidy-body').evaluate('e=>e.scrollWidth<=e.clientWidth')
    if SHOTS: p.screenshot(path=str(SHOTS / (name.split('.')[0] + '-tags.png')))
    # a typed name that keeps the word needs no tag; the choice survives a level change
    row('Test Chili').locator('.tidy-edit-name').click(); p.wait_for_timeout(300)
    p.get_by_label('Name', exact=True).fill('Slow Cooker Test Chili'); p.get_by_label('Save name').click(); p.wait_for_timeout(300); assert chips('Test Chili') == []
    page.get_by_role('radio', name='Light').click(); p.wait_for_timeout(200); page.get_by_role('radio', name='Strong').click(); p.wait_for_timeout(200)
    assert easy.get_attribute('aria-pressed') == 'false'
    page.locator('.tidy-rename-all').click(); p.wait_for_timeout(300)
    assert '5 recipes renamed, 2 tags added' in toast.inner_text(), toast.inner_text()
    if SHOTS: p.screenshot(path=str(SHOTS / (name.split('.')[0] + '-tagged.png')))
    L = lambda n: p.evaluate('n=>t4.labels(n)', n)
    assert L('Test Beans') == [['Company', 'Instant Pot']] * 2, 'both copies, old tags kept'
    assert L('Test Muffins') == [['dairy free']] and L('Slow Cooker Test Chili') == [[]] and L('Test Rub Mix') == [[]]
    toast.get_by_role('button', name='Undo').click(); p.wait_for_timeout(300)
    assert L('Test Beans (Instant Pot)') == [['Company']] * 2 and L('Test Muffins (no butter, dairy-free, easy!)') == [[]], 'one Undo for names and tags'
    assert not errors, errors
    c.close(); print(name, 'ok')


if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
        for f in ('index.html', 'meal-rotation-test.html'):
            run(b, f)
        b.close()
