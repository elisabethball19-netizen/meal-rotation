"""v869 (S203): with the phone's share sheet available, Share recipe goes straight to it (v870, her call): navigator.share,
plain section lines, title = recipe name; cancelling does nothing; a failed share copies instead (keeps '## ').
Without navigator.share it copies straight away (share_recipe_browser.py). Shot in /tmp/v869."""
import sys, json; from pathlib import Path; sys.path.insert(0, str(Path(__file__).parent)); Path('/tmp/v869').mkdir(exist_ok=True)
from playwright.sync_api import sync_playwright
src = (Path(__file__).parent / 'share_recipe_browser.py').read_text()
exec(src.split('def run(b, name):')[0].split('"""', 2)[2])
STUB = "window.__shared=[];window.__shareMode='ok';Object.defineProperty(navigator,'share',{configurable:true,value:d=>{window.__shared.push(d);return window.__shareMode==='ok'?Promise.resolve():Promise.reject(Object.assign(new Error('x'),{name:window.__shareMode}))}});Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:t=>{window.__clip=t;return Promise.resolve()},readText:()=>Promise.resolve(window.__clip||'')}});window.__clip=''"
def tap(p):
    p.evaluate("document.querySelectorAll('#aiToast').forEach(e=>e.textContent='')")
    p.locator('#recipeViewer .recipe-more').click(); p.wait_for_timeout(300); p.get_by_role('button', name='Share recipe', exact=True).click(); p.wait_for_timeout(300); p.locator('.more-option-row', has_text='Send as text').click(); p.wait_for_timeout(500)
def run(b, name):
    c, p, errors, _ = sb.open_page(b, name)
    p.evaluate('sh.rich(%s)' % json.dumps(LONG)); saved = p.evaluate('sh.meal()')
    p.evaluate('sh.view()'); p.wait_for_timeout(1200); tools(p); p.evaluate(STUB)
    tap(p)
    assert p.locator('.share-recipe-sheet').count() == 0, 'the sheet (v1063) is gone once picked'
    d = p.evaluate('window.__shared'); assert len(d) == 1 and d[0]['title'] == LONG, d
    t = d[0]['text']; assert '## ' not in t and '\nMarinate\n1. Mix the honey' in t and t.splitlines()[0] == LONG, t
    p.evaluate("window.__shareMode='AbortError'"); tap(p); assert p.evaluate('window.__clip') == '', 'cancel copies nothing'
    p.evaluate("window.__shareMode='NotAllowedError'"); tap(p)
    assert '## Marinate' in p.evaluate('window.__clip') and p.locator('#aiToast').inner_text() == 'Recipe copied. Paste it anywhere.'
    assert p.evaluate('sh.meal()') == saved, 'no data change'
    # the shared (plain) text pasted back into the recipe: report what differs
    p.keyboard.press('Escape'); p.wait_for_timeout(300); p.evaluate('sh.edit()'); p.wait_for_timeout(1000); before = p.evaluate('sh.vals()')
    paste(p, t); diff = p.locator('.whole-import-dialog').count(); print(name, 'plain paste-back differences dialog:', diff, p.locator('.whole-import-dialog').inner_text()[:300] if diff else '')
    assert not errors, errors
    c.close(); print('PASS', name)
with sync_playwright() as pw:
    b = pw.chromium.launch()
    for n in ('index.html', 'meal-rotation-test.html'):
        run(b, n)
    b.close()
