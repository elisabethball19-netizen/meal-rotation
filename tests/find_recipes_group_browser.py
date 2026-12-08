"""v537: sort as you go - a group with few recipes shows 'Find recipes for <group>'; unsorted recipes with likely
matches first (name words, then ingredients), tick and move. Run: python3 tests/find_recipes_group_browser.py"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402
sb.fixture.HOOK += r'''window.fr={setup:()=>{if(!cats.includes('Tacos'))cats=[...cats,'Tacos'];groupIdentity('Tacos',true);
  for(const [name,ing] of [['Chicken Tacos','1 lb chicken'],['Beef Burrito Bowl','1 lb beef'],['Lentil Soup','1 cup lentils'],['Mystery Dinner','2 tortillas']])meals.push({id:id++,name,cat:'',rotation:true,ingredients:[ing],instructions:[{type:'step',text:'Cook.'}]});
  persist();showTop=false;groceryTabActive=false;aiTabActive=false;allMealsActive=false;masterExpandedCategories.clear();masterExpandedCategories.add('Tacos');render()},
 cat:n=>meals.find(m=>m.name===n)?.cat,many:()=>{if(!cats.includes('Casserole'))cats=[...cats,'Casserole'];groupIdentity('Casserole',true);for(let i=0;i<6;i++)meals.push({id:id++,name:'Bake '+i,cat:'Casserole',rotation:false,recipeStatus:'up-next',ingredients:['x'],instructions:[{type:'step',text:'Bake.'}]});persist();masterExpandedCategories.clear();masterExpandedCategories.add('Casserole');render()}};'''


def run(browser, name):
    c, p, errors, prefix = sb.open_page(browser, name)
    p.evaluate('fr.setup()'); p.wait_for_timeout(500)
    p.locator('.master-category-card[data-category="Tacos"] .master-explore-section .master-category-group-label').click(); p.wait_for_timeout(400)  # v635: the link lives in Explore
    link = p.get_by_role('button', name='Add meals to Tacos')
    assert link.count() == 1
    link.click(); p.wait_for_timeout(400)
    d = p.locator('.find-recipes-dialog')
    t = d.inner_text()
    assert 'Add meals to Tacos' in t and 'Likely matches' in t.title() or 'LIKELY MATCHES' in t, t[:300]
    likely = d.locator('.find-recipes-list > div:first-child > label').all_inner_texts()
    assert sorted(likely[:2]) == ['Beef Burrito Bowl', 'Chicken Tacos'] and likely[2] == 'Mystery Dinner' and len(likely) == 3, likely
    assert not d.get_by_text('Lentil Soup').is_visible(), 'others hidden until opened'
    d.locator('.find-recipes-more').click(); p.wait_for_timeout(150)
    assert d.get_by_text('Lentil Soup').is_visible()
    assert d.locator('.find-recipes-move').is_disabled()
    d.locator('label', has_text='Chicken Tacos').locator('input').check()
    d.locator('label', has_text='Beef Burrito Bowl').locator('input').check()
    assert d.locator('.find-recipes-move').inner_text().strip() == 'Move 2'
    d.locator('.find-recipes-move').click(); p.wait_for_timeout(800)
    assert p.evaluate("fr.cat('Chicken Tacos')") == 'Tacos' and p.evaluate("fr.cat('Beef Burrito Bowl')") == 'Tacos' and p.evaluate("fr.cat('Lentil Soup')") == ''
    assert 'Moved 2 recipes to Tacos' in p.locator('body').inner_text()
    # v538: a weekly group with 5+ recipes but fewer than 5 In rotation still offers the link
    p.evaluate("()=>{fr.many()}"); p.wait_for_timeout(500)
    assert p.locator('button.find-recipes-link', has_text='Add meals to Casserole').count() == 1
    assert not errors, errors
    c.close(); print('PASS', name, 'v537 find recipes for a group', flush=True)


if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
        for n in ['index.html', 'meal-rotation-test.html']: run(b, n)
        b.close()
