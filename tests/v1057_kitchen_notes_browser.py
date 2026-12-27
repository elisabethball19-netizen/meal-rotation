"""O48: the Kitchen notes tab on the Recipes page, both app files at 360px: the six ready-made ones, reading, editing, tables, deleting, adding, holding to move, search,
opening from a recipe, a pasted chart made into a table, Undo and Redo, Back, unsaved changes, backups, and that a note is never counted as a recipe.
Run: python3 tests/v1057_kitchen_notes_browser.py [folder for screenshots]"""
import json
import sys
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT = Path(__file__).resolve().parents[1]
SHOTS = Path(sys.argv[1]) if len(sys.argv) > 1 else None
CHROME = next((p for p in ('/opt/pw-browsers/chromium', '/usr/bin/chromium') if Path(p).is_file()), None)
KEY = 'mealRotationKitchenNotesV1'
TEMPS = ['Internal temperature Time'] + ['%d°F (%.1f°C)%s' % (f, (f - 32) / 1.8, t) for f, t in ((150, '3 minutes'), (153, '1.3 minutes'), (154, '1 minute'), (155, '49.5 seconds'), (156, '39.2 seconds'), (162, '9.6 seconds'))]


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

    def do_GET(self):  # the test app keeps its code private, so its copy gets one way in
        if not self.path.startswith('/meal-rotation-test.html'): return super().do_GET()
        a = 'function validateBackupCore(d){'; src = (ROOT / 'meal-rotation-test.html').read_text(); assert src.count(a) == 1
        body = src.replace(a, 'window.inApp=(src,arg)=>{const r=eval(src);return typeof r==="function"?r(arg):r};' + a).encode()
        self.send_response(200); self.send_header('Content-Type', 'text/html; charset=utf-8'); self.send_header('Content-Length', str(len(body))); self.end_headers(); self.wfile.write(body)


def run(b, base, name):
    test = name != 'index.html'; errors = []
    c = b.new_context(viewport={'width': 360, 'height': 740}, is_mobile=True, has_touch=True, service_workers='block', timezone_id='America/Boise', device_scale_factor=2 if SHOTS else 1)
    p = c.new_page(); p.set_default_timeout(5000); p.on('pageerror', lambda e: errors.append(str(e)))
    if test: c.add_init_script("for(const [k,v] of Object.entries(%s))if(localStorage.getItem('mealRotationTestSandboxV1:'+k)===null)localStorage.setItem('mealRotationTestSandboxV1:'+k,v)" % json.dumps(run.sample))
    p.goto(base + name); wait = p.wait_for_timeout; wait(900)
    ev = (lambda code, arg=None: p.evaluate('([s,a])=>inApp(s,a)', [code, arg])) if test else p.evaluate
    shot = lambda n: SHOTS and not test and (wait(250), p.screenshot(path=str(SHOTS / (n + '.png'))))
    if not test: ev('()=>{quickStartSampleWeek()}'); wait(1000); run.sample = ev('captureBackupStorage()')
    if p.get_by_text('Not now', exact=True).count(): p.get_by_text('Not now', exact=True).first.click()
    ev('steps=>{meals.push({id:id++,name:"Chicken Internal Temps",cat:"",rotation:false,recipeStatus:"up-next",prep:"",cook:"",total:"",url:"",ingredients:[],instructions:steps});persist()}', TEMPS)
    stored = lambda: ev("()=>(typeof testStorage==='undefined'?localStorage:testStorage).getItem('%s')" % KEY)
    titles = lambda: ev('()=>kitchenNotes().map(n=>n.title)')
    rows = lambda: p.locator('.kitchen-note-list .kitchen-note-row strong').all_inner_texts()
    button = lambda label: p.get_by_role('button', name=label, exact=True).last
    toast = lambda: p.locator('.serving-undo-toast .toast-undo').click()
    depth = lambda: ev('()=>groupDialogStack.length')
    open_note = lambda t: (p.locator('.kitchen-note-list .kitchen-note-row', has_text=t).tap(), wait(350))
    p.locator('#mealBottomNav').get_by_role('button', name='Recipes', exact=True).tap(); wait(500)

    touch = c.new_cdp_session(p)
    def swipe():  # a real finger starting on the table moves a long note to its end
        room = "e=>e.scrollHeight-e.clientHeight-e.scrollTop"; body = p.locator('.kitchen-note-body'); send = lambda kind, y: touch.send('Input.dispatchTouchEvent', {'type': kind, 'touchPoints': [] if kind == 'touchEnd' else [{'x': 150, 'y': y}]})
        for _ in range(5):
            if body.evaluate(room) <= 1: return
            was = body.evaluate('e=>e.scrollTop'); assert p.evaluate("()=>!!document.elementFromPoint(150,600).closest('.kitchen-note-table')") or was
            send('touchStart', 600)
            for y in range(570, 290, -30): send('touchMove', y); wait(16)
            send('touchEnd', 300); wait(300); assert body.evaluate('e=>e.scrollTop') > was, 'the note scrolls'
        assert body.evaluate(room) <= 1
    # ready-made notes, not saved until something changes
    tab = lambda name: (p.locator('.recipes-tabs').get_by_role('tab', name=name, exact=True).tap(), wait(400))
    assert p.locator('.add-recipe-fab').get_attribute('aria-label') == 'Add a recipe' and not p.locator('.kitchen-note-list').count(); tab('Kitchen notes')
    starters = rows(); assert len(starters) == 7 and stored() is None, starters
    assert p.locator('.add-recipe-fab').count() == 1 and p.locator('.add-recipe-fab').get_attribute('aria-label') == 'Add a note'
    tab('All recipes'); assert p.locator('.add-recipe-fab').get_attribute('aria-label') == 'Add a recipe'; tab('Kitchen notes')
    shot('1-tab')
    for t in starters:
        open_note(t); assert p.locator('.kitchen-note-table tbody tr').count() > 3
        wide = p.evaluate("()=>{const w=document.querySelector('.kitchen-note-table-wrap');return w.scrollWidth-w.clientWidth}"); assert wide <= 0, (t, 'table fits', wide)
        shot('2-' + t.split()[0].strip(',')); parts = p.locator('.kitchen-note-body').evaluate("e=>[...e.children].map(x=>x.matches('.kitchen-note-table-wrap')?'table':/^(Sources?|Tips):/.test(x.textContent)?'source':'text')"); assert parts in (['text', 'table', 'source'], ['table', 'source']), (t, parts)
        swipe(); shot('2b-' + t.split()[0].strip(',')); p.go_back(); wait(350); assert not p.locator('.kitchen-note-sheet').count()
    assert not ev('showTop'), 'Back only closes the note'

    # edit, unsaved question, save, Undo, Redo
    open_note('Oven'); button('Edit note').tap(); wait(500); shot('3-edit')
    p.locator('[data-note-title]').fill('Oven temps'); p.go_back(); wait(400); assert p.get_by_text('Save changes before closing?').count(); button('Cancel').tap(); wait(300)
    assert p.locator('.kitchen-note-editor').count() and p.locator('[data-note-title]').input_value() == 'Oven temps'
    p.locator('[data-at="0:0"]').fill('225°F'); button('Delete column Old recipes say').tap(); wait(200); toast(); wait(200); assert p.locator('.kitchen-note-cell-head').count() == 3
    button('Delete column Old recipes say').tap(); wait(150); button('Delete row 9').tap(); wait(150); button('Save note').tap(); wait(600)
    assert p.locator('.kitchen-note-sheet .kitchen-note-table tbody tr').count() == 8 and p.locator('.kitchen-note-sheet th').count() == 2, 'back to the note'
    p.go_back(); wait(350); assert 'Oven temps' in rows() and len(json.loads(stored())) == 7
    p.locator('#undo').click(); wait(300); assert 'Oven temperatures' in rows() and stored() is None; p.locator('#redo').click(); wait(300); assert 'Oven temps' in rows()
    open_note('Oven temps'); button('Edit note').tap(); wait(400); p.locator('[data-note-title]').fill('Nope'); button('Cancel').tap(); wait(300); button('No').tap(); wait(400); assert 'Oven temps' in rows() and not p.locator('.kitchen-note-editor').count()

    # a new note whose lines become a table
    assert not p.locator('.master-layout-toggle').count(); button('Add a note').tap(); wait(500); shot('4-add'); assert p.locator('.kitchen-note-editor').count(), 'the + opens a new note at once'; button('Save note').tap(); wait(150); assert p.get_by_text('Give the note a name.').count()
    p.locator('[data-note-title]').fill('Egg times'); area = p.locator('.kitchen-note-textarea'); area.fill('Start in boiling water.'); assert not p.locator('.kitchen-note-split').is_visible()
    area.fill('Start in boiling water.\nSoft: 6 minutes\nJammy: 8 minutes\nHard: 11 minutes\nhttps://example.com/eggs'); p.locator('.kitchen-note-split').tap(); wait(250)
    assert p.locator('.kitchen-note-cell').count() == 8 and area.input_value() == 'Start in boiling water.\nhttps://example.com/eggs'
    p.locator('[data-at="2:1"]').press('Enter'); wait(150); p.keyboard.type('Poached'); button('Save note').tap(); wait(600); shot('5-new')
    assert p.locator('.kitchen-note-sheet tbody tr').count() == 4 and p.locator('.kitchen-note-sheet a').get_attribute('href') == 'https://example.com/eggs'
    p.go_back(); wait(350); assert rows()[0] == 'Egg times'

    # keyboard up (a low window): a finger that starts on any box scrolls the editor, a tap types there, and new lines at the end stay in view
    open_note('Cooking rice'); button('Edit note').tap(); wait(500); p.locator('[data-at="0:1"]').tap(); p.set_viewport_size({'width': 360, 'height': 430}); wait(400); shot('5b-keyboard')
    form = p.locator('.kitchen-note-editor .group-edit-body'); top = lambda: form.evaluate('e=>e.scrollTop'); view = form.bounding_box()
    def finger(x, y0, y1):
        send = lambda kind, y: touch.send('Input.dispatchTouchEvent', {'type': kind, 'touchPoints': [] if kind == 'touchEnd' else [{'x': x, 'y': y}]}); send('touchStart', y0)
        for i in range(1, 11): send('touchMove', y0 + (y1 - y0) * i / 10); wait(16)
        send('touchEnd', y1); wait(300)
    for sel in ('[data-at="4:1"]', '[data-at="head:0"]', '.kitchen-note-textarea', '[data-note-title]'):
        p.evaluate("s=>document.querySelector('.kitchen-note-editor '+s).scrollIntoView({block:'center'})", sel); wait(150); r = p.locator('.kitchen-note-editor ' + sel).bounding_box(); y = r['y'] + r['height'] / 2
        was = top(); finger(r['x'] + 25, y, y - 90); down = top(); assert down > was + 40, (sel, was, down); finger(r['x'] + 25, y, y + 90); assert top() < down - 40, sel
    p.locator('[data-at="3:1"]').tap(); assert p.evaluate("()=>document.activeElement.dataset.at") == '3:1'
    area.evaluate("e=>{e.focus();e.setSelectionRange(e.value.length,e.value.length)}")
    for _ in range(8): p.keyboard.press('Enter'); p.keyboard.type('more')
    r = area.bounding_box(); assert r['y'] + r['height'] <= view['y'] + view['height'] + 1 and area.evaluate('e=>e.scrollHeight<=e.clientHeight+1'), (r, view)
    p.set_viewport_size({'width': 360, 'height': 740}); wait(300); button('Cancel').tap(); wait(300); button('No').tap(); wait(400)

    # hold and drag; a swipe or a tap moves nothing
    box = p.locator('.kitchen-note-list')
    def drag(frm, to, hold=700, stop=False):
        box.evaluate("e=>scrollTo(0,scrollY+e.getBoundingClientRect().top-150)"); wait(150); r = box.locator('.kitchen-note-row'); a, z = r.nth(frm).bounding_box(), r.nth(to).bounding_box(); x = 120; y0, y1 = a['y'] + 20, z['y'] + z['height'] - 6
        send = lambda kind, y: touch.send('Input.dispatchTouchEvent', {'type': kind, 'touchPoints': [] if kind == 'touchEnd' else [{'x': x, 'y': y}]})
        send('touchStart', y0); wait(hold)
        for i in range(1, 9): send('touchMove', y0 + (y1 - y0) * i / 8); wait(30)
        if stop: shot('6-drag')
        send('touchEnd', y1); wait(500)
    was = rows(); drag(0, 2, stop=True); now = rows(); assert now == [was[1], was[2], was[0]] + was[3:], now
    assert titles() == now and not p.locator('.kitchen-note-sheet').count() and not p.locator('.serving-undo-toast').count(), 'no pop-up after a move'; p.locator('#undo').click(); wait(300); assert rows() == was; p.locator('#redo').click(); wait(300); assert rows() == now; p.locator('#undo').click(); wait(300); assert rows() == was
    drag(0, 2, hold=50); assert titles() == was, 'a swipe scrolls'

    # delete, Undo, bring back
    open_note('Common'); button('Edit note').tap(); wait(400); button('Delete note').tap(); wait(500); assert 'Common substitutions' not in rows(); toast(); wait(300); assert 'Common substitutions' in rows()
    open_note('Common'); button('Edit note').tap(); wait(400); button('Delete note').tap(); wait(500)
    p.reload(); wait(900); assert 'Common substitutions' not in titles() and len(titles()) == 7, 'a deleted one stays deleted'
    if ev('showTop'): p.locator('#mealBottomNav').get_by_role('button', name='Recipes', exact=True).tap(); wait(400)
    button('More options for Kitchen notes').tap(); wait(350); shot('6b-more'); p.get_by_text('Bring back deleted ready-made notes').tap(); wait(500); assert titles()[-1] == 'Common substitutions' and not p.locator('.master-layout-toggle').count()

    # her chart pasted into a new note: one tap makes it a table; numbered lines too
    count = ev('()=>meals.length'); button('Add a note').tap(); wait(500); p.locator('[data-note-title]').fill('Chicken Internal Temps'); area.fill('\n'.join(TEMPS)); shot('7-paste'); p.locator('.kitchen-note-split').tap(); wait(250); shot('8-table')
    cell = lambda at: p.locator(f'[data-at="{at}"]').input_value()
    assert [cell('head:%d' % i) for i in range(3)] == ['Fahrenheit', 'Celsius', 'Time'] and [cell('1:%d' % i) for i in range(3)] == ['153°F', '67.2°C', '1.3 minutes']
    button('Save note').tap(); wait(600); p.go_back(); wait(350); assert ev('()=>meals.length') == count and titles()[0] == 'Chicken Internal Temps'
    ev("()=>{meals=meals.filter(m=>!m.name.startsWith('Chicken Int'));persist()}")
    open_note('Chicken Internal'); assert p.locator('.kitchen-note-sheet tbody tr').count() == 6; shot('9-chicken'); p.go_back(); wait(350)
    assert ev("()=>!JSON.stringify([meals,mealPlans]).includes('Internal Temps')&&!getGroceryContributions(true,'both').some(g=>/Internal/.test(g.mealName))"), 'never a recipe'

    # search: a note named like the search first, one that mentions it after the recipes
    find = p.get_by_label('Search recipes or notes', exact=True); find.fill('chicken'); wait(300); found = p.locator('.groups-search-results button.groups-search-result'); kinds = found.evaluate_all("l=>l.map(e=>e.dataset.kitchenNote?'note':e.dataset.group?'group':'meal')"); shot('10-search')
    first = kinds.index('note'); assert 'meal' not in kinds[:first] and kinds[-1] == 'note' and 'meal' in kinds, kinds
    p.locator('.groups-search-results .kitchen-note-result').first.tap(); wait(600); assert p.locator('.kitchen-note-sheet h3').inner_text() == 'Chicken Internal Temps'; p.go_back(); wait(400); assert not ev('showTop') and depth() == 0
    ev("()=>{groupsPageSearch='';renderList()}")
    ev("()=>{showTop=true;render();openMealSearch()}"); wait(300); p.get_by_label('Search meal names').fill('oven temps'); wait(200); p.locator('.kitchen-note-result').tap(); wait(600); assert p.locator('.kitchen-note-sheet').count(); p.go_back(); wait(400); assert not p.locator('.kitchen-note-sheet').count()

    # from a recipe, over it; the recipe stays
    ev("()=>{openRecipeViewer(meals.find(m=>m.ingredients?.length))}"); wait(600); ev('()=>{toggleRecipeHeaderCollapse(false)}'); wait(400); shot('11-recipe')
    for tips in (False, True):
        ev("on=>{document.querySelector('.recipe-tips').hidden=!on}", tips); edges = p.locator('.recipe-viewer-bar>.recipe-toolbar-icon:visible').evaluate_all('l=>l.map(e=>e.getBoundingClientRect()).map(r=>[r.left,r.right,r.top]).sort((a,b)=>a[0]-b[0])')
        assert len(edges) == 7 + tips and all(x[1] <= y[0] + .5 and x[2] == y[2] for x, y in zip(edges, edges[1:])) and edges[-1][1] <= 360, edges
    p.locator('.recipe-kitchen-notes').tap(); wait(400); shot('12-list'); p.get_by_text('Chicken Internal Temps', exact=True).last.tap(); wait(600); shot('13-over-recipe'); assert p.locator('.kitchen-note-sheet').count(); swipe(); assert p.locator('.kitchen-note-sheet').count()
    p.go_back(); wait(500); p.locator('.recipe-kitchen-notes').tap(); wait(400); p.get_by_text('Safe cooking temperatures', exact=True).last.tap(); wait(600); assert p.locator('.kitchen-note-body').evaluate('e=>e.scrollHeight>e.clientHeight+20'); swipe()
    p.go_back(); wait(500); assert p.locator('#recipeViewer').count() and not p.locator('.kitchen-note-sheet').count(); p.locator('.recipe-kitchen-notes').tap(); wait(400); p.go_back(); wait(500); assert p.locator('#recipeViewer').count()
    p.locator('.recipe-kitchen-notes').tap(); wait(400); p.get_by_text('Oven temps', exact=True).last.tap(); wait(600); button('Edit note').tap(); wait(600); p.locator('[data-note-title]').fill('Oven'); button('Save note').tap(); wait(800); assert p.locator('.kitchen-note-sheet h3').inner_text() == 'Oven' and p.locator('#recipeViewer').count()
    p.go_back(); wait(500); p.go_back(); wait(600); assert not p.locator('#recipeViewer').count()

    # backup: saved and restored with the notes; one from before notes has the ready-made ones; a damaged one is refused
    data = ev('captureBackupStorage()'); assert json.loads(data[KEY])[0]['title'] == 'Chicken Internal Temps'; ev('()=>{writeKitchenNotes([])}'); assert titles() == [], 'all deleted stays empty'
    ev("()=>{showTop=false;setMasterCategoriesView(true);setRecipesTab('notes');render()}"); wait(300); assert p.get_by_text('No kitchen notes yet. Tap the + to add one.').is_visible()
    ev('()=>{syncKitchenNotesButton()}'); ev('d=>{restoreBackupStorage(d)}', data); assert titles()[0] == 'Chicken Internal Temps'
    for damaged in ('{}', '[{"id":"a"}]', '[{"id":"a","title":"a","text":"","table":{"head":["x"],"rows":[["1","2"]]}}]', 'x'):
        assert ev('d=>{try{validateBackupStorage(d);return false}catch(e){return true}}', {**data, KEY: damaged}), damaged
    ev('d=>{restoreBackupStorage(d)}', {k: v for k, v in data.items() if k != KEY}); assert titles() == starters
    # short units, also in a list saved with the older wording, but not in a note she edited; the whole word still finds them
    texts = ev('()=>JSON.stringify(KITCHEN_STARTER_NOTES.map(n=>[n.text,n.table]))'); assert not any(w in texts for w in ('spoon', 'ounce', 'pound', 'quart', 'gallon', 'liter')) and '16 tbsp, 8 fl oz' in texts and '3.8 L' in texts
    old = "()=>{const l=JSON.parse(JSON.stringify(KITCHEN_STARTER_NOTES));for(const n of [l[2],l[4]])n.table.rows[0][0]='1 tablespoon';l[4].updatedAt='2026-12-27T04:00:00.000Z';writeKitchenNotes(l.reverse())}"
    ev(old); assert ev("()=>['starter-measures','starter-swaps'].map(i=>kitchenNotes().find(n=>n.id===i).table.rows[0][0])") == ['1 tbsp', '1 tablespoon'] and titles() == starters[::-1]
    assert all(ev("q=>kitchenNoteHits(q).text.some(n=>n.id==='starter-measures')", q) for q in ('tablespoon', 'quarts', 'tbsp', 'liter'))
    ev('d=>{restoreBackupStorage(d)}', {k: v for k, v in data.items() if k != KEY})
    # the note added later: in a list saved before it, once, last; deleted it stays gone, also after other changes; bring it back; Undo
    key = "(typeof testStorage==='undefined'?localStorage:testStorage)"; late = 'Slow cooker, Instant Pot and stovetop times'
    ev("()=>{%s.setItem('%s',JSON.stringify([{id:'mine',title:'Mine',text:'x',updatedAt:'2026-12-27T04:00:00.000Z'},KITCHEN_STARTER_NOTES[3]]))}" % (key, KEY)); assert titles() == ['Mine', 'Oven temperatures', late]
    ev("()=>{commitKitchenNotes(kitchenNotes().reverse())}"); assert titles() == [late, 'Oven temperatures', 'Mine']
    ev("()=>{commitKitchenNotes(kitchenNotes().filter(n=>n.id!=='starter-methods'))}"); assert titles() == ['Oven temperatures', 'Mine']; ev("()=>{commitKitchenNotes(kitchenNotes().reverse())}"); assert titles() == ['Mine', 'Oven temperatures']
    ev('d=>{restoreBackupStorage(d)}', ev('captureBackupStorage()')); assert late not in titles() and ev("()=>kitchenStartersGone().length") == 6 and not ev("()=>kitchenNoteHits('slow cooker').title.length")
    ev("()=>{commitKitchenNotes([...kitchenNotes(),...kitchenStartersGone()])}"); assert titles().count(late) == 1 and len(titles()) == 8
    ev('d=>{restoreBackupStorage(d)}', {k: v for k, v in data.items() if k != KEY})
    # the line splitter
    split = lambda s: ev('s=>{const r=kitchenNoteTable(s);return r&&[r.text,r.table.head,r.table.rows]}', s)
    assert split('a\tb\nc\td') == ['', ['', ''], [['a', 'b'], ['c', 'd']]] and split('| A | B |\n|---|---|\n| 1 | 2 |') == ['', ['A', 'B'], [['1', '2']]]
    assert split('145-150°F (63-66°C) – 9 min\n165°F (74°C)0 sec')[2][0] == ['145-150°F', '63-66°C', '9 min'] and split('1 cup = 240 ml\nhi\n1 tbsp = 15 ml')[0] == 'hi'
    assert split('1. 150°F (65.6°C)3 minutes\n2. 153°F (67.2°C)1.3 minutes')[2][1] == ['153°F', '67.2°C', '1.3 minutes']
    assert split('Mix the flour.\nBake until brown.') is None and split('') is None and split('See http://a.b/c: d\nSee http://a.b/c: e') is None
    # long and odd words stay inside the screen and are only text
    ev("()=>{writeKitchenNotes([{id:'x',title:'Supercalifragilisticexpialidocious<b>'.repeat(3),text:'<img src=x onerror=alert(1)>'+'w'.repeat(200),table:{head:['','',''],rows:[['W'.repeat(60),'b','c']]}}]);showTop=false;setMasterCategoriesView(true);setRecipesTab('notes');render()}"); wait(300)
    assert p.evaluate('document.documentElement.scrollWidth') <= 360; ev("()=>{openKitchenNote('x')}"); wait(350); assert not p.locator('.kitchen-note-sheet img').count() and p.evaluate("()=>{const e=document.querySelector('.kitchen-note-body');return e.scrollWidth<=e.clientWidth}")
    assert not errors, errors; c.close(); print('PASS', name)


server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(ROOT))); threading.Thread(target=server.serve_forever, daemon=True).start()
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
    for n in ('index.html', 'meal-rotation-test.html'): run(b, f'http://127.0.0.1:{server.server_port}/', n)
    b.close()
