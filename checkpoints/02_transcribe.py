"""Compare a saved transcript to live speech recognition."""
import sys
from pathlib import Path
from main import save_transcription, transcribe_audio

folder = Path("projects/classroom")
sample = Path("checkpoints/sample")
if "--live" in sys.argv:
    result = transcribe_audio(folder / "speech.mp3")
else:
    print("Loading the sample transcript. No speech API called.")
    result = {"text": (sample / "source.txt").read_text(encoding="utf8")}

print(result["text"])
save_transcription(result, "lesson.mp4", folder / "transcripts")
