"""S469: what goes on the printed Shopping List. Both app files: the Print window lists every store (all on each time) with what is left to buy, for the week picked; Amounts and
What it's for change the printed words and are remembered, the stores are not; one store, several or none; a ticked line or meal is left out; muted while Shopping list is off;
without store tabs there are no stores; X changes nothing; long names and many stores fit at 320px; nothing on the page or in the saved list changes.
Run: python3 tests/s469_print_choices_browser.py (shots in /tmp/s469)"""
import json
import threading
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright
from v1053_print_week_browser import CUT, ROOT, Quiet
OUT = Path('/tmp/s469'); OUT.mkdir(exist_ok=True)
SAMPLE = {}
STORES = "(list=>{const s=groceryShop();saveGroceryShop({...s,stores:{...s.stores,show:true,list,tabs:list.map(x=>x.id),rules:{...s.stores.rules,meat:['store-b']}}})})(%s)"


def run(b, base, name, width):
    errors = []; test = name != 'index.html'; store = 'testStorage' if test else 'localStorage'
    c = b.new_context(viewport={'width': width, 'height': 740}, device_scale_factor=2, is_mobile=True, has_touch=True, service_workers='block', timezone_id='America/Boise')
    c.add_init_script("window.print=()=>dispatchEvent(new Event('beforeprint'))")
    if test: c.add_init_script("for(const [k,v] of Object.entries(%s))if(localStorage.getItem('mealRotationTestSandboxV1:'+k)===null)localStorage.setItem('mealRotationTestSandboxV1:'+k,v)" % json.dumps(SAMPLE))
    p = c.new_page(); p.set_default_timeout(6000); p.on('pageerror', lambda e: errors.append(str(e))); p.goto(base + name); p.wait_for_timeout(700)
    ev = (lambda code: p.evaluate('s=>inApp(s)', code)) if test else p.evaluate; wait = p.wait_for_timeout
    if not test: ev('quickStartSampleWeek()'); wait(900); SAMPLE.update(ev('captureBackupStorage()'))
    no = p.get_by_text('Not now', exact=True); no.count() and no.first.click()
    panel = p.locator('.print-week-panel'); stores = panel.locator('.print-shop-more [role=group] .recipe-bulk-choice'); switch = lambda words: panel.get_by_role('switch', name=words)
    def openit(): p.locator('.plan-print-open').tap(); wait(250)
    def tap(words): panel.locator('.print-shop').filter(has_text=words).tap()
    def go(): panel.get_by_role('button', name='Print').tap(); wait(350); return p.evaluate("()=>document.getElementById('printWeek').textContent")
    def done(): wait(350); p.mouse.click(width / 2, 3); wait(50)
    openit(); assert stores.count() == 0 and switch('Amounts').is_checked() and not switch('What it’s for').is_checked(); p.go_back(); wait(250)  # no stores, and as before to start with
    ev(STORES % json.dumps([{'id': 'store-a', 'name': 'WinCo'}, {'id': 'store-b', 'name': 'Costco'}, {'id': 'store-c', 'name': 'Target'}]))
    ev("""saveManualGroceryItems([['Yogurts - 4'],['1/2 & 1/2'],['Turkey/Chicken Sandwich Meat'],['2 lb Chicken'],['carrots'],['napkins','Ball family']].map(([text,event],i)=>({id:'m'+i,text,checked:false,...(event?{event:{kind:'visit',id:'v',name:event}}:{})})))""")
    texts = lambda lists: {l['title']: [i if isinstance(i, str) else i['text'] + '|' + i['note'] for s in l['sections'] for i in s['items']] for l in lists}
    full = texts(ev("printShopLists('current',{forWhat:true})")); bare = texts(ev("printShopLists('current',{amounts:false})")); assert list(full) == ['WinCo list', 'Costco list']
    assert all(x in full['WinCo list'] for x in ('1/2 & 1/2', 'Yogurts - 4', 'napkins|– Snacks for Ball family')) and '2 lb Chicken' in full['Costco list'], full
    assert any(x.startswith('Carrots: ') and '+ carrots|– Sheet-pan' in x for x in full['WinCo list']), full
    assert all(x in bare['WinCo list'] for x in ('1/2 & 1/2', 'Carrots')) and {'Chicken', 'Turkey/Chicken Sandwich Meat'} <= set(bare['Costco list']) and not any('|' in x for l in bare.values() for x in l), bare
    # a line without an amount says for how many meals; one of them ticked is left out
    row = lambda on: ev("""(()=>{const d=document.createElement('div');d.innerHTML='<div class="master-grocery-item" data-shop-text="bell pepper" data-shop-name="Bell pepper"><input type="checkbox"><span class="grocery-contribution"><input type="checkbox" %s><button class="grocery-recipe-link">Ryan Salad</button></span><span class="grocery-contribution"><input type="checkbox"><button class="grocery-recipe-link">Veggie Plate</button></span></div>';return printShopRow(d.firstChild,true,true)})()""" % on)
    assert row('') == {'text': 'bell pepper (2)', 'note': '– Ryan Salad, Veggie Plate'} and row('checked') == {'text': 'bell pepper', 'note': '– Veggie Plate'}
    before = ev('captureState()'); view = ev(f"{store}.getItem('mealRotationGroceryStoreViewV1')")
    for week, period in (('This week', 'current'), ('Next week', 'next')):
        openit(); panel.get_by_text(week, exact=True).tap(); want = ev(f"printShopLists('{period}').map(l=>l.sections.reduce((n,s)=>n+s.items.length,0))")
        assert [stores.nth(i).locator('small').text_content() for i in range(3)] == [f'{want[0]} items', f'{want[1]} items', 'Nothing to buy']
        if period == 'current':
            assert len(set(panel.locator('.print-shop input').evaluate_all('xs=>xs.map(x=>x.getBoundingClientRect().left)'))) == 1  # the switches are in one line
            p.screenshot(path=str(OUT / f'{name.split(".")[0]}-{width}.png')); words = go(); assert 'WinCo list' in words and 'Costco list' in words and 'Target' not in words and p.locator('.pw-page').count() == 3; done()
        else:
            stores.nth(0).tap(); tap('What it’s for'); tap('Amounts'); words = go(); assert 'Costco list' in words and 'WinCo' not in words and '– Sheet-pan' in words and '2 chicken thighs' not in words and p.locator('.pw-page').count() == 2; done()
    openit(); assert all(stores.nth(i).locator('input').is_checked() for i in range(3)) and not switch('Amounts').is_checked() and switch('What it’s for').is_checked()
    tap('Shopping list'); assert panel.locator('.print-shop-more.is-off').count() == 1 and panel.locator('.print-shop-more.is-off input:not(:disabled)').count() == 0; tap('Shopping list'); assert panel.locator('.print-shop-more input:disabled').count() == 0
    for i in range(3): stores.nth(i).tap()
    words = go(); assert ' list' not in words and p.locator('.pw-page').count() == 1; done()
    openit(); tap('Amounts'); panel.get_by_role('button', name='Cancel').tap(); wait(250); openit(); assert not switch('Amounts').is_checked(); p.go_back(); wait(250)
    assert ev('captureState()') == before and ev(f"{store}.getItem('mealRotationGroceryStoreViewV1')") == view
    # many stores with long names, in every layout
    ev(STORES % json.dumps([{'id': f'store-{x}', 'name': 'The neighborhood farmers market number ' + x} for x in 'abcdefg'])); openit(); assert stores.count() == 7
    assert p.evaluate("()=>{const e=document.querySelector('.print-week-panel'),r=e.getBoundingClientRect(),g=[...e.querySelectorAll('.meal-unified-actions button')].map(x=>x.getBoundingClientRect().bottom);return r.top>=0&&r.bottom<=innerHeight&&Math.max(...g)<=r.bottom&&[...e.querySelectorAll('*')].every(x=>x.getBoundingClientRect().right<=r.right+1)&&document.documentElement.scrollWidth<=innerWidth}")
    last = panel.locator('.print-shop').last; last.scroll_into_view_if_needed(); p.screenshot(path=str(OUT / f'{name.split(".")[0]}-{width}-many.png')); tap('What it’s for'); tap('What it’s for'); p.go_back(); wait(250)
    for layout in ('list', 'grid', 'half'):
        openit(); panel.locator(f'input[value={layout}]').check(force=True); go(); assert p.evaluate(CUT) == 0; done()
    assert not errors, errors; c.close(); print(name, width, 'ok')


if __name__ == '__main__':
    server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(ROOT))); threading.Thread(target=server.serve_forever, daemon=True).start()
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path='/usr/bin/chromium')
        for name, width in (('index.html', 360), ('meal-rotation-test.html', 320)): run(b, f'http://127.0.0.1:{server.server_port}/', name, width)
        b.close()
    print('PASS s469')
