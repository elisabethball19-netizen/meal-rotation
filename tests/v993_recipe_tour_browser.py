"""O36: the recipe page's tutorial ("Cooking from a recipe") and its three closable tips. Both app files: started from the tip and from Help; every lit button,
Skip this step, Back, phone Back and X; the open recipe, its ticked steps, a running timer, the view settings and everything kept on the phone stay as they were;
recipes with no timer, no linked ingredients or no steps, a long recipe, large text, 320px and a turned phone; tips hide, come back and never number more than two.
Run: python3 tests/v993_recipe_tour_browser.py [index.html|meal-rotation-test.html]"""
import json, sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
sb.fixture.HOOK += "window.h993={x:src=>eval(src)};"
STEPS = ['Heat the curry paste in a large pot for 2 minutes, until it smells good.', 'Add the coconut milk and chicken thighs. Simmer for 25 minutes.', 'Rest off the heat for 5 minutes.']
FOOD = ['2 tbsp red curry paste', '4 lb boneless, skinless chicken thighs, cut into bite-sized pieces', '4 cans full-fat coconut milk', '1 cup rice', '1 lime']
NEAR = ['Check things off as you cook'] * 2 + ['Timers are built in', 'More tools are up here', 'See both at once']
FAR = ['Check things off as you cook'] * 2 + ['Timers are built in'] * 2 + ['More tools are up here', 'See both at once']
LOOK = """()=>{const b=e=>e.getBoundingClientRect(),card=b(document.querySelector('.meal-tour-card')),ring=document.querySelector('.meal-tour-tap'),line=document.querySelector('.meal-tour-try'),holes=[...document.querySelectorAll('.meal-tour-dim rect[stroke]')].map(b),bad=[];
  if(!holes.length)bad.push('nothing lit');for(const h of holes)if(h.bottom>card.top+1||h.top<-1||h.left<0||h.right>innerWidth)bad.push('lit part '+JSON.stringify(h));
  if(card.bottom>innerHeight||card.top<0)bad.push('card off screen');if(!!ring!==!!line)bad.push('ring without its line');
  if(ring){const r=b(ring);if(r.bottom>card.top||r.top<-1||r.right>innerWidth||r.width<36||r.height<36)bad.push('ring '+JSON.stringify(r));if(document.elementFromPoint(r.left+r.width/2,r.top+r.height/2)!==ring)bad.push('ring covered by '+(document.elementFromPoint(r.left+r.width/2,r.top+r.height/2)?.outerHTML||'').slice(0,200)+JSON.stringify(r))}
  const page=document.querySelector('.meal-tour-recipe');if(!page||b(page).top||b(page).height!==innerHeight)bad.push('no recipe page');if(document.querySelectorAll('.meal-tour-picture').length!==1)bad.push('pictures');
  if([...document.querySelectorAll('.meal-tour-card b')].some(e=>!e.querySelector('svg')))bad.push('an icon is missing');return bad.join('; ')}"""


def run(browser, name):
    st = 'testStorage' if 'test' in name else 'localStorage'
    c, p, errors, _ = sb.open_page(browser, name); p.set_viewport_size({'width': 411, 'height': 796}); p.set_default_timeout(5000)
    p.on('pageerror', lambda e: errors.append(str(e))); p.on('console', lambda m: errors.append(m.text) if 'Tutorial picture skipped' in m.text else None)
    ev = lambda code: p.evaluate('h993.x(%s)' % json.dumps(code)); wait = lambda ms=250: p.wait_for_timeout(ms)
    p.add_style_tag(content='#aiToast{display:none!important}')  # 'ingredients were added' comes from the recipes made here
    title, count = p.locator('#mealTourTitle'), p.locator('.meal-tour-top span'); tour = p.locator('.meal-tour')
    def still(): p.wait_for_function("!document.querySelector('.meal-tour-waiting')"); wait(80)
    def recipe(**f): ev("Object.assign(meals.find(m=>m.name.startsWith('Chili')),{ingredients:%s,instructions:%s,ingredientStepLinks:undefined},%s);persist();render()" % (json.dumps(FOOD), json.dumps(STEPS), json.dumps(f)))
    def open_recipe(): p.locator('.mealname', has_text='Chili').first.click(); wait(450)
    def close_recipe(): ev('closeRecipeViewer()'); wait(300)
    def begin(): p.locator('#recipeViewer .recipe-tip-tour').click(); wait(350); still(); assert tour.count() == 1
    kept = lambda: json.loads(ev("JSON.stringify(Object.fromEntries(Object.keys(captureBackupStorage()).filter(k=>!/LastView|CurrentView/.test(k)).sort().map(k=>[k,%s.getItem(k)])))" % st))
    state = lambda: ev("JSON.stringify([recipeViewer&&[recipeViewer.mealId,recipeViewer.context,recipeViewer.previewProgress,recipeViewer.cover.className,recipeViewer.cover.scrollTop,recipeViewer.content.innerHTML],recipeViewPrefs,cookingTimers.map(t=>[t.id,t.status]),appViewSnapshot(),scrollY,document.body.style.overflow,[...document.body.children].filter(e=>e.id!=='aiToast').map(e=>e.inert),history.length])")
    def same(was, label):
        now = state()
        if now != was:
            i = next(i for i, (x, y) in enumerate(zip(now, was)) if x != y); raise AssertionError((label, now[max(0, i - 150):i + 150], was[max(0, i - 150):i + 150]))
    def walk(way, want, label):
        seen = []
        for i in range(12):
            seen.append(title.inner_text()); assert count.inner_text() == '%d of %d' % (i + 1, len(want)), (label, count.inner_text(), seen)
            bad = p.evaluate(LOOK); assert not bad, (label, i + 1, bad)
            nxt, ring = p.locator('.onboarding-next'), p.locator('.meal-tour-tap'); done = nxt.inner_text() == 'Done'
            if done: break
            if way == 'tap' and ring.count(): ring.click()
            else: nxt.click()
            wait(60); still()
        assert seen == want, (label, seen)

    # from the tip on the recipe page, with ticked steps and a timer of its own running
    recipe(); open_recipe()
    tips = lambda: [t for t in p.locator('#recipeViewer [data-recipe-tip]').all() if t.is_visible()]
    assert [t.inner_text().split('.')[0][:14] for t in tips()] == ['Tap  for split', 'Tap a step whe'], [t.inner_text() for t in tips()]
    p.locator('#recipeViewer .cooking-item', has_text='Rest off').click(); wait(); p.locator('.recipe-step-timer').nth(1).click(); wait(300)
    before, was = kept(), state()
    begin(); walk('tap', NEAR, 'tap')
    assert p.locator('.meal-tour-recipe .recipe-timer-strip').count() == 0
    p.locator('.onboarding-next').click(); wait(300); assert tour.count() == 0
    assert state() == was, (state(), was); assert kept() == before
    begin(); walk('skip', NEAR, 'skip')
    for i in range(4, 0, -1): p.locator('.onboarding-back').click(); wait(60); still(); assert count.inner_text() == '%d of 5' % i
    p.locator('.meal-tour-tap').click(); wait(60); still()
    assert p.locator('.meal-tour-recipe .cooking-complete').count() == 2, 'the step and its curry paste, not the real ticks'
    p.evaluate('window.history.back()'); wait(400); still(); assert count.inner_text() == '1 of 5'
    p.evaluate('window.history.back()'); wait(400); assert tour.count() == 0 and p.locator('#recipeViewer').count() == 1, 'phone Back on the first screen goes back to the recipe'
    assert kept() == before and ev('cookingTimers.length') == 1
    begin(); p.get_by_role('button', name='End tutorial').click(); wait(); assert tour.count() == 0 and p.locator('#recipeViewer').count() == 1 and kept() == before
    # a turned phone draws the pictures again
    begin(); p.locator('.meal-tour-tap').click(); wait(60); still(); p.set_viewport_size({'width': 360, 'height': 796}); wait(500); assert not p.evaluate(LOOK), p.evaluate(LOOK); p.keyboard.press('Escape'); p.keyboard.press('Escape'); wait()
    p.set_viewport_size({'width': 411, 'height': 796}); ev("cookingTimers.slice().forEach(t=>cancelCookingTimer(t.id))")
    p.evaluate('window.history.back()'); wait(500); assert p.locator('#recipeViewer').count() == 0, 'phone Back still closes the recipe'

    # from Help: the page shows first, then the tip; ends where it was opened
    before, was = kept(), state()
    p.locator('#help').click(); wait(); rows = p.locator('.help-tours .help-tour-row').all_inner_texts(); assert rows[0] == 'A quick look around' and 'Cooking from a recipe' in rows, rows
    p.locator('.help-tour-row', has_text='Cooking from').click(); wait(500); assert p.locator('.meal-tour-recipe').count() == 1 and p.locator('.meal-tour-waiting').count() == 1, 'the page for a second first'
    still(); n = int(count.inner_text().split()[-1]); assert n >= 4; walk('tap', [NEAR, FAR][n == 6], 'help'); p.locator('.onboarding-next').click(); wait(500)
    assert tour.count() == 0 and p.locator('#recipeViewer').count() == 0 and kept() == before, 'help'
    now, then = json.loads(state()), json.loads(was); assert now[:-1] == then[:-1], (now, then)

    # other recipes and sizes (their new ingredients join the master list a moment later, whatever is open)
    long = FOOD + ['%d cups of ingredient number %d with a very long name indeed' % (i, i) for i in range(1, 22)]
    for label, f, size, text, want in [
        ('long', {'ingredients': long}, (411, 796), 1, FAR), ('large text', {}, (360, 740), 1.3, FAR), ('small phone', {}, (320, 568), 1, FAR), ('small, long', {'ingredients': long}, (320, 568), 1, FAR),
        ('no timer', {'instructions': ['Mash the lime and rice together.', 'Serve.']}, (411, 796), 1, NEAR[:2] + NEAR[3:]), ('nothing linked', {'instructions': ['Turn on the stove for 2 minutes.']}, (411, 796), 1, NEAR),
        ('no steps', {'instructions': []}, (411, 796), 1, ['More tools are up here'] * 2 + ['See both at once'])]:
        p.set_viewport_size({'width': size[0], 'height': size[1]}); ev("document.body.style.setProperty('--meal-text-factor',%s)" % text)
        recipe(**f); open_recipe(); before, was = kept(), state(); begin()
        if label != 'no steps':
            p.locator('.onboarding-next').click(); wait(60); still(); says = 'What that step used' in p.locator('.meal-tour-card').inner_text(); assert says == (label != 'nothing linked'), label; p.locator('.onboarding-back').click(); wait(60); still()
        walk('tap', want, label); p.locator('.onboarding-next').click(); wait(200); same(was, label); now = kept(); [x.pop('mealRotationIngredientMasterV1', None) for x in (now, before)]; assert now == before, (label, [(k, (now.get(k) or '')[:300], (before.get(k) or '')[:300]) for k in {**now, **before} if now.get(k) != before.get(k)]); close_recipe()
    p.set_viewport_size({'width': 411, 'height': 796}); ev("document.body.style.removeProperty('--meal-text-factor')")
    # ingredients don't turn gray by themselves: the words don't say so. Opened in split view, it starts in the full view and split view stays on
    recipe(); ev("recipeViewPrefs.autoCompleteIngredients=false;recipeViewPrefs.mode='split'"); open_recipe(); was = state(); begin(); p.locator('.meal-tour-tap').click(); wait(60); still()
    assert 'What that step used' not in p.locator('.meal-tour-card').inner_text() and p.locator('.meal-tour-recipe.recipe-split').count() == 0
    p.get_by_role('button', name='End tutorial').click(); wait(); assert state() == was; close_recipe(); ev("recipeViewPrefs.autoCompleteIngredients=true;recipeViewPrefs.mode='full'")

    # tips: closed one by one, brought back together, split view has its own
    top, steps, split = [p.locator('#recipeViewer [data-recipe-tip=%s]' % k) for k in ('recipe-top-tip', 'recipe-steps-tip', 'recipe-split-tip')]
    # S387: Show tips is in the recipe's three dots, there only while a tip is closed
    def restore(tap=False):
        p.locator('#recipeViewer .recipe-more:visible,#recipeViewer .recipe-collapsed-more:visible').first.click(); wait(400); row = p.locator('.recipe-show-tips'); there = row.count() == 1
        row.click() if tap else p.go_back(); wait(600); return there
    open_recipe(); assert top.is_visible() and steps.is_visible() and split.count() == 0
    top.locator('.tip-x').click(); wait(); assert not top.is_visible() and steps.is_visible() and p.locator('.recipe-top-tip').bounding_box() is None
    close_recipe(); open_recipe(); assert not top.is_visible() and steps.is_visible()
    p.get_by_role('button', name='Show recipe tools').click(); wait(); restore(True); assert top.is_visible() and steps.is_visible() and not restore()
    p.get_by_role('button', name='Show recipe tools').click(); wait(); assert not top.is_visible() and not restore(), 'the tools are open: that tip is not needed'
    p.locator('.recipe-view-mode').click(); wait(400); assert split.is_visible() and steps.count() == 0 and len(tips()) == 1
    split.locator('.tip-x').click(); wait(); assert not split.is_visible() and restore()
    p.locator('.recipe-view-mode').click(); wait(400); assert steps.is_visible() and not restore(); close_recipe()
    recipe(instructions=['Serve.']); open_recipe(); assert 'timer' not in steps.inner_text() and steps.locator('svg').count() == 1; close_recipe()

    # no recipe with steps at all
    ev("meals.forEach(m=>{m.instructions=[]});persist();render()"); p.locator('#help').click(); wait(); p.locator('.help-tour-row', has_text='Cooking from').click(); wait(400); still()
    assert title.inner_text() == 'Add a recipe first', title.inner_text(); p.locator('.onboarding-next').click(); wait(); assert tour.count() == 0
    assert not errors, errors
    c.close(); print('PASS', name, 'recipe page tutorial and tips', flush=True)


if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path='/opt/pw-browsers/chromium' if Path('/opt/pw-browsers/chromium').is_file() else None)
        for n in sys.argv[1:] or ['index.html', 'meal-rotation-test.html']: run(b, n)
        b.close()
