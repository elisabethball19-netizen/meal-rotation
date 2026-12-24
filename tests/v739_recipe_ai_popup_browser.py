"""v739: F2 waiting pop-up over the recipe, F3 Update recipe saves straight away, F4 out-of-ingredient checklist,
F1 page keeps its place when the keyboard closes. Run: python3 tests/v739_recipe_ai_popup_browser.py (360px shots in /tmp/v739)"""
import os
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402

OUT = Path(os.environ.get('V739_OUT', '/tmp/v739'))
OUT.mkdir(parents=True, exist_ok=True)
LONG = 'Slow-Cooker Honey Garlic Chicken Thighs with Crispy Smashed Potatoes and Green Beans'
ANSWER = ('Title: ' + LONG + '\nPrep time: 10 minutes\nCook time: 30 minutes\nServings: 4\nIngredients\n'
          '1 cup rice [1]\n1 lb chicken [1]\n1 tsp salt [1]\nInstructions\n1. Cook the rice and chicken.\nNotes\nLess salt.')
sb.fixture.HOOK += '''window.h739reqs=[];copyAskAiText=async t=>{h739reqs.push(t);return true};window.open=()=>null;
window.h739={
 meal:()=>{try{(typeof testStorage!=='undefined'?testStorage:localStorage).setItem(AI_FEATURES_KEY,'on')}catch(e){}const m=meals.find(x=>x.name&&!x.leftoversCard&&x.cat&&!x.spiceMix&&(x.ingredients||[]).length>1);m.name=%r;persist();window.h739m=m;return m.id},
 alt:()=>{h739m.aiAltVersion={flagsV1:true,savedAt:new Date().toISOString(),ingredients:['2 cups rice'],instructions:[{type:'step',text:'Boil.'}]};persist()},
 split:()=>{toggleRecipeHeaderCollapse(false);recipeViewer.cover.classList.add('recipe-split')},
 view:()=>openSavedMealRecipe(meals.find(x=>x.id===h739m.id),null,captureMealEditorOrigin()),
 menu:()=>openAiRecipeMenu(meals.find(x=>x.id===h739m.id)),
 state:()=>({viewer:recipeViewer?String(recipeViewer.mealId):null,edit:editId,pending:aiPending()?.job||null,shown:!!aiPending()?.recipePopupShown,popup:!!document.querySelector('.recipe-ai-popup')}),
 m:id=>JSON.parse(JSON.stringify(meals.find(x=>String(x.id)===String(id??h739m.id))||null)),
 pend:shown=>setAiPending({job:'ask',recipeId:String(h739m.id),recipeName:h739m.name,at:Date.now(),recipePopupShown:shown}),
 close:()=>{if(recipeViewer)finishRecipeViewerClose(false)},
 ask:()=>{showTop=true;aiTabActive=true;groceryTabActive=false;allMealsActive=false;editId=null;renderList()}
};''' % LONG


def shot(p, tag, label):
    p.screenshot(path=str(OUT / ('%s-%s.png' % (tag, label))))


def send_from_menu(p, label):
    p.evaluate('h739.menu()'); p.wait_for_timeout(300)
    p.locator('.ai-recipe-menu .ai-choice', has_text=label).click(); p.wait_for_timeout(400)
    if label == 'Ask a question':
        p.locator('.ask-ai-dialog textarea.ask-ai-input').fill('Would this be okay served with rice?')
    p.locator('.ask-ai-dialog .ai-send-actions .ai-primary').click(); p.wait_for_timeout(700)


def run(b, name):
    tag = name.split('.')[0]
    c, p, errors, prefix = sb.open_page(b, name)
    p.set_viewport_size({'width': 360, 'height': 740}); p.wait_for_timeout(400)
    mid = p.evaluate('h739.meal()')
    before = p.evaluate('h739.m()')
    p.evaluate('h739.view()'); p.wait_for_timeout(500)
    # F2: the pop-up, straight to the paste box.
    send_from_menu(p, 'Ask a question')
    s = p.evaluate('h739.state()'); print(tag, 'after ask', s)
    assert s['popup'] and s['viewer'] == str(mid) and s['pending'] == 'ask', s
    ph = p.locator('.recipe-ai-popup textarea').get_attribute('placeholder')
    assert ph.startswith('If ') and ph.endswith('gave you a recipe, paste the whole answer here'), ph
    assert p.locator('.recipe-ai-popup button', has_text='Update recipe').count() == 1
    assert p.locator('.recipe-ai-popup button', has_text='Done').count() == 0
    assert p.locator('.recipe-ai-waiting').count() == 0, 'no bar inside the recipe'
    shot(p, tag, '1-popup')
    # Not a recipe: error, the pop-up stays.
    p.locator('.recipe-ai-popup textarea').fill('Yes, it is fine with rice.'); p.locator('.recipe-ai-popup .ai-review').click(); p.wait_for_timeout(300)
    assert p.evaluate('h739.state()')['popup'] and p.locator('.recipe-ai-popup .recipe-bulk-error').inner_text().strip(), 'error shown'
    # v744 (S87): X closes the pop-up but keeps the request, her paste and a 'Waiting' line; tap opens it again, X on the line discards.
    p.locator('.recipe-ai-popup .recipe-import-heading .iconbtn').click(); p.wait_for_timeout(500)
    s = p.evaluate('h739.state()'); assert not s['popup'] and s['pending'] == 'ask' and s['viewer'] == str(mid), s
    # S97: with a version note and the split view the line sits close under the note and clear of the Ingredients pane.
    p.evaluate('h739.alt()'); p.evaluate('h739.view()'); p.wait_for_timeout(600)
    p.evaluate('h739.split()'); p.wait_for_timeout(500)
    g = p.evaluate('''()=>{const q=s=>document.querySelector(s),txt=e=>{const r=document.createRange();r.selectNodeContents(e);return r.getBoundingClientRect()},t=txt(q('.recipe-waiting-text'));
      return [t.top-txt(q('.recipe-version-link')).bottom,q('.recipe-panes').getBoundingClientRect().top-t.bottom,q('.recipe-waiting-line').getBoundingClientRect().height]}''')
    assert 7 <= g[0] <= 14 and 7 <= g[1] <= 14 and abs(g[0] - g[1]) <= 3 and g[2] <= 32, ('even small gaps above and below the Waiting line', g)
    line = p.locator('.recipe-waiting-line'); assert line.count() == 1, 'waiting line shown'
    assert 'Waiting for' in line.inner_text(), line.inner_text()
    line.locator('.recipe-waiting-text').click(); p.wait_for_timeout(400)
    assert p.evaluate('h739.state()')['popup'] and p.locator('.recipe-ai-popup textarea').input_value() == 'Yes, it is fine with rice.', 'paste kept'
    assert p.locator('.recipe-waiting-line').count() == 0
    p.locator('.recipe-ai-popup .recipe-import-heading .iconbtn').click(); p.wait_for_timeout(500)
    shot(p, tag, '2-waiting-line')
    p.locator('.recipe-waiting-line .recipe-waiting-x').click(); p.wait_for_timeout(300)
    s = p.evaluate('h739.state()'); assert s['pending'] is None and p.locator('.recipe-waiting-line').count() == 0, s
    # Opens once when the recipe is opened while waiting; again on return from the AI app.
    p.evaluate('h739.pend(false)'); p.evaluate('h739.view()'); p.wait_for_timeout(500)
    s = p.evaluate('h739.state()'); assert s['popup'] and s['shown'], s
    p.evaluate("document.querySelector('.recipe-ai-popup .recipe-import-heading .iconbtn').click()"); p.wait_for_timeout(300)
    p.evaluate('h739.pend(true)'); p.wait_for_timeout(300)
    assert not p.evaluate('h739.state()')['popup'], 'already shown once for this open: not again'
    # v741 (S66): closing the recipe re-arms the pop-up, so the next open shows it once more.
    p.evaluate('h739.close()'); p.wait_for_timeout(400); p.evaluate('h739.view()'); p.wait_for_timeout(600)
    assert p.evaluate('h739.state()')['popup'], 'opens again after the recipe was closed'
    p.evaluate("document.querySelector('.recipe-ai-popup .recipe-import-heading .iconbtn')?.click()"); p.wait_for_timeout(300)
    p.evaluate('h739.pend(true)')
    p.evaluate("Object.defineProperty(document,'hidden',{configurable:true,get:()=>false});document.dispatchEvent(new Event('visibilitychange'))"); p.wait_for_timeout(600)
    assert p.evaluate('h739.state()')['popup'], 'opens on return from the AI app'
    # F3: cancel the save mode -> back in the pop-up with the text kept.
    p.locator('.recipe-ai-popup textarea').fill(ANSWER); p.locator('.recipe-ai-popup .ai-review').click(); p.wait_for_timeout(400)
    assert p.locator('.ai-save-mode').count() == 1
    shot(p, tag, '2-save-mode')
    p.locator('.ai-save-mode .recipe-import-heading .iconbtn').click(); p.wait_for_timeout(500)
    s = p.evaluate('h739.state()'); assert s['popup'] and s['pending'] == 'ask', s
    assert p.locator('.recipe-ai-popup textarea').input_value() == ANSWER
    # Second version: saves straight away, no editor, recipe open with the new content; Undo restores.
    p.locator('.recipe-ai-popup .ai-review').click(); p.wait_for_timeout(400)
    p.locator('.ai-save-mode .ai-choice').first.click(); p.wait_for_timeout(1000)
    s = p.evaluate('h739.state()'); print(tag, 'after update', s)
    assert s['edit'] is None and s['viewer'] == str(mid) and s['pending'] is None and not s['popup'], s
    m = p.evaluate('h739.m()'); assert m['ingredients'] == ['1 cup rice', '1 lb chicken', '1 tsp salt'], m['ingredients']
    assert m.get('aiAltVersion', {}).get('kind') == 'original' and m['name'] == LONG and m['cat'] == before['cat'], m.get('aiAltVersion')
    assert 'rice' in p.locator('#recipeViewer').inner_text()
    shot(p, tag, '3-updated')
    p.evaluate("document.getElementById('aiToast')?.remove()")
    p.locator('.serving-undo-toast .toast-undo', has_text='Undo').click(); p.wait_for_timeout(700)
    assert p.evaluate('h739.m()')['ingredients'] == before['ingredients'], 'Undo restores'
    # Save as a new recipe: opens the new recipe.
    p.evaluate('h739.view()'); p.wait_for_timeout(400)
    send_from_menu(p, 'Change this recipe')
    assert p.evaluate('h739.state()')['popup']
    p.locator('.recipe-ai-popup textarea').fill(ANSWER); p.locator('.recipe-ai-popup .ai-review').click(); p.wait_for_timeout(400)
    p.locator('.ai-save-mode .ai-choice', has_text='Save as a new recipe').click(); p.wait_for_timeout(1000)
    s = p.evaluate('h739.state()'); assert s['viewer'] not in (None, str(mid)) and s['edit'] is None, s
    new = p.evaluate('h739.m(%s)' % s['viewer']); assert new['aiRecipe'] and new['ingredients'][0] == '1 cup rice', new
    assert p.evaluate('h739.m()')['ingredients'] == before['ingredients'], 'original untouched'
    # F4: out-of-ingredient checklist.
    p.evaluate('h739.view()'); p.wait_for_timeout(400)
    p.evaluate('h739.menu()'); p.wait_for_timeout(300)
    p.locator('.ai-recipe-menu .ai-choice', has_text='out of an ingredient').click(); p.wait_for_timeout(400)
    rows = p.locator('.ask-ai-dialog .ai-out-row'); n = rows.count()
    assert n == len([l for l in before['ingredients'] if l.strip() and not l.strip().endswith(':')]), n
    assert p.locator('.ask-ai-dialog .ai-ingredient-chip').count() == 0
    hs = rows.evaluate_all('xs=>xs.map(x=>x.getBoundingClientRect().height)'); assert max(hs) < 70 and min(hs) >= 34, hs
    shot(p, tag, '4-out-checklist')
    p.locator('.ask-ai-dialog .ai-send-actions .ai-primary').click(); p.wait_for_timeout(300)
    assert 'Tick or type' in p.locator('.ask-ai-dialog').inner_text()
    rows.nth(0).click(); rows.nth(1).click()
    p.locator('.ask-ai-dialog .ai-send-actions .ai-primary').click(); p.wait_for_timeout(500)
    req = p.evaluate('h739reqs.at(-1)'); first, second = before['ingredients'][0], before['ingredients'][1]
    assert ("out of %s and %s." % (first, second)) in req and 'for each' in req, req[:300]
    assert p.evaluate('h739.state()')['pending'] is None
    # F1: the Ask AI page keeps its place when the keyboard closes.
    p.evaluate('h739.close()'); p.wait_for_timeout(500); p.evaluate('h739.ask()'); p.wait_for_timeout(600)
    box = p.locator('.ai-paste-card textarea').first
    if not box.is_visible():
        p.locator('.ai-paste-card button').first.click(); p.wait_for_timeout(300)
    p.evaluate('scrollTo(0,document.documentElement.scrollHeight)'); p.wait_for_timeout(300)
    box.focus(); p.set_viewport_size({'width': 360, 'height': 380}); p.wait_for_timeout(500)
    box.evaluate("e=>e.scrollIntoView({block:'start'})"); p.wait_for_timeout(300)
    top = p.evaluate('scrollY+(visualViewport?.offsetTop||0)')
    p.evaluate("window.h741frames=[];(function f(n){h741frames.push(Math.round(scrollY));if(n>0)requestAnimationFrame(()=>f(n-1))})(40)")  # v741 (G1): every frame after the keyboard closes
    p.set_viewport_size({'width': 360, 'height': 740}); p.wait_for_timeout(700)
    after = p.evaluate('scrollY'); print(tag, 'kb top', top, 'after', after)
    assert abs(after - top) <= 4, (top, after)
    frames = p.evaluate('h741frames'); print(tag, 'frames', sorted(set(frames)))
    assert max(frames) - min(frames) <= 4, ('page moved between frames (blink)', sorted(set(frames)))
    p.evaluate('scrollBy(0,-400)'); p.wait_for_timeout(300)
    assert p.evaluate("!document.querySelector('.keyboard-return-spacer')||document.querySelector('.keyboard-return-spacer').offsetHeight<400"), 'spacer shrinks'
    real = [e for e in errors if 'Failed to load resource' not in e]; assert not real, real
    c.close(); print('PASS', name, flush=True)


with sync_playwright() as pw:
    b = pw.chromium.launch()
    for n in ['index.html', 'meal-rotation-test.html']:
        run(b, n)
    b.close()
