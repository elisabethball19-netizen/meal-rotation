"""v728 batch 1: S48 locked title bar, S44 icon order, S45 closed linked recipe stays closed for the day, S46 paused side never auto-opens."""
import sys, json
from datetime import datetime, timezone
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402
sb.fixture.HOOK += '''window.h728={link:()=>{const ms=meals.filter(x=>(x.ingredients||[]).length>1),m=ms[0],o=meals.find(x=>x!==m);m.linkedMealIds=[o.id];m.notes='A note';m.labels=['A'];delete m.needsTweaking;localStorage.removeItem('mealRotationClosedLinkedTabsV1');return JSON.stringify([m.id,o.id])},open:()=>{const m=meals.find(x=>(x.ingredients||[]).length>1);openSavedMealRecipe(m)},tabs:()=>recipeViewer?recipeViewer.tabs.length:-1,closeLinked:()=>{const t=recipeViewer.tabs.find(t=>t!==recipeViewer.anchorTab);closeLinkedRecipeTab(t)},closeViewer:()=>closeRecipeViewer(),pause:(a,b,on)=>setLinkSometimes(a,b,on),longify:()=>{const m=meals.find(x=>(x.ingredients||[]).length>1);for(let i=0;i<30;i++)m.ingredients.push(i+' cups extra ingredient line '+i);}};'''


def run(b, name):
    tag = name.split('.')[0]
    c, p, errors, prefix = sb.open_page(b, name)
    p.set_viewport_size({'width': 360, 'height': 740}); p.wait_for_timeout(400)
    ids = json.loads(p.evaluate('h728.link()')); parent, child = ids
    p.evaluate('h728.longify()')
    p.evaluate('h728.open()'); p.wait_for_timeout(900)
    # make sure we are in the full (non split) view
    if p.evaluate("document.getElementById('recipeViewer').classList.contains('recipe-split')"):
        p.locator('.recipe-view-mode').evaluate('e=>e.click()'); p.wait_for_timeout(700)
    assert p.evaluate('h728.tabs()') == 2, 'linked recipe opens with its parent'
    # S44 icon order
    p.evaluate("document.querySelector('#recipeViewer .recipe-more').click()"); p.wait_for_timeout(300); labels = p.locator('.recipe-options-sheet .more-option-label').all_inner_texts(); p.evaluate("document.querySelector('.recipe-options-sheet [aria-label^=Close]').click()"); p.wait_for_timeout(400)
    print(tag, 'rows:', labels)
    assert labels[:2] == ['Edit recipe', 'Scale recipe'] and [x for x in labels if x != 'Show tips'][-5:] == ['Share recipe', 'Print recipe', 'Schedule recipe', 'Rating', 'See what this page does'], labels  # v1069 (S329): the three dots
    # S48 bar stays locked while the page scrolls
    p.evaluate("document.getElementById('recipeViewer').scrollTop=700"); p.wait_for_timeout(400)
    st = p.evaluate("(()=>{const bar=document.querySelector('#recipeViewer .recipe-viewer-bar').getBoundingClientRect(),tabs=document.querySelector('#recipeViewer .recipe-tab-strip').getBoundingClientRect();return {scroll:document.getElementById('recipeViewer').scrollTop,barTop:bar.top,barBottom:bar.bottom,tabsTop:tabs.top}})()")
    print(tag, 'scrolled:', st)
    assert st['scroll'] > 100, st
    assert abs(st['barTop']) <= 1.5, st
    assert abs(st['tabsTop'] - st['barBottom']) <= 2, st
    p.screenshot(path='/tmp/v728-locked-%s.png' % tag)
    p.evaluate("document.getElementById('recipeViewer').scrollTop=0"); p.locator('.recipe-collapse-toggle:visible').first.evaluate('e=>e.click()'); p.wait_for_timeout(600)
    p.screenshot(path='/tmp/v728-icons-%s.png' % tag)
    # S45 close the linked tab, reopen the same day: stays closed
    p.evaluate('h728.closeLinked()'); p.wait_for_timeout(300)
    assert p.evaluate('h728.tabs()') == 1
    p.evaluate('h728.closeViewer()'); p.wait_for_timeout(500)
    p.evaluate('h728.open()'); p.wait_for_timeout(800)
    assert p.evaluate('h728.tabs()') == 1, 'closed linked recipe stays closed the same day'
    p.evaluate('h728.closeViewer()'); p.wait_for_timeout(500)
    # next day: it opens again
    p.clock.set_fixed_time(datetime(2026, 11, 17, 20, tzinfo=timezone.utc))
    p.evaluate('h728.open()'); p.wait_for_timeout(800)
    assert p.evaluate('h728.tabs()') == 2, 'linked recipe opens again the next day'
    p.evaluate('h728.closeViewer()'); p.wait_for_timeout(500)
    # S46 paused side never auto-opens
    p.evaluate('h728.pause(%s,%s,true)' % (json.dumps(parent), json.dumps(child)))
    p.evaluate('h728.open()'); p.wait_for_timeout(800)
    assert p.evaluate('h728.tabs()') == 1, 'paused side does not auto-open'
    p.evaluate('h728.closeViewer()'); p.wait_for_timeout(500)
    p.evaluate('h728.pause(%s,%s,false)' % (json.dumps(parent), json.dumps(child)))
    p.evaluate('h728.open()'); p.wait_for_timeout(800)
    assert p.evaluate('h728.tabs()') == 2, 'resumed side opens again'
    real = [e for e in errors if 'Failed to load resource' not in e]; assert not real, real
    c.close(); print('PASS', name, flush=True)


with sync_playwright() as pw:
    b = pw.chromium.launch()
    for n in ['index.html', 'meal-rotation-test.html']:
        run(b, n)
    b.close()
