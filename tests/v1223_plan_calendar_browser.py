"""S465, S464 (v1223, Elisabeth 2027-01-01): the month is always open at the top of Plan ahead (S483: one + opens the window
with the kinds, the days and the recipe search; S485: the month is for looking, a tap on a day shows what is planned there, nothing turns green); food on the Shopping List for a trip or visit that moved later or was deleted is offered to come off. Both app files.
Run: python3 tests/v1223_plan_calendar_browser.py (shots in /tmp/v1223)"""
import json
import sys
import threading
from datetime import datetime, timezone
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from v1165_week_tabs_browser import Quiet, ROOT
OUT = Path('/tmp/v1223'); OUT.mkdir(exist_ok=True)


def run(b, base, name):
    test = name != 'index.html'; errors = []; short = name.split('.')[0]
    c = b.new_context(viewport={'width': 360, 'height': 780}, device_scale_factor=2, is_mobile=True, has_touch=True, service_workers='block', timezone_id='America/Los_Angeles')
    p = c.new_page(); p.set_default_timeout(5000); p.on('pageerror', lambda e: errors.append(str(e)))
    p.clock.install(time=datetime(2027, 1, 1, 19, tzinfo=timezone.utc))
    c.add_init_script("""for(const k of ["","mealRotationTestSandboxV1:"])localStorage.setItem(k+"mealRotationBackupNudgeV1",'{"first":"2026-12-25","asked":"2027-12-31"}')""")
    if test: c.add_init_script("for(const [k,v] of Object.entries(%s))if(localStorage.getItem('mealRotationTestSandboxV1:'+k)===null)localStorage.setItem('mealRotationTestSandboxV1:'+k,v)" % json.dumps(run.sample))
    p.goto(base + name); p.wait_for_timeout(900)
    ev = (lambda code, arg=None: p.evaluate('([s,a])=>inApp(s,a)', [code, arg])) if test else p.evaluate
    if not test: ev('quickStartSampleWeek()'); p.wait_for_timeout(1200); run.sample = ev('captureBackupStorage()')
    no = p.get_by_text('Not now', exact=True)
    if no.count(): no.first.click()
    top = lambda: p.locator('.plan-ahead-dialog').last
    wait = lambda n=200: p.wait_for_timeout(n)
    month = lambda: top().locator('.plan-ahead-month'); field = lambda: top().get_by_label('Meal date'); name_box = lambda: top().get_by_label('Name for these days (optional)')
    day = lambda x: month().locator(f'[data-date="{x}"]').click(); on = lambda: month().locator('[aria-pressed=true],.in-range').count()
    plus = lambda: (top().locator('.plan-ahead-plus').click(), wait()); kind = lambda k: (top().locator(f'.event-kind-choice input[value={k}]').click(), wait(80)); kind_on = lambda: top().locator('.event-kind-choice input:checked').get_attribute('value')
    save = lambda: (top().get_by_label('Save planned meals').click(), wait(300)); shut = lambda: (top().locator('.meal-unified-actions .iconbtn, .meal-unified-actions button').last.click(), wait())
    title = lambda: top().locator('strong').first.inner_text().strip(); shown = lambda: top().locator('.plan-day-section'); windows = lambda: p.locator('.plan-ahead-dialog').count()
    names = lambda: ev('()=>planNamesFor(activePlanId)'); planned = lambda: {x['date']: x.get('name') or x.get('mealId') for x in ev('()=>plannedMealsFor(activePlanId)')}
    shot = lambda n: p.screenshot(path=str(OUT / f'{short}-{n}.png')); LONG = 'Grandma and Grandpa Schneckenburger from Idaho'
    ev('()=>openPlanAheadDialog()'); wait(250)
    assert month().is_visible() and on() == 0 and not shown().is_visible(), 'the month is there at once'
    assert not top().get_by_label('Meal date').count() and not top().locator('.plan-ahead-search').count() and not top().get_by_label('Save planned meals').count(), 'the two boxes are in the window of the +'
    assert top().evaluate('e=>e.scrollWidth<=e.clientWidth+1'); shot('plus')
    dates = lambda t: (field().fill(t), field().press('Tab'), wait(150))
    b1 = top().locator('.plan-ahead-plus').bounding_box(); assert b1['width'] == 44 and b1['x'] + b1['width'] <= 344 and b1['y'] < month().bounding_box()['y'], b1
    day('2027-01-12'); assert on() == 0 and shown().inner_text().lower().split('\n')[-1] == 'nothing planned on this day' and shown().locator('p').evaluate('e=>getComputedStyle(e).textAlign') == 'center', shown().inner_text(); shot('empty-day')
    lines = ev("[...document.querySelectorAll('[data-plan-overview] :is(.plan-day-section,.event-menus,.plan-ahead-section:not(.plan-day-section))')].filter(e=>e.offsetHeight).map(e=>getComputedStyle(e).borderTopWidth)"); assert lines == ['1px', '1px'], lines
    lit = lambda: month().locator('.plan-ahead-day').evaluate_all("x=>x.filter(b=>getComputedStyle(b).backgroundColor==='rgb(211, 232, 220)').map(b=>b.dataset.date).join()")
    day('2027-01-14'); assert on() == 0 and lit() == '2027-01-14' and 'JAN 14' in shown().inner_text().upper(), 'a later day is another day, not a range; S494 it alone is light green'; day('2027-01-14'); assert not shown().is_visible() and lit() == '', 'again hides it'

    # the window of the +: the kinds first, no day filled in
    plus(); assert field().input_value() == ''; dates('Jan 12 to Jan 15'); assert title() == 'Add to the calendar' and windows() == 2 and kind_on() == 'meal' and 'Jan 12' in field().input_value() and 'Jan 15' in field().input_value(), field().input_value()
    spots = [x.bounding_box() for x in top().locator('.event-kind-choice label').all()]; assert len(spots) == 4 and len({round(s['x']) for s in spots}) == 2 and spots[0]['y'] == spots[1]['y'] and spots[2]['y'] == spots[3]['y'], spots
    assert not name_box().count() or not name_box().is_visible(); assert top().evaluate('e=>e.scrollWidth<=e.clientWidth+1'); shot('add-days')
    kind('company'); assert name_box().is_visible(); save(); assert 'Give it a name' in top().inner_text() and windows() == 2, 'an event needs its name'
    name_box().fill(LONG); wait(80); assert kind_on() == 'company'; shot('add-company')
    kind('meal'); assert not name_box().is_visible(); kind('company'); assert name_box().input_value() == LONG, 'a look at Meal keeps the name'
    field().fill('Jan 12 to Jan 16'); field().press('Tab'); wait(150); assert name_box().input_value() == LONG and kind_on() == 'company', 'other days keep the name and the kind'
    save(); assert windows() == 1 and title() == 'Plan ahead' and sorted(names()) == [f'2027-01-{n}' for n in range(12, 17)], names()
    assert ev('n=>savedEventKind(activePlanId,n)', LONG) == 'company'
    assert LONG in top().locator('.plan-ahead-section').last.inner_text() and month().locator('.is-planned').count() >= 5, 'it shows at once'; shot('open')
    assert LONG in shown().inner_text() and shown().locator('h4').inner_text().lower() == 'tue, jan 12', 'the day of what was just added shows'; day('2027-01-12'); assert not shown().is_visible(), 'again hides it'
    day('2027-01-13'); assert LONG in shown().inner_text() and on() == 0 and month().locator('[aria-expanded=true]').count() == 1, 'no green on it'; day('2027-01-16'); assert LONG in shown().inner_text() and on() == 0, 'a later day is not a range'; shot('event-day'); shown().locator('.plan-name-head').click(); wait(); assert title() == 'Edit ' + LONG and top().locator('.event-kind-choice label').evaluate_all('x=>x.filter(e=>!e.hidden).length') == 3; shot('event'); shut()
    plus(); assert title() == 'Add to the calendar' and field().input_value() == '', 'the + is always something new'; shut(); assert windows() == 1 and len(names()) == 5, 'X changes nothing'

    # a meal on one day, by its name; Back; nothing without a day
    plus(); dates('Feb 3'); assert field().input_value() == 'Wed, Feb 3' and kind_on() == 'meal' and top().locator('.plan-ahead-search').is_visible()
    shot('add-meal'); save(); assert windows() == 2 and 'Choose a recipe' in top().inner_text()
    top().locator('.plan-ahead-search').fill('Lasagna night'); wait(); top().get_by_text('Lasagna night').last.click(); wait(80); kind('trip'); assert name_box().is_visible(); kind('meal'); assert 'Lasagna night' in top().locator('.plan-ahead-chosen').inner_text(), 'the meal stays when the kind changes'; save()
    assert planned().get('2027-02-03') == 'Lasagna night' and '2027-02-03' not in names() and windows() == 1 and 'Lasagna night' in shown().inner_text(), planned()
    shot('meal-day'); shown().get_by_label('Show options for Wed, Feb 3').click(); wait(80); assert top().locator('.plan-ahead-actions').count() == 1; shot('meal-open')
    shown().locator('.plan-ahead-actions').get_by_label('Delete').or_(shown().locator('.plan-ahead-actions .iconbtn').last).first.click(); wait(300); assert '2027-02-03' not in planned(), 'a change in the list is saved at once'
    p.locator('.staged-undo-toast .toast-undo').click(); wait(300); assert planned().get('2027-02-03') == 'Lasagna night' and 'Lasagna night' in shown().inner_text(), 'Undo brings it back'
    plus(); assert field().input_value() == ''; save(); assert 'Choose a day' in top().inner_text(); p.go_back(); wait(300); assert windows() == 1 and title() == 'Plan ahead', 'Back closes only the window of the +'
    # several days of meals, then other days: nothing is left behind on the old ones
    plus(); dates('Feb 10 to Feb 12'); top().locator('.plan-suggest', has_text='Suggest the rest').click(); wait(150); assert top().locator('.plan-span-row').count() == 3
    field().fill('Feb 20 to Feb 21'); field().press('Tab'); wait(150); save(); now = planned(); assert not {d for d in now if '2027-02-10' <= d <= '2027-02-12'} and len({d for d in now if d in ('2027-02-20', '2027-02-21')}) == 2, now
    shut(); assert windows() == 0
    ev('()=>document.getElementById("undo").click()'); wait(300); assert '2027-02-20' not in planned(), 'one Undo takes the days back'

    # the food of a visit that moved
    hand = lambda days, **more: ev('h=>localStorage.setItem("sharedHandoffV1:taskCalendar",h)' if not test else 'h=>testStorage.setItem("sharedHandoffV1:taskCalendar",h)', json.dumps({'app': 'task-planner', 'version': 1, 'writtenAt': '2027-01-01T19:00:00.000Z', 'today': '2027-01-01', 'from': '2026-12-25', 'to': '2027-03-05', 'household': 4, 'packingFood': [], 'days': days, **more}))
    visit = lambda start, i='b1', nm='Ball family': {start: {'company': {'id': f'{i}@{start}', 'name': nm, 'start': start, 'end': start, 'guests': 5}}}
    items = lambda: [(i['text'], (i.get('event') or {}).get('id')) for i in ev('()=>manualGroceryItems()')]
    seed = lambda: ev('''()=>{saveManualGroceryItems([{id:'a',text:'Chips',checked:false,event:{kind:'company',id:'b1@2027-01-08',name:'Ball family'}},{id:'b',text:'Oreos',checked:true,event:{kind:'company',id:'b1@2027-01-08',name:'Ball family'}},{id:'c',text:'Milk',checked:false}]);saveEventNoticeAnswers({'company|b1@2027-01-08':{at:new Date().toISOString(),name:'Ball family',food:[],decided:['chips','oreos'],on:[],off:[],open:false}})}''')
    def shop():
        p.get_by_role('button', name='Groceries', exact=True).last.click(); p.wait_for_timeout(300)
    card = p.locator('.moved-food-notice')
    hand(visit('2027-01-08')); seed(); shop(); assert card.count() == 0, 'still on its date'
    hand(visit('2027-02-09')); shop(); assert card.count() == 1, 'moved to next month'
    assert card.locator('.spice-mix-tip-text').inner_text() == 'Ball family moved to Tue, Feb 9. Take company snacks off your shopping list?', card.inner_text(); p.screenshot(path=str(OUT / f'{short}-moved.png'))
    card.get_by_label('Take the snacks').click(); p.wait_for_timeout(250); assert items() == [('Oreos', 'b1@2027-01-08'), ('Milk', None)] and card.count() == 0, items()
    p.locator('#undo').dispatch_event('click'); p.wait_for_timeout(300); assert len(items()) == 3 and card.count() == 1, 'Undo'
    card.get_by_label('Keep the snacks').click(); p.wait_for_timeout(250); assert len(items()) == 3 and card.count() == 0; shop(); assert card.count() == 0, 'X keeps them, for good'
    seed(); hand(visit('2027-01-10')); shop(); assert card.count() == 0 and items()[0] == ('Chips', 'b1@2027-01-10'), ('a few days later: the same snacks, for the new date', items())
    assert p.locator('.event-notice').count() == 0, 'and no new question'
    seed(); hand(visit('2027-01-08', 'b1', 'The Ball family')); shop(); assert ev('()=>manualGroceryItems()[0].event.name') == 'The Ball family' and card.count() == 0, 'a new name'
    seed(); hand({}); shop(); assert 'is no longer coming up' in card.inner_text(), 'deleted'
    seed(); hand(visit('2027-02-09', 'new2')); shop(); assert 'moved to Tue, Feb 9' in card.inner_text(), 'made again under the same name'
    seed(); hand({**visit('2027-02-09', 'x9', 'Someone else')}); shop(); assert 'no longer coming up' in card.inner_text()
    p.clock.set_fixed_time(datetime(2027, 1, 9, 19, tzinfo=timezone.utc)); seed(); hand({}); shop(); assert card.count() == 0, 'a visit that is over asks nothing'
    ev('()=>localStorage.removeItem("sharedHandoffV1:taskCalendar")' if not test else '()=>testStorage.removeItem("sharedHandoffV1:taskCalendar")'); shop(); assert card.count() == 0
    c.close(); assert not errors, errors; print('PASS', name)


if __name__ == '__main__':
    server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(ROOT))); threading.Thread(target=server.serve_forever, daemon=True).start()
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for name in ('index.html', 'meal-rotation-test.html'): run(b, f'http://127.0.0.1:{server.server_port}/', name)
        b.close()
