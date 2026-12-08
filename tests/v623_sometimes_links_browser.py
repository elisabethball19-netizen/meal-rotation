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
    assert cart.inner_text().strip() == 'Make this week'
    cart.click(); p.wait_for_timeout(500)
    assert p.locator('.add-to-groceries-dialog').count() == 0, 'v624: no dialog'
    assert ev('s=>sl.salsa(s)', sid) == ['4 tomatoes'], 'made this week: saved choices on the list'
    row = p.locator('.inline-side-row', has_text='Salsa Roja').first
    assert 'side-sometimes-off' not in (row.get_attribute('class') or '') and row.locator('.side-week-cart').get_attribute('aria-pressed') == 'true'
    labels = [t.strip() for t in row.locator('.serving-icon-row button').all_inner_texts()]
    assert labels == ['Edit recipe', 'Remove side', 'Edit groceries', 'Make this week'], labels
    ev("document.getElementById('aiToast')?.remove()"); p.screenshot(path=str(OUT / (tag + '-side-on.png')))
    row.locator('.side-week-cart').click(); p.wait_for_timeout(400)
    assert ev('s=>sl.salsa(s)', sid) == [], 'tap again: off'
    row = p.locator('.inline-side-row', has_text='Salsa Roja').first
    row.locator('.side-shop-toggle input').check(); p.wait_for_timeout(400)
    assert ev('s=>sl.salsa(s)', sid) == ['4 tomatoes'], 'every time again'
    row = p.locator('.inline-side-row', has_text='Salsa Roja').first
    assert row.locator('.side-week-cart').count() == 0 and row.locator('.side-make-week-off').count() == 1, 'greyed Make this week'
    ev("document.getElementById('aiToast')?.remove()"); w = row.locator('.side-make-week-off'); w.scroll_into_view_if_needed(); w.click(force=True); p.wait_for_timeout(200)
    assert 'I make this every time' in (ev("document.getElementById('aiToast')?.textContent||''")), 'hint'
    assert ev('s=>sl.salsa(s)', sid) == ['4 tomatoes']
    ev("document.getElementById('aiToast')?.remove()"); row.scroll_into_view_if_needed(); p.screenshot(path=str(OUT / (tag + '-side-every.png')))
    assert not errors, errors
    print('PASS', name, 'v623 sometimes links')


with sync_playwright() as pw:
    b = pw.chromium.launch()
    for n in ('index.html', 'meal-rotation-test.html'):
        run(b, n)
    b.close()
