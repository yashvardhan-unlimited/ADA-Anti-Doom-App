"""Sarvam Saaras: writes down what I say."""
from . import busy, client, options, time_limit


@busy()
@time_limit(25, "Saaras")
def transcribe(audio, kind="audio/webm", **more):
    """The spoken words, with English words in English and Hindi ones in Hindi script. At most 30 seconds.

    more: what else Saaras should know, such as language_code. The recording is only passed on, never saved. Raises if Sarvam can't be reached.
    """
    kind = kind.partition(";")[0]
    response = client().speech_to_text.transcribe(
        file=(f"plan.{kind.partition('/')[2]}", audio, kind),
        model="saaras:v4",
        mode="codemix",
        request_options=options(20),
        **more,
    )
    return response.transcript.strip()
