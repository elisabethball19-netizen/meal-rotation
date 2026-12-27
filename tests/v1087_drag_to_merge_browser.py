"""S343: drag a Shopping List row onto another and pause: it lights up, and letting go merges them (same as Merge items), with Undo. Dropping between rows, or passing over them, still only moves.
Real touch input (CDP), both app files. Run: python3 tests/v1087_drag_to_merge_browser.py"""
import json, sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
sb.fixture.HOOK += "window.h1087={x:src=>eval(src)};"
OUT = Path('/tmp/v1087'); OUT.mkdir(exist_ok=True)
A = ['1 onion', '1 tbsp lime juice', '1 lb ground beef']
B = ['3 limes', '1 cup milk']


def run(browser, name, week):
    app = name.split('.')[0]; st = 'testStorage' if 'test' in name else 'localStorage'
    c, p, errors, _ = sb.open_page(browser, name, height=800); cdp = c.new_cdp_session(p)
    ev = lambda code: p.evaluate('h1087.x(%s)' % json.dumps(code)); wait = lambda ms=250: p.wait_for_timeout(ms)
    def draw(): ev("showTop=true;allMealsActive=false;aiTabActive=false;groceryTabActive=true;editId=null;renderList({readOnly:true})"); wait(100)
    def finger(kind, x=0, y=0): cdp.send('Input.dispatchTouchEvent', {'type': kind, 'touchPoints': [] if kind in ('touchEnd', 'touchCancel') else [{'x': x, 'y': y}]})
    def drag(el, to_y, end='touchEnd', pic=None, pause=0):
        el.evaluate("e=>e.scrollIntoView({block:'center',behavior:'instant'})"); wait(50); b = el.bounding_box(); x, y = b['x'] + 60, b['y'] + 16
        finger('touchStart', x, y); wait(650); goal = to_y(); finger('touchMove', x, y + (20 if goal > y else -20)); wait(60)
        for i in range(1, 9): finger('touchMove', x, y + (goal - y) * i / 8); wait(35)
        wait(80)
        if pause: wait(pause)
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
    ev('saveManualGroceryItems(%s)' % json.dumps([{'id': 't1', 'text': '2 onions', 'checked': False}, {'id': 't2', 'text': 'Bananas', 'checked': False}, {'id': 't3', 'text': 'Lime wedges', 'checked': False}, {'id': 't4', 'text': 'Oat milk', 'checked': False}]))
    draw()
    if week == 'next': p.locator('.grocery-week-toggle, [aria-label^="Week"], button:has-text("This week")').first.click(); wait(); p.get_by_text('Next week', exact=False).first.click(); wait(); assert ev('groceryPeriod') == 'next'
    into = lambda el, pic=None, end='touchEnd': dict(to_y=(lambda: mid(el)), pause=700, pic=pic, end=end); toast = lambda: p.locator('.serving-undo-toast').inner_text(); shop = lambda: ev('groceryShop()'); NONE = {'apart': [], 'out': [], 'groups': []}
    names = lambda i: sec(i).locator('.grocery-fold-items > *').evaluate_all('x=>x.map(e=>e.dataset.shopName)')
    head_of = lambda n: merged(n).locator('> .master-grocery-item')
    # Unmerge, then drop one onion on the other: the usual merge is back, one Undo
    merged('Onions').locator('.grocery-ingredient-name').first.click(); wait(); merged('Onions').locator('.grocery-unmerge').tap(); wait(); assert merge()['apart'] == ['onion'] and not merged('Onions').count()
    drag(row('1 onion'), **into(row('2 onions'), 'lit')); assert merge() == NONE and merged('Onions').count() == 1 and 'Merged into Onions.' in toast(), (merge(), toast())
    undo(); draw(); assert merge()['apart'] == ['onion'] and not merged('Onions').count()
    # S345: as a finger does it: held off-center, shaky, past the item and back to where it is now. The item aimed at stays put, so it lights up
    for grab, back in ((8, 0), (34, 0), (12, 14), (30, 30)) if week == 'this' else ():
        for a_, b_ in (('1 onion', 'Bananas'), ('Bananas', '1 onion'), ('Bananas', 'Oat milk')):
            el, on = row(a_), row(b_); el.evaluate("e=>e.scrollIntoView({block:'center',behavior:'instant'})"); wait(60); b = el.bounding_box(); x, y = b['x'] + 60, b['y'] + grab; finger('touchStart', x, y); wait(620); down = mid(on) > y; at = mid(on) + (back if down else -back)
            for i in range(1, 13): finger('touchMove', x + i % 3, y + (at - y) * i / 12); wait(20)
            for _ in range(2 if back else 0):
                wait(120); to = mid(on)
                for i in range(1, 5): finger('touchMove', x, at + (to - at) * i / 4); wait(25)
                at = to
            for i in range(12): finger('touchMove', x + i % 2 * 2, at + (3 if i % 2 else -3)); wait(40)
            assert p.locator('.grocery-merge-into').evaluate_all('e=>e.map(x=>x.dataset.shopText)') == [b_], (a_, b_, grab, back); finger('touchCancel'); wait(150)
    # let go at once on the middle of an item: it moves, and does not merge
    was = merge(); drag(row('Bananas'), lambda: mid(row('1 onion'))); assert merge() == was; undo(); draw()
    # nothing merges by accident: passing over without a pause, a pause and then away, a cancelled drag
    drag(row('1 onion'), low(row('Bananas'))); assert merge()['apart'] == ['onion'] and not merge()['groups'] and names('produce').index('1 onion') > names('produce').index('Bananas') - 1
    el, on = row('1 onion'), row('Bananas'); b = el.bounding_box(); x, y = b['x'] + 60, b['y'] + 16; finger('touchStart', x, y); wait(650); goal = mid(on)
    for i in range(1, 9): finger('touchMove', x, y + (goal - y) * i / 8); wait(35)
    wait(700); assert p.locator('.grocery-merge-into').count() == 1 and p.locator('.grocery-ghost-merging').get_attribute('data-merge').startswith('Merge with Banana')
    finger('touchMove', x, goal + 60); wait(80); finger('touchMove', x, goal + 64); wait(80); assert not p.locator('.grocery-merge-into, .grocery-ghost-merging').count(); finger('touchEnd'); wait(); assert not merge()['groups']
    drag(row('1 onion'), **into(row('Bananas'), end='touchCancel')); assert not merge()['groups'] and not p.locator('.grocery-merge-into,.master-group-drag-ghost').count()
    # the onion she put under Dairy: dropping the other one on it merges there
    drag(row('2 onions'), low(sec('dairy').locator('.master-grocery-item').first)); assert '2 onions' in names('dairy'); drag(row('1 onion'), **into(row('2 onions'))); assert 'Onions' in names('dairy') and merge() == NONE, (names('dairy'), merge()); draw(); assert 'Onions' in names('dairy')
    undo(); undo(); draw(); assert '2 onions' in names('produce')
    # different foods, another section: the one it is dropped on gives the name and the place
    was = names('dairy').index('Oat milk'); drag(row('1 cup milk'), **into(row('Oat milk'))); g = merge()['groups']; assert len(g) == 1 and g[0]['name'] == 'Oat milk' and merged('Oat milk').count() == 1, (g, names('dairy'))
    drag(row('Bananas'), **into(head_of('Oat milk'), 'onto-merged')); assert len(merge()['groups']) == 1 and len(merge()['groups'][0]['keys']) == 3 and 'Oat milk' in names('dairy') and 'Bananas' not in names('produce'), (merge(), names('dairy'))
    # one line out of an opened merged row, onto a closed one and onto a single row; the rest stays
    merged('Limes').locator('.grocery-ingredient-name').first.click(); wait(); drag(row('Lime wedges'), **into(head_of('Oat milk'))); lines = merged('Limes').locator('.grocery-merged-items > .master-grocery-item'); assert lines.count() == 2 and 'Lime wedges' in merged('Oat milk').locator('.grocery-merged-amounts').text_content(), merge()
    undo(); draw(); assert lines.count() == 3
    drag(row('3 limes'), **into(row('1 lb ground beef'))); g = [x for x in merge()['groups'] if x['name'] == 'Ground beef']; assert len(g) == 1 and lines.count() == 2 and 'Ground beef' in names('meat'), (merge(), names('meat'), names('produce'))
    # onto an opened merged row
    if not lines.first.is_visible(): merged('Limes').locator('.grocery-ingredient-name').first.click(); wait()
    drag(row('1 onion'), **into(merged('Limes'), 'onto-open')); assert merged('Limes').locator('.grocery-merged-items > .master-grocery-item').count() == 3 and 'Limes' in names('produce') and '2 onions' in names('produce'), (merge(), names('produce'))
    # Unmerge takes it apart again
    if not merged('Limes').locator('.grocery-unmerge').is_visible(): merged('Limes').locator('.grocery-ingredient-name').first.click(); wait()
    merged('Limes').locator('.grocery-unmerge').tap(); wait(); assert '1 onion' in names('produce'), names('produce')
    assert p.evaluate('document.documentElement.scrollWidth<=innerWidth') and not errors, errors
    print('PASS', name, week); c.close()


if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for n in ('index.html', 'meal-rotation-test.html'):
            for w in ('this', 'next'): run(b, n, w)
        b.close()
