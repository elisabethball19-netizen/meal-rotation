"""D19 shared calendar (her answers 2026-12-20 4:32-4:39 PM): Meal Rotation reads Task Planner's read-only hand-off
'sharedHandoffV1:taskCalendar' (trips, company with guests, busy days). Both app files at 360px.

Day notes on the first card of each day this week; the Coming up window (one day from its note, or the whole week after
Start next week, each thing asked once); Leave empty for a trip (Undo); Swap with an easy meal / Easy meal for
a busy day; Scale for N more / Company meal for company (each choice closes the window, no Done: her note 2026-12-20 8:12 PM); Trip groceries and Company snacks in Settings > Master
lists (copied once from the packing list's food, add, paste, remove, Cancel); ticking them onto groceries (Undo, never twice);
nothing shows with no hand-off, a broken one, a wrong app, on Next week or on past days.
Run: python3 tests/d19_shared_calendar_browser.py  (screenshots in /tmp/d19)"""
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402

OUT = Path(os.environ.get('D19_OUT', '/tmp/d19'))
OUT.mkdir(parents=True, exist_ok=True)
sb.fixture.HOOK += r'''window.d19={
 st:()=>typeof testStorage!=='undefined'?testStorage:localStorage,
 week:()=>{follow126.seed();const p=mealPlans[0],days={Tuesday:'3',Wednesday:'4',Thursday:'5',Friday:'2',Saturday:'1'};
  meals.find(m=>m.id===2).total=25;meals.find(m=>m.id===4).total=60;meals.find(m=>m.id===5).labels=['Company'];meals.find(m=>m.id===1).labels=['easy'];
  meals.push({id:20,name:'Slow-braised short ribs with a very long name that wraps onto two lines',cat:'Potatoes',rotation:true,recipeStatus:'rotation',ingredients:['2 lb ribs'],groceryDefaultAll:true,url:'',labels:['Company'],total:240});
  p.weekdayCategories={};p.weekdayMealOverrides={};p.cycleSlotChoices={};for(const [d,id]of Object.entries(days)){p.weekdayCategories[d]=['Rice'];p.weekdayMealOverrides[d+'::Rice']=id;p.cycleSlotChoices[d+'::Rice']={mealId:id,parentId:'',substitution:false}}
  weekdayCategories=JSON.parse(JSON.stringify(p.weekdayCategories));weekdayMealOverrides=JSON.parse(JSON.stringify(p.weekdayMealOverrides));
  restoringRotationCalendars=true;const entries=getDisplayedWeekdayMealsForPlan(p),calendar=rotationCalendarForPlan(p,entries),anchor=parseCookingLocalDate(p.mealPlanWeekStartV1);calendar.weekStart=p.mealPlanWeekStartV1;for(const e of entries){const key=rotationOccurrenceKey({...e,planId:p.id}),date=cookingLocalDate(cookingDateInWeek(e.day,anchor));calendar.occurrences[key]=date;calendar.assignedOn[key]=date;calendar.assignedAt[key]='2026-11-16T12:00:00.000Z';calendar.slots[rotationCalendarSlot(e)]=date}p.rotationCalendar=calendar;restoringRotationCalendars=false;
  saveActiveMealPlan(false);persist();follow126.home()},
 hand:(over={})=>{d19.st().setItem('sharedHandoffV1:taskCalendar',JSON.stringify({app:'task-planner',version:1,writtenAt:'2026-11-16T19:00:00.000Z',today:'2026-11-16',from:'2026-11-09',to:'2027-01-18',household:5,packingFood:['Pretzels','Beef jerky','Pretzels'],
  days:{'2026-11-17':{busy:['Piano lessons']},'2026-11-18':{trip:{id:'t1@2026-11-18',name:'Lake Tahoe',start:'2026-11-18',end:'2026-11-19'}},'2026-11-19':{trip:{id:'t1@2026-11-18',name:'Lake Tahoe',start:'2026-11-18',end:'2026-11-19'}},
   '2026-11-21':{company:{id:'c1@2026-11-21',name:'Grandma',start:'2026-11-21',end:'2026-11-21',guests:3}},'2026-11-15':{busy:['Past']}},...over}));follow126.home()},
 notes:()=>[...document.querySelectorAll('.calendar-day-note')].map(n=>n.dataset.calendarDate+' '+n.textContent),
 mealOn:day=>calendarDayEntries(mealPlans[0],day).map(e=>e.meal.id).join(','),
 manual:()=>manualGroceryItems().map(i=>i.text),
 store:()=>eventGroceryStore(),
 x:src=>eval(src)
};'''


# Empty trip days in a row are folded into one line; the lines with .away-fold-head open it first
def run(browser, name):
    c, p, errors, prefix = sb.open_page(browser, name)
    ev0 = p.evaluate
    ev = lambda code: ev0('d19.x(%s)' % json.dumps(code))
    ev('d19.week()'); p.wait_for_timeout(300)
    short = name.split('.')[0]
    top = lambda: p.locator('[role=dialog]').last
    # nothing without a hand-off, or with a broken one / another app's
    assert ev('d19.notes()') == [], 'no notes without a hand-off'
    for bad in ['"nope"', '{"app":"x","version":1,"days":{}}', '{"app":"task-planner","version":2,"days":{}}']:
        ev(f"d19.st().setItem('sharedHandoffV1:taskCalendar',{json.dumps(bad)});follow126.home()")
        assert ev('d19.notes()') == [], ('nothing from a bad hand-off', bad)
    if name == 'meal-rotation-test.html':
        ev("window.localStorage.setItem('sharedHandoffV1:taskCalendar',JSON.stringify({app:'task-planner',version:1,days:{'2026-11-17':{busy:['Real']}}}));follow126.home()")
        assert ev('d19.notes()') == [], 'the test app never reads the real app\'s hand-off'
        ev("window.localStorage.removeItem('sharedHandoffV1:taskCalendar')")
    ev('d19.hand()'); p.wait_for_timeout(200)
    notes = ev('d19.notes()')
    assert notes == ['2026-11-17 Busy · Piano lessons', '2026-11-18 Away · Lake Tahoe', '2026-11-19 Away · Lake Tahoe', '2026-11-21 Company · Grandma · 3 guests'], notes
    look = ev('''(()=>{const n=document.querySelector('.calendar-day-note');return getComputedStyle(n).fontSize})()''')
    assert look == '12px', ('the note is the size of Last cooked (12px)', look)
    p.screenshot(path=str(OUT / f'{short}-1-notes.png'), full_page=True)
    assert ev("document.querySelectorAll('.trip-empty-card').length") == 0, 'a trip day with a meal keeps its normal card'
    # Next week shows its own notes (her ask 8:14 PM)
    ev('''d19.hand({days:{...JSON.parse(d19.st().getItem('sharedHandoffV1:taskCalendar')).days,'2026-11-26':{company:{id:'c9@2026-11-26',name:'The cousins',start:'2026-11-26',end:'2026-11-26',guests:2}},'2026-11-27':{trip:{id:'t9@2026-11-27',name:'Camping',start:'2026-11-27',end:'2026-11-28'}},'2026-11-28':{trip:{id:'t9@2026-11-27',name:'Camping',start:'2026-11-27',end:'2026-11-28'}}}})''')
    ev('follow126.home(1)'); p.wait_for_timeout(200)
    nn = ev('d19.notes()')
    assert '2026-11-26 Company · The cousins · 2 guests' in nn and '2026-11-28 Away · Camping' in nn, nn
    p.screenshot(path=str(OUT / f'{short}-1b-next-week.png'), full_page=True)
    ev("()=>document.querySelectorAll('.away-fold-head[aria-expanded=false]').forEach(b=>b.click())"); p.locator('.calendar-day-note[data-calendar-date="2026-11-26"]').click(); p.wait_for_timeout(300)
    assert top().locator('h3').first.inner_text() == 'You have two guests coming on Thursday (The cousins)'
    nl = top().locator('.calendar-question-links button').all_inner_texts()
    assert nl == ['Scale for 2 more', 'Company meal'], nl
    top().get_by_role('button', name='Scale for 2 more').click(); p.wait_for_timeout(500)
    sc = p.locator('.recipe-scale-window')
    assert sc.locator('input[type=number]').input_value() == '1.5', sc.locator('input[type=number]').input_value()
    sc.get_by_role('button', name='Apply recipe scale').click(); p.wait_for_timeout(600)
    nm = ev("(()=>{const s=previewMealPlanAdvance(null,null,'original'),e=calendarDayEntries(s.plan,'Thursday',s.entries)[0];return e?planEntryMultiplier(s.plan,e,true):null})()")
    assert nm == 1.5, ('next week Thursday scaled', nm)
    p.locator('#undo').dispatch_event('click'); p.wait_for_timeout(400)
    # Her ask 9:04 PM: Next week's trip days can be left empty too (saved with next week's plan; Start next week applies it)
    nxt = "(()=>{const s=previewMealPlanAdvance(null,null,mealPlans[0].id);return ['Friday','Saturday'].map(d=>calendarDayEntries(s.plan,d,s.entries).map(e=>e.meal.id).join(',')).join('|')})()"
    before_next = ev(nxt)
    assert '' not in before_next.split('|'), ('next week Fri and Sat have meals', before_next)
    ev("()=>document.querySelectorAll('.away-fold-head[aria-expanded=false]').forEach(b=>b.click())"); p.locator('.calendar-day-note[data-calendar-date="2026-11-28"]').click(); p.wait_for_timeout(300)
    btns = top().locator('button.meal-full-action').all_inner_texts()
    assert btns == ['Leave Saturday empty', 'Leave the whole trip empty', 'Plan meals for this trip'], btns
    top().get_by_role('button', name='Leave the whole trip empty').click(); p.wait_for_timeout(600)
    assert p.locator('.compact-meal-dialog').count() == 0
    assert ev(nxt) == '|', ('next week Fri and Sat empty', ev(nxt))
    assert ev("mealPlans[0].pendingNextWeekV1.emptyDaysV1") == ['Friday', 'Saturday']
    assert ev("d19.mealOn('Friday')") == '2', 'this week untouched'
    ev("()=>document.querySelectorAll('.away-fold-head[aria-expanded=false]').forEach(b=>b.click())"); p.locator('.calendar-day-note[data-calendar-date="2026-11-28"]').click(); p.wait_for_timeout(300)
    btns = top().locator('button.meal-full-action').all_inner_texts()
    assert btns == ['Restore Saturday’s meal', 'Restore the whole trip’s meals', 'Plan meals for this trip'], btns
    p.screenshot(path=str(OUT / f'{short}-1c-next-week-restore.png'))
    top().get_by_role('button', name='Restore Saturday’s meal').click(); p.wait_for_timeout(600)
    assert ev(nxt).split('|')[0] == '' and ev(nxt).split('|')[1] == before_next.split('|')[1], ('Saturday back only', ev(nxt))
    p.locator('#undo').dispatch_event('click'); p.wait_for_timeout(400)
    assert ev(nxt) == '|', 'Undo empties Saturday again'
    ev("()=>document.querySelectorAll('.away-fold-head[aria-expanded=false]').forEach(b=>b.click())"); p.locator('.calendar-day-note[data-calendar-date="2026-11-27"]').click(); p.wait_for_timeout(300)
    top().get_by_role('button', name='Restore the whole trip’s meals').click(); p.wait_for_timeout(600)
    assert ev(nxt) == before_next and ev("mealPlans[0].pendingNextWeekV1") is None, ('both back, nothing left pending', ev(nxt))
    p.locator('#undo').dispatch_event('click'); p.wait_for_timeout(400); p.locator('#undo').dispatch_event('click'); p.wait_for_timeout(400)
    assert ev(nxt) == before_next and ev("mealPlans[0].pendingNextWeekV1") is None, 'Undo back to the start'
    # Picking a meal for a day left empty ahead fills it (the empty day is dropped)
    ev("setNextWeekEmptyDays(mealPlans[0].id,['Friday','Saturday'],true)"); p.wait_for_timeout(300)
    ev("(()=>{const s=previewMealPlanAdvance(null,null,mealPlans[0].id);savePendingSelection({planId:mealPlans[0].id,day:'Friday',category:'Rice',mealId:'1',week:1})})()")
    assert ev("mealPlans[0].pendingNextWeekV1.emptyDaysV1") == ['Saturday'], ev("mealPlans[0].pendingNextWeekV1")
    p.locator('#undo').dispatch_event('click'); p.wait_for_timeout(400)
    assert ev("mealPlans[0].pendingNextWeekV1") is None and ev(nxt) == before_next, 'Undo clears it again'
    ev('d19.hand()'); ev('follow126.home()'); p.wait_for_timeout(150)
    # Trip: leave the day empty, the window comes back, Undo brings the meal back
    ev("()=>document.querySelectorAll('.away-fold-head[aria-expanded=false]').forEach(b=>b.click())"); p.locator('.calendar-day-note[data-calendar-date="2026-11-18"]').click(); p.wait_for_timeout(300)
    assert top().get_attribute('aria-label') == 'Coming up this week'
    assert top().locator('h3').first.inner_text() == 'You’re away on Wednesday (Lake Tahoe)'
    p.screenshot(path=str(OUT / f'{short}-2-trip.png'))
    assert top().get_by_role('button', name='Leave the whole trip empty').count() == 1, 'a second choice for the whole trip (her ask 8:14 PM)'
    top().get_by_role('button', name='Leave the whole trip empty').click(); p.wait_for_timeout(600)
    assert ev("d19.mealOn('Wednesday')") == '' and ev("d19.mealOn('Thursday')") == '', 'both trip days are empty'
    # Her note 2026-12-26 10:19 PM: an empty trip day is one line (suitcase, 'Away · Lake Tahoe', the arrow), no group name or dash
    p.keyboard.press('Escape'); p.wait_for_timeout(200)
    ev("()=>document.querySelectorAll('.away-fold-head[aria-expanded=false]').forEach(b=>b.click())"); one = ev("""(()=>{const c=document.querySelector('.plan-meal-card[data-date="2026-11-18"]'),r=c.getBoundingClientRect(),vis=e=>!!e&&getComputedStyle(e).display!=='none';
      return {cls:c.classList.contains('trip-empty-card'),group:vis(c.querySelector('.plan-card-group')),dash:vis(c.querySelector('.plan-card-recipe>.mealname')),inRow:!!c.querySelector('.plan-card-recipe>.calendar-day-note'),arrow:!!c.querySelector('.plan-card-recipe>.meal-actions-toggle'),h:Math.round(r.height),
        other:Math.round(document.querySelector('.plan-meal-card.empty-plan-card:not(.trip-empty-card)')?.getBoundingClientRect().height||0)}})()""")
    assert one['cls'] and not one['group'] and not one['dash'] and one['inRow'] and one['arrow'] and one['h'] <= max(one['other'], 71), one
    p.screenshot(path=str(OUT / f'{short}-2a-empty-trip-days.png'), full_page=True)
    # Her note 2026-12-26 10:43 PM: past empty trip days keep the trip line, short like the other past days
    p.clock.set_fixed_time(datetime(2026, 11, 20, 20, tzinfo=timezone.utc)); ev('follow126.home()'); p.wait_for_timeout(300)
    ev("()=>document.querySelectorAll('.away-fold-head[aria-expanded=false]').forEach(b=>b.click())"); past = ev("""(()=>{const c=document.querySelector('.plan-meal-card[data-date="2026-11-18"]'),n=c.querySelector('.calendar-day-note'),o=document.querySelector('.plan-meal-card.past-day-collapsed[data-date="2026-11-17"]');
      return {past:c.classList.contains('past-day-collapsed'),trip:c.classList.contains('trip-empty-card'),note:!!n&&getComputedStyle(n).display!=='none'&&n.textContent,h:Math.round(c.getBoundingClientRect().height),other:Math.round(o?.getBoundingClientRect().height||0),
        busyPast:!!o?.querySelector('.calendar-day-note')}})()""")
    assert past['past'] and past['trip'] and past['note'] == 'Away · Lake Tahoe' and abs(past['h'] - past['other']) <= 4 and not past['busyPast'], past
    p.screenshot(path=str(OUT / f'{short}-2c-past-trip-days.png'), full_page=True)
    p.clock.set_fixed_time(datetime(2026, 11, 16, 20, tzinfo=timezone.utc)); ev('follow126.home()'); p.wait_for_timeout(300)
    p.locator('.plan-meal-card[data-date="2026-11-18"] .meal-actions-toggle').click(); p.wait_for_timeout(300)
    assert p.locator('.plan-meal-card[data-date="2026-11-18"] .expanded-meal-actions').get_by_role('button', name='Choose meal').is_visible(), 'the arrow still opens Choose meal'
    p.locator('.plan-meal-card[data-date="2026-11-18"] .meal-actions-toggle').click(); p.wait_for_timeout(200)
    # Her ask 8:57 PM: restore a day or the whole trip, in case the trip is cancelled
    ev("()=>document.querySelectorAll('.away-fold-head[aria-expanded=false]').forEach(b=>b.click())"); p.locator('.calendar-day-note[data-calendar-date="2026-11-18"]').click(); p.wait_for_timeout(300)
    btns = top().locator('button').all_inner_texts()
    assert 'Restore Wednesday’s meal' in btns and 'Restore the whole trip’s meals' in btns and 'Leave the whole trip empty' not in btns, btns
    assert top().get_by_text('Nothing is planned that day.').count() == 0, 'no Nothing planned line when the meal can come back'
    p.screenshot(path=str(OUT / f'{short}-2b-restore.png'))
    top().get_by_role('button', name='Restore the whole trip’s meals').click(); p.wait_for_timeout(600)
    assert p.locator('.compact-meal-dialog').count() == 0, 'Restore closes the window'
    assert ev("d19.mealOn('Wednesday')") == '4' and ev("d19.mealOn('Thursday')") == '5', 'both meals back'
    p.locator('#undo').dispatch_event('click'); p.wait_for_timeout(400)
    assert ev("d19.mealOn('Wednesday')") == '' and ev("d19.mealOn('Thursday')") == '', 'one Undo empties both again'
    ev("()=>document.querySelectorAll('.away-fold-head[aria-expanded=false]').forEach(b=>b.click())"); p.locator('.calendar-day-note[data-calendar-date="2026-11-19"]').click(); p.wait_for_timeout(300)
    top().get_by_role('button', name='Restore Thursday’s meal').click(); p.wait_for_timeout(600)
    assert ev("d19.mealOn('Wednesday')") == '' and ev("d19.mealOn('Thursday')") == '5', 'just Thursday back'
    p.locator('#undo').dispatch_event('click'); p.wait_for_timeout(400)
    p.locator('#undo').dispatch_event('click'); p.wait_for_timeout(400)
    assert ev("d19.mealOn('Wednesday')") == '4' and ev("d19.mealOn('Thursday')") == '5', 'Undo back to the start'
    ev("()=>document.querySelectorAll('.away-fold-head[aria-expanded=false]').forEach(b=>b.click())"); p.locator('.calendar-day-note[data-calendar-date="2026-11-18"]').click(); p.wait_for_timeout(300)
    top().get_by_role('button', name='Leave Wednesday empty').click(); p.wait_for_timeout(600)
    assert ev("d19.mealOn('Wednesday')") == '', 'Wednesday is empty'
    assert p.locator('.compact-meal-dialog').count() == 0, 'a choice closes the window and leaves her on the week (her note 8:12 PM)'
    ev("()=>document.querySelectorAll('.away-fold-head[aria-expanded=false]').forEach(b=>b.click())"); p.locator('.calendar-day-note[data-calendar-date="2026-11-18"]').click(); p.wait_for_timeout(300)
    assert top().get_by_role('button', name='Restore Wednesday’s meal').count() == 1 and top().get_by_role('button', name='Restore the whole trip’s meals').count() == 0 and top().get_by_role('button', name='Done').count() == 0, 'reopened: Restore Wednesday (one day cleared, no whole-trip restore); no Done button (the X closes it)'
    top().locator('button[aria-label^=Close]').first.click(); p.wait_for_timeout(300)
    assert p.locator('.compact-meal-dialog').count() == 0
    p.locator('#undo').dispatch_event('click'); p.wait_for_timeout(400)
    assert ev("d19.mealOn('Wednesday')") == '4', 'Undo brings Wednesday\'s meal back'
    # Busy Tuesday (Thai Garlic Pork, no time saved): swap with the easy meal on Friday (25 min); Thursday's Easy tag is on a trip day
    ev("()=>document.querySelectorAll('.away-fold-head[aria-expanded=false]').forEach(b=>b.click())"); p.locator('.calendar-day-note[data-calendar-date="2026-11-17"]').click(); p.wait_for_timeout(300)
    links = top().locator('.calendar-question-links button').all_inner_texts()
    assert links == ['Swap with Chili-Garlic Broth Bowls (Fri)', 'Easy meal'], links
    top().get_by_role('button', name='Swap with Chili-Garlic Broth Bowls (Fri)').click(); p.wait_for_timeout(600)
    assert ev("d19.mealOn('Tuesday')") == '2' and ev("d19.mealOn('Friday')") == '3', ('swapped', ev("d19.mealOn('Tuesday')"))
    assert p.locator('.compact-meal-dialog').count() == 0, 'the swap closes the window'
    ev("()=>document.querySelectorAll('.away-fold-head[aria-expanded=false]').forEach(b=>b.click())"); p.locator('.calendar-day-note[data-calendar-date="2026-11-17"]').click(); p.wait_for_timeout(300)
    assert 'Chili-Garlic Broth Bowls is already an easy one.' in top().inner_text(), 'after the swap Tuesday is already easy'
    top().locator('button[aria-label^=Close]').first.click(); p.wait_for_timeout(300)
    p.locator('#undo').dispatch_event('click'); p.wait_for_timeout(400)
    assert ev("d19.mealOn('Tuesday')") == '3'
    # Easy meal opens the meal picker with Easy meals first (tagged Easy before quick ones)
    ev("()=>document.querySelectorAll('.away-fold-head[aria-expanded=false]').forEach(b=>b.click())"); p.locator('.calendar-day-note[data-calendar-date="2026-11-17"]').click(); p.wait_for_timeout(300)
    top().get_by_role('button', name='Easy meal').click(); p.wait_for_timeout(500)
    picker = p.locator('.weekday-meal-picker')
    assert picker.count() == 1
    first = picker.locator('.calendar-suggest-card')
    assert first.locator('.master-category-title strong').inner_text() == 'Easy meals'
    easy = [t.strip() for t in first.locator('.master-category-meals > *').all_inner_texts()]
    assert easy[0].startswith('Chicken Curry') and easy[1].startswith('Chili-Garlic') and len(easy) == 2, easy
    p.screenshot(path=str(OUT / f'{short}-3-easy-picker.png'))
    p.go_back(); p.wait_for_timeout(600)
    assert picker.count() == 0, 'Back closes the picker'
    # Company Saturday: Scale for 3 more starts at 1.5 (5 at home + 3 = 1.6, nearest quarter); Apply sets this week's scale
    if top().count() and top().get_attribute('aria-label') == 'Coming up this week':
        top().locator('button[aria-label^=Close]').first.click(); p.wait_for_timeout(300)
    ev("()=>document.querySelectorAll('.away-fold-head[aria-expanded=false]').forEach(b=>b.click())"); p.locator('.calendar-day-note[data-calendar-date="2026-11-21"]').click(); p.wait_for_timeout(300)
    assert top().locator('h3').first.inner_text() == 'You have three guests coming on Saturday (Grandma)'
    ev("d19.hand({days:{'2026-11-21':{company:{id:'c1@2026-11-21',name:'Grandma',start:'2026-11-21',end:'2026-11-21',guests:3},busy:['Soccer','Piano']},'2026-11-17':{dayKind:'busy'}}})")
    assert ev("calendarDaySentence('Saturday',taskCalendarDay('2026-11-21'))") == 'You have three guests coming on Saturday (Grandma), and it’s a busy day' and ev("calendarDaySentence('Tuesday',taskCalendarDay('2026-11-17'))") == 'Tuesday is a busy day'
    ev('d19.hand()')
    links = top().locator('.calendar-question-links button').all_inner_texts()
    assert links == ['Scale for 3 more', 'Company meal'], links
    p.screenshot(path=str(OUT / f'{short}-4-company.png'))
    top().get_by_role('button', name='Scale for 3 more').click(); p.wait_for_timeout(500)
    scale = p.locator('.recipe-scale-window')
    assert scale.count() == 1 and scale.locator('strong').first.inner_text() == 'Scale for 3 guests'
    assert scale.locator('input[type=number]').input_value() == '1.5'
    assert scale.locator('.recipe-scale-option[aria-pressed=true]').inner_text() == '1½×'
    scale.get_by_role('button', name='Apply recipe scale').click(); p.wait_for_timeout(600)
    mult = ev("(()=>{const e=calendarDayEntries(mealPlans[0],'Saturday')[0];return planEntryMultiplier(mealPlans[0],e,false)})()")
    assert mult == 1.5, mult
    assert p.locator('.compact-meal-dialog').count() == 0, 'after Scale she is back on the week, the window closed'
    ev("()=>document.querySelectorAll('.away-fold-head[aria-expanded=false]').forEach(b=>b.click())"); p.locator('.calendar-day-note[data-calendar-date="2026-11-21"]').click(); p.wait_for_timeout(300)
    top().get_by_role('button', name='Company meal').click(); p.wait_for_timeout(500)
    comp = [t.strip() for t in picker.locator('.calendar-suggest-card .master-category-meals > *').all_inner_texts()]
    assert len(comp) == 2 and any(t.startswith('Crying Tiger') for t in comp) and any(t.startswith('Slow-braised') for t in comp), comp
    p.screenshot(path=str(OUT / f'{short}-5-company-picker.png'))
    picker.locator('.calendar-suggest-card .master-category-meals > *', has_text='Slow-braised').first.click(); p.wait_for_timeout(200)
    picker.locator('button[aria-label=Save]').click(); p.wait_for_timeout(700)
    assert ev("d19.mealOn('Saturday')") == '20', ('company meal picked', ev("d19.mealOn('Saturday')"))
    assert p.locator('.compact-meal-dialog').count() == 0, 'back on the week after the picker'
    if top().count() and top().get_attribute('aria-label') == 'Coming up this week':
        top().locator('button[aria-label^=Close]').first.click(); p.wait_for_timeout(300)
    p.locator('#undo').dispatch_event('click'); p.wait_for_timeout(400)
    assert ev("d19.mealOn('Saturday')") == '1', ('Undo puts the old meal back', ev("d19.mealOn('Saturday')"), ev('document.querySelectorAll("[role=dialog]").length'), ev('history.length'))
    # Trip groceries in Settings > Groceries: copied once from the packing list's food
    p.click('#settings'); p.wait_for_timeout(400)
    p.locator('[data-settings-group=groceries] > summary').click(); p.wait_for_timeout(200)
    rows = [t.strip() for t in p.locator('.settings-master-list-row').all_inner_texts()]
    assert rows == ['Master grocery list', 'Trip groceries', 'Company snacks'], rows
    p.locator('[data-event-groceries=trip]').click(); p.wait_for_timeout(400)
    dlg = pick = p.locator('.event-grocery-window')
    rows_of = lambda: [' '.join(t.split()) for t in dlg.locator('.grocery-include-row').all_inner_texts()]
    prompt = p.locator('[role=dialog][aria-label="Edit ingredient"]')
    assert rows_of() == ['Pretzels', 'Beef jerky'] and dlg.locator('input[role=switch]').count() == 0, 'v915: the list as rows, no switches in Settings'
    dlg.locator('input').fill('Trail mix'); dlg.locator('input').press('Enter')
    dlg.locator('input').evaluate('f=>{const dt=new DataTransfer();dt.setData("text/plain","- Apples\\n- Pretzels\\nGranola bars");f.dispatchEvent(new ClipboardEvent("paste",{clipboardData:dt,bubbles:true,cancelable:true}))}')
    dlg.get_by_role('button', name='Change Granola bars').click(); p.wait_for_timeout(200)
    prompt.locator('input').fill('Granola bars with a very long name that should wrap or scroll nicely in the box'); prompt.get_by_role('button', name='Save ingredient').click(); p.wait_for_timeout(200)
    dlg.get_by_role('button', name='Change Beef jerky').click(); p.wait_for_timeout(200)
    prompt.get_by_role('button', name='Delete ingredient').click(); p.wait_for_timeout(200)
    p.screenshot(path=str(OUT / f'{short}-6-trip-list.png'))
    before_manual = ev('d19.manual()')
    dlg.locator('button[aria-label=Save]').click(); p.wait_for_timeout(300)
    got = [i['name'] for i in ev('d19.store().lists.trip.items')]
    assert got == ['Pretzels', 'Trail mix', 'Apples', 'Granola bars with a very long name that should wrap or scroll nicely in the box'], got
    assert ev('d19.manual()') == before_manual, 'editing the list in Settings puts nothing on the groceries'
    assert ev('d19.st().getItem("mealRotationEventGroceriesV1")') is not None and ev('settingsOpen=!document.getElementById("settingsPanel").classList.contains("hidden")'), 'saved, Settings stays open'
    # Emptying it never copies the packing food again; Cancel keeps it as it was
    p.locator('[data-event-groceries=trip]').click(); p.wait_for_timeout(300)
    dlg.get_by_role('button', name='Change Pretzels').click(); p.wait_for_timeout(200)
    prompt.get_by_role('button', name='Delete ingredient').click(); p.wait_for_timeout(200)
    dlg.locator('button[aria-label=Cancel]').click(); p.wait_for_timeout(300)
    assert len(ev('d19.store().lists.trip.items')) == 4, 'Cancel changes nothing'
    p.locator('[data-event-groceries=company]').click(); p.wait_for_timeout(300)
    assert rows_of() == [], 'Company snacks starts empty'
    dlg.locator('input').fill('Crackers'); dlg.locator('button[aria-label=Save]').click(); p.wait_for_timeout(300)
    assert [i['name'] for i in ev('d19.store().lists.company.items')] == ['Crackers'], 'the check adds a typed item'
    p.go_back(); p.wait_for_timeout(400)
    if not ev('document.getElementById("settingsPanel").classList.contains("hidden")'):
        p.locator('#settingsPanel .settings-footer button, #settingsPanel button[aria-label*="Cancel"], #settingsPanel button[aria-label*="Close"]').last.click(); p.wait_for_timeout(400)
    # The whole-week window: groceries first; ticking onto this week's groceries, never twice, with Undo
    ev('saveManualGroceryItems([{id:"m1",text:"Milk",checked:false}]);follow126.home()')
    ev('openCalendarQuestions(null)'); p.wait_for_timeout(300)
    assert top().locator('.calendar-question-groceries button').all_inner_texts() == ['Trip groceries', 'Company snacks']
    days = top().locator('.calendar-question-day').all_inner_texts()
    assert days == ['Tuesday is busy with Piano lessons', 'You’re away on Wednesday (Lake Tahoe)', 'You’re away on Thursday (Lake Tahoe)', 'You have three guests coming on Saturday (Grandma)'], days
    assert top().get_by_text('The meals come back after you’re back.').count() == 1 and top().get_by_role('button', name='Leave the whole trip empty').count() == 1, 'the trip hint and the whole-trip choice show once'
    p.screenshot(path=str(OUT / f'{short}-7-week.png'), full_page=False)
    top().get_by_role('button', name='Trip groceries').click(); p.wait_for_timeout(400)
    sw = lambda name: pick.locator('.grocery-include-row', has_text=name).locator('input')
    flip = lambda name: pick.locator('.grocery-include-row', has_text=name).locator('.preference-switch-control, input').first.click()
    # S248: the window's check saves the list only; the card's check puts it on the shopping list
    put_ = lambda: (ev('eventNotices(false).forEach(addEventFood)'), p.wait_for_timeout(300))
    toast = lambda: p.locator('.serving-undo-toast').inner_text()
    flip('Trail mix'); flip('Apples')
    assert sw('Trail mix').is_checked() and sw('Apples').is_checked()
    p.screenshot(path=str(OUT / f'{short}-8-pick.png'))
    pick.locator('button[aria-label=Save]').click(); p.wait_for_timeout(400)
    assert ev('d19.manual()') == ['Milk'], 'the shopping list is untouched'
    p.screenshot(path=str(OUT / f'{short}-8b-toast.png'))
    assert 'List saved, 2 items added to your Lake Tahoe packing list. Add it from your Shopping List.' in toast(), toast()
    put_(); assert ev('d19.manual()') == ['Milk', 'Trail mix', 'Apples'] and '2 items added to groceries' in toast(), ev('d19.manual()')
    p.locator('.serving-undo-toast .toast-undo').click(); p.wait_for_timeout(300)
    assert ev('d19.manual()') == ['Milk'] and len(ev('eventNotices(false)')) == 1, 'Undo takes them off and the card waits again'
    p.locator('#undo').dispatch_event('click'); p.wait_for_timeout(300); assert ev('eventNotices(false)') == [] and not any(a['tripId'] for a in ev('tripFoodAdds()')), 'and the next Undo the saved list'
    ev('saveManualGroceryItems([...manualGroceryItems(),{id:"m2",text:"trail mix",checked:true}])')
    if top().count() and top().get_attribute('aria-label') == 'Coming up this week':
        top().locator('button[aria-label^=Close]').first.click(); p.wait_for_timeout(300)
    # v915: already on the groceries = switched on; switching it off takes it off again, with Undo; no change = no toast, no Undo step
    ev('openEventGroceries("trip")'); p.wait_for_timeout(300)
    assert sw('Trail mix').is_checked() and not sw('Apples').is_checked()
    depth = ev('history.length'); p.evaluate("document.querySelector('.serving-undo-toast')?.remove()")
    pick.locator('button[aria-label=Save]').click(); p.wait_for_timeout(300)
    assert ev('history.length') == depth and p.locator('.serving-undo-toast').count() == 0, 'nothing changed'
    ev('openEventGroceries("trip")'); p.wait_for_timeout(300)
    flip('Trail mix'); flip('Apples'); pick.locator('button[aria-label=Save]').click(); p.wait_for_timeout(300)
    assert ev('d19.manual()') == ['Milk', 'trail mix'] and 'List saved, 1 item added to your Lake Tahoe packing list' in toast(), (ev('d19.manual()'), toast())
    ev('openEventGroceries("trip")'); p.wait_for_timeout(300); assert sw('Apples').is_checked() and not sw('Trail mix').is_checked(), 'the switches are remembered'; pick.locator('button[aria-label=Cancel]').click(); p.wait_for_timeout(300)
    put_(); assert ev('d19.manual()') == ['Milk', 'Apples'] and '1 item added to groceries, 1 taken off' in toast(), (ev('d19.manual()'), toast())
    p.locator('.serving-undo-toast .toast-undo').click(); p.wait_for_timeout(300)
    assert ev('d19.manual()') == ['Milk', 'trail mix'], 'one Undo puts both back'
    ev('d19.st().removeItem("mealRotationEventNoticesV1");d19.st().removeItem("sharedHandoffV1:tripFoodAdds")')
    # v915 (S242, her ask 2026-12-22 8:20 AM): the same window as Edit groceries. Company snacks: add, rename, delete, X, typed-but-not-added
    company = lambda: [i['name'] for i in ev('d19.store().lists.company.items')]
    ev('openEventGroceries("company")'); p.wait_for_timeout(300)
    look = lambda sel: ev("(()=>{const o=document.querySelector(%s),b=o.firstElementChild,i=b.querySelector('input[type=text]'),a=i.nextElementSibling,h=b.querySelector('h3'),c=(e,...k)=>k.map(x=>getComputedStyle(e)[x]);const acts=[...b.lastElementChild.classList.contains('tip-restore')?b.lastElementChild.previousElementSibling.children:b.lastElementChild.children];return JSON.stringify([c(b,'padding','borderRadius','width'),c(h,'fontSize','fontWeight'),c(i,'padding','borderRadius','fontSize','height'),c(a,'fontSize','borderRadius','height'),i.placeholder,a.textContent,acts.map(x=>[x.offsetWidth,x.offsetHeight,x.querySelector('svg').getBoundingClientRect().width])])})()" % json.dumps(sel))
    mine = look('.event-grocery-window')
    p.screenshot(path=str(OUT / f'{short}-15-company.png'))
    pick.locator('input[type=text]').fill('Cheese  cubes'); pick.get_by_role('button', name='Add', exact=True).click(); p.wait_for_timeout(200)
    assert rows_of() == ['Crackers', 'Cheese cubes'] and sw('Cheese cubes').is_checked() and sw('Crackers').is_checked(), 'an added item is switched on; the list starts on'
    pick.get_by_role('button', name='Change Cheese cubes').click(); p.wait_for_timeout(200)
    prompt.locator('input').fill('Crackers'); prompt.get_by_role('button', name='Save ingredient').click(); p.wait_for_timeout(200)
    assert rows_of() == ['Crackers', 'Cheese cubes'], 'no renaming onto another item'
    pick.get_by_role('button', name='Change Cheese cubes').click(); p.wait_for_timeout(200)
    prompt.locator('input').fill('Cheese sticks'); prompt.get_by_role('button', name='Save ingredient').click(); p.wait_for_timeout(200)
    assert sw('Cheese sticks').is_checked(), 'a rename keeps its switch'
    pick.locator('button[aria-label=Cancel]').click(); p.wait_for_timeout(300)
    assert pick.count() == 0 and company() == ['Crackers'] and ev('d19.manual()') == ['Milk', 'trail mix'], 'X changes nothing'
    ev('openEventGroceries("company")'); p.wait_for_timeout(300)
    pick.locator('input[type=text]').fill('Olives'); p.go_back(); p.wait_for_timeout(400)
    assert p.locator('.typed-ingredient-prompt').count() == 1, 'Back asks about a typed item, like Edit groceries'
    p.locator('.typed-ingredient-prompt button').first.click(); p.wait_for_timeout(400)
    while pick.count():
        pick.locator('button[aria-label=Cancel]').click(); p.wait_for_timeout(300)
        if p.locator('.typed-ingredient-prompt').count():
            p.locator('.typed-ingredient-prompt button').last.click(); p.wait_for_timeout(300)
    ev('d19.st().setItem("mealRotationEventGroceriesV1",JSON.stringify({...d19.store(),lists:{...d19.store().lists,company:{items:[{id:"c",name:"Crackers"}],seeded:true}}}));saveManualGroceryItems([{id:"m1",text:"Milk",checked:false},{id:"m2",text:"trail mix",checked:true}])')
    ev('openSimpleSideGroceries({name:"Rice",ingredients:[]},()=>{})'); p.wait_for_timeout(300)
    theirs = look('.simple-side-groceries')
    p.screenshot(path=str(OUT / f'{short}-16-edit-groceries.png'))
    assert mine == theirs, ('measured the same as Edit groceries', mine, theirs)
    p.locator('.simple-side-groceries button[aria-label=Cancel]').click(); p.wait_for_timeout(300)
    # S241 (her ask 2026-12-21 7:28 PM): each trip's own food from Task Planner, from the Shopping List's More menu and a day's window
    ev('saveManualGroceryItems([{id:"m1",text:"Milk",checked:false},{id:"m2",text:"trail mix",checked:true}])')
    long = 'Homemade banana bread with walnuts and chocolate chips for the long drive'
    trips = {'2026-11-18': {'trip': {'id': 't1@2026-11-18', 'name': 'Lake Tahoe'}}, '2026-11-19': {'trip': {'id': 't1@2026-11-18', 'name': 'Lake Tahoe'}}, '2026-11-21': {'company': {'id': 'c1', 'name': 'Grandma', 'guests': 3}}, '2026-12-20': {'trip': {'id': 't2', 'name': 'Grandma and Grandpa’s house in Idaho'}}, '2026-11-10': {'trip': {'id': 'old', 'name': 'Old trip'}}}
    food = {'t1@2026-11-18': ['Apples', 'Trail Mix', ' apples ', '', 7, long], 't2': ['Apples', 'Brats'], 'old': ['Stale bread'], 'gone': ['Ghost']}
    ev('d19.hand(%s)' % json.dumps({'days': trips, 'tripFood': food}))
    ev("saveEventNoticeAnswers({'trip|t1@2026-11-18':{at:new Date().toISOString(),food:[],decided:['apples','trail mix',%s]}})" % json.dumps(long.lower()))  # already decided: S247 has its own part below
    ev('showTop=true;allMealsActive=false;groceryTabActive=true;render()'); p.wait_for_timeout(400)
    p.get_by_role('button', name='More grocery options').click(); p.wait_for_timeout(300)
    p.screenshot(path=str(OUT / f'{short}-10-more-menu.png'))
    p.get_by_role('button', name='Add trip groceries').click(); p.wait_for_timeout(400)
    parts = pick.locator('.event-grocery-part h4').all_inner_texts()
    assert parts == ['Food for Lake Tahoe', 'Food for Grandma and Grandpa’s house in Idaho', 'Trip groceries'], parts
    names = rows_of()
    assert names[:5] == ['Apples', 'Trail Mix', long, 'Apples', 'Brats'] and 'Apples' not in names[5:] and 'Pretzels' in names[5:], names
    tri = lambda name: pick.get_by_role('button', name='Turn all on or off: ' + name)
    assert sw('Trail Mix').is_checked() and tri('Food for Lake Tahoe').get_attribute('data-state') == 'mixed'
    tri('Food for Lake Tahoe').click()
    assert pick.locator('input:checked').count() == 4 and tri('Food for Lake Tahoe').get_attribute('data-state') == 'on' and tri('Food for Grandma').get_attribute('data-state') == 'mixed', 'Apples is on both trips, so both show it on'
    flip('Trail Mix')
    assert tri('Food for Lake Tahoe').get_attribute('data-state') == 'mixed', 'the heading switch follows a row'
    flip('Trail Mix')
    tri('Food for Grandma').click()
    pick.get_by_role('button', name='Turn all on or off', exact=True).click(); assert pick.locator('input:not(:checked)').and_(pick.locator('[role=switch]')).count() == 0, 'the bottom switch turns everything on'
    pick.get_by_role('button', name='Turn all on or off', exact=True).click(); assert pick.locator('input:checked').count() == 0
    tri('Food for Lake Tahoe').click(); tri('Food for Grandma').click()
    if not tri('Food for Lake Tahoe').get_attribute('data-state') == 'on': tri('Food for Lake Tahoe').click()
    xs = pick.locator('.preference-switch-control, .event-grocery-part .event-grocery-all svg').evaluate_all('xs=>xs.map(x=>Math.round(x.getBoundingClientRect().left))')
    assert max(xs) - min(xs) <= 3, ('the switches share one left edge (a row switch is drawn 3px inside its box)', xs)
    assert ev('document.documentElement.scrollWidth') <= 360 and pick.locator(':scope > div, > div').first.evaluate('e=>e.scrollWidth<=e.clientWidth'), 'nothing pokes out sideways'
    p.screenshot(path=str(OUT / f'{short}-11-trip-food.png'))
    pick.locator('button[aria-label=Save]').click(); p.wait_for_timeout(400)
    assert ev('d19.manual()') == ['Milk', 'trail mix'] and len(ev('eventNotices(false)')) == 2, 'a card for each trip, the December one too'
    p.evaluate('scrollTo(0,0)'); p.screenshot(path=str(OUT / f'{short}-12a-cards.png'))
    put_(); assert ev('d19.manual()') == ['Milk', 'trail mix', 'Apples', long, 'Brats'], ('an item two trips share is added once', ev('d19.manual()'))
    assert not {'Brats', long} & {a['name'] for a in ev('tripFoodAdds()')}, 'food from a trip in Task Planner is not sent back'
    p.screenshot(path=str(OUT / f'{short}-12-list.png'))
    for _ in range(3): p.locator('#undo').dispatch_event('click'); p.wait_for_timeout(200)
    assert ev('d19.manual()') == ['Milk', 'trail mix'] and ev('eventNotices(false)') == [], 'Undo takes them all off'
    ev('openEventGroceries("trip")'); p.wait_for_timeout(300)
    tri('Food for Lake Tahoe').click()
    p.go_back(); p.wait_for_timeout(400)
    assert pick.count() == 0 and ev('d19.manual()') == ['Milk', 'trail mix'], 'Back adds nothing'
    ev('openEventGroceries("trip")'); p.wait_for_timeout(300)
    assert pick.get_by_role('button', name='Change Brats').count() == 0 and pick.get_by_role('button', name='Change Pretzels').count() == 1, 'Task Planner food is not renamed here'
    pick.locator('button[aria-label=Cancel]').click(); p.wait_for_timeout(300)
    # a trip day's own window offers just that trip's food; a company day's window its snacks; a busy day's nothing
    ev('follow126.home()'); p.wait_for_timeout(200)
    ev("()=>document.querySelectorAll('.away-fold-head[aria-expanded=false]').forEach(b=>b.click())"); p.locator('.calendar-day-note[data-calendar-date="2026-11-18"]').click(); p.wait_for_timeout(300)
    assert top().locator('.calendar-question-groceries button').all_inner_texts() == ['Trip groceries']
    p.screenshot(path=str(OUT / f'{short}-13-day.png'))
    top().get_by_role('button', name='Trip groceries').click(); p.wait_for_timeout(400)
    assert pick.locator('.event-grocery-part h4').all_inner_texts() == ['Food for Lake Tahoe', 'Trip groceries']
    pick.locator('button[aria-label=Cancel]').click(); p.wait_for_timeout(300)
    ev("()=>document.querySelectorAll('.away-fold-head[aria-expanded=false]').forEach(b=>b.click())"); p.locator('.calendar-day-note[data-calendar-date="2026-11-21"]').click(); p.wait_for_timeout(300)
    assert top().locator('.calendar-question-groceries button').all_inner_texts() == ['Company snacks']
    top().locator('button[aria-label^=Close]').first.click(); p.wait_for_timeout(300)
    # 54 items, like her real list: scrolls inside the window, the check stays reachable
    ev('d19.hand(%s)' % json.dumps({'days': trips, 'tripFood': {'t1@2026-11-18': ['Snack number %d' % i for i in range(54)]}}))
    ev('openEventGroceries("trip",{tripId:"t1@2026-11-18"})'); p.wait_for_timeout(300)
    p.screenshot(path=str(OUT / f'{short}-14-long.png'))
    save = pick.locator('button[aria-label=Save]')
    seen = save.evaluate("b=>{const r=b.getBoundingClientRect(),h=document.elementFromPoint(r.left+r.width/2,r.top+r.height/2);return b.contains(h)&&r.bottom<=innerHeight}")
    assert seen, 'the check stays in view without scrolling'
    save.click(); p.wait_for_timeout(500)
    put_(); assert len(ev('d19.manual()')) == 56 and '54 items added' in toast()
    for _ in range(2): p.locator('#undo').dispatch_event('click'); p.wait_for_timeout(200)
    assert len(ev('d19.manual()')) == 2
    # S244 (her ask 2026-12-22 2:18 PM): food added here goes back to Task Planner's packing lists
    sent = lambda: [[a['name'], a['tripId']] for a in ev('tripFoodAdds()')]
    clear = "d19.st().removeItem('mealRotationEventNoticesV1');d19.st().removeItem('sharedHandoffV1:tripFoodAdds');saveManualGroceryItems([{id:'m1',text:'Milk',checked:false}])"
    one = {'2026-11-18': trips['2026-11-18'], '2026-11-19': trips['2026-11-19'], '2026-11-10': trips['2026-11-10']}
    save_ = lambda: (pick.locator('button[aria-label=Save]').click(), p.wait_for_timeout(500))
    ev(clear); ev('d19.hand(%s)' % json.dumps({'days': one, 'tripFood': {'t1@2026-11-18': ['Brats']}}))
    trip_items = ev('JSON.stringify(d19.store())')
    ev('openEventGroceries("trip")'); p.wait_for_timeout(300)
    assert 'The check on its Shopping List card adds the rest. New items stay in your Trip groceries list and on your trip’s packing list.' in pick.inner_text()
    assert sw('Brats').is_checked(), 'S247: trip food starts on'; flip('Pretzels')
    pick.locator('input[type=text]').fill('Test'); pick.get_by_role('button', name='Add', exact=True).click(); p.wait_for_timeout(200)
    pick.locator('input[type=text]').fill('Left off'); pick.get_by_role('button', name='Add', exact=True).click(); p.wait_for_timeout(200); flip('Left off')
    save_()
    assert p.locator('.compact-meal-dialog').count() == 0, 'one trip coming: no question'
    assert sent() == [['Pretzels', 't1@2026-11-18'], ['Test', 't1@2026-11-18'], ['Left off', None]], sent()
    raw = json.loads(ev("d19.st().getItem('sharedHandoffV1:tripFoodAdds')"))
    assert raw['app'] == 'meal-rotation' and raw['version'] == 1 and raw['writtenAt'] and len({a['id'] for a in raw['adds']}) == 3 and all(a['addedAt'] for a in raw['adds']), raw
    assert ev('d19.manual()') == ['Milk'] and 'List saved, 2 items added to your Lake Tahoe packing list' in toast(), toast()
    p.screenshot(path=str(OUT / f'{short}-17-packed-toast.png'))
    p.locator('.serving-undo-toast .toast-undo').click(); p.wait_for_timeout(300)
    assert ev('d19.manual()') == ['Milk'] and sent() == [], ('Undo takes back both', sent())
    p.click('#redo'); p.wait_for_timeout(300)
    put_(); assert len(ev('d19.manual()')) == 4 and [a['id'] for a in ev('tripFoodAdds()')] == [a['id'] for a in raw['adds']], 'Redo sends the same adds, same ids'
    ev('openEventGroceries("trip")'); p.wait_for_timeout(300); save_()
    assert len(sent()) == 3, 'nothing new, nothing sent'
    ev('openEventGroceries("trip")'); p.wait_for_timeout(300); flip('Apples'); pick.locator('button[aria-label=Cancel]').click(); p.wait_for_timeout(300)
    assert len(sent()) == 3, 'X sends nothing'
    # two trips: she is asked which one; a trip day's own window does not ask; Not for a trip and Back send only new items, master list only
    two = {**one, '2026-12-20': trips['2026-12-20']}
    ev(clear); ev('d19.hand(%s)' % json.dumps({'days': two, 'tripFood': {}}))
    which = p.locator('.compact-meal-dialog')
    ev('openEventGroceries("trip")'); p.wait_for_timeout(300); flip('Pretzels'); save_()
    btns = which.locator('button.meal-full-action').all_inner_texts()
    assert btns == ['Lake Tahoe (Nov 18)', 'Grandma and Grandpa’s house in Idaho (Dec 20)', 'Not for a trip'], btns
    p.screenshot(path=str(OUT / f'{short}-18-which-trip.png'))
    which.get_by_role('button', name='Grandma and Grandpa').click(); p.wait_for_timeout(500)
    assert sent() == [['Pretzels', 't2']] and which.count() == 0 and 'Grandma and Grandpa’s house in Idaho packing list' in p.locator('.serving-undo-toast').inner_text(), sent()
    p.screenshot(path=str(OUT / f'{short}-19-long-toast.png'))
    put_(); assert ev('d19.manual()') == ['Milk', 'Pretzels'] and ev('manualGroceryItems()[1].event.name').startswith('Grandma and')
    ev(clear); ev('openEventGroceries("trip",{tripId:"t1@2026-11-18"})'); p.wait_for_timeout(300); flip('Pretzels'); save_()
    assert sent() == [['Pretzels', 't1@2026-11-18']] and which.count() == 0, sent()
    for how in ('button', 'back'):
        ev(clear); ev('openEventGroceries("trip")'); p.wait_for_timeout(300); flip('Pretzels')
        pick.locator('input[type=text]').fill('New ' + how); save_()
        if how == 'button': which.get_by_role('button', name='Not for a trip').click()
        else: p.go_back()
        p.wait_for_timeout(500)
        assert which.count() == 0 and sent() == [['New ' + how, None]], (how, sent())
        ev("showTop=true;allMealsActive=false;groceryTabActive=true;render()"); p.wait_for_timeout(200)
        if how == 'button':
            assert ' '.join(p.locator('.event-notice').last.inner_text().split()) == 'Add trip groceries to your shopping list?'
            p.locator('.event-notice .spice-mix-notice-name').last.click(); p.wait_for_timeout(300); assert sw('Pretzels').is_checked() and sw('New button').is_checked(); pick.locator('button[aria-label=Cancel]').click(); p.wait_for_timeout(300)
        put_(); assert ev('d19.manual()') == ['Milk', 'Pretzels', 'New ' + how] and not any('event' in i for i in ev('manualGroceryItems()'))
    # S245 (her ask 2026-12-22 2:19 PM): offered at the top of the Shopping List, exactly like a spice mix notice
    reset = clear
    shop = "showTop=true;allMealsActive=false;groceryTabActive=true;render()"
    notes_ = lambda: [' '.join(t.split()) for t in p.locator('.event-notice').all_inner_texts()]
    days5 = {**two, '2026-11-21': trips['2026-11-21']}
    T, G = 'Add food for Lake Tahoe to your shopping list?', 'Add snacks for Grandma to your shopping list?'
    ev(reset); ev('d19.hand(%s)' % json.dumps({'days': days5, 'tripFood': {'t1@2026-11-18': ['Brats']}})); ev(shop); p.wait_for_timeout(300)
    for grouped in (False, True):
        ev("d19.st().setItem('mealRotationGroceryViewV1',%s);render()" % json.dumps('meal' if grouped else 'combined')); p.wait_for_timeout(200)
        assert notes_() == [T, G], ('the trip in 14 days and the visit; not the December trip', notes_())
        assert ev("[...document.querySelector('.master-grocery-list').children].slice(0,2).every(e=>e.classList.contains('event-notice'))"), 'first in the list'
        p.screenshot(path=str(OUT / f'{short}-20-notices-{"grouped" if grouped else "combined"}.png'))
    ev("d19.st().setItem('mealRotationGroceryViewV1','combined');render()")
    ev("saveGroceryPeriod('next');render()"); assert notes_() == [], 'not on Next week, like the mix notices'
    ev("saveGroceryPeriod('current');render()"); p.wait_for_timeout(200)
    p.get_by_role('button', name='Edit food for Lake Tahoe').click(); p.wait_for_timeout(300)
    assert pick.locator('.event-grocery-part h4').first.inner_text() == 'Food for Lake Tahoe'
    pick.locator('button[aria-label=Cancel]').click(); p.wait_for_timeout(300)
    assert notes_() == [T, G], 'X in the window leaves the reminder'
    assert p.locator('.event-notice .spice-mix-notice-name').all_inner_texts() == ['food for Lake Tahoe', 'snacks for Grandma'], 'the link covers food for / snacks for too'
    ev('d19.hand(%s);%s' % (json.dumps({'days': {'2026-11-18': {'trip': {'id': 'L', 'name': 'Grandma and Grandpa’s house in Idaho with the cousins'}}, '2026-11-21': trips['2026-11-21']}}), shop)); p.wait_for_timeout(200); p.screenshot(path=str(OUT / f'{short}-21-long-notice.png'))
    ev('d19.hand(%s);%s' % (json.dumps({'days': days5, 'tripFood': {'t1@2026-11-18': ['Brats']}}), shop)); p.wait_for_timeout(200)
    p.locator('.event-notice .spice-mix-notice-name').first.click(); p.wait_for_timeout(300); flip('Pretzels'); save_()
    assert which.count() == 0 and sent() == [['Pretzels', 't1@2026-11-18']] and notes_() == [T, G] and ev('d19.manual()') == ['Milk'], ('saving the list leaves the card and the shopping list', sent(), notes_())
    ev("saveGroceryPeriod('next');render()"); assert notes_() == [T], 'a saved list waits on Next week too'; ev("saveGroceryPeriod('current');render()")
    yes = lambda n: (p.get_by_role('button', name=n).click(), p.wait_for_timeout(400))
    yes('Add food for Lake Tahoe to your shopping list'); assert notes_() == [G] and ev('d19.manual()') == ['Milk', 'Brats', 'Pretzels'] and pick.count() == 0, (notes_(), ev('d19.manual()'))
    p.locator('#undo').dispatch_event('click'); p.wait_for_timeout(300); assert notes_() == [T, G] and ev('d19.manual()') == ['Milk']
    p.locator('#undo').dispatch_event('click'); p.wait_for_timeout(300); assert notes_() == [T, G] and sent() == [] and ev('d19.manual()') == ['Milk'], 'Undo brings it all back'
    p.click('#redo'); p.wait_for_timeout(300); p.click('#redo'); p.wait_for_timeout(300); assert notes_() == [G] and len(sent()) == 1
    ev('d19.hand(%s);%s' % (json.dumps({'days': days5, 'tripFood': {'t1@2026-11-18': ['Brats', 'Pretzels']}}), shop)); assert notes_() == [G], 'the item she sent coming back is not news'
    ev('d19.hand(%s);%s' % (json.dumps({'days': days5, 'tripFood': {'t1@2026-11-18': ['Brats', 'Grapes']}}), shop)); U = T.replace('Add', 'Update').replace(' to ', ' on '); assert notes_() == [U, G], 'new trip food brings it back'
    p.get_by_role('button', name='Close the Lake Tahoe reminder').click(); p.wait_for_timeout(200); assert notes_() == [G]
    p.locator('#undo').dispatch_event('click'); p.wait_for_timeout(300); assert notes_() == [U, G], 'Undo after the X'
    p.get_by_role('button', name='Edit snacks for Grandma').click(); p.wait_for_timeout(300); pick.locator('input[type=text]').fill('Dip'); save_(); assert 'Dip' not in ev('d19.manual()') and notes_() == [U, G]; yes('Add snacks for Grandma')
    assert notes_() == [U] and 'Crackers' in ev('d19.manual()') and 'Dip' in ev('d19.manual()'), notes_()
    ev("d19.st().setItem('mealRotationEventNoticesV1','{bad');render()"); assert notes_() == [U, G.replace('Add', 'Update').replace(' to ', ' on ')], 'a broken record only shows them again'
    ev(reset + ";d19.st().removeItem('sharedHandoffV1:taskCalendar');render()"); assert notes_() == [], 'nothing without Task Planner'
    ev('d19.st().setItem("mealRotationEventGroceriesV1",JSON.stringify({...d19.store(),lists:{...d19.store().lists,company:{items:[{id:"c",name:"Crackers"}],seeded:true}}}))'); ev('d19.hand(%s)' % json.dumps({'days': two, 'tripFood': {}}))
    # S246 (her ask 2026-12-22 2:36 PM): once food is added the card becomes a folding section (Group by meal), or merges into the list
    view = lambda v: (ev("d19.st().setItem('mealRotationGroceryViewV1',%s);render()" % json.dumps(v)), p.wait_for_timeout(200))
    sect = p.locator('.grocery-event-section')
    heads = lambda: sect.locator('.grocery-meal-title').all_inner_texts()
    ev(reset); ev('d19.hand(%s)' % json.dumps({'days': days5, 'tripFood': {'t1@2026-11-18': ['Brats', long]}})); ev(shop); view('meal')
    assert notes_() == [T, G] and heads() == []
    yes('Add food for Lake Tahoe'); assert heads() == ['Food for Lake Tahoe'] and ev('d19.manual()') == ['Milk', 'Brats', long], 'the check alone adds the food that starts on'
    p.locator('#undo').dispatch_event('click'); p.wait_for_timeout(300); assert heads() == [] and notes_() == [T, G]
    p.get_by_role('button', name='Edit food for Lake Tahoe').click(); p.wait_for_timeout(300)
    flip('Pretzels'); save_(); yes('Add food for Lake Tahoe')
    assert notes_() == [G] and heads() == ['Food for Lake Tahoe'], (notes_(), heads())
    assert ev("[...document.querySelectorAll('.master-grocery-list>.grocery-meal-section')].at(-1).classList.contains('grocery-event-section')"), 'S266: below the meals'
    rows_in = lambda i=0: [t.strip() for t in sect.nth(i).locator('.manual-grocery-item').all_inner_texts()]
    assert rows_in() == ['Brats', long, 'Pretzels'] and p.locator('.manual-groceries .manual-grocery-item').all_inner_texts() == ['Milk'], rows_in()
    assert p.locator('.manual-groceries h3').inner_text() == 'Additional items'
    box = lambda sel: p.locator(sel).first.evaluate('e=>{const r=e.getBoundingClientRect();return [r.left,r.right]}')
    meal_ = ".grocery-meal-section:not(.grocery-event-section)"
    p.evaluate("scrollTo(0,0)")
    p.screenshot(path=str(OUT / f'{short}-22-section.png'))
    assert box('.grocery-event-section') == box(meal_), 'as wide as a meal'
    a_, b_ = box('.grocery-event-section .grocery-meal-heading > .iconbtn'), box(meal_ + ' .grocery-meal-heading > .iconbtn')
    assert abs(a_[1] - b_[1]) <= 1, ('chevrons on one line', a_, b_)
    c_, d_ = box('.grocery-event-section .master-grocery-item input'), box(meal_ + ' .master-grocery-item input')
    assert abs(c_[0] - d_[0]) <= 1, ('tick boxes on one line', c_, d_)
    toggle = p.get_by_role('button', name='Items: Food for Lake Tahoe')
    toggle.click(); assert not sect.locator('.manual-grocery-item').first.is_visible() and toggle.get_attribute('aria-expanded') == 'false'
    ev('render()'); assert not sect.locator('.manual-grocery-item').first.is_visible(), 'stays folded'
    p.get_by_role('button', name='More grocery options').click(); p.wait_for_timeout(300); p.get_by_role('button', name='Expand all', exact=True).click(); p.wait_for_timeout(400)
    assert sect.locator('.manual-grocery-item').first.is_visible(), 'Expand all opens it too'
    p.get_by_role('button', name='More grocery options').click(); p.wait_for_timeout(300); assert p.locator('.meal-option-row', has_text='Expand all').is_disabled(); p.get_by_role('button', name='Collapse all', exact=True).click(); p.wait_for_timeout(400)
    assert not sect.locator('.manual-grocery-item').first.is_visible(); toggle.click()
    sect.locator('input[type=checkbox]').first.click(); p.wait_for_timeout(200)
    assert ev("manualGroceryItems().find(i=>i.text==='Brats').checked") is True and heads() == ['Food for Lake Tahoe']
    ev("d19.st().setItem('mealRotationHideCheckedGroceriesV1','true');render()"); assert rows_in() == [long, 'Pretzels'], 'hidden when ticked, like the rest'
    ev("d19.st().setItem('mealRotationHideCheckedGroceriesV1','false');render()")
    sect.locator('.manual-grocery-text > span', has_text='Pretzels').first.click(); p.wait_for_timeout(300)
    ed = p.locator('[role=dialog][aria-label="Edit grocery item"]'); ed.locator('.manual-grocery-field').fill('2 bags pretzels'); ed.get_by_role('button', name='Save grocery item').click(); p.wait_for_timeout(300)
    assert rows_in() == ['Brats', long, '2 bags pretzels'], ('a renamed item stays in its section', rows_in())
    sect.locator('.grocery-meal-title').click(); p.wait_for_timeout(300); assert pick.get_attribute('aria-label') == 'Trip groceries' and sw('Brats').is_checked()
    pick.locator('input[type=text]').fill('Grapes'); save_(); assert notes_() == [T.replace('Add', 'Update').replace(' to ', ' on '), G] and 'Grapes' not in rows_in(), notes_()
    p.evaluate('scrollTo(0,0)'); p.screenshot(path=str(OUT / f'{short}-25-update.png')); yes('Update food for Lake Tahoe'); assert rows_in()[-1] == 'Grapes' and which.count() == 0
    p.get_by_role('button', name='Edit snacks for Grandma').click(); p.wait_for_timeout(300); flip('Crackers')
    if pick.locator('.grocery-include-row', has_text='Dip').count() == 0: pick.locator('input[type=text]').fill('Dip')
    save_(); yes('Add snacks for Grandma')
    assert heads() == ['Food for Lake Tahoe', 'Snacks for Grandma'] and rows_in(1) == ['Dip'] and notes_() == [], (heads(), notes_())
    p.locator('#undo').dispatch_event('click'); p.wait_for_timeout(300); assert heads() == ['Food for Lake Tahoe'] and notes_() == [G]
    p.click('#redo'); p.wait_for_timeout(300); assert heads() == ['Food for Lake Tahoe', 'Snacks for Grandma'] and notes_() == [], 'Redo brings the section back'
    # not grouped (S284): in the store sections with everything else; tapping one shows what it is for
    view('combined')
    main = lambda: [t.strip() for t in p.locator('.grocery-aisle .manual-grocery-text:has(.grocery-recipe-source) > span:first-child').all_inner_texts()]
    assert sorted(main()) == sorted(['Brats', long, '2 bags pretzels', 'Grapes', 'Dip']) and sect.count() == 0 and p.locator('.grocery-aisle .manual-grocery-item').count() == 6, main()
    p.locator('.grocery-aisle .manual-grocery-text:has(.grocery-recipe-source) > span:first-child', has_text='Grapes').click(); p.wait_for_timeout(200)
    assert p.locator('.grocery-recipe-link:visible', has_text='Food for Lake Tahoe').is_visible()
    p.evaluate("scrollTo(0,0)"); p.screenshot(path=str(OUT / f'{short}-23-merged.png'))
    p.locator('.grocery-recipe-link:visible', has_text='Food for Lake Tahoe').click(); p.wait_for_timeout(300); assert pick.count() == 1; pick.locator('button[aria-label=Cancel]').click(); p.wait_for_timeout(300)
    # her report 2026-12-22 2:50 PM ('nothing happens'): everything is already on the shopping list, added before v923 with no trip on it
    old_list = ev('JSON.stringify([manualGroceryItems(),eventNoticeAnswers()])')
    ev("d19.st().removeItem('mealRotationEventNoticesV1');saveManualGroceryItems([{id:'m1',text:'Milk',checked:false},{id:'b1',text:'Brats',checked:true},{id:'b2',text:%s,checked:false},{id:'b3',text:'Crackers',checked:false}])" % json.dumps(long)); ev(shop); view('meal')
    assert notes_() == [T, G] and heads() == []
    yes('Add food for Lake Tahoe'); assert notes_() == [G] and heads() == ['Food for Lake Tahoe'] and rows_in() == ['Brats', long] and pick.count() == 0, (notes_(), heads())
    assert p.evaluate("()=>{const all=[...document.querySelectorAll('.master-grocery-list>.grocery-meal-section')],i=all.findIndex(e=>e.matches('.grocery-event-section'));return i>=0&&all.slice(i).every(e=>e.matches('.grocery-event-section'))}"), 'S266: the section sits below the meals'
    assert ev("manualGroceryItems().find(i=>i.id==='b1').checked") is True, 'a ticked item stays ticked'
    yes('Add snacks for Grandma'); assert notes_() == [] and heads() == ['Food for Lake Tahoe', 'Snacks for Grandma'] and p.locator('.manual-groceries .manual-grocery-item').all_inner_texts() == ['Milk'], (notes_(), heads())
    p.evaluate('scrollTo(0,0)'); p.screenshot(path=str(OUT / f'{short}-26-both-sections.png'))
    p.locator('#undo').dispatch_event('click'); p.wait_for_timeout(300); p.locator('#undo').dispatch_event('click'); p.wait_for_timeout(300); assert notes_() == [T, G] and heads() == [], 'Undo'
    ev("(()=>{const k=%s;saveManualGroceryItems(k[0]);saveEventNoticeAnswers(k[1])})()" % old_list)
    # after the trip the section stays while its food is still on the list; 'Not for a trip' stays in Additional items
    ev('d19.hand(%s)' % json.dumps({'days': {}, 'tripFood': {}})); ev(shop); view('meal'); assert heads() == ['Food for Lake Tahoe', 'Snacks for Grandma']
    ev(reset); ev('d19.hand(%s)' % json.dumps({'days': two, 'tripFood': {}})); ev('openEventGroceries("trip")'); p.wait_for_timeout(300); flip('Pretzels'); save_(); which.get_by_role('button', name='Not for a trip').click(); p.wait_for_timeout(400); ev(shop); p.wait_for_timeout(200); put_()
    assert heads() == [] and 'Pretzels' in p.locator('.manual-groceries').inner_text()
    ev(reset); view('combined')
    ev('d19.st().setItem("mealRotationEventGroceriesV1",JSON.stringify({...d19.store(),lists:{...d19.store().lists,company:{items:[{id:"c",name:"Crackers"}],seeded:true}}}))'); ev('d19.hand(%s)' % json.dumps({'days': two, 'tripFood': {}}))
    # Settings: a new item joins the master packing list only; company snacks and a phone without Task Planner send nothing
    ev(clear); ev('openEventGroceries("trip",{editOnly:true})'); p.wait_for_timeout(300)
    pick.locator('input[type=text]').fill('From Settings'); save_()
    assert sent() == [['From Settings', None]] and ev('d19.manual()') == ['Milk'], sent()
    ev(clear); ev('openEventGroceries("company")'); p.wait_for_timeout(300); pick.locator('input[type=text]').fill('Dip'); save_()
    assert sent() == [], 'company snacks are not packed'
    ev(clear); ev("d19.st().removeItem('sharedHandoffV1:taskCalendar')"); ev('openEventGroceries("trip")'); p.wait_for_timeout(300)
    assert 'New items stay in your Trip groceries list.' in pick.inner_text(); flip('Pretzels'); save_(); put_()
    assert sent() == [] and ev('d19.manual()') == ['Milk', 'Pretzels']
    # old adds are dropped after 60 days, 200 at most; a broken key is ignored
    ev("saveTripFoodAdds([{id:'o',name:'Old',tripId:null,addedAt:'2026-08-01T00:00:00.000Z'},...Array.from({length:205},(_,i)=>({id:'n'+i,name:'N'+i,tripId:null,addedAt:'2026-11-16T00:00:00.000Z'}))])")
    assert ev('tripFoodAdds().length') == 200 and ev('tripFoodAdds()[0].id') == 'n5'
    ev("d19.st().setItem('sharedHandoffV1:tripFoodAdds','{broken')"); assert sent() == []
    ev(clear); ev("d19.st().setItem('mealRotationEventGroceriesV1',%s);saveManualGroceryItems([{id:'m1',text:'Milk',checked:false},{id:'m2',text:'trail mix',checked:true}])" % json.dumps(trip_items)); ev('d19.hand()'); ev('follow126.home()'); p.wait_for_timeout(200)
    # S247 (her note 2026-12-22 2:45 PM): food from a trip starts switched on, unless her master grocery list has it off; saved = decided
    keep = ev("JSON.stringify([manualGroceryItems(),d19.st().getItem('mealRotationEventGroceriesV1'),d19.st().getItem('mealRotationIngredientMasterV1')])")
    T1, T2 = 't1@2026-11-18', 't2'
    def food_(t1, t2=()): ev('d19.hand(%s)' % json.dumps({'days': days5, 'tripFood': {T1: t1, T2: list(t2)}}))
    def open_(arg=''): ev('openEventGroceries("trip"%s)' % arg); p.wait_for_timeout(300)
    def ons(): return [r.inner_text().strip() for r in pick.locator('.grocery-include-row').all() if r.locator('input').is_checked()]
    cancel_ = lambda: (pick.locator('button[aria-label=Cancel]').click(), p.wait_for_timeout(300))
    ev(reset)
    ev("saveIngredientMaster({version:1,rules:10,items:{apple:{on:true,label:'apples'},[ingredientMasterKey('Butter')]:{on:false,label:'butter',mine:true}}})")
    food_(['Apples', 'Butter', 'Cuties', long], ['Brats', 'Cuties'])
    open_()
    assert ons() == ['Apples', 'Cuties', long, 'Cuties'], ('on, but for Butter (off in the master list) and food only a December trip needs', ons())
    p.screenshot(path=str(OUT / f'{short}-24-starts-on.png'))
    cancel_(); assert ev('d19.manual()') == ['Milk'] and ev('eventNoticeAnswers()') == {}, 'nothing is added or decided until the check'
    open_(); p.go_back(); p.wait_for_timeout(400); assert ev('d19.manual()') == ['Milk'], 'Back adds nothing'
    open_(); flip('Apples'); save_(); assert ev('d19.manual()') == ['Milk']; open_(); assert ons() == ['Cuties', long, 'Cuties']; cancel_(); put_()
    assert ev('d19.manual()') == ['Milk', 'Cuties', long] and sent() == [], (ev('d19.manual()'), sent())
    open_(); assert ons() == ['Cuties', long, 'Cuties'], ('Apples stays off', ons()); cancel_()
    ev("saveManualGroceryItems([{id:'m1',text:'Milk',checked:false}])"); open_(); assert ons() == [], ('bought and cleared: not switched on again', ons()); cancel_()
    food_(['Apples', 'Butter', 'Cuties', long, 'Grapes'], ['Brats', 'Cuties'])
    open_(); assert ons() == ['Grapes'], ('only the new item starts on', ons())
    depth = ev('history.length'); flip('Grapes'); save_()
    assert ev('d19.manual()') == ['Milk'] and ev('history.length') == depth + 1; open_(); assert ons() == []; cancel_()
    p.locator('#undo').dispatch_event('click'); p.wait_for_timeout(300); open_(); assert ons() == ['Grapes'], 'Undo takes the choice back too'; cancel_()
    p.evaluate("document.querySelectorAll('.toast-dismiss').forEach(x=>x.click())"); p.click('#redo'); p.wait_for_timeout(300); open_(); assert ons() == []; depth = ev('history.length'); save_(); assert ev('history.length') == depth, 'nothing new, no Undo step'
    open_(',{tripId:"t2"}'); assert ons() == ['Brats'], ('opened for the December trip itself; Cuties was decided with it', ons()); cancel_()
    # switched off and saved, then the card's check takes it off the shopping list; with nothing switched on the check opens the list
    ev("saveManualGroceryItems([{id:'m1',text:'Milk',checked:false},{id:'b',text:'Cuties',checked:false,event:{kind:'trip',id:'t1@2026-11-18',name:'Lake Tahoe'}}])"); ev(shop); view('meal')
    open_(',{tripId:"%s"}' % T1); assert ons() == ['Cuties']; flip('Cuties'); save_(); assert 'Cuties' in ev('d19.manual()') and notes_()[0].startswith('Update food for Lake Tahoe'), notes_()
    yes('Update food for Lake Tahoe'); assert ev('d19.manual()') == ['Milk'] and '1 item taken off groceries' in toast() and T not in notes_() and heads() == [], notes_()
    view('combined'); yes_g = p.get_by_role('button', name='Add snacks for Grandma'); ev("(()=>{const v=d19.store();v.lists.company.items=[];d19.st().setItem('mealRotationEventGroceriesV1',JSON.stringify(v))})();render()"); yes_g.click(); p.wait_for_timeout(300)
    assert pick.get_attribute('aria-label') == 'Company snacks', 'an empty list opens so she can fill it'; cancel_()
    food_(['Apples', 'Kiwis']); ev(shop); p.wait_for_timeout(200); assert T in notes_()
    p.get_by_role('button', name='Close the Lake Tahoe reminder').click(); p.wait_for_timeout(200); open_(); assert ons() == ['Kiwis'], ('closing the card decides nothing, and forgets nothing', ons()); cancel_()
    ev(reset); ev("d19.st().removeItem('mealRotationIngredientMasterV1')"); food_(['Butter']); open_(); assert ons() == ['Butter'], 'no master list yet: everything starts on'; cancel_()
    ev("(()=>{const k=%s,s=d19.st();saveManualGroceryItems(k[0]);s.setItem('mealRotationEventGroceriesV1',k[1]);k[2]===null?s.removeItem('mealRotationIngredientMasterV1'):s.setItem('mealRotationIngredientMasterV1',k[2])})()" % keep)
    # a hand-off without tripFood, or a broken one, shows plain Trip groceries as before
    for bad in ('null', '[]', '"x"', '{"t1@2026-11-18":"Apples"}', '{"t1@2026-11-18":[]}'):
        ev('d19.hand({tripFood:%s})' % bad); ev('openEventGroceries("trip")'); p.wait_for_timeout(200)
        assert pick.locator('.event-grocery-part h4').count() == 0 and pick.locator('.grocery-include-row').count() == 4, bad
        pick.locator('button[aria-label=Cancel]').click(); p.wait_for_timeout(200)
    ev("()=>document.querySelectorAll('.away-fold-head[aria-expanded=false]').forEach(b=>b.click())"); p.locator('.calendar-day-note[data-calendar-date="2026-11-17"]').click(); p.wait_for_timeout(300)
    assert top().locator('.calendar-question-groceries').count() == 0, 'a busy day offers no groceries'
    top().locator('button[aria-label^=Close]').first.click(); p.wait_for_timeout(300)
    # Start next week asks about the new week once (each thing once)
    ev('''d19.hand({days:{'2026-11-26':{company:{id:'c2@2026-11-26',name:'Thanksgiving with the cousins',start:'2026-11-26',end:'2026-11-26',guests:null}}}})''')
    assert ev('maybeAskCalendarQuestions()') is False, 'nothing new this week: no window'
    asked = ev('Object.keys(calendarAsked()).length')
    p.clock.set_fixed_time(datetime(2026, 11, 23, 20, tzinfo=timezone.utc)); ev('follow126.home()')
    ev("setNextWeekEmptyDays(mealPlans[0].id,['Friday'],true)"); p.wait_for_timeout(300)
    fri_next = ev("(()=>{const s=previewMealPlanAdvance(null,null,mealPlans[0].id);return calendarDayEntries(s.plan,'Friday',s.entries).length})()")
    assert fri_next == 0, 'Friday empty ahead'
    ev('openStartNextWeek(false)'); p.wait_for_timeout(400)
    p.locator('.start-next-week-dialog button', has_text='Start next week →').last.click(); p.wait_for_timeout(1200)
    assert top().get_attribute('aria-label') == 'Coming up this week', 'Start next week asks about the new week'
    txt = top().inner_text()
    assert 'You have company on Thursday (Thanksgiving with the cousins)' in txt and 'Scale' in txt and 'Company snacks' in txt, txt
    p.screenshot(path=str(OUT / f'{short}-9-after-start.png'))
    assert ev("d19.mealOn('Friday')") == '' and ev("mealPlans[0].pendingNextWeekV1") is None, 'Start next week left Friday empty'
    assert ev("!!underlyingSlotMeal(mealPlans[0],'Friday','@day')"), 'its meal is underneath, so Restore can bring it back'
    top().locator('button[aria-label^=Close]').first.click(); p.wait_for_timeout(300)
    assert ev('maybeAskCalendarQuestions()') is False and ev('Object.keys(calendarAsked()).length') == asked + 1, 'asked once'
    ev('''(()=>{const h=JSON.parse(d19.st().getItem('sharedHandoffV1:taskCalendar'));h.days['2026-11-26'].company.guests=4;d19.st().setItem('sharedHandoffV1:taskCalendar',JSON.stringify(h))})()''')
    assert ev('maybeAskCalendarQuestions()') is True, 'a changed guest count asks again'
    top().locator('button[aria-label^=Close]').first.click(); p.wait_for_timeout(300)
    assert not errors, errors
    c.close()


with sync_playwright() as pw:
    browser = pw.chromium.launch()
    for name in sys.argv[1:] or ['index.html', 'meal-rotation-test.html']:
        run(browser, name)
        print('PASS', name)
    browser.close()
