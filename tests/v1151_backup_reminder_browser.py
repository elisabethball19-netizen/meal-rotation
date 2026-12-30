"""v1151 (S405): the backup reminder 2 days after the first recipes, then every 30 days, and the note about Samsung's browser
before setup; S406: other browsers say to install first, and half-done setup is kept in the same browser. Both app files, 360px, a fresh phone. Run: python3 tests/v1151_backup_reminder_browser.py"""
import functools, http.server, json, os, tempfile, threading
from pathlib import Path
from playwright.sync_api import sync_playwright
import setup_walk as sw
ROOT = Path(__file__).resolve().parents[1]; OUT = Path(os.environ.get('OUT', '/tmp/v1151')); OUT.mkdir(parents=True, exist_ok=True)
SAMSUNG = 'Mozilla/5.0 (Linux; Android 15; SM-S921U) AppleWebKit/537.36 (KHTML, like Gecko) SamsungBrowser/28.0 Chrome/130.0.0.0 Mobile Safari/537.36'
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=str(ROOT))); threading.Thread(target=server.serve_forever, daemon=True).start()
BASE = f'http://127.0.0.1:{server.server_port}/'

def run(b, name):
    T = name.split('.')[0]; key = ('mealRotationTestSandboxV1:' if 'test' in name else '') + 'mealRotationBackupNudgeV1'
    errors = []
    def ctx(ua=None):
        c = b.new_context(viewport={'width': 360, 'height': 780}, user_agent=ua, service_workers='block', accept_downloads=True, permissions=['clipboard-read', 'clipboard-write'])
        c.add_init_script("new MutationObserver(()=>document.querySelector('.tour-offer-dialog .onboarding-link')?.click()).observe(document,{childList:true,subtree:true})")
        p = c.new_page(); p.on('pageerror', lambda e: errors.append(str(e))); p.on('dialog', lambda d: d.accept()); return c, p
    # Samsung's note
    c, p = ctx(); p.goto(BASE + name); p.get_by_role('button', name='Get started').wait_for(); assert p.locator('.install-note').inner_text().startswith('Installing the app?'); p.screenshot(path=str(OUT / f'{T}-install.png'))
    # The installed app shares its browser's data: a second window picks setup up where it was, on the same step
    sw.to_recipes(p); q = c.new_page(); q.goto(BASE + name); q.get_by_role('heading', name='Bring in your recipes').wait_for(); c.close()
    c, p = ctx(); p.add_init_script("{const real=matchMedia.bind(window);window.matchMedia=q=>q==='(display-mode: standalone)'?{matches:true,addEventListener(){}}:real(q)}")
    p.goto(BASE + name); p.get_by_role('button', name='Get started').wait_for(); assert not p.locator('.install-note').count(); c.close()
    c, p = ctx(SAMSUNG); p.goto(BASE + name); note = p.locator('.install-note'); note.wait_for(); p.screenshot(path=str(OUT / f'{T}-samsung.png'))
    assert p.evaluate('document.documentElement.scrollWidth') <= 360
    note.get_by_role('button').click(); p.wait_for_timeout(150); assert note.get_by_role('button').inner_text() == 'Link copied'
    assert p.evaluate('navigator.clipboard.readText()') == BASE + name
    # Setup, with starter recipes; the reminder's first day
    note_of = lambda: json.loads(p.evaluate('k=>localStorage.getItem(k)', key) or '{}')
    dialog = p.locator('.backup-nudge-dialog')
    back = lambda: (p.evaluate("document.dispatchEvent(new Event('visibilitychange'))"), p.wait_for_timeout(1900))
    def clear():                                                               # 'Start next week?' comes first; the reminder waits until it is answered
        other = p.locator('.start-next-week-dialog')
        if other.count(): assert not dialog.count(); p.go_back(); p.wait_for_timeout(400); back()
    def at(day):
        p.clock.set_fixed_time(day + 'T10:00:00-08:00'); p.goto(BASE + name); p.wait_for_timeout(2400); clear()
    at('2027-01-10'); assert note_of() == {}, note_of()                          # opened, nothing set up yet: the days don't count
    at('2027-01-14'); assert note_of() == {} and not dialog.count()
    sw.to_kinds(p, how='Split them up for me')
    p.get_by_role('button', name='Finish').click(); p.wait_for_timeout(600); assert p.locator('.plan-meal-card').count() and not p.locator('.install-note').count()
    at('2027-01-14'); assert note_of() == {'first': '2027-01-14'} and not dialog.count(), note_of()
    at('2027-01-15'); assert not dialog.count()
    at('2027-01-16'); assert dialog.count() == 1; p.screenshot(path=str(OUT / f'{T}-reminder.png'))
    assert note_of()['asked'] == '2027-01-16'; p.go_back(); p.wait_for_timeout(300); assert not dialog.count() and p.locator('.plan-meal-card').count()
    at('2027-02-14'); assert not dialog.count()                                  # 29 days
    at('2027-02-15'); assert dialog.count() == 1
    with p.expect_download() as d: dialog.get_by_role('button', name='Save backup').click()
    f = Path(tempfile.mkdtemp()) / 'b.json'; d.value.save_as(f); assert d.value.suggested_filename.startswith('meal-rotation-backup 2027-02-15'), d.value.suggested_filename
    assert note_of()['saved'] == '2027-02-15'; data = json.loads(f.read_text()); assert 'BackupNudge' not in f.read_text() and len(data['meals'])
    # Coming back to an app left open asks too; never over Settings or another window
    at('2027-03-16'); assert not dialog.count(); p.locator('#settings').click(); p.wait_for_timeout(300); p.clock.set_fixed_time('2027-03-17T10:00:00-07:00'); back(); assert not dialog.count()
    p.locator('details[data-settings-group=backups] summary').click(); p.locator('details[data-settings-group=backups]').scroll_into_view_if_needed(); p.screenshot(path=str(OUT / f'{T}-settings.png'))
    at('2027-03-20'); assert dialog.count() == 1; dialog.get_by_role('button', name='Not now').click(); p.wait_for_timeout(300); back(); assert not dialog.count()
    p.clock.set_fixed_time('2027-04-20T10:00:00-07:00'); back(); clear(); assert dialog.count() == 1; dialog.get_by_role('button', name='Not now').click(); p.wait_for_timeout(300)
    # The one reminder of older versions counts as asked; damaged notes don't break or nag
    for text, day, shows in (('{"first":"2026-12-01","shown":"2026-12-08"}', '2027-01-06', 0), ('{"first":"2026-12-01","shown":"2026-12-08"}', '2027-01-07', 1), ('[1]', '2027-01-07', 0), ('{bad', '2027-01-07', 0), ('{"first":"x","saved":5}', '2027-01-07', 0)):
        p.evaluate('([k,v])=>localStorage.setItem(k,v)', [key, text]); at(day); assert dialog.count() == shows, (text, day)
    # A restored backup (one from before S405 holds the old phone's dates) leaves this phone's own, and counts as asked
    data['storage']['mealRotationBackupNudgeV1'] = '{"first":"2020-01-01","shown":"2020-01-08"}'; f.write_text(json.dumps(data))
    p.evaluate('([k,v])=>localStorage.setItem(k,v)', [key, '{"first":"2027-05-01","saved":"2027-05-02"}']); at('2027-05-10')
    p.locator('#settings').click(); p.locator('details[data-settings-group=backups] summary').click()
    with p.expect_file_chooser() as fc: p.get_by_role('button', name='Restore backup', exact=True).click()
    fc.value.set_files(f); p.wait_for_timeout(3000)
    assert note_of() == {'first': '2027-05-01', 'saved': '2027-05-02', 'asked': '2027-05-10'}, note_of(); assert p.locator('.plan-meal-card').count() and not dialog.count()
    assert not errors, errors; print('PASS', name, 'v1151'); c.close()

if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch(args=['--no-sandbox'])
        for n in ('index.html', 'meal-rotation-test.html'): run(b, n)
        b.close()
