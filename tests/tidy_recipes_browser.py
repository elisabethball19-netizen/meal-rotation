"""v475 Tidy up recipes: checkbox rows; bar Delete / Merge / Not duplicates (two ticked in one set); simple merge step; delete + Undo.
Run: python3 tests/tidy_recipes_browser.py"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402
import how_was_it_browser  # noqa: E402,F401

sb.fixture.HOOK += r'''window.tidyT={
 add:o=>{const m={id:id++,cat:o.cat||cats[0],rotation:false,recipeStatus:'up-next',ingredients:[],instructions:[],...o};meals.push(m);persist();return m.id},
 f:()=>{const f=tidyFindings();return {empty:f.empty.map(m=>m.name),noSteps:f.noSteps.map(m=>m.name),dups:f.duplicates.map(s=>s.map(m=>m.name).sort())}},
 refresh:()=>{},
 groups:()=>{showTop=false;groceryTabActive=false;aiTabActive=false;allMealsActive=false;render()},
 has:n=>meals.some(m=>m.name===n),
 get:n=>JSON.parse(JSON.stringify(meals.find(m=>m.name===n)||null)),
 count:n=>meals.filter(m=>m.name===n).length,
 order:()=>masterRecipeOrder(meals.find(m=>m.name==='Lemon Chicken Bake (dairy free)').cat).map(m=>m.name),
 unmerge:n=>{const m=meals.find(x=>x.name===n);try{return unmergeRecipeVersion(m)}catch(e){return 'ERR '+e.message}},
 linked:()=>{const a={id:id++,cat:cats[0],name:'Company Lasagna',linkGroup:'lg-t',ingredients:['noodles','cheese','sauce','beef'],instructions:[{type:'step',text:'Bake.'}]};meals.push(a,{...a,id:id++,cat:cats[1]||cats[0]});persist()}
};'''
ING = ['2 lb chicken thighs', '1 cup soy sauce', '3 cloves garlic', '1 tbsp ginger', '2 tbsp honey', '1 tsp sesame oil']


def run(browser, name):
    c, p, errors, prefix = sb.open_page(browser, name)
    add = lambda o: p.evaluate('o=>tidyT.add(o)', o)
    add({'name': 'Tidy Placeholder'})
    add({'name': 'Tidy Only Ingredients', 'ingredients': ['1 cup rice']})
    step = [{'type': 'step', 'text': 'Cook it.'}]
    add({'name': 'Korean Chix', 'ingredients': ING, 'instructions': step})
    add({'name': 'Korean Roast Chicken Thighs', 'ingredients': ING[:5] + ['salt'], 'instructions': step})
    add({'name': 'Pinchos de Pollo ala Moi', 'ingredients': ['1 lb chicken'], 'instructions': step})
    add({'name': 'Pinchos de Pollo a la Moi', 'ingredients': ['2 lb pork'], 'instructions': step})
    # linked copies of one recipe are not duplicates
    p.evaluate('tidyT.linked()')
    sd = ['500 g bread flour', '350 g water', '100 g starter', '10 g salt', '1 tsp honey']
    for n in ['Easy Sourdough Bread', 'Overnight Sourdough Bread Recipe', 'Sourdough sandwich bread', 'Chocolate Sourdough Bread']:
        add({'name': n, 'ingredients': sd[:4] + ['2 tbsp cocoa'] if 'Choc' in n else sd, 'instructions': step})
    for n, ing in [('Cheesy Chicken Casserole', ['chicken', 'cheddar', 'cream of chicken soup', 'rice', 'broccoli']), ('Stuffing chicken casserole', ['chicken', 'stuffing mix', 'sour cream', 'celery', 'peas']), ('Chicken Casserole (Chicken Gloria)', ['chicken', 'mushrooms', 'swiss cheese', 'wine', 'cream'])]:
        add({'name': n, 'ingredients': ing, 'instructions': step})
    add({'name': 'Lemon Chicken Bake', 'ingredients': ['2 chicken breasts', '1 lemon', 'thyme', 'capers', 'white wine'], 'instructions': [{'type': 'step', 'text': 'Bake original.'}]})
    add({'name': 'Lemon Chicken Bake (dairy free)', 'ingredients': ['2 chicken breasts', '1 lemon', 'thyme', 'capers', 'olive oil'], 'instructions': [{'type': 'step', 'text': 'Bake updated.'}]})
    f = p.evaluate('tidyT.f()')
    assert not any(len(x) > 2 for x in f['dups']), f['dups']
    assert not any(any('Casserole' in n for n in x) for x in f['dups']), f['dups']
    assert not any(sum('Sourdough' in n for n in x) > 1 and any('Easy' in n for n in x) and any('Overnight' in n for n in x) for x in f['dups']), f['dups']
    assert 'Tidy Placeholder' in f['empty'] and 'Tidy Only Ingredients' in f['noSteps'], f
    assert ['Korean Chix', 'Korean Roast Chicken Thighs'] in f['dups'], f['dups']
    assert ['Pinchos de Pollo a la Moi', 'Pinchos de Pollo ala Moi'] in f['dups'], f['dups']
    assert not any('Company Lasagna' in s and s.count('Company Lasagna') > 1 for s in f['dups'])
    for _ in range(2):
        add({'name': 'Twin Soup', 'ingredients': ['1 cup lentils', '2 carrots', '1 onion', '2 cups broth', '1 tsp salt'], 'instructions': step})
    # Menu row -> page
    p.evaluate('tidyT.groups()'); p.wait_for_timeout(300)
    p.get_by_label('More options for Meal Groups').first.click(); p.wait_for_timeout(200)
    p.get_by_role('button', name='Tidy up recipes').click(); p.wait_for_timeout(400)
    d = p.locator('.tidy-recipes-dialog')
    assert d.count() == 1 and 'Possible duplicates' in d.inner_text()
    heads = d.locator('.tidy-section-head')
    assert heads.count() >= 3 and all(heads.nth(i).get_attribute('aria-expanded') == 'false' for i in range(heads.count()))
    assert d.locator('.tidy-row:visible').count() == 0, 'all sections start closed'
    heads.nth(2).click(); assert heads.nth(2).get_attribute('aria-expanded') == 'true' and d.locator('.tidy-dup-set').first.is_visible()
    heads.nth(0).click(); assert d.locator('.tidy-row:visible').count() > 0
    # The list scrolls inside the page (phone-sized window, many rows)
    p.set_viewport_size({'width': 390, 'height': 760})
    for i in range(25):
        add({'name': 'Tidy Blank %02d' % i})
    d = p.locator('.tidy-recipes-dialog')
    sc = p.evaluate("(()=>{const b=document.querySelector('.tidy-recipes-dialog .tidy-body');return [b.scrollHeight,b.clientHeight,getComputedStyle(b).overflowY]})()")
    assert sc[0] > sc[1] and sc[2] == 'auto', sc
    p.mouse.wheel(0, 3000); p.wait_for_timeout(300)
    assert p.evaluate("document.querySelector('.tidy-recipes-dialog .tidy-body').scrollTop") > 0
    d.locator('.tidy-dup-set').first.scroll_into_view_if_needed(); assert d.locator('.tidy-dup-set').first.is_visible()
    assert d.get_by_label('Close Tidy up recipes').is_visible()
    # Identical vs Similar labels, identical first
    sets = d.locator('.tidy-dup-set')
    assert sets.first.locator('.tidy-badge').inner_text() == 'Identical', sets.first.inner_text()
    assert 'Similar' in d.inner_text()
    # Not duplicates removes the Pinchos set
    dup = d.locator('.tidy-dup-set').filter(has_text='Pinchos de Pollo ala Moi')
    dup.get_by_role('button', name='Not duplicates').click(); p.wait_for_timeout(400)
    d = p.locator('.tidy-recipes-dialog')
    assert d.locator('.tidy-dup-set').filter(has_text='Pinchos de Pollo ala Moi').count() == 0
    # Trash deletes immediately (no checkbox, no bar, no confirmation)
    assert d.locator('.tidy-bar').count() == 0 and d.locator('input.check').count() == 0
    d.get_by_label('Delete Tidy Placeholder').click(); p.wait_for_timeout(500)
    assert not p.evaluate("tidyT.has('Tidy Placeholder')")
    assert p.locator('.tidy-recipes-dialog').count() == 1 and 'Tidy Placeholder' not in p.locator('.tidy-recipes-dialog').inner_text()
    # Merge: default question only after tapping Merge; no bin entry for the merged-away recipe
    d = p.locator('.tidy-recipes-dialog')
    ms = d.locator('.tidy-dup-set').filter(has_text='Lemon Chicken Bake')
    assert ms.count() == 1 and 'default' not in ms.inner_text().lower()
    bin_before = p.evaluate("(JSON.parse(localStorage.getItem('mealRotationDeletedRecipesV1')||'[]')).length")
    ms.get_by_role('button', name='Merge').click(); p.wait_for_timeout(300)
    md = p.get_by_role('dialog', name='Merge into one recipe')
    assert md.get_by_role('radio').count() == 2 and 'Which one do you want as your default?' in md.inner_text() and '30 days' not in md.inner_text()
    md.get_by_label('Lemon Chicken Bake (dairy free) ·', exact=False).first.check()
    md.get_by_label('Merge recipes').click(); p.wait_for_timeout(600)
    assert p.evaluate("tidyT.count('Lemon Chicken Bake')") == 0 and p.evaluate("tidyT.count('Lemon Chicken Bake (dairy free)')") == 1
    merged = p.evaluate("tidyT.get('Lemon Chicken Bake (dairy free)')")
    assert merged['aiAltVersion']['kind'] == 'original' and merged['aiAltVersion'].get('merged') is True and 'white wine' in merged['aiAltVersion']['ingredients'][-1], merged.get('aiAltVersion')
    assert 'olive oil' in merged['ingredients'][-1]
    bin_after = p.evaluate("(JSON.parse(localStorage.getItem('mealRotationDeletedRecipesV1')||'[]')).length")
    assert bin_after == bin_before, ('merge adds nothing to the bin', bin_before, bin_after)
    # Unmerge from the viewer's version dialog; one Undo re-merges
    p.evaluate("tidyT.unmerge('Lemon Chicken Bake (dairy free)')"); p.wait_for_timeout(300)
    assert p.evaluate("tidyT.count('Lemon Chicken Bake')") == 1 and p.evaluate("tidyT.get('Lemon Chicken Bake (dairy free)')").get('aiAltVersion') is None, 'unmerge makes two recipes'
    ordr = p.evaluate('tidyT.order()'); i = ordr.index('Lemon Chicken Bake')
    assert i < len(ordr) - 1 and ordr[i + 1] > 'Lemon Chicken Bake', ('placed before the next alphabetical recipe, not at the bottom', ordr)
    p.evaluate('hwi.undo()'); p.wait_for_timeout(300)
    assert p.evaluate("tidyT.count('Lemon Chicken Bake')") == 0 and p.evaluate("tidyT.get('Lemon Chicken Bake (dairy free)')").get('aiAltVersion'), 'Undo re-merges'
    # Tap a name: recipe opens over the page; Back returns to the page
    p.locator('.tidy-recipes-dialog .tidy-name').filter(has_text='Korean Chix').click(); p.wait_for_timeout(500)
    assert p.locator('#recipeViewer').count() == 1 and p.locator('.tidy-recipes-dialog').is_hidden()
    # Edit pencil in the recipe: the editor opens, the Tidy page does NOT pop up over it
    p.get_by_label('Show recipe tools').first.click(); p.wait_for_timeout(300)
    p.get_by_label('Edit Recipe', exact=True).first.click(); p.wait_for_timeout(1200)
    assert p.locator('.tidy-recipes-dialog').is_hidden(), 'tidy page must stay hidden while editing'
    assert p.locator('#editor .editor').count() == 1, 'editor open'
    assert p.evaluate("[...document.body.children].filter(x=>x.inert).length") == 0, 'nothing blocked while editing'
    p.locator('#cancel').click(); p.wait_for_timeout(900)
    assert p.locator('#recipeViewer').count() == 1, 'recipe returns after editing'
    assert p.locator('.tidy-recipes-dialog').is_hidden()
    p.go_back(); p.wait_for_timeout(700)
    assert p.locator('#recipeViewer').count() == 0, 'viewer closed'
    assert p.locator('.tidy-recipes-dialog').is_visible(), 'tidy page back'
    assert p.locator('.tidy-recipes-dialog .tidy-dup-set').first.is_visible(), 'open sections kept'
    assert p.locator('.master-categories').count() == 1
    # X after changes asks first: Keep returns; Undo changes puts Tidy's own changes back; check closes without a prompt
    t = p.locator('.tidy-recipes-dialog')
    # (the unmerge/Undo above acted like an outside edit, so Tidy's baseline restarted; do one new Tidy action)
    t.get_by_label('Delete Tidy Blank 00').click(); p.wait_for_timeout(500)
    assert not p.evaluate("tidyT.has('Tidy Blank 00')")
    t.get_by_label('Close Tidy up recipes').click(); p.wait_for_timeout(300)
    q = p.get_by_role('dialog', name='Undo the changes you made here?'); assert q.count() == 1
    q.get_by_role('button', name='Keep changes').click(); p.wait_for_timeout(300)
    assert p.locator('.tidy-recipes-dialog').is_visible(), 'Keep returns to Tidy'
    p.go_back(); p.wait_for_timeout(400)
    assert p.get_by_role('dialog', name='Undo the changes you made here?').count() == 1, 'Back asks too'
    p.get_by_role('button', name='Undo changes').click(); p.wait_for_timeout(700)
    assert p.locator('.tidy-recipes-dialog').count() == 0
    assert p.evaluate("tidyT.has('Tidy Blank 00')"), 'deleted recipe is back'
    assert not p.evaluate("tidyT.has('Tidy Placeholder')"), 'changes before an outside edit are not undone'
    # Always in the menu; no changes -> check closes silently
    p.get_by_label('More options for Meal Groups').first.click(); p.wait_for_timeout(200)
    p.get_by_role('button', name='Tidy up recipes').click(); p.wait_for_timeout(400)
    p.get_by_label('Done tidying: keep changes').click(); p.wait_for_timeout(300)
    assert p.locator('.tidy-recipes-dialog').count() == 0 and p.get_by_role('dialog', name='Undo the changes you made here?').count() == 0
    assert not errors, errors
    c.close()
    print('PASS', name, 'v480 Tidy up recipes', flush=True)


if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
        for n in ['index.html', 'meal-rotation-test.html']:
            run(b, n)
        b.close()
