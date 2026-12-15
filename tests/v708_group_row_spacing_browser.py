"""v708 (S15): in an open Meal Groups row, Last cooked sits with the time line and apart from the action buttons; open icon after a linked recipe's name."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import group_editing_batch121_browser as t  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402
src = (Path(__file__).parent / 'completion121_browser.py').read_text()
t.base.HOOK += src.split("t.base.HOOK+='''")[1].split("'''")[0]
t.base.HOOK += '''window.h108={times:()=>{const m=meals.find(x=>x.id===100);m.prep='15';m.cook='30';m.total='45'}};'''
with sync_playwright() as pw:
    b = pw.chromium.launch()
    for name in ['index.html', 'meal-rotation-test.html']:
        c, p, e, prefix = t.setup(b, name); p.set_viewport_size({'width': 360, 'height': 740})
        p.evaluate('complete121.long()'); p.evaluate('h108.times()')
        r = t.row(p, 100); r.scroll_into_view_if_needed(); t.inline(p, 100); r = t.row(p, 100); p.wait_for_timeout(400)
        g = r.evaluate("""r=>{const q=s=>r.querySelector(s),R=e=>e.getBoundingClientRect(),lk=q('.group-sides-box button.inline-side-name')/* v740 (O15): the open row lists sides in the Sides box */;return {a:Math.round(R(q('.group-last-cooked')).top-R(q('.times')).bottom),b:Math.round(R(q('.group-inline-actions')).top-R(q('.group-last-cooked')).bottom),mask:getComputedStyle(lk,'::after').webkitMaskImage||getComputedStyle(lk,'::after').maskImage,w:getComputedStyle(lk,'::after').width,over:r.scrollWidth-r.clientWidth}}""")
        assert g['a'] <= 3 and g['b'] >= 8, g
        assert 'svg' not in g['mask'] and g['w'] != '14px', g  # v741 (S71): no open-recipe icon after side names
        assert g['over'] <= 0, g
        c.close(); print('PASS', name, g, flush=True)
    b.close()
