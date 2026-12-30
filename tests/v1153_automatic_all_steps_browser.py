"""v1153 (S408): Use Automatic Matching puts every step back to automatic, also steps saved with no ingredients or hand-picked ones; X keeps the earlier links and
Undo brings them back. 'pork shoulder or pork loin' is the pork; 'the minced garlic for the sauce' is the sauce's garlic; 'its cornstarch' is the pork's.
Synthetic recipe (no saved data). Both app files, recipe page and Edit recipe > Link steps. Run: python3 tests/v1153_automatic_all_steps_browser.py (shots in /tmp/v1153)"""
import sys; from pathlib import Path; sys.path.insert(0,str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
OUT=Path('/tmp/v1153')
sb.fixture.HOOK+=r'''window.vn=m=>{const it=recipeAssociationItems(m),r=recipeIngredientMatches(m),name=new Map(it.ingredients.map(i=>[i.token,i.text]));return it.steps.map(s=>(r.get(s.token)||[]).map(t=>name.get(t)))};
window.t={meal:()=>meals.find(m=>m.id===2),open:(i,s)=>{const m=t.meal();m.name='Thai Garlic Pork';m.ingredients=i;m.instructions=s;const a=recipeAssociationItems(m);
  m.ingredientStepLinks=[...[2,3].map(n=>({step:a.steps[n].token,ingredients:[]})),{step:a.steps[4].token,ingredients:[a.ingredients[0].token]}];recipeViewPrefs.mode='split';recipeViewPrefs.syncIngredients=true;saveRecipeViewPrefs();openSavedMealRecipe(m)},
 links:()=>(t.meal().ingredientStepLinks||[]).length,now:()=>vn(t.meal()),editor:()=>openEditor(2),close:()=>{if(recipeViewer)closeRecipeViewer()},
 hold:n=>beginRecipeLinkEdit(recipeViewer,[...recipeViewer.content.querySelectorAll('.recipe-viewer-steps [data-cooking-token]')][n].dataset.cookingToken),
 stored:()=>(JSON.parse(localStorage.getItem('mealRotationDataV1')).meals.find(m=>m.id===2).ingredientStepLinks||[]).length};'''
PORK='2 lb pork shoulder or pork loin, sliced thin and bite-size'
MAR=['10 cloves garlic, mashed to a rough paste','2 tbsp fish sauce*','2 tbsp coconut aminos','1 tsp salt','1 tsp white pepper or black pepper']
SAUCE=['½ cup water','1 tbsp coconut aminos','1 tsp fish sauce*','1 tsp cornstarch','½ tsp salt','1 pinch white pepper']
LIME='2 limes, cut into wedges'; OIL='4–6 tbsp avocado oil'; GARLIC='1 cloves garlic, minced'
I=['For the pork:',PORK]+MAR+['2 tsp cornstarch',OIL,'For the pan sauce:']+SAUCE+[GARLIC,'For serving:',LIME,'Cooked jasmine rice']
S=['Mix the garlic, fish sauce, coconut aminos, salt and pepper into a marinade.','Coat the pork in the marinade, cover and refrigerate for 30 minutes to 2 hours at most.','Stir together all the pan sauce ingredients except the minced garlic, and set aside.',
 'Just before cooking, toss the marinated pork with its cornstarch.','Heat about a third of the oil in a large pan over medium-high heat. Cook the pork in a single layer in 3 or so batches. Finish with a squeeze of fresh lime.',
 'Lower the heat to medium. Cook the minced garlic for the sauce in the drippings for about 30 seconds, until fragrant but not dark.','Stir the sauce mixture again and pour it in. Finish with a squeeze of lime.','Spoon the sauce over the rice, top with the pork and serve with the lime wedges.']
WANT=[MAR,[PORK],SAUCE,['2 tsp cornstarch'],[OIL,LIME],[GARLIC],[LIME],[LIME,'Cooked jasmine rice']]
def same(a,b=WANT): return [sorted(x) for x in a]==[sorted(x) for x in b]
def run(b,name):
    c,p,errors,_=sb.open_page(b,name); p.set_viewport_size({'width':360,'height':780}); OUT.mkdir(exist_ok=True); ev=p.evaluate
    g=ev('m=>vn(m)',{'id':9,'name':'x','ingredients':I,'instructions':S}); assert same(g),g
    root='#recipeViewer'; label=lambda:p.locator(root+' .recipe-sync-label').inner_text(); steps=lambda n:p.locator(root+' .recipe-viewer-steps [data-cooking-token]').nth(n)
    ticked=lambda:sorted(x.get_attribute('aria-label') for x in p.locator(root+' .recipe-link-ingredient input:checked').all())
    def start(): ev('([i,s])=>t.open(i,s)',[I,S]); p.wait_for_selector(root+' .recipe-sync-label'); g=ev('t.now()'); assert g[2]==[] and g[3]==[] and g[4]==[PORK],g
    start()
    # X keeps the earlier links
    ev('t.hold(5)'); p.wait_for_timeout(150); p.locator(root+' .recipe-link-automatic').click(); assert label()=='All steps: automatic'
    p.get_by_label('Cancel ingredient links',exact=True).click(); p.wait_for_timeout(150); assert ev('t.links()')==3
    # one tap on step 6, then the check: every step is automatic, also the empty ones
    ev('t.hold(5)'); p.wait_for_timeout(150); p.locator(root+' .recipe-link-automatic').click(); assert ticked()==[GARLIC],ticked()
    steps(2).click(); p.wait_for_timeout(150); assert label()=='Step 3: automatic' and ticked()==sorted(SAUCE),(label(),ticked()); p.screenshot(path=str(OUT/(name.split('.')[0]+'-step3.png')))
    p.get_by_label('Save ingredient links',exact=True).click(); p.wait_for_timeout(300)
    assert ev('t.links()')==0 and ev('t.stored()')==0 and same(ev('t.now()')),ev('t.now()'); assert label()=='For step 3',label()
    ev("document.getElementById('undo').click()"); p.wait_for_timeout(300); assert ev('t.links()')==3                      # Undo brings the picks back
    # a pick made after the tap is the only one kept
    ev('t.hold(5)'); p.wait_for_timeout(150); p.locator(root+' .recipe-link-automatic').click(); steps(0).click(); p.wait_for_timeout(100); p.locator(root+' .recipe-link-ingredient input:not(:checked)').first.click()
    assert label()=='Step 1: your picks'; p.get_by_label('Save ingredient links',exact=True).click(); p.wait_for_timeout(200); assert ev('t.links()')==1
    ev('t.close()'); p.wait_for_timeout(300); start(); ev('t.close()'); p.wait_for_timeout(300)
    # Edit recipe > Link steps
    ev('t.editor()'); p.wait_for_timeout(800); p.locator('#editorInstructionsSection .editor-linked-steps').click(); p.wait_for_timeout(400); root='#editorStepLinker'
    steps(2).click(); assert label()=='Step 3: your picks' and ticked()==[]
    p.locator(root+' .recipe-link-automatic').click(); assert label()=='All steps: automatic' and ticked()==sorted(SAUCE)
    steps(3).click(); assert label()=='Step 4: automatic' and ticked()==['2 tsp cornstarch'],ticked()
    p.locator(root).get_by_label('Save ingredient links',exact=True).click(); p.wait_for_timeout(200); assert p.locator(root).count()==0
    assert not errors,errors; print('PASS',name,'v1153'); c.close()
if __name__=='__main__':
    with sync_playwright() as pw:
        b=pw.chromium.launch(args=['--no-sandbox'])
        for n in ('index.html','meal-rotation-test.html'): run(b,n)
        b.close()
