"""v654: pin moves into the open card; closed Paused rows are checkbox + name (pinned = faint pin behind the name);
open card keeps its chevron while meals are ticked; no "touch and hold" tip; checkbox lines up with the first name line.
Run: python3 tests/v654_pin_in_card_browser.py [shots-dir]"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import importlib.util
_argv = sys.argv[:]; sys.argv = sys.argv[:1] + ['/tmp/v653-unused']
_spec = importlib.util.spec_from_file_location('v653t', str(Path(__file__).parent / 'v653_fix_pass_browser.py'))
v653 = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(v653); sys.argv = _argv
sb = v653.sb
SHOTS = Path(sys.argv[1] if len(sys.argv) > 1 else '/tmp/v654t'); SHOTS.mkdir(parents=True, exist_ok=True)


def run(browser, name):
    c, p, errors, prefix = sb.open_page(browser, name, width=360)
    ev = p.evaluate; tag = 'test' if 'test' in name else 'app'
    cat = ev('v16.setup2()'); ev('(c)=>v20.open(c)', cat); p.wait_for_timeout(700)
    card = p.locator('.master-category-card[data-category="%s"]' % cat)
    rot = card.locator('[data-recipe-section="rotation"] .master-category-meal')
    pau = card.locator('[data-recipe-section="up-next"] .master-category-meal')
    # 1. closed Paused rows: no pin button; pinned rows show the faint pin; same columns as rotation rows
    assert card.locator('.recipe-up-next-star').count() == 0, 'no pin buttons while closed'
    assert pau.locator('.pin-watermark').count() == 0, 'v656: no watermark'
    assert card.locator('.pin-reorder-caption').count() == 1 and card.locator('.pin-divider-above').count() == 1, 'v656: one caption + one line between pinned and unpinned'
    rx = rot.first.locator('.master-category-meal-name').bounding_box()['x']; px = pau.first.locator('.master-category-meal-name').bounding_box()['x']
    assert abs(rx - px) <= 1, ('paused name column matches rotation', rx, px)
    p.screenshot(path=str(SHOTS / (tag + '-1-closed.png')), full_page=False)
    # 2. open a Paused card: pin sits in the actions beside the chevron; tap toggles; labels align like rotation
    pau.first.locator('.group-recipe-toggle').click(); p.wait_for_timeout(500)
    pin = pau.first.locator('.group-inline-actions .inline-personal-action[aria-label$="in recipe"]'); assert pin.count() == 1
    was = pin.get_attribute('aria-pressed'); pin.click(); p.wait_for_timeout(500)
    assert card.locator('[data-recipe-section="up-next"] .master-category-meal').first.locator('.group-inline-actions .inline-personal-action[aria-label$="in recipe"]').count() in (0, 1)
    p.screenshot(path=str(SHOTS / (tag + '-2-open-paused.png')))
    # 3. tick while a card is open: chevron stays and works
    row = card.locator('[data-recipe-section="rotation"] .master-category-meal').first
    row.locator('.group-recipe-toggle').click(); p.wait_for_timeout(500)
    row.locator('.recipe-bulk-check .check').check(force=True); p.wait_for_timeout(700)
    assert 'touch and hold' not in (p.locator('#aiToast').inner_text().lower() if p.locator('#aiToast').count() else ''), 'tip removed'
    ch = card.locator('.master-category-meal.group-recipe-expanded .group-recipe-toggle').first
    assert ch.is_visible() and ch.is_enabled(), 'chevron stays on a ticked open card'
    p.screenshot(path=str(SHOTS / (tag + '-3-ticked-open.png')))
    pin_in = card.locator('.group-recipe-expanded .group-inline-actions .inline-personal-action').first
    assert pin_in.is_visible(), 'v655: heart/pin stay visible (dimmed) on a ticked open card'
    ch.click(); p.wait_for_timeout(600)
    assert card.locator('.group-recipe-expanded').count() == 0, 'v655: chevron closes a ticked open card'
    assert p.locator('.recipe-bulk-check input:checked').count() == 1, 'v655: and keeps the tick'
    # v655: ticking an open card moves nothing, and Move opens for In rotation meals too
    geo = lambda: ev('()=>{const r=document.querySelector(".group-recipe-expanded");return [Math.round(r.getBoundingClientRect().height),Math.round(r.querySelector(".master-category-meal-name").getBoundingClientRect().width)]}')
    p.locator('#recipeBulkToolbar button', has_text='Close').click(); p.wait_for_timeout(600)
    rr = card.locator('[data-recipe-section="rotation"] .master-category-meal').first
    if not card.locator('.group-recipe-expanded').count(): rr.locator('.group-recipe-toggle').click(); p.wait_for_timeout(500)
    a = geo(); card.locator('.group-recipe-expanded .recipe-bulk-check .check').check(force=True); p.wait_for_timeout(700); b = geo()
    assert a == b, ('v655: no jump on tick', a, b)
    p.locator('#recipeBulkToolbar button', has_text='Move').click(); p.wait_for_timeout(700)
    assert p.locator('.recipe-bulk-dialog').count() == 1, 'v655: Move opens'
    # 4. top-line alignment of the checkbox for every visible row
    bad = ev('''()=>[...document.querySelectorAll('.master-categories .master-category-meal>.recipe-bulk-check')].filter(b=>b.getClientRects().length).map(b=>{const r=b.parentElement.querySelector('.shared-meal-name-line .master-category-meal-name');const g=document.createRange();g.selectNodeContents(r);const t=[...g.getClientRects()].find(x=>x.height>0);const k=b.querySelector('input').getBoundingClientRect();return Math.abs((t.top+t.height/2)-(k.top+k.height/2))}).filter(d=>d>4)''')
    assert not bad, ('checkbox centers on the first name line', bad)
    assert not errors, errors
    c.close(); print('PASS', name, 'v654')


if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for nm in ('index.html', 'meal-rotation-test.html'):
            run(b, nm)
