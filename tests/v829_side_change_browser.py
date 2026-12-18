"""v829: S194 a Mix it up side never picks a recipe the meal already has as a side (refuses only when nothing else is left);
S195 Change side on a mix opens the full picker on Mix it up with its groups ticked, and can turn it into a constant side.
Run: python3 tests/v829_side_change_browser.py (reuses the v826 fixture)"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
src=(Path(__file__).parent/'v826_scale_window_browser.py').read_text().split("with sync_playwright() as pw:")[0]
src=src.replace(" hist:()=>history.length,",""" hist:()=>history.length,
 dupSetup:()=>{cats.includes('Bread')||cats.push('Bread');for(const [i,n] of [[950,'Easy Sourdough Bread'],[951,'Garlic Knots']])if(!meals.some(m=>m.id===i))meals.push({id:i,cat:'Bread',name:n,rotation:true,recipeStatus:'rotation',ingredients:['flour'],instructions:[]});persist();const gid=groupIdentity('Bread',true),v=JSON.parse(localStorage.getItem(SIDE_GROUPS_KEY)||'{}');v[gid]=true;localStorage.setItem(SIDE_GROUPS_KEY,JSON.stringify(v));return gid},/* Bread is a side group, like hers */
 mixPick:(gid,avoid)=>{try{return servingMixedSide(meals.find(m=>m.id===100),{id:'t',always:true},[gid],avoid).mealId}catch(e){return 'ERR:'+e.message}},
 mixAll:(gid)=>{try{return servingMixedSide(meals.find(m=>m.id===100),{id:'t',always:true},[gid],['950','951']).mealId}catch(e){return 'ERR:'+e.message}},
 openMixChange:(gid)=>{const plan=h826.plan();window.ms={id:'r1',type:'rotating',always:true,groupIds:[gid],mealId:'951',chosenGroupId:gid};window.mss={parent:meals.find(m=>m.id===100),target:{planId:plan.id,day:'Thursday'},sides:[ms]};window.msc=0;changeServingSide(mss,ms,()=>{msc++});return true},
 fixedChange:(gid)=>{const plan=h826.plan();window.fs={id:'f1',type:'fixed',always:true,mealId:'950',recipeId:'950'};window.fss={parent:meals.find(m=>m.id===100),target:{planId:plan.id,day:'Thursday'},sides:[fs]};changeServingSide(fss,fs,()=>{});return true},
 fixedState:()=>JSON.stringify(fss.sides.map(s=>[s.type,s.mealId||s.recipeId||''])),
 redrawSwap:()=>{fss.sides=fss.sides.map(s=>({...s}));mss&&(mss.sides=mss.sides.map(s=>({...s})));return true},
 onlyBread:()=>{const m=meals.find(x=>x.id===951);m.rotation=false;m.recipeStatus='up-next';persist();return true},
 mixState:()=>JSON.stringify(mss.sides.map(s=>[s.type,s.mealId||s.recipeId||'',(s.groupIds||[]).length])),""")
exec(src)
for name in ['index.html','meal-rotation-test.html']:
  with sync_playwright() as pw:
    b=pw.chromium.launch(); c,p,e,prefix=t.setup(b,name); p.set_viewport_size({'width':360,'height':740})
    p.evaluate('complete121.long()'); gid=p.evaluate('h826.dupSetup()')
    first=p.evaluate('([g])=>h826.mixPick(g,[])',[gid]); other=p.evaluate('([g])=>h826.mixPick(g,["950"])',[gid])
    assert other=='951', (first, other); assert p.evaluate('([g])=>h826.mixAll(g)',[gid]).startswith('ERR'), 'nothing left: refuse'
    # S195: a mix opens the full picker on Mix it up, its group ticked; can switch to a constant side
    p.evaluate('([g])=>h826.openMixChange(g)',[gid]); p.wait_for_timeout(400); d=p.get_by_role('dialog').last
    assert d.get_by_role('tab').count()==2 and d.get_by_role('tab',name='Mix it up').get_attribute('aria-selected')=='true', 'opens on Mix it up'
    assert d.get_by_role('checkbox',name='Bread').is_checked(), 'its group ticked'
    d.screenshot(path='/tmp/v826/'+name.split('.')[0]+'-9-change-mix.png')
    d.get_by_role('tab',name='Choose a side').click(); p.wait_for_timeout(200); d.get_by_label('Search recipes or type a side').fill('Garlic Knots'); p.wait_for_timeout(300)
    d.locator('.serving-add-row',has_text='Garlic Knots').first.click(); d.get_by_role('button',name='Use this side').click(); p.wait_for_timeout(500)
    st=p.evaluate('h826.mixState()'); assert st=='[["fixed","951",0]]', st
    # v830 (S196): a constant bread changed to Mix it up from Bread starts on the OTHER bread
    p.evaluate('([g])=>h826.fixedChange(g)',[gid]); p.wait_for_timeout(400); d=p.get_by_role('dialog').last
    d.get_by_role('tab',name='Mix it up').click(); p.wait_for_timeout(200); d.get_by_role('checkbox',name='Bread').check()
    p.evaluate('h826.redrawSwap()')  # v830 (S197): the card re-draws while the window is open
    d.get_by_role('button',name='Use this side').click(); p.wait_for_timeout(500)
    st=p.evaluate('h826.fixedState()'); assert st=='[["rotating","951"]]', ('mix picks the next bread, saved after a re-draw', st)
    # only one bread left: the mix keeps it instead of an error
    p.evaluate('h826.onlyBread()'); p.evaluate('([g])=>h826.fixedChange(g)',[gid]); p.wait_for_timeout(400); d=p.get_by_role('dialog').last
    d.get_by_role('tab',name='Mix it up').click(); p.wait_for_timeout(200); d.get_by_role('checkbox',name='Bread').check(); d.get_by_role('button',name='Use this side').click(); p.wait_for_timeout(500)
    st=p.evaluate('h826.fixedState()'); assert st=='[["rotating","950"]]', ('keeps the only bread', st)
    print(name,'PASS',first,other,e[:2]); b.close()
print('PASS v829')
