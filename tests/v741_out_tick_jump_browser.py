"""v741 (S67): ticking an ingredient in Out of an ingredient must not move the screen. Setup from v739."""
import os
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402

OUT = Path(os.environ.get('V739_OUT', '/tmp/v739'))
OUT.mkdir(parents=True, exist_ok=True)
LONG = 'Slow-Cooker Honey Garlic Chicken Thighs with Crispy Smashed Potatoes and Green Beans'
ANSWER = ('Title: ' + LONG + '\nPrep time: 10 minutes\nCook time: 30 minutes\nServings: 4\nIngredients\n'
          '1 cup rice [1]\n1 lb chicken [1]\n1 tsp salt [1]\nInstructions\n1. Cook the rice and chicken.\nNotes\nLess salt.')
sb.fixture.HOOK += '''window.h741assoc=()=>{const m=meals.find(x=>x.id===h739m.id);m.instructions='1. Add the paste to the pan.\\n2. Stir in the rice.\\n3. Add the rest of the paste.';const it=recipeAssociationItems(m);return [it.ingredients.length,it.steps.length]};window.h741dup=()=>{meals.find(x=>x.id===h739m.id).ingredients=['1 tbsp tomato paste','2 cups rice','1 tbsp tomato paste'];persist()};window.h741groc=()=>openTopIngredientChooser(meals.find(x=>x.id===h739m.id));window.h741long=()=>{meals.find(x=>x.id===h739m.id).ingredients=Array.from({length:25},(_,i)=>(i+1)+' cups ingredient number '+(i+1)+' with a fairly long name to wrap');persist()};window.h739reqs=[];copyAskAiText=async t=>{h739reqs.push(t);return true};window.open=()=>null;
window.h739={
 meal:()=>{try{(typeof testStorage!=='undefined'?testStorage:localStorage).setItem(AI_FEATURES_KEY,'on')}catch(e){}const m=meals.find(x=>x.name&&!x.leftoversCard&&x.cat&&!x.spiceMix&&(x.ingredients||[]).length>1);m.name=%r;persist();window.h739m=m;return m.id},
 view:()=>openSavedMealRecipe(meals.find(x=>x.id===h739m.id),null,captureMealEditorOrigin()),
 menu:()=>openAiRecipeMenu(meals.find(x=>x.id===h739m.id)),
 state:()=>({viewer:recipeViewer?String(recipeViewer.mealId):null,edit:editId,pending:aiPending()?.job||null,shown:!!aiPending()?.recipePopupShown,popup:!!document.querySelector('.recipe-ai-popup')}),
 m:id=>JSON.parse(JSON.stringify(meals.find(x=>String(x.id)===String(id??h739m.id))||null)),
 pend:shown=>setAiPending({job:'ask',recipeId:String(h739m.id),recipeName:h739m.name,at:Date.now(),recipePopupShown:shown}),
 close:()=>{if(recipeViewer)finishRecipeViewerClose(false)},
 ask:()=>{showTop=true;aiTabActive=true;groceryTabActive=false;allMealsActive=false;editId=null;renderList()}
};''' % LONG



def run(b, name):
    c, p, errors, prefix = sb.open_page(b, name)
    p.set_viewport_size({'width': 360, 'height': 740}); p.wait_for_timeout(400)
    p.evaluate('h739.meal()'); p.evaluate('h741long()'); p.evaluate('h739.view()'); p.wait_for_timeout(500)
    p.evaluate('h739.menu()'); p.wait_for_timeout(300)
    p.locator('.ai-recipe-menu .ai-choice', has_text='out of an ingredient').click(); p.wait_for_timeout(500)
    rows = p.locator('.ask-ai-dialog .ai-out-row'); n = rows.count(); print(name, 'rows', n)
    pos = lambda: p.evaluate("""()=>{const d=document.querySelector('.ask-ai-dialog'),sc=[...document.querySelectorAll('.ask-ai-dialog, .ask-ai-dialog *')].filter(e=>e.scrollHeight>e.clientHeight+2).map(e=>e.className+':'+e.scrollTop);const r=document.querySelectorAll('.ai-out-row')[%d].getBoundingClientRect();return {y:scrollY,sc,top:Math.round(r.top)}}""")
    for i in range(min(n, 3)):
        k = n - 1 - i
        rows.nth(k).scroll_into_view_if_needed(); p.wait_for_timeout(200)
        a = p.evaluate("""k=>{const r=document.querySelectorAll('.ai-out-row')[k].getBoundingClientRect();return {y:scrollY,top:Math.round(r.top),sc:[...document.querySelectorAll('.ask-ai-dialog, .ask-ai-dialog *, .recipe-import-dialog, .recipe-import-dialog *')].filter(e=>e.scrollHeight>e.clientHeight+2).map(e=>e.scrollTop)}}""", k)
        rows.nth(k).locator('input').tap(); p.wait_for_timeout(300)
        z = p.evaluate("""k=>{const r=document.querySelectorAll('.ai-out-row')[k].getBoundingClientRect();return {y:scrollY,top:Math.round(r.top),sc:[...document.querySelectorAll('.ask-ai-dialog, .ask-ai-dialog *, .recipe-import-dialog, .recipe-import-dialog *')].filter(e=>e.scrollHeight>e.clientHeight+2).map(e=>e.scrollTop)}}""", k)
        print(name, 'tick', k, a, '->', z)
        assert a == z, (a, z)
    c.close(); print('PASS', name, flush=True)


def dup(b, name):
    c, p, errors, prefix = sb.open_page(b, name)
    p.set_viewport_size({'width': 360, 'height': 740}); p.wait_for_timeout(400)
    p.evaluate('h739.meal()'); p.evaluate('h741dup()'); p.evaluate('h741groc()'); p.wait_for_timeout(700)
    assert p.evaluate('h741assoc()') == [3, 3], 'each duplicate ingredient line can be linked on its own'
    rows = p.locator('[aria-label="Edit groceries"] .grocery-include-row'); assert rows.count() == 2, rows.count()
    row = rows.filter(has_text='tomato paste'); sw = row.locator('.grocery-include-switch')
    for want in (True, False, True, False):
        if sw.is_checked() != want: sw.tap(); p.wait_for_timeout(300)
        assert sw.is_checked() == want, ('switch follows the tap', want)
    p.screenshot(path='/tmp/v741-dup-groceries-%s.png' % name.split('.')[0])
    c.close(); print('PASS dup', name, flush=True)


def groceries(b, name):
    c, p, errors, prefix = sb.open_page(b, name)
    p.set_viewport_size({'width': 360, 'height': 740}); p.wait_for_timeout(400)
    p.evaluate('h739.meal()'); p.evaluate('h741long()'); p.evaluate('h741groc()'); p.wait_for_timeout(700)
    sw = p.locator('[aria-label="Edit groceries"] .grocery-include-switch'); n = sw.count(); print(name, 'switches', n)
    get = lambda k: p.evaluate('''k=>{const l=document.querySelector('[aria-label="Edit groceries"] div[style*="overflow-y"]'),r=document.querySelectorAll('.grocery-include-row')[k].getBoundingClientRect();return {st:l.scrollTop,top:Math.round(r.top),y:scrollY}}''', k)
    for k in (12, 13, 14, 20):
        sw.nth(k).scroll_into_view_if_needed(); p.wait_for_timeout(200)
        a = get(k); sw.nth(k).tap(); p.wait_for_timeout(400); z = get(k)
        print(name, 'groc tick', k, a, '->', z)
        assert a == z, (a, z)
    c.close(); print('PASS groceries', name, flush=True)


with sync_playwright() as pw:
    b = pw.chromium.launch()
    for name in ['index.html', 'meal-rotation-test.html']:
        run(b, name); groceries(b, name); dup(b, name)
