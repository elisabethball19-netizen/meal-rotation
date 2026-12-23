"""v936: Skip side asks 'Just this week' or 'Until I restore it', for recipe sides and typed sides.
Just this week leaves the side out of that week's groceries, card, make-ahead reminders and hand-off only; next week it is back by itself.
Cancel and Back skip nothing; next week's card says 'Just next week'; Restore, reload, Start next week, Meal Groups and Save as recipe.
Run: python3 tests/v936_skip_side_weeks_browser.py (360px shots in /tmp/v936)"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
from start_week_window_helper import register, enter_due_window
OUT = Path('/tmp/v936'); OUT.mkdir(exist_ok=True); register(sb.fixture)
sb.fixture.HOOK += r'''window.sk={
 main:()=>getDisplayedWeekdayMealsForPlan(mealPlans.find(p=>p.id===activePlanId)).find(x=>!x.linkedTo&&!x.meal.temporaryMeal),
 setup:()=>{for(const m of meals)if(m.cat==='Rice'&&m.id!==sk.main().meal.id){m.rotation=false;m.recipeStatus='up-next'}const v=meals.find(m=>m.id===12);v.preparationTasksV1=undefined;const e=sk.main(),s=groupServingSides(e.meal);s.push({id:'side-sk',type:'simple',always:true,name:'Sliced cucumbers',ingredients:[{id:'i1',text:'2 cucumbers'}]},{id:'side-rec',type:'fixed',always:true,mealId:'12',recipeId:'12'});saveGroupServingRules(e.meal,s);localStorage.setItem(ACTION_LABELS_KEY,'on');applyActionLabels();sk.show();return e.meal.name},
 show:()=>{showTop=true;allMealsActive=false;groceryTabActive=false;aiTabActive=false;renderList({readOnly:true})},
 groups:()=>{showTop=false;renderList({readOnly:true})},
 week:n=>{rotationWeekOffset=n;sk.show()},
 groc:(t,per)=>getGroceryContributions(true,per).filter(s=>s.original===t).length,
 off:(n,week)=>{const src=week?previewMealPlanAdvance(null,null,activePlanId):{plan:mealPlans.find(p=>p.id===activePlanId),entries:recipePlanEntries(activePlanId)},p=src.entries.find(x=>!x.linkedTo&&!x.emptyWeek),h=mealHandoffSides(src.plan,p,src.entries.filter(x=>x.linkedTo));return !h.names.includes(n)},
 ahead:week=>{const src=week?previewMealPlanAdvance(null,null,activePlanId):{plan:mealPlans.find(p=>p.id===activePlanId),entries:recipePlanEntries(activePlanId)},e=src.entries.find(x=>x.meal.id===12);return makeAheadSideOff(src.plan,src.entries,e,planEntryDate(src.plan,e))},
 raw:()=>[localStorage.getItem(SIDE_WEEK_SKIPS_KEY)||'{}',localStorage.getItem(SOMETIMES_LINKS_KEY)||'{}']
};'''
def run(b, name):
    tag = name.split('.')[0]; c, p, errors, _ = sb.open_page(b, name); p.set_viewport_size({'width': 360, 'height': 780})
    ev = p.evaluate; main = ev('sk.setup()'); p.wait_for_timeout(500); p.add_style_tag(content='#aiToast{display:none!important}')
    def row(t):
        card = p.locator('.plan-meal-card', has_text=main).first
        if not card.locator('.inline-side-row').count() or not card.locator('.inline-side-row').first.is_visible(): card.locator('.meal-actions-toggle').first.click(); p.wait_for_timeout(500)
        r = card.locator('.inline-side-row', has_text=t); tg = r.locator('.side-arrow-toggle')
        if tg.get_attribute('aria-expanded') != 'true': tg.click(); p.wait_for_timeout(500)
        return card.locator('.inline-side-row', has_text=t)
    def ask(t): row(t).get_by_role('button', name='Skip side').click(); p.wait_for_timeout(400); return p.get_by_role('dialog', name='Skip ' + t)
    g = lambda t, per: ev('([t,p])=>sk.groc(t,p)', [t, per])
    for t, ing in (('Sliced cucumbers', '2 cucumbers'), ('Green vegetables', '1 cup peas')):
        both = g(ing, 'both'); this = g(ing, 'rotation'); nxt = g(ing, 'next'); assert this >= 1 and nxt >= 1, (t, this, nxt, both)
        empty = ev('sk.raw()')
        d = ask(t); names = d.locator('button').evaluate_all("b=>b.map(x=>x.innerText.trim()||x.getAttribute('aria-label'))"); assert names == ['Just this week', 'Until I restore it', 'Cancel'], names
        p.screenshot(path=OUT / (tag + '-ask.png')); d.get_by_role('button', name='Cancel').click(); p.wait_for_timeout(400)
        d = ask(t); p.go_back(); p.wait_for_timeout(500); assert not p.get_by_role('dialog').count() and ev('sk.raw()') == empty and row(t).count(), 'Cancel and Back skip nothing'
        ask(t).get_by_role('button', name='Just this week').click(); p.wait_for_timeout(500)
        assert g(ing, 'rotation') < this and g(ing, 'next') == nxt, (t, g(ing, 'rotation'), this, g(ing, 'next'), nxt)
        assert ev('n=>sk.off(n,0)', t) and not ev('n=>sk.off(n,1)', t)
        if t == 'Green vegetables': assert ev('sk.ahead(0)') and not ev('sk.ahead(1)')
        r = row(t); assert 'side-sometimes-off' in r.get_attribute('class') and r.get_by_role('button', name='Restore side').count() == 1 and 'It comes back next week.' in r.inner_text(), r.inner_text()
        p.screenshot(path=OUT / (tag + '-week-' + t.split()[0] + '.png'))
        ev('sk.week(1)'); p.wait_for_timeout(500); r = row(t); assert 'side-sometimes-off' not in (r.get_attribute('class') or '') and r.get_by_role('button', name='Skip side').count() == 1, 'next week is not skipped'
        ev('sk.week(0)'); p.wait_for_timeout(500); row(t).get_by_role('button', name='Restore side').click(); p.wait_for_timeout(500); assert g(ing, 'rotation') == this and ev('sk.raw()') == empty, ev('sk.raw()')
    # next week's card: only next week
    ev('sk.week(1)'); p.wait_for_timeout(500); d = ask('Sliced cucumbers'); assert d.get_by_role('button', name='Just next week').count() == 1; d.get_by_role('button', name='Just next week').click(); p.wait_for_timeout(500)
    assert ev("sk.off('Sliced cucumbers',1)") and not ev("sk.off('Sliced cucumbers',0)"); row('Sliced cucumbers').get_by_role('button', name='Restore side').click(); p.wait_for_timeout(400); ev('sk.week(0)')
    # until restored: both weeks
    ask('Sliced cucumbers').get_by_role('button', name='Until I restore it').click(); p.wait_for_timeout(500); assert ev("sk.off('Sliced cucumbers',0)&&sk.off('Sliced cucumbers',1)") and 'until you restore it' in row('Sliced cucumbers').inner_text()
    row('Sliced cucumbers').get_by_role('button', name='Restore side').click(); p.wait_for_timeout(400)
    # this week, kept by a reload and by Save as recipe, over by itself after Start next week
    ask('Sliced cucumbers').get_by_role('button', name='Just this week').click(); p.wait_for_timeout(400); p.reload(); p.wait_for_timeout(900); assert ev("sk.off('Sliced cucumbers',0)")
    row('Sliced cucumbers').get_by_role('button', name='Save as recipe').click(); p.wait_for_timeout(800); p.locator('#editor .editor>.actions').get_by_role('button', name='Save').click(); p.wait_for_timeout(1200)
    assert ev("sk.off('Sliced cucumbers',0)&&!sk.off('Sliced cucumbers',1)"), 'the new recipe is skipped for the same week only'
    enter_due_window(p); ev('sk.show()'); p.locator('.rotation-week-controls button.start-week-text').click(); p.wait_for_timeout(500); p.get_by_role('dialog', name='Start next week', exact=True).locator('button.smallbtn', has_text='Start next week').click(); p.wait_for_timeout(900)
    assert not ev("sk.off('Sliced cucumbers',0)"), 'back by itself'
    # Meal Groups row asks too
    ev('sk.groups()'); p.wait_for_timeout(500); act = p.get_by_role('button', name='Recipe actions for ' + main, exact=True)
    for _ in range(12):
        if act.count() and act.first.is_visible(): break
        t = p.locator('.master-category-title[aria-expanded="false"]:visible')
        if not t.count(): break
        t.first.click(); p.wait_for_timeout(300)
    act.first.click(); p.wait_for_timeout(500); r = p.locator('.group-sides-box .inline-side-row', has_text='Green vegetables').first; r.locator('.side-arrow-toggle').click(); p.wait_for_timeout(500)
    p.locator('.group-sides-box .inline-side-row', has_text='Green vegetables').first.get_by_role('button', name='Skip side').click(); p.wait_for_timeout(400); p.get_by_role('button', name='Just this week').click(); p.wait_for_timeout(500)
    assert ev("sk.off('Green vegetables',0)&&!sk.off('Green vegetables',1)") and 'side-sometimes-off' in p.locator('.group-sides-box .inline-side-row', has_text='Green vegetables').first.get_attribute('class')
    assert not errors, errors; print('PASS', name); c.close()
if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for n in ('index.html', 'meal-rotation-test.html'): run(b, n)
        b.close()
