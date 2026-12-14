"""v737: Good-but with AI does not mark Needs Adjusting; Remove Needs Adjusting text is closable; paused meal shows Resume on its week card."""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402
sb.fixture.HOOK += '''window.h737={render:()=>renderList(),open:i=>{const m=meals.filter(x=>x.name&&!x.leftoversCard)[i||0];window.h737m=m;openHowWasItDialog(m)},flag:()=>{const m=meals.find(x=>x.id===h737m.id);return [!!m.needsTweaking,m.needsTweakingNote||'']},confirm:()=>{appDialog('Remove Needs Adjusting?',null,'tracking-remove',[],'This removes only the Needs Adjusting status and its note.')},pauseCard:()=>{const el=document.querySelector('.plan-meal-card[data-meal-id]');const id=el.dataset.mealId;applyRecipeBulk([id],{status:'up-next',upNextStar:true});return id}};'''


def run(b, name):
    tag = name.split('.')[0]
    c, p, errors, prefix = sb.open_page(b, name)
    p.wait_for_timeout(400)
    panel = '.how-was-it-dialog'
    id = p.evaluate('h737.pauseCard()'); p.wait_for_timeout(700)
    p.evaluate("document.querySelector('.plan-meal-card[data-meal-id=\"%s\"] .plan-card-toggle, .plan-meal-card[data-meal-id=\"%s\"] button[aria-expanded]')?.click()" % (id, id)); p.wait_for_timeout(500)
    labels = p.evaluate("[...document.querySelectorAll('.plan-meal-card[data-meal-id=\"%s\"] .shared-meal-action-grid button')].map(b=>b.getAttribute('aria-label')||b.textContent.trim())" % id); print(tag, labels)
    assert 'Resume meal' in labels and 'Pause meal' not in labels, labels
    p.evaluate('h737.open(1)'); p.wait_for_timeout(300); p.evaluate("window.openAiCardFromRecipe=()=>{}")
    p.locator(panel + ' input[value=adjust]').check(); p.locator(panel + ' textarea').fill('less sauce')
    p.locator(panel + ' .how-was-it-ai').click(); p.wait_for_timeout(400)
    fl = p.evaluate('h737.flag()'); print(tag, 'AI path flag', fl); assert fl == [False, ''], fl
    p.evaluate('h737.open(2)'); p.wait_for_timeout(300)
    p.locator(panel + ' input[value=adjust]').check(); p.locator(panel + ' textarea').fill('too salty')
    p.locator(panel + ' [aria-label="Save answer"]').click(); p.wait_for_timeout(400)
    fl = p.evaluate('h737.flag()'); assert fl == [True, 'too salty'], fl
    p.evaluate('h737.confirm()'); p.wait_for_timeout(300)
    assert p.locator('[role=dialog] .tip-x').count() == 1, 'closable explanation'
    p.locator('[role=dialog] .tip-x').click(); p.wait_for_timeout(200)
    assert 'This removes only' not in p.evaluate("document.querySelector('[role=dialog]').innerText"), 'closed'
    p.evaluate("document.querySelectorAll('[role=dialog]').forEach(e=>e.remove())")
    real = [e for e in errors if 'Failed to load resource' not in e]; assert not real, real
    c.close(); print('PASS', name, flush=True)


with sync_playwright() as pw:
    b = pw.chromium.launch()
    for n in ['index.html', 'meal-rotation-test.html']:
        run(b, n)
    b.close()
