"""S393 (v1139): Skip meal on a pinned Other meal. Just this week / Until I restore it, Shopping List, Start next week, Undo, Back, backup, typed meals.
Run: python3 tests/v1139_skip_other_meal_browser.py (360px shots in /tmp/v1139)"""
import os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
exec((Path(__file__).parent / 'v756_short_editor_browser.py').read_text().split("def shown")[0].split('"""', 2)[2])
OUT = Path(os.environ.get('V1139_OUT', '/tmp/v1139')); OUT.mkdir(parents=True, exist_ok=True)
t.base.HOOK += """window.h1139={
 list:()=>JSON.parse(JSON.stringify(mealPlans.find(p=>p.id===activePlanId).extraMealsV1||[])),
 seed:()=>{const m=meals.find(x=>x.cat&&!x.leftoversCard&&!x.spiceMix&&x.id!==100);m.ingredients=['1 cup strawberries','2 bananas'];m.name='Ruby Berry & Root Juice with ginger, lemon and a little honey';
  mealPlans.find(p=>p.id===activePlanId).extraMealsV1=[{id:'a',mealId:String(m.id),pinned:true},{id:'b',name:'Family night',pinned:true,ingredients:[{id:'i1',text:'1 bag chocolate chips'}]},{id:'c',mealId:String(m.id)}].slice(0,2).concat({id:'c',name:'All day electrolyte drink'});
  saveActiveMealPlan(false);persist();showTop=true;setMasterCategoriesView(false);groceryTabActive=false;aiTabActive=false;allMealsActive=false;rotationWeekOffset=0;renderList()},
 bought:()=>getGroceryContributions(false,groceryPeriod).filter(g=>g.extraMeal).map(g=>g.extraMealId),
 printed:()=>printWeekData(0).also,
 stored:()=>{const d=JSON.parse(localStorage.getItem(mealPlansKey));return d.plans.find(p=>p.id===d.activeId).extraMealsV1},
 check:v=>{const plans=JSON.parse(localStorage.getItem(mealPlansKey));plans.plans.find(p=>p.id===plans.activeId).extraMealsV1[0].skipped=v;try{validateBackupCore({...startupCore(JSON.parse(localStorage.getItem('mealRotationDataV1'))),mealPlans:plans});return true}catch(e){return e.message}},
 roll:()=>{rollExtraMeals([mealPlans.find(p=>p.id===activePlanId)]);renderList({readOnly:true})},
 icons:on=>{localStorage.setItem(ACTION_LABELS_KEY,on?'off':'on');renderList({readOnly:true})}
};"""
with sync_playwright() as pw:
    b = pw.chromium.launch()
    for name in ['index.html', 'meal-rotation-test.html']:
        tag = name.split('.')[0]
        c, p, e, prefix = t.setup(b, name); p.set_viewport_size({'width': 360, 'height': 740})
        p.add_style_tag(content='#aiToast{display:none!important}')
        p.evaluate('h1139.seed()'); p.wait_for_timeout(500)
        row = lambda i: p.locator('.extra-meal-row[data-extra-id="%s"]' % i)
        def toggle(i): row(i).locator('.side-arrow-toggle').click(); p.wait_for_timeout(500)
        btn = lambda i, n: row(i).get_by_role('button', name=n, exact=True)
        skips = lambda: [x.get('skipped') for x in p.evaluate('h1139.list()')]
        dialog = p.locator('.skip-side-dialog')
        def skip(i, how): btn(i, 'Skip meal').click(); p.wait_for_timeout(300); dialog.get_by_role('button', name=how, exact=True).click(); p.wait_for_timeout(500)
        assert set(p.evaluate('h1139.bought()')) == {'a', 'b'}
        toggle('a'); order = row('a').locator('.side-action-grid>button').evaluate_all('bs=>bs.map(b=>b.textContent.trim())'); print(order)
        assert order[-5:] == ['Skip meal', 'Scale', 'Unpin', 'Adjust', 'Ask AI'], order
        # S397, S398: pinning and unpinning moves, adds and removes no button, labels on and off, recipe and typed meal
        spots = lambda i: row(i).evaluate("r=>{const o=r.getBoundingClientRect();return Object.fromEntries([...r.querySelectorAll('.side-action-grid>button')].map(b=>{const q=b.querySelector('svg').getBoundingClientRect(),n=(b.getAttribute('aria-label')||b.textContent).trim().replace('Unpin','Pin');return [n,[Math.round(q.left-o.left),Math.round(q.top-o.top)]]}))}")
        for icons in (False, True):
            p.evaluate('h1139.icons(%s)' % str(icons).lower()); p.wait_for_timeout(300)
            for i in ('a', 'b'):
                if row(i).locator('.side-action-grid').count() == 0: toggle(i)
                on = spots(i); row(i).locator('.extra-meal-pin-action').click(); p.wait_for_timeout(300); off = spots(i)
                p.screenshot(path=str(OUT / ('%s-pin-%s-%s.png' % (tag, i, icons))))
                assert 'Skip meal' in on and on == off, (icons, i, on, off)
                row(i).locator('.extra-meal-pin-action').click(); p.wait_for_timeout(300)
        p.evaluate('h1139.icons(false)'); toggle('a')
        # Cancel, and phone Back, change nothing
        btn('a', 'Skip meal').click(); p.wait_for_timeout(300); assert 'Ruby Berry' in dialog.inner_text()
        p.screenshot(path=str(OUT / (tag + '-1-window.png'))); dialog.get_by_role('button', name='Cancel').click(); p.wait_for_timeout(300)
        assert dialog.count() == 0 and skips() == [None] * 3
        # just this week
        skip('a', 'Just this week'); assert skips() == ['week', None, None]; assert p.evaluate('h1139.stored()')[0]['skipped'] == 'week'
        assert set(p.evaluate('h1139.bought()')) == {'b'}, 'off the Shopping List'
        assert len(p.evaluate('h1139.printed()')) == 2, 'not on the printed week'
        assert 'comes back next week' in row('a').inner_text() and btn('a', 'Restore meal').count() == 1 and btn('a', 'Skip meal').count() == 0
        assert 'line-through' in row('a').locator('.inline-side-name').evaluate('n=>getComputedStyle(n).textDecoration')
        p.locator('.extra-meals-card').scroll_into_view_if_needed(); p.screenshot(path=str(OUT / (tag + '-2-skipped.png')))
        assert p.evaluate('document.documentElement.scrollWidth') <= 360
        # Undo brings it back in one step
        p.locator('#undo').dispatch_event('click'); p.wait_for_timeout(500); assert skips() == [None] * 3 and 'a' in p.evaluate('h1139.bought()')
        if btn('a', 'Skip meal').count() == 0: toggle('a')
        skip('a', 'Just this week'); p.evaluate('h1139.roll()'); p.wait_for_timeout(300)
        assert [x['id'] for x in p.evaluate('h1139.list()')] == ['a', 'b'] and skips() == [None, None] and 'a' in p.evaluate('h1139.bought()'), 'back with the new week'
        # until restored: stays off week after week, pin and place kept
        skip('a', 'Until I restore it'); assert 'until you restore it' in row('a').inner_text()
        p.evaluate('h1139.roll()'); p.evaluate('h1139.roll()'); p.wait_for_timeout(300)
        assert skips() == ['until', None] and p.evaluate('h1139.list()')[0]['pinned'] and 'a' not in p.evaluate('h1139.bought()')
        # a typed meal, Groceries edited while skipped, both skipped, closed rows
        toggle('b'); skip('b', 'Until I restore it'); assert p.evaluate('h1139.bought()') == [] and p.evaluate('h1139.printed()') == []
        p.screenshot(path=str(OUT / (tag + '-3-typed.png'))); toggle('b'); p.screenshot(path=str(OUT / (tag + '-4-closed.png')))
        toggle('a'); p.evaluate('h1139.icons(true)'); p.wait_for_timeout(300); p.screenshot(path=str(OUT / (tag + '-5-icons.png'))); p.evaluate('h1139.icons(false)'); p.wait_for_timeout(300)
        btn('a', 'Restore meal').click(); p.wait_for_timeout(500); assert skips() == [None, 'until'] and set(p.evaluate('h1139.bought()')) == {'a'} and 'added to shopping list' in row('a').inner_text()
        # S398: one that isn't pinned can be skipped too; 'until' keeps it over the new week, 'week' and restored ones leave with it
        toggle('a') if btn('a', 'Unpin').count() == 0 else None
        btn('a', 'Unpin').click(); p.wait_for_timeout(400)
        skip('a', 'Until I restore it'); assert 'until you restore it' in row('a').inner_text() and p.evaluate('h1139.bought()') == []
        p.evaluate('h1139.roll()'); p.wait_for_timeout(300); assert skips() == ['until', 'until'] and not p.evaluate('h1139.list()')[0].get('pinned')
        btn('a', 'Restore meal').click(); p.wait_for_timeout(400); assert p.evaluate('h1139.bought()') and btn('a', 'Skip meal').count() == 1
        skip('a', 'Just this week'); assert 'this week.' in row('a').inner_text() and 'comes back' not in row('a').inner_text() and p.evaluate('h1139.bought()') == []
        p.evaluate('h1139.roll()'); p.wait_for_timeout(300); assert [x['id'] for x in p.evaluate('h1139.list()')] == ['b']
        # backup check: good values pass, a broken one is refused
        ok = p.evaluate("['week','until','x',true].map(h1139.check)")
        assert ok == [True, True, 'Invalid other meals', 'Invalid other meals'], ok; assert e == [], e
        c.close(); print(name, 'PASS')
    b.close()
