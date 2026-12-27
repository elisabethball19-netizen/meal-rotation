"""v617/v618: "Add to groceries" on the expanded meal card (Groups view) and on each mix row: staples unticked, the rest ticked, scaled,
added as Additional items. The Mixes group sections have no triple dot. Screenshots in /tmp/v617. Run: python3 tests/v617_add_groceries_browser.py"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402
OUT = Path('/tmp/v617'); OUT.mkdir(parents=True, exist_ok=True)
sb.fixture.HOOK += r'''window.ag={
 add:o=>{const m={id:id++,cat:o.cat||cats[0],rotation:true,ingredients:[],instructions:[],...o};meals.push(m);persist();return m.id},
 groups:()=>{showTop=false;groceryTabActive=false;aiTabActive=false;allMealsActive=false;render()},
 cat0:()=>cats[0],
 long:()=>{const a=meals.find(m=>m.name==='Shrimp Taco Mix');meals.push({...structuredClone(a),id:9001,name:'Blackened fish seasoning mix with a name that wraps onto two lines',rotation:false,recipeStatus:'up-next'});persist();renderList();return true},
 mix:()=>{const id=ag.add({name:'Shrimp Tacos',cat:'Mains',ingredients:['1 lb shrimp','1 tsp chili powder','1 tsp ground cumin','½ tsp garlic powder','½ tsp smoked paprika','½ tsp salt'],instructions:[{type:'step',text:'Toss with chili powder, cumin, garlic powder, smoked paprika and salt.'}]});saveSpiceMixes([{cand:spiceMixCandidate(meals.find(m=>m.id===id)),name:'Shrimp Taco Mix'}]);return true},
 items:()=>manualGroceryItems().map(i=>[i.text,i.checked])
};'''


def run(browser, name):
    tag = name.split('.')[0]
    c, p, errors, prefix = sb.open_page(browser, name)
    ev = p.evaluate
    g = ev('ag.cat0()')
    ev('o=>ag.add(o)', {'name': 'Moscow Mule', 'cat': g, 'ingredients': ['2 oz vodka', '½ oz lime juice', '4 oz ginger beer', '1 tsp salt', 'mint leaves, fresh']})
    ev('ag.groups()'); p.wait_for_timeout(700)
    card = p.locator('.master-category-card[data-category="%s"]' % g)
    if not card.locator('.master-category-title').first.is_visible():
        p.locator('.master-group-section-name', has_text='Other meal groups').first.click(); p.wait_for_timeout(500)
    card.locator('.master-category-title').first.click(); p.wait_for_timeout(500)
    row = card.locator('.master-category-meal', has_text='Moscow Mule')
    row.locator('.group-recipe-toggle').first.click(); p.wait_for_timeout(500)
    # v823 (S181): no One-time add; Groceries has 'Add to shopping list now' for a recipe that is not planned
    assert row.get_by_label('One-time add').count() == 0, 'no One-time add on the card'
    p.screenshot(path=str(OUT / (tag + '-card.png')))
    before = ev("localStorage.getItem('mealRotationSelectedIngredientsV1')")
    row.get_by_role('button', name='Groceries').first.click(); p.wait_for_timeout(600)
    d = p.locator('[role=dialog][aria-label="Edit groceries"]').last
    add_now = d.get_by_label('Add to shopping list now')
    assert add_now.count() == 1, 'Add now in Edit groceries'
    sw = lambda t: d.get_by_label('Include ' + t)
    on = {t: sw(t).is_checked() for t in ['2 oz vodka', '½ oz lime juice', '4 oz ginger beer', '1 tsp salt', 'mint leaves, fresh']}
    assert on == {'2 oz vodka': True, '½ oz lime juice': True, '4 oz ginger beer': True, '1 tsp salt': False, 'mint leaves, fresh': True}, on
    sizes = [round(d.locator('button[aria-label="%s"] svg' % n).last.bounding_box()['width']) for n in ('Add to shopping list now', 'Save', 'Cancel')]
    assert len(set(sizes)) == 1, ('same icon size as check and X', sizes)
    d.screenshot(path=str(OUT / (tag + '-card-dialog.png')))
    sw('1 tsp salt').check(force=True); p.wait_for_timeout(200); sw('2 oz vodka').uncheck(force=True); p.wait_for_timeout(200)
    assert sw('1 tsp salt').is_checked() and not sw('2 oz vodka').is_checked()
    d.get_by_label('New recipe ingredient').fill('ice')
    add_now.click(); p.wait_for_timeout(600)
    got = ev('ag.items()')
    assert sorted(got) == sorted([['½ oz lime juice', False], ['4 oz ginger beer', False], ['1 tsp salt', False], ['mint leaves, fresh', False], ['ice', False]]), got
    assert p.locator('[role=dialog][aria-label="Edit groceries"]').count() == 0, 'window closes'
    assert ev("localStorage.getItem('mealRotationSelectedIngredientsV1')") == before, 'switch changes are not saved'
    t = p.locator('#aiToast'); assert "5 ingredients were added to this week's shopping list." in t.inner_text(), t.inner_text()
    t.get_by_role('button', name='Undo').click(); p.wait_for_timeout(300)
    assert ev('ag.items()') == [], 'Undo removes them'
    # the recipe view no longer has the cart
    p.locator('.master-category-card .master-category-meal-name', has_text='Moscow Mule').first.click(); p.wait_for_timeout(700)
    assert p.locator('#recipeViewer .recipe-add-groceries').count() == 0, 'no cart in the recipe view'
    ev('closeRecipeViewer()') if False else None
    p.go_back(); p.wait_for_timeout(500)
    # a mix: Groceries behind its arrow (v1059), spices unticked, no triple dot on the sections
    ev('ag.mix()'); ev('ag.groups()'); p.wait_for_timeout(700)
    mc = p.locator('.master-category-card[data-category="Mixes"]')
    if not mc.locator('.master-category-title').first.is_visible():
        p.locator('.master-group-section-name', has_text='Other meal groups').first.click(); p.wait_for_timeout(500)
    if mc.locator('.master-category-title').first.get_attribute('aria-expanded') != 'true':
        mc.locator('.master-category-title').first.click(); p.wait_for_timeout(500)
    assert mc.locator('.master-category-group-head .group-section-organize').count() == 0, 'no ⋯ on the Mixes sections'
    # v1059: the mix's row has the arrow where every recipe has it, and the same height as a one-line recipe; two mixes, one with a long name
    ev('ag.long()'); p.wait_for_timeout(400)
    def mix_open(name='Shrimp Taco Mix'):
        q = mc.locator('.master-category-meal', has_text=name)
        if not q.locator('.group-inline-panel').count(): q.locator('.group-recipe-toggle').click(); p.wait_for_timeout(300)
        return mc.locator('.master-category-meal', has_text=name)
    for hidden in (False, True):
        ev("document.body.classList.toggle('hide-action-labels',%s)" % str(hidden).lower())
        for n in range(mc.locator('.master-category-meal').count()):
            q = mix_open(mc.locator('.master-category-meal .master-category-meal-name').nth(n).inner_text()); q.scroll_into_view_if_needed()
            assert q.locator('.group-inline-actions button').evaluate_all('l=>l.map(b=>b.getAttribute("aria-label"))') == ['Open recipe', 'Edit recipe', 'Groceries'] and p.evaluate('document.documentElement.scrollWidth') <= 360
            p.screenshot(path=str(OUT / (tag + '-mix-row-%s-%d.png' % ('icons' if hidden else 'labels', n))))
    ev("document.body.classList.remove('hide-action-labels')")
    mix_open().locator('.group-inline-actions button', has_text='Edit recipe').click(); p.wait_for_timeout(600); assert p.locator('#editor #name').count() == 1; p.locator('#cancel').click(); p.wait_for_timeout(600); assert mc.locator('.master-category-meal').count() == 2
    mix_open()
    assert mc.locator('.group-inline-actions [aria-label=Groceries] svg path').first.get_attribute('d').startswith('M3 3h2'), 'mix row: the regular grocery icon'
    mix_open().get_by_label('Groceries').click(); p.wait_for_timeout(500)
    d = p.locator('.add-to-groceries-dialog')
    rows = d.locator('.recipe-bulk-choice')
    assert rows.count() == 5 and not any(rows.nth(i).locator('input').is_checked() for i in range(5)), 'mix: spices unticked'
    assert 'running low' not in d.inner_text() and 'Edit groceries' in d.inner_text() and 'One-time add' not in d.inner_text()
    assert 'will be added' not in d.inner_text(), 'no explanation line'
    labels = [b.get_attribute('aria-label') for b in d.locator('.add-to-groceries-actions > button').all()]
    assert labels == ['Add to shopping list now', 'Save', 'Cancel'], labels
    sizes = [round(d.locator('.add-to-groceries-actions button[aria-label="%s"] svg' % n).bounding_box()['width']) for n in ('Add to shopping list now', 'Save', 'Cancel')]
    assert len(set(sizes)) == 1, sizes
    # v824 (S182): switches, renames and added lines are saved by the check and come back next time
    rows.nth(0).locator('input').check(force=True); p.wait_for_timeout(100)
    rows.nth(1).locator('.add-to-groceries-text').click(); p.wait_for_timeout(300)
    ed = p.locator('[role=dialog][aria-label="Edit ingredient"]'); ed.locator('input').fill('Chili powder (the mild one)'); ed.get_by_role('button', name='Save ingredient').click(); p.wait_for_timeout(300)
    d.get_by_label('Add an ingredient', exact=True).fill('Lime')
    d.get_by_role('button', name='Save', exact=True).click(); p.wait_for_timeout(400)
    assert p.locator('.add-to-groceries-dialog').count() == 0 and ev('ag.items()') == [], 'check saves, adds nothing'
    mix_open().get_by_label('Groceries').click(); p.wait_for_timeout(500)
    d = p.locator('.add-to-groceries-dialog'); rows = d.locator('.recipe-bulk-choice')
    texts = [rows.nth(i).locator('.add-to-groceries-text').inner_text() for i in range(rows.count())]
    states = [rows.nth(i).locator('input').is_checked() for i in range(rows.count())]
    assert 'Chili powder (the mild one)' in texts and texts[-1] == 'Lime' and states[0] and states[-1] and states.count(True) == 2, (texts, states)
    d.screenshot(path=str(OUT / (tag + '-mix-dialog.png')))
    # the cart-plus adds what is on (no save), with Undo
    d.locator('.add-to-groceries-add').click(); p.wait_for_timeout(500)
    assert len(ev('ag.items()')) == 2 and "2 ingredients were added to this week's shopping list." in p.locator('#aiToast').inner_text()
    p.locator('#aiToast').get_by_role('button', name='Undo').click(); p.wait_for_timeout(300); assert ev('ag.items()') == []
    assert not errors, errors
    c.close(); print('PASS', name, 'v618 add to groceries on the card and mix rows')


with sync_playwright() as pw:
    b = pw.chromium.launch()
    for n in ('index.html', 'meal-rotation-test.html'):
        run(b, n)
    b.close()
