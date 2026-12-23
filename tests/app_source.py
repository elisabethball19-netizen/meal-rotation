"""Shared fix for tests that inject hooks into the app source.

The app now loads modular scripts and its startup line changed, so the old
'resumeRecipeViewer();})();' anchor matched nothing. Importing this module makes
Path.read_text() return index.html / meal-rotation-test.html as one inline
script that ends with that anchor. The app files on disk are not changed.
"""
import app_source  # noqa: F401  (see tests/app_source.py)
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ANCHOR = '\nif(!mealPersistence.recovery)\nresumeRecipeViewer();})();\n'
_read_text = Path.read_text


def _move_startup(code):
    code, count = re.subn(r'(?<=showRecipePhotoRestoreNotice\(\);)resumeRecipeViewer\(\);', '', code)
    assert count == 1, 'app startup line changed; update tests/app_source.py'
    return code


def _read(self, *args, **kwargs):
    text = _read_text(self, *args, **kwargs)
    if self.parent != ROOT:
        return text
    if self.name == 'meal-rotation-test.html':
        text = _move_startup(text)
        # The main script closes right after the startup notice; a later sticky-header script
        # also ends in '})();', so anchor on the notice line, not the last '})();' on the page.
        end = re.search(r'if\(builtinSidesMigrationNotice\)[^\n]*?;\}\)\(\);', text)
        if end:
            tail = text[end.end() - len('})();'):end.end()]
            return text[:end.end() - len('})();')] + ANCHOR + text[end.end():]
        end = re.search(r'\}\)\(\);?\s*</script><script src="\./pwa\.js"', text)
        assert end, 'test page layout changed; update tests/app_source.py'
        return text[:end.start()] + ANCHOR + text[end.start() + text[end.start():].index('</script>'):]
    if self.name == 'index.html':
        names = re.findall(r'<script src="\./([\w-]+\.js)"></script>', text)
        if not names:
            return text
        code = '\n'.join(_read_text(ROOT / n) for n in names)
        script = '<script>\n' + _move_startup(code) + '\n(()=>{' + ANCHOR + '</script>'
        text = re.sub(r'<script src="\./(?!pwa)[\w-]+\.js"></script>\s*', '', text)
        at = text.index('<script src="./pwa.js"')
        return text[:at] + script + text[at:]
    return text


Path.read_text = _read
