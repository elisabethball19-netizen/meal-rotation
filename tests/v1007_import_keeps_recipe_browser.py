"""Her report 2026-12-25 10:08 PM: floating + > Website link > Review recipe went back to the page and the recipe was gone (the Back step of the
'Importing...' message closed the new recipe). Both app files at 360px, from Recipes and from Meals: website link (fast, slow, with a warning), photo, paste and
file, each reviewed, saved to a group and found there; the review stays open; phone Back asks before dropping an unsaved import; Cancel import; a failed link;
the link button inside New recipe; Settings > Import recipes. The website and photo readers are stand-ins. Run: python3 tests/v1007_import_keeps_recipe_browser.py [index.html|meal-rotation-test.html]"""
import json
import re
import sys
import threading
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT = Path(__file__).resolve().parents[1]
src = (ROOT / 'tests/v1002_open_add_recipes_browser.py').read_text(); scope = {'__file__': __file__, 'json': json}
exec(src[src.index('import json'):src.index('def run(')], scope); Quiet, TEXT, FILE = scope['Quiet'], scope['TEXT'], scope['FILE']
STUB = '''()=>{const make=(name)=>{const l=['1 lb beef','2 onions'];l.recipeDetails={name,ingredients:l.slice(),instructions:[{type:'step',text:'Cook the beef.'}],prep:10};return l};
 importIngredientsFromWebsite=async(url,signal)=>{const wait=Number(new URL(url).searchParams.get('ms'));await new Promise((r,x)=>{setTimeout(r,wait);signal?.addEventListener('abort',()=>x(Error('stopped')))});if(url.includes('bad'))throw Error('That page could not be read.');return make(new URL(url).searchParams.get('n'))};
 websiteImportWarning=()=>window.warnNow?'Check the amounts.':'';ingredientPhotoIsBlank=async()=>false;recognizeIngredientPhoto=async()=>%s}''' % json.dumps(TEXT.replace('Lemon Garlic Chicken', 'Photo Chicken'))


def run(b, base, name, sample):
    test = name != 'index.html'; errors = []
    c = b.new_context(viewport={'width': 360, 'height': 740}, is_mobile=True, has_touch=True, service_workers='block')
    p = c.new_page(); p.set_default_timeout(6000); p.on('pageerror', lambda e: errors.append(str(e)))
    if test: c.add_init_script("for(const [k,v] of Object.entries(%s))if(localStorage.getItem('mealRotationTestSandboxV1:'+k)===null)localStorage.setItem('mealRotationTestSandboxV1:'+k,v)" % json.dumps(sample))
    p.goto(base + name); p.wait_for_timeout(900); wait = p.wait_for_timeout
    ev = (lambda code, arg=None: p.evaluate('([s,a])=>inApp(s,a)', [code, arg])) if test else p.evaluate
    if not test: ev('quickStartSampleWeek()'); wait(1200); sample = ev('captureBackupStorage()')
    no = p.get_by_text('Not now', exact=True)
    if no.count(): no.first.click()
    wait(400); ev(STUB); count = lambda: ev('meals.length')
    tab = lambda label: (p.locator('#mealBottomNav').get_by_role('button', name=label, exact=True).tap(), wait(500))
    def choose(label): p.locator('.add-recipe-fab').tap(); wait(400); p.get_by_role('button', name=label, exact=True).last.tap(); wait(700)
    review = p.get_by_role('button', name='Review recipe', exact=True)
    def link(n, ms=300, bad=''): choose('Website link'); p.locator('input[type=url][aria-label="Website link"]').fill(f'https://example.com/{bad}?n={n}&ms={ms}'); review.tap()
    def opened(n, ms=0): p.wait_for_function("n=>document.querySelector('#editor #name')?.value===n", arg=n, timeout=ms + 6000); wait(1500); assert p.locator('#editor #name').input_value() == n, n + ' stays open'
    def save(n):
        had = count(); p.locator('#save').tap(); wait(500); p.locator('.recipe-bulk-dialog label', has_text='Sheet Pan').first.tap(); p.get_by_label('Apply selected groups').tap(); wait(1000)
        assert ev('()=>meals.at(-1).name+"|"+meals.at(-1).cat') == n + '|Sheet Pan' and count() == had and p.get_by_text(n, exact=True).first.is_visible(), n
    for page in ('Recipes',):  # S318: Meals has no + any more
        tab(page); link('Fast' + page, 0); opened('Fast' + page); save('Fast' + page)
        tab(page); link('Slow' + page, 2500); opened('Slow' + page, 2500); save('Slow' + page)
        tab(page); p.evaluate('window.warnNow=true'); link('Warned' + page); p.get_by_role('button', name='OK', exact=True).tap(); p.evaluate('window.warnNow=false'); opened('Warned' + page); save('Warned' + page)
        # phone Back asks; X on the question keeps it; the trash drops it and shows the page it came from
        tab(page); had = count(); link('Back' + page); opened('Back' + page); p.go_back(); wait(600); ask = p.locator('[role=dialog]', has_text='Save meal changes before closing?'); assert ask.count() == 1, 'asks'
        ask.locator('button').nth(2).tap(); wait(500); assert p.locator('#editor #name').input_value() == 'Back' + page; p.go_back(); wait(600); ask.locator('button').nth(1).tap(); wait(700)
        assert count() == had and ev('editId') is None and ev('showTop') is (page == 'Meals')
        # a link that can't be read, and stopping one, leave the window open and add nothing
        link('x', 0, 'bad'); wait(700); assert p.get_by_text('That page could not be read.').count() == 1 and count() == had
        p.locator('input[type=url][aria-label="Website link"]').fill('https://example.com/?n=stop&ms=4000'); review.tap(); wait(400); p.get_by_label('Cancel ingredient import').tap(); wait(900); assert count() == had and ev('editId') is None and review.count() == 1
        p.go_back(); wait(700); assert review.count() == 0
        choose('Paste text'); p.get_by_label('Recipe text').fill(TEXT.replace('Lemon Garlic Chicken', 'Pasted' + page)); review.tap(); opened('Pasted' + page); save('Pasted' + page)
        tab(page)
        with p.expect_file_chooser() as fc: choose('Recipe file')
        fc.value.set_files({'name': 'a.json', 'mimeType': 'application/json', 'buffer': json.dumps({**FILE, 'name': 'Filed' + page}).encode()}); opened('Filed' + page); save('Filed' + page)
    tab('Recipes'); choose('Photo')
    with p.expect_file_chooser() as fc: p.locator('.recipe-import-popup').get_by_role('button', name=re.compile('Choose photo|Read it on this phone')).tap()
    fc.value.set_files({'name': 'a.png', 'mimeType': 'image/png', 'buffer': b'x'}); wait(700); review.tap(); opened('Photo Chicken'); save('Photo Chicken')
    # the link button inside New recipe
    tab('Recipes'); choose('Type it in'); p.get_by_label('Import recipe from a website link').tap(); wait(500); p.locator('[role=dialog] input').last.fill('https://example.com/?n=Inside&ms=300'); p.locator('[role=dialog] input').last.press('Enter'); opened('Inside'); save('Inside')
    # the older way in, Import recipes with every choice (Settings)
    ev("()=>openRecipeImportSourcePicker('website')"); wait(600); p.locator('input[type=url][aria-label="Website link"]').fill('https://example.com/?n=Older&ms=300'); review.tap(); opened('Older')
    assert not errors, errors
    print('PASS', name, flush=True); c.close(); return sample


server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(ROOT))); threading.Thread(target=server.serve_forever, daemon=True).start()
with sync_playwright() as pw:
    b = pw.chromium.launch(args=['--no-sandbox']); sample = None
    for n in ('index.html', 'meal-rotation-test.html'): sample = run(b, f'http://127.0.0.1:{server.server_port}/', n, sample)
    b.close()
