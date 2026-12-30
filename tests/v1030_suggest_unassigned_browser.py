"""v1030 (S309): 'Unassigned meals' in Suggest from, on the real cards at 360px in both app files. Last in the list, only when there are some; not part of Any meal;
known sides, AI and clipped recipes and ones that also sit in a group left out; sure main dishes before unsure ones; used on This week and Next week, Undo, Redo, reload, backup,
Start next week, the recipe stays unassigned and its groceries count; the starting place when nothing is in a group. Run: python3 tests/v1030_suggest_unassigned_browser.py (shots in /tmp/v1030)"""
import json, sys, threading
from datetime import datetime, timezone
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT = Path(__file__).resolve().parents[1]
OUT = Path('/tmp/v1030'); OUT.mkdir(exist_ok=True)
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
    settings_off(); assert not ev('appPlansMeals()'); K = "mealRotationSuggestFromV1"
    pool = lambda v='unassigned': ev("v=>suggestMealPools(activePlanId,'2026-12-31').ideas(v).map(m=>m.name)", v)
    tab('Next week'); tap('Tuesday', 'Suggest meal'); dlg().locator('.suggest-from-open').click(); p.wait_for_timeout(300); assert 'Unassigned meals' not in counts(); click(frm(), 'Cancel'); click(dlg(), 'Cancel'); any0 = sorted(pool('any'))
    ev("""()=>{const base=JSON.parse(JSON.stringify(meals.find(m=>m.id===902))),add=(id,name,x={})=>meals.push({...base,id,name,cat:'',labels:[],upNextStar:false,lastCooked:undefined,ingredients:['1 cup flour'],...x});
     add(921,'Grandma Ruth\u2019s Sunday chicken with gravy and a very long name that wraps',{ingredients:['2 lb chicken thighs']});add(922,'Mystery bake');add(923,'Garlic bread',{labels:['Side']});add(924,'From AI',{aiRecipe:true});add(925,'Clipped one',{clippedRecipe:true});id=950;persist();renderList()}"""); p.wait_for_timeout(300)
    CH = 'Grandma Ruth\u2019s Sunday chicken with gravy and a very long name that wraps'
    assert pool() == [CH, 'Mystery bake'], pool(); assert sorted(pool('any')) == any0
    tap('Tuesday', 'Suggest meal'); dlg().locator('.suggest-from-open').click(); p.wait_for_timeout(300); n = counts(); assert list(n)[-1] == 'Unassigned meals' and n['Unassigned meals'] == 2, n
    assert fits(); frm().locator('.suggest-from-list').evaluate('e=>e.scrollTop=9999'); shot('1-from'); click(frm(), 'Cancel'); suggest_from('Unassigned meals'); assert source() == 'Unassigned meals' and idea() == CH and 'Unassigned meals · Last cooked: Never' in dlg().inner_text(); assert fits(); shot('2-idea')
    before = nextw(); click(dlg(), 'Use this meal'); assert nextw() == {**before, 'Tue': CH}, nextw(); undo(); assert nextw() == before; redo(); p.reload(); p.wait_for_timeout(1000); assert nextw() == {**before, 'Tue': CH}
    assert ev("()=>meals.find(m=>m.id===921).cat") == ''; tab('Next week'); shot('3-card')
    # this week, with its groceries
    tab('This week'); w0 = week(); tap('Friday', 'Empty day'); tap('Friday', 'Suggest meal'); assert source() == 'Unassigned meals' and idea() == 'Mystery bake'; click(dlg(), 'Use this meal'); assert week() == {**w0, 'Fri': 'Mystery bake'}, week()
    undo(); assert 'Fri' not in week(); redo(); assert week()['Fri'] == 'Mystery bake'
    ev('()=>validateBackupStorage(captureBackupStorage())'); card('Friday').locator('.meal-actions-toggle').click(); p.wait_for_timeout(250); assert card('Friday').locator('.shared-meal-actions').get_by_role('button', name='Edit recipe').is_visible()
    p.reload(); p.wait_for_timeout(1000); assert week()['Fri'] == 'Mystery bake'
    # the new week: Tuesday's meal is there, the uncooked Friday one carries over
    p.clock.set_fixed_time(datetime(2026, 12, 27, 19, tzinfo=timezone.utc)); ev('()=>renderList()'); p.wait_for_timeout(200)
    p.get_by_role('button', name='Start next week', exact=True).first.click(); p.wait_for_timeout(300); p.locator('.start-week-choice').filter(has_text='Mystery bake').locator('input').first.uncheck(); p.locator('.start-next-week-dialog').get_by_role('button', name='Start next week →').click(); p.wait_for_timeout(700); w = week(); assert w['Tue'] == CH and w['Fri'] == 'Mystery bake', w
    # nothing in a group: it starts with Unassigned meals
    ev("()=>{localStorage.removeItem('mealRotationSuggestFromV1');for(const m of meals)if(m.id>=921&&m.id<=922||m.leftoversCard)continue;else m.cat='';meals.push({...JSON.parse(JSON.stringify(meals.find(m=>m.id===922))),id:930,name:'Loose stew'});id=950}")
    assert ev("()=>savedSuggestFrom(suggestMealPools(activePlanId,'2026-12-31'))") == 'unassigned'
    assert not errors, errors; print('PASS', name); c.close()



server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(ROOT))); threading.Thread(target=server.serve_forever, daemon=True).start()
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
    files = sys.argv[1:] or ['index.html', 'meal-rotation-test.html']
    if files == ['meal-rotation-test.html']: files.insert(0, 'index.html')  # the test page starts from the sample week made there
    for f in files: run(b, f'http://127.0.0.1:{server.server_port}/', f)
    b.close()
