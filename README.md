# Six Realms Rulebook

A minimal bilingual PDF library built with Astro. Visitors choose English or Türkçe, then see that edition’s cover and two clear actions: open the original PDF in-browser or download it. The site intentionally contains no online book text, search, sidebar, or documentation interface.

Live site: <https://serhatbirben-oss.github.io/Six-Realms/>

## Structure

```text
.
├── .github/workflows/deploy.yml   # prepare PDF assets, build, deploy to Pages
├── sources/rulebook_{en,tr}.pdf   # source PDFs; keep these filenames
├── scripts/extract_rulebook.py    # PDF copies, cover images, release metadata
├── src/components/EditionPage.astro
├── src/pages/index.astro          # language chooser
├── src/pages/en/index.astro       # English PDF page
├── src/pages/tr/index.astro       # Turkish PDF page
├── public/covers/                 # generated cover images
├── public/downloads/              # generated PDF copies
├── public/images/community-qr.png # WhatsApp community QR code
└── public/version.json            # generated source hashes and release info
```

## Local development

Requires Node.js 24 and Python 3.

```sh
npm ci
python -m venv .venv
. .venv/bin/activate       # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
python scripts/extract_rulebook.py
npm run dev
```

## Updating the books

Replace either source PDF in `sources/` while keeping its filename (`rulebook_en.pdf` or `rulebook_tr.pdf`), then commit and push. GitHub Actions regenerates the PDF copies and cover images for deployment and saves release metadata. Generated book text is never published; the web build contains only the language chooser and two PDF landing pages. For an intentional release version bump, run the workflow manually with `force_release`, or run `python scripts/extract_rulebook.py --force-bump` locally.

GitHub Pages must use **Settings → Pages → Build and deployment → GitHub Actions**. The free site address is the link above.
