"""S504 (Elisabeth's report 2027-01-01 5:33 PM Pacific: recipe photos came out as garbage). A phone camera saves a photo on its side with a note to turn it; the
photo reader ignored that note. Both app files at 360px, with made-up recipes and a stand-in for the reader: the reader gets the photo upright; a photo saved
turned without the note is tried the other ways up; one it can't read says so and shows no stray letters; check boxes, columns, headings and wrapped lines;
Ask Claude to read it, from the Photo window and from Edit recipe, with the wait kept when the app closes; Ask AI off has neither.
Run: python3 tests/s504_recipe_photo_browser.py. Screenshots in /tmp/s504."""
import struct
import sys
from pathlib import Path
from urllib.parse import unquote
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).parent))
import sides_batch127_browser as sb  # noqa: E402
OUT = Path('/tmp/s504'); OUT.mkdir(parents=True, exist_ok=True)
sb.fixture.HOOK += r'''window.s504={open:()=>openRecipeImportSourcePicker('photo',true,true),ai:on=>localStorage.setItem(AI_FEATURES_KEY,on?'on':'off'),text:t=>photoRecipeText(t),words:d=>photoTextFromWords(d),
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
        c, p, errors, prefix = sb.open_page(browser, name); box = p.locator('.recipe-import-popup'); p.evaluate(STUB); p.evaluate('s504.ai(true)')
        return c, p, errors, p.evaluate, p.wait_for_timeout, box, box.locator('[role=status]').first, box.locator('textarea'), p.get_by_role('button', name='Review recipe', exact=True)
    c, p, errors, ev, wait, box, status, area, review = fresh()

    def read(f):
        ev('__seen.length=0'); box.locator('input[type=file]').set_input_files(f); p.wait_for_function("!/Reading/.test(document.querySelector('.recipe-import-popup [role=status]').textContent)")
    # Ask AI off: only the phone's reader
    ev('s504.ai(false);s504.open()'); wait(500)
    assert box.get_by_role('button').all_inner_texts()[1:] == ['Choose photo', 'Review recipe'] or not box.locator('.recipe-photo-ask').count()
    assert not area.is_visible() and not review.is_visible(); p.screenshot(path=str(OUT / f'{tag}-no-ai.png'))
    ev("__mode='bad'"); read(photo(p, 6))
    assert 'could not read this photo' in status.inner_text() and 'type the recipe in' in status.inner_text() and not area.is_visible() and area.input_value() == '' and len(ev('__seen')) == 4, status.inner_text()
    p.screenshot(path=str(OUT / f'{tag}-unreadable.png')); p.go_back(); wait(500)
    # a camera photo is handed over upright, then reads into a tidy recipe
    ev("s504.ai(true);__mode='upright';s504.open()"); wait(500); p.screenshot(path=str(OUT / f'{tag}-window.png'))
    read(photo(p, 6)); assert ev('__seen') == [[1200, 1600, True]], ev('__seen')
    assert area.input_value() == 'Lemon Rice\nIngredients\n2 cups rice\n1 tsp salt\nFor the sauce:\n1 lemon\nInstructions\nCook the rice until it is soft.\nAdd the lemon.', area.input_value()
    p.screenshot(path=str(OUT / f'{tag}-read.png'))
    read(photo(p, 1)); assert ev('__seen') == [[1200, 1600, True]]
    read(photo(p, 0)); assert ev('__seen.length') == 2 and ev('__seen[1][2]') and 'Lemon Rice' in area.input_value(), ev('__seen')
    review.click(); p.wait_for_function("document.querySelector('#editor #name')?.value==='Lemon Rice'"); wait(600)
    assert p.locator('#ingredients').input_value().split('\n') == ['2 cups rice', '1 tsp salt', 'For the sauce:', '1 lemon'] and 'Cook the rice until it is soft.' in p.locator('#recipeInstructions').input_value() and ev('s504.notes()') == ''
    assert not errors, errors; c.close(); c, p, errors, ev, wait, box, status, area, review = fresh()
    # Ask Claude to read it: the request goes along, the paste box waits, and is back after the app was closed
    ev('s504.open()'); wait(500); box.get_by_role('button', name='Ask Claude to read it').click(); p.wait_for_function('window.__urls?.length')
    url = unquote(ev('__urls.at(-1)')); assert url.startswith('https://claude.ai/new?q=Read the recipe in the photo') and 'Do not add, change or guess' in url
    assert area.is_visible() and area.input_value() == '' and ev('!!s504.pending()') and 'paste it here' in box.inner_text(); p.screenshot(path=str(OUT / f'{tag}-asked.png'))
    review.click(); wait(200); assert status.inner_text() == 'Paste the answer first.'
    area.fill('I see no photo.'); review.click(); wait(300); assert 'No ingredients were found' in status.inner_text() and box.count() == 1
    area.fill(ANSWER); assert ev('s504.pending().text') == ANSWER
    p.reload(); wait(900); ev('follow126.seed()'); ev('quietSeed()'); ev(STUB); wait(1500); ev('s504.resume()'); wait(300); assert box.count() == 1; assert area.input_value() == ANSWER, 'back with what was pasted'
    review.click(); p.wait_for_function("document.querySelector('#editor #name')?.value==='Lemon Rice'"); wait(600)
    assert p.locator('#ingredients').input_value().split('\n') == ['2 cups rice', 'For the sauce:', '1 lemon', 'salt, to taste'] and ev('s504.pending()') is None
    assert not errors, errors; c.close(); c, p, errors, ev, wait, box, status, area, review = fresh()
    # closing the window ends the wait
    ev('s504.open()'); wait(500); box.locator('.recipe-photo-ask').click(); wait(300); p.go_back(); wait(500); assert box.count() == 0 and ev('s504.pending()') is None; ev('s504.resume()'); wait(300); assert box.count() == 0
    # the same from New and Edit recipe
    ev('s504.add()'); wait(900); ev('__urls.length=0'); p.get_by_label('Import recipe from a photo').click(); wait(400); p.screenshot(path=str(OUT / f'{tag}-editor-menu.png'))
    p.get_by_role('button', name='Ask Claude to read it').click(); p.wait_for_function('__urls.length'); wait(300); p.screenshot(path=str(OUT / f'{tag}-editor-paste.png'))
    p.get_by_label('Recipe text').fill(ANSWER); p.get_by_label('Import pasted recipe').click(); wait(700); assert p.locator('#editor #name').input_value() == 'Lemon Rice' and '2 cups rice' in p.locator('#ingredients').input_value()
    assert not errors, errors; c.close(); c, p, errors, ev, wait, box, status, area, review = fresh(); ev('s504.ai(false)'); ev('s504.add()'); wait(900); p.get_by_label('Import recipe from a photo').click(); wait(400); assert p.get_by_role('button', name='Ask Claude to read it').count() == 0 and p.get_by_role('button', name='Choose photo').is_visible()
    # two columns, one after the other; an amount column stays with its names; stray letters go
    left = ['What you need:', '2 cups long rice', '1 large lemon', '3 sliced carrots', 'salt and pepper']; right = ['How to make it:', 'Cook the rice until soft then', 'drain and leave for five minutes.', 'Add the lemon juice and the', 'carrots and stir them through.']
    data = {'lines': [{'words': row(20, 100 + i * 40, a) + row(420, 100 + i * 40, b)} for i, (a, b) in enumerate(zip(left * 2, right * 2))] + [{'words': row(20, 900, 'xq | ,', 30)}]}
    text = ev('d=>s504.words(d)', data); assert '\f' in text and text.split('\n')[1] == '2 cups long rice' and 'xq' not in text, text
    table = {'lines': [{'words': row(20, 100 + i * 40, '200 grams') + row(420, 100 + i * 40, 'plain white flour ' + str(i))} for i in range(14)]}
    assert ev('d=>s504.words(d)', table).split('\n')[0] == '200 grams plain white flour 0'
    for raw, want in {'[1 1/2 tsp salt': '½ tsp salt', 'L1 2 cups milk': '2 cups milk', '[1]: 1 tsp salt': '1 tsp salt', '1 1/2 cups milk': '1½ cups milk', '11 oz pasta': '11 oz pasta', '1 12 oz can tomatoes': '1 12 oz can tomatoes', '1 2 TBS oil': '2 TBS oil', '2 eggs': '2 eggs', '1 large egg': '1 large egg'}.items():
        assert ev('t=>s504.line(t)', raw) == want, (raw, ev('t=>s504.line(t)', raw))
    assert ev("s504.text('just some words')") == 'just some words' and ev("s504.text('')") == ''
    assert not errors, errors
    c.close(); print(name, 'PASS', flush=True)


with sync_playwright() as pw:
    b = pw.chromium.launch()
    for n in sys.argv[1:] or ['index.html', 'meal-rotation-test.html']:
        run(b, n)
    b.close()
