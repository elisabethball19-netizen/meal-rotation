"""v945 A recipe keeps its saved spice mix when it joins or leaves a second group, and when it is merged; Spice mixes to save
rows have the box and x level with the first line of the name; the merge icon is no taller than the Ask AI one.
Run: python3 tests/v945_mix_link_browser.py"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import tidy_recipes_browser as tidy  # noqa: E402  (adds the tidyT hook)

sb = tidy.sb
sb.fixture.HOOK += r'''window.mixT={
 save:n=>saveSpiceMixes(spiceMixFindings().found.filter(c=>c.meal.name===n).map(cand=>({cand,name:cand.name}))),
 found:()=>spiceMixFindings().found.map(c=>c.meal.name),
 mixes:n=>spiceMixesFor(meals.find(m=>m.name===n)).map(m=>m.name),
 key:n=>meals.find(m=>m.name===n&&m.spiceMix).spiceMix,
 link:n=>{const m=meals.find(x=>x.name===n),g='linked-'+m.id+'-1700000000000';m.linkGroup=g;meals.push({...m,id:id++,cat:cats.find(c=>c!==m.cat)});persist()},
 unlink:n=>{const [a,...b]=meals.filter(x=>x.name===n);meals=meals.filter(x=>!b.includes(x));a.linkGroup='';persist()},
 stale:()=>{const m=meals.find(x=>x.name==='Taco Bowl');meals.find(x=>x.spiceMix&&x.name==='Taco Bowl Mix').spiceMix.source='recipe:'+m.id;spiceMixRelink()},
 merge:(a,b)=>mergeRecipesAsVersions(meals.find(m=>m.name===a).id,meals.find(m=>m.name===b).id),
 removeGroup:c=>removeMealCategoryMutation(c,'delete'),cat:(n,i)=>meals.filter(m=>m.name===n)[i].cat
};'''
SPICE = ['2 tsp chili powder', '1 tsp ground cumin', '1 tsp garlic powder', '1 tsp smoked paprika']
STEP = [{'type': 'step', 'text': 'Mix the chili powder, cumin, garlic powder and smoked paprika. Rub on the meat and cook.'}]


def run(browser, name):
    c, p, errors, prefix = sb.open_page(browser, name)
    add = lambda n, ing: p.evaluate('o=>tidyT.add(o)', {'name': n, 'ingredients': ing + SPICE, 'instructions': STEP})
    ev = p.evaluate
    add('Taco Bowl', ['1 lb beef']); assert 'Taco Bowl' in ev('mixT.found()')
    ev("mixT.save('Taco Bowl')"); assert ev("mixT.mixes('Taco Bowl')") == ['Taco Bowl Mix'] and 'Taco Bowl' not in ev('mixT.found()')
    # in a second group, and back in one
    ev("mixT.link('Taco Bowl')"); assert ev("mixT.mixes('Taco Bowl')") == ['Taco Bowl Mix'] and 'Taco Bowl' not in ev('mixT.found()')
    assert ev("mixT.key('Taco Bowl Mix')")['source'].startswith('shared:')
    ev('mixT.stale()'); assert ev("mixT.mixes('Taco Bowl')") == ['Taco Bowl Mix'], 'a mix already cut loose is linked again at start'
    ev("mixT.unlink('Taco Bowl')"); assert ev("mixT.mixes('Taco Bowl')") == ['Taco Bowl Mix'] and ev("mixT.key('Taco Bowl Mix')")['source'].startswith('recipe:')
    # removing the first group: the copy that is left has another id and still keeps the mix
    ev("mixT.link('Taco Bowl')"); ev("mixT.removeGroup(mixT.cat('Taco Bowl',0))")
    assert ev("tidyT.count('Taco Bowl')") == 1 and ev("mixT.mixes('Taco Bowl')") == ['Taco Bowl Mix'], ev("mixT.key('Taco Bowl Mix')")
    # merging into a recipe with the same spices keeps the mix; Undo restores
    add('Taco Bowls Deluxe', ['2 lb beef']); before = ev("mixT.key('Taco Bowl Mix')")
    ev("mixT.merge('Taco Bowl','Taco Bowls Deluxe')")
    assert ev("mixT.mixes('Taco Bowls Deluxe')") == ['Taco Bowl Mix'] and 'Taco Bowls Deluxe' not in ev('mixT.found()')
    ev('hwi.undo()'); assert ev("tidyT.count('Taco Bowl')") == 1 and ev("mixT.key('Taco Bowl Mix')") == before
    # merging into a recipe with other spices does not claim the mix
    ev('o=>tidyT.add(o)', {'name': 'Taco Bowl Plain', 'ingredients': ['1 lb beef', '1 lime'], 'instructions': [{'type': 'step', 'text': 'Cook.'}]})
    ev("mixT.merge('Taco Bowl','Taco Bowl Plain')"); assert ev("mixT.mixes('Taco Bowl Plain')") == []
    ev('hwi.undo()')
    # looks
    add('Smoky Chicken Thighs with a Very Long Name That Wraps', ['1 lb chicken', '1 tsp dried oregano', '1 tsp ground coriander', '1 tsp turmeric'])
    ev('tidyT.groups()'); p.wait_for_timeout(300)
    p.get_by_label('More options for Meal Groups').first.click(); p.wait_for_timeout(200)
    p.get_by_role('button', name='Tidy up recipes').click(); p.wait_for_timeout(300)
    p.locator('.tidy-job[data-job=mixes]').click(); p.wait_for_timeout(300)
    off = ev("""()=>[...document.querySelectorAll('.spice-mix-card')].map(c=>{const g=document.createRange();g.selectNodeContents(c.querySelector('.spice-mix-from'));const l=g.getClientRects()[0],y=l.top+l.height/2;return ['input','.spice-mix-not svg'].map(s=>{const r=c.querySelector(s).getBoundingClientRect();return Math.abs(r.top+r.height/2-y)})}).flat()""")
    assert off and max(off) < 1.5, off
    p.go_back(); p.wait_for_timeout(300); p.locator('.tidy-job[data-job=dups]').click(); p.wait_for_timeout(300)
    h = lambda s: p.locator(s).first.evaluate('e=>{const b=e.getBBox(),r=e.getBoundingClientRect();return b.height*r.height/24}')
    assert h('.tidy-merge svg') <= h('.tidy-compare svg') + 1, (h('.tidy-merge svg'), h('.tidy-compare svg'))
    assert not errors, errors
    c.close()


if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for f in ('index.html', 'meal-rotation-test.html'):
            run(b, f); print('PASS', f)
        b.close()
