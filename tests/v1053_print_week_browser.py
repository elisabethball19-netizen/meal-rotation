"""O49: Print this week. Both app files at 320 and 360px: the printer sits between the title and the calendar with nothing pushed off the page; the window's X and Back print
nothing; all three layouts for this week and next, as Letter and A4 PDFs with the expected number of pages; the shopping list matches the one on screen by store section, leaves
out ticked items and has a page per store; picking what to print changes nothing on the Groceries page; meal tabs are named; crowded weeks go on to more pages with nothing cut off;
the steps shown when the phone never opens its print screen; and the hand-off field Task Planner reads.
Run: python3 tests/v1053_print_week_browser.py (shots and PDFs in /tmp/v1053)"""
import json
import re
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT = Path(__file__).resolve().parents[1]
OUT = Path('/tmp/v1053'); OUT.mkdir(exist_ok=True)
LONG = 'Slow-cooker beef stew with root vegetables, dumplings and a very long name'
# every page inside its paper, nothing cut off
CUT = "()=>[...document.querySelectorAll('.pw-in,.pw-half')].filter(e=>e.scrollHeight>e.clientHeight+2||e.scrollWidth>e.clientWidth+2).length"

# S325: every box is level with the first line of its text, also when the text wraps
LEVEL = """()=>[...document.querySelectorAll('#printWeek .pw-box')].map(b=>{let t=b.nextElementSibling;if(b.parentElement.matches('.pw-daily')){t=b;while(t.tagName!=='DIV')t=t.previousElementSibling}if(!t||!t.textContent.trim())return null;const r=document.createRange();r.selectNodeContents(t);const l=r.getClientRects()[0],x=b.getBoundingClientRect(),side=!!b.closest('.pw-side'),mid=o=>side?o.left+o.width/2:o.top+o.height/2,h=side?l.width:l.height,all=t.getBoundingClientRect();return {off:Math.abs(mid(x)-mid(l))/h,wraps:(side?all.width:all.height)>h*1.6}}).filter(Boolean)"""


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

    def do_GET(self):  # the test app keeps its code private, so its copy gets one way in
        if not self.path.startswith('/meal-rotation-test.html'): return super().do_GET()
        a = 'function validateBackupCore(d){'; src = (ROOT / 'meal-rotation-test.html').read_text(); assert src.count(a) == 1
        body = src.replace(a, 'window.inApp=src=>eval(src);' + a).encode()
        self.send_response(200); self.send_header('Content-Type', 'text/html; charset=utf-8'); self.send_header('Content-Length', str(len(body))); self.end_headers(); self.wfile.write(body)


def run(b, base, name, width):
    tag = f'{name.split(".")[0]}-{width}'; errors = []
    c = b.new_context(viewport={'width': width, 'height': 740}, device_scale_factor=2, is_mobile=True, has_touch=True, service_workers='block', timezone_id='America/Boise')
    c.add_init_script("window.printed=0;window.print=()=>{printed++;if(!window.noScreen)dispatchEvent(new Event('beforeprint'))}")
    if name != 'index.html': c.add_init_script("for(const [k,v] of Object.entries(%s))if(localStorage.getItem('mealRotationTestSandboxV1:'+k)===null)localStorage.setItem('mealRotationTestSandboxV1:'+k,v)" % json.dumps(run.sample))
    p = c.new_page(); p.set_default_timeout(6000); p.on('pageerror', lambda e: errors.append(str(e)))
    p.goto(base + name); p.wait_for_timeout(700)
    ev = (lambda code: p.evaluate('s=>inApp(s)', code)) if name != 'index.html' else p.evaluate
    wait = p.wait_for_timeout; store = 'localStorage' if name == 'index.html' else 'testStorage'
    if name == 'index.html': ev('quickStartSampleWeek()'); wait(900); run.sample = ev('captureBackupStorage()')
    no = p.get_by_text('Not now', exact=True); no.count() and no.first.click()
    opener = p.locator('.plan-print-open'); panel = p.locator('.print-week-panel'); go = panel.get_by_role('button', name='Print'); title = p.title()

    def ask(layout, week='This week', shop=True):
        opener.tap(); wait(250); panel.get_by_text(week, exact=True).tap(); panel.locator(f'input[value={layout}]').check(force=True)
        sw = panel.locator('.print-shop input'); sw.is_checked() == shop or panel.locator('.print-shop').tap(); go.tap(); wait(350)
        assert panel.count() == 0 and p.locator('#printWeek').count() == 1

    def pdf(n, paper='Letter', **more):
        path = OUT / f'{tag}-{n}-{paper}.pdf'; p.pdf(path=str(path), format=paper, **more)
        return len(re.findall(rb'/Type\s*/Page[^s]', path.read_bytes()))
    done = lambda: (wait(400), p.mouse.click(width / 2, 3), wait(50))
    text = lambda: p.evaluate("()=>document.getElementById('printWeek').textContent")

    # the button
    spots = p.evaluate("()=>[...document.querySelectorAll('.meal-plan-title>button:not([hidden])')].map(b=>{const r=b.querySelector('svg').getBoundingClientRect();return [b.className,r.left,r.right,r.top,r.width]})")
    assert ['plan-print-open' in s[0] or 'plan-ahead-open' in s[0] for s in spots] == [True, True] and spots[0][2] < spots[1][1] and spots[0][3] == spots[1][3] and spots[0][4] == spots[1][4], spots
    assert p.evaluate('document.documentElement.scrollWidth<=innerWidth'); p.screenshot(path=str(OUT / f'{tag}-page.png'))
    # X and Back print nothing
    opener.tap(); wait(250); p.screenshot(path=str(OUT / f'{tag}-window.png')); assert panel.bounding_box()['y'] >= 0
    panel.get_by_role('button', name='Cancel').tap(); wait(250); opener.tap(); wait(250); p.go_back(); wait(300)
    assert panel.count() == 0 and p.evaluate('printed') == 0 and p.locator('.meal-plan-title').count() == 1
    # the list on screen against the one printed
    ev(f"{store}.removeItem('mealRotationGroceryViewV1')")
    keep = lambda: ev(f"JSON.stringify([{store}.getItem('mealRotationGroceryPeriodV1'),{store}.getItem('mealRotationHideCheckedGroceriesV1'),{store}.getItem('mealRotationGroceryViewV1'),{store}.getItem('mealRotationGroceryStoreViewV1'),groceryPeriod,history.length])")
    p.locator('[data-destination=grocery]').tap(); wait(400); p.locator('.master-grocery-item input[type=checkbox]').first.click(force=True); wait(300)
    shown = p.evaluate("()=>[...document.querySelectorAll('.grocery-fold')].map(s=>[s.querySelector('.grocery-fold-name').textContent,[...s.querySelectorAll('.master-grocery-item')].filter(r=>!r.querySelector('input').checked).map(r=>r.dataset.shopText)]).filter(x=>x[1].length)")
    p.locator('[data-destination=top]').tap(); wait(400); before = keep(); state = ev('captureState()')
    lists = ev("printShopLists('current')"); assert [[s['name'], s['items']] for s in lists[0]['sections']] == shown and len(lists) == 1, (lists, shown)
    assert ev("printShopLists('next')")[0]['title'] == 'Shopping list' and keep() == before
    # every layout, both weeks, both papers
    for layout, pages in (('list', 2), ('grid', 2), ('half', 1)):
        for week in ('This week', 'Next week'):
            ask(layout, week); words = text(); assert week + '’s dinners' in words and 'Shopping list' in words, words[:200]
            names = ev("printWeekData(%d,{shop:false}).days.flatMap(d=>d.meals.map(m=>m.name))" % (week == 'Next week')); assert len(names) >= 5 and all(n in words for n in names)
            assert p.evaluate(CUT) == 0 and p.locator('.pw-page').count() == pages; assert [pdf(f'{layout}-{week[:4]}', s) for s in ('Letter', 'A4')] == [pages, pages]
            assert pdf(f'{layout}-{week[:4]}-turned', landscape=True) == pages; assert 'Dec' in p.title() or '–' in p.title(); done()
            assert p.locator('#printWeek,#printWeekStyle').count() == 0 and p.title() == title and not p.evaluate("document.body.classList.contains('pw-printing')")
    ask('list', shop=False); assert p.locator('.pw-page').count() == 1 and 'Shopping list' not in text(); done()
    opener.tap(); wait(250); assert panel.locator('input[value=list]').is_checked() and not panel.locator('.print-shop input').is_checked(); p.go_back(); wait(300)  # remembered
    assert keep() == before and ev('captureState()') == state, 'printing changes nothing'
    # next week open on the page is picked in the window
    p.locator('.rotation-compact-header').get_by_text('Next week', exact=True).tap(); wait(500); opener.tap(); wait(250); assert panel.locator('input[name=print-week]').nth(1).is_checked(); p.go_back(); wait(300)
    p.locator('.rotation-compact-header').get_by_text('This week', exact=True).tap(); wait(500)
    # two stores, a trip, Other meals and three tabs with long names
    ev("(()=>{const s=groceryShop();saveGroceryShop({...s,stores:{...s.stores,list:[{id:'store-a',name:'WinCo'},{id:'store-b',name:'Costco'}],tabs:['store-a','store-b'],rules:{...s.stores.rules,produce:['store-b']}}})})()")
    start = ev("cookingLocalDate(mealPlanWeekStart(mealPlans[0]))")
    ev(f"{store}.setItem('sharedHandoffV1:taskCalendar',JSON.stringify({{app:'task-planner',version:1,days:{{'{start}':{{company:{{id:'c',name:'Grandma & Grandpa'}},busy:['CT scan'],plans:['Dentist at nine','CT scan']}}}}}}))")
    assert ev("[calendarDayBusy({busy:['x']}),calendarDayBusy({plans:['x']}),calendarDayHasNote({plans:['x']})].join()") == 'true,false,false'  # S378
    ev(f"mealPlans[0].extraMealsV1=[{{id:'extra-1',name:'Pancakes'}}];meals.find(m=>String(m.id)===String(mealHandoffMeals('{start}','{start}')[0].mealId)).name='{LONG}'")
    lists = ev("printShopLists('current')"); assert [x['title'] for x in lists] == ['WinCo list', 'Costco list'], [x['title'] for x in lists]
    for layout, pages in (('list', 3), ('grid', 3), ('half', 2)):
        ask(layout); words = text(); assert all(w in words for w in ('Company: Grandma & Grandpa', 'Dentist at nine', 'CT scan', 'Pancakes', LONG, 'WinCo list', 'Costco list')), words[:300]
        assert p.evaluate(CUT) == 0 and p.locator('.pw-page').count() == pages and pdf(f'full-{layout}') == pages; done()
    # a crowded week: all of it is printed, on more pages when it has to be
    for layout in ('list', 'grid', 'half'):
        ev("(()=>{const d=printWeekData(0,{layout:'%s'});for(const x of d.days){x.meals=['Breakfast','Lunch','Dinner'].map(label=>({label,name:'%s',sides:['Golden roast potatoes with rosemary','Green vegetables']}));x.tasks=Array.from({length:9},(_,i)=>({text:'Thaw the chicken in the refrigerator number '+i}))}d.shop=[{title:'Shopping list',sections:Array.from({length:12},(_,i)=>({name:'Section '+i,items:Array.from({length:14},(_,j)=>'Item '+i+'-'+j+(j%%7?'':' finely chopped fresh flat-leaf parsley, plus more to serve on top'))}))}];printWeek(d,()=>{})})()" % (layout, LONG))
        wait(200); words = text(); assert p.evaluate(CUT) == 0 and words.count('number 8') == 7 and all(f'Item {i}-{j}' in words for i in range(12) for j in range(14)); n = p.locator('.pw-page').count(); assert pdf(f'crowded-{layout}') == n; p.set_viewport_size({'width': 816, 'height': 1056}); p.emulate_media(media='print'); level = p.evaluate(LEVEL); p.emulate_media(media='null'); p.set_viewport_size({'width': width, 'height': 740}); assert any(x['wraps'] for x in level) and all(x['off'] < .13 for x in level), max(x['off'] for x in level); done(); wait(300); p.mouse.click(5, 3)
    # the phone never opens its print screen: the steps, with the pages kept until the window is closed
    p.evaluate('window.noScreen=1'); ask('list'); wait(1500); helped = p.locator('[data-print-help]'); assert helped.count() == 1 and p.locator('#printWeek').count() == 1
    p.screenshot(path=str(OUT / f'{tag}-steps.png')); helped.get_by_text('In a browser').tap(); assert p.locator('#printWeek').count() == 1; p.go_back(); wait(300); done(); assert helped.count() == 0 and p.locator('#printWeek').count() == 0
    # what Task Planner reads
    ev('writeMealTodoHandoff()'); h = ev(f"JSON.parse({store}.getItem('sharedHandoffV1:mealTodos'))"); assert h['print']['from'] == start and any(m['date'] == start and m['name'] == LONG for m in h['print']['meals']) and len({m['date'] for m in h['print']['meals']}) >= 10
    # the longest title with the tips bulb showing
    ev("mealPlans[0].name='Breakfast';rotationWeekOffset=1;renderList();document.querySelector('.plan-tips-restore').hidden=false"); wait(200)
    assert p.evaluate("()=>{const b=[...document.querySelectorAll('.meal-plan-title>button:not([hidden]) svg')].map(x=>x.getBoundingClientRect());return document.documentElement.scrollWidth<=innerWidth&&b.length===3&&b.every(r=>r.top===b[0].top&&r.width===b[0].width)&&b[2].left-b[1].left===46&&b[1].left-b[0].left===46&&document.querySelector('.meal-plan-title').getBoundingClientRect().bottom>=b[0].bottom+4/* S333 */&&b.every((r,i)=>!i||r.left>b[i-1].right)&&b[2].right<=innerWidth-14}"); p.screenshot(path=str(OUT / f'{tag}-title.png'))
    assert not errors, errors; c.close(); print(name, width, 'ok')


if __name__ == '__main__':
    server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(ROOT))); threading.Thread(target=server.serve_forever, daemon=True).start()
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path='/usr/bin/chromium')
        for name in ('index.html', 'meal-rotation-test.html'):
            for width in (360, 320): run(b, f'http://127.0.0.1:{server.server_port}/', name, width)
        b.close()
    print('PASS v1053')
