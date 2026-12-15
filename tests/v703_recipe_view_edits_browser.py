"""v703 (S8, S9): Needs Adjusting icon in the recipe top row; small Notes and Tags pencils with their own edit windows."""
import sys, json
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402
sb.fixture.HOOK += '''window.h103={prep:()=>{const m=meals.find(x=>(x.ingredients||[]).length>1);m.notes='Original note';m.labels=['Dinner','Weekend'];delete m.needsTweaking;delete m.needsTweakingNote;return m.id},open:()=>{const m=meals.find(x=>(x.ingredients||[]).length>1);openSavedMealRecipe(m)},link:()=>{const ms=meals.filter(x=>(x.ingredients||[]).length>1),m=ms[0],o=meals.find(x=>x!==m);m.linkedMealIds=[o.id];m.labels=[];m.notes='A note';delete m.needsTweaking;return o.name},clearNotes:()=>{const m=meals.find(x=>(x.ingredients||[]).length>1);m.notes=''},timed:()=>{const m=meals.find(x=>(x.ingredients||[]).length>1);m.instructions='1. Simmer for 30 minutes.';m.url='https://example.com/orig';m.notes='N';m.labels=['A'];const o=meals.find(x=>x!==m);m.linkedMealIds=[o.id];delete m.needsTweaking},get:()=>{const m=meals.find(x=>(x.ingredients||[]).length>1);return JSON.stringify({notes:m.notes,labels:m.labels,adj:m.needsTweaking,note:m.needsTweakingNote,flag:m.notesFromOriginal})}};'''


def run(b, name):
    c, p, errors, prefix = sb.open_page(b, name)
    p.set_viewport_size({'width': 360, 'height': 740}); p.wait_for_timeout(400)
    p.evaluate('h103.prep()'); p.evaluate('h103.open()'); p.wait_for_timeout(900)
    # S8: icon in the title action row, gone from the bottom
    assert p.locator('.recipe-title-actions .recipe-adjust-icon').count() == 1, 'Needs Adjusting icon in the top row'
    assert p.locator('.recipe-needs-tweaking').count() == 0, 'old bottom action is gone'
    same = p.evaluate("(()=>{const a=document.querySelector('.recipe-adjust-icon').getBoundingClientRect(),e=document.querySelector('.recipe-title-actions .recipe-header-icon').getBoundingClientRect();return [Math.round(a.width),Math.round(a.height),Math.round(e.width),Math.round(e.height)]})()")
    assert same[0] == same[2] and same[1] == same[3], same
    p.locator('.recipe-adjust-icon').evaluate('e=>e.click()'); p.wait_for_timeout(500)
    assert p.locator('#needsTweakingDialog').count() == 1, 'icon opens the Needs Adjusting window'
    p.locator('#needsTweakingNote').fill('Less salt'); p.locator('#needsTweakingDialog button[aria-label="Save Needs Adjusting"]').evaluate('e=>e.click()'); p.wait_for_timeout(600)
    g = json.loads(p.evaluate('h103.get()')); assert g['adj'] is True and g['note'] == 'Less salt', g
    # S9: pencils
    assert p.locator('.recipe-section-head', has_text='Notes').locator('.recipe-section-pencil').count() == 1
    assert p.locator('.recipe-section-head', has_text='Tags').locator('.recipe-section-pencil').count() == 1
    assert p.locator('.recipe-section-pencil').evaluate_all('xs=>xs.map(x=>{const r=x.getBoundingClientRect();return r.width>=44&&r.height>=44})') == [True, True, True, True]  # v738: Ingredients, Steps, Notes, Tags
    p.evaluate("document.querySelector('.recipe-section-head').scrollIntoView({block:'center'})"); p.wait_for_timeout(300)
    p.screenshot(path='/tmp/v703-sections-' + name.split('.')[0] + '.png')
    p.locator('.recipe-section-head', has_text='Notes').locator('.recipe-section-pencil').evaluate('e=>e.click()'); p.wait_for_timeout(500)
    assert p.locator('#recipeSectionDialog textarea').input_value() == 'Original note'
    p.screenshot(path='/tmp/v703-notes-dialog-' + name.split('.')[0] + '.png')
    p.locator('#recipeSectionDialog textarea').fill('Edited while cooking')
    p.locator('#recipeSectionDialog button[aria-label="Save notes"]').evaluate('e=>e.click()'); p.wait_for_timeout(600)
    assert p.locator('#recipeSectionDialog').count() == 0
    assert 'Edited while cooking' in p.locator('.recipe-viewer-notes').inner_text()
    assert json.loads(p.evaluate('h103.get()'))['notes'] == 'Edited while cooking'
    # tags: remove one, add one
    p.locator('.recipe-section-head', has_text='Tags').locator('.recipe-section-pencil').evaluate('e=>e.click()'); p.wait_for_timeout(500)
    p.screenshot(path='/tmp/v703-tags-dialog-' + name.split('.')[0] + '.png')
    p.locator('#recipeSectionDialog .recipe-tag-remove').first.evaluate('e=>e.click()')
    p.locator('#recipeSectionDialog input').fill('Quick'); p.locator('#recipeSectionDialog button[aria-label="Add this tag"]').evaluate('e=>e.click()')
    p.locator('#recipeSectionDialog button[aria-label="Save tags"]').evaluate('e=>e.click()'); p.wait_for_timeout(600)
    assert json.loads(p.evaluate('h103.get()'))['labels'] == ['Weekend', 'Quick'], p.evaluate('h103.get()')
    chips = p.locator('.recipe-viewer-tags .recipe-tag-chip').all_inner_texts(); assert chips == ['Weekend', 'Quick'], chips
    # cancel changes nothing
    p.locator('.recipe-section-head', has_text='Notes').locator('.recipe-section-pencil').evaluate('e=>e.click()'); p.wait_for_timeout(400)
    p.locator('#recipeSectionDialog textarea').fill('NOPE'); p.locator('#recipeSectionDialog button[aria-label="Cancel"]').evaluate('e=>e.click()'); p.wait_for_timeout(300)
    assert json.loads(p.evaluate('h103.get()'))['notes'] == 'Edited while cooking'
    # v705: S10 filled icon, S11 Tags header without tags, S12 order, S13 no sideways overflow
    fill = p.evaluate("getComputedStyle(document.querySelector('.recipe-adjust-icon circle')).fill")
    assert fill in ('rgb(255, 243, 196)',), fill
    p.evaluate('h103.link()'); p.evaluate('h103.open()'); p.wait_for_timeout(900)
    heads = p.evaluate("[...document.querySelectorAll('#recipeViewer h2')].map(h=>h.textContent)")
    assert heads.index('Notes') < heads.index('Linked recipes') < heads.index('Tags'), heads
    tp = p.locator('.recipe-section-head', has_text='Tags').locator('.recipe-section-pencil')
    assert tp.count() == 1 and p.locator('.recipe-viewer-tags').count() == 0, 'Tags header and pencil with no tags'
    tp.evaluate('e=>e.click()'); p.wait_for_timeout(400)
    p.locator('#recipeSectionDialog input').fill('Soup'); p.locator('#recipeSectionDialog button[aria-label="Add this tag"]').evaluate('e=>e.click()')
    p.locator('#recipeSectionDialog button[aria-label="Save tags"]').evaluate('e=>e.click()'); p.wait_for_timeout(600)
    assert p.locator('.recipe-viewer-tags .recipe-tag-chip').all_inner_texts() == ['Soup']
    p.evaluate('h103.clearNotes()'); p.evaluate('h103.open()'); p.wait_for_timeout(700)
    np_ = p.locator('.recipe-section-head', has_text='Notes').locator('.recipe-section-pencil')
    assert np_.count() == 1 and p.locator('.recipe-viewer-notes').count() == 0, 'Notes header and pencil with no notes'
    np_.evaluate('e=>e.click()'); p.wait_for_timeout(400)
    p.locator('#recipeSectionDialog textarea').fill('First note'); p.locator('#recipeSectionDialog button[aria-label="Save notes"]').evaluate('e=>e.click()'); p.wait_for_timeout(600)
    assert 'First note' in p.locator('.recipe-viewer-notes').inner_text()
    # v707: right-hand icons share one vertical line
    p.evaluate('h103.timed()'); p.evaluate('h103.open()'); p.wait_for_timeout(900)
    cx = p.evaluate("(()=>{const q=s=>[...document.querySelectorAll(s)].map(e=>{const r=e.getBoundingClientRect();return r.left+r.width/2});return {timer:q('#recipeViewer .recipe-step-timer svg'),pencil:q('#recipeViewer .recipe-section-pencil svg'),orig:q('#recipeViewer .recipe-original svg'),linked:q('#recipeViewer .recipe-footer-linked svg')}})()")
    allx = [x for v in cx.values() for x in v]
    assert all(len(v) >= 1 for v in cx.values()), cx
    assert max(allx) - min(allx) <= 1.5, cx
    for mode in range(2):
        over = p.evaluate("[...document.querySelectorAll('#recipeViewer .recipe-pane,#recipeViewer article')].map(e=>e.scrollWidth-e.clientWidth)")
        assert all(x <= 0 for x in over), over
        p.locator('.recipe-view-mode').evaluate('e=>e.click()'); p.wait_for_timeout(600)
    real = [e for e in errors if 'Failed to load resource' not in e]; assert not real, real
    c.close(); print('PASS', name, flush=True)


with sync_playwright() as pw:
    b = pw.chromium.launch()
    for n in ['index.html', 'meal-rotation-test.html']:
        run(b, n)
    b.close()
