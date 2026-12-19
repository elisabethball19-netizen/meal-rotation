"""O25: per-group grocery extras (Edit group > Shopping list extras). An item such as charcoal on a group joins the
shopping list once per week while a meal from that group is on the weekly menu; not added when the list already has it
(recipe line or Additional item); checks belong to that week; Choose meals exclusions, Undo, rename, Cancel, backup key.
Run: python3 tests/o25_group_grocery_extras_browser.py  (360px shots in /tmp/o25)"""
import sys, os; from pathlib import Path; sys.path.insert(0, str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
sb.fixture.HOOK += r'''window.o25={
 run:code=>eval(code),
 set:(k,v)=>(typeof testStorage!=='undefined'?testStorage:localStorage).setItem(k,v),
 rice:()=>groupGroceryExtras('Rice'),
 two:()=>{weekdayCategories.Thursday=['Rice'];mealPlans[0].weekdayCategories={...weekdayCategories};saveActiveMealPlan();persist();follow126.home()},
 src:(period='rotation')=>getGroceryContributions(false,period).filter(s=>s.groupExtra).map(s=>({line:s.line,week:JSON.parse(s.occurrence)[2],name:s.mealName,id:s.id})),
 rows:()=>[...document.querySelectorAll('.master-grocery-list .master-grocery-item')].map(r=>r.querySelector('.grocery-ingredient-name,.manual-grocery-text')?.textContent.trim()),
 groceries:()=>{showTop=true;allMealsActive=false;groceryTabActive=true;renderList()},
 period:p=>{saveGroceryPeriod(p);groceryPeriod=p},
 undo:()=>document.getElementById('undo').click(),
 backup:()=>Object.hasOwn(captureBackupStorage(),'mealRotationGroupGroceryExtrasV1')
};'''
OUT = Path(os.environ.get('O25_OUT', '/tmp/o25')); OUT.mkdir(parents=True, exist_ok=True)


def dialog(p):
    return p.locator('[role=dialog]').last


def add(p, text, enter=True):
    f = dialog(p).get_by_label('Add a shopping list extra'); f.fill(text)
    if enter: f.press('Enter')
    else: dialog(p).get_by_role('button', name='Add this item').click()


def run(b, name):
    c, p, errors, _ = sb.open_page(b, name); p.set_viewport_size({'width': 360, 'height': 780})
    ev = lambda code, arg=None: p.evaluate('c=>o25.run(c)', code) if arg is None else p.evaluate('([c,a])=>o25.run("("+c+")")(a)', [code, arg])
    # dialog: add by Enter and +, duplicate ignored, remove with X, Cancel discards
    ev("openMasterCategoryEditMenu('Rice')"); p.wait_for_timeout(300)
    assert dialog(p).get_by_text('Shopping list extras').is_visible()
    add(p, 'charcoal'); add(p, 'Charcoal'); add(p, 'lighter fluid', enter=False); add(p, 'foil')
    items = dialog(p).locator('.group-extra-item').all_inner_texts(); assert [x.strip() for x in items] == ['charcoal', 'lighter fluid', 'foil'], items
    # tap a name: Edit ingredient pop-up edits or deletes it (no X icons)
    assert dialog(p).locator('.group-extra-item button').count() == 0
    dialog(p).locator('.group-extra-name', has_text='foil').click(); ed = p.locator('[role=dialog][aria-label="Edit ingredient"]')
    ed.get_by_label('Ingredient', exact=True).fill('heavy foil'); ed.get_by_role('button', name='Save ingredient').click(); p.wait_for_timeout(200)
    assert dialog(p).locator('.group-extra-name', has_text='heavy foil').count() == 1
    sw = p.locator('[aria-label="Edit group"] input[aria-label="Include heavy foil"]'); assert sw.is_checked()
    dialog(p).locator('.group-extra-name', has_text='heavy foil').click(); assert sw.is_checked(), 'tapping the name flipped the switch'
    p.locator('[role=dialog][aria-label="Edit ingredient"]').get_by_role('button', name='Delete ingredient').click(); p.wait_for_timeout(200)
    dialog(p).get_by_role('button', name='Cancel group editing').click(); p.wait_for_timeout(300)
    assert ev('o25.rice()') == [], 'Cancel saved extras'
    # v832 item 2 (her phone, 2026-12-18): with the keyboard open (short viewport) the check and X stay inside the window; the fields scroll
    for extras in [[], ['a', 'b', 'c', 'd', 'e']]:
        ev("l=>setGroupGroceryExtras('Rice',l)", extras); ev("openMasterCategoryEditMenu('Rice')"); p.wait_for_timeout(300)
        for h in [420, 380]:
            p.set_viewport_size({'width': 411, 'height': h}); dialog(p).get_by_label('Add a shopping list extra').focus(); p.wait_for_timeout(400)
            panel = ev("(()=>{const r=document.querySelector('[aria-label=\"Edit group\"]>div').getBoundingClientRect();return r.bottom})()")
            for label in ['Save group changes', 'Cancel group editing']:
                box = dialog(p).get_by_role('button', name=label).bounding_box(); assert box and box['y'] + box['height'] <= panel, (label, box, panel, h)
            fb = dialog(p).get_by_label('Add a shopping list extra').bounding_box(); assert fb and fb['y'] >= 0 and fb['y'] + fb['height'] <= panel, (fb, panel)
        p.screenshot(path=str(OUT / (name + '-keyboard.png')))
        dialog(p).get_by_role('button', name='Cancel group editing').click(); p.set_viewport_size({'width': 360, 'height': 780}); p.wait_for_timeout(200)
    ev("setGroupGroceryExtras('Rice',[])")
    # save (a typed item not yet added is kept too); one Undo step
    ev("openMasterCategoryEditMenu('Rice')"); p.wait_for_timeout(300)
    add(p, 'charcoal'); dialog(p).get_by_label('Add a shopping list extra').fill('lighter fluid')
    p.screenshot(path=str(OUT / (name + '-edit-group.png')))
    dialog(p).get_by_role('button', name='Save group changes').click(); p.wait_for_timeout(400)
    assert ev('o25.rice()') == [{'text': 'charcoal'}, {'text': 'lighter fluid'}], ev('o25.rice()')
    assert ev('o25.backup()'), 'extras missing from the backup'
    ev('o25.undo()'); p.wait_for_timeout(400); assert ev('o25.rice()') == [], 'Undo did not remove extras'
    ev("setGroupGroceryExtras('Rice',['charcoal','lighter fluid'])")
    # once per week: two Rice meals -> one charcoal
    ev('o25.two()'); src = ev('o25.src()')
    assert [s['line'] for s in src] == ['charcoal', 'lighter fluid'], src
    assert src[0]['name'] == 'Rice extras' and src[0]['week'] == '2026-11-17', src
    # switched off in Edit group: listed there, not on the shopping list
    ev("openMasterCategoryEditMenu('Rice')"); p.wait_for_timeout(300)
    dialog(p).locator('input[aria-label="Include lighter fluid"]').evaluate('e=>e.click()'); p.screenshot(path=str(OUT / (name + '-edit-group-off.png')))
    dialog(p).get_by_role('button', name='Save group changes').click(); p.wait_for_timeout(300)
    assert ev('o25.rice()') == [{'text': 'charcoal'}, {'text': 'lighter fluid', 'off': True}], ev('o25.rice()')
    assert [s['line'] for s in ev('o25.src()')] == ['charcoal']
    ev("setGroupGroceryExtras('Rice',['charcoal','lighter fluid'])")
    # a group with no meal on the menu adds nothing
    ev("setGroupGroceryExtras('Potatoes',['gravy mix'])"); assert 'gravy mix' not in [s['line'] for s in ev('o25.src()')]
    # already on the list: an Additional item, or a recipe line
    ev("saveManualGroceryItems([{id:'m1',text:'Charcoal',checked:false}])"); assert [s['line'] for s in ev('o25.src()')] == ['lighter fluid']
    ev("saveManualGroceryItems([])")
    ev("meals.find(m=>m.id===3).ingredients.push('1 bag charcoal briquettes');persist()")
    assert [s['line'] for s in ev('o25.src()')] == ['lighter fluid'], ev('o25.src()')
    ev("meals.find(m=>m.id===3).ingredients.pop();persist()")
    # shopping list rows and the check belongs to this week
    ev('o25.groceries()'); p.wait_for_timeout(400); rows = ev('o25.rows()'); assert rows.count('charcoal') == 1 and 'lighter fluid' in rows, rows
    p.screenshot(path=str(OUT / (name + '-list.png')), full_page=True)
    row = p.locator('.master-grocery-item', has=p.locator('.grocery-ingredient-name', has_text='charcoal'))
    row.locator('input[type=checkbox]').first.check(); p.wait_for_timeout(300)
    ev('o25.groceries()'); p.wait_for_timeout(300)
    assert p.locator('.master-grocery-item', has=p.locator('.grocery-ingredient-name', has_text='charcoal')).locator('input[type=checkbox]').first.is_checked()
    # both weeks: next week has its own, unchecked charcoal
    ev("o25.period('both')"); both = ev("o25.src('both')"); weeks = sorted({s['week'] for s in both if s['line'] == 'charcoal'})
    assert weeks == ['2026-11-17', '2026-11-24'], both
    nxt = [s for s in both if s['line'] == 'charcoal' and s['week'] == '2026-11-24'][0]
    assert ev("id=>!grocerySourceChecked(getGroceryContributions(false,'both').find(s=>s.id===id))", nxt['id'])
    ev("o25.period('current')")
    # source link opens Edit group
    ev('o25.groceries()'); p.wait_for_timeout(300)
    lf = p.locator('.master-grocery-item', has=p.locator('.grocery-ingredient-name', has_text='lighter fluid'))
    if not lf.locator('.grocery-recipe-link').is_visible(): lf.locator('.grocery-ingredient-name').click()
    lf.locator('.grocery-recipe-link', has_text='Rice extras').click(); p.wait_for_timeout(300)
    assert dialog(p).get_by_text('Edit group').is_visible() and dialog(p).locator('.recipe-bulk-new-group').input_value() == 'Rice'
    dialog(p).get_by_role('button', name='Cancel group editing').click(); p.wait_for_timeout(200)
    # Group by meal: own section; its title opens Edit group
    ev("o25.set('mealRotationGroceryViewV1','meal');o25.groceries()"); p.wait_for_timeout(400)
    title = p.locator('.grocery-meal-title', has_text='Rice extras'); assert title.count() == 1
    p.screenshot(path=str(OUT / (name + '-by-meal.png')), full_page=True)
    title.click(); p.wait_for_timeout(300); assert dialog(p).get_by_text('Edit group').is_visible()
    dialog(p).get_by_role('button', name='Cancel group editing').click(); ev("o25.set('mealRotationGroceryViewV1','combined')")
    # Choose meals: excluding the group's meals drops the extras
    ev("masterGroceryExcludedMealKeys=new Set(getDisplayedWeekdayMealsForPlan(mealPlans[0]).filter(e=>e.cat==='Rice').map(e=>groceryMealKey(mealPlans[0],e.meal)))")
    assert ev('o25.src()') == [], ev('o25.src()')
    ev("masterGroceryExcludedMealKeys=new Set()")
    # Other meals: a Potatoes recipe added as an Other meal brings Potatoes' extras (once), a typed Other meal brings none
    ev("setGroupGroceryExtras('Potatoes',['gravy mix'])")
    ev("mealPlans[0].extraMealsV1=[{id:'x1',mealId:'10'},{id:'x2',mealId:'11'},{id:'x3',name:'Takeout',ingredients:[]}];saveActiveMealPlan(false);persist()")
    gm = [x for x in ev('o25.src()') if x['line'] == 'gravy mix']; assert len(gm) == 1 and gm[0]['name'] == 'Potatoes extras' and gm[0]['week'] == '2026-11-17', ev('o25.src()')
    ev("masterGroceryExcludedMealKeys=new Set(['original::10','original::11'])"); assert not [x for x in ev('o25.src()') if x['line'] == 'gravy mix']
    ev("masterGroceryExcludedMealKeys=new Set();mealPlans[0].extraMealsV1=[];saveActiveMealPlan(false);persist()"); assert not [x for x in ev('o25.src()') if x['line'] == 'gravy mix']
    # Plan ahead Shop early: from its shop date, the planned meal's groups add their extras for that meal's week
    ev("writePlannedMeals('original',[{id:'p1',mealId:'10',date:'2026-11-28',shopEarly:true,shopFrom:'2026-11-16'}])")
    gm = [x for x in ev('o25.src()') if x['line'] == 'gravy mix']; assert len(gm) == 1 and gm[0]['week'] == '2026-11-24', ev('o25.src()')
    ev("writePlannedMeals('original',[{id:'p1',mealId:'10',date:'2026-11-28',shopEarly:true,shopFrom:'2026-11-20'}])"); assert not [x for x in ev('o25.src()') if x['line'] == 'gravy mix'], 'before its shop date'
    ev("writePlannedMeals('original',[]);setGroupGroceryExtras('Potatoes',[])")
    # rename keeps extras
    ev("saveMealGroupSettings('Rice','Grill',true)"); assert [x['text'] for x in ev("groupGroceryExtras('Grill')")] == ['charcoal', 'lighter fluid']
    assert ev('o25.src()')[0]['name'] == 'Grill extras'
    # week rollover: a check on next week's extra carries into the new week; no errors
    ev("o25.period('both')"); nid = [x for x in ev("o25.src('both')") if x['line'] == 'charcoal' and x['week'] == '2026-11-24'][0]['id']
    ev("id=>{const s=getGroceryContributions(false,'both').find(x=>x.id===id);setGroceryItemChecked(s.baseKey,{contributions:[s],baseKey:s.baseKey,checkKeys:s.checkKeys},true)}", nid)
    ev("o25.period('current')"); p.clock.set_fixed_time(__import__('datetime').datetime(2026, 11, 24, 20, tzinfo=__import__('datetime').timezone.utc))
    ev("advanceMealPlanWeek()"); p.wait_for_timeout(300)
    after = ev('o25.src()'); ch = [x for x in after if x['line'] == 'charcoal']
    assert ch and ch[0]['week'] == '2026-11-24', after
    assert ev("id=>grocerySourceChecked(getGroceryContributions(false,'rotation').find(s=>s.id===id))", ch[0]['id']), 'next-week check lost at rollover'
    # an unreadable saved value is ignored
    ev("o25.set('mealRotationGroupGroceryExtrasV1','not json')"); assert ev('o25.src()') == []
    assert not errors, errors
    print('PASS', name, 'o25'); c.close()


with sync_playwright() as pw:
    b = pw.chromium.launch()
    for n in ['index.html', 'meal-rotation-test.html']: run(b, n)
    b.close()
