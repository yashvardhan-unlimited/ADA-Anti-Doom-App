# ADA: Anti Doom App

**ADA is a voice agent that plans my day, knows whether I'm studying or drifting, and brings me back in my own language.**

It is a Windows app for students, built for the Sarvam Year-End Hackathon. You say *"Aaj Micrograd khatam karna hai, phir DSA"* and get a timetable. Scroll too many Shorts and the feed locks, and ADA says *"Yash, ADA here. Micrograd is waiting."* Miss a task and ADA moves it, tells you why, and lets you undo it.

![The timetable is a sheet, with goals for the week and the month under it. Micrograd was missed, so ADA moved it to 6:20 PM](docs/plan.png)

![All tasks in one list](docs/tasks.png)

![ADA's cards: a lesson that isn't for this task, the feed is locked, did you finish, and your day changed](docs/cards.png)

![Screen time: today's total, attention span, the hours of the day and the last week](docs/screen.png)

![Alarms: wake up on weekdays, and one for tonight](docs/alarms.png)

![The robot: its panel with a new task, and its 15 heroes](docs/robot.png)

The pictures show made-up data.

## What it does

- **Locks YouTube Shorts and Instagram Reels after 3 scrolls** for an hour. Both share one count. You can choose 1 to 20 scrolls and 15 minutes to 4 hours. It works in Chrome, Edge and Brave, in every account and in incognito. There is nothing to add to the browser.
- **Checks whether a video is for study.** ADA stays quiet for a lecture that helps with your task and speaks up for a distraction. A lesson about something else is "Study, but not for this task".
- **Keeps your tasks and your timetable.** Give a task a start, a deadline or both, tick it off when it's done, and see the week at a glance. Classes can repeat every week.
- **Keeps your goals in sight.** Goals for the week, goals for the month and things to keep in mind stand under the timetable. What you don't finish comes along, and ADA reminds you once a day.
- **Turns your words into a timetable,** typed or spoken, in English, Hinglish and [ten Indian languages](#languages).
- **Rearranges the day when you miss something.** You can undo every change.
- **Shows your screen time and attention span** for today and the last 7 days, by hour, app and website.
- **Guards your tasks while you have fun.** ADA stays quiet as long as there is time to spare, says when you need to stop, and has daily limits for social media, games and more.
- **Rings alarms,** once or on the days you choose. A task can ring when it starts.
- **Talks with you.** Press a button, say "I'm tired, move DSA to tomorrow", and ADA answers aloud and does it.
- **Has a small robot on your screen.** It shows your scrolls and your task, and you can tell it what to do, so you rarely need to open ADA.
- **Measures your study sessions:** effective study time, streaks, recovery time and your biggest distraction.

## What each Sarvam product does

| Product | In ADA |
|---|---|
| **Prism** | Decides whether a video is study, and whether it helps with your current task |
| **Bulbul** | Speaks: ADA's answers, the lock, reminders and changes, with your name and your task |
| **Sarvam 105B** | Answers when you talk to ADA, turns your words into tasks, picks the type of a line ADA doesn't know, and chooses how to rearrange a missed one |
| **Token Factory** (Gemma 4) | The backup: gets one try if 105B is too slow, is down or makes no sense. ADA says when it answered. Tested with a pretend Sarvam only |
| **Saaras** | Writes down what you say to ADA, or a plan that you speak, and hears which language it is |
| **Document AI** | Reads a photo or PDF of your class timetable |
| **Voice Cloning** (beta) | Lets ADA speak with voices that you record, if you want that |
| **Mayura** | Translated ADA's lines once, before the release. Your copy never calls it |

The model suggests and ADA decides. Every choice, also from the backup, is checked against fixed rules: no overlaps, nothing outside your free hours, High is never dropped or shortened, and a time you chose never moves. If Sarvam doesn't help or a choice breaks a rule, ADA rearranges the day by itself.

**Without a key or internet**, the lock, the timetable, rearranging and the focus tracker still work. The voice, the video check and planning from words need a key.

## Get ADA

You need Windows 11.

**The app:** download `ADA-Setup.exe` from [Releases](https://github.com/yashvardhan-unlimited/ADA-Anti-Doom-App/releases) and open it. It adds ADA to the Start menu and needs no administrator rights. Windows may warn that the publisher is unknown, because the file isn't signed. If you would rather not run it, or if there is no release yet, use the source code instead.

**From source:** install Python 3.11 or later, then double-click `start.bat`. To build the app yourself, run `scripts\build.bat`. It needs [Inno Setup 6](https://jrsoftware.org/isinfo.php) and makes `dist\ADA-Setup.exe`.

The first time, ADA asks for your name, your language and a [Sarvam key](https://indus.sarvam.ai/key-management). The key is optional, and you can add it later in Settings. ADA then sits in the system tray, where its icon shows how many scrolls are left. Click the icon to open ADA's window. Closing the window leaves ADA running, so the Shorts limit still works. To stop it, right-click the tray icon and choose Quit.

**To remove ADA,** uninstall it in Windows Settings → Apps. That stops ADA and asks whether to keep or delete your data.

**To see everything in a few minutes,** double-click `demo.bat`, or set `ADA_DEMO=1` before you start ADA. The lock, breaks and reminders become shorter, and the dashboard says "Demo mode". Only the timings change.

**The website** in `web/` has a home page, the download and My ADA. It is online at **https://anti-doom-app.vercel.app/**, and [docs/website.md](docs/website.md) says how. `cloud/` is an extra service where anyone can try the planner without Windows, see [docs/deploy.md](docs/deploy.md).

## How it works

### The limit for Shorts and Reels

- The first Short is free. Each move to a new Short is 1 scroll, and going back to one already seen is free.
- After 3 scrolls in 60 minutes, the feed locks for 60 minutes. The current Short still plays, and the next ones stop coming: if you swipe on, ADA slides back to it. **Settings** has other numbers for both. A new choice never shortens a lock that is already running.
- While locked, a Short opened from search or a link still plays, but it can't be scrolled on from. If you open the Shorts feed itself, "Feed locked" stands where the video would be. The rest of YouTube works as usual.
- **Instagram Reels** follow the same rules. A Reel from a link or a message plays, and scrolling on counts. While locked, ADA pauses the next Reel and covers only the Reel. Posts, stories and messages always work.
- Normal YouTube videos are not affected, and you can always switch tabs or close them.
- **ADA never closes a tab, a window or an app by herself.** "Start task" and "Back to my task" pause the video and open your task's link in a new tab, or the timetable. Only "Close this tab" closes one.
- Quitting ADA during a lock takes 2 minutes.

### The timetable

**Say or write your whole day** at the top of the Timetable. Press Speak or type, and Sarvam fills the table. You check it before anything is saved. Late at night, when no free time is left, ADA offers to plan tomorrow.

**Add your classes from a photo or PDF** of the timetable, with the link below that box. Sarvam Document AI reads it, and you check every class before it is saved. Each one repeats every week. In a test with a tilted photo of a made-up timetable, all 16 classes were found with the right day and start, and one had a wrong end. The file goes to Sarvam, who keeps it for up to 8 days, and it costs about ₹1 per page.

The timetable itself is a sheet. Press **Add line**, type into the columns and press Enter. The next line opens by itself. Tab goes to the next column, and leaving the line saves it too.

**ADA fills in the type and the time while you type the name,** the way Google Forms picks the answer type from your question:

| You type | Type | What ADA fills in |
|---|---|---|
| wakeup | **Start**: happens at one time | 7:00 AM |
| study from 9 am to 3 pm | **Event**: goes on for a while | 9:00 AM to 3:00 PM, 6h |
| finish your homework by 10 pm | **Deadline**: has to be ready by then | Due at 10:00 PM |

- Green values are guesses. Change any of them, and what you fill in yourself stays.
- If there is no usual time, as in "call Rohan", the cell stays empty and ADA asks you to fill it.
- If the time has already passed today, the line goes to tomorrow, and ADA says so.
- Hinglish works too: "kal subah 6 baje uthna", "11 se 1 baje DSA", "assignment kal tak", "2 din mein".
- "in 3 hours" is a start time, "3 hours" is a length, and "next Friday" is the Friday of next week.
- ADA knows common words by itself and remembers what you added before. For other words it asks Sarvam 105B, if you have a key.

What ADA does with each kind of line:

| You give | What ADA does | If you miss it |
|---|---|---|
| Only a name | Finds a free hour today | It moves to the next free time |
| A start time | Keeps that time | It moves to the next free time |
| A deadline | Splits the work into blocks before the deadline | The rest is planned again before the deadline |
| A start time and a deadline | Keeps that time | It moves, but never past the deadline |
| A line of type Start | Reminds you at that time, such as "Wake up 7:00" | It is marked missed |

- **Click any cell** to change it. The three dots have the rest: repeat, alarm and link. Turn on the alarm there if a wake-up should ring.
- **Delete a task** with the bin at the end of its row, also in All tasks and for completed tasks. **Undo** brings it back. It is in the sidebar, where the last change stands. For a repeating task, ADA asks if you mean this one or all later ones too.
- **All tasks** lists everything by day. Tick the circle to complete a task, and untick it if it isn't done after all.
- **Week** shows seven days. Click a free spot to add something there, and drag a task to give it another time.
- A time you choose stays. ADA places everything else in your free hours, which you set in Settings.
- When a task ends, ADA asks if you finished. With no answer in 5 minutes, it looks at your study time. If you studied for at least half of the task, the row says "Check this". Otherwise it counts as missed.
- When time is short, High is protected, Medium may become shorter, and Low may be dropped. ADA moves a task at most 3 times by itself, then asks you.

### Talk to ADA

Press **Talk to ADA** in the sidebar or in the menu of the tray icon, or **Reply** on a card. A red dot and a countdown show that the microphone is on. Say what you want and press **Send**. It goes off by itself after 20 seconds.

- "Gym is done, what's next?" · "Yaar, DSA kal shaam ko 6 baje kar doon?" · "I don't feel like studying."
- **She can** start, move, finish, snooze, add and drop a task, and start or stop a study session. The rules of the timetable check every change, and **Undo** takes it back.
- **She asks first** before dropping anything, and when she isn't sure what you mean. No answer changes nothing.
- **She can't** unlock the feed, change a limit or see your other days.
- **Talk** and **Close** stop her voice at once.
- She is an AI and can misunderstand you. The card shows the words she heard and what really changed.

It needs your Sarvam key and the internet, and stays off while you are in a call.

### Languages

![One card in English and in each of the ten languages](docs/languages.png)

Choose the language of ADA's voice and cards the first time or in Settings: **English, Hinglish, Hindi, Bengali, Tamil, Telugu, Kannada, Malayalam, Marathi, Gujarati, Punjabi and Odia**. Plans may be in any of them, whatever you chose, and your task names stay in your own words and script. ADA's menus are in English.

**Two laptops, or a phone?** Make an account on the **Account** page. This is **Beta**, and ADA can't send you a new password yet. Tasks, goals and settings are then the same on all your laptops, and [My ADA on the website](docs/website.md) shows them on any device. You don't need an account: without one, everything stays on your laptop. *Tested with two copies of ADA, a browser and a real Postgres database. Making an account in the real Supabase isn't tested yet.*

**Choose her voice** on the **Voices** page: women's and men's voices from Sarvam for each language (for Punjabi only men's), with a button to listen first. You also choose there:

- **The language,** the same as in Settings.
- **Woman or man.** The words change too: "Nova bol rahi hoon" or "Nova bol raha hoon".
- **Emotion:** calm, natural or expressive. Unless it is calm, an answer in a voice chat can sound happy, excited, gentle or serious.
- **Speed,** from 0.7× to 1.5×.

English and Hinglish also have **Jarvis style**: a calm, polite butler. It uses Sarvam's own voices and copies no actor. You can also **keep up to 20 recorded voices** there, give them names and switch between them. The one you choose speaks everywhere, also when you talk to ADA.

To record one, the person ticks a box and reads aloud "I agree that ADA may use my voice." and a few more words. ADA says if the recording is noisy, too loud or too short, and you can listen to it. Only when you press **Send to Sarvam** does Voice Cloning (beta) make an AI voice from it. ADA marks it as "AI voice", takes no files, and uses her normal voice if it fails. Deleting one removes it here and at Sarvam. *Tested with the real Sarvam and a computer voice: made in about 3 seconds, and it spoke English and Hindi. A real person's voice hasn't been tested yet.*

- **How they were tested:** in each of the ten, Bulbul spoke a plan with "tomorrow at 6 PM", "in the morning" and "2 hours", Saaras wrote it down and 105B found the right times. No person has spoken to ADA in them yet.
- **Native speakers haven't checked the lines yet.** If you speak one, [docs/language-check.md](docs/language-check.md) has every line with its English meaning.
- Short names such as DSA can be misheard. In the test it became "TSA" in Hindi and "DSC" in Odia. You check every plan before it is saved.

### Goals

- **This week's goals** and **This month's goals** belong to the week and month of the day you are looking at, so you can also plan the next one.
- A goal you don't finish stays, with the day it is from. The small calendar button puts it into the timetable.
- **Keep in mind** is for anything else. A line stays until you tick or delete it.
- Once a day, when you start using the laptop, a card shows what is still open.

### Alarms

Choose a time, a name, the days and one of 10 sounds. A window in the middle of the screen stays until you press **Stop** or **Snooze**. After 5 minutes without an answer it goes quiet, and ADA tells you that you missed it.

**Alarms ring only while ADA is running and the laptop is awake.** Don't depend on them to wake you if the laptop sleeps at night.

### The robot

It lives above the taskbar. Drag it anywhere, and it remembers the place. Its battery shows how many scrolls you have left.

![Every reaction of the robot](docs/robot-sheet.png)

| You | The robot |
|---|---|
| Type | Taps on a tiny keyboard, faster when you are faster. After 10 minutes its eyes glow. When you stop, it stretches its fingers |
| Play music | Puts on headphones and nods. It keeps them on while you type |
| Read a PDF or a book | Puts on glasses and reads too |
| Watch a lesson | Sits down with a notebook |
| Watch a film | Eats popcorn. When a task is at risk, it looks at its watch |
| Play a game | Holds a controller. Near your limit, it looks at the clock |
| Scroll Shorts or Reels | Loses a bar of its battery each time, and looks more worried |
| Get locked | Walks to the middle with an empty battery |
| Switch apps more than 8 times in 2 minutes | Gets dizzy |
| Do nothing | Yawns after 2 minutes and sleeps after 5, unless a video is playing |
| Come back | Wakes up, blinks and waves |
| Finish a task | Jumps. For a High priority task it raises a flag |
| Study for 25 minutes without drifting | Shows a full battery and a thumbs up |
| Plug in, or run low on battery | Shows a plug, or a low battery |
| Work late, after your free hours | Wears a sleeping cap and holds a lamp |
| Stroke its head | Purrs |
| Drag it, and shake it | Dangles, and gets dizzy |

It hides during calls, while you share your screen, and behind films and games in full screen. ADA can't notice every way of sharing a screen, so hide it yourself when it matters.

**Click it and type what you want,** then press Enter:

- `study DSA 5 to 7 pm`, `finish homework by 10 pm`, `wake me at 6:30`
- `done DSA`, `delete homework`, `undo`
- `what's next`, `scrolls left`, `screen time`
- `start studying`, `open alarms`, `goal: finish unit 3`, `remember exam form`

You can also tick off your next tasks there. The robot takes the keyboard only when you click into its text box, and gives it back afterwards. While you type there, a locked feed stays locked.

The **Bot** page has the classic robot and 15 costumes: Iron, Doom, Spider, Cyclops, Panther, Captain, Thunder, Giant, Claws, Mercenary, Sorcerer, Titan, Trickster, Symbiote and Tree. They are ADA's own drawings, inspired by comic book heroes. ADA is a student project and isn't connected with or approved by Marvel or any other owner of those characters. You can also make your own from a costume, body, arm and light colours, patterns, eyes, hats and things to wear. Choose there how much it moves (Lively, Calm or Still), its name, and its size from 50 to 250%. The page also hides it and starts it with Windows.

### Screen time

ADA notes once per second which app or website is in front, and stops when you leave the laptop for 5 minutes. A YouTube video you are watching still counts. **Attention span** here is the average time you stay on one app or website before you switch. Looks shorter than 5 seconds don't count as a switch. You can turn screen time off in Settings.

The same page has the **history** of the day: which app or website, when you opened it, when you left, and for how long. Only names and times, never titles.

### The Guard

![The Guard: a limit is reached, no spare time is left for a task, and the cover of Strict](docs/guard.png)

**Fun is fine while your tasks are safe.** Every app and website has a type: Study, Work, Social, Chat, Music, Games, Movies or Other. You can change each one on the Screen time page.

| While you're on Social, Games, Movies or Other | ADA |
|---|---|
| There is enough spare time, or nothing is waiting | Stays quiet |
| Less than 30 minutes to spare | Says once when you need to stop, and for which task |
| No spare time | Asks: **Start now**, **15 more minutes** or **Move the task**. It shows first what moving it would change |

- **Spare time** is the free time left before each deadline and before the end of today, minus the work that is left.
- **Daily limits:** Social 30 minutes for the heads-up and 45 for the limit, Games 45 and 60. Change them, or add one for another type or a single app.
- **How ADA is,** for each type: **Gentle** shows a card, **Firm** also speaks. **Strict** also pauses the app and covers it after the limit, with 5 more minutes twice a day and an emergency unlock after 30 seconds. Strict is off until you choose it.
- ADA speaks up at most once in 10 minutes. **Not today** ends it for that task or limit.
- ADA never closes an app. She never covers a call, an exam browser, Windows itself or an app she doesn't know. The title bar of a covered app stays free, so you can always leave.

### Study sessions

Press **Start studying**. Until you stop, ADA notes once per second what is in front.

| State | When |
|---|---|
| Studying | A study video or study website is in front |
| Practising | A code editor, terminal, document or notes are in front |
| Distracted | The Shorts feed, a distraction video, social media or a game. Starts immediately |
| Break | Music or chat, for up to 5 minutes. After that it counts as distracted |
| Away | No input for 5 minutes, unless a study video is playing. Those 5 minutes are removed from study time |

**Effective study** is studying plus practising. **Average streak** is how long you stay on it before a distraction. **Recovery time** is how long you take to come back. If ADA doesn't know an app or website, it asks once, and you can change every answer on the Screen time page.

### Settings and your data

- **Settings → Look** has four themes: **Classic** (steel, with cut corners), a simple **Dark**, a simple **Light**, and **Same as Windows**. Each comes in green, blue, violet, orange or rose. The cards, the lock and the robot's panel change too.
- **Daily copies:** ADA keeps a copy of your data for each of the last 7 days, and makes today's again every hour. If the file is ever damaged, she goes back to the last good copy and tells you.
- **Export and import:** your timetable, alarms, goals, history and settings in one file, for here or another laptop. The file never holds your Sarvam key. Importing a file never opens a locked feed, and a damaged file changes nothing.
- **Sarvam calls:** today's calls for each product, and a limit for one day, 200 at first. When it is reached, ADA goes on without AI and says so once.
- **Health** says for the Shorts lock, screen time, voice, key and internet whether it works, or how to fix it. If a part of ADA crashes or hangs, it starts again by itself.
- **Copy a problem report** shows a text for the developers, without your tasks, apps, titles, name or key. ADA sends it nowhere.
- **Updates:** ADA asks GitHub once a day, which you can turn off. She downloads a new version only when you press the button, compares its SHA-256, and leaves the installing to you.
- **Press ?** in ADA's window for the keyboard shortcuts.

## Privacy

The short version. [PRIVACY.md](PRIVACY.md) has all of it.

**ADA looks at** which app or website is in front, its title, whether a video is playing, and when you last used the keyboard or mouse. It keeps the names of apps and websites with their times for 90 days, for your screen time. You can turn that off. It keeps titles only while you study.

**ADA never** records what you type, takes screenshots or saves full web addresses. The robot knows *that* you type only from the time of the last input, never which keys. It knows *that* music plays from Windows, and never listens. It reads the words you type into its own box. For incognito windows it saves only "private window" and the time. While the feed is locked and Shorts is in front, it blocks the mouse wheel, Up, Down, Page Up and Page Down in that window only.

**What is sent to Sarvam,** only if you add a key:

| When | What is sent |
|---|---|
| You open a YouTube video | Its title, its channel and your current task |
| ADA speaks | The line, which holds your name, the robot's name and the task |
| You press "Fill the table" | The text you wrote |
| You add a line with words ADA doesn't know, also through the robot | The name of that task |
| You press "Speak" | Your voice recording. ADA doesn't save it |
| You choose a photo or PDF of your timetable | The PDF, or the picture without its place and date. Sarvam keeps it for up to 8 days, ADA doesn't |
| You record a real voice for ADA | The recording, after you agreed. Sarvam keeps the voice until you delete it. ADA doesn't keep the recording |
| You talk to ADA | Your voice recording, then your words, the last 6 turns, today's tasks, free time and study time, and the type of the app in front, such as "games" |
| You miss a task | Your open tasks (names, times, lengths, priorities) and your free time |

Videos in incognito windows are never sent. Without an account, nothing else is sent. There are no analytics. If you sign in on the Account page, your tasks, goals and some settings are also in an online database. Once a day ADA asks GitHub for the number of the latest release, unless you turn that off.

**On your laptop:** everything is in `%LOCALAPPDATA%\ADA`. Your key is in Windows Credential Manager, and the dashboard never shows it. Only your own laptop can open the dashboard, and other websites can't use it. **Settings → Delete my data** deletes your timetable, history, daily copies, voice files, settings, robot and key. ADA starts with Windows only if you say so.

## Speed

Measured on 27 December 2026 on one laptop with a 16-thread processor, for 62 minutes without a break:

| | Measured | Goal |
|---|---|---|
| Processor, on average | 0.22% of the laptop, which is 3.5% of one core | Under 3% |
| Memory | 84 MB after the start, 86 MB at the end | Not growing steadily |
| Start of the installed app | 2.8 to 2.9 seconds | Under 5 seconds |

ADA ran in the background with a browser open, on a second desktop that nobody used. ADA's own window isn't included. It uses Microsoft Edge's WebView2 and needs more memory while it is open.

## Limits

- Touchpad swipes, touch and YouTube's on-screen arrows can't be blocked in advance. The next Short shows for about half a second before ADA slides back.
- While locked, the wheel doesn't scroll the comments under a Short.
- ADA watches the window in front. Shorts in a second window beside it can still be scrolled with the wheel.
- Only Chrome, Edge and Brave are supported, and only YouTube Shorts and Instagram Reels are limited. Reels were tested on a copy of Instagram's page addresses, not on the real site.
- The Guard sees only the app in front. A game played with a controller counts as "away" after 5 minutes, because Windows reports no input. Some games in exclusive full screen may hide ADA's cards and cover.
- Without a key, ADA can't tell a lesson from a film on YouTube, so the Guard leaves YouTube videos alone.
- Screen time starts on the day you install this version. It can't see what you did before.
- ADA's window works with the keyboard alone and with a screen reader. Her cards and the robot don't take the keyboard, and a screen reader can't read them.
- You can always stop ADA. It helps you keep a promise to yourself, and doesn't lock you out of your laptop.
- A spoken plan can be up to 28 seconds long.

## What's next

- Other browsers.
- A weekly look at how your attention span changes.
- A signed download.

## For developers

```
.venv\Scripts\python -m pip install -r requirements-dev.txt
.venv\Scripts\python -m pytest
node --test
```

The tests never call Sarvam, and GitHub runs them on Windows for each push. To check a real key, copy `.env.example` to `.env`, put your key in it, and run `.venv\Scripts\python scripts\check_sarvam.py`. ADA looks for a key in Credential Manager first, then in the `SARVAM_API_KEY` environment variable, then in `.env`. "Delete my data" doesn't touch the last two.

| Folder | What it holds |
|---|---|
| `backend/rules.py`, `feed.py`, `blocker.py`, `windows.py` | The lock for Shorts and Reels |
| `backend/guard.py`, `planner/spare.py` | The Guard: its rules, and how much time is to spare |
| `backend/alarms.py`, `goals.py` | Alarms and goals |
| `backend/themes.py`, `ui.py` | Every colour of the page and the windows, and the cards |
| `backend/sync.py`, `backend/dashboard/sync.sql` | The same tasks on several laptops: ADA's part and the online part |
| `backend/store.py`, `backup.py` | The data, its versions and daily copies, and one file to take along |
| `backend/health.py` | Starts crashed parts again, says what works, and writes the problem report |
| `backend/updates.py`, `removal.py` | Looking for a newer ADA, and uninstalling |
| `backend/pet.py`, `pet_senses.py`, `pet_art.py`, `pet_heroes.py`, `pet_moves.py`, `pet_window.py`, `pet_talk.py` | The robot: what it does and when, its pictures, its movements, its windows, and what you can tell it |
| `backend/running.py` | Starting ADA again replaces an older one that still runs |
| `backend/talk.py`, `microphone.py` | The talk with ADA: what she may do, and the recording |
| `backend/planner/` | The timetable. `schedule.py` and `rearrange.py` are pure functions |
| `backend/focus/` | Screen time and study sessions |
| `backend/sarvam/` | One small file for each Sarvam product, and the only place that uses the key |
| `backend/dashboard/` | The page: plain HTML, CSS and JavaScript |

`ADA_DATA_DIR` keeps test data apart from your own. [CHANGELOG.md](CHANGELOG.md) says what is new, [SECURITY.md](SECURITY.md) how to report a security problem, and [DECISIONS.md](DECISIONS.md) explains the choices. [FLAWS.md](FLAWS.md) lists what is still wrong. `extension/` is an earlier Chrome extension that always locks after 3 scrolls. ADA doesn't need it. Remove it from Chrome if you choose another limit.
