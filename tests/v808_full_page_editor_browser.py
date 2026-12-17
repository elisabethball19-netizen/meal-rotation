"""v808 (O22): Edit recipe opens as a full page: sections open, text boxes grow, check/trash/X at the bottom.
Run: python3 tests/v808_full_page_editor_browser.py (360px shots in /tmp/v808)"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
OUT = Path('/tmp/v808'); OUT.mkdir(parents=True, exist_ok=True)
sb.fixture.HOOK += r'''window.v808={
 meal:()=>{const m=meals.find(x=>!x.spiceMix&&!x.leftoversCard);m.name='Crying Tiger Thai Grilled Steak with Jaew Dipping Sauce';m.ingredients=['Steak marinade:','1½ lb sirloin steak','1 tbsp coconut aminos','2 tsp fish sauce','¾ tsp brown sugar','3 cloves garlic','Jaew:','2 tbsp lime juice','1 tsp chili flakes'];m.instructions='Combine the coconut aminos, fish sauce, sugar and garlic. Coat the steak.\nMarinate 1 to 2 hours.\nGrill 4 to 5 minutes per side.';m.notes='Flank works too.';persist();return m.id},
 open:id=>openEditor(id),
 view:id=>openRecipeViewer(meals.find(m=>m.id===id),null),
 viewEdit:k=>openViewedRecipeEditor(k),
 saved:id=>meals.find(m=>m.id===id).ingredients,
 state:()=>{const e=document.getElementById('editor'),r=e.getBoundingClientRect();return {page:e.classList.contains('meal-editor-page'),open:!!e.querySelector('.editor'),top:r.top,h:Math.round(r.height),pos:getComputedStyle(e).position,bodyOverflow:getComputedStyle(document.body).overflow,title:e.querySelector('.meal-editor-page-title')?.textContent||null}},
 grown:()=>[...document.querySelectorAll('#editor textarea.meal-editor-grow')].filter(t=>t.offsetWidth).map(t=>t.scrollHeight-t.clientHeight),
 viewer:()=>!!document.getElementById('recipeViewer')
};'''

def run(b, name):
    tag = name.split('.')[0]
    c, p, errors, _ = sb.open_page(b, name); p.set_viewport_size({'width': 360, 'height': 780})
    mid = p.evaluate('v808.meal()'); p.evaluate('id=>v808.open(id)', mid); p.wait_for_timeout(700)
    s = p.evaluate('v808.state()')
    assert s['page'] and s['open'] and s['pos'] == 'fixed' and s['top'] == 0 and s['h'] == 780 and s['title'] == 'Edit recipe' and s['bodyOverflow'] == 'hidden', s
    for sel in ['#ingredients', '#recipeInstructions', '#recipeNotes']:
        assert p.locator(sel).is_visible(), sel
    assert all(x <= 2 for x in p.evaluate('v808.grown()')), 'boxes show every line'
    p.locator('#editorIngredientsSection > summary').click(position={'x': 10, 'y': 10}); p.wait_for_timeout(200)
    assert p.locator('#ingredients').is_visible(), 'sections stay open'
    acts = p.locator('#editor .editor>.actions'); box = acts.bounding_box()
    assert box['y'] + box['height'] <= 781 and box['y'] > 600, ('actions at the bottom', box)
    p.screenshot(path=str(OUT / (tag + '-top.png')))
    h0 = p.locator('#recipeInstructions').bounding_box()['height']
    p.locator('#recipeInstructions').click(); p.keyboard.press('Control+End'); p.keyboard.type('\nSlice and serve.\nGarnish.')
    p.wait_for_timeout(200); assert p.locator('#recipeInstructions').bounding_box()['height'] > h0 and all(x <= 2 for x in p.evaluate('v808.grown()')), 'grows'
    p.locator('#ingredients').click(); p.keyboard.press('Control+End'); p.keyboard.type('\n1 tbsp rice powder')
    p.evaluate('document.activeElement.blur()'); p.wait_for_timeout(300)
    p.screenshot(path=str(OUT / (tag + '-typed.png')), full_page=False)
    acts.get_by_role('button', name='Save').click(); p.wait_for_timeout(700)
    s = p.evaluate('v808.state()'); assert not s['open'] and s['bodyOverflow'] != 'hidden', s
    assert '1 tbsp rice powder' in p.evaluate('id=>v808.saved(id)', mid)
    # Cancel closes too
    p.evaluate('id=>v808.open(id)', mid); p.wait_for_timeout(500)
    p.locator('#editor .editor>.actions').get_by_role('button', name='Cancel').click(); p.wait_for_timeout(500)
    assert not p.evaluate('v808.state()')['open']
    # From the recipe view: full page, and Save returns to the recipe
    p.evaluate('id=>v808.view(id)', mid); p.wait_for_timeout(600); p.evaluate("v808.viewEdit(null)"); p.wait_for_timeout(700)
    s = p.evaluate('v808.state()'); assert s['page'] and s['open'] and s['top'] == 0, s
    p.locator('#editor .editor>.actions').get_by_role('button', name='Save').click(); p.wait_for_timeout(800)
    assert p.evaluate('v808.viewer()') and not p.evaluate('v808.state()')['open'], 'back to the recipe'
    # Ingredients pencil: full page, only that section
    p.evaluate("v808.viewEdit('ingredients')"); p.wait_for_timeout(700)
    s = p.evaluate('v808.state()'); assert s['page'] and s['open'], s
    p.wait_for_timeout(300)
    assert p.locator('#ingredients').is_visible() and p.locator('#recipeInstructions').count() == 1, 'v810 (S153): the whole editor'
    top = p.evaluate("document.getElementById('editorIngredientsSection').getBoundingClientRect().top"); assert 0 <= top < 60, top
    p.screenshot(path=str(OUT / (tag + '-ingredients-pencil.png')))
    p.locator('#editor .editor>.actions').get_by_role('button', name='Cancel').click(); p.wait_for_timeout(600)
    p.evaluate("v808.viewEdit('steps')"); p.wait_for_timeout(700)
    top = p.evaluate("document.getElementById('editorInstructionsSection').getBoundingClientRect().top"); assert 0 <= top < 60, ('steps', top)
    # S152: a long box stops at about half the screen and scrolls inside
    p.locator('#recipeInstructions').fill('\n'.join('Step %d cook it.' % i for i in range(40))); p.wait_for_timeout(300)
    h = p.locator('#recipeInstructions').evaluate('t=>[t.clientHeight,t.scrollHeight]'); assert h[0] <= 392 and h[1] > h[0], h
    # S154: one photo icon, To-dos heading, no Notes & Reminders heading
    assert not p.locator('#ingredientCameraButton').is_visible() and p.locator('#recipeMakeAhead > summary').inner_text().strip().startswith('To-dos')
    assert not p.locator('#editor summary', has_text='Notes & Reminders').is_visible()
    p.locator('#editor .editor>.actions').get_by_role('button', name='Cancel').click(); p.wait_for_timeout(600)
    assert not errors, errors
    print('PASS', name, 'v808 full-page editor'); c.close()

with sync_playwright() as pw:
    b = pw.chromium.launch()
    for n in ('index.html', 'meal-rotation-test.html'):
        run(b, n)
    b.close()
