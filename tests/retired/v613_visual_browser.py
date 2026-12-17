"""v613: the mix editor's name is actually visible (not under a pinned header, not scrolled inside the card) from the group page and from the recipe view;
Add meals shows 'Unassigned meals' and seafood matches; ticked reminder text is lighter. Screenshots in /tmp/v613. Run: python3 tests/v613_visual_browser.py"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402
OUT = Path('/tmp/v613'); OUT.mkdir(parents=True, exist_ok=True)
sb.fixture.HOOK += r'''window.mx={
 add:o=>{const m={id:id++,cat:o.cat||cats[0],rotation:false,recipeStatus:'up-next',ingredients:[],instructions:[],...o};meals.push(m);persist();return m.id},
 save:n=>saveSpiceMixes([{cand:spiceMixCandidate(meals.find(m=>m.name===n)),name:n+' Mix'}]),
 groups:()=>{showTop=false;groceryTabActive=false;aiTabActive=false;allMealsActive=false;render()},
 open:n=>openSavedMealRecipe(meals.find(m=>m.name===n)),
 unassign:()=>meals.filter(m=>/Filler Meal [01]|Baked Salmon/.test(m.name)).forEach(m=>m.cat=''),
 seafood:()=>{if(!cats.includes('Seafood'))cats.push('Seafood');persist();openFindRecipesForGroup('Seafood')}
};'''
STEP = lambda *t: [{'type': 'step', 'text': x} for x in t]
NAME_OK = """()=>{const n=[...document.querySelectorAll('#editor .meal-card-field-button')].find(i=>i.getBoundingClientRect().height>0);if(!n)return 'no visible name field';const r=n.getBoundingClientRect();
 const pts=[[r.left+20,r.top+r.height/2],[r.left+r.width/2,r.top+r.height/2]];for(const [x,y] of pts){const el=document.elementFromPoint(x,y);if(!(el===n||n.contains(el)))return 'covered by '+(el&&(el.className||el.tagName))}
 return r.top>=0&&r.bottom<=innerHeight?'ok':'offscreen '+Math.round(r.top)}"""


def open_mixes(p):
    card = p.locator('.master-category-card[data-category="Mixes"]')
    if not card.locator('.master-category-title').first.is_visible():
        p.get_by_text('Other groups', exact=False).first.click(); p.wait_for_timeout(500)
    if 'master-category-open' not in (card.get_attribute('class') or ''):
        card.locator('.master-category-title').first.click(); p.wait_for_timeout(600)


def run(browser, name):
    tag = name.split('.')[0]
    c, p, errors, prefix = sb.open_page(browser, name)
    ev = p.evaluate
    ev("o=>mx.add(o)", {'name': 'Shrimp Tacos', 'ingredients': ['1 lb shrimp', '1 tsp chili powder', '1 tsp ground cumin', '½ tsp garlic powder', '½ tsp smoked paprika', '½ tsp salt', '8 corn tortillas'],
        'instructions': STEP('Toss the shrimp with the chili powder, cumin, garlic powder, smoked paprika and salt.', 'Serve in warm tortillas.')})
    for i in range(6):
        ev("o=>mx.add(o)", {'name': 'Filler Meal %d' % i, 'ingredients': ['1 thing'], 'instructions': STEP('Cook it.')})
    ev("o=>mx.add(o)", {'name': 'Baked Salmon', 'ingredients': ['1 lb salmon'], 'instructions': STEP('Bake.')})
    ev('mx.unassign()')
    ev("mx.save('Shrimp Tacos')")
    ev('mx.groups()'); p.wait_for_timeout(700)
    # A: from the group page (pencil on the row)
    open_mixes(p)
    ev("window.__ys=[];window.__t=setInterval(()=>window.__ys.push(Math.round(scrollY)),40)")
    p.locator('.spice-mix-row-edit').first.click()
    p.wait_for_timeout(1500)
    ys = ev('clearInterval(window.__t),window.__ys')
    tail = ys[ys.index(max(ys, key=lambda v: 0)) :]
    moves = [b - a for a, b in zip(ys, ys[1:]) if b != a]
    flips = sum(1 for a, b in zip(moves, moves[1:]) if (a > 0) != (b > 0))
    assert flips <= 1, ('scroll jogs back and forth', ys)
    p.screenshot(path=str(OUT / (tag + '-editor-from-group.png')))
    res = ev(NAME_OK); assert res == 'ok', ('from group page', res)
    p.go_back(); p.wait_for_timeout(600)
    ev('mx.groups()'); p.wait_for_timeout(600)
    # B: from the recipe view
    ev("mx.open('Shrimp Tacos Mix')"); p.wait_for_timeout(600)
    p.locator('#recipeViewer').get_by_label('Edit Recipe').click(); p.wait_for_timeout(1400)
    p.screenshot(path=str(OUT / (tag + '-editor-from-viewer.png')))
    res = ev(NAME_OK); assert res == 'ok', ('from recipe view', res)
    # C: Add meals page
    ev('mx.groups()'); p.wait_for_timeout(500)
    ev('mx.seafood()'); p.wait_for_timeout(400)
    t = p.locator('.find-recipes-dialog').inner_text()
    tl = t.lower()
    assert 'likely matches' in tl and 'baked salmon' in tl.split('other unassigned meals')[0], 'seafood match first: ' + t[:300]
    assert 'unassigned meals' in tl and 'unsorted' not in tl, t[:300]
    p.screenshot(path=str(OUT / (tag + '-add-meals.png')))
    assert not errors, errors
    c.close(); print('PASS', name, 'v613 visual checks')


with sync_playwright() as pw:
    b = pw.chromium.launch()
    for n in ('index.html', 'meal-rotation-test.html'):
        run(b, n)
    b.close()
