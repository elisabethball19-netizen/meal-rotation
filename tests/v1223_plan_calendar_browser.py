"""S465, S464 (v1223, Elisabeth 2027-01-01): the month is always open at the top of Plan ahead (one tap = a day, a later one = several, again = none, a day of an
event = that event); food on the Shopping List for a trip or visit that moved later or was deleted is offered to come off. Both app files.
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
    d = p.locator('.plan-ahead-dialog'); field = d.get_by_label('Meal date'); month = d.locator('.plan-ahead-month')
    day = lambda x: month.locator(f'[data-date="{x}"]').click()
    on = lambda: month.locator('[aria-pressed=true]').count()
    names = lambda: ev('()=>planNamesFor(activePlanId)')
    shut = lambda: d.get_by_label('Cancel', exact=True).last.click()
    ev('()=>openPlanAheadDialog()'); p.wait_for_timeout(250)
    assert month.is_visible() and on() == 0 and not d.get_by_label('Open calendar').is_visible(), 'the month is there at once'
    assert d.evaluate('e=>e.scrollWidth<=e.clientWidth+1')
    day('2027-01-12'); assert field.input_value() == 'Tue, Jan 12' and on() == 1, field.input_value()
    day('2027-01-12'); assert field.input_value() == '' and on() == 0, 'again = none'
    day('2027-01-12'); day('2027-01-15'); assert on() == 4 and 'Jan 12' in field.input_value() and 'Jan 15' in field.input_value(), field.input_value()
    d.get_by_label('Name for these days (optional)').fill('Grandma and Grandpa Schneckenburger from Idaho'); p.screenshot(path=str(OUT / f'{short}-days.png'))
    d.get_by_label('Save planned meals').click(); p.wait_for_timeout(300)
    assert sorted(names()) == ['2027-01-12', '2027-01-13', '2027-01-14', '2027-01-15'], names()
    ev('()=>openPlanAheadDialog()'); p.wait_for_timeout(250); p.screenshot(path=str(OUT / f'{short}-open.png'))
    assert month.locator('.is-planned').count() >= 4, 'an event’s days are marked'
    day('2027-01-20'); day('2027-01-08'); assert field.input_value() == 'Fri, Jan 8' and on() == 1, 'an earlier day starts again'
    day('2027-01-14'); assert 'Jan 8' in field.input_value() and 'Jan 14' in field.input_value(); day('2027-01-13'); p.wait_for_timeout(150)
    assert d.get_by_label('Name for these days (optional)').input_value().startswith('Grandma'), 'a day of an event opens it'
    assert not month.is_visible() and d.get_by_label('Open calendar').is_visible(); p.screenshot(path=str(OUT / f'{short}-event.png')); shut(); p.wait_for_timeout(200)
    assert sorted(names()) == ['2027-01-12', '2027-01-13', '2027-01-14', '2027-01-15'], 'X changes nothing'
    ev('()=>openPlanAheadDialog()'); p.wait_for_timeout(200); field.fill('Feb 3'); field.press('Tab'); p.wait_for_timeout(150)
    assert month.locator('[data-date="2027-02-03"][aria-pressed=true]').count() == 1, 'typing a date turns the month to it'; shut(); p.wait_for_timeout(200)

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
    assert card.locator('.spice-mix-tip-text').inner_text() == 'Ball family moved to Tue, Feb 9. Take its snacks off your shopping list?', card.inner_text(); p.screenshot(path=str(OUT / f'{short}-moved.png'))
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
