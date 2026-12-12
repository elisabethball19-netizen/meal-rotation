"""v727 (S42): the Adjust icon sits right after the last word of a This Week meal name.
Screenshots in /tmp/v727. Run: python3 tests/v727_adjust_icon_name_browser.py"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402
OUT = Path('/tmp/v727'); OUT.mkdir(parents=True, exist_ok=True)
sb.fixture.HOOK += r'''window.ai7={setup:(name)=>{const plan=mealPlans.find(p=>p.id===activePlanId)||mealPlans[0];const main=meals.find(m=>getDisplayedWeekdayMealsForPlan(plan).some(x=>x.meal.id===m.id&&x.linkedTo==null));main.name=name;main.needsTweaking=true;renderList();return main.id}};'''
NAMES = ['Puerto Rican Garlic-Citrus Roast Chicken', 'Chili-Garlic Broth Bowls', 'Roast']


def run(browser, name):
    tag = name.split('.')[0]
    c, p, errors, prefix = sb.open_page(browser, name)
    ev = p.evaluate
    for i, n in enumerate(NAMES):
        ev('ai7.setup(%r)' % n)
        p.wait_for_timeout(500)
        info = ev("""(()=>{const card=[...document.querySelectorAll('.plan-meal-card')].find(c=>c.querySelector('.mealname')&&c.querySelector('.week-name-needs'));if(!card)return null;
          const nm=card.querySelector('.mealname'),ic=card.querySelector('.week-name-needs'),tail=card.querySelector('.week-name-tail')||nm;
          const ir=ic.getBoundingClientRect(),tr=(()=>{const t=[...tail.childNodes].filter(n=>n.nodeType===3).pop(),r=document.createRange();r.selectNodeContents(t);return r.getBoundingClientRect()})();
          const old=card.querySelector('.plan-card-recipe>.needs-tweaking-icon');
          return {inside:nm.contains(ic),old:!!old,iconTop:Math.round(ir.top),iconBottom:Math.round(ir.bottom),wordTop:Math.round(tr.top),wordBottom:Math.round(tr.bottom),gap:Math.round(ir.left-tr.right),lines:Math.round(nm.getBoundingClientRect().height/22)}})()""")
        print(tag, n, info)
        assert info and info['inside'] and not info['old'], info
        assert -2 <= info['gap'] <= 10, ('icon right after the last word', info)
        assert info['iconTop'] >= info['wordTop'] - 10 and info['iconBottom'] <= info['wordBottom'] + 10, ('same line as the last word', info)
        card = p.locator('.plan-meal-card').filter(has=p.locator('.week-name-needs')).first
        card.scroll_into_view_if_needed(); p.screenshot(path=str(OUT / ('%s-%d.png' % (tag, i))))
    assert not errors, errors
    c.close()


with sync_playwright() as pw:
    b = pw.chromium.launch()
    for page in ('index.html', 'meal-rotation-test.html'):
        run(b, page)
    b.close()
print('PASS v727')
