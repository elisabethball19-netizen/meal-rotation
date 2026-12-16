"""v777 (O5, her 'Go with B'): Change meal chooser like Add a side. Always-visible search ('Search recipes or type a meal'),
no magnifier and no +; a typed new name offers 'Add ... as a one-time meal' / 'as a new recipe'; tabs 'Choose a meal' |
'Next scheduled meal' (previewed choice, the check confirms; one row per group on a day with several groups; next week too);
no tabs on a day with nothing to offer; Swap day stays on Choose a meal.
Run: python3 tests/v777_chooser_redesign_browser.py (360px shots in /tmp/v777)"""
import os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
exec((Path(__file__).parent / 'v756_short_editor_browser.py').read_text().split("def shown")[0].split('"""', 2)[2])
OUT = Path(os.environ.get('V777_OUT', '/tmp/v777')); OUT.mkdir(parents=True, exist_ok=True)
t.base.HOOK += """window.h777={
 week:w=>{showTop=true;setMasterCategoriesView(false);groceryTabActive=false;aiTabActive=false;allMealsActive=false;rotationWeekOffset=w||0;renderList()},
 entries:()=>recipePlanEntries(activePlanId).filter(e=>e.linkedTo==null).map(e=>[e.day,e.cat,String(e.meal.id),e.meal.name]),
 next:()=>previewMealPlanAdvance(null,null,activePlanId).entries.filter(e=>e.linkedTo==null).map(e=>[e.day,e.cat,String(e.meal.id),e.meal.name]),
 setup:()=>{for(let i=1;i<=4;i++){meals.push({id:9200+i,cat:'Soup',name:'Soup '+i+(i==2?' with roasted garlic, white beans and a very long wrapped name':''),rotation:true,ingredients:['1 onion '+i],prep:'',cook:'',total:'',url:''});meals.push({id:9300+i,cat:'Tacos',name:'Taco '+i,rotation:true,ingredients:['1 lb beef '+i],prep:'',cook:'',total:'',url:''})}
  weekdayCategories={Monday:['Soup'],Tuesday:[],Wednesday:['Soup'],Thursday:['Soup'],Friday:['Tacos'],Saturday:['Tacos'],Sunday:[]};weekdayMealOverrides={};saveActiveMealPlan();persist();renderList()},
 seq:()=>{const plan=mealPlans.find(p=>p.id===activePlanId);plan.alternatingGroupsV1={Friday:{day:'Friday',groups:['Tacos','Soup'].map(g=>groupIdentity(g,true)),position:0}};saveActiveMealPlan();persist();renderList()},
 choose:(day,cat)=>{const e=(rotationWeekOffset?previewMealPlanAdvance(null,null,activePlanId).entries:recipePlanEntries(activePlanId)).find(e=>e.day===day&&e.cat===cat&&e.linkedTo==null);openWeekdayMealChooser(day,cat,e?e.meal:null,cat==='@day')},
 groceries:id=>openTopIngredientChooser(meals.find(m=>m.id===id)),
 undo:()=>document.getElementById('undo').click(),
};"""
def opened(p):
    return p.locator('.weekday-meal-picker').first
with sync_playwright() as pw:
    b = pw.chromium.launch()
    for name in ['index.html', 'meal-rotation-test.html']:
        tag = name.split('.')[0]
        c, p, e, prefix = t.setup(b, name); p.set_viewport_size({'width': 360, 'height': 740})
        p.add_style_tag(content='#aiToast{display:none!important}')
        p.evaluate('h777.setup()'); p.evaluate('h777.week(0)'); p.wait_for_timeout(400)
        E = lambda: p.evaluate('h777.entries()')
        start = E(); wed = [x for x in start if x[0] == 'Wednesday'][0]
        # 1 header: title only, search shown, tabs
        p.evaluate('h777.choose("Wednesday","Soup")'); p.wait_for_timeout(500)
        d = opened(p)
        assert d.locator('[aria-label="Search recipes"]').count() == 0 and d.locator('[aria-label="Create New Meal"]').count() == 0, 'no magnifier, no +'
        s = d.locator('input[type=search]'); assert s.is_visible() and s.get_attribute('placeholder') == 'Search recipes or type a meal'
        tabs = d.get_by_role('tab'); assert tabs.all_inner_texts() == ['Choose a meal', 'Next scheduled meal'], tabs.all_inner_texts()
        assert d.get_by_role('button', name='Swap with another day').is_visible()
        assert d.get_by_role('button', name='Use next recipe').count() == 0
        p.screenshot(path=str(OUT / (tag + '-1-choose.png')))
        # 2 Next scheduled meal: one previewed row, check schedules exactly it
        d.get_by_role('tab', name='Next scheduled meal').click(); p.wait_for_timeout(300)
        rows = d.locator('.weekday-next-choice'); assert rows.count() == 1
        preview = rows.first.get_attribute('data-meal-id'); assert preview and preview != wed[2], preview
        assert rows.first.get_attribute('aria-pressed') == 'true'
        assert not s.is_visible() and not d.get_by_role('button', name='Swap with another day').is_visible(), 'choose-only parts hidden'
        assert E() == start, 'preview changed nothing'
        p.screenshot(path=str(OUT / (tag + '-2-next.png')))
        d.get_by_role('button', name='Save').click(); p.wait_for_timeout(700)
        now = E(); assert [x for x in now if x[0] == 'Wednesday'][0][2] == preview, (preview, now)
        p.evaluate('h777.undo()'); p.wait_for_timeout(500); assert E() == start, E()
        # 3 typed new name: two Add rows; one-time meal
        p.evaluate('h777.choose("Wednesday","Soup")'); p.wait_for_timeout(400); d = opened(p); s = d.locator('input[type=search]')
        s.fill("Grandma's Sunday chili with cornbread and all the toppings"); p.wait_for_timeout(300)
        adds = d.locator('.weekday-add-row'); assert adds.count() == 2, adds.count()
        assert 'as a one-time meal' in adds.nth(0).inner_text() and 'as a new recipe' in adds.nth(1).inner_text()
        adds.nth(0).click(); p.wait_for_timeout(200); assert adds.nth(0).get_attribute('aria-pressed') == 'true'
        p.screenshot(path=str(OUT / (tag + '-3-add-rows.png')))
        d.get_by_role('button', name='Save').click(); p.wait_for_timeout(700)
        w = [x for x in E() if x[0] == 'Wednesday'][0]; assert w[3].startswith("Grandma's Sunday chili"), w
        p.evaluate('h777.undo()'); p.wait_for_timeout(500); assert E() == start, E()
        # exact saved name: no Add rows
        p.evaluate('h777.choose("Wednesday","Soup")'); p.wait_for_timeout(400); d = opened(p)
        d.locator('input[type=search]').fill('taco 3'); p.wait_for_timeout(300)
        assert d.locator('.weekday-add-row').count() == 0 and d.locator('[data-meal-id="9303"]').count() == 1
        # as a new recipe: editor opens with the name filled; X brings the chooser back
        d.locator('input[type=search]').fill('Sheet pan gnocchi'); p.wait_for_timeout(300)
        d.locator('.weekday-add-row[data-add=recipe]').click(); d.get_by_role('button', name='Save').click(); p.wait_for_timeout(700)
        assert p.evaluate("document.getElementById('name')?.value") == 'Sheet pan gnocchi', p.evaluate("document.getElementById('name')?.value")
        p.screenshot(path=str(OUT / (tag + '-4-new-recipe.png')))
        p.evaluate("document.getElementById('cancel').click()"); p.wait_for_timeout(500)
        assert opened(p).is_visible(), 'chooser back after cancel'
        opened(p).get_by_role('button', name='Cancel').click(); p.wait_for_timeout(300); assert E() == start
        # 4 day with no group and no meal: no tabs
        p.evaluate('h777.choose("Tuesday","@day")'); p.wait_for_timeout(400); d = opened(p)
        assert d.get_by_role('tab').count() == 0, 'no tabs'
        p.screenshot(path=str(OUT / (tag + '-5-no-group.png')))
        opened(p).get_by_role('button', name='Cancel').click(); p.wait_for_timeout(300)
        # 5 day with two groups: one row per group
        p.evaluate('h777.seq()'); p.wait_for_timeout(300); start = E(); fri = [x for x in start if x[0] == 'Friday'][0]
        p.evaluate('h777.choose("Friday","Tacos")'); p.wait_for_timeout(400); d = opened(p)
        d.get_by_role('tab', name='Next scheduled meal').click(); p.wait_for_timeout(300)
        rows = d.locator('.weekday-next-choice'); assert rows.count() == 2, rows.count()
        assert [rows.nth(i).get_attribute('data-group') for i in range(2)] == ['Tacos', 'Soup']
        soup = rows.nth(1).get_attribute('data-meal-id'); assert rows.nth(1).locator('small').first.inner_text() == 'Soup'
        p.screenshot(path=str(OUT / (tag + '-6-two-groups.png')))
        rows.nth(1).click(); p.wait_for_timeout(200); assert rows.nth(1).get_attribute('aria-pressed') == 'true'
        assert E() == start
        d.get_by_role('button', name='Save').click(); p.wait_for_timeout(800)
        f = [x for x in E() if x[0] == 'Friday'][0]; assert f[1] == 'Soup' and f[2] == soup, (soup, f)
        p.evaluate('h777.undo()'); p.wait_for_timeout(500)
        # 6 next week: preview matches what is scheduled
        p.evaluate('h777.week(1)'); p.wait_for_timeout(400); n0 = p.evaluate('h777.next()')
        p.evaluate('h777.choose("Thursday","Soup")'); p.wait_for_timeout(400); d = opened(p)
        assert d.locator('input[type=search]').get_attribute('placeholder') == 'Search recipes'
        d.get_by_role('tab', name='Next scheduled meal').click(); p.wait_for_timeout(300)
        rows = d.locator('.weekday-next-choice'); assert rows.count() == 1; nid = rows.first.get_attribute('data-meal-id')
        assert p.evaluate('h777.next()') == n0
        d.get_by_role('button', name='Save').click(); p.wait_for_timeout(800)
        th = [x for x in p.evaluate('h777.next()') if x[0] == 'Thursday'][0]; assert th[2] == nid, (nid, th)
        p.evaluate('h777.week(0)'); p.wait_for_timeout(300)
        # 7 keyboard: with the screen shortened (keyboard open) the check and X stay on screen, chooser and Edit groceries
        p.evaluate('h777.choose("Wednesday","Soup")'); p.wait_for_timeout(300); d = opened(p)
        d.locator('input[type=search]').focus(); p.set_viewport_size({'width': 360, 'height': 420}); p.wait_for_timeout(400)
        bx = d.get_by_role('button', name='Save').bounding_box(); assert bx and bx['y'] + bx['height'] <= 420, bx
        p.screenshot(path=str(OUT / (tag + '-7-keyboard-chooser.png')))
        d.get_by_role('button', name='Cancel').click(); p.set_viewport_size({'width': 360, 'height': 740}); p.wait_for_timeout(300)
        p.evaluate('h777.groceries(9201)'); p.wait_for_timeout(500)
        g = p.locator('[role=dialog][aria-label="Edit groceries"]').last
        g.get_by_placeholder('Add an ingredient').first.click(); p.wait_for_timeout(300)
        p.set_viewport_size({'width': 360, 'height': 420}); p.wait_for_timeout(400)
        boxes = [x.bounding_box() for x in g.locator('button[aria-label=Save], button[aria-label=Cancel]').all() if x.is_visible()]
        assert boxes and all(x['y'] + x['height'] <= 420 for x in boxes), boxes
        p.screenshot(path=str(OUT / (tag + '-8-keyboard-groceries.png')))
        p.set_viewport_size({'width': 360, 'height': 740})
        print(name, 'OK'); c.close()
    b.close()
