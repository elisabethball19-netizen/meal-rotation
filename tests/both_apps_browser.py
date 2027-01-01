"""S466: both real apps side by side, through their own windows, the way a phone uses them: only one is on screen, the other is open behind it ('alive'), asleep ('frozen': no timers,
no news until it is back) or closed. Needs the task-planner repository next to this one. Made-up data only, regular apps, 360px. World (below) is there for other tests of the two apps too.
Random adds, moves, longer and shorter stays, renames, deletes, Undo and two changes in a row, in either app; after each both must list the same. Then Undo and Redo of adding and deleting,
Undo of an event the other app had by itself, and the days and food here before the other app has read a change (S471). Run: python3 tests/both_apps_browser.py [seed] [seconds]   (FAST=1 switches apps at once after saving)"""
import json, random, sys, threading, time
from datetime import date, datetime, timedelta, timezone
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]; TASKS=ROOT.parent/'task-planner'
sys.path.insert(0,str(ROOT/'tests'))
from v1165_week_tabs_browser import Quiet, SEED
class Both(Quiet):
    def translate_path(self,path):
        if path.startswith('/tasks/'): self.directory=str(TASKS); path=path[6:]
        else: self.directory=str(ROOT)
        return super().translate_path(path)
# An app that isn't on screen is hidden; 'frozen' also gets no timers and no news until it is back, like a phone does.
INIT='''(()=>{let hidden=false,frozen=false;const late=[],news=[];
Object.defineProperty(document,'hidden',{get:()=>hidden,configurable:true});Object.defineProperty(document,'visibilityState',{get:()=>hidden?'hidden':'visible',configurable:true});
const st=window.setTimeout;window.setTimeout=(f,ms,...a)=>st(()=>{if(frozen)late.push(()=>f(...a));else f(...a)},ms);
window.addEventListener('storage',e=>{if(frozen&&!e.__late){e.stopImmediatePropagation();news.push([e.key,e.oldValue,e.newValue])}},true);
window.__away=f=>{hidden=true;document.dispatchEvent(new Event('visibilitychange'));window.dispatchEvent(new Event('blur'));frozen=!!f};
window.__back=()=>{const was=frozen;frozen=false;hidden=false;if(was){for(const [key,oldValue,newValue] of news.splice(0)){const e=new StorageEvent('storage',{key,oldValue,newValue});e.__late=true;window.dispatchEvent(e)}late.splice(0).forEach(f=>f())}document.dispatchEvent(new Event('visibilitychange'));window.dispatchEvent(new Event('focus'))};
if(location.pathname.startsWith('/tasks')){}else for(const k of [""])localStorage.setItem(k+"mealRotationBackupNudgeV1",'{"first":"2026-12-25","asked":"2029-12-31"}')})()'''
import os
FAST=os.environ.get('FAST')
class World:
    def __init__(s,b,base,now=datetime(2027,1,1,19,tzinfo=timezone.utc),mode='alive',seed=True,size=(360,740)):
        s.c=b.new_context(viewport={'width':size[0],'height':size[1]},is_mobile=True,has_touch=True,service_workers='block',timezone_id='America/Boise')
        s.c.clock.install(time=now); s.c.add_init_script(INIT); s.base=base; s.mode=mode; s.pages={}; s.errors=[]; s.on=None
        s.c.route(lambda u: not u.startswith(base), lambda r:r.abort())
        if seed: s.seed()
    url={'B':'index.html','C':'tasks/index.html','D':'tasks/today/index.html'}
    def wait(s,ms=1000): s.p.wait_for_timeout(20); s.c.clock.run_for(ms); s.p.wait_for_timeout(40)
    def go(s,a,mode=None):
        """put app a on screen, the other one goes to the back the way `mode` says"""
        if s.on and s.on!=a and s.on in s.pages:
            m=mode or s.mode; q=s.pages[s.on]
            if m=='closed': q.goto(s.base+'LICENSE-none') ; q.close(); del s.pages[s.on]
            else: q.evaluate('f=>__away(f)',m=='frozen')
        if a in s.pages:
            s.p=s.pages[a]
            if s.on!=a: s.p.evaluate('()=>__back()')
        else:
            p=s.c.new_page(); p.set_default_timeout(4000); s.pages[a]=s.p=p
            p.on('pageerror',lambda e,a=a:s.errors.append(f'{a} {e}')); p.on('console',lambda m,a=a:s.errors.append(f'{a} {m.text}') if m.type=='error' and 'ERR_' not in m.text and 'Failed to load' not in m.text else None)
            p.goto(s.base+s.url[a]); p.wait_for_timeout(150)
        s.on=a; s.wait(1500); return s.p
    def b(s,code,arg=None): return s.pages['B'].evaluate(code,arg)
    def t(s,code,arg=None): return s.pages['C'].evaluate(code,arg)
    def seed(s):
        p=s.go('B'); p.evaluate('quickStartSampleWeek()'); s.wait(1500)
        no=p.get_by_text('Not now',exact=True)
        if no.count(): no.first.click()
        p.evaluate(SEED); p.evaluate('()=>{showMealPlanTabs=false;renderList()}'); s.wait(500)
    def seed_tasks(s,tasks=(),start=None):
        s.t('''([tasks,start])=>{commitChange('x',d=>{d.settings.setupDone=true;d.settings.holidays={off:[]};if(start!==null)d.settings.weekStartDay=start;for(const t of tasks)d.tasks.push(makeTask({minutes:30,...t}))});refreshWeek();noteBackup({asked:'2029-01-01'});undoStack=[];redoStack=[];renderView()}''',[list(tasks),start]); s.wait(300)
    board=lambda s:sorted(s.b("()=>sharedEventGroups().map(g=>[g.name,eventKind(mealPlans.find(p=>p.id==g.plan).id,g),g.from,g.to])"))
    tasks=lambda s:sorted(s.t("()=>appData.events.filter(isRange).map(e=>[e.name,e.kind,e.date,e.endDate])"))
    # ---- through the windows
    def c_open(s,name): s.t("n=>{const e=appData.events.find(x=>x.name===n);openEventDialog(e,nextOccurrence(e,todayString())||e.date)}",name); s.wait(200)
    def c_dates(s,a,b_):
        p=s.p; p.locator('.form-dialog [data-field=dates]').click(); s.wait(200)
        for d in (a,b_):
            for _ in range(40):
                day=p.locator(f'.form-dialog [data-date="{d}"]:visible, .form-dialog [data-day="{d}"]:visible')
                if day.count(): break
                first=p.evaluate("()=>{const x=[...document.querySelectorAll('.form-dialog [data-date],.form-dialog [data-day]')].map(e=>e.dataset.date||e.dataset.day).sort();return x[Math.floor(x.length/2)]}")
                p.locator('.form-dialog').last.locator('[aria-label="Next month"]' if d>first else '[aria-label="Previous month"]').click(); s.wait(50)
            day.last.click(); s.wait(50)
        s.c_save()
    def c_save(s): s.p.locator('.form-dialog').last.locator('[data-dialog-act=save]').click(); s.wait(20 if FAST else 700)
    def c_add(s,kind,name,a,b_,guests=None):
        s.t("d=>openEventDialog(null,d)",a); s.wait(150); p=s.p; p.locator(f'.form-dialog [data-kind={kind}]').click(); p.locator('.form-dialog [data-field=name]').fill(name); s.c_dates(a,b_)
        if guests: p.locator('.form-dialog [data-field=guests]').fill(str(guests))
        s.c_save()
        if p.locator('.form-dialog').count(): p.go_back(); s.wait(300)
    def c_move(s,name,a,b_): s.c_open(name); s.c_dates(a,b_); s.c_save()
    def c_rename(s,name,new): s.c_open(name); s.p.locator('.form-dialog [data-field=name]').fill(new); s.c_save()
    def c_delete(s,name,both=True):
        s.c_open(name); s.p.get_by_label('Delete',exact=True).last.click(); s.wait(300)
        o=s.p.locator('.choice-option',has_text='Delete it in both apps' if both else 'Delete it only here')
        asked=o.count()
        if asked: o.first.click(); s.wait(500)
        return bool(asked)
    def group(s,name): return s.b("n=>sharedEventGroups().find(g=>g.name===n)",name)
    def b_open(s,name): g=s.group(name); s.b("([a,b])=>openPlanAheadDialog(a,b,true)",[g['from'],g['to']]); s.wait(200)
    def b_save(s): s.p.get_by_label('Save planned meals').click(); s.wait(20 if FAST else 1000)
    def b_dates(s,text): f=s.p.locator('.plan-ahead-dialog .plan-ahead-date-field').first; f.fill(text); f.press('Enter'); f.blur(); s.wait(100)
    def b_add(s,name,text,kind):
        s.b("()=>openPlanAheadDialog()"); s.wait(150); s.p.locator('.plan-ahead-plus').click(); s.wait(150); s.b_dates(text); s.p.locator(f'.event-kind-choice input[value={kind}]').check(); s.p.locator('.plan-name-field').fill(name); s.wait(100); s.b_save(); s.p.locator('.plan-ahead-dialog .meal-unified-actions button').last.click(); s.wait(100)
    def b_move(s,name,text): s.b_open(name); s.b_dates(text); s.b_save()
    def b_rename(s,name,new): s.b_open(name); s.p.locator('.plan-name-field').fill(new); s.b_save()
    def b_delete(s,name,both=True):
        s.b_open(name); s.p.locator('.plan-event-delete').click(); s.wait(200); a=s.p.locator('.event-menu-ask')
        if a.count(): a.get_by_text('Delete it in both apps' if both else 'Delete it only here').first.click(); s.p.get_by_label('Use this choice').click(); s.wait(300); return True
        return False
    def b_undo(s): s.b("()=>document.getElementById('undo').click()"); s.wait(800)
    def c_undo(s): s.t("()=>undoChange()"); s.wait(500)
def serve():
    srv=ThreadingHTTPServer(('127.0.0.1',0),partial(Both,directory=str(ROOT))); threading.Thread(target=srv.serve_forever,daemon=True).start(); return f'http://127.0.0.1:{srv.server_port}/'
def lab(a,b): f=lambda d:d.strftime('%b ')+str(d.day); return f(a) if a==b else f(a)+' to '+f(b)
def random_changes(b,base,seed,secs):
    r=random.Random(seed); w=World(b,base,now=datetime(2027,1,1,19,tzinfo=timezone.utc)); w.go('C'); w.seed_tasks([dict(id='v',name='Vacuum',kind='turn',every=1,unit='week',lastDone='2026-12-25')],0)
    want={}; n=0; log=[]; t0=time.time(); today=date(2027,1,1); steps=0
    def slot(name=None):
        used=[(a,c) for k,(_,a,c) in want.items() if k!=name]
        while 1:
            a=today+timedelta(r.choice([r.randint(0,13),r.randint(0,60),r.randint(20,300)])); c=a+timedelta(r.randint(0,6))
            if all(c<x-timedelta(1) or a>y+timedelta(1) for x,y in used): return a,c
    def move(name):
        k,a,c=want[name]; how=r.choice(['any','longer','shorter','shift'])
        if how=='any': return slot(name)
        if how=='longer': na,nc=a,c+timedelta(r.randint(1,3))
        elif how=='shorter': na,nc=a,max(a,c-timedelta(r.randint(1,3)))
        else: d=timedelta(r.randint(1,4)); na,nc=a+d,c+d
        return (na,nc) if all(nc<x-timedelta(1) or na>y+timedelta(1) for q,(_,x,y) in want.items() if q!=name) else slot(name)
    while time.time()-t0<secs:
        app=r.choice('BC'); mode=r.choice(['alive','frozen','closed']); w.go(app,mode); k=r.choice(['add','move','move','move','rename','delete','delete','undo','twice']) if want else 'add'
        if len(want)>=5 and k=='add': k='delete'
        before=dict(want); op=(app,mode,k)
        try:
            def one(k):
                nonlocal n
                if k=='add' or not want:
                    n+=1; name=f'{r.choice(["Zed","Kip","Ola","Uma","Wim"])}{n}'; a,c=slot(); kind=r.choice(['trip','company']); want[name]=(kind,a,c)
                    (w.c_add(kind,name,str(a),str(c)) if app=='C' else w.b_add(name,lab(a,c),kind)); return name,lab(a,c)
                name=r.choice(list(want)); kind,a,c=want[name]
                if k=='move':
                    a,c=move(name); want[name]=(kind,a,c); (w.c_move(name,str(a),str(c)) if app=='C' else w.b_move(name,lab(a,c))); return name,lab(a,c)
                if k=='rename':
                    n+=1; new=f'Name{n}'; want[new]=want.pop(name); (w.c_rename if app=='C' else w.b_rename)(name,new); return name,new
                if k=='delete': del want[name]; asked=(w.c_delete if app=='C' else w.b_delete)(name); return name,asked
            if k=='undo': op+=(one(r.choice(['add','move','rename'])),); (w.c_undo if app=='C' else w.b_undo)(); want.clear(); want.update(before)
            elif k=='twice': op+=(one('move'),one('move'),one('rename'))
            else: op+=(one(k),)
        except Exception as e:
            raise AssertionError(f'seed {seed} step {steps} ERR',op,str(e)[:500])
        log.append(op); steps+=1
        other='B' if app=='C' else 'C'; w.go(other,r.choice(['alive','frozen','closed'])); got1=w.board() if other=='B' else w.tasks(); exp=sorted([q,k_,str(a),str(c)] for q,(k_,a,c) in want.items())
        w.go(app,'alive'); got2=w.board() if app=='B' else w.tasks()
        if got1!=exp or got2!=exp: raise AssertionError(f'seed {seed} step {steps} {op}\n  want {exp}\n  {other} {got1}\n  {app} {got2}\n  before {log[-4:]}')
    assert not w.errors,w.errors[:3]; w.c.close(); print('PASS random changes, seed',seed,steps,'steps')

def undo_and_redo(b,base,first,op,mode):
    w=World(b,base,mode=mode); w.go('C'); w.seed_tasks(); w.go(first); o='C' if first=='B' else 'B'; lake=[['Lake','trip','2027-01-20','2027-01-22']]
    add=lambda:w.b_add('Lake','Jan 20 to Jan 22','trip') if first=='B' else w.c_add('trip','Lake','2027-01-20','2027-01-22')
    look=lambda:(w.go(o),w.go(first),w.go('B','alive'),w.go('C','alive')) and (w.board(),w.tasks())
    add(); w.go(o); w.go(first)
    if op=='delete': (w.b_delete if first=='B' else w.c_delete)('Lake'); w.go(o); w.go(first)
    gone,there=([],[]),(lake,lake); (w.b_undo if first=='B' else w.c_undo)(); got=look(); want=gone if op=='add' else there; assert got==want,('undo',first,op,mode,got)
    w.go(first); w.b("()=>document.getElementById('redo').click()") if first=='B' else w.t('()=>redoChange()'); w.wait(800); got=look(); want=there if op=='add' else gone; assert got==want,('redo',first,op,mode,got)
    assert not w.errors,w.errors; w.c.close(); print('PASS Undo and Redo of',op,'in',first,mode)
def its_own(b,base):
    w=World(b,base); w.go('C'); w.seed_tasks(); w.c_add('company','Keep','2027-03-02','2027-03-03'); w.go('B'); w.p.evaluate('()=>__away(true)'); w.on=None; w.go('C'); w.c_add('company','Gran','2027-01-20','2027-01-22')
    w.b("""()=>{clearTimeout(sharedEventsTimer);const n={...planNamesFor()};for(const d of ['2027-01-20','2027-01-21','2027-01-22'])n[d]='Gran visits';savePlannedMeals(activePlanId,plannedMealsFor().map(p=>({...p})),n,[],{name:'Gran visits',kind:'company',on:'2027-01-22'})}""")
    w.go('B'); w.go('C'); w.go('B'); w.b_undo(); w.go('C'); w.go('B'); w.go('C'); assert any(x[0]=='Gran' for x in w.tasks()),w.tasks(); w.c.close(); print('PASS Undo leaves an event the other app had by itself')
def days_at_once(b,base,mode):
    # S471: new dates or a new name set here show on the days and in the food for it before Smorgas Chored has read them, and stay the same after it has
    w=World(b,base,mode=mode); w.go('C'); w.seed_tasks((),0); w.c_add('company','Ball family','2027-01-02','2027-01-02',5); w.go('B'); w.wait(500)
    notes=lambda:w.b("()=>[...document.querySelectorAll('.calendar-day-note')].map(x=>x.dataset.calendarDate.slice(5)+' '+x.textContent)"); both=lambda:(w.go('C'),w.go('B'),w.wait(500))
    assert notes()==['01-02 Company · Ball family · 5 guests'],notes(); w.b("()=>{const v=eventGroceryStore();v.lists.company.items=[{id:'a',name:'Chips'}];saveEventGroceryStore(v);addEventFood(eventNotices(true)[0])}"); w.wait(300)
    food=lambda:w.b("()=>{followMovedEvents();return manualGroceryItems().map(i=>[i.event.name,i.event.id.slice(-10)])}")
    w.b_move('Ball family','Jan 3'); w.wait(1000); assert notes()==['01-03 Company · Ball family · 5 guests'],notes(); assert food()==[['Ball family','2027-01-03']],food(); w.b_undo(); w.wait(700); assert notes()==['01-02 Company · Ball family · 5 guests'],notes()
    w.b_rename('Ball family','Uncle Bo'); w.wait(1000); want=['01-02 Company · Uncle Bo · 5 guests']; assert notes()==want,notes(); both(); assert notes()==want,notes()
    w.b_move('Uncle Bo','Feb 9 to Feb 10'); w.wait(1000); assert not notes(); food(); assert w.b('()=>movedEventFood().map(m=>[m.name,m.start,m.soon])')==[['Uncle Bo','2027-02-09',False]]
    w.b_delete('Uncle Bo'); w.wait(1000); both(); assert not notes() and w.b('()=>movedEventFood().map(m=>m.start)')==['']; w.go('C'); assert not w.tasks()
    assert not w.errors,w.errors; w.c.close(); print('PASS new dates show on the days at once',mode)
if __name__=='__main__':
    assert (TASKS/'index.html').exists(),'put the task-planner repository next to this one'; base=serve(); seed=int(sys.argv[1]) if len(sys.argv)>1 else random.randrange(1000); secs=int(sys.argv[2]) if len(sys.argv)>2 else 30
    with sync_playwright() as pw:
        b=pw.chromium.launch()
        for first in 'BC':
            for op in ('add','delete'): undo_and_redo(b,base,first,op,'alive')
            undo_and_redo(b,base,first,'add','frozen')
        for mode in ('alive','frozen','closed'): days_at_once(b,base,mode)
        its_own(b,base); random_changes(b,base,seed,secs)
