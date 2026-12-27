"""v925: the Steps tip's restore icon sits in the recipe top bar between Reset and Settings (not on the Steps heading),
shows only while the tip is hidden, brings the tip back into sight, and seven icons fit at 320/360/412px.
Run: python3 tests/v925_steps_tip_in_bar_browser.py  (screenshots in /tmp/s925)"""
import os
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import find_spice_mixes_browser as fm  # noqa: E402

sb = fm.sb
OUT = Path('/tmp/s925')
OUT.mkdir(parents=True, exist_ok=True)
sb.fixture.HOOK += r'''window.st={
 open:n=>openRecipeViewer(meals.find(m=>m.name===n)),
 tab:n=>openLinkedRecipeTab(meals.find(m=>m.name===n),recipeViewer.activeTab),
 close:()=>closeRecipeViewer()
};'''
NAME = 'Slow-Cooker Cuban Mojo Pork with Quick Pickled Red Onions'
GEO = '''()=>{const b=document.querySelector('#recipeViewer .recipe-viewer-bar'),r=b.getBoundingClientRect();
 return {bar:[r.left,r.right],icons:[...b.querySelectorAll(':scope>.recipe-toolbar-icon')].filter(x=>x.getClientRects().length).map(x=>{const q=x.getBoundingClientRect(),g=x.querySelector('svg').getBoundingClientRect();return {c:x.className.split(' ')[1]||'close',l:q.left,r:q.right,y:q.top,w:q.width,h:q.height,g:g.width,color:getComputedStyle(x).color}}).sort((a,b)=>a.l-b.l)}}'''
ORDER = ['close', 'recipe-view-mode', 'recipe-keep-awake', 'recipe-open-recipes', 'recipe-kitchen-notes', 'recipe-reset', 'recipe-tips', 'recipe-settings-toggle']


def run(browser, name):
    c, p, errors, _ = sb.open_page(browser, name)
    p.set_viewport_size({'width': 360, 'height': 780})
    p.set_default_timeout(8000)
    ev = p.evaluate
    shot = lambda s: p.screenshot(path=str(OUT / (name[:5] + '-' + s + '.png')))
    ev('o=>mixT.add(o)', {'name': NAME, 'ingredients': [f'{i} cups ingredient number {i} with a long name' for i in range(1, 25)],
                          'instructions': '\n'.join(f'{i}. Cook part {i} for 5 minutes over medium heat, stirring until fragrant.' for i in range(1, 12))})
    ev('o=>mixT.add(o)', {'name': 'No Steps Rice', 'ingredients': ['1 cup rice'], 'instructions': ''})
    ev('n=>st.open(n)', NAME); p.wait_for_timeout(500)
    icon, tip = p.locator('#recipeViewer .recipe-tips'), p.locator('#recipeViewer .recipe-instructions-pane .recipe-steps-tip')
    assert icon.count() == 1 and icon.is_hidden() and tip.count() == 1
    p.get_by_role('button', name='Show recipe tools').click(); p.wait_for_timeout(300)
    assert [i['c'] for i in ev(GEO)['icons']] == [x for x in ORDER if x != 'recipe-tips']
    tip.locator('.tip-x').click(); p.wait_for_timeout(300)
    assert tip.is_hidden() and icon.is_visible()
    assert p.locator('#recipeViewer .recipe-section-head .tip-restore').count() == 0, 'no icon left on the Steps heading'
    for w in (320, 360, 412):
        p.set_viewport_size({'width': w, 'height': 780}); p.wait_for_timeout(200)
        g = ev(GEO); ic = g['icons']
        assert [i['c'] for i in ic] == ORDER, ic
        assert len({(i['y'], i['h'], i['g'], ) for i in ic}) == 1, ic
        gaps = [round(b['l'] - a['r'], 1) for a, b in zip(ic, ic[1:])]
        print(name[:5], w, 'width', ic[0]['w'], 'gaps', gaps, 'bar', g['bar'], 'icons', ic[0]['l'], ic[-1]['r'])
        assert min(gaps) >= 0 and ic[0]['l'] >= 0 and ic[-1]['r'] <= w, 'icons overlap or leave the screen'
        assert ic[5]['color'] == ic[4]['color']
        shot(f'bar-{w}')
    p.set_viewport_size({'width': 360, 'height': 780})
    # Reopening keeps it; each view mode brings the tip back where she can see it
    for mode in ('full', 'split'):
        ev('st.close()'); p.wait_for_timeout(300); ev('n=>st.open(n)', NAME); p.wait_for_timeout(500)
        p.get_by_role('button', name='Show recipe tools').click(); p.wait_for_timeout(200)
        split = 'recipe-split' in p.locator('#recipeViewer').get_attribute('class')
        if split != (mode == 'split'):
            p.locator('#recipeViewer .recipe-view-mode').click(); p.wait_for_timeout(500)
        if mode == 'split':
            tip.locator('.tip-x').click(); p.wait_for_timeout(300)  # v993: split view has a tip of its own
        assert icon.is_visible() and tip.is_hidden()
        icon.click(); p.wait_for_timeout(1200)
        assert tip.is_visible() and icon.is_hidden()
        assert tip.evaluate("e=>{const r=e.getBoundingClientRect(),t=document.elementFromPoint(r.left+20,r.top+r.height/2);return e.contains(t)}"), mode + ': tip is in sight'
        shot('restored-' + mode)
        tip.locator('.tip-x').click(); p.wait_for_timeout(300)
        assert icon.is_visible()
    # A tab without steps has no tip, so no icon; going back brings it again
    ev('n=>st.tab(n)', 'No Steps Rice'); p.wait_for_timeout(500)
    assert icon.is_hidden()
    ev('n=>st.tab(n)', NAME); p.wait_for_timeout(500)
    assert not ev("document.querySelector('#recipeViewer .recipe-tips').hidden")
    # An open settings panel takes the first tap, like the other icons
    if p.get_by_role('button', name='Show recipe tools').is_visible():
        p.get_by_role('button', name='Show recipe tools').click()
    p.locator('#recipeViewer .recipe-settings-toggle').click(); icon.click(); p.wait_for_timeout(200)
    assert tip.is_hidden() and p.locator('#recipeViewerSettings').is_hidden()
    assert not errors, errors
    c.close()
    print('PASS', name, 'v925 Steps tip icon in the top bar', flush=True)


if __name__ == '__main__':
    with sync_playwright() as pw:
        exe = '/usr/bin/chromium' if os.path.exists('/usr/bin/chromium') else None
        br = pw.chromium.launch(executable_path=exe, args=['--no-sandbox'])
        for n in ['index.html', 'meal-rotation-test.html']:
            run(br, n)
        br.close()
