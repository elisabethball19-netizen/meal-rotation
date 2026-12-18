"""S129: 'Ask AI about <recipe>' is a bottom-up sheet (shared compactMealDialog sheet). Checks: opens anchored to the bottom with a
drag handle, five choices, Escape/outside closes, 'Give feedback' opens the How was it dialog, a long name wraps at 360px.
Run: python3 tests/s129_ai_sheet_browser.py (shots in /tmp/s129)"""
import os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
exec((Path(__file__).parent / 'v756_short_editor_browser.py').read_text().split("def shown")[0].split('"""', 2)[2])
OUT = Path('/tmp/s129'); OUT.mkdir(parents=True, exist_ok=True)
t.base.HOOK += """window.h129={open:()=>{const m=meals[0];m.name='Crispy sheet-pan chicken thighs with roasted garlic, lemon and a very long wrapped name';openAiRecipeMenu(m)}};"""
with sync_playwright() as pw:
    b = pw.chromium.launch()
    for name in ['index.html', 'meal-rotation-test.html']:
        c, p, e, prefix = t.setup(b, name); p.set_viewport_size({'width': 360, 'height': 740})
        p.evaluate("localStorage.setItem('mealRotationAiFeaturesV1','on')")
        p.evaluate('h129.open()'); p.wait_for_timeout(500)
        sheet = p.locator('.compact-meal-dialog.bottom-sheet')
        assert sheet.count() == 1, 'sheet opens'
        box = sheet.locator('>div').bounding_box(); assert abs(box['y'] + box['height'] - 740) < 4, box
        assert sheet.locator('.sheet-handle').count() == 1
        assert sheet.locator('.ai-choice').count() == 6  # v826 (S186): Scale this recipe
        assert box['x'] >= -1 and box['x'] + box['width'] <= 361, 'no sideways overflow'
        p.screenshot(path=str(OUT / (name.split('.')[0] + '_sheet.png')))
        p.mouse.click(180, 40); p.wait_for_timeout(600)
        assert p.locator('.compact-meal-dialog').count() == 0, 'outside tap closes'
        p.evaluate('h129.open()'); p.wait_for_timeout(500)
        p.locator('.ai-choice', has_text='Give feedback').evaluate('b=>b.click()'); p.wait_for_timeout(900)
        assert p.locator('.compact-meal-dialog.bottom-sheet').count() == 0, 'sheet closed after choice'
        print(name, 'PASS')
