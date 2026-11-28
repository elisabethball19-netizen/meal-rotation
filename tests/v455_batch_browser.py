"""v455: single-column group icons hidden until open, bacon/sausage defrost (not ham), step-panel grouping of multi-step ingredients.
Run: python3 tests/v455_batch_browser.py"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import recipe_sync_matching_browser as rs  # noqa: E402  (adds sync6 hook)
sb = rs.sb
rs.sb.fixture.HOOK += "window.v455={link:()=>{const m=meals.find(m=>m.id===2),it=recipeAssociationItems(m),t=i=>it.ingredients[i].token;m.ingredientStepLinks=[{step:it.steps[0].token,ingredients:[t(0)]},{step:it.steps[1].token,ingredients:[t(0),t(1),t(4)]},{step:it.steps[2].token,ingredients:[t(2),t(3)]}]},meats:ing=>{const m=meals.find(m=>m.id===2);m.ingredients=ing;m.makeAheadTasks=[];return automaticPrepSources(m).meats.length},order:()=>[...recipeViewer.content.querySelectorAll('.recipe-viewer-ingredients>li')].map((k,i)=>[+k.style.order||i,k.textContent]).sort((a,b)=>a[0]-b[0]).map(x=>x[1])};"
ING = ['4 slices bacon, chopped', '1 lb green beans', '1 shallot, minced', '2 cloves garlic', 'salt and pepper']
STEPS = ['Cook the bacon until crisp.', 'Add the green beans, bacon, and salt and pepper to the pan.', 'Stir in the shallot and garlic.']


def run(browser, name):
    c, p, errors, prefix = sb.open_page(browser, name)
    for line, want in [('4 slices bacon', 1), ('1 lb Italian sausage', 1), ('1 cup diced ham', 0), ('2 tbsp bacon grease', 0),
                       ('1/4 cup bacon bits', 0), ('1 lb smoked sausage', 0)]:
        got = p.evaluate('l=>v455.meats([l])', line)
        assert got == want, (line, got)
    p.evaluate('([i,s])=>sync6.fixture(i,s)', [ING, STEPS])
    p.evaluate('v455.link()')
    p.evaluate('sync6.open()')
    p.wait_for_timeout(400)
    p.evaluate('sync6.pin(1)')
    p.wait_for_timeout(300)
    o = p.evaluate('v455.order()')
    assert [x.split()[-1] for x in o[:3]] == ['chopped', 'beans', 'pepper'], o
    assert 'shallot' in o[3] and 'garlic' in o[4], o
    p.evaluate('sync6.pin(2)')
    p.wait_for_timeout(300)
    o = p.evaluate('v455.order()')
    assert 'shallot' in o[0] and 'garlic' in o[1], o
    assert not errors, errors
    c.close()
    print('PASS', name, 'v455 defrost + step grouping', flush=True)


if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
        for n in ['index.html', 'meal-rotation-test.html']:
            run(b, n)
        b.close()
