"""v617: the Mixes group splits into In rotation / Paused following each mix's parent recipe (display only). Screenshot in /tmp/v617."""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402
OUT = Path('/tmp/v617'); OUT.mkdir(parents=True, exist_ok=True)
sb.fixture.HOOK += r'''window.mx7={
 add:o=>{const m={id:id++,cat:o.cat||cats[0],rotation:true,ingredients:[],instructions:[],...o};meals.push(m);persist();return m.id},
 save:n=>saveSpiceMixes([{cand:spiceMixCandidate(meals.find(m=>m.name===n)),name:n+' Mix'}]),
 pause:n=>{meals.find(m=>m.name===n).rotation=false;persist()},
 groups:()=>{showTop=false;groceryTabActive=false;aiTabActive=false;allMealsActive=false;render()},
 sectionOf:n=>spiceMixStatus(meals.find(m=>m.name===n))
};'''
STEP = lambda *t: [{'type': 'step', 'text': x} for x in t]
ING2 = ['1 lb beef', '2 tsp ground coriander', '1 tsp turmeric', '1 tsp dried oregano', '1 tsp onion powder', '½ tsp salt']
ING = ['1 lb shrimp', '1 tsp chili powder', '1 tsp ground cumin', '½ tsp garlic powder', '½ tsp smoked paprika', '½ tsp salt']


def run(browser, name):
    tag = name.split('.')[0]
    c, p, errors, prefix = sb.open_page(browser, name)
    ev = p.evaluate
    for n, ing, step in (('Shrimp Tacos', ING, 'Toss with chili powder, cumin, garlic powder, smoked paprika and salt.'), ('Beef Tacos', ING2, 'Mix the coriander, turmeric, oregano, onion powder and salt into the beef.')):
        ev('o=>mx7.add(o)', {'name': n, 'ingredients': ing, 'instructions': STEP(step)})
        ev("n=>mx7.save(n)", n)
    ev("mx7.pause('Beef Tacos')")
    assert ev("mx7.sectionOf('Shrimp Tacos Mix')") == 'rotation' and ev("mx7.sectionOf('Beef Tacos Mix')") == 'up-next'
    ev('mx7.groups()'); p.wait_for_timeout(700)
    card = p.locator('.master-category-card[data-category="Mixes"]')
    if not card.locator('.master-category-title').first.is_visible():
        p.locator('.master-group-section-name', has_text='Other meal groups').first.click(); p.wait_for_timeout(500)
    card.locator('.master-category-title').first.click(); p.wait_for_timeout(500)
    rot = card.locator('[data-recipe-section="rotation"]'); pau = card.locator('[data-recipe-section="up-next"]')
    assert rot.count() == 1 and pau.count() == 1, 'both sections show'
    assert 'Shrimp Tacos Mix' in rot.inner_text() and 'Beef Tacos Mix' not in rot.inner_text()
    lab = pau.locator('.master-category-group-label')
    if lab.get_attribute('aria-expanded') != 'true':
        lab.click(); p.wait_for_timeout(300)
    assert 'Beef Tacos Mix' in pau.inner_text(), 'paused mix sits under Paused'
    p.screenshot(path=str(OUT / (tag + '-mixes.png')))
    assert not errors, errors
    c.close(); print('PASS', name, 'v617 mixes split by parent status')


with sync_playwright() as pw:
    b = pw.chromium.launch()
    for n in ('index.html', 'meal-rotation-test.html'):
        run(b, n)
    b.close()
