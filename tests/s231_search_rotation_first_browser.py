"""S231 (her ask 2026-12-20 6:55 PM): search results list meals in rotation first (Meal Groups search bar and the Search meals pop-up),
then paused meals and meals in groups without a rotation (AI, clipped, unassigned). Inside each part the old order holds:
name matches, then tags, then ingredients; the bar is alphabetical within those. Shots in /tmp/s231."""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402
OUT = Path('/tmp/s231'); OUT.mkdir(parents=True, exist_ok=True)
sb.fixture.HOOK += """window.s231={groups:()=>{showTop=false;groceryTabActive=false;aiTabActive=false;allMealsActive=false;render()},
seed:()=>{const base=meals.find(m=>m.cat&&groupUsesRotation(m.cat)),cat=base.cat;let n=Date.now();
 const add=(name,o)=>{const m=Object.assign(JSON.parse(JSON.stringify(base)),{id:'s231-'+(n++),name,ingredients:[],tags:[],labels:[]},o);delete m.recipeId;delete m.sharedRecipeId;meals.push(m);return m};
 add('Aardvark Zzqthai paused',{cat,rotation:false});add('Zzqthai basil long name that wraps onto a second line in rotation',{cat,rotation:true});
 add('Bean Zzqthai AI recipe',{cat:'',aiRecipe:true,rotation:true});add('Carrot Zzqthai in rotation',{cat,rotation:true});
 add('Delta soup',{cat,rotation:true,ingredients:['1 tsp zzqthai paste']});add('Echo stew',{cat,rotation:false,ingredients:['zzqthai paste']});persist();return cat},
popup:()=>openMealSearch()};"""
FIRST = ['Carrot Zzqthai in rotation', 'Zzqthai basil long name that wraps onto a second line in rotation']


def run(browser, name):
    tag = name.split('.')[0]
    c, p, errors, prefix = sb.open_page(browser, name); p.set_viewport_size({'width': 360, 'height': 740})
    p.evaluate('s231.seed()'); p.evaluate('s231.groups()'); p.wait_for_timeout(600)
    bar = p.locator('.groups-page-search'); bar.click(); p.keyboard.type('zzqthai'); p.wait_for_timeout(300)
    res = p.locator('.groups-search-result .groups-search-name').all_inner_texts()
    assert res == FIRST + ['Aardvark Zzqthai paused', 'Bean Zzqthai AI recipe'], res
    meta = p.locator('.groups-search-result .groups-search-meta:not(.groups-search-hit)').all_inner_texts()
    assert meta[0].endswith('In rotation') and meta[1].endswith('In rotation') and meta[2].endswith('Paused'), meta
    p.screenshot(path=str(OUT / (tag + '-1-bar.png')))
    p.get_by_label('Search ingredients too').click(); p.wait_for_timeout(300)
    res = p.locator('.groups-search-result .groups-search-name').all_inner_texts()
    assert res == FIRST + ['Delta soup', 'Aardvark Zzqthai paused', 'Bean Zzqthai AI recipe', 'Echo stew'], res
    p.screenshot(path=str(OUT / (tag + '-2-ingredients.png')))
    p.get_by_label('Clear search').click(); p.wait_for_timeout(300)
    # the Search meals pop-up orders the same way
    p.evaluate('s231.popup()'); p.wait_for_timeout(500)
    box = p.locator('input[type=search]:visible').last; box.fill('zzqthai'); p.wait_for_timeout(400)
    names = p.evaluate("""[...document.querySelectorAll('button')].filter(b=>b.offsetParent&&/zzqthai/i.test(b.textContent)&&!b.closest('.master-categories')).map(b=>b.firstChild&&b.firstChild.textContent)""")
    names = [x for x in names if x]
    assert names[:2] == sorted(FIRST, key=lambda s: s) or set(names[:2]) == set(FIRST), names
    assert set(names[2:]) == {'Aardvark Zzqthai paused', 'Bean Zzqthai AI recipe'}, names
    p.screenshot(path=str(OUT / (tag + '-3-popup.png')))
    assert not errors, errors
    c.close(); print('PASS', name)


with sync_playwright() as pw:
    b = pw.chromium.launch()
    for n in ('index.html', 'meal-rotation-test.html'):
        run(b, n)
    b.close()
