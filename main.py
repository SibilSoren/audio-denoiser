import os
import uuid
import shutil
import traceback
from pathlib import Path
from contextlib import asynccontextmanager

# Add FFmpeg to PATH so pydub can find it even if terminal PATH is stale
os.environ["PATH"] += os.pathsep + r"C:\Users\Soren\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-8.1-full_build\bin"

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
import uvicorn

BASE_DIR = Path(__file__).parent
UPLOAD_DIR = BASE_DIR / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)


@asynccontextmanager
async def lifespan(app):
    # Startup
    UPLOAD_DIR.mkdir(exist_ok=True)
    yield
    # Shutdown: clean up uploaded files
    if UPLOAD_DIR.exists():
        shutil.rmtree(UPLOAD_DIR)
        UPLOAD_DIR.mkdir(exist_ok=True)


app = FastAPI(title="Audio Denoiser", lifespan=lifespan)

ALLOWED_EXTENSIONS = {".mp3", ".wav", ".m4a", ".ogg", ".flac", ".webm", ".aac", ".wma"}


def convert_to_wav(input_path: Path, output_path: Path):
    """Convert any audio format to WAV using pydub + ffmpeg."""
    from pydub import AudioSegment

    ext = input_path.suffix.lower().lstrip(".")
    if ext == "m4a":
        ext = "m4a"
    audio = AudioSegment.from_file(str(input_path), format=ext)
    audio = audio.set_channels(1).set_frame_rate(48000)
    audio.export(str(output_path), format="wav")


def convert_from_wav(wav_path: Path, output_path: Path, target_format: str):
    """Convert WAV back to the target format."""
    from pydub import AudioSegment

    audio = AudioSegment.from_wav(str(wav_path))
    fmt = target_format.lstrip(".")
    if fmt == "m4a":
        audio.export(str(output_path), format="ipod")
    else:
        audio.export(str(output_path), format=fmt)


def run_deepfilter(input_wav: Path, output_dir: Path) -> Path:
    """Run DeepFilterNet on a WAV file and return the path to the cleaned file."""
    from df.enhance import enhance, init_df, load_audio, save_audio

    model, df_state, _ = init_df()
    audio, _ = load_audio(str(input_wav), sr=df_state.sr())
    enhanced = enhance(model, df_state, audio)
    output_path = output_dir / f"cleaned_{input_wav.name}"
    save_audio(str(output_path), enhanced, df_state.sr())
    return output_path


# Serve static files
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")


@app.get("/")
async def serve_frontend():
    return FileResponse(str(BASE_DIR / "static" / "index.html"))


@app.post("/upload")
async def upload_audio(file: UploadFile = File(...)):
    # Validate file extension
    ext = Path(file.filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file format '{ext}'. Supported: {', '.join(sorted(ALLOWED_EXTENSIONS))}"
        )

    # Create a unique job directory
    job_id = str(uuid.uuid4())[:8]
    job_dir = UPLOAD_DIR / job_id
    job_dir.mkdir(parents=True, exist_ok=True)

    try:
        # Save uploaded file
        original_path = job_dir / f"original{ext}"
        with open(original_path, "wb") as f:
            content = await file.read()
            f.write(content)

        # Convert to WAV if needed
        if ext == ".wav":
            wav_path = original_path
        else:
            wav_path = job_dir / "original.wav"
            convert_to_wav(original_path, wav_path)

        # Run DeepFilterNet
        cleaned_wav = run_deepfilter(wav_path, job_dir)

        # Convert back to original format if needed
        if ext == ".wav":
            cleaned_output = cleaned_wav
        else:
            cleaned_output = job_dir / f"cleaned{ext}"
            convert_from_wav(cleaned_wav, cleaned_output, ext)

        # Also keep the original WAV for frontend playback (if original wasn't WAV)
        original_wav_for_playback = wav_path

        return JSONResponse({
            "success": True,
            "job_id": job_id,
            "original_filename": file.filename,
            "original_url": f"/download/{job_id}/original",
            "cleaned_url": f"/download/{job_id}/cleaned",
            "download_url": f"/download/{job_id}/cleaned_download",
        })

    except Exception as e:
        # Log the full traceback for debugging
        print(f"\n❌ Processing failed for file: {file.filename}")
        traceback.print_exc()
        # Clean up on error (ignore errors if files are locked)
        try:
            if job_dir.exists():
                shutil.rmtree(job_dir, ignore_errors=True)
        except Exception:
            pass
        raise HTTPException(status_code=500, detail=f"Processing failed: {str(e)}")


@app.get("/download/{job_id}/{file_type}")
async def download_file(job_id: str, file_type: str):
    job_dir = UPLOAD_DIR / job_id
    if not job_dir.exists():
        raise HTTPException(status_code=404, detail="Job not found")

    if file_type == "original":
        # Return original WAV for playback
        candidates = list(job_dir.glob("original.wav")) + list(job_dir.glob("original.*"))
        wav_candidates = [c for c in candidates if c.suffix == ".wav"]
        if wav_candidates:
            return FileResponse(str(wav_candidates[0]), media_type="audio/wav")
        elif candidates:
            return FileResponse(str(candidates[0]))
        raise HTTPException(status_code=404, detail="Original file not found")

    elif file_type == "cleaned":
        # Return cleaned WAV for playback
        candidates = list(job_dir.glob("cleaned_*.wav")) + list(job_dir.glob("cleaned_original.wav"))
        if candidates:
            return FileResponse(str(candidates[0]), media_type="audio/wav")
        raise HTTPException(status_code=404, detail="Cleaned file not found")

    elif file_type == "cleaned_download":
        # Return cleaned file in original format for download
        candidates = [f for f in job_dir.iterdir() if f.name.startswith("cleaned") and not f.name.startswith("cleaned_original")]
        if not candidates:
            candidates = list(job_dir.glob("cleaned_*"))
        if candidates:
            file_path = candidates[0]
            return FileResponse(
                str(file_path),
                media_type="application/octet-stream",
                filename=f"cleaned_{file_path.name}"
            )
        raise HTTPException(status_code=404, detail="Cleaned file not found")

    raise HTTPException(status_code=400, detail="Invalid file type")



if __name__ == "__main__":
    print("\n🎙️  Audio Denoiser is starting...")
    print("   Open http://localhost:8000 in your browser\n")
    uvicorn.run(app, host="0.0.0.0", port=8000)
