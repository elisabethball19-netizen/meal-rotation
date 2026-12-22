"""v917/v919 (her asks 2026-12-22): Delete group window wording. Counts under the title (N recipes: X also in other groups, Y only here);
keep + Unassigned says 'Move recipes that are only in this group to:' and 'Recipes also in other groups stay there.'; the picker hides
when every recipe is also elsewhere; Delete says only-here recipes are deleted. Behaviour unchanged: shared recipes stay in their
other groups, only-here ones move (or are deleted). Run: python3 tests/v917_delete_group_wording_browser.py (shots in /tmp/v917)"""
import sys, os; from pathlib import Path; sys.path.insert(0, str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
sb.fixture.HOOK += r'''window.v917={run:code=>eval(code)};'''
OUT = Path(os.environ.get('V917_OUT', '/tmp/v917')); OUT.mkdir(parents=True, exist_ok=True)
SEED = """(()=>{cats.push('Company','Guests');const rice=meals.find(m=>m.id===1),pot=meals.find(m=>m.id===10);rice.linkGroup='L1';pot.linkGroup='L2';
 meals.push({id:60,name:'Shared curry copy',cat:'Company',linkGroup:'L1',rotation:true,recipeStatus:'rotation',ingredients:[]},{id:61,name:'Shared potatoes copy',cat:'Company',linkGroup:'L2',rotation:true,recipeStatus:'rotation',ingredients:[]},
  {id:62,name:'Only-here lasagna for a crowd with a long name',cat:'Company',rotation:true,recipeStatus:'rotation',ingredients:[]},
  {id:63,name:'Shared copy A',cat:'Guests',linkGroup:'L1',rotation:true,recipeStatus:'rotation',ingredients:[]});persist();openMasterCategories('Company')})()"""


def run(b, name):
    c, p, errors, _ = sb.open_page(b, name)
    ev = lambda code: p.evaluate('c=>v917.run(c)', code)
    ev(SEED); p.wait_for_timeout(300)
    ev("openCategoryDeleteDialog('Company')"); p.wait_for_timeout(400)
    d = p.locator('#categoryDeleteDialog'); txt = lambda: d.inner_text()
    assert 'recipes' not in txt().split('Delete group, but keep')[0].split('group?')[1], ('v919: no count line when recipes are shared', txt())
    assert 'Move recipes that don’t share another group to:' in txt() and 'All other recipes will remain in their other groups.' in txt(), txt()
    assert 'deleted' not in txt().lower().replace('delete group', ''), txt()
    p.screenshot(path=str(OUT / (name + '-keep.png')))
    d.get_by_text('Delete group and its recipes').click(); p.wait_for_timeout(200)
    assert 'Recipes that are only in this group will be deleted. Recipes also in other groups stay there.' in txt() and 'Move recipes' not in txt(), txt()
    p.screenshot(path=str(OUT / (name + '-delete.png')))
    d.get_by_text('Delete group, but keep recipes').click(); p.wait_for_timeout(200)
    # a named target: plain label, 'stay there too'
    d.get_by_role('button', name='Move recipes to group').click(); p.wait_for_timeout(300)
    p.locator('[aria-label="Move recipes to"] label', has_text='Rice').click(); p.wait_for_timeout(300)
    assert 'Move recipes to:' in txt() and 'share another group' not in txt() and 'All other recipes will remain in their other groups.' in txt(), txt()
    d.get_by_role('button', name='Move recipes to group').click(); p.wait_for_timeout(300)
    p.locator('[aria-label="Move recipes to"] label', has_text='Unassigned meals').click(); p.wait_for_timeout(300)
    # keep + Unassigned: only-here moves to Unassigned, shared ones stay in their other groups, Company gone
    d.get_by_role('button', name='Confirm deleting group').click(); p.wait_for_timeout(600)
    st = ev("({cats:cats.slice(),m62:meals.find(m=>m.id===62)?.cat,m60:!!meals.find(m=>m.id===60),m61:!!meals.find(m=>m.id===61),l1:meals.filter(m=>m.linkGroup==='L1').map(m=>m.cat).sort(),l2:meals.find(m=>m.id===10)?.cat})")
    assert 'Company' not in st['cats'] and st['m62'] == '' and not st['m60'] and not st['m61'] and st['l1'] == ['Guests', 'Rice'] and st['l2'] == 'Potatoes', st  # the last copy keeps its group (its link is tidied away)
    p.locator('#undo').click(); p.wait_for_timeout(600); assert 'Company' in ev('cats') and ev("meals.filter(m=>m.cat==='Company').length") == 3
    # every recipe shared: no picker, one line
    ev("meals=meals.filter(m=>m.id!==62);persist();openCategoryDeleteDialog('Company')"); p.wait_for_timeout(400)
    assert 'Move recipes' not in txt() and 'other groups' not in txt() and 'recipes in this group' not in txt(), ('v919: nothing to explain when every recipe is shared', txt())
    p.screenshot(path=str(OUT / (name + '-all-shared.png')))
    d.get_by_role('button', name='Cancel group deletion').click(); p.wait_for_timeout(300)
    # no shared recipes: the old plain wording
    ev("openCategoryDeleteDialog('Vegetables')"); p.wait_for_timeout(400)
    assert ' in this group' in txt() and 'Move recipes to:' in txt() and 'other groups' not in txt(), txt()
    d.get_by_text('Delete group and its recipes').click(); p.wait_for_timeout(200); assert 'Its recipes will be deleted.' in txt(), txt()
    d.get_by_role('button', name='Cancel group deletion').click(); p.wait_for_timeout(300)
    assert not errors, errors
    print('PASS', name, 'v917'); c.close()


with sync_playwright() as pw:
    b = pw.chromium.launch()
    for n in ['index.html', 'meal-rotation-test.html']: run(b, n)
    b.close()
