"""v744 (S78/S82/S83/S84) on a This Week card: Mix it up line close under a CLOSED side's name, no 'One from' line when open
(the line opens the group picker), details/icons under the name. Run: python3 tests/v744_week_mix_browser.py (shots in /tmp/v744)"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import v731_side_scroll_browser as base  # noqa: E402,F401
sb = base.sb
sb.fixture.HOOK += r'''window.h744w={mix:()=>{const m=meals.find(x=>/Chili-Garlic Broth Bowls/.test(x.name||''));const g=cats.find(c=>c!==m.cat&&meals.some(x=>x.cat===c&&x.id!==m.id&&recipeStatus(x)==='rotation')&&groupUsesRotation(c));const rule={id:'mix-744',type:'rotating',groupIds:[groupIdentity(g,true)],always:true};m.serveWithEntriesV1=[...servingRules(m),rule];const plan=mealPlans.find(p=>p.id===activePlanId);plan.servingSidesV1=plan.servingSidesV1||{};for(const e of getDisplayedWeekdayMealsForPlan(plan).filter(x=>x.meal.id===m.id&&!x.linkedTo)){const k=servingParentKey(plan,e);plan.servingSidesV1[k]=[...(plan.servingSidesV1[k]||servingRules(m)),rule]}persist();return g},sideGroup:()=>{const m=meals.find(x=>/Chili-Garlic Broth Bowls/.test(x.name||''));return m.cat}};'''
OUT = Path('/tmp/v744'); OUT.mkdir(exist_ok=True)
LEFT = 'e=>e.getBoundingClientRect().left'
with sync_playwright() as pw:
    b = pw.chromium.launch()
    for name in ['index.html', 'meal-rotation-test.html']:
        tag = name.split('.')[0]
        c, p, errors, prefix = sb.open_page(b, name); p.set_viewport_size({'width': 360, 'height': 740})
        p.evaluate('ia.setup()'); p.wait_for_timeout(700)
        card = p.locator('.plan-meal-card').filter(has_text='Chili-Garlic Broth Bowls').first
        card.locator('.plan-card-toggle, .plan-expand, button[aria-expanded]').first.evaluate('e=>e.click()'); p.wait_for_timeout(500)
        card.get_by_role('button', name='Add side', exact=True).first.evaluate('e=>e.click()'); p.wait_for_timeout(400)
        dlg = p.locator('.serving-add-dialog'); p.wait_for_timeout(200)  # v860 (D21): no Mix it up tab, groups have tick boxes
        dlg.locator('.master-category-card[data-group=\"%s\"] .serving-tick-head input' % 'Potatoes').check(); p.wait_for_timeout(200)
        dlg.get_by_role('button', name='Add selected side').click(); p.wait_for_timeout(700)
        mix = card.locator(".inline-side-row")
        # S94: a closed side shows no Mix it up line; an opened one shows it close under the name (S82), underlined group names (S93).
        assert card.locator('.side-mix-note').count() == 0, 'closed sides show no Mix it up line'
        row = card.locator('.inline-side-row').last
        row.scroll_into_view_if_needed(); p.screenshot(path=str(OUT / (tag + '-6-week-closed.png')))
        row.locator('.side-arrow-toggle').evaluate('e=>e.click()'); p.wait_for_timeout(500)
        row = card.locator('.inline-side-row:has(.side-mix-note)'); assert row.count() == 1, row.count()
        mix = row
        opened = row.first.evaluate("r=>{const n=r.querySelector('.inline-side-name').getBoundingClientRect(),m=r.querySelector('.side-mix-note').getBoundingClientRect();return m.top-n.bottom}")
        assert opened <= 8, ('open gap', opened)
        # S95 (v746): a Mix it up side can be paused and resumed like other sides.
        assert row.first.get_by_role('button', name='Skip side').count() == 1, 'pause offered on a Mix it up side'
        row.first.get_by_role('button', name='Skip side').evaluate('e=>e.click()'); p.wait_for_timeout(300); p.get_by_role('button', name='Until I restore it').click(); p.wait_for_timeout(500)
        row = card.locator('.inline-side-row').last
        assert row.get_by_role('button', name='Restore side').count() == 1, 'resume offered after pausing'
        row.get_by_role('button', name='Restore side').evaluate('e=>e.click()'); p.wait_for_timeout(500)
        row = card.locator('.inline-side-row').last
        assert row.get_by_role('button', name='Skip side').count() == 1, 'paused state cleared'
        mix = row
        # S83: no 'One from' line on a week card; the Mix it up line opens the picker.
        assert card.locator('.side-rule-edit').count() == 0 and 'One from' not in card.inner_text(), 'no One from line'
        # S78: Last cooked and the first icon line up under the name.
        nm = mix.first.locator('.inline-side-name').evaluate(LEFT)
        for label, sel in [('details', '.plan-side-details'), ('first icon', '.side-action-grid>button svg')]:
            x = mix.first.locator(sel).first.evaluate(LEFT); assert abs(x - nm) <= 3, (label, x, nm)
        over = card.evaluate('r=>{const w=r.getBoundingClientRect().right;return [...r.querySelectorAll("*")].filter(e=>e.getBoundingClientRect().right>w+0.5).map(e=>e.className+":"+Math.round(e.getBoundingClientRect().right-w))}'); assert not over, over
        mix.first.scroll_into_view_if_needed(); p.screenshot(path=str(OUT / (tag + '-7-week-open.png')))
        und = mix.first.locator('button.side-mix-note').evaluate('e=>({u:[...e.querySelectorAll("u")].map(x=>x.textContent),t:e.textContent})')
        assert len(und['u']) == 1 and und['t'] == 'Mix it up: ' + und['u'][0], und
        mix.first.locator('button.side-mix-note').evaluate('e=>e.click()'); p.wait_for_timeout(500)
        assert p.locator('.serving-add-dialog, [role=dialog]').count() >= 1 and p.get_by_text('Mix it up').count() >= 1, 'picker opens'
        assert not [x for x in errors if 'Failed to load resource' not in x], errors
        c.close(); print('PASS', name, flush=True)
