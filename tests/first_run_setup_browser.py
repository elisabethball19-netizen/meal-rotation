"""v540: first-run setup on a fresh install (index.html; the test page has its own tutorial). Welcome -> nights ->
regular nights (theme nights + your own) -> which night -> groups + Dinners created and assigned -> Add your recipes ->
Meals banner -> See groceries. Also: Choose for me + Next with nothing ticked, imports default to Dinners, sample week still loads.
Run: python3 -m http.server 8765, then python3 tests/first_run_setup_browser.py"""
import os
from playwright.sync_api import sync_playwright
BASE = os.environ.get('BASE', 'http://localhost:8765')

def no_offer(page):
    """v963: 'Your week is ready' (the tutorial offer) opens once after setup; these tests answer Not now."""
    page.add_init_script("new MutationObserver(()=>document.querySelector('.tour-offer-dialog .onboarding-link')?.click()).observe(document,{childList:true,subtree:true})"); return page


def finish(pg, starters=False):
    """v948: the last step offers starter recipes; most checks here want the week empty, as before."""
    pg.get_by_role('button', name='Next').click(); pg.wait_for_timeout(200)
    none = pg.get_by_role('button', name='Deselect all recipes')
    if none.count() and none.is_enabled() and not starters: none.click()
    pg.get_by_role('button', name='Finish').click()

with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
    errors = []
    def page():
        c = b.new_context(viewport={'width': 412, 'height': 860}); p = no_offer(c.new_page()); p.on('pageerror', lambda e: errors.append(str(e)))
        p.goto(BASE + '/index.html'); p.wait_for_timeout(1500); return p
    p = page()
    assert p.get_by_role('heading', name='Dinner, planned for you.').count() == 1
    p.get_by_role('button', name='Get started').click(); p.get_by_role('button', name='Every night').click()
    assert p.get_by_role('heading', name='Which nights do you cook?').count() == 1
    p.get_by_role('button', name='Saturday', exact=True).click()
    assert p.get_by_role('button', name='Saturday', exact=True).get_attribute('aria-pressed') == 'false'
    p.get_by_role('button', name='Next').click(); p.get_by_role('button', name='No recipes yet').click()
    assert p.get_by_role('button', name='No, just mix it up').count() == 0 and p.get_by_role('button', name='Choose for me').count() == 0
    p.locator('label', has_text='Tacos').locator('input').check(); p.locator('label', has_text='Soup').locator('input').check()
    p.get_by_label('Add your own regular night').fill('Curry'); p.get_by_label('Add this night').click()
    assert p.locator('label', has_text='Curry').locator('input').is_checked()
    p.get_by_role('button', name='Next').click()
    assert p.get_by_role('heading', name='Schedule your groups').count() == 1
    card = lambda pg, day: pg.locator('.setup-day-card[aria-label^="%s:"]' % day)
    assert 'No dinner' in card(p, 'Saturday').get_attribute('aria-label')
    # v558: a night holds several groups; group rows toggle and Done closes
    def tap(pg, day, *groups):
        card(pg, day).click(); pg.wait_for_timeout(200)
        for g in groups: pg.locator('[aria-modal=true] .setup-pick', has_text=g).first.click(); pg.wait_for_timeout(150)
        if pg.locator('[aria-modal=true] .setup-pick-done').count(): pg.locator('[aria-modal=true] .setup-pick-done').click()
        pg.wait_for_timeout(250)
    p.evaluate("()=>{obFlow.picks.clear();renderOnboardingWelcome()}"); p.wait_for_timeout(200)
    assert p.locator('.setup-loose .setup-loose-name').count() == 3
    tap(p, 'Tuesday', 'Tacos', 'Soup')
    assert card(p, 'Tuesday').get_attribute('aria-label') == 'Tuesday: Tacos · Soup', card(p, 'Tuesday').get_attribute('aria-label')
    p.locator('.setup-loose .setup-loose-name', has_text='Curry').click(); p.wait_for_timeout(200); p.locator('[aria-modal=true] .setup-pick', has_text='Thursday').click(); p.wait_for_timeout(300)
    assert card(p, 'Thursday').get_attribute('aria-label') == 'Thursday: Curry' and p.locator('.setup-loose').count() == 0
    tap(p, 'Thursday', 'Soup')
    assert card(p, 'Thursday').get_attribute('aria-label') == 'Thursday: Soup · Curry' or card(p, 'Thursday').get_attribute('aria-label') == 'Thursday: Curry · Soup'
    assert card(p, 'Tuesday').get_attribute('aria-label') == 'Tuesday: Tacos', 'a group sits on one night'
    tap(p, 'Thursday', 'Soup'); tap(p, 'Tuesday', 'Soup')
    # v559: Dinners can share a night
    tap(p, 'Thursday', 'Dinners')
    assert card(p, 'Thursday').get_attribute('aria-label') == 'Thursday: Curry · Dinners', card(p, 'Thursday').get_attribute('aria-label')
    finish(p); p.wait_for_timeout(800)
    st = p.evaluate("({cats,wc:weekdayCategories,stage:setupStage(),imp:onboardingImportGroup()})")
    assert st['cats'][-6:] == ['Tacos', 'Soup', 'Curry', 'Dinners', 'Breakfast', 'Lunch'], st
    assert st['wc']['Tuesday'] == ['Tacos'] and st['wc']['Wednesday'] == ['Dinners'] and st['wc']['Thursday'] == ['Curry'] and 'Saturday' not in st['wc'], st
    seq = p.evaluate("mealPlans.find(x=>x.id===activePlanId).alternatingGroupsV1.Tuesday.groups.map(sequenceGroup)")
    assert seq == ['Tacos', 'Soup'], seq
    assert p.evaluate("mealPlans.find(x=>x.id===activePlanId).alternatingGroupsV1.Thursday.groups.map(sequenceGroup)") == ['Curry', 'Dinners']
    assert st['stage'] == 'recipes' and st['imp'] == 'Dinners'
    d = p.locator('.setup-recipes-dialog')
    assert d.count() == 1 and d.get_by_role('button', name='Import recipes').count() == 1
    d.get_by_role('button', name='Later').click(); p.wait_for_timeout(400)
    assert 'Add recipes to fill your week.' in p.locator('#setupBanner').inner_text()
    assert p.locator('.past-day-collapsed').count() == 0, 'v547: no compact past days in the setup week'
    p.evaluate("()=>{meals.push({id:id++,name:'Chicken Rice',cat:'Dinners',rotation:true,ingredients:['1 cup rice'],instructions:[{type:'step',text:'Cook.'}]});persist();render()}"); p.wait_for_timeout(600)
    assert 'Here’s your week. Your shopping list is ready.' in p.locator('#setupBanner').inner_text()
    p.get_by_role('button', name='See shopping list').click(); p.wait_for_timeout(600)
    assert p.evaluate('groceryTabActive') and p.evaluate('setupStage()') == 'done'
    q = page()
    q.get_by_role('button', name='Get started').click(); q.get_by_role('button', name='Every night').click(); q.get_by_role('button', name='Next').click(); q.get_by_role('button', name='No recipes yet').click(); q.get_by_role('button', name='Next').click(); q.wait_for_timeout(200); finish(q); q.wait_for_timeout(800)
    assert q.evaluate('cats') == ['Sides', 'Dinners', 'Breakfast', 'Lunch'] and q.evaluate("Object.values(weekdayCategories).every(v=>v[0]==='Dinners')")
    r = page()
    r.get_by_role('button', name='Try it with example recipes').click(); r.wait_for_timeout(1200)
    assert r.evaluate('meals.length') > 0, 'sample week loads'
    # v541: the test app mirrors it (its untouched Chicken/Pasta/Soup seed counts as fresh; empty seed groups are dropped)
    t = no_offer(b.new_context(viewport={'width': 412, 'height': 860}).new_page()); t.on('pageerror', lambda e: errors.append(str(e)))
    t.goto(BASE + '/meal-rotation-test.html'); t.wait_for_timeout(1500)
    assert t.get_by_role('heading', name='Dinner, planned for you.').count() == 1
    t.get_by_role('button', name='Get started').click(); t.get_by_role('button', name='Every night').click(); t.get_by_role('button', name='Next').click(); t.get_by_role('button', name='No recipes yet').click(); t.get_by_role('button', name='Next').click(); t.wait_for_timeout(200); finish(t); t.wait_for_timeout(800)
    assert t.locator('.setup-recipes-dialog').count() == 1
    t.get_by_role('button', name='Later').click(); t.wait_for_timeout(300)
    assert 'Add recipes to fill your week.' in t.locator('#setupBanner').inner_text()
    # v543: Choose for me
    u = page()
    u.get_by_role('button', name='Get started').click(); u.get_by_role('button', name='Every night').click(); u.get_by_role('button', name='Saturday', exact=True).click(); u.get_by_role('button', name='Next').click(); u.get_by_role('button', name='No recipes yet').click()
    for th in ['Pizza', 'Leftovers', 'Tacos', 'Soup']: u.locator('label', has_text=th).locator('input').check()
    u.get_by_role('button', name='Next').click(); u.wait_for_timeout(300)
    assert u.get_by_role('button', name='Choose for me').count() == 0
    assert u.locator('.setup-day-card[aria-label="Friday: Pizza"]').count() == 1, 'v545: nights come pre-chosen'
    u.locator('.onboarding-back').click(); u.wait_for_timeout(300); u.get_by_role('button', name='Next').click(); u.wait_for_timeout(200)
    assert u.locator('.setup-day-card[aria-label="Friday: Pizza"]').count() == 1
    finish(u); u.wait_for_timeout(800)
    wc = u.evaluate('weekdayCategories')
    assert wc['Friday'] == ['Pizza'] and wc['Sunday'] == ['Leftovers'] and 'Saturday' not in wc, wc
    got = [v[0] for v in wc.values()]
    assert got.count('Tacos') == 1 and got.count('Soup') == 1 and 'Dinners' in got, wc
    # v544: closing the import picker opened straight from 'Add your recipes' must not leave the page unscrollable
    w = no_offer(b.new_context(viewport={'width': 412, 'height': 860}).new_page()); w.on('pageerror', lambda e: errors.append(str(e)))
    w.goto(BASE + '/meal-rotation-test.html'); w.wait_for_timeout(1500)
    w.get_by_role('button', name='Get started').click(); w.get_by_role('button', name='Every night').click(); w.get_by_role('button', name='Next').click(); w.get_by_role('button', name='No recipes yet').click(); w.get_by_role('button', name='Next').click(); w.wait_for_timeout(200); finish(w); w.wait_for_timeout(800)
    w.locator('.setup-recipes-dialog').get_by_role('button', name='Import recipes').click(); w.wait_for_timeout(700)
    w.locator('[aria-modal=true] button[aria-label*=Close], [aria-modal=true] button[aria-label=Cancel]').last.click(); w.wait_for_timeout(800)
    assert w.evaluate("getComputedStyle(document.documentElement).overflowY+'/'+getComputedStyle(document.body).overflowY") == 'visible/visible'
    v = page()
    v.get_by_role('button', name='Get started').click(); v.get_by_role('button', name='Every night').click(); v.get_by_role('button', name='Next').click(); v.get_by_role('button', name='No recipes yet').click()
    for th in ['Tacos', 'Pasta', 'Soup', 'Pizza']: v.locator('label', has_text=th).first.locator('input').check()
    v.get_by_role('button', name='Next').click(); v.wait_for_timeout(200)
    assert v.locator('.setup-day-card').count() == 7
    # v554: Add a group… from a day card goes back to the list; the first new group lands on that day
    v.locator('.setup-day-card[aria-label^="Wednesday:"]').click(); v.wait_for_timeout(200)
    v.locator('[aria-modal=true] .setup-pick', has_text='Add a group').click(); v.wait_for_timeout(300)
    assert v.get_by_role('heading', name='What kinds of meals do you cook?').count() == 1
    v.locator('label', has_text='Curry').locator('input').check()
    v.get_by_role('button', name='Next').click(); v.wait_for_timeout(300)
    assert 'Curry' in v.locator('.setup-day-card[aria-label^="Wednesday:"]').get_attribute('aria-label')


    # v557: before any recipes, Meal Groups shows the groups setup made (not the empty start page)
    q.get_by_role('button', name='Later').click(); q.wait_for_timeout(300)
    q.evaluate("()=>{showTop=false;groceryTabActive=false;aiTabActive=false;allMealsActive=false;render()}"); q.wait_for_timeout(500)
    assert q.locator('.master-category-card', has_text='Dinners (0)').count() == 1 and q.get_by_role('button', name='Show me some examples').count() == 0
    # v556: import before groups (Trello-style board): her lists drive the groups
    import json, tempfile
    lists = {'Soups': 10, 'Pork/Beef Main': 8, 'Pastas': 7, 'Chicken Main': 6, 'Desserts': 5, 'Breakfasts': 4, 'Veggie Sides': 4, 'Lunches': 2, 'Holiday Dishes': 1, 'To Try': 3, "This Week's Meal Plan": 2, 'Allergy Friendly': 3, 'Quick & Easy': 3}
    L, C, i = [], [], 0
    for n, (name, count) in enumerate(lists.items()):
        L.append({'id': 'l%d' % n, 'name': name})
        for k in range(count):
            i += 1; C.append({'id': 'c%d' % i, 'name': ['Caesar Salad', 'Baked Potato', 'Buttermilk Pancakes'][k] if name == 'Quick & Easy' else '%s recipe %d' % (name.split()[0], k + 1), 'idList': 'l%d' % n, 'desc': '## Ingredients\n- 1 cup thing\n## Instructions\n1. Cook.', 'closed': False})
    board = tempfile.NamedTemporaryFile('w', suffix='.json', delete=False); json.dump({'name': 'B', 'lists': L, 'labels': [], 'cards': C, 'checklists': []}, board); board.close()
    x = page()
    x.get_by_role('button', name='Get started').click(); x.get_by_role('button', name='Every night').click(); x.get_by_role('button', name='Next').click()
    assert x.get_by_role('heading', name='Bring in your recipes').count() == 1 and x.get_by_role('button', name='No recipes yet').count() == 1
    with x.expect_file_chooser() as fc: x.get_by_role('button', name='Recipe file').click()
    fc.value.set_files(board.name); x.wait_for_timeout(1500)
    assert '58 recipes ready' in x.locator('#onboardingWelcome').inner_text()
    x.get_by_role('button', name='Next').click(); x.wait_for_timeout(200)
    t2 = x.locator('#onboardingWelcome').inner_text()
    assert 'FROM YOUR RECIPES' in t2.upper() and 'Desserts' not in t2 and "Meal Plan" not in t2 and 'To Try' not in t2, t2[:400]
    assert x.locator('.onboarding-themes label', has_text='Soup').count() == 1, 'theme Soup hidden next to tag Soups'
    # v558: the biggest dinner tags come pre-ticked, with one line; no Choose for me
    assert 'keep their tags' in t2 and x.get_by_role('button', name='Choose for me').count() == 0
    ticked = [n for n in ['Soups', 'Pork/Beef Main', 'Pastas', 'Chicken Main', 'Allergy Friendly'] if x.locator('.onboarding-themes label', has_text=n).first.locator('input').is_checked()]
    assert ticked == ['Soups', 'Pork/Beef Main', 'Pastas', 'Chicken Main'], ticked
    # v953: more groups than nights -> one per night, the rest wait under 'Not scheduled' (they no longer pile up)
    for th in ['Pizza', 'Tacos', 'Curry', 'Burgers']: x.locator('.onboarding-themes label', has_text=th).first.locator('input').check()
    x.get_by_role('button', name='Next').click(); x.wait_for_timeout(300)
    lab = x.locator('.setup-day-card').evaluate_all("els=>els.map(e=>e.getAttribute('aria-label'))")
    assert all(' · ' not in l for l in lab) and 'Friday: Pizza' in lab and x.locator('.setup-loose .setup-loose-name').count() == 1, lab
    finish(x); x.wait_for_timeout(1200)
    r = x.evaluate("()=>{const by={};for(const m of meals){const k=(m.cat||'-')+(m.rotation===false?'*':'');by[k]=(by[k]||0)+1}return {by,weekly:Object.fromEntries(cats.map(c=>[c,groupUsesRotation(c)]))}}")
    by, wk = r['by'], r['weekly']
    assert by.get('Soups') == 10 and by.get('Pork/Beef Main') == 8 and by.get('Desserts') == 5 and by.get('Breakfast') == 5 and by.get('Sides') == 6 and by.get('Lunch') == 2, by
    assert by.get('Dinners*') == 3 and by.get('Dinners') == 5 and by.get('-*') == 1, by
    assert wk['Desserts'] is False and wk['Breakfast'] is True and wk['Lunch'] is True and wk['Soups'] is True, wk
    assert x.evaluate("meals.find(m=>m.cat==='Dinners'&&m.name.startsWith('Allergy')).labels.includes('Allergy Friendly')"), 'tags kept as labels'
    # v558: search finds recipes by tag
    assert x.evaluate("mealLabelHit(meals.find(m=>m.name==='Caesar Salad'),'quick')") == 'Quick & Easy'
    assert not errors, errors
    print('PASS index.html + meal-rotation-test.html v540-v557 first-run setup + scroll lock')
    b.close()
