"""O50 (her yes 2026-12-26 8:09 PM Boise): tabs on the Recipes page, like Task Planner's Tasks page. Groups has no filter; All recipes is one plain list with
search, filter and sort. Both app files at 360px: which icons each tab has, one row per recipe with its groups in grey, every sort (what can't be placed is
last), the tab and sort remembered after a reload, the row's arrow and actions, Edit recipe closed with X, Save, Back and Delete (same tab, same place),
Undo, a recipe added from the +, what opens a group lands on Groups, selection, reordering, the tutorials and help, long names and an empty app,
and the Kitchen notes tab. Nothing is saved with the recipes.
Run: python3 tests/v1054_recipes_tabs_browser.py  (shots in /tmp/v1054)"""
import sys, os; from pathlib import Path; sys.path.insert(0, str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
sb.fixture.HOOK += r'''window.v1054={run:code=>eval(code)};'''
OUT = Path(os.environ.get('V1054_OUT', '/tmp/v1054')); OUT.mkdir(parents=True, exist_ok=True)
LONG = 'Paused soup with a very long name that wraps onto a second line'


def run(b, name):
    c, p, errors, _ = sb.open_page(b, name); tag = name.split('.')[0]
    ev = lambda code: p.evaluate('c=>v1054.run(c)', code.replace('localStorage.', 'testStorage.') if 'test' in name else code)  # the test app keeps its own storage
    tab = lambda key: (p.locator('[data-recipes-tab=%s]' % key).click(), p.wait_for_timeout(300))
    names = lambda: p.locator('.all-recipes-row .master-category-meal-name').all_inner_texts()
    now = lambda: p.locator('.recipes-tabs [aria-selected=true]').inner_text()
    row = lambda text: p.locator('.all-recipes-row', has_text=text).first
    grey = lambda text: row(text).locator('.all-recipes-meta').inner_text()
    ev("""(()=>{const m=id=>meals.find(x=>x.id===id);for(const x of meals){x.total='';x.prep='';x.cook='';x.lastCooked=null}
      Object.assign(m(1),{total:'25',linkGroup:'shared-1'});m(2).total='45';m(3).favorite=true;m(4).total='200';
      meals.push({id:50,name:'%s',cat:'Rice',rotation:false,recipeStatus:'up-next',ingredients:[]},{id:51,name:'Loose recipe',cat:'',rotation:false,ingredients:[]},{...m(1),id:52,cat:'Potatoes'},
       {id:53,name:'Leftovers',cat:'Rice',leftoversCard:true,ingredients:[]},{id:54,name:'Ghost',cat:'Rice',temporaryMeal:true,ingredients:[]});id=60;
      for(let i=0;i<30;i++)meals.push({id:id++,name:'Zz filler '+String(i).padStart(2,'0'),cat:'Vegetables',rotation:true,ingredients:['1 egg'],instructions:['Mix']});
      persist();openMasterCategories()})()""" % LONG); p.wait_for_timeout(500)
    one, two, four = ev("[1,2,4].map(i=>meals.find(m=>m.id===i).name)")
    icons = lambda: [b.get_attribute('class').split()[-1] for b in p.locator('.master-expansion-controls button').all()]
    # Groups: the page as it was, without the filter
    assert p.locator('.recipes-tabs [role=tab]').all_inner_texts() == ['Groups', 'All recipes', 'Kitchen notes'] and now() == 'Groups'
    assert icons() == ['master-edit-groups', 'master-layout-toggle'] and p.locator('.master-category-card').count() >= 3
    spot = lambda sel: [round(v) for v in p.locator(sel).first.bounding_box().values()]
    was = spot('.recipes-tabs'); more = p.locator('.master-layout-toggle'); dots = spot('.master-layout-toggle')[0]
    more.click(); p.wait_for_timeout(300); assert p.get_by_role('button', name='Reorder groups').is_visible() and p.get_by_role('button', name='Tidy up recipes').is_visible(); p.go_back(); p.wait_for_timeout(400)
    # All recipes: nothing jumps; one row per recipe; not the Leftovers card or a one-time meal
    ev('quietSeed()'); saved = ev('JSON.stringify(meals)'); tab('all'); assert now() == 'All recipes' and p.locator('.master-categories-heading h2').inner_text() == 'Recipes'
    assert spot('.recipes-tabs') == was and p.locator('.master-category-card').count() == 0
    assert icons() == ['master-sort-recipes', 'master-filter-groups', 'master-layout-toggle']
    # S449: its three dots have only what works on recipes; each opens, and closing it (X or Back) comes back here
    spots = [b.bounding_box() for b in p.locator('.master-expansion-controls button').all()]; assert all(s['width'] == 44 == s['height'] for s in spots) and spots[1]['x'] - spots[0]['x'] == spots[2]['x'] - spots[1]['x'] == 46 and round(spots[2]['x']) == dots, (spots, dots)
    for label in ('Tidy up recipes', 'Find spice mixes', 'Find freezer meals'):
        more.click(); p.wait_for_timeout(300); assert p.locator('.bottom-sheet .more-option-label').all_inner_texts() == ['Tidy up recipes', 'Find spice mixes', 'Find freezer meals']
        p.screenshot(path=str(OUT / (tag + '-more.png'))); p.locator('.bottom-sheet .more-option-row', has_text=label).click(); p.wait_for_timeout(600)
        assert p.locator('.bottom-sheet').count() == 0 and p.locator('[role=dialog]', has_text=label).last.is_visible(), label
        p.go_back(); p.wait_for_timeout(600); assert p.locator('[role=dialog]:visible').count() == 0 and now() == 'All recipes', label
    more.click(); p.wait_for_timeout(300); p.go_back(); p.wait_for_timeout(400); assert p.locator('.bottom-sheet').count() == 0 and now() == 'All recipes'
    n = names(); assert n == sorted(n, key=str.casefold) and n.count(one) == 1 and 'Leftovers' not in n and 'Ghost' not in n and len(n) == ev("allRecipesRows().length"), n
    assert p.locator('.all-recipes-count').inner_text() == '%d recipes' % len(n)
    assert grey(one).startswith('Rice, Potatoes') and grey('Loose recipe').startswith('Unassigned') and 'Paused' in grey(LONG) and 'Paused' not in grey(two), [grey(x) for x in (one, LONG, two)]
    assert p.evaluate('document.documentElement.scrollWidth') == 360; p.screenshot(path=str(OUT / (tag + '-all.png')))

    assert ev('JSON.stringify(meals)') == saved, 'looking changes nothing'
    # every sort; what it can't place goes last, A to Z
    ev("editMealCookedDate&&[[1,'2026-11-01'],[2,'2026-09-01'],[4,'2026-11-10']].forEach(([i,d])=>{const m=meals.find(x=>x.id===i);for(const x of sharedRecipeMembers(m)){x.lastCooked=d;x.lastCookedDate=d;x.lastCookedAt=new Date(d+'T12:00').getTime()}});renderList()")
    def sort(label):
        p.locator('.master-sort-recipes').click(); p.wait_for_timeout(300); p.locator('.keep-meal-choice', has_text=label).click(); p.wait_for_timeout(350); assert p.locator('.bottom-sheet').count() == 0
        return names()
    cooked = ev("allRecipesRows(groupsFacets,'az').filter(r=>r.cooked!==null).length"); assert cooked == 3, cooked
    assert sort('Least recently cooked')[:3] == [two, one, four] and names()[3:] == sorted(names()[3:], key=str.casefold); assert 'Never cooked' in grey('Loose recipe')
    assert sort('Most recently cooked')[:3] == [four, one, two] and ev("allRecipesRows(groupsFacets,'newest').slice(0,3).map(r=>r.meal.id).join()") == '4,1,2'
    ev("[[2,5],[4,3],[1,3]].forEach(([i,n])=>{for(const x of sharedRecipeMembers(meals.find(m=>m.id===i)))x.starRating=n});renderList()"); assert sort('Most stars first')[:3] == [two, one, four] and '★ 5' in grey(two) and 'Not rated' in grey('Loose recipe'), (names()[:3], grey(two))
    assert sort('Shortest first')[:3] == [one, two, four] and '25m' in grey(one) and '3h 20m' in grey(four), (names()[:3], grey(four))
    assert sort('Longest first')[:3] == [four, two, one]
    p.locator('.master-sort-recipes').click(); p.wait_for_timeout(300); assert p.locator('.keep-meal-choice input:checked').get_attribute('value') == 'long'; p.screenshot(path=str(OUT / (tag + '-sort.png'))); p.go_back(); p.wait_for_timeout(400)
    assert ev("recipesTab()+allRecipesSort()") == 'alllong' and sort('A to Z') == n
    assert ev("[RECIPES_TAB_KEY,ALL_RECIPES_SORT_KEY].map(k=>localStorage.getItem(k)).join()") == 'all,az'

    # the row: the name opens the recipe, Back returns to the same place; the arrow holds the same actions as in the group
    p.evaluate('window.scrollTo(0,900)'); p.wait_for_timeout(200); y = p.evaluate('scrollY'); r = row('Zz filler 09')
    r.locator('.master-category-meal-name').click(); p.wait_for_timeout(600); assert p.locator('#recipeViewer').is_visible(); p.go_back(); p.wait_for_timeout(600)
    assert now() == 'All recipes' and abs(p.evaluate('scrollY') - y) < 2
    t0 = r.locator('.master-category-meal-name').bounding_box()['y']; r.locator('.group-recipe-toggle').click(); p.wait_for_timeout(300)
    p.wait_for_timeout(600); box = r.bounding_box(); foot = p.locator('#mealBottomNav').bounding_box()['y']
    assert 0 < box['y'] <= t0 + 1 and box['y'] + box['height'] <= foot, ('the opened row shows in full (S425)', t0, box, foot)
    acts = r.locator('.group-inline-actions .group-action-label').all_inner_texts(); assert {'Edit recipe', 'Schedule', 'Groceries', 'Scale', 'Pause', 'Favorite', 'Adjust'} <= set(acts), acts
    p.screenshot(path=str(OUT / (tag + '-open.png')))
    # S444: the icons start 24px in from the name, and the columns are as far apart as in Groups; no label is cut off, also with the largest text
    grid = lambda root: p.evaluate('''s=>{const e=document.querySelector(s),n=document.createRange();n.selectNodeContents(e.querySelector('.master-category-meal-name'));const b=[...e.querySelectorAll('.group-inline-actions button')],x=[...new Set(b.map(i=>i.querySelector('svg').getBoundingClientRect().left))].sort((i,j)=>i-j);
      return {inset:Math.round(x[0]-n.getBoundingClientRect().left),step:x.at(-1)-x[0],cut:b.filter(i=>{const l=i.querySelector('.group-action-label');return l.scrollWidth>l.clientWidth}).map(i=>i.textContent)}}''', root + '.group-recipe-expanded')
    g = grid('.all-recipes-row'); assert g['inset'] == 24 and not g['cut'], g
    size = p.evaluate("document.body.dataset.mealTextSize||''"); ev("document.body.dataset.mealTextSize='extra'"); big = grid('.all-recipes-row'); assert not big['cut'], big; p.screenshot(path=str(OUT / (tag + '-open-extra.png')))
    ev("(()=>{const b=document.body;%s})()" % ("b.dataset.mealTextSize='%s'" % size if size else "delete b.dataset.mealTextSize"))
    ev("openMasterCategories('Vegetables')"); p.wait_for_timeout(500)
    if not p.locator('.master-category-meal.group-recipe-expanded').count(): p.locator('.master-category-meal .group-recipe-toggle').first.click(); p.wait_for_timeout(400)
    assert abs(grid('.master-category-meal')['step'] - g['step']) < 1, (grid('.master-category-meal'), g)
    tab('all'); ev("expandedGroupRecipe=null;renderList()"); r.locator('.group-recipe-toggle').click(); p.wait_for_timeout(600)
    r.locator('.group-inline-actions button', has_text='Pause').click(); p.wait_for_timeout(500); assert now() == 'All recipes' and 'Paused' in grey('Zz filler 09')
    p.locator('#undo').click(); p.wait_for_timeout(500); assert now() == 'All recipes' and 'Paused' not in grey('Zz filler 09')

    # Edit recipe from here: X, Save, the phone's Back and Delete all come back to this list, in place
    def edit(text):
        ev("expandedGroupRecipe=null;renderList();document.querySelectorAll('.toast-dismiss').forEach(x=>x.click())"); q = row(text); q.scroll_into_view_if_needed(); q.locator('.group-recipe-toggle').click(); p.wait_for_timeout(300)
        q.locator('.group-inline-actions button', has_text='Edit recipe').click(); p.wait_for_timeout(700); assert p.locator('#editor #name').count() == 1; return ev('mealEditorReturnScroll')
    def back_here(top): p.wait_for_timeout(700); assert ev('editId') is None and now() == 'All recipes' and abs(p.evaluate('scrollY') - top) < 40, (now(), top, p.evaluate('scrollY'))
    top = edit('Zz filler 12'); p.locator('#cancel').click(); back_here(top)
    top = edit('Zz filler 12'); p.go_back(); back_here(top)
    top = edit('Zz filler 12'); ev("$('name').value='Zz filler 12 renamed';$('name').dispatchEvent(new Event('input',{bubbles:true}))"); p.locator('#save').click(); back_here(top); assert 'Zz filler 12 renamed' in names()
    p.locator('#undo').click(); p.wait_for_timeout(500); assert 'Zz filler 12' in names() and now() == 'All recipes'

    # the + from this tab: the new recipe is shown here, also when a filter would hide it
    ev("groupsFacets={presets:['favorite'],tags:[]};renderList()"); p.wait_for_timeout(300); assert len(names()) == 1
    ev("(()=>{addRecipeToGroup('Rice');addRecipeMenuDraft=newRecipeDraftId})()"); p.wait_for_timeout(700); assert p.locator('#editor #name').count() == 1
    ev("$('name').value='Brand new dish';$('name').dispatchEvent(new Event('input',{bubbles:true}))"); p.locator('#save').click(); p.wait_for_timeout(1200)
    assert now() == 'All recipes' and 'Brand new dish' in names() and not ev('groupsFacetsOn()'), names()
    b0 = row('Brand new dish').bounding_box(); assert 0 <= b0['y'] < 740, b0

    # what opens a group lands on Groups; the bottom bar keeps the tab that was picked
    ev("openMasterCategories('Potatoes')"); p.wait_for_timeout(600); assert now() == 'Groups' and p.locator('.master-category-open').get_attribute('data-category') == 'Potatoes'
    tab('all'); p.locator('#mealBottomNav [data-destination=grocery]').click(); p.wait_for_timeout(400); p.locator('#mealBottomNav [data-destination=groups]').click(); p.wait_for_timeout(400); assert now() == 'All recipes'
    ev("locateRecipeInGroups(meals.find(m=>m.id===51))"); p.wait_for_timeout(600); assert now() == 'Groups' and p.locator('.unassigned-row[data-meal-id="51"]').is_visible()
    # a selection stays inside its group, then the picked tab is back; the same for reordering
    tab('all'); ev("setRecipesTab('all');beginRecipeBulk(meals.find(m=>m.id===2),'Rice')"); p.wait_for_timeout(400); assert now() == 'Groups' and p.locator('#recipeBulkToolbar').is_visible()
    ev("endRecipeBulk()"); p.wait_for_timeout(500); assert now() == 'All recipes' and p.locator('#recipeBulkToolbar').count() == 0
    # tutorials play on Groups and put the tab back
    ev("startMealTour('picked')"); p.wait_for_timeout(900); assert ev('!!mealTour&&recipesTab()') == 'groups'; ev("endMealTour()"); p.wait_for_timeout(500); assert now() == 'All recipes'
    # help on each tab names what is on it
    for key, has, hasnt in (('all', 'Sort', 'Edit groups'), ('groups', 'Edit groups', 'Sort')):
        tab(key); p.locator('#help').click(); p.wait_for_timeout(400); text = p.locator('.help-icon-row b').all_inner_texts(); assert has in text and hasnt not in text and 'Tabs' in p.locator('.help-heading').all_inner_texts(), text
        assert ('Tidy up recipes, and find spice mixes' in p.locator('.help-icon-row').filter(has_text='More').first.inner_text()) == (key == 'all')  # S449
        p.screenshot(path=str(OUT / (tag + '-help-' + key + '.png'))); p.keyboard.press('Escape'); p.wait_for_timeout(200); ev("document.querySelector('.help-heading')?.closest('[role=dialog],.overlay,[style*=fixed]')?.remove()"); p.wait_for_timeout(200)
    # v1058: a mix has the same arrow and height as the other rows; its cart and pencil are behind it. The Mixes group does the same (v617, v1059)
    ev("""(()=>{for(const [i,n] of [[900,'Blackened fish mix'],[901,'Taco seasoning mix with a very long name that wraps']])meals.push({id:i,name:n,cat:'Mixes',rotation:true,ingredients:['1 tsp salt','2 tsp cumin'],instructions:[],spiceMix:{version:1,source:'',sourceName:'',lines:[]}});persist();renderList()})()"""); p.wait_for_timeout(300); tab('all')
    tall = lambda text: row(text).bounding_box()['height']; arrow = lambda text: row(text).locator('.group-recipe-toggle').bounding_box()['x']
    assert tall('Blackened fish mix') == tall('Zz filler 09') and arrow('Blackened fish mix') == arrow('Zz filler 09') and row('Blackened fish mix').locator('button').count() == 2, (arrow('Blackened fish mix'), arrow('Zz filler 09'), row('Blackened fish mix').inner_html())
    for hidden in (False, True):
        ev("document.body.classList.toggle('hide-action-labels',%s)" % str(hidden).lower())
        for text in ('Taco seasoning mix', 'Blackened fish mix'):
            q = row(text); q.locator('.group-recipe-toggle').click(); p.wait_for_timeout(300); q = row(text); assert q.locator('.group-inline-actions button').evaluate_all('l=>l.map(b=>b.getAttribute("aria-label"))') == ['Edit recipe', 'Groceries']
            assert p.evaluate('document.documentElement.scrollWidth') <= 360 and p.locator('.group-inline-panel').count() == 1
        p.screenshot(path=str(OUT / (tag + '-mix-%s.png' % ('icons' if hidden else 'labels'))))
    ev("document.body.classList.remove('hide-action-labels')")
    row('Blackened fish mix').locator('.group-inline-actions button', has_text='Groceries').click(); p.wait_for_timeout(400); assert p.locator('.add-to-groceries-dialog').count() == 1; p.go_back(); p.wait_for_timeout(400); assert p.locator('.add-to-groceries-dialog').count() == 0
    if not row('Blackened fish mix').locator('.group-inline-panel').count(): row('Blackened fish mix').locator('.group-recipe-toggle').click(); p.wait_for_timeout(300)  # an action closes the row, as on every recipe
    row('Blackened fish mix').locator('.master-category-meal-name').first.click(); p.wait_for_timeout(500); assert p.locator('#recipeViewer').is_visible(); p.go_back(); p.wait_for_timeout(500); assert now() == 'All recipes'
    top = edit('Blackened fish mix'); p.locator('#cancel').click(); back_here(top)
    row('Blackened fish mix').locator('.group-recipe-toggle').click(); p.wait_for_timeout(300)
    if row('Blackened fish mix').locator('.group-inline-panel').count(): row('Blackened fish mix').locator('.group-recipe-toggle').click(); p.wait_for_timeout(300)
    assert row('Blackened fish mix').locator('.group-inline-panel').count() == 0
    # v1058: All recipes searches recipes only; Groups finds groups too
    ev("document.querySelectorAll('.toast-dismiss').forEach(x=>x.click())")
    for key, words, hits in (('all', 'Search recipes', 0), ('groups', 'Search recipes or groups', 1)):
        tab(key); box = p.locator('.groups-page-search'); assert box.get_attribute('placeholder') == words == box.get_attribute('aria-label'); box.fill('potatoes'); p.wait_for_timeout(300); assert p.locator('.groups-search-group').count() == hits
        box.fill('safe cooking'); p.wait_for_timeout(300); assert p.locator('.kitchen-note-result').count() == hits  # notes only outside All recipes
        box.fill('qqq'); p.wait_for_timeout(300); assert p.locator('.groups-search-none').inner_text() == ('No matching recipes.' if key == 'all' else 'No matching meals or groups.')
        box.fill('blackened'); p.wait_for_timeout(300); assert p.locator('.groups-search-result').count() == 1; p.screenshot(path=str(OUT / (tag + '-search-%s.png' % key)))
        p.locator('.groups-search-clear').click(); p.wait_for_timeout(500)
    tab('all'); p.locator('.groups-page-search').fill('blackened'); p.wait_for_timeout(300); p.locator('.groups-search-result').click(); p.wait_for_timeout(600); assert p.locator('#recipeViewer').is_visible(); p.go_back(); p.wait_for_timeout(600); assert now() == 'All recipes'; ev("groupsPageSearch='';renderList()"); tab('groups')
    # Kitchen notes (O48): the same title and tabs in the same place; the + adds a note there; a tab this version doesn't know falls back to Groups
    tab('notes'); assert now() == 'Kitchen notes' and p.locator('.master-categories-heading h2').inner_text() == 'Recipes' and spot('.recipes-tabs') == was
    assert p.locator('.add-recipe-fab').get_attribute('aria-label') == 'Add a note' and p.locator('.kitchen-note-row').count() == 7
    ev("(()=>{setRecipesTab('gone');renderList()})()"); p.wait_for_timeout(200); assert now() == 'Groups'
    # v1068: an hour after the Recipes page was last used it opens on Groups; sooner, on the tab it was left on
    nav = lambda key: (p.locator('#mealBottomNav [data-destination=%s]' % key).click(), p.wait_for_timeout(400))
    aged = lambda minutes: ev("localStorage.setItem(RECIPES_USED_KEY,String(Date.now()-%d*60000))" % minutes)
    for left in ('all', 'notes'):
        kept = {'all': 'All recipes', 'notes': 'Kitchen notes'}[left]
        nav('groups'); tab(left); nav('top'); nav('groups'); assert now() == kept
        nav('grocery'); aged(59); nav('groups'); assert now() == kept, 'under an hour keeps the tab'
        nav('grocery'); aged(61); nav('groups'); assert now() == 'Groups', 'over an hour opens on Groups'
    tab('all'); nav('top'); aged(61); p.go_back(); p.wait_for_timeout(500); assert not ev('showTop') and now() == 'Groups', 'Back to Recipes'
    tab('all'); aged(61); row('Zz filler 09').locator('.group-recipe-toggle').click(); p.wait_for_timeout(300); assert now() == 'All recipes', 'never while she is on the page'
    row('Zz filler 09').locator('.master-category-meal-name').first.click(); p.wait_for_timeout(500); aged(61); p.go_back(); p.wait_for_timeout(500); assert now() == 'All recipes', 'Back from a long cook'
    # the app closed on All recipes: away over an hour goes to Meals, then Recipes opens on Groups; after a short break nothing moves
    ev("localStorage.setItem(LAST_ACTIVE_KEY,String(Date.now()-20*60000))"); assert ev('returnToMealsAfterIdle()') is False and now() == 'All recipes'
    assert ev("localStorage.setItem(LAST_ACTIVE_KEY,String(Date.now()-61*60000)),localStorage.setItem(RECIPES_USED_KEY,String(Date.now()-61*60000)),returnToMealsAfterIdle()") is True; p.wait_for_timeout(300); nav('groups'); assert now() == 'Groups'
    ev("meals=meals.filter(m=>!m.spiceMix);persist()")  # the made-up mixes above are too bare to load again
    tab('all'); nav('top'); aged(61); p.reload(); p.wait_for_timeout(1200); nav('groups'); assert now() == 'Groups', 'a fresh start'
    tab('all'); p.reload(); p.wait_for_timeout(1200)
    if ev('showTop'): nav('groups')
    assert now() == 'All recipes', 'a reload within the hour'
    if 'test' in name: assert not p.evaluate("Object.keys(localStorage).some(k=>/^mealRotation(RecipesTab|RecipesUsed|AllRecipesSort)V1$/.test(k))"), 'the test app must not touch the real app\'s remembered tab'
    # no recipes at all
    ev("(()=>{window.keep=meals;setRecipesTab('all');meals=[];renderList({readOnly:true})})()"); p.wait_for_timeout(200); assert 'No recipes yet.' in p.locator('#list').inner_text(); ev("meals=window.keep;renderList({readOnly:true})")
    assert not errors, errors
    print('PASS', name, 'v1058'); c.close()


with sync_playwright() as pw:
    b = pw.chromium.launch()
    for n in (sys.argv[1:] or ["index.html", "meal-rotation-test.html"]): run(b, n)
    b.close()
