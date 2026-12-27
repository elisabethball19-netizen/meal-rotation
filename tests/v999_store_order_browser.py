"""O40: hold and drag Shopping List items and sections into the order of your own store, remembered by ingredient; Store sections in the three dots. Real touch input (CDP), both app files.
Run: python3 tests/v999_store_order_browser.py"""
import json, sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
sb.fixture.HOOK += "window.h999={x:src=>eval(src)};"
OUT = Path('/tmp/v999'); OUT.mkdir(exist_ok=True)
LONG = 'Boneless skinless chicken thighs from the family pack, about 3 lbs'


def run(browser, name):
    app = name.split('.')[0]; st = 'testStorage' if 'test' in name else 'localStorage'
    c, p, errors, _ = sb.open_page(browser, name, height=800)
    cdp = c.new_cdp_session(p)
    ev = lambda code: p.evaluate('h999.x(%s)' % json.dumps(code))
    shot = lambda n: p.screenshot(path=str(OUT / ('%s-%s.png' % (app, n))))
    def draw(): ev("showTop=true;allMealsActive=false;aiTabActive=false;groceryTabActive=true;editId=null;renderList({readOnly:true})"); p.wait_for_timeout(100)
    def finger(kind, x=0, y=0): cdp.send('Input.dispatchTouchEvent', {'type': kind, 'touchPoints': [] if kind in ('touchEnd', 'touchCancel') else [{'x': x, 'y': y}]})
    def drag(el, to_y, end='touchEnd', hold=650, pic=None):
        if not p.locator('.store-order-dialog').count(): el.evaluate("e=>e.scrollIntoView({block:'center',behavior:'instant'})"); p.wait_for_timeout(50)
        b = el.bounding_box(); x, y = b['x'] + min(120, b['width'] / 2), b['y'] + b['height'] / 2
        finger('touchStart', x, y); p.wait_for_timeout(hold)
        goal = to_y(y)
        finger('touchMove', x, y + (20 if goal > y else -20)); p.wait_for_timeout(60)
        if goal:
            for i in range(1, 9): finger('touchMove', x, y + (goal - y) * i / 8); p.wait_for_timeout(35)
            p.wait_for_timeout(80)
        if pic: shot(pic)
        finger(end); p.wait_for_timeout(200)
    sec = lambda i: p.locator('.grocery-aisle[data-aisle=%s]' % i)
    heads = lambda: p.locator('.grocery-aisle').evaluate_all('x=>x.map(e=>e.dataset.aisle)')
    text = lambda i: [t.split('\n')[0] for t in sec(i).locator('.grocery-ingredient-name, .manual-grocery-text > span:first-child').all_inner_texts()]
    row = lambda t: p.locator('.master-grocery-item', has_text=t).first
    mid = lambda el: (lambda b: b['y'] + b['height'] / 2)(el.bounding_box())
    above = lambda el: (lambda y: el.bounding_box()['y'] + 6)
    below = lambda el: (lambda y: (lambda b: b['y'] + b['height'] - 6)(el.bounding_box()))
    shop = lambda: ev('groceryShop()')
    saved = lambda: ev("(readIngredientMaster()||{}).shop||null")
    item = lambda i, t, **k: dict({'id': i, 'text': t, 'checked': False}, **k)
    def typed(*xs): ev('saveManualGroceryItems(%s)' % json.dumps(list(xs))); draw()
    undo = lambda: (ev("document.getElementById('undo').click()"), p.wait_for_timeout(250))
    redo = lambda: (ev("document.getElementById('redo').click()"), p.wait_for_timeout(250))
    ev("%s.setItem('mealRotationGroceryViewV1','combined')" % st)
    BASE = [item('a', 'Bananas'), item('b', 'Baby spinach'), item('c', '2 yellow onions'), item('d', '1 bunch cilantro'), item('e', 'Milk'), item('f', LONG), item('g', 'Extra firm tofu'), item('h', 'Frozen peas')]
    typed(*BASE)
    assert heads() == ['produce', 'meat', 'dairy', 'frozen', 'pantry'] and text('produce') == ['Bananas', 'Baby spinach', '2 yellow onions', '1 bunch cilantro'], (heads(), text('produce'))
    assert saved() is None
    # a quick swipe scrolls and moves nothing; a tap still ticks; a moved finger before the hold is a scroll
    b = row('Bananas').bounding_box(); finger('touchStart', 150, 600); [(finger('touchMove', 150, 600 - i * 30), p.wait_for_timeout(16)) for i in range(1, 9)]; finger('touchEnd'); p.wait_for_timeout(500)
    assert p.evaluate('scrollY') > 40 and saved() is None and not p.locator('.master-group-drag-ghost').count(); p.evaluate('scrollTo(0,0)'); p.wait_for_timeout(100)
    cb = row('Bananas').locator('input').bounding_box(); p.touchscreen.tap(cb['x'] + 9, cb['y'] + 9); p.wait_for_timeout(200); assert row('Bananas').locator('input').is_checked() and text('produce')[0] == 'Bananas'
    p.touchscreen.tap(cb['x'] + 9, cb['y'] + 9); p.wait_for_timeout(200); assert not row('Bananas').locator('input').is_checked()
    # hold and drag an item within its section: no note, one Undo step, nothing ticked or opened
    drag(row('Bananas'), below(row('yellow onions')), pic='item-dragging')
    want = ['Baby spinach', '2 yellow onions', 'Bananas', '1 bunch cilantro']
    assert text('produce') == want, text('produce')
    assert not p.locator('.master-group-drag-ghost,.master-group-dragging,.grocery-drag-held').count() and not p.locator('[role=dialog]').count() and not p.locator('.master-grocery-item input:checked').count()
    undo(); assert text('produce')[0] == 'Bananas' and saved() is None; redo(); assert text('produce') == want
    # remembered: by ingredient and not amount, after items leave and return; a new one goes last
    typed(item('z', 'Milk')); typed(item('q', 'Avocado'), item('1', '3 bananas'), item('2', '2 bunches cilantro'), item('3', 'Baby spinach'), item('4', '5 yellow onions'))
    assert text('produce') == ['Baby spinach', '5 yellow onions', '3 bananas', '2 bunches cilantro', 'Avocado'], text('produce')
    # items missing this week keep their places when others move
    typed(item('q', 'Avocado'), item('4', 'Yellow onion'), item('2', 'Cilantro')); drag(row('Avocado'), above(row('Yellow onion')))
    typed(*BASE, item('q', 'Avocado')); assert text('produce') == ['Baby spinach', 'Avocado', '2 yellow onions', 'Bananas', '1 bunch cilantro'], text('produce')
    # cancelled drags put everything back
    was = saved(); drag(row('Bananas'), above(row('Baby spinach')), end='touchCancel'); assert saved() == was and text('produce')[0] == 'Baby spinach'
    drag(sec('dairy').locator('.grocery-fold-toggle'), above(sec('produce')), end='touchCancel'); assert saved() == was and heads()[0] == 'produce' and p.locator('.grocery-fold-items:visible').count() == 5
    # hold without moving: edits a typed item (as before), leaves a section alone
    b = row('Bananas').bounding_box(); finger('touchStart', b['x'] + 60, mid(row('Bananas'))); p.wait_for_timeout(650); shot('held'); finger('touchEnd'); p.wait_for_timeout(300)
    assert p.locator('[role=dialog] .manual-grocery-field').input_value() == 'Bananas'; p.keyboard.press('Escape'); p.wait_for_timeout(200)
    if p.locator('[role=dialog]').count(): p.locator('[role=dialog]').get_by_role('button', name='Cancel').first.click(); p.wait_for_timeout(200)
    b = sec('meat').locator('.grocery-fold-toggle').bounding_box(); finger('touchStart', 80, b['y'] + 20); p.wait_for_timeout(650); finger('touchEnd'); p.wait_for_timeout(300); assert sec('meat').locator('.grocery-fold-items').is_visible()
    # S340: a held section heading opens Edit section
    assert p.locator('.grocery-section-pop').count() == 1; p.locator('.grocery-section-pop').get_by_role('button', name='Cancel').click(); p.wait_for_timeout(300)
    # into another section: it stays there from then on, also in the master grocery list; the note has Undo
    p.evaluate("document.documentElement.scrollTop=0"); drag(row('Frozen peas'), above(row('Milk'))); assert text('dairy') == ['Frozen peas', 'Milk'] and 'frozen' not in heads(), (heads(), text('dairy'))
    assert 'now goes under Dairy & eggs.' in p.locator('body').inner_text(); shot('moved')
    typed(item('k', '2 bags frozen peas')); assert heads() == ['dairy'] or 'frozen' not in heads()
    typed(*BASE); undo_btn = p.locator('.aiToast, #aiToast, [role=status]').get_by_role('button', name='Undo')
    p.evaluate("document.documentElement.scrollTop=0"); drag(row('Frozen peas'), above(sec('pantry'))); assert shop()['moved'] == {}  or 'dairy' in shop()['moved'].values()
    ev("saveGroceryShop({...groceryShop(),moved:{}})"); draw(); assert 'frozen' in heads()
    drag(row('1 lb chicken'), above(row('Baby spinach'))); assert text('produce')[0] == '1 lb chicken'
    drag(row('1 lb chicken'), below(row('Boneless')) ); assert '1 lb chicken' in text('meat') and shop()['moved'] == {}, shop()['moved']
    # into a closed section: the heading lights up, and it lands there
    sec('dairy').locator('.grocery-fold-toggle').click(); p.wait_for_timeout(100); y = mid(sec('dairy').locator('.grocery-fold-toggle')) + 8
    drag(row('Bananas'), lambda _: mid(sec('dairy').locator('.grocery-fold-toggle')), pic='into-closed'); assert 'Bananas' in ev("[...document.querySelectorAll('[data-aisle=dairy] .master-grocery-item')].map(r=>r.textContent)"), heads()
    undo(); assert 'Bananas' in text('produce'); sec('dairy').locator('.grocery-fold-toggle').click(); p.wait_for_timeout(100)
    # a whole section, from the top and from far down the page; all close while moving, then open again
    p.evaluate('scrollTo(0,0)'); drag(sec('dairy').locator('.grocery-fold-toggle'), lambda y: y - 140, pic='section-dragging')
    assert heads()[0] == 'dairy', heads(); assert p.locator('.grocery-fold-items:visible').count() == p.locator('.grocery-fold').count()
    assert p.evaluate("(()=>{const r=document.querySelector('.master-grocery-list');return r.style.paddingTop+r.style.minHeight+r.className})()") == 'master-grocery-list'
    p.evaluate('scrollTo(0,9999)'); p.wait_for_timeout(100); s0 = heads(); drag(sec('pantry').locator('.grocery-fold-toggle'), lambda y: y - 85, pic='section-far'); s1 = heads()
    assert s1.index('pantry') < s0.index('pantry') and sorted(s0) == sorted(s1), (s0, s1); shot('after-section'); undo(); assert heads() == s0
    # a ticked recipe item keeps its place
    o = text('meat'); assert len(o) > 1; row(o[-1]).locator('input').click(); p.wait_for_timeout(150); assert text('meat') == o; row(o[-1]).locator('input').click()
    # hold at the edge scrolls a long list
    typed(*[item('n%d' % i, '%d potatoes kind%s' % (i, 'abcdefghijklmnopqrstuvwxyz'[i]) ) for i in range(24)]); p.evaluate('scrollTo(0,0)')
    drag(p.locator('.master-grocery-item').nth(1), lambda _: 780, end='touchMove') if False else None
    b = p.locator('.master-grocery-item').nth(1).bounding_box(); finger('touchStart', 120, b['y'] + 15); p.wait_for_timeout(650); finger('touchMove', 120, b['y'] + 45); finger('touchMove', 120, 780); p.wait_for_timeout(900); assert p.evaluate('scrollY') > 150; finger('touchEnd'); p.wait_for_timeout(200)
    # Store sections: every section; handles, arrows on a keyboard, reset, Undo
    typed(*BASE); p.evaluate('scrollTo(0,0)')
    p.get_by_role('button', name='More grocery options').click(); p.wait_for_timeout(250); shot('menu'); p.get_by_role('button', name='Store sections', exact=True).click(); p.wait_for_timeout(400); shot('store-order')
    order = lambda: p.locator('.store-order-row').evaluate_all('x=>x.map(e=>e.dataset.section)')
    assert len(order()) == 11 and order()[0] == 'dairy' and p.evaluate('document.documentElement.scrollWidth<=innerWidth')
    o = p.locator('.store-order-row[data-section=other]'); drag(o.locator('.organize-drag-handle'), above(p.locator('.store-order-row').first), hold=60); assert order()[0] == 'other', order()
    drag(p.locator('.store-order-row[data-section=baking] span'), above(p.locator('.store-order-row').first)); assert order()[:2] == ['baking', 'other'], order()
    p.locator('.store-order-row[data-section=baking] .organize-drag-handle').focus(); p.keyboard.press('Alt+ArrowDown'); p.wait_for_timeout(150); assert order()[:2] == ['other', 'baking']; p.keyboard.press('Alt+ArrowDown'); p.wait_for_timeout(150); assert order()[:3] == ['other', 'dairy', 'baking']
    custom = order(); p.get_by_role('button', name='Back to the usual order').click(); p.wait_for_timeout(300); assert order()[0] == 'produce' and p.get_by_role('button', name='Back to the usual order').is_disabled(); shot('reset')
    p.get_by_role('button', name='Undo', exact=True).last.click(); p.wait_for_timeout(400); assert shop()['sections'] == custom
    if p.locator('.store-order-dialog').count(): assert order() == custom; p.locator('.store-order-dialog').get_by_role('button').first.click(); p.wait_for_timeout(300)
    # in backups, and other master list saves keep it
    assert ev("JSON.stringify(readIngredientMaster())").count('"shop"') == 1; ev("clearIngredientMasterNew();saveIngredientMaster({version:1,rules:10,items:readIngredientMaster().items})"); assert shop()['sections'] == custom
    # broken data is ignored
    ev("saveIngredientMaster({...readIngredientMaster(),shop:{sections:['x',5,'dairy','dairy'],order:'no',moved:{milk:'nowhere',pea:3}}})"); draw(); assert heads()[0] == 'dairy' and len(shop()['sections']) == 11 and shop()['moved'] == {}
    ev("saveIngredientMaster({...readIngredientMaster(),shop:null})"); draw(); assert heads()[0] == 'produce'
    # mouse, and by meal nothing drags
    a, z = row('Bananas').bounding_box(), row('yellow onions').bounding_box(); p.mouse.move(a['x'] + 100, a['y'] + 20); p.mouse.down(); p.wait_for_timeout(620); p.mouse.move(a['x'] + 100, a['y'] + 40, steps=3); p.mouse.move(z['x'] + 100, z['y'] + 40, steps=5); p.wait_for_timeout(100); p.mouse.up(); p.wait_for_timeout(200)
    assert text('produce')[2] == 'Bananas' and not p.locator('[role=dialog]').count(), text('produce')
    p.get_by_role('button', name='More grocery options').click(); p.wait_for_timeout(300); p.get_by_role('button', name='Group by meal', exact=True).click(); p.wait_for_timeout(300); was = saved(); r = p.locator('.manual-grocery-item').nth(1); b = r.bounding_box(); finger('touchStart', 200, b['y'] + 20); p.wait_for_timeout(300); assert not p.locator('.grocery-drag-held').count(); finger('touchEnd'); assert saved() == was
    assert not errors, errors
    c.close(); print('PASS', name)


with sync_playwright() as pw:
    b = pw.chromium.launch()
    for n in sys.argv[1:] or ('index.html', 'meal-rotation-test.html'):
        run(b, n)
    b.close()
