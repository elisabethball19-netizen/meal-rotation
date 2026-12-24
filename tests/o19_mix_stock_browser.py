"""v798 O19 bulk mix stock: 'Buy the ingredients' notice for a never-made mix in rotation, Made it (date + amount,
closable note, Undo), use recorded when cooked (and taken back with the cooked date), low = under one use after this
week's planned meals, notices only on this week's list, nothing added without a tap.
Run: python3 tests/o19_mix_stock_browser.py  (screenshots in /tmp/mix_stock)"""
import os
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import find_spice_mixes_browser as fm  # noqa: E402  (mixT hooks)

sb = fm.sb
OUT = Path(os.environ.get('MIX_STOCK_OUT', '/tmp/mix_stock'))
OUT.mkdir(parents=True, exist_ok=True)
sb.fixture.HOOK += r'''window.ms={
 mix:()=>meals.find(m=>m.spiceMix),
 info:()=>{const m=ms.mix(),s=m.spiceMix.stock;return {stock:s?{made:s.made,tsp:s.tsp,uses:s.uses.length}:null,left:spiceMixLeftTsp(m),planned:spiceMixPlannedTsp(m),one:spiceMixOneUseTsp(m),notice:spiceMixNotice(m)}},
 rotate:n=>{const m=meals.find(x=>x.name===n);m.recipeStatus='rotation';m.rotation=true;persist()},
 cook:(n,day)=>{const m=meals.find(x=>x.name===n),d=new Date();d.setDate(d.getDate()+(day||0));spiceMixRecordUse(m,cookingLocalDate(d),1,'t'+(day||0));m.lastCooked=d.toISOString();persist()},
 uncook:n=>{delete meals.find(x=>x.name===n).lastCooked;persist()},
 setLeft:t=>{const m=ms.mix();m.spiceMix.stock={...m.spiceMix.stock,tsp:t,uses:[],lowAsked:false};persist()},
 period:p=>{saveGroceryPeriod(p);groceryPeriod=p},
 groceries:()=>{if(recipeViewer)closeRecipeViewer();showTop=true;groceryTabActive=true;aiTabActive=false;allMealsActive=false;renderList()},
 manual:()=>manualGroceryItems().map(i=>i.text),
 plan:n=>{const m=meals.find(x=>x.name===n);for(const d of ['Thursday','Friday']){weekdayCategories[d]=m.cat;const k=weekdaySlotKey(d,m.cat);weekdayMealOverrides[k]=String(m.id)}saveActiveMealPlan();persist();return getDisplayedWeekdayMealsForPlan(mealPlans.find(x=>x.id===activePlanId)).filter(e=>String(e.meal.id)===String(m.id)).map(e=>e.day)},
 startWeek:n=>{const m=meals.find(x=>x.name===n),plan=mealPlans.find(x=>x.id===activePlanId),e=getDisplayedWeekdayMealsForPlan(plan).find(x=>String(x.meal.id)===String(m.id)),later=new Date();later.setDate(later.getDate()+14);return recordRotatedMealsCooked([{...e,planId:plan.id}],new Map(),later).updates.length},
 core:()=>{validateStartupStorage(captureBackupStorage().storage||captureBackupStorage());return 1}
};'''
NAME = 'Crispy Baja-Style Shrimp Tacos with Chipotle Crema and Quick Pickled Red Onions'


def run(browser, name):
    c, p, errors, prefix = sb.open_page(browser, name)
    p.set_viewport_size({'width': 360, 'height': 780})
    ev = p.evaluate
    p.set_default_timeout(8000)
    shot = lambda s: p.screenshot(path=str(OUT / (name.split('.')[0] + '-' + s + '.png')))
    ev('o=>mixT.add(o)', {'name': NAME, 'ingredients': ['1 lb shrimp', '1 tsp chili powder', '1 tsp ground cumin', '½ tsp garlic powder', '½ tsp salt'],
                          'instructions': fm.STEP('Toss the shrimp with the chili powder, cumin, garlic powder and salt.')})
    ev(f"mixT.saveRaw({NAME!r},'Shrimp Taco Mix')")
    assert ev('ms.info()')['notice'] == '', 'paused recipe: no buy notice'
    ev(f'ms.rotate({NAME!r})')
    assert ev('ms.info()')['notice'] == 'buy'
    ev('ms.groceries()'); p.wait_for_timeout(500)
    assert p.locator('.spice-mix-notice').count() == 0, 'not on this week: no notice'
    ev(f'ms.plan({NAME!r})')

    # Buy notice: only on this week's list; nothing is added until she picks
    ev("ms.period('next')"); ev('ms.groceries()'); p.wait_for_timeout(500)
    assert p.locator('.spice-mix-notice').count() == 0
    ev("ms.period('current')"); ev('ms.groceries()'); p.wait_for_timeout(500)
    n = p.locator('.spice-mix-notice')
    assert n.count() == 1 and n.locator('.spice-mix-tip-text').inner_text() == 'Add the ingredients for Shrimp Taco Mix to your shopping list?'
    assert ev('ms.manual()') == []
    shot('1-buy')
    n.locator('.spice-mix-notice-yes').click(); p.wait_for_timeout(500)
    dlg = p.locator('.add-to-groceries-dialog')
    shot('2-choose')
    boxes = dlg.locator('.recipe-bulk-choice input')
    for i in range(boxes.count()):
        if not boxes.nth(i).is_checked():
            boxes.nth(i).check()
    dlg.locator('.add-to-groceries-add').click(); p.wait_for_timeout(600)
    assert len(ev('ms.manual()')) == 4 and p.locator('.spice-mix-notice').count() == 0

    # Made it: date + amount for the batches shown, closable note, Undo
    ev("mixT.open('Shrimp Taco Mix')"); p.wait_for_timeout(700)
    block = p.locator('#recipeViewer .spice-mix-stock')
    assert block.locator('.spice-mix-made-note').is_visible()
    shot('3-before-made')
    block.get_by_role('button', name='Made it').click(); p.wait_for_timeout(500)
    info = ev('ms.info()')
    assert info['stock']['tsp'] == 24 and info['left'] == 24, info  # 3 tsp x 8 batches
    assert 'about ½ cup left' in p.locator('#recipeViewer .spice-mix-stock-status').inner_text()
    shot('4-made')
    p.locator('.serving-undo-toast .toast-undo').click(); p.wait_for_timeout(500)
    assert ev('ms.info()')['stock'] is None
    p.locator('#recipeViewer .spice-mix-made').click(); p.wait_for_timeout(500)
    p.locator('#recipeViewer .spice-mix-made-note .tip-x').click(); p.wait_for_timeout(200)
    assert not p.locator('#recipeViewer .spice-mix-made-note').is_visible()
    p.locator('#recipeViewer .spice-mix-left-edit').click(); p.wait_for_timeout(300)
    p.locator('input[aria-label="Amount left"]').fill('3 tbsp'); shot('6-left')
    p.get_by_role('button', name='Save amount').click(); p.wait_for_timeout(400)
    assert ev('ms.info()')['left'] == 9
    assert p.locator('#recipeViewer .spice-mix-made-edit').count() == 1
    shot('7-status')
    ev('ms.setLeft(24)')
    ev('mixT.close()'); p.wait_for_timeout(300)

    # Cooked: counted once per occurrence; clearing the date takes it back
    ev(f'ms.cook({NAME!r},0)'); ev(f'ms.cook({NAME!r},0)')
    info = ev('ms.info()')
    assert info['stock']['uses'] == 1 and info['left'] == 21 and info['one'] == 3, info
    ev(f'ms.uncook({NAME!r})')
    assert ev('ms.info()')['left'] == 24

    # Low = left minus this week's planned uses is under one use
    planned = ev('ms.info()')['planned']
    ev(f'ms.setLeft({planned + 3})'); assert ev('ms.info()')['notice'] == '', ev('ms.info()')
    ev(f'ms.setLeft({planned + 2.5})'); assert ev('ms.info()')['notice'] == 'low', ev('ms.info()')
    ev('ms.groceries()'); p.wait_for_timeout(500)
    n = p.locator('.spice-mix-notice[data-kind=low]')
    assert n.locator('.spice-mix-tip-text').inner_text() == 'Shrimp Taco Mix may be running low. Add the ingredients to your shopping list?'
    shot('5-low')
    before = ev('ms.manual()')
    n.locator('.spice-mix-tip-close').click(); p.wait_for_timeout(400)
    assert p.locator('.spice-mix-notice').count() == 0 and ev('ms.manual()') == before
    p.reload(); p.wait_for_timeout(1500)
    info = ev('ms.info()')
    assert info['stock'] and info['notice'] == '', info
    # This week's planned meals count toward 'low'; Start next week (mark cooked) records the use
    days = ev(f'ms.plan({NAME!r})')
    ev('ms.groceries()')
    assert days, days
    planned = ev('ms.info()')['planned']
    assert planned == 3 * len(days), (planned, days)
    ev(f'ms.setLeft({planned + 3})'); assert ev('ms.info()')['notice'] == ''
    ev(f'ms.setLeft({planned + 2.5})'); assert ev('ms.info()')['notice'] == 'low'
    ev('ms.setLeft(24)')
    assert ev(f'ms.startWeek({NAME!r})') == 1
    info = ev('ms.info()')
    assert info['stock']['uses'] == 1 and info['left'] == 21, info
    assert not errors, errors
    c.close()
    print('PASS', name, 'v798 O19 mix stock', 'planned tsp', planned, flush=True)


if __name__ == '__main__':
    with sync_playwright() as pw:
        exe = '/usr/bin/chromium' if os.path.exists('/usr/bin/chromium') else None
        b = pw.chromium.launch(executable_path=exe, args=['--no-sandbox'])
        for n in ['index.html', 'meal-rotation-test.html']:
            run(b, n)
        b.close()
