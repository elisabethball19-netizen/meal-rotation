"""v623: "Sometimes" links. A linked recipe set to not add its groceries every time stays off the shopping list until its Shop switch
is turned on for that week on the main meal's card. Screenshots in /tmp/v623. Run: python3 tests/v623_sometimes_links_browser.py"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402
OUT = Path('/tmp/v623'); OUT.mkdir(parents=True, exist_ok=True)
sb.fixture.HOOK += r'''window.sl={
 setup:()=>{const sauce={id:id++,name:'Salsa Roja',cat:cats.find(c=>c!==cats[0])||cats[0],rotation:false,ingredients:['4 tomatoes','1 tsp salt'],instructions:[]};meals.push(sauce);
  const plan=mealPlans.find(p=>p.id===activePlanId)||mealPlans[0];const main=meals.find(m=>getDisplayedWeekdayMealsForPlan(plan).some(x=>x.meal.id===m.id&&x.linkedTo==null));
  main.linkedMealIds=[sauce.id];persist();const k='mealRotationSelectedIngredientsV1',s=JSON.parse(localStorage.getItem(k)||'{}');s[String(sauce.id)]=['4 tomatoes'];localStorage.setItem(k,JSON.stringify(s));return [main.id,sauce.id,main.name]},
 sometimes:(p,c)=>setLinkSometimes(p,c,true),
 salsa:sid=>getGroceryContributions(false,'rotation').filter(c=>String(c.mealId)===String(sid)).map(c=>c.original),
 week:()=>{showTop=true;allMealsActive=false;groceryTabActive=false;aiTabActive=false;render()},
 edit:mid=>openEditor(mid,false),
 picked:sid=>grocerySelectionsForMeal(meals.find(m=>m.id===sid),JSON.parse(localStorage.getItem('mealRotationSelectedIngredientsV1')||'{}'))
};'''


def run(browser, name):
    tag = name.split('.')[0]
    c, p, errors, prefix = sb.open_page(browser, name)
    ev = p.evaluate
    mid, sid, mname = ev('sl.setup()')
    assert ev('s=>sl.salsa(s)', sid) == ['4 tomatoes'], 'Always link: on the list'
    ev('([m,s])=>sl.sometimes(m,s)', [mid, sid])
    assert ev('s=>sl.salsa(s)', sid) == [], 'Sometimes link: off the list by default'
    ev('sl.week()'); p.wait_for_timeout(800)
    line = p.locator('.plan-side-line', has_text='Salsa Roja').first
    assert line.count() and 'side-sometimes-off' in line.get_attribute('class'), 'muted on the card front'
    assert p.locator('.plan-side-shop').count() == 0, 'no switch on the card front'
    line.scroll_into_view_if_needed(); p.screenshot(path=str(OUT / (tag + '-week-front.png')))
    # expand the main card and its Salsa side
    p.locator('.plan-meal-card').filter(has_text='Salsa Roja').first.locator('.plan-card-toggle, .plan-expand, button[aria-expanded]').first.click(); p.wait_for_timeout(600)
    row = p.locator('.inline-side-row', has_text='Salsa Roja').first
    top = "(()=>{const r=document.querySelector('.inline-side-row'),h=document.querySelector('.inline-sides-header strong');return Math.round(r.querySelector('.inline-side-name').getBoundingClientRect().top-h.getBoundingClientRect().bottom)})()"
    top_closed = ev(top)
    row.locator('.side-arrow-toggle').click(); p.wait_for_timeout(500)
    assert ev(top) == top_closed, 'v710: the side name does not jump when the card opens'
    row = p.locator('.inline-side-row', has_text='Salsa Roja').first
    assert 'side-sometimes-off' in row.get_attribute('class')
    # v709 (S16): Skip side / Restore side replaces the every-time switch and Make this week
    assert 'I make this every time' not in row.inner_text() and 'Make this week' not in row.inner_text()
    labels = [t.strip() for t in row.locator('.serving-icon-row button').all_inner_texts()]
    assert 'Restore side' in labels and 'Skip side' not in labels and 'Remove side' not in labels, labels
    assert {'Edit recipe', 'Edit groceries', 'Favorite', 'Adjust'} <= set(labels), labels
    assert row.locator('.inline-side-trash').count() == 1, 'trash beside the name'
    assert row.locator('.inline-side-name').evaluate('e=>getComputedStyle(e).textDecorationLine') == 'line-through', 'cleared side is struck through'
    gap = ev("(()=>{const h=document.querySelector('.inline-sides-header strong').getBoundingClientRect(),n=document.querySelector('.inline-side-name').getBoundingClientRect();return Math.round(n.top-h.bottom)})()")
    assert gap <= 14, gap  # v709: tighter space under the Sides header
    note = row.locator('.side-state-note:not(.side-always-tip)')
    assert note.count() == 1 and 'ingredients will not be added to your weekly shopping list until you restore it.' in note.inner_text(), 'v711: cleared note'
    assert 'Restore it any time' not in (p.locator('#aiToast').inner_text() if p.locator('#aiToast').count() else ''), 'no pop-up'
    assert row.locator('.side-always-tip').count() == 1 and 'only this time' in row.locator('.side-always-tip').inner_text(), 'v711: always tip'
    row.scroll_into_view_if_needed(); p.screenshot(path=str(OUT / (tag + '-note-and-tip.png')))
    note.locator('.side-state-note-close').evaluate('e=>e.click()'); assert row.locator('.side-state-note:not(.side-always-tip)').count() == 0, 'note closes'
    row.locator('.side-arrow-toggle').click(); p.wait_for_timeout(400); row.locator('.side-arrow-toggle').click(); p.wait_for_timeout(500)
    assert row.locator('.side-state-note:not(.side-always-tip)').count() == 0, 'v714: a closed note stays closed after collapse/expand'
    p.evaluate('window.scrollTo(0,0)'); p.wait_for_timeout(200); p.screenshot(path=str(OUT / (tag + '-bulb-notes.png')))
    # v711 S19/S23: hiding the always-serve tip hides it for every side; a ? in the Sides row brings it back
    assert p.locator('.side-tips-restore:visible').count() == 1  # the closed cleared note keeps the bulb on
    ev("(()=>{const t=document.querySelector('.side-always-tip').cloneNode(true);t.id='cloneTip';document.body.append(t)})()")  # another expanded card elsewhere on screen
    row.locator('.side-always-tip .side-state-note-close').evaluate('e=>e.click()'); p.wait_for_timeout(400)
    assert ev("document.getElementById('cloneTip').hidden"), 'v713: hides on every card on screen'
    ev("document.getElementById('cloneTip').remove()")
    assert p.locator('.side-always-tip:visible').count() == 0 and p.locator('.side-tips-restore:visible').count() == 1, 'tip hidden, bulb by the calendar icon'
    p.evaluate('window.scrollTo(0,0)'); p.wait_for_timeout(200); p.screenshot(path=str(OUT / (tag + '-bulb.png')))
    row.locator('.side-arrow-toggle').click(); p.wait_for_timeout(400); row.locator('.side-arrow-toggle').click(); p.wait_for_timeout(500)
    assert p.locator('.side-always-tip:visible').count() == 0, 'v713: tip stays closed after collapse and expand'
    p.locator('.plan-tips-restore').evaluate('e=>e.click()'); p.wait_for_timeout(400)
    assert p.locator('.side-always-tip:visible').count() == 1 and p.locator('.side-tips-restore:visible').count() == 0, 'tip back'
    row = p.locator('.inline-side-row', has_text='Salsa Roja').first
    # S22: name centred on the chevron
    cen = ev("(()=>{const r=document.querySelector('.inline-side-row'),n=r.querySelector('.inline-side-name'),c=r.querySelector('.side-arrow-toggle svg')||r.querySelector('.side-arrow-toggle'),rg=document.createRange();rg.selectNodeContents(n);const a=rg.getBoundingClientRect(),b=c.getBoundingClientRect();return [Math.round((a.top+a.bottom)/2),Math.round((b.top+b.bottom)/2)]})()")
    assert abs(cen[0] - cen[1]) <= 1, ('name vs chevron centre', cen)
    ev("document.getElementById('aiToast')?.remove()"); row.scroll_into_view_if_needed(); p.screenshot(path=str(OUT / (tag + '-side-cleared.png')))
    row.get_by_role('button', name='Restore side').evaluate('e=>e.click()'); p.wait_for_timeout(500)
    assert ev('s=>sl.salsa(s)', sid) == ['4 tomatoes'], 'restored: on the list every week'
    assert 'ingredients added to shopping list.' in p.locator('.inline-side-row', has_text='Salsa Roja').first.locator('.side-state-note:not(.side-always-tip)').inner_text(), 'v714: restored note shows although the cleared note was closed'
    rw = p.locator('.inline-side-row', has_text='Salsa Roja').first
    rw.locator('.side-arrow-toggle').click(); p.wait_for_timeout(400); rw.locator('.side-arrow-toggle').click(); p.wait_for_timeout(500)
    assert 'ingredients added to shopping list.' in rw.inner_text(), 'v716: the restored note stays on its side after the card closes and reopens'
    p.locator('.plan-tips-restore').evaluate('e=>e.click()'); p.wait_for_timeout(300)
    row = p.locator('.inline-side-row', has_text='Salsa Roja').first
    assert 'side-sometimes-off' not in (row.get_attribute('class') or '')
    assert 'Skip side' in [t.strip() for t in row.locator('.serving-icon-row button').all_inner_texts()]
    ev("document.getElementById('aiToast')?.remove()"); p.screenshot(path=str(OUT / (tag + '-side-restored.png')))
    row.get_by_role('button', name='Skip side').evaluate('e=>e.click()'); p.wait_for_timeout(300); p.get_by_role('button', name='Until I restore it').click();  # v936: asks for how long
    p.wait_for_timeout(500)
    assert ev('s=>sl.salsa(s)', sid) == [], 'cleared: off the list'
    row = p.locator('.inline-side-row', has_text='Salsa Roja').first
    assert 'side-sometimes-off' in (row.get_attribute('class') or '')
    row.locator('.inline-side-trash').evaluate('e=>e.click()'); p.wait_for_timeout(600)
    p.locator('.inline-sides-header').first.scroll_into_view_if_needed(); p.screenshot(path=str(OUT / (tag + '-empty-sides.png')))
    eb = ev("(()=>{const h=document.querySelector('.inline-sides-header'),b=h.parentElement,r=b.getBoundingClientRect(),t=h.querySelector('strong').getBoundingClientRect();return [Math.round((t.top+t.bottom)/2-r.top),Math.round(r.height/2)]})()")
    assert abs(eb[0]-eb[1])<=2, ('v720: Sides title centred in an empty card', eb)
    assert p.locator('.inline-side-row', has_text='Salsa Roja').count() == 0, 'trash removes the side'
    assert not errors, errors
    print('PASS', name, 'v623 sometimes links')


if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for n in ('index.html', 'meal-rotation-test.html'):
            run(b, n)
        b.close()
