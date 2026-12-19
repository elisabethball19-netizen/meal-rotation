"""v869 (D16, her call 2026-12-19): How was it? stars and setting hidden by default, even when the saved setting is on;
Give feedback stays on the Ask AI page. (The feature itself is still covered by how_was_it/v735 with it turned on.)"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402
sb.fixture.HOOK += r"""window.h868={on:()=>{localStorage.setItem('mealRotationHowWasItV1','on');aiTabActive=false;showTop=true;groceryTabActive=false;allMealsActive=false;render()},
 line:()=>{const m=meals.find(m=>m.name&&!m.leftoversCard);m.tryingV1=true;const host=document.createElement('div');const y=new Date();y.setDate(y.getDate()-1);appendHowWasItLine(host,mealPlans[0],{meal:m},y);return host.querySelectorAll('.how-was-it-line').length},
 ai:()=>{aiTabActive=true;showTop=false;groceryTabActive=false;allMealsActive=false;render()}};"""


def run(b, name):
    c, p, errors, prefix = sb.open_page(b, name)
    p.evaluate('h868.on()'); p.wait_for_timeout(300)
    assert p.evaluate('h868.line()') == 0, 'no star line'
    assert p.locator('.how-was-it-line').count() == 0
    p.get_by_role('button', name='Ask AI', exact=True).last.click(); p.wait_for_timeout(600)
    assert p.get_by_text('Give feedback').count() >= 1, p.locator('#list').inner_text()[:600]
    p.locator('#settings').click(); p.wait_for_timeout(400)
    assert p.locator('.how-was-it-setting').count() == 0, 'setting hidden'
    assert p.get_by_text('Ask how new recipes went').count() == 0
    assert not errors, errors
    c.close(); print('PASS', name)


with sync_playwright() as pw:
    b = pw.chromium.launch()
    for n in ('index.html', 'meal-rotation-test.html'):
        run(b, n)
    b.close()
