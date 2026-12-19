"""v840: S204 Undo after saving a new recipe removes it (no empty 'Untitled meal' left, also after reload); Redo brings it back.
S207 Save with no name shows 'Give this recipe a name before saving.' and keeps the editor open. Run: python3 tests/v840_new_recipe_browser.py"""
import sys; from pathlib import Path; sys.path.insert(0,str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
sb.fixture.HOOK += r'''window.s4={add:()=>{const c=cats.find(Boolean);setMasterCategoriesView(true);showTop=false;render();addRecipeToGroup(c,null,true);return c},
 st:()=>({names:meals.map(m=>String(m.name||'').trim()),edit:editId}),
 name:v=>{const e=document.getElementById('name');e.value=v;e.dispatchEvent(new Event('input',{bubbles:true}))}};'''
def run(b,name):
    c,p,errors,_=sb.open_page(b,name); start=p.evaluate('s4.st()')['names']
    # S207: no name -> message, editor stays, nothing added
    p.evaluate('s4.add()'); p.wait_for_timeout(800); p.locator('#save').click(); p.wait_for_timeout(600)
    assert p.get_by_text('Give this recipe a name before saving.').count()==1
    p.get_by_role('button',name='OK').last.click(); p.wait_for_timeout(400); assert p.evaluate('s4.st()')['edit'] is not None
    # S204: name, save, Undo -> gone; Redo -> back
    p.evaluate("s4.name('Brand New Dish')"); p.locator('#save').click(); p.wait_for_timeout(1000)
    s=p.evaluate('s4.st()'); assert 'Brand New Dish' in s['names'] and '' not in s['names'],s
    p.get_by_role('button',name='Undo',exact=True).first.click(); p.wait_for_timeout(800)
    s=p.evaluate('s4.st()'); assert 'Brand New Dish' not in s['names'] and '' not in s['names'] and sorted(s['names'])==sorted(start),s
    p.get_by_role('button',name='Redo',exact=True).first.click(); p.wait_for_timeout(800)
    assert 'Brand New Dish' in p.evaluate('s4.st()')['names']
    p.get_by_role('button',name='Undo',exact=True).first.click(); p.wait_for_timeout(800); p.reload(); p.wait_for_timeout(1500)
    assert '' not in p.evaluate('s4.st()')['names']
    assert not errors,errors; print('PASS',name,'v840 new recipe'); c.close()
with sync_playwright() as pw:
    b=pw.chromium.launch(args=['--no-sandbox'])
    for n in ('index.html','meal-rotation-test.html'): run(b,n)
    b.close()
