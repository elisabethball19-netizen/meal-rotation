"""v530: recipe versions are Version 1 (original / recipe merged into) and Version 2; names never change. The recipe opens on
the default; 'View version N' only changes the screen (remembered for the day, tinted pinned bar); the ... menu makes the
other version the default, deletes either version, or unmerges (also after a swap). v526 Back-handling regression kept.
Run: python3 tests/recipe_versions_browser.py"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402
sb.fixture.HOOK += r'''window.vw={add:(name,alt)=>{const m={id:id++,name,cat:cats[0],rotation:true,ingredients:['1 cup rice'],instructions:[{type:'step',text:'Cook.'}],aiAltVersion:{flagsV1:true,savedAt:new Date().toISOString(),ingredients:['2 cups rice'],instructions:[{type:'step',text:'Boil.'}],...alt}};meals.push(m);persist();return m.id},
 open:name=>openSavedMealRecipe(meals.find(m=>m.name===name),null,null),close:()=>closeRecipeViewer(),
 groups:()=>{showTop=false;groceryTabActive=false;aiTabActive=false;allMealsActive=false;if(typeof setMasterCategoriesView==='function')setMasterCategoriesView(true);render()},closing:()=>groupHistoryClosing,viewer:()=>!!recipeViewer,search:()=>openMealSearch(),
 scrollAll:()=>{const v=recipeViewer;v.cover.scrollTop=2000;for(const x of v.content.querySelectorAll('.recipe-pane'))x.scrollTop=2000},
 shown:()=>[...recipeViewer.content.querySelectorAll('.recipe-ingredients-pane [data-cooking-token]')].map(e=>e.textContent.trim()).join('|'),
 ing:name=>meals.find(m=>m.name===name).ingredients.join('|'),alt:name=>meals.find(m=>m.name===name)?.aiAltVersion||null,has:name=>meals.some(m=>m.name===name),
 nextDay:()=>{const k='mealRotationVersionViewV1';for(const s of [window.localStorage,typeof testStorage!=='undefined'?testStorage:null].filter(Boolean)){try{const v=JSON.parse(s.getItem(k)||'null');if(v){v.day='2000-01-01';s.setItem(k,JSON.stringify(v))}}catch(e){}}}};'''


def note(p):
    return ' '.join(p.locator('.recipe-version-note').inner_text().split())


def menu(p):
    p.locator('.recipe-version-more').click(); p.wait_for_timeout(300)
    return p.locator('.ai-version-dialog .ai-choice-title').all_inner_texts()


def pick(p, label):
    p.locator('.ai-version-dialog').get_by_role('button', name=label).click(); p.wait_for_timeout(500)


def run(browser, name):
    c, p, errors, prefix = sb.open_page(browser, name)
    p.evaluate("vw.add('AI Changed',{kind:'original'})"); p.evaluate("vw.add('Merged One',{kind:'original',merged:true,mergedName:'Other Rice'})")
    # AI-changed recipe: default is the AI version = Version 2
    p.evaluate("vw.open('AI Changed')"); p.wait_for_timeout(500)
    assert note(p) == 'Version 2 · View version 1', note(p)
    assert p.evaluate('vw.shown()') == '1 cup rice'
    p.get_by_role('button', name='View version 1').click(); p.wait_for_timeout(400)
    assert p.locator('.recipe-version-note.is-other').count() == 1 and note(p) == 'Viewing version 1 (not your default) Back to version 2', note(p)
    assert p.evaluate('vw.shown()') == '2 cups rice' and p.evaluate("vw.ing('AI Changed')") == '1 cup rice', 'view only, nothing saved'
    assert p.locator('[aria-label="Edit Recipe"], .recipe-ask-ai').count() == 0 or not p.locator('.recipe-ask-ai').is_visible()
    # remembered for the day
    p.evaluate('vw.close()'); p.wait_for_timeout(300); p.evaluate("vw.open('AI Changed')"); p.wait_for_timeout(400)
    assert note(p).startswith('Viewing version 1'), note(p)
    # pinned: scroll the page, bar stays in view
    p.evaluate('vw.scrollAll()'); p.wait_for_timeout(200)
    top = p.evaluate("document.querySelector('.recipe-version-note').getBoundingClientRect().top")
    assert 0 <= top < 400, top
    # next day: back on the default
    p.evaluate('vw.close()'); p.evaluate('vw.nextDay()'); p.evaluate("vw.open('AI Changed')"); p.wait_for_timeout(400)
    assert note(p) == 'Version 2 · View version 1', note(p)
    labels = menu(p)
    assert labels == ['Make version 1 the default', 'Delete version 1', 'Delete version 2'], labels
    pick(p, 'Make version 1 the default')
    assert note(p) == 'Version 1 · View version 2', 'names never change: ' + note(p)
    assert p.evaluate("vw.ing('AI Changed')") == '2 cups rice'
    assert 'Version 1 is now the default' in p.locator('.serving-undo-toast').text_content()
    menu(p); pick(p, 'Delete version 2')
    assert p.evaluate("vw.alt('AI Changed')") is None and p.evaluate("vw.ing('AI Changed')") == '2 cups rice'
    assert p.locator('.recipe-version-note').count() == 0
    p.evaluate('vw.close()'); p.wait_for_timeout(300)
    # merged recipe: Version 1 = recipe merged into; unmerge works after a swap
    p.evaluate("vw.open('Merged One')"); p.wait_for_timeout(400)
    assert note(p) == 'Version 1 · View version 2', note(p)
    labels = menu(p)
    assert labels == ['Make version 2 the default', 'Delete version 2', 'Delete version 1', 'Unmerge into two recipes'], labels
    pick(p, 'Make version 2 the default')
    assert note(p) == 'Version 2 · View version 1', note(p)
    labels = menu(p)
    assert 'Unmerge into two recipes' in labels, labels
    pick(p, 'Unmerge into two recipes')
    assert p.evaluate("vw.ing('Merged One')") == '1 cup rice' and p.evaluate("vw.has('Other Rice')") and p.evaluate("vw.ing('Other Rice')") == '2 cups rice', 'Version 1 keeps the name'
    p.evaluate('vw.close()'); p.wait_for_timeout(300)
    # v526 regression: the ... menu over a recipe opened from search must not leave Back handling stuck
    p.evaluate("vw.add('From Search',{kind:'original'})")
    p.evaluate('vw.groups()'); p.wait_for_timeout(400)
    p.evaluate('vw.search()'); p.wait_for_timeout(300); p.keyboard.type('From Search'); p.wait_for_timeout(300)
    p.locator('button[data-meal-id]').first.click(); p.wait_for_timeout(800)
    menu(p); pick(p, 'Make version 1 the default')
    p.wait_for_timeout(400)
    assert p.evaluate('vw.closing()') is False, 'Back handling stuck after version menu'
    p.go_back(); p.wait_for_timeout(800)
    assert p.get_by_role('dialog', name='Search meals').count() == 1
    p.locator('button[data-meal-id]').first.click(); p.wait_for_timeout(800)
    assert p.evaluate('vw.viewer()'), 'search result opens the recipe'
    assert not errors, errors
    c.close(); print('PASS', name, 'v530 recipe versions', flush=True)


if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
        for n in ['index.html', 'meal-rotation-test.html']: run(b, n)
        b.close()
