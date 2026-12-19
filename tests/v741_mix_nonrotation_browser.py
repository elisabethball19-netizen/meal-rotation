"""v741 fix: a Mix it up group whose automatic rotation is OFF (e.g. Veggies) still picks a side instead of
'Choose a replacement for this side group'. Run: python3 tests/v741_mix_nonrotation_browser.py"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import group_editing_batch121_browser as t  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402
src = (Path(__file__).parent / 'completion121_browser.py').read_text()
t.base.HOOK += src.split("t.base.HOOK+='''")[1].split("'''")[0]
t.base.HOOK += "window.h741n={picker:()=>sidePickerGroups(),off:c=>{const k='mealRotationGroupRotationV1',v=JSON.parse(localStorage.getItem(k)||'{}');v[groupIdentity(c)]=false;localStorage.setItem(k,JSON.stringify(v))},rot:c=>groupUsesRotation(c)};"
with sync_playwright() as pw:
    b = pw.chromium.launch()
    for name in ['index.html', 'meal-rotation-test.html']:
        c, p, e, prefix = t.setup(b, name); p.set_viewport_size({'width': 360, 'height': 740})
        p.evaluate('complete121.long()'); p.add_style_tag(content='#aiToast{display:none!important}')
        cat = p.evaluate('h741n.picker()[0]'); p.evaluate('c=>h741n.off(c)', cat)
        assert p.evaluate('c=>h741n.rot(c)', cat) is False, 'rotation off'
        r = t.row(p, 100); r.scroll_into_view_if_needed(); t.inline(p, 100); r = t.row(p, 100); p.wait_for_timeout(300)
        r.locator('.group-sides-box').get_by_role('button', name='Add side', exact=True).click(); p.wait_for_timeout(300)
        dlg = p.get_by_role('dialog').last; p.wait_for_timeout(200)  # v860 (D21): no Mix it up tab, groups have tick boxes
        dlg.locator('.master-category-card[data-group=\"%s\"] .serving-tick-head input' % cat).check(); p.wait_for_timeout(200)
        dlg.get_by_role('button', name='Add selected side').click(); p.wait_for_timeout(500)
        txt = p.locator('body').inner_text()
        assert 'Choose a replacement for this side group' not in txt, 'error still shown'
        assert not e, e
        c.close(); print('PASS', name, flush=True)
