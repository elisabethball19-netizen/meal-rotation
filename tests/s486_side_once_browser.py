"""S486: Add a side on a week card asks 'Just this week' or 'Every time' (starts on Every time). Just this week = that one meal,
the recipe's own sides stay as they were. Typed sides, recipe sides, mixes; Next week; Change side turns one into the other;
Cancel, Back, Undo, reload, Start next week, Meal Groups (no choice there).
Run: python3 tests/s486_side_once_browser.py (360px shots in /tmp/s486)"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb
from start_week_window_helper import register, enter_due_window
OUT = Path('/tmp/s486'); OUT.mkdir(exist_ok=True); register(sb.fixture)
sb.fixture.HOOK += r'''window.on={
 main:week=>on.src(week).entries.find(x=>!x.linkedTo&&!x.emptyWeek&&!x.meal.temporaryMeal&&String(x.meal.id)===on.id),
 src:week=>week?previewMealPlanAdvance(null,null,activePlanId):{plan:mealPlans.find(p=>p.id===activePlanId),entries:recipePlanEntries(activePlanId)},
 setup:()=>{for(const m of meals)if(m.cat==='Rice'&&m.id!==2){m.rotation=false;m.recipeStatus='up-next'}on.id='2';meals.find(m=>m.id===2).name='Slow cooker chicken and wild rice soup with mushrooms';
  for(const [id,name]of [[20,'Roasted broccoli with lemon'],[21,'Brussels sprouts hash']])if(!meals.some(m=>m.id===id))meals.push({id,name,cat:'Vegetables',rotation:true,recipeStatus:'rotation',ingredients:['1 lb '+name],groceryDefaultAll:true,url:''});
  saveActiveMealPlan();persist();localStorage.setItem(ACTION_LABELS_KEY,'on');applyActionLabels();on.show()},
 show:()=>{showTop=true;allMealsActive=false;groceryTabActive=false;aiTabActive=false;renderList({readOnly:true})},
 groups:()=>{showTop=false;renderList({readOnly:true})},
 week:n=>{rotationWeekOffset=n;on.show()},
 rules:()=>servingRules(meals.find(m=>m.id===2)).map(r=>r.name||r.recipeId||r.type),
 sides:week=>{const s=on.src(week),e=on.main(week);return e?servingSides(s.plan,e,s.entries).map(x=>x.name||meals.find(m=>String(m.id)===String(x.mealId)).name):null},
 none:()=>[{autosave:true,groupRow:true,parent:{id:2}},{recipeEditor:true,target:{week:0},parent:{id:2}},{autosave:true,target:{week:0},parent:{id:'once-1'}}].every(x=>!sideWhen(x).when),
 groc:(t,per)=>getGroceryContributions(true,per).filter(s=>s.original===t&&s.occurrence.includes('linked:2')).length
};'''
BROC, TITLE = 'Roasted broccoli with lemon', 'Add selected side'
def run(b, name):
    tag = name.split('.')[0]; c, p, errors, _ = sb.open_page(b, name); p.set_viewport_size({'width': 360, 'height': 780})
    ev = p.evaluate; ev('on.setup()'); p.wait_for_timeout(500); p.add_style_tag(content='#aiToast{display:none!important}')
    def card():
        k = sb.card(p, 2).first
        if not k.locator('.serving-sides-box').first.is_visible(): k.locator('.meal-actions-toggle').first.click(); p.wait_for_timeout(500)
        return k
    def row(t):
        card(); r = sb.card(p, 2).first.locator('.inline-side-row', has_text=t); tg = r.locator('.side-arrow-toggle')
        if tg.get_attribute('aria-expanded') != 'true': tg.click(); p.wait_for_timeout(500)
        return sb.card(p, 2).first.locator('.inline-side-row', has_text=t)
    def add(): card().get_by_role('button', name='Add side', exact=True).click(); p.wait_for_timeout(300); return p.locator('.serving-add-dialog').last
    def rec(d, t): d.get_by_label('Search recipes or type a side').fill(t); p.wait_for_timeout(200); d.locator('.serving-tick-row', has_text=t).first.locator('input').check()
    def save(d, n=TITLE): d.get_by_role('button', name=n).click(); p.wait_for_timeout(500)
    sides, rules = (lambda w=0: ev('w=>on.sides(w)', w)), (lambda: ev('on.rules()'))
    r0, s0, n0 = rules(), sides(), sides(1); assert n0 is not None, 'the meal is on next week too'
    # starts on Every time; Cancel and Back add nothing
    d = add(); assert d.get_by_role('radio').count() == 2 and d.get_by_label('Every time').is_checked()
    p.screenshot(path=OUT / (tag + '-add.png'))
    box = d.locator('.serving-add-when'); tops = box.locator('label').evaluate_all('l=>l.map(x=>x.getBoundingClientRect().top)'); assert tops[0] == tops[1], 'one line'
    d.get_by_label('Just this week').check(); d.get_by_role('button', name='Cancel').click(); p.wait_for_timeout(300)
    d = add(); assert d.get_by_label('Every time').is_checked(); p.go_back(); p.wait_for_timeout(500); assert not p.locator('.serving-add-dialog').count() and sides() == s0 and rules() == r0
    # a recipe side, just this week
    d = add(); rec(d, BROC); d.get_by_label('Just this week').check(); p.screenshot(path=OUT / (tag + '-once-picked.png')); assert d.locator('.serving-tick-row', has_text=BROC).locator('input').is_checked(); save(d)
    assert sides() == s0 + [BROC] and rules() == r0 and sides(1) == n0, (sides(), rules(), sides(1))
    assert ev("on.groc('1 lb Roasted broccoli with lemon','rotation')") >= 1 and ev("on.groc('1 lb Roasted broccoli with lemon','next')") == 0
    r = row(BROC); assert r.locator('.side-once-note').inner_text() == 'Just this week'; r.scroll_into_view_if_needed(); p.screenshot(path=OUT / (tag + '-row.png'))
    # Undo and Redo, reload
    p.locator('#undo').dispatch_event('click'); p.wait_for_timeout(400); assert sides() == s0; p.locator('#redo').dispatch_event('click'); p.wait_for_timeout(400); assert sides() == s0 + [BROC]
    p.reload(); p.wait_for_timeout(900); ev("on.id='2'"); ev('on.show()'); assert sides() == s0 + [BROC] and rules() == r0
    # a typed side every time beside it: the once side stays this week's
    d = add(); d.get_by_label('Search recipes or type a side').fill('Sliced cucumbers'); save(d)
    assert sides() == s0 + [BROC, 'Sliced cucumbers'] and rules() == r0 + ['Sliced cucumbers'] and sides(1) == n0 + ['Sliced cucumbers'], (sides(), rules(), sides(1))
    # a typed side just this week
    d = add(); d.get_by_label('Just this week').check(); d.get_by_label('Search recipes or type a side').fill('Leftover rolls'); save(d)
    assert 'Leftover rolls' in sides() and 'Leftover rolls' not in rules() + sides(1)
    # its line opens Change side, on Just this week; Every time there makes it a standing side
    row(BROC).locator('.side-once-note').click(); p.wait_for_timeout(400); d = p.locator('.serving-add-dialog').last; assert d.get_by_label('Just this week').is_checked()
    d.get_by_label('Every time').check(); save(d, 'Use this side'); assert '20' in rules() and sides().count(BROC) == 1 and BROC in sides(1) and 'Leftover rolls' in sides(); assert row(BROC).locator('.side-once-note').count() == 0
    # a standing side's Change side is as it was
    row(BROC).get_by_role('button', name='Change side').click(); p.wait_for_timeout(400); d = p.locator('.serving-add-dialog').last; assert d.get_by_role('radio').count() == 0; d.get_by_role('button', name='Cancel').click(); p.wait_for_timeout(300)
    # Change side keeps a this-week side this week's; X removes it from this week alone
    row('Leftover rolls').get_by_role('button', name='Change side').click(); p.wait_for_timeout(400); d = p.locator('.serving-add-dialog').last; d.get_by_label('Search recipes or type a side').fill('Garlic toast'); save(d, 'Use this side')
    assert 'Garlic toast' in sides() and 'Garlic toast' not in rules(); before = rules()
    row('Garlic toast').get_by_role('button', name='Remove side Garlic toast').click(); p.wait_for_timeout(500); assert 'Garlic toast' not in sides() and rules() == before
    # several ticked, just this week: one is picked, no rule is left behind
    d = add(); d.locator('.master-category-card[data-group="Vegetables"] .serving-tick-head input').check(); d.get_by_label('Just this week').check(); assert 'one of them is picked' in d.locator('[data-page-tip="side-mix-tip"]').inner_text(); p.screenshot(path=OUT / (tag + '-mix.png')); n = len(sides()); save(d); assert len(sides()) == n + 1 and rules() == before
    # next week's card: that week only, still there once the week starts, gone after it
    ev('on.week(1)'); p.wait_for_timeout(500); now = sides(); d = add(); assert d.get_by_label('Just next week').count() == 1; d.get_by_label('Just next week').check(); d.get_by_label('Search recipes or type a side').fill('Corn muffins'); save(d)
    assert 'Corn muffins' in sides(1) and sides() == now and rules() == before; assert row('Corn muffins').locator('.side-once-note').inner_text() == 'Just next week'
    ev('on.week(0)')
    def start():
        enter_due_window(p); ev('on.show()'); p.locator('.rotation-week-controls button.start-week-text').click(); p.wait_for_timeout(500); p.get_by_role('dialog', name='Start next week', exact=True).locator('button.smallbtn', has_text='Start next week').click(); p.wait_for_timeout(900)
    start(); assert 'Corn muffins' in sides() and 'Corn muffins' not in sides(1), (sides(), sides(1)); assert row('Corn muffins').locator('.side-once-note').inner_text() == 'Just this week'
    start(); assert 'Corn muffins' not in sides() and 'Sliced cucumbers' in sides(), sides()
    # Meal Groups has no week: no choice
    ev('on.groups()'); assert ev('on.none()')
    assert not errors, errors; print(name, 'PASS'); c.close()
with sync_playwright() as pw:
    b = pw.chromium.launch()
    for name in ['index.html', 'meal-rotation-test.html']: run(b, name)
    b.close()
