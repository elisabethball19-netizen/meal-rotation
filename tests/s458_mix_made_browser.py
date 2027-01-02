"""S458 (Elisabeth 2027-01-01): a recipe uses a spice mix only once the mix is marked as made. Both app files: regular spices and steps before, the small line by the mix's name,
Mark as made at the bottom of the mix, turning it off again (Undo), the same from the recipe, saved and reloaded, the Shopping List, a recipe reusing a mix, a mix without amounts,
a batch running low, a mix finished in Smorgas Chored. Made-up recipes only.
Run: python3 tests/s458_mix_made_browser.py [index.html|meal-rotation-test.html]  (360px shots in /tmp/s458)"""
import sys, json; from pathlib import Path; sys.path.insert(0, str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import find_spice_mixes_browser as fm
sb = fm.sb; OUT = Path('/tmp/s458'); OUT.mkdir(parents=True, exist_ok=True)
sb.fixture.HOOK += r'''window.s458={run:code=>eval(code)};'''
NAME = 'Smoky Sheet Pan Cauliflower Bowls with Lime Yogurt and Quick Pickled Radishes'; MIX = 'Smoky Cauliflower Bowl Mix for the Whole Family'
ING = ['1 head cauliflower', '1 tsp chili powder', '1 tsp ground cumin', '½ tsp garlic powder', '½ tsp salt', '1 lime']; SPICES = ['1 tsp chili powder', '1 tsp ground cumin', '½ tsp garlic powder', '½ tsp salt']
STEP = 'Toss the cauliflower with the chili powder, cumin, garlic powder and salt.'


def run(b, name):
    c, p, errors, prefix = sb.open_page(b, name); p.set_viewport_size({'width': 360, 'height': 780}); p.set_default_timeout(8000); wait = p.wait_for_timeout; test = 'test' in name
    ev = lambda code: p.evaluate('c=>s458.run(c)', code.replace('localStorage', 'testStorage') if test else code)
    shot = lambda s: p.screenshot(path=str(OUT / (name.split('.')[0] + '-' + s + '.png')))
    add = lambda n, ing=ING, step=STEP: p.evaluate('o=>mixT.add(o)', {'name': n, 'ingredients': ing, 'instructions': fm.STEP(step)})
    v = p.locator('#recipeViewer'); opened = lambda n: (ev('openRecipeViewer(meals.find(m=>m.name===%s))' % json.dumps(n)), wait(500)); close = lambda: (ev('closeRecipeViewer()'), wait(400))
    lines = lambda: v.locator('.recipe-viewer-ingredients .cooking-item:visible').all_inner_texts(); steps = lambda: v.locator('.recipe-viewer-steps').first.inner_text()
    stock = lambda m=MIX: ev('meals.find(m=>m.name===%s).spiceMix.stock||null' % json.dumps(m)); line = v.locator('.spice-mix-made-line'); box = line.locator('input')
    regular = lambda: all(s in lines() for s in SPICES) and not v.locator('.spice-mix-fold').count() and 'chili powder, cumin' in steps()
    mixed = lambda: v.locator('.spice-mix-fold').count() == 1 and lines()[1] == '1 tbsp ' + MIX and 'chili powder' not in steps() and MIX in steps()
    add(NAME); ev("(()=>{const m=meals.find(m=>m.name===%s);m.recipeStatus='rotation';m.rotation=true})()" % json.dumps(NAME)); p.evaluate('a=>mixT.saveRaw(a[0],a[1])', [NAME, MIX]); wait(200)
    # ---- not made: the recipe's own spices, one small line
    opened(NAME); assert regular() and line.text_content() == 'Mark ' + MIX + ' as made' and not box.is_checked() and not v.locator('.spice-mix-tip').count(), lines(); shot('1-recipe-not-made')
    # S508: the line stands above the ingredients, and the icon at the right edge opens the mix without checking the box; split view opens with the line in sight
    above = "e=>{const r=e.getBoundingClientRect(),pane=e.closest('.recipe-ingredients-pane').getBoundingClientRect(),h=e.closest('.recipe-ingredients-pane').querySelector('h2').getBoundingClientRect(),u=document.querySelector('#recipeViewer .recipe-viewer-ingredients').getBoundingClientRect();return h.bottom<=r.top+1&&r.bottom<=u.top+1&&r.top>=pane.top&&r.bottom<=pane.bottom+1}"
    assert line.evaluate(above); icon = line.locator('.spice-mix-open'); gap = icon.evaluate("e=>e.closest('.spice-mix-made-line').getBoundingClientRect().right-e.querySelector('svg').getBoundingClientRect().right"); assert abs(gap - 6) < 1, gap  # the same place as in a mix's Use list
    icon.click(); wait(500); assert v.locator('.spice-mix-batch').count() == 1 and stock() is None; close() if v.count() else None; close() if v.count() else None
    for sync in (False, True):
        ev("(()=>{recipeViewPrefs.mode='split';recipeViewPrefs.syncIngredients=%s})()" % json.dumps(sync)); opened(NAME); wait(900); assert line.evaluate(above), sync; shot('1c-split-' + str(sync)); close()
    ev("(()=>{recipeViewPrefs.mode='full';recipeViewPrefs.syncIngredients=false})()"); opened(NAME)
    assert line.evaluate("e=>e.getBoundingClientRect().right<=innerWidth"); v.get_by_role('button', name='Recipe options').or_(v.locator('.recipe-options-open')).first.click(); wait(300)
    assert 'not made yet' in p.locator('.recipe-options-sheet').inner_text(); shot('1b-dots'); p.get_by_text('Open spice mix').click(); wait(500)
    # ---- the mix: Mark as made at the bottom, above Notes
    assert line.inner_text() == 'Mark as made' and v.locator('.spice-mix-made-note').is_visible() and not v.get_by_role('button', name='Made it').count()
    assert line.evaluate("e=>{const n=[...document.querySelectorAll('#recipeViewer h2')],y=x=>n.find(h=>h.textContent===x).getBoundingClientRect().top;return y('Use')<e.getBoundingClientRect().top&&e.getBoundingClientRect().top<y('Notes')}")
    line.scroll_into_view_if_needed(); shot('2-mix-not-made'); box.click(); wait(400); assert stock()['tsp'] == 24 and box.is_checked() and 'Made on ' in line.inner_text() and 'about ½ cup left' in line.inner_text(), line.inner_text(); assert not p.locator('.serving-undo-toast').count(); line.scroll_into_view_if_needed(); shot('3-mix-made')
    v.locator('.spice-mix-left-edit').click(); wait(300); assert p.locator('input[aria-label="Amount left"]').count() and stock(); p.get_by_role('button', name='Cancel').click(); wait(300)
    close() if v.count() else None
    if v.count(): close()
    # ---- made: the recipe asks for the mix; the same box is under its spices
    opened(NAME); assert mixed(), lines(); assert not line.is_visible(); shot('4-recipe-made'); v.locator('.spice-mix-chevron').click(); wait(300); assert line.inner_text() == MIX + ' is made' and box.is_checked(); shot('5-recipe-open')
    box.click(); wait(400); assert regular() and stock() is None and not p.locator('.serving-undo-toast').count(); box.click(); wait(400); assert stock()['tsp'] == 24 and v.locator('.spice-mix-fold').count(); p.locator('#undo').evaluate('b=>b.click()'); wait(400); assert stock() is None
    p.locator('#redo').evaluate('b=>b.click()'); wait(300); assert stock()
    # ---- a jar with a history: turning it off offers Undo
    ev("(()=>{const m=meals.find(m=>m.name===%s);m.spiceMix.stock={made:'2026-10-02',tsp:2,uses:[]};persist()})()" % json.dumps(MIX)); close() if v.count() else None; opened(MIX); line.scroll_into_view_if_needed()
    assert v.get_by_role('button', name='Made a new batch').count() == 1; shot('6-low'); box.click(); wait(400); assert stock() is None; shot('7-off'); p.locator('.serving-undo-toast .toast-undo').click(); wait(400); assert stock()['made'] == '2026-10-02' and box.is_checked()
    v.get_by_role('button', name='Made a new batch').click(); wait(400); assert stock()['tsp'] == 24 and stock()['made'] != '2026-10-02' and not v.get_by_role('button', name='Made a new batch').count(); p.locator('.serving-undo-toast .toast-undo').click(); wait(300); box.click(); wait(300); close()
    # ---- a second recipe with the same spices: no offer while it isn't made, the offer once it is
    other = 'Smoky chickpea soup'; add(other, ['2 cans chickpeas', *SPICES], STEP.replace('cauliflower', 'chickpeas')); opened(other); assert regular() and not v.locator('.spice-mix-tip').count() and not line.count(); close()
    ev("spiceMixMade(meals.find(m=>m.name===%s),8)" % json.dumps(MIX)); opened(other); assert v.locator('.spice-mix-use').count(); v.locator('.spice-mix-use').click(); wait(400); p.get_by_role('button', name='Keep the name ' + MIX).click(); wait(400); assert v.locator('.spice-mix-fold').count(); close()
    ev("spiceMixNotMade(meals.find(m=>m.name===%s))" % json.dumps(MIX)); opened(other); assert regular() and line.text_content() == 'Mark ' + MIX + ' as made'; close()
    # ---- reload keeps it; the amounts on the mix page stay right while it isn't made
    p.reload(); wait(1500); assert stock() is None; opened(MIX); assert v.locator('.spice-mix-use-line').all_inner_texts()[0].startswith('About 1 tbsp per batch'); close()
    # ---- the Shopping List's choices hold the recipe's own spices
    assert all(s in ev("JSON.stringify(meals.find(m=>m.name===%s).ingredients)" % json.dumps(NAME)) for s in SPICES)
    # ---- a mix without amounts can be marked too
    ev("(()=>{const m=JSON.parse(JSON.stringify(meals.find(m=>m.name===%s)));m.id=99001;m.name='Plain mix';m.ingredients=['salt','pepper'];m.spiceMix={version:1,source:'recipe:0',sourceName:'x',lines:['salt','pepper']};meals.push(m);persist()})()" % json.dumps(MIX))
    opened('Plain mix'); box.click(); wait(300); assert stock('Plain mix')['unknown'] and 'left' not in line.inner_text() and not v.locator('.spice-mix-again').count() and ev("cookMixStock(meals.find(m=>m.name==='Plain mix')).state") == 'ok'; box.click(); wait(300); assert stock('Plain mix') is None; close()
    # ---- finished in Smorgas Chored = made here; only one line when opened from that task
    mid = ev("String(meals.find(m=>m.name===%s).id)" % json.dumps(MIX)); pick = lambda done: ev("(()=>{localStorage.setItem(COOK_PICKS_KEY,%s);refreshCookTasks()})()" % json.dumps(json.dumps({'app': 'task-planner', 'version': 1, 'writtenAt': 'x', 'turns': [{'id': 't1', 'kind': 'mixes', 'date': '2026-11-21', 'picks': [{'id': mid, 'done': done, 'at': '2026-11-16T10:0%d:00.000Z' % (1 if done else 2)}]}]})))
    pick(True); assert stock(); opened(NAME); assert v.locator('.spice-mix-fold').count(); close(); pick(False); assert stock() is None; opened(NAME); assert regular(); close()
    ev("(()=>{openRecipeViewer(meals.find(m=>m.name===%s));recipeViewer.cookTurn={id:'t1',recipe:%s,day:cookingLocalDate(new Date())};renderRecipeViewer()})()" % (json.dumps(MIX), json.dumps(mid))); wait(400); own = v.locator('.cook-done-line'); assert own.count() == 1 and 'Smorgas Chored' in own.inner_text(); own.locator('input').click(); wait(400); assert stock() and own.count() == 1 and v.locator('.spice-mix-stock-status').count() == 1; own.scroll_into_view_if_needed(); shot('8-task')
    close(); opened(NAME); assert v.locator('.spice-mix-fold').count(); close()
    assert not errors, errors; c.close(); print('PASS', name, 's458', flush=True)


if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch(args=['--no-sandbox'])
        for n in sys.argv[1:] or ['index.html', 'meal-rotation-test.html']: run(b, n)
        b.close()
