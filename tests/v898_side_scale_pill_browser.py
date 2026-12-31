"""v898 (her ask 2026-12-21): a scaled side shows the same ×2 pill as its main recipe, on the week card's Sides box and the
Meal Groups row's Sides box; the pill follows the main recipe, a pairing size, Undo, and opens the side's Scale window.
Run: python3 tests/v898_side_scale_pill_browser.py (360px shots in /tmp/v898)"""
import os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
_src = (Path(__file__).parent / 'v826_scale_window_browser.py').read_text().split("with sync_playwright() as pw:")[0]
exec(_src.split("OUT = Path")[0] + "\n".join(_src.split("OUT = Path")[1].splitlines()[1:]))  # its hooks and helpers (dlg, sw, apply, ev)
t.base.HOOK += '''window.h898={longSide:()=>{meals.find(m=>m.id===201).name='Garlicky roasted green beans with toasted almonds and lemon zest';persist();return true},home:()=>{showTop=true;allMealsActive=false;groceryTabActive=false;rotationWeekOffset=0;render();return true}};'''
OUT = Path(os.environ.get('V897_OUT', '/tmp/v898')); OUT.mkdir(parents=True, exist_ok=True)
def dlg(p): return p.locator('.recipe-scale-window').last
def home(p): p.evaluate('h898.home()'); p.wait_for_timeout(300)
def card(p, day): return p.locator('.plan-meal-card').filter(has_text=day).first
def open_card(p, day):
    c = card(p, day)
    if 'plan-card-expanded' not in (c.get_attribute('class') or ''): c.locator('.meal-actions-toggle').first.click(); p.wait_for_timeout(400)
    return card(p, day)
def pill(scope): return scope.locator('.inline-side-row .inline-side-scale-badge')

with sync_playwright() as pw:
    b = pw.chromium.launch()
    for name in ['index.html', 'meal-rotation-test.html']:
        tag = name.split('.')[0]
        c, p, e, prefix = t.setup(b, name); p.set_viewport_size({'width': 360, 'height': 740})
        p.evaluate('complete121.long()'); p.add_style_tag(content='#aiToast{display:none!important}')
        p.evaluate('h898.longSide()')
        home(p)
        # 1x: no pill
        cd = open_card(p, 'THU'); assert cd.locator('.inline-side-row').count() == 1 and pill(cd).count() == 0, 'no pill at 1x'
        # main recipe x2 this week: side follows, pill x2 beside the main x2
        p.evaluate('h826.setParent(2)'); home(p); cd = open_card(p, 'THU')
        assert pill(cd).inner_text() == '×2' and cd.locator('.plan-scale-badge:not(.inline-side-scale-badge)').inner_text() == '×2'
        assert pill(cd).get_attribute('aria-label') == 'Scaled 2 times. Change scale'
        m = cd.evaluate('c=>{const a=c.querySelector(".plan-scale-badge:not(.inline-side-scale-badge)"),s=c.querySelector(".inline-side-scale-badge"),n=s.closest(".inline-side-heading").querySelector(".inline-side-name"),box=s.closest(".inline-sides-box,.serving-sides-box,.inline-side-rows").getBoundingClientRect(),k=s.getBoundingClientRect(),nk=n.getBoundingClientRect(),cs=getComputedStyle(s),ca=getComputedStyle(a);return {fs:[cs.fontSize,ca.fontSize],fw:[cs.fontWeight,ca.fontWeight],bg:[cs.backgroundColor,ca.backgroundColor],col:[cs.color,ca.color],rad:[cs.borderRadius,ca.borderRadius],h:[k.height,a.getBoundingClientRect().height],inside:k.right<=box.right+0.5,afterName:k.left>=nk.right-0.5,firstLine:k.top-nk.top}}')
        print(tag, m)
        assert m['bg'][0] == m['bg'][1] and m['col'][0] == m['col'][1] and m['fw'][0] == m['fw'][1] and m['fs'][0] == m['fs'][1] and abs(m['h'][0] - m['h'][1]) < 1 and m['inside'] and m['afterName'] and 0 <= m['firstLine'] < 16, m
        cd.locator('.inline-side-row').first.scroll_into_view_if_needed(); p.screenshot(path=str(OUT / (tag + '-1-week-card-x2.png')))
        # an opened side keeps the pill, before the remove X
        cd.locator('.inline-side-row .side-arrow-toggle').first.click(); p.wait_for_timeout(400); cd = card(p, 'THU')
        order = cd.locator('.inline-side-heading').first.evaluate('h=>[...h.children].map(x=>x.classList.contains("inline-side-scale-badge")?"pill":x.classList.contains("inline-side-trash")?"x":x.classList.contains("inline-side-name")?"name":"arrow")')
        assert order == ['arrow', 'name', 'pill', 'x'], order
        cd.locator('.inline-side-row').first.scroll_into_view_if_needed(); p.screenshot(path=str(OUT / (tag + '-2-side-open.png')))
        # tapping the pill opens the side's Scale window, following its parent; Cancel and Back change nothing
        h0 = ev(p, 'h826.hist()')
        pill(cd).click(); p.wait_for_timeout(300)
        assert dlg(p).count() == 1 and 'Scale Garlicky' in dlg(p).inner_text() and sw(p, 'Scale to parent recipe').is_checked()
        dlg(p).get_by_role('button', name='3×', exact=True).click(); dlg(p).get_by_role('button', name='Cancel').click(); p.wait_for_timeout(300)
        assert ev(p, 'h826.hist()') == h0 and pill(card(p, 'THU')).inner_text() == '×2'
        pill(card(p, 'THU')).click(); p.wait_for_timeout(300); p.go_back(); p.wait_for_timeout(400)
        assert dlg(p).count() == 0 and ev(p, 'h826.hist()') == h0 and pill(card(p, 'THU')).inner_text() == '×2', 'Back cancels'
        # a size set on the side: pill shows it; Undo/Redo redraw it
        pill(card(p, 'THU')).click(); p.wait_for_timeout(300); apply(p, label='1½×')
        assert ev(p, "h826.m(201,'Thursday',true)") == 1.5 and pill(card(p, 'THU')).inner_text() == '×1½'
        p.locator('#undo').click(); p.wait_for_timeout(400); assert pill(card(p, 'THU')).inner_text() == '×2', 'Undo'
        p.locator('#redo').click(); p.wait_for_timeout(400); assert pill(card(p, 'THU')).inner_text() == '×1½', 'Redo'
        # side set back to 1x: no pill, while the main recipe stays x2
        pill(card(p, 'THU')).click(); p.wait_for_timeout(300); apply(p, label='1×')
        assert pill(card(p, 'THU')).count() == 0 and card(p, 'THU').locator('.plan-scale-badge').count() == 1
        p.locator('#undo').click(); p.wait_for_timeout(400)
        # the other planned day of the same recipe (1x) shows no side pill
        cs = open_card(p, 'SUN'); assert cs.locator('.inline-side-row').count() == 1 and pill(cs).count() == 0, 'Sunday stays 1x'
        # a remembered pairing size (all weeks) shows on both days
        pill(open_card(p, 'THU')).click(); p.wait_for_timeout(300); apply(p, label='3×', week=False)
        assert ev(p, 'h826.pair(100,201)') == 3
        assert pill(open_card(p, 'THU')).inner_text() == '×3' and pill(open_card(p, 'SUN')).inner_text() == '×3'
        # Next week: the pairing size shows there too
        p.locator('[data-meals-tab="1"]').click(); p.wait_for_timeout(500)
        cards = p.locator('.plan-meal-card').filter(has_text='Slow roasted')
        if cards.count():
            n = cards.first
            if 'plan-card-expanded' not in (n.get_attribute('class') or ''): n.locator('.meal-actions-toggle').first.click(); p.wait_for_timeout(400)
            n = p.locator('.plan-meal-card').filter(has_text='Slow roasted').first
            print(tag, 'next week side pill:', pill(n).all_inner_texts())
            assert pill(n).all_inner_texts() == ['×3'], pill(n).all_inner_texts()
            n.locator('.inline-side-row').first.scroll_into_view_if_needed(); p.screenshot(path=str(OUT / (tag + '-3-next-week.png')))
        else: print(tag, 'recipe not planned next week; skipped')
        p.locator('.rotation-week-controls [role=tab]', has_text='This week').click(); p.wait_for_timeout(400)
        # Meal Groups row Sides box
        p.evaluate('group121.open()'); p.wait_for_timeout(300)
        t.inline(p, 100) if t.row(p, 100).locator('.group-inline-actions').count() == 0 else None; p.wait_for_timeout(300)
        r = t.row(p, 100); assert pill(r).inner_text() == '×3', 'Meal Groups shows the pairing size'
        r.locator('.inline-side-row').first.scroll_into_view_if_needed(); p.screenshot(path=str(OUT / (tag + '-4-groups.png')))
        pill(r).click(); p.wait_for_timeout(300); apply(p, follow=True)
        r = t.row(p, 100); base100 = ev(p, 'h826.base(100)')
        assert ev(p, 'h826.pair(100,201)') is None
        print(tag, 'groups after follow: base', base100, 'pill', pill(r).all_inner_texts())
        assert (pill(r).count() == 0) == (base100 == 1)
        bad = [x for x in e if 'Error' in str(x)]; assert not bad, bad
        assert ev(p, 'h826.valid()') is True
        print(tag, 'PASS')
    b.close()
print('PASS v898')
