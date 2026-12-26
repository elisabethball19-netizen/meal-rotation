"""v512: AI recipes section has its own Suggest groups link (AI recipes only); Tidy > Group ideas sends every recipe +
current groups (with days) and shows the pasted plans view-only, saved for later. Run: python3 tests/group_ideas_browser.py"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402
import tidy_part2_more_browser as t2m  # noqa: E402  (tidyT, t2 hooks, open_tidy)
sb.fixture.HOOK += r'''window.gi={req:()=>buildAiJobRequest('regroup',{groups:[{name:'Rice',days:'Tue',count:5}],recipes:[{name:'Chili Bowls',group:'Rice'},{name:'Loose One',group:''}],keep:['Rice'],wanted:['Asian']}),pending:()=>aiPending(),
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
    assert 'Keep these groups exactly as they are' in req and 'around them: Rice.' in req and 'NEW groups in every plan; fill them with my recipes that fit: Asian.' in req and '- Rice (Tue) - 5 recipes' in req and 'Rice: Chili Bowls' in req and 'Unassigned: Loose One' in req and 'Weekly: Group name |' in req, req[:600]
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
    d = p.locator('body')
    p.locator('#mealBottomNav button', has_text='Ask AI').click(); p.wait_for_timeout(400)
    if p.locator('.group-ideas-view, .ai-job-card.open[data-ai-card=regroup]').count() == 0: p.locator('.ai-job-card-head', has_text='Group ideas').click(); p.wait_for_timeout(300)
    d.get_by_role('button', name='Suggest new groups with AI').click(); p.wait_for_timeout(500)
    k = p.get_by_role('dialog', name='Groups to keep')
    assert k.count() == 1, 'groups-to-keep step first'
    k.get_by_label('New group to include').fill('Asian'); k.get_by_label('Add group to include').click(); p.wait_for_timeout(200)
    assert 'Asian' in k.inner_text() and 'new' in k.inner_text()
    k.locator('label input.check').first.check()
    k.get_by_label('Send to AI').click(); p.wait_for_timeout(900)
    pend = p.evaluate('gi.pending()')
    assert pend and pend.get('job') == 'regroup', 'v521: paste-back for group ideas'
    assert p.locator('.tidy-recipes-dialog').count() == 0
    # v521: paste on Ask AI saves quietly (no recap), then Ask AI shows the saved plans, all closed
    card = p.locator('.ai-paste-card')
    card.locator('textarea').fill('nothing useful here')
    card.get_by_role('button', name='Save group ideas').click(); p.wait_for_timeout(300)
    assert 'No group plans were found' in card.inner_text()
    card.locator('textarea').fill(ANSWER)
    card.get_by_role('button', name='Save group ideas').click(); p.wait_for_timeout(600)
    assert p.evaluate('gi.pending()') is None and p.locator('.group-ideas-dialog').count() == 0
    assert 'Saved 2 group plans' in p.locator('body').inner_text()
    d = p.locator('body')
    p.locator('#mealBottomNav button', has_text='Ask AI').click(); p.wait_for_timeout(400)
    if p.locator('.group-ideas-view, .ai-job-card.open[data-ai-card=regroup]').count() == 0: p.locator('.ai-job-card-head', has_text='Group ideas').click(); p.wait_for_timeout(300)
    d.get_by_role('button', name='See saved ideas (2 plans)').click(); p.wait_for_timeout(500)
    v = p.locator('.group-ideas-dialog')
    assert v.locator('.tidy-section-body:visible').count() == 0, 'all plans closed'
    v.locator('.tidy-section-head', has_text='By cooking style').click(); p.wait_for_timeout(200)
    assert v.get_by_text('Stovetop', exact=True).is_visible() and not v.get_by_text('quick pan meals').is_visible()
    v.locator('.group-idea-toggle', has_text='Stovetop').click(); p.wait_for_timeout(200)
    assert v.get_by_text('quick pan meals').is_visible() and v.get_by_text('e.g. Chili Bowls, Fried Rice').is_visible()
    assert not errors, errors
    c.close(); print('PASS', name, 'v512 AI recipes link + Group ideas', flush=True)


if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
        for n in ['index.html', 'meal-rotation-test.html']: run(b, n)
        b.close()
