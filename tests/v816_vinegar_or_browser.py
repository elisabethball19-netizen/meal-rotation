"""v816 (O20 miss): 'X vinegar or Y vinegar' lines are found by a step that just says vinegar (sections pick which line)."""
import sys; sys.path.insert(0,'tests'); sys.argv=['x','none']
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
JS="""()=>vn({id:9999,name:'T',ingredients:['Marinade:','1 lb chicken','⅓ cup cane vinegar or white vinegar','Basting sauce:','½ cup cane vinegar or white vinegar','4 cloves garlic','1 tbsp salt'],instructions:['Combine the chicken, vinegar and garlic in a bowl to marinate.','Whisk the vinegar with salt for the basting sauce.','Grill the chicken.']})"""
sb.fixture.HOOK+="window.vn=m=>{const it=recipeAssociationItems(m),r=recipeIngredientMatches(m),name=new Map(it.ingredients.map(i=>[i.token,i.text]));return it.steps.map(s=>(r.get(s.token)||[]).map(t=>name.get(t)))};"
with sync_playwright() as pw:
    b=pw.chromium.launch()
    for n in ('index.html','meal-rotation-test.html'):
        c,p,e,_=sb.open_page(b,n); got=p.evaluate(JS); assert '⅓ cup cane vinegar or white vinegar' in got[0] and '½ cup cane vinegar or white vinegar' in got[1] and not e,(got,e); print('PASS',n); c.close()
