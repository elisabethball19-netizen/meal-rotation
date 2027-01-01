"""S355 (v1102): a Meal Groups row says when its recipe is planned after this week.
Both app files at 360px. Run: python3 tests/v1102_groups_planned_ahead_browser.py (shots in /tmp/v1102)"""
import json
import threading
from datetime import datetime, timezone
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright
import events_under_week
from plan_add import NameBox, leave_overview, open_add
ROOT = Path(__file__).resolve().parents[1]
OUT = Path('/tmp/v1102'); OUT.mkdir(exist_ok=True)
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


def run(b, base, name):
    tag = name.split('.')[0]; test = name != 'index.html'; errors = []
    c = b.new_context(viewport={'width': 360, 'height': 740}, device_scale_factor=2, is_mobile=True, has_touch=True, service_workers='block', timezone_id='America/Boise')
    p = c.new_page(); p.set_default_timeout(3000); p.on('pageerror', lambda e: errors.append(str(e)))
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
    tidy = lambda: ev("()=>document.querySelectorAll('#aiToast,.page-tip,.serving-undo-toast').forEach(e=>e.remove())")
    shot = lambda label: (tidy(), ev('()=>document.activeElement?.blur()'), p.wait_for_timeout(350), p.screenshot(path=str(OUT / f'{tag}-{label}.png')))
    plans = lambda: ev('plannedMealsFor().map(p=>[p.date,p.mealId==null?p.name:meals.find(m=>String(m.id)===String(p.mealId)).name]).sort()')
    dlg = lambda: p.locator('.plan-ahead-dialog').last
    rows = lambda: ev("[...document.querySelectorAll('.plan-span .plan-span-row')].map(r=>[r.dataset.date,r.querySelector('.plan-span-name').textContent])")
    openit = lambda: (leave_overview(p), tidy(), p.locator('.plan-ahead-open').first.click(), p.wait_for_timeout(250), open_add(p))
    save = lambda: (p.get_by_label('Save planned meals').click(), p.wait_for_timeout(400), leave_overview(p))
    field = lambda t: (p.get_by_label('Meal date').fill(t), p.get_by_label('Meal date').press('Enter'), ev('()=>document.activeElement?.blur()'), p.wait_for_timeout(200))
    day = lambda d: p.locator(f'.plan-date-popup .plan-ahead-day[data-date="{d}"]').click()

    names = lambda: ev('planNamesFor()'); nf = lambda: NameBox(p, ev)
    cards = lambda: ev("[...document.querySelectorAll('.planned-ahead-card')].map(c=>[c.querySelector('strong').textContent,c.querySelector('.planned-ahead-title small')?.textContent||'',c.querySelector('.planned-ahead-fold').getAttribute('aria-expanded'),[...c.querySelectorAll('.plan-span-name')].map(x=>x.textContent)])")
    undo = lambda: (ev("()=>document.getElementById('undo').click()"), p.wait_for_timeout(300)); redo = lambda: (ev("()=>document.getElementById('redo').click()"), p.wait_for_timeout(300))
    def choose(date, text): p.locator(f'.plan-span .plan-span-row[data-date="{date}"] .plan-span-name').click(); p.locator('.plan-meal-picker input[type=search]').fill(text); p.locator('.plan-meal-picker .weekday-add-row' if 'typed' in text else '.plan-meal-picker [data-meal-id]').first.click(); p.locator('.plan-meal-picker').get_by_label('Save', exact=True).click(); p.wait_for_timeout(200)
    empty = 'Choose a meal'

    fixed = "()=>JSON.stringify([mealPlans,plannedMealsFor()])"
    read = "()=>Object.fromEntries([...document.querySelectorAll('.master-category-meal')].map(r=>[r.querySelector('.master-category-meal-name').textContent.trim(),[r.querySelector('.master-meal-weekdays')?.textContent||'',r.querySelector('.master-meal-weekdays')?.title||'']]))"
    names4 = {'Baked ziti': 'Quick Pasta', 'Honey garlic pork chops': 'Grill / Skillet', 'Shrimp tacos': 'Tacos & Bowls', LONG: 'Slow Cooker / Soup'}
    def open_group(cat): ev("c=>{showTop=false;allMealsActive=false;openMasterCategories(c)}", cat); p.wait_for_timeout(150)
    def groups():  # one group is open at a time: {recipe: [day text, its long form]}
        out = {}
        for cat in names4.values(): open_group(cat); out.update(ev(read))
        return out
    home = lambda: (ev("()=>{showTop=true;allMealsActive=false;rotationWeekOffset=0;renderList({readOnly:true})}"), p.wait_for_timeout(200))
    first = groups(); assert 'Shrimp tacos' in first, first; week = {k: v[0] for k, v in first.items()}; assert not any(any(m in v for m in ('Dec', 'Jan')) for v in week.values()), week
    # far ahead, twice, and next week through Plan ahead: the date beside this week's days; the rotation's own picks for next week say nothing
    home(); openit(); field('Dec 31'); p.get_by_label('Search recipes to plan').fill('honey'); p.locator('.plan-ahead-choice').first.click(); save()
    openit(); field('Jan 8 to 14'); nf().fill('Trip'); p.locator('.trip-cooks .preference-switch-control').click(); choose('2027-01-08', 'shrimp'); choose('2027-01-12', 'shrimp'); choose('2027-01-09', LONG[:30]); save(); before = ev(fixed)
    now = groups(); print('  ', {k: v for k, v in now.items() if v[0] != week.get(k)}); assert {k for k in now if now[k][0] != week.get(k)} == {'Honey garlic pork chops', 'Shrimp tacos', LONG}, now
    j = lambda name, text: ' '.join(x for x in (week[name], text) if x)
    assert now['Honey garlic pork chops'][0] == j('Honey garlic pork chops', 'Dec 31') and now['Shrimp tacos'][0] == j('Shrimp tacos', 'Jan 8 +1') and now[LONG][0] == j(LONG, 'Jan 9')
    assert 'Planned ahead: Fri, Jan 8, 2027; Tue, Jan 12, 2027' in now['Shrimp tacos'][1], now['Shrimp tacos']; assert ev(fixed) == before, 'looking changes nothing'; assert ev('document.documentElement.scrollWidth') <= 360
    for n, q in (('row', LONG[:20]), ('row2', 'Honey')): open_group(names4[LONG if n == 'row' else 'Honey garlic pork chops']); shot(n)
    # S359: the date is a pill like the ones on the group headers, in its own weekday's color (the first date's when there are more)
    for cat, day_ in (('Grill / Skillet', 'Thursday'), ('Tacos & Bowls', 'Friday'), ('Slow Cooker / Soup', 'Saturday')):
        open_group(cat); look = ev("d=>{const a=document.querySelector('.group-row-actions .has-ahead .group-day-abbr'),b=document.querySelector('.master-category-header .group-day-abbr'),v=e=>['fontSize','fontWeight','borderRadius','borderTopWidth','borderTopColor','color','height'].map(k=>getComputedStyle(e)[k]),t=document.createElement('i');t.style.background=colorForDay(d);document.body.append(t);const c=getComputedStyle(t).backgroundColor;t.remove();return [v(a),v(b),getComputedStyle(a).backgroundColor===c]}", day_)
        print('  ', look); assert look[0] == look[1] and look[2], look
    # this week too: both show
    home(); openit(); field('Dec 26'); p.get_by_label('Search recipes to plan').fill('shrimp'); p.locator('.plan-ahead-choice').first.click(); save(); got = groups()['Shrimp tacos'][0]; assert got.startswith('Sat') and got.endswith('Jan 8 +1'), got; open_group('Tacos & Bowls'); shot('both'); undo()
    # changed on Next week since: the old one no longer says so, the one chosen by hand does
    ev("()=>{const s=plannedDateSlot(activePlanId,'2026-12-31');rotationWeekOffset=1;applyRecipeBulk(['902'],{},{mealSelection:{planId:activePlanId,week:1,day:s.day,category:s.cat,replaceFuture:[],mealId:'902',occasional:!!s.occasional,sourceKey:null,destinationKey:s.key},render:false});rotationWeekOffset=0}")
    got = groups(); assert got['Baked ziti'][0] == j('Baked ziti', 'Dec 31') and got['Honey garlic pork chops'][0] == week['Honey garlic pork chops'], got; undo()
    # deleting the event takes the notes away; Undo brings them back
    assert groups() == now; home(); p.locator('.planned-ahead-title').first.click() if p.locator('.planned-ahead-title strong').first.inner_text() == 'Trip' else p.locator('.planned-ahead-title', has_text='Trip').click(); p.locator('.plan-event-delete').click(); p.wait_for_timeout(400)
    got = groups(); assert got['Shrimp tacos'][0] == week['Shrimp tacos'] and got[LONG][0] == week[LONG]; undo(); assert groups() == now; p.reload(); p.wait_for_timeout(1000); assert groups() == now
    assert not errors, errors
    c.close(); print('PASS', name)


srv = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(ROOT))); threading.Thread(target=srv.serve_forever, daemon=True).start()
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path='/opt/pw-browsers/chromium')
    for n in ['index.html', 'meal-rotation-test.html']: run(b, f'http://127.0.0.1:{srv.server_port}/', n)
    b.close()
