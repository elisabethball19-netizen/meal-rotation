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
 edit:mid=>openEditor(mid,false),
 picked:sid=>grocerySelectionsForMeal(meals.find(m=>m.id===sid),JSON.parse(localStorage.getItem('mealRotationSelectedIngredientsV1')||'{}'))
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
    line = p.locator('.plan-side-line', has_text='Salsa Roja').first
    assert line.count() and 'side-sometimes-off' in line.get_attribute('class'), 'muted on the card front'
    assert p.locator('.plan-side-shop').count() == 0, 'no switch on the card front'
    line.scroll_into_view_if_needed(); p.screenshot(path=str(OUT / (tag + '-week-front.png')))
    # expand the main card and its Salsa side
    p.locator('.plan-meal-card').filter(has_text='Salsa Roja').first.locator('.plan-card-toggle, .plan-expand, button[aria-expanded]').first.click(); p.wait_for_timeout(600)
    row = p.locator('.inline-side-row', has_text='Salsa Roja').first
    row.locator('.side-arrow-toggle').click(); p.wait_for_timeout(500)
    row = p.locator('.inline-side-row', has_text='Salsa Roja').first
    assert 'side-sometimes-off' in row.get_attribute('class')
    t = row.locator('.side-shop-toggle'); assert t.inner_text().strip() == 'I make this every time' and not t.locator('input').is_checked()
    cart = row.locator('.side-week-cart'); assert cart.count() == 1 and cart.get_attribute('aria-pressed') == 'false'
    ev("document.getElementById('aiToast')?.remove()"); row.scroll_into_view_if_needed(); p.screenshot(path=str(OUT / (tag + '-side-off.png')))
    cart.click(); p.wait_for_timeout(500)
    d = p.locator('.add-to-groceries-dialog')
    assert d.count() == 1, 'opens the add dialog'
    sw = d.locator('input.preference-switch'); assert sw.nth(0).is_checked() and not sw.nth(1).is_checked(), 'saved choices preset'
    assert d.locator('.add-to-groceries-remove').count() == 0
    p.screenshot(path=str(OUT / (tag + '-dialog.png')))
    d.locator('.add-to-groceries-add').click(); p.wait_for_timeout(500)
    assert ev('s=>sl.salsa(s)', sid) == ['4 tomatoes'], 'made this week: on the list'
    row = p.locator('.inline-side-row', has_text='Salsa Roja').first
    assert 'side-sometimes-off' not in (row.get_attribute('class') or '') and row.locator('.side-week-cart').get_attribute('aria-pressed') == 'true'
    icons = [b.get_attribute('aria-label') for b in row.locator('.serving-icon-row button').all()]
    assert icons.index('Edit groceries') < [i for i,l in enumerate(icons) if 'this week' in l][0], 'Edit groceries first'
    assert row.locator('.side-child-save-note').count() == 0
    ev("document.getElementById('aiToast')?.remove()"); p.screenshot(path=str(OUT / (tag + '-side-on.png')))
    row.locator('.side-week-cart').click(); p.wait_for_timeout(500)
    d = p.locator('.add-to-groceries-dialog'); d.locator('input.preference-switch').nth(1).check()
    d.locator('.add-to-groceries-add').click(); p.wait_for_timeout(400)
    assert sorted(ev('s=>sl.salsa(s)', sid)) == ['1 tsp salt', '4 tomatoes'], 'this week only: salt added too'
    assert ev('s=>sl.picked(s)', sid) == ['4 tomatoes'], 'saved choice untouched'
    p.locator('.inline-side-row', has_text='Salsa Roja').first.locator('.side-week-cart').click(); p.wait_for_timeout(500)
    p.locator('.add-to-groceries-dialog .add-to-groceries-remove').click(); p.wait_for_timeout(400)
    assert ev('s=>sl.salsa(s)', sid) == []
    row = p.locator('.inline-side-row', has_text='Salsa Roja').first
    row.locator('.side-shop-toggle input').check(); p.wait_for_timeout(400)
    assert ev('s=>sl.salsa(s)', sid) == ['4 tomatoes'], 'every time again'
    assert p.locator('.inline-side-row', has_text='Salsa Roja').first.locator('.side-week-cart').count() == 0
    assert not errors, errors
    print('PASS', name, 'v623 sometimes links')


with sync_playwright() as pw:
    b = pw.chromium.launch()
    for n in ('index.html', 'meal-rotation-test.html'):
        run(b, n)
    b.close()
