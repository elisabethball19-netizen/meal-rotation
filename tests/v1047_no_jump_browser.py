"""S320: the page stays where it was when an edit, a delete, a move or a selection on the Recipes page closes. Both app files at 360px.
Every frame after the close is recorded: the recipe (or, once deleted, the one after it) may not be drawn anywhere else, not even for one frame.
Covers Edit recipe closed with Save, X, the phone's Back and Delete, from the card and from the recipe page; a selection that was scrolled and then
deleted, moved to another group, paused or ended with Back; and a keyboard that is still up (with the screen pushed up by it) as the window closes.
Run: python3 tests/v1047_no_jump_browser.py [index | --sample] (--sample: only the test app)"""
import json
import sys
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT = Path(__file__).resolve().parents[1]
CHROME = next((p for p in ('/opt/pw-browsers/chromium', '/usr/bin/chromium') if Path(p).is_file()), None)
SEED = '''()=>{const G=cats.find(c=>groupHasStatuses(c)),H=cats.filter(c=>groupHasStatuses(c))[1];
 for(let i=0;i<40;i++)meals.push({id:id++,name:'Meal '+String(i).padStart(2,'0')+(i%3?'':' with a very long name that wraps over two lines'),cat:G,rotation:i<20,prep:10,cook:20,total:30,url:'',ingredients:['1 egg','2 cups flour'],instructions:['Mix','Bake']});
 cats.push('Snacky');for(let i=0;i<25;i++)meals.push({id:id++,name:'Snack '+i,cat:'Snacky',rotation:true,prep:'',cook:'',total:'',url:'',ingredients:['1 egg'],instructions:['Mix']});
 {const box=typeof testStorage==='undefined'?localStorage:testStorage,v=JSON.parse(box.getItem(GROUP_ROTATION_KEY)||'{}');v[groupIdentity('Snacky',true)]=false;box.setItem(GROUP_ROTATION_KEY,JSON.stringify(v))}
 persist();window.G=G;window.H=H;setGroupPageSectionOpen('weekly',true);setGroupPageSectionOpen('other',true);return [G,H]}'''
PAGE = '''([g,s])=>{editId=null;openMasterCategories();masterExpandedCategories.clear();masterExpandedCategories.add(g);if(s!=='all'){setMasterRecipeSectionOpen(g,'rotation',s==='rotation');setMasterRecipeSectionOpen(g,'up-next',s==='up-next')}
 expandedGroupRecipe=null;renderList()}'''
PLACE = '''([g,s,n,at])=>{const rows=[...document.querySelectorAll('#list .master-category-card[data-category="'+CSS.escape(g)+'"] .master-recipe-section[data-recipe-section="'+s+'"] .master-category-meal')],i=n<0?rows.length+n:n;
 window.scrollTo(0,scrollY+rows[i].getBoundingClientRect().top-at);window.IDS=rows.map(r=>r.dataset.mealId);return [rows[i].dataset.mealId,(rows[i+1]||rows[i-1]).dataset.mealId]}'''
# what is on screen in each drawn frame once nothing covers the page; read after the app's own frame work (a timer right after the frame)
WATCH = '''id=>{window.SEEN=[];const t0=performance.now(),look=()=>{if(editId===null&&!recipeViewer&&!document.querySelector('[aria-modal=true]')){const r=document.querySelector('#list .master-category-meal[data-meal-id="'+id+'"]')?.getBoundingClientRect(),v=r?Math.round(r.top):null;if(SEEN.at(-1)!==v)SEEN.push(v)}
 if(performance.now()-t0<1100)frame()},frame=()=>requestAnimationFrame(()=>{const c=new MessageChannel();c.port1.onmessage=look;c.port2.postMessage(0)});frame()}'''
KEYBOARD = '''up=>{const vv=window.visualViewport;window.KB=up;if(!window.KBSET){window.KBSET=1;Object.defineProperty(vv,'height',{get:()=>innerHeight-(window.KB?300:0),configurable:true});Object.defineProperty(vv,'offsetTop',{get:()=>window.KB?170:0,configurable:true})}vv.dispatchEvent(new Event('resize'))}'''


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
    p = c.new_page(); p.set_default_timeout(5000); p.on('pageerror', lambda e: errors.append(str(e)))
    if test: c.add_init_script("for(const [k,v] of Object.entries(%s))if(localStorage.getItem('mealRotationTestSandboxV1:'+k)===null)localStorage.setItem('mealRotationTestSandboxV1:'+k,v)" % json.dumps(run.sample))
    p.goto(base + name); wait = p.wait_for_timeout; wait(900)
    ev = (lambda code, arg=None: p.evaluate('([s,a])=>inApp(s,a)', [code, arg])) if test else p.evaluate
    if not test: ev('()=>{quickStartSampleWeek()}'); wait(1000); run.sample = ev('captureBackupStorage()')
    if '--sample' in sys.argv and not test: c.close(); return
    if p.get_by_text('Not now', exact=True).count(): p.get_by_text('Not now', exact=True).first.click()
    G, H = ev(SEED); p.evaluate('scrollTo(0,0)'); p.locator('#mealBottomNav').get_by_role('button', name='Recipes', exact=True).tap(); wait(500)
    place = lambda *a: (ev(PAGE, list(a[:2])), wait(150), ev(PLACE, list(a)))[2]
    row = lambda i: p.locator(f'#list .master-category-meal[data-meal-id="{i}"]').first
    top = lambda i: ev("i=>Math.round(document.querySelector('#list .master-category-meal[data-meal-id=\"'+i+'\"]').getBoundingClientRect().top)", i)
    click = lambda sel: p.locator(sel).last.evaluate('e=>e.click()')

    def check(label, i, want, act, off=1):
        ev(WATCH, i); act(); wait(1200); seen = ev('SEEN'); ok = seen and all(y is not None and abs(y - want) <= off for y in seen)
        print(' ', 'ok  ' if ok else 'JUMP', label, 'expected', want, 'drawn', seen)
        if not ok: bad.append(label)

    def edit(group, section, n, at, how, via='card', keys=False):
        i, nxt = place(group, section, n, at); wait(150); r = row(i); r.locator('.group-recipe-toggle').evaluate('e=>e.click()'); wait(700); want = top(i)  # v1176: an opened recipe can slide into view first
        (r.locator('.master-category-meal-name') if via == 'recipe' else r.locator('.group-inline-actions button', has_text='Edit recipe')).first.evaluate('e=>e.click()'); wait(400)
        label = f'{section} #{n} at {at}: {via} {how}' + (' keyboard up' if keys else '')
        if via == 'recipe':
            ev('()=>{openViewedRecipeEditor()}'); wait(500)
            assert ev('editId') is not None, 'the editor opened from the recipe page'
            click('#save'); wait(500); check(label, i, want, lambda: p.go_back() if how == 'back' else ev('()=>{closeRecipeViewer()}')); return
        assert ev('editId') is not None
        if keys: p.locator('#name').focus(); ev(KEYBOARD, True); wait(100)
        done = lambda: keys and (wait(120), ev(KEYBOARD, False))
        if how == 'save': p.locator('#name').evaluate("e=>{e.value+=' x';e.dispatchEvent(new Event('input',{bubbles:true}))}"); check(label, i, want, lambda: (click('#save'), done()))
        elif how == 'cancel': check(label, i, want, lambda: (click('#cancel'), done()))
        elif how == 'back': check(label, i, want, p.go_back)
        else:  # the next recipe moves up to where the deleted one was; after the last one, the one before it stays put
            click('#delete'); wait(300); 
            if n < 0: last_delete(label, nxt)
            else: check(label, nxt, want, lambda: click('[aria-label="Confirm deletion"]'))
        assert ev('editId') is None and not ev('window.history.state?.mealRotationEditor||null'), label

    def last_delete(label, nxt):  # the group's end may be brought back into view, but at once: one place, on screen
        ev(WATCH, nxt); click('[aria-label="Confirm deletion"]'); wait(1200); seen = ev('SEEN'); ok = len(seen) == 1 and seen[0] is not None and -80 < seen[0] < 700
        print(' ', 'ok  ' if ok else 'JUMP', label, 'drawn', seen); ok or bad.append(label)

    def select(how):
        place(G, 'rotation', 1, 300); wait(150); ev("()=>{beginRecipeBulkGroup(window.G,null,'rotation')}"); wait(500)
        i, nxt = ev('()=>[IDS[12],IDS[13]]'); ev("i=>{window.scrollTo(0,scrollY+document.querySelector('#list .master-category-meal[data-meal-id=\"'+i+'\"]').getBoundingClientRect().top-350)}", i); wait(200)
        row(i).locator('input[type=checkbox]').first.evaluate('e=>e.click()'); wait(200); assert ev('recipeBulkIds.size') == 1
        above = ev('()=>IDS[11]'); want = top(above)
        if how == 'back': check('select, scroll, ' + how, above, want, p.go_back, 8)
        elif how == 'delete': ev('()=>{deleteBulkSelectedRecipes()}'); wait(400); check('select, scroll, ' + how, above, want, lambda: click('[aria-label="Confirm deletion"]'), 8)
        elif how == 'move': check('select, scroll, ' + how, above, want, lambda: ev("i=>{applyRecipeBulk([i],{},{bulkGroups:{add:true,remove:true,groups:['Snacky'],newGroups:[],sourceGroup:window.G}});if(recipeBulkMode)endRecipeBulk()}", i), 8)
        else: check('select, scroll, ' + how, above, want, lambda: ev('()=>{endRecipeBulk()}'), 8)  # 8: rows without their selection look can wrap a little differently
        assert ev('recipeBulkMode') is False and ev('showTop') is False and not ev('window.history.state?.mealRotationSelection||null'), 'still on Recipes, selection step gone'

    for how in ('save', 'cancel', 'back', 'delete'):
        edit(G, 'rotation', 8, 300, how); edit(G, 'up-next', 9, 120, how); edit('Snacky', 'all', 10, 300, how); edit(G, 'rotation', -1, 60, how)
    for how in ('close', 'back'): edit(G, 'rotation', 8, 300, how, 'recipe')
    for how in ('save', 'cancel'): edit(G, 'rotation', 8, 300, how, keys=True)
    for how in ('delete', 'move', 'end', 'back'): select(how)
    # a busy phone takes a Back step late, after the app has drawn the page
    ev('()=>{const back=window.history.back.bind(window.history);window.history.back=()=>setTimeout(back,150)}'); print('  slow phone:')
    for how in ('save', 'cancel', 'back', 'delete'): edit(G, 'rotation', 8, 300, how)
    edit(G, 'rotation', 8, 300, 'close', 'recipe')
    for how in ('delete', 'move', 'end'): select(how)
    wait(500); assert ev("window.history.scrollRestoration") == 'auto', 'other pages keep the browser\'s own way back'
    assert not errors, errors
    c.close(); assert not bad, (name, bad); print('PASS', name)


server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(ROOT))); threading.Thread(target=server.serve_forever, daemon=True).start()
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
    for n in ('index.html', 'meal-rotation-test.html'):
        if n == 'index.html' or sys.argv[1:2] != ['index']: run(b, f'http://127.0.0.1:{server.server_port}/', n)
    b.close()
