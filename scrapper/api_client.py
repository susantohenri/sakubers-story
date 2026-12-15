"""Shared helpers for the Sakubers Story YouTube Shorts gallery scrapper pipeline.

Responsibilities:
- Load and normalize scrapper/config.json (substitute ${KILO_API_KEY} from env).
- Reusable Kilo AI Gateway client (single function used by discover + categorize).
- YouTube channel source normalization / canonical URL resolution via yt-dlp.
"""

from __future__ import annotations

import json
import logging
import os
import re
import time
from typing import Any, Dict, List, Optional, Tuple

import requests
import yt_dlp

ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
logger = logging.getLogger(__name__)
CONFIG_PATH = os.path.join(ROOT_DIR, "config.json")

DEFAULTS = {
    "max_videos_per_channel": 250,
    "min_videos_per_gallery": 5,
    "max_videos_per_gallery": 25,
    "max_categories": 50,
    "api": {
        "base_url": "",
        "endpoint": "",
        "model": "",
        "api_key": "",
        "timeout_seconds": 60,
        "retries": 3,
        "batch_size": 20,
    },
}


def _deep_merge(defaults: Dict[str, Any], data: Dict[str, Any]) -> Dict[str, Any]:
    result = dict(defaults)
    for key, value in data.items():
        if (
            key in result
            and isinstance(result[key], dict)
            and isinstance(value, dict)
        ):
            result[key] = _deep_merge(result[key], value)
        else:
            result[key] = value
    return result


def _substitute_env(value: Any) -> Any:
    """Recursively substitute ${ENV_VAR} placeholders with environment values."""
    if isinstance(value, str):
        def repl(m: "re.Match[str]") -> str:
            var = m.group(1)
            return os.environ.get(var, "")
        return re.sub(r"\$\{([A-Za-z_][A-Za-z0-9_]*)\}", repl, value)
    if isinstance(value, dict):
        return {k: _substitute_env(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_substitute_env(v) for v in value]
    return value


def load_config(config_path: str = CONFIG_PATH) -> Dict[str, Any]:
    """Load config.json, apply defaults, and substitute env placeholders."""
    if not os.path.exists(config_path):
        raise FileNotFoundError(f"Config file not found: {config_path}")
    with open(config_path, "r", encoding="utf-8") as fh:
        raw = json.load(fh)
    cfg = _deep_merge(DEFAULTS, raw)
    cfg = _substitute_env(cfg)
    return cfg


def get_api_key(cfg: Dict[str, Any]) -> str:
    """Return the resolved API key (may be empty if not configured)."""
    return str(cfg.get("api", {}).get("api_key", "") or "")


# ---------------------------------------------------------------------------
# Kilo AI Gateway client (single reusable function)
# ---------------------------------------------------------------------------

def _strip_code_fence(text: str) -> str:
    """Remove Markdown code fences (```json ... ```) surrounding a payload."""
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\s*```$", "", text)
    return text.strip()


def call_llm(
    cfg: Dict[str, Any],
    prompt: str,
    system_prompt: Optional[str] = None,
    *,
    expect_json: bool = True,
) -> Any:
    """Send a prompt to the Kilo AI Gateway and return the parsed result.

    This is THE reusable function used by every AI stage in the pipeline.
    It sends data to the configured OpenAI-compatible base_url/endpoint
    (Kilo Gateway by default). The free model kilo-auto/free works keyless;
    if api.api_key is set, an Authorization: Bearer header is sent.

    Behavior:
    - Builds the request URL from api.base_url + api.endpoint.
    - Sends an OpenAI-compatible chat completion payload.
    - Handles connection failure and timeout (api.timeout_seconds).
    - Retries with a fixed delay (api.retries).
    - Strips Markdown code fences from the model reply.
    - Validates/parses JSON when expect_json is True; never assumes the model
      reply is valid.
    - Returns the parsed JSON object/list, or None on any failure.
    """
    api = cfg.get("api", {})
    base_url = str(api.get("base_url", "") or "").rstrip("/")
    endpoint = str(api.get("endpoint", "") or "")
    model = str(api.get("model", "") or "")
    api_key = get_api_key(cfg)
    timeout = float(api.get("timeout_seconds", 60) or 60)
    retries = int(api.get("retries", 3) or 3)

    if not base_url:
        return None

    url = base_url
    if endpoint:
        url += "/" + endpoint.lstrip("/")

    messages: List[Dict[str, str]] = []
    if system_prompt:
        messages.append({"role": "system", "content": system_prompt})
    messages.append({"role": "user", "content": prompt})

    payload: Dict[str, Any] = {
        "model": model,
        "messages": messages,
        "temperature": 0.3,
    }

    last_error = ""
    for attempt in range(1, retries + 1):
        try:
            headers = {"Content-Type": "application/json"}
            if api_key:
                headers["Authorization"] = f"Bearer {api_key}"
            resp = requests.post(
                url,
                headers=headers,
                json=payload,
                timeout=timeout,
            )
            resp.raise_for_status()
            data = resp.json()
        except Exception as exc:  # connection / timeout / HTTP / JSON error
            last_error = str(exc)
            if attempt < retries:
                time.sleep(2 * attempt)
                continue
            return None

        # Extract model text content defensively (OpenAI-compatible first).
        content: Optional[str] = None
        try:
            choices = data.get("choices")
            if isinstance(choices, list) and choices:
                first = choices[0]
                if isinstance(first, dict):
                    msg = first.get("message")
                    if isinstance(msg, dict):
                        content = msg.get("content")
                    if content is None:
                        content = first.get("text")
            if content is None:
                for key in ("content", "text", "output", "response"):
                    if isinstance(data.get(key), str):
                        content = data[key]
                        break
        except Exception:
            content = None

        if not content:
            last_error = "empty model response"
            if attempt < retries:
                time.sleep(2 * attempt)
                continue
            return None

        raw_text = str(content).strip()
        if expect_json:
            cleaned = _strip_code_fence(raw_text)
            try:
                return json.loads(cleaned)
            except json.JSONDecodeError as exc:
                last_error = f"invalid JSON: {exc}"
                if attempt < retries:
                    time.sleep(2 * attempt)
                    continue
                return None
        return raw_text

    last_error = last_error or "unknown failure"
    return None


# ---------------------------------------------------------------------------
# YouTube channel normalization / resolution
# ---------------------------------------------------------------------------

_URL_RE = re.compile(r"^https?://", re.IGNORECASE)
_HANDLE_RE = re.compile(r"^@([A-Za-z0-9._\-]+)$")
_YOUTUBE_HOST_RE = re.compile(
    r"^(?:https?://)?(?:www\.)?youtube\.com/(?:@([A-Za-z0-9._\-]+)|channel/([A-Za-z0-9_\-]+)|c/([A-Za-z0-9._\-]+))(?:/shorts)?\s*$",
    re.IGNORECASE,
)


def _normalize_item(raw: Any) -> Tuple[Optional[str], Optional[str]]:
    if raw is None:
        return None, None
    if not isinstance(raw, str):
        return None, None
    item = raw.strip()
    if not item:
        return None, None
    if _URL_RE.match(item):
        return "url", item
    if _HANDLE_RE.match(item):
        return "handle", item
    return "name", item


def _canonical_from_url(url: str) -> Optional[str]:
    m = _YOUTUBE_HOST_RE.match(url)
    if not m:
        return None
    handle = m.group(1)
    channel_id = m.group(2)
    custom = m.group(3)  # /c/{custom} URL
    if handle:
        return f"https://www.youtube.com/@{handle}/shorts"
    if channel_id:
        return f"https://www.youtube.com/channel/{channel_id}/shorts"
    if custom:
        # URL /c/{custom}: kembalikan kanonan /c/{custom}/shorts.
        # channel_id akan di-resolusi terpisah via yt-dlp di resolve_channel_to_canonical.
        return f"https://www.youtube.com/c/{custom}/shorts"
    return None


def _canonical_from_handle(handle: str) -> str:
    m = _HANDLE_RE.match(handle)
    name = m.group(1) if m else handle.lstrip("@")
    return f"https://www.youtube.com/@{name}/shorts"


def resolve_channel_to_canonical(
    item: str, kind: str, ydl: yt_dlp.YoutubeDL
) -> Tuple[Optional[str], Optional[str], Optional[str]]:
    try:
        if kind == "url":
            canonical = _canonical_from_url(item)
            if not canonical:
                return None, None, f"URL tidak dikenali sebagai channel YouTube: {item}"
            # Untuk URL /c/{custom}: gunakan kanonis /c/{custom}/shorts langsung.
            # Resolusi ke channel_id via yt-dlp bisa hang; tidak kritis untuk dedupe.
            return canonical, None, None
        if kind == "handle":
            return _canonical_from_handle(item), None, None
        search_query = f"ytsearch1:{item}"
        info = ydl.extract_info(search_query, download=False)
        if not info:
            return None, None, f"Channel nama tidak ditemukan: {item}"
        entries = info.get("entries") or []
        if not entries:
            return None, None, f"Channel nama tidak ditemukan: {item}"
        first = entries[0] or {}
        channel_id = first.get("channel_id") or first.get("uploader_id")
        channel_url = first.get("channel_url") or first.get("uploader_url")
        if channel_id:
            canonical = f"https://www.youtube.com/channel/{channel_id}/shorts"
            return canonical, channel_id, None
        if channel_url:
            canonical = _canonical_from_url(channel_url)
            if canonical:
                return canonical, None, None
        return None, None, f"Tidak dapat meresolusi channel nama ke URL: {item}"
    except Exception as exc:
        return None, None, f"Gagal meresolusi '{item}': {exc}"


def dedupe_channels(
    sources: List[Tuple[str, str, str]],
) -> Tuple[List[Tuple[str, str, str]], List[str], int]:
    seen_urls: set = set()
    seen_ids: set = set()
    unique: List[Tuple[str, str, str]] = []
    skipped: List[str] = []
    dup_count = 0
    for raw, canonical, channel_id in sources:
        key = canonical or channel_id or raw
        if key in seen_urls or key in seen_ids:
            skipped.append(raw)
            dup_count += 1
            continue
        seen_urls.add(canonical or "")
        seen_ids.add(channel_id or "")
        unique.append((raw, canonical, channel_id))
    return unique, skipped, dup_count


# ---------------------------------------------------------------------------
# yt-dlp Shorts extraction
# ---------------------------------------------------------------------------

# Durasi maksimal YouTube Shorts (detik). Video di atas ini dianggap bukan Shorts.
SHORTS_MAX_DURATION_SECONDS = 60


def extract_shorts(
    canonical_url: str,
    max_videos: int,
    ydl: yt_dlp.YoutubeDL,
) -> Tuple[List[Dict[str, Any]], Optional[str]]:
    """Extract HANYA YouTube Shorts metadata dari channel shorts URL.

    Tahap 1: Ambil daftar video ID dari tab /shorts (extract_flat, cepat).
    Tahap 2: Fetch detail tiap video dengan extractor 'youtube' + lang=id
             untuk dapat judul terlokalisasi (bahasa Indonesia).

    Returns (videos, error). Setiap video berisi hanya:
    id, title, url, duration_seconds, channel.
    """
    # --- Tahap 1: Dapatkan video IDs dari tab /shorts ---
    flat_opts = {
        "extract_flat": True,
        "skip_download": True,
        "playlistend": max_videos,
        "quiet": True,
        "no_warnings": True,
        "ignoreerrors": True,
        "extractor_args": {
            "youtubetab": {"skip": ["auth"]},
        },
    }
    merged_flat = dict(ydl.params)
    merged_flat.update(flat_opts)

    video_ids: List[str] = []
    try:
        with yt_dlp.YoutubeDL(merged_flat) as y:
            info = y.extract_info(canonical_url, download=False)
    except Exception as exc:
        return [], str(exc)

    if not info:
        return [], "Tidak ada data yang dikembalikan yt-dlp"

    entries = info.get("entries") if isinstance(info.get("entries"), list) else None
    if entries is None:
        entries = [info] if info.get("id") else []

    for entry in entries:
        if not entry or not isinstance(entry, dict):
            continue
        vid = entry.get("id") or entry.get("video_id")
        if not vid:
            continue
        duration = entry.get("duration")
        try:
            duration = int(duration) if duration is not None else 0
        except (TypeError, ValueError):
            duration = 0

        # JAMIN: hanya ambil Shorts (durasi <= 60 detik).
        if duration > SHORTS_MAX_DURATION_SECONDS:
            continue

        video_ids.append(str(vid))
        if len(video_ids) >= max_videos:
            break

    # --- Tahap 2: Fetch detail tiap video dengan lang=id ---
    # Buat ydl instance baru dengan extractor_args youtube:lang=id
    detail_opts = {
        "skip_download": True,
        "quiet": True,
        "no_warnings": True,
        "ignoreerrors": True,
        "extractor_args": {
            "youtube": {"lang": ["id"]},
        },
    }
    merged_detail = dict(ydl.params)
    merged_detail.update(detail_opts)

    videos: List[Dict[str, Any]] = []
    skipped_non_shorts = 0

    with yt_dlp.YoutubeDL(merged_detail) as y:
        for vid in video_ids:
            try:
                # Fetch halaman video individual untuk dapat judul terlokalisasi
                info = y.extract_info(f"https://www.youtube.com/watch?v={vid}", download=False)
            except Exception:
                continue

            if not info:
                continue

            # Durasi sudah dicek di tahap 1, tapi cek lagi untuk safety
            duration = info.get("duration")
            try:
                duration = int(duration) if duration is not None else 0
            except (TypeError, ValueError):
                duration = 0

            if duration > SHORTS_MAX_DURATION_SECONDS:
                skipped_non_shorts += 1
                continue

            title = info.get("title") or ""
            url = info.get("webpage_url") or f"https://www.youtube.com/watch?v={vid}"
            channel = info.get("channel") or info.get("uploader") or ""

            videos.append(
                {
                    "id": str(vid),
                    "title": str(title),
                    "url": str(url),
                    "duration_seconds": duration,
                    "channel": str(channel),
                }
            )

    if skipped_non_shorts:
        logger.info(
            "Disaring %d video non-Shorts (durasi > %d detik) dari %s",
            skipped_non_shorts,
            SHORTS_MAX_DURATION_SECONDS,
            canonical_url,
        )

    return videos, None


