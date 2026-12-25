"""v929 (S254, Task Planner D9): supplies marked Running low in Task Planner show on the Shopping List under Restock. Shown in both views,
ticks kept and tied to one time of running low, hide checked, Select all / Deselect all with Undo, no doubles with Additional items,
Start next week puts bought ones away (Undo brings them back), cleared in Task Planner = gone here, bad data ignored, live refresh.
Both app files. Run: python3 tests/v929_restock_groceries_browser.py"""
import json, sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
sb.fixture.HOOK += "window.h929={x:src=>eval(src)};"
LONG = 'Unscented extra-gentle laundry detergent for the sensitive-skin wash, the big blue jug'


def run(browser, name):
    c, p, errors, _ = sb.open_page(browser, name)
    pre = 'mealRotationTestSandboxV1:' if 'test' in name else ''; key = pre + 'sharedHandoffV1:restock'
    ev = lambda code: p.evaluate('h929.x(%s)' % json.dumps(code))
    items = [{'id': 's1', 'name': 'Trash bags', 'since': 100}, {'id': 's2', 'name': LONG, 'since': 200}, {'id': 's3', 'name': 'Sponges', 'since': 300}]
    def hand(v): p.evaluate('([k,v])=>localStorage.setItem(k,typeof v==="string"?v:JSON.stringify({app:"task-planner",version:1,writtenAt:"x",items:v}))', [key, v])
    def draw(): ev("showTop=true;allMealsActive=false;aiTabActive=false;groceryTabActive=true;editId=null;renderList({readOnly:true})")
    row = lambda i: p.locator('.restock-groceries [data-restock-id=%s]' % i)
    rows = lambda: p.eval_on_selector_all('.restock-groceries [data-restock-id]', 'e=>e.map(x=>x.dataset.restockId+(x.querySelector("input").checked?"*":"")).join()')
    ev('follow126.seed()'); draw(); assert rows() == '' and p.locator('.restock-groceries').count() == 0, 'no heading without supplies'
    for bad in ['{oops', '[]', '{"app":"x","version":1,"items":[{"id":"a","name":"b"}]}', [None, {'id': 5, 'name': 'x'}, {'id': 'q', 'name': ' '}]]:
        hand(bad); draw(); assert p.locator('.restock-groceries').count() == 0, bad
    ev("saveManualGroceryItems([{id:'m1',text:'2 cartons oat milk',checked:false}])")
    hand(items)
    for view in ('combined', 'meal'):
        ev("localStorage.setItem('mealRotationGroceryViewV1','%s')" % view if not pre else "testStorage.setItem('mealRotationGroceryViewV1','%s')" % view); draw()
        assert rows() == 's1,s2,s3' and p.locator('.restock-groceries h3').inner_text() == 'Restock', view
        assert p.evaluate("document.querySelector('.restock-groceries').previousElementSibling.querySelector('h3').textContent") == ('Additional items' if view == 'meal' else p.locator('.grocery-aisle h3').last.inner_text()), 'Restock comes last (S281: store sections in the one list)'
        assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
        a, b = [p.evaluate("s=>{const r=document.querySelector(s),i=r.querySelector('input').getBoundingClientRect(),t=r.querySelector('.manual-grocery-text').getBoundingClientRect(),k=r.querySelector('.grocery-shopping-link')?.getBoundingClientRect();return [i.x,i.width,t.x,k&&k.width]}", s) for s in ('[data-manual-id=m1]', '[data-restock-id=s1]')]
        assert a == b, ('same columns as Additional items', a, b)
        p.locator('.restock-groceries').scroll_into_view_if_needed(); p.screenshot(path='/tmp/v929-%s-%s.png' % (name.split('.')[0], view))
    undo = ev('history.length')
    row('s1').locator('.manual-grocery-text').click(); assert rows() == 's1*,s2,s3', 'a tap on the name ticks it'
    draw(); assert rows() == 's1*,s2,s3' and ev('history.length') == undo
    p.locator('[aria-label="Hide checked groceries"]').click(); assert rows() == 's2,s3'
    p.locator('[aria-label="Show checked groceries"]').click(); assert rows() == 's1*,s2,s3'
    items[0]['since'] = 150; hand(items); draw(); assert rows() == 's1,s2,s3', 'low again: unticked'
    # Select all, Undo, Redo
    row('s3').locator('input').click(); ev('groceryMenuState.tickAll(true)'); assert rows() == 's1*,s2*,s3*' and ev('groceryMenuState.selectOff') and not ev('groceryMenuState.deselectOff')
    ev("document.getElementById('undo').click()"); draw(); assert rows() == 's1,s2,s3*', rows()
    ev("document.getElementById('redo').click()"); draw(); assert rows() == 's1*,s2*,s3*', rows()
    ev('groceryMenuState.tickAll(false)'); assert rows() == 's1,s2,s3'
    # the same item under Additional items
    ev("saveManualGroceryItems([{id:'m1',text:'Sponges',checked:false}])"); draw(); assert rows() == 's1,s2', 'shown once'
    p.locator('[data-manual-id=m1] input').click(); assert rows() == 's1,s2' and ev("restockTicks().s3.since") == 300, 'ticked together'
    p.locator('[data-manual-id=m1] input').click(); assert ev("restockTicks().s3.off") is True
    p.locator('[data-manual-id=m1] input').click()
    items[2]['since'] = 350; hand(items); draw(); assert rows() == 's1,s2,s3', 'an older tick there does not hide a supply that ran low again'
    ev("saveManualGroceryItems([])"); draw()
    # Start next week
    row('s1').locator('input').click(); assert rows() == 's1*,s2,s3'
    ev('advanceWholeGroceryWeek(false,false)'); draw(); assert rows() == 's2,s3', 'bought is put away: ' + rows()
    ev("document.getElementById('undo').click()"); draw(); assert rows() == 's1*,s2,s3', 'Undo brings it back: ' + rows()
    ev("document.getElementById('redo').click()"); draw(); assert rows() == 's2,s3', rows()
    # the Start next week window itself
    row('s2').locator('input').click(); ev("startNextWeekAllowed=()=>true;openRotateOptions(false)"); p.locator('.start-next-week-dialog button', has_text='Start next week').click(); p.wait_for_timeout(700)
    draw(); assert rows() == 's3', 'Start next week window: ' + rows()
    ev("document.getElementById('undo').click()"); draw(); assert rows() == 's2*,s3', rows()
    row('s2').locator('input').click()
    items[0]['since'] = 400; hand(items); draw(); assert rows() == 's2,s3,s1', 'low again after it was put away'
    # live refresh when she comes back, and cleared in Task Planner
    hand(items[:1]); p.evaluate("window.dispatchEvent(new Event('focus'))"); p.wait_for_timeout(100); assert rows() == 's1'
    hand(items[1:]); p.evaluate("k=>window.dispatchEvent(new StorageEvent('storage',{key:k}))", key); p.wait_for_timeout(100); assert rows() == 's2,s3', 'both apps open: ' + rows()
    ev("openManualGroceryEditor()"); hand(items[:1]); p.evaluate("window.dispatchEvent(new Event('focus'))"); assert p.locator('.manual-grocery-field').count() == 1, 'an open window is left alone'
    p.locator('.meal-unified-actions [aria-label=Cancel]').last.click(); p.wait_for_timeout(300)
    hand([]); draw(); assert p.locator('.restock-groceries').count() == 0
    # S257: what Task Planner is told, and rows it has already cleared
    out = lambda: {x['id']: x['done'] for x in json.loads(p.evaluate('k=>localStorage.getItem(k)', key + 'Ticks'))['ticks']}
    undo = lambda: ev("document.getElementById('undo').click()")
    a = [{'id': 'a', 'name': 'Bleach', 'since': 900}, {'id': 'b', 'name': 'Soap', 'since': 950}]; hand(a); draw(); assert rows() == 'a,b'
    row('a').locator('input').click(); assert out()['a'] is True and 'b' not in out()
    hand(a[1:]); draw(); assert rows() == 'a*,b', 'cleared on Restock, still ticked here, same place: ' + rows()
    row('a').locator('input').click(); assert rows() == 'a,b' and out()['a'] is False, 'unticked: sent, and the row stays'
    hand(a); draw(); assert rows() == 'a,b', 'back on Restock: once'
    hand(a[1:]); draw(); assert rows() == 'b', 'then taken off there: gone here'; hand(a); draw(); assert rows() == 'a,b'
    ev('groceryMenuState.tickAll(true)'); assert out()['a'] and out()['b']; hand([]); draw(); assert rows() == 'a*,b*'
    undo(); draw(); assert rows() == 'a,b' and out()['a'] is False and out()['b'] is False, 'Undo is sent too'
    hand(a); draw(); row('a').locator('input').click(); hand(a[1:]); draw()
    ev('advanceWholeGroceryWeek(false,false)'); draw(); assert rows() == 'b' and out()['a'] is True, 'put away, still told as bought'
    undo(); draw(); assert rows() == 'a*,b' and out()['a'] is True
    # ticked in Task Planner: shown ticked here; the latest tap wins
    ev("localStorage.setItem(RESTOCK_TICKS_KEY,'{}')" if not pre else "testStorage.setItem(RESTOCK_TICKS_KEY,'{}')"); now = ev('Date.now()'); q = [{'id': 'q', 'name': 'Foil', 'since': 5, 'bought': True, 'at': now - 9000}, {'id': 'r', 'name': 'Wax', 'since': 6}]; hand(q); draw(); assert rows() == 'q*,r', rows()
    row('q').locator('input').click(); assert rows() == 'q,r' and out()['q'] is False, 'unticked here'
    q[0]['at'] = now + 60000; hand(q); draw(); assert rows() == 'q*,r', 'ticked there again'
    ev('advanceWholeGroceryWeek(false,false)'); draw(); assert rows() == 'q*,r', 'a tap later than Start next week still shows'
    q[0]['at'] = now - 9000; hand(q); draw(); assert rows() == 'r', 'put away: ' + rows()
    q[0] = {'id': 'q', 'name': 'Foil', 'since': 5, 'at': now + 90000}; hand(q); draw(); assert rows() == 'q,r', 'unticked there later: back here'
    ev("localStorage.setItem(RESTOCK_TICKS_KEY,JSON.stringify({b:{since:950}}))" if not pre else "testStorage.setItem(RESTOCK_TICKS_KEY,JSON.stringify({b:{since:950}}))"); ev('saveRestockTicks(restockTicks())'); assert out() == {'b': True}, 'ticks from v929 are sent'
    ev("saveRestockTicks({old:{since:1,name:'x',at:'2020-01-01T00:00:00.000Z'}})"); ev("saveRestockTicks(restockTicks())"); assert 'old' not in ev('restockTicks()'), 'old ticks are cleaned up'
    # S259: every ticked row on the Shopping List is muted and crossed out, in both views; recipe names under it are not
    hand([{'id': 'z1', 'name': LONG, 'since': 2000}, {'id': 'z2', 'name': 'Bleach', 'since': 2100}]); ev("saveManualGroceryItems([{id:'m1',text:'2 cartons oat milk',checked:false},{id:'m2',text:'Eggs',checked:false}])")
    look = '''e=>{const s=getComputedStyle(e);return s.textDecorationLine+' '+s.color}'''; ON = 'line-through rgb(154, 163, 160)'
    for view in ('combined', 'meal'):
        ev("%s.setItem('mealRotationGroceryViewV1','%s')" % ('testStorage' if pre else 'localStorage', view)); draw()
        for sel in ('.master-grocery-item:not(.manual-grocery-item)', '[data-manual-id=m1]', '[data-restock-id=z1]'):
            text = '.grocery-ingredient-name' if 'not' in sel else '.manual-grocery-text>span'
            assert p.locator(sel).count(), (view, sel); label = p.locator(sel).first.locator('input').first.get_attribute('aria-label')
            r = p.locator(sel).filter(has=p.locator('input[aria-label=%s]' % json.dumps(label))).first
            assert 'line-through' not in r.locator(text).first.evaluate(look), (view, sel)
            r.locator('input').first.click(); p.wait_for_timeout(50); assert r.locator(text).first.evaluate(look) == ON, (view, sel, r.locator(text).first.evaluate(look))
            if 'not' in sel and view == 'combined':
                r.locator(text).click(); assert 'line-through' not in r.locator('.grocery-recipe-link').first.evaluate(look); r.locator(text).click()
        assert 'line-through' not in p.locator('[data-manual-id=m2] .manual-grocery-text>span').first.evaluate(look)
        p.screenshot(path='/tmp/v934-%s-%s-top.png' % (name.split('.')[0], view)); p.locator('.restock-groceries').scroll_into_view_if_needed(); p.screenshot(path='/tmp/v934-%s-%s.png' % (name.split('.')[0], view))
        ev('groceryMenuState.tickAll(false)')
    assert not errors, errors
    c.close(); print('PASS', name)


with sync_playwright() as pw:
    b = pw.chromium.launch()
    for n in ('index.html', 'meal-rotation-test.html'): run(b, n)
    b.close()
