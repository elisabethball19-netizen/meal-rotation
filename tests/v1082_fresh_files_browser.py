"""S336: right after an update the host can hand out the new version file and older app files (GitHub Pages keeps copies for about ten minutes).
A page never opens with the new number over old code; offline and a failing connection still open the saved app.
S413 (newest_kept): an update once opened is never followed by an older one, in the app and the test app. Run: python3 tests/v1082_fresh_files_browser.py
(OLD_WORKER=<file> starts newest_kept from another service worker, to see it fail or to test the update from it.)"""
import os, re, threading, time
from email.utils import formatdate
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT = Path(__file__).resolve().parent.parent
TYPES = {'.js': 'text/javascript', '.html': 'text/html', '.css': 'text/css', '.png': 'image/png', '.webmanifest': 'application/manifest+json', '.ico': 'image/x-icon'}
TEST = 'meal-rotation-test.html'
live, stale, fail = {'n': 9001, 'worker': None}, set(), set()


class Host(BaseHTTPRequestHandler):
    """Like GitHub Pages: what is after the ? makes no difference, `stale` files are still the copies of the update before, and Last-Modified is the time of the update a copy is from."""
    protocol_version = 'HTTP/1.1'
    def log_message(self, *a): pass
    def do_GET(self):
        path = self.path.split('?')[0].lstrip('/') or 'index.html'; file = ROOT / path
        if path in fail or not file.is_file(): self.send_response(503 if path in fail else 404); self.send_header('Content-Length', '0'); self.end_headers(); return
        n = live['n'] - (path in stale); body = Path(live['worker'] if path == 'service-worker.js' and live['worker'] else file).read_bytes()
        if path == 'service-worker.js': body = re.sub(rb"SHELL_VERSION = 'v\d+'", b"SHELL_VERSION = 'v%d'" % n, body)
        if path == 'ui.js': body += b"\n;window.codeVersion='v%d';\n" % n
        if path == TEST: body = body.replace(b'<head>', b"<head><script>window.codeVersion='v%d'</script>" % n, 1)
        if path == 'styles.css': body += b"\n/* lookVersion='v%d' */.look-version{--v:v%d}\n" % (n, n)
        self.send_response(200); self.send_header('Content-Type', TYPES.get(file.suffix, 'text/plain')); self.send_header('Cache-Control', 'max-age=600'); self.send_header('Last-Modified', formatdate(1798380000 + (n - 9000) * 45 + len(path) % 3, usegmt=True)); self.send_header('Content-Length', str(len(body))); self.end_headers(); self.wfile.write(body)


def main():
    server = ThreadingHTTPServer(('127.0.0.1', 0), Host); threading.Thread(target=server.serve_forever, daemon=True).start(); url = 'http://127.0.0.1:%d/index.html' % server.server_port
    with sync_playwright() as pw:
        b = pw.chromium.launch(); c = b.new_context(viewport={'width': 360, 'height': 740}); errors = []
        def open_(at=url):
            p = c.new_page(); p.on('pageerror', lambda e: errors.append(str(e))); p.goto(at); p.wait_for_function("document.querySelector('.app-version')?.textContent", timeout=15000)
            return p, (p.locator('.app-version').first.inner_text(), p.evaluate('window.codeVersion'))
        # the new worker has saved its files and waits for the pages to close
        def settle(p, n): p.wait_for_function("async n=>(await caches.keys()).some(k=>k.endsWith(n))&&!(await navigator.serviceWorker.getRegistration()).installing", arg='v%d' % n, timeout=20000); p.close(); time.sleep(3)
        p, seen = open_(); assert seen == ('v9001', 'v9001'), seen
        p.evaluate("navigator.serviceWorker.ready.then(()=>1)"); p.wait_for_timeout(500); p.close(); p, seen = open_(); assert seen == ('v9001', 'v9001') and p.evaluate('!!navigator.serviceWorker.controller'), seen; p.close()
        # an update, with some files still old: the whole saved app under its own number; no half-old set is saved
        for old in ({'ui.js'}, {'service-worker.js'}, {'styles.css', 'grocery.js'}):
            live['n'] = 9002; stale.update(old); p, seen = open_(); assert seen == ('v9001', 'v9001'), (old, seen); p.wait_for_timeout(1200); assert p.evaluate("(async()=>(await caches.keys()).length)()") == 1; p.close(); stale.clear()
        p, seen = open_(); assert seen == ('v9002', 'v9002'), seen; settle(p, 9002)
        p, seen = open_(); assert seen == ('v9002', 'v9002'), seen; p.close()
        # a link to a recipe keeps what is after the ?
        p, seen = open_(url + '?recipe=1&plan=x'); assert seen == ('v9002', 'v9002'), seen; p.close()
        # one file fails during the next update: the whole saved app opens under its own number, not half of each
        live['n'] = 9003; fail.add('ui.js'); p, seen = open_(); assert seen == ('v9002', 'v9002'), seen; p.wait_for_timeout(800); fail.clear(); p.close(); p, seen = open_(); assert seen == ('v9003', 'v9003'), seen; settle(p, 9003); p, seen = open_(); p.close()
        p, seen = open_(url.replace('index', 'meal-rotation-test')); assert seen[0] == 'v9003' and p.locator('text=TEST APP').count(), seen; p.close()
        # the browser put the worker to sleep, or a new one took over, while a page was opening: it no longer knows the page (her phone, 2026-12-27: v1106 at the top, v1104 code, v1105 look)
        def woken(want, *old):
            p, _ = open_(); cdp = c.new_cdp_session(p); cdp.send('ServiceWorker.enable'); live['n'] = 9004; stale.update(old); cdp.send('ServiceWorker.stopAllWorkers'); p.wait_for_timeout(500)
            got = p.evaluate("""async()=>{const v=async f=>((await (await fetch(f,{cache:'no-store'})).text()).match(/(?:codeVersion|lookVersion|SHELL_VERSION) ?= ?'(v\\d+)'/)||[])[1];return [await v('./ui.js'),await v('./styles.css'),await v('./service-worker.js')]}""")
            assert got == [want] * 3, (old, got); p.close(); stale.clear(); live['n'] = 9003
        woken('v9003', 'ui.js'); woken('v9003', 'styles.css'); woken('v9004')
        # the browser opened the page without the worker: it opens again, once, with it
        p, seen = open_(); cdp = c.new_cdp_session(p); cdp.send('Network.enable'); cdp.send('Network.setBypassServiceWorker', {'bypass': True}); p.reload(); p.wait_for_timeout(1500); assert not p.evaluate('!!navigator.serviceWorker.controller') and p.evaluate("sessionStorage.getItem('meal-rotation-reopened')") == '1'
        cdp.send('Network.setBypassServiceWorker', {'bypass': False}); p.reload(); p.wait_for_timeout(1000); assert p.evaluate('!!navigator.serviceWorker.controller') and p.evaluate("sessionStorage.getItem('meal-rotation-reopened')") is None; p.close()
        # offline
        c.set_offline(True); server.shutdown(); server.server_close(); p, seen = open_(); assert seen == ('v9003', 'v9003'), seen; p.close()
        assert not errors, errors; b.close(); print('PASS')



def newest_kept(first):
    """S413: the app stays open behind, so the new worker waits, and updates follow each other closely. `first` is the page she opens each update in."""
    server = ThreadingHTTPServer(('127.0.0.1', 0), Host); threading.Thread(target=server.serve_forever, daemon=True).start(); root = 'http://127.0.0.1:%d/' % server.server_port
    other = TEST if first == 'index.html' else 'index.html'; old_worker = live['worker'] = os.environ.get('OLD_WORKER'); live['n'] = 9010
    with sync_playwright() as pw:
        b = pw.chromium.launch(); c = b.new_context(viewport={'width': 360, 'height': 740}); errors = []
        def open_(page):
            p = c.new_page(); p.on('pageerror', lambda e: errors.append(str(e))); p.goto(root + page); p.wait_for_function("document.querySelector('.app-version')?.textContent", timeout=20000)
            return p, p.locator('.app-version').first.inner_text(), p.evaluate('window.codeVersion')
        def sees(page, n, why, keep=False):
            p, number, code = open_(page); assert number == code == 'v%d' % n, (first, why, page, number, code)
            if keep: return p
            p.close()
        def saved(p, n): p.wait_for_function("async([n,u])=>{const k=(await caches.keys()).find(k=>k.endsWith(n));return !!k&&!!await(await caches.open(k)).match(new URL(u,location.href).href)&&!!await(await caches.open(k)).match(new URL('./ui.js',location.href).href)}", arg=['v%d' % n, TEST], timeout=20000)
        waits = lambda p: p.wait_for_function("async()=>!!(await navigator.serviceWorker.getRegistration()).waiting", timeout=20000)
        idle = lambda p: p.wait_for_function("async()=>!(await navigator.serviceWorker.getRegistration()).installing", timeout=20000)
        p = open_(first)[0]; p.evaluate("navigator.serviceWorker.ready.then(()=>1)"); idle(p); p.wait_for_timeout(400); p.close()
        if old_worker:                                                             # the update from that worker: once the app has been closed, the new one is in charge
            live.update(n=9011, worker=None); p = sees(first, 9011, 'first update', True); waits(p); p.close(); time.sleep(3)
        base = live['n']; behind = sees(other, base, 'behind', True)
        live['n'] = 9012; p = sees(first, 9012, 'the next update', True); saved(p, 9012); waits(p); p.close()
        live['n'] = 9013
        for old in ('pwa.js', 'service-worker.js'):                                # half arrived: the last one opened, in the other page too
            stale.add(old)
            for page in (first, other): sees(page, 9012, 'half arrived ' + old)
            stale.clear()
        stale.add('ui.js')                                                         # only the app's own files are half arrived: the test page is whole and moves on, the app keeps its last one
        for page in (first, other, first, other): sees(page, 9013 if page == TEST else 9012, 'half arrived ui.js'); time.sleep(.5)
        stale.clear(); p = sees(first, 9013, 'arrived', True); saved(p, 9013); p.close()
        stale.clear(); live['n'] = 9011
        for page in (first, other): sees(page, 9013, 'the host hands out an older update')
        c.set_offline(True); fail.add('service-worker.js')
        for page in (first, other): sees(page, 9013, 'offline')
        c.set_offline(False); fail.clear(); live['n'] = 9014; p = sees(first, 9014, 'the next whole update', True); saved(p, 9014); behind.close(); idle(p); p.close(); time.sleep(3)
        p = sees(other, 9014, 'after closing', True); p.wait_for_timeout(1200); kept = p.evaluate("caches.keys()"); assert len(kept) == 1 and kept[0].endswith('v9014'), kept; p.close()
        assert not errors, errors; b.close(); server.shutdown(); server.server_close(); print('PASS newest kept,', first)


if __name__ == '__main__':
    if not os.environ.get('OLD_WORKER'): main()
    newest_kept('index.html'); newest_kept(TEST)
