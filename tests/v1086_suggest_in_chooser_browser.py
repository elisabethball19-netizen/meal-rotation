"""v1086 (S342): 'Suggest meal' beside Swap day in the window where a day's meal is chosen, at 360px in both app files. The app plans the weeks: starts with the day's group(s) (also two groups),
leaves out the day's meal, the rest of that week, paused recipes (pinned ones come under Hearts, 4+ stars, pins) and planned dates nearby, the next one in line comes last; This week and Next week; the choice in
Suggest from is not kept; X and Back return to the window; an unassigned meal; Undo, Redo, reload, backup. Picking your own meals: a planned day and an empty one, the choice is kept, nothing twice.
Run: python3 tests/v1086_suggest_in_chooser_browser.py (shots in /tmp/v1086)"""
import json, sys, threading
from datetime import datetime, timezone
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT = Path(__file__).resolve().parents[1]
OUT = Path('/tmp/v1086'); OUT.mkdir(exist_ok=True)
LONG = 'Slow-cooker beef stew with root vegetables and a very long name that wraps'


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

    def do_GET(self):  # the test app keeps its code private, so its copy gets one way in
        if not self.path.startswith('/meal-rotation-test.html'): return super().do_GET()
        a = 'function validateBackupCore(d){'; src = (ROOT / 'meal-rotation-test.html').read_text(); assert src.count(a) == 1
        body = src.replace(a, 'window.inApp=(src,arg)=>{const r=eval(src);return typeof r==="function"?r(arg):r};' + a).encode()
        self.send_response(200); self.send_header('Content-Type', 'text/html; charset=utf-8'); self.send_header('Content-Length', str(len(body))); self.end_headers(); self.wfile.write(body)


SEED = '''()=>{const add=(id,name,cat,x={})=>meals.push({...JSON.parse(JSON.stringify(meals[0])),id,name,cat,rotation:true,recipeStatus:'rotation',ingredients:['1 lb '+name.split(' ')[0].toLowerCase()],...x});
 add(901,%s,'Slow Cooker / Soup');add(902,'Baked ziti','Quick Pasta');add(904,'Paused pie','Quick Pasta',{rotation:false,recipeStatus:'up-next',upNextStar:true});add(905,'Unpinned paused lasagna','Quick Pasta',{rotation:false,recipeStatus:'up-next',upNextStar:false});id=950;persist();renderList()}''' % json.dumps(LONG)


def run(b, base, name):
    tag = name.split('.')[0]; test = name != 'index.html'; errors = []
    c = b.new_context(viewport={'width': 360, 'height': 740}, device_scale_factor=2, is_mobile=True, has_touch=True, service_workers='block', timezone_id='America/Boise')
    p = c.new_page(); p.set_default_timeout(6000); p.on('pageerror', lambda e: errors.append(str(e)))
    p.clock.install(time=datetime(2026, 12, 23, 19, tzinfo=timezone.utc))  # Wednesday noon in Boise; the week starts Mon Dec 21
    c.add_init_script("addEventListener('DOMContentLoaded',()=>{const s=document.createElement('style');s.textContent='#aiToast{display:none!important}';document.head.append(s)})")  # notes at the top would sit over the buttons tapped here
    c.add_init_script("localStorage.setItem('mealRotationBackupNudgeV1','{\"first\":\"2026-12-01\",\"shown\":\"2099-01-01\"}')")  # the backup reminder has been shown already
    if test: c.add_init_script("for(const [k,v] of Object.entries(%s))if(localStorage.getItem('mealRotationTestSandboxV1:'+k)===null)localStorage.setItem('mealRotationTestSandboxV1:'+k,v)" % json.dumps(run.sample))
    p.goto(base + name); p.wait_for_timeout(900)
    ev = (lambda code, arg=None: p.evaluate('([s,a])=>inApp(s,a)', [code, arg])) if test else p.evaluate
    if not test: ev('quickStartSampleWeek()'); p.wait_for_timeout(1200); run.sample = ev('captureBackupStorage()')
    no = p.get_by_text('Not now', exact=True)
    if no.count(): no.first.click()
    p.wait_for_timeout(400); ev(SEED); p.wait_for_timeout(300)
    shot = lambda label: (ev("()=>{document.querySelectorAll('#aiToast').forEach(e=>e.remove());document.activeElement?.blur()}"), p.wait_for_timeout(300), p.screenshot(path=str(OUT / f'{tag}-{label}.png')))
    week = lambda: ev("Object.fromEntries(getDisplayedWeekdayMeals().filter(e=>e.linkedTo==null&&!e.servingParentId).map(e=>[e.day.slice(0,3),e.meal.name]))")
    nextw = lambda: ev("Object.fromEntries(previewMealPlanAdvance().entries.filter(e=>e.linkedTo==null&&!e.servingParentId).map(e=>[e.day.slice(0,3),e.meal.name]))")
    texts = lambda: ev("[...document.querySelectorAll('#list .plan-meal-card')].map(e=>[e.dataset.scheduleDay.slice(0,3),e.querySelector('.mealname').textContent])")
    undo = lambda: (ev("()=>document.getElementById('undo').onclick()"), p.wait_for_timeout(250)); redo = lambda: (ev("()=>document.getElementById('redo').onclick()"), p.wait_for_timeout(250))
    def settings():
        p.locator('#settings').click(); p.wait_for_timeout(200); d = p.locator('details[data-settings-group=weekdays]')
        if not d.evaluate('e=>e.open'): d.locator('summary').click()
        p.wait_for_timeout(200)
    sw = lambda: p.locator('.plan-meals-setting input')
    def pick(day, meal):
        p.get_by_label('Choose a meal for ' + day, exact=True).click(); p.wait_for_timeout(250)
        p.locator('.weekday-meal-picker [data-meal-id]').filter(has_text=meal).first.click(); p.wait_for_timeout(120); p.locator('.weekday-meal-picker').get_by_label('Save', exact=True).click(); p.wait_for_timeout(400)
    fits = lambda: p.evaluate('document.documentElement.scrollWidth<=innerWidth')
    tab = lambda t: (p.get_by_text(t, exact=True).first.click(), p.wait_for_timeout(350))
    def choose(meal):
        p.locator('.weekday-chooser-search').fill(meal); p.wait_for_timeout(250); p.locator('.weekday-meal-picker [data-meal-id]').filter(has_text=meal).first.click(); p.wait_for_timeout(120); p.locator('.weekday-meal-picker').get_by_label('Save', exact=True).click(); p.wait_for_timeout(450)
    def pick(day, meal): p.get_by_label('Choose a meal for ' + day, exact=True).click(); p.wait_for_timeout(250); choose(meal)
    card = lambda d: p.locator('#list .plan-meal-card[data-schedule-day=%s]' % d).first
    def tap(day, label):
        c = card(day)
        if not c.locator('.shared-meal-actions').is_visible(): c.locator('.meal-actions-toggle').click(); p.wait_for_timeout(250)
        b = c.locator('.shared-meal-actions').get_by_role('button', name=label, exact=True).first; b.click(); p.wait_for_timeout(450)
    groups = lambda: ev('JSON.stringify(mealPlans[0].weekdayCategories)')
    advance = lambda keep=(): (p.get_by_role('button', name='Start next week', exact=True).first.click(), p.wait_for_timeout(300), [p.locator('.start-week-choice').filter(has_text=k).locator('input').first.uncheck() for k in keep], p.locator('.start-next-week-dialog').get_by_role('button', name='Start next week →').click(), p.wait_for_timeout(700))
    settings_off = lambda: (settings(), sw().click(), p.wait_for_timeout(500), p.reload(), p.wait_for_timeout(1100))
    dlg = lambda: p.locator('.suggest-meal-panel'); frm = lambda: p.locator('.suggest-from-panel')
    idea = lambda: dlg().locator('.suggest-meal-name').inner_text()
    source = lambda: dlg().locator('.suggest-from-open>span').nth(1).inner_text()
    click = lambda l, name: (l.get_by_role('button', name=name, exact=True).click(), p.wait_for_timeout(350))
    def suggest_from(text, how='Save'):
        dlg().locator('.suggest-from-open').click(); p.wait_for_timeout(300); frm().locator('label').filter(has_text=text).first.click(); p.wait_for_timeout(80)
        if how == 'Back': p.go_back(); p.wait_for_timeout(350)
        else: click(frm(), how)
        assert frm().count() == 0 and dlg().count() == 1
    def counts(): return dict(frm().locator('label').evaluate_all("l=>l.map(x=>[x.querySelector('span').textContent,Number(x.querySelector('small').textContent)])"))
    K = 'mealRotationSuggestFromV1'; box = lambda: p.locator('.weekday-meal-picker'); saved = lambda: ev("()=>localStorage.getItem('mealRotationSuggestFromV1')")
    def change(day, label='Change meal'): tap(day, label); assert box().is_visible(); return box()
    def ask(day, label='Change meal'): change(day, label).get_by_role('button', name='Suggest meal', exact=True).click(); p.wait_for_timeout(350); assert dlg().is_visible()
    def use(): click(dlg(), 'Use this meal'); p.wait_for_timeout(300); assert dlg().count() == 0 and box().count() == 0, p.locator('[role=dialog]').all_inner_texts()
    def others(a, b, d): return {k: v for k, v in a.items() if k != d} == {k: v for k, v in b.items() if k != d}
    def every():
        seen = [idea()]
        while not dlg().get_by_role('button', name='Another idea').is_disabled():
            click(dlg(), 'Another idea')
            if idea() == seen[0]: break
            seen.append(idea())
        return seen
    names = lambda v, w=0, **o: ev("([v,w,o])=>suggestMealPools(activePlanId,w?'2026-12-30':'2026-12-23',{week:w,...o}).ideas(v).map(m=>m.name)", [v, w, o])
    day, group = 'Wednesday', ev("weekdayCategories.Wednesday[0]"); assert ev('appPlansMeals()') and group
    ev("""g=>{const base=JSON.parse(JSON.stringify(meals.find(m=>m.id===902))),add=(id,name,cat,x={})=>meals.push({...base,id,name,cat,labels:[],upNextStar:false,lastCooked:undefined,rotation:true,recipeStatus:'rotation',ingredients:['2 lb chicken'],...x});
     for(let i=0;i<5;i++)add(931+i,'Wed idea '+(i+1)+(i?'':' with a very long name that wraps onto more lines'),g);add(941,'Paused one',g,{rotation:false,recipeStatus:'up-next'});add(942,'Paused and pinned',g,{rotation:false,recipeStatus:'up-next',upNextStar:true});add(943,'Loose roast','');id=950;persist();renderList()}""", group); p.wait_for_timeout(300)
    for wk, now in ((0, week), (1, nextw)):
        tab('This week' if not wk else 'Next week'); w0 = now(); assert len(w0) == 7
        ask(day); assert source() == group and fits(), source(); seen = every(); assert len(seen) >= 3 and not set(seen) & set(w0.values()) and not [s for s in seen if s.startswith('Paused')], (seen, w0)
        if not wk: shot('2-idea')
        # X and phone Back return to the window; nothing changed
        click(dlg(), 'Cancel'); assert box().is_visible(); shot(f'1-window-{wk}'); sw_b, su_b = [box().locator(c).bounding_box() for c in ('.weekday-swap-open', '.weekday-suggest-open')]
        assert sw_b['y'] == su_b['y'] and sw_b['height'] == su_b['height'] and su_b['x'] > sw_b['x'] and su_b['x'] + su_b['width'] < 340 and abs(sw_b['width'] - su_b['width']) < 1, (sw_b, su_b)
        field = box().locator('.serving-search-row').bounding_box(); assert abs(field['x'] - sw_b['x']) < 1 and abs(field['x'] + field['width'] - su_b['x'] - su_b['width']) < 1, (field, sw_b, su_b)  # S445: the search shares its row with the filter
        p.set_viewport_size({'width': 320, 'height': 740}); p.wait_for_timeout(250); b1, b2, f1 = [box().locator(c).bounding_box() for c in ('.weekday-swap-open', '.weekday-suggest-open', '.serving-search-row')]  # a very small phone: one under the other, never cut off
        assert abs(b1['width'] - b2['width']) < 1 and b2['x'] + b2['width'] <= f1['x'] + f1['width'] + 1 and box().locator('.weekday-suggest-open').evaluate('e=>e.scrollWidth<=e.clientWidth'), (b1, b2, f1); p.set_viewport_size({'width': 360, 'height': 740}); p.wait_for_timeout(250)
        nxt = box().locator('[data-next-primary=true] span').first.inner_text() if box().locator('[data-next-primary=true]').count() else None
        if nxt and nxt in seen: assert seen[-1] == nxt, (seen, nxt)
        click(box(), 'Suggest meal'); p.go_back(); p.wait_for_timeout(400); assert dlg().count() == 0 and box().is_visible(); p.go_back(); p.wait_for_timeout(400); assert box().count() == 0 and p.locator('#list .plan-meal-card').count() and now() == w0
        ask(day); got = idea(); use(); w1 = now(); assert w1['Wed'] == got and others(w0, w1, 'Wed') and len(w1) == 7, (w0, w1, got)
        undo(); assert now() == w0, now(); redo(); assert now() == w1; p.reload(); p.wait_for_timeout(1000); assert now() == w1; tab('This week' if not wk else 'Next week')
        # another place: not kept for the next time
        ask(day); suggest_from('Any meal'); assert source() == 'Any meal' and idea() not in now().values() and saved() is None; got = idea(); before = now(); use(); assert now()['Wed'] == got and others(before, now(), 'Wed'), (before, now()); undo()
        ask(day); assert source() == group; suggest_from('Unassigned meals'); assert idea() == 'Loose roast'; before = now(); use(); assert now()['Wed'] == 'Loose roast' and others(before, now(), 'Wed'), (before, now()); assert ev("()=>meals.find(m=>m.id===943).cat") == ''; ev('()=>validateBackupStorage(captureBackupStorage())'); p.reload(); p.wait_for_timeout(1000); assert now()['Wed'] == 'Loose roast'; undo_ok = ev("()=>!document.getElementById('undo').disabled")
        tab('This week' if not wk else 'Next week'); ask(day); assert 'Loose roast' not in every(); use()
    assert 'Paused and pinned' in names('liked') and 'Paused one' not in names('any') + names('liked') + names('new')
    # next week's own line-up may be moved up to this week, a meal she put there may not
    tab('Next week'); auto = nextw()['Tue']; w = week(); assert auto in w.values() or auto in names('any'), auto; ask('Tuesday'); put = idea(); use(); assert nextw()['Tue'] == put and put not in names('any') + names('liked'), put
    # a day with two groups; the group list starts with them
    other = ev("g=>cats.find(c=>c!==g&&suggestMealPools(activePlanId,'2026-12-23',{days:[c]}).count('day'))", group); two = names('day', 0, days=[group, other]); assert set(names('day', 0, days=[group])) < set(two), two
    ev("([g,o])=>{weekdayCategories.Wednesday=[g,o];saveActiveMealPlan();persist();renderList()}", [group, other]); p.wait_for_timeout(300); tab('This week'); ask(day); assert source() == 'Wednesday\u2019s groups', source(); dlg().locator('.suggest-from-open').click(); p.wait_for_timeout(300); assert list(counts())[0] == 'Wednesday\u2019s groups' and fits(); shot('3-two-groups'); click(frm(), 'Cancel'); click(dlg(), 'Cancel'); click(box(), 'Cancel')
    # --- picking your own meals
    settings_off(); assert not ev('appPlansMeals()'); w0 = week(); ask('Thursday'); assert source() in ('Any meal', '4+ stars or pinned') and idea() not in w0.values(); suggest_from('Not tried yet'); assert saved() == 'new'; got = idea(); use(); assert week() == {**w0, 'Thu': got}, (week(), got); undo(); assert week() == w0; redo()
    tab('Next week'); n0 = nextw(); p.get_by_label('Choose a meal for Friday', exact=True).click(); p.wait_for_timeout(300); click(box(), 'Suggest meal'); assert source() == 'Not tried yet'; got = idea(); assert got not in week().values(); use(); assert nextw() == {**n0, 'Fri': got}, nextw()
    ev('()=>validateBackupStorage(captureBackupStorage())'); assert not errors, errors; print('PASS', name); c.close()



server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(ROOT))); threading.Thread(target=server.serve_forever, daemon=True).start()
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
    files = sys.argv[1:] or ['index.html', 'meal-rotation-test.html']
    if files == ['meal-rotation-test.html']: files.insert(0, 'index.html')  # the test page starts from the sample week made there
    for f in files: run(b, f'http://127.0.0.1:{server.server_port}/', f)
    b.close()
