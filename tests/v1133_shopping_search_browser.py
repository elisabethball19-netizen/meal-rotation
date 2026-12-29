"""S387: the Shopping List's search bar, and Filter meals in the three dots. Both app files at 320 and 360px: finding items and sections, checked items found while they are hidden, folded sections
open during a search and fold again after it, merged rows, group by meal, store tabs, ticking and Undo while searching, + and leaving the page clear the search, holds still edit but nothing drags,
Select all off, printing leaves the search alone, and the 'Showing 5 of 7 meals. Clear' line (save, cancel, tap to change, Clear, group by meal, reopening).
Run: python3 tests/v1133_shopping_search_browser.py (shots in /tmp/v1133)"""
import json
import sys
import threading
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
from v1042_floating_add_browser import Quiet, ROOT  # noqa: E402
OUT = Path('/tmp/v1133'); OUT.mkdir(exist_ok=True)
sample = {}


def run(b, base, name, width):
    tag = f'{name.split(".")[0]}-{width}'; errors = []
    c = b.new_context(viewport={'width': width, 'height': 740}, device_scale_factor=2, is_mobile=True, has_touch=True, service_workers='block', timezone_id='America/Boise')
    p = c.new_page(); p.set_default_timeout(6000); p.on('pageerror', lambda e: errors.append(str(e)))
    if name != 'index.html': c.add_init_script("for(const [k,v] of Object.entries(%s))if(localStorage.getItem('mealRotationTestSandboxV1:'+k)===null)localStorage.setItem('mealRotationTestSandboxV1:'+k,v)" % json.dumps(sample['data']))
    p.goto(base + name); p.wait_for_timeout(700)
    ev = (lambda code: p.evaluate('s=>inApp(s)', code)) if name != 'index.html' else p.evaluate
    wait = lambda ms=250: p.wait_for_timeout(ms); shot = lambda n: p.screenshot(path=str(OUT / f'{tag}-{n}.png'))
    if name == 'index.html': ev('quickStartSampleWeek()'); wait(900); sample.setdefault('data', ev('captureBackupStorage()'))
    no = p.get_by_text('Not now', exact=True); no.count() and no.first.click()
    go = lambda d: (p.evaluate('document.activeElement?.blur()'), wait(), p.locator(f'[data-destination={d}]').tap(), wait(400)); go('grocery')
    bar, clear, line = p.get_by_role('searchbox', name='Search groceries'), p.get_by_role('button', name='Clear search'), p.locator('.grocery-filter-line')
    rows = lambda: p.evaluate("()=>[...document.querySelectorAll('.master-grocery-list .master-grocery-item')].filter(r=>r.offsetParent&&!r.closest('.grocery-merged-items')).map(r=>(r.querySelector('.grocery-ingredient-name,.manual-grocery-text>span')||r).textContent.replace(/ \\(\\d+\\)$/,'').toLowerCase())")
    heads = lambda: p.evaluate("()=>[...document.querySelectorAll('.master-grocery-list .grocery-fold-name,.master-grocery-list .grocery-meal-title')].map(x=>x.textContent)")
    typed = lambda q: (bar.fill(q), wait())
    more = lambda: (p.get_by_role('button', name='More grocery options').tap(), wait(400)); menu = lambda n: (more(), p.get_by_role('button', name=n, exact=True).tap(), wait(700))
    fold = lambda: (p.evaluate("()=>[...document.querySelectorAll('.grocery-fold-toggle')].find(b=>/Meat/.test(b.textContent)).scrollIntoView({block:'center'})"), wait(), p.locator('.grocery-fold-toggle', has_text='Meat').tap())
    everything, sections = rows(), heads(); assert len(everything) > 12 and not clear.is_visible() and line.is_hidden() and not p.locator('.grocery-choose-meals').count(); shot('bar')
    typed('chicken'); hit = rows(); assert hit and all('chicken' in r for r in hit) and len(hit) == sum('chicken' in r for r in everything) and heads() == ['Meat & seafood'], (hit, heads()); assert clear.is_visible(); shot('found')
    typed('CHICKEN thigh'); assert len(rows()) == 1; typed('thighs chicken'); assert len(rows()) == 1
    typed('zzz'); assert not rows() and p.get_by_text('No groceries match.').is_visible(); shot('none')
    clear.tap(); wait(); assert rows() == everything and heads() == sections and bar.input_value() == ''
    typed('prod'); assert heads()[0] == 'Produce' and len(rows()) >= 5; bar.press('Escape'); wait(); assert rows() == everything
    typed('   '); assert rows() == everything; typed('')
    # folded sections open while searching and are folded again after it
    fold(); wait(); shot('fold'); assert not any('chicken' in r for r in rows()), (rows(), ev('grocerySearch+JSON.stringify([...collapsedGroceryMeals])')); typed('chicken'); assert rows() == hit
    fold(); wait(); assert rows() == hit; typed(''); assert not any('chicken' in r for r in rows()); fold(); wait(); assert rows() == everything
    # ticking while searching, checked items are found though they are hidden
    typed('chicken'); p.locator('.master-grocery-item input[type=checkbox]:visible').first.tap(); wait(400); assert len(rows()) == len(hit) and bar.input_value() == 'chicken' and p.locator('.master-grocery-item input:checked').count() == 1
    p.locator('.grocery-hide-checked').tap(); wait(400); assert len(rows()) == len(hit) and bar.input_value() == 'chicken'
    typed(''); assert len(rows()) == len(everything) - 1; typed('chicken'); assert len(rows()) == len(hit); typed(''); p.locator('.grocery-hide-checked').tap(); wait(400)
    typed('chicken'); ev('undo()') if ev("typeof undo==='function'") else p.locator('#undo').tap(); wait(500); assert bar.input_value() == 'chicken' and not p.locator('.master-grocery-item input:checked').count() and rows() == hit
    more(); off = lambda n: p.get_by_role('button', name=n, exact=True).is_disabled(); assert off('Select all') and off('Deselect all') and off('Expand all') and off('Collapse all') and p.locator('.more-option-label').first.inner_text() == 'Filter meals'; p.go_back(); wait(400)
    # a hold edits, a drag among results does nothing
    box = p.locator('.master-grocery-item:visible').first.bounding_box(); order = ev('JSON.stringify(groceryShop())'); x, y = box['x'] + 90, box['y'] + 20
    p.mouse.move(x, y); p.mouse.down(); wait(900); p.mouse.move(x, y + 50, steps=6); wait(200); p.mouse.move(x, y + 60); p.mouse.up(); wait(300); assert ev('JSON.stringify(groceryShop())') == order and not p.locator('.master-group-dragging,[role=dialog]').count() and rows() == hit
    p.mouse.move(x, y); p.mouse.down(); wait(900); p.mouse.up(); wait(400); assert p.locator('[role=dialog]').count() == 1; p.go_back(); wait(400); assert bar.input_value() == 'chicken'
    # printing prints the whole list
    assert ev("(()=>{const n=l=>l.flatMap(x=>x.sections).flatMap(s=>s.items).length,a=n(printShopLists('current')),q=grocerySearch;grocerySearch='';const b=n(printShopLists('current'));grocerySearch=q;return a===b&&a>10&&q==='chicken'})()")
    # by meal: a meal's name finds all of it; + and leaving the page clear the search
    menu('Group by meal'); assert any('chicken' in r for r in rows()) and len(rows()) < len(everything), rows()  # a meal called chicken shows all it needs
    typed(''); full = heads(); word = full[0].split()[0]; typed(word); assert full[0] in heads() and len(rows()) >= 3; shot('by-meal')
    typed(''); assert heads() == full; menu('Show as one list')
    typed('chicken'); bar.press('Enter'); wait(300); p.locator('.add-recipe-fab').tap(); wait(400); p.locator('.manual-grocery-field').last.fill('Paper towels'); p.get_by_role('button', name='Save grocery item').tap(); wait(500); assert bar.input_value() == '' and 'paper towels' in rows()
    typed('towel'); assert rows() == ['paper towels']; go('groups'); go('grocery'); assert bar.input_value() == '' and len(rows()) == len(everything) + 1
    # store tabs: the search stays
    ev("(()=>{const s=groceryShop();saveGroceryShop({...s,stores:{...s.stores,list:[{id:'store-0',name:'WinCo'},{id:'store-1',name:'Costco'}]}});render()})()"); wait(300); typed('towel')
    tab = lambda n: (p.locator('.grocery-store-tabs [role=tab]', has_text=n).tap(), wait(300)); tab('All'); assert bar.input_value() == 'towel' and rows() == ['paper towels']; p.locator('.grocery-pick:visible').tap(); typed('chicken'); p.locator('.grocery-pick:visible').first.tap(); wait(); assert p.locator('.unassigned-bulk-count').inner_text() == '2 selected'; shot('picking')
    p.get_by_role('button', name='Stop selecting').tap(); typed(''); assert not p.locator('.grocery-pick:checked').count()
    t, s = p.locator('.grocery-store-tabs').bounding_box(), bar.bounding_box(); assert s['y'] >= t['y'] + t['height'] and s['height'] >= 44 and p.evaluate('document.documentElement.scrollWidth') <= width
    ev("(()=>{const s=groceryShop();saveGroceryShop({...s,stores:{...s.stores,list:[]}});render()})()"); wait(300)
    # Filter meals
    now = rows(); menu('Filter meals'); d = p.get_by_role('dialog', name='Filter meals', exact=True); boxes = d.locator('section label input'); total = boxes.count(); assert total > 2
    boxes.nth(0).uncheck(); boxes.nth(1).uncheck(); d.get_by_role('button', name='Cancel').tap(); wait(300); assert line.is_hidden() and rows() == now
    menu('Filter meals'); boxes.nth(0).uncheck(); boxes.nth(1).uncheck(); d.get_by_role('button', name='Save meal selections').tap(); wait(400)
    text = f'Showing {total - 2} of {total} meals. Clear'; assert line.inner_text().replace('\xa0', ' ') == text, line.inner_text(); assert len(rows()) < len(now); shot('filtered')
    less = rows(); go('top'); go('grocery'); assert line.is_visible() and rows() == less
    line.locator('.groups-facet-edit').tap(); wait(400); assert not boxes.nth(0).is_checked() and boxes.nth(2).is_checked(); boxes.nth(0).check(); d.get_by_role('button', name='Save meal selections').tap(); wait(400); assert f'{total - 1} of {total}' in line.inner_text()
    typed('towel'); assert line.is_visible(); typed(''); line.get_by_role('button', name='Clear', exact=True).tap(); wait(400); assert line.is_hidden() and rows() == now
    p.reload(); wait(900); go('grocery'); assert line.is_hidden() and rows() == now and bar.input_value() == ''
    p.locator('#help').click(); wait(300); help_text = p.locator('[role=dialog]').last.inner_text(); assert all(x in help_text for x in ('Search', 'Filter meals', 'Hide checked')) and 'Choose meals' not in help_text
    assert not errors, errors; c.close(); print('PASS', tag)


if __name__ == '__main__':
    server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(ROOT))); threading.Thread(target=server.serve_forever, daemon=True).start()
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for name in ('index.html', 'meal-rotation-test.html'):
            for width in (360, 320): run(b, f'http://127.0.0.1:{server.server_port}/', name, width)
        b.close()
    server.shutdown()
