"""v899/v900 (her asks 2026-12-21): Meal Groups and Shopping List title rows show + then ⋯, same icons, same box and glyph sizes, same spacing.
Run: python3 tests/v899_header_buttons_browser.py
"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402

MEASURE = '''sel=>[...document.querySelectorAll(sel)].filter(b=>b.offsetParent).map(b=>{const r=b.getBoundingClientRect(),s=b.querySelector('svg').getBoundingClientRect();return {label:b.getAttribute('aria-label'),w:Math.round(r.width),h:Math.round(r.height),glyph:Math.round(s.width),right:Math.round(innerWidth-r.right),pos:[r.left,r.top,s.left,s.top],icon:b.querySelector('svg').innerHTML}})'''


def run(browser, name, width):
    c, p, errors, prefix = sb.open_page(browser, name, width=width)
    rows, titles = {}, {}
    for tab, sel in (('Recipes', '.master-expansion-controls > button'), ('Groceries', '.grocery-title-actions > button:not([hidden])')):
        p.locator('.unified-nav-fab').filter(has_text=tab).first.click(); p.wait_for_timeout(500)
        rows[tab] = p.evaluate(MEASURE, sel)
        p.evaluate('scrollTo(0,0)'); titles[tab] = p.evaluate("(()=>{const r=[...document.querySelectorAll('h2')].find(h=>h.offsetParent).getBoundingClientRect();return [r.left,r.top]})()")
        assert p.evaluate('document.documentElement.scrollWidth') <= width, (tab, width)
    g, s = rows['Recipes'], rows['Groceries']
    assert [b['label'] for b in g] == ['Filter meals', 'Edit a group', 'More options for Recipes'], g  # v912: filter icon first  # v905: the + moved into Edit which group?; the pencil takes its place
    assert [b['label'] for b in s] [-1:] == ['More grocery options'], s  # v1042: the + floats at the bottom right; v1043: the view switch is in the three dots
    for a, b in zip(g[-1:], s[-1:]):
        assert (a['w'], a['h'], a['glyph']) == (b['w'], b['h'], b['glyph']) == (a['w'], 44, 25), (a, b)
        if a['label'] != 'Edit a group': assert a['icon'] == b['icon'], (a, b)
        assert g[0]['w'] == g[0]['h'] == 44 and g[0]['glyph'] == 25, g[0]
        assert a['pos'] == b['pos'], ('v900: same pixels, no jog when switching pages', a, b)
    assert titles['Recipes'] == titles['Groceries'], ('v900: titles on the same pixels', titles)
    assert not errors, errors
    c.close()
    print('PASS', name, width, 'Meal Groups and Shopping List: ⋯ last, 44px buttons, 25px icons')


with sync_playwright() as pw:
    b = pw.chromium.launch()
    for n in ('index.html', 'meal-rotation-test.html'):
        for w in (320, 360, 412):
            run(b, n, w)
    b.close()
