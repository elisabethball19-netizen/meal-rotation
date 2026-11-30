"""v479: 'Would my family like it?' goes straight to the send (autoSend) path."""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402
sb.fixture.HOOK += r'''window.afT={menu:()=>openAiRecipeMenu(meals[0]),pending:()=>JSON.stringify(aiPending()),prompt:()=>{let t='';try{t=aiPrompt('like',{recipe:meals[0]})}catch(e){t=String(e)}return t},rerender:()=>renderList({readOnly:true}),viewer:()=>!!recipeViewer};'''

def run(browser, name):
    c, p, errors, prefix = sb.open_page(browser, name)
    p.evaluate('afT.menu()'); p.wait_for_timeout(300)
    p.get_by_role('button', name='Would my family like it?').click(); p.wait_for_timeout(600)
    pend = p.evaluate('afT.pending()')
    assert '"job":"like"' in pend, ('request sent straight away', pend)
    card = p.locator('.ai-paste-card')
    assert card.get_by_role('button', name='Paste the new recipe').count() == 1 and card.get_by_role('button', name='Back to my recipe').count() == 1, card.inner_text()
    assert card.locator('textarea').count() == 0, 'paste box hidden until chosen'
    card.get_by_role('button', name='Paste the new recipe').click(); p.wait_for_timeout(300)
    assert p.locator('.ai-paste-card textarea').count() == 1
    p.evaluate('afT.menu()'); p.wait_for_timeout(300)
    p.locator('.ai-recipe-menu').get_by_role('button', name='Would my family like it?').click(); p.wait_for_timeout(600)
    p.locator('.ai-paste-card').get_by_role('button', name='Back to my recipe').click(); p.wait_for_timeout(900)
    assert p.evaluate('afT.pending()') == 'null', 'request cleared'
    assert p.evaluate('afT.viewer()'), 'back on the recipe'
    assert not errors, errors
    c.close(); print('PASS', name, 'v479 family-like direct', flush=True)

if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
        for n in ['index.html', 'meal-rotation-test.html']: run(b, n)
        b.close()
