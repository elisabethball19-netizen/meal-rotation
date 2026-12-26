"""O45 phone failure (2026-12-25): the held group bounced above and below the waiting box instead of landing in it.
Slow touch drags, 2px at a time, all the way to the screen edge and with small finger wobbles, in both directions, with the other section open, closed
or without groups, on two phone heights. On the way in the box is entered once and never left, the page keeps still while inside, and the held group rests inside it.
Run: python3 tests/v1005_group_drop_box_browser.py [index.html|meal-rotation-test.html]  (360px shots in /tmp/v1005)"""
import sys, os; from pathlib import Path; sys.path.insert(0, str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
sb.fixture.HOOK += r'''window.v1005={run:code=>eval(code)};'''
OUT = Path(os.environ.get('V1005_OUT', '/tmp/v1005')); OUT.mkdir(parents=True, exist_ok=True)
LOOK = """()=>{const b=document.querySelector('.group-drop-bar'),g=document.querySelector('.master-group-drag-ghost').getBoundingClientRect(),r=b.getBoundingClientRect();
 return {on:b.classList.contains('group-drop-over'),spot:!!document.querySelector('.group-drop-slot'),shown:getComputedStyle(b).visibility==='visible',scroll:scrollY,bar:[r.left,r.top,r.right,r.bottom],ghost:[g.left,g.top,g.right,g.bottom]}}"""


def run(b, name):
    c, p, errors, _ = sb.open_page(b, name)
    ev = lambda code: p.evaluate('c=>v1005.run(c)', code); cdp = p.context.new_cdp_session(p); wait = p.wait_for_timeout
    touch = lambda kind, x=0, y=0: cdp.send('Input.dispatchTouchEvent', {'type': kind, 'touchPoints': [] if kind == 'touchEnd' else [{'x': x, 'y': y, 'id': 1}]})
    section = lambda g: ev("document.querySelector('#list .master-category-card[data-category=\"%s\"]').closest('.master-group-section').dataset.groupSection" % g)
    shot = lambda label: p.screenshot(path=str(OUT / (name.split('.')[0] + '-' + label + '.png')))
    ev("cats.push('Desserts','Drinks',...'Pasta,Soup,Grill,Tacos,Curry,Pizza,Salads,Stir-fry'.split(','));persist();for(const g of ['Desserts','Drinks','Sides'])if(cats.includes(g))saveMealGroupSettings(g,g,false,false);openMasterCategories()")
    first = ev("weekdayAssignedGroups(cats)[0]")

    def case(group, height, other_open, weekly_open=True, label=None, to_edge=True):
        p.set_viewport_size({'width': 360, 'height': height}); goal = 'other' if section(group) == 'weekly' else 'weekly'
        ev("setGroupPageSectionOpen('other',%s);setGroupPageSectionOpen('weekly',%s);renderList()" % (str(other_open).lower(), str(weekly_open).lower())); wait(300)
        t = p.locator('.master-category-card[data-category="%s"] .master-category-title' % group); t.evaluate("e=>e.scrollIntoView({block:'center'})"); wait(200)
        r = t.bounding_box(); x, y = r['x'] + 60, r['y'] + r['height'] / 2; what = (name, group, height, other_open, weekly_open)
        touch('touchStart', x, y); wait(700); step = 2 if goal == 'other' else -2; seen = []; entered = None; end = height - 3 if goal == 'other' else 3
        while (y < end if step > 0 else y > end):
            y += step; touch('touchMove', x, y); wait(16); s = p.evaluate(LOOK); seen.append((y, s))
            if s['on'] and entered is None:
                entered = y
                for d in (1, -1, 2, -2, 1, 0): touch('touchMove', x, y + d * 2); wait(40); s = p.evaluate(LOOK); seen.append((y + d * 2, s)); assert s['on'], ('a wobble keeps it in', what, y, d, s)
                wait(300); s = p.evaluate(LOOK); seen.append((y, s)); inside(s, what)
                if label: shot(label)
                if not to_edge: break
        ons = [s['on'] for _, s in seen]; assert entered is not None, ('reached the box', what)
        changes = sum(a != b for a, b in zip(ons, ons[1:])); assert changes == 1, ('entered once and stayed', what, [(y, s['on'], s['scroll']) for y, s in seen][-40:])
        still = {round(s['scroll']) for _, s in seen if s['on']}; assert len(still) == 1, ('the page keeps still inside', what, still)
        wait(400); a = p.evaluate(LOOK); wait(400); s = p.evaluate(LOOK); inside(s, what); assert a == s, ('rests', what, a, s)
        touch('touchEnd'); wait(700); assert section(group) == goal, what
        if goal == 'weekly': p.get_by_role('button', name='Cancel weekdays').click(); wait(500)
        p.locator('#undo').evaluate('b=>b.click()'); wait(400); assert section(group) != goal, what

    def inside(s, what):
        b, g = s['bar'], s['ghost']; assert s['shown'] and s['on'] and g[0] > b[0] and g[2] < b[2] and g[1] >= b[1] + 40 and g[3] < b[3], ('inside the box, under its name', what, s); assert not s['spot']

    for height in (740, 640):
        case(first, height, False, label='to-other-%d' % height); case(first, height, True, to_edge=False)
        case('Drinks', height, True, label='to-weekly-%d' % height); case('Drinks', height, True, weekly_open=False)
    p.set_viewport_size({'width': 360, 'height': 740})
    # ---- in and out again: leaving the box puts the group back under the finger, and dropping there changes nothing
    ev("setGroupPageSectionOpen('other',false);renderList()"); p.evaluate('scrollTo(0,0)'); wait(300); before = ev('JSON.stringify([cats,weekdayCategories])')
    r = p.locator('.master-category-card[data-category="%s"] .master-category-title' % first).bounding_box(); x, y = r['x'] + 60, r['y'] + 20; touch('touchStart', x, y); wait(700)
    touch('touchMove', x, y + 20); wait(50); q = p.evaluate(LOOK)['bar']; touch('touchMove', x, q[1] + 20); wait(500); assert p.evaluate(LOOK)['on']; touch('touchMove', x, 330); wait(500); s = p.evaluate(LOOK); assert not s['on'] and s['ghost'][1] < 330 < s['ghost'][3], s
    touch('touchEnd'); wait(500); assert section(first) == 'weekly' and ev('JSON.stringify([cats,weekdayCategories])') == before
    # ---- hovering just above the box still scrolls down through a long page
    r = p.locator('.master-category-card[data-category="%s"] .master-category-title' % first).bounding_box(); x, y = r['x'] + 60, r['y'] + 20; touch('touchStart', x, y); wait(700)
    touch('touchMove', x, y + 20); wait(50); q = p.evaluate(LOOK)['bar']; s0 = p.evaluate('scrollY'); touch('touchMove', x, q[1] - 30); wait(2500); s = p.evaluate(LOOK); assert s['scroll'] > s0 + 60, (s0, s); shot('scrolled'); a = s; wait(400); assert p.evaluate(LOOK) == a, 'comes to rest'
    p.keyboard.press('Escape'); touch('touchEnd'); wait(300)
    # ---- no Other groups at all: the box still waits
    ev("for(const g of cats.filter(g=>!groupUsesRotation(g)))saveMealGroupSettings(g,g,true,false);renderList()"); wait(300)
    if not p.locator('[data-group-section=other] .master-category-card').count(): case(first, 740, False)
    assert not errors, errors; c.close(); print('PASS', name)


if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for n in (sys.argv[1:] or ['index.html', 'meal-rotation-test.html']): run(b, n)
        b.close()
