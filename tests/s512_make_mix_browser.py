"""S512 (Elisabeth 2027-01-01): yes to 'may be running low', or to making a mix that was never made for a planned meal, puts the ingredients on the Shopping List and tells
Smorgas Chored to plan making it. Both app files: the words, yes, no, Undo, everything at home, the day the next meal needs it, a new jar ending it, no second offer.
Made-up recipes only. Run: python3 tests/s512_make_mix_browser.py [index.html|meal-rotation-test.html]  (360px shots in /tmp/s512)"""
import sys, json; from pathlib import Path; sys.path.insert(0, str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import o19_mix_stock_browser as ms
fm, sb = ms.fm, ms.sb; OUT = Path('/tmp/s512'); OUT.mkdir(parents=True, exist_ok=True)
sb.fixture.HOOK += r'''window.s512={run:code=>eval(code)};'''
NAME = ms.NAME; MIX = 'Shrimp Taco Mix'


def run(b, name):
    c, p, errors, prefix = sb.open_page(b, name); p.set_viewport_size({'width': 360, 'height': 780}); p.set_default_timeout(8000); wait = p.wait_for_timeout; test = 'test' in name
    ev = lambda code: p.evaluate('c=>s512.run(c)', code.replace('localStorage', 'testStorage') if test else code)
    shot = lambda s: p.screenshot(path=str(OUT / (name.split('.')[0] + '-' + s + '.png')))
    p.evaluate('o=>mixT.add(o)', {'name': NAME, 'ingredients': ['1 lb shrimp', '1 tsp chili powder', '1 tsp ground cumin', '½ tsp garlic powder', '½ tsp salt'], 'instructions': fm.STEP('Toss the shrimp with the chili powder, cumin, garlic powder and salt.')})
    ev("mixT.saveRaw(%r,%r)" % (NAME, MIX)); ev('ms.rotate(%r)' % NAME); ev("ms.period('current')"); today = ev('cookingLocalDate(new Date())')
    mix = lambda: ev('JSON.parse(JSON.stringify(ms.mix().spiceMix))'); share = lambda: ev('cookShare()')['mixes'][0]; n = p.locator('.spice-mix-notice:not(.cook-notice)')
    show = lambda: (ev('ms.groceries()'), wait(400)); dlg = p.locator('.add-to-groceries-dialog'); toast = p.locator('.ai-toast, .toast').last
    ev("(()=>{const plan=mealPlans.find(x=>x.id===activePlanId);for(const d of weekdays)if((Array.isArray(weekdayCategories[d])?weekdayCategories[d]:[weekdayCategories[d]]).includes('x'))delete weekdayCategories[d]})()"); show(); assert not n.count()
    days = ev('ms.plan(%r)' % NAME); show(); assert n.locator('.spice-mix-tip-text').inner_text() == MIX + ' hasn’t been made yet. Make it for ' + NAME + '?', n.all_inner_texts(); n.scroll_into_view_if_needed(); shot('1-never-made')
    need = ev('spiceMixNeed(ms.mix())'); assert need['name'] == NAME and need['date'] >= today and 'again' not in share(), need
    # ---- no: this week's answer only
    n.locator('.spice-mix-tip-close').click(); wait(300); assert not n.count() and 'again' not in mix() and mix()['buyAsked'] == ev('spiceMixWeek()'); ev("(()=>{ms.mix().spiceMix.buyAsked='2026-01-01';persist()})()"); show(); assert n.count() == 1
    ev("(()=>{ms.mix().spiceMix.buyAsked=true;persist()})()"); show(); assert n.count() == 1
    # ---- yes, without Smorgas Chored: the groceries, no word of a task
    ev("localStorage.removeItem(COOK_PICKS_KEY);localStorage.removeItem(TASK_CALENDAR_KEY)"); n.locator('.spice-mix-notice-yes').click(); wait(400); add = dlg.locator('.add-to-groceries-now, [aria-label*="Add"]').last
    boxes = dlg.locator('.recipe-bulk-choice input'); [boxes.nth(i).check() for i in range(boxes.count()) if not boxes.nth(i).is_checked()]; shot('2-choose')
    buttons = dlg.locator('.add-to-groceries-actions button'); labels = [buttons.nth(i).get_attribute('aria-label') for i in range(buttons.count())]; cart = buttons.nth(next(i for i, l in enumerate(labels) if l and 'list' in l.lower())); cart.click(); wait(400)
    text = p.locator('body').inner_text(); assert "added to this week's shopping list." in text and 'Smorgas Chored will' not in text; got = len(ev('ms.manual()')); assert got >= 4 and not n.count() and share()['again'] == {'at': mix()['again'], 'need': need['date'], 'meal': NAME}, share()
    # ---- Undo in the message takes all of it back
    p.get_by_role('button', name='Undo').last.click(); wait(400); assert ev('ms.manual()') == [] and 'again' not in mix() and 'again' not in share() and n.count() == 1
    # ---- with Smorgas Chored: the message says so; everything at home: the check is enough
    ev("localStorage.setItem(COOK_PICKS_KEY,JSON.stringify({app:'task-planner',version:1,turns:[]}))"); n.locator('.spice-mix-notice-yes').click(); wait(400); boxes = dlg.locator('.recipe-bulk-choice input'); [boxes.nth(i).uncheck() for i in range(boxes.count()) if boxes.nth(i).is_checked()]
    buttons = dlg.locator('.add-to-groceries-actions button'); save = next(i for i in range(buttons.count()) if 'save' in (buttons.nth(i).get_attribute('aria-label') or '').lower()); buttons.nth(save).click(); wait(400); assert 'Smorgas Chored will plan a day to make the mix.' in p.locator('body').inner_text() and mix()['again'] and ev('ms.manual()') == [] and not n.count(); shot('3-at-home')
    # ---- Smorgas Chored's pick isn't offered a second time; made = done with
    mid = ev('String(ms.mix().id)'); ev("localStorage.setItem(COOK_PICKS_KEY,%s)" % json.dumps(json.dumps({'app': 'task-planner', 'version': 1, 'turns': [{'id': 't1', 'kind': 'mixes', 'date': need['date'], 'picks': [{'id': mid, 'done': False, 'at': '2026-01-01T00:00:00.000Z'}]}]}))); show(); assert not p.locator('.cook-notice').count()
    at = mix()['again']; done = lambda on, t: ev("(()=>{localStorage.setItem(COOK_PICKS_KEY,%s);refreshCookTasks()})()" % json.dumps(json.dumps({'app': 'task-planner', 'version': 1, 'turns': [{'id': 't1', 'kind': 'mixes', 'date': need['date'], 'picks': [{'id': mid, 'done': on, 'at': t}]}]})))
    done(True, ev('new Date().toISOString()')); assert mix()['stock'] and not mix().get('again') and 'again' not in share(); done(False, ev('new Date(Date.now()+5000).toISOString()')); assert 'stock' not in mix() and mix()['again'] == at; ev('spiceMixMade(ms.mix(),8)'); assert not mix().get('again')
    # ---- running low: the first meal the jar can't cover, this week's covered ones left out
    planned = ev('ms.info()')['planned']; ev('ms.setLeft(%s)' % (planned + 2.5)); show(); assert 'may be running low' in n.inner_text(); low = ev('spiceMixNeed(ms.mix())'); print('needs', days, need, low); assert low is None or low['date'] > need['date']
    ev('ms.setLeft(1)'); assert ev('spiceMixNeed(ms.mix())')['date'] == need['date']; show(); n.locator('.spice-mix-notice-yes').click(); wait(400); boxes = dlg.locator('.recipe-bulk-choice input'); boxes.first.check(); buttons = dlg.locator('.add-to-groceries-actions button'); labels = [buttons.nth(i).get_attribute('aria-label') for i in range(buttons.count())]; buttons.nth(next(i for i, l in enumerate(labels) if l and 'list' in l.lower())).click(); wait(400)
    assert 'Smorgas Chored will plan a day to make the mix.' in p.locator('body').inner_text() and share()['again']['need'] == need['date'] and share()['state'] == 'low'; shot('4-low-yes'); p.get_by_role('button', name='Undo').last.click(); wait(400); assert not mix().get('again') and n.count() == 1
    # ---- kept over a reload and in a backup
    ev("spiceMixAnswerNotice(ms.mix(),'low',true)"); p.reload(); wait(1500); assert mix()['again'] and p.evaluate('ms.core()')
    assert not errors, errors; c.close(); print('PASS', name, 's512', flush=True)


if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch(args=['--no-sandbox'])
        for n in sys.argv[1:] or ['index.html', 'meal-rotation-test.html']: run(b, n)
        b.close()
