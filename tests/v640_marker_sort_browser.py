"""v640: sparkle marker (until cooked or tapped), Paused sort. Run: python3 tests/v640_marker_sort_browser.py"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402
sb.fixture.HOOK += r'''window.v9={
 seed:cat=>{meals=meals.filter(m=>!(m.cat===cat&&m.recipeStatus==='up-next'));const base=Math.max(0,...meals.map(m=>Number(m.id)||0))+1;
  [['Zeta Soup',false,0],['Alpha Stew',false,1],['Peruvian Anticuchos de Carne (Grilled Beef Skewers with Aji Verde)',true,2],['Vietnamese Thit Nuong (Grilled Lemongrass Pork) Rice-Noodle Bowls',true,3]].forEach(([n,ai,i])=>{const m={id:base+i,name:n,cat,recipeStatus:'up-next',rotation:false,servings:4,ingredients:[],steps:[]};if(ai)m.aiAdded=true;meals.push(m)});
  localStorage.removeItem('mealRotationPausedSortV1');persist();openMasterCategories(cat);masterRecipeSectionOpen&&forceMasterRecipeSectionOpen(cat,'up-next',true);render()},
 cat:()=>cats[0],
 menu:c=>openGroupMealsMenu(c,'up-next'),
 cook:n=>{const m=meals.find(x=>x.name===n);m.lastCooked=new Date().toISOString();persist();render()},
 seen:n=>!!meals.find(x=>x.name===n).aiSeen};'''


def names(p, cat):
    return [t.strip() for t in p.locator('.master-category-card[data-category="%s"] [data-recipe-section=up-next] .master-category-meal-name' % cat).all_inner_texts()]


def run(browser, name):
    c, p, errors, prefix = sb.open_page(browser, name, width=390)
    ev = p.evaluate
    cat = ev('v9.cat()')
    ev('c=>v9.seed(c)', cat); p.wait_for_timeout(900)
    assert p.locator('.paused-sort').count() == 0, 'no inline sort row'
    P, V = 'Peruvian Anticuchos de Carne (Grilled Beef Skewers with Aji Verde)', 'Vietnamese Thit Nuong (Grilled Lemongrass Pork) Rice-Noodle Bowls'
    n = names(p, cat); assert n == sorted(n, key=str.lower), ('default is A to Z', n)
    def pick(label):
        ev('c=>v9.menu(c)', cat); p.wait_for_timeout(300)
        p.locator('.more-option-row', has_text='Sort meals').click(); p.wait_for_timeout(300)
        p.locator('.keep-meal-choice', has_text=label).click(); p.wait_for_timeout(600)
    pick('Recently added')
    n = names(p, cat); assert n.index(V) < n.index(P) < n.index('Alpha Stew') < n.index('Zeta Soup'), n
    pick('AI recipes first')
    n = names(p, cat); assert n[:2] == [P, V], n
    assert ev("(typeof testStorage!=='undefined'?testStorage:localStorage).getItem('mealRotationPausedSortV1')") == 'ai'
    ev('c=>v9.menu(c)', cat); p.wait_for_timeout(300); p.locator('.more-option-row', has_text='Sort meals').click(); p.wait_for_timeout(300)
    assert p.locator('.keep-meal-choice', has_text='AI recipes first').locator('input').is_checked()
    assert p.locator('.keep-meal-choice').count() == 3
    p.screenshot(path='/tmp/v642-sortmenu.png')
    p.locator('[aria-label="Close sort options"]').click(); p.wait_for_timeout(400)
    mk = p.locator('.master-category-card[data-category="%s"] .ai-new-marker' % cat).first
    mb = mk.bounding_box()
    rects = mk.locator('xpath=..').evaluate("e=>{const rg=document.createRange();rg.selectNodeContents(e.firstChild);return [...rg.getClientRects()].map(x=>x.toJSON())}")
    last = rects[-1]
    assert len(rects) >= 2, 'long name wraps'
    assert abs((mb['y'] + mb['height'] / 2) - (last['y'] + last['height'] / 2)) < last['height'], ('marker on the last text line', mb, last)
    p.screenshot(path='/tmp/v642-marker.png')
    M = '.master-category-card[data-category="%s"] .ai-new-marker' % cat
    # 1) a tap that the phone retargets to the name button (coordinates still on the sparkle) dismisses it and does not open the recipe
    ev('c=>v9.seed(c)', cat); p.wait_for_timeout(800)
    assert p.locator(M).count() == 2
    ev("""sel=>{const k=document.querySelector(sel),r=k.getBoundingClientRect();k.parentElement.dispatchEvent(new MouseEvent('click',{bubbles:true,cancelable:true,clientX:r.left+r.width/2+6,clientY:r.top+r.height/2}))}""", M); p.wait_for_timeout(500)
    assert p.locator(M).count() == 1, 'retargeted tap dismissed'
    assert p.locator('.recipe-view, .recipe-viewer').count() == 0, 'tap did not open the recipe'
    # 2) direct tap
    p.locator(M).first.click(); p.wait_for_timeout(500)
    assert p.locator(M).count() == 0 and p.locator('.recipe-view, .recipe-viewer').count() == 0
    # 3) cooking clears it
    ev('c=>v9.seed(c)', cat); p.wait_for_timeout(800)
    ev("n=>v9.cook(n)", 'Vietnamese Thit Nuong (Grilled Lemongrass Pork) Rice-Noodle Bowls'); p.wait_for_timeout(500)
    assert p.locator(M).count() == 1
    assert not errors, errors
    c.close()
    print('PASS', name, 'v640 marker + sort')


if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for nm in ('index.html', 'meal-rotation-test.html'):
            run(b, nm)
