#!/usr/bin/env python3
"""
Batch run all relevant seeds from seeds.txt through aso-gap,
incrementally update KEYWORDS_PROVEN.md after each seed,
and delete temporary CSVs ONLY after the file update succeeds.

Usage:
  python run_scrape_all.py [seeds_file.txt]

Default seeds file: seeds.txt in the same directory.
"""

import glob
import pandas as pd
import os
import subprocess
import sys

# Paths relative to this script
script_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(script_dir)
aso_gap_dir = os.path.normpath(os.path.join(project_root, '..', 'aso-gap'))
output_file = os.path.join(script_dir, 'KEYWORDS_PROVEN.md')
progress_file = os.path.join(script_dir, '.scrape_progress.txt')

# Windows / POSIX python binary inside aso-gap venv
if sys.platform == 'win32':
    python_exe = os.path.join(aso_gap_dir, 'venv', 'Scripts', 'python.exe')
else:
    python_exe = os.path.join(aso_gap_dir, 'venv', 'bin', 'python')

scrape_py = os.path.join(aso_gap_dir, 'scrape.py')


def load_seeds(seeds_file):
    if not os.path.exists(seeds_file):
        print(f"Error: Seeds file '{seeds_file}' not found.")
        sys.exit(1)
    with open(seeds_file, 'r', encoding='utf-8') as f:
        seeds = [line.strip() for line in f if line.strip() and not line.startswith('#')]
    return seeds


def load_existing_keywords():
    keywords = set()
    if os.path.exists(output_file):
        with open(output_file, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line.startswith('- '):
                    kw = line[2:].strip()
                    if kw:
                        keywords.add(kw)
    return keywords


def save_keywords(all_keywords):
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write('# Proven Keywords (from Play Store Suggestions)\n\n')
        f.write(f'Total unique keywords found: {len(all_keywords)}\n\n')
        f.write('## List:\n\n')
        for kw in sorted(all_keywords):
            f.write(f'- {kw}\n')


def load_completed_seeds():
    """Baca seed yang sudah selesai dari file progress (untuk resume)."""
    completed = set()
    if os.path.exists(progress_file):
        with open(progress_file, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line:
                    completed.add(line)
    return completed


def mark_seed_completed(seed):
    """Tandai seed sebagai selesai di file progress (di-append per seed)."""
    with open(progress_file, 'a', encoding='utf-8') as f:
        f.write(seed + '\n')


def run_seed(seed, all_keywords):
    print(f'=== SCRAPING SEED: {seed} ===')
    slug = seed.lower().replace(' ', '_').replace('&', 'and')
    cmd = [
        python_exe,
        scrape_py,
        seed,
        '--hl', 'id',
        '--gl', 'id',
        '--prefix', f'sakubers_{slug}'
    ]
    subprocess.run(cmd, cwd=aso_gap_dir, check=True)

    # 1. Baca CSV dan tambahkan keyword baru
    csv_files = glob.glob(os.path.join(aso_gap_dir, f'sakubers_{slug}_*.csv'))
    new_count = 0
    for file in csv_files:
        df = pd.read_csv(file)
        if 'keyword' in df.columns:
            for kw in df['keyword'].dropna():
                kw_str = str(kw).strip()
                if kw_str and kw_str not in all_keywords:
                    all_keywords.add(kw_str)
                    new_count += 1

    # 2. SEBELUM hapus CSV: simpan/update KEYWORDS_PROVEN.md dulu!
    save_keywords(all_keywords)
    print(f'  Updated {os.path.basename(output_file)} (+{new_count} new, total: {len(all_keywords)})')

    # 3. SETELAH update berhasil: hapus file CSV mentah
    for file in csv_files:
        os.remove(file)
        print(f'  Deleted temporary: {os.path.basename(file)}')


def main():
    default_seeds_path = os.path.join(script_dir, 'seeds.txt')
    seeds_file = sys.argv[1] if len(sys.argv) > 1 else default_seeds_path
    seeds = load_seeds(seeds_file)

    print(f'Loaded {len(seeds)} relevant seeds from {os.path.basename(seeds_file)}')
    print(f'Target: id-ID (hl=id, gl=id)')
    print(f'aso-gap location: {aso_gap_dir}')

    all_keywords = load_existing_keywords()
    print(f'Existing proven keywords loaded: {len(all_keywords)}')

    completed = load_completed_seeds()
    pending = [s for s in seeds if s not in completed]
    if completed:
        print(f'Resuming: skipping {len(seeds) - len(pending)} already completed seed(s)')

    for i, seed in enumerate(pending, 1):
        print(f'\n[{i}/{len(pending)}]', end=' ')
        try:
            run_seed(seed, all_keywords)
            mark_seed_completed(seed)
        except subprocess.CalledProcessError as e:
            print(f'  ERROR scraping seed "{seed}": {e}')
        except Exception as e:
            print(f'  UNEXPECTED ERROR: {e}')

    print(f'\n✅ Done! Final total: {len(all_keywords)} unique keywords in {output_file}')


if __name__ == '__main__':
    main()