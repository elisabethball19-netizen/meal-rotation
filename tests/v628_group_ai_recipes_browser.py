"""v628: Create AI recipes for <group> on an open Meal Groups card. Screenshots in /tmp/v628. Run: python3 tests/v628_group_ai_recipes_browser.py"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402
OUT = Path('/tmp/v628'); OUT.mkdir(parents=True, exist_ok=True)
sb.fixture.HOOK += r'''window.v8={
 seed:cat=>{localStorage.setItem(AI_FEATURES_KEY,'on');if(typeof testStorage!=='undefined')testStorage.setItem(AI_FEATURES_KEY,'on');
  const s=aiSuggestState();s.current=null;s.queue=[{name:'Zesty Lime Chicken',aiGroup:cat,aiWhy:'Bright and quick.',servings:4,prep:10,cook:20,ingredients:['1 lb chicken'],instructions:[{type:'step',text:'Cook.'}]},{name:'Other Group Idea',aiGroup:'Nowhere',ingredients:[],instructions:[]}];saveAiSuggestState(s);
  setAiPending(null);window.__opened=[];window.open=u=>{window.__opened.push(String(u));return null};openMasterCategories(cat)},
 has:n=>meals.some(m=>m.name===n&&m.cat===''||m.name===n),
 where:n=>{const m=meals.find(x=>x.name===n);return m?[m.cat,m.rotation,m.recipeStatus||null,Object.keys(m).filter(k=>/group|cat/i.test(k)).map(k=>k+'='+JSON.stringify(m[k]))]:null},
 queue:()=>aiSuggestState().queue.map(x=>x.name),
 clear:c=>{const s=aiSuggestState();s.queue=[];s.current=null;saveAiSuggestState(s);setAiPending(null);openMasterCategories(c)},
 pend:()=>aiPending()?.job||null,
 cat:()=>cats[0]};'''


def run(browser, name):
    tag = name.split('.')[0]
    c, p, errors, prefix = sb.open_page(browser, name)
    ev = p.evaluate
    cat = ev('v8.cat()')
    ev('c=>v8.seed(c)', cat); p.wait_for_timeout(900)
    link = p.locator('.group-ai-ideas-toggle')
    assert link.count() == 1 and link.inner_text().strip() == 'Create AI recipes for ' + cat, link.all_inner_texts()
    assert p.locator('.group-ai-idea').count() == 0, 'closed first'
    link.click(); p.wait_for_timeout(500)
    ideas = p.locator('.group-ai-idea')
    assert ideas.count() == 1 and 'Zesty Lime Chicken' in ideas.first.inner_text() and 'Bright and quick.' in ideas.first.inner_text(), ideas.all_inner_texts()
    assert p.locator('.group-ai-more').inner_text().strip() == 'Get more from AI'
    p.locator('.group-ai-ideas').first.scroll_into_view_if_needed(); p.screenshot(path=str(OUT / (tag + '-ideas.png')))
    p.locator('.group-ai-more').click(); p.wait_for_timeout(600)
    assert ev('v8.pend()') == 'suggest'
    ideas.first.click(); p.wait_for_timeout(700)
    assert ev('n=>v8.has(n)', 'Zesty Lime Chicken'), 'saved'
    assert ev('n=>v8.where(n)', 'Zesty Lime Chicken')[0] == cat, ev('n=>v8.where(n)', 'Zesty Lime Chicken')
    q = ev('v8.queue()'); assert 'Zesty Lime Chicken' not in q and 'Other Group Idea' in q, q
    # empty state: just the button, no 'waiting' text
    ev('c=>v8.clear(c)', cat); p.wait_for_timeout(700)
    if not p.locator('.group-ai-more').count(): p.locator('.group-ai-ideas-toggle').click(); p.wait_for_timeout(400)
    assert p.locator('.group-ai-more').inner_text().strip() == 'Ask AI for ' + cat + ' recipes' and 'waiting' not in p.locator('.group-ai-ideas').inner_text()
    p.locator('.group-ai-more').click(); p.wait_for_timeout(500); assert ev('v8.pend()') == 'suggest'
    assert not errors, errors
    print('PASS', name, 'v628 group ai recipes')


with sync_playwright() as pw:
    b = pw.chromium.launch()
    for n in ('index.html', 'meal-rotation-test.html'):
        run(b, n)
    b.close()
