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
    # --- O13: Ask a question opens over the recipe and stays there.
    p.evaluate('h738.view()'); p.wait_for_timeout(500)
    p.evaluate('h738.menu()'); p.wait_for_timeout(300)
    p.locator('.ai-recipe-menu .ai-choice', has_text='Ask a question').click(); p.wait_for_timeout(400)
    assert p.evaluate('h738.state()')['viewer'] == str(mid), 'recipe view stays under the sheet'
    box = p.locator('.ask-ai-dialog textarea.ask-ai-input')
    box.fill('Would this be okay served with rice?'); shot(p, tag, '1-ask-sheet')
    p.locator('.ask-ai-dialog .ai-send-actions .ai-primary').click(); p.wait_for_timeout(600)
    s = p.evaluate('h738.state()'); print(tag, 'after ask send', s)
    assert s['viewer'] == str(mid) and not s['ai'] and s['pending'] == 'ask' and s['bar'], s
    labels = p.evaluate("[...document.querySelectorAll('.recipe-ai-waiting button')].map(b=>b.getAttribute('aria-label')||b.textContent)")
    assert 'Paste the new recipe' in labels and 'Done' in labels, labels
    shot(p, tag, '2-waiting-bar')
    p.locator('.recipe-ai-waiting .ai-like-paste').click(); p.wait_for_timeout(300)
    assert p.locator('.recipe-ai-waiting textarea').count() == 1
    p.locator('.recipe-ai-waiting textarea').fill(ANSWER); shot(p, tag, '3-paste-box')
    p.locator('.recipe-ai-waiting .ai-review').click(); p.wait_for_timeout(500)
    assert p.evaluate('h738.state()')['viewer'] == str(mid), 'save-mode choice shows over the recipe'
    p.locator('.ai-save-mode .ai-choice').first.click(); p.wait_for_timeout(1200)
    s = p.evaluate('h738.state()'); print(tag, 'review editor', s)
    assert s['edit'] is not None and s['viewer'] is None, s
    p.locator('#editor #cancel').click(); p.wait_for_timeout(1500)
    for btn in p.locator('[role=dialog] button', has_text='Discard').all():
        btn.click(); p.wait_for_timeout(1000)
    s = p.evaluate('h738.state()'); print(tag, 'after cancel', s)
    assert s['viewer'] == str(mid), 'back on the recipe after the review'
    # Would my family like it? sends in one tap, no sheet; Done clears.
    p.evaluate('h738.view()'); p.wait_for_timeout(400)
    p.evaluate('h738.menu()'); p.wait_for_timeout(300)
    p.locator('.ai-recipe-menu .ai-choice', has_text='Would my family like it?').click(); p.wait_for_timeout(700)
    s = p.evaluate('h738.state()'); assert s['pending'] == 'like' and s['bar'] and s['viewer'] == str(mid), s
    assert p.locator('.ask-ai-dialog').count() == 0
    p.locator('.recipe-ai-waiting .ai-like-back').click(); p.wait_for_timeout(300)
    s = p.evaluate('h738.state()'); assert s['pending'] is None and not s['bar'], s
    # Change this recipe: sheet over the recipe, then the bar shows the paste box straight away.
    p.evaluate('h738.menu()'); p.wait_for_timeout(300)
    p.locator('.ai-recipe-menu .ai-choice', has_text='Change this recipe').click(); p.wait_for_timeout(400)
    p.locator('.ask-ai-dialog .ai-send-actions .ai-primary').click(); p.wait_for_timeout(600)
    s = p.evaluate('h738.state()'); assert s['pending'] == 'convert' and s['viewer'] == str(mid), s
    assert p.locator('.recipe-ai-waiting textarea').count() == 1, 'convert shows the paste box'
    shot(p, tag, '4-convert-bar')
    p.locator('.recipe-ai-waiting .ai-paste-clear').click(); p.wait_for_timeout(300)
    assert p.evaluate('h738.state()')['pending'] is None
    # Out of an ingredient: sheet over the recipe, nothing pending.
    p.evaluate('h738.menu()'); p.wait_for_timeout(300)
    p.locator('.ai-recipe-menu .ai-choice', has_text='out of an ingredient').click(); p.wait_for_timeout(400)
    assert p.evaluate('h738.state()')['viewer'] == str(mid)
    p.locator('.ask-ai-dialog input.ai-extra').fill('garlic'); p.locator('.ask-ai-dialog .ai-send-actions .ai-primary').click(); p.wait_for_timeout(500)
    s = p.evaluate('h738.state()'); assert s['pending'] is None and s['viewer'] == str(mid), s
    # --- O14: section pencils.
    p.evaluate('h738.view()'); p.wait_for_timeout(500)
    assert p.locator('.recipe-section-pencil[aria-label="Edit ingredients"]').count() == 1
    assert p.locator('.recipe-section-pencil[aria-label="Edit steps"]').count() == 1
    shot(p, tag, '5-viewer-pencils')
    before = p.evaluate('h738.m()')
    p.locator('.recipe-section-pencil[aria-label="Edit ingredients"]').click(); p.wait_for_timeout(1200)
    assert visible(p, '#editorIngredientsSection') and visible(p, '#ingredients'), 'ingredients shown'
    for sel in ['#editorInstructionsSection', '.meal-card-edit-mode', '#categoryRows', '#editor #delete', '#editorNeedsTweaking']:
        assert not visible(p, sel), sel + ' should be hidden'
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
    assert visible(p, '#editorInstructionsSection') and not visible(p, '#editorIngredientsSection'), 'steps only'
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
