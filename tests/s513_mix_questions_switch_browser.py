"""S513 (Elisabeth 2027-01-01): 'Ask about making spice mixes' turns off both questions on the Shopping List. In Settings > Groceries (once there is a mix) and where new mixes
are saved: on at first, saved with the mixes, X leaves it alone, one setting in both places, kept over a reload and in a backup. Made-up recipes only.
Run: python3 tests/s513_mix_questions_switch_browser.py [index.html|meal-rotation-test.html]  (360px shots in /tmp/s513)"""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import o19_mix_stock_browser as ms
fm, sb = ms.fm, ms.sb; OUT = Path('/tmp/s513'); OUT.mkdir(parents=True, exist_ok=True)
sb.fixture.HOOK += r'''window.s513={run:code=>eval(code)};'''
NAME = ms.NAME; MIX = 'Shrimp Taco Mix'; WORDS = 'Ask about making spice mixes'


def run(b, name):
    c, p, errors, prefix = sb.open_page(b, name); p.set_viewport_size({'width': 360, 'height': 780}); p.set_default_timeout(8000); wait = p.wait_for_timeout; test = 'test' in name
    ev = lambda code: p.evaluate('c=>s513.run(c)', code.replace('localStorage', 'testStorage') if test else code)
    shot = lambda s: p.screenshot(path=str(OUT / (name.split('.')[0] + '-' + s + '.png')))
    stored = lambda: ev('localStorage.getItem(SPICE_MIX_ASK_KEY)'); n = p.locator('.spice-mix-notice:not(.cook-notice)'); show = lambda: (ev('ms.groceries()'), wait(400))
    group = lambda: ev("(()=>{document.getElementById('s513set')?.remove();const g=groceriesSettingsGroup();g.open=true;g.id='s513set';decoratePreferenceSwitches(g);document.body.append(g)})()"); row = p.locator('#s513set .spice-mix-ask')
    group(); assert ev('meals.some(m=>m.spiceMix)') or not row.count()
    add = lambda nm, what: p.evaluate('o=>mixT.add(o)', {'name': nm, 'ingredients': ['1 lb ' + what, '1 tsp chili powder', '1 tsp ground cumin', '½ tsp garlic powder', '½ tsp salt'], 'instructions': fm.STEP('Toss the ' + what + ' with the chili powder, cumin, garlic powder and salt.')})
    add(NAME, 'shrimp'); d = p.locator('.spice-mix-dialog'); sw = d.locator('.spice-mix-ask input'); flip = lambda: d.locator('.spice-mix-ask').click()
    # ---- saving mixes: on at first; X changes nothing; the check saves it
    ev('openSpiceMixReview()'); wait(400); assert sw.is_checked() and WORDS in d.inner_text() and 'This can be turned off in Settings.' in d.inner_text(); shot('1-save-mixes')
    a = d.locator('.spice-mix-ask').bounding_box(); z = d.locator('.meal-unified-actions').bounding_box(); t = d.locator('.preference-switch-track').bounding_box(); print('switch', a, z, t); assert a['y'] + a['height'] <= z['y'] + 1 and a['x'] >= 0 and a['x'] + a['width'] <= 360 and round(t['width']) == 32 and round(t['height']) == 19
    flip(); assert not sw.is_checked(); d.get_by_role('button', name='Close Find spice mixes').click(); wait(300); assert stored() is None and ev('spiceMixAsks()')
    ev('openSpiceMixReview()'); wait(400); assert sw.is_checked(); d.locator('[aria-label="Select all"]').click(); assert sw.is_checked(); flip(); d.locator('.spice-mix-save').click(); wait(600); assert stored() == 'off' and ev('meals.some(m=>m.spiceMix)'), stored()
    # ---- nothing left to find: no switch in an empty window
    ev('openSpiceMixReview()'); wait(400); assert d.locator('.spice-mix-none').count() == 0 or not d.locator('.spice-mix-ask').is_visible(); p.keyboard.press('Escape'); wait(200); d.count() and d.get_by_role('button', name='Close Find spice mixes').click(); wait(300)
    # ---- off: neither question; the setting shows off and turns both back on at once
    ev('ms.rotate(%r)' % NAME); ev("ms.period('current')"); ev('ms.plan(%r)' % NAME); show(); assert not n.count() and ev("meals.filter(m=>m.spiceMix).every(m=>!spiceMixNotice(m))")
    group(); assert row.count() == 1 and 'turned off' not in row.inner_text() and not row.locator('input').is_checked(); row.scroll_into_view_if_needed(); row.click(); wait(300); assert stored() == 'on'; show(); assert n.count() == 1 and 'hasn’t been made yet' in n.inner_text()
    ev('spiceMixMade(ms.mix(),8)'); ev('ms.setLeft(1)'); show(); assert 'may be running low' in n.inner_text(); ev('setSpiceMixAsks(false)'); show(); assert not n.count() and ev("cookShare()")['mixes'][0]['state'] == 'low'
    # ---- the window follows the setting, and one recipe's own window has it too
    add('Garlic Cod', 'cod'); ev('openSpiceMixReview()'); wait(400); cards = d.locator('.spice-mix-card').count(); assert cards == 0 or not sw.is_checked(); d.get_by_role('button', name='Close Find spice mixes').click(); wait(300)
    # ---- kept over a reload, in a backup; the real Settings page, and its X
    assert ev("captureBackupStorage()[SPICE_MIX_ASK_KEY]") == 'off'
    p.reload(); wait(1500); assert stored() == 'off'
    p.locator('#settings').click(); wait(500); g = p.locator('#settingsPanel details', has=p.locator('.spice-mix-ask')).last
    g.evaluate('e=>{for(let d=e;d;d=d.parentElement)if(d.tagName==="DETAILS")d.open=true}'); real = p.locator('#settingsPanel .spice-mix-ask'); real.scroll_into_view_if_needed(); wait(300); shot('2-settings'); assert not real.locator('input').is_checked(); real.click(); wait(200); print('settings', stored(), real.locator('input').is_checked()); assert stored() == 'on'; shot('3-settings-on')
    # X in Settings puts it back; the check keeps it
    p.locator('#settingsPanel [aria-label="Cancel settings"]').click(); wait(400); assert stored() == 'off'
    p.locator('#settings').click(); wait(400); real.evaluate('e=>{for(let d=e;d;d=d.parentElement)if(d.tagName==="DETAILS")d.open=true}'); assert not real.locator('input').is_checked(); real.click(); p.locator('#settingsPanel [aria-label="Save settings"]').click(); wait(400); assert stored() == 'on'
    # ---- as a page of Tidy up recipes
    ev("ms.groceries()"); wait(300); ev("openSpiceMixReview(null,()=>{},{})"); wait(400); sw.count() and shot('4-tidy')
    assert not errors, errors; c.close(); print('PASS', name, 's513', flush=True)


if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch(args=['--no-sandbox'])
        for n in sys.argv[1:] or ['index.html', 'meal-rotation-test.html']: run(b, n)
        b.close()
