# For developers

```
.venv\Scripts\python -m pip install -r requirements-dev.txt
.venv\Scripts\python -m pytest
node --test
```

The tests of `friends.sql` need a real Postgres in Node: `npm install --no-save --ignore-scripts @electric-sql/pglite@0.6.4`. Without it they are skipped. GitHub always runs them.

The tests never call Sarvam, and GitHub runs them on Windows for each push. To check a real key, copy `.env.example` to `.env`, put your key in it, and run `.venv\Scripts\python scripts\check_sarvam.py`. ADA looks for a key in Credential Manager first, then in the `SARVAM_API_KEY` environment variable, then in `.env`. "Delete my data" doesn't touch the last two.

## Build the app

`scripts\build.bat` makes `dist\ADA-Setup.exe`. It needs [Inno Setup 6](https://jrsoftware.org/isinfo.php).

## The code

| Folder | What it holds |
|---|---|
| `backend/rules.py`, `feed.py`, `blocker.py`, `windows.py` | The lock for Shorts and Reels |
| `backend/guard.py`, `planner/spare.py` | The Guard: its rules, and how much time is to spare |
| `backend/alarms.py`, `goals.py` | Alarms and goals |
| `backend/themes.py`, `ui.py` | Every colour of the page and the windows, and the cards |
| `backend/sync.py`, `backend/dashboard/sync.sql` | The same tasks on several laptops: ADA's part and the online part |
| `backend/friends.py`, `backend/dashboard/friends.sql` | Friends: what this laptop counts and what the robot says, and the online part with the rules for points |
| `backend/store.py`, `backup.py` | The data, its versions and daily copies, and one file to take along |
| `backend/health.py` | Starts crashed parts again, says what works, and writes the problem report |
| `backend/updates.py`, `removal.py` | Looking for a newer ADA, and uninstalling |
| `backend/pet.py`, `pet_senses.py`, `pet_art.py`, `pet_moves.py`, `pet_window.py`, `pet_talk.py` | The robot: what it does and when, its pictures, its movements, its windows, and what you can tell it |
| `backend/demo.py` | The made-up day for `demo.bat`, apart from your real data |
| `backend/running.py` | Starting ADA again replaces an older one that still runs |
| `backend/talk.py`, `microphone.py` | The talk with ADA: what she may do, and the recording |
| `backend/planner/` | The timetable. `schedule.py` and `rearrange.py` are pure functions |
| `backend/focus/` | Screen time and study sessions |
| `backend/sarvam/` | One small file for each Sarvam product, and the only place that uses the key |
| `backend/dashboard/` | The page: plain HTML, CSS and JavaScript |
| `web/` | The [website](website.md) |
| `scripts/try_it_now.py` | The switch for "Try it now" on the website and in the README |
| `cloud/` | The small server behind "Try it now", see [deploy.md](deploy.md) |

`ADA_DATA_DIR` keeps test data apart from your own. [CHANGELOG.md](../CHANGELOG.md) says what is new, [SECURITY.md](../SECURITY.md) how to report a security problem, and [DECISIONS.md](DECISIONS.md) explains the choices. [FLAWS.md](../FLAWS.md) lists what is still wrong. `extension/` is an earlier Chrome extension that always locks after 3 scrolls. ADA doesn't need it. Remove it from Chrome if you choose another limit.
