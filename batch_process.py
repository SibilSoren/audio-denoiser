import os
import argparse
from pathlib import Path
from tqdm import tqdm

# Add FFmpeg to PATH so pydub can find it
os.environ["PATH"] += os.pathsep + r"C:\Users\Soren\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-8.1-full_build\bin"

# Import our processing functions
from main import convert_to_wav, convert_from_wav, run_deepfilter, ALLOWED_EXTENSIONS

def process_file(input_path: Path, output_dir: Path):
    """Process a single audio file."""
    ext = input_path.suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        print(f"Skipping {input_path.name} (unsupported format)")
        return False

    temp_dir = output_dir / "temp_processing"
    temp_dir.mkdir(exist_ok=True)
    
    try:
        # 1. Convert to WAV if needed
        if ext == ".wav":
            wav_path = input_path
        else:
            wav_path = temp_dir / f"temp_{input_path.stem}.wav"
            convert_to_wav(input_path, wav_path)

        # 2. Run DeepFilterNet
        cleaned_wav = run_deepfilter(wav_path, temp_dir)

        # 3. Convert back to original format
        if ext == ".wav":
            final_output = output_dir / f"cleaned_{input_path.name}"
            import shutil
            shutil.copy2(cleaned_wav, final_output)
        else:
            final_output = output_dir / f"cleaned_{input_path.stem}{ext}"
            convert_from_wav(cleaned_wav, final_output, ext)
            
        return True
        
    except Exception as e:
        print(f"\nError processing {input_path.name}: {str(e)}")
        return False
        
    finally:
        # Clean up temp files for this run
        if temp_dir.exists():
            import shutil
            shutil.rmtree(temp_dir, ignore_errors=True)


def main():
    parser = argparse.ArgumentParser(description="Batch remove background noise from audio files.")
    parser.add_argument("--input", "-i", type=str, required=True, help="Input folder containing audio files")
    parser.add_argument("--output", "-o", type=str, required=True, help="Output folder for cleaned files")
    
    args = parser.parse_args()
    
    input_dir = Path(args.input)
    output_dir = Path(args.output)
    
    if not input_dir.exists() or not input_dir.is_dir():
        print(f"Error: Input directory '{input_dir}' does not exist.")
        return
        
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Find all supported audio files
    audio_files = []
    for file_path in input_dir.iterdir():
        if file_path.is_file() and file_path.suffix.lower() in ALLOWED_EXTENSIONS:
            audio_files.append(file_path)
            
    if not audio_files:
        print(f"No supported audio files found in '{input_dir}'.")
        print(f"Supported formats: {', '.join(sorted(ALLOWED_EXTENSIONS))}")
        return
        
    print(f"\n🎙️ Found {len(audio_files)} audio files. Starting batch processing...\n")
    
    success_count = 0
    
    # Process files with a progress bar
    for file_path in tqdm(audio_files, desc="Overall Progress"):
        tqdm.write(f"\nProcessing: {file_path.name}")
        if process_file(file_path, output_dir):
            success_count += 1
            tqdm.write(f"✓ Cleaned: {file_path.name}")
        else:
            tqdm.write(f"✗ Failed: {file_path.name}")
            
    print(f"\n✨ Done! Successfully cleaned {success_count}/{len(audio_files)} files.")
    print(f"📂 Check the output folder: {output_dir.absolute()}\n")


if __name__ == "__main__":
    main()
