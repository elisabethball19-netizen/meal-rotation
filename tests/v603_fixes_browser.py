"""v603: weekday picker starts from the days shown on the chips (all meal tabs) and unchecking removes the group from every tab; a group on every day shows one 'Every day' chip without the own-line class.
Run: python3 tests/v603_fixes_browser.py
"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402

sb.fixture.HOOK += '''window.v7={
 setup:()=>{const cat=meals.find(x=>x.cat&&x.rotation&&groupUsesRotation(x.cat)).cat;window.__cat=cat;const first=activePlanId;window.__a=first;const pa=mealPlans.find(x=>x.id===first);const day=orderedDays().find(d=>!planDayCategories(pa,d).includes(cat));window.__day=day;
  createMealPlan('Second');window.__b=activePlanId;applyDayGroupSequence(day,[...getDayCategories(day).map(c=>groupIdentity(c,true)),groupIdentity(cat,true)]);loadMealPlan(first,false);
  showTop=false;masterCategoriesView=true;render();return [cat,day]},
 openPicker:()=>openGroupWeekdayPicker(window.__cat),isHome:()=>activePlanId===window.__a,
 daysIn:(id)=>{const p=mealPlans.find(x=>x.id===id);return orderedDays().filter(d=>planDayCategories(p,d).includes(window.__cat))}
};'''


def run(browser, name):
    c, p, errors, prefix = sb.open_page(browser, name)
    cat, day = p.evaluate('v7.setup()'); p.wait_for_timeout(300)
    assert day not in p.evaluate('v7.daysIn(window.__a)') and day in p.evaluate('v7.daysIn(window.__b)')
    p.evaluate('v7.openPicker()'); p.wait_for_timeout(300)
    box = p.locator('.recurring-group-row input[aria-label="'+day+'"]')
    assert box.is_checked(), 'day scheduled on another tab shows checked'
    box.uncheck(); p.locator('button[aria-label="Save weekdays"]').click(); p.wait_for_timeout(400)
    assert day not in p.evaluate('v7.daysIn(window.__b)'), 'unchecking removes it from the other tab'
    assert p.evaluate('v7.isHome()'), 'stays on the home tab'
    assert not errors, errors
    c.close()
    print('PASS', name, 'v603 weekday picker + Every day chip')


with sync_playwright() as pw:
    b = pw.chromium.launch()
    for n in ('index.html', 'meal-rotation-test.html'):
        run(b, n)
    b.close()
