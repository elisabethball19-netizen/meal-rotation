"""v852 (O20 checker on her backups): a step names the food without the words in front ('old-fashioned oats' -> 'the oats');
'large, unsweetened coconut flakes' is coconut flakes; 'Worcestershire' is 'the Worcestershire sauce'; meat with words in front
('boneless skinless chicken thighs') still links only to its first step; 'a slice of lime' is not the 'lime juice';
notes in brackets ('(6 ounces each)') never name the food; 'roasted chicken' bouillon does not take 'the chicken'.
Synthetic recipes (no saved data). Run: python3 tests/v852_linker_tails_browser.py"""
import sys; from pathlib import Path; sys.path.insert(0,str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
sb.fixture.HOOK += r'''window.vn=m=>{const it=recipeAssociationItems(m),r=recipeIngredientMatches(m),name=new Map(it.ingredients.map(i=>[i.token,i.text]));return it.steps.map(s=>(r.get(s.token)||[]).map(t=>name.get(t)))};'''
OATS={'id':9201,'name':'Oats','ingredients':['1 cup old-fashioned rolled oats','¼ cup slivered almonds','1/3 cup large, unsweetened coconut flakes','1 tbsp Worcestershire','1 slice of lime'],
 'instructions':['Toast the oats and almonds.','Stir in the coconut flakes.','Add the Worcestershire sauce.','Squeeze in the lime juice.']}
MEAT={'id':9202,'name':'Thighs','ingredients':['4 medium-sized boneless skinless chicken thighs','½ tsp Better Than Bouillon roasted chicken','1 cup water'],
 'instructions':['Pat the chicken thighs dry.','Whisk the bouillon with the water.','Pour over the chicken thighs and bake.']}
NOTES={'id':9203,'name':'Salmon','ingredients':['4 salmon fillets (approx 6oz each)','5 ounces baby spinach','1 cup brown rice (I used long-grain)'],
 'instructions':['Season the salmon fillets.','Cook the rice.','Wilt 5 ounces spinach.']}
def run(b,name):
    c,p,errors,_=sb.open_page(b,name)
    g=p.evaluate('m=>vn(m)',OATS)
    assert '1 cup old-fashioned rolled oats' in g[0] and '¼ cup slivered almonds' in g[0],g
    assert '1/3 cup large, unsweetened coconut flakes' in g[1],g
    assert '1 tbsp Worcestershire' in g[2],g
    assert '1 slice of lime' not in g[3],g
    g=p.evaluate('m=>vn(m)',MEAT)
    assert '4 medium-sized boneless skinless chicken thighs' in g[0],g
    assert '4 medium-sized boneless skinless chicken thighs' not in g[2],g  # meat: first mention only
    assert '½ tsp Better Than Bouillon roasted chicken' not in g[0]+g[2],g
    g=p.evaluate('m=>vn(m)',NOTES)
    assert g[0]==['4 salmon fillets (approx 6oz each)'] and g[1]==['1 cup brown rice (I used long-grain)'],g
    assert '4 salmon fillets (approx 6oz each)' not in g[2],g  # '5 ounces' is not the salmon
    assert not errors,errors; print('PASS',name,'v852'); c.close()
with sync_playwright() as pw:
    b=pw.chromium.launch(args=['--no-sandbox'])
    for n in ('index.html','meal-rotation-test.html'): run(b,n)
    b.close()
