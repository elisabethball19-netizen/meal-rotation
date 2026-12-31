/* O57: "See what this page does", a short moving picture of a page's main features, with captions and no sound. Drawn here instead of being a video file, so it works
   offline and changes with the app: the day colors, the icons and the recipe are the app's own. The words on the drawn buttons are copies: when a button on the page
   gets another name or place, change it here too. pageVideoStage(key).render(seconds) draws any moment, which is also how the video file for friends is made.
   The same text is in meal-rotation-test.html. */
const PAGE_VIDEO_TIP='meals-video',PAGE_VIDEO_GOOSE='<svg class="pv-goose" viewBox="40 -90 430 545" aria-hidden="true"><path d="M212 404v44h26M278 404v44h26" stroke="#f4a04c" stroke-width="14" stroke-linecap="round" fill="none"/><path d="M394 84Q434 92 450 112Q426 128 388 128Z" fill="#f4a04c" stroke="#f4a04c" stroke-width="6" stroke-linejoin="round"/><path d="M70 238C112 278 180 262 226 262C280 262 294 226 291 170C288 104 300 56 347 56C383 56 400 80 398 106C396 130 372 142 364 162C356 192 374 240 382 284C398 366 332 414 242 414C144 414 74 338 70 238Z" fill="#faf0e6"/><ellipse class="pv-eye" cx="358" cy="102" rx="10.5" ry="10.5" fill="#02442c"/><path class="pv-wing" d="M128 300C160 352 232 362 276 312" fill="none" stroke="#dccdbb" stroke-width="12" stroke-linecap="round"/><g class="pv-hat"><g transform="translate(340 66) rotate(-8) scale(1.05)"><path d="M-46 8V-34C-84 -36 -92 -92 -50 -100C-40 -136 34 -138 46 -102C90 -98 86 -38 48 -34V8Q0 20 -46 8Z" fill="#fff" stroke="#02442c" stroke-width="9" stroke-linejoin="round"/><path d="M-46 -20Q0 -8 48 -20V8Q0 20 -46 8Z" fill="#fbaabb"/><path d="M-18 -50V-72M18 -50V-72" stroke="#d9d5cd" stroke-width="8" stroke-linecap="round"/></g></g></svg>';
/* group, this week, next week */
const PAGE_VIDEO_WEEK=[['Pasta','Tomato basil pasta','Spaghetti with meat sauce'],['Tacos','Fish stick tacos','Ground beef tacos'],['Soup','Turkey and bean chili','Chicken noodle soup'],['Stir-fry','Beef and snap pea stir-fry','Shrimp stir-fry with noodles'],['Pizza','Barbecue chicken pizza','Pepperoni pizza'],['Burgers','Turkey burgers','Classic cheeseburgers'],['Grill','Grilled chicken with corn','Grilled steak and potatoes']],PAGE_VIDEO_PICK='Potato and corn chowder';
function pageVideoStage(){
 const plans=appPlansMeals(),days=orderedDays(),el=(cls,html='',parent=null)=>{const d=document.createElement('div');d.className=cls;d.innerHTML=html;parent?.append(d);return d};
 const icon=(type,size=18)=>'<svg viewBox="0 0 24 24" width="'+size+'" height="'+size+'" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round">'+(appIconSvg[type]||'')+'</svg>',arrow='<svg class="pv-arrow" viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="m6 9 6 6 6-6"/></svg>';
 const root=el('pv'),backs=['#f59db0','#86cdb4','#9dbcf0','#02442c'].map(color=>{const b=el('pv-back','',root);b.style.background=color;return b}),stage=el('pv-stage','',root);
 const heads=[plans?['Your recipes','take turns.']:['You choose','every meal.'],plans?['Not tonight?','Change it.']:['Tap the arrow','to do more.'],['Tap a name','to cook it.'],['Your turn!']].map((lines,i)=>{const h=el('pv-head'+(i===3?' pv-last':''),lines.map(line=>'<span><i>'+line+'</i></span>').join(''),stage);return h});
 const phone=el('pv-phone','',stage),page=el('pv-page','',phone);
 const title=el('pv-title','<span>This Week’s Dinners</span><span>Next Week’s Dinners</span>',page),tabs=el('pv-tabs','<b>This week</b><b>Next week</b>',page);
 const cards=PAGE_VIDEO_WEEK.map(([group,now,next],i)=>{
  const card=el('pv-card','<div class="pv-day">'+days[i].slice(0,3)+'</div><div class="pv-what"><small>'+group+'</small><div class="pv-names"><span>'+now+'</span><span>'+next+'</span><span>'+PAGE_VIDEO_PICK+'</span><span class="pv-none">Choose a meal</span></div></div>'+arrow,page);card.style.background=colorForDay(days[i]);
  if(!plans)card.classList.add('pv-own');if(i===2)el('pv-actions',[['rename','Edit recipe'],['grocery','Groceries'],['shuffle','Change meal'],['scale','Scale']].map(([type,name])=>'<div>'+icon(type)+name+'</div>').join('')+'<div class="pv-sides"><b>Sides</b><span class="pv-side">Garlic bread</span>'+icon('add')+'</div>',card);
  return card});
 const shade=el('pv-shade','',phone),picker=el('pv-picker','<strong>Choose '+days[2]+'’s meal</strong><div class="pv-group">Soup</div>'+['Turkey and bean chili','Chicken noodle soup',PAGE_VIDEO_PICK].map(name=>'<div class="pv-row">'+name+'</div>').join('')+'<div class="pv-check"><svg viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12l4 4L19 6"/></svg></div>',phone),rows=[...picker.querySelectorAll('.pv-row')];
 const starter=Object.values(SETUP_STARTERS).flat().find(r=>r[0]===PAGE_VIDEO_PICK),recipe=el('pv-recipe','<div class="pv-name">'+PAGE_VIDEO_PICK+'</div><strong>Ingredients</strong>',phone),lines=starter[4].split('|').slice(0,6).map(text=>{const d=el('pv-line','',recipe);d.textContent=text;return d});
 lines.push(el('pv-steps','Steps',recipe));starter[5].split('|').slice(0,3).forEach((text,i)=>{const d=el('pv-line pv-step','',recipe);d.textContent=i+1+'. '+text;lines.push(d)});
 const tap=el('pv-tap','',phone),goose=el('pv-goose-box',PAGE_VIDEO_GOOSE,stage),part=q=>goose.querySelector(q);
 const cl=(x,a=0,b=1)=>Math.max(a,Math.min(b,x)),seg=(t,a,d)=>cl((t-a)/d),mix=(a,b,p)=>a+(b-a)*p,out=p=>1-(1-p)**4,io=p=>p<.5?8*p**4:1-(-2*p+2)**4/2,back=p=>1+2.4*(p-1)**3+1.4*(p-1)**2,show=(e,o)=>{e.style.opacity=o;e.style.visibility=o>0?'visible':'hidden'};
 /* the three scenes and the end start here; every tap has its moment and its spot on the phone */
 const S=[0,5,10.4,13.6],LENGTH=15.6,TOP=92,STEP=58,OPEN=116,cardTop=i=>TOP+i*STEP,pickTop=196;
 const taps=plans?[[2.3,184,62]]:[[1.7,130,cardTop(2)+32],[2.9,120,pickTop+158],[3.6,156,pickTop+195]];
 taps.push([6,276,cardTop(2)+27],...(plans?[[7.1,104,cardTop(2)+105],[8.4,120,pickTop+158],[9.1,156,pickTop+195]]:[[7.8,264,cardTop(2)+142]]),[11.2,130,cardTop(2)+32]);
 const hops=[.7,...(plans?[2.7]:[4]),4.9,plans?9.45:8.1,10.3,11.8];
 const render=t=>{
  t=cl(t,0,LENGTH);
  backs.forEach((b,i)=>{const p=i?out(seg(t,S[i]-.1,.55)):1;b.style.clipPath='inset('+(1-p)*100+'% 0 0 0)';b.style.visibility=p>0?'visible':'hidden'});
  heads.forEach((h,i)=>{const from=S[i]+(i?.15:.1),to=i<3?S[i+1]:99,on=t>=from&&t<to;h.style.visibility=on?'visible':'hidden';if(on)h.querySelectorAll('i').forEach((l,j)=>{const p=out(seg(t,from+j*.09,.5)),q=seg(t,to-.22,.22)**3;l.style.transform='translateY('+((1-p)*112-q*112)+'%)'})});
  /* phone */const rise=out(seg(t,0,.7)),drop=seg(t,S[3]-.15,.45)**3;phone.style.transform='translateY('+((1-rise)*520+drop*560)+'px)';
  /* what the page shows */
  const second=t>=S[1]-.05,next=plans?io(seg(t,2.35,.35))*(1-io(seg(t,S[1]-.1,.4))):0;show(title.children[0],1-next);show(title.children[1],next);
  [...tabs.children].forEach((b,i)=>b.classList.toggle('pv-on',(next>.5)===!!i));
  const open=io(seg(t,6.05,.45))*(1-io(seg(t,9.2,.4))),picked=plans?io(seg(t,9.3,.4)):1,filled=plans?1:io(seg(t,3.8,.4));
  cards.forEach((card,i)=>{
   const p=out(seg(t,.35+i*.08,.6)),turn=plans?io(seg(t,2.45+i*.12,.4))*(1-io(seg(t,S[1]-.1+i*.03,.35))):0;
   card.style.transform='translate('+(1-p)*330+'px,'+(cardTop(i)+(i>2?open*OPEN:0))+'px)';card.style.height=52+(i===2?open*OPEN:0)+'px';
   const [now,later,pick,none]=card.querySelector('.pv-names').children,set=(e,y,o)=>{e.style.transform='translateY('+y+'px)';show(e,o)},change=i===2?picked:0,empty=i===2?1-filled:0;
   set(now,-9*(turn+change),cl(1-2*(turn+change)));set(later,9*(1-turn),cl(2*turn-1));set(pick,9*(1-change*(1-empty)),cl(2*change*(1-empty)-1));set(none,-9*(1-empty),cl(2*empty-1));
   card.querySelector('.pv-arrow').style.transform='rotate('+(i===2?open*180:0)+'deg)';const actions=card.querySelector('.pv-actions');if(actions){show(actions,open);show(actions.querySelector('.pv-side'),plans?0:io(seg(t,7.9,.35))*open)}});
  /* the window that changes a meal; for someone who picks every meal it fills an empty day in the first scene */
  const moments=plans?[7.15,8.45,9.15]:[1.75,2.95,3.65];let up=0,chosen=0;{const [a,b,c]=moments;if(t>=a&&t<c+.4){up=out(seg(t,a,.4))*(1-io(seg(t,c,.35)));chosen=t>=b?2:plans?0:-1}}
  show(shade,up*.5);show(picker,cl(up*3));picker.style.transform='translateY('+(pickTop+(1-up)*340)+'px)';rows.forEach((row,i)=>{row.style.background=i===chosen?colorForDay(days[2]):''});
  /* the recipe */
  const page3=io(seg(t,11.25,.5));recipe.style.visibility=page3>0?'visible':'hidden';recipe.style.transform='translateX('+(1-page3)*316+'px)';page.style.transform='translateX('+-page3*90+'px)';
  lines.forEach((line,i)=>{const p=out(seg(t,11.5+i*.07,.4));line.style.opacity=p;line.style.transform='translateY('+(1-p)*14+'px)'});
  /* the finger */
  let seen=0;for(const [a,x,y]of taps)if(t>=a-.4&&t<a+.35){const i=out(seg(t,a-.4,.3)),o=seg(t,a+.08,.25),press=Math.sin(Math.PI*seg(t,a-.08,.2));seen=i*(1-o);tap.style.transform='translate('+x+'px,'+y+'px) scale('+(1.5-.5*i)*(1-.25*press)*(1+o*.7)+')'}show(tap,seen);
  /* the goose stands on the phone, hops when something happens, and ends in the middle */
  const end=io(seg(t,S[3]-.2,.7));let hop=0,squash=0;for(const a of [...hops,S[3]+.75]){const p=seg(t,a,.42),l=seg(t,a+.42,.22);if(p>0&&p<1)hop=Math.sin(Math.PI*p);if(l>0&&l<1)squash=Math.sin(Math.PI*l)}
  const come=back(seg(t,.55,.5)),bob=Math.sin(t*Math.PI*2)*.012,size=mix(.2,.44,end);
  goose.style.visibility=t>.55?'visible':'hidden';goose.style.transform='translate('+mix(292,176,end)+'px,'+(mix(168,420,end)-hop*22)+'px) scale('+size*(1+.07*squash-.03*hop)+','+size*come*(1-.1*squash+.05*hop+bob)+')';
  part('.pv-hat').setAttribute('transform','translate(0 '+(-hop*26+squash*5)+') rotate('+hop*-6+' 340 60)');part('.pv-wing').setAttribute('transform','rotate('+-hop*26+' 270 312)');part('.pv-eye').setAttribute('ry',[1.6,3.9,6.6,8,10.9,12.7,14.9].some(a=>t>=a&&t<a+.13)?1.5:10.5);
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
 const parts=video.scenes.slice(0,3).map(()=>{const s=document.createElement('span');s.append(document.createElement('i'));return s}),line=document.createElement('div');line.className='page-video-line';line.append(...parts);
 const toggle=button('page-video-icon','Pause',pageVideoIcon('pause'),()=>play(!playing)),close=button('page-video-icon page-video-close','Close','×',()=>d.close());bar.className='page-video-bar';bar.append(line,toggle,close);
 foot.className='page-video-foot';foot.append(button('onboarding-primary','','Look around',()=>d.close()),button('page-video-again','','Watch again',()=>{time=0;play(true);toggle.focus({preventScroll:true})}));
 const words=document.createElement('p');words.className='page-video-words';words.textContent=[...video.stage.querySelectorAll('.pv-head')].slice(0,3).map(h=>[...h.querySelectorAll('i')].map(i=>i.textContent).join(' ')).join(' ');video.root.setAttribute('aria-hidden','true');
 d.panel.append(words,video.root,bar,foot);
 let time=0,playing=true,last=0;
 const fit=()=>{const box=video.root.getBoundingClientRect(),scale=Math.min(box.width/360,(box.height-52)/640);video.stage.style.transform='translateX('+(box.width-360*scale)/2+'px) scale('+scale+')'};
 const draw=()=>{video.render(time);parts.forEach((s,i)=>{const from=video.scenes[i],to=video.scenes[i+1];s.firstChild.style.transform='scaleX('+Math.max(0,Math.min(1,(time-from)/(to-from)))+')'});const done=time>=video.length-1;foot.classList.toggle('page-video-done',done);foot.inert=!done;toggle.disabled=time>=video.length};
 const frame=now=>{if(!playing||!d.overlay.isConnected)return;/* a pause of the phone never skips ahead */time=Math.min(video.length,time+Math.min(100,now-(last||now))/1000);last=now;draw();if(time<video.length)requestAnimationFrame(frame);else playing=false};
 const play=on=>{playing=on;toggle.setAttribute('aria-label',on?'Pause':'Play');toggle.innerHTML=pageVideoIcon(on?'pause':'play');if(on){last=0;requestAnimationFrame(frame)}};
 video.root.onclick=()=>{if(time<video.length)play(!playing)};new ResizeObserver(fit).observe(video.root);
 fit();draw();play(true);toggle.focus({preventScroll:true});
}
