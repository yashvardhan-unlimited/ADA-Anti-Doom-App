# ADA: Anti Doom App

ADA is a voice agent that plans my day, knows whether I'm studying or drifting, and brings me back in my own language. Built for the Sarvam Year-End Hackathon.

ADA is a **Windows app**. It limits YouTube Shorts to 3 scrolls in every browser account, including incognito, with nothing to add to Chrome.

**Status:** work in progress.

- [x] Phase 1: Chrome extension with the 3-scroll lock (now an optional helper)
- [x] Step 0: prove that Windows can read the page and block scrolling
- [x] Phase 2A: the Windows app, with the 3-scroll lock for all browsers
- [ ] Phase 2B: voice and video check (built, being tested)
- [ ] Phase 3: focus tracker
- [ ] Phase 4: planner agent
- [ ] Phase 5: download and submission

## Run ADA

You need Windows 11 and Python 3.11 or later. Double-click `start.bat`. ADA then sits in the system tray, and its icon shows how many scrolls are left. Click the icon to open the dashboard and set your current task.

To build the single-file app instead, run `scripts\build.bat`. It makes `dist\ADA.exe`.

ADA works in Chrome, Edge and Brave. While the feed is locked and Shorts is in front, it blocks the mouse wheel, Up, Down, Page Up and Page Down in that window only. It never records keys.

Known limits:

- YouTube's on-screen arrows and touch swipes can't be blocked in advance. ADA covers and pauses the next Short instead.
- While locked, the wheel doesn't scroll the comments under a Short.

## Voice and video check

These need a [Sarvam](https://www.sarvam.ai) API key. Copy `.env.example` to `.env`, put your key after `SARVAM_API_KEY=`, and restart ADA. To test the key, run `.venv\Scripts\python scripts\check_sarvam.py`. The 3-scroll lock works without a key.

- **Sarvam Bulbul** speaks when the feed locks, using your name and current task.
- **Sarvam Prism** checks each YouTube video once. ADA stays quiet for study, shows a small card for a distraction, and asks you when it isn't sure. Your answer always wins, and you can change it on the dashboard.

What is sent to Sarvam: the video's title and channel, your current task, and the line ADA speaks. Videos in incognito windows are never sent (in browsers set to English). Everything else stays in `%LOCALAPPDATA%\ADA` on your laptop.

## The 3-scroll rule

- The first Short is free. Each move to a new Short is 1 scroll, and going back to one already seen is free.
- After 3 scrolls in 60 minutes, the feed locks for 60 minutes. The current Short still plays.
- While locked, a Short opened from search or a link still plays, but it can't be scrolled on from.
- Normal YouTube videos are not affected.

## Optional: the Chrome extension

ADA doesn't need this. It applies the same rule inside one Chrome account only.

1. Open `chrome://extensions` and turn on **Developer mode**.
2. Click **Load unpacked** and choose the `extension` folder.
3. Refresh any YouTube tabs that were already open.

## Tests

```
.venv\Scripts\python -m pip install -r requirements-dev.txt
.venv\Scripts\python -m pytest
node --test
```
