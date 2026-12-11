"""v701 (S6): AI Replace keeps the original's notes and source link when the AI version has none; closable tip under Notes."""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402
sb.fixture.HOOK += '''window.h101={merge:(notes,url)=>{const m=meals.find(x=>(x.ingredients||[]).length>1);m.notes='ORIGINAL NOTES';m.url='https://example.com/orig';m.sourceUrl='https://example.com/orig';const s={id:'ai-'+Math.random(),name:'AI copy',ingredients:['1 cup rice','2 eggs'],instructions:'1. Cook.',aiReplacesRecipeId:m.id,aiReplaceMode:'replace'};if(notes)s.notes=notes;if(url){s.url=url;s.sourceUrl=url}meals.push(s);mergeAiReplacement(s);return JSON.stringify({notes:m.notes,flag:m.notesFromOriginal,url:m.url,src:m.sourceUrl,ing:m.ingredients})},hid:()=>Object.keys(readHiddenTips()).filter(k=>k.startsWith('notes-for-original-recipe')).join(),open:()=>{const m=meals.find(x=>(x.ingredients||[]).length>1);openSavedMealRecipe(m)}};'''


def run(b, name):
    c, p, errors, prefix = sb.open_page(b, name)
    p.set_viewport_size({'width': 360, 'height': 740}); p.wait_for_timeout(400)
    import json
    r = json.loads(p.evaluate('h101.merge("","")'))
    assert r['notes'] == 'ORIGINAL NOTES' and r['flag'] is True and r['url'] == 'https://example.com/orig' and r['src'] == 'https://example.com/orig', r
    assert r['ing'] == ['1 cup rice', '2 eggs'], 'the new content still replaces the recipe'
    p.evaluate('h101.open()'); p.wait_for_timeout(900)
    tip = p.locator('.notes-original-tip')
    assert tip.count() == 1 and tip.is_visible() and 'These notes were for the original recipe.' in tip.inner_text()
    order = p.evaluate("(()=>{const h=[...document.querySelectorAll('.recipe-viewer-content h2, h2')].find(x=>x.textContent==='Notes');const t=document.querySelector('.notes-original-tip-host'),n=document.querySelector('.recipe-viewer-notes');return [!!h,h&&t&&!!(h.compareDocumentPosition(t)&4),t&&n&&!!(t.compareDocumentPosition(n)&4)]})()")
    assert order == [True, True, True], order
    p.locator('.notes-original-tip .tip-x').evaluate('e=>e.click()'); p.wait_for_timeout(400)
    assert not p.locator('.notes-original-tip').is_visible(), 'X hides the tip'
    p.screenshot(path='/tmp/v701-hidden-' + name.split('.')[0] + '.png')
    # v702: hidden for this recipe only, and back after the next Replace
    other = p.evaluate('h101.hid()')
    assert ':' in other and other != 'notes-for-original-recipe', other
    r3 = json.loads(p.evaluate('h101.merge("","")')); p.evaluate('h101.open()'); p.wait_for_timeout(800)
    assert p.locator('.notes-original-tip').is_visible(), 'tip returns after the next Replace'
    r2 = json.loads(p.evaluate('h101.merge("NEW NOTES","https://example.com/new")'))
    assert r2['notes'] == 'NEW NOTES' and not r2.get('flag') and r2['url'] == 'https://example.com/new', r2
    c.close(); print('PASS', name, flush=True)


with sync_playwright() as pw:
    b = pw.chromium.launch()
    for n in ['index.html', 'meal-rotation-test.html']:
        run(b, n)
    b.close()
