"""The switch for "Try it now" on the website: python scripts/try_it_now.py on|off [address of the server]

It changes web/try.json and one part of README.md. The website changes when both are on GitHub's main branch. docs/GO_LIVE.md has the steps."""
import json
import re
import sys
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1]))
from scripts import make_site

README = """
## Try it now

**[Open the planner in your browser](https://anti-doom-app.vercel.app/try.html).** Nothing to install, no account. Press an example, then press "I missed this" and watch ADA move the task. The free server sleeps when nobody visits, so the first answer can take about a minute.
"""
PART = re.compile(r"(<!-- try -->\n).*?(<!-- /try -->)", re.S)


def healthy(server, seconds=150):
    """Its free plan sleeps, so the first answer may take a minute."""
    for _ in range(seconds // 5):
        try:
            with urllib.request.urlopen(f"{server}/health", timeout=60) as answer:
                return json.load(answer) == {"ok": True}
        except (OSError, ValueError) as error:
            print(f"  not yet: {error}", flush=True)
            time.sleep(5)
    return False


def main(words):
    if not words or words[0] not in ("on", "off") or len(words) > 2:
        print(__doc__)
        return 2
    now = make_site.switch()
    server = words[1].rstrip("/") if len(words) > 1 else now["server"]
    if not re.fullmatch(r"https://[a-z0-9-]+\.onrender\.com", server):
        print("The address looks like https://ada-try.onrender.com")
        return 2
    on = words[0] == "on"
    if on:
        print(f"Asking {server}/health ...", flush=True)
        if not healthy(server):
            print("The server doesn't answer, so the switch stays as it was.")
            return 1
    (make_site.ROOT / "web" / "try.json").write_text(json.dumps({"on": on, "server": server}, indent=2) + "\n", encoding="utf-8")
    readme = make_site.ROOT / "README.md"
    text = readme.read_text(encoding="utf-8")
    readme.write_text(PART.sub(lambda part: part[1] + (README.lstrip("\n") + "\n" if on else "") + part[2], text), encoding="utf-8")
    print(f"Try it now is {words[0]}. It counts for the website after this is on GitHub's main branch.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
