"""S332: Settings > Groceries > Display store tabs: off hides the tabs and keeps everything, common stores to tick, Add a store, unticking remembers a store, Undo, reload, older records.
Both app files. Run: python3 tests/v1075_store_tabs_switch_browser.py"""
import json, sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
sb.fixture.HOOK += "window.h1071={x:src=>eval(src)};"
OUT = Path('/tmp/v1075'); OUT.mkdir(exist_ok=True)
COMMON = ['Walmart', 'Costco', 'WinCo', 'Target', 'Kroger', 'Fred Meyer', 'Albertsons', 'Safeway']
TYPED = ['Milk', 'Baby spinach', '2 lb bacon', 'Paper towels']


def run(browser, name):
    app = name.split('.')[0]; st = 'testStorage' if 'test' in name else 'localStorage'
    c, p, errors, _ = sb.open_page(browser, name, height=740); p.set_default_timeout(6000)
    ev = lambda code: p.evaluate('h1071.x(%s)' % json.dumps(code)); wait = lambda ms=300: p.wait_for_timeout(ms)
    shot = lambda n: (wait(250), p.screenshot(path=str(OUT / ('%s-%s.png' % (app, n)))))
    def draw(): ev("showTop=true;allMealsActive=false;aiTabActive=false;groceryTabActive=true;editId=null;renderList({readOnly:true})"); wait(100)
    ev("meals.forEach(m=>{m.ingredients=[]});%s.setItem('mealRotationGroceryViewV1','combined')" % st)
    ev('saveManualGroceryItems(%s)' % json.dumps([{'id': 't%d' % i, 'text': t, 'checked': False} for i, t in enumerate(TYPED)])); draw()
    tabs = lambda: p.locator('.grocery-store-tabs [role=tab]').all_inner_texts(); at = lambda t: ev("(()=>{const s=groceryShop().stores,id=groceryStoresFor([{text:%s}])[0];return s.list.find(x=>x.id===id)?.name})()" % json.dumps(t))
    names = lambda: sorted(p.evaluate("[...document.querySelectorAll('.grocery-aisle .grocery-fold-items>*')].map(e=>e.dataset.shopText)"))
    stores = lambda: ev('groceryShop().stores'); g = p.locator('[data-settings-group=groceries]')
    def settings(open_=True):
        if open_: p.click('#settings'); wait(500); g.evaluate('e=>{e.open=true}'); g.locator('[data-store-tabs]').scroll_into_view_if_needed(); wait(200)
        else: p.click('#settings') if p.locator('#settingsPanel .settings-footer button:visible').count() == 0 else p.locator('#settingsPanel .settings-footer button:visible').last.click(); wait(500)
    sw = g.locator('[data-store-tabs] input'); box = g.locator('.grocery-store-settings'); row = lambda n: box.locator('.grocery-store-row', has_text=n); tick = lambda n: (row(n).locator('input').click(), wait()); allsw = box.locator('label', has_text='Show an All tab')
    rows = lambda: [t.split('\n')[0] for t in box.locator('.grocery-store-row').all_inner_texts()]; dlg = p.locator('.grocery-store-pop')
    toast = p.locator('.serving-undo-toast'); undo = lambda: (ev("document.getElementById('undo').click()"), wait())
    # nothing named yet: off, and nothing under it
    ALL = names(); settings(); assert not sw.is_checked() and not box.is_visible(); shot('off')
    sw.click(); wait(); assert box.is_visible() and rows() == COMMON and not box.locator('input:checked:visible').count() and not allsw.is_visible() and 'two or more' in box.inner_text(); shot('on-empty')
    tick('Costco'); assert sw.is_checked() and 'Main store' in row('Costco').inner_text() and not box.locator('[aria-label="Edit Walmart"]').count(); assert not tabs()
    tick('WinCo'); assert rows() == COMMON and allsw.is_visible() and [s['name'] for s in stores()['list']] == ['Costco', 'WinCo']; shot('two')
    # what is bought there, by the pencil; a store of her own with a long name
    box.get_by_label('Edit WinCo').click(); wait(); dlg.locator('.grocery-section-item', has_text='Milk').locator('input').click(); dlg.get_by_label('All of Meat & seafood', exact=True).click(); dlg.get_by_role('button', name='Save store').click(); wait(); assert at('Milk') == at('2 lb bacon') == 'WinCo' and at('Baby spinach') == 'Costco'
    box.get_by_role('button', name='Add a store').click(); wait(); dlg.get_by_label('Store name').fill('Natural Grocers by Vitamin Cottage'); dlg.locator('.grocery-section-item', has_text='Paper towels').locator('input').click(); dlg.get_by_role('button', name='Save store').click(); wait(); assert rows() == COMMON + ['Natural Grocers by Vitamin Cottage'], rows()
    box.get_by_role('button', name='Add a store').scroll_into_view_if_needed(); shot('three'); assert g.evaluate('e=>e.scrollWidth<=e.clientWidth')
    r = [round(x) for x in box.locator('.grocery-store-row input').evaluate_all('x=>x.map(e=>e.getBoundingClientRect().left)')]; assert len(set(r)) == 1, r
    settings(False); draw(); assert tabs() == ['All', 'Costco', 'WinCo', 'Natural Grocers by Vitamin Cottage']; p.locator('.grocery-store-tabs [role=tab]', has_text='WinCo').click(); wait(); assert names() == ['2 lb bacon', 'Milk']
    # off: one plain list, ticks buy, no store in the editor; everything is kept; on again: the same tab is open
    was = stores(); settings(); sw.click(); wait(); assert not box.is_visible(); shot('off-again'); settings(False); draw(); assert not p.locator('.grocery-store-tabs,.grocery-store-tag,.grocery-pick-bar:visible').count() and names() == ALL and not ev('groceryPicking()'); shot('list-off')
    p.locator('.manual-grocery-item', has_text='Milk').locator('input[type=checkbox]').first.click(); wait(); assert ev("manualGroceryItems().find(i=>i.text==='Milk').checked"); p.locator('.manual-grocery-item', has_text='Milk').locator('input[type=checkbox]').first.click(); wait()
    assert ev('groceryStorePicker(()=>[{text:"Milk"}])') is None and ev('groceryLinkStore([{text:"Milk"}])===undefined')
    settings(); sw.click(); wait(); now = stores(); assert now == {**was, 'show': True} and rows()[-1].startswith('Natural'); settings(False); draw(); assert names() == ['2 lb bacon', 'Milk']; assert p.locator('.grocery-store-tabs [aria-selected=true]').inner_text() == 'WinCo'
    # unticked: its tab goes, its items go to the main store, and ticking it again brings everything back; Undo does too
    was = stores(); settings(); tick('WinCo'); assert not toast.count() and at('Milk') == 'Costco' and rows() == COMMON + ['Natural Grocers by Vitamin Cottage']; shot('unticked'); tick('WinCo'); assert at('Milk') == at('2 lb bacon') == 'WinCo'; now = stores(); assert now['tabs'] == was['tabs'] and now['of'] == was['of'] and now['rules'] == was['rules'] and now['at'] == was['at'] and not now['kept'], (now, was)
    was = stores(); tick('WinCo'); settings(False); undo(); assert stores() == was; settings(); assert row('WinCo').locator('input').is_checked()
    tick('Natural'); assert rows()[-1].startswith('Natural') and not row('Natural').locator('input').is_checked(); tick('Natural'); assert at('Paper towels').startswith('Natural')
    tick('Costco'); assert stores()['list'][0]['name'] == 'WinCo' and at('Baby spinach') == 'WinCo' and at('Milk') == 'WinCo'; tick('Costco'); assert stores()['list'][0]['name'] == 'Costco' and at('Baby spinach') == 'Costco' and at('Milk') == 'WinCo'
    # what went to another store meanwhile stays there
    tick('WinCo'); ev("(()=>{const s=groceryShop(),n=s.stores.list.find(x=>x.name.startsWith('Natural')).id;saveGroceryShop({...s,stores:{...s.stores,of:{...s.stores.of,milk:[n]}}})})()"); tick('WinCo'); assert at('Milk').startswith('Natural') and at('2 lb bacon') == 'WinCo'
    # all off, one by one: the switch stays on until she turns it off; then all back
    for n in ('Natural', 'WinCo', 'Costco'): tick(n)
    assert sw.is_checked() and box.is_visible() and not stores()['list'] and len(stores()['kept']) == 3; tick('Costco'); tick('WinCo'); assert at('2 lb bacon') == 'WinCo' and at('Baby spinach') == 'Costco'
    # a deleted store is forgotten; a common one stays in the list to tick
    box.get_by_label('Edit WinCo').click(); wait(); dlg.get_by_role('button', name='Delete store').click(); wait(); assert not row('WinCo').locator('input').is_checked(); tick('WinCo'); assert at('2 lb bacon') == 'Costco'
    settings(False); draw(); ev("document.getElementById('undo').click()"); wait(); assert tabs() == [], tabs(); ev("document.getElementById('redo').click()"); wait(); assert tabs() == ['All', 'Costco', 'WinCo']
    # saved in the master grocery list record (so in backups); a record from before the switch: on with stores, off without
    raw = json.loads(ev("%s.getItem('mealRotationIngredientMasterV1')" % st)); assert raw['shop']['stores']['show'] is True and raw['shop']['stores']['kept']
    for l, on in (([], False), (['Alpha'], True), (['Alpha', 'Beta'], True)):
        ev("saveIngredientMaster({...readIngredientMaster(),shop:{stores:{list:%s}}})" % json.dumps([{'id': 'store-%d' % i, 'name': n} for i, n in enumerate(l)])); assert ev('groceryStoreTabsOn()') is on
        draw(); assert tabs() == (['All'] + l if len(l) > 1 else [])
    ev("saveGroceryShop({stores:{list:[{id:'store-0',name:'Alpha'}],show:'x',kept:[null,{id:'store-0',name:'A'},{id:'store-9',name:' '},{id:'store-8',name:'alpha'},{id:'store-7',name:'Gamma',of:5,rules:null,at:7}]}})"); s = stores(); assert [k['name'] for k in s['kept']] == ['Gamma'] and 'show' not in s, s
    p.set_viewport_size({'width': 320, 'height': 640}); settings(); shot('small-open'); assert rows() == COMMON + ['Alpha', 'Gamma'], rows(); assert g.evaluate('e=>e.scrollWidth<=e.clientWidth'); tick('Gamma'); assert [x['name'] for x in stores()['list']] == ['Alpha', 'Gamma']; shot('small')
    assert not errors, errors; c.close(); print('PASS', name)


if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for f in (sys.argv[1:] or ['index.html', 'meal-rotation-test.html']): run(b, f)
        b.close()
