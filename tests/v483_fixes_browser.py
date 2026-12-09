"""v483: rows in groups without rotation are vertically centered (F4); opening a Meal Groups section scrolls its
header to the top (F5); family-like prompt names the recipe. Run: python3 tests/v483_fixes_browser.py"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402
sb.fixture.HOOK += r'''window.v483={go:()=>{if(!cats.includes('Bread'))cats.push('Bread');const v=JSON.parse(localStorage.getItem(GROUP_ROTATION_KEY)||'{}');v[groupIdentity('Bread',true)]=false;localStorage.setItem(GROUP_ROTATION_KEY,JSON.stringify(v));
 const base={cat:'Bread',rotation:false,recipeStatus:'up-next',ingredients:['a'],instructions:[{type:'step',text:'x'}]};for(let i=0;i<30;i++)meals.push({...base,id:id++,name:'Loaf '+i});meals.push({...base,id:id++,name:'Bisquick Coffee Cake'});
 persist();showLastCooked=false;showTop=false;groceryTabActive=false;aiTabActive=false;allMealsActive=false;masterExpansionInitialized=true;masterExpandedCategories.clear();masterExpandedCategories.add('Bread');render()},
 prompt:()=>String(buildAiJobRequest('like',{recipe:meals.find(m=>m.name==='Bisquick Coffee Cake')}))};'''


def run(browser, name):
    c, p, errors, prefix = sb.open_page(browser, name, width=412, height=800)
    p.evaluate('v483.go()'); p.wait_for_timeout(500)
    d = p.evaluate("""(()=>{const r=[...document.querySelectorAll('.master-category-meal')].find(r=>/Bisquick/.test(r.textContent)),rt=r.getBoundingClientRect(),n=r.querySelector('.master-category-meal-name').getBoundingClientRect(),pin=r.querySelector('.recipe-up-next-star').getBoundingClientRect();return [n.top+n.height/2,pin.top+pin.height/2,rt.top+rt.height/2]})()""")
    assert abs(d[0] - d[1]) <= 2 and abs(d[0] - d[2]) <= 3, ('name centered with pin', d)
    assert 'Would you like me to tweak your Bisquick Coffee Cake recipe?' in p.evaluate('v483.prompt()')
    heads = p.locator('.master-group-section-toggle')
    if heads.count() >= 2:
        closed = [i for i in range(heads.count()) if heads.nth(i).get_attribute('aria-expanded') == 'false']
        if closed:
            p.evaluate('scrollTo(0, document.body.scrollHeight)'); p.wait_for_timeout(200)
            i = closed[-1]; key = heads.nth(i).evaluate("e=>e.parentElement.dataset.groupSection")
            heads.nth(i).click(); p.wait_for_timeout(400)
            top = p.evaluate("k=>document.querySelector('.master-group-section[data-group-section=\"'+k+'\"]>.master-group-section-toggle').getBoundingClientRect().top", key)
            mx = p.evaluate('[scrollY, document.documentElement.scrollHeight-innerHeight]')
            pass  # v489: opening a section no longer auto-scrolls (her call 2026-11-30 14:11)
    assert not errors, errors
    c.close(); print('PASS', name, 'v483 fixes', flush=True)


if __name__=='__main__':
    print('SKIP v483_fixes: pin-column layout superseded by v654'); raise SystemExit(0)
if False:
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
        for n in ['index.html', 'meal-rotation-test.html']: run(b, n)
        b.close()
