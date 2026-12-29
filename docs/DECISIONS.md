# Decisions

Choices I made while building without you. Each one is easy to change.

## Timetable
- **Free hours start as 9:00 AM to 11:30 PM every day.** One stretch per day keeps Settings simple, and a demo works at any time of day.
- **A moment never blocks time.** "Wake up 7:00" has no length, so a session may run across it.
- **Moments are never the "current task".** "Wake up is waiting" makes no sense on the lock card.
- **A moment's card says "Done", not "Start".** There is nothing to start. If it isn't ticked within 30 minutes, it's missed.
- **Deadline blocks get their times from ADA only.** You can reorder them or change the due time and the work, but not type a start time.
- **A new task goes into the first free gap, and the others stay where they are.** They move only if there is no room.
- **Making a task longer keeps its start.** The ones after it make room.
- **A repeating task gets copies for the next 7 days.** Editing or deleting one copy changes only that one. Delete asks if the later ones should go too.
- **Delete removes a task for good, without a question,** because Undo brings it back. "Dropped" now only lists what ADA dropped, or what you dropped when ADA asked.
- **A missed repeating task isn't moved to another day,** because the next day has its own copy.
- **Undo goes back one change at a time, for your edits too.** Otherwise undoing an old change would lose what you added later.

## Tasks, added on 26 December because you asked for it
- **ADA is an installed app with its own window.** The window uses WebView2, which is part of Windows 11, through the `pywebview` package. Electron would add over 100 MB and a second language to the project.
- **The window is a process of its own.** If it crashes, the Shorts lock keeps running. Closing it leaves ADA in the tray, like WhatsApp.
- **There is one download, `ADA-Setup.exe`.** It installs for one person, so it never asks for administrator rights. It replaces the single `ADA.exe`, which had to unpack itself at every start.
- **Uninstalling keeps your tasks,** so a reinstall brings them back. "Delete my data" removes them.
- **You no longer choose a type.** ADA works it out: a deadline without a start time is split into blocks, and everything else stays in one piece.
- **A new task takes 1 hour unless you change it.** So a name and Enter are enough, and every task gets a place in the timetable.
- **A deadline without a time means the end of that day.**
- **A repeating task is listed once,** with its next time. The timetable shows every copy.
- **"Every week" is planned 2 weeks ahead,** the other repeats 1 week.
- **Moving one class to another day changes only that class.**

## Rearranging
- **After Undo, a task that already ended shows "Check this".** Otherwise ADA would move it again at once.
- **"Still working" doesn't count as one of the 3 automatic moves,** because you chose it.
- **High may move to tomorrow if today is full.** The rules only say never drop or shorten it.
- **The question card stays for 1 minute.** You can still answer on the dashboard for the full 5 minutes.

## How it looks
- **Dark steel, silver edges and emerald, with cut corners.** The shapes and the logo are our own. Bright green means "now", the main button or a countdown. The page, the cards, the window and the extension use the same colours.
- **The logo is an arrow pointing up that is also an A**, silver on a green plate. `backend/logo.py` holds its corners, and `python -m backend.logo` draws the icon files again. The tray icon shows the scrolls left on the same plate, because that number is more useful there. The plate is grey while the feed is locked.
- **Popups show how long they stay.** A green line on the lower edge gets shorter. The lock shows a countdown.
- **The message with Undo floats at the bottom and goes away after 12 seconds.** It waits while you are in another window, so a change ADA made while you were away is still there. Ctrl+Z undoes it later too.
- **Ctrl+N opens a new line.**
- **The dots are your scrolls.** A used one goes out. Above 10 there is only the number.

## Limits, screen time and alarms, added on 26 December because you asked for them
- **Starting ADA replaces an older ADA that still runs.** Before, `start.bat` only opened the old one's page, without its style and its buttons. It never stops another program.
- **You can choose 1, 3, 5, 10, 15 or 20 scrolls, and a lock of 15 minutes to 4 hours.** A new choice doesn't shorten a running lock, or it would be a way around it.
- **Attention span is the average time on one app or website,** over the whole day. Study sessions keep their own number, now called average streak.
- **A look of less than 5 seconds isn't a switch.** Otherwise passing over a window with Alt+Tab would count.
- **Screen time keeps names and times for 90 days, never titles.** It is on from the start, the welcome page says so, and Settings can turn it off.
- **An alarm rings in a call too.** You set it yourself. ADA's voice waits until it stops.
- **It rings for 5 minutes,** then ADA says that you missed it. If ADA or the laptop was off for more than 10 minutes, it doesn't ring late.
- **The sounds are the ones in Windows,** so the download stays small.
- **The timetable opens on the day, not the week.** The free hours stand next to "Add line".

## The end of the feed, changed on 26 December because you asked for it
- **A locked feed ends at your last Short.** ADA sends the browser one Up key and slides back, instead of covering the page.
- **Only the video is covered, and only if there is nothing to go back to,** as when you open Shorts while it is locked. If sliding back fails for 3 seconds, the cover comes too.
- **Only "Close this tab" closes something,** and never the browser window: if Shorts is the only tab, an empty one opens first. "Start task" and "Back to my task" pause the video and open your task's link in a new tab, or the timetable. A test fails if any other code learns to close things.

## The sheet and the goals, added on 26 December because you asked for them
- **The timetable is the first page.** The list of all tasks is the second.
- **There is no Add button.** Enter or leaving the line saves it, as in Google Sheets. Escape throws it away.
- **Start, finish and length always agree.** Change one and ADA works out the other.
- **Goals are lines of text without a time,** so ADA never moves or drops them. A button copies one into the timetable.
- **An open goal comes along to the next week or month,** and says since when.
- **ADA shows open goals once a day,** the first time you use the laptop after 5 AM. It shows at most two from each list, and it doesn't speak.
- **Goals are never sent to Sarvam,** except one that you type or open on the Goal plans page, when you press "Make my plan".

## Type and time from the words, added on 26 December because you asked for it
- **Every line is a Start, an Event or a Deadline.** ADA picks it from the words, and you can change it.
- **Rules on the laptop come first, then your older tasks, then Sarvam 105B.** The rules are instant, work without internet and are free. 105B gets 4 seconds and one try, only when you leave the Task cell or press Enter.
- **ADA fills in a time only if there is a usual one:** wake up 7 AM, lunch 1 PM, sleep 11 PM. For "call Rohan" it asks you.
- **A Start needs a time and a Deadline needs a date,** so such a line isn't saved without one. For a class or meeting ADA asks once. Press Enter again and it finds a free hour.
- **"Finish" and "homework" are due at 11:59 PM that day** if you say no time. "Submit", "pay" and "assignment" have a real due date, so ADA asks for it.
- **A time that has passed today means tomorrow.**
- **A wake-up shows a reminder and doesn't ring by itself.** An alarm that you didn't set would be a surprise.

## Voice
- **ADA is silent while any app uses the microphone.** Windows keeps a list of this, so calls in Meet, Zoom or Teams are covered.
- **A line that waited more than 15 seconds is skipped.** It would be about something old.
- **The recording stops at 28 seconds,** because Sarvam takes clips of up to 30.

## Sarvam 105B
- **Thinking is turned off (`reasoning_effort="none"`).** With thinking on, it sometimes used its whole answer to think and returned nothing. Without it, answers were right and took about 2 seconds.
- **Quick add asks for plain JSON, not Sarvam's JSON schema mode.** That mode sometimes wrote endless blank lines.
- **ADA works out which start times fit, and 105B chooses among them.** When it had to work out free time itself, it chose slots that were too short.
- **105B may change another task only if the missed one needs its time.** Anything else it suggests is ignored.
- **"Kal tak" without a time means 11:59 PM tomorrow,** and "Medium" is used if you didn't say a priority. You see both before you press Save.
- **Speak uses Dictate, and Talk to ADA uses Saaras.** A plan should be clean, and you see it before anything is saved. In a talk, 105B gets each word as it was said. Dictate once left out a repeated "aaj", so ADA now tells it to keep each day. It gets 14 seconds, and then Saaras takes over.
- **Gemma 4 from Token Factory is the backup.** It gets one try if 105B times out, has a server error, or makes no sense twice. Sarvam's docs call it the model for low-latency answers, it doesn't think unless told to, and it takes the same request with the same tools, so all of ADA's checks stay the same.
- **The backup isn't asked** if the key is refused, the credits are gone, the daily limit is reached or there is no internet: it would fail too. Also not for the type of a line, because you are waiting to type on.
- **The backup stayed on before it was tried live.** On 28 December it passed its three live checks. It is only asked when 105B has failed already, ADA checks its answer like any other, and it can cost at most 8 seconds.
- **All tries together take at most 22 seconds,** 12 for one try of 105B and 8 for the backup. Then ADA's own rules decide.
- **If Sarvam fails, quick add opens the form with your words as the title,** so nothing you typed is lost.

## The robot
- **It is drawn in code with 48 dots each way.** That is fine enough for shading, round corners and hands, and still looks like pixel art. No image files and no new packages. The parts are put together in real pixels, so the head and eyes glide and don't jump from square to square.
- **At most 15 pictures a second while it moves, and none when nothing changes.** The whole app used 2 to 3% of one core with it.
- **Its ideas for playing (stroking, hunting, dangling, typing along) come from desktop pets such as Comnyang.** The robot, its pictures and its moves are ADA's own.
- **One robot, no costumes (28 December, you asked for it).** A robot that wore one in 1.1.0 is the classic one again, with its name, size and moves. Old backups with one still open.
- **It types along without a keyboard hook.** Windows tells when the last input was, not what it was. The price: scrolling with the mouse at rest looks like typing.
- **While you study it only reads a book now and then,** and "Calm" turns off every move of its own. A pet that dances would be a distraction itself.
- **A lock comes first only while it walks.** Afterwards it reacts as usual, with an empty battery. If ADA was already locked when it started, it doesn't walk.
- **If ADA can't speak, it waits 3 seconds in the middle** and goes home. It never waits longer than 15.
- **Cards go on top of it.** It never takes the focus. Only the text box in its panel does, when you click it.
- **While you type to it, the window behind the panel counts as the one in front.** Otherwise a click on the robot would switch off the scroll block.
- **It understands fixed orders by itself.** Everything else becomes a task, with the same guesses as in the timetable. 105B is asked only about words ADA doesn't know. So most orders work without a key and at once.
- **Every tick makes it happy,** also one part of a deadline.
- **If something goes wrong in it,** ADA writes that down, removes the robot and tries again after 30 seconds. The lock, cards and alarms don't notice.
- **Its design and its place are stored apart from the settings,** because each can change while the other is being saved.
- **When Windows starts ADA, only the robot appears.** You turn that on in the welcome form, on the Bot page or in Settings.

## Themes, backup and updates, added on 27 December because you asked for them
- **All colours are in `backend/themes.py`.** The page and the Windows cards take them from there, and a test measures the contrast of every text in all 15 looks.
- **The logo stays green and silver in every theme.** It is how you recognise ADA.
- **The robot's size is a number from 50 to 250%.** Larger ones would cover cards and cost more than 10% of a core.
- **A backup leaves out the Sarvam key and the scroll count.** The key belongs in Credential Manager, and restoring an old file would otherwise open a locked feed.
- **A backup is checked before it stays.** ADA reads everything once, and if anything fails your own data comes back.
- **ADA looks for updates only when you press the button,** and never downloads one by itself.

## First run, privacy and download
- **The welcome form suggests Hinglish.** It is the point of the app. You can choose English there or later.
- **ADA opens the dashboard when you start it, but not when Windows starts it.**
- **"Delete my data" keeps the scroll count and a running lock.** Otherwise it would be a way around the lock. It doesn't touch a `.env` file, which you made yourself.
- **Demo mode is `demo.bat` or `ADA_DEMO=1`.** Lock 2 minutes, answer 30 seconds, moment 2 minutes, breaks and "In 10 minutes" 1 minute.
- **The demo has its own folder, `%LOCALAPPDATA%\ADA demo`, its own port and its own key.** Each start empties the folder and makes the same day around the present time. "Micrograd" ends 4 minutes after the start. It asks you to quit your own ADA, because both would lock the same feed.
- **Without a key, nothing is sent to Sarvam at all,** and every call stops after 12 to 25 seconds in total.
- **If port 8765 is taken, ADA says so and keeps the lock running.** Choosing another port by itself would break bookmarks.
- **"Your day changed" comes before a reminder,** because ADA says it aloud at that moment. The reminder comes back after it.
- **`ADA_PORT` exists only for testing,** so a test copy can run next to your own ADA.

## The night of 27 December (ADA_OVERNIGHT_JOBS.md)
You were asleep, so I took the safest choice each time. Each line has its reason.

### Job 1: repairs
- **The old Chrome extension doesn't close the tab any more either.** It is still in the repo, so it follows the same rule.
- **Reels are covered, not slid back.** Instagram needs a sign-in, so I couldn't test sliding on the real site. ADA pauses and covers only the Reel. You get back to your last one by scrolling up.
- **Opening the Reels feed while it is locked is covered,** but a link to one Reel, or a Reel from a message, still plays. That is the rule Shorts already have.
- **ADA finds the Reel by its shape,** because Instagram gives its videos no name. If it can't find one, it covers the middle of the page, so the menu still works.
- **The Undo message stands in the sidebar, not over the page.** Anything that floats can cover something.
- **"Next Friday" is the Friday of next week,** and weeks begin on Monday. "On Friday" is the coming one.
- **"DSA in 3 hours" is a start time, "DSA 3 hours" is a length.**
- **While you look at a later day, words without a day are about that day.** Otherwise "Plan tomorrow" would fill today.
- **Prism gets two questions in one request: is it study, and does it help with the task?** So it costs no extra calls, only one for each new pair of video and task.
- **A video that your task needs counts as study,** even if it looks like fun, such as match highlights for a match report.
- **Backups leave out Prism's answers for each task.** ADA can ask again. Your own corrections are in the backup.

### Job 2: the website
- **The browser keeps the plan and sends it along each time.** So the server stores nothing, and it can restart at any moment. Everything that comes back is checked like any other input.
- **"I missed this" moves a pretend clock to the end of that task.** Nobody waits an hour to see ADA react. What came before counts as done, and the page says "Pretend it is 5 PM".
- **ADA assumes what the visitor didn't say, and lists it.** The app asks instead. On a page to try things, a question for every line would be in the way.
- **One service gives the page and the answers.** Same address, so no other website needs to be let in.
- **Render, Singapore, free plan.** It runs Python as it is and its free plan needs no change to the code.
- **10 Sarvam answers for each visitor and 200 for everybody a day.** A visitor's address can be forged, so the second limit is the one that protects the credits.
- **When Sarvam refuses the key or the credits are gone, the page leaves it alone for 10 minutes.**
- **All times are Indian time,** because "6 baje" is a time in India and hosts run on UTC.
- **Repeating tasks happen once on the website,** and the page says that the app repeats them.
- **105B is only offered starts that hold the whole session.** Before, a missed 2-hour session was offered a gap of 90 minutes, and then her good answer was thrown away. This was wrong in the app too.

### Job 3: ten more languages
- **Hinglish stays as it was:** ADA speaks it, and her cards are in English.
- **I corrected Mayura's lines before saving them.** Some meant something else, such as "Study" as a command instead of a kind of app. No native speaker has seen them, and the README says so.
- **Common English words stay English,** such as lock, task, pause and scroll, because students talk like that. So do Undo, Break and Snooze.
- **Times stay as "6 PM" in every language.** They look the same as in the timetable, and Bulbul reads them correctly.
- **105B writes its reason in the language of the cards.** A reason from ADA's own rules is translated from the saved lines.
- **Indian scripts use Nirmala UI,** which comes with Windows. In ADA's usual fonts the signs above and below the letters were cut off.
- **Plans may be in any language, not only the chosen one,** because many people mix them.

### Job 4: the Guard
- **One question for each app, not two.** The types replace the four groups on the Screen time page. Your earlier choices stay, and the focus tracker's group follows from the type.
- **YouTube is Movies, but only a video that Prism calls a distraction counts for the task check.** A video that isn't judged yet may be a lesson, so ADA stays quiet.
- **The Shorts feed counts as fun for the task check.** It has its own limit in scrolls, so it doesn't use up the 45 minutes of Social.
- **Study and Work have no limit.** ADA wouldn't cover your homework.
- **"To spare" is until the last moment at which the work still fits,** with the free hours, your classes and the breaks between tasks. A time you chose yourself has to start then.
- **With two deadlines, ADA names the one that is due first,** because that is the one to begin with.
- **A look of less than a minute isn't worth a reminder.**
- **A planner reminder counts as one of the reminders,** so ADA never speaks twice within 10 minutes about the same thing.
- **A day ends when your free time ends.** If you're free until 1 AM, half past midnight still belongs to yesterday's limit.
- **The limits, "5 more minutes" and "Not today" survive a restart of ADA.** Otherwise a restart would be a way around Strict.
- **The emergency unlock lasts for the rest of the day.** An emergency shouldn't need a second one.
- **The title bar isn't covered,** and a cover goes away by itself if a part of ADA hangs for 3 seconds.
- **"Move the task" isn't offered** for work that is due today or for a repeating task, because it has no later place.
- **I wrote the Guard's lines in the ten languages myself,** without Mayura, to save calls for the next jobs. They are in the page for native speakers too.

### Job 5: from project to product
- **My mistake: a test changed your "start with Windows" entry, and I put it back.** To test an update, I ran the old 1.0.0 build. It still had the bug that Job 1 fixed, and wrote its own path into your entry. I had noted the entry before, restored it exactly and checked it. Now a copy with `ADA_DATA_DIR` has its own entry and its own key, so a test can't reach yours.
- **An older ADA doesn't open data from a newer one.** It says so and changes nothing, because it could spoil it.
- **Going back to a copy can lose up to an hour.** It was a day until 1.2.0. The damaged file is kept in `backups`, so nothing is thrown away.
- **One error isn't a crash.** ADA cleans up and tries again a second later, as before. Five in a row, or a part that hangs, count as a crash. After 3 restarts in 10 minutes she tells you and waits until the 10 minutes are over. The Shorts lock is too useful to stay off for good.
- **If ADA's windows freeze for a minute, she starts herself again.** Only that takes a frozen cover away.
- **At the daily limit, ADA behaves as if there were no key.** Every part already works without one, so nothing new can go wrong. The limit is 200 calls, which a normal day doesn't reach.
- **"Export" and "Import" are the old backup buttons.** They did the same already.
- **Windows itself says if there is internet,** so ADA needs to ask no website.
- **The problem report holds only the kind of an error and where in ADA's code it was.** The message of an error can hold a title.
- **ADA downloads an update only if GitHub gives a SHA-256 for it.** Otherwise there is only the link to the release page.
- **Updating over a running ADA still asks you to quit it first.** The installer can't ask an old version to stop.
- **Uninstalling stops ADA at once, also during a lock.** You asked for that, and removing ADA must never be impossible. Without an answer, your data stays.
- **This version is 1.1.0,** so that it can't be mistaken for the one on `main`.

**The licence is MIT.** You chose it on 28 December. Anyone may use, change or sell ADA, if your name stays.

### Job 6: a robot that reacts
- **Typing is a guess from timing.** It takes 5 inputs in quick succession while the mouse rests. So clicks and the touchpad don't count, but a mouse wheel with steps can look like typing. It shows after about half a second, not 0.3, because one input alone could be a click.
- **It hides behind full-screen apps** instead of showing its head, as your file asks. For films and games in a window you still see popcorn and the controller.
- **Recording the screen isn't a call.** With OBS, the Snipping Tool, Clipchamp or the Game Bar, the robot stays and ADA speaks. Otherwise your demo video would have no robot.
- **The names of the levels changed, not what is stored.** So the version on `main` can still open the same data.
- **Asleep comes before "a task is at risk"** after 5 minutes without you. Nobody is there to see the watch.
- **Reading, a film or a game come before typing,** so one message in between doesn't take the book away.
- **Its battery shows your scrolls,** except for 5 seconds after 25 good minutes, when it glows full.
- **App switches don't count** Alt+Tab, ADA's own windows or private windows.

### Job 7: Talk to ADA
- **One small window for cards, sidebar and tray,** in the same place as the cards. So it also works when ADA's main window is closed.
- **Windows' own functions record, into memory.** That needs no new package, and there is never a file.
- **Pressing "Talk to ADA" starts to listen at once.** The press is the "push". "Send" or 20 seconds end it.
- **She must quote my words that ask for a change,** and ADA checks that I really said them. In the first test she started DSA when I only said that Gym was done.
- **ADA writes the labels of the buttons and the line with the ✓,** not 105B. So they always say what really happens. If a rule forbids a change, ADA says so instead of the nice answer.
- **Dropping is possible, but always asks.** Your list doesn't name it as an action, but says that she asks before dropping.
- **Several changes in one sentence become buttons.** One wrong guess is easier to undo than three.
- **Her answers aren't kept as files,** unlike her other lines, because they are private and never repeat.
- **From cards about videos, 105B gets only the title of the card,** not of the video.
- **If I sound really upset,** she mentions someone I trust, as you wrote. Only if someone speaks of hurting themselves, she also names Tele-MANAS (14416), India's free helpline. That isn't in your file, but leaving it out would be wrong.
- **I never turned on your real microphone** while you slept. I only opened and closed it without recording.

### Job 8: the timetable photo
- **ADA draws a photo again before sending it.** Phones store the place and time inside a photo, and Sarvam doesn't need them.
- **The screen says that Sarvam keeps the file for up to 8 days and that it costs money.** Both are in Sarvam's docs, and your file asked only for the first half.
- **A PDF with more than 3 pages is refused,** because each page costs about ₹1. A PDF can hide its number of pages. Then only the text on the screen warns you.
- **At most 60 tasks can be saved at once, not 30.** A full week of classes has more than 30.
- **The form now says "Every Monday".** A date alone doesn't show if the day is right.

### Job 9: her voice
- **Bengali and Gujarati have three voices, not four.** Sarvam has no more for them.
- **Your key can use Voice Cloning,** so the option is there. I only asked for the list of cloned voices, which was empty. No voice was cloned.
- **I chose the voices by their names and styles,** and nobody has listened to all of them. Sarvam's docs don't say which are men or women. In Hindi, Hinglish and Marathi I avoided names that are usually men's, because ADA's lines there say "I" as a woman.
- **ADA checks the spoken sentence before the voice is made,** not after. That costs one more call, but without consent there is never a voice.
- **If you don't press Send, nothing is sent,** also when the time runs out or the window is closed.
- **If Sarvam can't delete the voice, ADA keeps the button** and says so. Otherwise nobody would know that it is still there. Deleting also works when today's limit for calls is reached.
- **Uninstalling doesn't delete it at Sarvam.** An uninstaller that waits for the internet can hang. PRIVACY.md says what to do first.
- **A backup never holds the recorded voices,** not even their numbers.
- **Recording and sending are two steps now.** Your first recordings were refused, and nothing said why. Now you can listen to one, ADA warns about noise, and if she doesn't hear the sentence she shows what she understood.
- **Small mishearings of the sentence are accepted,** such as "I agreed that ADM may use my voices". "I don't agree" never is.
- **I made two real voices from a computer voice to test it,** not from a person, and deleted both.
- **Several voices, on a page of their own (27 December, you asked for it).** One choice counts for the voice chat, reminders and the lock. There is still no way to add a file, so nobody's voice can be used without that person reading the sentence. At most 20, because each one costs money.
- **The butler's speaking style is gone (28 December, you asked for it).** Whoever chose it hears her normal voice again, a man's if they chose Man.
- **Woman or man also changes the words (27 December, you asked for it).** "Bol rahi hoon" becomes "bol raha hoon" in Hindi, Hinglish, Marathi, Gujarati and Punjabi. The other languages don't show it. The voice that speaks decides, and for a recorded voice you do.
- **Who is a man, I took from the names and from how deep the voices are,** because Sarvam doesn't say it. Arnab, Tarun and Niranjan are higher than the other men. Sarvam has no woman's voice for Punjabi, so ADA is a man there. Before, a deep voice said "rahi haan".
- **Emotion is Sarvam's "temperature", a little speed, and the words of 105B.** Sarvam has no setting such as "happy". Its "pitch" changed nothing that I could measure, so ADA doesn't offer it. A recorded voice can only be faster or slower.
- **It never says "sir" or "madam",** because ADA doesn't know which one fits.

### Job 10: plans for one account and for Android
- **"The newest change wins" has one exception: the lock.** There the later end wins, or a phone could open the feed that the laptop locked.
- **Alarms and the robot aren't synced.** They weren't in your list, and an alarm on two devices would ring twice.
- **Sign-in with Google,** and not by email. Supabase's own emails reach only members of the project.
- **You could read other people's tasks in Supabase's dashboard.** The plan says so to everyone who signs in. Hiding them needs end-to-end encryption, which I left for later.
- **On Android ADA only covers the video.** Google forbids apps like this to act by themselves in other apps.

### Accounts and the website (27 December, you asked for them), on the branch `website`
- **An account is never needed.** The lock and the timetable work without one, and also when Supabase is down.
- **One shared Supabase project now, not one for each person.** Otherwise nobody could just sign up. The price: you keep other people's tasks. The pages say so, and a project of one's own is still possible.
- **The website is only files.** It talks to the database like the app does. So it is free, never sleeps, and holds no secret.
- **Try it now has one switch, and it is off (28 December).** Its server isn't online yet, and nobody should land on a page that can't work. `web/try.json` holds the switch and the address. The server shows its own page anyway, so you can look at it first.
- **Only Try it now asks a server (28 December).** The page is on Vercel, so it opens at once and can say that the free server is waking up. Only this website may ask that server, and the Sarvam key stays there.
- **The database protects the data, not the page.** Each person reaches only their own rows, whatever a changed page sends.
- **3 MB for each person and at most 120 people.** Otherwise one bored visitor could fill the free database.
- **Today's numbers are off until you tick them.** Screen time was promised to stay on the laptop. Names of apps never go online.
- **Vercel hosts the website,** because you chose it. `vercel.json` has the settings, and the workflow for GitHub Pages is gone.
- **The website wears the app's Dark theme,** because you asked for it. Classic is one press away, and both take their colours from `themes.py`.
- **The website doesn't place tasks.** A laptop does that, so there is only one planner.
- **No "forgot password".** It needs an email service.

### Sync between laptops (27 December, you asked for it), on the branch `sync`
- **Everyone uses a Supabase project of their own.** So you never hold other people's tasks, and there is no server to pay for. It is like the Sarvam key: each person brings one.
- **Email and password instead of Google.** Google needs a second website with a consent screen. For one person with two laptops this is enough.
- **ADA compares instead of noting each change.** Every few seconds she looks at what differs from the last common state. So no change can be forgotten, wherever in ADA it was made.
- **What you did beats what ADA moved.** A laptop that slept thinks that you missed everything. Its rearranging must not undo a task that you ticked off on the other one. After a night, the timetable first waits for news before it decides about missed tasks.
- **A clock only decides if you changed the same task on both.** Otherwise the online part counts versions, so a wrong clock does no harm.
- **"Delete my data" and importing an old backup never delete tasks on the other laptop.**
- **Alarms and the lock aren't shared.** An alarm would ring twice.

### Job 11: the check
- **I ran `main`'s tests and its build in a second folder,** so the ADA that you use stayed on one branch.
- **Flaws 27 and 29 are fixed only on `next`,** because `main` was for Job 1. ADA's own buttons can't cause them.
- **The spoken part of the demo was typed.** Your microphone stays off at night, and the 100 live calls were used up.
- **Long names are cut only on buttons.** Everywhere else you see the whole name.
- **The installers are called `ADA-Setup-main-27-dec.exe` and `ADA-Setup-next-27-dec.exe`.** For the release, build again and call it `ADA-Setup.exe`, because the update check looks for that.
