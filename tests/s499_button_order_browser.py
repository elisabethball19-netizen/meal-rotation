"""S499 (was S488, S491): the order of the buttons as seen on screen, on a meal card, its side, an Other meal and a recipe row on Recipes, with labels and
with icons only, Ask AI on and off. No Change side. Run: python3 tests/s499_button_order_browser.py (shots in /tmp/s488)"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
OUT = Path('/tmp/s488'); OUT.mkdir(exist_ok=True)
sb.fixture.HOOK += r'''window.al={
 setup:()=>{meals.find(m=>m.id===12).name='Green vegetables with a long name';const s=groupServingSides(meals.find(m=>m.id===2));s.push({id:'s1',type:'fixed',always:true,mealId:'12',recipeId:'12'});saveGroupServingRules(meals.find(m=>m.id===2),s);const plan=mealPlans.find(p=>p.id===activePlanId);saveExtraMeals(plan,[{id:'x1',mealId:'12',name:'Green vegetables'}])},
 set:(labels,ai)=>{localStorage.setItem(ACTION_LABELS_KEY,labels?'on':'off');applyActionLabels();window.aiOff=!ai},
 show:top=>{showTop=top;allMealsActive=groceryTabActive=aiTabActive=false;renderList({readOnly:true})},
 key:()=>AI_FEATURES_KEY,ai:on=>{localStorage.setItem(AI_FEATURES_KEY,on?'on':'off')},isOn:()=>aiFeaturesOn()
};'''
SEEN = '''g=>[...g.children].map(b=>{const r=b.getBoundingClientRect();return [(b.getAttribute('aria-label')||'').split(':')[0].split(' about ')[0],Math.round(r.left),Math.round(r.top-g.getBoundingClientRect().top)]}).sort((a,b)=>a[2]-b[2]||a[1]-b[1])'''
def run(b, name):
    tag = name.split('.')[0]; c, p, errors, _ = sb.open_page(b, name); p.set_viewport_size({'width': 360, 'height': 800}); ev = p.evaluate; ev('al.setup()'); p.add_style_tag(content='#aiToast{display:none!important}')
    def grids():
        out = {}; ev('al.show(true)'); p.wait_for_timeout(300); k = sb.card(p, 2).first
        if not k.locator('.serving-sides-box').first.is_visible(): k.locator('.meal-actions-toggle').first.click(); p.wait_for_timeout(400)
        k = sb.card(p, 2).first; tg = k.locator('.inline-side-row .side-arrow-toggle').first
        if tg.get_attribute('aria-expanded') != 'true': tg.click(); p.wait_for_timeout(400)
        k = sb.card(p, 2).first; out['card'] = k.locator('.shared-meal-action-grid:not(.side-action-grid)').first.evaluate(SEEN); out['side'] = k.locator('.side-action-grid').first.evaluate(SEEN)
        p.screenshot(path=OUT / f'{tag}-{labels}-{ai}-card.png')
        x = p.locator('.extra-meal-row').first
        if x.locator('.side-arrow-toggle').get_attribute('aria-expanded') != 'true': x.locator('.side-arrow-toggle').click(); p.wait_for_timeout(500)
        out['other'] = p.locator('.extra-meal-row .side-action-grid').first.evaluate(SEEN)
        ev('al.show(false)'); p.wait_for_timeout(400); h = p.locator('.master-category-header', has_text='Rice').first
        if not p.locator('.group-recipe-toggle').count() or not p.locator('.group-recipe-toggle').first.is_visible(): h.click(); p.wait_for_timeout(400)
        t = p.locator('.group-recipe-toggle').first
        if t.get_attribute('aria-expanded') != 'true': t.click(); p.wait_for_timeout(400)
        out['recipes'] = p.locator('.group-inline-actions').first.evaluate(SEEN); return out
    ORDER = {'card': ['Edit recipe', 'Groceries', 'Empty day', 'Scale', 'Change meal', 'Adjust', 'Ask AI', 'Favorite'], 'side': ['Edit recipe', 'Groceries', 'Skip side', 'Scale', 'Ask AI', 'Adjust'],
             'other': ['Edit recipe', 'Groceries', 'Skip meal', 'Scale', 'Pin', 'Adjust', 'Ask AI'], 'recipes': ['Edit recipe', 'Groceries', 'Schedule meal', 'Scale', 'Pause Chili-Garlic Broth Bowls', 'Adjust', 'Ask AI', 'Add to favorites']}
    for labels in (True, False):
        for ai in (True, False):
            ev('([l])=>al.set(l,true)', [labels]); ev('o=>al.ai(o)', ai); assert ev('al.isOn()') == ai
            for where, on in grids().items(): assert [x[0] for x in on] == [x for x in ORDER[where] if ai or x != 'Ask AI'], (where, labels, ai, on)
    assert not errors, errors; print(name, 'PASS'); c.close()
with sync_playwright() as pw:
    b = pw.chromium.launch()
    for name in ['index.html', 'meal-rotation-test.html']: run(b, name)
    b.close()
