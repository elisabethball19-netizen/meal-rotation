"""v1063 (O51, her go 2026-12-26 11:57 PM Boise): recipes are shared between app users as a link with the whole recipe in it
(index.html?shared=1#d...z). Both app files at 360px: the Share sheet (link / text, X, Back, Undo untouched), what goes along and what stays
private, opening a link (nothing saved until Save, Not now, Back, X, reload), Undo/Redo, the saved recipe equal to the sent one, already-have
note, the link through the phone's Share menu, Website link, Paste text and Edit recipe's paste, damaged / cut off / hostile / oversized links,
long recipes, old browsers without compression, iPhone's Copy for the app, and a new person who has not done setup yet.
Run: python3 tests/v1063_share_link_browser.py  (shots in /tmp/v1063)"""
import sys, os, json, base64, zlib; from pathlib import Path; sys.path.insert(0, str(Path(__file__).parent))
from urllib.parse import quote
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
sb.fixture.HOOK += r'''window.v1063={run:code=>eval(code)};'''
OUT = Path(os.environ.get('V1063_OUT', '/tmp/v1063')); OUT.mkdir(parents=True, exist_ok=True)
LONG = 'Grandma’s Slow Cooker Honey Garlic Chicken Thighs with Crispy Smashed Potatoes'
STUB = """window.__shared=[];window.__clip='';window.__mode='ok';Object.defineProperty(navigator,'share',{configurable:true,value:d=>{window.__shared.push(d);return window.__mode==='ok'?Promise.resolve():Promise.reject(Object.assign(new Error('x'),{name:window.__mode}))}});
Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:t=>{window.__clip=t;return Promise.resolve()}}})"""
RECIPE = """Object.assign(meals[0],{name:%s,ingredients:['For the chicken:','2 lb chicken thighs','½ cup crème fraîche','3 cloves garlic, minced <b>x</b>'],
 instructions:[{type:'section',text:'Marinate'},{type:'step',text:'Mix & rest for 30 minutes.'},{type:'section',text:'Cook'},{type:'step',text:'Cook on low for 6 hours.\\nStir once.'}],
 notes:'Leftovers keep 3 days. 🍗\\n\\nUse the big pot.',prep:'10',cook:'35',total:'45',marinate:'120',servings:4,url:'https://example.com/chicken?a=1',starRating:5,favorite:true,lastCooked:'2026-11-01',labels:['private-tag']});persist()"""


def pack(obj): c = zlib.compressobj(9, 8, -15); return 'd' + base64.urlsafe_b64encode(c.compress(json.dumps(obj).encode()) + c.flush()).decode().rstrip('=') + 'z'


def run(b, name):
    c, p, errors, _ = sb.open_page(b, name); tag = name.split('.')[0]; base = 'http://batch1.test/' + name
    ev = lambda code: p.evaluate('c=>v1063.run(c)', code)
    shot = lambda n: p.screenshot(path=str(OUT / ('%s-%s.png' % (tag, n))))
    sheet = p.locator('.share-recipe-sheet'); card = p.locator('.shared-recipe'); btn = lambda n: p.get_by_role('button', name=n, exact=True)
    count = lambda: ev("meals.filter(m=>!m.leftoversCard).length")
    clear = lambda: p.evaluate("document.querySelectorAll('.toast-dismiss').forEach(x=>x.click())")
    def view(i=0):
        ev("openSavedMealRecipe(meals[%d],null)" % i); p.wait_for_timeout(500)
        t = p.locator('.recipe-collapse-toggle').first
        if t.get_attribute('aria-expanded') == 'false': t.click(); p.wait_for_timeout(400)
    def tap(which): p.locator('#recipeViewer .recipe-more').click(); p.wait_for_timeout(300); btn('Share recipe').click(); p.wait_for_timeout(400); p.locator('.more-option-row', has_text=which).click(); p.wait_for_timeout(600)
    def go(link): p.goto('about:blank'); p.goto(link); p.wait_for_timeout(2300)
    ev(RECIPE % json.dumps(LONG)); saved = ev('JSON.stringify(meals)'); p.evaluate(STUB); view()
    # the sheet: Back and X close only it
    p.locator('#recipeViewer .recipe-more').click(); p.wait_for_timeout(300); btn('Share recipe').click(); p.wait_for_timeout(400); assert sheet.locator('.more-option-label').all_inner_texts() == ['Send a link', 'Send as text']; shot('1-sheet')
    assert 'long' not in sheet.inner_text()
    p.go_back(); p.wait_for_timeout(500); assert sheet.count() == 0 and ev('!!recipeViewer'), 'Back closes only the sheet'
    p.locator('#recipeViewer .recipe-more').click(); p.wait_for_timeout(300); btn('Share recipe').click(); p.wait_for_timeout(300); btn('Close share recipe').click(); p.wait_for_timeout(500); assert sheet.count() == 0 and ev('!!recipeViewer')
    tap('Send as text'); d = p.evaluate('__shared.pop()'); assert 'url' not in d and 'Marinate' in d['text'] and '2 lb chicken thighs' in d['text']
    tap('Send a link'); d = p.evaluate('__shared.pop()'); link = d['url']
    assert d['title'] == LONG and d['text'] == LONG + '\nOpen it in Meal Rotation:' and link.startswith(base + '?shared=1#d') and link.endswith('z'), d
    raw = zlib.decompress(base64.urlsafe_b64decode(link.split('#d')[1][:-1] + '==='), -15).decode(); assert not any(x in raw for x in ['private-tag', 'starRating', '2026-11-01', 'favorite']), raw
    p.evaluate("__mode='AbortError'"); tap('Send a link'); assert p.evaluate('__clip') == '', 'cancelled: nothing'
    p.evaluate("__mode='NotAllowedError'"); tap('Send a link'); assert p.evaluate('__clip') == link and 'Link copied' in p.locator('#aiToast').inner_text()
    assert ev('JSON.stringify(meals)') == saved, 'sharing changes nothing'
    # the other version is sent when it is the one on screen; a browser without compression still makes a link that opens
    other = ev("""(async()=>{const m=JSON.parse(JSON.stringify(meals[0]));m.id=999;const a=await readSharedLink(await shareRecipeLink(m));const C=window.CompressionStream;window.CompressionStream=undefined;const plain=await shareRecipeLink(m);window.CompressionStream=C;return {same:JSON.stringify(a)===JSON.stringify(await readSharedLink(plain)),plain:plain.includes('#p')}})()""")
    assert other == {'same': True, 'plain': True}, other
    # opening: a fresh start with other recipes; nothing is saved until Save
    ev("(()=>{meals[0].name='Something else';meals[0].url='';meals[0].originalRecipeUrl='';persist()})()"); n = count()
    go(link); assert p.url == base and card.count() == 1 and count() == n; text = card.inner_text(); shot('2-opened')
    for want in [LONG, 'Serves 4', '10m prep', '½ cup crème fraîche', '3 cloves garlic, minced <b>x</b>', 'Marinate', 'Cook on low for 6 hours.', 'Use the big pot.', '🍗']: assert want in text, (want, text)
    assert 'already have' not in text and p.evaluate('document.documentElement.scrollWidth') <= 360 and card.locator('a').get_attribute('href').startswith('https://example.com/chicken')
    foot = p.locator('.shared-recipe-foot').bounding_box(); assert round(foot['y'] + foot['height']) == 800, foot
    btn('Not now').click(); p.wait_for_timeout(600); assert card.count() == 0 and count() == n
    p.reload(); p.wait_for_timeout(1500); assert card.count() == 0, 'reload does not repeat it'
    go(link); p.go_back(); p.wait_for_timeout(600); assert card.count() == 0 and count() == n and p.url == base, 'Back closes it and stays in the app'
    go(link); card.get_by_role('button', name='Close').first.click() if card.get_by_role('button', name='Close').count() else p.keyboard.press('Escape'); p.wait_for_timeout(500); assert card.count() == 0 and count() == n
    go(link); btn('Save to my recipes').click(); p.wait_for_timeout(1200); assert count() == n + 1 and card.count() == 0 and ev("meals.find(m=>String(m.id)===recipeViewer.mealId).name") == LONG
    assert 'Saved to Clipped recipes' in p.locator('.serving-undo-toast').inner_text(); shot('3-saved')
    m = ev("meals.at(-1)"); assert m['ingredients'] == json.loads(saved)[0]['ingredients'] and m['instructions'] == json.loads(saved)[0]['instructions'] and m['notes'] == json.loads(saved)[0]['notes'], m
    assert [str(m[k]) for k in ('prep', 'cook', 'total', 'marinate', 'servings')] == ['10', '35', '45', '120', '4'] and m['cat'] == '' and m['clippedRecipe'] is True and not m['rotation'] and not m.get('starRating') and not m.get('favorite') and not m.get('labels')
    ev("validateBackupStorage(normalizeImportedBackup({version:2,cats:[...cats],meals:JSON.parse(JSON.stringify(meals))}))")
    p.locator('.serving-undo-toast .toast-undo').click(); p.wait_for_timeout(800); assert count() == n and not ev('!!recipeViewer'), 'Undo takes it out'
    p.evaluate("document.getElementById('redo').click()"); p.wait_for_timeout(500); assert count() == n + 1; p.reload(); p.wait_for_timeout(1500); assert count() == n + 1, 'kept after a reload'
    go(link); assert 'You already have this recipe. Saving adds' in card.inner_text(); shot('4-already'); btn('Not now').click(); p.wait_for_timeout(500)
    # other ways in: the phone's Share menu, Website link, Paste text (a whole message), Edit recipe's paste
    go(base + '?share-text=' + quote(LONG + '\nOpen it in Meal Rotation: ' + link)); assert card.count() == 1; btn('Not now').click(); p.wait_for_timeout(500)
    for method, label, value in [('website', 'Website link', link), ('text', 'Recipe text', LONG + '\nOpen it in Meal Rotation:\n' + link + '\nSent from my phone')]:
        ev("openRecipeImportSourcePicker('%s',true,true)" % method); p.wait_for_timeout(400); p.get_by_label(label, exact=True).last.fill(value); btn('Review recipe').click(); p.wait_for_timeout(900)
        assert card.count() == 1 and p.locator('.recipe-import-popup').count() == 0, method; p.go_back(); p.wait_for_timeout(600); assert card.count() == 0 and count() == n + 1, method
    ev("openRecipeImportSourcePicker('text',true,true)"); p.wait_for_timeout(300); p.get_by_label('Recipe text', exact=True).last.fill(link[:-30]); btn('Review recipe').click(); p.wait_for_timeout(500)
    assert 'cut off' in p.locator('.recipe-import-popup').inner_text(); p.go_back(); p.wait_for_timeout(500)
    ev("addRecipeToGroup('')"); p.wait_for_timeout(500); btn('Paste a whole recipe').first.click(); p.wait_for_timeout(300); p.get_by_label('Recipe text', exact=True).fill(link); btn('Import pasted recipe').click(); p.wait_for_timeout(700)
    assert p.locator('#name').input_value() == LONG and '2 lb chicken thighs' in p.locator('#ingredients').input_value()
    go(base); n = count() - 1  # leaving with the New recipe open keeps its draft, as before
    # damaged links say so and change nothing
    big = {'v': 1, 'n': 'Bomb', 'i': ['x' * 1000] * 5000, 'd': []}
    for bad in [link[:-20], link[:-1] + 'AAAAz', base + '?shared=1', base + '?shared=1#', base + '?shared=1#dAAAAz', base + '?shared=1#' + pack({'v': 9, 'n': 'New'}), base + '?shared=1#' + pack({'v': 1}), base + '?shared=1#' + pack([1]), base + '?shared=1#' + pack(big)]:
        go(bad); got = (card.count(), p.get_by_text('cut off on the way').count(), count(), '#' in p.url); assert got == (0, 1, n + 1, False), (got, n, bad[-90:])
    # hostile content is only ever text
    go(base + '?shared=1#' + pack({'v': 1, 'n': '<img src=x onerror=window.__bad=1>', 'i': ['<script>window.__bad=1</script>', {'a': 1}, None, 5], 'd': [['<svg onload=window.__bad=1>'], '<li onclick=1>Step</li>', [], {}], 'o': '<iframe src=//x>', 'u': 'javascript:window.__bad=1', 's': -4, 'p': 'NaN', 'aiRecipe': 'x', 'id': 1, 'cat': 'Rice'}))
    assert card.count() == 1 and card.locator('a,script,iframe,ol svg,h3 svg').count() == 0; btn('Save to my recipes').click(); p.wait_for_timeout(1000)
    assert p.evaluate('window.__bad') is None and ev("(m=>m.cat===''&&m.url===''&&m.id!==1&&!('servings'in m)&&m.aiRecipe===undefined&&m.ingredients.length===2)(meals.at(-1))"), ev('meals.at(-1)')
    p.reload(); p.wait_for_timeout(1500); assert count() == n + 2 and p.evaluate('window.__bad') is None
    # a very long recipe: the sheet warns, the link still works; an empty one opens too
    import random; random.seed(1); words = lambda k: ' '.join(''.join(random.choice('abcdefghijklmnop') for _ in range(6)) for _ in range(k))
    ev("(()=>{Object.assign(meals[0],{name:'Huge',ingredients:%s,instructions:%s,notes:''});persist()})()" % (json.dumps([words(6) for _ in range(40)]), json.dumps([{'type': 'step', 'text': words(40)} for _ in range(30)])))
    p.evaluate(STUB); view(); p.locator('#recipeViewer .recipe-more').click(); p.wait_for_timeout(300); btn('Share recipe').click(); p.wait_for_timeout(500); assert 'some apps may cut the link off' in sheet.inner_text(); shot('5-long'); p.locator('.more-option-row', has_text='Send a link').click(); p.wait_for_timeout(500)
    huge = p.evaluate('__shared.pop().url'); print(name, 'link sizes', len(link), len(huge)); go(huge); body = p.locator('.shared-recipe-body'); assert card.locator('li').count() == 70
    body.evaluate('e=>e.scrollTo(0,1e6)'); assert card.locator('li').last.is_visible() and btn('Save to my recipes').is_visible(); btn('Not now').click(); p.wait_for_timeout(400)
    go(base + '?shared=1#' + pack({'v': 1, 'n': 'Just a name'})); assert 'No ingredients.' in card.inner_text() and 'No steps.' in card.inner_text(); btn('Not now').click(); p.wait_for_timeout(400)
    # iPhone's Safari: Copy for the app
    p.add_init_script("Object.defineProperty(navigator,'standalone',{configurable:true,value:false});Object.defineProperty(navigator,'maxTouchPoints',{configurable:true,value:5});" + STUB)
    go(link); assert 'Paste text' in card.inner_text(); shot('6-iphone'); btn('Copy for the app').click(); p.wait_for_timeout(300); got = p.evaluate('__clip'); assert got == link, got[:80]; assert card.count() == 1
    btn('Save here').click(); p.wait_for_timeout(900); assert count() == n + 3
    errors[:] = [e for e in errors if 'sessionStorage' not in e]; assert not errors, errors  # about:blank between visits has no storage
    c.close(); print('PASS', name)


def newcomer(b, base, name):
    """Someone whose first contact with the app is the link: the recipe waits in setup, and setup still runs."""
    c = b.new_context(viewport={'width': 360, 'height': 800}, service_workers='block'); p = c.new_page(); errors = []; p.on('pageerror', lambda e: errors.append(str(e)))
    link = base + '/' + name + '?shared=1#' + pack({'v': 1, 'n': 'Friend soup', 's': '4', 'i': ['1 onion', '2 cups broth'], 'd': ['Simmer for 20 minutes.']})
    p.goto(link); p.wait_for_timeout(1500); assert p.locator('.shared-recipe').count() == 1; p.get_by_role('button', name='Save to my recipes').click(); p.wait_for_timeout(800)
    assert 'setup' in p.locator('#aiToast').inner_text() and p.locator('#onboardingWelcome').count() == 1 and p.locator('.shared-recipe').count() == 0; p.screenshot(path=str(OUT / (name.split('.')[0] + '-7-newcomer.png')))
    click = lambda t: (p.get_by_role('button', name=t, exact=True).click(), p.wait_for_timeout(300)); click('Get started')
    p.locator('.setup-pick', has_text='pick my own').click(); p.wait_for_timeout(200); click('Next'); p.screenshot(path=str(OUT / (name.split('.')[0] + '-8-setup.png'))); print(p.locator('#onboardingWelcome').inner_text()[:500])
    for _ in range(6):
        if not p.locator('#onboardingWelcome').count(): break
        p.locator('.onboarding-nav button').last.click(); p.wait_for_timeout(700)
    names = p.evaluate("(()=>{for(let i=0;i<localStorage.length;i++){const k=localStorage.key(i);if(k.endsWith('mealRotationDataV1'))return JSON.parse(localStorage.getItem(k)).meals.map(m=>m.name)}})()")
    assert p.locator('#onboardingWelcome').count() == 0 and 'Friend soup' in names and not errors, (names, errors); c.close(); print('PASS newcomer', name)


if __name__ == '__main__':
    import subprocess, time
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        s = subprocess.Popen([sys.executable, '-m', 'http.server', '8977', '-d', str(Path(__file__).parents[1])], stdout=-3, stderr=-3); time.sleep(1)
        try:
            for n in ('index.html', 'meal-rotation-test.html'): run(b, n); newcomer(b, 'http://localhost:8977', n)
        finally: s.terminate()
        b.close()
