/* Installation and offline support; recipe data stays in the app's existing storage. */
(() => {
  if (!('serviceWorker' in navigator) || !window.isSecureContext) return;
  if (!['http:', 'https:'].includes(location.protocol)) return;

  // S363: now and then the browser opens the app without its service worker, and then nothing keeps files of two versions apart. Open it again, once.
  const flag = 'meal-rotation-reopened';
  navigator.serviceWorker.getRegistration().then(registration => {
    if (navigator.serviceWorker.controller) sessionStorage.removeItem(flag);
    else if (registration?.active && navigator.onLine && !sessionStorage.getItem(flag)) { sessionStorage.setItem(flag, '1'); location.reload(); }
  }).catch(() => {});

  const register = () => {
    navigator.serviceWorker.register('./service-worker.js', { updateViaCache: 'none' })
      .catch(error => console.warn('Smorgas Board offline setup could not finish:', error));
  };
  if (document.readyState === 'complete') register();
  else window.addEventListener('load', register, { once: true });
})();
