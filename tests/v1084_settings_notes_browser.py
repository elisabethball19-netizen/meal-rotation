"""S340: every note under a switch in Settings sits the same distance below its words, lined up with them, in one size and color.
Run: python3 tests/v1084_settings_notes_browser.py [index.html|meal-rotation-test.html]"""
import sys
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb

NOTES = '''()=>{const box=n=>{const r=document.createRange();r.selectNodeContents(n);return r.getBoundingClientRect()};
return [...document.querySelectorAll('#settingsPanel p.muted,#settingsPanel .settings-display-option-help')].filter(n=>n.getClientRects().length).map(n=>{
 const label=[n.closest('label'),n.previousElementSibling,n.parentElement.previousElementSibling].find(x=>x&&x.matches('.settings-display-option'));if(!label||!label.querySelector('.preference-switch'))return null;
 const words=label.querySelector('.settings-display-option-copy>span')||label.querySelector('.settings-display-option-copy'),c=getComputedStyle(n);
 return {note:n.textContent.slice(0,40),gap:Math.round((box(n).top-box(words).bottom)*10)/10,left:Math.round(box(n).left-box(words).left),size:c.fontSize,color:c.color}}).filter(Boolean)}'''


def section(page, name, last=False):
    summary = page.locator('#settingsPanel summary', has_text=name)
    summary = summary.last if last else summary.first
    if summary.evaluate('n=>!n.parentElement.open'):
        summary.click()
        page.wait_for_timeout(250)


def main():
    name = sys.argv[1] if len(sys.argv) > 1 else 'index.html'
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        context, page, errors, _ = sb.open_page(browser, name, height=1600)
        page.click('#settings')
        page.wait_for_timeout(300)
        seen = {}
        for size in ('Normal', 'Extra Large'):
            section(page, 'Display')
            section(page, 'General', True)
            page.get_by_text(size, exact=True).click()
            page.wait_for_timeout(200)
            for title in ('Weekly schedule', 'Groceries', 'Ask AI'):
                section(page, title)
            switch = page.locator('[data-store-tabs] input')
            if not switch.is_checked():
                switch.click()
                page.wait_for_timeout(150)
            notes = page.evaluate(NOTES)
            for title in ('Meal cards', 'Recipe to-dos'):
                section(page, title, True)
                notes += page.evaluate(NOTES)
            text = ' '.join(n['note'] for n in notes)
            for part in ('we fill in each week', 'Tick two or more', 'Defrost reminders', 'Feed your starter', 'Get recipe ideas'):
                assert part in text, (size, part, text)
            looks = {(n['gap'], n['left'], n['size'], n['color']) for n in notes}
            assert len(looks) == 1, (size, notes)
            seen[size] = looks
        assert seen['Normal'] != seen['Extra Large'], seen
        assert not errors, errors
        context.close()
        browser.close()
    print('PASS', name, seen['Normal'])


if __name__ == '__main__':
    main()
