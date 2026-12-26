"""Settings > Groceries (her ask 2026-12-20: reach every master list from Settings), both app files at 360px.

The section sits under Weekly schedule; its Master grocery list row opens the same window as Groceries > More; the
window shows above Settings; a switch saved there is one Undo step and is not undone by Settings' X (no Save settings
question); Back closes the window first and leaves Settings open; X in the window changes nothing.
Run: python3 tests/master_lists_settings_browser.py  (screenshots in /tmp/master-lists)"""
import os
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402

OUT = Path(os.environ.get('ML_OUT', '/tmp/master-lists'))
OUT.mkdir(parents=True, exist_ok=True)
sb.fixture.HOOK += r'''window.ml={
 st:()=>typeof testStorage!=='undefined'?testStorage:localStorage,
 store:()=>JSON.parse(ml.st().getItem('mealRotationIngredientMasterV1')||'null'),
 seed:()=>{const m=getDisplayedWeekdayMealsForPlan(mealPlans[0]).find(e=>!e.linkedTo&&!e.servingParentId).meal;m.ingredients=['2 cups jasmine rice','1 lb chicken thighs','3 cloves garlic',
  '1 bunch of very long named heirloom rainbow chard from the farmers market on Saturday morning'];persist();syncIngredientMaster();clearIngredientMasterNew()},
 depth:()=>history.length,undo:()=>document.getElementById('undo')?.click(),
 settingsOpen:()=>!document.getElementById('settingsPanel').classList.contains('hidden')
};'''


def run(browser, name):
    c, p, errors, prefix = sb.open_page(browser, name)
    ev = p.evaluate
    ev('ml.seed()'); p.wait_for_timeout(300)
    p.click('#settings'); p.wait_for_timeout(400)
    heads = [h.strip() for h in p.locator('#settingsPanel details.settings-group > summary').all_inner_texts()]
    assert heads[:3] == ['Weekly schedule', 'Groceries', 'Display'], heads
    p.locator('[data-settings-group=groceries] > summary').click(); p.wait_for_timeout(200)
    assert not p.locator('[data-event-groceries]:visible').count() and p.locator('[data-grocery-stores]').is_visible()  # S289: off without Task Planner
    row = p.locator('.settings-master-list-row:not([data-event-groceries]):not([data-grocery-stores])')  # D19 added Trip groceries and Company snacks below it
    assert row.inner_text().strip() == 'Master grocery list'
    look = ev('''(()=>{const r=document.querySelector('.settings-master-list-row'),s=document.querySelector('[data-settings-group=display] .settings-subgroup>summary'),a=getComputedStyle(r),b=getComputedStyle(s);
      return [a.fontSize===b.fontSize,a.color===b.color,Math.abs(r.getBoundingClientRect().height-s.getBoundingClientRect().height)<1,r.getBoundingClientRect().left===s.getBoundingClientRect().left,a.borderTopWidth==='0px']})()''')
    p.locator('[data-settings-group=display] > summary').click(); p.wait_for_timeout(100)
    assert all(look), ('row matches the Display rows: size, colour, height, left edge, no box', look)
    p.screenshot(path=str(OUT / (name.split('.')[0] + '-1-settings.png')))
    # opens the master list above Settings
    row.click(); p.wait_for_timeout(500)
    dlg = p.locator('.ingredient-master-dialog')
    assert dlg.count() == 1 and dlg.locator('strong').first.inner_text() == 'Master grocery list'
    on_top = ev('''(()=>{const b=document.querySelector('.ingredient-master-dialog>div').getBoundingClientRect(),e=document.elementFromPoint(b.left+b.width/2,b.top+40);return !!e.closest('.ingredient-master-dialog')})()''')
    assert on_top, 'the window shows above Settings'
    p.screenshot(path=str(OUT / (name.split('.')[0] + '-2-master-list.png')))
    # Back closes the window, Settings stays
    p.go_back(); p.wait_for_timeout(400)
    assert dlg.count() == 0 and ev('ml.settingsOpen()'), 'Back closes the window first, Settings stays open'
    # X changes nothing
    row.click(); p.wait_for_timeout(400)
    dlg.locator('.ingredient-master-search').fill('garlic'); p.wait_for_timeout(200)
    garlic = dlg.locator('.ingredient-master-row').first.locator('input')
    was = ev("ml.store().items.garlic.on")
    garlic.click(); depth = ev('ml.depth()')
    dlg.locator('button[aria-label=Cancel]').click(); p.wait_for_timeout(300)
    assert ev("ml.store().items.garlic.on") == was and ev('ml.depth()') == depth, 'X in the window changes nothing'
    # a saved switch is one Undo step and survives Settings' X with no question
    row.click(); p.wait_for_timeout(400)
    dlg.locator('.ingredient-master-search').fill('garlic'); p.wait_for_timeout(200)
    garlic.click()
    dlg.locator('.ingredient-master-save').click(); p.wait_for_timeout(400)
    assert dlg.count() == 0 and ev("ml.store().items.garlic.on") == (not was) and ev('ml.depth()') == depth + 1, 'saved, one Undo step'
    assert ev('ml.settingsOpen()'), 'Settings is still open after the window closes'
    p.locator('#aiToast').evaluate_all('e=>e.forEach(x=>x.remove())')  # the saved note sits over the top buttons (v950)
    p.locator('#settingsPanel .settings-footer button, #settingsPanel button[aria-label*="Cancel"], #settingsPanel button[aria-label*="Close"]').last.click(); p.wait_for_timeout(400)
    assert p.locator('[role=alertdialog], .app-dialog').filter(has_text='Save settings changes').count() == 0, 'no Save settings question'
    assert not ev('ml.settingsOpen()') and ev("ml.store().items.garlic.on") == (not was), "Settings' X leaves the master list change"
    ev('ml.undo()'); p.wait_for_timeout(300)
    assert ev("ml.store().items.garlic.on") == was, 'Undo takes it back'
    # S230: rename a section from its open header (one Undo step), kept through a save, a reload and a backup
    p.evaluate("document.getElementById('aiToast')?.remove()")  # the 'saved' message can still cover the top row
    p.click('#settings'); p.wait_for_timeout(300)
    if not row.is_visible():
        p.locator('[data-settings-group=groceries] > summary').click(); p.wait_for_timeout(200)
    row.click(); p.wait_for_timeout(400)
    head = dlg.locator('.ingredient-master-cat').filter(has_text='Produce')
    assert head.locator('.ingredient-master-cat-rename').count() == 0, 'no pencil while closed'
    head.locator('.ingredient-master-cat-toggle').click(); p.wait_for_timeout(200)
    pen = dlg.locator('.ingredient-master-cat-rename')
    assert pen.count() == 1 and pen.get_attribute('aria-label') == 'Edit Produce'
    look = ev("""(()=>{const a=document.querySelector('.ingredient-master-cat-rename').getBoundingClientRect(),b=document.querySelector('.ingredient-master-cat-all').getBoundingClientRect(),d=document.querySelector('.ingredient-master-dialog>div').getBoundingClientRect();return [Math.abs((a.top+a.bottom)/2-(b.top+b.bottom)/2)<1.5,a.right<=b.left+1,b.right<=d.right]})()""")
    assert all(look), ('pencil level with the on/off pair, before it, inside the window', look)
    p.screenshot(path=str(OUT / (name.split('.')[0] + '-3-rename-pencil.png')))
    depth = ev('ml.depth()')
    pen.click(); p.wait_for_timeout(300)
    box = p.locator('.ingredient-master-rename-pop input[type=text]')
    assert box.input_value() == 'Produce'
    # S232: the rename pop-up is the top layer, not hidden behind the master list (her phone 2026-12-21)
    top = ev("""(()=>{const i=document.querySelector('.ingredient-master-rename-pop input'),r=i.getBoundingClientRect(),hit=document.elementFromPoint(r.left+r.width/2,r.top+r.height/2),s=document.querySelector('.ingredient-master-rename-pop .ingredient-master-save').getBoundingClientRect(),hs=document.elementFromPoint(s.left+s.width/2,s.top+s.height/2);return [hit===i,!!hs?.closest('.ingredient-master-save'),!i.closest('[inert]')]})()""")
    assert all(top), ('rename pop-up on top and usable', top)
    p.screenshot(path=str(OUT / (name.split('.')[0] + '-4-rename-pop.png')))
    # S233: the keyboard opening shrinks only the pop-up's layer; the master list behind keeps its size
    vp = p.viewport_size
    size = "(()=>{const b=document.querySelector('.ingredient-master-dialog>div').getBoundingClientRect(),s=document.querySelector('.ingredient-master-dialog').getBoundingClientRect(),q=document.querySelector('.ingredient-master-rename-pop').getBoundingClientRect();return [Math.round(b.height),Math.round(s.height),Math.round(q.height)]})()"
    before = ev(size)
    p.set_viewport_size({'width': vp['width'], 'height': 420}); p.wait_for_timeout(300)
    after = ev(size)
    assert after[0] == before[0] and after[1] == before[1] and after[2] <= 421, ('window behind keeps its size', before, after)
    p.screenshot(path=str(OUT / (name.split('.')[0] + '-5-rename-keyboard.png')))
    shade = ev("(()=>{const o=document.querySelector('.ingredient-master-rename-pop'),a=getComputedStyle(o,'::after'),r=o.getBoundingClientRect();return [a.content!=='none',a.position,parseFloat(a.top)>=r.height-1,parseFloat(a.height)>=400,a.backgroundColor===getComputedStyle(o).backgroundColor]})()")
    assert shade[0] and shade[1] == 'absolute' and all(shade[2:]), ('S236: shade runs on below the visible area', shade)
    p.set_viewport_size(vp); p.wait_for_timeout(300)
    box.fill('  Fruit &   veg  '); p.locator('.ingredient-master-rename-pop .ingredient-master-save').click()
    p.wait_for_timeout(400)
    names = [x.strip() for x in dlg.locator('.ingredient-master-cat-name').all_inner_texts()]
    assert 'Fruit & veg' in names and 'Produce' not in names, names
    p.set_viewport_size({'width': vp['width'], 'height': 420}); p.wait_for_timeout(300)
    assert ev("document.querySelector('.ingredient-master-dialog').getBoundingClientRect().height") <= 421, 'once on top again, the list follows the keyboard'
    p.set_viewport_size(vp); p.wait_for_timeout(300)
    assert ev("ml.store().catNames") == {'produce': 'Fruit & veg'} and ev('ml.depth()') == depth + 1, 'saved in the list, one Undo step'
    p.locator('.serving-undo-toast .toast-undo').filter(has_text='Undo').click(); p.wait_for_timeout(400)
    assert not ev("ml.store().catNames"), ('the toast Undo takes the name back', ev("ml.store().catNames"))
    names = [x.strip() for x in dlg.locator('.ingredient-master-cat-name').all_inner_texts()]
    assert 'Produce' in names, ('the open list shows the old name again', names)
    head.locator('.ingredient-master-cat-toggle').click() if dlg.locator('.ingredient-master-cat-rename').count() == 0 else None
    p.wait_for_timeout(200); dlg.locator('.ingredient-master-cat-rename').first.click(); p.wait_for_timeout(300)
    box = p.locator('[role=dialog] input[type=text]').last; box.fill('Fruit & veg'); box.press('Enter'); p.wait_for_timeout(400)
    assert ev("ml.store().catNames") == {'produce': 'Fruit & veg'}
    # a name another section has is refused
    dlg.locator('.ingredient-master-cat').filter(has_text='Pantry').locator('.ingredient-master-cat-toggle').click(); p.wait_for_timeout(200)
    dlg.locator('.ingredient-master-cat-rename[aria-label="Edit Pantry"]').click(); p.wait_for_timeout(300)
    box = p.locator('[role=dialog] input[type=text]').last; box.fill('fruit & VEG'); box.press('Enter'); p.wait_for_timeout(400)
    assert 'already a section' in p.locator('.ingredient-master-rename-pop .ingredient-master-error').inner_text() and ev("ml.store().catNames") == {'produce': 'Fruit & veg'}
    p.locator('.ingredient-master-rename-pop .ingredient-master-actions button').nth(1).click(); p.wait_for_timeout(300)
    assert p.locator('.ingredient-master-rename-pop').count() == 0, 'Cancel closes the rename pop-up'
    # a switch saved afterwards keeps the name
    dlg.locator('.ingredient-master-search').fill('garlic'); p.wait_for_timeout(200)
    dlg.locator('.ingredient-master-row').first.locator('input').click(); dlg.locator('.ingredient-master-save').click(); p.wait_for_timeout(400)
    assert ev("ml.store().catNames") == {'produce': 'Fruit & veg'}, 'a save of the switches keeps the names'
    p.reload(); p.wait_for_timeout(1200)
    assert ev("ml.store().catNames") == {'produce': 'Fruit & veg'}, 'kept after a reload'
    assert not errors, errors
    c.close()
    print('PASS', name)


with sync_playwright() as pw:
    b = pw.chromium.launch()
    for f in ['index.html', 'meal-rotation-test.html']:
        run(b, f)
    b.close()
