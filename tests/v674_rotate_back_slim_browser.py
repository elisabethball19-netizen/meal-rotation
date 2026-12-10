"""v674: the Rotate back copy keeps scheduling details only (no ingredients/steps/notes), Rotate back all still restores the week,
an old full copy is slimmed at startup, and a backup's full copy is slimmed on restore. Run: python3 tests/v674_rotate_back_slim_browser.py"""
import os, sys, json
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402

sb.fixture.HOOK += r'''window.rb={
 fill:()=>{for(const m of meals){m.ingredients=['1 lb chicken','2 cups rice'];m.instructions=[{type:'step',text:'Cook it all for a long time. '.repeat(40)}];m.notes='Note '.repeat(200)}persist()},
 current:()=>getDisplayedWeekdayMealsForPlan(mealPlans[0]).map(e=>String(e.meal.id)),
 advance:()=>advanceMealPlanWeek(null,false,false,null,null,false),
 mealsLen:()=>JSON.stringify(JSON.parse(localStorage.getItem('mealRotationDataV1')).meals).length,
 raw:()=>localStorage.getItem('mealRotationLastRotationBeforeV1'),
 setRaw:v=>localStorage.setItem('mealRotationLastRotationBeforeV1',v),
 back:()=>rotateAllBack(),
 slimStored:()=>slimStoredRotationBack(),
 norm:b=>normalizeImportedBackup(b).mealRotationLastRotationBeforeV1,
 hasContent:raw=>{const v=JSON.parse(raw);return v.meals.some(m=>'ingredients'in m||'instructions'in m||'notes'in m)}
};'''


def run(browser, name):
    c, p, errors, prefix = sb.open_page(browser, name)
    ev = p.evaluate
    ev('rb.fill()')
    before = ev('rb.current()')
    ev('rb.advance()'); p.wait_for_timeout(400)
    after = ev('rb.current()')
    raw = ev('rb.raw()')
    assert raw and not ev('r=>rb.hasContent(r)', raw), 'slim copy has no recipe content'
    full_meals = ev('rb.mealsLen()')
    assert len(raw) < full_meals, (len(raw), full_meals)
    assert before != after, (before, after)
    ev('rb.back()'); p.wait_for_timeout(600)
    for b in p.locator('[role=dialog] button').all():
        t = (b.get_attribute('aria-label') or b.inner_text() or '').lower()
        if 'rotate back' in t or 'confirm' in t or t.strip() in ('yes', 'ok'):
            b.click(); p.wait_for_timeout(500); break
    assert ev('rb.current()') == before, ('rotate back restores', ev('rb.current()'), before)
    # an old full copy is slimmed at startup
    full = json.loads(raw); full['meals'] = [dict(m, ingredients=['x'] * 50, instructions=[{'type': 'step', 'text': 'y' * 500}]) for m in full['meals']]
    ev('v=>rb.setRaw(v)', json.dumps(full))
    ev('rb.slimStored()')
    assert not ev('r=>rb.hasContent(r)', ev('rb.raw()'))
    # a backup's full copy is slimmed on restore
    slim = ev('b=>rb.norm(b)', {'version': 2, 'storage': {'mealRotationLastRotationBeforeV1': json.dumps(full)}})
    assert slim and not ev('r=>rb.hasContent(r)', slim)
    assert not errors, errors
    c.close()
    print('PASS', name, 'v674 slim Rotate back copy', flush=True)


if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
        for n in ['index.html', 'meal-rotation-test.html']:
            run(b, n)
        b.close()
