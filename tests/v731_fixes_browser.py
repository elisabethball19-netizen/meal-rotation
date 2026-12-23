"""v731 (extends v730 checks): S48 sticky head no gap, heart 21px, press shade, S58 one-off pin, S59 pin icon, S60 chip off the X, S43 side scroll, S40 long-press name. v730: S48 version line under the bar, icon size/color, group names visible while dragging, selection color, S54 unscheduled weekly drag, S55 occasional label, S56 pin columns, S57 intro tip, S50/S51 prep wording."""
import sys, json
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402
sb.fixture.HOOK += '''window.h730={occ:()=>{const m=meals.find(x=>x.name&&!x.leftoversCard&&x.cat!=='Rice');applyManualWeekdayMeal('Saturday','',m,null,true,{quiet:true});return m.name},openDlg:()=>openRotateOptions(false),desc:(task,offset)=>{const d=new Date();d.setDate(d.getDate()+offset);return makeAheadTaskDescription({plan:{name:'Dinner'},scheduled:cookingLocalDate(d),entry:{cat:'Rice',day:'Tuesday'},task,preview:false},true)},close:()=>closeRecipeViewer(),alt:()=>{const m=meals.find(x=>(x.ingredients||[]).length>1);m.aiAltVersion={kind:'converted'};m.notes='A note';for(let i=0;i<30;i++)m.ingredients.push(i+' cups extra ingredient line '+i);return m.id},open:()=>{const m=meals.find(x=>(x.ingredients||[]).length>1);openSavedMealRecipe(m)},link:()=>{const ms=meals.filter(x=>(x.ingredients||[]).length>1),m=ms[0],o=meals.find(x=>x!==m);m.linkedMealIds=[o.id]},groups:off=>{weekdayCategories={};weekdayMealOverrides={};saveWeekdayCategories();saveWeekdayMealOverrides();const v=JSON.parse(localStorage.getItem(GROUP_ROTATION_KEY)||'{}');for(const c of off)v[groupIdentity(c,true)]=false;localStorage.setItem(GROUP_ROTATION_KEY,JSON.stringify(v));syncIngredientMaster();/* quiet: its note would cover the rows */openMasterCategories()},assign:(day,cat)=>{weekdayCategories={[day]:[cat]};saveWeekdayCategories();renderList()},sections:()=>[...document.querySelectorAll('#list .master-group-section')].map(s=>s.dataset.groupSection+':'+[...s.querySelectorAll(':scope>.master-group-section-body>.master-category-card')].map(c=>c.dataset.category).join('/')).join(' ; '),prep:(ing,mult)=>{const m={id:'t730',name:'T',ingredients:ing,marinate:'',instructions:''};return defrostItemsText(m,mult)},mk:()=>{const m=meals[0];return JSON.stringify([m.id])}};'''


def run(b, name):
    tag = name.split('.')[0]
    c, p, errors, prefix = sb.open_page(b, name)
    cdp = p.context.new_cdp_session(p)
    cdp.send('Emulation.setDeviceMetricsOverride', {'width': 360, 'height': 700, 'deviceScaleFactor': 3, 'mobile': True})
    cdp.send('Emulation.setTouchEmulationEnabled', {'enabled': True, 'maxTouchPoints': 5})
    def touch(kind, x=0, y=0): cdp.send('Input.dispatchTouchEvent', {'type': kind, 'touchPoints': [] if kind in ('touchEnd', 'touchCancel') else [{'x': x, 'y': y, 'id': 0}]})
    p.wait_for_timeout(400)
    # S48: a recipe with a Version line keeps the TITLE bar locked, tabs under it, version line under the tabs
    p.evaluate('h730.link()'); p.evaluate('h730.alt()'); p.evaluate('h730.open()'); p.wait_for_timeout(900)
    assert p.locator('.recipe-version-note').count() == 1, 'version note exists'
    js = """(()=>{const v=document.getElementById('recipeViewer'),q=s=>v.querySelector(s).getBoundingClientRect(),bar=q('.recipe-viewer-bar'),tabs=q('.recipe-tab-strip'),note=q('.recipe-version-note');return {scroll:v.scrollTop,barTop:bar.top,barBottom:bar.bottom,tabsTop:tabs.top,tabsBottom:tabs.bottom,noteTop:note.top}})()"""
    touch('touchStart', 180, 520)
    for k in range(1, 20): touch('touchMove', 180, 520 - 22 * k); p.wait_for_timeout(16)
    touch('touchEnd'); p.wait_for_timeout(700)
    st = p.evaluate(js); print(tag, 'S48', st)
    assert st['scroll'] > 100, st
    assert abs(st['barTop']) <= 1.5 and abs(st['tabsTop'] - st['barBottom']) <= 0.5, st
    assert p.evaluate("!!document.querySelector('#recipeViewer .recipe-sticky-head>.recipe-viewer-bar')&&!!document.querySelector('#recipeViewer .recipe-sticky-head>.recipe-tab-strip')"), 'sticky head wraps bar and tabs'
    # v870: the phone's square tap highlight is off; a rounded sage press shade is drawn instead
    assert p.evaluate("getComputedStyle(document.documentElement).webkitTapHighlightColor") == 'rgba(0, 0, 0, 0)', 'native tap highlight off'
    assert p.evaluate("[...document.styleSheets].flatMap(s=>[...s.cssRules]).some(r=>/^:where\\(button.*:active$/.test(r.selectorText||'')&&/rgba\\(63, 122, 92/.test(r.style.boxShadow))"), 'sage press shade'
    assert st['noteTop'] >= st['tabsBottom'] - 2, ('version line must sit under the tabs', st)
    p.screenshot(path='/tmp/v730-locked-%s.png' % tag)
    # icon row: same size, same color
    p.evaluate("document.getElementById('recipeViewer').scrollTop=0"); p.locator('.recipe-collapse-toggle:visible').first.evaluate('e=>e.click()'); p.wait_for_timeout(600)
    ic = p.evaluate("[...document.querySelectorAll('#recipeViewer .recipe-title-actions button')].filter(e=>e.querySelector(':scope>svg')&&e.offsetWidth>0).map(e=>{const r=e.getBoundingClientRect(),s=e.querySelector(':scope>svg').getBoundingClientRect();return [e.getAttribute('aria-label')||e.className,Math.round(r.width),Math.round(r.height),Math.round(s.width),getComputedStyle(e).color]})")
    print(tag, 'icons', ic)
    assert len(ic) >= 5, ic
    assert len({tuple(x[1:4]) + (x[4],) for x in ic if 'favorites' not in x[0]}) == 1 and [x[3] for x in ic if 'favorites' in x[0]] == [21] and len({x[4] for x in ic}) == 1, ('icons differ', ic)
    p.screenshot(path='/tmp/v730-icons-%s.png' % tag)
    p.evaluate('h730.close()'); p.wait_for_timeout(400)
    # Meal Groups: names stay visible while a group is held and dragged; unscheduled weekly groups can be dragged
    p.evaluate("h730.groups(['Potatoes','Sides'])"); p.wait_for_timeout(800)
    p.evaluate("(()=>{const b=document.querySelector('.master-group-section[data-group-section=other]>.master-group-section-toggle');if(b&&b.getAttribute('aria-expanded')!=='true')b.click()})()"); p.wait_for_timeout(400)
    t = p.locator('#list .master-category-card[data-category="Sides"] .master-category-title strong'); t.scroll_into_view_if_needed(); bb = t.bounding_box(); x, y = bb['x'] + 10, bb['y'] + bb['height'] / 2
    touch('touchStart', x, y); p.wait_for_timeout(750)
    for k in range(1, 6): touch('touchMove', x, y - 8 * k); p.wait_for_timeout(30)
    p.wait_for_timeout(200)
    vis = p.evaluate("[...document.querySelectorAll('.master-group-drag-active>.master-category-card:not(.master-group-drag-ghost)')].filter(c=>c.querySelector('.master-category-header')).map(c=>{const h=c.querySelector('.master-category-header').getBoundingClientRect(),r=c.getBoundingClientRect();return [c.dataset.category,h.top>=r.top-1&&h.bottom<=r.bottom+1]})")
    print(tag, 'drag names', vis); assert vis and all(v[1] for v in vis), vis
    p.screenshot(path='/tmp/v730-dragnames-%s.png' % tag)
    touch('touchEnd'); p.wait_for_timeout(500)
    # S54: Rice is a weekly group with no weekday: it drags; with a weekday it stays locked
    assert p.evaluate('h730.sections()').startswith('weekly:'), p.evaluate('h730.sections()')
    before = p.evaluate('h730.sections()').split(' ; ')[0]; print(tag, before)
    first, second = [g for g in before.split(':')[1].split('/')][:2]
    t = p.locator('#list .master-category-card[data-category="%s"] .master-category-title strong' % second); t.scroll_into_view_if_needed(); bb = t.bounding_box(); x, y = bb['x'] + 10, bb['y'] + bb['height'] / 2
    touch('touchStart', x, y); p.wait_for_timeout(750)
    for k in range(1, 12): touch('touchMove', x, y - 70 * k / 11); p.wait_for_timeout(30)
    p.wait_for_timeout(200); touch('touchEnd'); p.wait_for_timeout(500)
    after = p.evaluate('h730.sections()').split(' ; ')[0]; print(tag, 'after', after)
    assert after != before and after.split(':')[1].split('/')[0] == second, (before, after)
    p.evaluate("h730.assign('Monday','%s')" % second); p.wait_for_timeout(700)
    t = p.locator('#list .master-category-card[data-category="%s"] .master-category-title strong' % second); t.scroll_into_view_if_needed(); bb = t.bounding_box(); x, y = bb['x'] + 10, bb['y'] + bb['height'] / 2
    touch('touchStart', x, y); p.wait_for_timeout(750); touch('touchEnd'); p.wait_for_timeout(300)
    assert 'weekday order' in p.evaluate("document.body.innerText"), 'weekday-assigned group is locked with a toast'
    # selection color is the app sage green
    sel = p.evaluate("getComputedStyle(document.querySelector('#list'),'::selection').backgroundColor"); print(tag, 'selection', sel)
    assert sel.startswith('rgba(63, 122, 92'), sel
    # S50 / S51 wording
    out = p.evaluate("h730.prep(['1 lb boneless, skinless chicken thighs','2 tbsp olive oil'],1.5)"); print(tag, 'defrost', out)
    assert out == '1½ lb boneless, skinless chicken thighs' or out == '1½ lb boneless skinless chicken thighs' or out.startswith('1½ lb boneless'), out
    out1 = p.evaluate("h730.prep(['1 lb boneless chicken thighs'],1)"); assert out1.startswith('1 lb boneless chicken thighs'), out1
    # S55 / S56 / S57: Start next week dialog
    name_occ = p.evaluate('h730.occ()'); p.evaluate('h730.openDlg()'); p.wait_for_timeout(600)
    txt = p.evaluate("document.querySelector('.start-next-week-dialog').innerText"); print(tag, 'dialog', txt.replace(chr(10), ' | ')[:300])
    assert 'Select the meals you cooked this week. Unselected meals will be reused in next week' in txt, txt
    assert name_occ in txt and txt.index(name_occ) < txt.index('SAT') and txt.index('FRI') < txt.index(name_occ), ('Saturday shows its meal, not a dash', txt)
    assert p.locator('.start-next-week-dialog .tip-x').count() == 1, 'closable instruction box'
    cols = p.evaluate("(()=>{const l=document.querySelector('.start-week-checklist .start-week-choice');const c=l.cloneNode(true);c.classList.add('has-pin');l.parentElement.append(c);const g=getComputedStyle(c);return [g.gridTemplateColumns,g.columnGap]})()"); print(tag, 'pin cols', cols)
    assert cols[0].split()[2] == '22px' and cols[0].split()[3] == '26px', cols
    p.screenshot(path='/tmp/v731-start-%s.png' % tag)
    pins = p.evaluate("[...document.querySelectorAll('.start-next-week-dialog .start-week-pin')].map(b=>[b.getAttribute('aria-label'),b.getAttribute('aria-pressed'),!!b.querySelector('g[transform]')])")
    print(tag, 'pins', pins)
    sat = [x for x in pins if name_occ in (x[0] or '') and 'Saturday' in (x[0] or '')]
    assert sat and sat[0][2] and sat[0][1] == 'false', ('one-off row has the meal-card pin', pins)
    p.locator('.start-next-week-dialog .start-week-pin[aria-label*="%s"]' % name_occ.replace('"', '')).first.click(); p.wait_for_timeout(300)
    assert p.evaluate("(()=>{const b=[...document.querySelectorAll('.start-next-week-dialog .start-week-pin')].find(x=>(x.getAttribute('aria-label')||'').includes('Saturday'));return b.getAttribute('aria-pressed')})()") == 'true', 'one-off pinned'
    p.locator('.start-next-week-dialog .tip-x').click(); p.wait_for_timeout(300)
    assert 'Select the meals you cooked' not in p.evaluate("document.querySelector('.start-next-week-dialog').innerText"), 'tip closes'
    ch = p.evaluate("(()=>{const r=document.querySelector('.start-next-week-dialog .tip-restore').getBoundingClientRect(),x=[...document.querySelectorAll('.start-next-week-dialog button')].find(b=>/close/i.test(b.getAttribute('aria-label')||b.textContent)&&b.getBoundingClientRect().top<r.bottom+40).getBoundingClientRect();return [r.left,r.right,x.left,x.right,r.width,(r.top+r.bottom)/2,(x.top+x.bottom)/2]})()")
    print(tag, 'chip vs X', ch); assert ch[1] <= ch[2] or ch[0] >= ch[3], ('restore chip overlaps the X', ch)
    assert abs(ch[5] - ch[6]) <= 3, ('chip centred on the X row', ch)
    p.screenshot(path='/tmp/v731-chip-%s.png' % tag)
    p.keyboard.press('Escape'); p.evaluate("document.querySelector('.start-next-week-dialog')?.querySelector('[aria-label*=lose]')?.click()"); p.wait_for_timeout(300)
    assert p.locator('.plan-pin-mark').count() == 0, 'v733: no pin mark on week cards'
    # S50 / S51 to-do wording
    a = p.evaluate("h730.desc({description:'Marinate',autoPrep:'marinating'},0)"); b2 = p.evaluate("h730.desc({description:'Marinate',autoPrep:'marinating'},1)"); d = p.evaluate("h730.desc({description:'Defrost 1½ lb boneless chicken thighs',autoPrep:'defrost'},0)"); d2 = p.evaluate("h730.desc({description:'Defrost 1½ lb boneless chicken thighs',autoPrep:'defrost'},1)")
    print(tag, a, '|', b2, '|', d, '|', d2)
    assert a.strip() == 'Marinate tonight’s dinner' and b2.strip() == 'Marinate tomorrow’s dinner', (a, b2)
    assert d.endswith('for tonight') and d2.endswith('for tomorrow'), (d, d2)
    real = [e for e in errors if 'Failed to load resource' not in e]; assert not real, real
    c.close(); print('PASS', name, flush=True)


with sync_playwright() as pw:
    b = pw.chromium.launch()
    for n in ['index.html', 'meal-rotation-test.html']:
        run(b, n)
    b.close()
