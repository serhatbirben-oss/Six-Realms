#!/usr/bin/env python3
"""Extract both rulebook PDFs into searchable, bilingual Starlight Markdown."""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import re
import shutil
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

import pymupdf
from PIL import Image
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
SOURCES = ROOT / 'sources'
DOCS = ROOT / 'src' / 'content' / 'docs'
VERSION_FILE = ROOT / 'public' / 'version.json'

LANGUAGES = {
    'en': {
        'file': 'rulebook_en.pdf',
        'chapters': [
            ('01-universe', 'The Foundation of the Universe', 4, 5),
            ('02-realms', 'The Six Realms', 6, 6),
            ('03-game', 'How the Game Works', 7, 7),
            ('04-characters', 'Races, Classes and Character Creation', 8, 10),
            ('05-play', 'Magic, Combat, Death and Rest', 11, 12),
            ('06-dm-guide', 'DM Guide', 13, 13),
        ],
        'intro': 'English Rulebook',
        'edition_label': 'ENGLISH EDITION',
        'intro_text': 'Open the original PDF in your browser without downloading, download a copy, or read the rulebook chapter by chapter below.',
        'read_pdf_label': 'Read PDF online',
        'download_pdf_label': 'Download PDF',
        'browse_label': 'Read by chapters',
        'sheet': 'Character Sheet',
        'community': 'Community',
        'table': [
            ('Healthy', 'The character is at full strength and ready for battle.'),
            ('Wounded', 'There are wounds, but the character is still effective.'),
            ('Badly Wounded', 'Movement and decisions are seriously hampered.'),
            ('Mortal', 'The character is on the brink of death.'),
        ],
        'sheet_fields': ['Name', 'Race', 'Class', 'Realm of origin', 'Strengths', 'Weakness', 'Background', 'Endurance', 'Equipment'],
        'community_text': 'Scan the code with your phone’s camera.',
        'community_title': 'Join the WhatsApp Community',
    },
    'tr': {
        'file': 'rulebook_tr.pdf',
        'chapters': [
            ('01-universe', 'Evrenin Temeli', 4, 5),
            ('02-realms', 'Altı Diyar', 6, 6),
            ('03-game', 'Oyunun İşleyişi', 7, 7),
            ('04-characters', 'Irklar, Sınıflar ve Karakter Yaratımı', 8, 10),
            ('05-play', 'Büyü, Dövüş, Ölüm ve Dinlenme', 11, 12),
            ('06-dm-guide', 'DM Rehberi', 13, 13),
        ],
        'intro': 'Türkçe Kural Kitabı',
        'edition_label': 'TÜRKÇE BASKI',
        'intro_text': 'PDF’yi indirmeden tarayıcıda açın, cihazınıza indirin veya aşağıda bölüm bölüm okuyun.',
        'read_pdf_label': 'PDF’yi çevrimiçi oku',
        'download_pdf_label': 'PDF’yi indir',
        'browse_label': 'Bölüm bölüm oku',
        'sheet': 'Karakter Kâğıdı',
        'community': 'Topluluk',
        'table': [
            ('Sağlam', 'Karakter tamamen güçlü ve savaşa hazır.'),
            ('Yaralı', 'Yaralar var, ama karakter hâlâ etkili.'),
            ('Ağır Yaralı', 'Hareketler ve kararlar ciddi biçimde zorlaşmış.'),
            ('Ölümcül', 'Karakter ölümün eşiğinde.'),
        ],
        'sheet_fields': ['Ad', 'Irk', 'Sınıf', 'Köken Diyarı', 'Güçlü Yönler', 'Zayıf Yön', 'Geçmiş', 'Dayanıklılık', 'Ekipman'],
        'community_text': 'Kodu telefonunun kamerasıyla okut.',
        'community_title': 'WhatsApp Topluluğuna Katıl',
    },
}


def normalize(value: str) -> str:
    value = unicodedata.normalize('NFC', value)
    value = value.replace('\u00ad', '').replace('\ufeff', '')
    value = value.replace('\u200b', '').replace('\xa0', ' ')
    return re.sub(r'[ \t]+', ' ', value).strip()


def read_pages(path: Path) -> list[list[str]]:
    reader = PdfReader(str(path))
    pages = []
    for page in reader.pages:
        # The default visitor follows the PDF's content order; layout mode can
        # merge adjacent columns and scramble reading order in these two PDFs.
        raw = page.extract_text() or page.extract_text(extraction_mode='layout') or ''
        lines = [normalize(line) for line in raw.splitlines()]
        lines = [line for line in lines if line]
        pages.append([line for line in lines if not re.fullmatch(r'\d{1,3}', line)])
    return pages


def create_cover_images() -> None:
    covers = ROOT / 'public' / 'covers'
    covers.mkdir(parents=True, exist_ok=True)
    for lang, config in LANGUAGES.items():
        with pymupdf.open(SOURCES / config['file']) as pdf:
            pixmap = pdf[0].get_pixmap(matrix=pymupdf.Matrix(2, 2), alpha=False)
            image = Image.open(io.BytesIO(pixmap.tobytes('png'))).convert('RGB')
            image.save(covers / f'rulebook_{lang}.jpg', 'JPEG', quality=88, optimize=True, progressive=True)


def is_heading(line: str) -> bool:
    letters = ''.join(c for c in line if c.isalpha())
    # Dotted author initials in the credits are not headings.
    return bool(letters) and '.' not in line and len(line) < 100 and letters == letters.upper()


def normalized_heading(value: str) -> str:
    decomposed = unicodedata.normalize('NFD', value.casefold().replace('ı', 'i'))
    return ''.join(char for char in decomposed if unicodedata.category(char) != 'Mn').strip()


def join_wrapped(lines: list[str]) -> str:
    text = ''
    for line in lines:
        if text and text.endswith('-') and line[:1].islower():
            text = text[:-1] + line
        else:
            text = f'{text} {line}'.strip()
    return text


def merge_wrapped_headings(lines: list[str], lang: str) -> list[str]:
    """Join uppercase heading fragments split over PDF line wraps (e.g. DM N/OTU)."""
    chapter_titles = {normalized_heading(title) for _, title, _, _ in LANGUAGES[lang]['chapters']}
    result: list[str] = []
    i = 0
    while i < len(lines):
        current = lines[i]
        if is_heading(current) and normalized_heading(current) not in chapter_titles and not re.fullmatch(r'(?:CHAPTER|BÖLÜM)\s+\d+', current, re.I):
            parts = [current]
            j = i + 1
            while j < len(lines) and is_heading(lines[j]) and len(' '.join(parts + [lines[j]])) < 100:
                # A known chapter title marks a boundary, not a wrapped fragment.
                if normalized_heading(lines[j]) in chapter_titles or re.fullmatch(r'(?:CHAPTER|BÖLÜM)\s+\d+', lines[j], re.I):
                    break
                # A short final token is often a word fragment split by PDF
                # layout (K + URAL, DM N + OTU); stitch that boundary cleanly.
                if parts[-1].endswith(('’', "'")) or len(parts[-1].split()[-1]) <= 2:
                    parts[-1] += lines[j]
                elif len(parts[-1]) <= 2:
                    parts[-1] += lines[j]
                else:
                    parts.append(lines[j])
                j += 1
            if j > i + 1:
                result.append(' '.join(parts))
                i = j
                continue
        result.append(current)
        i += 1
    return result


def heading_case(line: str, lang: str) -> str:
    # Turkish dotted/dotless I requires locale-aware casing; preserve the source
    # typography there instead of risking damaged glyphs from generic title case.
    if lang == 'tr':
        return line
    result = []
    for word in line.split():
        lower = word.lower()
        result.append(lower[:1].upper() + lower[1:])
    return ' '.join(result).replace('Dm ', 'DM ').replace('Dm’s', 'DM’s').replace("Dm's", "DM’s").replace('Dms', 'DMs')


def format_page(lines: list[str], lang: str, page_number: int) -> str:
    # The source PDF has a two-column text table on this page. Rebuild it as a
    # semantic Markdown table instead of preserving extraction-order fragments.
    if page_number == 10:
        labels = ('Status', 'Meaning') if lang == 'en' else ('Durum', 'Anlamı')
        header = (labels[0].upper(), labels[1].upper())
        start = next((i for i in range(len(lines) - 1) if (lines[i].upper(), lines[i + 1].upper()) == header), None)
        if start is not None:
            stop_text = 'The DM decides' if lang == 'en' else 'Karakterin hangi basamakta'
            stop = next((i for i in range(start + 2, len(lines)) if lines[i].startswith(stop_text)), len(lines))
            table = [f'| {labels[0]} | {labels[1]} |', '| --- | --- |']
            table.extend(f'| {state} | {meaning} |' for state, meaning in LANGUAGES[lang]['table'])
            lines = lines[:start] + ['\n'.join(table)] + lines[stop:]

    lines = merge_wrapped_headings(lines, lang)
    blocks: list[str] = []
    paragraph: list[str] = []
    list_item: list[str] = []
    ordered = False

    def flush() -> None:
        if paragraph:
            blocks.append(join_wrapped(paragraph))
            paragraph.clear()

    def flush_list() -> None:
        nonlocal list_item
        if list_item:
            blocks.append(('- ' if not ordered else '') + join_wrapped(list_item))
            list_item = []

    for line in lines:
        if line.startswith('| '):
            flush()
            flush_list()
            blocks.append(line)
        elif is_heading(line):
            flush()
            flush_list()
            blocks.append(f'## {heading_case(line, lang)}')
        elif line.startswith('•'):
            flush()
            flush_list()
            ordered = False
            list_item = [line[1:].strip()]
        elif re.match(r'^\d+\.\s', line):
            flush()
            flush_list()
            ordered = True
            list_item = [line]
        elif list_item:
            previous_line = list_item[-1]
            if previous_line.rstrip().endswith((':', ',', '—', '-')) or line[:1].islower() or line.startswith(('“', '‘', '"', "'")):
                list_item.append(line)
            else:
                flush_list()
                paragraph.append(line)
        else:
            paragraph.append(line)
    flush()
    flush_list()
    return '\n\n'.join(blocks).strip()


def bump_patch(version: str) -> str:
    parts = [int(part) for part in version.split('.')]
    parts += [0] * (3 - len(parts))
    parts[2] += 1
    return '.'.join(map(str, parts))


def get_release(pages: dict[str, list[list[str]]], force_bump: bool = False) -> tuple[str, str, dict[str, str]]:
    all_text = '\n'.join(line for lang_pages in pages.values() for page in lang_pages for line in page)
    explicit = re.search(r'(?i)\bversion\s+(\d+(?:\.\d+){1,2})', all_text)
    if not explicit:
        explicit = re.search(r'(?i)sürüm\s+(\d+(?:\.\d+){1,2})', all_text)
    previous = {}
    if VERSION_FILE.exists():
        try:
            previous = json.loads(VERSION_FILE.read_text(encoding='utf-8'))
        except (ValueError, OSError):
            pass
    source_hashes = {
        lang: hashlib.sha256((SOURCES / config['file']).read_bytes()).hexdigest()
        for lang, config in LANGUAGES.items()
    }
    changed = source_hashes != previous.get('source_hashes')
    prior_version = str(previous.get('version', ''))
    if explicit:
        version = explicit.group(1)
        # Honor an explicitly advanced version, but if a new PDF still carries
        # the old version string, advance the patch automatically.
        if prior_version and changed and version == prior_version:
            version = bump_patch(version)
    elif prior_version:
        version = bump_patch(prior_version) if changed or force_bump else prior_version
    else:
        version = '1.0.0'
    if force_bump and prior_version and version == prior_version:
        version = bump_patch(version)
    date_match = re.search(r'(?i)(?:first edition|ilk baskı)\s*[·•|—-]+\s*(?:version|sürüm)\s+\d+(?:\.\d+){1,2}\s*[·•|—-]+\s*([A-Za-zÇĞİÖŞÜçğıöşü]+\s+\d{4}|\d{1,2}[./-]\d{1,2}[./-]\d{4})', all_text)
    pdf_date = date_match.group(1) if date_match else None
    # If the PDFs still contain the old edition date, use today's UTC date for
    # this new generated release rather than publishing a stale timestamp.
    previous_published = previous.get('published')
    if pdf_date and not ((changed or force_bump) and pdf_date == previous_published):
        published = pdf_date
    else:
        published = datetime.now(timezone.utc).strftime('%Y-%m-%d')
    return version, published, source_hashes


def frontmatter(title: str, description: str) -> str:
    return f'---\ntitle: {json.dumps(title, ensure_ascii=False)}\ndescription: {json.dumps(description, ensure_ascii=False)}\n---\n\n'


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--force-bump', action='store_true', help='Advance the patch version for an intentional manual release.')
    args = parser.parse_args()
    SOURCES.mkdir(parents=True, exist_ok=True)
    pages = {}
    for lang, config in LANGUAGES.items():
        source = SOURCES / config['file']
        if not source.exists():
            raise SystemExit(f'Missing source PDF: {source}')
        pages[lang] = read_pages(source)
        if len(pages[lang]) < 13:
            raise SystemExit(f'{source.name}: expected at least 13 pages, found {len(pages[lang])}')

    version, published, source_hashes = get_release(pages, force_bump=args.force_bump)
    downloads = ROOT / 'public' / 'downloads'
    downloads.mkdir(parents=True, exist_ok=True)
    for lang, config in LANGUAGES.items():
        shutil.copyfile(SOURCES / config['file'], downloads / f'rulebook_{lang}.pdf')
    create_cover_images()

    for lang, config in LANGUAGES.items():
        locale_dir = DOCS / lang
        locale_dir.mkdir(parents=True, exist_ok=True)
        pdf_url = f'/Six-Realms/downloads/rulebook_{lang}.pdf'
        cover_url = f'/Six-Realms/covers/rulebook_{lang}.jpg'
        first_chapter = f'/Six-Realms/{lang}/{config["chapters"][0][0]}/'
        edition = 'Six Realms Rulebook' if lang == 'en' else 'Six Realms Kural Kitabı'
        edition_card = f'''<div class="rulebook-home">
  <a class="rulebook-home-cover" href="{pdf_url}" target="_blank" rel="noreferrer" aria-label="{config['read_pdf_label']}">
    <img src="{cover_url}" alt="{edition} kapağı" />
  </a>
  <div class="rulebook-home-copy">
    <p class="rulebook-edition">{config['edition_label']}</p>
    <h2>{edition}</h2>
    <p>{config['intro_text']}</p>
    <div class="rulebook-actions">
      <a class="rulebook-button rulebook-button-primary" href="{pdf_url}" target="_blank" rel="noreferrer">{config['read_pdf_label']}</a>
      <a class="rulebook-button" href="{pdf_url}" download>{config['download_pdf_label']}</a>
    </div>
    <p class="rulebook-chapters"><a href="{first_chapter}">{config['browse_label']} →</a></p>
  </div>
</div>

---

'''
        intro = format_page(pages[lang][1], lang, 2)
        intro += '\n\n' + ('**Edition:** ' if lang == 'en' else '**Baskı:** ') + f'{version} · {published}'
        (locale_dir / 'index.md').write_text(frontmatter(config['intro'], config['intro']) + edition_card + intro + '\n', encoding='utf-8')

        for slug, title, first, last in config['chapters']:
            body = []
            for number in range(first, last + 1):
                lines = pages[lang][number - 1]
                if number == first:
                    chapter_no = str(int(slug[:2]))
                    lines = [line for line in lines if line not in {'CHAPTER ' + chapter_no, 'BÖLÜM ' + chapter_no} and normalized_heading(line) != normalized_heading(title)]
                body.append(format_page(lines, lang, number))
            content = '\n\n'.join(part for part in body if part)
            (locale_dir / f'{slug}.md').write_text(frontmatter(title, title) + content + '\n', encoding='utf-8')

        sheet = '| ' + ('Field' if lang == 'en' else 'Alan') + ' | ' + ('Details' if lang == 'en' else 'Açıklama') + ' |\n| --- | --- |\n'
        sheet += ''.join(f'| {field} |  |\n' for field in config['sheet_fields'])
        (locale_dir / '07-character-sheet.md').write_text(frontmatter(config['sheet'], config['sheet']) + sheet, encoding='utf-8')
        community = f"## {config['community_title']}\n\n{config['community_text']}\n"
        (locale_dir / '08-community.md').write_text(frontmatter(config['community'], config['community']) + community, encoding='utf-8')

    VERSION_FILE.parent.mkdir(parents=True, exist_ok=True)
    data = {
        'version': version,
        'published': published,
        'updated': datetime.now(timezone.utc).strftime('%Y-%m-%d'),
        'source_hashes': source_hashes,
    }
    VERSION_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(f"Generated EN/TR docs from both PDFs · version {version} · {published}")


if __name__ == '__main__':
    main()
