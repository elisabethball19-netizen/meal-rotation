"""v1012 (D25): the two leftover copies from old one-time updates go away when the app opens; every other saved record stays exactly as it was.
Run: python3 -m http.server 8765, then python3 tests/v1012_old_safety_copies_browser.py [file]. BACKUP=<a backup file> also checks a real library (never commit one)."""
import json, os, sys
from playwright.sync_api import sync_playwright
BASE = os.environ.get('BASE', 'http://localhost:8765'); FILES = sys.argv[1:] or ['index.html', 'meal-rotation-test.html']
COPIES = ['mealRotationFractionMigrationBackupV2', 'mealRotationStepLinksBackupV1']


def run(b, file):
    pre = '' if file == 'index.html' else 'mealRotationTestSandboxV1:'; errors = []
    p = b.new_context(service_workers='block').new_page(); p.on('pageerror', lambda e: errors.append(str(e)))
    read = lambda: p.evaluate("pre=>{const o={};for(let i=0;i<localStorage.length;i++){const k=localStorage.key(i);if(k.startsWith(pre+'mealRotation'))o[k.slice(pre.length)]=localStorage.getItem(k)}return o}", pre)
    put = lambda s: p.evaluate("([pre,s])=>{for(const [k,v]of Object.entries(s))localStorage.setItem(pre+k,v)}", [pre, s])
    def opened(): p.goto(BASE + '/' + file); p.wait_for_timeout(1200)
    p.goto(BASE + '/README.md')
    if os.environ.get('BACKUP'): put(json.load(open(os.environ['BACKUP']))['storage'])
    else: put({'mealRotationDataV1': json.dumps({'cats': ['Dinners'], 'active': 'Dinners', 'meals': [{'id': 1, 'name': 'Stew', 'cat': 'Dinners', 'ingredients': ['1/2 cup beans'], 'ingredientStepLinks': [{'step': 's', 'ingredients': ['i']}]}]})})
    opened(); first = read()
    if not os.environ.get('BACKUP'): assert COPIES[1] in first, 'the opening that runs the update keeps its copy'
    p.goto(BASE + '/README.md'); before = read(); before.setdefault(COPIES[0], '{"a":"b"}'); put({COPIES[0]: before[COPIES[0]]})
    opened(); after = read(); assert not set(COPIES) & set(after), (set(COPIES) & set(after), {k: v[:40] for k, v in after.items() if 'Fraction' in k or 'StepLinksReset' in k})
    a, c = json.loads(before['mealRotationDataV1']), json.loads(after['mealRotationDataV1']); diff = [(x.get('name'), {k for k in {*x, *y} if x.get(k) != y.get(k)}) for x, y in zip(a['meals'], c['meals']) if x != y][:5]; assert a['meals'] == c['meals'] if os.environ.get('BACKUP') else [(m['name'], m['ingredients']) for m in a['meals']] == [(m['name'], m['ingredients']) for m in c['meals']], diff  # a brand-new record also gets its usual fields filled in
    assert a['cats'] == c['cats'] and c['meals']
    lost = set(before) - set(after) - set(COPIES); assert not lost, lost
    assert json.loads(before.get('mealRotationPlansV1', '{}')).get('plans') == json.loads(after.get('mealRotationPlansV1', '{}')).get('plans') and p.locator('#mealDataRecovery, #mealSaveWarning').count() == 0
    size = lambda s: sum(len(k) + len(v) for k, v in s.items()); assert not errors, errors
    print('PASS', file, len(c['meals']), 'recipes,', size(before), '->', size(after))


with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
    for f in FILES: run(b, f)
    b.close()
