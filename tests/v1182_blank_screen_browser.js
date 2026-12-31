/* S426 (Task Planner's S364): an update with a new script, opened while an older worker is still in charge, came with the browser's own older copy of it and could open blank.
   Every file the page names now comes from one update; a page that draws nothing opens again by itself, then says so. Saved recipes and plan stay as they are.
   Run: node tests/v1182_blank_screen_browser.js   (OLD_WORKER=<file> with OLD_ONLY=1 shows it failing; OLD_WORKER alone starts from that worker, closes the app once, and goes on) */
const { chromium } = require('playwright');
const http = require('http'), fs = require('fs'), path = require('path');
const root = path.resolve(__dirname, '..'), TEST = 'meal-rotation-test.html', types = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.png': 'image/png', '.webmanifest': 'application/manifest+json' };
let failures = 0; const ok = (cond, msg) => { console.log((cond ? 'PASS ' : 'FAIL ') + msg); if (!cond) failures++; };
const old = process.env.OLD_WORKER, oldOnly = process.env.OLD_ONLY;
(async () => {
  let live = 9001; const fail = new Set();
  // extra.js comes with 9002 and is in no worker's list; from 9003 ui.js needs its newer version.
  const server = http.createServer((req, res) => {
    const rel = decodeURIComponent(new URL(req.url, 'http://x').pathname).slice(1) || 'index.html', extra = rel === 'extra.js' && live >= 9002, file = path.join(root, rel);
    if (fail.has(rel) || (!extra && !fs.existsSync(file))) { res.writeHead(404); return res.end(); }
    let body = extra ? `window.extraVersion=${live};` : fs.readFileSync(rel === 'service-worker.js' && old && (oldOnly || live === 9001) ? old : file);
    if (rel === 'service-worker.js') body = String(body).replace(/SHELL_VERSION = 'v\d+'/, `SHELL_VERSION = 'v${live}'`);
    if (rel === 'ui.js') body = (live >= 9003 ? `if(window.extraVersion!==${live})throw Error('old extra '+window.extraVersion);` : '') + body + `;window.codeVersion=${live};`;
    if (rel === 'index.html' && live >= 9002) body = String(body).replace('<script src="./state.js">', '<script src="./extra.js"></script><script src="./state.js">');
    if (rel === TEST) body = String(body).replace('<head>', `<head><script>window.codeVersion=${live}</script>`);
    res.writeHead(200, { 'Content-Type': types[path.extname(rel)] || 'application/octet-stream', 'Cache-Control': 'max-age=600', 'Last-Modified': new Date(1798380000000 + (live - 9000) * 45000).toUTCString() }); res.end(body);
  });
  await new Promise(r => server.listen(0, r)); const base = `http://localhost:${server.address().port}/`, browser = await chromium.launch(), size = { viewport: { width: 360, height: 740 } };
  const drawn = p => p.waitForFunction(() => document.readyState === 'complete' && document.getElementById('tabs')?.childElementCount && document.getElementById('list').childElementCount && !document.getElementById('mealDataRecovery'), null, { timeout: 12000 }).then(() => p.waitForTimeout(150)).then(() => true, () => false);
  // saved recipes and a plan, there before the app opens the first time
  const seed = c => c.addInitScript(() => {
    if (window.localStorage.getItem('mealRotationDataV1')) return;
    const recipe = (id, name) => ({ id, name, cat: 'Meals', rotation: true, ingredients: ['1 cup rice'], instructions: [{ type: 'step', text: 'Cook rice.' }], url: '', favorite: id === 1 });
    const plan = { id: 'original', name: 'Dinner', weekdayCategories: { Monday: ['Meals'] }, weekdayMealOverrides: { 'Monday::Meals': '1' }, cycleRetainedSlots: { 'Monday::Meals': '1' }, cycleSlotChoices: { 'Monday::Meals': { mealId: '1', parentId: '', retain: true } }, occasionalMeals: { Friday: '3' }, weekdayRecipeFilters: {}, pinnedCats: [] };
    for (const [key, value] of Object.entries({ mealRotationDataV1: { cats: ['Meals', 'Other'], active: 'Meals', meals: [1, 2, 3].map(n => recipe(n, 'Blank check soup ' + n)) }, mealRotationPlansV1: { plans: [plan], activeId: 'original' }, mealRotationShowPlanTabsV1: false })) window.localStorage.setItem(key, JSON.stringify(value));
    window.localStorage.setItem('mealRotationTutorialStageV1', 'done');
  });
  const c = await browser.newContext(size), errors = []; await seed(c);
  const open = async (page = 'index.html') => { const p = await c.newPage(); let loads = 0; p.on('load', () => loads++); p.on('pageerror', e => errors.push(e.message)); await p.goto(base + page); const good = await drawn(p); return { p, good, loads, seen: await p.evaluate(() => [window.codeVersion, window.extraVersion].join()) }; };
  const saved = p => p.evaluate(() => JSON.stringify(Array.from({ length: window.localStorage.length }, (_, i) => window.localStorage.key(i)).filter(k => /^mealRotation/.test(k) && !k.startsWith('mealRotationTestSandbox') && k !== 'mealRotationBackupNudgeV1').sort().map(k => [k, window.localStorage.getItem(k)])));
  const diff = (a, b) => { const x = new Map(JSON.parse(a)), y = new Map(JSON.parse(b)); return [...new Set([...x.keys(), ...y.keys()])].filter(k => x.get(k) !== y.get(k)).map(k => k + ' ' + x.get(k) + ' -> ' + y.get(k)).join(' | ').slice(0, 600); };
  let { p: behind } = await open(); await behind.evaluate(() => navigator.serviceWorker.ready.then(() => 1)); await behind.waitForFunction(async () => !(await navigator.serviceWorker.getRegistration()).installing);
  for (let i = 0; i < 2; i++) { await behind.reload(); await drawn(behind); await behind.waitForTimeout(500); }   // the app adds its own settings on the first openings
  await behind.reload(); await drawn(behind); const before = await saved(behind); ok(JSON.parse(before).length > 0 && before.includes('Blank check soup 3') && JSON.parse(before).find(x => x[0] === 'mealRotationPlansV1')[1].includes('Friday') && await behind.evaluate(() => !mealPersistence.recovery), `saved recipes and a plan are in place (${JSON.parse(before).length} saved items)`);
  if (old && !oldOnly) { live = 9002; const o = await open(); ok(o.good, `the update from the old worker opens (${o.seen})`); await o.p.waitForTimeout(1500); await o.p.close(); await behind.close(); await new Promise(r => setTimeout(r, 3000)); live = 9003; behind = (await open()).p; }
  else for (live of [9002, 9003]) { const o = await open(); ok(o.good && o.loads === 1 && o.seen === `${live},${live}`, `update ${live} opens whole the first time with an older worker in charge (${o.seen}, ${o.loads})`); await o.p.waitForTimeout(1500); await o.p.close(); }
  for (live of [9004, 9005]) { const o = await open(); ok(o.good && o.loads === 1 && o.seen === `${live},${live}`, `update ${live} too (${o.seen}, ${o.loads})`); await o.p.waitForTimeout(1500); await o.p.close(); }
  await c.setOffline(true); for (const page of ['index.html', TEST]) { const o = await open(page); ok(o.good && o.seen.startsWith('9005'), `offline: ${page} (${o.seen})`); await o.p.close(); } await c.setOffline(false);
  live = 9006; fail.add('extra.js'); { const o = await open(); ok(o.good && o.seen === '9005,9005', `a new script that is not there yet keeps the last update (${o.seen})`); const now = await saved(o.p); ok(now === before, 'saved recipes, plan and settings are exactly as before' + (now === before ? '' : ': ' + diff(before, now))); await o.p.close(); } fail.clear();
  ok(!errors.length, 'no page errors ' + errors.join(' | ')); await c.close(); live = 9001;
  // Without a worker nothing keeps the files together: the page has to help itself. rotation.js missing also brings up the recovery screen, with its Start Fresh.
  if (!oldOnly) await Promise.all(['ui.js', 'rotation.js'].map(async needed => {
    const c = await browser.newContext(size), p = await c.newPage(); let loads = 0, bad = 0; await c.route('**/service-worker.js*', r => r.fulfill({ status: 404, body: '' }));
    await seed(c); await p.goto(base); for (let i = 0; i < 2; i++) { await p.reload(); await drawn(p); await p.waitForTimeout(500); } const kept = await saved(p); p.on('load', () => loads++);
    await p.route('**/' + needed, r => bad > 0 ? (bad--, r.fulfill({ status: 404, body: '' })) : r.continue());
    bad = 1; await p.reload(); const again = await drawn(p); ok(again && loads === 2, `${needed}: a page whose code stopped opens again by itself (${again}, ${loads})`);
    bad = 1e9; loads = 0; await p.reload(); await p.waitForFunction(() => document.getElementById('mealDataRecovery') || document.getElementById('list').innerText.includes('open all the way'), null, { timeout: 15000 }); await p.waitForTimeout(6500); ok(loads === 2, `${needed}: once only (${loads})`);
    if (process.env.SHOT) await p.screenshot({ path: `${process.env.SHOT}-${needed}.png` }); bad = 0;
    if (needed === 'ui.js') await p.click('#list button'); else await p.reload();
    ok(await drawn(p) && await saved(p) === kept && await p.evaluate(() => !Object.keys(sessionStorage).some(k => k.startsWith('meal-rotation-blank'))), `${needed}: then it opens, saved data as before`); await c.close();
  }));
  await browser.close(); server.close(); console.log(failures ? `${failures} check(s) failed` : 'All checks passed'); process.exit(failures ? 1 : 0);
})().catch(e => { console.error(e); process.exit(1); });
