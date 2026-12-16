"""Balanced day groups + picker browse lists (2026-11-19).

- Groups on one day get turns in proportion to their distinct Regulars, spread out, with a 1-in-4 minimum.
- A recipe shared by two of the day's groups counts once.
- Start next week (real UI) follows the balanced turns; credits survive reload/validation; Undo restores them.
- Choose meal browse list shows only Weekly groups and their Regulars; search finds Off menu recipes;
  Add side browse list shows only side groups.

Run: python3 tests/balanced_rotation_browser.py   (screenshots in /tmp/balanced)
"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402
import start_week_window_helper as sww  # noqa: E402
sww.register(sb.fixture)

OUT = Path('/tmp/balanced')
OUT.mkdir(parents=True, exist_ok=True)

sb.fixture.HOOK += '''window.bal={
 setSeq:(groups)=>{const plan=mealPlans.find(p=>p.id===activePlanId);plan.alternatingGroupsV1={Tuesday:{day:'Tuesday',groups:groups.map(g=>groupIdentity(g,true)),position:0}};weekdayCategories.Tuesday=[groups[0]];plan.weekdayCategories={...plan.weekdayCategories,Tuesday:[groups[0]]};saveActiveMealPlan();persist();renderList()},
 simulate:(groups,n)=>{const plan={id:'sim'},seq={day:'Tuesday',groups:groups.map(g=>groupIdentity(g,true)),position:0},out=[];for(let i=0;i<n;i++){const t=nextSequenceTurn(plan,seq);seq.position=t.index;seq.credits=t.credits;out.push(sequenceGroup(seq.groups[t.index]))}return out},
 shares:(groups)=>sequenceGroupShares({id:'sim'},{day:'Tuesday',groups:groups.map(g=>groupIdentity(g,true)),position:0}).map(g=>[g.cat,Math.round(g.share*1000)/1000]),
 share:()=>{const r=meals.find(m=>m.cat==='Rice');r.linkGroup='shared-test';meals.push({...JSON.parse(JSON.stringify(r)),id:9901,cat:'Potatoes',linkGroup:'shared-test'});persist()},
 tuesday:()=>weekdayCategories.Tuesday[0],
 credits:()=>JSON.parse(JSON.stringify(mealPlans.find(p=>p.id===activePlanId).alternatingGroupsV1.Tuesday)),
 offMenu:()=>{const m=meals.find(m=>m.cat==='Rice'&&m.rotation&&!getDisplayedWeekdayMeals().some(e=>String(e.meal.id)===String(m.id)));m.rotation=false;persist();return m.name},
 open:()=>{const e=getDisplayedWeekdayMeals().find(x=>!x.linkedTo&&!x.servingParentId);openWeekdayMealChooser(e.day,e.cat,e.meal)},
 offIds:ids=>ids.some(id=>meals.find(m=>String(m.id)===id)?.rotation===false),
 fixedSide:()=>{const parent=meals.find(m=>m.id===3),veg=meals.find(m=>m.cat==='Vegetables');parent.serveWithEntriesV1=[{id:'fx',type:'fixed',recipeId:String(veg.id),always:true}];persist()},
 dayEditor:()=>openRecurringDayEditor('Tuesday'),
 tuesdayMeal:()=>getDisplayedWeekdayMeals().find(e=>e.day==='Tuesday'&&!e.linkedTo&&!e.servingParentId)?.meal.name,
 openTue:(week=0)=>{follow126.home(week);const src=week?previewMealPlanAdvance():{entries:getDisplayedWeekdayMeals()};const e=src.entries.find(x=>x.day==='Tuesday'&&!x.linkedTo&&!x.servingParentId);openWeekdayMealChooser(e.day,e.cat,e.meal)},
 nextTue:()=>{const e=previewMealPlanAdvance().entries.find(x=>x.day==='Tuesday'&&!x.linkedTo&&!x.servingParentId);return [e.cat,e.meal.cat]},
 tueCat:()=>getDisplayedWeekdayMeals().find(e=>e.day==='Tuesday'&&!e.linkedTo&&!e.servingParentId)?.meal.cat,
 cats:()=>[...cats],
 sideGroups:()=>sidePickerGroups(),
 openSide:()=>{const e=getDisplayedWeekdayMeals().find(x=>!x.linkedTo&&!x.servingParentId);openAddSideDialog(e.meal,e.day,[],()=>{})},
 otherGroup:()=>{const values=JSON.parse(localStorage.getItem(GROUP_ROTATION_KEY)||'{}');values[groupIdentity('Vegetables',true)]=false;localStorage.setItem(GROUP_ROTATION_KEY,JSON.stringify(values));renderList()}
};'''


def is_spread(seq, small):
    return all(not (a == small and b == small) for a, b in zip(seq, seq[1:]))


def start_next_week(p):
    sww.enter_due_window(p)  # issue 130: only inside the due window
    p.add_style_tag(content='#aiToast{pointer-events:none!important}')  # a toast covered the button on the test page
    p.locator('.start-week-text').first.click()
    p.get_by_role('button', name='Start next week →').last.click()
    p.wait_for_timeout(300)


def run(browser, name):
    c, p, errors, _ = sb.open_page(browser, name)
    # Proportional turns: 5 rice + 2 potatoes -> 5 and 2 per 7, never two potatoes in a row.
    seq = p.evaluate('bal.simulate(["Rice","Potatoes"],14)')
    assert seq.count('Rice') == 10 and seq.count('Potatoes') == 4, seq
    assert is_spread(seq, 'Potatoes'), seq
    # Minimum share: 5 rice + 1 vegetable -> vegetable gets 1 in 4.
    assert p.evaluate('bal.shares(["Rice","Vegetables"])') == [['Rice', 0.75], ['Vegetables', 0.25]]
    seq = p.evaluate('bal.simulate(["Rice","Vegetables"],8)')
    assert seq.count('Vegetables') == 2, seq
    # Shared recipe counts once (split): Rice 4.5, Potatoes 2.5.
    p.evaluate('bal.share()')
    assert p.evaluate('bal.shares(["Rice","Potatoes"])') == [['Rice', 0.643], ['Potatoes', 0.357]]
    c.close()

    # Real Start next week flow, reload validation, Undo.
    c, p, errors, _ = sb.open_page(browser, name)
    p.evaluate('bal.setSeq(["Rice","Potatoes"])')
    label = p.locator('.plan-card-group').first.text_content()
    assert 'Rice' in label and 'Potatoes' in label, label
    got = []
    for _ in range(7):
        start_next_week(p)
        got.append(p.evaluate('bal.tuesday()'))
    assert got.count('Rice') == 5 and got.count('Potatoes') == 2 and is_spread(got, 'Potatoes'), got
    saved = p.evaluate('bal.credits()')
    assert 'credits' in saved, saved
    p.reload()
    p.wait_for_timeout(500)
    assert p.evaluate('bal.credits()') == saved, 'credits lost on reload'
    assert not p.locator('text=Saved data is unavailable').count()
    before = p.evaluate('bal.credits()')
    start_next_week(p)
    assert p.evaluate('bal.credits()') != before
    p.get_by_role('button', name='Undo', exact=True).first.click()
    p.wait_for_timeout(300)
    assert p.evaluate('bal.credits()') == before, 'Undo did not restore turns'
    c.close()

    # Choose meal browse list: Weekly groups + Regulars only; search still finds Off menu.
    c, p, errors, _ = sb.open_page(browser, name)
    off = p.evaluate('bal.offMenu()')
    p.evaluate('bal.otherGroup()')
    p.evaluate('bal.open()')
    picker = p.locator('.weekday-meal-picker')
    groups = picker.locator('.master-category-card').evaluate_all('els=>els.map(e=>e.dataset.group)')
    assert 'Vegetables' not in groups and 'Rice' in groups, groups
    names = picker.locator('.weekday-meal-choice').evaluate_all('els=>els.map(e=>e.dataset.mealId)')
    assert not p.evaluate('ids=>bal.offIds(ids)', names), 'Off menu shown'
    p.screenshot(path=str(OUT / (name.split('.')[0] + '-choose-meal.png')))
    picker.locator('input[type=search]').fill(off)  # O5 (v777): search box always shown
    assert picker.locator('.weekday-meal-choice', has_text=off).count() >= 1, 'search should find Off menu'
    p.screenshot(path=str(OUT / (name.split('.')[0] + '-choose-search.png')))
    picker.get_by_role('button', name='Cancel').click()
    # Add side browse list: only groups used for sides.
    assert p.evaluate('bal.sideGroups()') == p.evaluate('bal.cats()'), 'no side groups yet -> all groups'
    p.evaluate('bal.fixedSide()')
    side_groups = p.evaluate('bal.sideGroups()')
    assert side_groups == ['Vegetables'], side_groups
    p.evaluate('bal.openSide()')
    shown = p.locator('.serving-add-dialog .master-category-card').evaluate_all('els=>els.map(e=>e.dataset.group)')
    assert shown and set(shown) <= set(side_groups), (shown, side_groups)
    p.screenshot(path=str(OUT / (name.split('.')[0] + '-add-side.png')))
    assert not errors, errors
    c.close()
    # Groups pop-up: picks keep their order below the first; adding groups keeps this week's group and meal.
    c, p, errors, _ = sb.open_page(browser, name)
    meal = p.evaluate('bal.tuesdayMeal()')
    p.evaluate('bal.dayEditor()')
    rows = p.locator('.recurring-group-row input')
    p.get_by_label('Vegetables', exact=True).check()
    p.get_by_label('Potatoes', exact=True).check()
    order = rows.evaluate_all('xs=>xs.filter(x=>x.checked).map(x=>x.getAttribute("aria-label"))')
    assert order[0] == 'Rice' and sorted(order) == ['Potatoes', 'Rice', 'Vegetables'], order  # S88 (v741): ticking no longer reorders the list
    p.screenshot(path=str(OUT / (name.split('.')[0] + '-day-groups.png')))
    p.get_by_role('button', name='Save meal groups').click()
    p.wait_for_timeout(300)
    assert p.evaluate('bal.tuesday()') == 'Rice' and p.evaluate('bal.tuesdayMeal()') == meal
    assert p.locator('.plan-card-group').first.text_content() == 'Rice · Vegetables · Potatoes'
    assert not errors, errors
    c.close()
    # Use next <Group> meal buttons, this week and next week, with Undo.
    c, p, errors, _ = sb.open_page(browser, name)
    p.evaluate('bal.setSeq(["Rice","Potatoes"])')
    meal = p.evaluate('bal.tuesdayMeal()')
    p.evaluate('bal.openTue()')
    # O5 (v777): the Use next <Group> buttons are rows in the Next scheduled meal tab; the check confirms
    p.get_by_role('tab', name='Next scheduled meal').click()
    labels = p.locator('.weekday-next-choice').evaluate_all('els=>els.map(e=>e.dataset.group)')
    assert labels == ['Rice', 'Potatoes'], labels
    p.screenshot(path=str(OUT / (name.split('.')[0] + '-use-next-groups.png')))
    p.locator('.weekday-next-choice[data-group=Potatoes]').click()
    p.locator('.weekday-meal-picker').get_by_role('button', name='Save').evaluate('b=>b.click()')
    p.wait_for_timeout(300)
    assert p.evaluate('bal.tuesday()') == 'Potatoes' and p.evaluate('bal.tueCat()') == 'Potatoes'
    assert p.locator('.plan-card-group').first.text_content() == 'Potatoes · Rice'
    p.get_by_role('button', name='Undo', exact=True).first.click()
    p.wait_for_timeout(300)
    assert p.evaluate('bal.tuesday()') == 'Rice' and p.evaluate('bal.tuesdayMeal()') == meal
    before = p.evaluate('bal.nextTue()')
    other = 'Rice' if before[0] == 'Potatoes' else 'Potatoes'
    p.evaluate('bal.openTue(1)')
    p.get_by_role('tab', name='Next scheduled meal').click()
    p.locator('.weekday-next-choice[data-group=%s]' % other).click()
    p.locator('.weekday-meal-picker').get_by_role('button', name='Save').evaluate('b=>b.click()')
    p.wait_for_timeout(300)
    assert p.evaluate('bal.nextTue()') == [other, other], p.evaluate('bal.nextTue()')
    assert p.evaluate('bal.tuesday()') == 'Rice' and p.evaluate('bal.tuesdayMeal()') == meal, 'this week must not change'
    p.reload()
    p.wait_for_timeout(400)
    assert p.evaluate('bal.nextTue()') == [other, other]
    assert not errors, errors
    c.close()
    print('side groups', side_groups, 'shown', shown)
    print('PASS', name, 'balanced day groups, Start next week/Undo/reload, picker browse filtering', flush=True)


if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch(args=['--no-sandbox'])
        for n in ['index.html', 'meal-rotation-test.html']:
            run(b, n)
        b.close()
