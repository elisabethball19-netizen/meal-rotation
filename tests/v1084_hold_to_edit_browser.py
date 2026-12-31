"""S340: hold any item and let go to edit it, on every page. Moving the finger, an icon, an action button and a tap keep what they did. Real touch input (CDP), both app files.
Run: python3 tests/v1084_hold_to_edit_browser.py"""
import json, sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
sb.fixture.HOOK += "window.h1084={x:src=>eval(src)};"
OUT = Path('/tmp/v1084'); OUT.mkdir(exist_ok=True)
DATA = 'JSON.stringify([meals,mealPlans.map(p=>[p.id,p.name,p.weekdayCategories]),cats])'
LONG = 'Slow Roasted Boneless Pork Shoulder with Charred Chimichurri and Pickled Onions'


def run(browser, name):
    app = name.split('.')[0]; st = 'testStorage' if 'test' in name else 'localStorage'
    c, p, errors, _ = sb.open_page(browser, name, height=800)
    cdp = c.new_cdp_session(p)
    ev = lambda code: p.evaluate('h1084.x(%s)' % json.dumps(code))
    wait = lambda n=300: p.wait_for_timeout(n)
    shot = lambda n: (wait(), p.screenshot(path=str(OUT / ('%s-%s.png' % (app, n)))))
    def finger(kind, x=0, y=0): cdp.send('Input.dispatchTouchEvent', {'type': kind, 'touchPoints': [] if kind == 'touchEnd' else [{'x': x, 'y': y}]})
    def hold(el, move=0, ms=650, keep=None, dx=None):
        el.evaluate("e=>e.scrollIntoView({block:'center',behavior:'instant'})"); wait(80); b = el.bounding_box(); x, y = b['x'] + (dx or min(b['width'] / 2, 40)), b['y'] + min(b['height'] / 2, 16)
        finger('touchStart', x, y); wait(ms)
        if keep: shot(keep)
        for i in range(1, 9) if move else (): finger('touchMove', x, y + move * i / 8); wait(30)
        finger('touchEnd'); wait(450)
    # what is open now: the recipe editor's recipe, or the top window's name
    top = lambda: p.evaluate("()=>{const d=[...document.querySelectorAll('[role=dialog]')].filter(e=>e.getClientRects().length&&getComputedStyle(e).visibility!=='hidden').at(-1);return d?(d.getAttribute('aria-label')||d.querySelector('h3,strong')?.textContent):null}")
    editing = lambda: ev("editId===null?null:meals.find(m=>String(m.id)===String(editId))?.name")
    value = lambda: p.evaluate("()=>[...document.querySelectorAll('[role=dialog] input[type=text]')].map(e=>e.value)")
    def leave():
        for _ in range(3):
            if editing() is None and top() is None: break
            p.go_back(); wait(400)
        assert editing() is None and top() is None, (editing(), top())
    # (opening the recipe editor also writes the week's grocery ticks out in full, with or without a hold)
    def same(before, label): assert ev(DATA) == before, label + ' changed something'
    def edits(el, meal, label, **k):
        before = ev(DATA); hold(el, **k); got = editing(); assert got == meal, (label, meal, got, top()); leave(); same(before, label)
    def opens(el, title, label, text=None, **k):
        before = ev(DATA); hold(el, **k); got = top(); assert got and title in got, (label, title, got, editing())
        if text is not None: assert text in value(), (label, text, value())
        leave(); same(before, label)
    def nothing(el, label, **k):
        hold(el, **k); assert editing() is None and top() is None, (label, editing(), top())

    # ---- Meals: this week, next week, sides, other meals
    ev("Object.assign(meals.find(m=>m.id===2),{name:%s});meals.find(m=>m.id===2).serveWithEntriesV1=[{id:'butter',type:'simple',name:'Butter',ingredients:[],always:true},{id:'fx',type:'fixed',recipeId:10,mealId:10,always:true}];persist();follow126.home()" % json.dumps(LONG)); wait()
    card = p.locator('.plan-meal-card[data-meal-id="2"]').first
    edits(card.locator('.mealname').first, LONG, 'week card', keep='week-card-held')
    nothing(card.locator('.mealname').first, 'moved finger', move=60, ms=100)
    ev('follow126.home()'); wait()  # the test clock stands still, and the card ignores taps for 0.7 s after a swipe
    card.locator('.mealname').first.click(); wait(); assert ev('!!recipeViewer'), 'a tap still opens the recipe'; p.go_back(); wait(500); assert not ev('!!recipeViewer')
    card.locator('button[aria-label^="Meal actions"]').click(); wait(400)
    side = card.locator('.inline-side-row'); assert side.count() >= 1, card.inner_text()
    simple = card.locator('.inline-side-row', has=p.locator('span.inline-side-name', has_text='Butter'))
    opens(simple.locator('.inline-side-name'), 'Rename side', 'typed side', 'Butter', keep='side-held')
    if card.locator('button.inline-side-name').count():
        n = card.locator('button.inline-side-name').first; edits(n, n.inner_text(), 'recipe side')
        card = p.locator('.plan-meal-card[data-meal-id="2"]').first
    if not card.locator('.shared-meal-action-grid:visible').count(): card.locator('button[aria-label^="Meal actions"]').click(); wait(400)
    b = card.locator('.shared-meal-action-grid button:visible').nth(2); hold(b); assert editing() is None, 'an action button is not an item'
    while top(): p.go_back(); wait(300)
    ev("follow126.home(1)"); wait(400); nxt = p.locator('.plan-meal-card .mealname').first; edits(nxt, nxt.inner_text(), 'next week card')
    ev("follow126.home()"); wait()
    ev("mealPlans[0].extraMealsV1=[{id:'x1',mealId:'10'},{id:'x3',name:'Takeout',ingredients:[]}];saveActiveMealPlan(false);persist();follow126.home()"); wait()
    x = p.locator('.extra-meal-row .extra-meal-name'); edits(x.first, x.first.inner_text(), 'other meal'); opens(x.nth(1), 'Rename meal', 'typed other meal', 'Takeout', keep='other-meals-held')
    ev("(()=>{const l=plannedMealsFor();putPlannedMeal(l,'2027-01-16',{custom:true,name:'Pizza night'});putPlannedMeal(l,'2027-01-17',meals.find(m=>m.id===3));savePlannedMeals(activePlanId,l);follow126.home()})()"); wait()
    y = p.locator('.planned-ahead-card .plan-span-name'); assert y.count() >= 2, y.count(); opens(y.first, 'Rename meal', 'planned typed dinner', 'Pizza night', keep='planned-held')
    edits(p.locator('.planned-ahead-card .plan-span-name').nth(1), ev("meals.find(m=>m.id===3).name"), 'planned recipe'); hold(p.locator('.planned-ahead-title').first); assert top(), 'the card name opens its window'; print('  planned card:', top()); leave()

    # ---- Menu page
    ev("showTop=true;allMealsActive=true;aiTabActive=false;groceryTabActive=false;showMealPlanTabs=true;setWeekMenu(true);render()"); wait(400)
    closed = p.locator('.days-collapsible:not([open])>summary', has=p.locator('.days-summary', has_text='Green vegetables')).first; edits(closed, 'Green vegetables', 'closed Menu day', keep='menu-day-held')
    ev("document.querySelectorAll('.days-collapsible').forEach(d=>d.open=true)"); wait()
    m = p.locator('.days-mealname:visible'); assert m.count(), 'Menu lists meals'; edits(m.first, m.first.inner_text(), 'Menu page', keep='menu-held')

    ev("showMealPlanTabs=false")
    # ---- Recipes: groups, rows, All recipes, search, notes
    ev("showTop=false;allMealsActive=false;setRecipesTab('groups');renderList({readOnly:true})"); wait(400)
    cat = p.locator('.master-category-card[data-category]:not([data-category=""]) .master-category-title').first; group = cat.locator('xpath=ancestor::section|ancestor::div[contains(@class,"master-category-card")]').last.get_attribute('data-category')
    opens(cat, 'Edit group', 'group name', group, keep='group-held')
    cat = p.locator('.master-category-card[data-category="%s"] .master-category-title' % group); cat.click(); wait(500)
    rows = p.locator('.master-category-card[data-category="%s"] .master-category-meal:visible' % group); assert rows.count(), 'the open group lists its meals'
    r = rows.first; n = ev("meals.find(m=>String(m.id)===%s).name" % json.dumps(r.get_attribute('data-meal-id')))
    edits(r.locator('.master-category-meal-name').first, n, 'group row name', keep='group-row-held'); shot('group-open')
    assert not ev('recipeBulkMode'), 'a hold no longer selects'
    rows = p.locator('.master-category-card[data-category="%s"] .master-category-meal:visible' % group)
    edits(rows.first, n, 'group row, blank part', dx=rows.first.bounding_box()['width'] - 90)
    if rows.count() > 1:
        order = lambda: rows.evaluate_all("x=>x.map(e=>e.dataset.mealId)"); o = order(); hold(rows.first.locator('.master-category-meal-name').first, move=90); assert editing() is None and top() is None, 'hold and drag opens nothing'; print('  drag changed order:', order() != o); ev("follow126.state&&0")
    ev('renderList({readOnly:true})'); wait()
    box = rows.first.locator('.recipe-bulk-check input'); assert box.count(), 'tick boxes are there without holding'; rows.first.locator('.recipe-bulk-check').click(); wait(); assert ev('[recipeBulkMode,recipeBulkIds.size]') == [True, 1], ev('[recipeBulkMode,recipeBulkIds.size]')
    hold(rows.nth(1)); assert editing() is None, 'while meals are ticked a hold edits nothing'
    if ev('!!recipeViewer'): p.go_back(); wait(500)
    ev('endRecipeBulk()'); wait()
    ev("setRecipesTab('all');renderList({readOnly:true})"); wait(400); a = p.locator('.all-recipes-row .master-category-meal-name').nth(1); edits(a, a.inner_text(), 'All recipes row', keep='all-held')
    s = p.locator('.groups-page-search'); s.click(); s.fill('pork'); wait(400); hit = p.locator('.groups-search-result').first; edits(hit, hit.locator('.groups-search-name').inner_text(), 'search result', keep='search-held')
    ev("groupsPageSearch='';setRecipesTab('notes');renderList({readOnly:true})"); wait(400); note = p.locator('.kitchen-note-row').first; title = note.inner_text(); opens(note, 'Edit note', 'kitchen note', keep='note-held')
    note = p.locator('.kitchen-note-row').first; note.click(); wait(400); assert top() and 'Edit' not in top(), top(); leave()

    # ---- a group planned for a weekday: a hold edits it, dragging still says why it can't move
    ev("weekdayCategories.Friday=['%s'];mealPlans[0].weekdayCategories={...weekdayCategories};saveActiveMealPlan();persist();setRecipesTab('groups');renderList({readOnly:true})" % group); wait()
    cat = p.locator('.master-category-card[data-category="%s"] .master-category-title' % group); opens(cat, 'Edit group', 'group with a weekday', group); toast = lambda: p.locator('#aiToast').count()
    cat = p.locator('.master-category-card[data-category="%s"] .master-category-title' % group); hold(cat, move=60); assert top() is None; print('  dragging it:', p.locator('#aiToast').all_inner_texts())
    ev("meals.push({id:900,cat:'',name:'Lost Soup',rotation:true,ingredients:['1 leek']});persist();renderList({readOnly:true})"); wait()

    # ---- Recipe page: the name, an ingredient, notes and tags; a tap still ticks, a held step still edits its links
    ev("Object.assign(meals.find(m=>m.id===2),{notes:'Rest it 20 minutes.',labels:['Sunday']});persist();follow126.home()"); wait()
    def recipe(): ev("recipeViewer||openSavedMealRecipe(meals.find(m=>m.id===2))"); wait(500)
    recipe(); ing = p.locator('.recipe-viewer-ingredients .cooking-item').first; done = lambda: p.locator('.recipe-viewer-ingredients .cooking-item').first.get_attribute('aria-pressed'); was = done()
    p.locator('[aria-label="Edit ingredients"]').click(); wait(600); pencil = p.evaluate("()=>document.querySelector('#list,main,body').innerText.length&&[...document.querySelectorAll('textarea')].filter(e=>e.getClientRects().length).length"); assert editing() == LONG
    p.go_back(); wait(600); recipe(); hold(p.locator('.recipe-viewer-ingredients .cooking-item').first, keep='ingredient-held'); assert editing() == LONG and p.evaluate("()=>[...document.querySelectorAll('textarea')].filter(e=>e.getClientRects().length).length") == pencil, 'the same page as the pencil'
    p.go_back(); wait(600); assert ev('!!recipeViewer'), 'Back returns to the recipe'; assert done() == was, 'a hold does not tick it'
    p.locator('.recipe-viewer-ingredients .cooking-item').first.click(); wait(); assert done() != was, 'a tap ticks it'
    for sel, word in (('.recipe-viewer-notes', 'notes'), ('.recipe-viewer-tags', 'tags')):
        hold(p.locator(sel), keep=word + '-held'); d = p.locator('#recipeSectionDialog'); assert d.count() == 1 and word in d.inner_text().lower(), (word, d.count()); d.locator('[aria-label=Cancel]').click(); wait()
    for big in (False, True):
        ev('toggleRecipeHeaderCollapse(%s)' % ('false' if big else 'true')); wait()
        hold(p.locator('.recipe-header h1' if big else '.recipe-collapsed-name'), keep='recipe-name-held-' + str(big)); assert editing() == LONG, big; p.go_back(); wait(600); recipe()
    hold(p.locator('.recipe-viewer-steps .cooking-item').first); assert ev('!!recipeViewer.linkEdit') and editing() is None, 'a held step still edits its ingredient links'; ev("recipeViewer.linkEdit=null;renderRecipeViewer()"); p.go_back(); wait(600)
    if ev('!!recipeViewer'): p.go_back(); wait(600)
    assert not ev('!!recipeViewer')

    # ---- Shopping List: a section name, a meal's heading; its sheets; the master list
    def shop(view): ev("%s.setItem('mealRotationGroceryPeriodV1','current');%s.setItem('mealRotationGroceryViewV1','%s');showTop=true;allMealsActive=false;aiTabActive=false;groceryTabActive=true;editId=null;renderList({readOnly:true})" % (st, st, view)); wait()
    shop('combined'); h = p.locator('.grocery-aisle .grocery-fold-toggle').first; sec = p.locator('.grocery-aisle .grocery-fold-name').first.inner_text(); opens(h, 'Edit section', 'store section', sec, keep='section-held')
    item = p.locator('.grocery-aisle .grocery-ingredient-name').first; hold(item); assert top() == 'Edit grocery item', top(); leave()
    shop('meal'); h = p.locator('.grocery-meal-title').first; edits(h, h.evaluate("e=>e.lastChild.textContent"), 'meal heading', keep='meal-heading-held')
    shop('combined'); ev("openStoreOrder(()=>{})"); wait(); r = p.locator('.store-order-row span').first; hold(p.locator('.store-order-row').first, dx=90); assert top() == 'Edit section', top(); leave()
    ev("saveGroceryShop({...groceryShop(),stores:{...groceryShop().stores,list:[{id:'store-0',name:'Walmart'},{id:'store-1',name:'Costco'}]}})"); shop('combined'); p.click('#settings'); wait(500); g = p.locator('details', has=p.locator('[data-store-tabs]')).last; g.evaluate('e=>{e.open=true}'); before = p.locator('.grocery-store-row input').evaluate_all('x=>x.map(e=>e.checked)')
    hold(p.locator('.grocery-store-row', has_text='Costco'), keep='store-held', dx=60); assert top() == 'Edit store' and 'Costco' in value(), (top(), value()); p.go_back(); wait(); assert p.locator('.grocery-store-row input').evaluate_all('x=>x.map(e=>e.checked)') == before, 'its tick stays'
    ev("document.getElementById('settings').click()"); wait(); leave(); shop('combined')
    ev("openIngredientMaster()"); wait(); hold(p.locator('.ingredient-master-cat-toggle').first, keep='master-held'); assert top() == 'Edit section', top(); p.go_back(); wait(); leave()
    assert not errors, errors
    c.close(); print('ok', name)


if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for name in sys.argv[1:] or ('index.html', 'meal-rotation-test.html'): run(b, name)
        b.close()
