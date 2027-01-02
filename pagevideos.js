/* THE WORDS AND SCENES OF THE PAGE VIDEOS ("See what this page does", O57, O58). Made to be changed by hand; pagevideo.js plays them.

   TURN A PAGE'S CARD ON: change card:false to card:true at that page below. The card then shows by itself at the top of that page, once for each person.
   With false the video is still there, under the ? (for a recipe: under its three dots).

   CHANGE THE WORDS: say:['Change','the meal.'] is the big text of a scene, one part for each line. Keep a line under about 14 letters, so it fits beside the goose.
   CHANGE THE TIME: secs is how long a scene lasts. Aim for 2 to 4 seconds, and nothing standing still for more than 2.
   A TITLE CARD between parts: {say:['Tidy up','recipes'],title:'2 of 3',secs:1.5} fills the whole screen; title is the small line above the words ('' for none).
   LEAVE A SCENE OUT: delete everything from its { to its }, and the comma. Things that a later scene needs (a card that was opened, a window) must still happen.
   CHANGE WHAT HAPPENS: do is a list of [when, what, which]. When is in seconds from the start of that scene. Which is a name given in the drawing: class="k-meal" is called 'meal'.
     tap          the finger taps it. The two numbers after it move the finger: 0,0 is the top left corner, 1,1 the bottom right
     open close   a part unfolds or folds, and what is below it moves
     show hide    it appears or fades
     up down      a window comes up or goes away
     go back      a new page slides in or away
     dim          it turns gray, like a step that is done
     on off       a switch, a check, a choice
     text type    [1,'text','name','new words'] changes the words; type writes them letter by letter
     drag scroll  [1,'drag','name',[right,down]] and [1,'scroll','name',how far up]
     count        a timer counts down from that many seconds
     clock        a timer counts up from 0:00
   THE RULE (Elisabeth, 2026-12-31): a video shows what you can do, never how the app works. The page itself only briefly, then one feature at a time.
   AFTER A CHANGE: run  python3 scripts/copy_page_videos.py  (it copies the words into meal-rotation-test.html), raise SHELL_VERSION in service-worker.js, and push. Only made-up recipes and lists here. */
const pvSvg=(name,size=18)=>'<svg viewBox="0 0 24 24" width="'+size+'" height="'+size+'" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round">'+({calendar:weekCalendarArtwork,check:'<path d="M5 12l4 4L19 6"/>',x:'<path d="M6 6l12 12M18 6 6 18"/>',split:'<rect x="4" y="3" width="16" height="18" rx="2"/><path d="M4 12h16"/>',bulb:'<path d="M9 18h6M10 21h4M8.5 15.5a6 6 0 1 1 7 0c-.6.5-1 1.300-1 2.500h-5c0-1.200-.4-2-1-2.500z"/>',timer:'<circle cx="12" cy="14" r="7.5"/><path d="M12 10v4l2.5 1.5M9.5 2.5h5M12 2.5v4M18 6.5l1.5 1.5"/>',share:'<path d="M12 15V3M8 6.5 12 3l4 3.5M6 11H5v10h14V11h-1"/>',note:'<rect x="5" y="3" width="14" height="18" rx="2"/><path d="M3 8h4M3 12h4M3 16h4M11 8h5M11 12h5"/>',photo:'<rect x="3" y="4" width="18" height="16" rx="2"/><circle cx="8.5" cy="9.5" r="1.5"/><path d="m4 18 5-5 4 4 3-3 5 5"/>',file:'<path d="M6 3h8l4 4v14H6zM14 3v4h4"/>',jar:'<path d="M9 3h6v3H9z"/><path d="M8 6h8l1.5 3v10a2 2 0 0 1-2 2h-7a2 2 0 0 1-2-2V9z"/><path d="M9.5 13.5h5"/>',columns:'<rect x="3" y="4" width="7.5" height="16" rx="1.5"/><rect x="13.5" y="4" width="7.5" height="16" rx="1.5"/>',grip:'<path d="M8 5h.01M16 5h.01M8 12h.01M16 12h.01M8 19h.01M16 19h.01" stroke-width="3.4"/>',open:'<path d="M14 4h6v6M20 4l-9 9"/><path d="M18 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5"/>',merge:'<path d="m8 6 4-4 4 4"/><path d="M12 2v10.3a4 4 0 0 1-1.172 2.872L4 22"/><path d="m20 22-5-5"/>',groups:'<rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><path d="M17.5 14v7M14 17.5h7"/>'}[name]||appIconSvg[name]||'')+'</svg>';
const PV_ARROW='<svg class="pv-arrow" viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="m6 9 6 6 6-6"/></svg>',PV_HEART='<svg class="pv-heart" viewBox="0 0 24 24" width="18" height="18" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M20.8 4.6a5.5 5.5 0 0 0-7.8 0L12 5.7l-1.1-1.1a5.5 5.5 0 0 0-7.8 7.8L12 21l8.8-8.6a5.5 5.5 0 0 0 0-7.8z"/></svg>';
const PV_STAR='<svg viewBox="0 0 24 24" width="24" height="24" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"><path d="m12 3.5 2.6 5.4 5.9.8-4.3 4.1 1 5.9L12 16.9l-5.2 2.8 1-5.9L3.5 9.7l5.9-.8z"/></svg>';
/* the drawn parts; k is the name the scenes use */
const pvTitle=(text,right='')=>'<div class="pv-title"><span>'+text+'</span>'+right+'</div>',pvTabs=tabs=>'<div class="pv-tabs">'+tabs.map(([text,on,k])=>'<b class="k-'+(k||'')+(on?' pv-on':'')+'">'+text+'</b>').join('')+'</div>';
const pvFold=(k,html,cls='')=>'<div class="pv-fold k-'+k+' '+cls+'"><div>'+html+'</div></div>',pvAct=(icon,text,k='')=>'<div class="pv-act k-'+k+'">'+(icon==='heart'?PV_HEART:icon==='adjust'?needsTweakingIconSvg().replace('<svg','<svg width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.8"'):pvSvg(icon))+'<span class="k-'+k+'-word">'+text+'</span></div>';
/* S491: Adjust first, then Favorite. S479: someone who picks every meal has no Favorite on a card */
const pvLast=(k='')=>pvAct('adjust','Adjust')+(k&&appPlansMeals()?pvAct('heart','Favorite',k):'');
const pvOk=k=>'<div class="pv-check"><span class="k-'+k+'">'+pvSvg('check',24)+'</span></div>',pvWindow=(k,title,html,cls='')=>'<div class="pv-window k-'+k+' '+cls+'"><strong>'+title+'</strong>'+html+'</div>';
const pvMenu=(icon,text,k='')=>'<div class="pv-menu k-'+k+'">'+pvSvg(icon,20)+'<span>'+text+'</span></div>',pvSwitch=k=>'<span class="pv-switch k-'+k+'"><i></i></span>',pvField=(k,hint)=>'<div class="pv-field"><span class="k-'+k+'">'+hint+'</span></div>',pvPlus=k=>'<div class="pv-plus k-'+k+'">'+pvSvg('add',22)+'</div>',pvDots=k=>'<span class="pv-dots k-'+k+'">•••</span>';
const pvDay=i=>orderedDays()[i],pvColor=i=>colorForDay(pvDay(i)),pvPill=(i,k='')=>'<em class="pv-pill k-'+k+'" style="background:'+pvColor(i)+'">'+pvDay(i).slice(0,3)+'</em>';

/* where you come from, for a page that is not on its own in the bottom bar: the page before it, with the thing to tap (k-way). In the first scene: tap way, then hide front */
const pvFront=html=>'<div class="pv-front k-front">'+html+'</div>';
const pvFrontMeals=way=>pvTitle('This Week’s Dinners')+pvTabs([['This week',true],['Next week']])+'<div class="pv-list">'+[['Pasta','Tomato basil pasta'],['Tacos','Fish stick tacos'],['Soup','Turkey and bean chili'],['Stir-fry','Beef and snap pea stir-fry'],['Pizza','Barbecue chicken pizza'],['Burgers','Turkey burgers'],['Grill','Grilled chicken with corn']].map(([group,name],i)=>'<div class="pv-card" style="background:'+pvColor(i)+'"><div class="pv-day">'+pvDay(i).slice(0,3)+'</div><div class="pv-what"><small>'+group+'</small><div class="pv-names"><span'+(i===1&&way?' class="k-way"':'')+'>'+name+'</span></div></div>'+PV_ARROW+'</div>').join('')+'</div>';

/* the link at the end of a video goes to the next one here, in the order you would use the pages; the second word is what the link calls it. The last one has no link */
const PAGE_VIDEO_ORDER=[['meals','Meals'],['recipes','Recipes'],['helpers','Three handy helpers'],['recipe','A recipe’s page'],['groceries','Groceries'],['notes','Kitchen notes'],['ai','Ask AI']];

/* the new groups in the Regroup your meals scene: name, how many, a few recipes, nights */
const PV_NEW_GROUPS=[['Easy weekend',6,'Skillet ziti, Pulled pork',['Saturday','Sunday']],['Latin',6,'Fish tacos, Carne asada',['Monday','Friday']],['Soup',4,'Minestrone, Chicken noodle soup',['Wednesday']],['Asian',5,'Beef and broccoli, Ramen',['Tuesday','Thursday']]];
function pvDays(days){return appPlansMeals()?'<span class="pv-end" style="white-space:nowrap;display:flex;gap:3px">'+days.map(d=>pvPill(orderedDays().indexOf(d))).join('')+'</span>':''}
const PAGE_VIDEOS={

meals:{card:true,
 page:()=>pvTitle('This Week’s Dinners')+pvTabs([['This week',true],['Next week']])+'<div class="pv-list'+(appPlansMeals()?'':' pv-own')+'">'+[['Pasta','Tomato basil pasta'],['Tacos','Fish stick tacos'],['Soup','Turkey and bean chili'],['Stir-fry','Beef and snap pea stir-fry'],['Pizza','Barbecue chicken pizza'],['Burgers','Turkey burgers'],['Grill','Grilled chicken with corn']].map(([group,name],i)=>
  '<div class="pv-card pv-in'+(i===2?' k-meal':'')+'" style="background:'+pvColor(i)+'"><div class="pv-day">'+pvDay(i).slice(0,3)+'</div><div class="pv-what"><small>'+group+'</small><div class="pv-names"><span'+(i===2?' class="k-now"':'')+'>'+name+'</span>'+(i===2?'<span class="k-new">Potato and corn chowder</span>':'')+'</div></div>'+PV_ARROW+
  (i===2?pvFold('meal-open','<div class="pv-actions">'+pvAct('rename','Edit recipe')+pvAct('grocery','Groceries','groceries')+pvAct('shuffle','Change meal','change')+pvAct('scale','Scale')+pvAct('skip-meal','Empty day')+pvLast('favorite')+'<div class="pv-sides"><b>Sides</b><span class="pv-side k-side">Garlic bread</span><span class="k-side-add">'+pvSvg('add')+'</span></div></div>'):'')+'</div>').join('')+'</div>',
 more:()=>pvWindow('picker','Choose '+pvDay(2)+'’s meal','<div class="pv-group">Soup</div><div class="pv-row pv-on k-pick-1" style="--day:'+pvColor(2)+'">Turkey and bean chili</div><div class="pv-row">Chicken noodle soup</div><div class="pv-row k-pick-3" style="--day:'+pvColor(2)+'">Potato and corn chowder</div>'+pvOk('picked'))+
  pvWindow('shop','Edit groceries',['4 slices bacon, chopped','1 onion, diced','4 potatoes, peeled and diced','4 cups chicken broth','3 cups frozen corn'].map((text,i)=>'<div class="pv-line-row k-item-'+i+'">'+pvSwitch('switch-'+i)+'<span>'+text+'</span></div>').join('')+pvOk('shopped'))+
  '<div class="pv-screen k-recipe"><div class="pv-name">Potato and corn chowder</div><strong>Ingredients</strong>'+['4 slices bacon, chopped','1 onion, diced','4 potatoes, peeled and diced','4 cups chicken broth','3 cups frozen corn','1 cup heavy cream'].map(text=>'<div class="pv-line pv-late">'+text+'</div>').join('')+'<strong class="pv-late">Steps</strong>'+['Cook the bacon in a soup pot over medium heat for 6 minutes until crisp.','Add the onion and cook for 5 minutes.','Add the potatoes and broth, and simmer for 15 minutes.'].map((text,i)=>'<div class="pv-line pv-step pv-late">'+(i+1)+'. '+text+'</div>').join('')+'</div>',
 get scenes(){return [
  {say:['This is','your week.'],secs:1.5},
  {say:['Change','the meal.'],secs:4.4,do:[[.8,'tap','meal',.94,.5],[1.05,'open','meal-open'],[1.9,'tap','change',.35],[2.15,'up','picker'],[3.1,'tap','pick-3',.4],[3.15,'off','pick-1'],[3.15,'on','pick-3'],[3.7,'tap','picked'],[3.75,'down','picker'],[3.85,'hide','now'],[3.85,'show','new']]},
  /* S479: someone who picks every meal has no Favorite, so the video goes on without this scene */
  ...(appPlansMeals()?[{say:['Favorites','come up','more often.'],secs:2.8,do:[[1,'tap','favorite',.4],[1,'on','favorite'],[1,'text','favorite-word','Unfavorite']]}]:[]),
  {say:['Edit the','grocery list.'],secs:3.5,do:[[.8,'tap','groceries',.4],[1.05,'up','shop'],[2.15,'tap','switch-1'],[2.15,'off','switch-1'],[2.15,'off','item-1'],[2.9,'tap','shopped'],[2.95,'down','shop']]},
  {say:['Add a','side dish.'],secs:2,do:[[.75,'tap','side-add'],[.85,'show','side']]},
  {say:['Open it','and cook.'],secs:3.1,do:[[.8,'tap','new'],[1.05,'go','recipe']]},
 ]}},

recipes:{card:false,
 page:()=>pvTitle('Recipes','<span class="k-filter pv-end">'+pvSvg('filter',22)+'</span>')+pvTabs([['Groups',true,'tab-groups'],['All recipes',false,'tab-all'],['Kitchen notes']])+
  '<div class="pv-list k-groups">'+[['Pasta',3],['Tacos',3],['Sheet Pan',3],['Stir-Fry',3],['Pizza Night',3],['Grill',3],['Soup',3]].map(([name,count],i)=>'<div class="pv-box pv-in'+(i===1?' k-tacos':'')+'"><div class="pv-box-top"><b>'+name+' (<span'+(i===1?' class="k-count"':'')+'>'+count+'</span>)</b>'+(appPlansMeals()?pvPill(i):'')+PV_ARROW+'</div>'+
   (i===1?pvFold('tacos-open','<div class="pv-sub">In rotation (<span class="k-count-on">3</span>)</div>'+
    pvFold('link-row','<div class="pv-thin">Lemon chicken tacos</div>')+
    pvFold('paused-row','<div class="pv-thin pv-lit k-recipe" style="background:'+pvColor(1)+'">Fish stick tacos<em class="pv-when k-when"></em>'+PV_ARROW+pvFold('recipe-open','<div class="pv-actions pv-wide">'+pvAct('rename','Edit recipe')+pvAct('grocery','Groceries')+pvAct('calendar','Schedule','schedule')+pvAct('scale','Scale')+pvAct('pause','Pause','pause')+pvLast()+'</div>')+'</div>')+
    '<div class="pv-thin">Ground beef tacos</div><div class="pv-thin">Black bean tacos</div><div class="pv-sub">Paused (<span class="k-count-off">0</span>)</div>'):'')+'</div>').join('')+'</div>'+
  '<div class="pv-list k-everything">'+[['Barbecue chicken pizza',1],['Beef and snap pea stir-fry',1],['Black bean tacos'],['Chicken noodle soup'],['Fish stick tacos',1],['Grilled chicken with corn'],['Ground beef tacos',1],['Potato and corn chowder'],['Tomato basil pasta',1]].map(([name,quick])=>{const row='<div class="pv-line-row pv-all">'+name+(quick?'<em class="pv-when">30 min</em>':'')+'</div>';return quick?row:pvFold('slow',row)}).join('')+'</div>'+pvPlus('plus'),
 more:()=>pvWindow('days','Schedule Fish stick tacos',[2,3,4,5].map(i=>'<div class="pv-line-row pv-pick k-day-'+i+'"><i class="pv-round"></i><em class="pv-pill pv-long" style="background:'+pvColor(i)+'">'+pvDay(i)+'</em></div>').join('')+pvOk('days-ok'))+
  pvWindow('ways','Add a recipe',pvMenu('rename','Type it in')+pvMenu('link','Website link','link')+pvMenu('photo','Photo')+pvMenu('linespen','Paste text')+pvMenu('file','Recipe file'),'pv-sheet')+
  pvWindow('site','Website link',pvField('address','https://…')+'<div class="pv-button k-review">Review recipe</div>')+
  pvWindow('filters','Filter recipes','<div class="pv-chips">'+['Never cooked','Quick (30 minutes or less)','Not cooked in 2+ months',...(appPlansMeals()?['Favorites']:[]),'4 stars and up'].map((text,i)=>'<span class="pv-chip'+(i===1?' k-quick':'')+'">'+text+'</span>').join('')+'</div>'+pvOk('filtered'),'pv-sheet'),
 scenes:[
  {say:['All your','recipes.'],secs:1.5},
  {say:['Plan it for','any day.'],secs:5.3,do:[[.8,'tap','tacos',.93,.5],[1.05,'open','tacos-open'],[1.75,'tap','recipe',.93,.5],[2,'open','recipe-open'],[2.75,'tap','schedule',.4],[3,'up','days'],[3.85,'tap','day-4',.4],[3.85,'on','day-4'],[4.4,'tap','days-ok'],[4.45,'down','days'],[4.6,'text','when',()=>pvDay(4).slice(0,3)]]},
  {say:['Pause one','for a while.'],secs:2.3,do:[[.7,'tap','pause',.4],[1.1,'close','paused-row'],[1.2,'text','count-on','2'],[1.2,'text','count-off','1']]},
  {say:['Add one','from a link.'],secs:4.7,do:[[.8,'tap','plus'],[1.05,'up','ways'],[1.8,'tap','link',.3],[1.85,'down','ways'],[2.05,'up','site'],[2.35,'type','address','easytacos.example/lemon'],[3.65,'tap','review'],[3.7,'down','site'],[3.9,'open','link-row'],[3.9,'text','count-on','3'],[3.9,'text','count','4']]},
  {say:['Find a','quick one.'],secs:3.8,do:[[.5,'tap','tab-all'],[.5,'off','tab-groups'],[.5,'on','tab-all'],[.5,'hide','groups'],[.5,'show','everything'],[1.2,'tap','filter'],[1.45,'up','filters'],[2.25,'tap','quick'],[2.25,'on','quick'],[2.8,'tap','filtered'],[2.85,'down','filters'],[3,'close','slow']]},
 ]},

/* the second video under the ? on Recipes, "See three handy helpers": what the three dots there hold (Elisabeth: "somewhat hidden, but I think fairly useful") */
helpers:{card:false,
 page:()=>{const box=(name,count,right='',k='',more='')=>'<div class="pv-box pv-in k-'+k+'"><div class="pv-box-top"><b>'+name+' (<span class="k-'+k+'-count">'+count+'</span>)</b>'+right+PV_ARROW+'</div>'+more+'</div>',day=i=>appPlansMeals()?pvPill(i):'';
  return '<div class="pv-all-page k-all">'+pvTitle('Recipes','<span class="pv-end">'+pvDots('dots')+'</span>')+pvTabs([['Groups',true],['All recipes'],['Kitchen notes']])+'<div class="pv-list">'+pvFold('new-group',PV_NEW_GROUPS.map(([name,count,,days])=>box(name,count,pvDays(days))).join('').replaceAll(' pv-in',''))+pvFold('old-group',['Pasta','Tacos','Sheet Pan','Stir-Fry','Pizza Night','Grill','Soup'].map((name,i)=>box(name,3,day(i))).join(''))+
   '<div class="pv-part-name">Other meal groups</div>'+box('Drinks',4)+box('Mixes',2,pvDots(''),'mixes','<div class="pv-sub">In rotation (<span class="k-mixes-on">2</span>)</div><div class="pv-thin">Blackened chicken Mix</div><div class="pv-thin">Fajita Mix</div>'+'<div>'+pvFold('new-mix','<div class="pv-thin pv-lit k-mix">Taco soup Mix'+PV_ARROW+'</div>')+'</div>').replace('pv-box pv-in k-mixes','pv-box pv-in pv-unfolded k-mixes')+'</div></div>'},
 more:()=>{const pick=(k,name,small='')=>'<div class="pv-line-row pv-pick'+(small?' pv-two':'')+' k-'+k+'"><i class="pv-square pv-tick">'+pvSvg('check',13)+'</i><span>'+name+(small?'<small>'+small+'</small>':'')+'</span></div>',job=(name,small,count,k='')=>'<div class="pv-box pv-job k-'+k+'"><span><b>'+name+'</b><small>'+small+'</small></span><em>'+count+'</em>'+PV_ARROW+'</div>',dup=(kind,why,rows,foot='')=>'<div class="pv-box pv-dup"><div class="pv-dup-top"><b'+(why?' class="pv-same"':'')+'>'+kind+'</b><small>'+why+'</small>'+pvSvg('merge',19)+pvSvg('x',19)+'</div>'+rows.map(([name,small,k=''])=>'<div class="pv-dup-row"><span>'+name+'<small>'+small+'</small></span><i class="k-trash-'+k+'">'+pvSvg('delete',21)+'</i></div>').join('')+foot+'</div>',back=name=>'<div class="pv-name pv-back-name">'+PV_ARROW+name+'</div>';
  return '<div class="pv-screen k-jar"><div class="pv-name">Taco soup Mix</div><strong>Ingredients</strong><div class="pv-batches pv-late">Make enough for <i>−</i><b>8</b><i>+</i> batches</div>'+['About ¾ cup in all','','5½ tbsp chili powder','2½ tbsp ground cumin','2½ tbsp paprika','2½ tbsp dried oregano'].map(text=>'<div class="pv-line pv-late"'+(text?'':' style="height:8px"')+'>'+text+'</div>').join('')+'<strong class="pv-late" style="margin-top:12px">Use</strong><div class="pv-line pv-use-line pv-late">About 1½ tbsp per batch of Taco soup.<span class="k-use">'+pvSvg('open',17)+'</span></div><div class="pv-line-row pv-pick pv-late k-made"><i class="pv-square pv-tick">'+pvSvg('check',13)+'</i><span>Mark as made</span></div></div>'+
   '<div class="pv-screen k-soup"><div class="pv-name">Taco soup</div><strong>Ingredients</strong><div class="pv-line pv-late">1 lb ground beef</div><div class="pv-line pv-mark k-mix-line">1½ tbsp Taco soup Mix</div><div class="pv-line pv-late">2 cans black beans</div><div class="pv-line pv-late">4 cups beef broth</div><strong style="margin-top:12px">Steps</strong><div class="pv-line pv-late">1. Brown the beef.</div><div class="pv-line pv-mark k-mix-step">2. Stir in the Taco soup Mix.</div><div class="pv-line pv-step pv-late">3. Add the beans and broth. Simmer for 20 minutes.</div></div>'+
   '<div class="pv-screen k-tidy">'+back('Tidy up recipes')+job('Possible duplicates','1 is an exact copy',2,'dups-row')+job('Missing steps','Has ingredients, but no steps',3)+job('Names to clean up','Drops extra words, such as “Recipe”',4)+'</div>'+
   '<div class="pv-screen k-dups"><div class="pv-toast k-deleted">Deleted Banana bread<b>Undo</b></div>'+back('Possible duplicates')+pvFold('copies',dup('Identical','Same ingredients and steps',[['Banana bread','Sweets · 7 ingredients','one'],['Banana bread','Sweets · 7 ingredients','two']]))+dup('Similar','',[['Potato soup','Soup · 6 ingredients'],['Easy potato soup','Soup · 7 ingredients']],'<div class="pv-only"><b>Only in the second</b><br>2 slices bacon</div>')+'</div>'+
   pvWindow('spices','Find spice mixes','<div class="pv-pick-part">In rotation</div>'+pick('spice-1','Taco soup','chili powder, cumin, paprika, oregano')+pick('spice-2','White bean chili','cumin, coriander, oregano')+'<div class="pv-pick-part">Paused</div>'+pick('spice-3','Pot roast','onion powder, thyme, salt')+pvOk('spiced'))+
   pvWindow('group','Your 4 new groups',PV_NEW_GROUPS.map(([name,count,some,days])=>'<div class="pv-line-row pv-pick pv-two"><span>'+name+' ('+count+')<small>'+some+'</small></span>'+pvDays(days)+'</div>').join('')+'<div class="pv-button k-add-group">Use these groups</div>')+
   pvWindow('menu','Recipes',pvMenu('columns','Two column view')+pvMenu('grip','Reorder groups')+pvMenu('chef','Tidy up recipes','tidy-row')+pvMenu('jar','Find spice mixes','find')+pvMenu('groups','Regroup your meals','groups-row'),'pv-sheet')},
 scenes:[
  {say:['Three handy','helpers.'],title:'',secs:1.4},
  {say:['Find spice','mixes'],title:'1 of 3',secs:1.5},
  {say:['Mix spices','ahead.'],secs:5.5,do:[[.8,'tap','dots'],[1.05,'up','menu'],[1.9,'tap','find',.3],[1.95,'down','menu'],[2.15,'up','spices'],[3.2,'tap','spice-1',.3],[3.2,'on','spice-1'],[3.8,'tap','spiced'],[3.85,'down','spices'],[4,'scroll','all',420],[4.55,'open','new-mix'],[4.55,'text','mixes-count','3'],[4.55,'text','mixes-on','3']]},
  {say:['Enough for','a whole jar.'],secs:3.1,do:[[.8,'tap','mix',.4],[1.05,'go','jar']]},
  {say:['Made it?','Mark it.'],secs:1.9,do:[[.7,'tap','made',.3],[.7,'on','made']]},
  {say:['Your recipe','asks for it.'],secs:3.8,do:[[.8,'tap','use'],[1.05,'go','soup'],[1.8,'on','mix-line'],[2.6,'on','mix-step']]},
  {say:['Tidy up','recipes'],title:'2 of 3',secs:1.5,do:[[.5,'back','soup'],[.5,'back','jar'],[.5,'scroll','all',0]]},
  {say:['Delete your','duplicates.'],secs:6.6,do:[[1,'tap','dots'],[1.25,'up','menu'],[2,'tap','tidy-row',.3],[2.05,'down','menu'],[2.25,'go','tidy'],[3.15,'tap','dups-row',.4],[3.4,'go','dups'],[4.9,'tap','trash-two'],[5.05,'close','copies'],[5.1,'show','deleted']]},
  {say:['Regroup','your meals'],title:'3 of 3',secs:1.5,do:[[.5,'back','dups'],[.5,'back','tidy']]},
  {say:['Set up fresh','groups.'],secs:5.2,do:[[.8,'tap','dots'],[1.05,'up','menu'],[1.8,'tap','groups-row',.3],[1.85,'down','menu'],[2.05,'up','group'],[3.7,'tap','add-group'],[3.75,'down','group'],[3.95,'close','old-group'],[3.95,'open','new-group']]},
 ]},

groceries:{card:false,
 page:()=>{const row=(text,k,cls='')=>'<div class="pv-line-row pv-buy k-'+k+' '+cls+'"><i class="pv-square">'+pvSvg('check',14)+'</i><span class="k-'+k+'-word">'+text+'</span></div>',part=(name,rows)=>'<div class="pv-part pv-in"><b>'+name+'</b>'+rows+'</div>';
  return pvTitle('Shopping List')+'<div class="pv-week k-week"><span class="k-week-word">This week · Jan 11 – 17</span>'+PV_ARROW+'</div>'+pvTabs([['All',true,'all'],['Supermarket'],['Warehouse',false,'warehouse']])+'<div class="pv-list pv-low">'+
   pvFold('store-1',part('Produce',row('2 pints cherry tomatoes','tomatoes')+row('3 bell peppers','peppers')+row('2 limes','limes')+row('3 cups shredded cabbage','cabbage')))+pvFold('store-2',pvFold('towels',part('Household',row('Paper towels','towel').replace('pv-in',''))))+
   part('Meat',row('1½ lb chicken thighs','chicken')+row('1 lb ground beef','beef')+pvFold('next-1',row('2 lb pork shoulder','pork')))+part('Pantry',row('1½ cups rice','rice')+row('12 oz spaghetti','spaghetti')+pvFold('next-2',row('2 cans black beans','beans')))+'</div>'+pvPlus('plus')},
 more:()=>pvWindow('add','Add grocery item',pvField('item','e.g. 2 cartons oat milk, bread')+'<div class="pv-line-row pv-plain">'+pvSwitch('repeat')+'<span>Repeat weekly</span></div>'+pvOk('added'))+
  pvWindow('weeks','Shopping for',[['This week','Jan 11 – 17','week-1'],['Next week','Jan 18 – 24','week-2'],['Both weeks','Jan 11 – 24','week-3']].map(([text,dates,k],i)=>'<div class="pv-line-row pv-pick k-'+k+(i?'':' pv-on')+'"><i class="pv-round"></i><span>'+text+'</span><em class="pv-when">'+dates+'</em></div>').join(''),'pv-sheet'),
 scenes:[
  {say:['Your list','writes itself.'],secs:1.6},
  {say:['Check off','as you shop.'],secs:2.4,do:[[.5,'tap','tomatoes',.05],[.5,'on','tomatoes'],[1.1,'tap','peppers',.05],[1.1,'on','peppers'],[1.7,'tap','limes',.05],[1.7,'on','limes']]},
  {say:['Add what','you need.'],secs:4.7,do:[[.8,'tap','plus'],[1.05,'up','add'],[1.45,'type','item','Paper towels'],[2.5,'tap','repeat'],[2.5,'on','repeat'],[3.3,'tap','added'],[3.35,'down','add'],[3.55,'open','towels']]},
  {say:['A list for','each store.'],secs:2.6,do:[[.6,'tap','warehouse'],[.6,'off','all'],[.6,'on','warehouse'],[.65,'close','store-1'],[.65,'close','store-2']]},
  {say:['Shop for','two weeks.'],secs:3.9,do:[[.8,'tap','week',.3],[1.05,'up','weeks'],[2,'tap','week-3',.3],[2,'off','week-1'],[2,'on','week-3'],[2.35,'down','weeks'],[2.45,'text','week-word','Both weeks · Jan 11 – 24'],[2.6,'open','next-1'],[2.6,'open','next-2'],[2.6,'text','chicken-word','3 lb chicken thighs'],[2.6,'text','beef-word','2 lb ground beef'],[2.6,'text','rice-word','3 cups rice']]},
 ]},

recipe:{card:false,
 page:()=>{const item=(text,k)=>'<div class="pv-line pv-need k-'+k+'">'+text+'</div>',step=(n,text,k,timer='')=>'<div class="pv-line pv-step pv-do k-'+k+'"><b>'+n+'.</b><span>'+text+'</span>'+timer+'</div>';
  return '<div class="pv-top"><span>'+pvSvg('x',22)+'</span><b>Fish stick tacos</b>'+pvDots('dots')+'<span class="k-arrow">'+PV_ARROW+'</span></div>'+pvFold('tools','<div class="pv-tools"><span class="k-split">'+pvSvg('split',22)+'</span>'+pvSvg('bulb',22)+pvSvg('note',22)+pvSvg('settings',22)+'</div>')+pvFold('clock','<div class="pv-clock"><span class="k-minutes">12:00</span>'+pvSvg('pause',22)+'</div>')+
   '<div class="pv-cook"><strong class="pv-in">Ingredients <em class="k-for">For step 1</em></strong><div class="pv-in">'+item('<span class="k-a1">12</span> fish sticks','need-1')+pvFold('rest','<div class="k-need-2 pv-need pv-line"><span class="k-a2">2</span> cups shredded cabbage</div><div class="k-need-2 pv-need pv-line"><span class="k-a3">¼</span> cup sour cream</div><div class="k-need-2 pv-need pv-line"><span class="k-a4">1 lime</span></div>')+pvFold('rest-2','<div class="pv-line"><span class="k-a5">8</span> small tortillas</div><div class="pv-line"><span class="k-a6">1 avocado</span>, sliced</div>')+'</div><strong class="pv-in">Steps</strong><div class="pv-in">'+
   step(1,'Bake the fish sticks for 12 minutes, until crisp.','step-1','<span class="pv-end k-timer">'+pvSvg('timer',22)+'</span>')+step(2,'Mix the cabbage with the sour cream and lime juice.','step-2')+step(3,'Warm the tortillas and fill them.','step-3')+'</div></div>'},
 more:()=>pvFront(pvFrontMeals(true))+pvWindow('menu','Fish stick tacos',pvMenu('rename','Edit recipe')+pvMenu('scale','Scale recipe','scale')+pvMenu('calendar','Schedule recipe')+pvMenu('share','Share recipe','share')+'<div class="pv-menu"><span>Rating</span><span class="pv-stars">'+[1,2,3,4,5].map(i=>'<i class="pv-star k-stars'+(i===5?' k-star-5':'')+'">'+PV_STAR+'</i>').join('')+'</span></div>','pv-sheet')+
  pvWindow('sizes','Scale Fish stick tacos','<div class="pv-sizes">'+['½×','1×','1½×','2×','3×'].map((text,i)=>'<span class="k-size-'+i+(i===1?' pv-on':'')+'">'+text+'</span>').join('')+'</div>'+pvOk('sized'))+
  pvWindow('send','Share recipe',pvMenu('link','Send a link','send-link')+pvMenu('linespen','Send as text'),'pv-sheet'),
 scenes:[
  {say:['Everything','to cook it.'],secs:2.5,do:[[.95,'tap','way'],[1.2,'hide','front']]},
  {say:['Cook for two','or for eight.'],secs:4.5,do:[[.8,'tap','dots'],[1.05,'up','menu'],[1.8,'tap','scale',.3],[1.85,'down','menu'],[2.05,'up','sizes'],[2.8,'tap','size-3'],[2.8,'off','size-1'],[2.8,'on','size-3'],[3.3,'tap','sized'],[3.35,'down','sizes'],[3.55,'text','a1','24'],[3.55,'text','a2','4'],[3.55,'text','a3','½'],[3.55,'text','a4','2 limes'],[3.55,'text','a5','16'],[3.55,'text','a6','2 avocados']]},
  {say:['Go one step','at a time.'],secs:4.5,do:[[.8,'tap','arrow'],[1.05,'open','tools'],[1.8,'tap','split'],[1.9,'close','rest-2'],[1.9,'show','for'],[1.9,'on','need-1'],[1.9,'on','step-1'],[3.2,'tap','step-1',.4],[3.25,'text','for','For step 2'],[3.25,'off','need-1'],[3.25,'on','need-2'],[3.25,'off','step-1'],[3.25,'dim','step-1'],[3.25,'on','step-2']]},
  {say:['Start the','step’s timer.'],secs:2.7,do:[[.8,'tap','timer'],[1.05,'open','clock'],[1.3,'count','minutes',720]]},
  {say:['Rate it when','you’re done.'],secs:2.7,do:[[.8,'tap','dots'],[1.05,'up','menu'],[1.8,'tap','star-5'],[1.8,'on','stars']]},
  {say:['Send it to','a friend.'],secs:2.8,do:[[.8,'tap','share',.3],[.85,'down','menu'],[1.05,'up','send'],[2,'tap','send-link',.3],[2.05,'down','send']]},
 ]},

notes:{card:false,
 page:()=>pvTitle('Recipes')+pvTabs([['Groups'],['All recipes'],['Kitchen notes',true]])+'<div class="pv-list">'+pvFold('mine','<div class="pv-box pv-note">'+pvSvg('note')+'<b>Pie crust tips</b></div>')+[['Safe cooking temperatures','safe'],['How long food keeps'],['Cups, spoons, ounces and grams'],['Oven temperatures'],['Common substitutions','swaps'],['Cooking rice and grains'],['Slow cooker times']].map(([text,k=''])=>'<div class="pv-box pv-note pv-in k-'+k+'">'+pvSvg('note')+'<b>'+text+'</b></div>').join('')+'</div>'+pvPlus('plus'),
 more:()=>{const table=(k,title,close,rows,lit)=>pvWindow(k,title+'<span class="pv-end k-'+close+'">'+pvSvg('x',22)+'</span>',rows.map(([a,b],i)=>'<div class="pv-table'+(i===lit?' k-'+k+'-row':'')+'"><span>'+a+'</span><span>'+b+'</span></div>').join(''),'pv-sheet');
  return pvFront(pvTitle('Recipes')+pvTabs([['Groups',true],['All recipes'],['Kitchen notes',false,'way']])+'<div class="pv-list">'+['Pasta','Tacos','Sheet Pan','Stir-Fry','Pizza Night','Grill','Soup'].map((name,i)=>'<div class="pv-box"><div class="pv-box-top"><b>'+name+' (3)</b>'+(appPlansMeals()?pvPill(i):'')+PV_ARROW+'</div></div>').join('')+'</div>')+table('temps','Safe cooking temperatures','temps-x',[['Chicken and turkey','165°F (74°C)'],['Steaks and chops','145°F (63°C)'],['Ground beef','160°F (71°C)'],['Fish','145°F (63°C)']],0)+table('swap','Common substitutions','swap-x',[['1 cup sour cream','1 cup plain yogurt'],['1 cup half-and-half','1 cup evaporated milk'],['1 egg, in baking','1 tbsp ground flaxseed + 3 tbsp water'],['1 tbsp fresh herbs','1 tsp dried herbs']],0)+
   pvWindow('new','New note','<small>Name</small>'+pvField('new-name','')+'<small>Notes</small>'+pvField('new-text','')+pvOk('new-ok'))},
 scenes:[
  {say:['Kitchen','answers.'],secs:2.4,do:[[.95,'tap','way'],[1.2,'hide','front']]},
  {say:['How hot?','Look here.'],secs:3.5,do:[[.8,'tap','safe',.4],[1.05,'up','temps'],[1.65,'on','temps-row'],[2.85,'tap','temps-x'],[2.9,'down','temps']]},
  {say:['Out of it?','Swap it.'],secs:3.5,do:[[.8,'tap','swaps',.4],[1.05,'up','swap'],[1.65,'on','swap-row'],[2.95,'tap','swap-x'],[3,'down','swap']]},
  {say:['Write down','your own.'],secs:4.7,do:[[.8,'tap','plus'],[1.05,'up','new'],[1.45,'type','new-name','Pie crust tips'],[2.3,'type','new-text','Keep the butter cold.'],[3.6,'tap','new-ok'],[3.65,'down','new'],[3.8,'open','mine']]},
 ]},

ai:{card:false,
 page:()=>{const send='<div class="pv-button k-send">'+(aiTargetKey()==='copy'?'Copy request':'Open in '+aiTargetName())+'</div>',box=(icon,text,k='',html='')=>'<div class="pv-box pv-in k-'+k+'"><div class="pv-box-top">'+pvSvg(icon)+'<b>'+text+'</b>'+PV_ARROW+'</div>'+(html?pvFold(k+'-open','<div class="pv-ask">'+html+'</div>'):'')+'</div>';
  return '<div class="k-asks">'+pvTitle('Ask AI')+'<div class="pv-list pv-high">'+box('fridge','What’s in my fridge','fridge',pvField('have','What do you have?')+send.replace('k-send','k-send-1'))+box('chef','New recipe idea')+box('linespen','Get a recipe')+box('rename','Change a recipe','change',pvField('which','Search your recipes')+pvField('how','What should change?')+send.replace('k-send','k-send-2'))+box('cartx','Out of an ingredient','out',pvField('out-which','Search your recipes')+pvFold('out-list',['2 cups shredded cabbage','¼ cup sour cream','1 lime'].map((text,i)=>'<div class="pv-line-row k-gone-'+i+'"><i class="pv-square">'+pvSvg('check',14)+'</i><span>'+text+'</span></div>').join('')+'<div style="height:8px"></div>')+send.replace('k-send','k-send-3'))+box('scale','Scale a recipe')+box('bubble','Ask a question')+'</div></div>'},
 more:()=>pvFront(pvFrontMeals(false)+'<div class="pv-nav">'+['Meals','Recipes','Groceries','Ask AI'].map((text,i)=>'<span class="'+(i?'':'pv-now')+(i===3?'k-way':'')+'">'+text+'</span>').join('')+'</div>'),
 scenes:[
  {say:['Stuck?','Ask AI.'],secs:2.5,do:[[.95,'tap','way'],[1.2,'hide','front']]},
  {say:['Cook what’s','in the fridge.'],secs:4.3,do:[[.8,'tap','fridge',.5,.5],[1.05,'open','fridge-open'],[1.65,'tap','have',.4],[1.8,'type','have','chicken, rice, limes'],[3,'tap','send-1'],[3.8,'close','fridge-open']]},
  {say:['Change','a recipe.'],secs:5.1,do:[[.8,'tap','change',.5,.5],[1.05,'open','change-open'],[1.65,'tap','which',.4],[1.8,'type','which','Turkey and bean chili'],[2.85,'tap','how',.4],[3,'type','how','less spicy'],[3.85,'tap','send-2'],[4.6,'close','change-open']]},
  {say:['Missing an','ingredient?'],secs:4.8,do:[[.8,'tap','out',.5,.5],[1.05,'open','out-open'],[1.05,'scroll','asks',130],[1.8,'tap','out-which',.4],[1.9,'type','out-which','Fish stick tacos'],[2.8,'open','out-list'],[3.4,'tap','gone-1',.05],[3.4,'on','gone-1'],[4,'tap','send-3']]},
 ]},

};
