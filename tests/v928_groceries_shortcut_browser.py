"""v928 (S253): the app icon's Groceries shortcut. Both manifests list it with an address inside their scope and an icon that exists;
<page>?view=groceries opens the Groceries tab, the parameter is removed at once, Back goes to Meals, an unknown view opens the app as
usual, being away over an hour does not take the page back to Meals, and nothing saved changes. Both app files.
Run: python3 tests/v928_groceries_shortcut_browser.py"""
import sys, json
from pathlib import Path
from urllib.parse import urljoin
sys.path.insert(0, str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
ROOT = Path(__file__).resolve().parents[1]
sb.fixture.HOOK += r'''window.h928={
 tab:()=>!showTop?'groups':groceryTabActive?'grocery':allMealsActive?'all':aiTabActive?'ai':'top',
 data:()=>JSON.stringify([meals,mealPlans,cats]),undo:()=>history.length,
 away:()=>{localStorage.setItem(LAST_ACTIVE_KEY,String(Date.now()-3*IDLE_RETURN_MS))},
 back:()=>returnToMealsAfterIdle(),
 groups:()=>{openMasterCategories();pushAppViewHistory()}
};'''


def manifests():
    for file, page in [('manifest.webmanifest', 'index.html'), ('manifest-test.webmanifest', 'meal-rotation-test.html')]:
        m = json.loads((ROOT / file).read_text()); base = 'https://x.test/meal-rotation/'
        [s] = m['shortcuts']; url = urljoin(base, s['url'])
        assert s['name'] == 'Groceries' and url == base + page + '?view=groceries', s
        assert url.startswith(urljoin(base, m['scope'])), 'inside the scope'
        for i in s['icons']: assert (ROOT / i['src']).is_file(), i
        # v947: Chrome drops a shortcut's picture (blank square) when its address is also one of the app's own icons
        assert not {i['src'] for i in s['icons']} & {i['src'] for i in m['icons']}, 'shortcut needs its own icon file'


def run(b, name):
    c, p, errors, _ = sb.open_page(b, name)
    ev = p.evaluate; base = 'http://batch1.test/' + name
    def go(q):
        p.goto(base + q); p.wait_for_timeout(1300); assert p.url == base, p.url
    go(''); go('')  # the seeded data settles on its second launch
    assert ev('h928.tab()') == 'top'
    before = ev('h928.data()'); undo = ev('h928.undo()')
    go('?view=groceries'); assert ev('h928.tab()') == 'grocery'
    assert p.locator('#mealBottomNav [aria-current=page]').get_attribute('data-destination') == 'grocery'
    assert p.locator('.meal-plan-grocery').first.is_visible() and ev('scrollY') == 0
    assert ev('h928.data()') == before and ev('h928.undo()') == undo, 'nothing saved changes'
    p.screenshot(path='/tmp/v928-%s.png' % name.split('.')[0])
    p.go_back(); p.wait_for_timeout(500); assert ev('h928.tab()') == 'top', 'Back goes to Meals'
    # from another page of the app that is already open
    ev('h928.groups()'); assert ev('h928.tab()') == 'groups'
    go('?view=groceries'); assert ev('h928.tab()') == 'grocery'
    # with a recipe left open
    row = json.loads(before)[0][0]['id']
    go('?recipe=%s' % row); assert p.locator('#recipeViewer').is_visible()
    go('?view=groceries'); assert ev('h928.tab()') == 'grocery' and not p.locator('#recipeViewer').count()
    # last used hours ago
    ev('h928.away()'); go('?view=groceries')
    assert ev('h928.back()') is False and ev('h928.tab()') == 'grocery', 'stays after hours away'
    for q in ['?view=', '?view=nope']:
        go(q); assert ev('h928.tab()') == 'top', q
    assert not errors, errors
    c.close(); print(name, 'PASS')


manifests()
with sync_playwright() as pw:
    b = pw.chromium.launch()
    for n in ['index.html', 'meal-rotation-test.html']:
        run(b, n)
    b.close()
