ADA plans your day, knows whether you're studying or drifting, and brings you back in your own language. Built for the Sarvam Year-End Hackathon.

**You need:** Windows 11, and Chrome, Edge or Brave.

### Start

1. Download `ADA.exe` and open it. There is nothing to install.
2. Tell ADA your name and language. A [Sarvam key](https://indus.sarvam.ai/key-management) is optional. It turns on ADA's voice, the video check and planning from words.
3. ADA sits in the system tray, next to the clock. Click its icon to open the dashboard.

**Windows may warn that the publisher is unknown,** because the file isn't signed. If you would rather not run it, the full source code is here and `start.bat` runs it with Python.

You can check that your download is the same file:

```
certutil -hashfile ADA.exe SHA256
```

SHA-256: `7a77a3cdf24a4d61f73efa4545f34fa37bbbbb7c2118a0e460b3f3cb6dbcdb47`

### Try it in a few minutes

Demo mode makes the lock, breaks and reminders shorter. Only the timings change. In Command Prompt, in the folder with `ADA.exe`:

```
set ADA_DEMO=1
ADA.exe
```

### What is in this version

- Locks the YouTube Shorts feed after 3 scrolls, in every account and in incognito
- A timetable with moments, sessions and deadlines, planned from text or speech in English, Hindi or Hinglish
- Rearranges the day when you miss something, tells you why, and lets you undo it
- Focus tracker: effective study time, attention span, recovery time

### What ADA looks at

Which app or website is in front, and the titles of YouTube videos. It never records what you type and never takes screenshots. Your history stays on your laptop. The README lists exactly what is sent to Sarvam when you add a key. **Settings → Delete my data** removes everything.

To remove ADA, choose Delete my data, quit it from the tray, and delete `ADA.exe`.
