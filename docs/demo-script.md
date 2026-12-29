# The 90-second video

You record one run of about 5 minutes and cut it to 90 seconds. The demo starts the same way every time, at any hour. If something goes wrong, start `demo.bat` again: that resets everything.

## Once, before you record

1. **Quit your own ADA:** right-click her icon next to the clock → **Quit**. The demo asks for this too. Your data stays as it is.
2. Double-click `demo.bat`. The first start takes a few minutes, because it sets up Python.
3. In the demo, open **Settings → Sarvam**, type your key and press **Save key**. The demo keeps it, also after a restart. It doesn't use the key of your own ADA.
4. Press **Speak** and **Talk to ADA** once each, and allow the microphone if Windows asks.
5. In Chrome, open one YouTube Shorts page and check that it plays. Close other tabs, mute notifications (**Win + N → Do not disturb**), and hide your bookmarks.
6. Record the whole screen with its sound, at 1920 × 1080, with OBS or the Snipping Tool. Recording isn't a call for ADA, so she still speaks.
7. Start the run before 9 PM. The demo works at any hour, but later the new tasks land after midnight, which looks odd in a video.
8. Make one full run without recording.

## The run

Start `demo.bat` and a stopwatch at the same moment. Micrograd ends exactly 4 minutes after the start. The other times are only a guide.

| In the video | On the stopwatch | Click | Say | Must be on screen |
|---|---|---|---|---|
| **0:00** The problem | any time, record it alone | Nothing. Show the Shorts page, or your face | "I open one Short, and an hour is gone. My timetable doesn't notice. ADA does." | A Short that plays |
| **0:08** Speak the day | 0:20 | **Speak**, talk, **Stop**. Then **Fill the table**, then **Save** | To ADA: "Aaj DSA ek ghanta, phir notes tees minute." To the viewer: "I say my day in Hinglish. ADA makes the timetable." | Your words in the box, "Is this right?" with 2 tasks, then DSA and the notes in the table |
| **0:25** The lock | 1:30 | Go to the Shorts tab. Scroll 3 times with the touchpad | "Three Shorts. That's it." Then be silent while ADA speaks | The number of scrolls that are left goes 3, 2, 1. Then the cover, and the card with **Micrograd** |
| **0:45** Talk to ADA | 2:30 | ADA's window → **Talk to ADA**. Speak, then **Send** | To ADA: "DSA kal karte hain." | "I'm listening", your words, ADA's answer. DSA leaves today's table. Press **›** next to **Today** to show it on tomorrow |
| **1:00** The missed task | 4:00 to 4:45 | Nothing. Go back to **Today** before 4:00 | "I don't finish Micrograd, and I don't even answer. ADA finds the next free time and tells me why. I can undo it." | The card "Did you finish Micrograd?" at 4:00. About 30 seconds later: "Micrograd moved to …" with **Undo**, and the reason under Micrograd |
| **1:12** The Sarvam products | record it alone | Open the README on GitHub, at **What each Sarvam product does** | "Dictate and Saaras heard me. Sarvam 105B made the plan and moved the task. Bulbul is ADA's voice. Prism tells a lecture from a distraction." | The table |
| **1:22** The end | record it alone | Open https://anti-doom-app.vercel.app/ | "Try it now in your browser, or download ADA for Windows. Three scrolls. Then back to your day." | The home page with its big button. End on the address |

Cut out the waiting: 30 seconds of "Did you finish?" can become 3. Don't cut inside ADA's sentences.

**If "Try it now" isn't switched on,** say only: "Download ADA for Windows."

## The same video in other languages

Sarvam's Content Studio dubs the finished video and writes subtitles. It sends the video with your voice to Sarvam, and costs about ₹40 for each minute and language. It asks before it starts.

```
.venv\Scripts\python scripts\dub_video.py C:\path\to\ada-demo.mp4 hi ta
```

The new files land next to the video. Watch them before you share them. **Not tested yet with the real Sarvam.**

## If something goes wrong

| Part | What can happen | What to do |
|---|---|---|
| The problem | Shorts don't load | Say it to the camera, or over the home page of the website |
| Speak the day | The words are wrong, or nothing comes back | Correct them in the box, or type the same sentence and press **Fill the table**. Say "I can type it too" |
| | Sarvam doesn't answer | Press **Add line**, type `DSA 1h` and then `Notes 30m`. ADA's own rules find the times. Leave out "Sarvam 105B made the plan" |
| The lock | Fewer than 3 scrolls were counted | Click once inside the video, then scroll slowly, one Short at a time. The number is in ADA's window |
| | ADA stays silent | The card and the cover still come. Read the card aloud. **Settings → Health** says what is wrong with the voice |
| | YouTube changed its page | Show the simulation on the website's home page and say that it is one |
| Talk to ADA | She understands something else | Press **Undo**, then **Talk to ADA** again |
| | No microphone or no internet | Record this part later, or leave it out. The missed task shows a move too |
| The missed task | You came too late | Wait: the change stays in the sidebar with **Undo**, and the reason stays in the table |
| | You pressed **Yes** by accident | Start `demo.bat` again and record only this part: wait 4 minutes and 30 seconds |
| The Sarvam products | GitHub is slow | Take a screenshot of the table beforehand |
| The end | The website is slow or offline | Take a screenshot of the home page beforehand. Open the website 2 minutes earlier, because the free server sleeps |

## Afterwards

In the demo, press **Settings → Delete my data**. That removes the demo's data and the key you typed there, and nothing of your own ADA. Then quit the demo and start your own ADA.

## What was checked

The run was played three times on a hidden desktop, with real YouTube Shorts in Chrome and a pretend Sarvam. [FINAL_REPORT.md](FINAL_REPORT.md) has the result. **Not tested:** your microphone, your touchpad, ADA's voice aloud, and these sentences with the real Sarvam. That is what your run without recording is for.
