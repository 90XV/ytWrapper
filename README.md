# mediadown

A simple, lightweight web wrapper for `yt-dlp` designed for personal use. It features a classic Windows 95/98 retro aesthetic and allows you to easily download videos or audio directly from your browser.

## Features

- **Retro UI**: A fun, nostalgic Windows 95/98 user interface.
- **Dynamic Options**: Automatically fetches and populates the specific video resolutions and audio qualities available for the provided URL.
- **Format Selection**: Choose between downloading Video & Audio, Video Only, or Audio Only in various formats (MP4, MKV, WebM, MP3, M4A, WAV).
- **Lightweight Backend**: Built on FastAPI and `yt-dlp` for fast and reliable extraction.

## Prerequisites

- Python 3.8+
- [FFmpeg](https://ffmpeg.org/download.html) (Required for audio extraction and format merging. Must be installed and accessible in your system's PATH.)

## Installation & Usage

### Using the script (Windows)

1. Run the `start.ps1` script to automatically create a virtual environment, install dependencies, and start the server:
   ```powershell
   .\start.ps1
   ```
2. Open your web browser and navigate to `http://localhost:8000`

### Manual Setup

1. Create a virtual environment:
   ```bash
   python -m venv venv
   ```
2. Activate the environment:
   - Windows: `.\venv\Scripts\activate`
   - Linux/Mac: `source venv/bin/activate`
3. Install the dependencies:
   ```bash
   pip install -r backend/requirements.txt
   ```
4. Start the application:
   ```bash
   uvicorn backend.main:app --reload
   ```
5. Open your web browser and navigate to `http://localhost:8000`
