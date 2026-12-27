"""v874 (S220): web clipping. Meal Rotation is in the phone's Share menu (share_target in manifest.webmanifest), which opens
index.html?share-url=&share-text=&share-title=. A shared link opens a New recipe filled in by the website reader (nothing saved until
the check); shared text without a link goes through Paste a whole recipe. It starts Paused; saved with no group it sits under
Clipped recipes in Meal Groups (clippedRecipe marker, like AI recipes); giving it a group drops the marker. A link already saved on a
recipe asks first: Open it / Import again / Cancel. Parameters are removed at once. Both app files, 360px.
Run: python3 tests/v874_web_clip_browser.py"""
import sys, json
from pathlib import Path
from urllib.parse import quote
sys.path.insert(0, str(Path(__file__).parent))
from playwright.sync_api import sync_playwright
import sides_batch127_browser as sb

sb.fixture.HOOK += r'''window.h874={
 meals:()=>meals.map(m=>({id:String(m.id),name:m.name,cat:m.cat,clipped:m.clippedRecipe===true,rotation:!!m.rotation,url:m.url||'',ing:m.ingredients||[],draft:!!m._scheduledEditorDraft})),
 sec:()=>readGroupPageSections(),
 newIn:cat=>{addRecipeToGroup(cat);return true},
 editing:()=>editId===null?null:String(editId),
 viewer:()=>recipeViewer?String(recipeViewer.mealId??recipeViewer.meal?.id):null,
 setCat:(id,cat)=>{const m=meals.find(x=>String(x.id)===String(id));m.cat=cat;persist();return m.clippedRecipe===undefined},
 valid:bad=>{const list=JSON.parse(JSON.stringify(meals));if(bad)list[0].clippedRecipe='yes';try{normalizeImportedBackup({version:2,cats:[...cats],meals:list});return true}catch(e){return e.message}}
};'''

LONG = 'Lemon Garlic Butter Chicken Thighs with Crispy Smashed Potatoes and a Very Long Wrapping Name'
PAGE = '<!doctype html><html><head><title>x</title><script type="application/ld+json">' + json.dumps({
    '@context': 'https://schema.org', '@type': 'Recipe', 'name': LONG, 'url': 'https://www.example.com/lemon-chicken/',
    'recipeIngredient': ['2 lb chicken thighs', '4 cloves garlic, minced', '1 lemon, juiced', '3 tbsp butter', '1/2 cup half &amp; half'],
    'description': 'It&#039;s easy &amp; quick.',
    'recipeInstructions': [{'@type': 'HowToStep', 'text': 'Season the chicken. Don&#039;t skip it.'}, {'@type': 'HowToStep', 'text': 'Roast at 425F for 35 minutes.'}],
    'prepTime': 'PT15M', 'totalTime': 'PT50M', 'recipeYield': '4'}) + '</script></head><body><h1>x</h1></body></html>'


def run(b, name):
    c, p, errors, _ = sb.open_page(b, name)
    ev = p.evaluate
    hits = []
    def reader(route):
        hits.append(route.request.url); route.fulfill(status=200, body=PAGE, content_type='text/html')
    p.route('https://recipe-reader.elisabethball19.workers.dev/**', reader)
    p.route('https://r.jina.ai/**', reader)
    base = 'http://batch1.test/' + name
    short = name.split('.')[0]
    names0 = [m['name'] for m in ev('h874.meals()')]

    # 1. Chrome shares the page: link in text, title separate
    link = 'https://www.example.com/lemon-chicken/?utm_source=share'
    p.goto(base + '?share-title=' + quote('Lemon chicken | Example') + '&share-text=' + quote(link)); p.wait_for_timeout(2500)
    assert p.url == base, ('parameters removed', p.url)
    assert hits, 'reader called'
    eid = ev('h874.editing()'); assert eid, 'New recipe editor open'
    assert p.locator('#name').input_value() == LONG, p.locator('#name').input_value()
    assert '4 cloves garlic, minced' in p.locator('#ingredients').input_value()
    assert 'Roast at 425F' in p.locator('#recipeInstructions').input_value()
    assert p.locator('#url').input_value().startswith('https://www.example.com/lemon-chicken')
    assert not p.locator('#rotation').is_checked(), 'starts Paused'
    # v875: HTML codes from the website become real characters
    assert 'half & half' in p.locator('#ingredients').input_value(), p.locator('#ingredients').input_value()
    assert "Don't skip it." in p.locator('#recipeInstructions').input_value()
    assert p.locator('#recipeNotes').input_value() == "It's easy & quick.", p.locator('#recipeNotes').input_value()
    # v875: no group, so no In rotation / Paused
    assert p.locator('#recipeStatus').is_visible() and ev("document.getElementById('recipeStatus').classList.contains('is-muted')") and p.locator('#recipeStatus input[type=radio]').first.is_disabled(), 'v880: shown but muted with no group'
    assert p.locator('.meal-group-assigned-list').first.text_content() == 'Clipped recipes'
    assert p.locator('.meal-group-row.is-unassigned').all_text_contents() == ['Clipped recipes'], 'v880: shown as a grey row'
    assert [m['name'] for m in ev('h874.meals()') if m['name'] not in names0 + ['Leftovers']] == [''], 'only the unsaved draft (Leftovers card appears on a fresh load)'
    p.screenshot(path='/tmp/v874-%s-editor.png' % short, full_page=False)
    p.locator('#save').tap(); p.wait_for_timeout(900)
    saved = [m for m in ev('h874.meals()') if m['id'] == eid][0]
    assert saved['clipped'] and saved['cat'] == '' and not saved['rotation'], saved
    sec = p.locator('.master-group-section[data-group-section="clipped"]')
    assert sec.count() == 1 and sec.locator('.master-group-section-count').text_content() == '1 meal'
    p.screenshot(path="/tmp/v874-%s-groups.png" % short)
    assert sec.locator(".master-group-section-body").is_visible() and sec.locator('.unassigned-row[data-meal-id="%s"]' % eid).is_visible()
    assert p.locator('.master-group-section[data-group-section="unassigned"]').count() == 0, 'not in Unassigned meals'
    p.screenshot(path='/tmp/v874-%s-groups.png' % short, full_page=False)
    # v875: the search list says just 'Clipped recipes' (no Paused: that section has no In rotation / Paused)
    p.locator('.groups-page-search').fill('Lemon Garlic Butter'); p.wait_for_timeout(400)
    metas = p.locator('.groups-search-result:not(.kitchen-note-result) .groups-search-meta').all_text_contents(); assert metas == ['Clipped recipes'], metas
    p.locator('.groups-page-search').fill('Chicken Curry'); p.wait_for_timeout(400)
    metas = p.locator('.groups-search-result .groups-search-meta').all_text_contents(); assert metas and all(' · ' in m for m in metas), metas
    p.screenshot(path='/tmp/v875-%s-search.png' % short)
    p.locator('.groups-page-search').fill(''); p.wait_for_timeout(200)
    assert ev('h874.valid(false)') is True and 'clipped' in ev('h874.valid(true)'), 'backup check'
    p.reload(); p.wait_for_timeout(1300); assert ev('h874.editing()') is None, 'reload does not repeat it'

    # 2. same link again, other spelling: asks first
    n = len(ev('h874.meals()'))
    def share_again():
        p.goto(base + '?share-url=' + quote('https://example.com/lemon-chicken#comments')); p.wait_for_timeout(1300)
        d = p.get_by_text('You already have this recipe', exact=True); assert d.is_visible(); return d
    share_again(); p.screenshot(path='/tmp/v874-%s-duplicate.png' % short)
    dlg = p.get_by_role('dialog', name='You already have this recipe')
    panel = dlg.bounding_box()
    for label in ['Open it', 'Import again', 'Close']:
        box = dlg.get_by_role('button', name=label, exact=True).bounding_box(); assert box and box['x'] >= panel['x'] + 8 and box['x'] + box['width'] <= panel['x'] + panel['width'] - 8, (label, box, panel)
    # same look as the Add a photo pop-up
    a, b2 = [dlg.get_by_role('button', name=l, exact=True).evaluate('e=>{const s=getComputedStyle(e),g=e.querySelector("svg").getBoundingClientRect();return [Math.round(e.getBoundingClientRect().height),s.fontSize,s.borderRadius,Math.round(g.width)]}') for l in ['Open it', 'Import again']]
    assert a == b2, (a, b2)
    p.get_by_role('button', name='Open it', exact=True).tap(); p.wait_for_timeout(800)
    assert ev('h874.viewer()') == eid and len(ev('h874.meals()')) == n
    p.go_back(); p.wait_for_timeout(600); assert ev('h874.viewer()') is None, 'Back closes the recipe'
    share_again(); p.get_by_role('dialog', name='You already have this recipe').get_by_role('button', name='Close', exact=True).tap(); p.wait_for_timeout(500)
    assert ev('h874.editing()') is None and ev('h874.viewer()') is None and len(ev('h874.meals()')) == n
    assert p.get_by_role('dialog', name='You already have this recipe').count() == 0
    share_again(); p.go_back(); p.wait_for_timeout(600)
    assert p.get_by_role('dialog', name='You already have this recipe').count() == 0, 'Back closes it'
    assert ev('h874.editing()') is None and len(ev('h874.meals()')) == n
    share_again(); p.get_by_role('button', name='Import again', exact=True).tap(); p.wait_for_timeout(1500)
    assert ev('h874.editing()') and p.locator('#name').input_value() == LONG
    p.locator('#cancel').tap(); p.wait_for_timeout(600)
    assert ev('h874.editing()') is None and len(ev('h874.meals()')) == n, 'cancel keeps nothing'

    # v875: a new recipe in a weekly group shows In rotation / Paused right under Meal Groups
    p.goto(base); p.wait_for_timeout(1200); ev('h874.newIn("Rice")'); p.wait_for_timeout(500)
    st = p.locator('#recipeStatus'); assert st.is_visible()
    assert ev("document.getElementById('categoryRows').nextElementSibling===document.getElementById('recipeStatus')")
    # v876: the three + icons match (box, glyph, right edge); the status sits close under Meal Groups, indented
    g = ev('''()=>['#editor .todo-header-add','#editor .meal-group-editor-heading .meal-group-picker-button','#editor .tags-header-add'].map(q=>{const b=document.querySelector(q),r=b.getBoundingClientRect(),v=b.querySelector('svg').getBoundingClientRect();return [Math.round(r.width),Math.round(r.height),Math.round(v.width),Math.round(v.right)]})''')
    assert g[0] == g[1] == g[2], g
    # v877: every heading row is 44px; the radios sit as close under Meal Groups as a text box under its heading (8px); the + icons end on the boxes' right edge
    m = ev('''()=>{const R=e=>e.getBoundingClientRect(),txt=e=>{const r=document.createRange();r.selectNodeContents(e.firstChild);return r.getBoundingClientRect()};const g=document.querySelector('.meal-group-editor-heading'),n=document.querySelector('#editorNotesSection>summary');return {rows:['#editorIngredientsSection>summary','#editorInstructionsSection>summary','#editorNotesSection>summary','#recipeMakeAhead>summary','.meal-group-editor-heading','details[data-editor-section=tags]>summary'].map(q=>Math.round(R(document.querySelector(q)).height)),radio:Math.round(R(document.querySelector('#recipeStatus input[type=radio]')).top-R([...document.querySelectorAll('.meal-group-row')].pop()).bottom),box:Math.round(R(document.getElementById('recipeNotes')).top-txt(n).bottom),radioLeft:R(document.querySelector('#recipeStatus')).left-R(g).left,box_r:Math.round(R(document.getElementById('recipeNotes')).right),tagGap:Math.round(R(document.querySelector('.recipe-tag-add input')).top-R(document.querySelector('details[data-editor-section=tags]>summary')).bottom)}}''')
    assert m['rows'] == [34] * 6 and 0 <= m['radio'] <= 12  # v880: the radios sit just under the last group row and m['radioLeft'] >= 10, m  # v878: the tag box moved into the Add tags pop-up
    assert all(x[3] == m['box_r'] for x in g), (g, m)
    st.scroll_into_view_if_needed(); p.evaluate('window.scrollBy(0,-260)'); p.wait_for_timeout(200); p.screenshot(path='/tmp/v875-%s-status.png' % short)
    p.locator('#cancel').tap(); p.wait_for_timeout(500)
    # 3. shared text with no link: Paste a whole recipe
    text = 'Easy Pancakes\nIngredients\n1 cup flour\n2 eggs\n1 cup milk\nInstructions\nWhisk everything.\nCook on a hot pan.'
    p.goto(base + '?share-text=' + quote(text)); p.wait_for_timeout(1500)
    assert ev('h874.editing()'), 'editor for text'
    assert p.locator('#name').input_value() == 'Easy Pancakes', p.locator('#name').input_value()
    assert '2 eggs' in p.locator('#ingredients').input_value()
    p.locator('#save').tap(); p.wait_for_timeout(800)
    assert p.locator('.master-group-section[data-group-section="clipped"] .master-group-section-count').text_content() == '2 meals'
    # Undo removes it
    p.locator('#undo').tap(); p.wait_for_timeout(600)
    assert not any(m['name'] == 'Easy Pancakes' and not m['draft'] for m in ev('h874.meals()')), 'Undo'

    # 4. a group drops the marker; the section goes away when empty
    assert ev('h874.setCat(%s,"Rice")' % json.dumps(eid)) is True
    p.reload(); p.wait_for_timeout(1200)
    assert not any(m['clipped'] for m in ev('h874.meals()')), 'marker gone'

    # 5. junk shares open the app as usual
    for q in ['?share-text=', '?share-title=Hello', '?share-url=javascript:alert(1)']:
        p.goto(base + q); p.wait_for_timeout(1000)
        assert ev('h874.editing()') is None and p.url == base, (q, p.url, ev('[mealPersistence.recovery, document.querySelectorAll("[role=dialog]").length, document.body.innerText.slice(0,300)]'))
    assert not errors, errors
    c.close(); print(name, 'PASS')


if __name__ == '__main__':
  with sync_playwright() as pw:
    b = pw.chromium.launch()
    for n in ['index.html', 'meal-rotation-test.html']:
        run(b, n)
    b.close()
