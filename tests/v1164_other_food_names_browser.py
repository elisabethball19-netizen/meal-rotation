"""v1164 (S415): a step may call a food by its other name: green onions = scallions, cilantro = coriander leaves (never coriander powder or seeds), chicken stock = chicken broth;
'slices of lemon' finds 'Lemon wedges/slices'. An ingredient line's own name always wins. Synthetic recipes (no saved data). Both app files.
Run: python3 tests/v1164_other_food_names_browser.py"""
import sys; from pathlib import Path; sys.path.insert(0,str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
sb.fixture.HOOK += r'''window.vn=m=>{const it=recipeAssociationItems(m),r=recipeIngredientMatches(m),name=new Map(it.ingredients.map(i=>[i.token,i.text]));return it.steps.map(s=>(r.get(s.token)||[]).map(t=>name.get(t)))};'''
LEAVES='Chopped coriander Leaves';SERVE=[LEAVES,'Scallions','Lemon wedges/slices']
THUKPA=['6 C Chicken Stock','1 Tbsp Lemon juice','SPICE PASTE','2 Cloves Garlic','½ Tsp Turmeric Powder','½ Tsp Coriander Powder','¼ Tsp Sichuan pepper corns (or black pepper and a pinch of coriander)','SERVE WITH...']+SERVE+['Hot chili pepper oil']
CASES=[('Sprinkle chopped cilantro and green onions on top, serve with slices of lemon.',THUKPA,SERVE),
 ('Add the lemon juice and adjust to taste.',THUKPA,['1 Tbsp Lemon juice']),
 ('Blend the garlic, turmeric and coriander.',THUKPA,THUKPA[3:6]),
 ('Pour in the chicken broth.',THUKPA,[THUKPA[0]]),
 ('Top with cilantro.',['1 tsp ground coriander','1 tsp coriander seeds'],[]),
 ('Toast the ground coriander.',['½ cup fresh cilantro'],[]),
 ('Toast the coriander seeds.',['½ cup fresh cilantro'],[]),
 ('Top with the coriander.',['½ cup fresh cilantro'],['½ cup fresh cilantro']),
 ('Top with the cilantro.',['1 bunch fresh coriander','1 tsp ground coriander'],['1 bunch fresh coriander']),
 ('Add the scallions.',['2 green onions, sliced','1 yellow onion'],['2 green onions, sliced']),
 ('Add the green onions.',['3 scallions','1 yellow onion'],['3 scallions']),
 ('Add the spring onions.',['3 scallions','2 green onions'],['3 scallions','2 green onions']),
 ('Add the scallions.',['3 scallions','2 green onions'],['3 scallions']),
 ('Whisk in the cornstarch.',['1 tbsp corn starch'],['1 tbsp corn starch']),
 ('Add the chickpeas and zucchini.',['1 can garbanzo beans','2 courgettes'],['1 can garbanzo beans','2 courgettes']),
 ('Pour in the heavy cream.',['1 cup heavy whipping cream'],['1 cup heavy whipping cream']),
 ('Dust with powdered sugar.',["½ cup confectioners' sugar"],["½ cup confectioners' sugar"]),
 ('Cook the prawns.',['1 lb large shrimp, peeled'],['1 lb large shrimp, peeled']),
 ('Blend the soy sauce and water.',['½ cup coconut aminos','¼ cup water'],['½ cup coconut aminos','¼ cup water']),   # v1166 (S417): her one substitute
 ('Add the soy sauce.',['3 tbsp coconut aminos (or soy sauce)'],['3 tbsp coconut aminos (or soy sauce)']),
 ('Add the soy sauce.',['1 tbsp coconut aminos','2 tbsp soy sauce'],['2 tbsp soy sauce']),
 ('Add the soy sauce.',['1 tbsp coconut aminos','2 tbsp low-sodium soy sauce'],['2 tbsp low-sodium soy sauce']),
 ('Add the fish sauce.',['1 tbsp coconut aminos'],[]),
 ('Pour in the beef broth.',['2 cups chicken stock'],[]),
 ('Bring a stockpot of water to a boil.',['2 cups chicken broth'],[])]
def run(b,name):
    c,p,errors,_=sb.open_page(b,name); bad=[]
    for step,ings,want in CASES:
        g=p.evaluate('m=>vn(m)',{'id':9601,'name':'x','ingredients':ings,'instructions':[step]})[0]
        if sorted(g)!=sorted(want): bad.append((step,g,want))
    assert not bad,bad; assert not errors,errors; print('PASS',name,'v1164'); c.close()
if __name__=='__main__':
    with sync_playwright() as pw:
        b=pw.chromium.launch(args=['--no-sandbox'])
        for n in ('index.html','meal-rotation-test.html'): run(b,n)
        b.close()
