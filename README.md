# ADA: Anti Doom App

**ADA is an agent for Windows against procrastination. It plans your day from one sentence, locks Shorts and Reels after 3 scrolls, and moves what you miss, in your own language.**

For the Sarvam Year-End Hackathon 2026. Track: **Stop Procrastinating**.

**Demo video:** not recorded yet.

<!-- try -->
<!-- /try -->

## Download

You need Windows 11. **[Download ADA](https://anti-doom-app.vercel.app/download.html)** and open the file. Windows may warn that the publisher is unknown, because the file isn't signed. You can also start ADA [from the source code](#setup).

![The timetable, with goals for the week and the month under it. Micrograd was missed, so ADA moved it to 6:20 PM](docs/plan.png)

*Made-up data.*

## Why another planner?

A timetable doesn't notice when you stop following it, and an app blocker doesn't know what you should be doing. ADA knows both.

- **ADA acts.** Miss a task, and it has already found a new time.
- **ADA locks the feed, not the browser,** and needs no extension.
- **The model never has the last word.** Sarvam 105B suggests, and fixed rules check it.

## A day with ADA

1. **Say your day.** "Aaj Micrograd khatam karna hai, phir DSA." You check the timetable before it is saved.
2. **Scroll too far.** After 3 Shorts or Reels the feed locks for an hour, and ADA says "Yash, ADA here. Micrograd is waiting." Normal videos, posts and messages keep working. (Reels: tested on a copy of Instagram's pages, not on the real site.)
3. **Turn a resolution into a plan.** "Finish the TOC syllabus by 31 January." Sarvam 105B writes exact tasks for each week. The next 7 days go into your free time.
4. **Miss a task.** ADA finds the next free time, tells you why, and lets you undo it.
5. **Talk to ADA.** "I'm tired, move DSA to tomorrow." ADA does it and answers aloud. It asks before it drops anything.

ADA also shows your screen time and attention span, rings alarms, and has a small robot. [How ADA works](docs/how-it-works.md) has all of it.

## What each Sarvam product does

| Product | In ADA |
|---|---|
| **Sarvam 105B** | Turns your words into tasks, breaks a goal into weeks, answers when you talk to ADA, and chooses how to move a missed task |
| **Dictate** | Writes down the plan you speak, without the "umm" and with your corrections. Tested live with a computer voice |
| **Saaras** | Writes down what you say to ADA in a talk, and takes over if Dictate can't |
| **Bulbul** | Speaks ADA's answers, the lock and the reminders, with your name and your task |
| **Prism** | Decides whether a video is study, and whether it helps with your current task |
| **Document AI** | Reads a photo or PDF of your class timetable |
| **Mayura** | Translated ADA's lines into ten Indian languages, once, before the release |
| **Voice Cloning** (beta) | Lets ADA speak with a voice that you record. My own recorded voice narrates the demo video |
| **Token Factory** (Gemma 4) | The backup if 105B is slow or down. Tested live on 28 December: planning, a missed task and talking |

The fixed rules: no overlaps, nothing outside your free hours, a High priority task is never dropped, and a time you chose never moves.

**Without a key or internet,** the lock, the timetable, moving tasks and the focus tracker still work.

## Setup

1. Open ADA. It asks for your name and your language.
2. Add a [Sarvam key](https://indus.sarvam.ai/key-management), now or later. ADA's voice and planning from words need it.
3. ADA sits next to the clock. Click its icon to open the window. To stop ADA, right-click it: **Quit**.

**From the source code:** install Python 3.11 or later, then double-click `start.bat`.

**To see everything in a few minutes:** quit ADA, then double-click `demo.bat`. It shows a made-up day with short waits and its own data.

**To remove ADA:** Windows Settings → Apps.

## Privacy in short

- **ADA sees** which app or website is in front, its title, and when you last typed or moved the mouse.
- **ADA never** records what you type, takes screenshots, listens by itself or saves full web addresses.
- **Your data stays on your laptop,** unless you make an account. An account keeps your tasks, goals and some settings online.
- **Sarvam gets** only what a feature needs, such as the title of a video or your spoken plan, and only if you add a key.
- **Your key** is in Windows Credential Manager. **Delete my data** in Settings removes it with everything else.

[PRIVACY.md](PRIVACY.md) has the details.

## More

- [How ADA works](docs/how-it-works.md), with its [limits](docs/how-it-works.md#limits) and [speed](docs/how-it-works.md#speed)
- [For developers](docs/developers.md): tests, building the app, and what each file does
- [The website](docs/website.md), [the server behind Try it now](docs/deploy.md) and [your own online copy](docs/sync.md)
- [What is new](CHANGELOG.md), [known problems](FLAWS.md), [security](SECURITY.md) and [why it is built this way](docs/DECISIONS.md)

ADA is free to use and change under the [MIT licence](LICENSE).
