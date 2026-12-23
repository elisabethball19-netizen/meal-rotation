"""v830 (S197): a window that saves after the screen re-draws (the phone keyboard closing re-draws the week card) must still save on the first try.
Each case opens a window, forces a re-draw while it is open, saves, and checks the change landed. Run: python3 tests/v830_redraw_saves_browser.py"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
src = (Path(__file__).parent / 'v826_scale_window_browser.py').read_text().split("with sync_playwright() as pw:")[0]
src = src.replace(" hist:()=>history.length,", r""" hist:()=>history.length,
 setup:()=>{const m=meals.find(x=>x.id===100);m.serveWithEntriesV1=[{id:'fixed:201',type:'fixed',recipeId:'201',always:true},{id:'butter',type:'simple',name:'Butter',ingredients:[],always:true}];const plan=mealPlans.find(p=>p.id===activePlanId);delete plan.servingSidesV1;saveActiveMealPlan(false);persist();renderList({readOnly:true});return true},
 redraw:()=>{renderList({readOnly:true});return true},
 rules:()=>JSON.stringify(servingRules(meals.find(m=>m.id===100)).map(r=>[r.type,r.recipeId||r.name||'',(r.ingredients||[]).map(i=>i.text||i)])),
 weekSides:()=>{const plan=mealPlans.find(p=>p.id===activePlanId),e=getDisplayedWeekdayMealsForPlan(plan).find(x=>x.meal.id===100&&!x.linkedTo);return JSON.stringify(servingSides(plan,e,getDisplayedWeekdayMealsForPlan(plan)).map(s=>[s.type,s.mealId||s.name||'',(s.ingredients||[]).map(i=>i.text||i)]))},
 extras:()=>JSON.stringify(extraMeals(mealPlans.find(p=>p.id===activePlanId)).map(x=>x.name||x.mealId)),
 addExtra:()=>{const plan=mealPlans.find(p=>p.id===activePlanId);saveExtraMeals(plan,[...extraMeals(plan),{id:'xr',name:'Popcorn',ingredients:[]}]);renderList({readOnly:true});return true},
""")
exec(src)
def redraw(p): p.evaluate('h826.redraw()'); p.wait_for_timeout(250)
def card(p): return p.locator('.plan-meal-card').filter(has_text='Slow roasted').first
def open_card(p):
    if card(p).locator('.meal-actions-toggle').first.get_attribute('aria-expanded') != 'true': card(p).locator('.meal-actions-toggle').first.click(); p.wait_for_timeout(600)
    card(p).locator('.serving-sides-box').wait_for(timeout=3000)
def side_row(p, name):
    open_card(p); r = card(p).locator('.inline-side-row', has_text=name).first
    if not r.locator('.inline-side-body').first.is_visible() if r.locator('.inline-side-body').count() else True: r.locator('.side-arrow-toggle').click(); p.wait_for_timeout(400); r = card(p).locator('.inline-side-row', has_text=name).first
    return r
def swap_tick(p, d, old, new):  # v860 (D21): the current side opens ticked; untick it, tick the new one (both ticked = they take turns)
    box = d.get_by_label('Search recipes or type a side')
    box.fill(old); p.wait_for_timeout(300); was = d.locator('.serving-tick-row', has_text=old).first.locator('input'); assert was.is_checked(), 'the current side opens ticked'; was.uncheck()
    box.fill(new); p.wait_for_timeout(300); d.locator('.serving-tick-row', has_text=new).first.locator('input').check()
results = []
for name in ['index.html', 'meal-rotation-test.html']:
  with sync_playwright() as pw:
    b = pw.chromium.launch(); c, p, e, prefix = t.setup(b, name); p.set_viewport_size({'width': 360, 'height': 740})
    p.evaluate('complete121.long()'); p.add_style_tag(content='#aiToast{display:none!important}'); p.evaluate('h826.setup()')
    p.get_by_role('button', name='Meals').last.click(); p.wait_for_timeout(500)
    def case(label, fn, check):
        try: fn(); ok = check()
        except Exception as ex: ok = False; label += ' (' + str(ex).split('\n')[0][:120] + ')'
        results.append((name, label, ok)); print(name, 'PASS' if ok else 'FAIL', label)
        for d in p.get_by_role('dialog').all():
            try: d.get_by_role('button', name='Cancel').last.click(timeout=800)
            except Exception: pass
    # A. rename a typed side
    def a():
        r = side_row(p, 'Butter'); r.get_by_role('button', name='Edit side').click(); p.wait_for_timeout(300)
        d = p.get_by_role('dialog').last; d.locator('input').first.fill('Garlic butter'); redraw(p); d.get_by_role('button', name='Save').first.click(); p.wait_for_timeout(500)
    case('rename a typed side', a, lambda: 'Garlic butter' in p.evaluate('h826.weekSides()'))
    # B. a typed side's groceries
    def bb():
        r = side_row(p, 'butter'); r.get_by_role('button', name='Groceries').click(); p.wait_for_timeout(400)
        d = p.get_by_role('dialog').last; d.get_by_role('textbox').last.fill('Sea salt'); redraw(p); d.get_by_role('button', name='Save').last.click(); p.wait_for_timeout(600)
    case('typed side groceries', bb, lambda: 'Sea salt' in p.evaluate('h826.weekSides()'))
    # C. Add side
    def cc():
        open_card(p); card(p).locator('.serving-sides-box').get_by_role('button', name='Add side', exact=True).click(); p.wait_for_timeout(400)
        d = p.get_by_role('dialog').last; d.get_by_label('Search recipes or type a side').fill('Zulu soon'); p.wait_for_timeout(300); d.locator('.serving-tick-row', has_text='Zulu soon').first.locator('input').check(); redraw(p)
        d.get_by_role('button', name='Add selected side').click(); p.wait_for_timeout(600)
    case('Add side', cc, lambda: '"2"' in p.evaluate('h826.weekSides()'))
    # D. Change side
    def dd():
        r = side_row(p, 'Independent taco'); r.get_by_role('button', name='Change side').click(); p.wait_for_timeout(400)
        d = p.get_by_role('dialog').last; swap_tick(p, d, 'Independent taco', 'Active'); redraw(p)
        d.get_by_role('button', name='Use this side').click(); p.wait_for_timeout(600)
    case('Change side', dd, lambda: '["fixed","1"' in p.evaluate('h826.weekSides()') and '"201"' not in p.evaluate('h826.weekSides()'))
    # E. side Scale
    def ee():
        r = side_row(p, 'Active'); r.get_by_role('button', name='Scale').click(); p.wait_for_timeout(300)
        d = p.locator('.recipe-scale-window').last; d.get_by_role('button', name='3×', exact=True).click(); redraw(p); d.get_by_role('button', name='Apply recipe scale').click(); p.wait_for_timeout(500)
    case('side Scale', ee, lambda: p.evaluate("h826.m(1,'Thursday',true)") == 3)
    # F. Other meal rename
    def ff():
        p.evaluate('h826.addExtra()'); p.wait_for_timeout(300); row = p.locator('.extra-meal-row', has_text='Popcorn').first
        row.locator('.side-arrow-toggle').click(); p.wait_for_timeout(300); row = p.locator('.extra-meal-row', has_text='Popcorn').first
        row.get_by_role('button', name='Edit side').click(); p.wait_for_timeout(300); d = p.get_by_role('dialog').last; d.locator('input').first.fill('Kettle corn'); redraw(p); d.get_by_role('button', name='Save').first.click(); p.wait_for_timeout(500)
    case('Other meal rename', ff, lambda: 'Kettle corn' in p.evaluate('h826.extras()'))
    # G. week card Scale
    def gg():
        p.evaluate("h826.week('Thursday')"); p.wait_for_timeout(300); d = p.locator('.recipe-scale-window').last; d.get_by_role('button', name='2×', exact=True).click(); redraw(p); d.get_by_role('button', name='Apply recipe scale').click(); p.wait_for_timeout(500)
    case('week card Scale', gg, lambda: p.evaluate("h826.m(100,'Thursday')") == 2)
    # H. Meal Groups row: Change side in the Sides box
    def hh():
        p.get_by_role('button', name='Meal Groups').last.click(); p.wait_for_timeout(500); p.evaluate('group121.open()'); p.wait_for_timeout(400); t.row(p, 100).scroll_into_view_if_needed()
        if t.row(p, 100).locator('.group-inline-actions').count() == 0: t.inline(p, 100); p.wait_for_timeout(300)
        r = t.row(p, 100); sr = r.locator('.inline-side-row').first
        if sr.locator('.inline-side-body').count() == 0: sr.locator('.side-arrow-toggle').click(); p.wait_for_timeout(400); sr = t.row(p, 100).locator('.inline-side-row').first
        sr.get_by_role('button', name='Change side').click(); p.wait_for_timeout(400); d = p.get_by_role('dialog').last
        swap_tick(p, d, 'Independent taco', 'Zulu soon'); redraw(p); d.get_by_role('button', name='Use this side').click(); p.wait_for_timeout(600)
    case('Meal Groups Change side', hh, lambda: '["fixed","2"' in p.evaluate('h826.rules()'))
    b.close()
bad = [r for r in results if not r[2]]
print('FAILURES', bad)
assert not bad
print('PASS v830')
