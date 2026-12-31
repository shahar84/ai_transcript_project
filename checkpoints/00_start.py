"""Copy this to lesson.py in the repo root. Add one small experiment at a time."""
from pathlib import Path

sample = Path("checkpoints/sample")
folder = Path("projects/classroom")
folder.mkdir(parents=True, exist_ok=True)
print("Source video:", (sample / "source.mp4").stat().st_size, "bytes")
