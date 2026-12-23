"""v937 (D23) Tidy up recipes: a recipe and a spice mix are never listed as possible duplicates.
Run: python3 tests/v937_tidy_mix_pairs_browser.py"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import tidy_recipes_browser as tidy  # noqa: E402  (adds the tidyT hook)

sb = tidy.sb
STEP = [{'type': 'step', 'text': 'Cook it.'}]
MIX = ['1 tsp paprika', '1 tsp garlic powder', '1 tsp onion powder', '1 tsp cumin']


def run(browser, name):
    c, p, errors, prefix = sb.open_page(browser, name)
    add = lambda n, **o: p.evaluate('o=>tidyT.add(o)', {'name': n, 'ingredients': MIX, 'instructions': STEP, **o})
    def mix(n, source, **o):
        return add(n, spiceMix={'source': 'recipe:%s' % source, 'sourceName': n, 'lines': MIX}, **o)
    beef = add('Beef Tips and Rice Recipe', ingredients=['2 lb beef', '2 cups rice'] + MIX)
    mix('Beef Tips and Rice Mix', beef)
    # two copies of a recipe and two copies of its mix: two sets, never one of four
    one, two = add('Pollo Brasa'), add('Pollo Brasa')
    mix('Pollo Brasa Mix', one); mix('Pollo Brasa Mix', two)
    # a seasoning she typed herself can still duplicate a saved mix
    add('Taco Night Seasoning'); mix('Taco Night Seasoning', beef)
    # two mixes with the same spices for different dishes are not duplicates
    big = MIX + ['1 tsp oregano', '1 tsp thyme', '1 tsp rosemary', '1 tsp turmeric']
    mix('Fajita Mix', beef, ingredients=big); mix('Gyro Mix', beef, ingredients=big)
    # a mix whose name still holds clutter is not offered its recipe's plain name
    mix('Pork Bites Recipe by Tasty Mix', beef); add('Pork Chops Recipe')
    dups = p.evaluate('tidyT.f()')['dups']
    assert not any('Beef Tips and Rice Mix' in s for s in dups), dups
    assert dups.count(['Pollo Brasa', 'Pollo Brasa']) == 1 and dups.count(['Pollo Brasa Mix', 'Pollo Brasa Mix']) == 1, dups
    assert not any('Fajita Mix' in s for s in dups), dups
    assert ['Taco Night Seasoning', 'Taco Night Seasoning'] in dups, dups
    p.evaluate('tidyT.groups()'); p.wait_for_timeout(300)
    p.get_by_label('More options for Meal Groups').first.click(); p.wait_for_timeout(200)
    p.get_by_role('button', name='Tidy up recipes').click(); p.wait_for_timeout(400)
    d = p.locator('.tidy-recipes-dialog')
    d.locator('.tidy-job[data-job=dups]').click(); p.wait_for_timeout(300)
    sets = p.locator('.tidy-dup-set')
    mixes = sets.filter(has_text='Pollo Brasa Mix')
    assert mixes.count() == 1 and mixes.get_by_role('button', name='Merge').count() == 0
    assert mixes.get_by_role('button', name='Not duplicates').count() == 1
    plain = sets.filter(has_text='Pollo Brasa').filter(has_not_text='Pollo Brasa Mix')
    assert plain.count() == 1 and plain.get_by_role('button', name='Merge').count() == 1
    p.go_back(); p.wait_for_timeout(300)
    d.locator('.tidy-job[data-job=names]').click(); p.wait_for_timeout(300)
    names = p.locator('.tidy-name-row').all_inner_texts()
    assert any('Pork Chops' in n for n in names) and not any('Pork Bites' in n for n in names), names
    assert not errors, errors
    c.close()


if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for f in ('index.html', 'meal-rotation-test.html'):
            run(b, f); print('PASS', f)
        b.close()
