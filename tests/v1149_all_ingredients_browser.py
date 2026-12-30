"""v1149 (O20, S403): 'Mix all ingredients' in a recipe without sections links every ingredient except the serving items.
Synthetic recipes (no saved data). Both app files. Run: python3 tests/v1149_all_ingredients_browser.py"""
import sys; from pathlib import Path; sys.path.insert(0,str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
sb.fixture.HOOK += r'''window.vn=m=>{const it=recipeAssociationItems(m),r=recipeIngredientMatches(m),name=new Map(it.ingredients.map(i=>[i.token,i.text]));return it.steps.map(s=>(r.get(s.token)||[]).map(t=>name.get(t)))};
window.saved=m=>{const it=recipeAssociationItems(m);return vn({...m,ingredientStepLinks:[{step:it.steps[0].token,ingredients:[it.ingredients[0].token]}]})};'''
DIP=['1 cup sour cream','1 packet dip mix','10 oz spinach','1 cup water chestnuts, chopped'];SERVE=['For serving:','Crackers']
def m(steps,ings): return {'id':9401,'name':'Dip','ingredients':ings,'instructions':steps}
def run(b,name):
    c,p,errors,_=sb.open_page(b,name); vn=lambda s,i:p.evaluate('m=>vn(m)',m(s,i))
    for step in ('Mix all ingredients well.','Combine all of the ingredients in a bowl.','Place ingredients in a blender and blend.','Mix everything together.','Toss the spinach with all the ingredients.'):
        assert vn([step,'Chill for an hour.'],DIP+SERVE)==[DIP,[]],(step,vn([step,'Chill for an hour.'],DIP+SERVE))
    assert vn(['Mix all ingredients except the spinach.','Fold in the spinach.'],DIP)==[[x for x in DIP if 'spinach' not in x],['10 oz spinach']]
    assert vn(['Mix everything.'],DIP[:2]+['Parsley, for garnish'])==[DIP[:2]]
    for step in ('Stir until all ingredients are combined.','Add enough water to cover ingredients.','Gather all ingredients.','For the sauce: whisk all ingredients.','Combine all the ingredients for the topping.'):
        assert len(vn([step],DIP)[0])<2,(step,vn([step],DIP))
    g=vn(['Whisk the sour cream and dip mix.','Add the spinach.','Mix all the ingredients.'],DIP); assert g[2]==[],g    # only what is already in the bowl
    g=vn(['Combine the sour cream and dip mix. Mix all the ingredients.'],DIP); assert g[0]==DIP[:2],g                    # a step that lists its own foods
    g=vn(['Mix all ingredients.'],['For the dip:']+DIP+['For the topping:','1 cup cheese']); assert g[0]==[],g             # sections: never guessed
    g=vn(['Pat the chicken thighs dry.','Put all the ingredients in the dish.'],['6 chicken thighs']+DIP); assert g==[['6 chicken thighs'],DIP],g   # meat: first step only
    assert p.evaluate('m=>saved(m)',m(['Mix all ingredients.'],DIP))==[DIP[:1]]                                           # links she saved win
    assert vn(['Mix all ingredients.'],[])==[[]]
    assert not errors,errors; print('PASS',name,'v1149'); c.close()
if __name__=='__main__':
    with sync_playwright() as pw:
        b=pw.chromium.launch(args=['--no-sandbox'])
        for n in ('index.html','meal-rotation-test.html'): run(b,n)
        b.close()
