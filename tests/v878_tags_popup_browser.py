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
    assert not p.locator('#recipeStatus').is_visible()
    # Tags: a + on the heading, no add box on the page, + lined up with the others
    plus = p.locator('.tags-header-add'); assert plus.is_visible() and not p.locator('#recipeTagInput').is_visible()
    rights = ev('''()=>['#recipeMakeAhead .todo-header-add svg','.meal-group-picker-button svg','.tags-header-add svg','#recipeNotes'].map(q=>Math.round(document.querySelector(q).getBoundingClientRect().right))''')
    assert len(set(rights)) == 1, rights
    hs = ev('''()=>['#recipeMakeAhead>summary','.meal-group-editor-heading','details[data-editor-section=tags]>summary'].map(q=>Math.round(document.querySelector(q).getBoundingClientRect().height))''')
    assert hs == [44, 44, 44], hs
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
