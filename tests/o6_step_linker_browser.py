"""v790 O6 stage 1: step linker. Edited lines keep their links; a removed ingredient drops out alone; repeated names pick the
step's section; 'seasonings'/'spices' and 'remaining ingredients' link only what no step uses; v791 one-time clear of all saved links (kept as a safety net); background spice-mix detection.
Run: python3 tests/o6_step_linker_browser.py"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402
import recipe_sync_matching_browser as rs  # noqa: E402,F401  (sync6 hooks)

sb.fixture.HOOK += r'''window.o6={
 set:(ing,steps,links)=>{const m=meals.find(m=>m.id===2);m.ingredients=ing;m.instructions=steps.map(text=>({type:'step',text}));delete m.stepLinkerV1;
  const it=recipeAssociationItems(m),tok=t=>it.ingredients.find(i=>i.text===t).token;m.ingredientStepLinks=(links||[]).map(([s,list])=>({step:it.steps[s].token,ingredients:list.map(tok)}));return m.id},
 links:()=>{const m=meals.find(m=>m.id===2),it=recipeAssociationItems(m),name=new Map(it.ingredients.map(i=>[i.token,i.text]));return it.steps.map(s=>{const l=(m.ingredientStepLinks||[]).find(l=>l.step===s.token);return l?l.ingredients.map(t=>name.get(t)):'AUTO'})},
 auto:meal=>{const m=meal||meals.find(m=>m.id===2),it=recipeAssociationItems(m),r=recipeIngredientMatches(m),name=new Map(it.ingredients.map(i=>[i.token,i.text]));return it.steps.map(s=>(r.get(s.token)||[]).map(t=>name.get(t)).sort())},
 editLine:(from,to)=>{const f=document.getElementById('ingredients');f.value=f.value.split('\n').map(l=>l===from?to:l).filter(l=>l!=='DELETE').join('\n');for(const e of ['input','change'])f.dispatchEvent(new Event(e,{bubbles:true}))},
 remap:(oldIng,newIng,steps,links)=>{const mk=ing=>({ingredients:ing,instructions:steps.map(text=>({type:'step',text}))}),a=mk(oldIng),b=mk(newIng),it=recipeAssociationItems(a),tok=t=>it.ingredients.find(i=>i.text===t).token;
  const out=remapRecipeIngredientLinks(a,b,links.map(([s,list])=>({step:it.steps[s].token,ingredients:list.map(tok)}))),bi=recipeAssociationItems(b),name=new Map(bi.ingredients.map(i=>[i.token,i.text]));return out.map(l=>[bi.steps.findIndex(s=>s.token===l.step),l.ingredients.map(t=>name.get(t))])},
 legacy:()=>{const m=meals.find(m=>m.id===2);m.stepLinkerV1=recipeContentSignature(m)},
 addLine:line=>{const m=meals.find(m=>m.id===2);m.ingredients=[...m.ingredients,line]},
 mix:()=>recipeMixCandidates(meals.find(m=>m.id===2)).length,
 migrate:()=>{const st=typeof testStorage!=='undefined'?testStorage:localStorage,d=JSON.parse(st.getItem('mealRotationDataV1'));d.meals[0].ingredientStepLinks=[{step:'s',ingredients:['i']}];d.meals[1].stepLinkerV1='x';st.setItem('mealRotationDataV1',JSON.stringify(d));st.removeItem('mealRotationStepLinksResetV1');st.removeItem('mealRotationStepLinksBackupV1');
  migrateClearSavedStepLinks();const after=JSON.parse(st.getItem('mealRotationDataV1')).meals,backup=JSON.parse(st.getItem('mealRotationStepLinksBackupV1')||'null');
  const again=JSON.parse(st.getItem('mealRotationDataV1'));again.meals[0].ingredientStepLinks=[{step:'t',ingredients:[]}];st.setItem('mealRotationDataV1',JSON.stringify(again));migrateClearSavedStepLinks();
  return [after.some(m=>'ingredientStepLinks'in m||'stepLinkerV1'in m),JSON.stringify(backup.links[String(after[0].id)]),!!JSON.parse(st.getItem('mealRotationDataV1')).meals[0].ingredientStepLinks,st.getItem('mealRotationStepLinksResetV1')]}
};'''

TIGER_ING = ['Steak marinade:', '1 1/2 lb sirloin steak', '1 tbsp coconut aminos', '2 tsp fish sauce', 'Ground black pepper',
             'Rice sauce:', '1 small shallot, minced', '2 tbsp coconut aminos', '1 tsp fish sauce', 'Resting juices from the steak']
TIGER_STEPS = ['Combine the coconut aminos, fish sauce and pepper. Coat the steak.', 'Grill the steak.',
               'For the rice sauce, cook the shallot, add the coconut aminos and fish sauce, then stir in the steak juices.']


def run(browser, name):
    c, p, errors, prefix = sb.open_page(browser, name)
    # 1. The phone bug: adding '1/4 tsp' to a linked line kept every link on that step (editor save).
    p.evaluate('([i,s,l])=>o6.set(i,s,l)', [['1 tbsp coconut aminos', 'Ground black pepper', '1 1/2 lb sirloin steak'],
                                            ['Combine the aminos and pepper.', 'Coat the steak.', 'Rest.'],
                                            [[0, ['1 tbsp coconut aminos', 'Ground black pepper']], [1, ['1 1/2 lb sirloin steak']], [2, []]]])
    p.evaluate('sync6.editor()')
    p.evaluate('o6.editLine("Ground black pepper","1/4 tsp Ground black pepper")')
    p.locator('#save').click(); p.wait_for_timeout(800)
    links = p.evaluate('o6.links()')
    assert links[0] == ['1 tbsp coconut aminos', '1/4 tsp Ground black pepper'], links
    assert links[1] == ['1 1/2 lb sirloin steak'] and links[2] == [], links
    # 2. Deleting one linked line drops only that ingredient; the step keeps its other link.
    p.evaluate('sync6.editor()')
    p.evaluate('o6.editLine("1/4 tsp Ground black pepper","DELETE")')
    p.locator('#save').click(); p.wait_for_timeout(800)
    links = p.evaluate('o6.links()')
    assert links[0] == ['1 tbsp coconut aminos'] and links[1] == ['1 1/2 lb sirloin steak'], links
    # 3. Carry-over rules (also used by the recipe-view Ingredients/Steps pencils): an edited step keeps its links;
    #    a rewritten line naming another food does not inherit them; a step whose only ingredient is gone goes back to automatic.
    out = p.evaluate('([a,b,s,l])=>o6.remap(a,b,s,l)', [['salt', 'pepper', 'chicken'], ['sugar', 'pepper', 'chicken'],
                                                       ['Season with salt.', 'Season with pepper.', 'Cook the chicken.'],
                                                       [[0, ['salt']], [1, ['pepper']], [2, ['chicken']]]])
    assert out == [[1, ['pepper']], [2, ['chicken']]], out
    # 4. Repeated names go to the section the step works on.
    p.evaluate('([i,s])=>o6.set(i,s,[])', [TIGER_ING, TIGER_STEPS])
    auto = p.evaluate('o6.auto()')
    assert auto[0] == sorted(['1 tbsp coconut aminos', '2 tsp fish sauce', 'Ground black pepper', '1 1/2 lb sirloin steak']), auto[0]
    assert auto[2] == sorted(['1 small shallot, minced', '2 tbsp coconut aminos', '1 tsp fish sauce', 'Resting juices from the steak']), auto[2]  # v792: 'steak juices' = the resting juices, never the steak
    # 5. Collective words: 'spices' = dry seasonings no step uses (earlier OR later); 'remaining ingredients' = the rest, no garnish.
    ing = ['1 lb chicken', '1 tsp cumin', '1 tsp paprika', '1/2 tsp salt', '1 cup broth', '2 tbsp honey', 'Cilantro, to garnish']
    steps = ['Toss the chicken with the spices.', 'Add the remaining ingredients.', 'Stir in the paprika.']
    p.evaluate('([i,s])=>o6.set(i,s,[])', [ing, steps])
    auto = p.evaluate('o6.auto()')
    assert auto[0] == sorted(['1 lb chicken', '1 tsp cumin', '1/2 tsp salt']), auto[0]
    assert auto[1] == sorted(['1 cup broth', '2 tbsp honey']), auto[1]
    assert auto[2] == ['1 tsp paprika'], auto[2]
    # A step with saved links is never changed by collective words.
    p.evaluate('([i,s,l])=>o6.set(i,s,l)', [ing, steps, [[0, ['1 lb chicken']]]])
    assert p.evaluate('o6.auto()')[0] == ['1 lb chicken']
    # 6. Cooked (stamped) recipes keep the old matching until their content changes.
    p.evaluate('([i,s])=>o6.set(i,s,[])', [ing, steps]); p.evaluate('o6.legacy()')
    assert p.evaluate('o6.auto()')[0] == ['1 lb chicken'], 'legacy recipe ignores collective words'
    p.evaluate('o6.addLine("1 bay leaf")')
    assert '1 tsp cumin' in p.evaluate('o6.auto()')[0], 'an edited recipe uses the new linker'
    # 7. v791 one-time reset: every saved link and stamp is cleared, the old links are kept as a safety net, and links saved later stay.
    any_left, kept, later, flag = p.evaluate('o6.migrate()')
    assert not any_left and kept == '[{"step":"s","ingredients":["i"]}]' and later and flag == 'true', (any_left, kept, later, flag)
    # 7b. v791: 'pepperoncini plus 2 tbsp brine' matches both words.
    p.evaluate('([i,s])=>o6.set(i,s,[])', [['1/2 cup sliced pepperoncini plus 2 tbsp brine', '1 cup broth'], ['Add broth, pepperoncini, brine.', 'Serve.']])
    assert p.evaluate('o6.auto()')[0] == ['1 cup broth', '1/2 cup sliced pepperoncini plus 2 tbsp brine'], p.evaluate('o6.auto()')
    # 9. v792 phone fixes: section named without 'sauce', 'the oil' by section, 'for the grates', lime wedges, rolls, 'or' choices, steak juices, meat only at its first step.
    ing = ['Steak marinade:', '1 lb sirloin steak', '1 tbsp fish sauce', 'Neutral oil, for the grates', 'Nam Jim Jaew sauce:', '1 tsp lime juice', '1 tsp palm sugar or brown sugar',
           'Rice sauce:', '1 tbsp neutral oil', '1 tsp ginger paste or freshly grated ginger', 'Resting juices from the steak', 'To serve:', 'Lime wedges', '4 hoagie rolls']
    steps = ['Rub the steak with the fish sauce.', 'Wipe the grate with oiled paper towel.', 'Grill the steak.',
             'Stir together all the Nam Jim Jaew ingredients.', 'For the rice sauce, heat the oil, add the ginger and the steak juices.', 'Squeeze lime over the steak and serve on rolls.']
    p.evaluate('([i,s])=>o6.set(i,s,[])', [ing, steps])
    a = p.evaluate('o6.auto()')
    assert a[0] == sorted(['1 lb sirloin steak', '1 tbsp fish sauce']), a[0]
    assert a[1] == ['Neutral oil, for the grates'] and a[2] == [], a[1:3]
    assert a[3] == sorted(['1 tsp lime juice', '1 tsp palm sugar or brown sugar']), a[3]
    assert a[4] == sorted(['1 tbsp neutral oil', '1 tsp ginger paste or freshly grated ginger', 'Resting juices from the steak']), a[4]
    assert a[5] == sorted(['Lime wedges', '4 hoagie rolls']), a[5]
    p.evaluate('([i,s])=>o6.set(i,s,[])', [['1 lb pork or chicken'], ['Brown the chicken.', 'Serve the chicken.']])
    assert p.evaluate('o6.auto()') == [['1 lb pork or chicken'], []], p.evaluate('o6.auto()')
    p.evaluate('([i,s])=>o6.set(i,s,[])', [["1 1/2 tsp Johnny's seasoning salt", '1 lb chicken'], ['Add the chicken and seasoning salt.']])
    assert p.evaluate('o6.auto()') == [["1 1/2 tsp Johnny's seasoning salt", '1 lb chicken']], p.evaluate('o6.auto()')
    # v796 (O20 miss, Drummies step 4): 'baking powder' is never shortened to 'baking' ('a baking sheet')
    p.evaluate('([i,s])=>o6.set(i,s,[])', [['2 1/4 tsp baking powder', '12 drumsticks'], ['Toss the drumsticks with the baking powder.', 'Arrange on a wire rack over a baking sheet.']])
    assert p.evaluate('o6.auto()') == [['12 drumsticks', '2 1/4 tsp baking powder'], []], p.evaluate('o6.auto()')
    # v797 (O20 miss, Drummies step 1): a poultry cut names the line; meat still links only to its first step
    p.evaluate('([i,s])=>o6.set(i,s,[])', [['12 chicken drumsticks', '1 tsp salt'], ['Pat the drumsticks very dry.', 'Season with the salt.', 'Toss the drumsticks.']])
    assert p.evaluate('o6.auto()') == [['12 chicken drumsticks'], ['1 tsp salt'], []], p.evaluate('o6.auto()')
    # 8. Background mix detection: 3+ measured dry items with at least 2 real spices.
    p.evaluate('([i,s])=>o6.set(i,s,[])', [['1 tsp cumin', '1 tsp paprika', '1 tsp salt', '1 lb chicken'], ['Rub the cumin, paprika and salt on the chicken.']])
    assert p.evaluate('o6.mix()') == 1
    p.evaluate('([i,s])=>o6.set(i,s,[])', [['1 tsp cumin', '1 tsp salt', '1/2 tsp pepper'], ['Mix cumin, salt and pepper.']])
    assert p.evaluate('o6.mix()') == 0, 'salt and pepper are not real spices'
    assert not errors, errors
    c.close()
    print('PASS', name, 'v790 O6 step linker', flush=True)


if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch(args=['--no-sandbox'])
        for n in ['index.html', 'meal-rotation-test.html']:
            run(b, n)
        b.close()
