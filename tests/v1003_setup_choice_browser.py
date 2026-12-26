"""v1003 (O38): setup asks whether the app plans the meals. Both app files at 360px (and widths 320/412), clock on a Wednesday and a Saturday:
pick-my-own (3 steps, starters unticked, first week over two calendar weeks, one Dinners group, blank weeks, Undo/Redo, reload, reopen half way, nothing chosen),
split (one group per night, 90 imported recipes shared evenly, 1/2/7 nights), sort by mood (tags, minutes, 'to try'), changing the answers on Back,
an older half-done setup, and turning 'Plan my meals for me' on later with no groups on days.
Run: python3 -m http.server 8765, then python3 tests/v1003_setup_choice_browser.py [index.html|meal-rotation-test.html]"""
import datetime, json, os, sys
from collections import Counter
from playwright.sync_api import sync_playwright
import setup_walk as sw
BASE = os.environ.get('BASE', 'http://localhost:8765'); SHOTS = os.environ.get('SHOTS')
FILES = sys.argv[1:] or ['index.html', 'meal-rotation-test.html']
WED, SAT = datetime.datetime(2026, 12, 23, 9), datetime.datetime(2026, 12, 26, 9)
LONG = 'Grandma Elisabeth’s slow-simmered Sunday chicken and wild rice with extra gravy'


def recipe(name, tags='', minutes=None):
    return {'@type': 'Recipe', 'name': name, 'keywords': tags, 'recipeIngredient': ['1 cup thing ' + name[:12]], 'recipeInstructions': ['Cook.'], **({'prepTime': 'PT5M', 'cookTime': 'PT%dM' % (minutes - 5)} if minutes else {})}


def run(b, file):
    errors = []; tag = file.split('.')[0]
    def page(now=WED, w=360, h=760):
        p = b.new_context(viewport={'width': w, 'height': h}, device_scale_factor=2).new_page(); p.on('pageerror', lambda e: errors.append(str(e))); p.clock.install(time=now)
        p.context.add_init_script("new MutationObserver(()=>document.querySelector('.tour-offer-dialog .onboarding-link')?.click()).observe(document,{childList:true,subtree:true})")
        p.goto(BASE + '/' + file); p.get_by_role('button', name='Get started').wait_for(); p.wait_for_timeout(400); return p
    click = sw.tap; step = lambda p: p.locator('#onboardingStep').inner_text() if p.locator('#onboardingStep').count() else ''; title = lambda p: p.locator('#onboardingTitle').inner_text()
    def shot(p, n):
        if SHOTS: p.screenshot(path='%s/%s-w%s.png' % (SHOTS, tag, n))
        assert p.evaluate("document.documentElement.scrollWidth<=innerWidth"), 'sideways scroll ' + n
    def store(p, key): return p.evaluate("k=>{for(let i=0;i<localStorage.length;i++){const n=localStorage.key(i);if(n.endsWith(k))return JSON.parse(localStorage.getItem(n))}return null}", key)
    meals = lambda p: [m for m in store(p, 'mealRotationDataV1')['meals'] if not m.get('leftoversCard')]; plan = lambda p: store(p, 'mealRotationPlansV1')['plans'][0]
    named = lambda p, i: next((m['name'] for m in meals(p) if str(m['id']) == str(i)), None)
    this_week = lambda p: {d: named(p, i) for d, i in (plan(p).get('occasionalMeals') or {}).items()}
    next_week = lambda p: {c['day']: named(p, c['mealId']) for c in ((plan(p).get('pendingNextWeekV1') or {}).get('choices') or {}).values()}
    tick = lambda p, *n: [p.locator('.onboarding-themes label').filter(has=p.get_by_text(x, exact=True)).locator('input').check() for x in n]
    def bring(rows):
        def go(p):
            with p.expect_file_chooser() as fc: p.locator('.setup-import-row', has_text='Recipe file').click()
            fc.value.set_files({'name': 'r.json', 'mimeType': 'application/json', 'buffer': json.dumps(rows).encode()}); p.wait_for_timeout(900)
        return go
    def choose(p, i, name): p.locator('.setup-first-week .plan-span-name').nth(i).click(); p.wait_for_timeout(250); p.locator('.setup-meal-picker .plan-ahead-choice').filter(has=p.get_by_text(name, exact=True)).click(); p.wait_for_timeout(250)
    rows = lambda p: p.locator('.setup-first-week .plan-span-name').all_inner_texts()
    def reopen(p):
        n = p.context.new_page(); n.on('pageerror', lambda e: errors.append(str(e))); n.clock.install(time=WED); p.close(); n.goto(BASE + '/' + file); n.locator('#onboardingTitle').wait_for(); n.wait_for_timeout(500); return n

    # --- pick my own: three steps, nothing ticked, the days that are left this week and the start of the next
    p = page(); sw.to_recipes(p, 'No, I’ll pick my own'); assert step(p) == 'Step 1 of 3'; click(p, 'No recipes yet'); assert step(p) == 'Step 2 of 3' and title(p) == 'Choose some recipes'
    assert p.locator('.setup-starters input').count() == 64 and p.locator('.setup-starters input:checked').count() == 0 and p.locator('.setup-starters .group-ideas-kind').first.inner_text() == 'TACOS'; shot(p, 'own-2')
    click(p, 'Next'); assert step(p) == 'Step 3 of 3' and rows(p) == [] and 'haven’t chosen any recipes' in p.locator('.onboarding-copy').inner_text(); shot(p, 'own-3-none'); click(p, 'Back')
    tick(p, 'Ground beef tacos', 'Tomato basil pasta', 'Skillet shepherd’s pie', 'Swedish-style meatballs with egg noodles'); p = reopen(p); assert step(p) == 'Step 2 of 3' and p.locator('.setup-starters input:checked').count() == 4
    click(p, 'Next'); assert rows(p) == ['Choose a meal'] * 7 and p.locator('.setup-first-week .group-ideas-kind').all_inner_texts() == ['THIS WEEK', 'NEXT WEEK'] and p.locator('.setup-first-week .days-chip').first.inner_text().split() == ['WED', '23']; shot(p, 'own-3')
    choose(p, 0, 'Ground beef tacos'); choose(p, 3, 'Swedish-style meatballs with egg noodles'); choose(p, 5, 'Tomato basil pasta')
    p.locator('.setup-first-week .iconbtn').nth(1).click(); p.wait_for_timeout(250); assert p.locator('.setup-meal-picker .plan-ahead-choice').first.inner_text().startswith('Skillet') and p.locator('.setup-meal-picker', has_text='On another day').count(); shot(p, 'own-3-pick'); p.go_back(); p.wait_for_timeout(300); assert step(p) == 'Step 3 of 3' and p.locator('.setup-meal-picker').count() == 0
    choose(p, 1, 'Skillet shepherd’s pie'); choose(p, 1, 'Leave this day empty'); assert rows(p) == ['Ground beef tacos', 'Choose a meal', 'Choose a meal', 'Swedish-style meatballs with egg noodles', 'Choose a meal', 'Tomato basil pasta', 'Choose a meal'], rows(p)
    p = reopen(p); assert step(p) == 'Step 3 of 3' and rows(p)[5] == 'Tomato basil pasta'; shot(p, 'own-3-filled')
    # a recipe unticked on the step before leaves its day
    click(p, 'Back'); assert step(p) == 'Step 2 of 3'; p.locator('.setup-starters label', has_text='Swedish').locator('input').uncheck(); click(p, 'Next'); assert rows(p)[3] == 'Choose a meal'; click(p, 'Back'); tick(p, 'Swedish-style meatballs with egg noodles'); click(p, 'Next'); choose(p, 3, 'Swedish-style meatballs with egg noodles')
    p.get_by_role('button', name='Finish', exact=True).dblclick(); p.wait_for_timeout(1200); shot(p, 'own-done')
    assert len(meals(p)) == 4 and {m['cat'] for m in meals(p)} == {'Dinners'} and store(p, 'mealRotationDataV1')['cats'] == ['Sides', 'Dinners', 'Breakfast', 'Lunch'], store(p, 'mealRotationDataV1')['cats']
    want = {'Wednesday': 'Ground beef tacos', 'Saturday': 'Swedish-style meatballs with egg noodles'}; assert this_week(p) == want and next_week(p) == {'Monday': 'Tomato basil pasta'} and plan(p)['ownMealsV1']['schedule']['days'] == {}, (this_week(p), next_week(p))
    assert p.locator('.week-decided-button').count() == 0 and p.locator('.plan-card-group').count() == 0 and 'Here’s your week' in p.locator('#setupBanner').inner_text() and not p.evaluate('window.history.state?.mealRotationSetup')
    p.locator('button[aria-label^=Undo]').first.click(); p.wait_for_timeout(700); assert meals(p) == [] and not plan(p).get('ownMealsV1'), 'one Undo takes setup back'
    p.locator('button[aria-label^=Redo]').first.click(); p.wait_for_timeout(700); assert this_week(p) == want and next_week(p) == {'Monday': 'Tomato basil pasta'}
    p.reload(); p.wait_for_timeout(1300); assert this_week(p) == want and p.locator('#onboardingWelcome').count() == 0 and 'could not be' not in p.locator('body').inner_text()
    click(p, 'See shopping list', 700); g = p.locator('body').inner_text(); assert 'ground beef' in g.lower() and 'egg noodles' in g and 'basil' not in g, g[:500]
    p.locator('[data-destination=top]').click(); p.wait_for_timeout(400); assert p.locator('[data-page-tip=meals-pick-tip]').count() == 1; p.get_by_role('radio', name='Next week').click(); p.wait_for_timeout(500); assert 'Tomato basil pasta' in p.locator('#list').inner_text() and p.locator('#list').inner_text().count('Choose a meal') == 6; shot(p, 'own-next')
    # Help and the tutorials fit this way of planning
    p.locator('#help').click(); p.wait_for_timeout(400); t = p.locator('[role=dialog]').last.inner_text(); assert 'Choosing your meals' in t and 'Tap an empty day' in t and 'decided' not in t and 'rotation' not in t.lower(), t; shot(p, 'own-help')
    p.get_by_role('button', name='Choosing your meals').click(); p.wait_for_timeout(900); seen = []
    for _ in range(9):
        if not p.locator('.meal-tour-card').count(): break
        seen.append(p.locator('#mealTourTitle').inner_text()); shot(p, 'own-tour-%d' % len(seen)); quiet = p.locator('.meal-tour-card button').filter(has_text='Skip this step'); (quiet if quiet.count() else p.locator('.meal-tour-card .onboarding-next')).first.click(); p.wait_for_timeout(1100)
    assert [s for i, s in enumerate(seen) if s not in seen[:i]] == ['You choose every meal', 'Pick from your recipes', 'Pin what you cook most', 'A new week starts empty'], seen

    # turning 'Plan my meals for me' on later: no day has a group yet, so it asks for the nights
    def settings(p):
        p.locator('#settings').click(); p.wait_for_timeout(300); d = p.locator('details[data-settings-group=weekdays]')
        if d.get_attribute('open') is None: d.locator('summary').first.click(); p.wait_for_timeout(300)
        return p.locator('.plan-meals-setting input')
    if p.get_by_role('radio', name='This week').count(): p.get_by_role('radio', name='This week').click(); p.wait_for_timeout(400)
    s = settings(p); assert not s.is_checked(); s.click(); p.wait_for_timeout(400); d = p.locator('[aria-modal=true]').last; assert 'Which nights do you cook?' in d.inner_text() and 'come from Dinners' in d.inner_text(); shot(p, 'on-ask')
    d.get_by_label('Plan my meals').click(); assert 'at least one night' in d.inner_text(); d.get_by_label('Cancel', exact=True).click(); p.wait_for_timeout(300); assert plan(p).get('ownMealsV1') and not p.locator('.plan-meals-setting input').is_checked()
    p.locator('.plan-meals-setting input').click(); p.wait_for_timeout(300)
    for day in ('Wednesday', 'Friday', 'Saturday'): d.get_by_role('button', name=day, exact=True).click()
    assert d.locator('[aria-pressed=true]').count() == 3; shot(p, 'on-picked'); d.get_by_label('Plan my meals').click(); p.wait_for_timeout(700); now = plan(p)
    assert not now.get('ownMealsV1') and {k: v for k, v in now['weekdayCategories'].items() if v and v != ['Dinners'] and 'Dinners' in v} == {} and [k for k, v in now['weekdayCategories'].items() if 'Dinners' in v] == ['Wednesday', 'Friday', 'Saturday'], now['weekdayCategories']; shot(p, 'on-done')
    p.locator('#settings').click(); p.wait_for_timeout(500); body = p.locator('#list').inner_text(); assert 'Ground beef tacos' in body and 'Swedish-style' in body and p.locator('.week-decided-button').count() == 1, body

    # nothing chosen at all, on a Saturday: an empty week, and the offer to add recipes
    e = page(SAT); sw.to_recipes(e, 'No, I’ll pick my own'); click(e, 'No recipes yet'); click(e, 'Next'); click(e, 'Finish', 1000); assert e.locator('.setup-recipes-dialog').count() == 1 and meals(e) == [] and plan(e)['ownMealsV1']; click(e, 'Later'); shot(e, 'own-empty')
    s = e; settings(s)
    s.locator('.plan-meals-setting input').click(); s.wait_for_timeout(300); assert 'Add some recipes first' in s.locator('[aria-modal=true]').last.inner_text()
    # recipes but no meals picked: no 'your week' note, the tip shows how
    e = page(SAT); sw.to_recipes(e, 'No, I’ll pick my own'); bring([recipe(LONG), recipe('Plain dish'), recipe('Lemon cookies', 'Desserts'), recipe('Green salad'), recipe('Try me', 'To try')])(e); click(e, 'Next'); assert 'to your own' in e.locator('.onboarding-copy').inner_text(); click(e, 'Next')
    e.locator('.setup-first-week .plan-span-name').first.click(); e.wait_for_timeout(250); names = [x.split('\n')[0] for x in e.locator('.setup-meal-picker .plan-ahead-choice').all_inner_texts()]; assert names == [LONG, 'Plain dish', 'Try me'], names; shot(e, 'own-long'); e.get_by_label('Cancel', exact=True).click()
    click(e, 'Finish', 1200); cats = {m['name']: m['cat'] for m in meals(e)}; assert cats[LONG] == cats['Plain dish'] == cats['Try me'] == 'Dinners' and cats['Green salad'] == 'Sides' and cats['Lemon cookies'] == '', cats; assert e.locator('#setupBanner').count() == 0 and e.locator('[data-page-tip=meals-pick-tip]').count() == 1

    # --- split: one group per night, recipes shared evenly, no kind piled into one group
    many = [recipe('%s dish %d' % (k, n), t) for k, t, c in [('Pasta', 'Pastas', 30), ('Chicken', 'Chicken', 25), ('Taco', 'Tacos', 20), ('Mystery', '', 15)] for n in range(c)] + [recipe('Vanilla cake %d' % n, 'Desserts') for n in range(4)]
    q = page(); sw.to_kinds(q, ['Monday', 'Tuesday', 'Thursday', 'Friday'], 'Split them up for me', bring(many)); assert step(q) == 'Step 3 of 3' and title(q) == 'Your week is ready', title(q); shot(q, 'split-3'); click(q, 'Finish', 1500)
    c = Counter(m['cat'] for m in meals(q)); assert sorted(c[g] for g in ['Group 1', 'Group 2', 'Group 3', 'Group 4']) == [22, 22, 23, 23] and c['Desserts'] == 4 and len(meals(q)) == 94, c
    for kind, n in (('Pasta', 30), ('Chicken', 25), ('Taco', 20), ('Mystery', 15)): share = Counter(m['cat'] for m in meals(q) if m['name'].startswith(kind)); assert max(share.values()) - min(share.values()) <= 1 and sum(share.values()) == n, (kind, share)
    w = plan(q)['weekdayCategories']; assert [w.get(d, [''])[0] for d in ('Monday', 'Tuesday', 'Thursday', 'Friday')] == ['Group 1', 'Group 2', 'Group 3', 'Group 4'] and 'Dinners' not in store(q, 'mealRotationDataV1')['cats'], w; q.reload(); q.wait_for_timeout(1200); assert len(meals(q)) == 94; shot(q, 'split-done')
    # no recipes: a mix of starters in every group; the words follow the number of nights
    q = page(); sw.to_recipes(q); click(q, 'No recipes yet'); sw.pick_nights(q, ['Tuesday'], 'Split them up for me'); say = lambda: q.locator('.setup-quiet').inner_text(); assert say() == '1 night, so 1 group: Group 1 on Tuesday. You can rename it any time.' and step(q) == 'Step 2 of 3' and q.locator('.setup-other-nights').count() == 2; shot(q, 'split-1')
    click(q, 'Friday'); assert say().startswith('2 nights, so 2 groups: Group 1 on Tuesday and Group 2 on Friday.'); click(q, 'Every night'); assert say().startswith('7 nights, so 7 groups: Group 1 on Monday, Group 2 on Tuesday and so on.')
    click(q, 'Next'); heads = q.locator('.setup-starters .group-ideas-kind').all_inner_texts(); assert len(heads) == 7 and heads[0] == 'GROUP 1 · MON' and q.locator('.setup-starters input:checked').count() == 21, heads; click(q, 'Finish', 1200); assert Counter(m['cat'] for m in meals(q)) == Counter({'Group %d' % i: 3 for i in range(1, 8)}) and len({m['name'] for m in meals(q)}) == 21
    shot(q, 'split-7'); assert q.locator('.plan-card-group').count() == 7, q.locator('#list').inner_text()
    q.locator('#setupBanner .onboarding-dismiss').click(); q.reload(); q.wait_for_timeout(1200); assert q.locator('.week-decided-button').count() == 1

    # --- sort: mood groups take matching recipes, the rest stay as before
    mix = [recipe('Quick beans', 'easy'), recipe('Fast eggs', '', 20), recipe('Long roast', '', 180), recipe('Family pot roast', 'Family'), recipe('Wild idea', 'To try'), recipe('Beef taco night', 'Mexican', 15), recipe('Best ever noodles', 'Favourites'), recipe('Cosy bake', 'comfort food')]
    m = page(); sw.to_kinds(m, ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'], bring=bring(mix)); assert step(m) == 'Step 3 of 5' and title(m) == 'What kinds of groups?'; heads = [h.upper() for h in m.locator('.onboarding-themes .group-ideas-kind').all_inner_texts()]; assert heads == ['FROM YOUR RECIPES', 'BY MOOD', 'BY KIND OF MEAL'], heads; shot(m, 'sort-3')
    shown = m.locator('.onboarding-themes label span:first-of-type').all_inner_texts(); assert shown.count('Easy') + shown.count('easy') == 1 and 'Fun' in shown, shown
    for box in m.locator('.onboarding-themes input:checked').all(): box.uncheck()
    tick(m, 'New meals', 'Tacos', 'easy'); click(m, 'Next'); assert step(m) == 'Step 4 of 5'; click(m, 'Next'); assert step(m) == 'Step 5 of 5'; shot(m, 'sort-5'); click(m, 'Finish', 1300)
    cat = {x['name']: (x['cat'], x['rotation']) for x in meals(m)}; assert cat['Quick beans'][0] == 'easy' and cat['Wild idea'] == ('New meals', True) and cat['Beef taco night'][0] == 'Tacos', cat
    m = page(); sw.to_kinds(m, bring=bring([recipe('Fast eggs', '', 20), recipe('Long roast', '', 180), recipe('Thirty', 'x', 30)])); tick(m, 'Easy', 'Comfort food', 'Favorites'); click(m, 'Next'); click(m, 'Next'); assert 'No starter recipes for this one' in m.locator('.setup-starters').inner_text() and m.locator('.setup-starters', has_text='shepherd').count(); click(m, 'Finish', 1300)
    cat = {x['name']: x['cat'] for x in meals(m)}; assert cat['Fast eggs'] == cat['Thirty'] == 'Easy' and cat['Long roast'] in ('', 'Dinners') and cat['Meatloaf with mashed potatoes'] == 'Comfort food', cat

    # --- changing the answers on the way back; Back goes one step at a time
    x = page(); sw.to_kinds(x, ['Monday', 'Friday']); tick(x, 'Tacos', 'Easy'); click(x, 'Next'); assert step(x) == 'Step 4 of 5'
    for want in ['Step 3 of 5', 'Step 2 of 5', 'Step 1 of 5', '']: x.go_back(); x.wait_for_timeout(200); assert step(x) == want
    assert title(x).startswith('Do you want us') and x.get_by_role('radio', name='Yes, plan').get_attribute('aria-checked') == 'true'; x.get_by_role('radio', name='No, I').click(); click(x, 'Next'); assert step(x) == 'Step 1 of 3'; click(x, 'No recipes yet'); tick(x, 'Baked ziti'); click(x, 'Next'); choose(x, 0, 'Baked ziti'); click(x, 'Back'); click(x, 'Back'); click(x, 'Back')
    x.get_by_role('radio', name='Yes, plan').click(); click(x, 'Next'); click(x, 'No recipes yet'); assert step(x) == 'Step 2 of 5' and x.locator('.onboarding-cook-days [aria-pressed=true]').count() == 2; x.get_by_role('radio', name='Split').click(); x.wait_for_timeout(150); click(x, 'Next'); assert step(x) == 'Step 3 of 3'; click(x, 'Finish', 1200)
    assert {y['cat'] for y in meals(x)} == {'Group 1', 'Group 2'} and not plan(x).get('ownMealsV1') and not plan(x).get('occasionalMeals') and plan(x)['leftoverDaysV1'] and not {'Tacos', 'Easy', 'Dinners'} & set(store(x, 'mealRotationDataV1')['cats']), store(x, 'mealRotationDataV1')['cats']

    # --- a setup left half done in v1000 or before opens where it was
    key = ('' if file == 'index.html' else 'mealRotationTestSandboxV1:') + 'mealRotationSetupDraftV1'
    old = {'nights': ['Tuesday', 'Friday'], 'themes': ['Tacos'], 'own': [], 'picks': [], 'autoSeen': [], 'tags': [], 'withDinners': [], 'starters': [], 'benched': [], 'touched': True, 'combined': [], 'leftovers': True, 'closed': [], 'imported': [], 'singles': []}
    for at, want in (('themes', 'Step 3 of 5'), ('nights', '')):
        o = page(); o.evaluate("([k,v])=>localStorage.setItem(k,JSON.stringify(v))", [key, {**old, 'step': at}]); o.reload(); o.locator('#onboardingTitle').wait_for(); o.wait_for_timeout(400); assert step(o) == want, (at, step(o))
        if at == 'nights': assert title(o).startswith('Do you want us'); o.get_by_role('radio', name='Yes, plan').click(); click(o, 'Next'); click(o, 'No recipes yet'); o.get_by_role('radio', name='Sort').click(); o.wait_for_timeout(150); assert o.locator('.onboarding-cook-days [aria-pressed=true]').count() == 2; click(o, 'Next')
        assert o.locator('.onboarding-themes input:checked').count() == 1; click(o, 'Next'); click(o, 'Next'); click(o, 'Finish', 1200); assert 'Tacos' in {y['cat'] for y in meals(o)}
    for w in (320, 412):
        y = page(SAT, w); click(y, 'Get started'); shot(y, 'ask-%d' % w); y.get_by_role('radio', name='No, I').click(); click(y, 'Next'); click(y, 'No recipes yet'); tick(y, 'Swedish-style meatballs with egg noodles'); click(y, 'Next'); choose(y, 0, 'Swedish-style meatballs with egg noodles'); shot(y, 'own-%d' % w)
    assert not errors, errors
    print('PASS', file)


with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
    for f in FILES: run(b, f)
    b.close()
