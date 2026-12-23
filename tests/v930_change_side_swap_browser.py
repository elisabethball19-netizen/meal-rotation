"""v930 (S255): Change side swaps. The current side opens ticked; the first new tick (recipe, search or whole group) replaces it, and
ticking it again makes the two take turns. One ticked recipe is always that recipe, also a paused one that is its group's only entry.
Run: python3 tests/v930_change_side_swap_browser.py (reuses the v826 fixture; 360px shots in /tmp/v826)"""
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
    p.add_style_tag(content='#aiToast{display:none!important}')
    def op():
        p.evaluate('([g])=>h826.fixedChange(g)',[gid]); p.wait_for_timeout(400); return p.get_by_role('dialog').last
    def find(d,text):
        d.get_by_label('Search recipes or type a side').fill(text); p.wait_for_timeout(250); return d.locator('.serving-tick-row',has_text=text).first.locator('input')
    def use(d): d.get_by_role('button',name='Use this side').click(); p.wait_for_timeout(500); assert p.get_by_role('dialog').count()==0, p.get_by_role('dialog').last.inner_text(); return p.evaluate('h826.fixedState()')
    # searched and ticked: swapped, no 'take turns' tip
    d=op(); assert find(d,'Easy Sourdough').is_checked(); find(d,'Garlic Knots').check(); assert d.locator('.serving-mix-tip').count()==0; assert not find(d,'Easy Sourdough').is_checked(), 'old side unticked'
    st=use(d); assert st=='[["fixed","951"]]', st
    # ticked in the open group list
    d=op(); d.locator('.master-category-card[data-group="Bread"] .master-category-title').click(); p.wait_for_timeout(300)
    d.locator('.serving-tick-row',has_text='Garlic Knots').locator('input').check(); p.wait_for_timeout(200); d.screenshot(path='/tmp/v826/'+name.split('.')[0]+'-10-swap.png')
    st=use(d); assert st=='[["fixed","951"]]', st
    # ticking the old one again: they take turns (starts on the new one)
    d=op(); find(d,'Garlic Knots').check(); find(d,'Easy Sourdough').check(); assert d.locator('.serving-mix-tip').count()==1
    st=use(d); assert st=='[["rotating","951"]]', st
    # two new ones take turns without the old one
    d=op(); find(d,'Garlic Knots').check(); find(d,'Zulu soon').check(); assert not find(d,'Easy Sourdough').is_checked(); st=use(d); assert st.startswith('[["rotating"') and '"950"' not in st, st
    # unticking by hand first still works; nothing changed keeps the same side; Cancel and Back change nothing
    d=op(); find(d,'Easy Sourdough').uncheck(); find(d,'Garlic Knots').check(); st=use(d); assert st=='[["fixed","951"]]', st
    d=op(); st=use(d); assert st=='[["fixed","950"]]', st
    d=op(); find(d,'Garlic Knots').check(); d.get_by_role('button',name='Cancel').click(); p.wait_for_timeout(300); assert p.evaluate('h826.fixedState()')=='[["fixed","950"]]'
    # a typed name replaces it
    d=op(); d.get_by_label('Search recipes or type a side').fill('Pickles'); p.wait_for_timeout(250); d.locator('.serving-add-simple').click(); st=use(d); assert st.startswith('[["simple"'), st
    # whole group ticked: a mix of the group
    d=op(); d.get_by_role('checkbox',name='All of Bread').check(); st=use(d); assert st=='[["rotating","951"]]', st
    # a paused recipe whose group shows nothing else is still saved as itself; its side reopens and saves unchanged
    p.evaluate('h826.onlyBread()'); d=op(); find(d,'Garlic Knots').check(); st=use(d); assert st=='[["fixed","951"]]', ('paused recipe', st)
    d=op(); st=use(d); assert st=='[["fixed","950"]]', ('the only bread stays itself', st)
    assert not e, e; print(name,'PASS'); b.close()
print('PASS v930')
