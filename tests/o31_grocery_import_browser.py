"""O31 (v853): Import a list on Groceries (More options). Her AI reads a photo of her fridge list (the request is copied and the AI
opens), the answer or any copied list is pasted, checked on the Edit groceries list, then added to this week's shopping list.
Lines stay exactly as written; a line already on this week's list (not ticked yet) starts switched off with 'Already on your list'.
Both app files at 360px. Screenshots in /tmp/o31. Run: python3 tests/o31_grocery_import_browser.py"""
import sys
from pathlib import Path
from urllib.parse import unquote
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402
OUT = Path('/tmp/o31'); OUT.mkdir(parents=True, exist_ok=True)
sb.fixture.HOOK += r'''window.o31={
 groc:()=>{showTop=true;groceryTabActive=true;aiTabActive=false;allMealsActive=false;editId=null;render()},
 items:()=>manualGroceryItems().map(i=>[i.text,i.checked]),
 add:(t,c=false)=>saveManualGroceryItems([...manualGroceryItems(),{id:newGroceryId('manual'),text:t,checked:c}]),
 lines:t=>groceryImportLines(t),
 onGroc:()=>groceryTabActive,
 pending:(ago=0)=>localStorage.setItem(GROCERY_IMPORT_PENDING_KEY,JSON.stringify({at:Date.now()-ago})),
 setAi:k=>{localStorage.setItem(AI_TARGET_KEY,k);return aiTargetKey()},
 master:()=>[...getMasterGroceryItems()].map(([k,i])=>[i.line,groceryItemChecked(k,i)])
};'''

PASTE = '- riced cauli\n2. almond milk\n• hand sam\n**Canada Bacon**\nPepcid\n\nPepcid\n1 lb chicken\nmilk\nAn extremely long shorthand item name that wraps over two lines on a phone'


def rows(d):
    r = d.locator('.recipe-bulk-choice')
    return [(r.nth(i).locator('.add-to-groceries-text').inner_text(), r.nth(i).locator('input').is_checked()) for i in range(r.count())]


URLS = []


def open_import(p):
    """v867: + pop-up > photo icon goes straight to the AI (a new page opens); coming back to the app opens the paste box."""
    p.locator('.grocery-add-manual').click(); p.wait_for_timeout(400)  # v864: in the + pop-up
    p.evaluate("window.__opened=[];window.open=u=>{__opened.push(u);return {}}")  # stand-in for the AI app opening
    p.locator('.grocery-import-open').click(); p.wait_for_function('__opened.some(Boolean)', timeout=3500)
    URLS.append(unquote(p.evaluate('__opened.filter(Boolean).at(-1)||""')))
    assert p.locator('[role=dialog][aria-label="Add grocery item"]').count() == 0, 'the + pop-up closes'
    assert p.locator('.grocery-import-dialog').count() == 0, 'no window in between'
    p.evaluate("document.dispatchEvent(new Event('visibilitychange'))"); p.wait_for_timeout(600)  # back in the app
    return p.locator('.grocery-import-dialog')


def run(browser, name):
    tag = name.split('.')[0]
    c, p, errors, prefix = sb.open_page(browser, name)
    ev = p.evaluate
    # line reading: bullets, numbers and bold go; duplicates, blank lines and a 'Here is the list:' line are dropped; words kept as written
    assert ev('o31.lines("Here is the list:\\n- riced cauli\\n2) Canada Bacon\\n12. hand sam\\n\\nriced cauli\\n2 cartons oat milk")') == ['riced cauli', 'Canada Bacon', 'hand sam', '2 cartons oat milk']
    assert ev('o31.lines("milk, eggs ,bread")') == ['milk', 'eggs', 'bread'], 'one comma line splits'
    assert ev('o31.lines("   \\n ")') == []
    ev('o31.add("Hand Sam")'); ev('o31.add("milk", true)')  # 'milk' is ticked (bought): not 'already on the list'
    ev('o31.groc()'); p.wait_for_timeout(800)
    master = ev('o31.master()')
    assert any('chicken' in line and not done for line, done in master), master
    before = ev('o31.items()')
    title = p.locator('.grocery-title-actions > button:not([hidden])').evaluate_all('xs=>xs.map(x=>x.getAttribute("aria-label"))')
    assert title == ['More grocery options'], title  # v1042: the + floats at the bottom right: tips and Import a list left the title row
    # S387: Show tips is the first row in Help, muted until a Groceries tip is closed
    p.locator('#help').click(); p.wait_for_timeout(300)
    assert p.locator('.help-tips-row:not(.help-video-row)').is_disabled(); p.locator('[aria-label=Close]').last.click(); p.wait_for_timeout(400)
    tipx = p.locator('#list').get_by_role('button', name='Hide this tip').first
    assert tipx.count() == 1, 'the Groceries tip is shown'
    if tipx.count():
        tipx.click(); p.wait_for_timeout(400)
        p.locator('#help').click(); p.wait_for_timeout(300)
        p.screenshot(path=str(OUT / (tag + '-menu-tips.png'))); p.locator('.help-tips-row:not(.help-video-row)').click(); p.wait_for_timeout(500)
        assert p.locator('#list').get_by_role('button', name='Hide this tip').count() >= 1, 'tip back'
    # v864: the + pop-up holds Import a list (not when editing an item)
    p.locator('.grocery-add-manual').click(); p.wait_for_timeout(400)
    p.screenshot(path=str(OUT / (tag + '-add-popup.png')))
    assert p.locator('.grocery-import-open').count() == 1; p.keyboard.press('Escape'); p.wait_for_timeout(300)
    sizes = p.locator('.grocery-title-actions > button:not([hidden]) svg').evaluate_all('xs=>xs.map(x=>[Math.round(x.getBoundingClientRect().width),Math.round(x.getBoundingClientRect().top)])')
    assert len(set(map(tuple, sizes))) == 1, ('same glyph size, one line', sizes)
    assert ev('document.documentElement.scrollWidth') <= 360
    p.screenshot(path=str(OUT / (tag + '-header.png')))
    d = open_import(p)
    assert d.count() == 1
    assert d.locator('textarea').get_attribute('placeholder') == 'Paste or type the list here, one item per line'
    assert d.locator('.grocery-import-ask').count() == 0 and d.locator('button', has_text='Ask').count() == 0, 'v867: no top button'
    url = URLS[-1]
    assert url.startswith('https://claude.ai/new?q=Read the grocery list in the photo'), url
    assert 'exactly as it is written' in url and 'crossed out' in url and 'shorthand' in url, url
    p.screenshot(path=str(OUT / (tag + '-paste-empty.png')))
    # empty paste: a message, nothing opens
    d.get_by_role('button', name='Review list').click(); p.wait_for_timeout(300)
    assert d.locator('.grocery-import-status').inner_text() == 'Paste a list first.'
    assert p.locator('.add-to-groceries-dialog').count() == 0
    d.locator('textarea').fill(PASTE)
    p.screenshot(path=str(OUT / (tag + '-paste-filled.png')))
    d.get_by_role('button', name='Review list').click(); p.wait_for_timeout(500)
    r = p.locator('.add-to-groceries-dialog')
    assert r.locator('strong').first.inner_text() == 'Edit groceries'
    got = rows(r)
    want = [('riced cauli', True), ('almond milk', True), ('hand sam\nAlready on your list', False), ('Canada Bacon', True), ('Pepcid', True),
            ('1 lb chicken\nAlready on your list', False), ('milk', True),
            ('An extremely long shorthand item name that wraps over two lines on a phone', True)]
    assert got == want, got
    assert ev('document.documentElement.scrollWidth') <= 360, 'no sideways scroll'
    box = r.locator('.recipe-bulk-choice').last.bounding_box(); assert box['x'] + box['width'] <= 360
    p.screenshot(path=str(OUT / (tag + '-review.png')))
    # X on the review returns to the paste box with the text kept
    r.get_by_role('button', name='Cancel').click(); p.wait_for_timeout(300)
    assert p.locator('.add-to-groceries-dialog').count() == 0 and d.count() == 1 and d.locator('textarea').input_value() == PASTE
    # Back closes the review, then the paste box; nothing is added
    d.get_by_role('button', name='Review list').click(); p.wait_for_timeout(400)
    p.go_back(); p.wait_for_timeout(400)
    assert p.locator('.add-to-groceries-dialog').count() == 0 and d.count() == 1, 'Back closes the review only'
    p.go_back(); p.wait_for_timeout(400)
    assert d.count() == 0 and ev('o31.items()') == before, 'Back closes the paste box, nothing added'
    assert ev('o31.onGroc()') is True, 'still on Groceries'
    # add: switch one off, rename one, add one typed item
    d = open_import(p); d.locator('textarea').fill(PASTE); d.get_by_role('button', name='Review list').click(); p.wait_for_timeout(400)
    r = p.locator('.add-to-groceries-dialog')
    r.get_by_label('Change Pepcid').click(); p.wait_for_timeout(400)
    edit = p.locator('[role=dialog]').last; edit.locator('input[type=text],textarea').first.fill('Pepcid AC')
    edit.get_by_role('button', name='Save').first.click(); p.wait_for_timeout(300)
    r.locator('.recipe-bulk-choice', has_text='almond milk').locator('input').uncheck(force=True)
    r.get_by_label('Add an ingredient').fill('eggs')
    r.get_by_role('button', name='Add to shopping list').click(); p.wait_for_timeout(600)
    assert p.locator('.add-to-groceries-dialog').count() == 0 and d.count() == 0, 'both windows close'
    added = ev('o31.items()')[len(before):]
    assert added == [['riced cauli', False], ['Canada Bacon', False], ['Pepcid AC', False], ['milk', False],
                     ['An extremely long shorthand item name that wraps over two lines on a phone', False], ['eggs', False]], added
    list_text = p.locator('#list').inner_text()
    assert 'Canada Bacon' in list_text and 'riced cauli' in list_text, 'shown on the list'
    t = p.locator('#aiToast'); assert "6 items were added to this week's shopping list." in t.inner_text(), t.inner_text()
    p.screenshot(path=str(OUT / (tag + '-added.png')))
    t.get_by_role('button', name='Undo').click(); p.wait_for_timeout(400)
    assert ev('o31.items()') == before, 'Undo removes them'
    assert 'Canada Bacon' not in p.locator('#list').inner_text()
    # nothing switched on: the check does nothing
    d = open_import(p); d.locator('textarea').fill('Hand Sam'); d.get_by_role('button', name='Review list').click(); p.wait_for_timeout(400)
    r = p.locator('.add-to-groceries-dialog'); assert rows(r) == [('Hand Sam\nAlready on your list', False)]
    assert r.get_by_role('button', name='Add to shopping list').is_disabled()
    r.get_by_role('button', name='Cancel').click(); d.get_by_role('button', name='Cancel').click(); p.wait_for_timeout(300)
    assert ev('o31.items()') == before
    # another AI chosen in Ask AI settings names that AI
    if ev("o31.setAi('chatgpt')") == 'chatgpt':  # the test page keeps its storage to itself, so it cannot change the AI
        p.locator('.grocery-add-manual').click(); p.wait_for_timeout(400)
        assert 'have ChatGPT read' in p.locator('[data-page-tip="grocery-import-tip"]').inner_text(); p.locator('[role=dialog][aria-label="Add grocery item"]').get_by_role('button', name='Cancel').click(); p.wait_for_timeout(300)
        d = open_import(p); assert URLS[-1].startswith('https://chatgpt.com'), URLS[-1]
        assert "Request copied. Paste it into ChatGPT." in p.locator('#aiToast').inner_text()
        d.get_by_role('button', name='Cancel').click()
    # v867: the wait survives closing the app: reopened, it goes to Groceries and opens the paste box once
    ev('o31.pending()'); p.reload(); p.wait_for_timeout(2500)
    assert p.locator('.grocery-import-dialog').count() == 1 and ev('o31.onGroc()'), 'reopened after a restart'
    p.locator('.grocery-import-dialog').get_by_role('button', name='Cancel').click(); p.wait_for_timeout(300)
    p.reload(); p.wait_for_timeout(2500); assert p.locator('.grocery-import-dialog').count() == 0, 'only once'
    ev('o31.pending(4*36e5)'); p.reload(); p.wait_for_timeout(2500); assert p.locator('.grocery-import-dialog').count() == 0, 'an old wait is ignored'
    # S456: the box has shown (the app flashed before her AI opened), then the phone closes the app: the box comes back, also with what was pasted
    ev('o31.groc()'); p.wait_for_timeout(300)
    d = open_import(p); assert d.count() == 1
    p.reload(); p.wait_for_timeout(2500); d = p.locator('.grocery-import-dialog')
    assert d.count() == 1 and ev('o31.onGroc()'), 'the box is back after the phone closed the app'
    d.locator('textarea').fill('ube\noat milk'); d.get_by_role('button', name='Review list').click(); p.wait_for_timeout(400)
    p.reload(); p.wait_for_timeout(2500)
    assert d.count() == 1 and d.locator('textarea').input_value() == 'ube\noat milk', 'pasted text kept'
    p.screenshot(path=str(OUT / (tag + '-box-back.png')))
    d.get_by_role('button', name='Review list').click(); p.wait_for_timeout(400)
    p.locator('.add-to-groceries-dialog').get_by_role('button', name='Add to shopping list').click(); p.wait_for_timeout(600)
    assert d.count() == 0 and [i[0] for i in ev('o31.items()')[-2:]] == ['ube', 'oat milk'], ev('o31.items()')
    p.reload(); p.wait_for_timeout(2500); assert d.count() == 0, 'added: not asked again'
    for how in ['back', 'outside']:
        ev('o31.groc()'); p.wait_for_timeout(300); d = open_import(p); assert d.count() == 1
        p.go_back() if how == 'back' else p.mouse.click(5, 5); p.wait_for_timeout(400); assert d.count() == 0, how
        p.reload(); p.wait_for_timeout(2500); assert d.count() == 0, how + ' ends the wait'
    # S456: several lines pasted in Add grocery item open in Import a list; one line is pasted as usual
    ev('o31.groc()'); p.wait_for_timeout(300); p.locator('.grocery-add-manual').click(); p.wait_for_timeout(400)
    paste = '(e,t)=>{const c=new DataTransfer();c.setData("text/plain",t);return e.dispatchEvent(new ClipboardEvent("paste",{clipboardData:c,bubbles:true,cancelable:true}))}'
    f = p.locator('.manual-grocery-field')
    assert f.evaluate(paste, 'eggs\n') is True and d.count() == 0, 'one line: as usual'
    f.evaluate(paste, 'eggs\nrice'); p.wait_for_timeout(600)
    assert p.locator('[role=dialog][aria-label="Add grocery item"]').count() == 0 and d.count() == 1 and d.locator('textarea').input_value() == 'eggs\nrice'
    p.go_back(); p.wait_for_timeout(400); assert d.count() == 0 and ev('o31.onGroc()'), 'Back closes only the box'
    # v867: the closable tip in the + pop-up, back with Show tips
    ev('o31.groc()'); p.wait_for_timeout(500)
    p.locator('.grocery-add-manual').click(); p.wait_for_timeout(400)
    tip = p.locator('[role=dialog][aria-label="Add grocery item"] [data-page-tip="grocery-import-tip"]')
    assert tip.count() == 1 and 'Select the photo icon to have' in tip.inner_text() and 'read and import your grocery list.' in tip.inner_text(), tip.all_inner_texts()
    tip.get_by_role('button', name='Hide this tip').click(); p.wait_for_timeout(300); assert tip.count() == 0
    p.locator('[role=dialog][aria-label="Add grocery item"]').get_by_role('button', name='Cancel').click(); p.wait_for_timeout(300)
    p.locator('.grocery-add-manual').click(); p.wait_for_timeout(400)
    assert tip.count() == 0, 'stays closed'; p.locator('[role=dialog][aria-label="Add grocery item"]').get_by_role('button', name='Cancel').click(); p.wait_for_timeout(300)
    p.locator('#help').click(); p.wait_for_timeout(300); p.locator('.help-tips-row:not(.help-video-row)').click(); p.wait_for_timeout(500)
    p.locator('.grocery-add-manual').click(); p.wait_for_timeout(400)
    assert tip.count() == 1, 'Show tips brings it back'; p.locator('[role=dialog][aria-label="Add grocery item"]').get_by_role('button', name='Cancel').click()
    assert not errors, errors
    c.close()
    print(name, 'PASS')


with sync_playwright() as pw:
    b = pw.chromium.launch()
    for n in sys.argv[1:] or ['index.html', 'meal-rotation-test.html']:
        run(b, n)
    b.close()
