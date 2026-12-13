#!/usr/bin/env python3
"""Copy source PDFs, render their covers, and maintain edition metadata."""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path

import pymupdf
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SOURCES = ROOT / 'sources'
PUBLIC = ROOT / 'public'
VERSION_FILE = PUBLIC / 'version.json'
LANGUAGES = {
    'en': {'file': 'rulebook_en.pdf'},
    'tr': {'file': 'rulebook_tr.pdf'},
}


def bump_patch(version: str) -> str:
    parts = [int(part) for part in version.split('.')]
    parts += [0] * (3 - len(parts))
    parts[2] += 1
    return '.'.join(map(str, parts))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--force-bump', action='store_true', help='Advance the patch version for an intentional manual release.')
    args = parser.parse_args()
    previous: dict = {}
    if VERSION_FILE.exists():
        try:
            previous = json.loads(VERSION_FILE.read_text(encoding='utf-8'))
        except (ValueError, OSError):
            pass

    downloads = PUBLIC / 'downloads'
    covers = PUBLIC / 'covers'
    downloads.mkdir(parents=True, exist_ok=True)
    covers.mkdir(parents=True, exist_ok=True)
    source_hashes: dict[str, str] = {}
    edition_text: list[str] = []

    for lang, config in LANGUAGES.items():
        source = SOURCES / config['file']
        if not source.is_file() or source.stat().st_size == 0:
            raise SystemExit(f'Missing or empty source PDF: {source}')
        source_hashes[lang] = hashlib.sha256(source.read_bytes()).hexdigest()
        shutil.copyfile(source, downloads / config['file'])
        with pymupdf.open(source) as pdf:
            if not pdf.page_count:
                raise SystemExit(f'{source.name}: PDF has no pages')
            edition_text.append('\n'.join(page.get_text() for page in pdf))
            pixmap = pdf[0].get_pixmap(matrix=pymupdf.Matrix(2, 2), alpha=False)
            image = Image.open(io.BytesIO(pixmap.tobytes('png'))).convert('RGB')
            image.save(covers / f'rulebook_{lang}.jpg', 'JPEG', quality=88, optimize=True, progressive=True)

    all_text = '\n'.join(edition_text)
    version_match = re.search(r'(?i)\b(?:version|sürüm)\s+(\d+(?:\.\d+){1,2})', all_text)
    pdf_version = version_match.group(1) if version_match else None
    changed = source_hashes != previous.get('source_hashes')
    old_version = str(previous.get('version', ''))
    if pdf_version:
        version = pdf_version
        if old_version:
            embedded_parts = tuple(int(part) for part in pdf_version.split('.'))
            old_parts = tuple(int(part) for part in old_version.split('.'))
            embedded_parts += (0,) * (3 - len(embedded_parts))
            old_parts += (0,) * (3 - len(old_parts))
            if changed and embedded_parts <= old_parts:
                version = bump_patch(old_version)
            elif embedded_parts <= old_parts:
                version = old_version
    elif old_version:
        version = bump_patch(old_version) if changed or args.force_bump else old_version
    else:
        version = '1.0.0'
    if args.force_bump and old_version and version == old_version:
        version = bump_patch(version)

    date_match = re.search(
        r'(?i)(?:first edition|ilk baskı)\s*[·•|—-]+\s*(?:version|sürüm)\s+\d+(?:\.\d+){1,2}\s*[·•|—-]+\s*([A-Za-zÇĞİÖŞÜçğıöşü]+\s+\d{4}|\d{1,2}[./-]\d{1,2}[./-]\d{4})',
        all_text,
    )
    pdf_date = date_match.group(1) if date_match else None
    old_published = previous.get('published')
    published = pdf_date if pdf_date and not ((changed or args.force_bump) and pdf_date == old_published) else datetime.now(timezone.utc).strftime('%Y-%m-%d')
    data = {
        'version': version,
        'published': published,
        'updated': datetime.now(timezone.utc).strftime('%Y-%m-%d'),
        'source_hashes': source_hashes,
    }
    VERSION_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(f'Prepared English and Turkish PDFs and covers · version {version} · {published}')


if __name__ == '__main__':
    main()
