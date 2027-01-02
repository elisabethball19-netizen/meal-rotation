"""S495 (Elisabeth's idea 2027-01-01 4:15 PM Pacific): a day's note about company opens the whole visit: Choose snacks, Scale meals, Choose meals, Change dates.
Both app files at 360px. Run: python3 tests/v1251_visit_window_browser.py (shots in /tmp/v1251)"""
import json
import sys
import threading
from datetime import datetime, timezone
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).resolve().parent))
from v1165_week_tabs_browser import Quiet, ROOT
OUT = Path('/tmp/v1251'); OUT.mkdir(exist_ok=True)


def run(b, base, name):
    test = name != 'index.html'; errors = []
    c = b.new_context(viewport={'width': 360, 'height': 740}, device_scale_factor=2, is_mobile=True, has_touch=True, service_workers='block', timezone_id='America/Boise')
    p = c.new_page(); p.set_default_timeout(4000); p.on('pageerror', lambda e: errors.append(str(e)))
    p.clock.install(time=datetime(2027, 1, 1, 19, tzinfo=timezone.utc))  # Friday; next week starts Mon Jan 4
    c.add_init_script("""for(const k of ["","mealRotationTestSandboxV1:"])localStorage.setItem(k+"mealRotationBackupNudgeV1",'{"first":"2026-12-22","asked":"2027-12-31"}')""")
    if test: c.add_init_script("for(const [k,v] of Object.entries(%s))if(localStorage.getItem('mealRotationTestSandboxV1:'+k)===null)localStorage.setItem('mealRotationTestSandboxV1:'+k,v)" % json.dumps(run.sample))
    p.goto(base + name); p.wait_for_timeout(900)
    ev = (lambda code, arg=None: p.evaluate('([s,a])=>inApp(s,a)', [code, arg])) if test else p.evaluate
    if not test: ev('quickStartSampleWeek()'); p.wait_for_timeout(1200); run.sample = ev('captureBackupStorage()')
    no = p.get_by_text('Not now', exact=True)
    if no.count(): no.first.click()
    store = 'testStorage' if test else 'localStorage'
    undo = lambda: (ev("()=>document.getElementById('undo').click()"), p.wait_for_timeout(300)); redo = lambda: (ev("()=>document.getElementById('redo').click()"), p.wait_for_timeout(300))
    ev("""()=>{const e=calendarWeekPlan(1).entries,N={Tuesday:'Argentine Pork Chops with Charred Chimichurri',Wednesday:'Thai Boat Noodle',Thursday:'Chicken Curry',Friday:'Honey Mustard Chicken',Saturday:'Thai Khao Soi'};
      for(const x of e)if(N[x.day]){const m=meals.find(m=>m.id===x.meal.id);if(m)m.name=N[x.day]}
      for(const m of meals)if(/Curry|Honey|Khao|lemon/i.test(m.name))m.labels=['Company'];persist();document.querySelector('.page-video-card')?.remove()}""")

    def chored(a, z, guests=5, events=True, extra=None):
        days = {f'2027-01-{d:02d}': {'company': {'id': f'g1@2027-01-{a:02d}', 'name': 'Ball family', 'guests': guests}} for d in range(a, z + 1)}
        for k, v in (extra or {}).items(): days[k] = {**days.get(k, {}), **v}
        ev(f"v=>{store}.setItem('sharedHandoffV1:taskCalendar',v)", json.dumps({'app': 'task-planner', 'version': 1, 'household': 4, 'days': days, 'events': [{'id': 'g1', 'name': 'Ball family', 'kind': 'company', 'start': f'2027-01-{a:02d}', 'end': f'2027-01-{z:02d}'}] if events else [], 'gone': []}))
        ev("()=>syncSharedEvents()"); p.wait_for_timeout(300); ev("()=>{mealsEventsOpen=false;rotationWeekOffset=1;renderList({readOnly:true})}"); p.wait_for_timeout(200)
    shot = lambda n: (p.wait_for_timeout(300), p.screenshot(path=str(OUT / f'{name.split(".")[0]}-{n}.png')))
    sheet = p.locator('.visit-options'); win = p.locator('.visit-scale-window'); rows = win.locator('.visit-scale-row')
    def ask(date): p.locator(f'.calendar-day-note[data-calendar-date="{date}"]').first.click(); p.wait_for_timeout(300)
    def tap(words): sheet.get_by_role('button', name=words, exact=True).click(); p.wait_for_timeout(500)
    labels = lambda: sheet.locator('.more-option-row').all_inner_texts()
    sizes = lambda: ev("()=>{const s=previewMealPlanAdvance(null,null,activePlanId);return Object.fromEntries(s.entries.filter(e=>!e.linkedTo).map(e=>[e.day.slice(0,3),planEntryMultiplier(s.plan,e,true)]))}")
    depth = lambda: ev('()=>history.length')
    mealOn = lambda day: ev("d=>{const s=previewMealPlanAdvance(null,null,activePlanId);return calendarDayEntries(s.plan,d,s.entries)[0]?.meal.name||''}", day)
    event = lambda: ev("()=>planNameGroups(planNamesFor(activePlanId,true)).filter(g=>g.name).map(g=>[g.name,g.from.slice(5),g.to.slice(5)])")
    out = lambda: ev(f"()=>JSON.parse({store}.getItem('sharedHandoffV1:mealEvents')).events.map(e=>[e.name,e.start.slice(5),e.end.slice(5)])")

    chored(5, 9); assert event() == [['Ball family', '01-05', '01-09']], event()
    ask('2027-01-06'); assert sheet.locator('h3').inner_text() == 'You have five guests coming from Tue, Jan 5 to Sat, Jan 9 (Ball family)', sheet.locator('h3').inner_text()
    assert labels() == ['Choose snacks', 'Scale meals', 'Choose meals', 'Change dates'], labels(); assert not p.locator('.calendar-question-bar').count(); shot('1-window')
    look = lambda q: ev("q=>{const b=document.querySelector(q),s=getComputedStyle(b),v=b.querySelector('svg').getBoundingClientRect(),t=b.querySelector('.more-option-label');return [Math.round(b.getBoundingClientRect().height),s.padding,s.gap,v.width,getComputedStyle(t).fontSize,getComputedStyle(t).color]}", q)
    mine = look('.visit-options .more-option-row'); p.go_back(); p.wait_for_timeout(400); assert not sheet.count()
    ev("()=>openGroceryMoreMenu(()=>{},'',()=>{})"); p.wait_for_timeout(300); assert mine == look('.compact-meal-dialog .more-option-row'), (mine, look('.compact-meal-dialog .more-option-row')); p.go_back(); p.wait_for_timeout(400)
    # snacks: the window there was
    ask('2027-01-06'); tap('Choose snacks'); assert p.locator('.event-grocery-window').count() == 1; p.go_back(); p.wait_for_timeout(400)

    # Scale meals: the guests' amount is among the sizes, nothing changes on X
    usual = sizes(); assert set(usual.values()) == {1}; ask('2027-01-06'); tap('Scale meals'); pills = win.locator('.visit-scale-all .recipe-scale-option')
    assert pills.all_inner_texts() == ['1×', '1½×', '2×', '2¼×', '3×'] and win.locator('.visit-scale-all [aria-pressed=true]').inner_text() == '2¼×' and rows.count() == 5 and not win.locator('.visit-scale-rows .visit-scale-pills').count()
    assert rows.nth(0).locator('.visit-scale-size').inner_text() == '2¼×'; shot('2-scale'); win.get_by_role('button', name='Cancel').click(); p.wait_for_timeout(400); assert sizes() == usual
    # one meal its own, the rest all at once; one Undo step
    steps = depth(); ask('2027-01-06'); tap('Scale meals'); rows.nth(2).click(); p.wait_for_timeout(200); win.locator('.visit-scale-rows .recipe-scale-option', has_text='3×').click(); assert [rows.nth(i).locator('.visit-scale-size').inner_text() for i in range(5)] == ['2¼×', '2¼×', '3×', '2¼×', '2¼×']; shot('3-one-open')
    assert p.evaluate('document.documentElement.scrollWidth') <= 360 and win.evaluate('e=>e.scrollWidth<=e.clientWidth')
    save = lambda: (win.get_by_role('button', name='Save amounts').click(), p.wait_for_timeout(500)); save(); assert not win.count(); want = {**usual, 'Tue': 2.25, 'Wed': 2.25, 'Thu': 3, 'Fri': 2.25, 'Sat': 2.25}; assert sizes() == want, sizes(); assert depth() == steps + 1, (steps, depth())
    undo(); assert sizes() == usual, sizes(); redo(); assert sizes() == want, sizes()
    # opened again it shows what is saved; All meals sets every meal again, the one with its own too
    ask('2027-01-08'); tap('Scale meals'); assert rows.nth(2).locator('.visit-scale-size').inner_text() == '3×'; win.locator('.visit-scale-all .recipe-scale-option', has_text='2×').first.click(); assert set(win.locator('.visit-scale-size').all_inner_texts()) == {'2×'}; save(); assert sizes()['Thu'] == 2 and sizes()['Tue'] == 2; undo(); assert sizes() == want, (sizes(), want)
    # Other: an amount of its own, not zero or blank
    ask('2027-01-08'); tap('Scale meals'); field = win.get_by_label('All meals, other multiplier'); field.fill('0'); win.get_by_role('button', name='Save amounts').click(); assert win.count() == 1 and 'greater than zero' in win.inner_text(); field.fill('2.5'); save(); assert sizes()['Wed'] == 2.5 == sizes()['Thu']; undo(); assert sizes() == want; undo(); assert sizes() == usual

    # Choose meals: starts on the tapped day, with a circle for each day and the company meals first
    ask('2027-01-06'); tap('Choose meals'); pick = p.locator('.weekday-meal-picker'); assert 'Choose dinner' in pick.inner_text() and pick.locator('.calendar-suggest-card strong').inner_text() == 'Company meals'; shot('4-choose')
    row = pick.locator('.calendar-suggest-card .master-category-meals > *', has_text='Honey Mustard').first; row.click(); p.wait_for_timeout(200); before = mealOn('Wednesday'); pick.locator('button[aria-label=Save]').click(); p.wait_for_timeout(600); assert before == 'Thai Boat Noodle' and mealOn('Wednesday') == 'Honey Mustard Chicken', mealOn('Wednesday')

    # S502: Suggest meal starts with the recipes tagged Company, also one from a group the weeks don't use; a paused one, a side and a planned one are left out; the usual group is one tap away
    near = ev("""()=>{const base=JSON.parse(JSON.stringify(meals.find(m=>/Honey/.test(m.name)))),add=(id,name,cat,labels,x={})=>meals.push({...base,id,name,cat,labels,upNextStar:false,lastCooked:undefined,rotation:true,recipeStatus:'rotation',ingredients:['2 lb chicken'],...x});
      const g=weekdayCategories.Thursday[0];add(981,'Company roast',g,['Company']);add(982,'Company paella',cats.find(c=>c!==g&&groupUsesRotation(c)&&!mealInSideGroup({cat:c})),['company']);add(983,'Paused company pie',g,['Company'],{rotation:false,recipeStatus:'up-next'});add(984,'Everyday dish',g,[]);add(985,'Loose company lamb','',['Company']);
      id=990;persist();renderList({readOnly:true});return previewMealPlanAdvance(null,null,activePlanId).entries.map(e=>e.meal.name)}"""); p.wait_for_timeout(200)
    sug = p.locator('.suggest-meal-panel'); source = lambda: sug.locator('.suggest-from-open>span').nth(1).inner_text(); idea = lambda: sug.locator('.suggest-meal-name').inner_text()
    def every():
        seen = [idea()]
        while sug.get_by_role('button', name='Another idea').is_enabled():
            sug.get_by_role('button', name='Another idea').click(); p.wait_for_timeout(60)
            if idea() == seen[0]: break
            seen.append(idea())
        return seen
    def suggest(date='2027-01-07'): ask(date); tap('Choose meals'); pick.get_by_role('button', name='Suggest meal', exact=True).click(); p.wait_for_timeout(400)
    close = lambda: [(p.go_back(), p.wait_for_timeout(350)) for _ in range(2)]
    suggest(); assert source() == 'Company meals', source(); got = every(); assert {'Company roast', 'Company paella', 'Loose company lamb'} - set(near) <= set(got) and 'Company paella' in got and not {'Paused company pie', 'Everyday dish'} & set(got) and not set(got) & set(near), (got, near); shot('7-suggest')
    sug.locator('.suggest-from-open').click(); p.wait_for_timeout(300); frm = p.locator('.suggest-from-panel'); names = frm.locator('label span').all_inner_texts(); assert names[0] == 'Company meals' and p.evaluate('document.documentElement.scrollWidth<=innerWidth'); shot('8-suggest-from')
    frm.get_by_text('Any meal', exact=True).click(); frm.get_by_role('button', name='Save').click(); p.wait_for_timeout(300); assert source() == 'Any meal' and ev(f"()=>{store}.getItem('mealRotationSuggestFromV1')") is None; close(); suggest(); assert source() == 'Company meals'
    while idea() != 'Company paella': sug.get_by_role('button', name='Another idea').click()
    sug.get_by_role('button', name='Use this meal').click(); p.wait_for_timeout(500); pick.locator('button[aria-label=Save]').click(); p.wait_for_timeout(600); assert mealOn('Thursday') == 'Company paella', mealOn('Thursday')
    suggest('2027-01-08'); assert source() == 'Company meals' and 'Company paella' not in every(); close(); undo()
    # none left: the usual group, as before; a day without company has no Company meals
    ev("()=>{for(const m of meals)if([981,982,985].includes(m.id))m.labels=[];persist()}"); ev("d=>{const q=suggestMealPools(activePlanId,d);for(const m of q.ideas('company'))m.labels=[];persist()}", '2027-01-07'); suggest(); assert source() not in ('Company meals', '') and idea(), source(); close()
    ev("()=>{meals.find(m=>m.id===981).labels=['Company'];persist()}"); assert ev("()=>[suggestMealPools(activePlanId,'2027-01-07').total('company'),suggestMealPools(activePlanId,'2027-01-20').total('company')]")[1] == 0
    ev("()=>{meals.splice(0,meals.length,...meals.filter(m=>m.id<981||m.id>985));persist();renderList({readOnly:true})}"); p.wait_for_timeout(200)

    # Change dates: the meal that was chosen goes along, the app's own stay; Smorgas Chored gets the dates; Undo
    def dates(a, z): tap('Change dates'); pop = p.locator('.plan-date-popup'); pop.locator(f'[data-date="{a}"]').click(); pop.locator(f'[data-date="{z}"]').click(); pop.get_by_role('button', name='Use this date').click(); p.wait_for_timeout(700)
    thursday = mealOn('Thursday'); steps = depth(); ask('2027-01-06'); tap('Change dates'); shot('5-dates'); p.go_back(); p.wait_for_timeout(400); assert event()[0][1:] == ['01-05', '01-09']
    ask('2027-01-06'); dates('2027-01-06', '2027-01-10'); assert event() == [['Ball family', '01-06', '01-10']], event(); assert depth() == steps + 1
    assert mealOn('Thursday') == 'Honey Mustard Chicken' and mealOn('Wednesday') == 'Thai Boat Noodle', (mealOn('Wednesday'), mealOn('Thursday')); ev("()=>syncSharedEvents()"); p.wait_for_timeout(300); assert out() == [['Ball family', '01-06', '01-10']] and event()[0][1:] == ['01-06', '01-10'], out()
    assert p.locator('.calendar-day-note[data-calendar-date="2027-01-10"]').count() == 1 and not p.locator('.calendar-day-note[data-calendar-date="2027-01-05"]').count()
    undo(); assert event()[0][1:] == ['01-05', '01-09'] and mealOn('Wednesday') == 'Honey Mustard Chicken' and mealOn('Thursday') == thursday, event(); ev("()=>syncSharedEvents()"); p.wait_for_timeout(300); assert out() == [['Ball family', '01-05', '01-09']]
    # its amount moves along; a day longer keeps meals where they are
    ask('2027-01-06'); tap('Scale meals'); save(); ask('2027-01-06'); dates('2027-01-05', '2027-01-10'); assert event()[0][1:] == ['01-05', '01-10'] and mealOn('Wednesday') == 'Honey Mustard Chicken' and sizes()['Sun'] == 2.25, sizes(); undo(); undo(); assert set(sizes().values()) == {1}
    # days of another event: nothing changes
    ev("()=>{const n=planNamesFor(activePlanId);n['2027-01-12']='Camping';writePlanNames(activePlanId,n)}"); ask('2027-01-06'); dates('2027-01-10', '2027-01-13'); assert event()[0][1:] == ['01-05', '01-09'] and '“Camping” is on some of those days' in p.locator('body').inner_text(), event()
    p.keyboard.press('Escape'); p.reload(); p.wait_for_timeout(1000)
    if p.get_by_text('Not now', exact=True).count(): p.get_by_text('Not now', exact=True).first.click()
    ev("()=>{const n=planNamesFor(activePlanId);delete n['2027-01-12'];writePlanNames(activePlanId,n)}")

    # S501: Coming up after Start next week: a visit is one entry, with the rows of its own window; a busy day in it offers its easy meal there, one outside it stays by itself
    chored(5, 9, extra={'2027-01-07': {'busy': ['Dentist']}, '2027-01-10': {'busy': ['Piano lessons']}}); ev("()=>{openCalendarQuestions(null)}"); p.wait_for_timeout(400); week = p.locator('.calendar-questions-dialog')
    assert week.locator('.calendar-question-day').all_inner_texts() == ['You have five guests coming from Tue, Jan 5 to Sat, Jan 9 (Ball family)', 'Sunday is busy with Piano lessons'], week.locator('.calendar-question-day').all_inner_texts()
    got = week.locator('.calendar-question-rows .more-option-row').all_inner_texts(); assert got[:4] == ['Choose snacks', 'Scale meals', 'Choose meals', 'Change dates'] and not week.get_by_text('Company snacks').count(), got; shot('6-coming-up')
    week.get_by_role('button', name='Scale meals').click(); p.wait_for_timeout(400); assert rows.count() == 5 and not week.count(); p.go_back(); p.wait_for_timeout(400)
    # one day: the singular words; a busy day too keeps its own choices
    chored(7, 7, 1, extra={'2027-01-07': {'busy': ['Dentist']}, '2027-01-08': {'busy': ['Piano']}}); ask('2027-01-07'); assert sheet.locator('h3').inner_text() == 'You have one guest coming on Thursday (Ball family), and it’s a busy day', sheet.locator('h3').inner_text()
    got = labels(); assert got[:4] == ['Choose snacks', 'Scale meal', 'Choose meal', 'Change date'], got; tap('Scale meal'); assert not win.count() and p.locator('.recipe-scale-window input[type=number]').input_value() == '1.25'; p.go_back(); p.wait_for_timeout(400); ask('2027-01-07'); tap('Choose meal'); assert p.locator('.weekday-meal-picker').count() == 1; p.go_back(); p.wait_for_timeout(400)
    # a busy day keeps its window with the bar
    ask('2027-01-08'); assert not sheet.count() and p.locator('.calendar-questions-dialog').count() == 1; p.go_back(); p.wait_for_timeout(400)
    # no number of guests, and a visit that is no event here (a weekly one): no dates to change, each meal gets its amount
    ev("()=>savePlannedMeals(activePlanId,[],{})"); p.wait_for_timeout(300); chored(5, 6, None, events=False); ask('2027-01-05'); assert sheet.locator('h3').inner_text() == 'You have company from Tue, Jan 5 to Wed, Jan 6 (Ball family)' and 'Change dates' not in labels(), (sheet.locator('h3').inner_text(), labels())
    tap('Scale meals'); assert win.locator('.visit-scale-all .recipe-scale-option').first.inner_text() == '½×'; win.locator('.visit-scale-all .recipe-scale-option', has_text='3×').click(); save(); assert sizes()['Tue'] == 3 == sizes()['Wed'] and sizes()['Thu'] == 1, sizes(); undo(); assert set(sizes().values()) == {1}
    assert not errors, errors; c.close(); print('PASS', name)


if __name__ == '__main__':
    s = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(ROOT))); threading.Thread(target=s.serve_forever, daemon=True).start()
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for f in ('index.html', 'meal-rotation-test.html'): run(b, f'http://127.0.0.1:{s.server_port}/', f)
        b.close()
    s.shutdown()
