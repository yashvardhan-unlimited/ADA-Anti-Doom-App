"""Dubs a video, such as ADA's demo, into other Indian languages with subtitles, using the dubbing of Sarvam's Content Studio.

    .venv\\Scripts\\python scripts\\dub_video.py ada-demo.mp4 hi ta

It isn't part of the app. It asks before it sends the video, and never prints the key. The new files land next to the video.
"""
import sys
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1]))
from backend import sarvam

LANGUAGES = "as bn en gu hi kn ml mr or pa ta te".split()
KINDS = {"video": ".mp4", "srt": ".srt"}
RUPEES = 40  # a minute for each language, from docs.sarvam.ai on 29 December 2026
PATIENCE = 40 * 60


def download(url, to):
    with urllib.request.urlopen(url, timeout=60) as answer:
        to.write_bytes(answer.read())


def until(ready, look):
    """Looks every 10 seconds. A look that fails doesn't lose a job that is paid for."""
    end = time.monotonic() + PATIENCE
    while time.monotonic() < end:
        try:
            found = look()
            if ready(found):
                return found
        except Exception as error:
            print("  no answer, trying again:", sarvam.describe(error))
        time.sleep(10)
    raise TimeoutError


def dub(video, languages):
    api, short = sarvam.client().dubbing, sarvam.options(30)
    codes = [f"{language}-IN" for language in languages]
    job = api.create(source_language_code="auto", target_language_codes=codes, export_options=list(KINDS), voice_cloning=True,
                     editor_flow=False, job_name=video.name, request_options=short).data
    print("Job", job.job_id, "- if this window closes, look for it in Content Studio.")
    api.upload(job.upload_url, video, timeout=600)
    api.start(job_id=job.job_id, request_options=short)

    def look():
        state = api.get_live_status(job_id=job.job_id, request_options=short).data
        print(f"  {state.progress}% {state.current_step_label}")
        return state
    state = until(lambda state: state.status in ("completed", "partial_failure", "failed", "deleted"), look)
    if state.status in ("failed", "deleted"):
        print("Sarvam couldn't dub it:", state.error_message or state.status)
        return False
    wanted, saved = len(codes) * len(KINDS), 0
    # After a partial failure some files never come, so only the ones that are listed count.
    ready = lambda files: files and (len(files) >= wanted or state.status == "partial_failure") and all(file.status in ("completed", "failed") for file in files)
    for file in until(ready, lambda: api.get_export_status(job.job_id, limit=100, request_options=short).data.exports):
        if file.status == "completed":
            to = video.with_name(f"{video.stem}.{file.target_language[:2]}{KINDS[file.export_type]}")
            download(file.download_url, to)
            print("Saved", to.name)
            saved += 1
    if saved < wanted:
        print(f"{wanted - saved} files are missing. Look for job {job.job_id} in Content Studio.")
    return saved == wanted


def main(words):
    video, languages = Path(words[0]) if words else None, words[1:] or ["hi"]
    if not video or not video.is_file() or set(languages) - set(LANGUAGES):
        print("Use: dub_video.py VIDEO [languages]. Languages:", " ".join(LANGUAGES))
        return 2
    print(f"This sends {video.name}, with the voices in it, to Sarvam. It costs about ₹{RUPEES * len(languages)} for each minute of video.")
    if input("Go on? y or n: ").strip().lower() != "y":
        return 1
    try:
        return 0 if dub(video, languages) else 1
    except sarvam.NoKey:
        print("No key found. Add it in ADA's settings first.")
    except Exception as error:
        print("It didn't work:", sarvam.describe(error))
    return 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
