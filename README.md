# ADA: Anti Doom App

ADA is a voice agent that plans my day, knows whether I'm studying or drifting, and brings me back in my own language. Built for the Sarvam Year-End Hackathon.

ADA is a **Windows app**. It limits YouTube Shorts to 3 scrolls in every browser account, including incognito, with nothing to add to Chrome.

**Status:** work in progress.

- [x] The 3-scroll lock, in every browser and account
- [x] Voice and video check
- [ ] Focus tracker (built, being tested)
- [ ] Timetable: moments, sessions and deadlines
- [ ] Rearranging the day when a task is missed, with undo
- [ ] Planning in plain Hinglish with Sarvam 105B
- [ ] Planning by voice with Sarvam Saaras
- [ ] Download and first-run setup

## Run ADA

You need Windows 11 and Python 3.11 or later. Double-click `start.bat`. ADA then sits in the system tray, and its icon shows how many scrolls are left. Click the icon to open the dashboard and set your current task.

To build the single-file app instead, run `scripts\build.bat`. It makes `dist\ADA.exe`.

ADA works in Chrome, Edge and Brave. While the feed is locked and Shorts is in front, it blocks the mouse wheel, Up, Down, Page Up and Page Down in that window only. It never records keys.

Known limits:

- YouTube's on-screen arrows and touch swipes can't be blocked in advance. ADA covers and pauses the next Short instead.
- While locked, the wheel doesn't scroll the comments under a Short.

## Voice and video check

These need a [Sarvam](https://www.sarvam.ai) API key. Paste it under **Settings → Sarvam API key** on the dashboard. ADA keeps it in Windows Credential Manager and never shows it again. The 3-scroll lock works without a key.

If you run ADA from source, a `SARVAM_API_KEY` environment variable or a `.env` file (copy `.env.example`) also works. ADA looks in Credential Manager first, then the environment, then `.env`. To test the key, run `.venv\Scripts\python scripts\check_sarvam.py`.

- **Sarvam Bulbul** speaks when the feed locks, using your name and current task.
- **Sarvam Prism** checks each YouTube video once. ADA stays quiet for study, shows a small card for a distraction, and asks you when it isn't sure. Your answer always wins, and you can change it on the dashboard.

What is sent to Sarvam: the video's title and channel, your current task, and the line ADA speaks. Videos in incognito windows are never sent (in browsers set to English). Everything else stays in `%LOCALAPPDATA%\ADA` on your laptop.

## Focus tracker

Press **Start studying** on the dashboard or in the tray menu. Until you press **Stop studying**, ADA notes once per second which app or website is in front, its title, the video and whether it is playing, and how long ago you last touched the keyboard or mouse. It never records keys, screenshots or full web addresses. For incognito windows it saves no site, title or video. All of this stays on your laptop.

| State | When |
|---|---|
| Studying | A study video or study website is in front |
| Practising | A code editor, terminal, document or notes are in front |
| Distracted | The Shorts feed, a distraction video, social media or a game. Starts immediately |
| Break | Music or chat, for up to 5 minutes. After that it counts as distracted |
| Away | No input for 5 minutes, unless a study video is playing. Those 5 minutes are removed from study time |

- **Effective study** is studying plus practising.
- **A focus streak** is effective time until you are distracted or away. A short break pauses it.
- **Attention span** is the average streak.
- **Recovery time** is the average time from a distraction back to study.
- **Biggest distraction** is what ended the most streaks.

If ADA doesn't know an app or website, it asks once. You can change any answer on the dashboard, and the time already counted is corrected too. If you pause a study video and drift for a minute, ADA reminds you, at most once every 10 minutes.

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
