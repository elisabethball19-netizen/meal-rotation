"""v731 S43 side card scroll (setup from v722). v722: S38 Change meal label on a scheduled meal; S39 Settings > Show labels on meal actions off = icons only, two rows of four.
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
    cdp = p.context.new_cdp_session(p)
    cdp.send('Emulation.setDeviceMetricsOverride', {'width': 360, 'height': 600, 'deviceScaleFactor': 2, 'mobile': True})
    p.wait_for_timeout(300)
    arrows = p.locator('.side-arrow-toggle:visible')
    print(tag, 'side toggles', arrows.count())
    assert arrows.count() >= 1
    t = arrows.first; t.evaluate("e=>e.scrollIntoView({block:'end'})"); p.wait_for_timeout(300)
    t.evaluate('e=>e.click()'); p.wait_for_timeout(1200)
    m = ev("(()=>{const r=document.querySelector('.inline-side-row[data-side-id]'),nav=document.querySelector('.bottom-nav,nav,#bottomNav'),b=r.getBoundingClientRect(),n=nav?nav.getBoundingClientRect():{top:innerHeight};return {bottom:b.bottom,navTop:n.top,top:b.top}})()")
    print(tag, 'scroll', ev('[document.scrollingElement.scrollTop,document.scrollingElement.scrollHeight,innerHeight,document.querySelectorAll(".inline-side-row[data-side-id]").length]'))
    print(tag, 'side row', m); assert m['top'] >= 0 and m['bottom'] <= m['navTop'] + 1, m
    p.screenshot(path='/tmp/v731-side-%s.png' % tag)
    assert not [e for e in errors if 'Failed to load resource' not in e], errors
    c.close(); print('PASS', name, flush=True)


with sync_playwright() as pw:
    b = pw.chromium.launch()
    for n in ['index.html', 'meal-rotation-test.html']:
        run(b, n)
    b.close()
