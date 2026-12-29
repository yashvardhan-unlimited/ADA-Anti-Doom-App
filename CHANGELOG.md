# Changelog

## Not released yet

- **Goal plans:** type a goal such as "Finish the TOC syllabus by 31 January". ADA asks at most three things, and Sarvam 105B writes exact tasks for each week. You check every line first. Then the next 7 days go into your timetable, and the rest waits in the plan.
- Finishing a task ticks its topic: "TOC: 6 of 15 topics, 40%". What you miss is spread over the next days, never more than 1.5 times your minutes. If it can't fit any more, ADA offers a later end.

## 1.2.0

### Safer
- Signing in again keeps what you did without internet.
- On a full disk, ADA says so, alarms still ring, and nothing looks saved that isn't.
- A lock no longer lasts for days after a wrong clock is corrected.
- ADA starts even if a setting has a value that she doesn't know.
- ADA notices calls on newer versions of Windows too. Not tested in a real call yet.
- The lock's cover goes away after 3 seconds if the part that looks after it hangs.
- ADA tidies up her memory every minute. It could swing by 90 MB before.
- If ADA's data is damaged, she goes back at most an hour, and no longer a day.
- The lock's cover is wide enough for its words in every language. In Tamil, and in Hindi at 150%, the ends were cut off.
- A time that has passed, such as "gym 7 baje" at 7:55 PM, goes to the next day, and ADA says so. "DSA, phir gym" keeps that order.
- "Delete my data" can't leave a timetable behind, and a damaged import keeps your Undo.

### New
- **Try it now:** the planner in the browser, with nothing to install. The website shows it as soon as its server is online.
- **Speak** on the Timetable uses Sarvam Dictate. It leaves out the "umm" and keeps only your correction: "6 baje, nahi nahi, 7 baje" becomes 7. If it fails, Saaras takes over.
- A [Guide](https://anti-doom-app.vercel.app/guide.html) on the website, and the robot with eight of its reactions on the home page.
- **A backup for Sarvam 105B:** if it is slow or down, Gemma 4 from Sarvam's Token Factory gets one try, and ADA says so. Tested live on 28 December: planning, a missed task and talking.

### Changed
- ADA has the MIT licence.
- `demo.bat` shows the same made-up day each time, at any hour, with its own data. It can't reach yours.
- The robot's costumes and one speaking style are gone. The classic robot has all its reactions. Whoever used one gets the classic robot and ADA's normal voice.
- Accounts are marked as Beta. There is no password reset yet.

## 1.1.0

### New
- **Talk to ADA:** press, speak, and she answers aloud. She can start, move, finish, snooze, add and drop tasks, and asks before dropping. From the sidebar, the tray, or "Reply" on a card.
- **The Guard:** daily limits for social media, games and films, and a warning when no spare time is left for a task. It can be gentle, firm or strict.
- **Ten more languages** for ADA's voice and cards: Hindi, Bengali, Tamil, Telugu, Kannada, Malayalam, Marathi, Gujarati, Punjabi and Odia.
- **Your classes from a photo or PDF** of the timetable, repeating every week.
- **Accounts:** sign in on the new Account page, and tasks, goals and settings are the same on all your laptops. ADA works without one, as before. You can also use a [Supabase project of your own](docs/sync.md)
- **[A website](https://anti-doom-app.vercel.app/):** download ADA, or sign in to My ADA on any device to see your timetable, goals and lock, and to add and finish tasks. [How to put it online](docs/website.md)
- **Choose her voice:** women's and men's voices from Sarvam, with a preview, how fast ADA speaks and with how much emotion. Or record real ones, with consent, through Sarvam's Voice Cloning (beta): keep up to 20, name them and switch between them on the new Voices page. You can listen to a recording before it is sent.
- **The robot reacts to what you do:** typing, music, reading, lessons, films, games, scrolling, late nights and finished tasks. It moves little while you study.
- **History** on the Screen time page: which app or website, from when to when.
- **Health** in Settings: what works, and how to fix what doesn't.
- **A daily limit for Sarvam calls,** and today's calls for each product.
- **Update available:** ADA looks once a day, which you can turn off. She downloads only when you press the button, and checks the file before opening it.
- **Copy a problem report,** without anything private in it.

### Safer
- ADA copies your data every day and keeps the copies for a week. If the file is ever damaged, she goes back to the last good one and tells you.
- A part of ADA that crashes or hangs starts again by itself. A cover or blocked input never stays behind.
- Uninstalling stops ADA, removes the start entry, and asks whether to keep or delete your data.

### Changed
- The robot hides during calls, while you share your screen, and behind full-screen apps. It used to show its head there.
- The robot's movement is now Lively, Calm or Still.
- "Backup" is now "Export and import".
- "Delete my data" also deletes the daily copies.

## 1.0.0

The first version: the lock for YouTube Shorts and Instagram Reels, the timetable, screen time, study sessions, alarms, goals, ADA's voice and the robot.
