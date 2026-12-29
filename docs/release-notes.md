ADA plans your day, knows whether you're studying or drifting, and brings you back in your own language. Built for the Sarvam Year-End Hackathon.

**You need:** Windows 11, and Chrome, Edge or Brave.

### Start

1. Download `ADA-Setup.exe` and open it. It adds ADA to the Start menu and needs no administrator rights.
2. Tell ADA your name and language. A [Sarvam key](https://indus.sarvam.ai/key-management) is optional. It turns on ADA's voice, the video check and planning from words.
3. ADA sits in the system tray, next to the clock. Click its icon to open ADA's window. Closing the window leaves ADA running.

**Windows may warn that the publisher is unknown,** because the file isn't signed. If you would rather not run it, the full source code is here and `start.bat` runs it with Python.

You can check that your download is the same file:

```
certutil -hashfile ADA-Setup.exe SHA256
```

SHA-256: `e2722c60bd2362ce416584aec1166399c5231eef3de46c2899bd2d257da87230`

### Try it in a few minutes

Demo mode shows a made-up day with a shorter lock and shorter reminders. It has its own data and never opens yours. Each start resets it. Quit ADA first, then in Command Prompt:

```
set ADA_DEMO=1
"%LOCALAPPDATA%\Programs\ADA\ADA.exe"
```

### New in 1.2.0

- **Goal plans:** type a goal such as "Finish the TOC syllabus by 31 January". Sarvam 105B writes exact tasks for each week, you check them, and the next 7 days go into your timetable. What you miss is spread over the next days.
- **Safer:** ADA now copes with a full disk, a wrong clock, damaged data and a part of her that hangs.
- **Plans make sense at any hour.** "Gym 7 baje" at 7:55 PM goes to tomorrow, and ADA says so.
- **Speak** understands "umm" and corrections, with Sarvam Dictate: "6 baje, nahi nahi, 7 baje" becomes 7.
- **A backup for Sarvam 105B:** Gemma 4 from Sarvam's Token Factory. Tested live on 28 December: planning, a missed task and talking.
- **A demo that is the same each time,** with its own data.
- The robot's costumes and one speaking style are gone. If you used one, you get the classic robot and ADA's normal voice.
- ADA has the MIT licence. The [changelog](https://github.com/yashvardhan-unlimited/ADA-Anti-Doom-App/blob/main/CHANGELOG.md) has everything.

### What is in ADA

- Locks YouTube Shorts and Instagram Reels after 3 scrolls, or the number you choose, in every account and in incognito
- Tasks with a start, a deadline or both, reminders, and repeats such as a class every week
- A timetable that works like a sheet: press Add line and type. ADA picks the type (Start, Event or Deadline) and the likely time from your words. You can also fill it from text or speech in English, Hinglish and ten Indian languages, or add your classes from a photo or PDF
- Rearranges the day when you miss something, tells you why, and lets you undo it
- **Talk to ADA:** press, speak, and she answers aloud and does it. She asks before she drops anything
- **The Guard:** daily limits, and a warning when no spare time is left for a task
- Screen time and attention span, by hour, day, app and website
- Goals for the week and the month, and things to keep in mind, with a reminder once a day
- **An account, if you want one:** the same tasks and goals on all your laptops, and [My ADA](https://anti-doom-app.vercel.app/my.html) on any other device
- Alarms, once or on chosen days, with snooze
- A small robot on your screen, that shows your scrolls, reacts to what you do and takes your tasks
- A choice of voices, a woman's or a man's, with speed and emotion, or voices that you record yourself (beta)
- Four themes in five colours, daily copies of your data, and an export in one file
- Study sessions: effective study time, streaks, recovery time

### What ADA looks at

Which app or website is in front and for how long, and the titles of YouTube videos. It never records what you type and never takes screenshots. Your history stays on your laptop. Your tasks, goals and settings go online only if you sign in. The README lists exactly what is sent to Sarvam when you add a key. **Settings → Delete my data** removes everything.

To remove ADA, uninstall it in Windows Settings → Apps. That stops ADA and asks whether to keep or delete your data. If you recorded voices, delete them on ADA's Voices page first.
