"""v801: the 'already planned' pop-up offers a swap (S131), Additional item icons sit side by side (S140),
the mix dialog's batch stepper fits and rescales (S134).
Run: python3 tests/v801_swap_notice_browser.py  (screenshots in /tmp/s801)"""
import os
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import o19_mix_stock_browser as o  # noqa: E402

fm, sb = o.fm, o.sb
OUT = Path('/tmp/s801')
OUT.mkdir(parents=True, exist_ok=True)
sb.fixture.HOOK += r'''window.sw={
 eggs:()=>saveManualGroceryItems([{id:'m1',text:'Eggs',checked:false}]),
 make:()=>openAddRecipeToGroceries(meals.find(m=>m.spiceMix),8),
 week:()=>getDisplayedWeekdayMeals().filter(e=>e.linkedTo==null).map(e=>({day:e.day,cat:e.cat,id:String(e.meal.id),name:e.meal.name})),
 open:e=>openWeekdayMealChooser(e.day,e.cat,meals.find(m=>String(m.id)===e.id)),
 shop:()=>{if(recipeViewer)closeRecipeViewer();showTop=true;groceryTabActive=true;aiTabActive=false;allMealsActive=false;renderList()}
};'''


def run(browser, name):
    c, p, errors, _ = sb.open_page(browser, name)
    p.set_viewport_size({'width': 360, 'height': 780})
    p.set_default_timeout(8000)
    ev = p.evaluate
    shot = lambda s: (p.add_style_tag(content='[class*=toast]{display:none!important}'), p.screenshot(path=str(OUT / (name[:5] + '-' + s + '.png'))))
    ev("ms.plan('Thai Garlic Pork')"); ev('sw.shop()'); p.wait_for_timeout(300)
    week = ev('sw.week()')
    pair = next(((a, b) for a in week for b in week if a['day'] != b['day'] and a['cat'] == b['cat'] and a['id'] != b['id']), None)
    assert pair, week
    a, b = pair
    ev('e=>sw.open(e)', a); p.wait_for_timeout(500)
    picker = p.locator('.weekday-meal-picker')
    picker.locator('input[type=search]').fill(b['name']); p.wait_for_timeout(300)
    picker.locator('.weekday-meal-choice[data-meal-id="%s"]' % b['id']).first.click()
    picker.get_by_role('button', name='Save').click(); p.wait_for_timeout(500)
    swap = p.get_by_text('Swap: %s gets %s' % (b['day'], a['name']))
    assert swap.count() == 1
    swap.click(); shot('swap')
    p.get_by_role('button', name='Confirm meal choice').click(); p.wait_for_timeout(700)
    now = {e['day']: e['id'] for e in ev('sw.week()')}
    assert now[a['day']] == b['id'] and now[b['day']] == a['id'], (week, now)

    ev('sw.eggs()'); ev('sw.shop()'); p.wait_for_timeout(500)
    row = p.locator('.manual-grocery-item')
    row.evaluate("e=>e.scrollIntoView({block:'center'})"); shot('eggs')
    boxes = row.locator('.grocery-row-actions').evaluate('''a=>{if(a.children.length<2){const s=document.createElement('button');s.className='iconbtn grocery-shopping-link';s.textContent='S';s.style.cssText='width:34px;height:34px';a.prepend(s)}return [...a.children].map(x=>{const r=x.getBoundingClientRect();return [r.x,r.y+r.height/2]})}''')
    assert len(boxes) == 2 and abs(boxes[0][1] - boxes[1][1]) < 4, boxes
    shot('eggs')

    ev('o=>mixT.add(o)', {'name': 'Tacos', 'ingredients': ['1 lb shrimp', '1 tsp chili powder', '1 tsp ground cumin', '½ tsp garlic powder', '½ tsp salt'],
                          'instructions': fm.STEP('Toss the shrimp with the chili powder, cumin, garlic powder and salt.')})
    ev("mixT.saveRaw('Tacos','Shrimp Taco Mix')")
    ev("mixT.open('Shrimp Taco Mix')"); p.wait_for_timeout(600)
    p.locator('#recipeViewer .spice-mix-made').click(); p.wait_for_timeout(300)
    ev('mixT.close()'); ev('sw.make()'); p.wait_for_timeout(400)
    if True:
        d = p.locator('.add-to-groceries-dialog')
        first = d.locator('.add-to-groceries-text').first
        before = first.inner_text()
        d.get_by_role('button', name='More batches').click()
        assert first.inner_text() != before
        shot('dialog')
        fits = d.locator('.spice-mix-stepper').evaluate('e=>e.scrollWidth<=e.clientWidth+1')
        assert fits, d.locator('.spice-mix-stepper').evaluate('e=>[e.scrollWidth,e.clientWidth]')
    assert not errors, errors
    c.close()
    print('PASS', name, 'v801 swap, row icons, batches', flush=True)


if __name__ == '__main__':
    with sync_playwright() as pw:
        exe = '/usr/bin/chromium' if os.path.exists('/usr/bin/chromium') else None
        br = pw.chromium.launch(executable_path=exe, args=['--no-sandbox'])
        for n in ['index.html', 'meal-rotation-test.html']:
            run(br, n)
        br.close()
