"""S282 (a tester's idea, 2026-12-25): Scale > Measurements (S295: four radio choices), remembered per recipe, recipe view only.
Conversions, the saved recipe and Shopping List left alone, check / X / phone Back / Undo / Redo, reload, backup, every Scale window,
and amounts written '1 ½ lb', '1 and ½ cups' or '13g' scaling right. Both app files at 360px.
Run: python3 tests/v986_units_browser.py [index.html|meal-rotation-test.html]"""
import os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb  # noqa: E402
sb.fixture.HOOK += 'window.h986={x:src=>eval(src)};'
SHOTS = os.environ.get('SHOTS'); FILES = sys.argv[1:] or ['index.html', 'meal-rotation-test.html']
LINES = ['250 g all-purpose flour', '150 g sugar', '115 g butter, melted', '120 ml milk', '3 ripe bananas', '1 tsp baking soda', '75 g chopped dates', '1 ½ lb flank steak with a very long name that wraps onto another line']
US = [  # line, size, expected
    ('250 g all-purpose flour', 1, '2 cups + 1 tbsp all-purpose flour (250 g)'), ('250 g all-purpose flour', 2, '4¼ cups all-purpose flour (500 g)'),
    ('115 g butter, melted', 1, '½ cup butter, melted (115 g)'), ('120 ml milk', 1, '½ cup milk (120 ml)'), ('75 g chopped dates', 1, '2⅝ oz chopped dates (75 g)'),
    ('125 g or 1 cup all purpose flour', 2, '2 cups all purpose flour (250 g)'), ('500 g chicken', 1, '1 lb 2 oz chicken (500 g)'), ('10 g salt', 1, None), ('2 cups flour', 1, None), ('3 eggs', 1, None), ('FOR THE SAUCE:', 1, None)]
METRIC = [
    ('2 cups all-purpose flour', 1, '240 g all-purpose flour (2 cups)'), ('1 cup (200g) sugar', 2, '400 g sugar (2 cups)'), ('3/4 cup milk', 1, '175 ml milk (3/4 cup)'), ('4 tbsp butter', 1, '55 g butter (4 tbsp)'),
    ('1 ½ lb steak', 2, '1.35 kg steak (3 lb)'), ('1-2 lb chicken', 1, '455–905 g chicken (1-2 lb)'), ('4 cups chicken or vegetable broth', 1, '945 ml chicken or vegetable broth (4 cups)'), ('½ cup (1 stick) butter (softened (113g))', 1, '115 g butter (softened) (½ cup)'),
    ('2 cups sugar snap peas', 1, None), ('2 cups shredded lettuce', 1, None), ('1 can (15 oz) black beans', 1, None), ('1 cup cooked rice', 1, None), ('1 tsp salt', 1, None), ('¼ cup baking soda', 1, None), ('1¾ cups + 2 tbsp water', 1, None), ('200 g rice', 1, None),
    # S295: spoons change too; a teaspoon or less stays
    ('2 tbsp soy sauce', 1, '30 ml soy sauce (2 tbsp)'), ('2 tsp sugar', 1, '8 g sugar (2 tsp)'), ('½ tsp sugar', 2, None), ('1 tsp sugar', 2, '8 g sugar (2 tsp)'), ('1-2 tsp sugar', 1, None), ('1 tbsp paprika', 1, None), ('16 oz pasta', 1, '455 g pasta (16 oz)')]
CUPS = [('2 cups all-purpose flour', 1, '240 g all-purpose flour (2 cups)'), ('3/4 cup milk', 1, '175 ml milk (3/4 cup)'), ('2 tbsp olive oil', 1, '30 ml olive oil (2 tbsp)'), ('1 cup (200g) sugar', 2, '400 g sugar (2 cups)'),
    ('1 ½ lb steak', 2, None), ('16 oz pasta', 1, None), ('1 can (14 oz) coconut milk', 1, None), ('14 oz can coconut milk', 1, None), ('8 fl oz milk', 1, None), ('1 quart broth', 1, None), ('1 tsp salt', 1, None), ('1 tsp sugar', 1, None), ('200 g rice', 1, None), ('3 eggs', 1, None)]
SCALE = [('1 ½ pounds flank steak', '3 pounds flank steak'), ('1 and ½ cups diced onion', '3 cups diced onion'), ('13g salt', '26 g salt'), ('1½ cups rice', '3 cups rice'), ('1 1/2 cups rice', '3 cups rice'), ('1 15-ounce can corn', None), ('200 g pasta', '400 g pasta'),
    # S286 (v988): the same amount given twice doubles in both places; package sizes and pieces never change
    ('1 cup (200g) sugar', '2 cups (400 g) sugar'), ('½ cup (1 stick) butter', '1 cup (2 sticks) butter'), ('300 grams all purpose flour (2⅓ cups)', '600 grams all purpose flour (4⅔ cups)'), ('1.2 kg / 2.5lb potatoes', '2.4 kg / 5 lb potatoes'),
    ('2 (8 oz) pkgs cream cheese', '4 (8 oz) pkgs cream cheese'), ('1 can (15 oz) black beans', '2 cans (15 oz) black beans'), ('1 8 oz pkg mushrooms', '2 (8 oz) pkgs mushrooms'), ('2 lb chicken breasts (8 oz each)', '4 lb chicken breasts (8 oz each)'), ('2 lb chicken (8 oz)', '4 lb chicken (8 oz)'), ('125 g or 1 cup flour', '250 g or 2 cups flour')]

def run(b, file):
    c, p, errs, _ = sb.open_page(b, file); p.set_viewport_size({'width': 360, 'height': 700}); p.set_default_timeout(5000)
    ev = lambda js, arg=None: p.evaluate("([s,a])=>{const f=h986.x('('+s+')');return typeof f==='function'?f(a):f}", [js, arg])
    show = "([l,x,m])=>{const u=ingredientUnitText(l,x,m);return u&&u.amount+' '+u.name+' ('+u.was+')'}"
    for mode, table in (('us', US), ('metric', METRIC), ('cups', CUPS)):
        for line, x, want in table: got = ev(show, [line, x, mode]); assert got == want, (mode, line, x, got, want)
    for line, want in SCALE:
        if want: assert ev("l=>ingredientDisplayText(l,2)", line) == want, line
    ui(p, ev, file); assert not errs, errs; c.close()

def ui(p, ev, file):
    mid = ev("L=>{const e=recipePlanEntries(activePlanId).find(e=>!e.linkedTo);e.meal.ingredients=L;e.meal.name='Grandma’s overnight banana bread with toasted walnuts';persist();render();return String(e.meal.id)}", LINES)
    mode = lambda: ev("id=>meals.find(x=>String(x.id)===id).amountUnitsV1??null", mid)
    saved = lambda: ev("id=>JSON.stringify(meals.find(x=>String(x.id)===id).ingredients)", mid)
    groceries = lambda: ev("()=>JSON.stringify(getGroceryContributions(true,'rotation').map(s=>[s.id,s.quantity,s.multiplier]))")
    before, shop = saved(), groceries()
    tools = lambda: [t.click() for t in [p.locator('.recipe-collapsed-bar .recipe-collapse-toggle').first] if t.count() and t.is_visible() and t.get_attribute('aria-expanded') == 'false']
    openr = lambda: (ev("id=>openRecipeViewer(meals.find(x=>String(x.id)===id))", mid), p.wait_for_timeout(400), tools())
    rows = lambda: p.locator('.recipe-viewer-ingredients .cooking-item').all_inner_texts()
    win = p.locator('.recipe-scale-window'); pick = lambda t: (win.get_by_role('button', name=t, exact=True) if '×' in t else win.locator('.recipe-scale-units label', has_text=t)).click()
    scale = lambda: (p.locator('#recipeViewer .recipe-more').click(), p.wait_for_timeout(300), p.locator('.recipe-options-sheet .recipe-scale').click(), p.wait_for_timeout(350))
    apply = lambda: (win.get_by_role('button', name='Apply recipe scale').click(), p.wait_for_timeout(450))
    pressed = lambda: [win.locator('.recipe-scale-units label:has(input:checked) span').inner_text().split('\n')[0]]
    openr(); plain = rows(); assert p.locator('.recipe-units-line').count() == 0; scale(); assert pressed() == ['Same as the recipe']
    pick('Change everything to cups and ounces'); assert pressed() == ['Change everything to cups and ounces']
    if SHOTS: p.screenshot(path='%s/%s-window.png' % (SHOTS, file.split('.')[0]))
    win.get_by_role('button', name='Cancel').click(); p.wait_for_timeout(300); assert mode() is None and rows() == plain, 'X keeps it'
    scale(); pick('Change everything to cups and ounces'); p.go_back(); p.wait_for_timeout(400); assert mode() is None and win.count() == 0 and p.locator('#recipeViewer').is_visible(), 'Back cancels'
    scale(); pick('Change everything to cups and ounces'); apply(); assert mode() == 'us'
    t = rows(); assert '2 cups + 1 tbsp all-purpose flour (250 g)' in t and '3 ripe bananas' in t and '1 tsp baking soda' in t, t; assert 'Shown in cups and ounces.' in p.locator('.recipe-units-line').inner_text()
    assert ev("document.documentElement.scrollWidth") <= 360
    if SHOTS: p.screenshot(path='%s/%s-us.png' % (SHOTS, file.split('.')[0]))
    first = p.locator('.recipe-viewer-ingredients button.cooking-item').first; first.click(); p.wait_for_timeout(200); assert 'cooking-complete' in p.locator('.recipe-viewer-ingredients button.cooking-item').first.get_attribute('class')
    # size and units together are one Undo step
    scale(); assert pressed() == ['Change everything to cups and ounces']; pick('2×'); pick('Change everything to grams'); apply(); assert mode() == 'metric'; assert any('1.35 kg flank steak' in r and '(3 lb)' in r for r in rows()), rows(); assert '500 g all-purpose flour' in rows()
    if SHOTS: p.screenshot(path='%s/%s-metric.png' % (SHOTS, file.split('.')[0]))
    ev("closeRecipeViewer()"); p.wait_for_timeout(300)
    ev("()=>document.getElementById('undo').click()"); p.wait_for_timeout(400); assert mode() == 'us', mode(); assert ev("id=>recipeBaseMultiplier(id)", mid) == 1; ev("()=>document.getElementById('redo').click()"); p.wait_for_timeout(400); assert mode() == 'metric'; ev("()=>document.getElementById('undo').click()"); p.wait_for_timeout(300)
    assert saved() == before and groceries() == shop, 'recipe and Shopping List unchanged'
    p.reload(); p.wait_for_timeout(1200); assert mode() == 'us', 'remembered'; openr(); p.get_by_role('button', name='Change back').click(); p.wait_for_timeout(300); assert mode() is None and rows() == plain and p.locator('.recipe-units-line').count() == 0
    ev("closeRecipeViewer()"); p.wait_for_timeout(300); ev("()=>document.getElementById('undo').click()"); p.wait_for_timeout(300); assert mode() == 'us'
    # only cups and spoons: the steak stays in pounds
    ev("([id,L])=>{meals.find(x=>String(x.id)===id).ingredients=L;persist()}", [mid, ['2 cups all-purpose flour', '2 tbsp olive oil', '1 tsp salt', '1 ½ lb flank steak', '16 oz pasta']]); openr(); scale(); assert win.locator('.recipe-scale-units input').count() == 4
    pick('Change only cups and spoons'); apply(); assert mode() == 'cups'; t = [x.replace('\u00a0', ' ') for x in rows()]; assert t == ['240 g all-purpose flour (2 cups)', '30 ml olive oil (2 tbsp)', '1 tsp salt', '1½ lb flank steak', '16 oz pasta'], t; assert 'Cups and spoons in grams and ml.' in p.locator('.recipe-units-line').inner_text()
    if SHOTS: p.screenshot(path='%s/%s-cups.png' % (SHOTS, file.split('.')[0]))
    scale(); assert pressed() == ['Change only cups and spoons to grams']
    if SHOTS: p.screenshot(path='%s/%s-window2.png' % (SHOTS, file.split('.')[0]))
    p.set_viewport_size({'width': 320, 'height': 560}); p.wait_for_timeout(200); assert win.evaluate('e=>e.scrollWidth<=e.clientWidth'); win.get_by_role('button', name='Apply recipe scale').scroll_into_view_if_needed(); assert win.get_by_role('button', name='Apply recipe scale').is_visible(); p.set_viewport_size({'width': 360, 'height': 700})
    win.get_by_role('button', name='Cancel').click(); p.wait_for_timeout(300); ev("closeRecipeViewer()"); p.wait_for_timeout(300); ev("()=>document.getElementById('undo').click()"); p.wait_for_timeout(300); assert mode() == 'us'
    # week card, Meal Groups and Other meals open the same window with the choice; Ask AI's does not
    for js in ("id=>{const pl=mealPlans.find(x=>x.id===activePlanId);openPlanCardScale(pl,recipePlanEntries(pl.id).find(e=>String(e.meal.id)===id),false)}", "id=>openGroupRowScale(meals.find(x=>String(x.id)===id))"):
        ev(js, mid); p.wait_for_timeout(300); assert pressed() == ['Change everything to cups and ounces']; box = win.bounding_box(); assert box['x'] >= 0 and box['x'] + box['width'] <= 360
        if SHOTS and 'openPlan' in js: p.screenshot(path='%s/%s-card.png' % (SHOTS, file.split('.')[0]))
        pick('Change everything to grams'); apply(); assert mode() == 'metric'; ev("()=>document.getElementById('undo').click()"); p.wait_for_timeout(300); assert mode() == 'us'
    ev("id=>openAiScaleDialog(meals.find(x=>String(x.id)===id))", mid); p.wait_for_timeout(300); assert win.count() and p.locator('.recipe-scale-units').count() == 0; win.get_by_role('button', name='Cancel').click(); p.wait_for_timeout(300)

if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=os.environ.get('CHROME', '/opt/pw-browsers/chromium'))
        for f in FILES: run(b, f); print('PASS', f)
        b.close()
