"""S350 (v1094): the Planned ahead card on Meals lists only meals after next week; one in this or next week shows on its day. Event cards keep all their days.
Both app files at 360px. Run: python3 tests/v1094_planned_ahead_after_next_week_browser.py (shots in /tmp/v1094)"""
import json
import threading
from datetime import date, datetime, timedelta, timezone
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright
import events_under_week
from plan_add import NameBox, leave_overview, open_add
ROOT = Path(__file__).resolve().parents[1]
OUT = Path('/tmp/v1094'); OUT.mkdir(exist_ok=True)
LONG = 'Slow-cooker beef stew with root vegetables and a very long name that wraps'


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

    def do_GET(self):  # the test app keeps its code private, so its copy gets one way in
        if not self.path.startswith('/meal-rotation-test.html'): return super().do_GET()
        a = 'function validateBackupCore(d){'; src = (ROOT / 'meal-rotation-test.html').read_text(); assert src.count(a) == 1
        body = src.replace(a, 'window.inApp=(src,arg)=>{const r=eval(src);return typeof r==="function"?r(arg):r};' + a).encode()
        self.send_response(200); self.send_header('Content-Type', 'text/html; charset=utf-8'); self.send_header('Content-Length', str(len(body))); self.end_headers(); self.wfile.write(body)


SEED = '''()=>{const add=(id,name,cat,x={})=>meals.push({...JSON.parse(JSON.stringify(meals[0])),id,name,cat,rotation:true,recipeStatus:'rotation',ingredients:['1 lb '+name.split(' ')[0].toLowerCase()],...x});
 add(901,%s,'Slow Cooker / Soup',{labels:['Company']});add(902,'Baked ziti','Quick Pasta',{lastCooked:'2026-10-01T12:00:00Z'});add(903,'Honey garlic pork chops','Grill / Skillet',{labels:['company']});
 add(904,'Paused pie','Sheet Pan',{rotation:false,recipeStatus:'up-next',labels:['Company']});add(905,'Shrimp tacos','Tacos & Bowls');persist();renderList()}''' % json.dumps(LONG)


parse = lambda d: date.fromisoformat(d).weekday()


def run(b, base, name):
    tag = name.split('.')[0]; test = name != 'index.html'; errors = []
    c = b.new_context(viewport={'width': 360, 'height': 740}, device_scale_factor=2, is_mobile=True, has_touch=True, service_workers='block', timezone_id='America/Boise')
    p = c.new_page(); p.set_default_timeout(6000); p.on('pageerror', lambda e: errors.append(str(e)))
    p.clock.install(time=datetime(2026, 12, 25, 19, tzinfo=timezone.utc))  # Friday noon in Boise; the week starts Mon Dec 21
    if test:  # the test app has no example week of its own: it starts with the one index.html made
        c.add_init_script("for(const [k,v] of Object.entries(%s))if(localStorage.getItem('mealRotationTestSandboxV1:'+k)===null)localStorage.setItem('mealRotationTestSandboxV1:'+k,v)" % json.dumps(run.sample))
    p.goto(base + name); p.wait_for_timeout(900)
    ev = (lambda code, arg=None: p.evaluate('([s,a])=>inApp(s,a)', [code, arg])) if test else p.evaluate
    if not test: ev('quickStartSampleWeek()'); p.wait_for_timeout(1200); run.sample = ev('captureBackupStorage()')
    no = p.get_by_text('Not now', exact=True)
    if no.count(): no.first.click()
    p.wait_for_timeout(400); ev(SEED); p.wait_for_timeout(300)
    events_under_week.install(p, ev)
    tidy = lambda: ev("()=>document.querySelectorAll('#aiToast,.page-tip').forEach(e=>e.remove())")
    shot = lambda label: (tidy(), ev('()=>document.activeElement?.blur()'), p.wait_for_timeout(350), p.screenshot(path=str(OUT / f'{tag}-{label}.png')))
    plans = lambda: ev('plannedMealsFor().map(p=>[p.date,p.mealId==null?p.name:meals.find(m=>String(m.id)===String(p.mealId)).name]).sort()')
    dlg = lambda: p.locator('.plan-ahead-dialog').last
    rows = lambda: ev("[...document.querySelectorAll('.plan-span .plan-span-row')].map(r=>[r.dataset.date,r.querySelector('.plan-span-name').textContent])")
    openit = lambda: (leave_overview(p), tidy(), p.locator('.plan-ahead-open').first.click(), p.wait_for_timeout(250), open_add(p))
    save = lambda: (p.get_by_label('Save planned meals').click(), p.wait_for_timeout(400), leave_overview(p))
    field = lambda t: (p.get_by_label('Meal date').fill(t), p.get_by_label('Meal date').press('Enter'), ev('()=>document.activeElement?.blur()'), p.wait_for_timeout(200))
    day = lambda d: p.locator(f'.plan-date-popup .plan-ahead-day[data-date="{d}"]').click()
    base_state = ev('captureState()')

    names = lambda: ev('planNamesFor()'); nf = lambda: NameBox(p, ev)
    cards = lambda: ev("[...document.querySelectorAll('.planned-ahead-card')].map(c=>[c.querySelector('strong').textContent,c.querySelector('.planned-ahead-title small')?.textContent||'',c.querySelector('.planned-ahead-fold').getAttribute('aria-expanded'),[...c.querySelectorAll('.plan-span-name')].map(x=>x.textContent)])")
    undo = lambda: (ev("()=>document.getElementById('undo').click()"), p.wait_for_timeout(300)); redo = lambda: (ev("()=>document.getElementById('redo').click()"), p.wait_for_timeout(300))
    def choose(date, text): p.locator(f'.plan-span .plan-span-row[data-date="{date}"] .plan-span-name').click(); p.locator('.plan-meal-picker input[type=search]').fill(text); p.locator('.plan-meal-picker [data-meal-id]').first.click(); p.locator('.plan-meal-picker').get_by_label('Save', exact=True).click(); p.wait_for_timeout(200)
    empty = 'Choose a meal'

    week = lambda w: ev("w=>{const s=w?previewMealPlanAdvance():{entries:recipePlanEntries(activePlanId)};return Object.fromEntries(s.entries.filter(e=>!e.linkedTo).map(e=>[e.day,e.meal.name]))}", w)
    def one(date, text, typed=False): openit(); field(date); p.get_by_label('Search recipes to plan').fill(text); p.locator('.plan-ahead-custom' if typed else '.plan-ahead-choice').first.click(); save()
    # the week is Mon Dec 21 to 27, next week ends Sun Jan 3
    one('Dec 31', 'shrimp'); assert week(1)['Thursday'] == 'Shrimp tacos' and cards() == [], (week(1), cards())
    one('Jan 3', 'honey'); one('Dec 30', 'Ham dinner', True); one('Dec 27', 'Soup night', True); assert week(1)['Sunday'] == 'Honey garlic pork chops' and week(1)['Wednesday'] == 'Ham dinner' and week(0)['Sunday'] == 'Soup night' and cards() == [], cards()
    # the first day after next week, a recipe and a typed one, are on the card, on This week and on Next week
    one('Jan 4', 'baked ziti'); one('Jan 6', 'Roast night', True); want = [['Planned ahead', '', 'true', ['Baked ziti', 'Roast night']]]; assert cards() == want, cards()
    ev('()=>{rotationWeekOffset=1;renderList()}'); assert cards() == want; ev('()=>{rotationWeekOffset=0;renderList()}'); shot('card')
    # S438: the Plan ahead window lists only the ones after next week too; closing it, with X or the check, keeps every plan
    listed = lambda: p.locator('.plan-ahead-row .plan-ahead-meal').all_inner_texts()
    had = plans(); assert len(had) == 6; (leave_overview(p), tidy(), p.locator('.plan-ahead-open').first.click(), p.wait_for_timeout(250));  assert listed() == ['Baked ziti', 'Roast night'], listed(); shot('list')
    heads = ev("[...document.querySelectorAll('.plan-ahead-dialog h4')].filter(h=>h.offsetParent&&h.textContent!=='Suggestions').map(h=>{const c=getComputedStyle(h);return [h.textContent,c.fontSize,c.fontWeight,c.color,c.textTransform,h.getBoundingClientRect().left]})"); assert [h[0] for h in heads] == ['Saved menus', 'Planned'] and heads[0][1:] == heads[1][1:], heads
    leave_overview(p); assert plans() == had
    openit(); field('Jan 1'); p.get_by_label('Search recipes to plan').fill('lemon'); p.locator('.plan-ahead-choice').first.click(); p.get_by_label('Cancel', exact=True).last.click(); p.wait_for_timeout(300); leave_overview(p)
    assert plans() == had
    # each can be changed, emptied or put back on its day; a day changed there doesn't bring its old plan back into the list
    acts = lambda w, d: (ev('w=>{rotationWeekOffset=w;renderList()}', w), p.wait_for_timeout(200), print('   ', d, ev("d=>{const c=[...document.querySelectorAll('#list .plan-meal-card,#list .meal')].find(x=>x.innerText.toUpperCase().includes(d));c?.querySelector('.right-chevron,[aria-expanded]')?.click();return c?[...document.querySelectorAll('#list button')].map(b=>b.getAttribute('aria-label')||b.textContent).filter(x=>/^(Edit|Change|Groceries|Empty|Restore|Scale|Reschedule|Choose)/.test(x)).join(' / '):'no card'}", d)))
    acts(0, 'SOUP NIGHT'); acts(1, 'HAM DINNER'); acts(1, 'SHRIMP TACOS'); ev('()=>{rotationWeekOffset=0;renderList()}')
    openit(); p.get_by_label('Cancel', exact=True).last.click(); p.wait_for_timeout(300)
    # an event keeps its days in next week on its card
    openit(); field('Dec 28 to 29'); nf().fill('Cousins'); choose('2026-12-28', 'lemon pea'); save(); assert cards()[0][0] == 'Cousins' and len(cards()[0][3]) == 2 and cards()[1:] == want, cards()
    # moving a planned meal: change it on its day, empty the day, delete it: never a card for next week
    ev("()=>setNextWeekEmptyDays(activePlanId,['Wednesday'],true)"); ev('()=>renderList()'); assert cards()[1:] == want; ev("()=>setNextWeekEmptyDays(activePlanId,['Wednesday'],false)")
    # a meal its day cannot show stays on the card, so it is never out of sight
    ev("()=>{const l=plannedMealsFor().map(x=>({...x}));window.keepPlans=JSON.stringify(l);const t=l.find(x=>x.date==='2026-12-31');t.mealId='902';t.applied=null;writePlannedMeals(activePlanId,l);renderList()}"); assert cards()[1][3][0] == 'Baked ziti' and len(cards()[1][3]) == 3, cards()
    ev("()=>{writePlannedMeals(activePlanId,JSON.parse(window.keepPlans));renderList()}"); assert cards()[1:] == want
    # Start next week: the meals of Jan 4 and 6 leave the card and show on their days; a reload and Undo agree
    ev('()=>{advanceMealPlanWeek();setTimeout(()=>applyPlannedMeals(),0)}'); p.wait_for_timeout(600); ev('()=>renderList()'); assert [c[0] for c in cards()] in ([], ['Cousins']), cards()
    assert week(1)['Monday'] == 'Baked ziti' and week(1)['Wednesday'] == 'Roast night' and week(0)['Thursday'] == 'Shrimp tacos', (week(0), week(1))
    p.reload(); p.wait_for_timeout(1000); assert 'Planned ahead' not in [c[0] for c in cards()] and week(1)['Monday'] == 'Baked ziti'
    # another first day of the week moves the line: with weeks from Tuesday, Mon Jan 11 is still next week and Tue Jan 12 is after it
    ev("()=>{writePlannedMeals(activePlanId,[]);writePlanNames(activePlanId,{});startWeekday='Tuesday';renderList()}"); end = ev("()=>shiftPlanDate(cookingLocalDate(mealPlanWeekStart(mealPlans[0])),13)"); print('  next week ends', end); assert parse(end) == 0, end
    after = (date.fromisoformat(end) + timedelta(days=1)); lab = lambda d: f'{d:%b} {d.day}'
    one(lab(date.fromisoformat(end)), 'baked ziti'); assert cards() == [] and week(1)['Monday'] == 'Baked ziti', (cards(), week(1))
    one(lab(after), 'shrimp'); assert cards() == [['Planned ahead', '', 'true', ['Shrimp tacos']]], cards()
    assert not errors, errors
    c.close(); print('PASS', name)


srv = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(ROOT))); threading.Thread(target=srv.serve_forever, daemon=True).start()
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path='/opt/pw-browsers/chromium')
    for n in ['index.html', 'meal-rotation-test.html']: run(b, f'http://127.0.0.1:{srv.server_port}/', n)
    b.close()
