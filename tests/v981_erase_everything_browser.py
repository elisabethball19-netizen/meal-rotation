"""v981 (S279): Settings > Backups > Erase everything and start over. Both app files at 360px, the real files with real saved data.
Cancel, Go back, phone Back and Undo leave everything alone; the backup download restores; the erase asks again without a backup, takes every
one of this app's records (old names, the meals handed to Today, kept pictures and safety copies) and nothing of Task Planner's or the other
app file's; first-time setup shows and stays after a reload; a second open copy lets go of the old recipes; a failed erase says so.
Run: python3 tests/v981_erase_everything_browser.py [index.html|meal-rotation-test.html] (360px shots in /tmp/v981)"""
import json
import sys
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT = Path(__file__).resolve().parents[1]
OUT = Path('/tmp/v981'); OUT.mkdir(exist_ok=True)
SANDBOX = 'mealRotationTestSandboxV1:'
WELCOME = 'Dinner, planned for you.'


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a): pass


def core(n):
    meal = lambda i: {'id': i, 'name': 'Old soup %d with a very long name that wraps onto lines' % i, 'cat': 'Soup' if i % 2 else 'Rice', 'rotation': True, 'ingredients': ['2 cups broth'], 'instructions': ['Cook.']}
    return json.dumps({'cats': ['Soup', 'Rice'], 'active': 'Soup', 'meals': [meal(i) for i in range(1, n + 1)]})


def run(b, base, name):
    tag = name.split('.')[0]; test = name != 'index.html'; pre = SANDBOX if test else ''; errors = []
    # what must survive: Task Planner, Today, the other app file, and food on its way to Task Planner
    keep = {'taskPlannerDataV1': '{"tasks":[1]}', 'taskPlannerTodayV1': 'x', pre + 'sharedHandoffV1:tripFoodAdds': '{"app":"meal-rotation","version":1,"adds":[]}',
            ('' if test else SANDBOX) + 'mealRotationDataV1': core(3), ('' if test else SANDBOX) + 'mealRotationPlansV1': '[]', ('' if test else SANDBOX) + 'mrLastActiveV1': '5'}
    gone = {pre + 'mealRotationSomeForgottenV1': 'x', pre + 'mealRotationLastTopMealIdsV1:abc': '[]', pre + 'mrMasterButtonHintV1': '1', pre + 'mrDisplaySectionV1': '"cards"'}

    def context(n=0, extra=None):
        c = b.new_context(viewport={'width': 360, 'height': 780}, device_scale_factor=2, accept_downloads=True, service_workers='block'); c.set_default_timeout(6000)
        seed = {**keep, **gone, **(extra or {})}
        if n: seed[pre + 'mealRotationDataV1'] = core(n)
        p = c.new_page(); p.goto(base + '/manifest.webmanifest'); p.evaluate('d=>{for(const k in d)window.localStorage.setItem(k,d[k])}', seed); p.close(); return c

    def page(c):
        p = c.new_page(); p.on('pageerror', lambda e: errors.append(str(e))); p.goto(base + '/' + name); p.wait_for_timeout(1300); return p
    get = lambda p, k: p.evaluate('k=>window.localStorage.getItem(k)', pre + k)
    names = lambda p: [m['name'] for m in json.loads(get(p, 'mealRotationDataV1') or '{"meals":[]}')['meals'] if not m.get('leftoversCard')]
    keys = lambda p: p.evaluate('()=>Object.keys(window.localStorage)')
    btn = lambda p, n: p.get_by_role('button', name=n, exact=True).last
    pops = lambda p: p.locator('.erase-dialog').count()
    welcome = lambda p: p.get_by_role('heading', name=WELCOME).count() == 1

    def settings(p):
        btn(p, 'Settings and backups').click(); p.wait_for_timeout(300); p.locator('#settingsPanel summary', has_text='Backups').click(); p.wait_for_timeout(250)

    def back(p): p.evaluate('()=>window.history.back()'); p.wait_for_timeout(500)

    # nothing is erased by backing out, whichever way
    c = context(12); p = page(c); assert len(names(p)) == 12 and not welcome(p), (names(p), p.locator('body').inner_text()[:300]); other = page(c); p.bring_to_front()
    p.evaluate("""t=>new Promise((ok,no)=>{const r=indexedDB.open(t?'meal-rotation-recipesage-safety-test':'meal-rotation-recipesage-safety',1);r.onupgradeneeded=()=>r.result.createObjectStore('backups');r.onsuccess=()=>{r.result.close();ok()};r.onerror=no})""", test)
    settings(p); erase = btn(p, 'Erase everything and start over'); erase.scroll_into_view_if_needed(); p.screenshot(path=OUT / (tag + '-settings.png'))
    before = get(p, 'mealRotationDataV1')
    erase.click(); p.wait_for_timeout(300); p.screenshot(path=OUT / (tag + '-ask.png')); assert 'your 12 recipes,' in p.locator('.erase-dialog').inner_text()
    btn(p, 'Cancel').click(); p.wait_for_timeout(400); assert not pops(p) and p.locator('#settingsPanel').is_visible()
    erase.click(); back(p); assert not pops(p) and p.locator('#settingsPanel').is_visible()
    erase.click(); btn(p, 'Erase everything').click(); p.wait_for_timeout(300); assert pops(p) == 2; p.screenshot(path=OUT / (tag + '-again.png'))
    back(p); assert pops(p) == 1; btn(p, 'Erase everything').click(); p.wait_for_timeout(200); btn(p, 'Go back').click(); p.wait_for_timeout(400); assert pops(p) == 1
    assert get(p, 'mealRotationDataV1') == before
    # the backup leaves the window open and erases nothing; after it, one tap erases
    with p.expect_download() as got: btn(p, 'Save a backup first').click()
    file = OUT / (tag + '-backup.json'); got.value.save_as(file); p.wait_for_timeout(300); assert len(json.loads(file.read_text())['meals']) == 13
    assert pops(p) == 1 and p.get_by_text('check that the backup is in your Downloads').is_visible() and len(names(p)) == 12; p.screenshot(path=OUT / (tag + '-saved.png'))
    btn(p, 'Erase everything').click(); p.wait_for_timeout(2500)
    def fresh(p, why):
        assert welcome(p), why; assert not [n for n in names(p) if n.startswith('Old soup')], (why, names(p))
        left = keys(p); assert not [k for k in gone if k in left and 'LastActive' not in k], (why, left)
        assert all(p.evaluate('k=>window.localStorage.getItem(k)', k) == v for k, v in keep.items()), why
        assert 'Old soup' not in json.dumps(p.evaluate('p=>Object.entries(window.localStorage).filter(([k])=>k.startsWith("mealRotationTestSandboxV1:")===!!p&&!k.startsWith("taskPlanner"))', pre)), why
    fresh(p, 'erased'); p.screenshot(path=OUT / (tag + '-after.png'))
    dbs = p.evaluate('async()=>(await indexedDB.databases()).map(d=>d.name)'); assert not [d for d in dbs if 'safety' in d], dbs
    # the copy that was open the whole time went to setup too, and saves nothing back
    other.bring_to_front(); other.wait_for_timeout(1500); fresh(other, 'other copy'); other.reload(); other.wait_for_timeout(1300); fresh(other, 'other copy reloaded'); other.close()
    p.bring_to_front(); p.reload(); p.wait_for_timeout(1300); fresh(p, 'reloaded'); q = page(c); fresh(q, 'opened again'); q.close()
    undo = p.locator('#undo'); assert not undo.count() or not undo.is_visible() or undo.is_disabled()
    for _ in range(2): back(p)
    if name in p.url: fresh(p, 'after Back')
    # her own way back: the saved backup restores into the erased app
    p.goto(base + '/' + name); p.wait_for_timeout(1300); start = p.locator('#settings')
    if start.is_visible():
        settings(p)
        with p.expect_file_chooser() as pick: btn(p, 'Restore backup').click()
        pick.value.set_files(file); p.wait_for_timeout(2500); assert len(names(p)) == 12 and not welcome(p)
        print('  backup restored after the erase')
    c.close()

    # without a backup: asks again, then erases; one recipe reads right; the emptied app needs no second question
    c = context(1); p = page(c); settings(p); btn(p, 'Erase everything and start over').click(); assert 'your 1 recipe,' in p.locator('.erase-dialog').inner_text()
    btn(p, 'Erase everything').click(); btn(p, 'Erase without a backup').dblclick(); p.wait_for_timeout(2500); fresh(p, 'no backup'); c.close()
    # an unsaved change in Settings does not hold it up
    c = context(4); p = page(c); settings(p); p.evaluate("()=>[...document.querySelectorAll('#settingsPanel label')].find(x=>/last cooked/i.test(x.textContent)&&x.querySelector('input')).querySelector('input').click()"); p.wait_for_timeout(300)
    btn(p, 'Erase everything and start over').click(); btn(p, 'Erase everything').click(); btn(p, 'Erase without a backup').click(); p.wait_for_timeout(2500); fresh(p, 'dirty settings'); c.close()
    # the browser refuses to delete: it says so and saving stays off
    c = context(4); p = page(c); settings(p); p.evaluate("()=>{Storage.prototype.removeItem=()=>{throw Error('blocked')}}")
    btn(p, 'Erase everything and start over').click(); btn(p, 'Erase everything').click(); btn(p, 'Erase without a backup').click(); p.wait_for_timeout(1500)
    p.screenshot(path=OUT / (tag + '-failed.png')); assert p.locator('#mealDataRecovery').is_visible() and 'could not finish' in p.locator('#mealRecoveryStatus').inner_text() and len(names(p)) == 4, (p.locator('#mealRecoveryStatus').inner_text(), names(p)); c.close()
    assert not errors, errors
    print(name, 'ok')


if __name__ == '__main__':
    server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(ROOT))); threading.Thread(target=server.serve_forever, daemon=True).start()
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for f in sys.argv[1:] or ['index.html', 'meal-rotation-test.html']: run(b, 'http://127.0.0.1:%d' % server.server_port, f)
        b.close()
