"""v961 (S267-S276, v962, v964): what pressing every button turned up. Both app files at 360px.
Phone Back closes a pop-up on every page, Settings and a recipe's own settings, and leaves no spent steps; Bad leftovers on a night's own meal with an 'Also cook' recipe; Next week matches Start next week;
grocery wording; setup's suggested
nights; a Leftovers night during a trip or a busy day. (S267, a Meal Groups section staying in place, is in sticky_sections.)
Run: python3 tests/v961_button_pass_browser.py [index.html|meal-rotation-test.html] (360px shots in /tmp/v961)"""
import json
import sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import v956_bulk_cooking_browser as bulk
sb = bulk.sb
OUT = Path('/tmp/v961'); OUT.mkdir(exist_ok=True)
sb.fixture.HOOK += r'''window.bp={x:src=>eval(src),share:days=>(typeof testStorage!=='undefined'?testStorage:localStorage).setItem('sharedHandoffV1:taskCalendar',JSON.stringify({app:'task-planner',version:1,at:Date.now(),days}))};'''


def run(b, name):
    tag = name.split('.')[0]; c, p, errors, _ = sb.open_page(b, name); p.set_viewport_size({'width': 360, 'height': 780}); p.set_default_timeout(5000)
    ev = p.evaluate; now = lambda: ev('bk.now()'); wait = lambda ms=350: p.wait_for_timeout(ms); x = lambda code: ev('s=>bp.x(s)', code)
    pop = lambda: p.locator('[aria-modal=true]').count()
    tap = lambda n: (p.get_by_role('button', name=n, exact=True).last.click(), wait(500))
    back = lambda: (ev('()=>window.history.back()'), wait(500))
    step = lambda: ev('()=>!!(window.history.state&&window.history.state.mealRotationGroupDialog)')
    ev('bk.seed()'); wait()
    # S276: Back closes the pop-up and stays on the page; closing it with its X leaves nothing behind
    for page in ('Meals', 'Groceries', 'Meal Groups'):
        if page != 'Meals': tap(page)
        title = p.title(); shown = p.locator('h1,h2').first.inner_text()
        for opener in ('Help and gestures', 'Plan ahead') if page == 'Meals' else ('Help and gestures',):
            tap(opener); assert pop() and step(), (page, opener); back(); assert not pop() and not step() and p.locator('h1,h2').first.inner_text() == shown and p.title() == title, (page, opener)
            tap(opener); tap('Close') if opener.startswith('Help') else tap('Cancel'); assert not pop() and not step(), (page, opener)
    # S274: Back closes Settings (asking when something changed), and a tap on another page from Settings leaves no spent step
    tap('Meals')
    opened = lambda: p.locator('#settingsPanel').is_visible(); switch = "[...document.querySelectorAll('#settingsPanel label')].find(x=>/last cooked/i.test(x.textContent)&&x.querySelector('input')).querySelector('input')"
    cooked = lambda: x('showLastCooked')
    tap('Settings and backups'); assert opened() and step(); back(); assert not opened() and not step() and p.locator('.plan-meal-card').count() == 7
    was = cooked(); tap('Settings and backups'); ev(switch + '.click()'); wait(); back(); assert opened() and 'Save settings changes?' in p.locator('[aria-modal=true]').last.inner_text()
    back(); wait(); assert not opened() and not pop() and not step() and cooked() is was
    tap('Settings and backups'); ev(switch + '.click()'); wait(); back(); p.locator('[aria-modal=true] button').first.click(); wait(600); assert not opened() and not step() and cooked() is not was, cooked()
    tap('Settings and backups'); tap('Groceries'); assert not opened() and not step(); back(); assert p.locator('.plan-meal-card').count() == 7 and not step()
    # ... and the settings inside an open recipe, before the recipe itself
    ev("bp.x(\"openRecipeViewer(meals[0],{},null)\")"); wait(600)
    ev("document.querySelector('#recipeViewer [aria-controls=recipeViewerSettings]').click()"); wait(); inner = p.locator('#recipeViewerSettings'); assert inner.is_visible(); back(); assert not inner.is_visible() and p.locator('#recipeViewer').count() == 1; back(); assert p.locator('#recipeViewer').count() == 0
    # S268: the 'Also cook' recipe never takes over the night's own meal
    ev('bk.seed()'); ev("bk.set({Monday:'Rice',Thursday:'Soup'})"); wait(); saved = now(); own, extra = [r[0] for r in saved['cooks']['Thursday']]
    ident = lambda n: {'Rice': 0, 'Soup': 5}[n.split()[0]] + 'ABCDE'.index(n.split()[1]) + 1
    for r in (own, extra):
        depth = ev('bk.depth()'); ev('i=>bk.mark(i,true)', ident(r)); wait(); assert now() == saved, (r, now(), saved)
        p.locator('.serving-undo-toast .toast-undo').click(); wait(500); assert now() == saved and not ev('i=>bk.bad(i)', ident(r)) and ev('bk.depth()') == depth
    assert ev('bk.next()') == (nxt := ev('bk.next()')) and ev('bk.roll()') == nxt
    # S269: wording
    def lines(*items):
        return x("(()=>{const one=(line,i)=>({line,id:'t'+i,mealName:'M'+i,baseKey:'b'+i,checkKeys:['k'+i],recipeId:i});return [...getMasterGroceryItems(%s.map(one)).values()].map(v=>v.line)})()" % json.dumps(items))
    assert lines('1/2 cup salsa') == ['½ cup salsa'] and lines('1 cup salsa', '1 cup salsa') == ['2 cups salsa'], lines('1/2 cup salsa')
    assert lines('2 onion', '3 onion') == ['5 onions'] and lines('1 onion') == ['1 onion'] and lines('1 potato', '1 potato') == ['2 potatoes'], lines('2 onion', '3 onion')
    # S275: a container or count word follows its amount, in recipes and on the list; '1 box' and '2 boxes' share a row
    scaled = lambda line, by: x('scaleRecipeIngredient(%s,%s)' % (json.dumps(line), by))
    for line, by, want in (('1 bag dinner rolls', 3, '3 bags dinner rolls'), ('1 (14 oz) can beans', 2, '2 (14 oz) cans beans'), ('2 loaves bread', .5, '1 loaf bread'), ('2 cans beans', 1, '2 cans beans'),
                           ('1 canned tomato', 2, '2 canned tomato'), ('1/2 can milk', 2, '1 can milk'), ('1 cup rice', 2, '2 cups rice')): assert scaled(line, by) == want, (line, by, scaled(line, by))
    assert lines('1 bag rolls', '1 bag rolls') == ['2 bags rolls'] and lines('1 box pasta', '2 boxes pasta') == ['3 boxes pasta'] and lines('1 can beans') == ['1 can beans'], lines('1 box pasta', '2 boxes pasta')
    # S273: a new recipe closed without saving (Cancel, Delete, Back) leaves no Undo step, and Redo still works; a saved one keeps its step
    ev('bk.seed()'); ev("bk.empty('Wednesday')"); wait(); p.locator('#undo').click(); wait(); depth, names = ev('bk.depth()'), x('meals.map(m=>m.name).join()')
    for how in ('Cancel', 'Delete', 'Back'):
        x("addRecipeToGroup('Rice')"); wait(500); assert x('editId') is not None and ev('bk.depth()') == depth + 1
        if how == 'Back': back()
        else: p.locator('#' + how.lower()).evaluate('e=>{e.click()}')
        wait(500)
        if pop(): p.locator('[aria-modal=true] button').first.click(); wait(500)
        assert x('editId') is None and ev('bk.depth()') == depth and x('meals.map(m=>m.name).join()') == names and x('redoHistory.length') == 1, (how, ev('bk.depth()'), depth, x('redoHistory.length'))
    x("addRecipeToGroup('Rice')"); wait(500); p.locator('#name').fill('New one'); p.locator('#save').evaluate('e=>{e.click()}'); wait(700); assert 'New one' in x('meals.map(m=>m.name).join()') and ev('bk.depth()') > depth and x('redoHistory.length') == 0
    # S277: a day that takes turns skips a group with no recipes (it stopped Start next week), also when it is the current one, paused or deleted
    ev('bk.seed()'); x("cats.push('Lunch','Snacks'),persist()")
    turn = lambda: x("mealPlans[0].weekdayCategories.Tuesday.join()"); start = lambda: (x("advanceMealPlanWeek(null,false,false,null,null,false)&&0"), wait(200))
    for groups, want in ((['Lunch', 'Rice'], ['Rice', 'Rice']), (['Rice', 'Lunch'], ['Rice', 'Rice']), (['Lunch', 'Snacks'], ['Lunch', 'Lunch'])):
        x("applyDayGroupSequence('Tuesday',%s.map(c=>groupIdentity(c,true)))" % json.dumps(groups)); assert x('sequenceProblem(mealPlans[0])') == ''
        got = []
        for _ in want: start(); got.append(turn())
        assert got == want, (groups, got)
    x("applyDayGroupSequence('Tuesday',['Lunch','Rice','Soup'].map(c=>groupIdentity(c,true)))"); seen = set()
    for _ in range(4): start(); seen.add(turn())
    assert seen == {'Rice', 'Soup'}, seen
    x("applyDayGroupSequence('Tuesday',['Snacks','Rice'].map(c=>groupIdentity(c,true)))"); x("(cats=cats.filter(c=>c!=='Snacks'),mealPlans[0].weekdayCategories.Tuesday=[],weekdayCategories.Tuesday=[],persist())"); start(); assert turn() == 'Rice', turn()
    # S270: with 'Eat leftovers' on the other nights, setup gives the Leftovers group no cooking night of its own
    for eat, want in ((True, False), (False, True)):
        got = x("(()=>{resetObFlow();obFlow.nights=new Set(['Monday','Thursday']);obFlow.themes=new Set(['Soup','Leftovers']);obFlow.leftovers=%s;obChooseNights();const r=Object.fromEntries(obFlow.picks);obFlow=null;return r})()" % json.dumps(eat)); assert ('Leftovers' in got) is want, (eat, got)
    # S271: a trip over Leftovers nights
    ev('bk.seed()'); ev("bk.set({Monday:'Rice',Thursday:'Soup'})"); wait()
    trip = {'trip': {'id': 't1@2026-11-19', 'name': 'Lake trip', 'start': '2026-11-19', 'end': '2026-11-20'}}
    ev('d=>bp.share(d)', {'2026-11-18': {'busy': ['Long errand']}, '2026-11-19': trip, '2026-11-20': trip}); ev('bk.show()'); wait(); saved = now(); depth = ev('bk.depth()')
    card = lambda d: p.locator('.plan-meal-card[data-schedule-day=%s]' % d); note = lambda d: (card(d).locator('.calendar-day-note').first.click(), wait(450)); text = lambda: p.locator('[aria-modal=true]').last.inner_text()
    note('Friday'); assert 'Nothing is planned' not in text() and 'Leave the whole trip empty' in text(), text(); p.screenshot(path=OUT / (tag + '-trip.png'))
    tap('Leave Friday empty'); w = now(); assert w['nights']['Friday'] == 'skipped' and w['nights']['Saturday'] != 'skipped' and ev('bk.depth()') == depth + 1, w
    note('Friday'); assert 'Nothing is planned' not in text(); tap('Restore Friday’s meal'); assert now() == saved, now()
    note('Friday'); tap('Leave the whole trip empty'); w = now(); assert w['nights']['Friday'] == 'skipped' and w['cooks'].get('Thursday', []) == [], w
    note('Friday'); tap('Restore the whole trip’s meals'); assert now() == saved, now()
    for _ in range(4): p.locator('#undo').click(); wait()
    assert now() == saved and ev('bk.depth()') == depth
    note('Wednesday'); assert 'already an easy dinner' in text() and p.locator('[aria-modal=true]').get_by_role('button', name='Easy meal').count() == 0, text(); p.screenshot(path=OUT / (tag + '-busy.png')); back(); assert not pop() and now() == saved
    assert not errors, errors; print('PASS', name); c.close()


if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for n in (sys.argv[1:] or ['index.html', 'meal-rotation-test.html']): run(b, n)
        b.close()
