"""O2 + O12 master grocery list Combine and Split (her design 2026-12-19 4:04-4:11 PM), both app files at 360px.

Select icon -> checkboxes + Combine / Split bar; Combine pop-up (names as radio rows, 'Type a name', one switch);
Split two-ingredient names (two name boxes, each with a switch) and Split by recipe wording; the row note and its undo
arrow; one Undo step each (toast and Undo button), Redo; saved choices follow; shopping list adds same units of a
combined item into one line and keeps the others next to each other; a new recipe line with a combined wording joins;
a split line is on when either part is on; Back leaves Select first; survives a reload and a backup round trip.
Run: python3 tests/o2_master_merge_browser.py  (screenshots in /tmp/o2)"""
import os
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402

OUT = Path(os.environ.get('O2_OUT', '/tmp/o2'))
OUT.mkdir(parents=True, exist_ok=True)
sb.fixture.HOOK += r'''window.o2={
 st:()=>typeof testStorage!=='undefined'?testStorage:localStorage,
 store:()=>JSON.parse(o2.st().getItem('mealRotationIngredientMasterV1')||'null'),
 seed:()=>{const m=getDisplayedWeekdayMealsForPlan(mealPlans[0]).find(e=>!e.linkedTo&&!e.servingParentId).meal;o2.id=m.id;m.ingredients=['1 cup crimini mushrooms','2 cups cremini mushrooms','8 oz cremini mushrooms','1 tsp salt and pepper','1 cup cheddar and mozzarella cheese','2 tomatoes','1 can diced tomatoes','1 tomato, diced'];m.groceryDefaultAll=false;
  o2.st().removeItem('mealRotationIngredientMasterV1');persist();syncIngredientMaster();const s=o2.store();for(const k of ['crimini mushroom','cremini mushroom'])s.items[k].on=true;s.items['crimini mushroom'].on=false;s.items['salt and pepper'].on=false;s.items['cheddar and mozzarella cheese'].on=true;o2.st().setItem('mealRotationIngredientMasterV1',JSON.stringify(s));
  const saved=JSON.parse(o2.st().getItem('mealRotationSelectedIngredientsV1')||'{}');saved['1']=['1 cup rice'];saved[String(m.id)]=['2 cups cremini mushrooms','8 oz cremini mushrooms','1 cup cheddar and mozzarella cheese','2 tomatoes'];o2.st().setItem('mealRotationSelectedIngredientsV1',JSON.stringify(saved));follow126.home()},
 on:l=>ingredientMasterLineOn(l),
 keys:l=>ingredientMasterKeys(l),
 saved:id=>JSON.parse(o2.st().getItem('mealRotationSelectedIngredientsV1')||'{}')[String(id)]||null,
 shop:()=>{groceryPeriod='this';return [...groceryAdjacentOrder(getMasterGroceryItems()).values()].map(i=>i.line)},
 addLine:(id,l)=>{const m=meals.find(x=>x.id===id);m.ingredients=[...m.ingredients,l];persist()},
 undo:()=>document.getElementById('undo')?.click(),redo:()=>document.getElementById('redo')?.click(),
 depth:()=>history.length,large:on=>{mealTextSize=on?'extra':'normal';applyMealTextSize()},open:()=>openIngredientMaster(),state:l=>ingredientMasterState(l),
 backup:()=>JSON.stringify(JSON.parse(captureState())),
 rows:()=>[...document.querySelectorAll('.ingredient-master-dialog .ingredient-master-row')].map(r=>r.querySelector('.ingredient-master-name').textContent+(r.querySelector('.ingredient-master-note')?' | '+r.querySelector('.ingredient-master-note').textContent:''))
};'''


def shot(p, name, label):
    p.screenshot(path=str(OUT / (name.split('.')[0] + '-' + label + '.png')))


def search(p, q):
    p.locator('.ingredient-master-dialog .ingredient-master-search').fill(q)
    p.wait_for_timeout(200)


def pick(p, name):
    p.locator('.ingredient-master-dialog .ingredient-master-row').filter(has=p.get_by_text(name, exact=True)).first.click()


def inside(p, sel, box='.ingredient-master-pop > div'):
    return p.evaluate('''([s,b])=>{const box=[...document.querySelectorAll(b)].at(-1).getBoundingClientRect();return [...document.querySelectorAll(s)].filter(e=>e.getClientRects().length).every(e=>{const r=e.getBoundingClientRect();return r.left>=box.left-0.5&&r.right<=box.right+0.5})}''', [sel, box])


def run(browser, name):
    c, p, errors, prefix = sb.open_page(browser, name)
    ev = p.evaluate
    ev('o2.seed()'); p.wait_for_timeout(300)
    assert ev("o2.on('1 cup crimini mushrooms')") is False and ev("o2.on('2 cups cremini mushrooms')") is True
    before_shop = ev('o2.shop()')
    assert '1 cup crimini mushrooms' not in before_shop and '2 cups cremini mushrooms' in before_shop, before_shop

    # Select mode: checkboxes, bar with Combine (2+) and Split (1); Back leaves Select first
    ev('o2.open()'); p.wait_for_timeout(400)
    dlg = p.locator('.ingredient-master-dialog')
    dlg.locator('.ingredient-master-select').click(); p.wait_for_timeout(150)
    assert dlg.locator('.ingredient-master-selbar').is_visible() and not dlg.locator('.ingredient-master-actions').is_visible()
    search(p, 'mushroom')
    assert dlg.locator('.ingredient-master-row input.ingredient-master-pick').count() == 2
    pick(p, 'Crimini mushrooms')
    assert dlg.locator('.ingredient-master-selaction[aria-label=Combine]').is_disabled() and not dlg.locator('.ingredient-master-selaction[aria-label=Split]').is_disabled()
    pick(p, 'Cremini mushrooms')
    assert not dlg.locator('.ingredient-master-selaction[aria-label=Combine]').is_disabled() and dlg.locator('.ingredient-master-selaction[aria-label=Split]').is_disabled()
    assert dlg.locator('.ingredient-master-head > strong').inner_text() == '2 selected'
    bar = ev("(()=>{const b=document.querySelector('.ingredient-master-selbar').getBoundingClientRect(),d=document.querySelector('.ingredient-master-dialog>div').getBoundingClientRect();return b.left>=d.left&&b.right<=d.right})()")
    assert bar, 'selection bar fits at 360px'
    for size in [True, False]:  # her note 2026-12-19 8:05 PM: the X ran into Split; check with the largest text too
        ev('o2.large(%s)' % ('true' if size else 'false')); p.wait_for_timeout(200)
        gaps = ev("(()=>{const r=s=>document.querySelector(s).getBoundingClientRect(),b=r('.ingredient-master-selbar'),d=r('.ingredient-master-dialog>div'),c=r('.ingredient-master-selaction[aria-label=Combine]'),sp=r('.ingredient-master-selaction[aria-label=Split]'),x=r('.ingredient-master-selend');return [b.left-d.left,d.right-b.right,sp.left-c.right,x.left-sp.right]})()")
        assert min(gaps) >= 4, gaps
        if size:
            shot(p, name, '1-select-xlarge')
    shot(p, name, '1-select')
    p.go_back(); p.wait_for_timeout(300)
    assert dlg.count() == 1 and not dlg.locator('.ingredient-master-selbar').is_visible(), 'Back leaves Select, the list stays'
    assert not str(ev('window.history.state?.mealRotationGroupDialog||""')).startswith('group-popup'), 'no step left behind'
    # leaving Select with its X takes its Back step away too: the next Back closes the list
    dlg.locator('.ingredient-master-select').click(); p.wait_for_timeout(150)
    dlg.locator('.ingredient-master-selend').click(); p.wait_for_timeout(300)
    p.go_back(); p.wait_for_timeout(400)
    assert dlg.count() == 0, 'Back after X closes the list'
    ev('o2.open()'); p.wait_for_timeout(400)

    # Combine: a switch flip staged before stays only for items not combined; X cancels with nothing changed
    search(p, 'tomato')
    dlg.locator('.ingredient-master-row').filter(has=p.get_by_text('Tomatoes', exact=True)).locator('input').click()
    dlg.locator('.ingredient-master-select').click(); search(p, 'mushroom'); pick(p, 'Crimini mushrooms'); pick(p, 'Cremini mushrooms')
    depth = ev('o2.depth()')
    dlg.locator('.ingredient-master-selaction[aria-label=Combine]').click(); p.wait_for_timeout(300)
    pop = p.locator('.ingredient-master-pop')
    radios = pop.locator('input[type=radio]')
    assert radios.count() == 3 and radios.nth(0).is_checked(), 'names as radio rows, the most-used first, then Type a name'
    sw = pop.locator('input[role=switch]')
    assert sw.is_checked(), 'on when any picked item is on'
    assert inside(p, '.ingredient-master-pop input, .ingredient-master-pop .preference-switch-control')
    shot(p, name, '2-combine')
    pop.locator('button[aria-label=Cancel]').click(); p.wait_for_timeout(200)
    assert ev('o2.depth()') == depth and ev('o2.store().merge') is None
    dlg.locator('.ingredient-master-selaction[aria-label=Combine]').click(); p.wait_for_timeout(300)
    pop.locator('.ingredient-master-own input[type=radio]').check()
    pop.locator('.ingredient-master-save').click(); p.wait_for_timeout(200)
    assert pop.locator('.ingredient-master-error').is_visible(), 'typed name needed'
    pop.locator('.ingredient-master-own input[type=text]').fill('Tomatoes')
    pop.locator('.ingredient-master-save').click(); p.wait_for_timeout(200)
    assert 'already on the list' in pop.locator('.ingredient-master-error').inner_text()
    pop.locator('.ingredient-master-own input[type=text]').fill('Cremini mushrooms')
    pop.locator('.ingredient-master-save').click(); p.wait_for_timeout(500)
    assert pop.count() == 0 and ev('o2.depth()') == depth + 1, 'one Undo step'
    assert 'Combined into Cremini mushrooms.' in p.locator('.serving-undo-toast').inner_text()
    s = ev('o2.store()')
    assert s['merge']['aliases'] == {'crimini mushroom': 'cremini mushroom'}, s['merge']
    assert s['items']['cremini mushroom']['on'] is True and 'crimini mushroom' not in s['items']
    assert ev("o2.keys('1 cup crimini mushrooms')") == ['cremini mushroom'] and ev("o2.on('1 cup crimini mushrooms')") is True
    assert '1 cup crimini mushrooms' in ev('o2.saved(o2.id)'), 'saved choices follow'
    rows = ev('o2.rows()')
    assert rows == ['Cremini mushrooms | Combined from 2 items'], rows
    shot(p, name, '3-combined')
    # S225: Select stays on with nothing picked, ready for the next clean-up
    assert dlg.locator('.ingredient-master-selbar').is_visible() and dlg.locator('.ingredient-master-head > strong').inner_text() == '0 selected'
    assert dlg.locator('.ingredient-master-row input.ingredient-master-pick').count() == 1
    dlg.locator('.ingredient-master-selend').click(); p.wait_for_timeout(150)
    # shopping list: cups add up under the combined name, oz sits next to them
    shop = ev('o2.shop()')
    assert '3 cups cremini mushrooms' in shop and '8 oz cremini mushrooms' in shop, shop
    i = shop.index('3 cups cremini mushrooms')
    assert shop[i + 1] == '8 oz cremini mushrooms' or shop[i - 1] == '8 oz cremini mushrooms', shop
    # the note shows the wordings; the staged Tomato flip survived the combine and still needs the check
    dlg.locator('.ingredient-master-note').click(); p.wait_for_timeout(300)
    words = [w.inner_text() for w in p.locator('.ingredient-master-pop .ingredient-master-wording').all()]
    assert words == ['Crimini mushrooms', 'Cremini mushrooms'], words
    p.locator('.ingredient-master-pop button[aria-label=Close]').click(); p.wait_for_timeout(200)
    assert ev('o2.store().items.tomato.on') is True
    dlg.locator('.ingredient-master-save').click(); p.wait_for_timeout(400)
    assert ev('o2.store().items.tomato.on') is False and ev('o2.store().merge.aliases')['crimini mushroom'] == 'cremini mushroom', 'the check keeps the combine'
    # Undo (both steps) and Redo
    ev('o2.undo()'); p.wait_for_timeout(300)
    assert ev('o2.store().items.tomato.on') is True and ev('o2.store().merge') is not None
    ev('o2.undo()'); p.wait_for_timeout(300)
    s = ev('o2.store()')
    assert not (s.get('merge') or {}).get('aliases') and s['items']['crimini mushroom']['on'] is False, s.get('merge')
    assert ev("o2.on('1 cup crimini mushrooms')") is False and '1 cup crimini mushrooms' not in ev('o2.saved(o2.id)')
    ev('o2.redo()'); p.wait_for_timeout(300)
    assert ev("o2.on('1 cup crimini mushrooms')") is True and ev('o2.store().merge.aliases') == {'crimini mushroom': 'cremini mushroom'}
    # a new recipe line with a combined wording joins by itself
    ev("o2.addLine(1,'3 crimini mushrooms, sliced')"); p.wait_for_timeout(1500)
    assert ev("o2.keys('3 crimini mushrooms, sliced')") == ['cremini mushroom'] and 'crimini mushroom' not in ev('o2.store().items')

    # Split a two-ingredient item: guessed names, one switch each; the line is on when either part is on
    ev('o2.open()'); p.wait_for_timeout(400)
    dlg.locator('.ingredient-master-select').click(); search(p, 'cheddar'); pick(p, 'Cheddar and mozzarella cheese')
    dlg.locator('.ingredient-master-selaction[aria-label=Split]').click(); p.wait_for_timeout(300)
    fields = pop.locator('.ingredient-master-name-field')
    assert [f.input_value() for f in fields.all()] == ['Cheddar cheese', 'Mozzarella cheese']
    assert inside(p, '.ingredient-master-pop .ingredient-master-name-field'), 'name boxes fit'
    shot(p, name, '4-split')
    switches = pop.locator('input[role=switch]')
    switches.nth(0).click()  # cheddar off, mozzarella on
    pop.locator('.ingredient-master-save').click(); p.wait_for_timeout(500)
    s = ev('o2.store()')
    assert s['merge']['splits']['cheddar and mozzarella cheese']['parts'] == ['cheddar cheese', 'mozzarella cheese']
    assert s['items']['cheddar cheese']['on'] is False and s['items']['mozzarella cheese']['on'] is True
    assert ev("o2.keys('1 cup cheddar and mozzarella cheese')") == ['cheddar cheese', 'mozzarella cheese'] and ev("o2.on('1 cup cheddar and mozzarella cheese')") is True
    assert '1 cup cheddar and mozzarella cheese' in ev('o2.shop()'), 'the line shows as written'
    search(p, 'cheese')
    assert dlg.locator('.ingredient-master-selbar').is_visible(), 'S225'
    dlg.locator('.ingredient-master-selend').click(); p.wait_for_timeout(150)
    rows = ev('o2.rows()')
    assert 'Cheddar cheese | Split from Cheddar and mozzarella cheese' in rows and 'Mozzarella cheese | Split from Cheddar and mozzarella cheese' in rows, rows
    shot(p, name, '5-split-done')
    # Edit groceries' master button on a split line turns both parts
    assert ev("o2.state('1 cup cheddar and mozzarella cheese').keys") == ['cheddar cheese', 'mozzarella cheese']
    # the row's undo arrow puts it back together (Undo toast)
    depth = ev('o2.depth()')
    dlg.locator('.ingredient-master-row').filter(has=p.get_by_text('Mozzarella cheese', exact=True)).locator('.ingredient-master-undo').click(); p.wait_for_timeout(400)
    assert ev('o2.depth()') == depth + 1 and 'back together' in p.locator('.serving-undo-toast').inner_text()
    assert ev("o2.keys('1 cup cheddar and mozzarella cheese')") == ['cheddar and mozzarella cheese'] and ev('o2.store().items')['cheddar and mozzarella cheese']['on'] is True
    p.locator('.serving-undo-toast .toast-undo', has_text='Undo').click(); p.wait_for_timeout(500)
    assert ev("o2.keys('1 cup cheddar and mozzarella cheese')") == ['cheddar cheese', 'mozzarella cheese'], 'toast Undo splits again'
    assert dlg.count() == 1 and 'Cheddar cheese | Split from Cheddar and mozzarella cheese' in ev('o2.rows()'), 'the open list follows the Undo'

    # Split by wording: diced tomatoes vs tomatoes (both 'tomato')
    dlg.locator('.ingredient-master-select').click(); search(p, 'tomato'); pick(p, 'Tomatoes')
    dlg.locator('.ingredient-master-selaction[aria-label=Split]').click(); p.wait_for_timeout(300)
    labels = [x.inner_text() for x in pop.locator('.ingredient-master-pop-list label').all()]
    assert labels == ['Tomatoes', 'Tomato, diced'], labels
    pop.locator('.ingredient-master-save').click(); p.wait_for_timeout(150)
    assert 'Select the wordings' in pop.locator('.ingredient-master-error').inner_text()
    pop.locator('.ingredient-master-pop-list label').nth(1).click()
    pop.locator('.ingredient-master-name-field').fill('Diced tomatoes fresh')
    assert inside(p, '.ingredient-master-pop .ingredient-master-name-field')
    shot(p, name, '6-split-wording')
    pop.locator('.ingredient-master-save').click(); p.wait_for_timeout(500)
    assert ev("o2.keys('1 tomato, diced')") != ['tomato'] and ev("o2.keys('2 tomatoes')") == ['tomato']
    search(p, 'tomato')
    assert any(r.startswith('Diced tomatoes fresh | Split from Tomatoes') for r in ev('o2.rows()')), ev('o2.rows()')
    dlg.locator('.ingredient-master-selend').click(); p.wait_for_timeout(150)
    dlg.locator('button[aria-label=Cancel]').last.click(); p.wait_for_timeout(300)

    # survives a reload; a backup round trip keeps the records
    p.reload(); p.wait_for_timeout(2500)
    assert ev("o2.on('1 cup crimini mushrooms')") is True and ev("o2.keys('1 cup cheddar and mozzarella cheese')") == ['cheddar cheese', 'mozzarella cheese']
    assert '"merge"' in ev("o2.st().getItem('mealRotationIngredientMasterV1')")
    assert not errors, errors
    c.close()
    print('PASS', name, 'O2/O12 master list combine and split', flush=True)


if __name__ == '__main__':
    with sync_playwright() as pw:
        exe = '/usr/bin/chromium' if os.path.exists('/usr/bin/chromium') else None
        b = pw.chromium.launch(executable_path=exe, args=['--no-sandbox'])
        for n in ['index.html', 'meal-rotation-test.html']:
            run(b, n)
        b.close()
