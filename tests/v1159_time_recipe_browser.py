"""O54 (v1159): time a recipe with no prep or cook time. Both app files at 360px: which recipes get the offer, Yes / Not now / Never, prep then cook,
one missing time, closing and reloading, two at once, the times window (minutes, totals, 0, blank, wrong text, trash and Undo, Back), Undo after saving, copies in other groups,
split view, the icon on the lists, the Settings switch and its X, a full phone, damaged data.   Run: python3 tests/v1159_time_recipe_browser.py (shots in /tmp/v1159)"""
import json, os, threading
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT = Path(__file__).resolve().parents[1]; OUT = Path('/tmp/v1159'); OUT.mkdir(exist_ok=True)
src = (ROOT / 'tests/v1069_recipe_options_browser.py').read_text(); scope = {'__file__': __file__}
exec(src[src.index('import json'):src.index('def run(')], scope); Quiet = scope['Quiet']
LONG = 'Slow-cooker beef stew with root vegetables and a very long name that wraps'
SEED = '''()=>{const add=(id,name,x={})=>meals.push({...JSON.parse(JSON.stringify(meals[0])),id,name,cat:meals[0].cat,rotation:true,recipeStatus:'rotation',linkGroup:undefined,linkedMealIds:[],prep:'',cook:'',total:'',servings:4,ingredients:['1 lb beef','2 carrots'],instructions:[{type:'step',text:'Chop the carrots.'},{type:'step',text:'Simmer for 20 minutes.'}],...x});
 add(901,%s);add(902,'Baked ziti',{prep:'15'});add(903,'Pork chops',{cook:'20'});add(904,'Paused pie',{prep:'10',total:'45'});add(905,'Shrimp tacos',{prep:'0',cook:'12'});
 add(906,'Bread',{total:'180'});add(907,'Shared soup',{linkGroup:'lg1'});add(908,'Shared soup',{linkGroup:'lg1',cat:cats.find(c=>c!==meals[0].cat)});add(909,'Mix',{spiceMix:true});add(910,'Salad');persist();renderList()}''' % json.dumps(LONG)


def run(b, base, name, sample):
    tag = name.split('.')[0]; test = name != 'index.html'; errors = []; store = 'testStorage' if test else 'localStorage'
    c = b.new_context(viewport={'width': 360, 'height': 740}, device_scale_factor=2, is_mobile=True, has_touch=True, service_workers='block')
    if sample: c.add_init_script("for(const [k,v] of Object.entries(%s))if(localStorage.getItem('mealRotationTestSandboxV1:'+k)===null)localStorage.setItem('mealRotationTestSandboxV1:'+k,v)" % json.dumps(sample))
    p = c.new_page(); p.set_default_timeout(6000); p.on('pageerror', lambda e: errors.append(str(e))); p.clock.install(time='2026-12-30T17:00:00-08:00')
    p.goto(base + name); p.clock.run_for(1500)
    ev = (lambda code, arg=None: p.evaluate('([s,a])=>inApp(s,a)', [code, arg])) if test else p.evaluate
    def wait(ms=500): p.clock.run_for(ms); p.wait_for_timeout(60)
    if not test: ev('quickStartSampleWeek()'); wait(1500); sample = ev('captureBackupStorage()')
    no = p.get_by_text('Not now', exact=True)
    if no.count(): no.first.click()
    wait(); ev(SEED); wait(300)
    shot = lambda label: p.screenshot(path=str(OUT / f'{tag}-{label}.png'))
    times = lambda i: ev("i=>{const m=meals.find(m=>m.id===i);return [m.prep??'',m.cook??'',m.total??'']}", i)
    offer = p.locator('.recipe-time-offer'); bar = p.locator('.recipe-time-bar'); again = p.locator('.recipe-time-again'); sheet = p.locator('.recipe-time-dialog'); field = lambda k: sheet.locator(f'[data-time={k}]')
    def view(i):
        if ev('()=>!!recipeViewer'): ev('()=>{closeRecipeViewer()}'); wait()
        ev('i=>{openSavedMealRecipe(meals.find(m=>m.id===i),null,null)}', i); wait()
    def tap(where, label): where.get_by_role('button', name=label, exact=True).click(); wait(400)
    def back(): p.go_back(); wait()
    clear = lambda: ev("()=>{const [a,b]=['.recipe-time-words>*','.recipe-time-bar button'].map(q=>[...document.querySelectorAll(q)].map(e=>e.getBoundingClientRect()));return a.every(x=>b.every(y=>x.right<=y.left))}")
    fits = lambda: clear() and ev("()=>document.querySelector('#recipeViewer').scrollWidth<=360&&[...document.querySelectorAll('.recipe-time-bar *,.recipe-time-offer *,.recipe-time-dialog *')].every(e=>{const r=e.getBoundingClientRect();return r.left>=0&&r.right<=360.5})")

    # who gets the offer, and its words
    for i, text in ((901, 'No prep or cook time yet. Time it?'), (902, 'No cook time yet. Time it?'), (903, 'No prep time yet. Time it?'), (906, 'No prep or cook time yet. Time it?'), (904, None), (905, None), (909, None)):
        view(i); assert (offer.locator('p').inner_text() if offer.count() else None) == text, i; assert not bar.count() and not again.count()
    view(901); shot('1-offer'); assert fits(); p.get_by_label('Show recipe tools').click(); wait(); shot('1-offer-tools'); assert fits()

    # prep, then cook, across a closed recipe, a reload and a step timer
    view(901); tap(offer, 'Yes'); assert not offer.count() and bar.inner_text().split() [:2] == ['Prep', '0:00'], bar.inner_text()
    wait(754_000); assert '12:34' in bar.inner_text(), bar.inner_text(); shot('2-prep'); assert fits()
    # pause: stands still, also closed and reloaded; Done and its X leave it paused; play goes on from there
    hold = lambda label: (bar.get_by_role('button', name=label, exact=True).click(), wait(200))
    hold('Pause timing'); wait(600_000); assert '12:34' in bar.inner_text(), bar.inner_text(); shot('2-paused'); assert fits()
    tap(bar, 'Done'); assert field('prep').input_value() == '13m' and sheet.locator('button').count() == 3; sheet.get_by_label('Close and go back to timing').click(); wait(5000); assert not sheet.count() and '12:34' in bar.inner_text()
    p.reload(); p.clock.run_for(1500); wait(); view(901); assert '12:34' in bar.inner_text(); hold('Resume timing'); wait(2000); assert '12:3' in bar.inner_text() and '12:34' not in bar.inner_text()
    ev("()=>{closeRecipeViewer()}"); wait(); icon = p.locator('#list [data-timer-status=timing]')
    p.reload(); p.clock.run_for(1500); wait(); view(901); assert bar.count() == 1 and '12:' in bar.inner_text(), bar.inner_text()
    p.locator('.recipe-step-timer').click(); wait(); tap(p.locator('.recipe-timer-dialog'), 'Start timer: 20 min, simmer for 20 min') if p.locator('.cooking-duration-end').count() else None
    assert p.locator('.recipe-timer-strip').count() == 1 and bar.count() == 1; shot('2-with-step-timer'); assert fits(); ev('()=>cancelCookingTimer()'); wait()
    hold('Pause timing'); tap(bar, 'Start cooking'); assert bar.inner_text().split()[:2] == ['Cook', '0:00'], bar.inner_text(); assert bar.get_by_label('Pause timing').count() == 1; assert not bar.get_by_text('Start cooking').count()
    wait(3_725_000); assert '1:02:0' in bar.inner_text(), bar.inner_text(); shot('3-cook'); assert fits(); hold('Pause timing'); wait(60_000); shot('3-cook-paused')
    tap(bar, 'Done'); assert (field('prep').input_value(), field('cook').input_value(), field('total').input_value()) == ('13m', '1h 2m', '1h 15m'); shot('4-times'); assert fits()
    back(); assert not sheet.count() and bar.count() == 1 and times(901) == ['', '', '']                                       # Back: still running
    tap(bar, 'Done'); field('prep').fill('9'); field('cook').fill('1 hr 5'); wait(100)
    field('cook').fill('nope'); sheet.get_by_label('Save times').click(); wait(); assert 'Enter a time' in sheet.inner_text() and times(901) == ['', '', '']; shot('4-error')
    field('cook').fill('1 hr 5 min'); assert field('total').input_value() == '1h 14m'; sheet.get_by_label('Save times').click(); wait()
    assert times(901) == ['9', '65', '74'] and not sheet.count() and not bar.count() and not offer.count() and not again.count() and ev('()=>!!recipeViewer'), times(901)
    ev("()=>{closeRecipeViewer()}"); wait(); assert not icon.count(); ev("()=>document.getElementById('undo').click()"); wait(); assert times(901) == ['', '', '']; view(901); assert offer.count() == 1

    # opened from a planned day: closed, the card shows a small timer; a tap reopens that day's recipe with its ticked step
    ev("()=>{closeRecipeViewer();showTop=true;const m=meals.find(x=>x.id===recipePlanEntries(activePlanId).find(e=>e.meal.id<900&&!e.linkedTo).meal.id);assignSharedRecipeFields(m,{prep:'',cook:'',total:'',instructions:[{type:'step',text:'Chop.'}]});persist();render()}"); wait()
    planned = ev("()=>recipePlanEntries(activePlanId).find(e=>e.meal.id<900&&!e.linkedTo).meal.id"); ev("i=>{const e=recipePlanEntries(activePlanId).find(e=>e.meal.id===i);openSavedMealRecipe(e.meal,cookingContext(activePlanId,e.day,e.cat,e.meal,e.linkedTo))}", planned); wait()
    p.locator('.recipe-viewer-steps .cooking-item').first.click(); wait(); tap(offer, 'Yes'); wait(5000); back(); assert icon.count() == 1, icon.count(); icon.scroll_into_view_if_needed(); shot('5-card'); icon.click(); wait()
    assert '0:0' in bar.inner_text() and p.locator('.recipe-viewer-steps .cooking-complete').count() == 1 and ev('()=>!!recipeViewer.context'); tap(bar, 'Done'); sheet.get_by_label('Delete this timing').click(); wait(); back(); assert not icon.count()

    # Not now: a small icon, kept after a reload; it brings the offer back
    view(901); tap(offer, 'Not now'); assert not offer.count() and again.count() == 2; ev("()=>document.getElementById('aiToast')?.remove()"); shot('5-not-now'); assert fits()
    view(910); assert offer.count() == 1; p.reload(); p.clock.run_for(1500); wait(); view(901); assert not offer.count()
    p.get_by_label('Show recipe tools').click(); wait(); assert p.locator('.recipe-time-again:visible').count() == 1; shot('5-not-now-tools'); p.locator('.recipe-time-again:visible').click(); wait(); assert offer.count() == 1 and not again.count()

    # only one missing: cook waits for Start cooking, prep has no Start cooking; what was saved stays
    view(902); tap(offer, 'Yes'); assert 'Tap when it starts cooking' in bar.inner_text() and not bar.get_by_text('Done').count(); shot('6-cook-only'); assert fits()
    bar.get_by_label('Don’t time it').click(); wait(); assert offer.count() == 1; tap(offer, 'Yes'); wait(600_000); tap(bar, 'Start cooking'); wait(1_500_000); tap(bar, 'Done')
    assert not field('prep').count() and field('cook').input_value() == '25m' and field('total').input_value() == '40m'; sheet.get_by_label('Save times').click(); wait(); assert times(902) == ['15', '25', '40']
    view(903); tap(offer, 'Yes'); assert not bar.get_by_text('Start cooking').count(); wait(5000); tap(bar, 'Done'); assert field('prep').input_value() == '1m' and not field('cook').count() and field('total').input_value() == '21m'
    sheet.get_by_label('Save times').click(); wait(); assert times(903) == ['1', '20', '21']

    # a longer saved total (resting) stays, and can be changed
    view(906); tap(offer, 'Yes'); wait(600_000); tap(bar, 'Start cooking'); wait(1_800_000); tap(bar, 'Done'); assert field('total').input_value() == '3h'; field('total').fill('150'); field('prep').fill('12'); assert field('total').input_value() == '2h 30m'
    sheet.get_by_label('Save times').click(); wait(); assert times(906) == ['12', '30', '150'], times(906)

    # only prep timed on a recipe with an old total: its cook time still counts as missing until it is timed
    ev("()=>{Object.assign(meals.find(m=>m.id===906),{prep:'',cook:'',total:'20'});persist()}"); view(906); tap(offer, 'Yes'); wait(300_000); tap(bar, 'Done'); assert field('total').input_value() == '20m'; sheet.get_by_label('Save times').click(); wait(); assert times(906) == ['5', '', '20'] and again.count() == 2
    p.locator('.recipe-time-again:visible').click(); wait(); assert 'No cook time yet' in offer.inner_text(); tap(offer, 'Yes'); tap(bar, 'Start cooking'); wait(600_000); tap(bar, 'Done'); sheet.get_by_label('Save times').click(); wait(); assert times(906) == ['5', '10', '20'] and not again.count() and not offer.count()

    # nothing cooked: 0 is an answer; blank leaves the icon and no total
    view(910); tap(offer, 'Yes'); wait(300_000); tap(bar, 'Done'); assert 'No cooking? Enter 0' in sheet.inner_text() and field('cook').input_value() == '' and field('total').input_value() == ''; shot('7-no-cook'); assert fits()
    sheet.get_by_label('Save times').click(); wait(); assert times(910) == ['5', '', ''] and again.count() == 2
    p.locator('.recipe-time-again:visible').click(); wait(); assert 'No cook time yet' in offer.inner_text(); ev("()=>document.getElementById('undo').click()"); wait(); view(910); tap(offer, 'Yes'); wait(300_000); tap(bar, 'Done'); field('cook').fill('0'); assert field('total').input_value() == '5m'
    sheet.get_by_label('Save times').click(); wait(); assert times(910) == ['5', '0', '5'] and not offer.count() and not again.count()

    # a recipe in two groups is one recipe; two recipes at once; trash and its Undo
    view(907); tap(offer, 'Yes'); wait(60_000); view(908); assert '1:0' in bar.inner_text(), bar.inner_text(); view(901); tap(offer, 'Yes'); wait(60_000); assert '1:0' in bar.inner_text(); view(908); assert '2:0' in bar.inner_text()
    tap(bar, 'Done'); sheet.get_by_label('Delete this timing').click(); wait(); assert offer.count() == 1 and not bar.count(); p.locator('#aiToast').get_by_text('Undo').click(); wait(); assert '2:0' in bar.inner_text()
    tap(bar, 'Start cooking'); wait(120_000); tap(bar, 'Done'); sheet.get_by_label('Save times').click(); wait(); assert times(907) == times(908) == ['2', '2', '4'], (times(907), times(908))
    view(901); assert bar.count() == 1

    # split view, and large text
    p.get_by_label('Show recipe tools').click(); wait(); p.get_by_label('Split View').click(); wait(); shot('8-split-running'); assert fits(); ev("()=>{changeRecipeTiming(s=>{s.running={}});refreshRecipeTiming()}"); wait(); shot('8-split-offer'); assert fits()
    p.get_by_label('Full View').click(); wait(); ev("()=>{mealTextSize='extra';applyMealTextSize()}"); view(901); shot('9-large-offer'); assert fits(); tap(offer, 'Yes'); wait(4_000_000); shot('9-large-bar'); assert fits(); tap(bar, 'Done'); shot('9-large-times'); assert fits(); sheet.get_by_label('Delete this timing').click(); wait(); ev("()=>{mealTextSize='normal';applyMealTextSize()}")

    # Never: nowhere again, said once, back on in Settings; its X puts the switch back
    view(901); tap(offer, 'Never'); assert 'Settings > Display' in p.locator('#aiToast').inner_text() and not offer.count(); shot('10-never'); view(906); view(910); view(901); assert not offer.count() and not again.count()
    ev("()=>{closeRecipeViewer()}"); wait(); ev("()=>{showTop=true;render()}"); wait()
    ask = lambda: ev('()=>readRecipeTiming().ask')
    def settings(close):
        p.locator('#settings').click(); wait(); box = p.locator('details[data-settings-group=display]')
        if box.get_attribute('open') is None: box.locator('>summary').click(); wait()
        sub = p.locator('details[data-display-section=general]')
        if sub.get_attribute('open') is None: sub.locator('>summary').click(); wait()
        row = sub.locator('label', has_text='Offer to time recipes'); row.scroll_into_view_if_needed(); assert not row.locator('input').is_checked(); row.click(); wait(200); assert ask(); shot('11-settings')
        p.locator('.settings-footer:visible').get_by_label(close).first.click(); wait(800)
    settings('Cancel'); assert ask() is False; settings('Save settings'); assert ask() is True; view(901); assert offer.count() == 1

    # damaged data and a full phone don't break the page
    for raw in ('{bad', '[]', 'null', '{"running":{"901":{"id":5}},"later":3}', '{"running":{"901":{"id":"901","parts":["x"],"phase":"prep","at":1}}}'):
        ev('raw=>{%s.setItem(RECIPE_TIMING_KEY,raw)}' % store, raw); view(901); assert offer.count() == 1, raw
    if not test:
        ev("()=>{const real=Storage.prototype.setItem;Storage.prototype.setItem=function(k,v){if(k===RECIPE_TIMING_KEY)throw Error('full');return real.call(this,k,v)}}"); tap(offer, 'Yes'); wait(3000); assert '0:03' in bar.inner_text(), bar.inner_text()
    assert not errors, errors; c.close(); print('PASS', name, 'O54', flush=True); return sample


if __name__ == '__main__':
    server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(ROOT))); threading.Thread(target=server.serve_forever, daemon=True).start()
    path = next((x for x in ('/usr/bin/chromium', '/opt/pw-browsers/chromium') if os.path.exists(x)), None)
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=path, args=['--no-sandbox']); s = None
        for n in ('index.html', 'meal-rotation-test.html'): s = run(b, f'http://127.0.0.1:{server.server_port}/', n, s)
        b.close()
