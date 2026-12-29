"""Makes one tiny call to each Sarvam product ADA uses. Never prints the key.

    .venv\\Scripts\\python scripts\\check_sarvam.py
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1]))
from backend import sarvam
from backend.sarvam import bulbul, dictate, planner_llm, prism, saaras


def check(name, call):
    start = time.perf_counter()
    try:
        result = call()
    except Exception as error:
        print(f"FAIL  {name}: {sarvam.describe(error)}")
        return False
    print(f"PASS  {name}: {result} in {time.perf_counter() - start:.1f} s")
    return True


if not sarvam.read_key():
    sys.exit("FAIL  No key found. Put SARVAM_API_KEY=your-key in the .env file.")

results = [
    check("Prism", lambda: f"study probability {prism.study_probability('Binary search in C++', '', ''):.2f}"),
    check("Bulbul", lambda: f"{len(bulbul.speak('Hi.', 'en-IN')):,} bytes of audio"),
    check("105B", lambda: planner_llm.understand("Kal 6 baje tak notes, high priority")[0]),
    check("Gemma 4, the backup", lambda: planner_llm._ask([{"role": "system", "content": planner_llm.UNDERSTAND}, {"role": "user", "content": "Plan: DSA for 2 hours"}],
                                                        model=planner_llm.BACKUP, seconds=planner_llm.BACKUP_SECONDS).content),
    check("Saaras", lambda: saaras.transcribe(bulbul.speak("Kal DSA padhna hai", "hi-IN"), "audio/wav")),
    check("Dictate", lambda: dictate._finished(bulbul.speak("Umm, kal DSA padhna hai, 5 baje, nahi nahi, 6 baje", "hi-IN"), "audio/wav")),
]
sys.exit(not all(results))
