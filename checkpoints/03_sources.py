"""Give the evidence a stable name before asking a question."""
from pathlib import Path

path = Path("projects/classroom/transcripts/lesson.txt")
if not path.exists():
    path = Path("checkpoints/sample/source.txt")

sources = {"s1": path.read_text(encoding="utf8")}
question = "What helped students remember words?"
print(question)
for key, text in sources.items():
    print(key, path.name, text)
