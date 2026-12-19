"""v858: the meal hand-off 'sharedHandoffV1:mealTodos' (version 1) also carries meals: [{date, planId, plan, mealId, name, sides}] for
today through today+6, every meal tab in tab order, matching what the This Week cards show (main meal and its sides, no group label);
days after the tab's week come from its next-week preview. Both app files (the test app writes inside its sandbox).
Run: python3 tests/v858_meal_handoff_meals_browser.py"""
import sys, json
from pathlib import Path
from datetime import datetime, timezone
sys.path.insert(0, str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
sb.fixture.HOOK += r'''window.h858={
 write:()=>{writeMealTodoHandoff();return true},
 plans:()=>mealPlans.map(p=>[String(p.id),p.name]),
 tabs:on=>{showMealPlanTabs=on;persist();return showMealPlanTabs},
 addPlan:name=>{const copy=JSON.parse(JSON.stringify(mealPlans.find(p=>p.id===activePlanId)));copy.id='plan-'+name.toLowerCase();copy.name=name;mealPlans.push(copy);showMealPlanTabs=true;saveActiveMealPlan(false);persist();return copy.id},
 swap:()=>{follow126.manual();saveActiveMealPlan(false);persist();return ['Tuesday',meals.find(m=>String(m.id)==='3').name]},
 link:()=>{follow126.rules();const p=mealPlans[0],e=getDisplayedWeekdayMealsForPlan(p).find(x=>!x.linkedTo&&!x.servingParentId);return [e.meal.name,servingSides(p,e,getDisplayedWeekdayMealsForPlan(p)).map(x=>x.name||(meals.find(m=>String(m.id)===String(x.mealId||x.recipeId))||{}).name)]},
 cards:(pv=false)=>[...document.querySelectorAll(pv?'#list .plan-meal-card.preview-plan-card:not(.empty-plan-card)':'#list .plan-meal-card[data-week-row]:not(.empty-plan-card)')].filter(c=>c.querySelector('.mealname')).map(c=>({date:c.dataset.date,name:c.querySelector('.mealname').textContent,sides:[...c.querySelectorAll('.plan-linked-names > span, .plan-linked-names .plan-side-heading > button:first-child')].map(x=>x.textContent)})),
 group:()=>[...document.querySelectorAll('#list .plan-card-group')].map(x=>x.textContent),
 activate:pid=>{activePlanId=pid;const p=mealPlans.find(x=>x.id===pid);weekdayCategories=JSON.parse(JSON.stringify(p.weekdayCategories));weekdayMealOverrides={...p.weekdayMealOverrides};weekdayRecipeFilters=JSON.parse(JSON.stringify(p.weekdayRecipeFilters||{}));render();return true}
};'''


def run(b, name):
    c, p, errors, _ = sb.open_page(b, name)
    sandbox = name == 'meal-rotation-test.html'
    key = ('mealRotationTestSandboxV1:' if sandbox else '') + 'sharedHandoffV1:mealTodos'
    def raw(k=key):
        for o in c.storage_state()['origins']:
            for it in o['localStorage']:
                if it['name'] == k: return it['value']
    def hand():
        p.evaluate('h858.write()'); return json.loads(raw())
    ev = p.evaluate
    h = hand(); print(name, json.dumps(h['meals'])[:500])
    assert h['version'] == 1 and isinstance(h['meals'], list) and h['meals'], h
    if sandbox: assert raw('sharedHandoffV1:mealTodos') is None, 'test app never writes the real key'
    today, last = h['today'], '2026-11-22'
    assert all(today <= m['date'] <= last for m in h['meals']), [m['date'] for m in h['meals']]
    assert all(set(m) == {'date', 'planId', 'plan', 'mealId', 'name', 'sides', 'sideIds'} for m in h['meals'])
    def same_as_cards():
        cards = [x for x in ev('h858.cards()') if today <= x['date'] <= last]
        mine = [{'date': m['date'], 'name': m['name'], 'sides': m['sides']} for m in h['meals'] if m['planId'] == ev('activePlanId' if not sandbox else 'h858.plans()[0][0]')]
        return cards, mine
    cards, mine = same_as_cards(); assert cards == mine, (cards, mine)
    groups = ev('h858.group()'); assert not any(m['name'] in groups for m in h['meals']), 'no group label as a name'
    # a linked recipe side shows under its meal, like the card
    main, sides = ev('h858.link()'); p.wait_for_timeout(300); h = hand(); print(name, 'sides', main, sides)
    row = [m for m in h['meals'] if m['name'] == main][0]; assert row['sides'] and set(row['sides']) <= set(sides) and 'Butter' in row['sides'], (row, sides)
    cards, mine = same_as_cards(); assert cards == mine, (cards, mine)
    # a swap changes it (written from the plan save, no extra call)
    sw = ev('h858.swap()')
    if sw:
        p.wait_for_timeout(1500); h = json.loads(raw()); assert any(m['name'] == sw[1] for m in h['meals']), (sw, h['meals'])
        cards, mine = same_as_cards(); assert cards == mine, (cards, mine)
    # a second tab: both tabs, tab order within a day
    pid = ev("h858.addPlan('Lunch')"); h = hand()
    tabs = [m['plan'] for m in h['meals']]; assert 'Lunch' in tabs, tabs
    for d in sorted({m['date'] for m in h['meals']}):
        order = [m['planId'] for m in h['meals'] if m['date'] == d]; ids = [x[0] for x in ev('h858.plans()')]
        assert order == sorted(order, key=ids.index), (d, order)
    # tabs off: only the shown plan
    ev('h858.tabs(false)'); h = hand(); assert {m['planId'] for m in h['meals']} == {ev('h858.plans()[0][0]')} or len({m['planId'] for m in h['meals']}) == 1
    ev('h858.tabs(true)')
    # Friday: the last days come from next week's preview
    p.clock.set_fixed_time(datetime(2026, 11, 20, 20, tzinfo=timezone.utc)); h = hand()
    assert h['today'] == '2026-11-20', h['today']
    dates = sorted({m['date'] for m in h['meals']}); print(name, 'friday', dates)
    assert dates[0] >= '2026-11-20' and dates[-1] <= '2026-11-26' and any(d > '2026-11-23' for d in dates), dates
    ev('follow126.home(1)'); p.wait_for_timeout(400)
    nxt = [x for x in ev('h858.cards(true)') if '2026-11-24' <= x['date'] <= '2026-11-26']
    mine = [{'date': m['date'], 'name': m['name'], 'sides': m['sides']} for m in h['meals'] if m['planId'] == 'original' and m['date'] >= '2026-11-24']
    assert nxt == mine and nxt, ('next week cards', nxt, mine)
    assert not errors, errors
    c.close(); print(name, 'PASS')


with sync_playwright() as pw:
    b = pw.chromium.launch()
    for n in ['index.html', 'meal-rotation-test.html']:
        run(b, n)
    b.close()
