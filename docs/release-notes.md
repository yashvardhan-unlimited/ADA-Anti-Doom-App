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

SHA-256: `98ab82042d118bb696f715dc96ab73e7ae37080305c82c1ad884476bd8b690eb`

### Try it in a few minutes

Demo mode makes the lock, breaks and reminders shorter. Only the timings change. Quit ADA first, then in Command Prompt:

```
set ADA_DEMO=1
"%LOCALAPPDATA%\Programs\ADA\ADA.exe"
```

### What is in this version

- Locks YouTube Shorts and Instagram Reels after 3 scrolls, or the number you choose, in every account and in incognito
- Tasks with a start, a deadline or both, reminders, and repeats such as a class every week
- A timetable that works like a sheet: press Add line and type. ADA picks the type (Start, Event or Deadline) and the likely time from your words. You can also fill it from text or speech in English, Hinglish and ten Indian languages, or add your classes from a photo or PDF
- Rearranges the day when you miss something, tells you why, and lets you undo it
- **Talk to ADA:** press, speak, and she answers aloud and does it. She asks before she drops anything
- **The Guard:** daily limits, and a warning when no spare time is left for a task
- Screen time and attention span, by hour, day, app and website
- Goals for the week and the month, and things to keep in mind, with a reminder once a day
- **An account, if you want one:** the same tasks and goals on all your laptops, and [My ADA](https://yashvardhan-unlimited.github.io/ADA-Anti-Doom-App/my.html) on any other device
- Alarms, once or on chosen days, with snooze
- A small robot on your screen, with 15 hero costumes, that shows your scrolls, reacts to what you do and takes your tasks
- A choice of voices, a woman's or a man's, with speed and emotion, or voices that you record yourself (beta)
- Four themes in five colours, daily copies of your data, and an export in one file
- Study sessions: effective study time, streaks, recovery time

### What ADA looks at

Which app or website is in front and for how long, and the titles of YouTube videos. It never records what you type and never takes screenshots. Your history stays on your laptop. Your tasks, goals and settings go online only if you sign in. The README lists exactly what is sent to Sarvam when you add a key. **Settings → Delete my data** removes everything.

To remove ADA, uninstall it in Windows Settings → Apps. That stops ADA and asks whether to keep or delete your data. If you recorded voices, delete them on ADA's Voices page first.
