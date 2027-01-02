"""S514 (Elisabeth 2027-01-01; before: S512, S513): making spice mixes is one row on the To-Do card, for mixes that run low and ones never made, instead of questions on the
Shopping List. Both app files: the days it shows, its words, skipping it, choosing several (one yes for all, one Undo), everything at home, Smorgas Chored's word about it, the
switch in Settings > Display > Recipe to-dos, the Shopping day setting. Made-up recipes only.
Run: python3 tests/s514_mix_todo_browser.py [index.html|meal-rotation-test.html]  (360px shots in /tmp/s514)"""
import sys, json; from pathlib import Path; sys.path.insert(0, str(Path(__file__).parent))
from datetime import datetime, timezone
from playwright.sync_api import sync_playwright
import o19_mix_stock_browser as ms
fm, sb = ms.fm, ms.sb; OUT = Path('/tmp/s514'); OUT.mkdir(parents=True, exist_ok=True)
sb.fixture.HOOK += r'''window.s514={run:code=>eval(code)};'''
LONG = ms.NAME; A, B, C, D = 'Shrimp Taco Mix', 'Lemon Herb Mix', 'Everyday Rub', 'Curry Powder Mix'


def run(b, name):
    c, p, errors, prefix = sb.open_page(b, name); p.set_viewport_size({'width': 360, 'height': 780}); p.set_default_timeout(8000); wait = p.wait_for_timeout; test = 'test' in name
    ev = lambda code: p.evaluate('c=>s514.run(c)', code.replace('localStorage', 'testStorage') if test else code)
    shot = lambda s: p.screenshot(path=str(OUT / (name.split('.')[0] + '-' + s + '.png')))
    # The week starts on Tuesday the 17th; shopping is on its first day.
    day = lambda d, h=20: p.clock.set_fixed_time(datetime(2026, 11, d, h, tzinfo=timezone.utc))
    for n, s, mix in [(LONG, 'chili powder', A), ('Lemon Cod', 'dried oregano', B), ('Sheet Pan Chicken', 'smoked paprika', C), ('Chickpea Curry', 'ground turmeric', D)]:
        p.evaluate('o=>mixT.add(o)', {'name': n, 'ingredients': ['1 lb ' + n.split()[1].lower(), '1 tsp ' + s, '1 tsp ground cumin', '½ tsp garlic powder', '½ tsp salt'], 'instructions': fm.STEP('Toss with the ' + s + ', cumin, garlic powder and salt.')}); ev('mixT.saveRaw(%r,%r)' % (n, mix))
    assert ev('meals.filter(m=>m.spiceMix).length') == 4
    M = lambda m: 'meals.find(m=>m.spiceMix&&m.name===%r)' % m; mix = lambda m: ev('JSON.parse(JSON.stringify(%s.spiceMix))' % M(m)); share = lambda m: ev('cookShare().mixes.find(x=>x.name===%r)' % m)
    def plan(items): ev("(()=>{const list=%s.map((x,i)=>({id:'t'+i,mealId:String(meals.find(m=>m.name===x[0]).id),date:'2026-11-'+x[1]}));writePlannedMeals(activePlanId,list);applyPlannedMeals(activePlanId)})()" % json.dumps(items))
    names = lambda off: ev('spiceMixTodos(%d).list.map(x=>x.mix.name+" "+x.kind+" "+(x.need?x.need.date.slice(8):"-"))' % off)
    clear = lambda: ev("(()=>{for(const m of meals)if(m.spiceMix){delete m.spiceMix.stock;delete m.spiceMix.skipTo;delete m.spiceMix.again;delete m.spiceMix.buyAsked}persist()})()")
    def show(off=0): ev('(()=>{if(recipeViewer)closeRecipeViewer();groceryTabActive=false;showTop=true;rotationWeekOffset=%d;todoCollapsed[1]=false;todoCollapsed[0]=false;renderList({readOnly:true})})()' % off); wait(300)
    row = p.locator('#todaysTodo .spice-mix-todo'); d = p.locator('.make-mixes-dialog'); g = p.locator('.add-to-groceries-dialog')
    day(17); assert names(0) == [] and names(1) == [], (names(0), names(1))
    plan([[LONG, '19'], ['Lemon Cod', '20'], ['Sheet Pan Chicken', '26'], ['Chickpea Curry', '28'], ['Thai Garlic Pork', '27']])
    # ---- the days: this week's until shopping comes round again, next week's on Next Week's To-Do, and on Today's from the day before shopping
    assert names(0) == [A + ' buy 19', B + ' buy 20'] and names(1) == [C + ' buy 26', D + ' buy 28'], (names(0), names(1))
    day(16); assert names(0) == [A + ' buy 19', B + ' buy 20']; day(20); assert names(0) == [B + ' buy 20']; day(22); assert names(0) == []; day(23); assert names(0) == [C + ' buy 26', D + ' buy 28']
    ev("localStorage.setItem(SHOP_DAY_KEY,'Friday')"); day(18); assert ev('spiceMixShopSpan()') == {'shop': '2026-11-13', 'to': '2026-11-19'} and names(0) == [A + ' buy 19']; day(19); assert names(0) == [A + ' buy 19', B + ' buy 20', C + ' buy 26']; ev('localStorage.removeItem(SHOP_DAY_KEY)'); day(17)
    # ---- the row; no questions on the Shopping List
    ev("ms.period('current')"); ev('ms.groceries()'); wait(400); assert not p.locator('.spice-mix-notice').count()
    show(); assert row.count() == 1 and row.locator('.make-ahead-task-link').inner_text() == f'Make spice mixes: {A} and {B}', p.locator('#list').inner_text()[:300]; show(1); assert row.locator('.make-ahead-task-link').inner_text() == f'Make spice mixes: {C} and {D}'; shot('1-next-week')
    t = lambda *n: ev('spiceMixTodoText(%s.map(name=>({mix:{name}})))' % json.dumps(n)); assert t(A) == 'Make a spice mix: ' + A and t(A, B, C) == f'Make spice mixes: {A}, {B} and {C}' and t(A, B, C, D) == f'Make spice mixes: {A}, {B} and 2 more'
    # ---- checked off: gone for that week only, in one Undo step; a later need brings it back
    row.locator('input').click(); wait(900); assert names(1) == [] and mix(C)['skipTo'] == '2026-11-30' and names(0) and row.count() == 0; day(23); assert names(0) == []; day(17)
    ev('undoAction?.()') if ev("typeof undoAction") == 'function' else p.locator('[aria-label^="Undo"]').first.click(); wait(400); assert names(1) == [C + ' buy 26', D + ' buy 28'], names(1)
    # ---- the window: X changes nothing; the check waits for a pick
    show(); row.locator('.make-ahead-task-link').click(); wait(400); text = d.inner_text(); assert 'Not made yet. For ' + LONG + ', Thursday' in text and 'For Lemon Cod, Friday' in text; shot('2-choose'); save = d.get_by_role('button', name='Choose their ingredients'); assert save.is_disabled()
    d.get_by_role('button', name='Close Make spice mixes').click(); wait(300); assert len(names(0)) == 2 and not d.count()
    # ---- one picked, without Smorgas Chored: its ingredients, off at first; X there changes nothing; the check is the yes, the other one is left out this week
    ev('localStorage.removeItem(COOK_PICKS_KEY);localStorage.removeItem(TASK_CALENDAR_KEY)'); pick = lambda *n: [d.locator('.spice-mix-card', has_text=x).locator('.spice-mix-pick').click() for x in n]
    row.locator('.make-ahead-task-link').click(); wait(300); pick(A); save.click(); wait(400); boxes = g.locator('.recipe-bulk-choice input'); assert boxes.count() == 4 and not any(boxes.nth(i).is_checked() for i in range(4)); g.get_by_role('button', name='Cancel').click(); wait(300); assert len(names(0)) == 2
    row.locator('.make-ahead-task-link').click(); wait(300); pick(A); save.click(); wait(400); boxes.nth(0).click(); boxes.nth(2).click(); shot('3-ingredients'); g.locator('.add-to-groceries-save').click(); wait(500)
    body = p.locator('body').inner_text(); assert '2 ingredients were added to your shopping list.' in body and 'Smorgas Chored will' not in body and len(ev('ms.manual()')) == 2 and names(0) == [] and mix(A)['again'] and mix(B)['skipTo'] == '2026-11-23' and 'again' not in mix(B) and 'again' not in share(B)
    assert share(A)['again'] == {'at': mix(A)['again'], 'need': '2026-11-19', 'meal': LONG}; p.locator('[aria-label^="Undo"]').first.click(); wait(400); assert ev('ms.manual()') == [] and len(names(0)) == 2 and 'again' not in share(A), (ev('ms.manual()'), names(0))
    # ---- both, everything at home, with Smorgas Chored: one time for both, so one task there
    ev("localStorage.setItem(COOK_PICKS_KEY,JSON.stringify({app:'task-planner',version:1,turns:[]}))"); show(); row.locator('.make-ahead-task-link').click(); wait(300); pick(A, B); save.click(); wait(400); assert g.locator('.group-ideas-kind').all_text_contents() == [A, B]; g.locator('.add-to-groceries-save').click(); wait(500)
    assert 'Smorgas Chored will plan a day to make the mixes.' in p.locator('body').inner_text() and ev('ms.manual()') == [] and share(A)['again']['at'] == share(B)['again']['at'] and share(B)['again']['need'] == '2026-11-20' and not row.count(); shot('4-after')
    # picked in Smorgas Chored: no second offer of the groceries; made = done with, unmade = as it was
    mid = ev('String(%s.id)' % M(A)); at = mix(A)['again']; turn = lambda on, t: ev("(()=>{localStorage.setItem(COOK_PICKS_KEY,%s);refreshCookTasks()})()" % json.dumps(json.dumps({'app': 'task-planner', 'version': 1, 'turns': [{'id': 't1', 'kind': 'mixes', 'date': '2026-11-18', 'picks': [{'id': mid, 'done': on, 'at': t}]}]})))
    turn(False, '2026-01-01T00:00:00.000Z'); ev('ms.groceries()'); wait(300); assert not p.locator('.cook-notice').count(); turn(True, ev('new Date().toISOString()')); assert mix(A)['stock'] and not mix(A).get('again'); turn(False, ev('new Date(Date.now()+5000).toISOString()')); assert 'stock' not in mix(A) and mix(A)['again'] == at
    # ---- the two kinds in one row: running low for the first meal the jar can't cover; covered but with less than one more use left: from the day before shopping to shopping day
    clear(); ev('spiceMixMade(%s,8)' % M(A)); left = lambda t: ev("(()=>{const m=%s;m.spiceMix.stock={...m.spiceMix.stock,made:'2026-11-10',tsp:%s,uses:[],lowAsked:false};persist()})()" % (M(A), t))
    left(24); assert names(0) == [B + ' buy 20']; left(1); assert names(0) == [A + ' low 19', B + ' buy 20']; show(); row.locator('.make-ahead-task-link').click(); wait(300); assert 'Running low. For ' + LONG in d.inner_text() and 'Not made yet. For Lemon Cod' in d.inner_text(); shot('5-low-and-new'); pick(A); save.click(); wait(300); g.locator('.add-to-groceries-save').click(); wait(400); assert mix(A)['stock']['lowAsked'] and share(A)['again']['need'] == '2026-11-19' and share(A)['state'] == 'low'
    ev('delete %s.spiceMix.again' % M(A)); left(5); assert names(0) == [A + ' low -'] and names(1)[0] == C + ' buy 26'; day(18); assert names(0) == []; day(16); assert names(0) == [B + ' buy 20', A + ' low -'] or names(0) == [A + ' low -'], names(0); day(17)
    # ---- kept over a reload and in a backup
    clear(); ev("spiceMixSkip(%s,'2026-11-23');persist()" % M(A)); p.reload(); wait(1500); day(17); assert mix(A)['skipTo'] == '2026-11-23' and names(0) == [B + ' buy 20'] and p.evaluate('ms.core()')
    # ---- the switch: with the other reminders; X in Settings puts it back; no longer in Groceries or where mixes are saved
    def settings(): p.locator('#settings').click(); wait(400); s.evaluate('e=>{for(let d=e;d;d=d.parentElement)if(d.tagName==="DETAILS")d.open=true}'); s.scroll_into_view_if_needed(); wait(200)
    show(); [p.get_by_role('button', name='Not yet').click() for _ in range(p.get_by_role('button', name='Not yet').count())]; s = p.locator('#settingsPanel .spice-mix-ask'); settings(); assert s.count() == 1 and p.locator('#settingsPanel .automatic-prep-settings .spice-mix-ask').count() == 1 and s.locator('input').is_checked() and 'Spice mix reminders' in s.inner_text(); s.click(); wait(200); shot('6-setting'); assert not s.locator('input').is_checked() and names(0) == []
    p.locator('#settingsPanel [aria-label="Cancel settings"]').click(); wait(400); assert names(0); settings(); s.click(); p.locator('#settingsPanel [aria-label="Save settings"]').click(); wait(400); show(); assert not row.count() and names(1) == [] and ev('captureBackupStorage()[SPICE_MIX_ASK_KEY]') == 'off'; ev('setSpiceMixAsks(true)'); show(); assert row.count() == 1
    ev('makeAheadDisplayPrefs.showMakeAheadReminders=false'); show(); assert not p.locator('#todaysTodo').count(); ev('makeAheadDisplayPrefs.showMakeAheadReminders=true'); show()
    ev('openSpiceMixReview()'); wait(300); assert not p.locator('.spice-mix-dialog .preference-switch').count(); p.locator('.spice-mix-dialog [aria-label="Close Find spice mixes"]').click(); wait(300)
    # ---- Shopping day: also without Smorgas Chored, for the mixes
    ev('localStorage.removeItem(COOK_PICKS_KEY);localStorage.removeItem(TASK_CALENDAR_KEY)'); shop = lambda: ev("(()=>{const g=groceriesSettingsGroup();return g.querySelector('.settings-shop-day')?.textContent||''})()"); assert 'Your to-do list shows spice mixes to make from the day before.' in shop(); ev('for(const m of meals)if(m.spiceMix)m._scheduledEditorDraft=true'); assert shop() == ''; ev('for(const m of meals)delete m._scheduledEditorDraft')
    assert not errors, errors; c.close(); print('PASS', name, 's514', flush=True)


if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch(args=['--no-sandbox'])
        for n in sys.argv[1:] or ['index.html', 'meal-rotation-test.html']: run(b, n)
        b.close()
