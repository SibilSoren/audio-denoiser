import os
from pathlib import Path

# Add FFmpeg to PATH so pydub can find it
os.environ["PATH"] += os.pathsep + r"C:\Users\Soren\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-8.1-full_build\bin"

from main import convert_to_wav, convert_from_wav, run_deepfilter

def test():
    input_file = Path(r"C:\Users\Soren\OneDrive\Documents\FunSideProjects\Saturday at 12-41 pm.mp3")
    test_dir = Path("test_output")
    test_dir.mkdir(exist_ok=True)
    
    wav_path = test_dir / "original.wav"
    
    print("1. Converting MP3 to WAV...")
    convert_to_wav(input_file, wav_path)
    print(f"   Success! WAV created at {wav_path}")
    
    print("\n2. Running DeepFilterNet...")
    cleaned_wav = run_deepfilter(wav_path, test_dir)
    print(f"   Success! Cleaned WAV created at {cleaned_wav}")
    
    print("\n3. Converting back to MP3...")
    final_output = test_dir / "cleaned.mp3"
    convert_from_wav(cleaned_wav, final_output, "mp3")
    print(f"   Success! Final MP3 created at {final_output}")
    
    print("\n✅ All processing steps completed successfully!")

if __name__ == "__main__":
    test()
