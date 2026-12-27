"""v950 (D11): the Favorite heart shows only where it does something, on recipes in weekly groups; never on a side or in a group like Veggies.
A heart set earlier stays saved and is hidden. Run: python3 tests/v950_no_heart_on_sides_browser.py (360px shots in /tmp/v950h)"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
OUT = Path('/tmp/v950h'); OUT.mkdir(exist_ok=True)
sb.fixture.HOOK += r"""window.h950h={run:c=>{const store=typeof testStorage!=='undefined'?testStorage:localStorage;return eval(c)}};"""

def run(b, name):
    tag = name.split('.')[0]
    c, p, errors, _ = sb.open_page(b, name); p.set_viewport_size({'width': 360, 'height': 780}); p.add_style_tag(content='#aiToast{display:none!important}'); p.wait_for_timeout(300)
    ev = lambda code: p.evaluate('c=>h950h.run(c)', code)
    # a veg group that is not weekly: one recipe flagged In rotation and a favorite (her green beans), one not (her Brussels sprouts)
    ev("""cats.push('Veggies');{const v=JSON.parse(store.getItem(GROUP_ROTATION_KEY)||'{}');v[groupIdentity('Veggies',true)]=false;store.setItem(GROUP_ROTATION_KEY,JSON.stringify(v))}
      window.beans={id:id++,name:'15-Minute Green Beans and Bacon with a long name',cat:'Veggies',rotation:true,recipeStatus:'rotation',favorite:true,ingredients:['1 lb green beans'],instructions:'Cook.'};
      window.hash={...beans,id:id++,name:'Brussels Sprouts Hash',rotation:false,recipeStatus:'up-next',favorite:undefined};meals.push(beans,hash);
      window.main=getDisplayedWeekdayMealsForPlan(mealPlans.find(p=>p.id===activePlanId)).filter(x=>!x.linkedTo&&!x.meal.temporaryMeal).at(-1);window.mainMeal=meals.find(m=>m.id===main.meal.id);mainMeal.favorite=true;
      saveGroupServingRules(mainMeal,[{id:'s950',type:'fixed',always:true,mealId:String(beans.id),recipeId:String(beans.id)}]);persist();store.setItem(ACTION_LABELS_KEY,'on');applyActionLabels();0""")
    labels = lambda box: box.locator('button').evaluate_all("b=>b.map(x=>(x.getAttribute('aria-label')||x.textContent).trim())")
    fav = lambda xs: [x for x in xs if 'avorite' in x]
    # Meal Groups: neither veg row has a heart, open or closed; the weekly one keeps it
    for var, weekly in (('beans', False), ('hash', False), ('mainMeal', True)):
        ev("showTop=false;masterExpandedCategories.add(%s.cat);expandedGroupRecipe=null;renderList({readOnly:true});0" % var); p.wait_for_timeout(250)
        nm = ev(var + '.name'); row = p.locator('.master-category-meal', has_text=nm).first
        assert row.locator('.favorite-watermark').count() == int(weekly), (nm, 'closed')
        ev("expandedGroupRecipe=groupRecipeKey(%s,%s.cat);renderList({readOnly:true});0" % (var, var)); p.wait_for_timeout(250)
        got = labels(row.locator('.group-inline-actions')); assert len(fav(got)) == int(weekly) and any('Adjust' in x for x in got), (nm, got)
        row.scroll_into_view_if_needed(); p.screenshot(path=OUT / f'{tag}-{var}.png')
        # recipe page
        ev("openSavedMealRecipe(%s);0" % var); p.wait_for_timeout(300)
        p.evaluate("document.querySelector('#recipeViewer .recipe-more').click()"); p.wait_for_timeout(300); assert p.locator('.recipe-options-sheet .recipe-favorite').count() == int(weekly), (nm, 'recipe page'); p.evaluate("document.querySelector('.recipe-options-sheet [aria-label^=Close]').click()"); p.wait_for_timeout(400)
        ev("finishRecipeViewerClose();window.history.replaceState({},'');0"); p.wait_for_timeout(200)
    # week card: the main meal keeps Favorite, its side has none
    ev("showTop=true;allMealsActive=false;groceryTabActive=false;renderList({readOnly:true});0"); p.wait_for_timeout(300)
    card = p.locator('.plan-meal-card', has_text=ev('mainMeal.name')).last
    assert card.locator('.week-favorite-watermark').count() == 1
    card.locator('.meal-actions-toggle').first.click(); p.wait_for_timeout(400)
    assert len(fav(labels(card.locator('.shared-meal-action-grid').first))) == 1
    side = card.locator('.inline-side-row', has_text='Green Beans'); side.locator('.side-arrow-toggle').click(); p.wait_for_timeout(400)
    side = p.locator('.inline-side-row', has_text='Green Beans').last
    for on in ('on', 'off'):
        ev("store.setItem(ACTION_LABELS_KEY,'%s');applyActionLabels();renderList({readOnly:true});0" % on); p.wait_for_timeout(400)
        got = labels(side.locator('.side-action-grid')); assert not fav(got) and any('Adjust' in x for x in got) and any('Scale' in x for x in got), got
        side.scroll_into_view_if_needed(); p.screenshot(path=OUT / f'{tag}-side-{on}.png')
    assert p.locator('.plan-side-heart').count() == 0
    # Ask AI's favorites and the saved heart; turning the group weekly shows it again
    told = ev("aiProfileLines().join('\\n').split('Our family favorites')[1].split('\\n\\n')[0]"); assert ev('mainMeal.name') in told and 'Green Beans' not in told, told
    assert ev('beans.favorite') is True
    ev("{const v=JSON.parse(store.getItem(GROUP_ROTATION_KEY)||'{}');v[groupIdentity('Veggies')]=true;store.setItem(GROUP_ROTATION_KEY,JSON.stringify(v))}showTop=false;expandedGroupRecipe=null;renderList({readOnly:true});0"); p.wait_for_timeout(300)
    assert ev('recipeIsFavorite(beans)') and p.locator('.master-category-meal', has_text='Green Beans').first.locator('.favorite-watermark').count() == 1
    assert not errors, errors; print('PASS', name); c.close()

if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
        for name in ('index.html', 'meal-rotation-test.html'): run(b, name)
        b.close()
