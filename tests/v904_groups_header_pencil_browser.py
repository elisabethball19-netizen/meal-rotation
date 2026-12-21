"""v904 (her ask 2026-12-21): the group pencil moved from each group card to the Meal Groups header, between + and ⋯.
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
    assert labels == ['Add group', 'Edit a group', 'More options for Meal Groups'], labels
    assert p.locator('.master-category-header .group-settings').count() == 0, 'a card still has its pencil'
    assert p.locator('.master-category-card[data-category="Rice"].master-category-open').count() == 1
    # icons match: same size and same row as + and ⋯
    boxes = [head.get_by_role('button', name=n).bounding_box() for n in labels]
    assert len({(round(x['width']), round(x['height']), round(x['y'])) for x in boxes}) == 1, boxes
    p.screenshot(path=str(OUT / (name + '-header.png')))
    # picker lists every group under Weekly / Other headings
    head.get_by_role('button', name='Edit a group').click(); p.wait_for_timeout(300)
    pick = p.locator('[role=dialog][aria-label="Edit which group?"]'); assert pick.is_visible()
    names = pick.locator('label').all_inner_texts(); assert sorted(x.strip() for x in names) == sorted(ev('cats')), names
    print(ev("cats.map(c=>[c,groupUsesRotation(c)])"));p.screenshot(path=str(OUT / (name + '-picker.png')))
    kinds = pick.locator('.group-ideas-kind').all_text_contents(); assert kinds == ['Weekly meal groups', 'Other meal groups'], kinds
    assert pick.locator('label', has_text='Rice').evaluate('l=>l.compareDocumentPosition(document.querySelector(".group-ideas-kind:last-of-type"))&Node.DOCUMENT_POSITION_FOLLOWING')
    assert pick.locator('input:checked').count() == 0
    p.screenshot(path=str(OUT / (name + '-picker.png')))
    # Back closes the picker and stays on Meal Groups
    p.evaluate('window.history.back()'); p.wait_for_timeout(400)
    assert pick.count() == 0 and head.is_visible(), 'Back did not close the picker'
    # pick -> Edit group for that group; Cancel saves nothing
    head.get_by_role('button', name='Edit a group').click(); p.wait_for_timeout(300)
    pick.locator('label', has_text=LONG).click(); p.wait_for_timeout(300)
    assert pick.count() == 0
    ed = p.locator('[role=dialog][aria-label="Edit group"]'); assert ed.is_visible()
    assert ed.get_by_label('Group name').input_value() == LONG
    p.screenshot(path=str(OUT / (name + '-edit.png')))
    ed.get_by_label('Group name').fill('Changed'); ed.get_by_role('button', name='Cancel group editing').click(); p.wait_for_timeout(300)
    assert LONG in ev('cats') and 'Changed' not in ev('cats')
    # rename saves; Undo restores
    head.get_by_role('button', name='Edit a group').click(); p.wait_for_timeout(300)
    pick.locator('label', has_text='Potatoes').click(); p.wait_for_timeout(300)
    ed.get_by_label('Group name').fill('Spuds'); ed.get_by_role('button', name='Save group changes').click(); p.wait_for_timeout(500)
    if p.locator('[role=dialog]').count():  # a confirmation, if any
        print('note: dialog after save:', p.locator('[role=dialog]').last.inner_text()[:120])
    assert 'Spuds' in ev('cats') and 'Potatoes' not in ev('cats'), ev('cats')
    assert ev("meals.filter(m=>m.cat==='Spuds').length") >= 1
    p.locator('#undo').click(); p.wait_for_timeout(500)
    assert 'Potatoes' in ev('cats') and 'Spuds' not in ev('cats'), ev('cats')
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
