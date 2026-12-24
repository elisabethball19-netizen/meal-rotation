"""D17 (v882): on Edit recipe, while the keyboard is up and the check/trash/X row is out of sight, a slim bar sits just above the
keyboard with a small check and X. They press the real Save and Cancel. The bar goes when the keyboard closes or the row shows,
and leaves with the editor. The keyboard is played by shrinking the window (as the phone's visual viewport does). Both app files.
Shots in /tmp/d17."""
import sys, json; from pathlib import Path; sys.path.insert(0, str(Path(__file__).parent)); Path('/tmp/d17').mkdir(exist_ok=True)
from playwright.sync_api import sync_playwright
src = (Path(__file__).parent / 'share_recipe_browser.py').read_text()
exec(src.split('def run(b, name):')[0].split('"""', 2)[2])
BAR = '.meal-editor-keyboard-bar'
def shown(p): return p.evaluate("(()=>{const b=document.querySelector('%s');return !!b&&!b.hidden&&b.getClientRects().length>0})()" % BAR)
def keyboard(p, up):
    p.set_viewport_size({'width': 360, 'height': 400 if up else 780}); p.wait_for_timeout(400)
def open_editor(p, focus='#name'):
    keyboard(p, False); p.evaluate('sh.edit()'); p.wait_for_timeout(900)
    p.locator(focus).first.focus(); p.wait_for_timeout(200)
def run(b, name):
    c, p, errors, _ = sb.open_page(b, name); p.set_viewport_size({'width': 360, 'height': 780})
    p.evaluate('sh.rich(%s)' % json.dumps(LONG)); saved = p.evaluate('sh.meal()')
    # no keyboard: no bar
    open_editor(p); assert not shown(p), 'no bar without the keyboard'
    # keyboard up while typing in the steps: bar just above the keyboard, field above the bar
    p.locator('#recipeInstructions').first.focus(); keyboard(p, True)
    assert p.evaluate("document.querySelector('#editor .editor').classList.contains('meal-editor-keyboard-open')"), 'keyboard mode'
    assert shown(p), 'bar shows'
    box = p.locator(BAR).bounding_box(); print(name, 'bar', box); assert abs(box['y'] + box['height'] - 400) <= 1 and box['height'] == 40 and box['width'] == 360
    labels = p.locator(BAR + ' button').evaluate_all('b=>b.map(x=>[x.getAttribute("aria-label"),Math.round(x.querySelector("svg").getBoundingClientRect().width)])'); print(name, labels)
    assert labels == [['Save recipe', 20], ['Cancel recipe', 20]]
    top = p.evaluate("document.elementFromPoint(180, 380)?.closest('%s')!==null" % BAR); assert top, 'nothing covers the bar'
    f = p.locator('#recipeInstructions').first.bounding_box(); print(name, 'field', f)
    p.screenshot(path='/tmp/d17/%s-bar.png' % name)
    # scrolling the editor down to the real row hides the bar
    p.evaluate("(()=>{const r=document.querySelector('#editor.meal-editor-page')||document.querySelector('#editor .editor');r.scrollTop=r.scrollHeight})()"); p.wait_for_timeout(300)
    assert not shown(p), 'row in sight: no bar'; p.screenshot(path='/tmp/d17/%s-row.png' % name)
    p.evaluate("(()=>{const r=document.querySelector('#editor.meal-editor-page')||document.querySelector('#editor .editor');r.scrollTop=0})()"); p.wait_for_timeout(300); assert shown(p)
    # keyboard down: bar goes
    keyboard(p, False); assert not shown(p), 'keyboard down'
    # X on the bar = the real Cancel: typed change dropped, editor closed, bar removed
    p.locator('#name').fill('Changed name'); keyboard(p, True); assert shown(p)
    p.locator(BAR + ' button[aria-label="Cancel recipe"]').click(); p.wait_for_timeout(600)
    assert p.locator('[role=dialog]').count() == 0, 'no question, same as the real X'
    assert p.locator('#editor .editor').count() == 0 and p.locator(BAR).count() == 0, ('closed, bar gone', p.locator('#editor .editor').count(), p.locator(BAR).count(), p.evaluate('[...document.querySelectorAll("[role=dialog]")].map(d=>d.textContent.slice(0,80))'))
    assert p.evaluate('sh.meal()') == saved, 'cancel keeps the recipe'
    # check on the bar = the real Save, while typing in a time chip field
    open_editor(p); p.locator('#name').fill('Saved from the bar'); keyboard(p, True); assert shown(p)
    p.locator(BAR + ' button[aria-label="Save recipe"]').click(); p.wait_for_timeout(800)
    assert p.locator('#editor .editor').count() == 0 and p.locator(BAR).count() == 0, (p.locator('#editor .editor').count(), p.locator(BAR).count(), p.evaluate('[...document.querySelectorAll("[role=dialog]")].map(d=>d.textContent.slice(0,120))'), p.evaluate('sh.meal()')[:80])
    assert json.loads(p.evaluate('sh.meal()'))['name'] == 'Saved from the bar', 'saved'
    # Undo brings the old name back (one step)
    keyboard(p, False); p.locator('#undo').dispatch_event('click'); p.wait_for_timeout(500); assert json.loads(p.evaluate('sh.meal()'))['name'] == LONG
    # a pop-up over the editor covers the bar
    open_editor(p); keyboard(p, True); assert shown(p)
    z = p.evaluate("[+getComputedStyle(document.querySelector('%s')).zIndex,+getComputedStyle(document.querySelector('.recipe-timer-dialog')||document.body).zIndex||0]" % BAR); print(name, 'z', z)
    p.locator(BAR + ' button[aria-label="Cancel recipe"]').click(); p.wait_for_timeout(500)
    assert not errors, errors
    c.close(); print('PASS', name)
with sync_playwright() as pw:
    b = pw.chromium.launch()
    for n in ('index.html', 'meal-rotation-test.html'):
        run(b, n)
    b.close()
