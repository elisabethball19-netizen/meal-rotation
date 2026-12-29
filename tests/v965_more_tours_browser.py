"""v965 (O35): the four tutorials listed in Help. Both app files: each page's Help (Groceries and Ask AI have their own) puts its own tutorial first; every
card at 360px has its lit part on screen, above the card and off the bottom bar; phone Back goes one card back; X, Done and Back end on the page the tutorial
was opened from, as it was; nothing saved changes, not even open sections, settings or grocery choices; no spent Back steps; Ask AI off; copy-only AI; long
names, large text, small phone; nothing planned. Run: python3 tests/v965_more_tours_browser.py [index.html|meal-rotation-test.html] (shots in /tmp/v965)"""
import json, sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
sb.fixture.HOOK += "window.h964={x:src=>eval(src)};"
OUT = Path('/tmp/v965'); OUT.mkdir(exist_ok=True)
TOURS = {'How your meals are picked': ['Every day has a group', 'Choose a day’s groups', 'Recipes wait in line', 'Tired of a recipe?', 'Want one sooner?'],
         'What a meal card can do': ['Fix the recipe or its groceries', 'Not tonight?', 'Cook more or less', 'Tell the app what you think', 'Add a side'],
         'Groceries': ['See what each item is for', 'Decide once what you buy', 'Add anything else', 'Shop your way', 'Change one meal, just this week', 'Set it up once'],
         'Ask AI': ['Choose your AI', 'Ask for ideas or help', 'Say it once', 'Send it to your AI', 'Bring the answer back']}
# cards shown, the same when every lit button is tapped and when only Next is pressed (v973: Next used to pass some by, and their Try tapping line with them)
STATES = {'How your meals are picked': 5, 'What a meal card can do': 7, 'Groceries': 9, 'Ask AI': 9}
RING = """()=>{const b=e=>e.getBoundingClientRect(),ring=document.querySelector('.meal-tour-tap'),line=document.querySelector('.meal-tour-try');if(!ring||!line)return !ring&&!line;
  const r=b(ring),k=b(document.querySelector('.meal-tour-card')),x=(r.left+r.right)/2,y=(r.top+r.bottom)/2;
  return r.width>=36&&r.height>=30/* v1050: centred press boxes are 30px */&&r.left>=0&&r.right<=innerWidth&&(r.bottom<=k.top||r.top>=k.bottom)&&[...document.querySelectorAll('.meal-tour-dim rect[stroke]')].some(h=>{const q=b(h);return q.left<=x&&q.right>=x&&q.top<=y&&q.bottom>=y})}"""
# the bottom-bar button that is lit
LIT = """()=>{const holes=[...document.querySelectorAll('.meal-tour-dim rect[stroke]')].map(r=>r.getBoundingClientRect()),lit=[...document.querySelectorAll('#mealBottomNav [data-destination]')].filter(b=>{const r=b.getBoundingClientRect(),x=(r.left+r.right)/2,y=(r.top+r.bottom)/2;return holes.some(h=>h.left<x&&h.right>x&&h.top<y&&h.bottom>y)});return lit.map(b=>b.textContent.trim()).join()}"""
# the ring and the frame around it are one and the same, or have clear space between them (v968); gives the smallest space
GAP = """()=>{const b=e=>e.getBoundingClientRect(),ring=document.querySelector('.meal-tour-tap');if(!ring||ring.getBoundingClientRect().top>b(document.querySelector('.meal-tour-card')).top)return 99;
  const r=b(ring),x=(r.left+r.right)/2,y=(r.top+r.bottom)/2;const f=[...document.querySelectorAll('.meal-tour-dim rect[stroke]')].map(b).find(q=>q.left<x&&q.right>x&&q.top<y&&q.bottom>y);
  const d=[r.left-f.left,f.right-r.right,r.top-f.top,f.bottom-r.bottom];return d.every(v=>Math.abs(v)<1)?99:Math.round(Math.min(...d)*10)/10}"""

# a pictured pop-up (v969): its frame is its own edge, it ends between two rows, and the page behind it is soft
POPUP = """()=>{const panel=document.querySelector('.meal-tour-picture>[class]>*');if(!panel||document.querySelector('.meal-tour-page'))return '';
  const p=panel.getBoundingClientRect(),holes=[...document.querySelectorAll('.meal-tour-dim rect[stroke]')].map(e=>e.getBoundingClientRect()),f=holes.find(h=>Math.abs(h.left-p.left)<3.5&&Math.abs(h.right-p.right)<3.5);
  if(!f)return 'frame '+JSON.stringify([p,holes]);if(f.top<p.top-1.5||f.bottom>p.bottom+1.5)return 'wider than the pop-up';
  if(!getComputedStyle(document.querySelector('.meal-tour'),'::before').backdropFilter.includes('blur'))return 'not soft';if(f.height<110)return '';
  const cut=[...panel.querySelectorAll('label,button,input')].map(e=>[e,e.getBoundingClientRect()]).filter(([e,r])=>r.width>1&&r.height>1&&r.height<130&&((r.top<f.bottom-(document.querySelector('.meal-tour-tap')?10:3)/* a row's empty edge under the ring is fine */&&r.bottom>f.bottom+3)||(r.top<f.top-3&&r.bottom>f.top+3)));return cut.map(([e])=>e.textContent.slice(0,30)||e.tagName).join('|')}"""


def run(browser, name):
    app = name.split('.')[0]; st = 'testStorage' if 'test' in name else 'localStorage'
    c, p, errors, _ = sb.open_page(browser, name); p.set_viewport_size({'width': 360, 'height': 740}); p.set_default_timeout(5000); p.on('pageerror', lambda e: errors.append(str(e)))
    p.on('console', lambda m: errors.append(m.text) if 'Tutorial picture skipped' in m.text else None)
    ev = lambda code: p.evaluate('h964.x(%s)' % json.dumps(code)); wait = lambda ms=250: p.wait_for_timeout(ms)
    tour, title, count = p.locator('.meal-tour'), p.locator('#mealTourTitle'), p.locator('.meal-tour-top span')
    tap = lambda n: ((p.locator('.onboarding-next') if n == 'Next' else p.locator('.meal-tour-card').get_by_role('button', name=n, exact=True)).click(), wait(), still())
    still = lambda: (p.wait_for_function("!document.querySelector('.meal-tour-waiting')"), wait(60))
    nav = lambda key: (p.locator('#mealBottomNav [data-destination=%s]' % key).click(), wait())
    back = lambda: (p.evaluate('()=>window.history.back()'), wait(450), still())
    # everything kept on the phone, except which page was last shown
    kept = lambda: json.loads(ev("JSON.stringify(Object.fromEntries(Object.keys(captureBackupStorage()).filter(k=>!/LastView|CurrentView/.test(k)).sort().map(k=>[k,%s.getItem(k)])))" % st))
    view = lambda: ev("JSON.stringify([appViewSnapshot(),rotationWeekOffset,[...expandedPlanCards],[...masterExpandedCategories],aiTastesOpen,aiPasteOpen,aiOpenCard,expandedGroupRecipe,[...masterSectionExpansion]])")
    steps = lambda: ev("!!(window.history.state&&window.history.state.mealRotationGroupDialog)")

    def help_list():
        p.evaluate('scrollTo(0,0)'); p.locator('#help').click(); wait()
        return p.locator('.help-tours .help-tour-row').all_inner_texts()

    def open_tour(which): help_list(); p.locator('.help-tour-row', has_text=which).first.click(); wait(400); still(); assert tour.count() == 1

    def check(which, i, label):
        g = p.evaluate("""()=>{const b=e=>{const r=e.getBoundingClientRect();return {l:r.left,t:r.top,r:r.right,b:r.bottom}},s=document.querySelector('.meal-tour');
          return {card:b(s.querySelector('.meal-tour-card')),nav:b(document.querySelector('#mealBottomNav')),holes:[...s.querySelectorAll('.meal-tour-dim rect[stroke]')].map(b),wide:document.documentElement.scrollWidth,w:innerWidth,dialogs:document.querySelectorAll('[aria-modal=true]').length,focus:document.activeElement.id}}""")
        p.screenshot(path=str(OUT / ('%s-%s-%s%d.png' % (app, label, which.split()[0], i)))); card, bar = g['card'], g['nav']; where = (which, i, label, g)
        assert card['b'] <= bar['t'] and card['t'] >= 0 and card['l'] >= 0 and card['r'] <= g['w'] and g['wide'] <= g['w'] and g['dialogs'] == 1 and g['focus'] == 'mealTourTitle', where
        lit = [h for h in g['holes'] if h['t'] < bar['t'] - 10]; assert lit, where
        # v1042: a floating + to tap is lit below the card
        for h in lit: assert (h['b'] <= card['t'] or h['t'] >= card['b']) and h['t'] >= 0 and h['b'] - h['t'] > 20 and h['r'] - h['l'] > 30, where
        assert p.evaluate(RING), ('ring', where)
        # v983: a screen that asks for a tap has a quiet Skip this step; only one with nothing to tap has the green button
        green = p.locator('.meal-tour-card .onboarding-primary'); asks = p.locator('.meal-tour-tap').count(); words = p.locator('.onboarding-next').inner_text()
        assert green.count() == (0 if asks else 1) and (words == 'Skip this step') == bool(asks) and p.locator('.onboarding-next').is_visible(), (asks, words, where)
        assert not p.evaluate(POPUP), ('popup', p.evaluate(POPUP), where)
        g = p.evaluate(GAP); assert g >= (5 if label.startswith('normal') else 3), ('gap', g, where)
        want = ev("!showTop?'groups':groceryTabActive?'grocery':aiTabActive?'ai':'top'"); button = p.locator('#mealBottomNav [data-destination=%s]' % want)
        got = set(filter(None, p.evaluate(LIT).split(','))); own = {button.inner_text().replace('\n', ' ').strip()} if button.count() else set(); ask = p.locator('.meal-tour-try')
        if p.locator('.meal-tour-page').count(): assert not got, ('Settings lights no tab', got, where); own = set()
        assert own <= got and all('Now tap ' + tab + '.' in ask.inner_text() for tab in got - own), (want, got, where)

    def walk(which, label, titles=None, taps=True):
        """to the last card: tapping whatever is lit, or with Next only. Ends on the last card, not yet Done"""
        titles, seen, n = titles or TOURS[which], [], 0
        while True:
            now = title.inner_text(); n += 1; seen += [now] if seen[-1:] != [now] else []
            number, _, total = count.inner_text().split(' ')
            assert seen == titles[:len(seen)] and int(number) == n and (label != 'normal' or int(total) == STATES[which]), (which, seen, count.inner_text(), n)
            check(which, n, label + ('' if taps else 'next')); ring = p.locator('.meal-tour-tap')
            if taps and ring.count(): ring.click(); wait(); still()
            elif p.locator('.onboarding-next').inner_text() == 'Done': assert number == total, count.inner_text(); break
            else: tap('Next')
        assert seen == titles, (which, seen)
        if label == 'normal': assert n == STATES[which], (which, taps, n)

    def rewind(which):
        """phone Back undoes a tap first, then goes one card back, down to the first card"""
        seen = []
        for _ in range(20):
            now = title.inner_text(); seen += [now] if seen[-1:] != [now] else []
            if count.inner_text().startswith('1 ') and not p.locator('.meal-tour-card .onboarding-back').count(): break
            back(); assert tour.count() == 1 and not p.locator('.meal-tour-waiting').count()
        assert seen == TOURS[which][::-1], (which, seen)

    # Help: own tutorial first, own title
    ev("syncIngredientMaster();%s.setItem(AI_FEATURES_KEY,'on');render()" % st); wait()
    for key, head, first in (('top', 'Meals help', 'A quick look around'), ('groups', 'Recipes help', 'How your meals are picked'), ('grocery', 'Groceries help', 'Groceries'), ('ai', 'Ask AI help', 'Ask AI')):
        nav(key); got = help_list(); assert got[0] == first and sorted(got) == sorted([*TOURS, 'A quick look around', 'Cooking from a recipe']) and got.index('A quick look around') == (0 if key == 'top' else 1), got
        d = p.locator('[aria-modal=true]'); assert d.locator('h2').inner_text() == head; p.screenshot(path=str(OUT / (f'{app}-help-{key}.png'))); d.get_by_role('button', name='Close').click(); wait()
    # opened from each page: all cards, then back where it started with nothing changed
    ev("mealTour||0;openIngredientMaster()"); wait(); back(); ev('openRecurringDayEditor("Monday")'); wait(); back(); ev("setMasterRecipeSectionOpen(tourGroup(),true,false)")
    for key, which, end in (('ai', 'How your meals are picked', 'Done'), ('top', 'What a meal card can do', 'X'), ('grocery', 'Groceries', 'Done'), ('groups', 'Groceries', 'X'), ('groups', 'Ask AI', 'Done')):
        nav(key); before, seen = kept(), view(); open_tour(which); walk(which, 'normal'); rewind(which); walk(which, 'normal', taps=False)
        tap('Done' if end == 'Done' else 'End tutorial'); wait(450); assert not tour.count() and view() == seen and not steps(), (which, view(), seen)
        after = kept(); assert after == before, (which, [k for k in {*after, *before} if after.get(k) != before.get(k)])
        assert not p.locator('.hidden-check,#settingsPanel:not(.hidden)').count()
    # Back on the first card ends it on the same page; quick taps do no harm; Back then walks the pages as before
    nav('top'); nav('grocery'); open_tour('Groceries'); back(); assert not tour.count() and ev('groceryTabActive') and not steps()
    open_tour('Groceries')
    for _ in range(30):
        if p.locator('.onboarding-next').inner_text() != 'Done': p.locator('.onboarding-next').click(); wait(60)
    still()
    assert title.inner_text() == 'Set it up once'; tap('Done'); wait(450); back(); assert not ev('groceryTabActive')
    # Settings and the pop-ups still open and close with Back afterwards
    p.locator('#settings').click(); wait(); assert p.locator('#settingsPanel').is_visible() and steps(); back(); assert not p.locator('#settingsPanel').is_visible()
    nav('grocery'); p.get_by_role('button', name='Add grocery item').click(); wait(); assert steps(); back(); assert not p.locator('[aria-modal=true]').count()
    # Ask AI off, and copy only
    ev("%s.setItem(AI_FEATURES_KEY,'off');%s.setItem(AI_TARGET_KEY,'copy');render()" % (st, st)); nav('top'); open_tour('Ask AI')
    walk('Ask AI', 'off'); tap('Back'); tap('Back'); assert 'Copy request' in p.locator('.meal-tour-card').inner_text() or (tap('Next') or 'Copy request' in p.locator('.meal-tour-card').inner_text()); tap('End tutorial'); wait()
    ev("%s.setItem(AI_FEATURES_KEY,'on');render()" % st); wait()
    # Settings with icons only on the meal cards: one even square around the icon, and its name in the words
    ev("document.body.classList.add('hide-action-labels')"); nav('grocery'); open_tour('Groceries')
    while title.inner_text() != 'Change one meal, just this week': tap('Next')
    assert p.locator('.meal-tour-try .meal-tour-name svg').count() == 1 and 'Groceries' in p.locator('.meal-tour-try').inner_text()
    box = p.evaluate("()=>{const b=e=>e.getBoundingClientRect(),r=b(document.querySelector('.meal-tour-tap')),i=b([...document.querySelectorAll('.plan-card-expanded .shared-meal-action-grid>button')].find(x=>x.textContent.includes('Groceries')).querySelector('svg'));return [r.width,r.height,(r.left+r.right-i.left-i.right)/2,(r.top+r.bottom-i.top-i.bottom)/2]}")
    assert abs(box[0] - box[1]) < 1 and abs(box[2]) < 1 and abs(box[3]) < 1, box; check('Groceries', 9, 'icons'); tap('End tutorial'); wait()
    open_tour('What a meal card can do'); walk('What a meal card can do', 'icons'); tap('Done'); ev("document.body.classList.remove('hide-action-labels')")
    # v974: a meal that is already a favorite still has its heart lit beside Adjust
    before = ev("JSON.stringify(meals.map(m=>m.favorite))"); ev("meals.forEach(m=>m.favorite=true);render()"); wait(); open_tour('What a meal card can do')
    while title.inner_text() != 'Tell the app what you think': tap('Next')
    lit = p.evaluate("()=>{const h=[...document.querySelectorAll('.meal-tour-dim rect[stroke]')].map(r=>r.getBoundingClientRect());return [...document.querySelectorAll('.plan-card-expanded .shared-meal-action-grid>button')].filter(b=>{const r=b.getBoundingClientRect(),x=(r.left+r.right)/2,y=(r.top+r.bottom)/2;return h.some(q=>q.left<x&&q.right>x&&q.top<y&&q.bottom>y)}).map(b=>b.textContent.trim())}")
    assert sorted(lit) == ['Adjust', 'Unfavorite'], lit; tap('End tutorial'); wait(); ev("JSON.parse(%s).forEach((f,i)=>{if(f===null)delete meals[i].favorite;else meals[i].favorite=f});render()" % json.dumps(before)); wait()
    # long names, large text, small phone, groceries by meal
    ev("%s.setItem('mealRotationGroceryViewV1','meal');meals.forEach(m=>m.name='Slow Roasted Boneless Pork Shoulder with Charred Chimichurri and Pickled Onions '+m.id);render()" % st); wait()
    for label, size, text in (('large', (360, 700), 'extra'), ('small', (320, 568), 'normal')):
        p.set_viewport_size({'width': size[0], 'height': size[1]}); p.evaluate("t=>document.body.dataset.mealTextSize=t", text); wait()
        for which in TOURS: open_tour(which); walk(which, label, ['Items sit under their meal', *TOURS[which][1:]] if which == 'Groceries' else None); tap('Done')
    p.set_viewport_size({'width': 360, 'height': 740}); p.evaluate("document.body.dataset.mealTextSize='normal'")
    # nothing planned: cards that need a meal are left out; the meal card tutorial says why
    ev("meals=[];mealPlans.forEach(p=>{p.weekdayMealOverrides={}});weekdayMealOverrides={};render()"); wait(500)
    if p.locator('[role=dialog]').count(): back()
    open_tour('What a meal card can do'); walk('What a meal card can do', 'empty', ['Plan a meal first']); tap('Done')
    open_tour('How your meals are picked'); walk('How your meals are picked', 'empty', TOURS['How your meals are picked'][:2]); tap('Done')
    open_tour('Groceries'); walk('Groceries', 'empty', [t for i, t in enumerate(TOURS['Groceries']) if i not in (0, 4)]); tap('Done')
    c.close(); assert not errors, errors
    print('PASS', name)


with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path='/opt/pw-browsers/chromium')
    for f in sys.argv[1:] or ['index.html', 'meal-rotation-test.html']: run(b, f)
    b.close()
