"""S391 (v1135): the photo icon in Add grocery item asks Open camera / Choose photo, then shares the photo and the request with
her AI. Sharing is a stand-in here (the real share list is the phone's). Both app files at 360px. Screenshots in /tmp/s391.
Run: python3 tests/v1135_grocery_photo_browser.py"""
import base64
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402
OUT = Path('/tmp/s391'); OUT.mkdir(parents=True, exist_ok=True)
sb.fixture.HOOK += r'''window.s391={
 groc:()=>{showTop=true;groceryTabActive=true;aiTabActive=false;allMealsActive=false;editId=null;render()},
 pending:()=>!!groceryImportPending()
};'''
PNG = base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==')
PHOTO = {'name': 'fridge.png', 'mimeType': 'image/png', 'buffer': PNG}
STUB = '''()=>{window.__shared=[];window.__opened=[];window.__mode='ok';window.open=u=>{__opened.push(u);return {}};
 navigator.canShare=d=>!!d.files?.length;
 navigator.share=d=>{__shared.push([d.files[0].name,d.text]);const m=__mode;if(m==='tap')__mode='ok';
  return m==='wait'?new Promise((ok,no)=>{window.__ok=ok;window.__no=()=>no(new DOMException('x','AbortError'))}):m==='ok'?Promise.resolve():Promise.reject(new DOMException('x',{abort:'AbortError',tap:'NotAllowedError',bad:'DataError'}[m]))}}'''


def run(b, name):
    tag = name.split('.')[0]
    c, p, errors, _ = sb.open_page(b, name)
    ev = p.evaluate
    add = p.locator('[role=dialog][aria-label="Add grocery item"]')
    menu = p.locator('.photo-source-dialog')
    paste = p.locator('.grocery-import-dialog')
    ready = p.locator('.photo-ready-dialog')
    back = lambda: (ev("document.dispatchEvent(new Event('visibilitychange'))"), p.wait_for_timeout(600))

    def open_menu():
        p.locator('.grocery-add-manual').click(); p.wait_for_timeout(300)
        p.locator('.grocery-import-open').click(); p.wait_for_timeout(400)

    def choose(label):
        with p.expect_file_chooser() as fc:
            menu.get_by_role('button', name=label).click()
        camera = fc.value.element.get_attribute('capture')
        fc.value.set_files(PHOTO); p.wait_for_timeout(500)
        return camera

    ev(STUB); ev('s391.groc()'); p.wait_for_timeout(600)
    # the menu comes first; nothing is opened or shared yet; X and Back return to the + pop-up with what was typed
    p.locator('.grocery-add-manual').click(); p.wait_for_timeout(300)
    add.locator('.manual-grocery-field').fill('oat milk')
    p.locator('.grocery-import-open').click(); p.wait_for_timeout(400)
    assert menu.get_by_role('button').all_inner_texts()[-2:] == ['Open camera', 'Choose photo']
    p.screenshot(path=str(OUT / (tag + '-menu.png')))
    assert ev('[__opened.length,__shared.length]') == [0, 0]
    menu.get_by_role('button').first.click(); p.wait_for_timeout(400)
    assert menu.count() == 0 and add.locator('.manual-grocery-field').input_value() == 'oat milk'
    p.locator('.grocery-import-open').click(); p.wait_for_timeout(400)
    p.go_back(); p.wait_for_timeout(500)
    assert menu.count() == 0 and add.count() == 1, 'Back closes only the menu'
    p.go_back(); p.wait_for_timeout(500); assert add.count() == 0 and p.locator('.grocery-add-manual').count() == 1
    # choosing a photo: shared with the request; back in the app the paste box opens, once
    open_menu(); assert choose('Choose photo') is None
    shared = ev('__shared'); assert len(shared) == 1 and shared[0][0] == 'fridge.png' and shared[0][1].startswith('Read the grocery list in the photo'), shared
    assert add.count() == 0 and ev('__opened') == [] and ev('s391.pending()')
    toast = p.locator('#aiToast').inner_text(); assert 'to send the photo.' in toast, toast
    p.screenshot(path=str(OUT / (tag + '-sent.png')))
    back(); assert paste.count() == 1 and not ev('s391.pending()')
    p.go_back(); p.wait_for_timeout(400); assert paste.count() == 0
    back(); assert paste.count() == 0
    # the camera; while the share list is open, coming back from the camera does not open the paste box; closing the list sends nothing
    ev("__mode='wait'"); open_menu(); assert choose('Open camera') == 'environment'
    back(); assert paste.count() == 0
    ev('__no()'); p.wait_for_timeout(300); assert not ev('s391.pending()') and p.locator('#aiToast').count() == 0
    back(); assert paste.count() == 0
    # the phone wants a fresh tap: one more button, then it goes
    ev("__mode='tap'"); open_menu(); choose('Open camera'); assert ready.count() == 1
    p.screenshot(path=str(OUT / (tag + '-ready.png')))
    n = ev('__shared.length'); ready.get_by_role('button', name='Send to').click(); p.wait_for_timeout(500)
    assert ready.count() == 0 and ev('__shared.length') == n + 1
    back(); assert paste.count() == 1; paste.get_by_role('button', name='Cancel').click(); p.wait_for_timeout(300)
    # any other failure says so and leaves nothing waiting
    ev("__mode='bad'"); open_menu(); choose('Choose photo')
    assert p.get_by_text('Could not send the photo.').count() == 1 and not ev('s391.pending()')
    assert not errors, errors
    c.close()
    print(name, 'PASS')


with sync_playwright() as pw:
    b = pw.chromium.launch()
    for n in ['index.html', 'meal-rotation-test.html']:
        run(b, n)
    b.close()
