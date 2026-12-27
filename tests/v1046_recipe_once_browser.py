"""S319: in an opened merged Shopping List row, lines from one recipe stand together and its name shows once; each keeps its own tick and pencil.
Both app files. Run: python3 tests/v1046_recipe_once_browser.py"""
import json, sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
sb.fixture.HOOK += "window.h1046={x:src=>eval(src)};"
OUT = Path('/tmp/v1046'); OUT.mkdir(exist_ok=True)


def run(browser, name):
    app = name.split('.')[0]; st = 'testStorage' if 'test' in name else 'localStorage'
    c, p, errors, _ = sb.open_page(browser, name, height=900)
    ev = lambda code: p.evaluate('h1046.x(%s)' % json.dumps(code))
    def draw(): ev("showTop=true;allMealsActive=false;aiTabActive=false;groceryTabActive=true;editId=null;renderList({readOnly:true})"); p.wait_for_timeout(200)
    ev("""(()=>{const rows=mealPlans.map(plan=>getDisplayedWeekdayMealsForPlan(plan)[0].meal),sel={};meals.forEach(x=>{x.ingredients=[];sel[String(x.id)]=[]});const [a,b]=rows;
      a.ingredients=['2 tbsp chopped fresh cilantro','1 lime','Extra cilantro','2 medium onions'];b.ingredients=['fresh cilantro','2 tbsp lime juice','1 lime','2 medium onions','diced onion'];for(const m of [a,b])sel[String(m.id)]=[...m.ingredients];
      %s.setItem('mealRotationSelectedIngredientsV1',JSON.stringify(sel));%s.setItem('mealRotationGroceryViewV1','combined');showMealPlanTabs=true;masterGroceryExcludedPlanIds=new Set();masterGroceryExcludedMealKeys=new Set();syncIngredientMaster()})()""" % (st, st))
    ev('saveManualGroceryItems(%s)' % json.dumps([{'id': 't1', 'text': 'Cilantro', 'checked': False}])); draw()
    merged = lambda n: p.locator('.grocery-merged').filter(has=p.locator('> .master-grocery-item .grocery-ingredient-name', has_text=n)).first
    lines = lambda n: merged(n).locator('.grocery-merged-items > .master-grocery-item').evaluate_all("rows=>rows.map(r=>[r.querySelector('.grocery-ingredient-name,.manual-grocery-text>span').firstChild.textContent,[...r.querySelectorAll('.grocery-recipe-link')].filter(l=>l.getClientRects().length).map(l=>l.textContent),!!r.querySelector('input[type=checkbox]'),[...r.querySelectorAll('.grocery-source-edit')].some(b=>b.getClientRects().length)])")
    assert merged('Cilantro').locator('.grocery-merged-amounts').text_content() == '2 tbsp chopped fresh cilantro + Extra cilantro + fresh cilantro + Cilantro'
    for n in ('Cilantro', 'Limes', 'Onions'): merged(n).locator('.grocery-ingredient-name').first.click()
    a, b = 'Chili-Garlic Broth Bowls', 'Green vegetables'; got = lines('Cilantro')
    assert [r[:2] for r in got] == [['2 tbsp chopped fresh cilantro', []], ['Extra cilantro', [a]], ['fresh cilantro', [b]], ['Cilantro', []]], got; assert all(r[2] for r in got) and all(r[3] for r in got[:3]), got
    got = lines('Limes'); assert got[0][1] == [a, b] and got[1][1] == [b], got  # a line for two recipes keeps both names, each with its own tick
    ev('scrollTo(0,0)'); p.wait_for_timeout(200); p.screenshot(path=str(OUT / (app + '.png')))
    merged('Cilantro').locator('input[aria-label="2 tbsp chopped fresh cilantro"]').click(); p.wait_for_timeout(200); assert not merged('Cilantro').locator('input[aria-label="Extra cilantro"]').is_checked() and lines('Cilantro')[1][1] == [a]
    ev("%s.setItem('mealRotationHideCheckedGroceriesV1','true')" % st); draw(); assert sorted(r[:2] for r in lines('Cilantro'))[1:] == [['Extra cilantro', [a]], ['fresh cilantro', [b]]], lines('Cilantro')
    ev("%s.setItem('mealRotationHideCheckedGroceriesV1','false')" % st); draw(); merged('Cilantro').locator('.grocery-unmerge').click(); p.wait_for_timeout(200)
    row = p.locator('.master-grocery-item', has=p.locator('input[aria-label="2 tbsp chopped fresh cilantro"]')).last; row.locator('.grocery-ingredient-name').click(); assert row.locator('.grocery-recipe-link').is_visible()
    merged('Limes').locator('.grocery-recipe-link').last.click(); p.wait_for_timeout(500); assert ev('!!recipeViewer')
    assert not errors, errors; print('PASS', name); c.close()


if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path='/usr/bin/chromium')
        for n in ('index.html', 'meal-rotation-test.html'): run(b, n)
        b.close()
