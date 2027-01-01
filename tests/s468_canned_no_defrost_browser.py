"""S468 (Elisabeth 2027-01-01: 'my tuna patties want me to defrost two cans of tuna (which is ridiculous)'): canned, tinned, jarred and pouched meat or fish gets no
automatic defrost reminder; fresh or frozen meat still does, also when its line says 'can' as a verb or names a can of something else.
Run: python3 tests/s468_canned_no_defrost_browser.py"""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
sb.fixture.HOOK += '''window.s468={task:lines=>{makeAheadDisplayPrefs.showMakeAheadReminders=makeAheadDisplayPrefs.automaticDefrost=true;return projectedPreparationTasks({ingredients:lines,instructions:'',marinate:''},new Date())[0]?.description||''}};'''
NO = ['2 cans tuna', '2 (5 oz) cans tuna, drained', '2 (5-ounce cans) tuna', '2 5-oz. cans of tuna', '1 (5 oz) can tuna', '1 can (12 oz) chunk light tuna in water, drained', '1 5 oz can tuna', 'Two cans tuna fish', '1 small can tuna', 'a can of tuna',
      'tuna, 2 cans', 'Tuna (2 cans)', 'tuna - 2 cans, drained', '12 oz tuna, drained', '10 oz tuna in olive oil', 'chunk light tuna', '1 cup drained tuna', '2 tuna packets', '2 cans or pouches tuna', '2 cans tuna or salmon', '2 cans tuna or 1 lb salmon',
      '1 (14.75 oz) can salmon', '2 pouches pink salmon', '1 can chicken', '2 (12.5 oz) cans chunk chicken breast, drained', '1 can corned beef', '1 can roast beef', '1 tin salmon', '1 jar dried beef', '1 (4 oz) can shrimp', '1 can Vienna sausages', '½ can tuna', 'canned chicken', 'jarred tuna fillets']
YES = ['4 tuna steaks', '1 lb ahi tuna', '1 lb salmon fillets', '2 lb chicken breast', '1 lb ground beef (can use turkey)', '1 lb ground beef, browned and drained', '1 lb chicken thighs with 1 can beer', '1 whole chicken (for beer can chicken)',
       '1 lb salmon or 2 cans salmon', '1 lb chicken (or 2 cans chicken)', '1 lb shrimp, peeled', '12 oz bacon', '1 lb Italian sausage', '1 lb frozen cod, thawed and drained', '1 package chicken thighs', '1 lb cod (can be frozen)', 'chicken breasts you can find at any store']


def run(b, name):
    c, p, errors, _ = sb.open_page(b, name); task = lambda *l: p.evaluate('l=>s468.task(l)', list(l))
    bad = [(l, task(l)) for l in NO if task(l)] + [(l, 'NONE') for l in YES if not task(l)]; assert not bad, bad
    assert task('2 cans tuna', '1 lb salmon fillets') == 'Defrost 1 lb salmon fillets', task('2 cans tuna', '1 lb salmon fillets')
    assert not errors, errors; c.close(); print('PASS', name, len(NO), 'without,', len(YES), 'with', flush=True)


if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for n in ['index.html', 'meal-rotation-test.html']: run(b, n)
        b.close()
