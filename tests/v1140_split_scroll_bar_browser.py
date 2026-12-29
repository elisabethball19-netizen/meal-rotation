"""v1140 (S394): split view's scroll bar has its own room in the side margin: words, tints and timer icons end 8px or more
before the pane's edge, line up with the heading's pencil line as before, and nothing scrolls sideways. Same in Edit recipe's Link steps.
Shots in /tmp/s394. Run: python3 tests/v1140_split_scroll_bar_browser.py"""
import sys; from pathlib import Path; sys.path.insert(0,str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
import v990_split_step_label_browser as v990
sb.fixture.HOOK+=r'''window.s394={edit:(i,s)=>{const m=meals.find(m=>!m.spiceMix&&!m.leftoversCard&&!m.temporaryMeal);m.ingredients=i;m.instructions=s.join('\n');m.ingredientStepLinks=[];openEditor(m.id)}};'''
OUT=Path('/tmp/s394');OUT.mkdir(exist_ok=True)
STEPS=['Pat the chops dry. Let them sit at room temperature for 30 minutes.','Light a full chimney of charcoal. When the coals are ashed over, bank them to one side of the Weber for a two-zone fire (about 450°F over the coals). Leave the vents open.','Grill the scallions over direct heat for 2 to 3 minutes, turning, until charred in spots.','Averyveryverylongwordwithoutanyspacesatallthathastobreaksomewhere and rest.']*3
GEO='''root=>[...document.querySelectorAll(root+' .recipe-pane')].map(p=>{const b=p.getBoundingClientRect(),d=document.querySelector(root+' .recipe-divider').getBoundingClientRect();let right=0;
 const w=document.createTreeWalker(p,NodeFilter.SHOW_TEXT);while(w.nextNode()){if(!w.currentNode.data.trim())continue;const r=document.createRange();r.selectNodeContents(w.currentNode);for(const x of r.getClientRects())right=Math.max(right,x.right)}
 for(const e of p.querySelectorAll('button,li,.cooking-item,h2'))right=Math.max(right,e.getBoundingClientRect().right);
 return {gap:b.right-right,screen:innerWidth-b.right,right,divider:[d.left,d.right],over:p.scrollWidth-p.clientWidth,scrolls:p.scrollHeight>p.clientHeight}})'''
def check(p,root,wide=False):
    g=p.evaluate(GEO,root);print(root,p.viewport_size,g)
    for i,x in enumerate(g):
        assert x['gap']>=8 and x['screen']>=0 and x['over']<=0,x
        if not wide: assert abs(x['right']-x['divider'][1])<=5,x   # content keeps its old width (a wrapped line's trailing space hangs a little)
    assert g[1]['scrolls'],g
    if wide: assert g[0]['right']<g[0]['divider'][0],g
def run(b,name):
    c,p,errors,_=sb.open_page(b,name);tag=name.split('.')[0]
    for w,h in ((360,780),(320,640),(412,900),(780,360)):
        p.set_viewport_size({'width':w,'height':h});p.evaluate('([i,s])=>v990.open(i,s)',[[f'{x} no {n}' for n in (1,2) for x in v990.ING],[f'{n} {x}' for n,x in enumerate(STEPS)]]);p.wait_for_selector('.recipe-sync-label');p.wait_for_timeout(300)
        check(p,'#recipeViewer',w>h);p.screenshot(path=str(OUT/f'{tag}-{w}.png'));p.keyboard.press('Escape');p.wait_for_timeout(200)
    p.set_viewport_size({'width':360,'height':780})
    p.evaluate('([i,s])=>s394.edit(i,s)',[[f'{x} no {n}' for n in (1,2) for x in v990.ING],[f'{n} {x}' for n,x in enumerate(STEPS)]]);p.wait_for_timeout(900)
    p.locator('.editor-linked-steps').first.evaluate('b=>b.click()');p.wait_for_selector('#editorStepLinker .recipe-pane');p.wait_for_timeout(300)
    check(p,'#editorStepLinker');p.screenshot(path=str(OUT/f'{tag}-linker.png'))
    assert not errors,errors;print('PASS',name);c.close()
if __name__=='__main__':
    with sync_playwright() as pw:
        b=pw.chromium.launch(args=['--no-sandbox'])
        for n in ('index.html','meal-rotation-test.html'): run(b,n)
        b.close()
