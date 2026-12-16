"""v786 (her 13:05): tapping a to-do's day highlights the meal card where it is when it is already in view; when it is out of view the page
scrolls so the card sits near the middle of the visible page (not at the very top).
Run: python3 tests/v786_todo_scroll_browser.py"""
import os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
exec((Path(__file__).parent / 'v777_chooser_redesign_browser.py').read_text().split("with sync_playwright")[0].replace("OUT = Path(os.environ.get('V777_OUT', '/tmp/v777'))", "OUT = Path('/tmp/v786')"))
t.base.HOOK += """window.h786={days:()=>recipePlanEntries(activePlanId).filter(e=>e.linkedTo==null).map(e=>e.day),go:day=>{const plan=mealPlans.find(p=>p.id===activePlanId),entry=recipePlanEntries(plan.id).find(e=>e.day===day&&e.linkedTo==null);const scheduled=cookingLocalDate(scheduledOccurrenceDate({...entry,planId:plan.id},plan.rotationCalendar));navigateToPreparationMeal({entry,plan,scheduled,preview:false})}};"""
with sync_playwright() as pw:
    b = pw.chromium.launch()
    for name in ['index.html', 'meal-rotation-test.html']:
        tag = name.split('.')[0]
        c, p, e, prefix = t.setup(b, name); p.set_viewport_size({'width': 360, 'height': 740})
        p.add_style_tag(content='#aiToast{display:none!important}')
        p.evaluate('h777.setup()'); p.evaluate('h777.week(0)'); p.wait_for_timeout(400)
        info = lambda: p.evaluate("""()=>{const c=document.querySelector('.preparation-meal-target');if(!c)return null;const r=c.getBoundingClientRect(),n=document.getElementById('mealBottomNav'),b=n?n.getBoundingClientRect().top:innerHeight;return {top:Math.round(r.top),bottom:Math.round(r.bottom),mid:Math.round((r.top+r.bottom)/2),navTop:Math.round(b),y:Math.round(scrollY)}}""")
        # 1 in view: only highlighted, the page does not move
        p.evaluate('window.scrollTo(0,0)'); p.wait_for_timeout(200)
        cards = p.evaluate("""()=>[...document.querySelectorAll('#list [data-rotation-occurrence]')].map(m=>{const c=m.closest('.plan-meal-card,.top-recipe-wrap,.all-meals-day');const r=(c||m).getBoundingClientRect();return [m.textContent.slice(0,20),Math.round(r.top),Math.round(r.bottom)]})""")
        vis = [x for x in cards if x[1] >= 0 and x[2] <= 640]
        assert vis, cards
        day_vis = p.evaluate('h786.days()')
        # find a day whose card is fully in view and one that is below the fold, by trying each day
        results = {}
        for d in day_vis:
            p.evaluate('window.scrollTo(0,0)'); p.wait_for_timeout(250)
            p.evaluate(f'h786.go("{d}")'); p.wait_for_timeout(1300)
            results[d] = info()
        seen = {d: r for d, r in results.items() if r}
        assert seen, results
        inview = [r for r in seen.values() if r['y'] == 0]
        assert all(r['mid'] <= r['navTop']*2/3 + 2 for r in inview), ('only cards above the middle stay put', inview)
        moved = [r for r in seen.values() if r['y'] > 0]
        assert inview, ('some day is highlighted without scrolling', seen)
        for r in moved:
            assert abs(r['mid'] - r['navTop']/2) < 3 or r['y']==0 or r['mid']>r['navTop']/2, ('centered or page end', r)
            pass
        print(name, 'PASS', {d: (r['y'], r['top']) for d, r in seen.items()})
