"""v805 (O21): the test app stays fast when the site's storage holds many keys, and its key list stays correct.

Both apps share one site storage, so the test app's key enumeration sees every key of both apps.
Before v805 each testStorage.key(i) rebuilt the whole filtered list, so a full read was quadratic:
with 300 extra keys per app a render took about 25 s here. This test seeds that case.
"""
import json, time
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT = Path(__file__).resolve().parents[1]
PREFIX = 'mealRotationTestSandboxV1:'
CATS = ['Chicken', 'Beef', 'Soup', 'Pasta', 'Sides', 'Weekend']
HOOK = b'window.v805={render:()=>render(),persist:()=>persist(),capture:()=>captureBackupStorage(),meals:()=>meals.length};\n'
ANCHOR = b'mealPersistence.showRecovery({normalize:normalizeImportedBackup'


def recipe(i):
    return dict(id=i, name=f'Recipe number {i} with a fairly long name', cat=CATS[i % len(CATS)], rotation=i % 3 == 0,
                ingredients=[f'{k + 1} tsp spice {k}' for k in range(12)],
                instructions=[{'type': 'step', 'text': f'Step {k}: mix the spices.'} for k in range(6)])


def seed(prefix):
    plan = dict(id='original', name='Dinner', weekdayCategories={d: [c] for d, c in zip(['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'], CATS)},
                weekdayMealOverrides={}, weekdayRecipeFilters={}, pinnedCats=[])
    out = {prefix + 'mealRotationDataV1': json.dumps(dict(cats=CATS, active='Chicken', meals=[recipe(i) for i in range(1, 451)])),
           prefix + 'mealRotationPlansV1': json.dumps(dict(plans=[plan], activeId='original')),
           prefix + 'mealRotationTutorialStageV1': 'done',
           prefix + 'mealRotationRecipeViewPrefsV1': json.dumps({'keepScreenAwake': False})}
    for k in range(300):
        out[f'{prefix}mealRotationLastTopMealIdsV1:x{k}'] = '[]'
    return out


def main():
    s = {**seed(''), **seed(PREFIX), 'unrelated-sentinel': 'keep'}
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
        ctx = b.new_context(viewport={'width': 360, 'height': 800}, is_mobile=True, has_touch=True, service_workers='block')
        p = ctx.new_page(); errors = []; p.on('pageerror', lambda e: errors.append(str(e)))
        p.add_init_script('if(!sessionStorage.seeded){for(const [k,v]of Object.entries(' + json.dumps(s) + '))localStorage.setItem(k,v);sessionStorage.seeded="yes"}')

        def route(r):
            path = r.request.url.split('http://v805.test/', 1)[-1].split('?')[0]; f = ROOT / path
            if not f.is_file(): r.fulfill(status=404, body=''); return
            body = f.read_bytes()
            if path == 'meal-rotation-test.html':
                assert body.count(ANCHOR) == 1; body = body.replace(ANCHOR, HOOK + ANCHOR, 1)
            r.fulfill(status=200, body=body, content_type='text/javascript' if f.suffix == '.js' else 'text/css' if f.suffix == '.css' else 'text/html')
        p.route('http://v805.test/**', route)
        t = time.time(); p.goto('http://v805.test/meal-rotation-test.html'); p.wait_for_function('window.v805&&v805.meals()>=450')
        load = time.time() - t
        ms = p.evaluate('()=>{const t=performance.now();v805.render();return performance.now()-t}')
        assert load < 8 and ms < 2000, (load, ms)
        # key list: complete, prefix-only, and kept correct after a key is added and removed
        n = p.evaluate("()=>{let c=0;for(let i=0;i<testStorage.length;i++)if(testStorage.key(i))c++;return c}")
        native = p.evaluate("()=>Object.keys(localStorage).filter(k=>k.startsWith('" + PREFIX + "')).length")
        assert n == native, (n, native)
        p.evaluate("()=>testStorage.setItem('v805Probe','1')")
        assert p.evaluate("()=>[...Array(testStorage.length).keys()].map(i=>testStorage.key(i)).includes('v805Probe')")
        assert p.evaluate("()=>localStorage.getItem('" + PREFIX + "v805Probe')") == '1'
        p.evaluate("()=>testStorage.setItem('v805Probe','2')")
        assert p.evaluate("()=>testStorage.length") == native + 1
        p.evaluate("()=>testStorage.removeItem('v805Probe')")
        assert p.evaluate("()=>[...Array(testStorage.length).keys()].map(i=>testStorage.key(i)).includes('v805Probe')") is False
        # a save lands in the test storage only, and the working app's data and unrelated keys are untouched
        before = p.evaluate("()=>localStorage.getItem('mealRotationDataV1')")
        p.evaluate('()=>v805.persist()')
        assert p.evaluate("()=>localStorage.getItem('mealRotationDataV1')") == before
        assert p.evaluate("()=>localStorage.getItem('unrelated-sentinel')") == 'keep'
        captured = p.evaluate('()=>Object.keys(v805.capture())')
        assert 'mealRotationDataV1' in captured and not any(k.startswith(PREFIX) for k in captured)
        p.reload(); p.wait_for_function('window.v805&&v805.meals()>=450')
        assert not errors, errors
        b.close()
    print('v805 test storage speed: PASS (load %.1fs, render %dms)' % (load, ms))


if __name__ == '__main__':
    main()
