// ============================================
// Audio Denoiser — Frontend Logic
// ============================================

const dropZone = document.getElementById('drop-zone');
const fileInput = document.getElementById('file-input');
const uploadSection = document.getElementById('upload-section');
const processingSection = document.getElementById('processing-section');
const resultsSection = document.getElementById('results-section');
const progressBar = document.getElementById('progress-bar');
const progressText = document.getElementById('progress-text');
const processingTitle = document.getElementById('processing-title');
const processingSub = document.getElementById('processing-subtitle');

// Audio state
let audioContext = null;
let originalBuffer = null;
let cleanedBuffer = null;
let currentSource = null;
let currentTab = 'original';
let isPlaying = false;
let startTime = 0;
let pauseOffset = 0;
let animationFrame = null;
let jobData = null;

// ---- Drop Zone ----

dropZone.addEventListener('click', () => fileInput.click());

dropZone.addEventListener('dragover', (e) => {
    e.preventDefault();
    dropZone.classList.add('drag-over');
});

dropZone.addEventListener('dragleave', (e) => {
    e.preventDefault();
    dropZone.classList.remove('drag-over');
});

dropZone.addEventListener('drop', (e) => {
    e.preventDefault();
    dropZone.classList.remove('drag-over');
    const file = e.dataTransfer.files[0];
    if (file) handleFile(file);
});

fileInput.addEventListener('change', (e) => {
    const file = e.target.files[0];
    if (file) handleFile(file);
});

// ---- File Upload ----

function handleFile(file) {
    const allowedExts = ['.mp3', '.wav', '.m4a', '.ogg', '.flac', '.webm', '.aac', '.wma'];
    const ext = '.' + file.name.split('.').pop().toLowerCase();
    if (!allowedExts.includes(ext)) {
        alert(`Unsupported format: ${ext}\n\nSupported: ${allowedExts.join(', ')}`);
        return;
    }

    showSection('processing');
    uploadFile(file);
}

function uploadFile(file) {
    const formData = new FormData();
    formData.append('file', file);

    const xhr = new XMLHttpRequest();

    xhr.upload.addEventListener('progress', (e) => {
        if (e.lengthComputable) {
            const pct = Math.round((e.loaded / e.total) * 50);
            progressBar.style.width = pct + '%';
            progressText.textContent = `Uploading... ${pct * 2}%`;
        }
    });

    xhr.addEventListener('load', () => {
        if (xhr.status === 200) {
            const data = JSON.parse(xhr.responseText);
            if (data.success) {
                progressBar.style.width = '100%';
                progressText.textContent = 'Done!';
                processingTitle.textContent = 'Processing complete!';
                processingSub.textContent = 'Loading audio for preview...';

                jobData = data;
                loadResults(data);
            } else {
                showError(data.detail || 'Processing failed');
            }
        } else {
            let msg = 'Upload failed';
            try {
                const err = JSON.parse(xhr.responseText);
                msg = err.detail || msg;
            } catch (e) {}
            showError(msg);
        }
    });

    xhr.addEventListener('error', () => showError('Network error. Is the server running?'));

    xhr.open('POST', '/upload');
    xhr.send(formData);

    // Simulate processing progress after upload
    let simulatedProgress = 50;
    const progressInterval = setInterval(() => {
        if (simulatedProgress < 90) {
            simulatedProgress += Math.random() * 5;
            progressBar.style.width = Math.min(simulatedProgress, 90) + '%';
            progressText.textContent = 'Removing noise with AI...';
            processingTitle.textContent = 'Processing your audio...';
            processingSub.textContent = 'DeepFilterNet is removing background noise';
        }
        if (xhr.readyState === 4) {
            clearInterval(progressInterval);
        }
    }, 500);
}

function showError(msg) {
    alert('Error: ' + msg);
    showSection('upload');
}

// ---- Results ----

async function loadResults(data) {
    try {
        if (!audioContext) {
            audioContext = new (window.AudioContext || window.webkitAudioContext)();
        }

        // Load both audio files
        const [origResp, cleanResp] = await Promise.all([
            fetch(data.original_url),
            fetch(data.cleaned_url)
        ]);

        const [origArrayBuf, cleanArrayBuf] = await Promise.all([
            origResp.arrayBuffer(),
            cleanResp.arrayBuffer()
        ]);

        [originalBuffer, cleanedBuffer] = await Promise.all([
            audioContext.decodeAudioData(origArrayBuf),
            audioContext.decodeAudioData(cleanArrayBuf)
        ]);

        document.getElementById('result-filename').textContent = data.original_filename;
        document.getElementById('download-btn').href = data.download_url;

        // Set total time
        const dur = getCurrentBuffer().duration;
        document.getElementById('total-time').textContent = formatTime(dur);
        document.getElementById('current-time').textContent = '0:00';

        // Draw initial waveform
        drawWaveform(getCurrentBuffer());

        showSection('results');
    } catch (err) {
        console.error('Error loading audio:', err);
        showError('Failed to load audio preview. The file was processed — try downloading it.');
    }
}

function getCurrentBuffer() {
    return currentTab === 'original' ? originalBuffer : cleanedBuffer;
}

// ---- Waveform Drawing ----

function drawWaveform(buffer, progress = 0) {
    const canvas = document.getElementById('waveform-canvas');
    const ctx = canvas.getContext('2d');
    const dpr = window.devicePixelRatio || 1;

    canvas.width = canvas.clientWidth * dpr;
    canvas.height = canvas.clientHeight * dpr;
    ctx.scale(dpr, dpr);

    const width = canvas.clientWidth;
    const height = canvas.clientHeight;
    const channelData = buffer.getChannelData(0);
    const step = Math.ceil(channelData.length / width);
    const midY = height / 2;

    ctx.clearRect(0, 0, width, height);

    // Draw center line
    ctx.strokeStyle = 'rgba(255, 255, 255, 0.04)';
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(0, midY);
    ctx.lineTo(width, midY);
    ctx.stroke();

    const progressX = progress * width;
    const color = currentTab === 'original' ? '#f59e0b' : '#06d6a0';
    const colorDim = currentTab === 'original' ? 'rgba(245, 158, 11, 0.3)' : 'rgba(6, 214, 160, 0.3)';

    for (let i = 0; i < width; i++) {
        let min = 1.0;
        let max = -1.0;

        for (let j = 0; j < step; j++) {
            const idx = i * step + j;
            if (idx < channelData.length) {
                const val = channelData[idx];
                if (val < min) min = val;
                if (val > max) max = val;
            }
        }

        const barTop = midY + min * midY * 0.85;
        const barBottom = midY + max * midY * 0.85;
        const barHeight = Math.max(barBottom - barTop, 1);

        if (i < progressX) {
            ctx.fillStyle = color;
        } else {
            ctx.fillStyle = colorDim;
        }

        ctx.fillRect(i, barTop, 1, barHeight);
    }

    // Draw playhead
    if (progress > 0 && progress < 1) {
        ctx.strokeStyle = color;
        ctx.lineWidth = 2;
        ctx.beginPath();
        ctx.moveTo(progressX, 0);
        ctx.lineTo(progressX, height);
        ctx.stroke();

        // Glow on playhead
        ctx.shadowColor = color;
        ctx.shadowBlur = 8;
        ctx.stroke();
        ctx.shadowBlur = 0;
    }
}

// ---- Audio Tabs ----

document.getElementById('tab-original').addEventListener('click', () => switchTab('original'));
document.getElementById('tab-cleaned').addEventListener('click', () => switchTab('cleaned'));

function switchTab(tab) {
    currentTab = tab;
    document.querySelectorAll('.tab-btn').forEach(btn => btn.classList.remove('active'));
    document.querySelector(`[data-tab="${tab}"]`).classList.add('active');

    const wasPlaying = isPlaying;
    if (isPlaying) {
        stopAudio();
    }

    const buffer = getCurrentBuffer();
    document.getElementById('total-time').textContent = formatTime(buffer.duration);
    drawWaveform(buffer, pauseOffset / buffer.duration);

    if (wasPlaying) {
        playAudio();
    }
}

// ---- Playback Controls ----

document.getElementById('btn-play').addEventListener('click', togglePlay);
document.getElementById('btn-rewind').addEventListener('click', () => seek(-5));
document.getElementById('btn-forward').addEventListener('click', () => seek(5));

// Click on waveform to seek
document.getElementById('waveform-canvas').addEventListener('click', (e) => {
    const rect = e.target.getBoundingClientRect();
    const ratio = (e.clientX - rect.left) / rect.width;
    const buffer = getCurrentBuffer();
    pauseOffset = ratio * buffer.duration;

    if (isPlaying) {
        stopAudio();
        playAudio();
    } else {
        document.getElementById('current-time').textContent = formatTime(pauseOffset);
        drawWaveform(buffer, ratio);
    }
});

function togglePlay() {
    if (isPlaying) {
        stopAudio();
    } else {
        playAudio();
    }
}

function playAudio() {
    if (!audioContext || !getCurrentBuffer()) return;

    if (audioContext.state === 'suspended') {
        audioContext.resume();
    }

    currentSource = audioContext.createBufferSource();
    currentSource.buffer = getCurrentBuffer();
    currentSource.connect(audioContext.destination);

    startTime = audioContext.currentTime - pauseOffset;
    currentSource.start(0, pauseOffset);
    isPlaying = true;

    updatePlayIcon();
    updatePlayback();

    currentSource.onended = () => {
        if (isPlaying) {
            isPlaying = false;
            pauseOffset = 0;
            updatePlayIcon();
            cancelAnimationFrame(animationFrame);
            document.getElementById('current-time').textContent = '0:00';
            drawWaveform(getCurrentBuffer(), 0);
        }
    };
}

function stopAudio() {
    if (currentSource) {
        currentSource.onended = null;
        currentSource.stop();
        currentSource = null;
    }
    pauseOffset = audioContext.currentTime - startTime;
    isPlaying = false;
    updatePlayIcon();
    cancelAnimationFrame(animationFrame);
}

function seek(seconds) {
    const buffer = getCurrentBuffer();
    const newOffset = Math.max(0, Math.min(pauseOffset + seconds, buffer.duration));
    pauseOffset = newOffset;

    if (isPlaying) {
        stopAudio();
        playAudio();
    } else {
        document.getElementById('current-time').textContent = formatTime(pauseOffset);
        drawWaveform(buffer, pauseOffset / buffer.duration);
    }
}

function updatePlayback() {
    if (!isPlaying) return;

    const elapsed = audioContext.currentTime - startTime;
    const buffer = getCurrentBuffer();
    const duration = buffer.duration;
    const progress = Math.min(elapsed / duration, 1);

    document.getElementById('current-time').textContent = formatTime(elapsed);
    drawWaveform(buffer, progress);

    pauseOffset = elapsed;
    animationFrame = requestAnimationFrame(updatePlayback);
}

function updatePlayIcon() {
    document.getElementById('icon-play').classList.toggle('hidden', isPlaying);
    document.getElementById('icon-pause').classList.toggle('hidden', !isPlaying);
}

// ---- New File Button ----

document.getElementById('btn-new-file').addEventListener('click', () => {
    stopAudio();
    pauseOffset = 0;
    originalBuffer = null;
    cleanedBuffer = null;
    jobData = null;
    currentTab = 'original';
    fileInput.value = '';
    progressBar.style.width = '0%';
    document.querySelectorAll('.tab-btn').forEach(btn => btn.classList.remove('active'));
    document.getElementById('tab-original').classList.add('active');
    showSection('upload');
});

// ---- Utilities ----

function showSection(section) {
    uploadSection.classList.toggle('hidden', section !== 'upload');
    processingSection.classList.toggle('hidden', section !== 'processing');
    resultsSection.classList.toggle('hidden', section !== 'results');
}

function formatTime(secs) {
    const m = Math.floor(secs / 60);
    const s = Math.floor(secs % 60);
    return `${m}:${s.toString().padStart(2, '0')}`;
}
