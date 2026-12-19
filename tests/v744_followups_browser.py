"""v744 follow-ups (S78 indent, S79 dots, S80 auto-move switch, S82/S83 Mix it up line, S84 no Sides box on side groups,
S88/S89 weekday dialog). Meal Groups part. Run: python3 tests/v744_followups_browser.py (360px shots in /tmp/v744)"""
import os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import group_editing_batch121_browser as t  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402
src = (Path(__file__).parent / 'completion121_browser.py').read_text()
t.base.HOOK += src.split("t.base.HOOK+='''")[1].split("'''")[0]
t.base.HOOK += "window.h744={sv:(c,on)=>saveMealGroupSettings(c,c,groupUsesRotation(c),autoMoveGroupOn(c),on),cat:id=>meals.find(x=>x.id===id).cat,rotOff:c=>{const k='mealRotationGroupRotationV1',v=JSON.parse(localStorage.getItem(k)||'{}');v[groupIdentity(c,true)]=false;localStorage.setItem(k,JSON.stringify(v))},edit:c=>openMasterCategoryEditMenu(c),day:()=>openRecurringDayEditor('Wednesday'),side:()=>{const s=meals.find(x=>x.id===201);s.name='Garlicky Roasted Green Beans with Toasted Almonds and Lemon Zest';persist()},long:()=>{const m=meals.find(x=>x.id===100);m.prep='20';m.cook='45';m.total='65';m.marinate='12h-24h';persist()}};"
OUT = Path('/tmp/v744'); OUT.mkdir(exist_ok=True)
LEFT = 'e=>{const r=e.getBoundingClientRect();return r.left}'
with sync_playwright() as pw:
    b = pw.chromium.launch()
    for name in ['index.html', 'meal-rotation-test.html']:
        tag = name.split('.')[0]
        c, p, e, prefix = t.setup(b, name); p.set_viewport_size({'width': 360, 'height': 740})
        p.evaluate('complete121.long()'); p.evaluate('h744.side()'); p.evaluate('h744.long()')
        p.add_style_tag(content='#aiToast{display:none!important}')
        r = t.row(p, 100); r.scroll_into_view_if_needed(); t.inline(p, 100); r = t.row(p, 100); p.wait_for_timeout(300)
        # S79: a dot between the times; main meal times line.
        segs = r.locator('.times .time-segment'); assert segs.count() >= 3, segs.count()
        dots = segs.evaluate_all("els=>els.map(e=>getComputedStyle(e,'::before').content)"); assert all(d != 'none' for d in dots), dots
        col = lambda sel: r.locator(sel).first.evaluate('e=>{const c=getComputedStyle(e);return c.color+" "+c.fontSize}')
        assert col('.times .time-segment') == col('.meal-options-last-cooked'), (col('.times .time-segment'), col('.meal-options-last-cooked'))
        p.screenshot(path=str(OUT / (tag + '-1-row-times.png')))
        box = r.locator('.group-sides-box'); box.locator('.side-arrow-toggle').first.click(); p.wait_for_timeout(400)
        r = t.row(p, 100); box = r.locator('.group-sides-box'); body = box.locator('.inline-side-body')
        # S78: Last cooked, the times and the first icon line up under the side's name.
        nm = box.locator('.inline-side-name').first.evaluate(LEFT)
        for label, sel in [('details', '.plan-side-details'), ('last cooked', '.group-last-cooked'), ('first icon', '.side-action-grid>button svg')]:
            x = body.locator(sel).first.evaluate(LEFT); assert abs(x - nm) <= 3, (label, x, nm)
        p.wait_for_timeout(500)  # S210: measure after the side finishes opening (mid-animation the name sat 5px lower)
        ctr = lambda sel: box.locator(sel).first.evaluate('e=>{const b=e.getBoundingClientRect();return (b.top+b.bottom)/2}')
        top = box.locator('.inline-side-name').first.evaluate('e=>e.getBoundingClientRect().top')
        for sel in ('.side-arrow-toggle svg', '.inline-side-trash svg'): assert abs(ctr(sel) - (top + 21)) <= 3, ('icon on the name first line', sel, ctr(sel), top + 21)
        mt = r.locator('.master-category-meal-name').first.evaluate('e=>e.getBoundingClientRect().top'); chev = r.locator('.group-recipe-toggle svg').first.evaluate('e=>{const b=e.getBoundingClientRect();return (b.top+b.bottom)/2}')
        assert chev - mt <= 17, ('main row chevron on the first line', chev - mt)
        p.wait_for_timeout(600)  # alignRowChecks runs on an animation frame
        both = r.evaluate('e=>{const c=e.querySelector(".recipe-bulk-check").getBoundingClientRect(),v=e.querySelector(".group-recipe-toggle svg").getBoundingClientRect();return [(c.top+c.bottom)/2,(v.top+v.bottom)/2]}'); chk, chev2 = both
        assert abs(chk - chev2) <= 1.0, ('checkbox lines up with the chevron', chk, chev2)
        over = r.evaluate('r=>{const w=r.getBoundingClientRect().right;return [...r.querySelectorAll("*")].filter(e=>e.getBoundingClientRect().right>w+0.5).map(e=>e.className+":"+Math.round(e.getBoundingClientRect().right-w))}'); assert not over, over
        body.scroll_into_view_if_needed(); p.screenshot(path=str(OUT / (tag + '-2-side-open.png')))
        # a dot never starts a wrapped line: at 280px the times wrap and the first segment on each line has its dot clipped away
        p.set_viewport_size({'width': 280, 'height': 740}); p.wait_for_timeout(300)
        wrapped = r.locator('.times').first.evaluate("el=>{const fl=el.querySelector('.time-flow'),segs=[...fl.children].filter(s=>s.classList.contains('time-segment')),box=el.getBoundingClientRect();return segs.map(s=>{const q=s.getBoundingClientRect();return [Math.round(q.top),Math.round(q.left-box.left)]})}")
        tops = {w[0] for w in wrapped}
        for top in tops:
            first = min(w[1] for w in wrapped if w[0] == top); assert first <= 0, ('first segment on a line sits in the clipped margin', wrapped)
        p.screenshot(path=str(OUT / (tag + '-3-times-wrap-280.png'))); p.set_viewport_size({'width': 360, 'height': 740}); p.wait_for_timeout(200)
        # S84: a recipe in a group used for sides shows no Sides box.
        cat = p.evaluate('h744.cat(100)'); p.evaluate('c=>h744.sv(c,true)', cat); p.wait_for_timeout(300)
        r = t.row(p, 100)
        if r.count() == 0 or r.locator('.group-sides-box').count():
            t.inline(p, 100); r = t.row(p, 100); p.wait_for_timeout(300)
        assert r.locator('.group-sides-box').count() == 0, 'side group: no Sides box'
        p.evaluate('c=>h744.sv(c,false)', cat)
        # S80: auto-move switch muted and disabled when the group is not used for weekly meals; the saved value stays.
        p.evaluate('c=>h744.rotOff(c)', cat); p.evaluate('c=>h744.edit(c)', cat); p.wait_for_timeout(400)
        dlg = p.get_by_role('dialog').last
        sw = dlg.locator('.group-auto-move-option input'); assert sw.is_disabled(), 'auto-move switch disabled'
        assert 'settings-option-disabled' in dlg.locator('.group-auto-move-option').get_attribute('class')
        p.screenshot(path=str(OUT / (tag + '-4-edit-group.png'))); p.keyboard.press('Escape'); p.wait_for_timeout(200)
        # S88/S89: weekday dialog: static order and a closable note.
        if p.get_by_role('dialog').count(): p.get_by_role('dialog').last.get_by_role('button', name='Cancel').click()
        p.evaluate('h744.day()'); p.wait_for_timeout(500)
        d = p.get_by_role('dialog').last
        order = lambda: d.locator('.recurring-group-row label').all_inner_texts()
        before = order(); assert len(before) >= 3, before
        d.locator('.recurring-group-row input').nth(2).check(); p.wait_for_timeout(250)
        assert order() == before, ('ticking must not reorder', before, order())
        tip = d.locator('.tip-line'); assert tip.count() == 1 and tip.locator('.tip-x').count() == 1, 'closable note'
        p.screenshot(path=str(OUT / (tag + '-5-weekday-dialog.png')))
        gaps = d.evaluate('d=>{const P=d.children[0],k=[...P.children].filter(e=>e.getBoundingClientRect().height>0).map(e=>e.getBoundingClientRect());return [k[1].top-k[0].bottom,k[2].top-k[1].bottom]}')
        assert max(gaps) <= 14, ('S98 white space around the note', gaps)
        tip.locator('.tip-x').click(); p.wait_for_timeout(200); assert tip.is_hidden(), 'note closed'
        t0 = d.evaluate('d=>{const s=d.querySelector("strong"),r=d.querySelector(".tip-restore").getBoundingClientRect(),b=document.createRange();b.selectNodeContents(s);const q=[...b.getClientRects()].pop();return [q.right,r.left,r.width]}')
        assert t0[2] > 0 and t0[0] <= t0[1] - 2, ('S96 info icon clear of the title', t0)
        assert not [x for x in e if 'Failed to load resource' not in x], e
        c.close(); print('PASS', name, flush=True)
