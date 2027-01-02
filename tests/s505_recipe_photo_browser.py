"""S505 (Elisabeth's report 2027-01-01 5:33 PM Pacific: recipe photos came out as garbage). A phone camera saves a photo on its side with a note to turn it; the
photo reader ignored that note. Both app files at 360px, with made-up recipes and a stand-in for the reader: the reader gets the photo upright; a photo saved
turned without the note is tried the other ways up; one it can't read says so and shows no stray letters; check boxes, columns, headings and wrapped lines;
Ask Claude to read it, from the Photo window and from Edit recipe, with the wait kept when the app closes; the same with Ask AI off (S510).
Run: python3 tests/s505_recipe_photo_browser.py. Screenshots in /tmp/s505."""
import struct
import sys
from pathlib import Path
from urllib.parse import unquote
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402
OUT = Path('/tmp/s505'); OUT.mkdir(parents=True, exist_ok=True)
sb.fixture.HOOK += r'''window.s505={open:()=>openRecipeImportSourcePicker('photo',true,true),ai:on=>localStorage.setItem(AI_FEATURES_KEY,on?'on':'off'),text:t=>photoRecipeText(t),words:d=>photoTextFromWords(d),
 line:t=>cleanPhotoIngredientLine(t),resume:()=>resumePhotoRecipe(),pending:()=>photoRecipePending(),clear:()=>setPhotoRecipePending(false),notes:()=>document.querySelector('#recipeNotes').value,add:()=>addRecipeToGroup('')};'''
# the reader's stand-in: an upright photo is red at the top left; its answers follow from which way up it sees it
STUB = r'''window.__seen=[];window.__mode='upright';window.open=u=>{(window.__urls??=[]).push(u);return {}};
window.Tesseract={createWorker:async()=>({terminate:async()=>{},recognize:async input=>{const c=input instanceof HTMLCanvasElement?input:null,px=c?[...c.getContext('2d').getImageData(Math.round(c.width*.1),Math.round(c.height*.05),1,1).data]:null,up=!!px&&px[0]>150&&px[2]<100;
 __seen.push([c?.width,c?.height,up]);if(__mode==='hang')return new Promise(()=>{});const ok=up&&__mode!=='bad';return {data:ok?{confidence:80,text:__text}:{confidence:39,text:'SEE | .\n{oscil a\nSa EERE 4'}}}})};
window.__text='Lemon Rice\nIngredients\n[1 2 cups rice\n[11 tsp salt\nFor the sauce:\n1 lemon\nHow to make it:\n* Cook the rice until\nit is soft.\n* Add the lemon.';'''
ANSWER = 'Title: Lemon Rice\nServings: 2\nIngredients\n2 cups rice\nFor the sauce:\n1 lemon\nsalt, to taste\nInstructions\n1. Cook the rice.\n2. Add the lemon.'


def photo(p, turn):
    """A phone-sized JPEG, red at its top left once upright; turn 6 = saved on its side with the camera's note, as Samsung writes it; 0 = on its side without it."""
    side = turn != 1
    data = bytes(p.evaluate('''side=>new Promise(done=>{const c=document.createElement('canvas');c.width=side?1600:1200;c.height=side?1200:1600;const g=c.getContext('2d');if(side){g.translate(0,1200);g.rotate(-Math.PI/2)}
     g.fillStyle='#fff';g.fillRect(0,0,1200,1600);g.fillStyle='#d00';g.fillRect(0,0,600,400);g.fillStyle='#111';g.fillRect(200,800,800,40);c.toBlob(async b=>done([...new Uint8Array(await b.arrayBuffer())]),'image/jpeg',.9)})''', side))
    if turn == 6:
        tiff = b'II*\0' + struct.pack('<IHHHIHHI', 8, 1, 0x0112, 3, 1, 6, 0, 0)
        body = b'Exif\0\0' + tiff
        data = data[:2] + b'\xff\xe1' + struct.pack('>H', len(body) + 2) + body + data[2:]
    return {'name': 'photo.jpg', 'mimeType': 'image/jpeg', 'buffer': data}


def word(text, x, y, conf=90):
    return {'text': text, 'confidence': conf, 'bbox': {'x0': x, 'x1': x + 14 * len(text), 'y0': y, 'y1': y + 24}}


def row(x, y, text, conf=90):
    out = []
    for t in text.split(' '):
        out.append(word(t, x, y, conf)); x += 14 * len(t) + 10
    return out


def run(browser, name):
    tag = name.split('.')[0]

    def fresh():
        c, p, errors, prefix = sb.open_page(browser, name); box = p.locator('.recipe-import-popup'); p.evaluate(STUB); p.evaluate('s505.ai(true)')
        return c, p, errors, p.evaluate, p.wait_for_timeout, box, box.locator('[role=status]').first, box.locator('textarea'), p.get_by_role('button', name='Review recipe', exact=True)
    c, p, errors, ev, wait, box, status, area, review = fresh()

    def step(which):
        """S514: only the choices, or only what belongs to the one picked, with a way back."""
        ask, phone, again = (box.get_by_role('button', name=n).is_visible() for n in ('Ask Claude to read it', 'Read it on this phone', 'Try another way'))
        assert (ask, phone, again, area.is_visible(), review.is_visible()) == ((True, True, False, False, False) if which == 'choose' else (False, False, True, True, True)), which
        told = box.inner_text(); assert ('In Claude, attach' in told) == (which == 'asked') and ('may be wrong' in told) == (which == 'read') and ('is best at' not in told or which == 'choose'), told

    def read(f):
        if not box.locator('.recipe-photo-ask').is_visible(): box.get_by_role('button', name='Try another way').click(); step('choose')
        ev('__seen.length=0'); box.locator('input[type=file]').set_input_files(f); p.wait_for_function("!/Reading/.test(document.querySelector('.recipe-import-popup [role=status]').textContent)")
    # S510: Ask AI off in Settings has the same choices, like Import a list on Groceries
    ev('s505.ai(false);s505.open()'); wait(500)
    assert box.locator('.recipe-photo-ask').inner_text() == 'Ask Claude to read it' and box.get_by_role('button', name='Read it on this phone').count() == 1
    assert not area.is_visible() and not review.is_visible(); step('choose'); p.screenshot(path=str(OUT / f'{tag}-no-ai.png'))
    ev("__mode='bad'"); read(photo(p, 6))
    assert 'could not read this photo' in status.inner_text() and 'or ask Claude to read it' in status.inner_text() and not area.is_visible() and area.input_value() == '' and len(ev('__seen')) == 4, status.inner_text()
    step('choose'); p.screenshot(path=str(OUT / f'{tag}-unreadable.png')); p.go_back(); wait(500)
    # a camera photo is handed over upright, then reads into a tidy recipe
    ev("s505.ai(true);__mode='upright';s505.open()"); wait(500); p.screenshot(path=str(OUT / f'{tag}-window.png'))
    read(photo(p, 6)); assert ev('__seen') == [[2200, 2933, True]], ev('__seen')
    assert area.input_value() == 'Lemon Rice\nIngredients\n2 cups rice\n1 tsp salt\nFor the sauce:\n1 lemon\nInstructions\nCook the rice until it is soft.\nAdd the lemon.', area.input_value()
    step('read'); p.screenshot(path=str(OUT / f'{tag}-read.png'))
    ev("__mode='hang'"); box.get_by_role('button', name='Try another way').click(); box.locator('input[type=file]').set_input_files(photo(p, 1)); wait(400)
    assert status.inner_text() == 'Reading photo…' and not box.locator('.recipe-photo-ask').is_visible(); p.screenshot(path=str(OUT / f'{tag}-reading.png'))
    box.get_by_role('button', name='Try another way').click(); step('choose'); assert status.inner_text() == ''; ev("__mode='upright'")
    read(photo(p, 1)); assert ev('__seen') == [[2200, 2933, True]]
    read(photo(p, 0)); assert ev('__seen.length') == 2 and ev('__seen[1][2]') and 'Lemon Rice' in area.input_value(), ev('__seen')
    review.click(); p.wait_for_function("document.querySelector('#editor #name')?.value==='Lemon Rice'"); wait(600)
    assert p.locator('#ingredients').input_value().split('\n') == ['2 cups rice', '1 tsp salt', 'For the sauce:', '1 lemon'] and 'Cook the rice until it is soft.' in p.locator('#recipeInstructions').input_value() and ev('s505.notes()') == ''
    assert not errors, errors; c.close(); c, p, errors, ev, wait, box, status, area, review = fresh()
    ev('s505.ai(false)')
    # Ask Claude to read it, with Ask AI off: the request goes along, the paste box waits, and is back after the app was closed
    ev('s505.open()'); wait(500); box.get_by_role('button', name='Ask Claude to read it').click(); p.wait_for_function('window.__urls?.length')
    url = unquote(ev('__urls.at(-1)')); assert url.startswith('https://claude.ai/new?q=Read the recipe in the photo') and 'Do not add, change or guess' in url
    assert area.is_visible() and area.input_value() == '' and ev('!!s505.pending()') and 'paste it here' in box.inner_text(); step('asked'); p.screenshot(path=str(OUT / f'{tag}-asked.png'))
    box.get_by_role('button', name='Try another way').click(); step('choose'); assert ev('s505.pending()') is None; ev('__urls.length=0'); box.locator('.recipe-photo-ask').click(); p.wait_for_function('__urls.length')
    review.click(); wait(200); assert status.inner_text() == 'Paste the answer first.'
    area.fill('I see no photo.'); review.click(); wait(300); assert 'No ingredients were found' in status.inner_text() and box.count() == 1
    area.fill(ANSWER); assert ev('s505.pending().text') == ANSWER
    p.reload(); wait(900); ev('follow126.seed()'); ev('quietSeed()'); ev(STUB); ev('s505.ai(false)'); wait(1500); ev('s505.resume()'); wait(300); assert box.count() == 1; assert area.input_value() == ANSWER, 'back with what was pasted'; step('asked')
    review.click(); p.wait_for_function("document.querySelector('#editor #name')?.value==='Lemon Rice'"); wait(600)
    assert p.locator('#ingredients').input_value().split('\n') == ['2 cups rice', 'For the sauce:', '1 lemon', 'salt, to taste'] and ev('s505.pending()') is None
    assert not errors, errors; c.close(); c, p, errors, ev, wait, box, status, area, review = fresh()
    # closing the window ends the wait
    ev('s505.open()'); wait(500); box.locator('.recipe-photo-ask').click(); wait(300); p.go_back(); wait(500); assert box.count() == 0 and ev('s505.pending()') is None; ev('s505.resume()'); wait(300); assert box.count() == 0
    # the same from New and Edit recipe
    ev('s505.add()'); wait(900); ev('__urls.length=0'); p.get_by_label('Import recipe from a photo').click(); wait(400); p.screenshot(path=str(OUT / f'{tag}-editor-menu.png'))
    p.get_by_role('button', name='Ask Claude to read it').click(); p.wait_for_function('__urls.length'); wait(300); p.screenshot(path=str(OUT / f'{tag}-editor-paste.png'))
    p.get_by_label('Recipe text').fill(ANSWER); p.get_by_label('Import pasted recipe').click(); wait(700); assert p.locator('#editor #name').input_value() == 'Lemon Rice' and '2 cups rice' in p.locator('#ingredients').input_value()
    assert not errors, errors; c.close(); c, p, errors, ev, wait, box, status, area, review = fresh(); ev('s505.ai(false)'); ev('s505.add()'); wait(900); p.get_by_label('Import recipe from a photo').click(); wait(400); assert p.get_by_role('button', name='Ask Claude to read it').is_visible() and p.get_by_role('button', name='Choose photo').is_visible()
    # two columns, one after the other; an amount column stays with its names; stray letters go
    left = ['What you need:', '2 cups long rice', '1 large lemon', '3 sliced carrots', 'salt and pepper']; right = ['How to make it:', 'Cook the rice until soft then', 'drain and leave for five minutes.', 'Add the lemon juice and the', 'carrots and stir them through.']
    data = {'lines': [{'words': row(20, 100 + i * 40, a) + row(420, 100 + i * 40, b)} for i, (a, b) in enumerate(zip(left * 2, right * 2))] + [{'words': row(20, 900, 'xq | ,', 30)}]}
    text = ev('d=>s505.words(d)', data); assert '\f' in text and text.split('\n')[1] == '2 cups long rice' and 'xq' not in text, text
    table = {'lines': [{'words': row(20, 100 + i * 40, '200 grams') + row(420, 100 + i * 40, 'plain white flour ' + str(i))} for i in range(14)]}
    assert ev('d=>s505.words(d)', table).split('\n')[0] == '200 grams plain white flour 0'
    # S507: an ad beside the list (few words read well), after a wide gap; a check box read as a letter; an amount that is lost; a full-width line below stays whole
    names = ['small pasta noodles', 'frozen green peas', 'thick cut bacon (cooked and', 'chopped)', 'grated parmesan cheese']; ad = ['xx', 'Medicine™ helps', 'adults with', 'overweight who', 'weight off.']
    rows = [{'words': row(20, 60, 'Ingredients')}] + [{'words': ([word('E', 20, 100 + i * 40, 30)] if n != 'chopped)' else []) + row(60, 100 + i * 40, ('' if n == 'chopped)' else '2 cups ') + n) + row(700, 100 + i * 40, a, 75 if i else 0)} for i, (n, a) in enumerate(zip(names, ad))]
    rows += [{'words': [word('[HE', 20, 300, 33)] + row(70, 300, 'tsp salt to taste') + [word('x', 400, 300, 20)]}, {'words': row(20, 340, 'For the Creamy Dressing:')}, {'words': row(20, 380, '1 cup mayonnaise')}, {'words': row(20, 460, 'a wide line that goes on all the way across the whole page below the ad and stays whole')}]
    got = ev('d=>s505.text(s505.words(d))', {'lines': rows}).split('\n')
    assert got == ['Ingredients', '2 cups small pasta noodles', '2 cups frozen green peas', '2 cups thick cut bacon (cooked and chopped)', '2 cups grated parmesan cheese', '? tsp salt to taste', 'For the Creamy Dressing:', '1 cup mayonnaise', 'a wide line that goes on all the way across the whole page below the ad and stays whole'], got
    amounts = {'lines': [{'words': row(20, 100 + i * 40, 'plain flour') + row(700, 100 + i * 40, '200 grams')} for i in range(6)]}
    assert ev('d=>s505.words(d)', amounts).split('\n')[0] == 'plain flour 200 grams', 'an amount after a wide gap stays with its name'
    for raw, want in {'[1 1/2 tsp salt': '½ tsp salt', 'L1 2 cups milk': '2 cups milk', '[1]: 1 tsp salt': '1 tsp salt', '1 1/2 cups milk': '1½ cups milk', '11 oz pasta': '11 oz pasta', '1 12 oz can tomatoes': '1 12 oz can tomatoes', '1 2 TBS oil': '2 TBS oil', '2 eggs': '2 eggs', '=| 3/4 cup milk': '¾ cup milk', 'about 2 cups milk': 'about 2 cups milk', 'add 2 cups milk': 'add 2 cups milk', '1 large egg': '1 large egg'}.items():
        assert ev('t=>s505.line(t)', raw) == want, (raw, ev('t=>s505.line(t)', raw))
    assert ev("s505.text('just some words')") == 'just some words' and ev("s505.text('')") == ''
    assert not errors, errors
    c.close(); print(name, 'PASS', flush=True)


with sync_playwright() as pw:
    b = pw.chromium.launch()
    for n in sys.argv[1:] or ['index.html', 'meal-rotation-test.html']:
        run(b, n)
    b.close()
