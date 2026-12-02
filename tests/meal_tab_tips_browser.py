"""v578-v580: the Breakfast/Lunch tip adds its tab; adding Lunch (6 recipes for 7 days) then Breakfast (sharing
Hard Boiled Eggs with Lunch) used to freeze the weekly planner (exponential search). Needs the board file:
BOARD=path/to/trello.json python3 tests/meal_tab_tips_browser.py (server on :8765)."""
import os, datetime
from playwright.sync_api import sync_playwright
BASE=os.environ.get('BASE','http://localhost:8765');BOARD=os.environ['BOARD']
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=os.environ.get('CHROME','/usr/bin/chromium'),args=['--no-sandbox'])
    for page in ['index.html','meal-rotation-test.html']:
        errs=[];x=b.new_context(viewport={'width':412,'height':860}).new_page();x.on('pageerror',lambda e:errs.append(str(e)))
        x.clock.install(time=datetime.datetime(2026,12,2,13,0))
        x.goto(f'{BASE}/{page}');x.wait_for_timeout(1500)
        x.get_by_role('button',name='Get started').click();x.get_by_role('button',name='Next').click()
        x.get_by_role('button',name='Import a file').click();x.wait_for_timeout(500)
        x.locator('[aria-modal=true] input[type=file]').first.set_input_files(BOARD);x.locator('[aria-modal=true] button',has_text='Read recipe file').click();x.wait_for_timeout(3000)
        for _ in range(3):
            x.get_by_role('button',name='Next').click();x.wait_for_timeout(800)
        assert x.locator('#mealBottomNav button[data-destination=all]').count()==0, 'no Days with one tab'
        for g in ['Lunch','Breakfast']:
            x.locator('#mealBottomNav button[data-destination=groups]').click(timeout=5000);x.wait_for_timeout(600)
            x.locator('.master-category-title',has_text=g).first.click(timeout=5000);x.wait_for_timeout(600)
            tip=x.locator('.meal-tab-tip');assert 'too?' in tip.first.inner_text(), tip.first.inner_text()
            x.locator('.meal-tab-tip-add').first.click(timeout=5000);x.wait_for_timeout(900)
        tabs=[t.strip() for t in x.locator('.meal-plan-tabs [role=tab], .meal-plan-tabs button').all_inner_texts() if t.strip() and t.strip()!='+']
        assert tabs[:3]==['Breakfast','Lunch','Dinner'], tabs
        assert x.locator('#mealBottomNav button[data-destination=all]').count()==1, 'Days back with 2+ tabs'
        x.reload();x.wait_for_timeout(2500);assert len(x.inner_text('body'))>200 and not errs, errs
        print('PASS',page,'v578-v580 meal tab tips, Breakfast/Lunch/Dinner order, no freeze after adding both')
    b.close()
