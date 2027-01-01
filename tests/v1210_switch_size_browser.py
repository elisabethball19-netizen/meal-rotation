"""S450: every switch is 32 x 19, the size of Hide checked, the select-all ones too; the area that takes a tap stays 44 x 30.
Both app files at 360px. Run: python3 tests/v1210_switch_size_browser.py"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402
sb.fixture.HOOK += '''window.h450={groceries:()=>{const m=meals.find(x=>(x.ingredients||[]).length>1);m.ingredients=['1 cup rice','6 lb pork baby back ribs, cut into 3- to 4-rib sections','2 tbsp olive oil'];persist();openTopIngredientChooser(m)},master:()=>openIngredientMaster(),print:()=>openPrintWeek()};'''
LOOK = '''()=>{const d=[...document.querySelectorAll('[role=dialog],[aria-modal=true],#settingsPanel')].filter(e=>e.getClientRects().length).at(-1),sw=[...d.querySelectorAll('input.preference-switch')].filter(e=>e.getClientRects().length),tri=[...d.querySelectorAll('button>svg[viewBox="-1 0 34 19"]')].filter(e=>e.getClientRects().length);
return {drawn:[...new Set(sw.map(e=>{const t=e.nextElementSibling;return t.offsetWidth+'x'+t.offsetHeight}))],tap:[...new Set(sw.map(e=>e.offsetWidth+'x'+e.offsetHeight))],old:d.querySelectorAll('svg[viewBox="0 0 40 23"]').length,tri:tri.map(e=>{const b=e.firstChild.getBoundingClientRect(),p=e.parentElement;return Math.round(b.width)===31&&Math.round(b.height)===18&&p.offsetWidth>=42&&p.offsetHeight>=40}),wide:document.documentElement.scrollWidth>innerWidth}}'''


def run(b, name):
    c, p, errors, prefix = sb.open_page(b, name); p.set_viewport_size({'width': 360, 'height': 740}); p.wait_for_timeout(300)
    def check(what, tri=0):
        r = p.evaluate(LOOK); assert r['drawn'] == ['32x19'] and r['tap'] == ['44x30'] and not r['old'] and not r['wide'] and len(r['tri']) >= tri and all(r['tri']), (name, what, r)
    p.evaluate('h450.groceries()'); p.wait_for_timeout(300); check('Edit groceries', 1); p.go_back(); p.wait_for_timeout(300)
    p.evaluate('h450.master()'); p.wait_for_timeout(300); p.locator('.ingredient-master-cat-toggle').first.click(); p.wait_for_timeout(200); check('Master grocery list', 1)
    sw = p.locator('.ingredient-master-row input.preference-switch').first; was = sw.is_checked(); box = sw.bounding_box()
    p.mouse.click(box['x'] + 3, box['y'] + 3); p.wait_for_timeout(200); assert sw.is_checked() is not was, 'a tap at the corner of the tap area counts'
    c.close()
    c, p, errors2, prefix = sb.open_page(b, name); p.set_viewport_size({'width': 360, 'height': 740}); p.evaluate('h450.print()'); p.wait_for_timeout(300); check('Print this week'); c.close()
    c, p, errors3, prefix = sb.open_page(b, name); p.set_viewport_size({'width': 360, 'height': 740}); p.click('#settings'); p.wait_for_timeout(300)
    p.evaluate("()=>document.querySelectorAll('#settingsPanel details').forEach(d=>d.open=true)"); p.wait_for_timeout(300); check('Settings')
    c.close(); assert not errors + errors2 + errors3, errors + errors2 + errors3; print('PASS', name)


with sync_playwright() as pw:
    b = pw.chromium.launch()
    for n in ('index.html', 'meal-rotation-test.html'): run(b, n)
    b.close()
