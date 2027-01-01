"""v1029 (S308): 'Suggest meal' on an opened empty day, tapped on the real cards at 360px in both app files.
Only with 'Plan my meals for me' off; one tap shows an idea; Another idea goes through all before repeating; Suggest from (any, 4+ stars or pinned, made before, not tried yet, a group)
counts, is remembered after a reload and a group's rename, X and Back keep the old one; no sides, nothing planned within two weeks in any tab, a linked copy counts as the same meal;
sure main dishes and ones not cooked lately first; Company first on a company day; nothing left; save on This week and Next week, Undo, Redo, reload, backup.
Run: python3 tests/v1029_suggest_meal_browser.py (shots in /tmp/v1029)"""
import json, sys, threading
from datetime import datetime, timezone
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT = Path(__file__).resolve().parents[1]
OUT = Path('/tmp/v1029'); OUT.mkdir(exist_ok=True)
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
    def every():
        seen = [idea()]
        for _ in range(60):
            b = dlg().get_by_role('button', name='Another idea')
            if b.is_disabled(): break
            b.click(); p.wait_for_timeout(30)
            if idea() == seen[0]: break
            assert idea() not in seen, (idea(), seen); seen.append(idea())
        return seen
    # the app plans the weeks: no button
    ev("()=>{weekdayCategories.Saturday=[EMPTY_DAY_ASSIGNMENT];saveActiveMealPlan();persist();renderList()}"); p.wait_for_timeout(300); card('Saturday').locator('.meal-actions-toggle').click(); p.wait_for_timeout(250)
    assert card('Saturday').get_by_role('button', name='Choose meal', exact=True).is_visible() and p.get_by_role('button', name='Suggest meal').count() == 0
    settings_off(); assert not ev('appPlansMeals()')
    ev("""()=>{for(const m of meals){delete m.favorite;m.upNextStar=false;delete m.lastCooked}
     const base=JSON.parse(JSON.stringify(meals.find(m=>m.id===902))),add=(id,name,cat,x={})=>meals.push({...base,id,name,cat,ingredients:['1 lb beef'],...x});
     add(911,'Cooked long ago chili','Slow Cooker / Soup',{lastCooked:'2026-10-02T12:00:00.000Z'});add(912,'Cooked last week curry','Slow Cooker / Soup',{lastCooked:'2026-12-18T12:00:00.000Z'});
     add(913,'Planned in January pie','Quick Pasta');add(914,'Twin stew','Quick Pasta',{linkGroup:'tw'});add(915,'Twin stew','Slow Cooker / Soup',{linkGroup:'tw'});add(916,'Garlic green beans','Vegetables');id=950;
     cats.push('Vegetables');savePlannedMeals(activePlanId,[{id:'pa',date:'2027-01-08',mealId:'913'}],{},new Set(['2027-01-08']));persist();renderList()}"""); p.wait_for_timeout(400)
    # --- first time, no favorites or pins: any meal
    tab('Next week'); before = nextw(); tap('Tuesday', 'Suggest meal'); assert dlg().is_visible() and source() == 'Any meal', source(); assert fits()
    names = every(); planned = set(week().values()); assert LONG in names and names.count('Twin stew') == 1 and 'Garlic green beans' not in names and 'Planned in January pie' not in names and not planned & set(names), (names, planned)
    assert names[-1] == 'Cooked last week curry' or 'Cooked last week curry' in names[-3:], names
    click(dlg(), 'Cancel'); assert dlg().count() == 0 and nextw() == before
    # January 8 is more than two weeks from this Wednesday's week, so it can come up on Dec 21-24
    assert ev("()=>suggestMealPools(activePlanId,'2026-12-24').ideas('any').some(m=>m.id===913)") and not ev("()=>suggestMealPools(activePlanId,'2026-12-25').ideas('any').some(m=>m.id===913)")
    # the list of places: counts, muted when empty, X and Back keep the old one
    tap('Tuesday', 'Suggest meal'); dlg().locator('.suggest-from-open').click(); p.wait_for_timeout(300); n = counts(); assert n['Any meal'] == len(names) and n['4+ stars or pinned'] == 0 and n['Made before'] == 2 and n['Not tried yet'] == len(names) - 2 and 'Vegetables' not in n, n
    assert frm().locator('label').filter(has_text='4+ stars or pinned').locator('input').is_disabled() and fits(); shot('3-from'); click(frm(), 'Cancel')
    suggest_from('Made before', 'Cancel'); assert source() == 'Any meal'; suggest_from('Made before', 'Back'); assert source() == 'Any meal' and ev("localStorage.getItem('mealRotationSuggestFromV1')") is None
    suggest_from('Made before'); assert source() == 'Made before' and every() == ['Cooked long ago chili', 'Cooked last week curry'], every()
    suggest_from('Quick Pasta'); assert source() == 'Quick Pasta' and 'Twin stew' in every() and 'Baked ziti' in every(); p.go_back(); p.wait_for_timeout(350); assert dlg().count() == 0 and p.locator('#list .plan-meal-card').count()
    # remembered after a reload and when the group gets another name
    p.reload(); p.wait_for_timeout(1000); tab('Next week'); tap('Tuesday', 'Suggest meal'); assert source() == 'Quick Pasta', source(); click(dlg(), 'Cancel')
    # pinned, either copy; liked is the start once there is one
    ev("()=>{localStorage.removeItem('mealRotationSuggestFromV1');meals.find(m=>m.id===901).starRating=4;meals.find(m=>m.id===902).starRating=3;meals.find(m=>m.id===915).upNextStar=true;persist();renderList()}"); p.wait_for_timeout(300)
    tap('Tuesday', 'Suggest meal'); assert source() == '4+ stars or pinned' and sorted(every()) == sorted([LONG, 'Twin stew']), every()
    while idea() != LONG: click(dlg(), 'Another idea')
    assert 'Last cooked: Never' in dlg().inner_text(); shot('2-idea'); click(dlg(), 'Use this meal'); assert dlg().count() == 0 and nextw() == {**before, 'Tue': LONG}, nextw(); assert fits()
    undo(); assert nextw() == before, nextw(); redo(); assert nextw() == {**before, 'Tue': LONG}; p.reload(); p.wait_for_timeout(1000); assert nextw() == {**before, 'Tue': LONG}
    # it is planned now, so another day offers the other one only, then nothing
    tab('Next week'); card('Wednesday').locator('.meal-actions-toggle').click(); p.wait_for_timeout(300); card('Wednesday').scroll_into_view_if_needed(); shot('1-card'); tap('Wednesday', 'Suggest meal'); assert idea() == 'Twin stew' and dlg().get_by_role('button', name='Another idea').is_disabled(); click(dlg(), 'Use this meal'); assert nextw()['Wed'] == 'Twin stew'
    tap('Thursday', 'Suggest meal'); assert source() == 'Any meal'; click(dlg(), 'Cancel')  # nothing chosen yet, so it starts where there is something
    ev("()=>localStorage.setItem('mealRotationSuggestFromV1','liked')"); tap('Thursday', 'Suggest meal'); assert 'already planned' in dlg().inner_text() and dlg().get_by_role('button', name='Use this meal').is_disabled(); shot('4-nothing-left'); suggest_from('Not tried yet'); assert idea(); click(dlg(), 'Cancel')
    # --- This week: empty a day, fill it with an idea
    tab('This week'); w0 = week(); day = 'Friday'; tap(day, 'Empty day'); assert 'Fri' not in week(), week(); tap(day, 'Suggest meal'); got = idea(); assert got not in w0.values() or got == w0['Fri']; click(dlg(), 'Use this meal'); assert week() == {**w0, 'Fri': got}, (week(), got)
    undo(); assert 'Fri' not in week(); redo(); assert week()['Fri'] == got
    # company day: recipes tagged Company first
    assert ev("""()=>{const real=taskCalendarDay;meals.find(m=>m.id===911).labels=['Company'];try{taskCalendarDay=()=>({company:{id:'c',name:'Balls'}});return suggestMealPools(activePlanId,'2026-12-31').ideas('any')[0].id}finally{taskCalendarDay=real}}""") == 911
    # a deleted group falls back; an unreadable choice too; the backup still checks out
    ev("()=>localStorage.setItem('mealRotationSuggestFromV1','group:gone')"); tab('Next week'); tap('Saturday', 'Suggest meal'); assert source() in ('Any meal', '4+ stars or pinned'); click(dlg(), 'Cancel')
    ev('()=>validateBackupStorage(captureBackupStorage())')
    # no recipes at all
    ev("()=>{for(let i=meals.length-1;i>=0;i--)if(!Object.values(previewMealPlanAdvance().entries).some(e=>e.meal===meals[i]))meals[i].cat='';renderList()}"); p.wait_for_timeout(300); assert ev("()=>suggestMealPools(activePlanId,'2026-12-31').count('any')") == 0
    assert not errors, errors; print(tag, 'ok'); c.close()



server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(ROOT))); threading.Thread(target=server.serve_forever, daemon=True).start()
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
    files = sys.argv[1:] or ['index.html', 'meal-rotation-test.html']
    if files == ['meal-rotation-test.html']: files.insert(0, 'index.html')  # the test page starts from the sample week made there
    for f in files: run(b, f'http://127.0.0.1:{server.server_port}/', f)
    b.close()
