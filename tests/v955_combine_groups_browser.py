"""v955 (O28): setup suggests combining groups that go together when there are more kinds of meals than cooking nights.
Both app files at 360px: suggestions, edited name, empty and taken names, Back, reopening, separating, saved result, Undo, starters without an import.
Run: python3 -m http.server 8765, then python3 tests/v955_combine_groups_browser.py [index.html|meal-rotation-test.html]"""
import json, os, sys
from playwright.sync_api import sync_playwright
BASE = os.environ.get('BASE', 'http://localhost:8765')
SHOTS = os.environ.get('SHOTS')
FILES = sys.argv[1:] or ['index.html', 'meal-rotation-test.html']

def no_offer(page):
    """v963: 'Your week is ready' (the tutorial offer) opens once after setup; these tests answer Not now."""
    page.add_init_script("new MutationObserver(()=>document.querySelector('.tour-offer-dialog .onboarding-link')?.click()).observe(document,{childList:true,subtree:true})"); return page


def run(b, file):
    errors = []
    def page():
        p = no_offer(b.new_context(viewport={'width': 360, 'height': 760}, device_scale_factor=2).new_page()); p.on('pageerror', lambda e: errors.append(str(e)))
        p.goto(BASE + '/' + file); p.get_by_role('button', name='Get started').wait_for(); p.wait_for_timeout(400); return p
    def shot(p, name):
        if SHOTS: p.screenshot(path='%s/%s-c%s.png' % (SHOTS, file.split('.')[0], name))
    def click(p, name): p.get_by_role('button', name=name, exact=True).click(); p.wait_for_timeout(250)
    def core(p):
        d = p.evaluate("()=>{for(let i=0;i<localStorage.length;i++){const n=localStorage.key(i);if(n.endsWith('mealRotationDataV1'))return JSON.parse(localStorage.getItem(n))}return null}")
        d['meals'] = [m for m in d['meals'] if not m.get('leftoversCard')]; return d
    nights = lambda p: p.locator('.setup-day-card').evaluate_all("e=>e.map(x=>x.getAttribute('aria-label')).filter(x=>!x.endsWith('No dinner')&&!x.endsWith(': Leftovers'))")
    ideas = lambda p: p.locator('.setup-combine-chips button').all_inner_texts()
    step = lambda p: p.locator('#onboardingStep').inner_text()
    def fits(p): assert p.evaluate("document.documentElement.scrollWidth<=innerWidth"), 'sideways scroll'
    def start(p, cook):
        click(p, 'Get started')
        for d in ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']:
            if d in cook: click(p, d)
        click(p, 'Next')
    counts = {'Veggies': 28, 'Slow cooker': 20, 'Soup': 15, 'Pasta': 14, 'Tacos': 10, 'Casserole': 7}
    many = [{'@type': 'Recipe', 'name': 'Dish %s %d' % (chr(65 + g), n), 'keywords': tag, 'recipeIngredient': ['1 cup thing'], 'recipeInstructions': ['Cook.']} for g, (tag, c) in enumerate(counts.items()) for n in range(c)]
    p = page(); start(p, ['Tuesday', 'Saturday'])
    with p.expect_file_chooser() as fc: p.locator('.setup-import-row', has_text='Recipe file').click()
    fc.value.set_files({'name': 'big.json', 'mimeType': 'application/json', 'buffer': json.dumps(many).encode()}); p.wait_for_timeout(900)
    click(p, 'Next'); click(p, 'Next')
    assert nights(p) == ['Tuesday: Slow cooker', 'Saturday: Soup'] and ideas(p) == ['Soup + Slow cooker'], (nights(p), ideas(p)); shot(p, '1-idea'); fits(p)
    # nothing happens on cancel or phone Back
    click(p, 'Soup + Slow cooker'); name = p.get_by_label('New group name'); assert name.input_value() == 'Soup and slow cooker'; shot(p, '2-name')
    p.go_back(); p.wait_for_timeout(300); assert step(p) == 'Step 4 of 5' and ideas(p) == ['Soup + Slow cooker'] and p.locator('[aria-modal=true]').count() == 0
    click(p, 'Soup + Slow cooker')
    name.fill('  '); click(p, 'Combine groups'); assert 'name' in p.locator('[aria-modal=true]').inner_text() and p.locator('[aria-modal=true]').count() == 1
    name.fill('dinners'); click(p, 'Combine groups'); assert 'already has that name' in p.locator('[aria-modal=true]').inner_text()
    long = 'Cozy soups, stews and slow cooker dinners for busy winter nights'
    name.fill(long); click(p, 'Combine groups')
    assert sorted(n.split(': ')[1] for n in nights(p)) == sorted([long, 'Pasta']), 'the freed night goes to the next biggest: ' + str(nights(p))
    click(p, 'Separate Soup and Slow cooker'); assert sorted(n.split(': ')[1] for n in nights(p)) == ['Slow cooker', 'Soup'] and p.locator('.setup-loose').count() == 0, nights(p)
    click(p, 'Soup + Slow cooker'); name.fill(long); click(p, 'Combine groups'); shot(p, '3-combined'); fits(p)
    # step 3 shows one ticked row
    click(p, 'Back'); rows = p.locator('.onboarding-themes label span:first-of-type').all_inner_texts(); assert rows[0] == long and 'Soup' not in rows and 'Slow cooker' not in rows, rows
    assert p.locator('.onboarding-themes label', has_text='Pasta').first.locator('input').is_checked(); click(p, 'Next')
    assert any(n.endswith(': Pasta') for n in nights(p)) and ideas(p) == ['Pasta + Casserole'], (nights(p), ideas(p))
    click(p, 'Pasta + Casserole'); click(p, 'Combine groups'); assert ideas(p) == [] and any('Pasta and casserole' in n for n in nights(p))
    # closed and opened again: both kept. Separate one: the part that was not ticked goes back to unticked
    n = no_offer(p.context.new_page()); n.on('pageerror', lambda e: errors.append(str(e))); p.close(); p = n; p.goto(BASE + '/' + file); p.locator('.setup-combine').wait_for(); p.wait_for_timeout(300)
    assert p.locator('.setup-combine .setup-added-row').count() == 2
    click(p, 'Separate Pasta and Casserole'); assert any(x.endswith(': Pasta') for x in nights(p)) and ideas(p) == ['Pasta + Casserole'], nights(p)
    click(p, 'Next'); click(p, 'Finish'); p.wait_for_timeout(1300); d = core(p)
    mine = [m for m in d['meals'] if m['cat'] == long]; assert len(mine) == 35 and {m['labels'][0] for m in mine} == {'Soup', 'Slow cooker'}, len(mine)
    assert long in d['cats'] and not {'Soup', 'Slow cooker', 'Casserole'} & set(d['cats']) and len(d['meals']) == len(many), d['cats']
    assert long in p.locator('#list').inner_text() or long.upper() in p.locator('#list').inner_text().upper()
    p.locator('button[aria-label^=Undo]').first.click(); p.wait_for_timeout(700); assert not core(p)['meals'] and long not in core(p)['cats']
    # no import: starters from both kinds; as many nights as groups -> no suggestion
    q = page(); start(q, ['Friday']); click(q, 'No recipes yet')
    for t in ['Tacos', 'Rice bowls']: q.locator('.onboarding-themes label').filter(has=q.get_by_text(t, exact=True)).locator('input').check()
    click(q, 'Next'); assert ideas(q) == ['Tacos + Rice bowls']; click(q, 'Tacos + Rice bowls'); click(q, 'Combine groups')
    assert nights(q) == ['Friday: Tacos and rice bowls'] and q.locator('.setup-loose').count() == 0, nights(q)
    click(q, 'Next'); assert q.locator('.setup-starters .group-ideas-kind').count() == 1 and q.locator('.setup-starters input:checked').count() == 6
    click(q, 'Finish'); q.wait_for_timeout(1000); assert {m['cat'] for m in core(q)['meals']} == {'Tacos and rice bowls'} and len(core(q)['meals']) == 6
    r = page(); start(r, ['Friday', 'Saturday', 'Sunday']); click(r, 'No recipes yet')
    for t in ['Tacos', 'Rice bowls']: r.locator('.onboarding-themes label').filter(has=r.get_by_text(t, exact=True)).locator('input').check()
    click(r, 'Next'); assert r.locator('.setup-combine').count() == 0
    assert not errors, errors
    print('PASS', file)

with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
    for f in FILES: run(b, f)
    b.close()
