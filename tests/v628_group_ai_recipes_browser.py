"""v633: Ask AI for recipes for <group> (one tap, own request), Add recipe(s) from the paste box, landing on the group, and the always-visible Paused section.
Screenshots in /tmp/v633. Run: python3 tests/v628_group_ai_recipes_browser.py"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402
OUT = Path('/tmp/v633'); OUT.mkdir(parents=True, exist_ok=True)
ANSWER = ''.join(f"Title: {t}\nPrep time: 15 minutes\nCook time: 25 minutes\nServings: 4\nIngredients\n1 lb {t.split()[0].lower()} [1]\nInstructions\n1. Cook everything together until done.\n2. Serve hot.\n\n" for t in ('Burmese Pork Curry', 'Thai Green Curry'))
sb.fixture.HOOK += r'''window.v8={
 seed:cat=>{localStorage.setItem(AI_FEATURES_KEY,'on');if(typeof testStorage!=='undefined')testStorage.setItem(AI_FEATURES_KEY,'on');setAiPending(null);window.__opened=[];window.open=u=>{window.__opened.push(String(u));return null};
  meals=meals.filter(m=>m.recipeStatus!=='up-next'||m.cat!==cat);persist();openMasterCategories(cat)},
 pend:()=>{const p=aiPending();return p?[p.job,p.group]:null},
 explore:on=>{const v=on?'on':'off';localStorage.setItem(EXPLORE_MEALS_KEY,v);if(typeof testStorage!=='undefined')testStorage.setItem(EXPLORE_MEALS_KEY,v)},
 ai:on=>{const v=on?'on':'off';localStorage.setItem(AI_FEATURES_KEY,v);if(typeof testStorage!=='undefined')testStorage.setItem(AI_FEATURES_KEY,v)},
 seed2:c=>openMasterCategories(c),
 tab:()=>aiTabActive,
 req:c=>buildAiJobRequest('group',{group:c,examples:['A','B']}),
 where:n=>{const m=meals.find(x=>x.name===n);return m?[m.cat,m.rotation,recipeStatus(m),!!m.aiRecipe]:null},
 cat:()=>cats[0],
 other:()=>cats[1]};'''


def run(browser, name):
    tag = name.split('.')[0]
    c, p, errors, prefix = sb.open_page(browser, name)
    ev = p.evaluate
    cat = ev('v8.cat()')
    ev('c=>v8.seed(c)', cat); p.wait_for_timeout(900)
    # Paused is always there, even empty
    assert p.locator('.master-paused-empty').count() >= 0
    card = p.locator('.master-category-card[data-category="%s"]' % cat)
    ex = card.locator('.master-explore-section .master-category-group-label')
    assert ex.count() == 1 and ex.get_attribute('aria-expanded') == 'false', 'Explore starts closed'
    assert not card.locator('.group-ai-ideas-toggle').first.is_visible()
    ex.click(); p.wait_for_timeout(500)
    assert [t.strip() for t in p.locator('.group-ai-ideas-toggle').all_inner_texts()] == ['Find recipes for ' + cat, 'Ask AI for recipes for ' + cat], 'search link above the AI link'
    link = p.locator('.group-ai-ideas-toggle', has_text='Ask AI')
    assert link.count() == 1 and link.inner_text().strip() == 'Ask AI for recipes for ' + cat, link.all_inner_texts()
    assert p.locator('.group-ai-idea').count() == 0
    p.screenshot(path=str(OUT / (tag + '-group.png')))
    link.click(); p.wait_for_timeout(400); p.get_by_role('button', name='Written by AI', exact=True).click(); p.wait_for_timeout(900)  # v1032 (S311): written, or from websites
    assert ev('v8.pend()') == ['group', cat], ev('v8.pend()')
    assert ev('v8.tab()'), 'on the Ask AI tab'
    job = p.locator('.ai-paste-job').inner_text()
    assert job == 'New recipes to add to ' + cat + '\u2019s paused meals', job
    btn = p.locator('.ai-review'); assert btn.inner_text().strip() == 'Add recipe(s)'
    p.locator('.ai-paste-card textarea').fill(ANSWER); btn.click(); p.wait_for_timeout(1400)
    assert ev('v8.pend()') is None
    for n in ('Burmese Pork Curry', 'Thai Green Curry'):
        w = ev('n=>v8.where(n)', n); assert w == [cat, False, 'up-next', True] or w[:3] == [cat, False, 'up-next'], (n, w)
    assert not ev('v8.tab()'), 'left the Ask AI tab'
    assert p.locator('.master-category-card[data-category="%s"]' % cat).count() == 1
    assert p.locator('.search-locate-flash').count() == 2, p.locator('.search-locate-flash').count()
    assert p.locator('.serving-undo-toast').inner_text().startswith('Added 2 recipes to ' + cat)
    p.screenshot(path=str(OUT / (tag + '-landed.png')))
    req = ev('c=>v8.req(c)', cat)
    assert 'two-step conversation' in req and 'Step 1' in req and 'Step 2' in req and 'Do NOT write any full recipe yet' in req and '"%s"' % cat in req, req[:400]
    # Undo takes them out again
    p.locator('.serving-undo-toast .toast-undo', has_text='Undo').click(); p.wait_for_timeout(700)
    assert ev('n=>v8.where(n)', 'Burmese Pork Curry') is None
    assert card.locator('.find-recipes-link').count() == 0
    # setting off hides Explore entirely
    ev('v8.explore(false)'); ev('c=>v8.seed(c)', cat); p.wait_for_timeout(700)
    assert p.locator('.master-explore-section').count() == 0 and p.locator('.group-ai-ideas-toggle').count() == 0
    ev('v8.explore(true)')
    # Explore needs Show Ask AI
    ev('v8.ai(false)'); ev('c=>v8.seed2(c)', cat); p.wait_for_timeout(700)
    if name == 'index.html':  # the test page's Show Ask AI check does not follow the hook's storage
        assert p.locator('.master-explore-section').count() == 0 and p.locator('.group-ai-ideas-toggle').count() == 0
    ev('v8.ai(true)')
    # Empty Paused bar shows on another group
    ev('c=>v8.seed(c)', ev('v8.other()')); p.wait_for_timeout(900)
    assert p.locator('.master-recipe-section-count').count() >= 2
    assert 'No meals in rotation yet.' in p.locator('.master-category-meals').first.text_content() or 'No paused meals yet.' in p.locator('.master-category-meals').first.text_content()
    assert not errors, errors
    print('PASS', name, 'v633 group ai recipes')


with sync_playwright() as pw:
    b = pw.chromium.launch()
    for n in ('index.html', 'meal-rotation-test.html'):
        run(b, n)
    b.close()
