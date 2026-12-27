"""Sarvam Instant Voice Cloning (beta): ADA speaks with a voice that was recorded for her."""
import base64

from . import client, options, time_limit

LANGUAGE = "en-IN"  # of the text that is read aloud. The voice can then speak every language


@time_limit(10, "Voice cloning")
def look():
    """Raises if my key can't use this."""
    client().voice_cloning.list_voices(limit=1, request_options=options(8))


@time_limit(60, "Voice cloning")
def create(clip, name):
    """The id of the new voice. clip: a WAV of 5 seconds or more."""
    return client().voice_cloning.create_voice(file=("voice.wav", clip, "audio/wav"), name=name, language=LANGUAGE,
                                               request_options=options(55)).data.voice_id


@time_limit(12, "Voice cloning")
def speak(text, language_code, voice, **more):
    """The spoken text as WAV bytes. more: pace. Raises if it didn't work."""
    answer = client().voice_cloning.convert(text=text, voice_id=voice, language_code=language_code, output_audio_codec="wav", **more,
                                            request_options=options(10))
    audio = base64.b64decode(answer.audio_b64)
    if not audio.startswith(b"RIFF"):
        raise ValueError("not a WAV file")
    return audio


@time_limit(12, "Voice deletion")
def find(name):
    """The ids of the voices with exactly this name."""
    found = client().voice_cloning.list_voices(search=name, limit=50, request_options=options(10))
    return [voice.id for voice in found.data.voices if voice.name == name]


@time_limit(12, "Voice deletion")
def delete(voice):
    client().voice_cloning.delete_voice(voice, request_options=options(10))
