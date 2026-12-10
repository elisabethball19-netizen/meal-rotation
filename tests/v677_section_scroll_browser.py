"""v677: opening a master list section glides it to the top; closing it does not jump (the header stays where it was,
or the list glides). Uses many recipes so the list can scroll. Run: python3 tests/v677_section_scroll_browser.py"""
import os, sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import v668_master_grocery_browser as t  # noqa: E402

LINES = ['%d cup item%s number%d' % (1, chr(97 + i % 26), i) for i in range(120)] + ['1 lb chicken thighs', '1 cup %s' % 'rice', '2 cups milk']


def run(browser, name):
    c, p, errors, _ = t.sb.open_page(browser, name)
    ev = p.evaluate
    produce = ['1 %s' % w for w in ['onion', 'carrot', 'celery stalk', 'lemon', 'lime', 'avocado', 'tomato', 'potato', 'cucumber', 'zucchini', 'cabbage', 'kale', 'spinach', 'broccoli', 'mushrooms', 'asparagus', 'apple', 'banana', 'pear', 'mango']]
    spices = ['1 tsp %s' % w for w in ['ground cumin', 'paprika', 'garam masala', 'sumac', 'saffron threads', 'star anise', 'gochugaru', 'cardamom pods', 'fennel seed', 'chili powder', 'nutmeg', 'turmeric', 'dried thyme', 'dried oregano', 'bay leaf']]
    ev("o=>mg.add(o)", {'name': 'Big', 'ingredients': produce + spices + ['1 lb chicken thighs', '2 cups milk', '1 cup rice', '1 tbsp soy sauce', '1 tbsp olive oil', '1 cup flour']})
    p.wait_for_timeout(1300); ev('mg.reset()'); ev('mg.open()'); p.wait_for_timeout(400)
    lst = p.locator('.ingredient-master-list')
    gap = lambda title: p.locator('.ingredient-master-cat').filter(has_text=title).evaluate('h=>h.getBoundingClientRect().top-h.closest(".ingredient-master-list").getBoundingClientRect().top')
    p.locator('.ingredient-master-cat-toggle').filter(has_text='Produce').click(); p.wait_for_timeout(900)
    # scroll into Produce, then close it from the pinned header: no snap, the header ends at the top or the list glides
    lst.evaluate('l=>l.scrollTop=300'); p.wait_for_timeout(200)
    samples = []
    p.locator('.ingredient-master-cat-toggle').filter(has_text='Produce').click()
    for _ in range(8):
        samples.append(round(gap('Produce'))); p.wait_for_timeout(80)
    assert abs(samples[-1]) <= 2, samples
    assert p.locator('.ingredient-master-cat-items').count() == 0
    # open Spices lower down: it glides (intermediate positions seen) and ends at the top
    p.locator('.ingredient-master-cat-toggle').filter(has_text='Spices').click()
    moving = []
    for _ in range(8):
        moving.append(round(gap('Spices'))); p.wait_for_timeout(80)
    assert abs(moving[-1]) <= 2 or lst.evaluate('l=>l.scrollTop>=l.scrollHeight-l.clientHeight-1'), moving
    assert len(set(moving)) > 2, ('glides, not jumps', moving)
    assert not errors, errors
    c.close()
    print('PASS', name, 'v677 section scroll', flush=True)


if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
        for n in ['index.html', 'meal-rotation-test.html']:
            run(b, n)
        b.close()
