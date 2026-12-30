"""S317: changing the day the week starts on keeps every coming meal on its date (it used to hide next week's). Both app files at 360px.
Every start day from every day of the week, people who pick their own meals and app-planned weeks, typed dinners, pinned meals, skipped and trip days,
a size, a week that never had its start saved; Undo, Redo, Cancel settings, reload, backup; and meals an earlier version hid come back at opening.
Run: python3 tests/v1044_week_start_keeps_meals_browser.py [index.html|meal-rotation-test.html]"""
import sys, threading, json
from datetime import datetime, timedelta, timezone
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT = Path(__file__).resolve().parents[1]


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

    def do_GET(self):  # the test app keeps its code private, so its copy gets one way in
        if not self.path.startswith('/meal-rotation-test.html'): return super().do_GET()
        a = 'function validateBackupCore(d){'; src = (ROOT / 'meal-rotation-test.html').read_text(); assert src.count(a) == 1
        body = src.replace(a, 'window.inApp=(src,arg)=>{const r=eval(src);return typeof r==="function"?r(arg):r};' + a).encode()
        self.send_response(200); self.send_header('Content-Type', 'text/html; charset=utf-8'); self.send_header('Content-Length', str(len(body))); self.end_headers(); self.wfile.write(body)


DAYS = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']

HELP = '''()=>{const W=window;W.t={
 iso:(plan,e)=>cookingLocalDate(scheduledOccurrenceDate({...e,planId:plan.id},plan.rotationCalendar)),
 mains:(plan,entries)=>entries.filter(e=>e.linkedTo==null&&!e.servingParentId&&!e.batchExtra&&e.meal&&!e.emptyWeek),
 dates:()=>{clearAllocationMemo();const out={},add=(d,n)=>(out[d]??=[]).push(n),p=mealPlans[0],live={...p,weekdayCategories,weekdayMealOverrides,weekdayRecipeFilters},s=previewMealPlanAdvance();
  for(const e of t.mains(live,getDisplayedWeekdayMealsForPlan(live)))add(t.iso(p,e),e.meal.name);for(const e of t.mains(s.plan,s.entries))add(t.iso(s.plan,e),e.meal.name);
  const last=shiftPlanDate(cookingLocalDate(mealPlanWeekStart(p)),13);for(const x of plannedMealsFor(p.id))if(x.date>last)add(x.date,plannedMealName(x));for(const d in out)out[d]=[...new Set(out[d])].sort();return Object.fromEntries(Object.entries(out).sort())},
 seed:(own)=>{localStorage.removeItem('mealRotationPlannedMealsV1');const p=mealPlans[0];startWeekday='Monday';localStorage.setItem('mealRotationStartWeekdayV1','Monday');p.mealPlanWeekStartV1='2026-12-21';delete p.pendingNextWeekV1;delete p.pinnedMealsV1;
  const m=meals.filter(x=>x.cat!=='Sides'&&!x.leftoversCard&&!x.deletedRecipe);
  if(own){if(appPlansMeals())setAppPlansMeals(false);p0=mealPlans[0];p0.occasionalMeals=Object.fromEntries(weekdays.map((d,i)=>[d,String(m[i%m.length].id)]));if(p0.weekSchedule)p0.weekSchedule.slots={};p0.rotationCalendar={version:2,weekStart:'2026-12-21',occurrences:{},assignedOn:{},assignedAt:{},slots:{}}}
  saveActiveMealPlan();persist();clearAllocationMemo();
  if(own)weekdays.forEach((d,i)=>savePendingSelection({planId:mealPlans[0].id,day:d,category:null,occasional:true,mealId:String(m[(i+3)%m.length].id)}));
  saveActiveMealPlan();persist();clearAllocationMemo();history.length=0;renderList()},
 start:()=>cookingLocalDate(mealPlanWeekStart(mealPlans[0])),
 old:day=>{/* what every version before v1044 did */const was=new Map(mealPlans.map(p=>[p.id,mealPlanWeekStart(p)]));startWeekday=day;localStorage.setItem('mealRotationStartWeekdayV1',day);realignPlanWeeks(was);persist()}}}'''


def sample(b, base_url):  # the test app starts from the sample week made in the regular one
    c = b.new_context(service_workers='block', timezone_id='America/Boise'); p = c.new_page(); p.clock.install(time=datetime(2026, 12, 26, 19, tzinfo=timezone.utc))
    p.goto(base_url + 'index.html'); p.wait_for_timeout(900); p.evaluate('quickStartSampleWeek()'); p.wait_for_timeout(1000); out = p.evaluate('captureBackupStorage()'); c.close(); return out


def run(b, base_url, name):
    test = name != 'index.html'; errors = []; store = 'testStorage' if test else 'localStorage'
    c = b.new_context(viewport={'width': 360, 'height': 740}, service_workers='block', timezone_id='America/Boise')
    p = c.new_page(); p.set_default_timeout(6000); p.on('pageerror', lambda e: errors.append(str(e)))
    noon = lambda d: datetime(2026, 12, 1, 19, tzinfo=timezone.utc) + timedelta(days=d - 1)
    p.clock.install(time=noon(26))
    c.add_init_script("localStorage.setItem('mealRotationBackupNudgeV1','{\"first\":\"2026-12-01\",\"shown\":\"2099-01-01\"}')")
    if test: c.add_init_script("for(const [k,v] of Object.entries(%s))if(localStorage.getItem('mealRotationTestSandboxV1:'+k)===null)localStorage.setItem('mealRotationTestSandboxV1:'+k,v)" % json.dumps(sample(b, base_url)))
    p.goto(base_url + name); p.wait_for_timeout(900)
    ev = (lambda code, arg=None: p.evaluate('([s,a])=>inApp(s,a)', [code, arg])) if test else p.evaluate
    if not test: ev('quickStartSampleWeek()'); p.wait_for_timeout(1000)
    if p.get_by_text('Not now', exact=True).count(): p.get_by_text('Not now', exact=True).first.click()
    helpers = HELP.replace('localStorage', store).replace('p0=mealPlans[0]', 'const p0=mealPlans[0]')
    ev(helpers); dates = lambda: ev('t.dates()'); coming = lambda d, x: {k: v for k, v in x.items() if k >= d}

    # every start day from every day of the week: what is planned from today on stays on its date
    for own in (False, True):
        for today in range(21, 28):
            p.clock.set_fixed_time(noon(today)); iso = f'2026-12-{today}'
            for day in DAYS[1:]:
                ev('own=>t.seed(own)', own); before = dates(); assert len(before) == 14, (own, iso, day, before, ev('[mealPlans[0].pendingNextWeekV1,mealPlans[0].mealPlanWeekStartV1,startWeekday,appPlansMeals(),t.start()]'))
                if not own:  # app-planned: what was chosen by hand, and this week's meals, keep their dates
                    pick = ev("()=>{const m=meals.find(m=>m.name==='Lemon pea pasta'),s=previewMealPlanAdvance(),out=[];for(const d of ['Monday','Thursday','Sunday']){const e=t.mains(s.plan,s.entries).find(e=>e.day===d);savePendingSelection({planId:mealPlans[0].id,day:d,category:e.cat,mealId:String(m.id)});out.push(cookingLocalDate(cookingDateInWeek(d,mealPlanWeekStart(s.plan))))}saveActiveMealPlan();persist();return out}"); before = dates()
                ev('d=>changeStartWeekday(d)', day); after = dates(); start = ev('t.start()')
                assert datetime.fromisoformat(start).strftime('%A') == day and (datetime.fromisoformat(iso) - datetime.fromisoformat(start)).days in range(0, 10), (iso, day, start)
                keep = before if own else {k: v for k, v in before.items() if k in pick or k <= '2026-12-27'}
                bad = {k: (v, after.get(k)) for k, v in coming(iso, keep).items() if not set(v) <= set(after.get(k, []))}
                assert not bad, (own, iso, day, start, bad)
                ev("()=>document.getElementById('undo').onclick()"); assert dates() == before and ev('startWeekday') == 'Monday' and ev('t.start()') == '2026-12-21', (own, iso, day, dates(), before)
                if today in (22, 26): ev("()=>document.getElementById('redo').onclick()"); assert dates() == after, (own, iso, day, 'redo', dates(), after); ev("()=>document.getElementById('undo').onclick()")
    print(name, 'every start day ok', flush=True)

    # through Settings on Saturday Dec 26, Monday -> Sunday: keeping, cancelling, reloading, going back, a backup
    p.clock.set_fixed_time(noon(26)); ev('own=>t.seed(own)', True)
    ev("()=>{const p=mealPlans[0],e=getDisplayedWeekdayMealsForPlan(p).find(e=>e.day==='Sunday');const x=cookingContext(p.id,e.day,e.cat,e.meal);occurrenceScales.occurrences[scaleOccurrenceKey(x)]={context:x,multiplier:2};p.servingSidesV1={...p.servingSidesV1,[servingParentKey(p,e)]:[{id:'s1',type:'simple',name:'Test slaw',ingredients:[],always:false}]};saveActiveMealPlan();persist()}")
    before = dates()

    def settings(day, button):
        p.locator('#settings').click(); p.wait_for_timeout(200); d = p.locator('details[data-settings-group=weekdays]')
        if not d.evaluate('e=>e.open'): d.locator('summary').click()
        p.locator(f'#topSettingsPanel input[name=firstWeekday][value={day}]').click(); p.wait_for_timeout(300)
        assert p.locator(f'#topSettingsPanel input[value={day}]').is_checked(); p.get_by_label(button, exact=True).first.click(); p.wait_for_timeout(400)
    settings('Sunday', 'Cancel settings'); assert dates() == before and ev('startWeekday') == 'Monday', dates()
    settings('Sunday', 'Save settings'); after = dates(); assert coming('2026-12-26', after) == coming('2026-12-26', before), (before, after)
    side = ev("()=>{const s=previewMealPlanAdvance(),e=t.mains(s.plan,s.entries).find(e=>e.day==='Sunday');return [servingSides(s.plan,e,s.entries).map(x=>x.name),projectedOccurrenceMultiplier(s.plan,e)]}"); assert side == [['Test slaw'], 2], side
    p.get_by_text('Next week', exact=True).first.click(); p.wait_for_timeout(300)
    assert p.locator('#list .plan-meal-card').count() == 7 and p.locator('#list').inner_text().count('Choose a meal') == 0; p.screenshot(path='/tmp/v1044-' + name + '.png')
    ev('()=>validateBackupStorage(captureBackupStorage())'); p.reload(); p.wait_for_timeout(1000); ev(helpers); assert dates() == after, dates()
    settings('Monday', 'Save settings'); assert coming('2026-12-26', dates()) == coming('2026-12-26', before), dates()

    # a typed dinner in each week, a pinned day, a day left empty next week
    ev('own=>t.seed(own)', True)
    ev("()=>{const p=mealPlans[0];delete p.occasionalMeals.Sunday;saveActiveMealPlan();saveOneTimeMeal('Sunday','@day','Pizza from the shop',['1 pizza']);const l=plannedMealsFor();putPlannedMeal(l,'2026-12-28',{custom:true,name:'Soup at Grandma\\'s'});writePlannedMeals(p.id,l);mealPlans[0].pendingNextWeekV1.emptyDaysV1=['Friday'];mealPlans[0].pinnedMealsV1={'Saturday::@day':mealPlans[0].occasionalMeals.Saturday};saveActiveMealPlan();persist();clearAllocationMemo()}")
    before = dates(); assert before['2026-12-27'] == ['Pizza from the shop'] and before['2026-12-28'] == ["Soup at Grandma's"], before
    ev("()=>changeStartWeekday('Sunday')"); after = dates(); assert coming('2026-12-26', after) == coming('2026-12-26', before) and ev("mealPlans[0].pendingNextWeekV1.emptyDaysV1") == ['Friday'], (before, after)

    # Sunday -> Monday midweek: next Sunday's meal comes into this week, Undo brings the old week back
    p.clock.set_fixed_time(noon(26)); ev('own=>t.seed(own)', True); ev("()=>changeStartWeekday('Sunday')"); p.clock.set_fixed_time(noon(23)); before = dates()
    ev("()=>changeStartWeekday('Monday')"); assert ev('t.start()') == '2026-12-21' and coming('2026-12-23', dates()) == coming('2026-12-23', before), (before, dates())

    # Start next week afterwards: the chosen meals arrive on their dates
    p.clock.set_fixed_time(noon(26)); ev('own=>t.seed(own)', True); before = dates(); ev("()=>changeStartWeekday('Sunday')"); p.clock.set_fixed_time(noon(27)); ev("()=>{advanceMealPlanWeek();persist();applyPlannedMeals()}")
    assert ev('t.start()') == '2026-12-27' and coming('2026-12-27', dates()) == coming('2026-12-27', before), (before, dates())

    # hidden by an earlier version: they come back by themselves at opening, once
    for saved in (True, False):
        for later in (26, 27):
            for back in (False, True):
                p.clock.set_fixed_time(noon(26)); ev('own=>t.seed(own)', True); before = dates()
                if not saved: ev("()=>{delete mealPlans[0].mealPlanWeekStartV1;saveActiveMealPlan();persist()}")
                ev("()=>t.old('Sunday')"); assert not any('2027-01-01' in k and v == before['2027-01-01'] for k, v in dates().items())
                if back: ev("()=>t.old('Monday')")
                p.clock.set_fixed_time(noon(later)); p.reload(); p.wait_for_timeout(700); ev(helpers); got = dates(); iso = f'2026-12-{later}'
                assert coming(iso, got) == coming(iso, before), (saved, later, back, before, got)
                toast = p.locator('#aiToast', has_text='Your meals for next week are back.').count(); assert toast == (0 if saved and back else 1), (saved, back, toast)
                if later == 26: p.reload(); p.wait_for_timeout(600); ev(helpers); assert dates() == got and not p.locator('#aiToast', has_text='are back').count()

    # the day changed twice in the earlier version: without planning again every date comes back; planned again in between, the new choices do
    names = lambda: ev("()=>{clearAllocationMemo();const p=mealPlans[0],s=previewMealPlanAdvance(),by=(q,l)=>Object.fromEntries(t.mains(q,l).map(e=>[e.day,e.meal.name]));return [by(p,getDisplayedWeekdayMealsForPlan(p)),by(s.plan,s.entries),t.start()]}")
    for saved in (True, False):
        for second in ('Monday', 'Tuesday', 'Wednesday', 'Saturday'):
            for again in (False, True):
                p.clock.set_fixed_time(noon(26)); ev('own=>t.seed(own)', True); before = dates()
                if not saved: ev("()=>{delete mealPlans[0].mealPlanWeekStartV1;saveActiveMealPlan();persist()}")
                ev("()=>t.old('Sunday')")
                if again: ev("()=>{const m=meals.filter(x=>x.cat!=='Sides'&&!x.leftoversCard&&!x.deletedRecipe);weekdays.forEach((d,i)=>{clearAllocationMemo();savePendingSelection({planId:mealPlans[0].id,day:d,category:null,occasional:true,mealId:String(m[(i+5)%m.length].id)})});saveActiveMealPlan();persist()}")
                this, chosen, _ = names(); ev('d=>t.old(d)', second); p.reload(); p.wait_for_timeout(600); ev(helpers); w, n, start = names(); why = (saved, second, again, start, w, n, chosen, dates())
                if again: assert n == chosen and w == this and start <= '2026-12-26', why
                else: assert coming('2026-12-26', dates()) == coming('2026-12-26', before), why
                p.reload(); p.wait_for_timeout(500); ev(helpers); assert names() == [w, n, start], why
    assert not errors, errors; c.close(); print('PASS', name, flush=True)


if __name__ == '__main__':
    server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(ROOT))); threading.Thread(target=server.serve_forever, daemon=True).start()
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for name in sys.argv[1:] or ['index.html', 'meal-rotation-test.html']: run(b, f'http://127.0.0.1:{server.server_port}/', name)
        b.close()
