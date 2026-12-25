"""v990 (S288, O20): split view's Ingredients heading names the step the list follows ('For step 4' / 'None for step 5') and tints that step;
steps link ingredients they name when two lines share the name, the amount is a range, or a bracket note follows.
Synthetic recipes (no saved data). Run: python3 tests/v990_split_step_label_browser.py"""
import sys; from pathlib import Path; sys.path.insert(0,str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
sb.fixture.HOOK += r'''window.vn=(ingredients,instructions)=>{const m={id:9301,name:'X',ingredients,instructions},it=recipeAssociationItems(m),r=recipeIngredientMatches(m),name=new Map(it.ingredients.map(i=>[i.token,i.text]));return it.steps.map(s=>(r.get(s.token)||[]).map(t=>name.get(t)))};
window.v990={open:(ing,steps,sync=true,mode='split')=>{const m=meals.find(m=>m.id===2);m.ingredients=ing;m.instructions=steps;m.ingredientStepLinks=[];recipeViewPrefs.mode=mode;recipeViewPrefs.syncIngredients=sync;saveRecipeViewPrefs();openSavedMealRecipe(m)},
 sync:on=>{recipeViewer.sync.checked=on;recipeViewer.sync.onchange()},
 state:()=>{const q=s=>[...document.querySelectorAll('#recipeViewer '+s)],l=q('.recipe-sync-label'),p=q('.recipe-ingredients-pane')[0];return {label:l.map(x=>x.textContent),step:q('.recipe-sync-step').map(x=>x.textContent),lit:q('.recipe-sync-relevant').map(x=>x.textContent),over:p.scrollWidth-p.clientWidth}},
 top:()=>{const p=document.querySelector('.recipe-ingredients-pane'),h=p.querySelector('.recipe-section-head').getBoundingClientRect(),lit=p.querySelector('.recipe-sync-relevant')?.getBoundingClientRect(),b=p.getBoundingClientRect();return {head:h.top-b.top,gap:lit?lit.top-h.bottom:null}}};'''
ING=['2 tbsp oil, divided','4 boneless skinless chicken thighs with a rather long description that wraps','1 onion','2 carrots','1 cup rice','2 cups chicken broth','1 tsp paprika','1 tsp cumin','½ cup sour cream','1 cup frozen peas']
STEPS=['Heat 1 tbsp oil in a large pan.','Cook for 6 minutes without moving anything, until the edges are golden brown all around.','Stir in the paprika and cumin.','Cover and rest.','Stir in the peas.']
def links(p):
    g=p.evaluate('([a,b])=>vn(a,b)',[['4 to 6 green onions, chopped','1 lb linguine (reserve 1 cup cooking liquid)','2 tbsp oil','1 cup frozen peas','Enough water to cover','Juice of ½ lime','1 to 2 tsp chili crisp, or red pepper flakes'],
        ['Top with green onions.','Cook the linguine in the water.','Heat the oil.','Stir in the peas.','Add the lime juice.','Press for crisp edges.','Add chili crisp.','Soak in an ice bath.']])
    assert [len(x) for x in g]==[1,2,1,1,1,0,1,0],g
    g=p.evaluate('([a,b])=>vn(a,b)',[['8 tbsp butter (cold)','1 cup sugar','4 tbsp butter (melted)','2 tsp cinnamon','1 tbsp butter (melted)'],['Rub the cold butter into the sugar.','Brush with 4 tbsp butter and dust with cinnamon.','Finish with 1 tbsp butter.','Use 3 cups butter.']])
    assert '8 tbsp butter (cold)' in g[0] and '4 tbsp butter (melted)' in g[1] and g[2]==['1 tbsp butter (melted)'] and g[3]==[],g
    g=p.evaluate('([a,b])=>vn(a,b)',[['6 dried guajillo chiles','2 dried ancho chiles','2 tbsp rice vinegar','1 tbsp white vinegar'],['Toast the chiles.','Add the vinegar.']])
    assert len(g[0])==2 and g[1]==[],g          # a plural means both; a singular is never guessed
    g=p.evaluate('([a,b])=>vn(a,b)',[['3 cups flour','1 cup sugar','1 tsp salt','2 tbsp butter','1 cup flour','1 tbsp cinnamon'],['Mix the butter, flour and cinnamon.','Whisk the flour, sugar and salt.']])
    assert '1 cup flour' in g[0] and '3 cups flour' in g[1],g   # the line nearest the step's other ingredients
    g=p.evaluate('([a,b])=>vn(a,b)',[['1 tsp sea salt for shrimp','1 lb large shrimp','1 tbsp neutral oil','1 tsp sesame oil'],['Add the shrimp.','Heat the oil.']])
    assert g==[['1 lb large shrimp'],['1 tbsp neutral oil']],g
def run(b,name):
    c,p,errors,_=sb.open_page(b,name)
    links(p)
    p.evaluate('([i,s])=>v990.open(i,s)',[ING,STEPS]);p.wait_for_selector('.recipe-sync-label')
    s=p.evaluate('v990.state()');assert s['label']==['For step 1'] and s['step']==[STEPS[0]] and s['lit'],s
    steps=p.locator('.recipe-instructions-pane .recipe-viewer-steps [data-cooking-token]')
    want=['None for step 2','For step 3','None for step 4','For step 5']
    for i,label in enumerate(want):
        steps.nth(i).click();p.wait_for_function('l=>document.querySelector(".recipe-sync-label")?.textContent===l',arg=label);p.wait_for_timeout(500)
        s=p.evaluate('v990.state()');assert s['step']==[STEPS[i+1]] and bool(s['lit'])==label.startswith('For') and s['over']<=0,s
        t=p.evaluate('v990.top()');assert t['head']>=-1 and (t['gap'] is None or t['gap']>=-1),t   # heading in view, highlighted line not under it
    # the switch turns the label and the tint off and on; Full view never has them
    p.evaluate('v990.sync(false)');s=p.evaluate('v990.state()');assert s['label']==[] and s['step']==[],s
    p.evaluate('v990.sync(true)');p.wait_for_selector('.recipe-sync-label');assert len(p.evaluate('v990.state()')['label'])==1
    p.keyboard.press('Escape');p.evaluate('([i,s])=>v990.open(i,s,true,"full")',[ING,STEPS]);p.wait_for_timeout(400)
    s=p.evaluate('v990.state()');assert s['label']==[] and s['step']==[],s
    # v992: the Split View button names the step at once, both at the top and scrolled to where the steps were left
    p.locator('.recipe-view-mode').evaluate('b=>b.click()');p.wait_for_selector('.recipe-sync-label',timeout=1500)
    s=p.evaluate('v990.state()');assert len(s['label'])==1 and len(s['step'])==1,s
    for _ in range(2): p.locator('.recipe-view-mode').evaluate('b=>b.click()');p.wait_for_timeout(600)
    s=p.evaluate('v990.state()');assert len(s['label'])==1 and len(s['step'])==1,s
    # numbers follow the printed ones, which restart in each part of the recipe
    p.keyboard.press('Escape');p.evaluate('([i,s])=>v990.open(i,s)',[ING,[{'type':'section','text':'Rice'},{'type':'step','text':'Cook the rice.'},{'type':'section','text':'Peas'},{'type':'step','text':'Stir in the peas.'}]])
    p.wait_for_selector('.recipe-sync-label');steps.nth(0).click();p.wait_for_function('document.querySelector(".recipe-sync-step")?.textContent==="Stir in the peas."')
    assert p.evaluate('v990.state()')['label']==['For step 1']
    p.keyboard.press('Escape');p.evaluate('([i,s])=>v990.open(i,s)',[ING,[]]);p.wait_for_timeout(400);assert p.evaluate('v990.state()')['label']==[]
    assert not errors,errors; print('PASS',name,'v990'); c.close()
if __name__=='__main__':
    with sync_playwright() as pw:
        b=pw.chromium.launch(args=['--no-sandbox'])
        for n in ('index.html','meal-rotation-test.html'): run(b,n)
        b.close()
