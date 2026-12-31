import json
import typer
from dialogue import Dialogue, save_dialogue, validate, write_dialogue
from tts import render_dialogue
from pathlib import Path
import project as proj
from downloader import download_video, get_video_title
from main import extract_audio, transcribe_audio, save_transcription
from llm import generate_podcast_script, save_script
from tts import synthesize_podcast
from config import settings

app = typer.Typer()


@app.callback(invoke_without_command=True)
def main(ctx: typer.Context) -> None:
    """AI transcript project CLI."""


@app.command()
def create(name: str):
    """Create a new transcription project."""
    project_dir = proj.create_project(name)
    typer.echo(f"Project '{name}' created at {project_dir}")
    typer.echo(f"Add YouTube URLs to {project_dir / 'urls.txt'}")


@app.command()
def run(name: str):
    """Download and transcribe project videos."""
    project_dir = proj.PROJECTS_DIR / name
    if not project_dir.exists():
        typer.echo(f"Project '{name}' not found.", err=True)
        raise typer.Exit(code=1)

    entries = proj.read_urls(name)
    if not entries:
        typer.echo("No URLs found in urls.txt.")
        return

    total = len(entries)
    processed = 0
    skipped = 0
    errored = 0

    seen = set()
    for i, (url, video_name) in enumerate(entries, 1):
        prefix = f"[{i}/{total}] {url}"
        try:
            video_name = proj.slugify(video_name or get_video_title(url))
            if not video_name or video_name in seen:
                raise ValueError("Give each URL a unique name in urls.txt.")
            seen.add(video_name)
            prefix = f"[{i}/{total}] {video_name}"
            if proj.is_transcribed(name, video_name):
                typer.echo(f"{prefix} — already done, skipping")
                skipped += 1
                continue

            typer.echo(f"{prefix} — downloading...")
            video_path = download_video(url, video_name, project_dir / "videos")

            typer.echo(f"{prefix} — extracting audio...")
            audio_path = extract_audio(str(video_path), str(project_dir / "audio"))

            typer.echo(f"{prefix} — transcribing...")
            result = transcribe_audio(audio_path)
            save_transcription(result, str(video_path), str(project_dir / "transcripts"))

            processed += 1
        except Exception as e:
            typer.echo(f"{prefix} — ERROR: {e}", err=True)
            errored += 1

    typer.echo(f"\nDone. {processed} processed, {skipped} skipped, {errored} failed.")


@app.command()
def script(
    name: str,
    question: str = typer.Option(None, help="Write a two-host episode answering this question."),
    language: str = typer.Option("en", help="en or he for dialogue"),
    duration: int = typer.Option(60, min=15, max=180, help="Target seconds for dialogue"),
    episode: str = typer.Option(None, help="New episode folder name for dialogue"),
):
    """Generate a podcast script by combining all transcripts in the project."""
    if not settings.OPENAI_API_KEY:
        typer.echo("OPENAI_API_KEY is not set in your .env file.", err=True)
        raise typer.Exit(code=1)

    transcripts_dir = proj.PROJECTS_DIR / name / "transcripts"
    if not transcripts_dir.exists():
        typer.echo(f"Transcripts folder not found. Run 'transcript run {name}' first.", err=True)
        raise typer.Exit(code=1)

    txt_files = sorted(transcripts_dir.glob("*.txt"))
    if not txt_files:
        typer.echo(f"No transcripts found in {transcripts_dir}. Run 'transcript run {name}' first.", err=True)
        raise typer.Exit(code=1)

    if question is not None:
        folder = episode_folder(name, episode or "dialogue")
        if folder.exists():
            raise typer.BadParameter("Episode already exists. Give --episode a fresh name.")
        if language not in ("en", "he"):
            raise typer.BadParameter("Choose en or he.")
        files = {f"s{i}": path for i, path in enumerate(txt_files, 1)}
        sources = {key: path.read_text(encoding="utf8") for key, path in files.items()}
        try:
            draft = write_dialogue(sources, question, language, duration)
        except ValueError as error:
            raise typer.BadParameter(str(error)) from error
        save_dialogue(folder, draft, question, language, sources, {k: v.name for k, v in files.items()})
        typer.echo(f"Review {folder / 'script.md'} against sources.md. Edit script.json for speech.")
        typer.echo(f"Next: uv run transcript podcast {name} --episode {folder.name}")
        return
    if episode or language != "en" or duration != 60:
        raise typer.BadParameter("For dialogue options supply --question.")
    combined = "\n\n".join(f.read_text(encoding="utf-8") for f in txt_files)
    typer.echo(f"Generating podcast script from {len(txt_files)} transcript(s)...")
    script_text = generate_podcast_script(combined)

    script_path = save_script(script_text, proj.PROJECTS_DIR / name / "podcast")
    typer.echo(f"Script saved to: {script_path}")


def episode_folder(name, episode):
    if not episode or proj.slugify(episode) != episode:
        raise typer.BadParameter("Use lowercase letters, numbers and hyphens for the episode.")
    return proj.PROJECTS_DIR / name / "podcast" / episode


@app.command()
def podcast(
    name: str,
    episode: str = typer.Option(None, help="Render a named dialogue instead of the monologue"),
    second_voice: str = typer.Option("Puck", help="Voice for Dan"),
    voice_name: str = typer.Option(None, help="Voice name to use (default from config)"),
):
    """Generate a podcast episode using Gemini TTS."""
    if episode:
        folder = episode_folder(name, episode)
        try:
            data = json.loads((folder / "script.json").read_text(encoding="utf8"))
            draft = Dialogue.model_validate(data)
            language = data["language"]
            validate(draft, data["source_ids"], language)
            result = render_dialogue(draft.turns, folder / "episode.wav", language,
                                     voice_name or settings.TTS_VOICE, second_voice)
        except (ValueError, KeyError, FileNotFoundError) as error:
            raise typer.BadParameter(str(error)) from error
        typer.echo(f"Podcast episode saved to: {result}")
        return
    script_path = proj.PROJECTS_DIR / name / "podcast" / "script.txt"
    if not script_path.exists():
        typer.echo(f"Podcast script not found. Run 'transcript script {name}' first.", err=True)
        raise typer.Exit(code=1)

    typer.echo("Synthesizing podcast episode...")

    script_text = script_path.read_text(encoding="utf-8")
    output_path = proj.PROJECTS_DIR / name / "podcast" / "episode.wav"

    result_path = synthesize_podcast(
        script_text=script_text,
        output_path=output_path,
        voice_name=voice_name,
    )
    typer.echo(f"Podcast episode saved to: {result_path}")


if __name__ == "__main__":
    app()
