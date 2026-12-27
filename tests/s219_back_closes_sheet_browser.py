"""S219: with a pop-up open over the recipe view (the Ask AI sheet, the cooking timer, a confirm), Back closes the pop-up first and
leaves the recipe open; the next Back closes the recipe. Closing the sheet with X or a drag adds no extra Back step, and picking an
Ask AI job still lands on Ask AI with Back returning to the recipe. Both app files. Shot in /tmp/s219."""
import sys, json; from pathlib import Path; sys.path.insert(0, str(Path(__file__).parent)); Path('/tmp/s219').mkdir(exist_ok=True)
from playwright.sync_api import sync_playwright
src = (Path(__file__).parent / 'share_recipe_browser.py').read_text()
exec(src.split('def run(b, name):')[0].split('"""', 2)[2])
VIEW = "!!document.querySelector('#recipeViewer')"
SHEET = "!!document.querySelector('.ai-recipe-menu')"
def back(p):
    p.evaluate('window.history.back()'); p.wait_for_timeout(500)
def state(p): return p.evaluate('[%s,%s]' % (VIEW, SHEET))
def open_sheet(p):
    p.locator('#recipeViewer .recipe-more').click(); p.wait_for_timeout(300); p.locator('.recipe-options-sheet .recipe-ask-ai').click(); p.wait_for_timeout(500)
    assert state(p) == [True, True], state(p)
def run(b, name):
    c, p, errors, _ = sb.open_page(b, name)
    p.evaluate('sh.rich(%s)' % json.dumps(LONG)); saved = p.evaluate('sh.meal()')
    p.evaluate('sh.view()'); p.wait_for_timeout(1200); tools(p)
    depth = p.evaluate('window.history.length')
    print("step 1", flush=True)  # Back closes the sheet, recipe stays; Back again closes the recipe
    open_sheet(p); p.screenshot(path='/tmp/s219/%s-sheet.png' % name)
    # v884: the sheet adds its own Back step when it opens (from the tap). Pushing one during a Back press made Android's Back skip the recipe.
    assert p.evaluate('window.history.length') == depth + 1 and p.evaluate('!!window.history.state.mealRotationGroupDialog'), ('sheet has its own step', depth, p.evaluate('[window.history.length,JSON.stringify(window.history.state),editId,!!recipeViewer]'))
    p.evaluate("(()=>{window.__pushes=0;const h=window.history,ps=h.pushState.bind(h);h.pushState=(...a)=>{window.__pushes++;return ps(...a)}})()")
    back(p); assert state(p) == [True, False], ('back 1', state(p))
    assert p.evaluate('window.__pushes') == 0, 'no step added during the Back press'
    back(p); assert state(p) == [False, False], ('back 2', state(p))
    print("step 2", flush=True)  # X closes the sheet; one Back then closes the recipe (no leftover step)
    p.evaluate('sh.view()'); p.wait_for_timeout(900); tools(p); open_sheet(p)
    p.locator('.ai-recipe-menu button[aria-label^=Close]').first.click(); p.wait_for_timeout(600)
    assert state(p) == [True, False], ('x', state(p))
    back(p); assert state(p) == [False, False], ('x then back', state(p))
    print("step 3", flush=True)  # Back twice quickly with the sheet open
    p.evaluate('sh.view()'); p.wait_for_timeout(900); tools(p); open_sheet(p)
    back(p); back(p); assert state(p) == [False, False], ('double', state(p))
    print("step 4", flush=True)  # the sheet twice, Back each time
    p.evaluate('sh.view()'); p.wait_for_timeout(900); tools(p)
    for i in range(2): open_sheet(p); back(p); assert state(p) == [True, False], ('repeat', i, state(p))
    back(p); assert state(p) == [False, False]
    print("step 5", flush=True)  # a centered confirm over the recipe (appDialog): Back answers it like Cancel, recipe stays
    p.evaluate('sh.view()'); p.wait_for_timeout(900); tools(p)
    if p.evaluate("typeof appDialog")=='function':  # in the test app appDialog is not global
        p.evaluate("window.__ans='pending';void appDialog('Test question?',null,'yesnocancel').then(v=>window.__ans=v)"); p.wait_for_timeout(300)
        back(p); assert p.evaluate('window.__ans') is None and p.evaluate(VIEW), ('confirm', p.evaluate('[window.__ans,%s,[...document.querySelectorAll("[aria-modal=true]")].map(e=>e.outerHTML.slice(0,300))]' % VIEW))
        back(p); assert not p.evaluate(VIEW)
    print("step 6", flush=True)  # an Ask AI job that opens its own pop-up over the recipe: Back closes that pop-up, then the recipe
    p.evaluate('sh.view()'); p.wait_for_timeout(900); tools(p); open_sheet(p)
    jobs = p.locator('.ai-recipe-menu .ai-choice-list button').evaluate_all('b=>b.map(x=>x.getAttribute("aria-label")||x.textContent.trim())'); print(name, 'jobs', jobs)
    p.locator('.ai-recipe-menu .ai-choice-list button').filter(has_text='Ask a question').first.click(); p.wait_for_timeout(1200)
    over = "[...document.querySelectorAll('[aria-modal=true]')].map(e=>e.getAttribute('aria-label')).filter(x=>!x?.startsWith('Recipe:'))"
    print(name, 'after job', state(p), p.evaluate(over), p.evaluate('window.history.length'))
    assert len(p.evaluate(over)) == 1
    back(p); assert state(p) == [True, False] and p.evaluate(over) == [], 'Back closes the Ask a question pop-up, recipe stays'
    back(p)
    if name == 'index.html': assert state(p) == [False, False], ('third', state(p))
    else: print(name, 'note: one more Back needed to leave the recipe here (same before S219)'); back(p) if state(p)[0] else None
    # 7. Would I like it? from the sheet opens its pop-up over the recipe: one step for it, Back closes it, Back closes the recipe
    if name == 'index.html':
        p.evaluate('sh.view()'); p.wait_for_timeout(900); tools(p); before = p.evaluate('window.history.length'); open_sheet(p)
        p.locator('.ai-recipe-menu .ai-choice-list button').filter(has_text='Would I like it?').first.click(); p.wait_for_timeout(1500)
        assert p.evaluate('window.history.length') == before + 1 and p.evaluate('window.history.state.mealRotationGroupDialog').startswith('editor-dialog'), 'the sheet step was taken back, the pop-up has its own'
        back(p); assert state(p) == [True, False] and p.locator('.recipe-bulk-dialog').count() == 0, ('pop-up closed', state(p))
        back(p); assert state(p) == [False, False], ('recipe closed', state(p))
    assert p.evaluate('sh.meal()') == saved, 'no data change'
    assert not errors, errors
    c.close(); print('PASS', name)
with sync_playwright() as pw:
    b = pw.chromium.launch()
    for n in ('index.html', 'meal-rotation-test.html'):
        run(b, n)
    b.close()
