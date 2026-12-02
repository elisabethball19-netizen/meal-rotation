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
        sec.locator('summary').first.click(); p.wait_for_timeout(200)
        sec.get_by_label('Remove tag Freezer').click()
        sec.get_by_label('Add a tag').fill('Kid favorite'); sec.get_by_label('Add this tag').click()
        chips = [t.replace('×', '').strip() for t in sec.locator('.recipe-tag-chip').all_inner_texts()]; assert chips == ['Entrees', 'Kid favorite'], chips
        assert p.evaluate("editorHasPendingChanges()")
        p.locator('#save').click(); p.wait_for_timeout(700)
        assert p.evaluate("%s.labels" % meal) == ['Entrees', 'Kid favorite'], p.evaluate("%s.labels" % meal)
        p.context.close()
    # setup: 8 groups on 7 nights -> one night holds two (takes turns)
    p = b.new_context(viewport={'width': 412, 'height': 860}).new_page(); p.on('pageerror', lambda e: errors.append(str(e)))
    p.goto(BASE + '/index.html'); p.wait_for_timeout(1500)
    p.get_by_role('button', name='Get started').click(); p.get_by_role('button', name='Next').click(); p.get_by_role('button', name='Skip').click()
    for th in ['Tacos', 'Pasta', 'Soup', 'Pizza', 'Curry', 'Stir-fry', 'Burgers', 'Casserole']:
        p.locator('.onboarding-themes label', has_text=th).first.locator('input').check()
    p.get_by_role('button', name='Next').click(); p.wait_for_timeout(300)
    labels = p.locator('.setup-day-card').evaluate_all("els=>els.map(e=>e.getAttribute('aria-label'))")
    assert p.locator('.setup-loose').count() == 0 and sum(' · ' in l for l in labels) == 1, labels
    p.get_by_role('button', name='Next').click(); p.wait_for_timeout(900)
    seqs = p.evaluate("Object.values(mealPlans.find(x=>x.id===activePlanId).alternatingGroupsV1||{}).map(s=>s.groups.length)")
    assert seqs == [2], seqs
    assert not errors, errors
    print('PASS index.html v558 tags (view, edit, search) + shared setup nights')
    b.close()
