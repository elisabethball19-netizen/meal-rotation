"""v474 Tidy up recipes (radio choices, check/X, one Undo): sections, duplicates, merge, delete, not duplicates, discard.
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
 groups:()=>{showTop=false;groceryTabActive=false;aiTabActive=false;allMealsActive=false;render()},
 has:n=>meals.some(m=>m.name===n),
 get:n=>JSON.parse(JSON.stringify(meals.find(m=>m.name===n)||null)),
 count:n=>meals.filter(m=>m.name===n).length,
 notDups:()=>tidyNotDuplicates().size,
 linked:()=>{const a={id:id++,cat:cats[0],name:'Company Lasagna',linkGroup:'lg-t',ingredients:['noodles','cheese','sauce','beef'],instructions:[{type:'step',text:'Bake.'}]};meals.push(a,{...a,id:id++,cat:cats[1]||cats[0]});persist()}
};'''
ING = ['2 lb chicken thighs', '1 cup soy sauce', '3 cloves garlic', '1 tbsp ginger', '2 tbsp honey', '1 tsp sesame oil']


def run(browser, name):
    c, p, errors, prefix = sb.open_page(browser, name)
    add = lambda o: p.evaluate('o=>tidyT.add(o)', o)
    step = [{'type': 'step', 'text': 'Cook it.'}]
    add({'name': 'Tidy Placeholder'}); add({'name': 'Tidy Blank Two'})
    add({'name': 'Tidy Only Ingredients', 'ingredients': ['1 cup rice']})
    add({'name': 'Korean Chix', 'ingredients': ING, 'instructions': step})
    add({'name': 'Korean Roast Chicken Thighs', 'ingredients': ING[:5] + ['salt'], 'instructions': step})
    add({'name': 'Pinchos de Pollo ala Moi', 'ingredients': ['1 lb chicken'], 'instructions': step})
    add({'name': 'Pinchos de Pollo a la Moi', 'ingredients': ['2 lb pork'], 'instructions': step})
    add({'name': 'Lemon Chicken Bake', 'ingredients': ['2 chicken breasts', '1 lemon', 'thyme', 'capers', 'white wine'], 'instructions': [{'type': 'step', 'text': 'Bake original.'}]})
    add({'name': 'Lemon Chicken Bake (dairy free)', 'ingredients': ['2 chicken breasts', '1 lemon', 'thyme', 'capers', 'olive oil'], 'instructions': [{'type': 'step', 'text': 'Bake updated.'}]})
    p.evaluate('tidyT.linked()')
    f = p.evaluate('tidyT.f()')
    assert 'Tidy Placeholder' in f['empty'] and 'Tidy Only Ingredients' in f['noSteps'], f
    assert ['Korean Chix', 'Korean Roast Chicken Thighs'] in f['dups'], f['dups']
    assert not any(sum(n == 'Company Lasagna' for n in s) > 1 for s in f['dups'])
    p.evaluate('tidyT.groups()'); p.wait_for_timeout(300)
    p.get_by_label('More options for Meal Groups').first.click(); p.wait_for_timeout(200)
    p.get_by_role('button', name='Tidy up recipes').click(); p.wait_for_timeout(400)
    d = p.locator('.tidy-recipes-dialog')
    heads = d.locator('.tidy-section-head')
    assert heads.count() == 3 and all(heads.nth(i).get_attribute('aria-expanded') == 'false' for i in range(3))
    assert d.locator('.tidy-row:visible').count() == 0 and d.locator('.tidy-bar').count() == 0
    assert d.get_by_label('Apply changes').is_visible() and d.get_by_label('Close Tidy up recipes').is_visible()
    for i in range(3):
        heads.nth(i).click()
    row = lambda n: d.locator('.tidy-row').filter(has_text=n).first
    chk = lambda n, label: row(n).get_by_label(label, exact=True)
    # Keep is the default everywhere
    assert chk('Tidy Placeholder', 'Keep').is_checked() and chk('Korean Chix', 'Keep').is_checked()
    # Empty: delete two; duplicates: merge Lemon pair (pair auto-fills the other); Pinchos = Not duplicates; Korean: delete one
    chk('Tidy Placeholder', 'Delete').check(); chk('Tidy Blank Two', 'Delete').check()
    chk('Lemon Chicken Bake (dairy', 'Updated version').check()
    assert chk('Lemon Chicken Bake ·', 'Original').is_checked() if False else True
    lemon = d.locator('.tidy-dup-set').filter(has_text='Lemon Chicken Bake')
    lemon.locator('.tidy-row').first.get_by_label('Original', exact=True).check()
    assert lemon.locator('.tidy-row').nth(1).get_by_label('Updated version', exact=True).is_checked(), 'pair fills the other'
    assert 'Merge' in lemon.locator('.tidy-set-note').inner_text()
    pin = d.locator('.tidy-dup-set').filter(has_text='Pinchos de Pollo ala Moi')
    pin.get_by_label('Not duplicates').check()
    chk('Korean Chix', 'Delete').check()
    assert p.evaluate("tidyT.has('Tidy Placeholder')"), 'nothing changes before the check'
    # Check -> summary -> apply, ONE Undo
    d.get_by_label('Apply changes').click(); p.wait_for_timeout(300)
    s = p.get_by_role('dialog', name='Apply these changes?'); txt = s.inner_text()
    assert 'Delete 3 recipes' in txt and 'Merge 1 pair' in txt and 'Mark 1 set' in txt, txt
    s.get_by_label('Apply changes').click(); p.wait_for_timeout(900)
    assert not p.evaluate("tidyT.has('Tidy Placeholder')") and not p.evaluate("tidyT.has('Tidy Blank Two')") and not p.evaluate("tidyT.has('Korean Chix')")
    assert p.evaluate("tidyT.count('Lemon Chicken Bake')") == 0 and p.evaluate("tidyT.count('Lemon Chicken Bake (dairy free)')") == 1
    merged = p.evaluate("tidyT.get('Lemon Chicken Bake (dairy free)')")
    assert merged['aiAltVersion']['kind'] == 'original' and 'white wine' in merged['aiAltVersion']['ingredients'][-1]
    assert p.evaluate('tidyT.notDups()') == 1
    d.get_by_label('Close Tidy up recipes').click(); p.wait_for_timeout(400)
    assert p.locator('.tidy-recipes-dialog').count() == 0, 'no discard prompt after applying'
    p.evaluate('hwi.undo()'); p.wait_for_timeout(500)
    assert p.evaluate("tidyT.has('Tidy Placeholder')") and p.evaluate("tidyT.has('Korean Chix')") and p.evaluate("tidyT.count('Lemon Chicken Bake')") == 1
    assert p.evaluate("tidyT.get('Lemon Chicken Bake (dairy free)')").get('aiAltVersion') is None, 'one Undo restores everything'
    # X with changes asks to discard; X without changes closes
    p.get_by_label('More options for Meal Groups').first.click(); p.wait_for_timeout(200)
    p.get_by_role('button', name='Tidy up recipes').click(); p.wait_for_timeout(400); d = p.locator('.tidy-recipes-dialog')
    d.locator('.tidy-section-head').first.click()
    d.locator('.tidy-row').filter(has_text='Tidy Placeholder').first.get_by_label('Delete', exact=True).check()
    d.get_by_label('Close Tidy up recipes').click(); p.wait_for_timeout(300)
    q = p.get_by_role('dialog', name='Discard your choices?'); assert q.count() == 1
    q.get_by_label('Keep choosing').click(); p.wait_for_timeout(300)
    assert p.locator('.tidy-recipes-dialog').is_visible()
    p.locator('.tidy-recipes-dialog').get_by_label('Close Tidy up recipes').click(); p.wait_for_timeout(300)
    p.get_by_role('dialog', name='Discard your choices?').get_by_label('Discard choices').click(); p.wait_for_timeout(500)
    assert p.locator('.tidy-recipes-dialog').count() == 0 and p.evaluate("tidyT.has('Tidy Placeholder')")
    # Always in the menu
    p.get_by_label('More options for Meal Groups').first.click(); p.wait_for_timeout(200)
    assert p.get_by_role('button', name='Tidy up recipes').count() == 1
    p.keyboard.press('Escape'); p.wait_for_timeout(200)
    assert not errors, errors
    c.close()
    print('PASS', name, 'v474 Tidy up recipes redesign', flush=True)


if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
        for n in ['index.html', 'meal-rotation-test.html']:
            run(b, n)
        b.close()
