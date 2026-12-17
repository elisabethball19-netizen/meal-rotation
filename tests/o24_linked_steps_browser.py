"""O24: Edit recipe "Linked steps" opens the recipe view's link screen (split view, checkable ingredients, steps below,
automatic picks preselected); picks apply only on the recipe's check; Back closes only the window; no step chips.
Replaces step_link_pending_browser and part3a_step_chips_browser (retired with the chips).
Run: python3 tests/o24_linked_steps_browser.py (360px shots in /tmp/o24)"""
import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
OUT=Path('/tmp/o24')
sb.fixture.HOOK+=r'''window.o24={
 meal:()=>{const m=meals.find(x=>!x.spiceMix&&!x.leftoversCard&&!x.temporaryMeal);m.name='Crying Tiger Thai Grilled Steak with Jaew Dipping Sauce';m.ingredients=['Steak marinade:','1½ lb sirloin steak','1 tbsp coconut aminos','2 tsp fish sauce','¾ tsp brown sugar','3 cloves garlic, minced','Jaew:','2 tbsp lime juice','1 tsp chili flakes','1 tbsp toasted rice powder'];m.instructions='Combine the coconut aminos, fish sauce, brown sugar and garlic. Coat the steak.\nMarinate 1 to 2 hours.\nGrill the steak 4 to 5 minutes per side, then rest and slice.\nStir the lime juice, chili flakes and rice powder together for the jaew.';m.ingredientStepLinks=[];persist();return m.id},
 view:id=>{recipeViewPrefs.mode='split';openRecipeViewer(meals.find(m=>m.id===id),null)},
 link:()=>{const t=recipeViewer.content.querySelector('.recipe-instructions-pane [data-cooking-token]').dataset.cookingToken;beginRecipeLinkEdit(recipeViewer,t)},
 mode:()=>recipeViewingMode()
};'''

sb.fixture.HOOK+=r'''window.o24b={open:id=>openEditor(id),links:id=>JSON.stringify(meals.find(m=>m.id===id).ingredientStepLinks||[]),dirty:()=>editorHasPendingChanges(),auto:id=>{const m=meals.find(x=>x.id===id);return JSON.stringify([...recipeIngredientMatches(m)].map(([k,v])=>[k,v]))}};'''
def run(b,name):
    tag=name.split('.')[0]; c,p,errors,_=sb.open_page(b,name); p.set_viewport_size({'width':360,'height':780})
    mid=p.evaluate('o24.meal()'); p.evaluate('i=>o24b.open(i)',mid); p.wait_for_timeout(900)
    assert p.locator('#editor .step-chip, #editor .ingredient-text-toggle, #ingredientStepView').count()==0,'chips gone'
    assert p.locator('#ingredients').is_visible()
    ls=p.locator('#editorInstructionsSection .editor-linked-steps'); assert ls.is_visible() and ls.inner_text()=='Linked steps'
    p.locator('#editorInstructionsSection').scroll_into_view_if_needed(); OUT.mkdir(exist_ok=True); p.screenshot(path=f'/tmp/o24/{tag}-o24-editor.png')
    hb=p.evaluate("(()=>{const s=document.querySelector('#editorInstructionsSection>summary').getBoundingClientRect(),l=document.querySelector('.editor-linked-steps').getBoundingClientRect(),i=document.getElementById('instructionPhotoButton').getBoundingClientRect(),g=document.getElementById('ingredientPhotoButton').getBoundingClientRect();return [Math.round(l.right),Math.round(i.left),Math.round(i.right),Math.round(g.right),Math.round(s.top+s.height/2-(l.top+l.height/2))]})()"); print(hb)
    ls.click(); p.wait_for_timeout(500)
    w=p.locator('#editorStepLinker'); assert w.is_visible()
    sel=w.locator('.recipe-link-selected'); assert sel.count()==1 and 'Combine' in sel.inner_text()
    checked=[x.get_attribute('aria-label') for x in w.locator('input:checked').all()]; print('step1 auto',checked)
    OUT.mkdir(exist_ok=True); p.screenshot(path=f'/tmp/o24/{tag}-o24-linker.png')
    # step 4: add sirloin by hand, then switch
    w.locator('.recipe-viewer-steps .cooking-item',has_text='Stir the lime').click(); p.wait_for_timeout(200)
    print('step4 auto',[x.get_attribute('aria-label') for x in w.locator('input:checked').all()])
    w.get_by_label('1½ lb sirloin steak').check(); assert w.locator('.recipe-link-automatic').get_attribute('aria-pressed')=='false'
    w.locator('.recipe-viewer-steps .cooking-item',has_text='Marinate 1').click(); p.wait_for_timeout(200)
    w.locator('.recipe-viewer-steps .cooking-item',has_text='Stir the lime').click(); p.wait_for_timeout(200)
    assert w.get_by_label('1½ lb sirloin steak').is_checked(),'pending kept'
    w.get_by_role('button',name='Save ingredient links').click(); p.wait_for_timeout(300)
    assert w.count()==0 and p.locator('#editor .editor').count()==1 and p.evaluate('o24b.dirty()')
    assert p.evaluate('i=>o24b.links(i)',mid)=='[]','not saved before recipe check'
    # cancel window discards; back closes only window
    ls.click(); p.wait_for_timeout(300); w.locator('.recipe-viewer-steps .cooking-item',has_text='Grill').click(); w.get_by_label('2 tbsp lime juice').check(); w.get_by_role('button',name='Cancel ingredient links').click(); p.wait_for_timeout(300)
    ls.click(); p.wait_for_timeout(300); p.go_back(); p.wait_for_timeout(500); assert w.count()==0 and p.locator('#editor .editor').count()==1
    p.locator('#save').click(); p.wait_for_timeout(900)
    links=json.loads(p.evaluate('i=>o24b.links(i)',mid)); print(links); assert len(links)==1 and len(links[0]['ingredients'])==4
    # reopen: automatic restore
    p.evaluate('i=>o24b.open(i)',mid); p.wait_for_timeout(900); p.locator('.editor-linked-steps').click(); p.wait_for_timeout(300)
    w.locator('.recipe-viewer-steps .cooking-item',has_text='Stir the lime').click(); assert w.get_by_label('1½ lb sirloin steak').is_checked()
    w.locator('.recipe-link-automatic').click(); assert not w.get_by_label('1½ lb sirloin steak').is_checked()
    w.get_by_role('button',name='Save ingredient links').click(); p.locator('#save').click(); p.wait_for_timeout(900)
    assert p.evaluate('i=>o24b.links(i)',mid)=='[]', p.evaluate('i=>o24b.links(i)',mid)
    assert not errors,errors; print('PASS',name); c.close()
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    for n in ('index.html','meal-rotation-test.html'): run(b,n)
    b.close()
