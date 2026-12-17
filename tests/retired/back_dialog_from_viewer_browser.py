"""v476: Back closes ONLY a dialog opened over the editor when the editor was opened from the recipe view
(Meal Groups picker and Serve with). Run: python3 tests/back_dialog_from_viewer_browser.py"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402
import how_was_it_browser  # noqa: E402,F401
import tidy_recipes_browser as tt  # noqa: E402,F401  (adds tidyT hooks)

sb.fixture.HOOK += r'''window.bkT={viewer:n=>{const m=meals.find(x=>x.name===n);openSavedMealRecipe(m,null,captureMealEditorOrigin())},editing:()=>editId!==null,viewing:()=>!!document.getElementById('recipeViewer'),dialogs:()=>[...document.querySelectorAll('[role=dialog]')].filter(e=>e.getClientRects().length).map(e=>e.getAttribute('aria-label')),inert:()=>[...document.body.children].filter(x=>x.inert&&!x.classList.contains('recipe-bulk-dialog')&&!x.matches('[role=dialog]')).length,stack:()=>groupDialogStack.length};'''


def to_editor(p):
    p.evaluate('tidyT.add({name:"Back Test Recipe",ingredients:["1 cup rice"],instructions:[{type:"step",text:"Cook."}]})')
    p.evaluate('tidyT.groups()'); p.wait_for_timeout(300)
    p.evaluate('bkT.viewer("Back Test Recipe")'); p.wait_for_timeout(500)
    assert p.evaluate('bkT.viewing()')
    p.get_by_label('Edit Recipe', exact=True).first.click(); p.wait_for_timeout(1000)
    assert p.evaluate('bkT.editing()')


def run(browser, name):
    c, p, errors, prefix = sb.open_page(browser, name)
    to_editor(p)
    base = p.evaluate('bkT.dialogs()')
    for label, opener in [('Select Meal Group', lambda: p.locator('.meal-group-picker-button').first.click()),
                          ('Serve with', lambda: p.get_by_role('button', name='Add side').first.click())]:
        opener(); p.wait_for_timeout(500)
        opened = [d for d in p.evaluate('bkT.dialogs()') if d not in base]
        assert opened, (label, 'dialog did not open', p.evaluate('bkT.dialogs()'))
        p.go_back(); p.wait_for_timeout(800)
        assert [d for d in p.evaluate('bkT.dialogs()') if d not in base] == [], (label, 'still open after Back', p.evaluate('bkT.dialogs()'))
        assert p.evaluate('bkT.editing()'), (label, 'editor stays open (Back only closed the dialog)')
        assert p.evaluate('bkT.inert()') == 0, (label, 'nothing left blocked')
        assert p.evaluate('bkT.stack()') == 0
    # A second Back (no dialog) still leaves the editor as before
    assert not errors, errors
    c.close()
    print('PASS', name, 'v476 Back closes only the dialog', flush=True)


if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
        for n in ['index.html', 'meal-rotation-test.html']:
            run(b, n)
        b.close()
