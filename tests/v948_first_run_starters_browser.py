"""v948 (O28): first-run setup shows "k of 5", every import method plus "No recipes yet", and ends with starter recipes so
the week is filled. Both app files at 360px: defaults, untick, select all/none, phone Back on each step, a recipe pasted in,
a typed group, nothing ticked, starter content survives saving, Undo/Redo, reload, groceries, no setup steps left in Back.
Run: python3 -m http.server 8765, then python3 tests/v948_first_run_starters_browser.py [index.html|meal-rotation-test.html]"""
import json, os, re, sys
from playwright.sync_api import sync_playwright
BASE = os.environ.get('BASE', 'http://localhost:8765')
SHOTS = os.environ.get('SHOTS')
FILES = sys.argv[1:] or ['index.html', 'meal-rotation-test.html']

def no_offer(page):
    """v963: 'Your week is ready' (the tutorial offer) opens once after setup; these tests answer Not now."""
    page.add_init_script("new MutationObserver(()=>document.querySelector('.tour-offer-dialog .onboarding-link')?.click()).observe(document,{childList:true,subtree:true})"); return page


def plain(text):
    """The app saves 1 1/2 as 1½."""
    for glyph, digits in {'½': '1/2', '¼': '1/4', '¾': '3/4', '⅓': '1/3'}.items(): text = re.sub(r'(\d)?' + glyph, lambda m: (m[1] + ' ' if m[1] else '') + digits, text)
    return text

def run(b, file):
    errors = []
    real = file == 'index.html'
    def page():
        p = no_offer(b.new_context(viewport={'width': 360, 'height': 760}, device_scale_factor=2).new_page())
        p.on('pageerror', lambda e: errors.append(str(e)))
        p.goto(BASE + '/' + file); p.get_by_role('button', name='Get started').wait_for(); p.wait_for_timeout(500); return p
    def shot(p, name):
        if SHOTS: p.screenshot(path='%s/%s-%s.png' % (SHOTS, file.split('.')[0], name))
    def store(p, key):
        return p.evaluate("k=>{for(let i=0;i<localStorage.length;i++){const n=localStorage.key(i);if(n.endsWith(k))return JSON.parse(localStorage.getItem(n))}return null}", key)
    title = lambda p: p.locator('#onboardingTitle').inner_text()
    step = lambda p: p.locator('#onboardingStep').inner_text() if p.locator('#onboardingStep').count() else ''
    def click(p, name):
        p.get_by_role('button', name=name, exact=True).click(); p.wait_for_timeout(250)
        if name == 'Get started' and not p.locator('.onboarding-cook-days [aria-pressed=true]').count(): p.get_by_role('button', name='Every night').click(); p.wait_for_timeout(150)  # v982: nights start empty
    def fits(p): assert p.evaluate("document.documentElement.scrollWidth<=innerWidth"), 'sideways scroll on ' + title(p)
    def tick(p, *names):
        for n in names: p.locator('.onboarding-themes label').filter(has=p.get_by_text(n, exact=True)).locator('input').check()
    def core(p):
        d = store(p, 'mealRotationDataV1'); d['meals'] = [m for m in d['meals'] if not m.get('leftoversCard')]; return d  # the app's own Leftovers card appears on the next start

    # defaults: seven nights, four groups, no recipes -> a filled week
    p = page(); assert step(p) == ''
    click(p, 'Get started'); assert step(p) == 'Step 1 of 5'; shot(p, '1'); fits(p)
    click(p, 'Next'); assert step(p) == 'Step 2 of 5'; shot(p, '2'); fits(p)
    # v952: the method is picked once; its window has no choices, and Recipe file goes straight to the file picker
    row = lambda pg, label: pg.locator('.setup-import-row', has_text=label)
    assert [t.split('\n')[0] for t in p.locator('.setup-import-row').all_inner_texts()] == ['Website link', 'Photo', 'Paste text', 'Recipe file', 'Trello board']
    for label, button in [('Website link', 'Add recipe'), ('Photo', 'Add recipe'), ('Paste text', 'Add recipe'), ('Trello board', 'Read board')]:
        row(p, label).click(); p.wait_for_timeout(300); d = p.locator('[aria-modal=true]')
        assert d.locator('input[type=radio]').count() == 0 and d.locator('.recipe-import-heading').inner_text().strip() == label and d.get_by_role('button', name=button).count() == 1
        shot(p, '2-' + label.split()[0].lower()); fits(p)
        p.go_back(); p.wait_for_timeout(250); assert p.locator('[aria-modal=true]').count() == 0 and step(p) == 'Step 2 of 5', 'Back closes only the pop-up'
    def pick(pg, name, data, mime='application/json'):
        with pg.expect_file_chooser() as fc: row(pg, 'Recipe file').click()
        assert pg.locator('[aria-modal=true]').count() == 0
        fc.value.set_files({'name': name, 'mimeType': mime, 'buffer': data}); pg.wait_for_timeout(900)
    for bad in [b'{not json', b'[]']:
        pick(p, 'bad.json', bad); assert p.locator('#onboardingStatus').inner_text().strip() and step(p) == 'Step 2 of 5' and row(p, 'Website link').is_enabled(), 'a bad file says so and changes nothing'
        assert p.get_by_role('button', name='No recipes yet').is_enabled()
    shot(p, '2-bad-file')
    click(p, 'No recipes yet'); assert step(p) == 'Step 3 of 5'; shot(p, '3')
    tick(p, 'Tacos', 'Pasta', 'Pizza', 'Leftovers'); click(p, 'Next'); assert step(p) == 'Step 4 of 5'; shot(p, '4')
    click(p, 'Next'); assert step(p) == 'Step 5 of 5' and title(p) == 'Start with a few recipes'; shot(p, '5'); fits(p)
    heads = p.locator('.setup-starters .group-ideas-kind').all_inner_texts(); assert len(heads) == 5 and any(h.upper().startswith('PIZZA · FRI') for h in heads), heads
    boxes = p.locator('.setup-starters input'); assert boxes.count() == 19 and p.locator('.setup-starters input:checked').count() == 19
    # phone Back: one step at a time, choices kept, then forward again
    p.locator('.setup-starters label', has_text='Pepperoni pizza').locator('input').uncheck()
    for want in ['Step 4 of 5', 'Step 3 of 5', 'Step 2 of 5', 'Step 1 of 5', '']:
        p.go_back(); p.wait_for_timeout(200); assert step(p) == want, (want, step(p))
    click(p, 'Get started'); click(p, 'Next'); click(p, 'No recipes yet'); assert p.locator('.onboarding-themes input:checked').count() == 4
    click(p, 'Next'); click(p, 'Next'); assert not p.locator('.setup-starters label', has_text='Pepperoni pizza').locator('input').is_checked()
    # the on-screen Back does the same
    click(p, 'Back'); assert step(p) == 'Step 4 of 5'; click(p, 'Next')
    # select none / all
    click(p, 'Deselect all recipes'); assert p.locator('.setup-starters input:checked').count() == 0 and p.get_by_role('button', name='Deselect all recipes').is_disabled()
    click(p, 'Select all recipes'); assert p.locator('.setup-starters input:checked').count() == 19
    p.get_by_role('button', name='Finish', exact=True).dblclick(); p.wait_for_timeout(1200); shot(p, '6-week')
    d = core(p); assert len(d['meals']) == 19 and len({m['id'] for m in d['meals']}) == 19, 'a double tap adds them once'
    assert all(m['rotation'] is True and m['cat'] in d['cats'] for m in d['meals'])
    assert p.locator('.setup-recipes-dialog').count() == 0 and 'Here’s your week' in p.locator('#setupBanner').inner_text()
    # content survives saving exactly
    want = json.loads(p.evaluate("async f=>{const t=await (await fetch(f==='index.html'?'onboarding.js':f)).text(),a=t.indexOf('const SETUP_STARTERS='),e=t.indexOf('};\\n',a);return JSON.stringify(new Function(t.slice(a,e+2)+';return SETUP_STARTERS')())}", file))
    assert len(want) == 20 and sum(map(len, want.values())) == 64
    rows = {r[0]: r for g in want.values() for r in g}
    for m in d['meals']:
        r = rows[m['name']]
        assert [plain(x) for x in m['ingredients']] == [x for x in r[4].split('|') if x], (m['name'], m['ingredients'])
        assert [plain(s['text']) for s in m['instructions'] if s['type'] == 'step'] == r[5].split('|'), m['instructions']
        assert str(m['servings']) == str(r[1]) and m['prep'] == r[2] and m['cook'] == r[3], m
    # Undo takes everything back at once, Redo returns it
    undo = p.locator('button[aria-label^=Undo]').first; undo.click(); p.wait_for_timeout(700); assert len(core(p)['meals']) == 0, 'Undo'
    p.locator('button[aria-label^=Redo]').first.click(); p.wait_for_timeout(700); assert len(core(p)['meals']) == 19, 'Redo'
    p.reload(); p.wait_for_timeout(1500); assert len(core(p)['meals']) == 19 and p.locator('#onboardingWelcome').count() == 0
    assert 'could not be found' not in p.locator('body').inner_text()
    click(p, 'See shopping list'); p.wait_for_timeout(600); g = p.locator('body').inner_text(); shot(p, '7-groceries')
    assert 'Pantry staples' in g and 'olive oil' not in g and ' lb ' in g, g[:600]

    # after finishing, no setup step is left under Back
    q = page(); click(q, 'Get started'); click(q, 'Next'); click(q, 'No recipes yet'); click(q, 'Next'); click(q, 'Next')
    assert q.locator('.setup-starters .group-ideas-kind').count() == 1 and q.locator('.setup-starters input:checked').count() == 7, 'seven plain nights get seven dinners'
    click(q, 'Finish'); q.wait_for_timeout(900); assert not q.evaluate("window.history.state?.mealRotationSetup"), 'history'
    assert len(core(q)['meals']) == 7
    names = [m['name'] for m in core(q)['meals']]; text = q.locator('#list').inner_text(); assert sum(n in text for n in names) == 7, text

    # nothing ticked: the old 'Add your recipes' pop-up still offers the next step
    r = page(); click(r, 'Get started'); click(r, 'Next'); click(r, 'No recipes yet'); click(r, 'Next'); click(r, 'Next'); click(r, 'Deselect all recipes'); click(r, 'Finish'); r.wait_for_timeout(900)
    assert r.locator('.setup-recipes-dialog').count() == 1 and len(core(r)['meals']) == 0
    r.locator('.setup-recipes-dialog').get_by_role('button', name='Import recipes').click(); r.wait_for_timeout(400); assert r.locator('[aria-modal=true] input[name=recipeImportMethod]').count() == 5, 'outside setup the window keeps its choices'
    r.go_back(); r.wait_for_timeout(400); assert 'Add recipes to fill your week.' in r.locator('#setupBanner').inner_text()

    # a pasted recipe, removed and added again; typed groups, one with matching starters and one without; long names
    s = page(); click(s, 'Get started'); click(s, 'Saturday'); click(s, 'Next')
    def paste(name):
        click(s, 'Paste text'); s.get_by_label('Recipe text').fill('Title: ' + name + '\nIngredients\n1 lb chicken\n1 cup rice\nInstructions\nCook the chicken.\nServe with rice.'); click(s, 'Add recipe'); s.wait_for_timeout(600)
    long = 'Grandma Elisabeth’s slow-simmered Sunday chicken and wild rice with extra gravy'
    paste(long); assert '1 recipe ready' in s.locator('#onboardingWelcome').inner_text() and s.locator('.setup-added-row').count() == 1; shot(s, '8-added'); fits(s)
    click(s, 'Remove ' + long); assert s.locator('.setup-added-row').count() == 0 and s.get_by_role('button', name='No recipes yet').count() == 1
    paste(long); paste('Honey garlic chicken'); click(s, 'Next')
    for own in ['Chicken', 'Grandma’s favorites for the coldest winter weekends']:
        s.get_by_label('Add your own regular night').fill(own); s.get_by_label('Add this night').click(); s.wait_for_timeout(200)
    click(s, 'Next')
    # Add a group… from a day card, then phone Back returns to the schedule
    s.locator('.setup-day-card').nth(1).click(); s.wait_for_timeout(200); s.locator('[aria-modal=true] .setup-pick', has_text='Add a group').click(); s.wait_for_timeout(400); assert step(s) == 'Step 3 of 5'
    s.go_back(); s.wait_for_timeout(250); assert step(s) == 'Step 4 of 5', step(s)
    click(s, 'Next'); assert step(s) == 'Step 5 of 5'; shot(s, '9-own'); fits(s)
    t = s.locator('.setup-starters').inner_text(); assert 'No starter recipes for this one' in t and 'Honey garlic chicken' not in t, t
    click(s, 'Finish'); s.wait_for_timeout(1200); d = core(s); mine = next(m for m in d['meals'] if m['name'] == long)
    assert mine['cat'] in d['cats'] and mine['rotation'] is True, mine
    assert sum(m['name'] == 'Honey garlic chicken' for m in d['meals']) == 1 and any(m['cat'] == 'Chicken' for m in d['meals'])

    # v949: the app closed and opened again (a new tab, so no Back history) carries on at the same step with every choice
    v = page(); click(v, 'Get started'); click(v, 'Sunday'); click(v, 'Next')
    def reopen(pg):
        n = no_offer(pg.context.new_page()); n.on('pageerror', lambda e: errors.append(str(e))); pg.close()
        n.goto(BASE + '/' + file); n.locator('#onboardingStep').wait_for(); n.wait_for_timeout(500); return n
    v = reopen(v); assert step(v) == 'Step 2 of 5'
    click(v, 'Paste text'); v.get_by_label('Recipe text').fill('Title: Kept dish\nIngredients\n1 lb beef\nInstructions\nCook it.'); click(v, 'Add recipe'); v.wait_for_timeout(600)
    v = reopen(v); assert step(v) == 'Step 2 of 5' and v.locator('.setup-added-row').inner_text().strip() == 'Kept dish'
    click(v, 'Next'); tick(v, 'Tacos', 'Soup'); v = reopen(v); assert step(v) == 'Step 3 of 5' and v.locator('.onboarding-themes input:checked').count() == 2
    click(v, 'Next'); days = v.locator('.setup-day-card').evaluate_all("e=>e.map(x=>x.getAttribute('aria-label'))"); assert 'Sunday: No dinner' in days
    v = reopen(v); assert step(v) == 'Step 4 of 5' and v.locator('.setup-day-card').evaluate_all("e=>e.map(x=>x.getAttribute('aria-label'))") == days
    click(v, 'Next'); v.locator('.setup-starters label', has_text='Ground beef tacos').locator('input').uncheck()
    v.go_back(); v.wait_for_timeout(250); assert step(v) == 'Step 4 of 5', 'phone Back after reopening goes to the step before'
    click(v, 'Next'); v = reopen(v); assert step(v) == 'Step 5 of 5' and not v.locator('.setup-starters label', has_text='Ground beef tacos').locator('input').is_checked()
    click(v, 'Back'); assert step(v) == 'Step 4 of 5'; click(v, 'Next'); click(v, 'Finish'); v.wait_for_timeout(1000)
    got = [m['name'] for m in core(v)['meals']]; assert got.count('Kept dish') == 1 and 'Ground beef tacos' not in got and 'Turkey and bean chili' in got, got
    assert store(v, 'mealRotationSetupDraftV1') is None and not v.evaluate("window.history.state?.mealRotationSetup")
    v.reload(); v.wait_for_timeout(1200); assert v.locator('#onboardingWelcome').count() == 0
    # a damaged draft starts setup from the beginning; going back to the welcome page forgets it
    w = page(); click(w, 'Get started'); w.evaluate("()=>{let k='';for(let i=0;i<localStorage.length;i++)if(localStorage.key(i).endsWith('mealRotationSetupDraftV1'))k=localStorage.key(i);localStorage.setItem(k,'{\"step\":\"themes\",\"nights\":5}')}")
    w.reload(); w.get_by_role('button', name='Get started').wait_for(); click(w, 'Get started'); assert w.locator('.example-night-chip[aria-pressed=true]').count() == 8
    click(w, 'Back'); assert store(w, 'mealRotationSetupDraftV1') is None

    # v953 (her phone, 430 recipes and two nights): one main-meal group per night, sides and shopping words unticked, nothing lost
    z = page(); click(z, 'Get started')
    counts = {'Veggies': 28, 'Dairy': 27, 'Slow cooker': 20, 'Potato': 19, 'Rice': 16, 'Weekend': 16, 'Soup': 15, 'Pasta': 14, 'Dinner': 11, 'Company': 10, 'Tacos': 10, 'Household': 9, 'Chicken': 8, 'Casserole': 7}
    many = [{'@type': 'Recipe', 'name': 'Dish %s %d' % (chr(65 + g), n), 'keywords': tag, 'recipeIngredient': ['1 cup thing'], 'recipeInstructions': ['Cook.']} for g, (tag, c) in enumerate(counts.items()) for n in range(c)]
    ticked = lambda pg: pg.locator('.onboarding-themes label:has(input:checked) span:first-of-type').all_inner_texts()
    labels = lambda pg: pg.locator('.setup-day-card').evaluate_all("e=>e.map(x=>x.getAttribute('aria-label')).filter(x=>!x.endsWith('No dinner')&&!x.endsWith(': Leftovers'))")
    click(z, 'Next'); pick(z, 'big.json', json.dumps(many).encode()); click(z, 'Next')
    assert ticked(z) == ['Slow cooker', 'Soup', 'Pasta', 'Tacos', 'Chicken', 'Casserole'], ticked(z)
    assert 'Dinner' not in z.locator('.onboarding-themes label span:first-of-type').all_inner_texts()
    click(z, 'Next'); assert len(labels(z)) == 7 and all(' · ' not in l for l in labels(z))
    for _ in range(3): click(z, 'Back')
    for day in ['Monday', 'Wednesday', 'Thursday', 'Friday', 'Sunday']: click(z, day)
    click(z, 'Next'); click(z, 'Next'); assert ticked(z) == ['Slow cooker', 'Soup'], 'fewer nights, fewer ticks: ' + str(ticked(z)); shot(z, '11-two-nights')
    click(z, 'Next'); assert labels(z) == ['Tuesday: Soup', 'Saturday: Slow cooker'] and z.locator('.setup-loose').count() == 0, labels(z)
    click(z, 'Back'); tick(z, 'Pasta', 'Tacos', 'Veggies'); click(z, 'Next')
    assert labels(z) == ['Tuesday: Soup', 'Saturday: Slow cooker'] and z.locator('.setup-loose .setup-loose-name').all_inner_texts() == ['Veggies', 'Pasta', 'Tacos'], labels(z); shot(z, '12-extras'); fits(z)
    # her own ticks survive a change of nights, and a waiting group takes the new night
    for _ in range(3): click(z, 'Back')
    click(z, 'Thursday'); click(z, 'Next'); click(z, 'Next'); assert len(ticked(z)) == 5; click(z, 'Next')
    assert 'Thursday: Pasta' in labels(z), labels(z)
    # she can still put two on one night
    z.locator('.setup-loose .setup-loose-name', has_text='Tacos').click(); z.wait_for_timeout(200); z.locator('[aria-modal=true] .setup-pick', has_text='Thursday').click(); z.wait_for_timeout(250)
    assert any(' · ' in l and 'Tacos' in l for l in labels(z)), labels(z)
    # a group taken off its night stays off
    z.locator('.setup-day-card[aria-label^="Saturday:"]').click(); z.wait_for_timeout(200); z.locator('[aria-modal=true] .setup-pick', has_text='Slow cooker').click(); z.locator('.setup-pick-done').click(); z.wait_for_timeout(250)
    z = reopen(z); click(z, 'Back'); click(z, 'Next'); assert 'Slow cooker' in z.locator('.setup-loose .setup-loose-name').all_inner_texts(), labels(z)
    click(z, 'Next'); click(z, 'Finish'); z.wait_for_timeout(1500); d = core(z); by = {}
    for m in d['meals']: by[m['cat']] = by.get(m['cat'], 0) + 1
    mine = [m for m in d['meals'] if m['name'].startswith('Dish ')]
    assert len(mine) == len(many) and all(m['labels'] and m['cat'] for m in mine), by
    assert by['Slow cooker'] == 20 and by['Veggies'] == 28 and by['Sides'] == 19 and by['Dinners'] >= 27 + 16 + 16 + 11 + 10 + 9 + 8 + 7, by

    # enough imported recipes for every night: nothing to offer, and only the imports are saved
    u = page(); click(u, 'Get started'); click(u, 'Next')
    items = [{'@type': 'Recipe', 'name': 'Stew number %d' % n, 'keywords': 'Main', 'recipeIngredient': ['1 lb beef'], 'recipeInstructions': ['Cook the beef.']} for n in range(8)]
    pick(u, 'mine.json', json.dumps(items).encode()); assert '8 recipes ready' in u.locator('#onboardingWelcome').inner_text()
    click(u, 'Next'); u.locator('.onboarding-themes input:checked').evaluate_all("els=>els.forEach(e=>e.click())"); click(u, 'Next'); click(u, 'Next')
    assert title(u) == 'Your week is ready' and u.locator('.setup-starters').count() == 0, title(u); shot(u, '10-ready')
    click(u, 'Finish'); u.wait_for_timeout(1000); assert len(core(u)['meals']) == 8
    assert not errors, errors
    print('PASS', file)

with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
    for f in FILES: run(b, f)
    b.close()
