"""v649: fixes from the v648 phone test.
Pinned line stays fixed while dragging; pin icon stays level when a row is expanded; a one-off day keeps no group label after
Change meal (Leftovers -> one-time Test); Leftovers on a day offers no Edit recipe / groceries / Scale; no 'Always serve this
side' on a one-time meal; Edit groceries: delete only for lines she added there (and on one-time meals), hide note wording.
Run: python3 tests/v649_phone_fixes_browser.py [shots-dir]"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import importlib.util
_argv = sys.argv[:]; sys.argv = sys.argv[:1] + ['/tmp/v648-unused']
_spec = importlib.util.spec_from_file_location('v648t', str(Path(__file__).parent / 'v648_phone_fixes_browser.py'))
v648 = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(v648); sys.argv = _argv
sb = v648.sb

SHOTS = Path(sys.argv[1] if len(sys.argv) > 1 else '/tmp/v649'); SHOTS.mkdir(parents=True, exist_ok=True)
sb.fixture.HOOK += r'''window.v16={
 setup2:()=>{const c=cats.filter(c=>groupUsesRotation(c)).sort((a,b)=>meals.filter(m=>m.cat===b).length-meals.filter(m=>m.cat===a).length)[0];const r=meals.filter(m=>m.cat===c);
  r.slice(-4).forEach((m,i)=>{m.recipeStatus='up-next';m.rotation=false;m.upNextStar=i===0});showTop=false;editId=null;masterExpandedCategories.clear();masterExpandedCategories.add(c);render();return c},
 lineRows:()=>[...document.querySelectorAll('[data-recipe-section="up-next"] .master-category-meal')].map(r=>[r.dataset.upNextStar,r.classList.contains('pin-divider-above'),r.classList.contains('master-group-dragging')]),
 ghostLine:()=>{const g=document.querySelector('.master-group-drag-ghost');return g?g.classList.contains('pin-divider-above'):null},
 level:sel=>{const r=document.querySelector(sel);const a=r.querySelector(':scope>.recipe-up-next-star').getBoundingClientRect(),t=r.querySelector('.group-recipe-toggle').getBoundingClientRect();return Math.round((a.top+a.height/2)-(t.top+t.height/2))},
 dayChooser:d=>openWeekdayMealChooser(d,null,null,true),
 dayInfo:d=>{const plan=mealPlans.find(p=>p.id===activePlanId);return getDisplayedWeekdayMealsForPlan(plan).filter(x=>x.day===d&&x.linkedTo==null).map(x=>[x.cat,x.meal?.name])},
 menu:(d,c)=>{const plan=mealPlans.find(p=>p.id===activePlanId);const e=getDisplayedWeekdayMealsForPlan(plan).find(x=>x.day===d&&x.linkedTo==null);openTopMealActionMenu(d,e.cat,e.meal)},
 meals:()=>{showTop=true;render()},
 alwaysShown:()=>{const host=document.createElement('div');renderServingDraft(host,{autosave:false,parent:{id:'once-x',name:'Test',temporaryMeal:true},sides:[{id:'s1',type:'simple',name:'Chips',always:true,ingredients:[]}],expanded:'s1',editing:null,target:null},()=>{});const a=host.querySelectorAll('.side-always-toggle').length;const h2=document.createElement('div');renderServingDraft(h2,{autosave:false,parent:{id:5,name:'Saved'},sides:[{id:'s1',type:'simple',name:'Chips',always:true,ingredients:[]}],expanded:'s1',editing:null,target:null},()=>{});return [a,h2.querySelectorAll('.side-always-toggle').length]},
 serve:d=>{const plan=mealPlans.find(p=>p.id===activePlanId);const e=getDisplayedWeekdayMealsForPlan(plan).find(x=>x.day===d&&x.linkedTo==null);openOccurrenceServeWith(plan.id,e)},
 onceSide:d=>{const plan=mealPlans.find(p=>p.id===activePlanId);const e=getDisplayedWeekdayMealsForPlan(plan).find(x=>x.day===d&&x.linkedTo==null);saveServingSession({planId:plan.id,day:e.day,cat:e.cat,mealId:String(e.meal.id),week:0},[{id:'side-once1',type:'simple',name:'Chips',always:true,ingredients:[{id:'i1',text:'Chips'}]}],JSON.stringify(servingSides(plan,e,getDisplayedWeekdayMealsForPlan(plan))));renderList();return [e.cat,e.meal.name,!!e.meal.temporaryMeal]},
 groc:d=>{const plan=mealPlans.find(p=>p.id===activePlanId);const e=getDisplayedWeekdayMealsForPlan(plan).find(x=>x.day===d&&x.linkedTo==null);openTopIngredientChooser(e.meal)},
 ings:d=>{const plan=mealPlans.find(p=>p.id===activePlanId);const e=getDisplayedWeekdayMealsForPlan(plan).find(x=>x.day===d&&x.linkedTo==null);return e.meal.ingredients.slice()},
 recipe:()=>{const m=meals.find(m=>!m.temporaryMeal&&!m.leftoversCard&&(m.ingredients||[]).length>=2);openTopIngredientChooser(m);return String(m.id)},
 ingredients:i=>meals.find(m=>String(m.id)===i).ingredients.slice()};'''


def pencil_buttons(p):
    ed = p.locator('[role=dialog][aria-label="Edit ingredient"]')
    return ed, [b.get_attribute('aria-label') for b in ed.locator('button').all()]


def run(browser, name):
    c, p, errors, prefix = sb.open_page(browser, name, width=360)
    ev = p.evaluate; tag = 'test' if 'test' in name else 'app'
    ev('v13.left()')
    # ---- 1. the pinned line stays between pinned and unpinned while dragging an unpinned meal up
    cat = ev('v16.setup2()'); p.wait_for_timeout(400)
    ev('([c,s])=>v14.reorder(c,s)', [cat, 'up-next']); p.wait_for_timeout(400)
    rows = p.locator('[data-recipe-section="up-next"] .master-category-meal')
    assert [r[:2] for r in ev('v16.lineRows()')] == [['true', False], ['false', True], ['false', False], ['false', False]], ev('v16.lineRows()')
    h = rows.nth(2).locator(':scope>.organize-drag-handle').bounding_box(); x = h['x'] + h['width'] / 2; y = h['y'] + h['height'] / 2
    p.mouse.move(x, y); p.mouse.down()
    for step in range(1, 16):
        p.mouse.move(x, y - step * 4); p.wait_for_timeout(30)
    p.wait_for_timeout(150)
    mid = ev('v16.lineRows()')
    p.screenshot(path=str(SHOTS / (tag + '-1-drag-line.png')))
    assert ev('v16.ghostLine()') is False, 'ghost carries no line'
    assert [r[:2] for r in mid] == [['true', False], ['false', True], ['false', False], ['false', False]], ('line stays on the first unpinned slot', mid)
    assert mid[1][2] is True, ('the dragged meal moved into the first unpinned slot', mid)
    p.mouse.up(); p.wait_for_timeout(400); ev('v14.end()'); p.wait_for_timeout(300)
    # ---- 2. pin icon stays level with the chevron when a row is expanded (rotation group Paused, and a non-rotating group)
    first = p.locator('[data-recipe-section="up-next"] .master-category-meal').first
    first.locator('.group-recipe-toggle').click(); p.wait_for_timeout(400)
    lv = ev('v16.level(".master-category-meal.group-recipe-expanded")'); p.screenshot(path=str(SHOTS / (tag + '-2-expanded-pin.png'))); assert abs(lv) <= 2, ('paused expanded pin level', lv)
    p.screenshot(path=str(SHOTS / (tag + '-2-expanded-pin.png')))
    first.locator('.group-recipe-toggle').click(); p.wait_for_timeout(300)
    ev('v13.groupsPage("Other")'); p.wait_for_timeout(400)
    lo = p.locator('.master-category-card[data-category="Other"] .master-category-meal').first
    lo.locator('.group-recipe-toggle').click(); p.wait_for_timeout(400)
    assert abs(ev('v16.level(".master-category-card[data-category=Other] .master-category-meal.group-recipe-expanded")')) <= 2, 'Other expanded pin level'
    p.screenshot(path=str(SHOTS / (tag + '-2b-leftovers-expanded.png')))
    # ---- 3. one-off Saturday: Leftovers, then Change meal -> new one-time Test has no group label
    ev('v16.meals()'); p.wait_for_timeout(400)
    d = 'Saturday'
    ev('(d)=>v16.dayChooser(d)', d); p.wait_for_timeout(500)
    dlg = p.locator('[role=dialog]').last
    dlg.locator('button[aria-label="Search recipes"]').click(); p.keyboard.type('Left'); p.wait_for_timeout(300)
    dlg.locator('.weekday-meal-choice').first.click(); dlg.locator('button[aria-label="Save"], button[aria-label="Choose meal"]').first.click(); p.wait_for_timeout(600)
    assert ev('(d)=>v16.dayInfo(d)', d) == [['Other', 'Leftovers']]
    # Leftovers on a day: no Edit recipe / Edit groceries in Meal options
    ev('(d)=>v16.menu(d)', d); p.wait_for_timeout(400)
    opts = p.locator('[role=dialog]').last.inner_text()
    assert 'Change meal' in opts and 'Edit recipe' not in opts and 'Edit groceries' not in opts, opts
    p.screenshot(path=str(SHOTS / (tag + '-3-leftovers-options.png')))
    p.locator('[role=dialog]').last.get_by_text('Change meal').first.click(); p.wait_for_timeout(500)
    p.locator('[role=dialog]').last.locator('button[aria-label="Create New Meal"]').click(); p.wait_for_timeout(600)
    p.locator('#name').evaluate("n=>{n.value='Test';n.dispatchEvent(new Event('input',{bubbles:true}))}")
    p.locator('#scheduledOneTime').check(force=True); p.locator('#save').click(force=True); p.wait_for_timeout(700)
    assert ev('(d)=>v16.dayInfo(d)', d) == [['@day', 'Test']], ('no group on a one-off day', ev('(d)=>v16.dayInfo(d)', d))
    # ---- 4. a side on the one-time meal: no 'Always serve this side' switch
    ev('(d)=>v16.serve(d)', d); p.wait_for_timeout(600)
    sv = p.locator('[role=dialog]').last
    assert 'Always serve' not in sv.inner_text() and sv.locator('input[type=radio]').count() == 0, 'no Always question for a one-time meal'
    assert ev('v16.alwaysShown()') == [0, 1], 'inline Sides: no Always switch on a one-time meal, still there on a saved one'
    p.screenshot(path=str(SHOTS / (tag + '-4-once-side.png')))
    sv.locator('[aria-label="Cancel side edit"]').click(); p.wait_for_timeout(300)
    # ---- 5. one-time meal Edit groceries: check, delete, X only; delete removes
    ev('(d)=>v16.groc(d)', d); p.wait_for_timeout(500)
    gd = p.locator('[role=dialog]').last
    gd.locator('input[placeholder="Add an ingredient"]').fill('Limes'); gd.get_by_role('button', name='Add').click(); p.wait_for_timeout(300)
    gd.locator('.grocery-include-edit').last.click(); p.wait_for_timeout(300)
    ed, labels = pencil_buttons(p)
    assert 'Hide from this list' not in labels and 'Delete ingredient' in labels and 'Show removed' not in ed.inner_text(), labels
    p.screenshot(path=str(SHOTS / (tag + '-5-once-edit.png')))
    ed.locator('[aria-label="Delete ingredient"]').click(); p.wait_for_timeout(300)
    assert p.locator('[role=dialog]').last.locator('.grocery-include-row').filter(has_text='Limes').count() == 0
    p.locator('[role=dialog]').last.locator('[aria-label="Cancel"]').last.click(); p.wait_for_timeout(300)
    if p.get_by_role('button', name='No').count(): p.get_by_role('button', name='No').last.click(); p.wait_for_timeout(300)
    # ---- 6. recipe Edit groceries: recipe lines hide only; lines she added there can be deleted
    mid = ev('v16.recipe()'); p.wait_for_timeout(500)
    before = ev('(i)=>v16.ingredients(i)', mid)
    gd = p.locator('[role=dialog]').last
    gd.locator('.grocery-include-edit').first.click(); p.wait_for_timeout(300)
    ed, labels = pencil_buttons(p)
    assert 'Hide from this list' in labels and 'Delete ingredient' not in labels, labels
    assert 'Hide moves it under Show removed in this list; the recipe keeps it.' in ed.inner_text()
    p.screenshot(path=str(SHOTS / (tag + '-6-recipe-line.png')))
    ed.locator('[aria-label="Cancel"]').click(); p.wait_for_timeout(200)
    gd.locator('input[placeholder="Add an ingredient"]').fill('Extra limes'); gd.get_by_role('button', name='Add').click(); p.wait_for_timeout(300)
    gd.locator('[aria-label="Save"]').last.click(); p.wait_for_timeout(500)
    assert ev('(i)=>v16.ingredients(i)', mid) == before + ['Extra limes']
    ev('v16.recipe()'); p.wait_for_timeout(500)
    gd = p.locator('[role=dialog]').last
    gd.locator('.grocery-include-row').filter(has_text='Extra limes').locator('.grocery-include-edit').click(); p.wait_for_timeout(300)
    ed, labels = pencil_buttons(p)
    assert 'Hide from this list' in labels and 'Delete ingredient' in labels, labels
    p.screenshot(path=str(SHOTS / (tag + '-7-added-line.png')))
    ed.locator('[aria-label="Delete ingredient"]').click(); p.wait_for_timeout(300)
    p.get_by_role('button', name='Yes').last.click(); p.wait_for_timeout(300)
    gd.locator('[aria-label="Save"]').last.click(); p.wait_for_timeout(500)
    assert ev('(i)=>v16.ingredients(i)', mid) == before, 'added line deleted'
    assert not errors, errors
    c.close(); print('PASS', name, 'v649 phone-test fixes')


if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for nm in ('index.html', 'meal-rotation-test.html'):
            run(b, nm)
