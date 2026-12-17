"""Part 2a: Weekly groups = groups used for weekly meals (toggle on), Other groups = toggle off, one open section at a time,
no expand/collapse-all icons, weekday picker lists only weekly-meal groups.

Run: python3 tests/part2a_groups_browser.py
"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402

sb.fixture.HOOK += '''window.p2a={
 setup:()=>{const used=new Set([weekdayCategories,...mealPlans.map(p=>p.weekdayCategories)].flatMap(m=>Object.values(m||{}).flatMap(v=>Array.isArray(v)?v:[v]))),off=cats.find(c=>c&&!used.has(c));const v=JSON.parse(localStorage.getItem(GROUP_ROTATION_KEY)||'{}');v[groupIdentity(off,true)]=false;localStorage.setItem(GROUP_ROTATION_KEY,JSON.stringify(v));for(const k of ['weekly','other','unassigned'])setGroupPageSectionOpen(k,k==='weekly');masterExpansionInitialized=true;masterExpandedCategories.clear();showTop=false;allMealsActive=true;groceryTabActive=false;render();return off},
 sections:()=>[...document.querySelectorAll('.master-group-section')].map(s=>[s.dataset.groupSection,[...s.querySelectorAll('.master-category-card,.master-category')].length,s.querySelector('.master-group-section-body').hidden]),
 picker:()=>{showTop=true;allMealsActive=false;render();openRecurringDayEditor('Monday')},
 unassign:()=>{meals.slice(0,3).forEach(m=>{m.cat=''});persist();for(const k of ['weekly','other','unassigned'])setGroupPageSectionOpen(k,k==='unassigned');showTop=false;allMealsActive=true;render();return meals.filter(m=>m.cat==='').length},
 weeklyOpen:()=>{for(const k of ['weekly','other','unassigned'])setGroupPageSectionOpen(k,k==='weekly');showTop=false;allMealsActive=true;render()},
 meals2d:()=>{showTop=true;allMealsActive=false;groceryTabActive=false;render()},
 info2d:()=>{const t=cookingLocalDate(new Date()),cards=[...document.querySelectorAll('.plan-meal-card[data-date]')];return {past:cards.filter(c=>c.dataset.date<t).length,collapsed:cards.filter(c=>c.classList.contains('past-day-collapsed')).length,today:cards.filter(c=>c.dataset.date===t&&c.classList.contains('today-card')).length,future:cards.filter(c=>c.dataset.date>t&&c.classList.contains('past-day-collapsed')).length}},
 edit:cat=>openMasterCategoryEditMenu(cat),
 names:key=>[...document.querySelectorAll('.master-group-section[data-group-section="'+key+'"] .master-category-heading,.master-group-section[data-group-section="'+key+'"] h3')].map(x=>x.textContent)
};'''


def run(browser, name):
    c, p, errors, prefix = sb.open_page(browser, name)
    off = p.evaluate('p2a.setup()')
    p.wait_for_timeout(400)
    assert p.get_by_role('button', name='Expand all groups', exact=True).count() == 0
    assert p.get_by_role('button', name='Collapse all groups', exact=True).count() == 0
    sec = lambda k: p.locator('.master-group-section[data-group-section="%s"]' % k)
    tog = lambda k: sec(k).locator('.master-group-section-toggle').click() or p.wait_for_timeout(300)
    weekly = sec('weekly').inner_text()
    assert off not in weekly, (off, weekly[:200])
    tog('other')  # v491: opening Other leaves Weekly open (no accordion)
    assert off in sec('other').inner_text()
    assert {k for k, n, h in p.evaluate('p2a.sections()') if not h} >= {'weekly', 'other'}, p.evaluate('p2a.sections()')
    tog('other')  # close Other; Weekly stays open
    assert [k for k, n, h in p.evaluate('p2a.sections()') if not h] == ['weekly'], p.evaluate('p2a.sections()')
    # Weekday picker lists only groups used for weekly meals.
    p.evaluate('p2a.picker()')
    p.wait_for_timeout(400)
    labels = p.locator('.recurring-group-row input').evaluate_all('xs=>xs.map(x=>x.getAttribute("aria-label"))')
    assert labels and off not in labels, (off, labels)
    sb.shot(p, name, 'part2a-groups')
    p.locator('.recipe-bulk-dialog button[aria-label^="Cancel"]').first.click()
    p.evaluate('c=>p2a.edit(c)', off)
    p.wait_for_timeout(300)
    gap = p.evaluate("""()=>{const l=document.querySelector('.recipe-bulk-dialog .settings-display-option'),sw=l.querySelector('.preference-switch-control').getBoundingClientRect(),r=document.createRange();r.selectNodeContents(l.lastChild);return r.getBoundingClientRect().left-sw.right}""")
    assert 4 <= gap <= 8, gap
    p.locator('.recipe-bulk-dialog button[aria-label^="Cancel"]').first.click()
    p.wait_for_timeout(300)
    p.evaluate('p2a.weeklyOpen()')
    p.wait_for_timeout(300)
    days = p.locator('.master-category-days').all_inner_texts()
    assert days and all(d.strip(' ·') for d in days), days
    colors = p.locator('.master-category-card').evaluate_all('xs=>xs.map(x=>x.style.getPropertyValue("--group-stripe")).filter(Boolean)')
    active = p.evaluate("[...document.querySelectorAll('.master-category-this-week')].length")
    assert 1 <= len(colors) <= active, (colors, active)  # only groups active this week are colored
    sb.shot(p, name, 'part2c-group-colors')
    n = p.evaluate('p2a.unassign()')
    p.wait_for_timeout(400)
    bar = p.locator('.unassigned-bulk-bar')
    assert bar.count() == 1 and bar.evaluate('e=>getComputedStyle(e).position') == 'sticky'
    bar.get_by_role('button', name='Select all', exact=True).click()
    assert bar.locator('.unassigned-bulk-count').inner_text() == '%d selected' % n, bar.inner_text()
    assert p.locator('.unassigned-check input:checked').count() == n
    bar.get_by_role('button', name='Deselect all', exact=True).click()
    assert bar.locator('.unassigned-bulk-count').inner_text() == '0 selected'
    assert p.locator('.unassigned-check input:checked').count() == 0
    sb.shot(p, name, 'part2b-unassigned-bar')
    # Part 2d: past days fold into slim rows; today is outlined; the chevron opens a past day in place.
    from datetime import datetime, timezone
    p.clock.set_fixed_time(datetime(2026, 11, 19, 20, tzinfo=timezone.utc))  # Thursday: Tue/Wed are past, Thu is today
    p.evaluate('p2a.meals2d()')
    p.wait_for_timeout(500)
    p.wait_for_selector('.plan-meal-card[data-date]', timeout=5000)
    info = p.evaluate('p2a.info2d()')
    assert info['past'] == 2 and info['collapsed'] == 2 and info['future'] == 0, info
    assert info['today'] == 1, info
    sb.shot(p, name, 'part2d-meals-before')
    if info['collapsed']:
        card = p.locator('.plan-meal-card[data-date="2026-11-17"]')
        h = card.bounding_box()['height']
        assert h < 60, h
        card.locator('.meal-actions-toggle').first.click()
        p.wait_for_timeout(300)
        assert 'plan-card-expanded' in card.get_attribute('class'), 'one tap opens the edit view'
        assert card.locator('.expanded-meal-actions').is_visible()
        assert card.bounding_box()['height'] > 80
        card.locator('.meal-actions-toggle').first.click()
        p.wait_for_timeout(300)
        assert 'plan-card-expanded' not in card.get_attribute('class')
        assert card.bounding_box()['height'] < 60, 'closing returns to the slim row'
    sb.shot(p, name, 'part2d-meals')
    assert not errors, errors
    c.close()
    print('PASS', name, 'part 2a: sections by weekly toggle, accordion, no expand-all, weekday picker', flush=True)


if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
        for n in ['index.html', 'meal-rotation-test.html']:
            run(b, n)
        b.close()
