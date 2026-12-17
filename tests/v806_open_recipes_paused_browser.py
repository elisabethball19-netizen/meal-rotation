"""v806 (S149): in Open Recipes a paused side of the day's meal is listed but unchecked; on for this week = checked.
Run: python3 tests/v806_open_recipes_paused_browser.py"""
from playwright.sync_api import sync_playwright
import v623_sometimes_links_browser as v
sb = v.sb
sb.fixture.HOOK += r'''window.s149={
 picker:()=>openViewerRecipes(),
 open:mid=>{const plan=mealPlans.find(p=>p.id===activePlanId)||mealPlans[0],e=recipePlanEntries(plan.id).find(x=>x.meal.id===mid&&x.linkedTo==null);openRecipeViewer(e.meal,cookingContext(plan.id,e.day,e.cat,e.meal))},
 weekOn:(mid,sid)=>{const plan=mealPlans.find(p=>p.id===activePlanId)||mealPlans[0],all=recipePlanEntries(plan.id),e=all.find(x=>x.meal.id===sid);setSometimesWeekOn(sometimesWeekKey(plan.id,e.day,sid,mid,cookingLocalDate(scheduledOccurrenceDate({...e,planId:plan.id},plan.rotationCalendar))),true)}
};'''

def run(b, name):
    c, p, errors, _ = sb.open_page(b, name)
    mid, sid, _n = p.evaluate('sl.setup()')
    p.evaluate('sl.week()'); p.wait_for_timeout(500)
    def check(expected):
        p.evaluate('m=>s149.open(m)', mid)
        p.evaluate('s149.picker()')
        d = p.get_by_role('dialog', name='Open Recipes', exact=True)
        box = d.locator('[data-meal-id="%s"] input' % sid)
        assert box.count() == 1, 'listed'
        assert box.is_checked() == expected, (expected, box.is_checked())
    check(True)  # not paused
    p.reload(); p.wait_for_timeout(800)
    p.evaluate('([m,s])=>sl.sometimes(m,s)', [mid, sid]); p.evaluate('sl.week()')
    check(False)  # paused
    p.get_by_role('button', name='Open selected recipes', exact=True).evaluate('e=>e.click()')
    assert p.locator('.recipe-tab-strip [role=tab]', has_text='Salsa Roja').count() == 0, 'not opened'
    p.evaluate('m=>s149.open(m)', mid); p.evaluate('s149.picker()')
    p.locator('.recipe-open-choice[data-meal-id="%s"] input' % sid).evaluate('e=>e.click()')
    p.get_by_role('button', name='Open selected recipes', exact=True).evaluate('e=>e.click()')
    p.wait_for_timeout(500); assert 'Salsa R' in p.locator('.recipe-tab-strip [role=tab][aria-selected=true]').inner_text(), 'v807: picked recipe in front'
    p.reload(); p.wait_for_timeout(800); p.evaluate('sl.week()')
    p.evaluate('([m,s])=>s149.weekOn(m,s)', [mid, sid])
    check(True)  # on for this week
    assert not errors, errors
    print('PASS', name, 'S149 paused side unchecked'); c.close()

with sync_playwright() as pw:
    b = pw.chromium.launch()
    for n in ('index.html', 'meal-rotation-test.html'):
        run(b, n)
    b.close()
