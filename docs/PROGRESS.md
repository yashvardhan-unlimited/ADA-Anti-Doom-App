# Progress

For the next session: what is done, what is next, and what is known to be wrong.

## The night of 27 December (ADA_OVERNIGHT_JOBS.md)

**Live Sarvam calls tonight:** 100 of 100 (53 of 60 for Job 3). No more tonight, only mocks.

### Job 1: repairs, on `main`
**Done:** ADA never closes anything by herself, Reels share the limit with Shorts, planning the whole day is the main box, "Plan tomorrow", Prism looks at the current task, the Undo message has its own place, the sidebar says when the next task starts, "in 2 days" and "next Monday". The version was already in Settings. README, pictures and the installer are up to date.
**Checked with:** all tests, a pretend Instagram in the real Chrome on a hidden desktop, 13 live calls to Prism and 105B, and screenshots.
**Not tested:** the real Instagram, because it needs a sign-in.

### Job 2: the website, on `next`
**Plan:**
1. `backend/credentials.py` can be imported on Linux, where there is no Credential Manager.
2. `cloud/trial.py`: ADA's own `Planner` with a store in memory. The browser keeps the plan and sends it along, so the server keeps nothing.
3. Without Sarvam, split the words into lines and use `guess`, the planner's own rules.
4. "I missed this" moves a pretend clock to the end of that task and rearranges for real.
5. `cloud/app.py`: the API, the limits and the pages of `web/`, as one service on one address.
6. `web/`: plan box, timetable, simulation of the lock, links.
7. Tests with mocks, a run on Linux, two or three live calls, screenshots on a phone and a computer.
8. `render.yaml` and `docs/deploy.md`. Nothing is deployed.

**Done:** all 8 steps. Two mistakes in how 105B rearranges a day are fixed for the app too: starts that were too short, and reasons with "t2" in them.
**Checked with:** 44 new tests with mocks, a run on Linux (WSL), 10 live calls, and screenshots at 1280 and 360 pixels.
**Not done:** it isn't online. Yash does that with `docs/deploy.md`.
**Not tested:** Render itself, and a real phone.

### Job 3: ten more languages, on `next`
**Plan:** 1. All lines into `backend/languages/<code>.json`. 2. Translate them once with Mayura and correct them. 3. A native voice for each. 4. Tell 105B about the languages. 5. The list in Settings and on first run. 6. Look at every card in every script. 7. The whole way live in each language. 8. The page for native speakers.

**Done:** all 8 steps. All ten languages passed.
**Checked with:** tests for missing lines and blanks, 53 live calls, and pictures of every card in every language.
**Not tested:** a person speaking them, and native speakers reading the lines. The short name DSA was misheard in Hindi and Odia.

### Job 4: the Guard, on `next`
**Plan:**
1. `focus/groups.py`: each app and website gets one of 8 types. My choices stay, and the study groups follow from the type.
2. `planner/spare.py`: the latest moment at which I have to start, from the timetable and its free hours.
3. `Planner.postponed`, `postpone` and `start_now`: move a task to a later day, and show first what that changes.
4. `guard.py`: heads-up, limit, task check, strength, one reminder in 10 minutes, "Not today". No windows in it, so every rule can be tested.
5. `app.py` and `ui.py`: its cards, its voice, and the cover for Strict. A thread of its own.
6. Screen time page: today's history, the type of each app, limits and strength.
7. New lines in all languages.
8. Tests with a pretend clock, the whole app on the hidden desktop, and a crash while something is covered.

**Done:** all 8 steps.
**Checked with:** 65 new tests, all browser checks, pictures of the new cards in every language, and the whole app on a hidden desktop. The cover goes away when the watcher hangs, when the Guard hangs, and when ADA crashes. No live calls.
**Not tested:** a real game in full screen, a real call, and a film on Netflix.

### Job 5: from project to product

Plan:
1. `store.py`: a version number, upgrades with a copy first, a daily copy for 7 days, and going back to the newest good copy.
2. `health.py`: one supervisor for ADA's threads (restart, at most 3 times in 10 minutes, then a message), the Health section, and the problem report.
3. `sarvam/meter.py`: calls per product and day, and a daily limit.
4. `updates.py`: a daily look, download on a button press, SHA-256 before opening.
5. Installer: uninstalling stops ADA and asks about my data. Test over an older version, with a test name and test folder.
6. Accessibility check of every page and theme, at 100% to 200%.
7. GitHub Actions on Windows, `PRIVACY.md`, `CHANGELOG.md`, `SECURITY.md`.
8. One hour of measuring CPU, memory and start time, in the background.

**Done:** all 8 steps. The hour of measuring was repeated during Job 11, and its numbers are in the README: 0.22% of the laptop and 84 to 86 MB.
**Checked with:** 100 new tests, all browser checks, and the whole app on a hidden desktop: a damaged data file, the daily limit, a lock that fails again and again, a web server that dies, and windows that freeze. Installing over the older version, uninstalling a running ADA, and both answers about the data, with a test name. axe-core found no problem on any page in 8 theme and colour combinations and at 100% to 200%, and every control can be reached with the Tab key. GitHub ran all tests on Windows. No live calls.
**Not tested:** a real download from GitHub, because no release exists yet. A real screen reader. A real disk failure.

### Job 6: a robot that reacts to me, on `next`
**Plan:**
1. `pet.py`: one pure function, `react(signals)`: what it does, and what it wears. Every row and the order are tested.
2. `pet_senses.py`: from the time of the last input, the mouse, the app in front and the media session to those signals. A pretend clock tests it. No keyboard hook.
3. `pet_art.py`: keyboard, controller, popcorn, notebook, watch, flag, lamp and thumb. Headphones, glasses, cap and the power sign are layers of their own.
4. `pet_moves.py`: a pose for each action, 2 or 3 variations, things that come up from below, and small slow movements while I study.
5. `app.py`: the Guard's thread collects what is slow (music, spare time, power). The lock's thread only notes what it knows already.
6. It hides in calls, while the screen is shared, and behind full-screen apps.
7. Bot page: Lively, Calm or Still, every reaction to look at, and what it notices. `PRIVACY.md` too.
8. `docs/robot-sheet.png`, two rounds of improving the drawings, the hidden desktop, CPU.

**Done:** all 8 steps, and every row of the table.
**Checked with:** all tests, two rounds on the drawings, and the whole app on a hidden desktop with pretend signals. Typing shows after about 0.5 s, music after 0.8 s, the greeting after 0.1 s. The whole app used 0.1 to 0.4% of the laptop's CPU in every reaction. Nothing of the signals was in the database. The lock, cover, Guard, alarms and planner still work. No live calls.
**Not tested:** a real call, a real shared screen, a real full-screen game, Spotify itself, and a real PDF reader.

### Job 7: Talk to ADA, on `next`
**Plan:**
1. `microphone.py`: record into memory with Windows' own functions, at most 20 seconds, never into a file.
2. `sarvam/companion.py`: the character, what 105B gets to know, and a strict form for its answer.
3. `talk.py`: one turn (listen, write down, think, act, speak), the few things she may do, asking first, interrupting.
4. `voice.py`: say an answer without keeping it, and stop at once.
5. The window with the red dot, "Reply" on the cards, the sidebar and the tray.
6. Lines in all languages. Tests with mocks, the whole app on the hidden desktop, then a few live calls.

**Done:** all 6 steps.
**Checked with:** 90 new tests (unclear speech, made-up actions, no internet, no key, a call, a brace too much, interrupting), and the whole app on a hidden desktop. 19 live calls: 14 for her character, 4 for one whole turn with a spoken Hinglish sentence, and 1 that failed because of my test script. The answer came after 1 second and her voice after 2.
**Not tested:** your real microphone and a real voice. I didn't turn on the microphone at night.

### Job 8: a photo of the timetable, on `next`
**Plan:** 1. `sarvam/document.py`: an Extract job with a fixed form for the answer, and the classes as weekly tasks. 2. `/api/timetable`: check the file, take the hidden data out of photos, keep nothing. 3. A link under the plan box that says first where the file goes. 4. Tests with made-up timetables, one live job.

**Done:** all 4 steps.
**Checked with:** 37 new tests, 13 checks in a browser, and one live job (3 calls) with a tilted photo of a made-up timetable. 16 of 16 classes had the right name, day, start and room. One lab ended an hour too late.
**Not tested:** a real photo, a live PDF, a timetable in an Indian language or written by hand.

### Job 9: choose her voice, on `next`
**Plan:** 1. `voices.py`: four voices for each language, my choice, and the recorded voice. 2. `sarvam/clone.py`: make, use, find and delete a voice. 3. If it fails, the normal voice. 4. Settings: listen, choose, record with consent, delete. 5. Mocks only.

**Done:** all 5 steps.
**Checked with:** 44 new tests, 31 checks in a browser (also for accessibility in three themes), and the whole app on a hidden desktop. The last 2 live calls: Sarvam's list of voices, and whether the key may use Voice Cloning (yes).
**Not tested:** a real cloned voice, the real microphone, and how each of the voices sounds.
**Seen once:** in 1 of 7 runs of the lock test, three quick swipes were not slid back within 3 seconds, and ADA covered the video instead. That is her safe way out, and the feed stayed locked.

**Added on 27 December:** the **Voices** page. Several recorded voices with names, and one choice for the voice chat and everything else. A voice from before moves into the list. Checked with new tests, 44 checks in a browser, and voice chats in two recorded voices in the whole app, all with a pretend Sarvam.

**Later that day:** the first real recordings were refused. Recording is now in two steps, with a check for noise and a button to listen. Checked with the real Sarvam: 2 voices made from a computer voice, one spoke English and Hindi, the other Hindi. Both deleted. About 20 live calls. **Not tested:** a real person at the real microphone.

**Then a butler's speaking style** for English and Hinglish. It was taken out again on 28 December.

**Then woman or man, emotion and speed:** a new part at the top of the Voices page. Checked with new tests, 13 more checks in a browser, and voice chats in the whole app with a pretend Sarvam. With the real one: "Nova बोल रहा हूँ" and "Nova बोल रही हूँ" were heard back correctly, the same line took 3.1 s at 1.0× and 2.2 s at 1.4×, and 105B chose fitting moods in 9 answers. About 110 live calls, most of them to measure how deep each voice is. **Not tested:** how the emotions sound to a person, and the new Marathi, Gujarati and Punjabi words by someone who speaks them.

### Accounts and the website, on the branch `website` (it contains `sync` and `next`)
**Done:** the Account page in ADA, the website (`web/`, `scripts/make_site.py`), `accounts.sql`, settings for Vercel (`vercel.json`), and [docs/website.md](website.md).
**Checked with:** 20 new tests, 30 checks of the website and 17 of the Account page in a browser, each with a running ADA and the real SQL in a real Postgres, 9 checks of the limits, and the whole app on a hidden desktop.
**Not tested:** making an account in the real Supabase, a real phone, and a release to download. The website is online on Vercel.

### Sync between laptops, on the branch `sync`
**Done:** tasks with their times, goals and settings on several laptops. `sync.py`, `sync.sql`, a part in Settings and [docs/sync.md](sync.md).
**Checked with:** 35 new tests, 34 checks with two running copies of ADA's server and the real `sync.sql` in a real Postgres (PGlite), 14 checks of the page in a browser, and the whole app on a hidden desktop with a second copy as laptop 2. A task arrived after about 10 seconds.
**Found on the way:** ADA didn't start at all, because `app.py` lacked an import. No test started the whole app. `tests/test_names.py` now checks every name in every file.
**Installer:** `dist\ADA-Setup-sync-27-dec.exe`. Two copies of its `ADA.exe` shared tasks in both directions. The installer itself wasn't run.
**Not tested:** Supabase itself, because it needs your account, and two real laptops.
**Known:** if both laptops are offline and you add a task to each that starts at that very minute, they overlap, because ADA never moves a task that has begun.

### Job 10: plans, no code
**Done:** [docs/sync-plan.md](sync-plan.md) and [docs/android-plan.md](android-plan.md).
**Checked with:** the current docs of Supabase and Google. The SQL ran in a small local Postgres with 46 checks, taken straight from the document.
**Not tested:** Supabase itself, because it needs your account, and anything on a phone.

### Job 11: check everything, on `next`
**Plan:** 1. Compare the app with the file. 2. The whole demo with a fresh data folder. 3. At most 3 rounds of trying to break it. 4. Search the whole Git history. 5. All tests on both branches, and both installers. 6. Documents and `MORNING.md`.

**Done:** all 6 steps. Four flaws found and fixed (No. 26 to 29 in [FLAWS.md](../FLAWS.md)). No big gaps against the file.
**Checked with:**
- **Tests:** `main` 1,363 in Python and 15 in JavaScript, `next` 1,981 and 15. None failed.
- **The demo:** a typed plan, a real study video, the lock after 3 scrolls, a missed task moved with its reason, and Undo. On a hidden desktop, with a pretend Sarvam.
- **Trying to break it:** over 40,000 random requests, about 11,000 random days in the planner, a restart during a lock, sleep, two windows, a damaged database, no internet, no key, long names in every language, and the lock in Chrome, Edge and Brave.
- **History:** 1,340 Git objects. No key and nothing personal, except the author's name and email address that Git writes into each commit.
- **Installers:** updating from `main`'s to `next`'s keeps all data. Uninstalling works with both answers. Both under a test name. No key is inside either one.
**Not tested:** a spoken plan in the full demo, and everything in the list near the end of this file.

| File in `dist` | Version | SHA-256 |
|---|---|---|
| `ADA-Setup-main-27-dec.exe` | 1.0.0 | `efacfc703f293ce8500f64542af1df9e47f0c66abfeef703fae648827ec2850c` |
| `ADA-Setup-next-27-dec.exe` | 1.1.0 | `eeee9cb73490bdd684c65fb72c2a69df87d69029c582c2b52ae343967c8ebdc0` |
| **`ADA-Setup.exe`**, from `main`: publish this one | 1.1.0 | `17833d17f0c9e2438736990b28c6e52eb46fc910b60f8687106c2e23d17b98c4` |

## Before that night

| Part | State |
|---|---|
| 0. Fixes | Done |
| 1. Timetable | Done |
| 2. Rearranging | Done |
| 3. Sarvam 105B | Done. Tested with mocks and live calls |
| 4. Voice | Done. A spoken plan went through Chrome, Saaras and 105B once, live |
| Tasks list, week view, own window and installer (26 December) | Done |
| 5. Polish and download | Done. The release is prepared but **not published** |
| New look and easier screens (26 December) | Done |
| Green look, choice of limit, screen time and alarms (26 December) | Done |
| New logo, and steel and emerald look for the app and the popups (26 December) | Done |
| Timetable as a sheet, goals and things to keep in mind (26 December) | Done |
| Type and time from the words of a line (26 December) | Done. 105B's part is tested with mocks only |
| Robot on the screen, its panel and the Bot page (26 December) | Done. |
| Head movement and playing with the robot (26 December) | Done. Costumes came with it and were taken out on 28 December |
| Themes, any size for the robot, backup, update check and shortcuts (27 December) | Done. |
| Test rounds | Done. See [FLAWS.md](../FLAWS.md) |

**Next:** Yash tests by hand with [MORNING.md](MORNING.md), merges `next`, builds the installer again, creates the phase tags, publishes the release and records the demo. Only bug fixes from here on.

**Live Sarvam calls used before that night:** 40 of 40, plus 8 requests that a test sent without a key and Sarvam refused.

## Not tested by a person or on the real desktop
- The real Instagram, your real microphone and voice, how the voices sound, and a real cloned voice
- A real photo of a timetable, a live PDF, and one written by hand or in an Indian language
- A real call, a shared screen, a game or film in full screen, Spotify, Netflix and a real PDF reader while the robot and the Guard watch
- Native speakers reading the lines, and a real screen reader
- The website on Render and on a real phone, and the plans for Supabase and Android
- Downloading an update, because no release exists yet
- Speakers, the tray icon, and the wheel and key block with a real mouse and keyboard, since the new parts were added
- The robot with a real mouse: that a click on it doesn't take the keyboard from another app, dragging, shaking and stroking it, typing along, a second monitor, a real film in full screen, and that it appears after a restart of the laptop
- The themes on the real screen: the title bar, the cards and the lock in light, and "Same as Windows" when Windows changes
- "Check for updates" with the real GitHub. The tests use a pretend answer
- ADA's window on the real screen, its taskbar button, and the microphone question in it
- Sarvam 105B picking the type of a line, with the real service
- The alarm sound. Tests are silent on purpose
- Your own Chrome profile, and a real call while ADA wants to speak
- The Windows warning on another laptop

## The 2-hour run (28 December 2026)
- ADA ran 121 minutes while the laptop was awake, on test data, with a pretend Sarvam: 4,645 requests, none failed, no crash.
- Memory rose to about 90 MB in ten minutes and ended at 95 MB. 27 to 31 threads, about 6% of one processor core.
- That small rise levels off: 417 tasks in 6.5 minutes stayed at about 101 MB and then fell to 97 MB. 8,475 page requests ended at 91 MB.
- The pretend Sarvam only gave empty answers, so this run tested ADA's fall-backs, not good answers over a long time.

## How to test
- `.venv\Scripts\python -m pytest` and `node --test`
- Set `ADA_DATA_DIR` to an empty folder to try ADA without touching your real data, and `ADA_PORT` to run it next to your own ADA.

## Publish the release
1. Quit any running ADA, then run `scripts\build.bat`. It makes `dist\ADA-Setup.exe`. It needs Inno Setup 6; `build\inno` already has a copy on this laptop.
2. Run `certutil -hashfile dist\ADA-Setup.exe SHA256` and put the result in `docs\release-notes.md`. A new build has a new number.
   If the version changes, change it in `backend/__init__.py` and `scripts/ada.iss`. A test checks that they agree.
3. `gh release create v1.1.0 dist\ADA-Setup.exe --title "ADA 1.1" --notes-file docs\release-notes.md`. `docs\release-notes.md` on `next` describes 1.1.0. If you publish `main` without merging, use its own notes and v1.0.0.
