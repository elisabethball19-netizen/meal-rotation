"""S496 (Elisabeth 2027-01-01: sourdough reminders didn't come for a tester's sourdough recipes): a recipe made with starter gets the to-dos it needs, not only one with the words 'sourdough bread'.
Recipes here are made up. Run: python3 tests/s496_sourdough_recipes_browser.py"""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
sb.fixture.HOOK += '''window.s496={tasks:m=>{Object.assign(makeAheadDisplayPrefs,{showMakeAheadReminders:true,automaticSourdough:true});return recipeMakeAheadTasks({instructions:[],...m}).map(t=>t.description)},
 rename:()=>{const m={id:'s496',name:'Plain rolls',ingredients:['1 cup fed starter'],instructions:''},a=s496.tasks({...m,ingredients:['flour']});return [a,s496.tasks({...m,ingredients:['flour'],name:'Sourdough bread'})]},
 today:()=>{const e=getDisplayedWeekdayMealsForPlan(mealPlans[0]).filter(x=>!x.linkedTo).at(-1),m=meals.find(m=>m.id===e.meal.id);Object.assign(m,{name:'Sourdough buns',ingredients:['100 g active sourdough starter'],instructions:'Let the dough rise overnight.',makeAheadTasks:[]});persist();renderList();return scheduledMakeAheadTasks().filter(r=>String(r.entry.meal.id)===String(m.id)).map(r=>r.task.description)}};'''
FEED, BREAD, DOUGH, BATTER = 'Feed the sourdough starter', 'Begin the bread', 'Begin the dough', 'Begin the batter'
hand = lambda text: [{'id': 'h', 'description': text, 'daysBefore': 1}]
CASES = [
    ('words as before', dict(name='Tomato soup', ingredients=['4 slices sourdough bread']), [FEED, BREAD]),
    ('S497 served with', dict(name='Lentil soup', ingredients=['1 cup lentils'], instructions='Simmer. Serve hot with my garlic sourdough bread!'), []),
    ('S497 for serving', dict(name='Lentil soup', ingredients=['sourdough bread, for serving'], instructions=''), []),
    ('S497 served with, but also baked', dict(name='Sourdough bread', ingredients=[], instructions='Serve the sourdough bread with butter.'), [FEED, BREAD]),
    ('S497 the step after it counts', dict(name='Lentil soup', ingredients=[], instructions='Serve hot. Toast the sourdough bread.'), [FEED, BREAD]),
    ('title with a word between', dict(name='Sourdough Country Loaf', ingredients=[]), [FEED, BREAD]),
    ('active starter, overnight', dict(name='Sourdough buns', ingredients=['100 g active sourdough starter'], instructions='Let the dough rise overnight.'), [FEED, DOUGH]),
    ('hours, range', dict(name='Sourdough focaccia', ingredients=['1 cup sourdough starter'], instructions='Let the dough rest 8 to 12 hours.'), [FEED, DOUGH]),
    ('levain', dict(name='Country rolls', ingredients=['200 g levain'], instructions='Rest the dough 10 hours.'), [FEED, DOUGH]),
    ('plain starter, sourdough in the title', dict(name='Sourdough bagels', ingredients=['1/2 cup starter'], instructions=''), [FEED, DOUGH]),
    ('discard, overnight batter', dict(name='Sourdough waffles', ingredients=['1 cup sourdough starter unfed/discard', '1 tsp baking soda'], instructions='Cover the batter for 12 hours.'), [BATTER]),
    ('discard, same day', dict(name='Sourdough pizza', ingredients=['1 cup sourdough discard'], instructions='Let the dough rise 2 to 4 hours. Keeps up to 12 hours.'), []),
    ('fed or discard, same day', dict(name='Sourdough cake', ingredients=['1 cup sourdough starter ripe (fed) or discard', '1 tsp baking soda'], instructions='Rest 2 hours.'), []),
    ('baking powder, same day', dict(name='Sourdough dumplings', ingredients=['1 cup sourdough starter', '2 tsp baking powder'], instructions='Whisk the dough and simmer.'), []),
    ('feeding hours are no rising time', dict(name='Sourdough flatbread', ingredients=['1 cup active sourdough starter'], instructions='Feed your starter 12 hours before. Rest the dough 1 hour.'), [FEED]),
    ('no sourdough at all', dict(name='Yogurt', ingredients=['1 packet yogurt starter'], instructions='Leave overnight.'), []),
    ('a starter dish', dict(name='Shrimp starter', ingredients=['1 lb shrimp'], instructions='Chill overnight.'), []),
    ('own start, with a typo', dict(name='Sourdough rolls', ingredients=['1 cup active sourdough starter'], instructions='Rise overnight.', makeAheadTasks=hand('Star bread dough')), ['Star bread dough', FEED]),
    ('own levain', dict(name='Sourdough rolls', ingredients=['1 cup active sourdough starter'], instructions='Rise overnight.', makeAheadTasks=hand('Start levain')), ['Start levain', DOUGH]),
    ('own feeding', dict(name='Sourdough rolls', ingredients=['1 cup active sourdough starter'], instructions='Rise overnight.', makeAheadTasks=hand('Feed starter')), ['Feed starter', DOUGH]),
]


def run(b, name):
    c, p, errors, _ = sb.open_page(b, name)
    bad = [(t, got) for t, m, want in CASES for got in [p.evaluate('m=>s496.tasks(m)', m)] if got != want]; assert not bad, bad
    assert p.evaluate('s496.rename()') == [[], [FEED, BREAD]], 'a new title counts at once'
    assert p.evaluate('s496.today()')[:2] == [FEED, DOUGH], p.evaluate('s496.today()')
    assert not errors, errors; c.close(); print('PASS', name, len(CASES), flush=True)


if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for n in ['index.html', 'meal-rotation-test.html']: run(b, n)
        b.close()
