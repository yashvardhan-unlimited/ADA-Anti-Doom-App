"""Sarvam Dictate: writes down what I meant to say, without the "umm" and the false starts. For the Speak button."""
import logging

from . import NoKey, busy, client, describe, options, saaras, time_limit

RULES = ("This is a plan for my day. Keep every task, day, time and length that I say. Never leave out a word for a day, such as aaj, kal, parso, today or tomorrow: "
         "if I repeat it, write it once. If I correct myself, keep only the correction. Add nothing.")


def write(audio, kind="audio/webm"):
    """At most 30 seconds. If Dictate can't do it, Saaras writes down each word as it was said. The recording is never saved."""
    try:
        return _finished(audio, kind)
    except NoKey:  # or my limit is reached
        raise
    except Exception as error:
        logging.warning("Dictate: %s. Asking Saaras", describe(error))
        return saaras.transcribe(audio, kind)


@busy()
@time_limit(14, "Dictate")
def _finished(audio, kind):
    kind = kind.partition(";")[0]
    answer = client().dictate.transcribe(
        file=(f"plan.{kind.partition('/')[2]}", audio, kind),
        mode="codemix",
        style={"preset": "clean", "rules": RULES},
        request_options=options(12),
    )
    if str(answer.degraded or "").startswith("asr"):  # it heard nothing because of an error. After others, text is each word as it was said
        raise ValueError(answer.degraded)
    return answer.text.strip()
