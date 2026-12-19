"""v869 (S203): with the phone's share sheet available, Share recipe opens a small sheet: Send to an app (navigator.share,
plain section lines, title = recipe name; cancelling does nothing; a failed share copies instead) and Copy recipe (keeps '## ').
Without navigator.share it copies straight away (share_recipe_browser.py). Shot in /tmp/v869."""
import sys, json; from pathlib import Path; sys.path.insert(0, str(Path(__file__).parent)); Path('/tmp/v869').mkdir(exist_ok=True)
from playwright.sync_api import sync_playwright
src = (Path(__file__).parent / 'share_recipe_browser.py').read_text()
exec(src.split('def run(b, name):')[0].split('"""', 2)[2])
STUB = "window.__shared=[];window.__shareMode='ok';Object.defineProperty(navigator,'share',{configurable:true,value:d=>{window.__shared.push(d);return window.__shareMode==='ok'?Promise.resolve():Promise.reject(Object.assign(new Error('x'),{name:window.__shareMode}))}});Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:t=>{window.__clip=t;return Promise.resolve()},readText:()=>Promise.resolve(window.__clip||'')}});window.__clip=''"
def sheet(p):
    p.evaluate("document.querySelectorAll('#aiToast').forEach(e=>e.textContent='')")
    p.get_by_role('button', name='Share recipe').click(); p.wait_for_timeout(500)
    return p.locator('.share-recipe-sheet')
def run(b, name):
    c, p, errors, _ = sb.open_page(b, name)
    p.evaluate('sh.rich(%s)' % json.dumps(LONG)); saved = p.evaluate('sh.meal()')
    p.evaluate('sh.view()'); p.wait_for_timeout(1200); tools(p); p.evaluate(STUB)
    s = sheet(p); assert s.count() == 1 and s.is_visible()
    rows = s.locator('.more-option-row').all_inner_texts(); assert [r.strip() for r in rows] == ['Send to an app', 'Copy recipe'], rows
    top = p.evaluate("(()=>{const s=document.querySelector('.share-recipe-sheet'),r=s.getBoundingClientRect();return document.elementFromPoint(r.left+r.width/2,r.top+r.height/2)?.closest('.share-recipe-sheet')!==null})()")
    assert top, 'sheet above the recipe view'
    p.screenshot(path='/tmp/v869/%s-sheet.png' % name)
    s.get_by_role('button', name='Send to an app').click(); p.wait_for_timeout(500)
    d = p.evaluate('window.__shared'); assert len(d) == 1 and d[0]['title'] == LONG, d
    t = d[0]['text']; assert '## ' not in t and '\nMarinate\n1. Mix the honey' in t and t.splitlines()[0] == LONG, t
    assert p.locator('.share-recipe-sheet').count() == 0
    # cancel in the share sheet: nothing else happens
    p.evaluate("window.__shareMode='AbortError'"); sheet(p).get_by_role('button', name='Send to an app').click(); p.wait_for_timeout(500)
    assert p.evaluate('window.__clip') == '' , 'cancel copies nothing'
    # a failed share copies instead
    p.evaluate("window.__shareMode='NotAllowedError'"); sheet(p).get_by_role('button', name='Send to an app').click(); p.wait_for_timeout(500)
    assert '## Marinate' in p.evaluate('window.__clip') and p.locator('#aiToast').inner_text() == 'Recipe copied. Paste it anywhere.'
    # Copy recipe keeps '## '
    p.evaluate("window.__clip=''"); sheet(p).get_by_role('button', name='Copy recipe').click(); p.wait_for_timeout(500)
    assert '## Marinate' in p.evaluate('window.__clip')
    # Close (X) closes the sheet (Back over recipe-view sheets is logged as S219, same as the Ask AI sheet)
    sheet(p); p.locator('.share-recipe-sheet button[aria-label="Close share options"]').click(); p.wait_for_timeout(400); assert p.locator('.share-recipe-sheet').count() == 0 and p.locator('#recipeViewer').is_visible()
    assert p.evaluate('sh.meal()') == saved, 'no data change'
    assert not errors, errors
    c.close(); print('PASS', name)
with sync_playwright() as pw:
    b = pw.chromium.launch()
    for n in ('index.html', 'meal-rotation-test.html'):
        run(b, n)
    b.close()
