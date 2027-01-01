"""v765 (O17): with the master grocery list on, an Edit groceries change counts for this week only; the next week the master
list decides again. With the master list off, saved choices stay as before. Also S119 (one card open) and S118 (rename box).
Run: python3 tests/v765_grocery_week_choice_browser.py"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
exec((Path(__file__).parent / 'v760_other_meals_browser.py').read_text().split("with sync_playwright() as pw:")[0].split('"""', 2)[2])
t.base.HOOK += """window.h765={
 master:on=>{if(on){syncIngredientMaster()}else{(typeof testStorage!=='undefined'?testStorage:localStorage).removeItem('mealRotationIngredientMasterV1')}return ingredientMasterActive()},
 lines:r=>getGroceryContributions(false,groceryPeriod).filter(g=>String(g.mealId)===String(r)&&g.extraMeal).map(g=>g.original),
 ageStamp:()=>{const s=typeof testStorage!=='undefined'?testStorage:localStorage,v=JSON.parse(s.getItem('mealRotationGroceryWeekChoicesV1')||'{}');for(const k of Object.keys(v))v[k]='2000-01-03';s.setItem('mealRotationGroceryWeekChoicesV1',JSON.stringify(v));/* S477: each week's choice has its own key */const c=JSON.parse(s.getItem('mealRotationSelectedIngredientsV1')||'{}');s.setItem('mealRotationSelectedIngredientsV1',JSON.stringify(Object.fromEntries(Object.entries(c).map(([k,x])=>[k.replace(/@\\d{4}-\\d\\d-\\d\\d$/,'@2000-01-03'),x]))))},
 defaultAll:r=>{const m=meals.find(x=>x.id===r);m.groceryDefaultAll=true;const st=typeof testStorage!=='undefined'?testStorage:localStorage,sel=JSON.parse(st.getItem('mealRotationSelectedIngredientsV1')||'{}');delete sel[String(r)];st.setItem('mealRotationSelectedIngredientsV1',JSON.stringify(sel));persist();renderList({readOnly:true})},
 open:()=>document.querySelectorAll('.plan-meal-card.plan-card-expanded').length
};"""
with sync_playwright() as pw:
    b = pw.chromium.launch()
    for name in ['index.html', 'meal-rotation-test.html']:
        c, p, e, prefix = t.setup(b, name); p.set_viewport_size({'width': 360, 'height': 740})
        p.add_style_tag(content='#aiToast{display:none!important}')
        rid = p.evaluate('h760.recipe()'); p.evaluate('h760.week()'); p.wait_for_timeout(300)
        p.evaluate("r=>h760.set([{id:'a',name:'Family night snack'},{id:'b',mealId:String(r)}])", rid); p.wait_for_timeout(300)
        for master in (True, False):
            p.evaluate('h765.master(%s)' % ('true' if master else 'false')); p.evaluate('h760.week()'); p.wait_for_timeout(300)
            if not master:  # master off: make every line part of the default so the test can see the change
                p.evaluate('r=>h765.defaultAll(r)', rid); p.wait_for_timeout(200)
            before = p.evaluate('r=>h765.lines(r)', rid); assert '2 bananas' in before, (master, before)
            r1 = p.locator('.extra-meal-row').nth(1)
            if r1.locator('.inline-side-body').count() == 0: r1.locator('.side-arrow-toggle').click(); p.wait_for_timeout(300)
            r1.get_by_role('button', name='Groceries', exact=True).click(); p.wait_for_timeout(500)
            purpose = p.locator('.grocery-purpose-note').inner_text()
            assert ('this week only' in purpose) == master, purpose
            p.locator('.grocery-include-switch').nth(1).click(); p.get_by_role('button', name='Save', exact=True).click(); p.wait_for_timeout(600)
            assert '2 bananas' not in p.evaluate('r=>h765.lines(r)', rid), 'off this week'
            p.evaluate('h765.ageStamp()')  # the week moves on
            after = p.evaluate('r=>h765.lines(r)', rid)
            assert ('2 bananas' in after) == master, (master, after)
            p.evaluate('h760.week()'); p.wait_for_timeout(300)
        # S119: opening an Other meal closes an open week card, and the other way round
        p.locator('.plan-meal-card').first.locator('.plan-card-toggle, [aria-expanded]').first.click(); p.wait_for_timeout(400)
        assert p.evaluate('h765.open()') == 1, 'week card open'
        p.locator('.extra-meal-row').nth(1).locator('.side-arrow-toggle').click(); p.wait_for_timeout(500)
        assert p.evaluate('h765.open()') == 0 and p.locator('.extra-meal-row .inline-side-body').count() == 1
        p.locator('.plan-meal-card').first.locator('.plan-card-toggle, [aria-expanded]').first.click(); p.wait_for_timeout(500)
        assert p.evaluate('h765.open()') == 1 and p.locator('.extra-meal-row .inline-side-body').count() == 0
        # S118: rename box text centred (v816: now in the rename window)
        p.locator('.extra-meal-row').first.locator('.side-arrow-toggle').click(); p.wait_for_timeout(300)
        p.locator('.extra-meal-row').first.get_by_role('button', name='Edit side').click(); p.wait_for_timeout(300)
        # v816 S166: rename window
        pad = p.evaluate("()=>{const s=getComputedStyle(document.querySelector('.name-edit-dialog input'));return [s.paddingTop,s.paddingBottom]}")
        assert pad[0] == pad[1], pad
        p.locator('.extra-meals-card').scroll_into_view_if_needed(); p.screenshot(path='/tmp/v760/%s-rename.png' % name.split('.')[0])
        assert not e, e
        print(name, 'OK'); c.close()
    b.close()
