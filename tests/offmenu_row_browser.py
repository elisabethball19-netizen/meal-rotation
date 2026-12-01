"""v514: Meal Groups rows for recipes NOT in rotation show pencil, calendar, sparkle, move (no cart, no heart);
scheduling such a recipe opens its Edit groceries picker right after. Run: python3 tests/offmenu_row_browser.py"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402
sb.fixture.HOOK += r'''window.omr={go:rot=>{const c=cats.find(x=>groupUsesRotation(x));const m={id:id++,cat:c,name:rot?'Rot Dish':'Off Dish',rotation:rot,recipeStatus:rot?'rotation':'up-next',ingredients:['1 cup rice','2 eggs'],instructions:[{type:'step',text:'Cook.'}]};meals.push(m);persist();showTop=false;groceryTabActive=false;aiTabActive=false;allMealsActive=false;masterExpansionInitialized=true;masterExpandedCategories.clear();masterExpandedCategories.add(c);setMasterRecipeSectionOpen(c,rot?'rotation':'up-next',true);expandedGroupRecipe=groupRecipeKey(m,c);render();return m.name}};'''


def run(browser, name):
    c, p, errors, prefix = sb.open_page(browser, name)
    nm = p.evaluate('omr.go(false)'); p.wait_for_timeout(500)
    labels = p.evaluate("[...document.querySelector('.group-inline-actions').children].map(x=>x.getAttribute('aria-label')||'')")
    assert not any(l.startswith('Edit groceries') or 'favorites' in l for l in labels), labels
    assert any(l.startswith('Schedule') for l in labels) and any(l.startswith('Ask AI') for l in labels), labels
    p.locator('.group-inline-actions [aria-label="Schedule meal"]').click(); p.wait_for_timeout(400)
    d = p.get_by_role('dialog', name='Schedule ' + nm)
    d.locator('input[type=checkbox]').first.check(); p.wait_for_timeout(200)
    fs = d.locator('.schedule-day-groups input[type=radio]')
    if fs.count(): fs.first.check()
    d.get_by_label('Schedule selected days').click(); p.wait_for_timeout(1500)
    for b in p.get_by_role('dialog').all():
        if 'Keep' in b.inner_text() or 'Replace' in b.inner_text():
            b.get_by_role('button').first.click(); p.wait_for_timeout(800)
    assert p.get_by_role('dialog', name='Edit groceries').count() == 1, 'grocery picker opens after scheduling an off-menu recipe'
    assert not errors, errors
    c.close()
    c, p, errors, prefix = sb.open_page(browser, name)
    p.evaluate('omr.go(true)'); p.wait_for_timeout(500)
    labels = p.evaluate("[...document.querySelector('.group-inline-actions').children].map(x=>x.getAttribute('aria-label')||'')")
    assert any(l.startswith('Edit groceries') for l in labels) and any('favorites' in l for l in labels), ('rotation rows unchanged', labels)
    c.close(); print('PASS', name, 'v514 off-menu row icons + groceries after scheduling', flush=True)


if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
        for n in ['index.html', 'meal-rotation-test.html']: run(b, n)
        b.close()
