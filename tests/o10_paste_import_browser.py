"""O10 (v831): one Import row (paste, link, photo) on New and Edit recipe; pasted whole recipe fills name/ingredients/steps/notes/times;
identical parts do nothing; differing parts ask ONCE (replace differing / second version / cancel) with Undo; never replaces with blank.
Run: python3 tests/o10_paste_import_browser.py (360px shots in /tmp/o10)"""
import sys, os; from pathlib import Path; sys.path.insert(0, str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
sb.fixture.HOOK += r'''window.o10={
 open:()=>{const m=meals.find(x=>!x.temporaryMeal&&!x._scheduledEditorDraft);openEditor(m.id,false);return m.id},
 meal:id=>{const m=meals.find(x=>x.id===id);return {name:m.name,ing:m.ingredients,alt:!!m.aiAltVersion,altIng:m.aiAltVersion?.ingredients||null,steps:JSON.stringify(m.instructions||''),prep:m.prep,total:m.total,notes:m.notes}},
 clear:()=>{for(const id of ['ingredients','recipeInstructions','recipeNotes','prep','totaltime','marinate','servings']){const e=document.getElementById(id);e.value='';e.dispatchEvent(new Event('input',{bubbles:true}))}},
 vals:()=>Object.fromEntries(['name','ingredients','recipeInstructions','recipeNotes','prep','totaltime','marinate','servings'].map(i=>[i,document.getElementById(i).value])),
 set:(id,v)=>{const e=document.getElementById(id);e.value=v;e.dispatchEvent(new Event('input',{bubbles:true}))}
};'''
OUT = Path(os.environ.get('O10_OUT', '/tmp/o10')); OUT.mkdir(parents=True, exist_ok=True)
TEXT = """Title: Lemon Garlic Chicken
Prep: 10 minutes
Cook: 35 minutes
Serves: 4
Ingredients
- 2 lb chicken thighs
- 3 cloves garlic
- 1 lemon
Instructions
1. Season the chicken.
2. Bake until done.
Notes
Great with rice."""
def paste(p, text):
    p.get_by_role('button', name='Paste a whole recipe').click(); p.wait_for_timeout(300)
    d = p.locator('[role=dialog][aria-label="Paste recipe"]'); d.locator('textarea').fill(text)
    d.get_by_role('button', name='Import pasted recipe').click(); p.wait_for_timeout(500)
def run(b, name):
    c, p, errors, _ = sb.open_page(b, name); p.set_viewport_size({'width': 360, 'height': 780})
    mid = p.evaluate('o10.open()'); p.wait_for_timeout(1000)
    row = p.locator('#editor .meal-card-import'); assert row.is_visible()
    labels = row.locator('button').evaluate_all('b=>b.map(x=>x.getAttribute("aria-label"))'); assert labels == ['Paste a whole recipe', 'Import recipe from a website link', 'Import recipe from a photo'], labels
    for sel in ['#ingredientLinkButton', '#ingredientPhotoButton', '#instructionPhotoButton', '#instructionCameraButton']:
        assert not p.locator('#editor ' + sel).first.is_visible() if p.locator('#editor ' + sel).count() else True, sel
    p.screenshot(path=str(OUT / (name + '-edit-row.png')))
    # empty recipe: everything fills, no question
    p.evaluate('o10.clear()'); paste(p, TEXT)
    assert p.locator('[role=dialog]').count() == 0 or not p.locator('.whole-import-dialog').count()
    v = p.evaluate('o10.vals()'); print(v)
    assert 'chicken thighs' in v['ingredients'] and 'Season the chicken' in v['recipeInstructions'] and 'Great with rice' in v['recipeNotes']
    assert v['prep'] == '10' and v['totaltime'] == '45' and v['servings'] == '4', v
    # identical paste: nothing asked, nothing changed
    paste(p, TEXT); assert not p.locator('.whole-import-dialog').count(); assert p.evaluate('o10.vals()') == v
    # a part that differs: one window, only the differing part listed
    changed = TEXT.replace('2. Bake until done.', '2. Pan fry until done.')
    paste(p, changed); d = p.locator('.whole-import-dialog'); assert d.is_visible()
    rows = d.locator('.whole-import-parts label').all_inner_texts(); assert [r.strip() for r in rows] == ['Steps'], rows
    assert d.locator('.recommended-choice').count() == 0  # v833: the filled radio is enough, no outline
    d.screenshot(path=str(OUT / (name + '-dialog.png')))
    d.get_by_role('button', name='Cancel import').click(); p.wait_for_timeout(300); assert p.evaluate('o10.vals()') == v
    paste(p, changed); p.locator('.whole-import-dialog').get_by_role('button', name='Apply import').click(); p.wait_for_timeout(500)
    v2 = p.evaluate('o10.vals()'); assert 'Pan fry' in v2['recipeInstructions'] and v2['ingredients'] == v['ingredients'] and v2['name'] == v['name'], v2
    p.locator('.serving-undo-toast .toast-undo', has_text='Undo').click(); p.wait_for_timeout(300); assert p.evaluate('o10.vals()') == v, (p.evaluate('o10.vals()'), v)
    # never replace with blank: no notes in the import keeps the notes
    paste(p, TEXT.replace('Notes\nGreat with rice.', '')); assert not p.locator('.whole-import-dialog').count(); assert p.evaluate('o10.vals()')['recipeNotes'] == v['recipeNotes']
    # a time that differs is listed as Times and servings
    p.evaluate("o10.set('prep','5')"); paste(p, TEXT)
    d = p.locator('.whole-import-dialog'); assert [r.strip() for r in d.locator('.whole-import-parts label').all_inner_texts()] == ['Times and servings']
    d.get_by_role('button', name='Apply import').click(); p.wait_for_timeout(400); assert p.evaluate('o10.vals()')['prep'] == '10'
    # second version: whole import, original stays
    p.evaluate("o10.set('recipeInstructions','Totally different step.')")
    p.locator('.serving-undo-toast .toast-dismiss').click()  # v950: the note is at the top now
    p.get_by_role('button', name='Paste a whole recipe').click(); p.wait_for_timeout(300)
    dd = p.locator('[role=dialog][aria-label="Paste recipe"]'); dd.locator('textarea').fill(TEXT.replace('1 lemon', '2 lemons')); dd.get_by_role('button', name='Import pasted recipe').click(); p.wait_for_timeout(500)
    d = p.locator('.whole-import-dialog'); d.get_by_label('Keep this recipe as it is, and save the import as a second version').check(); d.get_by_role('button', name='Apply import').click(); p.wait_for_timeout(600)
    # v833: the unsaved-edit prompt names version 1 on this path
    assert p.locator('[role=dialog]').filter(has_text='Save meal changes').count() == 0
    dlg = p.locator('[role=dialog]').filter(has_text='Save changes to version 1 before closing?'); assert dlg.count() == 1
    dlg.locator('button').nth(1).click(); p.wait_for_timeout(900)
    m = p.evaluate('o10.meal(%s)' % mid); print(m); assert m['alt'] is True and any('2 lemons' in x for x in m['ing']) is True or any('2 lemons' in x for x in (m['altIng'] or []))
    assert not errors, errors
    print('PASS', name, 'o10'); c.close()
with sync_playwright() as pw:
    b = pw.chromium.launch(args=['--no-sandbox'])
    for n in ('index.html', 'meal-rotation-test.html'): run(b, n)
    b.close()
