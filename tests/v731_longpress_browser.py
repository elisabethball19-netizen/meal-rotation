"""v731 S40 long-press name (setup from v722). v722: S38 Change meal label on a scheduled meal; S39 Settings > Show labels on meal actions off = icons only, two rows of four.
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
    ev("ia.set('off')"); p.wait_for_timeout(300)
    cdp = p.context.new_cdp_session(p)
    cdp.send('Emulation.setDeviceMetricsOverride', {'width': 360, 'height': 700, 'deviceScaleFactor': 3, 'mobile': True})
    cdp.send('Emulation.setTouchEmulationEnabled', {'enabled': True, 'maxTouchPoints': 5})
    card.scroll_into_view_if_needed(); p.wait_for_timeout(300)
    btn = card.locator('.shared-meal-action-grid button:visible').first
    label = btn.evaluate("e=>(e.querySelector(':scope>span')?.textContent||e.getAttribute('aria-label')||'').trim()")
    r = btn.bounding_box(); x, y = r['x'] + r['width'] / 2, r['y'] + r['height'] / 2
    ev("window.__clicks=0;document.addEventListener('click',e=>{if(e.target.closest('.shared-meal-action-grid>button'))window.__clicks++},false)")
    def touch(kind): cdp.send('Input.dispatchTouchEvent', {'type': kind, 'touchPoints': [] if kind in ('touchEnd', 'touchCancel') else [{'x': x, 'y': y, 'id': 0}]})
    touch('touchStart'); p.wait_for_timeout(750)
    toast = ev("document.getElementById('aiToast')?.textContent") == label
    touch('touchEnd'); p.wait_for_timeout(400)
    print(tag, 'long-press', label, 'toast', toast, 'clicks', ev('window.__clicks'))
    assert toast, 'name shown on hold'
    assert ev('window.__clicks') == 0, 'release after a hold must not run the action'
    assert not [e for e in errors if 'Failed to load resource' not in e], errors
    c.close(); print('PASS', name, flush=True)


with sync_playwright() as pw:
    b = pw.chromium.launch()
    for n in ['index.html', 'meal-rotation-test.html']:
        run(b, n)
    b.close()
