"""v484 (F6-F8): a cleared (uncooked) day is listed by its meal, unchecked, and its meal carries into next week;
an unchecked day keeps its meal even when next week already holds an automatic pick. Run: python3 tests/start_week_carry_browser.py"""
from datetime import datetime, timezone
from playwright.sync_api import sync_playwright
import start_week_window_browser as sw
fx = sw.fixture
fx.HOOK += r'''window.swc={info:()=>{const p=mealPlans.find(x=>x.id===activePlanId);return getDisplayedWeekdayMealsForPlan({...p,weekdayCategories,weekdayMealOverrides}).filter(e=>!e.linkedTo).map(e=>[e.day,e.cat,e.meal.name])},
 clear:day=>{const p=mealPlans.find(x=>x.id===activePlanId);const e=getDisplayedWeekdayMealsForPlan({...p,weekdayCategories,weekdayMealOverrides}).find(e=>e.day===day&&!e.linkedTo);leaveWeekEmpty(day,e.cat);follow126.home();return e.meal.name},
 autoPick:day=>{const p=mealPlans.find(x=>x.id===activePlanId);const e=getDisplayedWeekdayMealsForPlan({...p,weekdayCategories,weekdayMealOverrides}).find(e=>e.day===day&&!e.linkedTo);const other=meals.find(m=>m.cat===e.cat&&m.id!==e.meal.id);p.pendingNextWeekV1={version:1,week:'2026-11-24',choices:{x:{day,groupId:groupIdentity(e.cat,true),mealId:String(other.id),provenance:'automatic'}}};saveActiveMealPlan(false);return [e.meal.name,other.name]}};'''


def run(browser, name):
    c, p, errors, _ = fx.setup(browser, name, navigation_timeout=30000)
    p.context.new_cdp_session(p).send('Emulation.setTimezoneOverride', {'timezoneId': 'America/Los_Angeles'})
    p.clock.set_fixed_time(datetime(2026, 11, 19, 20, tzinfo=timezone.utc)); p.evaluate('sw130.seed()')
    sw.at(p, 2026, 11, 22)
    day = p.evaluate('swc.info()')[0][0]
    kept, auto = p.evaluate('d=>swc.autoPick(d)', day)
    sw.press(p, uncheck=[kept])
    got = [r for r in p.evaluate('swc.info()') if r[0] == day][0][2]
    assert got == kept, ('unchecked day keeps its meal over an automatic pick', got, kept, auto)
    p.evaluate('sw130.seed()'); sw.at(p, 2026, 11, 22)
    day = p.evaluate('swc.info()')[0][0]; hidden = p.evaluate('d=>swc.clear(d)', day)
    p.locator('.rotation-week-controls button.start-week-text').click()
    d = p.get_by_role('dialog', name='Start next week', exact=True); d.wait_for(state='visible')
    row = d.locator('label.start-week-choice', has_text='Cleared this week')
    assert row.count() == 1 and row.locator('input').is_checked() and hidden not in row.inner_text(), d.inner_text()
    assert d.locator('label.start-week-choice', has_text='Empty meal').count() == 0
    d.locator('button.smallbtn', has_text='Start next week').click(); p.wait_for_timeout(600)
    got = [r for r in p.evaluate('swc.info()') if r[0] == day][0][2]
    assert got == hidden, ('cleared meal carries forward', got, hidden)
    # Unticked cleared day: next week starts cleared too
    p.evaluate('sw130.seed()'); sw.at(p, 2026, 11, 22)
    day = p.evaluate('swc.info()')[0][0]; p.evaluate('d=>swc.clear(d)', day)
    p.locator('.rotation-week-controls button.start-week-text').click()
    d = p.get_by_role('dialog', name='Start next week', exact=True); d.wait_for(state='visible')
    d.locator('label.start-week-choice', has_text='Cleared this week').locator('input').uncheck()
    d.locator('button.smallbtn', has_text='Start next week').click(); p.wait_for_timeout(600)
    assert not [r for r in p.evaluate('swc.info()') if r[0] == day], ('unticked: stays cleared', p.evaluate('swc.info()'))
    assert p.evaluate('sw130.weeks()')['original'] == '2026-11-24'
    assert not errors, errors
    c.close(); print('PASS', name, 'v487 start week cleared days', flush=True)


if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
        for n in ['index.html', 'meal-rotation-test.html']: run(b, n)
        b.close()
