"""S411 (v1156): What's in my fridge tells the AI what is always at home: the items turned off in the Master grocery list.
Both app files: turned off is sent and turned on is not (also after a flip), written and From websites, water and pan juices left out, names for the same thing once,
the old wording when nothing is turned off, the other Ask AI jobs unchanged, and the real button on the Ask AI page.
S412 (v1157): Out of an ingredient sends the same list without what she is out of (ticked or typed), and stays short enough for the link.   Run: python3 tests/v1156_fridge_on_hand_browser.py"""
import json, os, threading
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse
from playwright.sync_api import sync_playwright
ROOT = Path(__file__).resolve().parents[1]
src = (ROOT / 'tests/v1002_open_add_recipes_browser.py').read_text(); scope = {'__file__': __file__, 'json': json}
exec(src[src.index('import json'):src.index('def run(')], scope); Quiet = scope['Quiet']
LINE = 'Always at home, so use any of these freely'


def run(b, base, name, sample):
    errors = []
    c = b.new_context(viewport={'width': 360, 'height': 740}, is_mobile=True, has_touch=True, service_workers='block'); p = c.new_page(); p.set_default_timeout(6000); p.on('pageerror', lambda e: errors.append(str(e)))
    if sample: c.add_init_script("for(const [k,v] of Object.entries(%s))if(localStorage.getItem('mealRotationTestSandboxV1:'+k)===null)localStorage.setItem('mealRotationTestSandboxV1:'+k,v)" % json.dumps(sample))
    p.goto(base + name); p.wait_for_timeout(900); test = name != 'index.html'
    ev = (lambda code, arg=None: p.evaluate('([s,a])=>inApp(s,a)', [code.replace('localStorage', 'testStorage'), arg])) if test else p.evaluate
    if not test: ev('quickStartSampleWeek()'); p.wait_for_timeout(1200); sample = ev('captureBackupStorage()')
    no = p.get_by_text('Not now', exact=True)
    if no.count(): no.first.click()
    ev("""()=>{const m=meals.find(x=>!x.temporaryMeal&&x.ingredients?.length);m.ingredients=['1 tsp salt','2 tbsp olive oil','1 tbsp soy sauce','1 tsp ground cumin','1/2 tsp cumin','2 cups water','1 lb chicken thighs','1 cup coconut water','1/2 cup reserved pasta water'];syncIngredientMaster()}""")
    flip = lambda keys, on: ev("([keys,on])=>{const s=readIngredientMaster(),items={...s.items};for(const k of keys||Object.keys(items)){if(!items[k])throw Error('no item '+k);items[k]={...items[k],on}}saveIngredientMaster({version:1,rules:10,items})}", [keys, on])
    ask = lambda web=False, job='fridge': ev("([job,web])=>buildAiJobRequest(job,{input:'eggs, rice',web})", [job, web])
    home = lambda text: next(l for l in text.split('\n') if l.startswith(LINE)).split(': ', 1)[1].rstrip('.').split(', ')

    # nothing turned off: as before
    flip(None, True)
    for web in (False, True):
        r = ask(web); assert 'pantry staples are fine' in r and LINE not in r and 'buy' not in r, r
    others = {j: ask(False, j) for j in ('write', 'suggest')}

    # turned off = at home; turned on = not
    flip(['salt', 'olive oil', 'soy sauce', 'cumin', 'ground cumin', 'water', 'coconut water', 'reserved pasta water'], False)
    for web in (False, True):
        r = ask(web); got = home(r); assert sorted(g.replace('ground ', '') for g in got) == ['coconut water', 'cumin', 'olive oil', 'salt', 'soy sauce'], got
        assert 'What I have: eggs, rice\n\n' + LINE in r and 'pantry staples' not in r and 'still have to buy' in r, r
    flip(['soy sauce'], True); assert 'soy sauce' not in home(ask()) and 'olive oil' in home(ask())
    assert others == {j: ask(False, j) for j in others}, 'other jobs unchanged'

    # no list yet
    bare = ev("()=>{const raw=localStorage.getItem(INGREDIENT_MASTER_KEY);localStorage.removeItem(INGREDIENT_MASTER_KEY);const r=buildAiJobRequest('fridge',{input:'eggs'});localStorage.setItem(INGREDIENT_MASTER_KEY,raw);return r}")
    assert LINE not in bare and 'pantry staples are fine' in bare and LINE in ask()

    # the real button sends it
    p.evaluate("()=>{window.opened=[];window.open=u=>{window.opened.push(String(u));return null}}")
    ev("()=>{localStorage.setItem(AI_FEATURES_KEY,'on');setAiPending(null);showTop=true;allMealsActive=false;groceryTabActive=false;aiTabActive=true;aiOpenCard='fridge';editId=null;render()}"); p.wait_for_timeout(350)
    card = p.locator('[data-ai-card="fridge"]'); card.locator('textarea').fill('eggs, rice'); before = ev('localStorage.getItem(INGREDIENT_MASTER_KEY)')
    ev("()=>{window.s411=null;const real=copyAskAiText;copyAskAiText=async t=>{window.s411=t;return true}}")
    card.get_by_role('button', name='Open in').tap(); p.wait_for_timeout(400)
    text = p.evaluate('window.s411'); n = p.evaluate('window.opened.length'); assert text == ask() and n == 1, p.evaluate('window.opened.map(u=>u.slice(0,80))')
    q = parse_qs(urlparse(p.evaluate('window.opened[0]')).query).get('q', [None])[0]; assert q in (None, text)
    assert ev('localStorage.getItem(INGREDIENT_MASTER_KEY)') == before, 'the list itself is untouched'
    # S412: Out of an ingredient
    flip(['soy sauce'], False); HOME = 'What I have at home, besides the other ingredients in this recipe: '
    out = lambda gone: ev("gone=>buildAiJobRequest('out',{recipe:meals.find(x=>x.ingredients?.[0]==='1 tsp salt'),missing:gone.join(' and '),gone})", gone)
    r = out(['1 tbsp soy sauce', 'cumin']); got = r.split(HOME)[1].rstrip('.').split(', ')
    assert sorted(got) == ['coconut water', 'olive oil', 'salt'] and 'from what I have at home (listed at the end)' in r and 'substitute for each' in r, r
    assert 'olive oil' not in out(['2 tbsp olive oil']).split(HOME)[1]
    flip(None, True); r = out(['cumin']); assert "I'm likely to have at home" in r and HOME not in r and 'listed at the end' not in r, r
    flip(['salt', 'olive oil', 'soy sauce', 'cumin', 'ground cumin'], False)
    p.evaluate("()=>{window.opened=[]}"); ev("()=>{const m=meals.find(x=>x.ingredients?.[0]==='1 tsp salt');openAiJobDialog('out',m)}"); p.wait_for_timeout(400)
    dlg = p.get_by_role('dialog').last; dlg.locator('.ai-out-row', has_text='soy sauce').tap(); dlg.locator('textarea,input[type=text],input:not([type])').last.fill('salt, cumin')
    dlg.get_by_role('button', name='Open in').tap(); p.wait_for_timeout(400); sent = parse_qs(urlparse(p.evaluate('window.opened[0]')).query)['q'][0]
    assert sent.split(HOME)[1] == 'olive oil.', sent
    # a very long list is cut from its least used end so the link still carries the request
    ev("()=>{window.s412=ingredientMasterScan;const base=ingredientMasterScan(),store=readIngredientMaster(),items={...store.items};for(let i=0;i<400;i++){const k='kitchen thing number '+i;items[k]={on:false,label:k};base.set(k,{label:k,recipes:new Set(i<5?[1,2,3]:[1]),lines:new Map()})}saveIngredientMaster({version:1,rules:10,items});ingredientMasterScan=()=>base}")
    r = out(['cumin']); assert 'kitchen thing number 4' in r and r.count('kitchen thing') < 400 and ev('t=>encodeURIComponent(t).length', r) <= 5900
    ev("()=>{ingredientMasterScan=window.s412}")
    assert not errors, errors
    c.close(); print('PASS', name, 'S411 | length', len(text), 'filled in by link' if q else 'pasted', flush=True); return sample


if __name__ == '__main__':
    server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(ROOT))); threading.Thread(target=server.serve_forever, daemon=True).start()
    path = next((x for x in ('/usr/bin/chromium', '/opt/pw-browsers/chromium') if os.path.exists(x)), None)
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=path, args=['--no-sandbox']); s = None
        for n in ('index.html', 'meal-rotation-test.html'): s = run(b, f'http://127.0.0.1:{server.server_port}/', n, s)
        b.close()
