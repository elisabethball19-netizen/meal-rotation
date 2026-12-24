"""S200 (v837): the AI's short description of a dish is kept at the top of the recipe's Notes.
Covers reading the description (Description line, free text under the Title, Group/Why lines, intro before the Title,
bold/italic, no description), new AI recipes, replacing or versioning a recipe that already has notes (the description
alone never replaces her notes), paste import into a filled recipe, and that no helper field is left in saved data.
Run: python3 tests/s200_ai_description_browser.py (360px shots in /tmp/s200)"""
import sys, os, json; from pathlib import Path; sys.path.insert(0, str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
sb.fixture.HOOK += r'''window.s200={
 item:t=>{const i=askAiItemFromAnswer(t);return {name:i.name,notes:i.notes||'',desc:i.aiDescription||'',ing:i.ingredients,why:i.aiWhy||''}},
 format:()=>buildAiJobRequest('write',{input:'soup'}),
 recipe:(notes)=>{const m=meals.find(x=>!x.temporaryMeal&&!x._scheduledEditorDraft&&!x.aiAltVersion&&!x.spiceMix);m.notes=notes;persist();return m.id},
 meal:id=>{const m=meals.find(x=>x.id===id);return {notes:m.notes||'',alt:!!m.aiAltVersion,altNotes:m.aiAltVersion?.notes||'',fromOriginal:!!m.notesFromOriginal}},
 leftover:()=>meals.filter(m=>Object.hasOwn(m,'aiDescription')).length,
 saveFromRecipe:(id,t)=>{const m=meals.find(x=>x.id===id);window.__done=null;saveAiAnswerFromRecipe(m,[askAiItemFromAnswer(t)]).then(v=>window.__done=v);return true},
 count:()=>meals.length,
 review:(id,t)=>{const m=meals.find(x=>x.id===id);setAiPending({job:'convert',recipeId:String(m.id),recipeName:m.name,at:Date.now()});reviewAiAnswer(t);return true},
 suggest:t=>{addAiSuggestionsFromAnswer(t);const s=aiSuggestState();const all=[...s.queue,...(s.current?[s.current]:[])];const x=all.find(i=>i.name==='Lemon Garlic Chicken');return {notes:x.notes,why:x.aiWhy}},
 desc:t=>aiAnswerDescription(t),
 addNew:t=>{const r=aiImportRecord(askAiItemFromAnswer(t));meals.push({...r,id:id++,cat:'',aiRecipe:true,aiAdded:true,rotation:false});persist();return meals.at(-1).id},
 openEditor:id=>{openEditor(id,false);return true},
 vals:()=>document.getElementById('recipeNotes').value,
 dialogParts:()=>[...document.querySelectorAll('.whole-import-parts label')].map(x=>x.textContent.trim())
};'''
OUT = Path(os.environ.get('S200_OUT', '/tmp/s200')); OUT.mkdir(parents=True, exist_ok=True)
DESC = 'A bright, zesty weeknight dinner with crispy skin and a garlicky pan sauce.'
BASE = """Title: Lemon Garlic Chicken
{head}Prep time: 10 minutes
Cook time: 35 minutes
Servings: 4
Ingredients
2 lb chicken thighs [1, 2]
3 cloves garlic [2]
Instructions
1. Season the chicken.
2. Bake with the garlic until done.
{notes}"""
def ans(head='', notes='Notes\nGreat with rice.'):
    return BASE.format(head=head, notes=notes)
def run(b, name):
    c, p, errors, _ = sb.open_page(b, name); p.set_viewport_size({'width': 360, 'height': 780})
    it = lambda t: p.evaluate('t=>s200.item(t)', t)
    # the request asks for a description line, right under the title
    fmt = p.evaluate('s200.format()'); assert 'Title: Recipe name\nDescription: One or two sentences about the dish.\nPrep time' in fmt, fmt[-400:]
    # 1 Description line + Notes: description first, then her notes
    r = it(ans('Description: ' + DESC + '\n')); assert r['notes'] == DESC + '\n\nGreat with rice.', r; assert r['desc'] == DESC
    # 2 free text under the title (what AIs write when they ignore the format), markdown removed
    r = it(ans('\n*' + DESC + '*\n\n')); assert r['notes'].startswith(DESC + '\n\n'), r
    r = it(ans('**' + DESC + '**\n').replace('Title:', '**Title:**')); assert r['desc'] == DESC, r
    # two sentences on two lines join into one paragraph
    r = it(ans('A bright dinner.\nIt is quick.\n')); assert r['desc'] == 'A bright dinner. It is quick.', r
    # 3 no description: notes unchanged
    r = it(ans()); assert r['notes'] == 'Great with rice.' and r['desc'] == '', r
    r = it(ans(notes='')); assert r['notes'] == '' and r['desc'] == '', r
    # 4 description and no notes
    r = it(ans('Description: ' + DESC + '\n', notes='')); assert r['notes'] == DESC, r
    # 5 Group and Why lines (recipe ideas) are not the description; Why still read
    r = p.evaluate('t=>s200.suggest(t)', ans('Group: Chicken\nWhy: Uses what you love.\nDescription: ' + DESC + '\n'))
    assert r['notes'] == DESC + '\n\nGreat with rice.' and r['why'] == 'Uses what you love.', r
    r = it(ans('Group: Chicken\nWhy: Uses what you love.\n')); assert r['desc'] == '' and r['notes'] == 'Great with rice.', r
    # 6 chatter before the Title (e.g. the convert job's list of changes) is not the description
    r = it('Here is your recipe! I swapped the soy sauce.\n\n' + ans()); assert r['desc'] == '' and r['notes'] == 'Great with rice.', r
    # 7 no Ingredients heading: bullet lines right under the title are not taken as a description
    r = p.evaluate('t=>s200.desc(t)', "Title: Quick Rice\n- 1 cup rice\n- 2 cups water\nInstructions\n1. Cook the rice."); assert r == '', r
    # 8 the description is already in the AI's notes: not added twice
    r = it(ans('Description: ' + DESC + '\n', notes='Notes\n' + DESC)); assert r['notes'] == DESC, r
    # long description kept whole
    long = ' '.join(['This hearty, slow-simmered dish has a very long description that goes on.'] * 8)
    r = it(ans('Description: ' + long + '\n')); assert r['desc'] == long, r

    # new AI recipe: notes carry the description, no helper field saved
    nid = p.evaluate('t=>s200.addNew(t)', ans('Description: ' + DESC + '\n')); assert p.evaluate('id=>s200.meal(id)', nid)['notes'] == DESC + '\n\nGreat with rice.'
    assert p.evaluate('s200.leftover()') == 0

    # Update recipe from the recipe page (direct save) on a recipe that has notes
    def save_from_recipe(mid, text, choice):
        p.evaluate('([id,t])=>s200.saveFromRecipe(id,t)', [mid, text]); p.wait_for_timeout(300)
        p.locator('.ai-save-mode .ai-choice', has_text=choice).first.click(); p.wait_for_function('window.__done!==null', timeout=5000); p.wait_for_timeout(400)
        p.keyboard.press('Escape'); p.wait_for_timeout(200)
    mid = p.evaluate('s200.recipe("My own note: use the big pan.")')
    save_from_recipe(mid, ans('Description: ' + DESC + '\n', notes=''), 'Replace the original')
    m = p.evaluate('id=>s200.meal(id)', mid); assert m['notes'] == 'My own note: use the big pan.' and m['fromOriginal'], m
    # AI notes of its own + description replace her notes (as before), description on top
    save_from_recipe(mid, ans('Description: ' + DESC + '\n'), 'Replace the original')
    m = p.evaluate('id=>s200.meal(id)', mid); assert m['notes'] == DESC + '\n\nGreat with rice.' and not m['fromOriginal'], m
    # second version: version 1 keeps her notes, version 2 keeps them too when the AI wrote only a description
    mid = p.evaluate('s200.recipe("Version one note.")')
    save_from_recipe(mid, ans('Description: ' + DESC + '\n', notes=''), 'second version')
    m = p.evaluate('id=>s200.meal(id)', mid); assert m['alt'] and m['notes'] == 'Version one note.' and m['altNotes'] == 'Version one note.', m
    # recipe with no notes: the description fills them
    mid = p.evaluate('s200.recipe("")')
    save_from_recipe(mid, ans('Description: ' + DESC + '\n', notes=''), 'Replace the original')
    assert p.evaluate('id=>s200.meal(id)', mid)['notes'] == DESC
    assert p.evaluate('s200.leftover()') == 0

    # review editor path (Change a recipe answer pasted on the Ask AI page): Notes shows the description, Save keeps her notes
    mid = p.evaluate('s200.recipe("Review path note.")')
    p.evaluate('([id,t])=>s200.review(id,t)', [mid, ans('Description: ' + DESC + '\n', notes='')]); p.wait_for_timeout(500)
    p.locator('.ai-save-mode .ai-choice', has_text='Replace the original').first.click(); p.wait_for_timeout(1500)
    assert p.evaluate('s200.vals()') == DESC, p.evaluate('s200.vals()')
    p.locator('#editor button[aria-label^="Save"]').first.click(); p.wait_for_timeout(1200)
    m = p.evaluate('id=>s200.meal(id)', mid); assert m['notes'] == 'Review path note.', m
    assert p.evaluate('s200.leftover()') == 0
    # paste a whole recipe into a recipe that already has notes
    mid = p.evaluate('s200.recipe("Keep this note.")'); p.evaluate('id=>s200.openEditor(id)', mid); p.wait_for_timeout(900)
    def paste(text):
        p.evaluate("document.querySelectorAll('.toast-dismiss').forEach(x=>x.click())"); p.get_by_role('button', name='Paste a whole recipe').click(); p.wait_for_timeout(300)
        d = p.locator('[role=dialog][aria-label="Paste recipe"]'); d.locator('textarea').fill(text)
        d.get_by_role('button', name='Import pasted recipe').click(); p.wait_for_timeout(500)
    for fid in ['ingredients', 'recipeInstructions']:
        p.evaluate("id=>{const e=document.getElementById(id);e.value='';e.dispatchEvent(new Event('input',{bubbles:true}))}", fid)
    paste(ans('Description: ' + DESC + '\n', notes=''))
    assert not p.locator('.whole-import-dialog').count(), 'description alone should not ask to replace notes'
    assert p.evaluate('s200.vals()') == 'Keep this note.'
    # with notes of its own the pop-up lists Notes, and the description comes with them
    paste(ans('Description: ' + DESC + '\n')); assert p.evaluate('s200.dialogParts()') == ['Notes'], p.evaluate('s200.dialogParts()')
    p.locator('.whole-import-dialog').screenshot(path=str(OUT / (name + '-dialog.png')))
    p.locator('.whole-import-dialog').get_by_role('button', name='Apply import').click(); p.wait_for_timeout(400)
    assert p.evaluate('s200.vals()') == DESC + '\n\nGreat with rice.'
    # empty notes: the description fills them, no question
    p.evaluate("()=>{const e=document.getElementById('recipeNotes');e.value='';e.dispatchEvent(new Event('input',{bubbles:true}))}")
    paste(ans('Description: ' + DESC + '\n', notes='')); assert not p.locator('.whole-import-dialog').count(); assert p.evaluate('s200.vals()') == DESC
    assert not errors, errors
    print('PASS', name, 's200'); c.close()
with sync_playwright() as pw:
    b = pw.chromium.launch(args=['--no-sandbox'])
    for n in ('index.html', 'meal-rotation-test.html'): run(b, n)
    b.close()
