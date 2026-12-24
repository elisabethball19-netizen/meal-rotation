"""v950 (S5): a step with several times, or a range such as '2 to 3 minutes', opens the Start a timer sheet; either end of a range can be picked.
One exact time still starts right away. Run: python3 tests/v950_timer_choice_browser.py (360px shots in /tmp/v950t)"""
from pathlib import Path
import recipe_cooking_timer_browser as t
from playwright.sync_api import sync_playwright
OUT = Path('/tmp/v950t'); OUT.mkdir(exist_ok=True)
t.f.EXTRA += '''window.h950={set:s=>{const m=meals.find(m=>m.id===1);m.instructions=s;persist()},clear:()=>{for(const x of [...cookingTimers])cancelCookingTimer(x.id)},count:()=>cookingTimers.length,
 rows:x=>{const d=recipeCookingDurations(x);return d.map(q=>[q.ms/1000,q.maxMs/1000,cookingDurationWords(x,q,d)])},finish:()=>requestCookingTimerCompletion()};'''
WORDS = {
    'Bake 1 hour and 30 minutes, then rest for 5 minutes.': [[5400, 5400, 'Bake 1 hour and 30 minutes'], [300, 300, 'Rest for 5 minutes']],
    'Sear for 2 to 3 minutes per side, or 5 minutes total.': [[120, 180, 'Sear for 2 to 3 minutes per side'], [300, 300, '5 minutes total']],
    'After 10 minutes, stir and cook another 5-7 minutes.': [[600, 600, 'After 10 minutes, stir'], [300, 420, 'Stir and cook another 5-7 minutes']],
    'Bake 1-1/2 hours.': [[5400, 5400, 'Bake 1-1/2 hours']], 'Bake 1½–2 hours.': [[5400, 7200, 'Bake 1½–2 hours']],
    'Rest 1 hour to 90 minutes': [[3600, 5400, 'Rest 1 hour to 90 minutes']], 'Cook 5-5 minutes.': [[300, 300, 'Cook 5-5 minutes']],
    'Cook 1 hour 10-15 minutes until tender': [[4200, 4500, 'Cook 1 hour 10-15 minutes until tender']],
    # like her Carne Asada: no empty parentheses, no sentence that stops short
    'Light it. When the coals are gray (15 to 20 minutes), pour them out. Close the lid and let the grate heat for 5 minutes.': [[900, 1200, 'When the coals are gray (15 to 20 minutes), pour them out'], [300, 300, 'Close the lid and let the grate heat for 5 minutes']],
    'Boil (about 5 minutes, or 8 minutes for large ones).': [[300, 300, 'Boil about 5 minutes'], [480, 480, '8 minutes for large ones']],
}
STEPS = ['Rest for 5 minutes.', 'Sear the chicken for 2 to 3 minutes per side.',
         'Grill the chicken for 3–4 minutes without touching it, then flip and cook another 5 minutes until browned. Rest for 10 minutes before slicing.',
         'Cook, stirring occasionally, until the onions are very soft and golden brown all over, about 25 to 30 minutes, adding water as needed so that nothing sticks, then add garlic for 1 minute.']

def run(b, name, width):
    c, p, errors, prefix = t.f.setup(b, name, width, 'multiple'); p.set_viewport_size({'width': width, 'height': 740}); p.add_style_tag(content=(t.Path(__file__).parents[1] / 'styles.css').read_text())
    for text, want in WORDS.items(): got = p.evaluate('x=>h950.rows(x)', text); assert got == want, (text, got)
    p.evaluate('s=>h950.set(s)', STEPS); p.evaluate('timerTest.viewer()'); p.wait_for_timeout(300)
    icon = lambda n: p.locator('.recipe-viewer-steps>li').nth(n).locator('.recipe-step-timer')
    sheet = p.get_by_role('dialog', name='Choose cooking duration', exact=True)
    left = lambda: p.evaluate('timerTest.remaining()') / 1000
    count = lambda: p.evaluate('h950.count()')
    def open_(n): p.wait_for_timeout(420); icon(n).tap(); p.wait_for_timeout(300); assert sheet.is_visible() and count() == 0
    def clear(): p.evaluate('h950.clear()'); assert count() == 0
    icon(0).tap(); assert sheet.count() == 0 and count() == 1 and 298 < left() <= 300; clear()
    for label, secs in (('2 min', 120), ('3 min', 180)):
        open_(1); assert sheet.locator('.cooking-duration-end').all_inner_texts() == ['2 min', '3 min']
        p.screenshot(path=OUT / f'{name}-{width}-range.png'); sheet.get_by_text(label, exact=True).tap(); p.wait_for_timeout(100)
        assert count() == 1 and secs - 2 < left() <= secs, (label, left()); clear()
    for label, secs in (('4 min', 240), ('5 min', 300), ('10 min', 600)):
        open_(2); p.screenshot(path=OUT / f'{name}-{width}-several.png'); sheet.get_by_text(label, exact=True).tap(); p.wait_for_timeout(100); assert count() == 1 and secs - 2 < left() <= secs; clear()
    open_(2); assert sheet.locator('.cooking-duration-end').all_inner_texts() == ['3 min', '4 min', '5 min', '10 min'], 'a button on every row'
    sheet.get_by_text('Rest for 10 minutes before slicing').tap(); p.wait_for_timeout(100); assert count() == 1 and 598 < left() <= 600, 'the words of a single time work too'; clear()
    # every way out starts nothing and leaves the recipe open
    for how in ('x', 'outside', 'escape', 'back', 'drag'):
        open_(3); box = sheet.bounding_box(); assert box['x'] >= 0 and box['x'] + box['width'] <= width and box['y'] + box['height'] <= 741
        p.screenshot(path=OUT / f'{name}-{width}-long.png')
        for e in sheet.locator('.cooking-duration-end').all(): r = e.bounding_box(); assert 30 <= r['height'] <= 34 and r['width'] < 100 and r['x'] + r['width'] <= width; assert e.evaluate('e=>{const r=e.getBoundingClientRect(),h=y=>document.elementFromPoint(r.x+r.width/2,y)===e;return h(r.top-5)&&h(r.bottom+5)}'), 'tap area is taller than the button'
        if how == 'x': sheet.get_by_role('button', name='Cancel timer selection').tap()
        elif how == 'outside': p.touchscreen.tap(20, 20)
        elif how == 'escape': sheet.locator('button').first.focus(); p.keyboard.press('Escape')
        elif how == 'back': p.go_back()
        else: h = sheet.locator('.sheet-handle').bounding_box(); x, y = h['x'] + h['width'] / 2, h['y'] + 6; p.mouse.move(x, y); p.mouse.down(); p.mouse.move(x, y + 120, steps=8); p.mouse.up()
        p.wait_for_timeout(500); assert sheet.count() == 0 and count() == 0 and p.locator('#recipeViewer').is_visible(), how
    # it can be opened again after cancelling, and a second tap while a timer runs does not start another
    open_(1); sheet.get_by_text('3 min', exact=True).tap(); p.wait_for_timeout(500); icon(1).tap(); p.wait_for_timeout(200); assert sheet.count() == 0 and count() == 1
    # a timer that finishes while the sheet is open closes it
    icon(2).tap(); p.wait_for_timeout(300); assert sheet.is_visible(); p.evaluate('timerTest.expired()'); p.evaluate('timerTest.reconcile()'); p.wait_for_timeout(700)
    assert sheet.count() == 0 and p.locator('#cookingTimerCompletion').is_visible() and count() == 1
    p.get_by_role('button', name='Acknowledge completed timer').tap(); p.wait_for_timeout(200); assert count() == 0
    icon(0).tap(); assert count() == 1, 'timers still start afterwards'
    assert not errors, errors; print('PASS', name, width); c.close()

if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
        for name in ('index.html', 'meal-rotation-test.html'):
            for width in (320, 360): run(b, name, width)
        b.close()
