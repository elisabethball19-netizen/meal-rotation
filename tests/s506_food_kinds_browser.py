"""S506: a step's general word links the food of that kind: 'Pat the fish dry' = '1½ lb tilapia or cod fillets', 'the pasta' = the linguine, 'the cheese', 'nuts', 'herbs'...
Only an ingredient no step names, at the first step that uses the word; fish sauce, pasta water or a saved step never change. Synthetic recipes (no saved data). Both app files.
Run: python3 tests/s506_food_kinds_browser.py"""
import sys; from pathlib import Path; sys.path.insert(0,str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
sb.fixture.HOOK += r'''window.vn=m=>{const it=recipeAssociationItems(m);if(m.saved)m.ingredientStepLinks=m.saved.map(([s,i])=>({step:it.steps[s].token,ingredients:i.map(k=>it.ingredients[k].token)}));const r=recipeIngredientMatches(m),name=new Map(it.ingredients.map(i=>[i.token,i.text]));return it.steps.map(s=>(r.get(s.token)||[]).map(t=>name.get(t)))};'''
FISH='1½ lb tilapia or cod fillets';OIL='1 tbsp olive oil, for the pan';NUOC='2 tbsp fish sauce';LING='12 oz linguine';CHED='2 cups shredded cheddar';MOZZ='8 oz mozzarella, torn'
CASES=[([FISH,OIL],['Pat the fish very dry. Coat with 1½ tbsp olive oil, then rub the seasoning mixture over all sides.','Heat 1 tbsp olive oil in a large skillet. Cook the fish 3–4 minutes per side.'],None),
 ([FISH],['Season the fillets.'],[[FISH]]),
 (['1 lb salmon'],['Pat the fish dry.','Grill the salmon.'],[['1 lb salmon'],['1 lb salmon']]),                      # used before it is named
 ([FISH],['Season the tilapia.','Flip the fish.'],[[FISH],[]]),                                                     # already linked
 (['2 chicken fillets',NUOC],['Stir in the fish sauce.','Add the fish.'],[[NUOC],[]]),                               # fish sauce is not fish
 ([FISH,NUOC],['Stir in the fish sauce.','Add the fish.'],[[NUOC],[FISH]]),
 ([FISH],['Warm the fish stock and use a fish spatula.','Eat fish tacos.'],[[],[]]),
 (['1 lb mussels','1 lb large shrimp'],['Add the seafood.'],[['1 lb mussels','1 lb large shrimp']]),
 ([LING],['Save a cup of pasta water.','Drain the pasta.'],[[],[LING]]),
 ([CHED,MOZZ],['Top with the cheese.'],[[CHED,MOZZ]]),
 ([CHED,MOZZ],['Add the mozzarella.','Top with the cheese.'],[[MOZZ],[CHED]]),
 ([CHED],['Bake until the cheese melts.'],[[]]),
 ([CHED],['Spread the cream cheese and the cheese sauce.'],[[]]),
 (['8 oz cream cheese'],['Top with the cheese.'],None),
 (['½ cup chopped walnuts','2 tbsp peanut butter'],['Stir in nuts.'],[['½ cup chopped walnuts']]),
 (['1 tsp dried basil','¼ cup fresh mint'],['Top with herbs.'],[['¼ cup fresh mint']]),
 (['1 cup almond milk'],['Whisk the eggs and milk.'],[['1 cup almond milk']]),
 (['1 cup almond milk','1 cup buttermilk'],['Stir the milk mixture.'],[[]]),
 (['1 lb Italian sausage','1 cup beef broth'],['Brown the meat.'],[['1 lb Italian sausage']])]
def run(b,name):
    c,p,errors,_=sb.open_page(b,name); bad=[]
    for ings,steps,want in CASES:
        g=p.evaluate('m=>vn(m)',{'id':9601,'name':'x','ingredients':ings,'instructions':steps})
        if want is None:
            if ings[0]==FISH and not (FISH in g[0] and OIL in g[0] and g[1]==[OIL]): bad.append((steps,g))
        elif [sorted(x) for x in g]!=[sorted(x) for x in want]: bad.append((steps,g,want))
    # saved links stay: step 1 saved as the oil only, step 2 saved with nothing
    for saved,want in (([[0,[1]],[1,[]]],[[OIL],[]]),([[0,[]]],[[],[FISH]])):
        g=p.evaluate('m=>vn(m)',{'id':9601,'name':'x','ingredients':[FISH,OIL],'instructions':['Pat the fish dry.','Cook the fish.'],'saved':saved})
        if g!=want: bad.append(('saved',saved,g,want))
    assert not bad,bad; assert not errors,errors; print('PASS',name,'S506'); c.close()
if __name__=='__main__':
    with sync_playwright() as pw:
        b=pw.chromium.launch(args=['--no-sandbox'])
        for n in ('index.html','meal-rotation-test.html'): run(b,n)
        b.close()
