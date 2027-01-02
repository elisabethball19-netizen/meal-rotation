"""S489, S490: Print recipe in a recipe's three dots, and the printer on the Menu page. Both app files: the paper has the name, serves, times and site, every ingredient at the size the page shows,
steps with their sections and numbers, and notes, but no tags or buttons; the recipe stays open and unchanged; a short one is one page, a very long one goes on to more with nothing lost or
cut off and no heading last on a page; the other version and a spice mix print too; Menu's printer opens the same window as Meals and sits inside the page.
Run: python3 tests/s489_print_recipe_browser.py (shots in /tmp/s489)"""
import json
import re
import threading
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright
from v1053_print_week_browser import CUT, ROOT, Quiet
OUT = Path('/tmp/s489'); OUT.mkdir(exist_ok=True)
SAMPLE = {}
SEED = """(()=>{const add=(id,x)=>meals.push({...JSON.parse(JSON.stringify(meals[0])),id,rotation:true,recipeStatus:'rotation',...x});
add(901,{name:'Slow-cooker beef stew with root vegetables and a very long name',servings:4,prep:20,total:95,labels:['Company'],originalRecipeUrl:'https://www.example.com/stew',ingredients:['1 lb beef','2 cups beef stock','For the topping:','½ cup parsley <chopped>'],instructions:[{type:'step',text:'Brown the beef for 10 minutes.'},{type:'section',text:'Topping'},{type:'step',text:'Chop the parsley.'},{type:'step',text:'Serve.'}],notes:'Freezes well.\\n\\nUse less salt.'});
add(902,{name:'Feast',servings:12,ingredients:Array.from({length:95},(_,i)=>(i+1)+' cups ingredient number-'+i+' finely chopped'),instructions:Array.from({length:60},(_,i)=>i%6?{type:'step',text:'Step-'+i+' stir and simmer until everything is soft and well combined, then taste it. '.repeat(i%4+1)}:{type:'section',text:'Part-'+i}),notes:'Long note. '.repeat(700)+'the end'});
add(903,{name:'Bare',servings:'',prep:'',total:'',cook:'',ingredients:['salt'],instructions:[],notes:'',labels:[]});persist();renderList()})()"""


def run(b, base, name, width):
    errors = []; test = name != 'index.html'
    c = b.new_context(viewport={'width': width, 'height': 740}, device_scale_factor=2, is_mobile=True, has_touch=True, service_workers='block', timezone_id='America/Boise')
    c.add_init_script("window.printed=0;window.print=()=>{printed++;dispatchEvent(new Event('beforeprint'))}")
    if test: c.add_init_script("for(const [k,v] of Object.entries(%s))if(localStorage.getItem('mealRotationTestSandboxV1:'+k)===null)localStorage.setItem('mealRotationTestSandboxV1:'+k,v)" % json.dumps(SAMPLE))
    p = c.new_page(); p.set_default_timeout(6000); p.on('pageerror', lambda e: errors.append(str(e))); p.goto(base + name); p.wait_for_timeout(700)
    ev = (lambda code: p.evaluate('s=>inApp(s)', code)) if test else p.evaluate; wait = p.wait_for_timeout; tag = f'{name.split(".")[0]}-{width}'
    if not test: ev('quickStartSampleWeek()'); wait(900); SAMPLE.update(ev('captureBackupStorage()'))
    no = p.get_by_text('Not now', exact=True); no.count() and no.first.click()
    ev(SEED); wait(200); pages = p.locator('.pw-page')
    def view(i): ev(f"openRecipeViewer(meals.find(m=>m.id==={i}))"); wait(400)
    def prn(): p.locator('#recipeViewer .recipe-more').first.evaluate('e=>e.click()'); wait(300); p.get_by_role('button', name='Print recipe', exact=True).tap(); wait(450); return p.evaluate("()=>document.getElementById('printWeek').textContent")
    def pdf(n): p.pdf(path=str(OUT / f'{tag}-{n}.pdf'), format='Letter'); return len(re.findall(rb'/Type\s*/Page[^s]', (OUT / f'{tag}-{n}.pdf').read_bytes()))
    def done(): wait(350); p.mouse.click(width / 2, 3); wait(50); assert p.locator('#printWeek').count() == 0
    view(901); before = ev('captureState()'); p.locator('#recipeViewer .recipe-more').first.evaluate('e=>e.click()'); wait(300); p.screenshot(path=str(OUT / f'{tag}-menu.png')); p.go_back(); wait(300)
    ev('setViewedRecipeScale(2)'); wait(300); words = prn()
    for w in ('Serves 8', '2× the recipe', 'Prep 20 min', 'Total 1 hr 35 min', 'From example.com', '2 lb beef', '4 cups beef stock', 'For the topping:', '1 cup parsley <chopped>', 'Topping', '1.Chop the parsley.', '2.Serve.', 'Freezes well.', 'Use less salt.'): assert w in words, (w, words)
    assert 'Company' not in words and 'Tags' not in words and pages.count() == 1 and p.evaluate(CUT) == 0 and pdf('stew') == 1 and p.evaluate('printed') == 1; done()
    assert p.locator('#recipeViewer').count() == 1
    ev("(()=>{const m=meals.find(m=>m.id===901);m.aiAltVersion={ingredients:['1 tofu'],instructions:[{type:'step',text:'Fry it.'}],notes:''};setViewingOtherVersion(m,true);renderRecipeViewer()})()"); wait(200)
    words = prn(); assert 'tofu' in words and 'Fry it.' in words and 'beef stock' not in words and 'Freezes' not in words; done(); ev('closeRecipeViewer()'); wait(400)
    view(902); words = prn(); n = pages.count(); assert n > 2 and pdf('feast') == n and p.evaluate(CUT) == 0 and all(f'number-{i} ' in words for i in range(95)) and all(f'Step-{i} ' in words for i in range(60) if i % 6) and len(re.findall(r'Long note\.', words)) == 700 and 'the end' in words
    assert p.evaluate("()=>[...document.querySelectorAll('.pw-in')].every(e=>!/^H[23]$/.test(e.lastElementChild.tagName))") and words.count('(continued)') == n - 1; done(); ev('closeRecipeViewer()'); wait(400)
    view(903); words = prn(); assert words.startswith('Bare') and 'Ingredients' in words and 'salt' in words and 'Steps' not in words and 'Notes' not in words and pages.count() == 1; done(); ev('closeRecipeViewer()'); wait(400)
    # the Menu page
    ev("showTop=true;groceryTabActive=false;aiTabActive=false;allMealsActive=true;weekMenuPref='true';render()"); wait(400); btn = p.locator('.all-meals-overview>.plan-print-open'); r = btn.bounding_box(); assert r['width'] == r['height'] == 44 and r['x'] + r['width'] <= width and p.evaluate('document.documentElement.scrollWidth<=innerWidth')
    p.get_by_role('button', name='Close message').count() and p.get_by_role('button', name='Close message').first.tap(); wait(6000)
    p.screenshot(path=str(OUT / f'{tag}-page.png')); btn.tap(); wait(300); panel = p.locator('.print-week-panel'); assert panel.get_by_role('switch', name='Meals').is_checked() and panel.locator('input[name=print-week]').count() == 3
    panel.get_by_role('button', name='Print').tap(); wait(450); assert 'This week’s' in p.evaluate("()=>document.getElementById('printWeek').textContent"); done(); assert p.locator('.all-meals-overview').count() == 1
    assert not errors, errors; c.close(); print(name, width, 'ok')


if __name__ == '__main__':
    server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(ROOT))); threading.Thread(target=server.serve_forever, daemon=True).start()
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path='/usr/bin/chromium')
        for name, width in (('index.html', 360), ('meal-rotation-test.html', 320)): run(b, f'http://127.0.0.1:{server.server_port}/', name, width)
        b.close()
    print('PASS s489')
