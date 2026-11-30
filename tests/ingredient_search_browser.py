"""v479: meal search 'Search ingredients too' switch, default off."""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402
sb.fixture.HOOK += r'''window.isT={add:()=>{const m=meals[0];m.name='Zzyx Bowl';m.ingredients=['2 cups saffron rice','1 tsp salt'];if(meals[1]){meals[1].name='Saffron Soup'}return m.id},open:()=>openMealSearch()};'''

def run(browser, name):
    c, p, errors, prefix = sb.open_page(browser, name)
    p.evaluate('isT.add()'); p.evaluate('isT.open()'); p.wait_for_timeout(300)
    sw = p.locator('[role=dialog][aria-label="Search meals"] input[role=switch]')
    assert sw.count() == 1 and not sw.is_checked(), 'default off'
    box = p.locator('[aria-label="Search meal names"]'); box.fill('saffron'); p.wait_for_timeout(300)
    assert 'Zzyx' not in p.locator('[role=dialog][aria-label="Search meals"]').inner_text(), 'off: name-only'
    p.locator('[role=dialog][aria-label="Search meals"] input[role=switch]').check(force=True); p.wait_for_timeout(300)
    assert 'Zzyx' in p.locator('[role=dialog][aria-label="Search meals"]').inner_text(), 'on: ingredient match'
    txt = p.locator('[role=dialog][aria-label="Search meals"]').inner_text()
    assert txt.index('Saffron Soup') < txt.index('Zzyx'), 'name matches first'
    assert 'Ingredient: 2 cups saffron rice' in txt, 'matching ingredient line shown'
    assert not errors, errors
    c.close(); print('PASS', name, 'v479 ingredient search switch', flush=True)

if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
        for n in ['index.html', 'meal-rotation-test.html']: run(b, n)
        b.close()
