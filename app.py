from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from flask import Flask, jsonify, render_template, request
import yt_dlp

from script import transcribe_audio

app = Flask(__name__)


class TranscriptionWorkflowError(RuntimeError):
    """Raised when any step in the download/convert pipeline fails."""


def resolve_ffmpeg_binary() -> str:
    """
    Locate the ffmpeg executable using either the explicit FFMPEG_PATH env var
    or whatever is available on PATH.
    """
    explicit = os.getenv("FFMPEG_PATH")
    if explicit and Path(explicit).exists():
        return explicit

    discovered = shutil.which("ffmpeg")
    if discovered:
        return discovered

    raise TranscriptionWorkflowError(
        "ffmpeg executable not found. Set FFMPEG_PATH or add ffmpeg to PATH."
    )


def download_youtube_media(url: str, download_dir: Path) -> Path:
    """Download the YouTube video locally and return the media file path."""
    ydl_opts = {
        "format": "bestaudio/best",
        "outtmpl": str(download_dir / "%(id)s.%(ext)s"),
        "noplaylist": True,
        "quiet": True,
        "no_warnings": True,
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            return Path(ydl.prepare_filename(info)).resolve()
    except Exception as exc:
        raise TranscriptionWorkflowError(f"yt-dlp failed: {exc}") from exc


def convert_to_wav(source_path: Path) -> Path:
    """Use ffmpeg to convert any media file to a mono WAV file."""
    ffmpeg_binary = resolve_ffmpeg_binary()
    wav_path = source_path.with_suffix(".wav")
    command = [
        ffmpeg_binary,
        "-y",
        "-i",
        str(source_path),
        "-ac",
        "1",
        "-ar",
        "16000",
        str(wav_path),
    ]

    try:
        subprocess.run(
            command,
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
    except subprocess.CalledProcessError as exc:
        stderr = exc.stderr.decode("utf-8", errors="ignore")
        raise TranscriptionWorkflowError(f"ffmpeg failed: {stderr}") from exc

    return wav_path


@app.route("/")
def index():
    return render_template("index.html")


@app.post("/transcribe")
def transcribe():
    payload = request.get_json(silent=True) or {}
    url = (payload.get("url") or "").strip()

    if not url:
        return jsonify({"error": "Please provide a YouTube URL."}), 400

    try:
        with tempfile.TemporaryDirectory(prefix="transcriber-") as tmp_dir:
            tmp_path = Path(tmp_dir)
            media_path = download_youtube_media(url, tmp_path)
            wav_path = convert_to_wav(media_path)
            result = transcribe_audio(str(wav_path))
    except TranscriptionWorkflowError as exc:
        return jsonify({"error": str(exc)}), 500
    except Exception as exc:
        return jsonify({"error": f"Transcription failed: {exc}"}), 500

    text = result.get("text") if isinstance(result, dict) else str(result)
    return jsonify({"text": text, "raw": result})


if __name__ == "__main__":
    port = int(os.getenv("PORT", "5000"))
    debug = os.getenv("FLASK_DEBUG", "false").lower() == "true"
    app.run(host="0.0.0.0", port=port, debug=debug)

