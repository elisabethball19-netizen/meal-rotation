"""Tidy Part 2 (v492): placeholder rows (no steps) have Fill in with AI; the request names the recipe and keeps
listed ingredients; the pasted answer fills THAT recipe (same name and group, no extra copy, no empty 'original'
version). Run: python3 tests/tidy_fill_ai_browser.py"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402
import tidy_recipes_browser  # noqa: E402,F401  (tidyT hook)
import how_was_it_browser  # noqa: E402,F401
sb.fixture.HOOK += r'''window.fillT={settle:()=>syncIngredientMaster(),pending:()=>aiPending(),req:()=>buildAiJobRequest('fill',{recipe:{name:'Garlic Knots',ingredients:['1 lb pizza dough','garlic']}})};'''

ANSWER = """Title: Thai Tom Yum
Prep time: 10 minutes
Cook time: 20 minutes
Servings: 4
Ingredients
- 4 cups chicken broth [1]
- 1 stalk lemongrass [1]
- 8 oz shrimp [2]
Instructions
1. Simmer the broth with the lemongrass.
2. Add the shrimp and cook until pink.
"""


def run(browser, name):
    c, p, errors, prefix = sb.open_page(browser, name)
    p.evaluate('o=>tidyT.add(o)', {'name': 'Thai Tom Yum'})
    p.evaluate('o=>tidyT.add(o)', {'name': 'Garlic Knots', 'ingredients': ['1 lb pizza dough', 'garlic']})
    p.evaluate('fillT.settle()')  # no 'new ingredients' note over the buttons
    req = p.evaluate('fillT.req()')
    assert 'Write the full recipe for "Garlic Knots"' in req and '- 1 lb pizza dough' in req and 'Keep the title exactly' in req, req[:400]
    p.evaluate('tidyT.groups()'); p.wait_for_timeout(300)
    p.get_by_label('More options for Meal Groups').first.click(); p.wait_for_timeout(200)
    p.get_by_role('button', name='Tidy up recipes').click(); p.wait_for_timeout(400)
    d = p.locator('.tidy-recipes-dialog')
    d.locator('.tidy-job[data-job=steps]').click(); p.wait_for_timeout(300)
    d = p.locator('.tidy-page').last
    assert d.get_by_label('Fill in Garlic Knots with AI').count() == 1, 'no-steps rows get Fill in'
    p.set_viewport_size({'width': 390, 'height': 560})
    for i in range(12):
        p.evaluate('o=>tidyT.add(o)', {'name': 'Blank %02d' % i})
    p.go_back(); p.wait_for_timeout(300); p.go_back(); p.wait_for_timeout(300)
    assert p.locator('.tidy-page').count() == 0, 'Back goes one page up each time'
    p.get_by_label('More options for Meal Groups').first.click(); p.wait_for_timeout(200)
    p.get_by_role('button', name='Tidy up recipes').click(); p.wait_for_timeout(400)
    d = p.locator('.tidy-recipes-dialog')
    d.locator('.tidy-job[data-job=empty]').click(); p.wait_for_timeout(300)
    d = p.locator('.tidy-page').last
    d.get_by_label('Fill in Thai Tom Yum with AI').scroll_into_view_if_needed(); p.wait_for_timeout(200)
    scroll0 = p.evaluate("[...document.querySelectorAll('.tidy-page .tidy-body')].at(-1).scrollTop")
    d.get_by_label('Fill in Thai Tom Yum with AI').click(); p.wait_for_timeout(900)
    pending = p.evaluate('fillT.pending()')
    assert pending and pending['job'] == 'fill' and pending['recipeName'] == 'Thai Tom Yum', pending
    assert p.locator('.tidy-recipes-dialog').count() == 0
    card = p.locator('.ai-paste-card')
    assert 'Fill in a recipe' in card.inner_text(), card.inner_text()
    card.locator('textarea').fill(ANSWER)
    card.get_by_role('button', name='Review recipe').click(); p.wait_for_timeout(1200)
    p.evaluate("window.__flash=0;new MutationObserver(ms=>{for(const m of ms)for(const n of m.addedNodes)if(n.nodeType===1&&/flash|locate|highlight/i.test(n.className||''))window.__flash++}).observe(document.body,{subtree:true,childList:true,attributes:false});window.__locScroll=0;addEventListener('scroll',()=>{if(!document.querySelector('.tidy-recipes-dialog'))window.__locScroll++})")
    if name == 'index.html':
        p.evaluate("()=>{window.__loc=0;const o=window.locateRecipeInGroups;window.locateRecipeInGroups=function(){window.__loc++;return o.apply(this,arguments)}}")
    p.locator('#save').click(); p.wait_for_timeout(1200)
    p.wait_for_timeout(2500)
    back = p.locator('.tidy-recipes-dialog')
    if name == 'index.html':
        assert p.evaluate('window.__loc') == 0, 'no scroll-and-highlight before Tidy reopens'
    assert back.count() == 2, 'returned to Tidy after saving'
    assert back.last.get_attribute('aria-label') == 'Just a name', 'same page again'
    s1 = p.evaluate("[...document.querySelectorAll('.tidy-page .tidy-body')].at(-1).scrollTop")
    assert scroll0 == 0 or abs(s1 - scroll0) <= 60, ('same spot', scroll0, s1)
    m = p.evaluate("tidyT.get('Thai Tom Yum')")
    assert p.evaluate("tidyT.count('Thai Tom Yum')") == 1, 'filled in place, no extra copy'
    assert any('lemongrass' in x for x in m['ingredients']) and m.get('aiAltVersion') is None and not m.get('aiRecipe'), m
    assert m['cat'] == p.evaluate('tidyT.get("Garlic Knots").cat'), 'group kept'
    assert not errors, errors
    c.close(); print('PASS', name, 'v492 Tidy Fill in with AI', flush=True)


if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
        for n in ['index.html', 'meal-rotation-test.html']: run(b, n)
        b.close()
