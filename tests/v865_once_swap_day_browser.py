"""v865 (her 12:49 + 12:50): a one-time meal can swap with a day that has no meal group (pinned/occasional meal),
this week only; next week is unchanged; Undo restores. Swap-window day names are gentle (weight 500, card grey).
Run: python3 tests/v865_once_swap_day_browser.py (shots in /tmp/v865)"""
import os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
src = (Path(__file__).parent / 'v766_swap_days_browser.py').read_text()
exec(src.split('with sync_playwright() as pw:')[0].split('"""', 2)[2])
OUT = Path('/tmp/v865'); OUT.mkdir(parents=True, exist_ok=True)
t.base.HOOK += """window.h864={
 once:()=>{saveOneTimeMeal('Thursday','Soup','Pizza');renderList()},
 all:()=>recipePlanEntries(activePlanId).filter(e=>e.linkedTo==null).map(e=>[e.day,e.cat,e.meal.name,!!e.meal.temporaryMeal]),
 nextAll:()=>previewMealPlanAdvance(null,null,activePlanId).entries.filter(e=>e.linkedTo==null).map(e=>[e.day,e.meal.name]),
 targets:()=>{const e=recipePlanEntries(activePlanId).find(e=>e.day==='Thursday');return weekSwapTargets(activePlanId,'Thursday','Soup',e.meal.id,0).map(t=>[t.day,t.cat,t.entry?String(t.entry.meal.id):null,!!t.disabled])},
 choose:(day,cat)=>{const e=recipePlanEntries(activePlanId).find(e=>e.day===day&&(cat?e.cat===cat:true)&&e.linkedTo==null);openWeekdayMealChooser(day,e.occasional?null:e.cat,e.meal,!!e.occasional)}
};"""
with sync_playwright() as pw:
    b = pw.chromium.launch()
    for name in ['index.html', 'meal-rotation-test.html']:
        tag = name.split('.')[0]
        c, p, e, prefix = t.setup(b, name); p.set_viewport_size({'width': 360, 'height': 740})
        p.add_style_tag(content='#aiToast{display:none!important}')
        p.evaluate('h766.setup()'); p.evaluate('h766.occ()'); p.evaluate('h766.week(0)'); p.wait_for_timeout(300)
        p.evaluate('h864.once()'); p.wait_for_timeout(300)
        A = lambda: p.evaluate('h864.all()')
        start = A(); next0 = p.evaluate('h864.nextAll()')
        assert ['Thursday', 'Soup', 'Pizza', True] in start and any(x[0] == 'Saturday' and x[2] == 'Taco 4' for x in start), start
        sat = [x for x in p.evaluate('h864.targets()') if x[0] == 'Saturday']
        assert sat and not sat[0][3], ('Saturday enabled for Pizza', sat)
        # swap from Thursday (Pizza) to Saturday
        p.evaluate('h864.choose("Thursday","Soup")'); p.wait_for_timeout(500)
        p.locator('.weekday-swap-open').first.click(); p.wait_for_timeout(500)
        st = p.evaluate('(()=>{const s=getComputedStyle(document.querySelector(".week-swap-pick-dialog .week-swap-row strong"));return [s.fontWeight,s.color]})()')
        assert st == ['500', 'rgb(60, 72, 80)'], st
        p.screenshot(path=str(OUT / (tag + '-1-swap.png')))
        assert not p.locator('.week-swap-pick-dialog .week-swap-row', has_text='Saturday').is_disabled()
        p.locator('.week-swap-pick-dialog .week-swap-row', has_text='Saturday').click()
        p.locator('.week-swap-pick-dialog').get_by_role('button', name='Save').evaluate('b=>b.click()'); p.wait_for_timeout(700)
        now = A()
        assert any(x[0] == 'Saturday' and x[2] == 'Pizza' for x in now), now
        assert any(x[0] == 'Thursday' and x[2] == 'Taco 4' for x in now), now
        assert len([x for x in now if x[2] == 'Pizza']) == 1, now
        assert p.evaluate('h864.nextAll()') == next0, ('next week unchanged', next0, p.evaluate('h864.nextAll()'))
        p.screenshot(path=str(OUT / (tag + '-2-swapped.png')))
        p.locator('#undo').click(); p.wait_for_timeout(600)
        assert A() == start, A()
        # and the other way: from Saturday to Thursday
        p.evaluate('h864.choose("Saturday",null)'); p.wait_for_timeout(500)
        p.locator('.weekday-swap-open').first.click(); p.wait_for_timeout(500)
        p.locator('.week-swap-pick-dialog .week-swap-row', has_text='Thursday').click()
        p.locator('.week-swap-pick-dialog').get_by_role('button', name='Save').evaluate('b=>b.click()'); p.wait_for_timeout(700)
        now = A(); assert any(x[0] == 'Saturday' and x[2] == 'Pizza' for x in now) and any(x[0] == 'Thursday' and x[2] == 'Taco 4' for x in now), now
        assert p.evaluate('h864.nextAll()') == next0
        p.reload(); p.wait_for_timeout(1200); p.evaluate('h766.week(0)'); p.wait_for_timeout(300)
        assert A() == now, ('saved', A())
        print(tag, 'ok')
        c.close()
    b.close()
print('v865 ok')
