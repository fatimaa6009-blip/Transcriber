"""
Helper utilities for sending audio files to Groq's transcription API.

The Flask backend imports `transcribe_audio` from this module, so keep the
function signature stable for other scripts or CLIs that may call it.
"""

from __future__ import annotations

import os
import importlib
from functools import lru_cache
from typing import Optional

DEFAULT_GROQ_API_KEY = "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"

Groq = None
_groq_import_error = None

try:  # pragma: no cover - optional dependency
    Groq = getattr(importlib.import_module("groq"), "Groq")
except ImportError as import_error:  # type: ignore[assignment]
    _groq_import_error = import_error


class GroqTranscriber:
    """Thin wrapper around the Groq SDK to handle transcription calls."""

    def __init__(self, api_key: Optional[str] = None) -> None:
        key = api_key or os.getenv("GROQ_API_KEY") or DEFAULT_GROQ_API_KEY
        if not key:
            raise RuntimeError(
                "Missing GROQ_API_KEY. Set it in your environment before running."
            )
        if Groq is None:
            raise RuntimeError(
                "groq package is not installed. Run `pip install groq` and retry."
            ) from _groq_import_error
        self._client = Groq(api_key=key)

    def transcribe(
        self,
        audio_path: str,
        *,
        prompt: Optional[str] = None,
        response_format: str = "verbose_json",
        temperature: float = 0.0,
    ) -> dict:
        if not os.path.exists(audio_path):
            raise FileNotFoundError(f"Audio file not found: {audio_path}")

        with open(audio_path, "rb") as audio_file:
            result = self._client.audio.transcriptions.create(
                file=(os.path.basename(audio_path), audio_file),
                model="whisper-large-v3-turbo",
                prompt=prompt or "",
                response_format=response_format,
                temperature=temperature,
            )

        # Convert Groq's response object into a plain dict for easy JSON usage.
        if hasattr(result, "model_dump"):
            return result.model_dump()
        if isinstance(result, dict):
            return result
        # Fall back to best-effort serialization.
        return {"text": getattr(result, "text", ""), "raw": str(result)}


@lru_cache
def _get_transcriber() -> GroqTranscriber:
    return GroqTranscriber()


def transcribe_audio(audio_path: str, prompt: Optional[str] = None) -> dict:
    """
    Transcribe the given audio file and return Groq's response payload.

    Parameters
    ----------
    audio_path:
        Local filesystem path to the audio file you want to transcribe.
    prompt:
        Optional custom prompt or context to boost accuracy.
    """
    return _get_transcriber().transcribe(audio_path, prompt=prompt)


if __name__ == "__main__":
    import argparse
    import json
    import sys

    parser = argparse.ArgumentParser(description="Transcribe audio with Groq.")
    parser.add_argument("audio", help="Path to the audio file to transcribe.")
    parser.add_argument("--prompt", help="Optional transcription prompt.")
    args = parser.parse_args()

    try:
        response = transcribe_audio(args.audio, prompt=args.prompt)
    except Exception as exc:  # pragma: no cover - CLI convenience
        print(f"Transcription failed: {exc}", file=sys.stderr)
        raise SystemExit(1)

    print(json.dumps(response, indent=2))