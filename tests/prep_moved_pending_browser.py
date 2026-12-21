"""2026-12-14: a carried (saved) prep reminder is dropped when its meal now has a different date (paused / moved to
next week); one whose meal was removed from the displayed week is dropped too; one dated before the displayed week (rolled meal) is kept; v902: one for today or later that is before a week started early is dropped; v903: any reminder, her own too, carries forward only until its meal day has passed. Run: python3 tests/prep_moved_pending_browser.py
"""
from playwright.sync_api import sync_playwright
import start_week_window_browser as s

s.fixture.HOOK += '''window.pm={check:()=>{sw130.seed();makeAheadDisplayPrefs.showMakeAheadReminders=true;makeAheadDisplayPrefs.automaticSourdough=true;
 const plan=mealPlans[0],entry=getDisplayedWeekdayMealsForPlan(plan)[0];entry.meal.ingredients=['1 sourdough bread loaf'];entry.meal.instructions=[{type:'step',text:'Feed the starter two days ahead. Make the bread.'}];
 const live=scheduledMakeAheadTasks().filter(row=>row.task.autoPrep==='sourdough-feed'&&String(row.entry.meal.id)===String(entry.meal.id));if(!live.length)return {error:'no live sourdough row'};
 const row=live[0],parts=JSON.parse(row.key),stale=[parts[0],'2026-11-01',parts[2],parts[3]],gone=['["no-such-occurrence"]','2026-11-10',parts[2],parts[3]],removed=['["no-such-occurrence"]','2026-11-20',parts[2],parts[3]];
 const mk=(key,scheduled)=>({key:JSON.stringify(key),due:'2026-11-18',scheduled,task:{...row.task},entry:{day:row.entry.day,cat:row.entry.cat,linkedTo:row.entry.linkedTo,meal:{id:row.entry.meal.id,name:row.entry.meal.name}}});
 plan.makeAheadPending=[mk(stale,'2026-11-01')];const moved=scheduledMakeAheadTasks().filter(r=>r.key===JSON.stringify(stale)).length;
 plan.makeAheadPending=[mk(gone,'2026-11-10')];const kept=scheduledMakeAheadTasks().filter(r=>r.key===JSON.stringify(gone)).length;
 plan.makeAheadPending=[mk(removed,'2026-11-20')];const removedN=scheduledMakeAheadTasks().filter(r=>r.key===JSON.stringify(removed)).length;
 plan.makeAheadPending=[mk([parts[0],row.scheduled,parts[2],parts[3]],row.scheduled)];const same=scheduledMakeAheadTasks().filter(r=>r.key===row.key).length;
 const today=cookingLocalDate(new Date()),later=new Date();later.setDate(later.getDate()+2);const savedStart=plan.rotationCalendar.weekStart,early=['["no-such-occurrence"]',today,parts[2],parts[3]];
 plan.rotationCalendar.weekStart=cookingLocalDate(later);plan.makeAheadPending=[mk(early,today)];const earlyN=scheduledMakeAheadTasks().filter(r=>r.key===JSON.stringify(early)).length;plan.rotationCalendar.weekStart=savedStart;
 const yest=new Date();yest.setDate(yest.getDate()-1);const own={...row,task:{id:'own',description:'Chop the onions',daysBefore:1}},pastOwn=stalePrepReminder({...own,scheduled:cookingLocalDate(yest)}),todayOwn=stalePrepReminder({...own,scheduled:today});
 return {live:live.length,moved,kept,removed:removedN,same,early:earlyN,pastOwn,todayOwn}}};'''


def run(browser, name):
    c, p, errors, prefix = s.fixture.setup(browser, name, navigation_timeout=30000)
    r = p.evaluate('pm.check()')
    assert r.get('moved') == 0 and r.get('kept') == 1 and r.get('removed') == 0 and r.get('same') == 1 and r.get('early') == 0 and r.get('pastOwn') is True and r.get('todayOwn') is False, r
    assert not errors, errors
    c.close()
    print('PASS', name, 'stale carried reminder dropped when its meal moved dates, or its day fell off a week started early', flush=True)


if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
        for name in ['index.html', 'meal-rotation-test.html']:
            run(b, name)
        b.close()
