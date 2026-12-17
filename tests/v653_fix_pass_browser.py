"""v653: fixes from the v652 phone test. Picking Leftovers on a day whose next week is pinned to Leftovers works (no
'No different eligible meal' error); Manual reorder shows drag handles where the boxes were, pins stay, no pinned line or
caption, Done on the Paused bar; names reserve only their icons' room and wrap the same open or closed; mix rows have no
pin column; open card in a pin row keeps full labels.
Run: python3 tests/v653_fix_pass_browser.py [shots-dir]"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import importlib.util
_argv = sys.argv[:]; sys.argv = sys.argv[:1] + ['/tmp/v652-unused']
_spec = importlib.util.spec_from_file_location('v652t', str(Path(__file__).parent / 'v652_select_redesign_browser.py'))
v652 = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(v652); sys.argv = _argv
sb = v652.sb
SHOTS = Path(sys.argv[1] if len(sys.argv) > 1 else '/tmp/v653t'); SHOTS.mkdir(parents=True, exist_ok=True)
sb.fixture.HOOK += r'''window.v21={
 sel:(d,id,occ)=>{try{applyRecipeBulk([String(id)],{},{mealSelection:{planId:activePlanId,week:0,day:d,category:null,mealId:String(id),occasional:occ},render:false});renderList();return 'ok'}catch(e){return 'ERR '+e.message}},
 info:d=>{const plan=mealPlans.find(p=>p.id===activePlanId);const f=x=>x.filter(e=>e.day===d&&!e.linkedTo).map(e=>[e.meal?.name,slotPinned(plan,e)]);return [f(getDisplayedWeekdayMealsForPlan(plan)),f(previewMealPlanAdvance(null,null,plan.id).entries)]},
 pin:d=>{const plan=mealPlans.find(p=>p.id===activePlanId);const e=getDisplayedWeekdayMealsForPlan(plan).find(x=>x.day===d&&x.occasional&&!x.linkedTo);setSlotPin(plan,e,true);saveActiveMealPlan();persist();renderList()},
 lid:()=>leftoversCardMeal().id,
 mixes:pid=>{const base=Date.now();if(!cats.includes('Mixes'))cats.push('Mixes');meals.push({id:base,name:'Taco Seasoning',cat:'Mixes',rotation:true,ingredients:['1 tbsp chili powder'],spiceMix:{source:''}},{id:base+1,name:'Beef Carnitas Mix',cat:'Mixes',rotation:true,ingredients:['1 tsp cumin'],spiceMix:{source:'recipe:'+pid}});persist();masterExpandedCategories.clear();masterExpandedCategories.add('Mixes');for(const s of ['rotation','up-next'])setMasterRecipeSectionOpen('Mixes',s,true);renderList()},
 pausedId:c=>meals.find(m=>m.cat===c&&m.recipeStatus==='up-next').id,
 pad:sel=>{const l=document.querySelector(sel+' .shared-meal-name-line');return [l.style.paddingRight,Math.round(l.querySelector('.master-category-meal-name').getBoundingClientRect().height)]}};'''


def run(browser, name):
    c, p, errors, prefix = sb.open_page(browser, name, width=360)
    ev = p.evaluate; tag = 'test' if 'test' in name else 'app'
    # 1. Saturday: Leftovers pinned, one-time Test this week, pick Leftovers again -> works, pin kept
    d = 'Saturday'; ev('v13.left()'); lid = ev('v21.lid()')
    assert ev('([d,i])=>v21.sel(d,i,true)', [d, lid]) == 'ok'; ev('d=>v21.pin(d)', d)
    ev('v16.meals()'); p.wait_for_timeout(300); ev('(d)=>v16.dayChooser(d)', d); p.wait_for_timeout(500)
    p.locator('[role=dialog]').last.locator('button[aria-label="Create New Meal"]').click(); p.wait_for_timeout(600)
    p.locator('#name').evaluate("n=>{n.value='Test';n.dispatchEvent(new Event('input',{bubbles:true}))}")
    p.locator('#scheduledOneTime').check(force=True); p.locator('#save').click(force=True); p.wait_for_timeout(700)
    assert ev('d=>v21.info(d)', d)[0][0][0] == 'Test'
    assert ev('([d,i])=>v21.sel(d,i,true)', [d, lid]) == 'ok', 'Leftovers replaces the one-time meal'
    now, nxt = ev('d=>v21.info(d)', d); assert now == [['Leftovers', True]] and nxt == [['Leftovers', True]], (now, nxt)
    # 2. Manual reorder session
    cat = ev('v16.setup2()'); ev('(c)=>v20.open(c)', cat); p.wait_for_timeout(700)
    card = p.locator('.master-category-card[data-category="%s"]' % cat)
    card.locator('.group-section-sort').click(); p.wait_for_timeout(400)
    p.locator('.keep-meal-choice', has_text='Manual reorder').click(); p.wait_for_timeout(800)
    sec = card.locator('[data-recipe-section="up-next"]')
    assert sec.locator('.organize-drag-handle').count() == sec.locator('.master-category-meal').count() >= 2
    assert sec.locator('.recipe-bulk-check').count() == 0 and sec.locator('.recipe-up-next-star').count() == 0 and sec.locator('.pin-watermark').count() == 0  # v656: no watermark; a line + caption divide pinned meals
    assert card.locator('.pin-reorder-caption,.pin-divider-above').count() == 2  # v656: line + caption in every mode
    h = sec.locator('.organize-drag-handle').first.bounding_box(); b = card.locator('[data-recipe-section="rotation"] .recipe-bulk-check').first.bounding_box()
    assert abs(h['x'] + h['width'] / 2 - (b['x'] + b['width'] / 2)) <= 3, ('handle sits where the box is', h, b)
    p.screenshot(path=str(SHOTS / (tag + '-1-reorder.png')))
    sec.locator('.organize-mode-done').click(); p.wait_for_timeout(500)
    assert ev('v20.bulk()') == [False, 0] and sec.locator('.row-select-check').count() >= 2
    # 3. names reserve only their icons' room; rotation rows wrap the same open or closed
    rsel = '.master-category-card[data-category="%s"] [data-recipe-section="rotation"] .master-category-meal' % cat
    closed = ev('s=>v21.pad(s)', rsel)
    card.locator('[data-recipe-section="rotation"] .group-recipe-toggle').first.click(); p.wait_for_timeout(600)
    assert ev('s=>v21.pad(s)', rsel) == closed, closed
    card.locator('[data-recipe-section="rotation"] .group-recipe-toggle').first.click(); p.wait_for_timeout(400)
    psel = '.master-category-card[data-category="%s"] [data-recipe-section="up-next"] .master-category-meal' % cat
    assert int(ev('s=>v21.pad(s)', psel)[0].rstrip('px')) < 100, 'paused rows reserve less than the old 100px'
    # 4. mixes: paused mix row has no pin column, name not squeezed
    ev('i=>v21.mixes(i)', ev('c=>v21.pausedId(c)', cat)); p.wait_for_timeout(600)
    mrow = p.locator('.master-category-card[data-category="Mixes"] [data-recipe-section="up-next"] .master-category-meal').first
    nb = mrow.locator('.master-category-meal-name').bounding_box(); cb = mrow.locator('.row-select-check').bounding_box()
    assert nb['x'] >= cb['x'] + cb['width'] and nb['height'] < 30 and not mrow.locator('.recipe-up-next-star').is_visible(), (nb, cb)
    p.screenshot(path=str(SHOTS / (tag + '-2-mixes.png')))
    assert not errors, errors
    c.close(); print('PASS', name, 'v653 fix pass')


if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for nm in ('index.html', 'meal-rotation-test.html'):
            run(b, nm)
