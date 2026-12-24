"""v740 (O15): an open Meal Groups row shows the recipe's Sides box (expand, actions, Add side, X with Undo, Mix it up).
Changes save to the recipe's standing sides; this week's meals today or later follow, past days keep theirs.
Run: python3 tests/v740_group_row_sides_browser.py (360px shots in /tmp/v740)"""
import os
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import group_editing_batch121_browser as t  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402
src = (Path(__file__).parent / 'completion121_browser.py').read_text()
t.base.HOOK += src.split("t.base.HOOK+='''")[1].split("'''")[0]
t.base.HOOK += '''window.h740={
 m:id=>JSON.parse(JSON.stringify(meals.find(x=>x.id===id))),
 side:()=>{const s=meals.find(x=>x.id===201);s.name='Garlicky Roasted Green Beans with Toasted Almonds and Lemon Zest';persist()},
 occ:()=>{const plan=mealPlans.find(p=>p.id===activePlanId),today=cookingLocalDate(new Date());return getDisplayedWeekdayMealsForPlan(plan).filter(e=>e.meal.id===100&&!e.linkedTo).map(e=>({day:e.day,past:cookingLocalDate(scheduledOccurrenceDate({...e,planId:plan.id},plan.rotationCalendar))<today,sides:servingSides(plan,e,getDisplayedWeekdayMealsForPlan(plan)).map(s=>String(s.mealId||s.name||s.type))}))},
 freezeAll:()=>{const plan=mealPlans.find(p=>p.id===activePlanId),entries=getDisplayedWeekdayMealsForPlan(plan);for(const e of entries)if(e.meal.id===100&&!e.linkedTo)plan.servingSidesV1={...plan.servingSidesV1,[servingParentKey(plan,e)]:servingSides(plan,e,entries)};persist()},
 add:id=>{const ui=[...groupServingUi.values()][0];ui.sides.push({id:simpleSideId(),type:'fixed',always:true,mealId:String(id),recipeId:String(id)});commitServingSession(ui);renderList({readOnly:true})},
 simple:name=>{const ui=[...groupServingUi.values()][0];ui.sides.push({id:simpleSideId(),type:'simple',always:true,name,ingredients:[]});commitServingSession(ui);renderList({readOnly:true})},
 rot:id=>{const m=meals.find(x=>x.id===id);m.rotation=true;m.recipeStatus='rotation';persist();renderList({readOnly:true});return true},
 other:()=>meals.find(x=>x.id!==100&&x.id!==201&&x.cat&&!x.leftoversCard&&!x.spiceMix).id
};'''
OUT = Path(os.environ.get('V740_OUT', '/tmp/v740'))
OUT.mkdir(parents=True, exist_ok=True)

with sync_playwright() as pw:
    b = pw.chromium.launch()
    for name in ['index.html', 'meal-rotation-test.html']:
        tag = name.split('.')[0]
        c, p, e, prefix = t.setup(b, name); p.set_viewport_size({'width': 360, 'height': 740})
        p.evaluate('complete121.long()'); p.evaluate('h740.side()')
        p.add_style_tag(content='#aiToast{display:none!important}')  # fixture grocery toast covers the rows
        r = t.row(p, 100); r.scroll_into_view_if_needed()
        assert r.locator('.top-inline-linked').count() == 1, 'collapsed row keeps the side names'
        t.inline(p, 100); r = t.row(p, 100); p.wait_for_timeout(300)
        box = r.locator('.group-sides-box')
        assert box.count() == 1 and r.locator('.top-inline-linked').count() == 0, 'open row: Sides box replaces the names line'
        assert box.locator('.inline-side-row').count() == 1
        box.scroll_into_view_if_needed(); p.screenshot(path=str(OUT / (tag + '-1-open-row.png')))
        # Expand the side: details, actions, no Always switch, X in the header.
        box.locator('.side-arrow-toggle').first.click(); p.wait_for_timeout(400); r = t.row(p, 100); box = r.locator('.group-sides-box')
        body = box.locator('.inline-side-body')
        assert body.count() == 1
        assert body.locator('.side-always-toggle').count() == 0
        labels = body.locator('.side-action-grid>button').evaluate_all('bs=>bs.map(b=>b.getAttribute("aria-label")||b.textContent)')
        assert any('Edit recipe' in x for x in labels) and any('Skip side' in x for x in labels), labels
        assert box.locator('.inline-side-trash').count() == 1
        over = r.evaluate('r=>{const w=r.getBoundingClientRect().right;return [...r.querySelectorAll("*")].filter(e=>e.getBoundingClientRect().right>w+0.5).map(e=>e.className+":"+Math.round(e.getBoundingClientRect().right-w))}'); assert not over, over
        body.scroll_into_view_if_needed(); p.screenshot(path=str(OUT / (tag + '-2-side-open.png')))
        # Pause / Resume is the same per-link setting as on the week card.
        box.get_by_role('button', name='Skip side', exact=True).click(); p.wait_for_timeout(300); p.get_by_role('button', name='Until I restore it').click(); p.wait_for_timeout(300)
        r = t.row(p, 100); assert r.locator('.inline-side-row.side-sometimes-off').count() == 1
        p.screenshot(path=str(OUT / (tag + '-3-paused.png')))
        r.locator('.group-sides-box').get_by_role('button', name='Restore side', exact=True).click(); p.wait_for_timeout(300)
        # Past days keep their sides; today or later follow the recipe.
        p.evaluate('h740.freezeAll()')
        before = p.evaluate('h740.occ()')
        other = p.evaluate('h740.other()')
        p.evaluate('h740.add(%d)' % other); p.wait_for_timeout(300)
        after = p.evaluate('h740.occ()'); m = p.evaluate('h740.m(100)')
        assert str(other) in [x['recipeId'] for x in m['serveWithEntriesV1'] if x['type'] == 'fixed'] and other in m['linkedMealIds'], m
        for old, new in zip(before, after):
            if old['past']:
                assert new['sides'] == old['sides'], (old, new)
            else:
                assert str(other) in new['sides'], (old, new)
        p.evaluate("h740.simple('Simple green salad')"); p.wait_for_timeout(300)
        m = p.evaluate('h740.m(100)'); assert any(s['name'] == 'Simple green salad' for s in m['simpleSides']), m
        r = t.row(p, 100); assert r.locator('.group-sides-box .inline-side-row').count() == 3
        r.locator('.group-sides-box').scroll_into_view_if_needed(); p.screenshot(path=str(OUT / (tag + '-4-three-sides.png')))
        # X removes with Undo.
        r = t.row(p, 100); r.locator('.group-sides-box .side-arrow-toggle').nth(2).click(); p.wait_for_timeout(300)
        r = t.row(p, 100); r.locator('.group-sides-box .inline-side-trash').click(); p.wait_for_timeout(300)
        assert not any(s['name'] == 'Simple green salad' for s in p.evaluate('h740.m(100)')['simpleSides'])
        p.locator('.serving-undo-toast .toast-undo').click(); p.wait_for_timeout(400)
        assert any(s['name'] == 'Simple green salad' for s in p.evaluate('h740.m(100)')['simpleSides'])
        # Add side dialog opens from the Sides + and offers Mix it up.
        p.evaluate('h740.rot(2)')  # v829 (S194): a mix never repeats a side already on the meal, so Meals needs a second in-rotation recipe
        r = t.row(p, 100); r.locator('.group-sides-box').get_by_role('button', name='Add side', exact=True).click(); p.wait_for_timeout(300)
        dlg = p.get_by_role('dialog').last; p.wait_for_timeout(200)  # v860 (D21): no Mix it up tab, groups have tick boxes
        dlg.locator('.serving-tick-head input').first.check()
        dlg.get_by_role('button', name='Add selected side').click(); p.wait_for_timeout(500)
        m = p.evaluate('h740.m(100)'); assert any(x['type'] == 'rotating' for x in m['serveWithEntriesV1']), m['serveWithEntriesV1']
        r = t.row(p, 100); mix = r.locator('.group-sides-box .inline-side-name', has_text='Mix it up'); assert mix.count() == 1
        r.locator('.group-sides-box .side-arrow-toggle').last.click(); p.wait_for_timeout(300)
        r = t.row(p, 100); assert r.locator('.group-sides-box .side-rule-edit').count() == 1
        r.locator('.group-sides-box .side-rule-edit').scroll_into_view_if_needed(); p.screenshot(path=str(OUT / (tag + '-5-mix.png')))
        assert not e, e
        c.close(); print('PASS', name, flush=True)
    b.close()
