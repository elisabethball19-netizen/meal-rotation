import sys
sys.path.insert(0,'/home/claude/meal-rotation/tests')
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
sb.fixture.HOOK+=r'''window.g={setup:()=>{const m=meals.find(x=>x.cat===cats[0]&&x.rotation);m.name='Shrimp Tacos';m.ingredients=['White corn tortillas','SHRIMP','1 lb shrimp (medium or large)','8 pieces of bacon, chopped','1/2 tsp sea salt'];persist();openMasterCategories(m.cat);return m.id},
 manual:()=>manualGroceryItems().map(i=>i.text)};'''
for name in ('index.html','meal-rotation-test.html'):
  with sync_playwright() as pw:
    b=pw.chromium.launch();c,p,e,_=sb.open_page(b,name);p.evaluate('g.setup()');p.wait_for_timeout(1000)
    row=p.locator('.master-category-meal',has_text='Shrimp Tacos').first;row.locator('.group-recipe-toggle').click();p.wait_for_timeout(700)
    row=p.locator('.master-category-meal',has_text='Shrimp Tacos').first
    if name=='index.html':row.scroll_into_view_if_needed();p.screenshot(path='/tmp/v623/d-groups.png')
    row.get_by_label('One-time add').click();p.wait_for_timeout(600);d=p.locator('.add-to-groceries-dialog')
    texts=[x.inner_text() for x in d.locator('.recipe-bulk-choice > span').all()];assert 'SHRIMP' not in texts and len([t for t in texts if t])==4,texts
    d.get_by_label('Deselect all',exact=True).click();p.wait_for_timeout(100);assert not any(x.is_checked() for x in d.locator('input.preference-switch').all())
    d.get_by_label('Select all',exact=True).click();p.wait_for_timeout(100);assert all(x.is_checked() for x in d.locator('input.preference-switch').all())
    d.locator('.add-to-groceries-new input').fill('limes');d.locator('.add-to-groceries-new button').click();p.wait_for_timeout(200)
    if name=='index.html':p.screenshot(path='/tmp/v623/d-onetime.png')
    d.locator('.add-to-groceries-add').click();p.wait_for_timeout(300);m=p.evaluate('g.manual()');assert 'limes' in m and len(m)==5,m
    row=p.locator('.master-category-meal',has_text='Shrimp Tacos').first
    if not row.get_by_label('Edit groceries',exact=True).count():row.locator('.group-recipe-toggle').click();p.wait_for_timeout(500);row=p.locator('.master-category-meal',has_text='Shrimp Tacos').first
    row.get_by_label('Edit groceries',exact=True).click();p.wait_for_timeout(800)
    if name=='index.html':p.screenshot(path='/tmp/v623/d-edit.png')
    print('PASS',name,e);b.close()
