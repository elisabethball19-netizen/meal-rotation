"""v782: Change meal list hides tabs+search on scroll down and brings them back on the first scroll up; Last cooked gap equals the next-meal
note gap on flagged rows; Swap day picked row uses a box-shadow that follows the rounded row; Ask AI sheet rows are flush-left divider rows.
Run: python3 tests/v781_fixes_browser.py (shots in /tmp/v782)"""
import os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
exec((Path(__file__).parent / 'v777_chooser_redesign_browser.py').read_text().split("with sync_playwright")[0].replace("OUT = Path(os.environ.get('V777_OUT', '/tmp/v777'))", "OUT = Path('/tmp/v782')"))
t.base.HOOK += """window.h781={many:()=>{for(let i=1;i<=14;i++)meals.push({id:9300+i,cat:'Soup',name:'Extra soup '+i,rotation:true,ingredients:['1 onion'],prep:'',cook:'',total:'',instructions:['Cook'],lastCooked:'2026-11-0'+(i%9+1)+'T12:00:00',needsTweaking:i%2==0});persist();renderList()},
 ai:()=>{const m=meals[0];m.name='Crispy sheet-pan chicken thighs with roasted garlic and lemon';openAiRecipeMenu(m)}};"""
with sync_playwright() as pw:
    b = pw.chromium.launch()
    for name in ['index.html', 'meal-rotation-test.html']:
        tag = name.split('.')[0]
        c, p, e, prefix = t.setup(b, name); p.set_viewport_size({'width': 360, 'height': 740})
        p.add_style_tag(content='#aiToast{display:none!important}')
        p.evaluate('h777.setup()'); p.evaluate('h781.many()'); p.evaluate('h777.week(0)'); p.wait_for_timeout(400)
        p.evaluate('h777.choose("Wednesday","Soup")'); p.wait_for_timeout(600)
        top = p.locator('.weekday-chooser-top'); lst = p.locator('.weekday-meal-picker-list')
        p.screenshot(path=str(OUT / (tag + '_dbg.png'))); assert top.count()==1 and top.is_visible(), 'tabs+search visible at first'
        p.screenshot(path=str(OUT / (tag + '_open.png')))
        # Last cooked gap: same on a flagged and an unflagged row
        gaps = p.evaluate('''()=>[...document.querySelectorAll('.weekday-meal-picker .weekday-meal-choice')].map(r=>{const c=r.querySelector('.weekday-choice-cooked');if(!c)return null;const rg=document.createRange();rg.selectNodeContents(r.firstElementChild);return Math.round(c.getBoundingClientRect().top-r.firstElementChild.getBoundingClientRect().bottom)}).filter(x=>x!==null)''')
        assert gaps and max(gaps) - min(gaps) <= 2, ('Last cooked gap equal on flagged and plain rows', gaps)
        tr = lambda: p.evaluate("()=>{const m=new DOMMatrix(getComputedStyle(document.querySelector('.weekday-chooser-top')).transform);return Math.round(m.m42)}")
        h = top.evaluate('e=>e.offsetHeight')
        assert lst.evaluate('l=>parseInt(l.style.paddingTop)') == h, 'list is padded below the tabs + search'
        y0 = lst.evaluate('l=>l.scrollTop'); assert tr() == 0
        lst.evaluate('l=>{l.scrollTop+=40}'); p.wait_for_timeout(120)
        assert tr() == -40, ('slides up exactly as far as the list scrolled', tr())
        lst.evaluate('l=>{l.scrollTop+=40}'); p.wait_for_timeout(120)
        assert tr() == -80
        lst.evaluate('l=>{l.scrollTop+=400}'); p.wait_for_timeout(120)
        assert tr() == -h, ('fully away after scrolling past its height', tr(), h)
        p.screenshot(path=str(OUT / (tag + '_hidden.png')))
        lst.evaluate('l=>{l.scrollTop-=30}'); p.wait_for_timeout(120)
        assert tr() == -h + 30, ('comes back at the same rate on scroll up', tr())
        lst.evaluate('l=>{l.scrollTop=0}'); p.wait_for_timeout(120)
        assert tr() == 0, 'fully back at the top'
        lst.evaluate('l=>{l.scrollTop=300}'); p.wait_for_timeout(120)
        p.locator('.weekday-meal-picker input[type=search]').focus(); p.wait_for_timeout(150)
        assert tr() == 0, 'search focused: shown'
        lst.evaluate('l=>{l.scrollTop+=200}'); p.wait_for_timeout(120)
        assert tr() == 0, 'search in use stays visible'
        p.evaluate('document.activeElement.blur()')
        p.get_by_role('button', name='Cancel').evaluate('b=>b.click()'); p.wait_for_timeout(400)
        # Ask AI sheet rows
        p.evaluate('h781.ai()'); p.wait_for_timeout(500)
        rows = p.locator('.ai-recipe-menu .ai-choice')
        assert rows.count() == 5
        st = rows.nth(1).evaluate('b=>{const s=getComputedStyle(b);return [s.borderTopWidth,s.borderLeftWidth,s.textAlign,s.backgroundColor,s.borderRadius]}')
        assert st[0] == '1px' and st[1] == '0px' and st[2] in ('left', 'start') and st[3] == 'rgba(0, 0, 0, 0)', st
        assert rows.nth(0).evaluate('b=>getComputedStyle(b).borderTopWidth') == '0px'
        assert p.locator('.ai-recipe-menu .ai-job-icon').count() == 5 and 'Would I like it?' in p.locator('.ai-recipe-menu').inner_text()
        p.screenshot(path=str(OUT / (tag + '_ai.png')))
        print(name, 'PASS')
