"""v842 (O29): Meal Rotation writes Today's To-Do (and the next 6 days' not-done tasks) to the shared hand-off key
'sharedHandoffV1:mealTodos' for the Task Planner. Checks: same rows and wording as the Meals card, ticking updates done,
the test app writes only inside its sandbox, the backup does not include it. Run: python3 tests/v842_meal_todo_handoff_browser.py"""
import sys, json; from pathlib import Path; sys.path.insert(0,str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
sb.fixture.HOOK += r'''window.h842={
 prep:()=>{makeAheadDisplayPrefs.automaticMarinating=true;makeAheadDisplayPrefs.automaticDefrost=true;saveMakeAheadDisplayPrefs();const plan=mealPlans.find(p=>p.id===activePlanId),e=recipePlanEntries(plan.id).find(x=>x.linkedTo==null&&!x.meal.temporaryMeal);const m=meals.find(x=>x.id===e.meal.id);m.ingredients=['2 lb chicken thighs','1 lb frozen shrimp'];m.instructions=[{type:'step',text:'Marinate the chicken overnight in the sauce.'},{type:'step',text:'Thaw the shrimp, then cook everything.'}];persist();showTop=true;setMasterCategoriesView(false);groceryTabActive=false;aiTabActive=false;allMealsActive=false;rotationWeekOffset=0;renderList();return [e.day,m.name]},
 shown:()=>[...document.querySelectorAll('#todaysTodo .make-ahead-task-link')].map(x=>x.textContent),
 backup:()=>Object.keys(captureBackupStorage())};'''
def run(b,name):
    c,p,errors,_=sb.open_page(b,name)
    def raw(k):
        for o in c.storage_state()['origins']:
            for it in o['localStorage']:
                if it['name']==k: return it['value']
        return None
    def keys(): return [it['name'] for o in c.storage_state()['origins'] for it in o['localStorage']]; p.set_viewport_size({'width':360,'height':780})
    sandbox = name=='meal-rotation-test.html'; key=('mealRotationTestSandboxV1:' if sandbox else '')+'sharedHandoffV1:mealTodos'
    info=p.evaluate('h842.prep()'); p.wait_for_timeout(1800)
    shown=p.evaluate('h842.shown()'); assert shown, ('to-dos on Meals', info)
    r=raw(key); assert r, ('hand-off written', keys())
    if sandbox: assert raw('sharedHandoffV1:mealTodos') is None, 'test app never writes the real key'
    h=json.loads(r); print(name, json.dumps(h)[:600])
    assert h['app']=='meal-rotation' and h['version']==1 and h['today']=='2026-11-16', h
    assert [t['text'] for t in h['todos']]==shown, ([t['text'] for t in h['todos']], shown)
    assert all(t['meal']==info[1] and t['task'] and t['due'] and t['mealDate'] and t['done'] is False for t in h['todos']), h['todos']
    assert all(u['due']>h['today'] and not u['done'] for u in h['upcoming']), h['upcoming']
    assert 'sharedHandoffV1:mealTodos' not in p.evaluate('h842.backup()'), 'not in the backup'
    # tick the first to-do: the hand-off follows
    p.evaluate("document.querySelector('#todaysTodo .make-ahead-reminder input.check').click()"); p.wait_for_timeout(1800)
    h2=json.loads(raw(key)); assert any(t['done'] for t in h2['todos']) and len(h2['todos'])==len(h['todos']), h2['todos']
    assert not errors,errors; print('PASS',name,'v842 hand-off'); c.close()
with sync_playwright() as pw:
    b=pw.chromium.launch(args=['--no-sandbox'])
    for n in ('index.html','meal-rotation-test.html'): run(b,n)
    b.close()
