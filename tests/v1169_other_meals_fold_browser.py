"""S421 (v1169): Other meals folds and stays as left on both weeks; Next week shows, shops for and prints the pinned ones, and what is skipped or restored there counts for that week only.
Run: python3 tests/v1169_other_meals_fold_browser.py [index.html] (360px shots in /tmp/v1169)"""
import os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
exec((Path(__file__).parent / 'v756_short_editor_browser.py').read_text().split("def shown")[0].split('"""', 2)[2])
OUT = Path(os.environ.get('V1169_OUT', '/tmp/v1169')); OUT.mkdir(parents=True, exist_ok=True)
t.base.HOOK += """window.h1169={
 plan:()=>mealPlans.find(p=>p.id===activePlanId),
 seed:()=>{const base=meals.find(x=>x.cat&&!x.leftoversCard&&!x.spiceMix),add=(id,name,ing)=>meals.push({...JSON.parse(JSON.stringify(base)),id,name,ingredients:[ing],linkedMealIds:[],linkGroup:undefined,rotation:false,recipeStatus:'up-next',upNextStar:false});
  add(9001,'Pinto Beans in the Instant Pot with garlic, onion and smoked paprika','4 cups pinto beans');add(9002,'Crisp Green Juice','3 cucumbers');add(9003,'Ruby Berry & Root Juice','4 beets');add(9004,'Banana Bread','5 bananas');
  h1169.plan().extraMealsV1=[{id:'f',name:'Family night',pinned:true,ingredients:[{id:'i1',text:'2 bags popcorn'}]},{id:'j',name:'Mix it up',groupIds:[],mealIds:['9002','9003'],mealId:'9002',turns:{}},{id:'p',mealId:'9001',pinned:true,scale:2},{id:'o',mealId:'9004'}];
  saveActiveMealPlan(false);persist();h1169.home()},
 empty:()=>{delete h1169.plan().extraMealsV1;saveActiveMealPlan(false);h1169.home()},
 home:(week=0)=>{showTop=true;setMasterCategoriesView(false);groceryTabActive=false;aiTabActive=false;allMealsActive=false;rotationWeekOffset=week;renderList()},
 list:()=>JSON.parse(JSON.stringify(extraMeals(h1169.plan()))),
 page:()=>[...document.querySelectorAll('.extra-meal-row')].map(r=>r.dataset.extraId.split(':')[0]+(r.classList.contains('side-sometimes-off')?'-':'')).join(' '),
 buy:period=>[...new Set(getGroceryContributions(false,period).filter(g=>g.extraMeal).map(g=>g.extraMealId))].join(' '),
 ids:(period,id)=>getGroceryContributions(false,period).filter(g=>g.extraMealId===id).map(g=>[g.id,g.line]),
 printed:n=>printWeekData(n,{shop:false}).also,
 roll:()=>{const p=h1169.plan(),w=mealPlanWeekStart(p);w.setDate(w.getDate()+7);p.mealPlanWeekStartV1=cookingLocalDate(w);if(p.rotationCalendar)p.rotationCalendar.weekStart=cookingLocalDate(w);rollExtraMeals([p]);renderList({readOnly:true})},
 valid:()=>{try{validateBackupCore({...startupCore(JSON.parse(localStorage.getItem('mealRotationDataV1'))),mealPlans:JSON.parse(localStorage.getItem(mealPlansKey))});return true}catch(e){return e.message}},
 closed:()=>[...plannedCardsClosed()]
};"""
with sync_playwright() as pw:
    b = pw.chromium.launch()
    for name in sys.argv[1:] or ['index.html', 'meal-rotation-test.html']:
        tag = name.split('.')[0]
        c, p, e, prefix = t.setup(b, name); p.set_viewport_size({'width': 360, 'height': 740})
        p.add_style_tag(content='#aiToast{display:none!important}')
        J = lambda s: p.evaluate('h1169.' + s)
        def home(w=0): J('home(%d)' % w); p.wait_for_timeout(350)
        card = p.locator('.extra-meals-card'); arrow = card.locator('.extra-meals-fold')
        def shot(n): card.scroll_into_view_if_needed(); p.wait_for_timeout(300); p.screenshot(path=str(OUT / (tag + '-' + n + '.png')))
        undo = lambda: (p.locator('#undo').dispatch_event('click'), p.wait_for_timeout(500))
        row = lambda i: p.locator('.extra-meal-row[data-extra-id^="%s"]' % i)
        def act(i, n):
            if row(i).locator('.side-action-grid').count() == 0: row(i).locator('.side-arrow-toggle').click(); p.wait_for_timeout(450)
            row(i).get_by_role('button', name=n, exact=True).click(); p.wait_for_timeout(400)
        def skip(i, how): act(i, 'Skip meal'); p.locator('.recipe-bulk-dialog').get_by_role('button', name=how).click(); p.wait_for_timeout(500)
        # nothing in it: only the +, no arrow, nothing on Next week
        J('empty()'); p.wait_for_timeout(300); assert arrow.count() == 0 and card.get_by_role('button', name='Add another meal').count() == 1; shot('0-empty'); home(1); assert card.count() == 0
        J('seed()'); p.wait_for_timeout(400); shot('1-this-week'); assert J('page()') == 'f j p o'
        x = lambda q: p.locator(q).first.evaluate('n=>{const r=n.querySelector("svg").getBoundingClientRect();return r.left+r.width/2}')
        print('arrow x', x('.extra-meals-fold'), 'day arrow x', x('.plan-meal-card .meal-actions-toggle'), 'pin x', x('.extra-meal-pin-mark'))
        # Next week: pinned ones and the next juice, not the one-time one
        home(1); assert J('page()') == 'f j p', J('page()'); shot('2-next-week'); assert p.evaluate('document.documentElement.scrollWidth') <= 360
        assert J("buy('next')") == 'f j p' and J("buy('current')") == 'f j p o'
        assert J('printed(1)')[:2] == ['Family night', 'Ruby Berry & Root Juice'] and len(J('printed(1)')) == 3 and len(J('printed(0)')) == 4
        # skipped ahead: only next week; the same row a week later agrees; Undo is one step
        skip('p', 'Just next week'); assert J('page()') == 'f j p-' and J("buy('next')") == 'f j' and J("buy('current')") == 'f j p o' and 'the week after' in row('p').inner_text(), row('p').inner_text(); shot('3-skipped-ahead')
        assert 'next' in J('list()')[2] and J('valid()') is True and len(J('printed(1)')) == 2
        undo(); assert J('page()') == 'f j p' and 'next' not in J('list()')[2]
        skip('p', 'Just next week'); act('p', 'Restore meal'); assert J("buy('next')") == 'f j p'
        skip('p', 'Just next week'); J('roll()'); home(); assert J('page()') == 'f j p-' and J("buy('current')") == 'f j' and 'next' not in J('list()')[2]
        home(1); assert J('page()') == 'f j p', 'and back the week after'
        # groceries ticked ahead keep their id, and the scale stays
        ahead = J("ids('next','p')"); assert ahead and '8' in ahead[0][1], ahead; J('roll()'); assert J("ids('current','p')") == ahead
        # just this week: normal next week; until restored: crossed out on both; restored ahead: back next week only
        home(); skip('f', 'Just this week'); home(1); assert J('page()') == 'f j p'
        home(); act('f', 'Restore meal'); home(1); skip('f', 'Just next week'); act('f', 'Restore meal'); home(); skip('f', 'Until I restore it')
        home(1); assert J('page()') == 'f- j p' and J("buy('next')") == 'j p', 'until counts for next week whatever was chosen there before'; shot('4-until')
        act('f', 'Restore meal'); assert J('page()') == 'f j p'; home(); assert J('page()') == 'f- j p'; J('roll()'); assert J('page()') == 'f j p' and 'skipped' not in J('list()')[0]
        # skip next week, then something this week: next week keeps its own choice
        home(1); skip('p', 'Just next week'); home(); skip('p', 'Just this week'); act('p', 'Restore meal'); home(1); assert J('page()') == 'f j p-'
        # unpinned it leaves next week and stays this week; pinned again it is back, not skipped
        act('p', 'Unpin'); assert J('page()') == 'f j'; home(); assert J('page()') == 'f j p'; act('p', 'Pin'); home(1); assert J('page()') == 'f j p'
        # the arrow closes it, on both weeks, after a reload too; a second tap or the heading opens it
        arrow.click(); p.wait_for_timeout(250); assert J('page()') == '' and arrow.get_attribute('aria-expanded') == 'false'; shot('5-closed-next')
        assert J("buy('next')") == 'f j p', 'closed still shops'; home(); assert J('page()') == '' and arrow.get_attribute('aria-label') == 'Show Other meals'; shot('6-closed-this')
        h = card.evaluate('n=>n.offsetHeight'); print('closed height', h, 'day', p.locator('.plan-meal-card:not(.past-day-collapsed)').evaluate_all('a=>Math.min(...a.map(n=>n.offsetHeight))'))
        assert J('closed()') == ['@extras|' + p.evaluate('h1169.plan().id')]
        card.locator('.extra-meals-head>strong').click(); p.wait_for_timeout(200); assert J('page()') == 'f j p'
        # adding one opens it; Cancel leaves it closed
        arrow.click(); pick = p.locator('.serving-add-dialog'); add = lambda: (card.get_by_role('button', name='Add another meal').click(), p.wait_for_timeout(500))
        add(); pick.locator('.serving-dialog-footer button').last.click(); p.wait_for_timeout(400); assert J('page()') == ''
        add(); pick.locator('input[placeholder^="Search recipes"]').fill('Lemonade'); p.wait_for_timeout(300)
        pick.locator('.serving-dialog-footer button').first.click(); p.wait_for_timeout(700); assert len(J('page()').split()) == 4 and arrow.get_attribute('aria-expanded') == 'true', J('page()')
        # hold and drag still sorts after folding and opening
        arrow.click(); arrow.click(); p.wait_for_timeout(200); card.scroll_into_view_if_needed(); p.wait_for_timeout(200)
        g = row('f').locator('.extra-meal-name').bounding_box(); last = p.locator('.extra-meal-row').last.bounding_box(); p.mouse.move(g['x'] + 20, g['y'] + 15); p.mouse.down(); p.wait_for_timeout(1300); p.mouse.move(g['x'] + 20, last['y'] + last['height'] + 5, steps=5); p.mouse.up(); p.wait_for_timeout(500)
        assert J('list()')[-1]['id'] == 'f', J('list()')
        assert e == [], e
        c.close(); print(name, 'PASS')
    b.close()
