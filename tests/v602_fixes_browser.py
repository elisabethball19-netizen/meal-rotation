"""v602: resume marker set at pause time; Reset to default order link; editor group picker puts picked groups first; hide icon in the grocery selector's Edit ingredient dialog.
Run: python3 tests/v602_fixes_browser.py
"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402

sb.fixture.HOOK += '''window.v6={
 store:()=>typeof testStorage!=='undefined'?testStorage:localStorage,
 setup:()=>{window.__chooser=0;autoIngredientSelectorOn=()=>true;openTopIngredientChooser=async function(){window.__chooser++};
  const m=meals.find(x=>x.cat&&x.rotation&&Array.isArray(x.ingredients)&&x.ingredients.length);window.__mid=String(m.id);
  const s=JSON.parse(v6.store().getItem('mealRotationSelectedIngredientsV1')||'{}');s[window.__mid]=[m.ingredients[0]];v6.store().setItem('mealRotationSelectedIngredientsV1',JSON.stringify(s));delete m.groceriesChosenCount;return m.name},
 pause:()=>{const m=meals.find(x=>String(x.id)===window.__mid);setRecipeStatus(m,'up-next');return m.groceriesChosenCount},
 addIngredient:()=>{const m=meals.find(x=>String(x.id)===window.__mid);m.ingredients=[...m.ingredients,'1 new thing']},
 resume:async()=>{window.__chooser=0;const m=meals.find(x=>String(x.id)===window.__mid);await confirmRegularsMove([m]);await new Promise(r=>setTimeout(r,200));return window.__chooser},
 saveOrder:()=>{writeMasterGroupOrder([...cats].reverse());showTop=false;masterCategoriesView=true;render()},
 reorder:()=>{beginGroupReorder('',false)},finish:ok=>finishGroupReorder(ok),
 savedOrder:()=>v6.store().getItem('mealRotationGroupDisplayOrderV1'),
 open:()=>{showTop=false;masterCategoriesView=true;render()},
 edit:()=>{const cat=meals.filter(x=>x.cat).slice(-1)[0].cat;addRecipeToGroup(cat);return cat}/* S102: only new recipes show Meal Groups */
};'''


def run(browser, name):
    c, p, errors, prefix = sb.open_page(browser, name)
    p.evaluate('v6.setup()')
    n = p.evaluate('v6.pause()'); assert n is not None and n >= 1, n
    p.evaluate('v6.addIngredient()')
    assert p.evaluate('v6.resume()') == 0, 'v668: the master grocery list chooses, no selector'
    c.close()
    c, p, errors, prefix = sb.open_page(browser, name)
    p.evaluate('v6.saveOrder()'); p.wait_for_timeout(300)
    assert p.evaluate('v6.savedOrder()') is not None
    p.evaluate('v6.reorder()'); p.wait_for_timeout(400)
    link = p.locator('.group-reorder-reset'); assert link.count() == 1 and link.inner_text() == 'Reset to default order'
    link.click(); p.wait_for_timeout(300)
    assert p.locator('.group-reorder-reset').count() == 0, 'link hides after reset'
    assert p.evaluate('v6.savedOrder()') is not None, 'nothing saved until Done'
    p.evaluate('v6.finish(true)'); p.wait_for_timeout(400)
    assert p.evaluate('v6.savedOrder()') is None, 'Done clears the saved order'
    # cancel keeps it
    p.evaluate('v6.saveOrder()'); p.evaluate('v6.reorder()'); p.wait_for_timeout(300)
    p.locator('.group-reorder-reset').click(); p.wait_for_timeout(200)
    p.evaluate('v6.finish(false)'); p.wait_for_timeout(300)
    assert p.evaluate('v6.savedOrder()') is not None, 'Cancel keeps the saved order'
    assert not errors, errors
    c.close()
    c, p, errors, prefix = sb.open_page(browser, name)
    cat = p.evaluate('v6.edit()'); p.wait_for_timeout(700)
    p.locator('.meal-group-picker-button').first.click(); p.wait_for_timeout(400)
    first = p.locator('.meal-group-picker-options label').first.inner_text().strip()
    assert first == cat, (first, cat)
    c.close()
    print('PASS', name, 'v602 pause marker, reset-order link, picked groups first')


with sync_playwright() as pw:
    b = pw.chromium.launch()
    for n in ('index.html', 'meal-rotation-test.html'):
        run(b, n)
    b.close()
