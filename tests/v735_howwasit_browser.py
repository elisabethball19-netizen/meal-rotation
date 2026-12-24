"""v735 S62: static How was it? dialog; Ask AI page Give feedback card."""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402
sb.fixture.HOOK += '''window.h735={open:i=>{const m=meals.filter(x=>x.name&&!x.leftoversCard)[i||0];window.h735m=m;openHowWasItDialog(m);return m.name+'|'+recipeStatus(m)},status:()=>{const m=meals.find(x=>x.id===h735m.id);return m?[recipeStatus(m),m.triedFeedbackV1&&m.triedFeedbackV1.answer,!!m.favorite,m.triedFeedbackV1&&m.triedFeedbackV1.note||'']:null},note:()=>meals.find(x=>x.id===h735m.id).needsTweakingNote,demote:()=>{const m=meals.find(x=>x.id===h735m.id);m.rotation=false;m.status='up-next'}};'''


def run(b, name):
    tag = name.split('.')[0]
    c, p, errors, prefix = sb.open_page(b, name)
    cdp = p.context.new_cdp_session(p); cdp.send('Emulation.setDeviceMetricsOverride', {'width': 360, 'height': 700, 'deviceScaleFactor': 2, 'mobile': True})
    p.wait_for_timeout(400)
    info = p.evaluate('h735.open(0)'); p.wait_for_timeout(500); print(tag, info)
    panel = '.how-was-it-dialog'
    labels = p.evaluate("[...document.querySelectorAll('.how-was-it-answers>label')].map(l=>l.textContent.trim())"); print(tag, labels)
    assert len(labels) == 3 and not any('Keep it' == x for x in labels) and labels[1] == 'Good, but…' and labels[2] == 'Not for us. Delete from recipes.', labels
    assert labels[0] == 'Loved it. Move to rotation.', labels
    h0 = p.evaluate("document.querySelector('.how-was-it-dialog .recipe-bulk-dialog, .how-was-it-dialog [role=dialog], .how-was-it-dialog>*').getBoundingClientRect().height")
    assert p.locator(panel + ' textarea').is_visible(), 'comments always open'
    muted0 = p.evaluate("[...document.querySelectorAll('.how-was-it-places input')].every(i=>i.disabled)&&document.querySelector('.how-was-it-places').classList.contains('is-muted')"); assert muted0, 'sub choices muted before Good but'
    p.screenshot(path='/tmp/v735-a-%s.png' % tag)
    p.locator(panel + ' input[value=adjust]').check(); p.wait_for_timeout(200)
    h1 = p.evaluate("document.querySelector('.how-was-it-dialog .recipe-bulk-dialog, .how-was-it-dialog [role=dialog], .how-was-it-dialog>*').getBoundingClientRect().height")
    assert abs(h0 - h1) < 1, ('dialog does not change size', h0, h1)
    assert p.evaluate("[...document.querySelectorAll('.how-was-it-places input')].every(i=>!i.disabled)&&!document.querySelector('.how-was-it-places').classList.contains('is-muted')"), 'sub choices live'
    p.screenshot(path='/tmp/v735-b-%s.png' % tag)
    # loved on a meal not in rotation moves it, records quietly (no favorite), keeps the comment
    p.locator(panel + ' [aria-label="Cancel"]').click(); p.wait_for_timeout(300)
    p.evaluate('h735.open(0)'); p.evaluate('h735.demote()'); p.evaluate('h735m.status=h735m.status'); 
    p.locator(panel).wait_for(); p.locator(panel + ' [aria-label="Cancel"]').click(); p.wait_for_timeout(300)
    p.evaluate('h735.open(0)'); p.wait_for_timeout(300)
    lov = p.evaluate("document.querySelector('.how-was-it-answers>label').textContent.trim()"); print(tag, lov)
    p.locator(panel + ' input[value=loved]').check()
    assert p.evaluate("document.querySelector('.how-was-it-dialog textarea').disabled&&document.querySelector('.how-was-it-ai').disabled"), 'Loved it: no comment, no AI'
    p.locator(panel + ' [aria-label="Save answer"]').click(); p.wait_for_timeout(500)
    st = p.evaluate('h735.status()'); print(tag, st)
    assert st[0] == 'rotation' and st[1] == 'loved' and st[2] is False and st[3] == '', st
    # Good but: comment saved only without AI
    p.evaluate("h735.open(1)"); p.wait_for_timeout(300)
    p.locator(panel + ' input[value=adjust]').check(); p.locator(panel + ' textarea').fill('too salty')
    assert p.evaluate("!document.querySelector('.how-was-it-ai').disabled"), 'AI enabled for Good but'
    p.locator(panel + ' [aria-label="Save answer"]').click(); p.wait_for_timeout(400)
    assert p.evaluate("h735.note()")=='too salty', 'note kept without AI'
    p.evaluate("h735.open(2)"); p.wait_for_timeout(300); p.evaluate("window.openAiCardFromRecipe=()=>{}")
    p.locator(panel + ' input[value=adjust]').check(); p.locator(panel + ' textarea').fill('less sauce')
    p.locator(panel + ' .how-was-it-ai').click(); p.wait_for_timeout(400)
    assert not p.evaluate("h735.note()"), 'note NOT kept when AI is used'
    # Not for us deletes at once with Undo (v927, her pick 2026-12-23)
    p.evaluate('h735.open(3)'); p.wait_for_timeout(300)
    p.locator(panel + ' input[value=no]').check(); p.locator(panel + ' [aria-label="Save answer"]').click(); p.wait_for_timeout(500)
    assert p.evaluate('h735.status()') is None and 'Deleted recipes' in p.locator('.serving-undo-toast').inner_text(), 'deleted with an Undo note'
    p.locator('.serving-undo-toast .toast-undo').click(); p.wait_for_timeout(400)
    assert p.evaluate('h735.status()') is not None, 'Undo brings the recipe back'
    # S63: field stays focused after the keyboard closes -> bar comes back
    p.evaluate("document.querySelectorAll('[role=dialog],.modal-overlay').forEach(e=>e.remove())")
    p.evaluate("document.body.insertAdjacentHTML('beforeend','<textarea id=kbt style=position:fixed;top:0;left:0></textarea>');document.getElementById('kbt').focus()"); p.wait_for_timeout(200)
    assert p.evaluate("document.body.classList.contains('meal-keyboard-open')"), 'bar hidden while typing'
    p.set_viewport_size({'width': 360, 'height': 380}); p.wait_for_timeout(300)
    p.set_viewport_size({'width': 360, 'height': 700}); p.wait_for_timeout(500)
    assert not p.evaluate("document.body.classList.contains('meal-keyboard-open')"), 'bar back after the keyboard closes'
    real = [e for e in errors if 'Failed to load resource' not in e]; assert not real, real
    c.close(); print('PASS', name, flush=True)


with sync_playwright() as pw:
    b = pw.chromium.launch()
    for n in ['index.html', 'meal-rotation-test.html']:
        run(b, n)
    b.close()
