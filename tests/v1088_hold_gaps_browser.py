"""S344: places where a hold did nothing: a finger that drifts a little, a row's arrow and last cooked date, days, group names, the Menu's typed sides, recipe names on the
Shopping List, Restock items, and rows in windows. Real touch input (CDP), both app files. Run: python3 tests/v1088_hold_gaps_browser.py [file]"""
import json, sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
sb.fixture.HOOK += "window.h1088={x:src=>eval(src)};"
OUT = Path('/tmp/v1088'); OUT.mkdir(exist_ok=True)


def run(browser, name):
    app = name.split('.')[0]; st = 'testStorage' if 'test' in name else 'localStorage'
    c, p, errors, _ = sb.open_page(browser, name, height=800); cdp = c.new_cdp_session(p)
    ev = lambda code: p.evaluate('h1088.x(%s)' % json.dumps(code)); wait = lambda n=300: p.wait_for_timeout(n)
    def finger(kind, x=0, y=0): cdp.send('Input.dispatchTouchEvent', {'type': kind, 'touchPoints': [] if kind == 'touchEnd' else [{'x': x, 'y': y}]})
    def hold(el, drift=0, late=0, keep=None, dx=None):
        el.evaluate("e=>e.scrollIntoView({block:'center',behavior:'instant'})"); wait(80); b = el.bounding_box(); x, y = b['x'] + (dx or min(b['width'] / 2, 40)), b['y'] + min(b['height'] / 2, 16)
        finger('touchStart', x, y); wait(120)
        for i in range(1, 5) if drift else (): finger('touchMove', x, y + drift * i / 4); wait(20)
        wait(560)
        if keep: p.screenshot(path=str(OUT / ('%s-%s.png' % (app, keep))))
        for i in range(1, 5) if late else (): finger('touchMove', x, y + drift + late * i / 4); wait(20)
        finger('touchEnd'); wait(450)
    top = lambda: p.evaluate("()=>{const d=[...document.querySelectorAll('[role=dialog]')].filter(e=>e.getClientRects().length&&getComputedStyle(e).visibility!=='hidden').at(-1);return d?(d.getAttribute('aria-label')||d.querySelector('h3,strong')?.textContent):null}")
    value = lambda: p.evaluate("()=>[...document.querySelectorAll('[role=dialog] input[type=text],[role=dialog] textarea')].map(e=>e.value)")
    editing = lambda: ev("editId===null?null:meals.find(m=>String(m.id)===String(editId))?.name")
    def leave():
        for _ in range(4):
            if editing() is None and top() is None: return
            p.go_back(); wait(400)
        raise AssertionError((editing(), top()))
    def edits(el, meal, label, **k): hold(el, **k); assert editing() == meal, (label, meal, editing(), top()); leave()
    def opens(el, title, label, text=None, **k):
        hold(el, **k); assert title in (top() or ''), (label, title, top(), editing())
        if text: assert text in value(), (label, text, value())

    # Meals: a drifting finger, the arrow, last cooked, the group name, the day, an empty day
    ev("meals.find(m=>m.id===2).serveWithEntriesV1=[{id:'butter',type:'simple',name:'Butter',ingredients:[],always:true}];persist();follow126.home()"); wait()
    card = lambda: p.locator('.plan-meal-card[data-meal-id="2"]').first; meal = ev("meals.find(m=>m.id===2).name")
    edits(card().locator('.mealname').first, meal, 'finger drifts 12px', drift=12); edits(card().locator('.mealname').first, meal, 'drifts, then again as it lets go', drift=10, late=4)
    edits(card().locator('button[aria-label^="Meal actions"]'), meal, 'the arrow', dx=20); assert not card().locator('.shared-meal-action-grid:visible').count(), 'and the card stays closed'
    if card().locator('.plan-cooked-detail').count(): edits(card().locator('.plan-cooked-detail'), meal, 'last cooked')
    opens(card().locator('.plan-card-group'), 'Edit group', 'group name on a card', 'Rice', keep='card-group'); leave()
    opens(card().locator('.plan-date'), 'meal groups', 'the day', dx=20); opens(p.locator('.recurring-group-row label').first, 'Edit group', 'a group in the day window', keep='day-group-edit', dx=90)
    p.screenshot(path=str(OUT / (app + '-day-group-open.png'))); field = p.locator('[aria-label="Group name"]'); was = field.input_value(); field.fill(was + ' two'); p.locator('[aria-label="Save group changes"]').click(); wait(700); assert 'meal groups' in (top() or '') and p.locator('.recurring-group-row', has_text=was + ' two').count() == 1, ('the day window shows the new name', top()); leave(); group = was + ' two'
    empty = p.locator('.plan-meal-card', has=p.locator('.empty-plan-note')); assert empty.count(); opens(empty.first.locator('.mealname'), 'meal groups', 'an empty day'); leave()

    # Menu: a typed side
    ev("follow126.home()"); wait(); ev("showTop=true;allMealsActive=true;aiTabActive=false;groceryTabActive=false;showMealPlanTabs=true;setWeekMenu(true);render();document.querySelectorAll('.days-collapsible').forEach(d=>d.open=true)"); wait(400)
    side = p.locator('.days-side:visible', has_text='Butter').first; opens(side, 'Rename side', 'typed side on the Menu', 'Butter', keep='menu-side')
    p.locator('[role=dialog] input[type=text]').last.fill('Garlic butter'); p.locator('[role=dialog] [aria-label^=Save]').last.click(); wait(500); assert p.locator('.days-side', has_text='Garlic butter').count() >= 1, 'the Menu shows the new name'
    ev("showMealPlanTabs=false")

    # Recipes: the arrow, last cooked
    ev("showTop=false;allMealsActive=false;setRecipesTab('all');renderList({readOnly:true})"); wait(400); row = lambda: p.locator('.all-recipes-row').first; n = row().locator('.master-category-meal-name').inner_text()
    edits(row().locator('button[aria-expanded]').last, n, 'arrow of a recipe row', dx=20)
    # a drag that has started never edits
    ev("setRecipesTab('groups');renderList({readOnly:true})"); wait(400); p.locator('.master-category-card[data-category="%s"] .master-category-title' % group).click(); wait(500)
    rows = p.locator('.master-category-card[data-category="%s"] .master-category-meal:visible' % group); assert rows.count() > 1
    first = rows.first.locator('.master-category-meal-name').first; n = first.inner_text(); hold(first, late=24); assert editing() is None and top() is None, 'moving a held row drags it'; ev('renderList({readOnly:true})'); wait()
    first = p.locator('.master-category-card[data-category="%s"] .master-category-meal:visible .master-category-meal-name' % group).first; edits(first, first.inner_text(), 'a group row with a drifting finger', drift=12)

    # Plan ahead: a planned dinner's row
    ev("(()=>{const l=plannedMealsFor();putPlannedMeal(l,'2027-01-16',{custom:true,name:'Pizza night'});savePlannedMeals(activePlanId,l);openPlanAheadDialog()})()"); wait(); was = top(); hold(p.locator('.plan-ahead-row', has_text='Pizza night'), dx=90, keep='plan-row'); p.screenshot(path=str(OUT / (app + '-plan-picker.png'))); assert top() != was, (was, top()); leave()

    # Shopping List: a drifting finger, a recipe's name in an open item, a Restock item
    ev("%s.setItem('mealRotationGroceryPeriodV1','current');%s.setItem('mealRotationGroceryViewV1','combined');showTop=true;allMealsActive=false;aiTabActive=false;groceryTabActive=true;editId=null;renderList({readOnly:true})" % (st, st)); wait()
    item = p.locator('.grocery-aisle .grocery-ingredient-name').first; hold(item, drift=12); assert top() == 'Edit grocery item', top(); leave()
    p.locator('.grocery-aisle .grocery-ingredient-name').first.click(); wait(); link = p.locator('.grocery-recipe-link:visible').first; n = ev("meals.find(m=>String(m.id)===%s).name" % json.dumps(link.get_attribute('data-meal-id'))); edits(link, n, 'recipe name in an open item', keep='shopping-recipe')
    # Windows: Edit groceries of a typed meal or side, company snacks, the notes list
    ev("openSimpleSideGroceries({name:'Tacos',ingredients:[{id:'a',text:'8 tortillas'}]},()=>{})"); wait(); hold(p.locator('.simple-side-groceries .grocery-include-row').first, dx=90); assert '8 tortillas' in value(), value(); leave()
    ev("openEventGroceries('company')"); wait(); p.locator('[aria-label="Add an ingredient"]').fill('Crackers'); p.locator('.event-grocery-window .smallbtn', has_text='Add').click(); wait(); hold(p.locator('.event-grocery-window .grocery-include-row', has_text='Crackers'), dx=90); assert 'Crackers' in value(), value(); leave()
    ev("showTop=false;groceryTabActive=false;setRecipesTab('notes');renderList({readOnly:true});openKitchenNotesList()"); wait(); r = p.locator('[role=dialog] .more-option-row').first; t = r.inner_text(); opens(r, 'Edit note', 'a note in the notes window', dx=90); assert t in value(), value(); leave()
    assert not errors, errors
    c.close(); print('ok', name)


if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for name in sys.argv[1:] or ('index.html', 'meal-rotation-test.html'): run(b, name)
        b.close()
