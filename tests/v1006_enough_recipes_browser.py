"""v1006 (O38, her note 2026-12-25 9:36 PM): after importing plenty of recipes, setup leaves out the starter recipes. Both app files at 360px:
pick-my-own and 120 recipes (saved in the half-done setup, in the first week's list, and in the app after Finish), the 6 / 7 cutoff, desserts not counting,
starters ticked before the import, Back and the phone's Back, a setup left on the starter step by v1003, split, sort with every night covered,
sort with one empty group, and a file with no tags at all.
Run: python3 -m http.server 8765, then python3 tests/v1006_enough_recipes_browser.py [index.html|meal-rotation-test.html]"""
import json, os, sys
from collections import Counter
from playwright.sync_api import sync_playwright
import setup_walk as sw
BASE = os.environ.get('BASE', 'http://localhost:8765'); SHOTS = os.environ.get('SHOTS')
FILES = sys.argv[1:] or ['index.html', 'meal-rotation-test.html']
OWN = 'No, I’ll pick my own'


def recipe(name, tags=''):
    return {'@type': 'Recipe', 'name': name, 'keywords': tags, 'recipeIngredient': ['1 cup thing ' + name, '2 tbsp oil'], 'recipeInstructions': ['Cook it well. ' * 40]}


def run(b, file):
    errors = []; tag = file.split('.')[0]; key = ('' if file == 'index.html' else 'mealRotationTestSandboxV1:') + 'mealRotationSetupDraftV1'
    def page():
        p = sw.keep_all(b.new_context(viewport={'width': 360, 'height': 760}, device_scale_factor=2)).new_page(); p.on('pageerror', lambda e: errors.append(str(e)))
        p.context.add_init_script("new MutationObserver(()=>document.querySelector('.tour-offer-dialog .onboarding-link')?.click()).observe(document,{childList:true,subtree:true})")
        p.goto(BASE + '/' + file); p.get_by_role('button', name='Get started').wait_for(); p.wait_for_timeout(400); return p
    click = sw.tap; step = lambda p: p.locator('#onboardingStep').inner_text() if p.locator('#onboardingStep').count() else ''; title = lambda p: p.locator('#onboardingTitle').inner_text()
    bars = lambda p: (p.locator('.onboarding-progress span').count(), p.locator('.onboarding-progress .is-done').count())
    def shot(p, n):
        if SHOTS: p.screenshot(path='%s/%s-e%s.png' % (SHOTS, tag, n))
    def meals(p): return [m for m in p.evaluate("()=>{for(let i=0;i<localStorage.length;i++){const n=localStorage.key(i);if(n.endsWith('mealRotationDataV1'))return JSON.parse(localStorage.getItem(n))}}")['meals'] if not m.get('leftoversCard')]
    draft = lambda p: p.evaluate("k=>JSON.parse(localStorage.getItem(k)||'null')", key)
    def bring(rows):
        def go(p):
            with p.expect_file_chooser() as fc: p.locator('.setup-import-row', has_text='Recipe file').click()
            fc.value.set_files({'name': 'r.json', 'mimeType': 'application/json', 'buffer': json.dumps(rows).encode()}); p.wait_for_timeout(1000)
        return go
    days = lambda p: p.locator('.setup-first-week .plan-span-name')
    many = [recipe('%s dish %d' % (k, n), t) for k, t in [('Pasta', 'Pastas'), ('Chicken', 'Chicken'), ('Taco', 'Tacos'), ('Mystery', '')] for n in range(30)]

    # --- pick my own with 120 recipes: two steps, all of them kept, offered and saved
    p = page(); sw.to_recipes(p, OWN); assert step(p) == 'Step 1 of 3'; bring(many)(p); assert step(p) == 'Step 1 of 2' and bars(p) == (2, 1) and '120 recipes ready' in p.locator('.onboarding-copy').first.inner_text(), step(p); shot(p, 'own-1')
    assert len(draft(p)['imported']) == 120; click(p, 'Next'); assert step(p) == 'Step 2 of 2' and bars(p) == (2, 2) and title(p) == 'Pick your first week'; shot(p, 'own-2')
    p.reload(); p.locator('#onboardingTitle').wait_for(); p.wait_for_timeout(400); assert step(p) == 'Step 2 of 2' and len(draft(p)['imported']) == 120
    days(p).first.click(); p.wait_for_timeout(300); assert p.locator('.setup-meal-picker .plan-ahead-choice').count() == 120; shot(p, 'own-pick'); p.locator('.setup-meal-picker input').fill('mystery dish 7'); p.wait_for_timeout(200); p.locator('.setup-meal-picker .plan-ahead-choice').first.click(); p.wait_for_timeout(300); assert days(p).first.inner_text() == 'Mystery dish 7'
    click(p, 'Back'); assert step(p) == 'Step 1 of 2' and title(p) == 'Bring in your recipes'; click(p, 'Next'); p.go_back(); p.wait_for_timeout(300); assert title(p) == 'Bring in your recipes'; click(p, 'Next'); click(p, 'Finish', 1500)
    assert len(meals(p)) == 120 and {m['name'] for m in meals(p)} == {r['name'] for r in many} and {m['cat'] for m in meals(p)} == {'Dinners'} and 'Mystery dish 7' in p.locator('#list').inner_text(); p.reload(); p.wait_for_timeout(1200); assert len(meals(p)) == 120

    # --- the cutoff: seven dinners; desserts and the same name twice do not count
    six = [recipe('Plain dish %d' % n) for n in range(6)]
    c = page(); sw.to_recipes(c, OWN); bring(six + [recipe('Lemon cake %d' % n) for n in range(5)] + [recipe('Plain dish 1')])(c); assert step(c) == 'Step 1 of 3', step(c); click(c, 'Next'); assert title(c) == 'Choose some recipes'
    # a starter ticked here stays in reach when more recipes come in
    c.locator('.setup-starters label', has_text='Ground beef tacos').locator('input').check(); click(c, 'Back'); bring([recipe('Plain dish 9')])(c); assert step(c) == 'Step 1 of 3'; click(c, 'Next'); c.get_by_role('button', name='Deselect all recipes').click(); c.wait_for_timeout(200); assert step(c) == 'Step 2 of 3' and title(c) == 'Choose some recipes'
    click(c, 'Next'); assert step(c) == 'Step 2 of 2'; c.go_back(); c.wait_for_timeout(300); assert title(c) == 'Choose some recipes' and step(c) == 'Step 2 of 3'; click(c, 'Back'); assert step(c) == 'Step 1 of 2'

    # --- left on the starter step by v1003: opens on the first week, and Back works
    o = page(); sw.to_recipes(o, OWN); bring(many)(o); o.evaluate("k=>{const d=JSON.parse(localStorage.getItem(k));d.step='starters';localStorage.setItem(k,JSON.stringify(d))}", key); o.reload(); o.locator('#onboardingTitle').wait_for(); o.wait_for_timeout(400)
    assert title(o) == 'Pick your first week' and step(o) == 'Step 2 of 2'; click(o, 'Back'); assert title(o) == 'Bring in your recipes'

    # --- split: finishes on the nights page
    q = page(); sw.to_recipes(q); bring(many)(q); click(q, 'Next'); sw.pick_nights(q, ['Monday', 'Friday'], 'Split them up for me'); assert step(q) == 'Step 2 of 2' and bars(q) == (2, 2); shot(q, 'split'); q.get_by_role('button', name='Finish', exact=True).dblclick(); q.wait_for_timeout(1500); assert Counter(m['cat'] for m in meals(q)) == {'Group 1': 60, 'Group 2': 60}

    # --- sort: every night covered finishes on the schedule; a group with nothing in it still gets starters, and only that one
    s = page(); sw.to_kinds(s, ['Monday', 'Wednesday', 'Friday'], bring=bring(many)); assert step(s) == 'Step 3 of 4', step(s); click(s, 'Next'); assert step(s) == 'Step 4 of 4' and s.get_by_role('button', name='Finish', exact=True).count() == 1; shot(s, 'sort-4')
    click(s, 'Back'); s.locator('.onboarding-themes label', has_text='Pizza').locator('input').check()
    for box in s.locator('.onboarding-themes label', has_text='Pastas').locator('input').all(): box.uncheck()
    click(s, 'Next'); assert step(s) == 'Step 4 of 5'; click(s, 'Next'); heads = s.locator('.setup-starters .group-ideas-kind').all_inner_texts(); assert step(s) == 'Step 5 of 5' and len(heads) == 1 and heads[0].startswith('PIZZA'), heads; shot(s, 'sort-5')
    s.get_by_role('button', name='Deselect all recipes').click(); s.wait_for_timeout(150); s.get_by_role('button', name='Select all recipes', exact=True).click(); s.wait_for_timeout(150); assert s.locator('.setup-starters .group-ideas-kind').count() == 1; n = s.locator('.setup-starters input:checked').count(); click(s, 'Finish', 1500); assert len(meals(s)) == 120 + n and n and Counter(m['cat'] for m in meals(s))['Pizza'] == n

    # --- sort with no tags in the file: main dishes are Dinners, not Unassigned, and fill the nights
    t = page(); sw.to_kinds(t, ['Tuesday', 'Thursday'], bring=bring([recipe('Plain dish %d' % n) for n in range(20)])); click(t, 'Next'); assert step(t) == 'Step 4 of 4', step(t); click(t, 'Finish', 1500); assert {m['cat'] for m in meals(t)} == {'Dinners'} and len(meals(t)) == 20 and all(m['rotation'] for m in meals(t))

    # --- obvious sides, desserts: out of the first-week list, found by search; sure main dishes before the others; no 'Your recipe'
    mix = [recipe('Garlic bites'), recipe('Sautéed Zuchinni'), recipe('Mystery supper'), recipe('Enchaladas'), recipe('Steamed Brocolli'), recipe('Mac and cheese'), recipe('Lemon cookies'), recipe('Pot roast with vegetables'), recipe('Garden thing', 'Side dish'), recipe('Porcupine Meatballs'), recipe('Chicken Hearts'), recipe('Spaghetti'), {**recipe('Tray bake'), 'recipeIngredient': ['2 lb chicken thighs']}, {**recipe('Creamy pot'), 'recipeIngredient': ['1 cup chicken broth']}]
    w = page(); sw.to_recipes(w, OWN); bring(mix)(w); click(w, 'Next'); assert title(w) == 'Pick your first week'; days(w).first.click(); w.wait_for_timeout(300)
    pick = lambda: [x.strip() for x in w.locator('.setup-meal-picker .plan-ahead-choice').all_inner_texts()]; find = lambda text: (w.locator('.setup-meal-picker input').fill(text), w.wait_for_timeout(150), pick())[2]
    assert pick() == ['Enchaladas', 'Pot roast with vegetables', 'Porcupine Meatballs', 'Chicken Hearts', 'Spaghetti', 'Tray bake', 'Garlic bites', 'Mystery supper', 'Mac and cheese', 'Creamy pot'], pick(); shot(w, 'sides')
    assert find('zuch') == ['Sautéed Zuchinni\nSides'] and find('garden')[0].startswith('Garden thing') and find('cookies')[0].startswith('Lemon cookies'); shot(w, 'sides-search'); find('zuch'); w.locator('.setup-meal-picker .plan-ahead-choice').first.click(); w.wait_for_timeout(300); assert days(w).first.inner_text() == 'Sautéed Zuchinni'
    days(w).first.click(); w.wait_for_timeout(300); assert any(x.startswith('Sautéed Zuchinni') and 'Chosen' in x for x in pick()), pick(); w.go_back(); w.wait_for_timeout(300)
    days(w).nth(1).click(); w.wait_for_timeout(300); assert not any('Zuch' in x for x in pick()); w.go_back(); w.wait_for_timeout(300); click(w, 'Finish', 1500); assert 'Sautéed Zuchinni' in w.locator('#list').inner_text(); cats = {m['name']: m['cat'] for m in meals(w)}
    assert cats['Sautéed Zuchinni'] == cats['Steamed Brocolli'] == cats['Garden thing'] == 'Sides' and cats['Mac and cheese'] == cats['Mystery supper'] == 'Dinners', cats
    # a side that sits in Dinners (from an older import): the usual lists treat it the same way; pinned or cooked ones count as chosen
    r = w.evaluate("""()=>{const put=(n,x={})=>{const m={...meals.find(m=>m.name==='Spaghetti'),id:id++,name:n,linkGroup:'',importSourceId:'',upNextStar:false,ingredients:[{name:'water'}],labels:[],...x};delete m.lastCooked;Object.assign(m,x);meals.push(m)};put('Roasted Carrots');put('Garlic Rice',{upNextStar:true});put('Green Beans',{lastCooked:'2026-12-01'});put('Zesty Something');
      const names=pickerBrowseRecipes('Dinners').map(m=>m.name),sug=planMealSuggestions(activePlanId,shiftPlanDate(cookingLocalDate(new Date()),20)).map(m=>m.name);const keep=pickerBrowseRecipes('Dinners',[meals.find(m=>m.name==='Roasted Carrots')]).map(m=>m.name);return {names,sug,keep}}""") if file == 'index.html' else None
    if r:
        assert 'Roasted Carrots' not in r['names'] + r['sug'] and 'Roasted Carrots' in r['keep'] and r['names'][0] == 'Garlic Rice' and 'Green Beans' in r['names'], r
        for l in (r['names'], r['sug']): assert max(l.index(x) for x in ('Garlic Rice', 'Green Beans', 'Spaghetti', 'Enchaladas')) < min(l.index(x) for x in ('Mystery supper', 'Zesty Something')), l
    # split: each group starts with sure main dishes
    unsure = [recipe('Odd idea %d' % n) for n in range(6)]; v = page(); sw.to_recipes(v); bring(unsure + [recipe('Beef dish %d' % n) for n in range(6)])(v); click(v, 'Next'); sw.pick_nights(v, ['Monday', 'Friday'], 'Split them up for me'); click(v, 'Finish', 1500)
    for g in ('Group 1', 'Group 2'): got = [m['name'][:4] for m in meals(v) if m['cat'] == g]; assert got == ['Beef'] * 3 + ['Odd '] * 3, got

    # --- room on the device: photos are not kept, and a full device changes nothing and says so in plain words
    USED = "()=>{let n=0;for(let i=0;i<localStorage.length;i++){const k=localStorage.key(i);n+=k.length+localStorage.getItem(k).length}return n}"; FILL = "free=>{localStorage.removeItem('fill');const n=(%s)();localStorage.setItem('fill','x'.repeat(5242880-n-free-4))}" % USED
    f = page(); sw.to_recipes(f, OWN); bring([{**recipe(m['name'], m['keywords']), 'photo_data': 'QUJD' * 20000} for m in many[:80]])(f); assert len(draft(f)['imported']) == 80 and f.evaluate(USED) < 400000, f.evaluate(USED)
    click(f, 'Next'); days(f).first.click(); f.wait_for_timeout(250); f.locator('.setup-meal-picker .plan-ahead-choice').first.click(); f.wait_for_timeout(250); f.evaluate(FILL, 2000); click(f, 'Finish', 800); d = f.locator('[role=dialog],[role=alertdialog]').last; assert 'enough room' in d.inner_text() and '80 recipes' in d.inner_text(), d.inner_text(); shot(f, 'full')
    d.get_by_role('button').last.click(); f.wait_for_timeout(300); assert title(f) == 'Pick your first week' and days(f).first.inner_text() != 'Choose a meal' and len(draft(f)['imported']) == 80 and f.locator('#mealSaveWarning').count() == 0
    f.evaluate("()=>localStorage.removeItem('fill')"); click(f, 'Finish', 1500); assert len(meals(f)) == 80 and f.locator('#onboardingWelcome').count() == 0
    # a later change with no room: the banner
    f.evaluate(FILL, 0); f.evaluate("()=>mealPersistence.storage.setItem('mealRotationRoomTest','y'.repeat(500))"); note = f.locator('#mealSaveWarning'); assert note.inner_text().startswith('This device has no room left to save. Your latest changes aren’t saved yet. Everything you saved before is safe.'), note.inner_text(); f.evaluate('scrollTo(0,0)'); shot(f, 'banner')
    note.get_by_role('button', name='Try again').click(); f.wait_for_timeout(200); assert note.inner_text().startswith('Still not saved.'); f.evaluate("()=>localStorage.removeItem('fill')"); note.get_by_role('button', name='Try again').click(); f.wait_for_timeout(300); assert note.count() == 0
    # no room while importing: setup goes on, without a warning about real data
    n = page(); sw.to_recipes(n, OWN); n.evaluate(FILL, 3000); bring(many)(n); assert '120 recipes ready' in n.locator('.onboarding-copy').first.inner_text() and n.locator('#mealSaveWarning').count() == 0 and not draft(n)

    # --- the test app keeps 30 of a big import, with sides and groups of three or more; the regular app keeps all
    big = many + [recipe('Steamed carrots %d' % k) for k in range(9)] + [recipe('One off %d' % k, 'Tag %d' % k) for k in range(20)]
    z = page(); z.evaluate("()=>sessionStorage.setItem('mealRotationTestImportAll','')"); sw.to_recipes(z); bring(big)(z); say = z.locator('.onboarding-copy').first.inner_text(); kept = draft(z)['imported']; shot(z, 'cut')
    if file == 'index.html': assert len(kept) == 149 and say.startswith('149 recipes ready')
    else:
        tags = Counter((x.get('recipeCategory') or [''])[0] for x in kept); assert say.startswith('Test app: kept 30 of 149 recipes. Add more') and len(kept) == 30 and sum('carrots' in x['name'] for x in kept) == 4 and min(tags[t] for t in ('Pastas', 'Chicken', 'Tacos')) >= 4, (say, tags)
    assert not errors, errors
    print('PASS', file)


with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
    for f in FILES: run(b, f)
    b.close()
