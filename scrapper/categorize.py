"""Tahap 3: Klasifikasi video.

Membaca candidates.json + categories.json, mengirim judul video ke FreeLLM API
dalam batch, meminta AI menentukan kategori relevan untuk setiap video.
Satu video boleh masuk ke beberapa kategori. Tidak memaksa kategori, tidak
membuat kategori baru, menggunakan ID video sebagai identitas, dan memvalidasi
setiap category ID yang dikembalikan harus ada di categories.json.
Hasil disimpan ke classified.json: {videoId: [catId, ...]}.
Mendukung resume: video yang sudah diklasifikasi tidak diulang.
"""

from __future__ import annotations

import json
import os
import sys
import logging
from typing import Any, Dict, List, Set, Tuple

from api_client import load_config, call_freellm

ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
CANDIDATES_PATH = os.path.join(ROOT_DIR, "candidates.json")
CATEGORIES_PATH = os.path.join(ROOT_DIR, "categories.json")
CLASSIFIED_PATH = os.path.join(ROOT_DIR, "classified.json")

logger = logging.getLogger("categorize")
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    stream=sys.stdout,
)


def load_classified() -> Dict[str, List[str]]:
    if not os.path.exists(CLASSIFIED_PATH):
        return {}
    try:
        with open(CLASSIFIED_PATH, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        if isinstance(data, dict):
            return {k: list(v) for k, v in data.items() if isinstance(v, list)}
    except (json.JSONDecodeError, OSError) as exc:
        logger.warning("Gagal membaca classified.json (%s), mulai baru", exc)
    return {}


def save_classified(data: Dict[str, List[str]]) -> None:
    tmp = CLASSIFIED_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2, sort_keys=True)
    os.replace(tmp, CLASSIFIED_PATH)


def _categorize_prompt(
    categories: List[Dict[str, str]],
    batch: List[Dict[str, str]],
) -> str:
    cat_list = "\n".join(
        f"- {c.get('id')}: {c.get('title')}"
        for c in categories
    )
    videos_list = "\n".join(
        f"{i+1}. id={v.get('id')} | judul={v.get('title')}"
        for i, v in enumerate(batch)
    )
    return (
        "Kamu adalah classifier konten YouTube Shorts. Tugasmu menentukan kategori yang relevan "
        "untuk setiap video berdasarkan JUDUL saja (jangan mengarang isi video).\n\n"
        "Kategori yang tersedia (gunakan HANYA id ini):\n" + cat_list +
        "\n\nVideo yang diklasifikasi:\n" + videos_list +
        "\n\nAturan:\n"
        "1. Kembalikan HANYA JSON object: {\"videoId\": [\"catId\", ...], ...}\n"
        "2. Satu video boleh masuk ke beberapa kategori, atau kosong [] jika tidak cocok.\n"
        "3. Jangan memaksa kategori jika judul tidak memiliki informasi cukup.\n"
        "4. JANGAN buat kategori baru; gunakan hanya id yang tersedia di atas.\n"
        "5. Setiap catId yang dikembalikan HARUS ada dalam daftar kategori di atas.\n"
        "6. Jangan sertakan teks di luar JSON.\n"
    )


def _validate_batch_result(
    result: Any,
    valid_cat_ids: Set[str],
    batch_ids: List[str],
) -> Dict[str, List[str]]:
    out: Dict[str, List[str]] = {}
    if not isinstance(result, dict):
        return out
    for vid, cats in result.items():
        if vid not in batch_ids:
            continue
        if not isinstance(cats, list):
            continue
        cleaned = []
        for c in cats:
            if isinstance(c, str) and c in valid_cat_ids:
                cleaned.append(c)
        # dedupe, keep order
        seen: Set[str] = set()
        final = []
        for c in cleaned:
            if c not in seen:
                seen.add(c)
                final.append(c)
        out[vid] = final
    return out


def run_categorize() -> int:
    cfg = load_config()
    batch_size = int(cfg.get("api", {}).get("batch_size", 20) or 20)

    # Load categories
    if not os.path.exists(CATEGORIES_PATH):
        logger.error("categories.json tidak ditemukan. Jalankan 'discover' terlebih dahulu.")
        return 1
    try:
        with open(CATEGORIES_PATH, "r", encoding="utf-8") as fh:
            categories = json.load(fh)
    except (json.JSONDecodeError, OSError) as exc:
        logger.error("Gagal membaca categories.json: %s", exc)
        return 1
    if not isinstance(categories, list) or not categories:
        logger.error("categories.json kosong atau invalid.")
        return 1

    valid_cat_ids = {c.get("id") for c in categories if isinstance(c, dict) and c.get("id")}

    # Load candidates
    if not os.path.exists(CANDIDATES_PATH):
        logger.error("candidates.json tidak ditemukan. Jalankan 'collect' terlebih dahulu.")
        return 1
    try:
        with open(CANDIDATES_PATH, "r", encoding="utf-8") as fh:
            cand_data = json.load(fh)
    except (json.JSONDecodeError, OSError) as exc:
        logger.error("Gagal membaca candidates.json: %s", exc)
        return 1
    videos = cand_data.get("videos", []) if isinstance(cand_data, dict) else []
    videos = [v for v in videos if isinstance(v, dict) and v.get("id") and v.get("title")]
    if not videos:
        logger.error("Tidak ada video kandidat untuk diklasifikasi.")
        return 1

    # Resume: load existing classified
    classified = load_classified()
    already = {vid for vid in classified}
    to_classify = [v for v in videos if v["id"] not in already]

    logger.info("Total video: %d, sudah diklasifikasi: %d, tersisa: %d",
                len(videos), len(already), len(to_classify))

    total_batches = (len(to_classify) + batch_size - 1) // batch_size
    classified_count = len(already)

    for b in range(total_batches):
        batch = to_classify[b * batch_size:(b + 1) * batch_size]
        prompt = _categorize_prompt(categories, batch)
        result = call_freellm(cfg, prompt, expect_json=True)
        batch_result = _validate_batch_result(result, valid_cat_ids, [v["id"] for v in batch])

        # Merge into classified (resume-safe)
        for vid, cats in batch_result.items():
            classified[vid] = cats
            classified_count += 1

        # Save progress after every batch (resume safety)
        save_classified(classified)

        logger.info("Batch %d/%d selesai, total terklasifikasi: %d",
                    b + 1, total_batches, classified_count)

    # Final report
    total_assigned = sum(len(cats) for cats in classified.values())
    videos_with_cat = sum(1 for cats in classified.values() if cats)

    print("\n" + "=" * 60)
    print("RINGKASAN KLASIFIKASI (categorize)")
    print("=" * 60)
    print(f"Total video kandidat         : {len(videos)}")
    print(f"Sudah diklasifikasi (resume) : {len(already)}")
    print(f"Diklasifikasi kali ini       : {len(to_classify)}")
    print(f"Video yang memiliki kategori : {videos_with_cat}")
    print(f"Total pasangan video-kategori: {total_assigned}")
    print(f"Output                       : {CLASSIFIED_PATH}")
    print("=" * 60 + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(run_categorize())
