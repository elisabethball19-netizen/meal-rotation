"""v558: light-touch tags. Recipe view shows tag chips; the editor adds/removes tags; search finds by tag with a 'Tag:' line;
setup shares nights when there are more groups than nights. Run: python3 -m http.server 8765, then python3 tests/tags_light_browser.py"""
import os
from playwright.sync_api import sync_playwright
BASE = os.environ.get('BASE', 'http://localhost:8765')
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
    errors = []
    for page_name in ['index.html']:  # test page keeps its globals private; its code is a mirror
        p = b.new_context(viewport={'width': 412, 'height': 860}).new_page(); p.on('pageerror', lambda e: errors.append(str(e)))
        p.goto(BASE + '/' + page_name); p.wait_for_timeout(1500)
        p.evaluate("()=>{if(!cats.includes('Dinners'))cats.push('Dinners');meals.push({id:id++,name:'Beef Stew',cat:'Dinners',rotation:true,labels:['Entrees','Freezer'],ingredients:['1 lb beef'],instructions:[{type:'step',text:'Cook.'}]});meals.push({id:id++,name:'Entree Salad',cat:'Dinners',rotation:true,labels:[],ingredients:['lettuce'],instructions:[]});persist();render()}")
        p.wait_for_timeout(400)
        # search: name match first, then tag match with a Tag line
        p.evaluate("openMealSearch()"); p.wait_for_timeout(400)
        p.locator('input[type=search], input[placeholder*=Search]').first.fill('entree'); p.wait_for_timeout(400)
        rows = p.locator('[data-meal-id]').all_inner_texts()
        assert rows[0].startswith('Entree Salad') and rows[1].startswith('Beef Stew') and 'Tag: Entrees' in rows[1], rows
        p.keyboard.press('Escape'); p.wait_for_timeout(400)
        meal = "meals.find(m=>m.name==='Beef Stew')"
        p.evaluate("openSavedMealRecipe(%s)" % meal); p.wait_for_timeout(700)
        assert p.locator('.recipe-viewer-tags .recipe-tag-chip').all_inner_texts() == ['Entrees', 'Freezer']
        p.evaluate("()=>{closeRecipeViewer?.()}") if p.evaluate("typeof closeRecipeViewer==='function'") else None
        p.goto(BASE + '/' + page_name); p.wait_for_timeout(1500)
        p.evaluate("()=>{editId=%s.id;showTop=false;render()}" % meal); p.wait_for_timeout(700)
        sec = p.locator('#editorTagsSection')
        assert sec.count() == 1
        tags_sec = p.locator('details[data-editor-section=tags]'); assert tags_sec.locator('[data-editor-summary=tags]').inner_text() == 'Entrees, Freezer'; tags_sec.locator('summary').first.click(); p.wait_for_timeout(200)
        sec.get_by_label('Remove tag Freezer').click()
        p.get_by_role('button', name='Add tags').click(); dlg = p.get_by_role('dialog', name='Add tags'); dlg.get_by_label('Type a tag').fill('Kid favorite'); dlg.get_by_label('Type a tag').press('Enter'); dlg.get_by_role('button', name='Save tags').click(); p.wait_for_timeout(200)  # v878 (S221): tags pop-up
        chips = [t.replace('×', '').strip() for t in sec.locator('.recipe-tag-chip').all_inner_texts()]; assert chips == ['Entrees', 'Kid favorite'], chips
        assert p.evaluate("editorHasPendingChanges()")
        p.locator('#save').click(); p.wait_for_timeout(700)
        assert p.evaluate("%s.labels" % meal) == ['Entrees', 'Kid favorite'], p.evaluate("%s.labels" % meal)
        p.context.close()
    # setup: 8 groups on 7 nights -> one group per night, the extra one waits without a night (v953)
    p = b.new_context(viewport={'width': 412, 'height': 860}).new_page(); p.on('pageerror', lambda e: errors.append(str(e)))
    p.goto(BASE + '/index.html'); p.wait_for_timeout(1500)
    p.get_by_role('button', name='Get started').click(); p.get_by_role('button', name='Every night').click(); p.get_by_role('button', name='Next').click(); p.get_by_role('button', name='No recipes yet').click()
    for th in ['Tacos', 'Pasta', 'Soup', 'Pizza', 'Curry', 'Stir-fry', 'Burgers', 'Casserole']:
        p.locator('.onboarding-themes label', has_text=th).first.locator('input').check()
    p.get_by_role('button', name='Next').click(); p.wait_for_timeout(300)
    labels = p.locator('.setup-day-card').evaluate_all("els=>els.map(e=>e.getAttribute('aria-label'))")
    assert p.locator('.setup-loose').count() == 1 and sum(' · ' in l for l in labels) == 0, labels
    p.get_by_role('button', name='Next').click(); p.wait_for_timeout(300); p.get_by_role('button', name='Finish', exact=True).click(); p.wait_for_timeout(900)
    seqs = p.evaluate("Object.values(mealPlans.find(x=>x.id===activePlanId).alternatingGroupsV1||{}).map(s=>s.groups.length)")
    assert seqs == [], seqs
    assert not errors, errors
    print('PASS index.html v558 tags (view, edit, search) + shared setup nights')
    b.close()
# v559: setup import merges exact duplicates; the week never repeats a recipe
import json, tempfile
from playwright.sync_api import sync_playwright as _spw
lists = [("This Week's Meal Plan", ['Meatloaf']), ('Pork/Beef Main', ['Asian Ribs', 'Pot Roast', 'Meatloaf']), ('Crock Pot', ['Asian Ribs', 'Crock Chili', 'Crock Stew']), ('Veggie Sides', ['Salad', 'Salad', 'Green Beans'])]
L, C, i = [], [], 0
for n, (name, cards) in enumerate(lists):
    L.append({'id': 'l%d' % n, 'name': name})
    for cn in cards:
        i += 1; C.append({'id': 'c%d' % i, 'name': cn, 'idList': 'l%d' % n, 'desc': '## Ingredients\n- 1 cup %s\n## Instructions\n1. Cook.' % cn, 'closed': False})
# v560: Trello checklists: 'Instructions' is the steps (copies list them in a different order); a linked recipe page is the original
K = []
for c in C:
    if c['name'] == 'Asian Ribs':
        c['desc'] = ''; first = c['idList'] == 'l1'
        ing = {'id': 'k%s' % c['id'], 'idCard': c['id'], 'name': 'Ingredients', 'pos': 1 if first else 2, 'checkItems': [{'name': '2 lb ribs', 'pos': 1}, {'name': '1 cup hoisin', 'pos': 2}]}
        ins = {'id': 'j%s' % c['id'], 'idCard': c['id'], 'name': 'Instructions', 'pos': 2 if first else 1, 'checkItems': [{'name': 'Bake the ribs.', 'pos': 1}, {'name': 'Glaze and broil.', 'pos': 2}]}
        K += [ing, ins]
    if c['name'] == 'Pot Roast':
        c['desc'] = ''; c['attachments'] = [{'name': 'x', 'url': 'https://example.com/pot-roast', 'mimeType': ''}, {'name': 'p.jpg', 'url': 'https://trello.com/1/cards/x/attachments/y/d', 'mimeType': 'image/jpeg'}]
board = tempfile.NamedTemporaryFile('w', suffix='.json', delete=False); json.dump({'name': 'B', 'lists': L, 'labels': [], 'cards': C, 'checklists': K}, board); board.close()
with _spw() as pw:
    b = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox']); errs = []
    x = b.new_context(viewport={'width': 412, 'height': 860}).new_page(); x.on('pageerror', lambda e: errs.append(str(e)))
    x.goto(BASE + '/index.html'); x.wait_for_timeout(1500)
    x.get_by_role('button', name='Get started').click(); x.get_by_role('button', name='Every night').click()
    for d in ['Thursday', 'Friday', 'Saturday', 'Sunday']: x.get_by_role('button', name=d, exact=True).click()
    x.get_by_role('button', name='Next').click()
    with x.expect_file_chooser() as chosen: x.locator('.setup-import-row', has_text='Recipe file').click()
    chosen.value.set_files(board.name); x.wait_for_timeout(1500)
    x.get_by_role('button', name='Next').click(); x.wait_for_timeout(200)
    x.get_by_role('button', name='Next').click(); x.wait_for_timeout(300)
    x.get_by_role('button', name='Next').click(); x.wait_for_timeout(300)
    x.get_by_role('button', name='Finish', exact=True).click(); x.wait_for_timeout(1500)
    ribs = x.evaluate("meals.filter(m=>m.name==='Asian Ribs').map(m=>[m.cat,m.linkGroup])")
    assert len(ribs) == 2 and ribs[0][1] and ribs[0][1] == ribs[1][1] and {c for c, _ in ribs} == {'Pork/Beef Main', 'Crock Pot'}, ribs
    assert x.evaluate("meals.filter(m=>m.name==='Salad').length") == 1
    assert x.evaluate("meals.filter(m=>m.name==='Asian Ribs').every(m=>m.ingredients.length===2&&m.instructions.filter(b=>b.type==='step').length===2)"), x.evaluate("meals.filter(m=>m.name==='Asian Ribs').map(m=>[m.ingredients,m.instructions])")
    assert x.evaluate("recipeOriginalUrl(meals.find(m=>m.name==='Pot Roast'))") == 'https://example.com/pot-roast'
    assert x.evaluate("meals.every(m=>!(m.labels||[]).some(l=>/meal plan|to try/i.test(l)))"), 'v561: planning lists are not tags'
    wk = x.evaluate("getDisplayedWeekdayMealsForPlan(mealPlans.find(p=>p.id===activePlanId)).filter(e=>!e.dependentSide).map(e=>e.day+':'+e.cat+':'+e.meal.name)")
    assert sum('Asian Ribs' in w for w in wk) == 1, wk
    assert not errs, errs
    print('PASS index.html v559/v560 Trello steps + links, exact duplicates merged on setup import; week never repeats a recipe')
    b.close()
