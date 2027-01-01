"""S467 (a user's screenshot 2027-01-01): deleting an automatic to-do (Defrost, Marinate) in Edit recipe and tapping the check showed 'Your draft changed while
confirmation was open' every time, and the recipe could not be saved. Both app files: the delete saves at once and stays deleted, Undo before saving, X and Back,
a to-do she typed herself, two deletes, a question on the way (Remove from group?), a real change behind that question, app Undo/Redo, reload. Made-up recipes only.
Run: python3 tests/s467_save_after_todo_delete_browser.py [index.html|meal-rotation-test.html]  (360px shot in /tmp/s467)"""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
OUT = Path('/tmp/s467'); OUT.mkdir(parents=True, exist_ok=True)
sb.fixture.HOOK += r'''window.s467={run:c=>eval(c)};
{let n=0;const iso=Date.prototype.toISOString;Date.prototype.toISOString=function(){return iso.call(new Date(this.getTime()+(++n)))}} /* a phone is slow enough for the clock to move on while saving; a fast computer isn't */'''
LONG = 'Smoky Sheet Pan Chicken Thighs with Lime Yogurt and Quick Pickled Radishes'


def run(b, name):
    c, p, errors, prefix = sb.open_page(b, name); p.set_viewport_size({'width': 360, 'height': 780}); p.set_default_timeout(6000); wait = p.wait_for_timeout
    ev = lambda code: p.evaluate('c=>s467.run(c)', code)
    rows = p.locator('#recipeMakeAhead .make-ahead-task-editor'); message = p.get_by_text('is not saved yet').or_(p.get_by_text('draft changed'))
    def setup():
        ev("(()=>{const m=meals[0];m.name='%s';m.ingredients=['2 lb chicken thighs','1 lime'];m.instructions=['Marinate the chicken overnight.','Roast the chicken.'];m.makeAheadTasks=[{id:'own1',description:'Soak the beans',daysBefore:1}];persist();renderList()})()" % LONG); wait(150)
    def edit(): ev('openEditor(meals[0].id,false)'); wait(700); return rows.all_inner_texts()
    def delete(text): rows.filter(has_text=text).locator('.prep-task-tap').click(); wait(250); p.get_by_role('button', name='Delete to-do').click(); wait(250)
    save = lambda: (p.locator('#save').evaluate('b=>b.click()'), wait(600))
    def saved(what): assert not message.count(), (what, message.all_inner_texts()); assert not p.locator('#save').count(), (what, 'editor closed')
    shown = lambda: ev('recipeMakeAheadTasks(meals[0]).map(t=>t.description)')
    has = lambda w: any(w in t for t in shown())
    # the report: one automatic to-do deleted, then the check; other edits are saved with it
    prefs = lambda: ev('Object.assign(makeAheadDisplayPrefs,{showMakeAheadReminders:true,automaticDefrost:true,automaticMarinating:true})')
    prefs(); setup(); before = edit(); assert any('Defrost' in t for t in before) and any('arinat' in t for t in before) and len(before) == 3, before
    delete('Defrost'); p.locator('#recipeNotes').fill('Serve with rice'); save(); saved('defrost'); assert not has('Defrost') and has('arinat') and has('Soak') and ev('meals[0].notes') == 'Serve with rice', shown()
    assert ev("typeof meals[0].makeAheadTasks.find(t=>t.autoSuppressed).autoSuppressedAt") == 'string'
    again = edit(); assert len(again) == 2 and not any('Defrost' in t for t in again); save(); saved('saved again')
    p.reload(); wait(1500); prefs(); assert not has('Defrost') and has('arinat')
    # app Undo and Redo
    setup(); edit(); delete('Defrost'); save(); saved('for undo'); p.locator('#undo').evaluate('b=>b.click()'); wait(400); assert has('Defrost'); p.locator('#redo').evaluate('b=>b.click()'); wait(400); assert not has('Defrost')
    # both automatic ones and her own
    setup(); edit(); delete('Defrost'); delete('arinat'); delete('Soak'); assert rows.count() == 0; save(); saved('all three'); assert shown() == [], shown()
    # Undo in the message, before saving; and deleted again after Undo
    setup(); edit(); delete('Defrost'); p.locator('.serving-undo-toast .toast-undo').click(); wait(300); assert rows.count() == 3; save(); saved('undone'); assert has('Defrost')
    edit(); delete('Defrost'); p.locator('.serving-undo-toast .toast-undo').click(); wait(300); delete('Defrost'); save(); saved('deleted twice'); assert not has('Defrost')
    # edited, then deleted
    setup(); edit(); rows.filter(has_text='Defrost').locator('.prep-task-tap').click(); wait(250); p.locator('.preparation-task-dialog').get_by_label('What to prepare').fill('Thaw it all'); p.get_by_role('button', name='Save to-do').click(); wait(250); delete('Thaw it all'); save(); saved('edited'); assert not has('Thaw') and not has('Defrost')
    # X leaves everything as it was
    setup(); raw = ev('JSON.stringify(meals[0].makeAheadTasks)'); edit(); delete('Defrost'); p.locator('#cancel').evaluate('b=>b.click()'); wait(500)
    for label in ('Discard', 'Discard changes', "Don't save"):
        q = p.get_by_role('button', name=label, exact=True)
        if q.count(): q.first.click(); wait(300)
    assert ev('JSON.stringify(meals[0].makeAheadTasks)') == raw and has('Defrost')
    # Back asks; saving from there goes through too
    setup(); edit(); delete('Defrost'); p.go_back(); wait(800); q = p.locator('[role=dialog]').filter(has_text='Save meal changes before closing?'); assert q.count() == 1
    q.get_by_role('button', name='Yes').click(); wait(800); saved('from Back'); assert not has('Defrost')
    # a question on the way: nothing touched behind it goes through; a real change behind it is kept and explained
    d = p.locator('[role=dialog]').filter(has_text='Remove from group?'); yes = lambda: (d.get_by_role('button', name='Confirm removal').click(), wait(600))
    setup(); ev("(()=>{meals[1].linkedMealIds=[String(meals[0].id)];persist()})()"); edit(); delete('Defrost'); p.locator('#editor .meal-group-row').first.click(); wait(300)
    for i in range(p.locator('[role=dialog] input[type=checkbox]:checked').count()): p.locator('[role=dialog] input[type=checkbox]:checked').first.click()
    p.get_by_role('button', name='Apply selected groups').click(); wait(300)
    p.locator('#save').evaluate('b=>b.click()'); wait(500); assert d.count() == 1, 'question shown'
    p.locator('#recipeNotes').evaluate("e=>{e.value='Typed behind the question'}"); yes(); assert message.count() == 1; p.screenshot(path=str(OUT / (name.split('.')[0] + '-message.png')))
    p.get_by_role('button', name='OK', exact=True).click(); wait(300); assert p.locator('#recipeNotes').input_value() == 'Typed behind the question'
    p.locator('#save').evaluate('b=>b.click()'); wait(500); yes(); saved('after the question'); m = ev("(()=>{const m=meals.find(m=>m.name==='%s');return [m.notes,m.cat,recipeMakeAheadTasks(m).map(t=>t.description).join()]})()" % LONG); assert m[0] == 'Typed behind the question' and m[1] == '' and 'Defrost' not in m[2], m
    real = [e for e in errors if 'Failed to load resource' not in e]; assert not real, real
    c.close(); print('PASS', name, flush=True)


if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for n in (sys.argv[1:] or ['index.html', 'meal-rotation-test.html']): run(b, n)
        b.close()
