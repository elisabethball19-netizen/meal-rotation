"""v468 Tidy up recipes: sections, duplicates (linked copies excluded), Not duplicates, delete + Undo, hide + Settings switch.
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
    f = p.evaluate('tidyT.f()')
    assert 'Tidy Placeholder' in f['empty'] and 'Tidy Only Ingredients' in f['noSteps'], f
    assert ['Korean Chix', 'Korean Roast Chicken Thighs'] in f['dups'], f['dups']
    assert ['Pinchos de Pollo a la Moi', 'Pinchos de Pollo ala Moi'] in f['dups'], f['dups']
    assert not any('Company Lasagna' in s and s.count('Company Lasagna') > 1 for s in f['dups'])
    # Menu row -> page
    p.evaluate('tidyT.groups()'); p.wait_for_timeout(300)
    p.get_by_label('More options for Meal Groups').first.click(); p.wait_for_timeout(200)
    p.get_by_role('button', name='Tidy up recipes').click(); p.wait_for_timeout(400)
    d = p.locator('.tidy-recipes-dialog')
    assert d.count() == 1 and 'Possible duplicates' in d.inner_text()
    # The list scrolls inside the page (phone-sized window, many rows)
    p.set_viewport_size({'width': 390, 'height': 760})
    for i in range(25):
        add({'name': 'Tidy Blank %02d' % i})
    p.evaluate("document.querySelector('.tidy-recipes-dialog .tidy-hide')"); p.locator('.tidy-recipes-dialog .tidy-name').first.hover()
    d = p.locator('.tidy-recipes-dialog')
    sc = p.evaluate("(()=>{const b=document.querySelector('.tidy-recipes-dialog .tidy-body');return [b.scrollHeight,b.clientHeight,getComputedStyle(b).overflowY]})()")
    assert sc[0] > sc[1] and sc[2] == 'auto', sc
    p.mouse.wheel(0, 3000); p.wait_for_timeout(300)
    assert p.evaluate("document.querySelector('.tidy-recipes-dialog .tidy-body').scrollTop") > 0
    d.locator('.tidy-dup-set').first.scroll_into_view_if_needed(); assert d.locator('.tidy-dup-set').first.is_visible()
    assert d.get_by_label('Close Tidy up recipes').is_visible()
    # Not duplicates removes the Pinchos set
    dup = d.locator('.tidy-dup-set').filter(has_text='Pinchos de Pollo ala Moi')
    dup.get_by_role('button', name='Not duplicates').click(); p.wait_for_timeout(400)
    d = p.locator('.tidy-recipes-dialog')
    assert d.locator('.tidy-dup-set').filter(has_text='Pinchos de Pollo ala Moi').count() == 0
    # Delete one, Undo brings it back
    assert d.locator('.tidy-bar').is_hidden()
    d.get_by_label('Select Tidy Placeholder').check()
    assert d.locator('.tidy-bar').is_visible()
    d.locator('.tidy-bar').get_by_role('button', name='Delete').click(); p.wait_for_timeout(300)
    dlg = p.locator('.recipe-delete-dialog'); dlg.get_by_label('Just cleaning up').check(); dlg.get_by_label('Confirm deletion').click(); p.wait_for_timeout(500)
    assert not p.evaluate("tidyT.has('Tidy Placeholder')")
    assert p.locator('.tidy-recipes-dialog').count() == 1
    assert 'Tidy Placeholder' not in p.locator('.tidy-recipes-dialog').inner_text()
    # Tap a name: recipe opens over the page; Back returns to the page
    p.locator('.tidy-recipes-dialog .tidy-name').filter(has_text='Korean Chix').click(); p.wait_for_timeout(500)
    assert p.locator('#recipeViewer').count() == 1 and p.locator('.tidy-recipes-dialog').is_hidden()
    p.go_back(); p.wait_for_timeout(700)
    assert p.locator('#recipeViewer').count() == 0, 'viewer closed'
    assert p.locator('.tidy-recipes-dialog').is_visible(), 'tidy page back'
    assert p.locator('.master-categories').count() == 1
    # Hide: confirm, row gone; Settings switch brings it back
    p.locator('.tidy-recipes-dialog').get_by_role('button', name='Hide Tidy up recipes').click(); p.wait_for_timeout(200)
    conf = p.get_by_role('dialog', name='Hide Tidy up recipes?')
    assert 'Settings' in conf.inner_text()
    conf.get_by_label('Hide Tidy up recipes').click(); p.wait_for_timeout(300)
    assert p.locator('.tidy-recipes-dialog').count() == 0
    p.get_by_label('More options for Meal Groups').first.click(); p.wait_for_timeout(200)
    assert p.get_by_role('button', name='Tidy up recipes').count() == 0
    p.keyboard.press('Escape'); p.wait_for_timeout(200)
    p.evaluate("()=>{const s=document.querySelector('.meal-options-compact');s?.closest('[role=dialog]')?.querySelector('button')?.click()}")
    assert p.evaluate("localStorage.getItem('mealRotationTidyShownV1')") == 'off'
    p.locator('#settings').click(); p.wait_for_timeout(400)
    sw = p.locator('.tidy-setting input.preference-switch')
    assert sw.count() == 1, (sw.count(), p.evaluate("document.querySelectorAll('[role=dialog]').length"))
    assert not sw.is_checked()
    assert p.evaluate("(()=>{const i=document.querySelector('.tidy-setting input');return i.parentElement.classList.contains('preference-switch-control')})()")
    assert not errors, errors
    c.close()
    print('PASS', name, 'v468 Tidy up recipes', flush=True)


if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
        for n in ['index.html', 'meal-rotation-test.html']:
            run(b, n)
        b.close()
