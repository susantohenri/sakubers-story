"""Shared helpers for the Sakubers Story YouTube Shorts gallery scrapper pipeline.

Responsibilities:
- Load and normalize scrapper/config.json (substitute ${FREELLM_API_KEY} from env).
- Reusable FreeLLM API client (single function used by discover + categorize).
- YouTube channel source normalization / canonical URL resolution via yt-dlp.
"""

from __future__ import annotations

import json
import os
import re
import time
from typing import Any, Dict, List, Optional, Tuple

import requests
import yt_dlp

ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(ROOT_DIR, "config.json")

DEFAULTS = {
    "max_videos_per_channel": 250,
    "min_videos_per_gallery": 5,
    "max_categories": 30,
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
# FreeLLM API client (single reusable function)
# ---------------------------------------------------------------------------

def _strip_code_fence(text: str) -> str:
    """Remove Markdown code fences (```json ... ```) surrounding a payload."""
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*", "", text, flags=re.IGNORECASE)
    text = re.sub(r"\s*```$", "", text)
    return text.strip()


def call_freellm(
    cfg: Dict[str, Any],
    prompt: str,
    system_prompt: Optional[str] = None,
    *,
    expect_json: bool = True,
) -> Any:
    """Send a prompt to the local FreeLLM API and return the parsed result.

    This is THE reusable function used by every AI stage in the pipeline.
    It never sends data to an external AI service -- only to the configured
    local base_url/endpoint.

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
            # Untuk URL /c/{custom}, coba resolusi ke channel_id via yt-dlp
            # agar dedupe lebih akurat (cocok dengan channel/{id}).
            if "/c/" in canonical:
                try:
                    info = ydl.extract_info(canonical, download=False)
                    if info:
                        cid = info.get("channel_id") or info.get("uploader_id")
                        if cid:
                            canonical = f"https://www.youtube.com/channel/{cid}/shorts"
                            return canonical, cid, None
                except Exception:
                    pass  # fall back to /c/{custom}/shorts canonical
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

    Memaksa tab /shorts melalui yt-dlp youtubetab, lalu memfilter entri
    yang durasinya > 60 detik (bukan Shorts). Tidak mengunduh video/audio.

    Returns (videos, error). Setiap video berisi hanya:
    id, title, url, duration_seconds, channel.
    """
    opts = {
        "extract_flat": True,
        "skip_download": True,
        "playlistend": max_videos,
        "quiet": True,
        "no_warnings": True,
        "ignoreerrors": True,
        # Paksa yt-dlp mengambil tab Shorts dan lewati auth wall jika ada.
        "extractor_args": {
            "youtubetab": {"skip": ["auth"]},
        },
    }
    merged = dict(ydl.params)
    merged.update(opts)

    videos: List[Dict[str, Any]] = []
    skipped_non_shorts = 0
    try:
        with yt_dlp.YoutubeDL(merged) as y:
            info = y.extract_info(canonical_url, download=False)
    except Exception as exc:
        return videos, str(exc)

    if not info:
        return videos, "Tidak ada data yang dikembalikan yt-dlp"

    entries = info.get("entries") if isinstance(info.get("entries"), list) else None
    if entries is None:
        entries = [info] if info.get("id") else []

    for entry in entries:
        if not entry or not isinstance(entry, dict):
            continue
        vid = entry.get("id") or entry.get("video_id")
        if not vid:
            continue
        title = entry.get("title") or ""
        url = entry.get("url") or entry.get("webpage_url") or f"https://www.youtube.com/watch?v={vid}"
        duration = entry.get("duration")
        try:
            duration = int(duration) if duration is not None else 0
        except (TypeError, ValueError):
            duration = 0

        # JAMIN: hanya ambil Shorts (durasi <= 60 detik).
        if duration > SHORTS_MAX_DURATION_SECONDS:
            skipped_non_shorts += 1
            continue

        channel = entry.get("channel") or entry.get("uploader") or ""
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


