"""Join recorded turns locally or synthesize an edited live script."""
import sys
from pathlib import Path
import soundfile as sf
from dialogue import Dialogue, validate
from tts import join_audio, render_dialogue

sample = Path("checkpoints/sample")
live = "--live" in sys.argv
folder = Path("projects/classroom/podcast") / ("live" if live else "demo")
path = folder / "script.json"
if not path.exists():
    path = sample / "script.json"
script = Dialogue.model_validate_json(path.read_text(encoding="utf8"))
validate(script, ["s1"], "en")
output = folder / "episode.wav"
if live:
    render_dialogue(script.turns, output)
else:
    print("Replaying saved audio. Edits require live speech.")
    clips = [sf.read(file) for file in sorted(sample.glob("turn-*.mp3"))]
    join_audio(clips, output)
print(output)
