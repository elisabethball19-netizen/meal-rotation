"""Runs one browser test where chromium is not at /usr/bin/chromium: drops executable_path from playwright launches.
Use: PYTHONDONTWRITEBYTECODE=1 python3 tests/run_launch_patch.py tests/<name>_browser.py"""
import sys, runpy
from playwright.sync_api import sync_playwright
from playwright.sync_api._generated import BrowserType
orig = BrowserType.launch
def launch(self, *a, **k):
    k.pop('executable_path', None); return orig(self, *a, **k)
BrowserType.launch = launch
path = sys.argv[1]; sys.argv = sys.argv[1:]
sys.path.insert(0, str(__import__('pathlib').Path(path).resolve().parent))
runpy.run_path(path, run_name='__main__')
