"""v478: move-mode bar has Delete (no category label); after Move or Delete you stay in move mode.
Run: python3 tests/bulk_stay_browser.py"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402
import tidy_recipes_browser as tt  # noqa: E402,F401

sb.fixture.HOOK += r'''window.bsT={ids:()=>meals.filter(m=>m.name.startsWith('Bulk')).map(m=>m.id),cats:()=>cats.slice(),start:ids=>{showTop=false;allMealsActive=false;groceryTabActive=false;aiTabActive=false;masterExpansionInitialized=true;masterExpandedCategories.clear();cats.forEach(c=>masterExpandedCategories.add(c));render();recipeBulkMode=true;recipeBulkSourceGroup=meals.find(m=>m.id===ids[0]).cat;recipeBulkSubgroup=bulkRecipeSubgroup(meals.find(m=>m.id===ids[0]));recipeBulkIds=new Set(ids.map(String));updateRecipeBulkUI();renderList({readOnly:true})},
 mode:()=>({bulk:recipeBulkMode,ids:[...recipeBulkIds],open:[...masterExpandedCategories],has:id=>meals.some(m=>m.id===id)}),
 has:id=>meals.some(m=>m.id===id),cat:id=>meals.find(m=>m.id===id)?.cat,undoDepth:()=>history.length};'''


def run(browser, name):
    c, p, errors, prefix = sb.open_page(browser, name)
    p.evaluate('tidyT.add({name:"Bulk A"})'); p.evaluate('tidyT.add({name:"Bulk B"})')
    ids = p.evaluate('bsT.ids()')
    p.evaluate('ids=>bsT.start(ids)', ids[:1]); p.wait_for_timeout(500)
    bar = p.locator('#recipeBulkToolbar')
    target = p.evaluate('bsT.cats()[1]')
    assert bar.is_visible()
    names = bar.locator('button').all_inner_texts()
    assert [n.strip() for n in names] == ['Move', 'Resume', 'Delete', 'Done'], names
    assert bar.locator('.recipe-bulk-count').inner_text().strip() == '', 'no category (count) label'
    h = bar.bounding_box()['height']
    # Delete: confirm dialog, then still in move mode, same group open, nothing selected
    open_before = p.evaluate('bsT.mode().open')
    bar.get_by_role('button', name='Delete').click(); p.wait_for_timeout(400)
    dlg = p.locator('.recipe-delete-dialog'); assert dlg.count() == 1
    dlg.get_by_label('Just cleaning up').check(); dlg.get_by_label('Confirm deletion').click(); p.wait_for_timeout(800)
    assert not p.evaluate('id=>bsT.has(id)', ids[0]) and p.evaluate('id=>bsT.has(id)', ids[1])
    m = p.evaluate('bsT.mode()')
    assert m['bulk'] and m['ids'] == [] and m['open'] == open_before, m
    assert p.locator('#recipeBulkToolbar').is_visible(), 'toolbar stays'
    # Move: select the other recipe, Move to another group; still in move mode afterwards
    p.locator('.master-category-meal', has_text='Bulk B').locator('input.check, .recipe-bulk-check input').first.check(); p.wait_for_timeout(300)
    p.locator('#recipeBulkToolbar').get_by_role('button', name='Move').click(); p.wait_for_timeout(500)
    dialogs = p.evaluate("[...document.querySelectorAll('[role=dialog]')].map(e=>e.getAttribute('aria-label'))")
    assert dialogs, dialogs
    d = p.locator('[role=dialog]').last
    d.get_by_label(p.evaluate('bsT.cats()[0]'), exact=True).uncheck()
    d.get_by_label(target, exact=True).check()
    d.get_by_label('Confirm meal groups').click(); p.wait_for_timeout(900)
    assert p.evaluate('bsT.cat(%d)' % ids[1]) == target, p.evaluate('bsT.cat(%d)' % ids[1])
    m = p.evaluate('bsT.mode()')
    assert m['bulk'] and m['ids'] == [], ('stay in move mode after Move', m)
    assert p.locator('#recipeBulkToolbar').is_visible()
    assert not errors, errors
    c.close()
    print('PASS', name, 'v478 move bar Delete + stay in move mode', flush=True)


if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
        for n in ['index.html', 'meal-rotation-test.html']:
            run(b, n)
        b.close()
