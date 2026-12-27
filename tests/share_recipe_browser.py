"""S202 (v835): Share recipe in the recipe view copies the recipe (the version being viewed) as plain text; the text pastes back
through Paste a whole recipe with nothing different; a blank recipe fills from it; copy failure says so; sharing changes no data.
Run: python3 tests/share_recipe_browser.py (360px shot in /tmp/share)"""
import sys, json; from pathlib import Path; sys.path.insert(0, str(Path(__file__).parent)); Path('/tmp/share').mkdir(exist_ok=True)
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
LONG='Slow Cooker Honey Garlic Chicken Thighs with Roasted Vegetables'
sb.fixture.HOOK += r'''window.sh={
 rich:(name)=>{const m=meals.find(x=>!x.temporaryMeal);Object.assign(m,{name,ingredients:['For the chicken:','2 lb chicken thighs','3 cloves garlic, minced','For the sauce:','1/4 cup honey','2 tbsp soy sauce'],instructions:[{type:'section',text:'Marinate'},{type:'step',text:'Mix the honey, soy sauce and garlic.'},{type:'step',text:'Marinate the chicken for 2 hours.'},{type:'section',text:'Cook'},{type:'step',text:'Cook on low for 6 hours.'}],notes:'Great with rice.\nLeftovers keep 3 days.',prep:10,total:45,marinate:'',servings:4});persist();return m.id},
 bare:()=>{const m=meals.find(x=>!x.temporaryMeal);Object.assign(m,{name:'X',ingredients:['1 egg'],instructions:[],notes:'',prep:'',total:'',servings:''});setViewingOtherVersion(m,false);delete m.aiAltVersion;persist();return m.id},
 alt:()=>{const m=meals.find(x=>!x.temporaryMeal);m.aiAltVersion={ingredients:['ALT ingredient'],instructions:[{type:'step',text:'ALT step.'}],notes:'ALT note'};persist();return m.id},
 view:()=>{const m=meals.find(x=>!x.temporaryMeal);openSavedMealRecipe(m,null,null)},
 other:()=>{const m=meals.find(x=>!x.temporaryMeal);setViewingOtherVersion(m,true);renderRecipeViewer()},
 edit:()=>{const m=meals.find(x=>!x.temporaryMeal);openEditor(m.id,false)},
 newr:()=>{if(typeof openNewRecipe==='function')return openNewRecipe(),'n';return 'none'},
 vals:()=>Object.fromEntries(['name','ingredients','recipeInstructions','recipeNotes','prep','totaltime','marinate','servings'].map(i=>[i,document.getElementById(i)?.value])),
 clear:()=>{for(const id of ['ingredients','recipeInstructions','recipeNotes','prep','totaltime','marinate','servings']){const e=document.getElementById(id);e.value='';e.dispatchEvent(new Event('input',{bubbles:true}))}},
 meal:()=>JSON.stringify(meals.find(x=>!x.temporaryMeal))
};'''
def tools(p):
    t=p.locator('.recipe-collapse-toggle').first
    if t.count() and t.get_attribute('aria-expanded')=='false': t.click(); p.wait_for_timeout(400)
def share(p):
    p.evaluate("Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:t=>{window.__clip=t;return Promise.resolve()},readText:()=>Promise.resolve(window.__clip||'')}});window.__clip=''")
    p.locator('#recipeViewer .recipe-more').click(); p.wait_for_timeout(300); p.get_by_role('button', name='Share recipe', exact=True).click(); p.wait_for_timeout(300); p.locator('.more-option-row', has_text='Send as text').click(); p.wait_for_timeout(500)  # v1063: the sheet asks link or text
    toast=p.locator('#aiToast').inner_text(); txt=p.evaluate('navigator.clipboard.readText()'); return toast, txt
def paste(p, text):
    p.evaluate("document.querySelectorAll('.toast-dismiss').forEach(x=>x.click())"); p.get_by_role('button', name='Paste a whole recipe').click(); p.wait_for_timeout(300)
    d=p.locator('[role=dialog][aria-label="Paste recipe"]'); d.locator('textarea').fill(text)
    d.get_by_role('button', name='Import pasted recipe').click(); p.wait_for_timeout(600)
def run(b, name):
    c, p, errors, _ = sb.open_page(b, name); p.context.grant_permissions(['clipboard-read','clipboard-write'])
    p.evaluate('sh.rich(%s)' % json.dumps(LONG)); saved=p.evaluate('sh.meal()')
    p.evaluate('sh.view()'); p.wait_for_timeout(1200); tools(p)
    p.evaluate("document.querySelectorAll('.serving-undo-toast,#aiToast').forEach(e=>e.remove())")
    btns=p.locator('.recipe-title-actions button').evaluate_all('b=>b.map(x=>{const r=x.getBoundingClientRect(),s=x.querySelector("svg").getBoundingClientRect();return [x.getAttribute("aria-label").slice(0,20),Math.round(r.left),Math.round(r.top),Math.round(r.width),Math.round(s.width),getComputedStyle(x).color]})')
    print(btns)
    toast, txt = share(p); print(toast); print('-----\n'+txt+'\n-----')
    assert toast=='Recipe copied. Paste it anywhere.'
    assert txt.splitlines()[0]==LONG and 'Prep time: 10 minutes' in txt and 'Cook time: 35 minutes' in txt and 'Servings: 4' in txt and '1. Mix the honey' in txt and '3. Cook on low' in txt and 'Leftovers keep 3 days.' in txt
    p.screenshot(path='/tmp/share/%s-toast.png' % name)
    assert p.evaluate('sh.meal()')==saved, 'share changed data'
    # round trip into the same recipe: nothing differs
    p.keyboard.press('Escape'); p.wait_for_timeout(300)
    p.evaluate('sh.edit()'); p.wait_for_timeout(1000); before=p.evaluate('sh.vals()')
    paste(p, txt); assert p.locator('.whole-import-dialog').count()==0, 'round trip found differences: '+p.locator('.whole-import-dialog').inner_text()
    assert p.evaluate('sh.vals()')==before, (p.evaluate('sh.vals()'), before)
    # into an empty recipe: every part fills
    p.evaluate('sh.clear()'); paste(p, txt); v=p.evaluate('sh.vals()'); print(v)
    for k in ['ingredients','recipeInstructions','recipeNotes','prep','totaltime','servings']: assert v[k].rstrip('m')==before[k].rstrip('m'), (k, v[k], before[k])
    p.evaluate("document.querySelector('#editor')&&0")
    print('round trip ok')
    c.close()
    # other version + bare recipe
    c, p, errors2, _ = sb.open_page(b, name); p.context.grant_permissions(['clipboard-read','clipboard-write'])
    p.evaluate('sh.rich("Curry")'); p.evaluate('sh.alt()'); p.evaluate('sh.view()'); p.wait_for_timeout(1000); tools(p)
    t1=share(p)[1]; assert 'ALT' not in t1 and '2 lb chicken' in t1, t1
    p.evaluate('sh.other()'); p.wait_for_timeout(800); tools(p)
    t2=share(p)[1]; print('other version:\n'+t2); assert 'ALT ingredient' in t2 and 'ALT step.' in t2 and 'ALT note' in t2 and '2 lb chicken' not in t2
    p.keyboard.press('Escape'); p.wait_for_timeout(300)
    p.evaluate('sh.bare()'); p.evaluate('sh.view()'); p.wait_for_timeout(1000); tools(p)
    t3=share(p)[1]; print('bare:', repr(t3)); assert t3=='X\n\nIngredients\n1 egg'
    p.evaluate("document.querySelectorAll('#aiToast').forEach(e=>e.remove())")
    # copy failure message
    p.evaluate("Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:()=>Promise.reject(new Error('no'))}});document.execCommand=()=>false")
    p.locator('#recipeViewer .recipe-more').click(); p.wait_for_timeout(300); p.get_by_role('button', name='Share recipe', exact=True).click(); p.wait_for_timeout(300); p.locator('.more-option-row', has_text='Send as text').click(); p.wait_for_timeout(400); f=p.locator('#aiToast').inner_text(); assert f=='Could not copy the recipe.', f
    assert not errors and not errors2, (errors, errors2)
    print('PASS', name); c.close()
with sync_playwright() as pw:
    b = pw.chromium.launch(args=['--no-sandbox'])
    for n in (sys.argv[1:] or ['index.html', 'meal-rotation-test.html']): run(b, n)
    b.close()
