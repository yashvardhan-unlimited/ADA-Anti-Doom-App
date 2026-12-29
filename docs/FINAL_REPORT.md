# Final report

Written on 28 December 2026. Branch: `release-1.2`, merged into `main` on 28 December when Yash asked for it. Nothing was published or changed at Render, Vercel or Supabase.

## 1. State

| Job | State |
|---|---|
| 1. Plans at any hour | Done, on the website and in the app. The plans are below. GitHub's tests were red for a while after this job, because one new test needed Indian time. Fixed |
| 2. Token Factory for real | **Done, after the merge.** 3 live calls, all passed: Gemma 4 planned a day (2.5 s), moved a missed task (0.4 s) and answered in a chat (0.6 s). 105B was told to fail for this test. I also fixed one likely fault before it |
| 3. The same demo every time | Done. Three full runs in a row were the same: the start, the plan, the lock after 3 scrolls, the talk, the missed task with its reason, and Undo. Only the clock times differ. Run 3 replaced a demo that was still running. On a hidden desktop, with real Shorts in Chrome and a pretend Sarvam |
| 4. Website and server | Done, and off. "Try it now" has one switch, checked at 360 and 1280 pixels: off, on, while the server wakes, and with no server |
| 5. Version 1.2.0 | Done. `ADA-Setup.exe` is in `D:\ADA\build\accounts\dist`, and its SHA-256 in the release notes. Under a test name it passed a fresh install without a key, the update from 1.1.0 with all data, and uninstalling with both answers. **1 hour with test data:** 2,333 requests, none failed, no crash. Memory went from 90 to 95 MB, and ADA used 5% of one core. The log has 49 warnings, all because my pretend voice gave answers that ADA can't use |
| 6. Final check | Done, all lines ticked. 2,218 Python and 15 JavaScript tests pass here, and GitHub Actions is green. **Merged into `main` on 28 December, because you asked for it** |
| 7. Submission | Done: [submission.md](submission.md) |
| After the jobs, 29 December | **Speak** uses Sarvam Dictate, and Saaras takes over if it fails. 4 live calls with 3 recordings of a computer voice, in the format of ADA's window, in Hinglish and English. All 10 live calls are used. The installer was built again: under a test name it passed a fresh install, Speak without internet, and uninstalling. The update from 1.1.0 and the 1-hour run were done with the build before this one. The website shows the robot. 2,231 Python tests |

**The plans of Job 1,** the same from ADA's rules and from a pretend 105B. "Aaj DSA padhna hai 2 ghante, phir gym 7 baje. Kal 5 baje tak lab report submit karni hai":

| Typed at | DSA | Lab report | Gym |
|---|---|---|---|
| 8 AM | today 9 AM | today 11:10 AM | today 7 PM |
| 1 PM | today 1 PM | today 3:10 PM | today 7 PM |
| 7:55 PM | today 7:55 PM | today 10:05 PM | tomorrow 7 PM. ADA says: "7 PM has passed today, so ADA suggests tomorrow at 7 PM" |
| 11:30 PM | tomorrow 9 AM | tomorrow 11:10 AM | tomorrow 7 PM, with the same words |

From 4 PM on, the examples on the website are about tomorrow.

## 2. My hand test

Most important first. Steps 1 to 5 are quickest in the demo: quit your own ADA, then start `demo.bat` in `D:\ADA` and save your key once in its Settings.

| | Do this | You should see |
|---|---|---|
| 1 | Shorts in Chrome: scroll 3 times with the **touchpad** | The feed locks, ADA speaks, and the card names a task. Normal videos still play |
| 2 | **Speak** on the Timetable: "Aaj DSA ek ghanta, phir notes tees minute" | Your words in the box, then two tasks after **Fill the table** |
| 3 | **Talk to ADA**: "DSA kal karte hain", then **Send** | Her answer aloud, and DSA on tomorrow's page |
| 4 | Wait until 4 minutes and 30 seconds after the start. Don't answer "Did you finish Micrograd?" | "Micrograd moved to …" with a reason. **Undo** brings it back |
| 5 | A full-screen video, then a second Shorts scroll after the lock | No card over the full-screen video. The feed is still locked |
| 6 | Your own Instagram: 3 Reels | The same lock. Messages and posts still work |
| 7 | A real call, in WhatsApp or Meet, with ADA running | ADA is silent and the robot goes away. Both come back after the call |
| 8 | Install `ADA-Setup.exe` over 1.1.0. Restart the laptop. Then quit ADA from her icon | Your tasks are all there. Type your Sarvam key in **Settings** once, because the installed ADA doesn't read `D:\ADA\.env`. ADA starts with Windows only if you chose that. After **Quit** nothing stays locked |
| 9 | Nothing to do: the live check of the backup passed on 28 December | You may tick Token Factory in the form |

## 3. What to do next, in order

1. The hand test above.
2. [GO_LIVE.md](GO_LIVE.md): start at section 3. The server at Render, the switch, the release. The merge is done.
3. [demo-script.md](demo-script.md): record the video.
4. [submission.md](submission.md): fill in the form. **It closes at 12 AM on 30 December.**

These links work only after you go live: the file on the Download page (after the release), and `try.html` (after the switch). The key page of Sarvam refuses automatic checks, so I couldn't test that link.

## 4. Problems that are left, most harmful first

1. **Instagram Reels were never tried on the real site,** only on a copy of its page addresses.
2. **Gemma 4, the backup, has answered for real only three times,** with 105B told to fail. If it doesn't answer one day, ADA's own rules take over up to 8 seconds later.
3. ADA hasn't been in a real call yet, and may not notice that you share your screen without a microphone.
4. Windows warns about an unknown publisher, because the installer isn't signed.
5. Your email address stands in every commit, so it is public. Apart from that and your name, I found no personal data and no key in the code, its whole history, the pictures or the installer. Changing the commits would mean rewriting the history, so I left them.
6. The free server sleeps after 15 minutes. The first visitor waits about a minute, and the page says so.

[FLAWS.md](../FLAWS.md) has the smaller ones.

## 5. Choices made for you

- **The merge comes before Render** in GO_LIVE.md. "Try it now" is off, so this is safe, and Render then only needs `main`.
- **The demo has its own key.** You type it once in the demo's Settings. It asks you to quit your own ADA, because both would lock the same feed.
- "Class 10 to 12", typed at 11, stays today, because it is going on. A usual time that ADA only guesses, such as gym at 6 PM, is dropped once it has passed.
- The backup stays on. It is only asked when 105B has failed.

## 6. Not tested

- Your microphone, touchpad and loudspeaker, real Instagram, a real call, a restart of Windows, a second monitor, a full drive
- Render itself, and Try it now with the real Sarvam
- The new rule about passed times with the real Sarvam, and Gemma 4 during a real failure of 105B
