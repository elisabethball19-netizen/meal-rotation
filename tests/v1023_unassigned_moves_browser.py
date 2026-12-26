"""S302 (her rule 2026-12-26): a meal is in Unassigned only while it has no group. Add meals to <group> moves unassigned meals and asks Copy or Move
only for meals that have a group; Find recipes shows Copy only once a grouped meal is ticked; leftovers of older copies leave Unassigned when the app
opens, with everything that pointed at them; the section is called Unassigned everywhere. Run: python3 tests/v1023_unassigned_moves_browser.py"""
import json, os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
sb.fixture.HOOK += r'''window.v1023={run:code=>eval(code)};'''
OUT = Path(os.environ.get('V1023_OUT', '/tmp/v1023')); OUT.mkdir(parents=True, exist_ok=True)
SEED = """(()=>{cats.push('Hags');groupIdentity('Hags',true);
 for(const name of ['Banana Blueberry Muffins','Chia Banana Breakfast Cookies','Chicken in Salsa Verde Tamal Casserole With a Long Name'])meals.push({id:id++,name,cat:'',rotation:false,recipeStatus:'up-next',ingredients:['2 bananas'],linkGroup:''});
 persist();syncIngredientMaster();openMasterCategories('Hags')})()"""
CATS = "n=>meals.filter(m=>m.name===n).map(m=>m.cat).sort()"


def run(b, name):
    c, p, errors, prefix = sb.open_page(b, name)
    ev = lambda code: p.evaluate('c=>v1023.run(c)', code)
    cats_of = lambda n: ev('(' + CATS + ')(' + json.dumps(n) + ')')
    shot = lambda label: p.screenshot(path=str(OUT / (name.split('.')[0] + '-' + label + '.png')))
    ev(SEED); p.wait_for_timeout(300)
    d = p.locator('.add-meals-picker')

    def picker():
        ev("window.v1023.done=null;chooseExistingMealsForNewGroup('Hags',true).then(r=>{v1023.done=r;renderList()});0"); p.wait_for_timeout(200)

    def tick(text, group):
        head = d.locator('.meal-editor-group-heading', has_text=group)
        if head.get_attribute('aria-expanded') != 'true': head.click()
        d.locator('.meal-editor-linked-row', has_text=text).first.locator('input').click(); p.wait_for_timeout(100)

    copy = d.get_by_text('Copy (keep in original group)'); note = d.get_by_text('Unassigned meals are always moved.')
    # only unassigned meals: no Copy or Move, and they move
    picker()
    assert 'Ungrouped' not in d.inner_text() and 'Unassigned meals' in d.inner_text(), d.inner_text()
    assert not copy.is_visible() and not note.is_visible()
    tick('Banana Blueberry', 'Unassigned meals'); assert not copy.is_visible(); shot('only-unassigned')
    before = ev('history.length'); d.get_by_role('button', name='Add selected meals').click(); p.wait_for_timeout(300)
    assert cats_of('Banana Blueberry Muffins') == ['Hags'] and ev('history.length') == before + 1
    p.locator('#undo').click(); p.wait_for_timeout(400); assert cats_of('Banana Blueberry Muffins') == ['']
    p.locator('#redo').click(); p.wait_for_timeout(400); assert cats_of('Banana Blueberry Muffins') == ['Hags']
    # Cancel changes nothing
    picker(); tick('Chia Banana', 'Unassigned meals'); d.get_by_role('button', name='Cancel').click(); p.wait_for_timeout(200)
    assert cats_of('Chia Banana Breakfast Cookies') == ['']
    # both kinds: Copy covers the grouped meal only, the unassigned one moves; unticking hides the choice again
    rice = ev("meals.find(m=>m.cat==='Rice'&&!m.linkGroup).name")
    picker(); tick('Chia Banana', 'Unassigned meals'); tick(rice, 'Rice')
    assert copy.is_visible() and note.is_visible(); shot('both')
    row = d.locator('.meal-editor-linked-row', has_text=rice).first; assert row.locator('input').is_checked()
    row.locator('input').click(); assert not copy.is_visible(); tick(rice, 'Rice')
    d.get_by_role('button', name='Add selected meals').click(); p.wait_for_timeout(300)
    assert cats_of('Chia Banana Breakfast Cookies') == ['Hags'] and cats_of(rice) == ['Hags', 'Rice'], (cats_of(rice))
    # a grouped meal alone still offers both, without the note, and Move works
    other = ev("meals.find(m=>m.cat==='Rice'&&!m.linkGroup).name")
    picker(); tick(other, 'Rice'); assert copy.is_visible() and not note.is_visible(); shot('only-grouped')
    d.get_by_text('Move (remove from original group)').click(); d.get_by_role('button', name='Add selected meals').click(); p.wait_for_timeout(300)
    assert cats_of(other) == ['Hags'], cats_of(other)
    # Find recipes for <group>
    ev("openFindRecipesForGroup('Hags')"); p.wait_for_timeout(300); f = p.locator('.find-recipes-dialog')
    if f.locator('.find-recipes-more[aria-expanded=false]').count(): f.locator('.find-recipes-more').click()
    f.locator('label', has_text='Salsa Verde').locator('input').check()
    assert f.locator('.find-recipes-move').inner_text() == 'Move 1' and not f.locator('.find-recipes-copy').is_visible(); shot('find')
    f.locator('.find-recipes-search-btn').click(); potato = ev("meals.find(m=>m.cat==='Potatoes').name"); f.locator('input[type=search]').fill(potato)
    f.locator('.find-recipes-list label', has_text=potato).locator('input:not(:disabled)').first.check(); assert f.locator('.find-recipes-copy').is_visible(); shot('find-both')
    f.locator('.find-recipes-copy').click(); p.wait_for_timeout(600)
    assert cats_of('Chicken in Salsa Verde Tamal Casserole With a Long Name') == ['Hags'] and cats_of(potato) == ['Hags', 'Potatoes'], cats_of(potato)
    assert 'Copied 1 and moved 1 recipe to Hags.' in p.locator('body').inner_text()
    # the Move bar's note says Moved
    ev("meals.push({id:id++,name:'Loose soup',cat:'',rotation:false,recipeStatus:'up-next',ingredients:[]});persist()")
    assert ev("bulkGroupOutcomeText([String(meals.at(-1).id)],{sourceGroup:'',changes:{Hags:true}})") == 'Moved 1 meal to Hags'
    # a deleted recipe that had both comes back only in its group
    ev("(()=>{const m={id:id++,name:'Old both',cat:'',rotation:false,ingredients:[],linkGroup:'OB'};const e={id:'bin1',name:'Old both',at:Date.now(),records:[{index:0,meal:m},{index:1,meal:{...m,id:id++,cat:'Hags'}}]};localStorage.setItem('mealRotationDeletedRecipesV1',JSON.stringify([e]));restoreDeletedRecipe('bin1')})()".replace('localStorage', 'testStorage' if 'test' in name else 'localStorage'))
    assert cats_of('Old both') == ['Hags'], cats_of('Old both')
    # leftovers of older copies: planned day, side, ticks and history follow to the grouped copy after a reload
    ids = ev("""(()=>{const u={id:id++,name:'Leftover copy',cat:'',rotation:false,recipeStatus:'up-next',ingredients:['1 egg','2 cups rice'],linkGroup:'LC',lastCooked:'2026-11-10T12:00:00.000Z'},g={...u,id:id++,cat:'Hags'},alone={id:id++,name:'Linked but both loose',cat:'',rotation:false,ingredients:[],linkGroup:'LL'};
     meals.push(u,g,alone,{...alone,id:id++});const host=meals.find(m=>m.id===2);host.linkedMealIds=[...(host.linkedMealIds||[]),String(u.id)];persist();
     const day=orderedDays().find(x=>x!=='Monday');applyManualWeekdayMeal(day,null,u,null,true);persist();return {u:String(u.id),g:String(g.id),day,n:meals.length}})()""")
    assert ev("mealPlans[0].occasionalMeals[%r]" % ids['day']) == ids['u'] or str(ev("mealPlans[0].occasionalMeals[%r]" % ids['day'])) == ids['u']
    ev("(()=>{const s=__S;const k='mealRotationSelectedIngredientsV1',v=JSON.parse(s.getItem(k)||'{}');v['%s']=['1 egg'];delete v['%s'];s.setItem(k,JSON.stringify(v))})()".replace('__S', 'testStorage' if 'test' in name else 'localStorage') % (ids['u'], ids['g']))
    others = ev("JSON.stringify(meals.filter(m=>m.linkGroup!=='LC'&&m.id!==2&&m.name!=='Leftovers').map(m=>[m.id,m.name,m.cat,m.linkGroup||'',m.rotation,m.ingredients]))")
    p.reload(); p.wait_for_timeout(1200)
    st = ev("({cats:meals.filter(m=>m.linkGroup==='LC').map(m=>[String(m.id),m.cat,m.lastCooked]),day:String(mealPlans[0].occasionalMeals[%r]),links:meals.find(m=>m.id===2).linkedMealIds,n:meals.filter(m=>m.name!=='Leftovers').length,loose:meals.filter(m=>m.linkGroup==='LL').length,sel:JSON.parse(__S.getItem('mealRotationSelectedIngredientsV1'))[%r]})".replace('__S', 'testStorage' if 'test' in name else 'localStorage') % (ids['day'], ids['g']))
    assert st['cats'] == [[ids['g'], 'Hags', '2026-11-10T12:00:00.000Z']] and st['day'] == ids['g'] and ids['g'] in st['links'] and ids['u'] not in st['links'], (ids, st)
    assert st['n'] == ids['n'] - 1 and st['loose'] == 2 and st['sel'] == ['1 egg'], (ids, st)
    assert ev("JSON.stringify(meals.filter(m=>m.linkGroup!=='LC'&&m.id!==2&&m.name!=='Leftovers').map(m=>[m.id,m.name,m.cat,m.linkGroup||'',m.rotation,m.ingredients]))") == others, 'other recipes are untouched'
    assert any(e == 'Leftover copy' for e in ev("getDisplayedWeekdayMeals().filter(e=>e.day===%r).map(e=>e.meal.name)" % ids['day'])), 'the planned day still shows it'
    # opening again changes nothing more
    p.reload(); p.wait_for_timeout(1000); assert ev("meals.filter(m=>m.linkGroup==='LC').length") == 1 and ev('dropGroupedUnassignedCopies()') == 0
    ev("showTop=false;openMasterCategories('Hags')"); p.wait_for_timeout(300); assert 'Ungrouped' not in p.locator('body').inner_text(); shot('page')
    assert not errors, errors
    c.close(); print('PASS', name, 'v1023 unassigned', flush=True)


if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for n in ['index.html', 'meal-rotation-test.html']: run(b, n)
        b.close()
