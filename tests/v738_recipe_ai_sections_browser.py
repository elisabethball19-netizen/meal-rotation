"""v738: O13 Ask AI recipe jobs stay on the recipe page (waiting bar); O14 Ingredients/Steps pencils open the editor on one section.
Run: python3 tests/v738_recipe_ai_sections_browser.py  (360px screenshots go to /tmp/v738)"""
import os
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402

OUT = Path(os.environ.get('V738_OUT', '/tmp/v738'))
OUT.mkdir(parents=True, exist_ok=True)
LONG = 'Slow-Cooker Honey Garlic Chicken Thighs with Crispy Smashed Potatoes and Green Beans'
ANSWER = ('Title: ' + LONG + '\nPrep time: 10 minutes\nCook time: 30 minutes\nServings: 4\nIngredients\n'
          '1 cup rice [1]\n1 lb chicken [1]\n1 tsp salt [1]\nInstructions\n1. Cook the rice and chicken.\nNotes\nLess salt.')
sb.fixture.HOOK += '''window.h738={
 meal:()=>{const m=meals.find(x=>x.name&&!x.leftoversCard&&x.cat&&!x.spiceMix);m.name=%r;persist();window.h738m=m;return m.id},
 view:()=>{closeRecipeViewer?.();openSavedMealRecipe(h738m,null,captureMealEditorOrigin())},
 state:()=>({viewer:recipeViewer?String(recipeViewer.mealId):null,ai:aiTabActive,edit:editId,pending:aiPending()?.job||null,bar:!!document.querySelector('.recipe-ai-waiting')}),
 menu:()=>openAiRecipeMenu(h738m),
 m:()=>JSON.parse(JSON.stringify(meals.find(x=>x.id===h738m.id)))
};''' % LONG


def shot(p, tag, label):
    p.screenshot(path=str(OUT / ('%s-%s.png' % (tag, label))))


def visible(p, sel):
    return p.evaluate("s=>{const e=document.querySelector(s);return !!e&&e.getClientRects().length>0&&getComputedStyle(e).display!=='none'}", sel)


def run(b, name):
    tag = name.split('.')[0]
    c, p, errors, prefix = sb.open_page(b, name)
    p.wait_for_timeout(400)
    p.evaluate("window.open=()=>null")
    mid = p.evaluate('h738.meal()')
    # O13 (Ask AI on the recipe page) moved to tests/v739_recipe_ai_popup_browser.py after the v739 redesign.
    # --- O14: section pencils.
    p.evaluate('h738.view()'); p.wait_for_timeout(500)
    assert p.locator('.recipe-section-pencil[aria-label="Edit ingredients"]').count() == 1
    assert p.locator('.recipe-section-pencil[aria-label="Edit steps"]').count() == 1
    shot(p, tag, '5-viewer-pencils')
    before = p.evaluate('h738.m()')
    p.locator('.recipe-section-pencil[aria-label="Edit ingredients"]').click(); p.wait_for_timeout(1200)
    assert visible(p, '#editorIngredientsSection') and visible(p, '#ingredients'), 'ingredients shown'
    # v810 (S153): the pencil opens the whole full-page editor, scrolled to Ingredients
    assert visible(p, '#editorInstructionsSection'), 'whole editor'
    top = p.evaluate("document.getElementById('editorIngredientsSection').getBoundingClientRect().top")
    assert 0 <= top < 60, ('scrolled to Ingredients', top)
    assert visible(p, '#editor #save') and visible(p, '#editor #cancel')
    shot(p, tag, '6-ingredients-only')
    p.locator('#ingredients').fill('\n'.join(before['ingredients'] + ['2 tbsp honey']))
    p.locator('#editor #save').click(); p.wait_for_timeout(1500)
    for btn in p.locator('[role=dialog] button[aria-label="Close"], .ingredient-selector [aria-label="Cancel"]').all():
        pass
    after = p.evaluate('h738.m()')
    assert after['ingredients'][-1] == '2 tbsp honey' and after['name'] == LONG, after['ingredients']
    assert after.get('instructions') == before.get('instructions'), 'steps untouched'
    s = p.evaluate('h738.state()'); print(tag, 'after ingredient save', s)
    if s['viewer'] is None:
        p.evaluate('h738.view()'); p.wait_for_timeout(500)
    p.locator('.recipe-section-pencil[aria-label="Edit steps"]').click(); p.wait_for_timeout(1200)
    assert visible(p, '#editorInstructionsSection'), 'steps'
    top = p.evaluate("document.getElementById('editorInstructionsSection').getBoundingClientRect().top")
    # v810: scrolled to Steps; a short recipe cannot scroll that far, so the end of the page also counts (repaired v840, S208)
    at_end = p.evaluate("(()=>{let e=document.getElementById('editorInstructionsSection');while(e&&e!==document.body){const st=getComputedStyle(e);if(/(auto|scroll)/.test(st.overflowY)&&e.scrollHeight>e.clientHeight)return e.scrollTop+e.clientHeight>=e.scrollHeight-2;e=e.parentElement}return scrollY+innerHeight>=document.documentElement.scrollHeight-2})()")
    assert 0 <= top < 60 or (0 <= top < 400 and at_end), ('v810: scrolled to Steps', top, at_end)
    shot(p, tag, '7-steps-only')
    p.locator('#editor #cancel').click(); p.wait_for_timeout(1000)
    s = p.evaluate('h738.state()'); assert s['edit'] is None, s
    real = [e for e in errors if 'Failed to load resource' not in e]; assert not real, real
    c.close(); print('PASS', name, flush=True)


with sync_playwright() as pw:
    b = pw.chromium.launch()
    for n in ['index.html', 'meal-rotation-test.html']:
        run(b, n)
    b.close()
