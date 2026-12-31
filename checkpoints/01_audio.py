"""Pass a YouTube URL as the first argument to use your own source."""
import sys
from pathlib import Path
from moviepy.editor import VideoFileClip
from downloader import download_video

folder = Path("projects/classroom")
folder.mkdir(parents=True, exist_ok=True)
video = Path("checkpoints/sample/source.mp4")
if len(sys.argv) > 1:
    video = download_video(sys.argv[1], "class-video", folder)

with VideoFileClip(str(video)) as clip:
    clip.audio.write_audiofile(str(folder / "speech.mp3"), fps=16000)
print(folder / "speech.mp3")
