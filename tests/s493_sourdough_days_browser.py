"""S493 (Elisabeth 2027-01-01): how many days before the meal the two automatic sourdough to-dos come is chosen in Settings > Display > Recipe to-dos, each by itself.
Run: python3 tests/s493_sourdough_days_browser.py  (pictures go to /tmp/s493)"""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
sb.fixture.HOOK += '''window.s493={
 seed:()=>{const plan=mealPlans[0],e=getDisplayedWeekdayMealsForPlan(plan).find(x=>!x.linkedTo&&x.day==='Thursday')||getDisplayedWeekdayMealsForPlan(plan).filter(x=>!x.linkedTo).at(-1);s493.id=e.meal.id;const m=meals.find(m=>m.id===e.meal.id);m.ingredients=['1 loaf sourdough bread'];m.makeAheadTasks=[];persist();renderList()},
 due:()=>Object.fromEntries(scheduledMakeAheadTasks().filter(r=>String(r.entry.meal.id)===String(s493.id)&&/^sourdough/.test(r.task.autoPrep)).slice(0,2).map(r=>[r.task.autoPrep.slice(10),Math.round((Date.parse(r.scheduled)-Date.parse(r.due))/864e5)])),
 tasks:list=>{const m=meals.find(m=>m.id===s493.id);if(list)m.makeAheadTasks=list;return recipeMakeAheadTasks(m).filter(t=>t.autoPrep).map(t=>t.daysBefore)},
 draft:()=>captureSettingsDraft(),restore:d=>restoreSettingsDraft(d),check:v=>{try{validateSavedRecords({mealRotationMakeAheadDisplayV1:JSON.stringify(v)});return 'ok'}catch(e){return e.message}},valid:list=>list.map(validSourdoughDays),
 prefs:()=>[makeAheadDisplayPrefs.sourdoughFeedDays,makeAheadDisplayPrefs.sourdoughBreadDays],
 saved:()=>{const s=JSON.parse((typeof testStorage==='undefined'?localStorage:testStorage).getItem(MAKE_AHEAD_DISPLAY_KEY)||'{}');return [s.sourdoughFeedDays,s.sourdoughBreadDays]}};'''
OUT = Path('/tmp/s493'); OUT.mkdir(exist_ok=True)


def open_settings(p):
    p.click('#settings'); p.wait_for_timeout(300)
    for name in ('Display', 'Recipe to-dos'):
        s = p.locator('#settingsPanel summary', has_text=name).first
        if s.evaluate('n=>!n.parentElement.open'): s.click(); p.wait_for_timeout(250)


def run(b, name):
    c, p, errors, _ = sb.open_page(b, name); ev = p.evaluate
    ev('s493.seed()'); open_settings(p)
    feed, bread = p.locator('[data-prep-days=sourdoughFeedDays]'), p.locator('[data-prep-days=sourdoughBreadDays]')
    switch = p.locator('#settingsPanel label', has_text='Automatic sourdough reminders').locator('input')
    assert feed.is_disabled() and bread.is_disabled() and ev('s493.due()') == {}
    feed.scroll_into_view_if_needed(); p.screenshot(path=str(OUT / (name[:5] + '-off.png')))
    switch.click(); assert feed.is_enabled()
    assert ev('s493.due()') == {'feed': 2, 'bread': 1}, ev('s493.due()')
    assert '2 days before' in feed.inner_text() and '1 day before' in bread.inner_text()
    p.screenshot(path=str(OUT / (name[:5] + '-on.png')))
    feed.click(); p.wait_for_timeout(300); p.screenshot(path=str(OUT / (name[:5] + '-pick.png')))
    assert p.locator('.setup-pick').all_inner_texts() == ['Same day', '1 day before'] + ['%d days before' % n for n in range(2, 8)]
    p.keyboard.press('Escape') if p.locator('.setup-pick').count() == 0 else p.locator('.setup-pick.is-current').click()
    assert ev('s493.prefs()') == [2, 1]
    feed.click(); p.get_by_text('3 days before', exact=True).click()
    bread.click(); p.get_by_text('Same day', exact=True).click(); p.wait_for_timeout(200)
    assert ev('s493.due()') == {'feed': 3, 'bread': 0} and ev('s493.saved()') == [3, 0], ev('s493.due()')
    assert '3 days before' in feed.inner_text() and 'Same day' in bread.inner_text()
    # the settings X puts both back; the check keeps them
    draft = ev('s493.draft()'); bread.click(); p.get_by_text('7 days before', exact=True).click()
    assert ev('s493.prefs()') == [3, 7]; ev('d=>s493.restore(d)', draft); assert ev('s493.prefs()') == [3, 0] and ev('s493.saved()') == [3, 0]
    # one recipe's own days win; one with only its words changed follows Settings; a deleted one stays away
    auto = lambda kind, **k: {'id': 'automatic-prep:%s:v1' % kind, 'autoPrep': kind, 'description': 'Mine', 'daysBefore': 2, **k}
    assert ev('l=>s493.tasks(l)', [auto('sourdough-feed', autoEdited=True, autoTimingEdited=False)]) == [3, 0]
    assert ev('l=>s493.tasks(l)', [auto('sourdough-feed', autoEdited=False, autoTimingEdited=True)]) == [2, 0]
    assert ev('l=>s493.tasks(l)', [auto('sourdough-feed', autoSuppressed=True)]) == [0]
    # a value that can't be is not taken from a draft
    ev("()=>{const d=JSON.parse(s493.draft());d.sourdoughFeedDays=99;s493.restore(JSON.stringify(d))}"); assert ev('s493.prefs()') == [3, 0]
    assert ev('s493.valid([0,7,8,-1,1.5,"2",null])') == [True, True, False, False, False, False, False]
    # backups: good days and older ones without days are fine, others are refused; the days are still there after the app is opened again
    assert [ev('v=>s493.check(v)', v) for v in ({'sourdoughFeedDays': 7, 'sourdoughBreadDays': 0}, {'automaticSourdough': True})] == ['ok', 'ok']
    assert 'Invalid display' in ev('v=>s493.check(v)', {'sourdoughFeedDays': 'x'})
    p.reload(); p.wait_for_function('window.s493&&document.querySelector("#settings")'); p.wait_for_timeout(500)
    assert ev('s493.prefs()') == [3, 0] and p.locator('.plan-meal-card').count(), ev('s493.prefs()')
    assert ev('document.documentElement.scrollWidth') <= 360 and not errors, errors
    c.close(); print('PASS', name, flush=True)


if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for n in ['index.html', 'meal-rotation-test.html']: run(b, n)
        b.close()
