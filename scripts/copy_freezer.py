"""Copies freezer.js (freezer meals and spice mixes shared with Smorgas Chored, O62) into meal-rotation-test.html.
Run it from the repository's main folder after changing it: python3 scripts/copy_freezer.py"""
TEST, START, END = 'meal-rotation-test.html', '/* O62 (Elisabeth 2026-12-31): freezer meals', '/* end of freezer.js */\n'
s = open(TEST).read()
code = open('freezer.js').read().replace('localStorage', 'testStorage')
if START in s: s = s[:s.index(START)] + code + s[s.index(END) + len(END):]
else:
    at = s.index('/* THE WORDS AND SCENES OF THE PAGE VIDEOS'); s = s[:at] + code + s[at:]
open(TEST, 'w').write(s)
print('Copied into', TEST)
