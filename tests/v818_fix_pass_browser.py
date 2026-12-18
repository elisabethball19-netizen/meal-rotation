"""v818: O20 linker misses (bone-in chicken, white vinegar, smoked paprika, ripe avocados, orange and lime juice, toppings section),
S174 marinade 'for at least 6 hours and up to 24 hours', S175/S176 grocery editors (check adds a typed item; X asks only then),
S177 to-do row spacing, S178 closing a recipe while linking. Run: python3 tests/v818_fix_pass_browser.py"""
import sys; from pathlib import Path; sys.path.insert(0,str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
sb.fixture.HOOK += r'''window.vn=m=>{const it=recipeAssociationItems(m),r=recipeIngredientMatches(m),name=new Map(it.ingredients.map(i=>[i.token,i.text]));return it.steps.map(s=>(r.get(s.token)||[]).map(t=>name.get(t)))};
window.e8={close:()=>{closeRecipeViewer();return 0},ma:m=>automaticPrepSources(m).marinade,
 make:()=>{const plan=mealPlans.find(p=>p.id===activePlanId);const e=getDisplayedWeekdayMealsForPlan(plan).find(x=>!x.linkedTo);withSchedulingPlan(plan.id,()=>saveOneTimeMeal(e.day,e.cat==='@day'?null:e.cat,'Family night',['2 lb ground beef']));return e.day},
 entry:d=>{const plan=mealPlans.find(p=>p.id===activePlanId);return recipePlanEntries(plan.id).find(x=>x.day===d&&x.meal.temporaryMeal)},
 ot:d=>{const plan=mealPlans.find(p=>p.id===activePlanId);openOneTimeGroceries(plan,e8.entry(d))},
 otIng:d=>e8.entry(d).meal.ingredients.map(String),
 rmMeal:()=>meals.find(m=>!m.temporaryMeal&&!/^once-/.test(String(m.id))&&(m.ingredients||[]).length>1),
 rm:()=>openTopIngredientChooser(e8.rmMeal()),rmIng:()=>meals.find(m=>String(m.id)===String(e8.rmMeal().id)).ingredients.map(String),
 add:()=>openAddRecipeToGroceries(meals.find(m=>(m.ingredients||[]).length>1)),manual:()=>manualGroceryItems().map(i=>i.text),
 view:()=>{const m=meals.find(x=>!x.temporaryMeal&&(x.ingredients||[]).length>1);if(!(m.instructions||[]).length){m.instructions=['Prepare everything.','Cook and serve.'];persist()}openRecipeViewer(m);return m.id},
 link:()=>{const v=recipeViewer;const step=recipeAssociationItems(meals.find(m=>String(m.id)===v.mealId)).steps[0].token;beginRecipeLinkEdit(v,step);return !!v.linkEdit},
 flip:()=>{const v=recipeViewer,it=recipeAssociationItems(meals.find(m=>String(m.id)===v.mealId));const t=it.ingredients[0].token;if(v.linkEdit.selected.has(t))v.linkEdit.selected.delete(t);else v.linkEdit.selected.add(t);v.linkEdit.automatic=false;return t},
 state:()=>({viewer:!!recipeViewer,edit:!!recipeViewer?.linkEdit,links:recipeViewer?(meals.find(m=>String(m.id)===recipeViewer.mealId).ingredientStepLinks||[]).length:null})};'''
PERU={'id':9001,'name':'P','ingredients':['For the chicken:','3 lb bone-in, skin-on chicken thighs (about 8)','6 cloves garlic','¼ cup fresh lime juice','2 tbsp white vinegar','3 tbsp avocado oil','2 tsp smoked paprika','2 tsp salt','For the avocado green sauce:','2 ripe avocados','1 cup packed fresh cilantro','2 tbsp avocado oil'],
 'instructions':['Blend the garlic, ¼ cup lime juice, vinegar, 3 tbsp avocado oil, paprika and 2 tsp salt until smooth.','Toss the chicken with the marinade.','Blend the avocados, cilantro and 2 tbsp avocado oil until creamy.']}
CON={'id':9002,'name':'C','ingredients':['½ cup lime juice, juice of 4-5 limes','1 teaspoons salt','3-4 pounds pork shoulder','1 cup orange juice, freshly squeezed if possible','[Toppings]','Chopped cilantro','Lime wedges','Corn tortilla'],
 'instructions':['Mix the orange and lime juice with the salt.',"Mix marinade into the meat well, cover and keep in the fridge for at least 6 hours and up to 24 hours.",'Serve with Taco toppings']}
def labels(p): return [b.get_attribute('aria-label') for b in p.locator('.typed-ingredient-prompt button').all()]
def run(b,name):
    c,p,errors,_=sb.open_page(b,name); p.set_viewport_size({'width':360,'height':780})
    g=p.evaluate('m=>vn(m)',PERU)
    assert '2 tbsp white vinegar' in g[0] and '2 tsp smoked paprika' in g[0] and g[1]==['3 lb bone-in, skin-on chicken thighs (about 8)'] and '2 ripe avocados' in g[2] and '3 tbsp avocado oil' in g[0] and '3 tbsp avocado oil' not in g[2],g
    g=p.evaluate('m=>vn(m)',CON)
    assert '1 cup orange juice, freshly squeezed if possible' in g[0] and '½ cup lime juice, juice of 4-5 limes' in g[0] and set(g[2])=={'Chopped cilantro','Lime wedges','Corn tortilla'},g
    assert p.evaluate('m=>e8.ma(m)',CON)=={'daysBefore':1}  # v820 (S180): 'at least' = the day before
    # one-time meal editor: check adds the typed item, no question
    day=p.evaluate('e8.make()'); p.wait_for_timeout(300)
    p.evaluate('d=>e8.ot(d)',day); p.wait_for_timeout(400); dlg=p.locator('.simple-side-groceries'); inp=dlg.get_by_label('New side ingredient')
    inp.fill('Snacks'); dlg.get_by_role('button',name='Save').click(); p.wait_for_timeout(400)
    assert p.locator('.typed-ingredient-prompt').count()==0 and p.locator('.simple-side-groceries').count()==0 and 'Snacks' in p.evaluate('d=>e8.otIng(d)',day)
    # X with a typed item: check, trash, X; X keeps editing, trash leaves it out
    p.evaluate('d=>e8.ot(d)',day); p.wait_for_timeout(400); dlg=p.locator('.simple-side-groceries'); inp=dlg.get_by_label('New side ingredient')
    inp.fill('Chips with a very long wrapped name to check the question heading'); dlg.get_by_role('button',name='Cancel').last.click(); p.wait_for_timeout(300)
    assert labels(p)==['Add it','Leave it out','Keep editing'],labels(p); p.locator('.typed-ingredient-prompt').screenshot(path='/tmp/v818-prompt.png')
    p.locator('.typed-ingredient-prompt').get_by_role('button',name='Keep editing').click(); p.wait_for_timeout(300); assert dlg.is_visible()
    dlg.get_by_role('button',name='Cancel').last.click(); p.wait_for_timeout(300); p.locator('.typed-ingredient-prompt').get_by_role('button',name='Leave it out').click(); p.wait_for_timeout(300)
    assert p.locator('.simple-side-groceries').count()==0 and not any('Chips' in x for x in p.evaluate('d=>e8.otIng(d)',day))
    p.evaluate('d=>e8.ot(d)',day); p.wait_for_timeout(400); dlg=p.locator('.simple-side-groceries'); dlg.get_by_label('New side ingredient').fill('Dip'); dlg.get_by_role('button',name='Cancel').last.click(); p.wait_for_timeout(300)
    p.locator('.typed-ingredient-prompt').get_by_role('button',name='Add it').click(); p.wait_for_timeout(400); assert 'Dip' in p.evaluate('d=>e8.otIng(d)',day)
    # recipe meal editor: scroll to the new row; X with nothing typed closes without a question and keeps nothing
    p.evaluate('e8.rm()'); p.wait_for_timeout(600); d=p.locator('[aria-label="Edit groceries"]').last; ri=d.get_by_label('New recipe ingredient')
    for i in range(14): ri.fill('Zed item %d'%i); ri.press('Enter'); p.wait_for_timeout(80)
    p.wait_for_timeout(800)
    vis=p.evaluate("()=>{const d=[...document.querySelectorAll('[aria-label=\"Edit groceries\"]')].pop();const r=[...d.querySelectorAll('.grocery-include-row')].find(x=>x.textContent.includes('Zed item 13'));const l=r.parentElement.getBoundingClientRect(),b=r.getBoundingClientRect();return b.bottom<=l.bottom+1&&b.top>=l.top-1}"); assert vis
    d.screenshot(path='/tmp/v818-recipe-groc.png')
    d.get_by_role('button',name='Cancel').last.click(); p.wait_for_timeout(500)
    assert p.get_by_role('dialog').filter(has_text='Save changes before closing?').count()==0 and p.locator('[aria-label="Edit groceries"]').count()==0
    assert not any('Zed item' in x for x in p.evaluate('e8.rmIng()'))
    p.evaluate('e8.rm()'); p.wait_for_timeout(600); d=p.locator('[aria-label="Edit groceries"]').last; d.get_by_label('New recipe ingredient').fill('Pita'); d.get_by_role('button',name='Save').last.click(); p.wait_for_timeout(600)
    assert p.locator('.typed-ingredient-prompt').count()==0 and 'Pita' in p.evaluate('e8.rmIng()')
    # Add to groceries window
    p.evaluate('e8.add()'); p.wait_for_timeout(400); a=p.locator('.add-to-groceries-dialog'); ai=a.get_by_label('Add an ingredint this week only'.replace('ingredint','ingredient'))
    ai.fill('Napkins'); a.get_by_role('button',name='Cancel').click(); p.wait_for_timeout(300); assert labels(p)==['Add it','Leave it out','Keep editing']
    p.locator('.typed-ingredient-prompt').get_by_role('button',name='Keep editing').click(); p.wait_for_timeout(200); assert a.is_visible()
    a.locator('.add-to-groceries-add').click(); p.wait_for_timeout(500); assert p.locator('.typed-ingredient-prompt').count()==0 and 'Napkins' in p.evaluate('e8.manual()')
    p.evaluate('e8.add()'); p.wait_for_timeout(400); a=p.locator('.add-to-groceries-dialog'); a.get_by_role('button',name='Cancel').click(); p.wait_for_timeout(300)
    assert p.locator('.typed-ingredient-prompt').count()==0 and p.locator('.add-to-groceries-dialog').count()==0
    assert not errors,errors; c.close()
    # S178: close a recipe while linking
    c,p,errors,_=sb.open_page(b,name); p.set_viewport_size({'width':360,'height':780})
    p.evaluate('e8.view()'); p.wait_for_timeout(800); assert p.evaluate('e8.link()')
    p.evaluate('e8.close()'); p.wait_for_timeout(500); st=p.evaluate('e8.state()'); assert not st['viewer'],st  # no changes: just closes
    p.evaluate('e8.view()'); p.wait_for_timeout(800); p.evaluate('e8.link()'); p.evaluate('e8.flip()')
    p.evaluate('e8.close()'); p.wait_for_timeout(400); ask=p.get_by_role('dialog').filter(has_text='Save changes before closing?')
    assert ask.count()==1 and [x.get_attribute('aria-label') for x in ask.last.locator('button').all()]==['Yes','No','Cancel']
    p.screenshot(path='/tmp/v818-linkclose.png')
    ask.last.get_by_role('button',name='Cancel').click(); p.wait_for_timeout(300); assert p.evaluate('e8.state()')['edit']
    p.evaluate('e8.close()'); p.wait_for_timeout(400); p.get_by_role('dialog').filter(has_text='Save changes before closing?').last.get_by_role('button',name='Yes').click(); p.wait_for_timeout(600)
    assert not p.evaluate('e8.state()')['viewer']
    p.evaluate('e8.view()'); p.wait_for_timeout(800); assert p.evaluate('e8.state()')['links']>=1
    assert not errors,errors
    print('PASS',name,'v818'); c.close()
with sync_playwright() as pw:
    b=pw.chromium.launch()
    for n in ('index.html','meal-rotation-test.html'): run(b,n)
    b.close()
