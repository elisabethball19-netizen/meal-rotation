"""v646: sheet spacing, Paused reorder handle alignment + pinned divider + message, long group name. Run: python3 tests/v646_sheet_fixes_browser.py [shots-dir]"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402
import v640_marker_sort_browser  # noqa: E402,F401
SHOTS = Path(sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith('--') else '/tmp/v646'); SHOTS.mkdir(parents=True, exist_ok=True)
sb.fixture.HOOK += r'''window.v12={pin:n=>{meals.find(m=>m.name===n).upNextStar=true;persist();renderList()},
 move:(a,b)=>{const f=n=>meals.find(m=>m.name===n);reorderUpNextRecipe(f(a),f(b),true)},
 longName:c=>{const i=cats.indexOf(c);const n=c+" *"+"z".repeat(40);cats[i]=n;meals.forEach(m=>{if(m.cat===c)m.cat=n});persist();return n},
 menu:()=>openGroupsPageMenu(),end:()=>endRecipeBulk(),reorder:c=>beginRecipeBulkGroup(c,null,'up-next','reorder'),
 show:n=>{masterExpandedCategories.add(n);renderList()}};'''
J = """()=>{const r=e=>{const b=e.getBoundingClientRect();return [b.left,b.width]};const row=document.querySelector('[data-recipe-section=up-next] .master-category-meal');return {handle:r(row.querySelector('.organize-drag-handle'))}}"""


def run(browser, name):
    c, p, errors, prefix = sb.open_page(browser, name, width=360)
    ev = p.evaluate; tag = 'test' if 'test' in name else 'app'
    cat = ev('v9.cat()'); ev('c=>v9.seed(c)', cat); p.wait_for_timeout(900)
    # 1 sheet spacing: icon sits further in than the old 20px and rows are still left-aligned
    ev('v12.menu()'); p.wait_for_timeout(400)
    ic = p.locator('.bottom-sheet .more-option-row svg').first.bounding_box(); title = p.locator('.bottom-sheet h3').first.bounding_box()
    assert ic['x'] >= 24 and ic['x'] < 60, ic; assert title['x'] >= 22, title
    p.screenshot(path=str(SHOTS / (tag + '-1-sheet.png')))
    p.locator('[aria-label="Close meal groups options"]').click(); p.wait_for_timeout(400)
    # 2 pressed row is pale green
    ev('v12.menu()'); p.wait_for_timeout(400)
    css = ev("()=>{for(const s of document.styleSheets){try{for(const r of s.cssRules)if(r.selectorText&&r.selectorText.includes('.bottom-sheet .more-option-row:active'))return r.style.background}catch(e){}}return ''}")
    assert css and 'rgb(227, 239, 231)' in css, css
    p.locator('[aria-label="Close meal groups options"]').click(); p.wait_for_timeout(400)
    # 3+4 Paused reorder: handle over the pin icon column, divider, message
    ev('n=>v12.pin(n)', 'Zeta Soup'); p.wait_for_timeout(400)
    pinned = ev("()=>{const b=document.querySelector('[data-recipe-section=up-next] .recipe-up-next-star').getBoundingClientRect();return [b.left,b.width]}")
    ev('c=>v12.reorder(c)', cat); p.wait_for_timeout(600)
    h = ev(J)['handle']
    assert abs((h[0] + h[1] / 2) - (pinned[0] + pinned[1] / 2)) <= 3, ('handle centered on pin column', h, pinned)
    assert p.locator('.pin-divider-above').count() == 1, 'one divider'
    names = [t.strip() for t in p.locator('[data-recipe-section=up-next] .master-category-meal-name').all_inner_texts()]
    div = p.locator('.pin-divider-above .master-category-meal-name').inner_text().strip()
    assert names[0] == 'Zeta Soup' and div == names[1], (names, div)
    p.screenshot(path=str(SHOTS / (tag + '-2-reorder.png')))
    ev('([a,b])=>v12.move(a,b)', ['Alpha Stew', 'Zeta Soup']); p.wait_for_timeout(400)
    assert 'stay above' in p.locator('#aiToast').inner_text(), 'message when crossing the pinned line'
    assert [t.strip() for t in p.locator('[data-recipe-section=up-next] .master-category-meal-name').all_inner_texts()] == names, 'order unchanged'
    p.screenshot(path=str(SHOTS / (tag + '-3-message.png')))
    ev('v12.end()')
    # 5 long single-word group name stays inside its header
    n = ev('c=>v12.longName(c)', cat); ev('n=>v12.show(n)', n); p.wait_for_timeout(600)
    box = ev("""n=>{const h=[...document.querySelectorAll('.master-category-card')].find(c=>c.dataset.category===n).querySelector('.master-category-header');const s=h.querySelector('strong').getBoundingClientRect(),hb=h.getBoundingClientRect();const others=[...h.children].filter(e=>e!==h.querySelector('.master-category-title')).map(e=>e.getBoundingClientRect()).filter(b=>b.width);return {sr:s.right,sl:s.left,hr:hb.right,leftmost:Math.min(...others.map(b=>b.left))}}""", n)
    assert box['sr'] <= box['leftmost'] + 1 and box['sr'] <= box['hr'], box
    sw = ev("n=>{const t=[...document.querySelectorAll('.master-category-card')].find(c=>c.dataset.category===n).querySelector('.group-name-text');return [t.scrollWidth,t.clientWidth]}", n)
    assert sw[0] > sw[1], ('name is truncated with ellipsis, not overflowing', sw)
    p.screenshot(path=str(SHOTS / (tag + '-4-longname.png')))
    assert not errors, errors
    c.close(); print('PASS', name, 'v646 sheet fixes')


if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for nm in ('index.html', 'meal-rotation-test.html'):
            run(b, nm)
