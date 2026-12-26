"""S313: on the Shopping List the check box and the right-hand icon are level with the first line of the name, closed and open, one list and by meal, at every text size.
Both app files. Run: python3 tests/v1034_first_line_browser.py"""
import json, sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
sb.fixture.HOOK += "window.h1034={x:src=>eval(src)};"
OUT = Path('/tmp/v1034'); OUT.mkdir(exist_ok=True)
LINES = ['2 tbsp freshly grated ginger or Ginger paste', '1 tsp fresh ginger', '2 stalks lemongrass, bruised and cut into large pieces, or 2–4 tsp lemongrass paste', '2–4 tsp lime juice', 'Lime wedges', 'Potatoes']
MEASURE = """()=>[...document.querySelectorAll('.master-grocery-list .master-grocery-item')].filter(r=>r.getClientRects().length).map(r=>{const n=r.querySelector('.grocery-ingredient-name,.manual-grocery-text>span:first-child'),g=document.createRange();g.selectNodeContents(n);const l=g.getClientRects()[0],mid=b=>(b.top+b.bottom)/2,c=r.querySelector('input[type=checkbox]').getBoundingClientRect(),a=[...r.querySelectorAll('.grocery-row-actions>*,:scope>.grocery-shopping-link')].find(e=>e.getClientRects().length);
 return {name:n.textContent.slice(0,30),check:mid(c)-mid(l),icon:a?mid(a.getBoundingClientRect())-mid(l):0,h:r.getBoundingClientRect().height}})"""


def run(browser, name):
    app = name.split('.')[0]; st = 'testStorage' if 'test' in name else 'localStorage'
    c, p, errors, _ = sb.open_page(browser, name, height=900)
    ev = lambda code: p.evaluate('h1034.x(%s)' % json.dumps(code))
    def draw(): ev("showTop=true;allMealsActive=false;aiTabActive=false;groceryTabActive=true;editId=null;renderList({readOnly:true})"); p.wait_for_timeout(200)
    ev("""(()=>{const m=getDisplayedWeekdayMealsForPlan(mealPlans[0])[0].meal,sel={};meals.forEach(x=>{x.ingredients=[];sel[String(x.id)]=[]});m.ingredients=%s;sel[String(m.id)]=[...m.ingredients];%s.setItem('mealRotationSelectedIngredientsV1',JSON.stringify(sel));%s.setItem('mealRotationShoppingLinksV1','walmart');syncIngredientMaster()})()""" % (json.dumps(LINES), st, st))
    ev('saveManualGroceryItems(%s)' % json.dumps([{'id': 't1', 'text': 'Paper towels', 'checked': False}, {'id': 't2', 'text': 'A long typed item for the party on Saturday that has to wrap to a second line', 'checked': True}]))
    for size in ('', 'large'):
        if size: p.evaluate("()=>{document.body.dataset.mealTextSize='large';document.body.style.setProperty('--meal-text-factor','1.3')}")
        for view in ('combined', 'meal'):
            ev("%s.setItem('mealRotationGroceryViewV1','%s')" % (st, view)); draw()
            for opened in (False, True):
                if opened:
                    if view == 'meal': continue
                    for n in p.locator('.master-grocery-list .grocery-ingredient-name[aria-expanded=false]').all():
                        if n.is_visible(): n.click()
                rows = p.evaluate(MEASURE); assert len(rows) >= 6
                p.screenshot(path=str(OUT / ('%s-%s%s%s.png' % (app, view, '-open' if opened else '', size))))
                bad = [r for r in rows if abs(r['check']) > 1.6 or abs(r['icon']) > 1.6]; assert not bad, (view, opened, bad)
                if not opened: assert all(r['h'] <= 46 for r in rows if r['name'] in ('Potatoes', 'Paper towels')), rows
    assert p.evaluate('document.documentElement.scrollWidth<=innerWidth') and not errors, errors; print('PASS', name); c.close()


if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path='/usr/bin/chromium')
        for n in ('index.html', 'meal-rotation-test.html'): run(b, n)
        b.close()
