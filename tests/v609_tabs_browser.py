"""v609: weekday chips ignore a hidden meal tab; turning meal tabs off skips the question when only one meal has meals
and otherwise preselects the busiest one. Run: python3 tests/v609_tabs_browser.py"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402

sb.fixture.HOOK += '''window.v9={
 two:()=>{if(mealPlans.length<2){const p=JSON.parse(JSON.stringify(mealPlans[0]));p.id='plan-extra';p.name='Breakfast';p.weekdayCategories={Tuesday:['Zebra Group']};mealPlans.push(p)}else{mealPlans.find(p=>p.id!==activePlanId).weekdayCategories={Tuesday:['Zebra Group']}}
  if(!cats.includes('Zebra Group'))cats.push('Zebra Group');persist();return mealPlans.length},
 chip:on=>{showMealPlanTabs=on;return orderedDays().some(d=>masterDisplayCategoriesAll(d).includes('Zebra Group'))},
 counts:()=>mealPlans.map(p=>[p.name,recipePlanEntries(p.id).length]),
 onlyActive:()=>{const o=recipePlanEntries;recipePlanEntries=id=>String(id)===String(activePlanId)?o(id):[];return activePlanId},
 menu:g=>openGroupMealsMenu(g,null),
 tabsOn:()=>showMealPlanTabs,active:()=>activePlanId,
 tabsOnly:()=>{showMealPlanTabs=true;(typeof testStorage!=='undefined'?testStorage:localStorage).setItem('mealRotationShowPlanTabsV1','true');renderList()}
};'''


def run(browser, name):
    c, p, errors, prefix = sb.open_page(browser, name)
    assert p.evaluate('v9.two()') >= 2
    assert p.evaluate('v9.chip(true)') is True, 'tabs on: the other meal’s days show'
    assert p.evaluate('v9.chip(false)') is False, 'tabs off: a hidden meal’s days do not show as chips'
    p.evaluate('v9.chip(true)')
    # Only one meal has scheduled meals: no question, that meal stays
    active = p.evaluate('v9.onlyActive()'); p.evaluate('v9.tabsOnly()'); p.wait_for_timeout(300)
    p.get_by_role('button', name='Settings and backups', exact=True).click(); p.wait_for_timeout(400)
    sw = p.locator('input[aria-labelledby="mealPlanTabsLabel"]')
    if not sw.evaluate('e=>e.checked'):
        sw.evaluate('e=>e.click()'); p.wait_for_timeout(300)
        sw = p.locator('input[aria-labelledby="mealPlanTabsLabel"]')
    assert sw.evaluate('e=>e.checked'), 'tabs on before turning off'
    sw.evaluate('e=>e.click()'); p.wait_for_timeout(400)
    assert p.get_by_role('dialog', name='Which meal should stay?', exact=True).count() == 0, 'no question with one busy meal'
    assert p.evaluate('v9.tabsOn()') is False and p.evaluate('v9.active()') == active
    # an empty group's menu rows are greyed out
    p.evaluate("v9.two()"); p.evaluate("v9.menu('Zebra Group')"); p.wait_for_timeout(300)
    rows = p.locator('.meal-option-row')
    assert rows.count() >= 2 and all(rows.nth(i).is_disabled() for i in range(rows.count())), 'empty group: all rows greyed'
    assert not errors, errors
    c.close()
    print('PASS', name, 'v609 chips follow visible tabs, tab dialog, greyed menu')


with sync_playwright() as pw:
    b = pw.chromium.launch()
    for n in ('index.html', 'meal-rotation-test.html'):
        run(b, n)
    b.close()
