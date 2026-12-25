"""v578-v580: the Breakfast/Lunch tip adds its tab; adding Lunch (6 recipes for 7 days) then Breakfast (sharing
Hard Boiled Eggs with Lunch) used to freeze the weekly planner (exponential search). Needs the board file:
BOARD=path/to/trello.json python3 tests/meal_tab_tips_browser.py (server on :8765)."""
import os, datetime
from playwright.sync_api import sync_playwright
BASE=os.environ.get('BASE','http://localhost:8765');BOARD=os.environ['BOARD']
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=os.environ.get('CHROME','/usr/bin/chromium'),args=['--no-sandbox'])
    for page in ['index.html','meal-rotation-test.html']:
        errs=[];x=b.new_context(viewport={'width':412,'height':860}).new_page();x.on('pageerror',lambda e:errs.append(str(e)))
        x.clock.install(time=datetime.datetime(2026,12,2,13,0))
        x.goto(f'{BASE}/{page}');x.wait_for_timeout(1500)
        x.get_by_role('button', name='Get started').click(); x.get_by_role('button', name='Every night').click();x.get_by_role('button',name='Next').click()
        x.get_by_role('button',name='Import a file').click();x.wait_for_timeout(500)
        x.locator('[aria-modal=true] input[type=file]').first.set_input_files(BOARD);x.locator('[aria-modal=true] button',has_text='Read recipe file').click();x.wait_for_timeout(3000)
        for _ in range(3):
            x.get_by_role('button',name='Next').click();x.wait_for_timeout(800)
        assert x.locator('#mealBottomNav button[data-destination=all]').count()==0, 'no Days with one tab'
        for g in ['Lunch','Breakfast']:
            x.locator('#mealBottomNav button[data-destination=groups]').click(timeout=5000);x.wait_for_timeout(600)
            x.locator('.master-category-title',has_text=g).first.click(timeout=5000);x.wait_for_timeout(600)
            tip=x.locator('.meal-tab-tip');assert 'too?' in tip.first.inner_text(), tip.first.inner_text()
            x.locator('.meal-tab-tip-add').first.click(timeout=5000);x.wait_for_timeout(900)
        tabs=[t.strip() for t in x.locator('.meal-plan-tabs [role=tab], .meal-plan-tabs button').all_inner_texts() if t.strip() and t.strip()!='+']
        assert tabs[:3]==['Breakfast','Lunch','Dinner'], tabs
        assert x.locator('#mealBottomNav button[data-destination=all]').count()==1, 'Days back with 2+ tabs'
        x.reload();x.wait_for_timeout(2500);assert len(x.inner_text('body'))>200 and not errs, errs
        if page=='index.html':
            # v589: her board's Lunch (6 recipes, 7 days) spreads its repeat: no recipe on back-to-back days in any tab, this week or next
            backs=x.evaluate("(()=>{const out=[];for(const p of mealPlans)for(const e of [getDisplayedWeekdayMealsForPlan(p.id===activePlanId?{...p,weekdayCategories,weekdayMealOverrides,weekdayRecipeFilters}:p),previewMealPlanAdvance(null,null,p.id).entries]){for(let i=1;i<e.length;i++)if(e[i].meal&&e[i-1].meal&&e[i].meal.id===e[i-1].meal.id)out.push(p.name+' '+e[i].day)}return out})()")
            assert not backs, backs
            # v588: one 3-recipe group on every day of Breakfast and Lunch never puts the same dish on both tabs the same day
            x.evaluate('''()=>{if(!cats.includes('Eggs'))cats.push('Eggs');for(const n of ['Scrambled','Poached','Fried'])meals.push({id:id++,name:n+' Eggs',cat:'Eggs',rotation:true,ingredients:['2 eggs'],instructions:[{type:'step',text:'Cook.'}]});for(const p of mealPlans)if(/breakfast|lunch/i.test(p.name)){const wc={};for(const d of weekdays)wc[d]=['Eggs'];if(p.id===activePlanId)weekdayCategories=wc;p.weekdayCategories=JSON.parse(JSON.stringify(wc))}saveActiveMealPlan();persist()}''')
            chk='''(()=>{const k=m=>weekTwinKeys(m),bad=[],by=new Map();for(const p of mealPlans)for(const e of getDisplayedWeekdayMealsForPlan(p.id===activePlanId?{...p,weekdayCategories,weekdayMealOverrides,weekdayRecipeFilters}:p))if(e.meal){(by.get(e.day)||by.set(e.day,[]).get(e.day)).push([p.id,e.meal])}for(const arr of by.values())for(let i=0;i<arr.length;i++)for(let j=i+1;j<arr.length;j++)if(arr[i][0]!==arr[j][0]&&k(arr[i][1]).some(q=>k(arr[j][1]).includes(q)))bad.push(arr[i][1].name);return bad})()'''
            # separate per-tab next-week previews are independent simulations, so check the real weeks: this week, then after Start next week (all tabs)
            assert not x.evaluate(chk), x.evaluate(chk)
            x.evaluate("()=>{advanceMealPlanWeek(null,true);render()}"); x.wait_for_timeout(600)
            assert not x.evaluate(chk), x.evaluate(chk)
        print('PASS',page,'v578-v580/v588 meal tab tips, Breakfast/Lunch/Dinner order, no freeze after adding both')
    b.close()
