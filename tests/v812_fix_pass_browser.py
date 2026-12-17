"""v812 fix pass: photo menu, one-time groceries save, To-dos header + (small window), one-time rename check/X, action order, meal group on a new recipe.
Run: python3 tests/v812_fix_pass_browser.py"""
import sys; from pathlib import Path; sys.path.insert(0,str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
sb.fixture.HOOK += r'''window.v12={
 make:()=>{const plan=mealPlans.find(p=>p.id===activePlanId);const e=getDisplayedWeekdayMealsForPlan(plan).find(x=>!x.linkedTo);withSchedulingPlan(plan.id,()=>saveOneTimeMeal(e.day,e.cat==='@day'?null:e.cat,'Family night',['2 lb ground beef']));showTop=true;allMealsActive=false;groceryTabActive=false;aiTabActive=false;render();return e.day},
 ing:d=>{const plan=mealPlans.find(p=>p.id===activePlanId);const e=recipePlanEntries(plan.id).find(x=>x.day===d&&x.meal.temporaryMeal);return e&&e.meal.ingredients},
 groc:()=>getGroceryContributions(true).map(s=>s.original),
 st:()=>[newRecipeDraftId,addingGroupRecipe,!!scheduledMealEditor,editId],
 back:()=>{closeMealEditorWithPrompt();return 0},
 open:()=>{const m=meals.find(x=>!x.temporaryMeal&&!x._scheduledEditorDraft);openEditor(m.id,false)}
};'''
def run(b,name):
    c,p,errors,_=sb.open_page(b,name); p.set_viewport_size({'width':360,'height':780})
    # editor page: photo menu, To-dos header +
    p.evaluate('v12.open()'); p.wait_for_timeout(1000)
    assert p.locator('#recipeMakeAhead .todo-header-add').count()==1
    assert p.locator('#recipeMakeAhead .prep-task-summary button[aria-label="Add preparation task"]').count()==0
    # S160: + opens the small window (check and X); the row has no trash icon
    p.locator('#recipeMakeAhead .todo-header-add').click(); p.wait_for_timeout(300)
    dlg=p.locator('.preparation-task-dialog'); assert dlg.locator('.meal-unified-actions button').count()==2
    dlg.get_by_label('What to prepare').fill('Soak the beans'); dlg.get_by_role('button',name='Save to-do').click(); p.wait_for_timeout(300)
    rows=p.locator('#recipeMakeAhead .make-ahead-task-editor'); assert 'Soak the beans' in rows.last.inner_text()
    assert p.locator('#recipeMakeAhead [aria-label="Remove preparation task"]').count()==0
    ys=p.evaluate("[$('url').getBoundingClientRect().top,$('editorIngredientsSection').getBoundingClientRect().top]") if False else p.evaluate("(()=>{const a=document.querySelector('.recipe-source-action').getBoundingClientRect().top,b=document.getElementById('editorIngredientsSection').getBoundingClientRect().top;return [a,b]})()"); assert ys[0]<ys[1], ys
    p.locator('#ingredientsPanel [aria-label*="photo" i], #editorIngredientsSection .ingredient-tool[aria-label*="photo" i]').first.click(); p.wait_for_timeout(300)
    labels=p.locator('.compact-meal-dialog button').all_inner_texts(); assert 'Take photo' in labels and 'Choose photo' in labels, labels
    p.keyboard.press('Escape'); p.wait_for_timeout(300)
    # one-time meal
    p.reload(); p.wait_for_timeout(800)
    day=p.evaluate('v12.make()'); p.wait_for_timeout(500)
    card=p.locator('.plan-meal-card',has_text='Family night').first
    card.locator('.plan-card-toggle, .plan-expand, button[aria-expanded]').first.click(); p.wait_for_timeout(400)
    labs=[t.strip() for t in card.locator('.shared-meal-action-grid button').all_inner_texts()]; print(labs)
    card.get_by_role('button',name='Groceries').click(); p.wait_for_timeout(500)
    dlg=p.locator('.simple-side-groceries'); assert dlg.locator('.grocery-include-row').first.inner_text().strip()=='2 lb ground beef'
    dlg.get_by_label('New side ingredient').fill('1 onion'); dlg.get_by_role('button',name='Add').click()
    dlg.get_by_role('button',name='Save').click(); p.wait_for_timeout(500)
    assert p.evaluate('d=>v12.ing(d)',day)==['2 lb ground beef','1 onion'], p.evaluate('d=>v12.ing(d)',day)
    assert any('onion' in x for x in p.evaluate('v12.groc()'))
    # rename: check and X
    card=p.locator('.plan-meal-card',has_text='Family night').first
    if not card.get_by_role('button',name='Edit meal').is_visible(): card.locator('.plan-card-toggle, .plan-expand, button[aria-expanded]').first.click(); p.wait_for_timeout(300)
    card.get_by_role('button',name='Edit meal').click(); p.wait_for_timeout(400)
    card=p.locator('.plan-meal-card').filter(has=p.locator('.one-time-rename')).first
    assert card.get_by_role('button',name='Save name').is_visible() and card.get_by_role('button',name='Cancel rename').is_visible()
    card.screenshot(path='/tmp/v812-rename.png')
    card.locator('.one-time-rename input').fill('Zzz'); card.get_by_role('button',name='Cancel rename').click(); p.wait_for_timeout(400)
    assert p.locator('.plan-meal-card',has_text='Family night').count()>=1 and p.locator('.plan-meal-card',has_text='Zzz').count()==0
    # save as recipe: meal group + visible
    card=p.locator('.plan-meal-card',has_text='Family night').first
    if not card.get_by_role('button',name='Save as recipe').is_visible(): card.locator('.plan-card-toggle, .plan-expand, button[aria-expanded]').first.click(); p.wait_for_timeout(300)
    card.get_by_role('button',name='Save as recipe').click(); p.wait_for_timeout(900)
    assert p.locator('#editor .meal-group-picker-button').first.is_visible()
    p.screenshot(path='/tmp/v812-newrecipe.png')
    # Back out of a week-card recipe must end its draft so the Meal Groups + still works
    p.evaluate('v12.back()'); p.wait_for_timeout(1000)
    for _ in range(2):
        if p.locator('[role=dialog]').filter(has_text='Save meal changes').count(): p.get_by_role('button',name='No').first.click(); p.wait_for_timeout(700)
    assert p.evaluate('v12.st()')==[None,False,False,None], p.evaluate('v12.st()')
    assert not errors, errors
    print('PASS',name,'v812'); c.close()
with sync_playwright() as pw:
    b=pw.chromium.launch()
    for n in ('index.html','meal-rotation-test.html'): run(b,n)
    b.close()
