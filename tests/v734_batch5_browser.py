"""v734: S47 AI/imported recipe opens in the editor without focusing a field; S37 Give feedback entry in the Ask AI recipe menu opens How was it?."""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402
sb.fixture.HOOK += '''window.h734={imp:()=>{const cat=(typeof weekdayCategories!=='undefined'&&weekdayCategories[0])||meals.find(m=>m.cat)?.cat||'';addRecipeToGroup(cat,{name:'Test AI Soup',ingredients:[],aiRecipe:true});return document.activeElement?.tagName+':'+(document.activeElement?.id||'')},menu:()=>openAiRecipeMenu(meals.find(m=>m.name&&!m.leftoversCard))};'''


def run(b, name):
    tag = name.split('.')[0]
    c, p, errors, prefix = sb.open_page(b, name)
    p.wait_for_timeout(400)
    active = p.evaluate('h734.imp()'); p.wait_for_timeout(600)
    act = p.evaluate("document.activeElement?document.activeElement.tagName+':'+(document.activeElement.id||''):''")
    print(tag, 'S47 active element', active, act)
    assert not act.startswith(('INPUT', 'TEXTAREA')), ('no field focused (no keyboard)', act)
    p.evaluate('h734.menu()'); p.wait_for_timeout(500)
    fb = p.locator('.ai-recipe-menu .ai-choice', has_text='Give feedback')
    assert fb.count() == 1, 'Give feedback entry'
    fb.click(); p.wait_for_timeout(600)
    assert p.locator('.how-was-it-dialog').count() == 1, 'How was it? dialog opens'
    real = [e for e in errors if 'Failed to load resource' not in e]; assert not real, real
    c.close(); print('PASS', name, flush=True)


with sync_playwright() as pw:
    b = pw.chromium.launch()
    for n in ['index.html', 'meal-rotation-test.html']:
        run(b, n)
    b.close()
