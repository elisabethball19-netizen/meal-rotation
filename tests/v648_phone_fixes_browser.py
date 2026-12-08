"""v648: fixes from the v646/v647 phone test.
Sheet rows further right + no tap flash; In rotation reorder dots in the Paused column; "Pinned meals" caption and a toast when a
real drag hits the pinned line; Leftovers card name-only (editor, no viewer), comes back if it went missing, stays gone if she
deleted it; typing Leftovers keeps the card; side groceries knob switch + delete; recipe Edit groceries hide + delete.
Run: python3 tests/v648_phone_fixes_browser.py [shots-dir]"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import importlib.util
_spec = importlib.util.spec_from_file_location('v647t', str(Path(__file__).parent / 'v647_pin_swap_leftovers_sides_browser.py'))
_argv = sys.argv[:]; sys.argv = sys.argv[:1] + ['/tmp/v647-unused']
v647 = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(v647); sys.argv = _argv
sb = v647.sb

SHOTS = Path(sys.argv[1] if len(sys.argv) > 1 else '/tmp/v648'); SHOTS.mkdir(parents=True, exist_ok=True)
sb.fixture.HOOK += r'''window.v14={
 setupPaused:()=>{const c=cats.filter(c=>groupUsesRotation(c)).sort((a,b)=>meals.filter(m=>m.cat===b).length-meals.filter(m=>m.cat===a).length)[0];const r=meals.filter(m=>m.cat===c);
  r.slice(-3).forEach((m,i)=>{m.recipeStatus='up-next';m.rotation=false;if(i===0)m.upNextStar=true;m.name=i===2?'Slow-Cooker Garlic-Herb Pork Loin With Roasted Vegetables':m.name});
  showTop=false;editId=null;masterExpandedCategories.clear();masterExpandedCategories.add(c);render();return c},
 menu:(c,r)=>openGroupMealsMenu(c,r),
 reorder:(c,s)=>beginRecipeBulkGroup(c,null,s,'reorder'),
 end:()=>endRecipeBulk(),
 handleX:s=>[...document.querySelectorAll('[data-recipe-section="'+s+'"] .master-category-meal>.organize-drag-handle svg')].map(h=>Math.round(h.getBoundingClientRect().left)),
 nameX:s=>[...document.querySelectorAll('[data-recipe-section="'+s+'"] .master-category-meal .master-category-meal-name')].map(h=>Math.round(h.getBoundingClientRect().left)),
 order:c=>masterRecipeOrder(c).filter(m=>recipeStatus(m)==='up-next').map(m=>[m.name,!!m.upNextStar]),
 lostCard:()=>{meals=meals.filter(m=>!m.leftoversCard);const st=typeof testStorage!=='undefined'?testStorage:localStorage;st.setItem(LEFTOVERS_CARD_KEY,'done');return ensureLeftoversCard()},
 deleteCard:()=>{deleteRecipesToBin({ids:[String(leftoversCardMeal().id)]});return ensureLeftoversCard()},
 card:()=>leftoversCardMeal(),
 copies:()=>meals.filter(m=>/^leftovers$/i.test(m.name)&&!m.temporaryMeal).length,
 cardId:()=>String(leftoversCardMeal().id),
 openCardName:()=>{showTop=false;render();openSavedMealRecipe(leftoversCardMeal())},
 viewerOpen:()=>!!recipeViewer,
 recipeMeal:()=>{const m=meals.find(m=>!m.temporaryMeal&&!m.leftoversCard&&(m.ingredients||[]).length>=2);openTopIngredientChooser(m);return String(m.id)},
 ingredients:i=>meals.find(m=>String(m.id)===i).ingredients.slice()};'''


def run(browser, name):
    c, p, errors, prefix = sb.open_page(browser, name, width=360)
    ev = p.evaluate; tag = 'test' if 'test' in name else 'app'
    ev('v13.left()')
    # ---- 1. sheet rows: more room on the left, no blue tap flash
    cat = ev('v14.setupPaused()'); p.wait_for_timeout(500)
    ev('([c,r])=>v14.menu(c,r)', [cat, 'rotation'])
    p.wait_for_timeout(400)
    sheet = p.locator('.bottom-sheet').last; assert sheet.count() == 1, 'section menu is a sheet'
    row = sheet.locator('.more-option-row').first
    pad = row.evaluate('r=>getComputedStyle(r).paddingLeft'); assert pad == '10px', pad
    tap = row.evaluate('r=>getComputedStyle(r).webkitTapHighlightColor'); assert tap in ('rgba(0, 0, 0, 0)', 'transparent'), tap
    p.screenshot(path=str(SHOTS / (tag + '-1-sheet.png')))
    p.get_by_role('button', name='Close').last.click(); p.wait_for_timeout(600)
    assert p.locator('[role=dialog]').count() == 0
    # ---- 2. In rotation reorder dots sit in the same column as Paused
    ev('([c,s])=>v14.reorder(c,s)', [cat, 'rotation']); p.wait_for_timeout(400)
    rot_x, rot_name = ev('v14.handleX("rotation")'), ev('v14.nameX("rotation")')
    p.screenshot(path=str(SHOTS / (tag + '-2-rotation-reorder.png')))
    ev('v14.end()'); p.wait_for_timeout(300)
    ev('([c,s])=>v14.reorder(c,s)', [cat, 'up-next']); p.wait_for_timeout(400)
    up_x, up_name = ev('v14.handleX("up-next")'), ev('v14.nameX("up-next")')
    assert rot_x and up_x and set(rot_x) == set(up_x), ('handle column', rot_x, up_x)
    assert set(rot_name) == set(up_name), ('name column', rot_name, up_name)
    # ---- 3. "Pinned meals" caption + toast on a real drag across the line
    cap = p.locator('.pin-reorder-caption'); assert cap.count() == 1 and cap.inner_text().strip().lower() == 'pinned meals'
    before = ev('(c)=>v14.order(c)', cat)
    rows = p.locator('[data-recipe-section="up-next"] .master-category-meal')
    p.screenshot(path=str(SHOTS / (tag + '-3-paused-reorder.png')))
    h = rows.nth(1).locator(':scope>.organize-drag-handle').bounding_box()
    top = rows.nth(0).bounding_box()
    p.mouse.move(h['x'] + h['width'] / 2, h['y'] + h['height'] / 2); p.mouse.down()
    y = h['y'] + h['height'] / 2
    for step in range(1, 25):
        p.mouse.move(h['x'] + h['width'] / 2, y - step * 4); p.wait_for_timeout(30)
    p.wait_for_timeout(200)
    toast = p.locator('#aiToast'); assert toast.count() == 1 and 'Pinned meals stay above unpinned ones.' in toast.inner_text(), 'toast on drag'
    p.screenshot(path=str(SHOTS / (tag + '-3b-drag-toast.png')))
    p.mouse.up(); p.wait_for_timeout(400)
    assert ev('(c)=>v14.order(c)', cat) == before, 'order unchanged'
    ev('v14.end()'); p.wait_for_timeout(300)
    # ---- 4. Leftovers card: tapping it on Meal Groups opens a name-only editor, never the recipe viewer
    ev('v14.openCardName()'); p.wait_for_timeout(600)
    assert not ev('v14.viewerOpen()'), 'no recipe viewer'
    fields = p.locator('#editor .meal-editor-fields'); assert 'leftovers-card-editor' in fields.get_attribute('class')
    for sel in ('.meal-card-import', '.meal-card-times', '.meal-editor-last-cooked', '.meal-editor-sections'):
        assert all(not e.is_visible() for e in p.locator('#editor ' + sel).all()), sel
    assert p.locator('#name').is_visible() or p.locator('#editor .meal-card-field-button').first.is_visible()
    p.screenshot(path=str(SHOTS / (tag + '-4-leftovers-editor.png')))
    assert p.locator('#editor .meal-group-editor-heading').is_visible(), 'group stays'
    p.screenshot(path=str(SHOTS / (tag + '-4-leftovers-editor.png')))
    p.locator('#cancel').click(force=True); p.wait_for_timeout(400)
    # went missing some other way: comes back; deleted on purpose: stays gone
    assert ev('v14.lostCard()') is True and ev('v14.card()')['cat'] == 'Other'
    d, slot = ev('v13.slot()')
    ev('([d,c])=>v13.chooser(d,c)', [d, slot]); p.wait_for_timeout(500)
    dlg = p.locator('[role=dialog]').last
    dlg.locator('button[aria-label="Search recipes"]').click(); p.keyboard.type('Left'); p.wait_for_timeout(400)
    assert 'Leftovers' in dlg.inner_text() and 'No matching meals' not in dlg.inner_text(), 'chooser search finds Leftovers'
    p.screenshot(path=str(SHOTS / (tag + '-5-chooser-search.png')))
    # typing Leftovers as a new one-time meal keeps the card in Other
    dlg.locator('button[aria-label="Create New Meal"]').click(); p.wait_for_timeout(600)
    p.locator('#name').evaluate("n=>{n.value='Leftovers';n.dispatchEvent(new Event('input',{bubbles:true}))}")
    p.locator('#scheduledOneTime').check(force=True); p.locator('#save').click(force=True); p.wait_for_timeout(700)
    card = ev('v14.card()'); assert card and card['cat'] == 'Other', ('card stays in Other', card)
    assert ev('v14.copies()') == 1, 'no copy'
    assert ev('v14.deleteCard()') is False and ev('v14.card()') is None, 'her delete sticks'
    # ---- 5. side groceries: knob switch like the others, and the pencil offers delete (no hide note)
    ev('v13.openSide()'); p.wait_for_timeout(400)
    sd = p.locator('.simple-side-groceries')
    assert sd.locator('.grocery-include-row .preference-switch-control').count() == 2, 'decorated switches'
    p.screenshot(path=str(SHOTS / (tag + '-6-side-groceries.png')))
    sd.locator('.grocery-include-edit').first.click(); p.wait_for_timeout(300)
    ed = p.locator('[role=dialog][aria-label="Edit ingredient"]')
    assert ed.locator('[aria-label="Delete ingredient"]').count() == 1 and ed.locator('[aria-label="Hide from this list"]').count() == 0 and 'Show removed' not in ed.inner_text()
    p.screenshot(path=str(SHOTS / (tag + '-7-side-edit.png')))
    ed.locator('[aria-label="Delete ingredient"]').click(); p.wait_for_timeout(300)
    assert sd.locator('.grocery-include-row').count() == 1
    sd.locator('[aria-label="Save"]').click(); p.wait_for_timeout(300)
    assert [x['text'] for x in ev('window.__sideSaved')] == ['Salsa']
    # ---- 6. recipe Edit groceries: hide and delete side by side; delete waits for Save
    mid = ev('v14.recipeMeal()'); p.wait_for_timeout(500)
    first = ev('(i)=>v14.ingredients(i)', mid)
    p.locator('.grocery-include-edit').first.click(); p.wait_for_timeout(300)
    ed = p.locator('[role=dialog][aria-label="Edit ingredient"]')
    assert ed.locator('[aria-label="Hide from this list"]').count() == 1 and ed.locator('[aria-label="Delete ingredient"]').count() == 1
    assert 'Delete removes it from the recipe' in ed.inner_text()
    p.screenshot(path=str(SHOTS / (tag + '-8-recipe-edit.png')))
    ed.locator('[aria-label="Delete ingredient"]').click(); p.wait_for_timeout(300)
    p.get_by_role('button', name='Yes').last.click(); p.wait_for_timeout(300)
    assert ev('(i)=>v14.ingredients(i)', mid) == first, 'nothing saved before Save'
    p.locator('[role=dialog] [aria-label="Save"]').last.click(); p.wait_for_timeout(500)
    after = ev('(i)=>v14.ingredients(i)', mid); assert len(after) == len(first) - 1, (first, after)
    assert not errors, errors
    c.close(); print('PASS', name, 'v648 phone-test fixes')


if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for nm in ('index.html', 'meal-rotation-test.html'):
            run(b, nm)
