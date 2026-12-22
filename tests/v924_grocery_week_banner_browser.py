"""S249: the Shopping List's week is the plan's own week, not an old saved calendar (legacyCalendar) that stopped moving on.
A 'Next week' choice from an earlier week becomes This week again. Run: python3 tests/v924_grocery_week_banner_browser.py"""
import json
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402
sb.fixture.HOOK += "window.g249={x:src=>eval(src),st:()=>typeof testStorage!=='undefined'?testStorage:localStorage};"

with sync_playwright() as pw:
    browser = pw.chromium.launch()
    for name in ('index.html', 'meal-rotation-test.html'):
        c, p, errors, prefix = sb.open_page(browser, name)
        ev = lambda code: p.evaluate('g249.x(%s)' % json.dumps(code))
        ev("follow126.seed();mealPlans[0].rotationCalendar={...(mealPlans[0].rotationCalendar||{}),legacyCalendar:{weekStart:'2026-10-19',occurrences:{},slots:{}}}")
        week = ev('cookingLocalDate(mealPlanWeekStart(mealPlans[0]))')
        assert week.startswith('2026-11') and ev('groceryWeekStart()') == week, (week, ev('groceryWeekStart()'))
        assert 'Oct' not in ev("groceryWeekBannerText('current')") and 'Nov' in ev("groceryWeekBannerText('current')")
        ev("saveGroceryPeriod('next');applyGroceryWeekRollover()"); assert ev('readGroceryPeriod()') == 'next', 'kept within its week'
        ev("g249.st().setItem('mealRotationGroceryPeriodWeekV1','2026-10-19');applyGroceryWeekRollover()"); assert ev('readGroceryPeriod()') == 'current', 'an old choice rolls over'
        assert not errors, errors
        print('PASS', name); c.close()
    browser.close()
