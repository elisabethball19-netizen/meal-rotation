"""v1167 (S418): a step that only mentions a food ('when the oil seems to separate', 'you may have to add extra stock') does not link it again after the step that used it;
'the veggies' links the vegetables no step names. Synthetic recipes (no saved data). Both app files. Run: python3 tests/v1167_only_mentioned_browser.py"""
import sys; from pathlib import Path; sys.path.insert(0,str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
sb.fixture.HOOK += r'''window.vn=m=>{const it=recipeAssociationItems(m),r=recipeIngredientMatches(m),name=new Map(it.ingredients.map(i=>[i.token,i.text]));return it.steps.map(s=>(r.get(s.token)||[]).map(t=>name.get(t)))};'''
OIL='2 Tbsp Vegetable oil';STOCK='6 C Chicken Stock';THIGH='5 Chicken thighs skinless bone in, about ¾ lb';NOODLE='½ lb Rice Noodles'
VEG=['1 Carrot (cut into thin strips)','½ Bell Pepper (thinly sliced)','1 C Baby Spinach / baby bok choy (notes)'];PASTE=['1 -2 Shallots (⅓ C chopped)','2 Cloves Garlic','½ Tsp Turmeric Powder','1 medium tomato (or ½ cup crushed tomatoes)']
THUKPA=[OIL,'Salt and Pepper (to taste)',STOCK,THIGH]+VEG+[NOODLE,'SPICE PASTE']+PASTE+['SERVE WITH...','Scallions']
STEPS=['Heat the oil. Add the ground paste to the oil and let it cook for a few minutes.',
 'When the paste turns deep red and the oil seems to separate add the chicken stock and chicken thighs and bring to boil. Reduce the heat to medium and let the chicken poach for 15 to 20 minutes.',
 'Take out the chicken things, shred it and slide back into the soup, along with the veggies and cook for 2 to 3 minutes (At this point you may have to add 1 to 2 cups extra cups of stock to the pot and bring back to boil.)',
 'Add the rice noodles and cook for another 2 to 3 minutes']
B='4 tbsp butter';BD='4 tbsp butter, divided';W='1 cup water';C='2 cups shredded cheddar cheese'
CASES=[(THUKPA,STEPS,[[OIL]+PASTE,[STOCK,THIGH],VEG,[NOODLE]]),
 ([B,W],['Once the butter has melted, pour in the water.'],[[B,W]]),                                   # the first mention still links
 ([B,W],['Heat the butter in a pan.','Once the butter has melted, pour in the water.'],[[B],[W]]),
 ([BD],['Heat half the butter.','Add the rest of the butter.'],[[BD],[BD]]),                           # a real later use stays
 ([C],['Stir in half the cheese.','Top with the cheese and bake until the cheese is melted.'],[[C],[C]]),
 ([C],['Top with the cheese.','Bake until the cheese is melted.'],[[C],[]]),
 ([W],['Pour in the water.','Add more water if needed.'],[[W],[]]),
 (['1 cup water, plus more as needed'],['Pour in the water.','Add more water if needed.'],[['1 cup water, plus more as needed']]*2),
 (['4–6 tbsp avocado oil'],['Heat the oil.','Fry in batches, adding more oil for each.'],[['4–6 tbsp avocado oil']]*2),
 (['210 g levain'],['Feed the levain.','Once the levain is bubbly, remove 105 grams.'],[['210 g levain']]*2),
 (['2 carrots','1 cup water'],['Pour in the water.','Serve alongside the vegetables.'],[['1 cup water'],[]]),
 (['2 carrots','1 tbsp tomato paste','2 cups vegetable broth'],['Pour in the vegetable broth.','Add the vegetables.'],[['2 cups vegetable broth'],['2 carrots']]),
 (['2 carrots','1 zucchini'],['Slice the carrots.','Add all the vegetables.'],[['2 carrots'],['1 zucchini']])]
def run(b,name):
    c,p,errors,_=sb.open_page(b,name); bad=[]
    for ings,steps,want in CASES:
        g=p.evaluate('m=>vn(m)',{'id':9701,'name':'x','ingredients':ings,'instructions':steps})
        if [sorted(x) for x in g]!=[sorted(x) for x in want]: bad.append((steps,g,want))
    assert not bad,bad; assert not errors,errors; print('PASS',name,'v1167'); c.close()
if __name__=='__main__':
    with sync_playwright() as pw:
        b=pw.chromium.launch(args=['--no-sandbox'])
        for n in ('index.html','meal-rotation-test.html'): run(b,n)
        b.close()
