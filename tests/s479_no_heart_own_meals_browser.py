"""v1235 (S479): with 'Plan my meals for me' off there is no heart anywhere (opened cards on This week, Next week and Recipes, closed cards, a recipe's three dots,
the filter, recipe swipe, Help, Suggest meal, Ask AI, the page videos); saved hearts are kept, in a backup too, and come back when the app plans again.
Run: python3 tests/s479_no_heart_own_meals_browser.py (360px shots in /tmp/s479)"""
import re, sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
OUT = Path('/tmp/s479'); OUT.mkdir(exist_ok=True)
sb.fixture.HOOK += r"""window.h479={run:c=>{const store=typeof testStorage!=='undefined'?testStorage:localStorage;return eval(c)}};"""


def run(b, name):
    tag = name.split('.')[0]
    c, p, errors, _ = sb.open_page(b, name); p.set_viewport_size({'width': 360, 'height': 780}); p.set_default_timeout(6000); p.add_style_tag(content='#aiToast{display:none!important}'); p.wait_for_timeout(300)
    ev = lambda code: p.evaluate('c=>h479.run(c)', code); wait = p.wait_for_timeout
    ev("""window.mainMeal=meals.find(m=>m.id===getDisplayedWeekdayMealsForPlan(mealPlans.find(p=>p.id===activePlanId)).filter(x=>!x.linkedTo&&!x.meal.temporaryMeal).at(-1).meal.id);
      mainMeal.name='Slow-cooker beef stew with root vegetables and a very long name that wraps';mainMeal.favorite=true;window.mine=()=>meals.find(m=>m.id===mainMeal.id);
      window.loose={...JSON.parse(JSON.stringify(mainMeal)),id:id++,name:'Loose soup',cat:'',rotation:false,recipeStatus:'up-next',linkGroup:undefined,favorite:true};meals.push(loose);store.setItem(SWIPE_ON_KEY,'on');store.setItem(SWIPE_ACTION_KEY,'favorite');store.setItem(ACTION_LABELS_KEY,'on');applyActionLabels();persist();renderList();0""")
    hearts = lambda box: [x for x in box.locator('button').evaluate_all("b=>b.map(x=>(x.getAttribute('aria-label')||x.textContent).trim())") if 'avorite' in x]
    marks = lambda: p.locator('.week-favorite-watermark,.favorite-watermark').count()

    def look(on, label):
        n = int(on)
        assert ev('appPlansMeals()') is on
        ev("showTop=true;allMealsActive=false;groceryTabActive=false;aiTabActive=false;rotationWeekOffset=0;expandedPlanCards.clear();renderList({readOnly:true});0"); wait(300)
        assert (marks() > 0) is on, label
        card = p.locator('.plan-meal-card', has_text='Slow-cooker beef stew').last; card.locator('.meal-actions-toggle').first.click(); wait(400)
        grid = card.locator('.shared-meal-action-grid').first; assert len(hearts(grid)) == n and 'Adjust' in grid.inner_text(), (label, hearts(grid)); card.scroll_into_view_if_needed(); p.screenshot(path=OUT / f'{tag}-{label}-week.png')
        ev("rotationWeekOffset=1;expandedPlanCards.clear();renderList({readOnly:true});0"); wait(300)
        if p.locator('#list .plan-meal-card .meal-actions-toggle').count():
            for t in p.locator('#list .plan-meal-card .meal-actions-toggle').all()[:1]: t.click(); wait(300)
            if not on: assert not hearts(p.locator('#list')), label
        ev("rotationWeekOffset=0;showTop=false;setRecipesTab('groups');masterExpandedCategories.add(mine().cat);expandedGroupRecipe=null;renderList({readOnly:true});0"); wait(300)
        row = p.locator('.master-category-meal', has_text='Slow-cooker beef stew').first; assert row.locator('.favorite-watermark').count() == n, label
        ev("expandedGroupRecipe=groupRecipeKey(mine(),mine().cat);renderList({readOnly:true});0"); wait(300)
        assert len(hearts(row.locator('.group-inline-actions'))) == n, label; row.scroll_into_view_if_needed(); p.screenshot(path=OUT / f'{tag}-{label}-recipes.png')
        assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
        ev("setRecipesTab('all');renderList({readOnly:true});0"); wait(300); assert (marks() > 0) is on, label; ev("setRecipesTab('groups');0")
        # the three dots of a recipe without a group: the heart's other place
        ev("openSavedMealRecipe(meals.find(m=>m.id===loose.id));0"); wait(300); p.evaluate("document.querySelector('#recipeViewer .recipe-more').click()"); wait(300)
        assert p.locator('.recipe-options-sheet .recipe-favorite').count() == n, label; p.evaluate("document.querySelector('.recipe-options-sheet [aria-label^=Close]').click()"); wait(400); ev("finishRecipeViewerClose();window.history.replaceState({},'');0"); wait(200)
        # filter, swipe, Ask AI, Help, Suggest from, tutorial words, videos
        assert ('favorite' in ev("groupFacetPresets().map(x=>x[0])")) is on and ev('!!swipeActionRunner(mine())') is on and ev("swipeActionPref()") == ('favorite' if on else 'off')
        assert ('Our family favorites' in ev("aiProfileLines().join('\\n')")) is on and ev("suggestFromLabel('liked')") == ('Hearts, 4+ stars, pins' if on else '4+ stars or pinned')
        for top in ('true', 'false'):
            ev(f"showTop={top};renderList({{readOnly:true}});0"); p.locator('#help').click(); wait(250); words = p.locator('[role=dialog]').last.inner_text(); assert ('avorite' in words) is on, (label, words); p.locator('[role=dialog]').last.get_by_role('button',name='Close',exact=True).click(); wait(200)
        for key in ('meals', 'recipes'):
            assert ev(f"(()=>{{const v=pageVideoStage('{key}');return /avorite/.test(v.root.textContent)}})()") is on, (label, key)

    look(True, 'plans')
    saved = ev("JSON.stringify(meals.map(m=>[m.id,m.favorite]))")
    # a filter for favorites that is on goes away with the switch
    ev("groupsFacets={presets:['favorite','quick'],tags:[]};setAppPlansMeals(false);0"); assert ev('groupsFacets.presets') == ['quick']; ev("groupsFacets={presets:[],tags:[]};0")
    look(False, 'own'); assert ev("JSON.stringify(meals.map(m=>[m.id,m.favorite]))") == saved
    # S480: 4 and 5 stars stand in for the heart here, never 3
    told = lambda: ev("aiProfileLines().join('\\n').split('Our family favorites')[1]?.split('\\n\\n')[0]||''"); liked = lambda: ev("suggestMealPools(activePlanId,'2030-01-01').total('liked')")
    nm = ev('mine().name'); none = liked()
    for stars, n in ((3, 0), (4, 1), (5, 1)): ev(f"mine().starRating={stars};0"); assert (nm in told()) == bool(n) and liked() == none + n, (stars, told(), liked())
    # S481: while the app plans, stars count along with the heart; a paused recipe with stars isn't suggested, the plan stays as it is, and hearts are named first
    ev("setAppPlansMeals(true);mine().favorite=undefined;mine().starRating=undefined;0"); plan = ev("JSON.stringify([getDisplayedWeekdayMeals(),previewMealPlanAdvance()?.entries].map(a=>a.map(e=>[e.day,e.meal?.id])))"); base = liked(); assert nm not in told()
    for stars, n in ((3, 0), (4, 1), (5, 1)): ev(f"mine().starRating={stars};0"); assert (nm in told()) == bool(n) and liked() == base + n, (stars, told(), liked())
    assert ev("JSON.stringify([getDisplayedWeekdayMeals(),previewMealPlanAdvance()?.entries].map(a=>a.map(e=>[e.day,e.meal?.id])))") == plan
    ev("window.hearted=meals.find(m=>m.cat&&m.cat!==''&&groupUsesRotation(m.cat)&&m.id>mine().id&&m.name!==mine().name)||meals.find(m=>m.cat&&groupUsesRotation(m.cat)&&m.name!==mine().name);window.wasHeart=hearted.favorite;hearted.favorite=true;0"); t = told(); assert t.index('- ' + ev('hearted.name')) < t.index(nm), t; ev("hearted.favorite=wasHeart;0")
    ev("setRecipeStatus(mine(),'up-next');0"); assert liked() == base; ev("setRecipeStatus(mine(),'rotation');0"); assert liked() == base + 1
    ev("showTop=true;renderList({readOnly:true});localStorage.setItem(SUGGEST_FROM_KEY,'liked');openSuggestMeal(activePlanId,'Wednesday','2030-01-02',1,'');0"); wait(300); assert 'Hearts, 4+ stars, pins' in p.locator('.suggest-meal-panel').inner_text(); p.screenshot(path=OUT / f'{tag}-plans-suggest.png'); p.locator('.suggest-meal-panel').get_by_role('button', name='Cancel').click(); wait(200)
    ev("mine().favorite=true;setAppPlansMeals(false);0")
    # Suggest from, on a window of its own
    ev("showTop=true;renderList({readOnly:true});openSuggestFrom(suggestMealPools(activePlanId,cookingLocalDate(new Date())),'any','',()=>{});0"); wait(300); words = p.locator('[role=dialog],dialog').last.inner_text(); assert '4+ stars or pinned' in words and 'avorite' not in words, words; p.screenshot(path=OUT / f'{tag}-from.png'); p.locator('[role=dialog],dialog').last.get_by_role('button', name=re.compile('Cancel|Close')).first.click(); wait(300)
    # the filter window
    ev("showTop=false;renderList({readOnly:true});openGroupsFacetFilter();0"); wait(300); words = p.locator('[role=dialog],dialog').last.inner_text(); assert 'avorite' not in words and '4 stars and up' in words, words; p.screenshot(path=OUT / f'{tag}-filter.png'); p.locator('[role=dialog],dialog').last.get_by_role('button', name=re.compile('Cancel|Close')).first.click(); wait(300)
    # back on: every heart is there again
    ev("setAppPlansMeals(true);0"); look(True, 'again'); assert ev("JSON.stringify(meals.map(m=>[m.id,m.favorite]))") == saved
    assert not errors, errors; print('PASS', name); c.close()


if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path='/opt/pw-browsers/chromium', args=['--no-sandbox'])
        for name in sys.argv[1:] or ('index.html', 'meal-rotation-test.html'): run(b, name)
        b.close()
