"""v617/v618: "Add to groceries" on the expanded meal card (Groups view) and on each mix row: staples unticked, the rest ticked, scaled,
added as Additional items. The Mixes group sections have no triple dot. Screenshots in /tmp/v617. Run: python3 tests/v617_add_groceries_browser.py"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402
OUT = Path('/tmp/v617'); OUT.mkdir(parents=True, exist_ok=True)
sb.fixture.HOOK += r'''window.ag={
 add:o=>{const m={id:id++,cat:o.cat||cats[0],rotation:true,ingredients:[],instructions:[],...o};meals.push(m);persist();return m.id},
 groups:()=>{showTop=false;groceryTabActive=false;aiTabActive=false;allMealsActive=false;render()},
 cat0:()=>cats[0],
 mix:()=>{const id=ag.add({name:'Shrimp Tacos',cat:'Mains',ingredients:['1 lb shrimp','1 tsp chili powder','1 tsp ground cumin','½ tsp garlic powder','½ tsp smoked paprika','½ tsp salt'],instructions:[{type:'step',text:'Toss with chili powder, cumin, garlic powder, smoked paprika and salt.'}]});saveSpiceMixes([{cand:spiceMixCandidate(meals.find(m=>m.id===id)),name:'Shrimp Taco Mix'}]);return true},
 items:()=>manualGroceryItems().map(i=>[i.text,i.checked])
};'''


def run(browser, name):
    tag = name.split('.')[0]
    c, p, errors, prefix = sb.open_page(browser, name)
    ev = p.evaluate
    g = ev('ag.cat0()')
    ev('o=>ag.add(o)', {'name': 'Moscow Mule', 'cat': g, 'ingredients': ['2 oz vodka', '½ oz lime juice', '4 oz ginger beer', '1 tsp salt', 'mint leaves, fresh']})
    ev('ag.groups()'); p.wait_for_timeout(700)
    card = p.locator('.master-category-card[data-category="%s"]' % g)
    if not card.locator('.master-category-title').first.is_visible():
        p.get_by_text('Other groups', exact=False).first.click(); p.wait_for_timeout(500)
    card.locator('.master-category-title').first.click(); p.wait_for_timeout(500)
    row = card.locator('.master-category-meal', has_text='Moscow Mule')
    row.locator('.group-recipe-toggle').first.click(); p.wait_for_timeout(500)
    btn = row.get_by_label('Add to groceries')
    assert btn.count() == 1 and btn.is_visible(), 'cart-plus on the expanded card'
    p.screenshot(path=str(OUT / (tag + '-card.png')))
    btn.click(); p.wait_for_timeout(500)
    d = p.locator('.add-to-groceries-dialog')
    rows = d.locator('.recipe-bulk-choice')
    ticked = [rows.nth(i).locator('input').is_checked() for i in range(rows.count())]
    assert ticked == [True, True, True, False, True], ticked
    assert d.locator('input.preference-switch').count() == 5 and d.locator('.add-to-groceries-note').count() == 0, 'switches, no subtext'
    assert d.locator('.add-to-groceries-add svg').count() == 1 and d.locator('.add-to-groceries-add').inner_text().strip() == '', 'check mark button'
    p.screenshot(path=str(OUT / (tag + '-card-dialog.png')))
    rows.nth(3).locator('input').check(); rows.nth(0).locator('input').uncheck()
    d.locator('.add-to-groceries-add').click(); p.wait_for_timeout(500)
    got = ev('ag.items()')
    assert got == [['½ oz lime juice', False], ['4 oz ginger beer', False], ['1 tsp salt', False], ['mint leaves, fresh', False]], got
    # the recipe view no longer has the cart
    p.locator('.master-category-card .master-category-meal-name', has_text='Moscow Mule').first.click(); p.wait_for_timeout(700)
    assert p.locator('#recipeViewer .recipe-add-groceries').count() == 0, 'no cart in the recipe view'
    ev('closeRecipeViewer()') if False else None
    p.go_back(); p.wait_for_timeout(500)
    # a mix: cart on its row, spices unticked, no triple dot on the sections
    ev('ag.mix()'); ev('ag.groups()'); p.wait_for_timeout(700)
    mc = p.locator('.master-category-card[data-category="Mixes"]')
    if not mc.locator('.master-category-title').first.is_visible():
        p.get_by_text('Other groups', exact=False).first.click(); p.wait_for_timeout(500)
    if mc.locator('.master-category-title').first.get_attribute('aria-expanded') != 'true':
        mc.locator('.master-category-title').first.click(); p.wait_for_timeout(500)
    assert mc.locator('.master-category-group-head .group-section-organize').count() == 0, 'no ⋯ on the Mixes sections'
    mc.get_by_label('Add Shrimp Taco Mix to groceries').click(); p.wait_for_timeout(500)
    rows = d.locator('.recipe-bulk-choice')
    assert rows.count() == 5 and not any(rows.nth(i).locator('input').is_checked() for i in range(5)), 'mix: spices unticked'
    assert 'running low' not in d.inner_text() and "this week's shopping list" in d.inner_text()
    p.screenshot(path=str(OUT / (tag + '-mix-dialog.png')))
    assert not errors, errors
    c.close(); print('PASS', name, 'v618 add to groceries on the card and mix rows')


with sync_playwright() as pw:
    b = pw.chromium.launch()
    for n in ('index.html', 'meal-rotation-test.html'):
        run(b, n)
    b.close()
