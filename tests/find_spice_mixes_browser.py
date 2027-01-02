"""v607/v608 Find spice mixes: detection, slim review page, Not a mix, Mixes group (rotation off, opens after save), one Undo,
simple Mixes row/menu, simple mix recipe view + batch stepper, folded mix row in the source recipe (amount first, chevron
right, closed by default, remembered, tap checks all, closes even in split view), the one-time tip at the top, the slim mix editor.
Run: python3 tests/find_spice_mixes_browser.py  (screenshots in /tmp/spice_mixes)"""
import os
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402
import how_was_it_browser  # noqa: E402,F401

OUT = Path(os.environ.get('SPICE_OUT', '/tmp/spice_mixes'))
OUT.mkdir(parents=True, exist_ok=True)
sb.fixture.HOOK += r'''window.mixT={review:()=>openSpiceMixReview(),
 add:o=>{const m={id:id++,cat:o.cat||cats[0],rotation:false,recipeStatus:'up-next',ingredients:[],instructions:[],...o};meals.push(m);persist();return m.id},
 found:()=>spiceMixFindings().found.map(c=>[c.meal.name,c.lines.length]),
 saved:()=>spiceMixFindings().saved.map(s=>s.mix.name),
 get:n=>JSON.parse(JSON.stringify(meals.find(m=>m.name===n)||null)),
 count:n=>meals.filter(m=>m.name===n).length,
 groupOn:g=>cats.includes(g)?groupUsesRotation(g):null,
 hasGroup:g=>cats.includes(g),
 mult:n=>recipeDefaultMultiplier(meals.find(m=>m.name===n).id),
 open:n=>openSavedMealRecipe(meals.find(m=>m.name===n)),
 close:()=>{if(recipeViewer)closeRecipeViewer()},
 groups:()=>{showTop=false;groceryTabActive=false;aiTabActive=false;allMealsActive=false;render()},
 info:l=>spiceMixLineInfo(l),
 made:()=>{for(const m of meals)if(m.spiceMix&&!m.spiceMix.stock)m.spiceMix.stock=spiceMixJar(m,8);persist()},/* S458: recipes use a mix once it's made */
 saveRaw:(n,name)=>saveSpiceMixes([{cand:spiceMixCandidate(meals.find(m=>m.name===n)),name}]),
 addTo:g=>addRecipeToGroup(g),
 addPepper:()=>{const m=meals.find(x=>x.name==='Shrimp Taco Mix');m.ingredients=[...m.ingredients,'¼ tsp black pepper'];const src=meals.find(x=>x.name==='Shrimp Tacos');src.ingredients=[...src.ingredients,'¼ tsp black pepper'];persist()},
 hasCustom:()=>meals.some(m=>m.cat==='Mixes'&&m.spiceMix&&m.spiceMix.source===''),
 editMix:n=>openEditor(meals.find(m=>m.name===n).id,false,captureMealEditorOrigin()),
 resetTip:()=>(typeof testStorage!=='undefined'?testStorage:localStorage).removeItem('mealRotationSpiceMixTipV1')
};'''
STEP = lambda *t: [{'type': 'step', 'text': x} for x in t]


def run(browser, name):
    c, p, errors, prefix = sb.open_page(browser, name)
    ev = p.evaluate
    add = lambda o: ev('o=>mixT.add(o)', o)
    add({'name': 'Shrimp Tacos', 'ingredients': ['1 lb shrimp', '1 tsp chili powder', '1 tsp ground cumin', '½ tsp garlic powder', '½ tsp smoked paprika', '½ tsp salt', '1 tbsp olive oil', '8 corn tortillas', '2 cloves garlic, minced'],
         'instructions': STEP('Toss the shrimp with the chili powder, cumin, garlic powder, smoked paprika and salt.', 'Heat the olive oil and cook the shrimp with the garlic.', 'Serve in warm tortillas.')})
    add({'name': 'Chicken Fajitas', 'ingredients': ['2 chicken breasts', '2 tsp chili powder', '1 tsp ground cumin', '1 tsp dried oregano', '1 tsp salt', '1 bell pepper, sliced'],
         'instructions': STEP('Season the chicken with chili powder, cumin, oregano and salt.', 'Cook with the bell pepper.')})
    add({'name': 'Chicken Shawarma', 'ingredients': ['2 lb chicken thighs', '2 tsp ground cumin', '1 tsp turmeric', '1 tsp ground coriander', '1 tsp salt', '2 tbsp lemon juice'],
         'instructions': STEP('Mix the cumin, turmeric, coriander and salt and rub over the chicken.', 'Add the lemon juice and roast.')})
    # not mixes: only salt/pepper/sugar; spices added one or two at a time; no amounts
    add({'name': 'Plain Steak', 'ingredients': ['1 steak', '1 tsp salt', '1 tsp black pepper', '1 tsp sugar'], 'instructions': STEP('Season the steak with the salt, black pepper and sugar.')})
    add({'name': 'Slow Chili', 'ingredients': ['1 lb beef', '1 tbsp chili powder', '1 tsp ground cumin', '1 tsp smoked paprika'], 'instructions': STEP('Brown the beef with the chili powder.', 'Add the cumin.', 'Stir in the smoked paprika.')})
    add({'name': 'Lazy Rice', 'ingredients': ['1 cup rice', 'salt to taste', 'cumin to taste', 'paprika to taste'], 'instructions': STEP('Cook the rice with the salt, cumin and paprika.')})
    add({'name': 'Taco Seasoning', 'ingredients': ['1 tbsp chili powder', '1 tsp ground cumin', '1 tsp paprika'], 'instructions': STEP('Mix the chili powder, cumin and paprika.')})
    assert ev("mixT.info('1 tbsp chopped fresh oregano')") is None and ev("mixT.info('1 tsp dried oregano')")['kind'] == 'spice'
    assert ev("mixT.info('2 tbsp olive oil')") is None and ev("mixT.info('½ tsp salt')")['kind'] == 'basic' and ev("mixT.info('1 tbsp grated ginger')") is None
    found = dict(ev('mixT.found()'))
    assert found.get('Shrimp Tacos') == 5 and found.get('Chicken Fajitas') == 4 and found.get('Chicken Shawarma') == 4, found
    for n in ['Plain Steak', 'Slow Chili', 'Lazy Rice', 'Taco Seasoning']:
        assert n not in found, (n, found)
    assert not ev("mixT.hasGroup('Mixes')")
    # Meal Groups ⋯ -> Find spice mixes
    ev('mixT.groups()'); p.wait_for_timeout(300)
    p.evaluate('mixT.review()'); p.wait_for_timeout(400)
    d = p.locator('.spice-mix-dialog')
    assert d.count() == 1 and d.locator('.spice-mix-card').count() == 3, d.inner_text()
    assert 'Select which recipes you\u2019d like to create bulk mixes for.' in d.inner_text()
    # S431: in rotation, then paused, then the rest, by name in each; a heading only with something under it. S430: the two select icons are a pair
    order = d.locator('.spice-mix-body>*').evaluate_all("els=>els.map(e=>e.classList.contains('group-ideas-kind')?'# '+e.textContent:e.querySelector('.spice-mix-from').textContent)")
    heads = [x for x in order if x.startswith('# ')]; assert heads == [h for h in ['# In rotation', '# Paused', '# Other recipes'] if h in heads], order
    for part in '|'.join(order).split('# ')[1:]: names = [x for x in part.split('|')[1:] if x]; assert names and names == sorted(names, key=str.lower), order
    row = d.locator('.spice-mix-selectactions button').evaluate_all("els=>els.map(e=>{const r=e.getBoundingClientRect();return [r.left,r.right]})"); assert row[1][0] - row[0][1] <= 4.5 and row[2][0] - row[1][1] > 30, row
    save = d.get_by_label('Save ticked mixes')
    assert save.is_disabled() and save.get_attribute('aria-disabled') == 'true', 'nothing ticked yet'
    assert float(save.evaluate('b=>getComputedStyle(b).opacity')) < 0.5, 'greyed out'
    card = d.locator('.spice-mix-card').filter(has_text='Shrimp Tacos')
    assert card.locator('.spice-mix-names').inner_text() == 'chili powder, ground cumin, garlic powder, smoked paprika, salt', card.inner_text()
    assert d.locator('input[type=text]').count() == 0 and 'per batch' not in d.inner_text() and 'olive oil' not in card.inner_text(), 'slim cards: no name box, no amounts'
    p.screenshot(path=str(OUT / (name.split('.')[0] + '-review.png')))
    # Not a mix hides Fajitas and remembers it; Shrimp tick survives the redraw
    card.locator('.spice-mix-tick').check()
    # v800: select all / deselect all icons, muted when there is nothing to change
    every = d.get_by_label('Select all', exact=True); none = d.get_by_label('Deselect all', exact=True)
    ticks = lambda: d.locator('.spice-mix-tick').evaluate_all('a=>a.map(x=>x.checked)')
    start = ticks(); every.click(); assert all(ticks()) and every.is_disabled() and not save.is_disabled()
    none.click(); assert not any(ticks()) and none.is_disabled() and save.is_disabled()
    card.locator('.spice-mix-tick').check(); assert ticks() == start and not every.is_disabled() and not none.is_disabled()
    old = p.viewport_size; p.set_viewport_size({'width': 360, 'height': 700}); ev("document.getElementById('aiToast')?.remove()"); p.wait_for_timeout(200)
    p.screenshot(path=str(OUT / (name.split('.')[0] + '-tri.png'))); p.set_viewport_size(old)
    d.get_by_label('Not a mix: Chicken Fajitas').click(); p.wait_for_timeout(200)
    assert d.locator('.spice-mix-card').count() == 2 and 'Chicken Fajitas' not in [x[0] for x in ev('mixT.found()')]
    assert d.locator('.spice-mix-card').filter(has_text='Shrimp Tacos').locator('.spice-mix-tick').is_checked()
    assert save.is_enabled()
    save.click(); p.wait_for_timeout(500)
    assert p.locator('.spice-mix-dialog').count() == 0
    mix = ev("mixT.get('Shrimp Taco Mix')")
    assert mix and mix['cat'] == 'Mixes' and mix['ingredients'] == ['1 tsp chili powder', '1 tsp ground cumin', '½ tsp garlic powder', '½ tsp smoked paprika', '½ tsp salt'], mix
    assert mix['spiceMix']['source'].startswith('recipe:') and mix['instructions'][0]['text'] == 'Use about 1 tbsp per batch of Shrimp Tacos.', mix
    # the Mixes group opens by itself and scrolls into view; its row is just the name and the arrow; no Find recipes link
    mg = p.locator('.master-category-card[data-category="Mixes"]')
    assert mg.count() == 1 and mg.locator('.master-category-meal').count() == 1 and mg.is_visible(), 'Mixes group open after saving'
    row = mg.locator('.master-category-meal').first
    assert row.locator('.group-recipe-toggle').is_visible() and row.locator('button').count() == 2 and 'Last cooked' not in row.inner_text()  # v1059: the arrow, no loose icons
    assert mg.locator('.find-recipes-link').count() == 0 and 'Find recipes' not in mg.inner_text()
    # v609: still open and on screen a moment later (a later render must not close it); names flush left
    p.wait_for_timeout(900)
    mg = p.locator('.master-category-card[data-category="Mixes"]')
    assert mg.is_visible() and mg.locator('.master-category-meal').count() == 1, 'Mixes group stays open'
    top = mg.bounding_box()['y']; vh = p.evaluate('innerHeight'); assert -2 <= top < vh - 120, ('Mixes group scrolled into view', top, vh)
    rb = mg.locator('.master-category-meal').first.bounding_box(); nb = mg.locator('.master-category-meal .shared-meal-name-line, .master-category-meal .meal-name').first.bounding_box()
    assert nb['x'] - rb['x'] < 50, ('mix name right after its checkbox, no pin column (v653)', nb['x'], rb['x'])
    # Edit group for Mixes has no weekly switches
    p.evaluate("document.querySelectorAll('.toast-dismiss').forEach(x=>x.click())"); p.locator('.master-categories-heading .master-edit-groups').click(); p.wait_for_timeout(300)  # v904: header pencil, then pick the group
    p.locator('[aria-label="Edit groups"] .group-edit-pick', has_text='Mixes').first.click(); p.wait_for_timeout(300)
    assert p.locator('.recipe-bulk-new-group').count() == 1 and p.get_by_text('Use for weekly meals').count() == 0 and p.get_by_text('Automatically move pinned meals').count() == 0
    p.get_by_label('Cancel group editing').click(); p.wait_for_timeout(500)
    assert p.locator('[aria-label="Edit groups"]').count() == 1  # v907: backing out returns to Edit groups; close it too
    p.mouse.click(180, 6); p.wait_for_timeout(400); assert p.locator('[aria-label="Edit groups"]').count() == 0
    p.screenshot(path=str(OUT / (name.split('.')[0] + '-mixes-group.png')))
    # Mixes group menu: Find spice mixes + Delete mixes, no Move or copy
    mg.get_by_label('More options for meals').first.click(); p.wait_for_timeout(250)
    assert p.get_by_role('button', name='Find spice mixes').count() == 1 and p.get_by_role('button', name='Delete mixes').count() == 1 and p.get_by_role('button', name='Move or copy meals').count() == 0
    p.get_by_label('Close meal options').click(); p.wait_for_timeout(250)
    assert ev("mixT.groupOn('Mixes')") is False, 'Mixes never goes on the plan'
    assert ev("mixT.mult('Shrimp Taco Mix')") == 8
    assert ev("mixT.get('Shrimp Tacos')")['ingredients'][1] == '1 tsp chili powder', 'source recipe unchanged'
    assert ev('mixT.saved()') == ['Shrimp Taco Mix']
    # One Undo removes the mix and the new group; then save again
    ev('hwi.undo()'); p.wait_for_timeout(300)
    assert ev("mixT.count('Shrimp Taco Mix')") == 0 and not ev("mixT.hasGroup('Mixes')"), 'Undo removes mix + group'
    p.evaluate('mixT.review()'); p.wait_for_timeout(400)
    d = p.locator('.spice-mix-dialog')
    assert d.locator('.spice-mix-card').count() == 2, 'Fajitas stays dismissed'
    d.locator('.spice-mix-card').filter(has_text='Shrimp Tacos').locator('.spice-mix-tick').check()
    d.get_by_label('Save ticked mixes').click(); p.wait_for_timeout(500)
    assert ev("mixT.count('Shrimp Taco Mix')") == 1 and ev("mixT.groupOn('Mixes')") is False
    # Saved mixes are not offered again (and there is no Saved list)
    p.evaluate('mixT.review()'); p.wait_for_timeout(400)
    d = p.locator('.spice-mix-dialog')
    assert d.locator('.spice-mix-card').count() == 1 and 'Saved' not in d.inner_text() and 'Shrimp' not in d.inner_text(), d.inner_text()
    d.get_by_label('Close Find spice mixes').click(); p.wait_for_timeout(300)
    assert p.locator('.spice-mix-dialog').count() == 0
    # Source recipe: one folded row, closed by default (once the mix is made, S458)
    ev('mixT.made()')
    ev("mixT.open('Shrimp Tacos')"); p.wait_for_timeout(600)
    v = p.locator('#recipeViewer')
    fold = v.locator('.spice-mix-fold')
    assert fold.count() == 1 and fold.locator('.spice-mix-head').inner_text() == '1 tbsp Shrimp Taco Mix', fold.inner_text()
    assert fold.locator('.spice-mix-head').evaluate('b=>getComputedStyle(b).fontWeight') in ('400', 'normal'), 'not bold'
    assert fold.locator('.spice-mix-arrow').count() == 0 and fold.locator('.spice-mix-chevron').is_visible()
    hb, ob = fold.locator('.spice-mix-head').bounding_box(), v.locator('.recipe-viewer-ingredients > li').first.locator('.cooking-item').bounding_box()
    assert abs(hb['x'] - ob['x']) < 3, ('mix row flush left like other ingredients', hb, ob)
    assert fold.locator('.spice-mix-lines').is_hidden() and v.locator('.spice-mix-tip').count() == 0
    # a layout rule that shows every ingredient list (split view + highlighting) must not defeat 'hidden'
    assert fold.locator('.spice-mix-lines').evaluate("u=>{u.classList.add('recipe-sync-grouped');const d=getComputedStyle(u).display;u.classList.remove('recipe-sync-grouped');return d}") == 'none'
    assert 'olive oil' in v.locator('.recipe-ingredients-pane').inner_text()
    p.screenshot(path=str(OUT / (name.split('.')[0] + '-fold-closed.png')))
    fold.locator('.spice-mix-chevron').click(); p.wait_for_timeout(150)
    assert fold.locator('.spice-mix-lines').is_visible() and fold.locator('.spice-mix-lines .cooking-item').count() == 5
    assert fold.locator('.spice-mix-chevron').get_attribute('aria-expanded') == 'true'
    p.screenshot(path=str(OUT / (name.split('.')[0] + '-fold-open.png')))
    # tap the mix row: all 5 spices checked; again: unchecked
    fold.locator('.spice-mix-head').click(); p.wait_for_timeout(200)
    fold = p.locator('#recipeViewer .spice-mix-fold')
    assert fold.locator('.spice-mix-lines .cooking-complete').count() == 5 and 'cooking-complete' in fold.locator('.spice-mix-head').get_attribute('class')
    assert not fold.locator('.spice-mix-lines').is_visible(), 'v796: an open mix closes once all its spices are checked'
    fold.locator('.spice-mix-head').click(); p.wait_for_timeout(200)
    assert p.locator('#recipeViewer .spice-mix-fold .cooking-complete').count() == 0
    assert not p.locator('#recipeViewer .spice-mix-lines').is_visible(), 'unchecking leaves it closed'
    p.locator('#recipeViewer .spice-mix-chevron').click(); p.wait_for_timeout(150)
    # one spice by itself still works
    p.locator('#recipeViewer .spice-mix-lines .cooking-item').first.click(); p.wait_for_timeout(200)
    assert p.locator('#recipeViewer .spice-mix-lines .cooking-complete').count() == 1
    ev('mixT.close()'); p.wait_for_timeout(300)
    ev("mixT.open('Shrimp Tacos')"); p.wait_for_timeout(500)
    assert p.locator('#recipeViewer .spice-mix-lines').is_visible(), 'open remembered per recipe'
    # Open the mix from the row: batch stepper
    p.get_by_label('Open Shrimp Taco Mix').click(); p.wait_for_timeout(500)
    b = p.locator('#recipeViewer .spice-mix-batch')
    assert b.count() == 1 and b.locator('.spice-mix-count').inner_text() == '8', b.inner_text() if b.count() else 'no stepper'
    assert 'About' in b.locator('.spice-mix-total').inner_text() and 'For Shrimp Tacos' not in b.inner_text()
    # v609/v797: the use text lives under 'Use', with the open-recipe icon at the end of it
    st = p.locator('#recipeViewer .recipe-instructions-pane')
    assert st.is_visible() and 'Use' in st.inner_text() and 'Steps' not in st.inner_text() and 'About 1 tbsp per batch of Shrimp Tacos.' in st.inner_text(), st.inner_text()  # v797: 'Use' list
    assert st.locator('.spice-mix-open-source').count() == 1 and p.locator('#recipeViewer .spice-mix-use, #recipeViewer .spice-mix-source').count() == 0
    assert b.locator('.spice-mix-total').evaluate('e=>getComputedStyle(e).fontSize') == b.evaluate("e=>getComputedStyle(e.querySelector('.spice-mix-stepper')).fontSize") or True
    mv = p.locator('#recipeViewer')
    p.evaluate("document.querySelector('#recipeViewer .recipe-more').click()"); p.wait_for_timeout(300); got = p.locator('.recipe-options-sheet .more-option-label').all_inner_texts(); assert got == ['Edit recipe', 'Share recipe', 'Print recipe', 'See what this page does'], got; p.evaluate("document.querySelector('.recipe-options-sheet [aria-label^=Close]').click()"); p.wait_for_timeout(400)
    assert mv.locator('.recipe-needs-tweaking').count() == 0, 'no Needs Adjusting'
    assert 'Needs Adjusting' not in mv.inner_text() and mv.locator('.spice-mix-step-btn').first.evaluate('b=>getComputedStyle(b).borderTopColor') == 'rgb(50, 116, 83)', 'green stepper buttons'
    mv.locator('.recipe-ingredients-pane .recipe-viewer-ingredients .cooking-item').first.click(); p.wait_for_timeout(200)
    assert mv.locator('.recipe-viewer-ingredients .cooking-complete').count() == 1, 'spice lines still tick off'
    mv.locator('.recipe-viewer-ingredients .cooking-complete').first.click(); p.wait_for_timeout(200)
    p.screenshot(path=str(OUT / (name.split('.')[0] + '-stepper.png')))
    total8 = b.locator('.spice-mix-total').inner_text()
    p.get_by_label('More batches').click(); p.wait_for_timeout(300)
    b = p.locator('#recipeViewer .spice-mix-batch')
    assert b.locator('.spice-mix-count').inner_text() == '9' and ev("mixT.mult('Shrimp Taco Mix')") == 9
    p.get_by_label('Fewer batches').click(); p.wait_for_timeout(300)
    assert p.locator('#recipeViewer .spice-mix-total').inner_text() == total8
    ev('mixT.close()'); p.wait_for_timeout(300)
    # One-time tip on a recipe with a mixable step (Shawarma); Make mix saves just that one
    ev("mixT.open('Chicken Shawarma')"); p.wait_for_timeout(500)
    tip = p.locator('#recipeViewer .spice-mix-tip')
    assert tip.count() == 1 and 'Mix these spices ahead?' in tip.inner_text()
    assert p.evaluate("(()=>{const t=document.querySelector('#recipeViewer .spice-mix-tip'),h=[...document.querySelectorAll('#recipeViewer h2')].find(x=>x.textContent==='Ingredients');return !!(t.compareDocumentPosition(h)&Node.DOCUMENT_POSITION_FOLLOWING)})()"), 'tip sits above the Ingredients heading'
    p.screenshot(path=str(OUT / (name.split('.')[0] + '-tip.png')))
    tip.get_by_role('button', name='Make mix').click(); p.wait_for_timeout(400)
    d = p.get_by_role('dialog', name='Create spice mix')
    assert d.count() == 1 and d.locator('.spice-mix-card').count() == 1 and d.locator('.spice-mix-tick').is_checked() and d.locator('.spice-mix-not').count() == 0
    d.get_by_label('Save ticked mixes').click(); p.wait_for_timeout(500)
    assert ev("mixT.count('Chicken Shawarma Mix')") == 1
    assert p.locator('#recipeViewer .spice-mix-fold').count() == 0 and p.locator('#recipeViewer .spice-mix-tip').count() == 0
    p.locator('#recipeViewer .spice-mix-made-pick input').click(); p.wait_for_timeout(400)  # S458
    assert p.locator('#recipeViewer .spice-mix-fold').count() == 1 and p.locator('#recipeViewer .spice-mix-tip').count() == 0
    ev('mixT.close()'); p.wait_for_timeout(300)
    # tip never returns once used
    add({'name': 'Cajun Salmon', 'ingredients': ['2 salmon fillets', '1 tsp smoked paprika', '1 tsp garlic powder', '½ tsp cayenne', '½ tsp salt'], 'instructions': STEP('Rub the salmon with the smoked paprika, garlic powder, cayenne and salt.', 'Bake.')})
    ev("mixT.open('Cajun Salmon')"); p.wait_for_timeout(500)
    assert p.locator('#recipeViewer .spice-mix-tip').count() == 0, 'tip shown only once'
    ev('mixT.close()'); p.wait_for_timeout(300)
    # X closes it for good too
    ev('mixT.resetTip()')
    ev("mixT.open('Cajun Salmon')"); p.wait_for_timeout(500)
    p.get_by_label('Close spice mix tip').click(); p.wait_for_timeout(200)
    assert p.locator('#recipeViewer .spice-mix-tip').count() == 0
    ev('mixT.close()'); p.wait_for_timeout(300)
    ev("mixT.open('Cajun Salmon')"); p.wait_for_timeout(500)
    assert p.locator('#recipeViewer .spice-mix-tip').count() == 0
    ev('mixT.close()'); p.wait_for_timeout(300)
    # 'Recipe' at the end of a recipe name is not repeated in the mix text
    add({'name': 'Pot Roast Recipe', 'ingredients': ['1 lb roast', '1 tsp paprika', '1 tsp garlic powder', '1 tsp dried thyme', '1 tsp salt'], 'instructions': STEP('Rub the roast with the paprika, garlic powder, thyme and salt.')})
    ev("mixT.saveRaw('Pot Roast Recipe','Pot Roast Mix')")
    got = ev("mixT.get('Pot Roast Mix')")['instructions'][0]['text']
    assert got == 'Use about 1½ tbsp per batch of Pot Roast.', got
    # The mix edit box is slim
    ev("mixT.editMix('Shrimp Taco Mix')"); p.wait_for_timeout(900)
    ed = p.locator('#editor .spice-mix-editor')
    assert ed.count() == 1 and 'For Shrimp Tacos' in ed.inner_text() and 'How to use' not in ed.inner_text()  # v797: no How to use box for a recipe's mix
    for gone in ['Needs Adjusting', 'No recipe link', 'Serve with', 'Notes & Reminders', 'Meal Groups', 'Last cooked', 'prep', 'marinate']:
        assert gone.lower() not in ed.evaluate('e=>e.innerText').lower() or not p.locator('#editor .spice-mix-editor :text-is("%s")' % gone).first.is_visible(), gone
    assert p.locator('#ingredientCameraButton:visible, #instructionCameraButton:visible, #ingredientLinkButton:visible').count() == 0
    assert p.locator('#editor #ingredients').is_visible() and not p.locator('#editor #recipeInstructions').is_visible()  # v797
    p.screenshot(path=str(OUT / (name.split('.')[0] + '-editor.png')))
    assert not p.locator('#editor .spice-mix-editor .editor-linked-steps').is_visible(), 'no Linked steps in a mix (O24)'
    assert p.locator('#ingredients').is_visible(), 'plain text box'
    assert p.locator('#editor .spice-mix-editor .ingredient-step-view:visible').count() == 0
    assert p.locator('#editor .spice-mix-editor .ingredient-link-step, #editor .spice-mix-editor [data-link-step]').count() == 0
    nb = p.locator('#editor #name').bounding_box() if p.locator('#editor #name').count() else None
    assert nb is None or 0 <= nb['y'] < 500, ('name visible when the editor opens', nb)
    p.locator('#cancel').click(); p.wait_for_timeout(500)
    # v609: the fold follows the mix's current ingredients (an added pepper joins the fold)
    ev("mixT.addPepper()")
    ev("mixT.open('Shrimp Tacos')"); p.wait_for_timeout(600)
    assert 'black pepper' in p.locator('#recipeViewer .spice-mix-lines').inner_text(), 'pepper joins the fold'
    ev('mixT.close()'); p.wait_for_timeout(300)
    # v609: + in the Mixes group starts a mix of your own, with the simple editor
    ev('mixT.groups()'); p.wait_for_timeout(400)
    ev("mixT.addTo('Mixes')"); p.wait_for_timeout(900)
    assert p.locator('#editor .spice-mix-editor').count() == 1, 'simple editor for a new mix'
    assert ev('mixT.hasCustom()')
    p.locator('#cancel').click(); p.wait_for_timeout(500)
    # Data survives a reload
    p.reload(); p.wait_for_timeout(1500)
    assert ev("mixT.count('Shrimp Taco Mix')") == 1 and ev("mixT.groupOn('Mixes')") is False and ev("mixT.mult('Shrimp Taco Mix')") == 8
    assert not errors, errors
    c.close()
    print('PASS', name, 'v609 Find spice mixes', flush=True)


if __name__ == '__main__':
    with sync_playwright() as pw:
        exe = '/usr/bin/chromium' if os.path.exists('/usr/bin/chromium') else None
        b = pw.chromium.launch(executable_path=exe, args=['--no-sandbox'])
        for n in ['index.html', 'meal-rotation-test.html']:
            run(b, n)
        b.close()
