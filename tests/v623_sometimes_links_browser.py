"""v623: "Sometimes" links. A linked recipe set to not add its groceries every time stays off the shopping list until its Shop switch
is turned on for that week on the main meal's card. Screenshots in /tmp/v623. Run: python3 tests/v623_sometimes_links_browser.py"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402
OUT = Path('/tmp/v623'); OUT.mkdir(parents=True, exist_ok=True)
sb.fixture.HOOK += r'''window.sl={
 setup:()=>{const sauce={id:id++,name:'Salsa Roja',cat:cats.find(c=>c!==cats[0])||cats[0],rotation:false,ingredients:['4 tomatoes','1 tsp salt'],instructions:[]};meals.push(sauce);
  const plan=mealPlans.find(p=>p.id===activePlanId)||mealPlans[0];const main=meals.find(m=>getDisplayedWeekdayMealsForPlan(plan).some(x=>x.meal.id===m.id&&x.linkedTo==null));
  main.linkedMealIds=[sauce.id];persist();const k='mealRotationSelectedIngredientsV1',s=JSON.parse(localStorage.getItem(k)||'{}');s[String(sauce.id)]=['4 tomatoes'];localStorage.setItem(k,JSON.stringify(s));return [main.id,sauce.id,main.name]},
 sometimes:(p,c)=>setLinkSometimes(p,c,true),
 salsa:sid=>getGroceryContributions(false,'rotation').filter(c=>String(c.mealId)===String(sid)).map(c=>c.original),
 week:()=>{showTop=true;allMealsActive=false;groceryTabActive=false;aiTabActive=false;render()},
 edit:mid=>openEditor(mid,false)
};'''


def run(browser, name):
    tag = name.split('.')[0]
    c, p, errors, prefix = sb.open_page(browser, name)
    ev = p.evaluate
    mid, sid, mname = ev('sl.setup()')
    assert ev('s=>sl.salsa(s)', sid) == ['4 tomatoes'], 'Always link: on the list'
    ev('([m,s])=>sl.sometimes(m,s)', [mid, sid])
    assert ev('s=>sl.salsa(s)', sid) == [], 'Sometimes link: off the list by default'
    ev('sl.week()'); p.wait_for_timeout(800)
    shop = p.locator('.plan-side-shop').first
    shop.scroll_into_view_if_needed(); p.wait_for_timeout(300)
    assert shop.is_visible(), 'Shop switch on the main card'
    p.screenshot(path=str(OUT / (tag + '-week-off.png')))
    shop.locator('input').check(); p.wait_for_timeout(400)
    assert ev('s=>sl.salsa(s)', sid) == ['4 tomatoes'], 'switched on: on the list'
    p.screenshot(path=str(OUT / (tag + '-week-on.png')))
    ev('sl.week()'); p.wait_for_timeout(500)
    assert p.locator('.plan-side-shop input').first.is_checked(), 'stays on after re-render'
    p.locator('.plan-side-shop input').first.uncheck(); p.wait_for_timeout(300)
    assert ev('s=>sl.salsa(s)', sid) == []
    # editor switch
    ev('m=>sl.edit(m)', mid); p.wait_for_timeout(900)
    row = p.locator('.inline-side-row', has_text='Salsa Roja').first
    if row.count():
        row.locator('.side-arrow-toggle').click(); p.wait_for_timeout(400)
        t = row.locator('.side-shop-toggle')
        assert t.count() == 1 and not t.locator('input').is_checked(), 'editor shows the link as Sometimes'
        t.scroll_into_view_if_needed(); ev("document.getElementById('aiToast')?.remove()"); p.mouse.wheel(0,120); p.wait_for_timeout(300); p.screenshot(path=str(OUT / (tag + '-editor.png')))
        t.locator('input').check(); p.wait_for_timeout(200)
        assert ev('s=>sl.salsa(s)', sid) == ['4 tomatoes'], 'back to every time'
    else:
        p.screenshot(path=str(OUT / (tag + '-editor-missing.png'))); raise AssertionError('no side row in editor')
    assert not errors, errors
    print('PASS', name, 'v623 sometimes links')


with sync_playwright() as pw:
    b = pw.chromium.launch()
    for n in ('index.html', 'meal-rotation-test.html'):
        run(b, n)
    b.close()
