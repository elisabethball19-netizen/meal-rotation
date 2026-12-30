"""v1150 (S404): in the link screens (recipe page in split view, Edit recipe > Link steps) the Ingredients heading says which step the boxes belong to and who
picked them ('Step 6: automatic' / 'your picks' / 'none found'; 'All steps: automatic' after the button since v1153), and Use Automatic Matching or opening a step brings its first ticked ingredient into view.
Synthetic recipe (no saved data). Both app files. Run: python3 tests/v1150_automatic_matching_shows_browser.py (360px shots in /tmp/v1150)"""
import sys; from pathlib import Path; sys.path.insert(0,str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
OUT=Path('/tmp/v1150')
sb.fixture.HOOK+=r'''window.v1150={open:(i,s,mode)=>{const m=meals.find(m=>m.id===2);m.name='Thai Garlic Pork with a Rather Long Name That Wraps';m.ingredients=i;m.instructions=s;m.ingredientStepLinks=[];recipeViewPrefs.mode=mode;recipeViewPrefs.syncIngredients=true;saveRecipeViewPrefs();openSavedMealRecipe(m)},
 hold:n=>beginRecipeLinkEdit(recipeViewer,[...recipeViewer.content.querySelectorAll('.recipe-viewer-steps [data-cooking-token]')][n].dataset.cookingToken),
 editor:()=>openEditor(2),links:()=>(meals.find(m=>m.id===2).ingredientStepLinks||[]).length,close:()=>{recipeViewer.linkEdit=null;closeRecipeViewer()},
 st:root=>{const r=document.querySelector(root),p=r.querySelector('.recipe-ingredients-pane'),b=p.getBoundingClientRect(),h=p.querySelector('.recipe-section-head')?.offsetHeight||0;return {label:p.querySelector('.recipe-sync-label')?.textContent||null,labels:p.querySelectorAll('.recipe-sync-label').length,over:p.scrollWidth-p.clientWidth,ticked:[...p.querySelectorAll('input:checked')].map(i=>i.closest('.recipe-link-ingredient')).map(e=>{const q=e.getBoundingClientRect();return [e.textContent,q.top>=b.top+h-1&&q.bottom<=b.bottom+1]})}}};'''
I=['For the pork:','2 lb pork shoulder or pork loin, sliced thin and bite-size','10 cloves garlic, mashed to a rough paste','2 tbsp fish sauce*','2 tbsp coconut aminos','1 tsp white pepper','2 tsp cornstarch','For cooking:','4-6 tbsp oil','2–4 cloves garlic, minced','For the pan sauce:','2 tsp cornstarch','2 pinches white pepper','1 cup water','2 tbsp coconut aminos','2 tsp fish sauce*','For serving:','2 limes, cut into wedges','Cooked jasmine rice']
S=['Mix the mashed garlic, fish sauce, coconut aminos and white pepper.','Toss with the pork and marinate 30 minutes.','Stir together all the pan sauce ingredients except the minced garlic, and set aside.','Rest.','Heat about a third of the oil in a large pan. Cook the pork in a single layer.','Lower the heat. Add the minced garlic and cook it in the drippings for about 30 seconds.']
GARLIC='2–4 cloves garlic, minced'
def flow(p,root,step,shot):
    st=lambda:p.evaluate('r=>v1150.st(r)',root); auto=p.locator(root+' .recipe-link-automatic'); box=p.locator(root+' .recipe-link-ingredient input').first
    top=lambda:p.locator(root+' .recipe-ingredients-pane').evaluate('e=>{e.scrollTop=0}')
    step(5); s=st(); assert s['label']=='Step 6: automatic' and s['ticked']==[[GARLIC,True]],s
    top(); box.click(); s=st(); assert s['label']=='Step 6: your picks' and len(s['ticked'])==2,s
    p.screenshot(path=str(OUT/(shot+'-picks.png')))
    top(); auto.click(); p.wait_for_timeout(150); s=st(); assert s['label']=='All steps: automatic' and s['ticked']==[[GARLIC,True]] and s['over']<=0,s
    p.screenshot(path=str(OUT/(shot+'-automatic.png')))
    top(); auto.click(); p.wait_for_timeout(150); assert st()['ticked']==[[GARLIC,True]]      # already automatic: the tap still shows its ingredient
    step(3); s=st(); assert s['label']=='Step 4: none found' and s['ticked']==[],s
    step(2); s=st(); assert s['label']=='Step 3: automatic' and len(s['ticked'])==5 and any(v for _,v in s['ticked']) and s['labels']==1,s
    top(); box.click(); step(5); step(2); assert st()['label']=='Step 3: your picks'           # another step's picks stay
def run(b,name):
    c,p,errors,_=sb.open_page(b,name); p.set_viewport_size({'width':360,'height':780}); OUT.mkdir(exist_ok=True); tag=name.split('.')[0]
    p.evaluate('([i,s])=>v1150.open(i,s,"split")',[I,S]); p.wait_for_selector('.recipe-sync-label')
    root='#recipeViewer'; first=[True]
    def step(n):
        if first[0]: p.evaluate('n=>v1150.hold(n)',n); first[0]=False
        else: p.locator(root+' .recipe-viewer-steps [data-cooking-token]').nth(n).click()
        p.wait_for_timeout(200)
    flow(p,root,step,tag+'-recipe')
    p.get_by_label('Save ingredient links',exact=True).click(); p.wait_for_timeout(300); s=p.evaluate('r=>v1150.st(r)',root)
    assert s['label']=='For step 3' and s['labels']==1 and p.evaluate('v1150.links()')==1,s   # the usual label comes back
    p.evaluate('v1150.close()'); p.wait_for_timeout(300)
    p.evaluate('([i,s])=>v1150.open(i,s,"full")',[I,S]); p.wait_for_timeout(400); p.evaluate('v1150.hold(5)'); p.wait_for_timeout(200)
    s=p.evaluate('r=>v1150.st(r)',root); assert s['label'] is None and [t for t,_ in s['ticked']]==[GARLIC],s   # Full view: no label, as before
    p.locator(root+' .recipe-link-automatic').click(); p.evaluate('v1150.close()'); p.wait_for_timeout(300)
    p.evaluate('v1150.editor()'); p.wait_for_timeout(900); p.locator('#editorInstructionsSection .editor-linked-steps').click(); p.wait_for_timeout(500)
    root='#editorStepLinker'; flow(p,root,step,tag+'-editor')
    assert not errors,errors; print('PASS',name,'v1150'); c.close()
if __name__=='__main__':
    with sync_playwright() as pw:
        b=pw.chromium.launch(args=['--no-sandbox'])
        for n in ('index.html','meal-rotation-test.html'): run(b,n)
        b.close()
