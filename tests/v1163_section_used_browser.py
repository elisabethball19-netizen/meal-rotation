"""v1163 (S414): 'Add the ground paste to the oil' links the section 'SPICE PASTE' when no step makes it; a section another step makes is not repeated,
and 'tomato paste' or 'soy sauce' is never the section. Synthetic recipes (no saved data). Both app files. Run: python3 tests/v1163_section_used_browser.py"""
import sys; from pathlib import Path; sys.path.insert(0,str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
sb.fixture.HOOK += r'''window.vn=m=>{const it=recipeAssociationItems(m),r=recipeIngredientMatches(m),name=new Map(it.ingredients.map(i=>[i.token,i.text]));return it.steps.map(s=>(r.get(s.token)||[]).map(t=>name.get(t)))};
window.saved=m=>{const it=recipeAssociationItems(m);return vn({...m,ingredientStepLinks:[{step:it.steps[0].token,ingredients:[]}]})};'''
PASTE=['1 -2 Shallots (⅓ C chopped)','2 Cloves Garlic','½ Inch Ginger (or ½ tbsp paste)','¼ Tsp Red chili powder (To taste)','½ Tsp Turmeric Powder','½ Tsp Coriander Powder']
TOP=['½ lb Rice Noodles','6 C Chicken Stock','2 Tbsp Vegetable oil']
THUKPA=TOP+['SPICE PASTE']+PASTE+['SERVE WITH...','Scallions']
S1='Heat the oil. Add the ground paste to the oil and let it cook for a few minutes. Stir often to prevent the mix from sticking to the pan and browning.'
S2='When the paste turns deep red and the oil seems to separate add the chicken stock and bring to boil.'
def run(b,name):
    c,p,errors,_=sb.open_page(b,name); vn=lambda i,*s:[sorted(x) for x in p.evaluate('m=>vn(m)',{'id':9501,'name':'x','ingredients':i,'instructions':list(s)})]
    g=vn(THUKPA,S1,S2); assert g[0]==sorted(PASTE+TOP[2:]) and not set(g[1])&set(PASTE),g      # her recipe; only the first step that uses it
    g=vn(THUKPA,'Blend the shallots, garlic, ginger, chili powder, turmeric and coriander.',S1); assert g[1]==TOP[2:],g   # a step makes it: not repeated
    for text,hit in [('Fry the paste.',1),('Stir in the spice paste.',1),('Add all of the paste.',1),('Add the tomato paste.',0),('Add the curry paste.',0),('Cook the noodles.',0)]:
        g=vn(THUKPA,text)[0]; assert set(PASTE)<=set(g) if hit else not set(PASTE)&set(g),(text,g)
    two=['For the pan sauce:','1 cup water','2 tsp sugar','For the dipping sauce:','1 tbsp vinegar','1 tsp chili flakes']
    assert vn(two,'Pour the sauce over.')==[[]]                                               # two sauces: 'the sauce' is not guessed
    assert vn(two,'Drizzle with dipping sauce.')==[sorted(two[4:])]
    g=vn(two,'Add the soy sauce.'); assert g==[[]],g
    g=vn(THUKPA,S1,'Add the remaining ingredients.'); assert not set(g[1])&set(PASTE),g        # already used, so not 'remaining'
    g=p.evaluate('m=>saved(m)',{'id':9501,'name':'x','ingredients':THUKPA,'instructions':[S1,S2]}); assert g[0]==[] and not set(g[1])&set(PASTE),g   # links she saved win
    assert not errors,errors; print('PASS',name,'v1163'); c.close()
if __name__=='__main__':
    with sync_playwright() as pw:
        b=pw.chromium.launch(args=['--no-sandbox'])
        for n in ('index.html','meal-rotation-test.html'): run(b,n)
        b.close()
