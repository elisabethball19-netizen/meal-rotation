"""v963 (O34): the five-card tutorial. Both app files at 360px: offered once after first-time setup (and after the example week), never to people who
already set up; A quick look around in Help from every page; each card's lit part is on screen, above the card and off the bottom bar; Back goes one card back;
X and Done return to Meals; nothing saved changes; no spent Back steps; no recipes, long names, large text, small phone, Group by meal, a filter with no
groups, Next week showing. Run: python3 tests/v963_tour_browser.py [index.html|meal-rotation-test.html] (shots in /tmp/v963)"""
import json, sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import setup_walk as sw
import sides_batch127_browser as sb
sb.fixture.HOOK += "window.h963={x:src=>eval(src)};"
OUT = Path('/tmp/v963'); OUT.mkdir(exist_ok=True)
TITLES = ['Your week is planned', 'Change any meal', 'Next week plans itself', 'Your shopping list is ready', 'Your recipes live here']
# the bottom-bar button that is lit (its words)
LIT = """()=>{const holes=[...document.querySelectorAll('.meal-tour-dim rect[stroke]')].map(r=>r.getBoundingClientRect()),lit=[...document.querySelectorAll('#mealBottomNav [data-destination]')].filter(b=>{const r=b.getBoundingClientRect(),x=(r.left+r.right)/2,y=(r.top+r.bottom)/2;return holes.some(h=>h.left<x&&h.right>x&&h.top<y&&h.bottom>y)});return lit.map(b=>b.textContent.trim()).join()}"""
# the ring and the frame around it are one and the same, or have clear space between them (v968); gives the smallest space
GAP = """()=>{const b=e=>e.getBoundingClientRect(),ring=document.querySelector('.meal-tour-tap');if(!ring||ring.getBoundingClientRect().top>b(document.querySelector('.meal-tour-card')).top)return 99;
  const r=b(ring),x=(r.left+r.right)/2,y=(r.top+r.bottom)/2;const f=[...document.querySelectorAll('.meal-tour-dim rect[stroke]')].map(b).find(q=>q.left<x&&q.right>x&&q.top<y&&q.bottom>y);
  const d=[r.left-f.left,f.right-r.right,r.top-f.top,f.bottom-r.bottom];return d.every(v=>Math.abs(v)<1)?99:Math.round(Math.min(...d)*10)/10}"""


def run(browser, name):
    app = name.split('.')[0]; st = 'testStorage' if 'test' in name else 'localStorage'
    c, p, errors, _ = sb.open_page(browser, name); p.set_viewport_size({'width': 360, 'height': 740}); p.set_default_timeout(5000)
    ev = lambda code: p.evaluate('h963.x(%s)' % json.dumps(code)); wait = lambda ms=350: p.wait_for_timeout(ms)
    tour, title, count = p.locator('.meal-tour'), p.locator('#mealTourTitle'), p.locator('.meal-tour-top span')
    tap = lambda n: ((p.locator('.onboarding-next') if n == 'Next' else p.get_by_role('button', name=n, exact=True).last).click(), wait(), p.wait_for_function("!document.querySelector('.meal-tour-waiting')"), wait(80))
    back = lambda: (p.evaluate('()=>window.history.back()'), wait(500), p.wait_for_function("!document.querySelector('.meal-tour-waiting')"), wait(80))
    saved = lambda: ev("JSON.stringify([meals,cats,mealPlans,weekdayCategories,weekdayMealOverrides])")
    page = lambda: ev("!showTop?'groups':groceryTabActive?'grocery':allMealsActive||aiTabActive?'other':'top'")
    steps = lambda: ev("!!(window.history.state&&(window.history.state.mealRotationGroupDialog))")
    def open_tour(): p.evaluate('window.scrollTo(0,0)'); wait(); p.locator('#help').click(); wait(); tap('A quick look around'); wait(400); p.wait_for_function("!document.querySelector('.meal-tour-waiting')"); wait(80); assert tour.count() == 1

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
    for start in ('Meals', 'Groceries', 'Recipes'):
        tap(start); wait(); open_tour()
        # Next only: the shown cards, their page, and what is lit in the bottom bar (plus the button to tap next)
        for i, (n, where, lit) in enumerate(((0, 'top', 'Meals'), (1, 'top', 'Meals'), (2, 'top', 'Meals,Groceries'), (3, 'grocery', 'Recipes,Groceries'), (4, 'groups', 'Recipes'), (4, 'groups', 'Recipes'))):
            assert title.inner_text() == TITLES[n] and count.inner_text() == '%d of 6' % (i + 1), (start, i, title.inner_text())
            assert page() == where; check('%s-%d' % (start.replace(' ', ''), i + 1)); assert p.evaluate(LIT) == lit, (i, p.evaluate(LIT))
            assert p.evaluate(GAP) >= 5, (i, p.evaluate(GAP))
            assert p.evaluate("document.activeElement.id") == 'mealTourTitle'
            assert (p.locator('.plan-card-expanded').count() == 1) == (i == 1) and (p.locator('.master-category-open').count() == 1) == (i == 5), i
            assert ('Want more?' in p.locator('.meal-tour-card').inner_text()) == (i == 5) and ev('rotationWeekOffset') == (1 if i == 2 else 0)
            if i < 5: tap('Next')
        back(); assert title.inner_text() == TITLES[4] and not p.locator('.master-category-open').count(), 'Back closes the group'
        back(); assert title.inner_text() == TITLES[3] and page() == 'grocery'
        # card two asks for Next week, card three shows it; Back returns to this week with the meal open
        tap('Back'); assert title.inner_text() == TITLES[2] and ev('rotationWeekOffset') == 1; back(); assert title.inner_text() == TITLES[1] and ev('rotationWeekOffset') == 0 and p.locator('.plan-card-expanded').count() == 1
        assert p.evaluate(GAP) >= 5, p.evaluate(GAP); p.locator('.meal-tour-tap').click(); wait(1500); assert ev('rotationWeekOffset') == 1 and p.evaluate(LIT) == 'Meals,Groceries'; check('nextweek')
        for want in ('grocery', 'groups', 'groups'): p.locator('.meal-tour-tap').click(); wait(2500); assert page() == want
        tap('Done'); wait(400); assert not tour.count() and page() == 'top' and ev('rotationWeekOffset') == 0 and not steps() and not p.locator('.plan-card-expanded').count(), start
        assert not p.evaluate("document.body.classList.contains('meal-tour-on')")
    assert saved() == before, 'the tour changes nothing'
    # Back on the first card ends it, and the app stays; X from the middle ends it on Meals; the pages behind can't be tapped
    n = p.evaluate('history.length'); open_tour(); back(); assert not tour.count() and page() == 'top' and not steps()
    open_tour(); [tap('Next') for _ in range(3)]; p.mouse.click(30, 100); wait(); assert page() == 'grocery' and tour.count() == 1
    tap('End tutorial'); wait(400); assert not tour.count() and page() == 'top' and not steps()
    tap('Groceries'); assert page() == 'grocery'; back(); assert page() == 'top', 'Back still walks the pages'
    # v967: the arrow of the first day with a meal is ringed, inside the lit part; a tap slides that meal open and card two comes a second later
    arrow = p.locator('.meal-tour-tap'); waiting = lambda: p.locator('.meal-tour-waiting').count(); opened = lambda: p.locator('.plan-card-expanded').count()
    RING = """()=>{const b=e=>e.getBoundingClientRect(),r=b(document.querySelector('.meal-tour-tap')),t=b([...document.querySelectorAll('.plan-meal-card')].find(c=>!['','—'].includes(c.querySelector('.mealname')?.textContent.trim())).querySelector('.meal-actions-toggle')),h=b(document.querySelector('.meal-tour-dim rect[stroke]')),k=b(document.querySelector('.meal-tour-card'));
      return Math.abs((r.top+r.bottom)/2-(t.top+t.bottom)/2)<2&&Math.abs((r.left+r.right)/2-(t.left+t.right)/2)<8&&r.left>=h.left&&r.right<=h.right&&r.top>=h.top-3&&r.bottom<=h.bottom+3&&r.bottom<=k.top}"""
    open_tour(); assert arrow.count() == 1 and p.evaluate(RING) and 'Try tapping this down arrow.' in p.locator('.meal-tour-card').inner_text()
    arrow.click(); wait(600); assert opened() == 1 and waiting() == 1 and not arrow.count(); wait(1100); assert not waiting() and title.inner_text() == TITLES[1]; check('tapped')
    assert not p.evaluate("document.querySelector('.plan-card-expanded').style.height")
    back(); assert title.inner_text() == TITLES[0] and not opened() and p.evaluate(RING), 'Back closes the meal again'
    arrow.click(); wait(150); back(); assert title.inner_text() == TITLES[0] and not opened() and not waiting(); wait(1500); assert title.inner_text() == TITLES[0] and not waiting() and arrow.count() == 1, 'Back while it slides'
    # another page shows as it is for a second and a half, only its button lit; taps do nothing, Back and X still work
    DIM = "document.querySelector('.meal-tour-dim>mask+rect').getAttribute('fill-opacity')"
    [tap('Next') for _ in range(2)]; p.locator('.onboarding-next').click(); wait(400); assert page() == 'grocery' and p.evaluate(DIM) == '0' and p.evaluate(LIT) == 'Groceries' and waiting() == 1 and not arrow.count() and p.evaluate('scrollY') == 0
    p.screenshot(path=str(OUT / (app + '-page.png'))); ticked = p.locator('.master-grocery-item input:checked').count(); box = p.locator('.master-grocery-item input').first.bounding_box(); p.mouse.click(box['x'] + 8, box['y'] + 8); p.mouse.click(40, 710); p.mouse.click(180, 560); wait(200)
    assert page() == 'grocery' and p.locator('.master-grocery-item input:checked').count() == ticked and waiting() == 1; wait(1500); assert p.evaluate(DIM) == '0.5' and not waiting() and title.inner_text() == TITLES[3]
    p.locator('.onboarding-next').click(); wait(300); p.evaluate('()=>window.history.back()'); wait(300); assert page() == 'grocery' and tour.count() == 1; wait(2200); assert title.inner_text() == TITLES[3] and not waiting()
    p.locator('.onboarding-next').click(); wait(300); p.evaluate("document.querySelector('.meal-tour-top button').click()"); wait(2000); assert not tour.count() and page() == 'top' and not steps() and saved() == before; open_tour()
    p.keyboard.press('Tab'); p.keyboard.press('Tab'); p.keyboard.press('Tab'); arrow.focus(); p.keyboard.press('Enter'); wait(1700); assert title.inner_text() == TITLES[1]; back()
    p.evaluate("document.querySelector('.meal-tour-card .onboarding-next').click();document.querySelector('.meal-tour-tap')?.click()"); wait(1700); assert title.inner_text() == TITLES[1] and opened() == 1
    back(); arrow.click(); wait(100); p.evaluate("document.querySelector('.meal-tour-top button').click()"); wait(1600); assert not tour.count() and not opened() and not steps() and saved() == before
    p.emulate_media(reduced_motion='reduce'); open_tour(); arrow.click(); wait(100); assert opened() == 1 and waiting() == 1; wait(1200); assert not waiting(); tap('End tutorial'); p.emulate_media(reduced_motion='no-preference')
    # the only meal is on the last day: the lit part starts there
    keep = ev("(()=>{const a=orderedDays(),c=JSON.stringify(weekdayCategories),d=recipePlanEntries(activePlanId).find(e=>e.meal);const last=a.at(-1);weekdayCategories[d.day]=[];weekdayCategories[last]=[d.cat];const p=mealPlans.find(p=>p.id===activePlanId);p.weekdayCategories=weekdayCategories;render();return c})()"); wait(500)
    p.screenshot(path=str(OUT / (app + '-lastday-week.png'))); open_tour(); assert p.evaluate(RING) and p.locator('.meal-tour-tap').count(), 'last day'; check('lastday-1'); arrow.click(); wait(1700); check('lastday-2'); tap('End tutorial'); ev('weekdayCategories=%s;mealPlans.find(p=>p.id===activePlanId).weekdayCategories=weekdayCategories;render()' % keep); wait()
    # a redraw behind the card keeps the lit part right; Tab stays in the card; Help is reachable again
    open_tour(); tap('Next'); ev('renderList({readOnly:true})'); wait(); check('redraw')
    for _ in range(4): p.keyboard.press('Tab'); assert p.evaluate("!!document.activeElement.closest('.meal-tour')")
    tap('End tutorial'); wait()
    # Next week showing, Group by meal, every name long, large text, small phone, sideways
    ev("rotationWeekOffset=1;%s.setItem('mealRotationGroceryViewV1','meal');meals.forEach(m=>m.name='Slow Roasted Boneless Pork Shoulder with Charred Chimichurri and Pickled Onions '+m.id);render()" % st); wait()
    for label, size, text in (('long', (360, 740), 'normal'), ('large', (360, 640), 'extra'), ('small', (320, 568), 'normal'), ('wide', (740, 360), 'normal')):
        p.set_viewport_size({'width': size[0], 'height': size[1]}); p.evaluate("t=>document.body.dataset.mealTextSize=t", text); wait(); open_tour(); assert ev('rotationWeekOffset') == 0
        for i in range(6):
            g = p.evaluate("()=>{const c=document.querySelector('.meal-tour-card').getBoundingClientRect(),b=document.querySelector('.meal-tour-card .onboarding-next').getBoundingClientRect();return [c.top,c.bottom,b.bottom,innerHeight]}")
            if label == 'wide': p.screenshot(path=str(OUT / f'{app}-wide-{i+1}.png')); assert g[0] >= 0 and g[1] <= g[3], g
            else:
                check('%s-%d' % (label, i + 1)); assert i or p.evaluate(RING), label
            tap('Next' if i < 5 else 'Done')
        wait()
    p.set_viewport_size({'width': 360, 'height': 740}); p.evaluate("document.body.dataset.mealTextSize='normal'")
    # no recipes: honest wording, the Change any meal card is left out
    ev("meals=[];mealPlans.forEach(p=>{p.weekdayMealOverrides={}});weekdayMealOverrides={};render()"); wait(600)
    if p.locator('[role=dialog]').count(): back()  # 'Add your first recipe'
    open_tour(); assert (count.inner_text(), title.inner_text()) == ('1 of 4', 'Your week goes here') and not arrow.count() and 'arrow' not in p.locator('.meal-tour-card').inner_text(), (count.inner_text(), title.inner_text(), ev('JSON.stringify(recipePlanEntries(activePlanId))'), p.locator('.plan-meal-card').first.inner_html()[:600])
    p.screenshot(path=str(OUT / (app + '-empty-1.png'))); tap('Next'); assert title.inner_text() == TITLES[2]; tap('Next'); assert title.inner_text() == 'Your shopping list writes itself'; check('empty-2', False); tap('Next'); tap('Done')
    c.close(); assert not errors, errors

    # the offer: after first-time setup, once
    def fresh():
        c = browser.new_context(viewport={'width': 360, 'height': 740}, device_scale_factor=2); p = c.new_page(); p.on('pageerror', lambda e: errors.append(str(e)))
        p.goto(p_base + '/' + name); p.get_by_role('button', name='Get started').wait_for(); p.wait_for_timeout(500); return c, p
    p_base = 'http://localhost:8765'
    for answer in ('Show me around', 'Not now'):
        c, p = fresh(); offer = p.get_by_role('dialog', name='Your week is ready'); press = lambda n: ((p.locator('.onboarding-next') if n == 'Next' else p.get_by_role('button', name=n, exact=True).last).click(), p.wait_for_timeout(500), p.wait_for_function("!document.querySelector('.meal-tour-waiting')"))
        sw.to_recipes(p); sw.tap(p, 'No recipes yet'); sw.pick_nights(p)
        for _ in range(8):
            go = p.locator('.onboarding-next'); last = go.inner_text(); go.click(); p.wait_for_timeout(500)
            if not p.locator('#onboardingTitle').count(): break
        offer.wait_for(); p.wait_for_timeout(400); p.screenshot(path=str(OUT / (app + '-offer.png')))
        press(answer)
        if answer == 'Not now':
            # S436: the page's video waits behind setup's message and shows as soon as that is closed, or after See shopping list
            assert not offer.count() and p.locator('#setupBanner').count() == 1 and not p.locator('#pageVideoCard').count(); p.screenshot(path=str(OUT / (app + '-banner.png')))
            if name == 'index.html': p.locator('#setupBanner .onboarding-dismiss').click()
            else: press('See shopping list'); assert not p.locator('#pageVideoCard').count(); p.locator('#mealBottomNav [data-destination]', has_text='Meals').click()
            p.wait_for_timeout(400); assert not p.locator('#setupBanner').count() and p.locator('#pageVideoCard').is_visible(), [e.get_attribute('class') for e in p.locator('#setupBanner,#pageVideoCard,[data-page-tip]').all()]; p.screenshot(path=str(OUT / (app + '-video-card.png')))
        else:
            assert p.locator('#mealTourTitle').inner_text() == TITLES[0]; p.screenshot(path=str(OUT / (app + '-fresh-1.png')))
            for i in range(5): press('Next'); p.screenshot(path=str(OUT / ('%s-fresh-%d.png' % (app, i + 2)))); assert p.locator('#mealTourTitle').inner_text() == TITLES[min(4, i + 1)]
            press('Done'); assert not p.locator('#setupBanner').count()
        p.reload(); p.wait_for_timeout(1500); assert not p.locator('[role=dialog]').count(), 'asked once'; c.close()
    if name == 'index.html':
        c, p = fresh(); p.get_by_role('button', name='Try it with example recipes').click(); p.get_by_role('dialog', name='Your week is ready').wait_for(); p.wait_for_timeout(300)
        p.go_back(); p.wait_for_timeout(500); assert not p.locator('[role=dialog]').count() and p.locator('.plan-meal-card').count() == 7 and p.locator('#pageVideoCard').is_visible(); c.close()
    assert not errors, errors
    print('PASS', name)


with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path='/opt/pw-browsers/chromium')
    for f in sys.argv[1:] or ['index.html', 'meal-rotation-test.html']: run(b, f)
    b.close()
