"""S329 (v1069): the recipe page's three dots open a labeled bottom menu that replaces the icon row, Serves and the stars.
Both app files at 360px. Run: python3 tests/v1069_recipe_options_browser.py (shots in /tmp/v1069)"""
import json
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = Path('/tmp/v1069'); OUT.mkdir(exist_ok=True)
ALL = ['Edit recipe', 'Scale recipe', 'Create spice mix', 'Ask AI about this recipe', 'Needs Adjusting', 'Share recipe', 'Print recipe', 'Schedule recipe', 'Rating', 'See what this page does']  # S432, S433: the heart is on the recipe's card

LONG = 'Slow-cooker beef stew with root vegetables and a very long name that wraps'


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

    def do_GET(self):  # the test app keeps its code private, so its copy gets one way in
        if not self.path.startswith('/meal-rotation-test.html'): return super().do_GET()
        a = 'function validateBackupCore(d){'; src = (ROOT / 'meal-rotation-test.html').read_text(); assert src.count(a) == 1
        body = src.replace(a, 'window.inApp=(src,arg)=>{const r=eval(src);return typeof r==="function"?r(arg):r};' + a).encode()
        self.send_response(200); self.send_header('Content-Type', 'text/html; charset=utf-8'); self.send_header('Content-Length', str(len(body))); self.end_headers(); self.wfile.write(body)


SEED = '''()=>{const add=(id,name,cat,x={})=>meals.push({...JSON.parse(JSON.stringify(meals[0])),id,name,cat,rotation:true,recipeStatus:'rotation',ingredients:['1 lb '+name.split(' ')[0].toLowerCase()],...x});
 add(901,%s,'Slow Cooker / Soup',{labels:['Company']});add(902,'Baked ziti','Quick Pasta',{lastCooked:'2026-10-01T12:00:00Z'});add(903,'Honey garlic pork chops','Grill / Skillet',{labels:['company']});
 add(904,'Paused pie','Sheet Pan',{rotation:false,recipeStatus:'up-next',labels:['Company']});add(905,'Shrimp tacos','Tacos & Bowls');persist();renderList()}''' % json.dumps(LONG)


def run(b, url, name):
    tag = name.split('.')[0]; test = name != 'index.html'; errors = []
    c = b.new_context(viewport={'width': 360, 'height': 740}, device_scale_factor=2, is_mobile=True, has_touch=True, service_workers='block')
    p = c.new_page(); p.set_default_timeout(6000); p.on('pageerror', lambda e: errors.append(str(e)))
    if test: c.add_init_script("for(const [k,v] of Object.entries(%s))if(localStorage.getItem('mealRotationTestSandboxV1:'+k)===null)localStorage.setItem('mealRotationTestSandboxV1:'+k,v)" % json.dumps(run.sample))
    p.goto(url + name); p.wait_for_timeout(900)
    ev = (lambda code, arg=None: p.evaluate('([s,a])=>inApp(s,a)', [code, arg])) if test else p.evaluate
    if not test: ev('quickStartSampleWeek()'); p.wait_for_timeout(1200); run.sample = ev('captureBackupStorage()')
    no = p.get_by_text('Not now', exact=True)
    if no.count(): no.first.click()
    p.wait_for_timeout(400); ev(SEED)
    store = 'testStorage' if test else 'localStorage'
    ev("()=>{%s.setItem(AI_FEATURES_KEY,'on');for(const id of [901,905]){const m=meals.find(m=>m.id===id);m.servings=4;m.instructions=[{type:'step',text:'Simmer for 20 minutes.'},{type:'step',text:'Serve.'}]}persist()}" % store); p.wait_for_timeout(300)
    shot = lambda label: (ev("()=>document.querySelectorAll('#aiToast,.serving-undo-toast').forEach(e=>e.remove())"), p.wait_for_timeout(300), p.screenshot(path=str(OUT / f'{tag}-{label}.png')))
    meal = lambda i, k: ev('([i,k])=>meals.find(m=>m.id===i)[k]??null', [i, k])
    more = p.locator('#recipeViewer .recipe-more'); sheet = p.locator('.recipe-options-sheet')
    labels = lambda: sheet.locator('.more-option-label').all_inner_texts()
    open_page = lambda: ev("()=>!!recipeViewer")
    def view(i):
        if open_page(): ev('()=>{closeRecipeViewer()}'); p.wait_for_timeout(400)
        ev('i=>{openSavedMealRecipe(meals.find(m=>m.id===i),null,null)}', i); p.wait_for_timeout(500); p.get_by_label('Show recipe tools').click(); p.wait_for_timeout(250)
    def menu(): more.click(); p.wait_for_timeout(350); assert sheet.count() == 1
    def tap(label): menu(); sheet.locator('.more-option-row', has_text=label).click(); p.wait_for_timeout(600); assert not sheet.count()
    def back(): p.go_back(); p.wait_for_timeout(500)

    # under the name there is only the arrow; the dots sit level with the first line and end where the pencils below end
    for i in (905, 901):
        view(i); shot(f'page-{i}')
        g = ev("()=>{const r=e=>{const b=document.querySelector(e).getBoundingClientRect();return [b.left,b.top,b.right,b.bottom]},h=document.querySelector('#recipeViewer .recipe-header h1'),top=h.getBoundingClientRect().top;return {line:top+parseFloat(getComputedStyle(h).lineHeight)/2,h:r('#recipeViewer .recipe-header h1'),dots:r('.recipe-more svg'),pen:r('#recipeViewer .recipe-section-head .recipe-section-pencil svg'),wide:document.querySelector('#recipeViewer').scrollWidth}}")
        print(tag, i, g); assert abs((g['dots'][1] + g['dots'][3]) / 2 - g['line']) <= 1 and g['h'][2] <= g['dots'][0] and abs(g['dots'][2] - 3.6 - g['pen'][2]) <= 1 and g['wide'] <= 360, g
        assert p.locator('#recipeViewer .recipe-title-actions button').count() == 1 and not p.locator('#recipeViewer .recipe-header .recipe-star').count()
    menu(); assert labels() == ALL, labels(); assert 'Serves 4' in sheet.inner_text(); shot('menu-long')
    m = sheet.locator('.more-option-label').evaluate_all('x=>x.map(r=>Math.round(r.getBoundingClientRect().left))'); assert len(set(m)) == 1, m
    # Back, the X and Escape close only the menu
    back(); assert not sheet.count() and open_page()
    menu(); p.get_by_label('Close recipe options').click(); p.wait_for_timeout(500); assert not sheet.count() and open_page()
    menu(); p.keyboard.press('Escape'); p.wait_for_timeout(500); assert not sheet.count() and open_page()

    # tools closed: the same menu in one tap; Back, a row and the stars work, and the tools stay closed
    for i in (901, 905):
        ev('()=>{closeRecipeViewer()}'); p.wait_for_timeout(400); ev('i=>{openSavedMealRecipe(meals.find(m=>m.id===i),null,null)}', i); p.wait_for_timeout(500); shot(f'closed-{i}')
        g = p.locator('.recipe-collapsed-bar>*, .recipe-viewer-bar>button').evaluate_all('x=>x.map(e=>[e.className,e.getBoundingClientRect()]).filter(e=>e[1].width).map(([c,r])=>[c,r.left,r.right,(r.top+r.bottom)/2])'); print(g)
        assert max(x[2] for x in g) <= 360 and max(x[3] for x in g) - min(x[3] for x in g) <= 1.5, g
        slim = p.locator('.recipe-collapsed-more'); slim.click(); p.wait_for_timeout(350); assert labels() == ALL, labels(); shot(f'closed-menu-{i}'); back(); assert open_page() and not sheet.count()
        slim.click(); p.wait_for_timeout(350); sheet.locator('.more-option-row', has_text='Scale recipe').click(); p.wait_for_timeout(600); assert p.locator('.recipe-scale-window').count() == 1; back(); assert open_page() and slim.is_visible() and not p.locator('.recipe-scale-window').count()
    # stars: the menu stays open, a second tap clears, the choice is saved
    view(905); menu(); sheet.get_by_label('Rate 4 stars').click(); p.wait_for_timeout(200); assert sheet.count() == 1 and meal(905, 'starRating') == 4 and sheet.locator('.recipe-star.is-on').count() == 4; shot('menu-stars')
    sheet.get_by_label('Clear the 4 stars rating').click(); assert meal(905, 'starRating') is None; sheet.get_by_label('Rate 5 stars').click(); back(); assert open_page()
    # S432: too few dry spices = muted; enough = Create spice mix; then it opens the mix, and a second recipe with the same spices uses it
    menu(); row = sheet.locator('.recipe-spice-mix'); assert row.is_disabled() and 'Not enough dry spices in one step' in row.inner_text() and sheet.locator('.recipe-star.is-on').count() == 5; shot('menu-set'); back()
    ev("()=>{for(const id of [905,901]){const m=meals.find(m=>m.id===id);m.ingredients=['1 lb beef','2 tsp chili powder','1 tsp ground cumin','1 tsp paprika'];m.instructions=[{type:'step',text:'Stir in the chili powder, cumin and paprika.'}]}persist();renderRecipeViewer()}")
    clear = lambda: ev("()=>document.querySelectorAll('#aiToast,.serving-undo-toast').forEach(e=>e.remove())")
    tap('Create spice mix'); mix = p.get_by_role('dialog', name='Create spice mix'); assert mix.count() == 1; back(); assert not mix.count() and open_page() and not ev('meals.some(m=>m.spiceMix)')
    tap('Create spice mix'); mix.locator('.spice-mix-save').click(); p.wait_for_timeout(600); clear(); assert ev('meals.filter(m=>m.spiceMix).length') == 1
    menu(); assert labels()[2] == 'Open spice mix'; back(); tap('Open spice mix'); assert ev("!!meals.find(m=>String(m.id)===String(recipeViewer.activeTab.mealId)).spiceMix"); view(901); menu(); assert labels()[2] == 'Use saved spice mix'; shot('menu-mix'); back()
    ev("()=>{const m=meals.find(m=>m.id===901);m.name='Taco seasoning';renderRecipeViewer()}"); menu(); assert not sheet.locator('.recipe-spice-mix').count(); back(); ev("n=>{meals.find(m=>m.id===901).name=n;meals=meals.filter(m=>!m.spiceMix);persist()}", LONG); view(905)
    # S433: a paused recipe's card has no heart, so its menu keeps the row, both ways
    view(904); tap('Add to favorites'); assert meal(904, 'favorite') is True; tap('Remove from favorites'); assert meal(904, 'favorite') is None; view(905)
    # every window a row opens: it shows, Back closes only that window, then Back closes the recipe
    for label, sel in (('Scale recipe', '.recipe-scale-window'), ('Ask AI about this recipe', '.ai-recipe-menu'), ('Needs Adjusting', '#needsTweakingDialog'), ('Share recipe', '.share-recipe-sheet'), ('Schedule recipe', '.schedule-multiple-panel')):
        tap(label); assert p.locator(sel).count() == 1 and open_page(), label
        back(); assert not p.locator(sel).count() and open_page(), 'Back from ' + label
    back(); assert not open_page()
    # needs adjusting, saved: its row changes and the page still shows the note
    view(905); tap('Needs Adjusting'); p.locator('#needsTweakingNote').fill('Less salt'); p.locator('#needsTweakingDialog').get_by_role('button', name='Save').first.click(); p.wait_for_timeout(500)
    assert meal(905, 'needsTweaking') is True and p.locator('.recipe-tweaking-status').is_visible(); menu(); assert not [x for x in labels() if 'djusting' in x]; shot('menu-adjust'); back()
    for part in ('.recipe-tweaking-note', '.recipe-tweaking-heading', '.recipe-tweaking-edit'): p.locator('#recipeViewer ' + part).click(); p.wait_for_timeout(300); assert p.locator('#needsTweakingNote').input_value() == 'Less salt', part; back(); assert open_page()  # S433: tapping the note opens it
    # scaled: the menu says so
    ev('()=>{recipeViewer.previewScale=2;renderRecipeViewer()}'); menu(); assert 'Serves 8 · 2× the recipe' in sheet.inner_text(), sheet.inner_text(); back()
    # a hidden timer's icon sits before the dots
    ev("()=>{cookingTimers.push({id:'t1',recipeId:'905',recipeName:'Shrimp tacos',status:'paused',remaining:60000,duration:60000,remainingMs:60000});renderRecipeViewer();hideRecipeCookingTimer('t1')}"); p.wait_for_timeout(250)
    assert p.locator('.recipe-title-actions button').evaluate_all('x=>x.map(b=>b.getAttribute("aria-label"))') == ['Show timer', 'Recipe options']; shot('timer'); ev('()=>{cookingTimers.length=0;renderRecipeViewer()}')
    # the other version: nothing that changes the recipe; AI off: no Ask AI
    ev("()=>{const m=meals.find(m=>m.id===905);m.aiAltVersion={ingredients:['x'],instructions:[],notes:''};setViewingOtherVersion(m,true);renderRecipeViewer()}"); menu(); got = labels(); print(got); assert 'Edit recipe' not in got and 'Schedule recipe' not in got and 'Share recipe' in got; back()
    ev("()=>{const m=meals.find(m=>m.id===905);setViewingOtherVersion(m,false);delete m.aiAltVersion;%s.setItem(AI_FEATURES_KEY,'off');renderRecipeViewer()}" % store); menu(); assert 'Ask AI about this recipe' not in labels(); back()
    # split view, biggest text
    ev("()=>{document.body.style.setProperty('--meal-text-factor','1.3')}"); shot('big-text'); ev("()=>{document.body.style.removeProperty('--meal-text-factor')}")
    p.locator('.recipe-view-mode').click(); p.wait_for_timeout(500); shot('split'); a = ev("()=>{const h=document.querySelector('#recipeViewer .recipe-header h1'),d=document.querySelector('.recipe-more').getBoundingClientRect();return h.getBoundingClientRect().top+parseFloat(getComputedStyle(h).lineHeight)/2-(d.top+d.bottom)/2}"); assert abs(a) <= 1, a; menu(); back(); assert open_page()
    # Edit recipe opens the editor; Back returns to the recipe
    tap('Edit recipe'); assert p.locator('#editor .editor').count() == 1; shot('edit'); back(); p.wait_for_timeout(400); assert open_page() and not p.locator('#editor .editor').count()
    # the tutorial's picture of the tools and the tip name the dots
    ev('()=>{closeRecipeViewer()}'); p.wait_for_timeout(400)
    ev('()=>{openSavedMealRecipe(meals.find(m=>m.id===905),null,null)}'); p.wait_for_timeout(500); shot('tip')
    step = ev("()=>{const s=tourRecipeSteps().find(s=>/recipe options/.test(s.text));return s&&s.text}"); assert step, 'tour step'
    assert not errors, errors; print('PASS', name); c.close()


if __name__ == '__main__':
    server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(ROOT))); threading.Thread(target=server.serve_forever, daemon=True).start()
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path='/opt/pw-browsers/chromium')
        for n in ('index.html', 'meal-rotation-test.html'): run(b, f'http://127.0.0.1:{server.server_port}/', n)
        b.close()
