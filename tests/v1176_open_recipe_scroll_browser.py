"""S425: a recipe opened on the Recipes page (in a group and on All recipes) slides into view: the middle of the free part of the page, or its top at
the top when it is taller; one that shows in full, and closing, never scroll. The tapped row stays put while an open one above it closes.
Both app files at 360px and 412px. Run: python3 tests/v1176_open_recipe_scroll_browser.py [picture folder]"""
import json
import sys
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright
args = sys.argv[1:]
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
SPOT = '''id=>{const r=document.querySelector('#list .master-category-meal[data-meal-id="'+id+'"]'),q=r.getBoundingClientRect(),foot=[...document.querySelectorAll('#mealBottomNav,.add-meal-floating')].filter(x=>x.offsetHeight).map(x=>x.getBoundingClientRect().top),
 heads=[document.querySelector('#list .master-categories-heading'),r.closest('.master-group-section')?.querySelector(':scope>.master-group-section-toggle'),r.closest('.master-category-card')?.querySelector(':scope>.master-category-header'),document.querySelector('#topQuickBar.show')].filter(Boolean).filter(h=>h.getBoundingClientRect().top<200).map(h=>h.getBoundingClientRect().bottom);
 return {open:r.querySelector('.group-recipe-toggle').getAttribute('aria-expanded'),top:Math.round(q.top),bottom:Math.round(q.bottom),ceil:Math.round(Math.max(0,...heads.filter(b=>b<innerHeight/2))),floor:Math.round(Math.min(...foot)),y:Math.round(scrollY),end:scrollY>=document.documentElement.scrollHeight-innerHeight-2}}'''


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

    def do_GET(self):  # the test app keeps its code private, so its copy gets one way in
        if not self.path.startswith('/meal-rotation-test.html'): return super().do_GET()
        a = 'function validateBackupCore(d){'; src = (ROOT / 'meal-rotation-test.html').read_text(); assert src.count(a) == 1
        body = src.replace(a, 'window.inApp=(src,arg)=>{const r=eval(src);return typeof r==="function"?r(arg):r};' + a).encode()
        self.send_response(200); self.send_header('Content-Type', 'text/html; charset=utf-8'); self.send_header('Content-Length', str(len(body))); self.end_headers(); self.wfile.write(body)


def run(b, base, name, width, height, motion):
    test = name != 'index.html'; errors, bad = [], []
    c = b.new_context(viewport={'width': width, 'height': height}, device_scale_factor=2, is_mobile=True, has_touch=True, service_workers='block', timezone_id='America/Boise', reduced_motion=motion)
    p = c.new_page(); p.set_default_timeout(5000); p.on('pageerror', lambda e: errors.append(str(e)))
    if test: c.add_init_script("for(const [k,v] of Object.entries(%s))if(localStorage.getItem('mealRotationTestSandboxV1:'+k)===null)localStorage.setItem('mealRotationTestSandboxV1:'+k,v)" % json.dumps(run.sample))
    p.goto(base + name); wait = p.wait_for_timeout; wait(900)
    ev = (lambda code, arg=None: p.evaluate('([s,a])=>inApp(s,a)', [code, arg])) if test else p.evaluate
    if not test: ev('()=>{quickStartSampleWeek()}'); wait(1000); run.sample = ev('captureBackupStorage()')
    if p.get_by_text('Not now', exact=True).count(): p.get_by_text('Not now', exact=True).first.click()
    G, _ = ev(SEED); p.evaluate('scrollTo(0,0)'); p.locator('#mealBottomNav').get_by_role('button', name='Recipes', exact=True).tap(); wait(500)
    rest = 900 if motion == 'no-preference' else 350
    tap = lambda i: (p.locator(f'#list .master-category-meal[data-meal-id="{i}"] .group-recipe-toggle').first.evaluate('e=>e.click()'), wait(rest))
    spot = lambda i: ev(SPOT, i)

    def check(label, good, *info):
        print(' ', 'ok  ' if good else 'FAIL', label, *info)
        if not good: bad.append(label)

    def fits(label, i, before):
        s = spot(i); full = s['top'] >= s['ceil'] - 1 and s['bottom'] <= s['floor'] + 1; tall = s['bottom'] - s['top'] > s['floor'] - s['ceil'] - 16 and s['ceil'] - 1 <= s['top'] <= s['ceil'] + 60
        check(label, s['open'] == 'true' and (full or tall), before, s); return s

    def series(where, put):
        for at, edge in ((height - 130, 'low'), (height // 2, 'middle'), (170, 'high')):
            i, after = put(at); wait(300); before = spot(i)['top']; tap(i); fits(f'{where}, {edge}', i, before)
            y = spot(i)['y']; tap(i); s = spot(i); check(f'{where}, {edge}: closing stays', s['open'] == 'false' and (s['y'] == y or s['end']), y, s['y'])
            tap(i); ev("([i,at])=>scrollBy({top:document.querySelector('#list .master-category-meal[data-meal-id=\"'+i+'\"]').getBoundingClientRect().top-at,behavior:'instant'})", [after, at]); wait(300)
            before = spot(after)['top']; tap(after); fits(f'{where}, {edge}: the next one while the first is open', after, before); check(f'{where}, {edge}: one open at a time', p.locator('#list .group-recipe-expanded').count() == 1); tap(after)
    group = lambda s, n: lambda at: (ev(PAGE, [G if s == 'rotation' else 'Snacky', 'rotation' if s == 'rotation' else 'all']), wait(250), ev(PLACE, [G, s, n, at]) if s == 'rotation' else ev('''([n,at])=>{const r=[...document.querySelectorAll('.master-category-card[data-category="Snacky"] .master-category-meal')];scrollTo(0,scrollY+r[n].getBoundingClientRect().top-at);return [r[n].dataset.mealId,r[n+1].dataset.mealId]}''', [n, at]))[2]
    series('Regulars', group('rotation', 8)); series('a plain group', group('plain', 9))
    # one that already shows in full doesn't move the page
    i, _ = group('rotation', 8)(230); wait(300); y = spot(i)['y']; tap(i); s = spot(i); check('one in full view stays put', s['bottom'] > s['floor'] or s['y'] == y, y, s)
    if args and not test and width == 412 and motion == 'reduce':
        i, _ = group('rotation', 8)(height - 130); wait(300); p.screenshot(path=args[0] + '/recipe-before.png'); tap(i); p.screenshot(path=args[0] + '/recipe-after.png')
    p.locator('.recipes-tabs [data-recipes-tab=all]').evaluate('e=>e.click()'); wait(600)
    series('All recipes', lambda at: ev('''at=>{const r=[...document.querySelectorAll('.all-recipes-row')];scrollTo(0,scrollY+r[15].getBoundingClientRect().top-at);return [r[15].dataset.mealId,r[16].dataset.mealId]}''', at))
    check('no errors', not errors, errors); c.close(); print(name, width, motion, 'PASS' if not bad else f'{len(bad)} FAILED'); return bad


if __name__ == '__main__':
    srv = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(ROOT))); threading.Thread(target=srv.serve_forever, daemon=True).start(); failed = []
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=CHROME)
        for name in ('index.html', 'meal-rotation-test.html'):
            for size in ((412, 760, 'reduce'), (360, 640, 'reduce'), (360, 640, 'no-preference')): failed += run(b, f'http://127.0.0.1:{srv.server_port}/', name, *size)
        b.close()
    print('ALL PASS' if not failed else f'{len(failed)} FAILED'); sys.exit(bool(failed))
