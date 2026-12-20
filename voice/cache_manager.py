from pathlib import Path

CACHE_DIR = Path(__file__).resolve().parent / "audio_cache"


def get_cached_audio_path(key: str, language: str = "hi") -> Path | None:
    """Return a cached WAV/MP3 path if it exists; otherwise None (fallback to TTS)."""
    safe_key = "".join(ch for ch in key if ch.isalnum() or ch in ("_", "-"))
    safe_lang = "".join(ch for ch in language if ch.isalpha())
    if not safe_key or not safe_lang:
        return None

    for ext in (".wav", ".mp3", ".ogg"):
        candidate = (CACHE_DIR / f"{safe_key}_{safe_lang}{ext}").resolve()
        # Prevent path traversal outside CACHE_DIR
        if CACHE_DIR.resolve() in candidate.parents and candidate.is_file():
            return candidate
    return None