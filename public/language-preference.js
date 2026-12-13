(() => {
  const key = 'sixrealms-site-language';
  const supported = new Set(['tr', 'en']);
  const applyLanguage = (language) => {
    const selected = supported.has(language) ? language : 'tr';
    document.documentElement.dataset.siteLanguage = selected;
    document.documentElement.lang = selected;
    const toggle = document.querySelector('[data-site-language-toggle]');
    if (toggle) {
      toggle.textContent = selected === 'tr' ? 'English' : 'Türkçe';
      toggle.setAttribute('aria-label', selected === 'tr' ? 'Switch site language to English' : 'Site dilini Türkçeye geçir');
      toggle.setAttribute('aria-pressed', selected === 'en' ? 'true' : 'false');
    }
    const title = document.querySelector('title[data-title-tr][data-title-en]');
    if (title) document.title = title.dataset[selected === 'tr' ? 'titleTr' : 'titleEn'];
    const description = document.querySelector('meta[data-description-tr][data-description-en]');
    if (description) description.content = description.dataset[selected === 'tr' ? 'descriptionTr' : 'descriptionEn'];
    document.querySelectorAll('[data-alt-tr][data-alt-en]').forEach((image) => {
      image.alt = image.dataset[selected === 'tr' ? 'altTr' : 'altEn'];
    });
    document.querySelectorAll('[data-aria-tr][data-aria-en]').forEach((element) => {
      element.setAttribute('aria-label', element.dataset[selected === 'tr' ? 'ariaTr' : 'ariaEn']);
    });
  };

  let saved = 'tr';
  try {
    const value = localStorage.getItem(key);
    if (supported.has(value)) saved = value;
  } catch {}
  applyLanguage(saved);
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', () => applyLanguage(document.documentElement.dataset.siteLanguage), { once: true });
  }

  document.addEventListener('click', (event) => {
    const toggle = event.target.closest('[data-site-language-toggle]');
    if (!toggle) return;
    const selected = document.documentElement.dataset.siteLanguage === 'tr' ? 'en' : 'tr';
    try { localStorage.setItem(key, selected); } catch {}
    applyLanguage(selected);
  });
})();
