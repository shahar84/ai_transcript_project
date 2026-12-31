import json
import runpy
import sys
from pathlib import Path
from unittest.mock import Mock

import numpy as np
import pytest
import soundfile as sf
from typer.testing import CliRunner

import dialogue
import tts
from cli import app
from config import settings

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "checkpoints/sample"


def sample():
    return dialogue.Dialogue.model_validate_json((SAMPLE / "script.json").read_text())


@pytest.mark.parametrize("text", ["", "Hello.", "Why? Really!", "א" * 600, "Yes. " * 100])
def test_chunking(text):
    chunks = tts.split_into_chunks(text)
    assert all(0 < len(chunk) <= 250 for chunk in chunks)
    assert "".join(chunks).replace(" ", "") == text.replace(" ", "")


@pytest.mark.parametrize("field,value", [("sources", ["s99"]), ("host", "Dan"), ("text", "s1 Hello")])
def test_bad_turn(field, value):
    draft = sample()
    setattr(draft.turns[0], field, value)
    with pytest.raises(ValueError):
        dialogue.validate(draft, ["s1"], "en")


def test_retry(monkeypatch):
    client = Mock()
    monkeypatch.setattr(dialogue, "OpenAI", lambda **kw: client)
    monkeypatch.setattr(settings, "OPENAI_API_KEY", "fake")
    bad = sample()
    bad.turns[1].host = "Maya"
    parse = client.chat.completions.parse
    parse.side_effect = [Mock(choices=[Mock(message=Mock(parsed=d))]) for d in [bad, sample()]]
    assert dialogue.write_dialogue({"s1": "Example"}, "Why?", seconds=24) == sample()
    assert parse.call_count == 2


def test_hebrew_episode(projects_dir, monkeypatch):
    runner = CliRunner()
    runner.invoke(app, ["create", "course"])
    folder = projects_dir / "course"
    (folder / "transcripts/a.txt").write_text("היי", encoding="utf8")
    draft = sample()
    for turn in draft.turns:
        turn.text = "שלום לכולם"
    monkeypatch.setattr(settings, "OPENAI_API_KEY", "fake")
    monkeypatch.setattr(settings, "TTS_VOICE", "Kore")
    monkeypatch.setattr("cli.write_dialogue", lambda *args: draft)
    args = ["script", "course", "--question", "מה קרה?", "--language", "he", "--episode", "one"]
    assert runner.invoke(app, args).exit_code == 0
    assert runner.invoke(app, args).exit_code != 0
    dest = folder / "podcast/one"
    assert json.loads((dest / "script.json").read_text(encoding="utf8"))["language"] == "he"
    speak = Mock(return_value=(np.ones(800) * .1, 16000))
    monkeypatch.setattr(tts, "speak", speak)
    assert runner.invoke(app, ["podcast", "course", "--episode", "one"]).exit_code == 0
    assert [call.args[1:] for call in speak.call_args_list] == [("Kore", "he-IL"), ("Puck", "he-IL")] * 2
    assert sf.info(dest / "episode.wav").frames == 3200


@pytest.mark.parametrize("stage", ["01", "02", "03", "04", "05"])
def test_join_midway(stage, tmp_path, monkeypatch):
    import shutil
    shutil.copytree(SAMPLE, tmp_path / "checkpoints/sample")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "argv", ["lesson.py"])
    monkeypatch.setattr("replicate.run", Mock(side_effect=AssertionError))
    monkeypatch.setattr(dialogue, "OpenAI", Mock(side_effect=AssertionError))
    runpy.run_path(str(next((ROOT / "checkpoints").glob(stage + "_*.py"))))
    if stage == "05":
        audio, rate = sf.read("projects/classroom/podcast/demo/episode.wav")
        assert len(audio) > 10 * rate and np.max(abs(audio)) > .05
