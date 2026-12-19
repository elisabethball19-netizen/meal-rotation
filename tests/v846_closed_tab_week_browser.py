"""v846 (O30): a meal tab left closed stays on the current week. An empty tab that fell behind moves to the current week by
itself (on open, on tab switch, on a new day; no Undo step); a behind tab with meals gets the Start next week prompt when opened.
Run: python3 tests/v846_closed_tab_week_browser.py"""
import sys; from pathlib import Path; sys.path.insert(0,str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
sb.fixture.HOOK += r'''window.h846={
 make:(name,stale)=>{createMealPlan(name);const p=mealPlans.find(x=>x.name===name&&x.id===activePlanId);p.mealPlanWeekStartV1=stale;saveActiveMealPlan(false);persist();return p.id},
 stale:(id,date)=>{const p=mealPlans.find(x=>x.id===id);p.mealPlanWeekStartV1=date;saveActiveMealPlan(false);return true},
 week:id=>cookingLocalDate(mealPlanWeekStart(mealPlans.find(x=>x.id===id))), now:()=>cookingLocalDate(cookingPlanningWeekStart()),
 first:()=>mealPlans[0].id, open:id=>{loadMealPlan(id);return true}, depth:()=>history.length,
 prompt:()=>!!document.querySelector('.start-next-week-dialog'), close:()=>{document.querySelector('.start-next-week-dialog')?.remove();return true},
 pending:id=>{const p=mealPlans.find(x=>x.id===id);p.pendingNextWeekV1={weekdayCategories:{}};saveActiveMealPlan(false);return true},
 unprompt:()=>{(typeof testStorage!=='undefined'?testStorage:localStorage).removeItem('mealRotationStartWeekPromptedV1');return 1},
 pastPending:id=>{const p=mealPlans.find(x=>x.id===id);p.pendingNextWeekV1={version:1,week:'2026-10-27',choices:{}};saveActiveMealPlan(false);return true},
 hasPending:id=>!!mealPlans.find(x=>x.id===id).pendingNextWeekV1,
 day:()=>{makeAheadLocalDay='2000-01-01';syncMakeAheadLocalDay();return true}
};'''
def run(b,name):
    c,p,errors,_=sb.open_page(b,name); p.wait_for_timeout(600)
    for _ in range(3):
        if p.evaluate('h846.prompt()'): p.evaluate('h846.close()')
    now=p.evaluate('h846.now()'); first=p.evaluate('h846.first()'); fweek=p.evaluate('k=>h846.week(k)',first)
    # 1. an empty tab that fell behind catches up when she switches to it, without an Undo step
    snack=p.evaluate("h846.make('Snacks','2026-10-20')"); p.evaluate('k=>h846.open(k)',first); p.wait_for_timeout(300)
    for _ in range(3):
        if p.evaluate('h846.prompt()'): p.evaluate('h846.close()')
    p.evaluate("k=>h846.stale(k,'2026-10-20')",snack); assert p.evaluate('k=>h846.week(k)',snack)=='2026-10-20'
    depth=p.evaluate('h846.depth()'); p.evaluate('k=>h846.open(k)',snack); p.wait_for_timeout(700)
    assert p.evaluate('k=>h846.week(k)',snack)==now, ('empty tab caught up', p.evaluate('k=>h846.week(k)',snack), now)
    assert p.evaluate('h846.depth()')==depth, 'no Undo step'; assert not p.evaluate('h846.prompt()'), 'no prompt for an empty tab'
    # 2. on a new day (or coming back to the app) while she is on another tab
    p.evaluate('k=>h846.open(k)',first); p.wait_for_timeout(600); p.evaluate('h846.close()')
    p.evaluate("k=>h846.stale(k,'2026-10-27')",snack); p.evaluate('h846.day()'); p.wait_for_timeout(300)
    assert p.evaluate('k=>h846.week(k)',snack)==now, 'caught up on a new day'
    # 3. after a reload (saved)
    p.evaluate("k=>h846.stale(k,'2026-10-27')",snack); p.reload(); p.wait_for_timeout(2500)
    assert p.evaluate('k=>h846.week(k)',snack)==now, 'caught up on open'
    for _ in range(3):
        if p.evaluate('h846.prompt()'): p.evaluate('h846.close()')
    # 4. something set for next week: left for Start next week
    p.evaluate("k=>h846.stale(k,'2026-10-27')",snack); p.evaluate('k=>h846.pending(k)',snack); p.evaluate('k=>h846.open(k)',snack); p.wait_for_timeout(300)
    assert p.evaluate('k=>h846.week(k)',snack)=='2026-10-27', 'pending tab not moved'
    # 4b (v848). a next-week plan for a week already past no longer holds the tab back; it is dropped
    p.evaluate('k=>h846.pastPending(k)',snack); p.evaluate('k=>h846.open(k)',first); p.wait_for_timeout(300); p.evaluate('h846.close()'); p.evaluate('k=>h846.open(k)',snack); p.wait_for_timeout(300)
    assert p.evaluate('k=>h846.week(k)',snack)==now and not p.evaluate('k=>h846.hasPending(k)',snack), 'past next-week plan dropped'
    # 5. a tab with meals is never moved by itself; when behind, opening it asks Start next week
    assert p.evaluate('k=>h846.week(k)',first)==fweek
    p.evaluate('k=>h846.open(k)',first); p.wait_for_timeout(300); p.evaluate('h846.close()')
    p.evaluate("k=>h846.stale(k,'2026-10-20')",first); p.evaluate('h846.unprompt()')
    p.evaluate("k=>h846.open(k)",snack); p.wait_for_timeout(200); p.evaluate('h846.close()'); p.evaluate('k=>h846.open(k)',first); p.wait_for_timeout(900)
    assert p.evaluate('k=>h846.week(k)',first)!=now, 'tab with meals not moved by itself'
    assert p.evaluate('h846.prompt()'), 'Start next week asked when opening a behind tab'
    assert not errors,errors; print('PASS',name,'v846 closed tabs stay current'); c.close()
with sync_playwright() as pw:
    b=pw.chromium.launch(args=['--no-sandbox'])
    for n in ('index.html','meal-rotation-test.html'): run(b,n)
    b.close()
