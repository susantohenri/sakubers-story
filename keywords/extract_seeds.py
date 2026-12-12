#!/usr/bin/env python3
"""
Extract seed keywords from KEYWORDS_ANALYSIS.md (relevant sections only).
Output: one seed per line for run_scrape_all.py consumption.
"""

import re
import sys

def extract_seeds(analysis_file):
    with open(analysis_file, 'r', encoding='utf-8') as f:
        content = f.read()

    seeds = set()

    # Find all **keyword** patterns in relevant sections (✅ RELEVAN)
    # Only process content before ❌ TIDAK RELEVAN
    relevant_section = content.split('## ❌ TIDAK RELEVAN')[0]

    # Match **word** or **phrase** patterns in tables
    matches = re.findall(r'\*\*([^*]+)\*\*', relevant_section)

    for match in matches:
        # Split by / , and clean
        parts = re.split(r'[\/,]', match)
        for part in parts:
            part = part.strip()
            part = re.sub(r'\([^)]*\)', '', part).strip()  # remove (Implicit...)
            if part and len(part) > 1:
                # Skip category headers like "Brand & Identitas Utama", "Prioritas Tinggi", etc.
                if not any(skip in part.lower() for skip in ['prioritas', 'brand', 'fitur', 'kustomisasi', 'komunitas', 'props', 'identitas', 'long tail', 'value prop', 'tren viral', 'search volume', 'differentiator', 'intent', 'kategori', 'format', 'aktivitas', 'bangunan', 'setting', 'niche', 'konversi', 'native', 'promo text', 'play console', 'apptweak', 'sensor tower']):
                    seeds.add(part)

    # Also extract from the first table rows more carefully
    # Look for table rows with | **...** |
    table_matches = re.findall(r'\|\s*\*\*([^*]+)\*\*\s*\|', relevant_section)
    for match in table_matches:
        parts = re.split(r'[\/,]', match)
        for part in parts:
            part = part.strip()
            part = re.sub(r'\([^)]*\)', '', part).strip()
            if part and len(part) > 1:
                seeds.add(part)

    # Filter out obvious non-seeds (headers, descriptions)
    filtered = []
    skip_words = ['prioritas', 'tinggi', 'sedang', 'rendah', 'brand', 'identitas', 'fitur', 'konten', 'in-app',
                  'kustomisasi', 'gameplay', 'komunitas', 'sosial', 'props', 'kreator', 'long tail',
                  'kategori', 'format', 'aktivitas', 'bangunan', 'dekorasi', 'setting', 'cerita',
                  'niche', 'konversi', 'value prop', 'tren viral', 'differentiator', 'search volume',
                  'intent', 'user familiar', 'high volume', 'long-tail', 'native', 'promo text',
                  'play console', 'apptweak', 'sensor tower', 'tags', 'title', 'short desc', 'long desc',
                  'rekomendasi', 'catatan', 'asli', 'tidak dipakai', 'scraper', 'manual', 'riset',
                  'aso', 'listing', 'berbahaya', 'pelanggaran', 'kebijakan', 'reject', 'ban',
                  'trademark', 'menyesatkan', 'editor video', 'pihak ketiga', 'bukan fitur']

    for seed in sorted(seeds):
        seed_lower = seed.lower()
        if not any(skip in seed_lower for skip in skip_words):
            filtered.append(seed)

    return filtered


if __name__ == '__main__':
    analysis_file = sys.argv[1] if len(sys.argv) > 1 else 'KEYWORDS_ANALYSIS.md'
    seeds = extract_seeds(analysis_file)

    for seed in seeds:
        print(seed)

    print(f'\n# Total seeds: {len(seeds)}', file=sys.stderr)