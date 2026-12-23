"""v757 (S103, D17): Edit recipe section content is indented under its heading; ABC sits beside the serves chip.
Run: python3 tests/v757_editor_indent_browser.py (360px shots in /tmp/v757)"""
import os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
exec((Path(__file__).parent / 'v756_short_editor_browser.py').read_text().split("def shown")[0].split('"""', 2)[2])
OUT = Path(os.environ.get('V757_OUT', '/tmp/v757')); OUT.mkdir(parents=True, exist_ok=True)

with sync_playwright() as pw:
    b = pw.chromium.launch()
    for name in ['index.html', 'meal-rotation-test.html']:
        tag = name.split('.')[0]
        c, p, e, prefix = t.setup(b, name); p.set_viewport_size({'width': 360, 'height': 780})
        p.evaluate('complete121.long()'); p.add_style_tag(content='#aiToast{display:none!important}')
        p.evaluate('h756.open()'); p.wait_for_timeout(600)
        p.evaluate("()=>{document.querySelector('.meal-card-adjusting-warning').hidden=false}")
        warn = p.locator('.meal-card-adjusting-warning'); assert not warn.is_visible()  # S107
        p.locator('#name').click(); p.wait_for_timeout(300); assert not warn.is_visible()
        p.screenshot(path=str(OUT / (tag + '-name.png')))
        p.evaluate('document.activeElement.blur()'); p.wait_for_timeout(300)
        p.get_by_role('button', name='Edit prep time').click(); p.wait_for_timeout(300)
        abc, serves = p.locator('#timeKeyboardMode').bounding_box(), p.locator('.meal-card-time-field').nth(3).bounding_box()
        assert abc['x'] >= serves['x'] + serves['width'] and abs(abc['y'] + abc['height'] / 2 - serves['y'] - serves['height'] / 2) < 6, (abc, serves)
        p.screenshot(path=str(OUT / (tag + '-abc.png')))
        row = p.locator('.meal-card-times').bounding_box()
        assert abs(abc['x'] + abc['width'] - row['x'] - row['width']) < 2, (abc, row)
        assert not p.locator('#editorNeedsTweaking').is_visible()
        p.evaluate('document.activeElement.blur()'); p.wait_for_timeout(300)
        for key in ['recipe', 'notes', 'tags']:
            p.evaluate("k=>{for(const d of document.querySelectorAll('#editor .meal-editor-section'))d.open=d.dataset.editorSection===k}", key); p.wait_for_timeout(400)
            sec = p.locator('[data-editor-section=%s]' % key)
            pad = sec.locator(':scope>.settings-group-content').evaluate('x=>parseFloat(getComputedStyle(x).paddingLeft)')
            assert pad == 0, (key, pad)  # v810: the full-page editor is flush left
            gap = p.evaluate("k=>{const f=document.querySelector('#editor .meal-editor-fields').getBoundingClientRect().right;return f-Math.max(...[...document.querySelectorAll('[data-editor-section='+k+'] :is(button,.settings-chevron)')].filter(x=>x.offsetWidth).map(x=>(x.querySelector('svg')||x).getBoundingClientRect().right))}", key)
            assert gap >= 0, (key, gap)  # v812/v876: the icons themselves (not their 42px tap area) align with the text boxes' right edge
            assert p.evaluate("k=>[...document.querySelectorAll('[data-editor-section='+k+'] button')].every(x=>!x.offsetWidth||x.getBoundingClientRect().right<=innerWidth)", key), (key, 'tap area on the page')
            sec.scroll_into_view_if_needed(); p.screenshot(path=str(OUT / (tag + '-' + key + '.png')))
        assert not e, e
        print(name, 'OK'); c.close()
    b.close()
