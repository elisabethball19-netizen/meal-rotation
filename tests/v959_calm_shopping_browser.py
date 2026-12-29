"""S265 (v959): the calmer Shopping List. The week is one line that opens This week / Next week / Both weeks, beside the filter and the eye; an icon left of +
swaps between Group by meal and one list; store icons are grey and only switched in Settings. Both app files. Run: python3 tests/v959_calm_shopping_browser.py"""
import json, sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
sb.fixture.HOOK += "window.h959={x:src=>eval(src)};"
OUT = Path('/tmp/v959'); OUT.mkdir(exist_ok=True)


def run(browser, name):
    app = name.split('.')[0]; st = 'testStorage' if 'test' in name else 'localStorage'
    c, p, errors, _ = sb.open_page(browser, name)
    ev = lambda code: p.evaluate('h959.x(%s)' % json.dumps(code))
    get = lambda key: ev("%s.getItem('%s')" % (st, key))
    def draw(): ev("showTop=true;allMealsActive=false;aiTabActive=false;groceryTabActive=true;editId=null;renderList({readOnly:true})"); p.wait_for_timeout(100)
    wait = lambda: p.wait_for_timeout(450)
    shot = lambda n: p.screenshot(path=str(OUT / (app + '-' + n + '.png')))
    week, sheet = p.locator('.grocery-week-line'), p.locator('.bottom-sheet')
    def pick(text): week.click(); sheet.locator('label', has_text=text).click(); wait()
    ev("%s.setItem('mealRotationShoppingLinksV1','walmart')" % st)
    long = 'Slow Roasted Boneless Pork Shoulder with Charred Chimichurri and Pickled Onions'
    ev("meals.filter(m=>m.rotation).forEach(m=>{m.name=%s})" % json.dumps(long)); draw(); shot('combined')
    assert week.inner_text().strip().startswith('This week \u00b7 Nov ') and 'grocery-week-other' not in week.get_attribute('class')
    assert p.locator('.grocery-week-banner,.grocery-view-control').count() == 0
    # each choice shows, is saved, and survives a reload; X, Back and a tap outside keep the old one
    for text, value in (('Next week', 'next'), ('Both weeks', 'both'), ('This week', 'current'), ('Next week', 'next')):
        pick(text); assert week.inner_text().strip().startswith(text) and get('mealRotationGroceryPeriodV1') == value and not sheet.count()
        assert ('grocery-week-other' in week.get_attribute('class')) == (value != 'current')
    week.click(); assert sheet.locator('input:checked').get_attribute('value') == 'next'; shot('week')
    p.wait_for_timeout(300)
    assert [x.strip() for x in sheet.locator('.grocery-week-dates').all_inner_texts()][1] in week.inner_text()
    sheet.get_by_role('button').first.click(); wait(); assert not sheet.count() and week.inner_text().startswith('Next week')
    week.click(); p.wait_for_timeout(200); p.go_back(); wait(); assert not sheet.count() and week.is_visible(), 'Back closes only the choices'
    week.click(); p.mouse.click(180, 60); wait(); assert not sheet.count() and get('mealRotationGroceryPeriodV1') == 'next'
    # the view icon left of + : shows the view a tap gives, no note (her ask, v960), saved
    more = p.get_by_role('button', name='More grocery options'); group = p.get_by_role('button', name='Group by meal', exact=True); one = p.get_by_role('button', name='Show as one list', exact=True)
    assert p.locator('.grocery-title-actions>button:not([hidden])').evaluate_all("x=>x.map(b=>b.getAttribute('aria-label'))") == ['More grocery options']
    before = p.get_by_role('button', name='Add grocery item').bounding_box()
    assert not group.count(); more.click(); wait(); shot('menu-one-list'); group.click(); wait(); assert not p.locator('#aiToast').count() and not sheet.count()  # S316: in the three dots
    assert get('mealRotationGroceryViewV1') == 'meal' and p.locator('.grocery-meal-section').count() > 0 and p.get_by_role('button', name='Add grocery item').bounding_box() == before
    shot('by-meal'); draw(); assert p.locator('.grocery-meal-section').count() > 0
    more.click(); assert 'store icon' not in sheet.inner_text().lower() and 'Group by' not in sheet.inner_text() and one.is_visible(); shot('menu')
    # Collapse all still follows the grouping
    p.get_by_role('button', name='Collapse all', exact=True).click(); wait()
    assert not p.locator('.grocery-meal-section .grocery-ingredient-name').first.is_visible()
    more.click(); p.get_by_role('button', name='Expand all', exact=True).click(); wait(); assert p.locator('.grocery-meal-section .grocery-ingredient-name').first.is_visible()
    more.click(); wait(); one.click(); wait(); assert not p.locator('#aiToast').count() and get('mealRotationGroceryViewV1') == 'combined' and not p.locator('.grocery-meal-section').count()
    # S266 (v960): food for trips and guests sits below the meals, above Additional items
    ev("saveManualGroceryItems([{id:'a',text:'Milk',checked:false},{id:'b',text:'Cracker',checked:false,event:{kind:'company',id:'v1',name:'People'}},{id:'c',text:'Chips',checked:false,event:{kind:'trip',id:'t1',name:'Lake Tahoe'}}])")
    draw(); more.click(); wait(); group.click(); wait()
    kinds = p.locator('.master-grocery-list > section').evaluate_all("x=>x.map(e=>e.dataset.eventKey||(e.matches('.manual-groceries')?'own':'meal'))")
    assert sorted(kinds[-3:-1]) == ['event|company|v1', 'event|trip|t1'] and kinds[-1] == 'own' and set(kinds[:-3]) == {'meal'}, kinds
    p.locator('[data-event-key="event|company|v1"]').scroll_into_view_if_needed(); shot('snacks')
    p.get_by_role('button', name='Items: Snacks for People').click(); assert not p.get_by_text('Cracker', exact=True).is_visible()
    p.get_by_role('button', name='Items: Snacks for People').click(); assert p.get_by_text('Cracker', exact=True).is_visible()
    more.click(); wait(); one.click(); wait(); ev('saveManualGroceryItems([])'); draw()
    # the filter window can leave no week chosen; the eye still hides and shows
    p.get_by_role('button', name='More grocery options').click(); p.wait_for_timeout(300); p.get_by_role('button', name='Filter meals', exact=True).click()
    p.get_by_role('checkbox', name='Next week', exact=True).uncheck(); p.get_by_role('button', name='Save meal selections').click(); wait()
    assert week.inner_text().strip() == 'No week selected'; week.click(); assert not sheet.locator('input:checked').count(); sheet.locator('label', has_text='This week').click(); wait()
    p.locator('.grocery-checkbox-target input').first.click(); p.wait_for_timeout(200); n = p.locator('.master-grocery-item').count()
    p.locator('.grocery-hide-checked').click(); wait(); assert p.locator('.master-grocery-item').count() == n - 1
    p.locator('.grocery-hide-checked').click(); wait(); assert p.locator('.master-grocery-item').count() == n
    # store icons: grey, gone when Settings turns them off
    assert p.locator('.grocery-shopping-link').first.evaluate('e=>getComputedStyle(e).color') == 'rgb(107, 114, 128)'
    ev("%s.removeItem('mealRotationShoppingLinksV1')" % st); draw(); assert not p.locator('.grocery-shopping-link').count()
    # one row, nothing off the edge, even with the longest dates and the biggest text
    pick('Both weeks'); ev('groceryMenuState.tickAll(true)'); p.wait_for_timeout(200)  # S285: so the eye shows too
    for size in p.evaluate("()=>[...new Set([...document.querySelectorAll('[data-meal-text-size]')].map(e=>e.dataset.mealTextSize))]") or [None]:
        for width in (320, 360, 412):
            p.set_viewport_size({'width': width, 'height': 800}); pick('Both weeks')
            m = p.evaluate("()=>{const r=[...document.querySelectorAll('.grocery-header-icons>button')].map(b=>b.getBoundingClientRect());return [r.map(b=>Math.round(b.top+b.height/2)),r.at(-1).right<=innerWidth,document.documentElement.scrollWidth<=innerWidth]}")
            assert len(set(m[0])) == 1 and m[1] and m[2], (width, m)
    p.reload(); p.wait_for_timeout(600); assert get('mealRotationGroceryPeriodV1') == 'both'
    assert not errors, errors
    c.close(); print('PASS', name)


with sync_playwright() as pw:
    b = pw.chromium.launch()
    for n in ('index.html', 'meal-rotation-test.html'):
        run(b, n)
    b.close()
