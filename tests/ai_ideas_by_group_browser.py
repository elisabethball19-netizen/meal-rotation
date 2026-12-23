"""v521: recipe ideas go around the weekly groups of the current plan (page order): the request asks for one idea per
weekly group with a "Group:" line; ideas show one group after another; Save/Pin/Try put the idea in its group.
Run: python3 -m http.server 8765 (repo root), then python3 tests/ai_ideas_by_group_browser.py"""
import asyncio, os
from playwright.async_api import async_playwright

BASE = os.environ.get('BASE', 'http://localhost:8765')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
END = 'showAppMessage(builtinSidesMigrationNotice),0);})();'

def recipe(title, group, ing):
    return (f"Title: {title}\nGroup: {group}\nWhy: Fits you.\nPrep time: 15 minutes\nCook time: 25 minutes\nServings: 4\nIngredients\n"
            + "\n".join(f"{x} [1]" for x in ing) + "\nInstructions\n1. Cook everything together until done.\n2. Serve hot.\n\n")
# Out of order on purpose; Mains/Soup are weekly, Sides is not.
ANSWER = (recipe('Miso Soup Bowl', 'soup', ['1 cup miso']) + recipe('Pan Chicken', 'Mains', ['1 lb chicken'])
          + recipe('Lentil Stew', 'Soup', ['1 cup lentils']) + recipe('Steak Night', 'Mains', ['1 lb steak']))

async def check(page_name, browser):
    pg = await browser.new_page(viewport={'width': 390, 'height': 844})
    errors = []
    pg.on('pageerror', lambda e: errors.append(str(e)))
    closure = page_name == 'meal-rotation-test.html'
    if closure:
        src = open(os.path.join(ROOT, page_name), encoding='utf-8').read()
        assert src.count(END) == 1
        src = src.replace(END, 'showAppMessage(builtinSidesMigrationNotice),0);window.__t=c=>eval(c);})();')
        await pg.route(f'**/{page_name}', lambda r: r.fulfill(status=200, content_type='text/html', body=src))
    async def ev(js, arg=None):
        if closure:
            return await pg.evaluate('([c,a])=>window.__t("("+c+")")(a)', [js, arg])
        return await pg.evaluate(js, arg)
    await pg.goto(f'{BASE}/{page_name}'); await pg.wait_for_timeout(1200)
    if await pg.locator('[aria-label="Dismiss startup prompt"]').count():
        await pg.locator('[aria-label="Dismiss startup prompt"]').click()
    await ev("""()=>{localStorage.setItem(AI_FEATURES_KEY,'on');localStorage.removeItem(AI_SUGGEST_KEY);setAiPending(null);
      window.__opened=[];window.open=u=>{window.__opened.push(String(u));return null};
      cats=['Sides','Mains','Soup'];weekdayCategories={Monday:['Mains'],Tuesday:['Soup'],Wednesday:['Mains']};
      meals=[{id:1,cat:'Mains',name:'Thai Garlic Pork',rotation:true,ingredients:['1 lb pork'],instructions:[{type:'step',text:'Cook.'}]}];id=2;persist();
      showTop=true;allMealsActive=false;groceryTabActive=false;aiTabActive=true;editId=null;render()}""")
    await pg.wait_for_timeout(500)
    assert await ev('()=>aiWeeklyGroups()') == ['Mains', 'Soup']
    head = pg.locator('[data-ai-card="idea"] .ai-job-card-head')
    async def open_idea():
        if not await pg.locator('[data-ai-card="idea"].open').count():
            await head.click(); await pg.wait_for_timeout(300)
    async def choose(value):
        await open_idea()
        await pg.locator(f'.ai-suggest-option input[value="{value}"]').check(); await pg.wait_for_timeout(100)
        await pg.locator('.ai-suggest-ok').click(); await pg.wait_for_timeout(600)
    await open_idea()
    await pg.locator('.ai-suggest-refill', has_text='Get more recipes').click(); await pg.wait_for_timeout(400)
    dlg = pg.get_by_role('dialog', name='Groups for ideas')
    t = await dlg.inner_text()
    t = t.lower(); assert t.index('weekly meal groups') < t.index('mains') < t.index('other meal groups') < t.index('sides'), t
    assert await dlg.locator('label', has_text='Mains').locator('input').is_checked() and not await dlg.locator('label', has_text='Sides').locator('input').is_checked()
    await dlg.get_by_label('Send to AI').click(); await pg.wait_for_timeout(500)
    assert await ev('()=>aiPending()?.job') == 'suggest'
    req = await ev("()=>{const g=aiWeeklyGroups().map(c=>({name:c,examples:meals.filter(m=>m.cat===c&&m.rotation).map(m=>m.name).join(', ')}));return buildAiJobRequest('suggest',{groups:g})}")
    assert 'ONE new dinner recipe for EACH' in req and '- Mains (like Thai Garlic Pork)' in req and '- Soup' in req and '"Group: "' in req and 'Sides' not in req.split('Our')[0], req[:500]
    await pg.locator('.ai-paste-card textarea').fill(ANSWER)
    await pg.locator('.ai-paste-card button', has_text='Review recipe').click(); await pg.wait_for_timeout(600)
    st = await ev("()=>{const s=aiSuggestState();return {cur:s.current?.name,g:s.current?.aiGroup,q:s.queue.map(x=>x.name+'/'+x.aiGroup)}}")
    assert st['cur'] == 'Pan Chicken' and st['g'] == 'Mains', st  # Mains comes first in page order
    await open_idea()
    card = pg.locator('.ai-suggest-card')
    t = await card.inner_text()
    assert 'For Mains' in t and 'Save to Mains' in t and 'Pin to the top of Mains' in t and 'Group:' not in t, t
    await choose('save')
    m = await ev("()=>{const m=meals.find(x=>x.name==='Pan Chicken');return m&&{cat:m.cat,rot:!!m.rotation}}")
    assert m == {'cat': 'Mains', 'rot': False}, m
    cur = await ev("()=>aiSuggestState().current")
    assert cur['aiGroup'] == 'Soup', cur  # next group comes round
    await choose('later')
    cur = await ev("()=>aiSuggestState().current")
    assert cur['aiGroup'] == 'Mains' and cur['name'] == 'Steak Night', cur
    await choose('pin')
    m = await ev("()=>{const m=meals.find(x=>x.name==='Steak Night');return m&&{cat:m.cat,star:!!m.upNextStar}}")
    assert m == {'cat': 'Mains', 'star': True}, m
    cur = await ev("()=>aiSuggestState().current")
    assert cur['aiGroup'] == 'Soup', cur
    # v522: Change the groups any time from the card (Ideas for: ... · Change)
    await open_idea()
    assert 'Ideas for: Mains, Soup' in await card.inner_text()
    await pg.locator('.ai-idea-groups-change').click(); await pg.wait_for_timeout(300)
    dlg = pg.get_by_role('dialog', name='Groups for ideas')
    await dlg.locator('label', has_text='Mains').locator('input').uncheck()
    await dlg.locator('label', has_text='Sides').locator('input').check()
    await dlg.get_by_label('Save groups for ideas').click(); await pg.wait_for_timeout(400)
    assert await ev('()=>aiIdeaGroups()') == ['Sides', 'Soup'], await ev('()=>aiIdeaGroups()')
    await open_idea()
    assert 'Ideas for: Sides, Soup' in await card.inner_text()
    await pg.reload(); await pg.wait_for_timeout(1200)
    assert not errors, errors
    await pg.close(); print('PASS', page_name, 'recipe ideas by group', flush=True)

async def main():
    async with async_playwright() as pw:
        b = await pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
        for n in ['index.html', 'meal-rotation-test.html']:
            await check(n, b)
        await b.close()
asyncio.run(main())
