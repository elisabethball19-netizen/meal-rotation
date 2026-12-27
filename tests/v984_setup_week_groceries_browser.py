"""v984 (first new tester, 2026-12-25): set up on a Friday, recipes imported from a file: only the days left are shopped for,
and the week line says those days. Badly written package sizes read right; sun-dried tomatoes in oil are not a staple.
Both app files, everything through the screen (Fri Dec 25 2026, week starts Monday).
Run: python3 -m http.server 8765, then python3 tests/v984_setup_week_groceries_browser.py [index.html|meal-rotation-test.html]"""
import json, os, sys, tempfile, datetime
from playwright.sync_api import sync_playwright
import setup_walk as sw
BASE = os.environ.get('BASE', 'http://localhost:8765'); SHOTS = os.environ.get('SHOTS')
FILES = sys.argv[1:] or ['index.html', 'meal-rotation-test.html']
ING = {
    'Baked Spaghetti': ['1 lb ground beef', '1/4 cup panko bread crumbs', '1/2 cup chopped onion', '1 clove garlic minced'],
    'Balsamic Chicken and Potatoes': ['6 chicken thighs (skin on, bone in)', '24 oz baby gold potatoes (halved)', '1 1/2 cup cherry tomatoes'],
    'Balsamic Chicken with Roasted Vegetables': ['8 4 oz each boneless skinless chicken breasts, trimmed of fat', '10 medium asparagus (ends trimmed, cut in half)', '2 red bell peppers (sliced into strips)'],
    'Gnocchi with Sausage (One Pan)': ['1 8 oz pkg sliced mushrooms', '1 14 oz package smoked sausage, sliced into 1/2-inch slices', '1/2 cup julienne sun-dried tomatoes in olive oil', '2 large cloves garlic (chopped)'],
    'Beef Ramen Noodle Bowl': ['1 pound lean ground beef', '2 (3-oz) packages ramen noodles', '9- oz slaw mix', '1 cup shredded carrots'],
}
C = [{'id': 'c%d' % n, 'name': k, 'idList': 'l0', 'closed': False, 'desc': '## Ingredients\n' + '\n'.join('- ' + l for l in v) + '\n## Instructions\n1. Cook.'} for n, (k, v) in enumerate(ING.items())]
board = tempfile.NamedTemporaryFile('w', suffix='.json', delete=False); json.dump({'name': 'B', 'lists': [{'id': 'l0', 'name': 'Dinners'}], 'labels': [], 'cards': C}, board); board.close()

def run(b, file):
    errs = []; p = sw.keep_all(b.new_context(viewport={'width': 360, 'height': 760}, device_scale_factor=2)).new_page(); p.on('pageerror', lambda e: errs.append(str(e)))
    p.clock.install(time=datetime.datetime(2026, 12, 25, 15, 49)); p.goto(BASE + '/' + file); p.set_default_timeout(5000); p.wait_for_timeout(1200)
    click = lambda n: (p.get_by_role('button', name=n, exact=True).click(), p.wait_for_timeout(400))
    sw.to_recipes(p)
    with p.expect_file_chooser() as fc: p.locator('.setup-import-row', has_text='Recipe file').click()
    fc.value.set_files(board.name); p.wait_for_timeout(2500)
    click('Next'); sw.pick_nights(p, ['Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'])
    for _ in range(6):
        for n in ('Finish', 'Next'):
            x = p.get_by_role('button', name=n, exact=True)
            if x.count() and x.first.is_visible(): x.first.click(); p.wait_for_timeout(900); break
    click('Not now')
    nav = lambda n: (p.get_by_role('button', name=n, exact=True).last.click(), p.wait_for_timeout(700))
    line = lambda: p.locator('.grocery-week-line, button[aria-label*="Change week"]').first
    body = lambda: p.locator('body').inner_text()
    nav('Groceries'); t = body()
    assert line().inner_text().strip() == 'This week · Dec 25 – 27', line().inner_text(); assert 'Dec 25 – 27' in line().get_attribute('aria-label')
    for has in ['1 (8 oz) pkg sliced mushrooms', '1 (14 oz) package smoked sausage', 'sun-dried tomatoes in olive oil', '1 lb lean ground beef', '\n9 oz slaw mix', '1 cup shredded carrots']: assert has in t, (has, t)
    for no in ['panko', 'potatoes', 'cherry', 'asparagus', 'bell pepper', 'chicken']: assert no not in t.lower(), no
    if SHOTS: p.screenshot(path='%s/%s-list.png' % (SHOTS, file.split('.')[0]))
    # grouped by meal: the same dates, only Friday and Saturday
    p.get_by_role('button', name='More grocery options').click(); p.wait_for_timeout(300); p.get_by_role('button', name='Group by meal').click(); p.wait_for_timeout(500)
    assert 'Dec 25 – 27' in line().inner_text() and p.locator('.grocery-meal-section').count() == 2
    if SHOTS: p.screenshot(path='%s/%s-grouped.png' % (SHOTS, file.split('.')[0]))
    # tick one, add one by hand; the week window gives the same dates; Next week and Both weeks
    p.locator('.grocery-meal-section input[type=checkbox]').first.check(); p.wait_for_timeout(300)
    line().click(); p.wait_for_timeout(500); dates = p.locator('.grocery-week-dates').all_inner_texts()
    assert dates == ['Dec 25 – 27', 'Dec 28 – Jan 3', 'Dec 25 – Jan 3'], dates
    if SHOTS: p.screenshot(path='%s/%s-weeks.png' % (SHOTS, file.split('.')[0]))
    p.locator('.keep-meal-choice', has_text='Both weeks').click(); p.wait_for_timeout(900)
    if p.locator('[aria-modal=true] .grocery-week-dates').count(): p.locator('[aria-modal=true] button').first.click(); p.wait_for_timeout(700)
    assert line().inner_text().strip() == 'Both weeks · Dec 25 – Jan 3', line().inner_text(); assert 'panko' in body(), 'next week is whole'
    p.close()
    if file == 'index.html': assert not errs, errs; return data(b)
    assert not errs, errs

def data(b):
    errs = []; p = sw.keep_all(b.new_context(viewport={'width': 360, 'height': 760})).new_page(); p.on('pageerror', lambda e: errs.append(str(e)))
    p.goto(BASE + '/index.html'); p.wait_for_timeout(900)
    # setup day -> dates: none, before this week, Monday, midweek, Sunday, after the week; across a month
    out = p.evaluate("""()=>{const start=groceryWeekStart(),day=n=>{const d=parseCookingLocalDate(start);d.setDate(d.getDate()+n);return cookingLocalDate(d)},set=at=>localStorage.setItem('mealRotationSetupV1',JSON.stringify(at?{at}:{}));
      return Object.fromEntries([['none',''],['before',day(-3)],['first',day(0)],['mid',day(4)],['last',day(6)],['after',day(9)]].map(([k,at])=>{set(at);return [k,['current','next','both'].map(groceryWeekDates)]}))}""")
    assert out['none'] == out['before'] == out['first'] == out['after'], out
    assert out['mid'][0] != out['none'][0] and out['mid'][1] == out['none'][1] and '–' not in out['last'][0] and '–' in out['last'][2], out
    size = lambda s, m=1: p.evaluate('([s,m])=>ingredientDisplayText(s,m)', [s, m])
    for raw, shown, twice in [('1 8 oz pkg sliced mushrooms', '1 (8 oz) pkg sliced mushrooms', '2 (8 oz) pkgs sliced mushrooms'), ('8 4 oz each boneless chicken thighs', '8 (4 oz each) boneless chicken thighs', '16 (4 oz each) boneless chicken thighs'),
        ('9- oz slaw mix', '9 oz slaw mix', '18 oz slaw mix'), ('1 15-ounce can corn', '1 (15-ounce) can corn', '2 (15-ounce) cans corn'), ('1 1 oz. envelope soup mix', '1 (1 oz.) envelope soup mix', '2 (1 oz.) envelope soup mix'),
        ('2 (3-oz) packages ramen', '2 (3-oz) packages ramen', '4 (3-oz) packages ramen'), ('1 ½ cup stock', '1½ cup stock', '3 cups stock'), ('14-oz can beans', '14-oz can beans', None), ('1 lb beef', '1 lb beef', '2 lb beef'), ('3 - 4 cups milk', '3 - 4 cups milk', None), ('6 - 10 chicken thighs', '6 - 10 chicken thighs', None)]:
        assert size(raw) == shown, (raw, size(raw)); assert twice is None or size(raw, 2) == twice, (raw, size(raw, 2))
        assert twice is None or '(3-oz)' in raw or p.evaluate("s=>groceryShoppingText(scaleRecipeIngredient(s,2))", raw) == twice, p.evaluate("s=>groceryShoppingText(scaleRecipeIngredient(s,2))", raw)
    on = p.evaluate("l=>l.map(s=>[s,!groceryStapleLine(s)])", ['1/2 cup julienne sun-dried tomatoes in olive oil', '1 cup sun dried tomatoes', '1 tbsp olive oil', '1 tsp dried oregano', '1 can tuna in oil'])
    assert [x[1] for x in on] == [True, True, False, False, True], on
    assert not errs, errs; p.close()

if __name__ == '__main__':
  with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
    for f in FILES: run(b, f); print('PASS', f)
    b.close()
