"""v840 (O26): Back in Edit recipe opened from a day card's meal actions stays in the app: no changes = closes back to Meals;
typed changes = 'Save meal changes before closing?' (Yes saves, No discards, Cancel keeps editing and a second Back asks again);
the check closes it and Back then leaves nothing behind. Run: python3 tests/v840_editor_back_browser.py"""
import sys; from pathlib import Path; sys.path.insert(0,str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
sb.fixture.HOOK += r'''window.o26={st:()=>({edit:editId,view:appViewSnapshot().view,notes:meals.find(m=>m.id===2)?.notes||'',dlg:[...document.querySelectorAll('[role=dialog]')].map(d=>d.textContent.slice(0,60))}),
 type:v=>{const e=document.getElementById('recipeNotes');e.value=v;e.dispatchEvent(new Event('input',{bubbles:true}))}};'''
def open_editor(p):
    if not p.get_by_role('button',name='Edit recipe').first.is_visible():
        p.locator('.plan-meal-card').first.get_by_role('button',name='Meal actions for Chili-Garlic Broth Bowls').click(); p.wait_for_timeout(500)
    p.get_by_role('button',name='Edit recipe').first.click(); p.wait_for_timeout(900)
    s=p.evaluate('o26.st()'); assert s['edit']==2,s; return s
def prompt(p): return p.get_by_role('dialog').filter(has_text='Save meal changes before closing?')
def run(b,name):
    c,p,errors,_=sb.open_page(b,name); p.set_viewport_size({'width':360,'height':780})
    start=p.evaluate('o26.st()')['view']
    # no changes: Back closes to the day cards
    open_editor(p); p.go_back(); p.wait_for_timeout(900); s=p.evaluate('o26.st()'); assert s['edit'] is None and s['view']==start and not s['dlg'] and p.url.endswith(name),(s,p.url)
    # typed, Back -> question; Cancel keeps editing; Back again asks again; No discards
    open_editor(p); p.evaluate("o26.type('TYPED ONE')"); p.go_back(); p.wait_for_timeout(900)
    assert prompt(p).count()==1 and p.url.endswith(name); p.screenshot(path='/tmp/v840-prompt.png')
    prompt(p).get_by_role('button',name='Cancel').click(); p.wait_for_timeout(500); s=p.evaluate('o26.st()'); assert s['edit']==2 and p.evaluate("document.getElementById('recipeNotes').value")=='TYPED ONE',s
    p.go_back(); p.wait_for_timeout(900); assert prompt(p).count()==1
    prompt(p).get_by_role('button',name='No').click(); p.wait_for_timeout(900); s=p.evaluate('o26.st()'); assert s['edit'] is None and s['view']==start and 'TYPED' not in s['notes'],s
    # typed, Back -> Yes saves and returns to the day cards
    open_editor(p); p.evaluate("o26.type('SAVED NOTE')"); p.go_back(); p.wait_for_timeout(900)
    prompt(p).get_by_role('button',name='Yes').click(); p.wait_for_timeout(1200); s=p.evaluate('o26.st()'); assert s['edit'] is None and s['view']==start and s['notes']=='SAVED NOTE' and p.url.endswith(name),s
    # the check closes it; a Back afterwards does not reopen or ask anything
    open_editor(p); p.evaluate("o26.type('BY CHECK')"); p.locator('#save').click(); p.wait_for_timeout(1200); s=p.evaluate('o26.st()'); assert s['edit'] is None and s['notes']=='BY CHECK',s
    assert p.evaluate('!history.state?.mealRotationEditor'),'editor history step left behind'
    # the other day-card windows that left the app on Back: last cooked date, Groceries, Needs Adjusting
    for label,dlg_name in [('Edit last cooked date for Chili-Garlic Broth Bowls','Edit last cooked date'),('Groceries',None),('Adjust: Chili-Garlic Broth Bowls','Needs Adjusting')]:
        if not p.get_by_role('button',name='Edit recipe').first.is_visible():
            p.locator('.plan-meal-card').first.get_by_role('button',name='Meal actions for Chili-Garlic Broth Bowls').click(); p.wait_for_timeout(500)
        for how in ('back','x'):
            p.locator('.plan-meal-card').first.get_by_role('button',name=label,exact=True).first.click(); p.wait_for_timeout(700)
            assert p.locator('[aria-modal=true]:visible').count()>=1,(label,'not opened')
            if how=='back': p.go_back()
            else: p.locator('[aria-modal=true]:visible').last.get_by_role('button',name='Cancel').last.click()
            p.wait_for_timeout(800)
            assert p.url.endswith(name) and p.locator('[aria-modal=true]:visible').count()==0 and p.evaluate('o26.st()')['view']==start,(label,how,p.url)
            assert p.evaluate('!history.state?.mealRotationGroupDialog'),(label,how,'history step left behind')
    assert not errors,errors; print('PASS',name,'v840'); c.close()
with sync_playwright() as pw:
    b=pw.chromium.launch(args=['--no-sandbox'])
    for n in ('index.html','meal-rotation-test.html'): run(b,n)
    b.close()
