"""O47: with store tabs, ticking on All picks items (never bought) to move to a store or take off the week; + beside the tabs adds a store; hold and drag reorders the tabs without changing the main store.
Both app files. Run: python3 tests/v1038_store_picks_browser.py"""
import json, sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
sb.fixture.HOOK += "window.h1038={x:src=>eval(src)};"
OUT = Path('/tmp/v1038'); OUT.mkdir(exist_ok=True)
LONG = 'Boneless skinless chicken thighs from the family pack, about 3 lbs'
A = ['2–4 tsp lime juice', '2 medium onions', '1 lb ground pork', '1 cup sour cream']
B = ['Lime wedges', '1 lb ground pork', '1 cup rice']
TYPED = ['Baby spinach', LONG, 'Milk', 'Paper towels']


def run(browser, name):
    app = name.split('.')[0]; st = 'testStorage' if 'test' in name else 'localStorage'
    c, p, errors, _ = sb.open_page(browser, name, height=740); p.set_default_timeout(6000)
    ev = lambda code: p.evaluate('h1038.x(%s)' % json.dumps(code)); wait = lambda ms=200: p.wait_for_timeout(ms)
    shot = lambda n: (wait(), p.screenshot(path=str(OUT / ('%s-%s.png' % (app, n)))))
    def draw(): ev("showTop=true;allMealsActive=false;aiTabActive=false;groceryTabActive=true;editId=null;renderList({readOnly:true})"); wait(100)
    ev("""(()=>{const rows=[];for(const plan of mealPlans)for(const e of getDisplayedWeekdayMealsForPlan(plan))if(e.meal&&!rows.includes(e.meal))rows.push(e.meal);const sel={};
      meals.forEach(m=>{m.ingredients=[];sel[String(m.id)]=[]});const [a,b]=rows;a.ingredients=%s;b.ingredients=%s;for(const m of [a,b])sel[String(m.id)]=[...m.ingredients];%s.setItem('mealRotationSelectedIngredientsV1',JSON.stringify(sel));
      %s.setItem('mealRotationGroceryViewV1','combined');showMealPlanTabs=true;masterGroceryExcludedPlanIds=new Set();masterGroceryExcludedMealKeys=new Set();syncIngredientMaster()})()""" % (json.dumps(A), json.dumps(B), st, st))
    ev('saveManualGroceryItems(%s)' % json.dumps([{'id': 't%d' % i, 'text': t, 'checked': False} for i, t in enumerate(TYPED)]))
    ev("%s.setItem('sharedHandoffV1:restock',JSON.stringify({app:'task-planner',version:1,writtenAt:'x',items:[{id:'r1',name:'Dish soap',since:5,bought:false,at:0}]}))" % st); draw()
    bought = lambda: (ev("manualGroceryItems().filter(i=>i.checked).map(i=>i.text)"), ev("[...getMasterGroceryItems()].filter(([k,l])=>groceryItemChecked(k,l)).map(([,l])=>l.line)"), ev("restockGroceries(true).filter(i=>i.checked).length"))
    NONE = ([], [], 0); tab = lambda n: (p.locator('.grocery-store-tabs [role=tab]', has_text=n).click(), wait()); tabs = lambda: p.locator('.grocery-store-tabs [role=tab]').all_inner_texts()
    # a row by its words: a typed one, a recipe line, a merged row or a Restock one
    row = lambda t: p.locator('.master-grocery-list .master-grocery-item:not(.grocery-merged-items *)').filter(has_text=t).first
    box = lambda t: row(t).locator(':scope>input,:scope>.grocery-checkbox-target>input').first
    bar = p.locator('.grocery-pick-bar'); act = lambda n: (bar.get_by_role('button', name=n, exact=True).click(), wait()); at = lambda t: ev("groceryStoresFor([{text:%s}])[0]" % json.dumps(t)); toast = lambda: p.locator('.serving-undo-toast').inner_text()
    to = lambda n: (p.locator('.keep-meal-choice', has_text=n).locator('input').click(), wait(350)); struck = lambda t: row(t).evaluate("e=>getComputedStyle(e.querySelector('.grocery-ingredient-name')||e.querySelector('.manual-grocery-text>span')).textDecorationLine")
    undo = lambda: (ev("document.getElementById('undo').click()"), wait()); redo = lambda: (ev("document.getElementById('redo').click()"), wait())
    def menu(n):
        if n == 'Stores': ev('(()=>{document.getElementById("sg")?.remove();const w=document.createElement("div"),g=groceriesSettingsGroup();w.id="sg";w.style.cssText="position:fixed;inset:0;z-index:9000;background:#fff;overflow:auto;padding:12px";g.open=true;w.append(g);document.body.append(w);decoratePreferenceSwitches(w);const t=w.querySelector("[data-store-tabs] input");if(!t.checked)t.click()})()'); return wait()
        p.get_by_role('button', name='More grocery options').click(); wait(); p.get_by_role('button', name=n, exact=True).click(); wait()
    # no store tabs: an ordinary shopping list
    assert not bar.is_visible(); box('Milk').click(); wait(); assert bought()[0] == ['Milk'] and struck('Milk') == 'line-through' and not bar.is_visible(); box('Milk').click(); wait(); assert bought() == NONE
    ev("(()=>{const list=['Walmart','Costco','Fred Meyer'].map((name,i)=>({id:'store-'+i,name}));saveGroceryShop({...groceryShop(),stores:{...groceryShop().stores,list}})})()"); draw()
    assert tabs() == ['All', 'Walmart', 'Costco', 'Fred Meyer'] and 'Tick items here' in p.locator('[data-page-tip]').inner_text(); shot('all')
    # ticking on All picks; nothing is bought, and one step of nothing is left behind in Undo
    depth = ev('history.length'); box('Milk').click(); box('Limes').click(); box('ground pork').click(); wait(); assert bar.is_visible() and '3 selected' in bar.inner_text() and bought() == NONE and ev('history.length') == depth and struck('Milk') == 'none'; shot('picked')
    assert p.evaluate("(()=>{const b=document.querySelector('.grocery-pick-bar').getBoundingClientRect(),n=document.querySelector('.grocery-pick-bar .unassigned-bulk-count').getBoundingClientRect();return b.left>=0&&b.right<=innerWidth&&n.height<24&&document.documentElement.scrollWidth<=innerWidth})()")
    act('Move'); shot('move'); assert 'Move 3 items to' in p.locator('[role=dialog]').inner_text(); to('Costco'); assert p.locator('.serving-undo-toast').count()==0 and not bar.is_visible(); shot('moved')
    assert [at(x) for x in ('Milk', 'Lime wedges', '2 tsp lime juice', '1 lb ground pork', 'Baby spinach')] == ['store-1'] * 4 + ['store-0'] and bought() == NONE; undo(); assert at('Milk') == 'store-0' and at('Lime wedges') == 'store-0'; redo(); assert at('Milk') == 'store-1'
    # it is remembered; a "just this week" choice gives way
    ev("(()=>{const s=groceryShop(),w=groceryShownWeeks()[0];saveGroceryShop({...s,stores:{...s.stores,week:{milk:{[w]:['store-2']}}}})})()"); draw(); assert at('Milk') == 'store-2'; box('Milk').click(); act('Move'); to('Walmart'); assert at('Milk') == 'store-0' and p.locator('.serving-undo-toast').count()==0
    # Back and the X leave everything as it was; the picks go when the tab changes
    box('Milk').click(); act('Move'); p.go_back(); wait(); assert bar.is_visible() and at('Milk') == 'store-0'; act('Stop selecting'); assert not bar.is_visible() and not box('Milk').is_checked()
    box('Milk').click(); tab('Costco'); assert not bar.is_visible(); tab('All'); assert not bar.is_visible() and not box('Milk').is_checked()
    # on a store's tab a tick is still "bought"; All shows it crossed out and can still move it
    tab('Costco'); box('ground pork').click(); wait(); assert len(bought()[1]) == 1; tab('All'); assert struck('ground pork') == 'line-through' and not box('ground pork').is_checked(); shot('bought-on-all'); box('ground pork').click(); act('Move'); to('Fred Meyer'); assert at('1 lb ground pork') == 'store-2' and len(bought()[1]) == 1
    tab('Fred'); assert box('ground pork').is_checked(); box('ground pork').click(); wait(); tab('All'); assert bought() == NONE
    # Select all / Deselect all pick on All; Remove takes picks off this week in one step, Restock stays
    menu('Select all'); n = p.locator('.grocery-pick:checked').count(); assert n == p.locator('.grocery-pick').count() and '%d selected' % n in bar.inner_text() and bought() == NONE; shot('all-picked'); menu('Deselect all'); assert not bar.is_visible()
    box('Dish soap').click(); assert bar.get_by_role('button', name='Remove').is_disabled(); box('Limes').click(); box('Paper towels').click(); act('Remove'); assert '2 items removed from this week' in toast() and 'Restock' in toast() and not row('Limes').count() and not row('Paper towels').count() and row('Dish soap').count(); shot('removed')
    undo(); draw(); assert row('Limes').count() and row('Paper towels').count(); box('Dish soap').click(); act('Move'); to('Costco'); assert at('Dish soap') == 'store-1' and bought() == NONE
    # an open merged row has no boxes of its own; a closed section counts what is left to buy, not what is picked
    row('Limes').locator('.grocery-ingredient-name').click(); wait(); assert not p.locator('.grocery-merged-items input[type=checkbox]').count(); shot('merged-open'); row('Limes').locator('.grocery-ingredient-name').click(); wait()
    box('Milk').click(); f = p.locator('.grocery-aisle[data-aisle=dairy] .grocery-fold-toggle'); f.click(); assert '2 left' in f.inner_text(), f.inner_text(); f.click(); act('Stop selecting')
    # by meal
    p.get_by_role('button', name='More grocery options').click(); p.wait_for_timeout(300); p.get_by_role('button', name='Group by meal').click(); wait(); box('1 cup rice').click(); box('Baby spinach').click(); assert '2 selected' in bar.inner_text() and bought() == NONE; shot('by-meal'); act('Move'); to('Fred Meyer'); assert at('1 cup rice') == at('Baby spinach') == 'store-2'; p.get_by_role('button', name='More grocery options').click(); p.wait_for_timeout(300); p.get_by_role('button', name='Show as one list').click(); wait()
    # drag a tab: the order changes, the main store does not
    cdp = c.new_cdp_session(p); fin = lambda k, x=0, y=0: cdp.send('Input.dispatchTouchEvent', {'type': k, 'touchPoints': [] if k == 'touchEnd' else [{'x': x, 'y': y}]})
    wait(900); top = lambda: (p.evaluate('scrollTo(0,0)'), wait(100))  # the closed menu's own Back step puts the old scroll place back first
    def hold(n, target=None):
        top(); b = p.locator('.grocery-store-tabs [role=tab]', has_text=n).bounding_box(); x, y = b['x'] + b['width'] / 2, b['y'] + 20; fin('touchStart', x, y); wait(650)
        if target is not None: [(fin('touchMove', x + (target - x) * i / 8, y), wait(30)) for i in range(1, 9)]
        fin('touchEnd'); wait(500)
    top(); was = {t: at(t) for t in TYPED + ['1 lb ground pork', 'Lime wedges']}; w = p.locator('.grocery-store-tabs [role=tab]', has_text='Walmart').bounding_box(); hold('Costco', w['x'] + 8)
    assert tabs() == ['All', 'Costco', 'Walmart', 'Fred Meyer'], tabs(); assert {t: at(t) for t in was} == was and ev('groceryShop().stores.list[0].name') == 'Walmart' and at('Something new') == 'store-0'; shot('reordered')
    draw(); assert tabs()[1] == 'Costco'; undo(); assert tabs()[1] == 'Walmart'; redo(); top(); a = p.locator('.grocery-store-tabs [role=tab]', has_text='All').bounding_box(); hold('Fred', a['x'] + 4); assert tabs() == ['All', 'Fred Meyer', 'Costco', 'Walmart'], tabs()
    p.locator('.grocery-store-tabs [role=tab]', has_text='Costco').press('Alt+ArrowLeft'); wait(); assert tabs() == ['All', 'Costco', 'Fred Meyer', 'Walmart']
    box('Milk').click(); act('Move'); assert p.locator('.keep-meal-choice').all_inner_texts() == ['Costco', 'Fred Meyer', 'Walmart'] and p.locator('.keep-meal-choice input:checked').input_value() == 'store-0'; p.go_back(); wait(); act('Stop selecting')
    menu('Stores'); assert [t.split('\n')[0] for t in p.locator('#sg .grocery-store-row:has(input:checked)').all_inner_texts()] == ['Walmart', 'Costco', 'Fred Meyer'] and 'Main store' in p.locator('#sg .grocery-store-row').first.inner_text(), p.locator('.grocery-store-row').all_inner_texts(); ev('document.getElementById("sg").remove()')
    # a hold without moving opens the store; the All tab is not one
    dlg = p.locator('.grocery-store-pop'); wait(700); hold('Costco'); assert dlg.count() and dlg.get_by_label('Store name').input_value() == 'Costco'; p.go_back(); wait(800); assert not dlg.count(); hold('All'); assert not dlg.count()
    # + adds a store and opens its list; cancel adds nothing
    plus = p.locator('.grocery-store-tabs').get_by_role('button', name='Add a store'); plus.scroll_into_view_if_needed(); shot('plus'); plus.click(); wait(); p.go_back(); wait(300); assert len(tabs()) == 4
    plus.click(); wait(); dlg.get_by_label('Store name').fill('Natural Grocers by Vitamin Cottage'); dlg.get_by_role('button', name='Save store').click(); wait(400); assert tabs()[-1].startswith('Natural') and p.locator('.grocery-store-tabs [aria-selected=true]').inner_text().startswith('Natural'); shot('added')
    assert p.locator('.serving-undo-toast').count()==0; ev("()=>document.getElementById('undo').click()"); wait(); assert len(tabs()) == 4 and p.locator('.grocery-store-tabs [aria-selected=true]').inner_text() == 'All'
    # the three dots menu: no Stores; trip groceries and company snacks only with Task Planner, or as picked in Settings
    def more(): p.get_by_role('button', name='More grocery options').click(); wait(); r = p.locator('.more-option-label').all_inner_texts(); shot('menu%d' % len(r)); p.go_back(); wait(300); return r
    r = more(); assert 'Stores' not in r and 'Store sections' in r and not any('trip' in x or 'snacks' in x for x in r), r
    # and only while one is planned: past ones don't count, today and far ahead do, each kind by itself
    def cal(**days): ev("%s.setItem('sharedHandoffV1:taskCalendar',JSON.stringify({app:'task-planner',version:1,days:Object.fromEntries(Object.entries(%s).map(([k,v])=>[shiftPlanDate(cookingLocalDate(new Date()),Number(k.slice(1).replace('m','-'))),v]))}))" % (st, json.dumps(days))); r = more(); return ('Add trip groceries' in r, 'Add company snacks' in r)
    T, C = {'trip': {'id': 't', 'name': 'Boise'}}, {'company': {'id': 'c', 'name': 'Grandma'}}
    assert [cal(), cal(dm1={**T, **C}), cal(d0=T), cal(d0=C), cal(d40=C), cal(d40=T), cal(d2=C, d9=T)] == [(False, False), (False, False), (True, False), (False, True), (False, True), (True, False), (True, True)]
    cal(d40=C); ev("saveEventGroceryItems?.('company',[{id:'x',name:'Chips'}])") if ev("typeof saveEventGroceryItems==='function'") else None; menu('Add company snacks'); assert 'Company snacks' in p.locator('.event-grocery-window').inner_text(); shot('far-company'); ev("document.querySelector('.event-grocery-window').remove()"); cal(d2=C, d9=T)
    p.evaluate("h1038.x('(()=>{const g=groceriesSettingsGroup();g.open=true;g.id=\"sg\";document.body.append(g)})()')"); g = p.locator('#sg'); sw = lambda t: g.locator('label', has_text=t).locator('input'); assert sw('Offer trip groceries').is_checked() and g.locator('[data-event-groceries=trip]').is_visible() and g.locator('[data-store-tabs]').is_visible()
    sw('Offer trip groceries').click(); wait(); assert not g.locator('[data-event-groceries=trip]').is_visible() and g.locator('[data-event-groceries=company]').is_visible(); p.evaluate("document.getElementById('sg').remove()"); r = more(); assert 'Add trip groceries' not in r and 'Add company snacks' in r
    # without the All tab every list ticks as bought
    ev("saveGroceryShop({...groceryShop(),stores:{...groceryShop().stores,noAll:true}})"); draw(); assert p.locator('.grocery-store-tabs [aria-selected=true]').inner_text() == 'Costco'; box('Limes').click(); wait(); assert bought()[1] and not bar.is_visible()
    # the meal tabs still drag (they share the code)
    ev("mealPlans.length>1||(mealPlans.push({...JSON.parse(JSON.stringify(mealPlans[0])),id:'second',name:'Lunch'}));groceryTabActive=false;renderList({readOnly:true})"); wait()
    ids = lambda: ev('mealPlans.map(p=>p.id)'); before = ids(); wait(900); top(); t = p.locator('.meal-plan-tab'); b0, b1 = t.nth(0).bounding_box(), t.nth(1).bounding_box(); fin('touchStart', b1['x'] + 30, b1['y'] + 20); wait(1000); [(fin('touchMove', b1['x'] + 30 + (b0['x'] + 5 - b1['x'] - 30) * i / 8, b1['y'] + 20), wait(30)) for i in range(1, 9)]; fin('touchEnd'); wait(300); assert ids()[:2] == before[:2][::-1], (before, ids())
    assert not errors, errors
    print(name, 'ok'); c.close()


with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path='/opt/pw-browsers/chromium')
    for f in (sys.argv[1:] or ['index.html', 'meal-rotation-test.html']): run(b, f)
    b.close()
