"""S416 (v1165): This week, Next week and a named event are tabs on Meals. One event has its own name on the third tab, more are under Events; the cards under
the weeks and the icons that hid them are gone. Both app files at 360px. Run: python3 tests/v1165_week_tabs_browser.py (shots in /tmp/v1165)"""
import json
import threading
from datetime import datetime, timezone
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT = Path(__file__).resolve().parents[1]
OUT = Path('/tmp/v1165'); OUT.mkdir(exist_ok=True)
LONG = 'Slow-cooker beef stew with root vegetables and a very long name that wraps'


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

    def do_GET(self):  # the test app keeps its code private, so its copy gets one way in
        if not self.path.startswith('/meal-rotation-test.html'): return super().do_GET()
        a = 'function validateBackupCore(d){'; src = (ROOT / 'meal-rotation-test.html').read_text(); assert src.count(a) == 1
        body = src.replace(a, 'window.inApp=(src,arg)=>{const r=eval(src);return typeof r==="function"?r(arg):r};' + a).encode()
        self.send_response(200); self.send_header('Content-Type', 'text/html; charset=utf-8'); self.send_header('Content-Length', str(len(body))); self.end_headers(); self.wfile.write(body)


SEED = '''()=>{const add=(id,name,cat,x={})=>meals.push({...JSON.parse(JSON.stringify(meals[0])),id,name,cat,rotation:true,recipeStatus:'rotation',ingredients:['1 lb '+name.split(' ')[0].toLowerCase()],...x});
 add(901,%s,'Slow Cooker / Soup');add(902,'Baked ziti','Quick Pasta');add(905,'Shrimp tacos','Tacos & Bowls');add(906,'Banana bread','Sheet Pan');persist();renderList()}''' % json.dumps(LONG)
# days: {date: [name, mealId or 0]}
PLAN = '''([days,kinds])=>{const names={},plan=[];let n=1;for(const [date,[name,meal]] of Object.entries(days)){names[date]=name;if(meal)plan.push({id:'p'+n+++date,date,...(typeof meal==='string'?{name:meal}:{mealId:meal})})}
 savePlannedMeals(activePlanId,plan,names);for(const [name,kind,cooks] of kinds){const g=planNameGroups(planNamesFor()).find(g=>g.name===name);savePlannedMeals(activePlanId,plannedMealsFor().map(p=>({...p})),null,[],{name,kind,on:g.to,was:g,cooks:cooks??null})}}'''


def run(b, base, name):
    tag = name.split('.')[0]; test = name != 'index.html'; errors = []
    c = b.new_context(viewport={'width': 360, 'height': 740}, device_scale_factor=2, is_mobile=True, has_touch=True, service_workers='block', timezone_id='America/Boise')
    p = c.new_page(); p.set_default_timeout(5000); p.on('pageerror', lambda e: errors.append(str(e)))
    p.clock.install(time=datetime(2026, 12, 25, 19, tzinfo=timezone.utc))  # Friday noon in Boise; the week starts Mon Dec 21
    if test:
        c.add_init_script("for(const [k,v] of Object.entries(%s))if(localStorage.getItem('mealRotationTestSandboxV1:'+k)===null)localStorage.setItem('mealRotationTestSandboxV1:'+k,v)" % json.dumps(run.sample))
    p.goto(base + name); p.wait_for_timeout(900)
    ev = (lambda code, arg=None: p.evaluate('([s,a])=>inApp(s,a)', [code, arg])) if test else p.evaluate
    if not test: ev('quickStartSampleWeek()'); p.wait_for_timeout(1200); run.sample = ev('captureBackupStorage()')
    no = p.get_by_text('Not now', exact=True)
    if no.count(): no.first.click()
    p.wait_for_timeout(400); ev(SEED); ev('()=>{showMealPlanTabs=false;renderList()}'); p.wait_for_timeout(300)
    tidy = lambda: ev("()=>document.querySelectorAll('#aiToast,.page-tip,.serving-undo-toast,.app-notes').forEach(e=>e.remove())")
    shot = lambda label: (tidy(), ev('()=>document.activeElement?.blur()'), p.wait_for_timeout(350), p.screenshot(path=str(OUT / f'{tag}-{label}.png')))
    tabs = lambda: ev("[...document.querySelectorAll('.rotation-week-controls [role=tab]')].map(b=>b.textContent+(b.getAttribute('aria-selected')==='true'?'*':''))")
    tab = lambda t: (tidy(), p.locator('.rotation-week-controls [role=tab]', has_text=t).click(), p.wait_for_timeout(300))
    title = lambda: ev("document.querySelector('.meal-plan-title').textContent.trim()")
    days = lambda: ev("[...document.querySelectorAll('.event-part')].map(s=>[...s.querySelectorAll('.days-card')].map(c=>[c.querySelector('.days-chip').textContent,[...c.querySelectorAll('.days-mealname,.days-none')].map(x=>x.textContent).join(', ')]))")
    under = lambda: ev("[...document.querySelectorAll('.planned-ahead-card strong')].map(x=>x.textContent)")
    undo = lambda: (ev("()=>document.getElementById('undo').click()"), p.wait_for_timeout(300)); redo = lambda: (ev("()=>document.getElementById('redo').click()"), p.wait_for_timeout(300))
    wide = lambda: ev("document.documentElement.scrollWidth-innerWidth")
    fits = lambda: ev("()=>{const l=[...document.querySelectorAll('.rotation-week-controls [role=tab]')].map(b=>b.getBoundingClientRect());return l.every(r=>r.right<=innerWidth-8&&Math.abs(r.bottom-l[0].bottom)<2)&&[...document.querySelectorAll('.rotation-week-controls [role=tab]:not([data-meals-tab=events])')].every(b=>b.scrollWidth<=b.clientWidth+1)}")
    plan = lambda d, kinds=(): (ev(PLAN, [d, list(kinds)]), p.wait_for_timeout(300))

    # nothing planned: two tabs, no icons for trips at the top
    assert tabs() == ['This week*', 'Next week'], tabs(); assert not p.locator('.event-kind-toggle').count() and fits(); shot('none')
    tab('Next week'); assert tabs() == ['This week', 'Next week*'] and title().startswith('Next Week'); tab('This week')

    # one trip later on: its name is the tab and the page's title; nothing under the weeks but days without a name
    plan({'2027-01-15': ['Lake Tahoe', 905], '2027-01-16': ['Lake Tahoe', 901], '2027-01-17': ['Lake Tahoe', 0], '2027-01-25': ['', 902], '2027-01-26': ['', 0]}, [['Lake Tahoe', 'trip', True]])
    assert tabs() == ['This week*', 'Next week', 'Lake Tahoe'] and under() == ['Planned ahead'] and fits(), (tabs(), under()); shot('week')
    tab('Next week'); assert under() == ['Planned ahead']; tab('Lake Tahoe')
    assert title() == 'Lake Tahoe' and tabs()[2] == 'Lake Tahoe*' and under() == [] and not p.locator('#list .plan-meal-card,#todaysTodo').count()
    assert days() == [[['FRI15', 'Shrimp tacos'], ['SAT16', LONG], ['SUN17', '—']]], days(); assert wide() <= 0; shot('trip')
    assert not p.locator('.planned-ahead-fold').count() and p.locator('.event-trip-recipes').count() == 1
    # choose a meal, its icons, Undo; the tab stays
    p.get_by_label('Choose dinner for Sun, Jan 17').click(); p.locator('.plan-meal-picker input[type=search]').fill('ziti'); p.locator('.plan-meal-picker [data-meal-id]').first.click(); p.locator('.plan-meal-picker').get_by_label('Save', exact=True).click(); p.wait_for_timeout(400)
    assert days()[0][2] == ['SUN17', 'Baked ziti'] and tabs()[2] == 'Lake Tahoe*'; undo(); assert days()[0][2][1] == '—' and tabs()[2] == 'Lake Tahoe*'; redo()
    # a name opens the recipe; taking a meal off is in the event's window (O66)
    p.locator('.days-card .days-mealname').first.click(); p.wait_for_timeout(400); assert p.locator('#recipeViewer').is_visible(); p.go_back(); p.wait_for_timeout(400); assert tabs()[2] == 'Lake Tahoe*' and not p.locator('.event-part .plan-ahead-act').count(); shot('open')
    p.locator('.event-part .planned-ahead-title').click(); p.locator('.plan-span .plan-span-row').nth(1).locator('.right-chevron').click(); p.get_by_label('Delete plan for Sat, Jan 16').click(); p.get_by_label('Save planned meals').click(); p.wait_for_timeout(500); assert days()[0][1][1] == '—'; undo(); assert days()[0][1][1] == LONG
    # a recipe for the trip without a day
    p.locator('.trip-recipe-add').click(); p.locator('.serving-add-dialog .serving-add-search').fill('banana'); p.locator('.serving-add-dialog .serving-add-row[data-meal-id]').first.click(); p.locator('.serving-add-dialog').get_by_label('Add recipe', exact=True).click(); p.wait_for_timeout(300)
    assert not p.locator('.trip-day-choice').count()  # S459: its days have their own +
    assert p.locator('.event-trip-recipes .inline-side-name').all_text_contents() == ['Banana bread'] and tabs()[2] == 'Lake Tahoe*'; shot('trip-recipe')
    # the dates open the event's window; deleting it goes back to This week, Undo brings the tab back
    p.locator('.event-part .planned-ahead-title').click(); p.wait_for_timeout(300); assert p.locator('.plan-ahead-dialog').count() == 1; p.go_back(); p.wait_for_timeout(300)
    assert not p.locator('.plan-ahead-dialog').count() and tabs()[2] == 'Lake Tahoe*'
    before = ev('captureState()'); ev("()=>savePlannedMeals(activePlanId,[],{})"); p.wait_for_timeout(300); assert tabs() == ['This week*', 'Next week'] and title().startswith('This Week'); undo(); assert tabs()[2] == 'Lake Tahoe'; tab('Lake Tahoe')
    # another page and Back: still there; the week pages are not changed by looking
    saved = ev('captureState()'); tab('This week'); tab('Lake Tahoe'); assert ev('captureState()') == saved
    p.locator('#mealBottomNav button').nth(1).click(); p.wait_for_timeout(300); p.go_back(); p.wait_for_timeout(300); assert tabs()[2] == 'Lake Tahoe*', tabs()

    # two events: Events, each with a heading that folds and is remembered
    plan({'2027-01-15': ['Lake Tahoe with everyone and the cousins', 905], '2027-01-16': ['Lake Tahoe with everyone and the cousins', 0], '2027-01-22': ['Grandma’s visit', 'Pizza from the place on the corner']}, [['Lake Tahoe with everyone and the cousins', 'trip', True]])
    assert tabs() == ['This week', 'Next week', 'Events*'] and title() == 'Events' and [len(x) for x in days()] == [2, 1] and wide() <= 0; shot('events')
    fold = p.locator('.planned-ahead-fold'); assert fold.count() == 2; fold.first.click(); assert not p.locator('.days-card').first.is_visible() and p.locator('.days-card').last.is_visible()
    tab('This week'); tab('Events'); assert not p.locator('.days-card').first.is_visible(); p.locator('.planned-ahead-fold').first.click(); assert p.locator('.days-card').first.is_visible()

    # company that starts this week and runs into the next: the days say what the weeks say, and this week's open there
    long = 'Grandma and Grandpa and all of the cousins'
    plan({'2026-12-27': [long, 0], '2026-12-28': [long, 902], '2026-12-29': [long, 0]}, [[long, 'company']])
    assert tabs() == ['This week', 'Next week', long + '*'] and title() == long and fits() and wide() <= 0, tabs()
    week = ev("recipePlanEntries(activePlanId).filter(e=>e.day==='Sunday'&&!e.linkedTo&&!e.servingParentId).map(e=>e.meal.name).join(', ')"); nxt = ev("previewMealPlanAdvance(null,null,activePlanId).entries.filter(e=>e.day==='Tuesday'&&!e.linkedTo&&!e.servingParentId)[0].meal.name")
    assert days() == [[['SUN27', week], ['MON28', 'Baked ziti'], ['TUE29', nxt]]], days(); shot('company')
    # changing a day of this week from here changes this week; the chooser starts at what the week has; one Undo
    sunday = lambda: ev("getDisplayedWeekdayMeals().filter(e=>e.day==='Sunday'&&!e.linkedTo&&!e.servingParentId).map(e=>e.meal.name).join(', ')"); p.get_by_label('Change dinner for Sun, Dec 27').click(); p.wait_for_timeout(300); assert p.locator('.day-part-circles i:visible').count() == 3 and p.locator('.plan-meal-picker [data-meal-id][aria-pressed=true]').count() == 1
    p.locator('.plan-meal-picker input[type=search]').fill('shrimp tacos'); p.locator('.plan-meal-picker [data-meal-id]').first.click(); p.locator('.plan-meal-picker').get_by_label('Save', exact=True).click(); p.wait_for_timeout(500); assert sunday() == 'Shrimp tacos' == days()[0][0][1], (sunday(), days()); undo(); assert sunday() == week == days()[0][0][1], (sunday(), week)
    # the day it is over, its tab is gone, also while it was showing
    tab(long[:12]); p.clock.set_fixed_time(datetime(2026, 12, 30, 19, tzinfo=timezone.utc)); ev('()=>renderList({readOnly:true})'); assert tabs()[:2] == ['This week*', 'Next week'] and len(tabs()) == 2, tabs()
    line = ev("()=>{const s=document.querySelector('.start-week-text'),t=document.querySelector('.week-tabs');return s&&[s.getBoundingClientRect().top>=t.getBoundingClientRect().bottom-1,s.classList.contains('start-week-due')]}"); assert line == [True, True], line; shot('start')
    p.clock.set_fixed_time(datetime(2026, 12, 25, 19, tzinfo=timezone.utc)); ev('()=>renderList({readOnly:true})')

    # a trip without planned meals: no days, only Other meals
    plan({'2027-01-15': ['Boise', 0], '2027-01-16': ['Boise', 0]}, [['Boise', 'trip', False]]); tab('Boise'); assert days() == [[]] and p.locator('.trip-recipe-add').is_visible(); shot('no-meals')
    # a birthday is an event too, with Other meals (S459)
    plan({'2027-02-02': ['Birthday', 0]}, [['Birthday', 'other']]); tab('Birthday'); assert days() == [[['TUE2', '—']]] and p.locator('.trip-recipe-add').count() == 1
    # a to-do that leads to a meal shows its week
    ev('()=>tourPage("top",1)'); assert tabs()[1] == 'Next week*'

    # S420: the weeks and the event stay tabs with several meals (the title's drop-down: tests/v1171); a trip planned with Dinner is there for Lunch too
    tab('Birthday'); ev("()=>{const c=JSON.parse(JSON.stringify(mealPlans[0]));c.id='lunch';c.name='Lunch';delete c.plannedNamesV1;showMealPlanTabs=true;mealPlans.push(c);renderList()}"); p.wait_for_timeout(200)
    meal = lambda n: (p.locator('.meals-menu-open').click(), p.locator('.meals-menu .keep-meal-choice', has_text=n).click(), p.wait_for_timeout(500))
    assert tabs()[2] == 'Birthday*' and fits() and p.locator('.meals-menu-small').text_content() == 'Dinner'; shot('meals')
    meal('Lunch'); assert tabs()[2] == 'Birthday*' and title() == 'BirthdayLunch' and days() == [[['TUE2', '—']]], (tabs(), title())
    tab('This week'); assert tabs() == ['This week*', 'Next week', 'Birthday'] and title() == 'This Week’s Lunches', (tabs(), title()); meal('Dinner'); assert title() == 'This Week’s Dinners'
    # S419: the day and the arrow sit at the top of a day card; the circles in Settings are in from their heading
    ev('()=>showMealsTab(0)'); p.wait_for_timeout(300)
    top = ev("()=>[...document.querySelectorAll('#list .plan-meal-card:not(.past-day-collapsed)')].filter(c=>c.querySelector('.plan-card-recipe .mealname')).map(c=>{const y=e=>e.getBoundingClientRect(),n=c.querySelector('.mealname'),a=y(c.querySelector('.meal-actions-toggle')),r=y(n);return [Math.abs((a.top+a.bottom)/2-r.top-11.7)<2,y(c.querySelector('.plan-date strong')).top-y(c).top<16]})"); assert top and all(all(x) for x in top), top
    gap = ev("()=>{const s=document.getElementById('settingsPanel');s.classList.remove('hidden');s.querySelectorAll('details').forEach(d=>d.open=true);const x=[...s.querySelectorAll('.meal-text-size-setting')].map(w=>w.querySelector('input').getBoundingClientRect().left-w.querySelector('.meal-text-size-label').getBoundingClientRect().left);s.querySelectorAll('details').forEach(d=>d.open=false);s.classList.add('hidden');return x}"); assert gap == [14, 14], gap
    # narrow phone and the largest text
    for words in (True, False):
        ev("w=>{mealPlans.splice(1);showMealPlanTabs=w;if(w)for(const n of ['Breakfast','Lunch']){const c=JSON.parse(JSON.stringify(mealPlans[0]));c.id=n;c.name=n;mealPlans.push(c)}renderList()}", words); plan({'2027-01-15': [long, 901]}, [[long, 'company']])
        for size in ('default', 'extra'):
            for w in (320, 360):
                p.set_viewport_size({'width': w, 'height': 740}); ev('s=>{document.body.dataset.mealTextSize=s;document.body.style.setProperty("--meal-text-factor",s==="extra"?"1.3":"1")}', size); tab(long[:12]); assert fits() and wide() <= 0, (words, size, w)
                if w == 320 and size == 'extra': shot('big-' + ('words' if words else 'tabs'))
                tab('This week')
    assert not errors, errors; c.close(); print('PASS', name)


if __name__ == '__main__':
    s = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(ROOT))); threading.Thread(target=s.serve_forever, daemon=True).start()
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for n in ('index.html', 'meal-rotation-test.html'): run(b, f'http://127.0.0.1:{s.server_port}/', n)
