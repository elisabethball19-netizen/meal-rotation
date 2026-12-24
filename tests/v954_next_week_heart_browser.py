"""v954 (S263): a favorite's closed card shows the watermark heart on Next week too, not only This week; open it goes away, and sides never have one.
Run: python3 tests/v954_next_week_heart_browser.py (360px shots in /tmp/v954)"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
OUT = Path('/tmp/v954'); OUT.mkdir(exist_ok=True)
sb.fixture.HOOK += r"""window.h954={run:c=>{const store=typeof testStorage!=='undefined'?testStorage:localStorage;return eval(c)}};"""

def run(b, name):
    tag = name.split('.')[0]
    c, p, errors, _ = sb.open_page(b, name); p.set_viewport_size({'width': 360, 'height': 780}); p.wait_for_timeout(300)
    ev = lambda code: p.evaluate('c=>h954.run(c)', code)
    # the fixture plans one meal a week: a long name with a "!" next week, both favorites, then neither
    ev("""window.pick=es=>meals.find(m=>m.id===es.find(e=>e.meal&&e.linkedTo==null).meal.id);
      window.both=[pick(getDisplayedWeekdayMealsForPlan(mealPlans.find(p=>p.id===activePlanId))),pick(previewMealPlanAdvance(null,null,activePlanId).entries)];
      both[1].name='Thai Chicken Thukpa with a rather long name that wraps';both[1].needsTweaking=true;0""")
    assert ev('both[0]!==both[1]')
    for on in (False, True):
        ev("for(const m of both)m.favorite=%s;persist();showTop=true;renderList({readOnly:true});0" % str(on).lower())
        for i, week in enumerate(('This week', 'Next week')):
            p.get_by_text(week, exact=True).first.click(); p.wait_for_timeout(500)
            k = p.locator('.plan-meal-card:visible', has_text=ev('both[%d].name' % i)); assert k.count() == 1, week
            assert k.locator('.week-favorite-watermark:visible').count() == int(on), (week, on)
            if on: k.scroll_into_view_if_needed(); p.screenshot(path=OUT / f"{tag}-{week.split()[0]}.png")
    k = p.locator('.plan-meal-card', has=p.locator('.week-favorite-watermark')).first
    k.locator('.meal-actions-toggle').first.click(); p.wait_for_timeout(400); assert p.locator('.plan-card-expanded .week-favorite-watermark:visible').count() == 0 and p.locator('.plan-card-expanded').count(), 'open: the action row has the heart'
    assert not errors, errors; print('PASS', name); c.close()

if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
        for name in ('index.html', 'meal-rotation-test.html'): run(b, name)
        b.close()
