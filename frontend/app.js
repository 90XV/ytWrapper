document.addEventListener('DOMContentLoaded', () => {
    const urlInput = document.getElementById('url-input');
    const fetchBtn = document.getElementById('fetch-btn');
    const loadingEl = document.getElementById('loading');
    const errorEl = document.getElementById('error-message');
    const closeBtn = document.getElementById('close-btn');
    const videoInfoEl = document.getElementById('video-info');
    
    const videoThumbnail = document.getElementById('video-thumbnail');
    const videoTitle = document.getElementById('video-title');
    
    const downloadTypeSelect = document.getElementById('download-type');
    const videoResGroup = document.getElementById('video-res-group');
    const videoResSelect = document.getElementById('video-res');
    const audioQualityGroup = document.getElementById('audio-quality-group');
    const audioQualitySelect = document.getElementById('audio-quality');
    const fileFormatSelect = document.getElementById('file-format');
    
    const downloadBtn = document.getElementById('download-btn');
    const downloadStatus = document.getElementById('download-status');

    let currentVideoUrl = '';

    // Handle Fetch Info
    fetchBtn.addEventListener('click', async () => {
        const url = urlInput.value.trim();
        if (!url) return;

        currentVideoUrl = url;
        
        // UI Reset
        errorEl.classList.add('hidden');
        videoInfoEl.classList.add('hidden');
        loadingEl.classList.remove('hidden');
        fetchBtn.disabled = true;

        try {
            const response = await fetch(`/api/info?url=${encodeURIComponent(url)}`);
            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.detail || 'Failed to fetch video information');
            }

            // Populate Info
            videoTitle.textContent = data.title;
            videoThumbnail.src = data.thumbnail;

            // Populate Video Resolutions
            videoResSelect.innerHTML = '';
            if (data.video_resolutions.length > 0) {
                data.video_resolutions.forEach(res => {
                    const opt = document.createElement('option');
                    opt.value = res;
                    opt.textContent = res;
                    videoResSelect.appendChild(opt);
                });
            } else {
                const opt = document.createElement('option');
                opt.value = "";
                opt.textContent = "No video available";
                videoResSelect.appendChild(opt);
            }

            // Populate Audio Qualities
            audioQualitySelect.innerHTML = '';
            if (data.audio_qualities.length > 0) {
                data.audio_qualities.forEach(q => {
                    const opt = document.createElement('option');
                    opt.value = q;
                    opt.textContent = q;
                    audioQualitySelect.appendChild(opt);
                });
            } else {
                 const opt = document.createElement('option');
                 opt.value = "";
                 opt.textContent = "No audio available";
                 audioQualitySelect.appendChild(opt);
            }

            updateFormVisibility();
            videoInfoEl.classList.remove('hidden');

        } catch (err) {
            errorEl.textContent = err.message;
            errorEl.classList.remove('hidden');
        } finally {
            loadingEl.classList.add('hidden');
            fetchBtn.disabled = false;
        }
    });

    // Handle Download Type Change
    downloadTypeSelect.addEventListener('change', updateFormVisibility);

    function updateFormVisibility() {
        const type = downloadTypeSelect.value;
        
        if (type === 'both') {
            videoResGroup.classList.remove('hidden');
            audioQualityGroup.classList.add('hidden'); // Simplified, yt-dlp usually picks best audio anyway
            
            // Set formats
            fileFormatSelect.innerHTML = `
                <option value="mp4">MP4</option>
                <option value="mkv">MKV</option>
                <option value="webm">WebM</option>
            `;
        } else if (type === 'video') {
            videoResGroup.classList.remove('hidden');
            audioQualityGroup.classList.add('hidden');
            
            fileFormatSelect.innerHTML = `
                <option value="mp4">MP4</option>
                <option value="webm">WebM</option>
            `;
        } else if (type === 'audio') {
            videoResGroup.classList.add('hidden');
            audioQualityGroup.classList.remove('hidden');
            
            fileFormatSelect.innerHTML = `
                <option value="mp3">MP3</option>
                <option value="m4a">M4A</option>
                <option value="wav">WAV</option>
            `;
        }
    }

    // Handle Download
    downloadBtn.addEventListener('click', async () => {
        downloadBtn.disabled = true;
        downloadStatus.classList.remove('hidden');
        errorEl.classList.add('hidden');
        
        const payload = {
            url: currentVideoUrl,
            download_type: downloadTypeSelect.value,
            video_res: videoResSelect.value,
            audio_quality: audioQualitySelect.value,
            file_format: fileFormatSelect.value
        };

        try {
            const response = await fetch('/api/download', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload)
            });

            if (!response.ok) {
                const errorData = await response.json();
                throw new Error(errorData.detail || 'Download failed');
            }

            // Get filename from Content-Disposition header if possible
            let filename = 'download';
            const disposition = response.headers.get('Content-Disposition');
            if (disposition && disposition.indexOf('filename=') !== -1) {
                const filenameRegex = /filename[^;=\n]*=((['"]).*?\2|[^;\n]*)/;
                const matches = filenameRegex.exec(disposition);
                if (matches != null && matches[1]) { 
                    filename = matches[1].replace(/['"]/g, '');
                }
            } else {
                filename = `video.${payload.file_format}`;
            }

            // Create blob and trigger download
            const blob = await response.blob();
            const downloadUrl = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.style.display = 'none';
            a.href = downloadUrl;
            a.download = filename;
            document.body.appendChild(a);
            a.click();
            window.URL.revokeObjectURL(downloadUrl);
            a.remove();

        } catch (err) {
            errorEl.textContent = err.message;
            errorEl.classList.remove('hidden');
        } finally {
            downloadBtn.disabled = false;
            downloadStatus.classList.add('hidden');
        }
    });

    // Handle Close (Reset)
    closeBtn.addEventListener('click', () => {
        urlInput.value = '';
        currentVideoUrl = '';
        videoInfoEl.classList.add('hidden');
        errorEl.classList.add('hidden');
        loadingEl.classList.add('hidden');
        downloadStatus.classList.add('hidden');
        videoThumbnail.src = '';
        videoTitle.textContent = 'Video Title';
    });
});
