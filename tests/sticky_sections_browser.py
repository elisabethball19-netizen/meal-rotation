"""Item 21 (v488): Meal Groups section headers stay pinned while scrolling their section; an open group's
header sticks just below; tapping the pinned header closes the section and scrolls back to it.
Run: python3 tests/sticky_sections_browser.py"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402
sb.fixture.HOOK += r'''window.ss={go:()=>{const c=cats[0];for(let i=0;i<40;i++)meals.push({id:id++,cat:c,name:'Filler '+i,rotation:false,recipeStatus:'up-next',ingredients:['a'],instructions:[{type:'step',text:'x'}]});persist();showTop=false;groceryTabActive=false;aiTabActive=false;allMealsActive=false;masterExpansionInitialized=true;masterExpandedCategories.clear();masterExpandedCategories.add(c);render();return c},
 bg:()=>getComputedStyle(document.body).backgroundColor};'''


def run(browser, name):
    c, p, errors, prefix = sb.open_page(browser, name, width=390, height=760)
    cat = p.evaluate('ss.go()'); p.wait_for_timeout(500)
    sec = p.locator('.master-group-section').filter(has=p.locator('.master-category-card[data-category="%s"]' % cat)).first
    head = sec.locator('> .master-group-section-toggle')
    assert head.get_attribute('aria-expanded') == 'true'
    p.locator('.master-category-meal', has_text='Filler 30').scroll_into_view_if_needed(); p.wait_for_timeout(300)
    top = head.bounding_box()['y']
    off = p.evaluate("parseFloat(getComputedStyle(document.querySelector('.master-group-section-toggle')).top)||0")
    hd = p.locator('#list .master-categories-heading').bounding_box()
    assert hd and hd['y'] >= -1 and abs(hd['y'] + hd['height'] - top) <= 3, ('Meal Groups heading pinned just above the section header', hd, top)
    assert abs(top - off) <= 2, ('section header pinned at top', top, off)
    p.mouse.wheel(0, 400); p.wait_for_timeout(200)
    assert abs(head.bounding_box()['y'] - off) <= 2, 'still pinned after more scrolling'
    gh = sec.locator('.master-category-card[data-category="%s"] > .master-category-header' % cat).bounding_box()
    hb = head.bounding_box()
    assert gh['y'] >= hb['y'] + hb['height'] - 2, ('group header sits below the section header', gh, hb)
    head.click(); p.wait_for_timeout(500)
    head = p.locator('.master-group-section-toggle').nth(sec.evaluate("e=>[...document.querySelectorAll('.master-group-section')].indexOf(e)") if False else 0)
    t = p.evaluate("k=>{const h=[...document.querySelectorAll('.master-group-section-toggle')].find(h=>h.getAttribute('aria-expanded')==='false');return h?h.getBoundingClientRect().top:null}", None)
    mx = p.evaluate('[scrollY, document.documentElement.scrollHeight-innerHeight]')
    assert t is not None and (-2 <= t <= 60 or abs(mx[0]-mx[1]) <= 2), ('closed section header scrolled back near top', t, mx)
    assert t < 760, 'header visible after closing'
    # v490: opening another section keeps its tapped header where it was on screen
    p.evaluate('ss.go()'); p.wait_for_timeout(400)
    other = p.locator('.master-group-section-toggle[aria-expanded=false]').first
    if other.count():
        other.scroll_into_view_if_needed(); p.mouse.wheel(0, -200); p.wait_for_timeout(200)
        y0 = other.bounding_box()['y']; label = other.inner_text().split('\n')[0]
        other.click(); p.wait_for_timeout(500)
        nh = p.locator('.master-group-section-toggle', has_text=label).first
        y1 = nh.bounding_box()['y']; mx = p.evaluate('[scrollY, document.documentElement.scrollHeight-innerHeight]')
        assert nh.get_attribute('aria-expanded') == 'true'
        assert abs(y1 - y0) <= 3 or abs(mx[0]-mx[1]) <= 2 or y1 < y0, ('tapped header stays in place', y0, y1, mx)
    assert not errors, errors
    c.close(); print('PASS', name, 'v488 sticky section headers', flush=True)


if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
        for n in ['index.html', 'meal-rotation-test.html']: run(b, n)
        b.close()
