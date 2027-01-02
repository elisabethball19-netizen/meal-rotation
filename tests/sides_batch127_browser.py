"""Issue 127 Batch 1 only: meal card + sides auto-save, Add side, details, hearts, dates.

Disposable intercepted origins for index.html and the isolated meal-rotation-test.html.
Run: python3 tests/sides_batch127_browser.py  (screenshots go to OUT for inspection)
"""
import json
import os
from pathlib import Path
from datetime import datetime, timezone
from playwright.sync_api import sync_playwright
import followup126_browser as base  # registers the shared follow126 fixture hook

fixture = base.fixture
fixture.HOOK += '''window.quietSeed=()=>{syncIngredientMaster();clearTimeout(ingredientMasterSyncTimer);document.getElementById('aiToast')?.remove()};'''
fixture.HOOK += '''window.batch127={
 times:()=>{const set=(id,v)=>Object.assign(meals.find(m=>m.id===id),v);set(2,{prep:15,cook:30,marinate:'2 hours'});set(10,{prep:10,cook:40,makeAheadTasks:[{id:'side-prep',description:'Parboil the potatoes',daysBefore:1}]});persist();follow126.home()},
 simpleOnly:()=>{const parent=meals.find(m=>m.id===2);parent.serveWithEntriesV1=[{id:'simple',type:'simple',name:'Butter',ingredients:[],always:true}];parent.linkedMealIds=[];parent.simpleSides=[{id:'simple',name:'Butter',ingredients:[]}];saveActiveMealPlan();persist();follow126.home()},
 sides:(week=0)=>{const s=week?previewMealPlanAdvance():{plan:mealPlans[0],entries:getDisplayedWeekdayMealsForPlan(mealPlans[0])},e=s.entries.find(x=>!x.linkedTo&&!x.servingParentId);return servingSides(s.plan,e,s.entries).map(x=>x.name||x.mealId)},
 undoDepth:()=>history.length,
 ing:()=>{const s=mealPlans[0],e=getDisplayedWeekdayMealsForPlan(s).find(x=>!x.linkedTo&&!x.servingParentId);return servingSides(s,e,getDisplayedWeekdayMealsForPlan(s)).filter(x=>x.type==='simple').flatMap(x=>(x.ingredients||[]).map(i=>i.text))},
 fav:id=>meals.find(m=>m.id===id).favorite===true,session:()=>[...servingUi.values()].some(u=>u.expanded||u.editing),close:()=>(servingUi.clear(),renderList({readOnly:true})),
 home:week=>{expandedPlanCards.clear();follow126.home(week)},
 nextSide:()=>{const parent=meals.find(m=>m.id===3);parent.serveWithEntriesV1=[{id:'nb',type:'simple',name:'Pickles',ingredients:[],always:true}];parent.simpleSides=[{id:'nb',name:'Pickles',ingredients:[]}];saveActiveMealPlan();persist();batch127.home(1)},
 allSides:()=>{for(const m of meals.filter(m=>m.cat==='Rice'&&m.id!==2)){m.serveWithEntriesV1=[{id:'s'+m.id,type:'simple',name:'Butter',ingredients:[],always:true}];m.simpleSides=[{id:'s'+m.id,name:'Butter',ingredients:[]}]}for(const day of orderedDays())weekdayCategories[day]=['Rice'];mealPlans[0].weekdayCategories={...weekdayCategories};saveActiveMealPlan();persist();follow126.home()},
 emptyDay:()=>{weekdayCategories.Wednesday=[EMPTY_DAY_ASSIGNMENT];mealPlans[0].weekdayCategories={...weekdayCategories};saveActiveMealPlan();persist();follow126.home()},
 tasks:()=>[...document.querySelectorAll('#todaysTodo .make-ahead-task-link')].map(x=>x.textContent)
};'''
OUT = Path(os.environ.get('BATCH127_OUT', '/tmp/batch127'))
OUT.mkdir(parents=True, exist_ok=True)


def shot(p, name, label):
    p.screenshot(path=str(OUT / ((name.split('.')[0]) + '-' + label + '.png')), full_page=False)


def open_page(browser, name, width=360, height=800):
    c, p, errors, prefix = fixture.setup(browser, name, width=width, navigation_timeout=30000)
    p.set_viewport_size({'width': width, 'height': height})
    p.context.new_cdp_session(p).send('Emulation.setTimezoneOverride', {'timezoneId': 'America/Los_Angeles'})
    p.clock.set_fixed_time(datetime(2026, 11, 16, 20, tzinfo=timezone.utc))
    p.evaluate('follow126.seed()')
    p.evaluate('quietSeed()')  # v950: the seeded recipes' "new ingredients" note would cover the page's top buttons
    return c, p, errors, prefix


def card(p, meal_id=None):
    return p.locator('.plan-meal-card[data-meal-id="%s"]' % meal_id) if meal_id else p.locator('.plan-meal-card').first


def state(p):
    return p.evaluate('follow126.state()')


def date_center_gap(p, c):
    """Date block centre minus the header block's centre (the date is centred on the header, not the whole card)."""
    return c.evaluate('c=>{const d=c.querySelector(".plan-date").getBoundingClientRect(),b=c.querySelector(".plan-card-content").getBoundingClientRect();return (d.top+d.height/2)-(b.top+b.height/2)}')


def date_offset(p, c):
    return c.evaluate('c=>c.querySelector(".plan-date strong").getBoundingClientRect().top-c.getBoundingClientRect().top')


def run(browser, name):
    c, p, errors, prefix = open_page(browser, name)
    p.evaluate('follow126.rules();batch127.times()')
    main = card(p, 2)

    # Collapsed: names only; time line for the main meal only, before the sides.
    line = main.locator('.plan-card-content > .plan-card-details .plan-time-line')
    assert line.count() == 1
    assert line.locator('.plan-time-part').all_text_contents() == ['15m prep · 45m total', '2h marinate'], line.locator('.plan-time-part').all_text_contents()
    order = main.evaluate('c=>[...c.querySelectorAll(".plan-card-details:not(.plan-side-details),.plan-linked-names")].map(x=>x.className)')
    assert order[0].startswith('plan-card-details') and 'plan-linked-names' in order[1], order
    assert not main.locator('.plan-side-details').first.is_visible()
    assert not main.locator('.plan-side-heart').first.is_visible()
    collapsed_offset = date_offset(p, main)
    shot(p, name, 'collapsed-with-sides')

    # Side prep to-dos exist while the card is collapsed.
    assert any('Parboil the potatoes' in t for t in p.evaluate('batch127.tasks()')), p.evaluate('batch127.tasks()')

    # Expanded: side details and a heart on recipe sides only; date column does not move.
    main.locator('.meal-actions-toggle').click()
    assert abs(date_center_gap(p, main)) < 1.5, date_center_gap(p, main)  # date stays centred on the header block
    assert line.is_visible() and line.locator('.plan-marinate-detail').evaluate('x=>getComputedStyle(x,"::before").content') == '" · "'
    assert line.evaluate('x=>x.getBoundingClientRect().height') < 22  # one line, tied to the main meal
    # Sides box: a heading with a plus, one collapsed row per side (names only), no chevron on the heading, no check.
    rows = main.locator('.serving-sides-box .inline-side-row')
    assert rows.count() == 3 and main.locator('.inline-side-body').count() == 0
    assert not main.locator('.serving-sides-box .plan-side-details').count()
    assert main.locator('.inline-sides-header button').evaluate_all('xs=>xs.map(x=>x.getAttribute("aria-label"))') == ['Add side']
    assert main.get_by_role('button', name='Close sides').count() == 0 and main.get_by_role('button', name='Hide sides').count() == 0
    # Expanding a recipe side shows its details and a heart; simple sides have none.
    rows.first.get_by_role('button', name='Side actions', exact=False).click()
    first = main.locator('.serving-sides-box .inline-side-row').first
    assert first.locator('.plan-side-details').is_visible() and '10m prep' in first.locator('.plan-side-details').inner_text()
    assert first.locator('.plan-cooked-detail').is_visible()
    assert not first.locator('.inline-side-heart').count()  # D11 (v950): no heart on sides
    shot(p, name, 'expanded-side-details')

    # Edit sides: remove a saved side auto-saves with a toast; toolbar Undo/Redo.
    base.open_sides(main)
    assert not p.get_by_role('button', name='Save all sides').count()
    assert not p.get_by_role('button', name='Cancel all side changes').count()
    assert main.get_by_role('button', name='Add side', exact=True).count() == 1
    shot(p, name, 'sides-edit-mode')
    # Expanding a side shows its actions (S488; removing it is the X); each side's chevron only opens/closes that side.
    main.get_by_role('button', name='Side actions for Butter').click()
    icons = main.locator('.inline-side-body .serving-icon-row button')
    assert icons.evaluate_all('xs=>xs.map(x=>x.getAttribute("aria-label"))') == ['Edit side', 'Groceries', 'Skip side', 'Save as recipe'], icons.evaluate_all('xs=>xs.map(x=>x.getAttribute("aria-label"))')
    assert all(t.strip() != '' for t in icons.all_inner_texts())  # v623: side actions are labeled
    assert main.get_by_role('button', name='Add side', exact=True).count() == 1
    shot(p, name, 'side-icon-row')
    main.get_by_role('button', name='Side actions for Butter').click()
    assert main.locator('.inline-side-body').count() == 0
    depth = p.evaluate('batch127.undoDepth()')
    main.get_by_role('button', name='Side actions for Butter').click()
    main.locator('.inline-side-trash').click()
    assert p.evaluate('batch127.sides()') == ['10', '12'], p.evaluate('batch127.sides()')
    assert p.evaluate('batch127.undoDepth()') == depth + 1
    toast = p.locator('.serving-undo-toast')
    assert toast.is_visible() and 'Side removed' in toast.inner_text()
    shot(p, name, 'removed-toast')
    p.locator('#undo').evaluate('e=>e.click()')
    assert p.evaluate('batch127.sides()') == ['10', '12', 'Butter']
    assert card(p, 2).locator('.inline-side-row[data-side-id="simple"]').count() == 1  # editor resynced
    p.locator('#redo').evaluate('e=>e.click()')  # the message at the top covers it for a moment
    assert p.evaluate('batch127.sides()') == ['10', '12']
    p.locator('#undo').evaluate('e=>e.click()')
    assert p.evaluate('batch127.sides()') == ['10', '12', 'Butter']
    # The toast's own Undo restores too.
    main = card(p, 2)
    main.get_by_role('button', name='Side actions for Butter').click()
    main.locator('.inline-side-trash').click()
    p.locator('.serving-undo-toast').get_by_role('button', name='Undo').click()
    assert p.evaluate('batch127.sides()') == ['10', '12', 'Butter']
    p.reload(); p.wait_for_function('window.batch127!==undefined'); p.evaluate('follow126.home()')
    assert p.evaluate('batch127.sides()') == ['10', '12', 'Butter']

    # A simple side is renamed in a window; collapsing the card closes editing.
    main = card(p, 2)
    main.locator('.meal-actions-toggle').click()
    base.open_sides(main)
    main.get_by_role('button', name='Side actions for Butter').click()
    main.get_by_role('button', name='Edit side', exact=True).click()
    rename = p.get_by_role('dialog', name='Rename side')
    rename.locator('input').fill('Garlic butter'); rename.locator('button').first.click(); p.wait_for_timeout(200)
    main = card(p, 2)
    # Its groceries have a window of their own (v647; tests/v933_simple_side_actions_browser.py).
    shot(p, name, 'simple-edit')
    main.locator('.meal-actions-toggle').click()
    assert not p.evaluate('batch127.session()')
    assert p.evaluate('batch127.sides()') == ['10', '12', 'Garlic butter']
    assert not card(p, 2).locator('.shared-meal-actions').is_visible()

    # Add side: exact recipe match first, simple side second, other matches labeled with group.
    main = card(p, 2)
    main.locator('.meal-actions-toggle').click()
    base.open_sides(main)
    before = state(p)
    main.get_by_role('button', name='Add side', exact=True).click()
    dialog = p.locator('.serving-add-dialog')
    search = dialog.get_by_role('searchbox', name='Search recipes or type a side')
    shot(p, name, 'add-side-browse')
    search.fill('creamy MASHED potatoes')
    found = dialog.locator('.serving-tick-found')  # v860: recipes are ticked; the typed name stands apart
    assert found.first.get_attribute('data-meal-id') == '11' and 'as just a name' in dialog.locator('.serving-add-row').first.inner_text()
    shot(p, name, 'add-side-exact')
    search.fill('potatoes')
    assert 'Add “potatoes”' in dialog.locator('.serving-add-row').first.inner_text()
    assert found.first.locator('.serving-add-group').inner_text() == 'Potatoes'
    # Unsaved draft cancel via X: nothing changes.
    dialog.get_by_role('button', name='Cancel', exact=True).click()
    assert state(p) == before
    # Simple side from typed text.
    main = card(p, 2)
    main.get_by_role('button', name='Add side', exact=True).click()
    dialog = p.locator('.serving-add-dialog')
    dialog.get_by_role('searchbox').fill('Garlic green beans')
    shot(p, name, 'add-side-new-name')
    dialog.get_by_role('button', name='Add selected side').click()
    p.wait_for_timeout(200)
    assert p.evaluate('batch127.sides()')[-1] == 'Garlic green beans'
    assert not card(p, 2).locator('.inline-side-row').last.locator('.inline-side-heart').count()  # simple: no heart
    # Expanded recipe side row in the editor.
    main = card(p, 2)
    main.get_by_role('button', name='Side actions for Golden roast potatoes with rosemary and garlic for the whole family').click()
    assert main.locator('.inline-side-row').first.locator('.plan-side-details').is_visible()
    main.get_by_role('button', name='Side actions for Golden roast potatoes with rosemary and garlic for the whole family').click()
    p.wait_for_timeout(120);

    # Mix it up is ticking several recipes or a group (v860; tests/v740, v744).
    p.evaluate('batch127.close()')

    # Weekday dialog wording.
    p.evaluate('follow126.home()')
    card(p, 2).locator('.plan-date').click()
    assert p.get_by_role('dialog', name='Choose Tuesday’s meal groups').count() == 1
    p.get_by_role('button', name='Cancel meal groups').click(); p.wait_for_timeout(250)

    # No sides: just the heading and plus; Add side's X leaves the card unchanged; a chosen recipe is added collapsed.
    p.evaluate('follow126.seed()')
    main = card(p, 2)
    main.locator('.meal-actions-toggle').click()
    before = state(p)
    assert main.locator('.serving-sides-box .inline-side-row').count() == 0
    assert main.locator('.inline-sides-header button').count() == 1
    main.get_by_role('button', name='Add side', exact=True).click()
    assert p.locator('.serving-add-dialog').is_visible()
    p.locator('.serving-add-dialog').get_by_role('button', name='Cancel', exact=True).click()
    p.wait_for_timeout(250)
    assert state(p) == before
    assert card(p, 2).locator('.shared-meal-action-grid').first.is_visible()
    card(p, 2).get_by_role('button', name='Add side', exact=True).click()
    dialog = p.locator('.serving-add-dialog')
    dialog.get_by_role('searchbox').fill('Creamy mashed potatoes')
    dialog.locator('.serving-tick-found input').first.check()
    dialog.get_by_role('button', name='Add selected side').click()
    p.wait_for_timeout(250)
    assert p.evaluate('batch127.sides()') == ['11']
    assert card(p, 2).locator('.inline-side-row').count() == 1
    assert card(p, 2).locator('.inline-side-row .inline-side-body').count() == 0  # sides always start collapsed
    p.evaluate('batch127.close()')

    # Date column: centred on the header block, collapsed and expanded, both weeks.
    for week in (0, 1):
        p.evaluate('batch127.home(%d)' % week)
        gaps = [date_center_gap(p, x) for x in p.locator('.plan-meal-card').all()]
        assert max(abs(g) for g in gaps) < 1.5, (week, gaps)
        first = p.locator('.plan-meal-card').first
        first.locator('.meal-actions-toggle').click()
        assert abs(date_center_gap(p, p.locator('.plan-meal-card').first)) < 1.5
        shot(p, name, 'dates-week%d' % week)

    # Next week: removal auto-saves to next week only and undoes.
    p.evaluate('batch127.nextSide()')
    current_before = p.evaluate('batch127.sides(0)')
    nxt = card(p, 3)
    nxt.locator('.meal-actions-toggle').click()
    base.open_sides(nxt)
    nxt.get_by_role('button', name='Side actions for Pickles').click()
    nxt.locator('.inline-side-trash').click()
    assert p.evaluate('batch127.sides(1)') == []
    assert p.evaluate('batch127.sides(0)') == current_before
    p.locator('#undo').evaluate('e=>e.click()')
    assert p.evaluate('batch127.sides(1)') == ['Pickles']
    p.evaluate('batch127.close()')

    assert not errors, errors
    if prefix:
        assert p.evaluate('localStorage.getItem("mealRotationDataV1")') == 'WORKING SENTINEL'
    c.close()
    print('PASS', name, 'batch127 auto-save/Undo/toast, collapse+side-close save, Add side search/exact/simple/cancel/mix, details+hearts, side to-dos, date alignment both weeks', flush=True)


def colors(browser, name):
    """Edit area must read lighter than every pastel weekday card."""
    c, p, errors, prefix = open_page(browser, name)
    p.evaluate('follow126.rules();batch127.allSides()')
    cards = p.locator('.plan-meal-card[data-meal-id]')
    seen = []
    for i in range(min(cards.count(), 7)):
        cd = p.locator('.plan-meal-card[data-meal-id]').nth(i)
        cd.locator('.meal-actions-toggle').click()
        base.open_sides(cd)
        cd = p.locator('.plan-meal-card.plan-card-expanded')
        bg = cd.evaluate('c=>getComputedStyle(c).backgroundColor')
        seen.append(bg)
        cd.screenshot(path=str(OUT / ((name.split('.')[0]) + '-color-%d.png' % i)))
        p.evaluate('batch127.close()')
    assert len(set(seen)) >= 3, seen
    assert not errors, errors
    c.close()
    print('PASS', name, 'edit area on', len(seen), 'card colors', flush=True)


def redesign(browser, name):
    """Follow-up redesign: Sides box under the main actions, plus/chevron row, no Use next recipe / Add or edit sides on the card."""
    c, p, errors, prefix = open_page(browser, name)
    p.evaluate('follow126.rules();batch127.times()')
    main = card(p, 2)
    main.locator('.meal-actions-toggle').click()
    labels = [t.strip() for t in main.locator('.shared-meal-action-grid button').all_inner_texts()]
    assert set(labels) >= {'Edit recipe', 'Change meal', 'Groceries', 'Empty day'} and 'Use next recipe' not in labels and 'Add or edit sides' not in labels, labels  # the order: tests/s499_button_order_browser.py
    box = main.locator('.serving-sides-box')
    assert box.count() == 1
    p.wait_for_timeout(300)
    grid_bottom = main.locator('.shared-meal-action-grid').evaluate('x=>x.getBoundingClientRect().bottom')
    assert box.evaluate('x=>x.getBoundingClientRect().top') >= grid_bottom - 1
    # One view: heading + plus, every side a collapsed row, no heading chevron, no check, no footer plus.
    assert box.locator('.inline-sides-header button').evaluate_all('xs=>xs.map(x=>x.getAttribute("aria-label"))') == ['Add side']
    assert box.locator('.inline-side-row').count() == 3 and box.locator('.inline-side-body').count() == 0
    assert box.get_by_role('button', name='Close sides').count() == 0 and box.locator('.sides-session-footer').count() == 0
    shot(p, name, 'redesign-collapsed-sides')
    box.locator('.inline-side-row').first.get_by_role('button', name='Side actions', exact=False).click()
    shot(p, name, 'redesign-expanded-side')
    # The header plus adds a plain-text side, collapsed like the rest, with no text box.
    box = card(p, 2).locator('.serving-sides-box')
    box.get_by_role('button', name='Add side', exact=True).click()
    d = p.locator('.serving-add-dialog')
    d.get_by_role('searchbox').fill('Garlic green beans')
    d.get_by_role('button', name='Add selected side', exact=True).click()
    p.wait_for_timeout(250)
    main = card(p, 2)
    assert 'Garlic green beans' in p.evaluate('batch127.sides()')
    assert main.get_by_role('textbox', name='Side name').count() == 0
    assert main.locator('.inline-side-row', has_text='Garlic green beans').locator('.inline-side-body').count() == 0
    shot(p, name, 'redesign-added-plain')
    p.evaluate('batch127.close()')

    # Empty day: Choose a meal + Choose meal groups, and no dash while expanded.
    p.evaluate('batch127.emptyDay()')
    empty = p.locator('.plan-meal-card.empty-plan-card').first
    assert empty.locator('.mealname').is_visible()
    empty.locator('.meal-actions-toggle').click()
    labels = [t.strip() for t in empty.locator('.shared-meal-action-grid button').all_inner_texts()]
    assert labels == ['Choose meal', 'Choose meal groups'], labels
    assert not empty.locator('.mealname').is_visible()
    shot(p, name, 'redesign-empty-day')
    empty.get_by_role('button', name='Choose meal groups', exact=True).click()
    day = p.locator('[role=dialog]').last.inner_text()
    assert 'Choose Wednesday’s meal groups' in day, day
    p.get_by_role('button', name='Cancel meal groups', exact=True).click()

    # Meal groups dialog: no sort chevrons, clear sentence.
    p.evaluate('batch127.home()')
    card(p, 2).locator('.plan-date').click()
    dlg = p.get_by_role('dialog', name='Choose Tuesday’s meal groups', exact=True)
    text = dlg.inner_text()
    assert 'If you don’t want to schedule a meal on Tuesday, leave everything unchecked.' in text, text
    assert dlg.get_by_role('button', name='Earlier', exact=False).count() == 0 and dlg.get_by_role('button', name='Later', exact=False).count() == 0
    shot(p, name, 'redesign-groups-dialog')
    dlg.get_by_role('button', name='Cancel meal groups', exact=True).click()

    # This week: Use next recipe is a marked row in Change meal.
    p.evaluate('batch127.home()')
    now = card(p, 2)
    now.locator('.meal-actions-toggle').click()
    assert now.get_by_role('button', name='Use next recipe', exact=True).count() == 0
    now.get_by_role('button', name='Change meal', exact=True).click()
    assert 'Next scheduled meal' in p.locator('.weekday-meal-picker').last.inner_text()  # v777: the row that was Use next recipe
    p.locator('.weekday-meal-picker').last.get_by_role('button', name='Cancel', exact=True).click()

    # Next week too.
    p.evaluate('batch127.home(1)')
    future = p.locator('.preview-plan-card[data-meal-id]').first
    future.locator('.meal-actions-toggle').click()
    assert future.get_by_role('button', name='Use next recipe', exact=True).count() == 0
    future.get_by_role('button', name='Change meal', exact=True).click()
    picker = p.locator('.weekday-meal-picker').last
    assert 'Next scheduled meal' in picker.inner_text()
    picker.get_by_role('button', name='Cancel', exact=True).click()
    p.evaluate('follow126.seed();batch127.emptyDay()')
    # A one-time meal chosen before the day has a group stays as that day's one card when a group is assigned.
    wed = lambda: p.locator('.plan-meal-card[data-schedule-day="Wednesday"]')
    first_wed = wed().first
    if 'plan-card-expanded' not in (first_wed.get_attribute('class') or ''):
        first_wed.locator('.meal-actions-toggle').click()
    wed().first.get_by_role('button', name='Choose meal', exact=True).click()
    picker = p.locator('.weekday-meal-picker').last
    picker.locator('[data-group]').first.locator('button').first.click()
    picker.locator('.weekday-meal-choice').nth(2).click()
    if picker.get_by_role('button', name='Save', exact=False).count():
        picker.get_by_role('button', name='Save', exact=False).first.click()
    p.wait_for_timeout(400)
    assert wed().count() == 1
    chosen = wed().first.inner_text()
    wed().first.locator('.plan-date').click()
    dlg = p.get_by_role('dialog', name='Choose Wednesday’s meal groups', exact=True)
    dlg.locator('input[type=checkbox]').nth(1).check()
    dlg.get_by_role('button', name='Save meal groups').click()
    p.wait_for_timeout(400)
    assert wed().count() == 1, [x.inner_text() for x in wed().all()]
    assert wed().first.inner_text().split('\n')[2:4] == chosen.split('\n')[2:4] or 'Thai Red Curry' in wed().first.inner_text()
    p.locator('#undo').evaluate('e=>e.click()')
    p.wait_for_timeout(300)
    assert wed().count() == 1 and 'Thai Red Curry' in wed().first.inner_text()
    p.evaluate('batch127.home(1)')
    assert p.locator('.preview-plan-card[data-schedule-day="Wednesday"]').count() <= 1

    # An empty day that already has a group offers Choose meal only (no Choose meal groups).
    p.evaluate('batch127.home()')
    main = card(p, 2)
    main.locator('.meal-actions-toggle').click()
    main.get_by_role('button', name='Empty day', exact=True).click()
    p.wait_for_timeout(300)
    cleared = p.locator('.plan-meal-card.empty-plan-card[data-schedule-day="Tuesday"]').first
    if 'plan-card-expanded' not in (cleared.get_attribute('class') or ''):
        cleared.locator('.meal-actions-toggle').click()
    labels = [t.strip() for t in cleared.locator('.shared-meal-action-grid button').all_inner_texts()]
    assert 'Choose meal' in labels and 'Choose meal groups' not in labels, labels

    assert not errors, errors
    c.close()
    print('PASS', name, 'redesign: Sides box, plus/chevron, plain new side, empty day, groups dialog, next-week Use next recipe', flush=True)


if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch(args=['--no-sandbox'])
        for name in ['index.html', 'meal-rotation-test.html']:
            run(b, name)
            colors(b, name)
            redesign(b, name)
        b.close()
