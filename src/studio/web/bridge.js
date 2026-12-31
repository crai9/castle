// Loaded only inside archived study pages, on the evidence origin.
(() => {
  const app = document.currentScript.dataset.app;
  const emit = (type, url = location.href) => {
    if (parent !== self) parent.postMessage({castle: type, url}, app);
  };
  function follow(href) {
    const url = new URL(href, location.href);
    if (url.origin === location.origin && url.pathname.startsWith('/file/')) emit('follow', url.href);
  }
  if (parent === self) return;
  document.addEventListener('click', e => {
    if (e.target.closest('#link') && location.pathname.endsWith('/recon4/index.html')) {
      e.preventDefault();
      e.stopImmediatePropagation();
      const link = app+'/#atlas?'+location.hash.slice(1);
      if (!navigator.clipboard) return emit('copy-error');
      navigator.clipboard.writeText(link).then(() => emit('copied')).catch(() => emit('copy-error'));
      return;
    }
    const a = e.target.closest('a[href]');
    if (!a || a.getAttribute('href').startsWith('#')) return;
    e.preventDefault();
    follow(a.href);
  }, true);
  window.open = href => { if (href) follow(href); return null; };
  const replace = history.replaceState.bind(history);
  history.replaceState = (...args) => { replace(...args); emit('position'); };
  addEventListener('hashchange', () => emit('position'));
  addEventListener('DOMContentLoaded', () => {
    document.querySelectorAll('a[target]').forEach(a => a.removeAttribute('target'));
    emit('ready');
  });
  addEventListener('keydown', e => {
    if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') {
      e.preventDefault(); emit('find');
    }
  },true);
})();
