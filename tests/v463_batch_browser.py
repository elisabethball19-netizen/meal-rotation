"""v463: Save note + Adjust with AI in both dialogs, one-tap send, status radios muted for non-rotation groups, no double line.
Run: python3 tests/v463_batch_browser.py"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402
import how_was_it_browser as hw  # noqa: E402,F401  (registers the hwi hooks)
sb.fixture.HOOK += '''Object.assign(window.hwi,{statusMuted:i=>{editId=i;render();const g=document.getElementById('recipeStatus');return [g.hidden||g.style.display==='none',g.classList.contains('is-muted'),[...g.querySelectorAll('input[type=radio]')].map(r=>r.disabled)]}});'''


def run(browser, name):
    c, p, errors, prefix = sb.open_page(browser, name)
    g = p.evaluate('hwi.cats()')[0]
    p.evaluate('hwi.on()')
    p.evaluate('window.open=u=>{window.__opened=String(u);return null}')
    # Needs Adjusting dialog: Save note + Adjust with AI (Show Ask AI on)
    m = p.evaluate('o=>hwi.add(o)', {'name': 'Salty Soup', 'cat': g, 'rotation': True})
    p.evaluate('i=>hwi.needs(i)', m); p.wait_for_timeout(200)
    d = p.locator('#needsTweakingDialog')
    assert d.get_by_label('Save Needs Adjusting').count() == 1 and d.get_by_label('Adjust with AI').count() == 1 and d.get_by_role('button', name='Save note').count() == 0
    d.locator('textarea').fill('less salt')
    d.get_by_label('Save Needs Adjusting').click(); p.wait_for_timeout(200)
    r = p.evaluate('i=>hwi.get(i)', m); assert r['needsTweaking'] is True and r['needsTweakingNote'] == 'less salt', r
    assert p.evaluate('hwi.pending()') is None
    p.evaluate('i=>hwi.needs(i)', m); p.wait_for_timeout(200)
    d = p.locator('#needsTweakingDialog'); d.locator('textarea').fill('much less salt')
    d.get_by_label('Adjust with AI').click(); p.wait_for_timeout(500)
    pend = p.evaluate('hwi.pending()'); assert pend and pend['job'] == 'convert' and pend['recipeId'] == str(m), pend
    assert 'much' in (p.evaluate('window.__opened') or ''), p.evaluate('window.__opened')
    assert p.evaluate('i=>hwi.get(i)', m)['needsTweakingNote'] == 'much less salt'
    # Saving the AI's changes clears Needs Adjusting and asks again after the next cook
    r = p.evaluate('i=>hwi.adjusted(i)', m); assert not r.get('needsTweaking') and r['tryingV1']['reason'] == 'adjusted', r
    # v880: In rotation / Paused always show on the recipe page, muted for a group that does not use rotation (UI rule 33)
    assert p.evaluate('i=>hwi.statusMuted(i)', m) == [False, False, [False, False]], 'live for a group with a rotation'
    p.evaluate('x=>hwi.noRot(x)', g)
    n = p.evaluate('o=>hwi.add(o)', {'name': 'Plain Naan', 'cat': g})
    st = p.evaluate('i=>hwi.statusMuted(i)', n)
    assert st == [False, True, [True, True]], ('shown but muted, not tappable', st)
    assert not errors, errors
    c.close()
    print('PASS', name, 'v463 batch', flush=True)


if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
        for n in ['index.html', 'meal-rotation-test.html']:
            run(b, n)
        b.close()
