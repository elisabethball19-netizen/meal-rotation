"""v650: fixes from the v649 phone test.
Rows never jump when opened (Last cooked hidden) and the pin stays level with the name line, one or two lines; no Make this week
on a one-time meal's sides; Edit groceries is rename/delete only: recipe lines show a greyed trash with a toast, lines she added
and one-time meals delete; no notes; one-time meals drop 'Recipe and grocery edits save separately'; hidden lines come back.
Run: python3 tests/v650_phone_fixes_browser.py [shots-dir]"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import importlib.util
_argv = sys.argv[:]; sys.argv = sys.argv[:1] + ['/tmp/v649-unused']
_spec = importlib.util.spec_from_file_location('v649t', str(Path(__file__).parent / 'v649_phone_fixes_browser.py'))
v649 = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(v649); sys.argv = _argv
sb = v649.sb

SHOTS = Path(sys.argv[1] if len(sys.argv) > 1 else '/tmp/v650'); SHOTS.mkdir(parents=True, exist_ok=True)
sb.fixture.HOOK += r'''window.v18={
 noCooked:()=>{showLastCooked=false;for(const m of meals)if(m.recipeStatus==='up-next'){delete m.lastCooked;m.cookedDates=[]}const r=meals.filter(m=>m.recipeStatus==='up-next'&&!m.leftoversCard);if(r[1])r[1].name='Slow-Cooker Garlic-Herb Pork Loin With Roasted Vegetables';renderList()},
 pos:sel=>{const r=document.querySelector(sel);const q=s=>r.querySelector(s).getBoundingClientRect();const n=q('.master-category-meal-name'),a=q('.master-category-meal-name'),t=q('.group-recipe-toggle');return [Math.round(n.top),Math.round(a.top+a.height/2),Math.round(t.top+t.height/2)]},
 hide:i=>{const st=typeof testStorage!=='undefined'?testStorage:localStorage;const m=meals.find(m=>String(m.id)===i);st.setItem('mealRotationHiddenShoppingLinesV1',JSON.stringify({[pendingShoppingNameKey(m,m.ingredients[0])]:true}));return pendingShoppingNameKey(m,m.ingredients[0])},
 hidden:()=>{const st=typeof testStorage!=='undefined'?testStorage:localStorage;return st.getItem('mealRotationHiddenShoppingLinesV1')}};'''


def run(browser, name):
    c, p, errors, prefix = sb.open_page(browser, name, width=360)
    ev = p.evaluate; tag = 'test' if 'test' in name else 'app'
    ev('v13.left()')
    # ---- 1. opening a row keeps its top line still; pin level with the chevron (Paused in a rotation group, and Other)
    cat = ev('v16.setup2()'); ev('v18.noCooked()'); p.wait_for_timeout(500)
    for i in (0, 1):
        sel = '[data-recipe-section="up-next"] .master-category-meal:nth-child(%d)' % (i + 2)  # v656: the caption is child 1
        before = ev('(s)=>v18.pos(s)', sel)
        p.locator(sel).locator('.group-recipe-toggle').click(); p.wait_for_timeout(500)
        after = ev('(s)=>v18.pos(s)', sel)
        assert before[0] == after[0] and abs(after[1] - after[2]) <= 1 and abs(before[1] - before[2]) <= 1, ('paused row', i, before, after)
        if i == 1: p.screenshot(path=str(SHOTS / (tag + '-1-paused-open.png')))
        p.locator(sel).locator('.group-recipe-toggle').click(); p.wait_for_timeout(400)
    p.screenshot(path=str(SHOTS / (tag + '-1b-paused-closed.png')))
    ev('v13.groupsPage("Other")'); p.wait_for_timeout(400)
    sel = '.master-category-card[data-category="Other"] .master-category-meal'
    before = ev('(s)=>v18.pos(s)', sel)
    p.locator(sel).first.locator('.group-recipe-toggle').click(); p.wait_for_timeout(500)
    after = ev('(s)=>v18.pos(s)', sel)
    assert before[0] == after[0] and abs(after[1] - after[2]) <= 1, ('Other row', before, after)
    p.screenshot(path=str(SHOTS / (tag + '-2-other-open.png')))
    # ---- 2. recipe Edit groceries: greyed trash + toast on recipe lines; no hide, no notes; hidden lines are back
    mid = ev('v16.recipe()'); p.keyboard.press('Escape'); p.wait_for_timeout(200)
    p.locator('[role=dialog]').last.locator('[aria-label="Cancel"]').last.click(); p.wait_for_timeout(300)
    ev('(i)=>v18.hide(i)', mid)
    assert ev('v18.hidden()') is not None
    p.reload(); p.wait_for_timeout(1500); ev('follow126.seed()'); p.wait_for_timeout(500)
    assert ev('v18.hidden()') is None, 'hidden lines cleared on load'
    ev('v13.left()'); mid = ev('v16.recipe()'); p.wait_for_timeout(500)
    gd = p.locator('[role=dialog]').last
    assert gd.locator('.grocery-show-removed').count() == 0
    before = ev('(i)=>v16.ingredients(i)', mid)
    gd.locator('.grocery-include-edit').first.click(); p.wait_for_timeout(300)
    ed = p.locator('[role=dialog][aria-label="Edit ingredient"]')
    labels = [b.get_attribute('aria-label') for b in ed.locator('button').all()]
    assert 'Hide from this list' not in labels and ed.locator('p').count() == 0, labels
    trash = ed.locator('.grocery-delete-locked'); assert trash.count() == 1
    trash.click(force=True); p.wait_for_timeout(300)
    assert 'Delete this ingredient in your recipe editor.' in p.locator('#aiToast').inner_text()
    assert ed.count() == 1, 'locked trash keeps the pop-up open'
    p.screenshot(path=str(SHOTS / (tag + '-3-recipe-line.png')))
    ed.locator('[aria-label="Cancel"]').click(); p.wait_for_timeout(200)
    gd.locator('input[placeholder="Add an ingredient"]').fill('Extra limes'); gd.get_by_role('button', name='Add').click(); p.wait_for_timeout(300)
    gd.locator('.grocery-include-row').filter(has_text='Extra limes').locator('.grocery-include-edit').click(); p.wait_for_timeout(300)
    ed = p.locator('[role=dialog][aria-label="Edit ingredient"]')
    assert ed.locator('.grocery-delete-locked').count() == 0 and ed.locator('p').count() == 0
    p.screenshot(path=str(SHOTS / (tag + '-4-added-line.png')))
    ed.locator('[aria-label="Delete ingredient"]').click(); p.wait_for_timeout(300)
    assert gd.locator('.grocery-include-row').filter(has_text='Extra limes').count() == 0
    gd.locator('[aria-label="Save"]').last.click(); p.wait_for_timeout(500)
    assert ev('(i)=>v16.ingredients(i)', mid) == before
    # ---- 3. one-time meal: no 'save separately' note; delete works
    ev('v16.meals()'); p.wait_for_timeout(300)
    d = 'Saturday'
    ev('(d)=>v16.dayChooser(d)', d); p.wait_for_timeout(500)
    p.locator('[role=dialog]').last.locator('button[aria-label="Create New Meal"]').click(); p.wait_for_timeout(600)
    p.locator('#name').evaluate("n=>{n.value='Test';n.dispatchEvent(new Event('input',{bubbles:true}))}")
    p.locator('#scheduledOneTime').check(force=True); p.locator('#save').click(force=True); p.wait_for_timeout(700)
    ev('(d)=>v16.groc(d)', d); p.wait_for_timeout(500)
    gd = p.locator('[role=dialog]').last
    assert not gd.locator('.grocery-save-note').is_visible(), 'no save-separately note on a one-time meal'
    assert not gd.locator('.grocery-purpose-note').is_visible(), 'v651: no scheduled line on a one-time meal'
    gd.locator('input[placeholder="Add an ingredient"]').fill('Limes'); gd.get_by_role('button', name='Add').click(); p.wait_for_timeout(300)
    gd.locator('.grocery-include-edit').last.click(); p.wait_for_timeout(300)
    ed = p.locator('[role=dialog][aria-label="Edit ingredient"]')
    assert ed.locator('.grocery-delete-locked').count() == 0 and ed.locator('[aria-label="Delete ingredient"]').count() == 1
    p.screenshot(path=str(SHOTS / (tag + '-5-once.png')))
    ed.locator('[aria-label="Delete ingredient"]').click(); p.wait_for_timeout(300)
    assert gd.locator('.grocery-include-row').filter(has_text='Limes').count() == 0
    assert not errors, errors
    c.close(); print('PASS', name, 'v650 phone-test fixes')


if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for nm in ('index.html', 'meal-rotation-test.html'):
            run(b, nm)
