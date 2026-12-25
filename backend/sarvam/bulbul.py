"""Sarvam Bulbul: ADA's voice."""
import base64

from . import client, options

SPEAKER = "simran_enhi_companion"  # made for mixed English and Hindi


def speak(text, language_code):
    """The spoken text as WAV bytes. Raises if Sarvam can't be reached."""
    response = client().text_to_speech.convert(
        model="bulbul:v4-flash",
        text=text,
        language_code=language_code,
        speaker=SPEAKER,
        request_options=options(15),
    )
    return base64.b64decode(response.audios[0])
