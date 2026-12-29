# ADA: Anti Doom App

**ADA is a Windows app that plans your day from one sentence, locks Shorts and Reels after 3 scrolls, and moves what you miss, in your own language.**

Built for students, for the Sarvam Year-End Hackathon 2026.

**Demo video:** not recorded yet.

<!-- try -->
<!-- /try -->

## Download

You need Windows 11. **[Download ADA](https://anti-doom-app.vercel.app/download.html)** and open the file. It needs no administrator rights. Windows may warn that the publisher is unknown, because the file isn't signed. You can also start ADA [from the source code](#setup).

![The timetable, with goals for the week and the month under it. Micrograd was missed, so ADA moved it to 6:20 PM](docs/plan.png)

*Made-up data.*

## A day with ADA

1. **Say your day.** "Aaj Micrograd khatam karna hai, phir DSA." ADA turns it into a timetable, and you check it before it is saved.
2. **Scroll too far.** After 3 Shorts or Reels the feed locks for an hour, and ADA says "Yash, ADA here. Micrograd is waiting." Normal videos, posts and messages keep working. (Reels: tested on a copy of Instagram's pages, not on the real site yet.)
3. **Miss a task.** ADA finds the next free time, tells you why, and lets you undo it.
4. **Talk to her.** "I'm tired, move DSA to tomorrow." ADA does it and answers aloud. She asks before she drops anything.

ADA also knows a lecture from a distraction, shows your screen time and attention span, rings alarms, and has a small robot that reacts to what you do. [How ADA works](docs/how-it-works.md) has all of it.

## What each Sarvam product does

| Product | In ADA |
|---|---|
| **Sarvam 105B** | Turns your words into tasks, answers when you talk to ADA, and chooses how to move a missed task |
| **Dictate** | Writes down the plan you speak, without the "umm" and with your corrections. Tested live with a computer voice |
| **Saaras** | Writes down what you say to ADA in a talk, and takes over if Dictate can't |
| **Bulbul** | Speaks ADA's answers, the lock and the reminders, with your name and your task |
| **Prism** | Decides whether a video is study, and whether it helps with your current task |
| **Document AI** | Reads a photo or PDF of your class timetable |
| **Mayura** | Translated ADA's lines into ten Indian languages, once, before the release |
| **Voice Cloning** (beta) | Lets ADA speak with a voice that you record. Tested with a computer voice only |
| **Token Factory** (Gemma 4) | The backup if 105B is slow or down. Tested live on 28 December: planning, a missed task and talking |

The model suggests and ADA decides. Fixed rules check every choice: no overlaps, nothing outside your free hours, a High priority task is never dropped, and a time you chose never moves.

**Without a key or internet,** the lock, the timetable, moving tasks and the focus tracker still work.

## Setup

1. Open ADA. She asks for your name and your language.
2. Add a [Sarvam key](https://indus.sarvam.ai/key-management), or do that later in Settings. It is optional. The voice, the video check and planning from words need it.
3. ADA sits next to the clock. Click her icon to open the window. To stop her, right-click it and choose **Quit**.

**From the source code:** install Python 3.11 or later, then double-click `start.bat`.

**To see everything in a few minutes:** quit ADA, then double-click `demo.bat`. It shows a made-up day with short waits, has its own data, and starts the same way each time.

**To remove ADA:** uninstall it in Windows Settings → Apps. It asks whether to keep or delete your data.

## Privacy in short

- **ADA sees** which app or website is in front, its title, and when you last used the keyboard or mouse.
- **She never** records what you type, takes screenshots, listens by herself or saves full web addresses.
- **Your data stays on your laptop,** unless you make an account. An account keeps your tasks, goals and some settings online. **Friends** is off until you turn it on, and shows accepted friends a few totals, never what you did.
- **Sarvam gets** only what a feature needs, such as the title of a video or your spoken plan, and only if you add a key.
- **Your key** is in Windows Credential Manager. **Delete my data** in Settings removes it with everything else.

[PRIVACY.md](PRIVACY.md) has the details.

## More

- [How ADA works](docs/how-it-works.md), with its [limits](docs/how-it-works.md#limits) and [speed](docs/how-it-works.md#speed)
- [For developers](docs/developers.md): tests, building the app, and what each file does
- [The website](docs/website.md), [the server behind Try it now](docs/deploy.md) and [your own online copy](docs/sync.md)
- [What is new](CHANGELOG.md), [known problems](FLAWS.md), [security](SECURITY.md) and [why it is built this way](docs/DECISIONS.md)

ADA is free to use and change under the [MIT licence](LICENSE).
