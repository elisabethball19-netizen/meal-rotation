"""v1188 (S435): a step may leave out a word inside a name ('hot chili oil' = 'Hot chili pepper oil'), and an ingredient linked nowhere goes to the first step that names it
by a word no other ingredient has ('the vanilla' = 'pure vanilla extract'). Amounts such as '1 and ¾ cups' no longer hide the name.
Synthetic recipes (no saved data). Both app files. Run: python3 tests/v1188_loose_names_browser.py"""
import sys; from pathlib import Path; sys.path.insert(0,str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
sb.fixture.HOOK += r'''window.vn=m=>{const it=recipeAssociationItems(m),r=recipeIngredientMatches(m),name=new Map(it.ingredients.map(i=>[i.token,i.text]));return it.steps.map(s=>(r.get(s.token)||[]).map(t=>name.get(t)))};'''
SERVE=['Chopped coriander Leaves','Scallions','Lemon wedges/slices','Hot chili pepper oil']
CAKE=['1 and ¾ cups (220g) all-purpose flour','2 teaspoons pure vanilla extract','½ cup granulated sugar','½ cup soft butter','2 large eggs (lightly beaten)']
CASES=[(['Sprinkle chopped cilantro and green onions on top, serve with slices of lemon and hot chili oil'],['¼ Tsp Red chili powder','2 Tbsp Vegetable oil','SERVE WITH...']+SERVE,[SERVE]),
 (['Add the hot chili oil.'],['1 tsp hot chili oil','Hot chili pepper oil'],[['1 tsp hot chili oil']]),
 (['Stir in the rice vinegar.'],['1 tbsp rice wine vinegar'],[['1 tbsp rice wine vinegar']]),
 (['Pour over the sweet sauce.'],['2 tbsp sweet chili sauce'],[[]]),
 (['Cream butter and sugar.','Whisk in the eggs and vanilla.','Fold in the flour.','Spread the sugar mixture on top.'],CAKE,[[CAKE[2],CAKE[3]],[CAKE[1],CAKE[4]],[CAKE[0]],[]]),
 (['Stir in the cream cheese.','Stir in the cream.'],['1 cup heavy cream','8 oz cream cheese'],[['8 oz cream cheese'],['1 cup heavy cream']]),
 (['Top with sour cream.'],['1 cup heavy cream'],[[]]),
 (['Top with fresh parsley.'],['1 tsp dried parsley flakes'],[[]]),
 (['Mix in the dried parsley.'],['1 tsp dried parsley flakes'],[['1 tsp dried parsley flakes']]),
 (['Add the garlic.'],['1 tsp roasted garlic powder'],[[]]),
 (['Brown the beef cubes.'],['6 beef bouillon cubes'],[[]]),
 (['Shred the beef.'],['1 cup beef stock'],[[]]),
 (['Serve it with the green sauce.'],['1 lb pork','For the green sauce:','1 cup basil leaves'],[[]]),
 (['Make it saltier than you want.'],['1 tbsp Better Than Broth chicken base'],[[]])]
def run(b,name):
    c,p,errors,_=sb.open_page(b,name); bad=[]
    for steps,ings,want in CASES:
        g=p.evaluate('m=>vn(m)',{'id':9601,'name':'x','ingredients':ings,'instructions':steps})
        if [sorted(x) for x in g]!=[sorted(x) for x in want]: bad.append((steps,g,want))
    assert not bad,bad; assert not errors,errors; print('PASS',name,'v1188'); c.close()
if __name__=='__main__':
    with sync_playwright() as pw:
        b=pw.chromium.launch(args=['--no-sandbox'])
        for n in ('index.html','meal-rotation-test.html'): run(b,n)
        b.close()
