"""S310: similar Shopping List items share one row (one-list view): what merges by itself and what must not, Unmerge, Merge items, ticking, dragging, Undo, by-meal view unchanged.
Both app files. Run: python3 tests/v1031_merge_similar_browser.py"""
import json, sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
sb.fixture.HOOK += "window.h1031={x:src=>eval(src)};"
OUT = Path('/tmp/v1031'); OUT.mkdir(exist_ok=True)
A = ['2–4 tsp lime juice', '2 medium onions', '1 tsp dried oregano', '1/2 cup fresh cilantro', '1 lemon', '2 green onions', '1 can corn', '1 tsp oregano', 'fresh mint, basil and parsley', '2 tbsp freshly grated ginger or Ginger paste']
B = ['1 tbsp fresh lime juice', 'Lime wedges', '3 onions', '2 tbsp fresh oregano leaves', 'chopped cilantro', '1 yellow onion', '2 cups corn', '1 cup mint leaves', '1 tsp fresh ginger', '1 cup orange juice', '2 oranges', '1 scallion']


def run(browser, name):
    app = name.split('.')[0]; st = 'testStorage' if 'test' in name else 'localStorage'
    c, p, errors, _ = sb.open_page(browser, name, height=740)
    ev = lambda code: p.evaluate('h1031.x(%s)' % json.dumps(code)); wait = lambda ms=300: p.wait_for_timeout(ms)
    shot = lambda n: (wait(250), p.screenshot(path=str(OUT / ('%s-%s.png' % (app, n)))))
    def draw(): ev("showTop=true;allMealsActive=false;aiTabActive=false;groceryTabActive=true;editId=null;renderList({readOnly:true})"); wait(100)
    fam = lambda t, o='': ev('groceryMergeFamily(%s,%s)' % (json.dumps(t), json.dumps(o)))
    # rules: what is one item, and what has to stay apart
    for same in (['2–4 tsp lime juice', '1 tbsp fresh lime juice', 'Lime wedges', 'zest of 1 lime', '3 limes', 'juice of 2 limes'], ['1 onion', 'diced onion', '2 medium onions'], ['1 tsp fresh ginger', '2 tbsp freshly grated ginger or Ginger paste', 'minced ginger'], ['2 egg yolks', '3 eggs'], ['2 scallions', '1 cup sliced green onions'],
                 ['cherry tomatoes', '1 quart cherry or grape tomatoes', '1 pint grape tomatoes'], ['1 can kidney beans', '1 can kidney beans with liquid', '1 can kidney beans, undrained', '1 can kidney beans, drained and rinsed'], ['1 can diced tomatoes', '1 can diced tomatoes with juice', '1 can diced tomatoes in their juices'], ['1 cup jasmine rice', '1 cup uncooked jasmine rice'], ['¼ cup Parmesan cheese', '1 oz Parmesan'], ['2 jalapeños', '2 jalapeño peppers']):
        assert len({fam(t) for t in same}) == 1 and fam(same[0]), [(t, fam(t)) for t in same]
    for a, b in (('1 lime', '1 lemon'), ('1 onion', '2 green onions'), ('1 onion', '1 red onion'), ('2 tomatoes', '1 can tomatoes'), ('1 tsp ginger', '1 tsp fresh ginger'), ('1 tsp oregano', 'fresh oregano leaves'), ('1 cup orange juice', '2 oranges'), ('2 tomatoes', '1 cup diced tomatoes'), ('1 bottle lime juice', '2 limes'), ('1 cup milk', '1 can coconut milk'), ('ground beef', 'beef chuck roast'), ('1 cup butter', 'peanut butter'), ('1 garlic clove', '1 tsp garlic powder'), ('4 bell peppers', '1 tsp pepper'), ('1 can kidney beans with liquid', '1 can cannellini beans with liquid'), ('cherry tomatoes', '2 tomatoes'), ('1 cup milk or heavy cream', '1 cup heavy cream'), ('2 tbsp butter or olive oil', '2 tbsp olive oil'), ('1 cup jasmine rice', '1 cup cooked jasmine rice'), ('1 cup Parmesan', '1 cup shredded Parmesan')):
        assert fam(a) != fam(b), (a, b, fam(a))
    # nothing is cut off before the food has been named
    for line, want in (('1 cup cooked, chopped bacon', '1 cup cooked, chopped bacon'), ('1 lb peeled, deveined shrimp', '1 lb peeled, deveined shrimp'), ('2 cups cooked chicken, diced', '2 cups cooked chicken'), ('1 large onion, sliced', '1 large onion')):
        assert ev('groceryShoppingText(%s)' % json.dumps(line)) == want, line
    assert fam('Your favorite toppings: lettuce, salsa') == ''
    assert [ev('groceryFamilyName(readIngredientMaster(),%s)' % json.dumps(k)) for k in ('kidney bean', 'cherry tomato', 'cremini mushroom', 'chicken breast')] == ['Kidney beans', 'Cherry tomatoes', 'Cremini mushrooms', 'Chicken breast']
    # her picture: two recipes this week, plus typed items
    ev("""(()=>{const rows=[];for(const plan of mealPlans)for(const e of getDisplayedWeekdayMealsForPlan(plan))if(e.meal&&!rows.includes(e.meal))rows.push(e.meal);const sel={};
      meals.forEach(m=>{m.ingredients=[];sel[String(m.id)]=[]});const [a,b]=rows;a.ingredients=%s;b.ingredients=%s;for(const m of [a,b])sel[String(m.id)]=[...m.ingredients];%s.setItem('mealRotationSelectedIngredientsV1',JSON.stringify(sel));
      %s.setItem('mealRotationGroceryViewV1','combined');showMealPlanTabs=true;masterGroceryExcludedPlanIds=new Set();masterGroceryExcludedMealKeys=new Set();syncIngredientMaster()})()""" % (json.dumps(A), json.dumps(B), st, st))
    ev('saveManualGroceryItems(%s)' % json.dumps([{'id': 't1', 'text': 'Limes', 'checked': False}, {'id': 't2', 'text': 'Key limes', 'checked': False}, {'id': 't3', 'text': 'Paper towels', 'checked': False}]))
    draw()
    merged = lambda n: p.locator('.grocery-merged').filter(has=p.locator('> .master-grocery-item .grocery-ingredient-name', has_text=n)).first
    sub = lambda n: merged(n).locator('.grocery-merged-amounts').text_content()
    names = lambda: p.locator('.grocery-merged > .master-grocery-item .grocery-ingredient-name').all_inner_texts()
    assert sorted(names()) == ['Cilantro', 'Ginger', 'Green onions', 'Limes', 'Onions'], names()
    for t in ('2–4 tsp lime juice', '1 tbsp fresh lime juice', 'Lime wedges', 'Limes'): assert t in sub('Limes'), sub('Limes')
    assert p.evaluate("[...document.querySelectorAll('.grocery-merged')].every(e=>getComputedStyle(e.querySelector('.grocery-merged-items')).display==='none')")
    top = lambda: p.evaluate("[...document.querySelectorAll('.grocery-aisle[data-aisle=produce] .grocery-fold-items>*')].map(e=>e.dataset.shopName)")
    t = top(); assert t.index('Key limes') == t.index('Limes') + 1, t; assert abs(t.index('Yellow onion') - t.index('Onions')) <= 2, t
    assert p.evaluate('document.documentElement.scrollWidth<=innerWidth'); shot('merged')
    # tick all, tick one, Undo
    merged('Limes').locator('> .master-grocery-item input').click(); wait()
    assert ev("manualGroceryItems()[0].checked") and ev("[...getMasterGroceryItems()].filter(([k,i])=>/lime/i.test(i.line)).every(([k,i])=>groceryItemChecked(k,i))"); assert not ev("[...getMasterGroceryItems()].some(([k,i])=>/onion/.test(i.line)&&groceryItemChecked(k,i))"); shot('ticked')
    p.get_by_role('button', name='Undo', exact=True).first.click(); wait(); draw(); assert not ev("manualGroceryItems()[0].checked") and not merged('Limes').locator('> .master-grocery-item input').is_checked()
    merged('Limes').locator('.grocery-ingredient-name').first.click(); wait(); body = merged('Limes').locator('.grocery-merged-items'); assert body.is_visible() and body.locator('.grocery-recipe-link').count() == 3; shot('open')
    # Unmerge is on the top line, across from the name, with its right edge where the pencils end; typed lines have a pencil too
    box = lambda sel: merged('Limes').locator(sel).first.bounding_box(); un, nm, pen = box('.grocery-unmerge'), box('.grocery-ingredient-name'), box('.grocery-merged-items .iconbtn:visible')
    assert merged('Limes').locator('.grocery-unmerge').count() == 1 and abs(un['y'] + un['height'] / 2 - nm['y'] - nm['height'] / 2) < 3 and un['x'] > nm['x'] + 40 and abs(un['x'] + un['width'] - pen['x'] - pen['width']) <= 10, (un, nm, pen)
    assert body.locator('.manual-grocery-item .manual-grocery-edit').evaluate_all('e=>e.length>0&&e.every(b=>b.offsetWidth>0)')
    body.locator('input[aria-label="Lime wedges"]').click(); wait(); head = merged('Limes').locator('> .master-grocery-item input'); assert not head.is_checked() and head.evaluate('e=>e.indeterminate'); assert merged('Limes').locator('.grocery-merged-got').text_content() == 'Lime wedges'; assert merged('Limes').locator('.grocery-merged-items').is_visible()
    merged('Limes').locator('.grocery-merged-items input[aria-label="Lime wedges"]').click(); wait()
    # Unmerge: remembered, still neighbours; Undo; again
    def unmerge(n): 
        if not merged(n).locator('.grocery-unmerge').is_visible(): merged(n).locator('.grocery-ingredient-name').first.click(); wait()
        merged(n).locator('.grocery-unmerge').click(); wait()
    unmerge('Limes'); assert 'Limes' not in names() and 'Limes unmerged.' in p.locator('.serving-undo-toast').inner_text(); shot('unmerged')
    texts = p.evaluate("[...document.querySelectorAll('.grocery-aisle[data-aisle=produce] .grocery-fold-items>*')].map(e=>e.dataset.shopText)"); at = [i for i, x in enumerate(texts) if 'lime' in x.lower()]; assert len(at) == 5 and at == list(range(at[0], at[0] + 5)), texts
    p.locator('.serving-undo-toast button', has_text='Undo').click(); wait(); assert 'Limes' in names(); unmerge('Limes'); draw(); assert 'Limes' not in names()
    # Merge items: two of them only; then with something the app missed; typed name; search
    def menu(): p.get_by_role('button', name='More grocery options').click(); wait(); p.get_by_role('button', name='Merge items', exact=True).click(); wait()
    dlg = p.locator('.grocery-merge-dialog'); pop = p.locator('.ingredient-master-pop')
    pick = lambda t: dlg.locator('.grocery-section-item').filter(has=p.get_by_text(t, exact=True)).locator('input').click()
    save = lambda: dlg.get_by_role('button', name='Merge the ticked items').click()
    menu(); assert dlg.get_by_role('button', name='Merge the ticked items').is_disabled(); shot('pick'); pick('2–4 tsp lime juice'); pick('Lime wedges'); save(); wait(); shot('name')
    p.go_back(); wait(); assert dlg.count() and not pop.count(); save(); wait(); pop.get_by_role('button', name='Merge', exact=True).click(); wait()
    n = names(); assert len(n) == 5 and ev('groceryShop().merge.groups')[0]['keys'] == ['line:lime juice', 'line:lime wedges'], (n,ev('groceryShop().merge'))
    menu(); dlg.get_by_label('Search your list').fill('lime'); wait(); assert dlg.locator('.grocery-section-item').count() == 4
    for i in range(4): dlg.locator('.grocery-section-item input').nth(i).click()
    save(); wait(); pop.get_by_label('Type a name').last.click(); pop.get_by_role('button', name='Merge', exact=True).click(); assert 'Type a name' in pop.locator('.ingredient-master-error').inner_text()
    pop.locator('input[type=text]').fill('All the limes for the week and a long name that wraps'); p.keyboard.press('Enter'); wait(); assert any(x.startswith('All the limes') for x in names()), names(); assert len(ev('groceryShop().merge.groups')) == 1; assert merged('All the limes').locator('.grocery-merged-items > *:not(button)').count() == 5; shot('by-hand')
    draw(); unmerge('All the limes'); rec = ev('groceryShop().merge'); print(rec); assert not rec['groups']
    # picking every line of an unmerged item puts the usual merge back
    ev("saveGroceryShop({...groceryShop(),merge:{apart:['lime'],groups:[]}})"); draw(); menu()
    for t in ('2–4 tsp lime juice', '1 tbsp fresh lime juice', 'Lime wedges', 'Limes'): pick(t)
    save(); wait(); pop.locator('label', has_text='Lime').first.click(); picked = pop.locator('input[type=radio]:checked').evaluate('e=>e.nextElementSibling.textContent'); pop.get_by_role('button', name='Merge', exact=True).click(); wait(); assert ev('groceryShop().merge.apart') == [], (picked, ev('groceryShop().merge')); assert merged(picked).locator('.grocery-merged-items > *:not(button)').count() == 4
    ev("saveGroceryShop({...groceryShop(),merge:{apart:[],groups:[]}})"); draw()
    # Different foods merged by hand cross sections; Cancel changes nothing
    menu(); pick('Paper towels'); pick('1 yellow onion'); dlg.get_by_role('button', name='Cancel').click(); wait(); assert not ev('groceryShop().merge.groups')
    # drag a merged row to another section: all its items go, and come back
    def drag(n, to):
        a = merged(n).locator('.grocery-ingredient-name').first; a.scroll_into_view_if_needed(); a = a.bounding_box(); x, y = a['x'] + 20, a['y'] + 8; p.mouse.move(x, y); p.mouse.down(); p.wait_for_timeout(650); b = p.locator('.grocery-aisle[data-aisle="%s"] .grocery-fold-items' % to).bounding_box(); ty = min(b['y'] + 12, 600); p.mouse.move(x, y + 15, steps=3); p.mouse.move(x, ty, steps=12); wait(400); p.mouse.up(); wait()
    ev('window.scrollTo(0,0)'); p.set_viewport_size({'width': 360, 'height': 2400}); draw(); p.wait_for_timeout(200)
    a = merged('Ginger').locator('.grocery-ingredient-name').first.bounding_box(); b = p.locator('.grocery-aisle[data-aisle=other] .grocery-fold-items').bounding_box(); x, y = a['x'] + 20, a['y'] + 8
    p.clock.resume(); p.mouse.move(x, y); p.mouse.down(); p.wait_for_timeout(700); p.mouse.move(x, y + 20, steps=4); p.mouse.move(x, b['y'] + b['height'] - 4, steps=14); p.wait_for_timeout(300); p.mouse.up(); p.wait_for_timeout(400)
    assert merged('Ginger').evaluate("e=>e.closest('.grocery-aisle').dataset.aisle") == 'other', ev('groceryShop().moved'); assert set(ev('Object.values(groceryShop().moved)')) == {'other'} and len(ev('groceryShop().moved')) == 2; draw(); assert merged('Ginger').evaluate("e=>e.closest('.grocery-aisle').dataset.aisle") == 'other'
    p.set_viewport_size({'width': 360, 'height': 740})
    # master list combine: unmerging keeps each wording's own amount
    ev("saveIngredientMaster(ingredientMasterCombine(readIngredientMaster(),['onion','yellow onion'],'onion','Onions',true))"); draw(); assert '6 onions' in p.locator('.master-grocery-list').inner_text().lower(), p.locator('.master-grocery-list').inner_text()
    ev("saveGroceryShop({...groceryShop(),merge:{apart:['onion'],groups:[]}})"); draw(); full = p.locator('.master-grocery-list').inner_text(); assert '1 yellow onion' in full and '6 onions' not in full.lower(), full
    # expand and collapse all, by-meal view, bad data, backup field
    p.get_by_role('button', name='More grocery options').click(); wait(); p.get_by_role('button', name='Expand all', exact=True).click(); wait(); assert merged('Limes').locator('.grocery-merged-items').is_visible()
    ev("%s.setItem('mealRotationGroceryViewV1','meal')" % st); draw(); assert not p.locator('.grocery-merged').count(); p.get_by_role('button', name='More grocery options').click(); wait(); mb = p.get_by_role('button', name='Merge items', exact=True); assert mb.is_disabled(), mb.evaluate('e=>e.outerHTML'); p.go_back(); wait()
    assert ev("groceryMergeRecord({apart:[1,'',null],groups:[null,{id:'a'},{id:'b',name:'x',keys:[]}]})") == {'apart': [], 'out': [], 'groups': []}
    assert not errors, errors; print('PASS', name); c.close()


if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path='/usr/bin/chromium')
        for n in ('index.html', 'meal-rotation-test.html'): run(b, n)
        b.close()
