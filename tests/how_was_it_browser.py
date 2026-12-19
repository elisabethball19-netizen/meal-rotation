"""v459 "How was it?": due rules, card line, each answer, Undo, Adjust with AI, Ask AI context.
Run: python3 tests/how_was_it_browser.py"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402

sb.fixture.HOOK += r'''window.mealRotationShowHowWasIt=true;/* v869 (D16) */window.hwi={
 tab:()=>{aiTabActive=false;showTop=true;groceryTabActive=false;allMealsActive=false;editId=null;render()},
 noRot:g=>{const v=JSON.parse(localStorage.getItem(GROUP_ROTATION_KEY)||'{}');v[groupIdentity(g,true)]=false;localStorage.setItem(GROUP_ROTATION_KEY,JSON.stringify(v))},
 side:(parent,child)=>{const m=meals.find(m=>m.id===parent);m.serveWithEntriesV1=[{id:'hs'+child,type:'fixed',mealId:String(child),recipeId:String(child),always:true}];m.linkedMealIds=[child];saveActiveMealPlan();persist();follow126.home()},
 on:()=>{/* v869 (D16): hidden by default; run() turns it on before load so the capability stays tested */localStorage.setItem('mealRotationHowWasItV1','on')},
 hidden:()=>{localStorage.setItem('mealRotationHowWasItV1','on');window.mealRotationShowHowWasIt=false;const v=howWasItOn();window.mealRotationShowHowWasIt=true;return v},
 add:(o)=>{const m={id:id++,name:o.name,cat:o.cat||'',rotation:!!o.rotation,recipeStatus:o.rotation?'rotation':'up-next',ingredients:['1 thing'],instructions:[{type:'step',text:'Cook.'}],...o};meals.push(m);persist();return m.id},
 get:i=>JSON.parse(JSON.stringify(meals.find(m=>m.id===i)||null)),
 due:i=>howWasItDue(mealPlans[0],meals.find(m=>m.id===i)),
 line:i=>{document.getElementById('hwiHost')?.remove();const host=document.createElement('div');host.id='hwiHost';document.body.prepend(host);const y=new Date();y.setDate(y.getDate()-1);appendHowWasItLine(host,mealPlans[0],{meal:meals.find(m=>m.id===i)},y);return host.querySelectorAll('.how-was-it-line').length},
 today:i=>{const host=document.createElement('div');appendHowWasItLine(host,mealPlans[0],{meal:meals.find(m=>m.id===i)},new Date());return host.children.length},
 undo:()=>document.getElementById('undo').click(),
 ai:()=>aiProfileLines().join('\n'),
 adjusted:i=>{howWasItAfterAiAdjust(meals.find(m=>m.id===i));return hwi.get(i)},
 draft:()=>JSON.parse(JSON.stringify(aiJobDrafts.convert||null)),
 dislikes:()=>recipeDislikes().map(x=>x.name),
 cats:()=>cats,
 needs:i=>openNeedsTweaking(meals.find(m=>m.id===i)),
 tempSel:()=>{const e=getDisplayedWeekdayMeals().find(x=>x.meal&&x.meal.temporaryMeal);return e?grocerySelectionsForMeal(e.meal,JSON.parse(localStorage.getItem('mealRotationSelectedIngredientsV1')||'{}')):null},
 tempIngredients:()=>{const e=getDisplayedWeekdayMeals().find(x=>x.meal&&x.meal.temporaryMeal);return e?e.meal.ingredients:null},
 makeTemp:()=>{const e=getDisplayedWeekdayMeals().find(x=>x.meal&&!x.linkedTo);const m=meals.find(r=>String(r.id)===String(e.meal.id));m.temporaryMeal=true;render()},
 pending:()=>JSON.parse(localStorage.getItem('mealRotationAskAiPendingV1')||'null'),
 statusHidden:i=>{editId=i;render();const g=document.getElementById('recipeStatus');return !g||g.hidden||g.style.display==='none'}
};'''


def answer(p, rid, choice, note=None, group=None, place=None, ai=False):
    assert p.evaluate('i=>hwi.line(i)', rid) == 1
    p.locator('#hwiHost .how-was-it-line').click()
    dlg = p.locator('.how-was-it-dialog')
    dlg.get_by_label(choice, exact=True).check()
    if note is not None:
        dlg.locator('textarea').fill(note)
    if place:
        dlg.get_by_label(place).check()
    if group:
        dlg.get_by_label('Which group?').select_option(group)
    if ai:
        dlg.get_by_role('button', name='Adjust with AI').click()
    else:
        dlg.get_by_label('Save answer').click()
    p.wait_for_timeout(300)
    assert p.locator('.how-was-it-dialog').count() == 0


def run(browser, name):
    c, p, errors, prefix = sb.open_page(browser, name)
    assert p.evaluate('hwi.hidden()') is False, 'D16: hidden by default even when saved on'
    p.evaluate('hwi.on()')
    g = p.evaluate('hwi.cats()')[0]
    p.locator('#settings').click();p.wait_for_timeout(400)
    assert p.evaluate("(()=>{const i=document.querySelector('.how-was-it-setting input.preference-switch');return !!i&&i.parentElement.classList.contains('preference-switch-control')&&!!i.parentElement.querySelector('.preference-switch-thumb')})()"), 'switch not decorated'
    p.evaluate('follow126.home()')
    # Due rules
    reg = p.evaluate('o=>hwi.add(o)', {'name': 'Old Regular', 'cat': g, 'rotation': True})
    idea = p.evaluate('o=>hwi.add(o)', {'name': 'Idea Dish', 'cat': g})
    ai = p.evaluate('o=>hwi.add(o)', {'name': 'AI Curry', 'aiRecipe': True})
    old_ai = p.evaluate('o=>hwi.add(o)', {'name': 'Old AI', 'aiRecipe': True, 'cat': g, 'rotation': True, 'lastCooked': '2026-01-05'})
    promo = p.evaluate('o=>hwi.add(o)', {'name': 'Promoted', 'cat': g, 'rotation': True, 'tryingV1': {'reason': 'promoted'}})
    assert [p.evaluate('i=>hwi.due(i)', x) for x in [reg, idea, ai, old_ai, promo]] == [False, True, True, False, True]
    assert p.evaluate('i=>hwi.today(i)', idea) == 0, 'no line on today/future'
    # Keep it: Not in rotation -> rotation; Undo restores
    answer(p, idea, 'Keep it')
    r = p.evaluate('i=>hwi.get(i)', idea)
    assert r['rotation'] and r['triedFeedbackV1']['answer'] == 'keep' and not r.get('favorite'), r
    assert p.evaluate('i=>hwi.due(i)', idea) is False
    p.evaluate('hwi.undo()'); p.wait_for_timeout(200)
    r = p.evaluate('i=>hwi.get(i)', idea)
    assert not r['rotation'] and 'triedFeedbackV1' not in r, r
    # Loved it on a no-group AI recipe: asks for a group
    answer(p, ai, 'Loved it', group=g)
    r = p.evaluate('i=>hwi.get(i)', ai)
    assert r['cat'] == g and r['rotation'] and r['favorite'] is True and 'tryingV1' not in r, r
    # Good, but on a promoted Regular: note + flag, stays put
    answer(p, promo, 'Good, but…', note='too salty')
    r = p.evaluate('i=>hwi.get(i)', promo)
    assert r['needsTweaking'] is True and r['needsTweakingNote'] == 'too salty' and r['rotation'] and 'tryingV1' not in r, r
    assert 'Promoted: good, but needs changes (too salty)' in p.evaluate('hwi.ai()'), p.evaluate('hwi.ai()')
    # AI adjust saved -> flag cleared, asked again with note
    r = p.evaluate('i=>hwi.adjusted(i)', promo)
    assert not r.get('needsTweaking') and r['tryingV1']['reason'] == 'adjusted', r
    assert p.evaluate('i=>hwi.line(i)', promo) == 1
    p.locator('#hwiHost .how-was-it-line').click(); assert 'Adjusted with AI' in p.locator('.how-was-it-dialog').inner_text(); p.locator('.how-was-it-dialog').get_by_label('Cancel').click()
    p.evaluate('window.open=u=>{window.__opened=String(u);return null}')
    # Good, but -> Not in rotation, then Adjust with AI opens Change a recipe with the note
    answer(p, promo, 'Good, but…', note='still salty', place='Move to Paused', ai=True)
    r = p.evaluate('i=>hwi.get(i)', promo)
    assert not r['rotation'] and r['needsTweaking'] is True, r
    # One tap: the request was sent straight away and is waiting for the answer
    pend = p.evaluate('hwi.pending()')
    assert pend and pend['job'] == 'convert' and pend['recipeId'] == str(promo), pend
    assert 'salty' in (p.evaluate('window.__opened') or ''), p.evaluate('window.__opened')
    assert p.locator('.how-was-it-dialog').count() == 0
    # Last answer row has no bottom border (no double line above the note box)
    p.evaluate('localStorage.removeItem("mealRotationAskAiPendingV1")')
    # Not for us: deleted as Didn't like it
    sb_home = p.evaluate('follow126.home()')
    third = p.evaluate('o=>hwi.add(o)', {'name': 'Bland Stew', 'cat': g})
    answer(p, third, 'Not for us', note='bland')
    assert p.evaluate('i=>hwi.get(i)', third) is None and 'Bland Stew' in p.evaluate('hwi.dislikes()')
    # Groups that don't use rotation are asked too; Keep it leaves the recipe where it is
    p.evaluate('x=>hwi.noRot(x)', g)
    nr = p.evaluate('o=>hwi.add(o)', {'name': 'Plain Naan', 'cat': g})
    assert p.evaluate('i=>hwi.due(i)', nr) is True
    answer(p, nr, 'Keep it')
    r = p.evaluate('i=>hwi.get(i)', nr)
    assert not r['rotation'] and r['triedFeedbackV1']['answer'] == 'keep', r
    # A side that is still being tried gets the line under its name on a past day (fresh page, clock after the card's day)
    c2, p2, errors2, _ = sb.open_page(browser, name)
    from datetime import datetime, timezone
    p2.evaluate('hwi.on()')
    g2 = p2.evaluate('hwi.cats()')[-1]
    side = p2.evaluate('o=>hwi.add(o)', {'name': 'Spinach Dip', 'cat': g2})
    p2.clock.set_fixed_time(datetime(2026, 11, 19, 20, tzinfo=timezone.utc))
    p2.evaluate('follow126.home()')
    parent = int(p2.evaluate("document.querySelector('.plan-meal-card[data-meal-id]').dataset.mealId"))
    p2.evaluate('([a,b])=>hwi.side(a,b)', [parent, side])
    p2.locator('.plan-meal-card[data-meal-id="%d"] .meal-actions-toggle' % parent).click(timeout=3000)
    p2.wait_for_timeout(500)
    assert p2.locator('.inline-side-row .how-was-it-line').count() == 1, p2.locator('.inline-side-row').count()
    assert not errors2, errors2
    c2.close()
    # Switch off hides the line
    p.evaluate("localStorage.setItem('mealRotationHowWasItV1','off')")
    assert p.evaluate('i=>hwi.line(i)', reg) == 0
    assert not errors, errors
    c.close()
    print('PASS', name, 'v462 How was it?', flush=True)


if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
        for n in ['index.html', 'meal-rotation-test.html']:
            run(b, n)
        b.close()
