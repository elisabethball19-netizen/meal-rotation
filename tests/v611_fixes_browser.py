"""v611: Add meals search/copy, rename-safe Mixes group, grocery menu back arrow, Days reminder stays ticked.
Run: python3 tests/v611_fixes_browser.py"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402

sb.fixture.HOOK += '''window.v11={
 seed:()=>{for(const g of ['Tacos','Fish']){if(!cats.includes(g))cats.push(g)}
  const mk=(name,cat)=>{const nid=id++;meals.push({id:nid,cat,name,rotation:true,recipeStatus:'rotation',ingredients:['1 lb thing'],steps:[]});return nid};
  window.v11ids={loose:mk('Zq Loose Taco',''),fish:mk('Zq Fish Taco','Fish'),have:mk('Zq Have Taco','Tacos')};persist();return window.v11ids},
 open:()=>openFindRecipesForGroup('Tacos'),
 cat:id=>meals.find(m=>String(m.id)===String(id))?.cats??meals.filter(m=>String(m.id)===String(id)).map(m=>m.cat),
 catsOf:id=>{const src=meals.find(m=>String(m.id)===String(id));return sharedRecipeMembers(src).map(m=>m.cat)},
 mixName:()=>{const m=meals.find(x=>x.name==='Zq Fish Taco');m.spiceMix={version:1,source:'',sourceName:'',lines:[]};return spiceMixGroupName()},
 isMix:n=>isSpiceMixGroupName(n),
 groceryMenu:()=>{showTop=true;groceryTabActive=true;openGroceryMoreMenu(()=>{},()=>({allOpen:false,allClosed:false}));return true}
};'''


def run(browser, name):
    c, p, errors, prefix = sb.open_page(browser, name)
    ids = p.evaluate('v11.seed()')
    p.evaluate('v11.open()'); p.wait_for_timeout(300)
    d = p.locator('.find-recipes-dialog')
    p.locator('.find-recipes-search-btn').click(); p.wait_for_timeout(150)
    p.locator('.find-recipes-search input').fill('zq'); p.wait_for_timeout(250)
    assert d.locator('.recipe-bulk-choice:visible').count() == 3, 'search shows all three meals'
    have = d.locator('.find-recipes-have:visible')
    assert have.count() == 1 and 'Already in Tacos' in have.inner_text() and have.locator('input').is_disabled(), 'already-in-group row greyed'
    d.locator('.recipe-bulk-choice:visible', has_text='Zq Fish Taco').locator('input').check(); p.wait_for_timeout(150)
    assert d.locator('.find-recipes-copy').is_enabled(), 'Copy offered for a meal that is in another group'
    d.locator('.find-recipes-copy').click(); p.wait_for_timeout(400)
    got = sorted(p.evaluate('v11.catsOf(%d)' % ids['fish']))
    assert got == ['Fish', 'Tacos'], got
    # Move an unassigned one still works
    p.evaluate('v11.open()'); p.wait_for_timeout(300)
    p.locator('.find-recipes-search-btn').click(); p.locator('.find-recipes-search input').fill('Loose'); p.wait_for_timeout(250)
    d.locator('.recipe-bulk-choice:visible', has_text='Zq Loose Taco').locator('input').check()
    assert not d.locator('.find-recipes-copy').is_visible(), 'S302: no Copy for an unassigned meal'
    assert d.locator('.find-recipes-move').inner_text().strip() == 'Move 1'
    d.locator('.find-recipes-move').click(); p.wait_for_timeout(400)
    assert p.evaluate('v11.catsOf(%d)' % ids['loose']) == ['Tacos']
    # rename-safe Mixes group
    assert p.evaluate('v11.mixName()') == 'Fish'
    assert p.evaluate("v11.isMix('Fish')") is True
    # grocery menu: back closes only the menu
    p.evaluate('v11.groceryMenu()'); p.wait_for_timeout(300)
    assert p.locator('.compact-meal-dialog').count() == 1
    p.go_back(); p.wait_for_timeout(400)
    assert p.locator('.compact-meal-dialog').count() == 0, 'back arrow closes the grocery menu'
    assert not errors, errors
    c.close()
    print('PASS', name, 'v611 fixes')


with sync_playwright() as pw:
    b = pw.chromium.launch()
    for n in ('index.html', 'meal-rotation-test.html'):
        run(b, n)
    b.close()
