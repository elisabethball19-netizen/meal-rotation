"""v777 (O5, her 'Go with B'): Change meal chooser like Add a side. Always-visible search ('Search recipes or type a meal'),
no magnifier and no +; a typed new name offers 'Add ... as a one-time meal' / 'as a new recipe'; tabs 'Choose a meal' |
'Swap day' (days listed in the dialog); the next scheduled meal of each of the day's groups is outlined with a note and the
list opens scrolled to the one Use next recipe gives; choosing it + check works like Use next recipe (this week, next week).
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
 extra:()=>{const pl=mealPlans.find(p=>p.id===activePlanId);pl.extraMealsV1=[{id:'x1',name:'Ruby Berry and Root Juice for the whole week',pinned:true}];saveActiveMealPlan();renderList({readOnly:true})},
 pinned:()=>!!mealPlans.find(p=>p.id===activePlanId).extraMealsV1[0].pinned,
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
        save = lambda d: d.get_by_role('button', name='Save').evaluate('b=>b.click()')
        # 1 top of the dialog: title, two tabs, search
        p.evaluate('h777.choose("Wednesday","Soup")'); p.wait_for_timeout(500)
        d = opened(p)
        assert d.locator('[aria-label="Search recipes"]').count() == 0 and d.locator('[aria-label="Create New Meal"]').count() == 0, 'no magnifier, no +'
        s = d.locator('input[type=search]'); assert s.is_visible() and s.get_attribute('placeholder') == 'Search recipes or type a meal'
        assert d.get_by_role('tab').count() == 0 and d.locator('.weekday-swap-open').inner_text().strip() == 'Swap day'  # v860 (D21): no switch
        assert d.locator('.smallbtn:visible').all_inner_texts() == [' Swap day'] or [x.strip() for x in d.locator('.smallbtn:visible').all_inner_texts()] == ['Swap day'], 'only Swap day above the search (v863)'
        # 2 next scheduled meal outlined, scrolled to; choosing it = Use next recipe
        m = d.locator('.weekday-next-marked'); assert m.count() == 1 and m.first.locator('.weekday-next-note').inner_text() == 'Next scheduled meal'
        nid = m.first.get_attribute('data-meal-id'); assert nid != wed[2]
        expect = p.evaluate('(a)=>chooserDryRun(()=>skipScheduledMealChoice(a[0],a[1],meals.find(m=>String(m.id)===a[2])).next)?.id', ['Wednesday', 'Soup', wed[2]]) if tag == 'index' else None
        if expect is not None: assert str(expect) == nid, (expect, nid)
        assert d.locator('[data-meal-id="%s"] .master-meal-weekdays' % wed[2]).count() == 0, 'no WED on the day being chosen (her 10:24)'
        assert d.locator('[data-meal-id="9202"] .master-meal-weekdays').inner_text() == 'THU', 'other days keep their label'
        lb, rb = d.locator('.weekday-meal-picker-list').bounding_box(), m.first.bounding_box(); assert rb['y'] >= lb['y'] - 1 and rb['y'] + rb['height'] <= lb['y'] + lb['height'] + 1, 'scrolled into view'
        p.screenshot(path=str(OUT / (tag + '-1-choose.png')))
        m.first.click(); p.wait_for_timeout(200); save(d); p.wait_for_timeout(700)
        now = E(); assert [x for x in now if x[0] == 'Wednesday'][0][2] == nid, (nid, now)
        p.evaluate('h777.undo()'); p.wait_for_timeout(500); assert E() == start, E()
        # 3 typed new name: two Add rows; one-time meal
        p.evaluate('h777.choose("Wednesday","Soup")'); p.wait_for_timeout(400); d = opened(p); s = d.locator('input[type=search]')
        s.fill("Grandma's Sunday chili with cornbread and all the toppings"); p.wait_for_timeout(300)
        adds = d.locator('.weekday-add-row'); assert adds.count() == 2, adds.count()
        assert 'as a one-time meal' in adds.nth(0).inner_text() and 'as a new recipe' in adds.nth(1).inner_text()
        adds.nth(0).click(); p.wait_for_timeout(200); assert adds.nth(0).get_attribute('aria-pressed') == 'true'
        p.screenshot(path=str(OUT / (tag + '-3-add-rows.png')))
        save(d); p.wait_for_timeout(700)
        w = [x for x in E() if x[0] == 'Wednesday'][0]; assert w[3].startswith("Grandma's Sunday chili"), w
        card = p.locator('.plan-meal-card', has_text="Grandma's Sunday chili").first
        card.locator('button[aria-expanded=false]').first.click(); p.wait_for_timeout(500)
        assert card.locator('[aria-label="Change meal"]').count() == 1, 'card opened'
        assert card.locator('[aria-label=Scale]').count() == 0 and card.locator('.inline-personal-action').count() == 0, 'no Scale, Favorite or Adjust on a one-time meal (her 10:31)'
        assert card.locator('.meal-options-last-cooked').count() == 0, 'no Last cooked on a one-time meal (her 10:49)'
        p.screenshot(path=str(OUT / (tag + '-3b-one-time-card.png')))
        p.evaluate('h777.undo()'); p.wait_for_timeout(500); assert E() == start, E()
        # exact saved name: no Add rows
        p.evaluate('h777.choose("Wednesday","Soup")'); p.wait_for_timeout(400); d = opened(p)
        d.locator('input[type=search]').fill('taco 3'); p.wait_for_timeout(300)
        assert d.locator('.weekday-add-row').count() == 0 and d.locator('[data-meal-id="9303"]').count() == 1
        # as a new recipe: editor opens with the name filled; X brings the chooser back
        d.locator('input[type=search]').fill('Sheet pan gnocchi'); p.wait_for_timeout(300)
        d.locator('.weekday-add-row[data-add=recipe]').click(); save(d); p.wait_for_timeout(700)
        assert p.evaluate("document.getElementById('name')?.value") == 'Sheet pan gnocchi'
        p.screenshot(path=str(OUT / (tag + '-4-new-recipe.png')))
        p.evaluate("document.getElementById('cancel').click()"); p.wait_for_timeout(500)
        assert opened(p).is_visible(), 'chooser back after cancel'
        opened(p).get_by_role('button', name='Cancel').click(); p.wait_for_timeout(300); assert E() == start
        # 4 Swap day tab: days listed in the dialog, check muted, tap swaps
        p.evaluate('h777.choose("Wednesday","Soup")'); p.wait_for_timeout(400); d = opened(p)
        d.locator('.weekday-swap-open').click(); d = p.locator('.week-swap-pick-dialog'); p.wait_for_timeout(300)
        assert d.locator('.week-swap-row').count() == 7 and d.locator('.week-swap-row[disabled]').count() == 1
        assert d.get_by_role('button', name='Save').is_disabled()
        assert p.evaluate('[...document.querySelectorAll(".week-swap-pick-dialog .week-swap-row")].every(b=>b.style.background===b.style.borderColor&&b.style.background)'), 'day colors'
        p.screenshot(path=str(OUT / (tag + '-2-swap-tab.png')))
        d.locator('.week-swap-row', has_text='Friday').click(); p.wait_for_timeout(300)
        assert E() == start, 'tap only selects (her 10:26)'
        assert d.locator('.week-swap-picked').count() == 1 and 'Friday' in d.locator('.week-swap-picked').inner_text() and not d.get_by_role('button', name='Save').is_disabled()
        p.screenshot(path=str(OUT / (tag + '-2b-swap-picked.png')))
        save(d); p.wait_for_timeout(700)
        now = E(); assert ['Wednesday','Tacos','9301','Taco 1'] in [x for x in now] or [x for x in now if x[0]=='Wednesday'][0][2] == '9301', now
        assert p.locator('.serving-undo-toast').count() == 1
        p.evaluate('h777.undo()'); p.wait_for_timeout(500); assert E() == start, E()
        # 5 day with no group and no meal: nothing outlined
        p.evaluate('h777.choose("Tuesday","@day")'); p.wait_for_timeout(400); d = opened(p)
        assert d.locator('.weekday-next-marked').count() == 0
        p.screenshot(path=str(OUT / (tag + '-5-no-group.png')))
        d.get_by_role('button', name='Cancel').click(); p.wait_for_timeout(300)
        # 6 day with two groups: both outlined, the one Use next recipe gives is scrolled to; choosing the other switches group
        p.evaluate('h777.seq()'); p.wait_for_timeout(300); start = E()
        p.evaluate('h777.choose("Friday","Tacos")'); p.wait_for_timeout(400); d = opened(p)
        m = d.locator('.weekday-next-marked'); assert m.count() == 2, m.count()
        notes = sorted(m.locator('.weekday-next-note').all_inner_texts()); assert notes == ['Next Soup meal', 'Next Tacos meal'], notes
        prim = d.locator('[data-next-primary=true]'); assert prim.count() == 1 and prim.locator('.weekday-next-note').inner_text() == 'Next Tacos meal'
        p.screenshot(path=str(OUT / (tag + '-6-two-groups.png')))
        soup = d.locator('.weekday-next-marked', has_text='Next Soup meal'); sid = soup.get_attribute('data-meal-id'); soup.click(); p.wait_for_timeout(200)
        assert E() == start; save(d); p.wait_for_timeout(800)
        f = [x for x in E() if x[0] == 'Friday'][0]; assert f[1] == 'Soup' and f[2] == sid, (sid, f)
        p.evaluate('h777.undo()'); p.wait_for_timeout(500)
        # 7 next week: the outlined meal is what gets scheduled
        p.evaluate('h777.week(1)'); p.wait_for_timeout(400)
        p.evaluate('h777.choose("Thursday","Soup")'); p.wait_for_timeout(400); d = opened(p)
        assert d.locator('input[type=search]').get_attribute('placeholder') == 'Search recipes'
        m = d.locator('.weekday-next-marked'); assert m.count() == 1; nid = m.first.get_attribute('data-meal-id'); m.first.click(); save(d); p.wait_for_timeout(800)
        th = [x for x in p.evaluate('h777.next()') if x[0] == 'Thursday'][0]; assert th[2] == nid, (nid, th)
        p.evaluate('h777.week(0)'); p.wait_for_timeout(300)
        # 8 keyboard: with the screen shortened (keyboard open) the check and X stay on screen, chooser and Edit groceries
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
        # 9 Other meals: tap the pin on a closed row to unpin it (her 10:35), Undo puts it back
        p.evaluate('document.querySelectorAll("[aria-label=\'Edit groceries\']").forEach(e=>e.remove())')
        p.evaluate('h777.extra()'); p.wait_for_timeout(400)
        mark = p.locator('.extra-meal-pin-mark'); assert mark.count() == 1; mark.scroll_into_view_if_needed()
        p.screenshot(path=str(OUT / (tag + '-9-pin-closed.png')))
        mark.click(); p.wait_for_timeout(400)
        assert not p.evaluate('h777.pinned()') and p.locator('.extra-meal-row .serving-action-grid, .extra-meal-row .inline-side-body').count() == 0, 'unpinned, row stays closed'
        p.locator('.serving-undo-toast .toast-undo').first.click(); p.wait_for_timeout(400); assert p.evaluate('h777.pinned()'), 'Undo'
        print(name, 'OK'); c.close()
    b.close()
