"""
MP4 → Denoised MP3 Pipeline

Reads all MP4 files from input_mp4/, extracts audio, converts to MP3,
denoises using DeepFilterNet, and saves cleaned MP3s to output/.

Usage:
    python mp4_to_clean_mp3.py
    python mp4_to_clean_mp3.py -i my_videos -o my_output
"""

import argparse
import shutil
from pathlib import Path

from tqdm import tqdm
from pydub import AudioSegment

import compat  # noqa: F401 — patches torchaudio for DeepFilterNet compatibility
from main import run_deepfilter

BASE_DIR = Path(__file__).parent
DEFAULT_INPUT = BASE_DIR / "input_mp4"
DEFAULT_OUTPUT = BASE_DIR / "output"


def convert_mp4_to_mp3(mp4_path: Path, mp3_path: Path) -> None:
    """Extract audio from MP4 and save as MP3."""
    audio = AudioSegment.from_file(str(mp4_path), format="mp4")
    audio.export(str(mp3_path), format="mp3", bitrate="192k")


def convert_wav_to_mp3(wav_path: Path, mp3_path: Path) -> None:
    """Convert a WAV file to MP3."""
    audio = AudioSegment.from_wav(str(wav_path))
    audio.export(str(mp3_path), format="mp3", bitrate="192k")


def process_mp4(mp4_path: Path, output_dir: Path, temp_dir: Path) -> bool:
    """Process a single MP4 file: extract audio → denoise → save MP3."""
    try:
        stem = mp4_path.stem

        # Step 1: MP4 → WAV (DeepFilterNet requires 48kHz mono WAV)
        tqdm.write(f"  [1/3] Extracting audio from {mp4_path.name}...")
        raw_wav = temp_dir / f"{stem}_raw.wav"
        audio = AudioSegment.from_file(str(mp4_path), format="mp4")
        audio = audio.set_channels(1).set_frame_rate(48000)
        audio.export(str(raw_wav), format="wav")

        # Step 2: Denoise with DeepFilterNet
        tqdm.write(f"  [2/3] Denoising with DeepFilterNet...")
        cleaned_wav = run_deepfilter(raw_wav, temp_dir)

        # Step 3: Convert cleaned WAV to MP3
        tqdm.write(f"  [3/3] Saving cleaned MP3...")
        final_mp3 = output_dir / f"cleaned_{stem}.mp3"
        convert_wav_to_mp3(cleaned_wav, final_mp3)

        tqdm.write(f"  ✅ Done → {final_mp3.name}")
        return True

    except Exception as e:
        tqdm.write(f"  ❌ Error processing {mp4_path.name}: {e}")
        return False


def main():
    parser = argparse.ArgumentParser(
        description="Convert MP4 videos to denoised MP3 audio files."
    )
    parser.add_argument(
        "-i", "--input",
        type=str,
        default=str(DEFAULT_INPUT),
        help=f"Input folder with MP4 files (default: {DEFAULT_INPUT})",
    )
    parser.add_argument(
        "-o", "--output",
        type=str,
        default=str(DEFAULT_OUTPUT),
        help=f"Output folder for cleaned MP3s (default: {DEFAULT_OUTPUT})",
    )
    args = parser.parse_args()

    input_dir = Path(args.input)
    output_dir = Path(args.output)

    # Create directories if they don't exist
    input_dir.mkdir(parents=True, exist_ok=True)
    output_dir.mkdir(parents=True, exist_ok=True)

    # Find all MP4 files
    mp4_files = sorted(input_dir.glob("*.mp4"))
    if not mp4_files:
        print(f"\n📂 No MP4 files found in '{input_dir.absolute()}'")
        print(f"   Drop your MP4 files there and run this script again.\n")
        return

    print(f"\n🎬 Found {len(mp4_files)} MP4 file(s) in '{input_dir}'")
    print(f"📂 Output will be saved to '{output_dir}'\n")

    # Temp directory for intermediate files
    temp_dir = output_dir / ".temp_processing"
    temp_dir.mkdir(exist_ok=True)

    success = 0
    for mp4 in tqdm(mp4_files, desc="Processing"):
        tqdm.write(f"\n🎵 {mp4.name}")
        if process_mp4(mp4, output_dir, temp_dir):
            success += 1

    # Clean up temp files
    if temp_dir.exists():
        shutil.rmtree(temp_dir, ignore_errors=True)

    print(f"\n✨ Done! {success}/{len(mp4_files)} files converted and denoised.")
    print(f"📂 Output: {output_dir.absolute()}\n")


if __name__ == "__main__":
    main()
