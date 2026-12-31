/* Bump this version when changing the offline app shell. */
const SHELL_VERSION = 'v1178';
const CACHE_PREFIX = `meal-rotation-shell:${self.registration.scope}:`;
const CACHE_NAME = CACHE_PREFIX + SHELL_VERSION;
const SHELL_FILES = [
  './', './index.html', './meal-rotation-test.html', './pwa.js',
  './styles.css', './state.js', './import-export.js', './recipes.js',
  './rotation.js', './grocery.js', './onboarding.js', './serving.js', './printweek.js', './pagevideos.js', './pagevideo.js', './ui.js',
  './manifest.webmanifest', './manifest-test.webmanifest',
  './icons/icon-192.png', './icons/icon-512.png', './icons/apple-touch-icon.png',
  './icons/test-icon-192.png', './icons/test-icon-512.png', './icons/test-apple-touch-icon.png',
  './icons/icon-16.png', './icons/icon-32.png', './icons/favicon.ico',
  './icons/test-icon-16.png', './icons/test-icon-32.png', './icons/test-favicon.ico'
];
const SHELL_URLS = new Set(SHELL_FILES.map(path => new URL(path, self.registration.scope).href));

/* S336: a page opens with one version's files, all new or all saved, and its number is the one of those files. The host (GitHub Pages) can hand out an
   older copy of a file for about ten minutes after an update, and does so whatever is after the ? in its address. It stamps the files of one update within a few
   seconds of each other (Last-Modified), and updates are at least half a minute apart: a wider gap means the files do not belong together. Every push needs its own number. */
const PAGE_FILES = {
  'index.html': ['./index.html', './styles.css', './state.js', './import-export.js', './recipes.js', './rotation.js',
    './grocery.js', './onboarding.js', './serving.js', './printweek.js', './pagevideos.js', './pagevideo.js', './ui.js', './pwa.js'],
  'meal-rotation-test.html': ['./meal-rotation-test.html', './pwa.js']
};
const VERSION_URL = new URL('./service-worker.js', self.registration.scope).href;
const fileUrl = path => new URL(path, self.registration.scope).href;
const wait = (ms, signal) => new Promise((_, reject) => setTimeout(() => reject(new Error(signal)), ms));

async function fetchFile(url, version, cache) {
  const response = await fetch(url + '?v=' + version, { cache });
  if (!response.ok || response.type === 'opaque') throw new Error('App file unavailable');
  return response;
}

const madeAt = response => Date.parse(response.headers.get('Last-Modified') || '');
function checkOneUpdate(times) {
  const known = times.filter(Number.isFinite);
  if (known.length && Math.max(...known) - Math.min(...known) > 20000) throw new Error('Files of two updates');
}

// The number that is live now and when it was made; no version when there is no answer.
async function liveVersion() {
  try {
    const response = await Promise.race([fetch(VERSION_URL + '?now=' + Date.now(), { cache: 'no-store' }), wait(3000, 'Offline')]);
    return { version: (response.ok && (await response.text()).match(/SHELL_VERSION\s*=\s*'(v\d+)'/)?.[1]) || '', made: madeAt(response) };
  } catch (_) { return { version: '', made: NaN }; }
}

/* S413 (from Task Planner, its S270): a page can open with a newer update than this worker (a new worker waits until the app is closed). Without a saved copy of
   it, the next opening that could not get one update's files went back to this worker's own, older ones. So every update opened is saved under its own number, and
   a page never opens with an older one than it has saved whole, also when the host still hands out the last update. To take an update back, push it under a new, higher number.
   Unlike Task Planner, a page waits only for its own files: the test page is 3.5 MB, so the other page's files are fetched and saved after opening. */
const numberOf = name => Number(name.match(/v(\d+)$/)?.[1] || 0);
async function savedVersions() { // newest first
  return (await caches.keys()).filter(name => name.startsWith(CACHE_PREFIX) && numberOf(name)).map(name => 'v' + numberOf(name)).sort((a, b) => numberOf(b) - numberOf(a));
}
async function savedFiles(version, paths) { // null when a file is missing
  const cache = await caches.open(CACHE_PREFIX + version), files = await Promise.all(paths.map(async path => {
    const url = fileUrl(path), saved = await cache.match(url);
    return saved && [url, { body: await saved.blob(), type: saved.headers.get('Content-Type') || '' }];
  }));
  return files.every(Boolean) ? new Map(files) : null;
}
async function newestSaved(page) {
  try {
    for (const version of await savedVersions()) {
      const files = await savedFiles(version, PAGE_FILES[page]);
      if (files) return { version, files };
    }
  } catch (_) {}
  return { version: SHELL_VERSION, files: null };
}
async function saveOpened({ version, files, times }) {
  if (!times) return; // it opened from a saved copy
  const cache = await caches.open(CACHE_PREFIX + version);
  await Promise.all([...files].map(([address, file]) => cache.put(address, asResponse(file))));
  const all = [...new Set(Object.values(PAGE_FILES).flat())].map(fileUrl), have = new Set((await cache.keys()).map(request => request.url));
  const rest = await Promise.all(all.filter(address => !have.has(address)).map(async address => [address, await fetchFile(address, version, 'no-cache')]));
  checkOneUpdate([...times, ...rest.map(([, response]) => madeAt(response))]);
  await Promise.all(rest.map(([address, response]) => cache.put(address, response)));
  // Older copies go only now that this one is whole for both pages.
  for (const old of await savedVersions()) if (old !== SHELL_VERSION && numberOf(old) < numberOf(version)) await caches.delete(CACHE_PREFIX + old);
}

// What the page being opened gets: {version, files: Map(address -> file), times: when the host made them}; no times = a saved copy, no files = nothing saved whole.
let opened = null;
/* S363: a page file can be asked for while this worker does not know the page (the browser put it to sleep, or it took over from an older one). Those files
   come as one checked set too, never one by one: that gave new styles with old code under the newest number. */
const CODE_URLS = new Set([VERSION_URL, ...Object.values(PAGE_FILES).flat().map(fileUrl)]);
const pageFor = request => (opened ||= openPage(request.referrer.includes('meal-rotation-test.html') ? 'meal-rotation-test.html' : 'index.html'));
async function openPage(page) {
  const [{ version, made }, saved] = await Promise.all([liveVersion(), newestSaved(page)]);
  if (version && (!saved.files || numberOf(version) >= numberOf(saved.version))) {
    try {
      const files = await Promise.race([Promise.all(PAGE_FILES[page].map(async path => {
        const url = fileUrl(path), response = await fetchFile(url, version, 'no-cache');
        return [url, { body: await response.blob(), type: response.headers.get('Content-Type') || '', made: madeAt(response) }];
      })), wait(version === saved.version ? 4000 : 10000, 'Slow connection')]);
      const times = [made, ...files.map(([, file]) => file.made)];
      checkOneUpdate(times);
      return { version, files: new Map(files), times };
    } catch (_) {}
  }
  return saved;
}
const asResponse = file => new Response(file.body, { headers: { 'Content-Type': file.type } });

self.addEventListener('install', event => {
  event.waitUntil((async () => {
    const files = await Promise.all(SHELL_FILES.map(async path => [fileUrl(path), await fetchFile(fileUrl(path), SHELL_VERSION, 'reload')]));
    // Files that do not belong to this version are not saved; the browser tries again the next time the app opens.
    const live = await liveVersion();
    if (live.version !== SHELL_VERSION) throw new Error('Another version is live');
    checkOneUpdate([live.made, ...files.map(([, response]) => madeAt(response))]);
    const cache = await caches.open(CACHE_NAME);
    await Promise.all(files.map(([url, response]) => cache.put(url, response)));
  })());
  // Let an existing editing session finish before a new worker takes over.
});

self.addEventListener('activate', event => {
  event.waitUntil((async () => {
    const names = await caches.keys();
    await Promise.all(names.filter(name => name.startsWith(CACHE_PREFIX) && numberOf(name) < numberOf(CACHE_NAME))
      .map(name => caches.delete(name)));
    await self.clients.claim();
  })());
});

self.addEventListener('fetch', event => {
  if (event.request.method !== 'GET') return;
  const url = new URL(event.request.url);
  // Only cache this app's static shell, never imports, backups, or other sites.
  const canonical = new URL(url.pathname, url.origin).href;
  // The number at the top of the page is that of the files it was opened with.
  if (canonical === VERSION_URL && (opened || !url.search)) {
    event.respondWith(pageFor(event.request).then(page => new Response("const SHELL_VERSION = '" + page.version + "';", { headers: { 'Content-Type': 'text/javascript' } })));
    return;
  }
  if (!SHELL_URLS.has(canonical)) return;

  if (event.request.mode === 'navigate') {
    const page = canonical === fileUrl('./meal-rotation-test.html') ? 'meal-rotation-test.html' : 'index.html', opening = opened = openPage(page);
    // Keep the saved app current, also when a file changed under the same number.
    event.waitUntil(opening.then(saveOpened).catch(() => {}));
    event.respondWith(opening.then(async ({ files }) => {
      if (files) return asResponse(files.get(fileUrl('./' + page)));
      return (await (await caches.open(CACHE_NAME)).match(fileUrl('./' + page))) || fetch(event.request);
    }));
    return;
  }

  event.respondWith((async () => {
    const cache = await caches.open(CACHE_NAME), page = CODE_URLS.has(canonical) ? await pageFor(event.request) : opened && await opened, file = page?.files?.get(canonical);
    if (file) return asResponse(file);
    if (page && !page.files) { const saved = await cache.match(canonical); if (saved) return saved; }
    // Icons and manifests, or a file asked for after the browser put this worker to sleep.
    try { return await fetchFile(canonical, page?.version || SHELL_VERSION, 'no-cache'); }
    catch (_) { return (await cache.match(canonical)) || Response.error(); }
  })());
});
