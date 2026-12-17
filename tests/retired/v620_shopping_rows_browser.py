"""v620: Additional items have a pencil and (for recipe-sourced items) a chevron to the recipe name; recipe view icons wrap below a long title;
mix row icons sit close. Screenshots in /tmp/v620. Run: python3 tests/v620_shopping_rows_browser.py"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402
OUT = Path('/tmp/v620'); OUT.mkdir(parents=True, exist_ok=True)
sb.fixture.HOOK += r'''window.v6={
 add:o=>{const m={id:id++,cat:cats[0],rotation:true,ingredients:[],instructions:[],...o};meals.push(m);persist();return m.id},
 links:()=>{localStorage.setItem(SHOPPING_LINKS_KEY,'walmart')},
 manual:(mid,name)=>{saveManualGroceryItems([{id:'a1',text:'2 oz vodka',checked:false,recipeId:String(mid),recipeName:name},{id:'a2',text:'Eggs',checked:false}])},
 groceries:()=>{showTop=true;allMealsActive=false;groceryTabActive=true;render()}
};'''


def run(browser, name):
    tag = name.split('.')[0]
    c, p, errors, prefix = sb.open_page(browser, name)
    ev = p.evaluate
    mid = ev("()=>v6.add({name:'Mild Chili-Garlic Chicken Broth Bowls',ingredients:['1 lb chicken']})")
    ev('v6.links()'); ev('([m,n])=>v6.manual(m,n)', [mid, 'Mild Chili-Garlic Chicken Broth Bowls']); ev('v6.groceries()'); p.wait_for_timeout(800)
    rows = p.locator('.manual-grocery-item')
    assert rows.count() == 2
    first = rows.nth(0)
    assert first.locator('.manual-grocery-edit').count() == 1 and rows.nth(1).locator('.manual-grocery-edit').count() == 1, 'pencil on both (inside the dropdown for the recipe item)'
    # v681: no chevrons; the recipe item's pencil appears under the store icon only when expanded, the plain item keeps its pencil on the row
    assert p.locator('.grocery-expand').count() == 0, 'no chevrons'
    assert first.locator('.grocery-source-edit').count() == 1 and not first.locator('.grocery-source-edit').is_visible() and rows.nth(1).locator('.grocery-source-edit').count() == 0
    assert not first.locator('.grocery-recipe-link').is_visible()
    first.locator('.manual-grocery-text span').first.click(); p.wait_for_timeout(300)
    assert first.locator('.grocery-recipe-link').is_visible() and first.locator('.grocery-source-edit').is_visible()
    p.screenshot(path=str(OUT / (tag + '-groceries.png')))
    first.locator('.grocery-recipe-link').click(); p.wait_for_timeout(900)
    assert p.locator('#recipeViewer h1').inner_text().startswith('Mild Chili'), 'opens the recipe'
    box = p.locator('#recipeViewer h1').bounding_box(); ab = p.locator('#recipeViewer .recipe-title-actions').bounding_box()
    assert ab['y'] >= box['y'] + box['height'] - 2, 'icons below the title'
    p.screenshot(path=str(OUT / (tag + '-viewer.png')))
    assert not errors, errors
    print('PASS', name, 'v620 shopping rows and viewer title')


with sync_playwright() as pw:
    b = pw.chromium.launch()
    for n in ('index.html', 'meal-rotation-test.html'):
        run(b, n)
    b.close()
