# Groq Video Transcriber

Download any public YouTube video, convert its audio with `ffmpeg`, and feed it
to Groq's Whisper Large V3 Turbo model – all from a modern Bootstrap-based UI
backed by Flask.

## Features
- Paste a YouTube URL and start transcription with a single click.
- `yt-dlp` grabs the best audio stream, while `ffmpeg` normalizes to 16 kHz mono.
- `script.py` ships with the provided Groq API key pre-configured, but still
  honors the `GROQ_API_KEY` environment variable if you set one.
- Results appear inline with status feedback and full JSON metadata available
  from the API response.

## Requirements
- Python 3.10+
- `ffmpeg` available on your `PATH` (or point `FFMPEG_PATH` to the executable).
- Access to the internet for YouTube downloads and Groq API calls.

## Installation
```powershell
cd C:\Users\14\Desktop\Transcriber
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

> The Groq SDK key defaults to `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`.
> To use a different key, set `setx GROQ_API_KEY "your-key"` before running.

## Running the app
```powershell
.venv\Scripts\activate
python app.py
```
Then open `http://127.0.0.1:5000` in your browser, paste a YouTube URL, and
watch the transcription populate.

## Project structure
```
app.py                # Flask app + yt-dlp + ffmpeg orchestration
script.py             # Groq transcription helper (default API key inside)
templates/index.html  # Bootstrap interface
static/css/styles.css # Custom glassmorphism styling
requirements.txt      # Python dependencies
```

## API reference
- `POST /transcribe` – JSON body `{ "url": "https://youtu.be/..." }`
  - Success: `{ "text": "...", "raw": { ...full Groq response... } }`
  - Error: `{ "error": "message" }` with appropriate HTTP status.

## Notes
- Temporary files are stored in the system temp directory and cleaned after
  each request.
- If `ffmpeg` lives in a custom location, either add that directory to `PATH`
  or set `setx FFMPEG_PATH "C:\path\to\ffmpeg.exe"`.
- For long videos, downloads/transcoding may take several minutes; the UI shows
  a spinner and status messages meanwhile.

