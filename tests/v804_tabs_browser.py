"""v804: every recipe tab (the main one too) has a close X; the mix Use icon is level with its line.
Run: python3 tests/v804_tabs_browser.py  (screenshots in /tmp/s804)"""
import os
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import o19_mix_stock_browser as o  # noqa: E402

fm, sb = o.fm, o.sb
OUT = Path('/tmp/s804')
OUT.mkdir(parents=True, exist_ok=True)
sb.fixture.HOOK += r'''window.tb={
 link:(a,b)=>{const x=meals.find(m=>m.name===a),y=meals.find(m=>m.name===b);x.linkedMealIds=[y.id];persist()},
 open:(a,b)=>{openRecipeViewer(meals.find(m=>m.name===a));openLinkedRecipeTab(meals.find(m=>m.name===b),recipeViewer.activeTab)},
 again:a=>openLinkedRecipeTab(meals.find(m=>m.name===a))
};'''
MAIN = 'Slow-Cooker Cuban Mojo Pork with Quick Pickled Red Onions'


def run(browser, name):
    c, p, errors, _ = sb.open_page(browser, name)
    p.set_viewport_size({'width': 360, 'height': 780})
    p.set_default_timeout(8000)
    ev = p.evaluate
    ev('o=>mixT.add(o)', {'name': MAIN, 'ingredients': ['1 lb pork', '1 tsp chili powder', '1 tsp ground cumin', '½ tsp garlic powder', '½ tsp salt'],
                          'instructions': fm.STEP('Rub the pork with the chili powder, cumin, garlic powder and salt.')})
    ev('o=>mixT.add(o)', {'name': 'Garlic Jasmine Rice', 'ingredients': ['1 cup rice'], 'instructions': fm.STEP('Cook the rice.')})
    ev('([a,b])=>tb.open(a,b)', [MAIN, 'Garlic Jasmine Rice']); p.wait_for_timeout(600)
    tabs = p.locator('#recipeViewer .recipe-tab')
    assert tabs.count() == 2 and p.locator('#recipeViewer .recipe-tab-close').count() == 2, (tabs.all_inner_texts(), p.locator('#recipeViewer .recipe-tab-close').count(), errors)
    p.screenshot(path=str(OUT / (name[:5] + '-tabs.png')))
    p.get_by_role('button', name='Close %s tab' % MAIN).click(); p.wait_for_timeout(500)
    body = p.locator('#recipeViewer').inner_text()
    assert '1 cup rice' in body and not p.locator('#recipeViewer .recipe-tab-strip').is_visible()
    ev('a=>tb.again(a)', MAIN); p.wait_for_timeout(500)
    assert tabs.count() == 2 and '1 lb pork' in p.locator('#recipeViewer').inner_text()
    p.get_by_role('button', name='Close Garlic Jasmine Rice tab').click(); p.wait_for_timeout(400)
    ev('mixT.close()')
    ev(f"mixT.saveRaw({MAIN!r},'Mojo Mix')")
    ev("mixT.open('Mojo Mix')"); p.wait_for_timeout(600)
    li = p.locator('#recipeViewer .spice-mix-use-list>li').first
    li.scroll_into_view_if_needed()
    gap = li.evaluate("e=>{const b=e.querySelector('button').getBoundingClientRect(),s=e.querySelector('span'),r=s.getClientRects()[0];return Math.abs(b.y+b.height/2-(r.y+r.height/2))}")
    p.screenshot(path=str(OUT / (name[:5] + '-use.png')))
    assert gap < 5, gap
    assert not errors, errors
    c.close()
    print('PASS', name, 'v804 tabs and use icon', flush=True)


if __name__ == '__main__':
    with sync_playwright() as pw:
        exe = '/usr/bin/chromium' if os.path.exists('/usr/bin/chromium') else None
        br = pw.chromium.launch(executable_path=exe, args=['--no-sandbox'])
        for n in ['index.html', 'meal-rotation-test.html']:
            run(br, n)
        br.close()
