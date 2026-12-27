"""Sarvam Bulbul: ADA's voice."""
import base64

from . import client, options, time_limit

SPEAKER = "simran_enhi_companion"  # made for mixed English and Hindi


@time_limit(20, "Bulbul")
def speak(text, language_code, speaker=SPEAKER, **more):
    """The spoken text as WAV bytes. more: pace and temperature. Raises if Sarvam can't be reached."""
    response = client().text_to_speech.convert(
        model="bulbul:v4-flash",
        text=text,
        language_code=language_code,
        speaker=speaker,
        **more,
        request_options=options(15),
    )
    audio = base64.b64decode(response.audios[0])
    if not audio.startswith(b"RIFF"):  # it would be kept, and ADA would be silent every time
        raise ValueError("not a WAV file")
    return audio
