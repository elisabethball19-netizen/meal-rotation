"""v836: O20 linker misses: 'chops' finds '4 bone-in pork chops'; 'the pork' finds 'boneless pork shoulder' (first mention only);
'the parsley' finds 'flat-leaf parsley' (dried herbs stay with 'seasonings'); skewers link only to the first step that names them.
Synthetic recipes (no saved data). Run: python3 tests/v836_o20_linker_browser.py"""
import sys; from pathlib import Path; sys.path.insert(0,str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
sb.fixture.HOOK += r'''window.vn=m=>{const it=recipeAssociationItems(m),r=recipeIngredientMatches(m),name=new Map(it.ingredients.map(i=>[i.token,i.text]));return it.steps.map(s=>(r.get(s.token)||[]).map(t=>name.get(t)))};'''
CHOPS={'id':9101,'name':'Chops','ingredients':['2 bone-in pork chops, about 1 inch thick','1 tsp kosher salt','1 tsp garlic powder','For the sauce:','½ cup flat-leaf parsley, finely chopped','2 tbsp red wine vinegar'],
 'instructions':['Pat the chops dry and rub them with the salt and garlic powder.','Stir the parsley with the vinegar.','Grill the chops for 4 minutes per side.','Rest the chops, then spoon the sauce over.']}
SKEW={'id':9102,'name':'Skewers','ingredients':['1 lb boneless pork shoulder, cut into 1-inch cubes','2 tbsp lime juice','1 tsp ground cumin','6 skewers'],
 'instructions':['Whisk the lime juice and cumin. Add the pork and toss to coat.','Soak the skewers. Thread the pork onto the skewers.','Grill the skewers for 8 minutes.','Rest the skewers for 5 minutes.']}
DRIED={'id':9103,'name':'Soup','ingredients':['1 lb chicken thighs','½ teaspoon EACH: dried parsley, oregano, thyme','4 cups chicken broth'],
 'instructions':['Add the seasonings, chicken and chicken broth.','Simmer for 20 minutes.','Garnish with parsley and serve.']}
def run(b,name):
    c,p,errors,_=sb.open_page(b,name)
    g=p.evaluate('m=>vn(m)',CHOPS)
    assert '2 bone-in pork chops, about 1 inch thick' in g[0] and '½ cup flat-leaf parsley, finely chopped' in g[1],g
    assert not any('pork chops' in x for x in g[2]+g[3]),g  # meat: first mention only
    g=p.evaluate('m=>vn(m)',SKEW)
    assert '1 lb boneless pork shoulder, cut into 1-inch cubes' in g[0] and g[1]==['6 skewers'] and g[2]==[] and g[3]==[],g
    g=p.evaluate('m=>vn(m)',DRIED)
    assert '½ teaspoon EACH: dried parsley, oregano, thyme' in g[0] and g[2]==[],g
    assert not errors,errors; print('PASS',name,'v836'); c.close()
with sync_playwright() as pw:
    b=pw.chromium.launch(args=['--no-sandbox'])
    for n in ('index.html','meal-rotation-test.html'): run(b,n)
    b.close()
