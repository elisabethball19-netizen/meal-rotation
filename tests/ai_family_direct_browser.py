"""v479: 'Would my family like it?' goes straight to the send (autoSend) path."""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402
sb.fixture.HOOK += r'''window.afT={menu:()=>openAiRecipeMenu(meals[0]),pending:()=>JSON.stringify(aiPending())};'''

def run(browser, name):
    c, p, errors, prefix = sb.open_page(browser, name)
    p.evaluate('afT.menu()'); p.wait_for_timeout(300)
    p.get_by_role('button', name='Would my family like it?').click(); p.wait_for_timeout(600)
    pend = p.evaluate('afT.pending()')
    assert '"job":"like"' in pend, ('request sent straight away', pend)
    assert not errors, errors
    c.close(); print('PASS', name, 'v479 family-like direct', flush=True)

if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
        for n in ['index.html', 'meal-rotation-test.html']: run(b, n)
        b.close()
