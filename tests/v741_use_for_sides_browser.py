"""v741 (S73/S74): Mix it up list keeps a fixed order when ticking; the group editor's 'Use for sides' switch decides which groups
both Add side tabs list. Run: python3 tests/v741_use_for_sides_browser.py"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import group_editing_batch121_browser as t  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402
src = (Path(__file__).parent / 'completion121_browser.py').read_text()
t.base.HOOK += src.split("t.base.HOOK+='''")[1].split("'''")[0]
t.base.HOOK += "window.h741={live:()=>{for(const m of meals)if(sidePickerGroups().includes(m.cat)&&m.id!==100){m.rotation=true;m.recipeStatus='rotation'}persist();render()},names:()=>[...document.querySelectorAll('.serving-add-dialog .serving-tick-head strong')].map(x=>x.textContent),picker:()=>sidePickerGroups(),set:()=>JSON.parse(localStorage.getItem(SIDE_GROUPS_KEY)||'null'),other:()=>cats.find(c=>!sidePickerGroups().includes(c)&&meals.some(m=>m.cat===c)&&!isSpiceMixGroupName(c)),sv:(c,on)=>saveMealGroupSettings(c,c,groupUsesRotation(c),autoMoveGroupOn(c),on),id:c=>groupIdentity(c,true)};"
with sync_playwright() as pw:
    b = pw.chromium.launch()
    for name in ['index.html', 'meal-rotation-test.html']:
        c, p, e, prefix = t.setup(b, name); p.set_viewport_size({'width': 360, 'height': 740})
        p.evaluate('complete121.long()'); p.evaluate('h741.live()')  # v860: the tick list shows only groups with recipes to pick
        p.add_style_tag(content='#aiToast{display:none!important}')
        r = t.row(p, 100); r.scroll_into_view_if_needed(); t.inline(p, 100); r = t.row(p, 100); p.wait_for_timeout(300)
        r.locator('.group-sides-box').get_by_role('button', name='Add side', exact=True).click(); p.wait_for_timeout(300)
        dlg = p.get_by_role('dialog').last; p.wait_for_timeout(200)  # v860 (D21): no Mix it up tab, groups have tick boxes
        before = p.evaluate('h741.names()'); assert before, 'Mix it up lists groups'
        picked = p.evaluate('h741.picker().length'); assert len(before) == picked, (before, picked)
        dlg.locator('.serving-tick-head input').nth(len(before) - 1).check(); p.wait_for_timeout(200)
        assert p.evaluate('h741.names()') == before, 'ticking must not reorder the list'
        p.keyboard.press('Escape'); p.wait_for_timeout(200)
        cat = p.evaluate('h741.other()')
        assert cat, 'a non-side group exists'
        p.evaluate("c=>h741.sv(c,true)", cat)
        assert cat in p.evaluate('h741.picker()'), 'switch on adds the group'
        assert p.evaluate('h741.set()')[p.evaluate("c=>h741.id(c)", cat)] is True
        p.evaluate("c=>h741.sv(c,false)", cat)
        assert cat not in p.evaluate('h741.picker()'), 'switch off removes it'
        assert not e, e
        c.close(); print('PASS', name, flush=True)
