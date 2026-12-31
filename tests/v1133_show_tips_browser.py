"""v1133 (S387): 'Show tips for this page' is the first row in Help, instead of an (i) on the page and rows in the three-dots menus.
It brings back only the tips of the page she is on; muted while none is closed; not there on Menu, All recipes and Ask AI. A recipe page has it in its three dots while a tip is closed.
Run: python3 tests/v1133_show_tips_browser.py [index.html|meal-rotation-test.html] (shots in /tmp/v1133)"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
sb.fixture.HOOK += "window.h1131={x:src=>eval(src)};"
OUT = Path('/tmp/v1133'); OUT.mkdir(exist_ok=True)


def run(browser, name):
    app = name.split('.')[0]
    c, p, errors, _ = sb.open_page(browser, name); p.set_viewport_size({'width': 360, 'height': 740}); p.set_default_timeout(5000); p.on('pageerror', lambda e: errors.append(str(e)))
    x = lambda src: p.evaluate('s=>h1131.x(s)', src); wait = p.wait_for_timeout
    row = p.locator('.help-tips-row:not(.help-video-row)'); x("(()=>{const m=readHiddenTips();m['meals-video']=true;writeHiddenTips(m);render()})()"); tips = p.locator('#list [data-page-tip]:visible')
    def page(key, tab='groups'):
        x("showTop=" + str(key != 'groups').lower() + ";groceryTabActive=" + str(key == 'grocery').lower() + ";aiTabActive=" + str(key == 'ai').lower() + ";allMealsActive=" + str(key == 'all').lower() + ";setRecipesTab('" + tab + "');render()"); wait(200)
    def help_(): p.locator('#help').click(); wait(200)
    def close(): p.locator('[aria-label=Close]').last.click(); wait(200)
    def no_icon(): assert p.locator('#list [title="Show tips"]:visible,#list [aria-label="Show tips"]:visible').count() == 0
    pages = [('top', 'groups'), ('groups', 'groups'), ('groups', 'notes'), ('grocery', 'groups')]
    for key, tab in pages:
        page(key, tab); n = tips.count(); assert n, (key, tab); help_()
        assert row.count() == 1 and row.is_disabled() and row.evaluate('e=>e.parentElement.firstElementChild===e'), (key, tab); close()
        while tips.count(): tips.first.get_by_role('button', name='Hide this tip').click(); wait(80)
        no_icon(); help_(); assert row.is_enabled() and row.inner_text() == 'Show tips for this page'; p.screenshot(path=OUT / f'{app}-{key}-{tab}.png'); close()
    x("showMealPlanTabs=true;setWeekMenu(true);if(mealPlans.length<2)mealPlans.push({...JSON.parse(JSON.stringify(mealPlans[0])),id:'h1131',name:'Lunch'});0")
    for key, tab in (('all', 'groups'), ('groups', 'all'), ('ai', 'groups')): page(key, tab); help_(); assert row.count() == 0, (key, tab); close()
    x('showMealPlanTabs=false;setWeekMenu(null);mealPlans.length=1;0')
    # one page at a time, and it stays
    for i, (key, tab) in enumerate(pages):
        page(key, tab); assert tips.count() == 0, (key, tab, 'came back too early'); p.evaluate('scrollTo(0,300)'); help_(); row.click(); wait(300)
        assert p.locator('.help-heading').count() == 0 and tips.count() and p.evaluate('scrollY') == 0 and p.locator('#aiToast').count() == 0; no_icon(); p.screenshot(path=OUT / f'{app}-{key}-{tab}-back.png')
        page(key, tab); assert tips.count()
    # a tip that shows somewhere else (the + window) says so
    page('grocery'); store = 'testStorage' if 'test' in name else 'localStorage'
    x("(()=>{const m=readHiddenTips();m['grocery-import-tip']=true;writeHiddenTips(m)})()"); tips.first.get_by_role('button', name='Hide this tip').click(); x("(()=>{const m=readHiddenTips();delete m['grocery-shop-ahead-tip'];writeHiddenTips(m);render()})()"); wait(200)
    help_(); assert row.is_enabled(); row.click(); wait(200); assert x("readHiddenTips()['grocery-import-tip']") is None
    # the three dots no longer have it
    for key, label in (('grocery', 'More grocery options'), ('groups', 'More options for Recipes')):
        page(key); p.get_by_label(label).click(); wait(300); assert p.locator('.more-option-row').count() and p.get_by_role('button', name='Show tips').count() == 0; p.screenshot(path=OUT / f'{app}-{key}-menu.png'); p.go_back(); wait(300)
    # a recipe: in its three dots only while a tip is closed, at 320px too; five icons plus the notes in the bar
    page('top'); x("openRecipeViewer(meals.find(m=>m.ingredients?.length&&m.instructions?.length)||meals.find(m=>m.ingredients?.length))"); wait(500)
    top = p.locator('#recipeViewer [data-recipe-tip=recipe-top-tip]'); menu = p.locator('.recipe-show-tips')
    def dots(): p.locator('#recipeViewer .recipe-more:visible,#recipeViewer .recipe-collapsed-more:visible').first.click(); wait(300)
    dots(); assert menu.count() == 0; p.go_back(); wait(300)
    top.locator('.tip-x').click(); wait(200); assert top.is_hidden(); dots(); assert menu.is_visible(); p.screenshot(path=OUT / f'{app}-recipe-menu.png'); menu.click(); wait(600)
    assert top.is_visible() and p.locator('.compact-meal-dialog').count() == 0 and p.locator('#recipeViewer').count() == 1; p.screenshot(path=OUT / f'{app}-recipe-back.png')
    assert not errors, errors; c.close(); print('PASS', name, 'show tips', flush=True)


if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for n in sys.argv[1:] or ['index.html', 'meal-rotation-test.html']: run(b, n)
        b.close()
