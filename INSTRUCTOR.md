# Sunday run sheet · 210 minutes + 30 optional

**Finish line** — Each pair can play a conversation and point to the transcript behind one spoken claim. Keep [the student lab](WORKSHOP.md) open beside a blank `lesson.py`. Reveal a numbered solution only after students have typed their version.

## Before the room fills

- Distribute the repository ZIP and ask students to complete the setup in the lab. Installation needs internet. Bring the ZIP and the rendered WAV separately.
- Run the six numbered files in order without flags. Play the resulting WAV through the room speakers. Keep the sample MP4 open as a backup.
- With your own keys, rehearse the three paid calls below once. Check credit, model access and latency on the classroom network. Use the included video first. Try your chosen short YouTube URL separately.
- Close your environment file. Enlarge the terminal and show the projects directory. Assign one driver and one reviewer per pair. Switch at the break.

```sh
uv run checkpoints/01_audio.py
uv run checkpoints/02_transcribe.py --live
uv run checkpoints/04_dialogue.py --live
uv run checkpoints/05_voices.py --live
```

The live output is `projects/classroom/podcast/live/episode.wav`. Classroom checkpoints reuse their paths. Save anything you want to keep before rerunning. Use the named CLI episodes for student projects.

## Live coding clock

| Elapsed | Type together | Pause and check |
|---|---|---|
| 00:00–00:15 | Play the 18-second episode. Draw video → audio → text → turns → speech. | Which stages require a model? Explain that we are reconstructing observable behavior. |
| 00:15–00:35 | Start a blank file, import Path and create a folder. Run 00. | Everyone sees a nonzero byte count. Pair anyone stuck installing. |
| 00:35–01:00 | Round 1. Extract the sample first. Then type a yt-dlp download using downloader.py as reference. | Listen for “four” and “seven”. Stop debugging YouTube after two minutes. |
| 01:00–01:25 | Round 2. Open bytes, call Whisper once on screen, inspect keys, write text and JSON. | Compare the numbers with the recording. Run 02 without flags to catch up. |
| 01:25–01:40 | Break | Switch drivers. Keep the sample transcript visible. |
| 01:40–02:10 | Round 3. Ask a question, write a one-paragraph prompt, try the monologue baseline below. | Ask about ages. Find the evidence or mark the claim unknown. |
| 02:10–02:40 | Round 4. Type the Turn and Dialogue classes, parse a draft, test alternation and citations. | Deliberately cite s99. Run 04 to recover. Compare script.md and sources.md. |
| 02:40–03:10 | Round 5. Join recorded clips, then replace playback with voice routing. | Listen for changing speakers. Never send labels or citation IDs to speech. |
| 03:10–03:30 | Each pair changes one question, tests a claim and plays a clip. | Without keys, edit a line, read it aloud and reorder recorded turns. Explain the difference. |
| 03:30–04:00 | Optional. Try Hebrew, compare a second source, listen to two pairs and discuss costs. | Ask what a citation can and cannot prove. |

## Lines to build on the projector

These are live extensions to the lab. Keep the sample path available. Each provider call uses real credit. Run paid code once, then load the saved output while editing subsequent stages.

**One paragraph.** Keep the `sources` and `question` from round 3. Compare the raw response with the output students need for voice routing.

```python
from openai import OpenAI
from config import settings
client = OpenAI(api_key=settings.OPENAI_API_KEY)
messages = [
    {"role": "system", "content": "Answer in one paragraph using only the source. Say when evidence is missing."},
    {"role": "user", "content": f"{question}\nSource s1: {sources['s1']}"},
]
print(client.chat.completions.create(model="gpt-4o-mini", messages=messages).choices[0].message.content)
```

**Two hosts.** Replace the print call. Type the schema before showing the full implementation in [dialogue.py](dialogue.py). The complete writer adds length checks and one retry. This is the part adapted from [Podcast Creator](https://github.com/shahar84/podcast-creator/blob/main/helpers/writing.py).

```python
from typing import Literal
from pydantic import BaseModel
from dialogue import validate

class Turn(BaseModel):
    host: Literal["Maya", "Dan"]
    text: str
    sources: list[str]

class Dialogue(BaseModel):
    turns: list[Turn]

messages[0]["content"] = (
    "Use only s1. Write four short turns in English. Maya starts, then alternate. "
    "Cite s1 in sources for every turn. Keep speaker labels and IDs out of text."
)
answer = client.chat.completions.parse(model="gpt-4o-mini", messages=messages, response_format=Dialogue)
draft = answer.choices[0].message.parsed
if draft is None:
    raise ValueError("Use the sample dialogue for this round.")
validate(draft, sources, "en")
print(draft.model_dump_json(indent=2))
```

**Route speech.** Keep the validated draft from round 4. Have students predict how many requests this loop will make. Show [tts.py](tts.py) for the underlying Replicate call and audio decoding.

```python
from tts import join_audio, speak, split_into_chunks
voices = {"Maya": "Kore", "Dan": "Puck"}
clips = []
for turn in draft.turns:
    for chunk in split_into_chunks(turn.text):
        clips.append(speak(chunk, voices[turn.host], "en-US"))
join_audio(clips, "practice.wav")
```

## Recovery decisions

| Symptom | Action |
|---|---|
| Python or package problems | Use Python 3.12 with the locked install. Pair with a working laptop while it finishes. |
| Download blocked or FFmpeg unavailable | Use 01 with no URL. If extraction fails, switch to 02 without flags. |
| Missing token, quota error, stalled request | Stop the call. Run the corresponding checkpoint without flags. |
| Bad script or failed validation | Open the bundled JSON. Check alternating names, language and source IDs. Use 04 offline. |
| Audio generation slow at 03:00 | Switch to 05 without flags. It works even if all previous stages were skipped. |
| Only 15 minutes left | Skip live generation. Assemble the clips, audit one number, then play the finale. |
