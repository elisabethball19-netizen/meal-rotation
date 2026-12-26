"""v722: S38 Change meal label on a scheduled meal; S39 Settings > Show labels on meal actions off = icons only, two rows of four.
Screenshots in /tmp/v722. Run: python3 tests/v722_icon_only_actions_browser.py"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402
OUT = Path('/tmp/v722'); OUT.mkdir(parents=True, exist_ok=True)
sb.fixture.HOOK += r'''window.ia={setup:()=>{const plan=mealPlans.find(p=>p.id===activePlanId)||mealPlans[0];const main=meals.find(m=>getDisplayedWeekdayMealsForPlan(plan).some(x=>x.meal.id===m.id&&x.linkedTo==null));const sd={id:id++,name:'Salsa Roja',cat:cats.find(c=>c!==cats[0])||cats[0],rotation:false,ingredients:['4 tomatoes'],instructions:[]};meals.push(sd);window.mainName=main.name;main.linkedMealIds=[sd.id];persist();showTop=true;allMealsActive=false;groceryTabActive=false;aiTabActive=false;render();return main.name},
 set:v=>{(typeof testStorage!=='undefined'?testStorage:localStorage).setItem(ACTION_LABELS_KEY,v);applyActionLabels()},labels:()=>actionLabelsOn()};'''


def run(browser, name):
    tag = name.split('.')[0]
    c, p, errors, prefix = sb.open_page(browser, name)
    ev = p.evaluate
    mname = ev('ia.setup()'); p.wait_for_timeout(700)
    card = p.locator('.plan-meal-card').filter(has_text='Salsa Roja').first
    card.locator('.plan-card-toggle, .plan-expand, button[aria-expanded]').first.evaluate('e=>e.click()'); p.wait_for_timeout(600)
    texts = card.locator('.shared-meal-action-grid').first.inner_text()
    assert 'Change meal' in texts and 'Choose meal' not in texts, ('S38: a scheduled meal says Change meal', texts)
    assert ev('ia.labels()') is True
    card.scroll_into_view_if_needed(); p.screenshot(path=str(OUT / (tag + '-labels-on.png')))
    rows_on = ev("(()=>{const b=[...document.querySelector('.plan-meal-card .shared-meal-action-grid').children];return new Set(b.map(x=>Math.round(x.getBoundingClientRect().top))).size})()")
    # S39: the Settings switch turns the labels off
    ev("ia.set('off')"); p.wait_for_timeout(300)
    assert ev('ia.labels()') is False
    grid = ev("(()=>{const g=document.querySelector('.plan-meal-card .shared-meal-action-grid'),b=[...g.children].filter(x=>x.offsetParent);return {n:b.length,rows:new Set(b.map(x=>Math.round(x.getBoundingClientRect().top))).size,labelShown:b.some(x=>[...x.querySelectorAll('span')].some(s=>s.offsetParent&&s.textContent.trim())),named:b.every(x=>(x.getAttribute('aria-label')||x.title||'').length>2),w:Math.round(document.documentElement.scrollWidth),vw:innerWidth}})()")
    print(tag, 'rows on:', rows_on, 'icons only:', grid)
    assert grid['rows'] == 2 and grid['n'] == 9, grid
    order = ev("[...document.querySelector('.plan-meal-card .shared-meal-action-grid').children].map(b=>(b.getAttribute('aria-label')||'').split(':')[0])")
    print(tag, order)
    shuf = ev("(()=>{const b=[...document.querySelector('.plan-meal-card .shared-meal-action-grid').children].find(x=>/^Change meal/.test(x.getAttribute('aria-label')||''));return !!b&&b.innerHTML.includes('c4 0 6.5 12')})()")
    assert shuf, 'v726: Change meal uses the shuffle icon'
    assert [o.split(' ')[0] for o in order[:7]] == ['Open','Edit','Change','Groceries','Ask','Empty','Scale'], order  # v824: current names (Groceries, Empty day)
    assert not grid['labelShown'], 'no label text shown'
    pitch = ev("(()=>{const b=[...document.querySelector('.plan-meal-card .shared-meal-action-grid').children].filter(x=>x.offsetParent);return Math.round(b[4].getBoundingClientRect().top-b[0].getBoundingClientRect().top)})()")
    print(tag, 'row pitch', pitch)
    assert pitch <= 38, ('icon rows closer together', pitch)
    assert grid['named'], 'every icon keeps an accessible name'
    assert grid['w'] <= grid['vw'] + 1, 'no sideways overflow'
    p.locator('.plan-meal-card').filter(has_text='Salsa Roja').first.scroll_into_view_if_needed(); p.screenshot(path=str(OUT / (tag + '-labels-off.png')))
    # the side card too
    row = p.locator('.inline-side-row', has_text='Salsa Roja').first
    row.locator('.side-arrow-toggle').evaluate('e=>e.click()'); p.wait_for_timeout(500)
    row = p.locator('.inline-side-row', has_text='Salsa Roja').first
    side = ev("(()=>{const g=document.querySelector('.inline-side-body .side-action-grid'),b=[...g.children].filter(x=>x.offsetParent);return {n:b.length,rows:new Set(b.map(x=>Math.round(x.getBoundingClientRect().top))).size,label:b.some(x=>[...x.querySelectorAll('span')].some(s=>s.offsetParent&&s.textContent.trim()))}})()")
    print(tag, 'side card:', side)
    assert side['rows'] == 2 and not side['label'], side
    cx = ev("(()=>{const b=[...document.querySelectorAll('.inline-side-body .side-action-grid>button')].filter(x=>x.offsetParent).map(x=>{const r=x.querySelector('svg').getBoundingClientRect();return Math.round(r.left+r.width/2)});const k=b.length>6?4:3;/* v826 (S188): 7 icons sit in rows of four */return [b.slice(0,k),b.slice(k)]})()")
    assert all(abs(a-b)<=1 for a,b in zip(*cx)), ('side icon rows line up', cx)
    row.scroll_into_view_if_needed(); p.screenshot(path=str(OUT / (tag + '-side-icons.png')))
    # on again
    ev("ia.set('on')"); p.wait_for_timeout(300)
    assert 'Edit recipe' in p.locator('.plan-meal-card').filter(has_text='Salsa Roja').first.locator('.shared-meal-action-grid').first.inner_text()
    assert not errors, errors
    c.close()


with sync_playwright() as pw:
    b = pw.chromium.launch()
    for n in ('index.html', 'meal-rotation-test.html'):
        run(b, n)
    b.close()
print('PASS v722')
