"""v741 (S77): names for the two recipe versions (Stovetop / Grill). Setup from v739. Shots in /tmp/v741s77."""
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
sb.fixture.HOOK += '''window.h741ver=()=>{const m=meals.find(x=>x.id===h739m.id);m.aiAltVersion={kind:'original',flagsV1:true,savedAt:new Date().toISOString(),...aiRecipeContent(m)};m.ingredients=['1 lb steak, stovetop version'];persist();return m.name};window.h741names=()=>JSON.parse(JSON.stringify(meals.find(x=>x.id===h739m.id).versionNamesV1||null));window.h741assoc=()=>{const m=meals.find(x=>x.id===h739m.id);m.instructions='1. Add the paste to the pan.\\n2. Stir in the rice.\\n3. Add the rest of the paste.';const it=recipeAssociationItems(m);return [it.ingredients.length,it.steps.length]};window.h741dup=()=>{meals.find(x=>x.id===h739m.id).ingredients=['1 tbsp tomato paste','2 cups rice','1 tbsp tomato paste'];persist()};window.h741groc=()=>openTopIngredientChooser(meals.find(x=>x.id===h739m.id));window.h741long=()=>{meals.find(x=>x.id===h739m.id).ingredients=Array.from({length:25},(_,i)=>(i+1)+' cups ingredient number '+(i+1)+' with a fairly long name to wrap');persist()};window.h739reqs=[];copyAskAiText=async t=>{h739reqs.push(t);return true};window.open=()=>null;
window.h739={
 meal:()=>{try{(typeof testStorage!=='undefined'?testStorage:localStorage).setItem(AI_FEATURES_KEY,'on')}catch(e){}const m=meals.find(x=>x.name&&!x.leftoversCard&&x.cat&&!x.spiceMix&&(x.ingredients||[]).length>1);m.name=%r;persist();window.h739m=m;return m.id},
 view:()=>openSavedMealRecipe(meals.find(x=>x.id===h739m.id),null,captureMealEditorOrigin()),
 menu:()=>openAiRecipeMenu(meals.find(x=>x.id===h739m.id)),
 state:()=>({viewer:recipeViewer?String(recipeViewer.mealId):null,edit:editId,pending:aiPending()?.job||null,shown:!!aiPending()?.recipePopupShown,popup:!!document.querySelector('.recipe-ai-popup')}),
 m:id=>JSON.parse(JSON.stringify(meals.find(x=>String(x.id)===String(id??h739m.id))||null)),
 pend:shown=>setAiPending({job:'ask',recipeId:String(h739m.id),recipeName:h739m.name,at:Date.now(),recipePopupShown:shown}),
 close:()=>{if(recipeViewer)finishRecipeViewerClose(false)},
 ask:()=>{showTop=true;aiTabActive=true;groceryTabActive=false;allMealsActive=false;editId=null;renderList()}
};''' % LONG




OUT = Path('/tmp/v741s77'); OUT.mkdir(exist_ok=True)


def run(b, name):
    tag = name.split('.')[0]
    c, p, errors, prefix = sb.open_page(b, name)
    p.set_viewport_size({'width': 360, 'height': 740}); p.wait_for_timeout(400)
    p.evaluate('h739.meal()'); p.evaluate('h741ver()'); p.evaluate('h739.view()'); p.wait_for_timeout(600)
    note = lambda: p.locator('.recipe-version-note').inner_text().replace('\n', ' ').strip()
    assert note().startswith('Version 2') or note().startswith('Version 1'), note()
    first = note().split(' ')[1].split(' ')[0]
    def open_dialog():
        p.locator('.recipe-version-more').first.click(); p.wait_for_timeout(400)
    def rename(old_label, new):
        open_dialog(); p.get_by_role('button', name='Rename ' + old_label).click(); p.wait_for_timeout(300)
        p.locator('input[aria-label="Version name"]').fill(new); p.get_by_role('button', name='Save name').click(); p.wait_for_timeout(300)
        p.locator('.ai-version-dialog .recipe-import-heading .iconbtn').first.click(); p.wait_for_timeout(700); print('dialogs open', p.locator('.ai-version-dialog').count())
    rename('version 2', 'Stovetop' if first == '2' else 'Grill'); rename('version 1', 'Grill' if first == '2' else 'Stovetop')
    names = p.evaluate('h741names()'); print(tag, names, '|', note()); assert set(names.values()) == {'Stovetop', 'Grill'}, names
    assert 'Version' not in note(), note()
    assert 'View ' in note(), note(); p.screenshot(path=str(OUT / (tag + '-1-named.png')))
    # duplicate name refused
    open_dialog(); p.get_by_role('button', name='Rename Stovetop').click(); p.wait_for_timeout(300)
    p.locator('input[aria-label="Version name"]').fill('grill'); p.get_by_role('button', name='Save name').click(); p.wait_for_timeout(300)
    assert 'already called that' in p.locator('.recipe-bulk-error').last.inner_text(); p.get_by_role('button', name='Cancel').last.click(); p.wait_for_timeout(300)
    if not p.locator('.ai-version-row').count(): open_dialog()
    p.screenshot(path=str(OUT / (tag + '-3-dialog.png')))
    assert p.locator('.ai-version-row input[type=radio]').count() == 2 and p.locator('.ai-version-row input[type=radio]:checked').count() == 1
    p.get_by_role('button', name='Rename Stovetop').click(); p.wait_for_timeout(300)
    p.locator('input[aria-label="Version name"]').fill('grill'); p.get_by_role('button', name='Save name').click(); p.wait_for_timeout(300)
    assert 'already called that' in p.locator('.recipe-bulk-error').last.inner_text(); p.screenshot(path=str(OUT / (tag + '-4-rename-error.png')))
    p.get_by_role('button', name='Cancel').last.click(); p.wait_for_timeout(300)
    # a radio makes the other version the default
    cur = note().split(' ')[0]; p.locator('.ai-version-row input[type=radio]:not(:checked)').click(); p.wait_for_timeout(700)
    assert note().split(' ')[0] != cur, ('default changed', note())
    names2 = p.evaluate('h741names()'); assert names2 == names, ('names stay with their versions', names, names2)
    # one tap on the other version's name switches the view
    before = note(); p.locator('.recipe-version-link').first.click(); p.wait_for_timeout(500)
    after = note(); print(tag, before, '->', after); assert 'Viewing' in after and 'not your default' in after, after
    p.screenshot(path=str(OUT / (tag + '-2-viewing-other.png')))
    p.locator('.recipe-version-link').first.click(); p.wait_for_timeout(400)
    # deleting a version clears the names
    open_dialog(); p.locator('.ai-version-icon[aria-label^="Delete"]').first.click(); p.wait_for_timeout(500)
    assert p.evaluate('h741names()') is None, p.evaluate('h741names()')
    assert not [e for e in errors if 'Failed to load resource' not in e], errors
    c.close(); print('PASS', name, flush=True)


with sync_playwright() as pw:
    b = pw.chromium.launch()
    for name in ['index.html', 'meal-rotation-test.html']:
        run(b, name)
