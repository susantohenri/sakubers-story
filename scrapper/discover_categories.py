"""Tahap 2: Penemuan kategori otomatis.

Membaca candidates.json, membagi judul video menjadi batch (ukuran dikonfigurasi),
mengirim setiap batch ke Kilo AI Gateway untuk menemukan tema/konten yang muncul,
menggabungkan hasil, lalu meminta AI menggabungkan kategori duplikat/similar.
Hasil disimpan ke categories.json: [{id, title, description}].
"""

from __future__ import annotations

import json
import os
import re
import sys
import time
import logging
from typing import Any, Dict, List, Optional

from api_client import load_config, call_llm

ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
CANDIDATES_PATH = os.path.join(ROOT_DIR, "candidates.json")
CATEGORIES_PATH = os.path.join(ROOT_DIR, "categories.json")

logger = logging.getLogger("discover")
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    stream=sys.stdout,
)


def _kebab_case(text: str) -> str:
    text = text.strip().lower()
    text = re.sub(r"[^a-z0-9\s-]", "", text)
    text = re.sub(r"[\s-]+", "-", text)
    return text.strip("-") or "kategori"


def _validate_category(cat: Any) -> Optional[Dict[str, str]]:
    if not isinstance(cat, dict):
        return None
    cid = cat.get("id") or cat.get("title") or ""
    title = cat.get("title") or cat.get("id") or ""
    desc = cat.get("description") or cat.get("desc") or ""
    if not cid or not title:
        return None
    if not cat.get("id"):
        cid = _kebab_case(title)
    return {"id": str(cid), "title": str(title), "description": str(desc)}


def load_candidates() -> List[Dict[str, Any]]:
    if not os.path.exists(CANDIDATES_PATH):
        logger.error("candidates.json tidak ditemukan. Jalankan 'collect' terlebih dahulu.")
        return []
    try:
        with open(CANDIDATES_PATH, "r", encoding="utf-8") as fh:
            data = json.load(fh)
    except (json.JSONDecodeError, OSError) as exc:
        logger.error("Gagal membaca candidates.json: %s", exc)
        return []
    videos = data.get("videos", []) if isinstance(data, dict) else []
    if not isinstance(videos, list):
        return []
    return [v for v in videos if isinstance(v, dict)]


def save_categories(categories: List[Dict[str, str]]) -> None:
    tmp = CATEGORIES_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(categories, fh, ensure_ascii=False, indent=2)
    os.replace(tmp, CATEGORIES_PATH)


def _batch_prompt(titles: List[str], start_no: int) -> str:
    numbered = "\n".join(f"{start_no + i}. {t}" for i, t in enumerate(titles))
    return (
        "Berikut adalah daftar judul video YouTube Shorts (dikenali hanya dari judul, "
        "tidak ditonton isinya). Temukan tema atau kategori konten yang muncul.\n\n"
        "Kembalikan HANYA JSON array, tanpa teks lain. Setiap item:\n"
        "  {\"id\": \"kebab-case-lowercase\", \"title\": \"Judul Kategori\", \"description\": \"deskripsi singkat\"}\n\n"
        "Judul video:\n" + numbered
    )


def _merge_prompt(categories: List[Dict[str, str]], max_categories: int) -> str:
    cat_list = "\n".join(
        f"- {c.get('id')}: {c.get('title')} ({c.get('description')})"
        for c in categories
    )
    return (
        "Berikut adalah daftar kategori konten yang ditemukan dari beberapa batch judul video. "
        "Gabungkan kategori yang duplikat atau terlalu mirip menjadi satu kategori yang representatif. "
        "Buat ID yang unik, lowercase, kebab-case. Berikan judul dan deskripsi singkat.\n\n"
        f"Batasi jumlah kategori final maksimal {max_categories} item (prioritaskan yang paling relevan/berjumlah).\n\n"
        "Kembalikan HANYA JSON array, tanpa teks lain. Setiap item:\n"
        "  {\"id\": \"kebab-case-lowercase\", \"title\": \"Judul Kategori\", \"description\": \"deskripsi singkat\"}\n\n"
        "Kategori saat ini:\n" + cat_list
    )


def run_discover() -> int:
    cfg = load_config()
    batch_size = int(cfg.get("api", {}).get("batch_size", 50) or 50)
    max_categories = int(cfg.get("max_categories", 50) or 50)

    videos = load_candidates()
    if not videos:
        logger.error("Tidak ada video kandidat untuk ditemukan kategorinya.")
        return 1

    titles = [str(v.get("title", "") or "") for v in videos if v.get("title")]
    if not titles:
        logger.error("Tidak ada judul video yang tersedia.")
        return 1

    logger.info("Total judul video: %d, batch_size: %d", len(titles), batch_size)

    # --- Kirim setiap batch ke Kilo AI Gateway ---
    all_categories: List[Dict[str, str]] = []
    total_batches = (len(titles) + batch_size - 1) // batch_size
    started = time.time()
    logger.info("Mulai %d batch; progress akan dicetak tiap batch", total_batches)
    for b in range(total_batches):
        batch = titles[b * batch_size:(b + 1) * batch_size]
        prompt = _batch_prompt(batch, b * batch_size + 1)
        result = call_llm(cfg, prompt, expect_json=True)
        if not result:
            logger.warning("Batch %d/%d: tidak ada respons valid, dilewati | elapsed %ds",
                           b + 1, total_batches, int(time.time() - started))
            continue
        if not isinstance(result, list):
            logger.warning("Batch %d/%d: respons bukan array, dilewati | elapsed %ds",
                           b + 1, total_batches, int(time.time() - started))
            continue
        before = len(all_categories)
        for cat in result:
            validated = _validate_category(cat)
            if validated:
                all_categories.append(validated)
        logger.info("Batch %d/%d selesai: %d judul | +%d kategori | total %d | elapsed %ds",
                    b + 1, total_batches, len(batch), len(all_categories) - before,
                    len(all_categories), int(time.time() - started))

    logger.info("Kategori ditemukan dari semua batch: %d | elapsed %ds",
                len(all_categories), int(time.time() - started))

    if not all_categories:
        logger.error("Tidak ada kategori yang ditemukan oleh AI.")
        return 1

    # --- Gabungkan duplikat / similiar ---
    logger.info("Menggabung %d kategori menjadi maksimal %d...", len(all_categories), max_categories)
    merged_prompt = _merge_prompt(all_categories, max_categories)
    final_result = call_llm(cfg, merged_prompt, expect_json=True)
    final_categories: List[Dict[str, str]] = []
    if isinstance(final_result, list):
        for cat in final_result:
            validated = _validate_category(cat)
            if validated:
                final_categories.append(validated)
    else:
        logger.warning("Respons merge bukan array, gunakan hasil batch langsung (dedupe sederhana).")
        seen: set = set()
        for cat in all_categories:
            if cat["id"] not in seen:
                seen.add(cat["id"])
                final_categories.append(cat)

    logger.info("Merge selesai: %d kategori | elapsed %ds",
                len(final_categories), int(time.time() - started))

    # Pastikan ID unik dan batasi jumlah.
    seen: set = set()
    uniq: List[Dict[str, str]] = []
    for cat in final_categories:
        cid = cat["id"]
        if cid in seen:
            cid = _kebab_case(cat["title"])
            cat["id"] = cid
        if cid in seen:
            continue
        seen.add(cid)
        uniq.append(cat)

    if len(uniq) > max_categories:
        uniq = uniq[:max_categories]

    save_categories(uniq)

    print("\n" + "=" * 60)
    print("RINGKASAN PENEMUAN KATEGORI (discover)")
    print("=" * 60)
    print(f"Total judul video        : {len(titles)}")
    print(f"Total batch              : {total_batches}")
    print(f"Kategori dari batch      : {len(all_categories)}")
    print(f"Kategori final (disimpan): {len(uniq)}")
    print(f"Output                   : {CATEGORIES_PATH}")
    print("=" * 60 + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(run_discover())
