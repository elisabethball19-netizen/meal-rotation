"""Settings > Master lists (her ask 2026-12-20: reach every master list from Settings), both app files at 360px.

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
    assert heads[:3] == ['Weekly schedule', 'Master lists', 'Display'], heads
    p.locator('[data-settings-group=lists] > summary').click(); p.wait_for_timeout(200)
    row = p.locator('.settings-master-list-row')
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
    p.locator('#settingsPanel .settings-footer button, #settingsPanel button[aria-label*="Cancel"], #settingsPanel button[aria-label*="Close"]').last.click(); p.wait_for_timeout(400)
    assert p.locator('[role=alertdialog], .app-dialog').filter(has_text='Save settings changes').count() == 0, 'no Save settings question'
    assert not ev('ml.settingsOpen()') and ev("ml.store().items.garlic.on") == (not was), "Settings' X leaves the master list change"
    ev('ml.undo()'); p.wait_for_timeout(300)
    assert ev("ml.store().items.garlic.on") == was, 'Undo takes it back'
    assert not errors, errors
    c.close()
    print('PASS', name)


with sync_playwright() as pw:
    b = pw.chromium.launch()
    for f in ['index.html', 'meal-rotation-test.html']:
        run(b, f)
    b.close()
