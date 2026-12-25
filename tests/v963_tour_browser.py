"""v963 (O34): the five-card tutorial. Both app files at 360px: offered once after first-time setup (and after the example week), never to people who
already set up; A quick look around in Help from every page; each card's lit part is on screen, above the card and off the bottom bar; Back goes one card back;
X and Done return to Meals; nothing saved changes; no spent Back steps; no recipes, long names, large text, small phone, Group by meal, a filter with no
groups, Next week showing. Run: python3 tests/v963_tour_browser.py [index.html|meal-rotation-test.html] (shots in /tmp/v963)"""
import json, sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
sb.fixture.HOOK += "window.h963={x:src=>eval(src)};"
OUT = Path('/tmp/v963'); OUT.mkdir(exist_ok=True)
TITLES = ['Your week is planned', 'Change any meal', 'Next week plans itself', 'Your shopping list is ready', 'Your recipes live here']
# the bottom-bar button that is lit (its words)
LIT = """()=>{const holes=[...document.querySelectorAll('.meal-tour-dim rect[stroke]')].map(r=>r.getBoundingClientRect()),lit=[...document.querySelectorAll('#mealBottomNav [data-destination]')].filter(b=>{const r=b.getBoundingClientRect(),x=(r.left+r.right)/2,y=(r.top+r.bottom)/2;return holes.some(h=>h.left<x&&h.right>x&&h.top<y&&h.bottom>y)});return lit.map(b=>b.textContent.trim()).join()}"""


def run(browser, name):
    app = name.split('.')[0]; st = 'testStorage' if 'test' in name else 'localStorage'
    c, p, errors, _ = sb.open_page(browser, name); p.set_viewport_size({'width': 360, 'height': 740}); p.set_default_timeout(5000)
    ev = lambda code: p.evaluate('h963.x(%s)' % json.dumps(code)); wait = lambda ms=350: p.wait_for_timeout(ms)
    tour, title, count = p.locator('.meal-tour'), p.locator('#mealTourTitle'), p.locator('.meal-tour-top span')
    tap = lambda n: (p.get_by_role('button', name=n, exact=True).last.click(), wait())
    back = lambda: (p.evaluate('()=>window.history.back()'), wait(500))
    saved = lambda: ev("JSON.stringify([meals,cats,mealPlans,weekdayCategories,weekdayMealOverrides])")
    page = lambda: ev("!showTop?'groups':groceryTabActive?'grocery':allMealsActive||aiTabActive?'other':'top'")
    steps = lambda: ev("!!(window.history.state&&(window.history.state.mealRotationGroupDialog))")
    def open_tour(): p.evaluate('window.scrollTo(0,0)'); tap('Help and gestures'); tap('A quick look around'); wait(400); assert tour.count() == 1

    def check(label, lit=True):
        """the lit part: visible, clear of the card; card clear of the bottom bar and inside the screen"""
        g = p.evaluate("""()=>{const b=e=>{const r=e.getBoundingClientRect();return {l:r.left,t:r.top,r:r.right,b:r.bottom}},s=document.querySelector('.meal-tour');
          return {card:b(s.querySelector('.meal-tour-card')),nav:b(document.querySelector('#mealBottomNav')),holes:[...s.querySelectorAll('rect[stroke]')].map(b),wide:document.documentElement.scrollWidth,w:innerWidth,h:innerHeight,tips:[...document.querySelectorAll('.onboarding-hint,.page-tip')].filter(e=>e.getClientRects().length).length}}""")
        p.screenshot(path=str(OUT / ('%s-%s.png' % (app, label)))); card, nav = g['card'], g['nav']
        assert nav['b'] - nav['t'] > 40 and card['b'] <= nav['t'] and card['t'] >= 0 and card['l'] >= 0 and card['r'] <= g['w'], (label, g)
        assert g['wide'] <= g['w'] and not g['tips'], (label, g)
        content = [h for h in g['holes'] if h['t'] < nav['t'] - 10]
        assert bool(content) == lit, (label, g)
        for h in content: assert h['b'] <= card['t'] and h['t'] >= 0 and h['b'] - h['t'] > 20, (label, g)
        return g

    # someone who set up long ago (or has the old tutorial half done) is not asked
    ev("%s.setItem('mealRotationTutorialStageV1','1')" % st); ev('render()'); wait(); assert not p.locator('[role=dialog],.meal-tutorial-hint').count()
    # from Help on every page: all five cards, Back one card, nothing changed
    ev('syncIngredientMaster()'); wait(); before = saved()
    for start in ('Meals', 'Groceries', 'Meal Groups'):
        tap(start); wait(); open_tour()
        for i, want in enumerate(TITLES):
            assert title.inner_text() == want and count.inner_text() == '%d of 5' % (i + 1), (start, i, title.inner_text())
            assert page() == ['top', 'top', 'top', 'grocery', 'groups'][i]
            g = check('%s-%d' % (start.replace(' ', ''), i + 1)); assert len(g['holes']) == 2 and p.evaluate(LIT) == ['Meals', 'Meals', 'Meals', 'Groceries', 'Meal Groups'][i], (i, g['holes'])
            assert p.evaluate("document.activeElement.id") == 'mealTourTitle'
            assert (p.locator('.plan-card-expanded').count() == 1) == (i == 1)
            if i < 4: tap('Next')
        back(); assert title.inner_text() == TITLES[3] and page() == 'grocery'
        back(); assert title.inner_text() == TITLES[2]
        tap('Back'); assert title.inner_text() == TITLES[1]; [tap('Next') for _ in range(3)]
        tap('Done'); wait(400); assert not tour.count() and page() == 'top' and not steps() and not p.locator('.plan-card-expanded').count(), start
        assert not p.evaluate("document.body.classList.contains('meal-tour-on')")
    assert saved() == before, 'the tour changes nothing'
    # Back on the first card ends it, and the app stays; X from the middle ends it on Meals; the pages behind can't be tapped
    n = p.evaluate('history.length'); open_tour(); back(); assert not tour.count() and page() == 'top' and not steps()
    open_tour(); [tap('Next') for _ in range(3)]; p.mouse.click(30, 100); wait(); assert page() == 'grocery' and tour.count() == 1
    tap('End tutorial'); wait(400); assert not tour.count() and page() == 'top' and not steps()
    tap('Groceries'); assert page() == 'grocery'; back(); assert page() == 'top', 'Back still walks the pages'
    # a redraw behind the card keeps the lit part right; Tab stays in the card; Help is reachable again
    open_tour(); tap('Next'); ev('renderList({readOnly:true})'); wait(); check('redraw')
    for _ in range(4): p.keyboard.press('Tab'); assert p.evaluate("!!document.activeElement.closest('.meal-tour-card')")
    tap('End tutorial'); wait()
    # Next week showing, Group by meal, every name long, large text, small phone, sideways
    ev("rotationWeekOffset=1;%s.setItem('mealRotationGroceryViewV1','meal');meals.forEach(m=>m.name='Slow Roasted Boneless Pork Shoulder with Charred Chimichurri and Pickled Onions '+m.id);render()" % st); wait()
    for label, size, text in (('long', (360, 740), 'normal'), ('large', (360, 640), 'extra'), ('small', (320, 568), 'normal'), ('wide', (740, 360), 'normal')):
        p.set_viewport_size({'width': size[0], 'height': size[1]}); p.evaluate("t=>document.body.dataset.mealTextSize=t", text); wait(); open_tour(); assert ev('rotationWeekOffset') == 0
        for i in range(5):
            g = p.evaluate("()=>{const c=document.querySelector('.meal-tour-card').getBoundingClientRect(),b=document.querySelector('.meal-tour-card .onboarding-next').getBoundingClientRect();return [c.top,c.bottom,b.bottom,innerHeight]}")
            if label == 'wide': p.screenshot(path=str(OUT / f'{app}-wide-{i+1}.png')); assert g[0] >= 0 and g[1] <= g[3], g
            else: check('%s-%d' % (label, i + 1))
            tap('Next' if i < 4 else 'Done')
        wait()
    p.set_viewport_size({'width': 360, 'height': 740}); p.evaluate("document.body.dataset.mealTextSize='normal'")
    # no recipes: honest wording, the Change any meal card is left out
    ev("meals=[];mealPlans.forEach(p=>{p.weekdayMealOverrides={}});weekdayMealOverrides={};render()"); wait(600)
    if p.locator('[role=dialog]').count(): back()  # 'Add your first recipe'
    open_tour(); assert (count.inner_text(), title.inner_text()) == ('1 of 4', 'Your week goes here'), (count.inner_text(), title.inner_text(), ev('JSON.stringify(recipePlanEntries(activePlanId))'), p.locator('.plan-meal-card').first.inner_html()[:600])
    p.screenshot(path=str(OUT / (app + '-empty-1.png'))); tap('Next'); assert title.inner_text() == TITLES[2]; tap('Next'); assert title.inner_text() == 'Your shopping list writes itself'; check('empty-2', False); tap('Next'); tap('Done')
    c.close(); assert not errors, errors

    # the offer: after first-time setup, once
    def fresh():
        c = browser.new_context(viewport={'width': 360, 'height': 740}, device_scale_factor=2); p = c.new_page(); p.on('pageerror', lambda e: errors.append(str(e)))
        p.goto(p_base + '/' + name); p.get_by_role('button', name='Get started').wait_for(); p.wait_for_timeout(500); return c, p
    p_base = 'http://localhost:8765'
    for answer in ('Show me around', 'Not now'):
        c, p = fresh(); offer = p.get_by_role('dialog', name='Your week is ready'); press = lambda n: (p.get_by_role('button', name=n, exact=True).last.click(), p.wait_for_timeout(500))
        press('Get started')
        for _ in range(8):
            go = p.locator('.onboarding-next'); last = go.inner_text(); go.click(); p.wait_for_timeout(500)
            if not p.locator('#onboardingTitle').count(): break
        offer.wait_for(); p.wait_for_timeout(400); p.screenshot(path=str(OUT / (app + '-offer.png')))
        press(answer)
        if answer == 'Not now': assert not offer.count() and p.locator('#setupBanner').count() == 1
        else:
            assert p.locator('#mealTourTitle').inner_text() == TITLES[0]; p.screenshot(path=str(OUT / (app + '-fresh-1.png')))
            for i in range(4): press('Next'); p.screenshot(path=str(OUT / ('%s-fresh-%d.png' % (app, i + 2)))); assert p.locator('#mealTourTitle').inner_text() == TITLES[i + 1]
            press('Done'); assert not p.locator('#setupBanner').count()
        p.reload(); p.wait_for_timeout(1500); assert not p.locator('[role=dialog]').count(), 'asked once'; c.close()
    if name == 'index.html':
        c, p = fresh(); p.get_by_role('button', name='Try it with example recipes').click(); p.get_by_role('dialog', name='Your week is ready').wait_for(); p.wait_for_timeout(300)
        p.go_back(); p.wait_for_timeout(500); assert not p.locator('[role=dialog]').count() and p.locator('.plan-meal-card').count() == 7; c.close()
    assert not errors, errors
    print('PASS', name)


with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path='/opt/pw-browsers/chromium')
    for f in sys.argv[1:] or ['index.html', 'meal-rotation-test.html']: run(b, f)
    b.close()
