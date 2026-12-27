"""S337: a line dragged out of an opened merged Shopping List row is on its own; unmerged lines of one food drag apart and stay where they are put; the lines of an opened row stand close together.
Real touch input (CDP), this week and next week, both app files. Run: python3 tests/v1080_drag_merged_lines_browser.py"""
import json, sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
sb.fixture.HOOK += "window.h1080={x:src=>eval(src)};"
OUT = Path('/tmp/v1080'); OUT.mkdir(exist_ok=True)
A = ['1 onion', '1 tbsp lime juice', '1 lb ground beef']
B = ['3 limes', '1 cup milk']


def run(browser, name, week):
    app = name.split('.')[0]; st = 'testStorage' if 'test' in name else 'localStorage'
    c, p, errors, _ = sb.open_page(browser, name, height=800); cdp = c.new_cdp_session(p)
    ev = lambda code: p.evaluate('h1080.x(%s)' % json.dumps(code)); wait = lambda ms=250: p.wait_for_timeout(ms)
    def draw(): ev("showTop=true;allMealsActive=false;aiTabActive=false;groceryTabActive=true;editId=null;renderList({readOnly:true})"); wait(100)
    def finger(kind, x=0, y=0): cdp.send('Input.dispatchTouchEvent', {'type': kind, 'touchPoints': [] if kind in ('touchEnd', 'touchCancel') else [{'x': x, 'y': y}]})
    def drag(el, to_y, end='touchEnd', pic=None):
        el.evaluate("e=>e.scrollIntoView({block:'center',behavior:'instant'})"); wait(50); b = el.bounding_box(); x, y = b['x'] + 60, b['y'] + 16
        finger('touchStart', x, y); wait(650); goal = to_y(); finger('touchMove', x, y + (20 if goal > y else -20)); wait(60)
        for i in range(1, 9): finger('touchMove', x, y + (goal - y) * i / 8); wait(35)
        wait(80)
        if pic: p.screenshot(path=str(OUT / ('%s-%s-%s.png' % (app, week, pic))))
        finger(end); wait()
    sec = lambda i: p.locator('.grocery-aisle[data-aisle=%s]' % i)
    text = lambda i: [t.split('\n')[0] for t in sec(i).locator('.grocery-fold-items > *').all_inner_texts()]
    row = lambda t: p.locator('.master-grocery-item', has=p.locator('.grocery-ingredient-name, .manual-grocery-text > span', has_text=t)).filter(visible=True).first
    merged = lambda n: p.locator('.grocery-merged[data-shop-name="%s"]' % n)
    mid = lambda el: (lambda b: b['y'] + b['height'] / 2)(el.bounding_box())
    low = lambda el: (lambda: (lambda b: b['y'] + b['height'] - 5)(el.bounding_box())); high = lambda el: (lambda: el.bounding_box()['y'] + 4)
    merge = lambda: ev('groceryShop().merge'); undo = lambda: (ev("document.getElementById('undo').click()"), wait())
    ev("""(()=>{const sel={},put=()=>%s.setItem('mealRotationSelectedIngredientsV1',JSON.stringify(sel));showMealPlanTabs=true;masterGroceryExcludedPlanIds=new Set();masterGroceryExcludedMealKeys=new Set();%s.setItem('mealRotationGroceryViewV1','combined');
      meals.forEach(m=>{m.ingredients=['1 cup milk'];sel[String(m.id)]=['1 cup milk']});put();syncIngredientMaster();const use=[...new Set(getGroceryContributions(false,%s).map(x=>String(x.mealId)))].map(id=>meals.find(m=>String(m.id)===id)).filter(Boolean);
      meals.forEach(m=>{m.ingredients=[];sel[String(m.id)]=[]});use[0].ingredients=%s;use[1].ingredients=%s;for(const m of use.slice(0,2))sel[String(m.id)]=[...m.ingredients];put();syncIngredientMaster()})()""" % (st, st, json.dumps('next' if week == 'next' else 'current'), json.dumps(A), json.dumps(B)))
    ev('saveManualGroceryItems(%s)' % json.dumps([{'id': 't1', 'text': '2 onions', 'checked': False}, {'id': 't2', 'text': 'Bananas', 'checked': False}, {'id': 't3', 'text': 'Lime wedges', 'checked': False}]))
    draw()
    if week == 'next': p.locator('.grocery-week-toggle, [aria-label^="Week"], button:has-text("This week")').first.click(); wait(); p.get_by_text('Next week', exact=False).first.click(); wait(); assert ev('groceryPeriod') == 'next'
    assert merged('Onions').count() == 1 and merged('Limes').count() == 1, text('produce')
    merged('Limes').locator('.grocery-ingredient-name').first.click(); wait(); lines = merged('Limes').locator('.grocery-merged-items > .master-grocery-item'); assert lines.count() == 3
    # close together: a line without a recipe takes 36px, with its recipe under it no more than 62
    assert all(h <= 62 for h in lines.evaluate_all('e=>e.map(x=>x.offsetHeight)')) and min(lines.evaluate_all('e=>e.map(x=>x.offsetHeight)')) == 36, lines.evaluate_all('e=>e.map(x=>x.offsetHeight)')
    p.screenshot(path=str(OUT / ('%s-%s-open.png' % (app, week))))
    # let go inside its own row, or a cancelled drag: nothing changes
    drag(row('Lime wedges'), high(row('3 limes'))); assert merge() == {'apart': [], 'out': [], 'groups': []} and lines.count() == 3
    drag(row('Lime wedges'), high(row('Bananas')), end='touchCancel'); assert merge()['out'] == [] and lines.count() == 3 and not p.locator('.master-group-drag-ghost,.master-group-dragging').count()
    # one line out: only that one; it lands where it was let go; one Undo
    drag(row('Lime wedges'), low(row('Bananas')), pic='line-out'); t = text('produce'); assert merge()['out'] == ['line:lime wedges'] and lines.count() == 2 and t.index('Lime wedges') == t.index('Bananas') + 1, (merge(), t)
    assert 'Lime wedges unmerged.' in p.locator('.serving-undo-toast').inner_text(); draw(); assert text('produce') == t
    undo(); draw(); assert merge()['out'] == [] and lines.count() == 3
    # a recipe's line too, into another section
    drag(row('3 limes'), low(sec('meat').locator('.master-grocery-item').first)); assert '3 limes' in text('meat') and lines.count() == 2 and merged('Limes').locator('xpath=ancestor::section[1]').get_attribute('data-aisle') == 'produce', (text('meat'), text('produce'))
    drag(row('3 limes'), high(row('Bananas'))); t = text('produce'); assert '3 limes' in t and t.index('3 limes') == t.index('Bananas') - 1 and '3 limes' not in text('meat'), t
    # the last two: both are single rows again
    drag(row('Lime wedges'), low(row('Bananas'))); assert not merged('Limes').count() and {'1 tbsp lime juice', 'Lime wedges', '3 limes'} <= set(text('produce')), text('produce')
    # picked again in Merge items, they are one row by themselves
    picks = "(()=>{const all=groceryMergeEntries().flatMap(([,l])=>l),mine=all.filter(e=>/lime/i.test(e.texts.join()));return saveGroceryShop({...groceryShop(),merge:groceryMergePicks(mine,all,'Limes')})})()"
    ev(picks); draw(); assert merge() == {'apart': [], 'out': [], 'groups': []} and merged('Limes').count() == 1, merge()
    # Unmerge: '1 onion' and '2 onions' drag apart, and stay there
    merged('Onions').locator('.grocery-ingredient-name').first.click(); wait(); merged('Onions').locator('.grocery-unmerge').tap(); wait(); t = text('produce'); assert '1 onion' in t and '2 onions' in t and abs(t.index('1 onion') - t.index('2 onions')) == 1, t
    first, second = sorted(['1 onion', '2 onions'], key=t.index)
    drag(row(first), low(row(second))); t = text('produce'); assert t.index(first) == t.index(second) + 1, t
    drag(row(second), low(row('Bananas'))); t = text('produce'); assert t.index(second) == t.index('Bananas') + 1 and t.index(first) != t.index(second) + 1 or t[-1] == second, t
    drag(row(second), low(sec('dairy').locator('.master-grocery-item').first)); assert second in text('dairy') and first in text('produce'), (text('dairy'), text('produce')); draw(); assert second in text('dairy')
    p.screenshot(path=str(OUT / ('%s-%s-apart.png' % (app, week)))); undo(); draw(); assert second in text('produce')
    # hold and let go still edits a line
    merged('Limes').locator('.grocery-ingredient-name').first.click() if not lines.first.is_visible() else None; wait()
    b = row('Lime wedges').bounding_box(); finger('touchStart', b['x'] + 70, b['y'] + 16); wait(650); finger('touchEnd'); wait(300); assert p.locator('[role=dialog]').count() == 1
    assert not errors, errors
    print('PASS', name, week); c.close()


if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for n in ('index.html', 'meal-rotation-test.html'):
            for w in ('this', 'next'): run(b, n, w)
        b.close()
