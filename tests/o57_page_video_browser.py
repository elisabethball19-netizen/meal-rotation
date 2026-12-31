"""O57: "See what this page does", the short moving picture of the Meals page (pagevideo.js).
The card shows once and in place of the page's text tip, waits for the offer after setup, goes for good once closed or watched; the row under the ? stays.
Run: python3 tests/o57_page_video_browser.py [index.html|meal-rotation-test.html] (shots in /tmp/o57)"""
import sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
sb.fixture.HOOK += "window.o57={x:src=>eval(src)};"
OUT = Path('/tmp/o57'); OUT.mkdir(exist_ok=True)


def run(browser, name):
    app = name.split('.')[0]
    c, p, errors, _ = sb.open_page(browser, name); p.set_viewport_size({'width': 360, 'height': 740}); p.set_default_timeout(5000); p.on('pageerror', lambda e: errors.append(str(e)))
    x = lambda src: p.evaluate('s=>o57.x(s)', src); wait = p.wait_for_timeout
    store = 'testStorage' if 'test' in name else 'localStorage'
    card = p.locator('#pageVideoCard'); tip = p.locator('#list [data-page-tip=meals-rotation-tip]'); box = p.locator('.page-video-dialog'); row = p.locator('.help-video-row')
    fresh = lambda: x("(()=>{writeHiddenTips({});render()})()")
    fresh(); wait(200); assert card.count() == 1 and tip.count() == 0; p.screenshot(path=OUT / f'{app}-card.png')
    # closed with its x: gone for good, the text tip is back in its place at the next drawing, the ? still has it
    card.get_by_role('button', name='Hide this').click(); assert card.count() == 0; x('render()'); wait(100); assert card.count() == 0 and tip.count() == 1
    x("showPageTips('meals')"); wait(100); assert card.count() == 0
    p.locator('#help').click(); wait(200); assert row.is_enabled(); order = p.locator('.help-tips-row').all_inner_texts(); assert order == ['Show tips for this page', 'See what this page does'], order; p.screenshot(path=OUT / f'{app}-help.png')
    row.click(); wait(400); assert box.count() == 1 and p.locator('.help-heading').count() == 0
    # Back closes it and stays in the app
    before = x('JSON.stringify([meals,mealPlans])'); p.go_back(); wait(300); assert box.count() == 0 and p.locator('#list .plan-meal-card').count() > 3
    # only on Meals
    x("groceryTabActive=true;render()"); p.locator('#help').click(); wait(200); assert row.count() == 0; p.locator('[aria-label=Close]').last.click(); x("groceryTabActive=false;render()")
    # opened from the card: plays, pauses, plays to the end by itself, watch again, look around
    fresh(); wait(100); card.locator('.page-video-open').click(); wait(500); assert box.count() == 1 and x("!!readHiddenTips()['meals-video']")
    pos = lambda: p.locator('.page-video-line i').evaluate_all("a=>a.map(i=>new DOMMatrix(getComputedStyle(i).transform).a).reduce((s,v)=>s+v,0)")
    a = pos(); wait(400); assert pos() > a; p.get_by_role('button', name='Pause').click(); wait(80); a = pos(); wait(300); assert pos() == a; assert p.get_by_role('button', name='Look around').count() == 0
    p.locator('.pv').click(position={'x': 100, 'y': 400}); wait(400); assert pos() > a
    wait(16600); assert round(pos(), 3) == 6 and p.get_by_role('button', name='Look around').is_visible(); p.screenshot(path=OUT / f'{app}-end.png')
    p.get_by_role('button', name='Watch again').click(); wait(500); assert 0 < pos() < 1; p.get_by_role('button', name='Close', exact=True).click(); wait(300); assert box.count() == 0 and card.count() == 0
    assert x('JSON.stringify([meals,mealPlans])') == before
    # nothing moves the page behind, and it can be opened again
    p.locator('#help').click(); wait(200); row.click(); wait(300); assert box.count() == 1; p.keyboard.press('Escape'); wait(300); assert box.count() == 0
    # after setup: the offer first, then the card on Not now; none after Show me around
    fresh(); x(f"{store}.setItem(TOUR_OFFER_KEY,'pending');render()"); assert card.count() == 0; wait(400); p.get_by_role('button', name='Not now').click(); wait(400); assert card.count() == 1
    x(f"{store}.setItem(TOUR_OFFER_KEY,'pending');render()"); wait(400); p.get_by_role('button', name='Show me around').click(); wait(700); assert card.count() == 0 and x('!!mealTour'); x('endMealTour()'); wait(200); assert card.count() == 0
    # the words fit and every size shows the whole stage; for someone who picks every meal too
    for own in (False, True):
        x(f"mealPlans[0].ownMealsV1={str(own).lower()};render()")
        for w, h in ((320, 560), (360, 740), (412, 915), (1200, 800)):
            p.set_viewport_size({'width': w, 'height': h}); x('openPageVideo()'); wait(300); p.get_by_role('button', name='Pause').click()
            fit = p.evaluate("()=>{const s=document.querySelector('.pv-stage').getBoundingClientRect(),d=document.querySelector('.page-video-dialog>div').getBoundingClientRect();return [s.left>=d.left-1,s.right<=d.right+1,s.bottom<=d.bottom+1,s.height]}"); assert all(fit), (w, h, fit)
            p.screenshot(path=OUT / f'{app}-{"own" if own else "plan"}-{w}.png'); p.go_back(); wait(250)
        p.set_viewport_size({'width': 360, 'height': 740})
        wide = x("(()=>{const v=pageVideoStage();document.body.append(v.root);const bad=[];for(let t=0;t<v.length;t+=.25){v.render(t);for(const s of v.root.querySelectorAll('.pv-names span,.pv-act'))if(getComputedStyle(s).visibility==='visible'&&s.getBoundingClientRect().right>s.closest('.pv-card').getBoundingClientRect().right-(s.closest('.pv-names')?26:0)+1)bad.push([t,s.textContent])}v.root.remove();return bad})()"); assert not wide, wide
    # the drawn buttons still have the page's own words
    x("mealPlans[0].ownMealsV1=false;expandedPlanCards.clear();render()"); p.locator('#list .meal-actions-toggle').first.click(); wait(200)
    for word in ('Edit recipe', 'Groceries', 'Change meal', 'Scale', 'Empty day', 'Favorite'): assert p.locator('#list .plan-card-expanded').first.get_by_role('button', name=word).count(), word + ' has a new name: change it in pagevideo.js too'
    p.locator('#list .plan-card-expanded').first.get_by_role('button', name='Groceries', exact=True).click(); wait(400); assert p.get_by_text('Edit groceries', exact=True).count(), 'the groceries window has a new name'; p.go_back(); wait(300)
    for word in ('This week', 'Next week'): assert p.locator('#list [data-meals-tab]', has_text=word).count(), word
    assert not errors, errors; c.close(); print('PASS', name, 'page video', flush=True)


if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path='/opt/pw-browsers/chromium')
        for n in sys.argv[1:] or ['index.html', 'meal-rotation-test.html']: run(b, n)
        b.close()
