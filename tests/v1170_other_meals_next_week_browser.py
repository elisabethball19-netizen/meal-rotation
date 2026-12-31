"""S421, S422 (v1170): Next week shows, shops for and prints the pinned Other meals, what is skipped or restored there counts for that week only, and its + adds meals that start next week (one, a typed one, or several that take turns).
Run: python3 tests/v1170_other_meals_next_week_browser.py [index.html] (360px shots in /tmp/v1170)"""
import os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
exec((Path(__file__).parent / 'v756_short_editor_browser.py').read_text().split("def shown")[0].split('"""', 2)[2])
OUT = Path(os.environ.get('V1170_OUT', '/tmp/v1170')); OUT.mkdir(parents=True, exist_ok=True)
t.base.HOOK += """window.h1170={
 plan:()=>mealPlans.find(p=>p.id===activePlanId),
 seed:()=>{const base=meals.find(x=>x.cat&&!x.leftoversCard&&!x.spiceMix),add=(id,name,ing)=>meals.some(m=>m.id===id)||meals.push({...JSON.parse(JSON.stringify(base)),id,name,ingredients:[ing],linkedMealIds:[],linkGroup:undefined,rotation:false,recipeStatus:'up-next',upNextStar:false});
  add(9001,'Pinto Beans in the Instant Pot with garlic, onion and smoked paprika','4 cups pinto beans');add(9002,'Crisp Green Juice','3 cucumbers');add(9003,'Ruby Berry & Root Juice','4 beets');add(9004,'Banana Bread','5 bananas');
  h1170.plan().extraMealsV1=[{id:'f',name:'Family night',pinned:true,ingredients:[{id:'i1',text:'2 bags popcorn'}]},{id:'j',name:'Mix it up',groupIds:[],mealIds:['9002','9003'],mealId:'9002',turns:{}},{id:'p',mealId:'9001',pinned:true,scale:2},{id:'o',mealId:'9004'}];
  saveActiveMealPlan(false);persist();h1170.home()},
 seed2:()=>{h1170.seed(true);const p=h1170.plan();p.extraMealsV1=p.extraMealsV1.filter(x=>x.id!=='o');saveActiveMealPlan(false);h1170.home()},
 empty:()=>{delete h1170.plan().extraMealsV1;saveActiveMealPlan(false);h1170.home()},
 home:(week=0)=>{showTop=true;setMasterCategoriesView(false);groceryTabActive=false;aiTabActive=false;allMealsActive=false;rotationWeekOffset=week;renderList()},
 list:()=>JSON.parse(JSON.stringify(extraMeals(h1170.plan()))),
 page:()=>[...document.querySelectorAll('.extra-meal-row')].map(r=>r.dataset.extraId.split(':')[0]+(r.classList.contains('side-sometimes-off')?'-':'')).join(' '),
 buy:period=>[...new Set(getGroceryContributions(false,period).filter(g=>g.extraMeal).map(g=>g.extraMealId))].join(' '),
 ids:(period,id)=>getGroceryContributions(false,period).filter(g=>g.extraMealId===id).map(g=>[g.id,g.line]),
 printed:n=>printWeekData(n,{shop:false}).also,
 roll:()=>{const p=h1170.plan(),w=mealPlanWeekStart(p);w.setDate(w.getDate()+7);p.mealPlanWeekStartV1=cookingLocalDate(w);if(p.rotationCalendar)p.rotationCalendar.weekStart=cookingLocalDate(w);rollExtraMeals([p]);renderList({readOnly:true})},
 valid:()=>{try{validateBackupCore({...startupCore(JSON.parse(localStorage.getItem('mealRotationDataV1'))),mealPlans:JSON.parse(localStorage.getItem(mealPlansKey))});return true}catch(e){return e.message}},
 closedBefore:()=>localStorage.setItem(PLANNED_CARDS_KEY,JSON.stringify(['@extras|'+activePlanId])),
 row:id=>JSON.parse(JSON.stringify(allExtraMeals(h1170.plan()).find(x=>x.id===id)||null)),
 all:()=>JSON.parse(JSON.stringify(allExtraMeals(h1170.plan())))
};"""
with sync_playwright() as pw:
    b = pw.chromium.launch()
    for name in sys.argv[1:] or ['index.html', 'meal-rotation-test.html']:
        tag = name.split('.')[0]
        c, p, e, prefix = t.setup(b, name); p.set_viewport_size({'width': 360, 'height': 740})
        p.add_style_tag(content='#aiToast{display:none!important}')
        J = lambda s: p.evaluate('h1170.' + s)
        def home(w=0): J('home(%d)' % w); p.wait_for_timeout(350)
        card = p.locator('.extra-meals-card')
        def shot(n): card.scroll_into_view_if_needed(); p.wait_for_timeout(300); p.screenshot(path=str(OUT / (tag + '-' + n + '.png')))
        undo = lambda: (p.locator('#undo').dispatch_event('click'), p.wait_for_timeout(500))
        row = lambda i: p.locator('.extra-meal-row[data-extra-id^="%s"]' % i)
        def act(i, n):
            if row(i).locator('.side-action-grid').count() == 0: row(i).locator('.side-arrow-toggle').click(); p.wait_for_timeout(450)
            row(i).get_by_role('button', name=n, exact=True).click(); p.wait_for_timeout(400)
        def skip(i, how): act(i, 'Skip meal'); p.locator('.recipe-bulk-dialog').get_by_role('button', name=how).click(); p.wait_for_timeout(500)
        # nothing in it: the + on both weeks; one closed in v1169 is open again
        plus = card.get_by_role('button', name='Add another meal'); J('closedBefore()'); J('empty()'); p.wait_for_timeout(300); assert plus.count() == 1 and card.locator('.right-chevron').count() == 0; home(1); assert plus.count() == 1; shot('0-empty-next')
        J('seed()'); p.wait_for_timeout(400); shot('1-this-week'); assert J('page()') == 'f j p o'
        x = lambda q: p.locator(q).first.evaluate('n=>{const r=n.querySelector("svg").getBoundingClientRect();return r.left+r.width/2}')
        print('plus x', x('.extra-meals-head .serving-icon-action'), 'day arrow x', x('.plan-meal-card .meal-actions-toggle'), 'pin x', x('.extra-meal-pin-mark'))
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
        # the + on Next week: X changes nothing; one meal is next week's only
        pick = p.locator('.serving-add-dialog'); foot = lambda n: (getattr(pick.locator('.serving-dialog-footer button'), n).click(), p.wait_for_timeout(700))
        tick = lambda i: pick.locator('.serving-tick-row[data-meal-id="%s"] input' % i)
        def find(text): pick.locator('input[placeholder^="Search recipes"]').fill(text); p.wait_for_timeout(300)
        def add(*names):
            plus.click(); p.wait_for_timeout(500)
            for i, n in names: find(n); tick(i).click(); p.wait_for_timeout(150)
        J('seed2()'); home(1); was = J('all()'); add((9004, 'Banana')); shot('4-window'); foot('last'); assert J('all()') == was
        add((9004, 'Banana')); foot('first'); new = J('all()')[-1]; assert new['ahead'] and new['mealId'] == '9004' and 'pinned' not in new, new
        assert len(J('page()').split()) == 4 and J("buy('next')").split()[-1] == new['id'] and new['id'] not in J("buy('current')") and 'Banana Bread' in J('printed(1)') and 'Banana Bread' not in J('printed(0)')
        assert J('valid()') is True; undo(); assert J('all()') == was; p.locator('#redo').dispatch_event('click'); p.wait_for_timeout(500); assert J('all()')[-1]['ahead']
        add((9004, 'Banana')); foot('first'); assert 'already in Other meals next week' in pick.inner_text(); foot('last')
        # typed one
        plus.click(); p.wait_for_timeout(500); find('Lemonade with a lot of mint for the picnic'); assert 'for next week' in pick.inner_text(); pick.locator('.serving-add-simple').click(); p.wait_for_timeout(500)
        if pick.count(): foot('first')
        typed = J('all()')[-1]; assert typed['ahead'] and typed['name'].startswith('Lemonade'), typed; shot('5-added')
        # this week never shows them; dragging, pinning or skipping this week keeps them
        home(); assert J('page()') == 'f j p'; g = row('f').locator('.extra-meal-name').bounding_box(); card.scroll_into_view_if_needed(); p.wait_for_timeout(200)
        g = row('f').locator('.extra-meal-name').bounding_box(); last = p.locator('.extra-meal-row').last.bounding_box(); p.mouse.move(g['x'] + 20, g['y'] + 15); p.mouse.down(); p.wait_for_timeout(1300); p.mouse.move(g['x'] + 20, last['y'] + last['height'] + 5, steps=5); p.mouse.up(); p.wait_for_timeout(500)
        assert [x['id'] for x in J('all()')] == ['j', 'p', 'f', new['id'], typed['id']], J('all()')
        skip('f', 'Just this week'); act('f', 'Restore meal'); act('f', 'Unpin'); act('f', 'Pin'); assert len(J('all()')) == 5
        # on Next week it has every action: skip, restore, pin, scale, X
        home(1); i = new['id']; skip(i, 'Just next week'); assert J('row("%s")' % i)['skipped'] == 'week' and i not in J("buy('next')"); act(i, 'Restore meal'); assert i in J("buy('next')")
        act(i, 'Pin'); assert J('row("%s")' % i)['pinned'] and J('row("%s")' % i)['ahead']; act(i, 'Unpin'); assert i in J('page()'), 'it stays'
        shot('6-open'); assert row(i).get_by_role('button', name='Scale', exact=True).count() == 1; row(i).locator('.extra-meal-remove').click(); p.wait_for_timeout(400); assert i not in J('page()') and J('row("%s")' % i) is None; undo(); assert i in J('page()')
        # Start next week: they are this week's, ticks made ahead stay, and the week after they are gone
        ahead = J("ids('next','%s')" % i); assert ahead; J('roll()'); home(); assert J('page()').split() == ['j', 'p', 'f', i, typed['id']] and J("ids('current','%s')" % i) == ahead and not any('ahead' in x for x in J('all()')); shot('7-started')
        home(1); assert J('page()') == 'j p f'; J('roll()'); home(); assert J('page()') == 'j p f'
        # a meal of this week can be added for next week as well
        J('seed()'); home(1); add((9004, 'Banana')); foot('first'); home(); assert J('page()') == 'f j p o'; J('roll()'); assert len(J('page()').split()) == 4 and 'o' not in J('page()').split()
        # several take turns from next week on; a pinned one among them stays this week and is not there twice after
        J('seed()'); home(1); add((9001, 'Pinto'), (9004, 'Banana')); foot('first'); turn = J('all()')[-1]
        assert turn['ahead'] and turn['groupIds'] == [] and sorted(turn['mealIds']) == ['9001', '9004'] and turn['mealId'] == '9001' and turn['scale'] == 2, turn
        assert J('page()') == 'f j ' + turn['id'] and J("buy('next')") == 'f j ' + turn['id']; home(); assert J('page()') == 'f j p o' and J("buy('current')") == 'f j p o' and 'pinned' not in J('row("p")')
        home(1); act(turn['id'], 'Change meal'); p.locator('.recipe-bulk-dialog').get_by_text('Banana Bread').click(); p.wait_for_timeout(500); assert J('row("%s")' % turn['id'])['mealId'] == '9004'
        J('roll()'); home(); assert J('page()') == 'f j ' + turn['id'] and J('row("%s")' % turn['id'])['mealId'] == '9004' and not J('row("%s")' % turn['id']).get('turns'); J('roll()'); assert J('row("%s")' % turn['id'])['mealId'] == '9001'
        assert e == [], e
        c.close(); print(name, 'PASS')
    b.close()
