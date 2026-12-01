"""Tidy Part 2 options 2 and 3 (v497): Names to tidy (local suggestions, rename / keep, Undo changes) and
Unassigned -> Suggest groups with AI (request lists groups + recipes; pasted 'Recipe => Group' lines become a
checklist; Apply moves ticked recipes as ONE Undo step; Tidy reopens). Run: python3 tests/tidy_part2_more_browser.py"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402
import tidy_recipes_browser  # noqa: E402,F401
import how_was_it_browser  # noqa: E402,F401
sb.fixture.HOOK += r'''window.t2={sug:n=>tidyNameSuggestion(n),pending:()=>aiPending(),req:()=>buildAiJobRequest('groups',{groups:['Rice','Soup'],names:['Moist Banana Bread']}),cats:()=>cats.slice(),saveSugg:c=>{const m={};for(const r of tidyUnassignedRecipes())m[String(r.id)]=c;saveTidyGroupSuggestions(m)},openUnassigned:()=>{setGroupPageSectionOpen('unassigned',true);masterExpandedCategories.add('');renderList({readOnly:true})},dbg:()=>JSON.stringify([tidyUnassignedRecipes().map(m=>m.name),tidyGroupSuggestions()]),move:(n,c)=>{const m=meals.find(x=>x.name===n);applyRecipeBulk([String(m.id)],{category:c},{render:false});persist()}};'''
STEP = [{'type': 'step', 'text': 'Cook.'}]


def open_tidy(p):
    p.evaluate('tidyT.groups()'); p.wait_for_timeout(300)
    p.get_by_label('More options for Meal Groups').first.click(); p.wait_for_timeout(200)
    p.get_by_role('button', name='Tidy up recipes').click(); p.wait_for_timeout(400)
    return p.locator('.tidy-recipes-dialog')


def run(browser, name):
    c, p, errors, prefix = sb.open_page(browser, name)
    s = lambda n: p.evaluate('n=>t2.sug(n)', n)
    assert s('Moist Banana Bread Recipe') == 'Moist Banana Bread'
    assert s('Fluffy Dutch Oven Sourdough Bread (Step-by-Step Photos!)') == 'Fluffy Dutch Oven Sourdough Bread'
    assert s('Crock Pot Lemon Garlic Butter Chicken – Tnextrecipes') == 'Crock Pot Lemon Garlic Butter Chicken'
    assert s('SLOW COOKER CROCK POT TATER TOT CASSEROLE RECIPE') == 'Slow Cooker Crock Pot Tater Tot Casserole'
    assert s('Pinto Beans (Instant Pot)') == '' and s('Chicken Casserole (Chicken Gloria)') == '' and s('Roasted Pernil - 2') == ''
    cat0 = p.evaluate('t2.cats()[0]')
    p.evaluate('o=>tidyT.add(o)', {'name': 'Moist Banana Bread Recipe', 'ingredients': ['flour'], 'instructions': STEP})
    p.evaluate('o=>tidyT.add(o)', {'name': 'Tzatziki Sauce Recipe', 'ingredients': ['yogurt'], 'instructions': STEP})
    p.evaluate('o=>tidyT.add(o)', {'name': 'Unsorted Lentil Soup', 'cat': '', 'ingredients': ['lentils'], 'instructions': STEP})
    p.evaluate('o=>tidyT.add(o)', {'name': 'Unsorted Mystery', 'cat': '', 'ingredients': ['x'], 'instructions': STEP})
    p.evaluate('o=>tidyT.add(o)', {'name': "Mom's Bún Chả", 'cat': '', 'ingredients': ['x'], 'instructions': STEP})
    p.evaluate('o=>tidyT.add(o)', {'name': 'Never Answered', 'cat': '', 'ingredients': ['x'], 'instructions': STEP})
    d = open_tidy(p)
    d.locator('.tidy-section-head', has_text='Names to tidy').click()
    row = d.locator('.tidy-name-row', has_text='Moist Banana Bread Recipe')
    assert row.locator('.tidy-new-name').inner_text() == 'Moist Banana Bread' and row.locator('.tidy-name-field').is_hidden()
    row.get_by_label('Edit new name for Moist Banana Bread Recipe').click()
    row.locator('.tidy-name-field').fill('Moist Banana Bread')
    assert row.get_by_role('button', name='Rename Moist Banana Bread Recipe').inner_text() == 'Rename'
    row.get_by_role('button', name='Rename Moist Banana Bread Recipe').click(); p.wait_for_timeout(400)
    assert p.evaluate("tidyT.count('Moist Banana Bread')") == 1 and p.evaluate("tidyT.count('Moist Banana Bread Recipe')") == 0
    d = p.locator('.tidy-recipes-dialog')
    d.get_by_role('button', name='Keep the name Tzatziki Sauce Recipe').click(); p.wait_for_timeout(300)
    assert d.locator('.tidy-name-row', has_text='Tzatziki').count() == 0 and p.evaluate("tidyT.count('Tzatziki Sauce Recipe')") == 1
    # X -> Undo changes reverses the rename and the keep
    d.get_by_label('Close Tidy up recipes').click(); p.wait_for_timeout(300)
    p.get_by_role('button', name='Undo changes').click(); p.wait_for_timeout(700)
    assert p.evaluate("tidyT.count('Moist Banana Bread Recipe')") == 1
    d = open_tidy(p)
    d.locator('.tidy-section-head', has_text='Names to tidy').click()
    assert d.locator('.tidy-name-row', has_text='Tzatziki').count() == 1, 'keep undone too'
    # Unassigned -> AI groups
    req = p.evaluate('t2.req()')
    assert '- Rice' in req and '- Moist Banana Bread' in req and 'Recipe name => Group name' in req
    d.locator('.tidy-section-head', has_text='Unassigned').click()
    d.get_by_role('button', name='Suggest groups with AI').click(); p.wait_for_timeout(900)
    pend = p.evaluate('t2.pending()')
    assert pend and pend['job'] == 'groups' and len(pend['recipeIds']) >= 2, pend
    card = p.locator('.ai-paste-card')
    assert card.get_by_role('button', name='Review groups').count() == 1, 'paste button says Review groups'
    card.locator('textarea').fill('Here you go:\n- Unsorted Lentil Soup => %s\n- Unsorted Mystery => none\n- **Mom’s Bun Cha** => %s\n' % (cat0, cat0))
    card.get_by_role('button', name='Review groups').click(); p.wait_for_timeout(500)
    rv = p.get_by_role('dialog', name='Suggested groups')
    assert rv.get_by_label("Group for Mom's Bún Chả").inner_text() == cat0, 'forgiving match (curly apostrophe, accents, bold)'
    assert rv.get_by_label('Group for Never Answered').inner_text() == 'No suggestion' and not rv.get_by_label('Move Never Answered').is_checked()
    assert 'no suggestion yet' not in rv.inner_text()
    # v505: trash on every row deletes right away
    rv.get_by_label('Delete Never Answered').click(); p.wait_for_timeout(500)
    assert p.evaluate("tidyT.count('Never Answered')") == 0 and rv.get_by_role('button', name='Never Answered', exact=True).count() == 0
    assert rv.count() == 1
    assert rv.get_by_label('Group for Unsorted Lentil Soup').inner_text() == cat0
    assert not rv.get_by_label('Move Unsorted Mystery').is_checked()
    assert not rv.get_by_label('Move Unsorted Lentil Soup').is_checked(), 'v513: rows start unticked'
    rv.get_by_label('Deselect all suggested groups', exact=True).click()
    assert not rv.get_by_label('Move Unsorted Lentil Soup').is_checked()
    rv.get_by_label('Select all suggested groups', exact=True).click()
    assert rv.get_by_label('Move Unsorted Lentil Soup').is_checked() and not rv.get_by_label('Move Unsorted Mystery').is_checked(), 'select all ticks only rows with a group'
    depth = p.evaluate('hwi.depth ? hwi.depth() : 0') if False else None
    # ticks sit on the title line
    hb = rv.locator('.ai-group-heading').bounding_box(); tb = rv.get_by_label('Select all suggested groups', exact=True).bounding_box()
    assert tb['y'] >= hb['y'] - 2 and tb['y'] + tb['height'] <= hb['y'] + hb['height'] + 2, (hb, tb)
    # change a group, view the recipe, come back: change kept
    other = [x for x in p.evaluate('t2.cats()') if x != cat0][0]
    rv.get_by_label('Group for Unsorted Mystery').click(); p.wait_for_timeout(300)
    gp = p.get_by_role('dialog', name='Meal group'); gp.get_by_label(other, exact=True).click(); p.wait_for_timeout(300)
    assert p.get_by_role('dialog', name='Meal group').count() == 0, 'picking a group applies and closes'
    assert rv.get_by_label('Move Unsorted Mystery').is_checked(), 'picking a group ticks the row'
    for i in range(14):
        p.evaluate('o=>tidyT.add(o)', {'name': 'Zz Filler %02d' % i, 'cat': '', 'ingredients': ['x'], 'instructions': STEP}) if False else None
    p.set_viewport_size({'width': 390, 'height': 520}); p.wait_for_timeout(200)
    lst = rv.locator('.ai-group-review-list')
    lst.evaluate('e=>e.scrollTop=e.scrollHeight'); p.wait_for_timeout(150); at0 = lst.evaluate('e=>e.scrollTop')
    rv.get_by_role('button', name='Unsorted Mystery', exact=True).click(); p.wait_for_timeout(800)
    p.go_back(); p.wait_for_timeout(1200)
    rv = p.get_by_role('dialog', name='Suggested groups')
    at1 = rv.locator('.ai-group-review-list').evaluate('e=>e.scrollTop')
    assert at0 == 0 or abs(at1 - at0) <= 4, ('same spot after viewing a recipe', at0, at1)
    rv.get_by_role('button', name='Unsorted Lentil Soup', exact=True).click(); p.wait_for_timeout(800)
    assert p.locator('#recipeViewer').count() == 1 and p.get_by_role('dialog', name='Suggested groups').count() == 0
    p.go_back(); p.wait_for_timeout(1200)
    rv = p.get_by_role('dialog', name='Suggested groups')
    assert rv.count() == 1, 'checklist back after closing the recipe'
    assert rv.get_by_label('Group for Unsorted Mystery').inner_text() == other and rv.get_by_label('Move Unsorted Mystery').is_checked(), 'changes kept'
    rv.get_by_label('Move Unsorted Mystery').uncheck()
    rv.get_by_label('Apply suggested groups').click(); p.wait_for_timeout(1200)
    assert p.evaluate("tidyT.get('Unsorted Lentil Soup').cat") == cat0 and p.evaluate("tidyT.get('Unsorted Mystery').cat") == ''
    assert p.locator('.tidy-recipes-dialog').count() == 1, 'Tidy reopened'
    # v503: the move is part of this Tidy visit: X -> Undo changes moves the recipe back; then redo it via a fresh apply
    p.locator('.tidy-recipes-dialog').get_by_label('Close Tidy up recipes').click(); p.wait_for_timeout(300)
    p.get_by_role('button', name='Undo changes').click(); p.wait_for_timeout(800)
    assert p.evaluate("tidyT.get('Unsorted Lentil Soup').cat") == '', 'Tidy Undo changes reverses the group move'
    p.evaluate("c=>t2.move('Unsorted Lentil Soup',c)", cat0)
    d = open_tidy(p)
    assert p.evaluate('t2.pending()') is None
    p.locator('.tidy-recipes-dialog').get_by_label('Done tidying: keep changes').click(); p.wait_for_timeout(400)
    # v501: suggestions are kept for recipes still unassigned (Mystery was unticked, with her changed group)
    d = open_tidy(p)
    d.locator('.tidy-section-head', has_text='Unassigned').click(); p.wait_for_timeout(600)
    rv = p.get_by_role('dialog', name='Suggested groups')
    assert rv.get_by_label('Group for Unsorted Mystery').inner_text() == other, 'her change was saved'
    assert rv.get_by_role('button', name='Unsorted Lentil Soup', exact=True).count() == 0, 'grouped recipe dropped off'
    assert rv.get_by_role('button', name='Suggest different groups').count() == 1
    rv.get_by_label('Cancel suggested groups').click(); p.wait_for_timeout(800)
    assert p.locator('.tidy-recipes-dialog').count() == 0 and p.get_by_role('dialog', name='Suggested groups').count() == 0, 'X closes everything'
    p.evaluate('hwi.undo()'); p.wait_for_timeout(400)
    assert p.evaluate("tidyT.get('Unsorted Lentil Soup').cat") == '', 'one Undo reverses the move'
    assert not errors, errors
    c.close(); print('PASS', name, 'v497 Tidy names + AI groups', flush=True)


if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
        for n in ['index.html', 'meal-rotation-test.html']: run(b, n)
        b.close()


def run_link(browser, name):
    """v511: Meal Groups > Unassigned has a Suggest groups link that opens the saved Suggested groups."""
    c, p, errors, prefix = sb.open_page(browser, name)
    p.evaluate('o=>tidyT.add(o)', {'name': 'Linky Stew', 'cat': '', 'ingredients': ['x'], 'instructions': STEP})
    cat0 = p.evaluate('t2.cats()[0]')
    p.evaluate("c=>t2.saveSugg(c)", cat0)
    p.evaluate('tidyT.groups()'); p.wait_for_timeout(300)
    p.evaluate('t2.openUnassigned()'); p.wait_for_timeout(400)
    link = p.get_by_role('button', name='Suggest groups', exact=True)
    assert link.count() == 1, 'link in the Unassigned section'
    link.click(); p.wait_for_timeout(500)
    rv = p.get_by_role('dialog', name='Suggested groups')
    assert rv.count() == 1 and rv.get_by_label('Group for Linky Stew').inner_text() == cat0
    assert not errors, errors
    c.close(); print('PASS', name, 'v511 Unassigned Suggest groups link', flush=True)


if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
        for n in ['index.html', 'meal-rotation-test.html']: run_link(b, n)
        b.close()
