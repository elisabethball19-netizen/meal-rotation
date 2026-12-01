"""v512: AI recipes section has its own Suggest groups link (AI recipes only); Tidy > Group ideas sends every recipe +
current groups (with days) and shows the pasted plans view-only, saved for later. Run: python3 tests/group_ideas_browser.py"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402
import tidy_part2_more_browser as t2m  # noqa: E402  (tidyT, t2 hooks, open_tidy)
sb.fixture.HOOK += r'''window.gi={req:()=>buildAiJobRequest('regroup',{groups:[{name:'Rice',days:'Tue',count:5}],recipes:[{name:'Chili Bowls',group:'Rice'},{name:'Loose One',group:''}]}),pending:()=>aiPending(),
 openAi:()=>{setGroupPageSectionOpen('ai',true);masterExpandedCategories.add('');renderList({readOnly:true})},cats:()=>cats.slice(),aiCount:()=>tidyUnassignedRecipes('ai').length};'''
ANSWER = """Sure! Here are three plans.
**Plan 1: By cooking style**
Idea: Group dinners by how they are cooked.
Weekly: Stovetop | quick pan meals | Chili Bowls, Fried Rice
Weekly: Oven | bakes and roasts | Lasagna
Other: Sides | veg and starches | Rice Pilaf
Plan 2: By protein
Idea: One group per main protein.
Weekly: Chicken | anything chicken | Chicken Curry
Weekly: Beef | beef and pork | Tacos
Other: Breakfast | morning food | Pancakes
"""


def run(browser, name):
    c, p, errors, prefix = sb.open_page(browser, name)
    req = p.evaluate('gi.req()')
    assert '- Rice (Tue) - 5 recipes' in req and '- Chili Bowls [Rice]' in req and '- Loose One [no group]' in req and 'Weekly: Group name |' in req, req[:600]
    # AI recipes link lists only AI recipes
    p.evaluate('o=>tidyT.add(o)', {'name': 'Robot Stew', 'cat': '', 'aiRecipe': True, 'ingredients': ['x'], 'instructions': t2m.STEP})
    p.evaluate('o=>tidyT.add(o)', {'name': 'Plain Orphan', 'cat': '', 'ingredients': ['x'], 'instructions': t2m.STEP})
    p.evaluate('tidyT.groups()'); p.wait_for_timeout(300); p.evaluate('gi.openAi()'); p.wait_for_timeout(400)
    links = p.get_by_role('button', name='Suggest groups', exact=True)
    assert links.count() >= 1
    cat0 = p.evaluate('gi.cats()[0]')
    p.evaluate("c=>{const m={};for(const r of tidyUnassignedRecipes('ai'))m[String(r.id)]=c;for(const r of tidyUnassignedRecipes())m[String(r.id)]=c;saveTidyGroupSuggestions(m)}" if name == 'index.html' else "c=>t2.saveSugg(c)", cat0)
    if name == 'index.html':
        sec = p.locator('.master-group-section[data-group-section="ai"]')
        sec.get_by_role('button', name='Suggest groups', exact=True).click(); p.wait_for_timeout(500)
        rv = p.get_by_role('dialog', name='Suggested groups')
        assert rv.get_by_role('button', name='Robot Stew', exact=True).count() == 1 and rv.get_by_role('button', name='Plain Orphan', exact=True).count() == 0, 'AI recipes list only'
        rv.get_by_label('Cancel suggested groups').click(); p.wait_for_timeout(400)
    # Group ideas
    d = t2m.open_tidy(p)
    d.locator('.tidy-section-head', has_text='Group ideas').click()
    d.get_by_role('button', name='Suggest new groups with AI').click(); p.wait_for_timeout(900)
    assert p.evaluate('gi.pending()')['job'] == 'regroup'
    card = p.locator('.ai-paste-card')
    card.locator('textarea').fill(ANSWER)
    card.get_by_role('button', name='Review group ideas').click(); p.wait_for_timeout(500)
    v = p.get_by_role('dialog', name='Group ideas')
    assert v.count() == 1 and 'By cooking style (3)' in v.inner_text() and 'By protein (3)' in v.inner_text()
    assert 'Stovetop' in v.inner_text() and 'e.g. Chili Bowls, Fried Rice' in v.inner_text()
    v.locator('.tidy-section-head', has_text='By protein').click(); p.wait_for_timeout(200)
    assert 'Chicken' in v.inner_text()
    v.get_by_label('Close group ideas').click(); p.wait_for_timeout(300)
    d = t2m.open_tidy(p)
    d.locator('.tidy-section-head', has_text='Group ideas').click()
    d.get_by_role('button', name='View group ideas').click(); p.wait_for_timeout(500)
    assert p.get_by_role('dialog', name='Group ideas').count() == 1, 'saved ideas can be viewed again'
    assert not errors, errors
    c.close(); print('PASS', name, 'v512 AI recipes link + Group ideas', flush=True)


if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
        for n in ['index.html', 'meal-rotation-test.html']: run(b, n)
        b.close()
