"""v1187 (S434): a step may say 'sichuan pepper' for 'Sichuan pepper corns' and 'red chili pepper' for 'Red chili powder' (only when no other line is a chili).
Use Automatic Matching redoes the links after ingredient lines are edited and moved, in Edit recipe > Link steps (before saving) and on the recipe page, also with older saved links.
Synthetic recipe (no saved data). Both app files. Run: python3 tests/v1187_edited_recipe_links_browser.py (shots in /tmp/v1187)"""
import sys; from pathlib import Path; sys.path.insert(0,str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
OUT=Path('/tmp/v1187')
sb.fixture.HOOK+=r'''window.vn=m=>{const it=recipeAssociationItems(m),r=recipeIngredientMatches(m),name=new Map(it.ingredients.map(i=>[i.token,i.text]));return it.steps.map(s=>(r.get(s.token)||[]).map(t=>name.get(t)))};
window.t={meal:()=>meals.find(m=>m.id===2),set:(i,s,links)=>{const m=t.meal();m.name='Sample Spicy Noodle Soup';m.ingredients=i;m.instructions=s;const a=recipeAssociationItems(m);
  m.ingredientStepLinks=links.map(([n,l])=>({step:a.steps[n].token,ingredients:l.map(x=>a.ingredients.find(y=>y.text===x).token)}));recipeViewPrefs.mode='split';recipeViewPrefs.syncIngredients=true;saveRecipeViewPrefs()},
 now:()=>vn(t.meal()),links:()=>(t.meal().ingredientStepLinks||[]).length,editor:()=>openEditor(2),open:()=>openSavedMealRecipe(t.meal()),
 close:()=>closeRecipeViewer(),hold:n=>beginRecipeLinkEdit(recipeViewer,[...recipeViewer.content.querySelectorAll('.recipe-viewer-steps [data-cooking-token]')][n].dataset.cookingToken)};'''
OIL,STOCK,MEAT='2 Tbsp Vegetable oil','6 C Chicken Stock','5 Chicken thighs'
OLD=[OIL,STOCK,MEAT,'1 Carrot (cut into thin strips)','SPICE PASTE','2 Cloves Garlic','¼ Tsp Red chili powder (To taste)','½ Tsp Turmeric Powder','¼ Tsp Sichuan pepper corns (or black pepper)','SERVE WITH','Hot chili pepper oil']
CH,SI='¼ Tsp Red chili powder','¼ Tsp Sichuan pepper corns'
NEW=[OIL,STOCK,MEAT,CH,SI,'1 Carrot (cut into thin strips)','SPICE PASTE','2 Cloves Garlic','½ Tsp Turmeric Powder','SERVE WITH','Hot chili pepper oil']
S=['Heat the oil. Add the ground paste to the oil and let it cook.','When the paste turns deep red add the chicken stock, sichuan pepper, red chili pepper, and chicken thighs and bring to boil.','Add the carrot.']
WANT=[[OIL,'2 Cloves Garlic','½ Tsp Turmeric Powder'],[STOCK,SI,CH,MEAT],['1 Carrot (cut into thin strips)']]
CASES=[('Add the red chili pepper.',['1 tsp red chili powder'],['1 tsp red chili powder']),('Add the red chili pepper.',['1 tsp red chili powder','2 Thai chilies'],['2 Thai chilies']),
 ('Add the red chili pepper.',['1 tsp chili powder','1 red chili pepper, sliced'],['1 red chili pepper, sliced']),('Sprinkle with red chili pepper flakes.',['1 tsp red chili powder'],[]),
 ('Drizzle with chili pepper oil.',['1 tsp red chili powder'],[]),('Slice the red bell pepper.',['1 tsp red chili powder'],[]),
 ('Garnish with red pepper flakes.',['½ tsp crushed red pepper'],['½ tsp crushed red pepper']),
 ('Toast the szechuan peppercorns.',['1 tsp Sichuan pepper'],['1 tsp Sichuan pepper']),('Add the Sichuan pepper.',['1 tsp Szechuan peppercorns'],['1 tsp Szechuan peppercorns']),
 ('Add the black pepper.',['1 tsp black peppercorns'],['1 tsp black peppercorns']),('Add the black pepper.',['1 tsp black peppercorns','½ tsp black pepper'],['½ tsp black pepper']),
 ('Add the sichuan pepper.',['1 tsp black pepper','1 tsp Sichuan peppercorns'],['1 tsp Sichuan peppercorns']),('Slice the bell pepper.',['1 tsp black peppercorns'],[])]
same=lambda a,b=WANT:[sorted(x) for x in a]==[sorted(x) for x in b]
def run(b,name):
    c,p,errors,_=sb.open_page(b,name); p.set_viewport_size({'width':360,'height':780}); OUT.mkdir(exist_ok=True); ev=p.evaluate; bad=[]
    for step,ings,want in CASES:
        g=ev('m=>vn(m)',{'id':9601,'name':'x','ingredients':ings,'instructions':[step]})[0]
        if sorted(g)!=sorted(want): bad.append((step,ings,g))
    assert not bad,bad
    ticked=lambda root:sorted(x.get_attribute('aria-label') for x in p.locator(root+' .recipe-link-ingredient input:checked').all())
    old=[[0,[OIL]],[1,[STOCK,MEAT]],[2,[]]]   # older picks, saved before the edit
    # the recipe page, with the edited lines already saved
    ev('([i,s,l])=>t.set(i,s,l)',[NEW,S,old]); ev('t.open()'); p.wait_for_selector('#recipeViewer .recipe-sync-label'); assert ev('t.links()')==3
    ev('t.hold(1)'); p.wait_for_timeout(150); assert ticked('#recipeViewer')==sorted([STOCK,MEAT])
    p.locator('#recipeViewer .recipe-link-automatic').click(); assert ticked('#recipeViewer')==sorted(WANT[1]),ticked('#recipeViewer')
    p.get_by_label('Save ingredient links',exact=True).click(); p.wait_for_timeout(300); assert ev('t.links()')==0 and same(ev('t.now()')),ev('t.now()')
    ev('t.close()'); p.wait_for_timeout(300)
    # Edit recipe: change the lines, then Link steps before saving
    ev('([i,s,l])=>t.set(i,s,l)',[OLD,S,old]); ev('t.editor()'); p.wait_for_timeout(800)
    ev("v=>{const f=document.getElementById('ingredients');f.value=v;for(const k of ['input','change'])f.dispatchEvent(new Event(k,{bubbles:true}))}",'\n'.join(NEW))
    p.locator('#editorInstructionsSection .editor-linked-steps').click(); p.wait_for_timeout(400); root='#editorStepLinker'
    p.locator(root+' .recipe-viewer-steps [data-cooking-token]').nth(1).click(); assert ticked(root)==sorted([STOCK,MEAT]),ticked(root)
    p.locator(root+' .recipe-link-automatic').click(); p.wait_for_timeout(150); assert ticked(root)==sorted(WANT[1]),ticked(root)
    p.screenshot(path=str(OUT/(name.split('.')[0]+'-editor.png')))
    p.locator(root).get_by_label('Save ingredient links',exact=True).click(); p.wait_for_timeout(200); assert p.locator(root).count()==0
    ev("document.getElementById('save').click()"); p.wait_for_timeout(800)
    assert ev('t.meal().ingredients')==NEW,ev('t.meal().ingredients'); assert ev('t.links()')==0 and same(ev('t.now()')),(ev('t.links()'),ev('t.now()'))
    assert not errors,errors; print('PASS',name,'v1187'); c.close()
if __name__=='__main__':
    with sync_playwright() as pw:
        b=pw.chromium.launch(args=['--no-sandbox'])
        for n in ('index.html','meal-rotation-test.html'): run(b,n)
        b.close()
