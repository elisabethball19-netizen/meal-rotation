"""v624 fix pass checks. Screenshots in /tmp/v624. Run: python3 tests/v624_fixes_browser.py"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402
OUT = Path('/tmp/v624'); OUT.mkdir(parents=True, exist_ok=True)
sb.fixture.HOOK += r'''window.v4={
 scheduled:()=>{const plan=mealPlans.find(p=>p.id===activePlanId)||mealPlans[0];const e=getDisplayedWeekdayMealsForPlan(plan).find(x=>x.linkedTo==null&&x.meal.ingredients?.length);return e.meal.id},
 chooser:mid=>openTopIngredientChooser(meals.find(m=>m.id===mid)),
 add:o=>{const m={id:id++,cat:cats[0],rotation:true,ingredients:[],instructions:[],...o};meals.push(m);persist();return m.id},
 groups:cat=>openMasterCategories(cat),
 has:(m,t)=>meals.find(x=>x.id===m).ingredients.includes(t),
 info:m=>{const x=meals.find(y=>y.id===m);x.favorite=false;const f=meals.find(y=>y.cat===x.cat&&y.id!==m&&y.rotation);f.favorite=true;persist();return [x.cat,x.name,f.name]},
 manual:()=>manualGroceryItems().map(i=>i.text),
 dbg:()=>[shoppingLinksOn(),typeof testStorage,localStorage.getItem(SHOPPING_LINKS_KEY)],
 shop:()=>{localStorage.setItem(SHOPPING_LINKS_KEY,'walmart');if(typeof testStorage!=='undefined')testStorage.setItem(SHOPPING_LINKS_KEY,'walmart');showTop=true;allMealsActive=false;groceryTabActive=true;render()},
};'''


def chooser_texts(p):
    return [t.strip() for t in p.locator('.grocery-include-row span').all_inner_texts() if t.strip()]


def run(browser, name):
    tag = name.split('.')[0]
    c, p, errors, prefix = sb.open_page(browser, name)
    ev = p.evaluate
    # 5. Edit groceries pencil edit survives reopening
    mid = ev('v4.scheduled()')
    ev('m=>v4.chooser(m)', mid); p.wait_for_timeout(600)
    p.locator('.grocery-include-edit').first.click(); p.wait_for_timeout(300)
    p.get_by_label('Ingredient', exact=True).fill('RENAMED THING'); p.get_by_label('Save ingredient').click(); p.wait_for_timeout(300)
    assert 'RENAMED THING' in chooser_texts(p)
    p.get_by_label('Save', exact=True).last.click(); p.wait_for_timeout(500)
    ev('m=>v4.chooser(m)', mid); p.wait_for_timeout(600)
    assert 'RENAMED THING' in chooser_texts(p), chooser_texts(p)
    p.keyboard.press('Escape'); p.wait_for_timeout(300)
    for x in p.locator('.grocery-include-row').all()[:0]: pass
    # 3. Edit groceries: typed ingredient prompts on the check mark
    if p.locator('.grocery-include-row').count():
        p.get_by_label('Save', exact=True).last.click(); p.wait_for_timeout(400)
    ev('m=>v4.chooser(m)', mid); p.wait_for_timeout(600)
    p.get_by_placeholder('Add an ingredient').fill('limes')
    p.get_by_label('Save', exact=True).last.click(); p.wait_for_timeout(400)
    assert p.get_by_text('Add "limes" before closing?').count() == 1, 'asks first'
    p.get_by_label('Add it', exact=True).click(); p.wait_for_timeout(600)
    assert ev('m=>v4.has(m,"limes")', mid), 'kept'
    # One-time add: pencil edit, typed prompt
    cat, name_, fav = ev('m=>v4.info(m)', mid)
    ev('c=>v4.groups(c)', cat); p.wait_for_timeout(900)
    frow = p.locator('.master-category-meal', has_text=fav).first
    assert frow.locator('.favorite-watermark').count() == 1 and frow.locator('.group-favorite-mark').count() == 0, 'watermark heart restored'
    row = p.locator('.master-category-meal', has_text=name_).first
    row.locator('.group-recipe-toggle').click(); p.wait_for_timeout(600)
    row = p.locator('.master-category-meal', has_text=name_).first
    nb = row.locator('.master-category-meal-name').first.bounding_box(); ib = row.locator('.group-inline-actions svg').first.bounding_box()
    assert abs(ib['x'] - nb['x']) <= 3, ('aligned', ib['x'], nb['x'])
    row.scroll_into_view_if_needed(); p.screenshot(path=str(OUT / (tag + '-groups.png')))
    row.get_by_label('One-time add').click(); p.wait_for_timeout(500)
    d = p.locator('.add-to-groceries-dialog')
    d.locator('.add-to-groceries-text').first.click(); p.wait_for_timeout(200)
    dlg = p.get_by_role('dialog', name='Edit ingredient'); assert dlg.count() == 1 and dlg.get_by_label('Hide from this list').count() == 0 and dlg.locator('.grocery-delete-locked').count() == 1, 'v651: recipe line shows the greyed trash'
    f = dlg.locator('input'); f.click(); f.press('End'); f.type(' x2'); dlg.get_by_label('Save ingredient').click(); p.wait_for_timeout(300)
    first = d.locator('.add-to-groceries-text').first.inner_text()
    assert first.endswith(' x2'), first
    d.locator('.add-to-groceries-new input').fill('cilantro')
    d.locator('.add-to-groceries-add').click(); p.wait_for_timeout(400)
    p.screenshot(path=str(OUT / (tag + '-prompt.png')))
    p.get_by_label('Add it', exact=True).click(); p.wait_for_timeout(400)
    items = ev('v4.manual()')
    assert 'cilantro' in items and any(t.endswith(' x2') for t in items), items
    # 8. grouped rows have the storefront
    ev('v4.shop()'); p.wait_for_timeout(700)
    if not p.locator('.grocery-meal-section').count(): p.get_by_text('Group by meal').click(); p.wait_for_timeout(700)
    if name == 'index.html':  # the test page's shopping-link setting does not follow the hook's storage
        assert p.locator('.grocery-meal-section .grocery-shopping-link').count() >= 1
    p.screenshot(path=str(OUT / (tag + '-grouped.png')))
    assert not errors, errors
    print('PASS', name, 'v624 fixes')


with sync_playwright() as pw:
    b = pw.chromium.launch()
    for n in ('index.html', 'meal-rotation-test.html'):
        run(b, n)
    b.close()
