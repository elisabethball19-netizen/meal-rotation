"""v927 (her pick 2026-12-23): deleting happens at once with an Undo note; no "are you sure" window first."""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402
sb.fixture.HOOK += r"""window.h927={run:c=>eval(c)};"""


def run(b, name):
    tag = name.split('.')[0]
    c, p, errors, prefix = sb.open_page(b, name, height=720)
    ev = lambda code: p.evaluate('c=>h927.run(c)', code)
    p.set_default_timeout(5000)
    toast = p.locator('.serving-undo-toast')

    def on_top(what):
        p.wait_for_timeout(250)
        assert toast.count() == 1, (what, 'one Undo note')
        assert p.evaluate("(()=>{const u=[...document.querySelectorAll('.serving-undo-toast .toast-undo')].at(-1),r=u.getBoundingClientRect();return document.elementFromPoint(r.x+r.width/2,r.y+r.height/2)===u&&r.right<=innerWidth&&r.left>=0})()"), (what, 'Undo can be tapped')
        p.screenshot(path='/tmp/v927-%s-%s.png' % (tag, what))

    def undo():
        toast.locator('.toast-undo').click(); p.wait_for_timeout(300); assert toast.count() == 0

    asks = lambda: p.evaluate("[...document.querySelectorAll('[role=dialog]')].filter(d=>/^(Delete|Remove|Are you sure)/.test(d.textContent.trim())&&/\\?/.test(d.textContent)).length")

    # last cooked date
    ev("meals[0].lastCooked='2026-11-10T12:00:00.000Z';persist();editMealCookedDate(meals[0])"); p.wait_for_timeout(200)
    p.locator('[aria-label="Clear date"]').click(); on_top('date'); assert not asks() and not ev('meals[0].lastCooked')
    undo(); assert ev('meals[0].lastCooked') == '2026-11-10T12:00:00.000Z'

    # meal slot (plan), active and not active
    ev("snapshot();saveActiveMealPlan();mealPlans.push({...JSON.parse(JSON.stringify(mealPlans[0])),id:'p927',name:'A second meal slot with quite a long name for the weekend'});saveActiveMealPlan();renderList()")
    for target in ("'p927'", 'mealPlans[0].id'):
        before = ev('JSON.stringify([mealPlans.map(p=>p.id),activePlanId])'); count = ev('mealPlans.length')
        ev('openMealSlotManager(%s)' % target); p.wait_for_timeout(200)
        p.locator('[aria-label="Delete meal slot"]').click(); on_top('slot'); assert not asks() and ev('mealPlans.length') == count - 1
        undo(); assert ev('JSON.stringify([mealPlans.map(p=>p.id),activePlanId])') == before, 'meal slot and active slot back'

    # Needs Adjusting, from its own window
    ev("assignRecipeTweaking(meals[0],true,'less salt');persist();openNeedsTweaking(meals[0],null,true)"); p.wait_for_timeout(200)
    p.locator('#needsTweakingDialog [aria-label="Remove Needs Adjusting"]').click(); on_top('adjust'); assert not asks() and not ev('!!meals[0].needsTweaking')
    undo(); assert ev('meals[0].needsTweakingNote') == 'less salt', 'the note is back too'
    # and from the open recipe
    ev('openRecipeViewer(meals[0])'); p.wait_for_timeout(500)
    if p.locator('.recipe-tweaking-status .recipe-tweaking-trash:visible').count():
        p.locator('.recipe-tweaking-status .recipe-tweaking-trash:visible').first.click(); on_top('viewer'); undo(); assert ev('meals[0].needsTweaking') is True
    p.go_back(); p.wait_for_timeout(500)

    # a to-do in the recipe editor: staged, so Undo puts the row back where it was
    ev("meals[0].makeAheadTasks=[{id:'t1',description:'Soak beans',daysBefore:1},{id:'t2',description:'Chop onions',daysBefore:0},{id:'t3',description:'Grate cheese',daysBefore:0}];persist();editId=meals[0].id;render()"); p.wait_for_timeout(600)
    rows = lambda: p.evaluate("document.querySelector('#recipeMakeAhead').readDraft().filter(t=>!t.autoPrep).map(t=>t.id)")
    start = rows(); assert start[:3] == ['t1', 't2', 't3'], start
    p.evaluate("document.querySelector('#recipeMakeAhead').open=true;for(let e=document.querySelector('#recipeMakeAhead');e;e=e.parentElement)if(e.tagName==='DETAILS')e.open=true")
    p.locator('.prep-task-row[data-task-id=t2] .prep-task-summary').click(); p.wait_for_timeout(250)
    p.locator('[aria-label="Delete to-do"]').click(); on_top('todo'); assert not asks() and 't2' not in rows()
    undo(); assert rows() == start, 'back in its place'
    p.locator('.prep-task-row[data-task-id=t2] .prep-task-summary').click(); p.wait_for_timeout(250); p.locator('[aria-label="Delete to-do"]').click(); p.wait_for_timeout(200)
    p.locator('#save').click(force=True); p.wait_for_timeout(700)
    assert [t['id'] for t in ev('meals[0].makeAheadTasks') if not t.get('autoPrep')][:2] == ['t1', 't3'] and toast.count() == 0, 'saved without it; the note leaves with the editor'

    # Edit groceries: a line she added there, with its shopping name; the check and Undo note stay apart
    ed = p.locator('[role=dialog][aria-label="Edit ingredient"]')
    ev("meals[1].ingredients=['1 lb chicken','2 onions','1 cup rice','3 eggs'];noteGroceryAdded(meals[1],'2 onions');persist();openTopIngredientChooser(meals[1])"); p.wait_for_timeout(500)
    dlg = p.locator('[role=dialog][aria-label^="Edit groceries"]')
    look = lambda d: d.evaluate("d=>[...d.querySelectorAll('.grocery-include-row')].map(r=>[r.querySelector('span:not([class])')?.textContent||r.textContent,r.querySelector('input').checked])")

    def drop(d, text, what):
        d.get_by_text(text, exact=False).first.click(); p.wait_for_timeout(250)
        ed.locator('[aria-label="Delete ingredient"]').click(); on_top(what); assert not asks()

    was = look(dlg); assert len(was) == 4
    drop(dlg, 'onions', 'groceries'); assert len(look(dlg)) == 3
    undo(); assert look(dlg) == was, (look(dlg), was)
    drop(dlg, 'onions', 'groceries2'); dlg.locator('[aria-label="Cancel"]').first.click(); p.wait_for_timeout(500)
    assert toast.count() == 0 and ev('meals[1].ingredients.length') == 4, 'X keeps the recipe as it was'

    # a side with no recipe
    ev("openSimpleSideGroceries({id:'x',name:'Chips',ingredients:[{id:'a',text:'Tortilla chips (family-size bag, the restaurant-style kind)'},{id:'b',text:'Salsa',off:true}]},next=>{window.__side=next})"); p.wait_for_timeout(300)
    sd = p.locator('.simple-side-groceries'); was = look(sd)
    drop(sd, 'Tortilla', 'side'); undo(); assert look(sd) == was; sd.locator('[aria-label="Cancel"]').first.click(); p.wait_for_timeout(300)

    # Company snacks
    ev("openEventGroceries('company')"); p.wait_for_timeout(400)
    w = p.locator('.event-grocery-window')
    for text in ('Crackers', 'Sparkling water, the twelve pack with lime'):
        w.locator('input[type=text]').fill(text); w.locator('input[type=text]').press('Enter'); p.wait_for_timeout(150)
    was = look(w); first = w.locator('[aria-label^="Change "]').first.inner_text()
    drop(w, first, 'snacks'); assert len(look(w)) == len(was) - 1; undo(); assert look(w) == was, 'item and switch back'
    w.locator('[aria-label="Cancel"]').first.click(); p.wait_for_timeout(300)

    # Shopping list extras of a group
    ev("setGroupGroceryExtras(cats[0],[{id:'e1',text:'Lemons'},{id:'e2',text:'Bread',off:true}]);openMasterCategoryEditMenu(cats[0])"); p.wait_for_timeout(400)
    names = lambda: p.evaluate("[...document.querySelectorAll('.group-extra-item')].map(r=>r.textContent.trim()+r.querySelector('input').checked)")
    was = names(); assert len(was) == 2, was
    p.locator('.group-extra-name').first.click(); p.wait_for_timeout(250); ed.locator('[aria-label="Delete ingredient"]').click(); on_top('extras'); assert len(names()) == 1
    undo(); assert names() == was
    p.keyboard.press('Escape'); p.wait_for_timeout(200); p.evaluate("document.querySelector('.group-extra-item')?.closest('[role=dialog]')?.querySelector('[aria-label^=Cancel]')?.click()"); p.wait_for_timeout(500)

    # Add to groceries: a line typed there
    ev("openAddRecipeToGroceries(meals[1])"); p.wait_for_timeout(300); a = p.locator('.add-to-groceries-dialog')
    a.locator('input[type=text]').fill('Paper plates'); a.locator('input[type=text]').press('Enter'); p.wait_for_timeout(150)
    n = a.locator('.recipe-bulk-choice').count(); drop(a, 'Paper plates', 'add'); assert a.locator('.recipe-bulk-choice').count() == n - 1
    undo(); assert a.locator('.recipe-bulk-choice').count() == n; a.locator('[aria-label="Cancel"]').click(); p.wait_for_timeout(300)

    # an ingredient deleted from the list on a meal card saves at once
    ev("void editTopRecipeIngredient(meals[1],'2 onions')"); p.wait_for_timeout(250)
    p.locator('[aria-label="Edit ingredient"] [aria-label="Delete ingredient"]').click(); on_top('ingredient'); assert not asks() and ev('meals[1].ingredients.length') == 3
    undo(); assert ev('meals[1].ingredients') == ['1 lb chicken', '2 onions', '1 cup rice', '3 eggs']

    real = [e for e in errors if 'Failed to load resource' not in e]; assert not real, real
    c.close(); print('PASS', name, flush=True)


if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for n in (sys.argv[1:] or ['index.html', 'meal-rotation-test.html']):
            run(b, n)
        b.close()
