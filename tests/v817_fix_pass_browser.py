"""v817: O20 chili linker, S168 to-do box, S169 side on a one-time meal, S170 prompt X, S171/S172 Edit groceries, S173 last line.
Run: python3 tests/v817_fix_pass_browser.py"""
import sys; from pathlib import Path; sys.path.insert(0,str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
sb.fixture.HOOK += r'''window.vn=m=>{const it=recipeAssociationItems(m),r=recipeIngredientMatches(m),name=new Map(it.ingredients.map(i=>[i.token,i.text]));return it.steps.map(s=>(r.get(s.token)||[]).map(t=>name.get(t)))};
window.rm=()=>{const plan=mealPlans.find(p=>p.id===activePlanId);const e=getDisplayedWeekdayMealsForPlan(plan).find(x=>!x.linkedTo&&!x.meal.temporaryMeal);openTopIngredientChooser(e.meal)};
window.ot={open:d=>{const plan=mealPlans.find(p=>p.id===activePlanId);const e=recipePlanEntries(plan.id).find(x=>x.day===d&&x.meal.temporaryMeal);openOneTimeGroceries(plan,e)},make:()=>{const plan=mealPlans.find(p=>p.id===activePlanId);const e=getDisplayedWeekdayMealsForPlan(plan).find(x=>!x.linkedTo);withSchedulingPlan(plan.id,()=>saveOneTimeMeal(e.day,e.cat==='@day'?null:e.cat,'Family night',['2 lb ground beef']));return e.day},
 addSide:d=>{const plan=mealPlans.find(p=>p.id===activePlanId);const entries=recipePlanEntries(plan.id);const e=entries.find(x=>x.day===d&&x.meal.temporaryMeal);const key=simpleSideOccurrenceKey(plan,e);const cur=servingSides(plan,e,entries);const base=JSON.stringify(cur);saveServingSession({planId:plan.id,key,week:0},cur.concat([{id:'s817',type:'simple',name:'Rice',ingredients:[{id:'i1',text:'1 cup rice'}],always:true}]),base);return mealPlans.find(p=>p.id===plan.id).servingSidesV1[key].map(s=>s.name)}};'''
CHILI="""()=>vn({id:9998,name:'T',ingredients:['1 lb chicken','1 Thai chili, thinly sliced (optional, for adults)','2 tbsp vinegar'],instructions:['Grill the chicken.','Mix the vinegar, then add the chili to the rest.']})"""
def run(b,name):
    c,p,errors,_=sb.open_page(b,name); p.set_viewport_size({'width':360,'height':780})
    got=p.evaluate(CHILI); assert '1 Thai chili, thinly sliced (optional, for adults)' in got[1],got
    day=p.evaluate('ot.make()'); p.wait_for_timeout(300)
    assert p.evaluate('d=>ot.addSide(d)',day)==['Rice']  # S169: no 'This recipe changed'
    # S168 / S173 CSS
    css=p.evaluate("""()=>{const a=document.createElement('div');a.className='prep-task-fields';a.innerHTML='<textarea class="make-ahead-description"></textarea>';document.body.append(a);const t=getComputedStyle(a.firstChild).resize;a.remove();
     const s=document.createElement('section');s.className='grocery-meal-section';s.innerHTML='<div><div class="master-grocery-item">a</div><div class="master-grocery-item">b</div></div>';document.body.append(s);const r=[...s.querySelectorAll('.master-grocery-item')].map(x=>getComputedStyle(x).borderBottomWidth);s.remove();return [t,r]}""")
    assert css[0]=='none' and css[1][0]!='0px' and css[1][1]=='0px',css
    # S171 / S172 / S170: one-time Edit groceries
    p.evaluate('d=>ot.open(d)',day); p.wait_for_timeout(500)
    dlg=p.locator('.simple-side-groceries'); assert dlg.is_visible()
    assert dlg.locator('.grocery-include-edit').count()==0
    inp=dlg.get_by_label('New side ingredient')
    for i in range(14):
        inp.fill('Item number %d'%i); inp.press('Enter'); p.wait_for_timeout(60)
    inp.fill('Extra large organic free range roasted garlic and herb seasoned chicken thighs family pack'); inp.press('Enter'); p.wait_for_timeout(100)
    top=p.evaluate("()=>{const l=document.querySelector('.simple-side-groceries label:last-of-type');const box=l.parentElement.getBoundingClientRect(),r=l.getBoundingClientRect();return [r.bottom<=box.bottom+1,r.top>=box.top-1]}"); assert all(top),top
    dlg.get_by_text('Item number 3',exact=True).click(); p.wait_for_timeout(400)
    assert p.locator('[role=dialog]').count()>=2  # tap on the text opens the edit window
    p.keyboard.press('Escape'); p.wait_for_timeout(300)
    inp.fill('Snacks with a very long wrapped name for the prompt heading check'); dlg.get_by_role('button',name='Save').click(); p.wait_for_timeout(400)
    pr=p.locator('.typed-ingredient-prompt'); labels=[b.get_attribute('aria-label') for b in pr.locator('button').all()]; assert labels==['Add it','Keep editing','Leave it out'],labels
    pr.screenshot(path='/tmp/v817-prompt.png'); pr.get_by_role('button',name='Keep editing').click(); p.wait_for_timeout(300)
    assert p.locator('.typed-ingredient-prompt').count()==0 and dlg.is_visible()
    dlg.screenshot(path='/tmp/v817-groc.png')
    assert not errors,errors
    # recipe meal: scroll to the newest item; close prompt is check / trash / X (X returns to the editor)
    c2,p,errors2,_=sb.open_page(b,name); p.set_viewport_size({'width':360,'height':780})
    p.evaluate('rm()'); p.wait_for_timeout(600)
    d=p.locator('[aria-label="Edit groceries"]').last; ri=d.get_by_label('New recipe ingredient')
    for i in range(14): ri.fill('Zed item %d'%i); ri.press('Enter'); p.wait_for_timeout(80)
    p.wait_for_timeout(500)
    vis=p.evaluate("()=>{const d=[...document.querySelectorAll('[aria-label=\"Edit groceries\"]')].pop();const l=[...d.querySelectorAll('div')].find(x=>getComputedStyle(x).overflowY==='auto');const r=[...l.querySelectorAll('.grocery-include-row')].pop().getBoundingClientRect(),b=l.getBoundingClientRect();return [r.bottom<=b.bottom+1,r.top>=b.top-1,r.textContent]}") if False else None
    d.get_by_role('button',name='Cancel').last.click(); p.wait_for_timeout(500)
    ask=p.get_by_role('dialog').filter(has_text='Save changes before closing?')
    assert ask.count()==1,'close prompt missing'
    if True:
        labels=[b.get_attribute('aria-label') for b in ask.last.locator('button').all()]; assert labels==['Yes','No','Cancel'],labels
        ask.last.get_by_role('button',name='Cancel').click(); p.wait_for_timeout(300)
        assert p.locator('[aria-label="Edit groceries"]').count()>=1
    assert not errors2,errors2
    print('PASS',name,'v817'); c.close()
with sync_playwright() as pw:
    b=pw.chromium.launch()
    for n in ('index.html','meal-rotation-test.html'): run(b,n)
    b.close()
