"""v849: Today's To-Do shows a to-do on its due day; after that only while unticked. One ticked on an earlier day is gone
(also from the Task Planner hand-off); one ticked today stays struck through until tomorrow. Run: python3 tests/v849_todo_due_day_browser.py"""
import sys, json; from pathlib import Path; sys.path.insert(0,str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
sb.fixture.HOOK += r'''window.h849={
 prep:()=>{makeAheadDisplayPrefs.automaticMarinating=true;makeAheadDisplayPrefs.automaticDefrost=true;makeAheadDisplayPrefs.showCompletedToday=true;saveMakeAheadDisplayPrefs();const plan=mealPlans.find(p=>p.id===activePlanId),e=recipePlanEntries(plan.id).find(x=>x.linkedTo==null&&!x.meal.temporaryMeal);const m=meals.find(x=>x.id===e.meal.id);m.ingredients=['2 lb chicken thighs','1 lb frozen shrimp'];m.instructions=[{type:'step',text:'Marinate the chicken overnight in the sauce.'},{type:'step',text:'Thaw the shrimp, then cook everything.'}];persist();showTop=true;setMasterCategoriesView(false);groceryTabActive=false;aiTabActive=false;allMealsActive=false;rotationWeekOffset=0;renderList();return true},
 rows:()=>todayTodoRows(null,0).map(i=>[i.task.description.split(' ')[0],i.due,!!i.complete]),
 shown:()=>[...document.querySelectorAll('#todaysTodo .make-ahead-reminder')].map(x=>[x.textContent.split(' ')[0],x.querySelector('input').checked]),
 tick:word=>{const box=[...document.querySelectorAll('#todaysTodo .make-ahead-reminder')].find(x=>x.textContent.startsWith(word)).querySelector('input');box.click();return true},
 yesterday:()=>{const t=mealTodoTickTimes();for(const k in t)t[k]='2026-11-15T18:00:00.000Z';rememberMealTodoTickTimes(t);renderTodayTodo();return Object.keys(t).length},
 handoff:()=>mealTodoHandoff().todos.map(t=>[t.task.split(' ')[0],t.done])
};'''
def run(b,name):
    c,p,errors,_=sb.open_page(b,name); p.evaluate('h849.prep()'); p.wait_for_timeout(800)
    rows=p.evaluate('h849.rows()'); print(name,rows)
    assert ['Defrost','2026-11-15',False] in rows and any(r[0]=='Marinate' and r[1]=='2026-11-16' for r in rows), rows
    # an unticked to-do from yesterday carries forward; ticked today it stays, struck through
    p.evaluate("h849.tick('Defrost')"); p.wait_for_timeout(500)
    assert ['Defrost',True] in p.evaluate('h849.shown()'), p.evaluate('h849.shown()')
    # ticked on an earlier day: gone from Today and from the hand-off
    assert p.evaluate('h849.yesterday()')>=1; p.wait_for_timeout(300)
    assert not any(r[0]=='Defrost' for r in p.evaluate('h849.shown()')), p.evaluate('h849.shown()')
    assert not any(r[0]=='Defrost' for r in p.evaluate('h849.handoff()')), p.evaluate('h849.handoff()')
    # today's to-do ticked today stays until tomorrow
    p.evaluate("h849.tick('Marinate')"); p.wait_for_timeout(500)
    assert ['Marinate',True] in p.evaluate('h849.shown()'), p.evaluate('h849.shown()')
    assert not errors,errors; print('PASS',name,'v849 due-day to-dos'); c.close()
with sync_playwright() as pw:
    b=pw.chromium.launch(args=['--no-sandbox'])
    for n in ('index.html','meal-rotation-test.html'): run(b,n)
    b.close()
