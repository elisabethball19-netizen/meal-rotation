"""v794 O6 stage 2: reuse a saved spice mix. A recipe uses a mix when it has every spice in the mix with each spice's
share within 25% (amounts may differ); one extra spice is allowed and stays its own line. Recipe view banner
'Use <mix> (about X)?' + Use / X (X hides it for that recipe), one-time rename offer, folded row in the reusing recipe,
'Used in' on the mix (view, Mixes row, editor), Find spice mixes offers 'Use <mix>' instead of a duplicate, delete warns,
Undo. Run: python3 tests/o6_stage2_mix_match_browser.py  (screenshots in /tmp/mix_match)"""
import os
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import find_spice_mixes_browser as fm  # noqa: E402  (mixT hooks)

sb = fm.sb
OUT = Path(os.environ.get('MIX_MATCH_OUT', '/tmp/mix_match'))
OUT.mkdir(parents=True, exist_ok=True)
sb.fixture.HOOK += r'''window.mm={
 match:n=>{const r=spiceMixMatch(meals.find(m=>m.name===n));return r?[r.mix.name,r.extra]:null},
 users:n=>spiceMixUserNames(meals.find(m=>m.name===n)),
 step:(t,l,n)=>spiceMixStepText(t,l,n),
 status:n=>spiceMixStatus(meals.find(m=>m.name===n)),
 setStatus:(n,st)=>{const m=meals.find(x=>x.name===n);m.recipeStatus=st;m.rotation=st==='rotation';persist();return 1},
 mixes:()=>meals.filter(m=>m.spiceMix).map(m=>m.name).sort(),
 undo:()=>document.getElementById('undo').click(),
 del:n=>{confirmDeleteRecipes([String(meals.find(m=>m.name===n).id)]);return 1}
};'''
STEP = fm.STEP
LONG = 'Crispy Baja-Style Fish Tacos with Chipotle Crema and Quick Pickled Red Onions'


def run(browser, name):
    c, p, errors, prefix = sb.open_page(browser, name)
    ev = p.evaluate
    p.set_default_timeout(8000)
    add = lambda o: ev('o=>mixT.add(o)', o)
    add({'name': 'Shrimp Tacos', 'ingredients': ['1 lb shrimp', '1 tsp chili powder', '1 tsp ground cumin', '½ tsp garlic powder', '½ tsp smoked paprika', '½ tsp salt', '8 corn tortillas'],
         'instructions': STEP('Toss the shrimp with the chili powder, cumin, garlic powder, smoked paprika and salt.', 'Serve in warm tortillas.')})
    # same spices, double the amounts, kosher salt, plus one extra (cayenne)
    add({'name': LONG, 'ingredients': ['1 1/2 lb cod', '2 tsp chili powder', '2 tsp cumin', '1 tsp garlic powder', '1 tsp smoked paprika', '1 tsp kosher salt', '¼ tsp cayenne pepper', '1 tbsp oil'],
         'instructions': STEP('Rub the cod with the chili powder, cumin, garlic powder, smoked paprika, salt and cayenne pepper.', 'Fry in the oil.')})
    # proportions too far off (chili powder triple)
    add({'name': 'Beef Bowls', 'ingredients': ['1 lb beef', '3 tsp chili powder', '1 tsp cumin', '½ tsp garlic powder', '½ tsp smoked paprika', '½ tsp salt'],
         'instructions': STEP('Brown the beef with the chili powder, cumin, garlic powder, smoked paprika and salt.')})
    # two extra spices
    add({'name': 'Pork Tacos', 'ingredients': ['1 lb pork', '1 tsp chili powder', '1 tsp cumin', '½ tsp garlic powder', '½ tsp smoked paprika', '½ tsp salt', '1 tsp oregano', '½ tsp cinnamon'],
         'instructions': STEP('Rub the pork with the chili powder, cumin, garlic powder, smoked paprika, salt, oregano and cinnamon.')})
    # a missing spice (no smoked paprika) never matches
    add({'name': 'Chicken Tacos', 'ingredients': ['1 lb chicken', '1 tsp chili powder', '1 tsp cumin', '½ tsp garlic powder', '½ tsp salt'],
         'instructions': STEP('Season the chicken with the chili powder, cumin, garlic powder and salt.')})
    # a third match, for Find spice mixes and for X
    add({'name': 'Turkey Tacos', 'ingredients': ['1 lb turkey', '1 tbsp chili powder', '1 tbsp cumin', '1 1/2 tsp garlic powder', '1 1/2 tsp smoked paprika', '1 1/2 tsp salt'],
         'instructions': STEP('Brown the turkey with the chili powder, cumin, garlic powder, smoked paprika and salt.')})
    add({'name': 'Veggie Tacos', 'ingredients': ['1 lb squash', '2 tsp chili powder', '2 tsp cumin', '1 tsp garlic powder', '1 tsp smoked paprika', '1 tsp salt'],
         'instructions': STEP('Roast the squash with the chili powder, cumin, garlic powder, smoked paprika and salt.')})
    ev("mixT.saveRaw('Shrimp Tacos','Shrimp Taco Mix')")
    assert ev(f"mm.match({LONG!r})") == ['Shrimp Taco Mix', '¼ tsp cayenne pepper'], ev(f"mm.match({LONG!r})")
    for n in ['Beef Bowls', 'Pork Tacos', 'Chicken Tacos']:
        assert ev(f"mm.match({n!r})") is None, n
    assert ev("mm.match('Turkey Tacos')") == ['Shrimp Taco Mix', ''] and ev("mm.match('Shrimp Tacos')") is None

    # Banner in the recipe view
    ev("mixT.resetTip()"); ev(f"mixT.open({LONG!r})"); p.wait_for_timeout(700)
    tip = p.locator('#recipeViewer .spice-mix-use-tip')
    assert tip.count() == 1, p.locator('#recipeViewer').inner_text()[:400]
    assert tip.locator('.spice-mix-tip-text').inner_text() == 'Use Shrimp Taco Mix (about 2½ tbsp) plus the cayenne pepper?', tip.inner_text()
    assert p.locator('#recipeViewer .spice-mix-tip:not(.spice-mix-use-tip)').count() == 0, 'Use banner replaces the Make mix tip'
    p.screenshot(path=str(OUT / (name.split('.')[0] + '-1-banner.png')))
    tip.get_by_role("button", name="Use", exact=True).click(); p.wait_for_timeout(500)
    # Rename offered once, suggestion from the shared word
    d = p.locator('.spice-mix-rename-dialog')
    assert d.count() == 1 and d.locator('input').input_value() == 'Taco Mix', d.inner_text()
    assert 'Used in: Shrimp Tacos, ' + LONG in d.inner_text()
    p.screenshot(path=str(OUT / (name.split('.')[0] + '-2-rename.png')))
    d.get_by_label('Rename mix').click(); p.wait_for_timeout(500)
    assert ev('mm.mixes()') == ['Taco Mix'], ev('mm.mixes()')
    fold = p.locator('#recipeViewer .spice-mix-fold')
    assert fold.count() == 1 and fold.locator('.spice-mix-head').inner_text() == '2½ tbsp Taco Mix', fold.inner_text()
    assert fold.locator('.spice-mix-lines li').count() == 5 and 'cayenne' not in fold.inner_text()
    assert 'cayenne pepper' in p.locator('#recipeViewer .recipe-viewer-ingredients').first.inner_text(), 'the extra spice stays a line'
    assert p.locator('#recipeViewer .spice-mix-tip').count() == 0
    # v795: the step calls for the mix (display only)
    step1 = p.locator('#recipeViewer .recipe-viewer-steps .cooking-item').first.inner_text()
    assert step1 == 'Rub the cod with the Taco Mix and cayenne pepper.', step1
    assert ev(f"mixT.get({LONG!r})")['instructions'][0]['text'].startswith('Rub the cod with the chili powder'), 'saved step unchanged'
    # v796: both icons centred on the first line of the (wrapped) mix name
    cc = ev('''()=>{const f=document.querySelector('#recipeViewer .spice-mix-fold'),r=document.createRange();r.selectNodeContents(f.querySelector('.spice-mix-head'));const l=r.getClientRects()[0],g=s=>{const b=f.querySelector(s+' svg').getBoundingClientRect();return b.top+b.height/2};return [l.top+l.height/2,g('.spice-mix-open'),g('.spice-mix-chevron')]}''')
    assert abs(cc[1] - cc[0]) <= 2 and abs(cc[2] - cc[0]) <= 2, cc
    # v796: an open mix closes once its spices are all checked (here by finishing the step that uses them)
    fold.locator('.spice-mix-chevron').click(); p.wait_for_timeout(200)
    assert fold.locator('.spice-mix-lines').is_visible()
    p.locator('#recipeViewer .recipe-viewer-steps .cooking-item').first.click(); p.wait_for_timeout(500)
    fold = p.locator('#recipeViewer .spice-mix-fold')
    assert fold.locator('.spice-mix-head').evaluate("e=>e.classList.contains('cooking-complete')"), 'step checks the mix'
    assert not fold.locator('.spice-mix-lines').is_visible(), 'closed again'
    # v797: unchecking the step unchecks the mix, also after the mix row was tapped by hand
    p.locator('#recipeViewer .recipe-viewer-steps .cooking-item').first.click(); p.wait_for_timeout(400)
    assert not p.locator('#recipeViewer .spice-mix-head').evaluate("e=>e.classList.contains('cooking-complete')")
    p.locator('#recipeViewer .spice-mix-head').click(); p.wait_for_timeout(300)
    p.locator('#recipeViewer .recipe-viewer-steps .cooking-item').first.click(); p.wait_for_timeout(300)
    p.locator('#recipeViewer .recipe-viewer-steps .cooking-item').first.click(); p.wait_for_timeout(400)
    assert not p.locator('#recipeViewer .spice-mix-head').evaluate("e=>e.classList.contains('cooking-complete')"), 'hand-ticked mix follows its step'
    p.screenshot(path=str(OUT / (name.split('.')[0] + '-3-fold.png')))
    ev('mixT.close()'); p.wait_for_timeout(300)

    # X hides the banner for that recipe only
    ev("mixT.open('Veggie Tacos')"); p.wait_for_timeout(600)
    p.locator('#recipeViewer .spice-mix-use-tip .spice-mix-tip-close').click(); p.wait_for_timeout(200)
    ev('mixT.close()'); p.wait_for_timeout(300); ev("mixT.open('Veggie Tacos')"); p.wait_for_timeout(600)
    assert p.locator('#recipeViewer .spice-mix-use-tip').count() == 0
    ev('mixT.close()'); p.wait_for_timeout(300); ev("mixT.open('Turkey Tacos')"); p.wait_for_timeout(600)
    assert p.locator('#recipeViewer .spice-mix-use-tip').count() == 1, 'other recipes still get it'
    ev('mixT.close()'); p.wait_for_timeout(300)

    L = ['1 tsp dried oregano', '½ tsp ground cumin', '1 tsp kosher salt', '½ tsp black pepper']
    cases = [('Whisk together the ají panca paste, vinegar, avocado oil, garlic, oregano, cumin, salt and pepper. Set aside 3 tbsp.',
              'Whisk together the ají panca paste, vinegar, avocado oil, garlic and the Anticucho Mix. Set aside 3 tbsp.'),
             ('Mix the salt, oregano, black pepper, cumin, and baking powder.', 'Mix the Anticucho Mix and baking powder.'),
             ('Season with salt and oregano, add the oil, then the cumin and pepper.', 'Season with salt and oregano, add the oil, then the cumin and pepper.'),
             ('Add the seasonings.', 'Add the seasonings.'),
             ('Combine oregano, cumin, salt, pepper and oil.', 'Combine the Anticucho Mix and oil.')]
    for t, want in cases:
        got = ev('([t,l])=>mm.step(t,l,"Anticucho Mix")', [t, L])
        assert got == want, (t, got)
    # Find spice mixes offers 'Use Taco Mix' and links instead of making a duplicate; no second rename offer
    ev('mixT.groups()'); p.wait_for_timeout(300)
    p.get_by_label('More options for Meal Groups').first.click(); p.wait_for_timeout(200)
    p.get_by_role('button', name='Find spice mixes').click(); p.wait_for_timeout(400)
    rd = p.locator('.spice-mix-dialog')
    card = rd.locator('.spice-mix-card').filter(has_text='Turkey Tacos')
    assert card.locator('.spice-mix-names').inner_text() == 'Use Taco Mix', card.inner_text()
    assert rd.locator('.spice-mix-intro .tip-x').count() == 1, 'intro is closable (dismissibleTip)'
    p.screenshot(path=str(OUT / (name.split('.')[0] + '-4-review.png')))
    card.locator('.spice-mix-tick').check(); rd.get_by_label('Save ticked mixes').click(); p.wait_for_timeout(700)
    assert ev('mm.mixes()') == ['Taco Mix'] and p.locator('.spice-mix-rename-dialog').count() == 0
    assert ev("mm.users('Taco Mix')") == ['Shrimp Tacos', LONG, 'Turkey Tacos'], ev("mm.users('Taco Mix')")
    row = p.locator('.spice-mix-row-used')
    assert row.count() == 1 and row.inner_text().startswith('Used in: Shrimp Tacos'), row.count()
    p.screenshot(path=str(OUT / (name.split('.')[0] + '-5-mixes-row.png')))

    # v796: the mix is In rotation when any recipe using it is (all fixture recipes start Paused)
    assert ev("mm.status('Taco Mix')") == 'up-next'
    ev("mm.setStatus('Turkey Tacos','rotation')"); assert ev("mm.status('Taco Mix')") == 'rotation'
    ev("mm.setStatus('Turkey Tacos','up-next')")
    # Mix view shows Used in; editor line too
    ev("mixT.open('Taco Mix')"); p.wait_for_timeout(600)
    # v797: 'Use' heading with one line per recipe (its own amount), no 'Used in' line on the mix page
    v = p.locator('#recipeViewer')
    assert v.get_by_role('heading', name='Use').count() == 1 and v.get_by_role('heading', name='Steps').count() == 0
    rows = [x.strip() for x in v.locator('.spice-mix-use-list .spice-mix-use-line').all_inner_texts()]
    assert rows == ['About 1 tbsp per batch of Shrimp Tacos.', 'About 2½ tbsp per batch of ' + LONG + '.', 'About 3½ tbsp per batch of Turkey Tacos.'], rows
    assert v.locator('.spice-mix-use-list .spice-mix-open-source').count() == 3 and v.locator('.spice-mix-used').count() == 0
    p.screenshot(path=str(OUT / (name.split('.')[0] + '-6-mix-view.png')))
    ev('mixT.close()'); p.wait_for_timeout(300)
    ev("mixT.editMix('Taco Mix')"); p.wait_for_timeout(900)
    assert p.locator('#editor .spice-mix-editor-source').inner_text().startswith('Used in: Shrimp Tacos'), p.locator('#editor .spice-mix-editor-source').inner_text()
    assert not p.locator('#editor #editorInstructionsSection').is_visible(), 'no How to use box for a mix made from recipes'
    p.locator('#cancel').click(); p.wait_for_timeout(500)

    # Delete warns
    p.evaluate("mm.del('Taco Mix')"); p.wait_for_timeout(400)
    dd = p.locator('.recipe-delete-dialog')
    assert dd.locator('.recipe-delete-warning').inner_text().startswith('Used in: Shrimp Tacos'), dd.inner_text()
    assert dd.locator('.tip-x').count() == 1, 'restore note is closable'
    p.screenshot(path=str(OUT / (name.split('.')[0] + '-7-delete.png')))
    dd.get_by_label('Cancel deletion').click(); p.wait_for_timeout(300)

    # Undo takes back the Find spice mixes link, then the rename, then the Use
    ev('mm.undo()'); p.wait_for_timeout(400)
    assert ev("mm.users('Taco Mix')") == ['Shrimp Tacos', LONG]
    ev('mm.undo()'); p.wait_for_timeout(400)
    assert ev('mm.mixes()') == ['Shrimp Taco Mix']
    ev('mm.undo()'); p.wait_for_timeout(400)
    assert ev("mm.users('Shrimp Taco Mix')") == ['Shrimp Tacos']
    p.reload(); p.wait_for_timeout(1500)
    assert ev("mm.users('Shrimp Taco Mix')") == ['Shrimp Tacos']
    assert not errors, errors
    c.close()
    print('PASS', name, 'v794 O6 stage 2 mix matching', flush=True)


if __name__ == '__main__':
    with sync_playwright() as pw:
        exe = '/usr/bin/chromium' if os.path.exists('/usr/bin/chromium') else None
        b = pw.chromium.launch(executable_path=exe, args=['--no-sandbox'])
        for n in ['index.html', 'meal-rotation-test.html']:
            run(b, n)
        b.close()
