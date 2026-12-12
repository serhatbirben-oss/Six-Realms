(() => {
  const key = 'sixrealms-language';
  const match = location.pathname.match(/^\/(en|tr)(?:\/|$)/);
  if (match) {
    try { localStorage.setItem(key, match[1]); } catch {}
  }
  if (location.pathname === '/') {
    try {
      const saved = localStorage.getItem(key);
      if (saved === 'en' || saved === 'tr') location.replace(`/${saved}/`);
    } catch {}
  }
  document.addEventListener('click', (event) => {
    const link = event.target.closest('a[href]');
    if (!link) return;
    const target = new URL(link.href, location.href).pathname.match(/^\/(en|tr)(?:\/|$)/);
    if (target) {
      try { localStorage.setItem(key, target[1]); } catch {}
    }
  }, true);
})();
