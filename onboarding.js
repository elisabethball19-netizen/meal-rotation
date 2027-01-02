/* First-run UI and compact sample data. Classic script; no dependency or build step. */
const ONBOARDING_SAMPLE_KEY='mealRotationSampleWeekLoadedV1';
const ONBOARDING_DISMISSED_KEY='mealRotationOnboardingHintDismissedV1';
let onboardingStarting=false,onboardingHintDismissed=false;
try{onboardingHintDismissed=window.localStorage.getItem(ONBOARDING_DISMISSED_KEY)==='true'}catch(_){}

function onboardingHasAssignments(value){
 return !!value&&typeof value==='object'&&Object.values(value).some(items=>
  (Array.isArray(items)?items:[items]).some(item=>typeof item==='string'&&item.trim()&&item!==EMPTY_DAY_ASSIGNMENT));
}
function isOnboardingZeroState(){
 if(mealPersistence.paused||cats.some(c=>c!=='Sides')||meals.length||onboardingHasAssignments(weekdayCategories))return false;
 if(setupStage())return false; // v540: setup already run
 try{
  // Re-read persisted data as well as memory: a second tab may have added recipes.
  const raw=window.localStorage.getItem('mealRotationDataV1');
  if(raw!==null){
   const core=JSON.parse(raw);
   if(!Array.isArray(core.cats)||!Array.isArray(core.meals)||core.cats.some(c=>c!=='Sides')||core.meals.length)return false;
  }
  const assignments=JSON.parse(window.localStorage.getItem('mealRotationWeekdayCategoriesV1')||'null');
  const plans=JSON.parse(window.localStorage.getItem('mealRotationPlansV1')||'null');
  if(onboardingHasAssignments(assignments))return false;
  if(plans!==null&&!Array.isArray(plans.plans))return false;
  return !(plans?.plans||mealPlans).some(plan=>
   onboardingHasAssignments(plan.weekdayCategories)||
   Object.keys(plan.weekdayMealOverrides||{}).length||
   Object.keys(plan.occasionalMeals||{}).length||
   Object.values(plan.weekSchedule?.slots||{}).some(slot=>slot?.kind==='once'));
 }catch(_){return false} // Unreadable storage is recovery, never permission to seed.
}
function sampleWeekBackup(){
 const groups=['Quick Pasta','Sheet Pan','Tacos & Bowls','Stir-Fry','Slow Cooker / Soup','Leftovers / Takeout','Grill / Skillet'];
 const rows=[
  ['Quick Pasta','Tomato & chickpea pasta',['200 g pasta','1 can chickpeas, drained','1 can chopped tomatoes','1 tbsp olive oil'],
   ['Boil pasta until tender.','Warm oil, tomatoes and chickpeas for 10 minutes. Toss with drained pasta.']],
  ['Quick Pasta','Lemon pea pasta',['200 g pasta','1 cup frozen peas','1 lemon','2 tbsp olive oil'],
   ['Boil pasta; add peas for the final 2 minutes.','Drain, reserving a little water. Toss with oil, lemon zest and juice.']],
  ['Sheet Pan','Sheet-pan chicken & potatoes',['2 chicken thighs','2 potatoes, diced small','2 carrots, sliced','1 tbsp olive oil','1 tsp paprika'],
   ['Heat oven to 220°C / 425°F. Toss everything with oil and paprika on a sheet pan.','Roast for 30–40 minutes, until potatoes are tender and chicken reaches 74°C / 165°F.']],
  ['Tacos & Bowls','Black bean taco bowls',['1 can black beans, drained','1 cup dry rice','1 cup salsa','1 avocado'],
   ['Cook rice according to the package.','Heat beans with salsa. Serve over rice with sliced avocado.']],
  ['Tacos & Bowls','Easy turkey tacos',['250 g ground turkey','1 tsp ground cumin','6 small tortillas','1 cup shredded cabbage','1/2 cup salsa'],
   ['Cook turkey with cumin in a skillet until it reaches 74°C / 165°F.','Fill warm tortillas with turkey, cabbage and salsa.']],
  ['Stir-Fry','Ginger tofu & broccoli',['250 g firm tofu, cubed','2 cups broccoli florets','1 tbsp oil','2 tbsp soy sauce','1 tsp grated ginger','1 cup dry rice'],
   ['Cook rice according to the package.','Brown tofu in oil. Add broccoli and a splash of water; cover for 4 minutes. Stir in soy sauce and ginger; serve with rice.']],
  ['Slow Cooker / Soup','One-pot lentil & tomato soup',['1 can lentils, drained','1 can chopped tomatoes','2 cups vegetable stock','2 carrots, diced','1 tsp dried herbs'],
   ['Put all ingredients in a pot and bring to a boil.','Simmer for 20 minutes, until carrots are tender. Serve with bread if you like.']],
  ['Leftovers / Takeout','Leftover veggie rice & eggs',['2 cups cooked rice, promptly chilled','2 eggs','1 cup frozen mixed vegetables','1 tbsp oil','1 tbsp soy sauce'],
   ['Use refrigerated rice within 24 hours. Heat oil and cook vegetables in a skillet.','Add rice and stir until steaming hot throughout. Push aside, scramble eggs until set, then mix with soy sauce.']],
  ['Grill / Skillet','Skillet lemon chicken',['2 chicken breasts, sliced thin','1 lemon','1 tbsp olive oil','2 cups green beans'],
   ['Brown chicken in oil, turning until it reaches 74°C / 165°F. Remove to a plate.','Add green beans and a splash of water. Cover for 5 minutes, then return chicken and finish with lemon juice.']]
 ];
 const sampleMeals=rows.map(([cat,name,ingredients,steps],index)=>({
  id:index+1,cat,name,rotation:true,ingredients,
  instructions:steps.map(text=>({type:'step',text}))
 }));
 const dayGroups=[groups[0],groups[2],groups[1],groups[3],groups[6],groups[4],groups[5]];
 const assignments=Object.fromEntries(weekdays.map((day,index)=>[day,[dayGroups[index]]]));
 // Preserve plan names, other tabs, settings and opaque extension records.
 const plans=JSON.parse(JSON.stringify(mealPlans));
 const plan=plans.find(item=>item.id===activePlanId);
 if(!plan)throw Error('The active meal plan could not be found.');
 plan.weekdayCategories=assignments;plan.weekdayMealOverrides={};plan.weekdayRecipeFilters={};
 /* v840 (S206): keep the app's Sides group, so a reload does not warn that the saved Sides group is missing */
 const sidesGroup=typeof builtinSidesGroup==='function'?builtinSidesGroup():null,sampleCats=sidesGroup&&!groups.includes(sidesGroup)?[...groups,sidesGroup]:groups;
 const storage={...captureBackupStorage(),
  mealRotationDataV1:JSON.stringify({cats:sampleCats,active:groups[0],meals:sampleMeals}),
  mealRotationWeekdayCategoriesV1:JSON.stringify(assignments),
  mealRotationWeekdayMealOverridesV1:'{}',
  mealRotationWeekdayRecipeFiltersV1:'{}',
  mealRotationPlansV1:JSON.stringify({plans,activeId:activePlanId}),
  [ONBOARDING_SAMPLE_KEY]:'true'
 };
 return {version:2,cats:sampleCats,active:groups[0],meals:sampleMeals,
  weekdayCategories:assignments,weekdayMealOverrides:{},
  mealPlans:{plans,activeId:activePlanId},storage};
}
function quickStartSampleWeek(){
 if(onboardingStarting)return false;
 const status=document.getElementById('onboardingStatus');
 if(!isOnboardingZeroState()){
  if(status)status.textContent='Your library already has data. Nothing was changed.';
  return false;
 }
 onboardingStarting=true;
 try{
  const backup=sampleWeekBackup();
  validateBackupCore(backup);validateBackupStorage(backup.storage);
  if(!isOnboardingZeroState())throw Error('Your library changed. Nothing was added.');
  restoreBackupStorage(backup.storage,{id:'onboarding-sample-week',kind:'onboarding',ownerId:null,retry:quickStartSampleWeek});
  cats=backup.cats;active=backup.active;meals=backup.meals;id=meals.length+1;
  mealPlans=backup.mealPlans.plans;weekdayCategories=backup.weekdayCategories;
  weekdayMealOverrides={};weekdayRecipeFilters={};setTourOffer('pending');
  showTop=true;allMealsActive=false;groceryTabActive=false,aiTabActive=false;editId=null;menuCat=null;
  render();
  const heading=document.querySelector('#list .view-page-title');if(heading){heading.tabIndex=-1;heading.focus({preventScroll:true})}
  return true;
 }catch(error){
  if(status)status.textContent='The sample week was not loaded. '+error.message+' Free some storage and try again.';
  return false;
 }finally{onboardingStarting=false}
}
// v540 (onboarding plan A/B, her go 2026-12-01): first-run setup. Welcome -> which nights -> any regular nights (theme nights)
// -> which night -> groups are created (themes + "Dinners" for the other cooking nights) -> Add your recipes. Imports go to
// Dinners until setup is done; a Meals banner finishes it ("Here's your week" -> See groceries).
const SETUP_KEY='mealRotationSetupV1',SETUP_THEMES=['Tacos','Pasta','Soup','Slow cooker','Stir-fry','Pizza','Breakfast for dinner','Leftovers','Asian','Curry','Casserole','Burgers','Sandwiches','Salads','Grill','Sheet pan','Rice bowls','Fish','Meatless'];
function setupStage(){try{return JSON.parse(window.localStorage.getItem(SETUP_KEY)||'{}').stage||''}catch(_){return ''}}
function setSetupStage(stage){try{const old=JSON.parse(window.localStorage.getItem(SETUP_KEY)||'{}');window.localStorage.setItem(SETUP_KEY,JSON.stringify({...old,stage,...(old.at?{}:{at:cookingLocalDate(new Date())})}))}catch(_){}}
// v547: the week setup ran in shows full cards for its earlier days (no compact past days until the second week).
function setupWeekHas(date){let at='';try{at=JSON.parse(window.localStorage.getItem(SETUP_KEY)||'{}').at||''}catch(_){}if(!at||!date)return false;const d=new Date(at+'T12:00:00');while(weekdays[(d.getDay()+6)%7]!==startWeekday)d.setDate(d.getDate()-1);const start=cookingLocalDate(d);d.setDate(d.getDate()+7);return date>=start&&date<cookingLocalDate(d)}
// v567: the first grocery list covers only the setup week's days from the setup date on.
function setupGroceryFrom(){try{return JSON.parse(window.localStorage.getItem(SETUP_KEY)||'{}').at||''}catch(_){return ''}}
function onboardingImportGroup(){return setupStage()==='recipes'&&cats.includes('Dinners')?'Dinners':''}
// v948 (O28): starter recipes offered as the last setup step, three for each kind of meal and seven for plain Dinners nights.
// Each line: name; servings; prep minutes; cook minutes; ingredients split by |; steps split by |. Written for this app, serves 4 unless noted.
const SETUP_STARTERS={
 Tacos:[
  ['Ground beef tacos',4,10,15,'1 lb ground beef|1 tbsp chili powder|1 tsp ground cumin|1/2 tsp salt|8 small tortillas|2 cups shredded lettuce|1 cup shredded cheddar cheese|1/2 cup salsa','Brown the ground beef in a skillet over medium-high heat for 8 minutes, breaking it up, until no pink is left. Drain the fat.|Stir in the chili powder, cumin, salt and 1/2 cup water. Simmer for 5 minutes, until thick.|Warm the tortillas. Fill with beef, lettuce, cheddar cheese and salsa.'],
  ['Chicken tacos with lime slaw',4,15,15,'1 1/2 lb boneless skinless chicken thighs|1 tbsp olive oil|1 tbsp chili powder|1/2 tsp salt|3 cups shredded cabbage|1/4 cup sour cream|1 lime|8 small tortillas','Rub the chicken thighs with olive oil, chili powder and salt.|Cook the chicken in a skillet over medium-high heat for 6 minutes on each side, until it reaches 165°F. Slice it.|Mix the cabbage with the sour cream and the juice of the lime.|Warm the tortillas and fill with chicken and slaw.'],
  ['Black bean and sweet potato tacos',4,15,25,'2 sweet potatoes, peeled and diced|2 tbsp olive oil|1 tsp ground cumin|1/2 tsp salt|1 can (15 oz) black beans, drained|8 small tortillas|1 avocado, sliced|1/2 cup crumbled feta cheese','Heat the oven to 425°F. Toss the sweet potatoes with olive oil, cumin and salt on a baking sheet.|Roast for 25 minutes, until tender and browned.|Warm the black beans in a small pan.|Warm the tortillas and fill with sweet potatoes, black beans, avocado and feta cheese.']],
 Pasta:[
  ['Spaghetti with meat sauce',4,10,30,'1 lb ground beef|1 onion, diced|2 cloves garlic, minced|1 jar (24 oz) marinara sauce|12 oz spaghetti|1/2 cup grated parmesan cheese','Brown the ground beef and onion in a large pan for 8 minutes, until no pink is left. Drain the fat.|Add the garlic and cook for 1 minute. Pour in the marinara sauce and simmer for 15 minutes.|Boil the spaghetti in salted water until tender, then drain.|Serve the sauce over the spaghetti with parmesan cheese.'],
  ['Creamy chicken and broccoli pasta',4,10,25,'12 oz penne pasta|3 cups broccoli florets|1 lb boneless skinless chicken breasts, diced|1 tbsp olive oil|2 cloves garlic, minced|1 cup heavy cream|3/4 cup grated parmesan cheese|1/2 tsp salt','Boil the penne pasta in salted water. Add the broccoli for the last 3 minutes, then drain.|Cook the chicken in olive oil over medium-high heat for 8 minutes, until it reaches 165°F.|Add the garlic for 1 minute. Stir in the heavy cream, parmesan cheese and salt and simmer for 3 minutes.|Stir in the pasta and broccoli.'],
  ['Tomato basil pasta',4,10,20,'12 oz penne pasta|2 tbsp olive oil|3 cloves garlic, minced|2 pints cherry tomatoes|1/2 tsp salt|1/2 cup fresh basil, chopped|8 oz fresh mozzarella, diced','Boil the penne pasta in salted water until tender. Save 1/2 cup of the water, then drain.|Cook the garlic in olive oil for 1 minute. Add the cherry tomatoes and salt and cook for 10 minutes, until they burst.|Toss the pasta with the tomatoes and a splash of the saved water.|Stir in the basil and mozzarella.']],
 Soup:[
  ['Chicken noodle soup',6,15,30,'1 tbsp olive oil|1 onion, diced|3 carrots, sliced|3 stalks celery, sliced|8 cups chicken broth|1 1/2 lb boneless skinless chicken breasts|6 oz egg noodles|1/2 tsp salt','Cook the onion, carrots and celery in olive oil in a large pot for 6 minutes.|Add the chicken broth and chicken. Simmer for 15 minutes, until the chicken reaches 165°F.|Take out the chicken and shred it with two forks.|Add the egg noodles and salt and cook for 7 minutes, until tender. Stir the chicken back in.'],
  ['Turkey and bean chili',6,10,35,'1 lb ground turkey|1 onion, diced|2 tbsp chili powder|1 tsp ground cumin|2 cans (15 oz each) kidney beans, drained|1 can (28 oz) crushed tomatoes|1 cup chicken broth|1 cup shredded cheddar cheese','Cook the ground turkey and onion in a large pot for 8 minutes, until the turkey reaches 165°F.|Stir in the chili powder and cumin and cook for 1 minute.|Add the kidney beans, crushed tomatoes and chicken broth. Simmer for 25 minutes.|Top with cheddar cheese.'],
  ['Potato and corn chowder',4,15,25,'4 slices bacon, chopped|1 onion, diced|4 potatoes, peeled and diced|4 cups chicken broth|3 cups frozen corn|1 cup heavy cream|1/2 tsp salt','Cook the bacon in a large pot until crisp. Take it out and leave 1 tablespoon of fat in the pot.|Cook the onion in the bacon fat for 5 minutes.|Add the potatoes and chicken broth and simmer for 12 minutes, until tender. Mash a few of the potatoes to thicken the soup.|Stir in the corn, heavy cream and salt and heat for 5 minutes. Top with the bacon.']],
 'Slow cooker':[
  ['Slow cooker pulled pork',8,10,480,'3 lb boneless pork shoulder|1 tbsp brown sugar|1 tbsp paprika|1 tsp salt|1 onion, sliced|1 1/2 cups barbecue sauce|8 hamburger buns','Rub the pork shoulder with the brown sugar, paprika and salt.|Put the onion in the slow cooker, set the pork on top and pour on 1/2 cup of the barbecue sauce.|Cover and cook on low for 8 hours, until the pork falls apart.|Shred the pork, stir in the rest of the barbecue sauce and serve on the hamburger buns.'],
  ['Slow cooker beef stew',6,20,480,'2 lb beef stew meat|1 lb baby potatoes, halved|4 carrots, sliced|1 onion, diced|3 cups beef broth|2 tbsp tomato paste|1 tsp dried thyme|1 tsp salt|2 tbsp cornstarch','Put the beef, potatoes, carrots, onion, beef broth, tomato paste, thyme and salt in the slow cooker and stir.|Cover and cook on low for 8 hours, until the beef is tender.|Mix the cornstarch with 2 tablespoons cold water. Stir it in, cover and cook on high for 15 minutes, until thick.'],
  ['Slow cooker salsa chicken',6,5,240,'2 lb boneless skinless chicken breasts|1 jar (16 oz) salsa|1 can (15 oz) black beans, drained|1 cup frozen corn|1 tsp ground cumin|2 cups rice','Put the chicken, salsa, black beans, corn and cumin in the slow cooker.|Cover and cook on low for 4 hours, until the chicken reaches 165°F.|Cook the rice according to the package.|Shred the chicken in the slow cooker and serve over the rice.']],
 'Stir-fry':[
  ['Chicken and vegetable stir-fry',4,15,15,'1 1/2 cups rice|1/4 cup soy sauce|1 tbsp honey|2 tsp cornstarch|1 1/2 lb boneless skinless chicken breasts, sliced thin|2 tbsp vegetable oil|1 red bell pepper, sliced|3 cups broccoli florets|2 cloves garlic, minced','Cook the rice according to the package.|Mix the soy sauce, honey, cornstarch and 1/4 cup water.|Cook the chicken in 1 tablespoon of the vegetable oil over high heat for 5 minutes, until it reaches 165°F. Take it out.|Add the rest of the oil, the bell pepper and broccoli and cook for 4 minutes. Add the garlic for 1 minute.|Return the chicken, pour in the sauce and stir until thick. Serve over the rice.'],
  ['Beef and snap pea stir-fry',4,15,12,'1 1/2 cups rice|1 lb flank steak, sliced thin|1 tbsp cornstarch|1/4 cup soy sauce|2 tbsp brown sugar|2 tbsp vegetable oil|3 cups sugar snap peas|1 tbsp grated ginger','Cook the rice according to the package.|Toss the flank steak with the cornstarch. Mix the soy sauce, brown sugar and 2 tablespoons water.|Sear the steak in vegetable oil over high heat for 3 minutes. Take it out.|Cook the snap peas and ginger for 3 minutes. Return the steak, add the sauce and stir for 2 minutes. Serve over the rice.'],
  ['Shrimp stir-fry with noodles',4,15,12,'8 oz lo mein noodles|1/4 cup soy sauce|1 tbsp sesame oil|1 tbsp honey|2 tbsp vegetable oil|1 lb peeled shrimp|2 carrots, cut in thin strips|3 cups shredded cabbage','Cook the noodles according to the package and drain.|Mix the soy sauce, sesame oil and honey.|Cook the shrimp in 1 tablespoon of the vegetable oil over high heat for 3 minutes, until pink. Take them out.|Cook the carrots and cabbage in the rest of the oil for 4 minutes. Add the noodles, shrimp and sauce and toss until hot.']],
 Pizza:[
  ['Pepperoni pizza',4,15,15,'1 lb pizza dough|1/2 cup pizza sauce|2 cups shredded mozzarella cheese|3 oz sliced pepperoni','Take the pizza dough out of the fridge 30 minutes ahead. Heat the oven to 475°F with a baking sheet inside.|Stretch the dough into a 12-inch round on parchment paper.|Spread on the pizza sauce and top with the mozzarella cheese and pepperoni.|Slide the parchment onto the hot baking sheet and bake for 12 to 15 minutes, until the crust is browned.'],
  ['Barbecue chicken pizza',4,15,15,'1 lb pizza dough|1/2 cup barbecue sauce|2 cups cooked chicken, shredded|1/4 red onion, sliced thin|2 cups shredded mozzarella cheese|2 tbsp fresh cilantro, chopped','Take the pizza dough out of the fridge 30 minutes ahead. Heat the oven to 475°F with a baking sheet inside.|Stretch the dough into a 12-inch round on parchment paper.|Spread on the barbecue sauce and top with the chicken, red onion and mozzarella cheese.|Bake on the hot baking sheet for 12 to 15 minutes. Sprinkle with cilantro.'],
  ['Veggie naan pizzas',4,10,10,'4 naan breads|1/2 cup pizza sauce|2 cups shredded mozzarella cheese|1 green bell pepper, sliced thin|4 oz mushrooms, sliced|1/4 cup sliced black olives','Heat the oven to 425°F. Set the naan on a baking sheet.|Spread with pizza sauce and top with the mozzarella cheese, bell pepper, mushrooms and black olives.|Bake for 10 minutes, until the cheese is bubbly.']],
 'Breakfast for dinner':[
  ['Pancakes with bacon',4,10,25,'8 slices bacon|2 cups all-purpose flour|2 tbsp sugar|1 tbsp baking powder|1/2 tsp salt|1 3/4 cups milk|2 eggs|1/4 cup butter, melted|1/2 cup maple syrup','Bake the bacon on a lined baking sheet at 400°F for 18 minutes, until crisp.|Whisk the flour, sugar, baking powder and salt. Stir in the milk, eggs and melted butter until just mixed.|Cook 1/4 cup of batter at a time on a greased skillet over medium heat for 2 minutes on each side.|Serve with the bacon and maple syrup.'],
  ['Ham and cheese frittata',4,10,25,'10 eggs|1/2 cup milk|1/2 tsp salt|1 tbsp butter|1 1/2 cups diced ham|3 cups baby spinach|1 cup shredded cheddar cheese','Heat the oven to 375°F. Whisk the eggs, milk and salt.|Melt the butter in an ovenproof skillet. Cook the ham for 3 minutes, then stir in the spinach until it wilts.|Pour in the eggs and sprinkle with the cheddar cheese.|Bake for 20 minutes, until the center is set and reaches 160°F.'],
  ['Breakfast burritos',4,15,20,'1 lb breakfast sausage|2 cups frozen diced hash browns|8 eggs|1 cup shredded cheddar cheese|4 large flour tortillas|1/2 cup salsa','Cook the sausage in a skillet for 8 minutes, breaking it up, until it reaches 160°F. Take it out.|Cook the hash browns in the same skillet for 8 minutes, until browned.|Scramble the eggs in the skillet until set.|Fill the tortillas with the sausage, hash browns, eggs, cheddar cheese and salsa and roll them up.']],
 Leftovers:[
  ['Leftovers night',4,0,10,'','Reheat what is in the fridge until it is steaming hot, 165°F.'],
  ['Leftover fried rice',4,10,12,'2 tbsp vegetable oil|3 eggs|2 cups frozen peas and carrots|4 cups cooked rice, chilled|2 cups leftover cooked meat, diced|3 tbsp soy sauce|2 green onions, sliced','Scramble the eggs in 1 tablespoon of the vegetable oil until set. Take them out.|Cook the peas and carrots in the rest of the oil for 3 minutes.|Add the rice and leftover meat and stir over high heat for 5 minutes, until steaming hot.|Stir in the soy sauce, eggs and green onions.'],
  ['Leftover quesadillas',4,10,12,'8 flour tortillas|2 cups leftover cooked meat, chopped|2 cups shredded Mexican cheese blend|1/2 cup salsa|1/2 cup sour cream','Fill half of each tortilla with leftover meat and cheese, then fold it over.|Cook in a skillet over medium heat for 3 minutes on each side, until browned and the filling is steaming hot.|Serve with the salsa and sour cream.']],
 Asian:[
  ['Teriyaki salmon with rice',4,10,15,'1 1/2 cups rice|4 salmon fillets|1/4 cup soy sauce|2 tbsp honey|1 tbsp rice vinegar|2 cloves garlic, minced|4 cups broccoli florets','Cook the rice according to the package. Heat the oven to 400°F.|Simmer the soy sauce, honey, rice vinegar and garlic for 4 minutes, until a little thick.|Put the salmon and broccoli on a lined baking sheet and brush the sauce on the salmon.|Bake for 13 minutes, until the salmon reaches 145°F. Serve with the rice.'],
  ['Korean-style beef bowls',4,10,12,'1 1/2 cups rice|1 lb ground beef|3 cloves garlic, minced|1/4 cup soy sauce|1/4 cup brown sugar|1 tbsp sesame oil|1 cucumber, sliced|2 green onions, sliced','Cook the rice according to the package.|Brown the ground beef and garlic for 8 minutes, until no pink is left. Drain the fat.|Stir in the soy sauce, brown sugar and sesame oil and simmer for 3 minutes.|Serve over the rice with cucumber and green onions.'],
  ['Peanut noodles with chicken',4,15,12,'12 oz spaghetti|1/2 cup peanut butter|1/4 cup soy sauce|2 tbsp honey|1 lime|2 cups cooked chicken, shredded|1 red bell pepper, sliced thin|1 cucumber, sliced thin','Boil the spaghetti until tender. Save 1/2 cup of the water, then drain.|Whisk the peanut butter, soy sauce, honey, the juice of the lime and the saved water until smooth.|Toss the noodles with the sauce, chicken, bell pepper and cucumber.']],
 Curry:[
  ['Coconut chicken curry',4,10,25,'1 1/2 cups rice|1 tbsp vegetable oil|1 onion, diced|2 tbsp curry powder|1 1/2 lb boneless skinless chicken thighs, diced|1 can (14 oz) coconut milk|1/2 tsp salt|3 cups baby spinach','Cook the rice according to the package.|Cook the onion in vegetable oil for 5 minutes. Stir in the curry powder for 1 minute.|Add the chicken, coconut milk and salt. Simmer for 15 minutes, until the chicken reaches 165°F.|Stir in the spinach until it wilts. Serve over the rice.'],
  ['Chickpea and spinach curry',4,10,20,'1 1/2 cups rice|1 tbsp vegetable oil|1 onion, diced|2 tbsp curry powder|2 cans (15 oz each) chickpeas, drained|1 can (14 oz) diced tomatoes|1 can (14 oz) coconut milk|1/2 tsp salt|5 oz baby spinach','Cook the rice according to the package.|Cook the onion in vegetable oil for 5 minutes. Stir in the curry powder for 1 minute.|Add the chickpeas, diced tomatoes, coconut milk and salt and simmer for 12 minutes.|Stir in the spinach until it wilts. Serve over the rice.'],
  ['Thai red curry with shrimp',4,10,15,'1 1/2 cups rice|1 tbsp vegetable oil|3 tbsp red curry paste|1 can (14 oz) coconut milk|1 red bell pepper, sliced|2 cups sugar snap peas|1 lb peeled shrimp|1 lime','Cook the rice according to the package.|Cook the red curry paste in vegetable oil for 1 minute. Stir in the coconut milk and bring to a simmer.|Add the bell pepper and snap peas and cook for 4 minutes.|Add the shrimp and cook for 3 minutes, until pink. Squeeze in the lime and serve over the rice.']],
 Casserole:[
  ['Baked ziti',6,15,35,'1 lb ziti pasta|1 lb Italian sausage|1 jar (24 oz) marinara sauce|15 oz ricotta cheese|2 cups shredded mozzarella cheese|1/2 cup grated parmesan cheese','Heat the oven to 375°F. Boil the ziti for 2 minutes less than the package says, then drain.|Brown the sausage for 8 minutes, until it reaches 160°F. Stir in the marinara sauce.|Mix the ziti with the sauce, ricotta cheese and half of the mozzarella cheese in a 9x13-inch dish.|Top with the rest of the mozzarella and the parmesan cheese. Bake for 25 minutes, until bubbly.'],
  ['Chicken, broccoli and rice casserole',6,15,40,'3 cups cooked rice|3 cups cooked chicken, shredded|4 cups broccoli florets, chopped small|1 can (10 oz) cream of chicken soup|1/2 cup milk|2 cups shredded cheddar cheese','Heat the oven to 350°F.|Mix the rice, chicken, broccoli, cream of chicken soup, milk and half of the cheddar cheese in a 9x13-inch dish.|Cover with foil and bake for 30 minutes.|Uncover, top with the rest of the cheese and bake for 10 minutes, until bubbly.'],
  ['Beef enchilada casserole',6,15,35,'1 lb ground beef|1 onion, diced|1 can (15 oz) black beans, drained|2 cups red enchilada sauce|12 corn tortillas, cut in half|2 cups shredded Mexican cheese blend','Heat the oven to 375°F. Brown the ground beef and onion for 8 minutes, until no pink is left. Drain the fat and stir in the black beans.|Spread a little enchilada sauce in a 9x13-inch dish. Layer a third of the tortillas, half of the beef, a third of the sauce and a third of the cheese. Repeat.|Finish with the rest of the tortillas, sauce and cheese.|Bake for 25 minutes, until bubbly.']],
 Burgers:[
  ['Classic cheeseburgers',4,10,10,'1 1/2 lb ground beef|1/2 tsp salt|1/4 tsp black pepper|4 slices cheddar cheese|4 hamburger buns|4 leaves lettuce|1 tomato, sliced','Shape the ground beef into 4 patties and season with salt and black pepper.|Cook over medium-high heat for 4 to 5 minutes on each side, until they reach 160°F.|Top with the cheddar cheese for the last minute.|Serve on the hamburger buns with lettuce and tomato.'],
  ['Turkey burgers',4,10,12,'1 1/2 lb ground turkey|1/2 cup breadcrumbs|1 egg|1 tsp garlic powder|1/2 tsp salt|1 tbsp olive oil|4 hamburger buns|1 avocado, sliced','Mix the ground turkey, breadcrumbs, egg, garlic powder and salt. Shape into 4 patties.|Cook in olive oil over medium heat for 6 minutes on each side, until they reach 165°F.|Serve on the hamburger buns with avocado.'],
  ['Black bean burgers',4,15,10,'2 cans (15 oz each) black beans, drained|3/4 cup breadcrumbs|1 egg|1 tsp ground cumin|1/2 tsp salt|2 tbsp olive oil|4 hamburger buns|1/2 cup salsa','Mash the black beans, leaving a few whole. Mix in the breadcrumbs, egg, cumin and salt.|Shape into 4 patties.|Cook in olive oil over medium heat for 5 minutes on each side, until browned and hot in the middle.|Serve on the hamburger buns with salsa.']],
 Sandwiches:[
  ['Grilled cheese and tomato soup',4,5,15,'8 slices sandwich bread|1/4 cup butter, softened|8 slices cheddar cheese|2 cans (10 oz each) condensed tomato soup|2 cups milk','Warm the tomato soup and milk in a pot over medium heat, stirring.|Butter one side of each slice of bread. Make 4 sandwiches with the cheddar cheese, butter side out.|Cook in a skillet over medium-low heat for 3 to 4 minutes on each side, until golden.|Serve with the soup.'],
  ['Sloppy joes',4,10,20,'1 lb ground beef|1 onion, diced|1 cup ketchup|2 tbsp brown sugar|1 tbsp Worcestershire sauce|1 tbsp mustard|4 hamburger buns','Brown the ground beef and onion for 8 minutes, until no pink is left. Drain the fat.|Stir in the ketchup, brown sugar, Worcestershire sauce, mustard and 1/4 cup water. Simmer for 10 minutes.|Spoon onto the hamburger buns.'],
  ['Chicken Caesar wraps',4,15,0,'3 cups cooked chicken, sliced|4 cups chopped romaine lettuce|1/2 cup Caesar dressing|1/2 cup grated parmesan cheese|1 cup croutons, crushed|4 large flour tortillas','Toss the chicken, romaine lettuce, Caesar dressing, parmesan cheese and croutons.|Divide between the tortillas, roll them up and cut in half.']],
 Salads:[
  ['Chicken Cobb salad',4,20,12,'4 eggs|6 slices bacon|8 cups chopped romaine lettuce|3 cups cooked chicken, diced|1 pint cherry tomatoes, halved|1 avocado, diced|1/2 cup ranch dressing','Boil the eggs for 10 minutes, cool them in cold water, then peel and chop.|Cook the bacon until crisp and crumble it.|Divide the romaine lettuce between plates and top with the chicken, eggs, bacon, cherry tomatoes and avocado.|Drizzle with the ranch dressing.'],
  ['Taco salad',4,15,12,'1 lb ground beef|1 tbsp chili powder|1/2 tsp salt|8 cups chopped romaine lettuce|1 can (15 oz) black beans, drained|1 cup shredded cheddar cheese|1 cup salsa|2 cups tortilla chips, crushed','Brown the ground beef for 8 minutes, until no pink is left. Drain the fat and stir in the chili powder, salt and 1/4 cup water. Simmer for 2 minutes.|Divide the romaine lettuce between plates. Top with the beef, black beans, cheddar cheese, salsa and tortilla chips.'],
  ['Greek chickpea salad',4,20,0,'2 cans (15 oz each) chickpeas, drained|1 cucumber, diced|1 pint cherry tomatoes, halved|1/4 red onion, sliced thin|1/2 cup kalamata olives|1 cup crumbled feta cheese|1/3 cup Greek dressing|4 pita breads','Toss the chickpeas, cucumber, cherry tomatoes, red onion, olives and feta cheese with the Greek dressing.|Warm the pita breads and serve them with the salad.']],
 Grill:[
  ['Grilled chicken with corn',4,10,20,'1 1/2 lb boneless skinless chicken breasts|2 tbsp olive oil|1 tsp garlic powder|1 tsp paprika|1/2 tsp salt|4 ears corn, husked|2 tbsp butter','Heat the grill to medium-high.|Rub the chicken with olive oil, garlic powder, paprika and salt.|Grill the chicken for 6 to 7 minutes on each side, until it reaches 165°F.|Grill the corn for 10 minutes, turning often. Spread with the butter.'],
  ['Grilled steak and potatoes',4,10,30,'1 1/2 lb baby potatoes, halved|2 tbsp olive oil|1 tsp salt|4 sirloin steaks|1/2 tsp black pepper|2 tbsp butter','Heat the grill to medium-high. Toss the potatoes with olive oil and half of the salt and wrap them in foil.|Grill the potatoes for 25 minutes, turning once, until tender.|Season the steaks with the rest of the salt and the black pepper. Grill for 4 to 5 minutes on each side, until they reach 145°F.|Rest the steaks for 5 minutes and top with the butter.'],
  ['Grilled sausage and peppers',4,10,20,'1 1/2 lb Italian sausage links|3 bell peppers, sliced|1 onion, sliced|1 tbsp olive oil|1/2 tsp salt|4 hoagie rolls','Heat the grill to medium.|Toss the bell peppers and onion with olive oil and salt in a grill basket.|Grill the sausage and the vegetables for 15 to 18 minutes, turning, until the sausage reaches 160°F.|Serve on the hoagie rolls.']],
 'Sheet pan':[
  ['Sheet pan sausage and vegetables',4,10,30,'1 lb smoked sausage, sliced|1 1/2 lb baby potatoes, halved|3 cups broccoli florets|1 red bell pepper, sliced|3 tbsp olive oil|1 tsp Italian seasoning|1/2 tsp salt','Heat the oven to 425°F. Toss the potatoes with half of the olive oil on a sheet pan and roast for 12 minutes.|Add the sausage, broccoli, bell pepper, Italian seasoning, salt and the rest of the olive oil and toss.|Roast for 18 minutes, until the potatoes are tender.'],
  ['Sheet pan chicken fajitas',4,15,20,'1 1/2 lb boneless skinless chicken breasts, sliced|3 bell peppers, sliced|1 onion, sliced|2 tbsp olive oil|1 tbsp chili powder|1 tsp ground cumin|1/2 tsp salt|8 small tortillas|1 lime','Heat the oven to 425°F. Toss the chicken, bell peppers and onion with olive oil, chili powder, cumin and salt on a sheet pan.|Roast for 20 minutes, until the chicken reaches 165°F.|Squeeze the lime over everything and serve in warm tortillas.'],
  ['Sheet pan salmon and asparagus',4,10,15,'4 salmon fillets|1 1/2 lb asparagus, trimmed|2 tbsp olive oil|2 cloves garlic, minced|1/2 tsp salt|1 lemon, sliced','Heat the oven to 400°F. Toss the asparagus with half of the olive oil on a sheet pan and push it to the sides.|Put the salmon in the middle. Top with the garlic, salt, lemon and the rest of the olive oil.|Roast for 13 minutes, until the salmon reaches 145°F.']],
 'Rice bowls':[
  ['Chicken burrito bowls',4,15,20,'1 1/2 cups rice|1 1/2 lb boneless skinless chicken breasts, diced|1 tbsp olive oil|1 tbsp chili powder|1/2 tsp salt|1 can (15 oz) black beans, drained|1 cup frozen corn|1 cup salsa|1 avocado, sliced','Cook the rice according to the package.|Toss the chicken with olive oil, chili powder and salt. Cook in a skillet for 8 minutes, until it reaches 165°F.|Add the black beans and corn and heat for 3 minutes.|Serve over the rice with the salsa and avocado.'],
  ['Pork and ginger rice bowls',4,10,15,'1 1/2 cups rice|1 lb ground pork|1 tbsp grated ginger|2 cloves garlic, minced|3 cups coleslaw mix|1/4 cup soy sauce|1 tbsp sesame oil|2 green onions, sliced','Cook the rice according to the package.|Brown the ground pork for 8 minutes, breaking it up, until it reaches 160°F. Add the ginger and garlic for 1 minute.|Stir in the coleslaw mix, soy sauce and sesame oil and cook for 3 minutes.|Serve over the rice with green onions.'],
  ['Mediterranean chickpea bowls',4,15,20,'1 1/2 cups rice|2 cans (15 oz each) chickpeas, drained|2 tbsp olive oil|1 tsp paprika|1/2 tsp salt|1 cucumber, diced|1 pint cherry tomatoes, halved|1/2 cup hummus|1/2 cup crumbled feta cheese','Cook the rice according to the package. Heat the oven to 425°F.|Toss the chickpeas with olive oil, paprika and salt and roast for 20 minutes, until crisp.|Divide the rice between bowls. Top with the chickpeas, cucumber, cherry tomatoes, hummus and feta cheese.']],
 Fish:[
  ['Lemon garlic baked cod',4,10,15,'4 cod fillets|3 tbsp butter, melted|3 cloves garlic, minced|1 lemon|1/2 tsp salt|1 lb green beans, trimmed|1 tbsp olive oil','Heat the oven to 400°F. Toss the green beans with olive oil and half of the salt on a baking sheet.|Add the cod. Mix the butter, garlic and the juice of the lemon and spoon it over the cod. Sprinkle with the rest of the salt.|Bake for 13 minutes, until the cod flakes easily and reaches 145°F.'],
  ['Fish stick tacos',4,10,18,'1 box (18 oz) frozen fish sticks|3 cups shredded cabbage|1/4 cup mayonnaise|1 lime|8 small tortillas|1/2 cup salsa','Bake the fish sticks according to the package.|Mix the cabbage with the mayonnaise and the juice of the lime.|Warm the tortillas and fill with the fish sticks, slaw and salsa.'],
  ['Honey mustard salmon',4,5,15,'4 salmon fillets|2 tbsp honey|2 tbsp Dijon mustard|1/2 tsp salt|1 1/2 cups couscous|1 bag (12 oz) frozen peas','Heat the oven to 400°F. Mix the honey, Dijon mustard and salt.|Put the salmon on a lined baking sheet, spread with the honey mustard and bake for 13 minutes, until it reaches 145°F.|Cook the couscous and the peas according to their packages and serve with the salmon.']],
 Meatless:[
  ['Vegetable lasagna',8,20,50,'9 lasagna noodles|1 jar (24 oz) marinara sauce|15 oz ricotta cheese|1 egg|10 oz frozen chopped spinach, thawed and squeezed dry|3 cups shredded mozzarella cheese|1/2 cup grated parmesan cheese','Heat the oven to 375°F. Boil the lasagna noodles until just tender, then drain.|Mix the ricotta cheese, egg and spinach.|Spread a little marinara sauce in a 9x13-inch dish. Layer 3 noodles, a third of the ricotta mixture, a third of the sauce and a third of the mozzarella cheese. Repeat twice.|Top with the parmesan cheese. Bake for 40 minutes, then rest for 10 minutes.'],
  ['Lentil sloppy joes',4,10,30,'1 cup brown lentils|1 tbsp olive oil|1 onion, diced|1 green bell pepper, diced|1 can (15 oz) tomato sauce|2 tbsp brown sugar|1 tbsp chili powder|1/2 tsp salt|4 hamburger buns','Simmer the lentils in 3 cups water for 20 minutes, until tender, then drain.|Cook the onion and bell pepper in olive oil for 6 minutes.|Stir in the lentils, tomato sauce, brown sugar, chili powder and salt. Simmer for 8 minutes, until thick.|Spoon onto the hamburger buns.'],
  ['Crispy tofu with peanut sauce',4,15,25,'1 1/2 cups rice|1 block (14 oz) extra-firm tofu, cubed|2 tbsp cornstarch|2 tbsp vegetable oil|4 cups broccoli florets|1/3 cup peanut butter|3 tbsp soy sauce|1 tbsp honey','Cook the rice according to the package. Pat the tofu dry and toss with the cornstarch.|Cook the tofu in vegetable oil over medium-high heat for 10 minutes, turning, until crisp.|Steam the broccoli for 4 minutes.|Whisk the peanut butter, soy sauce, honey and 1/4 cup hot water. Serve everything over the rice.']],
 Dinners:[
  ['Roast chicken thighs and potatoes',4,10,40,'8 bone-in chicken thighs|1 1/2 lb baby potatoes, halved|2 tbsp olive oil|1 tsp paprika|1 tsp garlic powder|1 tsp salt|1 bag (12 oz) frozen green beans','Heat the oven to 425°F. Toss the chicken thighs and potatoes with olive oil, paprika, garlic powder and salt on a sheet pan.|Roast for 40 minutes, until the chicken reaches 165°F and the potatoes are tender.|Cook the green beans according to the package and serve with the chicken.'],
  ['Meatloaf with mashed potatoes',6,20,60,'2 lb ground beef|1 cup breadcrumbs|2 eggs|1 onion, diced small|1 tsp salt|3/4 cup ketchup|2 lb potatoes, peeled and diced|1/2 cup milk|1/4 cup butter','Heat the oven to 350°F. Mix the ground beef, breadcrumbs, eggs, onion, salt and 1/4 cup of the ketchup. Press into a loaf pan.|Spread the rest of the ketchup on top and bake for 60 minutes, until it reaches 160°F.|Boil the potatoes for 15 minutes, until tender, then drain. Mash with the milk and butter.|Rest the meatloaf for 10 minutes before slicing.'],
  ['Pork chops with apples',4,10,20,'4 boneless pork chops|1/2 tsp salt|1 tbsp olive oil|2 apples, sliced|1 onion, sliced|1 tbsp butter|1 tbsp brown sugar','Season the pork chops with salt. Cook in olive oil over medium-high heat for 4 to 5 minutes on each side, until they reach 145°F. Take them out to rest.|Melt the butter in the same pan. Cook the apples, onion and brown sugar for 8 minutes, until soft.|Serve the apples over the pork chops.'],
  ['Parmesan chicken with green beans',4,15,25,'1 1/2 lb boneless skinless chicken breasts|1/4 cup mayonnaise|1/2 cup grated parmesan cheese|1/2 cup breadcrumbs|1 lb green beans, trimmed|1 tbsp olive oil|1/2 tsp salt','Heat the oven to 425°F. Spread the chicken with mayonnaise. Mix the parmesan cheese and breadcrumbs and press onto the chicken.|Put the chicken on a baking sheet. Toss the green beans with olive oil and salt and set them around it.|Bake for 22 to 25 minutes, until the chicken reaches 165°F.'],
  ['Swedish-style meatballs with egg noodles',4,5,25,'1 bag (24 oz) frozen meatballs|2 tbsp butter|2 tbsp all-purpose flour|2 cups beef broth|1/2 cup sour cream|12 oz egg noodles','Melt the butter in a large pan. Whisk in the flour for 1 minute, then slowly whisk in the beef broth.|Add the meatballs, cover and simmer for 15 minutes, until hot all the way through.|Boil the egg noodles according to the package and drain.|Take the pan off the heat, stir in the sour cream and serve over the noodles.'],
  ['Honey garlic chicken',4,10,20,'1 1/2 cups rice|1 1/2 lb boneless skinless chicken thighs|1 tbsp olive oil|4 cloves garlic, minced|1/3 cup honey|1/4 cup soy sauce|4 cups broccoli florets','Cook the rice according to the package.|Cook the chicken in olive oil over medium-high heat for 6 minutes on each side, until it reaches 165°F.|Add the garlic for 1 minute. Pour in the honey and soy sauce and simmer for 3 minutes, until sticky.|Steam the broccoli for 4 minutes and serve with the chicken and rice.'],
  ['Skillet shepherd’s pie',4,15,30,'2 lb potatoes, peeled and diced|1/2 cup milk|3 tbsp butter|1 lb ground beef|1 onion, diced|2 tbsp all-purpose flour|1 cup beef broth|2 cups frozen peas and carrots|1/2 tsp salt','Boil the potatoes for 15 minutes, until tender, then drain. Mash with the milk and butter.|Brown the ground beef and onion in an ovenproof skillet for 8 minutes, until no pink is left. Drain the fat.|Stir in the flour, then the beef broth, peas and carrots and salt. Simmer for 5 minutes.|Spread the potatoes on top and broil for 4 minutes, until golden.']]
};
// Groups by mood (her idea 2026-12-25 4:21 PM): brainstorming ideas beside the kinds of meals. Favorites and Family recipes are for the person's own recipes, so no starters.
const SETUP_MOODS=['Easy','Fun','New meals','Favorites','Comfort food','Family recipes'];
const SETUP_MOOD_STARTERS={Easy:['Classic cheeseburgers','Chicken Caesar wraps','Honey mustard salmon','Peanut noodles with chicken'],Fun:['Veggie naan pizzas','Breakfast burritos','Chicken burrito bowls','Fish stick tacos'],'New meals':['Korean-style beef bowls','Thai red curry with shrimp','Crispy tofu with peanut sauce','Mediterranean chickpea bowls'],'Comfort food':['Meatloaf with mashed potatoes','Skillet shepherd’s pie','Grilled cheese and tomato soup','Chicken, broccoli and rice casserole']};
let obFlow=null;
function resetObFlow(){obFlow={step:'welcome',nights:new Set(),themes:new Set(),own:[],picks:new Map(),autoSeen:new Set(),tags:new Set(),imported:null,singles:new Set(),starters:new Map(),withDinners:new Set(),benched:new Set(),touched:false,combined:new Map(),leftovers:true,closed:new Set(),plan:'yes',group:null,week:new Map()}}
/* v956 (O33): with one to three cooking nights, the other nights eat what was cooked unless 'Plan nothing' is chosen. */
function obLeftoversAsk(){const n=obCook().length;return n>0&&n<=3}
/* v1003 (O38, her go 2026-12-25 8:27 PM): setup first asks whether the app plans the meals. plan 'no' = pick my own (a first week picked by hand, weeks start
   empty). plan 'yes' = group 'sort' (kinds of meals on nights) or 'split' (Group 1, Group 2... one per cooking night, recipes shared evenly). */
function obOwn(){return obFlow.plan==='no'}
function obSplit(){return !obOwn()&&obFlow.group==='split'}
function obCook(){return obOwn()?[]:orderedDays().filter(d=>obFlow.nights.has(d))}
function obPicks(){return obSplit()?new Map(obCook().map((d,i)=>['Group '+(i+1),d])):obOwn()?new Map():obFlow.picks}
function obSteps(){const steps=obOwn()?['import','starters','week']:obSplit()?['import','groups','starters']:['import','groups','themes','which','starters'];return obFlow.step!=='starters'&&obSkipsStarters()?steps.filter(s=>s!=='starters'):steps}
/* v1006 (her note 2026-12-25 9:36 PM): the starter recipes are for people who have few or none. Seven dinners of their own fill a week, so then the step is
   left out, unless a cooking night would run short (its group has fewer recipes than nights) or some starters were already ticked. */
function obHasEnough(){const items=obFlow.imported||[];if(items.length<7)return false;const plan=setupImportPlan();return new Set(items.filter(r=>{const g=plan.groupFor(r);return g.cat&&(obOwn()||!g.notInRotation)&&!plan.autoUse.includes(g.cat)}).map(r=>String(r.name||'').trim().toLowerCase())).size>=7}
function obSkipsStarters(){return obHasEnough()&&(obOwn()?![...obFlow.starters.values()].includes(true):!obSplit()&&['ask','import','groups','themes'].includes(obFlow.step)||!obStarterGroups().length)}/* sorting: which nights run short is only known once the groups are on their nights */
function obLeftovers(){return obLeftoversAsk()&&obFlow.leftovers!==false}
function obButton(text,cls,onclick,disabled=false){const b=document.createElement('button');b.type='button';b.className=cls;b.textContent=text;b.disabled=disabled;b.onclick=onclick;return b}
function obNav(card,nextText,next,{back=null,disabled=false,extra=null}={}){const nav=document.createElement('div');nav.className='onboarding-nav';if(back)nav.append(obButton('Back','onboarding-back',back));if(extra)nav.append(extra);nav.append(obButton(nextText,'onboarding-primary onboarding-next',next,disabled));card.append(nav)}
// v949: setup is kept as it goes (the phone may close the app while someone copies a recipe link) and picks up on the same step.
const SETUP_DRAFT_KEY=(typeof TEST_PREFIX==='string'?TEST_PREFIX:'')+'mealRotationSetupDraftV1';/* v1006: written past the save-later list, so a full device never leaves this copy waiting in front of real changes */
function saveObDraft(){
 const f=obFlow,items=f.imported||[];
 try{window.localStorage.setItem(SETUP_DRAFT_KEY,JSON.stringify({step:f.step,nights:[...f.nights],themes:[...f.themes],own:f.own,picks:[...f.picks],autoSeen:[...f.autoSeen],tags:[...f.tags],withDinners:[...f.withDinners],starters:[...f.starters],benched:[...f.benched],touched:f.touched,combined:[...f.combined],leftovers:f.leftovers!==false,closed:[...f.closed],plan:f.plan,group:f.group,week:[...f.week],imported:items,singles:items.flatMap((r,i)=>f.singles.has(r)?[i]:[])}));return true}
 catch(_){clearObDraft();return false} // no room: setup still works, it just is not kept
}
function clearObDraft(){try{window.localStorage.removeItem(SETUP_DRAFT_KEY)}catch(_){}}
/* v1006 (her note 2026-12-25 9:41 PM: setup could not save). Files from Paprika and Mela carry their photos, and most carry fields the app never reads. Only what
   building the recipe needs is kept; if that would change the recipe in any way, the recipe is kept whole. */
const SETUP_ITEM_KEYS=['name','recipeCategory','recipeIngredient','recipeInstructions','prepTime','activeTime','cookTime','totalTime','url','mainEntityOfPage','recipeUrl','identifier','isBasedOn','sourceUrl','source_url','originalRecipeUrl','@id','importSourceId','recipeNotes','notes','note','description','recipeYield','yield','servings','serves','marinateTime','marinatingTime','marinate_time','marinate','additionalProperty','linkedRecipes','recipeImportReferences','recipeStatus','status','rotation','upNextStar'];
function setupSlimItem(r){
 const built=x=>JSON.stringify([recipeImportMealBase(x,recipeImportIdentity(x),new Map(),true),recipeImportTags(x)]),empty=v=>v===undefined||v===null||v===''||Array.isArray(v)&&!v.length;
 try{const slim=Object.fromEntries(SETUP_ITEM_KEYS.filter(k=>Object.hasOwn(r,k)&&!empty(r[k])).map(k=>[k,r[k]]));slim.recipeCategory=recipeImportTags(r);if(built(slim)===built(r))return slim}catch(_){}
 return Object.fromEntries(Object.entries(r).filter(([,v])=>!(typeof v==='string'&&v.length>5000&&!/\s/.test(v.slice(0,2000)))));/* a photo saved as text */
}
/* Is there room for the finished recipes? Asked before anything changes, so a full device leaves setup exactly as it was. */
function setupHasRoom(){
 const probe=SETUP_DRAFT_KEY+'Room',size=JSON.stringify(obFlow.imported||[]).length+60000;
 try{window.localStorage.setItem(probe,'x'.repeat(size));return true}catch(_){return false}finally{try{window.localStorage.removeItem(probe)}catch(_){}}
}
function loadObDraft(){
 let d=null;try{d=JSON.parse(window.localStorage.getItem(SETUP_DRAFT_KEY)||'null')}catch(_){}
 if(d?.step==='nights')d.step='ask';if(!d||!SETUP_STEPS.includes(d.step))return;const old=!('plan'in d)&&d.step!=='ask';/* a setup left half done before v1003 was always planned by the app and sorted into groups */
 try{const items=Array.isArray(d.imported)?d.imported:[];
  Object.assign(obFlow,{step:d.step,nights:new Set(d.nights),themes:new Set(d.themes),own:[...d.own],picks:new Map(d.picks),autoSeen:new Set(d.autoSeen),tags:new Set(d.tags),withDinners:new Set(d.withDinners),starters:new Map(d.starters),benched:new Set(d.benched||[]),touched:d.touched===true||d.preset===true,combined:new Map(d.combined||[]),leftovers:d.leftovers!==false,closed:new Set(d.closed||[]),plan:old?'yes':d.plan||'yes',group:old?'sort':d.group||null,week:new Map(d.week||[]),imported:items.length?items:null,singles:new Set(d.singles.map(i=>items[i]).filter(Boolean))});
 if(obFlow.step==='starters'&&obSkipsStarters())obFlow.step=obOwn()?'week':obSplit()?'groups':'which';/* left on a step it no longer needs */
 }catch(_){resetObFlow();clearObDraft()}
}
// v948 (O28): "k of N" on every step after the first question; each step is one Back press on the phone. obSteps() has the steps of the way she chose.
const SETUP_STEPS=['ask','import','groups','themes','which','starters','week'];
function obShowStep(step){obFlow.step=step;renderOnboardingWelcome();document.getElementById('onboardingTitle')?.focus({preventScroll:true});window.scrollTo(0,0)}
function obGo(step){
 const from=obFlow.step,push=()=>{if(window.history.state?.mealRotationSetup!==from)window.history.replaceState({...window.history.state,mealRotationSetup:from},'');/* reopened mid-setup: Back still finds the step before */window.history.pushState({...window.history.state,mealRotationSetup:step,mealRotationSetupDepth:(window.history.state?.mealRotationSetupDepth||0)+1},'')};
 if(groupHistoryClosing)groupHistorySettled.then(push);else push(); // a pop-up that just closed takes back its own step first
 obShowStep(step);
}
function obBack(step){if(window.history.state?.mealRotationSetupDepth&&window.history.state.mealRotationSetup===obFlow.step&&!groupHistoryClosing)window.history.back();else obShowStep(step)}
// Finishing takes the setup steps out of the phone's Back history, so Back never lands on a finished setup.
let obLeft=null;
function obLeaveHistory(){const depth=window.history.state?.mealRotationSetupDepth||0;const clean=()=>{const {mealRotationSetup,mealRotationSetupDepth,...rest}=window.history.state||{};window.history.replaceState(rest,'')};return (depth?new Promise(done=>{obLeft=done;window.history.go(-depth)}):Promise.resolve()).then(clean)}
window.addEventListener('popstate',event=>{
 if(obLeft){const done=obLeft;obLeft=null;event.stopImmediatePropagation();done();return}
 if(groupDialogStack.length||groupHistoryClosing||!obFlow||!document.getElementById('onboardingWelcome'))return;
 event.stopImmediatePropagation();obFlow.returnDay=null;obShowStep(event.state?.mealRotationSetup||'welcome');
},true);
// Every import method, one tap each. Recipe file goes straight to the phone's file picker; the others open a window for just that method.
const SETUP_IMPORTS=[['website','Website link','<path d="M10 13a5 5 0 0 0 7.1 0l3-3a5 5 0 0 0-7.1-7.1l-1.7 1.7M14 11a5 5 0 0 0-7.1 0l-3 3a5 5 0 0 0 7.1 7.1l1.7-1.7"/>'],
 ['photo','Photo','<rect x="3" y="3" width="18" height="18" rx="2"/><circle cx="8.5" cy="8.5" r="1.5"/><path d="m21 15-5-5L5 21"/>'],
 ['text','Paste text','<rect x="8" y="2.5" width="8" height="4" rx="1"/><path d="M16 4.5h2a2 2 0 0 1 2 2V19.5a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6.5a2 2 0 0 1 2-2h2M8.5 12h7M8.5 16h5"/>'],
 ['file','Recipe file','<path d="M14 2.5H6a2 2 0 0 0-2 2v15a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-11zM14 2.5v6h6M12 18v-6M9 15l3 3 3-3"/>'],
 ['trello','Trello board','<rect x="3" y="3" width="18" height="18" rx="2"/><path d="M7.5 7.5h3v9h-3zM13.5 7.5h3v5h-3z"/>']];
function obImportRows(){const list=document.createElement('div');list.className='setup-import-list';for(const [method,label,art]of SETUP_IMPORTS){const b=document.createElement('button');b.type='button';b.className='setup-import-row';b.innerHTML='<svg viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'+art+'</svg>';const t=document.createElement('span');t.className='setup-import-text';t.textContent=label;if(method==='file'){const note=document.createElement('span');note.className='setup-import-note';note.textContent='RecipeSage, Paprika, Mela, MyCookBook, Trello, CSV, JSON, HTML or ZIP';t.append(note)}b.append(t);b.onclick=()=>method==='file'?obPickRecipeFile():openRecipeImportSourcePicker(method,true);list.append(b)}return list}
function obPickRecipeFile(){
 const input=document.createElement('input');input.type='file';input.accept=RECIPE_FILE_ACCEPT;
 input.onchange=async()=>{
  const file=input.files?.[0],flow=obFlow;if(!file)return;
  const card=document.getElementById('onboardingWelcome'),status=document.getElementById('onboardingStatus'),buttons=[...card?.querySelectorAll('.setup-import-row,.onboarding-nav button')||[]];
  if(status)status.textContent='Reading recipes…';for(const b of buttons)b.disabled=true;
  try{const items=await recipeImportReadFile(file);if(obFlow!==flow||flow?.step!=='import')return;if(!items.length)throw Error('No recipes were found in that file.');await reviewRecipeImportItems(items,file.name)}
  catch(error){if(status?.isConnected)status.textContent=error.message||'That file could not be read. Nothing was added.'}
  finally{for(const b of buttons)b.disabled=false}
 };
 input.click();
}
// The groups on the calendar that still need recipes, in week order, with the starters that fit. A typed group borrows starters whose name fits it.
function obStarterGroups(){
 const themes=obSetupThemes(),picks=obPicks(),nights=new Map(),items=obFlow.imported||[],plan=items.length?setupImportPlan():null,have=new Map(),taken=new Set(items.map(r=>String(r.name||'').trim().toLowerCase()));
 if(obOwn())return Object.entries(SETUP_STARTERS).map(([kind,list])=>({name:'Dinners',label:kind==='Dinners'?'Other dinners':kind,days:[],have:0,recipes:list.filter(r=>!taken.has(r[0].toLowerCase())).map(recipe=>({recipe,key:'Dinners|'+recipe[0],on:obFlow.starters.get('Dinners|'+recipe[0])===true}))})).filter(g=>g.recipes.length);/* every starter, none ticked */
 for(const day of obCook()){const on=themes.filter(t=>picks.get(t)===day);if(!on.length||!obSplit()&&obFlow.withDinners?.has(day))on.push('Dinners');for(const name of on)nights.set(name,[...(nights.get(name)||[]),day])}
 for(const name of themes)if(!nights.has(name))nights.set(name,[]);
 const enough=obHasEnough();if(plan)for(const r of items){const g=plan.groupFor(r);if(g.cat&&!g.notInRotation)have.set(g.cat,(have.get(g.cat)||0)+1)}
 const groups=[...nights].map(([name,days])=>({name,days,have:have.get(name)||0,aim:Math.max(3,days.length),recipes:[]})).filter(g=>enough?g.have<g.days.length||[...obFlow.starters].some(([key,on])=>on&&key.startsWith(g.name+'|')):g.have<g.aim&&(g.days.length||!g.have));
 const free=r=>!taken.has(r[0].toLowerCase()),take=(g,list)=>{for(const r of list){taken.add(r[0].toLowerCase());g.recipes.push(r)}};
 const kinds=g=>(obFlow.combined.get(g.name)?.parts||[g.name]).filter(n=>Object.hasOwn(SETUP_STARTERS,n));
 if(obSplit()){/* a mix for every group: one of each kind of meal in turn */const mix=[];for(let i=0;i<9;i++)for(const [kind,list]of Object.entries(SETUP_STARTERS).reverse())if(kind!=='Leftovers'&&kind!=='Breakfast for dinner'&&list[i]&&free(list[i]))mix.push(list[i]);groups.forEach((g,i)=>take(g,[0,1,2].map(k=>mix[i+k*groups.length]).filter(Boolean)))}
 const picked=new Set(groups.flatMap(g=>g.name==='Dinners'?[]:kinds(g)).flatMap(kind=>SETUP_STARTERS[kind].map(r=>r[0])));for(const g of groups){const mood=SETUP_MOOD_STARTERS[g.name];if(mood)take(g,Object.values(SETUP_STARTERS).flat().filter(r=>free(r)&&mood.includes(r[0])&&!picked.has(r[0])))}/* a mood group goes before plain Dinners, but leaves tacos to Tacos */
 for(const g of groups)for(const kind of kinds(g))take(g,SETUP_STARTERS[kind].filter(free));
 for(const g of obSplit()?[]:groups)if(!kinds(g).length){if(SETUP_MOODS.includes(g.name))continue;const words=groupMatchWords(g.name);take(g,Object.values(SETUP_STARTERS).flat().filter(r=>free(r)&&groupMatchScore({name:r[0],ingredients:[]},words)>=3).slice(0,3))}
 for(const g of groups){const ticked=g.have?Math.max(0,g.days.length-g.have):g.recipes.length;/* none of their own yet: all ticked, so the weeks differ */g.recipes=g.recipes.map((r,i)=>({recipe:r,key:g.name+'|'+r[0],on:obFlow.starters.get(g.name+'|'+r[0])??i<ticked}))}
 return groups;
}
function setupCommitStarters(groups){
 const labels=new Map(),ids=[];
 for(const g of groups)for(const {recipe,on}of g.recipes){if(!on)continue;const [name,servings,prep,cook,ingredients,steps]=recipe;
  const base=recipeImportMealBase({name,servings,prepTime:prep,cookTime:cook,recipeIngredient:ingredients.split('|').filter(Boolean),recipeInstructions:steps.split('|')},'',labels,true);
  const meal={...base,id:id++,cat:g.name,linkGroup:''};meals.push(meal);ids.push(meal.id)}
 return ids;
}
// One tap picks one: a round button, the choice and a quiet line under it. Nothing is picked until the person taps (rule 49), except Yes on setup's first question.
function obChoices(label,options,value,choose,headed=false){
 const box=document.createElement('div');box.className='setup-other-nights'+(headed?'':' setup-ask');box.setAttribute('role','radiogroup');box.setAttribute('aria-label',label);if(headed){const head=document.createElement('p');head.className='group-ideas-kind';head.textContent=label;box.append(head)}
 for(const [id,text,note]of options){const b=document.createElement('button'),chosen=value===id;b.type='button';b.className='recipe-bulk-choice setup-pick'+(chosen?' is-current':'');b.setAttribute('role','radio');b.setAttribute('aria-checked',String(chosen));const dot=document.createElement('span');dot.className='setup-pick-dot';const t=document.createElement('span');t.textContent=text;if(note){const small=document.createElement('small');small.textContent=note;t.append(small)}b.append(dot,t);b.onclick=()=>choose(id);box.append(b)}
 return box;
}
function obNeed(){const need=document.createElement('p');need.id='onboardingStatus';need.className='onboarding-status onboarding-need';need.setAttribute('role','alert');return need}
// v982 (her first new tester, 2026-12-25): the nights start with none picked. All seven used to start on, and she turned every one off thinking she was picking them.
function obNightTiles(nights,changed){
  const days=orderedDays(),every=days.every(d=>nights.has(d)),r=obDayRow(days,d=>nights.has(d),d=>{nights.has(d)?nights.delete(d):nights.add(d);changed()});r.classList.add('onboarding-cook-days');
   const all=document.createElement('button');all.type='button';all.className='example-night-chip onboarding-every-night';all.textContent='Every night';all.setAttribute('aria-pressed',String(every));all.onclick=()=>{for(const d of days)every?nights.delete(d):nights.add(d);changed()};
   // Her pick 2026-12-25: a check box under each day; the whole tile is one button, so the day and its box do the same thing.
   r.append(all);r.querySelectorAll('.example-night-chip').forEach((b,i)=>{const on=b.getAttribute('aria-pressed')==='true';if(on&&b!==all)b.style.background=colorForDay(days[i]);b.insertAdjacentHTML('beforeend','<svg viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="3" width="18" height="18" rx="3" fill="#fff"/>'+(on?'<path d="m7 12 3 3 7-7"/>':'')+'</svg>')});
  return r;
}
function obDayRow(days,isOn,toggle,isOff=()=>false,label=day=>day){const row=document.createElement('div');row.className='example-night-days onboarding-days';for(const day of days){const b=document.createElement('button');b.type='button';b.className='example-night-chip';b.textContent=day.slice(0,3);b.setAttribute('aria-label',label(day));b.setAttribute('aria-pressed',String(isOn(day)));b.disabled=isOff(day);b.onclick=()=>toggle(day);row.append(b)}return row}
function obPick(title,value,options,onSelect){
 // v546: one-tap picker; tapping the current choice just closes it.
 const d=recipeBulkDialog(title,null,true),list=document.createElement('div');list.className='recipe-bulk-choice-list';
 for(const [key,text]of options){const b=document.createElement('button');b.type='button';b.className='recipe-bulk-choice setup-pick'+(key===value?' is-current':'');b.setAttribute('aria-pressed',String(key===value));const dot=document.createElement('span');dot.className='setup-pick-dot';const t=document.createElement('span');t.textContent=text;b.append(dot,t);b.onclick=()=>{d.close();if(key!==value)onSelect(key)};list.append(b)}
 d.panel.append(list);
}
// v556 (her 2026-12-01 design): import comes before choosing groups. Her own tags/lists drive the groups: ticked tags become
// weekly groups; Breakfast and Lunch always exist (weekly, no night); non-dinner tags with 3+ recipes become Other groups
// (never on a night); untagged-for-a-group dinner recipes go into Dinners (their tags stay as labels); 'To Try' -> Not in
// rotation; meal-plan workflow lists are not groups; only recipes with no tags at all go to Unassigned.
const SETUP_WORKFLOW=/(?:^|\b)(?:this|next|last)\s+week'?s?\s+meal\s*plan|^meal\s*plans?$|^(?:want\s+)?to\s+(?:try|make|cook)$|^try(?:\s+(?:soon|next))?$|^wish\s*list$|^someday$/i;
const SETUP_TRY=/^(?:want\s+)?to\s+(?:try|make|cook)$|^try(?:\s+(?:soon|next))?$/i;
const SETUP_AUTO=[['Breakfast',/breakfast|brunch/i],['Lunch',/lunch/i],['Holiday',/holiday|christmas|thanksgiving|easter|hanukkah|halloween/i],['Desserts',/dessert|sweets?\b|cookie|cake|treat/i],['Sauces',/sauce|dressing|condiment|\bdips?\b|marinade|seasoning|accompaniment/i],['Sides',/\bsides?\b|side dish/i],['Breads',/bread|\brolls?\b|biscuit|muffin/i],['Snacks',/snack/i],['Appetizers',/appetizer|starter/i],['Drinks',/drink|beverage|smoothie|cocktail/i]];
const SETUP_ATTR=/allerg|friendly|quick|easy|healthy|cheat|splurge|favou?rite|kid|meatless|budget|freezer/i;
// v558 (her 2026-12-01 note): recipes not placed by a ticked or meal-type tag are sorted by their NAME (salads and baked potatoes
// to Sides, pancakes to Breakfast, cookies to Desserts...) before falling back to Dinners. A main-dish word keeps it a dinner.
const SETUP_MAIN=/\b(?:chicken|beef|steak|pork|ham|sausage|turkey|shrimp|salmon|fish|tuna|tofu|meatballs?|lamb|chili|tacos?|bur+itos?|ench[aei]l+adas?|lasagna|pasta|spag+h?et+i|casserole|soup|stew|curry|pizza)\b/i;
/* v1006: also surely a main dish by name; kept apart from SETUP_MAIN, which also reads tags */
const SETUP_MAIN_NAME=/\b(?:(?:ham|cheese)?burgers?|sandwich(?:es)?|wraps?|sloppy joes?|gyros?|fajitas?|quesadillas?|tostadas?|tamales?|stir[ -]?fry|meatloaf|(?:pot|chuck|rump|round|sunday) roast|roast(?:ed)? (?:duck|goose)|cabbage rolls|(?:spring|summer) rolls|pollo|chix|carne asada|birria|al pastor|french dip|clams|tortellini|stuffed shells|ribs|brisket|carnitas|crab|lobster|scallops|cod|tilapia|halibut|trout|catfish|noodles|ramen|ravioli|gnocchi|lo mein|chow mein|pad thai|fettuc+ine|linguine|penne|ziti|alfredo|carbonara|stroganoff|goulash|jambalaya|gumbo|chowder|pot pies?|shepherd'?s pie|cottage pie|hot ?dogs?|corn ?dogs?|bratwursts?|brats|kebabs?|kabobs?|teriyaki|eggplant parm\w*|parmigiana|schnitzel|bowls?|falafel|dumplings|potstickers|egg rolls)\b/i;
/* could be either: stays in the list */
const SETUP_MAYBE=/\b(?:stuffed|loaded|fried rice|risotto|rice (?:and|&) beans|beans (?:and|&) rice|cobb|chef'?s?|nicoise|black beans?|mac(?:aroni)? (?:and|&|n) cheese)\b/i;
const SETUP_NAME=[['Breakfast',/\b(?:breakfast|brunch|pancakes?|waffles?|french toast|omelett?es?|frittatas?|quiche|granola|oatmeal|overnight oats|crepes?|cinnamon rolls?|scones?|hash browns?|egg (?:bake|muffins?|cups?)|scrambled eggs|biscuits and gravy)\b/i],
 ['Desserts',/\b(?:cookies?|brownies?|blondies?|cupcakes?|cheesecakes?|cakes?|cobbler|crisp|crumble|pudding|fudge|ice cream|frosting|truffles?|pies?|tarts?|dessert)\b/i,/\b(?:crab|fish|potato|rice|pot|shepherd'?s|cottage|pizza|tamale|chicken|beef|salmon)\s+(?:cakes?|pies?)\b/i],
 ['Sauces',/\b(?:sauce|dressing|vinaigrette|dip|salsa|gravy|pesto|marinade|seasoning|rub|aioli)s?$/i,/\bwith\b|\bfrench dip\b|(?:\band\b|&) gravy$|\bin\b.*\bsauce$/i],/* 'Meatballs with gravy' is a dinner */
 ['Breads',/\b(?:bread|rolls?|biscuits?|cornbread|focaccia|buns?|(?:corn|flour) tortillas)$/i,/\bwith\b|\b(?:cabbage|egg|spring|summer|sushi) rolls?$/i],
 ['Drinks',/\b(?:smoothies?|lemonade|punch|cocktails?|latte|iced tea|hot chocolate)\b/i],
 ['Sides',/\b(?:salads?|slaw|coleslaw|potato(?:es)?|fries|rice|pilaf|vegetables|veggies|broccoli|green beans|asparagus|brus+el'?s? sprouts|carrots|zuc+h?in+is?|squash|corn|cauliflower|beans|peas|spinach|kale|bok choy|artichokes?|brocc?ol+i|cabbage|mushrooms|beets|yams|quinoa|couscous|stuffing|tater tots|onion rings|side)\b/i,{test:n=>SETUP_MAIN.test(n)||SETUP_MAIN_NAME.test(n)||SETUP_MAYBE.test(n)}]];
function setupNameGroup(name){const n=String(name||'').replace(/\u2019/g,"'");for(const [cat,re,not]of SETUP_NAME)if(re.test(cat==='Sides'?n.split(/\s(?:with\s|w\/)/i)[0]:n)&&!(not&&not.test(n)))return cat;return ''}/* 'Roast with vegetables' is a dinner: only the part before 'with' says side */
// v953 (her note 2026-12-24 1:14 PM): only main-meal groups start ticked, one for each cooking night. Foods that go beside a meal, shopping
// words and occasions stay in the list, unticked. A plain 'Dinner' or 'Main dish' tag is the Dinners group itself, so it is not offered again.
const SETUP_BESIDE=/^(?:veg(?:gies?|etables?)?|potato(?:es)?|rice|grains?|beans?|fruits?)$/i,SETUP_NOT_MEAL=/^(?:dairy|household|produce|pantry|bakery|frozen|meat|groceries|spices?|other|misc(?:ellaneous)?|weekend|weeknights?|company|guests?|entertaining|occasions?)$/i,SETUP_PLAIN=/^(?:dinners?|suppers?|mains?|main (?:dish(?:es)?|courses?|meals?)|entr[eé]es?)$/i;
/* v1006 (her rule 2026-12-25 9:39 PM: a meal the app is sure of always goes before one it is not sure of). 'main' = surely a main dish, 'side' = an obvious side,
   'unsure' = could be anything. Tags first, then the name, then meat or fish in the ingredients. */
const SETUP_MEAT=/\b(?:chicken|beef|steak|pork|ham|sausage|turkey|shrimp|salmon|fish|tuna|cod|tilapia|tofu|lamb|meatballs?)\b(?!\s*(?:broth|stock|bouillon|base|sauce|seasoning|flavou?r|gravy|soup))/i;
function dinnerRole(name,tags=[],ingredients=[]){
 const n=String(name||'').replace(/\u2019/g,"'"),group=setupNameGroup(n);tags=tags.map(t=>String(t).trim()).filter(Boolean);
 if(group==='Sides'||tags.some(t=>/\bsides?\b/i.test(t)))return 'side';if(group)return 'unsure';
 if(/\bcasserole\b/i.test(n)&&/\b(?:green bean|sweet potato|potato|corn|squash|hash ?brown|broccoli)s?\b/i.test(n)&&!SETUP_MEAT.test(n))return 'unsure';
 if(SETUP_MAIN.test(n)||SETUP_MAIN_NAME.test(n)||tags.some(t=>SETUP_PLAIN.test(t)||setupMainTag(t)))return 'main';
 return (Array.isArray(ingredients)?ingredients:[]).some(x=>SETUP_MEAT.test(typeof x==='string'?x:x?.name||x?.text||''))?'main':'unsure';
}
function setupRole(r){return dinnerRole(r.name,recipeImportTags(r),recipeImportIngredients(r))}
/* Meals already in the app. One the person chose for dinner themselves is always sure: any while the app plans the weeks, one in a group of their own, pinned or cooked. */
function mealDinnerRole(m){return appPlansMeals()||m.cat!=='Dinners'||m.upNextStar===true||m.lastCooked?'main':dinnerRole(m.name,m.labels||[],m.ingredients)}
function setupMainTag(tag){return SETUP_MAIN.test(tag)||SETUP_THEMES.some(t=>tag.toLowerCase().startsWith(t.toLowerCase()))}
function obMealTags(){const fits=setupTagCandidates().filter(({tag,count})=>count>=3&&!SETUP_ATTR.test(tag)&&!SETUP_BESIDE.test(tag)&&!SETUP_NOT_MEAL.test(tag));return [...fits.filter(x=>setupMainTag(x.tag)),...fits.filter(x=>!setupMainTag(x.tag))].map(x=>x.tag)}
function obPresetGroups(){obFlow.tags=new Set(obMealTags().slice(0,obCook().length))}
function setupAuto(tag){const hit=SETUP_AUTO.find(([,re])=>re.test(tag));return hit?hit[0]:''}
function setupWorkTags(r){return recipeImportTags(r).map(t=>String(t).trim()).filter(t=>t&&!SETUP_WORKFLOW.test(t))}
function setupTagCandidates(){const counts=new Map();for(const r of obFlow.imported||[])for(const t of new Set(setupWorkTags(r)))if(!setupAuto(t)&&!SETUP_PLAIN.test(t))counts.set(t,(counts.get(t)||0)+1);return [...counts].sort((a,b)=>b[1]-a[1]||a[0].localeCompare(b[0])).map(([tag,count])=>({tag,count}))}
function obTickedGroups(){const order=setupTagCandidates().map(x=>x.tag);return [...order.filter(t=>obFlow.tags.has(t)),...[...SETUP_MOODS,...SETUP_THEMES].filter(t=>obFlow.themes.has(t)&&!obFlow.tags.has(t)),...obFlow.own]}
function obSetupThemes(){return obOwn()||obSplit()?[...obPicks().keys()]:[...new Set(obTickedGroups().map(obGroupFor))]}
// v955 (her idea 2026-12-24 1:24 PM): with more kinds of meals than cooking nights, setup suggests combining two that go together into one group.
// obFlow.combined: new name -> {parts, added (parts that were not ticked before)}. Recipes keep their own tags; only the group they go into changes.
function obGroupFor(name){for(const [whole,c]of obFlow.combined)if(c.parts.includes(name))return whole;return name}
const SETUP_KINDS=[['soup',/^(?:soups?|stews?|chilis?|chowders?)\b/i],['slow',/^(?:slow[ -]?cook|crock)/i],['pasta',/pasta|italian|noodle/i],['pizza',/pizza/i],['tacos',/taco|mexican|burrito/i],['bowls',/bowls?\b/i],['stirfry',/stir[ -]?fr/i],['curry',/curr(?:y|ies)|indian/i],['asian',/asian|chinese|thai|korean|japanese/i],['casserole',/casserole|hotdish/i],['burgers',/burger/i],['sandwiches',/sandwich|wraps?\b/i],['salads',/^salads?\b/i],['grill',/grill|bbq|barbecue/i],['sheet',/sheet[ -]?pan/i],['fish',/fish|seafood|salmon|shrimp/i],['meatless',/meatless|vegetarian|vegan/i],['chicken',/chicken|poultry/i],['beef',/beef|steak/i],['pork',/pork|ham\b/i]];
const SETUP_PAIRS=[['soup','slow'],['pasta','casserole'],['tacos','bowls'],['asian','stirfry'],['burgers','sandwiches'],['pasta','pizza'],['soup','salads'],['asian','curry'],['grill','burgers'],['chicken','sheet'],['beef','pork'],['soup','sandwiches'],['stirfry','curry'],['stirfry','bowls'],['sheet','casserole'],['salads','sandwiches'],['chicken','casserole'],['chicken','grill'],['beef','slow'],['pork','slow'],['fish','sheet'],['curry','bowls'],['fish','meatless'],['chicken','beef'],['chicken','pork']];
function obKind(name){return SETUP_KINDS.find(([,re])=>re.test(name))?.[0]||''}
function obCombineIdeas(){
 const nights=orderedDays().filter(d=>obFlow.nights.has(d)).length,joined=new Set([...obFlow.combined.values()].flatMap(c=>c.parts)),counts=new Map(setupTagCandidates().map(x=>[x.tag,x.count]));
 const ticked=obTickedGroups().filter(t=>!joined.has(t)),more=[...counts].filter(([t,n])=>n>=3&&!ticked.includes(t)&&!joined.has(t)&&!SETUP_ATTR.test(t)).map(([t])=>t);
 const open=[...ticked,...more].filter(t=>obKind(t));if(ticked.length+more.filter(t=>obKind(t)).length+obFlow.combined.size<=nights)return [];
 const ideas=[];for(const [i,[x,y]]of SETUP_PAIRS.entries())for(const a of open.filter(t=>obKind(t)===x))for(const b of open.filter(t=>obKind(t)===y))if(obFlow.picks.has(a)||obFlow.picks.has(b))ideas.push({parts:[a,b],size:(counts.get(a)||0)+(counts.get(b)||0),i});
 ideas.sort((a,b)=>b.size-a.size||a.i-b.i);const used=new Set(),best=[];for(const idea of ideas)if(best.length<3&&!idea.parts.some(p=>used.has(p))){idea.parts.forEach(p=>used.add(p));best.push(idea.parts)}
 return best;
}
function obCombine(parts,name){
 const both=parts.every(p=>obFlow.picks.has(p)),added=parts.filter(p=>!obTickedGroups().includes(p)),day=obFlow.picks.get(parts[0])||obFlow.picks.get(parts[1]);
 for(const p of added)obFlow.tags.add(p);
 for(const p of parts){obFlow.picks.delete(p);obFlow.benched.delete(p);obFlow.autoSeen.delete(p)}
 obFlow.combined.set(name,{parts:[...parts],added});obFlow.touched=true;if(day)obFlow.picks.set(name,day);
 // Two groups that each had a night free one up: the next biggest kind of meal gets it.
 const next=both&&!obSetupThemes().some(t=>!obFlow.picks.has(t)&&!obFlow.benched.has(t))&&obMealTags().find(t=>!obFlow.tags.has(t));if(next){obFlow.tags.add(next);obFlow.combined.get(name).filled=next}
 obChooseNights();
}
function obSeparate(name){
 const c=obFlow.combined.get(name),day=obFlow.picks.get(name);if(!c)return;
 obFlow.combined.delete(name);obFlow.picks.delete(name);obFlow.benched.delete(name);obFlow.autoSeen.delete(name);for(const p of c.added)obFlow.tags.delete(p);if(c.filled&&obGroupFor(c.filled)===c.filled){obFlow.tags.delete(c.filled);obFlow.picks.delete(c.filled);obFlow.autoSeen.delete(c.filled)}
 const first=c.parts.find(p=>!c.added.includes(p));if(day&&first)obFlow.picks.set(first,day);obChooseNights();
}
function openObCombine(parts){
 const tail=/^(?:[A-Z]{2}|Asian|Chinese|Thai|Korean|Japanese|Mexican|Italian|Indian)/.test(parts[1])?parts[1]:parts[1].charAt(0).toLowerCase()+parts[1].slice(1);
 const d=recipeBulkDialog('Combine '+parts.join(' + '),null,true),field=document.createElement('input');field.type='text';field.className='setup-combine-name';field.value=parts[0]+' and '+tail;field.setAttribute('aria-label','New group name');
 const error=document.createElement('p');error.className='onboarding-status';error.setAttribute('role','alert');
 const save=()=>{const name=field.value.trim(),same=x=>x.toLocaleLowerCase()===name.toLocaleLowerCase();
  if(!name){error.textContent='Give the group a name.';return}
  if([...cats,'Dinners','Breakfast','Lunch','Sides',...SETUP_AUTO.map(x=>x[0]),...obTickedGroups(),...obFlow.combined.keys()].some(x=>same(x)&&!parts.includes(x))){error.textContent='Another group already has that name.';return}
  d.close();obCombine(parts,name);renderOnboardingWelcome()};
 field.onkeydown=e=>{if(e.key==='Enter'&&!e.isComposing){e.preventDefault();save()}};
 const actions=document.createElement('div');actions.className='meal-unified-actions';for(const [icon,label,run]of [['save','Combine groups',save],['cancel','Cancel',()=>d.close()]]){const b=document.createElement('button');b.type='button';setIconButton(b,icon,label);b.onclick=run;actions.append(b)}
 d.panel.append(field,error,actions);
}
function setupSetWeekly(name,use){const v=JSON.parse(window.localStorage.getItem(GROUP_ROTATION_KEY)||'{}');v[groupIdentity(name,true)]=use;window.localStorage.setItem(GROUP_ROTATION_KEY,JSON.stringify(v))}
function setupTakesImport(items){if(!obFlow||obFlow.step!=='import'||!isOnboardingZeroState())return false;items=items.map(setupSlimItem);obFlow.imported=[...(obFlow.imported||[]),...items];if(items.length===1)obFlow.singles.add(items[0]);renderOnboardingWelcome();return true}
// A group by mood takes the recipes with a tag like it; Easy also takes ones that take 30 minutes or less.
const SETUP_MOOD_TAGS={Easy:/\b(?:easy|quick|simple|fast|weeknights?)\b/i,Fun:/\bfun\b/i,'New meals':/\bnew\b/i,Favorites:/favou?rite/i,'Comfort food':/comfort/i,'Family recipes':/\b(?:family|grandma|grandpa|heirloom)/i};
function setupMood(r,moods,tags,tryIt){
 let mood=moods.find(m=>tags.some(t=>SETUP_MOOD_TAGS[m].test(t)))||(tryIt&&moods.includes('New meals')?'New meals':'');
 if(!mood&&moods.includes('Easy')){const base=recipeImportMealBase(r,'',new Map(),true),minutes=(Number(base.prep)||0)+(Number(base.cook)||0);if(minutes>0&&minutes<=30)mood='Easy'}
 return mood?{kind:'mood',mood,cat:obGroupFor(mood)}:{kind:'none'};
}
function setupImportPlan(){
 const sorts=!obOwn()&&!obSplit(),items=obFlow.imported||[],ticked=new Map(sorts?[...obFlow.tags].map(t=>[t.toLowerCase(),obGroupFor(t)]):[]),themes=sorts?[...SETUP_THEMES.filter(t=>obFlow.themes.has(t)),...obFlow.own]:[],moods=sorts?SETUP_MOODS.filter(t=>obFlow.themes.has(t)):[];
 const isTryIt=r=>recipeImportTags(r).some(t=>SETUP_TRY.test(String(t).trim()));
 const side=typeof builtinSidesGroup==='function'&&builtinSidesGroup()||'Sides';
 const first=r=>{const work=setupWorkTags(r),tick=work.find(t=>ticked.has(t.toLowerCase()));if(tick)return {kind:'tick',cat:ticked.get(tick.toLowerCase())};const auto=work.map(setupAuto).find(Boolean);if(auto)return {kind:'auto',cat:auto==='Sides'?side:auto};
  const theme=themes.find(t=>groupMatchScore({name:r.name,ingredients:[]},groupMatchWords(t))>=3);if(theme)return {kind:'tick',cat:obGroupFor(theme)};const named=setupNameGroup(r.name);return named?{kind:'name',cat:named==='Sides'?side:named}:work.some(t=>/^(?:veg|potato)/i.test(t)&&SETUP_BESIDE.test(t))&&!SETUP_MAIN.test(r.name)?{kind:'name',cat:side}:setupMood(r,moods,work,isTryIt(r))};
 const counts=new Map();for(const r of items){const f=first(r);if(f.kind==='auto'||f.kind==='name')counts.set(f.cat,(counts.get(f.cat)||0)+1)}
 // v558: Sides always exists (built in) and takes sides found by tag or name, like Breakfast and Lunch.
 const autoUse=new Set(['Breakfast','Lunch',side,...[...counts].filter(([,n])=>n>=3).map(([c])=>c)]);
 const untagged=!items.some(r=>recipeImportTags(r).length);const place=r=>{const tags=recipeImportTags(r).map(t=>String(t).trim()).filter(Boolean),isTry=tags.some(t=>SETUP_TRY.test(t)),f=first(r);
  if(f.kind==='tick')return {cat:f.cat,notInRotation:isTry};
  if(f.kind==='auto')return {cat:autoUse.has(f.cat)?f.cat:'',notInRotation:isTry};
  if(f.kind==='mood')return {cat:f.cat,notInRotation:isTry&&f.mood!=='New meals'};
  if(f.kind==='name'&&autoUse.has(f.cat))return {cat:f.cat,notInRotation:isTry};
  if(!sorts)return {cat:f.kind==='name'?'':'Dinners',notInRotation:isTry};/* v1003: with nothing to sort into, every recipe that is not a dessert, sauce or the like is a dinner */
  return {cat:tags.length||f.kind==='name'||untagged||obFlow.singles.has(r)?'Dinners':'',notInRotation:isTry}};/* v1006: a file with no tags at all has nothing to sort by, so its main dishes are Dinners instead of Unassigned *//* v948: a recipe added by itself goes to Dinners even with no tags */
 // Shared evenly: recipes of one kind are dealt out one after the other, so no group gets all the pasta; those still to try come last.
 const shared=new Map(),nameOf=r=>String(r.name||'').trim().toLowerCase();if(obSplit()){const names=obSetupThemes(),order=[...new Map(items.filter(r=>place(r).cat==='Dinners').map(r=>[nameOf(r),r])).values()].map(r=>({r,tried:!isTryIt(r),sure:setupRole(r)==='main',kind:obKind(String(r.name||''))||'~'})).sort((a,b)=>b.tried-a.tried||b.sure-a.sure||a.kind.localeCompare(b.kind));order.forEach(({r},i)=>shared.set(nameOf(r),names[i%names.length]))}
 const groupFor=r=>{const g=place(r);return g.cat==='Dinners'&&shared.has(nameOf(r))?{...g,cat:shared.get(nameOf(r))}:g};
 const uses=new Set(items.map(r=>groupFor(r).cat).filter(Boolean));
 return {groupFor,autoUse:[...autoUse].filter(c=>c==='Breakfast'||c==='Lunch'||c===side||uses.has(c)),needDinners:uses.has('Dinners'),side};
}
function setupDupKey(m){const norm=t=>String(t||'').toLowerCase().replace(/[^a-z0-9]+/g,' ').trim();return norm(m.name)+'|'+(m.ingredients||[]).map(x=>norm(typeof x==='string'?x:x?.name||x?.text)).filter(Boolean).sort().join(';')}
function setupCommitImport(groupFor){
 const dups=new Map(),canonicalLabels=new Map(allRecipeLabels().map(n=>[labelKey(n),n])),seen=new Set(meals.map(m=>String(m.importSourceId||'')).filter(Boolean)),ids=[];
 const sure=new Map((obFlow.imported||[]).map(r=>[r,setupRole(r)==='main']));/* sure main dishes first, so the first weeks use them */
 for(const r of [...sure.keys()].sort((a,b)=>sure.get(b)-sure.get(a))){const sourceId=recipeImportIdentity(r);if(sourceId&&seen.has(sourceId))continue;const base=recipeImportMealBase(r,sourceId,canonicalLabels,true),g=groupFor(r);
  // v559: an exact duplicate (same name and ingredients) is one recipe: same group -> skipped (its tags added); another group -> a shared copy there.
  const dupKey=setupDupKey(base),twin=dups.get(dupKey);
  if(twin){const merge=t=>{for(const l of base.labels||[])if(!(t.labels||[]).includes(l))t.labels=[...(t.labels||[]),l]};const copies=twin.linkGroup?meals.filter(x=>x.linkGroup===twin.linkGroup):[twin];copies.forEach(merge);if(sourceId)seen.add(sourceId);
   if(!g.cat||copies.some(x=>x.cat===g.cat))continue;if(!twin.cat){/* S302: it had no group, so it moves there; no copy stays in Unassigned */twin.cat=g.cat;if(g.notInRotation){twin.rotation=false;twin.keepAsIdea=true}else{twin.rotation=base.rotation;delete twin.keepAsIdea}continue}const link=twin.linkGroup||'linked-'+twin.id+'-'+Date.now();copies.forEach(x=>x.linkGroup=link);const copy={...twin,id:id++,cat:g.cat,linkGroup:link,ingredients:[...twin.ingredients],labels:[...(twin.labels||[])]};if(g.notInRotation){copy.rotation=false;copy.keepAsIdea=true}else{copy.rotation=twin.rotation;delete copy.keepAsIdea}meals.push(copy);ids.push(copy.id);continue}
  const meal={...base,id:id++,cat:g.cat,linkGroup:'',ingredients:[...base.ingredients]};if(!g.cat||g.notInRotation){meal.rotation=false;meal.keepAsIdea=true}meals.push(meal);ids.push(meal.id);if(sourceId)seen.add(sourceId);dups.set(dupKey,meal)}
 recipeLabelCatalog=[...canonicalLabels.values()];saveRecipeLabelCatalog();return ids;
}
function renderOnboardingWelcome(){
 if(!obFlow){resetObFlow();loadObDraft()}
 const list=document.getElementById('list');
 list.classList.remove('top-summary');list.replaceChildren();
 document.querySelectorAll('.add-meal-floating').forEach(button=>button.remove());
 topPanel.classList.add('hidden');
 const card=document.createElement('section');card.id='onboardingWelcome';card.className='onboarding-welcome onboarding-setup';
 card.setAttribute('aria-labelledby','onboardingTitle');
 const title=document.createElement('h1');title.id='onboardingTitle';title.className='onboarding-title';title.tabIndex=-1;
 if(!['welcome',...SETUP_STEPS].includes(obFlow.step))obFlow.step='ask';const steps=obSteps(),at=steps.indexOf(obFlow.step),paged=obFlow.step!=='welcome';if(paged)card.classList.add('onboarding-page');if(at>=0){const step=document.createElement('p');step.id='onboardingStep';step.className='onboarding-step';step.textContent='Step '+(at+1)+' of '+steps.length;title.setAttribute('aria-describedby','onboardingStep');const bar=document.createElement('div');bar.className='onboarding-progress';bar.setAttribute('aria-hidden','true');steps.forEach((_,i)=>{const part=document.createElement('span');if(i<=at)part.className='is-done';bar.append(part)});card.append(step,bar)}
 card.append(title);
 const days=orderedDays(),cook=obCook(),themes=obSetupThemes;
 if(obFlow.step==='welcome'){
  title.textContent='Dinner, planned for you.';
  const copy=document.createElement('p');copy.className='onboarding-copy';copy.textContent='Tell us about your week. The app plans your dinners and grocery list.';
  const actions=document.createElement('div');actions.className='onboarding-actions';
  const status=document.createElement('p');status.id='onboardingStatus';status.className='onboarding-status';status.setAttribute('role','status');
  const restore=obButton('Restore a backup','onboarding-link',()=>openBackupRestorePicker(error=>{status.textContent=error.message},isOnboardingZeroState));
  actions.append(obButton('Get started','onboarding-primary',()=>obGo('ask')),obButton('Try it with example recipes','onboarding-secondary',quickStartSampleWeek));
  const install=installFirstNote();card.append(copy,...(install?[install]:[]),actions,restore,status);
 }else if(obFlow.step==='ask'){
  title.textContent='Do you want us to plan your meals?';
  card.append(obChoices(title.textContent,[['yes','Yes, plan my week','You choose the nights you cook and the kinds of meals you like. We fill in each week, and you can change anything.'],['no','No, I’ll pick my own','Each week starts empty and you choose the meals. We still make your shopping list.']],obFlow.plan,value=>{obFlow.plan=value;renderOnboardingWelcome()}));
  const later=document.createElement('p');later.className='onboarding-copy setup-quiet';later.textContent='“Yes” is recommended for the easiest meal planning. You can change this later in Settings.';card.append(later);/* v1027 (her ask 2026-12-26 2:00 PM): Yes is chosen from the start */
  obNav(card,'Next',()=>obGo('import'),{back:()=>obBack('welcome')});
 }else if(obFlow.step==='groups'){
  // Her change 2026-12-25 8:26 PM: the cooking nights are picked right here instead of a count of groups.
  title.textContent='How should we group your meals?';
  card.append(obChoices(title.textContent,[['sort','Sort them into groups','Like Tacos on Tuesday or Easy on Friday.'],['split','Split them up for me','One group for each night you cook, with your recipes shared evenly.']],obFlow.group,value=>{obFlow.group=value;renderOnboardingWelcome()}));
  if(obFlow.group){
   const head=document.createElement('p');head.className='group-ideas-kind setup-nights-head';head.textContent='Which nights do you cook?';card.append(head,obNightTiles(obFlow.nights,renderOnboardingWelcome));
   if(obSplit()&&cook.length){const say=document.createElement('p');say.className='onboarding-copy setup-quiet';say.textContent=cook.length===1?'1 night, so 1 group: Group 1 on '+cook[0]+'. You can rename it any time.':cook.length+' nights, so '+cook.length+' groups: Group 1 on '+cook[0]+(cook.length===2?' and Group 2 on '+cook[1]:', Group 2 on '+cook[1]+' and so on')+'. You can rename them any time.';card.append(say)}
  }
  card.append(obNeed());
  if(obFlow.group&&obLeftoversAsk())card.append(obChoices('On the other nights',[[true,'Eat leftovers','Each cooking night makes enough to last until the next one.'],[false,'Plan nothing','']],obLeftovers(),value=>{obFlow.leftovers=value;renderOnboardingWelcome()},true));
  obNav(card,obSplit()&&!steps.includes('starters')?'Finish':'Next',()=>{
   const need=text=>{const s=document.getElementById('onboardingStatus');s.textContent=text;s.scrollIntoView({block:'nearest'})};
   if(!obFlow.group)return need('Select one of these first.');if(!cook.length)return need('Select at least one night first.');
   if(obSplit())return obSkipsStarters()?finishOnboardingSetup():obGo('starters');if(obFlow.imported?.length&&!obFlow.touched)obPresetGroups();obGo('themes');/* v953: ticked afresh for the nights now picked, until she ticks something herself */
  },{back:()=>obBack('import')});
 }else if(obFlow.step==='import'){
  title.textContent='Bring in your recipes';
  const n=(obFlow.imported||[]).length,copy=document.createElement('p');copy.className='onboarding-copy';
  copy.textContent=n?(testImportNote&&n===30?testImportNote.trim():testImportNote+n+(n===1?' recipe':' recipes')+' ready.')+' Add more, or tap Next.':'Tap a way to add recipes you already have. If you don’t have any, tap No recipes yet and we’ll give you some to start with.';
  card.append(copy);
  const one=(obFlow.imported||[]).filter(r=>obFlow.singles.has(r));
  if(one.length){const added=document.createElement('div');added.className='setup-added-list';for(const r of one){const row=document.createElement('div');row.className='setup-added-row';const name=document.createElement('span');name.textContent=r.name||'Imported recipe';const x=document.createElement('button');x.type='button';x.className='iconbtn setup-added-remove';setIconButton(x,'cancel','Remove '+name.textContent);x.onclick=()=>{obFlow.imported=obFlow.imported.filter(other=>other!==r);obFlow.singles.delete(r);renderOnboardingWelcome()};row.append(name,x);added.append(row)}card.append(added)}
  const status=document.createElement('p');status.id='onboardingStatus';status.className='onboarding-status';status.setAttribute('role','status');card.append(obImportRows(),status,obButton('Restore a backup','onboarding-link',()=>openBackupRestorePicker(error=>{status.textContent=error.message},isOnboardingZeroState)));/* v982: Settings is hidden during setup, so a saved backup can be brought in here too */
  obNav(card,n?'Next':'No recipes yet',()=>obGo(steps[1]),{back:()=>obBack('ask')});
 }else if(obFlow.step==='themes'){
  title.textContent='What kinds of groups?';
  const add=document.createElement('div');add.className='group-keep-add onboarding-own';const field=document.createElement('input');field.type='text';field.placeholder='Add your own…';field.setAttribute('aria-label','Add your own regular night');const plus=document.createElement('button');plus.type='button';plus.className='iconbtn';setIconButton(plus,'add','Add this night');
  const addOwn=()=>{const name=field.value.trim();const known=[...SETUP_MOODS,...SETUP_THEMES].find(x=>x.toLocaleLowerCase()===name.toLocaleLowerCase());if(known){obFlow.themes.add(known);renderOnboardingWelcome();return}/* v549: typing a listed theme just ticks it */if(!name||[...obFlow.own,...obFlow.combined.keys(),'Dinners'].some(x=>x.toLocaleLowerCase()===name.toLocaleLowerCase())){field.value='';return}obFlow.own.push(name);renderOnboardingWelcome()};
  plus.onclick=addOwn;field.onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();addOwn()}};add.append(field,plus);
  const list2=document.createElement('div');list2.className='recipe-bulk-choice-list onboarding-themes';
  const row=(name,checked,onchange)=>{const label=document.createElement('label');label.className='recipe-bulk-choice';const check=document.createElement('input');check.type='checkbox';check.className='check';check.checked=checked;check.onchange=()=>onchange(check.checked);const t=document.createElement('span');t.textContent=name;label.append(check,t);list2.append(label)};
  const joined=new Set([...obFlow.combined.values()].flatMap(c=>c.parts));for(const name of obFlow.combined.keys())row(name,true,()=>{obSeparate(name);renderOnboardingWelcome()});
  for(const name of obFlow.own.filter(x=>!joined.has(x)))row(name,true,on=>{if(!on){obFlow.own=obFlow.own.filter(x=>x!==name);obFlow.picks.delete(name);obFlow.autoSeen.delete(name);renderOnboardingWelcome()}});
  const cands=setupTagCandidates(),head=text=>{const h=document.createElement('p');h.className='group-ideas-kind';h.textContent=text;list2.append(h)};
  if(cands.length){head('From your recipes');for(const {tag,count}of cands.filter(c=>!joined.has(c.tag))){row(tag,obFlow.tags.has(tag),on=>{obFlow.touched=true;obFlow.benched.delete(tag);on?obFlow.tags.add(tag):(obFlow.tags.delete(tag),obFlow.picks.delete(tag),obFlow.autoSeen.delete(tag));renderOnboardingWelcome()});const c=document.createElement('span');c.className='setup-tag-count';c.textContent=count;list2.lastElementChild.append(c)}}
  for(const [heading,names]of [['By mood',SETUP_MOODS],['By kind of meal',SETUP_THEMES]]){head(heading);for(const name of names.filter(t=>!joined.has(t)&&!cands.some(c=>c.tag.toLowerCase().startsWith(t.toLowerCase().replace(/s$/,'')))))row(name,obFlow.themes.has(name),on=>{obFlow.touched=true;obFlow.benched.delete(name);on?obFlow.themes.add(name):(obFlow.themes.delete(name),obFlow.picks.delete(name),obFlow.autoSeen.delete(name));renderOnboardingWelcome()})}
  // v558: 'Choose for me' removed; with an import the biggest groups come ticked, with one line saying nothing is lost.
  {const note=document.createElement('p');note.className='onboarding-copy';note.textContent='There’s more than one way to sort. Mix any you like.'+(!cands.length?'':(obFlow.touched||!obFlow.tags.size?'':' We selected one for each night you cook.')+' Your other recipes still come in and keep their tags.');card.append(note)}
  card.append(add,list2);
  obNav(card,'Next',()=>{obChooseNights();obGo('which')},{back:()=>obBack('groups')});
 }else if(obFlow.step==='which'){
  // v546 (her design): the week as small day cards in the Meals page colors; tap a card to choose its group. One group per night;
  // a theme moved onto a taken night replaces it there, and a theme left without a night is listed above the cards.
  title.textContent='Schedule your groups';
  {const lead=document.createElement('p');lead.className='onboarding-copy';lead.textContent='Your week is already filled in. Tap Next to keep it, or tap a night to change it.';card.append(lead)}
  for(const [name,day]of [...obFlow.picks])if(!cook.includes(day)||!themes().includes(name))obFlow.picks.delete(name);
  obFlow.withDinners??=new Set();const onDay=day=>{const ts=themes().filter(t=>obFlow.picks.get(t)===day);return ts.length&&obFlow.withDinners.has(day)?[...ts,'Dinners']:ts};
  const loose=themes().filter(t=>!obFlow.picks.has(t));
  // v982: the nights come first; the two boxes below them are optional, and each closes with an x for the rest of setup (closing changes nothing else).
  const extras=[],shut=(id,name)=>{const x=document.createElement('button');x.type='button';x.className='onboarding-dismiss setup-box-close';x.setAttribute('aria-label','Close '+name);x.textContent='\u00d7';x.onclick=()=>{obFlow.closed.add(id);renderOnboardingWelcome();document.getElementById('onboardingTitle')?.focus({preventScroll:true})};return x};
  if(loose.length&&!obFlow.closed.has('loose')){const line=document.createElement('div');line.className='setup-loose';line.setAttribute('role','status');const lead=document.createElement('strong');lead.textContent='Not scheduled';const why=document.createElement('span');why.className='setup-loose-note';why.textContent='You’ll still have these. Tap one to add it to a night.';line.append(shut('loose','Not scheduled'),lead,why);loose.forEach((name,i)=>{const b=obButton(name,'setup-loose-name',()=>obPick(name,null,orderedDays().map(d=>[d,d]),day=>{obFlow.nights.add(day);obFlow.benched.delete(name);obFlow.picks.set(name,day);renderOnboardingWelcome()}));line.append(b)});extras.push(line)}
  const ideas=obFlow.closed.has('combine')?[]:obCombineIdeas();
  if(obFlow.combined.size){const box=document.createElement('div');box.className='setup-combine';
   for(const [name,c]of obFlow.combined){const row=document.createElement('div');row.className='setup-added-row';const t=document.createElement('span');t.textContent=name;const x=document.createElement('button');x.type='button';x.className='iconbtn setup-added-remove';setIconButton(x,'cancel','Separate '+c.parts.join(' and '));x.onclick=()=>{obSeparate(name);renderOnboardingWelcome()};row.append(t,x);box.append(row)}
   extras.push(box)}
  if(ideas.length){const box=document.createElement('div');box.className='setup-combine';const lead=document.createElement('strong');lead.textContent='Combine groups?';const why=document.createElement('span');why.className='setup-loose-note';why.textContent='You have more kinds of meals than nights. Two can share one group.';const chips=document.createElement('div');chips.className='setup-combine-chips';for(const parts of ideas)chips.append(obButton(parts.join(' + '),'setup-loose-name',()=>openObCombine(parts)));box.append(shut('combine','Combine groups'),lead,why,chips);extras.push(box)}
  const week=document.createElement('div');week.className='setup-week';
  for(const day of days){const cooks=obFlow.nights.has(day),group=cooks?(onDay(day).join(' · ')||'Dinners'):obLeftovers()?'Leftovers':'No dinner';
   const c=document.createElement('button');c.type='button';c.className='setup-day-card'+(cooks?'':' is-off');c.style.background=colorForDay(day);c.setAttribute('aria-label',day+': '+group);
   const dn=document.createElement('span');dn.className='setup-day-name';dn.textContent=day.slice(0,3).toUpperCase();const g=document.createElement('span');g.className='setup-day-group';g.textContent=group;c.append(dn,g);c.insertAdjacentHTML('beforeend','<svg class="setup-day-chevron" viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m6 9 6 6 6-6"/></svg>');
   c.onclick=()=>obPickDay(day);
   week.append(c)}
  card.append(week);
  if(extras.length){const head=document.createElement('p');head.className='group-ideas-kind setup-optional';head.textContent='Optional';card.append(head,...extras)}
  obNav(card,steps.includes('starters')?'Next':'Finish',()=>obSkipsStarters()?finishOnboardingSetup():obGo('starters'),{back:()=>obBack('themes')});
 }else if(obFlow.step==='starters'){
  // v948 (O28): the week starts filled. Groups that already have enough of the imported recipes are left out.
  const groups=obStarterGroups(),rows=groups.flatMap(g=>g.recipes),copy=document.createElement('p');copy.className='onboarding-copy';
  title.textContent=groups.length?'Start with a few recipes':'Your week is ready';
  if(obOwn()){title.textContent='Choose some recipes';copy.textContent=obFlow.imported?.length?'Select any you’d like to add to your own.':'Select any you’d like to cook. You can add your own later.'}
  else copy.textContent=!groups.length?'Your own recipes cover every night.':rows.some(r=>r.on)?'The checked ones will be added. Uncheck any you don’t want, then tap Finish.':'Select any you want to add, then tap Finish.';card.append(copy);
  if(rows.length){
   const bar=document.createElement('div');bar.className='setup-starter-bar';const all=document.createElement('button'),none=document.createElement('button');
   for(const [b,on,text]of [[all,true,'Select all recipes'],[none,false,'Deselect all recipes']]){b.type='button';b.className='iconbtn';b.innerHTML=grocerySelectionIcon(on,true);b.title=text;b.setAttribute('aria-label',text);b.onclick=()=>{for(const r of rows)obFlow.starters.set(r.key,on);renderOnboardingWelcome()}}
   bar.append(all,none);card.append(bar);
   const list=document.createElement('div');list.className='recipe-bulk-choice-list onboarding-themes setup-starters';
   for(const g of groups){const head=document.createElement('p');head.className='group-ideas-kind';head.textContent=(g.label||g.name)+(g.days.length?' · '+g.days.map(d=>d.slice(0,3)).join(', '):'');list.append(head);
    if(!g.recipes.length){const empty=document.createElement('p');empty.className='setup-starter-none';empty.textContent='No starter recipes for this one. Add your own after setup.';list.append(empty)}
    for(const r of g.recipes){const label=document.createElement('label');label.className='recipe-bulk-choice';const check=document.createElement('input');check.type='checkbox';check.className='check';check.checked=r.on;check.onchange=()=>{obFlow.starters.set(r.key,check.checked);saveObDraft()};const t=document.createElement('span');t.textContent=r.recipe[0];label.append(check,t);list.append(label)}}
   card.append(list);bindSelectAllState(all,none,()=>[...list.querySelectorAll('input')]);
  }else if(groups.length&&!obOwn()){copy.textContent='No starter recipes fit your groups. Add your own after setup.'}
  if(obOwn())obNav(card,'Next',()=>obGo('week'),{back:()=>obBack('import')});
  else obNav(card,'Finish',finishOnboardingSetup,{back:()=>obBack(obSplit()?'groups':'which')});
 }else if(obFlow.step==='week'){
  // The next seven days from today, so a setup on a Friday still has a whole week to fill.
  title.textContent='Pick your first week';const choices=obWeekChoices(),copy=document.createElement('p');copy.className='onboarding-copy';
  for(const [date,name]of [...obFlow.week])if(!choices.some(c=>c.name===name)||!obWeekDates().includes(date))obFlow.week.delete(date);
  copy.textContent=choices.length?'Tap a day to choose its meal. You can leave days empty and fill them in later.':'You haven’t chosen any recipes yet. Tap Back to choose some, or tap Finish and add your own later.';card.append(copy);
  if(choices.length){const week=document.createElement('div');week.className='setup-first-week';
   const plan0=mealPlans.find(x=>x.id===activePlanId),last=shiftPlanDate(cookingLocalDate(mealPlanWeekStart(plan0)),6),split=obWeekDates().at(-1)>last,part=text=>{const h=document.createElement('p');h.className='group-ideas-kind';h.textContent=text;week.append(h)};
   for(const date of obWeekDates()){if(split&&(!week.childElementCount||date===shiftPlanDate(last,1)))part(date>last?'Next week':'This week');const has=obFlow.week.get(date),row=document.createElement('div');row.className='plan-span-row';row.dataset.date=date;const name=document.createElement('button'),b=document.createElement('button');name.type=b.type='button';name.className='plan-span-name'+(has?'':' is-blank');name.textContent=has||'Choose a meal';name.setAttribute('aria-label',planDateLabel(date)+': '+name.textContent);b.className='iconbtn plan-ahead-chevron';setIconButton(b,has?'down':'add',(has?'Change the meal for ':'Choose a meal for ')+planDateLabel(date));name.onclick=b.onclick=()=>openObMealPicker(date,choices);row.append(planDayChip(date),name,b);week.append(row)}
   card.append(week)}
  obNav(card,'Finish',finishOnboardingSetup,{back:()=>obBack(steps[at-1])});
 }
 list.append(card);
 if(paged)card.style.minHeight='calc(100dvh - '+Math.round(card.getBoundingClientRect().top+window.scrollY+12)+'px)'; // the step fills the screen, with Back and Next at the bottom
 if(obFlow.step==='welcome')clearObDraft();else saveObDraft();
}
function obWeekDates(){const today=cookingLocalDate(new Date());return Array.from({length:7},(_,i)=>shiftPlanDate(today,i))}
// What can go on a day in the first week: her own dinners first, then the starters she ticked.
function obWeekChoices(){
 const items=obFlow.imported||[],plan=items.length?setupImportPlan():null,out=[],add=(name,note,hidden=false)=>{name=String(name||'').trim();if(name&&!out.some(c=>c.name.toLowerCase()===name.toLowerCase()))out.push({name,note,hidden})};
 const mine=items.map(r=>({r,cat:plan.groupFor(r).cat,role:setupRole(r)})),dinner=x=>x.cat==='Dinners'&&x.role!=='side';/* v1006: obvious sides, desserts and the like only show when searched for */
 for(const x of mine)if(dinner(x)&&x.role==='main')add(x.r.name,'');for(const g of obStarterGroups())for(const r of g.recipes)if(r.on)add(r.recipe[0],'');for(const x of mine)if(dinner(x)&&x.role!=='main')add(x.r.name,'');
 for(const x of mine)if(!dinner(x))add(x.r.name,x.cat==='Dinners'?plan.side:x.cat,true);return out;
}
function openObMealPicker(date,choices){
 const d=recipeBulkDialog(planDateLabel(date),null,true),has=obFlow.week.get(date),others=new Set([...obFlow.week].filter(([other])=>other!==date).map(([,name])=>name)),pick=name=>{name?obFlow.week.set(date,name):obFlow.week.delete(date);d.close();renderOnboardingWelcome();document.querySelector('.setup-first-week [data-date="'+date+'"] .plan-span-name')?.focus({preventScroll:true})};
 d.panel.classList.add('plan-ahead-dialog','plan-meal-picker','setup-meal-picker');const search=document.createElement('input');search.type='search';search.className='manual-grocery-field plan-ahead-search';search.placeholder='Search recipes';search.setAttribute('aria-label','Search recipes');search.enterKeyHint='done';const shown=choices.filter(c=>!c.hidden),usual=c=>!c.hidden||c.name===has||!shown.length;search.hidden=choices.length<9&&shown.length===choices.length;
 const results=document.createElement('div');results.className='plan-ahead-results';const ordered=[...choices.filter(c=>!others.has(c.name)),...choices.filter(c=>others.has(c.name))];/* meals already on another day come last */
 const row=(name,note,on,run)=>{const b=document.createElement('button');b.type='button';b.className='weekday-meal-choice serving-add-row plan-ahead-choice';const n=document.createElement('span');n.className='plan-ahead-choice-name';n.textContent=name;const g=document.createElement('small');g.className='serving-add-group';g.textContent=note;b.append(n,g);if(on)b.setAttribute('aria-current','true');b.onclick=run;results.append(b)};
 const draw=()=>{const text=search.value.trim().toLowerCase();results.replaceChildren();if(has&&!text)row('Leave this day empty','',false,()=>pick(''));for(const c of ordered)if(text?c.name.toLowerCase().includes(text):usual(c))row(c.name,c.name===has?'Chosen':others.has(c.name)?'On another day':c.note,c.name===has,()=>pick(c.name));if(!results.childElementCount){const none=document.createElement('p');none.className='muted';none.textContent='No recipes match.';results.append(none)}};
 search.oninput=draw;search.onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();search.blur()}};
 const actions=document.createElement('div');actions.className='meal-unified-actions';const cancel=document.createElement('button');cancel.type='button';setIconButton(cancel,'cancel','Cancel');cancel.onclick=()=>d.close();actions.append(cancel);d.panel.append(search,results,actions);draw();
}
// Turning on 'Plan my meals for me' when no day has a group yet (setup was answered with 'I'll pick my own'): ask for the nights first.
function openPlanNightsAsk(done){
 const groups=masterOrderedGroups([...cats]).filter(cat=>groupUsesRotation(cat)&&!usesForSides(cat)&&!/^(?:breakfast|lunch)$/i.test(cat)&&meals.some(m=>m.cat===cat&&!m.spiceMix&&!m.leftoversCard)),d=recipeBulkDialog(groups.length?'Which nights do you cook?':'Add some recipes first');
 const say=document.createElement('p');say.className='muted plan-nights-note';const actions=document.createElement('div');actions.className='meal-unified-actions';const cancel=document.createElement('button');cancel.type='button';setIconButton(cancel,'cancel','Cancel');cancel.onclick=()=>d.close();
 if(!groups.length){say.textContent='The app plans your weeks from your recipes. Add a few to a weekly meal group, then turn this on.';actions.append(cancel);d.panel.append(say,actions);return}
 say.textContent=groups.length===1?'Your meals will come from '+groups[0]+'. You can choose other groups for each day here in Settings.':'Each night gets one of your groups. You can change them here in Settings.';
 const nights=new Set(),tiles=document.createElement('div'),error=document.createElement('p'),save=document.createElement('button');error.className='recipe-bulk-error';error.setAttribute('role','status');save.type='button';setIconButton(save,'save','Plan my meals');
 const draw=()=>{const at=[...tiles.querySelectorAll('button')].indexOf(document.activeElement);tiles.replaceChildren(obNightTiles(nights,draw));tiles.querySelectorAll('button')[at]?.focus({preventScroll:true});if(nights.size)error.textContent=''};
 save.onclick=()=>{if(!nights.size){error.textContent='Select at least one night first.';return}
  const days=Object.fromEntries(orderedDays().filter(day=>nights.has(day)).map((day,i)=>[day,[groupIdentity(groups[i%groups.length],true)]]));
  try{setAppPlansMeals(true,days)}catch(e){error.textContent=e.message;return}d.close();const top=scrollY;renderTabs();renderList();scrollTo({top,behavior:'instant'});done?.()};
 actions.append(save,cancel);d.panel.append(tiles,say,error,actions);draw();
}
function obPickDay(day){
 // v558: a night can hold several groups (they take turns). Groups toggle (square boxes); Dinners, No dinner and Add a group… act and close.
 const d=recipeBulkDialog(day,null,true),list=document.createElement('div');list.className='recipe-bulk-choice-list';
 let first=null;/* v985 (her note 2026-12-25): what is picked when the window opens is listed first; rows then stay put while she taps */
 const draw=()=>{const rows=[];const cooks=obFlow.nights.has(day),names=obSetupThemes(),here=names.filter(t=>obFlow.picks.get(t)===day);
  const opt=(text,on,click,{multi=false,trail=''}={})=>{const b=document.createElement('button');b.type='button';b.className='recipe-bulk-choice setup-pick'+(multi?' setup-pick-multi':'')+(on?' is-current':'');b.setAttribute('aria-pressed',String(on));const dot=document.createElement('span');dot.className='setup-pick-dot';const t=document.createElement('span');t.textContent=text;b.append(dot,t);if(trail){const s=document.createElement('span');s.className='setup-pick-day';s.textContent=trail;b.append(s)}b.onclick=click;rows.push([text,on,b])};
  for(const name of names){const at=obFlow.picks.get(name),mine=cooks&&at===day;opt(name,mine,()=>{if(mine){obFlow.picks.delete(name);obFlow.benched.add(name)}else{obFlow.nights.add(day);obFlow.benched.delete(name);obFlow.picks.set(name,day)}renderOnboardingWelcome();draw()},{multi:true,trail:!mine&&at&&obFlow.nights.has(at)?at.slice(0,3):''})}
  // v559: Dinners is a box like the others, so it can share a night (e.g. Soups · Dinners). With nothing else ticked the night is Dinners.
  obFlow.withDinners??=new Set();if(!here.length)obFlow.withDinners.delete(day);
  opt('Dinners',cooks&&(!here.length||obFlow.withDinners.has(day)),()=>{obFlow.nights.add(day);if(here.length){obFlow.withDinners.has(day)?obFlow.withDinners.delete(day):obFlow.withDinners.add(day)}renderOnboardingWelcome();draw()},{multi:true});
  opt(obLeftovers()?leftoverChoiceLabel():'No dinner',!cooks,()=>{for(const n of here){obFlow.picks.delete(n);obFlow.benched.add(n)}obFlow.withDinners.delete(day);obFlow.nights.delete(day);d.close();renderOnboardingWelcome()});
  opt('Add a group…',false,()=>{d.close();obFlow.returnDay=day;obGo('themes')});
  first??=new Set(rows.flatMap((r,i)=>r[1]?[i]:[]));const top=list.scrollTop,part=lead=>rows.filter((r,i)=>first.has(i)===lead).map(r=>r[2]);list.replaceChildren(...part(true),...part(false));list.scrollTop=top};
 draw();d.panel.append(list,obButton('Done','onboarding-primary setup-pick-done',()=>d.close()));
}
function obChooseNights(){
 // v545: nights come pre-chosen (her design): keep nights already picked; Pizza on Friday and Leftovers on the last cooking night when free; the rest spread evenly.
 // v953: one group per night. Groups beyond the number of nights wait under 'Not scheduled' (they used to be piled onto the nights); she can still
 // put several on a night herself. A group she took off a night stays off.
 const themes=obSetupThemes(),isNew=themes.filter(t=>!obFlow.autoSeen.has(t));for(const t of themes)obFlow.autoSeen.add(t);
 // v554: came here from a day card's 'Add a group…': the first new group goes onto that day.
 const back=obFlow.returnDay;obFlow.returnDay=null;if(back&&isNew.length){obFlow.nights.add(back);obFlow.picks.set(isNew[0],back)}
 const cook=orderedDays().filter(d=>obFlow.nights.has(d));for(const [name,day]of [...obFlow.picks])if(!cook.includes(day)||!themes.includes(name))obFlow.picks.delete(name);
 const taken=day=>[...obFlow.picks.values()].includes(day),waiting=themes.filter(t=>!obFlow.picks.has(t)&&!obFlow.benched.has(t)&&!(t==='Leftovers'&&obLeftovers()));/* S270: with 'Eat leftovers' on the other nights, a cooking night is not suggested for the Leftovers group (it was cooked for the rest of the week) */
 const give=(name,day)=>{if(waiting.includes(name)&&day&&cook.includes(day)&&!taken(day))obFlow.picks.set(name,day)};
 give('Pizza','Friday');give('Leftovers',cook[cook.length-1]);
 const free=cook.filter(d=>!taken(d)),left=waiting.filter(t=>!obFlow.picks.has(t)),beside=t=>SETUP_BESIDE.test(t)||SETUP_NOT_MEAL.test(t);
 const next=[...left.filter(t=>!beside(t)),...left.filter(beside)].slice(0,free.length),turn=left.filter(t=>next.includes(t));
 turn.forEach((name,i)=>{const at=Math.min(free.length-1,Math.round((i+0.5)*free.length/turn.length-0.5)),day=free.slice(at).find(d=>!taken(d))||free.find(d=>!taken(d));if(day)obFlow.picks.set(name,day)});
}
let obFinishing=false;
async function finishOnboardingSetup(){
 if(obFinishing)return;obFinishing=true;try{await saveOnboardingSetup()}finally{obFinishing=false}
}
async function saveOnboardingSetup(){
 clearObDraft();/* the half-done copy makes room for the real one */if(!setupHasRoom()){const kept=saveObDraft();await showAppMessage('There isn’t enough room on this device to save '+(obFlow.imported?.length?'these '+obFlow.imported.length+' recipes':'your setup')+'. Nothing was saved, and nothing you had before was changed.'+(kept?' Your setup is still here.':' Keep this page open so you don’t lose your setup.')+(typeof TEST_PREFIX==='string'?' To start over with fewer recipes, tap Reset Test App.':' Other apps from the same web address share this room, such as Smorgas Chored and the test app.'));return}
 const starterGroups=obStarterGroups();let starterIds=[];
 const own=obOwn(),week=own?new Map(obFlow.week):new Map(),cook=obCook(),themes=obSetupThemes(),picks=new Map([...obPicks()].filter(([,d])=>cook.includes(d)));
 const plan=obFlow.imported?.length?setupImportPlan():null,autos=plan?plan.autoUse:['Breakfast','Lunch'];
 const withD=!obSplit()&&obFlow.withDinners||new Set(),taken=new Set(picks.values()),needDinners=own||cook.some(d=>!taken.has(d)||withD.has(d))||!!plan?.needDinners,names=[...themes,...(needDinners?['Dinners']:[]),...autos].filter((n,i,a)=>a.indexOf(n)===i);let importedIds=[],before=null;
 try{
  before=captureState();cats=[...cats,...names.filter(n=>!cats.includes(n))];for(const n of names)groupIdentity(n,true);
  const plan0=mealPlans.find(p=>p.id===activePlanId);
  for(const d of cook){const ts=themes.filter(t=>picks.get(t)===d);if(ts.length&&withD.has(d))ts.push('Dinners');weekdayCategories[d]=[ts[0]||'Dinners'];if(plan0){plan0.alternatingGroupsV1??={};for(const [k,s]of Object.entries(plan0.alternatingGroupsV1))if(s.day===d)delete plan0.alternatingGroupsV1[k];if(ts.length>1)plan0.alternatingGroupsV1[d]={day:d,groups:ts.map(t=>groupIdentity(t,true)),position:0}}}/* v558: shared nights take turns */
  if(plan0&&obLeftovers())plan0.leftoverDaysV1=weekdays.filter(d=>!cook.includes(d));/* v956 (O33) */
  for(const c of autos)if(c!=='Breakfast'&&c!=='Lunch'&&c!==plan.side)setupSetWeekly(c,false);
  if(plan)importedIds=setupCommitImport(plan.groupFor);
  starterIds=setupCommitStarters(starterGroups);
  if(own&&plan0){saveActiveMealPlan();for(const p of mealPlans)ownMealsStart(p);weekdayCategories=JSON.parse(JSON.stringify(plan0.weekdayCategories));weekdayMealOverrides={};
   const added=new Set([...importedIds,...starterIds]),start=cookingLocalDate(mealPlanWeekStart(plan0)),byName=name=>meals.find(m=>added.has(m.id)&&m.cat==='Dinners'&&m.name.trim().toLowerCase()===name.toLowerCase())||meals.find(m=>added.has(m.id)&&m.name.trim().toLowerCase()===name.toLowerCase());
   for(const [date,name]of week){const meal=byName(name),day=planWeekday(date);if(!meal)continue;if(date<=shiftPlanDate(start,6))plan0.occasionalMeals={...plan0.occasionalMeals,[day]:String(meal.id)};else savePendingSelection({planId:plan0.id,category:null,day,mealId:String(meal.id),occasional:true})}}
  saveActiveMealPlan();persist();snapshot(before);setSetupStage(own&&!week.size&&(importedIds.length||starterIds.length)?'done':'recipes');setTourOffer('pending');
 }catch(e){if(before)try{restoreState(JSON.parse(before));persist()}catch(_){}renderOnboardingWelcome();showAppMessage('Setup could not be saved. '+e.message);return}
 clearObDraft();await obLeaveHistory();
 resetObFlow();showTop=true;allMealsActive=false;groceryTabActive=false;aiTabActive=false;editId=null;render();
 if(importedIds.length||starterIds.length){try{const o=JSON.parse(window.localStorage.getItem(SETUP_KEY)||'{}');o.groceryNote='pending';window.localStorage.setItem(SETUP_KEY,JSON.stringify(o))}catch(_){}}
 if(importedIds.length){enrichImportedRecipes(importedIds);const loose=meals.filter(m=>importedIds.includes(m.id)&&!m.cat).length;aiToast('Imported '+importedIds.length+(importedIds.length===1?' recipe.':' recipes.')+(loose?' '+loose+(loose===1?' is':' are')+' in Unassigned meals.':''))}
 else if(!starterIds.length)requestAnimationFrame(()=>openSetupRecipes(names.includes('Dinners')?'Dinners':names[0]));
}
function openSetupRecipes(fallbackGroup){
 const d=recipeBulkDialog('Add your recipes',null,true);d.overlay.classList.add('setup-recipes-dialog');
 const actions=document.createElement('div');actions.className='onboarding-actions';
 actions.append(obButton('Import recipes','onboarding-primary',()=>{d.close();openRecipeImportSourcePicker()}),obButton('Create a recipe','onboarding-secondary',()=>{d.close();addRecipeToGroup(onboardingImportGroup()||fallbackGroup||'')}),obButton('Later','onboarding-link',()=>d.close()));
 d.panel.append(actions);
}
// v569: after a setup import, Groceries explains that staples were left off, until closed with × (then never again).
function appendSetupGroceryNote(parent){let v={};try{v=JSON.parse(window.localStorage.getItem(SETUP_KEY)||'{}')}catch(_){return}if(v.groceryNote!=='pending')return;
 const hint=document.createElement('aside');hint.className='onboarding-hint setup-grocery-note';const text=document.createElement('p');text.className='onboarding-hint-copy';text.setAttribute('role','status');text.textContent='Pantry staples like salt, oil and spices weren\u2019t added to your shopping list. To change which ingredients are added, tap a meal and choose Edit groceries.';
 const close=document.createElement('button');close.type='button';close.className='onboarding-dismiss';close.setAttribute('aria-label','Dismiss');close.textContent='\u00d7';close.onclick=()=>{try{const o=JSON.parse(window.localStorage.getItem(SETUP_KEY)||'{}');o.groceryNote='done';window.localStorage.setItem(SETUP_KEY,JSON.stringify(o))}catch(_){}hint.remove()};
 hint.append(text,close);parent.append(hint);
}
// v578: a Breakfast or Lunch group with 3+ recipes and no tab of that name offers the tab once (gone after used or closed).
function appendMealTabTip(parent,category,groupMeals){const name=String(category||'').trim(),key=name.toLowerCase();if(!/^(?:breakfast|lunch)$/.test(key)||!Array.isArray(groupMeals)||groupMeals.length<3)return;if(mealPlans.some(p=>String(p.name||'').trim().toLowerCase()===key))return;
 let seen={};try{seen=JSON.parse(window.localStorage.getItem('mealRotationTabTipsV1')||'{}')||{}}catch(_){}if(seen[key])return;const done=()=>{try{seen[key]=true;window.localStorage.setItem('mealRotationTabTipsV1',JSON.stringify(seen))}catch(_){}};
 const hint=document.createElement('aside');hint.className='onboarding-hint meal-tab-tip';const text=document.createElement('p');text.className='onboarding-hint-copy';text.textContent='Plan your '+(key==='lunch'?'lunches':'breakfasts')+' too?';
 const add=document.createElement('button');add.type='button';add.className='smallbtn meal-tab-tip-add';add.textContent='Add '+name;add.onclick=()=>{done();createMealPlan(name);{/* v579: tabs added here sit in meal order: Breakfast, Lunch, Dinner */const rank=p=>({breakfast:0,lunch:1,dinner:2})[String(p.name||'').trim().toLowerCase()],created=mealPlans.pop(),mine=rank(created),at=mealPlans.findIndex(p=>rank(p)!==undefined&&rank(p)>mine);mealPlans.splice(at<0?mealPlans.length:at,0,created)}for(const day of weekdays)weekdayCategories[day]=[category];saveActiveMealPlan();showTop=true;groceryTabActive=false;aiTabActive=false;allMealsActive=false;render()};
 const close=document.createElement('button');close.type='button';close.className='onboarding-dismiss';close.setAttribute('aria-label','Dismiss');close.textContent='\u00d7';close.onclick=()=>{done();hint.remove()};
 text.append(document.createElement('br'),add);hint.append(text,close);parent.append(hint);
}
function appendSetupBanner(parent){
 if(setupStage()!=='recipes'||allMealsActive||groceryTabActive||!showTop)return false;
 const hint=document.createElement('aside');hint.id='setupBanner';hint.className='onboarding-hint setup-banner';
 const text=document.createElement('p');text.className='onboarding-hint-copy';text.setAttribute('role','status');
 const ready=meals.some(m=>m.cat&&m.cat!=='Sides');
 text.textContent=ready?'Here’s your week. Your shopping list is ready.':'Add recipes to fill your week.';
 const go=obButton(ready?'See shopping list':'Import recipes','setup-banner-action',()=>{if(ready){setSetupStage('done');showTop=true;allMealsActive=false;aiTabActive=false;groceryTabActive=true;editId=null;render();window.scrollTo(0,0)}else openRecipeImportSourcePicker()});
 const close=document.createElement('button');close.type='button';close.className='onboarding-dismiss';close.setAttribute('aria-label','Dismiss');close.textContent='×';close.onclick=()=>{setSetupStage('done');render()/* S436: what waited behind this message, the page's video card, shows right away */};
 const body=document.createElement('div');body.className='setup-banner-body';body.append(text,go);hint.append(body,close);parent.append(hint);return true;
}
// v839 (O27): page tips. The x hides a tip everywhere at once; Help's first row brings the tips of the page she is on back (S387).
const PAGE_TIP_IDS={meals:['meals-rotation-tip','meals-pick-tip','meals-adjust-tip','side-mix-tip','other-mix-tip'],groups:['groups-sections-tip','groups-paused-tip'],notes:['groups-notes-tip'],groceries:['grocery-shop-ahead-tip','grocery-all-tip','grocery-import-tip']};
function pageTipHidden(id){return !!readHiddenTips()[id]}
function pageTipsAnyHidden(page){return page==='meals'&&typeof sideTipsAnyHidden==='function'&&sideTipsAnyHidden()||(PAGE_TIP_IDS[page]||[]).some(id=>pageTipHidden(id)&&id!==(appPlansMeals()?'meals-pick-tip':'meals-rotation-tip')&&(id!=='groups-paused-tip'||appPlansMeals()))}
/* S387: the tips that belong to the page she is on; '' where there are none (Menu, All recipes, Ask AI) */
function currentTipsPage(){return !showTop?({groups:'groups',notes:'notes'})[recipesTab()]||'':aiTabActive||allMealsActive?'':groceryTabActive?'groceries':'meals'}
function pageTip(id,lines,inCard=false){
 if(pageTipHidden(id))return null;
 const tip=document.createElement(inCard?'div':'aside');tip.className=inCard?'side-state-note page-tip':'onboarding-hint page-tip';tip.dataset.pageTip=id;
 const text=document.createElement(inCard?'span':'p');if(!inCard)text.className='onboarding-hint-copy';
 lines.forEach((line,i)=>{if(i)text.append(document.createElement('br'));for(const part of [].concat(line)){if(typeof part==='string'||part instanceof Node)text.append(part);else{/* v842: a section name looks like its heading */const s=document.createElement(part.bold?'b':'span');if(!part.bold)s.className='tip-section-name';s.textContent=part.bold||part.section;text.append(s)}}});
 const close=document.createElement('button');close.type='button';close.className=inCard?'side-state-note-close':'onboarding-dismiss';close.setAttribute('aria-label','Hide this tip');close.textContent='\u00d7';
 close.onclick=e=>{e.preventDefault();e.stopPropagation();const map=readHiddenTips();map[id]=true;writeHiddenTips(map);document.querySelectorAll('[data-page-tip="'+id+'"]').forEach(x=>x.remove())};
 tip.append(text,close);return tip;
}
/* S387 (her ask 2026-12-28 5:15 PM): the first row in Help instead of an (i) on every page; muted while no tip of this page is closed */
function pageTipsHelpRow(closeHelp){
 const page=currentTipsPage();if(!page)return null;
 const b=document.createElement('button');b.type='button';b.className='help-tour-row help-tips-row';b.innerHTML='<svg viewBox="0 0 24 24" aria-hidden="true">'+appIconSvg.tip+'</svg><span>Show tips for this page</span>';b.disabled=!pageTipsAnyHidden(page);b.onclick=()=>{closeHelp();showPageTips(page)};return b;
}
function showPageTips(page){const map=readHiddenTips();for(const id of PAGE_TIP_IDS[page]||[])delete map[id];writeHiddenTips(map);if(page==='meals'&&typeof setSideTipsHidden==='function')setSideTipsHidden(false);render();window.scrollTo(0,0);if(!document.querySelector('#list [data-page-tip]'))aiToast('Tips are back on.')/* the closed one shows somewhere else, like the + window */}
function appendMealsTip(list){if(!meals.some(m=>m.cat&&m.cat!=='Sides'))return;
 if(!appPlansMeals()){/* O38, S383 */const own=pageTip('meals-pick-tip',[['Tap an empty day to choose a meal.'],[{bold:'Tap a meal\u2019s name to open its recipe.'}]]);if(own)list.append(own);return}
 const tip=pageTip('meals-rotation-tip',[[{bold:'Tap a meal\u2019s name to open its recipe.'},' Tap its arrow to change it, scale it or add a side.'],'Tap a weekday on the left to change its groups.']);if(tip)list.append(tip)}
// v839 (O27), O36: the recipe page's tips. One at the top while the tools are closed, and one under Steps; split view has its own there.
// v925 (her mark-up 2026-12-22): Show tips also scrolls to the tip when it is out of sight. S387: it is in the recipe's three dots, there while a tip is closed.
const RECIPE_TIP_IDS=['recipe-top-tip','recipe-steps-tip','recipe-split-tip'];
function recipeTip(host,id,parts){
 const p=document.createElement('p');p.className='recipe-steps-tip';p.dataset.recipeTip=id;
 for(const part of parts)p.append(typeof part==='string'&&part.startsWith('*')?recipeTipIcon(part.slice(1)):part);
 dismissibleTip(host,p,id);host.querySelector(':scope>.tip-restore')?.remove();return p;
}
function recipeTipIcon(kind){const b=document.createElement('button');if(kind==='down')b.innerHTML='<svg viewBox="0 0 24 24"><path d="m6 9 6 6 6-6"/></svg>';else setRecipeToolbarIcon(b,kind,'');return tourIcon(kind==='down'?'the arrow':'the timer',b.querySelector('svg'))}
function recipeTipsHidden(view){return [...view.content.querySelectorAll('[data-recipe-tip]')].some(tip=>pageTipHidden(tip.dataset.recipeTip))}
function showRecipeTips(){
 const view=recipeViewer,map=readHiddenTips(),top=map['recipe-top-tip'];if(!view)return;for(const id of RECIPE_TIP_IDS)delete map[id];writeHiddenTips(map);
 view.content.querySelectorAll('[data-recipe-tip]').forEach(tip=>{tip.hidden=false});if(top)toggleRecipeHeaderCollapse(true);/* that tip is only there while the tools are closed */
 const p=view.content.querySelector('.recipe-section-head~.recipe-steps-tip'),pane=p?.parentElement;if(!pane)return;
 const r=p.getBoundingClientRect(),from=Math.max(view.close.parentElement.getBoundingClientRect().bottom,pane.getBoundingClientRect().top),to=Math.min(innerHeight,pane.getBoundingClientRect().bottom);if(r.top<from||r.bottom>to)p.scrollIntoView({block:'center',behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth'});
}
function appendRecipeTopTip(dest){if(appendRecipeVideoCard(dest))return;
 if(tourStaging||recipeViewer?.linkEdit)return;
 const host=document.createElement('div'),go=document.createElement('button');host.className='recipe-top-tip';go.type='button';go.className='recipe-tip-tour';go.textContent='Show me around';go.onclick=()=>startMealTour('recipe');
 dest.append(host);host.append(recipeTip(host,'recipe-top-tip',['Tap ','*down',' for split view and keeping your screen on, or ⋯ for Scale and more. ',go]));
}
function appendRecipeStepsTip(dest,timers=true){
 const head=dest.lastElementChild;if(tourStaging||!head||!head.classList.contains('recipe-section-head'))return;
 const p=recipeViewingMode()==='split'?recipeTip(head,'recipe-split-tip',['Drag the line to give either part more room. Wrong ingredients turning gray? Hold the step to choose the right ones.'])
  :recipeTip(head,'recipe-steps-tip',['Tap a step when it’s done.',...(timers?[' Tap ','*timer',' to start its timer.']:[])]);
 dest.append(p);
}
// v839 (O27), S405 (her yes 2026-12-30, after a friend lost every recipe): the first reminder to save a backup comes 2 days after the first recipes, then
// 30 days after the last backup or the last reminder (Smorgas Chored's rule, its js/backup.js). Never on top of another window.
// {first, saved, asked}: dates or missing; 'shown' is the one reminder of versions before S405 and counts as asked.
const BACKUP_FIRST_DAYS=2,BACKUP_EVERY_DAYS=30;
function backupNote(){try{const v=JSON.parse(window.localStorage.getItem(BACKUP_NUDGE_KEY)||'{}');return v&&typeof v==='object'&&!Array.isArray(v)?v:{}}catch(_){return {}}}
function noteBackup(patch){try{window.localStorage.setItem(BACKUP_NUDGE_KEY,JSON.stringify({...backupNote(),...patch}));return true}catch(_){return false}}
function backupDue(note,today){
 const date=v=>/^\d{4}-\d\d-\d\d$/.test(v||''),days=from=>Math.round((new Date(today+'T12:00:00')-new Date(from+'T12:00:00'))/864e5);
 const last=[note.saved,note.asked,note.shown].filter(date).sort().pop();
 return last?days(last)>=BACKUP_EVERY_DAYS:date(note.first)&&days(note.first)>=BACKUP_FIRST_DAYS;
}
function maybePromptBackup(now=new Date()){
 if(!showTop||editId!==null||recipeViewer||groceryTabActive||allMealsActive||aiTabActive||mealTour||document.hidden||document.querySelector('[role="dialog"],.modal-overlay,.recipe-timer-dialog,#settings.active'))return false;
 if(!meals.some(m=>m.cat))return false;
 const today=cookingLocalDate(now),note=backupNote();
 if(!note.first){noteBackup({first:today});return false}
 if(!backupDue(note,today)||!noteBackup({asked:today}))return false;/* asked only when that can be remembered, or it would ask every time */
 const d=recipeBulkDialog('Save a backup?',null,true);d.overlay.classList.add('backup-nudge-dialog');
 const copy=document.createElement('p');copy.className='onboarding-copy';copy.textContent='Your recipes are saved only in this phone’s browser. Clearing the browser’s data, or turning the browser off, can erase them all. A backup file keeps a copy.';
 const actions=document.createElement('div');actions.className='onboarding-actions';
 actions.append(obButton('Save backup','onboarding-primary',()=>{d.close();document.getElementById('saveBackupButton')?.click()}),obButton('Not now','onboarding-link',()=>d.close()));
 d.panel.append(copy,actions);return true;
}
// An installed app can stay open for days, so coming back to it asks too.
document.addEventListener('visibilitychange',()=>{if(!document.hidden)setTimeout(maybePromptBackup,1600)});
// S405: before setup, in Samsung's own browser (installed from it too): that browser is easy to turn off, and turning it off erases what it holds.
// S406 (her report 2026-12-30: the same friend set up in the browser, installed the app, and it started over): anywhere else that isn't the installed app, it
// says to install first. Half-done setup is kept (saveObDraft), but only in that browser, and an app can be installed from another one.
function installFirstNote(){
 const samsung=/SamsungBrowser/i.test(navigator.userAgent);if(!samsung&&(navigator.standalone===true||matchMedia('(display-mode: standalone)').matches))return null;
 const hint=document.createElement('aside');hint.className='onboarding-hint install-note';const body=document.createElement('div');body.className='onboarding-hint-copy';
 const text=document.createElement('p');text.textContent=!samsung?'Installing the app? Do that first, from your browser’s menu, and set it up there. What you set up here may not carry over.':'Your recipes are kept inside this browser. Turning it off or clearing its data can erase them, so keep it on, and save a backup first if you ever must. If you have Chrome, use that instead: copy the link, open it there, and install the app.';
 body.append(text);hint.append(body);if(!samsung)return hint;
 const copy=obButton('Copy link','onboarding-link',async()=>{copy.textContent=await copyAskAiText(appLink())?'Link copied':'Could not copy the link'});copy.setAttribute('aria-live','polite');
 body.append(copy);return hint;
}
// v963 (O34, her 'Build it' 2026-12-24 7:05 PM): the tour, five cards over the real pages. Next turns the page; nothing is saved or changed. The lit part is
// cut to what fits above the card, so the card never covers it or the bottom bar. Offered once after first-time setup, and always in Help.
const TOUR_OFFER_KEY='mealRotationTourOfferV1';
let mealTour=null;
function setTourOffer(value){try{window.localStorage.setItem(TOUR_OFFER_KEY,value)}catch(_){}}
function tourHasMeals(){return recipePlanEntries(activePlanId).some(entry=>entry.meal)}
function maybeOfferMealTour(){
 let pending=false;try{pending=window.localStorage.getItem(TOUR_OFFER_KEY)==='pending'}catch(_){}
 if(!pending||mealTour||!showTop||groceryTabActive||allMealsActive||aiTabActive||editId!==null||recipeViewer||document.querySelector('[role="dialog"],.modal-overlay,.recipe-timer-dialog')||!tourHasMeals())return false;
 setTourOffer('done');renderList({readOnly:true});/* S436: the page's video card stands ready behind the question, so it is there however it is closed, Back too */
 const d=recipeBulkDialog(appPlansMeals()?'Your week is ready':'You’re all set',null,true);d.overlay.classList.add('tour-offer-dialog');
 const copy=document.createElement('p');copy.className='onboarding-copy';copy.textContent='Want a quick look around? It’s five short cards.';
 const actions=document.createElement('div');actions.className='onboarding-actions';
 actions.append(obButton('Show me around','onboarding-primary',()=>{d.close();if(setupStage()==='recipes')setSetupStage('done');markPageVideoSeen('meals');startMealTour()}),obButton('Not now','onboarding-link',()=>d.close()));
 d.panel.append(copy,actions);return true;
}
const TOURS=[['look','A quick look around'],['picked','How your meals are picked'],['cards','What a meal card can do'],['recipe','Cooking from a recipe'],['groceries','Groceries'],['ai','Ask AI']];/* v965 (O35, her 'Build all four' 2026-12-24 7:44 PM): the list in Help; a page's own comes first, on Meals the quick look (v974, her check) */
function tourPage(page,week=0){
 showTop=page!=='groups';groceryTabActive=page==='grocery';allMealsActive=page==='all';aiTabActive=page==='ai';menuCat=null;activeTabMenuId=null;mealsEventsOpen=false;rotationWeekOffset=week;expandedPlanCards.clear();
 if(page==='groups'){setMasterCategoriesView(true);const group=mealTour?.group&&tourGroup();initializeMasterCategoryExpansion(group||undefined);if(group)masterSectionExpansion.set(group,{...masterSectionExpansion.get(group),rotation:true})}
 render();
}
function tourLabel(button){return (button.querySelector('span')?.textContent||button.getAttribute('aria-label')||button.textContent).trim()}
function tourButtons(root,...labels){return root?[...root.querySelectorAll('button')].filter(button=>labels.includes(tourLabel(button))):[]}
function tourCard(){
 const cards=[...document.querySelectorAll('#list .plan-meal-card')].filter(card=>card.querySelector('.meal-actions-toggle')&&!['','—'].includes(card.querySelector('.mealname')?.textContent.trim()||''));
 return cards.find(card=>tourButtons(card,'Edit recipe').length)||cards[0];
}
function tourMeal(){return recipePlanEntries(activePlanId).map(entry=>entry.meal).find(meal=>meal&&!meal.temporaryMeal&&!meal.leftoversCard&&meal.ingredients?.length)}
/* the group the cards talk about: one with a meal this week, the most recipes in line first */
function tourGroup(){if(!appPlansMeals())return masterOrderedGroups([...cats]).filter(cat=>meals.some(m=>m.cat===cat&&!m.spiceMix)).sort((a,b)=>Math.min(3,meals.filter(m=>m.cat===b).length)-Math.min(3,meals.filter(m=>m.cat===a).length))[0]||'';const count=cat=>regularsQueue(cat).length;return [...new Set(recipePlanEntries(activePlanId).filter(entry=>entry.meal&&entry.cat&&cats.includes(entry.cat)&&groupUsesRotation(entry.cat)).map(entry=>entry.cat))].filter(count).sort((a,b)=>Math.min(3,count(b))-Math.min(3,count(a)))[0]||''}
function tourGroupCard(){const group=tourGroup();return [...document.querySelectorAll('.master-category-card')].find(card=>card.dataset.category===group)}
function tourOpenCard(){const card=tourCard();if(card&&!card.classList.contains('plan-card-expanded')){expandedPlanCards.clear();expandedPlanCards.add(card.dataset.cardIdentity);renderList({readOnly:true})/* drawn open, so its Sides are filled in */}}
function tourOpenRow(){return tourGroupCard()?.querySelector('[data-meal-id]')}
function tourOpenRecipe(){const card=tourGroupCard();if(card&&!card.querySelector('.group-recipe-toggle[aria-expanded=true]'))card.querySelector('.group-recipe-toggle')?.click()}
/* A real pop-up (or Settings) opened, copied into the tour as a picture and closed again at once: it can't be tapped, and it adds no Back step. */
let tourStaging=false;
function tourPicture(open){
 const holder=document.createElement('div'),before=new Set(document.body.children);holder.className='meal-tour-picture';holder.inert=true;holder.setAttribute('aria-hidden','true');tourStaging=true;
 try{open();for(const node of [...document.body.children].filter(el=>!before.has(el)&&el.matches('[aria-modal=true]')||el.querySelector(':scope>[aria-modal=true]'))){
  const copy=node.cloneNode(true);copy.removeAttribute('aria-modal');copy.removeAttribute('role');copy.querySelectorAll('[aria-modal]').forEach(el=>el.removeAttribute('aria-modal'));copy.style.background='transparent';holder.append(copy);
  const cancel=node.querySelector('button[aria-label^=Cancel]');if(cancel)cancel.click();else node.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true}));node.remove()}
 }catch(error){console.error('Tutorial picture skipped',error)}finally{tourStaging=false}
 return tourQuiet(holder);
}
/* the phone's Back looks for a Cancel or Close button; the picture's own don't count */
function tourQuiet(holder){for(const button of holder.querySelectorAll('button')){button.removeAttribute('aria-label');button.removeAttribute('title')}return holder}
function tourSettings(key,ready){
 const holder=tourPicture(()=>{}),panel=document.getElementById('settingsPanel'),gear=document.getElementById('settings');if(!panel||!gear||settingsBaseline!==null)return holder;
 tourStaging=true;try{gear.click();for(const group of panel.querySelectorAll('details[data-settings-group]'))group.open=group.dataset.settingsGroup===key;
  const top=panel.getBoundingClientRect(),copy=panel.cloneNode(true),page=document.createElement('div'),section=panel.querySelector('details[data-settings-group="'+key+'"]')?.getBoundingClientRect(),shift=section?Math.max(0,section.top-top.top-12):0;
  copy.querySelectorAll('input').forEach((input,i)=>{input.name=input.name?'tour-'+input.name:''});ready?.(copy);
  page.className='meal-tour-page';page.style.cssText='top:'+Math.max(0,top.top)+'px';copy.style.cssText='position:absolute;left:'+top.left+'px;width:'+top.width+'px;box-sizing:border-box;margin:0;top:'+-shift+'px';page.append(copy);holder.append(page);
 }catch(error){console.error('Tutorial picture skipped',error)}finally{finishSettings('keep');tourStaging=false}
 return tourQuiet(holder);
}
/* O36: the recipe page as pictures. A second recipe page is opened, drawn in each state and thrown away in one go, so the recipe that is open, its ticked steps, the timers and the view settings are never touched */
function tourRecipe(){
 const open=recipeViewer&&meals.find(meal=>String(meal.id)===recipeViewer.mealId),planned=recipePlanEntries(activePlanId).map(entry=>entry.meal),own=meal=>viewingOtherVersion(meal)?Object.assign({},meal,aiRecipeContent(meal.aiAltVersion)):meal;
 /* the best step to show: it has a timer and ingredients that turn gray with it, and is early in a short recipe */
 const look=(meal,i)=>{const shown=own(meal),linked=recipeViewPrefs.autoCompleteIngredients?recipeIngredientMatches(shown):new Map();
  return cookingItemTokens(shown).steps.filter(item=>item.type==='step'&&cleanInstructionBlock(item).type==='step').map((item,at)=>{const timer=recipeCookingDurations(cleanInstructionBlock(item).text)[0],links=[...linked.get(item.token)||[]];return {meal,token:item.token,timer,links,number:at+1,worth:(timer?100:0)+(links.length?50:0)-at*4-(open?0:Math.min(30,(shown.ingredients||[]).length)+Math.min(9,i))}})};
 const from=open?[open]:[...new Set([...planned,...meals])].filter(meal=>meal&&!meal.temporaryMeal&&!meal.leftoversCard&&!meal.spiceMix).slice(0,60);
 return from.flatMap(look).sort((a,b)=>b.worth-a.worth)[0]||(open?{meal:open,links:[]}:null);
}
function tourRecipePages(pick){
 const keep=recipeViewer,prefs={...recipeViewPrefs},timers=cookingTimers,pages={},focus=document.activeElement,scroll=scrollY;let view=null;
 const shot=name=>{const page=view.cover.cloneNode(true);page.removeAttribute('role');page.removeAttribute('aria-modal');page.classList.add('meal-tour-recipe');if(name!=='timer')page.querySelectorAll('.recipe-timer-strip,.recipe-timer-more,.recipe-timer-dropdown').forEach(el=>el.remove());page.querySelectorAll('.recipe-timer-reopen,.recipe-step-return').forEach(el=>el.remove());
  /* the phone's Back looks for a Cancel or Close button; the picture's own don't count */for(const button of page.querySelectorAll('[aria-label^=Cancel],[aria-label^=Close],[aria-label=No]'))button.removeAttribute('aria-label');pages[name]=page};
 tourStaging=true;recipeViewer=null;
 try{
  Object.assign(recipeViewPrefs,{mode:'full',keepScreenAwake:false});openRecipeViewer(pick.meal,null,false);view=recipeViewer;recipeViewPrefs.keepScreenAwake=prefs.keepScreenAwake;updateRecipeWakeControl(view);if(keep){view.previewScale=keep.context?occurrenceMultiplier(keep.context):keep.previewScale;renderRecipeViewer()}
  shot('plain');if(pick.token){toggleCookingItem('steps',pick.token);cancelRecipeAdvance(view);shot('done')}
  if(pick.timer){const bar=view.cover.querySelector('.recipe-viewer-bar');bar.querySelectorAll('.recipe-timer-strip,.recipe-timer-more,.recipe-timer-dropdown').forEach(el=>el.remove());cookingTimers=[];
   try{renderCookingTimerSurface(bar,()=>{},[{id:'tour',recipeId:String(pick.meal.id),recipeName:pick.meal.name,stepNumber:pick.number,status:'running',deadline:Date.now()+pick.timer.ms,remaining:pick.timer.ms}])}finally{cookingTimers=timers}shot('timer')}
  view.cover.classList.remove('recipe-header-collapsed');shot('tools');if(innerHeight/(parseFloat(getComputedStyle(document.body).getPropertyValue('--meal-text-factor'))||1)<640)view.cover.classList.add('recipe-header-collapsed');/* a small phone: room for the list */view.activeTab.mode='split';renderRecipeViewer();
  /* S288: the list follows the step after the one just checked off, when that one has ingredients */const after=view.syncToInstruction&&cookingItemTokens(viewingOtherVersion(pick.meal)?Object.assign({},pick.meal,aiRecipeContent(pick.meal.aiAltVersion)):pick.meal).steps.filter(item=>item.type==='step'&&cleanInstructionBlock(item).type==='step').slice(pick.number||0).find(item=>view.syncMatches?.get(item.token)?.length);if(after)view.syncToInstruction(after.token);
  shot('split');
 }catch(error){console.error('Tutorial picture skipped',error)}finally{
  view=view||recipeViewer;recipeViewer=keep;Object.assign(recipeViewPrefs,prefs);cookingTimers=timers;
  if(view&&view!==keep){for(const end of ['tabDragCleanup','dividerGestureCleanup','syncCleanup','guidedCleanup','scaleCleanup','currentStepCleanup'])view[end]?.();view.resizeObserver?.disconnect();view.tabResizeObserver?.disconnect();clearRecipeLinkGestures(view);cancelRecipeAdvance(view);view.cover.remove();document.body.style.overflow=view.overflow;for(const [el,was]of view.inert)if(el.isConnected)el.inert=was}
  tourStaging=false;focus?.focus?.({preventScroll:true});if(!keep)window.scrollTo({top:scroll,behavior:'instant'});
 }
 return pages;
}
function tourRecipeSteps(){
 const pick=tourRecipe();if(!pick)return [];const pages=tourRecipePages(pick);if(!pages.split)return [];
 const on=name=>()=>{const holder=document.createElement('div');holder.className='meal-tour-picture';holder.inert=true;holder.setAttribute('aria-hidden','true');holder.append(pages[name].cloneNode(true));return holder},all=q=>[...mealTour.overlay.querySelectorAll('.meal-tour-recipe '+q)],cooking=token=>all('[data-cooking-token]').filter(el=>el.dataset.cookingToken===token),step=()=>cooking(pick.token)[0],timer=()=>step()?.closest('li').querySelector('.recipe-step-timer');
 const heading=()=>all('.recipe-instructions-pane .recipe-section-head')[0],gray=()=>all('.recipe-ingredients-pane .cooking-item.cooking-complete'),title='Check things off as you cook',steps=[];
 const down={tap:()=>all('.recipe-collapse-toggle')[0],tryText:'Now tap the *more tools* at the top.'},add=(name,step)=>steps.push({page:'recipe',row:true,picture:on(name),...step});
 if(pick.token){
  /* the ingredients that turned gray may be too far above the step to show both */
  let near=[];const holder=on('done')();holder.style.visibility='hidden';document.body.append(holder);
  try{const box=el=>el.getBoundingClientRect(),own=[...holder.querySelectorAll('[data-cooking-token]')].find(el=>el.dataset.cookingToken===pick.token),room=innerHeight-box(holder.querySelector('.recipe-viewer-bar')).bottom-270*(parseFloat(getComputedStyle(document.body).getPropertyValue('--meal-text-factor'))||1);
   near=[...holder.querySelectorAll('.recipe-ingredients-pane .cooking-item.cooking-complete')].filter(el=>box(own).bottom-box(el).top<room).map(el=>el.dataset.cookingToken)}finally{holder.remove()}
  const grays=!!pick.links.length,far=grays&&!near.length,start={tap:timer,tryText:'Now tap the *timer* beside this step.'},counts='It counts down up here while you keep reading.';
  add('plain',{items:()=>[pick.number===1&&heading(),step()?.closest('li')].filter(Boolean),title,text:'Tap a step when it’s done. It turns gray, so you never lose your place.',tap:step,tryText:'Try tapping this step.'});
  add('done',{items:()=>far?gray():[...near.flatMap(cooking),step()?.closest('li')],row:!far,title,text:(grays?'What that step used turns gray too. ':'')+'Tapped by mistake? Tap it again.',...(far?{}:pick.timer?start:down)});
  if(pick.timer){if(far)add('done',{items:()=>[step()?.closest('li')],title:'Timers are built in',text:'A step with a time has its own timer beside it.',tap:timer,tryText:'Try tapping the *timer*.'});
   add('timer',{items:()=>all('.recipe-timer-strip'),title:'Timers are built in',text:(far?'':'Every step with a time has one. ')+counts,...down})}
  else if(far)add('done',{items:()=>all('.recipe-collapsed-bar'),title:'More tools are up here',text:'They stay out of the way until you need them.',...down});
 }else add('plain',{items:()=>all('.recipe-collapsed-bar'),title:'More tools are up here',text:'They stay out of the way until you need them.',...down,tryText:'Try tapping the *more tools* at the top.'});
 add('tools',{items:()=>all('.recipe-viewer-bar>.recipe-toolbar-icon,.recipe-header-icon').filter(el=>el.getClientRects().length),title:'More tools are up here',text:'*recipe options* has Edit, Scale, Share and more. *screen light* keeps your screen on while you cook.',tap:()=>all('.recipe-view-mode')[0],tryText:'Try tapping *split view* for split view.'});
 add('split',{items:()=>all('.recipe-ingredients-pane,.recipe-divider'),title:'See both at once',text:'The ingredients stay in view while you read the steps. '+(pages.split.querySelector('.recipe-sync-relevant')?'The green ones are for the step you’re on. ':'')+'Drag the line between them to give either one more room.'});
 return steps;
}
function tourSteps(name){
 if(name==='recipe')return tourRecipeSteps();
 const planned=tourHasMeals(),card=(...labels)=>()=>tourButtons(tourCard(),...labels),row=(...labels)=>()=>tourButtons(tourGroupCard()?.querySelector('[data-meal-id]:has(.group-recipe-toggle[aria-expanded=true])')||tourGroupCard(),...labels),all=q=>()=>document.querySelectorAll(q),picture=q=>()=>mealTour.overlay.querySelectorAll('.meal-tour-picture '+q),panel=()=>[mealTour.overlay.querySelector('.meal-tour-picture>*>*')],bar=key=>()=>document.querySelector('#mealBottomNav [data-destination="'+key+'"]');
 panel.popup=true;const gear={tap:()=>document.getElementById('settings'),tryText:'Now tap the *⚙* at the top of the screen.'};const group=tourGroup(),cooking=!!(tourMeal()&&tourButtons(tourCard(),'Groceries').length);const tapTip=label=>'Try tapping *'+label+'*.';
 const want='Want more? Tap *?* at the top for short tutorials on meals, groceries and Ask AI.',firstDay=()=>document.querySelector('#list .plan-meal-card')?.dataset.scheduleDay||orderedDays()[0],aiCard=key=>document.querySelector('.ai-job-card[data-ai-card="'+key+'"]');
 /* the meal card's own button opens the real pop-up as a picture */
 const look=(label,text)=>({tap:()=>card(label)()[0],tryText:tapTip(label),after:{split:false,picture:()=>tourPicture(()=>card(label)()[0].click()),items:panel,text}});
 const plans=appPlansMeals();/* O38: other words and steps for someone who picks their own meals */
 if(name==='picked'&&!plans)return [
  {page:'top',items:all('#list .plan-meal-card'),title:'You choose every meal',text:'Tap an empty day to choose its meal. Leave a day empty for a night off.',tap:()=>document.querySelector('#list .plan-meal-card .plan-date'),tryText:'Try tapping *'+(firstDay()||'').slice(0,3)+'*.'},
  {page:'top',picture:()=>tourPicture(()=>openRecurringDayEditor(firstDay())),items:panel,title:'Pick from your recipes',text:'Open a group, or search for a recipe. You can also type something that isn’t a recipe, like Dinner out.',...(group?{tap:bar('groups'),tryText:'Now tap *Recipes*.'}:{})},
  {page:'groups',group:true,needs:tourGroup,open:tourOpenRecipe,slide:tourOpenRow,items:row('Pin','Unpin'),split:true,title:'Pin what you cook most',text:'Pinned recipes stay at the top of their group, and come first when you choose a meal.'},
  {page:'top',items:all('.rotation-week-controls [role=tab]'),row:true,title:'A new week starts empty',text:'When this week is over, check the meals you cooked. The rest move to the new week, and you choose the others.'}];
 if(name==='picked')return [
  {page:'top',items:all('#list .plan-meal-card'),title:'Every day has a group',text:'A group is a kind of meal, like Tacos or Pasta. Each day gets its meal from its own group.',tap:()=>document.querySelector('#list .plan-meal-card .plan-date'),tryText:'Try tapping *'+(firstDay()||'').slice(0,3)+'*.'},
  {page:'top',picture:()=>tourPicture(()=>openRecurringDayEditor(firstDay())),items:panel,title:'Choose a day’s groups',text:'Tick more than one and they take turns. Tick none for a night off.',...(group?{tap:bar('groups'),tryText:'Now tap *Recipes*.'}:{})},
  {page:'groups',group:true,least:2,needs:tourGroup,items:()=>tourGroupCard()?.querySelectorAll('[data-meal-id]')||[],title:'Recipes wait in line',text:'The colored recipe is this week’s. The next one down has its turn next time, and a cooked meal goes to the back of the line.',tap:()=>tourGroupCard()?.querySelector('.group-recipe-toggle'),tryText:'Try tapping this arrow.'},
  {page:'groups',group:true,needs:tourGroup,open:tourOpenRecipe,slide:tourOpenRow,items:row('Schedule','Pause'),split:true,title:'Tired of a recipe?',text:'Tap *Pause*. The recipe is saved, but it won’t be planned until you tap *Resume*.',tap:()=>row('Schedule')()[0],tryText:tapTip('Schedule').replace('Try','Now try')},
  {page:'groups',group:true,needs:tourGroup,open:tourOpenRecipe,picture:()=>tourPicture(()=>row('Schedule')()[0].click()),items:panel,title:'Want one sooner?',text:'Pick a day and the recipe is on that day’s plan. *Favorite*, in the same menu as *Schedule*, brings it around more often.'}];
 if(name==='cards')return [
  {title:'Fix the recipe or its groceries',text:'*Edit recipe* changes the recipe for good. *Groceries* changes what you buy for it this week.',items:card('Edit recipe','Groceries'),...look('Groceries','Switch off what you don’t need this week, or add something. Your recipe stays the same.')},
  {title:'Not tonight?',text:'*Change meal* lets you pick another meal or swap days. *Empty day* leaves the day empty.',items:card('Change meal','Empty day'),...look('Change meal','Search for a recipe, or open a group to pick one. Only this day’s meal changes.')},
  {title:'Cook more or less',text:'*Scale* doubles or halves a meal. The amounts on your shopping list change too, but the recipe itself stays the same.',items:card('Scale')},
  {title:'Tell the app what you think',text:(plans?'*Favorite* brings a meal around more often. ':'')+'*Adjust* marks one you want to tweak, with a note you’ll see next time you cook it.',items:card('Favorite','Unfavorite','Adjust')/* a favorite's heart is called Unfavorite */},
  {title:'Add a side',text:'Tap *+* to add a side. Want two sides on the same night? Add them one at a time. If you tick several at once, they take turns, a different one each time this meal comes up. *Just this week* adds it only this once.',items:()=>[...(tourCard()?.querySelectorAll('.serving-sides-box')||[])].slice(0,1),split:false}
 ].map(step=>({page:'top',needs:()=>tourMeal()&&tourButtons(tourCard(),'Edit recipe').length,open:tourOpenCard,split:true,...step}));
 if(name==='groceries')return [
  {page:'grocery',items:all('.master-grocery-item'),needs:()=>getMasterGroceryItems().size,tap:()=>document.querySelector('.grocery-ingredient-name'),tryText:'Try tapping this one.',
   ...(localStorage.getItem('mealRotationGroceryViewV1')==='meal'?{title:'Items sit under their meal',text:'Each meal shows what it needs. Tap an item to edit it.',after:{picture:()=>tourPicture(()=>document.querySelector('.grocery-ingredient-name').click()),items:panel,text:'Change the words here. Only your shopping list changes, not the recipe.',...gear}}
    :{title:'See what each item is for',text:'Tap an item to see which meal needs it. Tap its *✎* to edit it.',after:{slide:()=>document.querySelector('.master-grocery-item:has(.grocery-ingredient-name)'),open:()=>{const name=document.querySelector('.grocery-ingredient-name');if(name?.getAttribute('aria-expanded')==='false')name.click()},items:()=>{const row=document.querySelector('.master-grocery-item:has(.grocery-ingredient-name[aria-expanded=true])');return [row?.closest('.grocery-merged')||row]/* S310 */},text:'There’s the meal that needs it. Tap the meal’s name to open its recipe, or the *✎* to edit the item.',...gear}})},
  {page:'grocery',picture:()=>tourSettings('groceries',copy=>copy.querySelector('.settings-master-list-row:not([data-event-groceries])')?.classList.add('tour-lit')),items:picture('.tour-lit'),row:true,title:'Decide once what you buy',text:'*Settings > Groceries* has your master grocery list.',tap:()=>[...picture('button')()].find(button=>button.textContent.includes('Master grocery list')),tryText:'Try tapping *Master grocery list*.',
   after:{picture:()=>tourPicture(()=>openIngredientMaster()),items:panel,row:false,text:'Turn off what you always have at home, like oil or salt, and it stays off your shopping list.',tap:()=>document.querySelector('.grocery-add-manual'),tryText:'Now tap the *+* at the bottom right.'}},
  {page:'grocery',picture:()=>tourPicture(()=>openManualGroceryEditor()),items:panel,title:'Add anything else',text:'*+* is for things no meal needs, like milk. Turn on *Repeat weekly* and it’s back every week.'},
  {page:'grocery',items:all('.grocery-title-actions,.grocery-header-icons'),row:true,title:'Shop your way',text:'Tap the week to shop ahead. Tap *⋯* to sort items by meal or by store section. Once you tick something, *Hide checked* appears, to hide what you’ve ticked.',...(cooking?{tap:bar('top'),tryText:'Now tap *Meals*.'}:gear)},
  {page:'top',needs:()=>cooking,open:tourOpenCard,split:true,items:card('Groceries'),title:'Change one meal, just this week',text:'Each meal on Meals has its own *Groceries* button.',tap:()=>card('Groceries')()[0],tryText:tapTip('Groceries'),
   after:{split:false,picture:()=>tourPicture(()=>card('Groceries')()[0].click()),items:panel,text:'Turn items on or off for this week. Next time, the master list decides again.',...gear}},
  {page:cooking?'top':'grocery',picture:()=>tourSettings('groceries',copy=>copy.querySelectorAll('[data-settings-group="groceries"] label.settings-display-option').forEach(label=>label.classList.add('tour-lit'))),items:picture('.tour-lit'),row:true,title:'Set it up once',text:'*Settings > Groceries* tidies the wording and can link each item to your store.'}];
 if(name==='ai')return [
  {page:'ai',picture:()=>tourSettings('ai',copy=>{const group=copy.querySelector('[data-settings-group="ai"] .settings-group-content');group?.classList.add('tour-lit')}),items:picture('.tour-lit'),title:'Choose your AI',text:'Turn on Ask AI in *Settings*, then pick the AI app you already use. Smorgas Board writes the request, and your AI answers it.'},
  {page:'ai',items:all('.ask-ai-page .ai-job-card'),title:'Ask for ideas or help',text:'Get new recipes, use up what’s in your fridge, or change a recipe you have.',
   tap:()=>aiCard('fridge').querySelector('button'),tryText:'Try tapping *What’s in my fridge*.',after:{set:()=>{aiOpenCard='fridge'},slide:()=>aiCard('fridge'),items:()=>[aiCard('fridge')],text:'Type what you have, and your AI suggests what to make with it.'}},
  {page:'ai',items:all('.ai-tastes'),title:'Say it once',text:'Your AI should know what your family likes and can’t eat.',tap:()=>document.querySelector('.ai-tastes-toggle'),tryText:'Try tapping *Family tastes*.',
   after:{set:()=>{aiTastesOpen=true},slide:()=>document.querySelector('.ai-tastes'),items:all('.ai-tastes'),text:'Fill this in once. It goes along with your requests, so you don’t have to repeat it.'}},
  {page:'ai',items:()=>[aiCard('convert')],title:'Send it to your AI',text:'Say you want one of your recipes to be less spicy.',tap:()=>aiCard('convert').querySelector('button'),tryText:'Try tapping *Change a recipe*.',
   after:{set:()=>{aiOpenCard='convert'},act:()=>[...aiCard('convert').querySelectorAll('button')].find(button=>/^(Open in|Copy request)/.test(button.textContent.trim())),slide:()=>aiCard('convert'),items:()=>[aiCard('convert')],text:'Pick the recipe and say what should change. '+(aiTargetKey()==='copy'?'Tap *Copy request* and paste it into your AI.':'Tap *Open in '+aiTargetName()+'*. The request is already written.')+' Then copy the whole answer.'}},
  {page:'ai',items:all('.ai-paste-card,.ai-paste-open'),title:'Bring the answer back',text:'When you have your AI’s answer, come back here.',tap:()=>document.querySelector('.ai-paste-open'),tryText:'Try tapping *Paste an answer*.',
   after:{set:()=>{aiPasteOpen=true},slide:()=>document.querySelector('.ai-paste-card'),items:all('.ai-paste-card'),text:'Paste it here. You see the recipe first, and it’s only saved if you say so.'}}];
 /* the first two cards start at the first day with a meal, so its arrow is always in the lit part */
 const arrow=()=>tourCard()?.querySelector('.meal-actions-toggle'),canTry=!!arrow()?.getClientRects().length;
 return [
  {page:'top',items:()=>{const cards=[...document.querySelectorAll('#list .plan-meal-card')];return cards.slice(Math.max(0,cards.indexOf(tourCard())))},...(canTry?{tap:arrow,tryText:'Try tapping this down arrow.'}:{}),title:!plans?'This is your week':planned?'Your week is planned':'Your week goes here',text:!plans?'You choose what goes on each day. Tap an empty day to choose its meal.':planned?'Each day has a group of recipes, like Tacos or Pasta. The app picks the next one in line, so meals take turns.':'Each day has a group of recipes, like Tacos or Pasta. Once you add recipes, the app picks the next one in line, so meals take turns.'},
  {page:'top',needs:tourCard,open:tourOpenCard,slide:tourCard,items:()=>[tourCard()],title:'Change any meal',text:'Here you can change a meal, leave the day empty or add a side. Tap its name to open the recipe.',tap:()=>document.querySelector('.rotation-week-controls [data-meals-tab="1"]'),tryText:'Now tap *Next week*.'},
  {page:'top',title:plans?'Next week plans itself':'Next week is yours to fill',...(canTry?{week:1,items:all('.rotation-week-controls,#list .plan-meal-card'),text:plans?'This is next week, already planned. When this week is over, the app asks to start it, and meals you cooked go to the back of the line.':'This is next week. Fill it in early, or wait. When this week is over, meals you didn’t cook can move here.',tap:bar('grocery'),tryText:'Now tap *Groceries*.'}
   :{items:all('.rotation-week-controls [role=tab]'),row:true,text:plans?'When this week is over, the app asks to start the next one. Meals you cooked go to the back of the line.':'When this week is over, the app asks to start the next one, and meals you didn’t cook can move there.'})},
  {page:'grocery',items:()=>{const s=document.querySelectorAll('.grocery-meal-section');return s.length?s:document.querySelectorAll('.master-grocery-item')},title:()=>document.querySelector('.master-grocery-item')?'Your shopping list is ready':'Your shopping list writes itself',text:'It has what your meals need, and it changes when they do. Tick things off as you shop.',tap:bar('groups'),tryText:'Now tap *Recipes*.'},
  {page:'groups',items:()=>{const cards=[...document.querySelectorAll('.master-category-card')];return cards.slice(Math.max(0,cards.indexOf(tourGroupCard())))},title:'Your recipes live here',
   ...(group?{text:'Each group holds its own recipes.'+(plans?' The colored label is the day it’s for.':''),tap:()=>tourGroupCard()?.querySelector('.master-category-header'),tryText:'Try tapping *'+group+'* to open it.',after:{group:true,slide:tourGroupCard,items:()=>[tourGroupCard()],text:plans?'These recipes take turns, from the top down. Tap *+* to add one.':'Pin the ones you cook most, and they come first. Tap *+* to add one.',more:want}}:{text:'Open a group to see its recipes, and tap *+* to add one.'+(plans?' The colored label is the day it’s for.':''),more:want})}
 ];
}
async function startMealTour(name='look'){collapsedGroceryMeals.clear();/* S290: a tour points at rows, so no Shopping List section is closed */
 await new Promise(resolve=>setTimeout(resolve,60));await groupHistorySettled;/* the pop-up that opened the tour gives back its Back step first */
 if(mealTour||editId!==null&&!await closeMealEditorWithPrompt())return;
 navigateAfterSettings(()=>{if(mealTour)return;const recipe=name==='recipe'?tourSteps(name):[];if(!recipe.length&&recipeViewer)return;if(!recipe.length&&recipeBulkMode)endRecipeBulk(false);const look=name==='look',page=appViewSnapshot().view;if(look){setTourOffer('done');tourPage('top');pushAppViewHistory()}
  const overlay=document.createElement('div');overlay.className='meal-tour';overlay.setAttribute('role','dialog');overlay.setAttribute('aria-modal','true');overlay.setAttribute('aria-labelledby','mealTourTitle');
  overlay.innerHTML='<svg class="meal-tour-dim" aria-hidden="true"></svg><div class="meal-tour-card"></div>';
  /* the first tutorial ends on Meals; the others go back to the page they were opened from, just as it was */
  mealTour={overlay,name,page,at:0,home:look?'top':appViewSnapshot().view,before:{aiTastesOpen,aiPasteOpen,aiOpenCard,aiOpenCardTouched,aiCardRecipe,expandedGroupRecipe,week:rotationWeekOffset,events:mealsEventsOpen,scroll:look?0:scrollY,open:[...masterExpandedCategories],sources:[...expandedGrocerySources],sections:new Map(masterSectionExpansion),cards:[...expandedPlanCards]}};
  const home=mealTour.home;if(recipe.length){/* over the recipe page, or over a page it leaves alone */mealTour.recipe=true;mealTour.viewer=recipeViewer;if(recipeViewer)mealTour.page='recipe';overlay.classList.add('meal-tour-on-recipe')}else if(home!=='top')tourPage('top');mealTour.steps=recipe.length?recipe:(name==='recipe'?[]:tourSteps(name)).filter(step=>!step.needs||step.needs());
  if(!mealTour.steps.length)mealTour.steps=[{page:'top',items:()=>document.querySelectorAll('#list .plan-meal-card'),...(name==='recipe'?{title:'Add a recipe first',text:'This tutorial needs a recipe with steps. Add one, then come back to it here in Help.'}:{title:'Plan a meal first',text:'This tutorial needs a recipe on this week’s plan. Add one, then come back to it here in Help.'})}];
  overlay.onkeydown=e=>{if(e.key==='Escape'){e.preventDefault();/* the phone's Back */if(mealTour)tourBack()}
   if(e.key==='Tab'){const all=[...overlay.querySelectorAll('.meal-tour-card button,.meal-tour-tap')],i=all.indexOf(document.activeElement);e.preventDefault();all[(i+(e.shiftKey?-1:1)+all.length)%all.length].focus()}};
  for(const type of ['touchmove','wheel'])overlay.addEventListener(type,e=>{if(!e.target.closest('.meal-tour-card'))e.preventDefault()},{passive:false});
  mealTour.watch=new MutationObserver(()=>placeMealTour());
  document.body.classList.add('meal-tour-on');document.body.append(overlay);window.addEventListener('resize',placeMealTour);if(!recipe.length&&mealTour.steps[0].picture&&mealTour.steps[0].page===mealTour.page){const slide={};showTourStep(0,0,slide);slideTour(slide,mealTour.steps[0],0,0,0)}else showTourStep(0);
  if(!mealTour.peek)tourEaseIn(overlay.querySelector('.meal-tour-dim'));
 });
}
/* *words* in a card's text are bold. An icon button is drawn as it looks in the app (v974, her check): *?* *⚙* *⋯* *+* *✎*, and with icon-only meal cards the icon stands before a button's name */
const TOUR_ICONS={'?':['Help','#help'],'⚙':['Settings','#settings'],'⋯':['More','[aria-label="More grocery options"]'],'+':['Add','add'],'✎':['Edit','rename'],'timer':['Timer','.meal-tour-recipe .recipe-step-timer'],'more tools':['Show recipe tools','.meal-tour-recipe .recipe-collapse-toggle'],'recipe options':['Recipe options','.meal-tour-recipe .recipe-more'],'screen light':['Keep screen awake','.meal-tour-recipe .recipe-keep-awake'],'split view':['Split View','.meal-tour-recipe .recipe-view-mode']};
function tourIcon(label,from){
 const svg=typeof from==='string'?document.createElementNS('http://www.w3.org/2000/svg','svg'):from.cloneNode(true);if(typeof from==='string')svg.innerHTML=appIconSvg[from];
 const look=typeof from==='string'?null:getComputedStyle(from);svg.setAttribute('viewBox','0 0 24 24');svg.setAttribute('class','meal-tour-icon');svg.style.fill=look?.fill||'none';svg.style.stroke=look?.stroke||'currentColor';
 if(label){svg.setAttribute('role','img');svg.setAttribute('aria-label',label);svg.removeAttribute('aria-hidden')}else svg.setAttribute('aria-hidden','true');return svg;
}
function tourText(text,names=false){
 const p=document.createElement('p');names=names&&document.body.classList.contains('hide-action-labels');
 text.split('*').forEach((part,i)=>{if(!part)return;if(!(i%2)){p.append(part);return}
  const b=document.createElement('b'),[label,from]=TOUR_ICONS[part]||[],source=from&&(appIconSvg[from]?from:document.querySelector(from+' svg'));
  if(source)b.append(tourIcon(label,source));else{const button=names&&tourButtons(tourCard()?.querySelector('.shared-meal-action-grid')?tourCard():tourGroupCard(),part,...(part==='Favorite'?['Unfavorite']:[]))[0]?.querySelector('svg');if(button){b.className='meal-tour-name';b.append(tourIcon('',button),' ')}b.append(from?label:part)}
  p.append(b)});
 return p}
/* pages like Ask AI put the cursor in a search box when they open; the tutorial keeps it, so no keyboard comes up */
document.addEventListener('focusin',e=>{if(mealTour&&!tourStaging&&!mealTour.overlay.contains(e.target))document.getElementById('mealTourTitle')?.focus({preventScroll:true})});
function resetTourPages(){aiTastesOpen=aiPasteOpen=false;aiOpenCard=null;aiCardRecipe=null;aiOpenCardTouched=true;expandedGroupRecipe=null;grocerySearch='';expandedGrocerySources.clear()}
/* a card as it shows now: a step may change once its lit button is tapped */
function tourStepNow(){let step=mealTour.steps[mealTour.at];for(let i=0;i<mealTour.tried;i++)step={...step,tap:null,tryText:'',more:'',act:null,after:null,...step.after};return step}
function tourBack(){if(mealTour.tried)showTourStep(mealTour.at,mealTour.tried-1);else if(mealTour.at)showTourStep(mealTour.at-1);else endMealTour()}
function showTourStep(at,tried=0,slide=null){
 const tour=mealTour;if(!tour)return;tour.watch.disconnect();clearTimeout(tour.wait);stopTourRise();tour.slide=slide;tour.at=at;tour.tried=tried;tour.noTap=false;const step=tourStepNow(),card=tour.overlay.querySelector('.meal-tour-card');
 if(tour.page!==step.page){showTourPage(step);return}
 card.classList.toggle('meal-tour-waiting',!!slide);tour.overlay.querySelector('.meal-tour-tap')?.remove();
 if(!tour.recipe)resetTourPages();step.set?.();tour.overlay.querySelector('.meal-tour-picture')?.remove();tour.group=!!step.group;if(!tour.recipe){tourPage(step.page,step.week);window.scrollTo({top:0,behavior:'instant'})}step.open?.();
 if(step.picture){const picture=step.picture();tour.overlay.prepend(picture)}
 tour.acted=step.act?.();/* the part just tried stays in view */
 const top=document.createElement('div'),count=document.createElement('span'),close=document.createElement('button'),title=document.createElement('h2'),nav=document.createElement('div'),say=text=>typeof text==='function'?text():text;
 top.className='meal-tour-top';{/* every screen has its own number (v974, her check) */const screens=step=>step?1+screens(step.after):0,sum=steps=>steps.reduce((all,step)=>all+screens(step),0);count.textContent=(sum(tour.steps.slice(0,at))+tried+1)+' of '+sum(tour.steps)}close.type='button';setIconButton(close,'cancel','End tutorial');close.onclick=endMealTour;top.append(count,close);
 title.id='mealTourTitle';title.tabIndex=-1;title.textContent=say(step.title);
 nav.className='onboarding-nav';if(at||tried)nav.append(obButton('Back','onboarding-back',tourBack));
 /* Next always does what the tap does, so no part and no Try tapping line is missed (v973, her check) */
 const taps=step.after||step.tap,last=at===tour.steps.length-1&&!taps;nav.append(obButton(last?'Done':'Next','onboarding-primary onboarding-next',()=>last?endMealTour():tapTourStep()));
 const hint=step.tryText?tourText(step.tryText,step.split):null;if(hint){hint.classList.add('meal-tour-try');hint.innerHTML='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 11.5V5a1.75 1.75 0 0 1 3.5 0v5.5m0-.8a1.75 1.75 0 0 1 3.5 0v1.3m0-.4a1.6 1.6 0 0 1 3.2 0V15a6 6 0 0 1-6 6h-1.3a6 6 0 0 1-4.7-2.3l-3.4-4.5a1.6 1.6 0 0 1 2.5-2L9 14.3"/></svg><span></span>';hint.lastChild.append(...tourText(step.tryText,step.split).childNodes)}
 card.replaceChildren(top,title,tourText(say(step.text),step.split),...(hint?[hint]:[]),...(step.more?[tourText(step.more)]:[]),nav);card.scrollTop=0;
 if(!tour.recipe)window.scrollTo({top:0,behavior:'instant'});placeMealTour(true);if(!slide)tourTipIn();title.focus({preventScroll:true});
 const list=document.getElementById('list');if(list)tour.watch.observe(list,{childList:true,subtree:true});
 requestAnimationFrame(()=>{if(mealTour===tour&&!tour.slide)placeMealTour(true)});/* after the page has settled */
}
/* nothing in a tutorial snaps onto the screen (v971, her check): the dimming, the words and the ring fade in */
function tourEaseIn(...parts){if(!matchMedia('(prefers-reduced-motion: reduce)').matches)for(const part of parts)part?.animate([{opacity:0},{opacity:1}],{duration:450,easing:'ease-out'})}
function tourTipIn(){const tour=mealTour;tour.tipAt=performance.now();tour.hinted=new Set();tourEaseIn(tour.overlay.querySelector('.meal-tour-card'));tourHintIn()}
/* a screen that asks for a tap has no green button: its first tester only ever saw Next (v983). Going on without the tap is a quiet button that does the same */
function tourNextLook(){const card=mealTour.overlay.querySelector('.meal-tour-card'),next=card.querySelector('.onboarding-next'),quiet=!!card.querySelector('.meal-tour-try');if(!next||next.classList.contains('meal-tour-skip')===quiet)return;next.classList.toggle('meal-tour-skip',quiet);next.classList.toggle('onboarding-primary',!quiet);next.textContent=quiet?'Skip this step':'Next'}
/* the tip first, to be read; a second later its Try tapping line and the flashing button, together (v972; one second since v983). The line keeps its place and the button works from the start */
function tourHintIn(){
 const tour=mealTour,since=performance.now()-tour.tipAt,duration=matchMedia('(prefers-reduced-motion: reduce)').matches?1:450,delay=1000;if(!(since<delay+duration))return;
 for(const part of tour.overlay.querySelectorAll('.meal-tour-tap,.meal-tour-try,.meal-tour-skip,.meal-tour-own'))if(!tour.hinted.has(part)){tour.hinted.add(part);part.animate([{opacity:0},{opacity:1}],{duration,delay,easing:'ease-out',fill:'backwards'}).currentTime=since}
}
/* a step on another page (v967, her ask): first that page as it is, only its button in the bottom bar lit, then the dimming and the card */
function showTourPage(step){
 const tour=mealTour,{at,tried}=tour,slide=tour.slide={};tour.page=step.page;tour.peek=true;
 tour.overlay.querySelector('.meal-tour-card').classList.add('meal-tour-waiting');for(const el of tour.overlay.querySelectorAll('.meal-tour-tap,.meal-tour-picture'))el.remove();
 if(tour.recipe)tour.overlay.prepend(step.picture());else{resetTourPages();tour.group=!!step.group;tourPage(step.page,step.week);window.scrollTo({top:0,behavior:'instant'})}placeMealTour();document.getElementById('mealTourTitle')?.focus({preventScroll:true});
 tour.wait=setTimeout(()=>{if(mealTour!==tour||tour.slide!==slide)return;tour.peek=false;tour.overlay.classList.add('meal-tour-arrive');const next={};showTourStep(at,tried,next);slideTour(next,step,0,0,0);setTimeout(()=>tour.overlay.classList.remove('meal-tour-arrive'),450)},1000);
}
/* the lit button is tapped (v967, her idea): what it opens slides or pops open, and the words come up a second later. Nothing is saved: pop-ups are pictures. */
function tapTourStep(){
 const tour=mealTour;if(!tour||tour.slide)return;const step=tourStepNow(),stay=!!step.after,next=stay?step.after:tour.steps[tour.at+1],at=stay?tour.at:tour.at+1,tried=stay?tour.tried+1:0;
 if(tour.steps[at].page!==tour.page||!stay&&!step.tap&&!next.picture&&!next.slide){showTourStep(at,tried);return}
 const from=scrollY,closed=next.slide?.()?.offsetHeight||0,slide={},was=tour.overlay.querySelector('.meal-tour-picture');
 showTourStep(at,tried,slide);slideTour(slide,next,closed,from,600,!was);
}
/* what was tapped opens gradually (v970, her ask): a section slides open, a pop-up eases in, a menu comes up from below. The ring and the words wait until it is still */
function slideTour(slide,step,closed,from,pause,soft=true){
 const tour=mealTour,card=tour.overlay.querySelector('.meal-tour-card'),open=step.slide?.()?.offsetHeight||0,grows=closed&&open>closed,to=scrollY,still=matchMedia('(prefers-reduced-motion: reduce)').matches,moves=(grows||to!==from)&&!still,start=performance.now(),time=450;
 const live=()=>mealTour===tour&&tour.slide===slide,done=()=>{if(!live())return;tour.slide=null;placeMealTour(true);card.classList.remove('meal-tour-waiting');tourTipIn()},rest=()=>{tour.wait=setTimeout(done,pause)};
 const picture=!still&&!tour.recipe&&step.picture&&tour.overlay.querySelector('.meal-tour-picture'),panel=picture&&picture.querySelector(':scope>.meal-tour-page,:scope>:not(.meal-tour-page)>*');
 if(panel){
  tour.rising=true;tour.overlay.classList.add('meal-tour-rising');tour.overlay.classList.toggle('meal-tour-soft',soft);drawTour(tour.holes.filter(hole=>hole[1]>=tour.bar));
  panel.classList.add(panel.closest('.bottom-sheet,.meal-tour-page')?'meal-tour-sheet':'meal-tour-rise');
  tour.wait=setTimeout(()=>{if(!live())return;stopTourRise();placeMealTour(true);rest()},time);return}
 const size=part=>{const box=grows&&step.slide?.();if(box){box.style.overflow=part<1?'hidden':'';box.style.height=part<1?closed+(open-closed)*part+'px':''}window.scrollTo({top:from+(to-from)*part,behavior:'instant'});placeMealTour()};
 const frame=now=>{if(!live())return;const t=Math.min(1,Math.max(0,(now-start)/time));size(1-(1-t)**3);if(t<1)requestAnimationFrame(frame);else rest()};
 if(moves){size(0);requestAnimationFrame(frame)}else rest();
}
function stopTourRise(){const tour=mealTour;tour.rising=false;tour.overlay.classList.remove('meal-tour-rising','meal-tour-soft');for(const el of tour.overlay.querySelectorAll('.meal-tour-sheet,.meal-tour-rise'))el.classList.remove('meal-tour-sheet','meal-tour-rise')}
/* the lit box of a button: around its icon and words, or an even square around the icon when Settings hides the words */
function tourButtonBox(el){
 const words=el.querySelector('span')?.getClientRects().length||!el.querySelector('svg'),range=document.createRange();range.selectNodeContents(el);
 const r=(words?range:el.querySelector('svg')).getBoundingClientRect();return !r.width?r:words?new DOMRect(r.left-7,r.top-6,r.width+14,r.height+12):new DOMRect(r.left+r.width/2-21,r.top+r.height/2-21,42,42);
}
/* where a pictured pop-up can end above the card without cutting a row in half */
/* rows, buttons and lines of text that a frame should not cut through */
function tourRows(panel){
 const rects=[...panel.querySelectorAll('label,button,input,textarea,select,svg')].map(el=>el.getBoundingClientRect()),words=document.createTreeWalker(panel,NodeFilter.SHOW_TEXT),range=document.createRange();
 while(words.nextNode())if(words.currentNode.data.trim()){range.selectNodeContents(words.currentNode);rects.push(...range.getClientRects())}/* every line of words, whatever holds it */
 return rects.filter(r=>r.width>1&&r.height>1&&r.height<130);
}
function tourCleanStart(panel,limit){
 const rows=tourRows(panel);
 let start=limit;for(let i=0;i<30;i++){const cut=rows.filter(r=>r.top<start-1&&r.bottom>start+1);if(!cut.length)break;start=Math.max(...cut.map(r=>r.bottom))+1}
 return start-limit<90?start:limit;
}
function tourCleanEnd(panel,limit){
 const top=panel.getBoundingClientRect().top,rows=tourRows(panel);
 /* room under a switch or an icon, too */const marks=[...panel.querySelectorAll('input,svg')].map(el=>el.getBoundingClientRect()).filter(r=>r.width>1&&r.height>1&&r.height<130);
 let end=limit;for(let i=0;i<30;i++){const cut=[...rows.filter(r=>r.top<end-1&&r.bottom>end+1),...marks.filter(r=>r.top<end-1&&r.bottom>end-5)];if(!cut.length)break;end=Math.min(...cut.map(r=>r.top))-1}
 return end-top>45?end:limit;
}
function placeMealTour(scroll=false){
 const tour=mealTour;if(!tour||tour.rising)return;if(tour.recipe&&scroll?.type==='resize'&&!tour.peek){/* the phone was turned: the pictures are drawn again */const steps=tourSteps('recipe');if(steps.length===tour.steps.length){tour.steps=steps;showTourStep(tour.at,tour.tried);return}}const step=tourStepNow(),card=tour.overlay.querySelector('.meal-tour-card'),picture=tour.overlay.querySelector('.meal-tour-picture'),settings=!!picture?.querySelector('.meal-tour-page'),W=innerWidth,H=innerHeight,gap=12,popup=!!step.items.popup&&!tour.peek,pad=popup?0:4;/* a pop-up's frame is its own edge, so nothing behind it shows (v969, her check) */
 if(!tour.peek)step.open?.();
 const navTop=!tour.recipe&&document.getElementById('mealBottomNav')?.getBoundingClientRect().top||H,page=tour.recipe&&picture?.firstElementChild,floor=(!tour.noTap&&!tour.peek&&step.tap?.()?.closest('.add-recipe-fab')?.getBoundingClientRect().top||navTop)-10/* v1042: the card stays above a floating + it asks to tap */,limit=floor-card.offsetHeight-gap-pad,roof=tour.recipe?0:Math.max(0,document.getElementById('test-banner')?.getBoundingClientRect().bottom||0),head=page?page.querySelector('.recipe-viewer-bar').getBoundingClientRect().bottom:roof;/* the test app's banner stays on top */
 const items=()=>[...step.items()].filter(Boolean).map(el=>{return step.split?tourButtonBox(el):el.getBoundingClientRect()}/* a button is lit around its icon and words */).filter(r=>r.width&&r.height);const cutItem=()=>{const all=[...step.items()].filter(Boolean);return step.split?null:all.find((el,i)=>{const b=el.getBoundingClientRect();return b.bottom>limit+pad+1&&b.top<limit&&(!i||together)})};let rects=tour.peek?[]:items(),holes=[],edge=null,cutTop=null,cutEnd=false;
 const together=step.row||step.split,first=()=>together?Math.max(...rects.map(r=>r.bottom)):rects[Math.min(rects.length,step.least||1)-1].bottom,start=()=>together?Math.min(...rects.map(r=>r.top)):rects[0].top;
 const target=tour.noTap||tour.peek?null:step.tap?.(),inBar=!!target?.closest('#mealBottomNav'),above=!!target&&!inBar&&!!picture&&!picture.contains(target),aim=!inBar&&!above&&(target||tour.acted)?.getBoundingClientRect(),must=aim?.width?aim.bottom+10:0;
 if(scroll===true&&rects.length&&Math.max(first(),must)>limit){const show=Math.min(first()-limit,start()-head-(step.open||popup||settings||step.slide&&step.page!=='groups'?8:Math.min(90,limit/3))),by=aim?.width?Math.min(Math.max(must-limit,show),aim.top-head-12):show;/* as much of it as fits; a button to tap always */if(by>0){if(page){page.scrollTop+=by;rects=items()}else if(picture){const at=new DOMMatrix(getComputedStyle(picture).transform).m42;picture.style.transform='translateY('+(at-by)+'px)'}else window.scrollBy({top:by,behavior:'instant'});rects=items()}}
 if(picture){/* the pop-up makes room for a button to tap above it */const line=above?target.getBoundingClientRect().bottom+8:0;tour.overlay.style.setProperty('--tour-clear',line+'px');if(above&&scroll===true&&rects.length&&start()<line+6){picture.style.transform='translateY('+(new DOMMatrix(getComputedStyle(picture).transform).m42+line+6-start())+'px)';rects=items()}}
 if(scroll===true&&target&&!inBar&&!picture)for(let i=0;i<12;i++){/* never under a header that sticks to the top */const at=target.getBoundingClientRect(),under=document.elementsFromPoint(at.left+at.width/2,at.top+at.height/2).find(el=>!tour.overlay.contains(el));if(!under||target.contains(under)||under.contains(target))break;window.scrollBy({top:-20,behavior:'instant'});rects=items()}
 if(rects.length){
  const shown=together?rects:rects.filter((r,i)=>!i||r.bottom<=limit),parts=[];
  for(const r of shown){const near=step.split?parts.find(part=>Math.abs(part.at(-1).left-r.left)<12&&r.top-part.at(-1).bottom<12):parts[0];if(near)near.push(r);else parts.push([r])}/* two buttons right under each other share one frame */
  for(const part of parts){const x=Math.max(3,Math.min(...part.map(r=>r.left))-(step.split?0:pad)-(step.row?4:0)),high=Math.min(...part.map(r=>r.top))-(step.split?0:pad),y=high<roof+3&&!step.split?tourCleanStart([...step.items()].find(Boolean),roof+3):Math.max(roof+3,high),right=Math.min(W-3,Math.max(...part.map(r=>r.right))+(step.split?0:pad)+(step.row?4:0)),bottom=Math.min(limit+pad,Math.max(...part.map(r=>r.bottom))+(step.split?0:pad)),edgeOf=page&&!page.querySelector('.recipe-viewer-bar').contains([...step.items()][0])&&page.querySelector('.recipe-section-head')?.getBoundingClientRect().left-8/* a step's number too */,cut=cutItem(),end=cut?tourCleanEnd(cut,bottom):bottom;if(cut)cutEnd=true;const lx=edgeOf?Math.max(3,Math.min(x,edgeOf)):x;if(end-y>20){holes.push([lx,y,right-lx,end-y,...(popup?[parseFloat(getComputedStyle(step.items()[0]).borderTopLeftRadius)||12]:[])]);edge=Math.max(edge??0,end);if(popup&&high<y)cutTop=y}}
 }
 /* the button of the page the card is on is always lit (v966, her ask); a pictured pop-up stops above the bar. Settings is not one of the pages, so no button is lit with it (v971, her check) */
 tour.overlay.style.setProperty('--tour-bar',H-navTop+'px');
 {/* v1042: a floating + to tap stays sharp on the soft page */const r=target?.closest('.add-recipe-fab')?.getBoundingClientRect(),at=(x,y)=>x+'px '+y+'px';tour.overlay.style.setProperty('--tour-sharp',r?'polygon(evenodd,0 0,100% 0,100% 100%,0 100%,0 0,'+[at(r.left,r.top),at(r.right,r.top),at(r.right,r.bottom),at(r.left,r.bottom),at(r.left,r.top)].join()+')':'none')}
 if(picture&&!page){const down=new DOMMatrix(getComputedStyle(picture).transform).m42;picture.style.clipPath='inset('+(cutTop===null?-9999:cutTop-down)+'px 0 '+(H-((popup||cutEnd)&&!settings&&edge!==null?edge:navTop)+down)+'px)'}
 const nav=document.querySelector('#mealBottomNav [data-destination="'+step.page+'"]')?.getBoundingClientRect();if(nav?.width&&!settings)holes.push([nav.left+1,nav.top-1,nav.width-2,nav.height+2,12,step.tap&&!tour.noTap&&!tour.slide&&step.tap()?.closest('#mealBottomNav')?'none':'']);/* while another tab is the one to tap, only that one has a ring */
 card.style.top=(edge===null?Math.max(8,(floor-card.offsetHeight)/2):Math.max(8,edge+gap))+'px';
 /* the ring around the button to tap; when there's no room to show it, its line goes too */
 let ring=tour.overlay.querySelector('.meal-tour-tap');const spot=!tour.slide&&target?.getBoundingClientRect();
 if(spot?.width){let box=spot;
  if(inBar)box=new DOMRect(spot.left+1,spot.top-1,spot.width-2,spot.height+2);
  else if(spot.width<=56&&spot.height<=64&&!target.matches('.plan-date')&&!step.split){const w=target.matches('.preference-switch-control')?spot.width+4:40,h=target.matches('.preference-switch-control')?spot.height+12:40;box=new DOMRect(Math.min(spot.left+spot.width/2,W-34)-w/2,spot.top+spot.height/2-h/2,w,h)}
  else if(!target.matches('.plan-date,.master-category-header,.iconbtn')&&!target.closest('.ask-ai-page')){/* around its words */if(step.split)box=tourButtonBox(target);else{const range=document.createRange();range.selectNodeContents(target);const r=range.getBoundingClientRect(),x=Math.max(5,r.left-5),h=Math.max(36,r.height+12);box=new DOMRect(x,r.top+r.height/2-h/2,Math.min(W-5,r.right+9)-x,h)}}
  if(!inBar&&!holes.some(([l,t,w,h])=>box.left+box.width/2>l&&box.left+box.width/2<l+w&&box.top+box.height/2>t&&box.top+box.height/2<t+h)){holes.push([box.left,box.top,box.width,box.height]);holes.at(-1).own=true}
  if(!inBar&&(box.bottom>card.getBoundingClientRect().top-2||box.top<roof)){tour.noTap=true;ring?.remove();card.querySelector('.meal-tour-try')?.remove();placeMealTour(scroll);return}
  const x=box.left+box.width/2,y=box.top+box.height/2,room=6,frame=!inBar&&holes.find(([l,t,w,h])=>x>l&&x<l+w&&y>t&&y<t+h);
  if(frame){/* the ring never crowds the frame it sits in: they are one, or there's clear space between them (v968, her check) */
   let [l,t,w,h]=frame,r=l+w,b=t+h;
   if(w-box.width<16&&h-box.height<16)box=new DOMRect(l,t,w,h);
   else{l=Math.max(3,Math.min(l,box.left-room));r=Math.min(W-3,Math.max(r,box.right+room));t=Math.max(roof+3,Math.min(t,box.top-room));b=Math.min(card.getBoundingClientRect().top-5,Math.max(b,box.bottom+room));frame.splice(0,4,l,t,r-l,b-t);
    const left=Math.max(box.left,l+room),right=Math.min(box.right,r-room),square=box.width<=44;box=square?new DOMRect(right<box.right?right-box.width:left,box.top,box.width,box.height):new DOMRect(left,box.top,right-left,Math.min(box.bottom,b-room)-box.top)}
  }
  if(!ring){ring=document.createElement('button');ring.type='button';ring.className='meal-tour-tap';ring.setAttribute('aria-label','Try it');ring.onclick=()=>tapTourStep();card.before(ring)}
  /* on the dimmed page the pulse is white, on a lit part green (v971, her check) */ring.classList.toggle('meal-tour-tap-dim',!frame||frame[0]===box.left&&frame[1]===box.top&&frame[2]===box.width&&frame[3]===box.height);
  ring.style.cssText='left:'+box.left+'px;top:'+box.top+'px;width:'+box.width+'px;height:'+box.height+'px';if(inBar){holes.push([box.left,box.top,box.width,box.height]);holes.at(-1).own=true}
 }else{ring?.remove();if(!tour.slide)card.querySelector('.meal-tour-try')?.remove()}
 tourNextLook();tour.holes=holes;tour.bar=navTop-2;drawTour(holes);if(!tour.slide)tourHintIn();
}
function drawTour(holes){
 const tour=mealTour,svg=tour.overlay.querySelector('.meal-tour-dim');
 const shape=(r,rest)=>'<rect x="'+r[0]+'" y="'+r[1]+'" width="'+r[2]+'" height="'+r[3]+'" rx="'+(r[4]??12)+'" '+rest+'/>';
 svg.innerHTML='<mask id="mealTourMask"><rect width="100%" height="100%" fill="#fff"/>'+holes.map(r=>shape(r,(r.own?'class="meal-tour-own" ':'')+'fill="#000"')).join('')+'</mask><rect width="100%" height="100%" fill="#000" fill-opacity="'+(tour.peek?0:.5)+'" mask="url(#mealTourMask)"/>'+holes.map(r=>shape(r,'fill="none" '+(r.own?'class="meal-tour-own" ':r[1]>=tour.bar?'':'class="meal-tour-frame" ')+'stroke="'+(r[5]||'#327453')+'" stroke-width="2.5"')).join('');
}
function endMealTour(){
 const tour=mealTour;if(!tour)return;const was=tour.before;tour.watch.disconnect();clearTimeout(tour.wait);tour.slide=null;window.removeEventListener('resize',placeMealTour);tour.group=false;tour.ending=true;
 if(tour.recipe){mealTour=null;tour.overlay.remove();document.body.classList.remove('meal-tour-on');const back=[...tour.viewer?.cover.querySelectorAll('.recipe-tip-tour,.recipe-collapse-toggle')||[]].find(el=>el.getClientRects().length)||tour.viewer?.close||document.getElementById('help');back?.focus({preventScroll:true});return}
 ({aiTastesOpen,aiPasteOpen,aiOpenCard,aiOpenCardTouched,aiCardRecipe,expandedGroupRecipe}=was);expandedGrocerySources.clear();was.sources.forEach(key=>expandedGrocerySources.add(key));tourPage(tour.home);
 masterSectionExpansion.clear();for(const [key,value]of was.sections)masterSectionExpansion.set(key,value);
 if(tour.name!=='look'){rotationWeekOffset=was.week;mealsEventsOpen=was.events;masterExpandedCategories.clear();was.open.forEach(cat=>masterExpandedCategories.add(cat));was.cards.forEach(key=>expandedPlanCards.add(key));render()}
 window.scrollTo({top:was.scroll,behavior:'instant'});
 mealTour=null;tour.overlay.remove();document.body.classList.remove('meal-tour-on');document.getElementById('help')?.focus({preventScroll:true});
}
function dismissOnboardingHint(){
 if(onboardingHintDismissed)return;
 try{if(window.localStorage.getItem(ONBOARDING_SAMPLE_KEY)!=='true')return}catch(_){return}
 onboardingHintDismissed=true;
 try{window.localStorage.setItem(ONBOARDING_DISMISSED_KEY,'true')}catch(_){/* Keep it dismissed in this tab if storage is unavailable. */}
 document.getElementById('onboardingHint')?.remove();
}
function appendOnboardingHint(parent){
 if(onboardingHintDismissed||!meals.length||allMealsActive||groceryTabActive)return;
 try{
  if(window.localStorage.getItem(ONBOARDING_DISMISSED_KEY)==='true'){onboardingHintDismissed=true;return}
  if(window.localStorage.getItem(ONBOARDING_SAMPLE_KEY)!=='true')return;
 }catch(_){return}
 const hint=document.createElement('aside');hint.id='onboardingHint';hint.className='onboarding-hint';
 const text=document.createElement('p');text.className='onboarding-hint-copy';text.setAttribute('role','status');text.textContent='Sample week loaded! Tap any day to swap meals, or customize your weekday categories anytime.';
 const close=document.createElement('button');close.type='button';close.className='onboarding-dismiss';close.setAttribute('aria-label','Dismiss sample week tip');close.textContent='×';
 close.onclick=dismissOnboardingHint;hint.append(text,close);parent.append(hint);
}
