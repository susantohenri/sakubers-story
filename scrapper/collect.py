"""Tahap 1: Pengumpulan YouTube Shorts.

Membaca channels + max_videos_per_channel dari scrapper/config.json,
menggunakan yt-dlp untuk mengambil daftar Shorts (metadata saja, tidak
mengunduh video/audio), menyimpan hasil ke candidates.json, dan mendukung
resume sehingga channel yang sudah berhasil tidak dikumpulkan ulang.
"""

from __future__ import annotations

import json
import os
import sys
import logging
from typing import Any, Dict, List, Set, Tuple

import yt_dlp

from api_client import (
    load_config,
    resolve_channel_to_canonical,
    dedupe_channels,
    extract_shorts,
    _normalize_item,
)

ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
CANDIDATES_PATH = os.path.join(ROOT_DIR, "candidates.json")
LOGS_DIR = os.path.join(ROOT_DIR, "logs")
ERRORS_PATH = os.path.join(LOGS_DIR, "collect_errors.json")
COLLECT_LOG = os.path.join(LOGS_DIR, "collect.log")

logger = logging.getLogger("collect")


def setup_logging() -> None:
    os.makedirs(LOGS_DIR, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        handlers=[
            logging.FileHandler(COLLECT_LOG, encoding="utf-8"),
            logging.StreamHandler(sys.stdout),
        ],
    )


def load_existing_candidates() -> Dict[str, Any]:
    if os.path.exists(CANDIDATES_PATH):
        try:
            with open(CANDIDATES_PATH, "r", encoding="utf-8") as fh:
                data = json.load(fh)
            if not isinstance(data, dict):
                raise ValueError("candidates.json is not an object")
            data.setdefault("version", 1)
            data.setdefault("collected_channels", [])
            data.setdefault("errors", {})
            data.setdefault("videos", [])
            return data
        except (json.JSONDecodeError, OSError, ValueError) as exc:
            logger.warning("Gagal membaca candidates.json (%s), mulai baru", exc)
    return {"version": 1, "collected_channels": [], "errors": {}, "videos": []}


def save_candidates(data: Dict[str, Any]) -> None:
    tmp = CANDIDATES_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)
    os.replace(tmp, CANDIDATES_PATH)


def save_errors(errors: Dict[str, str]) -> None:
    os.makedirs(LOGS_DIR, exist_ok=True)
    tmp = ERRORS_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(errors, fh, ensure_ascii=False, indent=2)
    os.replace(tmp, ERRORS_PATH)


def run_collect() -> int:
    setup_logging()
    try:
        cfg = load_config()
    except Exception as exc:
        logging.basicConfig(level=logging.INFO)
        logging.error("Gagal memuat config: %s", exc)
        return 1

    max_videos = int(cfg.get("max_videos_per_channel", 250) or 250)
    if max_videos <= 0:
        logging.error("max_videos_per_channel harus bilangan bulat positif")
        return 1

    existing = load_existing_candidates()
    collected_channels: Set[str] = set(
        c for c in existing.get("collected_channels", []) if c
    )
    videos: List[Dict[str, Any]] = list(existing.get("videos", []))
    errors: Dict[str, str] = dict(existing.get("errors", {}))

    base_ydl_opts = {
        "quiet": True,
        "no_warnings": True,
        "ignoreerrors": True,
        "socket_timeout": 10,
    }

    # --- Normalisasi & resolusi semua sumber channel ---
    raw_channels = cfg.get("channels", [])
    if not isinstance(raw_channels, list):
        raw_channels = []

    invalid_count = 0
    empty_count = 0
    resolved: List[Tuple[str, str, str]] = []  # (raw, canonical, channel_id)
    unresolved: List[str] = []

    ydl_resolve = yt_dlp.YoutubeDL(base_ydl_opts)

    for raw in raw_channels:
        kind, value = _normalize_item(raw)
        if kind is None:
            if isinstance(raw, str) and raw.strip() == "":
                empty_count += 1
            else:
                invalid_count += 1
                logger.warning("Item channel invalid (diabaikan): %r", raw)
            continue

        canonical, channel_id, err = resolve_channel_to_canonical(
            value, kind, ydl_resolve
        )
        if err or not canonical:
            unresolved.append(value)
            logger.error("Channel gagal di-resolusi: %s | %s", value, err or "kanal kosong")
            errors[value] = err or "Gagal mengresolusi channel"
            continue
        resolved.append((value, canonical, channel_id))

    ydl_resolve.close()

    # Dedupe by canonical URL / channel id, keep first occurrence.
    unique, skipped_dups, dup_count = dedupe_channels(resolved)

    # Filter out already-collected channels (resume).
    to_process = []
    already = 0
    for raw, canonical, channel_id in unique:
        key = canonical or channel_id or raw
        if key in collected_channels:
            already += 1
            logger.info("Resume: melewati channel sudah dikumpulkan: %s", canonical or raw)
            continue
        to_process.append((raw, canonical, channel_id))

    return _process_channels(
        to_process, max_videos, base_ydl_opts, collected_channels,
        videos, errors, existing, raw_channels, invalid_count, empty_count,
        unresolved, dup_count, already,
    )



def _process_channels(
    to_process: List[Tuple[str, str, str]],
    max_videos: int,
    base_ydl_opts: Dict[str, Any],
    collected_channels: Set[str],
    videos: List[Dict[str, Any]],
    errors: Dict[str, str],
    existing: Dict[str, Any],
    raw_channels: List[Any],
    invalid_count: int,
    empty_count: int,
    unresolved: List[str],
    dup_count: int,
    already: int,
) -> int:
    total_collected = 0
    total_duplicates_removed = 0
    existing_video_ids: Set[str] = {v.get("id") for v in videos if v.get("id")}

    for idx, (raw, canonical, channel_id) in enumerate(to_process, 1):
        logger.info(
            "[%d/%d] Mengumpulkan: %s (canonical: %s)",
            idx, len(to_process), raw, canonical,
        )
        ydl = yt_dlp.YoutubeDL(base_ydl_opts)
        channel_videos, err = extract_shorts(canonical, max_videos, ydl)
        ydl.close()
        if err:
            logger.error("Gagal mengumpulkan %s: %s", canonical, err)
            errors[canonical] = err
            continue

        added = 0
        dup_in_channel = 0
        for v in channel_videos:
            vid = v.get("id")
            if not vid:
                continue
            if vid in existing_video_ids:
                dup_in_channel += 1
                total_duplicates_removed += 1
                continue
            existing_video_ids.add(vid)
            videos.append(v)
            collected_channels.add(canonical)
            added += 1
            total_collected += 1

        logger.info(
            "  -> %d video baru, %d duplikat di dalam channel", added, dup_in_channel
        )

        # Save progress after every channel (resume safety).
        existing["collected_channels"] = sorted(collected_channels)
        existing["videos"] = videos
        existing["errors"] = errors
        save_candidates(existing)
        save_errors(errors)

    # Final dedup by video id (safety) + sort consistently by id.
    seen: Set[str] = set()
    unique_videos: List[Dict[str, Any]] = []
    for v in videos:
        vid = v.get("id")
        if vid and vid not in seen:
            seen.add(vid)
            unique_videos.append(v)
    removed = len(videos) - len(unique_videos)
    total_duplicates_removed += removed
    unique_videos.sort(key=lambda v: str(v.get("id", "")))

    existing["collected_channels"] = sorted(collected_channels)
    existing["videos"] = unique_videos
    existing["errors"] = errors
    existing["summary"] = {
        "total_input_channels": len(raw_channels),
        "invalid_items": invalid_count,
        "empty_items": empty_count,
        "unresolved_channels": len(unresolved),
        "duplicate_channels_skipped": dup_count,
        "unique_channels": len(_dedupe_list(to_process)),
        "already_collected": already,
        "channels_processed_this_run": len(to_process),
        "total_videos": len(unique_videos),
        "new_videos_this_run": total_collected,
        "duplicates_removed": total_duplicates_removed,
    }
    save_candidates(existing)
    save_errors(errors)

    # --- Ringkasan ---
    print("\n" + "=" * 60)
    print("RINGKASAN PENGUMPULAN (collect)")
    print("=" * 60)
    print(f"Total item channel di config     : {len(raw_channels)}")
    print(f"Item invalid / diabaikan         : {invalid_count}")
    print(f"Item kosong                      : {empty_count}")
    print(f"Channel gagal di-resolusi        : {len(unresolved)}")
    for u in unresolved:
        print(f"    - {u}")
    print(f"Duplikan channel dilewati        : {dup_count}")
    print(f"Channel unik                     : {len(_dedupe_list(to_process))}")
    print(f"Channel sudah dikumpulkan (resume): {already}")
    print(f"Channel diproses kali ini        : {len(to_process)}")
    print(f"Total video terkumpul            : {len(unique_videos)}")
    print(f"Video baru kali ini              : {total_collected}")
    print(f"Duplikan video dihapus           : {total_duplicates_removed}")
    print(f"Channel gagal diproses           : {len(errors)}")
    print(f"Output                           : {CANDIDATES_PATH}")
    print("=" * 60 + "\n")

    return 0


def _dedupe_list(items: List[Tuple[str, str, str]]) -> List[Tuple[str, str, str]]:
    seen = set()
    out = []
    for raw, canonical, channel_id in items:
        key = canonical or channel_id or raw
        if key in seen:
            continue
        seen.add(key)
        out.append((raw, canonical, channel_id))
    return out


if __name__ == "__main__":
    sys.exit(run_collect())
