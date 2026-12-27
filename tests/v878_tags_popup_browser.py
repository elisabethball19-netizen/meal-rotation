"""v878: Edit recipe (full page) shows Meal Groups again for existing recipes (status stays on the Meal Groups page), and
S221: Tags has a + on its heading (same as To-dos) that opens an 'Add tags' pop-up: existing tags are suggested as you type,
a new one can be added, it stays open for several, the check keeps them, X and Back drop them. Only the chips stay on the page.
Both app files, 360px. Run: python3 tests/v878_tags_popup_browser.py"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb

sb.fixture.HOOK += r'''window.h878={
 seed:()=>{const list=meals.filter(m=>m.cat&&!m.leftoversCard);list[1].labels=['Chicken','Quick'];list[2].labels=['Weeknight','Chinese'];persist();return String(list[0].id)},
 open:id=>{openEditor(Number(id));return true},
 labels:id=>{const m=meals.find(x=>String(x.id)===String(id));return m.labels||[]},
 cat:id=>meals.find(x=>String(x.id)===String(id)).cat,
 rot:id=>!!meals.find(x=>String(x.id)===String(id)).rotation,
 nonRotation:()=>{let m=meals.find(x=>x.cat&&!groupUsesRotation(x.cat)&&!x.leftoversCard&&!x.spiceMix);if(!m){const g=createMealGroup('Drinks');saveMealGroupSettings(g,g,false,false);m={name:'Lemonade',cat:g,rotation:false,groceryDefaultAll:true,prep:'',cook:'',total:'',url:'',ingredients:[],id:id++};meals.push(m);persist()}return groupUsesRotation(m.cat)?null:String(m.id)},
 editing:()=>editId===null?null:String(editId)
};'''


def run(b, name):
    c, p, errors, _ = sb.open_page(b, name)
    ev = p.evaluate; short = name.split('.')[0]
    p.add_style_tag(content='#aiToast{display:none!important}')
    rid = ev('h878.seed()'); ev('h878.open(%s)' % rid); p.wait_for_timeout(600)
    # Meal Groups is back (with its group), the status is not
    head = p.locator('.meal-group-editor-heading'); assert head.is_visible()
    assert p.locator('.meal-group-assigned-list').first.text_content() == ev('h878.cat(%s)' % rid)
    rows = p.locator('.meal-group-row'); assert rows.count() == 1 and rows.first.is_visible() and rows.first.text_content() == ev('h878.cat(%s)' % rid), 'v880: groups listed as rows'
    assert not p.locator('.meal-group-assigned-list').first.is_visible()
    rb, hb = rows.first.bounding_box(), head.bounding_box(); assert abs(rb['x'] - 30) <= 1 and abs(rb['height'] - 27) <= 2 and rb['y'] >= hb['y'] + hb['height'] - 4, (rb, hb)
    # v880: In rotation / Paused show under Meal Groups for an existing recipe; a change saves; Undo; muted for a group without a rotation
    st = p.locator('#recipeStatus'); assert st.is_visible() and not ev("document.getElementById('recipeStatus').classList.contains('is-muted')"), ev('h878.cat(%s)' % rid)
    assert ev("document.getElementById('categoryRows').nextElementSibling===document.getElementById('recipeStatus')")
    ev('window.scrollTo(0,document.documentElement.scrollHeight)'); p.wait_for_timeout(200); p.screenshot(path='/tmp/v880-%s-status.png' % short)
    was = ev('h878.rot(%s)' % rid); other = 'Paused' if was else 'In rotation'
    st.get_by_label(other).check(); p.locator('#save').tap(); p.wait_for_timeout(900)
    for b in p.get_by_role('button', name='Yes').all() + p.locator('.recipe-bulk-dialog button[aria-label^=Save]').all():
        if b.is_visible(): b.tap(); p.wait_for_timeout(600)
    assert ev('h878.rot(%s)' % rid) == (not was) and ev('h878.editing()') is None, 'status change saved'
    p.locator('#undo').tap(); p.wait_for_timeout(600); assert ev('h878.rot(%s)' % rid) == was, 'Undo'
    nid = ev('h878.nonRotation()')
    if nid:
        ev('h878.open(%s)' % nid); p.wait_for_timeout(600)
        assert st.is_visible() and ev("document.getElementById('recipeStatus').classList.contains('is-muted')") and st.locator('input[type=radio]').first.is_disabled(), 'muted'
        assert abs(float(ev("getComputedStyle(document.getElementById('recipeStatus')).opacity")) - .45) < .01
        ev('window.scrollTo(0,document.documentElement.scrollHeight)'); p.wait_for_timeout(200); p.screenshot(path='/tmp/v880-%s-muted.png' % short)
        before = ev('h878.rot(%s)' % nid); p.locator('#cancel').tap(); p.wait_for_timeout(400); assert ev('h878.rot(%s)' % nid) == before
        # v880: tapping a group row opens the picker; picking only a group without a rotation mutes the status at once; Cancel keeps the saved group
        ncat = ev('h878.cat(%s)' % nid); ev('h878.open(%s)' % rid); p.wait_for_timeout(600); assert not ev("document.getElementById('recipeStatus').classList.contains('is-muted')")
        p.locator('.meal-group-row').first.tap(); p.wait_for_timeout(500)
        pick = lambda name: ev('''n=>{const l=[...document.querySelectorAll('.meal-group-picker-options label')].find(l=>l.textContent.trim()===n);l.querySelector('input').click();return true}''', name)
        assert pick(ev('h878.cat(%s)' % rid)) and pick(ncat); p.get_by_label('Apply selected groups').tap(); p.wait_for_timeout(500)
        assert p.locator('.meal-group-row').all_text_contents() == [ncat], p.locator('.meal-group-row').all_text_contents()
        assert ev("document.getElementById('recipeStatus').classList.contains('is-muted')") and st.locator('input[type=radio]').first.is_disabled(), 'muted after picking'
        cat0 = ev('h878.cat(%s)' % rid); p.locator('#cancel').tap(); p.wait_for_timeout(400)
        for b in p.get_by_role('button', name='Discard').all() + p.get_by_role('button', name='Yes').all():
            if b.is_visible(): b.tap(); p.wait_for_timeout(400)
        assert ev('h878.cat(%s)' % rid) == cat0 and ev('h878.editing()') is None
    else:
        print('  (no group without a rotation in this fixture; muting checked on the clipped recipe test)')
    ev('h878.open(%s)' % rid); p.wait_for_timeout(600)
    # Tags: a + on the heading, no add box on the page, + lined up with the others
    plus = p.locator('.tags-header-add'); assert plus.is_visible() and not p.locator('#recipeTagInput').is_visible()
    rights = ev('''()=>['#recipeMakeAhead .todo-header-add svg','.meal-group-picker-button svg','.tags-header-add svg','#recipeNotes'].map(q=>Math.round(document.querySelector(q).getBoundingClientRect().right))''')
    assert len(set(rights)) == 1, rights
    hs = ev('''()=>['#recipeMakeAhead>summary','.meal-group-editor-heading','details[data-editor-section=tags]>summary'].map(q=>Math.round(document.querySelector(q).getBoundingClientRect().height))''')
    assert hs == [34, 34, 34], hs  # S347: 16px above a heading, 6px under it
    ev("document.querySelector('details[data-editor-section=tags]').scrollIntoView({block:'end'})"); p.wait_for_timeout(200)
    p.screenshot(path='/tmp/v878-%s-page.png' % short)
    dlg = p.get_by_role('dialog', name='Add tags')
    # 1. type, pick a suggestion, add a new one, then X: nothing changes
    plus.tap(); p.wait_for_timeout(300); assert dlg.is_visible()
    field = dlg.get_by_label('Type a tag'); assert ev('document.activeElement.className').find('recipe-tag-dialog-field') >= 0
    sugg = lambda: dlg.locator('.recipe-tag-suggestion').all_text_contents()
    assert set(sugg()) == {'+ Chicken', '+ Quick', '+ Weeknight', '+ Chinese'}, sugg()
    field.fill('chi'); p.wait_for_timeout(100)
    assert sugg() == ['+ Add “chi”', '+ Chicken', '+ Chinese'], sugg()
    # tapping a suggestion does not take focus from the box (the phone keyboard stays up)
    assert ev('''()=>{const b=[...document.querySelectorAll('.recipe-tag-suggestion')].find(x=>x.textContent==='+ Chicken'),e=new PointerEvent('pointerdown',{bubbles:true,cancelable:true});b.dispatchEvent(e);return e.defaultPrevented}''')
    dlg.get_by_role('button', name='Add tag Chicken').tap()
    assert field.input_value() == '' and dlg.locator('.recipe-tag-dialog-chips .recipe-tag-chip').count() == 1
    field.fill('Spicy'); field.press('Enter')
    assert [t.replace('×', '') for t in dlg.locator('.recipe-tag-dialog-chips .recipe-tag-chip').all_text_contents()] == ['Chicken', 'Spicy']
    assert '+ Chicken' not in sugg()
    box = dlg.locator('.recipe-tag-dialog-field').bounding_box(); assert box['x'] >= 0 and box['x'] + box['width'] <= 360
    p.screenshot(path='/tmp/v878-%s-popup.png' % short)
    dlg.get_by_role('button', name='Cancel tags').tap(); p.wait_for_timeout(300)
    assert dlg.count() == 0 and p.locator('#editorTagsSection .recipe-tag-chip').count() == 0, 'X drops them'
    # 2. Back closes only the pop-up
    plus.tap(); p.wait_for_timeout(300); dlg.get_by_role('button', name='Add tag Quick').tap()
    p.go_back(); p.wait_for_timeout(500)
    assert dlg.count() == 0 and ev('h878.editing()') == rid and p.locator('#editorTagsSection .recipe-tag-chip').count() == 0, 'Back'
    # 3. check keeps them (typed text still in the box counts too); remove one chip on the page; save; Undo
    plus.tap(); p.wait_for_timeout(300)
    dlg.get_by_role('button', name='Add tag Chicken').tap(); field.fill('Spicy')
    dlg.get_by_role('button', name='Save tags').tap(); p.wait_for_timeout(300)
    chips = [t.replace('×', '') for t in p.locator('#editorTagsSection .recipe-tag-chip').all_text_contents()]
    assert chips == ['Chicken', 'Spicy'], chips
    ev('window.scrollTo(0,document.documentElement.scrollHeight)'); p.wait_for_timeout(200); p.screenshot(path='/tmp/v878-%s-chips.png' % short)
    p.get_by_role('button', name='Remove tag Spicy').tap()
    plus.tap(); p.wait_for_timeout(300); dlg.get_by_role('button', name='Add tag Weeknight').tap(); dlg.get_by_role('button', name='Save tags').tap(); p.wait_for_timeout(300)
    assert ev('h878.labels(%s)' % rid) == [], 'nothing saved before the recipe check'
    p.locator('#save').tap(); p.wait_for_timeout(900)
    assert ev('h878.labels(%s)' % rid) == ['Chicken', 'Weeknight'], ev('h878.labels(%s)' % rid)
    p.locator('#undo').tap(); p.wait_for_timeout(600)
    assert ev('h878.labels(%s)' % rid) == [], 'Undo'
    # 4. cancel the recipe after adding tags: nothing saved
    ev('h878.open(%s)' % rid); p.wait_for_timeout(600); ev("document.querySelector('.tags-header-add').scrollIntoView({block:'end'})"); p.wait_for_timeout(200); plus.tap(); p.wait_for_timeout(300)
    dlg.get_by_role('button', name='Add tag Quick').tap(); dlg.get_by_role('button', name='Save tags').tap(); p.wait_for_timeout(300)
    p.locator('#cancel').tap(); p.wait_for_timeout(500)
    d = p.get_by_role('button', name='Discard changes')
    if d.count(): d.first.tap(); p.wait_for_timeout(400)
    else:
        no = p.locator('button[aria-label="No"]')
        if no.count(): no.first.tap(); p.wait_for_timeout(400)
    assert ev('h878.labels(%s)' % rid) == [], ev('h878.labels(%s)' % rid)
    assert not errors, errors
    c.close(); print(name, 'PASS')


if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for n in ['index.html', 'meal-rotation-test.html']:
            run(b, n)
        b.close()
