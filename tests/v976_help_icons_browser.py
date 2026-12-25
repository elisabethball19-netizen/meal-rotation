"""v976 (S278): Meals help lists each button with its icon. Both app files at 360px and 320px: each icon is the same drawing as the real button's; the bottom-bar rows match
the bar (Menu and Ask AI only when it has them); Ask AI off explains how to turn it on; the other pages' help still opens; nothing sticks out sideways; Back and X close it.
Run: python3 tests/v976_help_icons_browser.py [index.html|meal-rotation-test.html] (shots in /tmp/v976)"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
sb.fixture.HOOK += "window.h976={x:src=>eval(src)};"
OUT = Path('/tmp/v976'); OUT.mkdir(exist_ok=True)
SHAPE = "s=>[...s.querySelectorAll('path,rect,circle')].map(e=>e.outerHTML.replace(/ (xmlns|stroke-linecap)=\"[^\"]*\"/g,'')).join('')"


def run(browser, name):
    app = name.split('.')[0]
    c, p, errors, _ = sb.open_page(browser, name); p.set_viewport_size({'width': 360, 'height': 740}); p.set_default_timeout(5000); p.on('pageerror', lambda e: errors.append(str(e)))
    x = lambda src: p.evaluate('s=>h976.x(s)', src); wait = p.wait_for_timeout
    box = p.locator('[role=dialog]').last
    rows = lambda: p.evaluate("(()=>{const shape=" + SHAPE + ";return Object.fromEntries([...document.querySelectorAll('.help-icon-row')].map((r,i)=>[i+'|'+r.querySelector('b').textContent,shape(r.querySelector('svg'))]))})()")
    bar = lambda: p.evaluate("(()=>{const shape=" + SHAPE + ";return [...document.querySelectorAll('#mealBottomNav [data-destination]')].map(b=>[b.title,shape(b.querySelector('svg'))])})()")
    def page(key): x("showTop=" + str(key != 'groups').lower() + ";groceryTabActive=" + str(key == 'grocery').lower() + ";aiTabActive=" + str(key == 'ai').lower() + ";allMealsActive=" + str(key == 'all').lower() + ";render()"); wait(200)
    def close(): p.locator('[aria-label=Close]').last.click(); wait(200); assert p.locator('.help-heading').count() == 0
    for ai, tabs in ((True, True), (False, False), (True, False)):
        p.evaluate("([t,v])=>h976.x(t+\".setItem(AI_FEATURES_KEY,'\"+v+\"')\")", ['testStorage' if 'test' in name else 'localStorage', 'on' if ai else 'off'])
        x("showMealPlanTabs=" + str(tabs).lower() + ";if(mealPlans.length<2)mealPlans.push({...JSON.parse(JSON.stringify(mealPlans[0])),id:'h976',name:'Lunch'});expandedPlanCards.clear();0"); page('top')
        p.locator('.meal-actions-toggle:visible').first.click(); wait(400)
        real = dict(p.evaluate("(()=>{const shape=" + SHAPE + ";return [...document.querySelectorAll('.plan-card-expanded .meal-inline-action')].map(b=>[b.textContent.trim().replace('Unfavorite','Favorite'),shape(b.querySelector('svg'))])})()"))
        real['Sides'] = p.evaluate("(" + SHAPE + ")(document.querySelector('.plan-card-expanded [aria-label=\"Add side\"] svg'))")
        p.locator('#help').click(); wait(200)
        got = [(k.split('|')[1], v) for k, v in rows().items()]; nav = bar(); meal, low = got[:-len(nav)], got[-len(nav):]
        assert low == [tuple(b) for b in nav], (low, nav)
        assert ('Menu' in dict(low)) == tabs and ('Ask AI' in dict(low)) == ai and ('Ask AI' in dict(meal)) == ai
        assert set(dict(meal)) == set(real), (set(dict(meal)), set(real))
        for k, v in meal: assert v == real[k], (k, v, real[k])
        text = box.inner_text(); assert ('Turn on Show Ask AI' in text) == (not ai) and ('Hold a tab' in text) == tabs and 'What you’re having each day, this week and next.' in text and 'chevron' not in text
        for width in (360, 320):
            p.set_viewport_size({'width': width, 'height': 740}); wait(100)
            assert p.evaluate("(()=>{const c=document.querySelector('.help-heading').parentElement;return c.scrollWidth<=c.clientWidth&&[...c.querySelectorAll('.help-icon-row')].every(r=>r.querySelector('svg').getBoundingClientRect().width===22)})()"), width
        p.set_viewport_size({'width': 360, 'height': 740})
        if ai and tabs:
            for n, h in enumerate(('Tap a meal', 'Tap a day', 'Settings')):
                p.evaluate("t=>{const c=document.querySelector('.help-heading').parentElement,h=[...c.querySelectorAll('.help-heading')].find(e=>e.textContent===t);c.scrollTop+=h.getBoundingClientRect().top-c.getBoundingClientRect().top-10}", h); wait(100); p.screenshot(path=OUT / f'{app}-{n}.png')
        close()
    for key, head in (('all', 'Meals help'), ('groups', 'Meal Groups help'), ('grocery', 'Groceries help'), ('ai', 'Ask AI help')):
        if key == 'all': x("showMealPlanTabs=true;0")
        page(key); p.locator('#help').click(); wait(200); assert head in box.inner_text()
        if key != 'all': assert p.locator('.help-icon-row').count() == 0
        p.screenshot(path=OUT / f'{app}-{key}.png'); close()
    page('top'); p.locator('#help').click(); wait(200); p.go_back(); wait(400); assert p.locator('.help-heading').count() == 0
    assert not errors, errors; c.close(); print(name, 'ok')


with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path='/opt/pw-browsers/chromium')
    for f in sys.argv[1:] or ['index.html', 'meal-rotation-test.html']: run(b, f)
    b.close()
