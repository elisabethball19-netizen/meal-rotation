"""S356: lists where you pick several things have round boxes that fill green, with a light green row; done, bought and yes/no boxes stay square.
Both app files at 360px. Run: python3 tests/v1103_round_picks_browser.py"""
import json, re, threading
from datetime import datetime, timezone
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT = Path(__file__).resolve().parents[1]
GREEN, TINT = 'rgb(63, 122, 92)', 'rgb(233, 244, 238)'


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

    def do_GET(self):  # the test app keeps its code private, so its copy gets one way in
        if not self.path.startswith('/meal-rotation-test.html'): return super().do_GET()
        a = 'function validateBackupCore(d){'; src = (ROOT / 'meal-rotation-test.html').read_text(); assert src.count(a) == 1
        body = src.replace(a, 'window.inApp=(src,arg)=>{const r=eval(src);return typeof r==="function"?r(arg):r};' + a).encode()
        self.send_response(200); self.send_header('Content-Type', 'text/html; charset=utf-8'); self.send_header('Content-Length', str(len(body))); self.end_headers(); self.wfile.write(body)


LOOK = '''e=>{const s=getComputedStyle(e);let r=e.closest(%s);return {round:s.borderTopLeftRadius==='50%%',size:e.offsetWidth+'x'+e.offsetHeight,fill:s.backgroundColor,on:e.checked,row:r&&getComputedStyle(r).backgroundColor}}'''


def run(b, base, name):
    test = name != 'index.html'; errors = []
    c = b.new_context(viewport={'width': 360, 'height': 740}, is_mobile=True, has_touch=True, service_workers='block', timezone_id='America/Boise')
    p = c.new_page(); p.set_default_timeout(6000); p.on('pageerror', lambda e: errors.append(str(e))); p.clock.install(time=datetime(2026, 12, 25, 19, tzinfo=timezone.utc))
    if test: c.add_init_script("for(const [k,v] of Object.entries(%s))if(localStorage.getItem('mealRotationTestSandboxV1:'+k)===null)localStorage.setItem('mealRotationTestSandboxV1:'+k,v)" % json.dumps(run.sample))
    p.goto(base + name); p.wait_for_timeout(900)
    ev = (lambda code: p.evaluate('s=>inApp(s)', code)) if test else p.evaluate
    if not test: ev('quickStartSampleWeek()'); p.wait_for_timeout(1200); run.sample = ev('captureBackupStorage()')
    no = p.get_by_text('Not now', exact=True)
    if no.count(): no.first.click()
    wait = lambda: p.wait_for_timeout(350)
    def look(box, row): return box.evaluate(LOOK % json.dumps(row))
    def picks(root, row, what):  # the first box: unticked is a white circle on a plain row, ticked is green on a light green row
        box = root.locator('input[type=checkbox]:not(.preference-switch):not(:disabled):visible').first
        for on in ([False, True] if not box.is_checked() else [True, False]):
            x = look(box, row); assert x['round'] and x['size'] == '20x20' and x['on'] is on and (x['fill'] == GREEN) is on and (x['row'] == TINT) is on, (what, x)
            box.click(); wait()
        assert p.evaluate('document.documentElement.scrollWidth<=innerWidth') and root.evaluate('e=>[...e.querySelectorAll("*")].every(x=>x.scrollWidth<=x.clientWidth+1||!["auto","scroll"].includes(getComputedStyle(x).overflowX))'), what + ' scrolls sideways'
    ev("()=>{const m=meals[0];for(const [i,n] of [[911,'Shrimp tacos'],[912,'Slow-cooker beef stew with root vegetables and a very long name that wraps']])meals.push({...JSON.parse(JSON.stringify(m)),id:i,name:n,cat:'',rotation:false});saveManualGroceryItems([{id:'t1',text:'Milk',checked:false}]);persist();renderList()}")
    dialog = lambda: p.locator('[role=dialog],[aria-modal=true]').last
    def close(): p.go_back(); wait(); assert not dialog().count()
    for js, row, what in [("openGroceryMerge(()=>{})", '.recipe-bulk-choice', 'Merge items'), ("openGrocerySection(null,()=>{})", '.recipe-bulk-choice', 'Section items'), ("openRecurringDayEditor('Monday')", '.recurring-group-row', "a day's groups"),
                          ("openScheduleMealDialog(meals[0])", '.schedule-day', 'Schedule'), ("openFindRecipesForGroup(cats[0])", '.recipe-bulk-choice', 'Add meals to a group')]:
        ev('()=>{%s}' % js); wait(); picks(dialog(), row, what); close()
    # radio buttons and switches keep their own look
    ev('()=>openScheduleMealDialog(meals[0])'); wait(); assert dialog().locator('input[type=radio]:checked').evaluate('e=>getComputedStyle(e).backgroundColor') != GREEN; close()
    ev('()=>openIngredientMaster()'); wait(); p.locator('.ingredient-master-cat-toggle').first.click(); wait(); assert dialog().locator('input.preference-switch').first.evaluate('e=>e.offsetWidth>e.offsetHeight')
    p.locator('.ingredient-master-select').click(); wait(); picks(dialog(), '.ingredient-master-row', 'Master grocery list')
    # S358: Select starts picking and becomes a green Done in the same spot, which ends it; so does Back, before it closes the window
    top = p.locator('.ingredient-master-select'); look2 = lambda: top.evaluate("e=>{const r=e.getBoundingClientRect(),w=e.firstChild;return [e.innerText,getComputedStyle(w).backgroundColor,Math.round(r.right),Math.round(r.y),r.height>=44,Math.round(w.getBoundingClientRect().right)]}")
    on = look2(); assert on[:2] == ['Done', GREEN] and on[4], on
    dialog().locator('.ingredient-master-pick').first.click(); top.click(); wait(); off = look2(); assert off[:2] == ['Select', 'rgba(0, 0, 0, 0)'] and off[2:] == on[2:] and not p.locator('.ingredient-master-pick').count() and p.locator('.ingredient-master-selbar').is_hidden(), (on, off)
    assert off[5] == round(p.locator('.ingredient-master-search').bounding_box()['x'] + p.locator('.ingredient-master-search').bounding_box()['width']) - 5, off  # S366: ends where the section switches end
    # S363: with the tip closed, the info icon sits as close to Select as to Done
    dialog().locator('.tip-x').first.click(); wait(); gap = lambda: p.evaluate("()=>{const h=document.querySelector('.ingredient-master-head');const w=h.querySelector('.ingredient-master-select>span'),g=document.createRange();g.selectNodeContents(w);return Math.round((w.innerText==='Done'?w:g).getBoundingClientRect().left-h.querySelector('.tip-restore svg').getBoundingClientRect().right)}")
    first = gap(); top.click(); wait(); assert 6 <= first <= 12 and abs(gap() - first) <= 1, (first, gap()); top.click(); wait()
    # S370: the Combine / Split bar has the size and place of the Recipes page's picking bar
    top.click(); wait(); bar = p.evaluate("()=>{const r=e=>e.getBoundingClientRect(),b=document.querySelector('.ingredient-master-selbar'),d=document.querySelector('.ingredient-master-dialog>div');return [r(b).height,r(d).bottom-r(b).bottom,Math.abs((r(b).left+r(b).right)-(r(d).left+r(d).right)),r(b).width]}")
    assert 56 <= bar[0] <= 60 and 8 <= bar[1] <= 12 and bar[2] <= 2 and bar[3] < 200, bar; top.click(); wait()
    top.click(); wait(); assert look2()[0] == 'Done' and '0 selected' in dialog().inner_text(); p.go_back(); wait(); assert look2()[0] == 'Select' and dialog().count(); p.go_back(); wait(); assert not dialog().count()
    # Unassigned meals and the recipes in a group
    p.reload(); p.wait_for_timeout(900)
    ev("()=>{showTop=false;allMealsActive=true;aiTabActive=false;groceryTabActive=false;editId=null;renderList({readOnly:true})}"); wait()
    p.get_by_text(re.compile('^Unassigned')).last.click(); wait(); picks(p.locator('.unassigned-checklist'), '.unassigned-row', 'Unassigned meals')
    # Shopping List: bought stays square and crossed out; with store tabs, All picks
    ev("()=>{showTop=true;allMealsActive=false;groceryTabActive=true;renderList({readOnly:true})}"); wait()
    box = p.locator('.manual-grocery-item', has_text='Milk').locator('input').first; box.click(); wait(); box = p.locator('.manual-grocery-item', has_text='Milk').locator('input').first
    x = look(box, '.manual-grocery-item'); assert x['on'] and not x['round'] and x['size'] == '18x18' and x['fill'] != GREEN and x['row'] != TINT, x; assert p.locator('.manual-grocery-item', has_text='Milk').locator('.manual-grocery-text>span').first.evaluate("e=>getComputedStyle(e).textDecorationLine") == 'line-through'
    ev("()=>{const list=['Walmart','Costco'].map((name,i)=>({id:'store-'+i,name}));saveGroceryShop({...groceryShop(),stores:{...groceryShop().stores,list,show:true}});renderList({readOnly:true})}"); wait()
    picks(p.locator('.master-grocery-list'), '.master-grocery-item', 'All tab')
    # first-time setup keeps square boxes: it has choose-one circles on the same pages
    ev("()=>{const d=document.createElement('div');d.id='setupProbe';d.className='onboarding-page';d.innerHTML='<label class=\"recipe-bulk-choice\"><input type=\"checkbox\" class=\"check\" checked>Tacos</label>';document.body.append(d)}")
    x = look(p.locator('#setupProbe input'), '.recipe-bulk-choice'); assert not x['round'] and x['row'] != TINT, x; ev("()=>document.getElementById('setupProbe').remove()")
    # Start next week asks which meals were cooked: done, so square
    ev("()=>{groceryTabActive=false;renderList({readOnly:true});startNextWeekAllowed=()=>true;openRotateOptions(true)}"); wait(); x = look(p.locator('.start-week-choice input').first, '.start-week-choice'); assert not x['round'] and x['fill'] != GREEN, x
    assert not errors, errors
    c.close(); print('PASS', name, flush=True)


srv = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(ROOT))); threading.Thread(target=srv.serve_forever, daemon=True).start()
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path='/opt/pw-browsers/chromium')
    for n in ['index.html', 'meal-rotation-test.html']: run(b, f'http://127.0.0.1:{srv.server_port}/', n)
    b.close()
