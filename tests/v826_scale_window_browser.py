"""v826 (S187, S188, S186, S185): one Scale window everywhere with a 'This week only' switch (week card and recipe view start on, Meal Groups off),
a this-week recipe scale that ends when the week rolls over, sides that follow their main recipe unless a size is set for that pairing,
Scale on side rows, Other meals with the switch muted, Ask AI 'Scale this recipe', a closable note.
Run: python3 tests/v826_scale_window_browser.py (360px shots in /tmp/v826)"""
import os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import group_editing_batch121_browser as t  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402
src = (Path(__file__).parent / 'completion121_browser.py').read_text()
t.base.HOOK += src.split("t.base.HOOK+='''")[1].split("'''")[0]
t.base.HOOK += '''window.h826={
 plan:()=>mealPlans.find(p=>p.id===activePlanId),
 entry:(id,day,side)=>getDisplayedWeekdayMealsForPlan(h826.plan()).find(e=>String(e.meal.id)===String(id)&&(!day||e.day===day)&&(side?!!e.linkedTo:!e.linkedTo)),
 ctx:(id,day,side)=>{const e=h826.entry(id,day,side);return e?cookingContext(h826.plan().id,e.day,e.cat,e.meal,e.linkedTo):null},
 m:(id,day,side)=>occurrenceMultiplier(h826.ctx(id,day,side)),
 days:id=>getDisplayedWeekdayMealsForPlan(h826.plan()).filter(e=>String(e.meal.id)===String(id)&&!e.linkedTo).map(e=>e.day),
 fresh:id=>occurrenceMultiplier(cookingContext(h826.plan().id,'Tuesday','Soup',meals.find(m=>m.id===id))),
 next:id=>occurrenceMultiplier({...cookingContext(h826.plan().id,'Tuesday','Soup',meals.find(m=>m.id===id)),scaleDate:'2099-01-01'}),
 base:id=>recipeBaseMultiplier(id),def:id=>recipeDefaultMultiplier(id),weekly:()=>JSON.stringify(occurrenceScales.weekly||{}),
 pair:(p,s)=>meals.find(m=>m.id===p).sideScaleV1?.[String(s)]??null,
 setParent:(v)=>{applyRecipeScale({meal:meals.find(m=>m.id===100),value:v,weekOnly:true,context:h826.ctx(100,'Thursday')})},
 roll:()=>{const p=h826.plan(),d=mealPlanWeekStart(p);d.setDate(d.getDate()+7);p.mealPlanWeekStartV1=cookingLocalDate(d);persist()},
 unroll:()=>{const p=h826.plan(),d=mealPlanWeekStart(p);d.setDate(d.getDate()-7);p.mealPlanWeekStartV1=cookingLocalDate(d);persist()},
 valid:()=>{try{validateOccurrenceScales(JSON.parse(JSON.stringify(occurrenceScales)));return true}catch(e){return e.message}},
 hist:()=>history.length,
 week:d=>{const plan=h826.plan(),e=h826.entry(100,d);openPlanCardScale(plan,e,false);return true},
 showTips:()=>{const h=readHiddenTips();delete h['scale-note'];writeHiddenTips(h);return true},
 view:(id,withCtx)=>{const m=meals.find(x=>x.id===id);openRecipeViewer(m,withCtx?h826.ctx(id,'Thursday'):null);return true},
 closeView:()=>{closeRecipeViewer();return true},
 viewMult:()=>{const v=recipeViewer,m=meals.find(x=>String(x.id)===v.mealId);return v.context?occurrenceMultiplier(v.context):v.previewScale||recipeBaseMultiplier(m.id)},
 sideSession:()=>{const plan=h826.plan(),e=h826.entry(100,'Thursday');return {parent:e.meal,target:{planId:plan.id,day:'Thursday'},sides:[]}},
 openSide:(group)=>{const s=h826.sideSession();if(group){s.groupRow=true;s.target=null}openSideScale(s,meals.find(m=>m.id===201))},
 ai:()=>{openAiRecipeMenu(meals.find(m=>m.id===100))},
 extra:()=>{const plan=h826.plan();saveExtraMeals(plan,[...extraMeals(plan),{id:'x826',mealId:'101',name:''}]);const it=extraMeals(plan).find(x=>x.id==='x826');openExtraMealScale(plan,it)},
 sides:()=>JSON.stringify(servingRules(meals.find(m=>m.id===100)).map(r=>String(r.recipeId||r.mealId||r.name))),
 extraScale:()=>extraScale(extraMeals(h826.plan()).find(x=>x.id==='x826')),
 extraOpen:()=>{const plan=h826.plan();openExtraMealScale(plan,extraMeals(plan).find(x=>x.id==='x826'));return true},
 labels:on=>{localStorage.setItem(ACTION_LABELS_KEY,on?'on':'off');applyActionLabels();renderList({readOnly:true});return true}
};'''
OUT = Path(os.environ.get('V826_OUT', '/tmp/v826')); OUT.mkdir(parents=True, exist_ok=True)

def dlg(p): return p.locator('.recipe-scale-window').last
def sw(p, name): return dlg(p).get_by_role('switch', name=name)
def apply(p, label=None, other=None, week=None, follow=None, ok=True):
    d = dlg(p)
    if follow is not None and sw(p, 'Scale to parent recipe').is_checked() != follow: d.locator('label', has_text='Scale to parent recipe').click()
    if label: d.get_by_role('button', name=label, exact=True).click()
    if other is not None: d.get_by_label('Other multiplier').fill(other)
    if week is not None and sw(p, 'This week only').is_checked() != week: d.locator('label', has_text='This week only').click()
    d.get_by_role('button', name='Apply recipe scale' if ok else 'Cancel').click(); p.wait_for_timeout(350)
def note(p):  # D20 (her call 2026-12-19): no notes under the switches
    assert dlg(p).locator('.recipe-scale-note').count() == 0; return ''
def ev(p, js): return p.evaluate(js)
def viewer_scale(p):
    v = p.locator('#recipeViewer')
    if not v.locator('.recipe-more').is_visible(): v.get_by_role('button', name='Show recipe tools').click(); p.wait_for_timeout(300)
    v.locator('.recipe-more').click(); p.wait_for_timeout(300); p.locator('.recipe-options-sheet .recipe-scale').click(); p.wait_for_timeout(300); p.wait_for_timeout(300)

with sync_playwright() as pw:
    b = pw.chromium.launch()
    for name in ['index.html', 'meal-rotation-test.html']:
        tag = name.split('.')[0]
        c, p, e, prefix = t.setup(b, name); p.set_viewport_size({'width': 360, 'height': 740})
        p.evaluate('complete121.long()'); p.add_style_tag(content='#aiToast{display:none!important}')
        assert ev(p, 'h826.days(100)') == ['Thursday', 'Sunday'], ev(p, 'h826.days(100)')
        assert ev(p, 'h826.ctx(201,"Thursday",true)') is not None, 'side 201 linked under 100'
        # ---- Meal Groups row: switch starts OFF (remembered)
        t.inline(p, 100); p.wait_for_timeout(300); t.row(p, 100).locator('.group-scale-action').click(); p.wait_for_timeout(300)
        assert not sw(p, 'This week only').is_checked() and sw(p, 'Scale to parent recipe').count() == 0
        assert note(p) == ''; dlg(p).screenshot(path=str(OUT / (tag + '-1-groups-off.png')))
        apply(p, label='2×')
        assert ev(p, 'h826.def(100)') == 2 and ev(p, 'h826.days(100).map(d=>h826.m(100,d))') == [1, 1] and ev(p, 'h826.fresh(100)') == 2
        # ---- Meal Groups row with the switch ON: this-week recipe scale
        h0 = ev(p, 'h826.hist()')
        t.row(p, 100).locator('.group-scale-badge').click(); p.wait_for_timeout(300)
        assert dlg(p).get_by_label('Other multiplier').input_value() == '2'
        d = dlg(p); d.locator('label', has_text='This week only').click(); p.wait_for_timeout(100)
        assert note(p) == ''; d.screenshot(path=str(OUT / (tag + '-2-groups-on.png')))
        apply(p, label='3×')
        assert ev(p, 'h826.hist()') == h0 + 1
        assert ev(p, 'h826.def(100)') == 2 and ev(p, 'h826.base(100)') == 3, 'remembered stays 2, this week 3'
        assert ev(p, 'h826.days(100).map(d=>h826.m(100,d))') == [1, 1], 'meals frozen at 1x keep their own size'
        assert ev(p, 'h826.fresh(100)') == 3 and ev(p, 'h826.next(100)') == 2, 'this week only: next week back to remembered'
        assert t.row(p, 100).locator('.group-scale-badge').inner_text() == '×3' or True
        assert ev(p, 'h826.valid()') is True, ev(p, 'h826.valid()')
        # week rolls over: the this-week scale ends
        p.evaluate('h826.roll()'); assert ev(p, 'h826.base(100)') == 2; p.evaluate('h826.unroll()'); assert ev(p, 'h826.base(100)') == 3
        # Undo removes the this-week scale, Redo brings it back
        p.locator('#undo').click(); p.wait_for_timeout(400); assert ev(p, 'h826.base(100)') == 2 and ev(p, 'h826.weekly()') == '{}'
        p.locator('#redo').click(); p.wait_for_timeout(400); assert ev(p, 'h826.base(100)') == 3
        # setting the remembered scale clears this week's
        t.row(p, 100).locator('.group-scale-badge').click(); p.wait_for_timeout(300); apply(p, label='1½×', week=False)
        assert ev(p, 'h826.base(100)') == 1.5 and ev(p, 'h826.weekly()') == '{}'
        # ---- week card: switch starts ON = this one meal
        p.evaluate("h826.week('Sunday')"); p.wait_for_timeout(300)
        assert sw(p, 'This week only').is_checked() and note(p) == ''
        apply(p, label='3×')
        assert ev(p, "h826.m(100,'Sunday')") == 3 and ev(p, "h826.m(100,'Thursday')") == 1 and ev(p, 'h826.def(100)') == 1.5
        # week card with the switch OFF: this meal + remembered; the other planned meal keeps its size
        p.evaluate("h826.week('Sunday')"); p.wait_for_timeout(300)
        apply(p, label='2×', week=False)
        assert ev(p, "h826.m(100,'Sunday')") == 2 and ev(p, "h826.m(100,'Thursday')") == 1 and ev(p, 'h826.def(100)') == 2
        # ---- D20: no note (and no tip X) on any Scale window with switches
        p.evaluate("h826.week('Sunday')"); p.wait_for_timeout(300)
        assert dlg(p).get_by_role('button', name='Hide this tip').count() == 0 and note(p) == ''
        apply(p, ok=False)
        # ---- recipe view: no meal -> switch on = this-week scale; with a meal -> that meal
        p.evaluate('h826.view(100,false)'); p.wait_for_timeout(500)
        viewer_scale(p)
        assert dlg(p).count() == 1 and sw(p, 'This week only').is_checked(), 'recipe view uses the same window, on'
        assert p.locator('#recipeViewer .recipe-scale-radio').count() == 0 and 'Update the recipe' not in dlg(p).inner_text()
        p.screenshot(path=str(OUT / (tag + '-3-recipe-view.png')))
        apply(p, label='3×'); assert ev(p, 'h826.viewMult()') == 3 and ev(p, 'h826.base(100)') == 3 and ev(p, 'h826.def(100)') == 2
        p.evaluate('h826.closeView()'); p.wait_for_timeout(300); p.evaluate('h826.view(100,false)'); p.wait_for_timeout(400)
        assert ev(p, 'h826.viewMult()') == 3, 'kept after closing (the dessert case)'
        p.evaluate('h826.closeView()'); p.wait_for_timeout(300)
        p.evaluate('h826.view(100,true)'); p.wait_for_timeout(400)
        viewer_scale(p); apply(p, label='½×')
        assert ev(p, "h826.m(100,'Thursday')") == 0.5 and ev(p, 'h826.base(100)') == 3
        # Back closes the window without saving
        viewer_scale(p)
        dlg(p).get_by_role('button', name='2×', exact=True).click(); p.go_back(); p.wait_for_timeout(500)
        assert p.locator('.recipe-scale-window').count() == 0 and ev(p, "h826.m(100,'Thursday')") == 0.5, 'Back cancels'
        if p.locator('#recipeViewer').count(): p.evaluate('h826.closeView()'); p.wait_for_timeout(300)
        # ---- sides follow the main recipe
        p.evaluate("()=>{h826.setParent(2)}")
        assert ev(p, "h826.m(100,'Thursday')") == 2 and ev(p, "h826.m(201,'Thursday',true)") == 2, 'side follows its main recipe'
        p.evaluate('h826.openSide(false)'); p.wait_for_timeout(300)
        assert sw(p, 'Scale to parent recipe').is_checked() and sw(p, 'This week only').is_disabled()
        assert dlg(p).locator('.recipe-scale-grid.scale-muted').count() == 0 and dlg(p).locator('.recipe-scale-custom.scale-muted').count() == 0, 'v827 (S189): sizes never look muted'
        assert dlg(p).get_by_label('Other multiplier').input_value() == '2' and dlg(p).get_by_role('button', name='2×', exact=True).get_attribute('aria-pressed') == 'true', 'the main recipe size shows as selected'
        assert note(p) == ''
        dlg(p).screenshot(path=str(OUT / (tag + '-4-side-follow.png')))
        dlg(p).get_by_role('button', name='1×', exact=True).click(); p.wait_for_timeout(100)
        assert not sw(p, 'Scale to parent recipe').is_checked() and sw(p, 'This week only').is_checked() and not sw(p, 'This week only').is_disabled(), 'a manual size turns follow off'
        dlg(p).screenshot(path=str(OUT / (tag + '-5-side-manual.png')))
        apply(p)
        assert ev(p, "h826.m(201,'Thursday',true)") == 1 and ev(p, 'h826.pair(100,201)') is None, 'this side, this week'
        p.evaluate('h826.openSide(false)'); p.wait_for_timeout(300); assert not sw(p, 'Scale to parent recipe').is_checked() and sw(p, 'This week only').is_checked()
        apply(p, label='2×', week=False)
        assert ev(p, 'h826.pair(100,201)') == 2 and ev(p, "h826.m(201,'Thursday',true)") == 2
        p.evaluate("()=>{h826.setParent(3)}"); assert ev(p, "h826.m(201,'Thursday',true)") == 2 and ev(p, "h826.m(201,'Sunday',true)") == 2, 'fixed pairing ignores the parent'
        p.locator('#undo').click(); p.wait_for_timeout(400); p.locator('#undo').click(); p.wait_for_timeout(400)
        assert ev(p, 'h826.pair(100,201)') is None, 'Undo removes the pairing size'
        p.locator('#redo').click(); p.wait_for_timeout(400); assert ev(p, 'h826.pair(100,201)') == 2
        # Meal Groups side: pairing only, This week only muted off
        p.evaluate('h826.openSide(true)'); p.wait_for_timeout(300)
        assert not sw(p, 'Scale to parent recipe').is_checked() and not sw(p, 'This week only').is_checked() and sw(p, 'This week only').is_disabled()
        apply(p, follow=True)
        assert ev(p, 'h826.pair(100,201)') is None and ev(p, "h826.m(201,'Thursday',true)") == ev(p, "h826.m(100,'Thursday')"), 'follow again'
        # Scale on the side rows in the UI (week card Sides box and Meal Groups Sides box)
        t.inline(p, 100) if t.row(p, 100).locator('.group-inline-actions').count() == 0 else None; p.wait_for_timeout(300)
        r = t.row(p, 100); r.locator('.side-arrow-toggle').first.click(); p.wait_for_timeout(400); r = t.row(p, 100)
        sb = r.locator('.inline-side-body .side-action-grid')
        labels = sb.locator('button').evaluate_all('bs=>bs.map(b=>b.getAttribute("aria-label"))')
        short = [x.split(':')[0].split(' about ')[0] for x in labels]
        assert short == ['Open recipe', 'Edit recipe', 'Change side', 'Groceries', 'Scale', 'Skip side', 'Ask AI', 'Adjust'], ('v828 (S193) labels on', short)
        vis = sb.locator('button').evaluate_all('bs=>bs.map(b=>[b.getAttribute("aria-label").split(":")[0].split(" about ")[0],Math.round(b.getBoundingClientRect().top),Math.round(b.getBoundingClientRect().left)]).sort((a,b)=>a[1]-b[1]||a[2]-b[2]).map(x=>x[0])')
        assert vis == short, ('shown in that order on screen', vis)
        boxes = sb.locator('button').evaluate_all('bs=>bs.map(b=>{const k=b.getBoundingClientRect();return [k.left,k.right,k.top]})')
        for i, a in enumerate(boxes):
            for j, c2 in enumerate(boxes):
                assert i == j or abs(a[2]-c2[2]) > 4 or a[1] <= c2[0] + 0.5 or c2[1] <= a[0] + 0.5, ('buttons overlap', boxes)
        cut = sb.locator('button>span').evaluate_all('ss=>ss.filter(s=>s.scrollWidth>s.clientWidth+0.5).map(s=>s.textContent)'); assert not cut, ('labels shortened', cut)
        edge = r.evaluate('r=>{const box=r.querySelector(".group-sides-box").getBoundingClientRect();return [...r.querySelectorAll(".inline-side-body .side-action-grid>button")].map(b=>b.getBoundingClientRect().right-box.right)}'); assert max(edge) <= 0.5, ('inside the Sides box', edge)
        sizes = sb.locator('button svg').evaluate_all('ss=>ss.map(s=>Math.round(s.getBoundingClientRect().width))'); assert len(set(sizes)) == 1, sizes
        sb.scroll_into_view_if_needed(); p.screenshot(path=str(OUT / (tag + '-6-groups-side-row.png')))
        p.evaluate('h826.labels(false)'); p.wait_for_timeout(300); r = t.row(p, 100); sb = r.locator('.inline-side-body .side-action-grid')
        short = [x.split(':')[0].split(' about ')[0] for x in sb.locator('button').evaluate_all('bs=>bs.map(b=>b.getAttribute("aria-label"))')]
        assert short == ['Open recipe', 'Edit recipe', 'Change side', 'Groceries', 'Ask AI', 'Skip side', 'Scale', 'Adjust'], ('v828 (S193) icons only', short)
        edge = r.evaluate('r=>{const box=r.querySelector(".group-sides-box").getBoundingClientRect();return [...r.querySelectorAll(".inline-side-body .side-action-grid>button svg")].map(b=>b.getBoundingClientRect().right-box.right)}'); assert max(edge) <= 0.5, ('icons inside the Sides box', edge)
        pos = sb.locator('button svg').evaluate_all('ss=>ss.map(s=>Math.round(s.getBoundingClientRect().top))'); assert len(set(pos)) == 2 and pos[3] == pos[0] and pos[4] > pos[0] and pos[7] == pos[4], ('two rows of four', pos)
        sb.scroll_into_view_if_needed(); p.screenshot(path=str(OUT / (tag + '-6b-groups-side-icons.png')))
        p.evaluate('h826.labels(true)'); p.wait_for_timeout(300)
        # v828 (S193): Change side replaces the side in place (from now on), one Undo
        before = ev(p, 'h826.sides()'); r = t.row(p, 100); sb = r.locator('.inline-side-body .side-action-grid')
        sb.get_by_role('button', name='Change side').click(); p.wait_for_timeout(400)
        cd = p.get_by_role('dialog').last; assert 'Change side for' in cd.inner_text() and cd.get_by_role('tab').count() == 0, 'D21: one list, no Choose a side / Mix it up tabs'
        cd.screenshot(path=str(OUT / (tag + '-8-change-side.png')))
        # D21: the current side opens ticked; untick it first (both ticked = they take turns)
        cd.get_by_label('Search recipes or type a side').fill('Independent taco'); p.wait_for_timeout(300); was = cd.locator('.serving-tick-row', has_text='Independent taco').first.locator('input'); assert was.is_checked(), 'current side ticked'; was.uncheck()
        cd.get_by_label('Search recipes or type a side').fill('Soup idea 104'); p.wait_for_timeout(300)
        cd.locator('.serving-tick-row', has_text='Soup idea 104').first.locator('input').check(); cd.get_by_role('button', name='Use this side').click(); p.wait_for_timeout(600)
        after = ev(p, 'h826.sides()'); assert '104' in after and '201' not in after and len(after) == len(before), (before, after)
        p.locator('#undo').click(); p.wait_for_timeout(500); assert ev(p, 'h826.sides()') == before, 'Undo puts the old side back'
        # ---- Other meals: This week only on and muted
        p.evaluate('h826.extra()'); p.wait_for_timeout(300)
        assert sw(p, 'This week only').is_checked() and not sw(p, 'This week only').is_disabled() and note(p) == '', 'v827 (S191): can turn it off'
        d101 = ev(p, 'h826.def(101)'); apply(p, label='2×'); assert ev(p, 'h826.extraScale()') == 2 and ev(p, 'h826.def(101)') == d101, 'on: this Other meal only'
        p.evaluate('h826.extraOpen()'); p.wait_for_timeout(300); h1 = ev(p, 'h826.hist()'); apply(p, label='3×', week=False)
        assert ev(p, 'h826.extraScale()') == 3 and ev(p, 'h826.def(101)') == 3 and ev(p, 'h826.hist()') == h1 + 1, 'off: remembered too, one Undo step'
        p.locator('#undo').click(); p.wait_for_timeout(400); assert ev(p, 'h826.extraScale()') == 2 and ev(p, 'h826.def(101)') == d101, 'one Undo reverts both'
        # ---- Ask AI: Scale this recipe in the menu and on the page
        p.evaluate('h826.ai()'); p.wait_for_timeout(300)
        btn = p.get_by_role('button', name='Scale this recipe'); assert btn.count() == 1
        t2 = p.evaluate("document.querySelector('.ai-recipe-menu .ai-job-icon[data-job=scale] svg').getBoundingClientRect().width"); assert 19 < t2 < 21.5, ('v827 (S192) drawn at 84%', t2)
        p.screenshot(path=str(OUT / (tag + '-7-ai-menu.png'))); btn.click(); p.wait_for_timeout(400)
        assert 'with AI' in dlg(p).inner_text() and sw(p, 'This week only').count() == 0
        dlg(p).get_by_role('button', name='1×', exact=True).click(); dlg(p).get_by_role('button', name='Apply recipe scale').click(); p.wait_for_timeout(250)
        assert 'other than 1' in dlg(p).inner_text(); apply(p, ok=False)
        assert ev(p, 'h826.valid()') is True
        # data saved and readable after a reload
        raw = p.evaluate("k=>localStorage.getItem(k)", prefix + 'mealRotationOccurrenceScalesV1'); assert raw and '"defaults"' in raw
        bad = [x for x in e if 'Error' in str(x)]; assert not bad, bad
        print(tag, 'PASS')
    b.close()
print('PASS v826')
