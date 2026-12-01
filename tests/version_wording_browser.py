"""v525: recipe versions use Default / Other version wording everywhere; AI versions tagged "(AI changed)"; merged
recipes have no AI tag, even after switching. Run: python3 tests/version_wording_browser.py"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402
sb.fixture.HOOK += r'''window.vw={add:(name,alt)=>{const m={id:id++,name,cat:cats[0],rotation:true,ingredients:['1 cup rice'],instructions:[{type:'step',text:'Cook.'}],aiAltVersion:{flagsV1:true,savedAt:new Date().toISOString(),ingredients:['2 cups rice'],instructions:[{type:'step',text:'Boil.'}],...alt}};meals.push(m);persist();return m.id},
 open:name=>openSavedMealRecipe(meals.find(m=>m.name===name),null,null),close:()=>closeRecipeViewer(),
 groups:()=>{showTop=false;groceryTabActive=false;aiTabActive=false;allMealsActive=false;if(typeof setMasterCategoriesView==='function')setMasterCategoriesView(true);render()},closing:()=>groupHistoryClosing,viewer:()=>!!recipeViewer,search:()=>openMealSearch(),
 ing:name=>meals.find(m=>m.name===name).ingredients.join('|'),alt:name=>meals.find(m=>m.name===name).aiAltVersion};'''


def note(p):
    return p.locator('.recipe-version-note').text_content()


def run(browser, name):
    c, p, errors, prefix = sb.open_page(browser, name)
    p.evaluate("vw.add('AI Shown',{kind:'original'})"); p.evaluate("vw.add('AI Other',{kind:'converted'})"); p.evaluate("vw.add('Merged One',{kind:'original',merged:true,mergedName:'Other Rice'})")
    p.evaluate("vw.open('AI Shown')"); p.wait_for_timeout(500)
    assert note(p) == 'Default (AI changed) · Show other version', note(p)
    p.evaluate('vw.close()'); p.wait_for_timeout(300)
    p.evaluate("vw.open('AI Other')"); p.wait_for_timeout(500)
    assert note(p) == 'Default · Show other version (AI changed)', note(p)
    p.get_by_role('button', name='Show other version (AI changed)').click(); p.wait_for_timeout(300)
    d = p.locator('.ai-version-dialog')
    assert d.get_by_text('Other version', exact=True).count() >= 1
    labels = d.locator('.ai-choice-title').all_inner_texts()
    assert labels == ['Make the other version the default', 'Discard the default'], labels
    d.get_by_role('button', name='Make the other version the default').click(); p.wait_for_timeout(500)
    assert p.evaluate("vw.ing('AI Other')") == '2 cups rice'
    assert note(p) == 'Default (AI changed) · Show other version', note(p)
    assert 'The other version is now the default' in p.locator('.serving-undo-toast').text_content()
    p.evaluate('vw.close()'); p.wait_for_timeout(300)
    p.evaluate("vw.open('Merged One')"); p.wait_for_timeout(500)
    assert note(p) == 'Default · Show other version', note(p)
    p.get_by_role('button', name='Show other version').click(); p.wait_for_timeout(300)
    labels = p.locator('.ai-version-dialog .ai-choice-title').all_inner_texts()
    assert labels == ['Make the other version the default', 'Discard the default', 'Unmerge into two recipes'], labels
    p.get_by_role('button', name='Make the other version the default').click(); p.wait_for_timeout(500)
    assert note(p) == 'Default · Show other version', 'merged stays untagged after switching: ' + note(p)
    # v526: a version dialog opened over a recipe from search must not leave Back handling stuck
    p.evaluate('vw.close()'); p.wait_for_timeout(300)
    p.evaluate('vw.groups()'); p.wait_for_timeout(400)
    p.evaluate('vw.search()'); p.wait_for_timeout(300); p.keyboard.type('AI Shown'); p.wait_for_timeout(300)
    p.locator('button[data-meal-id]').first.click(); p.wait_for_timeout(800)
    p.get_by_role('button', name='Show other version').click(); p.wait_for_timeout(300)
    p.get_by_role('button', name='Make the other version the default').click(); p.wait_for_timeout(800)
    assert p.evaluate('vw.closing()') is False, 'Back handling stuck after version dialog'
    p.go_back(); p.wait_for_timeout(800)
    assert p.get_by_role('dialog', name='Search meals').count() == 1
    p.locator('button[data-meal-id]').first.click(); p.wait_for_timeout(800)
    assert p.evaluate('vw.viewer()'), 'search result opens the recipe'
    assert not errors, errors
    c.close(); print('PASS', name, 'v525 version wording', flush=True)


if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
        for n in ['index.html', 'meal-rotation-test.html']: run(b, n)
        b.close()
