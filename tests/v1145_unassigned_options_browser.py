"""S399 (her ask 2026-12-29 with a picture): meals in Unassigned, AI recipes and Clipped recipes open with the arrow, like meals in a group, and show
Edit recipe, Groceries, Schedule, Scale, Ask AI and Adjust, never Pin; the name opens the recipe (S409). Run: python3 tests/v1145_unassigned_options_browser.py"""
import os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
sb.fixture.HOOK += 'window.v1145={run:code=>eval(code)};'
OUT = Path(os.environ.get('V1145_OUT', '/tmp/v1145')); OUT.mkdir(parents=True, exist_ok=True)
LONG = 'Chicken in Salsa Verde Tamal Casserole With a Long Name'
SEED = """(()=>{for(const [name,x] of [['Loose Soup',{prep:10,cook:60,total:70}],['%s',{}],['Plain Beans',{ingredients:[]}],['Robot Stew',{aiRecipe:true}],['Clip Pie',{clippedRecipe:true}]])
 meals.push({id:id++,name,cat:'',rotation:false,recipeStatus:'up-next',ingredients:['1 egg'],instructions:['Cook'],linkGroup:'',...x});
 persist();syncIngredientMaster();document.getElementById('aiToast')?.remove();v1145.show=k=>{setRecipesTab('groups');showTop=false;groceryTabActive=false;allMealsActive=false;editId=null;for(const s of ['ai','clipped','unassigned'])setGroupPageSectionOpen(s,s===k);render()};v1145.show('unassigned')})()""" % LONG
WANT = ['Edit recipe', 'Groceries', 'Schedule', 'Scale', 'Adjust', 'Ask AI']


def run(b, name, width):
    c, p, errors, _ = sb.open_page(b, name, width=width)
    ev = lambda code: p.evaluate('c=>v1145.run(c)', code)
    wait = lambda ms=450: p.wait_for_timeout(ms)
    ev(SEED); wait()
    row = lambda n: p.locator('.unassigned-row', has=p.get_by_role('button', name='Recipe actions for ' + n, exact=True))
    arrow = lambda n: p.get_by_role('button', name='Recipe actions for ' + n, exact=True)
    act = lambda n, a: row(n).locator('.meal-inline-action', has_text=a).first
    shot = lambda s: p.screenshot(path=str(OUT / f'{name.split(".")[0]}-{width}-{s}.png'))
    back = lambda: (p.go_back(), wait())

    def labels(n):
        """as they read on screen, row by row"""
        return row(n).evaluate("r=>[...r.querySelectorAll('.group-inline-actions>button')].map(x=>[x.getBoundingClientRect(),x.textContent.trim()]).sort((a,b)=>a[0].top-b[0].top||a[0].left-b[0].left).map(x=>x[1])")

    def opened(n):
        if arrow(n).get_attribute('aria-expanded') != 'true': arrow(n).click(); wait()

    # every section: the six options, no Pin, no pencil, nothing sideways
    for section, n in [('ai', 'Robot Stew'), ('clipped', 'Clip Pie'), ('unassigned', 'Plain Beans'), ('unassigned', LONG), ('unassigned', 'Loose Soup')]:
        ev(f"v1145.show('{section}')"); wait(); opened(n)
        assert labels(n) == WANT, (n, labels(n))
        assert not p.locator('.unassigned-edit').count() and p.locator('.unassigned-row .group-inline-panel').count() == 1
        assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
    row('Loose Soup').scroll_into_view_if_needed(); shot('open')
    # a tick stays when a row opens and closes, and the other way round
    box = lambda n: row(n).locator('input.check')
    box('Plain Beans').click(); arrow('Loose Soup').click(); wait()
    assert arrow('Loose Soup').get_attribute('aria-expanded') == 'false' and box('Plain Beans').is_checked() and p.locator('[data-group-section=unassigned] .unassigned-bulk-count').inner_text() == '1 selected'
    opened('Loose Soup'); box('Plain Beans').click(); assert p.locator('[data-group-section=unassigned] .unassigned-float').is_hidden() and arrow('Loose Soup').get_attribute('aria-expanded') == 'true'
    # picking in a group leaves these round boxes alone
    ev("beginRecipeBulk(meals.find(m=>m.cat==='Rice'),'Rice')"); wait()
    assert box('Plain Beans').is_enabled() and p.locator('[data-group-section=unassigned] .unassigned-row .unassigned-check').count() == 3; ev('endRecipeBulk(false)'); wait()
    # each option opens its own window; Back comes back to the list and nothing is changed
    before = ev('JSON.stringify(meals)')
    for a in ['Groceries', 'Schedule', 'Scale', 'Ask AI']:
        opened('Loose Soup'); act('Loose Soup', a).click(); wait()
        assert p.locator('[role=dialog]').count(), a
        back(); assert not p.locator('[role=dialog]').count(), a; assert row('Loose Soup').is_visible(), a
    assert ev('JSON.stringify(meals)') == before
    opened('Loose Soup'); row('Loose Soup').locator('.unassigned-name').click(); wait(); assert p.locator('#recipeViewer').count(); back(); assert row('Loose Soup').is_visible()
    opened('Loose Soup'); act('Loose Soup', 'Edit recipe').click(); wait(); assert p.locator('#save').count(); back(); assert row('Loose Soup').is_visible()
    # Adjust marks it, and the closed row shows the mark; Undo takes it off
    opened('Loose Soup'); act('Loose Soup', 'Adjust').click(); wait(); d = p.locator('[role=dialog]').last; assert d.locator('textarea').count()
    d.locator('textarea').fill('Less salt'); d.locator('button[aria-label*="ave"]').first.click(); wait()
    assert ev("meals.find(m=>m.name==='Loose Soup').needsTweaking") is True
    if arrow('Loose Soup').get_attribute('aria-expanded') == 'true': arrow('Loose Soup').click(); wait()
    assert row('Loose Soup').locator('.needs-tweaking-icon').is_visible(); shot('marked')
    ev('undo.click?undo.click():document.getElementById("undo").click()'); wait(); assert not row('Loose Soup').locator('.needs-tweaking-icon').count()
    # the name still opens the recipe
    row(LONG).locator('.unassigned-name').first.click(); wait(); assert p.locator('#recipeViewer').count(); back()
    # Move still works on an open, ticked meal
    opened('Plain Beans'); box('Plain Beans').click(); p.locator('[data-group-section=unassigned] .unassigned-move').click(); wait(); assert p.locator('[role=dialog]').count(); back(); assert box('Plain Beans').is_checked()
    assert not errors, errors
    c.close(); print('PASS', name, width, flush=True)


if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path='/opt/pw-browsers/chromium' if Path('/opt/pw-browsers/chromium').exists() else None)
        for n in ['index.html', 'meal-rotation-test.html']:
            for w in (320, 360): run(b, n, w)
        b.close()
