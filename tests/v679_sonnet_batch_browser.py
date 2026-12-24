"""v679: idle return to Meals, back arrow closes pop-up menus, bottom sheets, timer choice label.
Run: python3 tests/v679_sonnet_batch_browser.py
"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402

sb.fixture.HOOK += '''window.h79={store:(k,v)=>(typeof testStorage!=='undefined'?testStorage:localStorage).setItem(k,v),label:(t,d)=>{const r=cookingDurationChoice(t,d);return r.time+' · '+r.words},idle:()=>returnToMealsAfterIdle(),view:()=>[showTop,groceryTabActive,allMealsActive,aiTabActive],graw:()=>{showTop=true;allMealsActive=false;groceryTabActive=true;render()},meals:()=>{showTop=true;allMealsActive=false;groceryTabActive=false;aiTabActive=false;render()}};'''


def run(browser, name):
    c, p, errors, prefix = sb.open_page(browser, name)
    # timer label
    lab = p.evaluate("""()=>{const t='Take the lid off and grill 3–4 minutes without touching it. Flip and grill 2–4 minutes until 125–130°F.';
      return ['3–4 minutes','2–4 minutes'].map(a=>{const s=t.indexOf(a);return h79.label(t,{label:a,start:s,end:s+a.length})})}""")
    assert lab == ['3–4 min · Take the lid off and grill without touching it', '2–4 min · Flip and grill until 125–130°F'], lab
    # idle return: Groceries tab after 2h away -> Meals tab; after 10 min -> stays
    p.evaluate("h79.graw()"); p.wait_for_timeout(300)
    p.evaluate("h79.store('mrLastActiveV1',String(Date.now()-10*60*1000))")
    assert p.evaluate("h79.idle()") is False and p.evaluate("h79.view()[1]")
    p.evaluate("h79.store('mrLastActiveV1',String(Date.now()-2*3600*1000))")
    assert p.evaluate("h79.idle()") is True
    assert p.evaluate("h79.view().join()")=="true,false,false,false"
    # an open dialog blocks the jump
    p.evaluate("h79.graw()"); p.wait_for_timeout(200)
    p.get_by_role('button', name='More grocery options').click(); p.wait_for_timeout(300)
    p.evaluate("h79.store('mrLastActiveV1',String(Date.now()-2*3600*1000))")
    assert p.evaluate("h79.idle()") is False
    # back arrow closes the sheet and stays on Groceries
    assert p.locator('.compact-meal-dialog.bottom-sheet').count() == 1
    p.go_back(); p.wait_for_timeout(700)
    assert p.locator('.compact-meal-dialog').count() == 0, 'menu still open after back'
    assert p.evaluate("h79.view()[1]")
    assert not errors, errors
    c.close()
    print('PASS', name)


with sync_playwright() as pw:
    b = pw.chromium.launch()
    for n in ('index.html', 'meal-rotation-test.html'):
        run(b, n)
    b.close()
