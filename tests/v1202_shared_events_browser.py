"""O63 (v1202): trips and company entered once, shared with Smorgas Chored both ways. Runs the REAL two apps side by side on one address (needs the task-planner
repository next to this one), regular with regular and test with test, at 360px: adding in either app, name / dates / kind following, events both already had,
deleting in one or both with Undo, several meals, overlapping and long trips, repeating ones (S443) and past ones, backups, no loop of saves. Made-up names only.
Run: python3 tests/v1202_shared_events_browser.py (shots in /tmp/v1202)"""
import json
import sys
import threading
from datetime import datetime, timezone
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).resolve().parent))
from v1165_week_tabs_browser import Quiet, ROOT, SEED
from plan_add import leave_overview
OUT = Path('/tmp/v1202'); OUT.mkdir(exist_ok=True)
TASKS = ROOT.parent / 'task-planner'


class Both(Quiet):
    def translate_path(self, path):
        if path.startswith('/tasks/'):
            self.directory = str(TASKS); path = path[6:]
        else: self.directory = str(ROOT)
        return super().translate_path(path)


def run(b, base, name):
    tag = name.split('.')[0]; test = name != 'index.html'; errors = []; pre = 'mealRotationTestSandboxV1:' if test else ''
    c = b.new_context(viewport={'width': 360, 'height': 740}, device_scale_factor=2, is_mobile=True, has_touch=True, service_workers='block', timezone_id='America/Boise')
    c.clock.install(time=datetime(2026, 12, 25, 19, tzinfo=timezone.utc))  # Friday noon in Boise; the week starts Mon Dec 21
    c.add_init_script("""for(const k of ["","mealRotationTestSandboxV1:"])localStorage.setItem(k+"mealRotationBackupNudgeV1",'{"first":"2026-12-25","asked":"2027-12-31"}')""")
    if test: c.add_init_script("for(const [k,v] of Object.entries(%s))if(localStorage.getItem('mealRotationTestSandboxV1:'+k)===null)localStorage.setItem('mealRotationTestSandboxV1:'+k,v)" % json.dumps(run.sample))
    p = c.new_page(); p.set_default_timeout(5000); p.on('pageerror', lambda e: errors.append(str(e))); p.on('console', lambda m: errors.append(m.text) if 'Shared events' in m.text else None)
    p.goto(base + name); p.wait_for_timeout(900)
    ev = (lambda code, arg=None: p.evaluate('([s,a])=>inApp(s,a)', [code.replace('localStorage', 'testStorage'), arg])) if test else p.evaluate
    if not test: ev('quickStartSampleWeek()'); p.wait_for_timeout(1200); run.sample = ev('captureBackupStorage()')
    no = p.get_by_text('Not now', exact=True)
    if no.count(): no.first.click()
    p.wait_for_timeout(300); ev(SEED); ev('()=>{showMealPlanTabs=false;renderList()}')
    assert ev('readSharedOut()') is None and 'shared' not in ev('readPlannedMeals()'), 'nothing is kept or written without Smorgas Chored'
    def own(days, event, kind, meals=(), was=None):
        ev('''([days,name,kind,meals,was])=>{const names=planNamesFor(),plan=plannedMealsFor().map(p=>({...p}));if(was)for(const d of Object.keys(names))if(names[d]===was.name)delete names[d];for(const d of days)names[d]=name;
         for(const [date,meal]of meals)putPlannedMeal(plan,date,{id:meal});savePlannedMeals(activePlanId,plan,names,[],{name,kind,on:days.at(-1),was})}''', [days, event, kind, list(meals), was]); settle()
    board = lambda: ev("()=>sharedEventGroups().map(g=>[g.name,eventKind(mealPlans.find(p=>p.id==g.plan).id,g),g.from,g.to])")
    settle = lambda: p.wait_for_timeout(1000)
    # an event already in both apps with other words and a day more, and one only here
    own(['2027-01-02', '2027-01-03', '2027-01-04'], 'Visit from Grandma Rose', 'company', [['2027-01-03', 902]])
    own(['2027-02-10', '2027-02-11'], 'Camping', 'trip')
    own(['2027-01-20'], 'Sick day', 'other')
    # Smorgas Chored, with its own events
    t = c.new_page(); t.set_default_timeout(5000); t.on('pageerror', lambda e: errors.append('tasks ' + str(e))); t.on('console', lambda m: errors.append(m.text) if 'Shared events' in m.text else None)
    t.goto(base + 'tasks/' + ('test.html' if test else 'index.html')); t.wait_for_timeout(500)
    tasks = lambda: t.evaluate("appData.events.filter(isRange).map(e=>[e.name,e.kind,e.date,e.endDate]).sort((a,b)=>a[2]<b[2]?-1:1)")
    add = lambda *list_: (t.evaluate("list=>commitChange('Add plan',d=>{for(const o of list)d.events.push(touch({id:newId(),repeat:'none',repeatUntil:null,start:null,end:null,busy:null,guests:null,extraPrep:[],done:{},...o}))})", list(list_)), settle())
    edit = lambda name_, x: (t.evaluate("([n,x])=>commitChange('Edit plan',d=>{Object.assign(touch(d.events.find(e=>e.name===n)),x)})", [name_, x]), settle())
    settle()
    assert ['Camping', 'trip', '2027-02-10', '2027-02-11'] in tasks() and len(tasks()) == 2, ('Smorgas Board\'s events arrive, a sick day does not', tasks())
    t.evaluate("()=>commitChange('x',d=>{d.events=[]})"); t.evaluate("k=>{localStorage.removeItem(k)}", ('taskPlannerTest:' if test else 'taskPlanner:') + 'ui:sharedEvents'); ev("()=>{const v=readPlannedMeals();delete v.shared;storePlannedRecord(v);localStorage.removeItem(SHARED_EVENTS_KEY)}")
    t.evaluate("()=>{undoStack=[];redoStack=[]}")
    add({'kind': 'company', 'name': 'Grandma', 'date': '2027-01-02', 'endDate': '2027-01-05', 'guests': 2}, {'kind': 'trip', 'name': 'Lake Tahoe with the whole family', 'date': '2027-01-12', 'endDate': '2027-01-15', 'packing': {'2027-01-12': {'typeId': None, 'items': [], 'autoPack': False}}},
        {'kind': 'company', 'name': 'Book club', 'date': '2027-01-07', 'endDate': '2027-01-07', 'repeat': 'week'}, {'kind': 'trip', 'name': 'Old trip', 'date': '2026-12-10', 'endDate': '2026-12-12'}, {'kind': 'trip', 'name': 'World tour', 'date': '2027-05-01', 'endDate': '2027-07-10'})
    settle()
    want = [['Visit from Grandma Rose', 'company', '2027-01-02', '2027-01-04'], ['Lake Tahoe with the whole family', 'trip', '2027-01-12', '2027-01-15'], ['Sick day', 'other', '2027-01-20', '2027-01-20'], ['Camping', 'trip', '2027-02-10', '2027-02-11'], ['World tour', 'trip', '2027-05-01', '2027-05-31']]
    assert sorted(board(), key=lambda x: x[2]) == want, ('once each; no weekly or past ones; a long trip takes 31 days', board())
    assert [x[0] for x in tasks()] == ['Old trip', 'Grandma', 'Book club', 'Lake Tahoe with the whole family', 'Camping', 'World tour'], tasks()
    assert next(x for x in tasks() if x[0] == 'World tour')[3] == '2027-07-10' and next(x for x in tasks() if x[0] == 'Grandma')[3] == '2027-01-05', 'a shorter copy never shortens the real one'
    # nothing keeps saving by itself
    marks = lambda: [t.evaluate('k=>localStorage.getItem(k)', pre + 'sharedHandoffV1:mealEvents'), t.evaluate('appData.changedAt')]
    m = marks(); ev('()=>syncSharedEvents()'); t.evaluate('()=>takeBoardEvents()'); settle(); assert marks() == m, 'no change, no save'
    # pictures
    ev("()=>{document.querySelectorAll('#aiToast,.page-tip,.serving-undo-toast,.app-notes').forEach(e=>e.remove());mealsEventsOpen=true;renderList({readOnly:true})}"); p.wait_for_timeout(300); p.screenshot(path=str(OUT / f'{tag}-events.png'), full_page=True); assert ev('document.documentElement.scrollWidth-innerWidth') <= 0
    ev("()=>{mealsEventsOpen=false;renderList({readOnly:true})}")
    t.evaluate("()=>{openPlanAhead('2027-01-12')}"); t.wait_for_timeout(400); t.screenshot(path=str(OUT / f'{tag}-tasks-plan-ahead.png')); t.go_back(); t.wait_for_timeout(300)
    # changed in Smorgas Chored: the dates follow, a trip's packing and planned meals go along
    ev("()=>savePlannedMeals(activePlanId,[...plannedMealsFor(),{id:'pt',date:'2027-01-13',mealId:'905',applied:null}])")
    t.evaluate("()=>{const e=appData.events.find(x=>x.name.startsWith('Lake'));openEventDialog(e,e.date)}"); t.wait_for_timeout(200); t.evaluate("()=>{}"); t.go_back(); t.wait_for_timeout(200)
    edit('Lake Tahoe with the whole family', {'date': '2027-01-14', 'endDate': '2027-01-17', 'packing': {'2027-01-14': {'typeId': None, 'items': [], 'autoPack': False}}})
    assert ['Lake Tahoe with the whole family', 'trip', '2027-01-14', '2027-01-17'] in board() and len(board()) == 5, board()
    assert ev("plannedMealsFor().filter(x=>x.id==='pt').map(x=>x.date)") == ['2027-01-15'], 'its meals move along'
    edit('Grandma', {'endDate': '2027-01-06'}); assert ['Visit from Grandma Rose', 'company', '2027-01-02', '2027-01-06'] in board(), board()
    # changed here, in the window itself: only the name crosses
    ev("()=>openPlanAheadDialog('2027-01-14','2027-01-17',true)"); p.wait_for_timeout(300); p.locator('.plan-name-field').fill('Tahoe'); p.get_by_label('Save planned meals').click(); settle()
    assert ['Tahoe', 'trip', '2027-01-14', '2027-01-17'] in tasks() and len(tasks()) == 6, tasks()
    own(['2027-01-18', '2027-01-19'], 'Tahoe', 'trip', was={'name': 'Tahoe', 'from': '2027-01-14', 'to': '2027-01-17'})
    assert ['Tahoe', 'trip', '2027-01-18', '2027-01-19'] in tasks() and t.evaluate("Object.keys(appData.events.find(e=>e.name==='Tahoe').packing)") == ['2027-01-18'], tasks()
    ev("()=>document.getElementById('undo').click()"); settle(); assert ['Tahoe', 'trip', '2027-01-14', '2027-01-17'] in tasks() and ['Tahoe', 'trip', '2027-01-14', '2027-01-17'] in board(), ('Undo here is followed there', tasks(), board())
    # Undo there of its own change, and of an event just added, here and there
    edit('Tahoe', {'endDate': '2027-01-16'}); assert ['Tahoe', 'trip', '2027-01-14', '2027-01-16'] in board(); t.evaluate('()=>undoChange()'); settle(); assert ['Tahoe', 'trip', '2027-01-14', '2027-01-17'] in board() and ['Tahoe', 'trip', '2027-01-14', '2027-01-17'] in tasks(), (board(), tasks())
    add({'kind': 'trip', 'name': 'Slip', 'date': '2027-04-01', 'endDate': '2027-04-01'}); assert [x for x in board() if x[0] == 'Slip']; t.evaluate('()=>undoChange()'); settle(); settle(); assert not [x for x in tasks() + board() if x[0] == 'Slip'], 'an added event she takes back leaves both apps (S466)'
    own(['2027-04-05'], 'Slip two trip', 'trip'); assert [x for x in tasks() if x[0] == 'Slip two trip']; ev("()=>document.getElementById('undo').click()"); settle(); settle(); assert not [x for x in board() + tasks() if x[0] == 'Slip two trip'], (board(), tasks())
    # the kind, and back
    edit('Tahoe', {'kind': 'company'}); assert ['Tahoe', 'company', '2027-01-14', '2027-01-17'] in board(), board(); edit('Tahoe', {'kind': 'trip'})
    # overlapping: the days another event has stay there, and the real dates are not touched
    add({'kind': 'company', 'name': 'Uncle Bo', 'date': '2027-01-16', 'endDate': '2027-01-19'}); assert ['Uncle Bo', 'company', '2027-01-18', '2027-01-19'] in board() and ['Uncle Bo', 'company', '2027-01-16', '2027-01-19'] in tasks(), (board(), tasks())
    # deleted here, only here: it stays there and does not come back
    def delete_here(from_, to, pick):
        ev("([a,b])=>openPlanAheadDialog(a,b,true)", [from_, to]); p.wait_for_timeout(300); p.locator('.plan-event-delete').click(); p.wait_for_timeout(300)
        if pick is not None:
            assert p.locator('.event-menu-ask').count() == 1; p.screenshot(path=str(OUT / f'{tag}-ask.png'))
            if pick: p.locator('.event-menu-ask').get_by_text(pick, exact=True).click(); p.get_by_label('Use this choice').click()
            else: p.locator('.event-menu-ask').get_by_label('Cancel').click()
        p.wait_for_timeout(300)
    delete_here('2027-01-18', '2027-01-19', ''); assert p.locator('.plan-ahead-dialog').count() == 1; p.locator('.plan-ahead-dialog').locator('.meal-unified-actions button').last.click(); p.wait_for_timeout(300)
    delete_here('2027-01-18', '2027-01-19', 'Delete it only here'); settle(); settle(); assert not [x for x in board() if x[0] == 'Uncle Bo'] and [x for x in tasks() if x[0] == 'Uncle Bo'], (board(), tasks())
    ev('()=>syncSharedEvents()'); p.reload(); settle(); settle(); assert not [x for x in board() if x[0] == 'Uncle Bo'], board()
    # in both, with Undo there
    delete_here('2027-02-10', '2027-02-11', 'Delete it in both apps'); settle(); assert not [x for x in tasks() + board() if x[0] == 'Camping'], tasks()
    t.evaluate("()=>undoChange()"); settle(); t.evaluate('()=>takeBoardEvents()'); settle(); assert [x for x in tasks() if x[0] == 'Camping'] and not [x for x in board() if x[0] == 'Camping'], (tasks(), board())
    # one that is only here has no question
    delete_here('2027-01-20', '2027-01-20', None); assert not [x for x in board() if x[0] == 'Sick day']
    # deleted there, through its window: both apps, Undo here brings back the event and its meal
    def delete_there(name_, pick):
        t.evaluate("n=>openEventDialog(appData.events.find(e=>e.name===n),null)", name_); t.wait_for_timeout(300); t.get_by_label('Delete', exact=True).last.click(); t.wait_for_timeout(300)
        t.screenshot(path=str(OUT / f'{tag}-tasks-ask.png')); t.locator('.choice-option', has_text=pick).click(); t.wait_for_timeout(700); assert not t.locator('.form-dialog').count(); settle()
    delete_there('Tahoe', 'Delete it in both apps'); assert not [x for x in tasks() + board() if x[0] == 'Tahoe'] and not ev("plannedMealsFor().filter(x=>x.id==='pt').length"), (tasks(), board())
    assert 'Tahoe deleted' in p.locator('.serving-undo-toast').inner_text(); ev("()=>document.getElementById('undo').click()"); settle(); settle()
    assert [x for x in board() if x[0] == 'Tahoe'] and ev("plannedMealsFor().filter(x=>x.id==='pt').length") == 1 and not [x for x in tasks() if x[0] == 'Tahoe'], (board(), tasks())
    delete_there('World tour', 'Delete it only here'); assert [x for x in board() if x[0] == 'World tour'] and not [x for x in tasks() if x[0] == 'World tour'], (board(), tasks())
    t.evaluate("()=>undoChange()"); settle(); assert [x for x in tasks() if x[0] == 'World tour'] and len([x for x in board() if x[0] == 'World tour']) == 1
    # an open window here waits: what it saves and what arrives are both kept
    ev("()=>openPlanAheadDialog('2027-03-01','2027-03-02')"); p.wait_for_timeout(200); add({'kind': 'trip', 'name': 'Beach house', 'date': '2027-03-10', 'endDate': '2027-03-12'}); assert not [x for x in board() if x[0] == 'Beach house']
    p.locator('.event-kind-choice input[value=company]').click(); p.locator('.plan-name-field').fill('Aunt May visits'); p.get_by_label('Save planned meals').click(); p.wait_for_timeout(2600); settle(); assert ['Beach house', 'trip', '2027-03-10', '2027-03-12'] in board() and ['Aunt May visits', 'company', '2027-03-01', '2027-03-02'] in tasks(), (board(), tasks())
    # a second meal with the same event: still one event, and both follow
    ev("()=>{const c=JSON.parse(JSON.stringify(mealPlans[0]));c.id='lunch';c.name='Lunch';mealPlans.push(c);showMealPlanTabs=true;const n={'2027-03-10':'Beach house','2027-03-11':'Beach house'};savePlannedMeals('lunch',[],n);renderList()}"); settle()
    edit('Beach house', {'name': 'Shore house', 'date': '2027-03-11', 'endDate': '2027-03-13'}); assert ev("[planNamesFor(mealPlans[0].id)['2027-03-13'],Object.keys(planNamesFor('lunch'))]") == ['Shore house', ['2027-03-11', '2027-03-12']] and len([x for x in tasks() if 'house' in x[0]]) == 1, (board(), tasks())
    # reload both: the same, and still no saves of their own
    a, k = board(), tasks(); p.reload(); t.reload(); settle(); settle(); assert board() == a and tasks() == k, (a, board(), k, tasks())
    # a year of both apps saves nothing odd in the backup
    assert ev("()=>{validateBackupStorage(captureBackupStorage());return true}") and not [x for x in ev('Object.keys(captureBackupStorage())') if 'shared' in x.lower()]
    # S459: her report 2027-01-01. Made in Smorgas Chored with its Plan ahead left open, new dates set here: they go there, and stay
    def change(a, z):
        p.locator('.plan-ahead-dialog').last.get_by_label('Open calendar').click(); p.wait_for_timeout(250)
        for x in dict.fromkeys((a, z)):
            while not p.locator(f'.plan-date-popup .plan-ahead-day[data-date="{x}"]').count(): p.get_by_label('Next month').last.click(); p.wait_for_timeout(150)
            p.locator(f'.plan-date-popup .plan-ahead-day[data-date="{x}"]').click(); p.wait_for_timeout(150)
        p.get_by_label('Use this date').first.click()
        p.wait_for_timeout(200); p.get_by_label('Save planned meals').click(); p.wait_for_timeout(300); leave_overview(p)
    both = lambda n: ([x[1:] for x in board() if x[0] == n], [x[1:] for x in tasks() if x[0] == n])
    at = lambda a, z: ([['company', a, z]], [['company', a, z]])
    t.evaluate("()=>openPlanAhead('2027-02-15')"); t.wait_for_timeout(300); ev("()=>openPlanAheadDialog()"); p.wait_for_timeout(300)
    add({'kind': 'company', 'name': 'Nana', 'date': '2027-02-15', 'endDate': '2027-02-17'}); assert both('Nana')[0] and p.locator('.plan-ahead-dialog .plan-name-head', has_text='Nana').count() == 1, 'S483: Plan ahead itself has nothing to save, so it comes in and shows at once'
    p.locator('.plan-ahead-dialog').locator('.meal-unified-actions button').last.click(); ev("()=>openPlanAheadDialog()"); assert both('Nana') == at('2027-02-15', '2027-02-17') and not p.locator('.plan-visit', has_text='Nana').count(), 'opening the window again brings it in first, so it is never a loose Company coming card'
    p.locator('.plan-ahead-dialog').locator('.meal-unified-actions button').last.click(); p.wait_for_timeout(200); ev("()=>openPlanAheadDialog('2027-02-15','2027-02-17',true)"); p.wait_for_timeout(250); change('2027-02-22', '2027-02-23'); settle()
    assert both('Nana') == at('2027-02-22', '2027-02-23'), ('with Plan ahead open there', both('Nana')); assert 'Nana' not in (txt := t.locator('.form-dialog').last.inner_text()).split('COMING UP')[0], ('the open list moved it too', txt)
    p.reload(); settle(); settle(); t.go_back(); settle(); assert both('Nana') == at('2027-02-22', '2027-02-23'), ('and they stay', both('Nana'))
    # moved there into this week or next week, it stays in Plan ahead's Planned list, with its meals kept
    edit('Nana', {'date': '2026-12-30', 'endDate': '2026-12-31'}); assert both('Nana') == at('2026-12-30', '2026-12-31'); ev("()=>openPlanAheadDialog()"); p.wait_for_timeout(200); assert p.locator('.plan-ahead-dialog .plan-name-head', has_text='Nana').count() == 1, 'listed by name'; p.locator('.plan-ahead-dialog').locator('.meal-unified-actions button').last.click(); p.wait_for_timeout(200); edit('Nana', {'date': '2027-02-22', 'endDate': '2027-02-23'})
    # a window there with something to save waits; then the new dates still come, whatever it saved
    t.evaluate("()=>openEventDialog(appData.events.find(e=>e.name==='Nana'),null)"); t.wait_for_timeout(300); ev("()=>openPlanAheadDialog('2027-02-22','2027-02-23',true)"); p.wait_for_timeout(250); change('2027-02-24', '2027-02-26'); settle()
    assert both('Nana')[1] == [['company', '2027-02-22', '2027-02-23']]; t.locator('.form-dialog').last.get_by_label('Save', exact=True).click(); t.wait_for_timeout(1200); settle(); assert both('Nana') == at('2027-02-24', '2027-02-26'), both('Nana')
    # S482: her report 2027-01-01 2:55 PM. Opened by a tap under Planned or on its day in the month: Choose dates moves it, also to days apart from the old ones, to one day, and typed
    def tap(day=None):
        ev("()=>openPlanAheadDialog()"); p.wait_for_timeout(250)
        if day:
            while not p.locator(f'.plan-ahead-month [data-date="{day}"]').count(): p.get_by_label('Next month').click(); p.wait_for_timeout(150)
            p.locator(f'.plan-ahead-month [data-date="{day}"]').click(); p.locator('.plan-day-section .plan-name-head').click()
        else: p.locator('.plan-ahead-dialog .plan-name-head', has_text='Nana').click()
        p.wait_for_timeout(200)
    tap(); change('2027-03-09', '2027-03-12'); settle(); assert both('Nana') == at('2027-03-09', '2027-03-12'), ('from Planned', both('Nana'))
    tap('2027-03-10'); change('2027-03-02', '2027-03-02'); settle(); assert both('Nana') == at('2027-03-02', '2027-03-02'), ('from the month, to one day', both('Nana'))
    tap(); change('2027-03-05', '2027-03-05'); settle(); assert both('Nana') == at('2027-03-05', '2027-03-05'), ('one day to another', both('Nana'))
    tap(); field = p.locator('.plan-ahead-dialog').get_by_label('Meal date'); field.fill('Mar 16 to Mar 18'); field.press('Tab'); p.wait_for_timeout(200); assert p.locator('.plan-name-field').input_value() == 'Nana', 'the name stays in its box'
    p.get_by_label('Save planned meals').click(); p.wait_for_timeout(300); leave_overview(p); settle(); assert both('Nana') == at('2027-03-16', '2027-03-18'), ('typed', both('Nana'))
    p.reload(); t.reload(); settle(); settle(); assert both('Nana') == at('2027-03-16', '2027-03-18'), ('and it stays', both('Nana'))
    own(['2027-03-22', '2027-03-23'], 'Lake', 'trip'); tap(); change('2027-03-22', '2027-03-23'); settle(); assert both('Nana') == at('2027-03-22', '2027-03-23'), ('onto the days of another event it is not lost', both('Nana')); ev("()=>document.getElementById('undo').click()"); settle(); assert both('Nana') == at('2027-03-16', '2027-03-18') and ['Lake', 'trip', '2027-03-22', '2027-03-23'] in board(), board()
    ev("()=>{const n=planNamesFor();for(const k in n)if(n[k]==='Lake')delete n[k];savePlannedMeals(activePlanId,plannedMealsFor(),n)}"); settle(); t.evaluate("()=>{const l=appData.events.filter(e=>e.name==='Lake').map(e=>e.id);if(l.length)commitChange('x',d=>removeEvents(d,l))}"); settle(); edit('Nana', {'date': '2027-02-24', 'endDate': '2027-02-26'})
    # a weekly visit is only a card here: on another date it keeps its name and is saved
    ev("()=>openPlanAheadDialog()"); p.wait_for_timeout(250); p.locator('.plan-visit', has_text='Book club').first.click(); p.wait_for_timeout(200); change('2027-02-27', '2027-02-27'); settle(); assert ['Book club', 'company', '2027-02-27', '2027-02-27'] in board(), board()
    ev("()=>document.getElementById('undo').click()"); settle(); assert not [x for x in board() if x[0] == 'Book club'], board()
    t.evaluate("()=>commitChange('x',d=>removeEvents(d,d.events.filter(e=>e.name==='Nana'||e.name==='Book club'&&repeatOf(e)==='none').map(e=>e.id)))"); ev("()=>{const n=planNamesFor();for(const k in n)if(n[k]==='Nana')delete n[k];savePlannedMeals(activePlanId,plannedMealsFor(),n)}"); settle()
    # S443: one that repeats every year or month comes with its next turn; a change or Undo here is the whole series there
    had = len(board()); add({'kind': 'trip', 'name': 'Family Campout', 'date': '2026-08-19', 'endDate': '2026-08-23', 'repeat': 'year', 'packing': {'2027-08-19': {'typeId': None, 'items': [], 'autoPack': False}}}, {'kind': 'company', 'name': 'Cousins', 'date': '2026-12-20', 'endDate': '2026-12-20', 'repeat': 'month'})
    of = lambda name_: [x[1:] for x in board() if x[0] == name_]
    there = lambda name_: t.evaluate("n=>appData.events.filter(e=>e.name===n).map(e=>[e.date,e.endDate,repeatOf(e)])", name_)
    assert of('Family Campout') == [['trip', '2027-08-19', '2027-08-23']] and of('Cousins') == [['company', '2027-01-20', '2027-01-20']] and len(board()) == had + 2, board()
    m = marks(); ev('()=>syncSharedEvents()'); t.evaluate('()=>takeBoardEvents()'); settle(); m = marks(); ev('()=>syncSharedEvents()'); t.evaluate('()=>takeBoardEvents()'); settle(); assert marks() == m, 'no change, no save'
    ev("()=>openPlanAheadDialog()"); p.wait_for_timeout(300); p.screenshot(path=str(OUT / f'{tag}-yearly-plan-ahead.png')); p.locator('.plan-ahead-dialog').locator('.meal-unified-actions button').last.click(); p.wait_for_timeout(300)
    days = lambda a, n: [f'2027-08-{d:02d}' for d in range(a, a + n)]
    own(days(20, 4), 'Family Campout', 'trip', was={'name': 'Family Campout', 'from': '2027-08-19', 'to': '2027-08-23'})
    assert there('Family Campout') == [['2026-08-20', '2026-08-23', 'year']] and t.evaluate("Object.keys(appData.events.find(e=>e.name==='Family Campout').packing)") == ['2027-08-20'], there('Family Campout')
    ev("()=>document.getElementById('undo').click()"); settle(); assert there('Family Campout') == [['2026-08-19', '2026-08-23', 'year']] and of('Family Campout') == [['trip', '2027-08-19', '2027-08-23']], (there('Family Campout'), board())
    edit('Family Campout', {'date': '2026-08-21', 'endDate': '2026-08-24'}); assert of('Family Campout') == [['trip', '2027-08-21', '2027-08-24']], board()
    edit('Cousins', {'date': '2026-12-31', 'endDate': '2026-12-31'}); settle(); assert of('Cousins') == [['company', '2026-12-31', '2026-12-31']], board()  # into another month: still one
    # deleting asks with "every year"; only here leaves the series, and next year's turn comes
    delete_here('2027-08-21', '2027-08-24', 'Delete it only here'); settle(); assert not of('Family Campout') and there('Family Campout'), (board(), there('Family Campout'))
    c.clock.set_system_time(datetime(2027, 8, 26, 19, tzinfo=timezone.utc)); p.reload(); t.reload(); settle(); settle(); ev('()=>syncSharedEvents()'); settle()
    assert of('Family Campout') == [['trip', '2028-08-21', '2028-08-24']] and len(of('Cousins')) == 1 and of('Cousins')[0][1] == '2027-08-31' and len(there('Cousins')) == 1, (board(), tasks())
    # a turn that is over makes room for the next, still once
    c.clock.set_system_time(datetime(2027, 9, 2, 19, tzinfo=timezone.utc)); p.reload(); t.reload(); settle(); settle(); ev('()=>syncSharedEvents()'); settle(); t.evaluate('()=>takeBoardEvents()'); settle()
    assert of('Cousins') == [['company', '2027-09-30', '2027-09-30']] and there('Cousins') == [['2026-12-31', '2026-12-31', 'month']] and len(there('Family Campout')) == 1, (board(), there('Cousins'))
    delete_here('2028-08-21', '2028-08-24', 'Delete it in both apps, every year'); settle()
    if p.get_by_text('Not yet', exact=True).count(): p.get_by_text('Not yet', exact=True).first.click(); p.wait_for_timeout(2200); settle()  # Start next week is open after all those weeks; sharing waits for it
    assert not there('Family Campout') and not of('Family Campout'), (there('Family Campout'), p.evaluate("[...document.querySelectorAll('[aria-modal=true],dialog[open]')].map(x=>x.innerText)"), ev('mealPersistence.paused'))
    t.evaluate('()=>undoChange()'); settle(); assert there('Family Campout')
    # S463: the only thing planned at all, deleted here: gone there too, or only here and it stays away
    for pick in ('Delete it in both apps', 'Delete it only here'):
        t.evaluate("()=>commitChange('x',d=>{d.events=[];d.settings.sharedGone=[]})"); ev("()=>{localStorage.removeItem(PLANNED_MEALS_KEY);localStorage.removeItem(SHARED_EVENTS_KEY)}"); settle()
        add({'kind': 'company', 'name': 'Only one', 'date': '2027-09-14', 'endDate': '2027-09-15'}); assert [x for x in board() if x[0] == 'Only one'], board()
        delete_here('2027-09-14', '2027-09-15', pick); settle(); ev('()=>syncSharedEvents()'); settle(); assert not board() and len(tasks()) == (pick == 'Delete it only here'), (pick, board(), tasks())
    # erased and started over there: its list is empty, and the events here go to it again
    assert not errors, errors; c.close(); print('PASS', name)


if __name__ == '__main__':
    assert (TASKS / 'index.html').exists(), 'put the task-planner repository next to this one'
    s = ThreadingHTTPServer(('127.0.0.1', 0), partial(Both, directory=str(ROOT))); threading.Thread(target=s.serve_forever, daemon=True).start()
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for n in ('index.html', 'meal-rotation-test.html'): run(b, f'http://127.0.0.1:{s.server_port}/', n)
