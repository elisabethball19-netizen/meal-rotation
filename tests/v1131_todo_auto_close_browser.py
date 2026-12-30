"""S385: Today's To-Do closes to its heading once everything is ticked; the eye and the X became two switches in Settings > Recipe to-dos.
Run: python3 tests/v1131_todo_auto_close_browser.py  (screenshots go to BATCH127_OUT)"""
import sys; from pathlib import Path; sys.path.insert(0,str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
sb.fixture.HOOK += r'''window.h1131={
 seed:()=>{follow126.rules();const e=recipePlanEntries(activePlanId).find(x=>x.linkedTo==null&&!x.meal.temporaryMeal),m=meals.find(m=>m.id===e.meal.id);m.makeAheadTasks=[{id:'w1',description:'Soak the beans overnight in a very large bowl of salted water',daysBefore:1},{id:'w2',description:'Thaw the bread',daysBefore:1}];persist();showTop=true;allMealsActive=false;groceryTabActive=false;rotationWeekOffset=0;render()},
 set:(k,v)=>{makeAheadDisplayPrefs[k]=v;saveMakeAheadDisplayPrefs();renderTodayTodo()},
 prefs:()=>makeAheadDisplayPrefs, render:()=>renderTodayTodo(), week:n=>{rotationWeekOffset=n;render()},
 saved:()=>todoCollapsed[0], undo:()=>document.getElementById('undo').click()
};'''
BOX='#todaysTodo'; ROWS='#todoTaskItems'; TICKS='#todaysTodo .make-ahead-reminder input'
def tick_all(p):
    for i in range(p.locator(TICKS).count()):
        box=p.locator(TICKS+':not(:checked)')
        if not box.count(): break
        box.first.click(); p.wait_for_timeout(60)
def settings(p):
    p.click('#settings'); p.wait_for_timeout(300)
    for title,last in (('Display',False),('Recipe to-dos',True)):
        s=p.locator('#settingsPanel summary',has_text=title); s=s.last if last else s.first
        if s.evaluate('n=>!n.parentElement.open'): s.click(); p.wait_for_timeout(300)
def switch(p,text): return p.locator('#settingsPanel .settings-display-option',has_text=text).locator('input')
def run(b,name):
    c,p,errors,_=sb.open_page(b,name); p.evaluate('h1131.seed()'); p.evaluate("h1131.set('showCompletedToday',true)")
    assert p.evaluate('h1131.prefs().autoCloseTodo') is True, 'on unless she turns it off'
    assert p.locator(TICKS).count()>=2
    assert p.locator(BOX+' .today-todo-heading button').count()==1, 'only the arrow is left in the heading'
    # S401: the arrow is on the right, in line with the day cards' arrows and as big, the title on the left
    for w in (320,412,360):
        p.set_viewport_size({'width':w,'height':800}); p.wait_for_timeout(150)
        a,d,t=p.evaluate('''()=>['.todo-collapse-toggle svg','.plan-meal-card .meal-actions-toggle svg','#todaysTodoHeading'].map(s=>{const r=document.querySelector(s).getBoundingClientRect();return [r.left+r.width/2,r.width,r.left]})''')
        assert abs(a[0]-d[0])<=.5 and a[1]==d[1] and t[2]<a[2],(w,a,d,t)
    p.locator(TICKS).first.click(); p.wait_for_timeout(1500)
    assert p.locator(ROWS).is_visible(), 'stays open while something is left'
    sb.shot(p,name,'1-one-left')
    tick_all(p); p.wait_for_timeout(200)
    assert p.locator(ROWS).is_visible(), 'the last tick shows for a moment'
    p.evaluate('h1131.render()')  # another redraw in between does not hold it open
    p.wait_for_timeout(1500)
    assert p.locator(BOX).count()==1 and p.locator(ROWS).is_hidden(), 'closes to its heading'
    assert p.locator('.todo-collapse-toggle').get_attribute('aria-expanded')=='false'
    assert p.evaluate('h1131.saved()') is False, 'the remembered collapse is untouched'
    sb.shot(p,name,'2-closed')
    # the arrow opens it, it stays open, and unticking and ticking again closes it again
    p.click('.todo-collapse-toggle'); p.evaluate('h1131.render()'); p.wait_for_timeout(1300)
    assert p.locator(ROWS).is_visible() and p.locator(TICKS+':checked').count()>=2
    p.locator(TICKS).first.click(); p.wait_for_timeout(1300); assert p.locator(ROWS).is_visible()
    p.locator(TICKS+':not(:checked)').first.click(); p.wait_for_timeout(1500); assert p.locator(ROWS).is_hidden()
    # Undo brings the last task back in an open list
    p.evaluate('h1131.undo()'); p.wait_for_timeout(500)
    assert p.locator(ROWS).is_visible() and p.locator(TICKS+':not(:checked)').count()==1
    tick_all(p); p.wait_for_timeout(1500); assert p.locator(ROWS).is_hidden()
    p.evaluate('h1131.week(1)'); p.wait_for_timeout(200); p.evaluate('h1131.week(0)'); p.wait_for_timeout(200)
    assert p.locator(ROWS).is_hidden(), 'still closed after looking at Next week'
    # Settings: X puts both back, the check keeps them
    settings(p); sb.shot(p,name,'3-settings')
    hide,auto=switch(p,'Hide completed to-dos'),switch(p,'Auto close the to-do list')
    assert not hide.is_checked() and auto.is_checked()
    hide.click(); auto.click(); p.wait_for_timeout(200)
    assert p.evaluate('[h1131.prefs().showCompletedToday,h1131.prefs().autoCloseTodo]')==[False,False]
    p.locator('#cancelSettings, #settingsCancel, [aria-label="Cancel settings"]').first.click(); p.wait_for_timeout(500)
    assert p.evaluate('[h1131.prefs().showCompletedToday,h1131.prefs().autoCloseTodo]')==[True,True], 'X undoes'
    # auto close off: everything ticked stays open
    p.evaluate("h1131.set('autoCloseTodo',false)"); p.wait_for_timeout(1300); assert p.locator(ROWS).is_visible()
    # hide completed: a ticked task goes, and a finished list goes away whole
    p.evaluate("h1131.set('autoCloseTodo',true)"); p.evaluate('h1131.undo()'); p.wait_for_timeout(400)
    p.evaluate("h1131.set('showCompletedToday',false)"); assert p.locator(TICKS).count()==1
    tick_all(p); p.wait_for_timeout(150); assert p.locator(BOX).count()==1
    p.wait_for_timeout(1500); assert p.locator(BOX).count()==0, 'nothing left to show'
    p.evaluate('h1131.undo()'); p.wait_for_timeout(400); assert p.locator(TICKS).count()==1
    # kept after a reload
    p.evaluate("h1131.set('autoCloseTodo',false)"); p.reload(); p.wait_for_function('window.h1131')
    assert p.evaluate('[h1131.prefs().showCompletedToday,h1131.prefs().autoCloseTodo]')==[False,False]
    assert not errors,errors; print('PASS',name,'S385'); c.close()
with sync_playwright() as pw:
    b=pw.chromium.launch(args=['--no-sandbox'])
    for n in ('index.html','meal-rotation-test.html'): run(b,n)
    b.close()
