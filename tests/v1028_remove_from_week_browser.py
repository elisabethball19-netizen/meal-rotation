"""S307: hold a Shopping List item to edit it (hold and move still drags); the trash in Edit grocery item takes it off the shown week's list only, with Undo and
Put back removed items. The recipe, its grocery switches, the master list and other weeks keep it. Real touch input (CDP), both app files.
Run: python3 tests/v1028_remove_from_week_browser.py"""
import json, sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
sb.fixture.HOOK += "window.h1028={x:src=>eval(src)};"
OUT = Path('/tmp/v1028'); OUT.mkdir(exist_ok=True)
LONG = 'Slow Roasted Boneless Pork Shoulder with Charred Chimichurri and Pickled Onions'


def run(browser, name):
    app = name.split('.')[0]; st = 'testStorage' if 'test' in name else 'localStorage'
    c, p, errors, _ = sb.open_page(browser, name, height=800)
    cdp = c.new_cdp_session(p)
    ev = lambda code: p.evaluate('h1028.x(%s)' % json.dumps(code))
    shot = lambda n: (p.wait_for_timeout(250), p.screenshot(path=str(OUT / ('%s-%s.png' % (app, n)))))
    wait = lambda n=250: p.wait_for_timeout(n)
    def draw(period='current', view='combined'):
        ev("%s.setItem('mealRotationGroceryPeriodV1','%s');%s.setItem('mealRotationGroceryViewV1','%s');showTop=true;allMealsActive=false;aiTabActive=false;groceryTabActive=true;editId=null;renderList({readOnly:true})" % (st, period, st, view)); wait(100)
    def finger(kind, x=0, y=0): cdp.send('Input.dispatchTouchEvent', {'type': kind, 'touchPoints': [] if kind == 'touchEnd' else [{'x': x, 'y': y}]})
    def hold(el, move=0):
        el.evaluate("e=>e.scrollIntoView({block:'center',behavior:'instant'})"); wait(50); b = el.bounding_box(); x, y = b['x'] + 30, b['y'] + min(b['height'] / 2, 14)
        finger('touchStart', x, y); wait(650)
        for i in range(1, 9) if move else (): finger('touchMove', x, y + move * i / 8); wait(35)
        finger('touchEnd'); wait(300)
    names = lambda: p.locator('.grocery-ingredient-name').evaluate_all("x=>x.map(e=>e.firstChild.textContent)")
    item = lambda t: p.locator('.grocery-ingredient-name', has_text=t).first
    dialog = p.get_by_role('dialog', name='Edit grocery item', exact=True)
    trash = lambda: dialog.locator('button[aria-label^="Remove from"]')
    note = lambda: p.locator('.serving-undo-toast')
    undo = lambda: (ev("document.getElementById('undo').click()"), wait())
    redo = lambda: (ev("document.getElementById('redo').click()"), wait())
    kept = lambda: ev("JSON.stringify([meals.map(m=>m.ingredients),%s.getItem('mealRotationSelectedIngredientsV1'),%s.getItem('mealRotationIngredientMasterV1'),mealPlans])" % (st, st))
    removed = lambda: ev('groceryRemovals()')
    full = {period: ev("getGroceryContributions(false,'%s').map(s=>s.id)" % period) for period in ('current', 'next', 'both')}
    assert full['current'] and full['next'], full

    # by store section: a hold opens the pencil's window; X, Back and a tap outside change nothing
    draw(); before = names(); first = before[0]; was = kept()
    hold(item(first)); assert dialog.count() == 1, 'hold opens the editor'; shot('window')
    assert dialog.locator('.meal-unified-actions button').evaluate_all("x=>x.map(b=>b.getAttribute('aria-label'))") == ['Save grocery item', "Remove from this week's list", 'Cancel']
    m = dialog.locator('.meal-unified-actions button svg').evaluate_all('x=>x.map(e=>{const r=e.getBoundingClientRect();return [Math.round(r.width),Math.round(r.top+r.height/2)]})'); assert len(set(map(tuple, m))) == 1, m
    dialog.get_by_role('button', name='Cancel', exact=True).click(); wait(); assert not dialog.count() and names() == before
    hold(item(first)); p.go_back(); wait(); assert not dialog.count() and names() == before and p.locator('.master-grocery-list').is_visible()
    # a tap still shows the meal and pencil, and the pencil opens the same window
    item(first).click(); wait(); assert not dialog.count(); p.locator('.grocery-source-edit:visible').first.click(); wait(); assert dialog.count() == 1
    # typing something first and then the trash: the trash wins, the typed words are not saved
    dialog.locator('.manual-grocery-field').first.fill('something else'); words = ev("%s.getItem('mealRotationGroceryTextOverridesV1')" % st)
    trash().click(); wait(); assert not dialog.count() and first not in names() and len(names()) == len(before) - 1, names()
    assert ev("%s.getItem('mealRotationGroceryTextOverridesV1')" % st) == words
    assert note().inner_text().startswith(first) and "removed from this week's list." in note().inner_text(), note().inner_text(); shot('removed')
    assert kept() == was, 'recipe, switches, master list and plan are untouched'
    assert ev("getGroceryContributions(false,'next').map(s=>s.id)") == full['next'], 'next week keeps everything'
    assert ev("getGroceryContributions(true).length") >= len(full['current']), 'the bookkeeping list still sees it'
    note().get_by_role('button', name='Undo').click(); wait(); assert names() == before and removed() == []
    redo(); assert first not in names(); undo(); assert names() == before

    # hold and move still drags, and opens nothing
    sec = p.locator('.grocery-aisle').filter(has=p.locator('.master-grocery-item:nth-child(2)')).first
    if sec.count():
        rows = lambda: sec.locator('.grocery-ingredient-name').all_inner_texts(); o = rows(); hold(sec.locator('.grocery-ingredient-name').first, move=70)
        assert not dialog.count() and rows() != o and sorted(rows()) == sorted(o), (o, rows()); undo()

    # an open item shows the pencil in the store icon's exact place, never both; closed, the store icon is back
    ev("%s.setItem('mealRotationShoppingLinksV1','walmart')" % st); draw(); one = p.locator('.master-grocery-item').nth(1); one.locator('.grocery-ingredient-name').scroll_into_view_if_needed()
    icons = lambda: one.locator('.grocery-row-actions>*').evaluate_all("x=>x.filter(e=>e.getClientRects().length).map(e=>{const s=e.querySelector('svg').getBoundingClientRect(),n=e.closest('.master-grocery-item').querySelector('.grocery-ingredient-name').getBoundingClientRect();return [e.className.includes('shopping')?'store':'pencil',Math.round(s.left+s.width/2),Math.round(s.top+s.height/2-n.top-11)]})")
    if one.locator('.grocery-recipe-source').is_visible(): one.locator('.grocery-ingredient-name').click()
    shut = icons(); one.locator('.grocery-ingredient-name').click(); wait(); opened = icons(); shot('open-item')
    assert [i[0] for i in shut] == ['store'] and [i[0] for i in opened] == ['pencil'] and abs(shut[0][1] - opened[0][1]) <= 1 and abs(opened[0][2]) <= 3, (shut, opened)
    one.locator('.grocery-ingredient-name').click(); wait(); assert icons() == shut

    # reload keeps it off; the three dots put it back, with Undo; the row is only there when something is off
    more = p.get_by_role('button', name='More grocery options'); back = p.get_by_role('button', name='Put back removed items', exact=True)
    more.click(); wait(); assert not back.count(); p.get_by_role('button', name='Close grocery options').click(); wait(1200)
    hold(item(first)); trash().click(); wait(); ev("%s.setItem('mealRotationShowPlanTabsV1','false')" % st)  # the fixture hides its second meal only in memory
    p.reload(); wait(600); draw(); assert first not in names()
    more.click(); wait(); shot('menu'); back.click(); wait(400); assert names() == before and note().count()==0; undo(); assert first not in names(); redo(); assert names() == before
    ev("%s.removeItem('mealRotationGroceryRemovedV1')" % st)

    # next week on screen: that week only
    draw('next'); n = names(); hold(item(n[0])); assert trash().get_attribute('aria-label') == "Remove from next week's list"; trash().click(); wait(); assert n[0] not in names() and "next week's list" in note().inner_text()
    draw(); assert names() == before; draw('next'); undo(); assert names() == n
    # both weeks on screen: what the row holds
    draw('both'); b = names(); hold(item(b[0])); trash().click(); wait(); assert len(names()) == len(b) - 1; undo(); assert names() == b

    # one item for several meals: by section the trash takes the whole row, by meal only that meal's
    ev("meals.filter(m=>m.rotation).forEach(m=>{m.ingredients=[...m.ingredients,'2 cups zucchini'];m.name=m.id===2?%s:m.name});(()=>{const v=JSON.parse(%s.getItem('mealRotationSelectedIngredientsV1')||'{}');for(const m of meals)if(v[m.id])v[m.id].push('2 cups zucchini');%s.setItem('mealRotationSelectedIngredientsV1',JSON.stringify(v))})();syncIngredientMaster();persist()" % (json.dumps(LONG), st, st)); draw('both')
    z = lambda: ev("getGroceryContributions(false,groceryPeriod).filter(s=>s.original.includes('zucchini')).length"); total = z(); assert total > 1, total
    row = p.locator('.grocery-ingredient-name', has_text='zucchini'); assert row.count() == 1; hold(row); assert dialog.locator('.grocery-contribution-field').count() == total; shot('several-meals')
    trash().click(); wait(); assert z() == 0 and not row.count(); undo(); assert z() == total and row.count() == 1
    draw('both', 'meal'); assert row.count() == total; hold(row.first); assert dialog.count() == 1, 'hold works by meal too'; shot('by-meal'); trash().click(); wait(); assert z() == total - 1 and row.count() == total - 1; shot('by-meal-removed')
    draw('both'); assert row.count() == 1; undo(); assert z() == total

    # moved to another day it stays off; one of two cookings off never hides the other; another meal brings it
    src = "{id:JSON.stringify([%s,'2 cups zucchini',0]),planId:mealPlans[0].id,mealId:%s,scheduledDate:cookingLocalDate(new Date(mealPlanWeekStart(mealPlans[0]).getTime()+%d*864e5+36e5))}"
    mk = lambda occ, meal, day: src % (json.dumps(json.dumps(occ)), meal, day)
    hidden = lambda sources, taken, rest='[]': ev("(()=>{const taken=[%s],rest=[%s],left=new Set(rest.map(groceryRemovalKey)),list=taken.map(s=>({id:s.id,key:groceryRemovalKey(s),week:grocerySourceWeek(s),date:s.scheduledDate,...(left.has(groceryRemovalKey(s))?{}:{all:true})}));return removedGrocerySources([%s],list).size})()" % (','.join(taken), ','.join(rest if isinstance(rest, list) else []), ','.join(sources)))
    a, a2, other, nextw = mk(['Mon'], 2, 0), mk(['Wed'], 2, 2), mk(['Tue'], 3, 1), mk(['Mon2'], 2, 7)
    assert hidden([a], [a]) == 1 and hidden([a2], [a]) == 1, 'moved within the week'
    assert hidden([other], [a]) == 0 and hidden([nextw], [a]) == 0
    assert hidden([a, a2], [a], [a2]) == 1 and hidden([a2], [a], [a2]) == 0, 'one of two'
    # broken data, old records, a full phone
    for bad in ('"no"', '{}', '[1,null,{"id":5}]', '{'): ev("%s.setItem('mealRotationGroceryRemovedV1',%s)" % (st, json.dumps(bad))); assert ev('groceryRemovals()') == []; draw(); assert row.count() == 1
    ev("saveGroceryRemovals([{id:'x',key:'k',week:'2020-01-01',date:'2020-01-02'}])"); assert ev("%s.getItem('mealRotationGroceryRemovedV1')" % st) is None

    # typed items: off this week, with Undo; one that repeats keeps repeating
    ev("%s.setItem('mealRotationRegularGroceriesV1',JSON.stringify([{id:'r1',name:'Eggs',amount:'',repeat:true}]));saveManualGroceryItems([{id:'e',text:'Eggs',checked:false,regularId:'r1'},{id:'k',text:'Paper towels',checked:true}])" % st); draw()
    typed = lambda: ev('manualGroceryItems().map(i=>[i.text,i.checked])')
    for text, says in (('Eggs', "It's back next week."), ('Paper towels', "removed from this week's list.")):
        hold(p.locator('.manual-grocery-text', has_text=text)); trash().click(); wait(); assert text not in str(typed()) and says in note().inner_text(), note().inner_text(); 
        if text == 'Eggs': shot('repeating'); assert ev('regularGroceryItems().length') == 1
        undo(); assert typed() == [['Eggs', False], ['Paper towels', True]], typed()
    hold(p.locator('.manual-grocery-text', has_text='Eggs')); trash().click(); wait(); ev('refreshRepeatingRegularItems()'); assert ['Eggs', False] in typed()
    # it travels in a backup
    draw(); hold(row); trash().click(); wait(); assert ev("Object.hasOwn(captureBackupStorage(),'mealRotationGroceryRemovedV1')")
    for width in (320, 412): p.set_viewport_size({'width': width, 'height': 800}); hold(p.locator('.grocery-ingredient-name').first); assert p.evaluate('document.documentElement.scrollWidth<=innerWidth') and trash().is_visible(); dialog.get_by_role('button', name='Cancel', exact=True).click(); wait()
    assert not errors, errors
    c.close(); print('PASS', name)


if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for n in sys.argv[1:] or ('index.html', 'meal-rotation-test.html'):
            run(b, n)
        b.close()
