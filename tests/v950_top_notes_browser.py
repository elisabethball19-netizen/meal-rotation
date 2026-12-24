"""v950 (S3): notes (Undo and plain ones) show at the top of the screen and go away with the X or a swipe; Undo still works.
Run: python3 tests/v950_top_notes_browser.py (360px shots in /tmp/v950)"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
OUT = Path('/tmp/v950'); OUT.mkdir(exist_ok=True)
sb.fixture.HOOK += r"""window.h948={run:c=>eval(c)};"""
LONG = 'Grilled Chicken Shawarma with Lemon Garlic Yogurt Sauce moved to rotation'

def run(b, name):
    tag = name.split('.')[0]
    c, p, errors, _ = sb.open_page(b, name); p.set_viewport_size({'width': 360, 'height': 740}); p.wait_for_timeout(300)
    ev = lambda code: p.evaluate('c=>h948.run(c)', code)
    undo, note = p.locator('.serving-undo-toast'), p.locator('#aiToast')
    box = lambda l: l.bounding_box()
    shot = lambda n: (p.wait_for_timeout(250), p.screenshot(path=OUT / (tag + '-' + n + '.png')))
    def fits(l):
        p.wait_for_timeout(250); r = box(l); assert r['y'] < 14 and r['x'] >= 8 and r['x'] + r['width'] <= 352, r
        x = l.locator('.toast-dismiss'); assert x.evaluate("e=>{const r=e.getBoundingClientRect();return e.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2))}"), 'X can be tapped'
        return r
    def drag(l, dx, dy):
        r = box(l); x, y = r['x'] + 40, r['y'] + r['height'] / 2; p.mouse.move(x, y); p.mouse.down(); p.mouse.move(x + dx, y + dy, steps=12); p.mouse.up(); p.wait_for_timeout(250)
    for page in ("showTop=true;renderList({readOnly:true})", "showTop=false;renderList({readOnly:true})"):
        ev(page)
        was = ev('meals[0].favorite===true'); ev("toggleRecipeFavorite(meals[0]);showServingUndoToast(%r)" % LONG)
        fits(undo); shot('undo-long')
        undo.locator('.toast-dismiss').click(); p.wait_for_timeout(100); assert undo.count() == 0 and ev('meals[0].favorite===true') != was, 'X keeps the change'
        for move in ((0, -40), (90, 0), (-90, 0)):
            ev("showServingUndoToast('Saved')"); fits(undo); drag(undo, *move); assert undo.count() == 0, move
        ev("showServingUndoToast('Saved')"); fits(undo); drag(undo, 20, 0); assert undo.count() == 1, 'a small nudge springs back'
        p.wait_for_timeout(200); assert abs(box(undo)['x'] + box(undo)['width'] / 2 - 180) < 1
        # a swipe that starts on Undo is not a tap on Undo
        r = box(undo.locator('.toast-undo')); p.mouse.move(r['x'] + 20, r['y'] + 20); p.mouse.down(); p.mouse.move(r['x'] + 8, r['y'] + 20); p.mouse.move(r['x'] + 2, r['y'] + 20); p.mouse.up(); p.wait_for_timeout(200)
        assert undo.count() == 1 and ev('meals[0].favorite===true') != was
        undo.locator('.toast-undo').click(); p.wait_for_timeout(300); assert ev('meals[0].favorite===true') == was and undo.count() == 0, 'Undo'
        ev("aiToast('Recipe copied. Paste it anywhere.')"); fits(note); shot('note'); drag(note, 0, -40); assert note.count() == 0
        # both at once: the note sits under the Undo note, neither covers the other
        ev("showServingUndoToast(%r);aiToast('2 new ingredients were added to your master grocery list.',{width:'min(88vw,400px)',action:{label:'Review',run:()=>{window.reviewed=(window.reviewed||0)+1}}})" % LONG)
        a = fits(undo); q = box(note); assert q['y'] >= a['y'] + a['height'] + 6 and q['x'] + q['width'] <= 352, (a, q); shot('both')
        note.get_by_role('button', name='Review').click(); assert p.evaluate('window.reviewed') and note.count() == 0
        ev("aiToast('Hi')"); note.locator('.toast-dismiss').click(); assert note.count() == 0; undo.locator('.toast-dismiss').click()
    ev("aiToast('Scale',{plain:true})"); assert note.locator('button').count() == 0; p.evaluate("document.getElementById('aiToast').remove()")
    # over an open recipe, and inside a window with a staged Undo
    ev("openSavedMealRecipe(meals[0]);0"); p.wait_for_timeout(400); ev("showServingUndoToast('Needs Adjusting removed')"); fits(undo); shot('recipe'); undo.locator('.toast-dismiss').click()
    assert p.locator('#recipeViewer').is_visible(), 'the recipe stays open'
    ev("showServingUndoToast('Saved')"); p.wait_for_timeout(5300); assert undo.count() == 0, 'still goes away by itself'
    assert not errors, errors; print('PASS', name); c.close()

if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
        for name in ('index.html', 'meal-rotation-test.html'): run(b, name)
        b.close()
