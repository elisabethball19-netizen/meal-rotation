"""v842 (O29): Meal Rotation writes Today's To-Do (and the next 6 days' not-done tasks) to the shared hand-off key
'sharedHandoffV1:mealTodos' for the Task Planner. Checks: same rows and wording as the Meals card, ticking updates done,
the test app writes only inside its sandbox, the backup does not include it. Run: python3 tests/v842_meal_todo_handoff_browser.py"""
import sys, json; from pathlib import Path; sys.path.insert(0,str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
sb.fixture.HOOK += r'''window.h842={
 prep:()=>{makeAheadDisplayPrefs.automaticMarinating=true;makeAheadDisplayPrefs.automaticDefrost=true;saveMakeAheadDisplayPrefs();const plan=mealPlans.find(p=>p.id===activePlanId),e=recipePlanEntries(plan.id).find(x=>x.linkedTo==null&&!x.meal.temporaryMeal);const m=meals.find(x=>x.id===e.meal.id);m.ingredients=['2 lb chicken thighs','1 lb frozen shrimp'];m.instructions=[{type:'step',text:'Marinate the chicken overnight in the sauce.'},{type:'step',text:'Thaw the shrimp, then cook everything.'}];persist();showTop=true;setMasterCategoriesView(false);groceryTabActive=false;aiTabActive=false;allMealsActive=false;rotationWeekOffset=0;renderList();return [e.day,m.name]},
 shown:()=>[...document.querySelectorAll('#todaysTodo .make-ahead-task-link')].map(x=>x.textContent),
 backup:()=>Object.keys(captureBackupStorage()), redraw:()=>renderTodayTodo(), edit:()=>{openEditor(meals[0].id);return editId!==null}, close:async()=>{await closeMealEditorWithPrompt();showTop=true;renderList();return editId===null}};'''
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
    # v845: ticks from the Task Planner (raw same-site key; the test app reads only inside its sandbox)
    tkey=('mealRotationTestSandboxV1:' if sandbox else '')+'sharedHandoffV1:mealTodoTicks'
    def put(ticks,k=tkey): p.evaluate("([k,v])=>{window.localStorage.setItem(k,v);window.dispatchEvent(new Event('focus'))}",[k,json.dumps({'app':'task-planner','version':1,'writtenAt':'2030-01-01T00:00:00Z','ticks':ticks})]); p.wait_for_timeout(1500)
    checks=lambda: p.evaluate("[...document.querySelectorAll('#todaysTodo .make-ahead-reminder input.check')].map(x=>x.checked)")
    first=[t for t in h2['todos'] if t['done']][0]; second=([t for t in h2['todos'] if not t['done']]+[None])[0]
    # an older tick than her own tap here does not land
    put([{'id':first['id'],'done':False,'at':'2000-01-01T00:00:00Z'}]); assert [t['done'] for t in json.loads(raw(key))['todos'] if t['id']==first['id']]==[True], 'older tick ignored'
    if sandbox:
        put([{'id':first['id'],'done':False,'at':'2099-01-01T00:00:00Z'}],'sharedHandoffV1:mealTodoTicks'); assert [t['done'] for t in json.loads(raw(key))['todos'] if t['id']==first['id']]==[True], 'test app ignores the real key'
        p.evaluate("window.localStorage.removeItem('sharedHandoffV1:mealTodoTicks')")
    # a newer untick lands, the Meals card and the hand-off follow
    import datetime; now=lambda: datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.%f')[:-3]+'Z'
    put([{'id':first['id'],'done':False,'at':now()}]); h3=json.loads(raw(key))
    assert not any(t['done'] for t in h3['todos']), h3['todos']; assert not any(checks()), checks()
    if second:
        put([{'id':first['id'],'done':False,'at':'2000-01-01T00:00:00Z'},{'id':second['id'],'done':True,'at':now()}]); h4=json.loads(raw(key))
        assert [t['id'] for t in h4['todos'] if t['done']]==[second['id']], h4['todos']; before=(checks(),p.evaluate('h842.shown()')); p.evaluate('h842.redraw()'); assert before==(checks(),p.evaluate('h842.shown()')), ('card redrawn', before)
    # bad data never breaks the app
    ok=p.evaluate('h842.shown()'); ok_raw=json.loads(raw(key))['todos']
    p.evaluate("([k])=>{window.localStorage.setItem(k,'{oops');window.dispatchEvent(new Event('focus'))}",[tkey]); p.wait_for_timeout(500)
    put([{'id':'nope','done':True,'at':now()},{'id':42}]); assert p.evaluate('h842.shown()')==ok and json.loads(raw(key))['todos']==ok_raw
    # survives reload: the tick is saved in the plan
    p.reload(); p.wait_for_timeout(2500); h5=json.loads(raw(key)); assert [t['done'] for t in h5['todos']]==[t['done'] for t in h4['todos']] if second else not any(t['done'] for t in h5['todos']), h5['todos']
    # v850: a tick that arrives while a recipe editor is open waits, then lands when the editor closes
    target=[t for t in h5['todos'] if t['due']==h5['today']][0]; want=not target['done']
    assert p.evaluate('h842.edit()')
    put([{'id':target['id'],'done':want,'at':now()}]); p.wait_for_timeout(1200)
    assert [t['done'] for t in json.loads(raw(key))['todos'] if t['id']==target['id']]==[target['done']], 'waits while editing'
    assert p.evaluate('h842.close()'); p.wait_for_timeout(1500)
    assert [t['done'] for t in json.loads(raw(key))['todos'] if t['id']==target['id']]==[want], ('lands after the editor closes', json.loads(raw(key))['todos'])
    assert 'sharedHandoffV1:mealTodoTicks' not in p.evaluate('h842.backup()')
    assert not errors,errors; print('PASS',name,'v842 hand-off + v845 ticks + v850 editor'); c.close()
with sync_playwright() as pw:
    b=pw.chromium.launch(args=['--no-sandbox'])
    for n in ('index.html','meal-rotation-test.html'): run(b,n)
    b.close()
