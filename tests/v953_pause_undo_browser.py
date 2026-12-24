"""v953 (S262): pausing a meal in Meal Groups shows 'X paused' with Undo (one meal, a swipe, or several selected); Resume and Skip meal show nothing.
Run: python3 tests/v953_pause_undo_browser.py (360px shots in /tmp/v953)"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
OUT = Path('/tmp/v953'); OUT.mkdir(exist_ok=True)
sb.fixture.HOOK += r"""window.h953={run:c=>{const store=typeof testStorage!=='undefined'?testStorage:localStorage;return eval(c)}};"""

def run(b, name):
    tag = name.split('.')[0]
    c, p, errors, _ = sb.open_page(b, name); p.set_viewport_size({'width': 360, 'height': 780}); p.wait_for_timeout(300)
    ev = lambda code: p.evaluate('c=>h953.run(c)', code)
    note = p.locator('.serving-undo-toast'); text = lambda: note.locator('span').inner_text()
    ids = ev("meals.filter(m=>m.rotation&&m.cat==='Rice').map(m=>String(m.id))"); assert len(ids) >= 2, ids
    status = lambda i: ev("recipeStatus(meals.find(m=>String(m.id)==='%s'))" % i)
    nm = lambda i: ev("meals.find(m=>String(m.id)==='%s').name" % i)
    whole = lambda: ev("JSON.stringify([...meals].map(m=>[m.id,m.rotation,m.cat]).sort((a,b)=>a[0]-b[0]))+JSON.stringify(getDisplayedWeekdayMealsForPlan(mealPlans.find(p=>p.id===activePlanId)).map(x=>[x.day,x.meal.id]))")
    def show(i): ev("showTop=false;masterExpandedCategories.add('Rice');{const m=meals.find(m=>String(m.id)==='%s');setMasterRecipeSectionOpen('Rice',recipeStatus(m),true);expandedGroupRecipe=groupRecipeKey(m,'Rice')}renderList({readOnly:true});0" % i); p.wait_for_timeout(300)
    def undone(before):
        note.locator('.toast-undo').click(); p.wait_for_timeout(500); assert note.count() == 0 and whole() == before, 'Undo puts everything back'
    # one meal, from its open row
    a = ids[0]; before = whole(); show(a); p.locator('.group-recipe-expanded .recipe-section-move').click(); p.wait_for_timeout(500)
    assert status(a) == 'up-next' and text() == nm(a) + ' paused', text(); p.screenshot(path=OUT / f'{tag}-one.png'); undone(before); assert status(a) == 'rotation'
    # Resume: no note
    show(a); p.locator('.group-recipe-expanded .recipe-section-move').click(); p.wait_for_timeout(400); note.locator('.toast-dismiss').click(); assert status(a) == 'up-next', 'the X keeps it paused'
    show(a); p.locator('.group-recipe-expanded .recipe-section-move').click(); p.wait_for_timeout(500)
    ok = p.get_by_role('dialog'); 
    if ok.count(): ok.last.locator('button').first.click(); p.wait_for_timeout(500)
    assert status(a) == 'rotation' and note.count() == 0, 'Resume shows no note'
    # the swipe action
    before = whole(); ev("store.setItem(SWIPE_ON_KEY,'on');store.setItem(SWIPE_ACTION_KEY,'pause');showTop=false;renderList({readOnly:true});swipeActionRunner(meals.find(m=>String(m.id)==='%s'))();0" % a); p.wait_for_timeout(600)
    assert status(a) == 'up-next' and text() == nm(a) + ' paused'; undone(before)
    # several selected, then one selected
    for some in (ids[:2], ids[:1]):
        before = whole(); ev("showTop=false;beginRecipeBulkGroup('Rice',null,'rotation');for(const i of %s)selectRecipeBulkFromGroup(meals.find(m=>String(m.id)===i),'Rice');pauseResumeBulkSelected();0" % some); p.wait_for_timeout(600)
        assert all(status(i) == 'up-next' for i in some) and text() == ('2 meals paused' if len(some) == 2 else nm(some[0]) + ' paused'), text(); undone(before)
    # Skip meal on a week card shows no note
    ev("showTop=true;renderList({readOnly:true});0"); p.wait_for_timeout(400); card = p.locator('.plan-meal-card[data-meal-id]').first; card.locator('.meal-actions-toggle').first.click(); p.wait_for_timeout(400)
    p.get_by_role('button', name='Skip meal').first.click(); p.wait_for_timeout(500); assert note.count() == 0, 'Skip shows no note'
    assert not errors, errors; print('PASS', name); c.close()

if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
        for name in ('index.html', 'meal-rotation-test.html'): run(b, name)
        b.close()
