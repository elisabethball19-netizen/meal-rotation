"""S477 (v1233): with the master grocery list on, a switch in Edit groceries counts for the week of the meal it was opened from. It always counted for this week,
so an item switched off on a Next week meal stayed on next week's Shopping List. Both app files at 360px. Run: python3 tests/s477_next_week_switches_browser.py"""
import json
import threading
from datetime import datetime, timezone
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT = Path(__file__).resolve().parents[1]
OUT = Path('/tmp/s477'); OUT.mkdir(exist_ok=True)
CHOPS, BEANS, SAUCE = '4 bone-in pork chops, about 1 inch thick', '2 cups green beans', '1 jar apple sauce'


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

    def do_GET(self):  # the test app keeps its code private, so its copy gets one way in
        if not self.path.startswith('/meal-rotation-test.html'): return super().do_GET()
        a = 'function validateBackupCore(d){'; src = (ROOT / 'meal-rotation-test.html').read_text(); assert src.count(a) == 1
        body = src.replace(a, 'window.inApp=(src,arg)=>{const r=eval(src);return typeof r==="function"?r(arg):r};' + a).encode()
        self.send_response(200); self.send_header('Content-Type', 'text/html; charset=utf-8'); self.send_header('Content-Length', str(len(body))); self.end_headers(); self.wfile.write(body)


SEED = '''()=>{const add=(id,name,cat,x={})=>meals.push({...JSON.parse(JSON.stringify(meals[0])),id,name,cat,rotation:true,recipeStatus:'rotation',ingredients:%s,linkedMealIds:[],...x});
 add(901,'Skillet pork chops with a long name that wraps','Slow Cooker / Soup');add(902,'Weekend smoothie','Quick Pasta',{ingredients:['2 mangoes','1 pineapple']});add(903,'Tuna melts','Quick Pasta',{ingredients:['2 cans tuna','1 loaf bread']});
 persist();syncIngredientMaster();const s=readIngredientMaster();for(const k of Object.keys(s.items))s.items[k].on=true;saveIngredientMaster(s);renderList()}''' % json.dumps([CHOPS, BEANS, SAUCE])


def run(b, base, name):
    test = name != 'index.html'; errors = []
    c = b.new_context(viewport={'width': 360, 'height': 740}, device_scale_factor=2, is_mobile=True, has_touch=True, service_workers='block', timezone_id='America/Boise')
    p = c.new_page(); p.set_default_timeout(5000); p.on('pageerror', lambda e: errors.append(str(e)))
    p.clock.install(time=datetime(2027, 1, 1, 20, tzinfo=timezone.utc))  # Friday in Boise; weeks start Monday: Dec 28 and Jan 4
    if test:
        c.add_init_script("for(const [k,v] of Object.entries(%s))if(localStorage.getItem('mealRotationTestSandboxV1:'+k)===null)localStorage.setItem('mealRotationTestSandboxV1:'+k,v)" % json.dumps(run.sample))
    p.goto(base + name); p.wait_for_timeout(900)
    ev = (lambda code, arg=None: p.evaluate('([s,a])=>inApp(s,a)', [code, arg])) if test else p.evaluate
    if not test: ev('quickStartSampleWeek()'); p.wait_for_timeout(1200); run.sample = ev('captureBackupStorage()')
    no = p.get_by_text('Not now', exact=True)
    if no.count(): no.first.click()
    p.wait_for_timeout(300); ev(SEED); ev('()=>{showMealPlanTabs=false;renderList()}'); p.wait_for_timeout(300)
    tidy = lambda: ev("()=>document.querySelectorAll('#aiToast,.page-tip,.serving-undo-toast,.app-notes').forEach(e=>e.remove())")
    tab = lambda t: (tidy(), p.locator('.rotation-week-controls [role=tab]', has_text=t).click(), p.wait_for_timeout(300))
    shop = lambda period, meal=901: sorted(ev("([w,id])=>getGroceryContributions(false,w).filter(s=>String(s.mealId)===String(id)).map(s=>s.original)", [period, meal]))
    undo = lambda: (ev("()=>document.getElementById('undo').click()"), p.wait_for_timeout(300)); redo = lambda: (ev("()=>document.getElementById('redo').click()"), p.wait_for_timeout(300))
    dialog = p.get_by_role('dialog', name='Edit groceries', exact=True)
    switch = lambda text: dialog.locator('.grocery-include-row', has_text=text).locator('.grocery-include-switch')
    save = lambda: (dialog.get_by_label('Save', exact=True).click(), p.wait_for_timeout(400))
    ALL = sorted([CHOPS, BEANS, SAUCE])

    def card(date):
        x = p.locator(f'.plan-meal-card[data-date="{date}"]').first
        if 'plan-card-expanded' not in (x.get_attribute('class') or ''): x.locator('[aria-expanded]').first.click(); p.wait_for_timeout(300)
        x.get_by_role('button', name='Groceries', exact=True).first.click(); p.wait_for_timeout(300); assert dialog.count() == 1

    # the same recipe this week (Sat Jan 2) and next week (Tue Jan 5)
    ev("()=>savePlannedMeals(activePlanId,[{id:'a',date:'2027-01-02',mealId:901},{id:'b',date:'2027-01-05',mealId:901}],{'2027-01-05':'Ball family','2027-01-06':'Ball family'})"); p.wait_for_timeout(300)
    assert shop('rotation') == ALL and shop('next') == ALL, (shop('rotation'), shop('next'))

    # her report: switched off on the Next week card, gone from next week's list only
    tab('Next week'); card('2027-01-05'); assert 'next week only' in dialog.locator('.grocery-purpose-note').text_content()
    switch('pork chops').click(); save()
    assert shop('next') == sorted([BEANS, SAUCE]) and shop('rotation') == ALL, (shop('next'), shop('rotation'))
    assert len(shop('both')) == 5
    card('2027-01-05'); assert not switch('pork chops').is_checked() and switch('green beans').is_checked(); p.screenshot(path=str(OUT / (name + '-off.png'))); dialog.get_by_label('Cancel', exact=True).click(); p.wait_for_timeout(200)
    # what the Shopping List page itself shows
    ev("()=>{saveGroceryPeriod('next');groceryTabActive=true;renderList()}"); p.wait_for_timeout(500); text = p.locator('body').inner_text(); assert 'pork chops' not in text and 'green beans' in text
    p.screenshot(path=str(OUT / (name + '-list.png')))
    ev("()=>{saveGroceryPeriod('current');renderList()}"); p.wait_for_timeout(400); assert 'pork chops' in p.locator('body').inner_text(); ev("()=>{groceryTabActive=false;rotationWeekOffset=0;renderList()}")

    # this week has its own choice; neither touches the other; Undo and Redo, one at a time
    tab('This week'); card('2027-01-02'); assert switch('pork chops').is_checked() and 'this week only' in dialog.locator('.grocery-purpose-note').text_content(); switch('green beans').click(); save()
    assert shop('rotation') == sorted([CHOPS, SAUCE]) and shop('next') == sorted([BEANS, SAUCE])
    undo(); assert shop('rotation') == ALL and shop('next') == sorted([BEANS, SAUCE]); undo(); assert shop('next') == ALL
    redo(); redo(); assert shop('rotation') == sorted([CHOPS, SAUCE]) and shop('next') == sorted([BEANS, SAUCE])

    # cancel changes nothing
    saved = ev('captureState()'); tab('Next week'); card('2027-01-05'); switch('apple sauce').click(); dialog.get_by_label('Cancel', exact=True).click(); p.wait_for_timeout(200); assert shop('next') == sorted([BEANS, SAUCE]) and ev('captureState()') == saved

    # bought this week, switched off and on again for next week: this week's check stays
    key = "([w,on])=>{const s=getGroceryContributions(true,'both').find(s=>String(s.mealId)==='901'&&s.original===%s&&grocerySourceWeek(s)===w);if(on!=null){groceryOccurrenceChecks.checks[s.id]=on;if(s.quantity)(groceryOccurrenceChecks.quantities??={})[s.id]={lo:s.quantity.lo,hi:s.quantity.hi};saveGroceryOccurrenceChecks()}return grocerySourceChecked(s)}" % json.dumps(SAUCE)
    weeks = ev("()=>[groceryWeekKey(),shiftPlanDate(groceryWeekKey(),7)]"); assert ev(key, [weeks[0], True])
    card('2027-01-05'); switch('apple sauce').click(); save(); assert shop('next') == [BEANS]; card('2027-01-05'); switch('apple sauce').click(); save()
    assert shop('next') == sorted([BEANS, SAUCE]) and ev(key, [weeks[0], None]) and not ev(key, [weeks[1], None])

    # a master list change reaches both weeks' choices; a line added to the recipe comes too, and a renamed line keeps its switch
    ev("t=>setIngredientMasterFromEdit(t,false,null)", BEANS); assert shop('next') == [SAUCE]; undo(); assert shop('next') == sorted([BEANS, SAUCE])
    ev("()=>{const m=meals.find(x=>x.id===901);ingredientMasterSavedChoiceGaps();m.ingredients=[...m.ingredients,'3 parsnips'];persist();syncIngredientMaster();const s=readIngredientMaster();for(const k of Object.keys(s.items))if(/parsnip/.test(k))s.items[k].on=true;saveIngredientMaster(s);ingredientMasterSavedChoiceGaps()}")
    assert '3 parsnips' in shop('next') and '3 parsnips' in shop('rotation') and CHOPS not in shop('next'), (shop('next'), shop('rotation'))

    # Plan ahead's own Groceries window, a date three weeks away: kept for that week, and shopping early uses it
    ev("()=>savePlannedMeals(activePlanId,[...plannedMealsFor(activePlanId),{id:'c',date:'2027-01-20',mealId:903,shopEarly:true,shopFrom:'2027-01-01'}])"); assert '1 loaf bread' in shop('rotation', 903)
    ev("()=>openPlanGroceries(activePlanId,plannedMealsFor(activePlanId).find(x=>x.id==='c'),()=>{})"); p.wait_for_timeout(300); pop = p.locator('.plan-groceries-popup')
    if not pop.locator('.plan-groceries-row').first.is_visible(): pop.locator('.plan-groceries-toggle').click()
    pop.locator('.plan-groceries-row', has_text='bread').locator('input').click(); pop.get_by_label('Done', exact=True).click(); p.wait_for_timeout(300)
    assert shop('rotation', 903) == ['2 cans tuna'], shop('rotation', 903); undo(); assert len(shop('rotation', 903)) == 2

    # Other meals of next week
    ev("()=>{mealPlans.find(p=>p.id===activePlanId).extraMealsV1=[{id:'x',mealId:'902',pinned:true}];rotationWeekOffset=1;renderList()}"); p.wait_for_timeout(300)
    if len(shop('next', 902)):
        before = shop('rotation', 902); row = p.locator('.extra-meal-row').first; row.locator('.side-arrow-toggle').click(); p.wait_for_timeout(300); p.locator('.extra-meal-row').first.get_by_role('button', name='Groceries', exact=True).click(); p.wait_for_timeout(300)
        switch('mangoes').click(); save(); assert shop('next', 902) == ['1 pineapple'] and shop('rotation', 902) == before; run.extra = True
    assert run.extra, 'an Other meal stays for next week'

    # a recipe opened from Recipes that is only on next week's plan: next week's choice
    ev("()=>{mealPlans.find(p=>p.id===activePlanId).extraMealsV1=[];savePlannedMeals(activePlanId,plannedMealsFor(activePlanId).filter(x=>x.id!=='c').concat({id:'d',date:'2027-01-07',mealId:903}));openTopIngredientChooser(meals.find(m=>m.id===903))}"); p.wait_for_timeout(300)
    switch('bread').click(); save(); assert shop('next', 903) == ['2 cans tuna'], shop('next', 903)

    # a reload, then next week comes: what was chosen for it is there; the week after, the master list is back
    p.reload(); p.wait_for_timeout(900); assert CHOPS not in shop('next')
    data = ev('captureBackupStorage()'); assert '901@' + weeks[1] in data['mealRotationSelectedIngredientsV1']
    lines = ev("([w])=>{const sel=JSON.parse(%s.getItem('mealRotationSelectedIngredientsV1'));const m=meals.find(x=>x.id===901);return [w,shiftPlanDate(w,7)].map(k=>grocerySelectionsForMeal(m,sel,k))}" % ('testStorage' if test else 'localStorage'), [weeks[1]]); assert CHOPS not in lines[0] and CHOPS in lines[1]
    p.clock.set_fixed_time(datetime(2027, 1, 4, 20, tzinfo=timezone.utc)); p.reload(); p.wait_for_timeout(900)
    if not p.locator('.start-next-week-dialog').count(): p.get_by_role('button', name='Start next week').first.click(); p.wait_for_timeout(300)
    p.locator('.start-next-week-dialog button', has_text='Start next week →').last.click(); p.wait_for_timeout(1000)
    assert ev('groceryWeekKey()') == weeks[1] and CHOPS not in shop('rotation') and BEANS in shop('rotation'), shop('rotation')

    # the recipe deleted: its weekly choices go too, and come back with Undo
    ev("()=>applyRecipeBulk(['901'],{delete:true},{noBin:true})"); p.wait_for_timeout(300); assert '901@' not in ev('captureBackupStorage()')['mealRotationSelectedIngredientsV1']; undo(); assert '901@' in ev('captureBackupStorage()')['mealRotationSelectedIngredientsV1']
    assert not errors, errors; print(name, 'OK'); c.close()


if __name__ == '__main__':
    server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(ROOT))); threading.Thread(target=server.serve_forever, daemon=True).start(); run.extra = False
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for name in ['index.html', 'meal-rotation-test.html']: run(b, f'http://127.0.0.1:{server.server_port}/', name)
        b.close()
    server.shutdown()
