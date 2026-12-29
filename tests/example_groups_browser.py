"""v533: Meal Groups 'Example groups' (onboarding plan D): sectioned examples with no recipes, existing names marked,
'Add your own...', 'Add N groups' creates empty groups in one Undo step, then 'Pick a night' offers only free nights.
Run: python3 tests/example_groups_browser.py"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402
sb.fixture.HOOK += r'''window.eg={setup:()=>{const free=orderedDays().filter(d=>!getDayCategories(d).some(c=>cats.includes(c)));if(free.length<2){for(const d of orderedDays().slice(-2)){weekdayCategories[d]=[];}saveActiveMealPlan();persist()}cats=cats.includes('Soup')?cats:[...cats,'Soup'];persist();showTop=false;groceryTabActive=false;aiTabActive=false;allMealsActive=false;render();return orderedDays().filter(d=>!getDayCategories(d).some(c=>cats.includes(c)))},
 open:()=>openExampleGroups(),taken:()=>orderedDays().filter(d=>getDayCategories(d).some(c=>cats.includes(c)&&groupUsesRotation(c))),seq:d=>{const p=mealPlans.find(p=>p.id===activePlanId);const q=Object.values(p.alternatingGroupsV1||{}).find(x=>x.day===d);return q?q.groups.map(sequenceGroup):null},cats:()=>[...cats],day:d=>getDayCategories(d),undo:()=>undo()};'''


def run(browser, name):
    c, p, errors, prefix = sb.open_page(browser, name)
    free = p.evaluate('eg.setup()')
    assert len(free) >= 1, free
    before = p.evaluate('eg.cats()')
    p.evaluate('eg.open()'); p.wait_for_timeout(400)
    d = p.locator('.example-groups-dialog')
    t = ' '.join(d.inner_text().lower().split())
    assert t.index('theme nights') < t.index('tacos') < t.index('by main ingredient') < t.index('chicken') < t.index('by effort'), t[:300]
    soup = d.locator('label', has_text='Soup').first
    assert 'you have this' in soup.inner_text() and soup.locator('input').is_disabled()
    assert d.locator('.example-groups-add').is_disabled()
    d.locator('label', has_text='Tacos').locator('input').check()
    d.locator('label', has_text='Fish').locator('input').check()
    d.get_by_label('Add your own group').fill('Curry night'); d.get_by_label('Add this group').click(); p.wait_for_timeout(200)
    assert d.locator('label', has_text='Curry night').locator('input').is_checked()
    assert d.locator('.example-groups-add').inner_text().strip() == 'Add 3 groups'
    d.get_by_label('Add your own group').fill('soup'); d.get_by_label('Add this group').click(); p.wait_for_timeout(200)
    assert 'already have' in d.locator('.recipe-bulk-error').inner_text()
    d.locator('.example-groups-add').click(); p.wait_for_timeout(700)
    cats = p.evaluate('eg.cats()')
    assert all(x in cats for x in ['Tacos', 'Fish', 'Curry night']) and len(cats) == len(before) + 3, cats
    n = p.locator('.example-nights-dialog')
    assert n.count() == 1
    chips = n.locator('.example-night-chip[data-group="Tacos"]')
    assert chips.count() > len(free), 'v535: taken nights offered too'
    n.locator(f'.example-night-chip[data-group="Tacos"][data-day="{free[0]}"]').click(); p.wait_for_timeout(100)
    assert n.locator(f'.example-night-chip[data-group="Fish"][data-day="{free[0]}"]').is_disabled(), 'a night goes to one new group'
    taken = p.evaluate('eg.taken()')[0]
    held = p.evaluate(f"eg.day('{taken}')")
    n.locator(f'.example-night-chip[data-group="Fish"][data-day="{taken}"]').click(); p.wait_for_timeout(100)
    note = n.locator('.example-night-note:visible').inner_text()
    assert 'Fish will take turns with' in note and taken in note, note
    n.get_by_role('button', name='Done').click(); p.wait_for_timeout(900)
    assert p.evaluate(f"eg.day('{free[0]}')") == ['Tacos'], p.evaluate(f"eg.day('{free[0]}')")
    seq = p.evaluate(f"eg.seq('{taken}')")
    assert seq and 'Fish' in seq and held[0] in seq, (seq, held)
    assert 'Added 3 groups' not in p.locator('body').inner_text()
    assert not errors, errors
    c.close(); print('PASS', name, 'v533 example groups', flush=True)


if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
        for n in ['index.html', 'meal-rotation-test.html']: run(b, n)
        b.close()
