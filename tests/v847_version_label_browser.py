"""v847: a small version number at the top right of both app files, centered in the top bar (first-time setup hides the settings icon), matching SHELL_VERSION.
Needs `python3 -m http.server 8765` in the repo root. Run: python3 tests/v847_version_label_browser.py"""
import re; from pathlib import Path
from playwright.sync_api import sync_playwright
want=re.search(r"SHELL_VERSION = '(v\d+)'",(Path(__file__).parent.parent/'service-worker.js').read_text()).group(1)
with sync_playwright() as pw:
    b=pw.chromium.launch(args=['--no-sandbox'])
    for n in ('index.html','meal-rotation-test.html'):
        c=b.new_context(viewport={'width':360,'height':700}); p=c.new_page(); errs=[]; p.on('pageerror',lambda e:errs.append(str(e)))
        p.goto('http://localhost:8765/'+n); p.wait_for_timeout(2500)
        r=p.evaluate("(()=>{const v=document.querySelector('.tab-actions .app-version'),s=document.querySelector('.tab-actions'),a=v.getBoundingClientRect(),b=s.getBoundingClientRect();return {text:v.textContent,hidden:v.hidden,dy:Math.abs((a.top+a.bottom)-(b.top+b.bottom))/2,right:innerWidth-a.right,font:getComputedStyle(v).fontSize}})()")
        assert r['text']==want and not r['hidden'] and r['dy']<1 and r['right']<=16 and r['font']=='12px', r
        assert not errs, errs; print('PASS',n,'version label',r); c.close()
    b.close()
