"""v509: Ask AI sparkle on the Meal Groups expanded row and the Meals expanded card (same menu as the recipe view);
an AI answer that REPLACES a recipe opens the review with the original recipe's group (not Unassigned).
Run: python3 tests/ask_ai_shortcuts_browser.py"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402
sb.fixture.HOOK += r'''window.aas={groups:()=>{const m=meals.find(x=>x.cat&&!x.temporaryMeal);showTop=false;groceryTabActive=false;aiTabActive=false;allMealsActive=false;masterExpansionInitialized=true;masterExpandedCategories.clear();masterExpandedCategories.add(m.cat);expandedGroupRecipe=groupRecipeKey(m,m.cat);render();return [m.name,m.cat]},
 meals:()=>{showTop=true;groceryTabActive=false;aiTabActive=false;allMealsActive=false;render()},
 replace:()=>{const m=meals.find(x=>x.cat&&!x.temporaryMeal);setAiPending({job:'convert',recipeId:String(m.id),recipeName:m.name,at:Date.now()});return [m.name,m.cat]},
 review:t=>reviewAiAnswer(t),editorGroups:()=>document.querySelector('#editor')?.innerText||''};'''
ANSWER = "Title: Anything\nIngredients\n- 1 cup rice [1]\nInstructions\n1. Cook the rice.\n"


def run(browser, name):
    c, p, errors, prefix = sb.open_page(browser, name)
    nm, cat = p.evaluate('aas.groups()'); p.wait_for_timeout(500)
    b = p.locator('.group-inline-actions [aria-label="Ask AI about %s"]' % nm)
    assert b.count() >= 1, 'sparkle on the expanded group row'
    b.first.click(); p.wait_for_timeout(500)
    assert p.locator('.ai-recipe-menu').count() == 1, 'same Ask AI menu'
    p.locator('.ai-recipe-menu').locator('xpath=ancestor::*[@role="dialog"]').first.locator('button[aria-label^="Close"], button[aria-label^="Cancel"]').first.click(); p.wait_for_timeout(400)
    assert p.locator('.ai-recipe-menu').count() == 0
    p.evaluate('aas.meals()'); p.wait_for_timeout(400)
    p.locator('.plan-meal-card').first.locator('button[aria-expanded="false"]').last.click(); p.wait_for_timeout(500)
    assert p.locator('.plan-meal-card .meal-inline-action', has_text='Ask AI').count() >= 1, 'Ask AI on the Meals card'
    # replace keeps the group
    nm, cat = p.evaluate('aas.replace()')
    p.evaluate('t=>{aas.review(t)}', ANSWER); p.wait_for_timeout(600)
    dlg = p.get_by_role('dialog').last
    if dlg.count() and 'Replace' in dlg.inner_text():
        dlg.get_by_text('Replace', exact=False).first.click(); p.wait_for_timeout(1200)
    txt = p.evaluate('aas.editorGroups()')
    assert 'Unassigned' not in txt.split('Serve with')[0] and cat in txt, txt[:500]
    assert not errors, errors
    c.close(); print('PASS', name, 'v509 Ask AI shortcuts + replace keeps group', flush=True)


if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
        for n in ['index.html', 'meal-rotation-test.html']: run(b, n)
        b.close()
