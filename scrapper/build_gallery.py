"""Tahap 4: Pembuatan data.json untuk Android app.

Membaca classified.json + candidates.json + categories.json, lalu menghasilkan
data.json di root project (../data.json) dengan schema yang sama persis dengan
struktur aplikasi yang sudah ada:

{
  "version": 1,
  "updatedAt": "YYYY-MM-DD",
  "galleries": [
    {
      "id": "...",
      "title": "...",
      "thumbnail": "https://i.ytimg.com/vi/VIDEO_ID/hqdefault.jpg",
      "videos": [
        {"id": "...", "title": "...", "youtubeUrl": "...", "durationSeconds": 45}
      ]
    }
  ]
}

Ketentuan:
- Tidak menambah root key baru, tidak mengubah nama field.
- Setiap kategori = satu gallery.
- Satu video boleh muncul di beberapa gallery.
- Thumbnail gallery diambil dari video pertama dalam gallery.
- Hapus gallery yang terlalu sedikit isi (min_videos_per_gallery, default 5).
- Batasi jumlah video per gallery (max_videos_per_gallery, default 25).
- Video kandidat yang belum terwakili di gallery mana pun dimasukkan ke
  gallery cadangan "Random - Season 1", "Random - Season 2", dst.
- Urutkan video dan gallery secara konsisten.
- Timpa ../data.json saat build berhasil.
"""

from __future__ import annotations

import json
import os
import sys
import logging
from datetime import date
from typing import Any, Dict, List, Set

ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(ROOT_DIR, ".."))
DATA_JSON_PATH = os.path.join(PROJECT_ROOT, "data.json")

CANDIDATES_PATH = os.path.join(ROOT_DIR, "candidates.json")
CATEGORIES_PATH = os.path.join(ROOT_DIR, "categories.json")
CLASSIFIED_PATH = os.path.join(ROOT_DIR, "classified.json")

logger = logging.getLogger("build")
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    stream=sys.stdout,
)


def _load_json(path: str, label: str) -> Any:
    if not os.path.exists(path):
        logger.error("%s tidak ditemukan: %s", label, path)
        return None
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except (json.JSONDecodeError, OSError) as exc:
        logger.error("Gagal membaca %s (%s): %s", label, path, exc)
        return None


def _thumbnail(video_id: str) -> str:
    return f"https://i.ytimg.com/vi/{video_id}/hqdefault.jpg"


def _save_data(data: Dict[str, Any]) -> None:
    tmp = DATA_JSON_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)
    os.replace(tmp, DATA_JSON_PATH)


def run_build() -> int:
    cand_data = _load_json(CANDIDATES_PATH, "candidates.json")
    if cand_data is None:
        return 1
    categories = _load_json(CATEGORIES_PATH, "categories.json")
    if categories is None:
        return 1
    classified = _load_json(CLASSIFIED_PATH, "classified.json")
    if classified is None:
        return 1

    if not isinstance(categories, list) or not categories:
        logger.error("categories.json kosong atau invalid.")
        return 1
    if not isinstance(classified, dict):
        logger.error("classified.json invalid (harus object).")
        return 1

    # Invert classified: videoId -> [catId]  menjadi  catId -> [videoId]
    cat_to_vids: Dict[str, List[str]] = {}
    for vid, cats in classified.items():
        if not isinstance(cats, list):
            continue
        for cat in cats:
            cat_to_vids.setdefault(str(cat), []).append(str(vid))


    videos_list = cand_data.get("videos", []) if isinstance(cand_data, dict) else []
    if not isinstance(videos_list, list):
        videos_list = []

    # Index video by id -> details
    video_by_id: Dict[str, Dict[str, Any]] = {}
    for v in videos_list:
        if isinstance(v, dict) and v.get("id"):
            video_by_id[str(v["id"])] = v

    cfg = None
    # Reuse config for min/max settings if available
    try:
        sys.path.insert(0, ROOT_DIR)
        from api_client import load_config as _lc
        cfg = _lc()
    except Exception:
        cfg = None

    min_per_gallery = 5
    max_per_gallery = 25
    if cfg:
        min_per_gallery = int(cfg.get("min_videos_per_gallery", 5) or 5)
        max_per_gallery = int(cfg.get("max_videos_per_gallery", 25) or 25)

    galleries: List[Dict[str, Any]] = []
    total_gallery_videos = 0
    discarded_galleries = 0
    used_ids: Set[str] = set()

    def _video_entry(vid: str) -> Dict[str, Any]:
        v = video_by_id[vid]
        return {
            "id": vid,
            "title": str(v.get("title", "") or ""),
            "youtubeUrl": str(v.get("url", "") or f"https://www.youtube.com/watch?v={vid}"),
            "durationSeconds": int(v.get("duration_seconds", 0) or 0),
        }

    for cat in categories:
        if not isinstance(cat, dict):
            continue
        cat_id = cat.get("id")
        cat_title = cat.get("title") or cat_id or "Kategori"
        if not cat_id:
            continue

        # Video IDs classified to this category (from inverted map)
        vid_ids = cat_to_vids.get(str(cat_id), [])
        if not isinstance(vid_ids, list):
            continue

        # Build video entries, keep only those present in candidates, dedupe, sort by id
        seen: Set[str] = set()
        gallery_videos: List[Dict[str, Any]] = []
        for vid in vid_ids:
            vid = str(vid)
            if vid in seen or vid not in video_by_id:
                continue
            seen.add(vid)
            gallery_videos.append(_video_entry(vid))

        # Sort consistently by video id, then keep only the first max_per_gallery
        gallery_videos.sort(key=lambda v: v["id"])
        if max_per_gallery > 0 and len(gallery_videos) > max_per_gallery:
            gallery_videos = gallery_videos[:max_per_gallery]

        if len(gallery_videos) < min_per_gallery:
            discarded_galleries += 1
            logger.info(
                "Gallery '%s' dibuang (%d video < minimum %d)",
                cat_id, len(gallery_videos), min_per_gallery,
            )
            continue

        thumbnail = _thumbnail(gallery_videos[0]["id"]) if gallery_videos else ""
        galleries.append(
            {
                "id": str(cat_id),
                "title": str(cat_title),
                "thumbnail": thumbnail,
                "videos": gallery_videos,
            }
        )
        used_ids.add(str(cat_id))
        total_gallery_videos += len(gallery_videos)

    # Kumpulkan kandidat unik yang belum terwakili, urutkan secara deterministik.
    represented_ids: Set[str] = {
        video["id"]
        for gallery in galleries
        for video in gallery["videos"]
    }
    missing_ids = sorted(set(video_by_id) - represented_ids)

    season_size = max_per_gallery if max_per_gallery > 0 else len(missing_ids)
    season_no = 0
    for start in range(0, len(missing_ids), season_size or 1):
        season_no += 1
        season_ids = missing_ids[start:start + season_size]
        season_videos = [_video_entry(vid) for vid in season_ids]
        gallery_id = f"random-season-{season_no}"
        suffix = 2
        while gallery_id in used_ids:
            gallery_id = f"random-season-{season_no}-{suffix}"
            suffix += 1
        used_ids.add(gallery_id)
        galleries.append(
            {
                "id": gallery_id,
                "title": f"Random - Season {season_no}",
                "thumbnail": _thumbnail(season_videos[0]["id"]) if season_videos else "",
                "videos": season_videos,
            }
        )
        total_gallery_videos += len(season_videos)

    # Sort galleries by id for consistent output
    galleries.sort(key=lambda g: g["id"])

    data = {
        "version": 1,
        "updatedAt": date.today().isoformat(),
        "galleries": galleries,
    }

    _save_data(data)

    print("\n" + "=" * 60)
    print("RINGKASAN PEMBANGUNAN GALERI (build)")
    print("=" * 60)
    print(f"Total kategori tersedia     : {len(categories)}")
    print(f"Gallery dihasilkan          : {len(galleries)}")
    print(f"Gallery dibuang (< min vid) : {discarded_galleries}")
    print(f"Min video per gallery       : {min_per_gallery}")
    print(f"Maks video per gallery      : {max_per_gallery}")
    print(f"Total video di semua gallery: {total_gallery_videos}")
    print(f"Output                      : {DATA_JSON_PATH}")
    print("=" * 60 + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(run_build())
