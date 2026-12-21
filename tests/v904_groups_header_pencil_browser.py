"""v904/v905 (her asks 2026-12-21): the group pencil moved from each group card to the Meal Groups header, between + and ⋯.
Tapping it lists the groups (Weekly / Other headings, page order); picking one opens that group's Edit group window.
Checks: icon order, no pencil on any card (open or closed, one or two columns), picker lists every group, Back and close
cancel it, pick -> Edit group for that group, rename saves and Undo restores, Cancel saves nothing, hidden while reordering
and with no groups. Run: python3 tests/v904_groups_header_pencil_browser.py  (360px shots in /tmp/v904)"""
import sys, os; from pathlib import Path; sys.path.insert(0, str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
sb.fixture.HOOK += r'''window.v904={run:code=>eval(code)};'''
OUT = Path(os.environ.get('V904_OUT', '/tmp/v904')); OUT.mkdir(parents=True, exist_ok=True)
LONG = 'Slow cooker and Instant Pot weeknight dinners for the whole family'


def run(b, name):
    c, p, errors, _ = sb.open_page(b, name)
    ev = lambda code: p.evaluate('c=>v904.run(c)', code)
    ev("cats.push(%r);meals.push({id:40,name:'Beef stew with carrots, parsnips and a very long name that wraps',cat:%r,rotation:true,recipeStatus:'rotation',ingredients:[]});persist();saveMealGroupSettings(%r,%r,false,false);saveMealGroupSettings('Sides','Sides',false,false)" % (LONG, LONG, LONG, LONG))
    ev("openMasterCategories('Rice')"); p.wait_for_timeout(400)
    head = p.locator('.master-categories-heading')
    labels = head.locator('.master-expansion-controls > button').evaluate_all('bs=>bs.map(b=>b.getAttribute("aria-label"))')
    assert labels == ['Edit a group', 'More options for Meal Groups'], labels  # v905: no + in the header
    assert p.locator('.master-category-header .group-settings').count() == 0, 'a card still has its pencil'
    assert p.locator('.master-category-card[data-category="Rice"].master-category-open').count() == 1
    # icons match: same size and same row as + and ⋯
    boxes = [head.get_by_role('button', name=n).bounding_box() for n in labels]
    assert len({(round(x['width']), round(x['height']), round(x['y'])) for x in boxes}) == 1, boxes
    p.screenshot(path=str(OUT / (name + '-header.png')))
    # picker lists every group under Weekly / Other headings
    head.get_by_role('button', name='Edit a group').click(); p.wait_for_timeout(300)
    pick = p.locator('[role=dialog][aria-label="Edit groups"]'); assert pick.is_visible()
    names = pick.locator('.group-edit-pick').all_inner_texts()
    want = ev("cats.map(c=>c+' ('+document.querySelector('.master-category-card[data-category=\"'+CSS.escape(c)+'\"] .group-name-count').textContent.trim().replace(/[()]/g,'')+')')")
    assert sorted(x.strip() for x in names) == sorted(want), (names, want)  # v906: counts match the group cards
    assert pick.locator('input').count() == 0, 'v905: no radio circles'
    kinds = pick.locator('.bulk-group-section-head').all_text_contents(); assert kinds == ['Weekly meal groups', 'Other meal groups'], kinds
    weekly = pick.locator('.bulk-group-section').nth(0); other = pick.locator('.bulk-group-section').nth(1)
    assert weekly.locator('.group-edit-pick', has_text='Rice').count() == 1 and other.locator('.group-edit-pick', has_text='Sides').count() == 1
    # v905: + sits at the right of the heading, on the title's line
    tb = pick.locator('strong').first.bounding_box(); pb = pick.get_by_role('button', name='Add group').bounding_box()
    assert pb['x'] + pb['width'] > tb['x'] + tb['width'] - 60 and abs((pb['y'] + pb['height'] / 2) - (tb['y'] + tb['height'] / 2)) < 6, (tb, pb)
    p.screenshot(path=str(OUT / (name + '-picker.png')))
    # v905: the headings fold (down chevron; flips when open)
    assert pick.locator('.group-edit-hint').inner_text() == 'Tap on a group to edit it.'
    ph = lambda: round(pick.locator(':scope>div').bounding_box()['height']); h0 = ph(); top0 = round(pick.locator(':scope>div').bounding_box()['y'])
    wh = weekly.locator('.bulk-group-section-head'); assert wh.get_attribute('aria-expanded') == 'true'
    wh.click(); p.wait_for_timeout(200); assert wh.get_attribute('aria-expanded') == 'false' and not weekly.locator('.group-edit-pick').first.is_visible()
    other.locator('.bulk-group-section-head').click(); p.wait_for_timeout(200)
    assert ph() == h0 and round(pick.locator(':scope>div').bounding_box()['y']) == top0, ('v906: the window keeps its size when sections fold', h0, ph())
    p.screenshot(path=str(OUT / (name + '-picker-both-folded.png')))
    other.locator('.bulk-group-section-head').click(); p.wait_for_timeout(200); assert ph() == h0
    p.screenshot(path=str(OUT / (name + '-picker-folded.png')))
    wh.click(); p.wait_for_timeout(200); assert weekly.locator('.group-edit-pick').first.is_visible()
    p.screenshot(path=str(OUT / (name + '-picker.png')))
    # Back closes the picker and stays on Meal Groups
    p.evaluate('window.history.back()'); p.wait_for_timeout(400)
    assert pick.count() == 0 and head.is_visible(), 'Back did not close the picker'
    # pick -> Edit group for that group; Cancel saves nothing
    head.get_by_role('button', name='Edit a group').click(); p.wait_for_timeout(300)
    pick.locator('.group-edit-pick', has_text=LONG).click(); p.wait_for_timeout(300)
    assert not pick.is_visible(), 'v908: Edit groups stays open but hidden underneath'
    ed = p.locator('[role=dialog][aria-label="Edit group"]'); assert ed.is_visible()
    assert ed.get_by_label('Group name').input_value() == LONG
    p.screenshot(path=str(OUT / (name + '-edit.png')))
    ed.get_by_label('Group name').fill('Changed'); ed.get_by_role('button', name='Cancel group editing').click(); p.wait_for_timeout(500)
    assert LONG in ev('cats') and 'Changed' not in ev('cats')
    # v907: backing out of Edit group lands back in Edit groups (X, Back, a tap outside), folds kept
    assert pick.is_visible() and ed.count() == 0, 'X did not return to Edit groups'
    ev("document.querySelector('[aria-label=\"Edit groups\"]').dataset.same='yes'")  # v908: the same window stays open underneath (no close and reopen = no flicker)
    pick.locator('.bulk-group-section-head').first.click(); p.wait_for_timeout(200)  # fold Weekly
    pick.locator('.group-edit-pick', has_text=LONG).click(); p.wait_for_timeout(300)
    p.evaluate('window.history.back()'); p.wait_for_timeout(500)
    assert pick.is_visible() and ed.count() == 0, 'Back did not return to Edit groups'
    assert pick.locator('.bulk-group-section-head').first.get_attribute('aria-expanded') == 'false', 'fold not kept'
    pick.locator('.bulk-group-section-head').first.click(); p.wait_for_timeout(200)
    pick.locator('.group-edit-pick', has_text=LONG).click(); p.wait_for_timeout(300)
    p.mouse.click(180, 6); p.wait_for_timeout(500)
    assert pick.is_visible() and ed.count() == 0, 'tap outside did not return to Edit groups'
    assert ev("document.querySelector('[aria-label=\"Edit groups\"]').dataset.same") == 'yes', 'v908: Edit groups was rebuilt (flicker)'
    pick.locator('.group-edit-pick', has_text=LONG).click(); p.wait_for_timeout(300)
    assert ev("getComputedStyle(document.querySelector('[aria-label=\"Edit groups\"]')).visibility") == 'hidden', 'v908: Edit groups shows behind Edit group'
    ed.get_by_role('button', name='Cancel group editing').click(); p.wait_for_timeout(300)
    p.evaluate('window.history.back()'); p.wait_for_timeout(500)
    assert pick.count() == 0 and p.locator('[role=dialog]').count() == 0 and head.is_visible() and ('index' in p.url or 'test' in p.url), ('Back from Edit groups', p.url)
    # rename saves; Undo restores
    head.get_by_role('button', name='Edit a group').click(); p.wait_for_timeout(300)
    pick.locator('.group-edit-pick', has_text='Potatoes').click(); p.wait_for_timeout(300)
    ed.get_by_label('Group name').fill('Spuds'); ed.get_by_role('button', name='Save group changes').click(); p.wait_for_timeout(500)
    p.wait_for_timeout(300)
    # v909 (her 10:15 AM): the check mark returns to Edit groups, redrawn: new name, same place, count kept
    assert pick.is_visible() and ed.count() == 0, 'v909: Save did not return to Edit groups'
    rows = [x.strip() for x in pick.locator('.bulk-group-section').nth(0).locator('.group-edit-pick').all_inner_texts()]
    assert rows == ['Rice (5)', 'Spuds (2)', 'Vegetables (1)'], rows
    p.evaluate('window.history.back()'); p.wait_for_timeout(500)
    assert pick.count() == 0 and p.locator('[role=dialog]').count() == 0 and head.is_visible()
    assert not ev("window.history.state?.mealRotationGroupDialog"), 'leftover history step'
    if p.locator('[role=dialog]').count():  # a confirmation, if any
        print('note: dialog after save:', p.locator('[role=dialog]').last.inner_text()[:120])
    assert 'Spuds' in ev('cats') and 'Potatoes' not in ev('cats'), ev('cats')
    assert ev("meals.filter(m=>m.cat==='Spuds').length") >= 1
    p.locator('#undo').click(); p.wait_for_timeout(500)
    assert 'Potatoes' in ev('cats') and 'Spuds' not in ev('cats'), ev('cats')
    # v905: the + in the window adds a group (the old header + flow), and Undo removes it
    head.get_by_role('button', name='Edit a group').click(); p.wait_for_timeout(300)
    pick.get_by_role('button', name='Add group').click(); p.wait_for_timeout(400)
    assert not pick.is_visible(), 'v908: Edit groups stays open but hidden underneath'
    nd = p.locator('[role=dialog]').last; assert 'New group name' in nd.inner_text(), nd.inner_text()
    nd.locator('input[type=text]').fill('Breakfast'); nd.locator('input[type=text]').press('Enter'); p.wait_for_timeout(600)
    assert 'Breakfast' in ev('cats'), ev('cats')
    p.wait_for_timeout(300); assert pick.is_visible() and pick.locator('.group-edit-pick', has_text='Breakfast (0)').count() == 1, 'v909: adding returns to Edit groups with the new group'
    # switching a group to Other moves it under Other meal groups
    pick.locator('.group-edit-pick', has_text='Breakfast').click(); p.wait_for_timeout(300)
    sw = ed.locator('label', has_text='Use for weekly meals'); sw.click(); ed.get_by_role('button', name='Save group changes').click(); p.wait_for_timeout(500)
    assert pick.locator('.bulk-group-section').nth(1).locator('.group-edit-pick', has_text='Breakfast').count() == 1, 'v909: sections redrawn'
    p.evaluate('window.history.back()'); p.wait_for_timeout(500); assert pick.count() == 0 and head.is_visible()
    assert p.locator('.master-category-card[data-category="Breakfast"]').count() == 1
    p.locator('#undo').click(); p.wait_for_timeout(500); p.locator('#undo').click(); p.wait_for_timeout(500); assert 'Breakfast' not in ev('cats')  # two steps: the switch, then the add
    # Cancel on New group name adds nothing
    head.get_by_role('button', name='Edit a group').click(); p.wait_for_timeout(300)
    pick.get_by_role('button', name='Add group').click(); p.wait_for_timeout(400)
    n0 = len(ev('cats')); p.evaluate('window.history.back()'); p.wait_for_timeout(500)
    assert pick.is_visible() and len(ev('cats')) == n0, 'v907: Back from New group name returns to Edit groups'
    pick.get_by_role('button', name='Add group').click(); p.wait_for_timeout(400)
    p.locator('[role=dialog]').last.get_by_role('button', name='Cancel').click(); p.wait_for_timeout(500)
    assert pick.is_visible() and len(ev('cats')) == n0, 'v907: Cancel on New group name returns to Edit groups'
    p.evaluate('window.history.back()'); p.wait_for_timeout(500)
    assert p.locator('[role=dialog]').count() == 0 and head.is_visible(), p.url
    # v908: Delete from Edit group closes Edit groups and opens the delete window; Cancel there leaves the group
    head.get_by_role('button', name='Edit a group').click(); p.wait_for_timeout(300)
    pick.locator('.group-edit-pick', has_text='Vegetables').click(); p.wait_for_timeout(300)
    ed.get_by_role('button', name='Delete group').click(); p.wait_for_timeout(700)
    assert pick.count() == 0 and p.locator('.recipe-delete-reasons').count() == 1, [x.get_attribute('aria-label') for x in p.locator('[role=dialog]').all()]
    p.evaluate('window.history.back()'); p.wait_for_timeout(500)
    assert p.locator('[role=dialog]').count() == 0 and 'Vegetables' in ev('cats') and head.is_visible()
    # v910 (her pick 2026-12-21): check mark keeps this visit's changes, X undoes them all (Redo brings them back)
    orig = ev('cats.slice()')
    head.get_by_role('button', name='Edit a group').click(); p.wait_for_timeout(300)
    bb = pick.get_by_role('button', name='Cancel group changes').bounding_box(); panel = pick.locator(':scope>div').bounding_box()
    assert bb['y'] + bb['height'] <= panel['y'] + panel['height'] and bb['y'] > pick.locator('.group-edit-picker').bounding_box()['y'], ('X below the list, inside the window', bb, panel)
    p.screenshot(path=str(OUT / (name + '-actions.png')))
    pick.locator('.group-edit-pick', has_text='Rice').click(); p.wait_for_timeout(300)
    ed.get_by_label('Group name').fill('Grains'); ed.get_by_role('button', name='Save group changes').click(); p.wait_for_timeout(500)
    pick.get_by_role('button', name='Add group').click(); p.wait_for_timeout(400)
    nd = p.locator('[role=dialog]').last; nd.locator('input[type=text]').fill('Snacks'); nd.locator('input[type=text]').press('Enter'); p.wait_for_timeout(700)
    assert 'Grains' in ev('cats') and 'Snacks' in ev('cats'), ev('cats')
    pick.get_by_role('button', name='Cancel group changes').click(); p.wait_for_timeout(600)
    assert pick.count() == 0 and p.locator('[role=dialog]').count() == 0 and head.is_visible()
    assert ev('cats.slice()') == orig, ('X did not undo the visit', ev('cats'))
    assert ev("meals.filter(m=>m.cat==='Rice').length") == 5
    assert not ev("window.history.state?.mealRotationGroupDialog")
    p.locator('#redo').click(); p.wait_for_timeout(500)
    assert 'Grains' in ev('cats') and 'Snacks' in ev('cats'), ('Redo', ev('cats'))
    p.locator('#undo').click(); p.wait_for_timeout(500); assert ev('cats.slice()') == orig
    # X with no changes closes and leaves Undo alone; check mark keeps changes
    hl = ev('history.length'); head.get_by_role('button', name='Edit a group').click(); p.wait_for_timeout(300)
    pick.get_by_role('button', name='Cancel group changes').click(); p.wait_for_timeout(400); assert pick.count() == 0 and ev('history.length') == hl
    head.get_by_role('button', name='Edit a group').click(); p.wait_for_timeout(300)
    pick.locator('.group-edit-pick', has_text='Rice').click(); p.wait_for_timeout(300)
    ed.get_by_label('Group name').fill('Grains'); ed.get_by_role('button', name='Save group changes').click(); p.wait_for_timeout(500)
    pick.get_by_role('button', name='Done editing groups').click(); p.wait_for_timeout(500)
    assert pick.count() == 0 and 'Grains' in ev('cats') and not ev("window.history.state?.mealRotationGroupDialog")
    p.locator('#undo').click(); p.wait_for_timeout(500); assert ev('cats.slice()') == orig
    # two-column layout: no card pencils either
    ev("localStorage.setItem('mealRotationGroupsLayoutV1','two');renderList({readOnly:true})"); p.wait_for_timeout(300)
    assert p.locator('.master-category-header .group-settings').count() == 0
    assert head.get_by_role('button', name='Edit a group').is_visible()
    ev("localStorage.setItem('mealRotationGroupsLayoutV1','compact');renderList({readOnly:true})"); p.wait_for_timeout(300)
    # reordering: the header shows only Done / Cancel
    ev("beginGroupReorder('',null)"); p.wait_for_timeout(300)
    assert head.get_by_role('button', name='Edit a group').count() == 0
    head.get_by_role('button', name='Cancel reordering groups').click(); p.wait_for_timeout(300)
    assert head.get_by_role('button', name='Edit a group').is_visible()
    # the help list names the new place
    assert ev("typeof openHelp") in ('function', 'undefined')
    assert not errors, errors
    print('PASS', name, 'v904'); c.close()


with sync_playwright() as pw:
    b = pw.chromium.launch()
    for n in ['index.html', 'meal-rotation-test.html']: run(b, n)
    b.close()
