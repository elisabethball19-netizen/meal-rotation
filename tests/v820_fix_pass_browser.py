"""v820: S179 small one-text-box windows open pinned near the top and do not move when the keyboard opens (to-do, rename,
edit ingredient); bigger windows stay centred. S180 marinade to-do timing (longest time; 'at least' or over 10 hours = day before).
Run: python3 tests/v820_fix_pass_browser.py"""
import sys; from pathlib import Path; sys.path.insert(0,str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
sb.fixture.HOOK += r'''window.e20={raw:m=>automaticPrepSources(m).marinade,open:()=>{const m=meals.find(x=>!x.temporaryMeal&&!x._scheduledEditorDraft);openEditor(m.id,false)},
 ma:t=>automaticPrepSources({id:'m'+Math.random(),name:'T',ingredients:['1 lb chicken'],instructions:[t]}).marinade,
 field:t=>automaticPrepSources({id:'f'+Math.random(),name:'T',ingredients:['1 lb chicken'],marinate:t,instructions:['Grill.']}).marinade,
 ing:()=>{editGroceryIngredientDialog('2 limes');return 0},
 add:()=>openAddRecipeToGroceries(meals.find(m=>(m.ingredients||[]).length>1))};'''
CASES=[('Marinate for 1 to 2 hours.',{'daysBefore':0,'hoursBefore':2}),('Marinate for 2 to 8 hours.',{'daysBefore':0,'hoursBefore':8}),
 ('Marinate 12 hrs. in the fridge.',{'daysBefore':1}),('Marinate for at least 30 minutes, or up to overnight.',{'daysBefore':1}),
 ('Pour the marinade over the pork and refrigerate for at least 2 hours or up to 3 days.',{'daysBefore':1}),
 ('Toss with the marinade. Cover and refrigerate for at least 2 hours, or up to 8. Lift the chicken from the marinade, cover, and grill for 15 minutes.',{'daysBefore':1}),
 ('Marinate for 1 hour. The beef should still be moist.',{'daysBefore':0,'hoursBefore':1}),('Marinate overnight.',{'daysBefore':1})]
def top(p,sel): return round(p.evaluate("s=>[...document.querySelectorAll(s)].pop().querySelector(':scope>div,:scope>[role=dialog]').getBoundingClientRect().top",sel))
def check_pinned(p,sel,shot):
    p.wait_for_timeout(400); a=top(p,sel); p.screenshot(path=shot)
    p.set_viewport_size({'width':360,'height':430}); p.wait_for_timeout(400); b=top(p,sel)   # the keyboard takes ~350px
    p.set_viewport_size({'width':360,'height':780}); p.wait_for_timeout(300)
    assert a==b and a<120,(sel,a,b)
def run(b,name):
    c,p,errors,_=sb.open_page(b,name); p.set_viewport_size({'width':360,'height':780})
    for t,want in CASES: got=p.evaluate('t=>e20.ma(t)',t); assert got==want,(t,got,want)
    assert p.evaluate("e20.field('12h-24h')")=={'daysBefore':1} and p.evaluate("e20.field('1-2')")=={'daysBefore':0,'hoursBefore':2}
    assert p.evaluate("()=>e20.raw({id:'s1',name:'T',ingredients:['1 lb chicken'],marinate:'1-2',instructions:['Rub the marinade over the chicken.','Let rest in the fridge at least 2 hours (or up to 8 hours).']})")=={'daysBefore':1}  # v822: steps win
    # to-do window: pinned; first and later opens
    p.evaluate('e20.open()'); p.wait_for_timeout(1000)
    p.locator('#recipeMakeAhead .todo-header-add').click(); check_pinned(p,'.preparation-task-dialog','/tmp/v820-todo-add.png')
    d=p.locator('.preparation-task-dialog'); d.get_by_label('What to prepare').fill('Marinate the pork shoulder overnight in the fridge with the achiote paste'); d.get_by_role('button',name='Save to-do').click(); p.wait_for_timeout(400)
    for k in range(3):
        p.locator('#recipeMakeAhead .prep-task-tap').first.click(); check_pinned(p,'.preparation-task-dialog','/tmp/v820-todo-edit.png')
        p.locator('.preparation-task-dialog').get_by_role('button',name='Cancel to-do').click(); p.wait_for_timeout(300)
    assert not errors,errors; c.close()
    # edit ingredient window: pinned; Add to groceries (a list): stays centred
    c,p,errors,_=sb.open_page(b,name); p.set_viewport_size({'width':360,'height':780})
    p.evaluate('e20.ing()'); p.wait_for_timeout(400); assert p.locator('.keyboard-pinned').count()==1; p.screenshot(path='/tmp/v820-ingredient.png'); p.keyboard.press('Escape'); p.wait_for_timeout(300)
    p.evaluate('e20.add()'); p.wait_for_timeout(400); p.locator('.add-to-groceries-dialog input[type=text]').focus(); p.wait_for_timeout(300)
    assert p.locator('.add-to-groceries-dialog.keyboard-pinned').count()==0
    assert not errors,errors
    print('PASS',name,'v820'); c.close()
with sync_playwright() as pw:
    b=pw.chromium.launch()
    for n in ('index.html','meal-rotation-test.html'): run(b,n)
    b.close()
