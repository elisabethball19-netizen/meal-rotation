"""S337: moving or copying meals to a group shows the usual message at the top, with Undo; Undo and Redo (the icons, the slim bar's icons and the
message's Undo) leave the page where it was, with the same sections open, on Recipes (Groups, All recipes), Meals, Next week and Groceries.
Every drawn frame after the tap is recorded. Both app files, about 500 recipes, real taps. Run: python3 tests/v1080_undo_stays_browser.py (shots in /tmp/v1080)"""
import json
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT = Path(__file__).resolve().parents[1]
OUT = Path('/tmp/v1080'); OUT.mkdir(exist_ok=True)
CHROME = next((p for p in ('/opt/pw-browsers/chromium', '/usr/bin/chromium') if Path(p).is_file()), None)
SEED = '''()=>{const gs=cats.filter(c=>groupHasStatuses(c));for(let i=0;i<480;i++)meals.push({id:id++,name:'Meal '+i+(i%3?'':' with a very long name that wraps over two lines'),cat:gs[i%gs.length],rotation:i%4<2,prep:10,cook:20,total:30,url:'',ingredients:['1 egg'],instructions:['Mix']});
 for(let k=0;k<14;k++){cats.push('Extra '+k);meals.push({id:id++,name:'E'+k,cat:'Extra '+k,rotation:true,prep:'',cook:'',total:'',url:'',ingredients:['1 egg'],instructions:['Mix']})}persist()}'''


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

    def do_GET(self):  # the test app keeps its code private, so its copy gets one way in
        if not self.path.startswith('/meal-rotation-test.html'): return super().do_GET()
        a = 'function validateBackupCore(d){'; src = (ROOT / 'meal-rotation-test.html').read_text(); assert src.count(a) == 1
        body = src.replace(a, 'window.inApp=(src,arg)=>{const r=eval(src);return typeof r==="function"?r(arg):r};' + a).encode()
        self.send_response(200); self.send_header('Content-Type', 'text/html; charset=utf-8'); self.send_header('Content-Length', str(len(body))); self.end_headers(); self.wfile.write(body)


def run(b, base, name):
    test = name != 'index.html'; errors, bad = [], []
    c = b.new_context(viewport={'width': 360, 'height': 740}, is_mobile=True, has_touch=True, service_workers='block', timezone_id='America/Boise')
    p = c.new_page(); p.set_default_timeout(5000); p.on('pageerror', lambda e: errors.append(str(e))); wait = p.wait_for_timeout
    if test: c.add_init_script("for(const [k,v] of Object.entries(%s))if(localStorage.getItem('mealRotationTestSandboxV1:'+k)===null)localStorage.setItem('mealRotationTestSandboxV1:'+k,v)" % json.dumps(run.sample))
    p.goto(base + name); wait(900); ev = (lambda code, arg=None: p.evaluate('([s,a])=>inApp(s,a)', [code, arg])) if test else p.evaluate
    if not test: ev('()=>{quickStartSampleWeek()}'); wait(1000); run.sample = ev('captureBackupStorage()')
    if p.get_by_text('Not now', exact=True).count(): p.get_by_text('Not now', exact=True).first.click()
    ev(SEED); ev("()=>{for(let i=0;i<48;i++)meals.push({id:id++,name:'Loose '+String(i).padStart(2,'0')+(i%4?'':' with a very long name that wraps over two lines'),cat:'',rotation:false,prep:'',cook:'',total:'',url:'',ingredients:['1 egg'],instructions:['Mix']});persist()}")
    nav = lambda label: (p.locator('#mealBottomNav').get_by_role('button', name=label, exact=True).tap(), wait(600)); nav('Recipes'); toast = p.locator('.serving-undo-toast')
    ROW = lambda i: f'#list [data-group-section=unassigned] .unassigned-row[data-meal-id="{i}"]'
    ev("()=>{for(const k of ['weekly','other','ai','clipped'])setGroupPageSectionOpen(k,k==='weekly');setGroupPageSectionOpen('unassigned',true);renderList()}"); wait(300)
    ids = ev("()=>meals.filter(m=>m.cat==='').map(m=>String(m.id))"); shape = lambda: ev("()=>[...document.querySelectorAll('#list [aria-expanded]:not(.group-recipe-toggle)')].map(e=>e.getAttribute('aria-expanded')).join()")

    def act(label, sel, tap, off=2):  # what is on screen stays put in every frame
        want = p.evaluate("s=>s?Math.round(document.querySelector(s).getBoundingClientRect().top):Math.round(scrollY)", sel); open_ = shape()
        p.evaluate("""s=>{window.F=[];const mine=F,t0=performance.now(),look=()=>{if(F!==mine)return;const e=s&&document.querySelector(s),v=s?(e?Math.round(e.getBoundingClientRect().top):null):Math.round(scrollY);if(F.at(-1)!==v)F.push(v);if(performance.now()-t0<1300)frame()},
          frame=()=>requestAnimationFrame(()=>{const c=new MessageChannel();c.port1.onmessage=look;c.port2.postMessage(0)});frame()}""", sel)
        tap(); wait(900); seen = p.evaluate('F'); ok = all(v is not None and abs(v - want) <= off for v in seen) and shape() == open_
        print(' ', 'ok  ' if ok else 'JUMP', label, 'was', want, 'drawn', seen[:6], '' if shape() == open_ else 'SECTIONS CHANGED'); ok or bad.append(label)

    def move(picks, group='Extra 3'):
        for i in picks: p.locator(ROW(i) + ' input').evaluate('e=>e.click()')
        wait(150); p.locator('[data-group-section=unassigned] .unassigned-move').evaluate('e=>e.click()'); wait(400)
        p.locator('.recipe-bulk-dialog label', has_text=group).first.evaluate("e=>(e.querySelector('input')||e).click()"); wait(150); p.get_by_label('Confirm meal groups').last.evaluate('e=>e.click()'); wait(600)
    place = lambda i, at=350: (p.evaluate("([s,at])=>scrollTo(0,scrollY+document.querySelector(s).getBoundingClientRect().top-at)", [ROW(i), at]), wait(300))
    icon = lambda which: ev("w=>{document.getElementById(w).click()}", which)
    cat = lambda i: ev("i=>meals.find(m=>String(m.id)===i).cat", i)

    # the message: at the top, Undo and X, and its Undo puts the meal back without moving the page
    place(ids[20]); move([ids[22]]); assert cat(ids[22]) == 'Extra 3' and toast.count() == 1 and toast.locator('span').first.inner_text() == 'Moved 1 meal to Extra 3', toast.all_inner_texts()
    b_ = toast.bounding_box(); assert b_['y'] < 60 and b_['x'] >= 0 and b_['x'] + b_['width'] <= 360 and toast.get_by_text('Undo').count() == 1 and toast.get_by_label('Dismiss').count() == 1, b_
    p.screenshot(path=str(OUT / (name.split('.')[0] + '-moved.png'))); act("the message's Undo", ROW(ids[20]), lambda: toast.get_by_text('Undo').tap()); assert cat(ids[22]) == '' and toast.count() == 0
    act('Redo', ROW(ids[20]), lambda: icon('redo')); assert cat(ids[22]) == 'Extra 3'; act('Undo', ROW(ids[20]), lambda: icon('undo')); assert cat(ids[22]) == ''
    place(ids[20]); move([ids[2], ids[3], ids[4]]); place(ids[20]); act('Undo, meals come back above the screen', ROW(ids[20]), lambda: icon('undo')); act('Redo of the same', ROW(ids[20]), lambda: icon('redo'))
    # her way: the slim bar that shows on scrolling up  (the test app's own banner lies over it)
    if toast.count(): toast.get_by_label('Dismiss').tap()
    p.evaluate('scrollBy(0,60)'); wait(200); p.evaluate('scrollBy(0,-40)'); wait(400); bar = p.locator('#topQuickBar.show [data-quick=undo]'); assert bar.count() == 1; act("the slim bar's Undo", ROW(ids[20]), (lambda: bar.evaluate('e=>e.click()')) if test else bar.tap); assert cat(ids[2]) == ''

    # a selection inside a group; the find-recipes window, which takes meals from two groups at once
    ev("()=>{const g=cats.find(c=>groupHasStatuses(c)&&c!=='Snacky');window.G=g;masterExpandedCategories.clear();masterExpandedCategories.add(g);setMasterRecipeSectionOpen(g,'rotation',true);renderList()}"); wait(300)
    inside = ev("()=>[...document.querySelectorAll('#list .master-category-card[data-category=\"'+CSS.escape(window.G)+'\"] .master-recipe-section[data-recipe-section=rotation] .master-category-meal')].map(r=>r.dataset.mealId)")
    IN = lambda i: f'#list .master-category-meal[data-meal-id="{i}"]'; p.evaluate("s=>scrollTo(0,scrollY+document.querySelector(s).getBoundingClientRect().top-350)", IN(inside[12])); wait(300)
    p.locator(IN(inside[14]) + ' input[type=checkbox]').first.evaluate('e=>e.click()'); wait(500); ev('()=>{openRecipeBulkGroups()}'); wait(400)
    p.locator('.recipe-bulk-dialog label', has_text='Extra 5').first.evaluate("e=>(e.querySelector('input')||e).click()"); wait(150); p.get_by_label('Confirm meal groups').last.evaluate('e=>e.click()'); wait(900)
    assert toast.count() == 1 and 'to Extra 5' in toast.inner_text() and ev('recipeBulkMode') is False and ev('showTop') is False, toast.all_inner_texts(); text = toast.locator('span').first.inner_text()
    act('Undo after a selection (' + text + ')', IN(inside[12]), lambda: toast.get_by_text('Undo').tap()); assert ev("i=>sharedRecipeMembers(meals.find(m=>String(m.id)===i)).map(m=>m.cat).join()===window.G", inside[14])

    two = [ids[6], ev("()=>String(meals.find(m=>m.cat==='Extra 7').id)"), ev("()=>String(meals.find(m=>m.cat==='Extra 8').id)")]; names = ev("ids=>ids.map(i=>meals.find(m=>String(m.id)===i).name)", two); was = [cat(i) for i in two]
    ev("()=>{openFindRecipesForGroup('Extra 9')}"); wait(400); f = p.locator('.find-recipes-dialog'); f.locator('.find-recipes-search-btn').evaluate('e=>e.click()')
    for n in names: f.locator('input[type=search]').fill(n); wait(150); f.locator('label', has=p.get_by_text(n)).locator('visible=true').first.locator('input').evaluate('e=>e.click()')
    f.get_by_role('button', name='Move 3', exact=True).evaluate('e=>e.click()'); wait(700); assert [cat(i) for i in two] == ['Extra 9'] * 3 and 'Moved 3 recipes to Extra 9' in toast.inner_text(), toast.all_inner_texts()
    toast.get_by_text('Undo').tap(); wait(600); assert [cat(i) for i in two] == was, 'one Undo puts all three back'

    # All recipes, Meals, Next week and Groceries: a change made there, undone and redone
    fav = "()=>{const m=meals.find(m=>m.name==='Meal 7');toggleRecipeFavorite(m)}"
    ev("()=>{setRecipesTab('all');renderList({readOnly:true})}"); wait(400); p.evaluate('scrollTo(0,3000)'); wait(300); ev(fav); wait(500); p.evaluate('scrollTo(0,3000)'); wait(300)
    act('All recipes, Undo', None, lambda: icon('undo'), 30); act('All recipes, Redo', None, lambda: icon('redo'), 30); ev("()=>{setRecipesTab('groups')}")
    for page in ('Meals', 'Next week', 'Groceries'):
        nav('Meals' if page == 'Next week' else page)
        if page == 'Next week': p.get_by_text('Next week', exact=True).first.tap(); wait(600)
        ev(fav); wait(500); p.evaluate('scrollTo(0,260)'); wait(300); assert p.evaluate('scrollY') > 100, page
        act(page + ', Undo', None, lambda: icon('undo')); act(page + ', Redo', None, lambda: icon('redo'))
    p.evaluate('scrollTo(0,0)'); wait(200); act('at the top it stays at the top', None, lambda: icon('undo'))
    assert not errors, errors
    c.close(); assert not bad, (name, bad); print('PASS', name)


server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(ROOT))); threading.Thread(target=server.serve_forever, daemon=True).start()
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
    for n in ('index.html', 'meal-rotation-test.html'): run(b, f'http://127.0.0.1:{server.server_port}/', n)
    b.close()
