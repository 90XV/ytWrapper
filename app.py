from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, send_from_directory
import os
import uuid
import json
import subprocess
from datetime import datetime
import threading

app = Flask(__name__, static_folder='static')
app.secret_key = 'developmentPiece'

DOWNLOADS_DIR = os.path.join(os.path.dirname(__file__), 'downloads')
os.makedirs(DOWNLOADS_DIR, exist_ok=True)

HISTORY_FILE = os.path.join(os.path.dirname(__file__), 'history.json')

def load_history():
    if os.path.exists(HISTORY_FILE):
        with open(HISTORY_FILE, "r") as f:
            return json.load(f)
    return []

def save_history(history):
    with open(HISTORY_FILE, "w") as f:
        json.dump(history, f, indent=4)

def add_to_history(entry):
    history = load_history()
    history.insert(0, entry)
    save_history(history)

progress_data = {}
processes = {}
progress_lock = threading.Lock()

@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        url = request.form.get("url")
        download_type = request.form.get("type")
        resolution = request.form.get("resolution")
        audio_format = request.form.get("audio_format")
        audio_quality = request.form.get("audio_quality")
        video_format = request.form.get("video_format", "mp4")

        if not url:
            flash("Please provide a URL!", "danger")
            return redirect(url_for("index"))

        job_id = str(uuid.uuid4())

        # Build yt-dlp command
        cmd = ["yt-dlp", url]

        if download_type == "video":
            if resolution != "best":
                cmd += ["-f", f"bestvideo[ext={video_format}][height<={resolution}]+bestaudio[ext=m4a]"]
            else:
                cmd += ["-f", f"bestvideo[ext={video_format}]+bestaudio[ext=m4a]"]
            cmd += ["--merge-output-format", video_format]
        elif download_type == "audio":
            cmd += ["-x", "--audio-format", audio_format, "--audio-quality", audio_quality.replace('k', '')]

        cmd += ["-o", os.path.join(DOWNLOADS_DIR, "%(title)s.%(ext)s")]

        try:
            # Start subprocess and store it
            process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            processes[job_id] = process
            stdout, stderr = process.communicate()

            if process.returncode == 0:
            # Try to extract filename from stdout (fallback to default if needed)
                lines = stdout.splitlines()
                downloaded_file = None
                for line in lines:
                        if '[download] Destination:' in line:
                            downloaded_file = line.split('Destination:')[-1].strip()
                            break

                progress_data[job_id] = {
                "status": "finished",
                "filename": os.path.basename(downloaded_file) if downloaded_file else None
                }

                add_to_history({
                    "title": url,
                    "type": download_type,
                    "format": video_format if download_type == "video" else audio_format,
                    "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                })

        except Exception as e:
            progress_data[job_id] = {"status": "error", "error": str(e)}

        thread = threading.Thread(target=start_download, kwargs={
            "url": url,
            "download_type": download_type,
            "resolution": resolution,
            "audio_format": audio_format,
            "audio_quality": audio_quality,
            "video_format": video_format,
            "job_id": job_id
        })
        thread.start()

        return redirect(url_for("progress", job_id=job_id))

    # GET request
    history = load_history()
    return render_template("index.html", history=history)

def start_download(url, download_type, resolution, audio_format, audio_quality, video_format, job_id):
    cmd = ["yt-dlp", url]

    if download_type == "video":
        if resolution != "best":
            cmd += ["-f", f"bestvideo[ext={video_format}][height<={resolution}]+bestaudio[ext=m4a]"]
        else:
            cmd += ["-f", f"bestvideo[ext={video_format}]+bestaudio[ext=m4a]"]
        cmd += ["--merge-output-format", video_format]
    elif download_type == "audio":
        cmd += ["-x", "--audio-format", audio_format, "--audio-quality", audio_quality.replace('k', '')]

    cmd += ["-o", os.path.join(DOWNLOADS_DIR, "%(title)s.%(ext)s")]

    try:
        process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        processes[job_id] = process

        while True:
            line = process.stdout.readline()
            if not line:
                break

            # Update progress_data with the current line
            with progress_lock:
                progress_data[job_id] = {"status": "downloading", "progress": line.strip()}

            if '[download] Destination:' in line:
                downloaded_file = line.split('Destination:')[-1].strip()
                with progress_lock:
                    progress_data[job_id] = {
                        "status": "finished",
                        "filename": os.path.basename(downloaded_file)
                    }
                add_to_history({
                    "title": url,
                    "type": download_type,
                    "format": video_format if download_type == "video" else audio_format,
                    "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                })
                break

        process.wait()

    except Exception as e:
        with progress_lock:
            progress_data[job_id] = {"status": "error", "error": str(e)}

@app.route("/progress/<job_id>")
def progress(job_id):
    return render_template("progress.html", job_id=job_id)

@app.route("/progress_data/<job_id>")
def progress_status(job_id):
    return jsonify(progress_data.get(job_id, {}))

@app.route("/cancel/<job_id>", methods=["POST"])
def cancel_download(job_id):
    proc = processes.get(job_id)
    if proc and proc.poll() is None:
        proc.terminate()
        progress_data[job_id] = {"status": "canceled"}
        return jsonify({"status": "canceled"})
    return jsonify({"status": "not_found"})

@app.route("/downloads/<path:filename>")
def serve_file(filename):
    return send_from_directory(DOWNLOADS_DIR, filename, as_attachment=True)
