"""S410 (v1155): a meat line that offers a choice ('6 ounces bacon or pancetta (8 slices)') gets its defrost reminder,
on Today's To-Do and in the hand-off Smorgas Chored and Smorgas Today read.
Run: python3 tests/v1155_defrost_choice_browser.py"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402

sb.fixture.HOOK += '''window.s410={
 task:line=>{const m={ingredients:[line],instructions:'',marinate:''};makeAheadDisplayPrefs.showMakeAheadReminders=makeAheadDisplayPrefs.automaticDefrost=true;return projectedPreparationTasks(m,new Date())[0]?.description||''},
 names:line=>automaticPrepSources({ingredients:[line],instructions:'',marinate:''}).names.join('|'),
 setup:()=>{
  const p=mealPlans[1];p.mealPlanWeekStartV1='2026-11-17';
  const entries=getDisplayedWeekdayMealsForPlan(p),calendar=rotationCalendarForPlan(p,entries),anchor=parseCookingLocalDate(p.mealPlanWeekStartV1);calendar.weekStart=p.mealPlanWeekStartV1;
  for(const e of entries){const key=rotationOccurrenceKey({...e,planId:p.id}),date=cookingLocalDate(cookingDateInWeek(e.day,anchor));calendar.occurrences[key]=date;calendar.assignedOn[key]=date;calendar.assignedAt[key]='2026-11-16T12:00:00.000Z';calendar.slots[rotationCalendarSlot(e)]=date}p.rotationCalendar=calendar;
  const m=meals.find(x=>x.id===2);m.makeAheadTasks=[];m.ingredients=['1 pound pasta','6 ounces bacon or pancetta (8 slices)','4 cups cherry tomatoes or grape tomatoes'];
  makeAheadDisplayPrefs.showMakeAheadReminders=makeAheadDisplayPrefs.automaticDefrost=true;persist();saveActiveMealPlan();activePlanId=p.id;
  return {today:todayTodoRows(null,0).map(i=>makeAheadTaskDescription(i,true)),handoff:mealTodoHandoff()}}
};'''

REMIND = {
    '6 ounces bacon or pancetta (8 slices)': 'Defrost 6 ounces bacon or pancetta',
    '1 lb ground beef or turkey': 'Defrost 1 lb ground beef or turkey',
    '1 lb shrimp, or more to taste': None,
    '2 lbs boneless or bone-in chicken thighs': None,
    '6 large or 8 small chicken thighs': None,
    '1 lb hot or mild Italian sausage': None,
    '1 lb chicken breast or tofu, cubed': None,
    '8 slices bacon or ham': None,
    '1 lb pork shoulder (or pork loin), sliced': None,
    '4 slices bacon': 'Defrost 4 slices bacon',
}
SKIP = ['2 cups chicken or vegetable broth', '4 cups beef or vegetable stock', '1 tbsp butter or bacon grease', '1 tbsp bacon grease or butter',
        '1 tsp chicken or beef bouillon', '1 tbsp fish or soy sauce', '1 lb mushrooms or chicken', '14 oz tofu or chicken', '8 oz ham or bacon',
        '4 cups cherry tomatoes or grape tomatoes', '4 slices bacon (optional)', '2 cups cooked chicken or turkey', '2 cups rotisserie chicken or turkey',
        '2 tsp chicken or beef base', '1 can tuna or salmon, canned', 'Salt or pepper', 'or', '']


def run(browser, name):
    c, p, errors, _ = sb.open_page(browser, name)
    for line, want in REMIND.items():
        got = p.evaluate('l=>s410.task(l)', line)
        print('  ', line, '->', got, '|', p.evaluate('l=>s410.names(l)', line))
        assert got.startswith('Defrost ') and len(got) > 12, (line, got)
        assert p.evaluate('l=>s410.names(l)', line) and (want is None or got == want), (line, got)
    for line in SKIP:
        assert p.evaluate('l=>s410.task(l)', line) == '', (line, p.evaluate('l=>s410.task(l)', line))
    o = p.evaluate('s410.setup()')
    print('  ', o['today'], [t['text'] for t in o['handoff']['todos']])
    assert any(t.startswith('Defrost 6 ounces bacon or pancetta for tomorrow') for t in o['today']), o
    assert any(t['text'].startswith('Defrost 6 ounces bacon or pancetta for tomorrow') for t in o['handoff']['todos']), o
    assert not errors, errors
    c.close()
    print('PASS', name, 'S410 defrost with a choice', flush=True)


if __name__ == '__main__':
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
        for n in ['index.html', 'meal-rotation-test.html']:
            run(b, n)
        b.close()
