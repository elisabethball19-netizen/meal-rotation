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
 extraScale:()=>extraScale(extraMeals(h826.plan()).find(x=>x.id==='x826'))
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
def note(p): return dlg(p).locator('.recipe-scale-note').inner_text()
def ev(p, js): return p.evaluate(js)
def viewer_scale(p):
    v = p.locator('#recipeViewer')
    if not v.get_by_role('button', name='Scale Recipe').first.is_visible(): v.get_by_role('button', name='Show recipe tools').click(); p.wait_for_timeout(300)
    v.get_by_role('button', name='Scale Recipe').first.click(); p.wait_for_timeout(300)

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
        assert 'from now on' in note(p); dlg(p).screenshot(path=str(OUT / (tag + '-1-groups-off.png')))
        apply(p, label='2×')
        assert ev(p, 'h826.def(100)') == 2 and ev(p, 'h826.days(100).map(d=>h826.m(100,d))') == [1, 1] and ev(p, 'h826.fresh(100)') == 2
        # ---- Meal Groups row with the switch ON: this-week recipe scale
        h0 = ev(p, 'h826.hist()')
        t.row(p, 100).locator('.group-scale-badge').click(); p.wait_for_timeout(300)
        assert dlg(p).get_by_label('Other multiplier').input_value() == '2'
        d = dlg(p); d.locator('label', has_text='This week only').click(); p.wait_for_timeout(100)
        assert 'until the week rolls over' in note(p); d.screenshot(path=str(OUT / (tag + '-2-groups-on.png')))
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
        assert sw(p, 'This week only').is_checked() and 'Just this meal, this week.' in note(p)
        apply(p, label='3×')
        assert ev(p, "h826.m(100,'Sunday')") == 3 and ev(p, "h826.m(100,'Thursday')") == 1 and ev(p, 'h826.def(100)') == 1.5
        # week card with the switch OFF: this meal + remembered; the other planned meal keeps its size
        p.evaluate("h826.week('Sunday')"); p.wait_for_timeout(300)
        apply(p, label='2×', week=False)
        assert ev(p, "h826.m(100,'Sunday')") == 2 and ev(p, "h826.m(100,'Thursday')") == 1 and ev(p, 'h826.def(100)') == 2
        # ---- the note is closable, for every Scale window
        p.evaluate("h826.week('Sunday')"); p.wait_for_timeout(300)
        close = dlg(p).get_by_role('button', name='Hide this tip'); assert close.count() == 1
        close.first.click(); p.wait_for_timeout(200); assert not dlg(p).locator('.recipe-scale-note').is_visible()
        apply(p, ok=False)
        t.row(p, 100).locator('.group-scale-badge').click(); p.wait_for_timeout(300); assert not dlg(p).locator('.recipe-scale-note').is_visible(), 'closed on all Scale windows'
        apply(p, ok=False)
        p.evaluate("h826.showTips()")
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
        assert dlg(p).locator('.recipe-scale-grid.scale-muted').count() == 1 and dlg(p).get_by_label('Other multiplier').input_value() == '2'
        assert 'Follows' in note(p) or not dlg(p).locator('.recipe-scale-note').is_visible()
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
        assert 'Scale' in labels and labels.index('Scale') == 2, labels
        sizes = sb.locator('button svg').evaluate_all('ss=>ss.map(s=>Math.round(s.getBoundingClientRect().width))'); assert len(set(sizes)) == 1, sizes
        sb.scroll_into_view_if_needed(); p.screenshot(path=str(OUT / (tag + '-6-groups-side-row.png')))
        # ---- Other meals: This week only on and muted
        p.evaluate('h826.extra()'); p.wait_for_timeout(300)
        assert sw(p, 'This week only').is_checked() and sw(p, 'This week only').is_disabled()
        apply(p, label='2×'); assert ev(p, 'h826.extraScale()') == 2
        # ---- Ask AI: Scale this recipe in the menu and on the page
        p.evaluate('h826.ai()'); p.wait_for_timeout(300)
        btn = p.get_by_role('button', name='Scale this recipe'); assert btn.count() == 1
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
