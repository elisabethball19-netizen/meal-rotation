"""v590: MyCookBook .mcb export (ZIP with one XML + photos) imports through setup in both apps.
Run: MCB=path/to/MyCookBook_Backup.mcb python3 tests/mycookbook_import_browser.py (server on :8765)."""
import os, datetime
from playwright.sync_api import sync_playwright
BASE=os.environ.get('BASE','http://localhost:8765');MCB=os.environ['MCB']
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=os.environ.get('CHROME','/usr/bin/chromium'),args=['--no-sandbox'])
    for page in ['index.html','meal-rotation-test.html']:
        errs=[];x=b.new_context(viewport={'width':412,'height':860}).new_page();x.on('pageerror',lambda e:errs.append(str(e)))
        x.clock.install(time=datetime.datetime(2026,12,2,15,0));x.goto(f'{BASE}/{page}');x.wait_for_timeout(1500)
        x.get_by_role('button', name='Get started').click(); x.get_by_role('button', name='Every night').click();x.get_by_role('button',name='Next').click()
        x.get_by_role('button',name='Import a file').click();x.wait_for_timeout(500)
        hint=x.locator('[aria-modal=true]').last.inner_text();assert 'MyCookBook' in hint, hint
        x.locator('[aria-modal=true] input[type=file]').first.set_input_files(MCB);x.locator('[aria-modal=true] button',has_text='Read recipe file').click();x.wait_for_timeout(2500)
        assert '53 recipes ready' in x.inner_text('body'), x.inner_text('body')[:300]
        if page=='index.html':
            for _ in range(3):
                x.get_by_role('button',name='Next').click();x.wait_for_timeout(800)
            m=x.evaluate("(m=>({cat:m.cat,ing:m.ingredients.length,steps:(m.instructions||[]).filter(b=>b.type==='step').length,prep:m.prep,cook:m.cook,total:m.total}))(meals.find(m=>m.name==='Adobe chicken'))")
            assert m=={'cat':'Main course','ing':11,'steps':4,'prep':10,'cook':30,'total':45}, m
        assert not errs, errs
        print('PASS',page,'v590 MyCookBook .mcb import')
    b.close()
