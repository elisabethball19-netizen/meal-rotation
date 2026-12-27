"""S261 (her pick 2026-12-23 3:05 PM): the Meal Groups search bar finds meal groups too. A matching group is listed above the meals
('Meal group · N meals'); tapping it opens its section, leaves the group closed (v939), puts it a little above the middle of the page (v941)
with the tapped to-do's highlight, and clears the search. The All recipes tab finds recipes only (v1058).
Checks: word-start matching (2+ letters, plurals, accents), meals still found, none text, Enter, folded section, filter on,
an empty group, a long name, nothing saved or added to Undo, both app files.
Run: python3 tests/v938_search_groups_browser.py  (360px shots in /tmp/v938)"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402
OUT = Path('/tmp/v938'); OUT.mkdir(parents=True, exist_ok=True)
LONG = 'Slow cooker and Instant Pot weeknight dinners for the whole family'
sb.fixture.HOOK += "window.v938={run:code=>eval(code)};"


def run(browser, name):
    tag = name.split('.')[0]
    c, p, errors, _ = sb.open_page(browser, name); p.set_viewport_size({'width': 360, 'height': 740})
    ev = lambda code: p.evaluate('c=>v938.run(c)', code)
    ev("cats.push('Zdrinks','Zcafé bar',%r);for(let i=0;i<14;i++)meals.push({id:900+i,name:i?'Lemonade number '+i:'Berry zdrink smoothie',cat:'Zdrinks',rotation:true,recipeStatus:'rotation',ingredients:[]});persist();for(const g of ['Zdrinks','Zcafé bar',%r])saveMealGroupSettings(g,g,false,false)" % (LONG, LONG))
    ev("showTop=false;groceryTabActive=false;aiTabActive=false;allMealsActive=false;render()"); p.wait_for_timeout(500)
    bar = p.locator('.groups-page-search'); groups = p.locator('.groups-search-group'); assert bar.get_attribute('placeholder') == 'Search recipes or groups'
    names = lambda: groups.locator('.groups-search-name').all_inner_texts()

    def search(text):
        bar.click(); bar.fill(text); p.wait_for_timeout(250)

    def landed(cat):
        card = p.locator('.master-category-card[data-category="%s"]' % cat)
        p.wait_for_function("c=>document.querySelector('.master-category-card[data-category=\"'+c+'\"]')?.classList.contains('preparation-meal-target')", arg=cat, timeout=4000)
        assert card.is_visible() and card.locator('.master-category-title').get_attribute('aria-expanded') == 'false', cat + ' should stay closed'
        assert 'preparation-phone-feedback' in card.evaluate('e=>getComputedStyle(e).animationName') and p.locator('.preparation-meal-target').count() == 1
        box = card.bounding_box(); nav = p.locator('#mealBottomNav').bounding_box()['y']
        at_end = p.evaluate('scrollY+innerHeight>=document.documentElement.scrollHeight-2')  # the last groups on a short page cannot go higher
        assert box['y'] >= 0 and (box['y'] + box['height'] / 2 <= nav / 2 + 2 or at_end and box['y'] + box['height'] < nav), (cat, box, nav)
        assert p.locator('.groups-search-panel').is_hidden() and bar.input_value() == ''
        return box['y']
    # one letter lists meals only; two list the group first, then the meals
    search('z'); assert names() == []
    search('zd'); assert names() == ['Zdrinks'], names()
    first = p.locator('.groups-search-result').first; assert first.inner_text().split('\n') == ['Zdrinks', 'Meal group · 14 meals'], first.inner_text()
    assert 'Berry zdrink smoothie' in p.locator('.groups-search-result .groups-search-name').all_inner_texts()
    p.screenshot(path=str(OUT / (tag + '-1-results.png')))
    # singular / plural / accents / several words / start of a word only
    for q, want in (('zdrink', ['Zdrinks']), ('ZDRINKS', ['Zdrinks']), ('zcafes', ['Zcafé bar']), ('bar zca', ['Zcafé bar']), ('instant pot', [LONG]), ('drinks', []), ('!!', [])):
        search(q); assert names() == want, (q, names())
    assert p.locator('.groups-search-none').inner_text() == 'No matching meals or groups.' if p.locator('.groups-search-none').count() else True
    search('qqqq'); assert p.locator('.groups-search-none').inner_text() == 'No matching meals or groups.'
    search('zcafe'); assert p.locator('.groups-search-none').count() == 0 and groups.first.inner_text().endswith('0 meals')
    # a tap goes there from a folded section, and nothing is saved or undoable
    ev("setGroupPageSectionOpen('other',false);masterExpandedCategories.clear();renderList()"); p.wait_for_timeout(300)
    assert not p.locator('.master-category-card[data-category="Zdrinks"]').is_visible()
    before = ev("JSON.stringify([meals,cats])"); undo = ev("history.length")
    search('zdri'); groups.first.click(); landed('Zdrinks'); p.wait_for_timeout(450)
    p.screenshot(path=str(OUT / (tag + '-2-arrived.png')))
    p.wait_for_timeout(2300); assert p.locator('.preparation-meal-target').count() == 0, 'the highlight fades'
    assert ev("JSON.stringify([meals,cats])") == before and ev("history.length") == undo
    # already in the upper two thirds: the page stays where it is
    p.locator('.master-category-card[data-category="Zdrinks"]').evaluate("e=>{scrollTo({top:scrollY+e.getBoundingClientRect().top-200,behavior:'instant'})}"); p.wait_for_timeout(300)
    y0 = p.locator('.master-category-card[data-category="Zdrinks"]').bounding_box()['y']; y = p.evaluate('scrollY'); bar.evaluate("(e,q)=>{e.focus({preventScroll:true});e.value=q;e.dispatchEvent(new Event('input'));document.querySelector('.groups-search-group').click()}", 'zdri'); top = landed('Zdrinks'); assert abs(p.evaluate('scrollY') - y) < 2, (y0, top)
    # an open group closes, so it lands closed too
    p.locator('.master-category-card[data-category="Zdrinks"] .master-category-title').click(); p.wait_for_timeout(700); p.evaluate('window.scrollTo(0,0)'); search('zdri'); groups.first.click(); landed('Zdrinks')
    # v941: a slow press still counts (the list used to close under the finger), and the slide waits for the phone keyboard to close
    p.evaluate('window.scrollTo(0,0)'); search('zdri'); box = groups.first.bounding_box(); p.mouse.move(box['x'] + 40, box['y'] + 20); p.mouse.down(); p.wait_for_timeout(250); assert groups.first.is_visible(); p.mouse.up(); landed('Zdrinks')
    for wait in (30, 100, 300):
        p.wait_for_timeout(2300); p.evaluate('window.scrollTo(0,0)'); p.locator('#mealBottomNav [data-destination=groups]').click(); p.wait_for_timeout(300)
        bar.click(); p.set_viewport_size({'width': 360, 'height': 430}); search('zdri'); groups.first.click(); p.wait_for_timeout(wait)
        for h in (520, 640, 740): p.set_viewport_size({'width': 360, 'height': h}); p.wait_for_timeout(40)
        landed('Zdrinks'); p.wait_for_timeout(300); landed('Zdrinks')
    # Enter opens the first result; an empty group works too
    p.evaluate('window.scrollTo(0,0)'); search('zcaf'); p.keyboard.press('Enter'); landed('Zcafé bar')
    # a long name wraps inside the drop-down
    p.evaluate('window.scrollTo(0,0)'); p.wait_for_timeout(200); search('instant'); assert groups.first.evaluate('e=>e.scrollWidth<=e.clientWidth')
    p.screenshot(path=str(OUT / (tag + '-3-long.png'))); groups.first.click(); landed(LONG)
    # v1058: All recipes finds no groups; with a filter on there, Groups still finds and opens them
    ev("groupsFacets={presets:['favorite'],tags:[]};setRecipesTab('all');renderList()"); p.evaluate('window.scrollTo(0,0)'); p.wait_for_timeout(300)
    search('zdri'); assert names() == [], names(); ev("groupsPageSearch='';setRecipesTab('groups');renderList()"); p.wait_for_timeout(300); search('zdri'); assert names() == ['Zdrinks'], ('filter on', names()); groups.first.click(); landed('Zdrinks')
    assert ev('recipesTab()') == 'groups' and ev('groupsFacetsOn()') is True and p.locator('.groups-facet-line').count() == 0
    # Back after a jump does not reopen the search; a meal result still opens its recipe
    p.evaluate('window.scrollTo(0,0)'); search('berry zdrink'); assert names() == []
    p.locator('.groups-search-result').first.click(); p.wait_for_timeout(900); assert p.locator('#recipeViewer').is_visible()
    p.go_back(); p.wait_for_timeout(700)
    # v941 (her ask 3:34 PM): the arrow on a recipe result goes to the meal in its group, not to the recipe
    ev("meals.push({id:950,name:'Qqpaused stew',cat:'Rice',rotation:false,recipeStatus:'up-next',ingredients:[]},{id:951,name:'Qqloose soup',cat:'',rotation:false,ingredients:[]});persist();masterExpandedCategories.clear();setMasterRecipeSectionOpen('Rice',false,false);renderList()"); p.wait_for_timeout(300)

    def show(text, meal, filtered=False):
        if filtered: ev("groupsFacets={presets:['favorite'],tags:[]};setRecipesTab('all');renderList()")
        p.evaluate('window.scrollTo(0,0)'); p.wait_for_timeout(200); search(text)
        row = p.locator('.groups-search-row').first; arrow = row.get_by_role('button', name='Show %s in its group' % meal)
        a, r = arrow.bounding_box(), row.bounding_box(); assert a['width'] >= 40 and a['height'] >= 40 and a['x'] + a['width'] <= r['x'] + r['width'], (a, r)
        arrow.click(); p.wait_for_selector('.preparation-meal-target:is(.master-category-meal,.unassigned-row)', timeout=4000)
        t = p.locator('.preparation-meal-target'); assert t.count() == 1 and meal in t.inner_text(), t.all_inner_texts()
        tb = t.bounding_box(); nav = p.locator('#mealBottomNav').bounding_box()['y']; assert 0 <= tb['y'] and tb['y'] + tb['height'] < nav, (meal, tb)
        assert p.locator('#recipeViewer').count() == 0 or p.locator('#recipeViewer').is_hidden(); assert ev('recipesTab()') == 'groups' and bar.input_value() == ''
        p.wait_for_timeout(2300)
    show('lemonade number 9', 'Lemonade number 9'); assert 'master-category-open' in p.locator('.master-category-card[data-category="Zdrinks"]').get_attribute('class')
    show('qqpaused', 'Qqpaused stew'); show('qqloose', 'Qqloose soup'); show('berry zdrink', 'Berry zdrink smoothie', filtered=True)
    search('zdri'); p.wait_for_timeout(100); assert p.locator('.groups-search-group .recipe-search-locate').count() == 0; p.screenshot(path=str(OUT / (tag + '-4-arrows.png')))
    assert not errors, errors
    c.close(); print('PASS', name)


with sync_playwright() as pw:
    b = pw.chromium.launch()
    for n in ('index.html', 'meal-rotation-test.html'):
        run(b, n)
    b.close()
