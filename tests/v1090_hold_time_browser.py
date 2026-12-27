"""S346: Settings > Display > General > Hold time (Short, Medium, Long) sets every hold, with a spot to try it; X puts it back. With Short, a tap stays a tap and a scroll that
starts with a rest opens nothing: items, the store icon, a recipe step. Real touch input (CDP), both app files. Run: python3 tests/v1090_hold_time_browser.py [file]"""
import json, sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
sb.fixture.HOOK += "window.h1090={x:src=>eval(src)};"
OUT = Path('/tmp/v1090'); OUT.mkdir(exist_ok=True)


def run(browser, name):
    app = name.split('.')[0]; st = 'testStorage' if 'test' in name else 'localStorage'
    c, p, errors, _ = sb.open_page(browser, name, height=800); cdp = c.new_cdp_session(p)
    ev = lambda code: p.evaluate('h1090.x(%s)' % json.dumps(code)); wait = lambda n=300: p.wait_for_timeout(n)
    def finger(kind, x=0, y=0): cdp.send('Input.dispatchTouchEvent', {'type': kind, 'touchPoints': [] if kind == 'touchEnd' else [{'x': x, 'y': y}]})
    def hold(el, ms, move=0, dx=None):
        el.evaluate("e=>e.scrollIntoView({block:'center',behavior:'instant'})"); wait(80); b = el.bounding_box(); x, y = b['x'] + (dx or min(b['width'] / 2, 40)), b['y'] + min(b['height'] / 2, 16)
        finger('touchStart', x, y); wait(ms)
        for i in range(1, 7) if move else (): finger('touchMove', x, y + move * i / 6); wait(20)
        finger('touchEnd'); wait(450)
    top = lambda: p.evaluate("()=>{const d=[...document.querySelectorAll('[role=dialog]')].filter(e=>e.getClientRects().length&&getComputedStyle(e).visibility!=='hidden'&&!e.classList.contains('recipe-viewer')).at(-1);return d?(d.getAttribute('aria-label')||d.querySelector('h3,strong')?.textContent):null}")
    editing = lambda: ev("editId===null?null:meals.find(m=>String(m.id)===String(editId))?.name")
    def leave():
        for _ in range(4):
            if editing() is None and top() is None: return
            p.go_back(); wait(400)
    def settings(): p.click('#settings'); wait(400); p.evaluate("()=>{for(const s of ['.settings-group[data-settings-group=display]','.settings-subgroup'])document.querySelector(s).open=true}"); wait(200)
    pick = lambda v: (p.locator('input[name=holdTime][value=%s]' % v).tap(), wait(100))
    ev("follow126.home()"); wait(); settings(); assert p.locator('input[name=holdTime]:checked').get_attribute('value') == 'medium'; box = p.locator('.hold-try')
    pick('short'); hold(box, 380); assert box.inner_text() == 'That was a hold', box.inner_text(); hold(box, 120); assert box.inner_text() == 'That was a tap', box.inner_text(); p.screenshot(path=str(OUT / (app + '-setting.png')))
    p.click('[aria-label="Cancel settings"]'); wait(500); assert ev('holdTime()') == 'medium', 'X puts it back'
    settings(); pick('short'); p.click('[aria-label="Save settings"]'); wait(500); assert ev('[holdTime(),holdMs()]') == ['short', 300] and ev("%s.getItem('sharedHandoffV1:holdTime')" % st) == 'short'
    if 'test' in name: assert p.evaluate("localStorage.getItem('sharedHandoffV1:holdTime')") is None, 'the real app keeps its own'

    ev("showTop=false;allMealsActive=false;setRecipesTab('all');renderList({readOnly:true})"); wait(400); row = lambda: p.locator('.all-recipes-row .master-category-meal-name').nth(1)
    for rest in (0, 100, 250, 380): hold(row(), rest, move=70); assert editing() is None and top() is None and not ev('!!recipeViewer'), ('a scroll after', rest)
    n = row().inner_text(); hold(row(), 380); assert editing() == n, editing(); leave()
    # the Shopping List: an item, its store icon
    ev("%s.setItem('mealRotationGroceryPeriodV1','current');%s.setItem('mealRotationGroceryViewV1','combined');showTop=true;allMealsActive=false;aiTabActive=false;groceryTabActive=true;editId=null;renderList({readOnly:true})" % (st, st)); wait()
    ev("%s.setItem(SHOPPING_LINKS_KEY,'walmart');renderList({readOnly:true})" % st); wait()
    item = lambda: p.locator('.grocery-aisle .grocery-ingredient-name').first
    hold(item(), 200, move=70); assert top() is None, 'a scroll'; hold(item(), 380); assert top() == 'Edit grocery item', top(); leave()
    if p.locator('.grocery-shopping-link:visible').count():
        icon = lambda: p.locator('.grocery-shopping-link:visible').first; hold(icon(), 380, move=70, dx=16); assert top() is None, ('a scroll from the store icon', top()); hold(icon(), 380, dx=16); assert top(), 'the store icon opens its window'; print('  store icon:', top()); leave()
    else: print('  no store icons shown')
    # a recipe step
    ev("follow126.home();openSavedMealRecipe(meals.find(m=>m.id===2))"); wait(600); step = lambda: p.locator('.recipe-viewer-steps .cooking-item').first
    hold(step(), 380, move=70); assert not ev('!!recipeViewer.linkEdit'), 'a scroll from a step'; hold(step(), 380); assert ev('!!recipeViewer.linkEdit'), 'a held step edits its links'; ev("recipeViewer.linkEdit=null;renderRecipeViewer()"); wait(); p.go_back(); wait(600)
    if ev('!!recipeViewer'): p.go_back(); wait(500)
    # Long
    ev("setHoldTime('long');showTop=false;allMealsActive=false;setRecipesTab('all');renderList({readOnly:true})"); wait(400); hold(row(), 650); assert editing() is None, 'Long needs longer'
    if ev('!!recipeViewer'): p.go_back(); wait(600)
    hold(row(), 900); assert editing(), 'Long: a hold'; leave()
    assert not errors, errors
    c.close(); print('ok', name)


if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for name in sys.argv[1:] or ('index.html', 'meal-rotation-test.html'): run(b, name)
        b.close()
