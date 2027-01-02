"""v860 (D21, her design 2026-12-19): Add a side has no Choose a side / Mix it up switch. Tick boxes on groups and recipes:
one tick = always that side; a group or several ticks = a different side each time; an unticked dish is left out of this side only;
Change side opens with its own ticks; a tip explains several ticks; a new recipe in a partly ticked group is asked about once;
Change meal has a 'Swap with another day' row instead of the switch. Both app files, 360px. Run: python3 tests/v860_side_ticks_browser.py"""
import sys; from pathlib import Path; sys.path.insert(0,str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
base=sb.base
sb.fixture.HOOK += r'''window.d21={
 clean:()=>{const parent=meals.find(m=>m.id===2);parent.serveWithEntriesV1=[];parent.linkedMealIds=[];parent.simpleSides=[];for(const p of mealPlans){p.servingSidesV1={};p.simpleSideOccurrences={}}
  for(const [id,name]of [[20,'Roasted broccoli with lemon'],[21,'Brussels sprouts hash'],[22,'Garlic green beans'],[23,'Honey glazed carrots']])if(!meals.some(m=>m.id===id))meals.push({id,name,cat:'Vegetables',rotation:true,recipeStatus:'rotation',ingredients:['1 lb vegetables'],groceryDefaultAll:true,url:''});
  saveActiveMealPlan();persist();expandedPlanCards.clear();follow126.home()},
 rules:()=>JSON.parse(JSON.stringify(meals.find(m=>m.id===2).serveWithEntriesV1||[])),
 picks:n=>{const p=mealPlans[0],rule=meals.find(m=>m.id===2).serveWithEntriesV1.find(r=>r.type==='rotating');return Array.from({length:n},(_,i)=>chooseServingRule(p,{meal:meals.find(m=>m.id===2)},rule,[],i).mealId)},
 addVeg:(id,name)=>{meals.push({id,name,cat:'Vegetables',rotation:true,recipeStatus:'rotation',ingredients:['1 cup'],groceryDefaultAll:true,url:''});persist();render()},
 depth:()=>history.length,render:()=>render(),tipHidden:()=>pageTipHidden('side-mix-tip')
};'''
def open_add(p):
    main=sb.card(p,2)
    if not main.locator('.serving-sides-box').first.is_visible(): main.locator('.meal-actions-toggle').click()
    base.open_sides(main); main.get_by_role('button',name='Add side',exact=True).click()
    d=p.locator('.serving-add-dialog'); d.wait_for(); return d
def group(d,name): return d.locator('.master-category-card[data-group="%s"]'%name)
def run(b,name):
    c,p,errors,_=sb.open_page(b,name); p.evaluate('d21.clean()')
    d=open_add(p)
    assert d.get_by_role('tab').count()==0 and 'Mix it up' not in d.inner_text()  # no switch
    veg=group(d,'Vegetables'); assert veg.locator('.serving-tick-head input').count()==1
    # Tick the whole group, open it, leave one dish out
    veg.locator('.serving-tick-head input').check(); veg.locator('.master-category-title').click()
    rows=veg.locator('.serving-tick-row'); assert rows.count()==5 and all(rows.nth(i).locator('input').is_checked() for i in range(5)), rows.all_inner_texts()
    assert d.locator('[data-page-tip="side-mix-tip"]').is_visible()  # several ticks: the tip
    assert 'take turns' in d.locator('[data-page-tip="side-mix-tip"]').inner_text()
    veg.locator('.serving-tick-row',has_text='Brussels sprouts hash').locator('input').uncheck()
    assert veg.locator('.serving-tick-head input').evaluate('x=>x.indeterminate and !x.checked'.replace('and','&&'))
    p.screenshot(path='/tmp/v860_%s_ticks.png'%name[:5])
    depth=p.evaluate('d21.depth()')
    d.get_by_role('button',name='Add selected side').click(); p.wait_for_timeout(500)
    r=[x for x in p.evaluate('d21.rules()') if x['type']=='rotating']; assert len(r)==1,p.evaluate('d21.rules()')
    assert r[0]['excludeIds']==['21'] and set(['12','20','21','22','23'])<=set(r[0]['knownIds']),r
    picks=p.evaluate('d21.picks(8)'); assert '21' not in picks and len(set(picks))>=3,picks  # left-out dish never comes up
    assert p.evaluate('d21.depth()')>depth
    # The Mix it up line opens Change side with its own ticks (Brussels unticked, group partly ticked)
    main=sb.card(p,2); main.locator('.inline-side-row .side-arrow-toggle').first.click()
    main.locator('button.side-mix-note').first.click(); d=p.locator('.serving-add-dialog'); d.wait_for()
    veg=group(d,'Vegetables'); assert veg.locator('.serving-tick-head input').evaluate('x=>x.indeterminate')
    assert not veg.locator('.serving-tick-row',has_text='Brussels sprouts hash').locator('input').is_checked()
    # Back closes without a change
    before=p.evaluate('d21.rules()'); p.go_back(); p.wait_for_timeout(300); assert not p.locator('.serving-add-dialog').count() and p.evaluate('d21.rules()')==before
    # A new recipe in the partly ticked group is asked about once; unticked = left out
    p.evaluate("d21.addVeg(24,'Sesame snap peas')"); p.wait_for_timeout(1200)
    q=p.locator('.serving-new-mix-dialog'); q.wait_for(); assert 'Sesame snap peas' in q.inner_text() and 'Chili-Garlic Broth Bowls' in q.inner_text(), q.inner_text()
    p.screenshot(path='/tmp/v860_%s_newrecipe.png'%name[:5])
    q.locator('.serving-tick-row input').uncheck(); q.get_by_role('button',name='Save side choices').click(); p.wait_for_timeout(500)
    r=[x for x in p.evaluate('d21.rules()') if x['type']=='rotating'][0]; assert set(r['excludeIds'])=={'21','24'} and '24' in r['knownIds'],r
    p.evaluate('d21.render()'); p.wait_for_timeout(1200); assert not p.locator('.serving-new-mix-dialog').count()  # not asked again
    # Undo brings the pop-up's change back out (one step)
    p.locator('#undo').dispatch_event('click'); p.wait_for_timeout(400); r=[x for x in p.evaluate('d21.rules()') if x['type']=='rotating'][0]; assert r['excludeIds']==['21'],r
    # One tick = a side that stays the same
    p.evaluate('d21.clean()'); d=open_add(p); veg=group(d,'Vegetables'); veg.locator('.master-category-title').click()
    veg.locator('.serving-tick-row',has_text='Garlic green beans').locator('input').check(); assert not d.locator('[data-page-tip="side-mix-tip"]').count()
    d.get_by_role('button',name='Add selected side').click(); p.wait_for_timeout(500)
    r=p.evaluate('d21.rules()'); assert [x['type'] for x in r]==['fixed'] and r[0]['recipeId']=='22',r
    # A fully ticked group: new recipes join without asking
    p.evaluate('d21.clean()'); d=open_add(p); group(d,'Vegetables').locator('.serving-tick-head input').check(); d.get_by_role('button',name='Add selected side').click(); p.wait_for_timeout(500)
    r=[x for x in p.evaluate('d21.rules()') if x['type']=='rotating'][0]; assert 'excludeIds' not in r and 'knownIds' not in r,r
    p.evaluate("d21.addVeg(25,'Charred corn')"); p.wait_for_timeout(1200); assert not p.locator('.serving-new-mix-dialog').count()
    # Typed name still adds just a name
    d=open_add(p); d.get_by_role('searchbox').fill('Cornbread'); d.locator('.serving-add-simple').click(); d.get_by_role('button',name='Add selected side').click(); p.wait_for_timeout(500)
    assert any(x['type']=='simple' and x['name']=='Cornbread' for x in p.evaluate('d21.rules()'))
    # The tip's x hides it for good
    p.evaluate('d21.clean()'); d=open_add(p); group(d,'Vegetables').locator('.serving-tick-head input').check()
    d.locator('[data-page-tip="side-mix-tip"] button').click(); assert p.evaluate('d21.tipHidden()') and not d.locator('[data-page-tip="side-mix-tip"]').count()
    d.get_by_role('button',name='Cancel').click()
    # Change meal: no switch, a Swap with another day row opens the swap sheet; Back returns to the picker
    main=sb.card(p,2)
    if not main.get_by_role('button',name='Change meal').is_visible(): main.locator('.meal-actions-toggle').click()
    main.get_by_role('button',name='Change meal').click(); picker=p.locator('.weekday-meal-picker'); picker.wait_for()
    assert picker.get_by_role('tab').count()==0
    row=picker.locator('.weekday-swap-open')
    if row.count():
        p.screenshot(path='/tmp/v860_%s_changemeal.png'%name[:5]); row.click(); p.wait_for_timeout(300)
        assert p.locator('.week-swap-dialog').count(); p.screenshot(path='/tmp/v860_%s_swapsheet.png'%name[:5])
        w=p.locator('.week-swap-pick-dialog'); assert w.get_by_role('button',name='Save').is_disabled()
        p.go_back(); p.wait_for_timeout(300); assert not p.locator('.week-swap-pick-dialog').count() and picker.is_visible()  # Back returns to the picker
        row.click(); p.wait_for_timeout(300); w=p.locator('.week-swap-pick-dialog'); w.locator('.week-swap-row',has_text='Wednesday').click()
        assert w.locator('.week-swap-picked').count()==1 and not w.get_by_role('button',name='Save').is_disabled()
        w.get_by_role('button',name='Save').click(); p.wait_for_timeout(600)
        assert not p.locator('.weekday-meal-picker').count() and p.locator('.serving-undo-toast').count()==0, 'swapped and both windows closed'
    else: print('note: no other day to swap with in this fixture')
    assert not errors,errors; print('PASS',name,'v860'); c.close()
with sync_playwright() as pw:
    b=pw.chromium.launch(args=['--no-sandbox'])
    for n in ('index.html','meal-rotation-test.html'): run(b,n)
    b.close()
