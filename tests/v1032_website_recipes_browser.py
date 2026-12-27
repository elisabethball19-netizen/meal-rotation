"""S311 (her yes 2026-12-26): Ask AI can look for real recipes on websites instead of writing them.
Both app files, with stand-in web pages: the choice and what is sent for each new-recipe job, reading answers in several shapes, bad links left out, the list
(Open page, Import, x with Undo, Clear), import into the right group, cancel, phone Back, a dead and an unreadable page, pasting the text instead, already saved,
restrictions, written recipes unchanged. S331 (v1073): pages checked on paste (rating 4.5+, readable), Left out, Import all, imported rows, sites that refuse.   Run: python3 tests/v1032_website_recipes_browser.py [screenshot folder]"""
import json, sys, threading
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse
from playwright.sync_api import sync_playwright
ROOT = Path(__file__).resolve().parents[1]
SHOTS = Path(sys.argv[1]) if len(sys.argv) > 1 else None
src = (ROOT / 'tests/v1002_open_add_recipes_browser.py').read_text(); scope = {'__file__': __file__, 'json': json}
exec(src[src.index('import json'):src.index('def run(')], scope); Quiet = scope['Quiet']
LONG = 'Crispy Oven Baked Lemon Garlic Chicken Thighs with Roasted Potatoes and Green Beans'
A, B, C, D = ['https://cook.example.com/' + x for x in ('lemon-chicken/', 'gone/', 'closed/', 'soup/')]
ANSWER = f"""Here are some I found!

**Title:** {LONG}
**About:** Crisp skin and one pan, so it suits a weeknight. [1]
**Link:** [cook.example.com]({A}?utm_source=chatgpt.com)

2. Title: Gone Stew
About: A slow stew.
Link: <{B}>

Title: Closed Curry
About: A mild curry.
Link: {C}.

Title: Home Page Pie
Link: https://cook.example.com/

Title: No Link Tart
About: Nice.
"""
WRITTEN = 'Title: Plain Rice Bowl\nIngredients\n1 cup rice [1]\nInstructions\n1. Cook the rice.'

def run(b, base, name, sample):
    errors, asked = [], []
    c = b.new_context(viewport={'width': 360, 'height': 740}, device_scale_factor=2, is_mobile=True, has_touch=True, service_workers='block'); p = c.new_page(); p.set_default_timeout(6000); p.on('pageerror', lambda e: errors.append(str(e)))
    cors = {'access-control-allow-origin': '*'}
    def worker(route):
        url = parse_qs(urlparse(route.request.url).query)['url'][0]; asked.append(url)
        ok = url in (A, D) or '/more-' in url; low = 'low' in url; none = 'none' in url; steps = [] if 'nosteps' in url else ['Season the chicken.', 'Roast for 40 minutes.']; stars = {} if none else {'aggregateRating': {'@type': 'AggregateRating', 'ratingValue': '4.2' if low else '4.8', 'ratingCount': 1212}}
        page = json.dumps({'@type': 'Recipe', 'name': LONG if url == A else 'Tomato Soup' if url == D else 'Dish ' + url.strip('/').split('-')[-1], 'recipeIngredient': ['2 lb chicken thighs', '2 tbsp butter', '1 lb potatoes'], 'recipeInstructions': steps, **stars, 'prepTime': 'PT10M', 'cookTime': 'PT40M'})
        route.fulfill(status=200 if ok else 403 if 'closed' in url else 404, headers=cors, content_type='text/html', body=f'<!DOCTYPE html><html><script type="application/ld+json">{page}</script></html>' if ok else '<html>Page Not Found</html>')
    c.route('**/*.workers.dev/**', worker); c.route('https://r.jina.ai/**', lambda r: r.fulfill(status=403, headers=cors, content_type='text/plain', body='no')); c.route('https://*.example.com/**', lambda r: r.abort())
    if sample: c.add_init_script("for(const [k,v] of Object.entries(%s))if(localStorage.getItem('mealRotationTestSandboxV1:'+k)===null)localStorage.setItem('mealRotationTestSandboxV1:'+k,v)" % json.dumps(sample))
    p.goto(base + name); p.wait_for_timeout(900); wait = p.wait_for_timeout
    test = name != 'index.html'
    ev = (lambda code, arg=None: p.evaluate('([s,a])=>inApp(s,a)', [code, arg])) if test else p.evaluate
    if not test: ev('quickStartSampleWeek()'); wait(1200); sample = ev('captureBackupStorage()')
    no = p.get_by_text('Not now', exact=True)
    if no.count(): no.first.click()
    wait(400)
    def shot(n):
        if SHOTS and not test: p.screenshot(path=str(SHOTS / f'{n}.png'))
    p.evaluate("window.opened=[];window.open=u=>{window.opened.push(String(u));return null}")
    ev("(localStorage.setItem(AI_FEATURES_KEY,'on'),saveFamilyTastes({...familyTastes,likes:'savory',restrictions:'no dairy'}),setAiPending(null))")
    def ai(card=None):
        ev("c=>{showTop=true;allMealsActive=false;groceryTabActive=false;aiTabActive=true;aiOpenCard=c;editId=null;render();window.scrollTo(0,0)}", card); wait(350)
    pending = lambda: ev('aiPending()')
    sent = lambda: parse_qs(urlparse(p.evaluate('window.opened.at(-1)')).query)['q'][0]
    group = ev("masterOrderedGroups([...cats])[0]")

    # what is sent
    ai('write'); card = p.locator('[data-ai-card="write"]'); tabs = card.get_by_role('tab')
    assert [t.strip() for t in tabs.all_inner_texts()] == ['Written by AI', 'From websites'] and tabs.nth(0).get_attribute('aria-selected') == 'true'
    card.locator('textarea').fill('lemon chicken'); tabs.nth(1).tap(); assert card.locator('textarea').input_value() == 'lemon chicken' and tabs.nth(1).get_attribute('aria-selected') == 'true'
    wait(1600); shot('1-choice')
    card.locator('.ai-primary').tap(); wait(500); q = sent()
    assert pending()['web'] is True and 'lemon chicken' in q and 'Search the web' in q and 'Link: https://' in q and 'no dairy' in q and 'savory' in q and "Leave out any recipe" in q and '4.5 out of 5 stars' in q and 'Rating: ' in q and 'read these websites' not in q and 'Ingredients\n' not in q, q
    assert p.locator('.ai-paste-job').inner_text() == 'Get a recipe · From websites' and p.locator('.ai-review').inner_text() == 'Show recipes'
    p.reload(); wait(900); p.evaluate("window.opened=[];window.open=u=>{window.opened.push(String(u));return null}"); ai('fridge')
    card = p.locator('[data-ai-card="fridge"]'); assert card.get_by_role('tab').nth(1).get_attribute('aria-selected') == 'true', 'choice remembered'
    r = ev("({f:buildAiJobRequest('fridge',{input:'eggs',web:true}),s:buildAiJobRequest('suggest',{groups:[{name:'Soup'}],web:true}),w:buildAiJobRequest('write',{input:'x'}),s0:buildAiJobRequest('suggest',{count:10}),like:buildAiJobRequest('like',{recipe:meals[0],web:true})})")
    assert 'What I have: eggs' in r['f'] and '- Soup' in r['s'] and 'Group: the group name' in r['s'] and 'Group:' not in r['f']
    assert 'two-step' in r['w'] and 'Search the web' not in r['w'] + r['s0'] + r['like'] and 'Write ALL 10' in r['s0']
    ev("(()=>{const s=aiSuggestState();s.suggested=['Old Idea'];s.rejected=['Bad Idea'];saveAiSuggestState(s)})()"); q = ev("buildAiJobRequest('suggest',{count:10,web:true})"); assert 'Old Idea' in q and 'Bad Idea' in q
    ai('idea'); p.locator('.ai-suggest-refill').first.tap(); wait(500); dlg = p.get_by_role('dialog', name='Groups for ideas'); assert dlg.get_by_role('tab').count() == 2; shot('2-groups'); dlg.get_by_label('Send to AI').tap(); wait(600)
    assert pending()['job'] == 'suggest' and pending()['web'] and 'ONE real recipe for EACH' in sent()
    ev("(g=>{setAiPending(null);openAiGroupSource(g)})", group); wait(500); shot('3-group'); assert p.locator('.ai-choice .ai-job-icon svg').count() == 2; p.get_by_role('button', name='Written by AI', exact=True).tap(); wait(600); assert not pending().get('web') and 'two-step' in sent()
    ev("(g=>{setAiPending(null);openAiGroupSource(g)})", group); wait(500); p.get_by_role('button', name='From websites', exact=True).tap(); wait(600)
    assert pending()['group'] == group and pending()['web'] and p.locator('.ai-paste-job').inner_text() == 'Website recipes for ' + group

    # reading answers
    parse = lambda t, a=True: ev('([t,a])=>parseAiFinds(t,a)', [t, a])
    got = parse(ANSWER); assert [(x['name'], x['url']) for x in got['items']] == [(LONG, A), ('Gone Stew', B), ('Closed Curry', C)] and got['skipped'] == 2, got
    assert got['items'][0]['about'] == 'Crisp skin and one pan, so it suits a weeknight.', got
    loose = parse(f'1. [Best Soup]({D})\n2. **Curry Night**\n   {C}\n- Stew: {B}\nhttps://www.google.com/search?q=pie'); assert [x['name'] for x in loose['items']] == ['Best Soup', 'Curry Night', 'Stew'], loose
    assert parse('Title: X\nLink: cook.example.com/soup/')['items'][0]['url'] == D and parse(f'Title: X\nLink:\n{D}')['items'][0]['url'] == D
    assert parse('Title: X\nLink: https://en.example.com/a_(b)')['items'][0]['url'].endswith('a_(b)') and parse('Title: X\nLink: javascript:alert(1)')['items'] == []
    assert parse('Title: X\nLink: https://www.google.com/url?q=' + D + '&sa=D')['items'][0]['url'] == D and parse(f'Title: X\nLink: {D}\n\nTitle: Y\nLink: {D}')['items'].__len__() == 1
    assert parse(WRITTEN, False)['items'] == [] and parse('Try this: ' + D, False)['items'] == []

    # a useless answer keeps the request and the text; then the real one
    box = p.locator('.ai-paste-card textarea'); box.fill('I cannot browse the web.'); p.locator('.ai-review').tap(); wait(200)
    assert 'No recipe links were found' in p.locator('.ai-paste-card .recipe-bulk-error').inner_text() and pending() and box.input_value(); had = ev('meals.length')
    box.fill(ANSWER); p.locator('.ai-review').tap(); wait(900); rows = p.locator('.ai-find')
    p.locator('.ai-finds-out').wait_for(); wait(400)
    assert rows.count() == 1 and ev('meals.length') == had and not pending() and '1 recipe found. 2 left out' in p.locator('#aiToast').inner_text() and '2 had no usable link' in p.locator('#aiToast').inner_text(), p.locator('#aiToast').inner_text()
    site = rows.nth(0).locator('.ai-find-site'); assert site.first.inner_text() == '4.8 stars (1,212) · cook.example.com · For ' + group and 'butter' in site.nth(1).inner_text(), site.all_inner_texts()
    p.locator('.ai-finds-out').tap(); wait(300); left = p.locator('button.ai-find').all_inner_texts(); assert len(left) == 2 and 'doesn’t exist' in left[0] and 'Can’t be imported' in left[1], left
    p.locator('button.ai-find').nth(1).tap(); assert p.evaluate('window.opened.at(-1)') == C; shot('4b-left-out'); p.locator('.ai-finds-out').tap(); wait(200)
    assert 'cook.example.com' in ev("unreadableSites()") and 'cook.example.com' in ev("buildAiJobRequest('write',{input:'x',web:true})")
    ev("(()=>saveAiFinds(aiFinds().map(({out,rating,flags,...x})=>x)))()"); ai('finds'); assert rows.count() == 3
    p.evaluate("document.querySelector('#aiToast')||(()=>{const d=document.createElement('div');d.id='aiToast';document.body.append(d)})()")
    p.locator('#aiToast').evaluate('e=>e.remove()'); shot('4-finds'); assert p.evaluate('document.documentElement.scrollWidth') <= 360
    m = p.evaluate("()=>{const r=document.querySelector('.ai-find'),x=r.querySelector('.ai-find-x svg').getBoundingClientRect(),b=r.getBoundingClientRect(),s=r.querySelector('strong').getBoundingClientRect(),lh=parseFloat(getComputedStyle(r.querySelector('strong')).lineHeight);return [x.width,b.right-x.right,(x.top+x.height/2)-(s.top+lh/2)]}"); assert m[0] == 20 and m[1] >= -1 and abs(m[2]) < 4, m
    rows.nth(0).get_by_text('Open page').tap(); assert p.evaluate('window.opened.at(-1)') == A
    # x with Undo; Clear with Undo; reload keeps them
    rows.nth(1).locator('.ai-find-x').tap(); wait(300); assert rows.count() == 2; p.get_by_role('button', name='Undo', exact=True).last.tap(); wait(300); assert [t for t in rows.locator('strong').all_inner_texts()] == [LONG, 'Gone Stew', 'Closed Curry']
    p.locator('.ai-finds-clear').tap(); wait(300); assert p.locator('[data-ai-card="finds"]').count() == 0; p.locator('#aiToast .app-toast-action').tap(); wait(300); assert rows.count() == 3
    p.reload(); wait(900); p.evaluate("window.opened=[];window.open=u=>{window.opened.push(String(u));return null}"); ai('finds'); assert rows.count() == 3

    # import: Back leaves the review unsaved and returns to the list; then saved into the group, Paused, with its link and a restriction note
    rows.nth(0).get_by_text('Import', exact=True).tap(); p.wait_for_function("n=>document.querySelector('#editor #name')?.value===n", arg=LONG); wait(1300)
    assert 'butter' in p.locator('#editor .import-restriction-flags').inner_text() and p.locator('#editor #url').input_value() == A; shot('5-review')
    p.locator('#editor #cancel').tap(); wait(900)
    assert ev('meals.length') == had and rows.count() == 3 and ev('aiTabActive') and ev('aiFindReview') is False, ev('[meals.length,aiTabActive]')
    rows.nth(0).get_by_text('Import', exact=True).tap(); p.wait_for_function("n=>document.querySelector('#editor #name')?.value===n", arg=LONG); wait(1300)
    p.locator('#editor #save').tap(); wait(1500)
    new = ev("n=>{const m=meals.find(x=>x.name===n);return m&&{cat:m.cat,rot:!!m.rotation,url:m.url,clip:!!m.clippedRecipe,ai:!!m.aiRecipe,draft:!!m._scheduledEditorDraft}}", LONG)
    assert new == {'cat': group, 'rot': False, 'url': A, 'clip': False, 'ai': False, 'draft': False}, new
    assert ev('aiTabActive') and rows.count() == 3 and rows.nth(0).inner_text().split('\n') == [LONG, 'Imported'] and rows.nth(0).locator('button').count() == 1 and 'Saved to ' + group in p.locator('.serving-undo-toast').inner_text(); shot('6-saved')
    p.evaluate("document.querySelector('#aiToast')?.remove()");     p.locator('.serving-undo-toast').get_by_role('button', name='Undo').tap(); wait(700); assert ev('meals.length') == had and 'Imported' not in rows.nth(0).inner_text().split('\n')
    p.evaluate("document.querySelectorAll('#aiToast,.serving-undo-toast').forEach(e=>e.remove())");     p.locator('#redo').tap(); wait(500); assert ev('meals.length') == had + 1
    ai('finds'); rows.nth(0).locator('button').tap(); wait(900); assert ev('!!recipeViewer'); p.go_back(); wait(800); assert not ev('!!recipeViewer')

    # dead page, unreadable page, paste the text instead; phone Back closes the window
    ai('finds'); rows.nth(1).get_by_text('Import', exact=True).tap(); p.get_by_text('The website says this page doesn’t exist.').wait_for(); wait(300); shot('7-dead'); assert p.evaluate("()=>{const q=s=>document.querySelector(s);return !!(q('.ai-find-fallback')&&q('.recipe-review-action').textContent==='Try again')}"); p.go_back(); wait(700); assert ev('aiTabActive') and rows.count() == 3 and p.get_by_role('dialog').count() == 0
    rows.nth(2).get_by_text('Import', exact=True).tap(); p.get_by_text('This page couldn’t be read.').wait_for(); dlg = p.get_by_role('dialog', name='Import recipe'); dlg.get_by_text('Open page').tap(); assert p.evaluate('window.opened.at(-1)') == C
    dlg.get_by_text('Paste the text').tap(); wait(300); shot('8-paste'); dlg.locator('textarea').fill('Ingredients\n1 lb chicken\n2 cups rice\nInstructions\n1. Cook the chicken.\n2. Boil the rice.')
    ev("(()=>{const l=aiFinds();l[2].group='';saveAiFinds(l)})()"); dlg.get_by_role('button', name='Review recipe').tap(); p.wait_for_function("()=>document.querySelector('#editor #name')?.value==='Closed Curry'"); wait(1200)
    assert p.locator('#editor #url').input_value() == C; p.locator('#editor #save').tap(); wait(1500); assert ev("n=>meals.find(x=>x.name===n)?.url", 'Closed Curry') == C and rows.count() == 3
    # no group: kept under Clipped recipes, no question
    ev("u=>saveAiFinds([{name:'Tomato Soup',url:u,about:'',group:''},...aiFinds()])", D); ai('finds'); rows.nth(0).get_by_text('Import', exact=True).tap(); p.wait_for_function("()=>document.querySelector('#editor #name')?.value==='Tomato Soup'"); wait(1200); p.locator('#editor #save').tap(); wait(1500)
    assert ev("(()=>{const m=meals.find(x=>x.name==='Tomato Soup');return m&&m.cat===''&&m.clippedRecipe===true&&!m.rotation})()") and ev('aiTabActive') and 'Clipped recipes' in p.locator('.serving-undo-toast').inner_text()

    # suggest: groups read from the answer, names remembered, second answer joins the list without doubles
    ev("(()=>setAiPending({job:'suggest',web:true,at:Date.now()}))()"); ai(); p.locator('.ai-paste-card textarea').fill(f'Title: Tomato Soup\nGroup: {group.upper()}\nLink: {D}\n\nTitle: New One\nGroup: Nowhere\nLink: https://cook.example.com/new/'); p.locator('.ai-review').tap(); wait(1800)
    f = ev('aiFinds()'); assert [x['name'] for x in f] == ['Tomato Soup', 'New One', LONG, 'Gone Stew', 'Closed Curry'] and f[0]['group'] == group and f[1]['group'] == '', f
    assert ev("aiSuggestState().suggested").__contains__('New One') and ev("captureBackupStorage()")['mealRotationAiWebFindsV1']
    assert next(x for x in f if x['name'] == 'New One')['out'] == 'The page doesn’t exist', f
    # Import all: rated and readable ones at once with one Undo; a page without steps stays, with a note
    M = 'https://cook.example.com/more-'; ev("(()=>{saveAiFinds([]);setAiPending({job:'write',web:true,at:Date.now()})})()"); ai()
    p.locator('.ai-paste-card textarea').fill('\n'.join(f'Title: {t}\nAbout: Fine.\nRating: {r}\nLink: {M}{u}/\n' for t, r, u in [('Dish one', '4.9 (30 ratings)', 'one'), ('Dish two', '**4.6/5** (1,300 reviews)', 'none-two'), ('Claimed', '4.9', 'low'), ('Unrated', 'none', 'none-three'), ('No Steps', '5', 'nosteps')]))
    p.locator('.ai-review').tap(); p.locator('.ai-finds-out').wait_for(); wait(400)
    f = {x['name']: x for x in ev('aiFinds()')}; assert f['Claimed']['out'].startswith('Rated 4.2') and f['Unrated']['out'] == 'No rating on its page' and f['Dish two']['rating'] == {'value': 4.6, 'count': 1300} and not f['Dish two']['out'], f
    n = ev('meals.length'); every = p.locator('.ai-finds-all'); assert every.inner_text() == 'Import all (3)'; p.evaluate("document.querySelector('#aiToast')?.remove()"); wait(200); shot('9-all'); every.tap(); wait(1500)
    assert ev('meals.length') == n + 2 and [t.split('\n')[-1] for t in rows.all_inner_texts()][:2] == ['Imported', 'Imported'] and 'Only partly readable' in rows.nth(2).inner_text() and every.count() == 0; shot('10-imported')
    m = ev("u=>{const m=savedRecipeWithUrl(u);return {rot:!!m.rotation,clip:m.clippedRecipe===true,cat:m.cat,ing:m.ingredients.length,steps:m.instructions.length,ai:!!m.aiRecipe,name:m.name}}", M + 'one/'); assert m == {'rot': False, 'clip': True, 'cat': '', 'ing': 3, 'steps': 2, 'ai': False, 'name': 'Dish one'}, m
    assert 'Imported 2 recipes. No Steps' in p.locator('.serving-undo-toast').inner_text(); p.locator('.serving-undo-toast').get_by_role('button', name='Undo').tap(); wait(700); assert ev('meals.length') == n and every.count() == 1
    # leaving the page: the list stays while something is left to import, and closes by itself once everything is imported
    go = lambda label: (p.evaluate("document.querySelectorAll('#aiToast,.serving-undo-toast').forEach(e=>e.remove())"), p.locator('#mealBottomNav').get_by_role('button', name=label, exact=True).tap(), wait(500))
    every.tap(); wait(1500); go('Meals'); assert len(ev('aiFinds()')) == 5; ai('finds'); p.locator('.ai-find-x').tap(); wait(400); assert rows.count() == 2
    rows.nth(0).locator('button').tap(); wait(900); assert ev('!!recipeViewer'); p.go_back(); wait(900); assert ev('aiTabActive') and rows.count() == 2
    go('Recipes'); assert ev('aiFinds()') == []; ai(); assert p.locator('[data-ai-card="finds"]').count() == 0
    # sites that refuse are learned, then forgotten once readable; a page that can't be reached at all is kept unchecked
    assert 'cook.example.com' not in ev('unreadableSites()'); ev("noteSiteReadable('https://www.shut.example.com/x',false)"); assert 'shut.example.com' in ev("buildAiJobRequest('write',{input:'x',web:true})"); ev("noteSiteReadable('https://shut.example.com/y',true)"); assert 'shut.example.com' not in ev('unreadableSites()')
    ev("(async()=>{try{await importIngredientsFromWebsite('https://off.example.com/closed/')}catch(e){window.__reasons=e.importReasons}})()"); wait(500); assert 'off.example.com' in ev('unreadableSites()')
    assert ev("[['error 403','error 403'],['error 403','no recipe found'],['error 403','error 429'],['error 403','took too long'],['no recipe found','no recipe found'],['error 403','blocked or could not connect']].map(siteRefused)") == [True, True, False, False, False, False]
    assert ev("[['error 403','error 429'],['error 403','error 403'],['error 404','error 403']].map(r=>aiFindFailure({importReasons:r}))") == ['', 'Can’t be imported', 'The page doesn’t exist']
    ev("(()=>{const s=JSON.parse(localStorage.getItem(UNREADABLE_SITES_KEY));s['off.example.com']-=31*864e5;localStorage.setItem(UNREADABLE_SITES_KEY,JSON.stringify(s))})()"); assert 'off.example.com' not in ev('unreadableSites()')
    c.unroute('**/*.workers.dev/**'); c.unroute('https://r.jina.ai/**'); c.route('**/*.workers.dev/**', lambda r: r.abort()); c.route('https://r.jina.ai/**', lambda r: r.abort())
    ev("(()=>setAiPending({job:'write',web:true,at:Date.now()}))()"); ai(); p.locator('.ai-paste-card textarea').fill('Title: Offline\nRating: 4.7 (9)\nLink: https://cook.example.com/later/'); p.locator('.ai-review').tap(); wait(900); assert rows.count() == 1 and p.locator('.ai-finds-out').count() == 0 and '4.7 stars (9)' in rows.nth(0).inner_text()
    assert ev("[pageRecipeRating('Pie\\n4.85 from 212 votes'),pageRecipeRating('no stars')]") == [{'value': 4.85, 'count': 212}, None]
    # the AI wrote recipes after all, and an ordinary written answer: the written path, as before
    for pend in ("{job:'write',web:true,at:1}", "{job:'write',at:1}"):
        n = ev('meals.length'); ev("(()=>setAiPending(%s))()" % pend); ai(); p.locator('.ai-paste-card textarea').fill(WRITTEN); p.locator('.ai-review').tap(); p.wait_for_function("()=>document.querySelector('#editor #name')?.value==='Plain Rice Bowl'"); wait(1200); p.locator('#editor #cancel').tap(); wait(800); assert ev('meals.length') == n
        for _ in range(2):
            if p.get_by_role('dialog').count(): p.keyboard.press('Escape'); wait(300)
    assert not errors, errors; c.close(); print('PASS', name); return sample

server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(ROOT))); threading.Thread(target=server.serve_forever, daemon=True).start()
with sync_playwright() as pw:
    b = pw.chromium.launch(args=['--no-sandbox'])
    base = f'http://127.0.0.1:{server.server_port}/'; run(b, base, 'meal-rotation-test.html', run(b, base, 'index.html', None))
    b.close()
server.shutdown()
