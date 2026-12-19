"""v861 (S217): a link opens one recipe, for the Today app: index.html?recipe=<mealId>[&plan=<planId>&date=<YYYY-MM-DD>]
(meal-rotation-test.html the same). It opens like a tap in the app (with plan and date: as that day's meal or side), the parameters
are removed at once, Back closes the recipe, a reload does not reopen it, an unknown or deleted recipe opens the app as usual.
The hand-off meals also carry sideIds (null for a simple side). Both app files. Run: python3 tests/v861_recipe_link_browser.py"""
import sys, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
sb.fixture.HOOK += r'''window.h861={
 viewer:()=>recipeViewer?{id:String(recipeViewer.mealId??recipeViewer.meal?.id),context:recipeViewer.context||null,title:document.querySelector('#recipeViewer h2, #recipeViewer .recipe-view-title')?.textContent||''}:null,
 hand:()=>{writeMealTodoHandoff();return mealTodoHandoff().meals},
 del:id=>{const m=meals.find(x=>String(x.id)===String(id));m.deletedRecipe=true;persist();return true},
 name:id=>meals.find(x=>String(x.id)===String(id)).name,
 tab:()=>[showTop,groceryTabActive,allMealsActive]
};'''


def run(b, name):
    c, p, errors, _ = sb.open_page(b, name)
    ev = p.evaluate
    ev('follow126.rules()'); p.wait_for_timeout(300)
    meals = ev('h861.hand()'); row = [m for m in meals if m['date'] == '2026-11-17'][0]
    assert len(row['sideIds']) == len(row['sides']) and row['sides'][-1] == 'Butter' and row['sideIds'][-1] is None and row['sideIds'][0], row
    base = 'http://batch1.test/' + name
    # the main meal, as that day's meal
    p.goto(base + '?recipe=%s&plan=%s&date=%s' % (row['mealId'], row['planId'], row['date'])); p.wait_for_timeout(1500)
    v = ev('h861.viewer()'); assert v and v['id'] == row['mealId'], v
    assert v['context'] and v['context']['planId'] == 'original' and v['context']['day'] == 'Tuesday', v
    assert p.url == base, ('parameters removed', p.url)
    assert p.locator('#recipeViewer').is_visible()
    assert ev("!document.querySelector('#recipeViewer :focus-visible')"), 'v863: no focus ring on the X'
    assert ev("!!document.activeElement.closest('#recipeViewer')"), 'focus stays in the recipe'
    p.screenshot(path='/tmp/v861-%s-main.png' % name.split('.')[0])
    p.go_back(); p.wait_for_timeout(600)
    assert ev('h861.viewer()') is None and ev('h861.tab()')[0] is True and not ev('h861.tab()')[1], 'Back closes it, on Meals'
    p.reload(); p.wait_for_timeout(1500); assert ev('h861.viewer()') is None, 'reload does not reopen'
    # a side, as that day's side
    sid = row['sideIds'][0]
    p.goto(base + '?recipe=%s&plan=%s&date=%s' % (sid, row['planId'], row['date'])); p.wait_for_timeout(1500)
    v = ev('h861.viewer()'); assert v and v['id'] == sid and v['context'] and v['context']['parentId'] == row['mealId'], v
    # recipe only (no plan or date): opens plainly
    p.goto(base + '?recipe=' + sid); p.wait_for_timeout(1500)
    v = ev('h861.viewer()'); assert v and v['id'] == sid, v
    # unknown, deleted, junk date: the app opens as usual
    for q in ['?recipe=99999', '?recipe=', '?recipe=%s&plan=nope&date=2026-99-99' % row['mealId']]:
        p.goto(base + q); p.wait_for_timeout(1300); v = ev('h861.viewer()')
        assert (v is None) if 'nope' not in q else (v and v['context'] is None), (q, v)
        assert p.url == base, p.url
    ev('h861.del(%s)' % json.dumps(sid))
    p.goto(base + '?recipe=' + sid); p.wait_for_timeout(1300); assert ev('h861.viewer()') is None, 'deleted recipe'
    assert not errors, errors
    c.close(); print(name, 'PASS')


with sync_playwright() as pw:
    b = pw.chromium.launch()
    for n in ['index.html', 'meal-rotation-test.html']:
        run(b, n)
    b.close()
