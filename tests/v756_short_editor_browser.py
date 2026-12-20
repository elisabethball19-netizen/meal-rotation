"""v756 (S102): Edit recipe has no Serve with; existing recipes also drop the status (v878: Meal Groups is back for them on the full page), new ones keep both.
Saving an existing recipe leaves groups, status and sides alone.
Run: python3 tests/v756_short_editor_browser.py (360px shots in /tmp/v756)"""
import os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
src = (Path(__file__).parent / 'v740_group_row_sides_browser.py').read_text().split("OUT = Path")[0]
exec(src)
OUT = Path(os.environ.get('V756_OUT', '/tmp/v756')); OUT.mkdir(parents=True, exist_ok=True)
STATE = "JSON.stringify(meals.filter(m=>m.id===100||m.linkGroup&&m.linkGroup===meals.find(x=>x.id===100).linkGroup).map(m=>[m.cat,recipeStatus(m),m.serveWith,m.serveWithEntriesV1,m.simpleSides,m.linkedMealIds]))"
t.base.HOOK += "window.h756={state:()=>" + STATE + ",open:()=>openEditor(100),add:()=>addRecipeToGroup(meals.find(m=>m.id===100).cat),name:()=>meals.find(m=>m.id===100).name};"

def shown(p, sel):
    return p.locator(sel).first.is_visible()

with sync_playwright() as pw:
    b = pw.chromium.launch()
    for name in ['index.html', 'meal-rotation-test.html']:
        tag = name.split('.')[0]
        c, p, e, prefix = t.setup(b, name); p.set_viewport_size({'width': 360, 'height': 740})
        p.evaluate('complete121.long()'); p.evaluate('h740.side()')
        p.add_style_tag(content='#aiToast{display:none!important}')
        before = p.evaluate('h756.state()')
        p.evaluate('h756.open()'); p.wait_for_timeout(500)
        assert not shown(p, '[data-editor-section=serve]')
        assert shown(p, '#recipeStatus'), 'v880: In rotation / Paused show under Meal Groups for existing recipes too'
        assert shown(p, '.meal-group-editor-heading'), 'v878: Meal Groups back on the full-page editor'
        p.screenshot(path=str(OUT / (tag + '-existing.png')))
        p.locator('#name').click(); p.locator('#name').fill(p.evaluate('h756.name()') + ' x'); p.locator('#save').click(); p.wait_for_timeout(800)
        assert p.evaluate('h756.name()').endswith(' x')
        assert p.evaluate('h756.state()') == before, (before, p.evaluate('h756.state()'))
        p.evaluate('h756.add()'); p.wait_for_timeout(800)
        assert shown(p, '.meal-group-editor-heading') and shown(p, '#recipeStatus') and not shown(p, '[data-editor-section=serve]')
        p.screenshot(path=str(OUT / (tag + '-new.png')))
        assert not e, e
        print(name, 'OK'); c.close()
    b.close()
