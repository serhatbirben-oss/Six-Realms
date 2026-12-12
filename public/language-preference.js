(() => {
  const base = '/Six-Realms';
  const key = 'sixrealms-language';
  const localePattern = new RegExp(`^${base}/(en|tr)(?:/|$)`);
  const match = location.pathname.match(localePattern);
  if (match) {
    try { localStorage.setItem(key, match[1]); } catch {}
  }
  if (location.pathname === `${base}/` || location.pathname === base) {
    try {
      const saved = localStorage.getItem(key);
      if (saved === 'en' || saved === 'tr') location.replace(`${base}/${saved}/`);
    } catch {}
  }
  document.addEventListener('click', (event) => {
    const link = event.target.closest('a[href]');
    if (!link) return;
    const target = new URL(link.href, location.href).pathname.match(localePattern);
    if (target) {
      try { localStorage.setItem(key, target[1]); } catch {}
    }
  }, true);
})();
