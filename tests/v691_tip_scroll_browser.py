"""v691: hiding/restoring the top tip keeps the row she was on in place."""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402
sb.fixture.HOOK += '''window.h91={open:()=>{const m=meals.find(x=>(x.ingredients||[]).length>1);openTopIngredientChooser(m)}};'''
def run(b, name):
    c, p, errors, prefix = sb.open_page(b, name)
    p.set_viewport_size({'width': 360, 'height': 520}); p.wait_for_timeout(400)
    p.evaluate("h91.open()"); p.wait_for_timeout(300)
    rows = p.locator('.grocery-include-row'); n = rows.count()
    list_box = p.evaluate("(()=>{const r=document.querySelector('.grocery-include-row');let e=r.parentElement;while(e&&getComputedStyle(e).overflowY!=='auto')e=e.parentElement;e.dataset.t='1';return !!e})()")
    def pos(i):
        return p.evaluate("(i)=>{const e=document.querySelector('[data-t]');const r=document.querySelectorAll('.grocery-include-row')[i];return r.getBoundingClientRect().top}", i)
    p.evaluate("document.querySelector('[data-t]').scrollTop=200"); p.wait_for_timeout(100)
    idx = p.evaluate("(()=>{const e=document.querySelector('[data-t]');const rs=[...document.querySelectorAll('.grocery-include-row')];return rs.findIndex(r=>r.getBoundingClientRect().top>=e.getBoundingClientRect().top)})()")
    before = pos(idx)
    p.locator('.grocery-purpose-note .tip-x').click(); p.wait_for_timeout(200)
    st = lambda: p.evaluate("document.querySelector('[data-t]').scrollTop")
    mx = lambda: p.evaluate("(()=>{const e=document.querySelector('[data-t]');return e.scrollHeight-e.clientHeight})()")
    assert abs(pos(idx) - before) < 2 or st() == 0, ('hide', before, pos(idx), st())
    mid = pos(idx)
    # near the top: rows slide (an animation runs) instead of jumping
    p.evaluate("document.querySelector('[data-t]').scrollTop=0"); p.wait_for_timeout(100)
    p.locator('.tip-restore').click(); p.wait_for_timeout(300)
    p.locator('.grocery-purpose-note .tip-x').click()
    assert p.evaluate("document.getAnimations().length") > 0, 'rows slide when the list cannot scroll'
    p.wait_for_timeout(300)
    mid = pos(idx)
    p.locator('.tip-restore').click(); p.wait_for_timeout(200)
    assert abs(pos(idx) - mid) < 2 or st() >= mx() - 1, ('restore', mid, pos(idx), st())
    assert not errors, errors
    c.close(); print('PASS', name)
with sync_playwright() as pw:
    b = pw.chromium.launch()
    for n in ('index.html', 'meal-rotation-test.html'):
        run(b, n)
    b.close()
