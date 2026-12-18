"""v700 (S2): 'Ask a question' on the recipe's Ask AI sheet and the Ask AI page."""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402
sb.fixture.HOOK += '''window.h100={menu:()=>{try{(typeof testStorage!=='undefined'?testStorage:localStorage).setItem(AI_FEATURES_KEY,'on')}catch(e){}const m=meals.find(x=>(x.ingredients||[]).length>1);openAiRecipeMenu(m);return m.name},pending:()=>JSON.stringify(aiPending()),req:()=>{const m=meals.find(x=>(x.ingredients||[]).length>1);return buildAiJobRequest('ask',{recipe:m,question:'Would this be okay served with rice?'})}};'''


def run(b, name):
    c, p, errors, prefix = sb.open_page(b, name)
    p.set_viewport_size({'width': 360, 'height': 740}); p.add_style_tag(content='#aiToast{pointer-events:none!important}'); p.wait_for_timeout(400)
    rname = p.evaluate('h100.menu()'); p.wait_for_timeout(400)
    labels = p.locator('.ai-recipe-menu .ai-choice-title').all_inner_texts()
    assert labels == ['Change this recipe', 'Scale this recipe', 'Would I like it?', 'Ask a question', 'I’m out of an ingredient', 'Give feedback'], labels
    assert 'Anything about this recipe' in p.locator('.ai-recipe-menu').inner_text()
    p.locator('.ai-recipe-menu .ai-choice', has_text='Ask a question').click(); p.wait_for_timeout(700)
    box = p.locator('textarea[aria-label="Your question about the recipe"]')
    assert box.count() == 1 and box.is_visible(), 'question box opens in the sheet (v738: over the recipe)'
    p.screenshot(path='/tmp/v700-card-' + name.split('.')[0] + '.png')
    p.locator('.ask-ai-dialog').get_by_role('button', name='Copy request').evaluate('e=>e.click()'); p.wait_for_timeout(300)
    assert any('Type your question first' in t for t in p.locator('.recipe-bulk-error').all_inner_texts()), p.locator('.recipe-bulk-error').all_inner_texts()+[p.evaluate('document.querySelector(".ask-ai-dialog").innerText')]
    box.fill('Would this be okay served with rice?')
    p.locator('.ask-ai-dialog').get_by_role('button', name='Copy request').evaluate('e=>e.click()'); p.wait_for_timeout(500)
    text = p.evaluate('h100.req()')
    assert 'Would this be okay served with rice?' in text and rname in text and 'Do NOT write out a full recipe' in text and 'ask' not in text[:0], text[:300]
    assert '"job":"ask"' in p.evaluate('h100.pending()')
    p.wait_for_timeout(300)
    assert p.locator('.ai-like-paste').count() == 1 and p.locator('.ai-like-back').count() == 1, 'same follow-up choices as Would I like it?'
    p.screenshot(path='/tmp/v700-waiting-' + name.split('.')[0] + '.png')
    assert not errors, errors
    c.close(); print('PASS', name)


with sync_playwright() as pw:
    br = pw.chromium.launch()
    for n in ('index.html', 'meal-rotation-test.html'):
        run(br, n)
    br.close()
