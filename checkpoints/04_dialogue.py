"""Use --live to ask OpenAI for a fresh script from checkpoint 02."""
import sys
from pathlib import Path
from dialogue import Dialogue, save_dialogue, validate, write_dialogue

sample = Path("checkpoints/sample")
path = Path("projects/classroom/transcripts/lesson.txt")
live = "--live" in sys.argv
if not live or not path.exists():
    path = sample / "source.txt"

question = "What helped students remember words?"
sources = {"s1": path.read_text(encoding="utf8")}
if live:
    script = write_dialogue(sources, question, "en", 30)
else:
    print("Reading a saved sample dialogue.")
    script = Dialogue.model_validate_json((sample / "script.json").read_text(encoding="utf8"))

validate(script, sources, "en")
for turn in script.turns:
    print(turn.host, turn.text, turn.sources)
folder = Path("projects/classroom/podcast") / ("live" if live else "demo")
save_dialogue(folder, script, question, "en", sources, {"s1": path.name})
