"""Her report 2026-12-26 8:28 AM (S296): a recipe link that works in the browser failed with 'error 404' (the box held more than the link).
Both app files: links pasted twice, with words around them or without https; the real reader steps with stand-in web pages (made-up recipe); the saved link is the
clean one; the message for a missing page and an unreadable site; ingredient lists in parts ('Cake', 'Icing') read whole from a web page's text and from pasted text.
Run: python3 tests/v1016_recipe_link_parts_browser.py"""
import json
import threading
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse
from playwright.sync_api import sync_playwright
ROOT = Path(__file__).resolve().parents[1]
PARTS = [('Crumb Mix', ['2/3 cup brown sugar', '1 teaspoon cinnamon']), ('Cake', ['2 cups flour', '2 large eggs', '1 cup sour cream']), ('Icing (Optional)', ['1 cup powdered sugar', '2 Tablespoons milk'])]
STEPS = ['Preheat oven to 350°F.', 'Whisk the flour and eggs together.', 'Bake for 45 minutes.']
GOOD = 'https://cakes.example.com/test-cake/'
src = (ROOT / 'tests/v1002_open_add_recipes_browser.py').read_text(); scope = {'__file__': __file__, 'json': json}
exec(src[src.index('import json'):src.index('def run(')], scope); Quiet = scope['Quiet']

def text(bullet, head='### ', sub='#### ', end=''):
    lists = ''.join(sub + name + end + '\n\n' + '\n'.join(bullet + x for x in items) + '\n\n' for name, items in PARTS)
    return f'Title: Test Cake\n\nURL Source: {GOOD}\n\nMarkdown Content:\n## Test Cake\n\n{head}Ingredients\n\n{lists}{head}Instructions\n\n' + '\n'.join(f'{i}. {x}' for i, x in enumerate(STEPS, 1)) + f'\n\n{head}Notes\n\n1. Freezes well.\n\n## Reviews\n\n1. Loved it\n'

def run(b, base, name, sample):
    errors, asked = [], []
    c = b.new_context(viewport={'width': 360, 'height': 740}, is_mobile=True, has_touch=True, service_workers='block'); p = c.new_page(); p.set_default_timeout(6000); p.on('pageerror', lambda e: errors.append(str(e)))
    page = json.dumps({'@type': 'Recipe', 'name': 'Test Cake', 'recipeIngredient': [x for _, l in PARTS for x in l], 'recipeInstructions': STEPS})
    cors = {'access-control-allow-origin': '*'}
    def worker(route):
        url = parse_qs(urlparse(route.request.url).query)['url'][0]; asked.append(url)
        ok = url == GOOD
        route.fulfill(status=200 if ok else 403 if 'closed' in url else 404, headers=cors, content_type='text/html', body=f'<!DOCTYPE html><html><script type="application/ld+json">{page}</script></html>' if ok else '<html>Page Not Found</html>')
    c.route('**/*.workers.dev/**', worker); c.route('https://r.jina.ai/**', lambda r: r.fulfill(status=200, headers=cors, content_type='text/plain', body='Title: Page Not Found')); c.route('https://*.example.com/**', lambda r: r.abort())
    if sample: c.add_init_script("for(const [k,v] of Object.entries(%s))if(localStorage.getItem('mealRotationTestSandboxV1:'+k)===null)localStorage.setItem('mealRotationTestSandboxV1:'+k,v)" % json.dumps(sample))
    p.goto(base + name); p.wait_for_timeout(900); wait = p.wait_for_timeout
    ev = (lambda code, arg=None: p.evaluate('([s,a])=>inApp(s,a)', [code, arg])) if name != 'index.html' else p.evaluate
    if name == 'index.html': ev('quickStartSampleWeek()'); wait(1200); sample = ev('captureBackupStorage()')
    no = p.get_by_text('Not now', exact=True)
    if no.count(): no.first.click()
    wait(400)
    for given, want in {GOOD: GOOD, GOOD + GOOD: GOOD, GOOD + ' ' + GOOD: GOOD, 'Test Cake\n' + GOOD + ' via Someone': GOOD, 'cakes.example.com/test-cake/': GOOD, GOOD + 'https://www.cakes.example.com/x': GOOD,
                        'https://web.archive.org/web/2020/https://cakes.example.com/a': None, 'https://a.example.com/?u=https://a.example.com/b': None, 'https://trello.com/c/x': None, 'just words': None, '': None}.items():
        assert ev('v=>cleanRecipeLink(v)', given) == (given if want is None else want), given
    amounts = lambda t: ev("t=>extractCompleteRecipe(recipeReaderTidy(t),'%s')" % GOOD, t)
    for label, t in {'checks': text('- [ ] '), 'nested': text('*   - [x]  '), 'bullets': text('*   '), 'copied': text('', '', ''), 'bold': text('- ', '### ', '**', '**')}.items():
        got = amounts(t); assert len(got['ingredients']) == 7 and got['ingredients'][-1] == '2 Tablespoons milk' and len([s for s in got['instructions'] if s['type'] == 'step']) == 3 and not got['doubtful'], (label, got)
    got = amounts('Ingredients\n1 lb chicken\nKosher salt\n2 cups rice\nInstructions\n1. Cook the chicken.\n2. Boil the rice.'); assert got['ingredients'] == ['1 lb chicken', 'Kosher salt', '2 cups rice'], got
    got = amounts('### Ingredients\n\n- 1 lb chicken\n- 2 cups rice\n\n#### You may also like\n\n- Chicken soup\n- 3 easy dinners\n\n### Instructions\n\n1. Cook the chicken.\n2. Boil the rice.'); assert got['ingredients'] == ['1 lb chicken', '2 cups rice'], got
    p.locator('#mealBottomNav').get_by_role('button', name='Recipes', exact=True).tap(); wait(500)
    def send(link):
        if not box.count(): p.locator('.add-recipe-fab').tap(); wait(400); p.get_by_role('button', name='Website link', exact=True).last.tap(); wait(700)
        box.fill(link); p.get_by_role('button', name='Review recipe', exact=True).tap()
    box = p.locator('input[type=url][aria-label="Website link"]'); had = ev('meals.length')
    send('https://cakes.example.com/gone/'); p.get_by_text('The website says this page does not exist').wait_for(); p.screenshot(path=f'/tmp/v1016-{name}.png')
    send('https://cakes.example.com/closed/'); p.get_by_text('This website could not be read, so nothing was added or changed.').wait_for(); assert ev('meals.length') == had and p.get_by_text('saved recipe is unchanged').count() == 0
    send(GOOD + GOOD); p.wait_for_function("()=>document.querySelector('#editor #name')?.value==='Test Cake'"); wait(1200)
    assert asked[-1] == GOOD and p.locator('#editor #url').input_value() == GOOD, (asked, 'clean link kept')
    assert not errors, errors; c.close(); print('PASS', name); return sample

server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(ROOT))); threading.Thread(target=server.serve_forever, daemon=True).start()
with sync_playwright() as pw:
    b = pw.chromium.launch(args=['--no-sandbox'])
    base = f'http://127.0.0.1:{server.server_port}/'; run(b, base, 'meal-rotation-test.html', run(b, base, 'index.html', None))
    b.close()
server.shutdown()
