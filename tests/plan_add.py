"""For the tests of planned days (S483, 2027-01-01): Plan ahead is the overview, and its + opens the window with the kinds, the days and the name.
The name shows once a kind other than Meal is picked; NameBox.fill picks the one the app itself would guess for that name and those days."""
import json


def open_add(p):
    p.locator('.plan-ahead-plus').last.click(); p.wait_for_timeout(200)


class NameBox:
    def __init__(self, p, ev):
        self.p, self.ev, self.box = p, ev, p.get_by_label('Name for these days (optional)')

    def fill(self, text):
        if not self.box.is_visible() and text:
            when = self.p.get_by_label('Meal date').input_value()
            kind = self.ev('(()=>{const v=parsePlanDateRange(%s,cookingLocalDate(new Date()))||{};const n=%s;return savedEventKind(activePlanId,n)||guessEventKind(n,v.from||"",v.to||"")})()' % (json.dumps(when), json.dumps(text)))
            self.p.locator(f'.event-kind-choice input[value={kind}]').click(); self.p.wait_for_timeout(60)
        self.box.fill(text)

    def __getattr__(self, name):
        return getattr(self.box, name)


def leave_overview(p):
    """After the check of the add window: back out of Plan ahead itself, if it was opened from there."""
    if p.locator('.plan-ahead-plus').count() and p.locator('.plan-ahead-dialog').count() == 1:
        p.locator('.plan-ahead-dialog .meal-unified-actions button').last.click(); p.wait_for_timeout(250)
