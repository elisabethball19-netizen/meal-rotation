"""v647: pinned-day swap lasts one week (+ Back to pinned), built-in Leftovers card in Other, simple-side Edit groceries pop-up.
Run: python3 tests/v647_pin_swap_leftovers_sides_browser.py [shots-dir]"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402

SHOTS = Path(sys.argv[1] if len(sys.argv) > 1 else '/tmp/v647'); SHOTS.mkdir(parents=True, exist_ok=True)
sb.fixture.HOOK += r'''window.v13={
 plan:()=>mealPlans.find(p=>p.id===activePlanId),
 slot:()=>{const plan=mealPlans.find(p=>p.id===activePlanId);const e=getDisplayedWeekdayMealsForPlan(plan).find(x=>x.cat&&x.cat!=='@day'&&x.linkedTo==null&&!x.occasional&&rotationGroupScheduled(plan,x.day,x.cat));return [e.day,e.cat]},
 info:(d,c)=>{const plan=mealPlans.find(p=>p.id===activePlanId);const e=getDisplayedWeekdayMealsForPlan(plan).filter(x=>x.day===d&&x.cat===c&&x.linkedTo==null);return {now:e.map(x=>x.meal?.name),pinned:e.some(x=>slotPinned(plan,x)),swap:!!plan.pinnedSwapsV1,next:previewMealPlanAdvance().entries.filter(x=>x.day===d&&x.cat===c&&x.linkedTo==null).map(x=>x.meal?.name)}},
 once:(d,c,n)=>{saveOneTimeMeal(d,c,n)},
 pin:(d,c)=>{const plan=mealPlans.find(p=>p.id===activePlanId);const e=getDisplayedWeekdayMealsForPlan(plan).find(x=>x.day===d&&x.cat===c&&x.linkedTo==null);setSlotPin(plan,e,true);renderList()},
 chooser:(d,c)=>{const plan=mealPlans.find(p=>p.id===activePlanId);const e=getDisplayedWeekdayMealsForPlan(plan).find(x=>x.day===d&&x.cat===c&&x.linkedTo==null);openWeekdayMealChooser(d,c,e.meal,false,{})},
 swapTo:(d,c)=>{const plan=mealPlans.find(p=>p.id===activePlanId);const cur=getDisplayedWeekdayMealsForPlan(plan).find(x=>x.day===d&&x.cat===c&&x.linkedTo==null);const m=meals.find(m=>m.cat===c&&String(m.id)!==String(cur.meal.id)&&!m.temporaryMeal);applyRecipeBulk([String(m.id)],{},{mealSelection:{planId:activePlanId,week:0,day:d,category:c,mealId:String(m.id),occasional:false},render:false});renderList();return m.name},
 clearSlot:(d,c)=>{const plan=mealPlans.find(p=>p.id===activePlanId);clearTemporarySlot(plan,d,c);saveActiveMealPlan();persist();renderList()},
 undo:()=>document.getElementById('undo')?.click(),
 left:()=>{const st=typeof testStorage!=='undefined'?testStorage:localStorage;st.removeItem(LEFTOVERS_CARD_KEY);meals=meals.filter(m=>!m.leftoversCard);const r=ensureLeftoversCard();renderList();return r},
 leftState:()=>{const m=leftoversCardMeal();return m&&{name:m.name,cat:m.cat,weekly:groupUsesRotation(m.cat),tidy:tidyFindings().empty.some(x=>x.leftoversCard)||tidyFindings().noSteps.some(x=>x.leftoversCard)}},
 again:()=>ensureLeftoversCard(),
 newOnce:(d,c)=>openCreateScheduledRecipe({planId:activePlanId,day:d,category:c,occasional:false}),
 groupsPage:c=>{showTop=false;editId=null;masterExpandedCategories.clear();masterExpandedCategories.add(c);render();},
 sideSetup:()=>{const plan=mealPlans.find(p=>p.id===activePlanId);const e=getDisplayedWeekdayMealsForPlan(plan).find(x=>x.cat&&x.linkedTo==null&&!x.occasional&&x.meal&&!x.meal.temporaryMeal);saveServingSession({planId:plan.id,day:e.day,cat:e.cat,mealId:String(e.meal.id),week:0},[{id:'side-test1',type:'simple',name:'Chips',always:false,ingredients:[{id:'i1',text:'Chips'},{id:'i2',text:'Salsa'}]}],JSON.stringify(servingSides(plan,e,getDisplayedWeekdayMealsForPlan(plan))));renderList();return [e.day,e.cat,e.meal.name]},
 sideGroc:d=>{const plan=mealPlans.find(p=>p.id===activePlanId);return groceryContributionsForPlan?groceryContributionsForPlan(plan).filter(x=>x.simpleSideId==='side-test1').map(x=>x.original):null},
 sideItems:()=>{const plan=mealPlans.find(p=>p.id===activePlanId);const e=getDisplayedWeekdayMealsForPlan(plan).find(x=>simpleSidesForEntry(plan,x).some(s=>s.id==='side-test1'));return e?simpleSidesForEntry(plan,e).find(s=>s.id==='side-test1').ingredients:null},
 slotMeals:(d,c)=>{const plan=mealPlans.find(p=>p.id===activePlanId);return getDisplayedWeekdayMealsForPlan(plan).filter(x=>x.day===d&&x.cat===c&&x.linkedTo==null).map(x=>[x.meal.name,!!x.meal.leftoversCard,!!x.meal.temporaryMeal])},
 offKeep:()=>simpleSideIngredients('A\nB',[{id:'1',text:'A',off:true},{id:'2',text:'B'}]).map(x=>[x.id,!!x.off]),
 openSide:()=>openSimpleSideGroceries({id:'x',name:'Chips',ingredients:[{id:'a',text:'Tortilla chips (family-size bag, the restaurant-style kind)'},{id:'b',text:'Salsa',off:true}]},next=>{window.__sideSaved=next})};'''


def run(browser, name):
    c, p, errors, prefix = sb.open_page(browser, name, width=360)
    ev = p.evaluate; tag = 'test' if 'test' in name else 'app'
    d, cat = ev('v13.slot()')
    # ---- 1. pinned one-off swapped for a week, then Back to pinned (through the real chooser)
    ev('([d,c])=>v13.once(d,c,"Leftovers")', [d, cat]); p.wait_for_timeout(300); ev('([d,c])=>v13.pin(d,c)', [d, cat]); p.wait_for_timeout(300)
    got = ev('([d,c])=>v13.info(d,c)', [d, cat]); assert got['now'] == ['Leftovers'] and got['pinned'], got
    swapped = ev('([d,c])=>v13.swapTo(d,c)', [d, cat]); p.wait_for_timeout(400)
    got = ev('([d,c])=>v13.info(d,c)', [d, cat]); assert got['now'] == [swapped] and got['swap'] and got['next'] == ['Leftovers'], ('swap is one week only', got)
    ev('([d,c])=>v13.chooser(d,c)', [d, cat]); p.wait_for_timeout(500)
    back = p.locator('.weekday-back-to-pinned'); assert back.count() == 1 and 'Back to pinned: Leftovers' in back.inner_text(), 'Back to pinned row'
    p.screenshot(path=str(SHOTS / (tag + '-1-chooser-back.png')))
    back.click(); p.wait_for_timeout(600)
    got = ev('([d,c])=>v13.info(d,c)', [d, cat]); assert got['now'] == ['Leftovers'] and got['pinned'] and not got['swap'], ('back restores the pinned one-off', got)
    # undo goes back to the swapped meal
    ev('v13.undo()'); p.wait_for_timeout(500)
    got = ev('([d,c])=>v13.info(d,c)', [d, cat]); assert got['now'] == [swapped], ('undo', got)
    # ---- 1b. pinned regular recipe: swap, next week brings it back, Back to pinned restores now
    ev('([d,c])=>v13.clearSlot(d,c)', [d, cat]); p.wait_for_timeout(300); ev('([d,c])=>v13.pin(d,c)', [d, cat]); p.wait_for_timeout(300)
    pinned_name = ev('([d,c])=>v13.info(d,c)', [d, cat])['now'][0]
    sw2 = ev('([d,c])=>v13.swapTo(d,c)', [d, cat]); p.wait_for_timeout(400)
    got = ev('([d,c])=>v13.info(d,c)', [d, cat]); assert got['now'] == [sw2] and got['next'] == [pinned_name], ('regular swap one week', pinned_name, got)
    ev('([d,c])=>v13.chooser(d,c)', [d, cat]); p.wait_for_timeout(500)
    assert ('Back to pinned: ' + pinned_name) in p.locator('.weekday-back-to-pinned').inner_text()
    p.locator('.weekday-back-to-pinned').click(); p.wait_for_timeout(600)
    got = ev('([d,c])=>v13.info(d,c)', [d, cat]); assert got['now'] == [pinned_name] and got['pinned'] and not got['swap'], ('regular back', got)
    # ---- 2. Leftovers card: Other group, not weekly, Tidy skips it, created once
    assert ev('v13.left()') is True
    st = ev('v13.leftState()'); assert st == {'name': 'Leftovers', 'cat': 'Other', 'weekly': False, 'tidy': False}, st
    assert ev('v13.again()') is False, 'created once'
    # typing Leftovers as a new one-time meal uses the built-in card
    ev('([d,c])=>v13.newOnce(d,c)', [d, cat]); p.wait_for_timeout(500)
    p.fill('#name', 'leftovers'); p.locator('#scheduledOneTime').check(); p.wait_for_timeout(200)
    p.locator('button[aria-label="Save"]').last.click(); p.wait_for_timeout(800)
    now = ev('([d,c])=>v13.slotMeals(d,c)', [d, cat])
    assert now == [['Leftovers', True, False]], now
    # chooser search finds it
    ev('([d,c])=>v13.chooser(d,c)', [d, cat]); p.wait_for_timeout(500)
    assert 'Leftovers' not in ''.join(p.locator('.weekday-back-to-pinned').all_inner_texts()), 'no Back to pinned: Leftovers when Leftovers is already there'
    p.locator('.weekday-meal-picker button[aria-label*="Search" i]').first.click(); p.wait_for_timeout(300)
    p.keyboard.type('leftov'); p.wait_for_timeout(500)
    assert p.locator('.weekday-meal-picker').get_by_text('Leftovers', exact=True).count() >= 1, 'chooser search finds Leftovers'
    p.screenshot(path=str(SHOTS / (tag + '-2-chooser-search.png')))
    p.keyboard.press('Escape'); p.wait_for_timeout(300)
    ev('()=>document.querySelectorAll(".weekday-meal-picker").forEach(b=>b.closest("[role=dialog],div")?.parentElement?.remove?.())')
    # ---- 3. simple-side Edit groceries pop-up looks/acts like the recipe one
    ev('v13.openSide()'); p.wait_for_timeout(400)
    dlg = p.locator('.simple-side-groceries')
    assert dlg.locator('h3').inner_text() == 'Edit groceries'
    assert 'whenever Chips is scheduled' in dlg.locator('.grocery-purpose-note').inner_text()
    assert dlg.locator('.grocery-save-note').count() == 0, 'no recipe save note'
    assert dlg.locator('.grocery-include-switch').count() == 2 and dlg.locator('.grocery-include-edit').count() == 2
    assert dlg.locator('input[placeholder="Add an ingredient"]').count() == 1
    assert dlg.locator('[aria-label="Select all"]').count() == 1 and dlg.locator('[aria-label="Deselect all"]').count() == 1
    p.screenshot(path=str(SHOTS / (tag + '-3-side-groceries.png')))
    dlg.locator('input[placeholder="Add an ingredient"]').fill('Lime'); dlg.get_by_role('button', name='Add').click(); p.wait_for_timeout(200)
    dlg.locator('.grocery-include-switch').nth(1).check(); dlg.locator('.grocery-include-switch').nth(0).uncheck()
    dlg.locator('[aria-label="Save"]').click(); p.wait_for_timeout(400)
    saved = ev('window.__sideSaved'); assert [(x['text'], x.get('off', False)) for x in saved] == [('Tortilla chips (family-size bag, the restaurant-style kind)', True), ('Salsa', False), ('Lime', False)], saved
    # the off flag survives the side's save path, and off items stay off the shopping list
    assert ev('v13.offKeep()') == [['1', True], ['2', False]]
    assert not errors, errors
    c.close(); print('PASS', name, 'v647 pin swap, Leftovers, side groceries')


if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for nm in ('index.html', 'meal-rotation-test.html'):
            run(b, nm)
