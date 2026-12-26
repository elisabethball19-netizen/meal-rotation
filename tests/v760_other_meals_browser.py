"""v760 (O4) + v761 (O16): Other meals card on this week's plan. Add a typed meal and a recipe (with its groceries), pin, remove with Undo,
and Start next week keeps pinned ones with their groceries. Run: python3 tests/v760_other_meals_browser.py (360px shots in /tmp/v760)"""
import os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
exec((Path(__file__).parent / 'v756_short_editor_browser.py').read_text().split("def shown")[0].split('"""', 2)[2])
OUT = Path(os.environ.get('V760_OUT', '/tmp/v760')); OUT.mkdir(parents=True, exist_ok=True)
t.base.HOOK += """window.h760={
 week:()=>{showTop=true;setMasterCategoriesView(false);groceryTabActive=false;aiTabActive=false;allMealsActive=false;rotationWeekOffset=0;renderList()},
 plan:()=>JSON.parse(JSON.stringify(mealPlans.find(p=>p.id===activePlanId).extraMealsV1||[])),
 recipe:()=>{const m=meals.find(x=>x.cat&&!x.leftoversCard&&!x.spiceMix&&x.id!==100);m.ingredients=['1 cup strawberries','2 bananas','1 cup spinach'];m.name='Strawberry banana spinach smoothie with oats and a little honey';persist();return m.id},
 groceries:()=>getGroceryContributions(false,groceryPeriod).filter(g=>g.extraMeal).map(g=>({text:g.line,checked:false,id:g.id,name:g.mealName})),
 checkAll:()=>saveManualGroceryItems(manualGroceryItems().map(g=>g.extraMealId?{...g,checked:true}:g)),
 many:()=>{for(const cat of cats.slice(0,4))for(let i=0;i<14;i++)meals.push({id:5000+meals.length,cat,name:cat+' drink number '+i,rotation:true,prep:'',cook:'',total:'',url:''});persist()},
 icons:on=>{localStorage.setItem(ACTION_LABELS_KEY,on?'off':'on');renderList({readOnly:true})},
 set:l=>{mealPlans.find(p=>p.id===activePlanId).extraMealsV1=l;renderList({readOnly:true})},
 setIngredients:name=>{const pl=mealPlans.find(p=>p.id===activePlanId);pl.extraMealsV1=pl.extraMealsV1.map(x=>x.name===name?{...x,ingredients:[{id:'i1',text:'1 bag chocolate chips'}]}:(()=>{const n={...x};if(!name&&n.ingredients)delete n.ingredients;return n})());renderList({readOnly:true})},
 groupedGroceries:()=>{localStorage.setItem('mealRotationGroceryViewV1','meal');groceryTabActive=true;showTop=true;renderList()},
 weekly:r=>groupUsesRotation(meals.find(m=>m.id===r).cat),
 roll:()=>{rollExtraMeals([mealPlans.find(p=>p.id===activePlanId)]);renderList({readOnly:true})},
 valid:()=>{try{validateAppData?validateAppData:null}catch(e){}return true}
};"""
with sync_playwright() as pw:
    b = pw.chromium.launch()
    for name in ['index.html', 'meal-rotation-test.html']:
        tag = name.split('.')[0]
        c, p, e, prefix = t.setup(b, name); p.set_viewport_size({'width': 360, 'height': 740})
        p.add_style_tag(content='#aiToast{display:none!important}')
        rid = p.evaluate('h760.recipe()'); p.evaluate('h760.week()'); p.wait_for_timeout(500)
        card = p.locator('.extra-meals-card'); assert card.count() == 1
        card.scroll_into_view_if_needed(); p.screenshot(path=str(OUT / (tag + '-1-empty.png')))
        # typed meal
        card.get_by_role('button', name='Add another meal').click(); p.wait_for_timeout(300)
        p.locator('.serving-add-search').fill('Friday dessert: chocolate chip cookies'); p.keyboard.press('Enter'); p.wait_for_timeout(400)
        assert [x.get('name') for x in p.evaluate('h760.plan()')] == ['Friday dessert: chocolate chip cookies']
        # recipe meal + its groceries
        p.locator('.extra-meals-card').get_by_role('button', name='Add another meal').click(); p.wait_for_timeout(300)
        assert p.locator('.serving-add-modes [role=tab]').count() == 0, 'no Mix it up tab'
        p.locator('.serving-add-search').fill('Strawberry banana'); p.wait_for_timeout(300)
        p.locator('.serving-add-row[data-meal-id="%s"]' % rid).click(); p.locator('.serving-add-dialog').get_by_role('button', name='Add meal').click(); p.wait_for_timeout(500)
        assert p.locator('.add-to-groceries-dialog').count() == 0, 'v761: no pop-up, the master list decides'
        items = p.evaluate('h760.plan()'); assert len(items) == 2 and items[1]['mealId'] == str(rid), items
        n = len(p.evaluate('h760.groceries()')); assert n > 0
        # v761 (O16): chevron opens the week card's actions
        r1 = p.locator('.extra-meal-row').nth(1); r1.locator('.side-arrow-toggle').click(); p.wait_for_timeout(500)
        labels = p.locator('.extra-meal-row').nth(1).locator('.side-action-grid>button').evaluate_all('bs=>bs.map(b=>b.getAttribute("aria-label")||b.textContent)')
        assert any('Edit recipe' in x for x in labels) and any('Groceries' in x for x in labels) and any('Scale' in x for x in labels) and any('Adjust' in x for x in labels), labels
        fav = any('avorite' in x for x in labels); assert not fav, labels  # v767: never Favorite on Other meals
        # v931 (S256): an open Other meal's icons line up under its name
        ends = p.evaluate("(()=>{const r=[...document.querySelectorAll('.extra-meal-row')].find(r=>r.querySelector('.side-action-grid svg'));return [r.querySelector('.inline-side-name').getBoundingClientRect().left,r.querySelector('.side-action-grid svg').getBoundingClientRect().left]})()"); assert abs(ends[0] - ends[1]) <= 3, ('icons under the name', ends)
        p.locator('.extra-meals-card').scroll_into_view_if_needed(); p.screenshot(path=str(OUT / (tag + '-2-open.png')))
        p.evaluate('h760.icons(true)'); p.wait_for_timeout(400); p.locator('.extra-meals-card').scroll_into_view_if_needed(); p.screenshot(path=str(OUT / (tag + '-2-icons.png')))
        order = p.locator('.extra-meal-row').nth(1).locator('.side-action-grid>button').evaluate_all('bs=>bs.map(b=>b.getAttribute("aria-label"))')
        p.evaluate('h760.icons(false)'); p.wait_for_timeout(300)
        assert [x.split(':')[0].split(' about')[0] for x in order][:6] == ['Open recipe', 'Edit recipe', 'Groceries', 'Ask AI', 'Scale', order[5].split(':')[0]], order
        # Scale 2x changes the grocery amounts
        p.locator('.extra-meal-row').nth(1).get_by_role('button', name='Scale', exact=True).click(); p.wait_for_timeout(300)
        p.locator('.recipe-scale-option[data-multiplier="2"]').click(); p.get_by_role('button', name='Apply recipe scale').click(); p.wait_for_timeout(400)
        texts = [g['text'] for g in p.evaluate('h760.groceries()')]; assert '4 bananas' in texts and len(texts) == n, texts
        # Groceries: the same Edit groceries as a week meal (S111); switch one off
        p.locator('.extra-meal-row').nth(1).get_by_role('button', name='Groceries', exact=True).click(); p.wait_for_timeout(500)
        assert p.locator('.grocery-include-switch').count() == 3, 'Edit groceries opened'
        p.screenshot(path=str(OUT / (tag + '-3-groceries.png')))
        p.locator('.grocery-include-switch').first.click(); p.get_by_role('button', name='Save', exact=True).click(); p.wait_for_timeout(600)
        p.evaluate('h760.week()'); p.wait_for_timeout(300)
        assert len(p.evaluate('h760.groceries()')) == n - 1, p.evaluate('h760.groceries()'); n -= 1
        # S113: a typed item opens to Groceries and Ask AI; its own ingredient list joins the grocery list
        p.locator('.extra-meal-row').first.locator('.side-arrow-toggle').click(); p.wait_for_timeout(400)
        tl = p.locator('.extra-meal-row').first.locator('.side-action-grid>button').evaluate_all('bs=>bs.map(b=>b.getAttribute("aria-label"))')
        assert tl == ['Edit side', 'Groceries', 'Pin'], tl  # v767: a simple side's actions plus Pin
        p.evaluate("()=>h760.setIngredients('Friday dessert: chocolate chip cookies')"); p.wait_for_timeout(300)
        names = {g['name'] for g in p.evaluate('h760.groceries()')}; assert 'Friday dessert: chocolate chip cookies' in names, names
        p.evaluate("()=>h760.setIngredients(null)"); p.evaluate('h760.week()'); p.wait_for_timeout(300)
        # typed name: tap to edit in place
        assert p.locator('.extra-meal-row').first.locator('button.extra-meal-name').count() == 0, 'the name is plain text'
        if p.locator('.extra-meal-row').first.locator('.inline-side-body').count() == 0: p.locator('.extra-meal-row').first.locator('.side-arrow-toggle').click(); p.wait_for_timeout(300)
        p.locator('.extra-meal-row').first.get_by_role('button', name='Edit side').click(); p.wait_for_timeout(300)
        p.locator('.name-edit-dialog input').fill('Friday dessert: brownies'); p.keyboard.press('Enter')  # v816 S166: rename window; p.wait_for_timeout(300)
        assert p.evaluate('h760.plan()')[0]['name'] == 'Friday dessert: brownies'
        # S114: opened row: times line sits right under the name
        r1 = p.locator('.extra-meal-row').nth(1)
        if r1.locator('.inline-side-body').count() == 0: r1.locator('.side-arrow-toggle').click(); p.wait_for_timeout(300)
        gap = p.evaluate("()=>{const r=document.querySelectorAll('.extra-meal-row')[1];return r.querySelector('.plan-side-details').getBoundingClientRect().top-r.querySelector('.extra-meal-name').getBoundingClientRect().bottom}")
        assert gap < 4, gap
        # S115: leaving Meals and coming back collapses everything
        p.get_by_role('button', name='Groceries', exact=True).last.click() if False else p.locator('#mealBottomNav [data-destination=grocery]').click(); p.wait_for_timeout(300)
        p.locator('#mealBottomNav [data-destination=top]').click(); p.wait_for_timeout(400)
        assert p.locator('.extra-meal-row .inline-side-body').count() == 0, 'collapsed on return'
        p.locator('.extra-meal-row').nth(1).locator('.side-arrow-toggle').click(); p.wait_for_timeout(300)
        # pin the recipe
        p.locator('.extra-meal-row').nth(1).locator('.extra-meal-pin-action').click(); p.wait_for_timeout(300)
        assert p.evaluate('h760.plan()')[1].get('pinned') is True
        assert p.locator('.extra-meal-row').nth(1).locator('.extra-meal-pin-action').get_attribute('aria-pressed') == 'true'
        # v767: Pin sits where Favorite would be (row 3); no Favorite; X only on the opened row
        labels = p.locator('.extra-meal-row').nth(1).locator('.inline-side-body .meal-inline-action').all_inner_texts()
        assert labels[5] == 'Unpin' and 'Favorite' not in labels, labels
        assert p.locator('.extra-meal-row').nth(0).locator('.extra-meal-remove').count() == 0 and p.locator('.extra-meal-row').nth(0).locator('.extra-meal-pin-mark').count() == 0 and p.locator('.extra-meal-row').nth(1).locator('.extra-meal-remove').count() == 1
        p.locator('.extra-meals-card').scroll_into_view_if_needed(); p.screenshot(path=str(OUT / (tag + '-4-card.png')))
        xs = p.evaluate("()=>[...document.querySelectorAll('.extra-meal-name')].map(e=>Math.round(e.getBoundingClientRect().left))"); assert len(set(xs)) == 1, xs
        over = p.evaluate("()=>{const c=document.querySelector('.extra-meals-card').getBoundingClientRect().right;return [...document.querySelectorAll('.extra-meals-card *')].filter(x=>x.getBoundingClientRect().right>c+0.5).length}")
        assert over == 0
        # S108: hold and drag the second row above the first
        n1 = p.locator('.extra-meal-row').nth(1).locator('.extra-meal-name').bounding_box(); n0 = p.locator('.extra-meal-row').first.bounding_box()
        p.mouse.move(n1['x'] + 20, n1['y'] + 8); p.mouse.down(); p.wait_for_timeout(600)
        p.mouse.move(n1['x'] + 20, n0['y'] + 4, steps=8); p.wait_for_timeout(100); p.screenshot(path=str(OUT / (tag + '-5-drag.png'))); p.mouse.up(); p.wait_for_timeout(400)
        assert [x.get('mealId') for x in p.evaluate('h760.plan()')] == [str(rid), None], p.evaluate('h760.plan()')
        p.locator('#undo').dispatch_event('click'); p.wait_for_timeout(400)
        assert [x.get('mealId') for x in p.evaluate('h760.plan()')] == [None, str(rid)], 'Undo puts the order back'
        # S109: grouped Groceries view gives the Other meal its own heading
        p.evaluate('h760.groupedGroceries()'); p.wait_for_timeout(500)
        titles = p.locator('.grocery-extra-section .grocery-meal-title').all_inner_texts(); assert any('Strawberry banana' in x for x in titles), titles
        p.locator('.grocery-extra-section').last.scroll_into_view_if_needed(); p.screenshot(path=str(OUT / (tag + '-6-grouped.png')))
        p.evaluate('h760.week()'); p.wait_for_timeout(300)
        # recipe name opens the recipe
        p.locator('.extra-meal-row').nth(1).locator('.extra-meal-name').click(); p.wait_for_timeout(600)
        assert p.locator('.recipe-viewer, [aria-label="Edit Recipe"]').count() > 0, 'recipe opens'
        p.go_back(); p.wait_for_timeout(500); p.evaluate('h760.week()'); p.wait_for_timeout(300)
        # remove the typed one, then Undo
        p.locator('.extra-meal-row').first.locator('.side-arrow-toggle').click(); p.wait_for_timeout(300)
        p.locator('.extra-meal-row').first.locator('.extra-meal-remove').click(); p.wait_for_timeout(300)
        assert len(p.evaluate('h760.plan()')) == 1
        p.locator('#undo').dispatch_event('click'); p.wait_for_timeout(500)
        assert len(p.evaluate('h760.plan()')) == 2, 'Undo brings it back'
        # Start next week: typed one clears; pinned recipe stays with fresh groceries
        p.evaluate('h760.roll()'); p.wait_for_timeout(300)
        items = p.evaluate('h760.plan()'); assert len(items) == 1 and items[0]['mealId'] == str(rid), items
        g = p.evaluate('h760.groceries()'); assert len(g) == n and not any(x['checked'] for x in g), g
        # removing it takes its unchecked groceries off the list
        p.locator('.extra-meal-row').first.locator('.side-arrow-toggle').click(); p.wait_for_timeout(300)
        p.locator('.extra-meal-row').first.locator('.extra-meal-remove').click(); p.wait_for_timeout(300)
        assert p.evaluate('h760.plan()') == [] and p.evaluate('h760.groceries()') == []
        assert not e, e
        print(name, 'OK'); c.close()
    b.close()
