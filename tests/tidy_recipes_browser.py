"""v940 Tidy up recipes: a page of jobs, a page per job; delete / Merge / Not duplicates with Undo; Back and recipe round trip.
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
    # v940: menu row -> a full page of jobs with counts; each job is its own page
    undo = lambda: p.evaluate('hwi.undo()')
    def start():
        p.get_by_label('More options for Meal Groups').first.click(); p.wait_for_timeout(200)
        assert p.get_by_role('button', name='Find spice mixes').count() == 0, 'moved into Tidy'
        p.get_by_role('button', name='Tidy up recipes').click(); p.wait_for_timeout(300)
    def job(key):
        p.locator('.tidy-job[data-job=%s]' % key).click(); p.wait_for_timeout(250); return p.locator('.tidy-page').last
    count = lambda key: int(p.locator('.tidy-job[data-job=%s] .tidy-job-count' % key).inner_text())
    toast = p.locator('.serving-undo-toast')
    for i in range(25):
        add({'name': 'Tidy Blank %02d' % i})
    p.evaluate('tidyT.groups()'); p.wait_for_timeout(300); start()
    main = p.locator('.tidy-page'); box = main.locator('> div').bounding_box(); vp = p.viewport_size
    assert main.count() == 1 and box['x'] == 0 and box['y'] == 0 and box['width'] == vp['width'] and box['height'] == vp['height'], box
    assert count('dups') == len(p.evaluate('tidyT.f()')['dups']) and count('empty') >= 26 and 'Group ideas' not in main.inner_text()
    assert main.locator('.tidy-undo').get_attribute('aria-disabled') == 'true'
    # Just a name: scrolls inside the page; trash deletes at once with Undo; the count behind follows
    d = job('empty'); before = p.evaluate("tidyT.f()")['empty']; n = len(before)
    sc = d.locator('.tidy-body').evaluate('b=>[b.scrollHeight,b.clientHeight,getComputedStyle(b).overflowY]'); assert sc[0] > sc[1] and sc[2] == 'auto', sc
    d.get_by_label('Delete Tidy Blank 20').click(); p.wait_for_timeout(200); spot = d.locator('.tidy-body').evaluate('b=>b.scrollTop')
    assert not p.evaluate("tidyT.has('Tidy Blank 20')") and spot > 0 and 'Deleted Tidy Blank 20' in toast.inner_text()
    assert p.locator('.tidy-page').count() == 2 and count('empty') == n - 1
    toast.get_by_role('button', name='Undo').click(); p.wait_for_timeout(200)
    assert p.evaluate("tidyT.has('Tidy Blank 20')") and toast.count() == 0 and count('empty') == n and abs(d.locator('.tidy-body').evaluate('b=>b.scrollTop') - spot) < 60
    # The Undo icon goes back step by step, newest first
    for x in ('01', '02'): d.get_by_label('Delete Tidy Blank ' + x).click(); p.wait_for_timeout(150)
    d.get_by_label('Undo the last tidy change').click(); p.wait_for_timeout(200)
    assert p.evaluate("tidyT.has('Tidy Blank 02')") and not p.evaluate("tidyT.has('Tidy Blank 01')")
    d.get_by_label('Undo the last tidy change').click(); p.wait_for_timeout(200)
    assert p.evaluate("tidyT.has('Tidy Blank 01')") and d.locator('.tidy-undo').get_attribute('aria-disabled') == 'true'
    d.locator('.tidy-undo').evaluate('b=>b.click()'); assert len(p.evaluate("tidyT.f()")['empty']) == n, 'nothing left to undo'
    p.go_back(); p.wait_for_timeout(250); assert p.locator('.tidy-page').count() == 1, 'Back goes to the first page'
    # Duplicates: identical first; similar ones list what differs, matched lines left out
    d = job('dups'); sets = d.locator('.tidy-dup-set')
    assert sets.first.locator('.tidy-badge').inner_text() == 'Identical' and sets.first.locator('.tidy-diff').count() == 0
    ms = sets.filter(has_text='Lemon Chicken Bake'); diff = ms.locator('.tidy-diff').inner_text()
    assert ms.count() == 1 and 'Only in the first' in diff and 'white wine' in diff and 'olive oil' in diff and 'capers' not in diff, diff
    # Not duplicates, with Undo
    pin = d.locator('.tidy-dup-set').filter(has_text='Pinchos de Pollo ala Moi')
    pin.get_by_role('button', name='Not duplicates').click(); p.wait_for_timeout(200); assert pin.count() == 0
    toast.get_by_role('button', name='Undo').click(); p.wait_for_timeout(200); assert pin.count() == 1
    pin.get_by_role('button', name='Not duplicates').click(); p.wait_for_timeout(200)
    # Merge: asks which is the default; nothing goes to the bin; Undo splits them again
    bin_n = "(JSON.parse(localStorage.getItem('mealRotationDeletedRecipesV1')||'[]')).length"; bin_before = p.evaluate(bin_n)
    def merge():
        ms.get_by_role('button', name='Merge').click(); p.wait_for_timeout(250)
        md = p.get_by_role('dialog', name='Merge into one recipe'); assert md.get_by_role('radio').count() == 2
        md.get_by_label('Lemon Chicken Bake (dairy free) ·', exact=False).first.check(); md.get_by_label('Merge recipes').click(); p.wait_for_timeout(400)
        assert p.evaluate("tidyT.count('Lemon Chicken Bake')") == 0 and p.evaluate("tidyT.count('Lemon Chicken Bake (dairy free)')") == 1
    merge(); toast.get_by_role('button', name='Undo').click(); p.wait_for_timeout(250)
    assert p.evaluate("tidyT.count('Lemon Chicken Bake')") == 1 and ms.count() == 1
    merge(); merged = p.evaluate("tidyT.get('Lemon Chicken Bake (dairy free)')")
    assert merged['aiAltVersion']['kind'] == 'original' and merged['aiAltVersion'].get('merged') is True and 'white wine' in merged['aiAltVersion']['ingredients'][-1], merged.get('aiAltVersion')
    assert 'olive oil' in merged['ingredients'][-1] and p.evaluate(bin_n) == bin_before
    # Tap a name: the recipe opens; its editor is never covered; Back returns to the same page and spot
    d.locator('.tidy-name').filter(has_text='Korean Chix').scroll_into_view_if_needed(); spot = d.locator('.tidy-body').evaluate('b=>[b.scrollTop,b.scrollHeight-b.clientHeight]')
    d.locator('.tidy-name').filter(has_text='Korean Chix').click(); p.wait_for_timeout(600)
    assert p.locator('#recipeViewer').count() == 1 and p.locator('.tidy-page').count() == 0
    p.get_by_label('Show recipe tools').first.click(); p.wait_for_timeout(300)
    p.get_by_label('Edit Recipe', exact=True).first.click(); p.wait_for_timeout(900)
    assert p.locator('.tidy-page').count() == 0 and p.locator('#editor .editor').count() == 1
    assert p.evaluate("[...document.body.children].filter(x=>x.inert).length") == 0, 'nothing blocked while editing'
    p.locator('#cancel').click(); p.wait_for_timeout(700); assert p.locator('#recipeViewer').count() == 1
    p.go_back(); p.wait_for_timeout(900)
    d = p.locator('.tidy-page').last
    assert p.locator('#recipeViewer').count() == 0 and p.locator('.tidy-page').count() == 2 and d.get_attribute('aria-label') == 'Possible duplicates'
    now = d.locator('.tidy-body').evaluate('b=>b.scrollTop'); assert abs(now - spot[0]) < 4, ('same spot', spot, now)
    # earlier changes can still be undone after looking at a recipe
    d.locator('.tidy-undo').click(); p.wait_for_timeout(250); assert p.evaluate("tidyT.count('Lemon Chicken Bake')") == 1
    d.locator('.tidy-back').click(); p.wait_for_timeout(250); assert p.locator('.tidy-page').count() == 1
    # Spice mixes open as a page too, and leaving asks nothing even after changes
    d = job('empty'); d.get_by_label('Delete Tidy Placeholder').click(); p.wait_for_timeout(200)
    p.go_back(); p.wait_for_timeout(250); p.go_back(); p.wait_for_timeout(300)
    assert p.locator('.tidy-page').count() == 0 and p.get_by_role('dialog').count() == 0 and p.locator('.master-categories').count() == 1
    assert not p.evaluate("tidyT.has('Tidy Placeholder')"); undo(); p.wait_for_timeout(200); assert p.evaluate("tidyT.has('Tidy Placeholder')"), "the app's own Undo works after leaving"
    assert p.evaluate("[...document.body.children].filter(x=>x.inert).length") == 0
    assert not errors, errors
    c.close()
    print('PASS', name, 'v940 Tidy up recipes', flush=True)


if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
        for n in ['index.html', 'meal-rotation-test.html']:
            run(b, n)
        b.close()
