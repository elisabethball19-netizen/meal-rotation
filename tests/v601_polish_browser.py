"""v601: resume skips the grocery selector when groceries were chosen before; three-letter day chips; largest-first group order;
recommended green outline (delete group, AI save dialog); sectioned recipe Meal Groups picker.
Run: python3 tests/v601_polish_browser.py
"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402

sb.fixture.HOOK += '''window.v6={
 store:()=>typeof testStorage!=='undefined'?testStorage:localStorage,
 setup:()=>{window.__chooser=0;autoIngredientSelectorOn=()=>true;openTopIngredientChooser=async function(){window.__chooser++};
  const m=meals.find(x=>x.cat&&x.rotation&&Array.isArray(x.ingredients)&&x.ingredients.length);m.rotation=false;window.__mid=String(m.id);return m.name},
 saved:on=>{const s=JSON.parse(v6.store().getItem('mealRotationSelectedIngredientsV1')||'{}');if(on)s[window.__mid]=[meals.find(x=>String(x.id)===window.__mid).ingredients[0]];else delete s[window.__mid];v6.store().setItem('mealRotationSelectedIngredientsV1',JSON.stringify(s))},
 resume:async()=>{window.__chooser=0;const m=meals.find(x=>String(x.id)===window.__mid);await confirmRegularsMove([m]);await new Promise(r=>setTimeout(r,200));return window.__chooser},
 addIngredient:()=>{const m=meals.find(x=>String(x.id)===window.__mid);m.ingredients=[...m.ingredients,'1 new thing']},
 marker:()=>meals.find(x=>String(x.id)===window.__mid).groceriesChosenCount,
 open:()=>{showTop=false;masterCategoriesView=true;render()}
};'''


def run(browser, name):
    c, p, errors, prefix = sb.open_page(browser, name)
    p.evaluate('v6.setup()')
    p.evaluate('v6.saved(false)')
    assert p.evaluate('v6.resume()') == 0, 'v668: the master grocery list chooses, no selector'
    p.evaluate('v6.saved(true)')
    assert p.evaluate('v6.resume()') == 0, 'chosen before: no selector'
    assert p.evaluate('v6.marker()') is not None
    p.evaluate('v6.addIngredient()')
    assert p.evaluate('v6.resume()') == 0, 'v668: the master grocery list chooses, no selector'
    # three-letter chips
    p.evaluate('v6.open()'); p.wait_for_timeout(400)
    chips = p.locator('.master-category-days .group-day-abbr:not(.group-day-every)').all_inner_texts()
    assert chips and all(len(t) == 3 for t in chips), chips
    # delete group dialog: keep first and outlined
    p.locator('.master-category-header').first.click(); p.wait_for_timeout(400)
    # v904: the group pencil is in the Meal Groups header; it asks which group
    first_group = p.locator('.master-category-card').first.get_attribute('data-category')
    p.evaluate("document.querySelectorAll('.toast-dismiss').forEach(x=>x.click())"); p.locator('.master-categories-heading .master-edit-groups').click(); p.wait_for_timeout(300)
    p.locator('[aria-label="Edit groups"] .group-edit-pick', has_text=first_group).first.click(); p.wait_for_timeout(400)
    p.get_by_role('button', name='Delete group').click(); p.wait_for_timeout(500)
    first = p.locator('.recipe-delete-reasons label').first
    assert 'keep recipes' in first.inner_text() and 'recommended-choice' not in (first.get_attribute('class') or '')  # v834: radio rows have no green outline (her word at v831)
    assert not errors, errors
    c.close()
    print('PASS', name, 'v601 resume skip, chips, recommended outline')


with sync_playwright() as pw:
    b = pw.chromium.launch()
    for n in ('index.html', 'meal-rotation-test.html'):
        run(b, n)
    b.close()
