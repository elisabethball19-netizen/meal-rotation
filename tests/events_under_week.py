"""Not a test. Since v1165 (S416) trips, visits and other named events are on a tab of their own on Meals, not on cards under the week. The older tests about their data
(saving, deleting, Undo, a trip's answer, recipes for a trip) read those cards, so this draws the tab's own parts under the week again, for them only.
How the tab itself looks and works is tested in v1165_week_tabs_browser.py."""
import re

SHIM = r'''()=>{if(window.eventsUnderWeek)return;window.eventsUnderWeek=true;const real=appendPlannedAhead;appendPlannedAhead=(list,week=0,events=false)=>{
 if(events)return real(list,week,true);const box=document.createElement('div'),names=mealsEvents();real(box,0,true);
 const parts=[...box.children];for(const part of parts){part.classList.add('planned-ahead-card');const title=part.querySelector('.planned-ahead-title');if(!title.querySelector('strong')){const s=document.createElement('strong');s.textContent=names[0].name;title.prepend(s)}
  if(!part.querySelector('.planned-ahead-fold')){const f=document.createElement('button');f.className='planned-ahead-fold';f.setAttribute('aria-expanded','true');part.querySelector('.planned-ahead-head').append(f)}
  /* O66: the days look like the Menu page; the first name of each stands for the row these tests know, and a day of this week isn't one */
  const last=shiftPlanDate(cookingLocalDate(mealPlanWeekStart(mealPlans.find(p=>p.id===activePlanId))),6);
  for(const day of part.querySelectorAll('.days-card')){if(day.dataset.date<=last){day.remove();continue}const name=day.querySelector('.days-mealname,.days-none');if(!name)continue;name.classList.add('plan-span-name');if(name.matches('.days-none'))name.textContent='Choose a meal'}}
 const rest=document.createElement('div');real(rest,week);const first=x=>x.querySelector('[data-date]')?.dataset.date||'';
 list.append(...[...parts,...rest.children].sort((a,b)=>first(a)&&first(b)?first(a).localeCompare(first(b)):0))};renderList({readOnly:true})}'''


def install(p, ev):
    """Call once the page is open; again after a reload."""
    ev(SHIM)
    if not getattr(p, '_events_shim', False):
        p._events_shim = True; reload = p.reload
        def again(**k): r = reload(**k); p.wait_for_timeout(700); ev(SHIM); return r
        p.reload = again
