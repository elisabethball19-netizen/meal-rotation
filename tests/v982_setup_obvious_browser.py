"""v982 (her first new tester, 2026-12-25): setup is the only thing on screen, nights start with none picked, every step says what to do.
Both app files at 360x760 and 412x915, 320px for width: top buttons hidden until setup ends (finish, example recipes, restore), the version stays,
Next waits for a night and says why, Every night, checks, page fills the screen, choices kept on Back and reopening.
Run: python3 -m http.server 8765, then python3 tests/v982_setup_obvious_browser.py [index.html|meal-rotation-test.html]"""
import json, os, sys
from playwright.sync_api import sync_playwright
import setup_walk as sw
BASE = os.environ.get('BASE', 'http://localhost:8765'); SHOTS = os.environ.get('SHOTS')
FILES = sys.argv[1:] or ['index.html', 'meal-rotation-test.html']

def run(b, file):
    errors = []; real = file == 'index.html'
    def page(w=360, h=760):
        p = sw.keep_all(b.new_context(viewport={'width': w, 'height': h}, device_scale_factor=2)).new_page(); p.on('pageerror', lambda e: errors.append(str(e)))
        p.goto(BASE + '/' + file); p.get_by_role('button', name='Get started').wait_for(); p.wait_for_timeout(400); return p
    def click(p, name): p.get_by_role('button', name=name, exact=True).click(); p.wait_for_timeout(250)
    def shot(p, n):
        if SHOTS: p.screenshot(path='%s/%s-o%s.png' % (SHOTS, file.split('.')[0], n))
    top = lambda p: [i for i in ['undo', 'redo', 'settings', 'help'] if p.locator('#' + i).is_visible()]
    picked = lambda p: [x for x in p.locator('.onboarding-cook-days [aria-pressed=true]').evaluate_all("e=>e.map(x=>x.getAttribute('aria-label')||x.textContent)")]
    def looks(p, k, n=5):
        assert p.locator('#onboardingStep').inner_text() == 'Step %d of %d' % (k, n) and p.locator('.onboarding-progress .is-done').count() == k
        assert top(p) == [] and p.locator('.app-version').is_visible(), top(p)
        assert p.locator('.onboarding-copy').count() == int(k != 2) and p.evaluate("document.documentElement.scrollWidth<=innerWidth")
        n = p.locator('.onboarding-next').bounding_box(); h = p.viewport_size['height']; assert h - 110 < n['y'] + n['height'] <= h, ('Next at the bottom', k, n)
    for w, h in [(360, 760), (412, 915), (320, 640)]:
        p = page(w, h); assert top(p) == [] and p.locator('.app-version').is_visible(); tag = '%d-' % w
        click(p, 'Get started'); assert p.locator('#onboardingStep').count() == 0 and p.locator('[role=radio][aria-checked=true]').all_inner_texts()[0].startswith('Yes, plan my week') and p.locator('[role=radio][aria-checked=true]').count() == 1 and top(p) == []; shot(p, tag + '0'); n = p.locator('.onboarding-next').bounding_box(); assert h - 110 < n['y'] + n['height'] <= h
        assert 'recommended for the easiest meal planning. You can change this later in Settings.' in p.locator('.setup-quiet').inner_text(); p.get_by_role('radio', name='No, I').click(); click(p, 'Next'); assert '1 of 3' in p.locator('#onboardingStep').inner_text(); p.go_back(); p.wait_for_timeout(250); assert p.locator('[role=radio][aria-checked=true]').inner_text().startswith('No, I')  # her choice is kept
        p.get_by_role('radio', name='Yes, plan my week').click(); click(p, 'Back'); click(p, 'Get started'); click(p, 'Next')  # v1027: Yes is chosen from the start
        looks(p, 1); shot(p, tag + '1'); assert p.get_by_role('button', name='Restore a backup').count() == int(real); click(p, 'No recipes yet')
        looks(p, 2); assert p.locator('.onboarding-cook-days').count() == 0 and p.locator('[role=radio][aria-checked=true]').count() == 0; shot(p, tag + '2'); click(p, 'Next'); assert p.locator('.onboarding-need').inner_text() == 'Select one of these first.'
        p.get_by_role('radio', name='Sort them').click(); p.wait_for_timeout(150); assert picked(p) == [] and p.locator('.setup-other-nights').count() == 1
        click(p, 'Next'); assert 'Step 2' in p.locator('#onboardingStep').inner_text() and p.locator('.onboarding-need').inner_text() == 'Select at least one night first.'; shot(p, tag + '2-early')
        click(p, 'Tuesday'); assert picked(p) == ['Tuesday'] and not p.locator('.onboarding-need').inner_text() and p.locator('.onboarding-cook-days svg').count() == 8 and p.locator('.onboarding-cook-days svg path').count() == 1, 'a check box under each day, one ticked'
        p.locator('.example-night-chip[aria-label=Friday] svg').click(); assert picked(p) == ['Tuesday', 'Friday']; click(p, 'Friday')
        click(p, 'Every night'); assert len(picked(p)) == 8; click(p, 'Every night'); assert picked(p) == []
        for d in ['Tuesday', 'Thursday', 'Saturday']: click(p, d)
        assert p.locator('.setup-other-nights').count() == 2; shot(p, tag + '2-three')
        click(p, 'Tuesday'); click(p, 'Tuesday'); assert picked(p) == ['Tuesday', 'Thursday', 'Saturday']
        click(p, 'Next'); looks(p, 3); click(p, 'Back'); assert picked(p) == ['Tuesday', 'Thursday', 'Saturday']; p.reload(); p.locator('#onboardingStep').wait_for(); p.wait_for_timeout(300); assert picked(p) == ['Tuesday', 'Thursday', 'Saturday']
        click(p, 'Next'); looks(p, 3); shot(p, tag + '3')
        for t in ['Tacos', 'Soup']: p.locator('.onboarding-themes label').filter(has=p.get_by_text(t, exact=True)).locator('input').check()
        click(p, 'Next'); looks(p, 4); shot(p, tag + '4'); click(p, 'Next'); looks(p, 5); shot(p, tag + '5')
        click(p, 'Finish'); p.wait_for_timeout(1000); assert top(p) == ['undo', 'redo', 'settings', 'help'], top(p)
    # step 4: nights first, two optional boxes below, each with an x that stays closed and changes nothing
    s4 = page(); sw.to_kinds(s4, ['Tuesday', 'Saturday'])
    for t in ['Tacos', 'Soup', 'Pasta', 'Slow cooker', 'Casserole']: s4.locator('.onboarding-themes label').filter(has=s4.get_by_text(t, exact=True)).locator('input').check()
    click(s4, 'Next'); cards = lambda: s4.locator('.setup-day-card').evaluate_all("e=>e.map(x=>x.getAttribute('aria-label'))"); was = cards()
    looks(s4, 4); assert 'already filled in' in s4.locator('.onboarding-copy').inner_text(); shot(s4, '360-boxes')
    y = lambda q: s4.locator(q).first.bounding_box()['y']; assert y('.setup-week') < y('.setup-optional') < y('.setup-loose') < y('.setup-combine'); s4.locator('.setup-combine').scroll_into_view_if_needed(); s4.mouse.wheel(0, 2000); s4.wait_for_timeout(300); shot(s4, '360-boxes-low')
    for n in ('Not scheduled', 'Combine groups'):
        x = s4.get_by_role('button', name='Close ' + n).bounding_box(); assert x['width'] >= 40 and x['height'] >= 40, x
    click(s4, 'Close Combine groups'); assert s4.locator('.setup-combine').count() == 0 and s4.locator('.setup-loose').count() == 1 and cards() == was
    click(s4, 'Close Not scheduled'); assert s4.locator('.setup-loose,.setup-optional').count() == 0 and cards() == was; looks(s4, 4); shot(s4, '360-boxes-closed')
    click(s4, 'Back'); click(s4, 'Next'); assert s4.locator('.setup-loose,.setup-combine').count() == 0
    s4.reload(); s4.locator('.setup-week').wait_for(); s4.wait_for_timeout(300); assert s4.locator('.setup-loose,.setup-combine').count() == 0 and cards() == was
    s4.locator('.setup-day-card[aria-label^=Tuesday]').click(); s4.wait_for_timeout(250); assert s4.locator('[aria-modal=true] .setup-pick').count() >= 7, 'groups left out are still offered on each night'
    s4.locator('[aria-modal=true] .setup-pick', has_text='Casserole').click(); click(s4, 'Done'); assert any('Casserole' in c for c in cards())
    click(s4, 'Next'); looks(s4, 5); click(s4, 'Finish'); s4.wait_for_timeout(1000); assert len(top(s4)) == 4
    if real:
        q = page(); click(q, 'Try it with example recipes'); q.wait_for_timeout(800); assert len(top(q)) == 4
        data = q.evaluate("()=>JSON.stringify({version:2,cats,active,meals,weekdayCategories,weekdayMealOverrides,mealPlans:{plans:mealPlans,activeId:activePlanId},storage:captureBackupStorage()})")
        r = page(); sw.to_recipes(r)
        with r.expect_file_chooser() as fc: click(r, 'Restore a backup')
        fc.value.set_files({'name': 'b.json', 'mimeType': 'application/json', 'buffer': data.encode()}); r.wait_for_timeout(2500)
        assert r.locator('#onboardingWelcome').count() == 0 and len(top(r)) == 4 and r.evaluate("meals.length") >= 9 and r.evaluate("localStorage.getItem('mealRotationSetupDraftV1')") is None
    assert not errors, errors
    print('PASS', file)

with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
    for f in FILES: run(b, f)
    b.close()
