# From one video to two voices

Work in the repository root. Keep the terminal and an empty file called `lesson.py` side by side. Each round writes a file the next round can read. Save your earlier experiments before replacing the contents of `lesson.py`. The numbered scripts are working answers. You can run any one independently.

## Before class

Install [uv](https://docs.astral.sh/uv/getting-started/installation/) and a code editor. Download the repository and extract the ZIP if necessary. Open the folder containing `pyproject.toml`. Run these commands while you have internet access.

```sh
uv sync --locked --python 3.12
uv run checkpoints/00_start.py
uv run pytest -q
```

Expect a nonzero video size and passing tests. Play [the sample video](checkpoints/sample/source.mp4). It describes a fictional memory experiment. The source and dialogue recordings were synthesized locally with Flite for the exercise.

For live work install [FFmpeg](https://ffmpeg.org/download.html) and copy `.env.template` to `.env` in your editor. Set your own `REPLICATE_API_TOKEN` for transcription and speech and `OPENAI_API_KEY` for writing. Keep the file off the projector and out of Git. These calls can cost money. Use short, shareable material. Audio goes to Replicate, transcripts to OpenAI and spoken lines to Replicate.

## Type along

Run `uv run lesson.py` after each change. Keep the first two lines of the starter available when typing paths. If you fall behind, run the numbered command in that round and start fresh at the next one.

### 1 · Hear the source

Open [01_audio.py](checkpoints/01_audio.py) after trying this. Use MoviePy to open the video inside a context manager, pick the audio track and write an MP3. Compare the file sizes and listen for the numbers.

```python
from pathlib import Path
from moviepy.editor import VideoFileClip

folder = Path("projects/classroom")
folder.mkdir(parents=True, exist_ok=True)
with VideoFileClip("checkpoints/sample/source.mp4") as video:
    print(video.duration)
    video.audio.write_audiofile(str(folder / "speech.mp3"), fps=16000)
```

Catch up with `uv run checkpoints/01_audio.py`. To download your own short clip, pass its quoted YouTube URL as an argument. Use a unique project for each new source in the full CLI below.

### 2 · Turn bytes into words

Start with `result = {"text": Path("checkpoints/sample/source.txt").read_text()}`. Print the dictionary keys. Save the text and JSON using the final line below. For a paid transcription replace the saved result with this call.

```python
from pathlib import Path
import replicate
from config import settings
from main import save_transcription

folder = Path("projects/classroom")
with (folder / "speech.mp3").open("rb") as audio:
    result = replicate.run(settings.TRANSCRIBE_MODEL, input={"audio": audio})
save_transcription(result, "lesson.mp4", folder / "transcripts")
```

Catch up with `uv run checkpoints/02_transcribe.py`. It writes the sample transcript to `projects/classroom/transcripts/lesson.txt` and the matching JSON. Use `--live` to transcribe the actual MP3. Running the sample again replaces the classroom transcript.

### 3 · Ask a question

Read the text into a dictionary with one key, `s1`. Ask “What helped students remember words?” Then ask “How old were the students?” Which can the source answer? Underline the sentence that supports each claim.

```python
from pathlib import Path
path = Path("projects/classroom/transcripts/lesson.txt")
sources = {"s1": path.read_text(encoding="utf8")}
question = "What helped students remember words?"
print(question, sources)
```

Catch up with `uv run checkpoints/03_sources.py`. It falls back to the sample if the transcript is missing.

### 4 · Write for two speakers

Keep the question and sources. Add the following lines. Inspect [the sample](checkpoints/sample/script.json) before running them. Predict what happens if both hosts speak first.

```python
from dialogue import Dialogue, validate
saved = Path("checkpoints/sample/script.json").read_text(encoding="utf8")
draft = Dialogue.model_validate_json(saved)
validate(draft, sources, "en")
for turn in draft.turns:
    print(turn.host, turn.text, turn.sources)
```

Try setting `draft.turns[1].host = "Maya"` before validation. Fix the error. Try an invented citation. Finally change a number while keeping the same citation. A valid source ID cannot establish that the claim is true.

For live writing replace the saved draft with `from dialogue import write_dialogue` and `draft = write_dialogue(sources, question, "en", 30)`. Read [dialogue.py](dialogue.py) to trace the schema and one corrective retry.

Catch up with `uv run checkpoints/04_dialogue.py`. Inspect `projects/classroom/podcast/demo/script.md` alongside `sources.md`. With `--live`, the script uses the classroom transcript when present and writes to the separate `live` folder. Change the question in your copy for a different topic.

### 5 · Give each host a voice

First assemble the four recorded lines yourself. What happens when you reverse the file order?

```python
from pathlib import Path
import numpy as np
import soundfile as sf

files = sorted(Path("checkpoints/sample").glob("turn-*.mp3"))
clips = [sf.read(file) for file in files]
assert len({rate for audio, rate in clips}) == 1
sf.write("practice.wav", np.concatenate([audio for audio, rate in clips]), clips[0][1])
```

Catch up with `uv run checkpoints/05_voices.py`. Play `projects/classroom/podcast/demo/episode.wav`. This replays fixed recordings regardless of script edits. To generate new speech run `uv run checkpoints/05_voices.py --live`. It reads the live English script from round 4 or uses the supplied script when missing. Check the input first. Each spoken chunk incurs a separate call. Edit JSON to change speech. Markdown is a review copy.

## Make your own episode

Use a fresh project name. Add one short URL per line with a unique label to `projects/lab/urls.txt`, for example `https://youtu.be/VIDEO_ID interview`. Replace the placeholder with a real ID. Alternatively, skip the download and put a UTF-8 text file in `projects/lab/transcripts/`.

```sh
uv run transcript create lab
# Add your URLs before the next command. Skip run for text files.
uv run transcript run lab
uv run transcript script lab --question "What did we learn?" --language en --duration 30 --episode first
# Review projects/lab/podcast/first/script.json and sources.md
uv run transcript podcast lab --episode first --voice-name Kore --second-voice Puck
```

Play `projects/lab/podcast/first/episode.wav`. Keep the sources and try a second question in Hebrew.

```sh
uv run transcript script lab --question "מה המסקנה המרכזית?" --language he --duration 45 --episode second
uv run transcript podcast lab --episode second
```

Duration is a target in seconds (15–180). The writer reads every transcript in the folder and cites whole files. Keep them short. A new script needs a fresh episode name. Rendering again replaces that episode's WAV. Without `--question` and `--episode`, the original monologue commands still work.
