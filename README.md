# 🎙️ Audio Denoiser

A local web app that removes background noise from audio recordings using **DeepFilterNet** AI model, producing studio-quality cleaned audio.

**100% local • Zero cloud • Free forever**

## Quick Start

### Prerequisites
- Python 3.11+
- FFmpeg

### Install & Run

```bash
# Install dependencies
pip install -r requirements.txt

# Start the server
python main.py
```

Then open **http://localhost:8000** in your browser.

## Usage - Web App

1. Drag & drop your audio file (MP3, WAV, M4A, OGG, FLAC, etc.)
2. Wait for DeepFilterNet to process (takes ~10-30 seconds)
3. Compare before/after audio with the built-in player
4. Download your cleaned audio

## Usage - Batch Processing

If you have multiple audio files to clean, you can use the batch processing script to process an entire folder at once:

1. Put all your noisy audio files into an input directory (e.g. `input_audio/`)
2. Create an empty output directory (e.g. `output_audio/`)
3. Run the script:

```bash
python batch_process.py -i input_audio -o output_audio
```

The script will automatically detect all supported audio files, clean them with DeepFilterNet, and save them to the output folder with a `cleaned_` prefix.

## Tech Stack

| Component | Technology |
|-----------|-----------|
| AI Model | DeepFilterNet |
| Backend | Python + FastAPI |
| Frontend | HTML/CSS/JS |
| Audio | FFmpeg + pydub |
