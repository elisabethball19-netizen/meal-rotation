"""O55, O56 (v1162): meals that take turns in Other meals, one a week: several recipes or a whole group ticked under the +, changed on the Mix it up line.
Taking over pinned ones, Shopping List for both weeks, Change meal, Skip, Next week, Start next week, Undo, Back, delete/move/rename, backup, print.
Run: python3 tests/v1161_group_turns_browser.py (360px shots in /tmp/v1161)"""
import os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
exec((Path(__file__).parent / 'v756_short_editor_browser.py').read_text().split("def shown")[0].split('"""', 2)[2])
OUT = Path(os.environ.get('V1161_OUT', '/tmp/v1161')); OUT.mkdir(parents=True, exist_ok=True)
t.base.HOOK += """window.h1161={
 plan:()=>mealPlans.find(p=>p.id===activePlanId),
 seed:()=>{const base=meals.find(x=>x.cat&&!x.leftoversCard&&!x.spiceMix),add=(id,name,ing,cat,extra={})=>meals.push({...JSON.parse(JSON.stringify(base)),id,name,ingredients:[ing],cat,linkedMealIds:[],linkGroup:undefined,rotation:false,recipeStatus:'up-next',upNextStar:false,...extra});
  cats.push('Juices');groupIdentity('Juices',true);const v=JSON.parse(localStorage.getItem(GROUP_ROTATION_KEY)||'{}');v[groupIdentity('Juices')]=false;localStorage.setItem(GROUP_ROTATION_KEY,JSON.stringify(v));
  add(9001,'Crisp Green Juice','3 cucumbers','Juices',{linkGroup:'lg-green'});add(9002,'Ruby Berry & Root Juice with ginger, lemon and honey','4 beets','Juices');add(9003,'Carrot Sunrise Juice','9 carrots','Juices');
  add(9011,'Crisp Green Juice','3 cucumbers',base.cat,{linkGroup:'lg-green'});
  h1161.plan().extraMealsV1=[{id:'f',name:'Family night',pinned:true},{id:'g',mealId:'9011',pinned:true,skipped:'week'},{id:'r',mealId:'9002',pinned:true,scale:2},{id:'once',name:'Lemonade'}];
  localStorage.setItem(UP_NEXT_ORDER_KEY,JSON.stringify([...normalizedUpNextOrder().filter(id=>!/^90/.test(id)),'9001','9011','9002','9003']));saveActiveMealPlan(false);persist();h1161.home()},
 edit:()=>openMasterCategoryEditMenu('Juices'),old:()=>{h1161.plan().extraMealsV1=[{id:'f',name:'Family night',pinned:true},{id:'old',groupId:groupIdentity('Juices'),name:'Juices',mealId:'9002',turns:{}}];saveActiveMealPlan(false);h1161.home()},
 start:()=>openRotateOptions(),
 home:(week=0)=>{showTop=true;setMasterCategoriesView(false);groceryTabActive=false;aiTabActive=false;allMealsActive=false;rotationWeekOffset=week;renderList()},
 list:()=>JSON.parse(JSON.stringify(extraMeals(h1161.plan()))),turn:()=>h1161.list().find(x=>x.groupIds),next:()=>JSON.parse(JSON.stringify(nextWeekExtras(h1161.plan()))).find(x=>x.groupIds)||null,
 stored:()=>{const d=JSON.parse(localStorage.getItem(mealPlansKey));return d.plans.find(p=>p.id===d.activeId).extraMealsV1},
 buy:period=>getGroceryContributions(false,period).filter(g=>g.extraMeal).map(g=>g.mealName.split(' ')[0]),
 ids:period=>getGroceryContributions(false,period).filter(g=>g.extraMeal&&g.extraMealId===h1161.turn().id).map(g=>g.id),
 roll:()=>{const p=h1161.plan(),w=mealPlanWeekStart(p);w.setDate(w.getDate()+7);p.mealPlanWeekStartV1=cookingLocalDate(w);if(p.rotationCalendar)p.rotationCalendar.weekStart=cookingLocalDate(w);rollExtraMeals([p]);renderList({readOnly:true})},
 rename:()=>saveGroupEdit('Juices','Fresh juices',{weekly:false,nights:null,auto:false,sides:null,extras:[]}),
 end:()=>{const d=mealPlanWeekStart(h1161.plan());d.setDate(d.getDate()+6);return cookingLocalDate(d)},
 printed:n=>printWeekData(n,{shop:false}).also,
 move:(id,cat)=>{meals.find(m=>m.id===id).cat=cat;persist();renderList({readOnly:true})},
 del:()=>removeMealCategory('Juices','move','__unassigned__'),
 valid:patch=>{const plans=JSON.parse(localStorage.getItem(mealPlansKey)),x=plans.plans.find(p=>p.id===plans.activeId).extraMealsV1.find(x=>x.groupIds);Object.assign(x,patch);try{validateBackupCore({...startupCore(JSON.parse(localStorage.getItem('mealRotationDataV1'))),mealPlans:plans});return true}catch(e){return e.message}}
};"""
with sync_playwright() as pw:
    b = pw.chromium.launch()
    for name in sys.argv[1:] or ['index.html', 'meal-rotation-test.html']:
        tag = name.split('.')[0]
        c, p, e, prefix = t.setup(b, name); p.set_viewport_size({'width': 360, 'height': 740})
        p.add_style_tag(content='#aiToast{display:none!important}')
        J = lambda s: p.evaluate('h1161.' + s)
        J('seed()'); p.wait_for_timeout(500)
        shot = lambda n: p.screenshot(path=str(OUT / (tag + '-' + n + '.png')))
        undo = lambda: (p.locator('#undo').dispatch_event('click'), p.wait_for_timeout(500))
        redo = lambda: (p.locator('#redo').dispatch_event('click'), p.wait_for_timeout(500))
        row = p.locator('.extra-meal-row:has(.extra-meal-group)')
        btn = lambda n: row.get_by_role('button', name=n, exact=True)
        def openrow():
            if row.locator('.side-action-grid').count() == 0: row.locator('.side-arrow-toggle').click(); p.wait_for_timeout(500)
        dlg = p.locator('.recipe-bulk-dialog')
        before = J('list()')
        pick = p.locator('.serving-add-dialog')
        head = lambda g: pick.locator('.master-category-card[data-group="%s"] .serving-tick-head input' % g)
        def fold(g): pick.locator('.master-category-card[data-group="%s"] .master-category-title' % g).click(); p.wait_for_timeout(500)
        tick = lambda i: pick.locator('.serving-tick-row[data-meal-id="%s"] input' % i)
        def plus(): J('home()'); p.wait_for_timeout(300); p.get_by_role('button', name='Add another meal').click(); p.wait_for_timeout(500)
        def save(): pick.locator('.serving-dialog-footer button').first.click(); p.wait_for_timeout(700)
        # the +: X changes nothing; a whole group takes over the pinned juices in one Undo step
        plus(); head('Juices').click(); p.wait_for_timeout(300); fold('Juices'); shot('1-pick-group'); assert pick.get_by_text('take turns, one each week').count() == 1
        pick.locator('.serving-dialog-footer button').last.click(); p.wait_for_timeout(400); assert J('list()') == before
        # one tick is just that meal, and not a second time
        plus(); fold('Juices'); tick(9003).click(); save(); assert J('list()')[-1]['mealId'] == '9003' and J('turn()') is None; undo(); assert J('list()') == before
        plus(); fold('Juices'); tick(9001).click(); save(); assert 'already in Other meals' in pick.inner_text(); pick.locator('.serving-dialog-footer button').last.click(); p.wait_for_timeout(400)
        plus(); head('Juices').click(); save()
        assert [x['id'] for x in J('list()')] == ['f', 'r', 'once'], J('list()')
        turn = J('turn()'); assert turn['mealId'] == '9002' and turn['scale'] == 2 and 'pinned' not in turn, turn
        assert J("buy('current')") == ['Ruby'], J("buy('current')")
        undo(); assert J('list()') == before, 'one Undo'; redo(); assert J('turn()')['mealId'] == '9002'
        # shown once, with the group's name; same buttons, nothing jumps
        J('home()'); p.wait_for_timeout(400); assert row.count() == 1 and row.inner_text().startswith('Juices: Ruby'), row.inner_text()
        p.locator('.extra-meals-card').scroll_into_view_if_needed(); shot('2-closed')
        openrow(); order = row.locator('.side-action-grid>button').evaluate_all('bs=>bs.map(b=>b.textContent.trim())'); print(order)
        assert order[-5:] == ['Skip meal', 'Scale', 'Change meal', 'Adjust', 'Ask AI'], order
        p.locator('.extra-meals-card').scroll_into_view_if_needed(); p.wait_for_timeout(300); shot('3-open')
        assert p.evaluate('document.documentElement.scrollWidth') <= 360
        # Next week: the next one in turn, on its Shopping List and in print
        assert J('next()')['mealId'] == '9001' and J("buy('next')") == ['Crisp'] and J("buy('both')") == ['Ruby', 'Crisp']
        assert J("buy('none')") == [] and J('printed(1)') == ['Family night', 'Crisp Green Juice'] and len(J('printed(0)')) == 3
        # Change meal: Back cancels, a pick is one tap, the scale stays with the old juice
        btn('Change meal').click(); p.wait_for_timeout(300); shot('4-pick'); assert dlg.locator('input[type=radio]').count() == 3
        p.go_back(); p.wait_for_timeout(400); assert dlg.count() == 0 and J('turn()')['mealId'] == '9002'
        btn('Change meal').click(); p.wait_for_timeout(300); dlg.get_by_text('Carrot Sunrise Juice').click(); p.wait_for_timeout(500)
        assert J('turn()')['mealId'] == '9003' and 'scale' not in J('turn()') and J("buy('current')") == ['Carrot'] and dlg.count() == 0
        undo(); assert J('turn()')['mealId'] == '9002' and J('turn()')['scale'] == 2
        # Next week page: its own row, chosen and skipped ahead, this week untouched
        J('home(1)'); p.wait_for_timeout(500); assert row.count() == 1 and 'Crisp Green' in row.inner_text() and p.locator('.extra-meal-row').count() == 2
        openrow(); p.locator('.extra-meals-card').scroll_into_view_if_needed(); p.wait_for_timeout(300); shot('5-next-week')
        assert btn('Scale').count() == 0 and row.locator('.extra-meal-remove').count() == 0
        btn('Change meal').click(); p.wait_for_timeout(300); assert 'next week' in dlg.inner_text(); dlg.get_by_text('Carrot Sunrise Juice').click(); p.wait_for_timeout(500)
        assert J('next()')['mealId'] == '9003' and J('turn()')['mealId'] == '9002' and J("buy('next')") == ['Carrot']
        openrow(); btn('Skip meal').click(); p.wait_for_timeout(300); dlg.get_by_role('button', name='Just next week').click(); p.wait_for_timeout(500)
        assert J("buy('next')") == [] and J("buy('current')") == ['Ruby'] and 'next week' in row.inner_text(); btn('Restore meal').click(); p.wait_for_timeout(500); assert J("buy('next')") == ['Carrot']
        undo(); undo(); undo(); assert J('next()')['mealId'] == '9001', J('next()')
        # weeks: Ruby, Green, Carrot, Ruby; next week's list keeps its ids, so ticks carry over
        ahead = J("ids('next')"); assert ahead; J('home()'); J('roll()'); p.wait_for_timeout(300)
        assert J('turn()')['mealId'] == '9001' and J("ids('current')") == ahead, (ahead, J("ids('current')"))
        assert [x['id'] for x in J('list()')] == ['f', 'r'], 'one-time ones still leave'
        # a skipped juice keeps its turn
        openrow(); btn('Skip meal').click(); p.wait_for_timeout(300); dlg.get_by_role('button', name='Just this week').click(); p.wait_for_timeout(500)
        assert J("buy('current')") == [] and 'comes up again' in row.inner_text(); shot('6-skipped'); J('roll()'); assert J('turn()')['mealId'] == '9001' and 'skipped' not in J('turn()')
        # a swapped-out one comes next
        J('roll()'); assert J('turn()')['mealId'] == '9003'; openrow(); btn('Change meal').click(); p.wait_for_timeout(300); dlg.get_by_text('Ruby Berry').click(); p.wait_for_timeout(500); J('roll()'); assert J('turn()')['mealId'] == '9003', J('turn()')
        J('roll()'); assert J('turn()')['mealId'] == '9001'; J('roll()'); assert J('turn()')['mealId'] == '9002'
        # until restored
        openrow(); btn('Skip meal').click(); p.wait_for_timeout(300); dlg.get_by_role('button', name='Until I restore it').click(); p.wait_for_timeout(500); J('roll()'); J('roll()')
        assert J('turn()')['skipped'] == 'until' and J('turn()')['mealId'] == '9002' and J("buy('next')") == []; openrow(); btn('Restore meal').click(); p.wait_for_timeout(500)
        # backup values
        assert [J('valid(%s)' % v) for v in ['{}', '{groupIds:5}', '{turns:[1]}', '{next:"x"}']] == [True] + ['Invalid other meals'] * 3
        # rename keeps it; moving this week's recipe out hands over; reload keeps it; empty group; delete
        J('rename()'); p.wait_for_timeout(400); assert row.inner_text().startswith('Fresh juices: '), row.inner_text(); undo(); assert J('turn()')['name'] == 'Juices'
        kept = J('stored()'); assert any(x.get('groupIds') for x in kept)
        J("move(9002,'')"); assert J('turn()')['mealId'] in ('9001', '9003'); J("move(9001,'')"); J("move(9003,'')"); p.wait_for_timeout(300)
        assert 'mealId' not in J('turn()') and J("buy('both')") == [] and J('printed(0)') == ['Family night']
        gone = p.locator('.extra-meal-row').nth(1); gone.locator('.inline-side-body').count() or gone.locator('.side-arrow-toggle').click(); p.wait_for_timeout(400); assert 'No recipes in this group yet' in gone.inner_text(); shot('7-empty')
        for i in (9001, 9002, 9003): J("move(%d,'Juices')" % i)
        assert J('turn()')['mealId']; J('del()'); p.wait_for_timeout(400); assert J('list()') == [x for x in J('list()') if x['id'] == 'f']; undo(); assert J('turn()')['name'] == 'Juices'
        # the Mix it up line changes the picks: two of three, from another group too, down to one, back by Undo
        openrow(); mix = p.locator('.extra-meals-card .side-mix-note'); assert mix.inner_text() == 'Mix it up: Juices'; mix.click(); p.wait_for_timeout(500); assert head('Juices').is_checked(); fold('Juices'); tick(9003).click(); shot('9-change')
        save(); two = [x for x in J('list()') if 'groupIds' in x][0]; assert two['groupIds'] == [] and sorted(two['mealIds']) == ['9001', '9002'], two
        assert row.count() == 0 and mix.inner_text() == 'Mix it up: 2 recipes'; p.locator('.extra-meals-card').scroll_into_view_if_needed(); shot('10-two-recipes')
        seen = []
        for _ in range(4): seen.append([x for x in J('list()') if 'groupIds' in x][0]['mealId']); J('roll()')
        assert seen in (['9001', '9002'] * 2, ['9002', '9001'] * 2), seen
        mix.click(); p.wait_for_timeout(500); assert tick(9001).is_checked() and tick(9002).is_checked() and not tick(9003).is_checked(); tick(9001).click(); save()
        assert J('list()')[-1]['mealId'] == '9002' and J('list()')[-1]['pinned'] and not J('next()'); undo(); assert J('next()')
        p.locator('.extra-meal-row').last.locator('.extra-meal-remove').click(); p.wait_for_timeout(400); assert '2 recipes removed' in p.locator('.serving-undo-toast').inner_text() and [x['id'] for x in J('list()')] == ['f']
        # what v1161 saved (groupId) carries over, and Edit group has no switch
        J('old()'); p.wait_for_timeout(300); assert J('turn()')['mealId'] == '9002' and 'groupId' not in J('turn()') and row.count() == 1 and J("buy('current')") == ['Ruby']
        p.evaluate("h1161.edit()"); p.wait_for_timeout(400); assert 'One a week' not in dlg.inner_text(); dlg.get_by_role('button', name='Cancel group editing').click(); p.wait_for_timeout(400)
        # same picks twice are refused
        plus(); head('Juices').click(); save(); assert 'already take turns' in pick.inner_text(); pick.locator('.serving-dialog-footer button').last.click(); p.wait_for_timeout(400)
        # the real Start next week window: the next juice, one Undo step back
        J('home()'); was, ahead, day = J('turn()'), J('next()')['mealId'], J('end()'); p.clock.set_fixed_time(day + 'T12:00:00'); J('home()'); J('start()'); p.wait_for_timeout(400)
        start = p.locator('.start-next-week-dialog'); shot('8-start'); start.locator('button', has_text='Start next week').last.click(); p.wait_for_timeout(1500)
        assert J('end()') > day and J('turn()')['mealId'] == ahead and list(J('turn()')['turns'].values()) == [day], (J('turn()'), day)
        undo(); assert J('end()') == day and J('turn()') == was, (J('turn()'), was)
        assert e == [], e
        c.close(); print(name, 'PASS')
    b.close()
