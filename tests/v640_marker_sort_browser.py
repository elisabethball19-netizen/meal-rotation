"""v640: sparkle marker (until cooked or tapped), Paused sort. Run: python3 tests/v640_marker_sort_browser.py"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402
sb.fixture.HOOK += r'''window.v9={
 seed:cat=>{meals=meals.filter(m=>!(m.cat===cat&&m.recipeStatus==='up-next'));const base=Math.max(0,...meals.map(m=>Number(m.id)||0))+1;
  [['Zeta Soup',false,0],['Alpha Stew',false,1],['Mid Curry',true,2],['Beta Bake',true,3]].forEach(([n,ai,i])=>{const m={id:base+i,name:n,cat,recipeStatus:'up-next',rotation:false,servings:4,ingredients:[],steps:[]};if(ai)m.aiAdded=true;meals.push(m)});
  localStorage.removeItem('mealRotationPausedSortV1');persist();openMasterCategories(cat);masterRecipeSectionOpen&&forceMasterRecipeSectionOpen(cat,'up-next',true);render()},
 cat:()=>cats[0],
 menu:c=>openGroupMealsMenu(c,'up-next'),
 cook:n=>{const m=meals.find(x=>x.name===n);m.lastCooked=new Date().toISOString();persist();render()},
 seen:n=>!!meals.find(x=>x.name===n).aiSeen};'''


def names(p, cat):
    return [t.strip() for t in p.locator('.master-category-card[data-category="%s"] [data-recipe-section=up-next] .master-category-meal-name' % cat).all_inner_texts()]


def run(browser, name):
    c, p, errors, prefix = sb.open_page(browser, name)
    ev = p.evaluate
    cat = ev('v9.cat()')
    ev('c=>v9.seed(c)', cat); p.wait_for_timeout(900)
    assert p.locator('.paused-sort').count() == 0, 'no inline sort row'
    def pick(label):
        ev('c=>v9.menu(c)', cat); p.wait_for_timeout(300)
        p.locator('.more-option-row', has_text='Sort meals').click(); p.wait_for_timeout(300)
        p.locator('.more-option-row', has_text=label).click(); p.wait_for_timeout(600)
    pick('A to Z')
    n = names(p, cat); assert n.index('Alpha Stew') < n.index('Beta Bake') < n.index('Mid Curry') < n.index('Zeta Soup'), n
    pick('Recently added')
    n = names(p, cat); assert n.index('Beta Bake') < n.index('Mid Curry') < n.index('Alpha Stew') < n.index('Zeta Soup'), n
    pick('AI recipes first')
    n = names(p, cat); assert set(n[:2]) == {'Beta Bake', 'Mid Curry'} and n[0] == 'Beta Bake', n
    assert ev("(typeof testStorage!=='undefined'?testStorage:localStorage).getItem('mealRotationPausedSortV1')") == 'ai'
    ev('c=>v9.menu(c)', cat); p.wait_for_timeout(300); p.locator('.more-option-row', has_text='Sort meals').click(); p.wait_for_timeout(300)
    assert p.locator('.more-option-row[aria-checked=true]', has_text='AI recipes first').count() == 1
    p.locator('[aria-label="Close sort options"]').click(); p.wait_for_timeout(400)
    mk = p.locator('.master-category-card[data-category="%s"] .ai-new-marker' % cat).first
    nm = mk.locator('xpath=preceding-sibling::*[contains(@class,"master-category-meal-name")][1]')
    mb, nb = mk.bounding_box(), nm.bounding_box()
    assert mb['y'] < nb['y'] + nb['height'] and mb['y'] + mb['height'] > nb['y'], ('marker inline with name', mb, nb)
    marks = p.locator('.master-category-card[data-category="%s"] .ai-new-marker' % cat)
    assert marks.count() == 2
    marks.first.click(); p.wait_for_timeout(500)
    assert ev("n=>v9.seen(n)", 'Beta Bake')
    assert p.locator('.master-category-card[data-category="%s"] .ai-new-marker' % cat).count() == 1
    ev("n=>v9.cook(n)", 'Mid Curry'); p.wait_for_timeout(500)
    assert p.locator('.master-category-card[data-category="%s"] .ai-new-marker' % cat).count() == 0
    assert not errors, errors
    c.close()
    print('PASS', name, 'v640 marker + sort')


if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for nm in ('index.html', 'meal-rotation-test.html'):
            run(b, nm)
