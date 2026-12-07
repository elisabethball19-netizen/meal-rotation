"""v617: "Add to groceries" in the recipe view for any recipe: staples unticked, the rest ticked, scaled, added as Additional items.
Screenshots in /tmp/v617. Run: python3 tests/v617_add_groceries_browser.py"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402
OUT = Path('/tmp/v617'); OUT.mkdir(parents=True, exist_ok=True)
sb.fixture.HOOK += r'''window.ag={
 add:o=>{const m={id:id++,cat:o.cat||cats[0],rotation:true,ingredients:[],instructions:[],...o};meals.push(m);persist();return m.id},
 open:n=>openSavedMealRecipe(meals.find(m=>m.name===n)),
 cat0:()=>cats[0],
 mix:()=>{const id=ag.add({name:'Shrimp Tacos',ingredients:['1 lb shrimp','1 tsp chili powder','1 tsp ground cumin','½ tsp garlic powder','½ tsp smoked paprika','½ tsp salt'],instructions:[{type:'step',text:'Toss with chili powder, cumin, garlic powder, smoked paprika and salt.'}]});saveSpiceMixes([{cand:spiceMixCandidate(meals.find(m=>m.id===id)),name:'Shrimp Taco Mix'}]);return true},
 items:()=>manualGroceryItems().map(i=>[i.text,i.checked])
};'''


def run(browser, name):
    tag = name.split('.')[0]
    c, p, errors, prefix = sb.open_page(browser, name)
    ev = p.evaluate
    ev('o=>ag.add(o)', {'name': 'Moscow Mule', 'cat': cats_first(p), 'ingredients': ['2 oz vodka', '½ oz lime juice', '4 oz ginger beer', '1 tsp salt', 'mint leaves, fresh']})
    ev("ag.open('Moscow Mule')"); p.wait_for_timeout(700)
    v = p.locator('#recipeViewer')
    btn = v.get_by_label('Add to groceries')
    assert btn.count() == 1 and btn.is_visible()
    p.screenshot(path=str(OUT / (tag + '-viewer-toolbar.png')))
    assert all(b['y'] > 0 for b in [btn.bounding_box()]), 'button on screen'
    btn.click(); p.wait_for_timeout(500)
    d = p.locator('.add-to-groceries-dialog')
    rows = d.locator('.recipe-bulk-choice')
    assert rows.count() == 5, rows.all_inner_texts()
    ticked = [rows.nth(i).locator('input').is_checked() for i in range(5)]
    assert ticked == [True, True, True, False, True], ticked
    assert 'Add 4 items' in d.locator('.add-to-groceries-add').inner_text()
    p.screenshot(path=str(OUT / (tag + '-dialog.png')))
    rows.nth(3).locator('input').check()
    rows.nth(0).locator('input').uncheck()
    d.locator('.add-to-groceries-add').click(); p.wait_for_timeout(500)
    got = ev('ag.items()')
    assert got == [['½ oz lime juice', False], ['4 oz ginger beer', False], ['1 tsp salt', False], ['mint leaves, fresh', False]], got
    # a mix: every spice starts unticked
    ev('ag.mix()'); ev("ag.open('Shrimp Taco Mix')"); p.wait_for_timeout(700)
    p.locator('#recipeViewer').get_by_label('Add to groceries').click(); p.wait_for_timeout(500)
    rows = p.locator('.add-to-groceries-dialog .recipe-bulk-choice')
    assert rows.count() == 5 and not any(rows.nth(i).locator('input').is_checked() for i in range(5)), 'mix: spices unticked'
    assert 'running low' in p.locator('.add-to-groceries-dialog').inner_text()
    p.screenshot(path=str(OUT / (tag + '-mix-dialog.png')))
    assert not errors, errors
    c.close(); print('PASS', name, 'v617 add to groceries for any recipe')


def cats_first(p):
    return p.evaluate('ag.cat0()')


with sync_playwright() as pw:
    b = pw.chromium.launch()
    for n in ('index.html', 'meal-rotation-test.html'):
        run(b, n)
    b.close()
