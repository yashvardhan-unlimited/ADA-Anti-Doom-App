# The submission

Copy the parts that the form asks for. **Track: Stop Procrastinating.**

## In one sentence

ADA is an agent for Windows that plans your day from one spoken Hinglish sentence, locks Shorts and Reels after three scrolls, and moves the tasks you miss.

## In 50 words

ADA helps students who open one Short and lose an hour. Say your day in Hinglish, and Sarvam turns it into a timetable. After three Shorts the feed locks, and ADA names the task that waits. Miss a task, and ADA finds a new time, says why, and offers Undo.

## In 150 words

A timetable doesn't notice when you stop following it. An app blocker doesn't know what you should be doing. ADA joins the two.

You say your day the way you talk: "Aaj DSA padhna hai 2 ghante, phir gym 7 baje." Dictate writes it down, and Sarvam 105B turns it into tasks that you check. ADA counts Shorts and Reels. After three, only that feed locks. Lectures and messages keep working, and Bulbul's voice names the waiting task.

A bigger goal, such as "Finish the TOC syllabus by 31 January", becomes a plan of weeks. Miss a task, and ADA moves it, says why, and offers Undo. Or tell ADA: "DSA kal karte hain." Prism tells a lecture from a distraction.

The model suggests, and fixed rules decide: no overlaps, for example. The lock and timetable work without a key or internet. ADA never records your typing or takes screenshots.

## The problem, and who it is for

Students plan their day, open one Short in a break, and lose the hour and the plan with it. Blocking all of YouTube doesn't help, because their lectures are there too. ADA is for students in India who study on a Windows laptop and think in more than one language.

## What each Sarvam product does

| Product | In ADA | Tested with the real Sarvam |
|---|---|---|
| Sarvam 105B | Turns words into tasks, breaks a goal into weeks, answers in Talk to ADA, chooses how to move a missed task | Yes |
| Dictate | Writes down the plan you speak, without the "umm". "6 baje, nahi nahi, 7 baje" becomes 7 | **Yes, on 29 December,** with a computer voice, in Hinglish and English |
| Saaras | Writes down what you say in Talk to ADA, and takes over from Dictate | Yes, with a computer voice |
| Bulbul | Speaks the lock, the reminders and the answers | Yes |
| Prism | Decides whether a video is study, and fits the current task | Yes |
| Document AI | Reads a class timetable from a photo or PDF | Yes, with one photo of a made-up timetable. One wrong end time in 16 classes. No PDF yet |
| Mayura | Translated ADA's lines into ten languages once, before the release | Yes. No native speaker has checked them |
| Voice Cloning (beta) | ADA speaks with a voice that you record | **Yes, on 29 December,** with Yash's own voice. It narrates the demo video |
| Token Factory (Gemma 4) | Backup if 105B is slow or down | **Yes, on 28 December.** It planned a day, moved a missed task and answered in a chat, once each. 105B was told to fail for this; a real failure of 105B hasn't been seen. You may tick it in the form |

**Talk to ADA is ADA's own voice agent,** built with Saaras, Sarvam 105B and Bulbul. It isn't Sarvam's product "Voice Agents".

In the form, don't tick Voice Agents or Cowork: ADA doesn't use them. **Tick Content Studio only after `scripts/dub_video.py` has dubbed the demo video.** Until then it was tested only with a pretend Sarvam. It is a tool for the video, and not a part of the app.

## What is original

- **It locks the feed and not the browser,** in Chrome, Edge and Brave, in every account and in incognito, without an extension.
- **The lock knows your timetable.** It names the task that is waiting.
- **Missing a task is normal.** ADA replans, says why, and every change has an Undo.
- **The model never has the last word.** Fixed rules check each suggestion, and take over if Sarvam can't be reached.
- **ADA speaks like its users:** Hinglish, English and ten Indian languages.

## Known limits

- Windows 11 only, and Chrome, Edge or Brave. **ADA starts on the laptop, and Android is next.** On a phone, My ADA shows and changes the timetable in the browser, but can't lock a feed.
- Reels were tested on a copy of Instagram's page addresses, not on the real site.
- The installer isn't signed, so Windows warns about an unknown publisher.
- [FLAWS.md](../FLAWS.md) lists every known problem.

## The video on YouTube

**Title:** ADA: Anti Doom App | Sarvam Year-End Hackathon 2026

**Description:**

> ADA is an agent for Windows that plans your day from one spoken Hinglish sentence, locks Shorts and Reels after three scrolls, and moves the tasks you miss.
>
> Website and download: https://anti-doom-app.vercel.app/
> Code: https://github.com/yashvardhan-unlimited/ADA-Anti-Doom-App
>
> Built with Sarvam 105B, Dictate, Saaras, Bulbul, Prism, Document AI, Mayura, Token Factory and Voice Cloning. The narrator is an AI copy of my own voice, made with Sarvam Voice Cloning. The tasks are made up, and the Shorts feed is a simulation.

## Links

| What | Link |
|---|---|
| Code | https://github.com/yashvardhan-unlimited/ADA-Anti-Doom-App |
| Website | https://anti-doom-app.vercel.app/ |
| Download | https://anti-doom-app.vercel.app/download.html (works after the release, step 5 of [GO_LIVE.md](GO_LIVE.md)) |
| Try it now | Not online yet, so leave it out |
| Video | _paste the link here_ |
