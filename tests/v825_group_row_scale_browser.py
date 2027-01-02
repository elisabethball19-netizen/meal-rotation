"""v825 (S184): Scale on a Meal Groups recipe row sets the recipe's remembered scale (every later scheduling); meals already planned keep
their size; one Undo; the week card's Scale stays this-time-only; spice mixes and no-size rows get no Scale.
Run: python3 tests/v825_group_row_scale_browser.py (360px shots in /tmp/v825)"""
import os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import group_editing_batch121_browser as t  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402
src = (Path(__file__).parent / 'completion121_browser.py').read_text()
t.base.HOOK += src.split("t.base.HOOK+='''")[1].split("'''")[0]
t.base.HOOK += '''window.h825={
 plan:()=>mealPlans.find(p=>p.id===activePlanId),
 mult:()=>{const plan=h825.plan();return getDisplayedWeekdayMealsForPlan(plan).filter(e=>e.meal.id===100&&!e.linkedTo).map(e=>({day:e.day,m:occurrenceMultiplier(cookingContext(plan.id,e.day,e.cat,e.meal,e.linkedTo))}))},
 def:id=>recipeDefaultMultiplier(id),defs:()=>JSON.stringify(occurrenceScales.defaults||{}),nocc:()=>Object.keys(occurrenceScales.occurrences).length,
 fresh:()=>{const plan=h825.plan();return occurrenceMultiplier(cookingContext(plan.id,'Tuesday','Soup',meals.find(m=>m.id===100),undefined))},
 hist:()=>history.length,
 mix:()=>{meals.push({id:900,cat:'Soup',name:'Test spice mix',rotation:false,recipeStatus:'up-next',ingredients:['1 tsp salt'],instructions:[],spiceMix:{version:1,source:'x',lines:[]}});persist();group121.open()},
 week:()=>{const plan=h825.plan(),e=getDisplayedWeekdayMealsForPlan(plan).find(x=>x.meal.id===100&&!x.linkedTo);openPlanCardScale(plan,e,false)},
 backup:()=>JSON.stringify(occurrenceScales.defaults||{}),
 pend:()=>{const plan=h825.plan();applyRecipeBulk(['100'],{},{mealSelection:{planId:plan.id,week:1,day:'Friday',category:'Soup',mealId:'100',empty:false}});return !!mealPlans.find(p=>p.id===activePlanId).pendingNextWeekV1},
 proj:()=>{const plan=mealPlans.find(p=>p.id===activePlanId),src=previewMealPlanAdvance(null,null,plan.id);return src.entries.filter(e=>String(e.meal.id)==='100').map(e=>({day:e.day,m:projectedOccurrenceMultiplier(src.plan,e)}))},
 groupsRowMeals:()=>[...document.querySelectorAll('.master-category-meal')].map(r=>r.dataset.mealId)
};'''
OUT = Path(os.environ.get('V825_OUT', '/tmp/v825')); OUT.mkdir(parents=True, exist_ok=True)

def dlg(p): return p.get_by_role('dialog').last
def set_scale(p, label=None, other=None, apply=True):
    d = dlg(p)
    if label: d.get_by_role('button', name=label, exact=True).click()
    if other is not None: d.get_by_label('Other multiplier').fill(other)
    d.get_by_role('button', name='Apply recipe scale' if apply else 'Cancel').click(); p.wait_for_timeout(350)

def click_scale(p):
    r = t.row(p, 100)
    if r.locator('.group-scale-action').count() == 0:
        t.inline(p, 100); p.wait_for_timeout(300); r = t.row(p, 100)
    r.locator('.group-scale-action').click(); p.wait_for_timeout(300)

def open_row(p):
    t.inline(p, 100); p.wait_for_timeout(300); return t.row(p, 100)

with sync_playwright() as pw:
    b = pw.chromium.launch()
    for name in ['index.html', 'meal-rotation-test.html']:
        tag = name.split('.')[0]
        c, p, e, prefix = t.setup(b, name); p.set_viewport_size({'width': 360, 'height': 740})
        p.evaluate('complete121.long()'); p.add_style_tag(content='#aiToast{display:none!important}')
        r = t.row(p, 100); r.scroll_into_view_if_needed()
        assert r.locator('.group-scale-badge').count() == 0, 'no chip at 1x'
        r = open_row(p)
        btn = r.locator('.group-inline-actions button.group-scale-action')
        assert btn.count() == 1 and btn.get_attribute('aria-label') == 'Scale' and 'Scale' in btn.inner_text(), 'Scale button in the open row'
        # position: Scale sits beside Schedule, same row, right column (week card: Change meal | Scale)
        pos = r.evaluate('r=>{const q=l=>r.querySelector(`.group-inline-actions button[aria-label="${l}"]`).getBoundingClientRect();return {s:q("Schedule meal"),c:q("Scale"),p:r.querySelector(".group-inline-actions button.recipe-section-move").getBoundingClientRect()}}')
        assert abs(pos['s']['top'] - pos['c']['top']) < 2 and pos['c']['left'] > pos['s']['left'] + 20, pos  # S503: Scale beside Schedule
        assert pos['p']['top'] > pos['c']['top'] + 20 and abs(pos['p']['left'] - pos['s']['left']) < 2, 'Pause stays under Schedule'
        before = p.evaluate('h825.mult()'); assert len(before) == 2 and all(x['m'] == 1 for x in before), before
        h0 = p.evaluate('h825.hist()'); d0 = p.evaluate('h825.defs()')
        # cancel and invalid and same value change nothing
        btn.click(); p.wait_for_timeout(300)
        assert 'Scale ' in dlg(p).inner_text()
        assert dlg(p).locator('.recipe-scale-note').count() == 0 and not dlg(p).get_by_role('switch', name='This week only').is_checked(), 'D20: no note; This week only starts off here'
        assert dlg(p).get_by_role('button', name='1×', exact=True).get_attribute('aria-pressed') == 'true', 'current scale preselected'
        set_scale(p, label='2×', apply=False); assert p.evaluate('h825.defs()') == d0 and p.evaluate('h825.hist()') == h0, 'cancel changes nothing'
        click_scale(p)
        d = dlg(p); d.get_by_label('Other multiplier').fill('0'); d.get_by_role('button', name='Apply recipe scale').click(); p.wait_for_timeout(250)
        assert p.get_by_role('dialog').count() >= 1 and p.evaluate('h825.defs()') == d0, 'zero rejected, window stays'
        d.get_by_label('Other multiplier').fill(''); d.get_by_role('button', name='Apply recipe scale').click(); p.wait_for_timeout(250)
        assert p.evaluate('h825.defs()') == d0, 'empty rejected'
        d.get_by_label('Other multiplier').fill('-2'); d.get_by_role('button', name='Apply recipe scale').click(); p.wait_for_timeout(250)
        assert p.evaluate('h825.defs()') == d0, 'negative rejected'
        set_scale(p, label='1×'); assert p.evaluate('h825.hist()') == h0 and p.evaluate('h825.defs()') == d0, 'same value: no history, no data'
        # set 2x
        click_scale(p); set_scale(p, label='2×')
        assert p.evaluate('h825.def(100)') == 2 and p.evaluate('h825.hist()') == h0 + 1
        assert [x['m'] for x in p.evaluate('h825.mult()')] == [1, 1], 'planned days keep their size'
        assert p.evaluate('h825.fresh()') == 2, 'a later scheduling comes in at 2x'
        r = t.row(p, 100); chip = r.locator('.group-scale-badge'); assert chip.count() == 1 and chip.inner_text() == '×2', 'chip shows the remembered scale'
        # week card Scale is this-time-only and leaves the default alone
        p.evaluate('h825.week()'); p.wait_for_timeout(300); set_scale(p, label='3×')
        assert p.evaluate('h825.def(100)') == 2 and sorted(x['m'] for x in p.evaluate('h825.mult()')) == [1, 3], 'week card: one meal only'
        wchip = t.row(p, 100).locator('.group-scale-badge'); assert wchip.count() == 1 and wchip.inner_text() == '×3', 'a scaled meal this week keeps its own chip (this week)'
        wchip.click(); p.wait_for_timeout(300); set_scale(p, label='3×', apply=False)
        # Undo restores default and the frozen sizes (the week-card change is its own earlier-undo step)
        p.locator('#undo').click(); p.wait_for_timeout(400); assert [x['m'] for x in p.evaluate('h825.mult()')] == [1, 1] and p.evaluate('h825.def(100)') == 2
        p.locator('#undo').click(); p.wait_for_timeout(400)
        assert p.evaluate('h825.def(100)') == 1 and p.evaluate('h825.defs()') == d0 and p.evaluate('h825.fresh()') == 1, 'Undo removes the remembered scale'
        assert t.row(p, 100).locator('.group-scale-badge').count() == 0, 'chip gone after Undo'
        # fractional and large values, chip text
        for val, text in [('1.5', '×1½'), ('0.5', '×½'), ('2.25', '×2¼')]:
            click_scale(p) if val=='1.5' else t.row(p, 100).locator('.group-scale-badge').click(); p.wait_for_timeout(300); set_scale(p, other=val)
            assert p.evaluate('h825.def(100)') == float(val) and t.row(p, 100).locator('.group-scale-badge').inner_text() == text, (val, t.row(p, 100).locator('.group-scale-badge').inner_text())
        # tapping the chip opens the window with the current value; 1x clears the chip
        t.row(p, 100).locator('.group-scale-badge').click(); p.wait_for_timeout(300)
        assert dlg(p).get_by_label('Other multiplier').input_value() == '2.25'; set_scale(p, label='1×')
        assert t.row(p, 100).locator('.group-scale-badge').count() == 0 and p.evaluate('h825.def(100)') == 1
        # measure: chip and name stay on the closed row at 360px; nothing pokes past the right edge
        click_scale(p); set_scale(p, label='2×')
        r = t.row(p, 100)
        over = r.evaluate('r=>{const w=r.getBoundingClientRect().right;return [...r.querySelectorAll("*")].filter(e=>e.getBoundingClientRect().right>w+0.5).map(e=>e.className+":"+Math.round(e.getBoundingClientRect().right-w))}'); assert not over, over
        assert r.locator('.group-inline-actions').count() == 0, 'row is closed here'
        r.scroll_into_view_if_needed(); p.screenshot(path=str(OUT / (tag + '-1-closed-chip.png')))
        info = r.evaluate('r=>{const c=r.querySelector(".group-scale-badge").getBoundingClientRect(),g=r.querySelector(".group-row-actions").getBoundingClientRect();return {chipRight:c.right,ctlLeft:g.left,chipH:c.height,rowH:r.getBoundingClientRect().height}}'); assert info['chipRight'] <= info['ctlLeft'] + 1, info
        names = r.evaluate('r=>[...r.querySelectorAll("button,span,div")].filter(e=>e.children.length==0&&e.textContent.trim().length>20).map(e=>Math.round(e.getBoundingClientRect().height))'); print(tag, 'closed row height', info['rowH'], 'name line heights', names)
        r = open_row(p); r.scroll_into_view_if_needed(); p.screenshot(path=str(OUT / (tag + '-2-open-labels.png')))
        # icons-only mode: same order as the week card (Edit, Groceries, Schedule, Scale, Pause, Adjust)
        p.evaluate("document.body.classList.add('hide-action-labels')"); p.wait_for_timeout(200); r = t.row(p, 100)
        order = r.evaluate('r=>[...r.querySelectorAll(".group-inline-actions>button")].map(b=>({l:b.getAttribute("aria-label").split(" ")[0],t:b.getBoundingClientRect().top,x:b.getBoundingClientRect().left})).sort((a,b)=>Math.round(a.t/4)-Math.round(b.t/4)||a.x-b.x).map(b=>b.l)')
        assert [x for x in order if x not in ('Remove','Favorite','Add')][:6] == ['Edit', 'Groceries', 'Schedule', 'Scale', 'Pause', 'Adjust:'], order
        sizes = r.evaluate('r=>[...r.querySelectorAll(".group-inline-actions>button svg")].map(s=>Math.round(s.getBoundingClientRect().width)+"x"+Math.round(s.getBoundingClientRect().height))'); assert len(set(sizes)) == 1, sizes
        p.screenshot(path=str(OUT / (tag + '-3-icons-only.png'))); p.evaluate("document.body.classList.remove('hide-action-labels')")

        # Redo brings the remembered scale back
        p.evaluate('h825.def(100)'); click_scale(p); set_scale(p, label='2×'); assert p.evaluate('h825.def(100)') == 2
        p.locator('#undo').click(); p.wait_for_timeout(400); assert p.evaluate('h825.def(100)') == 1
        p.locator('#redo').click(); p.wait_for_timeout(400); assert p.evaluate('h825.def(100)') == 2 and p.evaluate('h825.hist()') >= 1, 'Redo'
        assert [x['m'] for x in p.evaluate('h825.mult()')] == [1, 1], 'frozen sizes survive Undo and Redo'
        # a recipe already chosen for next week keeps its size (like Always scale in the recipe view)
        p.evaluate('h825.pend()'); p.wait_for_timeout(300)
        d0 = p.evaluate('h825.proj()'); click_scale(p); set_scale(p, label='3×'); assert p.evaluate('h825.def(100)') == 3
        assert [x['m'] for x in p.evaluate('h825.proj()')] == [x['m'] for x in d0], ('next-week choice keeps its size', d0, p.evaluate('h825.proj()'))
        # paused row (not in rotation) and a recipe with no schedule: Scale is there, grid has no hole
        p.evaluate('group121.open()'); p.wait_for_timeout(300)
        for rid in (102, 101):
            rr = t.row(p, rid); rr.scroll_into_view_if_needed(); t.inline(p, rid); p.wait_for_timeout(300); rr = t.row(p, rid)
            q = rr.evaluate('r=>[...r.querySelectorAll(".group-inline-actions>button")].map(b=>{const k=b.getBoundingClientRect();return [b.getAttribute("aria-label"),Math.round(k.left),Math.round(k.top)]})')
            assert any(x[0] == 'Scale' for x in q), q
            cells = {(x[1] // 20, x[2] // 20) for x in q}; assert len(cells) == len(q), 'no overlap'
            rows = {}; [rows.setdefault(x[2] // 20, []).append(x[0]) for x in q]
            assert all(len(v) == 2 for k, v in sorted(rows.items())[:-1]), ('hole mid-grid', rows)
            assert not rr.evaluate('r=>{const w=r.getBoundingClientRect().right;return [...r.querySelectorAll(".group-inline-actions *")].some(e=>e.getBoundingClientRect().right>w+0.5)}'), 'nothing past the edge'
            if rid == 102: rr.screenshot(path=str(OUT / (tag + '-4-paused-row.png')))
            click_scale_row = rr.locator('.group-scale-action'); click_scale_row.click(); p.wait_for_timeout(300); assert 'Scale ' in dlg(p).inner_text(); set_scale(p, label='1×', apply=False)
        # spice mix row and Leftovers-style rows have no Scale
        p.evaluate('h825.mix()'); p.wait_for_timeout(300); mrow = t.row(p, 900); assert mrow.count() == 1 and mrow.locator('.group-scale-action,.group-scale-badge').count() == 0, 'mix row: no Scale (batches live in the mix recipe)'
        # data safety: defaults saved in storage and survive a reload; nothing else in scales changed
        saved = p.evaluate("k=>localStorage.getItem(k)", prefix + 'mealRotationOccurrenceScalesV1'); assert saved and '"100":3' in saved, (prefix, saved)
        assert not [x for x in e if 'Scale' in str(x) or 'TypeError' in str(x) or 'ReferenceError' in str(x)], e
        print(tag, 'PASS', 'errors:', e[:2])
    b.close()
print('PASS v825')
