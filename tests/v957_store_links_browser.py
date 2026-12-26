"""v957 (D6): the store list under Settings > Groceries (its own section since v958). The icon on every grocery row searches the picked store; Grocery Outlet and
Another store go through Google; usual products are kept per store and older Walmart ones stay; off by default; choice survives a reload and a backup.
Both app files. Run: python3 tests/v957_store_links_browser.py"""
import json, sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
sb.fixture.HOOK += "window.h957={x:src=>eval(src)};"
OUT = Path('/tmp/v957'); OUT.mkdir(exist_ok=True)
NAMES = ['Walmart', 'Fred Meyer', 'Albertsons', 'Safeway', 'Kroger', 'Target', 'Costco', 'Grocery Outlet', 'Instacart', 'Another store']
Q = 'chicken%20thighs%20%26%20wings'
URLS = {'Walmart': 'https://www.walmart.com/search?q=' + Q, 'Fred Meyer': 'https://www.fredmeyer.com/search?query=' + Q, 'Albertsons': 'https://www.albertsons.com/shop/search-results.html?q=' + Q,
        'Safeway': 'https://www.safeway.com/shop/search-results.html?q=' + Q, 'Kroger': 'https://www.kroger.com/search?query=' + Q, 'Target': 'https://www.target.com/s?searchTerm=' + Q,
        'Costco': 'https://www.costco.com/s?keyword=' + Q, 'Grocery Outlet': 'https://www.google.com/search?q=' + Q + '%20Grocery%20Outlet', 'Instacart': 'https://www.instacart.com/store/s?k=' + Q,
        'Another store': 'https://www.google.com/search?q=' + Q}
LONG = 'Boneless skinless chicken thighs from the family pack, about 3 lbs'


def run(browser, name):
    c, p, errors, _ = sb.open_page(browser, name); app = name.split('.')[0]
    st = 'testStorage' if 'test' in name else 'localStorage'
    ev = lambda code: p.evaluate('h957.x(%s)' % json.dumps(code))
    get = lambda key: ev("%s.getItem('%s')" % (st, key))
    def draw(): ev("showTop=true;allMealsActive=false;aiTabActive=false;groceryTabActive=true;editId=null;renderList({readOnly:true})")
    link = lambda i='m1': p.locator('[data-manual-id=%s] .grocery-shopping-link' % i)
    def settings():
        p.locator('#settings').click(); p.wait_for_timeout(250)
        p.evaluate("()=>{const l=[...document.querySelectorAll('#settingsPanel label')].find(x=>/store links/.test(x.textContent));for(let d=l;d;d=d.parentElement)if(d.tagName==='DETAILS')d.open=true;l.scrollIntoView({block:'start'})}")
        p.wait_for_timeout(200)
    def done(): ev("finishSettings('keep')"); draw()
    radio = lambda n: p.locator('.shopping-store-options label').filter(has_text=n)
    switch = lambda: p.locator('#settingsPanel label', has_text='Show store links').locator('input')
    ev("saveManualGroceryItems([{id:'m1',text:'2 lbs chicken thighs & wings',checked:false},{id:'m2',text:%s,checked:false}])" % json.dumps(LONG)); draw()
    assert p.locator('.grocery-shopping-link').count() == 0, 'off by default'
    # an older Walmart product
    ev("%s.setItem('mealRotationShoppingProductsV1',JSON.stringify({'chicken thighs & wings':'https://www.walmart.com/ip/1'}))" % st)
    settings(); assert not p.locator('.shopping-store-options').is_visible()
    switch().evaluate('e=>e.click()'); assert p.locator('.shopping-store-options').is_visible()
    assert p.eval_on_selector_all('.shopping-store-options label', 'e=>e.map(x=>x.textContent)') == NAMES
    assert radio('Walmart').locator('input').is_checked() and not p.locator('.shopping-other-store').is_visible()
    # v958: one Groceries section holds the lists, the clean-up switch and the store list; none are left in Display or Master lists
    g = p.locator('.settings-group[data-settings-group=groceries]'); assert g.locator('.settings-master-list-row').all_inner_texts() == ['Master grocery list', 'Stores', 'Trip groceries', 'Company snacks']
    assert g.locator('input[role=switch]').count() == 2 and g.locator('.shopping-store-options').count() == 1
    assert p.locator('[data-settings-group=lists], [data-display-section=groceries]').count() == 0 and p.locator('.settings-group[data-settings-group=groceries]').count() == 1
    g.evaluate("e=>{e.scrollIntoView({block:'start'});scrollBy(0,-120)}"); p.wait_for_timeout(150)
    p.screenshot(path=str(OUT / (app + '-settings.png')))
    done(); assert link().get_attribute('href') == 'https://www.walmart.com/ip/1' and 'has-product' in link().get_attribute('class'), 'older product kept'
    ev("saveShoppingProduct('chicken thighs & wings','')"); draw()
    assert p.locator('.master-grocery-item:not(.manual-grocery-item) .grocery-shopping-link').count(), 'recipe rows too'
    for n in NAMES:
        settings(); radio(n).click(); done()
        assert link().get_attribute('href') == URLS[n], (n, link().get_attribute('href'))
        want = 'Find chicken thighs & wings%s. Press' % ('' if n == 'Another store' else ' at ' + n); assert link().get_attribute('aria-label').startswith(want), link().get_attribute('aria-label')
        for sel in p.eval_on_selector_all('.grocery-shopping-link', 'e=>e.map(x=>[x.target,x.rel])'): assert sel == ['_blank', 'noopener noreferrer']
    # Another store: a typed name
    settings(); box = p.locator('.shopping-other-store'); assert box.is_visible()
    box.fill('  WinCo   Foods '); p.screenshot(path=str(OUT / (app + '-other.png'))); assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
    b, r = box.bounding_box(), p.locator('#settingsPanel').bounding_box(); assert b['x'] + b['width'] <= r['x'] + r['width']
    done(); assert link().get_attribute('href') == 'https://www.google.com/search?q=' + Q + '%20WinCo%20Foods'
    assert ' at WinCo Foods' in link().get_attribute('aria-label')
    # usual products: press and hold, saved for this store only
    def hold():
        link().dispatch_event('contextmenu'); p.wait_for_timeout(200)
    hold(); f = p.locator('input[type=url]'); assert f.get_attribute('aria-label') == 'WinCo Foods product link' and f.get_attribute('placeholder') == 'Paste the product link'
    assert 'Open the product at WinCo Foods' in p.locator('.recipe-bulk-dialog, .recipe-bulk-panel, [role=dialog]').last.inner_text(); p.screenshot(path=str(OUT / (app + '-product.png')))
    f.fill('winco.com/x'); p.locator('[aria-label="Save product link"]').click(); assert f.is_visible(), 'needs https'
    f.fill('https://winco.example/1'); p.locator('[aria-label="Save product link"]').click(); p.wait_for_timeout(200); draw(); assert link().get_attribute('href') == 'https://winco.example/1'
    settings(); radio('Target').click(); done(); assert link().get_attribute('href') == URLS['Target'], 'not used at another store'
    hold(); p.locator('input[type=url]').fill('https://target.example/2'); p.locator('[aria-label="Cancel"]').last.click(); p.wait_for_timeout(200); draw(); assert link().get_attribute('href') == URLS['Target'], 'cancel'
    hold(); p.locator('input[type=url]').fill('https://target.example/2'); p.locator('[aria-label="Save product link"]').click(); p.wait_for_timeout(200); draw(); assert link().get_attribute('href') == 'https://target.example/2'
    # switch off and on remembers the store; reload
    settings(); switch().evaluate('e=>e.click()'); assert not p.locator('.shopping-store-options').is_visible(); done(); assert p.locator('.grocery-shopping-link').count() == 0
    settings(); switch().evaluate('e=>e.click()'); assert radio('Target').locator('input').is_checked(); done()
    p.wait_for_timeout(150); p.reload(); p.wait_for_timeout(600); draw(); assert link().get_attribute('href') == 'https://target.example/2'
    p.screenshot(path=str(OUT / (app + '-list.png')))
    settings(); radio('Another store').click(); done(); assert link().get_attribute('href') == 'https://winco.example/1'
    hold(); p.locator('[aria-label="Remove product link"]').click(); p.wait_for_timeout(200); draw(); assert 'WinCo' in link().get_attribute('href')
    # a backup carries the choice, and one with only the older switch means Walmart
    p.evaluate("h957.x('window.b957=captureBackupStorage()')"); data = p.evaluate('b957')
    assert data['mealRotationShoppingStoreV1'] == 'other' and data['mealRotationShoppingOtherStoreV1'] == 'WinCo Foods' and 'target|' in data['mealRotationShoppingProductsV1']
    settings(); radio('Costco').click(); done(); ev('restoreBackupStorage(window.b957)'); draw(); assert 'WinCo' in link().get_attribute('href'), 'backup restored'
    ev("%s.removeItem('mealRotationShoppingStoreV1')" % st); draw(); assert 'walmart.com/search' in link().get_attribute('href')
    ev("%s.setItem('mealRotationShoppingStoreV1','toString')" % st); draw(); assert 'walmart.com/search' in link().get_attribute('href'), 'unknown store'
    assert not errors, errors
    c.close(); print('PASS', name)


with sync_playwright() as pw:
    b = pw.chromium.launch()
    for n in ('index.html', 'meal-rotation-test.html'): run(b, n)
    b.close()
