"""v811 (S155): a one-time meal is renamed in place, has its own grocery list and can be saved as a recipe (full-page editor).
Run: python3 tests/v811_one_time_simple_browser.py"""
import sys; from pathlib import Path; sys.path.insert(0,str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
sb.fixture.HOOK += r'''window.ot={
 make:()=>{const plan=mealPlans.find(p=>p.id===activePlanId);const e=getDisplayedWeekdayMealsForPlan(plan).find(x=>!x.linkedTo);withSchedulingPlan(plan.id,()=>saveOneTimeMeal(e.day,e.cat==='@day'?null:e.cat,'Family night',['2 lb ground beef']));showTop=true;allMealsActive=false;groceryTabActive=false;aiTabActive=false;render();return e.day},
 entry:d=>{const plan=mealPlans.find(p=>p.id===activePlanId);const e=recipePlanEntries(plan.id).find(x=>x.day===d&&x.meal.temporaryMeal);return e&&{name:e.meal.name,ing:e.meal.ingredients,id:e.meal.id}},
 slot:d=>{const plan=mealPlans.find(p=>p.id===activePlanId);const e=recipePlanEntries(plan.id).find(x=>x.day===d&&!x.linkedTo);return e&&{name:e.meal.name,temp:!!e.meal.temporaryMeal,id:e.meal.id}},
 state:()=>({editor:!!document.querySelector('#editor .editor'),page:document.getElementById('editor').classList.contains('meal-editor-page'),dialog:[...document.querySelectorAll('[role=dialog]')].filter(d=>d.offsetWidth).length})
};'''
def run(b,name):
    c,p,errors,_=sb.open_page(b,name); p.set_viewport_size({'width':360,'height':780})
    day=p.evaluate('ot.make()'); p.wait_for_timeout(500)
    card=p.locator('.plan-meal-card',has_text='Family night').first
    card.locator('.plan-card-toggle, .plan-expand, button[aria-expanded]').first.click(); p.wait_for_timeout(500)
    labels=[t.strip() for t in card.locator('.shared-meal-action-grid button').all_inner_texts()]; assert {'Edit meal','Groceries','Save as recipe','Change meal'}<=set(labels) and 'Edit recipe' not in labels, labels
    card.screenshot(path='/tmp/v811-ot-card.png')
    card.get_by_role('button',name='Edit meal').click(); p.wait_for_timeout(400)
    card=p.locator('.plan-meal-card').filter(has=p.locator('.one-time-rename')).first
    inp=card.locator('.one-time-rename input'); assert inp.is_visible(); card.screenshot(path='/tmp/v811-ot-rename.png')
    inp.fill('Pizza night'); card.get_by_role('button',name='Save name').click(); p.wait_for_timeout(500)
    assert p.evaluate('d=>ot.entry(d)',day)['name']=='Pizza night'
    card=p.locator('.plan-meal-card',has_text='Pizza night').first
    if not card.get_by_role('button',name='Groceries').is_visible(): card.locator('.plan-card-toggle, .plan-expand, button[aria-expanded]').first.click(); p.wait_for_timeout(400)
    card.get_by_role('button',name='Groceries').click(); p.wait_for_timeout(500)
    dlg=p.locator('.simple-side-groceries'); assert dlg.is_visible(); dlg.screenshot(path='/tmp/v811-ot-groc.png')
    p.keyboard.press('Escape'); p.wait_for_timeout(300)
    if p.locator('.simple-side-groceries').count(): p.locator('.simple-side-groceries').get_by_role('button',name='Cancel').first.click(); p.wait_for_timeout(300)
    card=p.locator('.plan-meal-card',has_text='Pizza night').first
    if not card.get_by_role('button',name='Save as recipe').is_visible(): card.locator('.plan-card-toggle, .plan-expand, button[aria-expanded]').first.click(); p.wait_for_timeout(400)
    card.get_by_role('button',name='Save as recipe').click(); p.wait_for_timeout(800)
    st=p.evaluate('ot.state()'); assert st['editor'] and st['page'] and st['dialog']==0, st
    assert p.evaluate("[document.getElementById('name')?.value,document.getElementById('ingredients')?.value,!!document.getElementById('scheduledOneTime')]")==['Pizza night','2 lb ground beef',False]
    p.screenshot(path='/tmp/v811-ot-asrecipe.png')
    p.locator('#editor .editor>.actions').get_by_role('button',name='Save').click(); p.wait_for_timeout(1000)
    assert not p.evaluate('ot.state()')['editor']; sl=p.evaluate('d=>ot.slot(d)',day); assert sl['name']=='Pizza night' and not sl['temp'], sl
    assert not errors, errors
    print('PASS',name,'v811 simple one-time meals'); c.close()
with sync_playwright() as pw:
    b=pw.chromium.launch()
    for n in ('index.html','meal-rotation-test.html'): run(b,n)
    b.close()
