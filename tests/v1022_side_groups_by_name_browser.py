"""S301 (her ask 2026-12-26 1:11 PM): groups named like a side (Vegetables, Sides, Breads, Appetizer, Desserts) have 'Use for sides' on by themselves,
new or already there; a switch she turned off stays off (rename, reload, Undo); not while the group has its own nights; look-alike names stay off.
Run: python3 tests/v1022_side_groups_by_name_browser.py  (360px shots in /tmp/v1022)"""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
sb.fixture.HOOK += r'''window.v1022={run:code=>eval(code)};'''
OUT = Path('/tmp/v1022'); OUT.mkdir(exist_ok=True)
YES = ['Vegetables', 'vegetable', 'Veggies', 'Sides', 'Side dishes', 'Holiday sides', 'Breads', 'Bread', 'Appetizer', 'Appetizers', 'Desserts', 'dessert']
NO = ['', 'Seasons & Sauces', 'Holiday Dishes', 'Salads', 'Vegetarian', 'Vegetable soups', 'Veggie mains', 'Breakfast breads', 'Drinks', 'Chicken', 'Seaside', 'Breaded chicken', 'Dinners']


def run(b, name):
    c, p, errors, _ = sb.open_page(b, name); p.set_viewport_size({'width': 360, 'height': 740})
    ev = lambda code: p.evaluate('c=>v1022.run(c)', code); wait = p.wait_for_timeout
    for n in YES: assert ev('namedLikeSides(%r)' % n), n
    for n in NO: assert not ev('namedLikeSides(%r)' % n), n
    long = 'Vegetables and other green things from the garden that wrap'
    ev("cats.push('Vegetables','Breads','Appetizer','Desserts','Seasons & Sauces','Holiday Dishes',%r);cats=[...new Set(cats)];let n=7000;for(const g of ['Vegetables','Breads','Appetizer','Desserts','Seasons & Sauces','Holiday Dishes',%r])for(let i=0;i<2;i++)meals.push({id:n++,name:g+' recipe '+i,cat:g,rotation:true,recipeStatus:'rotation',ingredients:['1 onion']});persist();for(const g of ['Vegetables','Breads','Appetizer','Desserts','Seasons & Sauces','Holiday Dishes',%r]){takeGroupOffNights(g);saveMealGroupSettings(g,g,false)}openMasterCategories()" % (long, long, long))
    stored = "sideGroupSetting(%r)"
    for g in ['Vegetables', 'Breads', 'Appetizer', 'Desserts', long]: assert ev('usesForSides(%r)' % g) and ev('sidePickerGroups().includes(%r)' % g) and ev("mealInSideGroup(meals.find(m=>m.cat===%r))" % g), g
    for g in ['Seasons & Sauces', 'Holiday Dishes']: assert not ev('usesForSides(%r)' % g), g
    sw = p.locator('.group-sides-option input'); field = p.get_by_label('Group name', exact=True)
    def edit(g): ev('openMasterCategoryEditMenu(%r)' % g); wait(400)
    def done(label='Save group changes'): p.get_by_role('button', name=label).click(); wait(500)
    # opening and saving without a tap records nothing; the switch shows on
    edit('Breads'); assert sw.is_checked(); p.screenshot(path=str(OUT / (name + '-breads.png'))); done(); assert ev(stored % 'Breads') is None
    edit(long); assert sw.is_checked(); p.screenshot(path=str(OUT / (name + '-long.png'))); done('Cancel group editing')
    edit('Holiday Dishes'); assert not sw.is_checked(); done('Cancel group editing')
    # turned off: stays off through reopening, a rename and Undo/Redo
    edit('Desserts'); sw.click(); done('Cancel group editing'); assert ev("usesForSides('Desserts')"), 'cancel changes nothing'
    edit('Desserts'); sw.click(); assert not sw.is_checked(); done(); assert ev(stored % 'Desserts') is False and not ev("usesForSides('Desserts')")
    p.locator('#undo').evaluate('b=>b.click()'); wait(400); assert ev("usesForSides('Desserts')"), 'Undo'
    p.locator('#redo').evaluate('b=>b.click()'); wait(400); assert not ev("usesForSides('Desserts')"), 'Redo'
    edit('Desserts'); assert not sw.is_checked(); field.fill('Dessert'); assert not sw.is_checked(), 'her choice wins over the name'; done(); assert not ev("usesForSides('Dessert')")
    # the switch follows the name until it is tapped
    edit('Holiday Dishes'); field.fill('Holiday sides'); assert sw.is_checked(); field.fill('Holiday mains'); assert not sw.is_checked(); field.fill('Holiday sides'); done(); assert ev("usesForSides('Holiday sides')")
    # tapped on, then renamed to a plain name: stays on
    edit('Seasons & Sauces'); sw.click(); field.fill('Toppings'); assert sw.is_checked(); done(); assert ev("usesForSides('Toppings')")
    # a group with its own nights is a main meal; off its nights it counts again
    ev("saveMealGroupSettings('Vegetables','Vegetables',true);saveGroupNights('Vegetables',new Set(['Monday']))"); wait(200)
    assert not ev("usesForSides('Vegetables')"); edit('Vegetables'); assert not sw.is_checked()
    p.locator('.group-place-buttons button').last.click(); assert sw.is_checked(); done(); assert ev("usesForSides('Vegetables')") and ev(stored % 'Vegetables') is None
    # a typed side saved as a recipe still starts in Sides
    assert ev("[...cats.filter(isBuiltinSides),...sidePickerGroups()][0]") == ev('cats.find(isBuiltinSides)')
    assert ev("(()=>{const g=createMealGroup('Side dishes');return usesForSides(g)})()"), 'New group'
    assert not errors, errors; c.close(); print('PASS', name, flush=True)


with sync_playwright() as pw:
    b = pw.chromium.launch()
    for name in sys.argv[1:] or ['index.html', 'meal-rotation-test.html']: run(b, name)
