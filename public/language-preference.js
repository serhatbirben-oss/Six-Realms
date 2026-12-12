(() => {
  const base = '/Six-Realms';
  const key = 'sixrealms-language';
  const localePattern = new RegExp(`^${base}/(en|tr)(?:/|$)`);
  const remember = (locale) => {
    try {
      localStorage.setItem(key, locale);
      document.documentElement.dataset.lastLanguage = locale;
      document.querySelectorAll('[data-language]').forEach((link) => {
        if (link.dataset.language === locale) link.setAttribute('aria-current', 'true');
        else link.removeAttribute('aria-current');
      });
    } catch {}
  };
  const current = location.pathname.match(localePattern);
  if (current) remember(current[1]);
  else {
    try {
      const saved = localStorage.getItem(key);
      if (saved === 'en' || saved === 'tr') remember(saved);
    } catch {}
  }
  document.addEventListener('click', (event) => {
    const link = event.target.closest('a[href]');
    if (!link) return;
    const target = new URL(link.href, location.href).pathname.match(localePattern);
    if (target) remember(target[1]);
  }, true);
})();
