"""Shared walk through first-time setup since v1003 (O38): the question, recipes, then Sort / Split with the cooking nights."""
DAYS = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']


def tap(p, name, wait=250):
    p.get_by_role('button', name=name, exact=True).click(); p.wait_for_timeout(wait)


def to_recipes(p, plan='Yes, plan my week'):
    """Get started -> the question -> Bring in your recipes."""
    tap(p, 'Get started'); p.get_by_role('radio', name=plan).click(); p.wait_for_timeout(150); tap(p, 'Next')


def pick_nights(p, nights=None, how='Sort them into groups'):
    """On 'How should we group your meals?': the way, then the nights (all of them when none are given). Stays on the page."""
    p.get_by_role('radio', name=how).click(); p.wait_for_timeout(150)
    for day in nights or ['Every night']: tap(p, day, 120)


def to_kinds(p, nights=None, how='Sort them into groups', bring=None, last='Next'):
    """Up to 'What kinds of groups?' (or the starter recipes when split). bring(p) adds recipes on the first step."""
    to_recipes(p)
    if bring: bring(p); tap(p, 'Next')
    else: tap(p, 'No recipes yet')
    pick_nights(p, nights, how); tap(p, last)


def keep_all(ctx):
    """The test app cuts a big import to 30 (v1005); these tests need every recipe."""
    ctx.add_init_script("try{sessionStorage.setItem('mealRotationTestImportAll','1')}catch(e){}"); return ctx
