"""v645: Meal Groups menus as bottom sheets (item 18, first step). Run: python3 tests/v645_bottom_sheet_browser.py [shots-dir]"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402
import v640_marker_sort_browser  # noqa: E402,F401  (adds window.v9 hook helpers)

_args = [a for a in sys.argv[1:] if not a.startswith('--')]
SHOTS = Path(_args[0] if _args else '/tmp/v645')
SHOTS.mkdir(parents=True, exist_ok=True)
SHEET = '.compact-meal-dialog.bottom-sheet'
sb.fixture.HOOK += r'''window.v10={groups:()=>openGroupsPageMenu(),menu:(c,r)=>openGroupMealsMenu(c,r),
 empty:()=>{const n="Weeknight Slow Cooker and Instant Pot Comfort Dinners";if(!cats.includes(n)){cats.push(n);persist()}openGroupMealsMenu(n,null)},
 pin:n=>{meals.find(m=>m.name===n).upNextStar=true;persist();renderList()},
 move:(a,b)=>{const f=n=>meals.find(m=>m.name===n);reorderUpNextRecipe(f(a),f(b),true)}};'''


def shot(p, name, tag):
    p.screenshot(path=str(SHOTS / ('%s-%s.png' % ('test' if 'test' in name else 'app', tag))))


def check_sheet(p, check):
    if not check:
        return
    assert p.locator(SHEET).count() == 1, 'opens as a bottom sheet'
    box = p.locator(SHEET + ' > [role=dialog]').bounding_box()
    vh = p.viewport_size['height']
    assert abs(box['y'] + box['height'] - vh) < 2, ('anchored to the bottom', box)
    assert abs(box['width'] - p.viewport_size['width']) < 2, ('full width', box)
    assert p.locator(SHEET + ' .sheet-handle').count() == 1, 'drag handle'
    rows = p.locator(SHEET + ' .more-option-row')
    for i in range(rows.count()):
        r = rows.nth(i).bounding_box(); s = rows.nth(i).locator('svg').bounding_box()
        assert s['x'] - r['x'] < 24, ('icon left-aligned', i, r, s)


def run(browser, name, check=True):
    c, p, errors, prefix = sb.open_page(browser, name, width=360)
    ev = p.evaluate
    cat = ev('v9.cat()')
    ev('c=>v9.seed(c)', cat); p.wait_for_timeout(900)
    # Meal Groups page menu
    ev('v10.groups()'); p.wait_for_timeout(400)
    check_sheet(p, check)
    if check:
        labels = [t.strip() for t in p.locator(SHEET + ' .more-option-label').all_inner_texts()]
        assert 'One column view' in labels or 'Two column view' in labels, labels
    shot(p, name, '1-groups-menu')
    if check:  # X closes
        p.locator('[aria-label="Close meal groups options"]').click(); p.wait_for_timeout(500)
        assert p.locator('.compact-meal-dialog:not(.meal-action-shield)').count() == 0
        # tapping the dimmed area closes
        ev('v10.groups()'); p.wait_for_timeout(400)
        p.mouse.click(180, 40); p.wait_for_timeout(500)
        assert p.locator(SHEET).count() == 0, 'backdrop tap closes'
        # swipe down on the handle closes
        ev('v10.groups()'); p.wait_for_timeout(400)
        h = p.locator(SHEET + ' .sheet-handle').bounding_box()
        x, y = h['x'] + h['width'] / 2, h['y'] + h['height'] / 2
        ev('''([x,y])=>{const el=document.querySelector('.bottom-sheet .sheet-handle');const t=(type,yy)=>el.dispatchEvent(new PointerEvent(type,{bubbles:true,pointerId:1,clientX:x,clientY:yy,pointerType:'touch'}));t('pointerdown',y);t('pointermove',y+60);t('pointermove',y+140);t('pointerup',y+140)}''', [x, y])
        p.wait_for_timeout(600)
        assert p.locator(SHEET).count() == 0, 'swipe down closes'
        # One column view toggles the label and still works
        ev('v10.groups()'); p.wait_for_timeout(400)
        before = p.locator(SHEET + ' .more-option-label', has_text='column view').inner_text()
        assert before == 'Two column view', before
        p.locator(SHEET + ' .more-option-row', has_text='column view').click(); p.wait_for_timeout(600)
        ev('v10.groups()'); p.wait_for_timeout(400)
        assert p.locator(SHEET + ' .more-option-label', has_text='column view').inner_text() == 'One column view'
        shot(p, name, '1b-groups-menu-toggled')
        p.locator('[aria-label="Close meal groups options"]').click(); p.wait_for_timeout(500)
    else:
        ev("document.querySelector('[aria-label=\"Close meal groups options\"]').click()"); p.wait_for_timeout(500)
    # Paused section menu (has Sort meals)
    ev('c=>v9.menu(c)', cat); p.wait_for_timeout(400)
    check_sheet(p, check)
    if check:
        assert p.locator(SHEET + ' .more-option-row', has_text='Reorder meals').count() == 0, 'no Reorder in Paused'
    shot(p, name, '2-paused-menu')
    p.locator('.more-option-row', has_text='Sort meals').click(); p.wait_for_timeout(500)
    check_sheet(p, check)
    shot(p, name, '3-sort-menu')
    if check:
        p.locator('.keep-meal-choice', has_text='Recently added').click(); p.wait_for_timeout(600)
        assert ev("(typeof testStorage!=='undefined'?testStorage:localStorage).getItem('mealRotationPausedSortV1')") == 'recent'
        sec = '.master-category-card[data-category="%s"] [data-recipe-section=up-next] .master-category-meal-name' % cat
        shown = [t.strip() for t in p.locator(sec).all_inner_texts()]
        # Manual reorder: same order on screen, choice is remembered (v652: no reorder mode; a tip says to touch and hold)
        p.locator('.master-category-card[data-category="%s"] .group-section-sort' % cat).click(); p.wait_for_timeout(400)
        p.locator('.keep-meal-choice', has_text='Manual reorder').click(); p.wait_for_timeout(700)
        assert ev("(typeof testStorage!=='undefined'?testStorage:localStorage).getItem('mealRotationPausedSortV1')") == 'manual'
        assert p.locator('.organize-mode-done').count() >= 1 and p.locator('.organize-drag-handle').count() >= 2, 'v653: handles + Done'
        assert [t.strip() for t in p.locator(sec).all_inner_texts()] == shown, ('no jump when switching to manual', shown, [t.strip() for t in p.locator(sec).all_inner_texts()])
        shot(p, name, '3b-manual-reorder-mode')
        p.locator('.organize-mode-done').first.click(); p.wait_for_timeout(500)
        assert [t.strip() for t in p.locator(sec).all_inner_texts()] == shown, 'order kept after Done'
        ev('([a,b])=>v10.move(a,b)', ['Zeta Soup', shown[0]]); p.wait_for_timeout(500)
        assert [t.strip() for t in p.locator(sec).all_inner_texts()][0] == 'Zeta Soup', 'a manual move sticks'
        ev('c=>v9.menu(c)', cat); p.wait_for_timeout(300); p.locator('.more-option-row', has_text='Sort meals').click(); p.wait_for_timeout(300)
        assert p.locator('.keep-meal-choice', has_text='Manual reorder').locator('input').is_checked()
        p.locator('[aria-label="Close sort options"]').click(); p.wait_for_timeout(500)
    else:
        p.locator('[aria-label="Close sort options"]').click(); p.wait_for_timeout(500)
    if check:  # pinned meals stay above unpinned under every sort; sorting happens inside each part
        ev('c=>v9.seed(c)', cat); p.wait_for_timeout(800)
        ev('n=>v10.pin(n)', 'Zeta Soup'); ev('n=>v10.pin(n)', 'Alpha Stew'); p.wait_for_timeout(500)
        sec = '.master-category-card[data-category="%s"] [data-recipe-section=up-next] .master-category-meal-name' % cat
        P, V = 'Peruvian Anticuchos de Carne (Grilled Beef Skewers with Aji Verde)', 'Vietnamese Thit Nuong (Grilled Lemongrass Pork) Rice-Noodle Bowls'
        want = {'A to Z': ['Alpha Stew', 'Zeta Soup', P, V], 'Recently added': ['Alpha Stew', 'Zeta Soup', V, P],
                'AI recipes first': ['Alpha Stew', 'Zeta Soup', P, V], 'Manual reorder': ['Alpha Stew', 'Zeta Soup', P, V]}
        for label in ('Recently added', 'A to Z', 'AI recipes first', 'Manual reorder'):
            ev('c=>v9.menu(c)', cat); p.wait_for_timeout(300)
            p.locator('.more-option-row', has_text='Sort meals').click(); p.wait_for_timeout(300)
            p.locator('.keep-meal-choice', has_text=label).click(); p.wait_for_timeout(600)
            got = [t.strip() for t in p.locator(sec).all_inner_texts()]
            assert got == want[label], (label, got)
            if label == 'Manual reorder': p.locator('.organize-mode-done').first.click(); p.wait_for_timeout(400)
        shot(p, name, '3c-pinned-first')
    # In rotation section menu, with a long group name
    ev('c=>v10.menu(c,"rotation")', cat); p.wait_for_timeout(400)
    check_sheet(p, check)
    shot(p, name, '4-rotation-menu')
    p.locator('[aria-label="Close meal options"]').click(); p.wait_for_timeout(500)
    # whole-group menu (no rotation subsection), greyed rows for an empty group
    ev('v10.empty()'); p.wait_for_timeout(400)
    check_sheet(p, check)
    if check:
        assert p.locator(SHEET + ' .more-option-row:disabled').count() >= 1, 'greyed rows'
    shot(p, name, '5-empty-group-menu')
    p.locator('[aria-label="Close meal options"]').click(); p.wait_for_timeout(500)
    # other compact menus are unchanged (Groceries options stays centered)
    if check:
        assert p.locator(SHEET).count() == 0
    assert not errors, errors
    c.close()
    print('PASS', name, 'v645 bottom sheets')


if __name__ == '__main__':
    check = '--baseline' not in sys.argv
    if not check:
        SHOTS = Path('/tmp/v645-before'); SHOTS.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for nm in ('index.html', 'meal-rotation-test.html'):
            run(b, nm, check)
