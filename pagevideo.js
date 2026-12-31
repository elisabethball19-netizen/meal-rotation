/* O57: "See what this page does", a short moving picture of a page's main features, with captions and no sound. Drawn here instead of being a video file, so it works
   offline and changes with the app: the day colors, the icons and the recipe are the app's own. The words on the drawn buttons are copies: when a button on the page
   gets another name or place, change it here too. pageVideoStage(key).render(seconds) draws any moment, which is also how the video file for friends is made.
   The same text is in meal-rotation-test.html. */
const PAGE_VIDEO_TIP='meals-video',PAGE_VIDEO_GOOSE='<svg class="pv-goose" viewBox="40 -90 430 545" aria-hidden="true"><path d="M212 404v44h26M278 404v44h26" stroke="#f4a04c" stroke-width="14" stroke-linecap="round" fill="none"/><path d="M394 84Q434 92 450 112Q426 128 388 128Z" fill="#f4a04c" stroke="#f4a04c" stroke-width="6" stroke-linejoin="round"/><path d="M70 238C112 278 180 262 226 262C280 262 294 226 291 170C288 104 300 56 347 56C383 56 400 80 398 106C396 130 372 142 364 162C356 192 374 240 382 284C398 366 332 414 242 414C144 414 74 338 70 238Z" fill="#faf0e6"/><ellipse class="pv-eye" cx="358" cy="102" rx="10.5" ry="10.5" fill="#02442c"/><path class="pv-wing" d="M128 300C160 352 232 362 276 312" fill="none" stroke="#dccdbb" stroke-width="12" stroke-linecap="round"/><g class="pv-hat"><g transform="translate(340 66) rotate(-8) scale(1.05)"><path d="M-46 8V-34C-84 -36 -92 -92 -50 -100C-40 -136 34 -138 46 -102C90 -98 86 -38 48 -34V8Q0 20 -46 8Z" fill="#fff" stroke="#02442c" stroke-width="9" stroke-linejoin="round"/><path d="M-46 -20Q0 -8 48 -20V8Q0 20 -46 8Z" fill="#fbaabb"/><path d="M-18 -50V-72M18 -50V-72" stroke="#d9d5cd" stroke-width="8" stroke-linecap="round"/></g></g></svg>';
const PAGE_VIDEO_WEEK=[['Pasta','Tomato basil pasta'],['Tacos','Fish stick tacos'],['Soup','Turkey and bean chili'],['Stir-fry','Beef and snap pea stir-fry'],['Pizza','Barbecue chicken pizza'],['Burgers','Turkey burgers'],['Grill','Grilled chicken with corn']],PAGE_VIDEO_PICK='Potato and corn chowder';
/* Her rule 2026-12-31: a page's video is "what you can do", never "how the app works". One thing at a time, the page itself only briefly. */
function pageVideoStage(){
 const plans=appPlansMeals(),days=orderedDays(),el=(cls,html='',parent=null)=>{const d=document.createElement('div');d.className=cls;d.innerHTML=html;parent?.append(d);return d};
 const icon=(type,size=18)=>'<svg viewBox="0 0 24 24" width="'+size+'" height="'+size+'" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round">'+(appIconSvg[type]||'')+'</svg>',arrow='<svg class="pv-arrow" viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="m6 9 6 6 6-6"/></svg>';
 const heart='<svg class="pv-heart" viewBox="0 0 24 24" width="18" height="18" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M20.8 4.6a5.5 5.5 0 0 0-7.8 0L12 5.7l-1.1-1.1a5.5 5.5 0 0 0-7.8 7.8L12 21l8.8-8.6a5.5 5.5 0 0 0 0-7.8z"/></svg>',check='<div class="pv-check"><svg viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12l4 4L19 6"/></svg></div>';
 const root=el('pv'),backs=['#f59db0','#86cdb4','#f4c95d','#9dbcf0','#cfb3e2','#f59db0','#02442c'].map(color=>{const b=el('pv-back','',root);b.style.background=color;return b}),stage=el('pv-stage','',root);
 const heads=[['This is','your week.'],['Change','the meal.'],['Mark your','favorites.'],['Edit the','grocery list.'],['Add a','side dish.'],['Open it','and cook.'],['Your turn!']].map((lines,i,all)=>{const h=el('pv-head'+(i===all.length-1?' pv-last':''),lines.map(line=>'<span><i>'+line+'</i></span>').join(''),stage);return h});
 const phone=el('pv-phone','',stage),page=el('pv-page','',phone);
 el('pv-title','This Week’s Dinners',page);el('pv-tabs','<b class="pv-on">This week</b><b>Next week</b>',page);
 const cards=PAGE_VIDEO_WEEK.map(([group,now],i)=>{
  const card=el('pv-card','<div class="pv-day">'+days[i].slice(0,3)+'</div><div class="pv-what"><small>'+group+'</small><div class="pv-names"><span>'+now+'</span>'+(i===2?'<span>'+PAGE_VIDEO_PICK+'</span>':'')+'</div></div>'+arrow,page);card.style.background=colorForDay(days[i]);
  if(!plans)card.classList.add('pv-own');if(i===2)el('pv-actions',[['rename','Edit recipe'],['grocery','Groceries'],['shuffle','Change meal'],['scale','Scale'],['skip-meal','Empty day'],['','Favorite']].map(([type,name])=>'<div class="pv-act">'+(type?icon(type):heart)+'<span>'+name+'</span></div>').join('')+'<div class="pv-sides"><b>Sides</b><span class="pv-side">Garlic bread</span>'+icon('add')+'</div>',card);
  return card});
 const shade=el('pv-shade','',phone),picker=el('pv-picker','<strong>Choose '+days[2]+'’s meal</strong><div class="pv-group">Soup</div>'+['Turkey and bean chili','Chicken noodle soup',PAGE_VIDEO_PICK].map(name=>'<div class="pv-row">'+name+'</div>').join('')+check,phone),rows=[...picker.querySelectorAll('.pv-row')];
 const starter=Object.values(SETUP_STARTERS).flat().find(r=>r[0]===PAGE_VIDEO_PICK),recipe=el('pv-recipe','<div class="pv-name">'+PAGE_VIDEO_PICK+'</div><strong>Ingredients</strong>',phone),amounts=starter[4].split('|').slice(0,5),lines=starter[4].split('|').slice(0,6).map(text=>{const d=el('pv-line','',recipe);d.textContent=text;return d});
 lines.push(el('pv-steps','Steps',recipe));starter[5].split('|').slice(0,3).forEach((text,i)=>{const d=el('pv-line pv-step','',recipe);d.textContent=i+1+'. '+text;lines.push(d)});
 const shop=el('pv-picker pv-shop','<strong>Edit groceries</strong>'+amounts.map(()=>'<div class="pv-row"><span class="pv-switch"><i></i></span><span></span></div>').join('')+check,phone),items=[...shop.querySelectorAll('.pv-row')];items.forEach((row,i)=>{row.lastChild.textContent=amounts[i]});
 const tap=el('pv-tap','',phone),goose=el('pv-goose-box',PAGE_VIDEO_GOOSE,stage),part=q=>goose.querySelector(q);
 const cl=(x,a=0,b=1)=>Math.max(a,Math.min(b,x)),seg=(t,a,d)=>cl((t-a)/d),mix=(a,b,p)=>a+(b-a)*p,out=p=>1-(1-p)**4,io=p=>p<.5?8*p**4:1-(-2*p+2)**4/2,back=p=>1+2.4*(p-1)**3+1.4*(p-1)**2,show=(e,o)=>{e.style.opacity=o;e.style.visibility=o>0?'visible':'hidden'};
 /* the scenes and the end start here; every tap has its moment and its spot on the phone */
 const S=[0,1.5,5.1,7.1,10.2,12.2,14.9],END=S[S.length-1],LENGTH=16.6,TOP=92,STEP=58,OPEN=150,cardTop=i=>TOP+i*STEP,pickTop=196,shopTop=170;
 const T={open:1.95,change:2.85,pick:3.85,picked:4.45,favorite:5.9,shop:7.75,off:8.9,shopped:9.65,side:10.95,recipe:12.8},spot=(column,row)=>[column?226:124,cardTop(2)+77+row*33];
 const taps=[[T.open,276,cardTop(2)+27],[T.change,...spot(0,1)],[T.pick,120,pickTop+158],[T.picked,156,pickTop+195],[T.favorite,...spot(1,2)],[T.shop,...spot(1,0)],[T.off,49,shopTop+98],[T.shopped,156,shopTop+243],[T.side,264,cardTop(2)+175],[T.recipe,130,cardTop(2)+32]];
 const hops=[.7,T.picked+.15,T.favorite+.1,T.off+.1,T.side+.1,T.recipe+.4],lit=[[2,S[1]+1,T.change],[5,S[2],T.favorite],[1,S[3],T.shop]];/* which button is lit, from when, tapped when */
 const render=t=>{
  t=cl(t,0,LENGTH);
  backs.forEach((b,i)=>{const p=i?out(seg(t,S[i]-.1,.55)):1;b.style.clipPath='inset('+(1-p)*100+'% 0 0 0)';b.style.visibility=p>0?'visible':'hidden'});
  heads.forEach((h,i)=>{const from=S[i]+(i?.12:.05),to=S[i+1]||99,on=t>=from&&t<to;h.style.visibility=on?'visible':'hidden';if(on)h.querySelectorAll('i').forEach((l,j)=>{const p=out(seg(t,from+j*.08,.45)),q=seg(t,to-.2,.2)**3;l.style.transform='translateY('+((1-p)*112-q*112)+'%)'})});
  /* phone */const rise=out(seg(t,0,.5)),drop=seg(t,END-.15,.45)**3;phone.style.transform='translateY('+((1-rise)*520+drop*560)+'px)';
  /* what the page shows: the week comes in, one card opens and stays open */
  const open=io(seg(t,T.open+.05,.4)),picked=io(seg(t,T.picked+.15,.4));
  cards.forEach((card,i)=>{
   const p=out(seg(t,.15+i*.05,.5));card.style.transform='translate('+(1-p)*330+'px,'+(cardTop(i)+(i>2?open*OPEN:0))+'px)';if(i!==2)return;
   card.style.height=52+open*OPEN+'px';card.querySelector('.pv-arrow').style.transform='rotate('+open*180+'deg)';
   const [now,pick]=card.querySelector('.pv-names').children;now.style.transform='translateY('+-9*picked+'px)';show(now,cl(1-2*picked));pick.style.transform='translateY('+9*(1-picked)+'px)';show(pick,cl(2*picked-1));
   const actions=card.querySelector('.pv-actions');show(actions,open);show(actions.querySelector('.pv-side'),io(seg(t,T.side+.1,.35))*open);
   actions.querySelectorAll('.pv-act').forEach((act,n)=>{let glow=0;for(const [k,a,b]of lit)if(k===n)glow=Math.max(glow,io(seg(t,a,.3))*(1-io(seg(t,b+.35,.3))));act.style.background='rgba(255,255,255,'+glow*.75+')'});
   const loved=t>=T.favorite,h=actions.querySelector('.pv-heart'),pop=Math.sin(Math.PI*seg(t,T.favorite,.4));h.style.fill=loved?'currentColor':'none';h.style.transform='scale('+(1+pop*.6)+')';h.nextElementSibling.textContent=loved?'Unfavorite':'Favorite'});
  /* the two windows */
  const slide=(box,a,c,top)=>{const up=t>=a&&t<c+.4?out(seg(t,a+.05,.4))*(1-io(seg(t,c+.05,.35))):0;show(box,cl(up*3));box.style.transform='translateY('+(top+(1-up)*340)+'px)';return up};
  show(shade,.5*Math.max(slide(picker,T.change,T.picked,pickTop),slide(shop,T.shop,T.shopped,shopTop)));
  rows.forEach((row,i)=>{row.style.background=i===(t>=T.pick?2:0)?colorForDay(days[2]):''});
  items.forEach((row,i)=>{const off=i===1?io(seg(t,T.off,.25)):0;row.firstChild.style.background=off>.5?'#c3c9d1':'#3f7a5c';row.firstChild.firstChild.style.transform='translateX('+15*(1-off)+'px)';row.lastChild.style.opacity=1-off*.5});
  /* the recipe */
  const page3=io(seg(t,T.recipe+.05,.45));recipe.style.visibility=page3>0?'visible':'hidden';recipe.style.transform='translateX('+(1-page3)*316+'px)';page.style.transform='translateX('+-page3*90+'px)';
  lines.forEach((line,i)=>{const p=out(seg(t,T.recipe+.25+i*.05,.4));line.style.opacity=p;line.style.transform='translateY('+(1-p)*14+'px)'});
  /* the finger */
  let seen=0;for(const [a,x,y]of taps)if(t>=a-.4&&t<a+.35){const i=out(seg(t,a-.4,.3)),o=seg(t,a+.08,.25),press=Math.sin(Math.PI*seg(t,a-.08,.2));seen=i*(1-o);tap.style.transform='translate('+x+'px,'+y+'px) scale('+(1.5-.5*i)*(1-.25*press)*(1+o*.7)+')'}show(tap,seen);
  /* the goose stands on the phone, hops when something happens, and ends in the middle */
  const end=io(seg(t,END-.2,.7));let hop=0,squash=0;for(const a of [...hops,END+.7]){const p=seg(t,a,.42),l=seg(t,a+.42,.22);if(p>0&&p<1)hop=Math.sin(Math.PI*p);if(l>0&&l<1)squash=Math.sin(Math.PI*l)}
  const come=back(seg(t,.35,.45)),bob=Math.sin(t*Math.PI*2)*.012,size=mix(.2,.44,end);
  goose.style.visibility=t>.35?'visible':'hidden';goose.style.transform='translate('+mix(292,176,end)+'px,'+(mix(168,420,end)-hop*22)+'px) scale('+size*(1+.07*squash-.03*hop)+','+size*come*(1-.1*squash+.05*hop+bob)+')';
  part('.pv-hat').setAttribute('transform','translate(0 '+(-hop*26+squash*5)+') rotate('+hop*-6+' 340 60)');part('.pv-wing').setAttribute('transform','rotate('+-hop*26+' 270 312)');part('.pv-eye').setAttribute('ry',[1.3,3.4,5.4,8.4,10.4,12.4,15.9].some(a=>t>=a&&t<a+.13)?1.5:10.5);
 };
 render(0);return {root,stage,render,length:LENGTH,scenes:S};
}
function pageVideoSeen(){return pageTipHidden(PAGE_VIDEO_TIP)}
function markPageVideoSeen(){const map=readHiddenTips();if(!map[PAGE_VIDEO_TIP]){map[PAGE_VIDEO_TIP]=true;writeHiddenTips(map)}document.getElementById('pageVideoCard')?.remove()}
/* the card on Meals, once: after setup's own questions, and in place of the page's text tip, so there is one thing to read at a time */
function appendPageVideoCard(list){
 if(pageVideoSeen()||!(appPlansMeals()?tourHasMeals():meals.some(m=>m.cat&&m.cat!=='Sides')))return false;
 try{if(window.localStorage.getItem(TOUR_OFFER_KEY)==='pending')return false}catch(_){}
 const card=document.createElement('aside');card.id='pageVideoCard';card.className='onboarding-hint page-video-card';
 const go=document.createElement('button');go.type='button';go.className='page-video-open';go.innerHTML='<span class="page-video-play">'+pageVideoIcon('play')+'</span><span><b>See what this page does</b><small>15 seconds, no sound</small></span>';go.onclick=openPageVideo;
 const close=document.createElement('button');close.type='button';close.className='onboarding-dismiss';close.setAttribute('aria-label','Hide this');close.textContent='×';close.onclick=markPageVideoSeen;
 card.append(go,close);list.append(card);return true;
}
function pageVideoIcon(kind){return '<svg viewBox="0 0 24 24" aria-hidden="true">'+(kind==='play'?'<path d="M8 5.5v13l10.5-6.5z"/>':'<path d="M8 5h3v14H8zM13.5 5h3v14h-3z"/>')+'</svg>'}
/* the row under the ?, on Meals only for now */
function pageVideoHelpRow(closeHelp){
 if(currentTipsPage()!=='meals')return null;
 const b=document.createElement('button');b.type='button';b.className='help-tour-row help-tips-row help-video-row';b.innerHTML='<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M10 8.5v7l5.5-3.5z"/></svg><span>See what this page does</span>';b.onclick=()=>{closeHelp();openPageVideo()};return b;
}
function openPageVideo(){
 if(document.querySelector('.page-video-dialog'))return;
 const d=recipeBulkDialog('See what this page does',()=>document.getElementById('help'),true),video=pageVideoStage(),bar=document.createElement('div'),foot=document.createElement('div');d.overlay.classList.add('page-video-dialog');
 markPageVideoSeen();
 const button=(cls,label,html,act)=>{const b=document.createElement('button');b.type='button';b.className=cls;if(label)b.setAttribute('aria-label',label);b.innerHTML=html;b.onclick=act;return b};
 const parts=video.scenes.slice(0,-1).map(()=>{const s=document.createElement('span');s.append(document.createElement('i'));return s}),line=document.createElement('div');line.className='page-video-line';line.append(...parts);
 const toggle=button('page-video-icon','Pause',pageVideoIcon('pause'),()=>play(!playing)),close=button('page-video-icon page-video-close','Close','×',()=>d.close());bar.className='page-video-bar';bar.append(line,toggle,close);
 foot.className='page-video-foot';foot.append(button('onboarding-primary','','Look around',()=>d.close()),button('page-video-again','','Watch again',()=>{time=0;play(true);toggle.focus({preventScroll:true})}));
 const words=document.createElement('p');words.className='page-video-words';words.textContent=[...video.stage.querySelectorAll('.pv-head')].slice(0,-1).map(h=>[...h.querySelectorAll('i')].map(i=>i.textContent).join(' ')).join(' ');video.root.setAttribute('aria-hidden','true');
 d.panel.append(words,video.root,bar,foot);
 let time=0,playing=true,last=0;
 const fit=()=>{const box=video.root.getBoundingClientRect(),scale=Math.min(box.width/360,(box.height-52)/640);video.stage.style.transform='translateX('+(box.width-360*scale)/2+'px) scale('+scale+')'};
 const draw=()=>{video.render(time);parts.forEach((s,i)=>{const from=video.scenes[i],to=video.scenes[i+1];s.firstChild.style.transform='scaleX('+Math.max(0,Math.min(1,(time-from)/(to-from)))+')'});const done=time>=video.length-1;foot.classList.toggle('page-video-done',done);foot.inert=!done;toggle.disabled=time>=video.length};
 const frame=now=>{if(!playing||!d.overlay.isConnected)return;/* a pause of the phone never skips ahead */time=Math.min(video.length,time+Math.min(100,now-(last||now))/1000);last=now;draw();if(time<video.length)requestAnimationFrame(frame);else playing=false};
 const play=on=>{playing=on;toggle.setAttribute('aria-label',on?'Pause':'Play');toggle.innerHTML=pageVideoIcon(on?'pause':'play');if(on){last=0;requestAnimationFrame(frame)}};
 video.root.onclick=()=>{if(time<video.length)play(!playing)};new ResizeObserver(fit).observe(video.root);
 fit();draw();play(true);toggle.focus({preventScroll:true});
}
