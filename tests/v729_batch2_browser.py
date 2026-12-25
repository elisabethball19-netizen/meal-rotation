"""v729 batch 2: S52 group drag inside the Other groups section, S53 meal drag in groups that do not use the rotation, S35 heart on the first line."""
import sys, json
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402
sb.fixture.HOOK += '''window.h729={assign:(d,c)=>{weekdayCategories={[d]:[c]};saveWeekdayCategories();renderList()},open:off=>{weekdayCategories={};weekdayMealOverrides={};saveWeekdayCategories();saveWeekdayMealOverrides();const v=JSON.parse(localStorage.getItem(GROUP_ROTATION_KEY)||'{}');for(const c of off)v[groupIdentity(c,true)]=false;localStorage.setItem(GROUP_ROTATION_KEY,JSON.stringify(v));const m=meals.find(x=>x.cat==='Rice');m.favorite=true;m.name='15-Minute Green Beans and Bacon with Extra Garlic and a Long Name';syncIngredientMaster();/* quiet: its note would cover the rows */openMasterCategories()},order:()=>[...document.querySelectorAll('#list .master-category-card')].map(c=>c.dataset.category),sections:()=>[...document.querySelectorAll('#list .master-group-section')].map(s=>s.dataset.groupSection+':'+[...s.querySelectorAll(':scope>.master-group-section-body>.master-category-card')].map(c=>c.dataset.category).join('/')).join(' ; '),saved:()=>localStorage.getItem('mealRotationGroupDisplayOrderV1'),rows:()=>[...document.querySelectorAll('#list .master-category-card.master-category-open .master-category-meal .master-category-meal-name')].map(n=>n.textContent),bulk:()=>recipeBulkMode,redraw:()=>renderList(),endBulk:()=>endRecipeBulk()};'''


def run(b, name):
    tag = name.split('.')[0]
    c, p, errors, prefix = sb.open_page(b, name)
    p.set_viewport_size({'width': 360, 'height': 780})
    cdp = p.context.new_cdp_session(p); cdp.send('Emulation.setTouchEmulationEnabled', {'enabled': True, 'maxTouchPoints': 5})
    def touch(kind, x=0, y=0): cdp.send('Input.dispatchTouchEvent', {'type': kind, 'touchPoints': [] if kind in ('touchEnd', 'touchCancel') else [{'x': x, 'y': y, 'id': 0}]})
    def rice_open():
        t = p.locator('#list .master-category-card[data-category="Rice"] .master-category-title')
        t.scroll_into_view_if_needed()
        if t.get_attribute('aria-expanded') != 'true': t.click()
    def hold_drag(x, y, dy, hold=750):
        touch('touchStart', x, y); p.wait_for_timeout(hold)
        for k in range(1, 12): touch('touchMove', x, y + dy * k / 11); p.wait_for_timeout(30)
        p.wait_for_timeout(200); touch('touchEnd'); p.wait_for_timeout(500)
    p.evaluate("h729.open(['Potatoes','Sides'])"); p.wait_for_timeout(800)
    p.evaluate("(()=>{const b=document.querySelector('.master-group-section[data-group-section=other]>.master-group-section-toggle');if(b&&b.getAttribute('aria-expanded')!=='true')b.click()})()"); p.wait_for_timeout(400)
    assert p.evaluate('h729.sections()').startswith('weekly:Rice/Vegetables ; other:Potatoes/Sides'), p.evaluate('h729.sections()')
    # S52: hold a group in Other groups and drag it up
    t = p.locator('#list .master-category-card[data-category="Sides"] .master-category-title strong').bounding_box()
    hold_drag(t['x'] + 10, t['y'] + t['height'] / 2, -60)
    assert p.evaluate('h729.sections()').startswith('weekly:Rice/Vegetables ; other:Sides/Potatoes'), p.evaluate('h729.sections()')
    saved = json.loads(p.evaluate('h729.saved()')); assert saved.index('Sides') < saved.index('Potatoes'), saved
    p.evaluate('h729.redraw()'); p.wait_for_timeout(500)
    assert p.evaluate('h729.sections()').startswith('weekly:Rice/Vegetables ; other:Sides/Potatoes'), 'order survives a redraw'
    p.screenshot(path='/tmp/v729-groups-%s.png' % tag)
    # a weekly group WITH a weekday does not drag: toast instead (v730: groups without a weekday can)
    p.evaluate("h729.assign('Monday','Rice')"); p.wait_for_timeout(700)
    t = p.locator('#list .master-category-card[data-category="Rice"] .master-category-title strong').bounding_box()
    hold_drag(t['x'] + 10, t['y'] + t['height'] / 2, 60)
    assert p.locator('.master-group-drag-ghost').count() == 0
    assert p.evaluate('h729.sections()').startswith('weekly:Rice/Vegetables'), p.evaluate('h729.sections()')
    # S35: heart level with the first line of a wrapped favorite
    rice_open(); p.wait_for_timeout(600)
    r = p.evaluate("""(()=>{const w=document.querySelector('.favorite-watermark'),nl=w.parentElement,name=nl.querySelector('.master-category-meal-name'),range=document.createRange();range.selectNodeContents(name);const rects=[...range.getClientRects()],wr=w.getBoundingClientRect();return {lines:rects.length,wc:wr.top+wr.height/2,first:(rects[0].top+rects[0].bottom)/2}})()""")
    print(tag, 'heart', r); assert r['lines'] >= 2 and abs(r['wc'] - r['first']) <= 2, r
    p.evaluate("document.querySelector('.favorite-watermark').scrollIntoView({block:'center'})"); p.wait_for_timeout(200)
    p.screenshot(path='/tmp/v729-heart-%s.png' % tag)
    # S53: group Rice does not use the rotation -> its meals drag too
    p.evaluate("h729.open(['Rice','Potatoes','Sides'])"); p.wait_for_timeout(700)
    p.evaluate("(()=>{const b=document.querySelector('.master-group-section[data-group-section=other]>.master-group-section-toggle');if(b&&b.getAttribute('aria-expanded')!=='true')b.click()})()"); p.wait_for_timeout(300)
    rice_open(); p.wait_for_timeout(600)
    before = p.evaluate('h729.rows()'); assert len(before) == 5, before
    n = p.locator('#list .master-category-card.master-category-open .master-category-meal .master-category-meal-name'); bb = n.nth(4).bounding_box()
    hold_drag(bb['x'] + 8, bb['y'] + bb['height'] / 2, -75)
    after = p.evaluate('h729.rows()'); print(tag, 'rows', before, '->', after)
    assert after != before and sorted(after) == sorted(before) and after.index(before[4]) < 4, after
    p.screenshot(path='/tmp/v729-meals-%s.png' % tag)
    # a stationary hold still starts selecting
    n = p.locator('#list .master-category-card.master-category-open .master-category-meal .master-category-meal-name'); n.nth(1).evaluate("e=>e.scrollIntoView({block:'center'})"); p.wait_for_timeout(200); bb = n.nth(1).bounding_box()
    touch('touchStart', bb['x'] + 8, bb['y'] + bb['height'] / 2); p.wait_for_timeout(800); touch('touchEnd'); p.wait_for_timeout(500)
    assert p.evaluate('h729.bulk()') is True, 'stationary hold selects'
    p.evaluate('h729.endBulk()'); p.wait_for_timeout(300)
    # rotation groups keep dragging
    p.evaluate("h729.open(['Potatoes'])"); p.wait_for_timeout(700)
    rice_open(); p.wait_for_timeout(600)
    b0 = p.evaluate('h729.rows()'); n = p.locator('#list .master-category-card.master-category-open .master-category-meal .master-category-meal-name'); bb = n.nth(len(b0) - 1).bounding_box()
    hold_drag(bb['x'] + 8, bb['y'] + bb['height'] / 2, -75)
    a0 = p.evaluate('h729.rows()'); assert a0 != b0, 'rotation group meals still reorder'
    real = [e for e in errors if 'Failed to load resource' not in e]; assert not real, real
    c.close(); print('PASS', name, flush=True)


with sync_playwright() as pw:
    b = pw.chromium.launch()
    for n in ['index.html', 'meal-rotation-test.html']:
        run(b, n)
    b.close()
