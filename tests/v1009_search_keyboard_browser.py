"""v1009 (her note 2026-12-25 10:09 PM): lowering the phone keyboard no longer closes the Recipes search results. They stay open and grow into the
space down to the bottom bar, the floating + is hidden meanwhile, and they close on a result, the X, a tap outside, Escape or another Back.
The keyboard is imitated by a shorter window. Checks both app files, that no Back step is left over, and that the page does not jump.
Run: python3 tests/v1009_search_keyboard_browser.py  (360px shots in /tmp/v1009)"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402
OUT = Path('/tmp/v1009'); OUT.mkdir(parents=True, exist_ok=True)
sb.fixture.HOOK += "window.v1009={run:code=>eval(code)};"


def run(browser, name):
    tag = name.split('.')[0]
    c, p, errors, _ = sb.open_page(browser, name); p.set_viewport_size({'width': 360, 'height': 740})
    ev = lambda code: p.evaluate('c=>v1009.run(c)', code)
    ev("cats.push('Zdrinks');for(let i=0;i<30;i++)meals.push({id:900+i,name:'Lemonade number '+i+(i==3?' with a very long name that wraps onto a second line':''),cat:'Zdrinks',rotation:true,recipeStatus:'rotation',ingredients:i==5?['1 cup zzqmint']:[]});for(let g=0;g<12;g++)cats.push('Filler '+g);persist();syncIngredientMaster();showTop=true;render()"); p.wait_for_timeout(500)
    for tab in ('grocery', 'groups'): p.locator('#mealBottomNav [data-destination=%s]' % tab).click(); p.wait_for_timeout(400)
    bar = p.locator('.groups-page-search'); panel = p.locator('.groups-search-panel'); nav = p.locator('#mealBottomNav'); fab = p.locator('.add-recipe-fab')
    clean = lambda: ev("[groupDialogStack.length,!!window.history.state?.mealRotationGroupDialog,document.body.classList.contains('groups-search-open')]")
    bottom = lambda loc: loc.bounding_box()['y'] + loc.bounding_box()['height']
    focused = lambda: p.evaluate("document.activeElement?.classList.contains('groups-page-search')")

    def keyboard(up):
        for h in ((600, 430) if up else (560, 740)):
            p.set_viewport_size({'width': 360, 'height': h}); p.wait_for_timeout(50)
        p.wait_for_timeout(350)

    def begin(text='lemonade'):
        p.evaluate('window.scrollTo(0,0)'); bar.click(); keyboard(True); bar.fill(text); p.wait_for_timeout(200)
        assert panel.is_visible() and (bottom(panel) <= 430 or panel.bounding_box()['height'] <= 101), ('fits above the keyboard, or its smallest size', panel.bounding_box())

    def lowered():
        keyboard(False); assert not focused(), 'the app gives up the field when the keyboard goes'
        assert panel.is_visible() and bar.input_value() == 'lemonade' and bar.get_attribute('aria-expanded') == 'true'
        assert nav.is_visible() and 640 <= bottom(panel) <= nav.bounding_box()['y'], ('uses the freed space', bottom(panel), nav.bounding_box())
        assert not fab.count() or fab.evaluate("e=>getComputedStyle(e).visibility") == 'hidden'
        assert p.get_by_label('Clear search').is_visible()

    def closed(text=''):
        p.wait_for_timeout(450); assert panel.is_hidden() and clean() == [0, False, False], clean(); assert bar.input_value() == text
        assert not fab.count() or fab.evaluate("e=>getComputedStyle(e).visibility") == 'visible'
    assert clean() == [0, False, False]
    # the keyboard goes down: the results stay; scrolling them and ticking ingredients keeps them, without calling the keyboard back
    begin(); p.screenshot(path=str(OUT / (tag + '-1-keyboard.png'))); lowered(); p.screenshot(path=str(OUT / (tag + '-2-lowered.png')))
    box = p.locator('.groups-search-results'); box.evaluate('e=>e.scrollTop=300'); p.wait_for_timeout(100); assert panel.is_visible() and box.evaluate('e=>e.scrollTop') == 300
    p.get_by_label('Search ingredients too').click(); p.wait_for_timeout(150); assert panel.is_visible() and not focused(); p.get_by_label('Search ingredients too').click()
    # Back closes them and stays on Recipes; tapping the box opens them again with the same text
    p.go_back(); closed('lemonade'); assert ev('showTop') is False and p.locator('.master-categories').is_visible()
    bar.click(); p.wait_for_timeout(200); assert panel.is_visible() and p.locator('.groups-search-result').count() == 30
    p.keyboard.press('Escape'); closed('lemonade')
    # the X
    begin(); lowered(); p.get_by_label('Clear search').click(); closed('')
    # a tap outside only closes, on an empty spot; on something it also does what was tapped
    begin(); lowered(); p.mouse.click(180, 20); closed('lemonade')
    begin(); lowered(); nav.locator('[data-destination=grocery]').click(); p.wait_for_timeout(500)
    assert ev('groceryTabActive') is True and clean() == [0, False, False], clean()
    p.go_back(); p.wait_for_timeout(500); assert ev('showTop') is False and p.locator('.groups-page-search').is_visible(), 'one Back returns to Recipes'
    p.locator('[data-recipes-tab=all]').click(); p.wait_for_timeout(300)  # v1052: the filter is on All recipes, with the same search box
    begin(); lowered(); p.locator('.master-filter-groups').click(); p.wait_for_timeout(500)
    d = p.locator('[role=dialog][aria-label="Filter recipes"]'); assert d.is_visible() and panel.is_hidden(); p.go_back(); p.wait_for_timeout(500); assert d.count() == 0; closed('lemonade')
    p.locator('[data-recipes-tab=groups]').click(); p.wait_for_timeout(300); assert bar.input_value() == ''
    # the page does not jump when it was scrolled while the results were open
    begin(); lowered(); p.evaluate('window.scrollTo(0,150)'); p.wait_for_timeout(150); p.mouse.click(5, 400); closed('lemonade'); assert abs(p.evaluate('scrollY') - 150) < 3, p.evaluate('scrollY')
    # a result opens its recipe; Back returns to Recipes, not further
    begin(); lowered(); p.locator('.groups-search-result').nth(6).click(); p.wait_for_timeout(800); assert p.locator('#recipeViewer').is_visible()
    p.go_back(); p.wait_for_timeout(700); assert p.locator('#recipeViewer').count() == 0 or p.locator('#recipeViewer').is_hidden(); closed('lemonade'); assert ev('showTop') is False
    # the arrow and a group, with the keyboard up or down
    for lower in (False, True):
        begin(); lower and lowered(); p.locator('.recipe-search-locate').nth(4).click(); lower or keyboard(False)
        p.wait_for_selector('.master-category-meal.preparation-meal-target', timeout=4000); closed(''); y = p.locator('.preparation-meal-target').bounding_box()['y']; assert 0 < y < 440, y; p.wait_for_timeout(2200)
        begin('zdri'); lower and keyboard(False); p.locator('.groups-search-group').click(); lower or keyboard(False)
        p.wait_for_selector('.master-category-card.preparation-meal-target', timeout=4000); closed(''); y = p.locator('.preparation-meal-target').bounding_box()['y']; assert 0 < y < 440, y; p.wait_for_timeout(2200)
    # a redraw of the page while the results are open leaves nothing behind
    begin(); ev('renderList()'); keyboard(False); p.wait_for_timeout(300); assert clean() == [0, False, False], clean()
    # few results: the list is only as tall as it needs to be
    begin('number 17'); keyboard(False); assert panel.is_visible() and panel.bounding_box()['height'] < 140
    assert not errors, errors
    c.close(); print('PASS', name)


with sync_playwright() as pw:
    b = pw.chromium.launch()
    for n in ('index.html', 'meal-rotation-test.html'):
        run(b, n)
    b.close()
