"""Copies the page videos (pagevideos.js, pagevideo.js and their part of styles.css) into meal-rotation-test.html.
Run it from the repository's main folder after changing one of them: python3 scripts/copy_page_videos.py"""
TEST = 'meal-rotation-test.html'
s = open(TEST).read()
start = s.index('/* THE WORDS AND SCENES OF THE PAGE VIDEOS') if '/* THE WORDS AND SCENES OF THE PAGE VIDEOS' in s else s.index('/* O57: "See what this page does"')
end = s.index('function appendOnboardingHint(parent){')
s = s[:start] + open('pagevideos.js').read() + open('pagevideo.js').read().replace('window.localStorage', 'testStorage') + s[end:]
css = open('styles.css').read()
start = s.index('/* O57: the short moving')
end = s.index('</style></head><body><div id="test-banner"')
s = s[:start] + css[css.index('/* O57: the short moving'):] + s[end:]
open(TEST, 'w').write(s)
print('Copied into', TEST)
