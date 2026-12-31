"""v1148 (O20, S402): a step that names an ingredient section links that section ('all the pan sauce ingredients' = 'For the pan sauce:'),
and foods after 'except' are left out. Synthetic recipes (no saved data). Both app files. Run: python3 tests/v1148_section_ingredients_browser.py"""
import sys; from pathlib import Path; sys.path.insert(0,str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
sb.fixture.HOOK += r'''window.vn=m=>{const it=recipeAssociationItems(m),r=recipeIngredientMatches(m),name=new Map(it.ingredients.map(i=>[i.token,i.text]));return it.steps.map(s=>(r.get(s.token)||[]).map(t=>name.get(t)))};
window.legacy=m=>{const c={...m,stepLinkerV1:recipeContentSignature(m)};return vn(c)};
window.saved=m=>{const it=recipeAssociationItems(m);return vn({...m,ingredientStepLinks:[{step:it.steps[2].token,ingredients:[it.ingredients[0].token]}]})};'''
SAUCE=['2 tsp cornstarch','2 pinches white pepper','1 cup water','2 tbsp coconut aminos','2 tsp fish sauce*']
def pork(garlic_in_sauce):
    g=['2–4 cloves garlic, minced']
    return {'id':9301,'name':'Thai Garlic Pork','ingredients':['For the pork:','1 lb pork loin, thinly sliced','1 tbsp coconut aminos','1 tbsp cornstarch','For cooking:','3 tbsp oil']+([] if garlic_in_sauce else g)+['For the pan sauce:']+(g if garlic_in_sauce else [])+SAUCE+['For serving:','2 limes, cut into wedges','Cooked jasmine rice'],
     'instructions':['Slice the pork thinly.','Marinate the pork with the coconut aminos.','Stir together all the pan sauce ingredients except the minced garlic, and set aside.','Just before cooking, toss the marinated pork with its cornstarch.','Heat about a third of the oil in a large pan. Cook the pork in batches.','Add the garlic, then pour in the sauce.']}
def one(step,ings,**k): return {'id':9302,'name':'One','ingredients':ings,'instructions':[step],**k}
TWO=['For the sauce:','1 tbsp honey','2 tbsp soy sauce','For the dipping sauce:','1 tbsp vinegar','1 clove garlic','1 tsp sugar']
ONE=['For the pan sauce:','1 clove garlic, minced','1 tbsp lime juice','2 tsp fish sauce','1 cup water','For the rice:','2 cups rice']
def run(b,name):
    c,p,errors,_=sb.open_page(b,name); vn=lambda m:p.evaluate('m=>vn(m)',m); garlic='2–4 cloves garlic, minced'
    for inside in (True,False):
        g=vn(pork(inside)); assert sorted(g[2])==sorted(SAUCE),g
        assert '1 tbsp cornstarch' in g[3] and '2 tsp cornstarch' not in g[3],g
        assert garlic in g[5],g
    rest=['1 tbsp lime juice','2 tsp fish sauce','1 cup water']
    for step,want in [
      ('Combine the pan sauce ingredients in a bowl.',ONE[1:5]),
      ('Combine all the ingredients for the pan sauce.',ONE[1:5]),
      ('Whisk the sauce ingredients together.',ONE[1:5]),
      ('Whisk the pan sauce ingredients (except the garlic) in a bowl.',rest),
      ('Except for the garlic, combine all the pan sauce ingredients.',rest),
      ('Mix the pan sauce ingredients, excluding the garlic, lime juice, and water, then set aside.',['2 tsp fish sauce']),
      ('Mix all the pan sauce ingredients except the garlic and stir in the rice.',rest+['2 cups rice']),
      ('Mix all the pan sauce ingredients except the garlic. Rub the garlic on the bowl.',ONE[1:5]),
      ('Pour the pan sauce over the bowl.',ONE[1:5]),  # v1163: no step makes it, so it links here
      ('Add everything except the rice.',[]),
      ('Add the remaining ingredients except the rice.',ONE[1:5])]:
        g=vn(one(step,ONE))[0]; assert sorted(g)==sorted(want),(step,g)
    assert sorted(vn(one('Mix the dipping sauce ingredients.',TWO))[0])==sorted(TWO[4:]),vn(one('Mix the dipping sauce ingredients.',TWO))
    assert sorted(vn(one('Mix the sauce ingredients.',TWO))[0])==sorted(TWO[1:3])
    assert sorted(vn(one('Mix the sauce ingredients and the dipping sauce ingredients.',TWO))[0])==sorted(TWO[1:3]+TWO[4:])
    dry=['WET INGREDIENTS','2 eggs','DRY INGREDIENTS','1 cup flour','1 tsp baking soda']
    assert vn(one('Mix the dry ingredients.',dry))[0]==dry[3:]
    assert vn(one('Mix the ingredients.',[]))==[[]]
    g=p.evaluate('m=>legacy(m)',pork(True)); assert g[2]==[garlic],g   # recipes kept on the earlier matching do not change
    g=p.evaluate('m=>saved(m)',pork(True)); assert g[2]==['1 lb pork loin, thinly sliced'],g   # links she saved always win
    assert not errors,errors; print('PASS',name,'v1148'); c.close()
if __name__=='__main__':
    with sync_playwright() as pw:
        b=pw.chromium.launch(args=['--no-sandbox'])
        for n in ('index.html','meal-rotation-test.html'): run(b,n)
        b.close()
