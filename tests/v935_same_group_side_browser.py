"""v935 (S258): a recipe side from the main meal's own group sits beside the main meal; before, it took the main meal's slot and the main meal vanished.
Real Add side, then groceries, next week's preview, Skip / Restore meal, swapped day, starting the next week, reload, Undo; also an old-style linked recipe.
Run: python3 tests/v935_same_group_side_browser.py (360px shots in /tmp/v935)"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
from start_week_window_helper import register, enter_due_window
OUT = Path('/tmp/v935'); OUT.mkdir(exist_ok=True)
sb.fixture.HOOK += r'''window.sg={
 plan:()=>mealPlans.find(p=>p.id===activePlanId),
 show:()=>{showTop=true;allMealsActive=false;groceryTabActive=false;aiTabActive=false;localStorage.setItem(ACTION_LABELS_KEY,'on');applyActionLabels();renderList({readOnly:true})},
 two:()=>{weekdayCategories.Thursday=['Rice'];sg.plan().weekdayCategories=JSON.parse(JSON.stringify(weekdayCategories));saveActiveMealPlan();persist();sg.show()},
 map:es=>es.filter(e=>!e.emptyWeek).map(e=>[e.day,e.cat,e.meal.name,e.linkedTo==null?'':meals.find(m=>String(m.id)===String(e.linkedTo))?.name||'?']),
 now:()=>sg.map(recipePlanEntries(activePlanId)), next:()=>sg.map(previewMealPlanAdvance(null,null,activePlanId).entries),
 groc:()=>[...new Set(getGroceryContributions(true).map(s=>s.mealName))],
 swap:()=>{const s=d=>({day:d,cat:'Rice',entry:swapMainEntry(recipePlanEntries(activePlanId),d,'Rice')});swapWeekMeals(activePlanId,s('Tuesday'),s('Thursday'))},
 legacy:(p,k)=>{const m=meals.find(x=>x.name===p);delete m.serveWithEntriesV1;const s=meals.find(x=>x.name===k);m.linkedMealIds=[s.id];persist();sg.show()}
};'''
register(sb.fixture)
SIDE = 'Crying Tiger'
def run(b, name):
    tag = name.split('.')[0]; c, p, errors, _ = sb.open_page(b, name); p.set_viewport_size({'width': 360, 'height': 780})
    now = lambda: p.evaluate('sg.now()'); p.evaluate('sg.two()'); p.wait_for_timeout(500); start = now(); print(start)
    main = next(e[2] for e in start if e[0] == 'Tuesday'); assert main != SIDE and len(start) == 2
    card = lambda: p.locator('.plan-meal-card', has_text=main).first
    def expand():
        if not card().locator('.shared-meal-action-grid').first.is_visible(): card().locator('.meal-actions-toggle').first.click(); p.wait_for_timeout(500)
    def ok(entries, day, what):
        d = [e for e in entries if e[0] == day]; assert [e[2] for e in d if not e[3]] == [main] and [e[2] for e in d if e[3] == main] == [SIDE], (what, entries)
    expand(); card().get_by_role('button', name='Add side').click(); p.wait_for_timeout(400); d = p.get_by_role('dialog').last
    d.get_by_label('Search recipes or type a side').fill(SIDE); p.wait_for_timeout(300); d.locator('.serving-tick-row', has_text=SIDE).locator('input').check(); d.get_by_role('button', name='Add selected side').click(); p.wait_for_timeout(700)
    after = now(); ok(after, 'Tuesday', 'added'); assert sum(e[0] == 'Thursday' and not e[3] for e in after) == 1, after
    g = p.evaluate('sg.groc()'); assert main in g and SIDE in g, g
    p.screenshot(path=OUT / (tag + '-card.png')); print('next', p.evaluate('sg.next()'))
    nxt = p.evaluate('sg.next()'); assert {e[0] for e in nxt if not e[3]} == {'Tuesday', 'Thursday'}, nxt
    # skip the main meal: its side goes too; restore brings both
    expand(); card().get_by_role('button', name='Skip meal').click(); p.wait_for_timeout(800); s = now(); assert not [e for e in s if e[0] == 'Tuesday'], s; assert SIDE not in [e[2] for e in s if e[3]]
    g = p.evaluate('sg.groc()'); assert main not in g and SIDE not in g, g
    p.locator('#undo').click(); p.wait_for_timeout(600); assert now() == after, now()
    # a swap moves the main meal with its side
    p.evaluate('sg.swap()'); p.wait_for_timeout(500); ok(now(), 'Thursday', 'swapped'); p.evaluate('sg.show()'); p.locator('#undo').click(); p.wait_for_timeout(600); assert now() == after, now()
    p.reload(); p.wait_for_timeout(900); assert now() == after, 'reload'
    # the X removes only the side; Undo brings it back
    p.evaluate('sg.show()'); expand(); r = card().locator('.inline-side-row', has_text=SIDE); r.locator('.side-arrow-toggle').click(); p.wait_for_timeout(500); r.locator('.inline-side-trash').click(); p.wait_for_timeout(600); assert now() == start, now()
    p.locator('#undo').click(); p.wait_for_timeout(600); assert now() == after, now()
    # starting the next week matches its preview, and the cooked main meal leaves
    enter_due_window(p); p.evaluate('sg.show()'); want = p.evaluate('sg.next()'); p.locator('.rotation-week-controls button.start-week-text').click(); p.wait_for_timeout(500); d = p.get_by_role('dialog', name='Start next week', exact=True); p.screenshot(path=OUT / (tag + '-start.png')); d.locator('button.smallbtn', has_text='Start next week').click(); p.wait_for_timeout(900); got = now(); print('rolled', got); assert got == want, (want, got)
    assert {e[0] for e in got if not e[3]} == {'Tuesday', 'Thursday'}
    p.locator('#undo').click(); p.wait_for_timeout(700); assert now() == after, ('undo roll', now())
    # an older saved link without side rules
    p.evaluate('([a,b])=>sg.legacy(a,b)', [main, SIDE]); p.wait_for_timeout(500); ok(now(), 'Tuesday', 'legacy')
    assert not errors, errors; print('PASS', name); c.close()
if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for n in ('index.html', 'meal-rotation-test.html'): run(b, n)
        b.close()
