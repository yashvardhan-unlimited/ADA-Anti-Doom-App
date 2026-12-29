# Privacy

ADA runs on your laptop and keeps what it knows there. There is no advertising and no analytics. An account is optional: without one, your tasks stay on your laptop. With one, your tasks, goals and some settings are also in an online database, see below.

## What ADA looks at

| What | Why | How long it is kept |
|---|---|---|
| The app or website in front, once per second | Screen time, the Guard, study sessions | The name and the times, 90 days. You can turn this off |
| The titles of windows, only during a study session | Your study history | Until you delete it |
| YouTube videos you open: title, channel | To tell a lesson from a distraction | Until you delete it |
| Which app plays a video or music, or is paused | So a lecture doesn't count as "away", and for the robot's headphones. ADA never listens to the sound | Not kept |
| When you last touched the keyboard or mouse | To know if you are there, and that you are typing. Windows gives only the time, not the key | Not kept |
| Where the mouse is | The robot looks at it | Not kept |
| Whether any app uses the microphone or shows your screen, from Windows' own lists. ADA doesn't listen for this | So ADA doesn't talk into a call, and the robot hides | Not kept |
| Whether the app in front is a reader, or an address ends in `.pdf` | The robot reads along. It doesn't look at the book's title or text | Not kept |
| The laptop's battery, and whether it is plugged in | The robot shows it | Not kept |

In an incognito window ADA keeps only "private window" and the time.

## What ADA never does

- It never records which keys you press. While the feed is locked and Shorts is in front, it checks only for the mouse wheel, Up, Down, Page Up and Page Down in that window.
- It never takes screenshots.
- It never listens by itself. The microphone is on only after you press **Speak** (at most 28 seconds), **Talk to ADA** or **Reply** (at most 20 seconds), and ADA shows it. The recording isn't saved.
- It never keeps full web addresses.

## What leaves your laptop

**To Sarvam, only if you add a key.** Each call goes straight from your laptop to Sarvam, with your own key.

| When | What is sent |
|---|---|
| You open a YouTube video, not in incognito | Its title, its channel and your current task |
| ADA speaks a new line | The line, which can hold your name, the robot's name and a task |
| You press "Fill the table" | The text you wrote |
| You add a line with words ADA doesn't know | The name of that task |
| You press "Speak" | Your voice recording, to Sarvam Dictate. If that fails, the same recording once more, to Saaras |
| You choose a photo or PDF of your class timetable | A photo is drawn again first, so that the place and time stored in it don't go along. A PDF goes as it is. Sarvam keeps files for up to 8 days, and I found no way to delete them earlier. ADA keeps nothing |
| You talk to ADA | Your voice recording. Then the words, the last 6 turns of the talk (also the card that you reply to), today's tasks (names, times, priorities, whether they are done), your free time and study time today, and the type of the app in front, such as "games". Not its name, no titles and no notes |
| She answers | Her answer, to turn it into her voice. ADA doesn't keep that file |
| You record a real voice for ADA and press "Send to Sarvam" | The recording: first to Saaras, to check that you said "I agree that ADA may use my voice", and then to Voice Cloning. Sarvam keeps the recording and the voice made from it until you delete them. ADA keeps only the number of that voice and the name you gave it, never the recording. Sarvam doesn't get that name |
| ADA speaks with that voice | The same words as with her normal one |
| You miss a task | Your open tasks (names, times, lengths, priorities) and your free time |
| Sarvam 105B is too slow, is down or makes no sense, when you talk to ADA, press "Fill the table" or miss a task | The same words once more, to Gemma 4 in Sarvam's Token Factory. That is an open-weight model that Sarvam runs. Your words go to Sarvam and to nobody else. ADA tells you when it was the one that answered |

**To an online database, only if you sign in** on the Account page: your tasks with times, notes and links, your goals, and settings such as your name, language and free hours. Also your email and password. ADA doesn't keep the password, and the sign-in is in Windows Credential Manager. If you tick "Show today's numbers on the website", also your scrolls left, when the lock ends, and minutes of study, screen time and attention span for today, once a minute. Never your Sarvam key, the names of apps and websites, videos, recordings or alarms.

After you sign out, ADA keeps a list of short codes on this laptop that tell her what changed since then. Your email isn't in it, and "Delete my data" deletes it.

The database is at [Supabase](https://supabase.com/privacy). ADA's developer runs it and could read it. With a [Supabase project of your own](docs/sync.md), only you can. "Delete my account" in My ADA deletes everything online. "Delete the online copy" in the app deletes your tasks there, but not the account. "Delete my data" only deletes what is on this laptop.

**Friends** is off until you turn it on, and needs an account.
- **An accepted friend sees only:** your display name, study minutes, scrolls, finished tasks and streak, for today and this week, and the points that come from them. The page shows you this before you turn it on.
- **A friend never sees** the names of tasks, goals, videos, apps or websites, your email, or at what time you did something.
- **Someone whose friend code you try** sees your display name in your request, if the code is right. A person you block or don't accept gets no message, and nobody is told whether a code exists.
- **What ADA sends online,** every 5 minutes while Friends is on: the numbers of the last 8 days, never from before the day you turned it on, a random name for the laptop, and how far your clock is from world time. Also which minutes of the day you studied, so that two laptops don't count the same minute twice. Friends never get those minutes, but the person who runs the database could read them.
- **How long it stays:** the minutes of the day for 8 days, the daily totals for 60, and when you tried a friend code for an hour. Old entries are deleted when anyone's ADA next connects.
- **"Hide me this week"** deletes this week's numbers online at once. **"Turn Friends off"**, "Delete the online copy" and "Delete my account" delete your name, code, friends and numbers online. Only two things stay after "Turn Friends off": the times of your tries of the last hour, and that someone else blocked you, with the name you had then. Deleting the account deletes those too. "Delete my data" and signing out only stop sending, so turn Friends off first if the numbers should go too.
- **On this laptop** ADA counts your scrolls per day for 8 days, only while Friends is on.
- Sarvam gets nothing of it, not even your friends' names.
- While Friends is off and you are signed in, ADA asks the database once an hour whether another laptop of yours turned it on.

**The website** has no tracking and no cookies. My ADA remembers your sign-in in that browser tab, or on the device if you tick "Stay signed in". The browser also remembers if you chose the Dark or the Classic look. The Download page asks GitHub for the newest version. Vercel hosts the pages and sees your internet address, as every host does.

**Try it now** on the website sends what you write there to ADA's small server at Render, and from there to Sarvam AI. ADA doesn't save it: the plan is only in that browser tab. The server counts requests for each internet address, in memory only, until midnight. It sleeps when nobody visits, so the home page and the Try page call it to wake it. Render then sees your internet address too.

What Sarvam does with it is in [Sarvam's own privacy policy](https://www.sarvam.ai/privacy-policy).

**To GitHub, once a day.** ADA asks for the number of the newest release. It sends nothing about you, but GitHub sees your internet address, as every website does. You can turn this off in Settings → Updates.

Nothing else is sent.

ADA keeps the last 6 turns of a talk only in memory, for 10 minutes. She never saves them.

## Where it is

Everything is in `%LOCALAPPDATA%\ADA` on your laptop, with a copy for each of the last 7 days. It isn't encrypted, so anyone who can use your Windows account can read it. Your Sarvam key is kept apart, in Windows Credential Manager.

- **Take it with you:** Settings → Export my data. The file never holds your key.
- **The demo** (`demo.bat`) has made-up data and a key of its own, in the folder `ADA demo` next to ADA's. "Delete my data" in the demo removes both.
- **Delete it:** Settings → Delete my data. This also deletes the daily copies, voice files and your key, and your recorded voices at Sarvam. If Sarvam can't be reached then, ADA says so. **Uninstalling doesn't delete a recorded voice at Sarvam:** open Voices, press "Change" below each one and delete it first. When you uninstall ADA, it asks whether to keep or delete your data. Files that you exported stay where you saved them.

## Problem reports

ADA never sends a report by itself. **Copy a problem report** in Settings shows you the whole text first: ADA's version, the version of Windows, settings such as the language and the theme, what works, and where recent errors happened. It never holds tasks, apps, titles, your name or your key.

The file `ada.log` in ADA's folder can hold more, such as a part of a title. Don't post it in public.
