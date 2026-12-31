"""Podcast audio synthesis using Replicate's Gemini TTS model."""

import io
import re
from pathlib import Path

import numpy as np
import replicate
import soundfile as sf

from config import settings



_MAX_CHUNK_CHARS = 250


def split_into_chunks(text: str) -> list[str]:
    """Preserve punctuation, breaking long sentences at spaces where possible."""
    chunks = []
    remaining = text.strip()
    while len(remaining) > _MAX_CHUNK_CHARS:
        prefix = remaining[:_MAX_CHUNK_CHARS]
        stops = list(re.finditer(r"[.!?…](?=\s)", prefix))
        cut = stops[-1].end() if stops else prefix.rfind(" ")
        if cut <= 0:
            cut = _MAX_CHUNK_CHARS
        chunks.append(remaining[:cut].strip())
        remaining = remaining[cut:].lstrip()
    if remaining:
        chunks.append(remaining)
    return chunks


def speak(text, voice, language, prompt=None):
    if not settings.REPLICATE_API_TOKEN:
        raise ValueError("Set REPLICATE_API_TOKEN in .env for live speech.")
    output = replicate.run(settings.TTS_MODEL, input={
        "text": text, "voice": voice, "language_code": language,
        "prompt": prompt or settings.TTS_PROMPT,
    })
    return sf.read(io.BytesIO(output.read()))


def join_audio(clips, output_path):
    segments = []
    rate = None
    for audio, sample_rate in clips:
        if rate is not None and sample_rate != rate:
            raise ValueError("Clips must have matching sample rates.")
        rate = sample_rate
        segments.append(audio.mean(axis=1) if audio.ndim == 2 else audio)
    if not segments:
        raise ValueError("No speech to synthesize.")
    dest = Path(output_path)
    dest.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(dest), np.concatenate(segments), rate)
    return dest


def render_dialogue(turns, output_path, language="en", first="Kore", second="Puck"):
    if first == second:
        raise ValueError("Choose two different voices.")
    voices = {"Maya": first, "Dan": second}
    locale = {"he": "he-IL", "en": "en-US"}[language]
    clips = (speak(chunk, voices[turn.host], locale)
             for turn in turns for chunk in split_into_chunks(turn.text))
    return join_audio(clips, output_path)


def synthesize_podcast(
    script_text: str,
    output_path: str | Path,
    voice_name: str | None = None,
    prompt: str | None = None,
    language_code: str | None = None,
) -> Path:
    """Splits script into chunks, synthesizes each via Replicate, then concatenates into one WAV."""
    clips = (speak(chunk, voice_name or settings.TTS_VOICE, language_code or settings.TTS_LANGUAGE, prompt)
             for chunk in split_into_chunks(script_text))
    return join_audio(clips, output_path)
