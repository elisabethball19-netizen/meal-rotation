"""O57: "See what this page does", the short moving pictures of the pages (pagevideo.js, the words and scenes in pagevideos.js; O58: every page).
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


def others(x, p, wait, card, box, row, store):
    """O58: the ? of every page has its own video, a recipe has it under its three dots; the card shows only on pages with card:true"""
    assert x("Object.entries(PAGE_VIDEOS).filter(([k,v])=>v.card).map(([k])=>k)") == ['meals']
    pages = {'recipes': "showTop=false;setRecipesTab('groups');render()", 'notes': "setRecipesTab('notes');render()", 'groceries': "setRecipesTab('groups');showTop=true;groceryTabActive=true;render()", 'ai': "groceryTabActive=false;aiTabActive=true;render()"}
    first = {'recipes': 'All your recipes.', 'notes': 'Kitchen answers.', 'groceries': 'Your list writes itself.', 'ai': 'Stuck? Ask AI.', 'recipe': 'Everything to cook it.'}
    for key, go in pages.items():
        x(go); wait(150); assert card.count() == 0, key
        p.locator('#help').click(); wait(200); assert row.all_inner_texts() == ['See what this page does'] + (['See three handy helpers'] if key == 'recipes' else []); p.screenshot(path=OUT / f'help-{key}.png')
        row.first.click(); wait(400); assert p.locator('.page-video-words').inner_text().startswith(first[key]), key; p.go_back(); wait(300); assert box.count() == 0
        if key == 'recipes':
            p.locator('#help').click(); wait(200); row.nth(1).click(); wait(400); assert p.locator('.page-video-words').inner_text().startswith('Three handy helpers.'); p.go_back(); wait(300); assert box.count() == 0
            # the helpers video still has the app's own words
            x("openGroupsPageMenu()"); wait(300)
            for word in ('Two column view', 'Reorder groups', 'Tidy up recipes', 'Find spice mixes', 'Regroup your meals'): assert p.get_by_text(word, exact=True).count(), word + ' has a new name: change it in pagevideos.js too'
            p.go_back(); wait(300); assert x("/Find spice mixes/.test(openSpiceMixReview)&&/Possible duplicates/.test(openTidyRecipes)&&/' new '/.test(openRegroup)&&/Use these groups/.test(openRegroup)&&/Adjust these groups/.test(openRegroup)")
        # turned on by hand: once, under the title, the text tips wait for it
        x(f"writeHiddenTips({{}});PAGE_VIDEOS.{key}.card=true;render()"); wait(100); assert card.count() == 1 and card.is_visible() and p.locator('#list [data-page-tip]:visible').count() == 0, key
        x('render()'); assert card.count() == 1; card.get_by_role('button', name='Hide this').click(); x('render()'); wait(100); assert card.count() == 0, key; x(f"PAGE_VIDEOS.{key}.card=false")
    x("aiTabActive=false;render()"); wait(100); p.locator('#list .mealname').first.click(); wait(500); assert p.locator('.page-video-card').count() == x("document.querySelectorAll('#pageVideoCard').length")
    p.locator('button[aria-label="Recipe options"]:visible').first.click(); wait(300); p.locator('.recipe-video').click(); wait(500); assert p.locator('.page-video-words').inner_text().startswith(first['recipe']); p.go_back(); wait(400); assert box.count() == 0 and x('!!recipeViewer')
    p.go_back(); wait(500); x("PAGE_VIDEOS.recipe.card=true;writeHiddenTips({'meals-video':true});render()"); p.locator('#list .mealname').first.click(); wait(500); assert p.locator('.page-video-card').count() == 1; p.locator('.page-video-card').get_by_role('button', name='Hide this').click(); assert p.locator('.page-video-card').count() == 0 and x("!!readHiddenTips()['recipe-video']"); x("PAGE_VIDEOS.recipe.card=false"); p.go_back(); wait(500); x("render()")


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
    others(x, p, wait, card, box, row, store)
    # opened from the card: plays, pauses, plays to the end by itself, watch again, look around
    fresh(); wait(100); card.locator('.page-video-open').click(); wait(500); assert box.count() == 1 and x("!!readHiddenTips()['meals-video']")
    pos = lambda: p.locator('.page-video-line i').evaluate_all("a=>a.map(i=>new DOMMatrix(getComputedStyle(i).transform).a).reduce((s,v)=>s+v,0)")
    a = pos(); wait(400); assert pos() > a; p.get_by_role('button', name='Pause').click(); wait(80); a = pos(); wait(300); assert pos() == a; assert p.get_by_role('button', name='Look around').count() == 0
    p.locator('.pv').click(position={'x': 100, 'y': 400}); wait(400); assert pos() > a
    wait(18600); assert round(pos(), 3) == 6 and p.get_by_role('button', name='Look around').is_visible(); assert p.get_by_role('button', name='Next: Recipes').is_visible(); p.screenshot(path=OUT / f'{app}-end.png')
    p.get_by_role('button', name='Watch again').click(); wait(500); assert 0 < pos() < 1; p.get_by_role('button', name='Close', exact=True).click(); wait(300); assert box.count() == 0 and card.count() == 0
    assert x('JSON.stringify([meals,mealPlans])') == before
    # S428: the end links go round the pages in order in the same window, the last has none; then the ? lights up, once
    x("(()=>{writeHiddenTips({});render();scrollTo(0,600)})()"); note = p.locator('.help-again'); assert x("nextPageVideo('ai')") is None and x("PAGE_VIDEO_ORDER.map(a=>a[0]).sort().join()===Object.keys(PAGE_VIDEOS).sort().join()")
    for how in ('x', 'video'):
        x("(()=>{writeHiddenTips({});render()})()"); wait(100)
        if how == 'x': card.get_by_role('button', name='Hide this').click()
        else:
            depth = p.evaluate('history.length'); card.locator('.page-video-open').click(); wait(400); seen = ['meals']
            while (key := x(f"nextPageVideo('{seen[-1]}')?.[0]||''")):
                assert note.count() == 0; p.locator('.page-video-next').evaluate('e=>e.click()'); wait(250); seen.append(key); first = x(f"PAGE_VIDEOS.{key}.scenes[0].say.join(' ')"); assert box.count() == 1 and p.locator('.page-video-words').inner_text().startswith(first), key
            assert seen == [k for k in ['meals', 'recipes', 'helpers', 'recipe', 'groceries', 'notes', 'ai'] if k != 'ai' or x('aiFeaturesOn()')] and p.locator('.page-video-next').count() == 0, seen
            p.go_back(); assert box.count() == 0 or wait(300) is None
        p.wait_for_selector('.help-again'); wait(500); p.screenshot(path=OUT / f'{app}-again-{how}.png'); assert p.locator('#help.help-again-lit').count() == 1 and p.evaluate("(()=>{const r=document.getElementById('help').getBoundingClientRect(),n=document.querySelector('.help-again').getBoundingClientRect();return r.top>=0&&n.top>r.bottom&&n.left>=0&&n.right<=innerWidth})()")
        wait(4300); assert note.count() == 0 and p.locator('.help-again-lit').count() == 0
    x("(()=>{const m=readHiddenTips();delete m['meals-video'];writeHiddenTips(m);render()})()"); wait(100); card.get_by_role('button', name='Hide this').click(); wait(600); assert note.count() == 0
    # nothing moves the page behind, and it can be opened again
    p.locator('#help').click(); wait(200); row.click(); wait(300); assert box.count() == 1; p.keyboard.press('Escape'); wait(300); assert box.count() == 0
    # after setup: the offer first, then the card on Not now; none after Show me around
    fresh(); x(f"{store}.setItem(TOUR_OFFER_KEY,'pending');render()"); wait(400); assert p.get_by_role('dialog').count() == 1  # S436: the card stands behind the question
    p.get_by_role('button', name='Not now').click(); wait(400); assert card.count() == 1
    x(f"{store}.setItem(TOUR_OFFER_KEY,'pending');render()"); wait(400); p.get_by_role('button', name='Show me around').click(); wait(700); assert card.count() == 0 and x('!!mealTour'); x('endMealTour()'); wait(200); assert card.count() == 0
    # the words fit and every size shows the whole stage; for someone who picks every meal too
    for own in (False, True):
        x(f"mealPlans[0].ownMealsV1={str(own).lower()};render()")
        for w, h in ((320, 560), (360, 740), (412, 915), (1200, 800)):
            p.set_viewport_size({'width': w, 'height': h}); x("openPageVideo('meals')"); wait(300); p.get_by_role('button', name='Pause').click()
            fit = p.evaluate("()=>{const s=document.querySelector('.pv-stage').getBoundingClientRect(),d=document.querySelector('.page-video-dialog>div').getBoundingClientRect();return [s.left>=d.left-1,s.right<=d.right+1,s.bottom<=d.bottom+1,s.height]}"); assert all(fit), (w, h, fit)
            p.screenshot(path=OUT / f'{app}-{"own" if own else "plan"}-{w}.png'); p.go_back(); wait(250)
        p.set_viewport_size({'width': 360, 'height': 740})
        wide = x("(()=>{const v=pageVideoStage('meals');document.body.append(v.root);const bad=[];for(let t=0;t<v.length;t+=.25){v.render(t);for(const s of v.root.querySelectorAll('.pv-names span,.pv-act'))if(getComputedStyle(s).visibility==='visible'&&s.textContent&&s.getBoundingClientRect().right>s.closest('.pv-card').getBoundingClientRect().right-(s.closest('.pv-names')?26:0)+1)bad.push([t,s.textContent])}v.root.remove();return bad})()"); assert not wide, wide
    # the drawn buttons still have the page's own words
    x("mealPlans[0].ownMealsV1=false;expandedPlanCards.clear();render()"); p.locator('#list .meal-actions-toggle').first.click(); wait(200)
    for word in ('Edit recipe', 'Groceries', 'Change meal', 'Scale', 'Empty day', 'Favorite'): assert p.locator('#list .plan-card-expanded').first.get_by_role('button', name=word).count(), word + ' has a new name: change it in pagevideos.js too'
    p.locator('#list .plan-card-expanded').first.get_by_role('button', name='Groceries', exact=True).click(); wait(400); assert p.get_by_text('Edit groceries', exact=True).count(), 'the groceries window has a new name'; p.go_back(); wait(300)
    for word in ('This week', 'Next week'): assert p.locator('#list [data-meals-tab]', has_text=word).count(), word
    # every video: each named thing exists, the finger only taps what is in sight, the big words stay clear of the goose, nothing sticks out, nothing stands still for long
    p.set_viewport_size({'width': 360, 'height': 740}); keys = x("Object.keys(PAGE_VIDEOS)"); assert keys == ['meals', 'recipes', 'helpers', 'groceries', 'recipe', 'notes', 'ai'], keys
    failed = []
    for own, key in [(False, k) for k in keys] + [(True, k) for k in ('meals', 'recipes')]:  # S479: for someone who picks every meal they have no favorites
        x(f"mealPlans[0].ownMealsV1={str(own).lower()};0"); bad = x("""(()=>{const key='KEY',bad=[],warn=console.warn;console.warn=m=>bad.push(m);const v=pageVideoStage(key);console.warn=warn;document.body.append(v.root);v.root.style.cssText='position:fixed;inset:0;z-index:9999';
          const view=v.root.querySelector('.pv-view'),box=()=>view.getBoundingClientRect(),S=v.scenes;v.render(.6);
          PAGE_VIDEOS[key].scenes.forEach((scene,i)=>{const quiet=[0,...(scene.do||[]).map(a=>a[0]),scene.secs].sort((a,b)=>a-b);quiet.forEach((q,n)=>{if(n&&q-quiet[n-1]>2.2)bad.push('still for '+(q-quiet[n-1]).toFixed(1)+' in '+scene.say)});if((scene.do||[]).some(a=>a[0]>scene.secs))bad.push('too late in '+scene.say);
            for(const a of scene.do||[])if(['up','go'].includes(a[1])||a[2]==='front'){const before=scene.do.filter(b=>['tap','drag'].includes(b[1])&&b[0]<a[0]).at(-1);if(!before||a[0]-before[0]>1.1)bad.push('opens without a tap: '+a[2]);else if(a[0]-before[0]<.2)bad.push('opens too soon after the tap: '+a[2]);else if(scene.do.find(b=>b[1]==='tap')===before&&before[0]<.75)bad.push('tap too early: '+before[2])}
            v.render(S[i]+Math.min(1.1,scene.secs-.3));const h=[...v.root.querySelectorAll('.pv-head')][i];for(const line of h.querySelectorAll('i')){const text=document.createRange();text.selectNodeContents(line);if((text.getBoundingClientRect().right-v.stage.getBoundingClientRect().left)>(scene.title===undefined?256:336))bad.push('too wide: '+line.textContent+' '+Math.round(text.getBoundingClientRect().right))}
            for(const a of scene.do||[])if(a[1]==='tap'){v.render(S[i]+a[0]-.02);const f=v.root.querySelector('.pv-tap').getBoundingClientRect(),b=box(),cx=f.left+f.width/2,cy=f.top+f.height/2;if(cx<b.left||cx>b.right||cy<b.top||cy>b.bottom)bad.push('finger out of sight: '+a[2]);const e=v.root.querySelector('.k-'+a[2]);if(!e.contains(document.elementsFromPoint(cx,cy).find(n=>!n.closest('.pv-tap')&&n!==v.root&&!n.classList.contains('pv-tap'))))bad.push('covered: '+a[2])}});
          for(let t=.8;t<v.length-2;t+=.3){v.render(t);const b=box();for(const e of view.querySelectorAll('span,b,strong,em,small')){const r=e.getBoundingClientRect(),c=getComputedStyle(e);if(c.visibility==='visible'&&r.width&&!e.closest('.pv-screen')&&r.right>b.right+1)bad.push('sticks out at '+t.toFixed(1)+': '+e.textContent)}}
          v.root.remove();return [...new Set(bad)]})()""".replace('KEY', key)); print(key, bad) if bad else None; failed += bad
    assert not failed; assert not errors, errors; c.close(); print('PASS', name, 'page video', flush=True)


if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path='/opt/pw-browsers/chromium')
        for n in sys.argv[1:] or ['index.html', 'meal-rotation-test.html']: run(b, n)
        b.close()
