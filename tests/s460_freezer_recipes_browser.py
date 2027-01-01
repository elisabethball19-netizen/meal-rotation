"""S460 (Elisabeth 2026-12-31 10:02 PM and 2027-01-01 11:58 AM): a freezer meal is a recipe of its own. Both app files: its two parts, what it shows, asks groceries for and reminds of on the
day it is planned, following the original until it is changed, the name, older freezer steps moving over once, deleting either one, pausing the original, what leaves it alone
(Suggest meal, duplicates, regroup, spice mixes), a backup. Made-up recipes only.
Run: python3 tests/s460_freezer_recipes_browser.py [index.html|meal-rotation-test.html]  (360px shots in /tmp/s460)"""
import sys, json; from pathlib import Path; sys.path.insert(0, str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import find_spice_mixes_browser as fm
sb = fm.sb; OUT = Path('/tmp/s460'); OUT.mkdir(parents=True, exist_ok=True)
sb.fixture.HOOK += r'''window.s460={run:code=>eval(code)};'''
STEW = 'Beef stew with potatoes, carrots and a very long name for the whole family'; F = 'Freezer beef' + STEW[4:]


def run(b, name):
    c, p, errors, prefix = sb.open_page(b, name); p.set_viewport_size({'width': 360, 'height': 780}); p.set_default_timeout(8000); wait = p.wait_for_timeout; test = 'test' in name
    ev = lambda code: p.evaluate('c=>s460.run(c)', code.replace('localStorage', 'testStorage') if test else code); J = json.dumps
    shot = lambda s: p.screenshot(path=str(OUT / (name.split('.')[0] + '-' + s + '.png')))
    get = lambda n: ev('meals.find(m=>m.name===%s)||null' % J(n)); v = p.locator('#recipeViewer'); undo = lambda w='undo': (p.locator('#' + w).evaluate('b=>b.click()'), wait(300))
    opened = lambda n: (ev('openRecipeViewer(meals.find(m=>m.name===%s))' % J(n)), wait(500)); close = lambda: (ev('closeRecipeViewer()'), wait(400))
    p.evaluate('o=>mixT.add(o)', {'name': STEW, 'ingredients': ['2 lb beef chuck, cubed', '1 onion, diced', '1 tsp dried thyme', '1 tsp paprika', '1 tsp garlic powder', '4 cups beef broth', '1 lb potatoes, cubed', '¼ cup fresh parsley, for garnish'], 'instructions': fm.STEP('Brown the beef with the thyme, paprika and garlic powder.') + [{'type': 'step', 'text': t} for t in ['Add the onion and broth and simmer 1½ hours.', 'Add the potatoes and simmer 25 minutes, until tender. Sprinkle with the parsley and serve.']]})
    ev("(()=>{const m=meals.find(m=>m.name===%s);m.recipeStatus='rotation';m.rotation=true;m.prep=25;m.notes='Everyone liked it.';makeAheadDisplayPrefs.automaticDefrost=makeAheadDisplayPrefs.automaticMarinating=true;m.freezerNotes=freezerText(freezerCheck(m));m.freezerLine='x';persist()})()" % J(STEW))
    # ---- steps an older version kept on the original: moved over once, at the start
    p.reload(); wait(2600); f = get(F); assert f and f['freezerOf']['kind'] == 'whole' and f['cat'] == 'Freezer meals' and 'freezerNotes' not in get(STEW) and ev('history.length') == 0, f
    assert f['ingredients'] == ['2 lb beef chuck, cubed', '1 onion, diced', '1 tsp dried thyme', '1 tsp paprika', '1 tsp garlic powder', '4 cups beef broth', 'On the day:', '1 lb potatoes, cubed', '¼ cup fresh parsley, for garnish'], f['ingredients']
    assert [x['text'] for x in f['instructions']] == ['Make ahead', 'Brown the beef with the thyme, paprika and garlic powder.', 'Add the onion and broth and simmer 1½ hours.', 'Leave out the potatoes. Cool it quickly in shallow containers, write the date on them and freeze.', 'On the day you eat it', 'Thaw it in the fridge, starting the day before.', 'Cook the potatoes.', 'Add them and heat everything to 165°F.', 'Sprinkle with the parsley and serve.'], f['instructions']
    p.reload(); wait(2200); assert ev('meals.filter(m=>m.freezerOf).length') == 1
    opened(F); t = v.inner_text(); assert 'Make ahead' in t and 'On the day' in t and 'No prep or cook time' not in t and not v.locator('.spice-mix-tip').count(); shot('1-freezer-recipe')
    v.locator('.freezer-link').scroll_into_view_if_needed(); shot('2-freezer-recipe-end'); close()
    # ---- planned on a day: only that day's part, fresh groceries, one thaw reminder
    day = ev("(()=>{const m=meals.find(m=>m.name===%s),d='Thursday';weekdayCategories[d]=m.cat;const k=weekdaySlotKey(d,m.cat);weekdayMealOverrides[k]=String(m.id);saveActiveMealPlan();persist();const e=getDisplayedWeekdayMealsForPlan(mealPlans.find(x=>x.id===activePlanId)).find(e=>String(e.meal.id)===String(m.id));return e&&[e.day,e.cat]})()" % J(F)); assert day, 'planned'
    ev("(()=>{const m=meals.find(m=>m.name===%s);openSavedMealRecipe(m,cookingContext(activePlanId,%s,%s,m))})()" % (J(F), J(day[0]), J(day[1]))); wait(600); t = v.inner_text(); lines = v.locator('.recipe-viewer-ingredients .cooking-item').all_inner_texts()
    assert lines == [F + ', thawed', '1 lb potatoes, cubed', '¼ cup fresh parsley, for garnish'] and 'Make ahead' not in t and 'On the day you eat it' in t and 'simmer' not in t and v.locator('.recipe-viewer-steps li').count() == 4, lines; shot('3-planned-day')
    s = v.locator('.recipe-viewer-steps .cooking-item').nth(1); s.click(); wait(400); assert v.locator('.recipe-viewer-ingredients .cooking-complete').all_inner_texts() == ['1 lb potatoes, cubed'] or v.locator('.recipe-viewer-steps .cooking-complete').count() == 1; v.locator('.freezer-link').click(); wait(500); assert v.locator('.freezer-link').inner_text() == 'Freezer recipe\n' + F; close()
    if v.count() and v.is_visible(): close()
    g = ev("getGroceryContributions(false,'rotation').filter(x=>x.mealName===%s).map(x=>x.original)" % J(F)); assert set(g) <= {'1 lb potatoes, cubed', '¼ cup fresh parsley, for garnish'} and '1 lb potatoes, cubed' in g, g
    ev("(()=>{const m=meals.find(m=>m.name===%s);openTopIngredientChooser(m)})()" % J(F)); wait(500); w = p.locator('[role=dialog][aria-label="Edit groceries"]'); t = w.inner_text(); assert 'potatoes' in t and 'parsley' in t and 'beef chuck' not in t and 'broth' not in t, t; shot('3b-edit-groceries'); p.go_back(); wait(400); assert not w.count()
    assert ev("extraDefaultLines(meals.find(m=>m.freezerOf))") == ['1 lb potatoes, cubed', '¼ cup fresh parsley, for garnish'] and ev("freezerDayLines({freezerOf:{count:1},ingredients:['a','b']})") == ['b']
    todo = ev("scheduledMakeAheadTasks(true).filter(x=>x.entry.meal.name===%s).map(x=>x.task.description)" % J(F)); assert todo == ['Thaw ' + F], todo
    # ---- it follows the original until it is changed
    ev("(()=>{const m=meals.find(m=>m.name===%s);m.ingredients=[...m.ingredients,'2 carrots'];persist()})()" % J(STEW)); assert '2 carrots' in get(F)['ingredients'] and get(F)['ingredients'].index('2 carrots') < get(F)['ingredients'].index('On the day:')
    ev("(()=>{const m=meals.find(m=>m.name===%s);m.name='Stew';persist()})()" % J(STEW)); assert get('Freezer stew')['makeAheadTasks'][0]['description'] == 'Thaw Freezer stew'; ev("(()=>{const m=meals.find(m=>m.name==='Stew');m.name=%s;persist()})()" % J(STEW)); assert get(F)
    ev("(()=>{const m=meals.find(m=>m.name===%s);m.ingredients=['my own list'];persist();const o=meals.find(m=>m.name===%s);o.ingredients=[...o.ingredients,'1 bay leaf'];persist()})()" % (J(F), J(STEW))); assert get(F)['ingredients'] == ['my own list'], 'hers stays'
    # ---- left alone by what works on ordinary recipes
    assert ev("freezerStatus(meals.find(m=>m.freezerOf))") == 'rotation'; ev("setRecipeStatus(meals.find(m=>m.name===%s),'up-next')" % J(STEW)); assert ev("freezerStatus(meals.find(m=>m.freezerOf))") == 'up-next'; ev("setRecipeStatus(meals.find(m=>m.name===%s),'rotation')" % J(STEW))
    assert ev("regroupLive(meals.find(m=>m.freezerOf))") is False and ev("spiceMixCandidate(meals.find(m=>m.freezerOf))") is None and ev("freezerFindings().filter(f=>f.meal.freezerOf).length") == 0 and ev("freezerFindings().find(f=>f.meal.name===%s).tagged" % J(STEW)) is True
    # ---- linked copies: in a second group it is still the same one
    ev("(()=>{const m=meals.find(m=>m.name===%s),b={...JSON.parse(JSON.stringify(m)),id:id++,cat:cats.find(c=>c!==m.cat&&c!=='Freezer meals')};m.linkGroup=b.linkGroup='linked-'+m.id+'-123';meals.push(b);persist()})()" % J(STEW)); assert ev("freezerSource(meals.find(m=>m.freezerOf))?.name") == STEW and ev("meals.filter(m=>m.freezerOf).length") == 1
    # ---- the original deleted: it stays, without a link; the freezer recipe deleted: the original is not asked about again
    ev("deleteRecipesToBin({ids:meals.filter(m=>m.name===%s).map(m=>String(m.id)),reason:'cleanup'})" % J(STEW)); wait(300); opened(F); assert not v.locator('.freezer-link').count(); close(); undo(); assert get(STEW) and ev("freezerSource(meals.find(m=>m.freezerOf))?.name") == STEW
    ev("deleteRecipesToBin({ids:[String(meals.find(m=>m.freezerOf).id)],reason:'cleanup'})"); wait(300); assert not get(F); opened(STEW); assert not v.locator('.freezer-link').count(); close(); assert ev("cookShare().meals.length") == 0; p.reload(); wait(2200); assert not get(F), 'not made again by itself'
    # ---- steps the person wrote are kept, as its notes; a backup keeps the link
    ev("(()=>{const m=meals.find(m=>m.name===%s);m.freezerMade=undefined;m.freezerNotes='Freeze in two bags.';freezerMoveOver()})()" % J(STEW)); assert get(F)['notes'] == 'Freeze in two bags.'; ev("validateStartupStorage(captureBackupStorage().storage||captureBackupStorage())"); assert ev("JSON.parse(captureState()).meals.find(m=>m.freezerOf).freezerOf.source").startswith('shared:')
    assert [ev('freezerRecipeName(%s)' % J(n)) for n in ['Beef Stew', 'Korean beef', 'Turkey chili', 'Freezer burritos', 'Mom’s chili']] == ['Freezer Beef Stew', 'Freezer Korean beef', 'Freezer turkey chili', 'Freezer burritos (freezer)', 'Freezer Mom’s chili']
    ev('openMasterCategories();renderList()'); wait(300); ev("masterExpansionInitialized=true;masterExpandedCategories.add('Freezer meals');renderList()"); wait(300); card = p.locator('.master-category-card', has_text='Freezer meals').last; card.scroll_into_view_if_needed(); assert F in card.inner_text(); shot('4-group')
    assert not errors, errors; c.close(); print('PASS', name, 's460', flush=True)


if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch(args=['--no-sandbox'])
        for n in sys.argv[1:] or ['index.html', 'meal-rotation-test.html']: run(b, n)
        b.close()
