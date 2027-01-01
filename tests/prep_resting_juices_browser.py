"""2026-12-15: an ingredient line for juices from the cooked meat ("resting juices from the steak") is not a thing to
defrost; real meat lines (including tuna steaks "in their juice") still are; canned tuna is not (S468). Run: python3 tests/prep_resting_juices_browser.py"""
from playwright.sync_api import sync_playwright
import start_week_window_browser as s

s.fixture.HOOK += '''window.rj=()=>{makeAheadDisplayPrefs.showMakeAheadReminders=true;makeAheadDisplayPrefs.automaticDefrost=true;
 const m=(id,ing)=>({id,name:'t'+id,cat:'Dinner',ingredients:ing,instructions:[{type:'step',text:'Cook.'}]});
 const a=m('rj1',['1½ lb sirloin steak','Resting juices from the steak','1 tbsp pan juices from the roast']),b=m('rj2',['2 tuna steaks in their juice']);
 return {a:defrostItemsText(a),an:automaticPrepSources(a).meats.length,b:automaticPrepSources(b).meats.length}}'''


def run(browser, name):
    c, p, errors, prefix = s.fixture.setup(browser, name, navigation_timeout=30000)
    r = p.evaluate('rj()')
    assert r['an'] == 1 and 'juice' not in r['a'] and 'steak' in r['a'] and r['b'] == 1, r
    assert not errors, errors
    c.close()
    print('PASS', name, 'resting juices line is not a defrost item', flush=True)


if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
        for name in ['index.html', 'meal-rotation-test.html']:
            run(b, name)
        b.close()
