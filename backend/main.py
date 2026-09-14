from fastapi import FastAPI, HTTPException, Request, BackgroundTasks
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import yt_dlp
import os
import tempfile
import uuid

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class DownloadRequest(BaseModel):
    url: str
    download_type: str # 'video', 'audio', 'both'
    video_res: str = None
    audio_quality: str = None
    file_format: str = 'mp4'

@app.get("/api/info")
async def get_video_info(url: str):
    ydl_opts = {
        'quiet': True,
        'no_warnings': True,
    }
    
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            
            title = info.get('title', 'Unknown Title')
            thumbnail = info.get('thumbnail', '')
            
            formats = info.get('formats', [])
            
            video_resolutions = set()
            audio_formats = set()
            
            for f in formats:
                if f.get('vcodec') != 'none' and f.get('height'):
                    video_resolutions.add(f"{f.get('height')}p")
                
                if f.get('acodec') != 'none' and f.get('abr'):
                    audio_formats.add(f"{int(f.get('abr'))}kbps")
            
            sorted_v_res = sorted(list(video_resolutions), key=lambda x: int(x.replace('p', '')), reverse=True)
            sorted_a_qual = sorted(list(audio_formats), key=lambda x: int(x.replace('kbps', '')), reverse=True)

            return {
                "title": title,
                "thumbnail": thumbnail,
                "video_resolutions": sorted_v_res,
                "audio_qualities": sorted_a_qual
            }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

def remove_file(path: str):
    try:
        if os.path.exists(path):
            os.remove(path)
    except Exception as e:
        print(f"Error removing file {path}: {e}")

@app.post("/api/download")
async def download_video(req: DownloadRequest, background_tasks: BackgroundTasks):
    format_str = ''
    
    if req.download_type == 'both':
        if req.video_res:
            height = req.video_res.replace('p', '')
            format_str = f'bestvideo[height<={height}]+bestaudio/best'
        else:
            format_str = 'bestvideo+bestaudio/best'
    elif req.download_type == 'video':
        if req.video_res:
            height = req.video_res.replace('p', '')
            format_str = f'bestvideo[height<={height}]'
        else:
            format_str = 'bestvideo/best'
    elif req.download_type == 'audio':
        if req.audio_quality:
            abr = req.audio_quality.replace('kbps', '')
            format_str = f'bestaudio[abr<={abr}]/bestaudio/best'
        else:
            format_str = 'bestaudio/best'

    temp_dir = tempfile.gettempdir()
    download_id = str(uuid.uuid4())
    
    outtmpl = os.path.join(temp_dir, f'%(title)s_{download_id}.%(ext)s')
    
    ydl_opts = {
        'format': format_str,
        'outtmpl': outtmpl,
        'quiet': True,
        'no_warnings': True,
    }
    
    if req.download_type == 'audio':
        ydl_opts['postprocessors'] = [{
            'key': 'FFmpegExtractAudio',
            'preferredcodec': req.file_format if req.file_format in ['mp3', 'm4a', 'wav'] else 'mp3',
        }]
    elif req.file_format in ['mp4', 'mkv', 'webm']:
        ydl_opts['merge_output_format'] = req.file_format

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(req.url, download=True)
            expected_filename = ydl.prepare_filename(info)
            
            if req.download_type == 'audio':
                 ext = req.file_format if req.file_format in ['mp3', 'm4a', 'wav'] else 'mp3'
                 expected_filename = os.path.splitext(expected_filename)[0] + '.' + ext
            elif 'merge_output_format' in ydl_opts:
                 ext = ydl_opts['merge_output_format']
                 expected_filename = os.path.splitext(expected_filename)[0] + '.' + ext
            
            if os.path.exists(expected_filename):
                background_tasks.add_task(remove_file, expected_filename)
                return FileResponse(
                    path=expected_filename,
                    filename=os.path.basename(expected_filename),
                    media_type='application/octet-stream'
                )
            else:
                raise HTTPException(status_code=500, detail="Downloaded file not found")
                
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

frontend_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'frontend')
app.mount("/", StaticFiles(directory=frontend_dir, html=True), name="frontend")
