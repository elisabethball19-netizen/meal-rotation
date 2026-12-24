"""v933 (D10): a typed side (no recipe) has Change side, Skip side / Restore side and Save as recipe next to Edit side and Groceries.
Skip leaves its groceries and the Today hand-off out until restored; Save as recipe opens the full-page editor and puts the new recipe in the side's place in one Undo step.
Run: python3 tests/v933_simple_side_actions_browser.py (360px shots in /tmp/v933)"""
import os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
OUT = Path('/tmp/v933'); OUT.mkdir(exist_ok=True)
sb.fixture.HOOK += r'''window.d10={
 plan:()=>mealPlans.find(p=>p.id===activePlanId),
 main:()=>getDisplayedWeekdayMealsForPlan(d10.plan()).filter(x=>!x.linkedTo&&!x.meal.temporaryMeal).sort((a,b)=>weekdays.indexOf(b.day)-weekdays.indexOf(a.day))[0],
 setup:()=>{const e=d10.main(),s=groupServingSides(e.meal);s.push({id:'side-d10',type:'simple',always:true,name:'Sliced cucumbers with a very long dill and yogurt dressing name',ingredients:[{id:'i1',text:'2 cucumbers'},{id:'i2',text:'dill',off:true}]});saveGroupServingRules(e.meal,s);showTop=true;allMealsActive=false;groceryTabActive=false;aiTabActive=false;renderList({readOnly:true});return {id:String(e.meal.id),name:e.meal.name,day:e.day}},
 groups:()=>{showTop=false;renderList({readOnly:true})},
 sides:(id,day)=>{const p=d10.plan(),es=recipePlanEntries(p.id),e=es.find(x=>x.day===day&&String(x.meal.id)===id&&!x.linkedTo);return servingSides(p,e,es).map(s=>[s.type,s.type==='simple'?s.name:meals.find(m=>String(m.id)===String(s.mealId))?.name])},
 rules:id=>servingRules(meals.find(m=>String(m.id)===id)).map(r=>r.type+':'+(r.name||meals.find(m=>String(m.id)===String(r.recipeId))?.name)),
 groc:t=>getGroceryContributions(true).filter(s=>s.original===t).length,
 hand:()=>JSON.stringify(mealHandoffMeals(cookingLocalDate(new Date()),'2999-01-01')).includes('cucumbers'),
 recipe:n=>{const m=meals.filter(x=>x.name===n);return m.map(x=>({cat:x.cat,ing:x.ingredients,draft:!!x._scheduledEditorDraft,sel:JSON.parse(localStorage.getItem('mealRotationSelectedIngredientsV1')||'{}')[String(x.id)]}))},
 count:()=>meals.length, labels:on=>{localStorage.setItem(ACTION_LABELS_KEY,on?'on':'off');applyActionLabels();renderList({readOnly:true})}
};'''
NAME = 'Sliced cucumbers with a very long dill and yogurt dressing name'
def run(b, name):
    tag = name.split('.')[0]
    c, p, errors, _ = sb.open_page(b, name); p.set_viewport_size({'width': 360, 'height': 780})
    info = p.evaluate('d10.setup()'); mid, day = info['id'], info['day']; p.wait_for_timeout(500)
    sides = lambda: p.evaluate('([i,d])=>d10.sides(i,d)', [mid, day])
    card = lambda: p.locator('.plan-meal-card', has_text=info['name']).filter(has=p.locator(f'[aria-label="Meal groups for {day}"]')).first if False else p.locator('.plan-meal-card', has_text='cucumber' if any('cucumber' in str(s[1]) for s in sides()) else info['name']).last
    row = lambda t=NAME: p.locator('.inline-side-row', has_text=t).last
    def opened(t=NAME):
        if not row(t).count() or not row(t).is_visible(): p.locator('.plan-meal-card', has_text=info['name']).last.locator('.meal-actions-toggle').first.click(); p.wait_for_timeout(500)
        tg = row(t).locator('.side-arrow-toggle')
        if tg.get_attribute('aria-expanded') != 'true': tg.click(); p.wait_for_timeout(500)
        return row(t)
    labels = lambda r: [x.strip() for x in r.locator('.side-action-grid>button').evaluate_all("b=>b.map(x=>x.getAttribute('aria-label'))")]
    p.evaluate('d10.labels(true)'); r = opened()
    assert labels(r) == ['Edit side', 'Groceries', 'Change side', 'Skip side', 'Save as recipe'], labels(r)
    cut = r.locator('.side-action-grid>button>span').evaluate_all('s=>s.filter(x=>x.scrollWidth>x.clientWidth+1).map(x=>x.textContent)'); assert not cut, cut
    p.screenshot(path=OUT / (tag + '-open.png'))
    # Skip and Restore: groceries and hand-off
    assert p.evaluate("d10.groc('2 cucumbers')") > 0; hand = p.evaluate('d10.hand()')
    r.get_by_role('button', name='Skip side').click(); p.wait_for_timeout(300); p.get_by_role('button', name='Until I restore it').click(); p.wait_for_timeout(500)
    assert p.evaluate("d10.groc('2 cucumbers')") == 0 and not p.evaluate('d10.hand()') and len([s for s in sides() if s[0] == 'simple']) == 1
    r = opened(); assert 'Restore side' in labels(r) and 'side-sometimes-off' in r.get_attribute('class'); p.screenshot(path=OUT / (tag + '-skipped.png'))
    p.locator('.plan-meal-card', has_text=info['name']).last.locator('.meal-actions-toggle').first.click(); p.wait_for_timeout(500)
    assert p.locator('.plan-linked-names>span.side-sometimes-off').count() >= 1; p.screenshot(path=OUT / (tag + '-skipped-closed.png'))
    p.reload(); p.wait_for_timeout(900); assert p.evaluate("d10.groc('2 cucumbers')") == 0, 'skip survives a reload'
    r = opened(); r.get_by_role('button', name='Restore side').click(); p.wait_for_timeout(500)
    assert p.evaluate("d10.groc('2 cucumbers')") > 0 and p.evaluate('d10.hand()') == hand
    p.evaluate('d10.labels(false)'); r = opened(); assert labels(r) == ['Edit side', 'Change side', 'Groceries', 'Skip side', 'Save as recipe'], labels(r); p.screenshot(path=OUT / (tag + '-icons.png')); p.evaluate('d10.labels(true)')
    # Change side: cancel, then a new typed name, then Undo
    before = sides(); opened().get_by_role('button', name='Change side').click(); p.wait_for_timeout(400); d = p.get_by_role('dialog').last; p.screenshot(path=OUT / (tag + '-change.png'))
    d.get_by_role('button', name='Cancel').click(); p.wait_for_timeout(400); assert sides() == before
    opened().get_by_role('button', name='Change side').click(); p.wait_for_timeout(400); d = p.get_by_role('dialog').last
    d.get_by_label('Search recipes or type a side').fill('Pickles'); p.wait_for_timeout(300); d.locator('.serving-add-simple').click(); d.get_by_role('button', name='Use this side').click(); p.wait_for_timeout(600)
    assert ['simple', 'Pickles'] in sides() and ['simple', NAME] not in sides() and len(sides()) == len(before), sides()
    p.locator('#undo').dispatch_event('click'); p.wait_for_timeout(500); assert sides() == before, sides()
    # Save as recipe: cancel and Back leave everything alone
    n = p.evaluate('d10.count()')
    for how in ('cancel', 'back'):
        opened().get_by_role('button', name='Save as recipe').click(); p.wait_for_timeout(800)
        assert p.evaluate("[document.getElementById('name').value,document.getElementById('ingredients').value]") == [NAME, '2 cucumbers\ndill']
        if how == 'cancel': p.screenshot(path=OUT / (tag + '-editor.png')); p.locator('#cancel').click()
        else: p.go_back(); p.wait_for_timeout(500); p.get_by_role('dialog').last.locator('button').nth(1).click()  # the usual 'Save meal changes?' question, answered no
        p.wait_for_timeout(900); assert not p.locator('#editor .editor').count() and sides() == before and p.evaluate('d10.count()') == n, how
    # saved while skipped: takes the side's place, stays skipped, one Undo
    opened().get_by_role('button', name='Skip side').click(); p.wait_for_timeout(300); p.get_by_role('button', name='Until I restore it').click(); p.wait_for_timeout(400)
    opened().get_by_role('button', name='Save as recipe').click(); p.wait_for_timeout(800); p.locator('#editor .editor>.actions').get_by_role('button', name='Save').click(); p.wait_for_timeout(1200)
    assert not p.locator('#editor .editor').count(), p.locator('body').inner_text()[-400:]
    assert [s[1] for s in sides()] == [s[1] for s in before] and sides() != before and ['fixed', NAME] in sides(), sides()
    made = p.evaluate('n=>d10.recipe(n)', NAME); assert made and made[0]['ing'] == ['2 cucumbers', 'dill'] and made[0]['sel'] == ['2 cucumbers'] and not made[0]['draft'], made
    assert 'fixed:' + NAME in p.evaluate('i=>d10.rules(i)', mid); assert p.evaluate("d10.groc('2 cucumbers')") == 0, 'stays skipped'
    r = opened(); r.get_by_role('button', name='Restore side').click(); p.wait_for_timeout(500); assert p.evaluate("d10.groc('2 cucumbers')") > 0 and p.evaluate("d10.groc('dill')") == 0
    p.screenshot(path=OUT / (tag + '-saved.png'))
    p.locator('#undo').dispatch_event('click'); p.wait_for_timeout(600); assert sides() == before and p.evaluate('d10.count()') == n, (sides(), p.evaluate('d10.count()'), n)
    p.evaluate("document.querySelectorAll('.toast-dismiss').forEach(x=>x.click())"); p.locator('#redo').click(); p.wait_for_timeout(600); assert ['fixed', NAME] in sides(); p.locator('#undo').dispatch_event('click'); p.wait_for_timeout(600)
    # Meal Groups row: same buttons, same result
    p.evaluate('d10.groups()'); p.wait_for_timeout(500)
    act = p.get_by_role('button', name='Recipe actions for ' + info['name'], exact=True)
    for _ in range(12):
        if act.count() and act.first.is_visible(): break
        g = p.locator('.master-category-title[aria-expanded="false"]:visible')
        if not g.count(): break
        g.first.click(); p.wait_for_timeout(300)
    act.first.click(); p.wait_for_timeout(500)
    r = p.locator('.group-sides-box .inline-side-row', has_text='cucumbers').first; r.locator('.side-arrow-toggle').click(); p.wait_for_timeout(500)
    r = p.locator('.group-sides-box .inline-side-row', has_text='cucumbers').first; assert labels(r)[2:] == ['Change side', 'Skip side', 'Save as recipe'], labels(r)
    cut = r.locator('.side-action-grid>button>span').evaluate_all('s=>s.filter(x=>x.scrollWidth>x.clientWidth+1).map(x=>x.textContent)'); assert not cut, cut
    r.scroll_into_view_if_needed(); p.screenshot(path=OUT / (tag + '-groups.png'))
    r.get_by_role('button', name='Save as recipe').click(); p.wait_for_timeout(800); p.locator('#editor .editor>.actions').get_by_role('button', name='Save').click(); p.wait_for_timeout(1200)
    assert 'fixed:' + NAME in p.evaluate('i=>d10.rules(i)', mid) and ['fixed', NAME] in sides()
    assert not errors, errors; print('PASS', name); c.close()
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path='/opt/pw-browsers/chromium' if os.path.exists('/opt/pw-browsers/chromium') else None)
    for n in ('index.html', 'meal-rotation-test.html'): run(b, n)
    b.close()
