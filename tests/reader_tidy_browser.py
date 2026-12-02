"""v563: reader text with a checkbox ingredient list and bare step bullets (Budget Bytes via r.jina.ai) is read as a recipe.
Run: python3 -m http.server 8765, then python3 tests/reader_tidy_browser.py"""
import os
from playwright.sync_api import sync_playwright
BASE = os.environ.get('BASE', 'http://localhost:8765')
SAMPLE = 'Title: Creamed Spinach Baked Eggs\n\nURL Source: https://www.budgetbytes.com/creamed-spinach-baked-eggs/\n\nPublished Time: 2017-03-27T21:22:33+00:00\n\nMarkdown Content:\nTwo things that are always in my refrigerator and freezer are eggs and frozen spinach.\n\n### Do I Have to Use a Cast Iron Skillet?\n\nI\'m using a 10" Lodge Cast Iron Skillet, but you don\'t have to.\n\nCost $4.97 recipe / $1.24 serving\n\n4.68 from 25 votes\n\nMake these fast and easy Creamed Spinach Baked Eggs using items you probably have in your pantry.\n\n![Image 4: Make these fast](https://www.budgetbytes.com/wp-content/uploads/2017/03/x.jpg)\n\n*   ▢ 2 Tbsp butter ($0.27)\n*   ▢ 2 cloves garlic, minced($0.16)\n*   ▢ 2 Tbsp all-purpose flour ($0.02)\n*   ▢ 1.5 cups whole milk ($0.57)\n*   ▢ 1/4 tsp salt ($0.02)\n*   ▢ 4 large eggs ($1.08)\n*   ▢ 2 oz feta ($1.12)\n\n*   Preheat the oven to 400°F. Add the butter and garlic to a skillet and sauté over medium heat for about one minute.\n\n*   Whisk the milk into the butter and flour mixture until there are no lumps.\n\n*   Allow the milk to come to a simmer, whisking often.\n\n*   Use a large spoon to create four wells in the creamed spinach. Crack one egg into each well.\n\n*   Bake the spinach and eggs for about 15 minutes in the preheated 400°F oven.\n\nSee how we calculate recipe costs here.\n\n* * *\n\n*I suggest frozen CHOPPED spinach as opposed to frozen CUT spinach.\n\n## How to Make Creamed Spinach Baked Eggs - Step by Step Photos\n\nBegin by preheating your oven to 400°F.\n'
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox']); p = b.new_page()
    p.goto(BASE + '/index.html'); p.wait_for_timeout(1200)
    r = p.evaluate("t=>{const d=extractCompleteRecipe(recipeReaderTidy(t),'https://www.budgetbytes.com/creamed-spinach-baked-eggs/','x');return d&&[d.ingredients.length,d.instructions.filter(b=>b.type==='step').length,d.ingredients[0]]}", SAMPLE)
    assert r == [7, 5, '2 Tbsp butter ($0.27)'], r
    plain = "Title: X\n\n## Ingredients\n- 1 cup rice\n\n## Instructions\n1. Cook."
    assert p.evaluate("t=>recipeReaderTidy(t)===t", plain), 'text with headings is left alone'
    # v564: opening the recipe fetches and SAVES the steps (the viewer's hidden scale menu used to block the save)
    p2 = b.new_page()
    def handle(r):
        u = r.request.url
        if 'localhost' in u: return r.continue_()
        if u.startswith('https://r.jina.ai/'): return r.fulfill(status=200, body=SAMPLE, headers={'Access-Control-Allow-Origin': '*', 'Content-Type': 'text/plain; charset=utf-8'})
        return r.abort()
    p2.route('**/*', handle); p2.goto(BASE + '/index.html'); p2.wait_for_timeout(1200)
    p2.evaluate("()=>{if(!cats.includes('Dinners'))cats.push('Dinners');meals.push({id:id++,name:'Creamed Spinach Egg Bake',cat:'Dinners',rotation:true,ingredients:['2 Tbsp butter'],instructions:[],originalRecipeUrl:'https://www.budgetbytes.com/creamed-spinach-baked-eggs/',recipeImportPending:true});persist();openSavedMealRecipe(meals.at(-1))}")
    p2.wait_for_timeout(8000)
    assert p2.evaluate("meals.at(-1).instructions.filter(b=>b.type==='step').length") == 5
    print('PASS index.html v563/v564 reader checkbox-list recipes; steps saved from the open recipe')
    b.close()
